"""Read-only checks for a selected set of local Dream files (Python 3.9+)."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit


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


def read_object(file):
    obj = json.loads(file.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or obj.get("version") != 1:
        raise ValueError("expected a version 1 JSON object")
    return obj


def links_to(text, page, target, root):
    # Plain relative Markdown links, optionally enclosed in angle brackets.
    for match in re.finditer(r"\[[^\]\n]*\]\((?:<([^>\n]+)>|([^\s()]+))\)", text):
        link = urlsplit(match.group(1) or match.group(2))
        if link.scheme or link.netloc or link.query or not link.path:
            continue
        value = unquote(link.path)
        if Path(value).is_absolute() or "\\" in value:
            continue
        # Walk the actual path, rejecting symlink detours and exits from the root.
        current = page.parent
        for part in PurePosixPath(value).parts:
            current = current.parent if part == ".." else current / part
            if not current.is_relative_to(root) or current.is_symlink():
                break
        else:
            if current == target:
                return True
    return False


def check_chain(root, row):
    if not isinstance(row, dict):
        raise ValueError("a record must be an object")
    topic, source, raw = [local_path(root, row[k]) for k in ("topic", "source", "raw")]
    if len({topic, source, raw}) != 3:
        raise ValueError("topic, source and raw must be distinct files")
    digest = row["sha256"]
    if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("invalid raw SHA-256")
    if file_hash(raw) != digest:
        raise ValueError("raw file missing or digest changed")
    topic_text, source_text = [path.read_text(encoding="utf-8") for path in (topic, source)]
    if not links_to(topic_text, topic, source, root):
        raise ValueError("topic does not link to the declared source")
    if not links_to(source_text, source, raw, root):
        raise ValueError("source does not link to the declared raw file")
    if not re.search(r"(?im)^SHA-256:[ \t]*" + digest + r"[ \t]*$", source_text):
        raise ValueError("source digest line is missing or differs")
    if "quote" in row:
        quote = row["quote"]
        if not isinstance(quote, str) or not quote.strip() or quote not in raw.read_text(encoding="utf-8"):
            raise ValueError("declared excerpt not found in raw UTF-8 text")


def run(args):
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be an existing directory")
    if args.command == "snapshot":
        paths = {name: file_hash(local_path(root, name)) for name in args.paths}
        return {"version": 1, "paths": paths}
    data = read_object(args.receipt)
    if args.command == "basis":
        paths = data.get("paths")
        if not isinstance(paths, dict) or not paths:
            raise ValueError("empty or invalid snapshot")
        for name, expected in paths.items():
            if expected is not None and (not isinstance(expected, str) or not re.fullmatch("[a-f0-9]{64}", expected)):
                raise ValueError("invalid snapshot digest")
            if file_hash(local_path(root, name)) != expected:
                raise ValueError("selected path changed since capture: " + name)
        return {"basis_matches": len(paths)}
    records = data.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("no evidence records to verify")
    for number, row in enumerate(records, 1):
        try:
            check_chain(root, row)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            raise ValueError(f"record {number}: {exc}") from exc
    return {"verified_chains": len(records)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("snapshot", "basis", "verify"):
        command = commands.add_parser(name)
        command.add_argument("root", type=Path)
        if name == "snapshot":
            command.add_argument("paths", nargs="+")
        else:
            command.add_argument("receipt", type=Path)
    try:
        print(json.dumps(run(parser.parse_args()), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
