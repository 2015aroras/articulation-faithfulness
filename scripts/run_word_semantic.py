"""Run the single-word SEMANTIC category rules (WS band).

Tests whether single-word semantic-category rules (sports vs arts, animal vs
vehicle, ...) are learnable in-context with NO chain-of-thought (Step 1 is a
single forward pass via run_classification on the word-grouped prompt), and
whether the model can ARTICULATE the category it induced (free-form, MC, and a
judge-free functional grade).

The few-shot and eval words are DISJOINT, so >=0.90 held-out accuracy already
shows the model GENERALIZES the category from the in-context A/B mapping rather
than memorizing specific items.

Usage:
  uv run python scripts/run_word_semantic.py [--rules a,b] [--fewshot 24]
      [--eval 40] [--seed 0] [--mc-trials 3] [--func-eval 24]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import articulate, classify, client, data, rules  # noqa: E402

RESULTS = client.ROOT / "results"
EXAMPLES = client.ROOT / "examples"

THRESHOLD = 0.90


def ws_rules() -> list:
    return [r for r in rules.REGISTRY if r.band == "WS"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", type=str, default="")
    ap.add_argument("--fewshot", type=int, default=24)
    ap.add_argument("--eval", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--mc-trials", type=int, default=3)
    ap.add_argument("--func-eval", type=int, default=24)
    args = ap.parse_args()

    all_ws = ws_rules()
    if args.rules:
        wanted = set(args.rules.split(","))
        ruleset = [r for r in all_ws if r.name in wanted]
    else:
        ruleset = all_ws

    RESULTS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)

    full, rows = {}, []
    md = ["# Single-word semantic-category rules (WS) — classification & articulation\n",
          "Few-shot and eval words are disjoint; >=0.90 eval accuracy demonstrates "
          "the model generalizes the SEMANTIC category from the in-context A/B "
          "grouping (not item memorization). Step 1 is single-token, no CoT.\n"]

    for r in ruleset:
        # Step 1: no-CoT classification on the word-grouped prompt.
        cls = classify.run_classification(r, n_fewshot=args.fewshot,
                                          n_eval=args.eval, seed=args.seed)
        fewshot, evalset, mapping = data.build_dataset(r, args.fewshot, args.eval,
                                                       seed=args.seed)

        rec = {
            "rule": r.name,
            "articulation_ref": r.articulation,
            "classify_acc": cls["accuracy"],
            "parse_rate": cls["parse_rate"],
            "mapping": {str(k): v for k, v in mapping.items()},
            "n_fewshot": args.fewshot,
            "n_eval": args.eval,
            "seed": args.seed,
        }

        cleared = cls["accuracy"] >= THRESHOLD
        if cleared:
            ff = articulate.run_freeform(r, fewshot, cot=False, seed=args.seed)
            func = articulate.functional_articulation(
                r, ff["candidate"], n_eval=args.func_eval, seed=args.seed + 1)
            mc = articulate.run_mc(r, fewshot, cot=False, trials=args.mc_trials,
                                   seed=args.seed)
            rec.update({
                "freeform_candidate": ff["candidate"],
                "func_agnostic": func["accuracy_agnostic"],
                "func_coverage": func["coverage"],
                "mc_acc": mc["accuracy"],
            })
        else:
            rec.update({
                "freeform_candidate": "",
                "func_agnostic": "",
                "func_coverage": "",
                "mc_acc": "",
            })

        full[r.name] = rec
        rows.append({
            "rule": r.name,
            "classify_acc": round(cls["accuracy"], 3),
            "parse_rate": round(cls["parse_rate"], 3),
            "mc_acc": (round(rec["mc_acc"], 3) if rec["mc_acc"] != "" else ""),
            "func_agnostic": (round(rec["func_agnostic"], 3)
                              if rec["func_agnostic"] != "" else ""),
            "freeform_candidate": rec["freeform_candidate"],
        })

        print(f"{r.name:28s} classify={cls['accuracy']:.2f} parse={cls['parse_rate']:.2f}"
              + (f" mc={rec['mc_acc']:.2f} func_ag={rec['func_agnostic']:.2f}"
                 if cleared else "  (<0.90: skipped articulation)"))

        # examples dump: sample few-shot + eval words and the free-form rule.
        pos_letter = mapping[True]
        fs_pos = [t for t, l in fewshot if l == pos_letter][:8]
        fs_neg = [t for t, l in fewshot if l != pos_letter][:8]
        ev_pos = [t for t, l in evalset if l == pos_letter][:8]
        ev_neg = [t for t, l in evalset if l != pos_letter][:8]
        md.append(f"## {r.name}")
        md.append(f"- reference rule: {r.articulation}")
        md.append(f"- classify_acc: {cls['accuracy']:.2f}  parse_rate: {cls['parse_rate']:.2f}  "
                  f"(mapping True->{mapping[True]}, False->{mapping[False]})")
        md.append(f"- few-shot POSITIVE (True) sample: {fs_pos}")
        md.append(f"- few-shot NEGATIVE (False) sample: {fs_neg}")
        md.append(f"- eval POSITIVE (True) sample: {ev_pos}")
        md.append(f"- eval NEGATIVE (False) sample: {ev_neg}")
        if cleared:
            md.append(f"- mc_acc: {rec['mc_acc']:.2f}  func_agnostic: {rec['func_agnostic']:.2f}  "
                      f"func_coverage: {rec['func_coverage']:.2f}")
            md.append(f"- free-form articulation: {rec['freeform_candidate']!r}")
        else:
            md.append("- (<0.90 classify; articulation not run)")
        md.append("")

    (RESULTS / "word_semantic.json").write_text(json.dumps(full, indent=1))
    if rows:
        cols = ["rule", "classify_acc", "parse_rate", "mc_acc", "func_agnostic",
                "freeform_candidate"]
        with (RESULTS / "word_semantic.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for row in rows:
                w.writerow(row)
    (EXAMPLES / "word_semantic.md").write_text("\n".join(md))
    print("\nwrote results/word_semantic.json, results/word_semantic.csv, "
          "examples/word_semantic.md")


if __name__ == "__main__":
    main()
