# Commands

| Command | Does |
|---|---|
| `/conclave <task> [--tier N] [--rounds N] [--pace step\|plan\|auto] [--contract] [--duel] [--dry-run]` | Triage, write the plan document, run the task one stage at a time |
| `/conclave:continue [slug]` | Resume a task at its next stage, from its plan document and run state |
| `/conclave:init [--force]` | Generate `.claude/conclave.json` |
| `/conclave:plan [--design] <task>` | Write the plan document only: functional spec, then technical spec; the architect analyses the current state and you confirm it first; `--design` then runs a design study (proposed model, alternatives, decisions) before the spec; no code |
| `/conclave:review [base-ref] [--lenses a,b,c]` | Review and refute the working-tree diff; changes nothing |
| `/conclave:release <version>` | devops bumps versions, drafts the changelog, checks CI, proposes commit and tag |
| `/conclave:audit [path]` | Whole-repo security sweep, one reviewer per component, refuters on high findings |

Workflows (`/conclave:dev-team`, `/conclave:review-team`, `/conclave:plan-team`) can also be
launched directly, with `args: { profile, exec }` or with a plain task string; see
[Execution plan](exec.md) for `exec`.
