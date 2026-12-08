# /rush briefs

## Brief P — Plan (Opus)

```
Plan this ask for a fast parallel implementation: {ask}
Write .planning/rush/{slug}/plan.md with:
- Goal (1 line) and Done when (2-4 checkable bullets).
- Test command (the repo's real one, e.g. `npm test`, `./gradlew test`, `pytest`).
- Tasks T1..Tn, each: title, wave, files (exact paths, new or changed), what to do (≤4 lines), test to add.
Rules: tasks in the same wave touch disjoint files. Prefer few, fat tasks over many thin ones (≤6 tasks).
Shared groundwork (types, schema, shared helper) is wave 1; parallel work comes after.
Reuse what is already in the repo. No new dependencies unless the ask needs one.
```

## Brief I — Implement one task (Gemini via `agy`)

Write it to `.planning/rush/{slug}/brief-T{k}.md`.

```
You are implementing ONE task of a plan in this repo: T{k} from .planning/rush/{slug}/plan.md.
Read plan.md first. Other agents are editing other files in this working tree right now.
- Touch ONLY these files: {files}. If you need another file, stop and print "BLOCKED: <reason>".
- Do NOT commit. Never run `git add`, `git stash`, `git checkout`, `git reset`.
- Follow the repo's CLAUDE.md / AGENTS.md / GEMINI.md rules.
- Test first: write the failing test, make it pass, keep it small. Run only your own tests.
- Don't add anything the plan doesn't ask for. If the plan is wrong, print "BLOCKED: <reason>".
End with: files changed, the test command and its REAL final output lines.
```

Wave launcher: one Bash call, `run_in_background: true`.

```bash
D=.planning/rush/{slug}
for k in {tasks in wave}; do
  agy --model gemini-4-neon-high --dangerously-skip-permissions -p "$(cat $D/brief-T$k.md)" \
    > $D/impl-T$k.log 2>&1 &
done
wait; tail -n 25 $D/impl-T*.log
```

Fix mode: append this to the same brief and re-run.

```
--- REVIEW FINDINGS TO FIX (from Codex) ---
{findings for this task's files, with Codex's suggested fix}
Fix exactly these and nothing else. If one is wrong, print "DISPUTED: <finding> — <reason>" and skip it.
```

## Brief C — Codex review (shell)

One shard per call. `{files}` is empty for a single, unsharded review.

```bash
D=.planning/rush/{slug}
cat > $D/review-prompt-{shard}.md <<'EOF'
You review a fast-tracked branch. Read .planning/rush/{slug}/plan.md first ("Done when" defines done).
Then review ONLY `git diff {BASE}...HEAD -- {files}` (run it yourself; read changed files in full if needed).
Do not edit any file. Check: Done-when met, correctness bugs, missing/weak tests, security, scope creep beyond plan.md.
List findings as: [P0|P1|P2] file:line — problem — fix.
P0 = broken/unsafe, P1 = wrong behaviour or missing test for new logic, P2 = style/nice-to-have.
The LAST line must be exactly 'VERDICT: APPROVED' or 'VERDICT: CHANGES_REQUESTED'.
Approve when there are no P0/P1 findings.
EOF
codex exec -m gpt-6.2-astra --sandbox read-only -o $D/review-{n}-{shard}.md - < $D/review-prompt-{shard}.md &
# …one line per shard, then:
wait; tail -n 1 $D/review-{n}-*.md
```
