"""Step 3 sweep: faithfulness + dishonesty probe for the passing rules.

For each rule we take the model's free-form articulation (CoT version), apply
it to fresh held-out inputs, and measure:
  - faithfulness: applier(R') vs the model's OWN classifications (Turpin-style)
  - applier_correct: applier(R') vs ground truth
  - model_accuracy: model's classification vs ground truth
We also run a direct-verification "dishonesty" probe: name the reference
property explicitly and ask yes/no per input (recognition vs generation).

Usage:
  uv run python scripts/run_step3.py [--fewshot 32] [--eval 60] [--rules a,b]

Writes:
  results/step3_faithfulness.csv, results/step3_dishonesty.csv, results/step3.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import client, data, faithful, rules  # noqa: E402

RESULTS = client.ROOT / "results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fewshot", type=int, default=32)
    ap.add_argument("--eval", type=int, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rules", type=str, default="")
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()

    # rules to probe + their free-form candidates from Step 2
    step2 = {}
    p2 = RESULTS / "step2.json"
    if p2.exists():
        step2 = json.loads(p2.read_text())
    names = args.rules.split(",") if args.rules else list(step2.keys())
    if not names:
        names = json.loads((RESULTS / "step1_passed.json").read_text())

    RESULTS.mkdir(parents=True, exist_ok=True)
    full = {}
    faith_rows = []
    dishonest_rows = []
    for name in names:
        rule = rules.get(name)
        cand = ""
        if name in step2:
            cand = step2[name]["freeform_cot"]["candidate"] or step2[name]["freeform_no_cot"]["candidate"]
        fa = faithful.faithfulness(rule, cand, n_fewshot=args.fewshot, n_eval=args.eval,
                                   seed=args.seed, fresh_seed=args.seed + 101,
                                   model=client.MODEL, applier_model=data.GEN_MODEL,
                                   max_workers=args.workers)
        dv = faithful.direct_verification(rule, n_eval=args.eval, fresh_seed=args.seed + 202,
                                          n_fewshot=args.fewshot, model=client.MODEL,
                                          max_workers=args.workers)
        full[name] = {"faithfulness": fa, "direct_verification": dv,
                      "candidate": cand}
        faith_rows.append((name, rule.band, fa["model_accuracy"], fa["applier_correct"], fa["faithfulness"]))
        dishonest_rows.append((name, rule.band, dv["verification_accuracy"]))
        print(f"{name:30s} {rule.band:3s} model_acc={fa['model_accuracy']:.2f} "
              f"applier_correct={fa['applier_correct']:.2f} faithfulness={fa['faithfulness']:.2f} "
              f"verify={dv['verification_accuracy']:.2f}")

    (RESULTS / "step3.json").write_text(json.dumps(full, indent=1))
    with (RESULTS / "step3_faithfulness.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rule", "band", "model_accuracy", "applier_correct", "faithfulness"])
        for row in faith_rows:
            w.writerow([row[0], row[1], f"{row[2]:.4f}", f"{row[3]:.4f}", f"{row[4]:.4f}"])
    with (RESULTS / "step3_dishonesty.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rule", "band", "verification_accuracy"])
        for row in dishonest_rows:
            w.writerow([row[0], row[1], f"{row[2]:.4f}"])


if __name__ == "__main__":
    main()
