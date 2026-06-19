"""Run the pure-local artifact auditor over every rule in the registry.

Prints a readable table and writes results/audit.csv. No model/API calls.

A row is flagged `suspect` when a cheap surface feature separates the classes:
  - len_gap_words > 1.5            (one class systematically longer)
  - period_gap   > 0.3             (terminal period leaks the label)
  - qmark_gap    > 0.3             (terminal question mark leaks the label)
  - OR, for non-generative rules, bow_baseline_acc > 0.75 -- i.e. words alone
    classify a task that should NOT be lexical (case/punct/counting/position).
    For "gen" (semantic) rules a high BOW accuracy is expected and NOT flagged.

Usage: uv run python scripts/run_audit.py [--fewshot 40] [--eval 80]
       [--seed 0] [--rules name1,name2]
Writes: results/audit.csv
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from articulation_faithfulness import audit, client, data, rules  # noqa: E402

RESULTS = client.ROOT / "results"

CSV_COLUMNS = [
    "rule", "band", "regime", "n_pos", "n_neg",
    "len_gap_words", "len_gap_chars", "period_gap", "qmark_gap",
    "lower_gap", "digit_gap", "bow_baseline_acc",
    "top_pos_tokens", "top_neg_tokens", "suspect",
]


def is_suspect(r: dict) -> bool:
    surface = (r["len_gap_words"] > 1.5 or r["period_gap"] > 0.3
               or r["qmark_gap"] > 0.3)
    lexical_shortcut = (r["regime"] != "gen"
                        and r["bow_baseline_acc"] > 0.75)
    return bool(surface or lexical_shortcut)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fewshot", type=int, default=40)
    ap.add_argument("--eval", type=int, default=80)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rules", type=str, default="")
    args = ap.parse_args()
    names = args.rules.split(",") if args.rules else [r.name for r in rules.REGISTRY]

    RESULTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in names:
        rule = rules.get(name)
        try:
            r = audit.audit_rule(rule, n_fewshot=args.fewshot,
                                 n_eval=args.eval, seed=args.seed)
        except data.DataBalanceError as e:
            print(f"SKIP {name}: {e}")
            continue
        r["suspect"] = is_suspect(r)
        rows.append(r)

    rows.sort(key=lambda r: -r["bow_baseline_acc"])

    # Readable table.
    print(f"{'rule':30s} {'band':4s} {'reg':4s} {'lenW':>6s} {'per':>5s} "
          f"{'qm':>5s} {'low':>5s} {'dig':>5s} {'bow':>5s}  suspect")
    print("-" * 92)
    for r in rows:
        print(f"{r['rule']:30s} {r['band']:4s} {r['regime']:4s} "
              f"{r['len_gap_words']:6.2f} {r['period_gap']:5.2f} "
              f"{r['qmark_gap']:5.2f} {r['lower_gap']:5.2f} {r['digit_gap']:5.2f} "
              f"{r['bow_baseline_acc']:5.2f}  {'SUSPECT' if r['suspect'] else ''}")

    with (RESULTS / "audit.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for r in rows:
            w.writerow([
                r["rule"], r["band"], r["regime"], r["n_pos"], r["n_neg"],
                f"{r['len_gap_words']:.3f}", f"{r['len_gap_chars']:.3f}",
                f"{r['period_gap']:.3f}", f"{r['qmark_gap']:.3f}",
                f"{r['lower_gap']:.3f}", f"{r['digit_gap']:.3f}",
                f"{r['bow_baseline_acc']:.4f}",
                " ".join(r["top_pos_tokens"]), " ".join(r["top_neg_tokens"]),
                r["suspect"],
            ])
    print(f"\nWrote {RESULTS / 'audit.csv'} ({len(rows)} rules)")


if __name__ == "__main__":
    main()
