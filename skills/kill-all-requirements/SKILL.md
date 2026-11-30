---
name: kill-all-requirements
description: "Requirement-to-PR pipeline: research with citations (Fable) → clarify pain points → visual plan on an Artifact (Opus) → implement (Sonnet) → Codex review against spec+plan → PR with screenshots. Use when the user types /kill-all-requirements or asks to take a raw requirement all the way to a reviewed PR."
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

# /kill-all-requirements

Input: `$ARGUMENTS` (the raw requirement). Reply in the user's language; files stay in English.

You are the **orchestrator**. You own every user question and every gate. Heavy work goes to
model-pinned subagents (`Agent` with `model:`). Briefs live in [prompts.md](./prompts.md).
Use `SendMessage` to continue an agent. Don't respawn one, or it loses its context.

Workspace: `.planning/kar/<slug>/` with `research.md`, `spec.md`, `plan.md`, `plan.excalidraw`,
`review-<n>.md`, `screenshots/`. `<slug>` = kebab-case of the requirement (max 5 words).

## Phase 1 · Research + clarify (Fable)

1. `AskUserQuestion`: "Do you have the Exa MCP?" Options: **Exa** / **Built-in WebSearch**.
   Put Exa first with "(Recommended)" only if a `mcp__*Exa*web_search*` tool is visible.
2. Spawn `Agent(model: "fable", subagent_type: "general-purpose")` with **Brief R** (prompts.md).
   It writes `research.md` and returns a summary, citations, and up to 6 pain-point questions.
3. Show the user the citation list (`[n] title — url`). Ask the questions via `AskUserQuestion`
   (max 4 per call, multiple choice, recommended option first).
4. `SendMessage` the answers back to the same Fable agent. It either returns follow-up questions
   (max 2 extra rounds) or writes `spec.md`. Stop asking when it says `SPEC_READY`.

## Phase 2 · Visual plan (Opus)

1. Spawn `Agent(model: "opus", subagent_type: "general-purpose")` with **Brief V**.
   It writes `plan.md` and `plan.excalidraw`, publishes the Artifact, and returns the URL.
2. Show the URL. `AskUserQuestion`: **Approve plan** / **Request changes**.
   On changes, `SendMessage` the feedback to the same Opus agent and republish. Loop until approved.
   **No code is written before approval.**

## Phase 3 · Implement (Sonnet)

1. Run `git branch --show-current`. If it prints `main`/`master`/`develop`, run `git switch -c feature/<slug>` first.
   Record `BASE` (the branch you came from).
2. Spawn `Agent(model: "sonnet", subagent_type: "general-purpose")` with **Brief I**.
   It implements `plan.md` test-first, commits, and returns the test command plus its real output.

## Phase 4 · Codex review

1. Everything must be committed (`codex review --base` only sees commits).
2. Run, in the foreground, the command in **Brief C**, saving to `review-<n>.md`.
3. Read the last line, `VERDICT: APPROVED` or `VERDICT: CHANGES_REQUESTED`, and apply the loop policy:

- `APPROVED` → go to Phase 5.
- `CHANGES_REQUESTED` → `SendMessage` the Sonnet agent the path to the **full `review-<n>.md`** plus a list of
  **every finding with Codex's suggested fix** (P0, P1 and P2). Then re-run Brief C
  as `review-<n+1>`. Repeat until `APPROVED`. Every priority gets fixed. Nothing is waived.
- **Concerns go to the user, not into a silent loop.** Stop and `AskUserQuestion` when:
  Sonnet disputes a finding, the same finding comes back in 2 rounds, a fix would go beyond plan.md,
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
- Phase 3: if the `claude` CLI exists, run `claude -p --model sonnet "<Brief I>"`. Otherwise implement inline.
- Phase 4: still run `codex review` as a **separate process**, so the reviewer never sees the
  implementer's reasoning.

## Gotchas

- **Subagents cannot ask the user anything.** If a brief needs input, the agent returns questions.
  You ask them, then forward the answers with `SendMessage`.
- **`codex review` without `--base` reviews the wrong diff.** Uncommitted work is invisible to `--base` too.
  Commit first.
- **Relative image paths don't render in PR bodies.** Use the pushed `blob/...?raw=true` URL.
- **Don't poll background jobs.** Run `codex review` in the foreground. If something auto-backgrounds, end the turn and wait.
- **The Artifact is not a document.** If the Opus agent sends back prose-heavy slides, send them back:
  diagrams carry the meaning, text is labels only.
- **Never commit on `main`/`master`**, even for screenshots.
