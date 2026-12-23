# 分支清理记录（2026-12-23）

Owner 于 2026-12-23 批准按清单清理六个仓库的非永久分支：共 331 个，删除 314 个，保留 17 个。
本目录是清理前的清点快照，不是当前 policy 权威；规则见 [`docs/branch-policy.md`](../../docs/branch-policy.md) §10、§12。

[`branches.tsv`](branches.tsv) 逐个列出分支、清理前的 head SHA、处理和理由：

| reason | 数量 | 含义 |
|---|---|---|
| `merged` | 297 | head 提交是永久分支的祖先 |
| `upstream-copy` | 12 | fork 时从 `fcitx5-android/fcitx5-android` 带来的分支 |
| `closed-pr` | 5 | PR 已了结，改动仍由 GitHub 的 `refs/pull/<n>/head` 保留 |
| `unique-no-pr` | 15 | 保留：有永久分支没有的提交，且没有本仓库 PR 引用 |
| `named-in-docs`、`named-in-workflow` | 2 | 保留：文档或 workflow 说明按名字引用 |

§12 核对范围：永久分支祖先关系、open PR 的 base 与 head、六个仓库默认分支中的文件，以及 PR 和 release 正文中的分支链接。
fusion-controller PR #88 正文链接了一个待删分支，其内容在 `main` 中。本机 worktree 未核对；删除远端分支不改动本地分支和文件。

删除时逐个比对 head SHA，与清单不符的分支跳过。恢复：`git push origin <head_sha>:refs/heads/<branch>`。
