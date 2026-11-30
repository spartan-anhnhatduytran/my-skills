# Subagent briefs

Fill `{…}` before sending. Every brief starts with: "Workspace: `.planning/kar/{slug}/`. Repo root: `{cwd}`."

## Brief R — Research + clarify (Fable)

```
Requirement: {requirement}
Search tool: {exa ? "use mcp Exa web_search_exa / web_fetch_exa" : "use WebSearch / WebFetch"}.

1. Read the repo enough to know the stack and the code this touches.
2. Research how others solve this: official docs first, then reputable engineering posts.
   Press releases and SEO listicles do not count as sources.
3. Write research.md: findings as bullets, each ending in [n]; a "Sources" list `[n] title — url`.
4. Return:
   - 5-line summary
   - the Sources list
   - up to 6 pain-point questions as JSON:
     [{question, header(≤12 chars), options:[{label, description}] (2-4, recommended first)}]
   Ask only what research + code could NOT answer: who hurts, what breaks today,
   success metric, scope edge, hard constraints.
Do NOT write spec.md yet. Do NOT ask the user anything yourself — return the questions.

When you later receive answers: either return ≤4 follow-up questions in the same JSON,
or write spec.md (Problem, Pain points, In scope, Out of scope, Acceptance criteria as `- [ ]`,
Constraints, Sources) and reply exactly `SPEC_READY`.
```

## Brief V — Visual plan (Opus)

```
Read research.md + spec.md + the code they reference.
1. Write plan.md: architecture decision (1 paragraph), ordered tasks, each with files touched,
   the test written first, and the acceptance criterion it satisfies.
2. Write plan.excalidraw (valid Excalidraw JSON scene, type "excalidraw", version 2), so the user can
   open it on excalidraw.com. Make it 2-4 frames: Today's pain → Target flow → Components/data →
   Task order.
3. Load skills `artifact-design` and `artifact-diagramming`, then publish ONE Artifact page:
   - the same diagrams as inline SVG in hand-drawn Excalidraw style (Excalifont/Virgil, rough strokes)
   - text = labels + one short line per section; ≤150 words for the whole page
   - a small acceptance-criteria checklist and a Sources footer
4. Return the Artifact URL and a 3-line summary.
On feedback: edit plan.md / diagrams, republish the same Artifact, and return the URL again.
```

## Brief I — Implement (Sonnet)

```
Implement plan.md exactly, on the current branch (never main/master).
Follow the repo's CLAUDE.md / AGENTS.md rules.
For each task: write the failing test → make it pass → refactor → commit (conventional message).
No scope beyond plan.md. If the plan is wrong, stop and return the reason instead of improvising.
Return: the test command, its REAL final output (pass/fail lines), and `git log --oneline {BASE}..HEAD`.
On review feedback you get review-<n>.md and the findings with Codex's suggested fixes.
Read the whole review first. Fix every finding (any priority) and nothing else.
Start from Codex's suggestion. If you do it differently, say why in one line.
Commit and return the same report.
If you believe a finding is wrong or needs work outside plan.md, don't fix it.
Return it under "DISPUTED:" with a one-line reason.
```

## Brief C — Codex review (shell)

```bash
codex review --base {BASE} "You are the gatekeeper for this branch. FIRST read
.planning/kar/{slug}/spec.md and .planning/kar/{slug}/plan.md; they define what 'done' means.
Then review the diff:
1) every acceptance criterion in spec.md: met / not met (cite file:line)
2) deviations from plan.md
3) correctness bugs, missing tests, security issues
List findings as: [P0|P1|P2] file:line — problem — fix.
The LAST line must be exactly 'VERDICT: APPROVED' or 'VERDICT: CHANGES_REQUESTED'.
Approve only if there are zero findings (any priority) and all acceptance criteria are met." \
  | tee .planning/kar/{slug}/review-{n}.md
```
