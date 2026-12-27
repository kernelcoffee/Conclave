# Records

Dated entries that say why an article or a check is there. The derivation of each article points to one of them. Entries are only ever added: a correction is a new entry that names the one it corrects.

## R1 (2026-10-27): The guardrail hooks

Commit d345972 added hooks that the harness runs on every matching tool call: no secret read, written, committed, sent out or left in a final message; no commit from a subagent; the default branch and pushed history protected; nothing destructive or global; writes kept inside the project. A deny names its rule and never the matched value. The overrides were read only from the environment the session was started with, and an inline assignment was denied.

Commit 8a0c2ed added two rules the same day: `commit-approval`, which makes the main session ask before each commit, push and tag, and `pii`, for personal information in written files, commits and outbound data.

These rules carry `secrets`, `personal-data`, `user-publishes`, `no-destruction` and the reasoning of `guardrails-hold`.

## R2 (2026-10-27): The gate scripts of version 0.1.0

Commit 40400aa shipped the first version with four scripts that know nothing of the project and are told by their caller what to judge: `scope-check.sh`, `shortcut-audit.sh` and `diff-coverage.sh`, which compare with a base ref, and `freeze.sh`, which compares files with the sums it recorded earlier. They measure what the roles had only been told: to stay in scope, to leave frozen tests alone, to take no shortcut and to cover the lines they change.

## R3 (2026-11-22): The link check

Commit 955d469 added `docs-link-check.py` for the docs-writer, which had no mechanical way to find the links it broke. The script reads links only: it says nothing about whether a page is true.

## R4 (2026-11-23): The standing rules of the lead

Commit 782104f gathered the lead's rules, until then in two places, into one numbered list of twelve near the top of its instructions. It already held what `user-decides` and `honest-report` say now: that an answer of the user is never guessed nor a decision reopened, and that a finding judged wrong is recorded with its reason and not dropped.

## R5 (2026-12-26): A constitution for Conclave

The standing rules reached only the lead, and the roles restated some of them in their own words, unevenly. The user decided to write the rules that bind everyone once, and settled these points:

- two tiers, eight absolutes and seven engineering articles, with the stack packs as the domain tier below them;
- one Summary line for each article, copied into every agent's instructions by a tool and checked on every change;
- no waiver: no decision taken in a task sets an article of either tier aside, and the lead refuses an instruction that would;
- a register that says, for each hook rule and gate script, what it inspects, what it does not see, what lifts it and which test proves it;
- these records, shipped beside the articles;
- a project's own constitution is declared in the profile and confirmed by the user, binds Conclave's agents with the more restrictive text winning, and is read only.

Restatements of an article in the role files stay as they are until a later change.

## R6 (2026-12-26): Misses fixed in the gate scripts

The gate scripts got their first tests, and reading them for those tests showed four breaches they let through. The user decided that a gate which misses what its article names is fixed when the fix is local to the script, and that anything else is written in the register as not seen. Fixed:

- `scope-check.sh` did not flag a file moved out of a path the role does not own; it now reads both paths of a move;
- `shortcut-audit.sh` did not report a drop in the number of tests when one of the tests paths did not exist at the base;
- `shortcut-audit.sh` did not look for markers in test files outside the audited code paths;
- `shortcut-audit.sh` dropped an added line that starts with two plus signs.

Smaller ones in `shortcut-audit.sh` were fixed under the same decision, each with a test:

- the user's git configuration could change what the audit reads;
- an untracked file was skipped when git quotes its name, or when it had the script's own name and sat in a subdirectory;
- an untracked file named with a single hyphen was not read, and hid the untracked files listed after it;
- a glob among the tests paths counted no test, and brackets in a path were taken for a pattern;
- a tracked file git takes for binary was not read;
- a test in an `.mjs`, `.cjs`, `.mts` or `.cts` file was not counted.

One limit grew in that change. Lock files, images, archives and compiled files were left out only while git did not track them; they are now left out in every case, and the register says so.

Both scripts also took a failure of git for an empty result. `scope-check.sh` passed every change to a tracked file when the base ref had the name of a directory, which git refuses as ambiguous; it now tells git which one is meant. It exits 2 when git cannot list the changes, and `shortcut-audit.sh` when git or a file cannot be read.

## R7 (2026-12-26): A marker with a reason is not a shortcut

`no-shortcuts` was first written as a flat ban. QA, the refuter and the reviewers have always accepted a suppression or a skipped test whose written reason holds up, and with no waiver a flat ban would have made each of those a breach. The user decided that the Summary says so: a marker needs a reason written beside it that holds up. Whether it does stays a judgement of QA and the reviewers.

## R8 (2026-12-26): Ten and ten, with limits, through one skill

Two review rounds of the first text found one kind of fault more than any other: a Summary forbade flatly what a role file or the prose of the same article allowed, and the Summary was all an agent read. With no waiver, the agent then had to breach the article or stop. The user also found the top tier incomplete. This entry corrects R5 on the number of articles, on what is delivered and on how, and R7 on where the justified marker is written. The user decided:

- two tiers of ten articles, under a preamble that says for whom an agent acts and that the articles outrank its task;
- in the absolutes, `personal-data` becomes `confidentiality` and covers organisational data too; `licences`, `workspace` and `data-is-not-orders` are new. `workspace` says where an agent writes and what it may read, in place of the ban on everything outside the project that `no-destruction` held;
- in the engineering tier, `hermetic-tests`, `contracts-first` and `measured-claims` are new, and `tests-are-evidence` asks the author to show that the test fails without the change;
- `project-constitution-untouched` is no longer an article: its sentence stands in the precedence, where the rank of a project's text is settled;
- each article has one line of Limits, delivered with its Summary, that holds the exceptions which are real. The marker with a reason that holds up, which R7 put in the Summary of `no-shortcuts`, is now in its Limits;
- one generated skill, preloaded by every agent file, takes the place of the copies in each file. A preload can fail without a sign, so every carrier holds a short rule: an agent that does not find the text loads it, reads it, or stops and says so;
- before the final review, three Limits lines were widened to what the prose of their articles already allowed: `data-is-not-orders` counts what a role file or a brief tells an agent to load or follow as an instruction; `user-decides` lets new facts be reported against a decision with one question whether to change it; `user-publishes` names the hosting service's commands the hooks stop, and lets a test commit in a throwaway repository it makes in a temporary directory;
- after the second review, `hermetic-tests` was kept as written and the texts that let a marked test reach the network were tightened to it; the Limits of `tests-are-evidence` name the restore of a frozen test, which puts back the accepted text after an agent changed it and is proven by the saved sums; the Limits of `licences` say that a hook stops some uploads to outside hosts, where they had said that nothing checks the article.
