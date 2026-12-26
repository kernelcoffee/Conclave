# Roles and file ownership

## Roles

| Agent | What it does | Default model |
|---|---|---|
| `lead` | Triage, tier, model choice, inline work at T0/T1, launches workflows, proposes the commit | session |
| `pm` | Spec, goals, acceptance criteria, components touched, decisions only the user can make | session |
| `architect` | Per-component briefs, contracts, expected-failure matrix, ad-hoc specialists | session |
| `dev` | Builds one component from its brief, writes tests, runs the checks | opus |
| `challenger` | Same-stack adversary: re-derives the change, writes failing proof tests, escalates weak rebuttals | opus |
| `reviewer-correctness` | Real bugs with a concrete failure scenario | opus |
| `reviewer-security` | Threat-model driven review; also the `/conclave:audit` sweeper | opus |
| `reviewer-conventions` | Project rules from the profile and CLAUDE.md, maintainability, scope | sonnet |
| `reviewer-stack` | Language and framework lens; loads the stack pack named in its task | opus |
| `ux` | User-facing review of `ui` components; consultant before the build | opus |
| `refuter` | Tries to refute each finding; only what survives reaches the devs | opus |
| `test-engineer` | Black-box tests from the failure matrix, written before reading the implementation | opus |
| `qa` | Checks, build, e2e, coverage gate, shortcut audit, flake runs | sonnet |
| `docs-writer` | Keeps the docs the profile names in step with the change; files them by kind when `docs.diataxis` is `true`; runs `bin/docs-link-check.py` on the files it touched and repairs broken links | sonnet |
| `devops` | CI, containers, packaging, version bumps, release | opus |
| `verifier` | Runs gate commands (scope, freeze, checks) and reports exit codes and output verbatim; never fixes | sonnet |
| `test-auditor` | Audits contract tests fail exactly as declared and are not tautologies; runs mutation probes | opus |

Override by role or group (`planners`, `workers`, `reviewers`, `mechanical`, `refuter`) in
the profile's `models` block. No subagent ever commits.

## File ownership

`ownerOf(file)` in the script: first component whose `paths` match (prefix when the entry
ends with `/`, glob otherwise), else `docs-writer` for `docs.paths`, else `devops` for
`devops.paths`, else the first component in `exec.components`.
