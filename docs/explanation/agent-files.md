# Agent file conventions

- Frontmatter: `name`, `description` (one or two sentences, says when to use it),
  `model`, `effort`, `tools`. Read-only roles list `Read, Grep, Glob, Bash` and say in
  prose that Bash is for `git diff`, `git status` and read-only commands. Plugin agents
  cannot set `permissionMode`; write limits are stated in prose and routed by the script.
- Body order: opening paragraph (who you are, what you may edit), `## Stance` for
  adversarial roles, the role-specific method section, `## Shortcut checklist` for anyone
  who judges code, `## Checks before you report`, `## What you return`.
- No project names, paths, commands or framework names in the body. Say "the component's
  `checks`", "the stack packs named in your task", "`profile.stakes`".
- Final message is data for the orchestrator, never a human-facing summary.
