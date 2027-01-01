# Tiers and models

## Tiers

| Tier | When | Runs |
|---|---|---|
| T0 | no behaviour change: typo, comment, wording, config value, question | lead inline |
| T1 | one component, at most 3 files, existing patterns, no new public surface, clear spec | lead implements inline, one `reviewer-correctness` pass, lead fixes |
| T2 | one component, new behaviour or public surface or more files, tests needed, spec clear | `dev-team` workflow: build, challenge (1 round), review (core lenses + stack), verify (1 vote), tests, qa |
| T3 | two or more components or a contract pair, a risky path, an unclear spec, or the user asks | `dev-team` workflow, full: pm, architect, consult, build, cross-check, challenge (2 rounds), all lenses + ux, verify (3 votes on high), fix, tests, docs, qa |

Bumps: `profile.tier_overrides.min_tier`; any touched path in
`profile.tier_overrides.risky_paths` raises to at least T2; `--tier N` from the user wins.

T3 options (off by default; the lead turns them on when earned, the user with a flag, or
the profile with `tier_overrides.contract_by_default` / `design_duel_by_default`):

| Option | Mechanism | Cost |
|---|---|---|
| `exec.contract` | Test-first: the test engineer writes failing tests with a declared expected failure each; the test auditor confirms every one fails exactly as declared and is not a tautology; the verifier freezes them with `bin/freeze.sh`; devs may not edit them and the verifier checks them after the build, the challenge, each fix round and the bug fixes that follow the test engineer, and QA once more | about 3 agents |
| `exec.design: "duel"` | Two devs with specialities named by the architect each design, then critique the other; the architect judges disagreements or declares them undecidable (a human decision) | 4 or 5 agents |
| `profile.gates.mutation_probes` (leave off, see below) | After review is clean, the test auditor sabotages the implementation once per test and requires the test to fail, restoring the tree and proving it by checksum; the test engineer repairs tests that survived, once | 1 to 3 agents, plus a rebuild per probe on compiled stacks |

Always on at T2 and above: the `verifier` (sonnet, low effort) runs `bin/scope-check.sh`
after Build, after Challenge, after each Fix round and after test-engineer bug fixes. Out-of-scope files go
back to their owner once (a file of the project's constitution stops the run for the user instead); QA runs the same gate at the end. The docs phase ends with a
second `docs-writer` call in audit mode and a fix pass when it reports corrections.

Mutation probes stay off until their restore procedure is fixed, because it can discard
uncommitted work: see [Mechanical gates](gates.md#mutation-probes-stay-off).

## Model and effort policy

| Group | Roles | Default model | Effort |
|---|---|---|---|
| planners | lead, pm, architect | inherit (session model) | high |
| refuter | refuter | opus (session model for `high` at T3) | high |
| workers | dev, challenger, test-engineer, devops | opus | high |
| reviewers | reviewer-correctness, reviewer-security, reviewer-stack, ux, test-auditor | opus | high |
| mechanical | reviewer-conventions, docs-writer, qa, verifier, profile reader | sonnet | medium (qa, verifier and profile reader: low) |

Override order: `exec.models[role]` > `exec.models[group]` > `profile.models[role]` >
`profile.models[group]` > defaults. `inherit` means no model option is passed.

## Tiers: when each applies and how many agents run

| Tier | When | What runs | Agents |
|---|---|---|---|
| T0 | No behaviour change: typo, comment, wording, config value, question | Lead inline | 0 |
| T1 | One component, at most 3 files, existing patterns, no new public surface, clear spec | Lead implements, one correctness reviewer, lead fixes | 1 |
| T2 | One component, new behaviour or more files, tests needed, spec clear | `dev-team`: build, challenge (1 round), review (correctness, security, stack), verify, tests, QA | about 13 to 20 |
| T3 | Two or more components or a contract, a risky path, an unclear spec, or `--tier 3` | Full pipeline: pm, architect, consult, build in parallel, cross-check, challenge (2 rounds), all lenses, verify (3 votes on high), fix, tests, docs, QA | 20 or more |

A path listed in `tier_overrides.risky_paths` raises any task to at least T2;
`tier_overrides.min_tier` sets a floor.

## T3 options

Off by default; each one is a flag on `/conclave` or a profile setting.

- `--contract` (`exec.contract`): the test engineer writes the contract tests from the
  architect's failure matrix before any code exists, each with its declared expected
  failure; the test-auditor confirms every test fails exactly as declared, the verifier
  freezes them by checksum, and the devs may not edit them. Costs the auditor pass and a
  verifier call; set `tier_overrides.contract_by_default` to make it the T3 default.
- `--duel` (`exec.design = "duel"`): two devs with the specialities the architect names
  propose a design, critique each other, and the architect judges or merges. About five
  extra agents; `tier_overrides.design_duel_by_default` makes it the T3 default.
- `gates.mutation_probes` (profile): after the review comes out clean, the test-auditor sabotages
  the implementation once per contract test, requires the test to fail, restores the file
  and proves it by checksum. Catches tests that pass for the wrong reason; one rebuild per
  probe, so costly on compiled stacks. Leave it off for now:
  [why](gates.md#mutation-probes-stay-off).
