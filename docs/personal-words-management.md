<a id="r87-design"></a>
# R87 · Look up, add, change, remove and export personal words

**Accepted by the owner on 2026-12-27.** The [R87](windows-stage6-plan.md#r87) row holds the scope and the status. Order: after [R82](windows-personal-data-backup.md).

Evidence: the agent's Linux measurements and source review of 2026-12-27 with the pinned revisions ([fusion-controller #180](https://github.com/choicky/fusion-controller/issues/180#issuecomment-8102638373), 30 of 30 probes). The Windows part passed its isolated tests on the 7700. Nothing here has run on Android. The interface of step 1 passed on Linux: CTest 32 of 32 with GCC and Clang, new tests also with ASan and UBSan, and six injected failure checks.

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

**6. Android.** The interface is shared, so an Android page can use it later. This design adds none.

## Not in scope

Importing words from a file (a text dictionary can already be imported as a dictionary, and [R82](windows-personal-data-backup.md) restores learned words), editing costs, a list of the learned English words, and showing how often a word was used.

## Delivery

| Step | Machine | Content |
|---|---|---|
| 1 | minis | **Done 2026-12-27.** addons PR: the interface, with tests. [fcitx5-chinese-addons PR #25](https://github.com/choicky/fcitx5-chinese-addons/pull/25), merge `dbf80c7`. Predictions do not count as typing: [PR #26](https://github.com/choicky/fcitx5-chinese-addons/pull/26), merge `215f470` |
| 2 | — | Move the addons pin in [Shared engine pin set](ROADMAP.md#shared-engine-pin-set). **Done 2026-12-27** |
| 3 | 7700 | **Done 2026-12-27.** fusion-windows PR: pin, protocol, Host and Settings page. [PR #117](https://github.com/choicky/fusion-windows/pull/117), merge `81f71d0` |

Android adopts the pin with its next release and changes nothing for the user.

## Acceptance

**Shared engine, on Linux.** List, add, remove and change with synthetic words, for full pinyin and Shuangpin. Several readings of one character. A word that the system dictionary also has: after removal the system word stays. History of other readings is kept. Refusal while typing. Restart after each change. A failed save. Address checks, and 100,000 words.

**Windows.** Two clients at once, paging while words change, a Host that stops during a change, and the page with no words.

**Owner's trial.** Add the name of a friend and type it. Correct a wrong reading. Remove a word learned by mistake, restart, and see that it stays away.

## Owner decisions, 2026-12-27

1. Removing a word also removes its use history. Otherwise the word returns with its old weight as soon as it is typed once more.
2. The page is “学过的词” under 词库, and changes apply at once.
3. Windows first. An Android page would be its own item.
