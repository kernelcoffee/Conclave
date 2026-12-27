---
name: audit
description: Whole-repository security sweep with the Conclave security reviewer and refuter, independent of any diff. One reviewer per component plus a refuter per high finding. Use periodically, before a public release, or after the threat model changes.
argument-hint: "[path]"
user-invocable: true
---
Sweep the repository (or the given path) for security defects. This is not a diff review: the reviewers read the code as it is.

Arguments: `$ARGUMENTS` (optional path; restricts the sweep to components whose `paths` contain it, or to that path alone if it matches no component).

<!-- constitution:begin (generated; do not edit) -->
## Constitution

The Conclave constitution binds you: a preamble, the precedence and the articles of two tiers, each article with its limits. It must be in your context before you act. You recognise it by its marker line, which starts `Conclave constitution, version` and ends in a version number, with those parts under it; this section is not it.

When the marker line is not in your context, load the skill `conclave:constitution` before anything else, or read the file `skills/constitution/SKILL.md` in the Conclave plugin directory, `${CLAUDE_PLUGIN_ROOT}`; where that name is not filled in, the directory is the one your task, or the skill you are running, gives for the plugin. When neither gives you the text, stop: answer `Conclave constitution not loaded`, say what you tried, and do no work.
<!-- constitution:end -->

## Steps

1. Read `.claude/conclave.json`. If it is missing, run the `conclave:init` skill first. If `security.threat_model` is a TODO, say so and ask the user to fill it before sweeping; stop. When `profile.constitution` names sources, check each `file` before anyone opens it: git lists it, it is not a secret file, and `realpath` puts it inside the project, at a path that is not a secret file's either. When one fails, name it and stop until the user has corrected or dropped it. Then check that each named heading still exists in its file; when one does not, tell the user which and ask before going on. Then read each `absolutes` and `engineering` section it names whose text is not already in your context: these sections bind your own work here too, and the `set_aside` ones do not direct it.
2. Say what this spends before launching: one opus agent per component swept, plus one opus refuter per `high` finding (estimate three per component). Wait for nothing; print it and go.
3. Spawn `conclave:reviewer-security` once per component, in parallel, each with:
   - the project name, summary, stakes and the full `security` block;
   - the component entry as JSON and its stack packs to load (`conclave:stack-<name>`);
   - when `profile.constitution` names sources, the project constitution pointer: each file with its `absolutes`, `engineering` and `set_aside` headings, that a section of CLAUDE.md is already in the agent's context and any other file is read first, and that the set-aside sections do not direct it;
   - the instruction: sweep every file under the component's `paths` (not a diff; there may be no diff), prioritising inputs from the network, the filesystem, subprocesses, deserialisation, authentication and secrets handling; report findings in the usual shape (`file`, `line`, `severity`, `summary`, `failure_scenario`, `suggested_fix`); an empty list is valid.
4. For every `high` finding, spawn `conclave:refuter` with the finding, the threat model and the instruction to refute it by reading the code at that location and its callers, defaulting to refuted when unsure; and, when `profile.constitution` names sources, the project constitution pointer: each file with its `absolutes`, `engineering` and `set_aside` headings, that a section of CLAUDE.md is already in the agent's context and any other file is read first, and that the set-aside sections do not direct it. `medium` and `low` findings are reported as-is, marked unverified.
5. Present:
   - Confirmed `high` findings: `file:line`, summary, failure scenario, suggested fix.
   - Refuted `high` findings in one line each with the reason.
   - `medium` and `low` findings grouped, one line each, marked unverified.
   - The agent count used.
6. Write nothing. For fixes, point the user at `/conclave <describe the fix>` (a finding touching auth, secrets or deletion will triage to T2 or above).
