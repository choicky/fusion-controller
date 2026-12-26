<a id="input-indicator-design"></a>
# R76 · Windows input indicator and TIP registration

**Design and [D094](DECISIONS.md#d094) accepted 2026-12-23.** [Stage 6](windows-stage6-plan.md#r76) remains in WP7. Implementation was authorized by the owner on 2026-12-25 after R75. Both parts are merged and accepted by the owner (2026-12-26): part 1 in [fusion-windows PR #97](https://github.com/choicky/fusion-windows/pull/97), merge `ac7270f`, and part 2 in [fusion-windows PR #98](https://github.com/choicky/fusion-windows/pull/98), merge `51f7eda`. Released in [0.5.0](windows-stage6-plan.md#r59-package).

## Goal and owner inputs

Let someone looking at the taskbar distinguish Fusion's typing state from the Windows language. Give Fusion one product name and one intended home in Win+Space. Preserve access during migration.

On the 5700X with Windows 11 and installed 0.4.2+91fd1b7 the owner saw 简体 in both Shuangpin and English. Win+Space showed “Fusion Stage 3B (Real Fcitx5 Backend PoC)” under both Chinese (Simplified) and English (United States). The latter and the US keyboard both showed ENG. Microsoft Pinyin showed 拼 and WeChat IME its brand in the corresponding area. Win+Space and Left Alt+Shift worked. These observations establish neither language-list membership nor which icon Windows will display after registration.

The intended Win+Space entry is **Fusion 输入法** under Chinese (Simplified), LANGID 0804. The brand should replace 简体. Left-click toggle and right-click Settings remain future work. Shift stays inside Fusion. R29’s identifier work remains deferred.

D072's thin TIP and context fences, D084 U6, D088 storage, D089 access and D092 recovery stand. D093 covers the candidate surfaces only. No new settings, actions, default chooser, Ctrl+Shift policy, identifiers, Fcitx5, LibIME, addon or Android changes.

## Source map and invariants

Line references use fusion-windows `2939ac9a8d9ee302b2f768ce74bd9cd4c93e42da` and, for controller docs, `c299b8f46ed30c07398af32aa614b52b7e5d4c70`. Findings are from static review.

- `src/tsf/register.cpp:19-44,62,91,137-164,199-214` contains both development labels. The profile uses distinct loaded keyboard LANGIDs, falling back to the UI language on a failed or empty count. It has no icon. Keyboard, display-attribute and immersive categories are registered. No system-tray category or GUID_LBI_INPUTMODE provider exists in the TIP. Unregister repeats the layout lookup, then calls service-wide Unregister. A missing explicit removal is a risk, not proof of a surviving registration. Package cleanup also removes owned trees.
- `src/tsf/guids.hpp:9-15`, `src/tsf/guids.cpp:1-9` and `tools/package/host-state.ps1:150-159` identify the service and profile. Keep the DLL's COM identity, class mechanics, paths, stored data and settings API. Do not use translated names, file versions or icon presence as identity.
- `src/fcitx/backend.cpp:538-563,573-595,845-871,947-963` samples this context after activation and dispatch. The inactive slot can itself have a Pinyin method name. The actual binding helper prefers DefaultIM (`src/fcitx/startup_group.hpp:77-93,153-166`). Use the observed active bit before interpreting the method. A requested method or bare Shift is no evidence of a switch.
- The change queue feeds ENGINE_STATE (`src/host/host_server.cpp:1219-1244`). It suppresses repeats and is drained across clients. Never consume it for the indicator. `context_was_active` records historical activity on the dispatched key path, with a default false on inactive pass-through and candidate actions. Preserve its R44/R53/R71 meaning, including the existing cache (`include/fusion/backend.hpp:372-400`, `src/tsf/semantic.cpp:723-757,853-868`).
- Keep T/K answers, routing, modifier admission, composition, candidate operations, commits, ordering, uncertain outcomes and recovery identical. Display state is never read by any of them. U6 still declares open at activation and once per new document manager. Display never writes open/close or conversion compartments (`src/tsf/open_declaration.hpp:3-21`, `src/tsf/service.cpp:836-846,1356-1373,1768-1782,1799-1848`).
- No additional trust, pipe grant, process launch or automatic restart. No input, key, candidate, document or arbitrary method text in indicator telemetry. Record an indicator failure once per activation through existing opt-in diagnostics with a fixed technical reason. Failure cannot block activation, typing or deactivation. No process-wide theme, DPI, runtime or library changes in the application.

## Observation and wire contract

Today bind returns a Boolean and Send returns a remapped batch (`src/host/host_server.cpp:1064-1084,1129-1175`, `src/ipc/ipc_backend.cpp:129-140,202-226`). Recommend one bounded field over a method string, polling, unsolicited push or another RPC. None of those alternatives improves the identity of the sample. A string also exposes arbitrary engine names.

1. Capture a value on the engine loop from the same per-context observation as R52, **before** repeat suppression, after bind activation and each successful dispatch including forwarded keys, modifier releases and candidate actions. Return it with that call's result. Never read a global last event after unlocking. Missing observation yields unknown. Keep the log's sampling, suppression and history unchanged.
2. Step `protocol_version` **10 → 11** together in C++ and C# (`include/fusion/ipc_protocol.hpp:77,85-87,191-193`, `src/settings-winui3/FusionSettings.Core/Ipc/Wire.cs:59-66`). Keep `settings_api_version` at 5 (`include/fusion/settings_protocol.hpp:24`) and its compatibility range unchanged. The two Hello paths compare the transport version exactly. The Host returns version zero on mismatch, Settings also gets VersionMismatch. Each shipped client must refuse before use, with no downgrade, replay or mixed decoding (`src/host/host_server.cpp:405-429,607-656`, `src/ipc/ipc_backend.cpp:61-100`, `src/settings-winui3/FusionSettings.Core/Client/SettingsClient.cs:367-378`). The TIP loop tests connection liveness after Hello. Do not infer server-side disconnect from a zero reply alone.
3. Mode codes are 0 unknown, 1 inactive, 2 active shuangpin, 3 active pinyin, 4 other active. Empty or indeterminate observations are unknown. Reserved codes display as unknown. After the unchanged incarnation envelope, BindResponse contains the acceptance byte followed by one mode byte (zero on refused bind). The first accepted bind thus supplies state before any Send. Keep Reset and Unbind Boolean replies. For SendResponse use bit 0 of the existing activity byte for the legacy Boolean and bits 1–7 for the independent unsigned mode code. Mask them separately, never interpret the whole byte as truth. This preserves the 65,536-byte limit even for a formerly full reply. Appending a byte would otherwise displace payload or require a larger limit. Keep every other field and the exact end check (`include/fusion/ipc_protocol.hpp:595-649`).
4. A valid reply with an unavailable observation still succeeds. A malformed frame, missing required byte, excess data or wrong envelope follows existing protocol failure handling. No display failure turns a successful key into Reject. Keep pre-write forwarding and uncertain/post-write rejection distinct. Never use a refused bind, rejected batch, synthetic transport forward or stale reply to set a mode.
5. Associate the bind sample with the exact outstanding request and accepted binding. Accept Send samples only for the matching session, binding including generation, stimulus, Host incarnation and connection generation. Publish only for the current focused top context on its TSF thread. Recheck identity after re-entry. Discard on eviction, teardown, unbind or link invalidation. Rebind replaces the sample. Invalidate on reset until another sample. No background connection probe (`src/tsf/semantic.cpp:205-215,245-299,1143-1170`, `src/tsf/service.cpp:1325-1348,1402-1448,1542-1555`).

## What the user sees

On each event resolve focus first, then apply the first matching condition. The registered brand is independent of the mode. A Ctrl+Space reopen, restored foreground or newly available context re-evaluates the underlying mode without guessing a toggle. “Brand only” means Fusion supplies no mode glyph. Windows owns the final layout.

| Situation | Mode and time of change |
|---|---|
| Another IME selected or Fusion deactivated | Withdraw Fusion's item on deactivation. Never cover the other IME. |
| Ctrl+Space closed, even before first key | 英 on the observed close. On reopen recompute from eligible current evidence. No forced activation. |
| Host absent, restarting, incompatible or link lost | 英 as soon as disconnection or refusal is observed. An idle failure may remain invisible until the next normal operation. Resume from the new accepted bind. |
| Sensitive/password, disabled, empty or missing context | 英 when the block or absence is known. Unknown InputScope does not prove a password. Use existing policy facts without requesting text, creating an edit session or changing admission. |
| New eligible context without a sample, unknown observation or active unsupported method | Brand only until known. Avoid claiming English for an unknown active engine. |
| Inactive, including Shift to English | 英 on the actual reply, even if the off slot is named pinyin or shuangpin. |
| Active shuangpin or full pinyin, including Shift back | 双 or 拼 respectively on bind or the corresponding reply. A dropped release leaves the observed state alone. |
| Focus changes between windows or stack members | Re-evaluate the rows above on thread/document focus and push/pop. Use only the destination's still-valid sample. A lazy context waits for its ordinary bind. Never borrow the previous window's glyph. |

英 is a display fallback. Reconnect admission and recovery fences still apply, including a key held for cleanup (`tests/stage3c.cpp:150-162,1754-1773`). Neither closing nor disconnection promises immediate delivery of every key. Observe policy changes on existing notifications or the next normal policy observation. A focus change alone does not query the engine. Settings can refuse a switch during composition (`src/fcitx/backend.cpp:1105-1164,2475-2503`). A successful change becomes visible on the next valid sample for that context, often the next dispatched key or a bind on renewed use. A key handled entirely by the application supplies no sample.

## Windows presentation

Use a TSF [language-bar button](https://learn.microsoft.com/en-us/windows/win32/api/ctfutb/nn-ctfutb-itflangbaritembutton) with GUID_LBI_INPUTMODE. Supply accessible text for the effective state. Clicks and menu callbacks do nothing in Fusion. Windows retains its own switcher. Add at activation, notify the advised sink once per effective icon/text change, never per identical reply. Re-evaluate visual resources on observed theme, contrast or scale changes and on the next icon request. No notification for an unchanged rendering. Keep the mode provider independent of candidate-window lifetime. On failure leave system fallback available. Unadvise, remove and release on partial startup, deactivation and teardown, including repeated activation and reentrant callbacks. Break sink references and discard pending notifications. A [GetIcon](https://learn.microsoft.com/en-us/windows/win32/api/ctfutb/nf-ctfutb-itflangbaritembutton-geticon) result belongs to the caller for DestroyIcon. Return an independent owned handle. Release private copies and any drawing objects and never destroy shared resources.

Keep the three existing categories. Recommend adding GUID_TFCAT_TIPCAP_SYSTRAYSUPPORT symmetrically with its removal, as in [SampleIME registration](https://github.com/microsoft/Windows-classic-samples/blob/main/Samples/IME/cpp/SampleIME/Register.cpp). [Profile capabilities](https://learn.microsoft.com/en-us/windows/win32/api/msctf/ns-msctf-tf_inputprocessorprofile) also describe this flag for non-immersive services. Its absence alone does not establish the cause. Compare immersive alone with both on device. Take no secure-mode, conversion or general AppContainer capability from the sample. See [SampleIME language bar](https://github.com/microsoft/Windows-classic-samples/blob/main/Samples/IME/cpp/SampleIME/LanguageBar.cpp) for lifecycle context. No borrowed third-party artwork or code.

Follow [Microsoft's IME guidance](https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements). Embed 32-bit alpha ICO families in the TIP DLL at 16, 20, 24, 28, 32, 40 and 48 px. [RegisterProfile](https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfinputprocessorprofilemgr-registerprofile) gets the installed DLL path and matching brand icon index. Use a bold black Fusion F on a white tile with a half-opacity one-pixel black edge. The mode glyphs follow the taskbar theme (owner, 2026-12-26): dark on a light taskbar, white on a dark one, without an outline. The guidance's white type with a half-opacity black outline was hard to read on a light taskbar. Read the theme from `SystemUsesLightTheme`, never from the app theme, which can differ. A missing or unreadable value means a dark taskbar. The outlines of the three glyphs come from Noto Sans CJK SC Medium (OFL 1.1), rendered for each size. The font is not shipped, and the source is recorded beside the icons. Use system foreground/background in High Contrast for dynamic glyphs and verify the static monochrome brand in both contrast polarities. Keep the state legible without colour. Target the shell's small-icon scale (16/20/24 px at 100/125/150%, 32 at 200%), allow system scaling where the taskbar DPI is unavailable. Secure desktop is outside scope.

In D089 SearchHost use the same state and embedded icons with existing access. If theme or TSF presentation is unavailable, use the monochrome default or let Windows show its fallback, possibly 简体. Typing stays independent. An already loaded old DLL supplies no new mode item and cannot talk to a v11 Host. The shell may refresh its brand or name separately. Restart the application or sign out for shell holders, then verify the effective DLL and a matching handshake.

## Registration and cleanup contract

**One identity.** A Fusion entry is a TSF input-processor profile with both CLSID `{8B7C4A90-5E2D-4B1F-9A31-6C0F42D1E7A4}` and profile GUID `{D4A1F6B2-3C58-4E77-8A90-1B5D9C06E4F1}`. Parse a complete four-hex-digit LANGID followed by a colon and those two braced GUIDs in a list token. Compare parsed values, independent of hex case. Language determines eligibility, never identity. Reject prefixes, substrings, other GUID pairs, keyboard IDs and malformed tokens. Report ambiguous records. All operations and inventory use this same predicate and the existing identity source. Test agreement across languages and native/package definitions.

**What an installed machine shows (7700, 2026-12-26, build `7b19ebb`).** Fusion is registered in the machine store and enabled in the user store under both 0409 and 0804. The user's language list holds only `zh-Hans-CN` with two input methods and **no Fusion token**. The US layout is loaded without being in the list. Chinese Fusion is offered and used without a list token. So the second Win+Space entry comes from the extra registration alone. The uninstaller already removes the complete machine and user TIP trees of this service, whatever the language (`tools/package/uninstall.ps1`, `tools/package/host-state.ps1`).

**Scope.** Use only the installer account's own current-user state. When a different administrator supplies elevation, report the account mismatch, skip personal changes for either account and preserve any legacy access that cannot be verified. Do not load another hive, impersonate, repair an HKCU COM override or claim success for another user. Machine registration is shared. Report that other accounts may need their own check (R32). Keep the effective-DLL and foreign-install safeguards. Never remove unrelated profiles, classes or categories.

| Independently inventoried before and after | Complete install or upgrade | Complete uninstall |
|---|---|---|
| Machine service, categories, registered language/profile pairs and DLL | Intended DLL, categories, name and brand, only 0804 for this pair | No owned service registration, categories, COM class or profile remnants |
| Current user's TSF state | Enabled 0804 actually offered, no legacy pair under another language | No Fusion enablement or residual owned TIP state |
| User language list | Never written. A non-0804 Fusion token is reported with instructions. | An exact 0804 token is removed as today. Any other Fusion token is reported. |

Inspect all registered languages, including those of unloaded keyboards. Use exact [UnregisterProfile](https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfinputprocessorprofilemgr-unregisterprofile) targets. Do not unregister the whole service on upgrade. Re-read each store independently. An unintended survivor or an unreadable store is reported as incomplete, never as clean. Cleanup failures do not fail installation or removal. Existing unrelated installation failure rules stand.

### Install, upgrade and repeat runs

1. Register and enable the 0804 profile first, whatever keyboards are loaded. Create no other language registration. A fresh installation without Chinese therefore offers no Fusion choice until the user adds Chinese.
2. Remove a non-0804 registration of the exact pair only when all of these are read back for the installing account, which must be the signed-in user: the effective DLL is the installed one, the 0804 profile is registered in the machine store and enabled in the user store, the user's language list contains Chinese (Simplified, China), and the default input method override is not a non-0804 Fusion entry. Establish the override from the user's stored setting. On the 7700 `Get-WinDefaultInputMethodOverride` failed with a generic error, so an error from that command proves neither an override nor its absence. A stored setting confirmed absent means no override. Any condition that stays unknown keeps everything.
3. For each such language call UnregisterProfile for the exact pair, then re-read both stores. If the user's enablement for that exact pair and language remains, delete only that key. Leave every other profile, class and category alone.
4. When a condition is not met, keep the legacy entry, continue and tell the user why. Without Chinese: “请在 Windows 设置的‘时间和语言’中添加中文（简体，中国），然后按 Win+Space 确认能选到 Fusion 输入法，再重新运行安装程序。” With a legacy default: ask the user to choose Chinese Fusion in Windows Advanced keyboard settings and rerun setup.
5. A repeat run starts from fresh evidence. A downgrade can recreate the extra registration, and the next upgrade removes it again. Win+Space and running applications can lag until sign-out. Never sign the user out, switch the active input method or change the default.

### Uninstall

Uninstall removes every exact Fusion registration, regardless of the loaded keyboards. No Chinese guard applies. Keep the foreign-install protection. Leave the default override unchanged and report it when it names Fusion.

### No language-list writes on install

The accepted design had allowed removing list entries after a device trial. The device state above shows none to remove, so install and upgrade do not write the list, and that trial is not needed. If a machine with such a token turns up, it is reported and handled under a new item.

## Change inventory and implementation order

[R75](windows-candidate-refresh.md#candidate-refresh-design) is complete. Its regression work and presentation changes keep protocol 10. Reuse read-only appearance, contrast and DPI observation and resource-lifetime tests where applicable. The taskbar and application can have different themes. Do not share panel colours, window ownership, tray signalling or key handling. Keep the version step in R76 only.

<a id="r76-delivery"></a>
Take the performance and key baseline first. Deliver in two parts, each with its own pull request and owner trial.

- **Part 1, indicator.** Items 3 and 4 below, plus the additive half of item 2: product name, brand icon, icon resources and the system-tray category with its symmetric removal. It keeps the present language registrations, removes no entry and calls no language-list API.
- **Part 2, registration cleanup.** Item 1 without the language-list trial, then the rest of item 2.

Part 1 changes no user setting, so it does not depend on the proof in item 1. The items are:

1. **Inventory.** Report all languages of the exact pair in `tools/package/host-state.ps1` and `tools/test/snapshot-install-state.ps1`, and tell unreadable from empty.
2. **Registration and package.** In `src/tsf/register.cpp:62,91,137-164,199-214` replace both visible descriptions, the loaded-layout loops and null icon. Add DLL icon resources. Coordinate install and uninstall, preserving migration order. `tools/tsf/profile.cpp:98-133` assumes the current layout for activation and fallback enumeration. Target 0804 explicitly for Fusion in the manual tool, restore the saved original and retain non-Fusion fallback. No typing-time language switch. `tools/tsf/check-state.ps1:5-18` already walks languages. Keep the registration wrappers and module proof independent of names (`tools/package/walkthrough-assertions.ps1:5-9`). No existing build or test selects Fusion by its development label. Controller references are `docs/windows-stage6-plan.md:169,220-223`, `docs/ROADMAP.md:127` and `docs/windows-daily-use.md:850-851`. WP4 descriptions (`docs/windows-stage6-wp4.md:523,713,893-896`) and dual-language package snapshots remain historical evidence.
3. **Wire together.** Update backend result types, Fcitx frontend observation, Host bind and send, IPC codecs and client, and the C# transport literal atomically. Preserve diagnostics and version refusal. Verify isolated compatibility before UI.
4. **TIP.** Keep mode per semantic binding in `src/tsf/semantic.cpp` and its declarations. Project the current eligible context in `src/tsf/service.cpp`. Add the display item and resource ownership on that activation's thread. Finish the matrix, timing, package and manual comparisons.

### Existing assertions and fixtures

| Location at the Windows pin | Old meaning | New meaning and reason |
|---|---|---|
| `tools/package/tests/registration-state.tests.ps1:225-230` | No registry escape or language-list call from install.ps1 | Keep registry prohibition. The prohibition stays complete, including language-list calls. Legacy removal runs through the DLL's own registration code and one exact-key helper in `host-state.ps1`. |
| `tests/stage4a_ipc.cpp:476-485` | Batch round trip preserves identities, disposition and operations | Retain all and assert the historical Boolean and new mode independently to catch bit contamination. |
| `tests/stage4a_ipc.cpp:540-565` | Out-of-range cursor must fail. Handwritten payload omits even the historical byte. | Keep rejection. Supply a valid current header and otherwise valid page with a passing control so the cursor causes failure. |
| `tests/stage4a_ipc.cpp:1197-1201,1645,1708` and `tests/stage4b_reconnect.cpp:610-614,638,670-674,691` | Boolean-only mock bind enables loopback, idle and fencing cases | Supply the v11 bind result. Same successful bind and subsequent assertions, no weakening of incarnation checks. |
| `tests/stage4a_ipc.cpp:2759-2767` | Labels say “v4” but connect, bind and send use the current client alongside Settings | Correct the three messages to same-version TIP coexistence. No claim that v4 is accepted. |
| `src/settings-winui3/FusionSettings.Core.Tests/ProtocolVersionTests.cs:43-53` | Parsed C++ literal equals the C# literal, currently 10 | Same equality at 11. Keep independent API tests and mismatch assertions. |

No other assertion needs a new meaning. Keep the package write-site restrictions (`tools/package/tests/registration-state.tests.ps1:116-171`), packet bounds and trailing-byte rejection (`tests/stage4a_ipc.cpp:488-499,739-742`) and all key assertions.

## Acceptance evidence

Automated tests use isolated clients, endpoints, identities, owned windows, synthetic registry roots and in-memory language lists. No installed tray, Host, registration, user preferences or real list API. Static package checks use source or fixture resources. Real system changes belong only to the owner checklist.

- **Wire.** First bind independently returns 双 and 拼 for their respective fixtures. Real accepted Shift release changes to 英 and back. Refused release, repeated samples and ordinary forward preserve correct state. Test Settings changes and refusals, two differently toggled contexts, candidate actions, reset, eviction, same-Host reconnect, Host replacement, late responses and stale ownership. Both historical bit values survive every mode, including reserved codes. Check truncation, full-bound frames and unchanged operation bytes. Exercise 10↔11 refusal both ways for TIP and Settings, matching 11 success and C# constant parity.
- **Display.** Exercise every table row and transition, including focus before first key, unchanged glyph across focus, blocked fields and delayed discovery. One update per real visible change and zero for repeats. Check all icons and DPI/contrast changes. No side effect on click. Inject registration, icon, notification and sink failures. Activation, typing and shutdown still work. Count one diagnostic at most per failed activation lifetime, no content. Repeated activation/deactivation returns COM, sink, USER and GDI counts to baseline.
- **Package.** Prove exact labels, brand lookup, categories and GUIDs, 0804-only creation, and complete removal without English loaded. With both languages and all conditions met, remove only the other languages of the exact pair. Test each unmet or unreadable condition alone and require that everything is kept and guidance is shown. Cover other GUID pairs, different casing, several extra languages, zero extra languages with zero writes, a leftover user enablement, repeat runs and a failed removal that does not fail setup. Compare all unrelated entries before and after.
- **Typing and cost.** Record the existing key matrix byte for byte before changes. Compare identical inputs on the same machine, release configuration, engine profile, application, DPI and workload. T/K, composition, commits and candidates must match. Account individually for any wire differences solely by the added field and Hello version. Measure per-key time before and after with identical warm-up, repetitions and diagnostics, including unchanged modes, transitions and both contexts. Report sample counts, median, p95, p99 and worst case, investigate regressions and show no extra IPC.

### Owner checklist

- [ ] Windows 11 and supported Windows 10, light and dark taskbars at **100%, 125%, 150%** plus High Contrast. Repeat in Notepad, Word, Notepad++, Firefox and the taskbar search box. Record actual DLL, OS, scale, screenshots without user content, brand and glyph separately. Compare old and new on the same machine. Only this check can prove **简体 is replaced**.
- [ ] Verify all three glyphs, focus across two differently toggled windows, blocked fields, Ctrl+Space before and after first key, Settings change timing, Shift without language change, inert mode clicks, Win+Space and Left Alt+Shift. Stop and restart Host, check reconnection and mixed DLLs before and after sign-out.
- [ ] Record the registrations of both stores, the language list, the default and the Win+Space entries before the upgrade, after it and after sign-in. Chinese Fusion types, English Fusion is gone, the US keyboard and all other methods are unchanged.
- [ ] Before the release, run the round trip of [§8.1](windows-stage6-plan.md#windows-release-uninstall-check).
