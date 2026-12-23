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

## 第一批结果

六个仓库远端分支由 339 个减至 25 个。按清单分 15 批删除 314 个，跳过 0 个，已不存在 0 个。
8 个永久分支和 17 个 `KEEP` 分支的 SHA 均未变，51 个 tag 未变。Android 和 addons 均无新增 Actions 运行。

## 第二批授权（2026-12-23）

Owner 从第一批的 17 个 `KEEP` 分支中另行批准清理下列 15 个远端分支。Android 继续保留
`contribution/signed-rc-workflow` 和 `contribution/debug-signing-identity`。原清单保持不变。
七个 annotated tag 已逐一核对远端 tag 对象和目标提交。快照仅供参考，不再维护。今后若向上游提交，从届时的主干重新准备。

本表记录授权。须等本次文档 PR 合并后再删除，删除前复核 tag、远端 head 和 open PR，按表中 SHA 限定删除。
本地分支和 worktree 保留。

| 仓库 | 分支 | head SHA | tag | 理由 |
|---|---|---|---|---|
| fcitx5-android | `contribution/asr-core-system-upstream` | `c2a3a5373f66e95cfbc69a8d91eee2f81bb50b2c` | `archive/upstream-asr-core-c2a3a537` | 保留系统 ASR 核心提案 |
| fcitx5-android | `contribution/asr-upstream` | `b6f458f8498f822066af12edc38005f26a21f9f5` | `archive/upstream-asr-b6f458f8` | 保留 ASR 提案 |
| fcitx5-android | `contribution/dictionary-manager` | `7b44637540eef01943ad0500aad2d06633206361` | `archive/upstream-dictionary-manager-v1-7b446375` | 保留词库管理第一版提案 |
| fcitx5-android | `contribution/dictionary-manager-upstream-v2` | `0c3b32c95239043b9c931e1e6906c86731b65a43` | `archive/upstream-dictionary-manager-v2-0c3b32c9` | 保留词库管理第二版提案 |
| fcitx5-android | `contribution/fusion-enhanced-identity-naming-r8` | `bb6f88a54b1a2d353225a256833ec42ba15cefdd` | `no tag` | 提交已在 `fusion` |
| fcitx5-android | `contribution/toolbar-upstream` | `cf9a45b72db5710de0acb8579815070430ad126e` | `archive/upstream-toolbar-cf9a45b7` | 保留工具栏提案 |
| fcitx5-chinese-addons | `contribution/moqi-upstream` | `4c1a93d28bf1fec474c58f8fd2a88a90fc24ef48` | `no tag` | 与已归档的 MoQi v2 文件树相同 |
| fcitx5-chinese-addons | `contribution/moqi-upstream-v2` | `ad4398c1252e4ad508b99e4300a4c3a1a7f1a59a` | `archive/upstream-moqi-v2-ad4398c1` | 保留 MoQi 验证快照，产品仍为 downstream-only |
| fcitx5-chinese-addons | `feature/mixed-input-r4-productization` | `644205f6626011b37a0e1cc7fa789e00020e453d` | `no tag` | 测试 workflow 所用提交已在 `fusion` |
| fcitx5-chinese-addons | `prep/upstream-standardpaths-localedir` | `6cb6ce96da73514f82a7ae4d570a8fe6886e022e` | `no tag` | `git cherry` 确认 StandardPaths 补丁已在 `fusion`，两个未匹配提交均在上游 `master` |
| fusion-controller | `contribution/dictionary-build-upstream` | `508e93db417371accad2aacc07ba2e63f7d96639` | `no tag` | 旧词库构建提案不再推进 |
| fusion-controller | `feature/x-asr-model-integration` | `342a4670b78d591897960dd5251731bd99f6f190` | `no tag` | 旧 X-ASR 集成记录不再单独维护 |
| fusion-controller | `phase5c-dictionary-manager` | `4a05d61db1d802889055b736ba0b00c284c94a10` | `no tag` | 旧词库管理阶段记录不再单独维护 |
| fusion-controller | `tools/wanxiang-libime-build` | `0294bd3a4cb04942752bc4c336010d2c8e774d49` | `archive/wanxiang-libime-build-0294bd3a` | 保留词库构建研究及 PoC |
| fusion-windows | `feature/stage3c1-ordered-settlement-poc` | `5794a36a6339d37b71aadb4c5d3828930252a4e2` | `no tag` | 早期有序结算 PoC 不再单独维护 |

推送本仓库的研究快照 tag 时，GitHub 记录了 [Actions 运行 51320813536](https://github.com/choicky/fusion-controller/actions/runs/51320813536)。
归档提交 `0294bd3a` 的 `.github/workflows/analyze-pinyin-overlap-fixed.yml` 第 36–37 行断行导致 YAML 无效。
该文件不在 `main`。运行在解析阶段失败，执行 0 个 job，生成 0 个 artifact。Owner 已审核并接受此结果。

## 第三批授权（2026-12-23）

[Android PR #33](https://github.com/choicky/fcitx5-android/pull/33) 已合入 `fusion`（`940070cd`）。
签名流程已在主干重新实现。[Test APK](https://github.com/choicky/fcitx5-android/actions/runs/51332941313)
验证了 D064 证书及当前 addons gitlink。未运行 Release APK。

Owner 批准在本记录合并后删除 Android 最后两个非永久远端分支。保留原始清单、本地分支和 worktree。
删除前逐项复核 [§12](../../docs/branch-policy.md#12-删除前-cleanup-不变量清单)，确认远端归档标签的可达性，
并按下表的完整 head SHA 限定删除。

| 分支 | head SHA | 保留方式 |
|---|---|---|
| `contribution/signed-rc-workflow` | `5f50c64cea5af7d5f2a939b0ab3d8c0cf214f7e4` | 先建立 annotated tag `archive/signed-rc-workflow-5f50c64c`，保留[首发验收记录](../../docs/first-release-rc-validation.md)引用的 `45000477` 和分支末次提交 |
| `contribution/debug-signing-identity` | `531e80b9f0d793daa93db9c23af6b0c24b763609` | 已由 `archive/d074-aprime-r6-android-dc5b6c15` 覆盖，无需新标签 |
