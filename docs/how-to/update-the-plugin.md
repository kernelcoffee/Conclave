# Updating the plugin

```bash
claude plugin marketplace update conclave     # fetch the new catalog
claude plugin update conclave@conclave        # install the new version
```

Restart Claude Code (or run `/reload-plugins`) to load it. An update is picked up only
when the version number changes; every release bumps it.

You do not need to run `/conclave:init` again. The profile in each project belongs to
that project and keeps working: new profile keys are optional and default to off, with one exception:
`docs.diataxis` has no default, and absent means you have not been asked yet (the lead
asks at the next task at T1 or above). To see what a new version offers, run
`/conclave:init` without `--force`: on an existing profile it validates it against the
current schema, lists the keys you do not use yet, reports check commands or paths that no
longer exist, and says when the `docs.diataxis` question is still open. It changes nothing.

Installing from a local clone is in [Developing the plugin](develop-the-plugin.md).
