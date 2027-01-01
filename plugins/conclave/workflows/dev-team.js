// Conclave dev-team workflow: the adversarial pipeline, shaped by the lead's exec plan and
// run one stage at a time.
//
//   Workflow({ name: "conclave:dev-team",
//              args: { profile: <.claude/conclave.json as an object>, exec: <exec plan> } })
//
// The lead (agents/lead.md) builds `exec`; see docs/design.md for its fields. This script
// never decides tier, rounds, lenses, models or pace. It runs the stage `exec.stage`
// names (default "all") and returns `state` for the next launch:
//
//   analysis architect reads the current state before anyone specifies and returns
//            ANALYSIS (request, current state, constraints, unknowns). Ends with
//            state.analysis; with exec.decisions and a state.analysis it revises that reading.
//   plan     analysis first when no analysis, plan or brief exists (unless skip lists
//            "analysis"), then pm (spec, open decisions), architect (briefs, contracts,
//            failure matrix, specialists), design duel, consultants. Ends with final
//            briefs in state.
//   build    contract tests (exec.contract), one dev per component, scope and freeze
//            verified, cross-check of contract pairs, challenger rounds.
//   review   round 1: each lens reads the diff cold, then takes a second look with the dev
//            reports; refuters judge the findings. Every round: fixes, then the lens that
//            raised a finding closes it, and a verdict (converged or open) ends the round.
//            A lens that states no verdict stops the stage. Then the mutation probes
//            (profile.gates.mutation_probes). A relaunch starts from state.unresolved:
//            the findings left open are judged again in round 1 with the new ones.
//   finish   black-box tests, docs with audit, QA with one repair round; accepted or
//            not-ready with the commit plan.
//   all      every stage in one run. A relaunch that only brings the user's answers about files
//            of the project's constitution goes on where the run stopped: the review's probes
//            and the finish stage, or the finish stage alone. Nothing is built or reviewed again.
//
// Every return carries status, stage, next_stage, state, summary and agents. Any phase can
// stop with status "needs-human" and a decision_request; the lead resumes the same stage
// with the same state. Only when decision_request.context carries decisions or
// needs_decision does it set exec.decisions to the user's answers and exec.proceed = true;
// any other stop is relaunched without exec.proceed. The lead may refresh
// state.analysis and state.briefs between stages from the plan document. Before a launch that
// runs the review, when the state holds a spec, it also refreshes state.spec.goals and
// state.spec.acceptance from the document: the reviewers and the refuters judge the change
// against them. After the user's own correction of a frozen test, the lead may also replace
// state.contract.checksums. The value is the complete output of `freeze.sh freeze` on
// state.contract.files, one line per file: a file without a line is not checked, and an empty
// value turns every frozen check off.
// The frozen checks of a relaunch use the sums the state carries. They run after Build, after
// Challenge, after each review fix round, after the fixes of bugs the test engineer proved,
// and in QA. A launch that reaches none of them does not check the tests. One step replaces
// the sums: when the test engineer repairs tests after the mutation probes, the script takes
// new sums over every frozen file and the repaired ones, without checking the old sums first.
// Every later check, QA's included, uses the new ones, so it cannot see an earlier edit.
//
// exec.lead_files (optional, a list of paths or globs, read on every launch): files the
// lead changed itself. Every scope check and QA's scope gate allow them, so they are
// never sent to a dev as an edit outside the allowed paths. A single string is taken as a
// list of one; any other value that is not a list of strings stops the launch with an error.
//
// profile.constitution (optional, a list of { file, absolutes, engineering, set_aside }):
// named in every context block; a wrong shape stops the launch before any other agent.
// No agent is told to fix a file it names: what is found on one, by the review, a scope check,
// the test engineer or QA, stops the run with one needs_decision item each (a correction from
// the docs audit goes to docs.gaps). The user changes the file or leaves it, and the relaunch
// with exec.proceed closes those findings for every later launch. The test engineer and QA
// never word a defect twice the same: once the user answered for a bug the test engineer proved
// on a file, its later bugs there are logged and stay in tests.bugs; once the user answered for
// anything on a file, QA's items there are logged and stay in the QA report. When the finding
// was the change itself, the later scope checks and QA also accept the file. exec.lead_files
// then names a file the user changed.
// Limit: a scope check lists only files outside the paths it allows. An agent's edit to a
// declared file under a component's paths or tests, or under the docs or devops paths once those
// roles ran, is not listed, so the run does not stop for it.
//
// state.history also keeps what was turned down in a review round, in one entry per round
// (`review r1`): key `refuted` for the refuters, key `withdrawn` for the lens that raised the
// finding and took it back after the owner's answer. Each record has place, severity, lens, and
// the texts and reasons cut to KEPT_TEXT characters. Each review round that ends adds its
// verdict (`verdict r1`); the latest one is also in state.reviewVerdict. When a state is too
// large for a launch, the lead may hold back any entry of state.history except
// `amendments-answered`, which carries the user's answers: the script only counts the others,
// for `summary`.

export const meta = {
  name: 'dev-team',
  description: 'Build with per-component devs and challengers, review with lenses, refute, fix, black-box test, docs and QA, one stage per launch at the tier the lead chose; optional test-first contract, mutation probes and design duel',
  whenToUse: 'Launched by the conclave lead for T2 and T3 tasks, one stage at a time (exec.stage) or all at once. Needs args.profile and args.exec.',
  phases: [
    { title: 'Profile', detail: 'read .claude/conclave.json when it was not passed in' },
    { title: 'Analysis', detail: 'architect reads the current state before anyone specifies' },
    { title: 'Plan', detail: 'pm spec, then architect briefs, contracts and failure matrix' },
    { title: 'Design', detail: 'design duel: two devs propose and critique, the architect judges' },
    { title: 'Consult', detail: 'specialists advise the devs before the build' },
    { title: 'Contract', detail: 'test-first: failing tests with declared failures, audited and frozen' },
    { title: 'Build', detail: 'one dev per component, in parallel; scope and freeze verified' },
    { title: 'Cross-check', detail: 'contract pairs verify each other' },
    { title: 'Challenge', detail: 'same-stack challenger vs dev, up to N rounds' },
    { title: 'Review', detail: 'lenses chosen by the lead: a cold read each, then a second look with the dev reports' },
    { title: 'Verify', detail: 'refuters per new finding; after each fix the finder closes its findings, and a refuter re-checks those with no finder' },
    { title: 'Fix', detail: 'owning role fixes confirmed findings; scope and freeze verified' },
    { title: 'Probes', detail: 'mutation probes per test; QA repairs weak tests' },
    { title: 'Tests', detail: 'black-box test engineer from the failure matrix' },
    { title: 'Docs', detail: 'docs writer, then a docs audit' },
    { title: 'QA', detail: 'checks, build, e2e, coverage, audit, scope, frozen, flakes' },
  ],
}

// ---- args ------------------------------------------------------------------
// A bare string (the raw workflow launcher passes the typed text) is the task; the
// Profile phase then loads .claude/conclave.json. The object form is { profile, exec }.
const opt = typeof args === 'string' ? { exec: { task: args } } : ((typeof args === 'object' && args) || {})
const exec = opt.exec || {}
if (!exec.task) throw new Error('a task is required: pass a string, or { profile, exec: { task } } (the lead builds exec; see docs/design.md)')
const task = exec.task
const tier = exec.tier || 2
const maxRounds = exec.rounds || (tier >= 3 ? 2 : 1)
const skip = new Set(exec.skip || [])
const lenses = exec.lenses || ['correctness', 'security', 'stack']
const votesHigh = exec.refute_votes_high || 1
// One path written as a string is a list of one. Anything else that is not a list of strings
// stops the launch before any agent runs: ignoring it would send the lead's own files to a
// dev as edits outside its paths.
const leadFilesRaw = typeof exec.lead_files === 'string' ? [exec.lead_files] : (exec.lead_files == null ? [] : exec.lead_files)
if (!Array.isArray(leadFilesRaw) || leadFilesRaw.some((p) => typeof p !== 'string')) throw new Error('exec.lead_files must be a path or a list of paths (strings)')
const leadFiles = leadFilesRaw.filter((p) => p !== '')
const pluginRoot = exec.plugin_root || ''
const bin = pluginRoot ? `${pluginRoot}/bin` : '<conclave plugin>/bin'
const contractMode = Boolean(exec.contract) && !skip.has('tests')
const duel = exec.design === 'duel' && !skip.has('architect')
const STAGES = ['analysis', 'plan', 'build', 'review', 'finish']
const stage = STAGES.includes(exec.stage) ? exec.stage : 'all'
let resumeFrom = STAGES[0] // a later stage when an `all` relaunch only brings answers, see closedNow
const runs = (s) => (stage === 'all' ? STAGES.indexOf(s) >= STAGES.indexOf(resumeFrom) : stage === s)
const nextOf = (s) => (stage === 'all' ? null : STAGES[STAGES.indexOf(s) + 1] || null)
const prev = (exec.state && typeof exec.state === 'object') ? exec.state : {}
const agentCount = { n: 0, byModel: {} }
const agentsBefore = (prev.agents && prev.agents.n) || 0

// ---- schemas ---------------------------------------------------------------
const strList = { type: 'array', items: { type: 'string' } }
const finding = {
  type: 'object',
  properties: {
    file: { type: 'string' }, line: { type: 'integer' },
    severity: { type: 'string', enum: ['high', 'medium', 'low'] },
    summary: { type: 'string' }, failure_scenario: { type: 'string' }, suggested_fix: { type: 'string' },
  },
  required: ['file', 'severity', 'summary', 'failure_scenario'],
}
const RUN = { type: 'object', properties: { command: { type: 'string' }, exit_code: { type: 'integer' }, output_tail: { type: 'string' } }, required: ['command', 'exit_code', 'output_tail'] }
const runList = { type: 'array', items: RUN }
const decisionOption = { anyOf: [{ type: 'string' }, { type: 'object', properties: { label: { type: 'string' }, consequence: { type: 'string' } }, required: ['label', 'consequence'] }] }
const DECISION = { type: 'object', properties: { question: { type: 'string' }, options: { type: 'array', items: decisionOption }, recommendation: { type: 'string' } }, required: ['question', 'options', 'recommendation'] }
const decisionList = { type: 'array', items: DECISION }
const DESIGN_STUDY = {
  type: 'object',
  properties: {
    problems: strList, proposed_model: { type: 'string' },
    alternatives: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, summary: { type: 'string' }, pros: strList, cons: strList }, required: ['name', 'summary', 'pros', 'cons'] } },
    decisions: decisionList, migration: { type: 'string' }, risks: strList,
    diagrams: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, kind: { type: 'string' }, mermaid: { type: 'string' } }, required: ['title', 'mermaid'] } },
  },
  required: ['problems', 'proposed_model', 'alternatives', 'decisions', 'migration', 'risks'],
}
const ANALYSIS = {
  type: 'object',
  properties: {
    request: { type: 'string' }, current_state: { type: 'string' },
    constraints: strList, unknowns: strList, components: strList,
    diagrams: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, kind: { type: 'string' }, mermaid: { type: 'string' } }, required: ['title', 'mermaid'] } },
  },
  required: ['request', 'current_state', 'constraints', 'unknowns'],
}
const PROFILE = { type: 'object', properties: { profile: { type: 'object' }, error: { type: 'string' } }, required: ['profile'] }
const SPEC = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    goals: strList, non_goals: strList,
    acceptance: strList,
    components: strList,
    security_sensitive: { type: 'boolean' },
    needs_decision: decisionList,
    assumptions: strList,
  },
  required: ['summary', 'goals', 'acceptance', 'components', 'security_sensitive', 'needs_decision'],
}
const PLAN = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    components: strList,
    briefs: { type: 'array', items: { type: 'object', properties: { component: { type: 'string' }, brief: { type: 'string' } }, required: ['component', 'brief'] } },
    contracts: { type: 'array', items: { type: 'object', properties: { between: strList, text: { type: 'string' } }, required: ['between', 'text'] } },
    expected_failures: strList,
    specialists: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, role: { type: 'string', enum: ['consultant', 'reviewer'] }, brief: { type: 'string' } }, required: ['name', 'role', 'brief'] } },
    dev_specialities: strList,
    files: strList, risks: strList, assumptions: strList,
    diagrams: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, kind: { type: 'string' }, mermaid: { type: 'string' } }, required: ['title', 'mermaid'] } },
    security_sensitive: { type: 'boolean' },
    touches_infra: { type: 'boolean' },
    needs_decision: decisionList,
  },
  required: ['summary', 'components', 'briefs', 'contracts', 'expected_failures', 'specialists', 'needs_decision'],
}
const DESIGN = { type: 'object', properties: { approach: { type: 'string' }, steps: strList, files: strList, risks: strList, expected_tests: strList, unsure: strList }, required: ['approach', 'steps', 'files', 'risks', 'expected_tests', 'unsure'] }
const CRITIQUE = { type: 'object', properties: { verdict: { type: 'string', enum: ['adopt_mine', 'adopt_theirs', 'merge'] }, objections: { type: 'array', items: { type: 'object', properties: { claim: { type: 'string' }, breaks_with: { type: 'string' } }, required: ['claim', 'breaks_with'] } }, plan: { type: 'string' } }, required: ['verdict', 'objections', 'plan'] }
const JUDGEMENT_DESIGN = { type: 'object', properties: { winner: { type: 'string', enum: ['A', 'B', 'undecidable'] }, plan: { type: 'string' }, reasoning: { type: 'string' }, decision_needed: { type: 'string' } }, required: ['winner', 'plan', 'reasoning', 'decision_needed'] }
const commitSlice = { type: 'object', properties: { title: { type: 'string' }, files: strList, rationale: { type: 'string' } }, required: ['title', 'files', 'rationale'] }
const DEV = {
  type: 'object',
  properties: { summary: { type: 'string' }, files_changed: strList, tests_added: strList, checks_passed: { type: 'boolean' }, deviations: strList, handoff: strList, rebuttals: strList, commit_plan: { type: 'array', items: commitSlice } },
  required: ['summary', 'files_changed', 'checks_passed'],
}
const CROSSCHECK = {
  type: 'object',
  properties: { mismatches: { type: 'array', items: { type: 'object', properties: { file: { type: 'string' }, line: { type: 'integer' }, summary: { type: 'string' }, failure_scenario: { type: 'string' } }, required: ['file', 'summary', 'failure_scenario'] } } },
  required: ['mismatches'],
}
const CHALLENGE = {
  type: 'object',
  properties: {
    challenges: { type: 'array', items: { type: 'object', properties: { file: { type: 'string' }, line: { type: 'integer' }, severity: { type: 'string', enum: ['high', 'medium', 'low'] }, summary: { type: 'string' }, why_it_matters: { type: 'string' }, demand: { type: 'string' }, proof_test: { type: 'string' } }, required: ['file', 'severity', 'summary', 'why_it_matters', 'demand'] } },
    escalations: { type: 'array', items: { type: 'object', properties: { file: { type: 'string' }, line: { type: 'integer' }, summary: { type: 'string' }, rebuttal: { type: 'string' }, why_rejected: { type: 'string' } }, required: ['summary', 'rebuttal', 'why_rejected'] } },
    accepted: strList, tests_added: strList,
  },
  required: ['challenges'],
}
const FINDINGS = { type: 'object', properties: { findings: { type: 'array', items: finding } }, required: ['findings'] }
const VERDICT = { type: 'object', properties: { refuted: { type: 'boolean' }, reason: { type: 'string' } }, required: ['refuted', 'reason'] }
const RECHECK = { type: 'object', properties: { fixed: { type: 'boolean' }, reason: { type: 'string' } }, required: ['fixed', 'reason'] }
// A reviewer's answer after its cold read: the second look (no `closed`) and the closing call.
const REREAD = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['approve', 'changes'] },
    findings: { type: 'array', items: finding },
    closed: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, outcome: { type: 'string', enum: ['fixed', 'not_fixed', 'withdrawn'] }, reason: { type: 'string' } }, required: ['id', 'outcome', 'reason'] } },
  },
  required: ['verdict', 'findings'],
}
const contractTest = { type: 'object', properties: { file: { type: 'string' }, name: { type: 'string' }, criterion: { type: 'string' }, behaviour: { type: 'string', enum: ['success', 'failure', 'boundary'] }, expected_failure: { type: 'string' } }, required: ['file', 'name', 'criterion', 'behaviour', 'expected_failure'] }
const TESTS = {
  type: 'object',
  properties: {
    cases: strList, tests_added: strList, test_files: strList,
    contract_tests: { type: 'array', items: contractTest },
    could_not_reproduce: { type: 'boolean' },
    bugs: { type: 'array', items: { type: 'object', properties: { file: { type: 'string' }, line: { type: 'integer' }, summary: { type: 'string' }, failure_scenario: { type: 'string' } }, required: ['file', 'summary', 'failure_scenario'] } },
    untestable: strList, checks_passed: { type: 'boolean' },
  },
  required: ['cases', 'tests_added', 'bugs', 'checks_passed'],
}
const RED_AUDIT = { type: 'object', properties: { valid: { type: 'boolean' }, per_test: { type: 'array', items: { type: 'object', properties: { file: { type: 'string' }, name: { type: 'string' }, fails_as_declared: { type: 'boolean' }, actual_failure: { type: 'string' }, can_fail: { type: 'boolean' }, note: { type: 'string' } }, required: ['file', 'name', 'fails_as_declared', 'actual_failure', 'can_fail', 'note'] } }, other_tests_pass: { type: 'boolean' }, runs: runList }, required: ['valid', 'per_test', 'other_tests_pass', 'runs'] }
const PROBES = { type: 'object', properties: { probes: { type: 'array', items: { type: 'object', properties: { file: { type: 'string' }, name: { type: 'string' }, mutation: { type: 'string' }, test_failed: { type: 'boolean' } }, required: ['file', 'name', 'mutation', 'test_failed'] } }, tree_restored: { type: 'boolean' }, verdict: { type: 'string', enum: ['pass', 'reject', 'escalate'] }, rejection: { type: 'string' }, runs: runList }, required: ['probes', 'tree_restored', 'verdict', 'rejection', 'runs'] }
const VERIFY = { type: 'object', properties: { runs: runList, all_passed: { type: 'boolean' } }, required: ['runs', 'all_passed'] }
const DOCS = { type: 'object', properties: { summary: { type: 'string' }, files_changed: strList, gaps: strList }, required: ['summary', 'files_changed'] }
const DOC_AUDIT = { type: 'object', properties: { corrections: { type: 'array', items: { type: 'object', properties: { file: { type: 'string' }, quoted: { type: 'string' }, true_statement: { type: 'string' }, evidence: { type: 'string' } }, required: ['file', 'quoted', 'true_statement', 'evidence'] } } }, required: ['corrections'] }
const QA = {
  type: 'object',
  properties: {
    all_green: { type: 'boolean' },
    suites: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, passed: { type: 'boolean' }, detail: { type: 'string' } }, required: ['name', 'passed'] } },
    coverage: { type: 'string' }, audit: { type: 'string' }, flaky: strList, code_fixes_needed: strList,
  },
  required: ['all_green', 'suites'],
}

// ---- constitution (generated from plugins/conclave/constitution/; do not edit) ----
const CONSTITUTION = [
  "## Constitution",
  "",
  "The Conclave constitution binds you: a preamble, the precedence and the articles of two tiers, each article with its limits. It must be in your context before you act. You recognise it by its marker line, which starts `Conclave constitution, version` and ends in a version number, with those parts under it; this section is not it.",
  "",
  "When the marker line is not in your context, load the skill `conclave:constitution` before anything else, or read the file `skills/constitution/SKILL.md` in the Conclave plugin directory, `${CLAUDE_PLUGIN_ROOT}`; where that name is not filled in, the directory is the one your task, or the skill you are running, gives for the plugin. When neither gives you the text, stop: answer `Conclave constitution not loaded`, say what you tried, and do no work.",
].join('\n')
// ---- end of the constitution ----
// ---- models and effort -----------------------------------------------------
const GROUP = {
  pm: 'planners', architect: 'planners',
  dev: 'workers', challenger: 'workers', 'test-engineer': 'workers', devops: 'workers',
  'reviewer-correctness': 'reviewers', 'reviewer-security': 'reviewers', 'reviewer-stack': 'reviewers', ux: 'reviewers', 'test-auditor': 'reviewers',
  'reviewer-conventions': 'mechanical', qa: 'mechanical', 'docs-writer': 'mechanical', profile: 'mechanical', verifier: 'mechanical',
  refuter: 'refuter', adhoc: 'reviewers',
}
const DEFAULT_MODEL = { planners: 'inherit', workers: 'opus', reviewers: 'opus', mechanical: 'sonnet', refuter: 'opus' }
const DEFAULT_EFFORT = { planners: 'high', workers: 'high', reviewers: 'high', mechanical: 'medium', refuter: 'high' }
const LOW_EFFORT = new Set(['qa', 'profile', 'verifier'])
let profile = opt.profile || null
const pick = (table, role) => {
  const g = GROUP[role] || 'workers'
  const sources = [exec.models || {}, (profile && profile.models) || {}]
  for (const s of sources) { if (s[role]) return s[role]; if (s[g]) return s[g] }
  return table[g]
}
const modelFor = (role) => { const m = pick(DEFAULT_MODEL, role); return m === 'inherit' ? undefined : m }
const effortFor = (role) => {
  const e = (exec.effort || {})[role] || (exec.effort || {})[GROUP[role]]
  if (e) return e
  return LOW_EFFORT.has(role) ? 'low' : DEFAULT_EFFORT[GROUP[role] || 'workers']
}

// ---- helpers ---------------------------------------------------------------
const show = (obj) => JSON.stringify(obj, null, 2)
const count = (model) => { agentCount.n += 1; const k = model || 'inherit'; agentCount.byModel[k] = (agentCount.byModel[k] || 0) + 1 }
// The start of a prompt to an agent that is no Conclave role: the constitution rule, and the
// plugin's directory when the launch gives it, so that the agent can read the constitution there.
const withConstitution = (prompt) => `${CONSTITUTION}${pluginRoot ? `\n\nConclave plugin directory: ${pluginRoot}` : ''}\n\n---\n\n${prompt}`
// Runs a Conclave role. Custom agent types load at session start; when the type is not
// registered (plugin just installed, or exec.briefs_from_files), a default agent reads
// the brief from the plugin's agents dir and acts as that role.
async function run(role, prompt, opts) {
  const model = modelFor(role)
  const options = { effort: effortFor(role), ...(model ? { model } : {}), ...opts }
  count(options.model)
  if (role === 'profile') return agent(withConstitution(prompt), options) // not a role file; a plain default agent
  const fromBrief = () => {
    if (!pluginRoot) throw new Error(`agent type conclave:${role} is not registered and exec.plugin_root is not set`)
    return agent(`First read the file ${pluginRoot}/agents/${role}.md and act exactly as the agent it describes, obeying every rule in it (including which files you may edit). Then do the task below.\n\n---\n\n${prompt}`, options)
  }
  if (exec.briefs_from_files) return fromBrief()
  try {
    return await agent(prompt, { agentType: `conclave:${role}`, ...options })
  } catch (e) {
    if (!String(e && e.message).includes('not found')) throw e
    log(`agent type conclave:${role} not registered in this session (run /reload-plugins or restart); running from its brief file`)
    return fromBrief()
  }
}
const runAdhoc = (spec, prompt, opts) => { const model = modelFor('adhoc'); count(model); return agent(withConstitution(`${spec.brief}\n\n---\n\n${prompt}`), { effort: effortFor('adhoc'), ...(model ? { model } : {}), ...opts }) }
// ---- findings: path reduction and merge (the same text in dev-team.js and review-team.js) ----
// repoPath: reviewers write a finding's file relative or absolute, and the scripts cannot
// see the file system, so an absolute path keeps its tail from the `/` before one of the
// profile's component, test, docs or devops paths. A directory or glob path wins over an
// exact file path (Dockerfile, README.md), which also names files inside the components;
// then the longest path wins; for one path, its last place in the file. A relative path,
// or one matching no path, is unchanged. It routes fixes and keys the merge; the file
// shown to the refuter, the fix and the recheck is always one a reviewer wrote.
// Known limits: without the repository root the place of the cut is a guess, and the same
// shape reads both ways. It goes wrong when a directory above the repository is named like
// a longer profile path (repository at /srv/backend/, paths app/ and backend/:
// /srv/backend/app/x.py gives backend/app/x.py), when a directory inside a component is
// named like that component (/srv/shop/backend/backend/settings.py gives
// backend/settings.py, which /srv/requests/requests/api.py needs), or like a longer
// profile path (app/ and tests/: /srv/shop/app/tests/t.py gives tests/t.py, which
// /srv/src/shop/frontend/x.ts needs with src/). Then the fix may go to the wrong owner and
// a relative copy of the same defect is judged apart.
// mergeFindings judges one defect once: findings with a line are grouped by repository
// path and line, findings without one by file and the first 40 characters of the summary.
// A group is shown through its most severe copy (the first one on a tie), every lens
// joined, and each other copy under also_reported ({ lens, severity, summary,
// failure_scenario, suggested_fix when given, file when spelled differently }), so the
// refuter, the fix and the recheck read every copy's scenario and location. Its file is a
// relative spelling from the group when there is one, otherwise the leading copy's own.
// globToRe reads a glob as bin/scope-check.sh does, in one pass: a second pass would rewrite
// the `*` and `?` the first one put in for `**`.
const GLOB_PARTS = { '**/': '(.*/)?', '**': '.*', '*': '[^/]*', '?': '[^/]' }
const globToRe = (g) => new RegExp('^' + g.replace(/\*\*\/|\*\*|[*?.+^${}()|[\]\\]/g, (part) => GLOB_PARTS[part] || `\\${part}`) + '$')
const matches = (file, pattern) => pattern.endsWith('/') ? file.startsWith(pattern) : (pattern.includes('*') || pattern.includes('?')) ? globToRe(pattern).test(file) : file === pattern
const profilePaths = () => [
  ...(profile.components || []).flatMap((c) => [...(c.paths || []), ...(c.tests || [])]),
  ...((profile.docs || {}).paths || []),
  ...((profile.devops || {}).paths || []),
].filter((p) => typeof p === 'string')
const repoPath = (file) => {
  if (typeof file !== 'string' || !file.startsWith('/')) return file
  let best = null
  for (const p of profilePaths()) {
    const lead = p.split(/[*?]/)[0]
    if (!lead) continue
    const kind = lead === p && !p.endsWith('/') ? 0 : 1
    const needle = `/${lead}`
    for (let at = file.lastIndexOf(needle); at >= 0; at = at > 0 ? file.lastIndexOf(needle, at - 1) : -1) {
      const tail = file.slice(at + 1)
      if (!matches(tail, p)) continue
      const better = !best || kind > best.kind || (kind === best.kind && (lead.length > best.lead.length || (lead.length === best.lead.length && at > best.at)))
      if (better) best = { kind, lead, at, tail }
      break
    }
  }
  return best ? best.tail : file
}
const SEVERITY_RANK = { low: 1, medium: 2, high: 3 }
const lensesOf = (f) => String(f.lens || '').split(', ').filter(Boolean)
const reportOf = (f, file) => ({
  lens: f.lens, severity: f.severity, summary: f.summary, failure_scenario: f.failure_scenario,
  ...(f.suggested_fix ? { suggested_fix: f.suggested_fix } : {}),
  ...(f.file !== file ? { file: f.file } : {}),
})
const mergeFindings = (items) => {
  const groups = new Map()
  for (const f of items) {
    const key = f.line > 0 ? JSON.stringify(['line', repoPath(f.file), f.line]) : JSON.stringify(['text', f.file, f.line || 0, (f.summary || '').slice(0, 40)])
    groups.set(key, [...(groups.get(key) || []), f])
  }
  return [...groups.values()].map((all) => {
    if (all.length === 1) return all[0]
    const top = all.reduce((t, f) => ((SEVERITY_RANK[f.severity] || 0) > (SEVERITY_RANK[t.severity] || 0) ? f : t), all[0])
    const relative = all.find((f) => typeof f.file === 'string' && !f.file.startsWith('/'))
    const file = relative ? relative.file : top.file
    return {
      ...top,
      file,
      lens: [...new Set(all.flatMap(lensesOf))].join(', '),
      also_reported: [...(top.also_reported || []), ...all.filter((f) => f !== top).flatMap((f) => [reportOf(f, file), ...(f.also_reported || [])])],
    }
  })
}
// ---- end of the shared findings block ----
const failedRuns = (runs) => (runs || []).filter((r) => r.exit_code !== 0).map((r) => `$ ${r.command}\n(exit ${r.exit_code})\n${r.output_tail}`).join('\n\n')
const uniq = (list) => [...new Set(list)]
const shellQuote = (s) => `'${String(s).replace(/'/g, `'\\''`)}'`
// The same word for the shell, left bare when no character of it means anything there.
const shellWord = (s) => (/^[\w./:@%+=-]+$/.test(s) ? s : shellQuote(s))
const KEPT_TEXT = 400
const cut = (text) => (text.length > KEPT_TEXT ? `${text.slice(0, KEPT_TEXT)} [cut]` : text)
// An analysis may come back from the lead rewritten from the plan document: a list as one
// string, a missing field, or the whole reading as one string. Never throw on it, and
// insert strings raw so Mermaid text reaches the prompt verbatim. The optional components
// and diagrams are shown when present, so the reading reaches the next agents whole.
const asText = (v) => (v == null || v === '') ? '(none)' : typeof v === 'string' ? v : Array.isArray(v) ? (v.length ? v.map((x) => `- ${typeof x === 'string' ? x : show(x)}`).join('\n') : '(none)') : show(v)
const present = (v) => v != null && v !== '' && !(Array.isArray(v) && !v.length)
const diagramText = (d) => (d && typeof d === 'object' && !Array.isArray(d))
  ? `${asText(d.title)}${present(d.kind) ? ` (${asText(d.kind)})` : ''}:\n\`\`\`mermaid\n${asText(d.mermaid)}\n\`\`\``
  : asText(d)
const analysisBody = (a) => (a && typeof a === 'object' && !Array.isArray(a))
  ? `Request:\n${asText(a.request)}\n\nCurrent state:\n${asText(a.current_state)}\n\nConstraints:\n${asText(a.constraints)}\n\nUnknowns:\n${asText(a.unknowns)}` +
    (present(a.components) ? `\n\nComponents:\n${asText(a.components)}` : '') +
    (present(a.diagrams) ? `\n\nDiagrams:\n${Array.isArray(a.diagrams) ? a.diagrams.map(diagramText).join('\n\n') : asText(a.diagrams)}` : '')
  : asText(a)

// ---- project constitution: validation and pointer (the same text in dev-team.js, plan-team.js and review-team.js) ----
// constitutionSources: the sources of profile.constitution, an empty list when the key is
// absent, null or empty. Apart from null, it accepts what schemas/conclave.schema.json
// accepts; it throws on any other shape, naming the source and the key and never the value:
// the profile is repository text that goes into every prompt. Lengths are counted in code
// points, as the schema counts them, and `\` separates path segments as `/` does.
// constitutionText: the paragraph every context block carries, empty without sources.
// The script sees the path as text only: a link that leaves the project, or leads to a secret
// file, passes here. A workflow launched directly has no lead to check the files, so the
// paragraph has each agent do it before it opens one.
function constitutionSources(profile) {
  const declared = profile.constitution
  if (declared == null) return []
  const fail = (why) => { throw new Error(`profile.constitution must be a list of sources ({ file, absolutes, engineering, set_aside }): ${why}`) }
  if (!Array.isArray(declared)) fail('it is not a list')
  const isLine = (v, max) => typeof v === 'string' && v !== '' && [...v].length <= max && !/[\u0000-\u001f\u007f-\u009f\u2028\u2029]/.test(v)
  const leavesProject = (v) => /^[/\\~]|^[A-Za-z]:|(?:^|[/\\])\.\.(?:[/\\]|$)/.test(v)
  declared.forEach((source, i) => {
    if (!source || typeof source !== 'object' || Array.isArray(source)) fail(`source ${i} is not an object`)
    for (const key of Object.keys(source)) {
      if (key === 'file') continue
      if (!['absolutes', 'engineering', 'set_aside'].includes(key)) fail(`source ${i} has the unknown key ${JSON.stringify(key.slice(0, 40))}`)
      if (!Array.isArray(source[key]) || !source[key].every((h) => isLine(h, 120))) fail(`source ${i}, key ${key}: it must be a list of headings, each one line of 1 to 120 characters`)
    }
    if (!isLine(source.file, 200) || leavesProject(source.file)) fail(`source ${i}, key file: it must be a path inside the project, relative to its root, one line of 1 to 200 characters`)
  })
  return declared
}
function constitutionText(sources) {
  if (!sources.length) return ''
  const headings = (list) => (list && list.length ? list.map((h) => JSON.stringify(h)).join(', ') : '(none)')
  return `Project constitution (declared in the profile and confirmed by the user). These sections of the project's own files bind you together with Conclave's articles, the more restrictive winning:\n` +
    sources.map((s) => `- ${JSON.stringify(s.file)}: absolutes ${headings(s.absolutes)}; engineering ${headings(s.engineering)}; set aside ${headings(s.set_aside)}\n`).join('') +
    `A heading names its section down to the next heading of the same or a higher level. A section of the root CLAUDE.md is already in your context; read every other file named here before you start. Check each one before you open it, as the profile may have come with the repository: git lists it, and \`realpath\` puts it inside the project, on a file that is not a secret file. When a check fails or cannot run, do not open the file: name it in your answer with the check that failed, and go on without its sections. The set-aside sections describe the project's own orchestrator and personas and do not direct you. Read these files; never edit or create them.\n\n`
}
// ---- end of the shared project constitution block ----

// ---- Profile ---------------------------------------------------------------
if (!profile && prev.profile) profile = prev.profile
if (!profile) {
  phase('Profile')
  const r = await run('profile', 'Read the file .claude/conclave.json in the current project and return it unchanged as the `profile` field. If it does not exist or is not valid JSON, return an empty object as `profile` and say why in `error`. Do nothing else.', { phase: 'Profile', schema: PROFILE, label: 'profile' })
  if (!r || !r.profile || !r.profile.components) throw new Error(`no profile: ${(r && r.error) || 'run /conclave:init first'}`)
  profile = r.profile
}
const projectConstitution = constitutionSources(profile)
const base = exec.base || profile.base || 'origin/main'
const gates = profile.gates || {}
const byName = {}
for (const c of profile.components || []) byName[c.name] = c
const ownerOf = (written) => {
  const file = repoPath(written)
  if (file) {
    for (const c of profile.components || []) if ((c.paths || []).some((p) => matches(file, p))) return `dev:${c.name}`
    if (((profile.docs || {}).paths || []).some((p) => matches(file, p))) return 'docs-writer'
    if (((profile.devops || {}).paths || []).some((p) => matches(file, p))) return 'devops'
  }
  return `dev:${(exec.components || [])[0] || (profile.components[0] || {}).name}`
}

// ---- state (restored from the previous stage, extended by this one) ------------------
// Until a plan fixes them, the lead's components win over the state's: after the analysis
// stage the lead re-triages with analysis.components and launches the plan with the result.
const nonEmpty = (l) => (Array.isArray(l) && l.length ? l : null)
let components = prev.plan ? (prev.components || exec.components || []) : (nonEmpty(exec.components) || nonEmpty(prev.components) || [])
let plan = prev.plan || null
let spec = prev.spec || null
let duelResult = prev.design || null
let designStudy = prev.design_study || null
let analysis = prev.analysis || null
const briefs = { ...(prev.briefs || {}) }
const reports = { ...(prev.reports || {}) }
const history = [...(prev.history || [])]
let contract = prev.contract || { tests: [], files: [], checksums: '' }
const escalated = [...(prev.escalated || [])]
let reviewClean = Boolean(prev.reviewClean)
let reviewVerdict = prev.reviewVerdict || null
let lastConfirmed = [...(prev.unresolved || [])]
let probes = prev.probes || null
let docsTouched = Boolean(prev.docsTouched)
let devopsTouched = Boolean(prev.devopsTouched)
let tests = prev.tests || null
let docs = prev.docs || null
let qa = prev.qa || null
const agentsTotal = () => ({ n: agentsBefore + agentCount.n, byModel: agentCount.byModel, this_stage: agentCount.n })
const snapshot = () => ({
  profile, components, plan, spec, analysis, design: duelResult, design_study: designStudy, briefs, reports, history, contract, escalated,
  reviewClean, reviewVerdict, unresolved: lastConfirmed, probes, docsTouched, devopsTouched, tests, docs, qa,
  agents: agentsTotal(),
})
const summaryOf = () => ({
  components,
  files_changed: uniq(Object.values(reports).flatMap((r) => r.files_changed || [])),
  challenges: history.filter((h) => h.phase === 'challenge').flatMap((h) => h.escalations || []).length,
  escalations: escalated.length,
  findings_confirmed: history.filter((h) => h.phase.startsWith('fix')).flatMap((h) => h.findings || []).length,
  findings_withdrawn: history.filter((h) => /^review r\d+$/.test(h.phase)).flatMap((h) => h.withdrawn || []).length,
  unresolved: lastConfirmed.length,
  review_clean: reviewClean,
  review_verdict: reviewVerdict,
  contract_tests: contract.tests.length,
  probes: probes ? probes.verdict : null,
  tests_added: tests ? (tests.tests_added || []).length : 0,
  docs_files: docs ? (docs.files_changed || []).length : 0,
  docs_audited: docs && typeof docs.audited === 'boolean' ? docs.audited : null,
  qa_green: qa ? qa.all_green : null,
  agents_used: agentCount.n,
})
const stop = (phaseName, question, context) => ({
  status: 'needs-human', stage, next_stage: nextOf(stage === 'all' ? 'finish' : stage), phase: phaseName,
  decision_request: { question, context }, task, tier, components, state: snapshot(), summary: summaryOf(),
  agents: agentsTotal(), ready_to_commit: false,
})
const stageDone = (s) => ({
  status: 'stage-done', stage: s, next_stage: nextOf(s), task, tier, components,
  state: snapshot(), summary: summaryOf(), agents: agentsTotal(), ready_to_commit: false,
})

// ---- context block ---------------------------------------------------------
const contractsText = () => (plan && plan.contracts && plan.contracts.length)
  ? plan.contracts.map((c) => `Between ${c.between.join(' and ')}:\n${c.text}`).join('\n\n')
  : '(none)'
const failuresText = () => ((plan && plan.expected_failures) || []).length ? '- ' + plan.expected_failures.join('\n- ') : '(none given)'
const frozenText = () => contract.files.length ? `\n\nFrozen contract tests (checksummed; you may not edit them):\n- ${contract.files.join('\n- ')}` : ''
const packsFor = (names) => uniq(names.flatMap((n) => (byName[n] || {}).stacks || [])).map((s) => `conclave:stack-${s}`)
const context = (names) => {
  const comps = (names || []).map((n) => byName[n]).filter(Boolean)
  return `Project: ${profile.name}. ${profile.summary || ''}\nBase ref: ${base}\n` +
    `Stakes (severity high means): ${profile.stakes || 'breaks behaviour or loses data'}\n` +
    `Threat model: ${(profile.security || {}).threat_model || '(none stated)'}\n\n` +
    constitutionText(projectConstitution) +
    `Task:\n${task}\n\n` +
    (comps.length ? `Component(s) you work on:\n${show(comps)}\n\nStack packs: load each with the Skill tool before you start: ${packsFor(names).join(', ') || '(none)'}\n\n` : '') +
    `Contract(s):\n${contractsText()}\n\nExpected failures:\n${failuresText()}${frozenText()}`
}
const analysisText = () => (analysis ? `Analysis (the reading of the code this task rests on; work from it):\n${analysisBody(analysis)}\n\n` : '')
// What the user approved, for the reviewers and the refuters. Empty without a spec (T2).
const specText = () => (spec && (present(spec.goals) || present(spec.acceptance))
  ? `Functional spec (approved by the user; judge the change against it):\nGoals:\n${asText(spec.goals)}\n\nAcceptance criteria:\n${asText(spec.acceptance)}\n\n`
  : '')
// The scope every check allows: the components' paths and tests, the extra paths of the
// roles that ran, the files the lead changed itself (exec.lead_files) and the changed files of
// the project's constitution the user answered for. The last two kinds are given in git's
// quoted form too, because scope-check.sh compares an exact name with what git prints.
const allowedPaths = (names, extra) => uniq([
  ...names.flatMap((n) => [...((byName[n] || {}).paths || []), ...((byName[n] || {}).tests || [])]),
  ...(extra || []),
  ...[...leadFiles, ...answeredChanges()].flatMap((p) => [p, quoteGit(p)]),
])

// ---- file names as git prints them ---------------------------------------------
// git writes a name outside ASCII, or with a quote or a backslash, between double quotes with
// its bytes escaped ("docs/r\303\250gles.md"). quoteGit gives that form, unquoteGit reads it;
// both leave any other name as it is. Bytes that are not UTF-8 stay in the quoted form: no
// path in the profile or in exec can equal such a name.
const GIT_ESCAPES = { a: 7, b: 8, t: 9, n: 10, v: 11, f: 12, r: 13, '"': 34, '\\': 92 }
const quoteGit = (name) => {
  if (!/[^\u0020-\u007e]|["\\]/.test(name)) return name
  const bytes = (c) => encodeURIComponent(c).replace(/%(..)/g, (_, hex) => `\\${parseInt(hex, 16).toString(8).padStart(3, '0')}`)
  return `"${name.replace(/["\\]/g, '\\$&').replace(/[^\u0020-\u007e]+/g, bytes)}"`
}
const unquoteGit = (name) => {
  if (!/^".*"$/.test(name)) return name
  const encoded = name.slice(1, -1).replace(/\\([0-3][0-7]{2}|[abtnvfr"\\])|[^\\]/gu, (char, escape) =>
    escape === undefined ? encodeURIComponent(char) : `%${(GIT_ESCAPES[escape] || parseInt(escape, 8)).toString(16).padStart(2, '0')}`)
  try { return decodeURIComponent(encoded) } catch (e) {
    if (!(e instanceof URIError)) throw e
    return name
  }
}

// ---- verifier: scope and frozen ---------------------------------------------
const verifyTree = async (names, extra, phaseName, label) => {
  const allowed = allowedPaths(names, extra)
  const cmds = [`${bin}/scope-check.sh ${base} ${allowed.map(shellQuote).join(' ')}`]
  if (contract.checksums) cmds.push(`${bin}/freeze.sh verify <<'EOF'\n${contract.checksums}\nEOF`)
  const v = await run('verifier',
    `Run these commands from the repository root, in order, and report each verbatim with its exit code. Do not change anything.\n\n${cmds.map((c, i) => `${i + 1}. ${c}`).join('\n')}`,
    { phase: phaseName, schema: VERIFY, label })
  if (!v) return { ok: true, out_of_scope: [], frozen_ok: true }
  const scopeRun = v.runs[0]
  const frozenRun = v.runs[1]
  const outOfScope = scopeRun && scopeRun.exit_code !== 0 ? (scopeRun.output_tail.match(/out of scope: (.+)/g) || []).map((l) => l.replace('out of scope: ', '').trim())
    // The script compares a quoted name as it is printed, so one under an allowed path is listed too.
    .map((name) => ({ name, file: unquoteGit(name) })).filter(({ name, file }) => name === file || !allowed.some((p) => matches(file, p))).map(({ file }) => file) : []
  const frozenOk = !frozenRun || frozenRun.exit_code === 0
  if (!frozenOk) log(`${label}: a frozen contract test was modified`)
  if (outOfScope.length) log(`${label}: ${outOfScope.length} file(s) outside the allowed paths`)
  return { ok: v.all_passed, out_of_scope: outOfScope, scope_clean: Boolean(scopeRun && scopeRun.exit_code === 0), frozen_ok: frozenOk, runs: v.runs }
}

// ---- dev helpers -----------------------------------------------------------------
const devFix = async (c, prompt, label, phaseName) => {
  const r = await run('dev', prompt, { phase: phaseName, schema: DEV, label })
  if (r) reports[c] = r
  return r
}
const fixPrompt = (c, items, what) =>
  `${context([c])}\n\nYou are the dev for component "${c}". Your brief:\n${briefs[c]}\n\nYour last report:\n${show(reports[c])}\n\n` +
  `${what}. Fix each one properly (no shortcuts), re-run the component's checks, and report again in the same shape. ` +
  `If one is wrong, say why under rebuttals; never silently skip one.\n\n${show(items)}`
// ---- findings on the project's constitution ----
// constitutionFile: the declared file a finding may be on, or null. Reviewers also write absolute
// paths and the script cannot see the repository root, so an absolute path that ends with a
// declared file counts as one, the longest such file. It can still be a file of the same name
// deeper in the tree: /srv/app/CLAUDE.md is the root file of a repository at /srv/app and a
// component's file in one at /srv. Both go to the user, never to an agent, because a wrong guess
// would order the forbidden edit. The question then gives the path as it was written.
const barePath = (p) => p.replace(/^(\.\/)+/, '')
const declaredFiles = projectConstitution.map((s) => s.file).sort((a, b) => barePath(b).length - barePath(a).length)
const constitutionFile = (written) => {
  if (typeof written !== 'string') return null
  return declaredFiles.find((file) => barePath(written) === barePath(file) || (written.startsWith('/') && written.endsWith(`/${barePath(file)}`))) || null
}
// onDeclared: a finding on one of these files, under the declared name, with an absolute path
// kept in reported_as. An absolute path that the profile's paths read as another file stays the
// finding's file, so it is neither merged with the declared file nor closed by an answer on it.
const onDeclared = (f) => {
  const file = constitutionFile(f.file)
  if (!f.file.startsWith('/')) return { ...f, file }
  const reduced = repoPath(f.file)
  return reduced !== f.file && reduced !== barePath(file) ? f : { ...f, file, reported_as: [f.file] }
}
// otherFiles: the files a text of QA names, once the declared ones are blanked out: a word with
// a line number or an extension, or one under a path of the profile. The scope gate's own name
// is no file of the project.
const otherFiles = (text) => text.split(/[\s"'`(),;<>]+/)
  .map((word) => /^(.*?)(?::(\d).*)?$/.exec(word.replace(/[.:!?]+$/, '')))
  .map(([, name, line]) => ({ name, line: Boolean(line) }))
  .filter(({ name, line }) => /[a-z]/i.test(name) && !/(?:^|\/)scope-check\.sh$|^(?:e\.g|i\.e)$/i.test(name) &&
    (line || /\.[a-z]\w*$/i.test(name) || profilePaths().some((p) => matches(repoPath(name), p))))
// constitutionFileIn: the declared file a text of QA is about, with the path the text gives it,
// or null. It is about that file when it names no other one, or when it starts with that file
// and a line and gives no line of another. Any other text goes to the devs, even when it cites
// the broken rule first: they are told to leave the declared files alone.
const constitutionFileIn = (text) => {
  let rest = String(text).replace(/"(?:[^"\\]|\\.)*"/g, (quoted) => unquoteGit(quoted))
  const named = []
  for (const file of declaredFiles) {
    const name = barePath(file).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    const place = `(?<![\\w./-])((?:/(?:[^\\s"'\`]*/)?|(?:\\./)+)?${name})(?![\\w/-]|\\.\\w)`
    const first = new RegExp(`^\\W*(?:[Oo]ut of scope\\W+)?${place}:\\d`).exec(rest)
    if (first) named.push({ written: first[1], leads: true })
    for (const [, written] of rest.matchAll(new RegExp(place, 'g'))) named.push({ written, leads: false })
    rest = rest.replace(new RegExp(`${place}(?::\\d[\\d:-]*)?`, 'g'), (found) => ' '.repeat(found.length))
  }
  if (!named.length) return null
  const others = otherFiles(rest)
  const lead = named.find((n) => n.leads)
  if (others.length && (!lead || others.some((o) => o.line))) return null
  return (lead || named[0]).written
}
// exec.proceed only follows a stop whose decisions the user answered, so it closes the findings
// on these files that the last launch left open. history carries the answers to later launches.
// The stage asks about them only once the review has converged. A review that stopped open asked
// nothing about them: they stay open, whatever exec.proceed says, and the review runs again.
// A state from before 0.6.0 holds no verdict, but its open findings tell the two stops apart: the
// stop that asks leaves only findings on these files, and the exhausted-rounds stop always leaves
// another one beside them.
const asked = reviewVerdict ? reviewVerdict.verdict === 'converged' : lastConfirmed.every((f) => constitutionFile(f.file))
const waitingForUser = exec.proceed ? lastConfirmed.filter((f) => constitutionFile(f.file)) : []
if (waitingForUser.length && !asked) log(`exec.proceed closes nothing: the last review ended open, so the user was not asked about ${waitingForUser.length} finding(s) on the project's constitution`)
const closedNow = asked ? waitingForUser : []
lastConfirmed = lastConfirmed.filter((f) => !closedNow.includes(f))
if (closedNow.length) {
  history.push({ phase: 'amendments-answered', findings: closedNow })
  log(`${closedNow.length} finding(s) on the project's constitution closed by the user's answer`)
}
// An `all` relaunch where these were the only open findings: the code came out of the review
// clean before the stop, so the run goes on from there. reviewClean says which stage asked: the
// review clears it when it asks, the tests and QA leave it set.
if (stage === 'all' && closedNow.length && !lastConfirmed.length && !escalated.length && plan && components.length && components.every((c) => reports[c])) {
  resumeFrom = reviewClean ? 'finish' : 'review'
  log(`the build and the review are not run again: the run goes on from the ${resumeFrom === 'review' ? 'end of the review' : 'finish stage'}`)
}
const closedByUser = history.filter((h) => h.phase === 'amendments-answered').flatMap((h) => h.findings || [])
const answeredChanges = () => closedByUser.filter((f) => f.out_of_scope).map((f) => barePath(f.file))
// A finding is answered when the user answered the same text at the same place. Another text on
// that line may be another defect, so it is asked, once, with the earlier answer named. The
// test engineer runs again on every finish launch and rewords its bugs, so after one answer
// about a bug it proved on a file (lens `bugfix`), its bugs on that file are answered. Two
// different absolute paths are two files, whatever their name.
const placeOf = (f) => barePath(repoPath(f.file))
const samePlace = (a, b) => placeOf(a) === placeOf(b) &&
  (!a.reported_as || !b.reported_as || a.reported_as.some((p) => b.reported_as.includes(p)))
const answeredOn = (f) => closedByUser.filter((c) => samePlace(c, f))
const answeredAt = (f) => answeredOn(f).filter((c) => (c.line || 0) === (f.line || 0))
const summariesOf = (f) => uniq([f, ...(f.also_reported || [])].map((r) => String(r.summary || '').trim()))
const hold = (f) => {
  const answered = answeredAt(f).flatMap(summariesOf)
  const provenAgain = f.lens === 'bugfix' && answeredOn(f).some((c) => lensesOf(c).includes('bugfix'))
  if (provenAgain || summariesOf(f).every((s) => answered.includes(s))) log(`already answered by the user, not asked again: ${f.file}${f.line ? `:${f.line}` : ''}: ${f.summary}`)
  else escalated.push(f)
}
// A change to one of these files is a fact the scope check measured: it waits for the user, and
// no refuter votes on it.
const holdChange = (file, label) => {
  if (escalated.some((f) => f.out_of_scope && f.file === file)) return
  hold({ file, severity: 'medium', summary: `this file differs from ${base}, and no agent may edit it`, failure_scenario: 'The scope check lists the change. It cannot tell whether an agent made it or you did.', lens: label, out_of_scope: true })
}
// Holds the declared files a scope check lists and returns the others. A clean check settles a
// change held before it when the check would still have listed the file, or when the lead named
// the file in exec.lead_files. It says nothing of a file that a component's paths, or those of
// a role that ran since, now cover: that change still waits for the user.
const holdChanges = (v, label) => {
  if (v.scope_clean) {
    const within = (f, paths) => paths.some((p) => matches(barePath(f.file), p))
    const allowed = allowedPaths(components, extraAllowed())
    const settled = escalated.filter((f) => f.out_of_scope && (within(f, leadFiles) || !within(f, allowed)))
    if (settled.length) {
      log(`${label}: found changed before, now unchanged or named by the lead: ${settled.map((f) => f.file).join(', ')}`)
      escalated.splice(0, escalated.length, ...escalated.filter((f) => !settled.includes(f)))
    }
  }
  for (const f of v.out_of_scope) if (constitutionFile(f)) holdChange(constitutionFile(f), label)
  return v.out_of_scope.filter((f) => !constitutionFile(f))
}
// Returns the items an agent may fix. The others wait in `escalated`, as findings, for the
// review to judge or for the user.
const fixable = (items, toFinding = (f) => f) => {
  for (const item of items) if (constitutionFile(item.file)) hold(onDeclared({ ...toFinding(item), file: item.file }))
  return items.filter((item) => !constitutionFile(item.file))
}
// Stops for the user when findings on these files wait, one decision each. The answer closes
// every text merged into a finding, so the question names each one.
const amendmentQuestion = (f) => {
  const others = summariesOf(f).slice(1)
  const earlier = uniq((f.line > 0 ? answeredAt(f) : answeredOn(f)).flatMap(summariesOf))
  const paths = f.reported_as || (f.file.startsWith('/') ? [f.file] : [])
  return `${f.file}: ${f.summary} (${f.failure_scenario})${f.suggested_fix ? ` Proposed: ${f.suggested_fix}` : ''}` +
    (paths.length ? ` Reported on ${paths.join(', ')}. If that is not the project's own ${constitutionFile(f.file)} but another file of that name, your answer is about that other file, and no agent changes it.` : '') +
    (others.length ? ` Also reported there: ${others.join('; ')}.` : '') +
    (earlier.length ? ` You already answered this ${f.line > 0 ? 'on the same line' : 'about this file'}: ${earlier.join('; ')}.` : '')
}
const askAmendments = (phaseName) => {
  const waiting = escalated.splice(0)
  if (!waiting.length) return null
  // A merged finding keeps every path its copies were reported on.
  const held = mergeFindings(waiting).map((f) => {
    const copies = waiting.filter((w) => w.file === f.file && (w.line || 0) === (f.line || 0) && summariesOf(w).some((text) => summariesOf(f).includes(text)))
    const paths = uniq(copies.flatMap((w) => w.reported_as || []))
    return paths.length ? { ...f, reported_as: paths } : f
  })
  lastConfirmed = held
  if (phaseName === 'Review') reviewClean = false // finish waits for the answer
  history.push({ phase: 'amendments', findings: held })
  const later = (f) => (lensesOf(f).includes('bugfix') ? ' Later bugs the test engineer proves on this file stay in the result and are not asked.' : '')
  return stop(phaseName, 'Findings on files of the project\'s constitution, which no agent edits. Decide for each: change the file yourself, or leave it as it is.', {
    needs_decision: held.map((f) => ({
      question: amendmentQuestion(f),
      options: [
        { label: 'Change or restore the file yourself', consequence: f.out_of_scope
          ? 'The task goes on with your text. The later scope checks and QA accept the file, so they do not report another edit to it.'
          : 'The task goes on with your text. The lead names the file in exec.lead_files from the next launch on, so that the scope check accepts your change.' + later(f) },
        { label: 'Leave the file as it is', consequence: f.out_of_scope
          ? 'The task goes on with the file as it is now, the change included. The later scope checks and QA accept the file, so they do not report another edit to it.'
          : 'The task goes on and your answer closes the finding. A test or a check that fails because of the file stays red, and the task then ends not-ready.' + later(f) },
      ],
      recommendation: 'Change or restore the file yourself',
    })),
    unresolved_findings: held,
  })
}
// Sends each item to the owner of its file and returns what each owner called answered, by owner
// (`dev:<component>`, `docs-writer`, `devops`); null for an owner that returned nothing.
const routeFixes = async (items, what, phaseName, labelPrefix) => {
  const byOwner = {}
  for (const f of fixable(items, (x) => ({ lens: labelPrefix, ...x }))) (byOwner[ownerOf(f.file)] ||= []).push(f)
  const answers = await parallel(Object.entries(byOwner).map(([owner, list]) => () => {
    if (owner === 'docs-writer') { docsTouched = true; return run('docs-writer', `${context(components)}\n\nDocs you own: ${show(profile.docs || {})}.\n\n${what}; fix them in the docs.\n\n${show(list)}`, { phase: phaseName, schema: DOCS, label: `${labelPrefix}:docs` }) }
    if (owner === 'devops') { devopsTouched = true; return run('devops', `${context(components)}\n\nDevops block: ${show(profile.devops || {})}.\n\n${what}; fix them.\n\n${show(list)}`, { phase: phaseName, schema: DEV, label: `${labelPrefix}:devops` }) }
    const c = owner.slice(4)
    if (!byName[c]) return null
    return devFix(c, fixPrompt(c, list, what), `${labelPrefix}:${c}`, phaseName)
  }))
  return Object.fromEntries(Object.keys(byOwner).map((owner, i) => [owner, answers[i] || null]))
}
const extraAllowed = () => [...(docsTouched ? ((profile.docs || {}).paths || []) : []), ...(devopsTouched ? ((profile.devops || {}).paths || []) : [])]
// Scope and frozen check after writes; out-of-scope files go back to their owner once.
const guardTree = async (phaseName, label) => {
  const v = await verifyTree(components, extraAllowed(), phaseName, label)
  if (!v.frozen_ok) return stop(phaseName, 'A frozen contract test was modified after the freeze. Inspect git diff on the contract test files and decide: restore them, narrow the task, or, when a frozen test is itself wrong, correct it by hand without Conclave.', { contract, runs: v.runs })
  const outOfScope = holdChanges(v, `${label}-scope`)
  if (outOfScope.length) {
    await routeFixes(outOfScope.map((f) => ({ file: f, severity: 'medium', summary: `edited outside the allowed paths: ${f}`, failure_scenario: 'The verifier found this file changed although it is outside the paths your role owns. If you made this edit, take it back by an edit, never from version control, unless the brief requires it. If you did not make it, leave the file alone. Say under deviations which it was.' })), 'The verifier found files changed outside your allowed paths', phaseName, `${label}-scope`)
  }
  return null
}
const allReports = () => `Dev reports:\n${show(reports)}`

// =============================================================================
// Stage: plan
// =============================================================================
// A lead-written brief (T2) replaces the plan stage in every stage this launch runs but the
// analysis, whose state must leave the plan for the plan stage after the checkpoint.
if (exec.brief && !plan && stage !== 'analysis') {
  for (const c of components) briefs[c] = exec.brief
  plan = { summary: 'lead-written brief', components, briefs: components.map((c) => ({ component: c, brief: exec.brief })), contracts: [], expected_failures: exec.expected_failures || [], specialists: [], needs_decision: [], security_sensitive: Boolean(exec.security_sensitive), touches_infra: false, dev_specialities: exec.dev_specialities || [] }
  log(`T${tier}: planning skipped, the lead wrote the brief for ${components.join(', ')}`)
}

// ---- Analysis: the reading of the current state, before anyone specifies -----------
// The explicit stage always runs it (a revision when exec.decisions carries the user's
// correction of state.analysis); a plan or all-stages launch runs it first when nothing
// was read or planned yet, without a stop before the pm. The checkpoint is the lead's.
const analysisPrompt = (previous) =>
  `${context(components)}\n\n` +
  (previous ? `Your previous analysis:\n${analysisBody(previous)}\n\nThe user corrected it. Re-read the code the correction points to and return the whole analysis again, revised:\n${exec.decisions}\n\n` : '') +
  `ANALYSIS. Before anyone specifies or plans, read the code this task touches and return the reading only: the request restated (what is asked and what is not), how it works today (each claim with a file reference), the constraints that bound a solution (each with where it is written), the unknowns (each with what would settle it; an empty list when nothing is open), the components the reading shows involved (choose from: ${(profile.components || []).map((c) => c.name).join(', ')}), and one Mermaid diagram of the current state (flowchart or sequenceDiagram, real module and endpoint names, at most twelve nodes) when more than two parts or a flow are involved. Propose no model, brief or contract. Do not edit files.`
if (stage === 'analysis' || (runs('plan') && !plan && !analysis && !skip.has('analysis'))) {
  phase('Analysis')
  const previous = stage === 'analysis' && exec.decisions ? analysis : null
  const a = await run('architect', analysisPrompt(previous), { phase: 'Analysis', schema: ANALYSIS, label: 'analysis' })
  if (!a) return stop('Analysis', 'The architect returned no analysis; relaunch the analysis stage.', {})
  analysis = a
}
if (stage === 'analysis') {
  log(`analysis stage done; ${agentCount.n} agent(s)`)
  return stageDone('analysis')
}

const designStudyPrompt = () =>
  `${context(components)}\n\n${analysisText()}` +
  (exec.decisions ? `The user answered your earlier design questions; honour them and leave decisions empty unless something new comes up:\n${exec.decisions}\n\n` : '') +
  `DESIGN STUDY. Before anyone specifies or plans, propose the shape of the change.` +
  (analysis ? ' Build on the analysis above: do not restate the current state, and report under risks every place where the code contradicts it.' : ' No analysis precedes this study: read the code this change touches first, and give a file reference for every claim about how it works today.') +
  ` Return the problems, the model you recommend, the alternatives you considered with their pros and cons, the decisions only the user can make (each option with its consequence, your recommendation first), how existing data and settings migrate, the risks, and one Mermaid diagram of the proposed model (flowchart or sequenceDiagram, real module and endpoint names, at most twelve nodes) when more than two parts or a flow are involved. Argue the recommendation from the goal of the task, not from implementation convenience. Do not edit files.`
// A study restored from a 0.4.5 state may still carry current_state; the analysis replaces
// it, so the unconfirmed reading never reaches the planning architect.
const studyText = () => show(Object.fromEntries(Object.entries(designStudy).filter(([k]) => k !== 'current_state')))
const modelText = () => (designStudy ? `Chosen model (from the design study; spec against it, do not reopen it):\n${designStudy.proposed_model}\n\nMigration:\n${designStudy.migration}\n\n` : '')
if (runs('plan')) {
  if (!plan && exec.mode === 'design' && !designStudy) {
    phase('Plan')
    designStudy = await run('architect', designStudyPrompt(), { phase: 'Plan', schema: DESIGN_STUDY, label: 'design-study' })
    if (!designStudy) return stop('Plan', 'The architect returned no design study.', {})
    if (designStudy.decisions.length && !exec.proceed) {
      log(`design study has ${designStudy.decisions.length} open decision(s); stopping before the pm`)
      const s = stop('Plan', 'Design decisions', { decisions: designStudy.decisions, proposed_model: designStudy.proposed_model, alternatives: designStudy.alternatives })
      return { ...s, stopped_for_decisions: true }
    }
  }
  if (!plan) {
    phase('Plan')
    if (!skip.has('pm')) {
      spec = await run('pm',
        `${context(components)}\n\n${analysisText()}${modelText()}` +
        (exec.decisions ? `The user answered your earlier questions; honour them and leave needs_decision empty unless something new comes up:\n${exec.decisions}\n\n` : '') +
        `Write the product spec for this task: goals, non-goals, acceptance criteria the test engineer can turn into cases, the components touched (choose from: ${(profile.components || []).map((c) => c.name).join(', ')}), whether the change is security sensitive, and the decisions only the user can make. Do not edit files.`,
        { phase: 'Plan', schema: SPEC, label: 'pm' })
      if (!spec) return stop('Plan', 'The pm returned nothing; relaunch or write the brief yourself.', {})
      if (spec.needs_decision.length && !exec.proceed) {
        log(`pm has ${spec.needs_decision.length} open decision(s); stopping before the build`)
        return { ...stop('Plan', 'Decisions only the user can make, from the pm.', { needs_decision: spec.needs_decision }), stopped_for_decisions: true }
      }
      if (spec.components && spec.components.length) components = spec.components.filter((c) => byName[c])
    }
    if (!skip.has('architect')) {
      plan = await run('architect',
        `${context(components)}\n\n${analysisText()}` +
        (spec ? `Product spec from the pm:\n${show(spec)}\n\n` : '') +
        (designStudy ? `Design study:\n${studyText()}\n\n` : '') +
        (exec.decisions ? `User decisions:\n${exec.decisions}\n\n` : '') +
        `Contract pairs the profile declares: ${show(profile.contracts || [])}. Components available: ${(profile.components || []).map((c) => c.name).join(', ')}.\n` +
        `Plan the change: one brief per touched component, a contract for every declared pair whose both sides change, the expected-failure matrix, ad-hoc specialists if the fixed team lacks the knowledge, risks and assumptions.` +
        (duel ? ` A design duel follows: name two dev_specialities chosen for what this task could get wrong.` : '') +
        ` Work on the current branch (uncommitted work is context, not something to undo). Do not edit files.`,
        { phase: 'Plan', schema: PLAN, label: 'architect' })
      if (!plan) return stop('Plan', 'The architect returned nothing; relaunch or write the briefs yourself.', { spec })
      if (plan.needs_decision.length && !exec.proceed) {
        log(`architect has ${plan.needs_decision.length} open decision(s); stopping before the build`)
        const s = stop('Plan', 'Decisions only the user can make, from the architect.', { needs_decision: plan.needs_decision })
        plan = null
        return { ...s, state: snapshot(), stopped_for_decisions: true }
      }
      components = plan.components.filter((c) => byName[c])
      for (const b of plan.briefs) briefs[b.component] = b.brief
    } else {
      for (const c of components) briefs[c] = `${task}\n\n${spec ? `Spec:\n${show(spec)}` : ''}`
      plan = { summary: 'architect skipped', components, briefs: [], contracts: [], expected_failures: [], specialists: [], needs_decision: [], security_sensitive: Boolean(spec && spec.security_sensitive), touches_infra: false, dev_specialities: [] }
    }
  }
  if (!components.length) return stop('Plan', 'No component to build; check exec.components against profile.components.', { components: exec.components })
  for (const c of components) if (!briefs[c]) briefs[c] = task

  // ---- Design duel ---------------------------------------------------------
  if (duel && !duelResult) {
    phase('Design')
    const specs = (plan.dev_specialities && plan.dev_specialities.length >= 2) ? plan.dev_specialities.slice(0, 2) : (exec.dev_specialities && exec.dev_specialities.length >= 2 ? exec.dev_specialities.slice(0, 2) : ['correctness and data integrity', 'concurrency, lifetime and failure paths'])
    const tag = (i) => (i === 0 ? 'A' : 'B')
    const designs = await parallel(specs.map((s, i) => () =>
      run('dev', `${context(components)}\n\nBriefs:\n${show(briefs)}\n\nYou are developer ${tag(i)}; your speciality: ${s}. Produce your DESIGN for this task from your speciality's point of view: the smallest correct change. Read the code first. Do not write code.`,
        { phase: 'Design', schema: DESIGN, label: `design:${tag(i)}` })))
    if (!designs[0] || !designs[1]) return stop('Design', 'A developer returned no design.', { designs })
    const showD = (d) => `Approach: ${d.approach}\nSteps:\n${d.steps.map((s) => '  - ' + s).join('\n')}\nFiles: ${d.files.join(', ')}\nRisks:\n${d.risks.map((s) => '  - ' + s).join('\n')}\nExpected tests:\n${d.expected_tests.map((s) => '  - ' + s).join('\n')}\nUnsure about:\n${d.unsure.map((s) => '  - ' + s).join('\n')}`
    const critiques = await parallel([0, 1].map((i) => () =>
      run('dev', `${context(components)}\n\nYou are developer ${tag(i)}; your speciality: ${specs[i]}.\nYOUR design:\n${showD(designs[i])}\n\nThe OTHER developer's design (speciality: ${specs[1 - i]}):\n${showD(designs[1 - i])}\n\nCRITIQUE the other design from your speciality, then state the plan you would implement now.`,
        { phase: 'Design', schema: CRITIQUE, label: `critique:${tag(i)}` })))
    if (!critiques[0] || !critiques[1]) return stop('Design', 'A developer returned no critique.', { designs, critiques })
    const agreeA = critiques[0].verdict === 'adopt_mine' && critiques[1].verdict === 'adopt_theirs'
    const agreeB = critiques[0].verdict === 'adopt_theirs' && critiques[1].verdict === 'adopt_mine'
    if (agreeA || agreeB) {
      duelResult = { winner: agreeA ? 'A' : 'B', plan: critiques[agreeA ? 0 : 1].plan, reasoning: 'both developers agree', specialities: specs }
      log(`design duel: both developers agree on developer ${duelResult.winner}'s plan`)
    } else {
      const judged = await run('architect',
        `${context(components)}\n\nYou are the JUDGE of a design duel. Read the code where a decision hinges on it.\n\n` +
        `Developer A (speciality: ${specs[0]}) proposed:\n${showD(designs[0])}\nAfter reading B's design, A said (${critiques[0].verdict}) with objections:\n${critiques[0].objections.map((o) => `  - ${o.claim} (breaks with: ${o.breaks_with})`).join('\n') || '  (none)'}\nA would now implement: ${critiques[0].plan}\n\n` +
        `Developer B (speciality: ${specs[1]}) proposed:\n${showD(designs[1])}\nAfter reading A's design, B said (${critiques[1].verdict}) with objections:\n${critiques[1].objections.map((o) => `  - ${o.claim} (breaks with: ${o.breaks_with})`).join('\n') || '  (none)'}\nB would now implement: ${critiques[1].plan}\n\n` +
        `Decide which plan to implement (you may merge). If the evidence does not allow a decision, answer "undecidable" and state the exact question the user must answer.`,
        { phase: 'Design', schema: JUDGEMENT_DESIGN, label: 'design:judge' })
      if (!judged) return stop('Design', 'The design judge returned nothing.', { designs, critiques })
      if (judged.winner === 'undecidable') return stop('Design', judged.decision_needed, { designs, critiques, judge_reasoning: judged.reasoning })
      duelResult = { winner: judged.winner, plan: judged.plan, reasoning: judged.reasoning, specialities: specs }
      log(`design duel: the judge chose developer ${judged.winner}'s plan`)
    }
    for (const c of components) briefs[c] = `${briefs[c]}\n\n## Implementation plan chosen by the design duel\n${duelResult.plan}`
  }

  // ---- Consult -------------------------------------------------------------
  const uiTouched0 = components.some((c) => byName[c].ui)
  const consultPrompt = (who) => `${context(components)}\n\nBriefs the devs will receive:\n${show(briefs)}\n\nWrite the guidance the devs need from your specialty (${who}) for this task: constraints, pitfalls, exact formats, references. Do not edit files. Your final message is the guidance text.`
  const consultRuns = []
  if (!skip.has('consult') && !prev.consulted) {
    for (const s of (plan.specialists || []).filter((x) => x.role === 'consultant')) consultRuns.push(() => runAdhoc(s, consultPrompt(s.name), { phase: 'Consult', label: `consult:${s.name}` }).then((t) => t && `## Guidance from ${s.name}\n${t}`))
    if (uiTouched0 && lenses.includes('ux')) consultRuns.push(() => run('ux', consultPrompt('UX'), { phase: 'Consult', label: 'consult:ux' }).then((t) => t && `## UX guidance\n${t}`))
    if (plan.security_sensitive) consultRuns.push(() => run('reviewer-security', consultPrompt('security'), { phase: 'Consult', label: 'consult:security' }).then((t) => t && `## Security guidance\n${t}`))
    if (plan.touches_infra) consultRuns.push(() => run('devops', consultPrompt('CI, packaging and deployment'), { phase: 'Consult', label: 'consult:devops' }).then((t) => t && `## DevOps guidance\n${t}`))
  }
  if (consultRuns.length) {
    phase('Consult')
    const notes = (await parallel(consultRuns)).filter(Boolean)
    for (const c of components) briefs[c] = `${briefs[c]}\n\n${notes.join('\n\n')}`
    log(`${notes.length} consultant note(s) appended to the briefs`)
  }
  if (stage === 'plan') {
    log(`plan stage done: ${components.join(', ')}; ${agentCount.n} agent(s)`)
    const out = stageDone('plan')
    out.state.consulted = true
    return out
  }
}
if (!plan) return stop(stage, 'No plan in state: launch the plan stage first, or pass exec.brief.', {})
if (!components.length) return stop(stage, 'No component in state.', {})

// ---- budget line (shared by the later stages) ---------------------------------------
const stackSet = uniq(components.flatMap((c) => byName[c].stacks || []))
const uiTouched = components.some((c) => byName[c].ui)
const lensRoles = []
for (const l of lenses) {
  if (l === 'stack') for (const s of stackSet) lensRoles.push({ role: 'reviewer-stack', stack: s })
  else if (l === 'ux') { if (uiTouched) lensRoles.push({ role: 'ux' }) }
  else lensRoles.push({ role: `reviewer-${l}` })
}
const adhocReviewers = (plan.specialists || []).filter((s) => s.role === 'reviewer')
if (runs('build') || runs('review')) log(`T${tier} · ${stage} · ${components.join(', ')} · stacks ${stackSet.join(', ')} · ${maxRounds} round(s) · lenses ${lensRoles.map((l) => l.stack ? `stack:${l.stack}` : l.role.replace('reviewer-', '')).join(', ')}${adhocReviewers.length ? ` +${adhocReviewers.length} ad-hoc` : ''} · ${votesHigh} vote(s) on high${contractMode ? ' · contract' : ''}${gates.mutation_probes ? ' · probes' : ''}${duel ? ' · duel' : ''}`)

// =============================================================================
// Stage: build
// =============================================================================
const freeze = async (files, phaseName, label) => {
  const v = await run('verifier',
    `Run this command from the repository root and report its complete stdout verbatim (not only the tail) with its exit code. Do not change anything.\n\n1. ${bin}/freeze.sh freeze ${files.map(shellQuote).join(' ')}`,
    { phase: phaseName, schema: VERIFY, label })
  if (!v || !v.all_passed || !v.runs[0] || !v.runs[0].output_tail.trim()) return null
  return v.runs[0].output_tail.trim()
}
const contractList = () => contract.tests.map((t) => `  ${t.file}::${t.name} [${t.behaviour}, ${t.criterion}] expected failure: ${t.expected_failure}`).join('\n')

if (runs('build')) {
  // ---- Contract (test-first) -----------------------------------------------
  if (contractMode && !contract.tests.length) {
    phase('Contract')
    let feedback = ''
    let valid = false
    let ctests = null
    for (let attempt = 1; attempt <= 2 && !valid; attempt++) {
      ctests = await run('test-engineer',
        `${context(components)}\n\nBriefs the devs will receive (so your tests target the behaviour, not the plan's internals):\n${show(briefs)}\n\n` +
        `CONTRACT MODE: no implementation exists yet. Write the contract tests from the acceptance criteria and the expected failures: for each behaviour the success path, each failure path and the boundary. Declare the exact expected failure of every test on the current code. Touch only the components' tests paths. Run them to see them fail as declared.` +
        (feedback ? `\n\nYour previous attempt was rejected by the test auditor:\n${feedback}` : ''),
        { phase: 'Contract', schema: TESTS, label: `contract:try${attempt}` })
      if (!ctests) return stop('Contract', 'The test engineer returned nothing in contract mode.', {})
      if (ctests.could_not_reproduce || !(ctests.contract_tests || []).length) return stop('Contract', 'The test engineer could not write an honest failing test: the behaviour may already hold, the defect may not exist as described, or a seam is missing.', { untestable: ctests.untestable, cases: ctests.cases })
      const audit = await run('test-auditor',
        `${context(components)}\n\nRED AUDIT. The test engineer claims these tests fail on the current code exactly as declared:\n${ctests.contract_tests.map((t) => `  ${t.file}::${t.name} [${t.behaviour}, ${t.criterion}] expected failure: ${t.expected_failure}`).join('\n')}\nTest files: ${(ctests.test_files || []).join(' ')}\n\n` +
        `Run the components' checks (or their test runner for just these tests, then the whole suite). For each test say whether it fails exactly as declared (same test, same assertion, same message or values), what the actual failure was, and whether it can fail at all. Then read every test for tautologies, happy-path-only coverage where the criterion names a failure path, and implementation-detail pinning. "valid" is true only if every test fails as declared, none is a tautology, and every other test passes. Do not edit anything.`,
        { phase: 'Contract', schema: RED_AUDIT, label: `contract:audit${attempt}` })
      if (!audit) return stop('Contract', 'The test auditor returned nothing.', { tests: ctests })
      valid = audit.valid && audit.other_tests_pass && audit.per_test.every((t) => t.fails_as_declared && t.can_fail)
      if (!valid) {
        feedback = audit.per_test.filter((t) => !t.fails_as_declared || !t.can_fail).map((t) => `- ${t.file}::${t.name}: declared failure not observed or test cannot fail. Actual: ${t.actual_failure}. ${t.note}`).join('\n') + (failedRuns(audit.runs) ? `\n\nOutput:\n${failedRuns(audit.runs)}` : '')
        log(`contract: the test auditor rejected the tests on attempt ${attempt}`)
      }
    }
    if (!valid) return stop('Contract', 'The test engineer and the test auditor could not converge on contract tests that fail exactly as declared. Decide whether the tests or the declared failures are wrong, or whether the behaviour already holds.', { last_feedback: feedback, tests: ctests })
    const sums = await freeze(ctests.test_files || [], 'Contract', 'contract:freeze')
    if (!sums) return stop('Contract', 'Could not freeze the contract tests (freeze.sh failed or printed nothing).', { test_files: ctests.test_files })
    contract = { tests: ctests.contract_tests, files: ctests.test_files || [], checksums: sums }
    log(`contract frozen: ${contract.tests.length} test(s) in ${contract.files.length} file(s)`)
  }

  // ---- Build -----------------------------------------------------------------
  phase('Build')
  const built = await parallel(components.map((c) => () =>
    run('dev', `${context([c])}\n\nYou are the dev for component "${c}". Your brief:\n${briefs[c]}`, { phase: 'Build', schema: DEV, label: `build:${c}` })
      .then((r) => ({ component: c, report: r }))))
  for (const b of built.filter(Boolean)) reports[b.component] = b.report
  for (const c of components) if (!reports[c]) return stop('Build', `The dev for ${c} returned nothing.`, { reports })
  history.push({ phase: 'build', reports: { ...reports } })
  { const s = await guardTree('Build', 'verify:build'); if (s) return s }

  // ---- Cross-check -----------------------------------------------------------
  const pairs = (plan.contracts || []).filter((k) => k.between.length === 2 && k.between.every((n) => components.includes(n)))
  if (pairs.length && !skip.has('crosscheck')) {
    phase('Cross-check')
    const checks = (await parallel(pairs.flatMap((k) => {
      const [a, b] = k.between
      return [[a, b], [b, a]].map(([me, other]) => () =>
        run('dev',
          `${context([me, other])}\n\nYou are the dev for "${me}". The "${other}" dev reports:\n${show(reports[other])}\n\n` +
          `Verify the "${other}" side of the working tree against the contract between you: paths, methods, request and response shapes, status codes, error details, messages. ` +
          `Read the code, not the report. Do not edit anything. Report every mismatch with file, line, summary and the failure it causes.`,
          { phase: 'Cross-check', schema: CROSSCHECK, label: `xcheck:${me}→${other}` })
          .then((r) => (r ? r.mismatches.map((m) => ({ ...m, severity: 'medium', found_by: `${me}-dev` })) : [])))
    }))).filter(Boolean).flat()
    log(`cross-check: ${checks.length} contract mismatch(es)`)
    if (checks.length) await routeFixes(checks, 'The other side\'s dev found these contract mismatches on your side', 'Cross-check', 'xfix')
  }

  // ---- Challenge -------------------------------------------------------------
  if (!skip.has('challenge')) {
    phase('Challenge')
    await parallel(components.map((c) => async () => {
      let round = 1
      let result = await run('challenger',
        `${context([c])}\n\nYou challenge the dev of component "${c}". The dev's brief:\n${briefs[c]}\n\nThe dev's report:\n${show(reports[c])}\n\n` +
        `Round 1: challenge this component's side of the working tree (git diff ${base}, git status, read the code).`,
        { phase: 'Challenge', schema: CHALLENGE, label: `challenge:${c} r1` })
      while (result && result.challenges.length && round <= maxRounds) {
        log(`${c}: ${result.challenges.length} challenge(s) in round ${round}`)
        const demands = fixable(result.challenges, (ch) => ({ line: ch.line, severity: ch.severity, summary: ch.summary, failure_scenario: ch.why_it_matters, suggested_fix: ch.demand, lens: `${c}-challenge` }))
        if (!demands.length) break
        const answered = await devFix(c, fixPrompt(c, demands, 'Your challenger raised these'), `answer:${c} r${round}`, 'Challenge')
        if (!answered) break
        if (round === maxRounds) {
          for (const r of answered.rebuttals || []) escalated.push({ file: 'rebuttal', severity: 'medium', summary: r, failure_scenario: `Dev rebuttal not re-examined by the challenger (rounds exhausted): ${r}`, lens: `${c}-challenge` })
          break
        }
        round += 1
        result = await run('challenger',
          `${context([c])}\n\nYour previous challenges:\n${show(result.challenges)}\n\nThe dev's response:\n${show(answered)}\n\n` +
          `Round ${round}: re-examine the working tree. Accept settled challenges, escalate rejected rebuttals, and only raise new challenges the fix created.`,
          { phase: 'Challenge', schema: CHALLENGE, label: `challenge:${c} r${round}` })
        if (result) for (const e of result.escalations || []) escalated.push({ file: e.file || 'rebuttal', line: e.line, severity: 'medium', summary: e.summary, failure_scenario: `${e.why_rejected} (dev rebuttal: ${e.rebuttal})`, lens: `${c}-challenge` })
      }
    }))
    log(`challenge phase done: ${escalated.length} escalation(s) carried into review`)
    history.push({ phase: 'challenge', reports: { ...reports }, escalations: [...escalated] })
    { const s = await guardTree('Challenge', 'verify:challenge'); if (s) return s }
  }
  if (stage === 'build') {
    log(`build stage done; ${agentCount.n} agent(s)`)
    return stageDone('build')
  }
}

// =============================================================================
// Stage: review
// =============================================================================
if (runs('review')) {
  // The reviewers of this launch. `key` names one as the finder of a finding, `piece` names it in
  // labels, `stack` tells a stack lens which pack to load. A specialist has no role file, so the
  // prompts below state each mode in full.
  const reviewers = [
    ...lensRoles.map((l) => {
      const key = l.stack || l.role.replace('reviewer-', '')
      return {
        key, piece: l.stack ? `stack:${l.stack}` : key, coldEnd: '',
        stack: l.stack ? `Your lens is the ${l.stack} stack: load conclave:stack-${l.stack} with the Skill tool first and apply its review checklist. ` : '',
        call: (prompt, opts) => run(l.role, prompt, opts),
      }
    }),
    ...adhocReviewers.map((spec) => ({
      key: spec.name, piece: spec.name, stack: '',
      coldEnd: '\n\nReport findings only with a concrete failure scenario; an empty list is valid.',
      call: (prompt, opts) => runAdhoc(spec, prompt, opts),
    })),
  ]
  const finderOf = (f) => reviewers.find((r) => r.key === f.finder)

  const reviewContext = (r) => `${context(components)}\n\n${specText()}${r.stack}`
  const findingFields = '`file`, `line`, `severity` (`high`, `medium` or `low`), `summary`, `failure_scenario` and, when you have one, `suggested_fix`'
  const coldPrompt = (r) =>
    `${reviewContext(r)}Review the uncommitted working-tree changes: run \`git diff ${base}\` and \`git status\`, and read the untracked files git status lists, every file of an untracked directory included.${r.coldEnd}`
  const secondPrompt = (r, cold) =>
    `${reviewContext(r)}SECOND LOOK (re-read mode). Your first read of the uncommitted working-tree changes was made without the dev reports. It gave these findings, which are kept as they are:\n${show(cold)}\n\n${allReports()}\n\n` +
    `Now read the reports against the code (\`git diff ${base}\`, \`git status\`). A report is a claim, never evidence. Add a finding only for what a report reveals and the code confirms: a requirement dropped, a deviation that breaks something, a listed change the diff does not hold. ` +
    `Nothing above can be withdrawn or changed by this answer; do not repeat it. Do not edit files.\n\n` +
    `Return \`findings\`: only the ones you add, each with ${findingFields}; an empty list is valid. ` +
    `Return \`verdict\`: \`approve\` when nothing you found, above or now, needs a change; \`changes\` otherwise.`
  const closePrompt = (r, handed, answers) => {
    const owned = handed.map((f) => ({ ...f, owner: ownerOf(f.file) }))
    const owners = uniq(owned.map((f) => f.owner))
    return `${reviewContext(r)}CLOSE YOUR FINDINGS (re-read mode). You raised these findings on the uncommitted working-tree changes, a refuter confirmed them, and their owners have answered:\n${show(owned)}\n\n` +
      `Owners' answers to this fix round:\n${show(Object.fromEntries(owners.map((o) => [o, answers[o] || null])))}\n\n` +
      `Read the code at each location now (\`git diff ${base}\`); an answer is a claim, and null means the owner returned nothing. This is not a new review of the whole change. Do not edit files.\n\n` +
      `Return \`closed\`: exactly one entry per finding above, with its \`id\`, an \`outcome\` and a \`reason\`:\n` +
      `- \`fixed\`: the failure scenario is no longer reachable, those under also_reported included, and the fix is complete and not a shortcut (no suppression, no weakened test, no swallowed error).\n` +
      `- \`not_fixed\`: anything less, or a rebuttal the code does not bear out. The owner reads your reason: say what is still missing.\n` +
      `- \`withdrawn\`: only when the owner rebutted the finding and the code shows the rebuttal is right for every scenario, those under also_reported included. Say what convinced you.\n` +
      `A finding with also_reported holds several scenarios and your one outcome settles them all. When one of them still stands, answer \`not_fixed\` and name it, even if the owner is right about the others. When the owner is right about some and the fix removed the rest, answer \`fixed\`.\n` +
      `Return \`findings\`: only defects the fix created, each with ${findingFields}; an empty list is valid. ` +
      `Return \`verdict\`: \`approve\` when every finding above is fixed or withdrawn and you add none; \`changes\` otherwise.`
  }
  const refutePrompt = (f) =>
    `A reviewer (${f.lens} lens) reported this finding on the uncommitted working-tree changes:\n${show(f)}\n\n${context(components)}\n\n${specText()}` +
    `Try to refute it. Read the code at that location and the callers. The finding stands only if the failure scenario is reachable in practice through this change. ` +
    `Set refuted=true if it cannot happen, is already handled, or is outside what the task changed. Default to refuted=true if unsure. Do not edit files.`
  const recheckPrompt = (f) =>
    `This finding was confirmed by review and the owning role reports it fixed:\n${show(f)}\n\nCurrent reports:\n${allReports()}\n\n${context(components)}\n\n` +
    `Read the code at that location now (git diff ${base}). Set fixed=true only if the failure scenario is no longer reachable and the fix is complete and not a shortcut (no suppression, no weakened test, no swallowed error). Do not edit files.`

  // A relaunch continues from the findings left open: they are judged again in round 1,
  // without the verdict, the id and the outcome of the launch that left them open. They keep
  // their finder, which closes them.
  const without = (f, keys) => Object.fromEntries(Object.entries(f).filter(([k]) => !keys.has(k)))
  const CLOSE_KEYS = new Set(['outcome', 'close_reason'])
  const VERDICT_KEYS = new Set(['refuted', 'verdict_reason', 'fixed', 'recheck_reason', 'id', ...CLOSE_KEYS])
  const reopen = (f) => without(f, VERDICT_KEYS)
  const reopened = lastConfirmed.map(reopen)
  if (reopened.length) log(`review: ${reopened.length} finding(s) left open by the last launch are judged again`)
  // When the last launch left open only findings the user has now answered, the code already
  // came out clean, and another round would raise the same text again. closedNow is empty after
  // a review that ended open, so a lens that gave no verdict is always asked again.
  reviewClean = !runs('build') && closedNow.length > 0 && !reopened.length && !escalated.length
  if (!reviewClean) reviewVerdict = null
  lastConfirmed = []
  // A measured change to a file of the project's constitution is not judged: it stays in
  // `escalated` for the user.
  const waiting = [...escalated.map(reopen), ...reopened]
  const carried = waiting.filter((f) => !f.out_of_scope)
  escalated.splice(0, escalated.length, ...waiting.filter((f) => f.out_of_scope))

  // ---- The review exchange ---------------------------------------------------
  // Keys a finding gains on its way: `finder` (the reviewer that wrote it; the leading copy's in a
  // merged finding), `id` (F1, F2, ... once it is confirmed and an agent may fix it), then from
  // the finder's closing call `outcome` and `close_reason`. A finding with no finder in this
  // launch is re-checked by a refuter instead, which sets `fixed` and `recheck_reason`.
  // No verdict: a reviewer that returns nothing, leaves a finding it was handed without an
  // outcome, or asks for changes and lists none has stated no verdict. The stage then stops and
  // names it, before any further refuter or fix; its silence is never read as an empty list.
  const stated = (answer) => Boolean(answer) && ['approve', 'changes'].includes(answer.verdict) && Array.isArray(answer.findings)
  const listed = (answer) => (answer && Array.isArray(answer.findings) ? answer.findings : [])
  const stamp = (r, findings) => findings.map((f) => ({ ...reopen(f), lens: r.key, finder: r.key }))

  const startRound = (round) => ({
    round, entry: null, lenses: {},
    counts: { raised_cold: 0, raised_with_reports: 0, raised_at_close: 0, refuted: 0, confirmed: 0, fixed: 0, withdrawn: 0, open: 0, held: 0 },
  })
  // Two reviewers may share a key (a specialist named like a lens): a missing verdict then stays.
  const keepVerdict = (current, r, verdict) => { if (current.lenses[r.key] !== null) current.lenses[r.key] = verdict }
  const turnedDown = (f) => ({ file: f.file, line: f.line, severity: f.severity, lens: f.lens, summary: cut(summariesOf(f).join('; ')) })
  // Adds records to the one `review r<n>` entry of the round, as a new object in its place.
  const recordTurnedDown = (current, key, records) => {
    if (!records.length) return
    const before = current.entry || { phase: `review r${current.round}` }
    const after = { ...before, [key]: [...(before[key] || []), ...records] }
    if (current.entry) history[history.indexOf(current.entry)] = after
    else history.push(after)
    current.entry = after
  }
  const endRound = ({ round, lenses: verdicts, counts }, open) => {
    const converged = !open.length && Object.values(verdicts).every((v) => v !== null)
    reviewVerdict = {
      round, verdict: converged ? 'converged' : 'open', lenses: verdicts,
      counts: { ...counts, open: open.length, held: escalated.length },
      open: open.map((f) => ({ id: f.id, file: f.file, line: f.line, severity: f.severity, lens: f.lens, summary: f.summary })),
    }
    history.push({ phase: `verdict r${round}`, ...reviewVerdict })
    reviewClean = converged
    lastConfirmed = open
    log(`review round ${round}: ${reviewVerdict.verdict}, ${open.length} finding(s) open`)
  }
  const stopWithoutVerdict = (current, silent, open) => {
    endRound(current, open)
    lastConfirmed = [...open, ...mergeFindings(escalated.splice(0))]
    return stop('Review', `The review has no verdict from ${silent.map((s) => `${s.lens} (${s.reason})`).join(', ')}. Decide: run the review again, a narrower task, or making that change by hand without Conclave.`, { no_verdict: silent, unresolved_findings: lastConfirmed })
  }

  // Refuters judge each finding. Returns the confirmed ones an agent may fix, each with an id.
  let lastId = 0
  const judge = async (current, fresh) => {
    const judged = (await parallel(fresh.map((f) => async () => {
      const votes = f.severity === 'high' ? votesHigh : 1
      const verdicts = (await parallel(Array.from({ length: votes }, (_, i) => () =>
        run('refuter', refutePrompt(f), { phase: 'Verify', schema: VERDICT, label: `verify:${(f.file || '').split('/').pop()}${votes > 1 ? ` v${i + 1}` : ''}`, ...(votes > 1 && tier >= 3 && i === 0 ? { model: modelFor('pm') } : {}) })))).filter(Boolean)
      const refutedCount = verdicts.filter((v) => v.refuted).length
      const refuted = verdicts.length ? refutedCount * 2 > verdicts.length || (votes === 1 && refutedCount === 1) : true
      return { ...f, refuted, verdict_reason: verdicts.map((v) => v.reason).join(' | ') || 'refuter failed' }
    }))).filter(Boolean)
    const confirmed = judged.filter((f) => !f.refuted)
    const refuted = judged.filter((f) => f.refuted)
    current.counts.confirmed += confirmed.length
    current.counts.refuted += refuted.length
    recordTurnedDown(current, 'refuted', refuted.map((f) => ({ ...turnedDown(f), verdict_reason: cut(f.verdict_reason) })))
    log(`review round ${current.round}: ${confirmed.length}/${fresh.length} finding(s) survived refutation`)
    return fixable(confirmed).map((f) => ({ ...f, id: `F${++lastId}` }))
  }

  // Round 1: each reviewer's cold read, then its second look. The answers are kept as they come,
  // so a second look that fails loses none of the cold findings.
  const readAll = async () => {
    const reads = reviewers.map((reviewer) => ({ reviewer, cold: null, second: null }))
    await parallel(reads.map((read) => async () => {
      const r = read.reviewer
      const answer = await r.call(coldPrompt(r), { phase: 'Review', schema: FINDINGS, label: `review:${r.piece} r1` })
      if (!answer || !Array.isArray(answer.findings)) return
      read.cold = answer.findings
      read.second = await r.call(secondPrompt(r, read.cold), { phase: 'Review', schema: REREAD, label: `reread:${r.piece} r1` })
    }))
    return reads
  }
  const missingFromRead = ({ cold, second }) => {
    if (!cold) return { step: 'cold', reason: 'returned nothing from the cold read' }
    if (!stated(second)) return { step: 'second-look', reason: 'returned no verdict from the second look' }
    if (second.verdict === 'changes' && !cold.length && !second.findings.length) return { step: 'second-look', reason: 'asked for changes and listed no finding' }
    return null
  }

  // What one closing answer does to the findings handed to that reviewer. Only the first valid
  // entry per handed id counts. An answer that asks for changes while it settles everything
  // contradicts itself, so none of it is applied.
  const readClose = (r, handed, answer) => {
    const outcomes = new Map()
    for (const entry of stated(answer) && Array.isArray(answer.closed) ? answer.closed : []) {
      if (!handed.some((f) => f.id === entry.id) || !['fixed', 'not_fixed', 'withdrawn'].includes(entry.outcome)) log(`close:${r.piece}: an entry with an id or an outcome this call did not offer is ignored`)
      else if (!outcomes.has(entry.id)) outcomes.set(entry.id, entry)
    }
    const added = listed(answer)
    const left = handed.filter((f) => !outcomes.has(f.id)).length
    let reason = null
    if (!stated(answer)) reason = 'returned no verdict from the closing call'
    else if (left) reason = `left ${left} finding(s) without an outcome`
    else if (answer.verdict === 'changes' && !added.length && ![...outcomes.values()].some((e) => e.outcome === 'not_fixed')) {
      reason = 'asked for changes and listed no finding'
      outcomes.clear()
    }
    const findings = handed.map((f) => {
      const entry = outcomes.get(f.id)
      return entry ? { ...f, outcome: entry.outcome, close_reason: entry.reason || 'no reason given' } : without(f, CLOSE_KEYS)
    })
    return { verdict: reason ? null : answer.verdict, reason, added: stamp(r, added), findings }
  }
  // After a fix: each finder closes its own findings, and a refuter re-checks each finding with
  // no finder in this launch. An agent that failed is null here and never counts as settled.
  const closeAll = async (round, open, answers) => {
    const closers = reviewers.map((reviewer) => ({ reviewer, handed: open.filter((f) => finderOf(f) === reviewer) })).filter((c) => c.handed.length)
    const orphans = open.filter((f) => !finderOf(f))
    const replies = await parallel([
      ...closers.map(({ reviewer: r, handed }) => () => r.call(closePrompt(r, handed, answers), { phase: 'Verify', schema: REREAD, label: `close:${r.piece} r${round}` })),
      ...orphans.map((f) => () => run('refuter', recheckPrompt(f), { phase: 'Verify', schema: RECHECK, label: `recheck:${(f.file || '').split('/').pop()}` })),
    ])
    return {
      closed: closers.map(({ reviewer, handed }, i) => ({ reviewer, ...readClose(reviewer, handed, replies[i]) })),
      rechecked: orphans.map((f, i) => {
        const v = replies[closers.length + i]
        return { ...f, fixed: v ? v.fixed : false, recheck_reason: v ? v.reason : 'recheck failed' }
      }),
    }
  }

  let open = []
  for (let round = 1; round <= maxRounds && !reviewClean; round++) {
    const current = startRound(round)
    if (round === 1) {
      phase('Review')
      const reads = await readAll()
      const silent = []
      for (const read of reads) {
        const missing = missingFromRead(read)
        if (missing) silent.push({ lens: read.reviewer.key, ...missing })
        keepVerdict(current, read.reviewer, missing ? null : read.second.verdict)
        current.counts.raised_cold += (read.cold || []).length
        current.counts.raised_with_reports += listed(read.second).length
      }
      const raw = reads.flatMap((read) => stamp(read.reviewer, [...(read.cold || []), ...listed(read.second)]))
      const fresh = mergeFindings([...carried, ...raw])
      log(`review round 1: ${raw.length} finding(s), ${fresh.length} after merging with the carried findings`)
      if (silent.length) return stopWithoutVerdict(current, silent, fresh)
      if (fresh.length) {
        phase('Verify')
        open = await judge(current, fresh)
      }
    }
    if (open.length) {
      lastConfirmed = open
      phase('Fix')
      const what = round === 1
        ? 'Independent review confirmed these findings'
        : 'These findings are still open after the reviewers read the last fix again (the reason is under close_reason or recheck_reason), or are new ones that fix created'
      const answers = await routeFixes(open, what, 'Fix', `fix r${round}`)
      history.push({ phase: `fix r${round}`, reports: { ...reports }, findings: open })
      { const s = await guardTree('Fix', `verify:fix r${round}`); if (s) return s }

      phase('Verify')
      const { closed, rechecked } = await closeAll(round, open, answers)
      for (const c of closed) keepVerdict(current, c.reviewer, c.verdict)
      const settled = closed.flatMap((c) => c.findings)
      const withdrawn = settled.filter((f) => f.outcome === 'withdrawn')
      const added = closed.flatMap((c) => c.added)
      current.counts.raised_at_close = added.length
      current.counts.withdrawn = withdrawn.length
      current.counts.fixed = settled.filter((f) => f.outcome === 'fixed').length + rechecked.filter((f) => f.fixed).length
      recordTurnedDown(current, 'withdrawn', withdrawn.map((f) => ({ ...turnedDown(f), close_reason: cut(f.close_reason) })))
      const stillOpen = [...settled.filter((f) => f.outcome !== 'fixed' && f.outcome !== 'withdrawn'), ...rechecked.filter((f) => !f.fixed)]
      const fresh = mergeFindings(added)
      log(`review round ${round}: after the fix, ${current.counts.fixed} fixed, ${withdrawn.length} withdrawn, ${stillOpen.length} still open, ${fresh.length} new`)
      const silent = closed.filter((c) => c.reason).map((c) => ({ lens: c.reviewer.key, step: 'close', reason: c.reason }))
      if (silent.length) return stopWithoutVerdict(current, silent, [...stillOpen, ...fresh])
      open = [...stillOpen, ...(fresh.length ? await judge(current, fresh) : [])]
    }
    endRound(current, open)
  }
  if (!reviewClean) {
    lastConfirmed = [...lastConfirmed, ...mergeFindings(escalated.splice(0))]
    return stop('Review', 'Review rounds exhausted with confirmed findings still open. Decide: another round, a narrower task, or making that change by hand without Conclave.', { unresolved_findings: lastConfirmed })
  }
  { const s = askAmendments('Review'); if (s) return s }

  // ---- Probes (mutation) -----------------------------------------------------
  if (gates.mutation_probes && !skip.has('tests')) {
    const targets = contract.tests.length
      ? contract.tests.map((t) => ({ file: t.file, name: t.name }))
      : components.flatMap((c) => (reports[c].tests_added || []).map((n) => ({ file: '(see the dev report)', name: n })))
    if (!targets.length) log('mutation probes: no tests to probe')
    else {
      phase('Probes')
      const probePrompt = (list, extra) =>
        `${context(components)}\n\n${allReports()}\n\nMUTATION PROBES. Tests to probe:\n${list.map((t) => `  ${t.file}::${t.name}`).join('\n')}\n\n` +
        `For each test, apply ONE targeted sabotage to the implementation that should make that test fail (invert the guard, drop the rollback, skip the lock, return early), rebuild if needed, run the test, record whether it failed. Then restore the file exactly (git checkout -- for tracked files; a saved copy for untracked files) and prove it with sha256sum before == after. Work sequentially. ${extra || ''}` +
        `verdict "pass" if every probe failed its test and the tree is restored; "reject" with the reason otherwise; "escalate" if you believe a test itself is wrong.`
      probes = await run('test-auditor', probePrompt(targets), { phase: 'Probes', schema: PROBES, label: 'probes' })
      if (!probes) return stop('Probes', 'The test auditor returned nothing from the mutation probes; inspect git status before continuing.', {})
      if (!probes.tree_restored) return stop('Probes', 'The test auditor could not prove it restored the working tree after the mutation probes. Inspect git status and git diff before continuing.', { runs: probes.runs })
      if (probes.verdict === 'escalate') return stop('Probes', `The test auditor believes a test is wrong: ${probes.rejection}`, { probes: probes.probes })
      const survivors = probes.probes.filter((p) => !p.test_failed)
      if (probes.verdict === 'reject' || survivors.length) {
        log(`mutation probes: ${survivors.length} surviving probe(s); the test engineer repairs the tests`)
        const repair = await run('test-engineer',
          `${context(components)}\n\nREPAIR MODE. The implementation passed review and must not be modified. The test auditor found tests that passed while the implementation was sabotaged; strengthen each so the SAME sabotage makes it fail, keep its name, never weaken an assertion. Report every file touched.\n\n` +
          `Surviving probes:\n${survivors.map((p) => `- ${p.file}::${p.name} survived: ${p.mutation}`).join('\n') || '(none listed)'}\n\nAuditor's rejection: ${probes.rejection}`,
          { phase: 'Probes', schema: TESTS, label: 'probes:repair' })
        if (!repair) return stop('Probes', 'The test engineer returned nothing from the repair.', { survivors })
        const again = await run('test-auditor', probePrompt(survivors.map((p) => ({ file: p.file, name: p.name })), `Re-apply exactly these sabotages: ${survivors.map((p) => `${p.file}::${p.name}: ${p.mutation}`).join('; ')}. `), { phase: 'Probes', schema: PROBES, label: 'probes:again' })
        if (!again || !again.tree_restored) return stop('Probes', 'The test auditor could not prove it restored the working tree after the repair probes.', { runs: again ? again.runs : [] })
        if (again.verdict !== 'pass') return stop('Probes', `The test engineer could not repair the tests to the auditor's satisfaction: ${again.rejection}`, { probes: again.probes })
        probes = { ...probes, verdict: 'pass', probes: [...probes.probes.filter((p) => p.test_failed), ...again.probes], repaired_files: repair.test_files || [] }
        if (contract.checksums && (repair.test_files || []).length) {
          const sums = await freeze(uniq([...contract.files, ...repair.test_files]), 'Probes', 'probes:refreeze')
          if (!sums) return stop('Probes', 'Could not re-freeze the contract tests after the repair.', {})
          contract = { ...contract, files: uniq([...contract.files, ...repair.test_files]), checksums: sums }
        }
      }
    }
  }
  if (stage === 'review') {
    log(`review stage done; ${agentCount.n} agent(s)`)
    return stageDone('review')
  }
}

// =============================================================================
// Stage: finish
// =============================================================================
if (runs('finish')) {
  if (!reviewClean && stage === 'finish') return stop('finish', 'The review stage did not end clean; run it again before finishing.', { unresolved_findings: lastConfirmed })
  // ---- Tests (black-box) ---------------------------------------------------
  if (!skip.has('tests')) {
    phase('Tests')
    tests = await run('test-engineer',
      `${context(components)}\n\n${allReports()}\n\nBriefs:\n${show(briefs)}\n\n` +
      (contract.tests.length ? `Contract tests already exist and are frozen (do not edit them):\n${contractList()}\n\nCover what they do not: ` : '') +
      `Derive the case list from the task, the contracts and the expected failures BEFORE reading the implementation, then cover every gap. Compare against ${base}.`,
      { phase: 'Tests', schema: TESTS, label: 'test-engineer' })
    if (tests && tests.bugs.length) {
      log(`test engineer proved ${tests.bugs.length} bug(s); routing to the devs`)
      await routeFixes(tests.bugs.map((b) => ({ ...b, severity: 'high' })), 'The test engineer wrote tests that fail and believes these are defects. Make the tests pass by fixing the code; never weaken a test', 'Tests', 'bugfix')
      { const s = await guardTree('Tests', 'verify:tests'); if (s) return s }
    }
  }
  // Asked whether or not this launch proved a bug: a finding also waits here when the last launch
  // held it and then stopped on a modified frozen test, before it could ask.
  { const s = askAmendments('Tests'); if (s) return s }

  // ---- Docs ------------------------------------------------------------------
  let docCorrections = []
  if (!skip.has('docs') && ((profile.docs || {}).paths || []).length) {
    phase('Docs')
    docsTouched = true
    docs = await run('docs-writer', `Bring the documentation in line with this change. Docs you own: ${show(profile.docs)}.\n\n${context(components)}\n\n${allReports()}`, { phase: 'Docs', schema: DOCS, label: 'docs' })
    if (docs && docs.files_changed.length) {
      const audit = await run('docs-writer',
        `AUDIT MODE. Another writer updated these documentation files for the change in the working tree: ${docs.files_changed.join(' ')}. Docs block: ${show(profile.docs)}.\n\n${context(components)}\n\n` +
        `Read git diff ${base} for both the code and the documentation. Check every claim in the changed documentation and in the comments of the changed source files against the code, with file and line. Report concrete corrections only; an empty list is a valid answer. Do not edit anything.`,
        { phase: 'Docs', schema: DOC_AUDIT, label: 'docs:audit' })
      // An audit that returns nothing did not check the docs: say so, and go on to QA.
      if (!audit) {
        log('docs audit: the auditor returned nothing; the documentation is not audited')
        docs = { ...docs, audited: false }
      } else {
        docs = { ...docs, audited: true }
        docCorrections = audit.corrections.filter((c) => !constitutionFile(c.file))
      }
      if (docCorrections.length) {
        log(`docs audit: ${docCorrections.length} correction(s)`)
        const fixed = await run('docs-writer',
          `An auditor checked your documentation against the code and reports these corrections. Apply each one you can verify in the code; for any you believe is wrong, leave the text and say why under gaps. Docs you own: ${show(profile.docs)}.\n\n${context(components)}\n\n${docCorrections.map((c) => `- ${c.file}: "${c.quoted}" → ${c.true_statement} (evidence: ${c.evidence})`).join('\n')}`,
          { phase: 'Docs', schema: DOCS, label: 'docs:fix' })
        if (fixed) docs = { ...fixed, corrections_applied: docCorrections.length, audited: true }
      }
      const forUser = audit ? audit.corrections.filter((c) => constitutionFile(c.file)) : []
      if (forUser.length) docs = { ...docs, gaps: [...(docs.gaps || []), ...forUser.map((c) => `For the user, as no agent edits the project's constitution: ${c.file}: "${c.quoted}" → ${c.true_statement} (evidence: ${c.evidence})`)] }
    }
  }

  // ---- QA --------------------------------------------------------------------
  if (!skip.has('qa')) {
    phase('QA')
    const qaPrompt = () =>
      `Verify this change end to end. Base ref: ${base}. Gates: ${show(gates)}. Plugin bin dir with diff-coverage.sh, shortcut-audit.sh, scope-check.sh and freeze.sh: ${bin}.\n` +
      `Allowed paths for the scope gate: ${allowedPaths(components, extraAllowed()).map(shellWord).join(' ')}.\n` +
      (leadFiles.length ? `Of these, the lead changed ${leadFiles.join(' ')} itself; they are not a dev's edit outside the allowed paths.\n` : '') +
      (contract.checksums ? `Frozen checksums for the frozen gate (feed to freeze.sh verify on stdin):\n${contract.checksums}\n` : '') +
      `\n${context(components)}\n\n${allReports()}`
    // Holds for the user what a red QA reports on the project's constitution and returns the
    // rest of code_fixes_needed. QA words its report freely, so the verifier lists the changed
    // files again. QA's text is never the same twice: a file the user already answered for is
    // not asked again, and its red gate stays in the report.
    const holdFromQa = async (label) => {
      if (!projectConstitution.length) return qa.code_fixes_needed || []
      holdChanges(await verifyTree(components, extraAllowed(), 'QA', label), label)
      const own = []
      for (const text of qa.code_fixes_needed || []) {
        const written = constitutionFileIn(text)
        if (!written) { own.push(text); continue }
        const f = onDeclared({ file: written, severity: 'high', summary: text, failure_scenario: 'QA is red because of it.', lens: 'qa' })
        if (/out of scope/i.test(text) && f.file === constitutionFile(written)) holdChange(f.file, label)
        else if (answeredOn(f).length) log(`QA is red on ${f.file}, which the user already answered for; it stays in the QA report: ${text}`)
        else hold(f)
      }
      return own
    }
    qa = await run('qa', qaPrompt(), { phase: 'QA', schema: QA, label: 'qa' })
    if (qa && !qa.all_green) {
      const red = qa.suites.filter((s) => !s.passed)
      log(`QA red (${red.map((s) => s.name).join(', ') || 'gates'})`)
      const own = await holdFromQa('verify:qa')
      const items = [
        ...own.map((c) => ({ file: 'see detail', severity: 'high', summary: c, failure_scenario: c })),
        ...(qa.flaky || []).map((t) => ({ file: 'see detail', severity: 'medium', summary: `flaky: ${t}`, failure_scenario: `failed at least once in ${gates.flake_runs || 3} runs` })),
      ]
      // QA reports uncovered lines, audit hits and failing suites outside code_fixes_needed. The
      // repair is left out only when the whole report is about files the user decides on: the
      // text of a gate cannot be told green from red, so any text there is one for the devs.
      const withheld = escalated.length > 0 || own.length < (qa.code_fixes_needed || []).length
      const forDevs = items.length > 0 || present(qa.coverage) || present(qa.audit) || red.some((s) => !constitutionFileIn(s.detail || ''))
      const repair = forDevs || !withheld
      if (repair) {
        log('one repair round')
        const notYours = projectConstitution.length ? `\n\nOnly the user changes these files, whatever the report says of them: ${projectConstitution.map((s) => s.file).join(', ')}. When an item needs a change in one, leave it and say so under deviations.` : ''
        const report = `\n\nQA report:\n${show(projectConstitution.length ? { ...qa, code_fixes_needed: own } : qa)}${notYours}`
        await parallel(components.map((c) => () =>
          devFix(c, fixPrompt(c, items, `QA is red. Fix what is yours in component "${c}" (application code or a wrong test, never a weakened test); uncovered lines need tests`) + report, `qa-fix:${c}`, 'QA')))
      }
      { const s = askAmendments('QA'); if (s) return s }
      if (repair) {
        qa = await run('qa', qaPrompt(), { phase: 'QA', schema: QA, label: 'qa rerun' })
        if (qa && !qa.all_green) await holdFromQa('verify:qa rerun')
        { const s = askAmendments('QA'); if (s) return s }
      }
    }
  }
}

log(`agents used: ${agentCount.n} this stage, ${agentsBefore + agentCount.n} in total (${Object.entries(agentCount.byModel).map(([m, n]) => `${m}×${n}`).join(', ')})`)
const ready = Boolean(reviewClean && (skip.has('qa') || (qa && qa.all_green)))
const commitPlan = []
if (contract.files.length) commitPlan.push({ title: 'test: add contract tests (red before the implementation)', files: contract.files, rationale: 'the frozen contract; red at this commit' })
for (const c of components) for (const s of ((reports[c] || {}).commit_plan || [])) commitPlan.push({ ...s, component: c })
if (tests && (tests.tests_added || []).length) commitPlan.push({ title: 'test: black-box tests from the failure matrix', files: tests.test_files || [], rationale: 'test engineer additions' })
if (docs && docs.files_changed.length) commitPlan.push({ title: 'docs: align documentation with the change', files: docs.files_changed, rationale: docs.audited === false ? 'docs writer, not audited' : 'docs writer, audited' })
return {
  status: ready ? 'accepted' : 'not-ready',
  stage: stage === 'all' ? 'all' : 'finish', next_stage: null,
  task, tier, components,
  spec,
  plan: { summary: plan.summary, contracts: plan.contracts, expected_failures: plan.expected_failures, specialists: plan.specialists, risks: plan.risks, assumptions: plan.assumptions },
  design: duelResult,
  analysis,
  design_study: designStudy,
  contract: contract.tests.length ? { tests: contract.tests, files: contract.files } : null,
  review_clean: reviewClean,
  unresolved_findings: reviewClean ? [] : lastConfirmed,
  probes: probes && { verdict: probes.verdict, probes: probes.probes },
  tests, docs, qa, history,
  commit_plan: commitPlan,
  state: snapshot(), summary: summaryOf(),
  agents: agentsTotal(),
  ready_to_commit: ready,
}
