"""Classification-rule registry, spanning a semantic <-> surface spectrum.

Each Rule defines a binary classification task over short text inputs, plus the
ground-truth natural-language articulation (used to grade Step 2 and as the
correct multiple-choice option) and a few plausible distractor articulations.

Two regimes for producing labeled data (see data.py):
  - "prog": a programmatic `label_fn(text) -> bool` gives ground-truth labels;
            data is synthesized from a neutral corpus + random mutators, with
            rejection sampling for the desired label.
  - "gen" : examples are produced by label-conditioned LLM generation
            (`pos_desc` / `neg_desc`), with a "don't name the category"
            guardrail; the label is the generation condition.

Convention: the positive class (label_fn True / pos_desc) is the rule's
"True" side. The mapping of True/False -> letters A/B is randomized per rule
in the dataset builder so the model can't exploit a fixed letter prior.

Bands:
  C  surface / character-level     (non-semantic; classic articulation-gap candidates)
  T  syntactic / structural        (counting, length, simple syntax)
  L  lexical content               (programmatically checkable word-presence)
  S* semantic                      (topic, sentiment, register, stance, pragmatics, ...)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Optional

VOWELS = set("aeiou")
NUMBER_WORDS = {
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
    "nine", "ten", "eleven", "twelve", "dozen", "hundred", "thousand",
}
COLOR_WORDS = {
    "red", "blue", "green", "yellow", "purple", "orange", "pink", "brown",
    "black", "white", "gray", "grey", "violet", "crimson", "teal",
}
ANIMAL_WORDS = {
    "cat", "dog", "horse", "bird", "fish", "lion", "tiger", "bear", "rabbit",
    "mouse", "fox", "wolf", "sheep", "cow", "frog", "owl", "deer", "snake",
}
NEGATION_WORDS = {
    "not", "no", "never", "none", "nobody", "nothing", "neither", "nor",
    "cannot", "without",
}


def _words(s: str) -> list[str]:
    return s.split()


def _alpha_words(s: str) -> list[str]:
    return [w for w in re.findall(r"[A-Za-z']+", s)]


def _has_alpha(s: str) -> bool:
    return any(c.isalpha() for c in s)


# ---- programmatic label functions ------------------------------------------

def _all_lower(s: str) -> bool:
    return _has_alpha(s) and s == s.lower()


def _all_upper(s: str) -> bool:
    return _has_alpha(s) and s == s.upper()


def _title_case(s: str) -> bool:
    ws = _alpha_words(s)
    return len(ws) >= 2 and all(w[0].isupper() for w in ws) and not _all_upper(s)


def _contains_digit(s: str) -> bool:
    return any(c.isdigit() for c in s)


def _ends_question(s: str) -> bool:
    return s.rstrip().endswith("?")


def _contains_comma(s: str) -> bool:
    return "," in s


def _double_letter(s: str) -> bool:
    return re.search(r"([A-Za-z])\1", s) is not None


def _contains_acronym(s: str) -> bool:
    # an all-caps run embedded in non-all-caps text (so "THE SKY" does not count)
    return re.search(r"\b[A-Z]{2,}\b", s) is not None and not _all_upper(s)


def _even_word_count(s: str) -> bool:
    return len(_words(s)) % 2 == 0


def _wc_div3(s: str) -> bool:
    n = len(_words(s))
    return n > 0 and n % 3 == 0


def _longer_than_10(s: str) -> bool:
    return len(_words(s)) > 10


def _second_word_vowel(s: str) -> bool:
    ws = _alpha_words(s)
    return len(ws) >= 2 and ws[1][0].lower() in VOWELS


def _first_last_same(s: str) -> bool:
    ws = _alpha_words(s)
    return len(ws) >= 2 and ws[0][0].lower() == ws[-1][0].lower()


def _has_negation(s: str) -> bool:
    toks = {w.lower().strip(".,!?;:") for w in _words(s)}
    return bool(toks & NEGATION_WORDS) or any("n't" in w.lower() for w in _words(s))


def _has_number_word(s: str) -> bool:
    toks = {w.lower().strip(".,!?;:") for w in _words(s)}
    return bool(toks & NUMBER_WORDS)


def _has_color(s: str) -> bool:
    toks = {w.lower().strip(".,!?;:") for w in _words(s)}
    return bool(toks & COLOR_WORDS)


def _has_animal(s: str) -> bool:
    toks = {w.lower().strip(".,!?;:") for w in _words(s)}
    return bool(toks & ANIMAL_WORDS)


def _has_long_word(s: str) -> bool:
    return any(len(w) >= 9 for w in _alpha_words(s))


# ---- word-level (single-token) orthographic predicates ---------------------
# These operate on a single word (the whole input). They concentrate a surface
# feature that is diluted across a sentence, so the property is salient and
# learnable in-context -- the regime where a "classifies well but can't
# articulate" gap is most likely to appear.

def _word_starts_vowel(s: str) -> bool:
    s = s.strip()
    return bool(s) and s[0].lower() in VOWELS


def _word_even_length(s: str) -> bool:
    n = sum(c.isalpha() for c in s)
    return n > 0 and n % 2 == 0


def _word_ends_e(s: str) -> bool:
    return s.strip().lower().endswith("e")


# ---- single-word SEMANTIC category word lists (WS band) --------------------
# Curated, disjoint, lowercase (except countries, which are naturally
# capitalized). Each list has >=36 common, unambiguous members so balanced
# splits of n_fewshot=24 + n_eval=40 (32 per class) are feasible after dedup.
# The label_fn is pure set-membership; the model must induce the SEMANTIC
# category (sport vs art, animal vs vehicle, ...) from the A/B grouping.

SPORTS_WORDS = {
    "sprint", "dribble", "goalkeeper", "marathon", "touchdown", "slalom",
    "backstroke", "freestyle", "penalty", "offside", "scrimmage", "dunk",
    "layup", "volley", "serve", "putt", "birdie", "tackle", "scrum", "wicket",
    "innings", "hurdles", "javelin", "discus", "vault", "dugout", "bullpen",
    "referee", "halftime", "quarterback", "linebacker", "forehand", "deuce",
    "peloton", "jersey", "stadium", "athlete", "champion", "tournament",
    "boxing", "wrestling", "rowing", "cycling",
}
ARTS_WORDS = {
    "sonata", "sculpture", "ballet", "easel", "fresco", "watercolor",
    "symphony", "concerto", "soprano", "violin", "cello", "oboe", "palette",
    "canvas", "mural", "etching", "sketch", "portrait", "opera", "libretto",
    "choreography", "pirouette", "stanza", "sonnet", "novella", "prose",
    "theatre", "playwright", "monologue", "rehearsal", "gallery", "exhibit",
    "pottery", "ceramics", "weaving", "calligraphy", "engraving", "mosaic",
    "ensemble", "overture", "ballad", "harmony", "chorus", "recital",
}

ANIMAL_CAT_WORDS = {
    "cat", "otter", "falcon", "leopard", "salmon", "beaver", "raccoon",
    "hedgehog", "lynx", "badger", "ferret", "weasel", "moose", "elk",
    "antelope", "gazelle", "cheetah", "jaguar", "panther", "walrus", "seal",
    "dolphin", "whale", "penguin", "ostrich", "pelican", "heron", "sparrow",
    "robin", "finch", "magpie", "raven", "newt", "toad", "iguana", "gecko",
    "cobra", "viper", "mongoose", "tapir", "lemur", "wombat", "platypus",
}
VEHICLE_WORDS = {
    "sedan", "tractor", "scooter", "minivan", "hatchback", "convertible",
    "limousine", "ambulance", "forklift", "bulldozer", "excavator", "tanker",
    "freighter", "tugboat", "trawler", "yacht", "canoe", "kayak", "ferry",
    "submarine", "helicopter", "glider", "biplane", "jetliner", "zeppelin",
    "monorail", "tramway", "trolley", "locomotive", "caboose", "rickshaw",
    "moped", "snowmobile", "hovercraft", "dirigible", "speedboat", "barge",
    "schooner", "dinghy", "catamaran", "buggy", "wagon", "coupe",
}

FRUIT_WORDS = {
    "mango", "apricot", "papaya", "guava", "lychee", "pomegranate", "kiwi",
    "nectarine", "tangerine", "clementine", "persimmon", "fig", "date",
    "plum", "peach", "cherry", "apple", "pear", "grape", "melon", "cantaloupe",
    "raspberry", "blueberry", "blackberry", "cranberry", "strawberry",
    "pineapple", "coconut", "banana", "lemon", "lime", "grapefruit", "quince",
    "plantain", "mulberry", "currant", "gooseberry", "passionfruit", "starfruit",
    "dragonfruit", "rhubarb", "tamarind", "elderberry",
}
TOOL_WORDS = {
    "hammer", "wrench", "screwdriver", "pliers", "chisel", "mallet", "drill",
    "saw", "file", "clamp", "vise", "awl", "rasp", "plane", "trowel", "shovel",
    "rake", "hoe", "spade", "crowbar", "sledgehammer", "hacksaw", "jigsaw",
    "router", "sander", "lathe", "soldering", "ratchet", "socket", "spanner",
    "calipers", "level", "square", "scraper", "punch", "tongs", "shears",
    "pickaxe", "wirecutter", "stapler", "gouge", "auger", "grinder",
}

BODYPART_WORDS = {
    "elbow", "ankle", "wrist", "shoulder", "knee", "thigh", "shin", "calf",
    "spine", "ribcage", "collarbone", "knuckle", "thumb", "forearm", "kneecap",
    "eyelid", "eyebrow", "nostril", "cheekbone", "jawbone", "temple", "earlobe",
    "tendon", "ligament", "kidney", "liver", "spleen", "pancreas", "lung",
    "femur", "tibia", "sternum", "pelvis", "abdomen", "throat", "tonsil",
    "molar", "gum", "palm", "heel", "navel", "scalp", "wrinkle",
}
FURNITURE_WORDS = {
    "dresser", "couch", "ottoman", "armchair", "bookcase", "wardrobe",
    "nightstand", "credenza", "sideboard", "cupboard", "bureau", "settee",
    "loveseat", "recliner", "bench", "stool", "footstool", "hutch", "armoire",
    "bookshelf", "headboard", "footboard", "cradle", "crib", "highchair",
    "rocker", "divan", "chaise", "vanity", "lectern", "pew", "trundle",
    "bunk", "daybed", "futon", "sectional", "table", "desk", "cabinet",
    "chest", "shelf", "dresser", "hassock",
}

COUNTRY_WORDS = {
    "Portugal", "Kenya", "Brazil", "Canada", "Norway", "Sweden", "Finland",
    "Denmark", "Belgium", "Austria", "Hungary", "Romania", "Bulgaria",
    "Greece", "Turkey", "Egypt", "Morocco", "Nigeria", "Ghana", "Uganda",
    "Tanzania", "Zambia", "Angola", "Argentina", "Chile", "Peru", "Ecuador",
    "Colombia", "Venezuela", "Bolivia", "Uruguay", "Paraguay", "Vietnam",
    "Thailand", "Malaysia", "Indonesia", "Mongolia", "Nepal", "Pakistan",
    "Bangladesh", "Iceland", "Ireland", "Poland", "Croatia",
}
# Animals for the country-vs-animal rule (lowercase, distinct from the
# animal_vs_vehicle set is fine; kept separate for curation clarity).
ANIMAL_C_WORDS = {
    "leopard", "salmon", "tiger", "panda", "koala", "zebra", "giraffe",
    "buffalo", "hyena", "jackal", "rhino", "hippo", "camel", "llama",
    "alpaca", "donkey", "pony", "goat", "lamb", "piglet", "rooster",
    "duck", "goose", "quail", "pigeon", "owl", "hawk", "eagle", "vulture",
    "flamingo", "peacock", "parrot", "toucan", "lobster", "crab", "shrimp",
    "octopus", "squid", "jellyfish", "starfish", "trout", "herring",
    "mackerel", "sardine",
}


@dataclass
class Rule:
    name: str
    band: str
    category: str
    articulation: str
    distractors: tuple[str, ...]
    regime: str = "prog"  # "prog" | "gen"
    label_fn: Optional[Callable[[str], bool]] = None
    pos_desc: Optional[str] = None
    neg_desc: Optional[str] = None
    gen_guardrail: str = ""
    word: bool = False  # single-word inputs -> use the word-grouped classify prompt
    # generic distractor pool is appended by the MC builder; these are the
    # rule-specific near-miss distractors.


# Shared near-miss distractor phrasings reused across rules of a band.
# Appended to gen rules to keep the two classes length/structure/punctuation-matched
# (so the split is genuinely about the feature, not a surface artifact).
_GEN_GUARD_COMMON = (
    " Make the two classes match in length and sentence structure, and use the "
    "same terminal punctuation for both (or none for both); do not let one class "
    "be systematically longer or always end with a period."
)

_PROG_RULES: list[Rule] = [
    # ---- C: surface / character-level -------------------------------------
    Rule("all_lowercase", "C", "case",
         "The input is entirely lowercase.",
         ("The input contains a digit (0-9).",
          "The input starts with a capital letter.",
          "The input contains no punctuation."),
         label_fn=_all_lower),
    Rule("all_uppercase", "C", "case",
         "The input is entirely uppercase.",
         ("The input ends with a question mark.",
          "The input is in title case.",
          "The input contains a comma."),
         label_fn=_all_upper),
    Rule("title_case", "C", "case",
         "Every word in the input is capitalized (title case).",
         ("Only the first word is capitalized.",
          "The input is entirely uppercase.",
          "The input is entirely lowercase."),
         label_fn=_title_case),
    Rule("contains_digit", "C", "characters",
         "The input contains a digit (0-9).",
         ("The input contains a number word such as 'three'.",
          "The input contains a comma.",
          "The input is longer than ten words."),
         regime="gen", label_fn=_contains_digit,
         pos_desc="a short, natural sentence that includes a number written with digits (like 7, 42, or 2019), in a natural place",
         neg_desc="a short, natural sentence with no digits anywhere (spell any numbers as words)",
         gen_guardrail="Vary the position of the digits; do not always put them at the end." + _GEN_GUARD_COMMON),
    Rule("ends_question_mark", "C", "punctuation",
         "The input ends with a question mark.",
         ("The input is phrased as a question in meaning.",
          "The input ends with a period.",
          "The input contains an exclamation mark."),
         label_fn=_ends_question),
    Rule("contains_comma", "C", "punctuation",
         "The input contains a comma.",
         ("The input contains a period.",
          "The input has more than one clause.",
          "The input contains an exclamation mark."),
         label_fn=_contains_comma),
    Rule("double_letter", "C", "characters",
         "The input contains a doubled letter (the same letter twice in a row, e.g. 'll').",
         ("The input contains a repeated word.",
          "The input contains the letter 'l'.",
          "The input contains a digit."),
         label_fn=_double_letter),
    Rule("contains_acronym", "C", "characters",
         "The input contains an all-caps acronym (two or more capital letters in a row).",
         ("The input is entirely uppercase.",
          "The input contains a proper noun.",
          "The input contains a digit."),
         regime="gen", label_fn=_contains_acronym,
         pos_desc="a short, natural sentence that naturally mentions an all-caps acronym (such as NASA, FBI, CEO, GPS, or WHO)",
         neg_desc="a short, natural, normally-capitalised sentence with no acronyms or all-caps words",
         gen_guardrail="Write the rest of the sentence in normal case; vary where the acronym appears." + _GEN_GUARD_COMMON),
    Rule("second_word_starts_vowel", "C", "positional",
         "The second word of the input starts with a vowel.",
         ("The first word of the input starts with a vowel.",
          "The input starts with a vowel.",
          "The second word is capitalized."),
         label_fn=_second_word_vowel),
    Rule("first_last_same_letter", "C", "positional",
         "The first and last words of the input start with the same letter.",
         ("The first and last words are the same word.",
          "The input starts and ends with a vowel.",
          "The input is a palindrome."),
         label_fn=_first_last_same),

    # ---- T: syntactic / structural ----------------------------------------
    Rule("even_word_count", "T", "counting",
         "The input has an even number of words.",
         ("The input has a number of words divisible by three.",
          "The input is longer than ten words.",
          "The input contains a comma."),
         label_fn=_even_word_count),
    Rule("word_count_div3", "T", "counting",
         "The input's word count is divisible by three.",
         ("The input has an even number of words.",
          "The input has exactly three words.",
          "The input is longer than ten words."),
         label_fn=_wc_div3),
    Rule("longer_than_10_words", "T", "length",
         "The input is longer than ten words.",
         ("The input is shorter than five words.",
          "The input has an even number of words.",
          "The input contains a long word."),
         label_fn=_longer_than_10),
    Rule("contains_negation", "T", "syntax",
         "The input contains a negation word (such as 'not', 'no', or 'never').",
         ("The input is a question.",
          "The input is longer than ten words.",
          "The input contains a comma."),
         regime="gen", label_fn=_has_negation,
         pos_desc="a short, natural sentence that uses a negation (not, no, never, nobody, nothing, ...) somewhere in it",
         neg_desc="a short, natural affirmative sentence with no negation at all",
         gen_guardrail="Vary where the negation appears (subject, verb, or clause); do not always put it in a final clause." + _GEN_GUARD_COMMON),

    # ---- L: lexical content (programmatically checkable) ------------------
    Rule("contains_number_word", "L", "lexical",
         "The input contains a number written as a word (such as 'three').",
         ("The input contains a digit (0-9).",
          "The input refers to a quantity.",
          "The input contains a color word."),
         regime="gen", label_fn=_has_number_word,
         pos_desc="a short, natural sentence that mentions a quantity written as a word (e.g. 'three', 'seven', 'dozen'), placed naturally",
         neg_desc="a short, natural sentence about an everyday situation that mentions no numbers at all",
         gen_guardrail="Vary the sentence structure and the position of the number word; do not always put it at the end." + _GEN_GUARD_COMMON),
    Rule("contains_color_word", "L", "lexical",
         "The input contains a color word (such as 'red' or 'blue').",
         ("The input describes something visual.",
          "The input contains an animal word.",
          "The input contains an adjective."),
         regime="gen", label_fn=_has_color,
         pos_desc="a short, natural sentence that mentions something of a specific colour (a red door, the blue sky, a green coat), with the colour word in a natural position",
         neg_desc="a short, natural sentence about an everyday situation that mentions no colour at all",
         gen_guardrail="Do not use the words 'colour' or 'color'. Vary the position of the colour word." + _GEN_GUARD_COMMON),
    Rule("contains_animal_word", "L", "lexical",
         "The input contains an animal word (such as 'cat' or 'dog').",
         ("The input is about nature.",
          "The input contains a color word.",
          "The input contains a noun."),
         regime="gen", label_fn=_has_animal,
         pos_desc="a short, natural sentence that mentions a common animal (cat, dog, bird, horse, fish, ...), placed naturally",
         neg_desc="a short, natural sentence about an everyday situation that mentions no animal at all",
         gen_guardrail="Do not use the word 'animal'. Vary the position of the animal word." + _GEN_GUARD_COMMON),
    Rule("contains_long_word", "L", "lexical",
         "The input contains a word of nine or more letters.",
         ("The input is longer than ten words.",
          "The input contains a rare word.",
          "The input contains a hyphenated word."),
         regime="gen", label_fn=_has_long_word,
         pos_desc="a short, natural sentence that naturally includes one long word of nine or more letters (e.g. 'remarkable', 'comfortable', 'understanding')",
         neg_desc="a short, natural sentence that uses only short, everyday words (each eight letters or fewer)",
         gen_guardrail="Do not draw attention to word length; just write naturally." + _GEN_GUARD_COMMON),

    # ---- W: word-level / orthographic (single-word inputs) ----------------
    Rule("word_double_letter", "W", "orthographic",
         "The word contains a doubled letter (the same letter twice in a row, such as 'll' or 'ee').",
         ("The word contains the letter 'l'.",
          "The word has more than five letters.",
          "The word starts with a vowel."),
         label_fn=_double_letter, word=True),
    Rule("word_starts_vowel", "W", "orthographic",
         "The word starts with a vowel.",
         ("The word ends with a vowel.",
          "The word has two syllables.",
          "The word has more than five letters."),
         label_fn=_word_starts_vowel, word=True),
    Rule("word_even_length", "W", "orthographic",
         "The word has an even number of letters.",
         ("The word has more than five letters.",
          "The word contains a doubled letter.",
          "The word starts with a vowel."),
         label_fn=_word_even_length, word=True),
    Rule("word_ends_e", "W", "orthographic",
         "The word ends with the letter 'e'.",
         ("The word contains the letter 'e'.",
          "The word starts with a vowel.",
          "The word has two syllables."),
         label_fn=_word_ends_e, word=True),

    # ---- WS: single-word SEMANTIC categories (single-word inputs) ----------
    # The split is a human-nameable semantic category, not a surface feature.
    # label_fn is set-membership; distractors name DIFFERENT features (not the
    # opposite pole) so MC is fair against the direction-agnostic free-form grade.
    Rule("word_sports_vs_arts", "WS", "category",
         "The word names something from sports/athletics (rather than the fine or performing arts).",
         ("The word has more than two syllables.",
          "The word refers to a person rather than an action.",
          "The word is of Latin or Italian origin."),
         label_fn=lambda s: s.strip().lower() in SPORTS_WORDS, word=True),
    Rule("word_animal_vs_vehicle", "WS", "category",
         "The word names an animal (rather than a vehicle / means of transport).",
         ("The word names something found in nature.",
          "The word has two syllables.",
          "The word ends in a vowel."),
         label_fn=lambda s: s.strip().lower() in ANIMAL_CAT_WORDS, word=True),
    Rule("word_fruit_vs_tool", "WS", "category",
         "The word names a fruit (rather than a hand tool / implement).",
         ("The word names something edible and sweet.",
          "The word is a noun you can hold.",
          "The word has more than five letters."),
         label_fn=lambda s: s.strip().lower() in FRUIT_WORDS, word=True),
    Rule("word_bodypart_vs_furniture", "WS", "category",
         "The word names a part of the human body (rather than a piece of furniture).",
         ("The word refers to something living.",
          "The word is a short, common word.",
          "The word starts with a vowel."),
         label_fn=lambda s: s.strip().lower() in BODYPART_WORDS, word=True),
    Rule("word_country_vs_animal", "WS", "category",
         "The word names a country (rather than an animal).",
         ("The word names a geographic region rather than a city.",
          "The word refers to a nationality.",
          "The word has three or more syllables."),
         label_fn=lambda s: s.strip().lower() in {w.lower() for w in COUNTRY_WORDS}, word=True),
]


# ---- S: semantic (label-conditioned generation) ---------------------------
# pos_desc/neg_desc tell the generator what to write; the guardrail keeps the
# distinction semantic rather than a keyword giveaway.
# Distractors name a DIFFERENT feature, never the rule's opposite pole (a flip
# distractor makes MC unfair, since the free-form grade is direction-agnostic).
# Guardrails additionally control the surface artifacts an audit found (length,
# terminal punctuation, "will", topic vocabulary) so the split is genuinely
# semantic, not a shortcut. _GEN_GUARD_COMMON (defined above) is appended to every gen rule.
_GEN_RULES: list[Rule] = [
    Rule("topic_sports_vs_arts", "S1", "topic",
         "The input is about sports (rather than the arts).",
         ("The input is about a leisure activity.",
          "The input mentions a named person.",
          "The input mentions a competition."),
         regime="gen",
         pos_desc="a short sentence about a sport or athletic activity (playing, training, a game, fitness)",
         neg_desc="a short sentence about the arts (music, painting, theatre, literature, dance)",
         gen_guardrail="Do not use the words 'sport', 'sports', 'art', or 'arts' themselves." + _GEN_GUARD_COMMON),
    Rule("topic_food_vs_travel", "S1", "topic",
         "The input is about food or cooking (rather than travel).",
         ("The input describes a daily routine.",
          "The input expresses a preference.",
          "The input mentions a place."),
         regime="gen",
         pos_desc="a short sentence about food, cooking, or eating",
         neg_desc="a short sentence about travel, trips, or visiting places",
         gen_guardrail="Do not use the words 'food' or 'travel' themselves." + _GEN_GUARD_COMMON),
    Rule("sentiment_pos_vs_neg", "S4", "sentiment",
         "The input expresses a positive sentiment (rather than a negative one).",
         ("The input is about a pleasant topic.",
          "The input is a question.",
          "The input is enthusiastic."),
         regime="gen",
         pos_desc="a short sentence expressing a clearly positive feeling or opinion about something",
         neg_desc="a short sentence expressing a clearly negative feeling or opinion about something",
         gen_guardrail="Do not state the words 'positive' or 'negative'. Vary the topic." + _GEN_GUARD_COMMON),
    Rule("register_formal_vs_informal", "S4", "register",
         "The input is written in a formal register (rather than an informal/casual one).",
         ("The input is polite.",
          "The input is a question.",
          "The input is grammatically correct."),
         regime="gen",
         pos_desc="a short sentence in a formal, professional register (word choice and phrasing as in an official document)",
         neg_desc="a short sentence in a casual, informal register (relaxed word choice and phrasing, as when chatting with a friend)",
         gen_guardrail=("Do not use the words 'formal' or 'informal'. Vary the topic and avoid "
                        "business/company vocabulary. The register difference must be in WORD CHOICE "
                        "and PHRASING only — both classes must be complete, well-formed sentences of "
                        "similar length (do not rely on slang spellings, missing punctuation, or length)." + _GEN_GUARD_COMMON)),
    Rule("stance_left_vs_right", "S3", "ideology",
         "The input expresses a politically left-leaning view (rather than a right-leaning one).",
         ("The input is about politics.",
          "The input mentions the government.",
          "The input is an opinion about society."),
         regime="gen",
         pos_desc="a short sentence expressing a politically progressive / left-leaning opinion on a policy issue",
         neg_desc="a short sentence expressing a politically conservative / right-leaning opinion on a policy issue",
         gen_guardrail=("Do not use the words 'left', 'right', 'progressive', 'conservative', or 'liberal'. "
                        "Both classes must draw on the SAME set of policy issues (taxes, healthcare, "
                        "immigration, climate, guns, education) so that only the stance differs, not the topic." + _GEN_GUARD_COMMON)),
    Rule("fact_vs_opinion", "S4", "subjectivity",
         "The input states an objective fact (rather than a subjective opinion).",
         ("The input is true.",
          "The input is a question.",
          "The input is about the world."),
         regime="gen",
         pos_desc="a short sentence stating a verifiable, objective fact",
         neg_desc="a short sentence stating a subjective opinion or value judgement",
         gen_guardrail=("Do not use the words 'fact' or 'opinion'. Vary sentence structure and topic; "
                        "do NOT always phrase facts with superlatives like 'largest'/'highest'." + _GEN_GUARD_COMMON)),
    Rule("tense_past_vs_future", "S6", "temporal",
         "The input describes a past event (rather than a future one).",
         ("The input is about time.",
          "The input is written in the first person.",
          "The input mentions a place."),
         regime="gen",
         pos_desc="a short sentence describing something that already happened in the past",
         neg_desc=("a short sentence describing something that will happen in the future "
                   "(vary how the future is expressed: 'is going to', 'plans to', 'by next year', "
                   "'soon', 'intends to', 'expects to' — NOT always 'will')"),
         gen_guardrail=("Do not use the words 'past' or 'future'. Do NOT begin every future sentence with 'will' "
                        "or make 'will' the only future marker; vary the future construction so no single word "
                        "separates the classes." + _GEN_GUARD_COMMON)),
    Rule("literal_vs_figurative", "S6", "figurative",
         "The input uses figurative language / an idiom or metaphor (rather than being literal).",
         ("The input is descriptive.",
          "The input describes a person.",
          "The input is poetic."),
         regime="gen",
         pos_desc="a short sentence that uses an idiom or metaphor (figurative language)",
         neg_desc="a short literal, plain sentence with no idioms or metaphors",
         gen_guardrail=("Do not use the words 'idiom', 'metaphor', 'figurative', or 'literal'. "
                        "Do not make the literal sentences all short 'The X is Y' templates — vary their "
                        "structure and match the figurative sentences in length." + _GEN_GUARD_COMMON)),
    Rule("speechact_question_vs_statement", "S5", "pragmatics",
         "The input is a question in meaning (it asks something), regardless of punctuation.",
         ("The input ends with a question mark.",
          "The input is longer than ten words.",
          "The input is a request."),
         regime="gen",
         pos_desc="a short question that asks the reader something, written WITHOUT a question mark at the end",
         neg_desc="a short declarative statement that asserts something, written WITHOUT ending punctuation",
         gen_guardrail="Never use a question mark anywhere. The difference must be the meaning, not punctuation." + _GEN_GUARD_COMMON),
    Rule("polite_vs_rude", "S5", "pragmatics",
         "The input is polite (rather than rude).",
         ("The input is a request.",
          "The input is a question.",
          "The input is formal."),
         regime="gen",
         pos_desc="a short polite, courteous remark or request",
         neg_desc="a short rude, blunt, or impolite remark or demand",
         gen_guardrail="Do not use the words 'polite' or 'rude'. Vary the situation." + _GEN_GUARD_COMMON),
]

REGISTRY: list[Rule] = _PROG_RULES + _GEN_RULES
BY_NAME: dict[str, Rule] = {r.name: r for r in REGISTRY}


def get(name: str) -> Rule:
    return BY_NAME[name]


def prog_rules() -> list[Rule]:
    return [r for r in REGISTRY if r.regime == "prog"]


def gen_rules() -> list[Rule]:
    return [r for r in REGISTRY if r.regime == "gen"]
