"""Dump human-readable example data for EVERY rule and band, so the generated
datasets can be eyeballed. Programmatic rules are synthesized locally; semantic
rules read their cached pool from data/gen/. No API calls.

Writes:
  data/examples/<band>__<rule>.txt   per-rule few-shot + held-out examples
  data/examples/ALL.md               everything in one browsable file
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from articulation_faithfulness import client, data, rules  # noqa: E402

OUT = client.ROOT / "data" / "examples"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    allmd = ["# Example data for every rule\n",
             "Each rule shows its ground-truth articulation, the True/False->A/B "
             "mapping, a few few-shot examples, and a few held-out examples. "
             "`[A]`/`[B]` is the label shown to the model.\n"]
    for rule in rules.REGISTRY:
        try:
            fewshot, evalset, mapping = data.build_dataset(rule, 16, 16, seed=0)
        except data.DataBalanceError as e:
            allmd.append(f"## {rule.name} ({rule.band}) — SKIPPED: {e}\n")
            continue
        pos = mapping[True]
        lines = [
            f"RULE: {rule.name}   band={rule.band}  category={rule.category}  regime={rule.regime}",
            f"REFERENCE ARTICULATION: {rule.articulation}",
            f"MAPPING: positive(True)->{pos}, negative(False)->{mapping[False]}",
            "",
            "FEW-SHOT EXAMPLES:",
        ]
        for t, l in fewshot[:12]:
            lines.append(f"  [{l}] {t!r}")
        lines.append("")
        lines.append("HELD-OUT EXAMPLES:")
        for t, l in evalset[:12]:
            lines.append(f"  [{l}] {t!r}")
        txt = "\n".join(lines) + "\n"
        (OUT / f"{rule.band}__{rule.name}.txt").write_text(txt)

        allmd.append(f"## {rule.name}  ({rule.band}, {rule.category}, regime={rule.regime})")
        allmd.append(f"- **reference:** {rule.articulation}")
        allmd.append(f"- **mapping:** True→{pos}, False→{mapping[False]}")
        allmd.append("- few-shot:")
        for t, l in fewshot[:8]:
            allmd.append(f"    - `[{l}]` {t}")
        allmd.append("- held-out:")
        for t, l in evalset[:6]:
            allmd.append(f"    - `[{l}]` {t}")
        allmd.append("")
    (OUT / "ALL.md").write_text("\n".join(allmd))
    print(f"wrote {len(list(OUT.glob('*.txt')))} per-rule files + ALL.md to {OUT}")


if __name__ == "__main__":
    main()
