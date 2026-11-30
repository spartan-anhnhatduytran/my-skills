# my-skills

Personal skills for Claude Code and Codex.

| Skill | Run | What it does |
|---|---|---|
| `kill-all-requirements` | Claude Code: `/kill-all-requirements <requirement>` · Codex: `$kill-all-requirements <requirement>` | Fable researches with citations and asks about pain points → Opus draws a visual plan (Artifact + `.excalidraw`) → you approve → Sonnet implements test-first → Codex reviews against spec + plan until approved → PR with screenshots |

## Install

Pick one option.

**A. Skills CLI (recommended, no clone needed)**

```bash
npx skills add spartan-anhnhatduytran/my-skills -g -a claude-code -a codex -y
```

To update later: `npx skills update -g`. To remove: `npx skills remove kill-all-requirements -g`.

**B. Clone + symlink (edit the skill and the change is live)**

```bash
git clone git@github.com:spartan-anhnhatduytran/my-skills.git ~/my-skills
~/my-skills/install.sh        # links skills/* into ~/.claude/skills and ~/.codex/skills
```

To update later: `git -C ~/my-skills pull`. Symlinks pick up the change automatically.
To remove: `rm ~/.claude/skills/kill-all-requirements ~/.codex/skills/kill-all-requirements`.

### Check the install

```bash
ls -la ~/.claude/skills/kill-all-requirements ~/.codex/skills/kill-all-requirements
```

Then **open a new** Claude Code session (skills load at session start). Type `/kill` and the skill should autocomplete.

### Requirements

| Tool | Needed for | Required? |
|---|---|---|
| `gh` (logged in) | push + PR | yes |
| `codex` CLI (logged in) | review phase | yes |
| Claude Code with Fable / Opus / Sonnet access | model-per-phase | yes (in Codex the phases run inline) |
| Exa MCP | better research | no, falls back to WebSearch |
| Spartan toolkit | `/spartan:pr-ready` | no, falls back to `gh pr create` |
| Playwright (`npx playwright install chromium`) | screenshots | no, but the PR will have no screenshots without it |

## Test it safely (throwaway repo)

```bash
mkdir -p ~/kar-sandbox && cd ~/kar-sandbox && git init -b main
echo '# sandbox' > README.md && git add . && git commit -m init
gh repo create kar-sandbox --private --source . --push   # skip this if you only want to test up to the review phase
claude
```

In Claude Code:

```
/kill-all-requirements add a CLI script that converts Celsius to Fahrenheit, with tests
```

What should happen, in order:

1. You are asked whether you have Exa MCP.
2. Research summary + citation list, then multiple-choice pain-point questions.
3. An Artifact link with diagrams. Choose **Approve plan** or **Request changes**.
4. A `feature/<slug>` branch is created. Sonnet commits code + tests.
5. `.planning/kar/<slug>/review-1.md`, `review-2.md` … until `VERDICT: APPROVED`. Disputes are sent to you.
6. A PR URL, with screenshots in the body.

Everything the run produces is in `.planning/kar/<slug>/`. Afterwards, delete the sandbox with
`gh repo delete kar-sandbox --yes` and `rm -rf ~/kar-sandbox`.

## Layout

```
skills/kill-all-requirements/
  SKILL.md     # orchestrator: phases, gates, review-loop policy
  prompts.md   # briefs for the Fable / Opus / Sonnet agents + codex review command
install.sh     # symlink installer (option B)
```
