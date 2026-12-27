# Developing the plugin

From a local clone, for development:

```bash
git clone https://github.com/kernelcoffee/Conclave.git
claude plugin marketplace add ./Conclave
claude plugin install conclave@conclave
```

Development loop, from the project you want to try it on:

```bash
claude --plugin-dir /path/to/Conclave/plugins/conclave
```

then `/reload-plugins` after editing an agent, skill or workflow. Validate with
`claude plugin validate plugins/conclave` from the clone.

After a change to an article, the preamble or the precedence, and after every version bump
(the skill's marker line carries the version), generate the constitution again from the clone:

```bash
python3 -I tools/render_constitution.py          # write the skill and every copy of the rule
python3 -I tools/render_constitution.py --check  # prints nothing when all copies match
```

An amendment also adds a dated entry to `plugins/conclave/constitution/records.md` and updates
`register.json` when a check changed.

Tests, the same ones CI runs on every push and pull request:

```bash
python3 -I tests/check_repo.py                    # JSON, schema, stack packs, versions, constitution
python3 -I plugins/conclave/hooks/test_guard.py   # guardrail rules
node tests/workflows.test.mjs                     # workflow control flow, fake agents
bash -n plugins/conclave/bin/*.sh && shellcheck --severity=warning plugins/conclave/bin/*.sh
python3 -I tests/test_docs_links.py               # link check script
python3 -I tests/test_gate_scope_check.py         # the four gate scripts, a few minutes together
python3 -I tests/test_gate_freeze.py
python3 -I tests/test_gate_shortcut_audit.py
python3 -I tests/test_gate_diff_coverage.py
```

On a branch, `python3 -I tests/check_repo.py --base origin/main` also checks the version bump,
the amendment records and rule 12 of `lead.md`:

| Check | Compares |
|---|---|
| version bump | triggered by the files under `plugins/` that differ between commits (`origin/main...HEAD`), so commit first: uncommitted changes there do not trigger it |
| records only added, amendments recorded, rule 12 unchanged | the working tree with the commit that `HEAD` and the base have in common |

Updating an installed copy is in [Updating the plugin](update-the-plugin.md).
