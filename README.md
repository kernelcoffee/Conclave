# Conclave

Conclave is a Claude Code plugin that ships a full software team as subagents: product
manager, architect, developer, challenger, reviewers, refuter, test engineer, QA, docs
writer, devops and UX. A lead sizes each task into a tier before anything runs, prints the
agent count and model mix it is about to spend, then does small work itself and dispatches
the team only when parallel builds or black-box verification earn it.

The team is project-agnostic. Everything specific to a project (components, paths, check
commands, stacks, stakes, threat model, docs, gates, its own constitution) lives in one profile file,
`.claude/conclave.json`, that `/conclave:init` generates. Stack knowledge (Python,
FastAPI, Django, TypeScript, React, C++, Qt 6, Qt 5, Rust, Lua, shell) ships as skills the roles load on
demand, so adding a stack is one file.

## Install

Source: https://github.com/kernelcoffee/Conclave

From GitHub, inside Claude Code:

```
/plugin marketplace add kernelcoffee/Conclave
/plugin install conclave@conclave
```

Or from the command line:

```bash
claude plugin marketplace add kernelcoffee/Conclave
claude plugin install conclave@conclave
```

## How a task runs

1. Once per project: `/conclave:init`. Review the generated `.claude/conclave.json`, fill
   the `TODO` values (stakes, threat model, pitfalls), fix any command it could not verify.
2. `/conclave <task>`. The lead prints a triage line such as
   `Tier T2 · backend · ~20 agents · opus×16 sonnet×4 · pace plan · build → review → finish`
   and writes a plan document to `docs/plans/<date>-<slug>.md`. The document leads with
   an Analysis (request, current state with file references, constraints, unknowns),
   then the functional spec (why, goals, non-goals, acceptance criteria, the decisions
   only you can make, each option with its consequence) and the technical spec (proposed
   model, alternatives, migration, risks, briefs per component, contracts, expected
   failures). Nothing is built yet.
   At T2 the lead stops first after the Analysis, with a short summary and its unknowns,
   before writing the specs; correct it there or confirm it. At T3 and in `/conclave:plan`
   the architect writes the Analysis in a stage of its own and the run stops the same way,
   before the pm specs anything; a correction that needs more reading of the code sends the
   architect back to it. At T1 the Analysis opens the summary at the approval stop. Each
   Unknown comes with what would settle it and the lead's recommendation.
3. You approve the plan. Nothing is built until you approve the plan document, at any
   pace; the functional spec is what you approve, and the technical spec serves it. Edit
   the document instead of replying if you prefer; the lead re-reads it. At the approval
   the lead tells you that you can switch the session to the mode that accepts edits without
   asking, and what will still wait for your word; it never switches the mode itself, and
   reminds you to switch back when the run ends. A redesign or a
   new feature with an open shape gets `--design`: a design study proposes the model and
   argues the alternatives, on the Analysis you confirmed, before the spec is written.
4. Build, review and finish. With the default pace, `plan`, the three stages run through
   after your approval, pausing only on decisions, and the hand comes back at the end with
   the summary and the commit proposal. `--pace step` also pauses after each of the three
   stages with a short summary of what changed and what was caught, and the document
   updated: you say go, or edit the Briefs section first, and the next stage builds from
   what the document says. `--pace auto` also pauses only on decisions. A profile that
   sets `pace` keeps that value. A T1 task gets a short plan and the same approval before
   the change; T0 has none.
   In the review stage each reviewer reads the change before it sees the dev's report, closes
   its own findings after the fix, and each round ends `converged` or `open`
   ([the review exchange](docs/explanation/review-findings.md#the-review-exchange)).
5. A session can end between stages. `/conclave:continue` (or `/conclave` with no task)
   resumes at the next stage from the document and the run state in `.claude/conclave/`.
6. When the finish stage reports `ready_to_commit`, the lead proposes commits in the
   build-safe slices the dev declared. The plan document is not in them: plans are working
   documents, and the lead adds `docs/plans/` and `.claude/conclave/` to `.gitignore`
   (its own uncommitted ignore lines come first, as a `chore` commit). Set
   `docs.commit_plans: true`, or ask in the task, to commit the plan in the first slice.
   Files are staged by name. Nothing is committed until you approve, and the guardrails
   ask you for every commit. After the last commit the lead asks, as a separate question,
   whether to push the branch (`git push -u <remote> <branch>`) and open the pull request.

```mermaid
flowchart LR
    init["/conclave:init"] --> task["/conclave task"]
    task --> plan["plan document<br/>docs/plans/"]
    plan -->|"you approve"| build["build stage"]
    build -->|"pause at step"| review["review stage"]
    review -->|"pause at step"| finish["finish stage"]
    finish --> commit["commits in slices<br/>you approve each"]
    plan -. "edit the Briefs<br/>to steer" .-> build
```

Nothing to the right of the plan document runs before you approve it. After that, the
stages stop between one another only at pace `step` or on a decision, and each commit
waits for your approval.

Add `--dry-run` to see the triage and the plan without spending anything, `--tier N` to
force a tier, `--design` to force the design study (the proposal, after the analysis).

## Constitution

Twenty articles in two tiers bind every Conclave role: absolutes at every tier, a question
included, and engineering rules for any change or review. No instruction in a task sets one
aside. A project can add sections of its own files through the `constitution` profile key,
which you confirm once.
See [why](docs/explanation/constitution.md), the
[articles and register](docs/reference/constitution.md),
[using your project's own](docs/how-to/use-a-project-constitution.md) and
[checking that agents load it](docs/how-to/check-the-constitution-is-loaded.md).

## Rules

The lead follows twelve standing rules, whatever the task. The first four hold at every
moment; the next seven come in the order a task meets them; the last is about the lead's
own work. "Enforced by" names the article of the [constitution](plugins/conclave/constitution/README.md)
a rule cites and the guardrail that blocks or asks (see [Guardrails](#guardrails)); where it
says "the lead", the rule is an instruction in the lead's prompt and nothing else enforces it.

| Rule | What it means | Enforced by |
|---|---|---|
| Plan first | Nothing is built before you approve the plan document, at any tier above T0 and at any pace. | the lead |
| Functional over technical | The functional spec is the authority. A brief, a design or a finding that traces to no goal or acceptance criterion is logged as a candidate for a later task, not built. | the lead |
| The user's word | Only these wait for you: confirming the Analysis, approving the plan, each decision, the go after a stage at pace `step`, creating a branch, creating the commits, pushing and opening the pull request, a merge, a revert, a cherry-pick and any publication (most of which raise no prompt), and a prompt a guardrail raises. An answer is never guessed, and a decision you made is never reopened. | the lead, under `user-decides`; `commit-approval`, `pii` and `destructive-command` raise the prompts |
| Guardrails | A denied call is never worked around. When a guardrail blocks something you want, such as rewriting history, the lead prepares what it may and gives you the exact commands to run. | `secrets`, `confidentiality`, `user-publishes`, `workspace`, `no-destruction`, each backed by guardrail rules; `guardrails-hold` |
| Small slices | A request that holds several independent changes is proposed as separate tasks, run one at a time. | the lead |
| Tier before tokens | The tier and the agent estimate are stated before anything is spent, and the actual count after each stage. | the lead |
| Branch | Before the first edit, at every tier, when `git.branch_prefix` is set in the profile, the lead proposes a branch from the profile's base ref and waits for your yes, if the current branch is the default one or belongs to another task; with no prefix it proposes none. A dirty tree is settled with you first. On another task's branch you can instead branch from the current commit or stay; at T0 and T1 you can decline on the default branch too. | the lead; `protect-history` blocks a push to the default branch |
| Unknowns with a recommendation | At the analysis checkpoint each Unknown comes with what would settle it and the lead's recommendation. | the lead |
| After approval | At the approval gate the lead tells you that you can switch the session to the mode that accepts edits without asking, and what will still wait for your word. That mode covers edits only: a shell command can still ask, depending on your own permission settings. The lead reminds you to switch back when the run ends, and never changes the mode itself. | the lead, under `guardrails-hold` |
| Commits | Nothing is committed without your word. Files are staged by name, never the whole tree, and subagents never commit. | `user-publishes`: `commit-approval`, `subagent-no-git` |
| Push and pull request | After the last commit the lead asks, as a separate question, whether to push the branch and open the pull request. | `user-publishes`: `commit-approval`, `protect-history` |
| Your own work | The lead takes no shortcut in its own edits, summarises what subagents return, records a finding it judges wrong with the reason, and fixes the profile when it is wrong. | the lead |

## Documentation

The rest of the documentation is sorted by what the reader needs, following
[Diátaxis](https://diataxis.fr): [explanation](docs/explanation/README.md),
[reference](docs/reference/README.md) and [how-to guides](docs/how-to/README.md).

| Section that left this page | Where it is now |
|---|---|
| Updating | [Updating the plugin](docs/how-to/update-the-plugin.md), [Developing the plugin](docs/how-to/develop-the-plugin.md) |
| Tiers, T3 options | [Tiers and models](docs/reference/tiers-and-models.md) |
| Roles | [Roles and file ownership](docs/reference/roles.md) |
| Commands | [Commands](docs/reference/commands.md) |
| <a id="guardrails"></a>Guardrails | [Guardrail rules](docs/reference/guardrails.md) |
| The profile | [Profile](docs/reference/profile.md) |
| Documentation layout | [Why and how](docs/explanation/documentation.md#documentation-layout), [the answers](docs/reference/profile.md#documentation-layout) |
| Checking web links | [Checking web links](docs/how-to/check-web-links.md) |
| Stack packs | [Stack packs](docs/reference/stack-packs.md), [Adding a stack](docs/how-to/add-a-stack.md) |
| Migrating a project with the legacy team | [Migrating from the legacy team](docs/how-to/migrate-from-the-legacy-team.md) |
| Design | [Explanation](docs/explanation/README.md), [former section list](docs/design.md) |
