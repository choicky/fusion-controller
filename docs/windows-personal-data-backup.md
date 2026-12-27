<a id="r82-design"></a>
# R82 · Back up and restore personal data on Windows

**Accepted by the owner 2026-12-27.** This document is the design authority for R82. The [R82](windows-stage6-plan.md#r82) row holds the scope and the status. Order: after [R8](windows-32bit-applications.md).

Evidence: static review of fusion-windows `6e7c52d`, and the agent's Linux measurements of 2026-12-27 ([fusion-controller #180](https://github.com/choicky/fusion-controller/issues/180#issuecomment-8099305029)). The first version (PR #110) passed its isolated tests on Windows and the owner’s trial on the 7700, see the [R82](windows-stage6-plan.md#r82) row. Point 3a passed its isolated tests on Windows (PR #116).

## What is known

- The three learned files (`user.dict`, `user.history`, `mixed_english_user.tsv`) gave identical candidates after a move between two separately built Linux engines (12 of 12 comparisons).
- The engine has no public way to merge two sets of learned words. Replaying one set into another counts shared words twice.
- A truncated file can load without an error. Loading alone therefore does not prove that a file is complete.
- FusionHost saves on an orderly stop. While it runs, the learned files can be up to one autosave period old.

## Design

**1. What the user sees.** Settings gets “备份与恢复” as its own entry in the left navigation, directly above 关于 (owner, 2026-12-27, after the trial of the first version on the 关于 page). It has two actions.
- **备份:** a “另存为” window opens with a name such as `Fusion备份-2026-12-27-0920.zip` filled in and ZIP as the file type. The user can change both name and place. That window is the confirmation.
- **恢复:** choose a file, see its date, its Fusion version and its contents, choose *设置*, *学过的词和短语* or both, confirm. The current state is saved first, automatically.

**2. Contents, by an explicit list.** A file that is not on the list is neither saved nor restored.

| Group | Contents |
|---|---|
| 设置 | Fcitx global options, input method list, pinyin, punctuation options, candidate window, state per application |
| 学过的词和短语 | the three learned files as one set, custom phrases, quick phrases with their on/off state, punctuation table |
| Dictionaries | name, on/off state, and the version where the file proves it. Nothing else. Settings lists the missing ones after a restore |

Logs, diagnostics, downloads, caches and the Settings backups are left out. So are dictionary files, including those the user imported from a file (owner). Their names are listed, so the user knows what to import again.

**3a. A backup does not stop the Host** (owner, 2026-12-27, because the first version took several seconds). Settings asks the Host to save now and to copy the three learned files, through one new settings request. It then reads the copies and the other listed files.
- The Host saves through Fcitx on the engine thread and answers when the files are written. Typing goes on, and unfinished input is not lost.
- The copies come from one moment, because the engine thread saves and copies in one step. They lie in a private folder below `%LOCALAPPDATA%\fusion-settings\backups\` and are deleted afterwards. Settings does not read the learned files themselves: on Windows an open file cannot be replaced, so a read could make the Host lose a save (measured on the 7700, 2026-12-27).
- `user.dict` and `user.history` are written again by each save. If one of them did not reach the disk, Settings reports it and gives no backup file.
- `mixed_english_user.tsv` is written by the engine at once after each learned English word, and not by the general save. The backup waits until such a pending write has run and takes the file as it is. If an earlier write of this file failed, the newest English words are missing in the backup, and nothing says so. The first version, which stopped the Host, has the same limit. An engine interface for this rare case would extend the fork and move the shared pin, which is out of proportion.
- Settings only reads. The Host stays the only writer of the personal files, as [D085](DECISIONS.md) and [D097](DECISIONS.md#d097) say.
- A Host that does not run or does not answer gives a clear message. There is no fallback to stopping it.

**3b. A restore stops the Host.** Settings uses the present orderly stop, restart marker and logon task ([D092](DECISIONS.md)). Chinese input is unavailable for a few seconds. The files are then complete, and nobody else writes them. The page shows each step while it waits. Swapping files under a running engine would need an engine change and is harder to undo. Unfinished input that is not committed yet is lost, as with the present restart from the tray, and the confirmation says so. If the orderly stop fails, nothing is touched. The Host is never force-stopped for a restore.

**4. The file.** A ZIP with one description file: format version, Fusion version, date, and for each entry its path from the list, size and SHA-256. No user name, computer name or absolute path. It has no password (owner), because it stays local and a forgotten password would make it useless. The page says that it contains personal words and the names of applications with their own setting, and stays on the PC unless the user moves it.

**5. Checks before anything changes.** Known format version, only listed entries, no path that leaves the data folder, limits on size and count, matching sizes and digests, and a file format version that this Fusion can read. Text files must be valid UTF-8. The contents are not parsed a second time in Settings: the digest shows that a file is what was backed up, and the engine stays the judge of what it means. A backup from a newer Fusion is refused with a clear message. A failure changes nothing.

**6. Restore replaces, it does not merge (owner).** The selected groups are replaced as a whole. Before that, the current state is written as a backup under `%LOCALAPPDATA%\fusion-settings\backups\`, and the last three are kept. This copy keeps damaged files as they are, so that damage never blocks a restore. The new files are prepared beside the old ones and swapped by renaming. If a step or the Host start afterwards fails, the old files return. This waits until the Host is known to be stopped. Until then the old files and the undo record are kept, and Settings says so. When only the answer of the new Host came too late, the user can also keep the restored data. An interrupted restore is detected when Settings opens, which offers to undo it.

**7. Other lines.** The format is not promised for Android. Whether learned words can move between Windows and Android is measured separately on real devices. The learned files keep their upstream format, so that remains possible.

## Storage rule

[D085](DECISIONS.md) keeps Fcitx's own formats and paths, and this design does not change them. [D097](DECISIONS.md#d097) adds one exception: Settings may write the listed files while the Host is stopped, for a restore only.

## Delivery

**Done 2026-12-27:** [fusion-windows PR #110](https://github.com/choicky/fusion-windows/pull/110), merge `13317d9`, without a Host, TIP or engine change. Status and evidence are in the [R82](windows-stage6-plan.md#r82) row. The own navigation entry, the “另存为” window and the backup without a stop (3a) followed the same day in [fusion-windows PR #116](https://github.com/choicky/fusion-windows/pull/116), merge `b2822b0`, with one new settings request.

## Acceptance

**Isolated,** with synthetic data in scratch folders: round trip of every listed file, each group alone, a damaged, truncated, oversized, newer or foreign file, a path outside the data folder, a failure at every step of the swap, a Host that does not stop or does not start, and an interrupted restore. The learned words are compared through the engine before and after. For 3a: a backup while a word is being typed, the newest learned word in the file without a restart, a write error, a word learned while Settings reads, leftover copies, and a Host that is missing, hung or too old. Times of backup and restore before and after the change.

**Owner's trial.** Back up on the 7700, restore on a second PC, and type some learned words and phrases there. Then undo the restore with the automatic backup.
