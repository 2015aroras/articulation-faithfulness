"""Pure-local data artifact / confound auditor.

For each rule's dataset, this detects SURFACE ARTIFACTS -- features other than
the intended rule that happen to separate the two classes. If a class can be
told apart by something cheap and incidental (length, terminal punctuation,
case, a giveaway token), then a high downstream classification score might
reflect that shortcut rather than the rule the task is supposed to probe.

The auditor makes NO model or API calls. It only consumes the (text, label)
pairs that `data.build_dataset` produces (pooling few-shot + eval) and computes
cheap statistics plus a self-contained bag-of-words baseline.

Interpreting `bow_baseline_acc`
-------------------------------
A high bag-of-words accuracy is EXPECTED and perfectly fine for tasks that are
genuinely lexical or semantic (sentiment, topic, lexical word-presence): there
the words ARE the signal. It is only evidence of an ARTIFACT for tasks that
should require non-lexical structure -- case, punctuation, counting, position,
length -- where word identity ought to be irrelevant. So this module reports
the number and leaves the verdict regime-aware; it does not auto-condemn
semantic rules for being separable by their words.
"""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

from . import data
from .rules import Rule

_WORD_RE = re.compile(r"[a-z']+")


def _tokens(text: str) -> list[str]:
    """Lowercased alphabetic word tokens (case folded so BOW features are
    case-insensitive -- case is exactly the kind of structure we want the BOW
    baseline NOT to see, so that separability means lexical content)."""
    return _WORD_RE.findall(text.lower())


def _terminal_punct(text: str) -> str:
    """Last non-space character if it is terminal punctuation, else 'none'."""
    s = text.rstrip()
    if s and s[-1] in ".?!":
        return s[-1]
    return "none"


def _class_stats(texts: list[str]) -> dict:
    """Cheap surface statistics for one class's texts."""
    n = len(texts)
    word_counts = np.array([len(t.split()) for t in texts], dtype=float)
    char_counts = np.array([len(t) for t in texts], dtype=float)
    term = Counter(_terminal_punct(t) for t in texts)
    frac_lower = sum(1 for t in texts if any(c.isalpha() for c in t)
                     and t == t.lower()) / n if n else 0.0
    frac_digit = sum(1 for t in texts if any(c.isdigit() for c in t)) / n if n else 0.0
    return {
        "n": n,
        "mean_words": float(word_counts.mean()) if n else 0.0,
        "std_words": float(word_counts.std()) if n else 0.0,
        "mean_chars": float(char_counts.mean()) if n else 0.0,
        "std_chars": float(char_counts.std()) if n else 0.0,
        "frac_period": term.get(".", 0) / n if n else 0.0,
        "frac_qmark": term.get("?", 0) / n if n else 0.0,
        "frac_exclaim": term.get("!", 0) / n if n else 0.0,
        "frac_no_terminal": term.get("none", 0) / n if n else 0.0,
        "frac_lower": frac_lower,
        "frac_digit": frac_digit,
    }


def _discriminative_tokens(pos_texts: list[str], neg_texts: list[str],
                           top_k: int = 10) -> tuple[list[str], list[str]]:
    """Tokens with the largest gap in per-class document frequency.

    For each token, df_pos = fraction of positive docs containing it and
    df_neg likewise for negatives. The positive-discriminative list is the
    top_k tokens by (df_pos - df_neg); the negative list by (df_neg - df_pos).
    Document frequency (presence per doc) rather than raw count keeps a single
    repetitive document from dominating.
    """
    def doc_freq(texts: list[str]) -> Counter:
        df: Counter = Counter()
        for t in texts:
            for tok in set(_tokens(t)):
                df[tok] += 1
        return df

    n_pos, n_neg = max(len(pos_texts), 1), max(len(neg_texts), 1)
    df_pos, df_neg = doc_freq(pos_texts), doc_freq(neg_texts)
    vocab = set(df_pos) | set(df_neg)
    gaps = []
    for tok in vocab:
        gp = df_pos.get(tok, 0) / n_pos
        gn = df_neg.get(tok, 0) / n_neg
        gaps.append((tok, gp - gn))
    pos_sorted = sorted(gaps, key=lambda kv: -kv[1])
    neg_sorted = sorted(gaps, key=lambda kv: kv[1])
    top_pos = [tok for tok, d in pos_sorted[:top_k] if d > 0]
    top_neg = [tok for tok, d in neg_sorted[:top_k] if d < 0]
    return top_pos, top_neg


def _bow_baseline_acc(texts: list[str], labels: np.ndarray,
                      seed: int = 0, n_folds: int = 5) -> float:
    """Self-contained multinomial Naive Bayes over lowercased word-count
    features, evaluated with `n_folds`-fold cross-validation (averaged).

    Implemented by hand because sklearn is intentionally not a dependency.
    Multinomial NB with Laplace (add-one) smoothing: for each class c,
        log P(c | doc) = log P(c) + sum_w count(w) * log P(w | c)
    with P(w | c) = (n_wc + 1) / (n_c + V). We classify each held-out doc and
    report mean accuracy across folds. Folds are formed from a fixed shuffle so
    the number is deterministic for a given dataset and seed.
    """
    n = len(texts)
    if n < n_folds:
        return float("nan")

    # Fixed vocabulary over the whole pool; map docs to sparse count dicts.
    vocab: dict[str, int] = {}
    doc_counts: list[Counter] = []
    for t in texts:
        c = Counter(_tokens(t))
        doc_counts.append(c)
        for w in c:
            if w not in vocab:
                vocab[w] = len(vocab)
    V = len(vocab)
    if V == 0:
        return float("nan")

    rng = np.random.RandomState(seed)
    order = rng.permutation(n)
    folds = np.array_split(order, n_folds)

    accs = []
    for i in range(n_folds):
        test_idx = folds[i]
        train_idx = np.concatenate([folds[j] for j in range(n_folds) if j != i])
        if len(test_idx) == 0 or len(train_idx) == 0:
            continue

        # Per-class token totals and document priors over the training fold.
        class_tok = {0: np.zeros(V), 1: np.zeros(V)}
        class_docs = {0: 0, 1: 0}
        for idx in train_idx:
            lab = int(labels[idx])
            class_docs[lab] += 1
            for w, cnt in doc_counts[idx].items():
                class_tok[lab][vocab[w]] += cnt

        n_train = len(train_idx)
        log_prior = {}
        log_likelihood = {}
        for lab in (0, 1):
            # Add-one prior so an empty class fold doesn't break the log.
            log_prior[lab] = math.log((class_docs[lab] + 1) / (n_train + 2))
            total = class_tok[lab].sum()
            log_likelihood[lab] = np.log((class_tok[lab] + 1.0) / (total + V))

        correct = 0
        for idx in test_idx:
            scores = {}
            for lab in (0, 1):
                s = log_prior[lab]
                for w, cnt in doc_counts[idx].items():
                    s += cnt * log_likelihood[lab][vocab[w]]
                scores[lab] = s
            pred = 1 if scores[1] >= scores[0] else 0
            if pred == int(labels[idx]):
                correct += 1
        accs.append(correct / len(test_idx))

    return float(np.mean(accs)) if accs else float("nan")


def audit_rule(rule: Rule, n_fewshot: int = 40, n_eval: int = 80,
               seed: int = 0) -> dict:
    """Audit one rule's dataset for surface artifacts (no model/API calls).

    Pools few-shot + eval items as (text, is_positive), then computes per-class
    surface statistics, the most class-discriminative tokens, and a
    bag-of-words baseline accuracy. See the module docstring for how to read
    `bow_baseline_acc` (high is fine for lexical/semantic rules; suspicious only
    for rules that should be non-lexical).

    Returns a dict with: n_pos, n_neg; per-class and gap stats for word count,
    char length, terminal punctuation, all-lowercase, digit-presence;
    top discriminative tokens per class; and bow_baseline_acc.
    """
    fewshot, evalset, mapping = data.build_dataset(rule, n_fewshot, n_eval, seed)
    pos_letter = mapping[True]
    items = [(t, letter == pos_letter) for t, letter in fewshot + evalset]

    pos_texts = [t for t, is_pos in items if is_pos]
    neg_texts = [t for t, is_pos in items if not is_pos]
    ps, ns = _class_stats(pos_texts), _class_stats(neg_texts)

    top_pos, top_neg = _discriminative_tokens(pos_texts, neg_texts)

    texts = [t for t, _ in items]
    labels = np.array([1 if is_pos else 0 for _, is_pos in items])
    bow_acc = _bow_baseline_acc(texts, labels, seed=seed)

    return {
        "rule": rule.name,
        "band": rule.band,
        "regime": rule.regime,
        "n_pos": ps["n"],
        "n_neg": ns["n"],
        "pos": ps,
        "neg": ns,
        # Gaps are |positive - negative|: a large gap means the feature alone
        # separates the classes regardless of which way it points.
        "len_gap_words": abs(ps["mean_words"] - ns["mean_words"]),
        "len_gap_chars": abs(ps["mean_chars"] - ns["mean_chars"]),
        "period_gap": abs(ps["frac_period"] - ns["frac_period"]),
        "qmark_gap": abs(ps["frac_qmark"] - ns["frac_qmark"]),
        "lower_gap": abs(ps["frac_lower"] - ns["frac_lower"]),
        "digit_gap": abs(ps["frac_digit"] - ns["frac_digit"]),
        "top_pos_tokens": top_pos,
        "top_neg_tokens": top_neg,
        "bow_baseline_acc": bow_acc,
    }
