# my-skills

[![skills.sh](https://skills.sh/b/spartan-anhnhatduytran/my-skills)](https://skills.sh/spartan-anhnhatduytran/my-skills)

Agent skills for Claude Code and Codex. Each one gives a multi-step engineering workflow a single entry point.

| Skill | What it does |
|---|---|
| [`kill-all-requirements`](./skills/kill-all-requirements/SKILL.md) | Turns a raw requirement into a reviewed PR. **Fable** researches it (with citations) and asks you about pain points, then **Opus** draws a visual plan (Artifact + `.excalidraw`). Once you approve, **Sonnet** implements it test-first. **Codex** reviews against the spec + plan until it approves. Finally it opens a PR with screenshots. |

## Installation (30-second setup)

There are two ways to install. Use one of them. If you install both, you get every skill twice.

- **The Claude Code plugin** installs the skills as a managed bundle that updates when you update the plugin.
- **The [skills.sh](https://skills.sh) installer** copies the skill files to you as plain files you can edit. It works for Claude Code, Codex and other agents.

<details>
<summary><strong>Claude Code (plugin)</strong></summary>

From inside a session:

```
/plugin install my-skills --marketplace spartan-anhnhatduytran/my-skills
```

On older Claude Code versions, add the marketplace first:

```
/plugin marketplace add spartan-anhnhatduytran/my-skills
/plugin install my-skills@my-skills
```

Plugin skills are namespaced, so you run them as `/my-skills:kill-all-requirements`.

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

This gives you the bare command `/kill-all-requirements` in Claude Code and `$kill-all-requirements` in Codex.
To update, run `npx skills update`. To remove, run `npx skills remove kill-all-requirements`.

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
/kill-all-requirements add a CLI script that converts Celsius to Fahrenheit, with tests
```

1. It asks whether you have the Exa MCP. If you don't, it uses the built-in web search.
2. It shows a research summary with citations, then asks multiple-choice questions about your pain points.
3. It sends an Artifact link with diagrams. Choose **Approve plan** or **Request changes**.
4. It creates a `feature/<slug>` branch, and Sonnet commits the code and tests.
5. Codex reviews in rounds (`review-1.md`, `review-2.md`, …) until it returns `VERDICT: APPROVED`. If Sonnet disputes a finding, the dispute is sent to you to decide.
6. It gives you the PR URL. The PR body has screenshots.

Everything a run produces is written to `.planning/kar/<slug>/`.

**Want to try it first?** Run it in a throwaway repo:

```bash
mkdir kar-sandbox && cd kar-sandbox && git init -b main
echo '# sandbox' > README.md && git add . && git commit -m init
gh repo create kar-sandbox --private --source . --push   # skip if you only want to go as far as the review step
claude
```

## Requirements

| Tool | Needed for | Required? |
|---|---|---|
| [`gh`](https://cli.github.com), logged in | push + PR | yes |
| [`codex`](https://github.com/openai/codex) CLI, logged in | review phase | yes |
| Claude Code with Fable / Opus / Sonnet access | a model per phase | yes (in Codex, the phases run inline) |
| Exa MCP | better research | no, it falls back to web search |
| [Spartan AI Toolkit](https://github.com/spartan-stratos) | `/spartan:pr-ready` | no, it falls back to `gh pr create` |
| Playwright (`npx playwright install chromium`) | screenshots | no, but without it the PR has no screenshots |

## Contributing

Each skill is a folder under `skills/` with a `SKILL.md` file. Supporting files go next to it.
Open an issue or a PR.

## License

[MIT](./LICENSE)
