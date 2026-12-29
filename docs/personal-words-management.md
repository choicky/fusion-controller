<a id="r87-design"></a>
# R87 · Look up, add, change, remove and export personal words

**Accepted by the owner on 2026-12-27, the Android page on 2026-12-29.** Affects Windows and Android. The [R87](windows-stage6-plan.md#r87) row holds the scope and the status. Order: after [R82](windows-personal-data-backup.md).

Evidence: the agent's Linux measurements and source review of 2026-12-27 with the pinned revisions ([fusion-controller #180](https://github.com/choicky/fusion-controller/issues/180#issuecomment-8102638373), 30 of 30 probes). The Windows part passed its isolated tests on the 7700. The Android part is based on a source review of `c75ddd8d` (2026-12-29). The owner accepted it on his phone. Its device tests and the times with a large list were not run, because minis has no device. The interface of step 1 passed on Linux: CTest 32 of 32 with GCC and Clang, new tests also with ASan and UBSan, and six injected failure checks.

## What is known

- The engine can list, add and remove words. Listing 100,000 words takes about 10 ms on Linux. No interface offers this to the outside: upstream can only clear all words, and forget a word that is on screen as a candidate.
- An added word can be typed at once in full pinyin and in Shuangpin, usually as the first candidate. One stored reading serves both.
- Removing a word leaves its use history. The word does not come back by itself, but it counts as already used when the user types it again. The engine's own *forget* removes both. History records hold several words, so removing one also drops its neighbours in the same record. The present forget ignores the reading, and so clears the history of other readings of the same characters too.
- A word can be removed while it is still shown as a candidate. It can then still be chosen.
- The lookup function for a single word returns a wrong cost. The list gives the right one.

## Design

**1. The smallest addition is in the shared engine.** `fcitx5-chinese-addons` gets a small public interface of the pinyin engine, in the way its other modules already have one: list words with reading and cost, add, remove, change the reading. It returns copies. LibIME stays unmodified and there is no second store. Editing the file from outside would need a stopped engine for each change, and is not used.

**2. Rules of the interface.**
- A word is identified by its reading and its characters together.
- All calls run on the engine thread. A change is refused while a word is being typed anywhere, with the existing busy message. A list that only shows predictions does not count as typing. Otherwise a prediction left in another window would block every change (measured on the 7700, 2026-12-27).
- Removing a word also removes its history for that reading only.
- Changing a reading checks the new one first, refuses if that word exists already, then adds and removes in one step and keeps the cost. The history of the old reading is removed, not moved.
- Adding checks that the reading consists of valid pinyin syllables, and that the word is valid text within a length limit. The number of syllables may differ from the number of characters.
- A change is saved at once. If saving fails, the change is undone and reported.

**3. Windows.** The Settings protocol gets one request to search, by characters or by pinyin, with a page of results and the total, and one to change. One step of `settings_api_version`. The Host passes them to the engine interface.

**4. What the user sees.** A second-level page “学过的词” under 词库:
- a search box, the number of words, and a list with word and pinyin,
- add a word with its pinyin, change the pinyin, remove one or several with a confirmation,
- 导出 to a text file at a place the user chooses.
- Changes apply at once, like the dictionary switches, not with 保存.
- One sentence says what is not here: 自定义短语 have a fixed code and position, and English words learned in mixed input are kept separately.

**5. Privacy.** The page shows words only on request, and the file stays local. No word or reading is written to a log or a diagnostic.

<a id="r87-android"></a>
**6. Android.** The page offers what the Windows page offers, with the same rules and texts, in the form of the existing Android list pages. The engine stays unchanged: the interface is in the app since v0.1.3-fusion.22.
- *Entry (owner, 2026-12-29):* one page “词库与短语” holds four entries, each with one line that says what it is for. 我的词: 学过的词. 词库: 管理词库. 短语: 自定义短语 and 快捷短语. It replaces the entry “拼音词库” on the start page of the settings. In the settings of 拼音 and 双拼 one entry to the same page takes the place of the separate entries for dictionaries, custom phrases and quick phrases. The other settings there keep their order. The reason: these entries stood far down in one long list, and only the dictionaries were on the start page.
- *Names:* 自定义短语 and 快捷短语 as on Windows, on this page and as the titles of the two pages behind it. The option names that come from the engine and the messages of upstream still say 快速输入. Changing them would widen the fork for a name only.
- *List:* a search field by characters or pinyin, the number of words, and a scrolling list with word and pinyin. Tap a word to change its pinyin. Long press selects several words for removal, with a confirmation. A button adds a word. The menu exports all words to a text file that the user places with the system file dialog, one `word<TAB>reading` per line as on Windows.
- *Typing in the page uses Fusion itself.* A pinyin composition that is not finished makes the engine refuse a change. The page then asks the user to finish typing and try again, and keeps the entered text. The pinyin field takes letters without candidates.
- *A word can be in the list before it is added,* because typing it into the page may have taught it to the engine. The page says that the word is already there.
- Removing several words goes one by one, as on Windows. It stops at the first failure and reports how many were removed.
- The list is read again after each change and when the user returns to the page. No word is cached beyond the page.
- The rules for words, readings, history and saving stay in the engine. The app passes requests and shows results.

## Not in scope

Importing words from a file (a text dictionary can already be imported as a dictionary, and [R82](windows-personal-data-backup.md) restores learned words), editing costs, a list of the learned English words, and showing how often a word was used.

## Delivery

| Step | Machine | Content |
|---|---|---|
| 1 | minis | **Done 2026-12-27.** addons PR: the interface, with tests. [fcitx5-chinese-addons PR #25](https://github.com/choicky/fcitx5-chinese-addons/pull/25), merge `dbf80c7`. Predictions do not count as typing: [PR #26](https://github.com/choicky/fcitx5-chinese-addons/pull/26), merge `215f470` |
| 2 | — | Move the addons pin in [Shared engine pin set](ROADMAP.md#shared-engine-pin-set). **Done 2026-12-27** |
| 3 | 7700 | **Done 2026-12-27.** fusion-windows PR: pin, protocol, Host and Settings page. [PR #117](https://github.com/choicky/fusion-windows/pull/117), merge `81f71d0` |
| 4 | minis | **Done 2026-12-29.** The [Android page](#r87-android) with the entry page: [fcitx5-android PR #41](https://github.com/choicky/fcitx5-android/pull/41), merge `ed64b7dd`. Unit tests 438 passed, 0 failed, 12 skipped for voice and downloads. The owner accepted the functions (`bf4f6a65`), the entry page (`f44a6325`) and the signed APK. Released in [v0.1.3-fusion.24](https://github.com/choicky/fcitx5-android/releases/tag/v0.1.3-fusion.24) |

## Acceptance

**Shared engine, on Linux.** List, add, remove and change with synthetic words, for full pinyin and Shuangpin. Several readings of one character. A word that the system dictionary also has: after removal the system word stays. History of other readings is kept. Refusal while typing. Restart after each change. A failed save. Address checks, and 100,000 words.

**Windows.** Two clients at once, paging while words change, a Host that stops during a change, and the page with no words.

**Android.** Every result of the engine reaches the page as its own message, and a change in the numbering on one side fails a test. Refusal while typing, with the entered text kept. Search with characters, pinyin and `ü`. Rotation and leaving the page during a change. The page with no words and with 20,000 synthetic words, with measured times for list, search and one change on a device or emulator. A build with R8, because native code creates objects of the app.

**Owner's trial,** on Windows and on his phone. Add the name of a friend and type it. Correct a wrong reading. Remove a word learned by mistake, restart, and see that it stays away.

## Owner decisions, 2026-12-27

1. Removing a word also removes its use history. Otherwise the word returns with its old weight as soon as it is typed once more.
2. The page is “学过的词” under 词库, and changes apply at once.
3. Windows first, then Android as its own item. The owner accepted the Android page on 2026-12-29.
