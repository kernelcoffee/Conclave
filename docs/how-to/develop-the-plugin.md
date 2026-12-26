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

Tests, the same ones CI runs on every push and pull request:

```bash
python3 -I tests/check_repo.py                    # JSON, schema, stack packs, versions
python3 -I plugins/conclave/hooks/test_guard.py   # guardrail rules
node tests/workflows.test.mjs                     # workflow control flow, fake agents
```

Updating an installed copy is in [Updating the plugin](update-the-plugin.md).
