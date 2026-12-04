# Dream Memory Wiki

[中文说明](README.zh-CN.md) · [Skill instructions](SKILL.md)

Use Dream when a long-running project has several versions of the same story. It turns authorized conversations, corrections and delivery records into a current topic page with a path back to the originals. The instructions are in Chinese; the included fixture and command output are in English.

In the fictional nursery trial, two labels were discussed, one was approved for the north bed, and three were installed. A later reader can find all three facts without mistaking an installation ticket for a rain test.

## Install and try

```sh
DISABLE_TELEMETRY=1 npx skills add https://github.com/jianyangzhai/jianyang-skills --skill dream-memory-wiki
```

Ask: “Use `$dream-memory-wiki` on the supplied sources and wiki. Preview which current conclusion would change, which old evidence still applies, and what remains unknown.”

From this Skill directory, verify the [synthetic example](examples/label-trial/README.md):

```sh
python3 scripts/verify_chain.py verify examples/label-trial examples/label-trial/receipt.json
```

It should report three verified chains. The optional checker uses Python 3.9+ and the standard library. It reads only explicitly supplied files and follows local relative Markdown links. It can [check a captured write basis](references/checker.md); evidence interpretation, write transactions and any scheduling belong to the host. Installation starts no background process.

[Operations and recovery](references/operations.md) · [Evidence model](references/knowledge-model.md) · [Retrieval and evaluation](references/retrieval.md). This package uses the public collection's MIT license.
