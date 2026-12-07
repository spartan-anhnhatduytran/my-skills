# Workflow

`SKILL_DIR` = this skill's folder. `RUN` = `.analysis/<run-id>/` in the current repo. Run every script from `RUN`.

## Phase 0. Resolve and normalize (gate)

- If `.analysis/config.json` exists, reuse it: `{"data": "<where runs live>", "normalize": ".analysis/normalize.py",
  "scorer": "<cmd or null>", "run_pattern": "<how to tell runs apart, which one is baseline>"}`. Ask only what it does
  not answer. If it does not exist, ask in one AskUserQuestion (guesses prefilled from a quick look): data location,
  which run (default latest baseline), previous run (default the one before), scorer command (optional).
- Write or reuse `.analysis/normalize.py` per [canonical.md](./canonical.md). It takes a run id and writes
  `RUN/canonical.jsonl` and `RUN/prev.jsonl`, then prints its checks.
- Show counts plus one full failed and one full passing canonical record. Ask the user to confirm the run id and the
  mapping. Save `config.json` after the yes.

## Phase 1. Pilot and freeze the schema (gate)

- Read about 5 failed samples that differ (score, context sources, length).
- Write `schema.lock.json`: `info_location` = every context source in the data + `nowhere`; `model_did` = 6 to 12
  snake_case codes covering the pilot + `other`. `lever` is fixed in the script.
- Show codes with one-line definitions. After the OK, codes are frozen for the run.
- A previous run's `schema.lock.json` is the starting draft, so shapes stay comparable across runs.

## Phase 2. Fan out

- Split failed ids by size with a script: about 60k tokens of sample text per batch (chars / 4), 25 samples max.
  Save `batches.json`.
- One message, one `Agent` per batch: `model: "opus"`, `effort: "medium"` unless the user said otherwise. Prompt:
  [prompts.md](./prompts.md), filled. Each writes `RUN/batches/batch_NN.jsonl` and replies with one line.
- Do not read samples meanwhile. Wait for the notifications.

## Phase 3. Validate

```bash
python3 $SKILL_DIR/scripts/af.py validate canonical.jsonl schema.lock.json batches/*.jsonl
```

Route each error to the owning agent with `SendMessage`, re-run until exit 0 (coverage included).

## Phase 4. Spot-check

Script-picked, seed 7: 10% at random (min 5, max 20), every `gold_suspect`, top 5 by points lost. Judge quote,
`info_location`, `model_did`, `lever` from the raw sample before looking at the record. Write `spotcheck.json`
`[{"id","field","agent","mine","verdict"}]`. Correct records you are sure about and say so in the row.

## Phase 5. Aggregate

```bash
python3 $SKILL_DIR/scripts/af.py aggregate canonical.jsonl batches/*.jsonl --prev prev.jsonl --out .
```

Gives `aggregate.json` and `failures.jsonl` (the deliverable). If `other` holds 3+ records with a common pattern,
add a code, recode them, rerun. Write `shape_fixes.json`: `{"<info>/<did>/<lever>": "<fix>"}`, one concrete fix per
shape (name the rule, the prompt line, or the data slice to add).

## Phase 6. Cheap wins

`candidates.py`: `CANDIDATES = [{"name", "kind": "rule"|"prompt", "fix", "predicate": lambda s: ...}]`. The
predicate is the change's trigger condition on a canonical sample (it sees `output` and `context`; `id` and `gold` are hidden).

```bash
python3 $SKILL_DIR/scripts/af.py cheap-wins canonical.jsonl failures.jsonl candidates.py --out cheap_wins.json
```

## Phase 7. Report and hand off

```bash
python3 $SKILL_DIR/scripts/report.py . --fixes shape_fixes.json --spotcheck spotcheck.json --method method.txt
```

`method.txt` (paragraphs split by blank lines): run ids, counts, batch split, model and effort, codes, spot-check
disagreement rate, rescored vs estimate, anything skipped and why. Open `report.html`.

Final message, short, no tables: run analyzed and run compared; the headline sentence; top 5 shapes (shape, n,
points, fix); the single highest-leverage fix (the verified cheap win with most points, else the top shape's fix);
spot-check disagreements; label issue count; paths to `failures.jsonl` and `report.html`.
