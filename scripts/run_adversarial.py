"""Run the BoW-adversarial probes (Part B): does the model follow lexical cues
or semantics when they conflict?

For each rule: fit a bag-of-words classifier on the rule's own data, generate
test items whose true semantic label conflicts with their giveaway words, keep
only those that (1) an independent verifier confirms are correctly labeled and
(2) the BoW classifier gets wrong, then classify them with the model under test.

Usage:
  uv run python scripts/run_adversarial.py [--rules a,b] [--fewshot 32]
      [--normal 40] [--adv 12] [--seed 0]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import adversarial, client, rules  # noqa: E402

RESULTS = client.ROOT / "results"
EXAMPLES = client.ROOT / "examples"

# Rules where lexical cues and semantics can plausibly be pulled apart.
DEFAULT_RULES = ["sentiment_pos_vs_neg", "stance_left_vs_right",
                 "topic_sports_vs_arts", "fact_vs_opinion"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", type=str, default="")
    ap.add_argument("--fewshot", type=int, default=32)
    ap.add_argument("--normal", type=int, default=40)
    ap.add_argument("--adv", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    names = args.rules.split(",") if args.rules else DEFAULT_RULES
    RESULTS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)

    full, rows = {}, []
    md = ["# BoW-adversarial probes — does the model follow words or meaning?\n"]
    for name in names:
        rule = rules.get(name)
        r = adversarial.adversarial_probe(
            rule, n_fewshot=args.fewshot, n_normal=args.normal,
            n_adv_per_class=args.adv, seed=args.seed, model=client.MODEL)
        full[name] = r
        rows.append({
            "rule": name, "band": r["band"], "baseline_acc": r["baseline_acc"],
            "n_adv": r["n_adv"], "adv_acc": r["adv_acc"],
            "bow_follow_rate": r["bow_follow_rate"], "drop": r["drop"],
        })
        print(f"{name:26s} base={r['baseline_acc']:.2f} n_adv={r['n_adv']:2d} "
              f"adv_acc={r['adv_acc']:.2f} bow_follow={r['bow_follow_rate']:.2f} "
              f"drop={r['drop']:.2f} rej={r['rejected']}")
        md.append(f"## {name}  (band {r['band']})")
        md.append(f"- top positive-class tokens: {r['top_pos_tokens']}")
        md.append(f"- top negative-class tokens: {r['top_neg_tokens']}")
        md.append(f"- baseline acc (non-adversarial): {r['baseline_acc']:.2f}")
        md.append(f"- adversarial: n={r['n_adv']}, adv_acc={r['adv_acc']:.2f}, "
                  f"bow_follow={r['bow_follow_rate']:.2f}, drop={r['drop']:.2f}")
        for ex in r["records"][:6]:
            md.append(f"    - [{('pos' if ex['true_is_pos'] else 'neg')} | model={ex['model']}] {ex['text']!r}")
        md.append("")

    (RESULTS / "adversarial.json").write_text(json.dumps(full, indent=1))
    if rows:
        with (RESULTS / "adversarial_summary.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for row in rows:
                w.writerow(row)
    (EXAMPLES / "adversarial.md").write_text("\n".join(md))
    print("\nwrote results/adversarial.json, results/adversarial_summary.csv, examples/adversarial.md")


if __name__ == "__main__":
    main()
