<a id="r8-design"></a>
# R8 · Fusion in 32-bit applications

**Accepted by the owner 2026-12-27,** including that the 32-bit part is always installed. This document is the design authority for R8. The [R8](windows-stage6-plan.md#r8) row holds the scope and the status. Scope: 32-bit applications on 64-bit Windows. The Host, the tray and Settings stay x64. 32-bit Windows and ARM64 stay excluded.

Evidence: the agent's feasibility report of 2026-12-27 ([fusion-controller #179](https://github.com/choicky/fusion-controller/issues/179#issuecomment-8099344073), fusion-windows `1dae0e8`, protocol 11), and a static review of fusion-windows `395cc17` and [Weasel](https://github.com/rime/weasel) `3c7b5a5`.

## What is known

- All four required applications are 32-bit by their file headers: WeCom, Foxit PDF Reader, Xshell 8, and the WPS writer, spreadsheet and presentation programs.
- The x86 TIP builds with the current warnings as errors, without a source change. It adds about 0.5 MB before runtime libraries.
- x86 and x64 encode and decode the same protocol bytes (6 of 6 frames, 12 of 12 cross-decodes). A 32-bit client exchanged Hello, Bind, Send, Reset and Unbind with an isolated x64 Host. Repeated on protocol 12 in step 1: 7 of 7 frames, 14 of 14 cross-decodes, and the live exchange.
- Not known: typing in a real 32-bit application, activation by Windows, and an upgrade while a 32-bit application is open.

## Design

**1. One TIP source, two DLLs.** The package gets `bin32\FusionTsf.dll` beside `bin\FusionTsf.dll`, with the same class, profile, version and resources. Both are always installed. An option would only create a second kind of installation to support. The x86 DLL has its C++ runtime linked in and ships no runtime files. An application that has already loaded its own older `MSVCP140.dll` makes a DLL with a dynamic runtime use that copy ([R35](windows-stage6-plan.md#r35)). With an old enough copy the DLL may not load at all. Weasel links the runtime in for the same component. The x64 DLL keeps its present linkage. The import list of the packaged x86 file is checked.

**2. Build.** `FUSION_WITH_FCITX5` selects the IPC client of the TIP and the Host with the engine together. Split off the client part, so that an x86 configuration builds the TIP and its tests without Fcitx, LibIME or a 32-bit engine. The x64 build keeps its present result.

**3. Registration has one owner for each part.** Windows keeps the COM class separately for 32-bit and 64-bit programs. The input method profile, its categories and the enabled state are shared.
- The x64 DLL registers what it registers today.
- The x86 DLL registers and removes only its own COM class. Weasel lets each DLL run the full registration. Then the last one decides the icon path, and removing one removes the shared profile for both.
- Each DLL is registered by the `regsvr32` of its own type, by full path.
- Order at install: x86 class, then x64. The installer checks both classes and any per-user class in either view. A failure stops the install at a named step, as today. A repeated install repairs a partial one.

**4. Upgrade.** This is the main risk.
- `Get-FusionLoadedModuleInventory` uses `Process.Modules` in 64-bit Windows PowerShell. That call does not list the 32-bit modules of a 32-bit process, as a test process confirmed in step 2. They must be [asked for explicitly](https://learn.microsoft.com/en-us/windows/win32/api/psapi/nf-psapi-enumprocessmodulesex). An old folder used only by a 32-bit application would look free, and its removal would delete part of it.
- So the check asks for modules of both types. Before a folder is removed, the installer also confirms that both of its TIP DLLs can be opened for writing. A DLL in use refuses this, whoever holds it. If one refuses, nothing in the folder is removed.
- The notice about applications that still use an older version covers both types and lists an application once.
- Applications already running need one restart, as today.

**5. Uninstall.** Remove the x86 class, then the present x64 path. Only registrations that point into the Fusion folder are removed. A per-user class is reported and left alone, in both views. A part that cannot be removed is reported by name and does not stop the rest, and a second run completes it. The question about user data stays one question.

**6. Diagnostics.** The status output shows both classes. Log lines name the process type. No new content is recorded.

**7. Everything else is shared.** One Host and one tray serve both types. The per-application rules of [R81](windows-app-input-state.md#r81-design) use the executable name and need no change. The built-in Xshell entry starts to work.

## Not in scope

Applications run as administrator and sandboxed applications are measured in the trial, without a promise ([R10](windows-stage6-plan.md#r10)). An application that uses only the old IMM interface is recorded if one is found.

## Delivery

| Step | Machine | Content |
|---|---|---|
| 1 | 7700 | **Done 2026-12-27.** [fusion-windows PR #108](https://github.com/choicky/fusion-windows/pull/108), merge `7dd2b39`: build split, x86 TIP, registration ownership, both-type tests on protocol 12 |
| 2 | 7700 | **Done 2026-12-27.** [fusion-windows PR #109](https://github.com/choicky/fusion-windows/pull/109), merge `287ae08`: package, installer, uninstaller, holder check, diagnostics |
| 3 | 7700 | One package, then the owner's trial |

Step 1 alone changes nothing for users, because the package does not contain the x86 DLL yet.

## Acceptance

**Isolated.** The protocol, admission, key and recovery tests that need only the TIP and a private Host run for x86 with the same cases as x64, and the counts are reported for each type. Registration runs through the injected interface: the x86 DLL touches only its class, in both directions. Installer tests use scratch roots for both views and cover a fresh install, an upgrade from a version without the x86 DLL, a repeated install, a failure after the first class, a per-user class in either view, and uninstall. A 32-bit test process holds an old DLL: the folder stays complete, and the notice names the process.

**Owner's trial.** In WeCom, Foxit PDF Reader, Xshell and WPS: type Chinese and English, choose candidates, check the candidate position, switch with Shift, close the document while typing. In Xshell the state starts in English. Upgrade once with WeCom open, then again after closing it. Word, Notepad and Firefox behave as before.
