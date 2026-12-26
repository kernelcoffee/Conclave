# Migrating a project with the legacy team

Projects that carry their own `.claude/agents/*.md` and `.claude/workflows/dev-team.js`
get the same pipeline from the plugin. Run
`/conclave:init`, compare the generated profile with the project's CLAUDE.md commands,
move project-specific lines from the old agent files into the profile's `pitfalls`,
`conventions`, `stakes` and `security.threat_model`, then delete the local agents and
workflow and point the "Agent team" section of CLAUDE.md at `/conclave`. The gate scripts
`scripts/check-coverage.sh` and `scripts/shortcut-audit.sh` are replaced by the plugin's
`bin/diff-coverage.sh` and `bin/shortcut-audit.sh`, driven by the profile's `coverage` and
`gates` entries, and `bin/scope-check.sh` and `bin/freeze.sh` take over any local scope or
checksum gates.
