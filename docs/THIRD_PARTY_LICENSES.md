# Third-Party License Inventory

本文件用于跟踪项目直接使用、修改、分发或计划引入的第三方代码、数据和模型。它是工程合规清单，不替代最终发行前的法律审查。

原则：

- runtime license、model weights license、training-data provenance 分层记录，不互相推导；
- “可使用”不等于“可随 APK/模型目录再分发”；
- release 前按实际 SBOM、最终 artifact 与上游原始 LICENSE/NOTICE 再核验；
- 未核实项明确标记，不以平台 metadata 代替最终原始许可证文件。

| Component / artifact | Role | Current license evidence | Distribution status / obligation | Verification |
|---|---|---|---|---|
| fcitx5-android | Android IME base / modified fork | 项目自有源码 LGPL-2.1-or-later，链接 tinyasr 的 APK 整体 GPL-3.0 | 随附许可证和 notices，按 D099 提供完整对应源码及构建脚本 | 所有者已确认，自 v0.1.3-fusion.23 起适用 |
| [tinyasr engine](https://github.com/dkaraush/tinyasr/tree/8bdecc4d2bdd3eb53f3c7961372f8b102ea86dd0) | Android arm64 JNI runtime | GPL-3.0-or-later，另有上游应用商店许可 | 固定提交 `8bdecc4d2bdd3eb53f3c7961372f8b102ea86dd0`，随 APK 分发引擎，随发布附上实际构建源码子集及许可 | D099，独立审计未完成 |
| tinyasr zh INT4 | `zh.tzf.gz` | GPL-3.0-or-later；上游称主要使用 YODAS v3（CC BY 3.0）训练 | 与引擎同一提交，只允许应用从作者固定地址按需下载或用户导入，不打包、镜像或转托管权重 | D099，独立审计未完成 |
| [Silero VAD](https://github.com/snakers4/silero-vad/blob/master/LICENSE) | `silero_vad.onnx.gz` | MIT，Silero Team | 同一 tinyasr 提交，按需下载或导入，不打包、镜像或转托管 | D099，独立审计未完成 |
| fcitx5 | core | LGPL-2.1-or-later | 同上 | 已知；release 前复核 |
| Historical Qt settings client (2026-10-20, D086) | Upstream-derived Windows settings executable and UI adapter | **GPL-2.0-or-later** for that executable and derivative code | See the 2026-12-04 owner decision and release audit in [D086](DECISIONS.md#d086--scoped-windows-settings-executable-licence-and-upstream-integration). | Qt client build retired under the 2026-12-04 owner decision | Current owner-test packages ship the WinUI client |
| `FusionSettings.Core` + `FusionSettings.App` (WinUI 3 settings client) | Windows settings UI and its configuration model, Fusion-owned | **Fusion-owned code**; no third-party source is copied into it. The **core** has no package references at all. The **app** is built against **Microsoft.WindowsAppSDK 2.5.1** and **Microsoft.Windows.SDK.BuildTools 10.0.28000.2705**, and is published **self-contained**, so the package redistributes the Windows App SDK runtime (which itself bundles Microsoft.Web.WebView2 and other Microsoft components), the **.NET 8 runtime**, and the Windows App SDK's native AI/ML components (`onnxruntime.dll`, `DirectML.dll`) that the WindowsAppSDK metapackage pulls in even though this client does not use them | The package must ship those components' notices and licence texts before it is published beyond owner testing; `BuildTools` is build-time only and is not redistributed. Trim the AI/ML components if they are confirmed unnecessary, to keep the notice set smaller | Source `fusion-windows` `src/settings-winui3/`; package `licenses\` and the extracted ZIP are the check |
| fcitx5-chinese-addons | Pinyin/Shuangpin/Auxiliary Filter / modified fork | LGPL-2.1-or-later | 同上；当前 MoQi/Unified Auxiliary Filter 修改属于 fork 修改 | 已知；release 前复核 |
| LibIME | Pinyin/LM runtime | LGPL-2.1-or-later | 商业使用允许；按实际链接/分发方式履行 LGPL | 已知；release 前复核 |
| gaboolic/moqima-tables / moqima_gb18030.txt | MoQi table | MIT；固定 commit 6d8ba8f1c57466f358e682baefe11bbd0fe389ab | 可商业使用/再分发；保留 copyright + MIT license | 已验证项目基线 |
| Rime Frost / `rime-frost.dict` | Shared third-party dictionary (`general`) | GPL-3.0-only；固定 commit `211de1ca927b6c876e384c6de42e1cc8af868c68`，LICENSE SHA-256 `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986` | `choicky/fusion-dictionaries` `dictionary-v1.2.0`；保留 GPL license、NOTICE 与 source revision attribution；维护者邮件许可取得于 2026 年 10 月，所有者于 2026-12-05 确认记录（见下节） | 已核固定提交/LICENSE |
| Wanxiang `jichu` / `rime-wanxiang.dict` | Shared third-party dictionary (`general`) | CC-BY-4.0；固定 commit `94f1e8d7b6d1267a9c8752a2e62145705dd1fb92`，LICENSE SHA-256 `9e5f1b3c610b9c2da5c313bf81d577a7d1acec686bdb0384edefa6df0f90cd94` | `choicky/fusion-dictionaries` `dictionary-v1.2.0`；保留 attribution、license、NOTICE 与 source revision；维护者邮件许可取得于 2026 年 10 月，所有者于 2026-12-05 确认记录（见下节） | 已核固定提交/LICENSE |
| CustomPinyinDictionary / `custom-pinyin.dict` | Shared third-party dictionary (`general`) | CC-BY-SA-4.0；artifact 固定 commit `0673212e83c9db1fef24fdf950b22c994bf27e9c`，LICENSE 固定 commit `cf17f96af885cb818c2fad87184f383a52482351`（SHA-256 `28a9529c7d0bb4dc51f4bf5c116a3d16ef247a052f7591466768ddf563fd1cf5`） | `choicky/fusion-dictionaries` `dictionary-v1.2.0`；保留 CC-BY-SA-4.0、NOTICE 与上游 README 署名；维护者邮件许可取得于 2026 年 10 月，所有者于 2026-12-05 确认记录（见下节） | 已核固定提交/LICENSE |
| fcitx5-pinyin-zhwiki / `zhwiki.dict` | Shared third-party dictionary (`proper_noun`) | GFDL-1.3-or-later AND CC-BY-SA-4.0（Wikimedia 派生数据；适用 Terms of Use 与例外条款）；固定 commit `b0e079a6dadd30e67fd355e8f6e73b294367aac6`，release `0.3.0` (`zhwiki-20260416.dict`) | `choicky/fusion-dictionaries` `dictionary-v1.2.0`；主要依据为 Wikimedia 数据许可证（GFDL-1.3-or-later AND CC-BY-SA-4.0；保留署名、ShareAlike 与许可文本义务），辅以 2026 年 10 月取得的维护者邮件确认（所有者于 2026-12-05 确认记录）；[issue #58](https://github.com/felixonmars/fcitx5-pinyin-zhwiki/issues/58)（2026-09-30，open）仅作背景参考（见下节） | 已核固定提交/LICENSE 文本快照 |
| Rime-Ice / `rime-ice.dict` | Shared third-party dictionary (`general`) | GPL-3.0-only（项目本身，固定 commit `3aea6d3694fb3d94ec663641f021f788822897ad`，LICENSE SHA-256 `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`）；所含各上游词表依据各自许可证或 2026 年 10 月取得的维护者邮件许可（含华宇、indiejoseph Gist 等；所有者于 2026-12-05 确认记录，见下节汇总表） | `choicky/fusion-dictionaries` `dictionary-v1.2.0` release set（CI 产物 `c06ec1ae…`，与已审计研究产物 `d1ee4254…` 的解压 DATrie 载荷逐字节一致，见 [`docs/dictionary-v1.2.0-measurement.md`](dictionary-v1.2.0-measurement.md#published-ci-artifact-vs-audited-research-artifact-content-identity)）；保留 GPL-3.0-only、完整分源 NOTICE 与上游署名 | 已核固定提交、LICENSE 与载荷一致 |
| sherpa-onnx v1.13.8 | Local ASR runtime candidate | Apache-2.0 | PoC runtime；正式分发时保留适用 license/copyright/NOTICE | 4B.3b-0 已核 |
| ONNX Runtime used by sherpa-onnx | inference runtime | MIT（checkpoint 中尚未直接读取最终引入版本 LICENSE） | PoC 前/正式引入时核最终 artifact 与 LICENSE | 待最终 artifact 复核 |
| A: sherpa-onnx-streaming-zipformer-zh-int8-2025-06-30 | Local ASR model A / OnlineRecognizer | **模型权重未声明明确 license**；训练数据含若干 non-commercial 条款，条款对权重的法律效果未判定 | **research/device-evaluation only**；许可澄清前不得进入公开发布、正式模型目录，项目不打包/镜像/托管其权重。2026-09-28 所有者个人测试决定（D037 修订）：测试（debug）构建的 Model Manager 从 HF 转换仓库固定 revision `ad658fa0` 下载并校验 SHA-256；该仓库公开、无访问门槛、无 license 元数据；原始检查点 `yuekai/icefall-asr-multi-zh-hans-zipformer-large` 在 HF 设访问门槛（同意分享联系方式）且未声明 license | **公开发布：BLOCKED（许可未解决）**；个人测试构建：可下载（debug-only） |
| B: sherpa-onnx-funasr-nano-int8-2025-12-30 | Current Local ASR / OfflineRecognizer | Fun-ASR-Nano HF metadata Apache-2.0；FunASR 模型协议 v1.1；第三方 ONNX export metadata Apache-2.0；导出者仓库无 LICENSE，转换/NOTICE 链仍待补证 | D050 当前产品模型；Model Manager 从固定 HF revision `6f16bd378457e13f36ccf3910df9017f96c346fb` 逐文件下载并校验 SHA-256；项目不托管、不镜像、不内置 APK。应用内固定上游按需下载是所有者确认的项目发布口径，不等于独立法律审计 PASS；34–39 s 空 final 限制保留 | 逐模型证据未完全闭合；不再写成“尚未批准因此阻止 APK 发布” |
| C: sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20 | Local ASR 候选 C / OnlineRecognizer（评估中） | HF 镜像元数据 `apache-2.0`；上游 `pfluo/k2fsa-zipformer-chinese-english-mixed` 元数据与 README 均为 `apache-2.0`；训练数据未公开（UNVERIFIED） | Model Manager 从 HF 固定 revision `98590b7e` 逐文件下载并校验 SHA-256，项目不托管；非正式、实验性候选，待双机设备结果 | 元数据验证；训练数据来源未核实 |
| X-ASR offline INT8 / `sherpa-onnx-x-asr-zipformer-transducer-zh-en-punct-int8-2026-06-03` | Current Local ASR / OfflineRecognizer | Author card/source repository declare Apache-2.0; exact archive has no embedded LICENSE/NOTICE; exporter/checkpoint mapping remains incomplete | Fixed upstream asset `460927314`, archive SHA-256 `5d02c36d7b44e886b7c8f0d8e051f8713acab96c264bb6ef9e718be39a6a2224`; project does not host/mirror/embed weights; evidence gap remains | 应用内固定上游按需下载允许（所有者确认口径）；独立法律审计未完成 |
| X-ASR 960 ms streaming INT8 / `sherpa-onnx-x-asr-960ms-streaming-zipformer-transducer-zh-en-punct-int8-2026-06-05` | Current Local ASR / OnlineRecognizer | Same Apache-2.0 author/source evidence; exact archive has no embedded LICENSE/NOTICE; exporter/checkpoint mapping remains incomplete | Fixed upstream asset `460927089`, archive SHA-256 `0a92b798bd6801c333c7ce8aebf5ba769bfe7f3f3511699a67837b2288428603`; project does not host/mirror/embed weights; evidence gap remains | 应用内固定上游按需下载允许（所有者确认口径）；独立法律审计未完成 |
| Doubao Seed-ASR 2.0 API | Direct Cloud ASR PoC | 服务/API条款，不是 OSS model/runtime license | BYOK；维护者 credential 不进入 repo/APK/CI/release；正式产品按届时服务条款复核 | PoC only |

## Phase 4B.3b PoC policy

- A/B 模型均不打包进 APK。
- 使用固定模型文件/hash，通过 `adb` 放入测试设备可访问的应用目录。
- 当前不实现 Model Manager/Downloader。（历史记录；此后 D037 与其 2026-09-28 修订引入 Model Manager，见上表。）
- A 的许可 blocker 仍是旧研究候选的历史限制；A 已从 D050 当前支持集删除。
- B/Nano 的逐项 archive、转换和 NOTICE 证据仍待补齐，但当前接受固定上游按需下载口径；不得把缺口写成独立法律审计 PASS，也不得笼统宣称阻止 APK 发布。
- 正式版仍须保留精确来源、revision、SHA-256、归属和可获得的许可证/NOTICE 证据。

## Release gate

## Current distribution interpretation (D050, 2026-10-02)

- 当前接受的项目发布方式是 APK 内应用从固定上游按需下载 FunASR Nano 与两个 X-ASR。
- 项目不托管、不镜像模型权重，模型权重不内置 APK；这三种形态不得混写。
- 两个 X-ASR 保留上游 Apache-2.0 声明；Nano 保留 Apache-2.0、FunASR 模型协议 v1.1 和署名/模型名称证据。
- 精确来源、revision、URL、SHA-256、archive LICENSE/NOTICE 与转换来源缺口继续逐项记录；本段是所有者确认的项目发布口径，不等同于独立法律审计，也不把待补证自动写成 APK 发布阻断。

### Four-rights closure (D059, 2026-10-05)

上表逐模型许可证据不变；D059 在此之上把“分发”拆成四项彼此独立的权利并给出当前三模型的权威答案：
① bundle 进 APK = 项目主动不做（许可证据不足以肯定授予再分发）；② mirror/re-host = 项目主动不做；
③ 应用内 fixed-upstream 下载入口 = 所有者批准（D050），当前 release 已实际提供；④ manual import = 用户
自身合法取得的文件，非项目分发行为。“独立法律审计是否完成”不 gate ③，仅作如实 audit-pending 披露。
因此本清单中 Nano/X-ASR 的未闭合 provenance/license/NOTICE 条目仍是证据状态，不能被 D050/D059
改写为审计 PASS；同时它们也不应被扩大为固定上游下载或首发发布的笼统阻断项。D059 的六项 reopen
conditions 仅在 `docs/DECISIONS.md` 中规定的实质新事实出现时适用。
Android 侧陈旧字段 `distributionApproved`（原唯一作用是给产品模型显示“research only”横幅,从不 gate 下载）
已重命名为 `licenseAuditComplete`。首发下载 UI 判定 **GO**。reopen conditions 见 `docs/DECISIONS.md` D059；
除其列出的情形外不重开 A/B/C 研究阶段的分发结论。

正式发行前至少完成：

1. 从最终依赖/SBOM 反查实际版本与 artifact；
2. 保存并核对各组件原始 LICENSE / NOTICE / copyright；
3. 核 LGPL covered code 的 source availability 与修改源码对应关系；
4. 对每个随包或由产品提供下载的 ASR model 单独核权重 license 与 redistribution；
5. 对许可证不明确的模型从 release artifact、catalog 与项目托管下载中剥离。
| Self-hosted 服务器（sherpa-onnx、FunASR、Fun-ASR-Nano） | 用户自建的识别服务 | 本项目只实现客户端协议；服务器、模型由用户自行部署与取得许可 | 不随 APK 分发；互通测试所用的上游模型仅用于本机测试，未提交、未分发 | 不适用于分发 |
| Qwen（阿里云百炼）、腾讯云实时语音识别 | Managed Cloud 服务 | 服务条款，不是开源许可 | BYOK；维护者凭据不进入仓库/APK/CI/release | 服务条款未逐条复核 |

## Third-party dictionary permissions (obtained October 2026; owner-confirmed 2026-12-05)

Every third-party dictionary shown by Fusion (Android and Windows, released in
[`choicky/fusion-dictionaries`](https://github.com/choicky/fusion-dictionaries)),
including Rime-Ice (`3aea6d3694fb3d94ec663641f021f788822897ad`) and all sources
Rime-Ice includes (including Huayu, indiejoseph Gist, BLCU frequency list,
THUOCL, and Tencent AI Lab), was checked against its project licence, and where
no explicit licence existed the respective project maintainer granted permission
by email in **October 2026**. The owner holds the original email correspondence
and **confirmed these records on 2026-12-05** (the permissions themselves are
dated October 2026, not 2026-12-05); private correspondence and personal contact
details are intentionally omitted from this public repository.

For `fcitx5-pinyin-zhwiki`, the primary redistribution basis is the Wikimedia
data licence (`GFDL-1.3-or-later AND CC-BY-SA-4.0`, with attribution,
ShareAlike, and licence-text obligations), supplemented by maintainer
confirmation by email (original held by the owner). GitHub issue
[`felixonmars/fcitx5-pinyin-zhwiki#58`](https://github.com/felixonmars/fcitx5-pinyin-zhwiki/issues/58)
(opened 2026-09-30, status: open, no repository-maintainer reply; contributor
`CoelacanthusHex` replied on 2026-09-30 that the output is a simple
transformation of Wikipedia data and follows Wikipedia's GFDL and CC-BY-SA-4.0
terms) is cited as supporting context only and is not treated as a grant.

| Source | Grantor | Date | Channel | Scope | Attribution requirement | Public link / context |
|---|---|---|---|---|---|---|
| `rime-frost` (`gaboolic/rime-frost@211de1ca`) | Project licence (`GPL-3.0-only`) + project maintainer | October 2026 | Project `LICENSE` + email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | Retain `GPL-3.0-only` licence, NOTICE and source attribution | [LICENSE](https://raw.githubusercontent.com/gaboolic/rime-frost/211de1ca927b6c876e384c6de42e1cc8af868c68/LICENSE) |
| `rime-wanxiang` (`amzxyz/rime-wanxiang@94f1e8d7`, `jichu`) | Project licence (`CC-BY-4.0`) + project maintainer | October 2026 | Project `LICENSE` + email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | Retain `CC-BY-4.0` licence, NOTICE and source attribution | [LICENSE](https://raw.githubusercontent.com/amzxyz/rime-wanxiang/94f1e8d7b6d1267a9c8752a2e62145705dd1fb92/LICENSE) |
| `custom-pinyin` (`wuhgit/CustomPinyinDictionary@0673212e`) | Project licence (`CC-BY-SA-4.0`, `cf17f96a`) + project maintainer | October 2026 | Project `LICENSE` + email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | Retain `CC-BY-SA-4.0` licence, NOTICE and upstream README attributions | [LICENSE](https://raw.githubusercontent.com/wuhgit/CustomPinyinDictionary/cf17f96af885cb818c2fad87184f383a52482351/LICENSE) |
| `zhwiki` (`felixonmars/fcitx5-pinyin-zhwiki@b0e079a6`, `0.3.0`) | Wikimedia data licence (`GFDL-1.3-or-later AND CC-BY-SA-4.0`) + project maintainer | October 2026 | Wikimedia legal terms + maintainer confirmation by email (original held by the owner) | Wikimedia data redistribution under GFDL / CC-BY-SA-4.0; integration into Fusion input method and free redistribution after format conversion | Retain Wikimedia attribution, ShareAlike and licence-text obligations | [Wikimedia legal](https://dumps.wikimedia.org/legal.html); context only: [issue #58](https://github.com/felixonmars/fcitx5-pinyin-zhwiki/issues/58) (2026-09-30, open) |
| `rime-ice` project (`iDvel/rime-ice@3aea6d36`: `rime_ice.dict.yaml`, `cn_dicts/others.dict.yaml`, curated `ext`) | Project licence (`GPL-3.0-only`) + project maintainer | October 2026 | Project `LICENSE` + email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | Retain `GPL-3.0-only` licence, NOTICE and source attribution | [LICENSE](https://raw.githubusercontent.com/iDvel/rime-ice/3aea6d3694fb3d94ec663641f021f788822897ad/LICENSE) |
| `rime-ice` / `cn_dicts/8105.dict.yaml` — Wiktionary readings | Wikimedia data licence (`CC-BY-SA-4.0` / `GFDL`) | Cited in `8105.dict.yaml` (`3aea6d36`) | Upstream Wiktionary appendix | Readings from `Appendix:汉语拼音索引/通用规范汉字表` | Preserve Wiktionary attribution in `rime-ice.NOTICE` | [Wiktionary Appendix](https://zh.wiktionary.org/wiki/Appendix:%E6%B1%89%E8%AF%AD%E6%8B%BC%E9%9F%B3%E7%B4%A2%E5%BC%95/%E9%80%9A%E7%94%A8%E8%A7%84%E8%8C%83%E6%B1%89%E5%AD%97%E8%A1%A8) |
| `rime-ice` / `cn_dicts/8105.dict.yaml` — BLCU 2.5B-character frequency list | Project maintainer | October 2026 | email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | No explicit requirement; source disclosed by convention in `rime-ice.NOTICE` | Cited in `cn_dicts/8105.dict.yaml` (`3aea6d36`) |
| `rime-ice` / `cn_dicts/base.dict.yaml` — Huayu Yefeng system dictionary (华宇野风系统词库) | Project maintainer | October 2026 | email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | No explicit requirement; source disclosed by convention in `rime-ice.NOTICE` | Cited in `cn_dicts/base.dict.yaml` (`3aea6d36`) |
| `rime-ice` / `cn_dicts/base.dict.yaml` — THUOCL (清华大学开源词库) | Project maintainer | October 2026 | email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | No explicit requirement; source disclosed by convention in `rime-ice.NOTICE` | [thunlp/THUOCL](https://github.com/thunlp/THUOCL) |
| `rime-ice` / `cn_dicts/base.dict.yaml` — Modern Chinese Common Word List (`indiejoseph` Gist) | Project maintainer | October 2026 | email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | No explicit requirement; source disclosed by convention in `rime-ice.NOTICE` | [indiejoseph Gist](https://gist.github.com/indiejoseph/eae09c673460aa0b56db) |
| `rime-ice` / `cn_dicts/base.dict.yaml`, `ext.dict.yaml`, `tencent.dict.yaml` — Tencent AI Lab Chinese Embedding wordlist | Project maintainer | October 2026 | email (original held by the owner) | Integration into Fusion input method and free redistribution after format conversion | No explicit requirement; source disclosed by convention in `rime-ice.NOTICE` | Cited in `cn_dicts/tencent.dict.yaml` & [iDvel/rime-ice#24](https://github.com/iDvel/rime-ice/issues/24) |
| `rime-ice` / `cn_dicts/ext.dict.yaml` — `rime/rime-essay-simp` (简化字八股文) | Upstream licence (`LGPL-3.0-or-later`) | Cited in `ext.dict.yaml` (`3aea6d36`) | Upstream repository | Simplified essay phrases incorporated into `ext.dict.yaml` | Preserve upstream attribution in `rime-ice.NOTICE` | [rime/rime-essay-simp](https://github.com/rime/rime-essay-simp) |
