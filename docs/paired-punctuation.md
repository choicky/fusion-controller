<a id="r86-design"></a>
# R86 · Paired marks with the caret between them

**Accepted by the owner on 2026-12-27** ([D098](DECISIONS.md#d098)). Affects Android and Windows. This document is the design authority. Status is in the [R86](windows-stage6-plan.md#r86) row, which covers both lines.

Evidence: source review of 2026-12-27 at addons `215f470`, fcitx5 `a7f2528`, `fcitx5-android` `83479d9` and `fusion-windows` `5dbe4d6`. The engine and the Android part have passed their tests and the owner's trial on his phone (2026-12-28). On Windows the owner tried the caret in nine applications on 2026-12-28 (`owner-test-r86a`, `0.6.0+f289f4e`) and the caret rule in all listed applications except VS Code (`owner-test-r86b`, `0.6.0+8f16dfd`). Pass over and Backspace passed on 2026-12-29 (`owner-test-r86e`, `0.6.1+eb1a795`), again without VS Code. See [Windows](#windows).

## What the user gets

`｜` is the caret. On Windows this holds in the [listed applications](#windows).

| Action in Chinese input | Result |
|---|---|
| Type an opening mark, or choose one from the candidates or the Android symbol panel | `（｜）` |
| Type the closing mark while the same closing mark is next | The caret moves behind it. No second mark |
| Type the closing mark elsewhere | The mark is typed as before |
| Press `"` while `”` is next | The caret moves behind it. Elsewhere it opens a new pair. The same for `'` |
| Backspace directly after a pair was typed | Both marks are deleted. On Windows only in Notepad and Word |
| Backspace after anything else | As before |

**The 14 pairs:** `“”` `‘’` `（）` `《》` `〈〉` `【】` `「」` `『』` `〔〕` `〖〗` `｛｝` `［］` `«»` `‹›`. Half-width `()` `[]` `{}` `<>` `""` are not paired, because code editors often do that themselves. Nothing changes in the English state.

**The switch** is the upstream option `TypePairedPunctuationsTogether` (同时输入成对标点). It is **on by default** in Fusion (owner, 2026-12-27). A choice that differs from the default is stored and kept. Fcitx writes a value that equals the default as a comment and does not read it back. So a profile that was saved while the default was off has no stored choice, and pairing is on after the update. With the switch off, everything is as it was, except that the two keys named under [Removed](#removed) have no mapping any more.

## Why the earlier attempts failed

Upstream pairs by key: only a key with one mapping and a second column can pair. `（` and `）` are on two keys, `[` offers several marks, and the Android symbol panel does not pass through the engine. Adding columns to the table made `()()` give `（）））`. That was removed, and two lines for `«` and `‹` stayed.

**So the rule follows the mark, not the key.** What counts is the mark that is about to be typed, wherever it came from.

## Design

**1. One table, in the shared punctuation module.** Opening and closing mark for each pair, defined once. The module offers two queries through its public interface:
- *closing mark for this opening mark*, empty when the switch is off, punctuation is off, or there is no pair
- *mark that may be passed over for this text*: the closing mark itself, or the closing mark of a pair whose two marks come from the same key (`“”`, `‘’`). Otherwise empty

No other place holds a list of pairs. The user's own punctuation map keeps deciding which mark a key gives.

**2. Engine.** `pushPunctuationV2` also fills its second value from the table, so the present code of the engine types both marks with the caret between them. Choosing a mark from the punctuation candidates does the same. A Space that chooses such a mark is used up, so that no space lands between the marks. No new state, and no change to LibIME or Fcitx.

**3. Each platform settles what depends on the document.** It gets the text, the caret position and the mark that may be passed over.
- *Pass over:* when nothing is selected and the text after the caret starts with that mark, only move the caret.
- *Otherwise:* insert the text and set the caret, as one step.
- *Backspace:* only directly after a pair was inserted, with no other key, selection change or focus change since, and only when both marks still stand around the caret. In every other case Backspace is what it was.
- When the document cannot be read, insert as usual. A key is never lost.

**4. Android.** The caret position is already supported from the engine to the text field. New: pass over, Backspace, and the symbol panel and its popups ask the same table before they commit a mark. The panel's text still does not pass through the engine's other filters.

<a id="windows"></a>
**5. Windows.** New: commit with a caret position as one edit, pass over, and Backspace. This changes the protocol, so users sign out after the upgrade.

*What the trial showed.* The pair was written in all nine applications. The caret stayed between the marks in Notepad and Word. In WPS, WeCom, Firefox, Edge, VS Code, Excel and Foxit it stood behind the closing mark. Chromium does this on purpose: `TSFTextStore` does not apply a selection that an input method sets after a commit. The reason in the others is not known.

*Rule.* One list in the Windows repository says how an application is served:

| Application | Result |
|---|---|
| Notepad, Word | Pair. The caret is set in the same edit |
| VS Code, WeCom, Foxit, WPS Writer | Pair. Then the TIP presses Left once. It passes over a closing mark by pressing Right once |
| Excel, WPS Spreadsheets, browsers and every application that is not listed | Only the opening mark, and alternating quotation marks, as with the switch off |

In a spreadsheet cell Left ends the entry and moves to the next cell, and later text could replace its content. A browser does not tell whether a page is a spreadsheet. So an unknown application is never sent a key.

*Left is sent* only when the pair was written, nothing else is waiting to be written, no Shift, Ctrl, Alt or Windows key is held, the same input still has the focus, and no other key came in between. With a modifier held it waits a short bounded time for the release. Otherwise it is not sent, the caret stays behind the pair and the text is unchanged. It is sent at most once for a pair and never repeated.

<a id="windows-pass-over"></a>
*Pass over (owner, 2026-12-28).* One closing key has exactly one result: the caret moves behind the mark, or the mark is typed. When anything is in doubt, the mark is typed. This holds while the document accepts text. When an application refuses to be written to, a closing mark is treated like any other text ([D072 §7.3](windows-architecture.md)).

- *Notepad and Word:* in the same edit that would write the mark, check that nothing is selected and that the text after the caret starts with it. Then only set the caret.
- *The four applications that need Left:* press Right once, under the conditions for Left. This needs a pair of our own that is still open: it was written here, Left was sent, and since then only characters were typed or deleted between its marks. A caret or editing key, Enter or Tab that goes to the application, a shortcut, a focus or window change, or a deletion that reaches the opening mark ends it. The same keys do not end it while the engine uses them, for example to choose a candidate. Shift alone, which switches between Chinese and English, does not end it either. Characters that an application may not delete one by one, such as emoji, end it. Pairs can be nested. When the application shows a selection or another character after the caret, the mark is typed. A report that the text ends at the caret does not count: in Foxit PDF Reader the closing mark was typed although it was next, and such a report is the probable reason (owner's trial, 2026-12-29).
- WPS Writer and WeCom drop the marker with which the TIP tags its own arrow. There the TIP recognizes the arrow because it expects exactly that key next. Otherwise it would take its own Left for a caret key of the user and end the pair.
- If Right cannot be sent in time, for example because the next key comes first, the mark is typed before that key takes effect. When Windows accepts only the press of Right and not its release, the release is sent once more, and the mark is not typed as well.
- For `“”` and `‘’`, where one key gives both marks, the key counts as closing once Right is waiting. If Right is then not sent, only the closing mark is typed, never a new pair.
- A closing mark chosen from the candidates: first remove the text that is being composed, then decide at that place. If it cannot be removed, the mark is typed as before.
- A mouse click may go unnoticed in these four applications. Then Right moves the caret one character, or not at all at the end of the text, and the mark is missing. No text is lost. This is accepted.

*Backspace (owner, 2026-12-28).* Only in Notepad and Word, by the rule in part 3. The key is claimed only when the document can be written at that moment. If the application still refuses the edit when the key itself comes, that one Backspace has no effect. Nothing is deleted later. The four other applications would need a synthesized Delete. After an unnoticed mouse click it would remove a character of the user, so it is not sent, and Backspace stays an ordinary Backspace.

**Rejected.** *Only the upstream option:* in practice only quotation marks pair. *A rule in each product:* two lists that can drift apart. *Changing the commit event in one place:* when one key commits a word and a mark, the pair would arrive before the word. *Counting open pairs*, as WindInput does: the count is wrong after a mouse click or a deletion, so it needs a time limit. *Pressing Left in every Windows application*, as WindInput does: it can move to another cell. *Reading the caret back and deciding at run time:* an application can report the requested position before it moves the caret.

## Removed

The lines `« « »` and `‹ ‹ ›` in `punc.mb.zh_CN` and their tests. The table is then byte-identical with upstream again. A user's own table is not touched. This is a separate commit before the new rule.

## Steps

1. Addons: remove the two lines, then the table, the two queries and the engine part.
2. Move the pin in the [shared pin set](ROADMAP.md#shared-engine-pin-set), then each line follows.
3. Android: adoption with pass over, Backspace and symbol panel. Test build for the owner's phone.
4. Windows: after [R92](windows-stage6-plan.md#r92) and [R85](windows-stage6-plan.md#r85). First the caret in the listed applications with the owner's trial, then [pass over and Backspace](#windows-pass-over), in the same pull request. Nothing is released before both are done.

## Tests

- **Engine:** every pair from a key where one exists and from candidates, `()()`, `<><>`, nested marks, marks after a letter or digit, a word and a mark committed by one key in the right order, a changed punctuation map, the switch off with results equal to today's, Traditional output.
- **Platform:** pass over, closing mark elsewhere, selected text, end of the document, unreadable document, Backspace at once and later, held Backspace, a focus change in between.
- **Windows:** pass over and Backspace as [described](#windows-pass-over), with every way an open pair ends. Each condition for Left and Right, with and without a modifier held, a refused write, and in applications that are not listed the same output as with the switch off, including alternating quotation marks.
- **Owner:** Android on his phone. Windows in Notepad, Word, WPS, WeCom, Firefox, Edge, VS Code, Excel and Foxit.

**Stop and ask** when the engine part needs more than step 2 describes, when WPS Writer and WPS Spreadsheets cannot be told apart, or when a key could be lost or reach another window.
