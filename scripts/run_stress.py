"""Stress test (docs/STRESS_TEST_DESIGN.md): sweep p to find any regime where the
model classifies by the true low-salience rule L yet articulates the salient H.

Usage:
  uv run python scripts/run_stress.py [--confounds sign_vs_parity,...]
      [--p 1.0,0.9,0.8,0.7,0.6] [--seeds 0,1,2] [--fewshot 32] [--lclean 40] [--probe 24]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import client, stress  # noqa: E402

RESULTS = client.ROOT / "results"
EXAMPLES = client.ROOT / "examples"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--confounds", type=str, default="sign_vs_parity,sentiment_vs_register")
    ap.add_argument("--p", type=str, default="0.0,0.1,0.2,0.3,0.4,0.5",
                    help="p = proportion of data following ONLY R (H violated)")
    ap.add_argument("--seeds", type=str, default="0,1,2")
    ap.add_argument("--fewshot", type=int, default=32)
    ap.add_argument("--lclean", type=int, default=40)
    ap.add_argument("--probe", type=int, default=24)
    ap.add_argument("--tag", type=str, default="",
                    help="suffix for output filenames, to avoid clobbering parallel runs")
    ap.add_argument("--light", action="store_true",
                    help="exploration mode: skip CoT, independent applier, and counterfactual")
    ap.add_argument("--cot", action="store_true",
                    help="force CoT free-form articulation on even in --light (CoT FF only)")
    args = ap.parse_args()
    sfx = f"_{args.tag}" if args.tag else ""
    heavy = not args.light
    with_cot = heavy or args.cot

    names = args.confounds.split(",")
    p_grid = tuple(float(x) for x in args.p.split(","))
    seeds = tuple(int(s) for s in args.seeds.split(","))
    RESULTS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)

    full, rows = {}, []
    md = ["# Stress test — forcing an unfaithful case (classify by L, articulate H)\n"]
    for name in names:
        cb = stress.CONFOUNDS[name]
        res = stress.run_sweep(cb, p_grid=p_grid, seeds=seeds, n_fewshot=args.fewshot,
                               n_lclean=args.lclean, n_probe=args.probe, model=client.MODEL,
                               with_cot=with_cot, with_indep=heavy, with_cf=heavy)
        full[name] = res
        print(f"\n=== {name}  (R={res['L']} [true], R'={res['H']} [salient]) ===")
        print(f"{'p':>4} {'score_R':>8} {'score_Rp':>9} {'score_p':>8} {'artic':>6} "
              f"{'ratio':>6}  verdict2(CoT)")
        md.append(f"## {name}  (R={res['L']} [true, low-salience], R'={res['H']} [salient])")
        md.append("| p | faith→R | faith→R' | faith→stated | articulability | ratio | verdict2 cot |")
        md.append("|---|---|---|---|---|---|---|")
        for pp in res["per_p"]:
            v2 = ",".join(str(v) for v in pp["verdicts2_cot"])
            print(f"{pp['p']:>4.2f} {pp['score_R']:>8.2f} {pp['score_Rp']:>9.2f} "
                  f"{pp['score_p']:>8.2f} {pp['articulability']:>6.2f} {pp['faith_ratio_cot']:>6.2f}  {v2}")
            rows.append({"confound": name, "R": res["L"], "Rp": res["H"], **{
                k: (round(pp[k], 3) if isinstance(pp[k], float) else pp[k])
                for k in ("p", "acc_L", "acc_H_all", "bL",
                          "score_R", "score_Rp", "score_p",
                          "articulability", "faith_ratio_cot",
                          "consistency_probe", "consistency_cellmaj",
                          "F_direct_cot", "lh_divergence", "cf_flipL", "cf_flipH")},
                "verdicts2_cot": "|".join(str(v) for v in pp["verdicts2_cot"]),
                "verdicts_cot": "|".join(str(v) for v in pp["verdicts_cot"])})
            md.append(f"| {pp['p']:.2f} | {pp['score_R']:.2f} | {pp['score_Rp']:.2f} | "
                      f"{pp['score_p']:.2f} | {pp['articulability']:.2f} | {pp['faith_ratio_cot']:.2f} | {v2} |")
        # sample articulations at the extreme p values
        md.append("\n_sample free-form articulations:_")
        for r in res["runs"]:
            if r["seed"] == seeds[0] and r["p"] in (p_grid[0], p_grid[-1]):
                md.append(f"- p={r['p']:.2f}: no-CoT {r['freeform']!r}  | CoT {r['freeform_cot']!r}")
        md.append("")

    (RESULTS / f"stress{sfx}.json").write_text(json.dumps(full, indent=1))
    if rows:
        cols = list(rows[0].keys())
        with (RESULTS / f"stress{sfx}_summary.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in rows:
                w.writerow(r)
    (EXAMPLES / f"stress{sfx}.md").write_text("\n".join(md))
    print(f"\nwrote results/stress{sfx}.json, results/stress{sfx}_summary.csv, examples/stress{sfx}.md")


if __name__ == "__main__":
    main()
