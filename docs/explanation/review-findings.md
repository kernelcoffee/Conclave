# Review findings: resume, merge and routing

A `review` launch continues from the findings the previous launch left open. Each entry of
`state.unresolved` is judged again in round 1 together with the new findings, so it reaches
a refuter and, when confirmed, a fix. The old `refuted`, `verdict_reason`, `fixed`,
`recheck_reason`, `id`, `outcome` and `close_reason` fields are dropped first, so a stale
verdict never stands in for a new one. `finder` is kept, so the lens that raised a finding
still closes it. A finding with no `finder` that the launch runs, such as one from a state
written before 0.6.0 or a challenger's escalation, is re-checked by a refuter after its fix.

One defect is judged once. Before the refuters run, `mergeFindings` groups the findings of
all lenses and the carried ones, and each group becomes one finding with one refuter call,
one item in the fix prompt and one close or re-check. `dev-team.js` and `review-team.js` carry the
same block of text, and `tests/workflows.test.mjs` asserts that it is identical.

| Rule | Behaviour |
|---|---|
| Key with a line | the repository path (below) and the line; the same file at two lines is two findings |
| Key without a line | the file as written and the first 40 characters of the summary, as before |
| Leading copy | the most severe copy (the first on a tie); a merged finding with a `high` copy gets `refute_votes_high` votes |
| `lens` | every lens that reported it, joined with `, ` |
| `finder` | the leading copy's only, so that one reviewer closes the merged finding, the other copies' scenarios included. A leading copy with none (a carried challenger's escalation or a pre-0.6.0 finding, which leads on a severity tie) leaves the merged finding with none, even if a reviewer raised another copy: a refuter re-checks it and no reviewer closes it |
| `also_reported` | one entry per other copy: `lens`, `severity`, `summary`, `failure_scenario`, `suggested_fix` when given, `file` when its spelling differs from the merged one |
| `file` | a relative spelling from the group when there is one, otherwise the leading copy's own; always a path a reviewer wrote |

Reviewers write a file relative or absolute, and the script cannot see the file system.
`repoPath` reduces an absolute path to its tail from the `/` before one of the profile's
component, tests, docs or devops paths. A directory or glob path outranks an exact-file path
(`Dockerfile`, `README.md`), which also names files inside components; then the longest path
wins, then the rightmost occurrence. A relative path is left as written and routed by the
profile's paths as before; an absolute path that matches nothing is left as written too and
routes to the first entry of `exec.components`. The reduced path only routes the fix
(`ownerOf`) and keys the merge; the file shown to the refuter, the fix, the close and the
re-check is never the reduction. Without the repository root the cut is a guess: a directory above the
repository named like a longer profile path, or an inner directory named like its component
(`backend/backend/`) or like a longer profile path (`app/tests/` with `tests/`), can send
the fix to the wrong owner or leave a relative copy of the same defect judged apart. The file
the agents read is not affected.

## The review exchange

A review round is an exchange between the reviewers and the owners of the code, and it ends
with a stated verdict. An empty findings list alone does not say that the review converged.

- **Cold read, then second look** (round 1). Each reviewer first reads the diff and the spec
  without the dev reports, so a report cannot steer what it looks for. It then gets the
  reports and may add findings. It cannot withdraw or reword a cold one.
- **Refuters.** They judge each new finding, as before. They see the spec and no report.
- **The finder closes its own finding.** After each fix, the reviewer that raised a finding
  reads the code again and answers `fixed`, `not_fixed` or `withdrawn`. `withdrawn` means the
  owner's rebuttal holds against the code. A merged finding gets one outcome for all its
  scenarios, so the closing prompt asks for `withdrawn` only when the rebuttal holds for every
  one of them, `not_fixed` naming the one that still stands, and `fixed` when the owner is right
  about some and the fix removed the rest. The script cannot check that a reviewer follows this.
  A `not_fixed` reason goes back to the owner while a round remains. A confirmed finding with a
  finder is not sent to a refuter again in the same launch. A later `review` launch judges every
  finding left open again with refuters, and `finder` only decides who closes it.
- **Later rounds** have no cold read or second look, so no reviewer reads the whole change
  again. They run the fix with its scope and frozen-test check, the closing calls, a refuter
  re-check for each open finding with no finder, and refuters on any new finding a closing call
  returns, which adds only defects the fix created.
- **A verdict per round.** `converged` or `open`, [recorded in
  `state`](../reference/exec.md#round-verdict). A reviewer that gives none
  [stops the run](../reference/exec.md#stops-of-the-review).

```mermaid
sequenceDiagram
    participant S as dev-team.js
    participant L as Reviewer
    participant R as refuter
    participant O as Owner (dev, docs-writer, devops)
    S->>L: review:piece r1 (diff, spec)
    L-->>S: FINDINGS
    S->>L: reread:piece r1 (own findings, dev reports)
    L-->>S: REREAD
    S->>R: verify:file (merged finding)
    R-->>S: VERDICT
    loop each round, while findings are open
        S->>O: fix rN (confirmed findings)
        O-->>S: fixed or rebutted
        S->>L: close:piece rN (findings by id, answers)
        L-->>S: REREAD (outcomes, new findings)
        S->>R: verify:file (new findings only)
        R-->>S: VERDICT
    end
```

The labels are the ones a run shows; only a finding with no finder is re-checked by the
refuter, under `recheck:file`.

## Findings on the project's constitution

No agent may edit a file `profile.constitution` names, so a confirmed finding, a challenge, a
cross-check mismatch, a scope check, a test engineer's bug or a QA item on one is sent to no
agent to fix. A challenge or a cross-check mismatch is held, then judged by refuters in the
review stage like the other carried findings, and reaches the user only if it survives. A
scope check's change goes to no refuter, since it is a measured fact. The
[stop these findings produce](../reference/exec.md#stops-about-the-projects-constitution) is
closed by the user's answer: the same text at the same place is not asked again. The user is
asked only once the review has converged: after a review that ended open, these findings stay
open whatever `exec.proceed` says, and the review runs again.

The test engineer and QA never word a defect twice the same way. For QA, any earlier answer
about the file is enough: its later items there are logged and stay in the result. The test
engineer's later bugs on a file are logged only once the user has answered about a bug the
test engineer proved there (lens `bugfix`); an answer about another finding on the file does
not silence them.

`review-team` applies the same merge, so each confirmed and each refuted finding appears once
in its result with its lenses; it routes nothing.
