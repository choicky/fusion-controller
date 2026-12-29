# Windows daily use (WP7) — the one entry point

This is the owner-facing guide for the Stage 6 WP7 daily-use period. The durable decisions are in
`docs/DECISIONS.md` (D084) and `docs/windows-architecture.md` (§10, §14); the acceptance policy is in
`docs/windows-stage6-plan.md` §8.1. **Daily use is not complete until the owner closes the period** (see §7).

## 1. Install, upgrade, uninstall

**The installer is one EXE.** Download `fusion-windows-<version>-setup.exe` and run it; nothing has to be unpacked first and
nothing is downloaded while it installs — the whole product travels inside the EXE. It is an **unsigned** owner-test installer, so
Windows shows the usual "unknown publisher" prompt, and it asks for administrator rights once because the persistent
registration of the input-method component writes `HKLM`. The wizard is in Chinese, shows the version it is about to
install, and reports what happened at the end.

| step | what to do |
|---|---|
| install | run `fusion-windows-<version>-setup.exe`, accept the elevation prompt, follow the wizard |
| upgrade | run the newer `fusion-windows-<version>-setup.exe`; it names the version already installed, then closes the tray, stops the running Host in order, installs the new version directory, re-registers the TIP, refreshes the logon tasks and starts the new Host and tray |
| same version again | run it again; it says this version is already installed and re-applies the install. Files whose SHA-256 already match are skipped, so nothing is rewritten |
| uninstall, keeping user data | **设置 → 应用 → 已安装的应用 → Fusion 输入法 → 卸载** (or `C:\Program Files\Fcitx5 Fusion\uninstall.exe`), answering 否 to the user-data question |
| uninstall, removing user data | the same uninstaller, answering 是 — it also deletes `%APPDATA%\Fcitx5` and `%LOCALAPPDATA%\Fcitx5` |

**Upgrade behaviour (since 0.5.0, [R76](windows-input-indicator.md#input-indicator-design)).** Look for **Fusion 输入法** under Chinese (Simplified) in Win+Space. Setup removes Fusion's English and other legacy entries only after confirming you can use the Chinese one. It leaves the US keyboard alone. If Chinese is missing, setup keeps existing access and continues. Open Windows Settings → Time & language → Language & region (Language on Windows 10) → Add a language. Choose Chinese (Simplified, China), finish adding it, then check Win+Space and run setup again. If your default still points to English Fusion, choose Chinese Fusion explicitly in Advanced keyboard settings before retrying. Setup does not choose a default for you. Sign out and back in if old names or icons remain or an application still uses the older DLL. Uninstall targets Fusion entries in every language for the account running setup. Check any cleanup warnings.

**What you see since 0.5.0.** The taskbar shows 双 (Shuangpin), 拼 (Pinyin) or 英 (English). It is display only. The candidate window follows the system dark mode and accent colour, draws emoji in colour, and has a gear button that opens Settings. The tray menu is in Chinese on a Chinese system and in English on others.

The wizard runs the package's own `install.ps1` / `uninstall.ps1`; the progress page shows the same phase-by-phase output
those scripts print, and both write a transcript to `%LOCALAPPDATA%\fusion-installer\`. The progress page ends with
`清理临时安装文件…`, which deletes the payload the wizard unpacked **before** the 完成 page
appears, so 完成 closes the wizard instead of leaving it deleting files behind a page that already says the install
finished. A failed install aborts the wizard with the exit code and that path instead of finishing as if it had worked, and
re-running the EXE retries it from the start; a failed uninstall keeps the "已安装的应用" entry so it can be retried.
Neither path modifies `PATH`, force-deletes a directory a process holds, or touches `%APPDATA%\Fcitx5` unless removal was
chosen. A version directory held by a running application stays until the next uninstall after sign-out (R28); both paths
report the holders. Since 0.6.1 the uninstaller no longer holds it itself ([R92](windows-stage6-plan.md#r92)), and it says so
when files stay. After a restart you can delete what is left in `C:\Program Files\Fcitx5 Fusion` by hand.

The first real attempt (2026-10-23, `+c2a5ee1`) failed exactly this way: it stopped at exit 1 in `Add-Type` — NSIS had
unpacked its own native `System.dll` into the working directory the installer gave PowerShell, and `Add-Type` resolved the
default reference to that file — and, as the paragraph above says, nothing on the machine changed: no version directory, no
entry, no registration. **The next attempt, `+3325514`, is the accepted installer build:** installing (over the
zip-installed `0.0.0-winui3+43a832f`), Chinese input in Notepad, the "已安装的应用" entry with that version,
uninstalling from it while keeping user data, and a reinstall that kept learning data and settings were all carried
out and all passed. The [current installer](windows-stage6-plan.md#r86-package) is recorded in the Stage 6 plan.

**ZIP fallback.** The pre-releases publish only the installer. If you have a local package ZIP for a scripted
install or rollback, extract it and run `install.ps1` **elevated** (`-PackageDir <extracted folder>`, default is the script's
own folder); run `uninstall.ps1` **elevated** from the installed version directory to remove it, with `-RemoveUserData` to
delete the user data as well, and `-VerifyOnly` to check the manifest and hashes without changing anything. Two differences
are worth knowing: a zip-based install does **not** create the "已安装的应用" entry, and a zip-based upgrade *after* an EXE
install leaves that entry naming the version the EXE last installed — its uninstall command still removes every version.

**Rollback:** run the previous version's `install.ps1` elevated (it installs side by side and re-registers that version),
or uninstall and install the earlier package. User data is kept either way.

**After an upgrade, restart the applications that were already running.** The install replaces the input-method files
and re-points the registration, but a process keeps the version it loaded, so an application started before the
install — Explorer is the one that matters most, because it lives for days — keeps using the previous build. When
that build is from a different protocol version, it cannot talk to the new Host at all: the input method simply does
nothing in that process (no candidates, no composition, keys typed raw) until it is restarted, and Ctrl+Space does not
help because nothing is listening for it. Signing out and back in, or restarting Explorer, is what loads the new one.
R48 records the measurement behind that: the mismatch is confirmed, and the owner restarted Explorer on 2026-10-26 and reports 双拼 working again and the machine usable overall. The occasional stalls were not reproduced and the restart is not evidence about them — their cause is still undetermined.

**Only the taskbar search box types Chinese (R57).** If Chinese works in the search box but normal application windows type English directly, or show an underlined pinyin string whose Space commits the raw letters and shows no candidates, the machine registration is not what those processes load. Windows COM resolves a per-user class (`HKCU\Software\Classes`) before the machine class for normal desktop processes; an old or development build can leave such a key pointing at its own `FusionTsf.dll`, while the search box — an AppContainer — uses the machine class. Check read-only with `host-diagnostics.ps1 -Status`, which prints the HKLM DLL, the HKCU DLL or "none", and the DLL a desktop process resolves; `tasklist /m FusionTsf.dll` plus the module path (for example `Get-Process -Name notepad | ForEach-Object { $_.Modules | Where-Object ModuleName -eq 'FusionTsf.dll' })` shows the same thing per process. **Fix:** as the affected user, back up and delete the per-user key with `reg.exe export "HKCU\Software\Classes\CLSID\{8B7C4A90-5E2D-4B1F-9A31-6C0F42D1E7A4}" "%USERPROFILE%\fusion-user-com.reg" /y` and `reg.exe delete "HKCU\Software\Classes\CLSID\{8B7C4A90-5E2D-4B1F-9A31-6C0F42D1E7A4}" /f`, then sign out and back in. Windows 0.4.0 keeps the detection and `-Status` warning. The affected user performs the backup and removal. The [R57 row](windows-stage6-plan.md#r57) keeps the history.

**R58 workaround on 14XPRO removed (2026-12-03).** On the second PC (14XPRO), the owner had copied the package's `lib\libime` to `C:\Users\choicky\worktmp\fusion-windows\r53-runtime\runtime-release\lib\libime` as a temporary workaround (where that path is not a user profile), and removed `…\lib\libime\zh_CN.lm` and those empty folders one by one on 2026-12-03 after read-only checks confirming `C:\Users\choicky` was not a profile. **Nothing may be created or removed under `C:\Users\choicky` on the 5700X, where it is the real user profile** (the 5700X never had the R58 workaround folder). If the Shuangpin order was wrong before, any learning data collected then may be discarded by stopping the Host and moving `%APPDATA%\Fcitx5\pinyin\user.history` aside (the new Host starts a fresh history). The R58 Host logs `LANGUAGE_MODEL lang=zh_CN loaded=1 path=…\lib\libime\zh_CN.lm`; see the [R58 row](windows-stage6-plan.md#r58).

**Installing registers and enables Fusion; it does not necessarily make it the selected input method.** After install (and
after every upgrade), check the Windows input indicator in the taskbar. If Fusion is not the current input method, press
**Win+Space** until it is, then type. Judge U6 only with Fusion already selected — otherwise "letters appear raw" means the
IME was not selected, not that a new window failed to open.

## 2. Opening Fusion Settings

The package installs **Fusion → Fusion Settings** in the Start Menu, and the tray opens the same executable from its
**Settings** command and from a left click. The client lives in `bin\settings\` because it carries its own .NET and
Windows App SDK runtimes; nothing else needs to be installed for it to start.

Fusion Settings talks to the current user's and current session's `FusionHost` over the existing user/session-scoped pipe.
It does not start a second engine, restart the Host, or register anything. If the Host is absent the window says so and
stays usable; if it disconnects, times out or refuses the settings API version, the operation is reported as unsuccessful
rather than as done.

**The eight entries in 0.4.0.** See the [settings design record](windows-settings-ia.md) for where each option lives.

- **输入** — Choose full Pinyin or a Shuangpin scheme and adjust how typing behaves. Open the Chinese **模糊拼音** subpage here.
- **外观** — Set the candidate layout, font, size and number of candidates per page. The preview updates as you edit.
- **中英混输** — Control English candidates and spacing in mixed Chinese–English text.
- **辅助筛选** — Choose stroke or MoQi filtering and set the key that starts filtering candidates.
- **词库** — Manage learned words and learning, enable or import dictionaries, and open **下载词库** for third-party ones.
- **短语与符号** — Set the quick-phrase trigger and edit punctuation mappings. Open **自定义短语** and choose **新增短语** or edit an existing row. You can enter multiple lines, enable or disable a phrase, or delete it. Click **保存** to apply the changes without restarting. If the custom phrase file changed elsewhere, Settings keeps your draft and asks you to reload before saving.
  **成对输入标点** (since 0.7.0, on by default) adds the closing bracket or quotation mark and leaves the caret between the two. Typing the closing mark then passes over it. It works in Notepad, Word, WPS Writer, WeCom, VS Code and Foxit PDF Reader. Every other application gets a single mark as before. In Notepad and Word, Backspace directly after the pair deletes both marks. In the other four, release Shift before the next key, otherwise a second mark can appear. After a mouse click elsewhere a closing mark can stay missing there. Type it again. VS Code has not been tried yet. Rules: [paired marks](paired-punctuation.md#windows).
  For **快捷短语**, choose **编辑快捷短语**, select a set, and add, edit, or delete rows. Click **保存** to apply the changes to your copy. **恢复默认** saves a backup under `%LOCALAPPDATA%\fusion-settings\backups\quickphrase` before removing the user copy. Settings keeps the newest five backups per set.
- **快捷键** — Set the left Shift Chinese/English switch, paging, **忘记词语** and other bindings. Rows warn when Windows cannot deliver a binding.
- **关于** — Check the version and Host connection, view diagnostics, and see which features this build does not support.

**自动卷轴** is the third arrangement, and it is about how much of the list is on screen at once rather than about a
direction. A new word starts on **one line**, exactly like 横排. The first time you press the configured "next page" key
the panel grows: each row is one page of candidates — the number of columns is the input method's own page size, so a
page of seven gives seven columns — and the rows you get are the rows your screen holds, up to five. A short screen simply
turns shorter pages (three visible rows page three at a time), so "next page" always means the next row you can see, and
the font is never shrunk to make more fit. From there each "next page" moves down **one row** and **keeps the column you
were on**; when the next page has fewer candidates than that, the highlight lands on its last candidate instead of jumping
back to the first. On the last row of what is on screen it moves to the first row of the next screenful, "previous page"
goes back the same way, into the last row of the previous screenful, and it stops at the ends instead of wrapping around.
**Each column is as wide as its own widest candidate**, so a page with one long candidate and single characters
beside it draws one wide column and narrow ones instead of widening all of them; the columns still line up from row
to row, and the widths are taken from every row of the scroll window so the grid does not shift while you move.
The **numbers** are drawn only on the row the keys act on — that row is the engine's current page — so pressing `3`
selects the candidate labelled 3 on that row and nothing else — and with no candidate list on screen a number key is
just a number, on the top row and on the keypad alike, instead of being claimed and dropped; the same holds for the
**symbols** — `/`, `-`, `+`, `=`, `@` and the keypad operators type through when the input method has nothing to do
with them, while the punctuation it does convert (`,`, `.`, `?` …) still comes out as `，` `。` `？`; the **mouse**
can click any visible row, and that candidate is what gets committed. **Left and right arrows** move the highlight between candidates in this window — the highlight is
the engine's own cursor — **space** commits the one it is on, and up/down keep the row navigation described above. At the
first or the last candidate the arrows stop instead of wrapping, and there the key goes back to the input method, which is
how the caret inside the pinyin string is moved; so editing what has been typed stays possible, and 竖排 and 横排 keep the
arrow keys they have always had. Type anything new, pick a partial candidate, or switch input method, and the panel is back to one
line. If an input method does not publish its pages (or asks for a particular direction itself), this setting simply
leaves its usual arrangement in place; and if the list cannot be read in full — a page whose candidates exceed what one
update may carry, or a list that refuses a candidate — the window stays the ordinary single row or column rather than
showing a grid with a hole in it.

A candidate is drawn whole whenever it fits — one character, two characters and ordinary short words are no longer
shortened (an earlier build measured them one way and drew them another, so every 横排 cell lost a little text and the
full-text box never appeared for the case that needed it). A cell shows at most **eight characters' worth of
candidate text** — eight 汉字 measured in your candidate font, with the number (`1.`) and the cell's own padding
added on top rather than taken out of the eight — and only a candidate genuinely longer than that is shortened
with an ellipsis instead of widening the window past the screen. The eight belongs to the **cell**, not to the
column or the row: a candidate on an unnumbered row of the grid (the rows above and below the engine's own page)
gets the same eight, without the numbering allowance a numbered cell carries — hover it,
or leave the keyboard highlight on it, and the full text appears beside the panel. That popup never takes focus and never
changes what is selected, and what is committed is always the engine's own full string, not the shortened one. If the text
is taller than the box, the box scrolls: move the pointer *into* it — across the gap as well, since a pointer on its way
from the candidate to the box no longer dismisses it — then use the wheel and the end of the text is reachable, with a
scrollbar showing where you are. The box closes when the pointer leaves both the candidates and the box, and a pointer that
simply stops beside them leaves nothing behind. The box is placed in the largest space beside the panel that does not
overlap it, so a scrollable full-text box never covers the candidates; if no such space exists at all it is not shown
rather than shown over them. A text short enough to fit does not scroll and lets the pointer through, so it can never get in the
way of a click on a candidate. The panel itself opens below the caret and moves above it when there is no room, staying
inside the display's work area; moving the caret to another monitor re-measures for that monitor's scaling instead of
reusing the old size. A vertical list stays **one column**: when it is taller than the space it is given, the list keeps
the highlighted candidate in view and the rows before it as context, a shaded bar at the top or the bottom of the candidate
area shows that more candidates are hidden that way, and the paging keys walk the list one row at a time — no candidate is
dropped, the font is never shrunk, and the list never continues into a second column. **Implemented and verified in
isolation** (fusion-windows PR #36, head `ff3bd8f`: real-window geometry checks including the
continuous candidate → gap → box path, the measure-at-the-width-it-is-drawn check and the never-overlap-the-panel cases,
and 恢复默认字体 refreshing both font editors); **not yet verified in a real application**, and the non-default-DPI visual
check is still unobserved (`WM_DPICHANGED` is unit-tested only); owner acceptance is pending (plan R39). Three
arrangements are implemented in isolation and verified against the real engine and the real popup, and **not yet in a
real application**: 竖排 and 横排 are D088 (PR #33, documented in PR #56), the geometry, font, DPI and full-text work is
R39 (PR #36), and 自动卷轴 is R40 (PR #37: real-engine one-line → expansion, row and scroll-page steps with the column
kept, a click on another row committing that candidate). The check counts for each round are in the plan's round
paragraphs rather than repeated here. To check 自动卷轴 on 0.3.0, select it in 外观, type a syllable, then press the
configured next-page key once. Check that the panel grows, numbers appear on the active row, and clicking another row
commits that candidate. A long candidate should widen its own column (R42). A new word starts on one line again.

**English and mixed Chinese–English candidates.** The [R59 entry](windows-stage6-plan.md#r59) links the rule's
single statement — the `classifyMixedPlacement` doc comment in the fork's `im/pinyin/mixed/placement.h` — and records
the checked cases. The narrowed English inventory offers curated words such as Mac and FOB. Type
woxiangmaiipho in full pinyin or woxdmlipho in Ziranma to bring 我想买iPhone into the first two entries.
**英文词汇** in **中英混输**, also available under **词库 → 已安装的词库**, controls English and mixed candidates.
Full-pinyin letter candidates for leading i/u/v, such as I南特热水听 and I, come from the upstream
**小写时匹配字母** option under **输入 → 模糊拼音**. Turn it off to hide those letter candidates.
**中文与英文之间自动加空格** in **中英混输** adds a space between the Chinese and English segments when committing a
mixed candidate. **筛选方式** under **辅助筛选** defaults to 笔画. With candidates on screen, press **辅助筛选触发键**,
which you can edit in **辅助筛选** or **快捷键**, and the band above the candidates says `[Stroke Filtering]`. Set the option
to **墨奇** and the same key says `[MoQi Filtering]`; then type the two letters of a character’s 墨奇 code — `nz` for 好,
`rx` for 你 — and the list narrows to what that code names, with the first candidate committing. Both the table and the
English word list travel inside the package, so this works with no network. The English, 墨奇 and mixed candidates above
are verified on the real engine in isolation. **The owner reports the mixed-input fix passing the test it was given** —
双拼 mixed candidates on the first screen — and that is the whole confirmed scope: it is not an acceptance of 墨奇 inside
a running application, and it says nothing about the Android build.

Under **词库 → 下载词库**, the catalog provides Chinese recommendations for each group. Open **许可证与来源** for the Chinese attribution, modification notes and usage limitations, alongside the verified license and notice. Choose **下载** and confirm the license the first time. Use **暂停** to keep the partial download, **继续** to resume after reopening Settings, and **取消** to discard it. Use the row's switch to enable or disable an installed dictionary and **删除** to remove it after confirmation. **更新** replaces the catalog artifact when an update is available. If the input method is busy after a verified download, the row shows **已下载，等待安装**. Select **重试安装** to use that download again, including after reopening Settings. See the [dictionary install policy](dictionary-manager-plan.md#catalog-install-policy) and [catalog design](dictionary-manager-plan.md#catalog-index-next-design).
Under **已安装的词库**, **导入词库…** accepts one or more LibIME `.dict` or `.txt` files. Since 0.6.1 it also accepts local Sogou `.scel` files up to 32 MiB ([R85](windows-stage6-plan.md#r85)). Text dictionaries use `汉字 拼音 [权重]` per line, for example `墨珂 mo'ke 1000`. Import validates the file before placing it, and a same-name conflict asks whether to **覆盖** or **跳过**. If the input method is composing, finish or cancel the composition and retry. If it is still loading a dictionary, wait briefly and retry the import, update, or delete. The window's **重新加载** refreshes the list after files change outside Settings. 拼音 and 双拼 share the same dictionaries.

**Saving.** Edited rows show **未保存**. When the same setting appears in two places, the rows share the edit and the
status bar counts it once in **有 N 项未保存**. Use **保存** once for the changes across pages. After a successful save the
bar shows **已保存**. If part of a save is refused, the remaining edits stay in the draft and the details are in **关于**.
**放弃修改** discards pending edits. Closing the window with unsaved edits asks first, and navigating keeps them.

A save that changes nothing sends no request at all. Clearing every binding of an action, or emptying a rule list, is a
change and saves like any other.

**Saving while you are still typing.** Layout, font and size in **外观**, and settings stored in the global configuration,
can be saved during typing. The panel already on screen keeps its size and place until the next candidate page. Changes
to the shared Pinyin/Shuangpin configuration or the input-method list in **输入 → 高级** wait for active composition
to finish. The bar shows **等待后台空闲**, keeps your edits and retries the refused save after you commit or cancel.
**停止等待** leaves those edits unsaved. A timeout, dropped connection or uncertain write requires your attention.
A configuration that already saved is left alone.

**Who the wait is waiting for, and why it no longer has to wait forever (R51).** The build the owner first ran could say it
was waiting and nothing more, which left no window to go back and finish. From fusion-windows PR #56 the Host reply
identifies the application holding a composition or unfinished key events. Older Settings builds could show, for example,
`等待：SearchHost.exe (pid 16772) 还有未完成的输入`. In 0.3.0 the status bar shows **等待后台空闲**.
The identity comes from the pipe connection that bound the input context and carries only the process details. The **other half** of the report was that the wait had no end at all: on the
owner's 2026-10-29 run the bar named Firefox for a composition the browser had already finished, and only closing Firefox
released it. The reason is in the TIP — when the application ends a composition, the TIP recorded "the Host context must be
reset" and the only thing that ever ran that note was the **next key in that document**; leave the field first and no such
key ever arrives. From PR #57 the TIP performs that reset as soon as it is allowed to (the ending callback holds the
document, so it only leaves the note and wakes its own message-only window), and the four doors a context leaves through —
focus out, pop, teardown, deactivate — each run a note that is still armed, so **no context is left with a pending reset**,
and each reset writes `BACKEND_RESET reason=… cid=… ok=…` in that process's TIP log. What still waits is a composition you
are genuinely in the middle of. Commit or cancel in that field to let the pending save go through.
What focus by itself does is nothing more than that: **focus leaving a field is not the application ending the
composition.** An application that keeps its preedit behind a lost focus keeps it. No `BACKEND_RESET` line is written
for that focus change, and the pending save still waits for that composition to end.

**The owner verified both halves on 2026-10-30 on `0.0.0-winui3+8c37702` (installed that day at 11:40:32).**
The later recorded builds `+6d03ac1` (2026-11-01), `+a496c84` (2026-11-26), `+6a571bb` (2026-11-29 afternoon) and
`0.0.0-winui3+02bdfdb` also carried them. First test: a 双拼 syllable typed in Firefox and left
uncommitted, focus then moved to another field, then the 按键 page saved — the save went through at once, the bar never
said `等待`, and the next syllable typed back in that field was clean, so a wait no longer outlives an input the
application ended; on the build before #57 the same sequence waited until that browser exited. The second test, in
Notepad, did not look the way the checklist written for it said it would: the save was again immediate and the
`等待：notepad.exe (pid …)` line never appeared — Notepad ends its own composition as focus leaves, so there was never an
intent to wait on. **That step of the checklist was wrong, not the product**, and PR #57's checklist now says so. What
you can see in that case is that the underline disappears and the letters you had typed stay in the document as plain
text: the engine's buffer was put back and those characters are the application's own. The TIP log of that test reads
the same way, line by line — `COMPOSITION_TERMINATED cid=1 owned=0 pending_effects=0 uncertain=0 queued=0 remaining=0`,
then `FOCUS_CHANGED`, then `BACKEND_RESET reason=focus-out cid=1 ok=1`, once per repetition and no more. The wait that
still names a process is the one with a composition genuinely in progress, and that shape is covered by an automated
test against the real engine (`settings_save_while_composing`, which refuses the 拼音/双拼 save as Busy naming a live
holder and then saves it after the reset) rather than by a step you have to perform.

If a write's outcome is uncertain — the reply was lost, the connection dropped, or the Host said
so — the window says the change **may have applied**, re-reads the configuration and shows what the Host actually has; edits
the reread does not confirm stay pending. It never silently retries.

**While a request is running** the pages are read-only and the buttons are disabled, so nothing can change under a request
that has already been sent. Typing in a field commits when you leave it, and both Save and closing the window commit it for
you, so the value you just typed is the value that is saved — and the question "close without saving?" is only asked after
that last edit has been counted. Closing while a save is in progress is refused with a message rather than discarding the
draft under it.

**If the Host is not there.** At startup the window says so and offers **重试连接**. Once connected, the same **重试连接**
appears if the Host goes away mid-session, and **重新加载** re-reads everything and asks first if anything is unsaved. A
retry keeps your pending edits; only an explicit reload discards them. A part of the window you had not edited follows the
Host instead: if the input-method order changed elsewhere, a retry shows the Host's order rather than presenting the old one
as an unsaved change you would later save back.

**Key delivery.** Shortcut rows warn when Windows cannot deliver a saved binding. **快捷键** links to the
[Shift and modifier limits below](#lone-shift), and **关于** lists the unsupported settings.

Packages before this one shipped the Qt client with a different layout (Pinyin/Shuangpin/Global pages and an apply-per-page
button). This package does **not** contain it: the build has the Qt client switched off, so the only settings entry is the
one described above, and going back to the Qt client means going back to an earlier package.

See the [Windows packaging section in the fusion-windows README](https://github.com/choicky/fusion-windows/blob/v0.3.0/README.md#stage-6-wp4--packaging-and-lifecycle) for the version scheme. The [0.3.0 pre-release](https://github.com/choicky/fusion-windows/releases/tag/v0.3.0) is the current owner-test package. Implementation, isolated validation, packaging, owner installation and
owner acceptance are separate status claims, and this guide does not imply the last two.

## 3. Restarting the Host

Start menu → **Fusion → Restart FusionHost** (`restart-host.ps1` in the installed version directory), or the tray icon's
**Restart FusionHost** command (§5, "The Fusion tray") — both run the same tool. It:

1. asks the running Host for an **orderly** stop through the product's own stop event and waits up to 20 s;
2. if it is still alive, force-stops **only** the instance verified as this user's and this session's, and says so — that
   instance does not run Fcitx's own save;
3. starts the installed Host through the existing logon task (Medium integrity);
4. verifies the executable path, the integrity level and that exactly one Host is running.

An absent Host is a normal restart. Another user's or another session's Host is reported and never touched. Manual
**Restart FusionHost** leaves the logon task's restart-on-failure setting off and shares a per-user × session mutex with
automatic recovery (§5): if an automatic restart is already running, launching **Restart FusionHost** from the Start Menu
exits at once without a message (the tray menu ignores the click).

## 4. Selecting the backup input method

Press **Win+Space** to cycle input methods; the indicator shows the current one. Use it if Fusion is not selected, or to
compare against another IME. Installing does not force Fusion to be the selected method; the Windows indicator is the
authority. The Fusion tray icon (§5, "The Fusion tray") reports whether this user's Host is running; it is not an
input-method selector — the Windows indicator remains the authority for which method is current.

## 5. Diagnostics and the tray

### Diagnostics (off by default)

The product default stays **off**. To enable the Host's technical log for this user:

```
powershell -ExecutionPolicy Bypass -File "<version dir>\host-diagnostics.ps1" -Enable
```

It sets the user environment variable `FUSION_HOST_DIAGNOSTICS=1`, restarts the Host and **verifies that the launch path
received it** (the new pid's log file must exist; a launcher with a cached environment is reported). Disable with
`-Disable`; show the state with `-Status`.

- Log: `%LOCALAPPDATA%\fusion-host\fusion-host-<pid>.log`; five files retained, 2 MiB cap.
- Content is technical only: no pinyin, preedit, candidate, document or password text. From fusion-windows PR #57 it also
  carries one `ENGINE_STATE` line per actual engine move — which input-method slot is active for which context
  (`im=pinyin`, `im=shuangpin`, `im=fusion-off`), that context's client id and its owner pid, and what moved it. Those are
  names of settings, not of anything typed.
- The TSF log (`%LOCALAPPDATA%\fusion-tsf\`) stays a separate developer opt-in (`FUSION_TSF_DIAGNOSTICS=1`). From PR #57 it
  names **which of the eight modifier positions** a keystroke was and whether it reached the backend and with what result
  (`BACKEND mod=lctrl down sent=1 result=forward`), every change of the OpenClose compartment and who wrote it
  (`OPENCLOSE old=… new=… source=self|other`), and every Host reset that actually ran (`BACKEND_RESET reason=… cid=… ok=…`).
  With either switch on, a separate summary file (`fusion-summary-tsf-<pid>.log`, `fusion-summary-host-<pid>.log`) records
  timing and counts. **Each TIP summary names its application** (`PROCESS exe=<name>`), so share these files only with
  people you trust to see which programs you use, and delete them after the measurement.
  **Every other key keeps the redaction it has always had** — the new lines name a key's role, never a character, and the
  privacy test asserts both halves of that sentence.
  **The taskbar search box is an AppContainer:** its TIP log is written under
  `%LOCALAPPDATA%\Packages\microsoftwindows.client.cbs_cw5n1h2txyewy\AC\fusion-tsf\`, not under the normal folder,
  so a search-box report needs that folder too. §6 collects both folders into one ZIP.
- Fcitx's own log is **not** part of this; at debug level it can contain key events.

### Every app suddenly types English

With Fusion selected, check whether only apps left running since an upgrade are affected. If so, [sign out and back in](#1-install-upgrade-uninstall) (R48).
If even a newly opened Notepad types English, the Host has either exited or its backend has stalled (`unhealthy`).

- **Automatic recovery (since 0.4.2, [R69](windows-stage6-plan.md#r69)):** `FusionTray` polls every 2 s and restarts an exited or
  fenced (`unhealthy`) Host automatically (up to **3** automatic restarts within **30 minutes**; no console window, no
  balloon within the cap). While recovery is in progress, typing falls back to English; if the Host disappeared
  mid-composition, the stale preedit is removed, and **Enter may need a second press** if the preedit could not be
  cleared synchronously before it.
- **After the cap:** on the 4th fault within 30 minutes, automatic restarting stops and the tray shows its fault balloon once.
  Automatic recovery resumes after 30 minutes with no automatic restart; manual **Restart FusionHost** still works at any
  time (including after the cap).
- **Dumps and logs:** `%LOCALAPPDATA%\fusion-tray\recovery.log` is always written (technical fields only; rotates at 256 KiB).
  Before restarting a fenced (`unhealthy`) Host, automatic recovery writes a full-memory dump (`%LOCALAPPDATA%\fusion-host\fusion-host-<pid>-<UTC>.dmp`,
  2 newest kept) **only** when `FUSION_HOST_DIAGNOSTICS=1` was active on that Host instance. A dump can contain recently
  typed text — keep it on the machine and **never share or upload it**. Both logs and dumps are kept after uninstall. If a
  stuck Host has to be force-stopped, Fcitx's save does not run and learning since the last autosave is lost.
- **Manual restart and dump:** if `FUSION_HOST_DIAGNOSTICS=1` was off or you are restarting manually after the cap, open
  **Task Manager → Details**, right-click `FusionHost.exe`, choose **Create memory dump file**, keep it in a safe local
  folder on the same machine, and then choose **Restart FusionHost** from the tray. See the [R69 findings row](windows-stage6-plan.md#r69).

### R25 browser capture (optional troubleshooting, one-off per process)

R25 was **reported recovered by the owner on 2026-10-20** (see §7), so this capture is no longer a required step. Keep it
for a browser field that shows no candidate list: it checks that field against the **installed** package. It uses the
existing `FUSION_TSF_DIAGNOSTICS` opt-in for one process, so nothing is added to the user or machine environment.

1. **Save your work and exit every process of the browser you will test** — all windows, plus any background
   instance. A running browser keeps the `FusionTsf.dll` it loaded at startup, and a new launch would only hand the
   window to it.
2. **Start the browser from a Command Prompt**, so the variable lives in that window only. Run the two lines for your
   browser:

   ```
   set FUSION_TSF_DIAGNOSTICS=1
   "C:\Program Files\Mozilla Firefox\firefox.exe"
   ```

   ```
   set FUSION_TSF_DIAGNOSTICS=1
   "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
   ```

   Use your normal profile. Do not use `setx` or the System/User environment dialog: the capture needs the variable in
   one process tree only, and a permanent value would silently cover every later process. The prompt may return
   immediately even when a new browser process starts correctly, so prompt timing says nothing about the launch —
   step 3 establishes which process is under test.
3. **Establish that this is a fresh process running the installed build.** Focus a text field in the browser and make
   sure Fusion is the selected input method (Win+Space) first: the DLL is loaded when the TIP is activated in that
   process, so a window with no focused field can legitimately show `-`. Then check, read-only:

   ```powershell
   Get-Process firefox,msedge -ErrorAction SilentlyContinue | ForEach-Object {
     $dll = try { ($_.Modules | Where-Object ModuleName -eq 'FusionTsf.dll').FileName } catch { '<no access>' }
     if (-not $dll) { $dll = '-' }
     '{0}  {1:HH:mm:ss}  {2}' -f $_.Id, $_.StartTime, $dll
   }
   ```

   - **Identity:** the pid and start time of the window-owning process must be newer than the launch. Only that
     process maps the TIP; its content/renderer children do not.
   - **Loaded build:** compare the path with the **intended installed version** — currently
     `C:\Program Files\Fcitx5 Fusion\0.0.0-winui3+43a832f\bin\FusionTsf.dll` (the running Host and tray are that build),
     and after installing the package in §7 whatever version directory
     `HKLM\SOFTWARE\Classes\CLSID\{8B7C4A90-5E2D-4B1F-9A31-6C0F42D1E7A4}\InprocServer32` names.
     A *different* version directory means that process still holds an older build: exit it and repeat from step 1.
     `-` only means no `FusionTsf.dll` was observed in that process — it does not establish an old build or a product
     failure. `<no access>` is inconclusive. Re-focus the field and check again before concluding anything.
   - **Fresh diagnostic records for that pid:** `%LOCALAPPDATA%\fusion-tsf\fusion-tsf-<pid>.log` must have a last-write
     time after the launch, and its lines carry `pid=<pid>`. A file of that name that already existed is an older
     session's log and is not evidence for this one:

     ```powershell
     Get-Item "$env:LOCALAPPDATA\fusion-tsf\fusion-tsf-<pid>.log" -ErrorAction SilentlyContinue |
       Select-Object LastWriteTime, Length
     ```

4. **Firefox, two surfaces.** Address bar: type `nihao`, press `Esc` (this is the control). Then open ChatGPT, click
   its editor, type `nihao`, press `Esc`. Do not send.
5. **Edge, two surfaces.** Address bar: type `nihao`, press `Esc`. Then Gmail → **Compose** (empty draft), type
   `nihao` in the body, press `Esc`, and close the draft without saving. Do not send.
6. **Report per surface** whether the candidate list was visible and from which keystroke, plus the pid and the
   version directory. Then close the browser processes and the Command Prompt window from step 2 (see Cleanup).

`nihao` is the only thing to type — nothing private, no existing mail or conversation, nothing sent, and no screenshot
of a mailbox or a chat.

**Logs:** `%LOCALAPPDATA%\fusion-tsf\fusion-tsf-<pid>.log`, one per process. A log written after the launch, with
lines carrying that pid, is the proof that step 2's variable reached this browser process; a file that already existed
is not. Content is technical only — stage names, HRESULTs, rectangles, window state; no typed text, candidate text,
URLs or page content. The lines that decide the next step:

| line | meaning |
|---|---|
| `ANCHOR_PROBE stage=ok source=composition` | the composition range had layout and supplied the anchor |
| `ANCHOR_PROBE stage=ok source=composition-caret` | the composition range had no layout; the caret supplied the anchor (PR #25) |
| `ANCHOR_PROBE stage=text-ext source=composition hr=0x80040206` | `TS_E_NOLAYOUT` — neither the composition range nor the caret fallback had layout for that keystroke. **Before PR #56** that hid the page until the next key: measured 2026-10-28 in the owner's browser log, every `hidden reason=no-anchor` sat directly after one of these, 142 of 151 right after `COMPOSITION_START` and 9 after a mid-composition batch (R46). **On PR #56** the line still appears and the page stays where it was — see the `source=last-good` row |
| `ANCHOR_PROBE stage=ok source=last-good hr=0x80040206 anchor=x,y` | this keystroke had no layout, so the page is kept at the last anchor that resolved **for this context** instead of being hidden (R46's fix, PR #56) |
| `ANCHOR_PROBE stage=ok source=layout-change range=… rect=…` | the application finished laying this text out, the layout notification came back, and the page moved to the new rectangle. The re-probe ran in a read-only session and wrote no text (PR #56) |
| `ANCHOR_PROBE stage=no-active-view` / `stage=no-range` | the context had no active view, or the selection returned no range — the anchor was not even attempted |
| `CANDIDATE_VIEW shown owner=0x… owner-source=view\|focus\|none rect=l,t,r,b topmost=1 immersive=0\|1\|-1` | one line per show, from PR #56 on: the window the popup is owned by, whether that came from the context's view, from the focus, or from neither (`none` — the page is then shown unowned and still topmost), the rectangle it was placed at, and the immersive flag — which **no behaviour depends on** and which `-1` when there was no thread manager to ask. If this line is present, its rect matches where the anchor resolved, and the window still cannot be seen, what is left is the z-order band, not the anchor: that is R49's open question and it goes back as a decision, not a hack (`immersive` is why the line carries the flag at all) |
| `CANDIDATE_VIEW hidden reason=no-anchor deferred=1` / `no-page` | nothing to anchor to yet (R46's symptom on the build before PR #56 — the failing probe is above it) / no candidate page to show. `deferred=1` means the page is waiting for the layout notification that can still place it: the popup was created hidden for that message, and a `shown` line follows once the anchor resolves. **The wait ends at any hide** — every product-path hide goes through one door (`TextService::hide_candidate_page`), which clears the flag, so a page hidden by a focus change, a teardown, a composition end or an empty projection is not left waiting for the layout that would bring it back |
| `FENCE kind=reposition hidden cid=…` | a re-place request (the layout notification's re-probe, or the `WM_APP` reposition it posts) reached a page that is off screen and **not** waiting for an anchor, so it was refused and nothing moved (PR #56 at `5565972`). One line per refusal, and the normal thing to see after a focus change: a queued message must not re-show a candidate window the user already dismissed, least of all an owned, topmost one landing over the application now in front. It is not a fault and does not mean a candidate was lost: the next key that projects a page shows it again through the normal path. Seeing it while a window **does** reappear on its own — with no new key — is the thing to report |
| `LAYOUT_SINK advise-failed hr=…` | the context would not accept the layout notification, so the page will only move on the next keystroke. Placement and input keep working; nothing else changes (PR #56) |
| `stage=ok` and still no visible window | the anchor is fine and the defect is in placement or visibility. R49's step 4 measured exactly this in the taskbar search box (`stage=ok source=composition rect=1024,2101,1039,2132 clipped=0` with nothing visible): the popup had no owner window and was not topmost, so the flyout covered it. PR #56 owns it to the document's window and tops it (D090); on that build the `shown` line above is the one to read |
| `COMPOSITION_TERMINATED … owned=0 … remaining=0` followed by `BACKEND_RESET reason=terminated\|focus-out\|pop\|deactivate cid=… ok=0\|1` | the application ended the composition — not you pressing Esc — and from PR #57 the Host context is put back without waiting for another keystroke. `reason=` says which door ran it: `terminated` the deferred wake-up, `focus-out` the document losing focus, `pop` the context popped or torn down, `deactivate` the thread stopping the TIP. `ok=0` means the reset was issued and the Host refused it (the link is gone or the context already closed); the note is spent rather than re-armed. This is the line that explains a settings wait that ended by itself. **A `COMPOSITION_TERMINATED` with no `BACKEND_RESET` after it is R51's defect on every build before #57** — that Host context keeps its preedit until the next key in that document, and a save blocked on it names that process. On #57 and later the line may read `reason=focus-out` rather than `reason=terminated` and share the timestamp of the `FOCUS_CHANGED` above it: the focus door can reach the armed intent first, and the wake-up it then beats drains an empty batch, so one reset is still logged exactly once — the owner's 2026-10-30 log shows three repetitions of exactly that shape. **A `FOCUS_CHANGED` with no `BACKEND_RESET` near it is not a lost reset** — a composition the application still owns arms nothing, and the TIP leaves it alone |
| `TEST_KEY mod=lctrl down eligible=1 sent=0 result=none` · `TEST_KEY_UP mod=lctrl up eligible=…` · `BACKEND mod=lctrl down sent=1 result=eaten\|forward\|pass route=…` (PR #57, R52) | which **modifier** was in play — one of the eight positions `lshift rshift lctrl rctrl lalt ralt lwin rwin`, left from right decided by the scan code for `VK_SHIFT` and by the extended flag for `VK_CONTROL`/`VK_MENU` — `down`/`up` for which callback, whether it reached the backend (`sent=1`) and what came back on the `BACKEND` line: `eaten` the engine consumed it, `forward` it went to the application, `pass` the TIP declined to decide. The two `TEST_KEY` lines are the **test** callback, which makes no backend call, so they always carry `sent=0 result=none`; the decision is the `BACKEND` line with the same `mod=`. **Only these eight positions are named this way; every other key keeps the redaction it has always had** — a line naming any other key is written as `privacy=redacted` — so these lines add a key's role, never a character |
| `ENGINE_STATE active=0\|1 im=<name> cid=<client context id> owner=<pid> after=mod-release\|key\|focus\|unknown` | **in the Host's log, not the TIP's** (`%LOCALAPPDATA%\fusion-host\fusion-host-<pid>.log`, `FUSION_HOST_DIAGNOSTICS=1`) — one line each time the engine's identity actually moved, because only fcitx5 knows which input method a context is on and whether it is active at all; the TIP sees preedit and commit frames, not engine state. `after=` names what moved it: a key release (how a Ctrl+Space-style toggle arrives), a key press, the context being bound (`focus`), or a candidate action (`unknown`). `cid=` is the id that client process uses for its own context and `owner=` its pid, which is what joins this line to the process's TIP log |
| `LANGUAGE_MODEL lang=zh_CN loaded=0\|1 path=<resolved file>` (R58) | **in the Host's log** — the Host resolved the package's language model before creating Fcitx. `loaded=1` is the packaged `<package>\lib\libime\zh_CN.lm`; `loaded=0` means it was missing and the Host refused to start, so the engine never ranked without a model. The path is technical only — no typed text. |
| `OPENCLOSE old=open new=closed source=self\|other` (PR #57) | the thread's `GUID_COMPARTMENT_KEYBOARD_OPENCLOSE` compartment changed, and who changed it: `self` is Fusion's own write (marked around the write), `other` is anything else — another input method, the language bar, the framework. The compartment is per **thread**, so this line carries no context id and its `tid=` prefix is its identity. A `HARD_POLICY openclose=closed` with no `OPENCLOSE` line above it says the change predates this TIP instance advising the sink; `source=other` names whom to ask |

**Cleanup:** exit every process of the diagnostic browser (including a background instance it leaves behind) **and**
close the Command Prompt window that set the variable. Exiting the browser does **not** clear `FUSION_TSF_DIAGNOSTICS`
in its parent Command Prompt, so that window would keep the variable for anything else started from it. To reuse the
window, clear the variable first with `set FUSION_TSF_DIAGNOSTICS=` (an empty value is off). If a permanent variable
was set by mistake, remove it at User scope and confirm it is empty:

```powershell
[Environment]::SetEnvironmentVariable('FUSION_TSF_DIAGNOSTICS',$null,'User')
[Environment]::GetEnvironmentVariable('FUSION_TSF_DIAGNOSTICS','User')
```

### R52 capture: the WeChat colon and the lost Chinese (troubleshooting, no fix attached)

R52 has **no cause yet**, and nothing here promises these steps will find one. **Nothing about the behaviour changed
either** — that round only added lines — so an occurrence is not expected to be gone and every one of them is worth
capturing. These steps exist so that the next occurrence can be read at all: on the build before PR #57 the log could
not say which modifier was pressed, whether the engine's own state moved, or who closed the OpenClose compartment — and
the reported symptom (`:` does not come out, Chinese is lost, then `HARD_POLICY openclose=closed` repeats) turns on
exactly those three. Run this on `+8c37702` or any later build — the machine now runs `0.0.0-winui3+02bdfdb`;
on an older build the lines you need are simply absent, and the capture tells you nothing new.

1. Leave both variables set for this user, then sign out and back in so every application — including one that would
   otherwise keep the log settings it started with — runs with them. The Host half is the shipped script, which also
   verifies the new Host actually received it:

   ```
   powershell -ExecutionPolicy Bypass -File "<version dir>\host-diagnostics.ps1" -Enable
   ```

   The TIP half is the user variable: `[Environment]::SetEnvironmentVariable('FUSION_TSF_DIAGNOSTICS','1','User')`.
2. Use WeChat normally. When the colon fails or Chinese is lost, **do not restart WeChat** — the restart destroys the one
   log that contains the moment, and the process would keep whichever `FusionTsf.dll` it loaded at start-up anyway.
3. Note the time to the second, then read that application's pid in 任务管理器 → 详细信息. Its process is **`Weixin.exe`** on
   the versions in use now; older builds ran as `WeChat.exe`. It runs several processes — take the one whose window you
   were typing into, or send them all.
4. Send both files with their paths written out:
   - `%LOCALAPPDATA%\fusion-tsf\fusion-tsf-<pid>.log` — that process's own TIP log. Its `ts=` values are milliseconds since
     the process started, so the clock time you noted is what locates the window inside it.
   - `%LOCALAPPDATA%\fusion-host\fusion-host-<host pid>.log` — the Host log (`FusionHost.exe` is in the same Task Manager
     tab). `ENGINE_STATE` lives here, and its `cid=`/`owner=` are what join a line in it to a line in the first file.
5. What is being looked for, stated plainly so that a negative is still an answer: a `mod=` line whose `sent=`/`result=`
   disagrees with the letters around it; `ENGINE_STATE active=0`, or an `im=` that is not the method you chose, between two
   lines where you were still typing Chinese; an `OPENCLOSE … source=other` you did not cause; or **no `KEY_ARRIVAL` at
   all** in that window, which would mean the keystrokes never reached the TIP and the question belongs to the application
   or to Windows rather than to Fusion.
6. When the round is over, turn both back off — the product default is off, and a stray variable makes every future report
   carry logs you did not mean to collect:

   ```
   powershell -ExecutionPolicy Bypass -File "<version dir>\host-diagnostics.ps1" -Disable
   ```

   ```powershell
   [Environment]::SetEnvironmentVariable('FUSION_TSF_DIAGNOSTICS',$null,'User')
   ```

### The Fusion tray (U7 — installed as `0.0.0-wp7+0094269`)

The decided presentation (D084) now exists as `FusionTray.exe` in the installed version directory. It is started at logon by
its own scheduled task (`FusionTray`, Medium integrity, interactive token) — not from inside the Host (a crashed Host
cannot report itself) and not once per application's TSF DLL. One instance per user × session; a second start exits
quietly, so an upgrade cannot leave two icons.

**What it shows.** Hover the icon: `Fusion: Host running (pid N)` or `Fusion: Host not running`. "Running" is a process
fact: when the Host's backend fences on a timeout or loop exit, the Host signals an unhealthy event that the tray checks
every 2 s to start automatic recovery (since 0.4.2). On the first installed package (`0.0.0-wp7+0094269`, 2026-10-20)
the owner confirmed this tooltip read `Fusion: Host running (pid 41396)`. That historical run did not exercise the menu
commands, the balloon or session-end behaviour; automatic recovery was later owner-checked on `0.4.1+459670e` and
released in [0.4.2](windows-stage6-plan.md#r69-package).

**What it does.** In the merged tray update (fusion-windows PR #30, `main` `504f48c`; included in current releases) a **left click**
opens the settings window, or raises the one that is already open instead of starting a second copy; if Windows refuses to bring
it forward the taskbar button flashes. Right-click keeps every command below, and the menu stays keyboard reachable. On a
Chinese system (since 0.5.0) the menu reads 设置, 重启输入法后台, 打开日志文件夹 and 退出托盘图标:

| command | effect |
|---|---|
| **Restart FusionHost** | runs `restart-host.ps1` from the installed version directory — the same tool as §3 (ignored if an automatic restart is already running) |
| **Open log folder** | opens `%LOCALAPPDATA%\fusion-host` (created if missing). It does **not** enable logging |
| **Exit Fusion tray** | removes the icon. The Host keeps running, and automatic Host recovery stops until the tray starts again |

**When it notifies and restarts (since 0.4.2, [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) / [R69](windows-stage6-plan.md#r69)).** When a running Host exits or signals that its
backend is fenced (`unhealthy`), the tray restarts it automatically in the background (no console window, **no balloon**
within the cap) up to **3 automatic restarts within 30 minutes** (the count resets after 30 minutes with no automatic
restart). On the 4th fault within 30 minutes, automatic restarting stops and the tray shows its fault balloon **once** for
that cap; manual **Restart FusionHost** still works after the cap. A tray that starts while the Host is already absent
says so in the tooltip, stays quiet and does **not** start it automatically. A **manual restart** from the tray, the
Start Menu or the installer, and a **session end**, are recognised as intentional and neither trigger automatic recovery
nor produce the balloon. Recovery (`absent → running`) is silent; the tooltip changes back. A replacement Host under the
same running state refreshes the tooltip's pid and nothing is reported.

**Recovery log and dumps.** `%LOCALAPPDATA%\fusion-tray\recovery.log` is always written (rotates at 256 KiB, keeping one
previous file `recovery.log.1`) and logs only technical fields — UTC time, reason, old/new pids, stop/force-stop results,
dump path or `none`/`failed`, exit status, `cap_reached` and `trigger_skipped` (never keys, text or application names).
Automatic recovery writes a full-memory dump (`%LOCALAPPDATA%\fusion-host\fusion-host-<pid>-<UTC>.dmp`, 2 newest kept)
only before restarting an `unhealthy` Host that was running with `FUSION_HOST_DIAGNOSTICS=1`; dumps may contain recently
typed text and must **never** be shared or uploaded. Both logs and dumps are kept after uninstall. If a stuck Host has to
be force-stopped after the 20 s orderly-stop wait, Fcitx's save does not run and learning since the last autosave is lost.

**A cancelled session end.** The tray exits when the session really ends, so a logoff or restart that another application
then cancels could leave no tray behind. Its own task carries the same User32 1077/1073 cancellation trigger the Host
task uses, so the tray is started again in the same session; a tray that was still running when the end was cancelled
resumes normal reporting instead of staying silent, and does not replay the Host stop that happened during the attempt.
A second start is harmless either way: one tray per user × session is enforced by the tray's own single-instance claim.

**What it does not do.** No per-key or per-application notification, no focus stealing, no input content in `recovery.log`,
it does not start a Host that was already absent when the tray started, and exiting the tray does not stop a running Host
(though exiting the tray stops automatic recovery until the tray starts again). Host diagnostics remain default-off;
the tray never enables them.

**Why a separate logon task.** A task instance stays alive while any of its actions runs, so a long-lived tray action on
the `FusionHost` task would keep that task in the Running state and `restart-host.ps1`'s start (`MultipleInstances =
IgnoreNew`) would be silently ignored — a manual restart would appear to do nothing. The tray therefore has its own task,
which install creates/refreshes and uninstall deletes. **Install and upgrade** stop the tray before the Host (orderly
close, reported if it has to be forced) and start the new tray afterwards; **uninstall** stops the tray and does not
start it again — the task, the icon and the shortcut go away. The manual restart tool writes a short-lived marker so its
own Host stop is not reported as a failure. The marker is honoured for five minutes, so one left behind by a crash cannot
silence a later real exit.

**Only the product's tray is touched.** The installer, the uninstaller and the restart tool act on a tray only when it is
this user's, in this session, and running from `<install root>\<version>\bin\FusionTray.exe`; any version directory
counts, so an upgrade can stop the previous version's tray. A process that merely shares the name `FusionTray` is
reported as `left alone (identity not verified)` and is never signalled.

**Not yet observed on this machine.** Historical note (`0.0.0-wp7+0094269`): in the first tray build, the
session-end suppression and its cancellation recovery had not been exercised end to end; in [0.4.2](windows-stage6-plan.md#r69-package)
([PR #89](https://github.com/choicky/fusion-windows/pull/89)), automatic recovery for exited and unhealthy Hosts is
implemented (with owner crash/cap/mid-composition acceptance on `0.4.1+459670e` and automated tests for suppression and
unhealthy recovery; see [R69](windows-stage6-plan.md#r69)). The two session-end assumptions — that a Host killed during
logoff always ends before the tray sees the session end, and that no application blocks the session end long enough to
race the marker — remain unexercised end to end in a live session.

## 6. Reporting a problem

Only when something goes wrong. Include:

- **time** (local, with date);
- **application** and window/field (e.g. Notepad, Firefox address bar);
- **symptoms** (what appeared, what was expected);
- **reproduction** if known (keys/actions in order);
- **candidate identity** — the version directory name (`C:\Program Files\Fcitx5 Fusion\<version>`) or the package name;
- **logs**: `%LOCALAPPDATA%\fusion-host\` (if diagnostics were enabled), `%LOCALAPPDATA%\fusion-tray\`
  (`recovery.log` / `recovery.log.1`), the normal TSF folder `%LOCALAPPDATA%\fusion-tsf\`, **and the taskbar search box's
  AppContainer folder** `%LOCALAPPDATA%\Packages\microsoftwindows.client.cbs_cw5n1h2txyewy\AC\fusion-tsf\` — a search-box
  problem writes only into the AC folder, so a report about the box is unreadable without it. Collect only the technical
  logs in one ZIP with this single ready-to-paste block (it only reads `*.log` and `recovery.log.1`, skips `.dmp`
  process dumps so they never leave the machine, and changes no setting):

  ```powershell
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  $out   = Join-Path $env:USERPROFILE "fusion-logs-$stamp.zip"
  $dirs  = @(
      "$env:LOCALAPPDATA\fusion-host",
      "$env:LOCALAPPDATA\fusion-tray",
      "$env:LOCALAPPDATA\fusion-tsf",
      "$env:LOCALAPPDATA\Packages\microsoftwindows.client.cbs_cw5n1h2txyewy\AC\fusion-tsf"
  )
  $stage = Join-Path $env:TEMP "fusion-logs-$stamp"
  New-Item -ItemType Directory -Path $stage -Force | Out-Null
  foreach ($d in $dirs) {
      if (-not (Test-Path -LiteralPath $d)) { Write-Host "missing: $d"; continue }
      $files = @(Get-ChildItem -LiteralPath $d -File | Where-Object {
          $_.Name -like '*.log' -or $_.Name -eq 'recovery.log.1'
      })
      if ($files.Count -eq 0) { Write-Host "no logs: $d"; continue }
      $leaf   = Split-Path $d -Leaf
      $parent = Split-Path (Split-Path $d -Parent) -Leaf
      $dest   = Join-Path $stage "$parent-$leaf"
      New-Item -ItemType Directory -Path $dest -Force | Out-Null
      $files | Copy-Item -Destination $dest -Force
  }
  if (Get-ChildItem -LiteralPath $stage -Recurse -File -Force) {
      Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $out -Force
      Write-Host "Wrote $out"
  } else {
      Write-Host 'No log files found; nothing to collect.'
  }
  Remove-Item -LiteralPath $stage -Recurse -Force
  ```

The TSF log's `SERVICE_CREATED dll=` field names the DLL each process actually loaded, and Windows may show a long-open log file with a stale last-write time, so collect logs by running process, not by time alone.

No daily report is required, and no feedback is needed for a day without problems. Resource observations stay incidental
(Task Manager's Host memory/handle count if something looks wrong); there is no mandatory benchmark or monitoring.

## 7. Known limitations at this scope

- **Browsers: the candidate popup now appears in normal use** (R25 — **recovered, owner-confirmed 2026-10-20** on package
  `0.0.0-wp7+995e5a5`, source `995e5a5`). The owner reported "firefox 和 edge 目前正常" after installing that package and
  restarting the browsers, so the persistent "no candidate popup in a browser field" incident is closed at this
  current-use scope; it is not a claim about every field on every site.
  - **Measured cause (2026-10-20):** Firefox answers `ITfContextView::GetTextExt` with `TS_E_NOLAYOUT` (`0x80040206`) for
    the whole composition on every keystroke, so nothing could be anchored and the page stayed hidden; composition and
    commit never used the anchor and kept working. The same context answers the selection/caret range from the second
    keystroke, which is what fusion-windows PR #25 falls back to (`source=composition-caret`).
  - **Historical measurements, unchanged:** in fresh isolated processes with the installed package the popup appeared
    from the first keystroke in the Firefox and Edge address bars and from the second in a page textarea and the Gemini
    composer. The owner's earlier per-field table (Gmail compose, the ChatGPT editor, the Gemini editor, all Edge cells)
    described browser processes that had never loaded the installed build — one of them built from source with no
    candidate-window code at all — and is kept as a measurement of those builds, not of this package. The individual
    fields of that table were **not** re-checked one by one; the recovery rests on the owner's report for normal Firefox
    and Edge use.
  - **Remaining limit (R46 — cause measured, fix built and packaged, owner check pending):** in web content there are
    two moments when neither the composition range nor the caret has layout yet — the **first keystroke of a
    composition**, and the **first keystroke after you pick a candidate mid-word** — and at those moments the popup
    disappears for the rest of that word until you type one more key, which brings it back. It is not only a one-key
    gap: measured 2026-10-28 on the build installed then, `+51467cf`, it happened 151 times in one browser process's log. The fix
    keeps the popup at the last position that did resolve (`ANCHOR_PROBE stage=ok source=last-good`) and re-places it as
    soon as the application lays the text out (`source=layout-change`, in a read-only session that writes no text) —
    fusion-windows PR #56, first packaged as `fusion-0.0.0-winui3+5565972-setup.exe`, then carried by
    `fusion-0.0.0-winui3+8c37702-setup.exe` (installed 2026-10-30) and by every later build. `+8c37702` also places the page that
    has **no** anchor yet: it is deferred (`hidden reason=no-anchor deferred=1`), its window is created hidden so the
    layout notification has something to place, and it appears as soon as the layout arrives instead of waiting for the
    next key. And a page you have **stopped** looking at stays stopped: the same build gives every hide one door and
    refuses a re-place for a page that is off screen for any other reason (`FENCE kind=reposition hidden cid=…`), so a
    layout that finishes late can no longer put a candidate window back over the application you moved to. **The [current build](windows-stage6-plan.md#r69-package)
    carries all of this; the browser case is still the owner's to confirm (R46), and until it is confirmed the
    workaround stays where it was — one more keystroke brings the window back.**
  - **If a field ever shows no popup again:** restart the browser first (see the next bullet) and then, if you want to
    report it, run the optional capture in §5 "R25 browser capture" — it gives the exact steps, the log location and
    what to report.
- **After installing a new package, close and reopen the applications you want to test.** A process keeps the
  `FusionTsf.dll` it loaded at startup, so an already-running browser or editor can still show the previous build's
  behaviour — and only that build's diagnostics — until it is restarted. This is the same loader fact recorded as R28.
  Measured on 2026-10-20: a browser started three days earlier still held a development build, and the Edge process used
  for that day's report held one built from source that has no candidate-window code at all (`stage3c1`, base commit
  `5794a36`), so its "no popup in the address bar either" result described that old build rather than the installed
  package.
- **Shuangpin candidates in the wrong order on a machine without the 5700X build directory (R58, builds up to `+cd9722f`).**
  The readings are right but the ranking is wrong: `le` can show 忇 叻 … 扐 砳 before 了, and `dj ui` can show 但使 before 但是.
  Those builds carried the compile-time language-model directory of the machine that built them
  (`C:\Users\choicky\worktmp\fusion-windows\r53-runtime\runtime-release\lib\libime`), so on another machine `zh_CN.lm` never
  loaded and libime ranked without it; the 5700X and 7700 worked only because that path existed there. **Workaround used:** copy
  the package's `lib\libime` to that exact path and restart the Host (learning data collected while the order was wrong was then
  discarded). **Fixed since the R58 build (`+caddf6a`)**, which loads the package's own `lib\libime\zh_CN.lm`; the current
  release carries the fix. Install the
  [current build](windows-stage6-plan.md#r69-package) and follow the history reset and — only on the machine where
  that workaround folder exists — the cleanup instruction in §1. See the [R58 row](windows-stage6-plan.md#r58).
- **Typing can switch to English or stop producing text** (R54).
  In Excel and Notepad--, keys can do nothing at all. One application that has used many fields can
  cause the problem across applications. To recover, switch the Windows input method away from Fusion
  and back **in the application that used many fields** (usually Firefox), or restart that application.
  Build `+02bdfdb` bounds how many inactive fields retain a context. If this still happens, report
  the **time** and **application** and send the TIP and Host logs described in §5 and §6.
  See the [R54 row](windows-stage6-plan.md#4-findings-register) for the evidence and follow-ups.
- **The taskbar search box stopped accepting keys after one character (R55, reported on `+02bdfdb`, installed on the 5700X on 2026-11-29).** On that build, a commit
  through `InsertTextAtSelection` could read back a different character, which made the TIP treat a successful write as
  uncertain and then eat every later key in that context — 118 `CANCELLED_RECOVERY` lines in the reported session — and
  the box stayed dead because `SearchHost` keeps the same `ITfContext` when the box is closed and reopened. Notepad and
  Firefox were unaffected. **Recovery:** with the search box open, switch the Windows input method away from Fusion and
  back (`Win`+`Space`); if that does not work, end `SearchHost.exe` in Task Manager (详细信息) and reopen the box —
  Windows starts a fresh process. The build to install is the [current release](windows-stage6-plan.md#r69-package).
  See the [R55 packaged row](windows-stage6-plan.md#r55-package) for superseded releases. For a report, include the normal and AppContainer TSF logs by running the
  ZIP block in §6. The [R55 row](windows-stage6-plan.md#4-findings-register) records the search-box check
  and daily-use acceptance.

  To check Word on the [current build](windows-stage6-plan.md#r69-package):

  1. Open Word and start a blank document.
  2. Type one paragraph quickly in Chinese, then one quickly in English. Press Enter three times during the check.
  3. Close Word.
  4. Collect the logs using the ZIP block in §6.

  The reviewer reads `waits`, `queued-behind`, `eaten_waiting`, `lost` and `settled` from Word’s
  `CONTEXT_TEARDOWN` lines. See [architecture §7.3](windows-architecture.md#73-回调不可用--drain-无法在-pass-前到达所需-terminal) for their meaning.

- **A Shift press during a composition could clear the preedit without committing it (R56, reported on 2026-11-30 on
  the then-installed `+861e4eb`).** In 双拼, `Shift_R`+`A`, then releasing it and pressing `Shift_L` (or `Shift_R` again),
  erased the composing letter instead of keeping it, so the next `i` composed only `i`. A lone Shift after a partial
  syllable (for example `nihk`) committed nothing, even though `SwitchInputMethodBehavior` is CommitPreedit (Enter did
  commit the raw input). Text that was already committed was not affected. The fix was first packaged as
  the R56 owner-test build `0.0.0-winui3+cd9722f` ([R56 packaged row](windows-stage6-plan.md#r56-package), superseded):
  it leaves a key the engine forwards alone, so Fcitx settles the Shift itself
  ([architecture §7.3](windows-architecture.md#73-回调不可用--drain-无法在-pass-前到达所需-terminal)). The current
  release carries it; install the [current build](windows-stage6-plan.md#r69-package). Its owner acceptance is tracked in
  the [R56 row](windows-stage6-plan.md#r56).

- **The taskbar search box: 双拼 activates and composes there on `0.0.0-winui3+51467cf`, but the candidate window is
  not visible (R49).** The box's text field belongs to `SearchHost.exe`, which runs in an AppContainer, and Windows
  offers a text service to such a process only when the service declares that it runs in one. Measured on 2026-10-26:
  declaring the capability made the box activate Fusion, and two barriers then stood in order — the Host's pipe refused
  that process with `ERROR_ACCESS_DENIED`, and with a grant in place the identity check failed because it opens the
  Host *process*, which an AppContainer may not. **Both are fixed in fusion-windows PR #55** (D089): the data pipe
  names that one package with client-only rights — no right to create a second pipe instance, no administrative
  right — and an AppContainer client verifies the pipe object (its session, its owner, and that it is not a
  low-integrity object) instead of the Host process. The claim and stop events stay user-only, and no other
  AppContainer or LPAC application is supported.
  **The owner ran the checklist on the installed build on 2026-10-28 (the 5700X,
  `fusion-0.0.0-winui3+51467cf-setup.exe`, 105 279 868 B, SHA-256
  `E94DE186A041F4C32EA152D4EED25433442CCCF9A1DF48C5D0DB46BD4871484A`, unsigned, so Windows may show SmartScreen
  first):** the box activates 双拼, shows an underlined preedit, and Space commits the first candidate into it — the
  box's own log records the link succeeding and the anchor resolving. **What does not work is the candidate window:
  nothing appears**, so a search whose answer is not the first candidate cannot be finished in the box yet. The log
  says the window was created and placed, so the popup exists where the flyout is drawn and the owner sees only the
  flyout: on that installed build Fusion's popup has no owner window, is not topmost, and every raise uses `HWND_TOP`.
  **D090** is the owner's decision of 2026-10-28 that
  answers it — the popup is owned by the document's own window (`GetActiveView` → `GetWnd`, falling back to the focus
  window) and kept topmost, as Microsoft's SampleIME and CorvusSKK do, in **every** application rather than only in the
  immersive box. It is implemented and unit-tested in fusion-windows PR #56, and the build that first carried it —
  `fusion-0.0.0-winui3+8c37702-setup.exe` (105 310 350 B, SHA-256
  `78D4FE28B0AE2DFBC0EF11098059BDBC980E56F926FB344FBAC265ACA529674F`, unsigned) — was installed 2026-10-30 at 11:40:32;
  it carried that PR plus R51's reset, and the owner verified R51 on it the same day (the R51 row of
  `docs/windows-stage6-plan.md`). Every later head descends from it; the machine ran
  `0.0.0-winui3+6d03ac1` (2026-11-01), then `+a496c84` (2026-11-26), `+6a571bb` (2026-11-29 afternoon) and now runs
  `0.0.0-winui3+02bdfdb` (installed 2026-11-29 at about 18:44). **What is still not reported is the search box itself** — the popup's visibility
  there is the check that is outstanding. Its `+5565972`-only predecessor (105 297 413 B, SHA-256
  `5E13035ACEE758786188FC88777A9749D2D0DFB64148C97C062AECE56CB0598C`) is superseded by it; the `+407a0ce` build both
  supersede must not be installed — it re-shows a candidate window the user already dismissed.
  One thing that build no longer does is hide the page when the application reports no window at all: it is shown
  unowned and still topmost, and the diagnostic line says `owner-source=none`. Hiding it was a regression against the
  build before the owner work, which displayed the popup in that case.
  The installed build carries it and the box is the part still outstanding, so until it is checked there, use the box only where
  the first candidate is the one you want, or type in an application window where the popup is visible. Win+R, the editors and the browsers are unaffected
  either way — but ownership is also what makes the popup stop floating over a different application, so on this build the
  popup should disappear when its own application window is minimised or closed. The owner's 2026-10-30 daily-use
  regression across 记事本, Edge, Firefox, 微信 and the taskbar search box is reported as passing, which is ordinary use
  and not that box's own visibility check.
  **One session is reported where the box went quiet while typing.** No cause is established for it, and the log named
  with that report belongs to a non-AppContainer process rather than to `SearchHost`; the R49 row of
  `docs/windows-stage6-plan.md` keeps the measurements. The next checklist asks which key stalled and roughly how long,
  because "the box went quiet" is not yet a measured fact about any specific code path. **R55 later measured one
  shape of this** — a successful write classified as uncertain after a readback mismatch — so read the R55 bullet above
  and the R55 row for the cause, the recovery and the fix; this R49 note keeps only what was known then.
- **Typing over selected text did not replace it (R50).** With committed text selected, a 双拼 syllable composed at the
  start of the selection and left the selection in place, instead of the first candidate replacing it the way the other
  input methods do. The cause is in this product, not in the application: `apply_state_text` collapsed the selection to a
  point at its own start before handing it to `StartComposition`, and a zero-length range cannot be replaced. **Fixed in
  fusion-windows PR #56**: the composition now starts on the range exactly as TSF returned it, so the first write
  replaces the selection. If the first write fails, the new composition is detached and the selected text stays in place
  ([architecture §16](windows-architecture.md#16-candidate-ui--unfrozen)). The original fix is
  built and packaged (first as `fusion-0.0.0-winui3+5565972-setup.exe`, and again in every later build, including the installed
  `fusion-0.0.0-winui3+02bdfdb-setup.exe`; `+6d03ac1` and `+a496c84` were installed before it) and has **not** been executed against a
  registered application here. The round-4 COM fixture exercises a non-empty selection.
  **It is on the machine, so what is owed is the behaviour itself:** select committed text, type two 双拼 keys, and the
  selection must be gone, replaced by the first candidate. If the selected text survives the syllable, that is this row
  reporting a failure; the workaround of pressing Delete first belonged to the builds before the fix.
- **Notepad-- 3.4 crashed on Win+Space with the 76bc009 package** (R35). The cause was the TIP binding to Notepad--'s
  own older `MSVCP140.dll`, not the input behaviour; fusion-windows PR #21 removed the CRT mutex that triggered it, and
  the owner confirmed on the repair package that switching to Fusion no longer crashes. That covers the activation crash
  in this application, not universal Notepad-- compatibility. Other applications that ship their own older
  `MSVCP140.dll` would have shown the same crash.
- **Notepad--: Enter did not start a new line** while Fusion was the Chinese input method, after committing with Space
  (R36). The TIP claimed the key and then handed it back, and that application had already stopped handling it;
  fusion-windows PR #23 (merged) leaves an idle Enter to the application. **Confirmed by the owner on 2026-10-20 with
  `0.0.0-wp7+24914ff`:** the `nihao` → Space → Enter sequence inserts the newline again. Enter during a composition,
  and candidate selection, are unchanged.
- **WeChat: Backspace, Delete and the arrow keys stopped working after Chinese text was committed** (R37, owner report
  2026-10-22). They neither deleted nor moved the caret while Fusion was the Chinese method, and worked again after
  `Win+Space` to another input method or `Ctrl+Space` to English. What is confirmed is the Fusion side: with nothing
  composing, the TIP claimed those keys although the engine only hands them back, and a claim made at that point cannot
  be taken back later in the same key press — which is what an application deciding on that first answer would drop.
  What WeChat itself does was **not** captured, so treat the fix as implemented, not as a proven cure. fusion-windows
  PR #34 claims those keys only while they really are engine work (a composition, a candidate page, unfinished work) and
  keeps them engine-owned while composing; every other key kept the admission it had before, including the function
  keys you may have bound as Fcitx global hotkeys — the first version of the fix would have blocked those.
  **R53 narrows that promise:** the stopgap in fusion-windows PR #59 leaves the whole function row, Apps, PrintScreen and
  Pause to the application whenever nothing is composing, so a binding you made to one of those keys no longer reaches
  Fcitx in that state — the R53 bullet below says what you get back and what it costs.
  **Owner-confirmed on 2026-10-22:** after installing the package built from that change, the owner reports the WeChat
  editing keys work again. That confirmation covers these keys in WeChat; it is not a claim about every key in every
  application, and it does not turn the WeChat-side mechanism into a measured fact — it was never captured. If a key is
  ever lost again, take the ordinary per-process capture from §5 and read its log: a key the TIP still claims is followed
  by a `CLASSIFY` line, while a key left to the application shows `TEST_KEY` alone.
- **Explorer: `F2` renamed nothing and `F5` refreshed nothing; Notepad++: the letters stopped appearing after the `Shift`
  toggle to English** (R53, owner report 2026-10-30). Same mechanism as the two bullets above, one state further out:
  Fusion claimed the key in its first answer, the engine then only handed it back, and an application that decides from
  that first answer never delivers the key itself — so the key was claimed and lost. fusion-windows PR #59 fixed
  it, and the owner kept its rules on 2026-12-24: that first answer now refuses a key when the engine has reported itself off for that
  window, and refuses the character-less keys the idle engine is measured handing back — the function row `F1`–`F24`,
  Apps, PrintScreen, Pause, ScrollLock, and the browser/volume/media block. **The owner verified this on
  `0.0.0-winui3+4348769` on 2026-11-01** — the seven checks below — and every later build, including the [current 0.7.0 release](windows-stage6-plan.md#r86-package),
  carries the same behaviour plus the two Host-restart fixes and the [R71](windows-stage6-plan.md#r71) narrowing below. On a build carrying it:
  - **`F2` renames and `F5` refreshes in Explorer again**, in 双拼 and in English alike, and the letters, digits and
    punctuation you type after tapping `Shift` go into the document instead of vanishing; `F5` in Notepad and
    `F11`/`F12` in a browser belong to the application again while nothing is composed. **Confirmed by the owner on
    `+4348769`, 2026-11-01**, together with Notepad++, Notepad and the search box.
  - **The first letter after each `Shift` toggle arrives** — the "press it twice" limit of the first head is fixed in
    the same PR (`+4348769`). That key is still claimed, because the state Fusion reads travels only on a key the engine
    answered and the `Shift` that turns Chinese off is answered while Chinese is still on; but the engine hands it back,
    and the shell now delivers that character itself, once, exactly as it already did for a key the engine declines.
    Only a key that carries a character is delivered this way: `Return`, `Esc`, `Tab` and the function keys keep the
    route they had.
  - **Clicking a candidate with the mouse no longer stops Chinese input** (`+4348769`). A selection, a page turn and a
    cursor move are not key events and carry no engine state; before that fix one click made Fusion read "the engine is
    off", so every letter after it went in as English until you pressed `Shift`.
  - **A Fcitx hotkey you bind to one of those keys stops working while nothing is composing**, in the applications that
    decide from the first answer. Fcitx's own defaults bind none of them, which is measured here; the owner kept
    this rule on 2026-12-24 ([R53 results](windows-r53-pairing-and-soak.md#r53-results)).
  - `ScrollLock` no longer types an `e`, and it no longer needs a workaround: `VK_SCROLL` is `0x91` in `winuser.h`, not
    `0x45` — `0x45` is the letter `E` — so the earlier note that the two were one key was simply wrong. ScrollLock now
    belongs to the keys refused while nothing is composing, like `F2` and `F5`, and the keyboard's ScrollLock light still
    toggles.
  - **If the Host restarts while you are working, the next key still types** (`+46191e7`). Fusion learns whether the
    engine is on from the Host that answered; after a restart that answer belonged to a Host that no longer exists, and
    a window that never typed again kept treating itself as English. The answer now travels with the Host identity, so
    the first key after a restart goes to the new engine.
  - **The whole keyboard was measured, and the limits above are now a counted list in `docs/windows-key-matrix.md` and its CSV** (first run at `136a5ef`; the current run is at `3443483`, after R71). Every key a keyboard produces, in six states, with and without modifiers, was run against the pinned engine. What the stopgap promises holds cell by cell: an idle `F2`/`F5` is the application's, a letter in the English state is the application's, and the first key after the toggle arrives exactly once. What is left is one large shape and one small one. **Large: while you are composing, the function row is still claimed and still handed back**, so `F5` or `F12` pressed with a pinyin string on screen does nothing in an application that decides from the first answer — finish or cancel the composition first. `Insert` has the same shape while a composition is live, and Home/End/PageUp/PageDown/arrows with `Shift` while composing are claimed too. The numeric keypad with `NumLock` off is those same keys, so `Numpad 0`, `Numpad 9` and `Numpad 3` inherit the `Insert`/`PgUp`/`PgDn` gap. (`Escape`, `Tab`, `Insert`, `PageUp`/`PageDown` while nothing is composing were lost too until 0.4.1 — see the R71 bullet below.) **Small: no Ctrl chord ever reaches Fcitx**, so a Fcitx binding on `Ctrl+Space`, `Ctrl+;`, `Ctrl+.`, `Ctrl+1..9`, `Ctrl+Return`, `Ctrl+Backspace`, `Ctrl+Delete` or `Ctrl+Left/Right` does not work through Fusion; `Ctrl+Space` still switches, through Windows' own open/close toggle rather than through Fcitx. The verdict-by-verdict counts and the `0565f8b` delta are in `docs/windows-key-matrix.md` + `.csv`.
  - **A character-less key as the very first key after a toggle.** The matrix is the truth: `Return` and the function row are `ok`, because rule 2 refuses them whenever nothing is composing, including right after the toggle. Since 0.4.1 ([R71](windows-stage6-plan.md#r71)) `Escape`, `Tab`, `Insert`, `PageUp` and `PageDown`, and with `NumLock` off keypad `0`, `3` and `9`, are `ok` there too. Only a key that *carries* a character needed the delivery fix; a character-less key is decided by the composition and panel gates.
  - **Status: implemented, measured against the pinned engine, and owner-verified on `+4348769` (2026-11-01).** If a
    key is still dead on a build carrying it, take the ordinary per-process capture from §5 and report four things:/n    which key, which application, Chinese or English, and whether something was being composed at that moment.
- **Notepad++ and Notepad--: `Tab`, `Shift+Tab`, `Escape`, `PageUp`, `PageDown` and `Insert` did nothing while nothing
  was composing**, in Chinese and after the `Shift` toggle to English ([R71](windows-stage6-plan.md#r71), owner report
  2026-12-14). **Fixed in 0.4.1:** Fusion now claims these keys only while something is being composed or its candidate or
  hint panel is showing, so in those editors `Tab` indents, `Shift+Tab` unindents, and `PageUp`/`PageDown` and `Insert`
  work as they do with the WeChat IME (owner-accepted 2026-12-14 in Notepad++ and Notepad--). **The cost, accepted by the owner:** a Fcitx global
  hotkey you bind to one of these keys does not fire while nothing is composing in an application that decides from the
  first answer, the same trade as for the function keys above.
- A new application window should start with Fusion open (U6, owner decision 2026-10-19; implemented in fusion-windows
  PR #20 and **awaiting its first real-window confirmation**). Check with Fusion already selected (see §1). If a new
  window still starts closed, press Ctrl+Space once and report it with the time and the application.
- **The tray monitors Host existence and backend health, and restarts the Host automatically up to a cap** (U7, [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7), released in [0.4.2](windows-stage6-plan.md#r69-package)).
  `Fusion: Host running (pid N)` is still a process-existence tooltip; when the Host's backend fences (2 s request bound,
  R7) or exits, `FusionTray` automatically restarts it (up to 3 times in 30 minutes, one
  balloon at the cap; exiting the tray stops automatic recovery). See §5 for `recovery.log`, gated dumps, uninstall
  retention and manual recovery after the cap.
- **Windows shortcut limits.** Fusion does not deliver `Ctrl`/`Alt`/`Win` combinations or lone modifiers other than
  Shift to the engine. The Windows input-scope policy still applies. `Shift`+`Return` commits raw input only because the
  Pinyin `CommitRawInput` option lists it. <a id="lone-shift"></a>**A lone `Shift` is the "temporarily switch input method" key.**
  In **快捷键 → 中英文切换**, **使用左 Shift** selects the default binding (`Hotkey/AltTriggerKeys`, `Shift_L`): tap it
  once and the keys go to the application — English, nothing composed — and tap it again and you are back in the input
  method you were using, Shuangpin or Pinyin, without changing any scheme. It is not a way to rotate between schemes and
  not the Windows input-method switch (`Win+Space`, or `Ctrl+Space` where Windows does it); those stay as they were.
  `Shift`+key combinations are ordinary text input and never toggle, a right `Shift` only does something if you bind the
  setting to it, and holding `Shift` down does not repeat the switch. **Implemented and verified against the engine in isolation,
  not yet verified in a real application; owner acceptance is pending** (plan R38): install the [current build](windows-stage6-plan.md#r69-package),
  click into a text field and tap the key the settings page shows. Whether a window is in the switched-off (English) state is
  judged by **that window's own input context**: a background window that is switched off passes its typed characters straight
  to the application even while another window is still composing in Chinese, and it is not read off whichever window most
  recently had focus. In the English state, since the R53 stopgap (fusion-windows PR #59) and R71 (0.4.1), Fusion takes no character-less key while nothing
  is composing except a lone `Shift`, and a character you type reaches the document either way: a key you bound to
  切换输入法 (for example `F6`) no longer turns Chinese back on in an application that
  decides the key's owner from that first answer, because claiming it there is what lost the keys in the first place. Tap
  `Shift` again, or use `Win`+`Space`, to come back. Before that change such a binding did reach Fcitx. The owner kept
  the current rule on 2026-12-24 ([R53 results](windows-r53-pairing-and-soak.md#r53-results)). A lone `Shift` does not commit raw input either, and
  numpad Enter behaves as ordinary `Return` because Windows delivers it as the same virtual key. The list manages the two
  methods this runtime defines (pinyin, shuangpin); dictionaries, addons and `External` tools are not included.
  **Known behaviour:** every Shift key-down is consumed by the TSF service so the engine can see a lone press; a Shift release
  that is not admissible (because document work is outstanding) is not claimed by the TIP — it is passed to the application and
  never reaches the engine, so the lone-Shift toggle does not fire and needs a second press.
- The TIP still has development identifiers (R29). Its name is **Fusion 输入法** since 0.5.0 ([R76](windows-input-indicator.md#input-indicator-design)). The installer is
  **unsigned**, and signing and a distribution channel are not decided (U4).
- Automatic Host recovery ([D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7), [R69](windows-stage6-plan.md#r69), released in [0.4.2](windows-stage6-plan.md#r69-package)): an exited or alive-but-unhealthy
  Host is restarted automatically up to 3 times in 30 minutes (one balloon at the cap; exiting the tray stops automatic
  recovery; use **Restart FusionHost** after the cap). While the Host is recovering, typing falls back to English, any
  stale preedit is removed, and **Enter may need a second press** if the preedit could not be cleared synchronously before
  it; if a stuck Host has to be force-stopped, learning since the last autosave is lost. `%LOCALAPPDATA%\fusion-tray\recovery.log`
  is always written, dumps are written only with `FUSION_HOST_DIAGNOSTICS=1` on the Host (2 kept, may contain typed text,
  never share), and both are kept after uninstall (details in §5).
- Multi-account machines: the logon task name is global (R32, hypothesis); this guide covers one interactive account.

**No zero-loss, zero-corruption or automatic-recovery guarantee is made.** The mechanisms give explicit terminals for the
scenarios in `docs/windows-stage6-plan.md` §8.2; a problem is assessed and repaired by impact under the daily-use policy.

## 8. Acceptance

WP5 and WP6 are accepted through this daily-use period: the owner reports a problem when one occurs, it is repaired by
impact, and **closing the period without reported problems is the acceptance** (owner decision 2026-10-19, D084). No
separate fault-injection or application-matrix campaign is required. Daily use is **not** complete until the owner says so;
unexecuted scenarios are never recorded as PASS.
