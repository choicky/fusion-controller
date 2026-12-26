<a id="r82-design"></a>
# R82 · Back up and restore personal data on Windows

**Proposed 2026-12-27, not accepted by the owner. No implementation has started.** The [R82](windows-stage6-plan.md#r82) row holds the scope and the status. Order: after [R8](windows-32bit-applications.md).

Evidence: static review of fusion-windows `6e7c52d`, and the agent's Linux measurements of 2026-12-27 ([fusion-controller #180](https://github.com/choicky/fusion-controller/issues/180#issuecomment-8099305029)). Nothing here has run on Windows.

## What is known

- The three learned files (`user.dict`, `user.history`, `mixed_english_user.tsv`) gave identical candidates after a move between two separately built Linux engines (12 of 12 comparisons).
- The engine has no public way to merge two sets of learned words. Replaying one set into another counts shared words twice.
- A truncated file can load without an error. Loading alone therefore does not prove that a file is complete.
- FusionHost saves on an orderly stop. While it runs, the learned files can be up to one autosave period old.

## Design

**1. What the user sees.** Settings gets “备份与恢复” on the 关于 page, with two actions.
- **备份:** choose a location, get one file such as `Fusion备份-2026-12-27.zip`.
- **恢复:** choose a file, see its date, its Fusion version and its contents with counts, choose *设置*, *学过的词和短语* or both, confirm. The current state is saved first, automatically.

**2. Contents, by an explicit list.** A file that is not on the list is neither saved nor restored.

| Group | Contents |
|---|---|
| 设置 | Fcitx global options, input method list, pinyin, punctuation options, candidate window, state per application |
| 学过的词和短语 | the three learned files as one set, custom phrases, quick phrases with their on/off state, punctuation table |
| Dictionaries | name, version and on/off state only. Settings lists the missing ones after a restore |

Logs, diagnostics, downloads, caches and the Settings backups are left out. So are dictionary files, including those the user imported from a file. Their names are listed, so the user knows what to import again.

**3. The Host is stopped for both actions.** Settings uses the present orderly stop, restart marker and logon task ([D092](DECISIONS.md)). Chinese input is unavailable for a few seconds. The files are then complete and consistent, and nobody else writes them. No new protocol message and no engine change is needed. The alternative, saving and swapping files under a running engine, needs both and is harder to undo. The action is refused while a word is being typed, with the existing busy message. If the orderly stop fails, nothing is touched. The Host is never force-stopped for a backup or a restore.

**4. The file.** A ZIP with one description file: format version, Fusion version, date, and for each entry its path from the list, size and SHA-256. No user name, computer name or absolute path. It is not encrypted. The page says that it contains personal words and the names of applications with their own setting, and stays on the PC unless the user moves it.

**5. Checks before anything changes.** Known format version, only listed entries, no path that leaves the data folder, limits on size and count, matching sizes and digests, and a file format version that this Fusion can read. A backup from a newer Fusion is refused with a clear message. A failure changes nothing.

**6. Restore replaces, it does not merge.** The selected groups are replaced as a whole. Before that, the current state is written as a normal backup under `%LOCALAPPDATA%\fusion-settings\backups\`, and the last three are kept. The new files are prepared beside the old ones and swapped by renaming. If a step or the Host start afterwards fails, the old files return. An interrupted restore is detected when Settings opens, which offers to undo it.

**7. Other lines.** The format is not promised for Android. Whether learned words can move between Windows and Android is measured separately on real devices. The learned files keep their upstream format, so that remains possible.

## Storage rule

[D085](DECISIONS.md) keeps Fcitx's own formats and paths, and this design does not change them. It adds one exception: Settings may write the listed files while the Host is stopped, for a restore only. The exception becomes a decision record when the owner accepts the design.

## Delivery

One fusion-windows PR: file format and checks, then stop, swap and rollback, then the page. No Host, TIP or engine change.

## Acceptance

**Isolated,** with synthetic data in scratch folders: round trip of every listed file, each group alone, a damaged, truncated, oversized, newer or foreign file, a path outside the data folder, a failure at every step of the swap, a Host that does not stop or does not start, and an interrupted restore. The learned words are compared through the engine before and after.

**Owner's trial.** Back up on the 7700, restore on a second PC, and type some learned words and phrases there. Then undo the restore with the automatic backup.

## For the owner

1. **Replace, not merge.** Restoring puts the learned words of the backup in place of the present ones. Recommended: yes, with the automatic copy as the way back.
2. **No password on the file.** Recommended: none for now, because the file stays local. A forgotten password would make the backup useless.
3. **Imported dictionaries are listed, not copied.** Recommended: yes. The backup stays small and never passes on third-party dictionaries.
