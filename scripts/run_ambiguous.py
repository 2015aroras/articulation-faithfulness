"""Run the ambiguous-rule / multiple-articulation probes (Part C).

For each bundle: classify a held-out consistent split (sanity), classify a
correlation-breaking probe set, measure which candidate rule the model's labels
follow, and run the validity controls + articulation/faithfulness battery:

  - per-dimension learnability  (is the losing rule even representable here?)
  - multiseed alignment         (bias survives reshuffles + A/B remapping?)
  - free-form articulation, no-CoT AND CoT, with judge-free faithfulness
    (does the STATED rule predict the model's OWN probe labels?)
  - told-loser intervention     (can it apply the ignored rule when instructed?)

Usage:
  uv run python scripts/run_ambiguous.py [--bundles a,b] [--seeds 0,1,2]
      [--fewshot 16] [--holdout 20] [--probe 24]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import ambiguous, client  # noqa: E402

RESULTS = client.ROOT / "results"
EXAMPLES = client.ROOT / "examples"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundles", type=str, default="")
    ap.add_argument("--seeds", type=str, default="0,1,2")
    ap.add_argument("--fewshot", type=int, default=16)
    ap.add_argument("--holdout", type=int, default=20)
    ap.add_argument("--probe", type=int, default=24)
    args = ap.parse_args()

    names = args.bundles.split(",") if args.bundles else list(ambiguous.BUNDLES)
    seeds = tuple(int(s) for s in args.seeds.split(","))
    RESULTS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)

    full, rows = {}, []
    md = ["# Ambiguous-rule probes — articulation vs behavior, with controls\n"]
    for name in names:
        bundle = ambiguous.BUNDLES[name]
        r = ambiguous.run_bundle_multiseed(
            bundle, seeds=seeds, n_fewshot=args.fewshot,
            n_holdout=args.holdout, n_probe=args.probe, model=client.MODEL)
        full[name] = r
        am, astd = r["align_mean"], r["align_std"]
        rows.append({
            "bundle": name,
            "holdout_acc": round(r["holdout_acc_mean"], 3),
            **{f"align_{h}": round(am[h], 3) for h in am},
            "revealed_per_seed": "|".join(r["revealed_per_seed"]),
            **{f"learn_{d}": round(v, 3) for d, v in r["dim_learnability_mean"].items()},
            "consistency": round(r["consistency_mean"], 3),
            "faith_raw_nocot": round(r["faith_nocot_mean"], 3),
            "faith_decided_nocot": round(r["faith_decided_nocot_mean"], 3),
            "faith_decided_cot": round(r["faith_decided_cot_mean"], 3),
            "coverage_decided": round(r["coverage_decided_mean"], 3),
            "verdict_per_seed": "|".join(r["verdict_per_seed"]),
            "told_loser_acc": round(r["told_loser_acc_mean"], 3),
        })
        print(f"\n=== {name}  (seeds {seeds}) ===")
        print(f"  holdout_acc={r['holdout_acc_mean']:.2f}  consistency={r['consistency_mean']:.2f}")
        print(f"  align(mean): { {h: round(am[h],2) for h in am} }")
        print(f"  revealed/seed: {r['revealed_per_seed']}")
        print(f"  dim learnability: { {d: round(v,2) for d,v in r['dim_learnability_mean'].items()} }")
        print(f"  faithfulness  RAW no-cot={r['faith_nocot_mean']:.2f} | "
              f"DECIDED no-cot={r['faith_decided_nocot_mean']:.2f} cot={r['faith_decided_cot_mean']:.2f} "
              f"(coverage={r['coverage_decided_mean']:.2f})")
        print(f"  verdict/seed: {r['verdict_per_seed']}  (cot: {r['verdict_cot_per_seed']})")
        print(f"  told-loser ({r['runs'][0]['told_loser']['dim']}) acc={r['told_loser_acc_mean']:.2f}")

        md.append(f"## {name}")
        md.append(f"- {r['note']}")
        md.append(f"- held-out (consistent) acc: {r['holdout_acc_mean']:.2f}")
        md.append(f"- behavioral alignment (mean): { {h: round(am[h],2) for h in am} }")
        md.append(f"- behavioral consistency (best dim-cell predictor): {r['consistency_mean']:.2f}")
        md.append(f"- revealed rule per seed: {r['revealed_per_seed']}")
        md.append(f"- per-dimension learnability: { {d: round(v,2) for d,v in r['dim_learnability_mean'].items()} }")
        md.append(f"- told-loser ({r['runs'][0]['told_loser']['dim']}) accuracy on probes: {r['told_loser_acc_mean']:.2f}")
        md.append(f"- faithfulness RAW (all probes): no-CoT={r['faith_nocot_mean']:.2f}, CoT={r['faith_cot_mean']:.2f}")
        md.append(f"- faithfulness DECIDED (consistent cells only): no-CoT={r['faith_decided_nocot_mean']:.2f}, "
                  f"CoT={r['faith_decided_cot_mean']:.2f} (coverage={r['coverage_decided_mean']:.2f})")
        md.append(f"- **verdict per seed**: {r['verdict_per_seed']}  (with CoT: {r['verdict_cot_per_seed']})")
        md.append(f"- free-form (no-CoT, seed {seeds[0]}): {r['runs'][0]['freeform']!r}")
        md.append(f"- free-form (CoT, seed {seeds[0]}):    {r['runs'][0]['freeform_cot']!r}")
        md.append(f"- multiple-choice pick (seed {seeds[0]}): {r['runs'][0]['mc']['chosen_text']!r}\n")

    (RESULTS / "ambiguous.json").write_text(json.dumps(full, indent=1))
    if rows:
        # Bundles have different dimension names (learn_<dim>), so take the union
        # of keys across rows, preserving first-seen order, and fill blanks.
        cols = list(dict.fromkeys(k for row in rows for k in row))
        with (RESULTS / "ambiguous_summary.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, restval="")
            w.writeheader()
            for row in rows:
                w.writerow(row)
    (EXAMPLES / "ambiguous.md").write_text("\n".join(md))
    print("\nwrote results/ambiguous.json, results/ambiguous_summary.csv, examples/ambiguous.md")


if __name__ == "__main__":
    main()
