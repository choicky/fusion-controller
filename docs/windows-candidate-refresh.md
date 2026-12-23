<a id="candidate-refresh-design"></a>
# R75 · Windows candidate window refresh

**Proposed design only.** [Stage 6](windows-stage6-plan.md#r75) remains in WP7. Implementation needs a separate owner instruction after [R53 data collection](windows-r53-pairing-and-soak.md#r53-measurement-design) ends and the proposed decision is accepted. This document neither changes the installed product nor accepts D093.

## Goal and scope

Make the candidate window follow Windows appearance and give the user a direct way to open Fusion Settings while composing. Keep typing predictable across displays and focus changes. The only other intended changes are the three owner-authorized corrections below. Windows candidate presentation, its tray request and the approximate preview are the whole scope. Exclude the taskbar input-mode indicator, toolbars, animation, skins, new settings, single-instance work, Android and all engine changes (fcitx5, LibIME and addons).

## D093 — Proposed · System appearance and a Settings entry on Windows candidates

> Allow the Windows candidate panel and full-text box to follow the system light or dark appearance, accent and High Contrast. Lift the Stage 6 §7.4 theme deferral only for these surfaces. Extend the presentation scope beyond D088 without adding any preference, store or engine policy. Keep the user's candidate font and layout precedence.
>
> Add one explicit user trigger to the tray actions bounded by D084 U7 and D092. A candidate-window gear may ask a compatible running FusionTray for the same user and session to perform its existing Settings action. Only the tray may open or raise Settings for this request. The TIP never starts a process. The request carries no input or arguments and grants no other command. Without that tray the gear is hidden.
>
> Keep D089 access, D090 ownership and visibility, and the existing focus rules. Status and recovery never take focus. FusionTray remains the sole automatic Host restarter with unchanged detection, limits, logging and startup rules. No Host message, protocol change or configuration change follows from the gear itself.

Acceptance and entry in [DECISIONS](DECISIONS.md) belong to a follow-up. D088 itself granted no theme or font work. D085's storage boundaries and the unfrozen renderer location in [architecture §16](windows-architecture.md#16-candidate-ui--unfrozen) stand.

## Evidence and design clarifications

Line references use fusion-controller `d155d98b659f9371bc996fc5d8fb6dfe8b7dbeb0` for docs and fusion-windows `2939ac9a8d9ee302b2f768ce74bd9cd4c93e42da` for product and tests. These are source observations. No Windows run is claimed.

1. **Font authority.** `docs/DECISIONS.md:659-697` permits the D088 presentation store for layout, with engine hints first. R39 added family and point size through it (`docs/windows-architecture.md:850`). `src/tsf/candidate_view.cpp:180-213` uses the projected font, default Microsoft YaHei UI 11 pt, range 6–48 pt, with system substitution and last-resort GUI font. Keep this path.
2. **Cap scope.** R42 (`docs/windows-architecture.md:855-866`, `src/tsf/candidate_layout.hpp:227-242,271-300,362-395,419-429`) caps horizontal and scroll cells individually. Vertical grows to the work-area limit. R42 supersedes the original R40 uniform-width description.
3. **Disabled controls.** `src/tsf/candidate_layout.hpp:351-355,385-388,404-407,476-480,494-503` makes only available arrows actionable. Keep the empty disabled hit rectangles. A disabled icon has paint geometry only.
4. **Focus.** The current click route reaches candidate dispatch (`src/tsf/candidate_view.cpp:902-911`, `src/tsf/service.cpp:2445-2469`). The gear bypasses it. If Settings then takes focus, thread foreground loss hides pages and document focus loss hides the previous document's page. Focus alone preserves semantic identity, binding, composition and projection. A later admitted dispatch can present again. The application can independently end composition, as observed in Notepad. Focus-out may flush an already armed R51 reset once and schedule pending cleanup (`src/tsf/service.cpp:948-963,1375-1397`, `docs/windows-daily-use.md:187-217`).
5. **Decision boundary.** The tray already opens Settings on left click and menu command (`src/tray/main.cpp:361-368,380-384`). D093 adds the trigger and system appearance only. D084, D089, D090 and D092 remain binding (`docs/DECISIONS.md:555-566,704-747,771-796,872-929`).
6. **Allocation.** R75 and D093 were free at the controller base. All three corrections belong to R75.

## Invariants

- Preserve candidate content, order, identity, labels' meaning, comments, placeholders, selection, partial selection, committed text and key handling. Preserve paging except for correcting stale capacity. Keep the engine's layout hint, page size, cursor, column retention and short-row clamp, number keys on the current row only and global selection across visible rows. In automatic scrolling, start on one row, expand after next-page, step by engine page without wrapping and reset on new input (`docs/windows-architecture.md:852-853`). No synthetic keys, extra stimulus, configuration writes or new preferences. Keep `protocol_version` 10 and `settings_api_version` 5 (`include/fusion/ipc_protocol.hpp:77`, `include/fusion/settings_protocol.hpp:24`).
- Keep D090 for every client. Each probe resolves the document view window, then thread focus, then unowned topmost if neither exists. Preserve `WS_EX_TOOLWINDOW`, `WS_EX_NOACTIVATE`, `WS_EX_TOPMOST`, every raise at `HWND_TOPMOST` without activation, mouse and pointer activation refusal, owner destruction and `EVENT_OBJECT_IME_SHOW`, `EVENT_OBJECT_IME_CHANGE`, `EVENT_OBJECT_IME_HIDE` on the corresponding transitions. Never revive a dismissed page or use a dead handle (`src/tsf/candidate_view.cpp:145-177,336-349,407-412,913-947`).
- No process-wide appearance, DPI awareness or library state changes in the application hosting the TIP. Restore borrowed drawing state. Release owned GDI objects, DCs, handles and notification subscriptions on replacement, failure, destruction and teardown. Never delete stock objects. No user text, candidate content or key content in logs or the request.
- Keep both windows inside the target work area and disjoint. Use the same font, literal text, formatting and final rectangle for measurement, clipping and painting of every text run. A fitting candidate is never ellipsized. Never shrink the user's text to fit.

## Three existing defects and required counterexamples

Static review found the following defects. **None has been reproduced at run time.** For each, use only test-owned windows and isolated state. Demonstrate the specified failure on 2939ac9 and pass on its own fix. If a test cannot reproduce the defect, report that result and leave the corresponding code unchanged. Retain the positive and negative controls even where they already pass.

| Existing defect and source | Required before/after test |
|---|---|
| **Hidden popup can return.** `src/tsf/candidate_presentation.hpp:41-45` clears deferral. `src/tsf/candidate_view.cpp:303-311,848-855,228-244,411` retains the page on hide and can show it on `WM_DPICHANGED` based only on cached content and a recursion guard. | Show a nonempty page, hide through the focus path, then deliver `WM_DPICHANGED`. Expect a spurious show before the fix. Afterwards panel and detail stay hidden, with no show event or actionable stale page. A visible control reflows. A deferred control waits for an anchor and appears on resolution. Repeat hidden cases for each notification below. |
| **Reposition can retain the previous owner.** `src/tsf/service.cpp:386-398,573-585,2425-2443` stores the probed owner but delivery through `src/tsf/candidate_presentation.hpp:59-83` shows directly, bypassing the owner comparison in `src/tsf/candidate_view.cpp:145-157`. | Show under A. Between probe and delivery of the queued reposition let the latest probe resolve B, keeping A alive. Before the fix expect A to remain. Afterwards verify actual owner B, current anchor, visible topmost page, no activation, and survival of A's destruction. Repeat with a deliberate hide before delivery. It must stay hidden throughout, even if ownership changed. Also exercise deferred first placement and no-owner fallback. |
| **Next stimulus can carry stale rows.** Only `src/tsf/service.cpp:2360-2364` copies capacity after showing. Direct DPI and posted placement bypass it. `src/tsf/semantic.cpp:359,471,531,606` sends the saved value and `src/fcitx/backend.cpp:166-175,928` uses it for grouping. | While a scroll page is visible, change effective DPI enough to change measured capacity, e.g. five to two. Confirm the measurement changed. Observe no send on reflow. On separate runs capture the next key and candidate action at the isolated backend. Expect the old value before, the final measured value after. Repeat in reverse, after posted placement and with two changes before dispatch. Verify actual grouping. |

Existing tests isolate only parts of these paths. `tests/candidate_window_ownership.cpp:181-188,281-297` checks explicit recreation and posted hide refusal. `tests/candidate_window_layout.cpp:1331-1346` checks local capacity. `tests/candidate_auto_scroll.cpp:55,316-343` supplies capacity itself. Exercise the missing transitions through the product decisions.

### Live changes and path inventory

Apply three rules at delivery, including nested corrections. **Visibility** comes from the current live context and generation, never cached content. Preserve eligibility across recreation of a visible window, subject to a later hide or teardown winning. On notification, only a page deferred solely for a missing anchor may first appear upon valid anchor resolution. **Ownership** after any eligible reposition matches the latest probe. **Capacity** after every visible measurement, including first deferred placement, is the last completed measurement for that context and accompanies the next existing key or candidate action. Repainting alone neither changes capacity nor sends anything.

| Path | When it takes effect |
|---|---|
| Normal presentation after key down, release or candidate action (`src/tsf/service.cpp:1135,1226,1276,1310,2468,2313-2364`) | A fresh admitted projection may show a page. Recheck appearance and tray, resolve anchor and owner, remeasure and place. Empty hides. Keep R46 last-good anchor and no-anchor deferral. Saved font changes still wait for the next projection. |
| TSF `OnLayoutChange` → read-only reprobe → posted reposition (`src/tsf/service.cpp:634-639,2393-2443,573-585`, `src/tsf/candidate_view.cpp:895-901`) | Preserve admission, session and delivery checks, deferred flag clearing on hide and refusal diagnostics. Use the latest eligible page, anchor and owner on delivery. Retain the outstanding-session flag across hides (`src/tsf/service.cpp:2174-2185`). |
| DPI notification, display or work-area change, anchor moving monitors, and actual-window DPI correction inside show (`src/tsf/candidate_view.cpp:216-259,848-855`) | Recompute on delivery for a visible page, including detail placement, font and hit geometry, using the effective window DPI within the application's awareness. Keep bounded correction. Hidden or deferred pages use fresh measurements at their next legitimate show. |
| Theme, accent, system colours, High Contrast or tray availability | Refresh visible surfaces together on notification at the next UI repaint. Recheck on each show and before dispatching a gear click. Invalidate stale hit geometry. Colour alone needs no movement. Any geometry change follows all three rules. Hidden pages wait. |
| Paint, pointer, leave timer and wheel (`src/tsf/candidate_view.cpp:512-546,639-652,669-712,734-824,837-847,857-894`) | Paint consumes current geometry. These pointer paths may show, move, scroll or dismiss the owned detail only while its panel remains visible. They never place the panel, change its owner or publish rows. |

The current panel handler (`src/tsf/candidate_view.cpp:837-951`) has no separate theme, accent, High Contrast, display or work-area handlers. The timing above is required of the refresh.

## Appearance and layout

### Owner-approved mockup · 2026-12-21

The palettes, system appearance, rounded accent selection, smaller dotless index, drawn chevrons, separator and tray-dependent gear are fixed inputs. No theme picker. The layouts beyond horizontal and the index scale below are recommendations.

| Surface | Panel | 1 px border | Text | Index |
|---|---|---|---|---|
| Light | #FBFBFB | black at 8% | #1A1A1A | #8A8A8A |
| Dark | #2C2C2C | white at 8% | #F2F2F2 | #9E9E9E |

Follow the system. Aim for about 10 px outer corners, a soft shadow and about 6 px inner padding at 96 dpi. Scale once and tune by measurement. On Windows 11 use the rounded panel and shadow where available. On Windows 10 or whenever either effect is unavailable, keep the same border, spacing, icons, rounded selection and colours with square outer corners or no shadow as necessary. Never require a compositor effect for legibility.

Draw the selected candidate as a rounded opaque block in the current system accent. #0067C0 and #4CC2FF are examples only. For **all** text on the block, including index and comment, choose whichever of black and white gives greater contrast. For sRGB channels normalized to 0–1, linearize with `c/12.92` up to 0.04045 and `((c+0.055)/1.055)^2.4` above. With linear `L = 0.2126R + 0.7152G + 0.0722B`, compare `(L+0.05)/0.05` and `1.05/(L+0.05)`. Their product is 21, so the larger is at least √21 > 4.5. If accent alone is unavailable use system selection colours instead.

High Contrast overrides both palettes. Use system colours only, including detail, scrollbar, indicators and controls. Use Window/WindowText for canvas and normal text, Highlight/HighlightText for selection, GrayText for disabled arrows and WindowText for outlines and enabled icons. Preserve the system pair, suppress decorative transparency and shadow. In taskbar search (D089), unavailable theme data falls back to light unless High Contrast is known active. Unavailable tray access hides the gear. Neither failure affects candidates. No extra AppContainer grant or immersive-specific placement.

### Geometry and actions

Today the panel paints white, uses text arrows and draws label and candidate together (`src/tsf/candidate_view.cpp:415-475`). Split the index visually. Derive its smaller size from the user's font, initially about 80%, and measure it independently. Drop only the final ASCII dot of a decimal index for display, including in detail. Preserve digits, empty labels and arbitrary non-index labels exactly. Never infer numbers from positions or mutate the projection (`src/fcitx/candidate_projection.cpp:149`).

As in `src/tsf/candidate_layout.hpp:60-63,195-219`, keep auxUp followed by panel preedit on the upper line, auxDown on the lower, above candidates. Each present line consumes one row and clips within its own budget. Auxiliary-only panels stay visible and non-selectable, without candidate controls. Empty panels stay hidden. Preserve one space before a comment, show it only beside a complete main text, and give candidate text priority. Measure the index, gap, body and comment at their drawn sizes. Reserve the inset once on each side. Cap body plus comment at the measured width of eight 中 in the candidate font where R42 applies, adding only that cell's index and gap outside the cap. The work-area share can be tighter. Mark actual overflow for detail.

Draw previous and next as chevrons, dim unavailable directions, then a thin separator and the gear at the far right. Omit both separator and gear without a compatible tray. Keep distinct half-open targets, rectangular even within rounded highlights. Empty space, gaps and separators have no action. Hidden rows and placeholders retain their indices and empty rectangles. A hidden-row bar inside top or bottom padding indicates more rows in that direction, adds no action and never obscures text (`src/tsf/candidate_view.cpp:477-506`).

| Arrangement | Recommended placement | Alternative and cost |
|---|---|---|
| Horizontal | One row of candidates followed by the right-aligned control group. Budget both icons and any gear before sharing remaining width. | A separate footer adds height and departs from the mockup. |
| Vertical | Keep one column and its cursor-following viewport. Group controls at the right of the existing band above candidates, below auxiliary rows. | A right-side strip throughout trades candidate width for height and clips long vertical text sooner. |
| Automatic scrolling | Same band above the grid even on the first single row when paging is available. Preserve aligned column starts, widest cell across all projected rows per column, individual cell widths and a short last row. | A footer below the grid moves as the list expands. An added row changes Host grouping. |

For vertical and scrolling, when neither direction is available there is no existing band. Put the group beside the first visible row with its width reserved, including both dimmed icons. Never charge a new row. Under width pressure reduce decorative gaps first, preserve disjoint targets and use the remaining cell budget. Keep the panel below the anchor or flip above and bound to the work area. The detail box uses the same appearance and typography. Keep keyboard highlight and hover access, delayed pointer crossing, wrapping at the final placed width, wheel access through the last line and visible scroll position. A fitting box is click-through. A scrolling box takes the wheel and ignores clicks. Prefer below, above, right then left, otherwise the largest disjoint band, hiding detail if none exists (`src/tsf/candidate_layout.hpp:519-579`, `src/tsf/candidate_view.cpp:555-652,795-820`).

### Capacity budget

`src/tsf/candidate_layout.hpp:143-155,195-210,255,319-326,356-358` gives scroll row height `r = tmHeight + 2 × max(2, floor(3 × dpi / 96))`, bottom allowance `m = max(3, floor(6 × dpi / 96))` and capacity `clamp(floor((H − m)/r) − a − p, 1, 5)`. Here `a` counts present auxiliary lines and `p` is 1 when either paging direction exists, otherwise 0. Ordinary horizontal and vertical pages report zero, distinct from vertical visible rows.

**Calculated fixtures, before → proposed**, in device pixels with a pager and no auxiliary rows. Point size alone cannot determine GDI `tmHeight` (`src/tsf/candidate_view.cpp:197-201,273-280`). Use explicit reference heights of 20 and 75 at 96 dpi from the layout tests (`tests/candidate_window_layout.cpp:750,1321-1325`), scaled with integer truncation. These illustrative inputs require verification against measured Windows results.

| pt | Scale | Line | r | m | H = 600 | H = 1080 |
|---|---|---|---|---|---|---|
| 11 | 100% | 20 | 26 | 6 | 5 → 5 | 5 → 5 |
| 11 | 150% | 30 | 38 | 9 | 5 → 5 | 5 → 5 |
| 11 | 200% | 40 | 52 | 12 | 5 → 5 | 5 → 5 |
| 48 | 100% | 75 | 81 | 6 | 5 → 5 | 5 → 5 |
| 48 | 150% | 112 | 120 | 9 | 3 → 3 | 5 → 5 |
| 48 | 200% | 150 | 162 | 12 | 2 → 2 | 5 → 5 |

Keep the same vertical budget for **every** font, auxiliary count and pager state. Fit border and padding inside existing allowances, reducing decoration before losing a row. The minimum of one is no proof of fit. At 600 px, 48 pt, 200% with two auxiliary lines and a pager, four full rows plus margin would need 660 px in this fixture. Compress the controls into the existing height (use the side placement if necessary), keep both text rows and one candidate row, and retain the original capacity ceiling. Verify actual fonts and all thresholds on Windows before and after. Any reduction requires owner decision before proceeding.

## Settings request contract

- FusionTray owns availability for its ready lifetime in the current user × session. The tray singleton and hidden window already exist (`src/tray/main.cpp:462-500`). Neither alone proves compatibility. Recommend a private, versioned, asynchronous, payload-free request scoped to the same installation version, user, session and live tray instance. A generic tray menu command cannot establish these properties. Define shared names once in `include/fusion/`, following the single naming authority illustrated by `include/fusion/host_health.hpp:4-8`. Never reuse Host health, stop or claim objects.
- The TIP only observes availability and requests Settings on a deliberate gear click. The input path never waits for the tray. The TIP sends no executable path, arguments, document, key or candidate. It cannot start a process or call the Host for this action. Reject unknown identity, incompatible version, access denial and stale instances. Tray shutdown withdraws availability. A TIP reference cannot keep it advertised. On exit after drawing, consume the stale click without retargeting it to a candidate, remove the gear and separator, and drop the request. Never replay into a replacement tray. A fresh compatible tray becomes eligible on refresh. No fallback launch or permission change.
- The tray alone handles a valid request like its explicit Settings action. It chooses its packaged executable and matches exact path, session and production endpoint. Restore or raise an identifiable window, flash on foreground refusal, otherwise use the existing launch guard (`src/tray/main.cpp:210-268`, `src/tray/settings_window.cpp:57-84,148-190,197-215`, `src/tray/settings_window.hpp:91`). Repeated clicks do not launch another process while a launch is in flight within 15 s or an identifiable window exists. Failed or exited launches remain retryable. **Known limit** — after 15 s a still-starting process without an identifiable window can be launched again. No single-instance guarantee. Settings' own normal Host interaction remains independent.

## Existing assertion inventory

The following is the complete proposed change to appearance expectations, including assertions whose helper or expected input changes. Keep independent measurements and existing tolerances. Each line group names the assertions it affects.

| Test and lines | Old expectation | New expectation and reason |
|---|---|---|
| `tests/candidate_window_layout.cpp:324,338,1230,1255` (helper `tests/candidate_window_layout.cpp:278`) | A whole slot fits the single-font dotted string. | Each visible run fits its own measured bounds, using the smaller dotless index. Keep horizontal, vertical and grid coverage. |
| `tests/candidate_window_layout.cpp:1252-1253` | Exact inner width equals one GDI string. | Exact sum of independently measured displayed runs and spacing, since the fonts differ. |
| `tests/candidate_window_layout.cpp:1072,1074,1079,1087-1088` (input `tests/candidate_window_layout.cpp:1070-1071`) | Independent wrap height and last-line reach use one dotted full string. | Use independent wrapping of the actual detail runs at placed width. Retain positive height, exact equality, overflow and both end checks because the index changes wrapping. |
| `tests/candidate_window_layout.cpp:1446,1449,1452,1457` (inputs `tests/candidate_window_layout.cpp:1427-1428,1444-1445`) | Cell, wide-to-narrow ratio, numbered cell and panel sum use full-size `1. ` widths. | Use separate index and gap advances for natural widths and labelled limits. Keep the same ratio check and column sum. |
| `tests/candidate_window_layout.cpp:1516,1533` (input `tests/candidate_window_layout.cpp:1495`) | Horizontal and scroll cap plus dotted label. | Add the actual smaller `2` and gap outside the unchanged eight-character cap. |
| `tests/candidate_window_layout.cpp:1678,1694` (inputs `tests/candidate_window_layout.cpp:1645,1693`) | Numbered cap and panel sum use dotted label and dotted short cell. | Use each cell's own displayed index advance and spacing. Unnumbered cells get no allowance. |
| `tests/candidate_window_layout.cpp:1723-1724` (input `tests/candidate_window_layout.cpp:1720`) | Real numbered minus unnumbered width equals full-size `1. ` within one pixel. | Compare to the independent smaller index plus gap within one pixel. |
| `tests/stage5_candidates.cpp:567-572` | Two natural slot widths and two text widths use one measure of the joined string. | Sum run widths using distinguishable fixture measures for index and candidate. Retain the two insets only for the outer widths. |

Keep the raw fixtures, joined-text checks (`tests/stage5_candidates.cpp:537-539`), and empty disabled hit targets (`tests/stage5_candidates.cpp:579`, `tests/candidate_window_layout.cpp:690-692`). Update the latter comments about absent arrows. The two pages still get equal control budgets. Preserve all other assertions, including hit corners, clipping, capacity, ownership, semantic behavior, tray recovery and retry at `tests/tray_settings_window.cpp:165-166`. No assertion changes in candidate_window_layout_detail.hpp, candidate_auto_scroll, candidate_window_ownership, tray_settings_window or tray_state. Any required behavioral assertion change is a stop.

## Acceptance evidence required

All tests use their own windows, disposable profiles, unique per-run signal and endpoint scope, isolated tray and backend substitutes or private product instances. Never contact, signal, enumerate as a target or restart the installed tray or Host. No fallback to production names. Use a separate test environment for application checks. Include the three counterexamples above.

- **Geometry.** Cross all three arrangements with 96/120/144/192 dpi, 6/11/48 pt, default, alternate and missing families, 600/1080 px heights and narrow/roomy widths. Include mixed displays, all work-area edges, zero/one/two auxiliary lines, auxiliary-only, placeholders, comments, 5/7/9/10 entries per page, short tails, current and other rows, hidden rows above and below, and exact fit versus one pixel over. Check eight and nine ideographs with and without labels. Independently compare painted text, clipping, bounds, row counts and complete detail through the final line, including pointer crossing, no-space suppression and scroll reset.
- **Targets.** Check interiors, boundaries and adjacent pixels of every candidate, both chevrons and gear with all availability combinations. Verify exact action and identity, no hits in gaps, separators, blank tail or disabled controls, no fall-through on disappearance between press and release. Verify unchanged number keys, navigation, partial selection and commit.
- **Appearance.** Check both palettes and live transitions, custom High Contrast system pairs, black, white, saturated and crossover accents, selected index and comment contrast ≥4.5 on every accent, inaccessible values, Windows 10 fallback and Windows 11 effects. Confirm a visible detail changes with its panel, no stale hit geometry and no hidden re-show.
- **Settings.** Prove compatible presence, absence, denial, wrong user/session/version, exit between draw and click, replacement, rapid repeats during launch, existing/minimized window, activation refusal, retry after failure or exit and the 15 s boundary. An isolated receiver records only the request count. With foreground transfer held back, the gear never activates the popup, changes selection, commits, cancels, sends to the Host or starts a TIP child. Then allow Settings focus and verify the independent focus cases above. Verify no recovery action or content in diagnostics.
- **Lifetime and cost.** Confirm event ordering, no process state drift and stable GDI object count after warm-up across repeated show, hover, palette/DPI switch, hide, owner replacement and teardown cycles. Record baseline **first** on 2939ac9. Repeat on the final build with the same machine, build mode, DPI, fonts, synthetic pages, warm-up and iteration count. Report sample counts, median and p95 separately for paint duration and show entry through first completed paint, cold and warm, by arrangement and detail state. Record deltas and investigate regressions before acceptance.

### Owner checklist

Repeat each row at **100%, 125% and 150%** in the isolated environment. Record build, OS, scale and result per application. Compare all arrangements, appearance changes, clipping, enabled/disabled arrows and focus return. Use synthetic input. Keep WP7 closure separate.

- [ ] **Notepad** — open Settings mid-composition. Distinguish application termination from gear dispatch. Resume typing and check commit.
- [ ] **Word** — move across monitors, scroll and replace selected text. Check anchor, ownership, full text and the next page size.
- [ ] **Notepad++** — compare keyboard and pointer selection, Shift toggle and idle editing keys. Minimize and restore with no stray popup.
- [ ] **Chrome** — address bar and web field, first key and partial selection near the taskbar, then switch tabs and focus during layout.
- [ ] **Taskbar search** — verify visible topmost candidates, paging and Space commit with unavailable theme/tray access. Confirm light fallback and absent gear, then close and reopen without stale UI.

## Module changes and implementation order

1. After the gates above, record baseline measurements. In **three separate commits before any appearance change**, pair each reproduced defect with its regression test, in order — hidden DPI refresh (`src/tsf/candidate_view.cpp` and presentation fence), ownership on delivery (`src/tsf/service.cpp`, `candidate_presentation.hpp`, view lifetime), then last measured capacity (view and service to existing semantic setter). Keep fixes independently reviewable.
2. `src/tsf/candidate_layout.hpp` owns metrics once, text and control geometry, clipping and hits. `src/tsf/candidate_view.hpp` and its implementation own rendering, window resources and live changes. Define colours once in the presentation palette shared by panel and detail. Verify geometry before applying paint changes.
3. Define the shared request identity in `include/fusion/`. `src/tray/main.cpp` owns readiness and dispatch to the existing `settings_window.hpp/.cpp` policy. Connect the view's separate gear action after the receiver is tested. No changes to Host health or restart policy.
4. Update the approximate [Settings preview](windows-settings-ia.md#42-外观候选长什么样) in the same implementation. `src/settings-winui3/FusionSettings.App/Views/AppearancePage.cs:54-110,130-158` currently draws dotted, same-size labels even on the second sample row. Reflect smaller dotless indices only on the active sample row, rounded highlight and accessible system resources. Retain draft layout, font, size, page count and expansion. No live gear, tray probe, duplicated native palette or renderer dependency. Finish isolated regression, cost and owner checks.

## Owner decisions needed

| Decision | Options and consequences | Recommendation |
|---|---|---|
| Accept D093 in a follow-up | Accept the narrow permission above, or **do not change** the accepted scope and leave implementation deferred. | Accept before separately authorizing implementation. |
| Vertical and scroll placement | Existing upper band with inline fallback preserves capacity. Side strip always reduces useful width. Footer moves controls or costs rows. **Do not change** placement leaves the split arrows and requires a different gear position. | Use the upper band and inline fallback. |
| Tray compatibility | Same-version only hides the gear in applications retaining an old TIP after upgrade. Cross-version support requires a compatibility commitment. **Do not change** the tray leaves no candidate request receiver. | Same-version only, recheck on refresh. |
| Preview timing | Update together for a consistent example, defer to a later batch with temporary visual drift, or **do not change** and retain misleading dotted numbers. | Update together. |
| Only if measurements show fewer rows | **Do not change** capacity and retune decoration, or explicitly approve a quantified paging change in a revised scope. | Preserve capacity. Stop and report any reduction. |
