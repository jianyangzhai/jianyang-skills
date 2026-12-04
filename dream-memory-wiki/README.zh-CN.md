# Dream · 增量记忆整理

[English](README.md) · [Skill 入口](SKILL.md)

适合需要跨会话接续的知识库。一次讨论中“提出过”、后来“同意做”、最后“交付了”，常常会被压缩成一句错误的“做完了”。Dream 把不同阶段接回原始证据，让下次提问能从正确的位置继续。

## 安装和试用

```sh
DISABLE_TELEMETRY=1 npx skills add https://github.com/jianyangzhai/jianyang-skills --skill dream-memory-wiki
```

试着说：“用 `$dream-memory-wiki` 预览我指定的这批记录。哪条旧结论应该改？依据是什么？还有哪件事没证实？”

[苗圃练习](examples/label-trial/README.md)给出三份虚构记录和一张整理后的主题页。在 Skill 目录运行下列命令，应得到三条通过检查的来源链。

```sh
python3 scripts/verify_chain.py verify examples/label-trial examples/label-trial/receipt.json
```

Skill 本身提供选材、历史合并、检索验收和断点恢复的方法。可选校验工具使用 Python 3.9+ 标准库，只读本机指定文件。实际写入沿用目标库的事务、索引和验证工具；定时运行使用宿主已有调度器，由使用者另行启用。

[证据分层](references/knowledge-model.md) · [运行约定](references/operations.md) · [如何评测真实使用](references/retrieval.md) · [校验工具格式](references/checker.md)。本包采用公开合集的 MIT 许可证。
