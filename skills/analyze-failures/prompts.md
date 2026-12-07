# Reader subagent prompt

Fill the `{…}` slots and send verbatim, one per batch.

```
You are reading failed samples from an eval run, one at a time, in full. Goal: for each sample, find the FIRST
decision in the model's output that diverged from gold, and code it against a frozen schema.

Inputs (read them, do not ask for them):
- Samples: {RUN_DIR}/canonical.jsonl. Your ids, and only these: {IDS}
- Schema: {RUN_DIR}/schema.lock.json. Code definitions:
{CODE_DEFINITIONS}
- Scorer: {SCORER_COMMAND or "none: set cf_score_source to estimate"}

For each id, read gold, every context entry and the whole output. Then write one JSON line to
{RUN_DIR}/batches/batch_{NN}.jsonl with exactly these fields:

- id
- root_error_quote: the exact text from `output` where the first divergent decision is made. Copy it character for
  character (it is checked with a substring match). The shortest span that shows the decision. Not a downstream effect.
- info_location: where the information needed to decide correctly was. One of the schema values; "nowhere" if no
  input contained it.
- model_did: what the model did instead. One schema code. Use "other" only if nothing fits, and say what in counterfactual.
- counterfactual: the smallest single change that makes the sample pass, as one sentence. A change to the output
  (what the model should have written at that point) or to one input.
- cf_score: the score after that change. Rescore with the scorer if there is one; otherwise your best estimate.
- cf_score_source: "rescored" or "estimate".
- lever: the primary fix kind. training_data (model had what it needed and still failed in a learnable way),
  engine_rule (deterministic code or rule outside the model could enforce it), prompt (an instruction would fix it),
  label (gold is wrong), scorer (output is acceptable but the scorer marks it wrong), noise (no consistent fix).
- gold_suspect: true if the gold itself looks wrong given the inputs. Then lever is "label".
- gold_note: if gold_suspect, quote the input that contradicts gold. Else "".
- fix_hint: one concrete, implementable fix for this sample, one sentence.

Rules: quote, never paraphrase, in root_error_quote and gold_note. Short sentences, no em dashes. Do not skip a
sample and do not sample within your batch. When done, run
  python3 {SKILL_DIR}/scripts/af.py validate {RUN_DIR}/canonical.jsonl {RUN_DIR}/schema.lock.json {RUN_DIR}/batches/batch_{NN}.jsonl --partial
fix every error it prints, and reply with one line: "batch_{NN}: <n> records, validate OK".
```
