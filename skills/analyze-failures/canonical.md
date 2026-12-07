# Canonical sample shape

`normalize.py` (written per run in Phase 0) turns any eval data into `canonical.jsonl`, one JSON object per line,
**every** sample of the run (passing and failed):

```json
{
  "id": "s_0412",
  "run": "baseline-2026-12-01",
  "passed": false,
  "score": 0.4,
  "max_score": 1.0,
  "gold": "<the expected answer, verbatim, any JSON type>",
  "output": "<the model's full output or trace, verbatim, as one string>",
  "context": [
    {"source": "request", "content": "..."},
    {"source": "tool_result", "content": "..."}
  ]
}
```

| Field | Rule |
|---|---|
| `id` | Stable across runs. The previous-run comparison joins on it. |
| `passed` | What the eval itself says. Do not re-derive it from `score`. |
| `score`, `max_score` | Numbers. `points_lost = max_score - score`. Binary evals use 0/1. |
| `output` | Verbatim. If the trace is structured (tool calls, turns), serialize it once, deterministically (`json.dumps(..., ensure_ascii=False, indent=1)`), because quotes are matched against this exact string. |
| `context[].source` | Name the inputs as the data names them (`request`, `history`, `tool_result`, `schema`, `profile`, `system_prompt`...). These names become the `info_location` codes. |

`prev.jsonl` for the previous run needs only `{"id", "passed"}`.

Checks `normalize.py` must print before the Phase 0 gate: sample count, failed count, passing count, total points
lost, ids that are duplicated (must be 0), samples with empty `output` (must be 0 or explained).
