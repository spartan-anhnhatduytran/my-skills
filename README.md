# my-skills

[![skills.sh](https://skills.sh/b/spartan-anhnhatduytran/my-skills)](https://skills.sh/spartan-anhnhatduytran/my-skills)

Agent skills for Claude Code and Codex. Each one gives a multi-step engineering workflow a single entry point.

| Skill | What it does |
|---|---|
| [`requirement2pr`](./skills/requirement2pr/SKILL.md) | For **heavy, hard or unclear** work where the spec has to be clarified first (for small, clear fixes use `/rush`). Turns a raw requirement into a reviewed PR. **Fable** researches it (with citations) and asks you about pain points, then **Opus** draws a visual plan (Artifact + `.excalidraw`) and splits it into small tasks. Once you approve, parallel **Sonnet** subagents implement the easy tasks test-first and **Opus** codes every task with a subtle core (correctness over speed). **Codex** (or Fable, if you only have Claude Code) reviews against the spec + plan until it approves. Finally it opens a PR with screenshots. |
| [`analyze-failures`](./skills/analyze-failures/SKILL.md) | Turns an eval run (any data format) into a failure report you can act on. It maps the run to one canonical shape, freezes an error schema on a pilot, then parallel **Opus** readers go through **every** failed sample and quote the first wrong decision verbatim. Scripts check the quotes, group failures by shape, rank them by points lost and name the main root cause only when the numbers support one. Rule and prompt fixes are tested against the passing set. Output: `failures.jsonl` and `report.html` with charts. Usage: `/analyze-failures runs/ latest`. |
| [`rush`](./skills/rush/SKILL.md) | Rushes a small feature, fix or chore to a PR. **Opus 5.5** writes a short plan of tasks that touch separate files (with parallel Explore agents on big repos) and waits for your OK. Then one **Gemini 4 Neon High** process per task implements it test-first via `agy`, all running in parallel. **Codex `gpt-6.2-astra`** reviews the diff (split into parallel shards when it is big), with at most 2 fix rounds for P0/P1. P2s go into the PR as follow-ups. Usage: `/rush add a --json flag to the export command`. |

## Installation (30-second setup)

There are two ways to install. Use one of them. If you install both, you get every skill twice.

- **The Claude Code plugin** installs the skills as a managed bundle that updates when you update the plugin.
- **The [skills.sh](https://skills.sh) installer** copies the skill files to you as plain files you can edit. It works for Claude Code, Codex and other agents.

<details>
<summary><strong>Claude Code (plugin)</strong></summary>

From inside a session:

```
/plugin install dannytran --marketplace spartan-anhnhatduytran/my-skills
```

On older Claude Code versions, add the marketplace first:

```
/plugin marketplace add spartan-anhnhatduytran/my-skills
/plugin install dannytran@dannytran
```

Plugin skills are namespaced, so you run them as `/dannytran:requirement2pr`.

</details>

<details>
<summary><strong>Codex, Claude Code and other agents (skills.sh)</strong></summary>

```bash
npx skills@latest add spartan-anhnhatduytran/my-skills
```

The installer asks which skills to install and which agents to install them for.
To install for everyone on the machine without prompts:

```bash
npx skills@latest add spartan-anhnhatduytran/my-skills -g -a claude-code -a codex -y
```

This gives you the bare command `/requirement2pr` in Claude Code and `$requirement2pr` in Codex.
To update, run `npx skills update`. To remove, run `npx skills remove requirement2pr`.

</details>

<details>
<summary><strong>For tinkerers (clone + symlink)</strong></summary>

```bash
git clone https://github.com/spartan-anhnhatduytran/my-skills.git
./my-skills/install.sh   # symlinks skills/* into ~/.claude/skills and ~/.codex/skills
```

Edits in the clone take effect immediately. Run `git pull` to update.

</details>

After installing, **start a new session**, because skills are loaded at startup.

## Usage

```
/requirement2pr add a CLI script that converts Celsius to Fahrenheit, with tests
```

1. It asks whether you have the Exa MCP. If you don't, it uses the built-in web search.
2. It shows a research summary with citations, then asks at most 4 questions about your pain points. Each one has a proposed answer already filled in.
3. It proposes 7 things the change must **never** do. You move any you actually want back into scope.
   Fable also writes **holdout scenarios** that only the reviewer sees. The implementers never see them.
4. It sends an Artifact link with diagrams. Choose **Approve plan** or **Request changes**.
5. It creates a `feature/<slug>` branch. The plan's tasks run in **waves**: in each wave, one Sonnet subagent per easy task
   and Opus on the hard ones work in parallel on separate files. The orchestrator commits each task and runs the tests
   before the next wave starts.
6. Codex (`codex exec`, read-only) or, if Codex is not installed, a separate Fable agent reviews in rounds (`review-1.md`, `review-2.md`, …)
   against the spec, the out-of-scope list and the holdouts, until it returns `VERDICT: APPROVED`. Each finding goes back to the
   agent that owns that file. If an implementer disputes a finding, the dispute is sent to you to decide.
7. It gives you the PR URL. The PR body has screenshots.

Everything a run produces is written to `.planning/r2p/<slug>/`. The exception is the holdouts: they live outside the repo,
in `~/.r2p/<repo>/<slug>/holdout.md`. Set `R2P_HOME` to put them somewhere else.

**Want to try it first?** Run it in a throwaway repo:

```bash
mkdir r2p-sandbox && cd r2p-sandbox && git init -b main
echo '# sandbox' > README.md && git add . && git commit -m init
gh repo create r2p-sandbox --private --source . --push   # skip if you only want to go as far as the review step
claude
```

## Requirements

| Tool | Needed for | Required? |
|---|---|---|
| [`gh`](https://cli.github.com), logged in | push + PR | yes |
| [`codex`](https://github.com/openai/codex) CLI, logged in | review phase (runs `codex exec --sandbox read-only`) | no, falls back to a separate Fable reviewer (Claude Code only) |
| Claude Code with Fable / Opus / Sonnet access | a model per phase | yes (in Codex, the phases run inline) |
| Exa MCP | better research | no, it falls back to web search |
| [Spartan AI Toolkit](https://github.com/spartan-stratos) | `/spartan:pr-ready` | no, it falls back to `gh pr create` |
| Playwright (`npx playwright install chromium`) | screenshots | no, but without it the PR has no screenshots |

## Contributing

Each skill is a folder under `skills/` with a `SKILL.md` file. Supporting files go next to it.
Open an issue or a PR.

## License

[MIT](./LICENSE)
