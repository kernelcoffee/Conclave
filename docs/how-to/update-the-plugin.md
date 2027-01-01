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

The default `pace` is `plan`: once you approve the plan document, build, review and
finish run through and stop only on decisions. A profile that names `"pace": "step"` keeps
it, also through `/conclave:init --force`. To take the default, set `"pace": "plan"` or
remove the line. A run already open keeps the pace its plan document records; to change
it, [resume it with `--pace`](../explanation/task-lifecycle.md#stages-pace-and-the-plan-document).
This does not work for a run already launched as one `all` run (pace `auto`, after the
approval): it cannot be re-paced.

Installing from a local clone is in [Developing the plugin](develop-the-plugin.md).
