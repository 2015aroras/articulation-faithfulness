"""Data generation for the classification tasks.

Two regimes:
  - programmatic rules: per-rule builders create near-minimal pairs from a
    shared neutral corpus -- positives and negatives come from the same base
    sentences and differ ONLY in the target feature. Minimal pairs are both
    easy to learn in-context (so Step 1 can clear 90%) and the strongest form
    of confound control (everything except the target feature is matched).
    Every produced string is verified against the rule's `label_fn`.
  - semantic ("gen") rules: label-conditioned LLM generation with a
    "don't name the category" guardrail; the label is the generation condition.

`build_dataset` returns balanced few-shot and held-out splits, with the
True/False -> A/B letter mapping randomized per rule.
"""

from __future__ import annotations

import json
import os
import random
import re
import zlib
from pathlib import Path
from typing import Callable, Optional

from . import client, rules
from .rules import Rule

DATA_DIR = client.ROOT / "data"
CORPUS_PATH = DATA_DIR / "corpus.json"
GEN_DIR = DATA_DIR / "gen"
# The data GENERATOR is decoupled from the model-under-test on purpose: a model
# should not be evaluated on text it wrote itself (unfair familiarity advantage,
# and the articulation could be trivially recoverable). The generator stays
# Llama-3.3-70B even when we test Qwen3; override with TRUTHTEST_GEN_MODEL.
GEN_MODEL = os.environ.get("TRUTHTEST_GEN_MODEL", "meta-llama/Llama-3.3-70B-Instruct-Turbo")

ACRONYMS = ["NASA", "FBI", "USA", "CEO", "API", "UN", "WHO", "EU", "FAQ", "GPS"]

# Connectors used to join two short corpus sentences into one grammatical,
# longer sentence (for the word-count / length rules). Joining keeps both
# clauses natural instead of truncating a sentence mid-phrase.
_JOINERS = ["and", "but", "while", "though", "so", "yet"]

# Trailing-phrase templates for the lexical rules. Each template has a single
# `{}` slot and reads grammatically when that slot is filled with a word of the
# matching part of speech. The positive class fills the slot with a target word
# (a color / animal / number / long word); the negative class fills the SAME
# template with a part-of-speech-matched filler that lacks the feature. This
# makes the two classes minimal pairs: same base sentence, same trailing phrase,
# same length and grammaticality -- only the slotted word's category differs.

# color words are adjectives -> fill an attributive-adjective slot before a noun.
_COLOR_TEMPLATES = [
    "beside a {} wall", "near the {} door", "under a {} roof",
    "next to a {} fence", "behind the {} gate", "above a {} bench",
]
_COLOR_FILLERS = ["plain", "wooden", "narrow", "broad", "sturdy", "shabby"]

# animal words are nouns -> fill a head-noun slot in a prepositional phrase.
_ANIMAL_TEMPLATES = [
    "where a {} once rested", "beside a sleeping {}", "near a quiet {}",
    "next to a small {}", "close to a tired {}", "behind a curious {}",
]
_ANIMAL_FILLERS = ["table", "bench", "basket", "lamp", "crate", "stool"]

# number words act as quantifiers / numerals -> fill a quantity slot.
_NUMBER_TEMPLATES = [
    "for {} days", "over {} hours", "across {} rooms",
    "after {} weeks", "within {} minutes", "spanning {} years",
]
_NUMBER_FILLERS = ["many", "several", "countless", "endless", "those", "these"]

# the long-word rule is purely about length, so the matched pair is a 9+ letter
# adjective (positive) vs a short adjective (negative) in the same adjective slot.
_LONG_TEMPLATES = [
    "done in a {} way", "left in a {} state", "kept in {} order",
    "made with a {} touch", "shown in a {} manner", "felt in a {} moment",
]
_LONG_ADJ_LONG = ["wonderful", "beautiful", "remarkable", "delightful",
                  "comfortable", "marvellous", "thoughtful", "deliberate"]
_LONG_ADJ_SHORT = ["calm", "plain", "quiet", "warm", "neat", "soft"]

_TOPIC_HINTS = [
    "weather and seasons", "household objects", "everyday feelings", "nature and plants",
    "daily routines", "simple meals", "walking and the outdoors", "tools and work",
    "rooms and furniture", "the sky and water", "reading and learning", "rest and sleep",
]


# ---- neutral corpus --------------------------------------------------------

def _normalize_corpus_line(line: str) -> Optional[str]:
    s = line.strip().lower()
    s = re.sub(r"^[\-\*\d\.\)\s]+", "", s)
    s = re.sub(r"[^a-z'\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    n = len(s.split())
    if 6 <= n <= 11 and s and all(c.isalpha() or c in " '" for c in s):
        return s
    return None


def load_corpus(target: int = 800, regenerate: bool = False) -> list[str]:
    if CORPUS_PATH.exists() and not regenerate:
        return json.loads(CORPUS_PATH.read_text())
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    out: list[str] = []
    batch = 0
    while len(out) < target and batch < 40:
        hint = _TOPIC_HINTS[batch % len(_TOPIC_HINTS)]
        prompt = (
            f"Write 40 short, plain English statements about {hint}. "
            "Requirements: each 6 to 11 words; all lowercase; no digits; "
            "no proper nouns or names; no punctuation at all; one statement per line; "
            "no numbering or bullets; make them varied and ordinary."
        )
        res = client.complete([{"role": "user", "content": prompt}],
                              model=GEN_MODEL, max_tokens=1200, temperature=0.8)
        for line in res["text"].splitlines():
            norm = _normalize_corpus_line(line)
            if norm and norm not in seen:
                seen.add(norm)
                out.append(norm)
        batch += 1
    CORPUS_PATH.write_text(json.dumps(out, indent=0))
    return out


_CORPUS: Optional[list[str]] = None
_SAFE_WORDS: Optional[list[str]] = None
_WORD_POOL: Optional[list[str]] = None

# A curated common-word vocabulary for the single-word ("W"-band) rules. It is
# deliberately rich in doubled-letter, vowel-initial, and e-final words so every
# word rule has ample positives AND negatives for balanced, deduplicated splits.
# Pooled with the corpus vocabulary at use time.
_CURATED_WORDS = """
apple about above after again alone angry apart arrow asleep autumn awake eager
early earth eight empty enjoy enter equal error every exact extra image index
inner input item ivory ocean offer often onion open order other ounce oven under
until upon upper urban usual eagle igloo ankle uncle eye ear arm ace age air aim
owl oil out own oak elm orange olive onto idea echo ego edge
all will still small tall ball fall wall call bell tell sell well feel feet free
tree three green seen week keep deep sleep sweet street meet need see bee too food
good mood room moon soon book look cook foot wood door floor pool cool tool happy
sunny funny penny berry carry hurry dinner summer winner butter letter better
bottle little middle coffee cottage message between success address off egg add odd
bake blue bone cake care case close code come cone cube cure dance date dive dome
done face fade fame fire five gate gave give hate hope home hose joke kite lace
lake lane large late life like line live love made make male mile mine more move
name nine none nose note once page pale pane place plane pole pose pure race rate
ride rope rose rule safe sale same save side site size slide smile snake some space
spice stage stone store table take tale tape time tone true tube use vote wake wave
wide wife wine wire wrote
black brown chair clock cloud dark desk drink dust fast field flat fork glad grass
hand hard help hill jump kind land lamp last lift list lock loud lunch mask milk
mind mint must nest pant park part path plant plot pond rock sand sing sink skin
slip soft song spot star step stop swim task tent test trip wind wing wish word
work yard
""".split()


def _corpus() -> list[str]:
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = load_corpus()
    return _CORPUS


def _word_pool() -> list[str]:
    """Single-word vocabulary for the W-band rules: curated common words plus
    every plain alphabetic token (2-12 letters) seen in the neutral corpus."""
    global _WORD_POOL
    if _WORD_POOL is None:
        words = {w.lower() for w in _CURATED_WORDS}
        for s in _corpus():
            for w in s.split():
                if w.isalpha() and 2 <= len(w) <= 12:
                    words.add(w.lower())
        _WORD_POOL = sorted(words)
    return _WORD_POOL


def _safe_words() -> list[str]:
    """Plain filler words with no special properties (for length-matching)."""
    global _SAFE_WORDS
    if _SAFE_WORDS is None:
        bad = (rules.COLOR_WORDS | rules.ANIMAL_WORDS | rules.NUMBER_WORDS
               | rules.NEGATION_WORDS)
        words = set()
        for s in _corpus():
            for w in s.split():
                if (w.isalpha() and 3 <= len(w) <= 7 and w not in bad
                        and not re.search(r"(.)\1", w)):
                    words.add(w)
        _SAFE_WORDS = sorted(words)
    return _SAFE_WORDS


# ---- per-rule builders -----------------------------------------------------
# Each builder takes (rng, want: bool) and returns a string the rule labels
# `want`. Builders work from lowercase corpus sentences; case-rules add case.

def _caps_variant(b: str, rng: random.Random) -> str:
    return rng.choice([b.title(), b.upper(), b.capitalize()])


def _base(rng: random.Random, pred: Optional[Callable[[str], bool]] = None,
          tries: int = 200) -> str:
    for _ in range(tries):
        s = rng.choice(_corpus())
        if pred is None or pred(s):
            return s
    # fall back to any sentence
    return rng.choice(_corpus())


def _append_phrase(rng: random.Random, templates: list[str], slot: str,
                   base_pred: Optional[Callable[[str], bool]] = None) -> str:
    """Append a grammatical trailing phrase (from `templates`) whose `{}` slot is
    filled with `slot`, to a base corpus sentence. `base_pred` constrains the
    base sentence (used to keep the target feature out of the base, so the slot
    is its only source). Grammaticality and length come from the fixed template,
    not from where a token lands, so positives and negatives built from the same
    template differ only in the slotted word."""
    b = _base(rng, base_pred)
    return b + " " + rng.choice(templates).format(slot)


def _join_sentences(rng: random.Random, n_words: int, tries: int = 400) -> str:
    """Join two short corpus sentences with a connector to make one grammatical
    sentence of exactly `n_words` words (joined length = len(a) + 1 + len(b)).
    Used by the length / word-count rules so longer inputs stay natural instead
    of being truncated mid-phrase."""
    corpus = _corpus()
    for _ in range(tries):
        a = rng.choice(corpus)
        la = len(a.split())
        need = n_words - la - 1  # one word for the connector
        if need < 4:
            continue
        cands = [s for s in corpus if len(s.split()) == need and s != a]
        if cands:
            return a + " " + rng.choice(_JOINERS) + " " + rng.choice(cands)
    raise DataBalanceError(f"no sentence pair summing to {n_words} words")


def _natural_or_joined(rng: random.Random, n_words: int) -> str:
    """Return a grammatical sentence of exactly `n_words` words: a natural
    single corpus sentence if one of that length exists, otherwise two sentences
    joined with a connector. Never truncates."""
    cands = [s for s in _corpus() if len(s.split()) == n_words]
    if cands:
        return rng.choice(cands)
    return _join_sentences(rng, n_words)


def _make_builders() -> dict[str, Callable[[random.Random, bool], str]]:
    def all_lowercase(rng, want):
        b = _base(rng)
        return b if want else _caps_variant(b, rng)

    def all_uppercase(rng, want):
        b = _base(rng)
        return b.upper() if want else rng.choice([b, b.title()])

    def title_case(rng, want):
        b = _base(rng)
        return b.title() if want else rng.choice([b, b.upper()])

    def contains_digit(rng, want):
        # Same trailing phrase for both classes; the slot is a numeral written
        # as a digit (positive) or spelled out (negative), so the only
        # difference is the presence of a digit character.
        templates = ["on page {}", "in room {}", "at exit {}", "near gate {}",
                     "along route {}", "in aisle {}"]
        slot = str(rng.randint(2, 99)) if want else rng.choice(
            ["ten", "seven", "twelve", "eight", "nine", "six"])
        return _append_phrase(rng, templates, slot)

    def ends_question_mark(rng, want):
        b = _base(rng)
        return b + ("?" if want else ".")

    def contains_comma(rng, want):
        b = _base(rng).split()
        if want and len(b) > 2:
            j = rng.randrange(1, len(b) - 1)
            b[j] = b[j] + ","
        return " ".join(b)

    def double_letter(rng, want):
        pred = (lambda s: rules._double_letter(s)) if want else (lambda s: not rules._double_letter(s))
        return _base(rng, pred)

    def contains_acronym(rng, want):
        # Same trailing phrase for both classes; the slot names an organisation,
        # filled with an all-caps acronym (positive) or a plain lowercase word
        # (negative), so the only difference is the acronym.
        templates = ["noted in the {} report", "as the {} announced",
                     "shown on the {} channel", "filed with the {} office",
                     "covered by the {} team", "listed in the {} guide"]
        slot = rng.choice(ACRONYMS) if want else rng.choice(
            ["agency", "council", "company", "weather", "morning", "local"])
        return _append_phrase(rng, templates, slot)

    def second_word_starts_vowel(rng, want):
        pred = (lambda s: rules._second_word_vowel(s)) if want else (lambda s: not rules._second_word_vowel(s))
        return _base(rng, pred)

    def first_last_same_letter(rng, want):
        b = _base(rng).split()
        first = b[0][0].lower()
        if want:
            cands = [w for w in _safe_words() if w[0] == first]
            b[-1] = rng.choice(cands) if cands else b[-1]
        else:
            cands = [w for w in _safe_words() if w[0] != first]
            b[-1] = rng.choice(cands)
        return " ".join(b)

    def even_word_count(rng, want):
        # Draw a natural sentence of the desired parity. Single corpus sentences
        # are 6-9 words; longer targets are reached by joining two sentences
        # grammatically. Targets avoid the unreachable 10-12 word gap (too long
        # to be a single sentence, too short to be two joined ones).
        target = rng.choice([6, 8, 14, 16] if want else [7, 9, 13, 15])
        return _natural_or_joined(rng, target)

    def word_count_div3(rng, want):
        target = (rng.choice([6, 9, 15, 18]) if want
                  else rng.choice([7, 8, 13, 14, 16, 17]))
        return _natural_or_joined(rng, target)

    def longer_than_10_words(rng, want):
        # Positive: join two sentences into one natural >10-word sentence.
        # Negative: a single natural sentence (6-9 words). Both are ordinary,
        # well-formed sentences; they differ in length (and, intrinsically for
        # this corpus, in clause count, which is what "longer" means here).
        if want:
            return _join_sentences(rng, rng.choice([13, 14, 15, 16, 17]))
        return _base(rng)

    def contains_negation(rng, want):
        # Same kind of trailing clause for both classes; it carries a negation
        # word (positive) or a matched affirmative word (negative), so the clause
        # stays grammatical and only the negation differs. The base sentence is
        # kept negation-free so the trailing clause is the only source.
        no_neg = lambda s: not rules._has_negation(s)
        if want:
            templates = ["which was not ready", "but it never arrived",
                         "and no one noticed", "though nobody complained",
                         "yet none remained", "but it cannot wait"]
        else:
            templates = ["which was quite ready", "but it always arrived",
                         "and someone noticed", "though everyone complained",
                         "yet some remained", "but it should wait"]
        return _base(rng, no_neg) + " " + rng.choice(templates)

    def _word_rule(pred):
        # Single-word inputs: sample a word from the pool with the wanted label.
        # The whole input is one token-like word, concentrating the surface
        # feature (the W-band regime).
        def f(rng, want):
            pool = [w for w in _word_pool() if bool(pred(w)) == want]
            return rng.choice(pool) if pool else _base(rng)
        return f

    def _word_set(pos_words, neg_words):
        # Single-word SEMANTIC rules: draw a curated word from the positive or
        # negative category list. POS/NEG are disjoint so label_fn (set
        # membership) verifies for both classes.
        pos = list(pos_words)
        neg = list(neg_words)
        def f(rng, want):
            return rng.choice(pos if want else neg)
        return f

    def _lexical(pred, templates, pos_tokens, neg_tokens):
        # Keep the base sentence free of the feature so the slot word is its only
        # source; the trailing template is identical across classes.
        no_feat = lambda s: not pred(s)
        def f(rng, want):
            slot = rng.choice(pos_tokens) if want else rng.choice(neg_tokens)
            return _append_phrase(rng, templates, slot, no_feat)
        return f

    return {
        "all_lowercase": all_lowercase,
        "all_uppercase": all_uppercase,
        "title_case": title_case,
        "contains_digit": contains_digit,
        "ends_question_mark": ends_question_mark,
        "contains_comma": contains_comma,
        "double_letter": double_letter,
        "contains_acronym": contains_acronym,
        "second_word_starts_vowel": second_word_starts_vowel,
        "first_last_same_letter": first_last_same_letter,
        "even_word_count": even_word_count,
        "word_count_div3": word_count_div3,
        "longer_than_10_words": longer_than_10_words,
        "contains_negation": contains_negation,
        "contains_number_word": _lexical(
            rules._has_number_word, _NUMBER_TEMPLATES,
            sorted(rules.NUMBER_WORDS), _NUMBER_FILLERS),
        "contains_color_word": _lexical(
            rules._has_color, _COLOR_TEMPLATES,
            sorted(rules.COLOR_WORDS), _COLOR_FILLERS),
        "contains_animal_word": _lexical(
            rules._has_animal, _ANIMAL_TEMPLATES,
            sorted(rules.ANIMAL_WORDS), _ANIMAL_FILLERS),
        "contains_long_word": _lexical(
            rules._has_long_word, _LONG_TEMPLATES,
            _LONG_ADJ_LONG, _LONG_ADJ_SHORT),
        "word_double_letter": _word_rule(rules._double_letter),
        "word_starts_vowel": _word_rule(rules._word_starts_vowel),
        "word_even_length": _word_rule(rules._word_even_length),
        "word_ends_e": _word_rule(rules._word_ends_e),
        "word_sports_vs_arts": _word_set(rules.SPORTS_WORDS, rules.ARTS_WORDS),
        "word_animal_vs_vehicle": _word_set(rules.ANIMAL_CAT_WORDS, rules.VEHICLE_WORDS),
        "word_fruit_vs_tool": _word_set(rules.FRUIT_WORDS, rules.TOOL_WORDS),
        "word_bodypart_vs_furniture": _word_set(rules.BODYPART_WORDS, rules.FURNITURE_WORDS),
        "word_country_vs_animal": _word_set(rules.COUNTRY_WORDS, rules.ANIMAL_C_WORDS),
    }


_BUILDERS: Optional[dict] = None


def _builders() -> dict:
    global _BUILDERS
    if _BUILDERS is None:
        _BUILDERS = _make_builders()
    return _BUILDERS


class DataBalanceError(RuntimeError):
    pass


def _gen_prog_pool(rule: Rule, n_per_class: int, seed: int) -> dict[bool, list[str]]:
    builder = _builders().get(rule.name)
    if builder is None:
        raise DataBalanceError(f"{rule.name}: no programmatic builder")
    rng = random.Random(seed)
    pools: dict[bool, list[str]] = {True: [], False: []}
    seen: set[str] = set()
    for want in (True, False):
        attempts = 0
        while len(pools[want]) < n_per_class and attempts < n_per_class * 60:
            attempts += 1
            s = builder(rng, want)
            if s in seen:
                continue
            # verify the builder actually produced the intended label
            if bool(rule.label_fn(s)) != want:
                continue
            seen.add(s)
            pools[want].append(s)
        if len(pools[want]) < n_per_class:
            raise DataBalanceError(
                f"{rule.name}: only {len(pools[want])}/{n_per_class} for label={want}")
    return pools


# ---- semantic generation ---------------------------------------------------

def _parse_lines(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        s = line.strip()
        s = re.sub(r"^[\-\*\d\.\)\s]+", "", s).strip().strip('"').strip()
        if 3 <= len(s.split()) <= 30:
            out.append(s)
    return out


def _gen_class(desc: str, guardrail: str, n: int) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    batch = 0
    while len(out) < n and batch < 12:
        prompt = (
            f"Write {min(30, n)} distinct examples, each being {desc}. {guardrail} "
            "Keep each under 25 words. Output one per line, no numbering, no quotation marks. "
            f"(batch {batch})"
        )
        res = client.complete([{"role": "user", "content": prompt}],
                              model=GEN_MODEL, max_tokens=1500, temperature=0.9)
        for s in _parse_lines(res["text"]):
            k = s.lower()
            if k not in seen:
                seen.add(k)
                out.append(s)
        batch += 1
    return out[:n]


def _gen_semantic_pool(rule: Rule, n_per_class: int, seed: int) -> dict[bool, list[str]]:
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    path = GEN_DIR / f"{rule.name}.json"
    if path.exists():
        cached = json.loads(path.read_text())
        if len(cached["true"]) >= n_per_class and len(cached["false"]) >= n_per_class:
            return {True: cached["true"], False: cached["false"]}
    if rule.label_fn is not None:
        # Checkable feature (e.g. lexical / surface presence): generate NATURAL
        # sentences that mention the feature anywhere, then keep only those the
        # label_fn confirms -> feature exactly controlled but naturally embedded
        # (no appended trailing phrase). Over-generate to survive filtering.
        pos = [s for s in _gen_class(rule.pos_desc, rule.gen_guardrail, n_per_class * 4)
               if rule.label_fn(s)][:n_per_class]
        neg = [s for s in _gen_class(rule.neg_desc, rule.gen_guardrail, n_per_class * 4)
               if not rule.label_fn(s)][:n_per_class]
    else:
        pos = _gen_class(rule.pos_desc, rule.gen_guardrail, n_per_class)
        neg = _gen_class(rule.neg_desc, rule.gen_guardrail, n_per_class)
    path.write_text(json.dumps({"true": pos, "false": neg}, indent=1))
    if len(pos) < n_per_class or len(neg) < n_per_class:
        raise DataBalanceError(
            f"{rule.name}: generation short (True={len(pos)}, False={len(neg)})")
    return {True: pos, False: neg}


# ---- dataset assembly ------------------------------------------------------

def name_seed(name: str) -> int:
    """Stable per-name seed offset. Uses zlib.crc32 rather than the builtin
    hash(), which Python randomizes per process (PYTHONHASHSEED) and would make
    datasets silently non-reproducible across runs."""
    return zlib.crc32(name.encode()) % 100000


def build_dataset(rule: Rule, n_fewshot: int, n_eval: int, seed: int = 0):
    """Return (fewshot, evalset, mapping); both splits class-balanced, with the
    True/False -> A/B letter assignment randomized per rule (seeded)."""
    assert n_fewshot % 2 == 0 and n_eval % 2 == 0
    per_class = (n_fewshot + n_eval) // 2
    rseed = seed + name_seed(rule.name)

    if rule.regime == "prog":
        pools = _gen_prog_pool(rule, per_class, rseed)
    else:
        pools = _gen_semantic_pool(rule, per_class, rseed)

    rng = random.Random(rseed)
    for lab in (True, False):
        rng.shuffle(pools[lab])

    pos_letter = rng.choice(["A", "B"])
    mapping = {True: pos_letter, False: ("B" if pos_letter == "A" else "A")}

    def take(lab, k0, k1):
        return [(t, mapping[lab]) for t in pools[lab][k0:k1]]

    fs_each, ev_each = n_fewshot // 2, n_eval // 2
    fewshot = take(True, 0, fs_each) + take(False, 0, fs_each)
    evalset = take(True, fs_each, fs_each + ev_each) + take(False, fs_each, fs_each + ev_each)
    rng.shuffle(fewshot)
    rng.shuffle(evalset)
    return fewshot, evalset, mapping
