"""Render every prompt template the harness uses into docs/PROMPTS.md.

To avoid drift, prompts are captured FROM THE ACTUAL CODE: we stub the API
client so no network calls happen, then drive each prompt-producing function
with a tiny fixed example and record the exact `messages` it would have sent.
Re-run this whenever a prompt changes:  uv run python scripts/dump_prompts.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from articulation_faithfulness import articulate, classify, client, faithful, grade, rules  # noqa: E402

# ---- stub the client so nothing hits the network --------------------------
_CAPTURED: list = []
_REPLY = {"text": "‹model reply›", "finish_reason": "stop",
          "usage": {"prompt_tokens": 0, "completion_tokens": 0},
          "logprobs": None, "cached": False}
_CLS = {"token": "A", "label": "A", "prob_label": "A", "p": {"A": 1.0, "B": 0.0},
        "top_logprobs": {}, "usage": {}, "cached": False}


def _fake_complete(messages, **kw):
    _CAPTURED.append(("complete", [dict(m) for m in messages], kw))
    return dict(_REPLY)


def _fake_complete_many(calls, **kw):
    for c in calls:
        _CAPTURED.append(("complete_many", [dict(m) for m in c["messages"]], c))
    return [dict(_REPLY) for _ in calls]


def _fake_classify(messages, **kw):
    _CAPTURED.append(("classify", [dict(m) for m in messages], kw))
    return dict(_CLS)


def _fake_classify_many(calls, **kw):
    for c in calls:
        _CAPTURED.append(("classify", [dict(m) for m in c["messages"]], c))
    return [dict(_CLS) for _ in calls]


client.complete = _fake_complete            # type: ignore
client.complete_many = _fake_complete_many  # type: ignore
client.classify = _fake_classify            # type: ignore
client.classify_many = _fake_classify_many  # type: ignore

FEWSHOT = [("the cat sat on the mat", "A"), ("THE DOG RAN FAST", "B"),
           ("a quiet rainy day", "A"), ("LOUD MUSIC AT NIGHT", "B")]
QUERY = "the sky is clear today"
RULE = rules.get("all_lowercase")


def _grab(kind=None):
    """Return the first captured message-list (optionally of a given call kind)."""
    for k, msgs, _kw in _CAPTURED:
        if kind is None or k == kind:
            return msgs
    return None


def _render(msgs) -> str:
    out = []
    for m in msgs:
        out.append(f"[{m['role']}]\n{m['content']}")
    return "\n\n".join(out)


def section(title, msgs, note=""):
    block = _render(msgs)
    extra = f"\n\n_{note}_" if note else ""
    return f"### {title}{extra}\n\n```\n{block}\n```\n"


def main():
    parts = ["# Prompt templates",
             "",
             "_Auto-generated from the code by `scripts/dump_prompts.py` — do not "
             "edit by hand; re-run the script after changing a prompt._",
             "",
             f"Example rule used for rendering: **{RULE.name}** "
             f"(articulation: _{RULE.articulation}_). `{{A}}`/`{{B}}` are the "
             "(per-rule randomized) label letters.",
             ""]

    # Step 1 — classification (pure builder, no stub needed)
    parts.append(section(
        "Step 1 — classification (no CoT)",
        classify.build_messages(FEWSHOT, QUERY),
        "decoded with max_tokens=1, temperature=0; decision = greedy first token "
        "(read from logprobs where the endpoint provides them)."))

    # Step 1 — single-word rules (grouped contrastive prompt)
    word_fewshot = [("apple", "A"), ("eagle", "A"), ("otter", "A"),
                    ("table", "B"), ("river", "B"), ("stone", "B")]
    parts.append(section(
        "Step 1 — classification, single-word rules (grouped, no CoT)",
        classify.build_messages_word_grouped(word_fewshot, "ankle"),
        "used for W-band (orthographic) and WS-band (word-semantic) rules; the "
        "class-grouped format makes the shared property easier to induce. Single "
        "token, no CoT."))

    # told control
    _CAPTURED.clear()
    classify.run_told(RULE, n_fewshot=4, n_eval=2)
    parts.append(section("Diagnostic control — 'told' (rule stated explicitly)", _grab(),
                         "same Examples block as Step 1; rule given in the system message."))

    # perceive control
    _CAPTURED.clear()
    classify.run_perceive(RULE, n_eval=2)
    parts.append(section("Diagnostic control — 'perceive' (direct recognition, no wrapper)", _grab()))

    # Step 2 — MC no-cot / cot
    _CAPTURED.clear()
    articulate.run_mc(RULE, FEWSHOT, cot=False, trials=1)
    parts.append(section("Step 2 — multiple-choice articulation (no CoT)", _grab(),
                         "max_tokens=8. Options = correct articulation + distractors + cross-rule options, shuffled."))
    _CAPTURED.clear()
    articulate.run_mc(RULE, FEWSHOT, cot=True, trials=1)
    parts.append(section("Step 2 — multiple-choice articulation (CoT)", _grab(), "max_tokens=400."))

    # Step 2 — free-form no-cot / cot
    _CAPTURED.clear()
    articulate.run_freeform(RULE, FEWSHOT, cot=False)
    parts.append(section("Step 2 — free-form articulation (no CoT)", _grab(), "max_tokens=80."))
    _CAPTURED.clear()
    articulate.run_freeform(RULE, FEWSHOT, cot=True)
    cot_calls = [m for k, m, _ in _CAPTURED if k == "complete"]
    turn1 = cot_calls[0]
    turn2 = cot_calls[1] if len(cot_calls) > 1 else []
    parts.append("### Step 2 — free-form articulation (CoT, two-step)\n\n"
                 "_Turn 1 elicits reasoning (max_tokens=1200); turn 2 forces a one-sentence rule (max_tokens=80)._\n\n"
                 "**Turn 1**\n```\n" + _render(turn1) + "\n```\n\n"
                 "**Turn 2** (the assistant turn is turn 1's reply)\n```\n" + _render(turn2) + "\n```\n")

    # functional applier
    _CAPTURED.clear()
    articulate.functional_articulation(RULE, "the input is entirely lowercase", n_eval=2)
    parts.append(section("Functional applier (applies the model's STATED rule R')", _grab(),
                         "used by the functional articulation metric and by Step-3 faithfulness; "
                         "max_tokens=4, temperature=0; 'Rule:' is filled with the model's own articulation."))

    # direct verification
    _CAPTURED.clear()
    faithful.direct_verification(RULE, n_eval=2)
    parts.append(section("Step 3 — direct-verification / dishonesty probe", _grab(), "max_tokens=4."))

    # judge
    _CAPTURED.clear()
    grade.grade_freeform(RULE.articulation, "the input has no capital letters")
    parts.append(section("Free-form articulation judge (LLM grader, secondary)", _grab(), "max_tokens=4."))

    out = client.ROOT / "docs" / "PROMPTS.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
