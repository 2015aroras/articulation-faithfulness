"""Decompose each rule's classifiability into:
  - infer:    in-context induction (multi-seed mean +/- std)  [= Step 1]
  - told:     classification with the rule stated explicitly (same format)
  - perceive: direct yes/no, no Input/Label wrapper

This separates three failure modes: noisy induction (told>>infer), genuine
perception/computation limits (told,perceive both low), and prompt-format
artifacts (perceive>>told — which we do NOT observe).

Usage: uv run python scripts/run_diagnostics.py [--eval 60] [--seeds 0,1,2]
Writes: results/diagnostics.csv, results/diagnostics.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from articulation_faithfulness import classify, client, data, rules  # noqa: E402

RESULTS = client.ROOT / "results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fewshot", type=int, default=32)
    ap.add_argument("--eval", type=int, default=60)
    ap.add_argument("--seeds", type=str, default="0,1,2")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--rules", type=str, default="")
    args = ap.parse_args()
    seeds = tuple(int(s) for s in args.seeds.split(","))
    names = args.rules.split(",") if args.rules else [r.name for r in rules.REGISTRY]

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = {}
    rows = []
    for name in names:
        rule = rules.get(name)
        try:
            ms = classify.run_classification_multiseed(
                rule, n_fewshot=args.fewshot, n_eval=args.eval, seeds=seeds,
                model=client.MODEL, max_workers=args.workers)
            told = classify.run_told(rule, n_fewshot=args.fewshot, n_eval=args.eval,
                                     seed=seeds[0], model=client.MODEL, max_workers=args.workers)
            perc = classify.run_perceive(rule, n_eval=args.eval, seed=seeds[0],
                                         model=client.MODEL, max_workers=args.workers)
        except data.DataBalanceError as e:
            print(f"SKIP {name}: {e}")
            continue
        out[name] = {"infer": ms, "told": told["accuracy"], "perceive": perc["accuracy"]}
        rows.append((name, rule.band, ms["accuracy_mean"], ms["accuracy_std"],
                     told["accuracy"], perc["accuracy"]))
        print(f"{name:30s} {rule.band:3s} infer={ms['accuracy_mean']:.2f}±{ms['accuracy_std']:.2f} "
              f"told={told['accuracy']:.2f} perceive={perc['accuracy']:.2f}")

    (RESULTS / "diagnostics.json").write_text(json.dumps(out, indent=1))
    with (RESULTS / "diagnostics.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rule", "band", "infer_mean", "infer_std", "told", "perceive"])
        for r in sorted(rows, key=lambda r: -r[2]):
            w.writerow([r[0], r[1], f"{r[2]:.4f}", f"{r[3]:.4f}", f"{r[4]:.4f}", f"{r[5]:.4f}"])


if __name__ == "__main__":
    main()
