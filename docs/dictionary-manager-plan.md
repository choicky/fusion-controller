# 词库管理方案（Phase 5 文档轨）

> **Historical note (2026-12-05):** This document records the initial Phase 5
> dictionary plan. The dictionary builder (`tools/dict-builder/**`) and build
> workflow (`.github/workflows/build-dictionaries.yml`) referenced below moved
> with preserved Git history to [`choicky/fusion-dictionaries`](https://github.com/choicky/fusion-dictionaries);
> current dictionary release status and pins live in [`docs/ROADMAP.md`](ROADMAP.md#shared-engine-pin-set).

> 本文是早期 Phase 5 的词库研究、构建、审计与发布方案落档。Android 与 Windows 词库管理器及目录发布均已落地，当前状态与钉点见 [`docs/ROADMAP.md`](ROADMAP.md#shared-engine-pin-set)。

## 当前目录安装规则

<a id="catalog-install-policy"></a>The cross-line dictionary rule is that a catalog download installs disabled, an update keeps the current enabled state, and a manual import is enabled. A downloaded dictionary must not change candidates before the user confirms enabling it, and installing disabled also prevents several large general dictionaries from loading at once ([M1 measurement](dictionary-v1.2.0-measurement.md#m1b--single-process-load-time-and-rss)). Windows follows this rule from `v0.1.0` (R63). Android follows this rule since `v0.1.3-fusion.17`.

## 下一版词库目录索引设计（2026-12-06 已批准，尚未发布）

<a id="catalog-index-next-design"></a>本节是 owner 于 2026-12-06 批准的下一版共享词库目录索引设计。待 `choicky/fusion-dictionaries` 发布新版 `index.json` 并按 §3 登记后，新索引作为两条线的**分类使用建议及单条词库中文署名、改动说明、使用限制**的唯一文案来源。发布并登记前，推荐文案以 [M1(d)](dictionary-v1.2.0-measurement.md#authoritative-user-recommendation-wording-owner-decision-2026-12-05) 为准。当前发布合同见 [v3 规范](https://github.com/choicky/fusion-dictionaries/blob/dictionary-v1.2.0/tools/dict-builder/INDEX_SCHEMA.md)，当前发布状态见 [ROADMAP](ROADMAP.md#shared-engine-pin-set)。

- **范围**：仅设计；本批次不发布新索引、不改动 Windows/Android 消费者代码、不改动共享引擎钉点（`fcitx5` / `LibIME` / `fcitx5-chinese-addons` 保持不变）、不修改 `docs/ROADMAP.md` 的 line-status 表。
- **影响范围**：同时影响 Windows 线与 Android 线（共享目录数据）；两条线各自独立跟进、独立验证并各自记录 release note。

### 1. 现状事实与单一来源缺口

1. **当前推荐、署名与声明的来源和展示位置**
   - `fusion-controller`：
     - [`docs/dictionary-v1.2.0-measurement.md` M1(d)](dictionary-v1.2.0-measurement.md#authoritative-user-recommendation-wording-owner-decision-2026-12-05)（L150–L178）记录「至多启用一个通用词库」与中文维基的补充价值，含中英文全文和 Windows InfoBar 中文短文案（L170–L178）。本文件[开头的现行安装规则](#catalog-install-policy)只说明下载后默认禁用及其内存动机。历史 Phase 5 §3、§5 讨论候选与审计，也没有同款界面文案。
     - [`docs/THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md#third-party-dictionary-permissions-obtained-october-2026-owner-confirmed-2026-12-05)（L21–L25、L76–L112）记录五个词库的公开许可、来源、署名义务及公开许可摘要。
   - `fusion-dictionaries`（`dictionary-v1.2.0`，`6f343b8`）：
     - `tools/dict-builder/INDEX_SCHEMA.md`（L75–L85）记载三个现有披露字段及分类建议的语义。`manifest.json`（L39–L41、L59–L61、L83–L85、L107–L109、L132–L144）与 `build.py`（L95–L113、L364–L366）提供英文目录文案与独立 `.NOTICE` 声明。声明含英文署名、改动、归一化及雾凇分源说明。v3 索引没有分类建议文案或这三个披露字段的中文版。
   - `fusion-windows`（`main` `130b2e9`，下列行号亦适用于已发布的 `v0.1.1` / `v0.2.0` 对应文案）：
     - `src/settings-winui3/FusionSettings.App/Views/DictionariesPage.cs`（L17–L29）挂载目录分区。`CatalogDictionarySection.cs`（L13–L23、L28–L39、L44–L49）持有 InfoBar 中文短文案和两个分组标题内的建议，并按已启用的通用词库生成警告标题。
     - `CatalogDictionaryRow.cs`（L109–L130）在许可证与来源对话框及下载确认中显示 v3 的英文署名、改动、限制及经校验的 `.NOTICE` / `.LICENSE` 全文。`src/settings-winui3/FusionSettings.Core/Dictionaries/DictionaryCatalog.cs`（L49–L51、L120、L137–L142）读取这三个英文字段。`Presentation/PresentationMap.cs`（L38–L40、L54–L60）与同目录 `DictionaryPlacements.cs`（L7–L20）组织 Host 选项，扩展 B 的提示也在此处。第三方目录文案由上述目录分区及行提供。
     - Windows `v0.1.0` 的 `CatalogDictionarySection.cs`（L13–L14、L19–L36）内嵌较长中文建议。`CatalogDictionaryRow.cs`（L31–L39、L136–L154）在行展开内容里显示署名与限制，首次接受许可时展示经校验的声明与许可正文。`DictionaryCatalog.cs`（L117）校验英文 `modification_statement`，当时没有单独的改动说明行。
   - `fcitx5-android`（`fusion` `475ab88`）：
     - `app/src/main/res/{values,values-zh-rCN}/dictionary_ui_v2.xml`（L5–L10）持有分组名及英中 `dictionary_general_recommendation`，其中也包含中文维基建议。`ui/main/settings/DictionaryPresentation.kt`（L63–L78）从已解析条目填入通用词库名称，`DictionaryManagerUi.kt`（L169–L197）将整段渲染在 `CatalogGeneral` 标题下。
     - `app/src/main/res/{values,values-zh-rCN}/strings.xml`（L63）持有英中 `dictionary_normalization_notice`。`PinyinDictionaryFragment.kt` 在目录详情页（L316–L330）及下载确认框（L546–L555）显示英文署名、改动、限制，并在改动和限制之间显示该提示。现有 Android 界面提供许可链接与目录摘要。
     - `data/pinyin/PinyinDictionaryCatalog.kt`（L46–L48、L104–L107、L228–L237、L293–L295）读取 v3 三个英文字段。`app/src/main/assets/dictionaries/index.json`（L46–L48、L77–L79、L108–L110、L139–L141、L170–L172）随 `v0.1.3-fusion.17` 内嵌同一份发布索引。

2. **已发布 v3 读取器对新增字段的处理（发布 tag 源码核对）**
   - Windows `v0.1.0`、`v0.1.1`、`v0.2.0` 的 `DictionaryCatalog.cs`（`v0.2.0` L73–L147、L162–L166）按已知字段名读取 JSON，因此顶层 `categories` 和词库条目内的 `*_zh` 增补会被忽略。`tools/package/catalog-check/Program.cs`（L27–L38）调用同一个 `Load`，沿用相同规则。
   - Android `v0.1.3-fusion.17` 的 `PinyinDictionaryCatalog.kt`（L63–L112、L126–L127、L177–L203）以 `Json { ignoreUnknownKeys = true }` 读取顶层和条目 DTO，也会忽略这些增补。此前的 `v0.1.3-fusion.16` 内置条目并固定旧发布下载地址（该 tag 的 `PinyinDictionaryCatalog.kt` L40、L65–L66、L94–L153）。
   - Windows 打包通过 `cmake/pins.cmake`（L8–L10）和 `tools/package/build-package.ps1`（L214–L227）固定 tag 与索引 SHA-256，Settings 从本地包加载（`DictionaryPageSession.cs` L24–L38）。Android 运行时从 APK 资产读取并验证 SHA-256（`PinyinDictionaryCatalog.kt` L115–L124、L172–L188、L305–L318）。核对到的已发布 v3 产品均继续使用原发布索引及其下载地址。

3. **`fusion-dictionaries` 当前构建、校验与发布链路**
   - `tools/dict-builder/manifest.json`（L2–L24 及各 `sources` 项）固定工具链、官方基线和五个来源。`build.py` 先核对工具链、输入及许可哈希（L167–L208、L233–L263），再按输入类型调用 `rime_deployer`、`convert.py`、`libime_pinyindict`，并核对物化、转换与回读结果（L270–L341）。索引由构建元数据、发布条目及其产物元数据组成（L212–L230、L343–L375、L402–L425）。
   - 构建器校验分类、中文显示名称、`.dict` 大小及三个发布文件的哈希，从索引派生并校验 `SHA256SUMS`（L236–L240、L402–L415）。`test_converter.py` 检查转换行为（L22–L117）及 manifest/声明/校验和辅助函数（L119–L168）。当前 v3 字段契约写在 `INDEX_SCHEMA.md` 中，构建器没有通用 JSON Schema 或文案长度/字符检查。
   - `.github/workflows/build-dictionaries.yml`（L3–L13、L19–L71）在 `ubuntu-24.04` 上双构建，比对 `.dict`、`.LICENSE`、`.NOTICE`、`SHA256SUMS`、`index.json`，运行 Python 和 LibIME 回归并校验发布包。验证与审计分别上传 CI artifact（L62–L86）。通过验证的 `dictionary-v*` tag 由发布 job 上传 release bundle（L88–L103）。[`dictionary-v1.2.0`](https://github.com/choicky/fusion-dictionaries/releases/tag/dictionary-v1.2.0) 的 17 个发布资产包含索引和校验和，`audit.json` 留在 CI 审计产物中。

### 2. 新增字段设计与消费者展示映射

各线从自己采用的新版 `index.json` 读取下列文案，并在各自的跟进版本中移除本地副本。许可、来源修订及 `.NOTICE` / `.LICENSE` 仍按原有职责和完整性校验路径提供。

#### 2.1 顶层分类建议对象（`categories`）

新版索引的顶层 `categories` 对象为必填。本版支持 `"general"` 与 `"proper_noun"`，两个键均必填，并须覆盖 `dictionaries[]` 的分类。

| 字段路径 | 类型 | 必填 | 长度上限（trim 后 Unicode 字符数） | 格式约束 | 消费者展示位置 |
|---|---|---:|---|---|---|
| `categories.<key>.recommendation_zh` | `string` | 是 | `1..300` | 纯文本单段，无控制字符或换行 | Android（中文 locale）：`DictionaryManagerUi` 对应分组标题（`CatalogGeneral` / `CatalogProperNoun`）下说明文案 |
| `categories.<key>.recommendation_en` | `string` | 是 | `1..500` | 同上 | Android（非中文 locale）：同上 |
| `categories.<key>.short_recommendation_zh` | `string` | 是 | `1..80` | 纯文本单段，无换行与控制字符 | Windows：`CatalogDictionarySection` 通用词库 `InfoBar.Message`（多选警告时保留动态 `Title` 与 `Warning` 级别）；专有名词分组下紧凑提示（`PageChrome.Note`） |

建议可直接包含当期可分发的词库名称。发布复核时，用两项 approval 标记核对建议中列出的成员和用户可见条目一致。成员变化时在 `manifest.json` 更新文案并重新生成索引。客户端仅在对应分组有可显示条目时展示建议，并按原文显示，无需占位符替换或标记解析。

#### 2.2 单条词库中文署名、改动与限制字段（`dictionaries[]`）

每条 `dictionaries[]` 记录提供三个必填中文字段，沿用 `display_name_zh` 命名方式。保留现有英文字段，供非中文 UI 使用。英文署名、改动说明及归一化规则继续进入独立 `.NOTICE`。

| 字段 | 类型 | 必填 | 长度上限（trim 后 Unicode 字符数） | 格式约束 | 消费者展示位置 |
|---|---|---:|---|---|---|
| `attribution_zh` | `string` | 是 | `1..400` | 纯文本单段，无控制字符或换行 | Windows：`CatalogDictionaryRow`「许可证与来源」对话框「署名」行；Android：`PinyinDictionaryFragment` 详情页与下载确认框（中文 locale 优先展示，非中文回退 `attribution`） |
| `modification_statement_zh` | `string` | 是 | `1..300` | 同上，文案包含官方负值保留说明 | Windows：「许可证与来源」对话框「改动说明」行；Android：详情页与下载确认框（中文 locale 优先展示，非中文回退 `modification_statement`） |
| `limitations_zh` | `string` | 是 | `1..300` | 纯文本单段，无控制字符或换行 | Windows：「许可证与来源」对话框「使用限制」行；Android：详情页与下载确认框（中文 locale 优先展示，非中文回退 `limitations`） |

#### 2.3 消费者硬编码文案移除清单

- **Windows（`fusion-windows`）**：
  - `CatalogDictionarySection.cs` 的 InfoBar 改读 `categories["general"].short_recommendation_zh`，保留按已启用词库生成的警告标题。分组标题只保留分类名，专有名词分组的提示改读 `categories["proper_noun"].short_recommendation_zh`。
  - `CatalogDictionaryRow.cs` L123–L125 改展示 `AttributionZh`、`ModificationStatementZh`、`LimitationsZh`；继续保留经 SHA-256 校验的 `.NOTICE`（声明全文）与 `.LICENSE`（许可证全文）折叠区。
- **Android（`fcitx5-android` `fusion` 分支）**：
  - 删除 `values/dictionary_ui_v2.xml` L7–L10 与 `values-zh-rCN/dictionary_ui_v2.xml` L7–L10 的 `dictionary_general_recommendation`，以及 `DictionaryPresentation.kt` L63–L78 的 `generalDictionaryNames()`；`DictionaryManagerUi.kt` 在 `CatalogGeneral` 与 `CatalogProperNoun` 分组标题下分别读取 `categories["general"]` / `categories["proper_noun"]` 的按 locale 选择的 `recommendation_*`。
  - `PinyinDictionaryFragment.kt` L327–L330 与 L552–L555 改用按 locale 选择的 `attribution*` / `modificationStatement*` / `limitations*`。确认两种语言的改动说明保留官方负值规则后，从目录详情、下载确认及两份字符串资源移除重复的 `dictionary_normalization_notice`。

### 3. Schema 版本与迁移方案

owner 于 2026-12-06 选定 **方案 B（`fcitx5-moqi-dictionary-index-v4`）**。新版以新 tag 交付，现有 tag 的索引、载荷及校验信息原样保留。下表保留对方案 A 的评估，解析器对照仅涉及 JSON 读取行为。每条产品线实际跟进时须同时更新 tag、索引及校验值。

| 维度 | 方案 A：`fcitx5-moqi-dictionary-index-v3` 增补（已评估） | 方案 B：`fcitx5-moqi-dictionary-index-v4`（已选定） |
|---|---|---|
| `schema` 字符串 | 保持 `"fcitx5-moqi-dictionary-index-v3"` | 升级为 `"fcitx5-moqi-dictionary-index-v4"` |
| 已发布客户端 | 继续按原 tag、索引与哈希使用 `dictionary-v1.2.0` | 同方案 A |
| 旧 v3 解析器单独读取新索引（仅比较字段与 schema） | 新键被忽略。原 v3 字段保持兼容，原有版本门槛继续生效 | `schema` 不匹配，旧解析器拒绝 |
| 新客户端 + 旧索引（`dictionary-v1.2.0`） | 新客户端把新增字段设为必填，在缺失 `categories` / `*_zh` 时 fail-closed 拒绝 | 在 `schema` 校验处立即 fail-closed 拒绝，无“同一 `v3` 名称对应两套必填字段”的歧义 |
| 与跨语言一致性校验的配合 | 同一 `v3` schema 名在历史 `v1.2.0` 与新发布之间存在两套必填集合，测试夹具需区分新旧 v3 | `v4` 与新契约、新共享测试夹具一一对应，边界最清晰 |
| `min_client_versions` | 保留当前兼容门槛，或按 owner 批准的新版最低客户端版本提高门槛 | 分别登记首个支持 v4 的客户端版本 |

#### `min_client_versions` 语义说明

- **Windows**：`DictionaryCatalog.cs`（L84–L87、L188–L189）要求 `min_client_versions.windows` 为三段数字版本并可由 `Version.TryParse` 读取，目录加载时拒绝低于该值的 Windows 客户端。
- **Android**：`PinyinDictionaryCatalog.kt`（L199–L203）读取非空白的 `min_client_versions.android`。`PinyinDictionaryFragment.kt`（L561–L569）在下载时调用 `baseCompatible`，由后者按 `.` 与 `-` 切分、取数字段逐位比较（`PinyinDictionaryCatalog.kt` L151–L167）。因此 `0.1.3-fusion.17` 与 `0.1.3.17` 都按 `[0, 1, 3, 17]` 比较。新版索引的 Android 门槛只写三段或四段数字；发布时按 §6 确定具体值并测试边界。

#### 迁移步骤与双线完成条件

1. **先发布并登记共享数据。** 由 `choicky/fusion-dictionaries` 在 owner 确定 §6 的发布参数后，按现有 tag 工作流发布新索引。随后先更新 Controller [ROADMAP「Shared engine pin set」](ROADMAP.md#shared-engine-pin-set) 的 **Shared data** 行，登记新 tag、索引 SHA-256、校验和及兼容性，完成后两条线才在各自仓库跟进（见 [AGENTS.md「修改边界」](../AGENTS.md#修改边界)）。
   - 在登记时就地把 Shared data 行中指向 M1(d) 的现行文案引用改指新索引。将「For the next dictionary release」待办改为已发布的合同指针。`docs/dictionary-v1.2.0-measurement.md` M1(d) L170–L178 的原文作为 v1.2.0 证据保留，仅在该处标明原权威适用于该发布，并指向新索引。生产方同步在 `INDEX_SCHEMA.md` 与 builder README 原处协调现行合同，保留 v1.2.0 tag 的 v3 规范和发布资产。本文件 §1 的 v3 源码核对保留为发布前基线，届时在本设计开头指向已发布的合同。本文件开头的现行目录安装规则继续适用。
   - 如需沿用字节相同的 `.dict`，现有 `--carry-forward-dir` 会先重建并比对 LibIME 头部及解压 DATrie 的 SHA-256（`build.py` L116–L142、L325–L340）。当前发布 workflow 没有传入该参数。采用前须把已核验的旧载荷作为同一发布工作流两次构建的固定输入。
   - 暂时跟不上的线在自己的 line-status 行记录实际目录钉点、原因与目标。滞后期间各线仍按自己的实际钉点验证，一条线的结果不作为另一条线的证据。
2. **各线独立跟进。** 以下两项没有先后依赖。每条线完成自己的验证并在自己的 release note 记录变更后，只更新自己在 ROADMAP 的 line-status 行（实际目录 tag、跟进版本和验证状态）。
   - **Windows** 在 `fusion-windows` 中更新 `cmake/pins.cmake` 的目录 tag 和索引 SHA-256，按 §2 调整读取和展示。通过 `FusionSettings.Core.Tests` 共享用例、`catalog-check` 及实际打包校验，并用该线实际钉点验证 Settings 中的分组建议、动态警告、中文披露及许可证与声明查看。
   - **Android** 在 `fcitx5-android` 的 `fusion` 分支嵌入新索引，同时更新 `PinyinDictionaryCatalog.kt` 的目录 tag 和索引 SHA-256，按 §2 调整读取和展示。通过 `PinyinDictionaryCatalogTest` 的同份共享用例、独立构建和该线设备验收，检查中英文分组建议、详情及下载确认。
3. **最后收口。** 两条线各自跟进后，Controller 核对 Shared data 行、两条已独立登记的 line-status 行、release notes 与验证证据的一致性。保留 `dictionary-v1.2.0` 的完整发布资产供仍在用的旧客户端，另由 owner 决定任何退役时点。

### 4. 跨语言一致性校验设计

源码核对发现，当前 Windows（C# `DictionaryCatalog.cs`）与 Android（Kotlin `PinyinDictionaryCatalog.kt`）的 v3 校验器在多个已有规则上存在分歧：

- `build` 与 `compatibility` 对象：Windows 强校验，Android 完全忽略（测试夹具甚至写入 `"compatibility": "libime-1.1"` 字符串）。
- 未知 `category`：Windows 拒绝整个目录，Android 仅跳过该条目。
- Windows 校验 `license_file` / `notice_file` 与 ID 的对应关系、ID 字符、40 位小写十六进制 `source_revision` 和 HTTPS 来源/许可链接（`DictionaryCatalog.cs` L104–L114、L120–L142、L175–L195）。Android 在 v3 DTO 中接收文件名，但未验证命名，对 ID、修订和链接要求非空。两端均校验已提供的 `entry_count` 为正，Android 允许省略（`PinyinDictionaryCatalog.kt` L211–L256）。
- `sha256` 大小写：Windows 允许大写（`[0-9a-fA-F]{64}`），Android 仅允许小写（`^[0-9a-f]{64}$`）。

建议在 `fusion-dictionaries` 随新目录 tag 发布以下两项，供构建器及两端现有测试入口复用。约束只适用于新版发布及其读取路径。

1. **`index.schema.json`（JSON Schema Draft 2020-12）。** 表达必填键、类型、所支持的分类、字符串格式和范围。新版发布采用两端共同接受的旧字段约束，包括小写十六进制哈希。`INDEX_SCHEMA.md` 引用机读结构及同处记录的语义规则。递交给各语言已有读取器的扩展键不影响其他字段的检查。
2. **`conformance-fixtures.json`。** 每个用例登记稳定 ID、原始目录输入、结构与语义验收结果，以及通过时应可见的词库 ID。索引语义校验覆盖 ID 唯一和文件名与 ID 一致。新版文案先拒绝控制字符（U+0000–001F、U+007F–009F）和行/段分隔符（U+2028、U+2029），再去除两端 Unicode `White_Space` 并按 Unicode 码点计长。版本用例记录传入的客户端版本，并单独断言版本比较。以下行为由用例锁定。
   - 最小合法目录、真实五词库目录形状、顶层和条目附加键，以及两个 approval 标记分别为 `false`。通过结构与语义校验的未批准条目仍被过滤。
   - 分开覆盖缺键、错类型、未知分类、非法哈希/来源/版本、空白/超长/控制字符文案、重复 ID、文件名不符及非正的大小或词条数。文案用例包含代理对表示的字符和长度边界。对照旧索引、适用 schema、新旧版本门槛和索引哈希失败的行为。
   - 发布 CI 复用结构和语义检查验证真实输出。两条线采用新目录时，分别在 `FusionSettings.Core.Tests` 与 `PinyinDictionaryCatalogTest` 中按同一 tag 和 SHA-256 固定共享用例，通过各自读取入口断言结构/语义错误及可见条目。Windows 断言加载时的版本门槛，Android 同时断言下载入口使用的版本门槛。

### 5. 已批准的目录文案

以下文案以已公开的测量、来源、转换规则和许可记录为依据，供新版索引发布时使用。原始通信及个人联系信息始终由 owner 私下保管。

#### 5.1 分类建议文案（`categories`）

| 分类与字段 | 已批准文案 | 公开依据 | 状态 |
|---|---|---|---|
| `general.recommendation_zh` | `通用词库（雾凇、白霜、万象、自定义拼音词库）建议只启用其中一个。同时启用多个通用词库会多占内存、拖慢加载，而候选几乎没有改善。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L176（通用词库部分） | owner 已确认（2026-12-06） |
| `general.recommendation_en` | `Enable only one general dictionary (Rime Ice, Rime Frost, Wanxiang or CustomPinyinDictionary). Enabling several general dictionaries adds memory use and load time while barely changing candidates.` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L177（通用词库部分） | owner 已确认（2026-12-06） |
| `general.short_recommendation_zh` | `通用词库建议只启用一个。同时启用多个通用词库会多占内存、拖慢加载，候选几乎没有改善。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L176、L178 | owner 已确认（2026-12-06） |
| `proper_noun.recommendation_zh` | `专有名词词库（中文维基）收录人名、地名、作品名等专有名词，可与一个通用词库同时启用，作为补充。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L176（专有名词部分） | owner 已确认（2026-12-06） |
| `proper_noun.recommendation_en` | `zhwiki contains proper nouns such as people, places and works, and can be enabled alongside one general dictionary as a supplement.` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L177（专有名词部分） | owner 已确认（2026-12-06） |
| `proper_noun.short_recommendation_zh` | `收录人名、地名、作品名等专有名词，可与一个通用词库同时启用作为补充。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L176 | owner 已确认（2026-12-06） |

#### 5.2 单条词库中文署名、改动说明与使用限制（`dictionaries[]`）

| 词库 `id` | 字段 | 已批准文案 | 公开依据 | 状态 |
|---|---|---|---|---|
| `rime-frost`（白霜） | `attribution_zh` | `Rime-Frost（白霜拼音）贡献者（gaboolic/rime-frost）；来源版本见声明全文（NOTICE）。` | `manifest.json` L40、`build.py` L99–L104、`THIRD_PARTY_LICENSES.md` L21/L101 | owner 已确认（2026-12-06） |
| `rime-frost` | `modification_statement_zh` | `已从 Rime 词库格式转换为 Fcitx5/LibIME 格式并按官方基础词库归一化；词语和完整拼音均与官方词条一致且官方值为负时，保留该负值，其余词条权重置为 0。` | `manifest.json` L22/L41 | owner 已确认（2026-12-06） |
| `rime-frost` | `limitations_zh` | `由固定版本的 Rime 源词库转换为 LibIME pinyindict 格式，不保留原 Rime 词频权重。` | `manifest.json` L22、L39 | owner 已确认（2026-12-06） |
| `rime-wanxiang`（万象） | `attribution_zh` | `Rime-Wanxiang（万象拼音）贡献者（amzxyz/rime-wanxiang）；仅包含固定的 jichu 基础词表。` | `manifest.json` L60、`THIRD_PARTY_LICENSES.md` L22/L102 | owner 已确认（2026-12-06） |
| `rime-wanxiang` | `modification_statement_zh` | `已从 Rime 词库格式转换为 Fcitx5/LibIME 格式并按官方基础词库归一化；词语和完整拼音均与官方词条一致且官方值为负时，保留该负值，其余词条权重置为 0。` | `manifest.json` L22/L61 | owner 已确认（2026-12-06） |
| `rime-wanxiang` | `limitations_zh` | `仅收录固定提交中的 jichu 基础词表。` | `manifest.json` L59 | owner 已确认（2026-12-06） |
| `custom-pinyin`（自定义拼音词库） | `attribution_zh` | `wuhgit/CustomPinyinDictionary；其上游 README 列出的第三方数据来源（含 FREEMDICT、Administrative-divisions-of-China、wgii、customs.gov.cn、国家统计局等）各自权利与署名继续适用。` | `manifest.json` L84、`THIRD_PARTY_LICENSES.md` L23/L103 | owner 已确认（2026-12-06） |
| `custom-pinyin` | `modification_statement_zh` | `已为适配 Fcitx5/LibIME 转换并按官方基础词库归一化；词语和完整拼音均与官方词条一致且官方值为负时，保留该负值，其余词条权重置为 0。` | `manifest.json` L22、L85 | owner 已确认（2026-12-06） |
| `custom-pinyin` | `limitations_zh` | `收录内容以上游固定版本为准；上游 README 所列第三方词源的署名与条款继续适用。` | `manifest.json` L74–L84、`THIRD_PARTY_LICENSES.md` L23/L103 | owner 已确认（2026-12-06） |
| `zhwiki`（中文维基） | `attribution_zh` | `felixonmars/fcitx5-pinyin-zhwiki；词条数据派生自维基媒体（Wikimedia）转储，保留维基媒体署名、GFDL-1.3-or-later 与 CC-BY-SA-4.0 声明、适用使用条款及来源与修改说明。` | `manifest.json` L108、`THIRD_PARTY_LICENSES.md` L24/L89–L97/L104 | owner 已确认（2026-12-06） |
| `zhwiki` | `modification_statement_zh` | `基于 fcitx5-pinyin-zhwiki / 维基媒体数据转换并按官方基础词库归一化以适配 Fcitx5/LibIME；词语和完整拼音均与官方词条一致且官方值为负时，保留该负值，其余词条权重置为 0。` | `manifest.json` L22/L109 | owner 已确认（2026-12-06） |
| `zhwiki` | `limitations_zh` | `派生自维基媒体数据，受适用使用条款、例外规定、署名及相同方式共享（ShareAlike）与来源披露义务约束；主要用于人名、地名、作品名等专有名词补充。` | `manifest.json` L107、`dictionary-v1.2.0-measurement.md` M1(d) L159–L165 | owner 已确认（2026-12-06） |
| `rime-ice`（雾凇） | `attribution_zh` | `Rime-Ice（雾凇拼音）贡献者（iDvel/rime-ice）；包含 8105、base、ext、tencent、others 词表，所引上游来源含维基词典、北语字频表、华宇野风系统词库、THUOCL、indiejoseph Gist、腾讯词向量及 rime-essay-simp（简化字八股文）。请保留雾凇及各上游数据来源署名，详见声明全文（NOTICE）。` | `manifest.json` L133/L135–L144、`THIRD_PARTY_LICENSES.md` L25/L105–L112 | owner 已确认（2026-12-06） |
| `rime-ice` | `modification_statement_zh` | `通过固定版本 Librime（388911c5）从 Rime-Ice 固定提交（3aea6d36）物化词表后，转换为 Fcitx5/LibIME 格式并按官方基础词库归一化；词语和完整拼音均与官方词条一致且官方值为负时，保留该负值，其余词条权重置为 0。` | `manifest.json` L22/L134 | owner 已确认（2026-12-06） |
| `rime-ice` | `limitations_zh` | `由固定版本 Librime（388911c5）物化后转换为 LibIME pinyindict 格式，不保留原 Rime 词频权重。所含词表及其来源见随发布提供的 NOTICE。` | `manifest.json` L22、L132–L144 | owner 已确认（2026-12-06） |

### 6. Owner 决策记录（2026-12-06）

1. **Schema** 采用 §3 选定的方案 B。
2. **发布文案** 采用 §5 已确认的全部中文文案及 §5.1 的英文推荐文案。
3. **跟进目标** Windows 在下一次功能发布中与 R66 一并跟进（计划版本 `0.3.0`），Android 在下一次 `fusion` 发布中跟进。两条线各自推进。共享目录发布 tag 与 `min_client_versions.windows`、`min_client_versions.android` 的确切值由 owner 在共享目录发布时确定。

---

> 以下第 1–8 节是早期 Phase 5 的研究与 Phase 5B 落档。其中的状态和实施顺序均对应当时的研究节点。

## 1. 目标与边界

词库负责词语、读音、词频/权重和候选排序；MoQi 码表只负责辅助筛选，不能把词库更新与用户输入历史上传绑定。方案优先复用 LibIME 的 `pinyindict` 格式、编译器、运行时和用户学习能力，不重新实现拼音解码或候选排序器。

本方案覆盖：

- 来源登记、版本固定、许可证与再分发审计；
- Rime/原生 LibIME 输入转换为 LibIME 字典；
- 官方字典与第三方来源的重叠、读音冲突和权重冲突分析；
- 可复现构建、round-trip 校验、SHA-256 manifest 和 artifact 保留；
- 研究 artifact、测试分发和正式发布候选之间的晋级门槛；
- 后续 Android 词库安装/更新的原子替换、失败恢复和隐私边界。

本方案不承诺当前已有联网更新 UI、后台下载、词库选择器或 APK 内置第三方词库；这些属于后续实现批次。

## 2. 当时的研究状态与证据边界

以下成果位于 `origin/tools/wanxiang-libime-build`，尚未合入 `main`，因此只能作为研究分支已验证的脚本/PoC 记录：

| 研究成果 | 研究分支提交 | 已验证内容 | `main` 状态 |
|---|---|---|---|
| 官方 LibIME 权重分布 | `8a4f1de` | 下载固定的 `dict-20260907.tar.zst`，校验 SHA-256，编译并统计 `sc`/`extb` 权重 | 未实现 |
| 第三方权重冲突审计 | `91135f8` | 比较官方非零权重与 Custom/Wanxiang 的 exact `(word,pinyin)` 命中，输出冲突表 | 未实现 |
| 主流词库构建 | `1eed3bd`～`0294bd3`（含 `98112f3`、`42b49ab`） | 构建 Ice、Frost、Wanxiang jichu、Custom 的 LibIME artifact，记录来源 commit、计数和 SHA-256 | 未实现 |
| 三词库重叠分析 | 研究分支 workflow（含 fixed 版本） | 统计 exact word+pinyin、词集合、读音差异和相对官方新增项 | 未实现 |
| Wanxiang W1 转换 | 研究分支 `build-wanxiang-libime.yml` | jichu YAML → LibIME 文本/二进制、拒绝行记录、round-trip 检查 | 未实现 |

研究分支新增的 workflow 文件不属于当前 `main`。Phase 5B 的生产 workflow 是
`.github/workflows/build-dictionaries.yml`，其输入和发布集合由
`tools/dict-builder/manifest.json` 固定；本文不把没有固定 run/artifact 链接的
研究结果写成已发布数据。

## 3. 词库层次与候选构成

推荐采用三层模型：

1. **官方基线**：Fcitx/LibIME 官方字典，提供已知运行时兼容性和基础权重分布；
2. **项目发布包**：经来源、许可证、重叠和权重审计后选定的第三方增量或合并字典；
3. **用户学习层**：继续使用 LibIME 既有学习数据，独立于可下载词库包。

首轮研究候选包括 Rime Ice、Rime Frost、Wanxiang `jichu` 核心和 CustomPinyinDictionary。它们不是默认选择，也不是已经接受的发布组合。Wanxiang 首轮仅评估 `jichu` 核心，避免把完整仓库导入范围误写成已批准方案。

第三方词库的默认权重规则应保持保守：新增 `(word,pinyin)` 先以 `0` 构建；只有 exact pair 命中官方且官方已有负权重时，才允许继承该官方负权重。任何改变官方非零权重含义的规则，都必须有独立报告和候选体验验证，不能仅凭词库大小决定取舍。

## 4. 可复现输入与转换契约

每次构建必须产生 `MANIFEST.json`，至少记录：

- 来源仓库、分支/tag 或完整 commit；
- 下载 URL、解析日期和原始文件 SHA-256；
- 转换器版本/提交、规则版本和 LibIME 工具版本；
- 输入条数、去重条数、拒绝条数、继承官方负权重条数；
- 输出 `.dict` 的 SHA-256、大小和 round-trip 结果；
- 许可证、限制和是否允许项目再分发。

转换契约：

- Rime YAML 解析 front matter 和 `import_tables`，递归导入时记录实际读取文件；
- 拼音统一处理音调、`ü`/`u:` 到 `v` 的表示，并拒绝不符合 LibIME 输入语法的行；
- `(word,pinyin)` 去重，所有拒绝行进入可审计的 TSV，而不是静默丢弃；
- 用 `libime_pinyindict` 编译后立即 dump round-trip，输出非空且结构可解析；
- 只允许固定来源和固定 hash 进入候选 artifact。研究 workflow 当前对 Wanxiang 分支、部分 Rime/Custom 来源仍未完全 pin，必须先补齐才可进入发布流程。

## 5. 审计与质量门槛

候选晋级前至少完成以下检查：

1. **来源与许可**：确认词库、转换结果及必要的上游数据允许项目按目标渠道再分发；无法确认时保留为 research-only，不进入 APK 或公开下载目录。
2. **格式完整性**：转换拒绝数、重复数、round-trip 和 SHA-256 均有记录；失败不得生成可安装的候选包。
3. **重叠分析**：分别报告 exact pair、词集合、同词异读音以及相对官方新增项；不能只报告总行数。
4. **权重冲突**：列出第三方命中官方非零权重的完整冲突表，区分负权重和正权重；不允许第三方 `0` 路径无意覆盖官方惩罚。
5. **体验验证**：在相同 LibIME/runtime 下比较常用词、长词、多音字、英文/数字边界、候选排序和用户学习行为；研究统计不等于产品体验通过。
6. **安装安全**：后续实现下载时使用临时文件、逐文件 hash 校验、原子替换和失败清理；更新失败不得破坏上一个可用词库。

## 6. 后续实现拆分

### M1 — 研究输入冻结

- 为每个候选补齐完整 commit、原始文件 hash、许可证结论和转换规则版本；
- 把研究分支 workflow 的报告/artifact 链接纳入 manifest 记录；
- 复核官方 `dict-20260907` 是否仍是目标发布线的正确基线，不以日期本身替代版本决策。

### M2 — 候选构建与离线验证

- 将构建逻辑迁入明确的发布/工具位置前，先完成小范围源码评审；
- 生成官方、增量和合并候选，保存 manifest、冲突表、拒绝表和 round-trip 结果；
- 只把许可证清晰且质量门槛通过的候选标为 release candidate。

### M3 — Android 词库管理器

- 设计目录字段：名称、版本、来源、许可证、大小、hash、安装状态和已知限制；
- 实现下载、暂停/重试、空间检查、hash 校验、原子安装、更新、删除和回滚；
- 词库更新与用户学习数据完全分离；不上传输入历史，不把用户数据作为词库训练或更新的隐含来源；
- 运行时只打开已安装且校验通过的 artifact，更新时保留旧版本直到新版本完成校验。

### M4 — 产品验收

- 离线启动、首次安装、断点/失败重试、校验失败、低空间、更新中断、删除和回滚；
- 词库切换不破坏 composition、partial selection、MoQi Auxiliary Filter 或用户学习；
- 两台目标设备上的性能、存储占用和候选排序回归；
- 发布前再次审查许可证、来源 pin、manifest 与最终 APK/下载 artifact 一致性。

## 7. Phase 5B 实现事实

`tools/dict-builder/build.py` 使用深度为 1 的固定提交 fetch，校验官方
`dict-20260907` 输入和上游 LICENSE 文件 hash，调用 Phase 5A converter 与
真实 `libime_pinyindict`，并生成 `.dict`、`SHA256SUMS` 和简化 `index.json`。
Frost 与 Wanxiang `jichu` 是当前 release set；Ice 和 Custom 的排除理由与
固定来源均记录在 manifest 和 `docs/phase5b-dictionary-build.md`。workflow
重复构建并逐字节比较产物，普通手动运行只上传验证 artifact，只有
maintainer 创建的 `dictionary-v*` tag 才创建 GitHub Release。

## 8. Phase 5B 当时结论

当前仍接受“先研究、再冻结来源和规则、再发布候选、最后实现管理器”的顺序。
Phase 5B 已完成前两步及固定构建/release 基础设施，并只把 Frost 与
Wanxiang `jichu` 纳入生产 release set；Ice 和 Custom 仍是非发布候选。下一批
才是 Android 管理器，不得把本批次扩展为业务代码、下载 UI 或运行时修改。
