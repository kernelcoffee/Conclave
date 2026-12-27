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
  tree the test auditor could not prove restored, an undecidable design duel, exhausted
  review rounds with open findings, a role that returned nothing. The lead handles every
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

### Carried state

`state` is passed back verbatim, with three things the lead may touch or should know:

| Entry | Rule |
|---|---|
| `state.contract.checksums` | the lead replaces them only after the user's own correction of a frozen test, with the complete output of `freeze.sh freeze` on `state.contract.files`. The script itself takes new sums, over every frozen file and the repaired ones, after the test repair that follows the mutation probes. A file without a line is not checked, and an empty value turns the frozen checks off. An agent's edit to a frozen test is taken back, never frozen |
| `state.history`, `review rN` entries (`refuted`) | the refuted findings, their texts and reasons cut to 400 characters. When the state is too large for a launch, the lead may hold back the oldest entries already written to the plan's Log; `summary` totals then read low |
| `state.history`, `amendments-answered` entries | the user's answers about constitution files; never held back |

Return contract of every `dev-team` launch: `status` (`stage-done`, `needs-human`, `accepted`,
`not-ready`), `stage`, `next_stage` (`plan`, `build`, `review`, `finish` or `null`), `state`
(opaque to the lead except `state.briefs` and `state.analysis`, which it refreshes from the plan document; passed back verbatim otherwise), `summary` (components,
files_changed, challenges, escalations, findings_raw, findings_confirmed,
findings_fixed, probes, tests_added, docs_files, docs_audited, qa_green, agents_used), `agents`, and
for `needs-human` the `decision_request`.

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
`commit_plan`), `CROSSCHECK`, `CHALLENGE`, `FINDINGS`, `VERDICT`, `RECHECK`, `TESTS`
(plus `test_files`, `contract_tests`, `could_not_reproduce`), `RED_AUDIT` and `PROBES`
(test-auditor), `VERIFY` (verifier: `runs` of `{command, exit_code, output_tail}` and
`all_passed`), `DOCS`, `DOC_AUDIT`, `QA`. Every finding carries `file`, `line`,
`severity` (`high`/`medium`/`low`), `summary`, `failure_scenario`. Severity `high` is
defined by `profile.stakes`.
