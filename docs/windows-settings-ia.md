# Windows 设置程序信息架构（菜单梳理）

状态：owner 于 2026-12-05 确认 [R65](windows-stage6-plan.md#r65) 的设置结构。后续短语编辑器的设计与状态见 §4.6。
owner 于 2026-12-28 确认 [R93](windows-stage6-plan.md#r93) 的整理，本文件已按整理后的结构书写，实现状态见该行。
适用：Windows 线（fusion-windows 的 FusionSettings.App / FusionSettings.Core）。
权威：本文件是 Windows 设置结构（入口、分组、主副位置规则、依赖规则和暂不支持的设置清单）的权威依据。
界面显示名称和说明的准确措辞以 fusion-windows 的 `PresentationMap` 为准，仅在代码中修改措辞时无需更新本文件。

## 1. 依据

- 对照：豆包输入法、微信输入法、搜狗输入法、微软拼音（2026-12-05 owner 提供截图与调研）。
  共同做法：入口名说“干什么”；候选怎么出归“输入”、长什么样归“外观”；最重要的
  选择（全拼/双拼/方案）放在“输入”页最上面；快捷键以“常用组合打勾”为主；复杂少用的
  设置收进二级页。
- Microsoft Learn《Guidelines for app settings》：相关设置放同一分组；少用的收进可展开
  区域；暂时不可用的设置灰掉并说明原因，而不是隐藏。
- 上游优先：保持 Fcitx 的“改完点保存一起应用”模式（见 2.4）。

## 2. 原则

1. 按“用户想做什么”分入口，入口名说明用途。
2. 常用的放前面；少用的放在每页底部的“高级”展开区；复杂的配置放二级页（“设置…”）。
3. 说明文字用大白话；技术细节只在“关于”页。
4. 保存模式：配置类选项继续使用窗口底部“保存 / 放弃修改”；每一行改动后显示
   “未保存”标记。状态栏显示保存结果或待保存选项数，主副位置只计一次。词库下载、启用、删除等操作立即生效。
5. 不可用的两种处理：
   - 暂时不可用（取决于另一个设置，如未打开“输出繁体中文”时的“繁体标准”）：显示但灰掉，写明原因。
     依据见 [Microsoft 的设置页指南](https://learn.microsoft.com/en-us/windows/apps/design/app-settings/guidelines-for-app-settings)。
     某项设置有几个从属选项时，可以把它们放进该行默认收起的展开区，不论开关状态，展开区始终可见（R93）；
   - 本版本不提供的功能（组件未打包、输入路径收不到）：不在各页显示，统一列在
     “关于 → 本版本暂不支持的设置”（一个默认收起的条目），写明原因。按键限制包括 Ctrl/Alt/Win 组合和单按其他修饰键，
     单按 Shift 的中英文切换受支持。已规划的短语编辑器在其主入口保留状态行，见 §4.6。
     按键送达详见[使用指南](windows-daily-use.md#lone-shift)。
6. 同一选项可以出现在多处（owner 2026-12-05 确认的四条规则）：
   1. 每个选项有且只有一个**主位置**，完整说明写在这里；
   2. 可以有至多两处**副位置**，只放在用户自然会找的地方（功能旁、快捷键总表），
      同名，说明可简短，并注明“也可在 xx 中设置”；
   3. 所有位置读写同一份草稿值：一处修改，其他位置立即同步显示，“未保存”标记同步，
      保存只写一次；
   4. 主/副位置只记录在 `PresentationMap`，页面代码不得另行放置；自动测试检查每个
      选项恰好一个主位置、副位置指向真实存在的选项。

## 3. 实现约定（落地 PR 遵守）

- `PresentationMap` 为每个选项记录：主位置（入口、分组、顺序、名称、说明）、副位置列表
  （入口、分组、顺序、可选的简短说明）、显示形式（普通、勾选式组合、二级页、仅状态）、
  依赖条件（何时灰掉及原因文字）。
- 所有页面使用共享设置行，内容列从导航栏后的标准页边距开始，并设最大宽度。高级区与二级页使用同一控件的展开或导航形式。
- 按键行按配置类型使用单键录入框或可添加、编辑及恢复默认的按键列表。同一配置的所有位置使用同类编辑器。
  无法送达的按键仍保留在配置中，在按键行提示原因。送达限制见[使用指南](windows-daily-use.md#lone-shift)。
- 勾选式快捷键（中英文切换、翻页、选第二三个候选）与“自定义按键”展开区编辑同一份列表。
  列表含有预设的全部按键时勾选。勾选时添加缺少的按键，取消勾选时仅移除预设按键，保留其余按键及顺序。
- 未登记在 `PresentationMap` 的新选项仍可见：显示在其所属入口的“高级 → 其他设置”。

## 4. 入口与选项去处

图例：**主** = 主位置；副 = 副位置；键名为 Host 使用的配置名。

### 4.1 输入（打字时怎么工作）

| 分组 | 显示名称 | 配置 | 位置 | 说明文字（大白话） |
|---|---|---|---|---|
| 输入方式 | 输入方式选择 | 输入法分组中的当前方式（拼音 / 双拼），取自现有输入方式列表的首项 | **主** | 两行单选按钮均置于左端。 |
| 输入方式 | 双拼方案 | `ShuangpinProfile` | **主** | 下拉框直接置于双拼行右端。 |
| 输入方式 | 输出繁体中文、繁体标准 | `conf/chttrans.conf`（[R84](windows-traditional-output.md)） | **主** | 对拼音和双拼同时生效。托盘菜单有同一个开关。未打开时“繁体标准”灰掉。 |
| 输入方式 | 显示双拼提示 | `ShowShuangpinMode` | **主** | 在候选中提示双拼对应的全拼。 |
| 输入方式（高级） | 输入法列表与顺序 | 现有“输入方式”页的启用列表、顺序、添加/移除 | **主** | 一般无需修改。 |
| 候选 | 联想 | `Prediction` | **主** | 上屏后根据刚输入的词推荐下一个词。 |
| 候选 | 联想候选数量 | `PredictionSize` | **主** | 放在“联想”行的展开区“联想选项”。关闭联想时灰掉：“打开‘联想’后可用”。 |
| 候选 | 联想时保留已输入内容 | `KeepCurrentContext` | **主** | 同上。 |
| 候选 | 联想时按退格 | `BackspaceBehaviorOnPrediction` | **主** | 同上；选项沿用现有中文值。 |
| 候选 | 显示符号候选 | `SymbolsEnabled` | **主** | 输入特定拼音时给出相应符号。 |
| 候选 | 显示拆字候选 | `ChaiziEnabled` | **主** | 用部件拼音找生僻字。 |
| 候选 | 输入 h 时显示笔画候选 | `StrokeCandidateEnabled` | **主** | 不会读的字可用笔画输入。 |
| 模糊拼音 | 模糊拼音 设置… | `Fuzzy` 全部开关 | **主**（二级页） | 允许把相近的拼音视为相同（如 z/zh）。 |
| 模糊拼音（二级页） | 纠错布局 | `Fuzzy/Correction` | **主** | 按键盘相邻键容忍打错。 |
| 中英文状态 | 默认状态（中文 / 英文） | `Behavior/ActiveByDefault` | **主** | 新打开的窗口先用哪种状态。带“恢复默认”，默认中文。 |
| 中英文状态 | 切换状态时影响 | `Behavior/ShareInputState` | **主** | 只影响当前窗口 / 同一应用的所有窗口 / 所有应用。 |
| 中英文状态 | 按应用设置 设置… | `conf/fusion-application-state.conf`（[D096](DECISIONS.md#d096)） | **主**（二级页） | 显示已设置的应用数，不计停用的和没用过的内置项。 |
| 中英文状态 | 中英文切换键 | `Hotkey/AltTriggerKeys` | 副（主在快捷键） | 也可在“快捷键”中设置。 |
| 按应用设置（二级页） | 按应用使用不同的默认状态 | 同上 | **主** | 默认打开。 |
| 按应用设置（二级页） | 何时套用 | 同上 | **主** | 每次切入应用都套用（默认）/ 只在首次套用。 |
| 按应用设置（二级页） | 应用列表 | 同上 | **主** | 中文 / 英文，内置项另有“不单独设置”，自己添加的可移除。 |
| 按应用设置（二级页） | 没有列出的应用，切回来时 | `Behavior/resetStateWhenFocusIn` | **主** | 保持离开时的状态 / 恢复默认状态。“切换状态时影响”选“所有应用”时灰掉并说明原因。 |
| 输入时的显示 | 在文中显示正在输入的内容 | `PreeditMode` | **主** | 不显示 / 显示拼音 / 显示将要上屏的文字。 |
| 输入时的显示 | 显示完整拼音 | `PinyinInPreedit` | **主** | 用一句话说明打开后的效果。 |
| 输入时的显示 | 光标停在开头 | `PreeditCursorPositionAtBeginning` | **主** | 用一句话说明打开后的效果。 |
| 输入时的显示 | 默认在应用中显示 | `Behavior/PreeditEnabledByDefault` | **主** | 用一句话说明打开后的效果。 |
| 输入时的显示 | 切换输入法时未上屏的内容 | `SwitchInputMethodBehavior` | **主** | 清空 / 上屏拼音串 / 上屏首选。 |
| 高级 | 词组候选数量 | `WordCandidateLimit` | **主** | |
| 高级 | 长词提示长度 | `LongWordLengthLimit` | **主** | |
| 高级 | 整句候选数量 | `Number of sentence` | **主** | |
| 高级 | 用小键盘数字选候选 | `UseKeypadAsSelection` | **主** | |
| 高级 | 其他候选列表每页数量 | `Behavior/DefaultPageSize` | **主** | 用于快捷短语等其他列表；拼音候选以“每页候选数”为准。 |
| 高级 | 允许在密码框中使用输入法 | `Behavior/AllowInputMethodForPassword` | **主** | |
| 高级 | 在密码框中显示正在输入的内容 | `Behavior/ShowPreeditForPassword` | **主** | 关闭上一项时灰掉。 |
| 高级 | 其他设置 | 未登记的新选项 | — | 见第 3 节。 |

<a id="input-state"></a>
**中英文状态与按应用设置**（[R81](windows-stage6-plan.md#r81)，结构由 owner 于 2026-12-26 批准，[fusion-windows PR #107](https://github.com/choicky/fusion-windows/pull/107)）。判断规则、内置名单和验收见[设计](windows-app-input-state.md#r81-design)。

- 没用过的内置终端不进入可修改的列表，但首次使用时同样生效。列表下方用一行可展开的说明写出全部内置终端（owner 2026-12-27），免得误以为没有。
- 添加应用时先列出最近用本输入法打过字的应用，也可以输入程序文件名或浏览程序文件。最近应用只留在 Host 内存中，不写入文件和日志。
- 设置页沿用保存 / 放弃修改。托盘菜单“最近使用的应用”提供同样的选择，立即生效。
- 保存时 Host 先核对应用设置是否已被别处修改。已修改则不覆盖，设置页保留草稿，由用户选择重新加载。

### 4.2 外观（候选长什么样）

| 分组 | 显示名称 | 配置 | 位置 | 说明文字 |
|---|---|---|---|---|
| 预览 | 候选窗口预览 | — | — | 显示边框、候选序号和首项高亮，随布局、字体、字号和每页数量实时变化。由设置客户端近似绘制。 |
| 候选窗口 | 排列方向 | `CandidateLayout` | **主** | 竖排 / 横排 / 自动卷轴（沿用现有说明，精简为一两句）。 |
| 候选窗口 | 每页候选数 | `PageSize` | **主** | |
| 文字 | 字体 | `FontFamily` | **主** | 含“恢复默认字体”。 |
| 文字 | 字号（滑块：最小—默认—最大） | `FontSize` | **主** | 以磅为单位，不同缩放屏幕上物理大小一致。 |

### 4.3 中英混输（Fusion 的特色功能）

| 分组 | 显示名称 | 配置 | 位置 | 说明文字 |
|---|---|---|---|---|
| 说明 | 功能介绍与示例 | — | — | 例如输入 woxiangmaiiphone 得到“我想买iPhone”。 |
| 中英混输 | 英文词汇 | `SpellEnabled` | **主** | 打开后，英文单词会出现在候选中，也能和拼音组成中英混合的词。 |
| 中英混输 | 中文与英文之间自动加空格 | `MixedAutoSpacing` | **主** | 只作用于中英混合的候选。默认关闭。 |
| 说明 | 全拼以 i/u/v 开头的字母候选 | — | — | 来自 `Fuzzy/LowerCaseMatchLetter`，不属于混输；不需要时可在“输入 → 模糊拼音”中关闭该项。混输规则以 addons `im/pinyin/mixed/placement.h` 的说明为准。 |

### 4.4 辅助筛选（墨奇 / 笔画）

| 分组 | 显示名称 | 配置 | 位置 | 说明文字 |
|---|---|---|---|---|
| 说明 | 功能介绍与示例 | — | — | 出现候选后按触发键，再输入辅助码收窄候选。 |
| 辅助筛选 | 筛选方式 | `AuxiliaryFilter` | **主** | 关闭 / 笔画 / 墨奇。 |
| 辅助筛选 | 辅助筛选触发键 | `FilterByStroke` | **主**（副在快捷键） | 选“关闭”时灰掉：“选择筛选方式后可用”。 |

### 4.5 词库（用哪些词、怎么学）

顺序由 owner 于 2026-12-28 确认（R93）：先是我的词，再是已安装的词库，下载放二级页，少用的放高级。

| 分组 | 显示名称 | 配置 | 位置 | 说明文字 |
|---|---|---|---|---|
| 我的词 | 学过的词（二级页）：查找、添加、改拼音、删除、导出 | 引擎接口（[R87](personal-words-management.md)） | **主** | 改动立即生效，不经过“保存”。 |
| 我的词 | 启用学习 | `Learning` | **主** | 根据你的选择调整候选顺序。 |
| 已安装的词库 | 简体中文基础词库 | — | — | 内置，必需。 |
| 已安装的词库 | 英文词汇 | `SpellEnabled` | 副（主在中英混输） | 显示条数；也可在“中英混输”中设置。 |
| 已安装的词库 | 自行导入和已下载的词库：启用、更新、删除 | Host 词库操作 | — | 停用的也列在这里。标题右侧是“导入词库…”。写明来源（自行导入 / 已下载）。 |
| 更多词库 | 下载词库（二级页） | 词库清单（index v3） | — | 列出全部通用词库和专有名词词库，含建议、许可证、下载、更新和进度。 |
| 高级 | CJK 扩展 B 词库 | `ExtBEnabled` | **主** | 用来打不常用的生僻字。默认打开，一般不用改。 |
| 高级 | 自动保存间隔（分钟） | `Behavior/AutoSavePeriod` | **主** | |

词库开关立即生效，页面写明这一点。`Learning`、`SpellEnabled` 和高级里的两项经过“保存”，改动后照常显示“未保存”。

### 4.6 短语与符号（自己定义的内容）

| 分组 | 显示名称 | 配置 | 位置 | 说明文字 |
|---|---|---|---|---|
| 快捷短语 | 快捷短语触发键 | `QuickPhraseKey` | **主**（副在快捷键） | |
| 快捷短语 | 用 v 触发 | `VAsQuickphrase` | **主** | |
| 快捷短语（高级） | 触发规则 | `QuickPhraseTriggerRegex` | **主** | 每行一条正则表达式。 |
| 快捷短语 | 编辑快捷短语 | `QuickPhrase` 外部入口 | **主**（R67 二级页） | Windows 0.4.0 已发布，见 [R67 设计](#r67-快捷短语编辑器设计已于-2026-12-06-批准目标-windows-040)。 |
| 自定义短语 | 编辑自定义短语 | `CustomPhrase` 外部入口对应的 Host 短语操作 | **主**（R66 二级页） | 编辑常用语。 |
| 标点 | 标点映射 | 现有标点映射编辑页 | **主** | 编辑中文标点的对应关系。 |

#### R66 自定义短语编辑器（设计已于 2026-12-06 批准，目标 Windows 0.3.0）

**页面。** 每行显示输入码（key）、顺序（order）、短语内容（value）和启用状态（enabled）。
支持新增、编辑、删除和切换启用状态。内容用多行编辑框。停用项留在列表内，取消勾选“启用”并显示“已停用”，仍可编辑。
顺序列显示正整数，符号由启用状态决定。更改进入窗口的保存与放弃流程。加载失败、写入冲突或遇到未完成的输入时，
在页内说明原因并保留草稿。冲突时提供“重新加载”，读取新基线前由用户确认如何处理未保存的编辑。

**上游格式与复用。** Host 使用钉点中的 `CustomPhraseDict` 公开 C++ 方法
`load(stream, true)`、`foreach`、`addPhrase` 和 `save`。库已随静态 `pinyin.lib` 链入 Host，
Windows 构建只需从同一钉点暂存该库对应的声明头 `customphrase.h`，与现有标点头的暂存方式相同。
文件记录为 `key,order=value`，输入码只用 ASCII 字母，顺序非零，负值表示停用。
上游支持引号转义和多行值。Qt 顺序控件的上限是 100，Windows 允许上游解析器可读的完整正顺序范围
（1 至有符号 32 位整数上限），编辑已有文件时可保留大于 100 的合法顺序。
Host 校验字段的基本约束和 UTF-8，用 `addPhrase` 构造字典并 `save`，
再用 `load(stream, true)` 和 `foreach` 核对序列化结果与提交的行。按上游排序比较，保留同键同顺序条目的相对顺序和重复条数。
上游读取会跳过部分无法识别的内容，保存会重写为规范格式。Host 若发现加载的用户原文与规范序列化不同，
先提示重写可能影响注释、排版或被跳过的内容，由用户选择是否保存。
[钉点头文件](https://github.com/choicky/fcitx5-chinese-addons/blob/051c59475a6d74837ac454b5d6be8410da822146/im/pinyin/customphrase.h#L48-L72) ·
[语法与读取](https://github.com/choicky/fcitx5-chinese-addons/blob/051c59475a6d74837ac454b5d6be8410da822146/im/pinyin/customphrase.cpp#L75-L132) ·
[多行与停用项](https://github.com/choicky/fcitx5-chinese-addons/blob/051c59475a6d74837ac454b5d6be8410da822146/im/pinyin/customphrase.cpp#L390-L458) ·
[Qt 顺序控件](https://github.com/fcitx/fcitx5-chinese-addons/blob/b3f3e7710f4a7f76361399833075c3a8f185590d/gui/customphraseeditor/customphraseeditor.cpp#L38-L45) ·
[Windows 已链接的 addon](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/cmake/FcitxBackend.cmake#L32-L38) ·
[已有头文件暂存](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/tools/fcitx/build-native.ps1#L154-L165)。

**读取与保存。**

1. Host 按 `StandardPaths::PkgData` 优先级读取首个 `pinyin/customphrase`，Windows 包未提供默认文件。
   读取缺失时返回空列表，读失败时报告错误。保存目标由 Host 固定为
   `userDirectory(PkgData)/pinyin/customphrase`。系统或安装路径只读，有系统回退时首次保存创建用户覆盖文件。
   不能确认用户目标时拒绝写入。加载响应携带用户文件原始字节的 SHA-256（使用 Windows 自带的 CNG），区分缺失与空文件。
   Core 原样保留修订标记，保存时回传。用户文件缺失而有系统回退时，修订标记也含有效来源的标识和散列。
   [Windows 路径优先级](https://github.com/fcitx/fcitx5/blob/a7f2528773ebfec98a20c49b6eea2333110b1c88/src/lib/fcitx-utils/standardpaths_p_win.cpp#L267-L287) ·
   [Pinyin 读取](https://github.com/choicky/fcitx5-chinese-addons/blob/051c59475a6d74837ac454b5d6be8410da822146/im/pinyin/pinyin.cpp#L1223-L1238) ·
   [打包的数据来源](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/tools/fcitx/build-native.ps1#L154-L190)。
2. Pinyin 能在输入中置顶或移除短语并保存。每次编辑器加载由一个 Host 事件循环回调读文件、算散列并解析同一份字节。
   保存时，沿用词库操作的 `invoke_settings` 调度，在**同一个**事件循环回调内检查组合态、读取当前文件并比对修订标记、
   校验提交、执行原子替换并重载。该回调与同一 Host 的 Pinyin 写入及其他 Settings 写入串行。
   有 preedit 或未处理的严格顺序事件时先返回 `Busy`，用户文件保持原样。文件自加载后被创建、修改或删除时返回
   `Conflict` 并请用户重读，旧草稿不得覆盖新文件。每次尝试替换前重新比对该修订标记，覆盖有界等待期间
   已发生的外部改动。外部进程在最后一次比对与替换之间写入时，Host 事件循环无法为它串行化。
   [Pinyin 写入调用](https://github.com/choicky/fcitx5-chinese-addons/blob/051c59475a6d74837ac454b5d6be8410da822146/im/pinyin/pinyin.cpp#L2095-L2127) ·
   [词库回调](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/src/fcitx/backend.cpp#L1704-L1726) ·
   [组合态门](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/src/fcitx/backend.cpp#L1831-L1851)。
3. 往返校验通过后才准备同目录临时文件，检查写入和关闭结果，先确认 Pinyin addon 可用，再复用词库的
   `MoveFileExW` 有界等待路径做原子替换。必要时在 `src/fcitx` 提取通用替换逻辑，保留词库调用方的行为。
   保存前同时检查规范化响应能否在载荷上界内编码。校验、写入、锁超时或替换失败均保留原用户文件。
   替换成功后在该回调中调用
   `setSubConfig("customphrase", RawConfig{})`，对应 `fcitx://config/addon/pinyin/customphrase`。
   上游调用返回 `void`，成功提交表示文件已替换且已调用重载，响应返回落盘的行和新修订标记。
   提交后若结果无法确认，沿用 `Indeterminate` 语义，客户端重读对账，避免自动重复写入。
   [有界替换](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/src/fcitx/dictionary_file_ops.cpp#L11-L55) ·
   [上游重载](https://github.com/choicky/fcitx5-chinese-addons/blob/051c59475a6d74837ac454b5d6be8410da822146/im/pinyin/pinyin.cpp#L2736-L2748) ·
   [现有客户端写入结果契约](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/src/settings-winui3/FusionSettings.Core/Client/SettingsClient.cs#L23-L37)。

**[D072](windows-architecture.md) 分层。**

- **后端与 Host**（`src/fcitx`、`src/host`）分别负责文件操作、格式校验和引擎重载，以及设置请求的路由。
- **设置协议**（`include/fusion` 与 Core 的 IPC 编解码）新增读取和保存自定义短语的请求/响应，
  只传有界的结构化行、修订标记及状态。`Conflict` 只用于新版短语请求。
  `settings_api_version` 与 C# 的 `WireLimits.SettingsApiVersion` 从 3 同步升到 4。
  沿用现有握手，v4 Settings 遇到 v3 Host 返回 `VersionMismatch` 并提示需要匹配的 Host，握手后无设置请求。
  v4 Host 继续服务 v1–v3 Settings 的已有消息，新短语消息只在 v4 握手后可用。底层 `protocol_version` 保持原值。
  [C++ 版本常量](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/include/fusion/settings_protocol.hpp#L15-L30) ·
  [C# 版本常量](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/src/settings-winui3/FusionSettings.Core/Ipc/Wire.cs#L48-L65) ·
  [Host 握手](https://github.com/choicky/fusion-windows/blob/130b2e9680c075b1dc23c9429b9d0f5bddc698e8/src/host/host_server.cpp#L578-L609)。
- **Core**（`FusionSettings.Core`）管理结构化草稿、修订标记和保存结果。**App**（`FusionSettings.App`）
  展示二级页及错误。C# 客户端只编解码协议数据，文件语法的解析和校验由 Host 使用引擎代码完成。
  实现依赖自 App 向 Core、随协议到 Host，Host 依赖后端，后端依赖引擎。均使用现有顶层目录。

**验证证据。** 在隔离 profile 上记录 Windows 实现 head、钉点、包标识和 SHA-256、每组实际检查数及结果。

- 原生协议与 Core 互操作，覆盖边界及拒绝路径，检查两端版本常量一致。记录 v4/v4 读写、v4 Settings 对 v3 Host
  的握手拒绝，以及 v1–v3 Settings 对 v4 Host 的既有配置、列表与词库请求（按对应版本的功能集）。
- 用上下游可读的夹具覆盖启用与停用互切、停用值回读、引号与转义、多行值及顺序大于 100 的条目。
  无效输入和超出载荷上界时保存被拒。记录各用例的回读值与文件存在状态。
- 加载后由真实 Pinyin 置顶或移除短语，让 Settings 旧草稿保存得到 `Conflict`。记录拒绝前后新版本文件 SHA-256 相同。
  用两个编辑会话验证过期修订被拒，并覆盖缺失用户文件在另一会话创建的情形。用含系统回退文件的夹具记录
  创建用户覆盖文件前后系统文件的 SHA-256。
- 在有组合态时保存，验证 `Busy`、无写入且草稿可重试。用允许读取、拒绝替换的句柄占用用户文件，
  分别验证限时释放后成功、超出等待预算时原文件 SHA-256 不变，以及等待期间已被修改时返回 `Conflict`。
  包内 Host 在同一进程中保存后，用真实应用输入验证新增或修改的短语上屏、
  停用短语不再出现。记录前后 Host 进程身份及候选、提交结果。

<a id="r67-快捷短语编辑器设计已于-2026-12-06-批准目标-windows-040"></a>
#### R67 快捷短语编辑器（Windows 0.4.0 已发布）

**范围与文件集。** 2026-12-06 owner 决定采用方案 A（Windows 端按上游规则实现独立读取器，不改任何 fork、上游或共享引擎钉点，不引入新依赖，Android 线本次不动）。管理上游 `quickphrase` 模块的内置与用户短语集：
- `data/QuickPhrase.mb`（按 `StandardPaths::PkgData` 优先级取首个匹配文件；Windows 安装包未默认附带，用户保存后生成用户副本）与 `data/quickphrase.d/*.mb`（`fcitx5` 随包安装在 `data/fcitx5/data/quickphrase.d/*.mb`）。
- 同名用户文件（`userDirectory(PkgData)/data/QuickPhrase.mb` 或 `userDirectory(PkgData)/data/quickphrase.d/<name>.mb`）覆盖安装目录的只读系统文件；`userDirectory(PkgData)/data/quickphrase.d/<name>.mb.disable` 停用对应短语集。
- 编辑操作只写用户副本，绝不修改安装目录文件；“恢复默认”先将用户副本备份至 Settings 自有的固定目录 `%LOCALAPPDATA%\fusion-settings\backups\quickphrase\`（文件名含短语集名称与时间戳，如 `<set-name>.<timestamp>.bak`；按短语集保留最新 5 份，写入新备份时清理更早副本；备份只写在该目录内），再删除用户副本，回退到安装集；“停用/启用”沿用上游 `.mb.disable` 标记文件机制。

**读取器与写入器（方案 A，基于规则实现）。**
- **读取器**：在 `src/fcitx/` 新增独立源文件（如 `quickphrase_settings.hpp` / `.cpp`），仅调用公开 `fcitx-utils` 函数按钉点 [`a7f2528`](https://github.com/fcitx/fcitx5/blob/a7f2528773ebfec98a20c49b6eea2333110b1c88/src/modules/quickphrase/quickphraseprovider.cpp#L73-L103) 中 `BuiltInQuickPhraseProvider::load` 的规则实现，**不复制上游源码文本**：
  1. 按行读取后仅用 `FCITX_WHITESPACE` 修剪首尾（`stringutils::trimView`，保留如 `U+3000` 等非 `FCITX_WHITESPACE` 的 Unicode 空白）；空行跳过。
  2. `utf8::validate` 校验整行 UTF-8，非法行跳过。
  3. 在首个 `FCITX_WHITESPACE` 处切分输入码（`find_first_of(FCITX_WHITESPACE)`），无分隔空白行跳过；再跳过分隔空白（`find_first_not_of(FCITX_WHITESPACE, pos)`），无短语正文行跳过。
  4. 对短语正文调用 `stringutils::unescapeForValue` 解码，解码失败跳过。
  5. 重复输入码按文件原始出现顺序保留，不合并或重排；解码结果为空字符串的条目（如 `key ""`）上游加载器会保留（不同于 Qt 编辑器将其丢弃），Windows 读取器遵循加载器并在保存时原样保留此类已有条目，但 UI 不允许新建空短语条目。
- **写入器**：按构造产生合法记录——校验输入码非空、合法 UTF-8 且不含任何 `FCITX_WHITESPACE`；短语正文校验合法 UTF-8（允许已有空短语条目按 `""` 写回，UI 新建项须非空）并用 `stringutils::escapeForValue` 转义后以制表符分隔输出，保证每条写出内容都能被读取器原样读回。
- **用户数据与非规范行提示**：统计并向前端展示被读取器跳过的行数（空行/非法 UTF-8/缺分隔空白/缺正文/转义失败）。仅当会丢失内容时（即加载的文件存在被读取器跳过的行）才在保存前弹窗提示用户选择；若仅是格式差异（分隔空白与转义方式规范化为上游 Qt 编辑器写出的制表符分隔规范形式），保存前不弹窗，仅在页面内以一行说明提示“保存将规范化文件格式”（与 R66 不同之处在于：快捷短语文件没有注释语法，仅做格式规范化不会丢失任何内容）。

**复用 R66 机制与上游重载。**
- 沿用 Host 端基于 Windows CNG 的 SHA-256 修订标记（区分缺失与空文件；用户文件缺失而有系统回退时含有效来源标识与散列）。
- 沿用 `invoke_settings` 串行回调与组合态门（有 preedit 或未处理严格顺序事件时返回 `Busy`、不写盘）；保存前及 `src/fcitx/file_ops.hpp` 有界等待替换的每次尝试前重新核对修订标记，发生外部改动则返回 `Conflict` 拒绝覆盖。
- 写入或恢复/停用操作结果无法确认时沿用 `Indeterminate` 语义，客户端重读对账，不自动重试写入。
- 落盘后在同一回调内通过上游子配置路径 `setSubConfig("editor", RawConfig{})`（对应 `fcitx://config/addon/quickphrase/editor`，在钉点 [`quickphrase.h`](https://github.com/fcitx/fcitx5/blob/a7f2528773ebfec98a20c49b6eea2333110b1c88/src/modules/quickphrase/quickphrase.h#L70-L75) 中调用 `QuickPhrase::reloadConfig()`）触发引擎重载。

**协议与 D072 分层。**
- **协议**：在 `include/fusion/settings_protocol.hpp` 与 `FusionSettings.Core/Ipc/Wire.cs` 新增快捷短语集列表、读取、保存、恢复默认与停用切换消息，同步提升 `max_message_type`，并将 `settings_api_version` 与 `WireLimits.SettingsApiVersion` 从 4 同步升至 5。v5 Settings 遇到 v4 Host 在握手阶段返回 `VersionMismatch` 并提示需匹配的 Host；v5 Host 继续兼容服务 v1–v4 Settings 的既有消息，新快捷短语消息仅在 v5 握手后可用。同步扩展跨语言常量一致测试，并在同一变更中更新 `tests/stage_a_settings.cpp` 末尾消息的 `static_assert`（汲取 PR #81 教训）。
- **帧大小（已随 Windows 0.4.0 发布）**：仅整组消息 `0x2A`、`0x2B`、`0x2C` 和 `0x2E` 使用 `max_quick_phrase_frame_payload`（524296 字节）。其他消息仍为 65536 字节。
- **D072 分层**：`src/fcitx/quickphrase_settings.*`（文件读写、SHA-256 修订、规则解析与重载）→ `src/host`（请求路由）→ `include/fusion/settings_protocol.hpp` 与 `FusionSettings.Core/Ipc`（有界编解码）→ `FusionSettings.Core`（草稿、修订与结果状态）→ `FusionSettings.App`（由 `短语与符号` 进入的二级页）。依赖严格单向向下，不新增顶层目录，不新增库。

**一致性硬性验证与测试计划。**
- **一致性硬性测试**：同一份字节夹具同时交给 Host 读取器与运行在隔离 `PkgData` 中的钉点 `quickphrase` addon，通过测试上下文调用公开 [`trigger` 与 `setBuffer`](https://github.com/fcitx/fcitx5/blob/a7f2528773ebfec98a20c49b6eea2333110b1c88/src/modules/quickphrase/quickphrase_public.h#L48-L64) 观察候选列表与提交文本，任何差异即判失败。夹具必须覆盖：无空白行、非法 UTF-8、空短语条目（如 `key ""`）、引号与转义值、重复输入码、行尾含 `U+3000` 等 Unicode 空白、以及重读写入器自身输出。
- **验收证据要求**：记录 v5/v4 混合版本拒绝与 v1–v4 向后兼容检查、跨语言常量测试、一致性测试条目与计数、`Conflict`/`Busy`/文件锁定超时用例、安装目录 `.mb` 文件 SHA-256 前后不变、隔离验证环境中通过真实输入法路径的输入检查、完整 Core 测试集，以及 Release CTest 的 `Failed`、`Skipped` 与 `Not Run` 计数（`Not Run` 必须为 0）。

### 4.7 快捷键（所有按键一处可查）

| 分组 | 显示名称 | 配置 | 位置 | 说明文字 |
|---|---|---|---|---|
| 中英文切换（勾选） | 默认左 Shift 预设 | `Hotkey/AltTriggerKeys`（`Shift_L`） | **主** | 单按左 Shift 在中文和英文输入之间切换。详见[使用指南](windows-daily-use.md#lone-shift)。 |
| 说明 | 当前限制 | — | — | Ctrl/Alt/Win 组合与单按其他修饰键暂不支持，单按 Shift 的中英文切换受支持。 |
| 翻页（勾选） | 减号等号 / 左右中括号 / 逗号句号 / Tab 与 Shift+Tab | `PrevPage` + `NextPage` | **主** | 勾选即把这一对加入翻页键（写在组标题下，只出现一次）。 |
| 选第二、三个候选（勾选） | 分号、引号 | `SecondCandidate` + `ThirdCandidate` | **主** | |
| 功能键 | 辅助筛选触发键 | `FilterByStroke` | 副 | 也可在“辅助筛选”中设置。 |
| 功能键 | 快捷短语触发键 | `QuickPhraseKey` | 副 | 也可在“短语与符号”中设置。 |
| 功能键 | 忘记词语 | `ForgetWord` | **主** | 把光标放在词语上按此键，从学习记录中移除。也可在“词库 → 学过的词”中删除。 |
| 自定义按键（展开） | 翻页、选候选、候选导航、原样上屏、以词定字 | `PrevPage` `NextPage` `PrevCandidate` `NextCandidate` `CurrentCandidate` `SecondCandidate` `ThirdCandidate` `CommitRawInput` `ChooseCharFromPhrase` `ChooseLastCharFromPhrase` `BackSpaceToUnselect` | 翻页/选候选为副，其余**主** | 自由录入完整按键列表；与上方勾选同步。 |
| 自定义按键（展开） | 中英文切换按键列表 | `Hotkey/AltTriggerKeys` | 副 | 编辑完整列表，与主位置的预设同步。 |
| 自定义按键（展开） | 切换输入法及其他系统快捷键 | `Hotkey/TriggerKeys` `Hotkey/ActivateKeys` `Hotkey/DeactivateKeys` `Hotkey/ConsumeRedundantActivateKeys` `Hotkey/Enumerate*` `Hotkey/TogglePreedit` `Hotkey/ModifierOnlyKeyTimeout` | **主** | 大白话名称；“回退翻页”四项（`Hotkey/PrevPage` 等）说明为“其他候选列表的翻页键”。 |

### 4.8 备份与恢复

左侧单独一项，放在“关于”上面（owner 2026-12-27 试用后决定）。备份个人数据、从备份恢复。设置、学过的词和短语存成一个文件，恢复时按组整体替换（[设计](windows-personal-data-backup.md)）。

### 4.9 关于

| 分组 | 内容 |
|---|---|
| 版本 | 版本号（含构建标识）、“检查更新”按钮（[R83](windows-stage6-plan.md#r83)：点一次查一次，只给出发布页链接）、输入法后台连接状态（“已连接 / 未连接”） |
| 诊断 | 本次运行的诊断记录；技术信息（端点、incarnation 等） |
| 本版本暂不支持的设置 | 切换时的输入法提示 4 项（`Behavior/ShowInputMethodInformation`、`showInputMethodInformationWhenFocusIn`、`CompactInputMethodInformation`、`ShowFirstInputMethodInformation`：未打包 notifications 组件）；云拼音；Ctrl/Alt/Win 组合与单按其他修饰键（Windows 输入路径限制，单按 Shift 的中英文切换受支持，见[使用指南](windows-daily-use.md#lone-shift)）。 |

显示要求（R93）：开关旁不写“开 / 关”，同一页的开关右端对齐。页面只有一组设置且与页面同名时，不重复组标题。

## 5. 不在本次范围

- 改为“立即生效”模式（需先测量 Host 重载开销，另行决定）。
- 与安卓版设置结构的完全对齐：本次只统一共用概念的名称（双拼方案、模糊拼音、词库、
  中英混输、快捷短语、辅助筛选）。
