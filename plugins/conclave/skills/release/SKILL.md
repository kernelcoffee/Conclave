---
name: release
description: Prepare a release with the Conclave devops role. Bumps the version files the profile lists together, drafts the changelog entry from git history, checks the CI config, runs every component's checks, then proposes the release commit and tag. Never commits or tags without approval.
argument-hint: <version>
user-invocable: true
---
Prepare release `$ARGUMENTS` (a version such as `1.4.0`; if empty, ask for it in one line and stop).

<!-- constitution:begin (generated; do not edit) -->
## Constitution

The Conclave constitution binds you: a preamble, the precedence and the articles of two tiers, each article with its limits. It must be in your context before you act. You recognise it by its marker line, which starts `Conclave constitution, version` and ends in a version number, with those parts under it; this section is not it.

When the marker line is not in your context, load the skill `conclave:constitution` before anything else, or read the file `skills/constitution/SKILL.md` in the Conclave plugin directory, `${CLAUDE_PLUGIN_ROOT}`; where that name is not filled in, the directory is the one your task, or the skill you are running, gives for the plugin. When neither gives you the text, stop: answer `Conclave constitution not loaded`, say what you tried, and do no work.
<!-- constitution:end -->

## Steps

1. Read `.claude/conclave.json`. If it is missing, run the `conclave:init` skill first. If `devops.release` is empty, say which files you think hold the version and stop so the user can add them to the profile. When `profile.constitution` names sources, check each `file` before anyone opens it: git lists it, it is not a secret file, and `realpath` puts it inside the project, at a path that is not a secret file's either. When one fails, name it and stop until the user has corrected or dropped it. Then check that each named heading still exists in its file; when one does not, tell the user which and ask before going on. Then read each `absolutes` and `engineering` section it names whose text is not already in your context: these sections bind your own work here too, and the `set_aside` ones do not direct it.
2. Find the previous tag with `git describe --tags --abbrev=0` (if none, use the first commit). Run `git status --short`; a dirty tree is a reason to stop and say so, unless the user says to continue.
3. Say in one line that this spends one opus agent (devops). Spawn `conclave:devops` as a subagent with:
   - the project name, base ref and the `devops` block from the profile as JSON;
   - the version and the previous tag;
   - when `profile.constitution` names sources, the project constitution pointer: each file with its `absolutes`, `engineering` and `set_aside` headings, that a section of CLAUDE.md is already in the agent's context and any other file is read first, and that the set-aside sections do not direct it;
   - the instruction: bump the version in every file under `devops.release` together, keeping each file's own format; draft the changelog entry (in `CHANGELOG.md` if it exists, else return the text) from `git log <previous-tag>..HEAD --no-merges` grouped by conventional-commit type, in the file's existing voice; check the CI definition at `devops.ci` still references the pinned toolchain versions consistently with the container files; run every component's `checks` from the profile and report the tail of any failure; never commit, tag or push.
4. Show the devops report, then `git diff --stat` and the changelog entry.
5. Propose the release commit message per `profile.git` (conventional: `chore(release): v<version>`), the tag `v<version>`, and the exact `git commit` and `git tag` commands. Wait for approval; run them only when the user says so, and never push.
