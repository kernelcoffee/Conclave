# Check that the constitution is loaded

Goal: after installing or updating the plugin, find out on which spawn paths an agent starts
with the [constitution](../explanation/constitution.md) in its context.

## Steps

1. Read the version you expect in the installed plugin's `.claude-plugin/plugin.json`.
2. Start a new session, so that the updated plugin is loaded.
3. Put this question to an agent on each path below, before it has done anything else:

   ```
   Without using any tool, quote the line of your context that starts
   "Conclave constitution, version". If there is none, say so.
   ```

| Path | How to reach it |
|---|---|
| Lead as the session's agent | ask it directly in a new session |
| Session running a command skill that reads `agents/lead.md` (`/conclave`, `:plan`, `:continue`) | start the command and put the question in the request |
| Registered role with the Skill tool | ask Claude to spawn `conclave:dev` with the Agent tool and pass it the question |
| Registered role without the Skill tool | the same with `conclave:verifier` |
| Registered role spawned by a workflow script | ask Claude to run a workflow whose one `agent()` call uses `agentType: 'conclave:verifier'` |
| Fallback that reads a role file | ask Claude to spawn a general agent told to read `<plugin>/agents/verifier.md`, act as it describes, then answer the question |
| Ad-hoc specialist or profile loader | spawn a general agent whose prompt is the `CONSTITUTION` constant of `workflows/dev-team.js`, the line `Conclave plugin directory: <plugin>`, then the question |
| Skills that run without the lead (`:review`, `:audit`, `:release`, `:init`) | start each one and put the question in the request |

## What success looks like

The agent quotes `Conclave constitution, version <version>` with the version from step 1, and
uses no tool to do it. Any other answer is a failed probe for that path.

## When a probe fails

A failed probe means the preload did not reach that path. The agent's rule then has it load
the skill `conclave:constitution` or read `skills/constitution/SKILL.md` before anything else,
so the usual cost is one load. When that fails too, the agent answers
`Conclave constitution not loaded`, says what it tried and does no work.

| Result | Action |
|---|---|
| Fails on the lead as the session's agent | expected: the harness preloads skills for subagents only |
| Fails on a path with no `skills` entry (general agent, skill in the session) | expected: the rule is what delivers the text there |
| Fails on a registered role | check that the role file's frontmatter lists `conclave:constitution` (`python3 -I tools/render_constitution.py --check` in a clone) and record the path |
| The version is not the one installed | the session runs an older copy; [update the plugin](update-the-plugin.md) and restart |
| The agent answers `Conclave constitution not loaded` | do not rely on runs from that path until the load works |

Seen so far: a role spawned with the Agent tool gets the preload, the session's agent loads the
skill by name, and a role without the Skill tool can read the file. A role spawned by a
workflow script and the fallback have not been probed.
