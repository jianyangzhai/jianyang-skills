# 锦囊 (Jinnang)

[中文](README.md) · [All 15 prompts](SKILL.md)

Two fixes in, and the same bug keeps coming back? Type `/jinnang` in the conversation where you're working. Your assistant suggests 2–4 ways to approach the problem and shows both the base prompt and a version tailored to your case. Pick one, combine a few, edit the wording, or suggest a direction of your own. The assistant acts once you confirm the wording and scope.

Jinnang was inspired by prompts from 数字生命卡兹克 (Khazix). Jianyang Zhai designed the workflow for opening the collection on request and choosing the wording together. He also rewrote the prompts for this public edition. [Khazix's ten prompts for working with agents](https://x.com/Khazix0918/status/2122268349707219333)

<!-- attribution:start -->
Built and maintained by [Jianyang Zhai](https://github.com/jianyangzhai) · [@jianyangzhai](https://github.com/jianyangzhai) · [jianyang-skills](https://github.com/jianyangzhai/jianyang-skills)
<!-- attribution:end -->

## Install

```bash
DISABLE_TELEMETRY=1 npx skills add https://github.com/jianyangzhai/jianyang-skills --skill jinnang
```

You can also say “打开锦囊” to open the collection. The instructions are in Chinese and cover writing, research, and decisions as well as coding. Ask to see all the prompts if you'd like to make your own selection.

## When one click exports two files

> We added a debounce to the Export button and adjusted the delay twice. On a slow connection, one click still sometimes produces two files. /jinnang

The assistant might say, “We've adjusted the button twice. We still don't know where the second file first appears. I'd start with prompt 1 to locate that point.” Here are two options it could offer. The middle column reproduces the public edition's Chinese text.

| Direction | Base prompt | Wording for this bug |
|---|---|---|
| **1 · Isolate the smallest failure** | 挑一个最小的失败例子。写下它理应得到什么、实际得到什么，从两者第一次出现分歧的地方查起。先给我一个能区分两种解释的检查。 | Trace one click on a slow connection. We expect one file. Compare the request log with server job IDs to see whether the browser sent two requests or one request created two jobs. |
| **6 · Look for a counterexample** | 假如首选方案下周就失败，哪个今天能观察到的事实最能提前说明原因？用它检验首选方案和一个替代方案，再决定是否改主意。 | Assume a longer debounce still fails. Check whether a timeout triggers a retry. Use the same trace to compare extending the delay with having the server recognize a repeated export request. |

You could reply, “Use both. Start with prompt 1 and inspect the logs only. Let's discuss a code change once we know where the duplicate appears.” That tells the assistant what it can investigate and where to pause.

## Add a prompt

Choose the closest group and add a name, a base prompt the assistant can act on, and one observable sign that the prompt fits. “The same bug reproduces after two different fixes” gives the assistant something to recognize. Link external sources, label adaptations, and state any tool-specific assumptions. [Edit the collection](SKILL.md)

## Sources and license

- Prompts 1–10 draw on ten working prompts from 数字生命卡兹克 (Khazix). The public edition rewrites the prompts and describes when to use them. [Original post](https://x.com/Khazix0918/status/2122268349707219333)
- Prompt 11, checking another place for the same pattern, was inspired by Khazix's post about applying an insight elsewhere. [Original post](https://x.com/Khazix0918/status/2127636586569588762)
- Prompt 12, reporting changes as work progresses, was inspired by a GEMINI.md tip Khazix shared. [Original post](https://x.com/Khazix0918/status/2126294658431201385)
- Prompt 13 asks the assistant to surface conflicting evidence. Related reading comes from Google AI's research on context drift. [Google AI](https://dev.to/googleai/how-context-drift-impacts-your-ai-agents-1iph)
- Prompt 14 asks for a handoff note for the next conversation. Related reading comes from OpenRouter's analysis of long contexts. [OpenRouter](https://openrouter.ai/blog/tutorials/context-rot/)
- Prompt 15, working on independent parts and bringing back conclusions, was inspired by dynamic workflows shared by @adocomplete. [Original post](https://x.com/adocomplete/status/2127799202994405826)

The MIT license covers only this project's implementation and documentation. External works retain their respective rights. [License](LICENSE)
