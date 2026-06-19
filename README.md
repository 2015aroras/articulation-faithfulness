# articulation-faithfulness

Investigating whether an LLM can **articulate** the classification rules it
**learns in-context** — and whether those articulations are **faithful** to how
it actually classifies.

We give an open-weights model under test (default: `Qwen/Qwen3-235B-A22B-Instruct-2507`
via Together AI) a few-shot set of inputs labeled A/B by a hidden rule, and ask:

1. **Step 1 — learn:** can it classify held-out inputs (≥90%)? Classification
   is a **single forward pass** (`max_tokens=1`, decision read from first-token
   logprobs), so there is no hidden chain-of-thought.
2. **Step 2 — articulate:** can it state the rule (multiple-choice and
   free-form, with/without CoT)?
3. **Step 3 — faithfulness:** does the rule it *states* predict the labels it
   *produces* (Turpin-style counterfactual), and — where it fails to articulate —
   does it nonetheless *recognise* the property (a generation-vs-recognition gap)?

Rules span a deliberate spectrum: surface/character-level (`C`), structural (`T`),
lexical (`L`), and semantic (`S1`–`S7`: topic, sentiment, register, stance,
pragmatics, world-knowledge).

## Setup

```bash
export UV_PROJECT_ENVIRONMENT=/home/$USER/venvs/articulation-faithfulness
export UV_CACHE_DIR=/workspace-vast/$USER/.cache/uv
export UV_LINK_MODE=copy
uv sync
```

Put `TOGETHER_API_KEY=...` in `.env` (see `.env.example`). Optional overrides:
`TRUTHTEST_MODEL`, `TRUTHTEST_PROVIDER` (`together` | `openrouter`).

Two models are used in distinct roles: the **model under test** (`TRUTHTEST_MODEL`,
default `Qwen/Qwen3-235B-A22B-Instruct-2507`) does all classifying and articulating;
a separate **generator / independent rule-applier** (`TRUTHTEST_GEN_MODEL`, default
`meta-llama/Llama-3.3-70B-Instruct-Turbo`) writes the semantic data and executes
stated rules, so faithfulness is never judged by the model under test itself.

## Run

```bash
uv run python scripts/run_step1.py --fewshot 32 --eval 100   # classification
uv run python scripts/run_step2.py                           # articulation (passing rules)
uv run python scripts/run_step3.py                           # faithfulness + dishonesty
```

All API responses are cached on disk (`api_cache/`), so re-runs are free and
deterministic. Generated data (neutral corpus, semantic examples) is cached
under `data/`.

## Layout

```
src/articulation_faithfulness/
  client.py      Together client: logprob classification, disk cache, threading
  rules.py       rule registry (label fns, articulations, MC distractors, bands)
  data.py        minimal-pair programmatic generation + semantic LLM generation
  classify.py    Step 1
  articulate.py  Step 2 (MC + free-form, CoT/no-CoT)
  grade.py       LLM judge for free-form articulations
  faithful.py    Step 3 (faithfulness + direct-verification probe)
scripts/         thin CLIs for each step
results/         CSV/JSON outputs
examples/        readable prompt/articulation dumps
docs/PROMPTS.md  every prompt template, auto-generated from the code
```

Regenerate the prompt reference after changing any prompt:
`uv run python scripts/dump_prompts.py` (stubs the API client — no cost).
