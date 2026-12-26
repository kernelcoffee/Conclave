# Adding a stack

The sections a pack holds are described in [Stack packs](../reference/stack-packs.md).

## Steps with paths from the repository root

Adding a stack:

1. Add `plugins/conclave/skills/stack-<name>/SKILL.md` with the sections Idioms, Review
   checklist, Testing, Tooling, Pitfalls.
2. Add `<name>` to the `stacks` enum in `plugins/conclave/schemas/conclave.schema.json`.
3. Add a row to the [stack pack table](../reference/stack-packs.md#the-packs).

## The same steps, with paths relative to the plugin

1. Add `skills/stack-<name>/SKILL.md` with the five sections.
2. Add `<name>` to the `stacks` enum in `schemas/conclave.schema.json`.
3. Add a line to the [stack pack table](../reference/stack-packs.md#the-packs). No agent or script changes.
