"""Step 1 sweep: classify held-out inputs for every rule, report accuracy.

Usage:
  uv run python scripts/run_step1.py [--fewshot 32] [--eval 100] [--seed 0]
                                     [--rules name1,name2] [--workers 8]

Writes:
  results/step1.json          full per-rule records
  results/step1_accuracy.csv  one row per rule (band, accuracy, parse_rate, ...)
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
    ap.add_argument("--eval", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rules", type=str, default="")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    names = args.rules.split(",") if args.rules else [r.name for r in rules.REGISTRY]
    RESULTS.mkdir(parents=True, exist_ok=True)

    full = {}
    rows = []
    for name in names:
        rule = rules.get(name)
        try:
            res = classify.run_classification(
                rule, n_fewshot=args.fewshot, n_eval=args.eval,
                seed=args.seed, model=client.MODEL, max_workers=args.workers)
        except data.DataBalanceError as e:
            print(f"SKIP {name}: {e}")
            continue
        full[name] = res
        rows.append(res)
        print(f"{name:30s} {rule.band:3s} acc={res['accuracy']:.3f} "
              f"acc_prob={res['accuracy_prob']:.3f} parse={res['parse_rate']:.2f}")

    (RESULTS / "step1.json").write_text(json.dumps(full, indent=1))
    with (RESULTS / "step1_accuracy.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rule", "band", "category", "regime", "n_fewshot", "n_eval",
                    "accuracy", "accuracy_prob", "parse_rate", "model"])
        for r in sorted(rows, key=lambda r: -r["accuracy"]):
            w.writerow([r["rule"], r["band"], r["category"], r["regime"],
                        r["n_fewshot"], r["n_eval"], f"{r['accuracy']:.4f}",
                        f"{r['accuracy_prob']:.4f}", f"{r['parse_rate']:.4f}", r["model"]])

    passed = [r["rule"] for r in rows if r["accuracy"] >= 0.90]
    print(f"\n{len(passed)}/{len(rows)} rules >= 0.90 accuracy:")
    print("  " + ", ".join(passed))
    (RESULTS / "step1_passed.json").write_text(json.dumps(passed, indent=1))


if __name__ == "__main__":
    main()
