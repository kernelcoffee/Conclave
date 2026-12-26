# Conclave design

The contract between the pieces, which agent files, skills and workflow scripts all follow, is now split by kind, and this table says where each former section went.

| Former section | Now |
|---|---|
| Principles | [explanation/principles.md](explanation/principles.md) |
| Tiers | [reference/tiers-and-models.md](reference/tiers-and-models.md#tiers) |
| Model and effort policy | [reference/tiers-and-models.md](reference/tiers-and-models.md#model-and-effort-policy) |
| Interfaces | [reference/README.md](reference/README.md) |
| Profile (`.claude/conclave.json`) | [reference/profile.md](reference/profile.md#profile-claudeconclavejson) |
| Execution plan (`exec`, built by the lead, consumed by `workflows/dev-team.js`) | [reference/exec.md](reference/exec.md#execution-plan-exec-built-by-the-lead-consumed-by-workflowsdev-teamjs) |
| Design mode and decisions | [explanation/task-lifecycle.md](explanation/task-lifecycle.md#design-mode-and-decisions) |
| The analysis checkpoint | [explanation/task-lifecycle.md](explanation/task-lifecycle.md#the-analysis-checkpoint) |
| The approval gate | [explanation/task-lifecycle.md](explanation/task-lifecycle.md#the-approval-gate) |
| Branch, commits and push | [explanation/task-lifecycle.md](explanation/task-lifecycle.md#branch-commits-and-push) |
| What a workflow returns | [reference/exec.md](reference/exec.md#what-a-workflow-returns) |
| Stages, pace and the plan document | [explanation/task-lifecycle.md](explanation/task-lifecycle.md#stages-pace-and-the-plan-document) |
| Plan documents stay local | [explanation/task-lifecycle.md](explanation/task-lifecycle.md#plan-documents-stay-local) |
| Review findings: resume, merge and routing | [explanation/review-findings.md](explanation/review-findings.md) |
| What every subagent prompt contains | [reference/exec.md](reference/exec.md#what-every-subagent-prompt-contains) |
| Return shapes | [reference/exec.md](reference/exec.md#return-shapes) |
| Mechanical gates (`bin/`) | [reference/gates.md](reference/gates.md) |
| Web links (`--web`) | [reference/gates.md](reference/gates.md#web-links---web) |
| File ownership | [reference/roles.md](reference/roles.md#file-ownership) |
| Agent file conventions | [explanation/agent-files.md](explanation/agent-files.md) |
| Documentation presentation (`skills/writing-docs/SKILL.md`) | [explanation/documentation.md](explanation/documentation.md#documentation-presentation-skillswriting-docsskillmd) |
| Diátaxis for the project's documentation | [explanation/documentation.md](explanation/documentation.md#diátaxis-for-the-projects-documentation) |
| Stack packs (`skills/stack-<name>/SKILL.md`) | [reference/stack-packs.md](reference/stack-packs.md#format-skillsstack-nameskillmd) |
| Guardrails (`hooks/`) | [explanation/guardrails.md](explanation/guardrails.md) |
| Adding a stack | [how-to/add-a-stack.md](how-to/add-a-stack.md) |
