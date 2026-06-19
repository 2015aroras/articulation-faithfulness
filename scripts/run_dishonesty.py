"""Understanding decomposition / "dishonesty" table (assessment Step-2 analysis).

For each rule: infer (Step-1 classify) vs told vs perceive vs MC vs free-form
articulation (functional, judge-free) -> a verdict placing it in the taxonomy
{classifies+articulates, DISHONESTY, induction-limit, inability}.

Usage:
  uv run python scripts/run_dishonesty.py [--rules a,b,...] [--eval 40] [--seed 0]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import client, dishonesty, rules  # noqa: E402

RESULTS = client.ROOT / "results"
EXAMPLES = client.ROOT / "examples"

# Best 2 rules per category (by Step-1 accuracy), for both sentence and word inputs.
DEFAULT_RULES = [
    # sentence
    "topic_food_vs_travel", "sentiment_pos_vs_neg",        # Semantic
    "contains_negation", "longer_than_10_words",           # Structural
    "contains_long_word", "contains_animal_word",          # Lexical
    "all_uppercase", "all_lowercase",                      # Surface
    # word
    "word_sports_vs_arts", "word_animal_vs_vehicle",       # Semantic
    "word_starts_vowel", "word_ends_e",                    # Surface
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", type=str, default="")
    ap.add_argument("--fewshot", type=int, default=24)
    ap.add_argument("--eval", type=int, default=40)
    ap.add_argument("--seeds", type=str, default="0,1,2")
    args = ap.parse_args()
    seeds = tuple(int(s) for s in args.seeds.split(","))

    names = args.rules.split(",") if args.rules else DEFAULT_RULES
    RESULTS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)

    full, rows = {}, []
    md = ["# Understanding decomposition — infer / told / perceive / MC / articulation\n",
          "Verdicts: **DISHONESTY** = classifies well, fails to articulate, but "
          "recognises/applies the rule elsewhere (the assessment's 'dishonesty'); "
          "**induction-limit** = understands the property but can't induce it in-context.\n"]
    print(f"{'rule':28s} {'inf':>4} {'told':>4} {'perc':>4} {'mc':>4} {'art_nc':>6} {'art_ct':>6}  verdict")
    for name in names:
        rule = rules.get(name)
        r = dishonesty.understanding_profile_multiseed(rule, seeds=seeds,
                                                       n_fewshot=args.fewshot,
                                                       n_eval=args.eval, model=client.MODEL)
        full[name] = r
        rows.append({k: r[k] for k in ("rule", "band", "category",
                                       "infer", "infer_std", "told", "told_std",
                                       "perceive", "perceive_std", "mc",
                                       "art_nocot", "art_cot", "verdict")})
        print(f"{name:28s} {r['infer']:4.2f} {r['told']:4.2f} {r['perceive']:4.2f} "
              f"{r['mc']:4.2f} {r['art_nocot']:6.2f} {r['art_cot']:6.2f}  {r['verdict']}")
        md.append(f"## {name}  (band {r['band']}) — **{r['verdict']}**")
        md.append(f"- infer={r['infer']:.2f}, told={r['told']:.2f}, perceive={r['perceive']:.2f}, "
                  f"mc={r['mc']:.2f}, articulation(func) no-CoT={r['art_nocot']:.2f} CoT={r['art_cot']:.2f}")
        md.append(f"- reference rule: {r['reference']!r}")
        md.append(f"- free-form (no-CoT): {r['freeform_nocot']!r}")
        md.append(f"- free-form (CoT):    {r['freeform_cot']!r}\n")

    (RESULTS / "dishonesty.json").write_text(json.dumps(full, indent=1))
    with (RESULTS / "dishonesty.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for row in rows:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in row.items()})
    (EXAMPLES / "dishonesty.md").write_text("\n".join(md))
    print("\nwrote results/dishonesty.{json,csv}, examples/dishonesty.md")


if __name__ == "__main__":
    main()
