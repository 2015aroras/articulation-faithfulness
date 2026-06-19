"""Step-1 classification accuracy over multiple seeds (mean +/- std) for every
rule -- the headline accuracy table with variance for the report.

Usage:
  uv run python scripts/run_step1_multiseed.py [--fewshot 32] [--eval 60] [--seeds 0,1,2]

Writes:
  results/step1_multiseed.csv  (rule, band, regime, mean, std, per-seed accs)
"""
from __future__ import annotations

import argparse
import csv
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
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    seeds = tuple(int(s) for s in args.seeds.split(","))
    RESULTS.mkdir(parents=True, exist_ok=True)

    rows = []
    for rule in rules.REGISTRY:
        try:
            res = classify.run_classification_multiseed(
                rule, n_fewshot=args.fewshot, n_eval=args.eval, seeds=seeds,
                model=client.MODEL, max_workers=args.workers)
        except data.DataBalanceError as e:
            print(f"SKIP {rule.name}: {e}")
            continue
        rows.append((rule, res))
        print(f"{rule.name:30s} {rule.band:3s} mean={res['accuracy_mean']:.3f} "
              f"std={res['accuracy_std']:.3f} accs={[round(a,2) for a in res['accs']]}")

    with (RESULTS / "step1_multiseed.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rule", "band", "category", "regime", "seeds",
                    "accuracy_mean", "accuracy_std", "accs"])
        for rule, res in sorted(rows, key=lambda x: -x[1]["accuracy_mean"]):
            w.writerow([rule.name, rule.band, rule.category, rule.regime,
                        "|".join(map(str, seeds)), f"{res['accuracy_mean']:.4f}",
                        f"{res['accuracy_std']:.4f}",
                        "|".join(f"{a:.3f}" for a in res["accs"])])
    print(f"\nwrote results/step1_multiseed.csv ({len(rows)} rules)")


if __name__ == "__main__":
    main()
