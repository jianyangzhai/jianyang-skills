# Dream Memory Wiki

[中文说明](README.zh-CN.md) · [Skill instructions](SKILL.md)

Dream is sleep-time consolidation for an agent. Between sessions it looks back over past conversations and maintains a local Markdown wiki. The layout follows Karpathy's LLM Wiki (immutable `raw/`, agent-maintained `wiki/`, one `SCHEMA.md`), and the method follows Anthropic's [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory). The instructions are written in Chinese; the bundled example and tool output are in English.

Each run does two things:

1. **Ingest**: read the conversations added since the last run, the user's own words first, and file decisions, corrections, preferences and lessons into the wiki, linked to the pages already there.
2. **Tend**: pick one region of existing pages, check it against the original records, merge duplicates and add missing links. Run it regularly and the links get denser each time.

The aim is a wiki that is more correct, faster to query and better connected, so the next session does not ask you to explain the background again.

Every run updates one review page, `dream/REVIEW.md`: what changed, one change for you to spot-check, the decisions it needs from you, and a trend line. Deletions and merges wait for your answer, and after three runs nobody has looked at, it stops writing and only reports.

## Design principles

These come from Anthropic's article and Karpathy's LLM Wiki. They are the baseline this Skill uses to judge whether a run did the right thing.

| Principle | What it means |
|---|---|
| Memory is a prediction about the future | Write only what a later session will need and cannot read back from the environment. State that is easy to look up in the original project does not need storing. |
| Raw records are the ground truth | The first job of dreaming is to check notes against the original records and correct what is wrong or outdated. |
| A wiki must abstract | A wiki gathers and links; it does not mirror its sources. The article gives a failure case where the wiki grew to 1.77 times its source and abstracted nothing. |
| Links are the map | Orphan pages, broken links and duplicate pages are defects, and periodic health checks fix them. |
| The top layer stays small | The layer loaded into every session should be as short as possible. Details move down and leave a link behind. |
| State the purpose, not the procedure | In the article, one fixed rule ("record only failures") cut Opus 5's gain from memory by 0.234. For strong models, saying what memory is for works better than prescribing steps. |
| Fit the goal | Each wiki needs one sentence on who it serves and which questions it answers. The dreaming instructions themselves can be revised after failures. |

## Install

```sh
DISABLE_TELEMETRY=1 npx skills add https://github.com/jianyangzhai/jianyang-skills --skill dream-memory-wiki
```

## Use

Be present for the first run. You and the agent write `SCHEMA.md` together: who the wiki serves, which sources it may read, and where it lives. A starting prompt:

> Use `$dream-memory-wiki` to start a memory wiki in `<directory>` from `<transcript location>`. Show me a draft SCHEMA and the first candidates before writing anything.

After that, schedule it with your host's scheduler, for example three times a week. Installing the Skill starts no background process.

## Checker

`scripts/verify_chain.py` is read-only and uses the Python 3.9+ standard library. `lint` checks the whole wiki for broken links, orphan pages, raw-file integrity and size ratio. `verify` checks the citations a run recorded. Try it on the [synthetic example](examples/label-trial/README.md) from this directory:

```sh
python3 scripts/verify_chain.py lint examples/label-trial
```

The checker confirms that files are intact and links exist. Whether a quote supports the conclusion still takes reading.

## Documentation

[Wiki structure](references/knowledge-model.md) · [Operations](references/operations.md) · [Retrieval checks](references/retrieval.md) · [Checker](references/checker.md) · [Review loop](references/review-loop.md) · [SCHEMA template](references/schema-template.md)

MIT license.
