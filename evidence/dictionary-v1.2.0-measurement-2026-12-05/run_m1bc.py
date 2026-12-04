#!/usr/bin/env python3
"""Run M1(b) load-time/RSS benchmark and M1(c) top-5 candidate comparison."""
from __future__ import annotations

import json
import os
import statistics
import subprocess
from collections import Counter
from pathlib import Path

BENCH = Path("/tmp/dict-v120/m1_bench/build/m1_bench")
LM = Path("/tmp/dict-v120/official/zh_CN.lm")
BASE = Path("/tmp/dict-v120/official/sc.dict")
V111 = Path("/home/choicky/worktmp/dict-v120/v1.1.1")
WORK = Path("/home/choicky/worktmp/dict-v120")

DICTS = {
    "rime-frost": V111 / "rime-frost.dict",
    "rime-wanxiang": V111 / "rime-wanxiang.dict",
    "custom-pinyin": V111 / "custom-pinyin.dict",
    "zhwiki": V111 / "zhwiki.dict",
    "rime-ice": WORK / "rime-ice.dict",
}

ENV = os.environ.copy()
ENV["LD_LIBRARY_PATH"] = "/tmp/dict-v120/pinned-libime/lib:/tmp/dict-v120/pinned-libime/fcitx5/lib"


def run_load_bench() -> dict:
    configs = [
        ("base", []),
        ("base+rime-frost", ["rime-frost"]),
        ("base+rime-wanxiang", ["rime-wanxiang"]),
        ("base+custom-pinyin", ["custom-pinyin"]),
        ("base+zhwiki", ["zhwiki"]),
        ("base+rime-ice", ["rime-ice"]),
        ("base+frost+wanxiang", ["rime-frost", "rime-wanxiang"]),
        ("base+frost+zhwiki", ["rime-frost", "zhwiki"]),
        ("base+all5", ["rime-frost", "rime-wanxiang", "custom-pinyin", "zhwiki", "rime-ice"]),
    ]
    loadavg_before = Path("/proc/loadavg").read_text().strip()
    cpu_model = ""
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            cpu_model = line.split(":", 1)[1].strip()
            break

    # Warm filesystem page cache once with all files so 5 runs reflect warm-cache steady state
    # (and note warm page cache in the report).
    subprocess.run(
        [str(BENCH), "--bench-load", str(LM), str(BASE)] + [str(DICTS[k]) for k in DICTS],
        env=ENV, check=True, stdout=subprocess.DEVNULL
    )

    results = {}
    print(f"Machine: {cpu_model}, loadavg={loadavg_before}")
    print(f"{'Config':24s} {'MedTotal(ms)':>12s} {'Min..Max(ms)':>18s} {'MedExtra(ms)':>12s} {'MedRSS(MiB)':>11s} {'MedHWM(MiB)':>11s}")
    for label, names in configs:
        runs = []
        cmd = [str(BENCH), "--bench-load", str(LM), str(BASE)] + [str(DICTS[n]) for n in names]
        for _ in range(5):
            out = subprocess.check_output(cmd, env=ENV, text=True).strip()
            fields = dict(tok.split("=") for tok in out.split())
            runs.append({
                "base_ms": float(fields["base_ms"]),
                "extra_ms": float(fields["extra_ms"]),
                "total_ms": float(fields["total_ms"]),
                "rss_before_kb": int(fields["rss_before_kb"]),
                "rss_after_kb": int(fields["rss_after_kb"]),
                "hwm_after_kb": int(fields["hwm_after_kb"]),
            })
        med_total = statistics.median(r["total_ms"] for r in runs)
        min_total = min(r["total_ms"] for r in runs)
        max_total = max(r["total_ms"] for r in runs)
        med_extra = statistics.median(r["extra_ms"] for r in runs)
        med_rss_mib = statistics.median(r["rss_after_kb"] for r in runs) / 1024.0
        med_hwm_mib = statistics.median(r["hwm_after_kb"] for r in runs) / 1024.0
        results[label] = {
            "dicts": names,
            "runs": runs,
            "median_total_ms": round(med_total, 2),
            "min_total_ms": round(min_total, 2),
            "max_total_ms": round(max_total, 2),
            "median_extra_ms": round(med_extra, 2),
            "median_rss_mib": round(med_rss_mib, 2),
            "median_hwm_mib": round(med_hwm_mib, 2),
        }
        print(
            f"{label:24s} {med_total:12.1f} {min_total:8.1f}..{max_total:<8.1f} "
            f"{med_extra:12.1f} {med_rss_mib:11.1f} {med_hwm_mib:11.1f}"
        )

    loadavg_after = Path("/proc/loadavg").read_text().strip()
    return {
        "cpu_model": cpu_model,
        "loadavg_before": loadavg_before,
        "loadavg_after": loadavg_after,
        "configs": results,
    }


def load_eval(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        rows.append({
            "id": parts[0],
            "category": parts[1],
            "pinyin": parts[2],
            "expected": parts[3],
            "top5": parts[4:9],
        })
    return rows


def compare_pair(ref_rows: list[dict], new_rows: list[dict]) -> dict:
    top1_changed = 0
    top5_changed = 0
    gains_top1 = []
    regs_top1 = []
    lateral_top1 = []
    gains_top5 = []
    regs_top5 = []
    by_cat = Counter()
    by_cat_top5 = Counter()
    ref_top1_hits = 0
    new_top1_hits = 0
    ref_top5_hits = 0
    new_top5_hits = 0

    for a, b in zip(ref_rows, new_rows):
        assert a["id"] == b["id"]
        exp = a["expected"]
        a1, b1 = a["top5"][0], b["top5"][0]
        a5, b5 = a["top5"], b["top5"]
        if a1 == exp:
            ref_top1_hits += 1
        if b1 == exp:
            new_top1_hits += 1
        if exp in a5:
            ref_top5_hits += 1
        if exp in b5:
            new_top5_hits += 1

        if a1 != b1:
            top1_changed += 1
            by_cat[a["category"]] += 1
            rec = {
                "id": a["id"],
                "category": a["category"],
                "pinyin": a["pinyin"],
                "expected": exp,
                "before": a1,
                "after": b1,
                "before_top5": a5,
                "after_top5": b5,
            }
            if b1 == exp and a1 != exp:
                gains_top1.append(rec)
            elif a1 == exp and b1 != exp:
                regs_top1.append(rec)
            else:
                lateral_top1.append(rec)
        if a5 != b5:
            top5_changed += 1
            by_cat_top5[a["category"]] += 1
            if (exp in b5) and (exp not in a5):
                gains_top5.append({"id": a["id"], "category": a["category"], "pinyin": a["pinyin"], "expected": exp, "before_top5": a5, "after_top5": b5})
            elif (exp in a5) and (exp not in b5):
                regs_top5.append({"id": a["id"], "category": a["category"], "pinyin": a["pinyin"], "expected": exp, "before_top5": a5, "after_top5": b5})

    return {
        "n": len(ref_rows),
        "ref_top1_hits": ref_top1_hits,
        "new_top1_hits": new_top1_hits,
        "ref_top5_hits": ref_top5_hits,
        "new_top5_hits": new_top5_hits,
        "top1_changed": top1_changed,
        "top5_changed": top5_changed,
        "top1_gains": len(gains_top1),
        "top1_regressions": len(regs_top1),
        "top1_lateral": len(lateral_top1),
        "top5_gains": len(gains_top5),
        "top5_regressions": len(regs_top5),
        "top1_changed_by_cat": dict(by_cat),
        "top5_changed_by_cat": dict(by_cat_top5),
        "gains_top1_examples": gains_top1,
        "regs_top1_examples": regs_top1,
        "lateral_top1_examples": lateral_top1,
        "gains_top5_examples": gains_top5,
        "regs_top5_examples": regs_top5,
    }


def run_eval_bench() -> dict:
    corpus = WORK / "m1c_corpus.tsv"
    out_dir = Path("/tmp/dict-v120/m1c_eval")
    out_dir.mkdir(parents=True, exist_ok=True)
    configs = [
        ("base", []),
        ("base+frost", ["rime-frost"]),
        ("base+wanxiang", ["rime-wanxiang"]),
        ("base+custom", ["custom-pinyin"]),
        ("base+ice", ["rime-ice"]),
        ("base+zhwiki", ["zhwiki"]),
        ("base+frost+wanxiang", ["rime-frost", "rime-wanxiang"]),
        ("base+frost+ice", ["rime-frost", "rime-ice"]),
        ("base+frost+zhwiki", ["rime-frost", "zhwiki"]),
        ("base+ice+zhwiki", ["rime-ice", "zhwiki"]),
        ("base+all5", ["rime-frost", "rime-wanxiang", "custom-pinyin", "zhwiki", "rime-ice"]),
    ]
    evals = {}
    for label, names in configs:
        out_tsv = out_dir / f"{label}.tsv"
        cmd = [str(BENCH), "--eval", str(LM), str(BASE), str(corpus), str(out_tsv)] + [str(DICTS[n]) for n in names]
        subprocess.run(cmd, env=ENV, check=True)
        evals[label] = load_eval(out_tsv)

    comparisons = {}
    pairs = [
        ("base_vs_frost", "base", "base+frost"),
        ("base_vs_wanxiang", "base", "base+wanxiang"),
        ("base_vs_custom", "base", "base+custom"),
        ("base_vs_ice", "base", "base+ice"),
        ("base_vs_zhwiki", "base", "base+zhwiki"),
        ("base_vs_frost+wanxiang", "base", "base+frost+wanxiang"),
        ("base_vs_frost+ice", "base", "base+frost+ice"),
        ("base_vs_frost+zhwiki", "base", "base+frost+zhwiki"),
        ("base_vs_ice+zhwiki", "base", "base+ice+zhwiki"),
        ("base_vs_all5", "base", "base+all5"),
        ("frost_vs_frost+wanxiang", "base+frost", "base+frost+wanxiang"),
        ("frost_vs_frost+ice", "base+frost", "base+frost+ice"),
        ("frost_vs_frost+zhwiki", "base+frost", "base+frost+zhwiki"),
        ("ice_vs_ice+zhwiki", "base+ice", "base+ice+zhwiki"),
    ]
    print()
    print("=== M1(c) Candidate Comparison (N=380) ===")
    print(f"{'Comparison':26s} {'Top1Chg':>7s} {'Top5Chg':>7s} {'T1Gain':>6s} {'T1Reg':>6s} {'T1Lat':>6s} {'Hit1(A->B)':>12s} {'Hit5(A->B)':>12s}")
    for key, a, b in pairs:
        cmp_res = compare_pair(evals[a], evals[b])
        comparisons[key] = cmp_res
        print(
            f"{key:26s} {cmp_res['top1_changed']:7d} {cmp_res['top5_changed']:7d} "
            f"{cmp_res['top1_gains']:6d} {cmp_res['top1_regressions']:6d} {cmp_res['top1_lateral']:6d} "
            f"{cmp_res['ref_top1_hits']:5d}->{cmp_res['new_top1_hits']:<5d} "
            f"{cmp_res['ref_top5_hits']:5d}->{cmp_res['new_top5_hits']:<5d}"
        )
    return comparisons


def main() -> None:
    m1b = run_load_bench()
    (WORK / "m1b_cost.json").write_text(json.dumps(m1b, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    m1c = run_eval_bench()
    (WORK / "m1c_effect.json").write_text(json.dumps(m1c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
