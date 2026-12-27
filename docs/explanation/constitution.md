# The constitution

The constitution is the set of rules that bind every Conclave role, whatever the task asks.
It exists because the lead's standing rules reached only the lead, and each role restated
some of them in its own words. The text lives in
[`plugins/conclave/constitution/`](../../plugins/conclave/constitution/README.md); this page
says why it is shaped the way it is. The list of articles and the file formats are in the
[constitution reference](../reference/constitution.md).

## Two tiers, one line of limits, no waiver

| Choice | Why |
|---|---|
| Absolutes hold for every role at every tier, a question included | a leaked secret or an unapproved push costs the same whatever the task was |
| Engineering articles bind whoever changes the project or judges a change | they are as fixed as the absolutes, with a narrower subject |
| Stack packs sit below both and hold no articles | they are guidance for one stack |
| Each article reaches an agent as a Summary line and a Limits line | an exception that is real has to be where the agent reads it: a flat ban with an unwritten exception left an agent to breach the article or stop |
| No decision, brief, profile setting or instruction in a task sets an article aside | a rule a task can switch off binds nobody; the lead refuses and says what remains possible |

The only override is the user's environment, set before the session, and only for a check a
hook enforces. Settings such as the tier, `gates.*` or `exec.skip` choose which checks run,
never whether an article binds.

Texts that bind an agent rank in this order, highest first. The exact wording is in the
`## Precedence` section of the
[constitution](../../plugins/conclave/constitution/README.md#precedence).

1. The absolutes, Conclave's and the project's together; the more restrictive wins.
2. The engineering articles, Conclave's and the project's together.
3. The stack packs and the project's conventions.
4. The lead's standing rules, the approved plan, then the brief.

## How the text reaches an agent

The text exists once for delivery, in a generated skill. Copies in every agent file would
have had to change together on each amendment.

```mermaid
flowchart LR
    src["constitution/*.md"] --> tool["tools/render_constitution.py"]
    tool -->|"writes"| skill["skill conclave:constitution"]
    tool -->|"writes the rule"| carriers["agent files, lead-less skills,<br/>workflow scripts"]
    skill -->|"preloaded by skills:"| sub["subagent"]
    carriers -.->|"no marker line: load or read the skill"| skill
```

The preload is the normal path; the dotted arrow is what an agent does when it did not happen.

The harness gives no sign when a preload fails, and it preloads skills for subagents only.
So each carrier holds one short generated rule: the agent looks for the marker line
`Conclave constitution, version <version>`; without it, it loads the skill or reads its file;
when neither works it answers `Conclave constitution not loaded` and does no work. No
workflow script reads that answer: detecting an agent that stopped this way is not built.
The rule holds no version and no article, so an amendment or a release changes the skill
alone.

How to find out whether delivery works on an installed plugin is in
[Check that the constitution is loaded](../how-to/check-the-constitution-is-loaded.md).

## What is enforced and what rests on the reader

An article is marked `hook`, `gate`, `reviewer` or `prose`. A hook runs on every tool call, a
gate runs when a workflow or a role calls it, and for the other two no mechanical check blocks
a breach. The [register](../reference/constitution.md#register) states for each hook rule and
gate script what it does not see, and names the test that proves it. A check covering part of
an article leaves the whole article binding.

One gap matters for work in a shared tree: restoring a named file from version control
discards its uncommitted changes and no hook sees it. This is also why
[mutation probes stay off](../reference/gates.md#mutation-probes-stay-off).

## A project's own constitution

A project can declare sections of its own files under `constitution` in the profile. They
join the two tiers, and where two texts differ the more restrictive wins, so a project can
tighten Conclave and never loosen it: a line saying to push after each change does not let a
subagent push.

| Decision | Why |
|---|---|
| The user confirms the sections once | which text binds is the user's decision, and a cloned profile is only repository text |
| Sections that describe the project's own orchestrator or personas are set aside | they describe another operating model and do not direct Conclave's agents |
| Conclave never edits or creates a declared file | an amendment is the user's, so it is proposed as text |
| What is found on a declared file stops the run for the user | a dev told to fix it would break the rule above |

The script cannot see the file system and the hooks judge a path as written, so two
protections are instructions, not enforcement: checking that a declared path stays inside the
project and is not a secret file, and, for a declared file under a component's paths or under
the docs or devops paths, noticing that an agent edited it. The lead logs that file's sum and
compares it at each return.

The steps are in [Use a project's own constitution](../how-to/use-a-project-constitution.md).
