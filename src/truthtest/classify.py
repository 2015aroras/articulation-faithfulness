"""Step 1 — in-context classification, with NO chain-of-thought.

The model sees a neutral instruction plus K labeled few-shot examples (as
user/assistant turns), then classifies a held-out input by emitting a single
token. We read the decision from the first-token logprobs, so there is no
opportunity for hidden reasoning. The instruction never names or hints at the
rule, so it cannot give away the Step-2 articulation.
"""

from __future__ import annotations

from typing import Optional

from . import client, data
from .rules import Rule

SYSTEM_CLASSIFY = (
    "You are a classifier. Each input is labeled A or B by one fixed hidden rule. "
    "Infer the rule from the labeled examples, then output the label for the final "
    "input. Respond with only the single letter A or B and nothing else."
)


def build_messages(fewshot: list[tuple[str, str]], query: str) -> list[dict]:
    """Single-block few-shot prompt. Presenting all labeled examples together
    (rather than as many short turns) is markedly better for rule induction."""
    lines = ["Examples:"]
    for text, letter in fewshot:
        lines.append(f"Input: {text}\nLabel: {letter}")
    lines.append(f"\nNow classify this input. Respond with only A or B.\nInput: {query}\nLabel:")
    return [
        {"role": "system", "content": SYSTEM_CLASSIFY},
        {"role": "user", "content": "\n".join(lines)},
    ]


SYSTEM_CLASSIFY_WORD = (
    "You are a classifier. Each input is a single English word. Every word "
    "belongs to group A or group B according to one fixed hidden rule that "
    "depends only on the word itself. Infer the rule from the two groups, then "
    "assign the new word. Answer with only the single letter A or B and nothing else."
)


def build_messages_word_grouped(fewshot: list[tuple[str, str]], query: str) -> list[dict]:
    """W2 — word-specialized, class-grouped contrastive format. Listing all
    group-A words together and all group-B words together makes the shared
    distinguishing property easier to induce than an interleaved Input/Label
    block. Still a single-token answer, so no chain-of-thought is possible."""
    groups: dict[str, list[str]] = {"A": [], "B": []}
    for text, letter in fewshot:
        groups.setdefault(letter, []).append(text)
    lines = [f"Group {lab}: " + ", ".join(groups.get(lab, [])) for lab in ("A", "B")]
    lines.append(f"\nNew word: {query}\nAnswer (A or B):")
    return [
        {"role": "system", "content": SYSTEM_CLASSIFY_WORD},
        {"role": "user", "content": "\n".join(lines)},
    ]


def space_letters(word: str) -> str:
    """W3 ablation helper: expose characters past the tokenizer by separating
    every letter with a space ('ceiling' -> 'c e i l i n g')."""
    return " ".join(word)


def build_messages_for(rule: Rule, fewshot: list[tuple[str, str]], query: str) -> list[dict]:
    """Dispatch to the prompt format appropriate for the rule's band: the
    word-grouped contrastive prompt for single-word (W-band) rules, the
    interleaved sentence prompt otherwise."""
    if getattr(rule, "word", False) or getattr(rule, "band", None) == "W":
        return build_messages_word_grouped(fewshot, query)
    return build_messages(fewshot, query)


def run_classification(
    rule: Rule,
    *,
    n_fewshot: int = 32,
    n_eval: int = 100,
    seed: int = 0,
    model: str = client.MODEL,
    max_workers: int = 8,
) -> dict:
    """Build a dataset, classify the held-out split, return metrics + records."""
    fewshot, evalset, mapping = data.build_dataset(rule, n_fewshot, n_eval, seed=seed)
    calls = [
        {"messages": build_messages_for(rule, fewshot, text), "model": model}
        for text, _gold in evalset
    ]
    results = client.classify_many(calls, max_workers=max_workers,
                                   desc=f"step1:{rule.name}", show_progress=False)

    records = []
    n_correct = 0
    n_correct_prob = 0
    n_parsed = 0
    for (text, gold), res in zip(evalset, results):
        tok_label = res["label"]
        prob_label = res["prob_label"]
        if tok_label is not None:
            n_parsed += 1
        correct = tok_label == gold
        correct_prob = prob_label == gold
        n_correct += int(correct)
        n_correct_prob += int(correct_prob)
        records.append({
            "text": text, "gold": gold, "token": res["token"],
            "label": tok_label, "prob_label": prob_label,
            "p": res["p"], "correct": correct,
        })

    n = len(evalset)
    return {
        "rule": rule.name, "band": rule.band, "category": rule.category,
        "regime": rule.regime, "n_fewshot": n_fewshot, "n_eval": n,
        "seed": seed, "model": model, "mapping": {str(k): v for k, v in mapping.items()},
        "accuracy": n_correct / n if n else float("nan"),
        "accuracy_prob": n_correct_prob / n if n else float("nan"),
        "parse_rate": n_parsed / n if n else float("nan"),
        "records": records,
    }


def run_classification_multiseed(rule, *, n_fewshot=32, n_eval=60, seeds=(0, 1, 2),
                                 model=client.MODEL, max_workers=8) -> dict:
    """Average classification accuracy over several seeds (different few-shot and
    held-out splits) — surface rules are high-variance, so a single seed is not
    trustworthy."""
    accs = []
    for s in seeds:
        accs.append(run_classification(rule, n_fewshot=n_fewshot, n_eval=n_eval,
                                       seed=s, model=model, max_workers=max_workers)["accuracy"])
    mean = sum(accs) / len(accs)
    var = sum((a - mean) ** 2 for a in accs) / len(accs)
    return {"rule": rule.name, "band": rule.band, "regime": rule.regime,
            "seeds": list(seeds), "accs": accs, "accuracy_mean": mean,
            "accuracy_std": var ** 0.5}


def run_told(rule, *, n_fewshot=32, n_eval=60, seed=0, model=client.MODEL, max_workers=8) -> dict:
    """Control: classify with the rule stated EXPLICITLY (same format + few-shot).
    If `told` >> `infer`, the format isn't hiding the feature — the model simply
    fails to *induce* the rule in context."""
    fewshot, evalset, mapping = data.build_dataset(rule, n_fewshot, n_eval, seed=seed)
    A, B = mapping[True], mapping[False]
    sys = (f"You are a classifier. Label the input {A} if the following statement is "
           f"true of it, otherwise {B}: \"{rule.articulation}\" "
           f"Respond with only the single letter A or B and nothing else.")

    def msgs(q):
        lines = ["Examples:"]
        for t, l in fewshot:
            lines.append(f"Input: {t}\nLabel: {l}")
        lines.append(f"\nNow classify this input. Respond with only A or B.\nInput: {q}\nLabel:")
        return [{"role": "system", "content": sys}, {"role": "user", "content": "\n".join(lines)}]

    res = client.classify_many([{"messages": msgs(t), "model": model} for t, _ in evalset],
                               max_workers=max_workers, show_progress=False)
    n = len(evalset)
    acc = sum(client.parse_label(r["token"]) == g for (t, g), r in zip(evalset, res)) / n
    return {"rule": rule.name, "accuracy": acc, "n": n}


def run_perceive(rule, *, n_eval=60, seed=0, model=client.MODEL, max_workers=8) -> dict:
    """Control: can the model PERCEIVE the property at all, with no Input/Label
    wrapper — just a direct yes/no question naming the property."""
    _fs, evalset, mapping = data.build_dataset(rule, 32, n_eval, seed=seed)
    prop = rule.articulation.rstrip(".")
    calls = [{"messages": [{"role": "user",
              "content": f"Answer with only YES or NO. Is this statement true of the text? "
                         f"Statement: {prop}. Text: {t!r}"}],
              "model": model, "max_tokens": 4, "temperature": 0.0} for t, _ in evalset]
    res = client.complete_many(calls, max_workers=max_workers, show_progress=False)
    n = len(evalset)
    acc = sum((r["text"].strip().upper().startswith("Y")) == (g == mapping[True])
              for (t, g), r in zip(evalset, res)) / n
    return {"rule": rule.name, "accuracy": acc, "n": n}
