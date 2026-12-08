# Dream · 记忆 wiki 的离线整理

[English](README.md) · [Skill 入口](SKILL.md)

Dream 是给 agent 用的"睡眠整理"：在会话之间回头看已经发生的对话，维护一个本地 Markdown wiki。结构沿用 Karpathy 的 LLM Wiki（不可变的 `raw/`、agent 维护的 `wiki/`、一份 `SCHEMA.md`），做法参考 Anthropic 的 [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory)。

每次运行做两件事：

1. **接新**：读上次之后的新对话，优先读用户自己说的话，把决定、纠正、偏好和教训存进 wiki，并接到已有页面上。
2. **养旧**：挑一片已有页面，对照原话纠错、合并重复、补上连接。定期运行，连接一次次变密。

目标是让 wiki 更对、查得更快、更连通，下一次会话不必让你重讲背景。

每次运行都会更新一页回顾 `dream/REVIEW.md`：这一轮改了什么、一处请你抽查的改动、需要你拿主意的事和趋势数字。删除、合并这类改动先问你；连续 3 轮没人看，它就停下来只读不写。

## 设计原则

这些原则来自 Anthropic 的文章和 Karpathy 的 LLM Wiki，是这个 Skill 判断"做得对不对"的基准。

| 原则 | 含义 |
|---|---|
| 记忆是对未来的预测 | 只写未来会用到、且环境里读不回来的东西；原项目里随手能查到的状态不必存 |
| 原件是事实基准 | dreaming 的第一个作用是拿笔记去对原始记录，纠正写错或过时的内容 |
| wiki 必须有抽象 | wiki 要汇总和连接，不能镜像原件；文章里有个失败例子，wiki 长到原料的 1.77 倍，等于什么都没抽象 |
| 链接就是地图 | 孤立页、断链、重复页都是缺陷，要靠周期性体检修掉 |
| 顶层要小 | 每次会话自动加载的那层越短越好，细节下沉并留链接 |
| 讲目的，不讲做法 | 文章里一条固定规则（"只记录失败"）让 Opus 5 的记忆收益掉了 0.234；对强模型，说清记忆是干什么的比规定步骤有效 |
| 按目标定制 | 每个库要有一句"这个 wiki 为谁、为什么问题服务"，dreaming 指令本身也可以根据失败来迭代 |

## 安装

```sh
DISABLE_TELEMETRY=1 npx skills add https://github.com/jianyangzhai/jianyang-skills --skill dream-memory-wiki
```

## 使用

第一次运行需要你在场，和 agent 一起写好 `SCHEMA.md`：这个库为谁服务、读哪些来源、放在哪里。可以这样开始：

> 用 `$dream-memory-wiki` 在 `<目录>` 建一个记忆库，来源是 `<会话记录位置>`。先给我看 SCHEMA 草稿和第一批候选，不要落盘。

之后交给宿主的调度器定时运行，例如每周三次。安装这个 Skill 不会启动任何后台任务。

## 校验工具

`scripts/verify_chain.py` 只读不写，使用 Python 3.9+ 标准库。`lint` 检查整个库的断链、孤立页、原件完整性和体积比，`verify` 核对一次运行登记的引用。在 Skill 目录试一下[虚构案例](examples/label-trial/README.md)：

```sh
python3 scripts/verify_chain.py lint examples/label-trial
```

工具确认文件完整和链接存在；原话是否足以支持结论，仍然要读内容来判断。

## 文档

[知识库结构](references/knowledge-model.md) · [运行约定](references/operations.md) · [检索验收](references/retrieval.md) · [校验工具](references/checker.md) · [人工回路](references/review-loop.md) · [SCHEMA 模板](references/schema-template.md)

MIT 许可证。
