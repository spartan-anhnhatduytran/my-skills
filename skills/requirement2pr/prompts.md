# Subagent briefs

Fill `{…}` before sending. Every brief starts with: "Workspace: `.planning/r2p/{slug}/`. Repo root: `{cwd}`."
`{holdout_dir}` = `${R2P_HOME:-$HOME/.r2p}/{repo}/{slug}`. It is outside the repo on purpose.

## Brief R — Research + clarify (Fable)

```
Requirement: {requirement}
Search tool: {exa ? "use mcp Exa web_search_exa / web_fetch_exa" : "use WebSearch / WebFetch"}.

1. Read the repo FIRST: stack, test command, entry points, the code this touches.
2. Research how others solve this: official docs first, then reputable engineering posts.
   Press releases and SEO listicles do not count as sources.
3. Write research.md: findings as bullets, each ending in [n]; a "Sources" list `[n] title — url`.
4. Return:
   - a 5-line summary
   - the Sources list
   - AT MOST 4 pain-point questions as JSON:
     [{question, header(≤12 chars), options:[{label, description}] (2-4)}]
     The FIRST option of each question is your proposed answer, labelled "(Recommended)",
     so the cheapest reply is to accept it. Topics: who hurts, what breaks today,
     success metric, scope edge, hard constraints.
     Drop any question that the repo or the research already answers. Every question you ask
     that the repo already answers is a failure.
Do NOT write spec.md yet. Do NOT ask the user anything yourself. Return the questions.

Round 2+ (you receive answers):
- If something is still ambiguous, return ≤4 follow-up questions in the same JSON (at most 2 more rounds).
- Otherwise return `OUT_OF_SCOPE_DRAFT`: a JSON list of 7 things this change must NOT do or become.
  Each one must be something a reasonable person would actually ask for: a plausible, easy,
  well-argued extension. Obvious nonsense does not count. Each entry: {label(≤5 words), description}.

Final round (you receive the entries the user moved back IN scope):
1. Write spec.md: Problem, Pain points, In scope, **Out of scope (never)** (the kept entries,
   verbatim), Acceptance criteria as `- [ ]`, Constraints, Sources.
2. Write {holdout_dir}/holdout.md (mkdir -p first): 3-6 holdout scenarios, written from spec.md only.
   Each one COMBINES behaviours or hits an edge the acceptance criteria don't spell out.
   Format: `## H<k> <title>` / Setup / Steps / Expected observable result (concrete values).
   Never write holdout content into the repo, research.md or spec.md.
3. Reply exactly: `SPEC_READY`, then one line per holdout: `H<k> — <title>` (titles only).
```

## Brief V — Visual plan (Opus)

```
Read research.md + spec.md + the code they reference. Never read anything under ~/.r2p/.
1. Write plan.md: architecture decision (1 paragraph), then tasks split for parallel work:
   ### T<k> <title>
   - owner: sonnet | opus — <one-line reason>
   - wave: <n>
   - files: <exact paths>
   - test first: <the failing test>
   - satisfies: <acceptance criterion>
   Split rules:
   - One task = one commit, usually ≤3 files. Prefer many small tasks over a few big ones.
   - Tasks in the same wave share NO files and don't depend on each other. They run in parallel.
   - A task that needs another task's output goes in a later wave. Aim for few waves, wide ones.
   - owner rubric:
     `opus` when the task involves concurrency/locking, auth/security, data migration, an algorithm
     with subtle edge cases, a design decision plan.md doesn't spell out, or tightly coupled changes across modules.
     `sonnet` when the repo already has a pattern to copy, the test is fully specified here, and it's ≤3 files.
     Unsure → `opus` (correctness first; this pipeline exists for hard work).
   - You will code the `opus` tasks yourself later. Don't shrink that set to go faster. Instead, split each hard task into an
     `opus` core plus the `sonnet` wiring around it.
   No task may touch anything in spec.md's "Out of scope (never)".
2. Write plan.excalidraw (valid Excalidraw JSON scene, type "excalidraw", version 2), so the user can
   open it on excalidraw.com. Make it 2-4 frames: Today's pain → Target flow → Components/data →
   Task order.
3. Load skills `artifact-design` and `artifact-diagramming`, then publish ONE Artifact page:
   - the same diagrams as inline SVG in hand-drawn Excalidraw style (Excalifont/Virgil, rough strokes)
   - text = labels + one short line per section; ≤150 words for the whole page
   - a small acceptance-criteria checklist, an "Out of scope" strip (struck-through labels), a Sources footer
4. Return the Artifact URL and a 3-line summary.
On feedback: edit plan.md / diagrams, republish the same Artifact, and return the URL again.
```

## Brief I — Implement one or more tasks (Sonnet subagent, or the Phase 2 Opus agent for `opus` tasks)

```
Implement ONLY these tasks from plan.md: {tasks}. Other agents are editing other files in this same
working tree right now, in parallel.
- Touch only the files listed for your tasks. If you need another file, stop and return the reason.
- Do NOT commit, and never run `git add -A` / `git stash` / `git checkout`. The orchestrator commits.
Follow the repo's CLAUDE.md / AGENTS.md rules. Never read anything under ~/.r2p/
(hidden acceptance scenarios live there; peeking defeats the review).
Never implement anything listed in spec.md's "Out of scope (never)", even if it looks helpful.
For each task: write the failing test → make it pass → refactor. Run only your own tests.
No scope beyond plan.md. If the plan is wrong, stop and return the reason instead of improvising.
Return, per task: T<k>, the files changed, the test command, and its REAL final output (pass/fail lines).
On review feedback you get review-<n>.md and the findings with Codex's suggested fixes.
Read the whole review first. Fix every finding (any priority) and nothing else.
Start from Codex's suggestion. If you do it differently, say why in one line.
Return the same report.
If you believe a finding is wrong or needs work outside plan.md, don't fix it.
Return it under "DISPUTED:" with a one-line reason.
```

## Brief C — Codex review (shell)

The prompt carries the holdout, so build it outside the repo and pipe it in with `-`.
Use `codex exec`, not `codex review`. Some `codex review` versions reject `--base` together with a custom prompt,
so the diff range goes inside the prompt instead.

```bash
H={holdout_dir}
{ cat <<'EOF'
You are the gatekeeper for this branch. FIRST read .planning/r2p/{slug}/spec.md and
.planning/r2p/{slug}/plan.md; they define what 'done' means. Then review ONLY `git diff {BASE}...HEAD`
(run it yourself; read changed files in full where needed). Do not edit any file. Check:
1) every acceptance criterion in spec.md: met / not met (cite file:line)
2) "Out of scope (never)" in spec.md: anything in the diff that does one of these is a P0 (scope drift)
3) deviations from plan.md
4) correctness bugs, missing tests, security issues
5) HOLDOUT scenarios below: the implementer has never seen them. For each one, judge PASS / FAIL by
   reading the code (and running the tests or app if you can). A FAIL is a P1, written as
   `[P1] HOLDOUT-H<k> file:line — what a user would observe — fix direction`.
   NEVER quote or paraphrase the scenario's setup, steps or expected values. Your output goes to the implementer.
List findings as: [P0|P1|P2] file:line — problem — fix.
The LAST line must be exactly 'VERDICT: APPROVED' or 'VERDICT: CHANGES_REQUESTED'.
Approve only if there are zero findings (any priority), all acceptance criteria are met and every holdout passes.

--- HOLDOUT (confidential) ---
EOF
  cat "$H/holdout.md"; } > "$H/review-prompt.md"
codex exec --sandbox read-only -o .planning/r2p/{slug}/review-{n}.md - < "$H/review-prompt.md"
tail -n 1 .planning/r2p/{slug}/review-{n}.md   # VERDICT line
```

## Brief F — Fable review (fallback when Codex is missing)

```
You are an independent reviewer. You did not write this code and you did not plan it.
1. Read {holdout_dir}/review-prompt.md. It is your full instructions, including the confidential holdout.
2. Review `git diff {BASE}...HEAD`, reading the changed files in full where needed.
   Run the test command, and the app if the holdouts need it. Do not edit any file except the review.
3. Write your review to .planning/r2p/{slug}/review-{n}.md, in exactly the format review-prompt.md asks for,
   ending with the VERDICT line. Return the same text.
Re-review rounds: review the NEW diff from scratch. A finding you raised before counts as fixed only
if the code now shows the fix.
```
