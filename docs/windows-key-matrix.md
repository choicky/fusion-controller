# R53 key matrix — measured result

Produced by `tests/key_matrix.cpp` against the pinned engine, built from product-code commit 344348320a2a5b6d1f9e5c72208aab849580e24a (R53 stopgap and [R71](windows-stage6-plan.md#r71) fix A included). fusion-windows PR #87's head `a0f3b262ab07e701997fe73fe20aac43b5db2d7f` and its merge `87fd319b0ef4f9482a6d376384bb5d553039e0aa` differ from that commit only in comments, so the matrix was not re-run on them; the CSV regenerated at the 0.4.1 release commit `80cb85470df33910e5ce4fc03f522b5b69c69763` is identical (LF-normalised SHA-256 `6daca6b2ab48e9bb60296b90fe9e4caba58abb61a87e8b374f6930dbea555453`). One row per (key, state, modifier); the CSV beside this file is the full matrix. `T` is the answer `OnTestKeyDown` gives (the shell's `routes_key` and `engine_has_work_for`, with the hard policy allowed); `K` is the key path's own result; `engine` is what Fcitx answered, either from the batch the dispatch produced or from a direct probe of a second context in the same state.

Total cells: **5220**

| verdict | cells |
|---|---|
| ok | 4862 |
| LOST | 156 |
| MISSED | 64 |
| FALLBACK | 138 |
| RECOVERY | 0 |
| unreached | 0 |

## By state

| | ok | LOST | MISSED | FALLBACK | RECOVERY | unreached |
|---|---|---|---|---|---|---|
| inactive | 866 | 4 | 0 | 0 | 0 | 0 |
| idle | 839 | 4 | 8 | 19 | 0 | 0 |
| composing | 773 | 72 | 24 | 1 | 0 | 0 |
| composing-selection | 777 | 68 | 24 | 1 | 0 | 0 |
| after-commit | 839 | 4 | 8 | 19 | 0 | 0 |
| after-toggle | 768 | 4 | 0 | 98 | 0 | 0 |

## By key class

| | ok | LOST | MISSED | FALLBACK | RECOVERY | unreached |
|---|---|---|---|---|---|---|
| letter | 880 | 0 | 4 | 52 | 0 | 0 |
| digit | 340 | 0 | 4 | 16 | 0 | 0 |
| oem | 380 | 0 | 16 | 36 | 0 | 0 |
| function | 768 | 96 | 0 | 0 | 0 | 0 |
| editing | 160 | 0 | 12 | 8 | 0 | 0 |
| navigation | 334 | 18 | 8 | 0 | 0 | 0 |
| numpad | 502 | 0 | 12 | 26 | 0 | 0 |
| numpad-off | 370 | 18 | 8 | 0 | 0 | 0 |
| lock | 108 | 0 | 0 | 0 | 0 | 0 |
| system | 108 | 0 | 0 | 0 | 0 | 0 |
| media | 648 | 0 | 0 | 0 | 0 | 0 |
| modifier | 264 | 24 | 0 | 0 | 0 | 0 |

## LOST cells (156)

T claimed the key, the engine handed it back, nothing reached the document.

- F1 / composing / none
- F1 / composing / shift
- F1 / composing-selection / none
- F1 / composing-selection / shift
- F2 / composing / none
- F2 / composing / shift
- F2 / composing-selection / none
- F2 / composing-selection / shift
- F3 / composing / none
- F3 / composing / shift
- F3 / composing-selection / none
- F3 / composing-selection / shift
- F4 / composing / none
- F4 / composing / shift
- F4 / composing-selection / none
- F4 / composing-selection / shift
- F5 / composing / none
- F5 / composing / shift
- F5 / composing-selection / none
- F5 / composing-selection / shift
- F6 / composing / none
- F6 / composing / shift
- F6 / composing-selection / none
- F6 / composing-selection / shift
- F7 / composing / none
- F7 / composing / shift
- F7 / composing-selection / none
- F7 / composing-selection / shift
- F8 / composing / none
- F8 / composing / shift
- F8 / composing-selection / none
- F8 / composing-selection / shift
- F9 / composing / none
- F9 / composing / shift
- F9 / composing-selection / none
- F9 / composing-selection / shift
- F10 / composing / none
- F10 / composing / shift
- F10 / composing-selection / none
- F10 / composing-selection / shift
- F11 / composing / none
- F11 / composing / shift
- F11 / composing-selection / none
- F11 / composing-selection / shift
- F12 / composing / none
- F12 / composing / shift
- F12 / composing-selection / none
- F12 / composing-selection / shift
- F13 / composing / none
- F13 / composing / shift
- F13 / composing-selection / none
- F13 / composing-selection / shift
- F14 / composing / none
- F14 / composing / shift
- F14 / composing-selection / none
- F14 / composing-selection / shift
- F15 / composing / none
- F15 / composing / shift
- F15 / composing-selection / none
- F15 / composing-selection / shift
- F16 / composing / none
- F16 / composing / shift
- F16 / composing-selection / none
- F16 / composing-selection / shift
- F17 / composing / none
- F17 / composing / shift
- F17 / composing-selection / none
- F17 / composing-selection / shift
- F18 / composing / none
- F18 / composing / shift
- F18 / composing-selection / none
- F18 / composing-selection / shift
- F19 / composing / none
- F19 / composing / shift
- F19 / composing-selection / none
- F19 / composing-selection / shift
- F20 / composing / none
- F20 / composing / shift
- F20 / composing-selection / none
- F20 / composing-selection / shift
- F21 / composing / none
- F21 / composing / shift
- F21 / composing-selection / none
- F21 / composing-selection / shift
- F22 / composing / none
- F22 / composing / shift
- F22 / composing-selection / none
- F22 / composing-selection / shift
- F23 / composing / none
- F23 / composing / shift
- F23 / composing-selection / none
- F23 / composing-selection / shift
- F24 / composing / none
- F24 / composing / shift
- F24 / composing-selection / none
- F24 / composing-selection / shift
- Insert / composing / none
- Insert / composing / shift
- Insert / composing-selection / none
- Insert / composing-selection / shift
- Home / composing / shift
- Home / composing-selection / shift
- End / composing / shift
- End / composing-selection / shift
- PageUp / composing / shift
- PageUp / composing-selection / shift
- PageDown / composing / shift
- PageDown / composing-selection / shift
- Left / composing / shift
- Up / composing / shift
- Up / composing-selection / shift
- Right / composing / shift
- Down / composing / shift
- Down / composing-selection / shift
- Numpad0 (NumLock off) = Insert / composing / none
- Numpad0 (NumLock off) = Insert / composing / shift
- Numpad0 (NumLock off) = Insert / composing-selection / none
- Numpad0 (NumLock off) = Insert / composing-selection / shift
- Numpad1 (NumLock off) = End / composing / shift
- Numpad1 (NumLock off) = End / composing-selection / shift
- Numpad2 (NumLock off) = Down / composing / shift
- Numpad2 (NumLock off) = Down / composing-selection / shift
- Numpad3 (NumLock off) = PgDn / composing / shift
- Numpad3 (NumLock off) = PgDn / composing-selection / shift
- Numpad4 (NumLock off) = Left / composing / shift
- Numpad6 (NumLock off) = Right / composing / shift
- Numpad7 (NumLock off) = Home / composing / shift
- Numpad7 (NumLock off) = Home / composing-selection / shift
- Numpad8 (NumLock off) = Up / composing / shift
- Numpad8 (NumLock off) = Up / composing-selection / shift
- Numpad9 (NumLock off) = PgUp / composing / shift
- Numpad9 (NumLock off) = PgUp / composing-selection / shift
- LShift / inactive / none
- LShift / inactive / shift
- LShift / idle / none
- LShift / idle / shift
- LShift / composing / none
- LShift / composing / shift
- LShift / composing-selection / none
- LShift / composing-selection / shift
- LShift / after-commit / none
- LShift / after-commit / shift
- LShift / after-toggle / none
- LShift / after-toggle / shift
- RShift / inactive / none
- RShift / inactive / shift
- RShift / idle / none
- RShift / idle / shift
- RShift / composing / none
- RShift / composing / shift
- RShift / composing-selection / none
- RShift / composing-selection / shift
- RShift / after-commit / none
- RShift / after-commit / shift
- RShift / after-toggle / none
- RShift / after-toggle / shift

## MISSED cells (64)

T declined a key the engine would consume. A modified chord is the platform policy (the shell never presents one), so an engine binding on it is given up; a character-less key may hit R53 rule 2 or the editing/navigation composition gates.

- P / idle / ctrl+alt
- P / composing / ctrl+alt
- P / composing-selection / ctrl+alt
- P / after-commit / ctrl+alt
- 7 / composing / ctrl
- 7 / composing / ctrl+shift
- 7 / composing-selection / ctrl
- 7 / composing-selection / ctrl+shift
- OEM_1 / idle / ctrl
- OEM_1 / idle / ctrl+shift
- OEM_1 / composing / ctrl
- OEM_1 / composing / ctrl+shift
- OEM_1 / composing-selection / ctrl
- OEM_1 / composing-selection / ctrl+shift
- OEM_1 / after-commit / ctrl
- OEM_1 / after-commit / ctrl+shift
- OEM_PERIOD / idle / ctrl
- OEM_PERIOD / idle / ctrl+shift
- OEM_PERIOD / composing / ctrl
- OEM_PERIOD / composing / ctrl+shift
- OEM_PERIOD / composing-selection / ctrl
- OEM_PERIOD / composing-selection / ctrl+shift
- OEM_PERIOD / after-commit / ctrl
- OEM_PERIOD / after-commit / ctrl+shift
- Return / composing / ctrl
- Return / composing / ctrl+shift
- Return / composing-selection / ctrl
- Return / composing-selection / ctrl+shift
- Backspace / composing / ctrl
- Backspace / composing / ctrl+shift
- Backspace / composing-selection / ctrl
- Backspace / composing-selection / ctrl+shift
- Space / idle / ctrl
- Space / composing / ctrl
- Space / composing-selection / ctrl
- Space / after-commit / ctrl
- Delete / composing / ctrl
- Delete / composing / ctrl+shift
- Delete / composing-selection / ctrl
- Delete / composing-selection / ctrl+shift
- Left / composing / ctrl
- Left / composing-selection / ctrl
- Right / composing / ctrl
- Right / composing-selection / ctrl
- Numpad7 / composing / ctrl
- Numpad7 / composing / ctrl+shift
- Numpad7 / composing-selection / ctrl
- Numpad7 / composing-selection / ctrl+shift
- NumpadDecimal / idle / ctrl
- NumpadDecimal / idle / ctrl+shift
- NumpadDecimal / composing / ctrl
- NumpadDecimal / composing / ctrl+shift
- NumpadDecimal / composing-selection / ctrl
- NumpadDecimal / composing-selection / ctrl+shift
- NumpadDecimal / after-commit / ctrl
- NumpadDecimal / after-commit / ctrl+shift
- Numpad4 (NumLock off) = Left / composing / ctrl
- Numpad4 (NumLock off) = Left / composing-selection / ctrl
- Numpad6 (NumLock off) = Right / composing / ctrl
- Numpad6 (NumLock off) = Right / composing-selection / ctrl
- Numpad. (NumLock off) = Delete / composing / ctrl
- Numpad. (NumLock off) = Delete / composing / ctrl+shift
- Numpad. (NumLock off) = Delete / composing-selection / ctrl
- Numpad. (NumLock off) = Delete / composing-selection / ctrl+shift

## RECOVERY cells (0)

The dispatch ended in the cancelled-recovery path.

None.

## Cells that could not be reached (0)

None.

## Modifier coverage

| modifier | cells |
|---|---|
| none | 870 |
| shift | 870 |
| ctrl | 870 |
| alt | 870 |
| ctrl+shift | 870 |
| ctrl+alt | 870 |

## How to read the groups

The 156 LOST cells are not 156 independent defects. They fall into four shapes, and each one is a
different question. The owner accepted them as current limits on 2026-12-24
([R53 results](windows-r53-pairing-and-soak.md#r53-results)):

| shape | cells | what it is |
|---|---|---|
| the function row while a composition is live | 96 | rule 2 is deliberately gated on "nothing composing", so with a preedit up T still claims F1–F24 and the engine hands them back. This is the stopgap's own remaining hole. |
| a Shift press | 24 | claimed by design (R39): the engine must see the press for its modifier-only binding, and a press carries no text. Listed for completeness, not as a defect. |
| the navigation cluster while a composition is live | 18 | `Insert` is claimed and forwarded in both composing states. `Home`, `End`, `PageUp`, `PageDown`, `Up` and `Down` with `Shift` in both composing states, and `Left`/`Right` with `Shift` in `composing`, are claimed because the composition gate applies, and the engine forwards the modified form. |
| the keypad with NumLock off | 18 | the same keys again, with the keypad's scan code and the extended flag clear — see below. |

No cell is LOST while nothing composes any more, apart from the Shift presses. Idle `Tab`, `Shift+Tab`, `Escape`,
`PageUp`, `PageDown` and `Insert` (and keypad `0`, `9` and `3` with NumLock off) used to be claimed whenever nothing was
composing, including right after the `Shift` toggle; since [R71](windows-stage6-plan.md#r71) fix A they are engine work
only while the buffer or the panel is non-empty, so those 48 cells are `ok`. The cost the owner accepted is in the R71
row: a user's Fcitx global hotkey on one of these keys does not fire while nothing is composing in an application that
decides from T alone.

The 64 MISSED cells are one fact: chords the shell never presents. **Fusion never presents a Ctrl
or Ctrl+Alt chord**, so every Fcitx binding on one is dead through Fusion — `Ctrl+;` (quickphrase),
`Ctrl+.` (punctuation toggle), `Ctrl+1..9` and `Ctrl+keypad 7` (candidate selection), `Ctrl+Return`,
`Ctrl+Backspace`, `Ctrl+Delete` and `Ctrl+Left/Right`, and Fcitx's own `TogglePreedit` on
`Control+Alt+P`. The four `P/ctrl+alt` cells are that last binding: the pinned source this runtime
is built from declares it at `upstream/fcitx5/src/lib/fcitx/globalconfig.cpp:171-175`, with the
default `{Key("Control+Alt+P")}` on line 174. From the CSV, only `idle`, `composing`,
`composing-selection` and `after-commit` are MISSED because the direct engine probe records
`engine_consumed=1, engine_forwarded=0` there; in `inactive` and `after-toggle` it records
`engine_consumed=0, engine_forwarded=1`, so the chord is forwarded and the cell is `ok`. A Fcitx
binding on `Ctrl+Space` does not work through Fusion; `Ctrl+Space` still switches, through Windows'
own open/close toggle rather than through Fcitx.

`RECOVERY` is zero, and that is a result rather than a gap: `PrintScreen`, `Pause`, `ScrollLock` and
`Apps` while composing never reach the Host. `routes_key` refuses a `Type::Pass` key with no keysym
before any dispatch, so the Host's `key_name` is unreachable from the key path; all four are asserted
with `dispatched=0` and `t=0`.

## The keypad with NumLock off — and a withdrawn finding

An earlier revision of this file modelled these cells as `VK_NUMPAD0..9` (0x60–0x69) and
`VK_DECIMAL`, on the belief that Windows reports the keypad's own virtual key and only the character
changes with the lock. **That is wrong, and it produced a finding that is withdrawn: the claim that
"a keypad digit with NumLock off is typed as the top-row digit" described an event the TIP never
receives.** Windows delivers `VK_INSERT` (0x2D), `VK_END` (0x23), `VK_DOWN` (0x28), `VK_NEXT` (0x22),
`VK_LEFT` (0x25), `VK_CLEAR` (0x0C), `VK_RIGHT` (0x27), `VK_HOME` (0x24), `VK_UP` (0x26),
`VK_PRIOR` (0x21) and `VK_DELETE` (0x2E), with the keypad's own scan code and the extended flag clear.
The four operators (`/` `*` `-` `+`) report the same virtual key and character in both states, so
they are the same cells and are not duplicated here.

Re-modelled, the eleven keys are 396 cells: **370 `ok`, 18 `LOST`, 8 `MISSED`**, and **each of the
ten that has a dedicated counterpart behaves exactly like it** — across all **360** paired cells
every recorded field except the key name, key class and extended flag is identical. `translate_key`
never reads the extended flag: it reaches only `modifier_identity`, which names right-Ctrl and
right-Alt in a diagnostic line. `VK_CLEAR` has no dedicated counterpart: `translate_key` gives it no
keysym, so `routes_key` refuses it before any dispatch in all 36 cells (`t=0`, `dispatched=0`) and
the application receives the key.

What the corrected cells show is the reach of an existing gap, not a new defect: `Numpad0`,
`Numpad9` and `Numpad3` with NumLock off are `LOST` wherever `Insert`, `PageUp` and `PageDown` are.

## Delta against the head before the stopgap (`0565f8b`)

The same corrected tool was rebuilt in its own worktree at `0565f8b` and run against the pinned
engine, so the delta is measured rather than inferred. The final run used product-code and tool
commit `f6e4d59742f490701d66a4a2a291753029c09dc6`; the baseline checkout was product-code commit
`0565f8b71869b659a47ffdec237e9735f5ea0ba0` with that same corrected tool source copied into its
worktree. Only the product code differs, so the verdict delta is like-for-like.

| | `0565f8b` | this head | change |
|---|---|---|---|
| `ok` | 4 488 | 4 814 | **+326** |
| `LOST` | 628 | 204 | **−424** |
| `MISSED` | 64 | 64 | 0 |
| `FALLBACK` | 40 | 138 | **+98** |

424 cells changed verdict, exactly the two rules the stopgap added plus the delivery it added:

- **326 `LOST` → `ok`**: a letter, digit or punctuation key in the engine's off state (rule 1), and
  the idle function row, Apps, PrintScreen, Pause and ScrollLock (rule 2). `F2 / idle / none` is the
  canonical cell.
- **98 `LOST` → `FALLBACK`**: the first key after the toggle into English. `N / after-toggle / none`
  commits `n` exactly once.
- **`MISSED` did not move (64 → 64)**, which is the right answer: the stopgap neither revived nor
  killed an engine binding. The Ctrl-chord cost is unchanged by this round.

The baseline run exits non-zero on its first known-case assertion (`F2 / idle / none` is `LOST`
there); it still writes its CSV and summary before that assertion, which is the delta stated as a
test.
