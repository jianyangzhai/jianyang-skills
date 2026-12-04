# 本地来源链校验工具

在 Skill 目录运行。示例中的 `KB` 是自选知识库根目录，`RUN` 是该次运行记录目录。脚本读取明确给出的路径，写前快照由调用者重定向保存。

```sh
python3 scripts/verify_chain.py snapshot "$KB" raw/new.md wiki/sources/new.md wiki/topics/trial.md > "$RUN/before.json"
python3 scripts/verify_chain.py basis "$KB" "$RUN/before.json"
python3 scripts/verify_chain.py verify "$KB" "$RUN/receipt.json"
```

`snapshot` 记录现有文件的 SHA-256，新目标用 JSON null。把快照保存在 staging 外。真正写入时，在目标库的锁或事务中重新检查基线再替换；单独运行 `basis` 只证明检查那一刻的字节。

`receipt.json` 的 `version` 为 1，`records` 含一个或多个证据项。每项提供相对根目录的 `topic`、`source`、`raw` 和可信原件的 `sha256`。可选 `quote` 须是原件中实际存在的 UTF-8 片段。来源页须有单独一行 `SHA-256: <64位小写十六进制>`。主题页链接来源页，来源页链接原件，使用普通相对 Markdown 链接。三条完整示例见[练习回执](../examples/label-trial/receipt.json)。

每次验证成功退出码为 0；目标冲突、缺文件、断链、原件变化或引文缺失会返回非零。工具只覆盖回执里选定的链。回执和来源若被一并改写，工具本身无法证明原始出处；保管可信的写前版本。归属判断、证据是否足以支持结论、整个库的索引和回归结果，需要分别核验。
