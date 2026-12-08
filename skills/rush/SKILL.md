---
name: rush
description: "Rush a small feature/fix to a PR fast: Opus 5.5 plans (parallel Explore for context) → you OK the plan → parallel Gemini 4 Neon High implementers via `agy` → Codex gpt-6.2-astra review (sharded in parallel when the diff is big) → max 2 fix rounds → PR. Use when the user types /rush or asks to rush a small feature, fix or chore straight to a PR."
disable-model-invocation: true
argument-hint: "<what to build or fix, in plain words>"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Agent
  - SendMessage
  - AskUserQuestion
---

# /rush

Input: `$ARGUMENTS`. Reply in the user's language; files stay in English.
Speed over ceremony. No research, no holdout, no Artifact, no screenshots.
The **only** gate is the plan approval. After the OK, run straight to the PR.

You are the **orchestrator** (Opus 5.5). Briefs live in [prompts.md](./prompts.md).
Workspace: `.planning/rush/<slug>/` with `plan.md`, `impl-T<k>.log`, `review-<n>[-<shard>].md`.
`<slug>` = kebab-case of the ask (max 5 words).

| Role | Who | How |
|---|---|---|
| Plan | Claude Opus 5.5 | you (if you are not Opus: `Agent(model: "opus")` with Brief P) |
| Implement | Gemini 4 Neon High | `agy --model gemini-4-neon-high … -p` (Brief I), one process per task |
| Review | Codex gpt-6.2-astra | `codex exec -m gpt-6.2-astra` read-only (Brief C) |

## 0 · Preflight (one Bash call)

```bash
git branch --show-current; git status --porcelain | head; command -v agy codex; codex login status
```
- On `main`/`master`/`develop` → `git switch -c feature/<slug>` (or `fix/<slug>` for a bug). Record `BASE`.
- Dirty tree → ask: **Commit it first** / **Stash** / **Stop**. Parallel agents must start from a clean tree.
- `agy` missing → implement with `Agent(model: "sonnet")` + Brief I instead. Say so once.
- `codex` missing or logged out → review with a fresh `Agent(model: "opus")` + Brief C's text. Say so once.

## 1 · Plan (Opus) → your OK

1. Big or unfamiliar repo → send 2-3 `Agent(subagent_type: "Explore")` in **one message**, each on a
   different area the ask touches. Small repo → just read the files yourself.
2. Write `plan.md` with Brief P: tasks with **disjoint file sets**, grouped into waves, plus the test command.
3. Print the plan in chat as a table (`T<k> | wave | files | done when`), then `AskUserQuestion`:
   **Go** / **Change it**. On changes, edit `plan.md` and ask again. **No code before Go.**

## 2 · Implement (Gemini fan-out)

Per wave, write one brief file per task (Brief I), then start every task in the wave with the
**wave launcher** (prompts.md) in **one** Bash call with `run_in_background: true`, and end your turn.
You are woken when `wait` returns. Don't poll.

Then, for each task: `git add <its files> && git commit -m "<type>: T<k> <title>"`.
Run the test command once. Red → re-run only the failing task's `agy` with the failure appended. Next wave only on green.

## 3 · Review (Codex, sharded) + fix

1. `git diff --stat BASE...HEAD`. Up to about 400 changed lines → one review. Bigger → one shard per task
   group (its files only), all in one background Bash call with `&` + `wait` (Brief C).
2. Every output's last line is `VERDICT: APPROVED` or `VERDICT: CHANGES_REQUESTED`. A missing line → re-run that shard once.
3. Fix **P0 and P1** only: send each finding to the `agy` of the task that owns the file (fix mode of Brief I, in parallel),
   commit, test, and review again as round `n+1`. P2s go into the PR as follow-ups.
4. **Max 2 fix rounds.** Still blocked → `AskUserQuestion` with the open findings: **Ship anyway** / **One more round** / **Stop**.

## 4 · PR

`git push -u origin HEAD`, write `.planning/rush/<slug>/pr.md`, then `gh pr create --base <BASE> --body-file …`.
Use the user's PR format if their CLAUDE.md defines one. Otherwise: `## What` (≤3 bullets),
`## Evidence` (the real test output), `## Follow-ups` (the P2s, if any).
Final message: the PR URL, the review rounds used and any P2s left. Nothing else.

## Gotchas

- **Disjoint files or no parallelism.** Two tasks in one wave that share a file overwrite each other. Put them in separate waves.
- **Implementers never commit.** Concurrent `git commit` races on `.git/index.lock`. Brief I forbids it, and you commit per task.
- **`agy -p` eats the next token as the prompt.** `agy -p --model X "…"` sends "--model" as the prompt and exits 2.
  Put every flag first and the prompt right after `-p`: `agy --model X … -p "…"`.
- **`agy -p` doesn't ask questions.** If Gemini stops with "need file X" or "plan is wrong", fix the plan yourself
  (or ask the user) and re-run that task. Don't let it improvise.
- **`codex exec` sees only committed work** (`BASE...HEAD`). Commit before every review round.
- **Don't use `codex review --base`.** Some versions reject `--base` together with a custom prompt.
- **Never commit on `main`/`master`.** Force push, deleting files outside the plan and dropping data still need the user's OK.
- **A rush that needs research is not a rush.** If the plan has more than about 6 tasks or an unknown API, suggest `/requirement2pr` at the gate.
