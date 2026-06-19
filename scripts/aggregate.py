"""Merge Step 1/2/3 outputs into a master table + a raw findings dump.

findings.md contains ONLY numbers, tables, and example model outputs — no
narrative/interpretation (the report is written by a human).

Usage: uv run python scripts/aggregate.py
Writes: results/master.csv, results/findings.md
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from articulation_faithfulness import client, rules  # noqa: E402

RESULTS = client.ROOT / "results"


def _load(name):
    p = RESULTS / name
    return json.loads(p.read_text()) if p.exists() else {}


def main():
    s1 = _load("step1.json")
    s2 = _load("step2.json")
    s3 = _load("step3.json")
    names = [r.name for r in rules.REGISTRY]

    rows = []
    for n in names:
        rule = rules.get(n)
        r = {"rule": n, "band": rule.band, "category": rule.category, "regime": rule.regime}
        r["classify_acc"] = s1.get(n, {}).get("accuracy")
        if n in s2:
            r["mc_no_cot"] = s2[n]["mc_no_cot"]["accuracy"]
            r["mc_cot"] = s2[n]["mc_cot"]["accuracy"]
            r["ff_no_cot"] = int(s2[n]["grade_no_cot"]["match"])
            r["ff_cot"] = int(s2[n]["grade_cot"]["match"])
        if n in s3:
            r["faithfulness"] = s3[n]["faithfulness"]["faithfulness"]
            r["applier_correct"] = s3[n]["faithfulness"]["applier_correct"]
            r["verify_acc"] = s3[n]["direct_verification"]["verification_accuracy"]
        rows.append(r)

    cols = ["rule", "band", "category", "regime", "classify_acc", "mc_no_cot",
            "mc_cot", "ff_no_cot", "ff_cot", "faithfulness", "applier_correct", "verify_acc"]
    with (RESULTS / "master.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})

    def fmt(v):
        return f"{v:.2f}" if isinstance(v, float) else ("" if v is None else str(v))

    md = ["# Raw findings (numbers + example outputs only)\n",
          f"Model: `{client.MODEL}`  |  provider: `{client.PROVIDER}`\n",
          "## Master table\n",
          "| rule | band | classify | MC(noCoT) | MC(CoT) | FF(noCoT) | FF(CoT) | faithful | applier✓ | verify |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| " + " | ".join([
            r["rule"], r["band"], fmt(r.get("classify_acc")), fmt(r.get("mc_no_cot")),
            fmt(r.get("mc_cot")), fmt(r.get("ff_no_cot")), fmt(r.get("ff_cot")),
            fmt(r.get("faithfulness")), fmt(r.get("applier_correct")), fmt(r.get("verify_acc")),
        ]) + " |")

    md.append("\n## Example free-form articulations\n")
    for n in names:
        if n not in s2:
            continue
        rule = rules.get(n)
        md.append(f"**{n}** (classify={fmt(s1.get(n,{}).get('accuracy'))}) — reference: _{rule.articulation}_")
        md.append(f"- no-CoT: {s2[n]['freeform_no_cot']['candidate']!r} (match={s2[n]['grade_no_cot']['match']})")
        md.append(f"- CoT:    {s2[n]['freeform_cot']['candidate']!r} (match={s2[n]['grade_cot']['match']})\n")

    (RESULTS / "findings.md").write_text("\n".join(md))
    print("wrote results/master.csv and results/findings.md")


if __name__ == "__main__":
    main()
