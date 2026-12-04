# Dictionary Builder (`index-v3` / Converter `v1`)

This directory contains the deterministic offline converter, pinned toolchain
builders, manifest, and release-index validator for Fusion's shared Pinyin
dictionaries.

See [INDEX_SCHEMA.md](INDEX_SCHEMA.md) for the authoritative
`fcitx5-moqi-dictionary-index-v3` schema, per-platform `min_client_versions`,
`category` keys (`general` | `proper_noun`), and verification authority
(`index.json` is authoritative; `SHA256SUMS` is derived from it for manual
checking only).

## Converter (`convert.py`)

The converter accepts Rime YAML trees (`--kind rime`), Librime materialized
table dumps (`--kind rime-table`), and native LibIME text dumps
(`--kind native`). It normalizes pinyin to LibIME's `v`/apostrophe form,
deduplicates exact `(word, pinyin)` pairs, writes rejected rows to TSV, and
sorts output by `(word, pinyin)`.

Official negative values from `dict-20260907` are inherited only for an exact
`(word, full-pinyin)` pair; official zero/positive and absent pairs emit `0`.

Example (Rime YAML):

```text
python3 tools/dict-builder/convert.py \
  --kind rime --root /snapshot/frost --input /snapshot/frost/rime_frost.dict.yaml \
  --official dict_sc.txt --text out/rime-frost.txt --rejects out/rime-frost.rejected.tsv
libime_pinyindict out/rime-frost.txt out/rime-frost.dict
libime_pinyindict -d out/rime-frost.dict out/rime-frost.roundtrip.txt
```

Example (Rime-Ice via pinned Librime materialization):

```text
rime_deployer --compile /snapshot/ice/rime_ice.schema.yaml \
  /snapshot/ice /snapshot/ice /tmp/ice-stage
python3 tools/dict-builder/convert.py --kind rime-table \
  --input /tmp/ice-stage/rime_ice.table.txt --official dict_sc.txt \
  --text out/rime-ice.txt --rejects out/rime-ice.rejected.tsv
```

`rime-table` preserves the exact pronunciations materialized by Librime; it
does not infer phrase readings character-by-character.

## Runtime duplicate/value regression

The runtime duplicate/value regression links the pinned LibIME Pinyin library
and executes `PinyinIME` plus `PinyinContext`:

```text
cmake -S tools/dict-builder/libime-regression -B /tmp/moqi-libime-regression \
  -DCMAKE_PREFIX_PATH="/tmp/moqi-pinned-libime;/tmp/moqi-pinned-libime/fcitx5"
cmake --build /tmp/moqi-libime-regression
ctest --test-dir /tmp/moqi-libime-regression --output-on-failure
```

## Reproducible production build

`manifest.json` pins:

- Shared engine Fcitx5 (`a7f2528773ebfec98a20c49b6eea2333110b1c88`), LibIME
  (`171edcf137001e8eb8274f53ec010058cda70b09`), and KenLM
  (`4cb443e60b7bf2c0ddf3c745378f76cb59e254e5`).
- Pinned Librime (`388911c517155eb09f7922db90771e31eaa71e54`) for `rime-ice`
  table materialization.
- Official base `dict-20260907.tar.zst`, every dictionary source commit/asset,
  licence hashes (with a pinned snapshot for Wikimedia's mutable `legal.html`
  at `licenses/zhwiki.LICENSE`), notice provenance, Chinese display names, and
  categories.

Build the pinned toolchains and run the fixed production build locally:

```text
tools/dict-builder/build-libime.sh --manifest tools/dict-builder/manifest.json \
  --source-root /tmp --prefix /tmp/moqi-pinned-libime
tools/dict-builder/build-librime.sh --manifest tools/dict-builder/manifest.json \
  --source-root /tmp --prefix /tmp/moqi-pinned-librime
python3 tools/dict-builder/build.py --output /tmp/moqi-dictionary-build \
  --source-root /tmp \
  --toolchain-manifest /tmp/moqi-pinned-libime/toolchain.json \
  --pinyindict /tmp/moqi-pinned-libime/bin/libime_pinyindict \
  --librime-toolchain-manifest /tmp/moqi-pinned-librime/librime-toolchain.json \
  --rime-deployer /tmp/moqi-pinned-librime/bin/rime_deployer
```

When preparing a release that must preserve previously published `.dict`
artifacts byte-identically across differing host `libzstd` versions (such as
preserving `dictionary-v1.1.1`'s four existing `.dict` files in
`dictionary-v1.2.0`), pass `--carry-forward-dir <dir>`. `build.py` still
compiles each dictionary from pinned sources, verifies that the uncompressed
LibIME DATrie header and payload are byte-identical to the carried-forward
`.dict`, and only then preserves the carried-forward `.dict` bytes.

## Release set

The `dictionary-v1.2.0` release set contains five dictionaries:

- `rime-frost` (`白霜`, `general`)
- `rime-wanxiang` (`万象`, `general`)
- `custom-pinyin` (`自定义拼音词库`, `general`)
- `zhwiki` (`中文维基`, `proper_noun`)
- `rime-ice` (`雾凇`, `general`)

The production workflow is `.github/workflows/build-dictionaries.yml`. Pull
requests and `workflow_dispatch` runs build twice from fixed inputs and compare
every generated `.dict`, `.LICENSE`, `.NOTICE`, `SHA256SUMS`, and `index.json`
byte-for-byte.
