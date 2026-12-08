# 校验工具

`scripts/verify_chain.py` 只读不写，使用 Python 3.9+ 标准库。除 `compare` 外，子命令的第一个参数都是库根目录，下面写作 `KB`。在 Windows 上把 `python3` 换成 `python`。

库有自带的校验工具时，完整性以它为准。这个工具补充的是连接度：知识页之间连了多少、哪些页只能从索引进入。

## 工具认哪些链接

- 普通的相对 Markdown 链接，例如本页指向 `[运行约定](operations.md)` 的写法
- 双链：`[[slug]]`、`[[slug|显示文字]]`、`[[目录/slug]]`。按文件名匹配，不分大小写。`![[图片.png]]` 这类嵌入不检查。
- frontmatter 里列出页面 slug 的键，默认是 `sources`、`supports`、`related`，用 `--link-keys` 修改。
- frontmatter 里的 `raw_path` 和 `raw_sha256`（用 `--raw-key`、`--sha-key` 修改）。带 `raw_path` 的页面算作**来源页**，其余页面（索引除外）算作**知识页**。

代码块和行内代码里的链接不计。`wiki/log.md` 不参与体检：它不算页面，里面的链接也不算入口。

## lint：整库体检

```sh
python3 scripts/verify_chain.py lint "$KB"
```

默认检查 `KB/wiki`、`KB/raw` 和 `KB/manifest.json`，目录名不同时用 `--wiki`、`--raw`、`--manifest` 指定。输出一份 JSON：

| 字段 | 含义 | 怎么处理 |
|---|---|---|
| `errors.broken_links` | 链接、双链或 frontmatter 引用指向不存在的页面或文件，或指到了库外 | 必须修 |
| `errors.raw_changed` | 原件与登记的指纹不一致，或已丢失 | 必须查清，原件不该变 |
| `warnings.orphan_pages` | 没有任何页面链接到它，索引也没有 | 找入口，或删除 |
| `warnings.unreachable_pages` | 从 `index.md` 沿链接走不到 | 接进索引或相关页面 |
| `warnings.weakly_linked_pages` | 知识页只被索引或来源页链接，没有别的知识页指向它 | 养旧的首选目标：找出它和哪些页有关系 |
| `warnings.ungrounded_pages` | 页面自己没有引用原件，它链接的页面也没有 | 补出处，或标明未证实。这项为空不代表正文都有依据：页面引用了一份只是提到过它的原件，也算有出处 |
| `warnings.ambiguous_links` | 双链的 slug 对应多个文件 | 改名或写全路径 |
| `warnings.raw_unsealed` | 原件没有登记指纹（manifest 和来源页里都没有） | 登记 |
| `warnings.missing_index` | 缺 `index.md` | 补上 |

`stats` 里值得每次记进 log 的几项：

- `knowledge_links` 和 `links_per_knowledge_page`：知识页之间的连接数和平均值。这是观察值，不是目标。一条连接有没有用，要看它是否让某个问题少走一步。
- `most_linked`：入链最多的三页。连接过度集中在一页，说明其余页面之间还没有连起来。
- `wiki_to_raw_text_ratio`：wiki 体积与原件正文（md、txt、字幕）体积之比。持续接近或超过 1，说明在抄录而不是汇总。`source_page_bytes` 是其中来源页占的部分。

有 errors 时退出码为 1，只有 warnings 时为 0。

## compare：一轮前后的变化

```sh
python3 scripts/verify_chain.py lint "$KB" > "$KB/dream/lint-before.json"   # 开始时
python3 scripts/verify_chain.py lint "$KB" > "$KB/dream/lint-after.json"    # 结束时
python3 scripts/verify_chain.py compare "$KB/dream/lint-before.json" "$KB/dream/lint-after.json"
```

输出每个数字的前后值，以及每类问题里新出现和已解决的条目。`row` 字段是一行现成的 Markdown 表格，对应回顾页趋势表的各列（日期和未答待决两列自己补）。log 和回顾页里的数字都从这里取。

## snapshot 和 basis：指纹

```sh
python3 scripts/verify_chain.py snapshot "$KB" raw > manifest.new.json
python3 scripts/verify_chain.py basis "$KB" manifest.json
```

`snapshot` 输出所给文件的 SHA-256，给的是目录时展开其中全部文件，不存在的文件记为 `null`。`basis` 检查一份快照里的文件此刻是否仍与记录一致。

用 `manifest.json` 登记指纹的库，更新顺序是：先用 `basis` 确认旧 manifest 里的原件都没变，再对 `raw` 重新 `snapshot`，用新文件替换 `KB/manifest.json`。直接重新生成会把被改动过的原件当成正常状态登记进去。

改页面前也可以先对目标页做一次 `snapshot`，写入前用 `basis` 确认没有别的进程动过它。

## verify：核对本次引用

```sh
python3 scripts/verify_chain.py verify "$KB" receipt.json
```

回执登记本次运行里需要逐字可靠的引用：

```json
{
  "version": 2,
  "records": [
    {
      "page": "wiki/topics/label-trial.md",
      "raw": "raw/decision.md",
      "sha256": "be03d668…（64 位小写十六进制）",
      "quote": "Use waterproof labels on the north bed only."
    }
  ]
}
```

每条记录检查三件事：原件的指纹与 `sha256` 一致；页面直接引用了这份原件，或链接到了代表它的来源页；`quote`（可选）是原件里实际存在的片段。

## 工具管不了的事

工具确认的是文件完整和链接存在。原话是否足以支持页面上的结论、归属是否正确、两张页面是否重复或矛盾、一条连接有没有意义，需要读内容来判断。原件和指纹被一并改写时，工具也看不出来，所以库最好在版本控制里。
