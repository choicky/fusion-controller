# Whole-Sentence Pinyin Conversion Measurement (2026-12-06)

This measurement established how often the shared LibIME decoder's top full
sentence matched the Wanxiang benchmark and how that changed when one optional
dictionary was enabled. On 2026-12-06 the owner chose **option A**, to record
the result and defer language-model changes. Revisit after [R66](windows-stage6-plan.md#r66)
ships and Windows 0.3.0 is released.

## Setup and provenance

The [measurement harness](https://github.com/choicky/fusion-dictionaries/tree/c2be47e0df42ec2062e645e87074233b305fee78/measurements/2026-12-06-sentence)
is on fusion-dictionaries `main` at merge commit
`c2be47e0df42ec2062e645e87074233b305fee78`. The recorded output for this run is
in [fusion-dictionaries PR #3](https://github.com/choicky/fusion-dictionaries/pull/3).
The run used LibIME `171edcf137001e8eb8274f53ec010058cda70b09` from the
[shared engine pin set](ROADMAP.md#shared-engine-pin-set), built with the existing
`tools/dict-builder/build-libime.sh`.

The two system assets extracted from the Android `v0.1.3-fusion.17` APK
under `assets/usr/share/libime/` were byte-identical to the assets rebuilt
from the verified `dict-20260907.tar.zst` and `lm_sc.arpa-20260629.tar.zst`
archives with the pinned tools. The Windows 0.2.0 recipe uses the same archive
hashes and build commands and stages both outputs. Windows provenance was
verified from its recipe. The additional dictionary was verified against the
v2.0.0 release digest, index, and `SHA256SUMS`.
[Android release](https://github.com/choicky/fcitx5-android/releases/tag/v0.1.3-fusion.17) ·
[Windows build recipe](https://github.com/choicky/fusion-windows/blob/446c62d386e72c968f8ff565f49d8d59665508c5/tools/fcitx/build-native.ps1#L200-L213) ·
[Windows packaging](https://github.com/choicky/fusion-windows/blob/446c62d386e72c968f8ff565f49d8d59665508c5/tools/package/build-package.ps1#L124-L127) ·
[Dictionary release](https://github.com/choicky/fusion-dictionaries/releases/tag/dictionary-v2.0.0)

| Measured asset | SHA-256 |
| --- | --- |
| `sc.dict` | `38b9ca9a350b68fb3c4dd1028ccb9a4f4fb9a14d01a6a71839aa074bdd34ef10` |
| `zh_CN.lm` | `3588b3942c8fd62e1a6bd3bae8c7cadc0faf928c175b245224ed475862218387` |
| `dictionary-v2.0.0/rime-wanxiang.dict` | `492a452604f1d63ec1edf5682846291db72f3caadc3b6cc8e51af52fab3772da` |

The benchmark came from `amzxyz/rime-wanxiang-data` at
`a97dfc3efb34466db92fc86f02d6498a6bfc241c`. The tool is
`tools/benchmark/rime-schema-compare/scripts/benchmark_sentences.py`
(SHA-256 `76c55f5d1a62bee7fb35f8b91fe24a30d345f6e1d14a287efe8961ad5a914c98`).
The harness used the benchmark's splitting and filtering and generated lowercase
continuous full pinyin with `lazy_pinyin(..., Style.NORMAL, errors="ignore")`.
It imported vendored `pypinyin` 0.53.0 in place from the pinned checkout's root
`pypinyin/` directory without installing it. The sorted 78-file SHA-256 manifest
hashes to `148dba76ac4c40721a8a279a04f93b63ffb332edd1674ab60f61f7e420408d1f`.
[Benchmark tool](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/tools/benchmark/rime-schema-compare/scripts/benchmark_sentences.py) ·
[Input builder](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/tools/benchmark/rime-schema-compare/src/rime_schema_compare/text_pipeline.py#L156-L170) ·
[Per-file pypinyin hashes](https://github.com/choicky/fusion-dictionaries/blob/c2be47e0df42ec2062e645e87074233b305fee78/measurements/2026-12-06-sentence/README.md#L113-L199)

All nine test files came from the pinned
[benchmark corpus directory](https://github.com/amzxyz/rime-wanxiang-data/tree/a97dfc3efb34466db92fc86f02d6498a6bfc241c/tools/benchmark/rime-schema-compare/data/corpus).

| Corpus file | Scored sentences | SHA-256 |
| --- | ---: | --- |
| `baidu_questions_answers_10M.txt` | 151,241 | `a23f808fb790b183aec45c95a6a74c3d5f767ae45a626dcf4792c6b7ebe9dbad` |
| `base.txt` | 113 | `7d4789d40ee275cde0a31369290d23862252644901e3c6e9f5f82771150c441c` |
| `model_evolution_data.txt` | 0 | `04c3b793898257ef6fa6f5bfb989a3abc32b3f32e9400c1e26946d1501356a01` |
| `news.txt` | 36 | `b6661bcd8e875b1b38c3b2aaaa8b8f1f8ed915d013e7c273217942640a4474d1` |
| `novel.txt` | 136 | `689e9149da6dfde4f5f59459d1f5f4d7652303e279ff6edd89f0c034dba66633` |
| `output_5M.txt` | 71,935 | `9f53e5fd25e94b7a17513b4b4516dda20557e5ef2b7002010138d1f2d56ef412` |
| `prose.txt` | 38 | `c934b147098645a359f6a5942812c348979f57e77230f0d07e1d087ae8847909` |
| `tech.txt` | 31 | `063d68acef802eab8981871ab2ce59535d5c0704e9d490fb77fccf80f4fc13dd` |
| `test.txt` | 5 | `82fe472a6c1ed35428d3c50b90450e7e9a616bac9a53be8000efb51aa3a9925f` |
| **Total** | **223,535** | |

The decoder took the highest-ranked candidate covering the full input using
LibIME's default options and an empty user history. The benchmark applies
`pred.strip() == gold.strip()` after normalizing synonyms in both strings
(其它→其他, 他/她/它→他, 的/地/得→的). Sentence accuracy is exact matches
divided by evaluated sentences. Weighted character accuracy is one minus total
Levenshtein edits divided by total normalized gold characters, clamped to
0–100%. The sentence mean averages each sentence's separately clamped
character accuracy. A missing prediction incurs the normalized gold length
in edits. [Exact-match definition](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/tools/benchmark/rime-schema-compare/src/rime_schema_compare/metrics.py#L24-L25) ·
[Aggregation](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/tools/benchmark/rime-schema-compare/scripts/benchmark_sentences.py#L148-L215)

## Results

| Configuration | Sentences | Exact matches | Sentence accuracy | Character accuracy, weighted | Character accuracy, sentence mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · system dictionary and language model | 223,535 | 162,140 | 72.53% | 95.48% | 94.79% |
| B · A plus enabled Wanxiang dictionary | 223,535 | 164,222 | 73.47% | 95.70% | 95.06% |

B corrected 2,728 of A's misses and newly missed 646 of A's matches, for a net
gain of 2,082 sentences (0.93 percentage points before rounding). Both runs
returned a full-sentence candidate for every input. New catalog dictionaries
start disabled, which is the default represented by configuration A.
[Catalog install policy](dictionary-manager-plan.md#catalog-install-policy)

### Short examples

| Input | Expected | Top candidate in A and B |
| --- | --- | --- |
| `cangmangdetianyashiwodeai` | 苍茫的天涯是我的爱 | **苍茫的填鸭式我的爱** |
| `woxiangjintianqubeijing` | 我想今天去北京 | 我想今天去北京 |
| `mingtianxiawusandiankaishi` | 明天下午三点开始 | 明天下午三点开始 |
| `changjiangdaqiaolianjieliangan` | 长江大桥连接两岸 | 长江大桥连接两岸 |
| `chongqingshiqujintianxiayu` | 重庆市区今天下雨 | 重庆市区今天下雨 |
| `qingbangwodingyizhanghuochepiao` | 请帮我订一张火车票 | 请帮我订一张火车票 |

### Corpus failure examples

The following four excerpts are attributed to the Wanxiang Data maintainers
and upstream sources under CC BY 4.0 within the project's stated licence scope.
IDs use the benchmark's zero-based segment index. [Licence scope](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/LICENSE-SCOPE.md) ·
[CC BY 4.0 licence](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/LICENSE) ·
[Project notice](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/NOTICE.md) ·
[Benchmark notice](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/tools/benchmark/rime-schema-compare/NOTICE)

| Corpus and segment | Input | Expected | A | B |
| --- | --- | --- | --- | --- |
| `output_5M` 31948 | `yitongchenlunxiangzhepianheiye` | 一同沉沦向这片黑夜 | 一同沉沦向着篇黑夜 | 一同沉沦向着篇黑夜 |
| `output_5M` 67712 | `jiangleyibiangenbenjiangbuxialai` | 降了一遍根本降不下来 | 讲了一遍根本讲不下来 | 讲了一遍根本降不下来 |
| `baidu_questions_answers_10M` 178381 | `moyingrenfeichangqiangda` | 末影人非常强大 | 魔影人非常强大 | 末影人非常强大 |
| `output_5M` 106559 | `zainanengkana` | 在哪能看啊 | 在哪能看啊 | 在那能看啊 |

### Run time and peak memory

Linux x86-64, AMD Ryzen 7 7840H, GCC 15.2.0 and Python 3.14.4. Pinyin was
converted once from streamed corpus lines and cached to disk. A and B read the
same cache in consecutive single-process runs. Decoder wall times include
asset loading and the six examples, which are outside the corpus scores.

| Stage | Wall time | Peak RSS |
| --- | ---: | ---: |
| Pinyin conversion | 12.42 s | 89,720 KiB |
| Decode A | 367.96 s | 50,244 KiB |
| Decode B | 425.02 s | 98,056 KiB |

The measurement command took 13 min 37.30 s end to end, including the harness
build and scoring. The pinned toolchain build took about 40 s separately.

## Limits and future options

Results describe LibIME's top full sentence. The products apply additional
candidate ordering, including mixed-input placement. User learning was outside
the measurement. Pypinyin reading errors on polyphonic characters affect the
inputs in the same way they affect Wanxiang's benchmark. Wanxiang reports
**62.34%** exact match without and **76.86%** with octagram in its Rime
environment. These are published reference figures and were not reproduced in
this run. [Wanxiang results](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/README.md#L88-L96)

The Rime octagram model uses Rime's grammar interface and cannot be loaded
directly by LibIME. LibIME builds `zh_CN.lm` as a KenLM quantized trie from
`lm_sc.arpa-20260629`, the latest upstream ARPA snapshot at this checkpoint.
A future improvement would involve training a LibIME-compatible model on a
larger licensed corpus and evaluating it against this baseline. Adopting that
model would change the shared engine layer and require a pin-set change and
separate verification on Android and Windows.
[Rime grammar setup](https://github.com/amzxyz/rime-wanxiang-data/blob/a97dfc3efb34466db92fc86f02d6498a6bfc241c/README.md#L111-L143) ·
[LibIME build recipe](https://github.com/fcitx/libime/blob/171edcf137001e8eb8274f53ec010058cda70b09/data/CMakeLists.txt#L1-L26)
