# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What Conclave is

A Claude Code plugin (plus its own single-plugin marketplace) that ships a full software
team as subagents and a lead that sizes each task before spending tokens. It generalises
the adversarial dev team that used to be copied into Lectern and SteamSelfGifter.
`docs/explanation/` and `docs/reference/` hold the contract between the pieces; read them
before changing an agent, a skill or a workflow.

## Layout

```
.claude-plugin/marketplace.json     marketplace with one plugin, source ./plugins/conclave
plugins/conclave/
  .claude-plugin/plugin.json        manifest
  settings.json                     "agent": "conclave:lead"
  agents/*.md                       one file per role; lead.md is the orchestrator; verifier and
                                    test-auditor are the mechanical and adversarial gatekeepers
  skills/<command>/SKILL.md         /conclave, /conclave:init, :plan, :review, :release, :audit
  skills/stack-<name>/SKILL.md      stack knowledge packs (not user-invocable)
  skills/writing-docs/SKILL.md      document structure and Mermaid patterns (docs-writer, lead)
  skills/constitution/SKILL.md      generated: the constitution as every agent receives it; never edited by hand
  constitution/                     the source: README.md (preamble, precedence), absolutes.md, engineering.md,
                                    records.md (dated reasons), register.json (each hook and gate tied to its article)
  workflows/dev-team.js             the pipeline; shaped by exec from the lead
  workflows/plan-team.js            plan only: analysis stage, then design study (exec.mode design), pm, architect
  workflows/review-team.js          review and refute only
  bin/shortcut-audit.sh             generic gate scripts QA and the verifier run
  bin/diff-coverage.sh
  bin/scope-check.sh                changed files must stay under allowed prefixes
  bin/freeze.sh                     sha256 freeze and verify of the contract tests
  bin/docs-link-check.py            broken links in, and to, the files the docs-writer modified
  hooks/hooks.json, hooks/guard.py  guardrails the harness enforces (secrets, git, scope); test_guard.py
  templates/conclave.json           profile template
  schemas/conclave.schema.json      profile schema
tools/render_constitution.py        writes the generated skill and the rule in each carrier; not shipped
tests/test_gate_*.py                one test file per gate script, with tests/gate_fixtures.py
docs/explanation/                   principles, task lifecycle, review findings, guardrails, agent file conventions
docs/reference/                     tiers and models, profile, exec and return shapes, roles, commands, gates, stack packs
docs/how-to/                        update or develop the plugin, check web links, migrate, add a stack
docs/design.md                      where each section of the former design document went
```

## Commands

```bash
CLAUDE=~/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude   # or `claude` if on PATH
$CLAUDE plugin validate plugins/conclave        # manifest and layout
$CLAUDE plugin validate .                       # marketplace
$CLAUDE --plugin-dir plugins/conclave           # try the plugin in a session; /reload-plugins after edits
bash -n plugins/conclave/bin/*.sh && shellcheck plugins/conclave/bin/*.sh
python3 -I tests/test_docs_links.py                  # link check script, on throwaway repositories
python3 -I plugins/conclave/hooks/test_guard.py      # guardrail rules, offline
python3 -I tests/check_repo.py --base origin/main   # JSON, schema, packs, version bump
node tests/workflows.test.mjs                       # workflow control flow
python3 -I tools/render_constitution.py             # regenerate the skill and the rule; --check lists stale copies
(for t in tests/test_gate_*.py; do python3 -I "$t" || exit 1; done)   # the four gate scripts
```

Workflow scripts use top-level `return`, which `node --check` rejects on its own. To
syntax-check one, prefix a stub line defining `args, agent, parallel, pipeline, phase,
log, budget`, wrap the body in `async function main(){…}`, and replace `export const meta`
with `const meta`, in a scratch copy.

## Conventions

- Agent bodies carry no project names, paths, commands or framework names. Anything
  project-specific comes from `.claude/conclave.json` through the prompt, or from a stack
  pack. See `docs/explanation/agent-files.md`.
- The script never decides tier, rounds, lenses or models; the lead does, in `exec`.
  Keep that split when adding a phase.
- Return shapes (`SPEC`, `PLAN`, `DEV`, `CHALLENGE`, `FINDINGS`, `VERDICT`, `TESTS`,
  `DOCS`, `QA`) are shared by the scripts and the agents' "What you return" sections.
  Change both or neither.
- Adding a stack: a `skills/stack-<name>/SKILL.md` with the five sections, the enum entry
  in the schema, a row in `docs/reference/stack-packs.md`. No agent or script changes.
- The constitution is edited in `plugins/conclave/constitution/` only: an article's Summary
  or Limits line, then `python3 -I tools/render_constitution.py`. A changed line needs a new
  dated entry in `records.md`. The generated skill and the rule between the markers in
  agent files, command skills and workflow scripts are never edited by hand.
- Plugin agents ignore `permissionMode`, `hooks` and `mcpServers`. Write limits are prose.
- Subagents never commit. The lead proposes a commit and waits. The guardrail hooks
  enforce this and the secrets, history and scope rules; a deny reason never contains
  the matched value, and rule names are stable (CONCLAVE_ALLOW refers to them).
- Escalation is uniform: a workflow returns status `needs-human` with `decision_request`
  from any phase; the lead handles every one the same way.
- The functional spec in the plan document is the authority; agents trace technical
  choices to it. Nothing is built before the user approves the document.
- Workflow names never collide with skill names (`plan-team`, `review-team`, `dev-team`
  versus the `plan`, `review`, `conclave` skills); every workflow also accepts a plain
  task string as `args`.
- Stages: the script runs one stage per launch (`exec.stage`) and returns `state` for the
  next; the lead owns pacing and the plan document. Keep stages resumable: everything a
  later stage needs must be in `state`.

## Git

- Conventional commit subjects with a scope: `feat(agents): …`, `fix(workflow): …`,
  `docs: …`, `chore: …`.
- Bump `version` in both `plugins/conclave/.claude-plugin/plugin.json` and
  `.claude-plugin/marketplace.json` together, in every change that touches `plugins/`:
  installs are cached by version, so an unchanged version never reaches users. CI
  (`.github/workflows/ci.yml`) fails a pull request that forgets. Then run
  `python3 -I tools/render_constitution.py`: the generated skill carries the version, and
  the repository check fails on a bump without it.
