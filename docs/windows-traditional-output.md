<a id="r84-design"></a>
# R84 · Traditional Chinese output on Windows

**Accepted by the owner on 2026-12-27.** The [R84](windows-stage6-plan.md#r84) row holds the scope and the status.

Evidence: the agent's Linux measurements of 2026-12-27 with the pinned revisions ([fusion-controller #180](https://github.com/choicky/fusion-controller/issues/180#issuecomment-8099434804)), and a static review of `modules/chttrans` at addons `06d2b11` and of fusion-windows `13317d9`. Nothing here has run on Windows.

## What is known

- The upstream module changes the text on its way out. The user types as before, and the candidates and the committed text are Traditional. In 18 of 18 cases the shown candidate was the committed text.
- Learning is unchanged. The learned words, the history and the custom phrases were identical with conversion on and off (8 of 8). Learned words stay in Simplified.
- English and symbols stay as they are. Chinese text in custom phrases is converted too.
- The conversion needs OpenCC (Apache 2.0) and Marisa (BSD or LGPL), together about 0.4 MB on Linux, and about 1.1 MB of data.
- The module has its own simpler table as an alternative. It converts single characters, and its origin is not documented.
- The upstream default is the Taiwan standard for characters (`s2tw`), without changing words.
- On Windows the module passes the data path in the system code page, while OpenCC expects UTF-8. All four standards failed from a folder with Chinese characters on the 7700 ([probe](https://github.com/choicky/fusion-controller/issues/179#issuecomment-8107598497)).
- When the data cannot be loaded, the text silently stays Simplified, and the module still reports success.
- Upstream switches with Ctrl+Shift+F. Ctrl combinations do not reach the engine on Windows, so this key cannot work.

## Design

**1. Reuse the upstream module,** with OpenCC as its engine and its own configuration `conf/chttrans.conf`. No conversion code of our own, and no second setting for the same thing. The simpler table is not offered, because its origin is not documented.

Two compatibility changes go into the existing `cmake/patches/chinese-addons-msvc.patch` of fusion-windows: the path conversions, and four preprocessor lines inside a macro argument in `chttrans.h`, which MSVC rejects. **Why there:** it is the registered place for MSVC-only differences of this module, Android does not need them, and the shared engine and its pin stay as they are. **Alternatives:** the shared fork would carry the lines for both lines without need, and a UTF-8 process manifest would change every narrow conversion of the Host. **Cost:** a few lines to check at each addons pin move. The build fails when the patch does not apply.

**2. Package.** OpenCC, Marisa and the header-only `nlohmann_json` (MIT, needed to compile the module) are built from pinned versions in the existing dependency build. The complete matching data set, the licences and the notices go into the package. The package check converts a known sentence, so missing data cannot stay unnoticed.

**3. What the user sees.** In Settings under 输入:

| Name | Values | Default |
|---|---|---|
| 输出繁体中文 | 开 / 关 | 关 |
| 繁体标准 | 台湾 / 香港 / 通用 / 台湾并换用当地词语（“软件”变成“軟體”） | 台湾，与上游和安卓相同 |

- One switch covers Pinyin and Shuangpin together. Upstream stores it for each method.
- The tray menu gets the same switch, because no key can do it. It applies at once, and unfinished input is not changed.
- The key is not shown in Settings, as it cannot work.
- The Host checks that the chosen profile and its data are present. If they are not, Settings says so instead of showing an active switch.

**4. Other features.** The state per application, punctuation, the taskbar indicator and the 32-bit part are not affected, because the conversion runs in the Host. The backup of [R82](windows-personal-data-backup.md) gets one more file in the group 设置.

**5. Android** already packages the module. No change.

## Not in scope

Typing with a Traditional input method, converting Traditional to Simplified, converting selected text, and a separate choice per application.

## Delivery

One fusion-windows PR on the 7700. It starts with a check that OpenCC builds and finds its data from the package folder, also under a path with Chinese characters. If that fails, the agent stops and asks.

## Acceptance

**Isolated.** The 18 and 8 cases of the Linux run repeated on Windows for each standard. Candidate and committed text agree over the real pipe, also with a changed text length and a selection in two steps. Switching while a word is being typed. Missing and damaged data. Backup and restore of the setting. Package check, licences and size.

**Owner's trial.** Switch on in the tray, type a sentence in Word and in WeCom, compare 台湾 with and without local words, switch off, and see that the learned words are as before.

## Owner decisions, 2026-12-27

1. The four standards, with 台湾 as the default, as upstream and Android do.
2. A switch in the tray menu, because there is no key for it on Windows.
3. Two more components, OpenCC and Marisa, and about 1.5 MB.
