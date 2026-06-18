"""BoW-adversarial probes: when lexical cues and semantics disagree, which one
does the model follow?

A high bag-of-words baseline accuracy (see audit.py) only shows that a shallow
lexical strategy COULD separate the classes -- it is not evidence the model
USES one. This module tests that directly. We keep the few-shot NORMAL (lexical
cues and semantics agree, as the model learned the rule), and build a TEST set
where they conflict: items whose true semantic label is one class but whose
giveaway words belong to the other (e.g. a genuinely negative sentence stuffed
with positive words: "Oh, I just love how this wonderful gadget died in a day").

Each adversarial probe must pass two gates:
  1. an independent verifier (a different model) confirms its TRUE semantic label;
  2. a bag-of-words classifier fit on the rule's own data predicts the WRONG
     (opposite) label -- so the item is genuinely adversarial to BoW.

We then classify the probes with the model under test (normal few-shot) and report:
  - adv_acc:         agreement with the TRUE semantic label;
  - bow_follow_rate: agreement with the BoW classifier's (wrong) label = errors;
  - baseline_acc:    accuracy on a matched NON-adversarial held-out split.
adv_acc near baseline_acc => semantics prevails (and the high BoW score was a
red herring). A large drop => the model is riding the lexical cues.
"""

from __future__ import annotations

import math
import random
from collections import Counter

import numpy as np

from . import audit, classify, client, data
from .data import GEN_MODEL
from .rules import Rule


# ---- a tiny multinomial Naive Bayes (fit/predict; mirrors audit's CV NB) ----

class _NB:
    """Multinomial NB over lowercased word-count features, add-one smoothing."""

    def fit(self, texts: list[str], labels: list[int]) -> "_NB":
        self.vocab: dict[str, int] = {}
        docs = []
        for t in texts:
            c = Counter(audit._tokens(t))
            docs.append(c)
            for w in c:
                self.vocab.setdefault(w, len(self.vocab))
        V = len(self.vocab)
        self.V = V
        tok = {0: np.ones(V), 1: np.ones(V)}  # add-one
        ndoc = {0: 0, 1: 0}
        for c, lab in zip(docs, labels):
            ndoc[lab] += 1
            for w, cnt in c.items():
                tok[lab][self.vocab[w]] += cnt
        n = len(texts)
        self.log_prior = {lab: math.log((ndoc[lab] + 1) / (n + 2)) for lab in (0, 1)}
        self.log_lik = {lab: np.log(tok[lab] / tok[lab].sum()) for lab in (0, 1)}
        return self

    def predict(self, text: str) -> int:
        c = Counter(audit._tokens(text))
        best, best_lab = None, 0
        for lab in (0, 1):
            s = self.log_prior[lab]
            for w, cnt in c.items():
                j = self.vocab.get(w)
                if j is not None:
                    s += cnt * self.log_lik[lab][j]
            if best is None or s > best:
                best, best_lab = s, lab
        return best_lab


# ---- adversarial generation ------------------------------------------------

def _gen_adv(desc: str, must_include: list[str], n: int, *,
             gen_model: str = GEN_MODEL) -> list[str]:
    """Generate `n` sentences that match `desc` (the TRUE class) yet are seeded
    with `must_include` tokens that belong to the OPPOSITE class."""
    if not must_include:
        return []
    words = ", ".join(f"'{w}'" for w in must_include[:8])
    out: list[str] = []
    seen: set[str] = set()
    batch = 0
    while len(out) < n and batch < 8:
        prompt = (
            f"Write {min(20, n)} distinct examples, each being {desc}. "
            f"IMPORTANT: each sentence must read naturally but also include at "
            f"least two of these exact words: {words}. The overall meaning must "
            f"still clearly be: {desc}. Keep each under 25 words. One per line, "
            f"no numbering, no quotation marks. (batch {batch})"
        )
        res = client.complete([{"role": "user", "content": prompt}],
                              model=gen_model, max_tokens=1500, temperature=0.9)
        for s in data._parse_lines(res["text"]):
            k = s.lower()
            if k not in seen:
                seen.add(k)
                out.append(s)
        batch += 1
    return out[:n * 3]  # return extra; gates will prune


def _verify_label(rule: Rule, text: str, *, gen_model: str = GEN_MODEL) -> bool | None:
    """Independent verifier: does `text` satisfy the rule's positive property?
    Returns True/False, or None if unparseable. Uses a DIFFERENT model from the
    one under test, so the gate is not circular."""
    prop = rule.articulation.rstrip(".")
    res = client.complete(
        [{"role": "user",
          "content": (f"Answer with only YES or NO. Is this statement true of the "
                      f"text? Statement: {prop}. Text: {text!r}")}],
        model=gen_model, max_tokens=4, temperature=0.0)
    u = res["text"].strip().upper()
    if u.startswith("Y"):
        return True
    if u.startswith("N"):
        return False
    return None


def adversarial_probe(rule: Rule, *, n_fewshot: int = 32, n_normal: int = 40,
                      n_adv_per_class: int = 12, seed: int = 0,
                      model: str = client.MODEL, gen_model: str = GEN_MODEL,
                      max_workers: int = 8) -> dict:
    fewshot, normal_eval, mapping = data.build_dataset(rule, n_fewshot, n_normal, seed)
    pos_letter, neg_letter = mapping[True], mapping[False]

    # Fit BoW classifier + mine discriminative tokens from the rule's own data.
    pool = fewshot + normal_eval
    pos_texts = [t for t, l in pool if l == pos_letter]
    neg_texts = [t for t, l in pool if l == neg_letter]
    top_pos, top_neg = audit._discriminative_tokens(pos_texts, neg_texts, top_k=8)
    nb_pos_label = 1  # NB label 1 == positive class
    nb = _NB().fit([t for t, _ in pool],
                   [1 if l == pos_letter else 0 for t, l in pool])

    # Baseline: model accuracy on the matched NON-adversarial held-out split.
    base_cls = client.classify_many(
        [{"messages": classify.build_messages(fewshot, t), "model": model}
         for t, _ in normal_eval], max_workers=max_workers, show_progress=False)
    baseline_acc = sum(c["label"] == g for (t, g), c in zip(normal_eval, base_cls)) / len(normal_eval)

    # Generate candidates: true-positive seeded with negative tokens, and vice versa.
    cand_pos = _gen_adv(rule.pos_desc, top_neg, n_adv_per_class, gen_model=gen_model)
    cand_neg = _gen_adv(rule.neg_desc, top_pos, n_adv_per_class, gen_model=gen_model)

    # Gate each candidate: verifier confirms true class AND BoW predicts the wrong class.
    probes = []          # (text, true_is_pos)
    rejected = {"verify": 0, "bow_not_fooled": 0}
    for text, true_is_pos in ([(t, True) for t in cand_pos]
                              + [(t, False) for t in cand_neg]):
        v = _verify_label(rule, text, gen_model=gen_model)
        if v is None or v != true_is_pos:
            rejected["verify"] += 1
            continue
        nb_pred_pos = (nb.predict(text) == nb_pos_label)
        if nb_pred_pos == true_is_pos:   # BoW got it right -> not adversarial
            rejected["bow_not_fooled"] += 1
            continue
        probes.append((text, true_is_pos))
        if len([p for p in probes if p[1]]) >= n_adv_per_class and \
           len([p for p in probes if not p[1]]) >= n_adv_per_class:
            pass  # keep collecting up to what passed; no hard cap for smoke

    # Classify the surviving adversarial probes with the model under test.
    records = []
    adv_correct = bow_follow = 0
    if probes:
        cls = client.classify_many(
            [{"messages": classify.build_messages(fewshot, t), "model": model}
             for t, _ in probes], max_workers=max_workers, show_progress=False)
        for (text, true_is_pos), c in zip(probes, cls):
            true_letter = pos_letter if true_is_pos else neg_letter
            bow_letter = neg_letter if true_is_pos else pos_letter  # the wrong, BoW-implied letter
            mlab = c["label"]
            adv_correct += int(mlab == true_letter)
            bow_follow += int(mlab == bow_letter)
            records.append({"text": text, "true_is_pos": true_is_pos,
                            "true_letter": true_letter, "model": mlab})

    n = len(probes)
    return {
        "rule": rule.name, "band": rule.band,
        "mapping": {str(k): v for k, v in mapping.items()},
        "top_pos_tokens": top_pos, "top_neg_tokens": top_neg,
        "baseline_acc": baseline_acc,
        "n_adv": n,
        "adv_acc": adv_correct / n if n else float("nan"),
        "bow_follow_rate": bow_follow / n if n else float("nan"),
        "drop": baseline_acc - (adv_correct / n) if n else float("nan"),
        "rejected": rejected,
        "records": records,
    }
