# 锦囊 (Jinnang)

[中文](README.md) · [All 18 prompts](SKILL.md)

In *Romance of the Three Kingdoms*, Zhuge Liang gives Zhao Yun three brocade pouches to take with him. Each holds a set of instructions. Only when the moment comes to open one does he find out what to do next. I borrowed the name *jinnang* (锦囊, “brocade pouch”) for a collection of prompts I want close at hand when I get stuck.

Good prompts are easy to bookmark. Remembering which one to use after my coding assistant and I have “fixed” the same bug for the third time is another matter. As models get better, I think this is one of the moments when a question from a human can still change the outcome. 数字生命卡兹克 (Khazix) inspired me with a set of ten prompts for working with agents. I wanted a way to pull up the one that fits the problem in front of me. When I find another prompt worth keeping, I can add it to the collection. [Khazix's original post](https://x.com/Khazix0918/status/2122268349707219333)

I say this in the same conversation, replacing XX with whatever has us stuck.

> 我们当前的困难是 XX，打开锦囊

The assistant offers 2–4 options. For each one, I see the base prompt alongside a rewrite that names the bug, the evidence, or the fix we've already tried. I can pick one, combine several, change the wording, or give it my own direction. It proceeds once I confirm what I want it to do.

<!-- attribution:start -->
Built and maintained by [jianyang](https://github.com/jianyangzhai) · [jianyang-skills](https://github.com/jianyangzhai/jianyang-skills)
<!-- attribution:end -->

## Install

```bash
DISABLE_TELEMETRY=1 npx skills add https://github.com/jianyangzhai/jianyang-skills --skill jinnang
```

You can also type `/jinnang`. The instructions are in Chinese and cover writing, research, and decisions as well as coding. Ask to see the full collection if you want to browse.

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
- Prompt 16, asking one question at a time, and prompt 18, running a small test in place of more deliberation, were inspired by the Socratic questioning and minimal experiment prompts in Khazix's twelve everyday prompts. The public edition rewrites them. [Original article](https://x.com/Khazix0918/article/2090726395035156964)
- Prompt 17, making both sides as strong as they can be, was inspired by Khazix's two-sided steelman prompt. The public edition rewrites it. [Original post](https://x.com/Khazix0918/status/2089514899504607342)

The MIT license covers only this project's implementation and documentation. External works retain their respective rights. [License](LICENSE)
