# Fcitx5 Fusion for Windows — Current Architecture

> **状态：CURRENT NORMATIVE WINDOWS ARCHITECTURE AUTHORITY（D072，2026-10-07 起）**
>
> 本文回答“Windows 架构现在是什么、哪些已接受、哪些仍 OPEN/UNFROZEN、下一阶段做什么”。
> 接受该方向的决定见 `docs/DECISIONS.md` D072；阶段与进度见 `docs/ROADMAP.md` Phase 8。
> 本文只约束 Windows 线，不改变 Android 首发基线（D060 `docs/first-release-baseline.md`）。
>
> **Authority 迁移（D072）：** 本文取代 `researching-notes` 的
> [`ime/windows/fcitx5/fcitx5-windows-current-architecture.md`](https://github.com/choicky/researching-notes/blob/main/ime/windows/fcitx5/fcitx5-windows-current-architecture.md)（snapshot 2026-10-07，提交 `855ec99`），后者现为
> **SUPERSEDED / HISTORICAL**，保留原文不删除。本文 §1–§26 的编号沿用该 snapshot，便于逐节对照；
> 未在本文修订的条款按原意迁入并在此继续有效。

> **架构方向（D082；接受的决定见 `docs/DECISIONS.md` D082）：** Windows 线同时追求**先进、可靠的
> Windows-native 输入法架构**与**对 Fcitx5 的 faithful Windows port**，二者互补而非竞争。
>
> - **Fcitx WHAT（默认语义权威）：** Fcitx5 framework/engines（含 chinese-addons、LibIME）决定成熟的普通
>   输入法行为——Pinyin/Shuangpin、引擎 key-event 处理、consume/forward 语义、标点、QuickPhrase、
>   composition、候选生成/选择/部分选择、commit/preedit 行为及其顺序、前端回调/InputContext 契约、用户学习。
>   成熟的 Fcitx 功能、语义、前端契约、事件行为与实现机制默认保留并复用，不得仅为适配 Windows 抽象而改变。
>   Faithful port 不要求复制 Linux/Android/macOS 前端源码结构，而要求忠实实现 Fcitx 前端/InputContext 契约。
> - **Windows HOW（平台适配与可靠性）：** TSF hard policy 与 ownership 处置、context/document identity、
>   DLL/Host 隔离与 transport、causal ordering/barriers、generation fencing、合法 EditSession
>   materialization、recovery、bounded ledger/reliability、Host/link health、observability、
>   candidate/preedit/UI projection。本文 §1–§25 的 EVENT/STATE/EFFECT、A′、drain-before-PASS、watermark、
>   ledger、settlement 等机制属于 Windows HOW，可以且应当做得先进、稳健；它们承载 Fcitx 语义，约束其在 TSF 上
>   **如何**安全表示，不独立定义输入法**是什么**。“Windows 前端必须始终最薄”不是本文的原则；边界是 Windows
>   的复杂性不得在无证据时替代成熟 Fcitx 语义。
> - **偏离 Fcitx 的证据门槛：** 仅当具体证据证明至少一项——correctness defect、严重 portability defect、与
>   产品相关的重大缺陷、无法在 Windows 适配层内忠实解决的真实 Windows/TSF 不兼容、或既有 Fcitx API/前端边界
>   对所需 TSF 能力被证明不足——才改变 Fcitx 行为或实现机制，且改动限于该缺陷。“Fcitx 换种行为 Windows 实现
>   更容易”不构成证据。
>
> **Scoped supersession（仅此范围）：** “先扩展独立的 Windows key-admission / ownership 语义模型，再经该模型
> 适配或选择性暴露 Fcitx 行为”的实现方向，在其使 Windows 代码预测或替代 Fcitx 引擎语义的范围内 SUPERSEDED：
> Windows 侧分类器不得仅凭对引擎行为的预测阻止 Fcitx 看到一个输入，除非真实 TSF 约束要求 pre-admission 且其
> correctness boundary 已有证据。D072 原文中把 Fcitx5 / chinese-addons / LibIME 表述为临时 v0.x reference
> backend、把 Host 表述为独立语义权威的措辞已按 D082 在 §1、§2、§15、§25 原位收窄（§23 同步）。D072 的其余内容——thin TSF
> DLL / out-of-process Host 分离、上列 Windows HOW 机制、通用 SendInput replay 禁令——仍 ACCEPTED，不因其
> Windows 特有而失效。Stage 3C 前的证据保留为历史证据；Stage 3C 结果、Stage 4 与 Stage 5 收口及下一阶段
> （Stage 6）见 §22/§25。

## 0. 证据基础与证据等级

P0-C 收口的事实基础是 `fcitx5-windows-tsf-census`（本地 evidence 仓库，branch `master`）在
`328f5e6bbec33e05dd10f7066b470b529316a5fa` 时点的源码、原始 trace、文档截图与分析器输出。2026-10-07 已对其做
独立核查：在 Linux 上对存储的原始 trace 重跑全部 analyzer，摘要逐字节一致再生成；29 项测试 OK
（2 项需要 Windows 构建产物的 PE 检查 skipped）；报告提交未改动原始证据。核查未在 Windows 上重建或重跑实验，
DLL `.text` 一致性记录（`results/stage05d/observed-code-identity.json`）未独立复核。

| 阶段 | 提交 | 证据范围 | 主要结论（严格限定范围） |
|---|---|---|---|
| 0.5B | `419b73e`、`00c2150` | REAL TSF，自建 Win32 宿主中的 Microsoft RichEdit（`msftedit.dll`）+ 真实 `ITfContext` + COM 加载 TIP；按键为投递到自身消息队列并经 `ITfKeystrokeMgr` 路由的消息，非硬件/SendInput | 10/10：Space 回调内 `TF_ES_SYNC\|TF_ES_READWRITE` 写入并读回（outer/inner `S_OK`），回调返回后 Enter `OnKeyDown` FALSE（PASS），文档恰为 `P0C_EFFECT\r\n` |
| 0.5C | `30bbbf6`、`140b404` | 同上受控 RichEdit；C–H 为 harness 注入失败；另有 30 条 native 模型路径 | 27/27 新进程；真实 `TF_E_LOCKED`（`0x80040500`）×3 后 `TF_S_ASYNC`（`0x00040300`）async fallback 恰写一次；真实 `TF_E_DISCONNECTED`（`0x80040504`）×24；不确定写入 fenced、无 retry；未观察到 `TF_E_SYNCHRONOUS` |
| 0.5D | `8cbe13f`、`328f5e6` | REAL THIRD-PARTY：Notepad 11.2607.14.0、Word 16.0.17932.21000 的真实文档；测试驱动 `SendInput` 仅为测试输入 | 合格运行 4 次（每 target×策略 1 次）；初始 EFFECT 均为**刻意诱导**的 `TF_E_LOCKED`；drain 请求 3/3 outer/inner `S_OK`；EFFECT 3、真实 PASS 3、eaten 1、retained 0、replayed 0 |

证据等级区分（下文沿用）：

- **CONFIRMED EVIDENCE**：上表原始 trace/文档/截图直接支持的、限定于所列 target 与条件的观察；
- **ACCEPTED DECISION**：项目在证据之上作出的架构选择（D072），不是证据本身；
- **DEFERRED / UNKNOWN**：未观察；零计数表示“无观察”，不是“零风险”或“失败”。

**Stage 0.5D 自身的历史分类是 NOT-CLOSED**（`results/stage05d/target-census.json`），原因是该实验要求的收口范围包含
Chromium，而 Chromium 未取得合格运行，且缺少回调不可用/drain 未决时的已接受 recovery contract。该分类在其实验范围内
**仍然有效，不得改写为 CLOSURE-A**。P0-C 的关闭是 D072 的**项目决定**（见 §7），不是 0.5D 证据自身达成的收口。

## 1. 当前总体架构

```text
                    Windows Application
                            │
                            ▼
                ┌───────────────────────┐
                │ Thin Native TSF DLL   │
                │ Windows hard policy   │
                │ key ownership         │
                │ context identity      │
                │ ordering/barriers     │
                │ EditSession control   │
                │ projection            │
                │ bounded causal ledger │
                │ Host/link health      │
                └───────────┬───────────┘
                            │
                     bounded causal IPC
                            │
                            ▼
                ┌───────────────────────┐
                │ Fusion Input Host     │
                │ Fcitx5 hosting        │
                │ context routing       │
                │ backend integration   │
                │ recovery              │
                │ observability         │
                │ candidate data relay  │
                └───────────┬───────────┘
                            │
                     backend boundary
                            │
                ┌───────────▼───────────┐
                │ Fcitx5                │
                │ chinese-addons        │
                │ LibIME                │
                └───────────────────────┘
```

Fcitx5 + chinese-addons + LibIME 是 Windows 输入语义的**默认权威基础**（D082 faithful port）；替换或偏离只能满足
D082 证据门槛（§15 Exit Gate 信号属于此类证据候选），不是预设。

**测试与工具层。** Windows 的测试和工具位于依赖层级顶端，可调用下层公开入口，产品层不依赖测试或工具。R68 `tools/test/` 归此层，见 [Stage 6 验证设计](windows-stage6-plan.md#r68-runner-design)。

## 2. Authority model

```text
TSF DLL
    = Windows authority
    + ownership authority
    + projection controller
    + Windows-boundary causal ordering enforcement
    + 唯一的 document materializer（Host 只产生 proposal）

Fusion Host
    = session/context-routing authority
    + Fcitx5 宿主（承载而非重定义 Fcitx 语义）

Fcitx5
    = 成熟普通输入法行为的默认语义权威（D082 Fcitx WHAT）

LibIME
    = Chinese decoding / language-model authority

Application Document
    = materialized text authority
```

```text
Application Document = 已实际 materialize 的文本权威
Application Document ≠ 完整 semantic recovery log
```

## 3. Thin DLL 的边界

“Thin”不等于 stateless。DLL 可以且必须持有 Windows correctness 所需的最小状态：context identity；ownership
state；ordering/effect barrier；input watermark；bounded per-composition causal ledger/journal；pending
EditOperations；projection state；Host/link health；minimal recovery/accounting state。

DLL **不得**承载 dictionary/LM/candidate ranking/LibIME decoder/Fcitx addon business logic/ASR/networking/model
management，也不得演化成第二个输入引擎。

## 4. Correctness invariants

必须保持：

- zero silent loss of owned keys；
- zero silent duplicate materialization；
- zero duplicate irreversible EFFECT；
- zero cross-context EFFECT；
- zero stale-state resurrection；
- bounded queues / bounded waits（仅限 client 可控部分，见 §8）；
- deterministic failure behavior；
- no progressive degradation during long-running use；
- Host crash 不得导致目标应用崩溃；
- ownership 前允许 fail-open；ownership 后必须明确结算责任；
- Host restart 是 transport replay barrier；
- **A PASS key must never overtake an unresolved prior Fusion-owned document EFFECT in the same live causal
  context.**
- **Every owned key must reach an explicit terminal disposition.**

## 5. Ownership contract

> **TSF ownership != Fcitx event.accepted().**

```text
EAT(key)
⇒ Fusion owns responsibility for resolving that physical key.
```

Host/backend 对已经 owned 的 key 意外 reject 属于 **contract violation**，不等同于普通 TSF PASS，也不得被当作 PASS
处理。

通用 `EAT → backend reject → SendInput replay` 继续禁止作为恢复机制（产品 replay 政策见 §7.4）。

“任何情况下都 zero synchronous Host decision”已 **REJECTED as invariant**。D072 已接受：effect-capable
key 的 EFFECT 以 bounded synchronous materialization 为优先主路径（§7.1）；normal state-only typing 尽量异步。
**哪些 key 属于 effect-capable/boundary class 的精确分类仍 UNFROZEN**，在 Stage 1 core/simulator 中定义并由测试约束。

## 6. EVENT / STATE / EFFECT

### EVENT
Key/focus/context/reset 等因果事件。owned KeyEvent 不得 silent drop/coalesce。

### STATE
composition/preedit/candidate/mode/UI 等可替代状态。

- **async where possible**（D072 ACCEPTED）；在 causally safe 条件下可 stale-drop/coalesce/latest-wins；
- Core 只在 EFFECT 所依赖的 STATE 结果已确定时签发执行 ticket。已确定的结果包括 `Consumed`、写调用失败，
  以及通过 `reconcile_state(NoEffect)` 完成的对账（§7.3）。后两种情况保留现有 composition 或 selection，
  commit 可使用对应的写入位置。pending 和仍 uncertain 的 STATE 继续阻止 admission。
  未获执行机会的 STATE 被拒时，已排队的直接依赖改用最近已确定的 STATE。
  同步请求可能先于 pending 异步请求执行，因果由 Core gate 保证（Word 证据见 §7.6）。
- Core 的 resolved-state watermark 在 STATE 达到上述结果时推进，供 record 退役后继续判断依赖，
  新 binding 从 0 开始。consumed-state watermark 只随 `Consumed` 推进。EFFECT 之后旧 STATE 不得复活 composition。
- 注意：0.5B–0.5D 的所有 STATE 都是**同步写入的实验校准**，“STATE async where possible”是 ACCEPTED DECISION，
  未在第三方应用中被实测证明。

### EFFECT
commit/不可逆 document mutation/destructive semantic action。

- ordered、uniquely identified、non-coalescible、never latest-wins；
- 必须到达 explicit terminal disposition；
- APPLIED 依据 §7.3 的写入结果记录；
- 新 generation 到来不得使 EFFECT 静默消失。

EVENT/STATE/EFFECT 是**语义类别**，不要求物理上三条 IPC channel。

## 7. P0-C — Key / Effect Ordering：A′ ACCEPTED，CLOSED by project decision（D072）

典型反例仍是 correctness contract 的定义来源：

```text
nihao → Space → Enter
Space 已导致 "你好" commit EFFECT，但 EFFECT 尚未 materialize；
若 Enter 直接 PASS，应用可能先收到 Enter，再收到 "你好"。
```

### 7.1 A′（ACCEPTED DECISION）

- **STATE**：async where possible；可在语义合法时 stale-drop/coalesce；保留 §6 的 watermark 与时序约束。
- **EFFECT**：ordered / unique / non-coalescible；**优先主路径为 bounded synchronous TSF materialization（环境允许时）**：
  eligibility/admission → 校验 context/epoch/sequence 与 §6 的依赖 → 一次 `TF_ES_SYNC | TF_ES_READWRITE`
  → 实际 mutation + readback → explicit APPLIED → 回调返回 owned。成功的同步主路径在一个 key 回调内闭合因果链，
  正常路径无需 deferred later-PASS 存储。
- **Fallback / recovery：MANDATORY。** 同步请求被拒、上下文失效、不确定结果等必须进入显式 async/failure fallback
  与 recovery 语义（§7.3–§7.5）。A′ 简化正常路径，不删除任何 correctness 机制（§7.5）。

“bounded synchronous” **不表示** client 能在 N 毫秒后抢占一个正在执行的同步 TSF 调用。只对 client 可控部分设界：
admission、Host wait、queue size、fallback wait、operation count/payload、环境 eligibility / disable policy。
已开始的同步调用若超时或 pump 出重入工作，仍须由 partial-mutation / indeterminate 处理兜底。实验中的
30 ms / 150 ms / 500 ms / 15 s / 30 s 等数值均为 fixture 调度/收集参数，**不是**生产预算。

### 7.2 Later PASS while prior EFFECT is unresolved：drain-before-PASS（ACCEPTED，where lawful）

```text
prior EFFECT unresolved
    → later physical PASS key reaches TIP
    → callback detects prior unresolved EFFECT
    → drain prior EFFECT（同步 write session）
    → if APPLIED: return current original key as genuine PASS（not eaten）
    → application receives its original key naturally
```

- **K / `OnKeyDown`** = 在已测 Notepad + Word 总体上**最小已证实策略**（Notepad K 1/1、Word K 1/1 drain 成功）。
- **T / `OnTestKeyDown`** = **opportunistic**，仅在实际被投递时使用。Notepad 在观察到的路由中**完全不投递**
  `OnTestKeyDown`（trace 中无任何 Test 回调入口事件）；Word 投递，且 Word T drain 1/1 成功——Word 中
  `OnTestKeyDown` 返回 FALSE 后不再投递该 Enter 的 `OnKeyDown`。**correctness 不得依赖 T。**
- **T 的声明不得超出引擎的实际工作（当前事实，2026-10-22）：** T 返回 TRUE 是在**请求应用把该键交给 TIP**，而应用
  一旦照办，K 里回答 “not eaten” **无法追回**该键，所以对“引擎只会把它交回应用”的键，T 不得声明。这条规则只覆盖
  实测确认的那一小类键：**Backspace、Delete、四个方向键、Home、End，以及 Return**；并且只在不存在 composition、
  候选页时这样处理。存在这些状态时它们照旧由引擎拥有，T 的恢复声明见 §7.3。引擎正是在非空输入的
  同一分支里删除、移动和导航这些键。**其余键保留 R37 之前的准入行为**：Fcitx 的全局快捷键处理（`Hotkey/*`）在
  **没有任何 composition 时同样会消费按键**，把这些键一律按组合状态过滤会吞掉用户自己配置的全局热键（stage3c 以
  F6 = `Hotkey/TriggerKeys` 实测：空闲时引擎消费该键且无文档回调）——这一推理对其余键依然成立。**2026-12-14
  （[R71](windows-stage6-plan.md#r71)，fusion-windows PR #87）起，Tab（含 Shift+Tab）、Esc、PageUp、PageDown 与
  Insert 不再属于这条保留**：只有输入缓冲或面板非空（含只有辅助文字的面板）时它们才是引擎工作，T 才声明。拥有者
  2026-12-14 接受其代价：用户把 Fcitx 全局热键绑到这五个键上时，在“以 T 为准”的应用里、无组合时该热键不触发。
  **2026-10-30（R53，stopgap，fusion-windows PR #59；拥有者当日授权，拥有者 2026-12-24 决定保留现行规则；依据与重新考虑的条件见 [R53 测量结果](windows-r53-pairing-and-soak.md#r53-results)）把无修饰
  功能键从这条豁免里移出去了**：拥有者实测 Explorer 的 F2
  改名与 F5 刷新在“只看 T”的应用里完全失效，而判据与上面那条相同——空闲时引擎对这些键只回答 `ForwardKey`。现在 T
  在无组合时不声明 F1–F24、Apps、PrintScreen、Pause、ScrollLock 与 `0xA6–0xB7`（浏览器/音量/媒体/启动块）（规则 2）；并且当最近一批
  对**这个上下文**报告 `context_was_active=false` 时，除单独 Shift 外一律不声明（规则 1；单独 Shift 保留，因为它是把状态带回 On
  的唯一键）。**规则 1 的适用面按代码更正（2026-12-14，[R71](windows-stage6-plan.md#r71)，拥有者选项 (a)）**：Host 用
  `ever_active_` 填这个字段，含义是“这个上下文曾经激活过”，不是“引擎此刻是开着的”；只有引擎在关闭状态下直通一个
  带字符的键时，批次才报告 `false`。所以规则 1 只在这样一个键之后生效，下一个 Shift 按下/释放或任何不带字符的键又会
  报告 `true`。不带字符的键靠组合/面板门控覆盖（规则 2、R36/R37、R71），而不是靠规则 1。这是明知
  代价的折衷，**不是**新的通用键位策略：上面那句 F6 实测**依然成立**——键真的到达引擎时引擎照样消费它——改变的是 T
  不再声明这类键，所以**把 Fcitx 热键绑到这些键上的用户，在“以 T 为准”的应用里、无组合时失去该绑定**，从英文回到
  中文只剩单独 Shift 这一条路（原先绑到 `F6` 之类也能回来）。`ScrollLock` 同样在这条规则之内：`VK_SCROLL` 是 `0x91`
  （winuser.h），与字母 `E`（`0x45`）不是同一个键——早先“两者同键、故有意排除 ScrollLock”的说法是错的，已随 PR #59 更正，
  ScrollLock 与其它空闲即被转发的键一并处理。**切到英文之后的第一键不再丢**：那个键在 T 里仍被声明，引擎（已关闭）回
  `ForwardKey` 且 `context_was_active=false`，shell 便按 R44 的同一方式把该字符投递一次——只对带字符的键，Return/Esc/
  Tab/功能键维持原路由。全键盘矩阵与 T/K 配对诊断已经完成；这条 stopgap 之后剩下什么，见 `docs/windows-key-matrix.md` 与同目录 CSV。
  **数字键（2026-10-25，R44）属于同一类，判据却是候选页而不是组合状态**：空闲时引擎对数字键（顶部与小键盘）
  只回答 `ForwardKey`，有候选页时同一键用于选词（stage3c 实测），所以 T 只在页面上存在可选候选时声明数字键，
  其余情况留给应用——“没有候选可选”与“没有组合”是两件事，用组合状态判断会漏掉“有组合但没有候选”的情形。
  **判据取 `translate_key` 生成的 keysym 是否为数字，不取物理 virtual key**：顶部与小键盘的数字键都带数字 keysym，
  而 `Shift+1/9/0` 带的是 `!` `(` `)`，属标点，按 R44 之前的路由走，不受这条门控影响。
  **其余可打印符号（2026-10-25，R47）不能靠预测，改为由外壳交付引擎拒绝的字符**：引擎是否把 `,` 变成 `，`
  取决于它自己的标点配置，不是按键的属性，外壳无法在 T 里预测；而 T 的声明不可撤回，声明了又只得到 `ForwardKey`
  的键在“只看 T”的应用里就消失了。因此当引擎**确实收到并拒绝**一个带可打印字符的键时，由外壳按原样交付该字符——
  也就是 Linux 前端 Forward 在本平台的等价物，位置取引擎留下的位置。三个边界：只对 T 声明过的键（数字与空闲编辑键
  保持原路由）、只对引擎作答时**处于激活状态**的上下文、引擎根本没看到的键不算（非激活直通）。**绑定即激活**——
  Host 在绑定时就调用 `activate()`，所以新上下文的第一键照常交付；重连后的新上下文不处于激活状态，那个键仍归应用
  （stage4b 的静默死亡契约）。
  引擎消费的标点仍由引擎转换，外壳不持有任何标点映射表，也不合成按键。
  这是 R36（Notepad-- idle Return）与 R37（编辑键）的窄修复，R53 的 stopgap 只是将同一判据多覆盖两类实测状态（引擎
  关闭后直通过带字符键的上下文、空闲的无修饰功能键），R71 再覆盖空闲的 Tab/Esc/PageUp/PageDown/Insert，**不是**新的通用键位策略，也不构成“非字符键都要组合状态”的一般规则；本节的
  pass/drain 契约不变。
- **修饰键的按下/释放与官方开关（当前事实，2026-10-22，R38）：** 一个**单独的 Shift** 不再被 T 拒绝——它是
  `Hotkey/AltTriggerKeys`（官方“临时切换输入法”）的候选绑定，而“以 T 为准”的应用在 T 返回 FALSE 后不会再投递 K，
  按下就永远到不了引擎。适配分三处，均不建立自己的中英文状态：① `translate_key` 给左右 Shift 各自的 keysym
  （`VK_SHIFT` 用扫描码区分），**只有 Shift** 的释放会以新的 `KeyRelease` 刺激回投，且仅当这次按下是本层转发的、
  中间没有别的按键（Shift+字母是应用自己的文本，引擎看不到，因此这一事实由前端提供）；② 绑定上下文通过公共
  `Instance::activate()` 进入 active，输入法用 `setCurrentInputMethod(DefaultIM, local)` 固定，所以切换前后解析到
  同一方案；③ 组的 `Items/0` 放**另一个**输入法（上游放键盘布局）并在其 `Layout` 字段写本产品自己的格式标记
  （`fusion-off`），使 `canTrigger()`（= 列表长度 > 1）成立、`DefaultIM` 不再被改写成 `Items/1`，并让切换时 Fcitx
  看到方案变化从而调用引擎的 `deactivate()`（其 `reset()` 清掉预编辑）。标记只标识**组格式**，不参与行为判断；
  本运行时编译时既无 `ENABLE_KEYBOARD` 也无 D-Bus 模块，所以 `layout()` 在此侧没有任何读取者。
  没有标记的组按“Items 即用户启用的方法、顺序不变、首项即该版本实际在用的方法”迁移，因此旧配置不会被误读成新格式，
  重复启动也不会叠加槽位。**用户条目按原样搬运**：`InputMethodGroupItem` 上只有名字与 layout，而 layout 是用户
  自己的持久化字段（`Items/N/Layout`），因此迁移与列表更新都直接沿用原条目，不用 `layoutFor(name)` 反查——
  它在同名时返回**第一个**同名项，会把槽位的标记写到真实条目上；标记在读写两侧都会从用户条目上清除，只可能
  留在槽位。`Items[1..]` 仍是用户的列表与顺序；只有一项时也能切换。
  ④ **释放的准入由 T 和 K 共享同一个 predicate**：`release_admissible` 包含 routing、ledger、pass barrier、
  hard policy 与未结算工作检查；T 的返回值即 K 的准入条件，二者不再可能分歧——一个 T 声明了而 K 拒绝的释放
  会让应用的修饰键卡住。⑤ **释放的文档操作走既有结算路径**：引擎对 modifier-only 释放的回答和按键一样是有序文档操作（实测两条：提交组合、
  清空预编辑），必须经既有 FIFO/Core/EditSession 结算，且与按键同样先过硬策略与未结算工作检查；释放
  没有自己的 pass barrier，故不参与 barrier 收尾。⑥ **配对绑定到“真正转发送达的按下”**：只有 dispatch 成功后才记录
  该次按下及其 binding/incarnation/connection，释放必须全部匹配，`release_key` 不重连、不跨实例结算。
  ⑦ **inactive 不等于“Fcitx 看不到按键”**：带字符的键仍直接交给应用（这就是英文），不带字符的键照旧 dispatch，
  由引擎决定——绑定的全局键（`Hotkey/TriggerKeys` 等）因此能在 inactive 下把输入法重新打开；不另实现匹配器，
  也不硬编码任何键。**inactive 的“直接交给应用”由前端实现**（`inactive_passthrough`），因为本运行时没有编译
  keyboard 输入法，而 Linux 上那正是 inactive 的含义。**“inactive”按送达按键的那个 context 自己判定**：读
  `Instance::inputMethod(ic)` 取该 context 的 per-context 输入法，等于 `Items/0` 卸载槽即 inactive（引擎无输入法则
  交回应用）；不得读 `mostRecentInputContext()` 或某个共享的“当前”状态——那会让后台未激活 context 的按键被前台
  context 的状态误判，把本应直接交给应用的字符键当成引擎输入吞掉。
  **已知行为（已记录，未改变）：** 每个 Shift 按下都被 TSF 服务消费，以便引擎能看到单独的按下；若释放到达时
  文档工作仍未结算，则 `release_admissible` 返回 false，TIP 不声明该释放——它直接交给应用，永远不到引擎，
  所以单独 Shift 的切换不会触发，需要再按一次。
  **测试覆盖教训：** 此前的 `stage3c` 只跑了 5/19 个分段（ leftover `return 0`）却仍以 exit 0 通过；现以 `SectionCoverage`
  计数并失败。此前的 v4/v5 C++–C# 协议版本 skew 在 88/88 中未被检出；现以 `ProtocolVersionTests` 比较两侧字面量并失败。
  **inactive 的 per-context 判定此前从未被真正测到**：所有既有 `stage3c` 分段都只绑一个 InputContext，单 context 下
  “该 context 的状态”与“最近 context 的状态”恒等，用错来源也测不出来；本轮新增一个双 context 判别段（A 激活、B 未激活），
  证明 B 的带字符键无论 A 处于何状态都直接交给应用，且在改动前的旧代码上反证该断言会失败。
  未覆盖：其它修饰键、按住修饰键的完整语义、不带修饰键的普通字符键作为全局热键，以及 inactive 下的 Ctrl/Alt/Win
  组合（本产品不把这些键类交给引擎），均未因此获得支持。
- **不存在普遍回调保证**：不得表述为 “K always exists” 或 “sync EditSession always succeeds”。

### 7.3 回调不可用 / drain 无法在 PASS 前到达所需 terminal

R55 的文档投影规则由 `src/tsf/key_recovery.hpp` 及其调用层实现。EFFECT 的依赖与 admission 见 §6。

- **写入结果**由 `src/tsf/observation.hpp` 的 `observed_edit` 决定。写调用成功记为
  `AppliedReadback`，失败记为 `RefusedNoMutation`。readback mismatch、缺少 inserted range 或 caret
  移动失败用无文本的 `EFFECT_HOST_MODIFIED` 或 `STATE_HOST_MODIFIED` 记录，仍尽力完成属性、caret 和
  composition 收尾。成功写入后如 composition 无法结束，由既有 `CleanupIntent` 接手结束任务并保留写入文本。
- **Waiting** 表示仍有执行机会，包括已获准或正在运行的 async session，以及尚无 session 拒绝执行的工作。
  recovery 保留这类工作。**Refused** 表示最近的执行机会已运行且写调用失败，或 sync 和 async 请求均被拒绝。
  Core 的 `complete_effect` 观察写调用的结果，TIP 的 edit-session 请求点观察 session 是否获准，二者各自在
  最先获得证据的层级判断。只有 refused 工作可因写入失败结算为 `FailedNoEffect`，用无文本的
  `RECOVERY_LOST` 记录 `reason=write-failed` 或 `reason=no-session`。
- 产品里的 uncertain 由 `Core::fence()` 产生。探测到当前 binding 不确定时，TIP 立即通过
  `reconcile` 或 `reconcile_state` 用 `NoEffect` 对账，记录 `RECOVERY_SETTLED`，rebind 后处理当前键。
  对账只更新账本。Core 测试可用 `EditResult::Indeterminate` 构造不确定记录。
- 先结算不确定账目，再经既有 key path 让引擎处理获准的键。引擎消费的键将结果排入同一个 FIFO。
  当引擎 forward 或路径 fail-open 时，积压期间由 TIP 将原物理字符追加到 FIFO。非字符键仅在先前
  EFFECT 尚在等待或已有 cleanup 时尝试一次同步 drain。仍受阻则记录
  `CANCELLED_RECOVERY reason=waiting` 并吃掉该键。仅有可替代 STATE 排队时允许应用处理该键。
  有 live composition 时，只有**引擎没有给出决定的 PASS**（fail-open；Mock fixture 的 PASS 也属此类）才请求既有
  cleanup；引擎收到并 forward 的键（单独 Shift 按下、功能键等）不动 composition，也不 reset 引擎缓冲区。该判据
  只在 `src/tsf/key_recovery.hpp` 的 `engine_gave_no_decision`（即 `!decision.forward`）定义一次，调用层直接使用，
  不另写副本。这样做的原因是：这是 Fcitx 自己的决定，单独 Shift 的含义由上游 `Hotkey/AltTriggerKeys` 在释放时结算，提交
  内容由 `SwitchInputMethodBehavior` 决定；R55 round 3 把 cleanup 放在共享的 forwarded 路径上，于是 `Shift_R+a`
  之后换按另一个 Shift 时已输入的字母被清掉且未提交（R56）。仅有 STATE 排队时以异步方式请求。
- T 的恢复声明与 K 共用 `KeyRecovery::blocks_pass`，判断是否已有 pending cleanup 或非 Clear 的 PASS barrier。
  T 仍可按映射与 hard policy 声明引擎键。hard policy 拒绝的键不发往引擎，TIP 不写入也不创建 ownership。
  该键按非字符 PASS 路径处理已有的 EFFECT 或 cleanup。
- 焦点离开时保留已有 pump 与 cleanup 义务；context teardown 记录已无法写入的队列项为
  `RECOVERY_LOST reason=teardown`。`CONTEXT_TEARDOWN`（含 Deactivate）逐 context 报告无文本的
  `waits`、`queued-behind`、`eaten_waiting`、`lost`、`settled` 计数。外部终止见 §9。

### 7.4 Replay policy（ACCEPTED）

- 无通用产品级 `SendInput` replay；
- 无通用 `PostMessage` replay；
- 不以合成 `WM_CHAR` / newline 重建作为正常 PASS 机制。
- 唯一例外（[D098](DECISIONS.md#d098)）：在名单内不采用指定光标位置的应用里，成对标点写入成功后，TIP 用 `SendInput` 按一次 Left；
  在这些应用里跳过自己补上的右符号时，按一次 Right。
  两者不重送用户的键，不参与恢复。条件见[成对标点设计](paired-punctuation.md)，不满足时不发送，已写入的文字不变，待跳过的右符号照常输入。

实验中的测试驱动 `SendInput`（census `src/stage05d/input_driver.cpp`，标注 TEST AUTOMATION ONLY）**不是**产品 replay。
0.5C 中在自建应用里保留原始 Enter MSG 并在释放后 dispatch 的做法依赖**合作宿主**，不是第三方应用中可用的产品机制，
不得作为产品 key 保留/释放能力的证据。R55 不 replay，被吃掉的非字符键不重送。

### 7.5 必须保留的公共机制（A′ 不删除）

context identity；lifetime generation；Host epoch；sequence/response validation；§6 的 STATE / EFFECT watermark；explicit terminal disposition；duplicate/late/stale fencing；bounded admission/waits；reentrancy
protection（未观察到 key 重入不代表 Windows/TSF 保证不重入）；Host restart/reset policy；需要时的 pending ownership
ledger；proposal ticket/lifetime validation（ticket 创建时捕获、回调入口重新校验）；indeterminate mutation
reconciliation；**不确定的不可逆 mutation 之后不得盲目 retry**（失败的 edit 不是 rollback）。

**FORCE_ASYNC** 保留为 diagnostic/development capability：用于 CI、simulator/model、soak、recovery 与兼容性工作，
使 fallback/recovery、pending ownership、fencing 不成为未测冷路径。它**不是**生产正常路径；strict FORCE_ASYNC 从不
静默同步 drain。`ASYNC_THEN_DRAIN` 是另一个独立命名的 race 模式。

### 7.6 Compatibility evidence（at architecture-freeze time）

| Target | 状态 | 依据与限制 |
|---|---|---|
| Microsoft RichEdit（自建宿主） | **demonstrated, controlled real-TSF** | 0.5B 10/10 + 0.5C 27/27 + 0.5D fixture 24/24；非第三方产品 |
| Windows Notepad 11.2607.14.0 | **demonstrated third-party drain-before-PASS（K）** | 1 次 K 成功；T 回调不投递；单样本，非总体证明 |
| Microsoft Word 16.0.17932.21000 | **demonstrated third-party drain-before-PASS（T 与 K）** | T 1 次、K 1 次成功；单样本 |
| Chromium-family（Edge/Chrome 等） | **DEFERRED UNKNOWN** | 0 次合格运行，无任何 TSF trace；Edge 尝试因自动化工具 URL-policy 检查在 TSF 实验前停止。这是工具限制，**不是 Chromium TSF 失败**，也不证明不支持 drain-before-PASS |
| VS Code、Windows Terminal、Excel、Firefox、WinUI 3、UWP/AppContainer、classic EDIT、RDP | **DEFERRED UNKNOWN** | 未取得观察（VS Code 未找到；Terminal 未选定无执行风险的文本面；其余未尝试） |

另须保留的观察（不属于合格 EFFECT/drain census）：Word 首次激活/预检时，一次 **STATE** 同步写请求返回 outer
`S_OK`、inner `0x80040208`（`TF_E_SYNCHRONOUS`），未执行 DoEditSession，watermark 保持 0，后续 EFFECT 因 watermark
被拒，Enter 显式 recovery（census `results/stage05d/word-initial-state-rejection.jsonl`）。它**证明**：Word 至少在一种
（焦点/路由未合格的）状态下会拒绝 key 回调内的同步写会话，且 watermark fencing 按设计工作；它**不证明**：Word 正文的
同步拒绝率、EFFECT 写入在 Word 中失败、或其原因（可能是 Search 焦点）。0.5D 的 pending 频率（4/4）是刻意诱导的，
不是自然拒绝率；自然拒绝/fallback 频率 UNKNOWN。

禁止表述：“all Windows applications supported”、“Chromium supported”、“K always exists”、
“sync EditSession always succeeds”。Chromium 等兼容性可在后续真实 Windows TIP 实现/集成阶段（Stage 2.5/4）、
在更便宜且更具代表性时重新收集。

## 8. EditSession model

不假设 `1 Host operation = 1 async RequestEditSession`。每 context 保存 ordered immutable EditOperation intents；
EditSession 是**执行机会**：

```text
Host output → enqueue EditOperation → RequestEditSession → grant
  → revalidate context / generation / epoch / applicability
  → drain causally applicable FIFO operations → apply
```

- A′ 下 EFFECT 的正常路径是 key 回调内的同步 grant（§7.1）；排队与异步 grant 是 fallback/recovery 路径与 STATE 路径；
- 同时检查 `RequestEditSession` 的 outer 与 inner（`phrSession`）结果：outer `S_OK` 不足以证明执行；
  `TF_S_ASYNC` 是 admission，不是 completion；outer 失败时 inner 只作诊断；
- STATE 可在合法条件下变 no-op；EFFECT 不得因新 generation 静默消失；
- 不在等待 IPC 时持有 TSF document lock（能先取得决定时）。

## 9. Focus / Epoch / composition termination — 部分已接受（D083），其余 OPEN

```text
focus ≠ semantic incarnation
```

focus loss 本身不自动 increment Epoch，也不等于 composition termination。只有真正 semantic discontinuity
才推进或重置 epoch。

**进入输入位置时的交换（2026-12-27，R81，[fusion-windows PR #105](https://github.com/choicky/fusion-windows/pull/105)）。** 文档焦点、线程回到前台、context push 和 pop 只登记一次待办，
合并后经本节下文的线程唤醒窗口执行。焦点回调和 edit session 内不做阻塞的管道调用，焦点本身也不重连已断开的链接。
交换前先结清该 context 欠下的 reset。按键先到或投递失败时，由该次 T 或 K 先完成 reset 和交换，再判断按键。
还没有 binding 的文档只上报一次访问：使用空 binding，不占用 Host context，返回值只用于显示。第一个按键仍先 bind、
再进入、再判断是否接收。焦点路径只读 compartment 和已缓存的 input scope，不请求 edit session。

外部 `OnCompositionTerminated` 释放 composition、结清 cleanup 并隐藏候选页。
若已有保留文本的 cleanup，应用结束组合即完成该 cleanup，继续处理属于后续输入的队列。
其余情况由应用决定保留的文本，TIP 清除旧显示属性、对账 projection 和 pending work、安排 backend reset，
并记录 `COMPOSITION_TERMINATED`。被取消的队列项以 `RECOVERY_LOST reason=terminated` 记账，计入 teardown 的 `lost`。
[Mozc](https://github.com/google/mozc/blob/master/src/win32/tip/tip_edit_session_impl.cc#L564-L595) 接受应用保留的文本，终止后不写入；
[Weasel](https://github.com/rime/weasel/blob/master/WeaselTSF/Composition.cpp#L369-L388) 在引擎仍处于组合时保留其状态，下一键重建 composition。
Stage 4C 在 Notepad 的真实产品路径验证了外部终止的对账路径。当前 TIP
在解析按键 context 或已有 entry 成为焦点文档的栈顶时更新该 entry 的最近使用顺序。

TIP 同时以 LRU 约束存活 context，回收由创建新 entry 驱动。原有 `OnPopContext` 和
`OnUninitDocumentMgr` teardown 仍会回收对应 entry。创建前先扫描已脱离文档管理器或已从该管理器栈中
消失的 context，再按 `src/tsf/context_registry.cpp` 的 `kRecentContextLimit`（K = 8）
从非焦点的干净 entry 中逐出最久未使用者。干净指没有仍由 TIP 持有的按键或 ledger 记录、需要审计的责任、
待处理或排队的 frontend work、存活的 composition 或待完成的 cleanup。与 pop 和 deactivate 的 teardown 一样，
异步 edit session 通过 generation 栅栏识别已回收的 entry，迟到时直接返回，因此等待 TSF 授权的 session 无需阻止回收。
若只剩脏 entry，允许新 context 在 `kContextHardLimit`（同文件）以内建立。该上限与每个 entry 的 ledger
容量 `kLedgerCapacity`（同文件）分别计数。达到硬上限时建立失败，
按键在 ownership 前 FailOpen。死 entry 和 LRU entry 都走 teardown，先 reset 再 unbind，
并释放 registry 持有的 COM 引用。没有干净候选时，`ENTRY_EVICT_BLOCKED` 按 `records`、`audit`、
`pending`、`composition` 和 `cleanup` 分别统计受阻的非焦点 entry。同一 entry 可计入多项。

**已接受（D083，Stage 4 收口）——被 pop 的 context-stack 成员。** `OnPopContext` 结束/对账的是**该被 pop 的
context 所对应的当前 Fusion semantic incarnation**：进入 Stage 4C 的 teardown 路径（先审计仍未决的责任，再把
ledger fence 到显式 terminal、unbind Host context、递增 entry generation 使迟到的 edit session/pump 无法匹配，
并留下一条 `CONTEXT_TEARDOWN` 审计记录）。该决定的定界：

- **不**表示整个 DocumentMgr 被销毁——DocumentMgr 销毁是另一条 `OnUninitDocumentMgr` 路径；
- **不**隐含对另一个 context（回落到栈顶的 underlying/main context）做 teardown；
- 同一 `ITfContext` 之后被再次 push/使用时，按 Fusion 当前生命周期契约建立/绑定新的 semantic incarnation，
  不得复活 stale Host state（由 Stage 4B 的 Host incarnation / connection generation fencing 承担该屏障）；
- 证据：Microsoft TSF 的 context-stack 契约（应用与文本服务都通过 `ITfDocumentMgr::Push`/`Pop` 增删栈成员，
  文本服务的模式 UI 也经自己的 context 进出栈，因此 pop 一个栈成员不等于销毁文档或整个栈）、成熟 TSF 实现
  先例（Mozc 在 Push 建立、在 Pop 移除 per-context 私有状态）作为经独立评审的支持理由，以及 Fusion 自身的
  Stage 4C 实现与产品路径证据（fusion-windows PR #10：Notepad 实测 `CONTEXT_POP` 先于 `DOCMGR_UNINIT`、
  每次 teardown 记 `CONTEXT_TEARDOWN … clean=1`，且关闭持有 open composition 的文档时**不**投递
  `OnCompositionTerminated`）。

**组合结束 ⇒ 后端不得留在组合里（2026-10-29，R51；实现 fusion-windows PR #57，
`fix/r51-reset-and-r52-diag`）。** TIP 一侧不再持有某 context 的组合之后，Host 一侧那份 preedit 与仍在跑的按键不会再有
人去结束它；而结束组合的这些路径原本只在这个 context 的**下一次按键**上补做 reset，所以后续焦点、后续保存可以一直等一
个不会来的按键（Stage 6 计划 R51）。规则固定为：**没有任何 context 可以带着一个待发的 backend reset 离开下面任何一条
路径**——`OnCompositionTerminated`、焦点离开（可延后到上述唤醒，但必须早于该 context 的下一次进入交换和按键判断）、被 pop（上面 D083 那条）、`Deactivate`，以及各自的 teardown 门。

执行方式受 §8 约束，不在这些回调里直接调 backend：`OnCompositionTerminated` 手里已经握着 `ecWrite`（文档已锁），而
reset 是一次阻塞的、必须排队到 Fcitx 循环上的管道往返，§8「不在等待 IPC 时持有 TSF document lock」优先。所以回调只做
两件事——在该 context 的 entry 上记下意图，然后 `PostMessageW` 到本线程自己的 message-only 窗口（类
`FusionTsfDeferredReset`）——reset 在该线程的下一次消息循环里、edit session 之外真正发出。为此固定四条边界：

- 意图携带 entry 与它当时的 generation：entry 已 teardown、generation 已动的迟到投递被栅栏挡掉并记
  `FENCE kind=deferred-reset stale-entry`，因为 teardown 门已替它跑过 reset；
- 队列有界（32，同一 entry+generation 合并成一条），满或投递失败既不重试也不阻塞——意图仍留在 entry 上，由下一条边界门
  读走；`handling_key_` 为真时整批重新排队并重新请求唤醒，reset 不会插进一次按键的 ownership 中间；
- 窗口或投递不可用是**可见的降级**而不是静默：写 `BACKEND_RESET window=create-failed win32=… deferred=unavailable`
  （`class-unavailable`、`post-failed` 同理），此时仍在 `Deactivate` 与 teardown 门 flush；
- 真正跑起来的每一次 reset 写一行 `BACKEND_RESET reason=terminated|focus-out|pop|deactivate|evict cid=… ok=0|1`——`reason`
  命名是哪条边界，`ok` 是 Host 的答复（键路径已有自己的行，不重复打印）；这一行就是「什么都没发生」与「发生了但被拒
  绝」之间的区别。

这条不改变本节的原则：focus 本身仍不是 semantic discontinuity，被带回干净态的是**组合已经结束**的那个 context 的
backend 状态，Epoch 与 semantic incarnation 都不因它推进。链接断开与客户端退出也不属于这条——那两种情况由 §13 的 Host
侧 unbind 全部 context 处理，重连时绑的是新 context。

**仍 OPEN / UNFROZEN。** 除上述被 pop 的栈成员边界之外，哪些 TSF lifecycle event 构成 semantic discontinuity
仍须由真实执行取证：transitory context、context reuse/discontinuity、async 请求 pending 时的自然销毁/停用，
以及 Notepad 之外应用的 lifecycle 序列均未取证。0.5B–0.5D 只观察到受控的 deactivation fence、销毁 context 上的
`TF_E_DISCONNECTED` 与一次 Word `composition_terminated`（§18）。

## 10. Windows hard policy

至少纳入 `GUID_COMPARTMENT_EMPTYCONTEXT`、`GUID_COMPARTMENT_KEYBOARD_DISABLED`、
`GUID_COMPARTMENT_KEYBOARD_OPENCLOSE`、`GUID_COMPARTMENT_KEYBOARD_INPUTMODE_CONVERSION`、context validity、
input scope/private/password constraints、preserved/system keys、composition validity、Host/link health。
backend 不得覆盖 Windows hard policy。

**按键接收（2026-12-27，R81 和 R88，[fusion-windows PR #105](https://github.com/choicky/fusion-windows/pull/105)）。** 先判断 hard policy，再由 T 或 K 完成待办的进入交换，最后决定是否接收。
T 不发送按键。Host 在引擎线程上决定进入后的中英文状态，并把“是否接收”与显示用的状态分开返回，显示值不参与接收判断。
键盘关闭时在探测 input scope 之前返回。T 只在可能接收按键时才探测。没有候选页时数字仍归应用。
TIP 可以随下一个引擎按键附带引擎没有看到的上一次输入的类别（无、数字、其他），不附带具体字符，被阻止的输入框不提供任何信息。
标点由引擎决定。

**U6（2026-10-19 决定）：** 新打开的应用窗口默认以 Fusion 打开。实现按**document manager 生命周期**初始化：`Activate`
时把该线程的 `GUID_COMPARTMENT_KEYBOARD_OPENCLOSE` 声明为开一次；此后每个**新出现的 document manager**（在 `OnSetFocus`
中识别，即一个新应用窗口）再声明一次，同一 document manager 不再重复写入；`OnUninitDocumentMgr` 释放该身份，使其后
复用同一标识的窗口重新算作新窗口。按键路径不写 compartment，同一窗口内的焦点切换也不写，因此用户在该窗口内用
Ctrl+Space 关闭——无论发生在首个按键之前还是之后——都不会被覆盖。**原因仍为假设**：诊断证据显示激活时的写入会在
Windows 或应用初始化新 context 时被重新初始化掉（`KEYBOARD_OPEN declared` 之后、新 context 的第一个按键读到
`HARD_POLICY openclose=closed`，中间没有本服务写入或 `Deactivate`），但现有证据无法区分是应用初始化还是 Windows 所为。
**真机确认仍待所有者安装后的首次窗口检查**；本文不主张该行为已验证。compartments 仍是 Windows 的权威；本项只是声明新窗口
的默认值。

## 11. Context identity — wire set UNFROZEN

`ITfContext` incarnation，而非 HWND，是 context identity 的基本对象。A′ 要求以下**概念**存在并被校验：context identity、
lifetime generation、Host epoch、input sequence、response identity、consumed STATE watermark；其余可能需要的因果身份包括
profile/context/composition/result generation、effect_id、operation_id、HostInstanceId、ConnectionGeneration、
ClientInstanceId、LocalContextId。

以下仍 **UNFROZEN**：permanent identifiers / numeric IDs、exact wire identifier set、final wire format、尚未决定的
Host topology 细节、production timing thresholds、UI。原则：先保留因果区别，待证据证明可合并；不过早冻结过度复杂的
wire schema。

## 12. Recovery — P0-A / P0-B — OPEN

### P0-A Recovery Key Policy — OPEN（R55 起部分已定）

R55 的 recovery contract 见 §7.3，依赖 admission 见 §6，验证与跟进见
[`windows-stage6-plan.md` 的 R55 项](windows-stage6-plan.md#4-findings-register)。R56 修正了其中
“何时允许为 live composition 请求 cleanup”的条件，仍以 §7.3 为准。**仍 OPEN**：
U7 下用户可见的处置与通知、重入回调的完整 key policy，以及与其他 P0-A 场景的组合。

### P0-B Recovery Representation — OPEN

至少评估 Pinyin、Shuangpin、MoQi auxiliary filtering、partial selection、未来 mixed Chinese-English。可能需要
composition identity、recoverable raw semantic input、cursor、selected/committed prefix boundary、remaining raw
input、mode/scheme metadata、checkpoint/input watermark。不得序列化任意 Fcitx/LibIME object graph。

## 13. Host reconnect

```text
DISCONNECTED → CONNECT → HELLO / NEGOTIATE → PROFILE SYNC
  → CONTEXT REBIND → RECOVERY RECONCILIATION → READY
```

pipe connected ≠ semantic ready；readiness 可以 per-context。Host incarnation change 继续作为 transport replay barrier，
不盲目 replay 旧 incarnation 中状态不确定的 KeyEvent/EFFECT。

**Stage 4B 已把该阶梯接上真实产品路径（fusion-windows PR #9）。** client 侧传输状态显式化为
`Disconnected → Connected → Established`（transport up / handshake+incarnation known），"semantic ready" 是其上
一个独立的 **per-context** 条件：绑定必须属于当前 Host incarnation *且* 当前 connection generation，因为 Host
会在连接断开时 unbind 该连接的全部 context，并把新连接重映射为新的 Host context id。§9 的 per-TIP
LRU 回收也会结束旧绑定。被逐出的字段再次获得按键时会建立新绑定，并从 Fcitx 的默认字段状态重新开始，
包括原先可能不同的中英文状态。Host 的 `src/fcitx/backend.cpp` 中 `context_bound` 仍由所有客户端共用。
重连由既有 key/context 执行路径驱动，bounded 且幂等（transport connect 加一次 Hello 往返），无后台线程、无 busy loop；连接失败即
FailOpen，key 保持应用所有，因此 Host 崩溃不能崩溃目标应用。§11 早已命名的两个因果身份——Host incarnation 与
ConnectionGeneration——由此成为可测的 fencing 身份（backend `session_id` 在每个 Host 进程都为 1，不足以区分
incarnation）。断开时未决的 ownership/uncertainty 记账与从未下发的 materialization queue 被刻意保留，Core 的
`probe_pass`/watermark 仍阻止后来者越过未决 EFFECT。Host restart 因此不再只是模型级验证：真实 `FusionHost.exe`
kill/restart 的确定性测试与 Notepad 产品路径运行均已取得。最终用户可见的 recovery 语义仍属 P0-A / P0-B。

## 14. P0-D — Windows Trust / IPC Topology — OPEN

必须实测/设计：Medium IL；High IL；x86/x64；AppContainer；LPAC where relevant；multiple
interactive sessions；RDP；Fast User Switching；runas/elevation transition。

`one Host per user × session` 为 **baseline, not frozen**；Named Pipe 为 **v0.x baseline, not permanently frozen**
（需考虑 explicit SD、local-only、session/logon isolation、message size limits、parser fuzzing、quota、client/server
identity verification、pipe squatting protection、AppContainer compatibility）。Supervisor/broker/multiple trust-class
Hosts 仍为 experiment，仅在具体场景证明简单 topology 不足时引入。

**D089 的窄例外（2026-10-28，所有者决定）。** 任务栏搜索框（`SearchHost.exe`，包族
`MicrosoftWindows.Client.CBS_cw5n1h2txyewy`）是**唯一**受支持的 AppContainer 客户端；其余 AppContainer/LPAC、High
IL、多会话、RDP、FUS、runas 仍按排除项处理，各自需要自己的证据。x86 应用已由 owner 于 2026-12-26 排期，[设计](windows-32bit-applications.md)于 2026-12-27 获批，已实现未发布，待 owner 试用（[R8](windows-stage6-plan.md#r8)）。数据 pipe 的 DACL 在该对象上多一条 ACE：包族的
AppContainer SID（`DeriveAppContainerSidFromAppContainerName` 推导，且必须等于本构建固定的常量，否则描述符不构建、管道不创建），
权限恰好为 `FILE_READ_DATA | FILE_WRITE_DATA | FILE_READ_ATTRIBUTES | FILE_WRITE_ATTRIBUTES | READ_CONTROL |
SYNCHRONIZE`——**不含** `FILE_CREATE_PIPE_INSTANCE`（对命名管道即 `FILE_APPEND_DATA`：授予它等于允许对方创建同名第二个
实例并冒充 Host），也不含 `WRITE_DAC`、`WRITE_OWNER`、`DELETE`、EA 权限或任何 generic 权限；owner 显式设为本进程
`TokenUser`，而不是留给 token 默认值。`HostClaim` 与停止事件**不变**，仍为 user-only，TIP 也从不打开它们。身份校验分两路：
普通客户端沿用进程校验（同一用户 + 同一会话）；`TokenIsAppContainer=1` 的客户端改为校验 pipe **对象**——会话
（`GetNamedPipeServerSessionId` 对自身 `TokenSessionId`）、owner（`GetSecurityInfo(OWNER)` 对自身 `TokenUser`）、强制完整性
标签（无标签视为 Medium，低于 Medium 拒绝），该路径不做 `OpenProcess`/`ProcessIdToSessionId`。两半互为前提：授权阻止其他包
创建同名管道，完整性检查拒绝由包自己创建的低完整性对象。实现与验证状态见 Stage 6 计划 R49 与 D089；**这不构成通用
UWP/AppContainer 支持**。

**已核查的注册/提权观察（0.5B/0.5D，scoped）：** 非管理员 token 下 HKLM `CTF\TIP` create access 为
`0x80070005`，默认作用域/持久 `RegisterProfile` 与 legacy `Register` 返回 `E_FAIL`（`0x80004005`）；HKCU COM +
process-local `RegisterProfile(TF_RP_LOCALPROCESS)` / `TF_IPPMF_FORPROCESS` 只在自身进程内可用，不会让 Notepad 等其他
进程加载。经用户授权的 UAC 提权后，公开 API 的持久注册（RegisterProfile、EnableLanguageProfile、category 注册）+
HKLM/HKCU COM 使跨进程加载生效。这是安装/拓扑输入，**不是**“所有 TIP 都必须提权”的结论；P0-D 仍 OPEN。桌面进程会先解析 per-user COM 类（`HKCU\Software\Classes`）；由旧或开发构建留下的 per-user 类会遮蔽 HKLM，Windows 0.4.0 保留安装时的检测和 `host-diagnostics.ps1 -Status` 警告。受影响的用户按[使用指南 §1](windows-daily-use.md#1-install-upgrade-uninstall)备份并手动删除覆盖。旧版安装器的自动备份与删除已退役，历史见 [R57](windows-stage6-plan.md#r57)。

**启动机制：已实现基线（WP4，U2 (b) Accepted 2026-10-18）。** 在 §3 目标场景（Windows 11 x64、单个交互会话、标准
用户 Medium IL）内，`FusionHost.exe` 由**每用户登录计划任务**启动：principal 为安装用户、interactive token、
`RunLevel Limited`（Medium IL，从不提权）、无执行时限、`MultipleInstances=IgnoreNew`、**不**设置崩溃重启（保持关闭；唯一的自动重启者见 [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7)）。任务只是
启动者；DLL 仍然从不启动 Host（P0-D 的该子问题不变）。打包 Host 无控制台（Windows 子系统），因此登录/注销/关机的
保存由隐藏的**顶层**窗口的 `WM_QUERYENDSESSION`/`WM_ENDSESSION` 触发（message-only 窗口收不到会话结束广播），
在 4 s 界限内等待既有的有序关闭（request stop → stop → shutdown_backend → Fcitx save）；安装/升级/卸载通过
`Local\FusionHost-stop-<user SID>-<session id>` 命名停止事件（与 HostClaim 相同的 user-only DACL；数据 pipe 是唯一另外命名搜索包的对象，D089）请求同一
有序停止，而不是终止进程；`WM_QUERYENDSESSION` 只回答 TRUE 而不停止任何东西（注销仍可能被取消），只有
`WM_ENDSESSION(TRUE)` 才请求停止。三条路径都只**请求**停止，`main()` 仍是唯一执行有序关闭的线程，`HostClaim` 持有到进程
退出；`one Host per user × session` 的权威仍是 `HostClaim`，不是任务设置。开发/测试用的控制台模式（`--console`，
含 control handler）保留。证据与边界见 `docs/windows-stage6-wp4.md`；U2 (a)（登录 Run 项）未实现，其缺口已记录。
**自动启动：**登录时启动已验证（2026-10-18 18:58:43，以及 2026-10-19 走查（run `wp4-run-20261019-130037`）的 (c) 登录）。
**取消注销/重启（R34）：已解决 —— 2026-10-19 走查验证（run `wp4-run-20261019-130037`）：取消注销 (c2) 与取消重启 (c3) 均在同一会话内恢复 Host；取消关机由 1073 测量覆盖。
2026-10-18 的走查中，注销被取消（User32 1077，19:03:20）后 Host 已经结束、没有任何东西重启它；修复是任务上的 1077（取消注销）或 1073（取消重启/关机）事件触发器，已在上述走查中验证。本段描述的是启动机制的设计与配置。

**手动重启与诊断（WP7，2026-10-19）：** 包内 `restart-host.ps1` 只重启**当前用户 × 当前会话**的 Host：先经命名停止事件请求
有序停止并在界限内等待；仍未退出时**仅**强制结束已核验为本用户/本会话的实例并明确报告（该实例不会执行 Fcitx 自身的保存）；
随后用既有登录任务启动（Medium IL），再核验可执行文件路径、完整性与"恰好一个实例"。它本身不启用自动重启，
也不改变任务的崩溃重启设置；Host 的带上限自动重启（alive-but-unhealthy 与已退出两种情形）已按 [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) 在 [fusion-windows PR #89](https://github.com/choicky/fusion-windows/pull/89) 实现并随 [0.4.2](windows-stage6-plan.md#r69-package) 发布（由 `FusionTray` 在 30 分钟内最多自动重启 3 次，运行日志写入 `%LOCALAPPDATA%\fusion-tray\recovery.log`，手动与自动重启通过每用户 × 会话互斥锁串行化；其他用户/会话的进程永不触碰）。安装创建开始菜单快捷方式（`Fusion\Restart FusionHost`），卸载删除。
`host-diagnostics.ps1` 是 R30 的显式 opt-in/opt-out（用户级 `FUSION_HOST_DIAGNOSTICS`），并**验证实际启动路径是否收到该设置**
（重启后检查新 pid 的日志文件），产品默认仍为关闭。日常使用说明见 `docs/windows-daily-use.md`。

**P0-D 仍然 OPEN 的部分：** 上述只是 §3 目标场景内的已实现基线，不是 Host topology 的冻结。High IL、x86/x64 混合、
AppContainer/LPAC（除 D089 已解除的任务栏搜索框）、RDP、多会话、Fast User Switching、runas/提权转换都仍未取证；崩溃重启与 alive-but-unhealthy 恢复（R7/R69）已按 [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) 在 [fusion-windows PR #89](https://github.com/choicky/fusion-windows/pull/89) 实现并随 [0.4.2](windows-stage6-plan.md#r69-package) 发布（见 `docs/windows-stage6-plan.md` §8.7）；每个被解除的排除项都需要自己的证据。计划任务/停止事件/pipe 的“单用户 × 单会话”范围意味着多交互用户
机器**当前不受支持**：任务名 `FusionHost` 是全局的，第二个账户安装会覆盖第一个账户的任务（R32，Hypothesis，
CONDITIONAL；候选修法是按 SID 的每用户任务名）。以*另一个*管理员账户提权的安装器也打不开属主的停止事件——它如实
报告，而不是杀进程。

**包可重定位（R58）：** 打包产物不依赖构建机器的路径。任何随包文件都不得依赖构建机路径；Host 从自身可执行文件位置解析
Fcitx 数据（`<package>\data`，Fcitx5 的 Windows standard paths 已按可执行文件所在 `bin` 的父目录解析）和语言模型
（`<package>\lib\libime\zh_CN.lm`）。该布局事实只在一处定义（`src/host/package_paths.*`）；Host 在创建 Fcitx 实例前把
工作目录固定到包根，并以不含 `:` 的相对目录设置 libime 的公开输入 `LIBIME_MODEL_DIRS`（libime 按 `:` 分割该变量，Windows
绝对路径的盘符冒号会被误分割）。模型缺失时 Host 写入 `LANGUAGE_MODEL loaded=0` 并拒绝启动，绝不静默无模型排序；
`LANGUAGE_MODEL lang=zh_CN loaded=0|1 path=…` 是日常日志中的一行。`tools/package/build-package.ps1` 的 A4 扫描对
WorkRoot、vcpkg、上游源码、构建目录和构建者用户目录的命中使打包失败，除非该命中在脚本中显式列出并说明运行时不使用
（例如第三方二进制中的调试或编译期路径）。翻译目录同样只由 Fcitx 自身的 `StandardPaths` 决定，chinese-addons 的 gettext
域也不例外（fork PR #16），绝不经过编译期路径。细节见 R58 行与 `docs/windows-daily-use.md`。

## 15. Backend policy

Fcitx5 是 faithful port 的语义基础（D082；Pinyin、candidate behavior、punctuation、QuickPhrase、configuration、MoQi、
lifecycle、user dictionary、prediction、mode behavior）。

**Entry Gate**：能否在 Host 中干净嵌入，同时满足 Fusion ownership/lifecycle/ordering/reliability contract？

**Exit Gate**：若出现以下证据，应认真转向 Native Fusion Runtime + chinese-addons/LibIME：大量 Fcitx internal state 被迫
泄漏到 DLL；normal typing 经常依赖 synchronous Fcitx decision；Fcitx lifecycle 无法可靠映射 TSF context；为维持 Fusion
authority 需要反复 patch/deception/bypass；Fcitx 明显恶化 tail latency；soak degradation 根因位于 framework；
Windows correctness 与 Fcitx 结构性冲突。上述信号是 D082 证据门槛下的证据候选，须由具体证据确立并逐项判断，
不是默认方向。

A′ 的同步 EFFECT 主路径使 effect-capable key 的 backend 尾延迟成为直接约束：Windows 上 backend 延迟尚未测量
（census 中的 Linux 后端数据为所有者提供、未在 Windows 复测）。LibIME 的调整同样服从 D082 证据门槛。

## 16. Candidate UI — UNFROZEN

candidate renderer process/location 未冻结；至少比较 Host-owned native window、TSF UIElement、minimal specialized
in-process presentation surface。不得为了 UI 简单而把 backend semantics 搬入 TSF DLL。

Stage 5 契约输入（research 级，非 Accepted Decision）：`research/windows-stage5-candidate-contract-inputs.md`
——一手 Fcitx5 frontend 契约（5.1.23-11）与 fcitx5-android / fusion-windows `CandidateSnapshot` 的字段与生命周期
mapping；D082 下 Windows 只运输/投影 Fcitx 已定义语义，候选 select/page 等动作须经非键 semantic stimulus 回送
引擎，不得以合成键 replay 模拟。

fusion-windows PR #11（已合并，`main` `3e7fc35`）实现了首个最小 in-process presentation 接缝（candidate popup 经
`ITfContext::GetActiveView` 取权威 active view 锚定；焦点丢失仅隐藏 presentation）。该接缝是本节允许的
"minimal specialized in-process presentation surface" 的一个候选实现，**不决定也不冻结** renderer 的最终
进程/位置；§16 仍为 UNFROZEN。

**呈现的三条边界（2026-10-28，D090；实现 fusion-windows PR #56，`fix/candidate-owner-layout`）。** 所有者运行
（`0.0.0-winui3+51467cf`，5700X）证明：页面被创建并被放置、锚点解析成功，但任务栏搜索框里看不见候选窗。三条由此固定，
它们都只关于**窗口对象**，不涉及输入语义，因此不改变上面 renderer 进程/位置的 UNFROZEN 状态：

- **归属与置顶。** 候选 popup 的 owner 是**该 context 自己的窗口**：每次锚点探测解析
  `ITfContext::GetActiveView` → `ITfContextView::GetWnd`，view 不给窗口时退到本线程焦点（Win32 `GetFocus()`，即该线程的
  focus 窗口；**不是** `ITfThreadMgr::GetFocus`，后者返回的是 document manager 而不是 HWND），结果按
  `ContextEntry` 逐 context 保存（不是逐进程）。该 HWND 作为 `WS_POPUP` 的 owner 传入 `CreateWindowExW`，窗口带
  `WS_EX_TOPMOST`，之后**每一次** `SetWindowPos` 都以 `HWND_TOPMOST` 提升。owner 改变或 owner 关闭窗口都会被察觉：
  owned 窗口随 owner 一起被销毁（因此用 `WM_NCDESTROY` 清句柄，并把该消息交给 `DefWindowProcW`），下一次显示在新 owner 下
  重建；**既没有 view 窗口也没有焦点窗口时，页面照样显示**——只是没有 owner，仍带 `WS_EX_TOPMOST` 并以 `HWND_TOPMOST`
  提升，诊断行写 `owner-source=none`。没有 owner 不是丢失候选的理由：这条路径在 D090 之前一直是显示的，把它改成隐藏只会
  少显示。**绝不使用已死窗口的句柄**。这一条适用于
  **每一个**应用，没有任何行为以 immersive/AppContainer 标志为条件——该标志只被读出来写进诊断行
  （`CANDIDATE_VIEW shown … topmost=1 immersive=…`）供定位用。`SetWindowBand`、未公开 API、UILess-mode 呈现仍然排除；
  若一个 owned + topmost 的窗口在所有者机器上仍被搜索面板盖住，那才是重新打开这一面（作为单独决定）的事实。
- **锚点：没有 layout 不等于没有锚点。** `ITfContextView::GetTextExt` 对尚未排版的 range 返回 `TS_E_NOLAYOUT`
  （R46）。此时页面**留在这个 context 上一次成功解析的锚点**（`ANCHOR_PROBE stage=ok source=last-good`），只有完全没有
  锚点的 context 才继续延迟显示（`hidden reason=no-anchor deferred=1`）；其他 HRESULT 行为不变。每个 push 的 context 另外
  advise `ITfTextLayoutSink`（pop 与 teardown 时 unadvise）：应用完成排版后，在**一个只读、异步**的 edit session
  （`TF_ES_ASYNC | TF_ES_READ`，一次突发只请求一次）里重探锚点并把窗口重定位（`source=layout-change`），该路径不写任何
  文本。**被延迟的页面也走这条路**：延迟时按已解析的 owner 建出隐藏窗口（重定位消息需要一个目标），entry 上记一个
  "等待锚点"标记，layout 通知对可见页面和这种页面都重探；锚点一旦解析就把该页面按上面的归属规则显示出来。标记在任何
  显示、隐藏、空页与 teardown 时清除，**而隐藏只有一个门**（`TextService::hide_candidate_page`：隐藏 popup 并清掉该标记），
  所以**因为焦点改变、context teardown、组合结束或投影变空而被隐藏的页面，永远不会被一条排队的重定位消息或之后的 layout
  通知重新显示**——请求是发出那一刻页面状态的陈述，送达时必须重新读窗口和标记；能重放的只有两种：仍在屏幕上的页面（锚点
  移动了）和只因没有锚点而离屏的页面（上一条的延迟页）。通知、session、消息三处问同一个问题并共用一个判断
  （`popup_may_be_placed`），不允许给出不同答案；拒绝时写一行 `FENCE kind=reposition hidden cid=…`，让日志能区分"什么都没
  发生"与"有东西拒绝了"。这一条与上面那条是一体的：R49 之后一个自己回来的窗口是 owned + topmost 的，它会盖在用户当前
  使用的应用之上并且可以点击，那不是候选窗而是残留物。所以一次组合的第一个字不必等到下一次按键才出现候选窗，而被有意
  收起的候选窗不会再自己出现。
- **组合起点 = 选区本身。** 有非空选区时，`StartComposition` 收到的是 `GetSelection` 返回的**原样** range（不再先
  `Collapse(TF_ANCHOR_START)`），因此第一次成功的 `SetText` 替换选中文字（R50）。第一次写入失败时结束该次新建的
  composition，保留原文。空选区行为与之前完全一致。caret 移动
  （`move_caret`）与显示属性（`display_attribute.cpp` 的 `sub_range`）仍在自己的**克隆**上 Collapse，与本条无关。

这三条是呈现层的边界，不是新的语义通道：候选内容、页序、partial selection 与 commit 仍只由 Host 侧 Fcitx 决定并投影。

## 17. State representation — UNFROZEN

旧 flat FSM（DISABLED / PASS_THROUGH / READY / COMPOSING / RECOVERING / DEGRADED_PASS）不永久冻结；应与
`Mode × Composition State × Link/Host Health` 比较，重点是暴露非法组合。

## 18. Stage 0.5 — TSF Behavior Census

**解决 P0-C 所需的 Stage 0.5 工作：COMPLETE（0.5B / 0.5C / 0.5D，§0）。** 这**不是**“全部 Stage 0.5 census 完成”。

不属于已接受 P0-C 决定所需、仍为 **DEFERRED / UNKNOWN** 的 census 项：

- 应用：Chromium-family（**DEFERRED UNKNOWN**）、Excel、Firefox、VS Code/Electron、WinUI 3、UWP/AppContainer test
  host、classic EDIT、Windows Terminal、RDP；
- 行为：OnTestKeyUp/OnKeyUp 全面分布、GetTextExt / TS_E_NOLAYOUT、transitory contexts、context
  reuse/discontinuity、async 请求 pending 时的自然销毁/停用、自然同步拒绝率与 fallback 频率、wider
  latency/document 分布、key 回调重入。
- 行为（Stage 0.5 census 时未测，现已在 **Notepad 产品路径**取得，见 §9/§25；其余应用仍未测）：
  `OnPushContext`/`OnPopContext`/`OnSetFocus`（含 thread foreground 变体）与 TSF compartments 的实际路由
  （Stage 4C：push 早于任何 context 存在、pop 先于 `DOCMGR_UNINIT`、focus out/in 不结束也不重绑 context、
  hard policy 为 per-context 且 closed 模式一律 FailOpen）；`OnCompositionTerminated` 的**外部终止**分支
  已取得，并证明它在 context 销毁时**不保证**投递（关闭持有 open composition 的文档只到达 pop/document
  teardown），其在其余应用上的正常路径分布仍未测。

这些剩余项在后续真实 Windows 兼容性工作（Stage 6 的应用广度门）或 §9 / P0-D 需要时收集；Stage 2.5 / 3 / 4
已合并的事实不改变它们仍未取证。每条证据继续记录 application、Windows build、
architecture、callback sequence、thread、timestamp、EditSession mode/HRESULT、context identity、focus/composition/
compartment state；不得从单个应用行为推断普遍 TSF 规律。

## 19. Portable correctness core（Stage 1）

```text
FusionCore    protocol semantics / causal ordering / reliability state / watermarks /
              ledger/journal / bounded queues / reconnect/recovery logic
FusionMock    deterministic simulator / mock backend / fault scheduler / property tests
FusionWindows TSF / Win32 adapter
```

portable abstraction 不得抹掉真实 Windows/TSF semantics（outer/inner HRESULT、`TF_S_ASYNC` ≠ completion、
同步请求先于 pending 异步请求、回调可用性因应用而异）。

## 20. Deterministic oracle / RG-0

建立 deterministic synchronous-reference oracle，与 production async model 对照。RG-0 至少验证：

```text
silent owned-key loss = 0
duplicate irreversible EFFECT = 0
cross-context EFFECT = 0
stale-state resurrection = 0
illegal causal reorder = 0
queue bound violation = 0
PASS overtaking unresolved prior EFFECT = 0
owned key without terminal disposition = 0
cancelled key reported as PASS = 0
blind retry after indeterminate mutation = 0
```

fault schedule 覆盖 ownership→IPC→Host→output→EditSession→document mutation→completion 各窗口，以及 Host
crash/restart、focus/context churn、external termination、sync EditSession refusal（`TF_E_LOCKED`、
`TF_E_SYNCHRONOUS`、`TF_E_DISCONNECTED`）、compartment changes、**T 回调缺失 / 仅 K 可用**、**drain 未决**、
FORCE_ASYNC 路径。

## 21. Observability

从 PoC 第一日 trace：physical key arrival → ownership → terminal disposition → IPC enqueue → Host receive → backend
begin/end → Host output/watermark → EditOperation enqueue → EditSession request（outer/inner）/grant → revalidation →
document mutation → readback → EFFECT_APPLIED；并记录 drain 尝试与所用回调（T/K）、disconnect/restart/rebind/recovery、
external termination、compartment changes。测 P50/P95/P99/P99.9/max 与 queue high-water、pending effects/ops、Host
restarts、protocol mismatch、recovery outcomes、unexpected owned-key failures、stale drops、cross-epoch rejects、duplicate
prevention、RSS/handles/threads。具体 latency/buffer/timeout 数值是 engineering hypothesis，必须测量后冻结。

## 22. Stage order 与状态

```text
Stage 0    Architecture closure                         COMPLETE（D072）
Stage 0.5  TSF Behavior Census — P0-C 所需部分          COMPLETE（0.5B/C/D）
           其余 census 应用/行为                         DEFERRED / UNKNOWN（§18）
Stage 1    Portable sans-IO FusionCore                  COMPLETE（fusion-windows PR #1，已合并）
           + deterministic simulator + RG-0
Stage 2    Mock Backend + Host 边界                      COMPLETE（fusion-windows PR #2，已合并）
Stage 2.5  Real TSF + Mock Backend（representative Windows applications；Chromium 可在此重新取证）  COMPLETE（fusion-windows PR #4，已合并；Edge 尝试记为 HARNESS/TOOL INVALID）
Stage 3    Real Fcitx5 + chinese-addons + LibIME（faithful port：经 Fcitx 前端/InputContext 契约承载引擎语义）
           ├─ 3B Real-Fcitx5 backend PoC / Option-A frontend 边界验证  COMPLETE（fusion-windows PR #5，已合并）
           └─ 3C Faithful Fcitx Windows frontend 路径  VERIFIED / COMPLETE（fusion-windows PR #7，已合并；
              物理按键验证范围见 §25）
Stage 4    Production Host / TSF lifecycle integration      COMPLETE / VERIFIED（4A PR #8、4B PR #9、
           4C PR #10 均已合并；exit gate 的实际证据范围与明确未主张项见 §25）
Stage 5    Composition / candidate UI                         VERIFIED / COMPLETE（在 §25 记录的范围内；
           PR #11 与 PR #12 均已合并，canonical `main` `0f724af` 的 tree = 经评审与 exact-HEAD
           Notepad A–E smoke 的 `670dfc0`；controller PR #29 已合并；未主张项与 DEFER 项见 §25）
Stage 6    Packaging / release / soak                       PLAN PROPOSED — 未接受；WP1 已合并并在其范围内收口；
           WP2、WP3 已在其范围内收口（所有者 2026-10-18 决定 U3 (a)、U5 (a)、U1；WP3 运行于新 runtime
           `runtime-wp3-20261018`）；WP4 已在其范围内收口（2026-10-19；U2 (b) Accepted 2026-10-18；走查 run
           `wp4-run-20261019-130037` 全部通过；R34 RESOLVED；证据见 `docs/windows-stage6-wp4.md`）；
           **WP7 日常使用准备已授权**（D084：WP5/WP6 经日常使用验收；U6 已实现但真机确认待做，U7 托盘已实现
           （fusion-windows PR #26，head `0094269`，含独立评审修正批次）并已以 `0.0.0-wp7+0094269` 安装（所有者
           确认悬停提示 `Fusion: Host running (pid 41396)`；菜单项与气泡未验证），挂起检测是独立后续项、**不是** WP8
           前置条件）；WP8 仍依赖 U4（签名/渠道）
           （`docs/windows-stage6-plan.md`、`docs/windows-stage6-wp3.md`、`docs/windows-stage6-wp4.md`、
           `docs/windows-daily-use.md`）
P0-A / P0-B / P0-D 仍 OPEN（§24）
```

**下一阶段边界（2026-10-19，D084）。** Stage 6 计划仍未正式接受，但所有者已决定直接进入 **WP7 日常使用**。WP4 已于
2026-10-19 收口（走查 run `wp4-run-20261019-130037` 全部通过）；WP5（失败与恢复，R7/R22）与 WP6（应用兼容性）通过
**日常使用**验收：发现问题即按影响修复，未报告问题即为通过，不再要求单独的故障注入、应用矩阵普查或 WP8 前的
崩溃/挂起会话；计划 §8.2/§8.3 是问题分析参考。**U6 已决定并实现**（新窗口默认打开；真机确认待所有者安装后的首次
检查）。**U7 呈现已决定**（托盘状态、故障气泡、重启/打开日志目录），**托盘已实现**（fusion-windows PR #26，head
`0094269`：每用户×会话一个图标、每次 `running → absent` 一次气泡、Restart FusionHost / Open log folder / Exit、
独立登录任务，以及安装/升级/卸载/重启工具的集成；独立评审后托盘清单与关闭范围收紧到"本用户×本会话×
`<安装根>\<版本>\bin\FusionTray.exe`"，会话结束被取消时恢复上报并让托盘任务共用 Host 任务的 User32 1077/1073
触发条件，Host pid 变化只刷新身份不伪造消失，无法检视的相关进程不再被当作"已消失"；以隔离测试进程与桩重启工具验证，
随后于 2026-10-20 以 `0.0.0-wp7+0094269` **完成安装**，所有者确认悬停提示 `Fusion: Host running (pid 41396)`；菜单项、
气泡、会话结束抑制与安装器路径**未**实际验证，仍未端到端观察）；**带上限的自动重启与异常挂起检测**已按 [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) 在 [fusion-windows PR #89](https://github.com/choicky/fusion-windows/pull/89) 实现并随 [0.4.2](windows-stage6-plan.md#r69-package) 发布，仍**不是** WP8 的前置条件；WP8 还依赖 U4（签名/渠道）。

**后续工作次序（2026-10-20，D085）。** 最小托盘批次之后先做**官方设置界面**，再做承载它的 **EXE 安装包**。设置界面
优先复用上游 Fcitx 的既有设置界面与配置语义，不另建 Fusion 专属配置模型。**可行性已按 D085 核查并经三轮落实
（2026-10-20）**：未改动的上游构建在本机无法配置（停在 Qt6，17 项声明依赖仅 4 项具备），但依赖追踪表明这不是所有
复用路线的代价——X11 只服务一个键盘布局控件（本 runtime 无键盘输入法，该功能无意义），KF6 只服务三种选项类型与一个
列表委托，D-Bus 依赖收敛在一个 60 行 `DBusProvider`（设置 2 处调用、选择 4 处调用）。**第三轮受限"构建 + 传输"实测
在 Windows 上证实了"最小上游界面适配"**：保留的上游子集（官方 schema 驱动的选项渲染层、`configlib`/`configwidgetslib`、
fcitx5-qt dbusaddons/widgetsaddons）以任务内 Qt 6.8.3/MSVC 构建链接；传输接缝替换为任务内命名管道对接隔离引擎进程
（原计划的合成 `QDBusPendingCall` 路线被**证伪**——`QDBusPendingReply` 拒绝合成应答缺失的签名——实际接缝是文档预留的
后备方案：受影响调用点上的本地异步接口，GUI 线程不阻塞）；官方控件层完成一次真实 UI 往返（`PageSize` 7 → 9，
应用、引擎采用、跨有序重启持久、无变更应用逐字节安全）。对 `fcitx5-macos` 的受限源码核查佐证了设计：macOS 在**共享的
官方配置语义**（相同三种配置 URI、`dumpDescription` schema、`save` 值、相同 apply 路径与事件循环调度）之上使用
**平台专属的 SwiftUI 界面**。上游改动恰为两份补丁文件；`fcitx5-configtool` 需要维护的 fork/补丁系列，`fcitx5-qt`
仅需一处可上游化的 MSVC 可移植性修复。上游界面源码为 GPL-2.0-or-later，Qt6 是不可避免的新依赖。所有者已按 D086 **授权**：仅对上游派生的独立 `FusionSettings.exe` 及其派生代码使用 GPL-2.0-or-later，并保留上游 notices、对应源码与构建说明；FusionHost、FusionTray、FusionTsf 及其他组件不被整体重新许可。实现分两批落在同一产品线上：`feature/official-settings-ui-product`（PR #27，已合并）交付 Pinyin/双拼页面；**Stage A**（`feature/stage-a-global-settings-im-methods`，PR #29）在同一官方控件与 Host 管线上追加**全局配置**与**输入方式列表管理**。全局配置渲染 `fcitx://config/global`，沿用既有 `GetConfig`/`SetConfig`（不新增消息），按 Fcitx 自身序列 `globalConfig().load(raw, partial=true)` → `safeSave()` → `reloadConfig()` 应用。输入方式列表以 `Items/0` 为绑定上下文跟随的当前方式，`DefaultIM` 仅为回退；移除只从该组列表移除，不删除方式定义或学习数据；空列表与未定义名称由产品侧纯校验器 `src/fcitx/im_list.hpp` 拒绝（补上核心 `setGroup` 静默丢弃未知名称、且无人拒绝空列表这两个缺口）。列表传输是 `settings_api_version` **1 → 2** 的四个附加消息（`SettingsGet/SetImListRequest`/`Response`，`0x15`–`0x18`），沿用能力握手、每连接一请求、载荷上界与 Host incarnation 围栏；Host 接受 API 落在 `[1, 2]` 的客户端并拒绝更新版本。TIP 协议仍为 **v4**。三个页面共享同一组不变式：未提交的已知选项在合并时保留（schema 不认识的键由 Fcitx 自身保存时丢弃，实测而非推断）、无变更应用不调用 setter、组合态或未决引擎状态下变更被可见拒绝、Fcitx 访问一律调度到 Host 事件循环、Reload 重读**全部三页**。Windows 上的全局选项仍按官方 schema 显示，但**每个选项的可用性不同**，不能一概而论：改动键（Ctrl/Alt/Win 组合）、Super+Space 与纯修饰键在 TSF 路径上不会被送达引擎，因此这些*按键*无法触发对应行为；`notifications` 与 `cloudpinyin` 附加组件未随包发布，相关显示类选项不会产生可见效果；`AutoSavePeriod` 有实例定时器消费者，与按键送达无关。其余行为类选项（`ActiveByDefault`、`resetStateWhenFocusIn`、密码框相关等）有核心消费者，但与 TIP 自身状态的交互**未经测量**。具体到每个选项的消费者、送达限制与未验证标记见 `evidence/settings-winui3-2026-10-21/migration-inventory.md`，本节不再重复一张能力表。2026-10-20 的 `fcitx5-configtool` 可复用适配当时在所有者 fork `choicky/fcitx5-configtool` 的 `windows/fusion-settings` 分支（PR #2，pin `abc2c66`），`fcitx5-qt` 仍为单独可上游化补丁。Stage A 已在 Windows 7700 完成 Release 构建、隔离 Host + GUI 验证，并打包为 `fusion-0.0.0-settings+fe65d08.zip`（测试隔离收口批次之后；`+2e28a88` 保留用于回滚），但**未安装、未注册、未获所有者验收**——实现、编译、测试、打包、安装与验收分开记录，不把包生成写成安装完成。External 动作仍明确禁用（词库管理除外，见下段）；lone Shift 未实现，numpad Enter 与普通 `Return` 同路。详细状态见 Stage 6 计划中合并后的设置章节与 `evidence/stage-a-global-settings-2026-10-20/`。**表现层（2026-10-21，D087）。** 设置界面的**表现层**改为 Fusion 自有的 **C# + WinUI 3** 客户端（输入方式 · 按键 · 候选与输入 · 关于与诊断）；官方配置语义、存储位置、schema 驱动模型、`settings_api_version` 握手与设置先于 EXE 安装包的次序均不变，D086 的 GPL 范围仍只覆盖保留下来的上游派生 `FusionSettings.exe`。

新客户端分两层，边界与 Qt 客户端相同：**表现层**只读 schema、只写差异；**核心层**（`src/settings-winui3/FusionSettings.Core`）承担帧与编解码、端点命名、连接与握手、以及草稿/基线状态。Host、TIP、引擎与 `settings_protocol.hpp` 一行未改，新客户端与 Qt 客户端是同一个协议的两个消费者：每连接一请求、`settings_api_version` 握手、用户/会话身份校验、Host incarnation 围栏与载荷上界都照旧。 Windows 设置客户端按用户请求下载可选拼音词库；Host 不访问网络。现行入口、分组及主副位置规则见[设置结构设计记录](windows-settings-ia.md)。

**共享状态模型。** 草稿只持有**值**（已确认基线 + 未提交改动），不持有 schema；schema 属于发问的视图，每次编辑都按该视图的 snapshot 校验，因此「一个草稿、两个视图、两份 schema」是结构性质而不是约定。草稿按**底层配置对象**而非公开 URI 归类：`pinyin` 与 `shuangpin` 两个 URI 指向同一个 `PinyinEngineConfig`（实测：两者返回**同一棵 43 键值树**，但 schema 视图分别为 41 与 43 个选项），因此按 URI 分草稿会产生两份同值副本，保存较旧的一份会回退另一份。草稿只保存**未提交的改动**并对照已确认基线，于是「只提交改动」「无变更不发请求」「重连不覆盖草稿」「部分成功保留未应用的改动」都是结构性质而不是补丁式守卫；视图 schema 未描述的选项不可编辑，所以任一视图都不会写入自己看不到的字段（例如 `CloudPinyin*`、`FirstRun`）。按键列表按 Host 实际下发的形态处理：带序号映射（或空标量），顺序即语义（`ChooseCharFromPhrase` 的第 N 个绑定选择第 N 个字），重复只报告不重写；无法解析的既有绑定保留原文（**opaque**）而不是变成空绑定，否则编辑相邻项就会把它删掉。

**写结果的不确定性。** 只读失败就是失败；写不同：一旦请求帧开始下发，Host 就可能已经应用，因此丢回复、截断、断连、超时或调用方在该点之后取消都返回 `Indeterminate` 并标记「可能已应用」，绝不表示「没有写入」。帧未开始前的失败是确定的 `Unreachable`；连接阶段超时（对端无人监听）报告「无 Host」而不是「Host 慢」。不自动重放：调用方重读后对账。

**客户端已到表现层。** `FusionSettings.App` 是 WinUI 3 应用：左侧固定导航（输入方式 · 按键 · 候选与输入 · 词库管理 · 关于与诊断），右侧一个可读宽度的内容列，底部一条保存栏始终显示未保存状态与上一次保存结果。控件由 Host 的 type 字符串在**一处**决定（`OptionRows`），选项的中文名称、分组、位置与**枚举值的显示文本**由一张呈现表决定；类型、默认值、上下界与枚举存储值全部来自 Host，界面不复制 schema。编辑按「一个底层配置一个草稿」进行，切换页面不丢修改，因为草稿不在页面里。

**选项的中文展示（2026-10-23，实现 fusion-windows PR #45，head `031f1ba`，已合并为 `main` `c369bc2`）。** 呈现表（`PresentationMap`）原本只决定「哪个选项在哪一页、哪一组、叫什么」；枚举值一律沿用 Host 下发的英文名。本轮把值的显示文本也放进同一张表（`Placement.EnumLabels`），并补上两处缺口：拼音页与全局页的行**从来没有把值映射传给行构造器**（只有候选窗呈现页传了），所以映射写了也不生效；以及**键必须是 Host 存储的字符串，而不是 C++ 标识符**——用 `FCITX_CONFIG_ENUM_NAME_WITH_I18N` 声明的枚举，`Enum/n` 与写盘值都是该枚举的**显示名**（`PreeditMode` 存的是 `Composing pinyin`，不是 `ComposingPinyin`），按标识符作键会编译通过、计数正确，界面上却永远是英文。分组：候选与输入页新增 英文候选与混输（显示英文候选、混输候选自动加空格）与 辅助筛选（辅助筛选方式：关闭／笔画／墨奇），按键页的 辅助筛选 只放 辅助筛选触发键——触发键仍只有这一处，候选页的说明指向它而不复制按键；**没有**新增「启用混输」开关，`SpellEnabled` 仍是英文候选的唯一入口，`MixedAutoSpacing` 的说明限定在候选自身的合成字符串。配置字段、存储值、默认值与保存路径不变，中文只出现在显示层。校验：设置检查 821 项（隔离 Host + 一次性 profile）逐条比对每个已映射枚举的键集与 Host 实际发布的值，并保存 墨奇／关闭／笔画 与混输空格后回读；运行中的窗口经 UI Automation 读取（本机桌面截图取到的是锁屏画面，**未做像素级目视**）。

**拼音词库管理（2026-10-24，实现 fusion-windows PR #46，head `b8a81aa`，已合并为 `main` `55b58bb`）。** 词库不是 Fusion 的新概念：拼音引擎本来就按 `StandardPaths::PkgData` 的搜索顺序读 `pinyin/dictionaries/*.dict`（用户根优先），"停用"就是存在 `<文件>.dict.disable` 标记，而重载由 addon 的 `loadExtraDict()` 完成——它正是 `PinyinEngine::setSubConfig("dictmanager", …)` 唯一做的事。因此这一层只提供窗口的入口与文件操作，不引入第二份清单：列表就是 `locate()` 的结果（用户根优先、同名取一个），启用状态就是那个标记，每次变更的回复都带回变更后的列表；同名以独立的 `Exists` 状态拒绝，覆盖要调用方显式确认。**导入的校验看的是解析结果，不是解析返回值**：文件先读进 `libime::PinyinDictionary`（文本按 `汉字 拼音 [权重]` 解析后转成二进制，`.dict` 直接加载以证明可读），输入流必须打开成功、读完没有 `bad()`，并且解析结果至少含一个词条（`trie(0)` 非空）。libime 跳过它读不懂的行且不报告，空文件、普通文本或全部无效的行都会「成功」解析成一棵空 trie，覆盖掉用户已有的词库；无有效词条以 `Invalid` 拒绝、正式词库一个字节不动。有效行与无效行混在一起照旧接受——那是 libime 自己的容错，不在这里升级成新的格式政策，也不另写文本解析器。**暂存文件独占创建**，名字是 `fusion-import-<pid>-<tick>-<n>.tmp`：引擎的发现过滤器是 `*.dict`，半成品不得带这个扩展名；此前的 `.<名称>.import.dict` 本身是合法词库名，导入会覆盖同名词库、失败还会把它删掉。只有本次创建的文件会被清理，不引入通用事务或回滚框架。**名称在两条边界上各自的身份不能混**：协议与列表一律 UTF-8，文件系统一律宽字符，落盘经 `path_from_utf8`、回报经 `wide_to_utf8`（复用既有转换，不新增编码层）；把 UTF-8 名直接拼进 `std::filesystem::path` 会按 ANSI 代码页解释那串字节，中文名称因此指向一个并不存在的文件。**组合保护与落位是同一次回调**：耗时的读取与转换在事件循环之外完成，最终的组合检查、文件落位或标记变更、引擎重载一起放进同一个 `invoke_settings` 回调，按键不可能插在「已改盘」与「已重载」之间；此刻有活跃组合就以 `Busy` 拒绝，磁盘与标记都还是原样。文件已落位（或标记已改）而重载失败返回 `Indeterminate` 并写明「文件已写入、引擎未重载」；该回调的超时同样按 `Indeterminate` 而不是 `Timeout` 报告，因为它确实可能已经动过盘——不新增设置请求队列或待应用状态，也不自动重发设置请求。**文件操作的失败不吞**：删除和覆盖 `.dict` 共用短时重试，最多用设置请求时限的一半，每 10 毫秒重试已实测的文件占用错误。删除遇到共享冲突超过时限时恢复原有启用状态并返回 `Busy`；覆盖遇到拒绝访问超过时限或遇到其他错误时返回带 Windows 错误说明的 `Error`，保留原有词库及启用状态。词库确认删掉之后才删标记，标记残留就返回 `Indeterminate` 并说明残留；启用就是删标记，删不掉如实返回 `Error`；写入停用标记后检查关闭结果。**重载**走 addon 实例的 `setSubConfig("dictmanager")`——官方 Qt 词库管理器关闭时走的同一调用；Windows 运行时没有 D-Bus，但拼音 addon 的实例就是 `PinyinEngine` 本身（`pinyinenginefactory.cpp` 的 `create()` 返回它），所以这条路径既不需要 Qt 界面也不需要 D-Bus。**协议**：`settings_api_version` 2 → 3，新增五个附加消息（`0x19`–`0x22`）；传输层的 `max_message_type` 必须同步上移，否则帧被判为无效数据（客户端表现为超时）。**`.scel`（[R85](windows-stage6-plan.md#r85)）**：设置程序在单独进程中运行随包的上游转换器 `scel2org5`，得到文本后走同一条文本导入路径；Host、协议和 settings API 不变，Host 仍拒绝直接提交的 `.scel`。设置窗口的词库页每次重建都新建自己的状态行与列表容器——`SettingsPageBase.Refresh()` 会重新调用 `BuildContent()` 并替换 `Content`，跨重建复用的控件会被挂到第二个面板上，窗口底部的**重新加载**因此在词库页崩溃。

**候选窗呈现（第四个 URI，2026-10-22，D088；实现 fusion-windows PR #33，记录 fusion-controller PR #56）。** 候选排列方向由 `fcitx://config/candidate-presentation` 承载：一个 Fusion 自有的 Fcitx `FCITX_CONFIGURATION`（`CandidatePresentationConfig`），当前有 `CandidateLayout`（Horizontal/Vertical/AutoScroll 三个**偏好**值）、`FontFamily`、`FontSize`（磅，6–48，默认 11）三项。注意 `AutoScroll` 只是这个偏好枚举的第三个值，**不是** `CandidateLayout`（后者镜像 `fcitx::CandidateLayoutHint`，引擎没有「滚动」这种提示，见下段）。它沿用既有 `GetConfig`/`SetConfig` 消息与 `dumpDescription`/`safeSave` 语义，存储在 Fcitx 自己的每用户配置目录（实测 `…\Fcitx5\config\fcitx5\conf\candidate-presentation.conf`，与 `pinyin.conf`、`punctuation.conf` 同级），因此**不是第二套配置系统**，只是既有配置体系里多一个配置；Host 拥有该值并独占读写，WinUI 只经 Host 编辑，候选渲染器消费它。之所以自建而不复用上游：上游唯一的对应选项 `verticalCandidateList` 属于 classicui 附加组件（`classicui.h:129`，存 `conf/classicui.conf`，由该组件自己的 `reloadConfig()` 读取），本 runtime 既不构建也不加载它，`GlobalConfig` 与已发布附加组件均无布局选项——复用其键等于加载 Linux classic UI（明确排除）或存一个没人读的值，故新配置用自己的命名空间、不碰 classicui 的。**优先级**：存储值是**默认**，引擎 `CandidateLayoutHint` 指明方向时以引擎为准（classicui 自身规则 `inputwindow.cpp:598-603`、`938-943`，逐字采纳），因此剪贴板/Unicode/输入法选择等语义提示照旧生效，任何存储值都不会静默覆盖它们；默认纵向，即选项出现前的表现，因此从未设置过的用户升级后看不到变化（这与 classicui 默认横向不同，是有意为之：保持既有行为优先于照抄上游默认值）。`CandidatePage::layout` 因此携带**生效**布局而非 hint 的逐字拷贝。**生效时机**：保存后在下一次候选页投影（下一次组合更新，或新开的弹窗）生效；`CandidateView::show()` 每次投影都重算几何，已显示的页不会追溯改变。**保存失败**：Host 先写盘、成功后才把同一份值发布到正式配置对象并据此更新有效布局，因此写盘被拒时如实返回失败，而配置读回、文件内容与有效布局三者都保持原样——重复提交同一次修改是一次真正的重试，不会被「无变更」分支当成已保存。这也是为什么渲染器不需要知道偏好：`CandidatePage::layout` 已经是生效值。

**候选窗几何、字体与全文查看（R39，2026-10-22，实现 fusion-windows PR #36，head `ff3bd8f`（含 #35 合入 `6dbdf1b`），记录 fusion-controller PR #59）。** 弹窗的几何仍由 `candidate_layout.hpp` 一处决定，但度量不再来自固定常量，而来自**字体在目标显示器上的真实文字高度**与 DPI（`layout_metrics_for`）：每个候选槽不小于它要画的文字，行高、边距、翻页区在 96 dpi 下与改动前同比例，DPI 只在这一处乘一次。横排此前把槽上下各内缩一个行边距，24px 的行里只有约 12px 可画约 20px 的文字，窗口高度也按行推算而不是按文字——这就是「横排候选显示不完整、窗口高度与文字不匹配」的成因；竖排用的是整行，所以一直正常，只有一半的方向被检查过。**长候选**：一个槽最宽占工作区按本页候选数分摊的份额，超出画省略号并把该槽标记为 clipped（R42 之后这个上限还多了一条：候选文字最多八个汉字，见下面 R42 段）；**上屏始终是引擎给出的完整字符串**，显示层的截断不改变候选身份、顺序、编号或选中。完整内容由第二个 `WS_EX_NOACTIVATE|WS_EX_TRANSPARENT` 的弹窗给出，鼠标指向或键盘高亮该槽时出现，按工作区宽度分行、放不下才在末尾再省略，永不抢焦点、不改选择、不构成第二份候选列表——它只是渲染本页已有的 `slot_full_text`。**位置与度量**：详情弹窗由 `place_fulltext_tip` 定位——在工作区内按 下方→上方→右→左 依次取能容纳整块的最大不重叠区间，并在这个区间的实际宽度内折行；没有可用区间时返回**空矩形**（什么都不显示），而不是落进面板上方那块最大的地方，因此「不遮挡候选面板」没有例外分支（旧回退把弹窗钉在 `work.top`，会与面板重叠）。**度量必须用画它的那个宽度**：`update_tip` 先按请求宽度算一次折行高度，`place_fulltext_tip` 之后常常把窗口收窄，而只更新了可见高度——滚动范围仍是按未收窄的文本算的，于是最后一行永远滚不到。现在改为「放置→按放置后的内容宽度重新折行→再算可见高度、滚动上限与绘制区」的收敛循环（最多 3 轮），四个数出自同一个宽度，且把该宽度经 `tip_wrap_width()` 暴露出来，检查可以用自己的字体独立复算同一段文本的高度并与之比较。收到 `WM_DPICHANGED` 时以记录的锚点重新度量和定位，而不是把旧几何再缩放一次（那会把边距缩放两遍、字号留在旧尺寸）。**字体**：字号以**磅**存储，由渲染器按 DPI 换算为像素，因此同一设置在不同缩放比例的屏幕上保持相同物理大小；字体名不存在时由 GDI 替换、缺字由系统字体链接补齐，渲染器只在 `CreateFontW` 完全失败时退回默认 GUI 字体；设置页的**恢复默认字体**写回 schema 默认并重建该页，使 `FontFamily`/`FontSize` 两个编辑器即时显示重置值（此前只刷新预览，编辑器停在旧值）。**传递**：字体随 `CandidatePage::font` 走既有投影（与 `layout` 同一条路），不需要第二个存储、查询通道或重连就能在下一页生效；页面载荷因此变长，`protocol_version` 4 → 5。版本号是**兼容常量**而不是提示：Host 与设置客户端都逐字校验，因此 C# 侧 `WireLimits.ProtocolVersion` 必须与 C++ 的同名常量一起改（本次就是漏了这一处，修复前新旧配对会在握手阶段被拒绝，设置窗口什么都读不到）；新旧配对按既有规则明确失败，而不是靠放宽校验蒙混。**尺寸预算**：横排、竖排、辅助行与翻页区共用同一份预算——横排把「工作区 − 边距 − 翻页区 − 间隔」按候选数均分后逐格封顶，间隔只画在两者之间（旧实现在最后一格后也多算一个间隔，预留的箭头因此可能落在面板外 2px）；**竖排始终一列**：单列装不下时不是续到第二列，而是通过一个有界的可视窗口（`first_row`/`visible_rows`/`total_rows`）呈现——窗口按「预算能放几整行」取行数（至少一行），并把键盘高亮的那一行留在窗口内：列表比窗口长时，高亮行落在窗口底部，之前若干行作为上下文一起显示；窗口之外的行保留自己的序号但矩形为空，因此既不绘制也不参与命中测试；候选区内侧上/下边画一条 `COLOR_BTNSHADOW` 细条，表示那一侧还有行未显示。第二列会改变引擎 `PageSize` 定义的阅读顺序（一次一页、自上而下），所以这里不改写它：不丢候选、不缩字号、保持 `PageSize`/顺序/身份/选中/上屏语义，也不用第二列把问题藏到屏幕外（48 pt、10 个候选在 800×600 工作区下正是这种情形）；辅助行同样被宽度预算截断，不再把面板撑宽。**全文查看**：详情框高度受工作区限制，超出时**滚动**，不把放不下的部分省略掉——文本只排一次、以视口原点移动，滚轮把最后一行带进可见区，滚动条显示位置；**指针可以从候选一路走进全文框**——离开面板或离开弹窗都只是**装上**一个 150 ms 的一次性定时器（`WM_TIMER`），进入任一窗口即取消；指针停在两者之间的空隙里时最多续期 6 次，所以「在路上」的那一小段时间不会关掉框，而「停在空隙里不动」也不会留下一个过期的框；回到候选区则由面板自己的 `WM_MOUSEMOVE` 决定该显示什么，页面刷新、`hide()`、`destroy()` 都清掉待关闭状态，不存在延迟关闭与刷新竞态。框始终不抢焦点、不改选择，复用的仍是既有的两个窗口与其生命周期，没有引入通用覆盖层框架；可滚动时窗口不再整体穿透（滚轮需要落点）但仍不激活、忽略点击，而放得下的文本保持 `WS_EX_TRANSPARENT`，不会挡住任何一次候选点击。**DPI 实测**：本轮隔离检查在 per-monitor-aware 上下文下测得「窗口 DPI = 测量 DPI = **168**、行高 35」（较早一轮同一检查记录为 144 dpi、行高 30——本机的缩放设置在这两轮之间变了，所以这里按轮次标注实际读数，不写成某台机器的固定属性），非感知上下文下按 96 绘制并由系统位图缩放——「不同缩放屏幕上物理尺寸一致」是**按点值在目标 DPI 换算**的结果，未在真实双屏上目视验收。**未覆盖**：真实双屏／混合 DPI 的目视检查未执行（`WM_DPICHANGED` 只有单元级验证，几何只在隔离进程按参数化 DPI 检查），任何应用内的 TSF 路径未验证；隔离级验证已在 native 88/88（Release，`ff3bd8f`：Debug 上一轮在 `00622f0` 通过）、真实窗口几何检查（「候选→空隙→全文框→滚轮→离开」整条连续路径、按放置宽度独立复算折行高度、可滚动框与面板不重叠、短工作区仍是单列且高亮行仍在窗口内，并有三项反证：恢复立即关闭、单次度量、恢复第二列各自会失败）和 settings 622 项（457 项不需要 Host，另 8 项验证有序重启后的持久化）中通过；同一套 622 项还跑在最终包里的 Host 上，最终包里的设置客户端也用 UI 自动化驱动过一次（窗口「Fusion 设置」四个页面、一次编辑、保存，一次性 profile 里 `pinyin.conf` 改变）。待所有者在真实应用中验收；要安装的包为 `fusion-0.0.0-winui3+ff3bd8f.zip`。

**候选窗自动卷轴（R40，2026-10-22，实现 fusion-windows PR #37，记录见本 PR）。** 第三种排列：新的一轮候选先显示**一行**，用户按过第一个「下一页」之后才展开；展开后每行候选数**取引擎自己的 `PageSize`**，一页就是一行，当前工作区能完整显示几行就是几行（最多五行，不缩字号）。**职责划分**：候选的生成、排序、身份、每页候选数、翻页按键、游标与最终上选全在引擎侧；Windows 只决定「同时显示几页」和「放在哪儿」。Host 用 `CommonCandidateList` 的 `pageSize()/currentPage()/totalPages()/usedNextBefore()` 和 `CandidateList::toBulk()` 的 `candidateFromAll()`/`totalSize()` **读一个有界窗口**（一次投影内完成，不遍历全部候选、不来回翻页采集、不缓存快照），并把这几个数字随页面一起投影出去（`arrangement`/`page_size`/`current_page`/`window_first_page`/`total_pages`）。**窗口是引擎状态的纯函数**（`plan_scroll_window`）：尚未翻页或回到第一页 → 一行；否则取「包含当前页的那一屏」，第一行之后开始，因此已经翻过的那一行不重复出现，剩余只够一行时仍是一行。**「高亮行」就是引擎当前页**：翻页键照旧交给引擎，引擎换页、页面跟着换行，在最后一行再按「下一页」时跳到下一屏第一行，按「上一页」对称回到上一屏最后一行。**保列**：pinned Pinyin 给候选列表设的是 `CursorPositionAfterPaging::ResetToFirst`（`pinyin.cpp:562`、`1677`），那是 classic UI 的约定；本排列的确认行为是「保持所在列、目标行更短则夹到最后一项」，因此在该排列生效时把列表自己的策略设为官方枚举的 `SameAsLast`（`CommonCandidateList::setCursorPositionAfterPaging`，公开接口）——引擎仍拥有游标，`fixCursorAfterPaging` 本来就实现「同一序号，页更短时取最后一项」。配置的翻页键与弹窗里的箭头走的是同一个 `setPage`，所以两条路径都是这个行为，没有第二套匹配器。**有效行数**：一屏能放几行由弹窗决定（`CandidatePanelLayout::row_capacity`，用它放置行的同一套度量算出，含预编辑行与翻页条），随每一次按键以 `BackendStimulus::window_rows` 送给 Host（协议 6 → 7），Host 按这个数分组——短屏显示三行就按三行翻页，因此「可见的最后一行」与「这一屏的最后一行」是同一件事，不会滑成重叠窗口；工作区、DPI 或字号变化后下一次投影按新容量重新分组。**数字键**只作用于当前行，因为引擎的标签是**页内**的：投影只给当前页的候选带标签，其它行不带。**鼠标**可以选任意可见行：这类格子可能属于引擎没停的那一页，页内下标并不存在，因此用引擎自己的**全局下标**（`toBulk()` 解析，`SelectCandidateGlobal`），选中仍走同一个 `CandidateWord::select`，不翻页、不改引擎的当前页与 `usedNextBefore`；没有分页信息的列表退回页内下标。**布局**：`candidate_layout.hpp` 的网格分支，列数 = 引擎 `PageSize`；**每列一宽**（该列在本窗口所有行里最宽的那一格，再受预算与「八个汉字」上限约束，R42 改的正是这一处，此前是整窗一个格宽），翻页箭头在网格上方的窄条，格子单行、超宽省略，全文复用 R39 的详情框与滚动。**受限读取与回退**：窗口只在**连续**且**包含引擎当前页的全部候选**时才发布——字节预算不够、`candidateFromAll` 拒绝某个下标、或不是可分页列表时，投影回到普通当前页（entry 对 entry 与普通投影一致，沿用其既有限制与 `truncated` 语义），不会发布缺少当前行的残缺网格；正常最后一页候选不足不算失败，窗口按列表真实总数收尾。**失效**：窗口由每一次投影重新计算，新输入／部分上选／过滤／换方案都会产生新列表（`usedNextBefore` 归零）而回到一行；连接或 context 变化由既有围栏丢弃旧页。**优先级不变**：引擎给了 `CandidateLayoutHint` 时仍然优先。**协议关系**：Scroll 要求 `current_page < total_pages`、`window_first_page ≤ current_page`、当前页落在 entries 实际覆盖的区间内、entries 不超过列表末页；Page 形状不得携带任何分页字段；长度与上界先于乘法检查。**验证与欠账**：真实 pinned 引擎（Pinyin／双拼）跑通「一行 → 首翻展开 → 逐行 → 跨屏 → 选中另一行的候选」、保列（列 1／3 跨页不变）、短末页夹取；真实弹窗验证列对齐、短尾行、短工作区减行与容量一致、全文框；投影层用可控列表验证字节不足、bulk 拒绝、非分页列表三种回退与短末页。**未执行**：任何应用内 TSF 验收（需授权安装）、真实多屏／混合 DPI 目视。
**候选窗几何一致性、系统字体列表与方向键（R41，2026-10-23，实现 fusion-windows PR #39，堆叠于 #38）。** 三条要求，一条几何、一个字体来源、一个游标。**唯一几何**：槽位曾按 `measure(text)` 定宽，绘制却从那块矩形再右移 2px，于是「量着放得下」的候选被画成省略号，而按槽宽算出的 `clipped` 说它放得下（全文框因此不出现），横排每一格都受影响。现在只有一个内缩：`LayoutMetrics::item_inset`（DPI 只乘一次）——槽宽 = 文本 + 2×内缩，`CandidatePanelLayout::text_rect()` = 槽减去内缩，绘制**只**往这块矩形里画、自身不持有任何偏移，`clipped` 用同一内宽判定，备注只在正文完整时才画。命中测试、候选身份、`PageSize`、顺序与完整上屏字符串不变；短屏减行、工作区边界、字体缩放与全文滚动沿用 R39。**字体来源**：`候选字体` 从纯文本框改为**本会话已安装字体族的可搜索列表**，取自 GDI 自己的枚举（`EnumFontFamiliesExW`）——弹窗正是用 GDI（`CreateFontW` + `DrawTextW`）绘制，所以列出的名字就是它能创建的名字；注册表的 Fonts 键列的是"注册"，不是集合实际能加载的面，因此不用它。每个族一行（`@` 开头的竖排别名丢弃）、按忽略大小写再按序数排序、输入即按子串过滤；值仍是自由文本，打开窗口**不擅自替换**：系统没有的族保留配置中的名字，并在行内说明 Windows 会回退。`FontFamily`/`FontSize`、schema、预览与「恢复默认字体」都是既有实现，没有新存储、没有打包字体。**游标**：自动卷轴里未加修饰的 `Left`/`Right` 改为移动**引擎自己的候选游标**（`CursorPrev`/`CursorNext` 刺激 → Host 侧 `toCursorMovable()`，不维护第二份高亮或第二份列表），`Space` 照旧上选引擎高亮项。`CommonCandidateList::moveCursor` 两端**会环绕**，所以边界由 Host 在调用前用引擎自己的数字判定并**拒绝**越界的一步——这个拒绝同时就是"把键交还引擎"的机制，拼音串的光标因此仍可移动。TSF 只在「显示中、排列为自动卷轴、有高亮项且该步不越界」时接管该键；竖排与横排**不接管**，语义完全不变。新增两个刺激类型，因此 `protocol_version` 7 → 8，C++ 与 C# 两个字面量一起改。

**候选窗自适应列宽与八个汉字上限（R42，2026-10-23，实现 fusion-windows PR #42，head `bf74f1d`）。** 所有者在已安装的
`0.0.0-winui3+3325514` 上按 自动卷轴 使用时报：一页里有一个长候选（`苍茫的填鸭式我的爱`）和若干单字（`藏` `仓` `舱`），
**每个格子都按最长的那个画**，四个单字各占九字候选的宽度，面板比内容宽出许多，而长候选本身也没有被省略。原因是一句
设计意图而非缺功能：网格分支取「窗口内最宽的文本」作为**全窗唯一格宽**，而横排早已是逐格自适应；同一轮里「太长」的
规则又只是工作区份额，于是长候选把面板撑宽而不是被截断。**决定（所有者 2026-10-23）**：（1）网格改为**逐列**自适应——
每列宽度取该列在**当前滚动窗口全部 `entries`**（不只是屏上显示的那几行）里最宽的一格，因此高亮在行间移动时网格形状
不变；列仍跨行对齐，因为每格放在自己列的左边界，放置仍是纯下标算术，命中测试、行列导航、编号、选中与上屏文本一律不变；
工作区给每列的那份份额仍是上限，所以面板仍按构造落在屏幕内。（2）横排与网格共用**一个「太长」上限**：一格最多显示
**八个汉字**的候选文字（用布局自己的 `measure` 量 `"中" × 8`，字体就是候选字体），`"1. "` 这类编号和格子内缩是**加在**
这八个字之上、不是从里面扣掉；超出则该格画省略号、`clipped` 按它真正被绘制的宽度判定（`text_rect()`），完整文字仍由
既有的详情框给出（悬停或键盘高亮，永不覆盖面板）；工作区预算仍叠加其上，两者取更小者。**逐格**：每格**被画出的宽度**与 `clipped` 取它**自己的**、按其自身编号调整过的上限——`min(列宽, 八汉字 + 该格自己的编号 + 内缩)`——而不是列宽，因为只有引擎当前页的那些条目带编号：拿列宽当格宽会把它没有的编号额度送给另一行上不带编号的格子，让第九个汉字挤进来（评审对 #42 的 P2，复现为 270 px 文本矩形对 240 px 上限）。列宽因此只是对齐网格：列左边界、列宽、面板宽度、命中测试、编号、选中与上屏文本都不变。（3）**竖排本轮不改**：它依旧
把单列放宽到能容纳最宽候选（上限是工作区），只有文字比整个预算还宽时才省略——作为观察记录，不作为本轮缺陷。
**验证**：真实弹窗上 30（所有者的那一页，用测试自己的度量：一列被上限截住、四列单字宽、每行的格子共用列左边界而宽度各按自身编号上限、`width == 2 × side_margin + Σ 列宽 + 4 × gap`）、31（正好八个整格、九个在同一宽度上省略、十二个加编号 = 上限 + 编号 +
内缩；真实弹窗上被截格的 `text_rect` 等于测试自己 GDI 量出的八个汉字，且详情框内容高度等于按放置宽度独立重排全文的
高度）、32（窄工作区预算仍然优先）、33（同一列里既有引擎当前页上带编号的九字候选、又有另一行上不带编号的九字候选：两者都省略，不带编号的那格正好是上限宽、其文本矩形正好是八个汉字——先用测试自己的算术、再在真实弹窗上用其自身 GDI 量一遍——两者都从列左边界开始，列宽仍取带编号那格，不带编号的八字候选不省略）；25/27 由「整窗一个格宽」的断言改为逐列对齐与逐格宽度。**反证**：同一份检查文件在 `6b40805` 的布局上失败 **25** 项（30 的列宽与面板宽度、31 的全部上限断言，含弹窗的 `text_rect`）；在 `711bd48`——这次修复所纠正的那个提交——失败 **17** 项，其中决定性的是不带编号的九字格为 `上限 + 编号` 宽（1689/1690）且在真实弹窗上**不被省略**（1723/1727）。Release 90/90（2 项按自身设计
跳过）、Debug 79/79（`FUSION_WITH_FCITX5=OFF`，`candidate_window_layout` 在 Debug 亦通过）、settings 540 项。
**未执行**：任何应用内 TSF 检查；这套几何的所有者目视验收（本轮的四步清单在计划 R42 行与 PR 里）。

**共用中文运行时：墨奇辅助筛选与中英混输（R43，2026-10-23，实现 fusion-windows PR #43，head `30e744e`；混输槽位修正见本段末，PR #44，head `7c076e7`）。** Windows 此前在官方
`61474bd` 上运行 fcitx5-chinese-addons，因此既没有墨奇辅助筛选、也没有中英混输，而 Android 早已在所有者维护的 fork 上——两个产品
因此各有一套中文引擎。本轮把 Windows 的钉点移到 `choicky/fcitx5-chinese-addons` 的 `a04bcd4`——该 fork `fusion` 分支的 tip，同时包含 Android **发布**流程钉住的
`0d0102b`（落后 67 个提交）与其 test-APK 流程跟随的 `feature/moqi-filter` tip `21eecda`（落后 65 个）：同一功能线、领先一代，而不是同一个提交（该钉点随后随混输槽位修正前移到 `2145c4b`，见本段末）——
Fcitx 核心 `a7f2528` 与 LibIME `171edcf` **保持官方钉点不动**：不为与 Android 一致而降级，也不顺带升级。**一套实现，不是两套**：
墨奇反查码表、混输的分段/排序/候选（`im/pinyin/mixed/*`）与英文词库都在这一处，Windows 不另写一份算法、不做第二套过滤。
**MSVC 适配**只剩两处——拼音历史文件打开失败时的有效性保护，以及 `loadDict` 收 `std::filesystem::path`（窄字符串路径在
Windows 上会丢非 ASCII）；其余历史片段（含两处 EOF 空行）删除。**资源**：墨奇码表由 addon 自己在 configure 期按
`modules/pinyinhelper/moqima-gb18030.cmake` 的 URL 与 SHA-256 取，构建脚本用与语言模型/词典同一条规则（缓存 + 哈希，失配重下）
取到并交给 configure，因此构建不依赖 raw.githubusercontent 可达、包里的码表就是固定的那张；那份 pin 文件的 URL 里带
`${MOQI_TABLE_COMMIT}`，脚本现在从同样三行读出提交、URL 与哈希并展开变量，展开后仍含 `${` 就报错而不是发请求（旧版本原样传下去，
只被暖缓存掩盖）；英文词库随源码提交
（`im/pinyin/english_lexicon.tsv`，configure 期对 `data-licenses/english/manifest.json` 校验）。两者都进包
（`data/fcitx5/pinyin/english_lexicon.tsv`、`data/fcitx5/pinyinhelper/moqima_gb18030.txt`），安装与日常输入都不再联网取文件。
**Windows 检出**：addon 按 SHA-256 校验自己提交的资源，而 `core.autocrlf=true` 的 git 检出会把文本改成 CRLF 使校验失败（哈希并
没有被改），所以构建脚本在克隆内先固定按提交字节检出（`core.autocrlf=false`、`core.eol=lf`）再打补丁。**配置语义不变**：
`AuxiliaryFilter` 默认仍是 Stroke，选 MoQi 才启用墨奇；`SpellEnabled`（默认 true）仍是英文候选的唯一开关，**没有**「启用混输」
总开关；`MixedAutoSpacing` 默认 false；既有用户值不被覆盖。**验证**：真实引擎上的两项新检查——`mixed_runtime`（`hello` 得到
词库里的英文候选并上屏、混输候选并列其后；`nihao` 仍以 你好 为首并上屏；辅助筛选触发键默认仍进 Stroke；**真正的混输**：
`woxiangmaiiphone` 的第一候选即 `我想买iPhone` 并原样上屏，双拼（自然码）`woiphone` 的 `我iPhone` 同样在首屏、选中后整串上屏
——各条都按候选文本定位、要求进首屏但不要求排第一，也不以「出现拉丁字符」代替断言）与 `moqi_filter`
（一次性 `%TEMP%` profile 里写 `AuxiliaryFilter=MoQi`：`hao` + 触发键 → `[MoQi Filtering]`，码 `nz` 只剩 好 并上屏；随后
`SpellEnabled=False` 时 `hello` 没有英文候选而 `nihao` 不受影响）。Release 92/92（2 项按自身设计跳过）、settings 540 项。构建脚本
自身也跑到 `Native runtime ready`、退出码 0（码表缓存清空时按展开后的 URL 下载并得到钉住的哈希，暖缓存时直接复用）；装配段曾用缺
`-ChildPath` 的 `Join-Path` 让 PowerShell 等待控制台输入而停住，已修。**后续修正（2026-10-23，`fcitx5-chinese-addons` PR #14，钉点 `2145c4b`）**：所有者报的自然码 `woxdmliphone`（预编辑 `wo xd ml ip ho ne`）首屏只有纯中文，`我想买iPhone` 在 **第 127 位**——不是没生成，而是放置规则只承认「raw 开头」的 Canonical 英文词（`openaimoxing` → [OpenAI][模型]），而自然码里偶数长度的英文尾部本来就等于一串合法双字母码（`ip ho ne` 强解成 蠢货呢），于是整条 raw 的中文读法把它挡在后面。该判定改为与位置无关：唯一一个 Canonical/CustomPhrase 英文弧、其余全是中文、弧无缝覆盖整条 raw，开头/结尾/中间同属一类；实测 `woxdmliphone` 127 → **1**、`woiphone` 111（第 16 页）→ **1**、全拼 `woxiangmaiiphone` 0 → 0。槽位仍是每输入一个、中文首候选仍在第 0 位、`Exact` 词仍走规则 (d)、Completion/Correction 仍不进入该类。**「能翻页找到」曾被当成可用**：本段原先把第 16 页写成放置策略的必然，那只是找得到，不是能用。**未执行**：任何应用内 TSF 检查；这套候选与墨奇行为的应用内验收。



**编辑/保存/恢复的边界。** 一次编辑只写它所属的那个配置：行的 setter 绑定在页面渲染的 target 上，所以全局控件不可能落到拼音草稿。保存时，共享草稿按「哪个视图的 schema 描述该字段」拆成两部分，分别通过允许它的 URI 提交——Host 会用该 URI 的 schema 校验提交的字段，Shuangpin 专属字段走拼音 URI 会被拒绝。成功写入按**已发送的路径**确认，而不是比较值：空列表以空 map 写入、以空标量读回，两者相等性永远不成立。写入结果不确定时不重放，而是重读并按重读结果确认：已生效的编辑消失，未确认的保留；重读失败则如实报告失败。输入方式列表遵循同一条规则，但区分「用户是否真的改过」：重读成为新基线；列表在重读前**有未提交改动**时保留用户请求的顺序，请求的顺序只在重读显示它已生效时才消失，因此「没生效」不会被写成「已保存」；列表在重读前**没有改动**时不是用户意图，直接采纳 Host 的顺序——否则缓存顺序会被当成一次本地修改，下一次保存就会提交没人要求过的倒序。同一时刻只允许一个操作，运行期间页面只读，因此请求发出后不会再有编辑被覆盖；关闭窗口与保存互斥——保存进行中拒绝关闭并说明原因，其余情况在判断「有没有未保存修改」之前先提交聚焦控件，只弹一次对话框。启动失败与连接丢失各有一个显式动作：**重试连接**在两种情况下都可用，有草稿时保留草稿、没有草稿时才创建，**重新加载**在丢弃未保存修改前先询问。连接状态与「是否已加载」是两个独立事实，所以一次成功的加载之后掉线仍然能看到重试。

**保存与组合的边界（2026-10-23，实现 fusion-windows PR #38）。** 保存不再要求用户先结束输入，但只对**真的能安全应用**的部分放开。`candidate-presentation` 与 `global` 在组合进行中照常写盘并发布：前者只在**下一次投影**被读取，屏幕上的面板不改几何也不改内容，在途点击仍按已显示页的身份与下标命中（`begin_candidate_action` 的围栏与 entry 上界）；后者的 `reloadConfig()` 不 reset 任何输入上下文，拼音引擎也不监听 `GlobalConfigReloadedEvent`。`fcitx://config/inputmethod/*` 与输入方式列表则**被拒绝**并返回 `Busy`，理由是官方写入路径**本身**会结束组合（`setConfigForInputMethod` 走 `PinyinEngine::setConfig` → `populateConfig`，后者每次安装新的 `ShuangpinProfile`，libime 的 `PinyinIME` 因此发出 `optionChanged`，而 `PinyinContext` 把该信号接到 `clear()`，见 `libime/pinyin/pinyincontext.cpp:432`；列表走 `setGroup`，`CurrentGroupChanged` 让每个上下文重新解析输入法并使正在组合的引擎 `deactivate` → `reset`），回复里写明 **Nothing was written**，因此重试是安全的。**是否"正在组合"只问两件事**：任何上下文是否留有前后端预编辑，以及 Host 是否还欠前端未结算的有序工作；候选面板本身不再算组合（预告面板、提交后残留的列表都不会让保存无限期被拒）。**等待发生在设置窗口，不在 Host**：一次保存收到 `Busy` 后保留草稿、如实显示"尚未保存，等待当前输入结束或 Host 空闲后自动重试"，每 400 ms 只重发上一轮明确返回 `Busy` 的页面（其余失败保留草稿、不自动重发），串行、可取消（停止等待）、有上限；超时、断线、取消、`Indeterminate`、`Invalid` 一律不重试，`Indeterminate` 仍按既有规则重读核对且从不重放；Host incarnation 变化即停止等待。Host 侧不保留任何超出这一次回复的请求，设置线格式仍为 API 版本 2。
**全局写盘顺序**同时修正为「先写临时对象、成功后再发布」：写一个默认构造的 `GlobalConfig`，`safeSave` 成功后才把同一棵值树 load 进正式对象并 `reloadConfig()`，因此写盘被拒时读回值、磁盘与派生状态（热键、预编辑默认值、属性传播策略）三者都不动，同一修改的重试是真正的重试，而不是被「无变更」分支当成已保存。不复制正式对象而新建一个，理由与呈现配置相同：选项自带 owner 指针。

**部署形态（实测决定）。** Windows App SDK 与 .NET 都是 self-contained，因此 ZIP 在目标机器上不需要预装任何运行时，也不需要安装器；代价是包体约 140 MB（`+5e9a902` 实测 140 211 343 B）。客户端放在 `bin\settings\`，因为它自带运行时，与 `bin\` 里的 Host 运行时隔离；托盘与开始菜单快捷方式指向该路径。WinUI 是当前包唯一设置入口，Qt 构建和回退路径已退役。依赖获取与校验方式见 `evidence/settings-winui3-2026-10-21/blocker.md`（nuget.org 公布每个包的 SHA-512，镜像仅作传输，逐包比对）。

**完成度：已实现、已编译、已测试。** 当前**构建、打包、安装与所有者验收**状态统一以 Stage 6 计划设置章节的 *State by level* 表为准——packaged 行与安装器轮次记录包名、大小、SHA-256、manifest 条目数与核验结果，installed 与 owner-accepted 行记录安装与验收——本文不再重复这些随时间变化的状态。已发生的验证事实保留在本文：`e43ccad` 上的词库管理（PR #46 `55b58bb`，六项修复在 `b8a81aa`）已合并、已编译，并在 5700X 上用 `tools/fcitx/build-native.ps1` 依固定版本重建的增强运行时测试过，随后在同一台机器上打包成 ZIP 与单个 EXE；此前「5700X 缺增强运行时与 NSIS 3、无法打包」的阻塞已在该机器解除（连同此前「无 HTTPS 出口」这条错判：GitHub 与 SourceForge 都连得上）。 检查覆盖配置路径、页面渲染/导航/重排，以及保存与恢复行为：一次成功的全局保存（在一次性可写 profile 上）、它在 Host 有序重启后的持久化、无变更保存不重写任何文件、不确定写入的三种核对结果、以及窗口层面的「编辑后直接关闭」「保存进行中关闭」「掉线后重试并保留修改」。它们**不**证明某个翻页绑定能在 TSF 应用里真正翻页，也不证明任何 NV 行会改变产品行为。选项覆盖与各层完成度见 `evidence/settings-winui3-2026-10-21/migration-inventory.md` 与 Stage 6 计划的设置章节。
**端点归一化（2026-10-20，PR #28）。** 所有者首次安装后报告设置窗口空白、提示 Host 不可用。原因是 `FusionSettings.exe` 连接 `\\.\pipe\<sid>-<session>`，而 Host 监听 `\\.\pipe\FusionHost-v1-<sid>-<session>`：客户端把整个 `default_pipe_name_prefix`（设备路径与产品标识一次减掉）都剥掉了，而 Qt 的 `QLocalSocket` 自己会补 `\\.\pipe\`。修正只剥离设备路径、保留完整逻辑名，并拒绝空或畸形端点；Host 管道名、TIP 协议 协议帧格式（当时为 v4）、用户/会话身份校验与 incarnation 围栏均未变，configtool fork 不需要改动。`+1f4b749` 包因此被取代并保留作对照。
安装包交付物形态已定为单个 **EXE**
（不是 MSI，也不是解压后跑脚本的 zip），安装框架未定；签名与分发渠道仍未决（U4 仍 OPEN）。这两项不改变 WP7 日常使用
验收与 U6 决定，也不改变最小托盘的范围（当时无自动重启、无挂起检测、无新的生命周期框架；Host 的检测与带上限的自动重启后来由 [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) 决定，并已于 [0.4.2](windows-stage6-plan.md#r69-package) 在 [fusion-windows PR #89](https://github.com/choicky/fusion-windows/pull/89) 实现）。U1 的"只经 Fcitx 配置文件
选择"与 §25 的"broad product UI"排除条款，仅就这两项被**部分取代**（D085）；官方配置格式、存储位置与用户数据策略不变。
## 23. Decision classification

### ACCEPTED（D072）

- A′：STATE async where possible；EFFECT bounded-sync preferred primary where lawful；fallback/recovery mandatory；
- §6 的 STATE / EFFECT watermark；
- drain-before-PASS where lawful；K 为最小已证实策略，T opportunistic；
- no generic product SendInput / PostMessage replay（唯一的合成键见 §7.4）；no synthetic WM_CHAR/newline as normal PASS；
- FORCE_ASYNC as diagnostic/development capability；
- 公共机制全部保留（§7.5）。

### ACCEPTED（D083，Stage 4 收口）

- 被 pop 的 context-stack 成员的处置与定界（§9）：`OnPopContext` 结束/对账该栈成员对应的当前 Fusion
  semantic incarnation，不销毁 DocumentMgr、不 teardown 其他 context，之后同一 `ITfContext` 再使用时不得
  复活旧 Host state；
- Stage 4 exit gate 的评估结论（§22/§25）：产品拓扑、重连/fencing、生命周期与 write-certainty 边界在
  Notepad 真实产品路径上成立；多应用 out-of-process 再验证**不**在主张范围内。

这是对 D072 §9 “哪些 TSF lifecycle event 构成 semantic discontinuity 仍 OPEN” 的**部分** supersession：
仅被 pop 的栈成员边界被接受，§9 列出的其余子边界仍 OPEN。

### KEEP / strengthen

TSF primary；Thin TSF DLL + out-of-process Host；Host crash must not crash app；TSF ownership != Fcitx accepted；
fail-open before ownership；explicit responsibility after ownership；EVENT/STATE/EFFECT；document = materialized-text
authority；Host 承载 Fcitx 语义（D082）；per-context causal serialization；bounded waits/queues；Host restart = transport
replay barrier；zero duplicate irreversible effect；zero cross-context effect；zero stale resurrection；no PASS overtakes
unresolved prior document EFFECT；every owned key reaches terminal disposition。

### UNFROZEN / OPEN

exact causal identifier set / permanent numeric IDs；exact flat FSM；candidate renderer location / UI；one Host per user
× session 与其他未决 Host topology；exact effect-capable key classification；exact recovery representation（P0-B）；
RECOVERING new-key policy 与 §7.3 recovery contract（P0-A）；lifecycle discontinuity（§9；D083 只接受被 pop 的
栈成员边界，transitory context、context reuse 等其余子边界仍在此列）；final wire protocol；final IPC
topology（P0-D）；numerical timeout/buffer/latency/admission thresholds；environment eligibility/disable policy 的具体规则。

## 24. P0 set

```text
P0-A  Recovery Key Policy             OPEN（含 §7.3 recovery contract）
P0-B  Recovery Representation         OPEN
P0-C  Key / Effect Ordering Contract  CLOSED by project decision（D072；A′ ACCEPTED；Chromium DEFERRED UNKNOWN）
P0-D  Windows Trust / IPC Topology    OPEN（含 §14 注册/提权观察）
```

## 25. 当前允许与禁止的工作

**Stage 3C 结果（VERIFIED / COMPLETE，fusion-windows PR #7）：** Stage 1–3B（PR #1 / #2 / #4 / #5）与 Stage 3C
（PR #7）均已合并。PR #7 经完整独立评审；real-Fcitx Debug 测试 42/42、Mock-only 39/39 通过；所有者在 Notepad、
Firefox 与 Edge 的地址栏及文本框中完成物理按键验证（例如 `nihao,` → 恰为 `你好，`，无重复 ASCII 逗号、丢标点、
preedit 残留或崩溃；代表性真实 Forward 恰好送达应用一次）。该范围**不**推广为通用 Windows 应用兼容性。

- **历史（Stage 3C 前）：** Windows 路径曾在 Fcitx 看到按键之前预测语义归属，可使逗号等普通按键到达不了 Fcitx；
  PR #7 在已实现的 faithful frontend 路径上消除了这一已知偏离。
- **已确立：** 普通的、经翻译的 IME 相关按键到达真实 Fcitx，由 Fcitx 的 consumed/Forward 结果决定语义处置；
  Windows 保留 hard-policy / routing eligibility 职责。一次 key dispatch 的有序回调（如 `CommitText("你好")` →
  `SetPreedit("")` → `CommitText("，")`）经既有 D072 机制作为独立的有序 Core 记录/结算承载；不需要一键一 Effect，
  不需要新的 FcitxTransaction 语义抽象；真实 Forward 不经通用 SendInput/PostMessage replay 恰好送达一次；未修改
  Fcitx / chinese-addons / LibIME 语义。该实现证据支持 D082 边界，而非修订它。
- **仍被拒绝（历史）：** 先前 Stage 3C Change Contract 的提议（consumed + CommitText 合并为一个 Effect、一个物理键
  对应一个语义 Effect、为适配 envelope 折叠有序 Fcitx 回调、新的 FcitxTransaction 抽象）以及 Windows-first
  key-admission 语义模型（L1/L2/L3 分类、comma ownership policy、Forward+effects、Mechanism A/B 等），仅在满足
  D082 证据门槛时才可作为条件性平台工具重新考虑。

**Stage 4 — Production Host / TSF lifecycle integration：COMPLETE / VERIFIED（fusion-windows PR #8 / #9 / #10 均已
合并；收口时点 `main` = `11ef4b2`）。**

- **目标（已达成）：** 把已验证的 faithful frontend 路径从开发期的同进程布局迁移到 D072 产品拓扑——thin TSF DLL +
  out-of-process Fusion Host——并接通真实 TSF 生命周期，使 D072 的隔离、重连与 fencing 保证在真实产品路径上成立。
  Stage 4 不重做 Stage 1–3C 的交付，只把它们搬到产品拓扑上并保持行为不变。
- **已完成、因此不属于 Stage 4：** portable Core / RG-0（PR #1）；`fusion::Host` 边界（PR #2）；真实 TSF 注册、
  key sink、EditSession materialization、drain-before-PASS、compartment hard policy 与 composition self-end/外部终止
  处理（PR #4）；Host 边界内的真实 Fcitx5 backend（PR #5）；faithful key routing、有序回调承载与 Forward 恰好一次
  （PR #7）。Stage 4 不重做这些，只把它们搬到产品拓扑上并保持行为不变。
- **范围与状态（依据 fusion-windows `main` `11ef4b2`，三个阶段均已合并并各自经独立评审）：**
  1. **4A — Out-of-process Host + bounded IPC（PR #8，已合并）。** TSF DLL 为 client-only，不链接
     Fcitx / chinese-addons / LibIME（PR #8 `dumpbin /dependents` 核查，收口时对合并后的 4C `FUSION_WITH_FCITX5=ON`
     构建重新核查），经 per-user/per-session Named Pipe 连接外部 `FusionHost.exe`（§1–§3；§14 baseline：
     one Host per user × session、Named Pipe、Medium IL）。IPC 协议与标识符是工程常量，**不冻结**拓扑或 wire 格式；
     Host 启动/生命周期属 P0-D，DLL 不自动拉起 Host。该通用边界承载后续 projection 所需的既有 frontend 数据
     （含已有 CandidateSnapshot），不引入新的 candidate 语义或 candidate 专用传输子系统。write-certainty 边界：
     definitely NotWritten 可依法保持 caller-owned / Forward；Uncertain write 或 post-write response loss 为 Reject；
     不盲目 replay/retry；不引入通用合成键注入。
  2. **4B — Host 失效 / 重连 / semantic readiness / incarnation fencing（PR #9，已合并；§13）。** §13 阶梯在
     真实产品路径上实现：client 传输状态 `Disconnected → Connected → Established`，semantic readiness 是其上独立的
     **per-context** 条件（pipe connected ≠ semantic ready）；重连 bounded、幂等、由既有 key/context 路径驱动，
     无后台线程与 busy loop；Host incarnation 与 connection generation 提供可测的 fencing 身份；旧 incarnation 的
     STATE/结果不能改写新 incarnation 或跨 context materialize；未决/不确定 EFFECT 责任显式保留，既不被转成普通
     PASS，也不被盲目 replay；Host 崩溃不得使应用崩溃（ownership 前 FailOpen）。Stage 4A write-certainty 语义保持。
  3. **4C — TSF 生命周期接线与 context reconciliation（PR #10，已合并；§9）。** 生命周期义务表按真实观察接通：
     `Deactivate`、`OnPopContext`、`OnUninitDocumentMgr` 和 §9 的 registry 回收共用 Fusion context teardown，
     并在 fencing 前审计未决责任。外部 `OnCompositionTerminated` 的处置及焦点进入和栈顶变化如何更新最近使用顺序均见 §9。被 pop 的栈成员处置已由
     **D083** 接受并定界（§9）。其余 discontinuity 子边界仍待取证。
- **Gate 评估（Stage 4 PASS 实际依据的证据）：** 原 gate 措辞要求"在 Stage 3C 已验证的应用集合（Notepad、Firefox、
  Edge 地址栏与文本框）上，Stage 3C smoke 用例经 out-of-process 路径保持通过"。已实际取得的真实应用产品路径证据是
  **Notepad**（本仓库既定的最小 owner-visible 应用）：`nihao` + Space → 恰为 `你好` 经 out-of-process 路径在 Host
  kill / restart 前后均通过（4B run 3 的目标实例自身 per-key 日志；4C 六步运行在重启前后各取得一次提交），
  且不经切换输入法即完成"检测 → 重连到新 incarnation（connection generation 递增）→ semantic readiness 重建 →
  新输入再次工作"；另有真实 `FusionHost.exe` kill/restart 与 silent-death 的确定性测试同覆盖同一边界。其余 gate
  条款均已满足：TSF DLL 不再链接 Fcitx / chinese-addons / LibIME；输入过程中强制终止并重启 Host 时应用不崩溃；
  重连与 incarnation fencing 生效；无 silent owned-key loss、重复不可逆 EFFECT、跨 context EFFECT、stale state 复活、
  不确定 mutation 后的盲目 replay/retry 或 PASS 越过未决 EFFECT（RG-0 不变量由确定性真实进程测试与产品路径
  运行共同约束）；仍属 P0-A/P0-B 的未决恢复责任被显式记账并可观察（`CONTEXT_TEARDOWN`、`COMPOSITION_TERMINATED`、
  `LINK` 诊断）；focus/context 切换与 composition 外部终止产生显式终态；现有 Core / Stage 测试保持通过
  （Mock-only 54/54；real-Fcitx 58/60，两项失败在 base 同一环境复现，为 pinned-runtime 既有问题，非本阶段回归）。
- **本收口不主张的内容（范围澄清，而非证据主张）：** 上述 gate 条款的**应用广度**未重新普查——Firefox 仅有一次附带
  观察（4B run 3 中一个 Firefox TIP 实例随其他实例连回新 incarnation），不构成该应用上的 smoke 用例；Edge/Chromium
  未作 out-of-process 复验，仍为 §7.6 / §18 **DEFERRED UNKNOWN**。该定界与本节既有的"更广的应用兼容性 → Stage 6 或
  §18 DEFERRED"条款一致：**多应用兼容性不是 Stage 4 机制收口的前提**。因此 Stage 4 记为 COMPLETE / VERIFIED 的范围是
  其已实现并已验证的产品拓扑、重连/fencing 与生命周期边界；多应用 out-of-process 再验证记为 **VALIDATION DEBT**
  （可推迟的验证债，不是机制失效），归 Stage 6 的应用广度门。若日后真实应用暴露与已接受结论矛盾的观察，属 §9.7
  意义上的实质性新事实，按其规则重开对应事项；本条不预先否认当前结论。
  **2026-10-19 更新（D084）：** 上述"应用广度门"不再作为独立验收关卡——应用兼容性通过 WP7 日常使用验收
  （见 §22 下一阶段边界）；该 VALIDATION DEBT 的处置由此改变，Stage 4 的收口结论不变。
- **仍 OPEN、不因 Stage 4 关闭：** P0-A 最终 recovery key policy、P0-B recovery representation、P0-D 除 §14 baseline
  之外的场景（High IL、AppContainer、多 session、RDP 等）、§9 未取证的 lifecycle 子边界、final wire protocol、
  permanent identifiers、timing/threshold 数值、effect-capable key 分类。Host 崩溃后旧 incarnation 状态与未决 EFFECT
  的用户可见表示，被刻意留白（仅要求可检测、可审计）。
- **不属于 Stage 4（历史定界）：** candidate projection / renderer 与其进程/位置选择（§16）、composition 显示与 UI
  打磨 → Stage 5；安装器、持久注册/提权路径、签名、soak、延迟/阈值测量与冻结、更广的应用兼容性 → Stage 6 或
  §18 DEFERRED。

**Stage 5 — Composition / candidate UI（含首个 candidate renderer，§16）：VERIFIED / COMPLETE（在下文 closure
gate 记录的范围内；fusion-windows PR #11 与 PR #12 均已合并）。** 下列目标、必须保持与边界是 Stage 5 的契约，
收口后继续约束后续工作。

- **目标（已达成）：** 让真实 Fcitx composition / 候选 UI 经既有 D072 通道进入 Windows 产品路径，并以**非键** semantic
  stimulus 把候选动作回送引擎。
- **必须保持：** Stage 3C 的有序回调与独立结算；Stage 4A write-certainty；Stage 4B incarnation /
  connection-generation fencing 与 per-context semantic readiness；Stage 4C 生命周期义务表与 §9 被 pop 栈成员的
  处置（D083）。
- **边界：** 不引入 candidate 专用传输子系统（扩展既有 `BackendOperation` / `BackendStimulus` 数据面）；不在 TSF
  DLL 内建立第二候选语义模型或新的语义 decoder；候选 select / page 等动作不得以合成键 replay 模拟（§7.4、D082）；
  候选快照属 STATE（可 latest-wins），但候选动作引发的 EFFECT 仍走既有顺序结算与 §6 的 STATE / EFFECT
  watermark；§16 renderer 的进程/位置仍 UNFROZEN，首个变更只选取所需的最小实现接缝。
- **契约输入：** `research/windows-stage5-candidate-contract-inputs.md` 为 research / evidence，**不是** Accepted
  Decision，不冻结 wire schema，本身不构成实现授权；其中的 Fcitx 契约事实须经一手源码核对后方可依赖。

**PR #11 — 首个 Stage 5 candidate projection/action 接缝（已合并；canonical fusion-windows `main` `3e7fc35`，
其 tree 与经评审的 PR head `d8bc8c0` 一致）。**

- **PR #11 是 Stage 5 的第一个接缝，不是 Stage 5 closure。** 其已实现、因此不得再被描述为未解决的能力：
  有界的 candidate page 投影（STATE，index 与 `CandidateList::candidate(i)` 对齐，含 `layoutHint()` 的
  `CandidateLayout` 投影并被 renderer 消费、pager 真值与 `truncated` 边界旗标，以及截断后 cursor 永不指向
  保留前缀之外的规范化；label/text/comment 显示字段在投影处经引擎自身 `Instance::outputFilter` 过滤，
  与成熟 classic-ui 显示路径同一调用形状，Windows 不建立第二过滤权威）；显式**非键**候选选择
  （`SelectCandidate`，复用真实按键 dispatch 的准入、有序 Core 记录与结算）；显式翻页
  （`PageNext` / `PagePrev`）；针对 context / Host incarnation / connection generation 的 stale-action fencing
  （`PageFence` 失配即 fail-open 拒绝，不发 dispatch）；首个最小 candidate presentation 接缝
  （non-activating owned popup，经 `ITfContext::GetActiveView` 锚定 active view，焦点丢失仅隐藏
  presentation，不触碰语义 incarnation）。
- **snapshot 排序/围栏的实现处置（研究契约建议的对账）：** 候选快照与候选动作的因果/状态身份由
  **复用既有单调 stimulus identity**（`PageFence` 记录产生该 page 的 dispatch 的 `stimulus_id`，连同
  binding / backend session / Host incarnation / connection generation）满足，而非新增独立的 candidate
  revision/generation 计数器；接缝未引入第二 candidate 账本。这是对既有建议的收口记账，不构成新的
  Accepted Decision。
- **剩余能力逐项处置（closure accounting，2026-10-17，依据 canonical `main` `3e7fc35` 与一手 fcitx5
  `a7f2528` / chinese-addons `61474bd` 源码）。** 背景事实：Host 静态加载 pinyin / punctuation / pinyinhelper /
  quickphrase / spell / clipboard，frontend 只声明 `Preedit`；Windows 构建下 pinyin 的编译期默认为
  `PreeditMode=ComposingPinyin`、`PreeditCursorPositionAtBeginning=true`——client preedit 为
  `[HighLight|Underline：引擎光标之前][Underline：其后]`、cursor=0，HighLight 边界是引擎光标的唯一显示。
  分类是对当前事实的处置记账，不是新的 Accepted Decision；分类不冻结 §16、wire、标识符或数值。

  | 能力 | 处置 | 阻塞收口 | 理由 / owner · trigger · 依赖 |
  |---|---|---|---|
  | 1. faithful preedit projection = 显示的 preedit 文本在正确的 Fcitx frontend 边界经 `Instance::outputFilter` + 保留/投影所需 `ui::Text` 分段与 format flags + 引擎 byte cursor + 合法换算到 TSF UTF-16 caret 与相应 display attribute | **IMPLEMENT** | **是** | 现状把 client preedit 扁平为 `clientPreedit().toString()`：未过 `outputFilter`（dbusfrontend 对 client preedit 调用之）、分段/flags 丢失、caret 恒置 composition 末尾；pinyin 在默认键（Left/Right/Home/End）上移动/编辑引擎光标、Left 在已选边界撤销部分选择，Windows 无从显示——偏离 D082 composition 语义，TSF 无限制（composition 内可置 selection，样式经 display attribute）。四个组成部分缺一即不满足本项；仅完成 cursor/format 而缺 `outputFilter` 不构成关闭 |
  | 2. aux/panel projection = `auxUp`/`auxDown` 及本项实际投影的其他 panel 文本（server-side `preedit()` 行）经相应 `Instance::outputFilter` + `auxUp`/`auxDown` 投影 + 隐藏条件 = 整个 `InputPanel::empty()` | **IMPLEMENT** | **是** | pinyin 笔画筛选（默认键 `` ` ``）所输入的笔画**只**显示在 auxUp，QuickPhrase 模式提示亦在 auxUp；现状不投影 aux，且候选页为空即隐藏——引擎吞键而用户无可见输入，隐藏条件窄于 Fcitx 契约。classic-ui 与 dbusfrontend 均承载，且两者都先经 `outputFilter` 再显示 aux。三个组成部分缺一即不满足本项 |
  | 3. 候选 comment 呈现 | **IMPLEMENT** | **是** | comment 已投影（过 `outputFilter`）但 renderer 只画 label+text；pinyin 用 comment 区分同字异读候选（`(full pinyin)`；同字候选可对应不同读音与选择长度）、`(Half)` 标点与笔画候选读音 |
  | label / placeholder；候选 label/text/comment 经 `outputFilter` 的传输 | 已解决（PR #11） | 否 | — |
  | `customLabel` | DEFER WITH REASON | 否 | 固定源码中无 producer。trigger：Host 加载的引擎调用 `setCustomLabel`；做法：非空时优先（同 classic/dbus） |
  | `spaceBetweenComment` | DEFER WITH REASON | 否 | 默认 `true`，唯一 producer 为 table IM（未加载）。trigger：Host 加载 table IM 或其他置 `false` 的引擎；依赖 comment 呈现 |
  | `overlayMessage` | DEFER WITH REASON | 否 | 唯一 producer 为切换输入法时的 IM 信息；Host 仅一个 IM，修饰键切换不到达。trigger：Host 注册第二个 IM / IM 切换可达；依赖 aux 行 |
  | bulk candidate access / windowing | DEFER WITH REASON | 否 | 分页契约（`hasPrev/hasNext` + next/prev，已实现）是桌面成熟前端路径；bulk 仅服务展开式网格（Android）。owner：§16 renderer 决定；trigger：采用展开/滚动候选 UI |
  | `ActionableCandidateList` / `TabbedCandidateList` | DEFER WITH REASON | 否 | 可选能力接口；pinyin 的 action = 忘词/置顶/删除自定义短语（用户词库管理），tab = 音节/笔画筛选；classic-ui 与 dbusfrontend 均不消费。owner：§16 renderer 决定 + 所有者产品请求；依赖：在同一 PageFence/stimulus identity 下扩展非键 stimulus，禁止合成键 |
  | preedit 点击 / `InvokeActionEvent` | DEFER WITH REASON | 否 | 依赖上面的 preedit 光标投影与 composition range 上的 TSF mouse sink。trigger：preedit 投影合并后的所有者请求 |
  | `cursorRect` / scale-factor | DEFER WITH REASON | 否 | 当前 presentation 在 TSF 侧经 `GetActiveView`/`GetTextExt` 锚定，Host 内无 Fcitx UI 消费者。owner：§16；trigger：选定 Host 侧 renderer 或 Host 模块消费 `cursorRect` |
  | 键盘-候选 UX（无修饰键） | 已解决（Stage 3C 路由 + PR #11 投影） | 否 | 数字/Space 选择、`-`/`=`/PageUp/PageDown 翻页、方向/Home/End、Tab、Esc、Backspace 均以 keysym 到达 Fcitx，高亮/页状态以 STATE 回投。**当前事实（2026-10-22）：**其中 Backspace/Delete/四个方向键/Home/End（以及 Return）只在引擎确有该键的工作时才由 T 声明（存在 composition 或候选页，恢复声明见 §7.3）；无 composition 时引擎对这些键只能 Forward，T 把键留给应用（R36/R37，plan §4；fusion-windows PR #34）。**其余键**：字符键在无 composition 时仍是引擎输入（标点由引擎翻译）；无 composition 时 F1–F24 等无修饰功能键（R53 规则 2）以及 Tab/Esc/PageUp/PageDown/Insert（[R71](windows-stage6-plan.md#r71)）同样留给应用，代价与其余键的全局热键推理见 §7.2 |
  | 修饰键组合（Ctrl/Alt/Win）引擎绑定 | NEEDS SEPARATE EVIDENCE/DECISION | 否 | 现为平台策略 Pass，如 Ctrl+7 忘词、Ctrl+←/→ 永不到达 Fcitx。问题（D082 key admission）：哪些组合是真实 TSF / §10 preserved-key 约束，哪些只是被预先扣留；证据：TSF preserved-key/系统快捷键 census 对照 pinyin 默认绑定 |
  | `commitStringWithCursor` / `InputContextV2` | 设计已接受（2026-12-27，[D098](DECISIONS.md#d098)），未实现 | 否 | 仅 `TypePairedPunctuationsTogether` 可达；无该 capability 时 pinyin 退回 commit + 合成 `forwardKey(Left)`，Windows 视为非原始 Forward 而 fail-closed（CancelledRecovery，无 replay）。实现时升 V2，把 commit + 文档内 caret 作为一个 EFFECT。待取得的证据：目标应用在同一 EditSession 内插入后置 caret 的可靠性。见[设计](paired-punctuation.md) |
  | surrounding text | NEEDS SEPARATE EVIDENCE/DECISION | 否 | 维持 fence 为合法默认。问题：是否以 TSF 只读 readback + 有序 EFFECT 的 `deleteSurroundingText` 声明 `SurroundingText`；证据：Host 引擎依赖面与目标应用的合法 readback/delete（§8） |
  | `StatusArea` | [R76](windows-input-indicator.md#input-indicator-design) 设计与 [D094](DECISIONS.md#d094) 于 2026-12-23 获接受。2026-12-26 实现并经所有者验收，尚未发布 | 否 | 仅将当前 context 的引擎模式投影到 TSF 系统输入指示器。显示不写 compartment，不参与按键路由。通用 Fcitx status action 仍待单独决定。 |
  | `ClientUnfocusCommit`（研究 §7.3，原列表遗漏） | NEEDS SEPARATE EVIDENCE/DECISION | 否 | 与 §9 focus/termination 语义绑定，§9 未取证子边界仍 OPEN；取证前不声明 |
  | 客户端字段类型 capability（Password/Sensitive 等；原列表遗漏） | NEEDS SEPARATE EVIDENCE/DECISION | 否 | 属 §10 hard policy（input scope/private/password）；pinyin 学习以 `PasswordOrSensitive` 为门，故含隐私面。Stage 6 WP2（fusion-windows PR #14）已实现**有界的 InputScope admission 策略**：以同步读取当前 selection 的 InputScope，Password/Private/PIN 类 scope 在 backend admission 前阻断；metadata 不可得时记为 Unknown，按普通字段处理，不做启发式判定（已知限制）。最终候选浏览器验证（2026-10-18）：Edge 密码框无 composition、无 backend admission，但拦截来自既有的 keyboard-disabled/empty-context compartment，InputScope 读为 Unknown；Firefox（新进程，普通框对照有效）同样在接管前被该 gate 拦截（拦截发生在 T 路径）；test-key 资格依赖就绪状态会阻止 K 路径恢复，此缺陷已确认（复现，修复后恢复），并由 fusion-windows PR #15 修复（已合并，plan R24）。此前一次 Firefox 运行不确定的具体触发（先前的 Host incarnation 已停止、初次 bind 失败）属推断：bind 结果未被直接记录，但与该缺陷一致。Notepad 与两种浏览器均观察到 Unknown，原因未诊断（应用不提供 metadata、探测/读取失败均为假设）。Sensitive 分类路径尚未在浏览器中得到证明；U5 的最低政策已由所有者于 2026-10-18 决定为 (a)（密码/私有 scope 下 fail open、不接管），该决定接受此已知限制，不表示接受忠实的 capability 路径。**忠实的 Password/Sensitive capability（把字段类型传给 Fcitx）仍延后**，本行处置不变。问题：长期是 FailOpen 还是传 capability 给 Fcitx |
  | 精确 caret 锚定（popup 锚定到 TSF selection/caret 本身） | DEFER WITH REASON | 否 | `AnchorProbeSession` 以 composition range 的 `GetTextExt` 右/下边界为锚点，而非精确的 TSF selection/caret；当前 Stage 5 门的 B 项（锚定到 active text context）在 Notepad 成立。重要但非阻塞的 UI 限制。owner：Windows composition/candidate UI 跟进；trigger：Stage 6 定位/应用兼容性工作、在宣称精确 caret 定位兼容性之前，若当前门的真实失败证明有必要则提前；建议（候选方案，需相称验证）：测量折叠的 caret/selection range |
  | 悬停高亮 | DEFER WITH REASON | 否 | 纯外观（classic-ui 本地 hover，不改引擎 cursor）；随 §16 renderer 打磨 |
  | UI suspend/resume、OSK `VirtualKeyboardUserInterface`、`FCITX_NO_PREEDIT_APPS` | NOT APPLICABLE ON WINDOWS | 否 | Host 内单一 frontend；Windows 触摸键盘是 OS 表面；按程序名关闭 preedit 是 X11/Wayland 变通，TSF composition 是逐应用契约 |

  DEFER 项的 owner 默认是 Stage 5 收口之后的 Windows composition/candidate UI 增量，按所列 trigger 启动；
  NEEDS SEPARATE EVIDENCE/DECISION 项各归其所列权威（§9 / §10 / D082 key admission / §16），不在 Stage 5 内
  隐式决定。逐项一手源码依据见 fusion-controller PR（本次 closure accounting）描述。
- **Stage 5 closure gate（唯一一条）：已满足（2026-10-17）。** (1) 剩余能力逐项分类——已满足（上表）；(2) PR #11
  接缝合并进 canonical fusion-windows `main`——已满足（`3e7fc35`）；(3) 上表三项 **IMPLEMENT** blocker 按项目常规
  流程收口——已满足：fusion-windows PR #12 已合并（merge `0f724af1a912daaf83bad65f9deb92b779352f54`），其 tree
  `ee2f5536e684406a3b9db174277dbe7a681221cb` 与经独立定向复审并通过 exact-HEAD Notepad A–E smoke 的 PR HEAD
  `670dfc03cd6992681ed800570413ddd9a789582f` 完全一致，即被验证的产品 tree 已在 canonical `main` 上；独立评审门与
  exact-HEAD smoke 门均已满足。smoke 的 A–E：A 输入 `nihao` 出现可见候选 popup；B popup 锚定到 active TSF text
  context；C 点击某个显示位解析到正确的显示 index；D 点击经显式非键候选动作到达 Fcitx；E 选择/提交在应用中正确结算。
  - **收口证据（`670dfc0`）：** 新 Notepad 进程实际加载的 `FusionTsf.dll` 与该 HEAD 的构建哈希一致；A 可见 popup；
    B 锚定到 active text context（当前 Stage 5 范围）；C 点击解析为显示 index 2；D `CANDIDATE_ACTION action=0
    index=2 route=Effect`，无合成键；E `EFFECT_APPLIED`，文档读回为该候选文本。本地验证：Mock-only 64/64；
    real-Fcitx 70/72——`stage3c_faithful_frontend`、`fcitx_msvc_empty_range_guards` 两项为既有 `xstring(54)` 中止
    （已记录的基线，与 base 相同），并非全部测试通过。
  - **本收口主张的范围：** 三项投影 blocker（faithful preedit、aux/panel + 整个 InputPanel 隐藏、候选 comment）
    与候选 popup 指针送达/选择，在 Notepad（既定最小 owner-visible 应用）真实产品路径上成立。**不主张：** 多应用
    兼容性（仍归 Stage 6 应用广度门，Chromium/Edge 仍为 §7.6/§18 DEFERRED UNKNOWN）；精确 caret 锚定（上表 DEFER
    项）；上表其余 DEFER / NEEDS SEPARATE EVIDENCE/DECISION 能力；P0-A / P0-B / P0-D 的任何结论；§16 renderer 进程/
    位置或 wire schema 的冻结；上述两项基线中止的修复。
  - **历史（PR #12 期间，保留为证据）：** 首个集成候选 `36912ff` 的 Notepad A–E smoke 为 A PASS、B PASS、**C FAIL**
    （对可见、已锚定 popup 的点击未产生 `CANDIDATE_HIT`），D/E 因此未被到达（C 的下游后果，不是独立缺陷结论）。
    最小消息顺序诊断（临时 instrumentation，未提交）显示物理点击与注入点击行为一致：`WM_MOUSEACTIVATE` 交给
    `DefWindowProc` 后 popup 被点击激活（WA_CLICKACTIVE），夺走应用焦点，应用终止 composition、popup 被隐藏，选择用
    的 button-up 未到达。修复 `6d54592`：popup 以 `MA_NOACTIVATE` / `PA_NOACTIVATE` 拒绝激活（Win32 实现细节，不是
    Accepted Decision）；修复后的诊断运行基于 dirty 诊断构建，仅为诊断证据，收口证据为上面的 `670dfc0` exact-HEAD
    smoke。`670dfc0` 另把四个 `stage5_candidates` 模式（utf16/preedit/panel/comment）注册进 CTest。
- **pinned-runtime 兼容性发现（Stage 6 WP1 已核验，2026-10-17）：** 历史：PR #12 实现工作曾报告 pinyin 笔画筛选模式下
  输入笔画键会在固定的 MSVC Debug runtime 中触发 string_view 迭代器断言，并声称 base 可复现；当时未经独立核验。
  WP1 观察：(1) 旧源码检出与已安装头文件均对应 `fcitx5-msvc.patch` 的早期状态 `d476f29`，缺少两处空区间 guard
  （`lengthValidated` 与 `UTF8StringViewIter::update`）；两项基线中止（`stage3c_faithful_frontend`、
  `fcitx_msvc_empty_range_guards`）在旧 runtime 上出现、在重建 runtime 上消失，归因于缺失的 guard；旧二进制的完整
  构建来源仍为 UNKNOWN，不视为已证明。(2) 产品路径上
  旧 Debug runtime 对 `,`、`nihao,` 与 QuickPhrase 触发 `www.` 会使 Host 停在 Debug CRT 断言对话框（应用不崩溃，
  TIP 按 post-write failure 作 Reject）。(3) 笔画键断言经独立探针在旧 Debug runtime 上复现。以上三项在以当前补丁、自固定版本全新检出重建的 Debug / Release runtime（`runtime-wp1-20261017`）上均
  不再出现；笔画断言与 guard B 位置一致，guard B 是合理归因，但未独立隔离。WP1 的 Notepad A–E 使用既有 Stage 5 已注册的
  `FusionTsf.dll` 加重建的 Host/runtime，是该组合的兼容性证据，不是整套新构建二进制的 smoke。未修改 `cmake/patches` 或固定版本；fusion-windows
  PR #13 仅修正一个早于 Stage 5 的测试判定。证据与处置见 `docs/windows-stage6-plan.md` R1–R3。

**下一阶段：Stage 6 — Packaging / release / soak（PLAN PROPOSED，未接受；WP1 已合并收口；WP2、WP3 已在其范围内收口（所有者 2026-10-18 决定 U3 (a)、U5 (a)、U1）；WP4 已在其范围内收口（2026-10-19）；当前方向是 WP7 日常使用准备（D084），后续工作包仍须各自的明确授权）。** 唯一的 Stage 6
规划位置是 `docs/windows-stage6-plan.md`：提议的目标场景（Pinyin 与 Shuangpin、Fcitx 学习的持久化为目标要求）、过渡期
测试产物的限制与排除项、发现登记表、P0 子问题与故障恢复取证、待所有者决定的事项、有序工作包与门；每个工作包须
另有明确的执行指令才可开始。该计划不是 Accepted Decision，不改变本文的 OPEN/UNFROZEN 项，也不复制上表；其输入包括
多应用 out-of-process 兼容性验证债（§25 Stage 4 收口、§18）、上表以 Stage 6 为 trigger 的 DEFER 项（如精确 caret
锚定）、上面的 pinned-runtime 发现核验（已由 WP1 完成），以及安装/注册/签名/soak/阈值测量（§21、§25 Stage 4"不属于"条款）。
WP1 已合并并在其范围内收口；WP2 已在其范围内收口（所有者 2026-10-18 决定 U3 (a)、U5 (a)），最终候选 Notepad A–E 与 Edge 密码框检查通过，Firefox 密码框检查也已通过（最低保护结果），技术检查已完成，U5 的已知限制（InputScope 读为 Unknown、Sensitive 分类未证明）随该决定一并接受（`docs/windows-stage6-wp2.md`；`docs/windows-stage6-plan.md` §7.1）。WP3 亦已在其范围内收口：选择只经 Fcitx 既有配置文件，存储落在 Fcitx 标准每用户路径，学习与选项跨重启持久（B3a–B3g、Notepad A–E 通过，候选 `a720319`，运行于新 runtime `runtime-wp3-20261018`；WP2 结论仍取自已记录的 `runtime-wp1-20261017`，未在新 runtime 上复跑），已知限制为无热键切换（R19）、强制终止丢失未保存改动、登出/关机保存取决于启动方式（R26）（`docs/windows-stage6-wp3.md`）；后续工作包仍须各自的明确授权；**U2 与 U6 已决定**（U6 真机确认待所有者的首次安装窗口检查），**U7 托盘已实现并已安装**（fusion-windows PR #26，head `0094269`，含独立评审修正批次；以 `0.0.0-wp7+0094269` 安装后所有者确认悬停提示 `Fusion: Host running (pid 41396)`，菜单项与气泡未验证；挂起检测是独立后续项，不是 WP8 前置条件），**U4 仍待决定**（后续工作次序见 D085：先官方设置界面，再做承载它的 EXE 安装包）。

**暂不应做：** freeze final wire protocol；freeze permanent identifiers；freeze recovery/timing thresholds；freeze
未决 Host topology；无证据即冻结 §16 candidate renderer 的进程/位置；借其他阶段的工作偷跑 P0-A / P0-B 的最终
recovery policy 或 recovery representation；未经 Stage 6 自身的任务/契约就开始 Stage 6 实现；无 D082
证据而偏离或替换 Fcitx 语义；在 TSF DLL 建立第二候选语义模型或 candidate 专用传输；broad product UI（**2026-10-20
部分取代，D085**：官方设置界面已排入后续工作，本项现指"不做通用桌面配置产品"，不指"不做任何 UI"）；
为 P0-C 继续 Chromium 实验。

## 26. 文档 authority 与仓库职责

| 仓库 | 职责 |
|---|---|
| `fusion-controller` | normative architecture（本文）/ requirements / decisions（D072）/ roadmap |
| `researching-notes` | research narrative、证据解读、architecture history（[`ime/windows/fcitx5/fcitx5-windows-architecture-evolution.md`](https://github.com/choicky/researching-notes/blob/main/ime/windows/fcitx5/fcitx5-windows-architecture-evolution.md)，Stage L 记录本次迁移）、supporting reviews |
| `fcitx5-windows-tsf-census` | 可复现的低层 TSF 实验实现、raw traces、HRESULT census、实验脚本/构建输出 |
| `fusion-windows` | Windows 产品实现 |

读取顺序：本文与 D072（**现在是什么**）→ researching-notes evolution（**为什么变成这样**）→ researching-notes initial
architecture 与已 SUPERSEDED 的 2026-10-07 snapshot（**历史状态**）→ census 仓库（**证据从哪里来**）。历史文档与本文在
“当前状态”上冲突时，以本文为准；本文的 OPEN/UNFROZEN 项不得被历史文档措辞擅自冻结。

**“B” 消歧（仅本文所述三处，互不相同）：**

- **Recommendation B（已 SUPERSEDED by A′）**：census `docs/p0c-automated-evidence.md` 与
  `docs/real-tsf-runtime-evidence.md` 中“keep bounded-sync EFFECT and fully-async EFFECT equally open”的历史建议。
  不得据此把项目回退为“两者并列开放”。
- **Model B**：census `docs/protocol-findings.md` 中的抽象协议模型（primary live-context callback 串行化 later PASS），
  是 A′ 同步主路径所由发展的模型，不是被 supersede 的建议。
- **Option B（evolution Stage H）**：关于 upstream fcitx5-windows frontend 复用策略的选项，与 P0-C EFFECT 调度无关。

**外部评审：** researching-notes [`ime/windows/fcitx5/reviews/claude-2026-10-07.md`](https://github.com/choicky/researching-notes/blob/main/ime/windows/fcitx5/reviews/claude-2026-10-07.md) 的 §2（effect-capable key 同步 materialize）
与随后经证据核查的 A′ 方向一致、对其起支持作用；它仅是 supporting review input。A′ 的接受来自项目证据与项目决定（D072），
外部 AI 评审不是 architecture authority，也不是强制 gate 或常设流程。
