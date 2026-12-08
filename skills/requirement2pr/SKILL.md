---
name: requirement2pr
description: "Requirement-to-PR pipeline: research with citations (Fable) → clarify pain points → visual plan on an Artifact (Opus splits tasks) → implement (parallel Sonnet subagents; Opus codes the hard tasks) → Codex review (Fable if no Codex) against spec+plan → PR with screenshots. Use for heavy, hard or unclear work where the spec must be clarified first (new subsystem, cross-module change, vague requirement, unknown API), when the user types /requirement2pr. For small, clear fixes use /rush."
disable-model-invocation: true
argument-hint: "<requirement in plain words>"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Agent
  - SendMessage
  - AskUserQuestion
  - Artifact
  - Skill
  - WebSearch
---

# /requirement2pr

Input: `$ARGUMENTS` (the raw requirement). Reply in the user's language; files stay in English.

You are the **orchestrator**. You own every user question and every gate. Heavy work goes to
model-pinned subagents (`Agent` with `model:`). Briefs live in [prompts.md](./prompts.md).
Use `SendMessage` to continue an agent. Don't respawn one, or it loses its context.

Workspace: `.planning/r2p/<slug>/` with `research.md`, `spec.md`, `plan.md`, `plan.excalidraw`,
`review-<n>.md`, `screenshots/`. `<slug>` = kebab-case of the requirement (max 5 words).

## Phase 0 · Fit check

This pipeline is for heavy, hard or unclear work: it trades speed for a clarified spec and correct code.
If the requirement is small and already clear (about ≤3 files, no open questions, no unknown API),
`AskUserQuestion`: **Continue with /requirement2pr** / **Switch to /rush**. On switch, stop here and tell the user
to run `/rush <requirement>`.

## Phase 1 · Research + clarify (Fable)

1. `AskUserQuestion`: "Do you have the Exa MCP?" Options: **Exa** / **Built-in WebSearch**.
   Put Exa first with "(Recommended)" only if a `mcp__*Exa*web_search*` tool is visible.
2. Spawn `Agent(model: "fable", subagent_type: "general-purpose")` with **Brief R** (prompts.md).
   It writes `research.md` and returns a summary, citations, and **at most 4** pain-point questions.
   Each question comes with a proposed answer already filled in.
3. Show the user the citation list (`[n] title — url`). Ask the questions in one `AskUserQuestion` call,
   passing the JSON through as-is. The recommended option is already first.
4. `SendMessage` the answers back to the same Fable agent. It returns either follow-up questions
   (at most 2 extra rounds) or `OUT_OF_SCOPE_DRAFT` (7 entries).
5. **Strike list.** `AskUserQuestion` with `multiSelect: true`: "Which of these should actually be IN scope?"
   Put entries 1-4 in one question and 5-7 in a second. Unselected entries stay out of scope.
   `SendMessage` the selections back.
6. Fable writes `spec.md` (including **Out of scope (never)**) and the holdout file outside the repo,
   then replies `SPEC_READY` + holdout titles. Show the titles and tell the user they can review
   `~/.r2p/<repo>/<slug>/holdout.md` in their editor. **Never read the holdout yourself and never
   forward it to Opus or Sonnet.** Only Brief C uses it.

## Phase 2 · Visual plan (Opus)

1. Spawn `Agent(model: "opus", subagent_type: "general-purpose")` with **Brief V**.
   It writes `plan.md` and `plan.excalidraw`, publishes the Artifact, and returns the URL.
2. Show the URL. `AskUserQuestion`: **Approve plan** / **Request changes**.
   On changes, `SendMessage` the feedback to the same Opus agent and republish. Loop until approved.
   **No code is written before approval.**

## Phase 3 · Implement (Sonnet fan-out + Opus for hard tasks)

Goal: correctness first, then parallelism. `plan.md` gives every task `owner: sonnet|opus` and a `wave`. You dispatch. Subagents can't spawn subagents.

1. Run `git branch --show-current`. If it prints `main`/`master`/`develop`, run `git switch -c feature/<slug>` first.
   Record `BASE` (the branch you came from).
2. For each wave, in order, send **one message** that does all of the following, so the work runs in parallel:
   - each `owner: sonnet` task → a new `Agent(model: "sonnet", subagent_type: "general-purpose")` with **Brief I** (`{tasks}` = that one task)
   - all `owner: opus` tasks in the wave → `SendMessage` to the **Phase 2 Opus agent** with **Brief I** (`{tasks}` = those tasks).
     It already holds the plan context, so don't spawn a new Opus.
3. Agents don't commit. When they return, commit each task yourself: `git add <its files> && git commit -m "<type>: T<k> <title>"`.
   Then run the full test command once. If it's red, `SendMessage` the failure to the owner of the failing task.
   Move to the next wave only when it's green.
4. Keep a `task → agent id` map. Phase 4 routes findings through it.

## Phase 4 · Independent review (Codex, or Fable as fallback)

1. Everything must be committed (the reviewer only sees `git diff {BASE}...HEAD`).
2. Pick the reviewer once, at the first round:
   `command -v codex >/dev/null && codex login status >/dev/null 2>&1 && echo codex || echo fable`.
   - **codex** → run the command in **Brief C** in the foreground, saving to `review-<n>.md`.
   - **fable** (Claude Code only, no Codex) → build `review-prompt.md` exactly as Brief C does, but don't call codex.
     Spawn a **new** `Agent(model: "fable", subagent_type: "general-purpose")` with **Brief F**.
     It must not be the Phase 1 agent, and it must not be Sonnet. Later rounds: `SendMessage` the same reviewer.
     Tell the user once: "Codex not found, Fable is reviewing."
   Either way, the review checks the spec, the out-of-scope list and the hidden holdout scenarios.
3. Read the last line, `VERDICT: APPROVED` or `VERDICT: CHANGES_REQUESTED`, and apply the loop policy:

- `APPROVED` → go to Phase 5.
- `CHANGES_REQUESTED` → group findings by file → task owner (from the map). Send each owner, in parallel,
  the path to the **full `review-<n>.md`** plus **its findings with Codex's suggested fix** (P0, P1 and P2).
  A finding that maps to no task goes to Opus. Commit per owner, then re-run Brief C
  as `review-<n+1>`. Repeat until `APPROVED`. Every priority gets fixed. Nothing is waived.
- **Concerns go to the user, not into a silent loop.** Stop and `AskUserQuestion` when:
  an implementer disputes a finding, the same finding comes back in 2 rounds, a fix would go beyond plan.md,
  or round 5 is reached. Show the finding, both views, and the options **Fix it** / **Skip it** / **Stop**.
- No `VERDICT:` line → re-run Brief C once. If it is still missing, treat it as a concern.


## Phase 5 · PR

1. Screenshots go in `screenshots/`. If the change has UI, capture each changed screen with
   Playwright (`npx playwright screenshot <url> <file>`). Always also render the final test output:
   write it into a `<pre>` HTML page and screenshot that page. Commit and push.
2. Invoke `Skill("spartan:pr-ready")` with args:
   `short body; add "## Screenshots" using https://github.com/<owner>/<repo>/blob/<branch>/<path>?raw=true; link spec.md + plan.md`.
   If that skill is missing, follow its format by hand: `## What` (≤3 bullets), `## Before → After`
   (1 Mermaid), `## Screenshots`, `## Evidence`, then `gh pr create --body-file`.
3. Final message: the PR URL, the Artifact URL, and the review rounds used. Nothing else.

## Running inside Codex

Codex has no `Agent(model:)` and no Artifact tool. Degrade like this:
- Phases 1–2: run inline. For Phase 2, write a standalone `plan.html` (same diagrams) and `open` it.
- Phase 3: if the `claude` CLI exists, run `claude -p --model <owner> "<Brief I>"` per task
  (same-wave tasks as parallel background processes). Otherwise implement inline,
  but then you wrote the holdout yourself, so it is no longer hidden. Say so and treat the holdout as plain acceptance tests.
- Phase 4: still run `codex exec` (Brief C) as a **separate process**, so the reviewer never sees the
  implementer's reasoning.

## Gotchas

- **Subagents cannot ask the user anything.** If a brief needs input, the agent returns questions.
  You ask them, then forward the answers with `SendMessage`.
- **Don't use `codex review --base <b> -`.** Some Codex versions refuse `--base` together with a custom prompt,
  so the first round fails right away. Brief C uses `codex exec --sandbox read-only` and puts `{BASE}...HEAD`
  in the prompt. Uncommitted work is invisible to that diff, so commit first.
- **Relative image paths don't render in PR bodies.** Use the pushed `blob/...?raw=true` URL.
- **Don't poll background jobs.** Run Brief C's `codex exec` in the foreground. If something auto-backgrounds, end the turn and wait.
- **The Artifact is not a document.** If the Opus agent sends back prose-heavy slides, send them back:
  diagrams carry the meaning, text is labels only.
- **Never commit on `main`/`master`**, even for screenshots.
- **The holdout fence is location + instruction, not enforcement.** The file sits outside the repo, so
  repo greps never reach it, and the briefs forbid reading `~/.r2p/`. A subagent could still `cat` it.
  If you see a leak, upgrade to a `PreToolUse` hook that denies paths under `~/.r2p/`.
- **The Fable reviewer must be a fresh agent.** The Phase 1 Fable agent wrote the spec, and a reviewer who
  wrote the spec tends to read intent into the code. Only a separate agent counts as independent.
- **Review files reach Sonnet.** If a `review-<n>.md` quotes holdout steps or values, rewrite that finding
  as "what a user observes" before you forward it.
- **Parallel agents must not commit.** Concurrent `git commit` calls race on `.git/index.lock`, and `git add -A`
  sweeps in another agent's half-written files. Agents return their file list, and you commit each task.
- **Two tasks in one wave that share a file will overwrite each other.** If plan.md has that overlap,
  send it back to Opus before Phase 3. Don't serialize it silently.
- **Hard work handed to `sonnet` to save time is the expensive mistake here.** The review loop catches bugs,
  not a wrong design. A task with a subtle core (algorithm, concurrency, cross-module contract, migration) stays `opus`,
  however many there are. Only the mechanical wiring around that core goes to `sonnet`.
- **An out-of-scope list of strawmen is useless.** If the 7 entries are things nobody would ask for, send them back.
  Each entry should be a tempting extension.
