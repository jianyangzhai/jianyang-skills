"""Read-only checks for a local Dream wiki (Python 3.9+, standard library only).

snapshot ROOT PATH...   print SHA-256 of files (directories expand recursively)
basis    ROOT SNAPSHOT  fail if any captured file changed since the snapshot
verify   ROOT RECEIPT   check page -> raw citations, raw digests and quotes
lint     ROOT           check the whole wiki: links, reachability, connectivity, raw integrity, size
compare  BEFORE AFTER   put two lint reports side by side

Pages may link with relative Markdown links, with [[wikilinks]], or through front matter
(lists of page slugs, plus a raw path and its SHA-256 on a source page).
"""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, deque
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

# Plain relative Markdown links, optionally enclosed in angle brackets.
LINK = re.compile(r"\[[^\]\n]*\]\((?:<([^>\n]+)>|([^\s()]+))\)")
# [[slug]], [[slug|label]], [[slug#heading]]; a leading ! marks an embed.
WIKILINK = re.compile(r"(!?)\[\[([^\]|#\n]*)(?:#[^\]|\n]*)?(?:\|[^\]\n]*)?\]\]")
# Fenced blocks and inline code are examples, not links.
CODE = re.compile(r"(?ms)^(```|~~~).*?^\1[^\n]*$|`[^`\n]*`")
FRONT = re.compile(r"\A\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
DIGEST = re.compile("[a-f0-9]{64}")
SLUG = re.compile(r"[\w.\-/]+")
# Prose a wiki could be summarising. Data exports and binaries would make the size ratio meaningless.
TEXT_SUFFIXES = {".md", ".txt", ".srt", ".vtt"}


def local_path(root, name):
    if not isinstance(name, str) or not name or "\\" in name:
        raise ValueError("expected a relative POSIX path")
    rel = PurePosixPath(name)
    if rel.is_absolute() or not rel.parts or ".." in rel.parts or ":" in rel.parts[0]:
        raise ValueError("expected a path inside the supplied root")
    path = root / rel
    for parent in (path, *path.parents):
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError("a selected path traverses a symlink")
    return path


def file_hash(path):
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError("a selected path is not a regular file")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tree(directory):
    """Regular files below a directory, sorted, never through symlinks."""
    return sorted(p for p in directory.rglob("*") if p.is_file() and not p.is_symlink())


def read_object(file, version):
    # utf-8-sig tolerates the BOM some shells add when redirecting output.
    obj = json.loads(file.read_text(encoding="utf-8-sig"))
    if not isinstance(obj, dict) or obj.get("version") != version:
        raise ValueError(f"expected a version {version} JSON object")
    return obj


def link_targets(text, page, root):
    """Yield (link as written, resolved path or None) for each local Markdown link.

    None means the link leaves the root, crosses a symlink or is not a relative path.
    """
    for match in LINK.finditer(text):
        written = match.group(1) or match.group(2)
        try:
            link = urlsplit(written)
        except ValueError:
            continue
        if link.scheme or link.netloc or link.query or not link.path:
            continue
        value = unquote(link.path)
        if "\\" in value or PurePosixPath(value).is_absolute():
            yield written, None
            continue
        current = page.parent
        for part in PurePosixPath(value).parts:
            current = current.parent if part == ".." else current / part
            if not current.is_relative_to(root) or current.is_symlink():
                current = None
                break
        yield written, current


def front_matter(text):
    """A deliberately small reader: `key: a, b`, `key: [a, b]` and `- item` lists."""
    match = FRONT.match(text)
    data, key = {}, None
    if not match:
        return data, text
    for line in match.group(1).splitlines():
        pair = re.match(r"([A-Za-z_][\w-]*):(.*)$", line)
        item = re.match(r"\s*-\s+(.+)$", line)
        if pair:
            key = pair.group(1)
            values = [v.strip().strip("[]\"' ") for v in pair.group(2).split(",")]
            data[key] = [v for v in values if v]
        elif item and key:
            data[key].append(item.group(1).strip().strip("[]\"' "))
    return data, text[match.end():]


class Wiki:
    """Every page of a wiki with its resolved links and raw citations."""

    def __init__(self, root, wiki, raw, link_keys=(), raw_key="raw_path", sha_key="raw_sha256"):
        self.root, self.dir = root, wiki
        self.index, self.log = wiki / "index.md", wiki / "log.md"
        # The log is a run history, not knowledge: it is neither measured nor a source of links.
        self.pages = [p for p in tree(wiki) if p.suffix.lower() == ".md" and p != self.log]
        self.raws = tree(raw) if raw.is_dir() else []
        raw_set = set(self.raws)
        by_stem, by_rel = {}, {}
        for page in self.pages:
            by_stem.setdefault(page.stem.lower(), []).append(page)
            by_rel[page.relative_to(wiki).with_suffix("").as_posix().lower()] = page

        def by_slug(name):
            key = name.strip().replace("\\", "/").lower()
            key = key[:-3] if key.endswith(".md") else key
            if "/" in key:
                return [p for rel, p in by_rel.items() if rel == key or rel.endswith("/" + key)]
            return by_stem.get(key, [])

        self.links = {p: set() for p in self.pages}    # page -> pages it links to
        self.cites = {p: set() for p in self.pages}    # page -> raw files it cites directly
        self.sha = {}                                  # raw file -> digest declared by a source page
        self.sources = set()                           # pages that stand for one raw file
        self.broken, self.changed, self.ambiguous = [], [], []
        page_set = set(self.pages)
        for page in self.pages:
            front, body = front_matter(page.read_text(encoding="utf-8"))
            body = CODE.sub("", body)

            def slug(name, written):
                found = by_slug(name)
                if not found:
                    self.broken.append({"page": self.rel(page), "link": written})
                    return
                if len(found) > 1:
                    self.ambiguous.append({"page": self.rel(page), "link": written})
                if found[0] != page:
                    self.links[page].add(found[0])

            for written, target in link_targets(body, page, root):
                if target is None or not target.exists():
                    self.broken.append({"page": self.rel(page), "link": written})
                elif target in raw_set:
                    self.cites[page].add(target)
                elif target in page_set and target != page:
                    self.links[page].add(target)
            # Wikilinks may also sit in front matter, so scan the whole page for them.
            whole = CODE.sub("", page.read_text(encoding="utf-8"))
            for embed, name in WIKILINK.findall(whole):
                name = name.strip()
                suffix = PurePosixPath(name).suffix.lower()
                if name and not embed and suffix in ("", ".md"):
                    slug(name, f"[[{name}]]")
            for key in link_keys:
                for value in front.get(key, []):
                    if SLUG.fullmatch(value):
                        slug(value, f"{key}: {value}")
            for value in front.get(raw_key, [])[:1]:
                self.sources.add(page)
                try:
                    target = local_path(root, value)
                except ValueError:
                    target = None
                if target is None or not target.is_file():
                    self.broken.append({"page": self.rel(page), "link": f"{raw_key}: {value}"})
                    continue
                self.cites[page].add(target)
                declared = (front.get(sha_key) or [""])[0]
                if DIGEST.fullmatch(declared):
                    self.sha[target] = declared
                    if file_hash(target) != declared:
                        self.changed.append(self.rel(target))

    def rel(self, path):
        return path.relative_to(self.root).as_posix()

    def cited_by(self, page, sources_only=False):
        """Raw files a page cites directly or through one linked page.

        With sources_only, the linked page must be a source page: one that stands for a raw file.
        """
        found = set(self.cites[page])
        for target in self.links[page]:
            if target in self.sources or not sources_only:
                found |= self.cites[target]
        return found


def lint(root, args):
    wiki_dir, raw_dir = local_path(root, args.wiki), local_path(root, args.raw)
    if not wiki_dir.is_dir():
        raise ValueError("wiki directory not found")
    wiki = Wiki(root, wiki_dir, raw_dir, args.link_keys.split(","), args.raw_key, args.sha_key)
    pages, index, rel = wiki.pages, wiki.index, wiki.rel
    knowledge = [p for p in pages if p != index and p not in wiki.sources]
    knowledge_set = set(knowledge)

    inbound, from_knowledge = Counter(), Counter()
    for page, targets in wiki.links.items():
        for target in targets:
            inbound[target] += 1
            if page in knowledge_set:
                from_knowledge[target] += 1
    orphans = [p for p in pages if p != index and not inbound[p]]
    weak = [p for p in knowledge if inbound[p] and not from_knowledge[p]] if len(knowledge) > 1 else []
    unreachable = []
    if index in wiki.links:
        seen, queue = {index}, deque([index])
        while queue:
            for target in wiki.links[queue.popleft()] - seen:
                seen.add(target)
                queue.append(target)
        unreachable = [p for p in pages if p not in seen]
    ungrounded = [p for p in pages if p != index and not wiki.cited_by(p)]

    changed, sealed = list(wiki.changed), {rel(p) for p in wiki.sha}
    manifest = local_path(root, args.manifest)
    if manifest.is_file():
        entries = read_object(manifest, 1).get("paths")
        if not isinstance(entries, dict):
            raise ValueError("invalid manifest")
        changed += [name for name, digest in sorted(entries.items())
                    if file_hash(local_path(root, name)) != digest]
        sealed |= set(entries)

    cited = set().union(*wiki.cites.values()) if pages else set()
    wiki_bytes = sum(p.stat().st_size for p in pages)
    raw_text = sum(p.stat().st_size for p in wiki.raws if p.suffix.lower() in TEXT_SUFFIXES)
    knowledge_links = sum(len(wiki.links[p] & knowledge_set) for p in knowledge)
    return {
        "errors": {"broken_links": wiki.broken, "raw_changed": sorted(set(changed))},
        "warnings": {
            "missing_index": index not in wiki.links,
            "ambiguous_links": wiki.ambiguous,
            "orphan_pages": [rel(p) for p in orphans],
            "unreachable_pages": [rel(p) for p in unreachable],
            "weakly_linked_pages": [rel(p) for p in weak],
            "ungrounded_pages": [rel(p) for p in ungrounded],
            "raw_unsealed": [rel(p) for p in wiki.raws if rel(p) not in sealed],
        },
        "stats": {
            "pages": len(pages),
            "source_pages": len(wiki.sources),
            "knowledge_pages": len(knowledge),
            "wiki_links": sum(len(targets) for targets in wiki.links.values()),
            "knowledge_links": knowledge_links,
            "links_per_knowledge_page": round(knowledge_links / len(knowledge), 2) if knowledge else None,
            "most_linked": [{"page": rel(p), "inbound": n} for p, n in inbound.most_common(3)],
            "raw_files": len(wiki.raws),
            "raw_cited": len(cited),
            "wiki_bytes": wiki_bytes,
            "source_page_bytes": sum(p.stat().st_size for p in wiki.sources),
            "raw_text_bytes": raw_text,
            "wiki_to_raw_text_ratio": round(wiki_bytes / raw_text, 2) if raw_text else None,
        },
    }


def check_citation(root, wiki, row):
    if not isinstance(row, dict):
        raise ValueError("a record must be an object")
    page, raw = [local_path(root, row[k]) for k in ("page", "raw")]
    if page not in wiki.links:
        raise ValueError("page is not a page of this wiki")
    digest = row["sha256"]
    if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
        raise ValueError("invalid raw SHA-256")
    if file_hash(raw) != digest:
        raise ValueError("raw file missing or digest changed")
    if raw not in wiki.cited_by(page, sources_only=True):
        raise ValueError("page does not link to the declared raw file")
    if "quote" in row:
        quote = row["quote"]
        if not isinstance(quote, str) or not quote.strip() or quote not in raw.read_text(encoding="utf-8"):
            raise ValueError("declared excerpt not found in raw UTF-8 text")


def compare(before, after):
    """Two lint reports side by side, so a run reports measured changes rather than remembered ones."""
    old, new = [json.loads(f.read_text(encoding="utf-8-sig")) for f in (before, after)]

    def numbers(report):
        found = {k: v for k, v in report["stats"].items()
                 if isinstance(v, (int, float)) and not isinstance(v, bool)}
        for group in ("errors", "warnings"):
            for key, value in report[group].items():
                found[key] = len(value) if isinstance(value, list) else int(bool(value))
        return found

    def entries(report, group, key):
        value = report[group].get(key)
        return {json.dumps(v, ensure_ascii=False, sort_keys=True) for v in value} if isinstance(value, list) else set()

    was, now = numbers(old), numbers(new)
    moved = {}
    for group in ("errors", "warnings"):
        for key in new[group]:
            gone = entries(old, group, key) - entries(new, group, key)
            came = entries(new, group, key) - entries(old, group, key)
            if gone or came:
                moved[key] = {"resolved": sorted(map(json.loads, gone), key=str),
                              "new": sorted(map(json.loads, came), key=str)}

    def cell(key):
        return str(now.get(key)) if was.get(key) == now.get(key) else f"{was.get(key)} → {now.get(key)}"

    columns = ("knowledge_links", "links_per_knowledge_page", "weakly_linked_pages",
               "broken_links", "raw_changed", "wiki_bytes")
    return {
        "numbers": {k: {"before": was.get(k), "after": now[k]} for k in now},
        "changed": [k for k in now if was.get(k) != now[k]],
        "entries": moved,
        "columns": list(columns),
        "row": "| " + " | ".join(cell(k) for k in columns) + " |",
    }


def run(args):
    if args.command == "compare":
        return compare(args.before, args.after)
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be an existing directory")
    if args.command == "lint":
        return lint(root, args)
    if args.command == "snapshot":
        names = []
        for name in args.paths:
            path = local_path(root, name)
            names += [p.relative_to(root).as_posix() for p in tree(path)] if path.is_dir() else [name]
        return {"version": 1, "paths": {name: file_hash(local_path(root, name)) for name in names}}
    if args.command == "basis":
        paths = read_object(args.receipt, 1).get("paths")
        if not isinstance(paths, dict) or not paths:
            raise ValueError("empty or invalid snapshot")
        for name, expected in paths.items():
            if expected is not None and (not isinstance(expected, str) or not DIGEST.fullmatch(expected)):
                raise ValueError("invalid snapshot digest")
            if file_hash(local_path(root, name)) != expected:
                raise ValueError("selected path changed since capture: " + name)
        return {"basis_matches": len(paths)}
    records = read_object(args.receipt, 2).get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("no evidence records to verify")
    wiki_dir = local_path(root, args.wiki)
    if not wiki_dir.is_dir():
        raise ValueError("wiki directory not found")
    wiki = Wiki(root, wiki_dir, local_path(root, args.raw), args.link_keys.split(","), args.raw_key, args.sha_key)
    for number, row in enumerate(records, 1):
        try:
            check_citation(root, wiki, row)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise ValueError(f"record {number}: {exc}") from exc
    return {"verified_citations": len(records)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("snapshot", "basis", "verify", "lint"):
        command = commands.add_parser(name)
        command.add_argument("root", type=Path)
        if name == "snapshot":
            command.add_argument("paths", nargs="+")
            continue
        if name != "lint":
            command.add_argument("receipt", type=Path)
        if name in ("verify", "lint"):
            command.add_argument("--wiki", default="wiki")
            command.add_argument("--raw", default="raw")
            command.add_argument("--link-keys", default="sources,supports,related",
                                 help="front matter keys that list page slugs")
            command.add_argument("--raw-key", default="raw_path")
            command.add_argument("--sha-key", default="raw_sha256")
        if name == "lint":
            command.add_argument("--manifest", default="manifest.json")
    command = commands.add_parser("compare")
    command.add_argument("before", type=Path)
    command.add_argument("after", type=Path)
    args = parser.parse_args()
    # Paths may be non-ASCII; keep redirected output readable as UTF-8 on every platform.
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = run(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if args.command == "lint" and any(result["errors"].values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
