# Task lifecycle

## Design mode and decisions

`exec.mode: "design"` (plan stage of `dev-team`, and `plan-team`) runs the architect as a
design study before the pm, after the analysis. The study is the proposal only: it receives
the analysis text, builds on it without restating it, and reports under `risks` where the
code contradicts it. It returns `problems`, `proposed_model` (prose), `alternatives`
(`name`, `summary`, `pros`, `cons`), `decisions`, `migration` and `risks`, and optionally
`diagrams`. It has no `current_state`: how the code works today is the Analysis. When the
lead launches the `analysis` stage, the user confirms it at the checkpoint before the study
runs; a `plan` or `all` launch with no analysis in `state` runs one in the same launch,
without a stop. A restored `state.design_study` that still carries `current_state`
is accepted and the field ignored. When `decisions` is non-empty and
`exec.proceed` is not set, the run stops with `status: "needs-human"` and
`decision_request: { question: "Design decisions", context: { decisions, proposed_model,
alternatives } }`; it resumes with `exec.decisions` and `exec.proceed: true` (and the
saved `state` in `dev-team`). The pm then specs against the chosen model and the architect
plans with the study as context. Returns carry `design_study`.

Every decision item, from the design study, the pm or the architect, is
`{ question, options: [{ label, consequence }], recommendation }`, recommendation first;
a plain string option is accepted but carries no consequence. The lead presents each
option with its consequence and writes `Chosen:` into the plan document.

## The analysis checkpoint

Before any goal or brief, the Analysis section of the plan document is written: by the
lead at T1 and T2 from its own reading of the files the task touches, by the architect
at T3 and in plan-only runs (below). It holds Request, Current state (each claim with a
file reference), Constraints (each with where it is written) and Unknowns. The lead then
re-triages, since the tier came from a grep and the Analysis is the first real reading; a
changed tier is printed, recorded in the Tier line and run JSON, and logged.
The re-triage never goes below T1, because the plan document already exists, and keeps a
tier the user set with `--tier N` (the lead says what the Analysis found and asks). At T3
the architect's `components` inform the re-triage; the scripts do not read them, and a T3
the Analysis shows to be T2-sized goes on at T2 on that Analysis.

| Tier | Analysis | Stops |
|---|---|---|
| T1 | written by the lead, then the specs right after | one: the approval gate, whose summary opens with the Analysis; approval marks the `analysis checkpoint` step confirmed and ticks `approved by the user` |
| T2 | written by the lead | two: the checkpoint (Analysis summary of at most five lines and its Unknowns; Functional spec and Briefs still hold placeholders, Status stays `planning`), then the approval gate |
| T3 and plan-only | written by the architect in its own stage (`exec.stage: "analysis"`), which fills the section from `state.analysis`; the pm and the planning architect then receive it | two, as at T2: the checkpoint, then the approval gate; a correction that needs code the architect did not read relaunches `analysis` with the correction in `exec.decisions`, and the stop is held again |

At every tier each Unknown in the checkpoint comes with what would settle it and the
lead's recommendation (the template's Unknowns placeholder says so).

The step's outcome is written after a colon in the Steps list; from this version on only
the confirmed mark is written:

```
- [x] analysis checkpoint: confirmed by the user
```

Documents written by earlier versions may carry `skipped, no separate analysis at T3` or
`skipped, plan-only run`, or the fixed line `(no separate analysis at this tier: see the
briefs)` in the Analysis; they are read as past the checkpoint.

A plan-only run (`/conclave:plan`) follows the T3 rule at any tier, because the plan stage
writes the specs: it launches `conclave:plan-team` with `stage: "analysis"`, holds the
checkpoint, then launches the plan without `exec.proceed` and without `exec.decisions`.
The run JSON carries `plan_only: true` and, after the analysis stage, `stage_done:
"analysis"`.

At T3 the lead refreshes `state.analysis` from the Analysis section before launching
`plan` (each subsection into the field of the same name; an edit in the document wins).
It launches `plan` without `exec.proceed`: the checkpoint is the user's confirmation of
the analysis only, so the pm's and the architect's decisions, and the design study's,
still stop the run as usual. The scripts never read `exec.proceed` in the analysis code.

The checkpoint is a lead procedure; the scripts add the `analysis` stage and its shape
(below) and no Status value. `/conclave:continue` resumes at T3 or in a plan-only run
with `stage_done: null` and no `state.analysis` at stage `analysis`; with `stage_done:
"analysis"` and the step unticked at the checkpoint, not at `plan` or the approval gate;
with the step ticked, or absent, past the checkpoint. At T2 it resumes at the checkpoint
when the step is unticked.

## The approval gate

The build stage is never launched, at any pace, until the user has approved the plan
document. The lead writes the Functional and Technical specs (itself at T1 and T2, from
the plan stage at T3; at T2 and T3 only after the analysis checkpoint), shows the Functional
spec, and waits. Status moves `planning` →
`approved` on the user's word → `building` on launch. Pace governs only the pauses after
build, review and finish.

At the gate the lead tells the user they can switch the session to the mode that accepts
edits without asking, and what will still wait for their word. That mode covers edits
only: a shell command can still raise a permission prompt, which the user's own
permission settings decide. The lead never changes the mode or a permission setting, and
reminds the user to switch back when the run ends.

## Branch, commits and push

The branch is settled before the first edit, at every tier: in the preflight at T2 and
above, in the T0 and T1 procedure before the edit (a T0 that only answers a question makes
none). A dirty tree is asked about first and acted on before any switch, since a switch
carries uncommitted work along; "commit it first" means on the current branch. On the
default branch, or on a branch that belongs to another task, and only when
`profile.git.branch_prefix` is set (without it there is no `<prefix>` and no proposal),
the lead proposes `git switch --no-track -c <prefix><short-topic> <profile.base>`; `--no-track` keeps a
remote-tracking base from becoming the upstream. A branch belongs to another task when
another task's plan document names it on its `- **Branch:**` line (a run JSON leads to
its document through `plan_doc`), or when its commits since `profile.base` serve another
change. On such a branch the user may instead branch from the current commit
(`git switch -c <prefix><short-topic>`) or stay; at T0 and T1 the user may also decline on
the default branch.

Commits stage files by name (`git add -- <path>…`), never the whole tree. After the last
commit the lead asks, as a question of its own, whether to push (`git push -u <remote>
<branch>`) and open the pull request; when a guardrail blocks something the user wants,
such as rewriting history, the lead gives the exact commands with any secret or personal
value left as a placeholder.

## Stages, pace and the plan document

The dev-team script runs one stage per launch and returns everything the next stage
needs, so the lead can pause between stages and the user can read, edit and resume.

| Stage | Runs | Produces |
|---|---|---|
| `analysis` | the architect's analysis of the current state | `state.analysis` |
| `plan` | the analysis first when there is no plan, no `state.analysis`, no `exec.brief` and `skip` lacks `analysis`; design study (`exec.mode: "design"`), pm, architect, design duel, consult | `state.analysis`, `state.briefs` (final), spec, contracts, expected failures |
| `build` | contract tests, build, cross-check, challenge | files changed, challenges, escalations |
| `review` | [cold read and second look per lens, refute, fix, close by the finder, a verdict per round](review-findings.md#the-review-exchange), probes | findings confirmed and fixed, refuted and withdrawn ones with their reasons in `state.history`, each round's verdict, probe results |
| `finish` | tests, docs with audit, QA | `accepted` or `not-ready`, `commit_plan` |

Pace is the lead's setting, from `--pace` on the command, else `profile.pace`, else
`plan`: `step` pauses after every stage, `plan` only after the plan, `auto` launches
`stage: "all"` and pauses only on decisions. T1 always pauses once, after the Analysis and the brief are
written and before any code; T0 has no plan document.

A resumed run keeps the pace on the Pace line of its plan document, whatever the profile
says by then. A `--pace` or `--auto` on the command that resumes it wins, as in
`/conclave --pace step` with no task text; the lead writes it on the document's Pace and
Tier lines and logs the change. `/conclave:continue` takes only a slug, so there you edit
the Pace line instead. The profile's value, then the default, apply only when that line is
missing or names no pace. One run cannot be re-paced, by flag or by that line: one already
launched as a single `exec.stage: "all"` run (pace `auto`, after the approval).

`plan-team` runs two stages through `exec.stage`: `analysis` makes one architect call and
returns `{ status: "stage-done", stage: "analysis", next_stage: "plan", task, analysis,
design_study: null, spec: null, plan: null, stopped_for_decisions: false, state, agents }`;
anything else, or no stage, is the plan, which runs the analysis first when
`exec.state.analysis` is absent. Every plan return adds `stage: "plan"`, `next_stage: null`,
`analysis` and `state: { analysis, agents }`, with `agents` as `{ n, byModel, this_stage }`
and `n` cumulative over `exec.state.agents.n`. It restores only `analysis` and `agents`
from `exec.state`: a resumed design study is re-run, the analysis is not. An empty analysis
is `needs-human` with `phase: "Analysis"`, not a throw, and no pm call. The `state` it
returns is accepted by `dev-team` stage `plan`, which then makes no analysis call.
`plan-team` has no `skip`.

In the finish stage, a docs audit that returns nothing did not check the documentation. The
stage goes on to QA with `docs.audited: false`, the summary carries `docs_audited: false` and
the docs slice of `commit_plan` says `docs writer, not audited`. When the audit returns a
list, empty or not, `docs.audited` is `true` and the rationale says `docs writer, audited`.
`docs_audited` is `null` when no audit was due.

The fields a launch returns are listed in [What a workflow returns](../reference/exec.md#what-a-workflow-returns); a stop is resumed by relaunching the same
stage with the same `state`; when `decision_request.context` carries `decisions` or
`needs_decision`, also with `exec.decisions` set to the user's answers and `exec.proceed:
true`, and any other stop is relaunched without `exec.proceed`. The analysis code never
reads `exec.proceed`, and after the checkpoint the lead launches `plan` without it, so the
plan stage's own decision stops are not silenced. `stage: "all"`
runs every stage in one launch, the analysis first under the `plan` conditions above. `skip:
["analysis"]` suppresses that implicit analysis and does not affect an explicit
`stage: "analysis"`; `skip: ["architect"]` does not suppress it. An `analysis` launch
always makes exactly one architect call (label `analysis`) and returns `stage-done` with
`next_stage: "plan"`, `ready_to_commit: false` and `state.analysis`; every other restored
state key is returned unchanged. With a `state.analysis` and `exec.decisions` the call
revises the previous reading (its prompt carries both and the correction); without
`decisions` it is a fresh reading that replaces `state.analysis`. When the architect
returns nothing the run stops with `needs-human`, `phase: "Analysis"` and a question
containing `no analysis`, with `state.analysis` as it was. The scripts accept a
`state.analysis` as given and never throw on it: a field may be one string instead of a
list, and the whole value may be one string. Strings reach the prompts raw under the
header `Analysis (the reading of the code this task rests on; work from it):`. The `build`,
`review` and `finish` stages return `analysis` unchanged and never call it. At T2 the lead never launches `plan`: it writes the brief
itself and launches `build` with `exec.brief` and no `state`.

The plan document lives at `<docs.plans>/<YYYY-MM-DD>-<slug>.md` (default
`docs/plans/`), created by the lead from `templates/plan.md` right after triage at T1 and
above, and kept current after every stage. It is the working paper of one task, not a
record: by default it is not committed (see below). It is the user's steering surface: before `build` the lead re-reads its Briefs section into
`state.briefs`, so an edited brief wins over the architect's. Stage state for resuming
lives in `.claude/conclave/runs/<slug>.json` (ignored by git): `task`, `slug`,
`plan_doc`, `tier`, `exec`, `stage_done`, `state`, timestamps. `/conclave:continue`
reads both and launches the next stage, in this session or a later one.

## Plan documents stay local

Plans are not committed by default. When the lead creates the run JSON it makes sure the
project's `.gitignore` lists `.claude/conclave/` and, unless plans are committed, the plans
directory (`docs.plans`, written with one trailing slash), adds each missing line and says
so, then checks both paths with `git check-ignore -q`. `.gitignore` is named in
`exec.lead_files` while its difference from `profile.base` is only those lines, so the
scope gate still catches any other edit a dev makes there.

| Situation | Behaviour |
|---|---|
| Default | no commit slice holds the plan document; after the last commit the lead sets Status `done` in the local file |
| `docs.commit_plans: true` | the plan document goes into the first slice (staged with `git add -f` when the directory is ignored) and is in `exec.lead_files`; a committed plan's Status rule is unchanged |
| The task asks to commit the plan | as `commit_plans: true` for that task only; the profile is not changed unless the user asks |
| The plans directory already tracks other documents (a decision record, for example) | the lead asks the user: a directory of its own for `docs.plans` (recommended), ignore only plan-named files (`<plans>/[0-9]...-*.md`), or `docs.commit_plans: true`; the answer goes under Decisions |
| Plan documents already tracked, `commit_plans` not `true` | the lead says once, in the message where it adds the ignore line, that they stay tracked, new plans will not be committed and `docs.commit_plans: true` keeps the old behaviour; it never untracks, moves or deletes them |

A tracked file counts as a plan document only when it is named `<YYYY-MM-DD>-<slug>.md` and
has the template's `- **Tier:**` line. The lead's own uncommitted files (the ignore lines,
the plan document when committed) are proposed as a first commit slice of their own, ahead
of the workflow's `commit_plan`; an entry with nothing uncommitted is in no slice. Because
the plan is local, `/conclave:continue` restarting from a plan document with no run JSON
needs that document on this machine; only a project that commits its plans can restart a run
that began on another machine.
