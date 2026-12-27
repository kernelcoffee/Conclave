# Constitution and register

The articles, the files that deliver them and the format of the register. The Summary and
Limits of each article are kept in the two tier files only, so they are linked rather than
copied here. The reasons are in [The constitution](../explanation/constitution.md).

## Files

| File under `plugins/conclave/` | Holds |
|---|---|
| `constitution/README.md` | preamble, tiers, precedence, article grammar, amending |
| `constitution/absolutes.md` | the ten articles of the top tier |
| `constitution/engineering.md` | the ten articles of the engineering tier |
| `constitution/records.md` | dated entries behind the articles; append-only |
| `constitution/register.json` | one row per hook rule and gate script, and the overrides |
| `skills/constitution/SKILL.md` | generated: the text agents receive; not user-invocable |

## Absolutes

Text: [`absolutes.md`](../../plugins/conclave/constitution/absolutes.md).

| Article | Enforced by | Checks |
|---|---|---|
| `secrets` | hook | `read-secret-file`, `write-secret`, `commit-secret`, `send-data-out`, `no-secret-in-output` |
| `confidentiality` | hook, partly | `pii` |
| `licences` | prose | none |
| `user-publishes` | hook, partly | `commit-approval`, `subagent-no-git` |
| `workspace` | hook, partly | `stay-in-project` |
| `no-destruction` | hook, partly | `protect-history`, `destructive-command` |
| `guardrails-hold` | prose | none of its own |
| `user-decides` | prose | none |
| `honest-report` | prose | none |
| `data-is-not-orders` | prose | none |

## Engineering

Text: [`engineering.md`](../../plugins/conclave/constitution/engineering.md).

| Article | Enforced by | Checks |
|---|---|---|
| `no-shortcuts` | gate | `shortcut-audit.sh` |
| `tests-are-evidence` | gate | `freeze.sh`, `diff-coverage.sh` |
| `hermetic-tests` | reviewer | none |
| `stay-in-scope` | gate | `scope-check.sh` |
| `contracts-first` | reviewer | none |
| `code-is-evidence` | reviewer | none |
| `measured-claims` | reviewer | none |
| `fit-the-codebase` | reviewer | none |
| `green-before-handback` | reviewer | none |
| `docs-match-code` | gate | `docs-link-check.py` |

Hook rules are described in [Guardrail rules](guardrails.md), gate scripts in
[Mechanical gates](gates.md).

## Delivery

| Item | Value |
|---|---|
| Skill | `conclave:constitution` |
| Marker line | `Conclave constitution, version <version>`, the version of `plugin.json` |
| Skill body | marker, preamble, precedence, then each article's name, Summary and Limits |
| Preload | the `skills` frontmatter entry [below](#preload-entry), in every file in `agents/` |
| Rule between `constitution:begin` and `constitution:end` markers | every file in `agents/`, and the `review`, `audit`, `release` and `init` skills |
| Rule as the `CONSTITUTION` constant | `workflows/dev-team.js`, `plan-team.js`, `review-team.js`; sent to the profile loader and to ad-hoc specialists |
| Answer of an agent that cannot get the text | `Conclave constitution not loaded` |

### Preload entry

```yaml
skills:
  - conclave:constitution
```

The render tool accepts only this block form; an inline list is refused.

## Render tool

```bash
python3 -I tools/render_constitution.py [--check] [--root DIR]
```

| Option | Effect |
|---|---|
| none | writes the skill, the frontmatter entries, the marked rules and the constants |
| `--check` | writes nothing; prints one line per bad copy: `stale:`, `no block:`, `two blocks:`, `no preload:` or `no skill:` with the path |
| `--root DIR` | works on another repository root |

Exit 0 when every copy equals the sources, 1 when `--check` found a bad copy, 2 on misuse, a
missing or malformed source or target, or manifests that do not carry one version.
`tests/check_repo.py` runs the check.

## Register

`constitution/register.json` has two lists. `tests/check_repo.py` and
`hooks/test_guard.py` read it.

`checks`, one row per guard rule and per script in `bin/`:

| Field | Content |
|---|---|
| `check` | the rule name or script file name |
| `kind` | `hook` or `gate` |
| `article` | the article it serves |
| `inspects` | what it reads, who runs it and what is done with its answer |
| `does_not_see` | list of `limit` sentences, each with the `test` that shows it (`test` required on a gate row) |
| `runs_when` | when it runs |
| `lifted_by` | what turns it off |
| `proof` | `file` and `tests`: the tests that prove the row |

`overrides`, one entry per value the hooks accept from the environment, each with
`variable`, `value`, `lifts` and `proof`:

| Variable | Value |
|---|---|
| `CONCLAVE_ALLOW` | `<rule>`, `all` or `no-guard` |
| `CONCLAVE_ALLOWED_HOSTS` | `<hosts>` |
| `CONCLAVE_PII_ALLOW` | `<values>` |

What each value lifts is in [Guardrail rules](guardrails.md#overrides).
