# Profile

## Profile (`.claude/conclave.json`)

See `plugins/conclave/schemas/conclave.schema.json`. Key fields the scripts rely on:
`name`, `base`, `components[]` (`name`, `paths`, `tests`, `stacks`, `ui`, `checks`,
`build`, `e2e`, `coverage`, `setup`, `pitfalls`, `conventions`), `contracts`, `stakes`,
`security`, `docs`, `devops`, `gates`, `git`, `models`, `tier_overrides`.

Two `docs` keys govern plan documents: `docs.plans` is the directory for working plan
documents (default `docs/plans/`), and `docs.commit_plans` is a boolean, default `false`.
While it is `false` the lead adds the plans directory to `.gitignore` and no commit slice
holds the plan document; `true` puts the plan in the first slice. See [Plan documents stay
local](../explanation/task-lifecycle.md#plan-documents-stay-local).

`docs.diataxis` is a boolean with no default: the project user's yes or no on whether
its documentation follows Diátaxis; absent means not asked yet. `/conclave:init` asks for
a new profile (yes recommended) and carries an existing answer over on `--force`; on an
existing profile without the key it reports the question as open and writes nothing. The
lead asks once, with AskUserQuestion, at the first task at T1 or above when `docs.paths`
is not empty, writes the answer and says so; it never asks when the key is present. A yes
adds `docs/` to `docs.paths` when no entry ends with `/` (the scope gate reads an entry
without the slash as one file). The lead names `.claude/conclave.json` in
`exec.lead_files` only while its difference from `profile.base` is the answer, that
`docs/` entry or a profile fix the user approved; any other change keeps it out so the
scope gate catches it, and an untracked profile is proposed for a commit first. See
[Documentation presentation](../explanation/documentation.md#documentation-presentation-skillswriting-docsskillmd).

## The profile

`.claude/conclave.json` describes the project: `pace` (how often a task pauses), `components` (each with `paths`, `tests`,
`stacks`, `checks`, optional `build`, `e2e`, `coverage`, `setup`, `pitfalls`,
`conventions`, `ui`), `contracts` between components, `stakes` (what severity `high`
means here), `security.threat_model`, `docs` (including `docs.plans`, where plan documents go, and `docs.commit_plans`, default `false`: plan documents stay out of commits and the lead ignores the plans directory; `true` commits them with the change; `docs.diataxis`, a yes or no the user sets for each project with no default, see "Documentation layout"), `devops`, `gates`, `git`, `models` and
`tier_overrides`. Start from `plugins/conclave/templates/conclave.json`; the schema is
`plugins/conclave/schemas/conclave.schema.json`. Findings are routed to the dev that owns
the path, the docs writer, or devops by matching these entries. The same entries drive
`bin/scope-check.sh` and `bin/freeze.sh`, which the verifier runs so that path ownership
and frozen contract tests are enforced mechanically, not by prose.

## Documentation layout

What `docs.diataxis` is and how existing documentation moves is explained in [Documentation layout](../explanation/documentation.md#documentation-layout).

| Answer | Effect |
|---|---|
| `true` | The docs-writer files new text in `tutorials/`, `how-to/`, `reference/` or `explanation/` under the first `docs.paths` entry that ends with `/`. When no entry ends with `/`, the yes adds `docs/`, because the scope gate reads an entry without the slash as one file. A missing directory is created with a short index file. |
| `false` | Nothing changes: the documentation keeps its structure. |
