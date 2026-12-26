# Documentation

## Documentation presentation (`skills/writing-docs/SKILL.md`)

The docs-writer and the lead load one pack that says how each kind of document is
structured, when a table or a code block beats prose, when a diagram earns its place, and
the Mermaid patterns to use (flowchart, sequenceDiagram, stateDiagram-v2, erDiagram) with
the syntax that bites. The same pack carries the Diátaxis section: the four kinds and their
directories, how to tell which kind a text is, and the small-step rule, applied when
`docs.diataxis` is `true`. The analysis and a design study may each return `diagrams` (title, kind, mermaid); the
lead places the analysis's under Analysis > Current state and the study's under Technical
spec > Proposed model. In audit mode a stale diagram is a finding like a stale sentence. The stages, drawn the way
the pack asks:

```mermaid
stateDiagram-v2
    [*] --> planning: triage, plan document written
    planning --> approved: user approves the functional spec
    approved --> building: build stage
    building --> reviewing: pause (pace step)
    reviewing --> finishing: pause (pace step)
    finishing --> ready: QA green, commit plan
    ready --> done: commits land
    planning --> stopped: user abandons
```

## Diátaxis for the project's documentation

When `docs.diataxis` is `true`, the pack's "Diátaxis" section applies; agent bodies only
name the key and the section. The four kinds (tutorial, how-to guide, reference,
explanation) each have a directory (`tutorials/`, `how-to/`, `reference/`, `explanation/`)
under the first `docs.paths` entry that ends with `/`, or `docs/`. A missing directory is
created with an index file (`README.md`, or `index.md` to match the project). Small-step
rule: new text goes in the directory of its kind; a section of an older document moves
only when the change makes the docs-writer edit it, and then only the smallest section
holding the edit (deepest heading above it to the next heading), leaving the heading with
a one-line pointer; nothing else moves. The README's entry-point sections, the plans
directory, the roadmap and changelogs never move. Links to moved text are updated inside
`docs.paths` and listed under `gaps` with file and line when they sit in a file the
docs-writer may not edit. In audit mode, text in the directory of the wrong kind is a
finding naming the kind it belongs to. When the key is `false` or absent the docs-writer
keeps the document's existing structure. This repository uses it.

## Documentation layout

`docs.diataxis` says whether the project's documentation follows
[Diátaxis](https://diataxis.fr). It is the project user's decision and has no default:
a missing key means nobody has been asked yet. `/conclave:init` asks for a new profile
(yes recommended) and keeps an existing answer on `--force`; on an existing profile
without the key, it reports the question as open. The lead asks it once, at the first
task at T1 or above, when `docs.paths` is not empty, writes the answer into the profile
and says so; it never asks when the key is present.

What each answer does is listed under [Documentation layout in the profile reference](../reference/profile.md#documentation-layout).

Existing documentation moves in small steps, only as a task touches it: the smallest
section the task edits moves to the directory of its kind and leaves a one-line pointer
in its old place. Nothing else moves. The README's entry-point sections (what the
project is, a short feature list, install, first run, links to the four indexes) never
move. Links to moved text are fixed inside `docs.paths`; links in files the
docs-writer may not edit are reported to the lead. The rules are in
`plugins/conclave/skills/writing-docs/SKILL.md`, section "Diátaxis". This repository's
own documentation uses it.
