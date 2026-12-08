# Research team

A team of Claude Code agents that runs the masked ASR alignment research. **You make every decision.** The agents research, build, and check; `research-lead` holds the approval gates and tracks progress.

## Start

Restart Claude Code in this folder once after the team is added, so the new agents load. Then run `claude --agent research-lead`. If your `.claude/settings.local.json` (git-ignored, per machine) contains `"agent": "research-lead"`, a plain `claude` opens the session as the lead.

**Required:** the `ready-ai-model-engineer` plugin must be enabled, because the worktree agents preload its `create-agent-branch` skill. Plugin settings are kept in `settings.local.json` and are not committed, so enable the plugin on each machine.

The lead reads `pipeline-state.md` and `roster.md` and tells you where things stand.

## The team

| Agent | Job |
|---|---|
| `research-lead` | Runs the pipeline, holds the gates, keeps the roster, state, and decision log |
| `asr-model-scout` | Shortlists open Thai ASR models (research only) |
| `data-curator` | Proposes datasets; after approval downloads them and builds manifests |
| `thai-number-builder` | Number spans and candidate readings (สองศูนย์ vs ยี่สิบ) |
| `alignment-engineer` | Forced alignment and the masked, normalized span loss |
| `evaluation-analyst` | Win rates, loss differences, cross-check, report |
| `qa-reviewer` | Tests before the build; checks every delivery; never fixes code |
| `manim-animator` | Animations of the alignment, mask, and comparison (on request) |
| `devops-builder` | Dockerfile (on request) |

Pipeline order and gates: see [roster.md](roster.md).

## Git

- Each code-writing agent works in its own worktree under `.claude/worktrees/`, on a branch named `<agent>/<task>`.
- Agents commit there and never push or merge. When a branch passes QA, the lead asks you to merge it.
- Remove finished worktrees yourself with `git worktree remove <path>`.

## Files

```
docs/
├── team/        roster.md, pipeline-state.md, proposed-agents/   (research-lead)
├── decisions/   NNNN-*.md: model/data choice, method spec          (research-lead)
├── research/    asr-models.md, datasets.md                         (scout, data-curator)
├── quality/     catalog.md, reports/                               (qa-reviewer)
├── reports/     experiment results                                 (evaluation-analyst)
└── build/       docker.md                                          (devops-builder)
```
