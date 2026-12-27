# Engineering

The second tier. These ten articles bind whoever changes the project or judges a change to it, at any tier, and they are as fixed as the absolutes. Agents receive the Summary and the Limits only; the rest is for people, and it explains what those two lines permit without adding to it.

## `no-shortcuts`

- **Summary:** No suppression, weakened test, swallowed error, debt marker or commented-out code; what cannot be done properly is reported.
- **Limits:** A marker with a reason written beside it that holds up is not a shortcut; QA lists it.
- **Enforced by:** gate: `shortcut-audit.sh`; QA judges each hit, the script does not look for commented-out code, and the reviewers apply the shortcut checklist
- **Derivation:** The audit shipped with the first version, and the limit on justified markers was decided when the rule became an article. [R7]

A shortcut makes a check go quiet without making the code right. The marker itself is not the fault: a suppression with a reason written beside it, which QA or a reviewer reads and accepts, is not a shortcut. QA lists such markers under `waived`; that list records markers that met the article and waives no article.

Whether a reason holds up is a judgement no script makes. The script finds the marker, a person or a reviewing role reads the reason. "Temporary" and "to be fixed later" are not reasons. When the proper change does not fit in the task, the report says so and the user decides what happens next.

## `tests-are-evidence`

- **Summary:** A behaviour change comes with a test that fails without it, and the author shows that it does; a test is never weakened.
- **Limits:** Showing it means running the test with the change taken out and seeing it fail, with no unrelated test failing; take the change out in a way that discards nothing, never a stash or a checkout. When no test can be written, the report says why. A frozen test is edited only by the user, to put back the accepted text after an agent changed it, or to strengthen it in the repair the mutation probes order.
- **Enforced by:** gate: `freeze.sh`, `diff-coverage.sh`; the test auditor audits contract tests and the reviewers read the evidence
- **Derivation:** The freeze, the coverage gate and the audited contract tests all shipped with the first version. [R2]

A test that still passes when the change is taken out proves nothing about the change. Both gates run only when the task or the profile turns them on; otherwise the evidence is read by the challenger and the reviewers.

The author shows the failure. Writing the test first and seeing it fail before the change exists counts. Otherwise the change is taken out by an edit and put back by an edit, never by a checkout, a stash or a reset, because other roles work in the same tree and their uncommitted work would go with it. The failure seen is reported with the test, where the role lists its tests.

T0 is by definition no behaviour change, so this article asks for no test there. A forced tier does not lift the article: a behaviour change made at a tier the user forced down still comes with its test.

Sometimes no test can be written: the behaviour has no seam a test can reach, or the component has no test suite and the task does not add one. The role then says so in its report, with the reason and the evidence it has instead, such as a command it ran and what came out. That report stays in the saved state of the run: no instruction makes the lead repeat it to the user. A behaviour change without a test and without that report is a breach.

Correcting a test that is itself wrong is not weakening it, provided the report says which test, what was wrong and why the new assertion is the right one. That holds for a test that is not frozen. A frozen test found to be wrong stays as it is, and every role leaves it alone, QA and the lead included: the finding goes to the user with the proposed correction. The user makes that correction by hand, and the lead then has new sums taken from the user's text. An edit an agent made to a frozen test is taken back, not frozen.

One edit to a frozen test does not wait for the user. When the mutation probes show that a test still passes with the implementation sabotaged, the test engineer strengthens it, the auditor applies the same sabotage again, and the test is frozen anew once the auditor accepts it. That repair, which only makes a frozen test stricter, is the one edit of a frozen test the Limits allow an agent.

## `hermetic-tests`

- **Summary:** A test needs no network, no real credentials and no state left by an earlier run.
- **Limits:** A suite the profile declares as end-to-end may need the running application; it still needs no real credentials.
- **Enforced by:** reviewer
- **Derivation:** Written for the amendment: a test that leans on the network or on an earlier run fails for reasons that say nothing about the change. [R8]

No mechanical check blocks a breach of this article. A test that needs an outside service fails when that service does, and one that needs what an earlier run left behind passes on one machine only. A server the test starts itself on the local machine is not the network, and neither is a stand-in for the outside service. Whatever a test creates, it creates where it can remove it.

The end-to-end suites are those the profile lists as such, and no other suite may ask for the running application. They need no real credentials either: an account made for the tests, with an invented password, is enough.

## `stay-in-scope`

- **Summary:** Change only the paths your role owns and what the task needs.
- **Limits:** The scope gate runs at T2 and above; below that, this is on you.
- **Enforced by:** gate: `scope-check.sh`
- **Derivation:** The scope gate shipped with the first version, beside the instruction that a dev stays inside its component. [R2]

Each component's paths are in the profile, and two devs working at the same time rely on them. An improvement noticed on the way is reported as a candidate for a later task.

Two kinds of edit outside a role's paths stand, because the task needs them. An edit the brief requires stands when the role reports it under `deviations`, with the reason. The files the lead changes itself pass through `exec.lead_files`, which the lead names at every launch.

## `contracts-first`

- **Summary:** What crosses a boundary (an interface, a payload, a schema, a file format, inbound or outbound) is specified before it is built, documented, and checked where it enters; both sides change in the same change or not at all.
- **Limits:** A call inside one component needs no written contract.
- **Enforced by:** reviewer; at T3 the architect writes the contract of two components the profile pairs when both change, and the cross-check verifies both sides against it
- **Derivation:** Written for the amendment: the contract between two components was a step of the plan, and nothing said why it comes first. [R8]

No mechanical check blocks a breach of this article. Two sides built from two readings of the same sentence fail where they meet, and usually late. The contract is written under Contracts in the technical spec of the plan document, before either side is built: the shape, who validates it, and what happens when it is wrong. At T3 the architect writes one for each pair of components the profile declares, when both of them change; at T2 the lead writes one for a new or changed interface. Any other interface at T3, such as a public one that a single component offers, has its shape specified in that component's brief, and nothing checks that it is there. Where the project documents its interfaces, that page changes in the same task.

Checked where it enters means that the side receiving the data refuses what the contract does not allow, instead of passing it on. The calls one component makes to itself need no contract: its own tests cover them.

## `code-is-evidence`

- **Summary:** A report or a comment is a claim; judge from the code and from command output.
- **Limits:** (none)
- **Enforced by:** reviewer
- **Derivation:** Carried from the stance the challenger and the reviewers have had since the first version, and written as an article with the rest. [R5]

No mechanical check blocks a breach of this article. A dev's summary, a commit message and a line of documentation all say what someone meant. A role that judges reads what the code does, runs what can be run, and cites the file and line it read.

This holds against Conclave's own text too: when a comment and the code disagree, the code is what ships, and the comment is a finding.

## `measured-claims`

- **Summary:** Where the cost of an algorithm matters, its complexity is stated at the code; a performance claim comes with the measurement that shows it.
- **Limits:** Cost matters on a path that runs per request, per item or in a loop over data that grows; elsewhere nothing is owed.
- **Enforced by:** reviewer
- **Derivation:** Written for the amendment: a claim about speed was accepted on the word of whoever made it. [R8]

No mechanical check blocks a breach of this article. "Faster" is a claim like any other, and the measurement that shows it is reported with it: what was run, on what data, before and after. The complexity is stated in a comment at the code that has it, where the next person to change the loop will read it.

Most code owes neither. The duty is for a path that runs per request, per item or in a loop over data that grows.

## `fit-the-codebase`

- **Summary:** Read before you write; reuse existing patterns; prefer the smallest change that fits.
- **Limits:** (none)
- **Enforced by:** reviewer
- **Derivation:** Carried from the first rule of the dev role and from the stack packs, and written as an article with the rest. [R5]

No mechanical check blocks a breach of this article. The project's maintainer has to read the result next to the code that was there before. A second helper for something that has one, a new layer for one caller or a reformatted file each cost that reader more than they give.

A new pattern is right when none of the existing ones fits. The report then says which ones were looked at and why they did not serve.

## `green-before-handback`

- **Summary:** The checks pass before work is handed back; a failure is fixed or reported, never retried until green.
- **Limits:** A check that cannot run is reported as not run, with the reason; it is not a pass. Re-running to detect a flaky test is not retrying until green.
- **Enforced by:** reviewer; QA re-runs the checks
- **Derivation:** Carried from the check order of the dev and QA roles and written as an article with the rest. [R5]

No mechanical check blocks a breach of this article. The checks are the component's `checks` in the profile. One that cannot run, because a tool is missing for example, is reported as not run with the reason, and never counted as a pass. A test that fails once and passes on the next run is flaky: running it again to find that out is fine, and the flaky test is then a failure to report.

Contract tests fail by design before the build, because they describe behaviour that does not exist yet. The role that writes them reports them as failing, with the failure each one shows, and that report is what this article asks for. The same goes for a check that waits on a file another role is still writing.

## `docs-match-code`

- **Summary:** A change that alters documented behaviour updates the documentation in the same task.
- **Limits:** The role that owns the documentation writes it; a dev hands off what changed. Only links are checked mechanically; the rest is the docs audit.
- **Enforced by:** gate: `docs-link-check.py`; links only, run by the docs-writer, and the docs audit reads the claims
- **Derivation:** The link check was added because the docs-writer had no mechanical way to find the links it broke. [R3]

A page that describes last month's behaviour is worse than no page, because it is believed. When a change makes a sentence false, the same task corrects it. A role that does not own the page reports it under its `handoff`, with what changed, and the role that owns the documentation writes it.

The script proves that links resolve and nothing more. Whether the sentences around them are true is read by a person or by the docs audit, against the code.
