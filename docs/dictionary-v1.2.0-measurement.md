# Dictionary Measurement and `dictionary-v1.2.0` Evidence

This report records the M1 multi-dictionary measurement and M2 Rime-Ice
reproduction performed on 2026-12-05 against the shared engine pin set:

- `fcitx/fcitx5`: `a7f2528773ebfec98a20c49b6eea2333110b1c88`
- `fcitx/libime`: `171edcf137001e8eb8274f53ec010058cda70b09` (KenLM `4cb443e60b7bf2c0ddf3c745378f76cb59e254e5`)
- `choicky/fcitx5-chinese-addons`: `051c59475a6d74837ac454b5d6be8410da822146`
- Official base data: `dict-20260907.tar.zst` (`dict_sc.txt` SHA-256 `0127667cd084ca5932a8e6c023bcde09b8220ce826fa3b1e6214f768c14cc922`, 300,471 rows) and `lm_sc.arpa-20260629.tar.zst` (SHA-256 `06808333b9173e5374cf2cb5afc12d08f5625bf9abb536489cac376fc05f2e7f`).

## Format compatibility (`ecd2379` → `171edcf`)

All four published `dictionary-v1.1.1` `.dict` files (compiled on LibIME
`ecd2379`) dumped cleanly through pinned LibIME `171edcf` `libime_pinyindict -d`
with exact expected row counts (`rime-frost` 2,010,605; `rime-wanxiang`
1,425,249; `custom-pinyin` 1,498,781; `zhwiki` 1,673,006), loaded cleanly in
`PinyinDictionary`/`PinyinIME`, and passed `libime_duplicate_value_regression`
(1/1). Recompiling from pinned sources on `171edcf` produced byte-identical
uncompressed LibIME DATrie headers and payloads; only outer zstd framing
differs across host `libzstd` versions (`1.5.5` on Ubuntu 24.04 vs `1.5.7` on
Ubuntu 26.04). Nothing contradicts format compatibility.

## M2 — Rime-Ice byte-identical reproduction

Rebuilt from pinned `iDvel/rime-ice` `3aea6d3694fb3d94ec663641f021f788822897ad`
using pinned Librime `388911c517155eb09f7922db90771e31eaa71e54`
(`rime_deployer --compile` with `DictCompiler::kDump`), converter `rule v1`
against official `dict-20260907`, and pinned LibIME `171edcf`
`libime_pinyindict`:

| Check | Expected (audited research artifact) | Measured (`171edcf`) | Match |
|---|---:|---:|---|
| Consumed source input SHA-256 | `491cba198fac1373dc694571629026a8211a5edb3bc0f6056f75a0c011b1c02f` | `491cba198fac1373dc694571629026a8211a5edb3bc0f6056f75a0c011b1c02f` | exact |
| Librime `rime_ice.table.txt` size | `63,080,064` bytes | `63,080,064` bytes | exact |
| Librime `rime_ice.table.txt` SHA-256 | `cb9dbc6f4661b92a0134cc63045dc5807af355d1d398a7855c344a0fa96b9cd8` | `cb9dbc6f4661b92a0134cc63045dc5807af355d1d398a7855c344a0fa96b9cd8` | exact |
| Converter rows | `accepted=1,885,235`, `rejected=0`, `duplicates=323` | `accepted=1,885,235`, `rejected=0`, `duplicates=323` | exact |
| LibIME round-trip rows | `1,885,206` (29 unsupported spellings skipped) | `1,885,206` | exact |
| `rime-ice.dict` size | `33,670,856` bytes | `33,670,856` bytes | exact |
| `rime-ice.dict` SHA-256 | `d1ee425424834ffa1508583fff4b98c9b4193c03128451dcf6e050f4bd00b2fb` | `d1ee425424834ffa1508583fff4b98c9b4193c03128451dcf6e050f4bd00b2fb` | **byte-identical** |

### Published CI artifact vs audited research artifact (content identity)

Per the 2026-12-05 owner decision, published `choicky/fusion-dictionaries`
release artifacts are produced exclusively by repository CI on the pinned
`ubuntu-24.04` runner image. The audited research artifact built locally on
Ubuntu 26.04 (`33,670,856` bytes, SHA-256
`d1ee425424834ffa1508583fff4b98c9b4193c03128451dcf6e050f4bd00b2fb`) and the
CI-built `rime-ice.dict` (`33,798,182` bytes, SHA-256
`c06ec1aea2dc3debd47a0dc3928670dce6217e9fad4dbcc80bdedc56a8492f09`) differ only
in outer zstd framing (`libzstd 1.5.7` vs `1.5.5`); their LibIME header and
decompressed DATrie payload are byte-identical (uncompressed DATrie payload
SHA-256 `fff74a5f23e56cb0fd4a58872d67f4bb5c3ef504c0c750aba4c5ae7e77a0a8a9`), so
the Phase 5C audit applies directly to the published CI file.

## M1(a) — Exact `(word, pinyin)` overlap

Official base (`sc.dict` from `dict-20260907`): **300,471** unique `(word, pinyin)` pairs.
Union of all 5 third-party dictionaries: **5,084,639** pairs (covering 297,377 / 300,471 = 98.97% of official base).
Union of the 4 general dictionaries (`rime-frost`, `rime-wanxiang`, `custom-pinyin`, `rime-ice`): **3,834,837** pairs.

### Single-dictionary overlap vs official base and union of the other four

| Dictionary | Total pairs | In official base | Share in base | In union of other 4 | Share in other 4 | Unique vs other 4 | Unique share |
|---|---:|---:|---:|---:|---:|---:|---:|
| `rime-frost` | 2,010,605 | 270,836 | 13.47% | 1,494,956 | 74.35% | 515,649 | 25.65% |
| `rime-wanxiang` | 1,425,249 | 203,020 | 14.24% | 1,004,113 | 70.45% | 421,136 | 29.55% |
| `custom-pinyin` | 1,498,781 | 235,688 | 15.73% | 910,452 | 60.75% | 588,329 | 39.25% |
| `zhwiki` | 1,673,006 | 96,172 | 5.75% | 423,204 | 25.30% | 1,249,802 | **74.70%** |
| `rime-ice` | 1,885,206 | 245,855 | 13.04% | 1,580,551 | 83.84% | 304,655 | 16.16% |

### Pairwise overlap (intersection count and % of row dictionary)

| Row \ Col | `rime-frost` | `rime-wanxiang` | `custom-pinyin` | `zhwiki` | `rime-ice` |
|---|---:|---:|---:|---:|---:|
| `rime-frost` | 2,010,605 (100.0%) | 723,250 (36.0%) | 612,679 (30.5%) | 206,200 (10.3%) | 1,281,930 (63.8%) |
| `rime-wanxiang` | 723,250 (50.8%) | 1,425,249 (100.0%) | 439,838 (30.9%) | 168,179 (11.8%) | 851,592 (59.8%) |
| `custom-pinyin` | 612,679 (40.9%) | 439,838 (29.4%) | 1,498,781 (100.0%) | 306,113 (20.4%) | 556,697 (37.1%) |
| `zhwiki` | 206,200 (12.3%) | 168,179 (10.1%) | 306,113 (18.3%) | 1,673,006 (100.0%) | 209,431 (12.5%) |
| `rime-ice` | 1,281,930 (68.0%) | 851,592 (45.2%) | 556,697 (29.5%) | 209,431 (11.1%) | 1,885,206 (100.0%) |

## M1(b) — Single-process load time and RSS

Measured in a single C++ process linking pinned LibIME `171edcf` (`UserLanguageModel` + `PinyinDictionary` + `PinyinIME(nbest=2, scoreFilter=1)`), median of 5 warm-page-cache runs on AMD Ryzen 7 7840H (16 threads, 22 GiB RAM, host loadavg `6.98 8.97 10.85` from concurrent background network/build activity):

| Configuration | Median total load (ms) | Min..Max (ms) | Median extra load (ms) | Median `VmRSS` (MiB) | RSS delta vs base (MiB) |
|---|---:|---:|---:|---:|---:|
| `base` (official `sc.dict` + `zh_CN.lm`) | 14.7 | 14.4..15.4 | 0.0 | 46.1 | +0.0 |
| `base + rime-frost` | 122.5 | 120.7..128.0 | 108.0 | 117.9 | +71.8 |
| `base + rime-wanxiang` | 86.3 | 85.7..90.2 | 72.0 | 94.2 | +48.1 |
| `base + custom-pinyin` | 91.4 | 89.3..92.5 | 77.3 | 98.8 | +52.7 |
| `base + zhwiki` | 111.4 | 108.4..115.9 | 96.8 | 112.9 | +66.8 |
| `base + rime-ice` | 114.4 | 112.3..115.5 | 99.2 | 113.7 | +67.6 |
| `base + rime-frost + rime-wanxiang` | 191.4 | 186.5..198.3 | 177.2 | 163.7 | +117.6 |
| `base + rime-frost + zhwiki` | 221.2 | 217.3..224.2 | 205.6 | 182.4 | +136.3 |
| `base + all 5` | 490.1 | 466.7..491.7 | 475.7 | 345.6 | +299.5 |

Because LibIME loads each `.dict` into its own separate DATrie without
cross-dictionary deduplication, both load time (~72–108 ms per dictionary) and
resident RAM (~48–72 MiB per dictionary) scale strictly additively.

## M1(c) — Top-5 candidate effect (fixed 380-input full-pinyin corpus)

**Corpus source and replay evidence:** Fixed 380-input everyday full-pinyin
corpus in
[`choicky/fusion-dictionaries/measurements/2026-12-05/m1c_corpus.tsv`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/m1c_corpus.tsv)
(combining pure-Chinese cases from `fcitx5-chinese-addons/test/testmixedcorpus.cpp`
— `zhongguo`, `pingan` — with curated everyday words and phrases across seven
categories: `daily` 60, `life` 50, `work_tech` 60, `modern` 50, `idiom` 40,
`sentence` 40, and `proper` 80). The exact replay harness
([`m1_bench.cpp`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/m1_bench.cpp),
[`CMakeLists.txt`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/CMakeLists.txt),
[`measure_overlap.py`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/measure_overlap.py),
[`run_m1bc.py`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/run_m1bc.py))
and raw outputs
([`m1a_overlap.json`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/m1a_overlap.json),
[`m1b_cost.json`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/m1b_cost.json),
[`m1c_effect.json`](https://github.com/choicky/fusion-dictionaries/blob/73a56b229503dce9ad71a1cde85cef2a61249417/measurements/2026-12-05/m1c_effect.json))
are preserved in `choicky/fusion-dictionaries` (`measurements/2026-12-05/`).
Evaluated with pinned `PinyinIME` (`nbest=2`, `scoreFilter=1`, `zh_CN.lm` +
`sc.dict`).

| Comparison | Top-1 changed | Top-5 changed | Top-1 gains | Top-1 regressions | Top-1 lateral | Top-1 ref hits (A→B) | Top-5 ref hits (A→B) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `base` → `base + rime-frost` | 9 | 184 | 6 | 1 | 2 | 342 → 347 | 365 → 376 |
| `base` → `base + rime-ice` | 7 | 100 | 6 | 1 | 0 | 342 → 347 | 365 → 376 |
| `base` → `base + rime-wanxiang` | 5 | 100 | 4 | 1 | 0 | 342 → 345 | 365 → 374 |
| `base` → `base + custom-pinyin` | 1 | 131 | 0 | 1 | 0 | 342 → 341 | 365 → 365 |
| `base` → `base + zhwiki` | 4 | 95 | 2 | 2 | 0 | 342 → 342 | 365 → 368 |
| `base` → `base + frost + wanxiang` | 9 | 198 | 6 | 1 | 2 | 342 → 347 | 365 → 377 |
| `base` → `base + frost + ice` | 9 | 192 | 6 | 1 | 2 | 342 → 347 | 365 → 377 |
| `base` → `base + frost + zhwiki` | 10 | 209 | 6 | 2 | 2 | 342 → 346 | 365 → 376 |
| `base` → `base + all 5` | 9 | 237 | 6 | 1 | 2 | 342 → 347 | 365 → 377 |
| `base + frost` → `base + frost + wanxiang` | **0** | 69 | 0 | 0 | 0 | 347 → 347 | 376 → 377 |
| `base + frost` → `base + frost + ice` | **0** | 38 | 0 | 0 | 0 | 347 → 347 | 376 → 377 |
| `base + frost` → `base + frost + zhwiki` | 1 | 77 | 0 | 1 | 0 | 347 → 346 | 376 → 376 |
| `base + ice` → `base + ice + zhwiki` | 1 | 72 | 0 | 1 | 0 | 347 → 346 | 376 → 376 |

### Representative examples

- **Gains from one general dictionary (`rime-frost` / `rime-ice` / `rime-wanxiang` vs `base`):**
  - Top-1 gains: `rongqihua` (`容器话` → `容器化`), `songchigan` (`松弛干` → `松弛感`), `xuemaifenzhang` (`血脉分账` → `血脉偾张`), `mobiwusihuan` (`莫比乌斯换` → `莫比乌斯环`), `bianyi` (`变异` → `便宜`), `xianyanbao` (`鲜艳报` → `显眼包`, Ice/Wanxiang), `lvyoudazi` (`旅游打字` → `旅游搭子`, Frost).
  - Top-5 gains: `zhijiabi` (`质价比`), `sheniu` (`社牛`), `fenweigan` (`氛围感`), `yuzhicai` (`预制菜`), `zuiti` (`嘴替`, Ice/Wanxiang).
- **Regressions / lateral shifts:**
  - `guochao`: `国潮` → `国朝` across all five dictionaries (each introduces `国朝` at weight `0`, which scores above `国潮` under the official LM).
  - `rime-frost` alone introduces rare/variant strings that displace top-1 on `xianyanbao` (`鲜艳报` → `现眼包`, with `显眼包` at #2) and `zuiti` (`最题` → `最达`).
  - `zhwiki` introduces Wikipedia middle-dot title formatting on `heishenhuawukong` (`黑神话悟空` → `黑神话·悟空`).
- **Adding a second general dictionary (`frost + wanxiang` or `frost + ice` vs `frost`):**
  - **0 top-1 changes** across all 380 inputs; only 1 top-5 gain (`zuiti`: `嘴替` enters #5/#4), while 38–69 lower-rank top-5 slots shift with extra homophones.

## M1(d) — Plain conclusion and category classification

1. **Do two general dictionaries improve results?** No. Enabling a second
   general dictionary (`frost + wanxiang` or `frost + ice`) produced **0 top-1
   improvements** and only **+1 top-5 hit** on 380 everyday inputs, while paying
   almost full additive load-time (+69–99 ms) and memory (+46–68 MiB RSS) cost
   for 61%–84% duplicate vocabulary. Enabling all five costs 490 ms and 345.6
   MiB RSS for the same 347/380 top-1 score as a single general dictionary.
   Users should enable **at most one `general` dictionary**.
2. **What does `zhwiki` add?** `zhwiki` is not a general-vocabulary replacement
   (only 5.75% overlap with official base, net 0 top-1 gain on everyday inputs),
   but **74.70% of its 1,673,006 entries (1,249,802 pairs) do not appear in any
   of the four general dictionaries**. It adds specialized encyclopedic and
   proper-noun vocabulary (Wikipedia titles, people, places, works, scientific
   terms) as an optional companion alongside one general dictionary (+97 ms,
   +67 MiB RSS).
3. **Category classification (stable English keys for `index.json` v3):**
   - `general`: `rime-frost`, `rime-wanxiang`, `custom-pinyin`, `rime-ice`
   - `proper_noun`: `zhwiki`

### User recommendation wording for `dictionary-v1.2.0`

This wording was approved on 2026-12-05 as the authority for `dictionary-v1.2.0` and is retained here as release evidence. The list of general
dictionaries came from that release's `index.json` `category` field. The
[published v4 index](https://github.com/choicky/fusion-dictionaries/releases/download/dictionary-v2.0.0/index.json) is now the single source of the recommendation and Chinese attribution, modification, and limitation text.

- **ZH:** 通用词库（雾凇、白霜、万象、自定义拼音词库）建议只启用其中一个。同时启用多个通用词库会多占内存、拖慢加载，而候选几乎没有改善。中文维基收录人名、地名、作品名等专有名词，可与一个通用词库同时启用，作为补充。
- **EN:** Enable only one general dictionary (Rime Ice, Rime Frost, Wanxiang or CustomPinyinDictionary). Enabling several general dictionaries adds memory use and load time while barely changing candidates. zhwiki contains proper nouns such as people, places and works, and can be enabled alongside one general dictionary as a supplement.
- **Short Windows InfoBar wording (ZH):** 同时启用多个通用词库会多占内存、拖慢加载，候选几乎没有改善。
