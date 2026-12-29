<a id="app-input-state-design"></a>
# R81 and R88 · Input state per application, punctuation after a number

**Design and [D096](DECISIONS.md#d096) accepted by the owner 2026-12-26.** The [R81](windows-stage6-plan.md#r81) and [R88](windows-stage6-plan.md#r88) rows hold the current status. This document is the design authority for R81 part 1 and for R88. R81 part 2 will [not be built](#r81-part-2).

Evidence: static review of fusion-windows `1dae0e8`, fcitx5 `a7f2528` and addons `20affd1`. The review preceded the implementation. Isolated Windows test results are in the R81 row. The punctuation findings marked *run* were reproduced on Linux on 2026-12-26 with Ubuntu's fcitx5 5.1.7 and chinese-addons 5.1.3, not with the pinned revisions.

## Why together

Both need one new fact from the TIP to the Host, so they share one protocol step and one trial package. Applications that are already running must be restarted once after that upgrade, as after every protocol step.

| Part | Lines affected | Where |
|---|---|---|
| R88 colon and modifier rule | **Android and Windows** | addons `modules/punctuation` |
| R88 report of keys the engine did not see | Windows | fusion-windows |
| R81 | Windows | fusion-windows |

<a id="r88-design"></a>
## R88 · Punctuation after a number

### Findings

- `.` and `,` stay half-width when the engine last saw an ASCII letter or digit. With a digit it did not see, `.` gives 。 (*run*). On Windows an idle digit goes straight to the application, so the engine never sees it.
- The reverse also happens. After committing iPhone and pressing Return, which the engine does not see, `.` stays half-width on the new line (*run*).
- Every key event that the engine declines clears the memory, including Shift alone (*run*). `:` needs Shift, so adding `:` to the rule is not enough.
- `:` after a digit gives ： (*run*).

### Behaviour

| Before the punctuation key | `.` `,` | `:` |
|---|---|---|
| ASCII digit, typed or committed | half-width | half-width (new) |
| ASCII letter committed by the engine | half-width, unchanged | full-width, unchanged |
| Anything else | full-width | full-width |

- The upstream option `HalfWidthPuncAfterLetterOrNumber` switches all of it. No new option.
- **Getting 。 after a number on Windows** (owner): `.` first gives a full stop, Backspace deletes it, and the next `.` gives 。. This follows from the rule, because Backspace is then the last key.
- **Upstream undo.** Where the engine receives Backspace, as it can on Android, upstream already replaces a half-width `.` or `,` with the Chinese mark. `:` follows the same path. On Android one Backspace after `3.` therefore gives `3。` at once. The owner tried this on 2026-12-27 and wants to keep it.
- The rule sits in the shared module, so table input methods follow it too.

### Shared engine change (Android and Windows)

Upstream limit: the set `. ,` is fixed in code, and a bare modifier press clears the memory. The smallest extension is in `modules/punctuation/punctuation.cpp`: `:` joins the set only after a digit, in both push functions and in the undo, and a bare modifier key no longer changes the memory. No format, option, interface or table change.

Alternatives considered: `:` in the user's punctuation table cannot depend on the preceding character, and a Windows-only rule would duplicate the shared one. Maintenance cost: a few lines in one upstream file, to be checked at each upstream sync.

### Windows change

- The TIP reports a fact with the next key it sends: since the engine last received a key, the application handled a digit, or some other key. It does not say which digit. Which punctuation marks react stays the engine's decision, so the TIP holds no list.
- The Host passes the fact to the engine through a public Fcitx interface, before the key itself and without any document output. A forwarded-key event worked for this (*run*). `SurroundingText` stays undeclared.
- **Must not change:** idle digits are never claimed again ([R53](windows-stage6-plan.md#r53), R44), and T and K answers, commits and learning stay the same.
- Top-row and keypad digits count. A digit with Ctrl, Alt or Win does not. A bare modifier press changes nothing. A change of document focus counts as another key. The same press seen in both T and K must not alter the result.
- Password and other blocked fields report nothing. The fact is never logged.
- A lost or failed report falls back to today's full-width mark. It never blocks or loses the key.

The document is not read. WindInput read the character before the caret and dropped it (`SmartPunctPrevChar.h`, `eeabeae`): support differs by application, and a caret placed after an old number is not the same intent as typing one. **Accepted limits:** after a mouse click elsewhere the next mark may still follow the typed number, and “35”, Backspace, `.` gives 。.

<a id="r81-design"></a>
## R81 part 1 · Input state per application

The approved settings structure and user-visible rules are in the [settings design](windows-settings-ia.md#input-state). This section adds what the design had to settle.

### What counts as entering an application

- The identity is the executable name, compared without case. When it cannot be obtained, the application is treated as unlisted and keeps its state.
- Entry means that Fusion's input focus moves to a different application from the last one that counted. Several focus events in one switch are one entry.
- Taskbar, desktop, Alt+Tab, Start, the search box, the tray and FusionSettings do not count, and do not replace the last application. `explorer.exe` counts only for a File Explorer folder window, decided by an allow list of window classes. An unknown window of a system process changes nothing. WindInput tried a deny list first and it failed on the first day (`app-compat-host-notes.md` §4).
- **Accepted limit:** a visit to a program in which Fusion receives no focus event is invisible, so coming back may not count as an entry. The trial records how often this matters.

### Which state applies

1. Blocked fields and a Ctrl+Space close come first and are not touched. An entry never opens the keyboard. [D084](DECISIONS.md) U6 is unchanged, because R81 sets only Fusion's own Chinese or English state.
2. **Listed application:** one state for the whole application (owner), whatever its number of windows. Entry sets it, according to *when to apply*. A manual switch holds until the entry is applied again. A new window or dialog during the same visit takes the application's current state.
3. **First entry only** means the first entry into a process since that process started. A restarted Host starts over.
4. **Unlisted application:** a new window takes `ActiveByDefault`. An existing one keeps its state, or returns to the default if `resetStateWhenFocusIn` says so. `ShareInputState` spreads a switch as its label says, with *same application* judged by executable name.
5. With `ShareInputState` set to all applications, the shared state belongs to the unlisted applications only. A listed application neither takes it nor changes it.
6. The page offers two values for `resetStateWhenFocusIn`: keep (`No`) and restore the default (`Program`). A stored `All` behaves as `Program`, because Windows judges entry by application. It is not rewritten unless the user changes the option.
7. Unfinished input is never changed. That entry is used up and is not retried. **Accepted limit:** a prediction list (联想) still shown when the user leaves counts as unfinished, because the public engine state does not tell it from other pending choices.
8. An entry changes the Chinese or English state and nothing else. It commits no text, and an open quotation mark still gets its closing mark.
9. **The configured temporary switch key, Shift by default, returns to Chinese from every English state that Fusion sets:** an entry, `ActiveByDefault`, and a state shared from another context. Upstream alone does not allow this. [`canAltTrigger`](https://github.com/fcitx/fcitx5/blob/a7f2528773ebfec98a20c49b6eea2333110b1c88/src/lib/fcitx/instance.cpp#L2255-L2265) lets the key activate a context only when the last switch there was made with that key. On Windows, Ctrl combinations never reach Fcitx, so Shift is the only way back. Fcitx still decides which key it is, through its public interfaces, without a second key matcher or an upstream change. Making the way back available commits nothing, shows nothing and keeps an open quotation mark.

Fcitx remains the owner of the active state and of the three global options. The Host decides at entry and applies the result through public Fcitx interfaces. Focus still ends no composition and advances no epoch ([D072 §9](windows-architecture.md)).

### Order relative to keys

- The state applies before the first key after the entry, and the indicator changes without waiting for a key.
- No blocking pipe call runs inside a TSF focus callback or an edit session. The exchange runs on the same thread afterwards. If a key arrives first, the exchange completes before that key is judged, in T as well as in K. This is the one exception to “T dispatches nothing”.
- A Host that does not answer costs at most the existing request timeout, once. Focus changes alone never retry a failed link.

### First key in a context that starts in English

This path has not existed so far, because every context is activated at bind. Two failures follow from the current code if nothing else changes. The Host lets the first character through to the engine until a context has been active once, so it could be composed as pinyin. The TIP claims a key while it does not know the state, and an application that honours only the test callback then loses the character ([R53](windows-stage6-plan.md#r53)).

**Required:** the first character reaches the document exactly once and unchanged, for applications that call T and K, only T, or only K. The TIP learns the state for admission from the entry or bind reply, as its own field. The indicator observation stays display-only ([D094](DECISIONS.md#d094)). The same holds after a change from English to Chinese: the first letter composes and is not passed through on an outdated report.

### Storage and migration

- One Fcitx configuration for this feature, permitted by [D096](DECISIONS.md#d096). It holds the switch, when to apply, the user's entries, the built-in entries the user turned off, and the migration mark. The built-in list stays in code, so later additions reach existing users. Values are validated when loaded, and a malformed entry is ignored without discarding the others.
- **Migration, once, at Host start.** `ActiveByDefault` has had no effect on Windows and defaults to `False` upstream. Set it to `True`, then record the mark. If the write fails, start in Chinese anyway and try again at the next start. After the mark exists, never change the value again. A fresh install takes the same path.
- *Restore default* for this option must give Chinese on Windows, although the upstream schema default is `False`. One place supplies that default.
- `ShareInputState` and `resetStateWhenFocusIn` keep their saved values and start to work as labelled. The release notes say so.

### Built-in terminals

| Terminal | Process expected to receive input |
|---|---|
| Windows Terminal | `WindowsTerminal.exe` |
| Command Prompt and PowerShell in the classic console | `conhost.exe` |
| WezTerm | `wezterm-gui.exe` |
| Git Bash | `mintty.exe` |
| Xshell | `Xshell.exe`, `XshellCore.exe` (Xshell 8, seen on the owner’s PC 2026-12-27) |
| ConEmu, and Cmder which uses it | `ConEmu64.exe`, `ConEmu.exe` |
| PuTTY | `putty.exe` |
| Alacritty | `alacritty.exe` |
| MobaXterm, SecureCRT, Tabby, WindTerm, Hyper | `MobaXterm.exe`, `SecureCRT.exe`, `Tabby.exe`, `WindTerm.exe`, `Hyper.exe` |
| KiTTY | `kitty.exe`, `kitty_portable.exe` |

**Owner, 2026-12-27:** more common terminals should start in English. The names come from vendor sources given in [fusion-windows PR #113](https://github.com/choicky/fusion-windows/pull/113). FinalShell and Termius are left out, because no source confirms which process receives typing. An entry covers the whole application, so a program that is mainly something else stays out.

The names are expectations, not measurements. The trial confirms Windows Terminal, Command Prompt and PowerShell, and any other terminal the owner has. The rest are recorded as not verified. Elevated terminals are measured with R8.

### Recent applications, tray and privacy

- The Host keeps a short list, in memory only, of applications in which a character was typed through Fusion. Blocked fields do not add to it. Names go to the user's settings only when the user adds an entry. The feature writes no name to any log or diagnostic. Three existing behaviours stay as they are: the opt-in process line of [R53](windows-r53-pairing-and-soak.md), the modifier names in the R52 diagnostics, and the process name in the R51 busy message shown in Settings. The recent list feeds none of them.
- The tray offers the choice for the most recent application and saves it through the existing settings channel. A save states the rules it started from. The Host compares them with its current rules and writes in one step, so Settings and the tray cannot overwrite each other. An unavailable Host leaves the item disabled and never delays the menu.

## Protocol

One step of `protocol_version`, 11 to 12, in C++ and C# together, for the entry exchange, the admission state and the R88 fact. One step of `settings_api_version`, 5 to 6, for the configuration and the recent list. Old and new pairings refuse at the handshake, as today. The existing test that compares the C++ and C# values must cover both.

<a id="r81-r88-delivery"></a>
## Delivery

| Step | Machine | Content |
|---|---|---|
| 1 | minis | **Done 2026-12-27.** addons PR: colon and modifier rule, with tests. [fcitx5-chinese-addons PR #24](https://github.com/choicky/fcitx5-chinese-addons/pull/24), merge `06d2b11` |
| 2 | — | Move the addons pin in [Shared engine pin set](ROADMAP.md#shared-engine-pin-set), with a status for each line. **Done 2026-12-27** |
| 3 | 7700 | **Done 2026-12-27.** [fusion-windows PR #105](https://github.com/choicky/fusion-windows/pull/105), merge `1e869d6`: adopt the pin, protocol, R88 report, R81 Host and TIP behaviour, storage and migration |
| 4 | 7700 | **Done 2026-12-27.** [fusion-windows PR #107](https://github.com/choicky/fusion-windows/pull/107), merge `6e7c52d`: Settings pages and tray entry |
| 5 | 7700 | One package, together with [R89](windows-stage6-plan.md#r89) from its own PR, then the owner's trial |

Android adopts the new pin in its own PR and release notes with its next release. Until then it is validated on its current pin. Step 3 is not released without step 4. D072 [§9 and §10](windows-architecture.md) state the entry exchange and key admission. The [settings design](windows-settings-ia.md#input-state) holds the pages of step 4.

## Acceptance

**R88, shared engine, on Linux with the pinned revisions.** Digit or letter, then each of `.` `,` `:`. The same with a Shift press between. The undo for all three. Option off. An unaffected mark such as `;`. Ctrl with a letter still clears the memory. **Passed** at `998acc9`: 30 of 30 with GCC and Clang, for pinyin and a table method. One earlier Clang run failed only the latency check in `testmixedcorpus`, which does not use punctuation, and passed on the full rerun.

**R88, Windows.** With the real engine: digits passed to the application, then each mark, for the top row and the keypad. Return, Backspace and a focus change clear it. T only, K only and both. English state and back. A digit is still never claimed without a candidate page. Existing digit and punctuation tests keep their meaning.

**R88, Android at adoption.** 10:30, 3.14 and 1,000 on the on-screen keyboard and a hardware keyboard, a Chinese colon after a Chinese character, and Backspace directly after each mark. A colon that the keyboard commits without the engine is outside this rule, and is recorded if found.

**R81.** The decision is tested without TSF or a live engine: every combination of listed or not, when to apply, `ShareInputState`, `resetStateWhenFocusIn` and pending input. Integration tests cover:

- entry with several focus events, and shell windows between two visits to a terminal
- the first character in an English context, in all three callback patterns, and with a key arriving before the exchange
- a manual switch in a listed application while the state is shared by all applications
- Shift back to Chinese, to English and back again, after an entry, a default English window and a shared state, with a changed and an empty switch key setting
- Host absent, hung or restarted during an entry
- migration from a missing, `False` and `True` value, a failed write, and a second start
- a malformed configuration, and *Restore default*
- no application name or R88 fact added to any log or diagnostic

**Owner trial.** Terminal in English and Word in Chinese, switching by click, Alt+Tab and taskbar. The Find box in Word after a manual switch. Fast typing directly after a switch. 10:30, 3.14 and 一共 3。 in Notepad, Word, WeChat and a browser.

## Out of scope

R81 part 2, a rule for letters typed in the English state, paired symbols ([R86](windows-stage6-plan.md#r86)), 32-bit applications ([R8](windows-stage6-plan.md#r8)), and any change to LibIME or the fcitx5 pin.

<a id="r81-part-2"></a>
## R81 part 2 · Not built

**Owner decision 2026-12-29:** none of the four proposed functions is built. In Chinese input the marks are Chinese too. The only exception is the rule for marks [after a number or a letter](#r88-design), which is released.

| Proposal | Why not |
|---|---|
| Chinese or English marks per application | The owner wants Chinese marks with Chinese input everywhere |
| Input method per application | Few users would change between full pinyin and Shuangpin by application |
| Window conditions inside one process | `explorer.exe` is already limited to folder windows. The editor and the terminal of VS Code share one window, so a window condition cannot separate them |
| Tip beside the caret (中 or 英) | The taskbar shows the state. The tip needs a new window and depends on the caret position that each application reports |
