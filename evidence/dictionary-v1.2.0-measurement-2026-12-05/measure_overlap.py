#!/usr/bin/env python3
"""M1(a): Compute exact (word, pinyin) overlap across all 5 dictionaries and official base."""
from __future__ import annotations

import json
from pathlib import Path

DUMPS = Path("/tmp/dict-v120/dumps")
NAMES = ["rime-frost", "rime-wanxiang", "custom-pinyin", "zhwiki", "rime-ice"]


def load_pairs(path: Path) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.rsplit(None, 2)
            if len(parts) == 3:
                pairs.add((parts[0], parts[1]))
    return pairs


def main() -> None:
    official = load_pairs(DUMPS / "official-sc.txt")
    sets = {name: load_pairs(DUMPS / f"{name}.txt") for name in NAMES}

    print(f"official-sc: {len(official):,} unique (word, pinyin) pairs")
    print()
    print("=== Single-dictionary summary ===")
    summary = {}
    for name in NAMES:
        s = sets[name]
        in_base = len(s & official)
        others = set().union(*(sets[o] for o in NAMES if o != name))
        in_others = len(s & others)
        unique_only = len(s - others - official)
        # Also compute vs union of other 4 third-party dicts (ignoring base)
        unique_vs_others = len(s - others)
        summary[name] = {
            "total": len(s),
            "in_official": in_base,
            "in_official_pct": round(100.0 * in_base / len(s), 2),
            "in_union_of_others": in_others,
            "in_union_of_others_pct": round(100.0 * in_others / len(s), 2),
            "unique_vs_others": unique_vs_others,
            "unique_vs_others_pct": round(100.0 * unique_vs_others / len(s), 2),
            "unique_vs_others_and_base": unique_only,
            "unique_vs_others_and_base_pct": round(100.0 * unique_only / len(s), 2),
        }
        print(
            f"{name:15s} total={len(s):9,d}  in_base={in_base:7,d} ({100*in_base/len(s):5.2f}%)  "
            f"in_others={in_others:9,d} ({100*in_others/len(s):5.2f}%)  "
            f"unique_vs_others={unique_vs_others:9,d} ({100*unique_vs_others/len(s):5.2f}%)"
        )

    print()
    print("=== Pairwise overlap: count (pct of row | pct of col | Jaccard) ===")
    pairwise = {}
    for a in NAMES:
        pairwise[a] = {}
        for b in NAMES:
            inter = len(sets[a] & sets[b])
            union = len(sets[a] | sets[b])
            pct_a = 100.0 * inter / len(sets[a])
            jaccard = 100.0 * inter / union
            pairwise[a][b] = {
                "intersection": inter,
                "pct_of_row": round(pct_a, 2),
                "jaccard_pct": round(jaccard, 2),
            }
        row_str = "  ".join(
            f"{b}:{pairwise[a][b]['intersection']:,}({pairwise[a][b]['pct_of_row']:5.1f}%)"
            for b in NAMES
        )
        print(f"{a:15s} -> {row_str}")

    union_all = set().union(*sets.values())
    union_general = sets["rime-frost"] | sets["rime-wanxiang"] | sets["custom-pinyin"] | sets["rime-ice"]
    print()
    print(f"Union of all 5 third-party dicts: {len(union_all):,}")
    print(f"Union of 4 general candidates (frost+wanxiang+custom+ice): {len(union_general):,}")
    print(f"zhwiki not in those 4: {len(sets['zhwiki'] - union_general):,} ({100*len(sets['zhwiki'] - union_general)/len(sets['zhwiki']):.2f}%)")
    print(f"official-sc covered by union of all 5: {len(official & union_all):,} / {len(official):,} ({100*len(official & union_all)/len(official):.2f}%)")

    out = {
        "official_count": len(official),
        "summary": summary,
        "pairwise": pairwise,
        "union_all_5": len(union_all),
        "union_4_no_zhwiki": len(union_general),
        "zhwiki_not_in_other_4": len(sets["zhwiki"] - union_general),
    }
    Path("/home/choicky/worktmp/dict-v120/m1a_overlap.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
