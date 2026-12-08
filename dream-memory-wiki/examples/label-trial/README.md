# 练习：苗圃的标签试验

这是一个虚构案例。原件是英文，因为随包的测试用它做固定样本。

`raw/` 里有三份先后到达的记录：[A 讨论](raw/discussion.md)、[B 决定](raw/decision.md)、[C 安装单](raw/installation.md)。想独立练习，先只读这三份，写出一段当前状态和一件仍然未知的事，再对照[事项页](wiki/topics/label-trial.md)。

| 下一次提问 | 怎么走 | 能得出什么 |
|---|---|---|
| 北侧现在用哪种标签，装了吗？ | 索引 → 事项页 → 安装单 | 已装三块防水标签 |
| 谁同意南侧也换掉？ | 事项页 → 决定的原话 | 没有人同意。只批准了北侧，南侧等试验后再定 |
| 淋雨后效果好吗？ | 事项页 → 安装单 | 现有记录只到安装，效果未知 |

这个例子只有"接新"。真实的库里，下一次 Dream 还会养旧，例如雨后检查的记录到达时，更新当前状态，并把"安装不等于验收"提炼成一张规则页。

## 运行检查

在 Skill 目录执行（Windows 上用 `python`）：

```sh
python3 scripts/verify_chain.py lint examples/label-trial
python3 scripts/verify_chain.py verify examples/label-trial examples/label-trial/receipt.json
```

`lint` 应该报告 errors 和 warnings 全空，2 个页面，3 份原件都被引用。`verify` 应该输出 `{"verified_citations": 3}`。

想看检查怎样失败，把这个目录复制一份再改：

- 改掉安装单里的数量：`lint` 报 `raw_changed`，`verify` 报指纹变化。
- 把事项页里指向决定的链接删掉：`verify` 报页面没有链接到声明的原件。
- 在 `wiki/topics/` 里新建一张没人链接的页面：`lint` 报 `orphan_pages`。

`lint` 输出里的 `wiki_to_raw_text_ratio` 在这里大于 1，因为三份原件加起来只有四百多字节。这个比值要等库长大以后才有参考价值。
