# Principles

1. **One main loop holds the context.** The lead (the session itself) triages, plans, and
   does small work directly. Subagents are spawned only for parallel builds, black-box
   verification, and work that would bloat the main context. Every handoff loses detail,
   so there are as few as the tier allows.
2. **Tier before tokens.** The lead prints the tier, the agent count and the model mix
   before anything is dispatched. The workflow script never decides its own shape; it
   executes the `exec` object the lead hands it.
3. **Generic roles, project profile.** Agent bodies contain no project names, paths or
   commands. Everything project-specific lives in `.claude/conclave.json` and in stack
   packs (`skills/stack-*`).
4. **Nobody commits but the user.** Subagents never run `git commit`. The lead proposes a
   commit message and waits for approval.
5. **Plan first, functional over technical.** Every task at T1 and above is written down
   in a plan document that opens with an analysis (request, current state, constraints,
   unknowns), then the functional spec (why, goals, non-goals, acceptance, decisions),
   which is what the user approves; the technical spec (proposed model, alternatives,
   briefs, contracts, failure matrix) serves it. Nothing is built
   before the approval, at any pace. A brief, a design or a finding that traces to no goal
   or acceptance criterion is out of scope.
6. **One list of standing rules.** The `## Rules` section of `agents/lead.md` is the single
   statement of the lead's rules that always hold (twelve, numbered); the sections below it
   say how to apply them. Where an article of the constitution states a rule, the list cites
   the article and keeps the procedure. The README's `## Rules` table mirrors the list, and
   `tests/check_repo.py` keeps the two in step: the titles and their order, the phrases each
   rule must carry and the names it cites. The rule on the user's word lists what waits for
   the user; a decision there is every question a procedure section puts to the user.
