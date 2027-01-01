# Execution plan, returns and prompts

## Execution plan (`exec`, built by the lead, consumed by `workflows/dev-team.js`)

```js
{
  tier: 2,                       // 2 or 3; the lead handles 0 and 1 itself
  task: "the user's request, verbatim plus any clarifications",
  brief: "",                     // T2: the lead's own brief (pm and architect are skipped); T3: empty
  components: ["backend"],       // component names the task touches (the architect may extend at T3)
  rounds: 1,                     // challenge and review rounds
  lenses: ["correctness", "security", "stack"],   // plus "conventions", "ux" when earned
  refute_votes_high: 1,          // 3 at T3
  skip: [],                      // any of analysis (dev-team), pm, architect, consult, crosscheck, challenge, tests, docs, qa
  models: {}, effort: {},        // per-role or per-group overrides
  base: "origin/main",
  contract: false,               // T3 option: test-first contract tests, audited and frozen
  design: "",                    // T3 option: "duel"
  dev_specialities: [],          // optional override of the architect's duel specialities
  decisions: "", proceed: false, // resume after a needs-human stop
  briefs_from_files: false,      // force agents to read their brief from the plugin agents dir
  plugin_root: "/abs/path/plugins/conclave",
  stage: "all",                  // "analysis" | "plan" | "build" | "review" | "finish" | "all"; one stage per launch
  state: null,                   // the state object the previous stage returned, passed back verbatim
  mode: "",                      // "design": a design study runs, after the analysis, before the pm in the plan stage
  lead_files: [],                // optional: paths or globs the lead changed itself, or files of the project's
                                 // constitution the user changed; every scope check allows them
  // pace ("step" | "plan" | "auto") is the lead's own setting; the script never reads it
}
```

`exec.lead_files` is a path or a list of paths (a single string is a list of one). It is read
on every launch and not saved in `state`, so the lead passes it again on each stage. Every
scope check (build, review, finish) and QA's scope gate allow these paths, so a file the
lead edited itself is never sent to a dev as an edit outside the allowed paths. Any value
that is not a string or a list of strings stops the launch with an error before an agent
runs. Without it, behaviour is unchanged. The checks also allow a changed file of the
project's constitution once the user has answered a stop about that change.

Workflow args: `{ profile, exec }`, or a plain string, which the script treats as
`exec.task` with every other field at its default. When `profile` is missing the script
spends one low-effort agent to read `.claude/conclave.json`. The workflows are named
`conclave:dev-team`, `conclave:plan-team` and `conclave:review-team`, so that none
collides with the `plan`, `review` and `conclave` skills that drive them.

## What a workflow returns

Every workflow returns a `status`:

- `needs-human`: stopped in `phase` with `decision_request: { question, context }`. Any
  phase can stop: pm or architect decisions, a frozen test modified after the freeze, a
  tree the test auditor could not prove restored, an undecidable design duel, a reviewer
  that gave no verdict or exhausted review rounds ([stops of the review](#stops-of-the-review)),
  a role that returned nothing. The lead handles every
  one the same way: ask the user, then relaunch the same stage with the same `state`. Only
  when `decision_request.context` carries `decisions` or `needs_decision` does the relaunch
  set `exec.decisions` to the user's answers and `exec.proceed: true`; any other stop is
  relaunched without `exec.proceed`, which would silence the decision stops that follow in
  that launch.
- `accepted`: review clean and QA green (`ready_to_commit: true`), with `commit_plan`:
  ordered build-safe slices (`title`, `files`, `rationale`) that the lead proposes as
  separate commits: frozen contract tests first, each dev's slices, test additions, docs.
- `not-ready`: finished but a gate is red; `qa` says which.

### Stops about the project's constitution

No agent is told to fix a file `profile.constitution` names. What the review, a scope check,
the test engineer or QA finds on one stops the run, with one `needs_decision` item per finding
(change or restore the file yourself, or leave it). The relaunch with `exec.proceed` closes
those findings for every later launch. With `stage: "all"`, when they were the only open
findings, the run goes on from the end of the review or from `finish`; nothing is built or
reviewed again. A correction from the docs audit on such a file goes to `docs.gaps` instead.

The review asks about them only once it has converged. After a review that ended open (either
[stop of the review](#stops-of-the-review)), they are listed in `unresolved_findings` with no
question, a relaunch with `exec.proceed` closes none of them, and the review runs again. A
state with no `reviewVerdict`, such as one written before 0.6.0, is judged by what `unresolved`
holds. With a finding on a file outside the project's constitution it counts as ended open.
With findings on those files only, the user was asked and `exec.proceed` closes them.

### Stops of the review

Both are `needs-human` in phase `Review`. Neither carries `decisions` or `needs_decision`, so
the relaunch does not set `exec.proceed`, and neither offers to accept the review as it stands.

| Stop | `decision_request.question` starts with | `decision_request.context` |
|---|---|---|
| No verdict | `The review has no verdict from `, then each lens and its reason | `{ no_verdict: [{ lens, step, reason }], unresolved_findings }` |
| Rounds exhausted | `Review rounds exhausted with confirmed findings still open.` | `{ unresolved_findings }` |

A reviewer gives no verdict in these cases. Its silence is never read as an empty list, and no
refuter or fix call follows in that launch.

| `step` | `reason` | When |
|---|---|---|
| `cold` | `returned nothing from the cold read` | the first call returns no findings list |
| `second-look` | `returned no verdict from the second look` | no answer, or no valid `verdict` |
| `second-look` | `asked for changes and listed no finding` | `changes`, with no finding from either read |
| `close` | `returned no verdict from the closing call` | no answer, or no valid `verdict` |
| `close` | `left <n> finding(s) without an outcome` | a handed `id` has no entry in `closed`; the other outcomes apply |
| `close` | `asked for changes and listed no finding` | `changes`, with no `not_fixed` and no new finding; none of its outcomes applies |

What `unresolved_findings` holds at a no-verdict stop depends on the call that gave no verdict:

- The cold read or the second look: every finding raised or carried, none judged.
- A closing call, in round 1 or later: the findings still open, already confirmed, and the new
  ones of that round's closing calls, unjudged.

The held findings on the project's constitution follow them.

### Carried state

`state` is passed back verbatim. These entries are the ones the lead may touch or should know:

| Entry | Rule |
|---|---|
| `state.contract.checksums` | the lead replaces them only after the user's own correction of a frozen test, with the complete output of `freeze.sh freeze` on `state.contract.files`. The script itself takes new sums, over every frozen file and the repaired ones, after the test repair that follows the mutation probes. A file without a line is not checked, and an empty value turns the frozen checks off. An agent's edit to a frozen test is taken back, never frozen |
| `state.briefs`, `state.analysis` | the lead refreshes both from the plan document before the next launch; an edit in the document wins |
| `state.spec.goals`, `state.spec.acceptance` | when the state holds a spec, the lead refreshes both from the plan document before a launch that runs the review (`review` or `all`), one string per item without the checkbox mark |
| `state.reviewVerdict` | the latest [round verdict](#round-verdict) without `phase`, or `null`. Set to `null` when a launch starts the review loop, unchanged when the loop does not run |
| `state.unresolved` | the findings left open. A relaunch drops `refuted`, `verdict_reason`, `fixed`, `recheck_reason`, `id`, `outcome` and `close_reason`, and keeps `finder` |
| `state.history`, `review rN` entries (`refuted`, `withdrawn`) | what the refuters turned down (`file`, `line`, `severity`, `lens`, `summary`, `verdict_reason`) and what a finder took back (the same, with `close_reason` in place of `verdict_reason`), texts cut to 400 characters. A key is absent when its list is empty |
| `state.history`, `verdict rN` entries | one per review round that ends, a clean one and one ended by a no-verdict stop included; none for a round the frozen-test stop interrupts |
| `state.history`, `amendments-answered` entries | the user's answers about constitution files; never held back |

When the state is too large for a launch, the lead may hold back the oldest `state.history`
entries already written to the plan's Log, except `amendments-answered`; `summary` totals
then read low.

### Round verdict

| Field | Content |
|---|---|
| `phase` | `verdict r<round>`, in `state.history` only |
| `round` | the round number; it starts again at 1 in each launch |
| `verdict` | `converged` when every lens asked in the round stated a verdict and no finding is open, else `open` |
| `lenses` | per lens asked in the round (its `finder` key), the `approve` or `changes` of its last call, or `null` when it gave no verdict |
| `counts` | `raised_cold`, `raised_with_reports`, `raised_at_close` (raw findings), `refuted`, `confirmed` (merged findings), `fixed`, `withdrawn`, `open`, `held` (entries waiting for the user on files of the project's constitution) |
| `open` | the open findings as `{ id, file, line, severity, lens, summary }`; empty when converged |

Return contract of every `dev-team` launch: `status` (`stage-done`, `needs-human`, `accepted`,
`not-ready`), `stage`, `next_stage` (`plan`, `build`, `review`, `finish` or `null`), `state`
(passed back verbatim; [Carried state](#carried-state) lists the entries the lead may change), `summary` (components,
files_changed, challenges, escalations, findings_confirmed, findings_withdrawn, unresolved,
review_clean, review_verdict, contract_tests, probes, tests_added, docs_files, docs_audited,
qa_green, agents_used), `agents`, and for `needs-human` the `decision_request`.
`findings_withdrawn` counts the `withdrawn` records in `state.history`, and `review_verdict`
is `state.reviewVerdict`, `null` before any round. `tests/check_repo.py` holds the `summary`
list above and the object `dev-team.js` returns to the same keys.

## What every subagent prompt contains

The script builds a context block and prepends it to each role's task. The profile loader and
the verifier's command runs (scope check and freeze) get a bare command prompt instead.

```
Project: <name>. <summary>
Base ref: <base>
Stakes (severity high means): <stakes>
Threat model: <security.threat_model>

Project constitution (...):
- "<file>": absolutes ...; engineering ...; set aside ...
(only when profile.constitution names sources)

Task:
<task>

Component(s) you work on:
<JSON of the relevant component entries: paths, tests, stacks, checks, pitfalls, conventions>

Stack packs: load each with the Skill tool before you start: conclave:stack-python, ...

Contract(s):
<text or "(none)">

Expected failures:
- behaviour | input or state | expected outcome
```

The review adds a spec block right after the context block, in the prompts of the cold read,
the second look, the closing call and the refuter on a new finding; the refuter's re-check does
not carry it. The block is present when `state.spec` holds goals or acceptance criteria, so not
at T2:

```
Functional spec (approved by the user; judge the change against it):
Goals:
<list>

Acceptance criteria:
<list>
```

What else each [review call](../explanation/review-findings.md#the-review-exchange) receives:

| Call | Dev reports | Other input |
|---|---|---|
| Cold read | no | the instruction to read the diff and the untracked files `git status` lists |
| Second look | yes | that reviewer's own cold findings |
| Closing call | only what the owners of its findings returned from this fix round, not the whole of `state.reports` | that reviewer's confirmed findings with their `id` and `owner`; an owner that returned nothing shows as `null` |
| Refuter, on a new finding | no | the finding |
| Refuter, re-check | yes | the fixed finding |

The project constitution paragraph tells the agent to check each file before opening it
(git lists it and `realpath` puts it inside the project, on a file that is not secret), to
skip and name one that fails, and never to edit it. Every other call is a registered role,
whose file preloads `conclave:constitution`, or the fallback that reads that file. The
profile loader and ad-hoc specialists have no role file: their prompt starts with the
[constitution rule](constitution.md#delivery), then `Conclave plugin directory: <plugin_root>`
when `exec.plugin_root` is set, then `---`, the specialist's brief for a specialist, and the
task.

Agents may also read `.claude/conclave.json` themselves. CLAUDE.md is injected by Claude
Code; prompts never paste it.

## Return shapes

Enforced by JSON schema in the script: `SPEC` (pm), `ANALYSIS` (architect, analysis call:
required `request`, `current_state`, `constraints`, `unknowns` (empty when nothing is open);
optional `components` (profile component names) and `diagrams` of `{ title, mermaid }`
with `kind` optional; declared identically in `dev-team.js` and `plan-team.js`, and
guarded by `tests/check_repo.py` against the `- In an analysis:` line of `architect.md`),
`DESIGN_STUDY` (architect, design-study call: `problems`, `proposed_model`, `alternatives`,
`decisions`, `migration`, `risks`, optional `diagrams`), `PLAN` (architect, plus
`dev_specialities`), `DESIGN`, `CRITIQUE`, `JUDGEMENT_DESIGN` (duel), `DEV` (plus
`commit_plan`), `CROSSCHECK`, `CHALLENGE`, `FINDINGS`, `VERDICT`, `RECHECK`, `REREAD`, `TESTS`
(plus `test_files`, `contract_tests`, `could_not_reproduce`), `RED_AUDIT` and `PROBES`
(test-auditor), `VERIFY` (verifier: `runs` of `{command, exit_code, output_tail}` and
`all_passed`), `DOCS`, `DOC_AUDIT`, `QA`. Every finding carries `file`, `line`,
`severity` (`high`/`medium`/`low`), `summary`, `failure_scenario`. Severity `high` is
defined by `profile.stakes`.

`REREAD` is the answer of a second look and of a closing call:

| Field | Type | Required | Content |
|---|---|---|---|
| `verdict` | `approve` or `changes` | yes | `approve` when nothing of the reviewer's own is open |
| `findings` | list of findings | yes | second look: only the added ones; closing call: only defects the fix created |
| `closed` | list of `{ id, outcome, reason }` | no | read from a closing call only; `outcome` is `fixed`, `not_fixed` or `withdrawn`. The first entry per handed `id` counts |

The script adds these keys to a review finding:

| Key | Set from |
|---|---|
| `lens` | every lens that reported it |
| `finder` | the reviewer that wrote it (the leading copy's after a merge): the stack name for a stack lens, the role name without `reviewer-`, or a specialist's name |
| `refuted`, `verdict_reason` | the refuter vote on every judged finding: a boolean, and the refuters' reasons joined with `\|`, or `refuter failed`. An unresolved finding without `verdict_reason` was not judged |
| `id` | `F1`, `F2`, ... when it is confirmed and an agent may fix it; unique in the launch |
| `outcome`, `close_reason` | the finder's closing call |
| `fixed`, `recheck_reason` | the refuter's re-check of a finding with no finder in the launch |
