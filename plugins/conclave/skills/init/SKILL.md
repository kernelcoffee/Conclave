---
name: init
description: Create the Conclave project profile (.claude/conclave.json) by scanning the repo for components, stacks, check commands, docs, CI and gates. Run once per project before /conclave, and again when the build or test setup changes.
argument-hint: "[--force]"
user-invocable: true
---
Write `.claude/conclave.json` for the current project. The profile is the only per-project artifact the Conclave team needs; everything the agents used to hard-code (paths, commands, stacks, stakes) lives here.

Arguments: `$ARGUMENTS`. If the file already exists and `--force` is not given, do not rewrite it. Instead:

1. Validate it against `${CLAUDE_PLUGIN_ROOT}/schemas/conclave.schema.json` (same command as in step 2) and report any error with the path of the offending key.
2. Compare it with `${CLAUDE_PLUGIN_ROOT}/templates/conclave.json` and list the keys the template has that the profile lacks, one line each with what it does (from the schema `description`). These are features added by a newer Conclave; they are optional and default to off.
3. When the profile has no `docs.diataxis` key, say that the documentation layout question (does the project's documentation follow Diátaxis?) is still open, and that the lead will ask it at the next task at T1 or above when `docs.paths` is non-empty. Do not ask it here and do not write the key.
4. When the profile has no `constitution` key, say that the project constitution question (which sections of the project's own files bind Conclave?) is still open, and that the lead asks it at the next task at T1 or above. Do not ask it here and do not write the key.
5. Check that every command in `checks`, `build` and `e2e` still exists (the script or binary is there) and that every `paths` entry still exists; report what moved.
6. Stop. The user edits the profile, or runs `/conclave:init --force` to regenerate it.

<!-- constitution:begin (generated; do not edit) -->
## Constitution

The Conclave constitution binds you: a preamble, the precedence and the articles of two tiers, each article with its limits. It must be in your context before you act. You recognise it by its marker line, which starts `Conclave constitution, version` and ends in a version number, with those parts under it; this section is not it.

When the marker line is not in your context, load the skill `conclave:constitution` before anything else, or read the file `skills/constitution/SKILL.md` in the Conclave plugin directory, `${CLAUDE_PLUGIN_ROOT}`; where that name is not filled in, the directory is the one your task, or the skill you are running, gives for the plugin. When neither gives you the text, stop: answer `Conclave constitution not loaded`, say what you tried, and do no work.
<!-- constitution:end -->

## 1. Scan

Read before you guess; name only paths and commands you verified exist.

- **Components and stacks.** Look for build files and map them to stack packs: `pyproject.toml`, `setup.py`, `requirements*.txt` → `python` (plus `fastapi` when FastAPI is a dependency, `django` when Django is); `package.json` → `typescript` (plus `react` when React is a dependency); `CMakeLists.txt`, `*.pro`, `*.qbs` or any `.cpp`/`.h` sources → `cpp` (plus `qt6` when the build references `Qt6`/`find_package(Qt6`, or `qt5` when it references `Qt5`/`QT +=` in a `.pro`; never both); `Cargo.toml` → `rust`; `*.toc` with `.lua` files → `lua`; shell-only repos → `shell`; anything else → `generic`. A build file in a subdirectory (`backend/`, `frontend/`, `src/`) marks that directory as a component's path. One build file at the root means one component whose path is the source directory.
- **Checks.** From `pyproject.toml` (ruff, mypy, pytest config), `package.json` scripts (`lint`, `test`, `test:run`, `build`, `test:e2e`), `CMakeLists.txt` (`ctest`), `Cargo.toml` (`cargo clippy`, `cargo test`), `manage.py` (`python manage.py check`, `python manage.py makemigrations --check`), `Makefile` targets, and CLAUDE.md's Commands section. Prefer the exact commands CLAUDE.md documents, including venv paths such as `backend/.venv/bin/...`. Fast checks go in `checks` (lint, typecheck, unit tests); slow ones in `build` and `e2e`.
- **Tests.** Test directories and globs per component (`tests/`, `backend/tests/`, `src/**/*.test.ts`, `e2e/`).
- **Coverage.** `pytest-cov`, `diff-cover`, vitest `coverage` reporters, `gcov`/`lcov`, `cargo-llvm-cov`. Fill `coverage.command` and `coverage.report` only when the tooling is installed or declared; otherwise omit `coverage` and leave `gates.coverage_changed_lines` out.
- **Base ref.** `git symbolic-ref refs/remotes/origin/HEAD` gives `origin/<branch>`; fall back to `git branch --show-current` with the `origin/` prefix, else `origin/main`.
- **Docs.** `docs/`, `README.md`, `CONTRIBUTING.md`, and any roadmap or todo file CLAUDE.md names. `CLAUDE.md` goes under `docs.never` unless CLAUDE.md itself asks to be kept current; a file declared under `constitution` goes there in every case, as Compose says. Propose `docs.plans` as `docs/plans/`, the directory where the lead writes the working plan document of each task (reuse an existing plans directory only when every file git tracks there is a plan document: named `<YYYY-MM-DD>-<slug>.md` and carrying the plan template's `- **Tier:**` line; a directory that holds decision records or other committed documents is not proposed, because the lead ignores the plans directory). Plan documents are not committed by default: the lead adds that directory to `.gitignore` on the first task. Leave `docs.commit_plans` out; it is the opt-in for a project that wants its plans committed, so mention it only when the user raises the question, and do not ask about it.
- **Project constitution.** Look for the text the project already binds its contributors or agents with: headings of CLAUDE.md that name tiers of rules (absolutes, non-negotiables, engineering rules), an orchestration protocol or personas; any file git lists whose name contains `constitution`, in any case; and agent files local to the project (`.claude/agents/`). For each candidate file propose which headings are absolutes, which are engineering rules and which are set aside because they describe the project's own orchestrator or personas. A candidate is a file git lists inside the project: never a secret file, never a file outside it, and never one reached through a symbolic link that leaves it. These are candidates only; the user says under Compose which ones bind.
- **Pace.** Propose `"pace": "plan"` (build, review and finish run through after the plan is approved, and the hand comes back at the commit proposal); the user sets `step` to stop after every stage, or `auto`, per project. With `--force` over a profile that already has `pace`, read that value before you overwrite the file and carry it over without asking, in place of the proposal.
- **DevOps.** `.github/workflows/*.yml`, `Dockerfile`, `docker-compose*.yml`, `scripts/`, and whether CLAUDE.md says `podman` or `docker`. Version files that must be bumped together (`pyproject.toml`, `package.json`, `Cargo.toml`, `CMakeLists.txt` project version) go in `devops.release`.
- **Contracts.** Two components where one calls the other over HTTP, WebSocket, IPC or a shared schema get a `contracts` pair.
- **Conventions and pitfalls.** Take project rules from CLAUDE.md's Conventions or Rules section into the matching component's `conventions`. Leave `pitfalls` with a TODO line unless CLAUDE.md states gotchas explicitly.
- **Risky paths.** Migrations directories, auth modules, anything that deletes files or touches secrets go in `tier_overrides.risky_paths`.

## 2. Compose

Start from `${CLAUDE_PLUGIN_ROOT}/templates/conclave.json` and keep only what applies.

Ask the user two questions with AskUserQuestion. The first: does the project's documentation follow Diátaxis? Options, recommended first: yes (the documentation agent files what it writes in four directories by kind, as the "Diátaxis" section of `conclave:writing-docs` says, and moves older text there in small steps, only when a task edits it; `docs/` joins `docs.paths` when none of its entries ends with `/`) or no (it keeps the documentation's existing structure). Write the answer as `docs.diataxis`, `true` or `false`; on a yes, when no entry of `docs.paths` ends with `/` (the scope gate reads an entry without one as a single file), add `docs/` to it and say so in the report. It is the user's decision for this project, so never set it without asking. With `--force` over a profile that already has `docs.diataxis`, read that value before you overwrite the file, carry it over without asking, and apply the same `docs/` rule when it is `true`.

The second: which sections of the project's own files bind Conclave? Show the candidates of the Scan, each file with the headings proposed as `absolutes`, `engineering` and `set_aside`, and ask once. Options: the proposed sections, recommended first when there are candidates (the absolutes and the engineering sections bind every Conclave agent in this project together with Conclave's own articles, the more restrictive text winning; the set-aside sections do not direct them; no agent edits the files that hold these sections, so a change one of them needs, a list of commands included, is proposed to the user as text); none (Conclave's own articles bind alone); or the user's correction. Write `constitution` only from the answer: a list of sources, each with `file` and the headings as they stand in it without their `#` marks, or an empty list for none. Add each file it names to `docs.never`, whatever that file says about being kept current: the documentation agent owns `docs.paths` and would otherwise be told to edit it. With `--force` over a profile that already has `constitution`, read that value before you overwrite the file and carry it over without asking, with the same `docs.never` entries. Conclave never edits or creates a file the key names; an amendment is proposed to the user as text.

Validate against `${CLAUDE_PLUGIN_ROOT}/schemas/conclave.schema.json`:

```bash
python3 -c "import json,sys; from jsonschema import validate; validate(json.load(open('.claude/conclave.json')), json.load(open(sys.argv[1])))" "${CLAUDE_PLUGIN_ROOT}/schemas/conclave.schema.json"
```

If `jsonschema` is not installed, check by hand: `name`, `base`, `components` present; every component has `name`, `paths`, `stacks`, `checks`; every stack is in the schema's enum; no keys outside the schema.

Values you cannot infer get a visible marker inside the value so the user fills them in: `"stakes": "TODO: what a severity-high defect does to a real user"`, `"security": {"threat_model": "TODO: who can reach the app and what must never leak"}`, `"pitfalls": ["TODO: what this codebase gets wrong under pressure"]`. With `--force` over an existing profile, a value the user already filled in for one of these is carried over, never replaced by the marker.

## 3. Write and report

With `--force` over an existing profile, first make sure its text is not lost, since values filled in by hand may be in no commit. Run `git status --porcelain --ignored --untracked-files=all -- .claude/conclave.json`. When it succeeds and prints nothing, the last commit holds the file. In any other case (new, changed or ignored, or no repository), create `.claude/conclave/`, copy the file with `cp -n .claude/conclave.json .claude/conclave/profile-<YYYYMMDD-HHMMSS>.json`, and overwrite it only once `cmp` finds the two equal. The copy is the user's to delete.

Then see that git ignores the copy: one it does not ignore could be committed, private values included, or be taken by the scope check of the next task for an agent's edit to revert. Run `git check-ignore -q` on it. On exit code 1, add `.claude/conclave/` to `.gitignore`, the line the lead adds there for its working files, and run it again; when the copy is still not ignored, tell the user to move it out of the project before the next task or commit.

Write `.claude/conclave.json` (create `.claude/` if needed). Then print, in this order:

1. The profile you wrote, as a fenced JSON block, and the path of the copy of the former one when you made one, with the line you added to `.gitignore` for it, if any.
2. The TODO fields the user should fill, one line each.
3. Commands you listed but could not run to confirm (missing venv, missing node_modules), one line each.
4. If `.claude/agents/` or `.claude/workflows/dev-team.js` exist in this project: say that the Conclave plugin replaces that local team, list those files as candidates for deletion, and note that the "Agent team" section of CLAUDE.md should point at `/conclave` instead. Local agent files that belong to the operating model the user declared under `constitution` are not candidates for deletion: they stay, and so does the section of CLAUDE.md that describes them. Do not delete anything.

Ask no question other than the two under Compose, the documentation layout one and the project constitution one; the user edits the file afterwards.
