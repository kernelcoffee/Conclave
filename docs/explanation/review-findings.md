# Review findings: resume, merge and routing

A `review` launch continues from the findings the previous launch left open. Each entry of
`state.unresolved` is judged again in round 1 together with the new findings, so it reaches
a refuter and, when confirmed, a fix. The old `refuted`, `verdict_reason`, `fixed` and
`recheck_reason` fields are dropped first, so a stale verdict never stands in for a new one.

One defect is judged once. Before the refuters run, `mergeFindings` groups the findings of
all lenses and the carried ones, and each group becomes one finding with one refuter call,
one item in the fix prompt and one recheck. `dev-team.js` and `review-team.js` carry the
same block of text, and `tests/workflows.test.mjs` asserts that it is identical.

| Rule | Behaviour |
|---|---|
| Key with a line | the repository path (below) and the line; the same file at two lines is two findings |
| Key without a line | the file as written and the first 40 characters of the summary, as before |
| Leading copy | the most severe copy (the first on a tie); a merged finding with a `high` copy gets `refute_votes_high` votes |
| `lens` | every lens that reported it, joined with `, ` |
| `also_reported` | one entry per other copy: `lens`, `severity`, `summary`, `failure_scenario`, `suggested_fix` when given, `file` when its spelling differs from the merged one |
| `file` | a relative spelling from the group when there is one, otherwise the leading copy's own; always a path a reviewer wrote |

Reviewers write a file relative or absolute, and the script cannot see the file system.
`repoPath` reduces an absolute path to its tail from the `/` before one of the profile's
component, tests, docs or devops paths. A directory or glob path outranks an exact-file path
(`Dockerfile`, `README.md`), which also names files inside components; then the longest path
wins, then the rightmost occurrence. A relative path is left as written and routed by the
profile's paths as before; an absolute path that matches nothing is left as written too and
routes to the first entry of `exec.components`. The reduced path only routes the fix
(`ownerOf`) and keys the merge; the file shown to the refuter, the fix and the recheck is
never the reduction. Without the repository root the cut is a guess: a directory above the
repository named like a longer profile path, or an inner directory named like its component
(`backend/backend/`) or like a longer profile path (`app/tests/` with `tests/`), can send
the fix to the wrong owner or leave a relative copy of the same defect judged apart. The file
the agents read is not affected.

## Findings on the project's constitution

No agent may edit a file `profile.constitution` names, so a confirmed finding, a challenge, a
cross-check mismatch, a scope check, a test engineer's bug or a QA item on one is sent to no
agent to fix. A challenge or a cross-check mismatch is held, then judged by refuters in the
review stage like the other carried findings, and reaches the user only if it survives. A
scope check's change goes to no refuter, since it is a measured fact. The
[stop these findings produce](../reference/exec.md#stops-about-the-projects-constitution) is
closed by the user's answer: the same text at the same place is not asked again.

The test engineer and QA never word a defect twice the same way. For QA, any earlier answer
about the file is enough: its later items there are logged and stay in the result. The test
engineer's later bugs on a file are logged only once the user has answered about a bug the
test engineer proved there (lens `bugfix`); an answer about another finding on the file does
not silence them.

`review-team` applies the same merge, so each confirmed and each refuted finding appears once
in its result with its lenses; it routes nothing.
