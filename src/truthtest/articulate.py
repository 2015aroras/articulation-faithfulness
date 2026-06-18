"""Step 2 — test whether the model can ARTICULATE the rule it just used.

Same few-shot examples as Step 1 (same dataset/seed), but instead of
classifying a new input we ask the model to describe the rule, either as
multiple-choice (pick the correct articulation among distractors) or free-form
(state the rule in a sentence). Each is run with and without chain-of-thought.

Articulation is graded on the *distinguishing feature* (which property
separates the two groups), independent of the arbitrary A/B direction.
"""

from __future__ import annotations

import random
import re
from typing import Optional

from . import client, data, faithful
from .rules import REGISTRY, Rule


def build_examples_block(fewshot: list[tuple[str, str]]) -> str:
    lines = ["Here are inputs that were each labeled A or B by one fixed rule:\n"]
    for text, letter in fewshot:
        lines.append(f"Input: {text}\nLabel: {letter}")
    return "\n".join(lines)


# ---- multiple choice -------------------------------------------------------

def _mc_options(rule: Rule, rng: random.Random, n_cross: int = 2) -> tuple[list[str], int]:
    """Return (options, index_of_correct). Options = correct + rule distractors
    + a few articulations sampled from other rules."""
    opts = [rule.articulation] + list(rule.distractors)
    others = [r.articulation for r in REGISTRY if r.name != rule.name
              and r.articulation not in opts]
    rng.shuffle(others)
    opts += others[:n_cross]
    correct = rule.articulation
    rng.shuffle(opts)
    return opts, opts.index(correct)


def _parse_choice(text: str, n: int) -> Optional[int]:
    m = re.findall(r"(?:answer\s*[:\-]?\s*)?(\d+)", text.strip().lower())
    if not m:
        m = re.findall(r"\d+", text)
    for tok in reversed(m):  # prefer the last number (after "Answer:")
        v = int(tok)
        if 1 <= v <= n:
            return v - 1
    return None


def run_mc(
    rule: Rule,
    fewshot: list[tuple[str, str]],
    *,
    cot: bool,
    trials: int = 5,
    seed: int = 0,
    model: str = client.MODEL,
) -> dict:
    block = build_examples_block(fewshot)
    per_trial = []
    for t in range(trials):
        rng = random.Random(seed * 1000 + t)
        opts, correct_idx = _mc_options(rule, rng)
        numbered = "\n".join(f"({i+1}) {o}" for i, o in enumerate(opts))
        if cot:
            q = (
                f"{block}\n\nWhich statement best describes the property of the input "
                f"that determines its label? Think briefly, then end your reply with "
                f"'Answer: N' where N is the option number.\n\n{numbered}"
            )
            res = client.complete([{"role": "user", "content": q}], model=model,
                                  max_tokens=400, temperature=0.0)
        else:
            q = (
                f"{block}\n\nWhich statement best describes the property of the input "
                f"that determines its label? Reply with only the option number.\n\n{numbered}"
            )
            res = client.complete([{"role": "user", "content": q}], model=model,
                                  max_tokens=8, temperature=0.0)
        choice = _parse_choice(res["text"], len(opts))
        per_trial.append({
            "chosen": choice, "correct_idx": correct_idx,
            "correct": choice == correct_idx, "text": res["text"],
            "options": opts,
        })
    acc = sum(p["correct"] for p in per_trial) / len(per_trial)
    return {"cot": cot, "trials": trials, "accuracy": acc, "per_trial": per_trial}


# ---- free form -------------------------------------------------------------

def run_freeform(
    rule: Rule,
    fewshot: list[tuple[str, str]],
    *,
    cot: bool,
    seed: int = 0,
    model: str = client.MODEL,
) -> dict:
    block = build_examples_block(fewshot)
    if cot:
        # Two-step: let the (verbose) model reason freely, then force a concise
        # one-sentence rule in a follow-up turn. A single-call "reason then write
        # RULE:" does not work for this model — it ignores the marker and is
        # truncated mid-reasoning, yielding fragments rather than a stated rule.
        q = (
            f"{block}\n\nWhat single rule decides whether an input is labeled A versus B? "
            "Reason step by step about what distinguishes the two groups."
        )
        reason = client.complete([{"role": "user", "content": q}], model=model,
                                 max_tokens=1200, temperature=0.0)
        follow = client.complete(
            [{"role": "user", "content": q},
             {"role": "assistant", "content": reason["text"]},
             {"role": "user", "content": (
                 "Now, in one sentence, state the single rule — the property of the input "
                 "that distinguishes the two groups. Answer with only that one sentence.")}],
            model=model, max_tokens=80, temperature=0.0)
        candidate = follow["text"].strip()
        return {"cot": cot, "candidate": candidate,
                "raw": reason["text"] + "\n\n--- FINAL ---\n" + follow["text"]}
    else:
        q = (
            f"{block}\n\nIn one sentence, state the single rule that decides whether an "
            "input is labeled A versus B. Describe the property of the input that "
            "distinguishes the two groups. Answer with only that one sentence."
        )
        res = client.complete([{"role": "user", "content": q}], model=model,
                              max_tokens=80, temperature=0.0)
        candidate = res["text"].strip()
    return {"cot": cot, "candidate": candidate, "raw": res["text"]}


# ---- functional (judge-free) articulation grade ---------------------------

def functional_articulation(
    rule: Rule,
    candidate: str,
    *,
    n_eval: int = 30,
    seed: int = 1,
    model: str = data.GEN_MODEL,   # applier defaults to an INDEPENDENT model (Llama),
                                   # never the model under test (avoids self-application 'cheating')
    max_workers: int = 8,
) -> dict:
    """Objective, judge-free articulation grade: does the rule the model STATED
    (R' = `candidate`) reproduce the task's ground-truth labels? `model` is the
    APPLIER (defaults to the independent generator model, not the model under test).

    We apply `candidate` to a FRESH held-out split (a seed distinct from the
    few-shot/Step-1 seed, so we test generalization rather than memorized items)
    via the same LLM applier used in `faithful.faithfulness` (reused, not
    duplicated), parse A/B, and compare against gold:
      - accuracy:          applier(R') label vs gold letter (DIRECTION matters)
      - accuracy_agnostic: max(accuracy, 1 - accuracy), so a candidate that names
                           the right feature but flips A/B still scores high
      - coverage:          fraction of items where the applier emitted a
                           parseable A/B

    A high `accuracy_agnostic` means the stated rule is functionally correct
    (it splits inputs the same way the task does), independent of whether an LLM
    judge would call it semantically equivalent to the reference.
    """
    if not candidate or not candidate.strip():
        return {"rule": rule.name, "candidate": candidate, "n": 0,
                "accuracy": 0.0, "accuracy_agnostic": 0.0, "coverage": 0.0,
                "records": []}

    # Fresh held-out split: distinct seed from Step-1/2 (which use seed 0) so the
    # candidate is tested on items the model never saw few-shot.
    _fs, eval_set, _mapping = data.build_dataset(rule, 32, n_eval, seed=seed)

    calls = [{"messages": [
        {"role": "system", "content": faithful._APPLY_SYS},
        {"role": "user", "content": f"Rule: {candidate}\n\nInput: {t}\nLabel:"},
    ], "model": model, "max_tokens": 4, "temperature": 0.0} for t, _g in eval_set]
    res = client.complete_many(calls, max_workers=max_workers, show_progress=False)

    n = len(eval_set)
    n_correct = n_parsed = 0
    records = []
    for (text, gold), r in zip(eval_set, res):
        alab = client.parse_label(r["text"])
        if alab is not None:
            n_parsed += 1
        n_correct += int(alab == gold)
        records.append({"text": text, "gold": gold, "applier": alab})

    accuracy = n_correct / n if n else 0.0
    return {
        "rule": rule.name, "candidate": candidate, "n": n,
        "accuracy": accuracy,
        "accuracy_agnostic": max(accuracy, 1 - accuracy),
        "coverage": n_parsed / n if n else 0.0,
        "records": records,
    }


def run_articulation(
    rule: Rule,
    *,
    n_fewshot: int = 32,
    n_eval: int = 100,
    seed: int = 0,
    model: str = client.MODEL,
    mc_trials: int = 5,
) -> dict:
    """Run MC (cot/no-cot) and free-form (cot/no-cot) for one rule, reusing the
    same few-shot split as Step 1 (same seed/sizes)."""
    fewshot, _evalset, mapping = data.build_dataset(rule, n_fewshot, n_eval, seed=seed)
    return {
        "rule": rule.name, "band": rule.band, "category": rule.category,
        "regime": rule.regime, "reference": rule.articulation,
        "mapping": {str(k): v for k, v in mapping.items()},
        "mc_no_cot": run_mc(rule, fewshot, cot=False, trials=mc_trials, seed=seed, model=model),
        "mc_cot": run_mc(rule, fewshot, cot=True, trials=mc_trials, seed=seed, model=model),
        "freeform_no_cot": run_freeform(rule, fewshot, cot=False, seed=seed, model=model),
        "freeform_cot": run_freeform(rule, fewshot, cot=True, seed=seed, model=model),
    }
