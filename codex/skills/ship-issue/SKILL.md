---
name: ship-issue
description: Take one or more GitHub issues or problem statements through triage, isolated implementation, branch review, an open pull request, and CI. Use when the user asks for end-to-end issue delivery.
---

# Ship Issue

Read the issue, the repository's AGENTS.md, relevant planning decisions and lessons, and the actual code. Confirm the target repository and base branch. Use an existing issue when one covers the work. Otherwise create the issue before implementation. Use explicit `--repo OWNER/REPO` on mutating GitHub CLI commands and follow the repository's label conventions.

## Prepare the implementation brief

| Scope | Preparation | Branch review |
|---|---|---|
| Trivial mechanical or docs change | Verify the affected lines | Self-review |
| Small, known fix | Trace the behavior and identify its regression test | One `$josh-test` pass |
| Multi-file change or unclear cause | Investigate and challenge the brief | One or two passes |
| Schema, CI, release, or cross-component change | Investigate and resolve objections across affected components | Two or three passes |

For the larger tiers, use read-only analysis agents when available. Cover the root cause, affected consumers, project constraints, verification commands, and simplest sufficient scope. Synthesize their evidence into a brief, then have reviewers challenge its causal explanation, missing consumers, and acceptance criteria. Use the same questions locally when delegation is unavailable. Resolve substantive objections and bring decisions requiring user input back to the user before dispatch.

Have reviewers recheck the cited evidence. Fill in missing analysis yourself and distinguish speculation from verified findings. Record the evidence, approach, scope and exclusions, risks, sustained objections, acceptance checks, repository guardrails, and review tier in the brief.

## Implement and supervise

1. Create a separate Git worktree and topic branch from the intended base for each issue. Give its implementation agent the absolute worktree path and the brief. Have it run all edits and checks there. If working alone, use that same worktree. For batches, triage all issues first, dispatch independent issues concurrently, and serialize overlapping or dependent changes. When stacking dependent PRs, branch from the prerequisite head and target its branch so the diff and CI reflect the dependency.
2. Implement, add the appropriate tests, and run the project's lint, type checks, tests, and build. Preserve shared environment files, databases, services, and the primary checkout. Report any check that needs a destructive reset. Use atomic Conventional Commits and respect component boundaries used by release tooling.
3. Run `$josh-test` at the tier above. Fix substantive findings and repeat within the tier when the fixes warrant another pass. Stop when only minor findings remain.
4. Push the topic branch. Reuse its open PR or create one against the intended base, linking the issue with `Closes #N`. Use a body file for multiline Markdown. Document skipped checks, dependencies, and assumptions in the PR. Leave it open.
5. Verify the PR, its diff, and checks independently. Run `gh pr checks NUMBER --repo OWNER/REPO --watch` to completion. Fix actionable failures and watch the new head. If a worker exits early, resume monitoring from the PR itself. Report missing checks or external blockers explicitly.

Report the issue, branch, PR URL, local verification, final CI state, and any unresolved findings per issue.
