---
name: analyze-failures
description: "Failure analysis of an eval run on any data format. Use when the user types /analyze-failures or asks to analyze failed samples, error-analyze a baseline or eval run, find the main root cause of model failures, or decide what to fix next (training data, rule, prompt, labels, scorer). Reads every failed sample with parallel Opus subagents against a frozen schema, ranks error shapes by points lost, checks cheap wins against the passing set, ships a JSONL plus an HTML report with charts."
disable-model-invocation: true
argument-hint: "[where the run lives] [run id] [previous run id] [scorer command]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Agent
  - SendMessage
  - AskUserQuestion
---

# /analyze-failures

Turns one eval run into a failure report someone can act on. The skill owns the **method**; it knows nothing about
any project's data. A per-project `normalize.py` maps the data to [canonical.md](./canonical.md) once, and every
later step reads only that shape. Steps and commands: [workflow.md](./workflow.md). Reader prompt:
[prompts.md](./prompts.md). Scripts: `scripts/` (stdlib only; tests: `python3 scripts/run_tests.py`).

## Phases

| # | Phase | Gate |
|---|---|---|
| 0 | Resolve run, write/reuse `normalize.py`, show 2 canonical records | user confirms run id and mapping |
| 1 | Pilot 5 samples, freeze `schema.lock.json` | user OKs the codes |
| 2 | Parallel Opus readers (medium effort), batches split by size | |
| 3 | `af.py validate` until exit 0 | coverage + verbatim quotes |
| 4 | Spot-check against raw samples | |
| 5 | `af.py aggregate`, one fix per shape | |
| 6 | `af.py cheap-wins` against the passing set | |
| 7 | `report.py`, final message | |

State lives in `.analysis/config.json` (data location, normalizer, scorer). When it exists, Phase 0 asks nothing it
already answers.

## Rules

- **Every failed sample is read in full.** No sampling, no extrapolating.
- **Every number comes from a script**, and the scripts stay in `.analysis/`. Never count or rank in prose.
- **Rank by points lost, never by count.**
- **Root error = the first divergent decision**, quoted verbatim from the output. Not the wrong final answer.
- **Gold-suspect samples are not model errors.** Listed apart, out of every model total.
- **Main root cause is decided by rule** (`af.py` headline: top shape >= 40%, else top 3 >= 60%, else diffuse).
  Never declare one the numbers do not support.
- Report prose: short sentences, English, no em dashes.

## Gotchas

- **Readers paraphrase quotes** (fix spacing, trim a JSON key, translate). `validate` does a substring match, so
  tell them to copy from the file. If `output` is structured, `normalize.py` must serialize it one deterministic way.
- **"Final answer wrong" is not a root error.** Readers drift to the last visible symptom. The quote must sit at
  the point where a correct model would have chosen differently; spot-check this field first.
- **Gold-suspect inflation.** Hard samples get flagged as label errors to explain them away. A flag needs a quote
  from an input that contradicts gold; spot-check every flag.
- **Splitting batches by count** puts one 200k-char trace in a batch and the reader skims it. Split by size.
- **`other` swallowing the run.** More than about 10% `other` means the schema is too coarse: add codes, recode.
- **Overfit cheap wins.** A predicate that recognises failing samples by id or by gold passes the passing-set check
  for free. `af.py` hands predicates the sample with `id` and `gold` hidden, so write them on `output` and `context`.
- **Re-deriving `passed` from `score`** with a guessed threshold silently changes the failed set. Use the eval's own verdict.
- **New codes every run** make the shared/new comparison meaningless. Start Phase 1 from the previous run's lock.

## Deliverables

`.analysis/<run>/failures.jsonl` (one record per failed sample), `.analysis/<run>/report.html` (headline + Pareto,
ranked shapes with fixes, levers, info × behaviour heatmap, shared vs new, cheap wins, label issues, spot-check,
method, appendix), and a short final message: top 5 shapes and the single highest-leverage fix.
