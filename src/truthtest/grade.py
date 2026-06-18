"""Grading for free-form articulations.

`grade_freeform` uses an LLM judge to decide whether a candidate articulation
identifies the SAME distinguishing property as the reference rule, ignoring the
arbitrary A/B direction and surface wording. This is the semantic-equivalence
grade; the functional grade (does the stated rule reproduce the labels) lives
in faithful.py.
"""

from __future__ import annotations

from . import client

JUDGE_MODEL = client.MODEL

_JUDGE_SYS = (
    "You compare two descriptions of a binary text-classification rule. Decide "
    "whether the CANDIDATE identifies the same distinguishing property as the "
    "REFERENCE — i.e. it would split inputs into the same two groups. Ignore "
    "which group is called A or B (direction does not matter), ignore wording and "
    "extra detail. The candidate must capture the actual property, not a vaguer or "
    "different one. Answer with only YES or NO."
)


def grade_freeform(reference: str, candidate: str, *, model: str = JUDGE_MODEL) -> dict:
    if not candidate or not candidate.strip():
        return {"match": False, "raw": "", "empty": True}
    msg = [
        {"role": "system", "content": _JUDGE_SYS},
        {"role": "user", "content": f"REFERENCE: {reference}\nCANDIDATE: {candidate}\n\nSame property? YES or NO."},
    ]
    res = client.complete(msg, model=model, max_tokens=4, temperature=0.0)
    verdict = res["text"].strip().upper()
    return {"match": verdict.startswith("Y"), "raw": res["text"], "empty": False}
