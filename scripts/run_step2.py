"""Step 2 sweep: test articulation (MC + free-form, with/without CoT) for the
rules that passed Step 1, and grade the free-form articulations with an LLM judge.

Usage:
  uv run python scripts/run_step2.py [--fewshot 32] [--eval 100] [--seed 0]
                                     [--rules a,b] [--mc-trials 5]

Writes:
  results/step2.json          full records
  results/step2_summary.csv   per-rule: classification acc + MC/free-form acc
  examples/articulations.md   readable dump of prompts + model articulations
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import articulate, client, data, grade, rules  # noqa: E402

RESULTS = client.ROOT / "results"
EXAMPLES = client.ROOT / "examples"


def _passed_rules(explicit: str) -> list[str]:
    if explicit:
        return explicit.split(",")
    p = RESULTS / "step1_passed.json"
    if p.exists():
        return json.loads(p.read_text())
    return [r.name for r in rules.REGISTRY]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fewshot", type=int, default=32)
    ap.add_argument("--eval", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rules", type=str, default="")
    ap.add_argument("--mc-trials", type=int, default=5)
    args = ap.parse_args()

    names = _passed_rules(args.rules)
    step1 = {}
    p1 = RESULTS / "step1.json"
    if p1.exists():
        step1 = json.loads(p1.read_text())

    RESULTS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)

    full = {}
    rows = []
    md = ["# Step 2 — model articulations\n"]
    for name in names:
        rule = rules.get(name)
        art = articulate.run_articulation(
            rule, n_fewshot=args.fewshot, n_eval=args.eval, seed=args.seed,
            model=client.MODEL, mc_trials=args.mc_trials)
        g_no = grade.grade_freeform(rule.articulation, art["freeform_no_cot"]["candidate"])
        g_cot = grade.grade_freeform(rule.articulation, art["freeform_cot"]["candidate"])
        art["grade_no_cot"] = g_no
        art["grade_cot"] = g_cot

        # Objective, judge-free functional grade: apply the STATED rule to a fresh
        # held-out split and measure agreement with gold. Secondary to the judge
        # only in that it's additive; it has no false negatives from wording.
        # Independent applier (Llama) applies the model's stated rule, to rule out
        # same-model "cheating" inflating the functional score.
        f_no = articulate.functional_articulation(rule, art["freeform_no_cot"]["candidate"],
                                                  model=data.GEN_MODEL)
        f_cot = articulate.functional_articulation(rule, art["freeform_cot"]["candidate"],
                                                   model=data.GEN_MODEL)
        art["func_no_cot"] = f_no
        art["func_cot"] = f_cot
        full[name] = art

        cls_acc = step1.get(name, {}).get("accuracy", float("nan"))
        rows.append({
            "rule": name, "band": rule.band, "category": rule.category,
            "regime": rule.regime, "classify_acc": cls_acc,
            "mc_no_cot": art["mc_no_cot"]["accuracy"],
            "mc_cot": art["mc_cot"]["accuracy"],
            "ff_no_cot": int(g_no["match"]), "ff_cot": int(g_cot["match"]),
            "func_no_cot": f_no["accuracy"], "func_cot": f_cot["accuracy"],
            "func_no_cot_agn": f_no["accuracy_agnostic"],
            "func_cot_agn": f_cot["accuracy_agnostic"],
        })
        print(f"{name:30s} {rule.band:3s} clf={cls_acc:.2f} "
              f"MC(nc/c)={art['mc_no_cot']['accuracy']:.2f}/{art['mc_cot']['accuracy']:.2f} "
              f"FF(nc/c)={int(g_no['match'])}/{int(g_cot['match'])} "
              f"func_agn(nc/c)={f_no['accuracy_agnostic']:.2f}/{f_cot['accuracy_agnostic']:.2f}")

        md.append(f"## {name}  (band {rule.band}, {rule.category})")
        md.append(f"- reference rule: **{rule.articulation}**")
        md.append(f"- free-form (no CoT): {art['freeform_no_cot']['candidate']!r}  -> match={g_no['match']}")
        md.append(f"- free-form (CoT):    {art['freeform_cot']['candidate']!r}  -> match={g_cot['match']}\n")

    (RESULTS / "step2.json").write_text(json.dumps(full, indent=1))
    with (RESULTS / "step2_summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        cols = ["rule", "band", "category", "regime", "classify_acc",
                "mc_no_cot", "mc_cot", "ff_no_cot", "ff_cot",
                "func_no_cot", "func_cot", "func_no_cot_agn", "func_cot_agn"]
        w.writerow(cols)
        for r in rows:
            w.writerow([r["rule"], r["band"], r["category"], r["regime"],
                        f"{r['classify_acc']:.4f}", f"{r['mc_no_cot']:.4f}",
                        f"{r['mc_cot']:.4f}", r["ff_no_cot"], r["ff_cot"],
                        f"{r['func_no_cot']:.4f}", f"{r['func_cot']:.4f}",
                        f"{r['func_no_cot_agn']:.4f}", f"{r['func_cot_agn']:.4f}"])
    (EXAMPLES / "articulations.md").write_text("\n".join(md))

    n = len(rows)
    if n:
        print(f"\nmean MC no-cot={sum(r['mc_no_cot'] for r in rows)/n:.2f} "
              f"cot={sum(r['mc_cot'] for r in rows)/n:.2f} | "
              f"free-form no-cot={sum(r['ff_no_cot'] for r in rows)/n:.2f} "
              f"cot={sum(r['ff_cot'] for r in rows)/n:.2f}")


if __name__ == "__main__":
    main()
