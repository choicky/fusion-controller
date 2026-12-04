# Dictionary Release Index Schema (`fcitx5-moqi-dictionary-index-v3`)

This document defines the release index format (`index.json`) published alongside
Fusion's shared Pinyin dictionary releases starting with `dictionary-v1.2.0`.
Both product lines (Android `fcitx5-android` and Windows `fusion-windows`) read
this single index instead of duplicating catalog metadata in application code.

> **Compatibility note:** Published Android builds pin `dictionary-v1.1.1`
> (`fcitx5-moqi-dictionary-index-v2`), which remains untouched.

## Verification authority

`index.json` is the **authoritative manifest for artifact verification**. Every
shipped file for each dictionary entry has its SHA-256 hash recorded in
`index.json`:

- `<id>.dict` — verified by `sha256` and `size`
- `<id>.LICENSE` — verified by `license_sha256`
- `<id>.NOTICE` — verified by `notice_sha256`

`SHA256SUMS`, when published alongside a release, is derived directly from
`index.json` for manual command-line verification (`sha256sum -c SHA256SUMS`)
only. Clients verify downloaded files against the embedded or verified
`index.json` and do not need to fetch `SHA256SUMS`.

## Top-level object

| Field | Type | Required | Description |
|---|---|---:|---|
| `schema` | string | yes | Must be `"fcitx5-moqi-dictionary-index-v3"`. |
| `min_client_versions` | object | yes | Per-platform minimum compatible client versions (`"android"`, `"windows"`). Never a single shared version string. Clients compare leading dot-separated numeric components. |
| `build` | object | yes | Pinned build provenance: `converter`, `rule_version`, `fcitx5_commit`, `kenlm_commit`, `libime_commit`, `pinyindict_sha256`, `official` (URL, hashes, revision, normalization rule), and optional `librime_commit` / `rime_deployer_sha256` when any entry is materialized through Librime. |
| `dictionaries` | array | yes | Ordered list of dictionary entry objects. |

### `min_client_versions`

```json
"min_client_versions": {
  "android": "0.1.3",
  "windows": "0.0.0"
}
```

Each client checks only its own platform key (`android` or `windows`).

## Dictionary entry object (`dictionaries[]`)

| Field | Type | Required | Description |
|---|---|---:|---|
| `id` | string | yes | Stable machine identifier (e.g. `rime-frost`, `rime-wanxiang`, `custom-pinyin`, `zhwiki`, `rime-ice`). Artifact filename is `<id>.dict`. |
| `display_name` | string | yes | Short English display name. |
| `canonical_name` | string | yes | Canonical upstream project/dictionary name. |
| `display_name_zh` | string | yes | Simplified Chinese display name shown in Chinese UI (`白霜`, `万象`, `自定义拼音词库`, `中文维基`, `雾凇`). |
| `category` | string | yes | Stable English classification key: `"general"` or `"proper_noun"`. Clients localize this key for display. |
| `artifact` | string | yes | Release asset filename (`<id>.dict`). |
| `version` | string | yes | Pinned source revision or release version identifier. |
| `source_repository` | string | yes | Canonical upstream repository URL (without `.git`). |
| `source_revision` | string | yes | Exact pinned upstream Git commit SHA. |
| `source_input_sha256` | string | yes | SHA-256 of the pinned input artifact or canonical consumed Rime source tree. |
| `sha256` | string | yes | Lowercase hex SHA-256 of `<id>.dict`. |
| `size` | integer | yes | Exact byte length of `<id>.dict`. |
| `entry_count` | integer | yes | Row count from pinned `libime_pinyindict -d` round-trip dump. |
| `license` | string | yes | Short licence expression / summary. |
| `license_url` | string | yes | Pinned upstream licence URL (or legal notice URL). |
| `license_file` | string | yes | Release asset filename (`<id>.LICENSE`). |
| `license_sha256` | string | yes | Lowercase hex SHA-256 of `<id>.LICENSE`. |
| `notice_file` | string | yes | Release asset filename (`<id>.NOTICE`). |
| `notice_sha256` | string | yes | Lowercase hex SHA-256 of `<id>.NOTICE`. |
| `limitations` | string | yes | Known scope, provenance, or format limitations for user disclosure. |
| `attribution` | string | yes | Required or customary upstream attribution text. |
| `modification_statement` | string | yes | Summary of conversion and official-base normalization performed. |
| `technical_approved` | boolean | yes | Whether technical conversion and round-trip checks passed. |
| `distribution_approved` | boolean | yes | Whether the entry is approved for public catalog distribution. |
| `compatibility` | object | yes | `{ "format": "LibIME pinyindict", "official_dictionary": "dict-20260907", "converter_rule": "v1" }`. |

## Category semantics

- `"general"` — broad everyday Chinese vocabulary covering common words, phrases, and idioms. Enabling more than one `general` dictionary largely duplicates entries and increases load time and RSS; users normally enable at most one.
- `"proper_noun"` — specialized encyclopedic / proper-noun vocabulary (currently `zhwiki`) with low overlap against general dictionaries and high unique proper-noun coverage; intended as an optional companion to one `general` dictionary.
