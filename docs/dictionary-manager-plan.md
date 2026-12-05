# 词库管理方案（Phase 5 文档轨）

> **Historical note (2026-12-05):** This document records the initial Phase 5
> dictionary plan. The dictionary builder (`tools/dict-builder/**`) and build
> workflow (`.github/workflows/build-dictionaries.yml`) referenced below moved
> with preserved Git history to [`choicky/fusion-dictionaries`](https://github.com/choicky/fusion-dictionaries);
> current dictionary release status and pins live in [`docs/ROADMAP.md`](ROADMAP.md#shared-engine-pin-set).

> 本文是早期 Phase 5 的词库研究、构建、审计与发布方案落档。Android 与 Windows 词库管理器及目录发布均已落地，当前状态与钉点见 [`docs/ROADMAP.md`](ROADMAP.md#shared-engine-pin-set)。

## 当前目录安装规则

<a id="catalog-install-policy"></a>The cross-line dictionary rule is that a catalog download installs disabled, an update keeps the current enabled state, and a manual import is enabled. A downloaded dictionary must not change candidates before the user confirms enabling it, and installing disabled also prevents several large general dictionaries from loading at once ([M1 measurement](dictionary-v1.2.0-measurement.md#m1b--single-process-load-time-and-rss)). Windows follows this rule from `v0.1.0` (R63). Android follows this rule since `v0.1.3-fusion.17`.

## 下一版词库目录索引设计（提案，待 owner 决策）

<a id="catalog-index-next-design"></a>本节定义下一版共享词库目录索引（`index.json`）的设计方案，目标是让 `choicky/fusion-dictionaries` 产出的 `index.json` 成为**分类使用建议文案**与**单条词库中文署名、改动说明、使用限制文案**的唯一事实来源，消除当前在 `fusion-controller`、`fusion-windows` 与 `fcitx5-android` 之间散落的多份副本。

- **范围**：仅设计；本批次不发布新索引、不改动 Windows/Android 消费者代码、不改动共享引擎钉点（`fcitx5` / `LibIME` / `fcitx5-chinese-addons` 保持不变）、不修改 `docs/ROADMAP.md` 的 line-status 表。
- **影响范围**：同时影响 Windows 线与 Android 线（共享目录数据）；两条线各自独立跟进、独立验证并各自记录 release note。

### 1. 现状事实与单一来源缺口

1. **当前推荐文案与署名/声明文案分布（待消除的重复副本）**：
   - `fusion-controller`：
     - `docs/dictionary-v1.2.0-measurement.md`（M1(d)，L170–L178）：保存中英文通用词库/中文维基使用建议及 Windows InfoBar 短文案。
     - `docs/dictionary-manager-plan.md`（L11–L14）：跨线目录安装规则（引用 M1(b)）。
     - `docs/THIRD_PARTY_LICENSES.md`（L21–L25、L76–L112）：5 个第三方词库的公开许可、来源与 2026 年 10 月维护者许可摘要记录（不公开私密通信）。
   - `fusion-dictionaries`：
     - `tools/dict-builder/manifest.json`（L39–L41、L59–L61、L83–L85、L107–L109、L132–L144）与 `tools/dict-builder/build.py`（L95–L113、L364–L366）：仅携带英文 `limitations`、`attribution`、`modification_statement`（以及 `rime-ice` 的英文 `notice_sources` 用于生成 `.NOTICE`），无分类建议文案，无中文署名/改动/限制字段。
   - `fusion-windows`（`main` `130b2e9`）：
     - `src/settings-winui3/FusionSettings.App/Views/CatalogDictionarySection.cs`：L14 硬编码短中文建议（`Recommendation`）；L30/L37 硬编码分组标题中的建议语（`"通用词库（建议只启用一个）"`、`"专有名词词库（可选补充）"`）。
     - `src/settings-winui3/FusionSettings.App/Views/CatalogDictionaryRow.cs`（L123–L125）：在中文标签「署名」「改动说明」「使用限制」下直接展示 `index.json` 的英文 `Attribution`、`ModificationStatement`、`Limitations`。
     - `src/settings-winui3/FusionSettings.Core/Dictionaries/DictionaryCatalog.cs`（L49–L51、L120、L141–L142）：仅解析英文三字段；`PresentationMap.cs`（L38–L40）与 `DictionaryPlacements.cs`（L7–L20）仅映射 Host 选项，不含第三方词库建议或署名文案。
   - `fcitx5-android`（`fusion` `475ab88`）：
     - `app/src/main/res/values/dictionary_ui_v2.xml`（L7–L10）与 `app/src/main/res/values-zh-rCN/dictionary_ui_v2.xml`（L7–L10）：硬编码英/中 `dictionary_general_recommendation`（通过 `DictionaryPresentation.kt` L63–L78 动态填入通用词库名，由 `DictionaryManagerUi.kt` L176–L191 渲染在 `CatalogGeneral` 分组标题下）。
     - `app/src/main/res/values/strings.xml`（L63）与 `app/src/main/res/values-zh-rCN/strings.xml`（L63）：硬编码英/中 `dictionary_normalization_notice`，由 `PinyinDictionaryFragment.kt`（L327–L330 详情页、L552–L555 下载确认框）叠加在英文 `attribution`、`modificationStatement`、`limitations` 之后。
     - `app/src/main/java/org/fcitx/fcitx5/android/data/pinyin/PinyinDictionaryCatalog.kt`（L46–L48、L104–L107、L228–L230、L293–L295）：仅解析英文三字段。

2. **已发布消费者对 `index.json` v3 未知字段的处理（均忽略，不会拒绝）**：
   - Windows `DictionaryCatalog.cs`（L81–L147）：使用 `System.Text.Json.JsonDocument.Parse` 按名读取属性（`GetProperty` / `Field`），不枚举额外属性，**忽略未知字段**。
   - Windows `tools/package/catalog-check/Program.cs`（L31–L35）：直接调用 `DictionaryCatalog.Load`，**忽略未知字段**。
   - Android `PinyinDictionaryCatalog.kt`（L127、L190）：使用 `Json { ignoreUnknownKeys = true }` 反序列化，**忽略未知字段**。
   - 此外，两条线当前均在构建/打包阶段按精确 SHA-256 固定 `index.json`（Windows `cmake/pins.cmake` + `tools/package/build-package.ps1` L224；Android `PinyinDictionaryCatalog.kt` L118–L120 内嵌资产），已发布客户端不会动态拉取远端新 `index.json`。

3. **`fusion-dictionaries` 当前构建、校验与发布链路**：
   - `tools/dict-builder/manifest.json` 固定工具链、官方基线与 5 个词库源；`tools/dict-builder/build.py` 调用 `convert.py`、固定 `libime_pinyindict` 与 `rime_deployer` 生成 `.dict`、`.LICENSE`、`.NOTICE`、`index.json`、`SHA256SUMS` 与 `audit.json`。
   - `build.py`（L236–L240、L405–L415）仅检查 `category` 枚举、`display_name_zh` 非空以及各产物大小与 SHA-256，暂无正式 JSON Schema 校验或文案长度/字符约束检查；`test_converter.py`（L118–L168）仅检查 `manifest.json` 静态字段与 `NOTICE`/`SHA256SUMS` 辅助函数。
   - `.github/workflows/build-dictionaries.yml` 在 `ubuntu-24.04` 上双构建逐字节比对（`cmp`），PR 与 `workflow_dispatch` 仅上传验证产物，仅 `dictionary-v*` tag 触发 `softprops/action-gh-release@v2` 发布。

### 2. 新增字段设计与消费者展示映射

`index.json` 成为下列文案的**唯一权威来源**；消费者在跟进新索引后删除本地硬编码副本（并从目录详情页/下载确认框移除重复的 `dictionary_normalization_notice`）。

#### 2.1 顶层分类建议对象（`categories`）

新增顶层必填对象 `categories`，键集合必须覆盖 `dictionaries[]` 中出现的所有 `category` 值，且至少包含 `"general"` 与 `"proper_noun"`：

| 字段路径 | 类型 | 必填 | 长度上限（trim 后 Unicode 字符数） | 格式约束 | 消费者展示位置 |
|---|---|---:|---|---|---|
| `categories.<key>.recommendation_zh` | `string` | 是 | `1..300` | 纯文本单段，无控制字符、无 HTML/Markdown、无格式占位符 | Android（中文 locale）：`DictionaryManagerUi` 对应分组标题（`CatalogGeneral` / `CatalogProperNoun`）下说明文案 |
| `categories.<key>.recommendation_en` | `string` | 是 | `1..500` | 同上 | Android（非中文 locale）：同上 |
| `categories.<key>.short_recommendation_zh` | `string` | 是 | `1..80` | 纯文本单句，无换行与控制字符 | Windows：`CatalogDictionarySection` 通用词库 `InfoBar.Message`（多选警告时保留动态 `Title` 与 `Warning` 级别）；专有名词分组下紧凑提示（`PageChrome.Note`） |
| `categories.<key>.short_recommendation_en` | `string` | 是 | `1..160` | 同上 | 预留给后续英文紧凑横幅/InfoBar；构建期同样强制校验 |

说明：建议文案在 `index.json` 中自包含当期成员名称，不再使用 `%1$s` 占位符；词库集合变化时只需更新 `manifest.json` 并重新生成 `index.json`，无需同步修改两端代码或字符串资源。

#### 2.2 单条词库中文署名、改动与限制字段（`dictionaries[]`）

与现有 `display_name` / `display_name_zh` 命名保持一致，保留原有英文 `attribution`、`modification_statement`、`limitations`（用于英文 UI 与 `.NOTICE` 溯源），为 `dictionaries[]` 的每条记录新增三个必填中文字段：

| 字段 | 类型 | 必填 | 长度上限（trim 后 Unicode 字符数） | 格式约束 | 消费者展示位置 |
|---|---|---:|---|---|---|
| `attribution_zh` | `string` | 是 | `1..400` | 纯文本，无控制字符、无 HTML | Windows：`CatalogDictionaryRow`「许可证与来源」对话框「署名」行；Android：`PinyinDictionaryFragment` 详情页与下载确认框（中文 locale 优先展示，非中文回退 `attribution`） |
| `modification_statement_zh` | `string` | 是 | `1..300` | 纯文本，无控制字符、无 HTML；完整包含官方负值保留说明 | Windows：「许可证与来源」对话框「改动说明」行；Android：详情页与下载确认框（中文 locale 优先展示，非中文回退 `modification_statement`） |
| `limitations_zh` | `string` | 是 | `1..300` | 纯文本，无控制字符、无 HTML | Windows：「许可证与来源」对话框「使用限制」行；Android：详情页与下载确认框（中文 locale 优先展示，非中文回退 `limitations`） |

#### 2.3 消费者硬编码文案移除清单

- **Windows（`fusion-windows`）**：
  - 删除 `CatalogDictionarySection.cs` L14 的硬编码常量 `Recommendation`，改读 `categories["general"].short_recommendation_zh`；专有名词分组提示改读 `categories["proper_noun"].short_recommendation_zh`。
  - `CatalogDictionaryRow.cs` L123–L125 改展示 `AttributionZh`、`ModificationStatementZh`、`LimitationsZh`；继续保留经 SHA-256 校验的 `.NOTICE`（声明全文）与 `.LICENSE`（许可证全文）折叠区。
- **Android（`fcitx5-android` `fusion` 分支）**：
  - 删除 `values/dictionary_ui_v2.xml` L7–L10 与 `values-zh-rCN/dictionary_ui_v2.xml` L7–L10 的 `dictionary_general_recommendation`，以及 `DictionaryPresentation.kt` L63–L78 的 `generalDictionaryNames()`；`DictionaryManagerUi.kt` 在 `CatalogGeneral` 与 `CatalogProperNoun` 分组标题下分别读取 `categories["general"]` / `categories["proper_noun"]` 的按 locale 选择的 `recommendation_*`。
  - `PinyinDictionaryFragment.kt` L327–L330 与 L552–L555 改用按 locale 选择的 `attribution*` / `modificationStatement*` / `limitations*`，并移除目录详情页与下载确认框中重复的 `R.string.dictionary_normalization_notice`。
- **Controller（`fusion-controller`）**：
  - `docs/dictionary-v1.2.0-measurement.md` 保留为 `dictionary-v1.2.0` 的测量证据与历史记录，不再作为客户端复制文案的来源。

### 3. Schema 版本选择与迁移方案（待 owner 决策）

经源码核实，已发布的 Windows（`v0.1.0`/`v0.1.1`）与 Android（`v0.1.3-fusion.17`）均忽略 `index.json` v3 中的未知字段，因此 **v3 增补**与 **v4 升级**在技术上均可行。两方案对比如下，**推荐方案 B（`v4`）**，最终由 owner 决定：

| 维度 | 方案 A：`fcitx5-moqi-dictionary-index-v3` 增补 | 方案 B：`fcitx5-moqi-dictionary-index-v4`（推荐） |
|---|---|---|
| `schema` 字符串 | 保持 `"fcitx5-moqi-dictionary-index-v3"` | 升级为 `"fcitx5-moqi-dictionary-index-v4"` |
| 旧客户端 + 新索引 | 已发布客户端继续绑定 `dictionary-v1.2.0` SHA-256；即使将旧 v3 解析器直接指向新索引，也因忽略未知字段而正常解析（仅读旧英文字段） | 已发布客户端继续绑定 `dictionary-v1.2.0` SHA-256；若旧 v3 解析器直接读取新索引，在 `schema` 校验处立即 fail-closed 拒绝 |
| 新客户端 + 旧索引（`dictionary-v1.2.0`） | 新客户端把新增字段设为必填，在缺失 `categories` / `*_zh` 时 fail-closed 拒绝 | 在 `schema` 校验处立即 fail-closed 拒绝，无“同一 `v3` 名称对应两套必填字段”的歧义 |
| 与跨语言一致性校验的配合 | 同一 `v3` schema 名在历史 `v1.2.0` 与新发布之间存在两套必填集合，测试夹具需区分新旧 v3 | `v4` 与新契约、新共享测试夹具一一对应，边界最清晰 |
| `min_client_versions` | 可保持 `{"android": "0.1.3", "windows": "0.1.0"}`（若允许旧 v3 解析器读取），或提升为首个读取新字段的双线版本 | 提升为首个支持 v4 的双线版本（见下述版本号比较规则） |

#### `min_client_versions` 语义说明

- **Windows**：`DictionaryCatalog.cs`（L85–L87、L188–L189）要求 `min_client_versions.windows` 严格匹配 `MAJOR.MINOR.PATCH`（`\A[0-9]+[.][0-9]+[.][0-9]+\z`），并在加载时拒绝低于该版本的客户端（例如下一 Windows 版本 `0.1.2`）。
- **Android**：`PinyinDictionaryCatalog.kt`（L151–L167）按 `.` 与 `-` 切分后提取全部数字段逐位比较（`0.1.3-fusion.17` 解析为 `[0, 1, 3, 17]`）。因此若 Android 在 `0.1.3-fusion.N`（如 `0.1.3-fusion.18`）跟进，`min_client_versions.android` 需写为 `"0.1.3.18"` 才能区分 `fusion.17` 与 `fusion.18`（或若升级次版本则写为 `"0.1.4"`）。无论选择哪种格式，均须纳入下节跨语言契约测试。

#### 迁移步骤与双线完成条件

1. **共享数据发布（`choicky/fusion-dictionaries`）**：
   - 合入新 schema、共享一致性测试夹具、`manifest.json` 中文文案、`build.py` 校验与 CI 测试后，打新 tag（如 `dictionary-v1.3.0`）由 CI 发布。
   - **保留 `dictionary-v1.2.0` 完整发布产物不删**，供已安装的旧客户端（Windows `v0.1.0`/`v0.1.1`、Android `v0.1.3-fusion.17`）继续使用，直至双线完成跟进且 owner 批准退役。
   - 若词库源文件未变动，可使用 `--carry-forward-dir` 逐字节沿用 `dictionary-v1.2.0` 的 `.dict` 载荷（`build.py` 仍做解压 DATrie 载荷逐字节复核）。
2. **Windows 线完成条件（目标版本由 owner 确认，如 `v0.1.2`）**：
   - `fusion-windows` 更新 `cmake/pins.cmake` 指向新 tag 与新 `index.json` SHA-256；
   - 更新 `DictionaryCatalog.cs`、`CatalogDictionarySection.cs`、`CatalogDictionaryRow.cs`，移除硬编码推荐文案并展示中文署名/改动/限制；
   - `FusionSettings.Core.Tests` 接入共享一致性测试夹具并通过，`catalog-check` 与打包校验通过，Settings UI 实测确认；
   - 在 Windows 线自己的 release note 中记录词库目录升级与文案单一来源化。
3. **Android 线完成条件（目标版本由 owner 确认，如 `v0.1.3-fusion.18` 或 `v0.1.4`）**：
   - `fcitx5-android`（`fusion` 分支）嵌入新 `index.json` 并在 `PinyinDictionaryCatalog.kt` 固定新 tag 与 SHA-256；
   - 更新 `PinyinDictionaryCatalog.kt`、`DictionaryManagerUi.kt`、`PinyinDictionaryFragment.kt`，移除硬编码 `dictionary_general_recommendation`、无用的 `generalDictionaryNames()` 及重复的 `dictionary_normalization_notice`；
   - `PinyinDictionaryCatalogTest` 接入同一份共享一致性测试夹具并通过，完成独立构建与设备验收；
   - 在 Android 线自己的 release note 中记录词库目录升级与文案单一来源化。
4. **Controller 收口**：两条线各自完成后，再更新 `docs/ROADMAP.md` 的共享数据表与 line-status 表，并由 owner 决定何时退役 `dictionary-v1.2.0`。

### 4. 跨语言一致性校验设计

源码核对发现，当前 Windows（C# `DictionaryCatalog.cs`）与 Android（Kotlin `PinyinDictionaryCatalog.kt`）的 v3 校验器在多个已有规则上存在分歧：

- `build` 与 `compatibility` 对象：Windows 强校验，Android 完全忽略（测试夹具甚至写入 `"compatibility": "libime-1.1"` 字符串）。
- 未知 `category`：Windows 拒绝整个目录，Android 仅跳过该条目。
- `license_file` / `notice_file` 命名、`entry_count > 0`、`id` 安全字符、`source_revision` 40 位十六进制、`https://` URL：Windows 强校验，Android 未校验或允许为空。
- `sha256` 大小写：Windows 允许大写（`[0-9a-fA-F]{64}`），Android 仅允许小写（`^[0-9a-f]{64}$`）。

为防止三端校验器（Python / C# / Kotlin）再次分歧，由 `choicky/fusion-dictionaries` 发布两份机读契约文件（放在 `tools/dict-builder/schema/` 并随 `dictionary-v*` release 同步归档）：

1. **`index.schema.json`**（JSON Schema Draft 2020-12）：唯一规范性 schema，覆盖所有必填字段、正则（含小写 64 位 `sha256`、40 位小写 `source_revision`、安全 `id`、`https://` URL、`min_client_versions` 格式）、`categories` 键与 `dictionaries[].category` 的一致性规则、以及文本字段长度上限与禁止控制字符约束。
2. **`conformance-fixtures.json`**（跨语言一致性测试集）：包含一组带稳定 `case_id` 与预期结果（`accept` / `accept_filtered_empty` / `reject`）的 JSON 用例：
   - **正向用例**：最小合法目录、完整 5 词库目录、`technical_approved: false` / `distribution_approved: false`（目录合法但条目被过滤）、以及（若选 v3 增补）携带额外未知字段的合法目录。
   - **负向用例**：逐项覆盖 `schema` 错误、`min_client_versions` 缺失任一平台键（`android`/`windows`）或格式非法、`categories` 缺失或缺少被引用分类、任一文本字段为空/纯空白/超长/含控制字符、缺失任一 `dictionaries[]` 必填字段（含 `*_zh`）、`sha256` 含大写或长度错误、`source_revision` 非 40 位十六进制、非 HTTPS 链接、`artifact`/`license_file`/`notice_file` 命名不符、重复 `id`、未知 `category`、非正 `size`/`entry_count`、缺失 `build`/`compatibility` 必填字段。
   - **三端强制接入**：
     - `fusion-dictionaries` CI：校验真实生成的 `index.json` 与 `conformance-fixtures.json` 全部用例均与 `index.schema.json` 一致；
     - `fusion-windows`（`FusionSettings.Core.Tests`）：固定引入同一份 `conformance-fixtures.json`（校验其 SHA-256），逐条喂给 `DictionaryCatalog.Load`，任意分歧即测试失败；
     - `fcitx5-android`（`PinyinDictionaryCatalogTest`）：固定引入同一份 `conformance-fixtures.json`（校验相同 SHA-256），逐条喂给 `PinyinDictionaryCatalog.parseIndex`，任意分歧即测试失败。
   - 实现阶段同步收口上述已有分歧（建议统一规则：小写 64 位十六进制 SHA-256、强制校验 `build`/`compatibility`/`license_file`/`notice_file`/`entry_count > 0`/`https://`/`source_revision`、未知 `category` 统一拒绝整个目录，由共享测试集锁定）。

### 5. 中文文案草案（仅基于公开记录，逐项待 owner 确认）

以下全部文案仅依据现有公开记录起草（`docs/dictionary-v1.2.0-measurement.md`、`docs/THIRD_PARTY_LICENSES.md`、`fusion-dictionaries/tools/dict-builder/manifest.json`）。所有者与各词库维护者的私人往来邮件保持私密，公开仓库与 `index.json` 仅保留公开摘要。**每一项均标记为「待 owner 确认 / owner to confirm」，未经确认不入 `manifest.json` 或发布。**

#### 5.1 分类建议文案（`categories`）

| 分类与字段 | 草案文案 | 公开依据 | 状态 |
|---|---|---|---|
| `general.recommendation_zh` | `通用词库（白霜、万象、自定义拼音词库、雾凇）建议只启用其中一个。同时启用多个通用词库会多占内存、拖慢加载，而候选几乎没有改善。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L176（拆分出通用词库部分） | 待 owner 确认 / owner to confirm |
| `general.recommendation_en` | `Enable only one general dictionary (Rime Frost, Wanxiang (jichu), CustomPinyinDictionary, or Rime Ice). Enabling several general dictionaries adds memory use and load time while barely changing candidates.` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L177（拆分出通用词库部分） | 待 owner 确认 / owner to confirm |
| `general.short_recommendation_zh` | `同时启用多个通用词库会多占内存、拖慢加载，候选几乎没有改善。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L178 | 待 owner 确认 / owner to confirm |
| `general.short_recommendation_en` | `Enabling several general dictionaries adds memory use and load time while barely changing candidates.` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L177–L178 | 待 owner 确认 / owner to confirm |
| `proper_noun.recommendation_zh` | `专有名词词库（中文维基）收录人名、地名、作品名等专有名词，可与一个通用词库同时启用，作为补充。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L176（专有名词部分） | 待 owner 确认 / owner to confirm |
| `proper_noun.recommendation_en` | `Proper-noun dictionaries (fcitx5-pinyin-zhwiki) contain proper nouns such as people, places, and works, and can be enabled alongside one general dictionary as a supplement.` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L177（专有名词部分） | 待 owner 确认 / owner to confirm |
| `proper_noun.short_recommendation_zh` | `收录人名、地名、作品名等专有名词，可与一个通用词库同时启用作为补充。` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L176 | 待 owner 确认 / owner to confirm |
| `proper_noun.short_recommendation_en` | `Contains proper nouns such as people, places, and works; optional companion to one general dictionary.` | `docs/dictionary-v1.2.0-measurement.md` M1(d) L177 | 待 owner 确认 / owner to confirm |

#### 5.2 单条词库中文署名、改动说明与使用限制（`dictionaries[]`）

| 词库 `id` | 字段 | 草案文案 | 公开依据 | 状态 |
|---|---|---|---|---|
| `rime-frost`（白霜） | `attribution_zh` | `Rime-Frost（白霜拼音）贡献者（gaboolic/rime-frost）；来源修订版本见上方固定提交记录。` | `manifest.json` L40、`THIRD_PARTY_LICENSES.md` L21/L101 | 待 owner 确认 / owner to confirm |
| `rime-frost` | `modification_statement_zh` | `已从 Rime 词库格式转换为 Fcitx5/LibIME 格式并按官方基础词库归一化；与官方词库完全匹配且带有负值的词条保留原官方负值，其余词条权重置为 0。` | `manifest.json` L22/L41 | 待 owner 确认 / owner to confirm |
| `rime-frost` | `limitations_zh` | `由固定版本的 Rime 源词库转换生成为 LibIME pinyindict 格式，不保留原 Rime 词频权重。` | `manifest.json` L39、`fusion-dictionaries/docs/phase5b-dictionary-build.md` L30–L31 | 待 owner 确认 / owner to confirm |
| `rime-wanxiang`（万象） | `attribution_zh` | `Rime-Wanxiang（万象拼音）贡献者（amzxyz/rime-wanxiang）；仅包含固定的 jichu 基础词表。` | `manifest.json` L60、`THIRD_PARTY_LICENSES.md` L22/L102 | 待 owner 确认 / owner to confirm |
| `rime-wanxiang` | `modification_statement_zh` | `已从 Rime 词库格式转换为 Fcitx5/LibIME 格式并按官方基础词库归一化；与官方词库完全匹配且带有负值的词条保留原官方负值，其余词条权重置为 0。` | `manifest.json` L22/L61 | 待 owner 确认 / owner to confirm |
| `rime-wanxiang` | `limitations_zh` | `仅收录固定提交中的 jichu 基础词表，不含万象仓库的其他扩展词表或语法模型。` | `manifest.json` L59 | 待 owner 确认 / owner to confirm |
| `custom-pinyin`（自定义拼音词库） | `attribution_zh` | `wuhgit/CustomPinyinDictionary；其上游 README 列出的第三方数据来源（含 FREEMDICT、Administrative-divisions-of-China、wgii、customs.gov.cn、国家统计局等）各自权利与署名继续适用。` | `manifest.json` L84、`THIRD_PARTY_LICENSES.md` L23/L103 | 待 owner 确认 / owner to confirm |
| `custom-pinyin` | `modification_statement_zh` | `已针对 Fcitx5/LibIME 兼容性重新导出并按官方基础词库归一化；与官方词库完全匹配且带有负值的词条保留原官方负值，其余词条权重置为 0。` | `manifest.json` L22/L85 | 待 owner 确认 / owner to confirm |
| `custom-pinyin` | `limitations_zh` | `已按固定官方 LibIME 基础词库归一化；上游 README 所列第三方词源的各自署名与条款继续适用。` | `manifest.json` L83 | 待 owner 确认 / owner to confirm |
| `zhwiki`（中文维基） | `attribution_zh` | `felixonmars/fcitx5-pinyin-zhwiki；词条数据派生自维基媒体（Wikimedia）转储，保留维基媒体署名、GFDL-1.3-or-later 与 CC-BY-SA-4.0 声明、适用使用条款及来源与修改说明。` | `manifest.json` L108、`THIRD_PARTY_LICENSES.md` L24/L89–L97/L104 | 待 owner 确认 / owner to confirm |
| `zhwiki` | `modification_statement_zh` | `基于 fcitx5-pinyin-zhwiki / 维基媒体数据转换并按官方基础词库归一化以适配 Fcitx5/LibIME；与官方词库完全匹配且带有负值的词条保留原官方负值，其余词条权重置为 0。` | `manifest.json` L22/L109 | 待 owner 确认 / owner to confirm |
| `zhwiki` | `limitations_zh` | `派生自维基媒体数据，受适用使用条款、例外规定、署名及相同方式共享（ShareAlike）与来源披露义务约束；主要用于人名、地名、作品名等专有名词补充。` | `manifest.json` L107、`dictionary-v1.2.0-measurement.md` M1(d) L159–L165 | 待 owner 确认 / owner to confirm |
| `rime-ice`（雾凇） | `attribution_zh` | `Rime-Ice（雾凇拼音）贡献者（iDvel/rime-ice）；包含 8105、base、ext、tencent、others 词表，所引上游来源含维基词典、北语字频表、华宇野风系统词库、THUOCL、indiejoseph Gist、腾讯词向量及 rime-essay-simp（简化字八股文）。请保留雾凇及各上游数据来源署名，详见声明全文（NOTICE）。` | `manifest.json` L133/L135–L144、`THIRD_PARTY_LICENSES.md` L25/L105–L112 | 待 owner 确认 / owner to confirm |
| `rime-ice` | `modification_statement_zh` | `通过固定版本 Librime（388911c5）从 Rime-Ice 固定提交（3aea6d36）物化词表后，转换为 Fcitx5/LibIME 格式并按官方基础词库归一化；与官方词库完全匹配且带有负值的词条保留原官方负值，其余词条权重置为 0。` | `manifest.json` L22/L134 | 待 owner 确认 / owner to confirm |
| `rime-ice` | `limitations_zh` | `通过固定版本 Librime（388911c5）从 Rime-Ice（3aea6d36）物化并转换为 LibIME pinyindict 格式，不保留原 Rime 词频权重；各分源许可与维护者许可摘要见声明全文（NOTICE）。` | `manifest.json` L132/L135–L144、`THIRD_PARTY_LICENSES.md` L76–L87 | 待 owner 确认 / owner to confirm |

### 6. 待 owner 决策事项

1. **Schema 版本选择**：采用方案 A（`v3` 增补）还是方案 B（`v4`，推荐）。
2. **全部中文文案确认**：逐项确认第 5 节表 5.1 与表 5.2 中的所有中（及配套英）文案措辞。
3. **双线跟进节奏与目标版本**：确认 `fusion-dictionaries` 新 release tag（如 `dictionary-v1.3.0`）、Windows 线跟进版本（如 `v0.1.2`）与 Android 线跟进版本（如 `v0.1.3-fusion.18` 或 `v0.1.4`）及 `min_client_versions` 取值。

---

> 以下第 1–8 节为早期 Phase 5 词库研究与 Phase 5B 落档基线，保留作历史溯源，不覆盖上文当前规则与下一版索引设计提案。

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

## 2. 当前事实与证据边界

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

## 8. 当前结论

当前仍接受“先研究、再冻结来源和规则、再发布候选、最后实现管理器”的顺序。
Phase 5B 已完成前两步及固定构建/release 基础设施，并只把 Frost 与
Wanxiang `jichu` 纳入生产 release set；Ice 和 Custom 仍是非发布候选。下一批
才是 Android 管理器，不得把本批次扩展为业务代码、下载 UI 或运行时修改。
