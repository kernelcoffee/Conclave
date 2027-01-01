// Control-flow tests for the workflow scripts, with a scripted fake agent().
//
//   node tests/workflows.test.mjs
//
// Each scenario runs a workflow script against a profile and an exec plan; the fake agent
// answers by label. The assertions check where the run ends (status, phase), which phases
// ran, and which roles were spawned. No model is called.
import fs from 'node:fs'
import path from 'node:path'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const wf = (name) => path.join(root, 'plugins/conclave/workflows', `${name}.js`)
const template = JSON.parse(fs.readFileSync(path.join(root, 'plugins/conclave/templates/conclave.json'), 'utf8'))
const profileWith = (gates) => ({ ...template, gates: { ...template.gates, ...gates } })

// Loads a workflow script as an async function of the workflow globals. `meta` must be a
// literal, and top-level `return` is allowed by the runtime, so the body is wrapped.
// `edit` builds a variant of the script from its source text.
function load(file, edit = (src) => src) {
  const src = edit(fs.readFileSync(file, 'utf8'))
  if (!/^export const meta = \{/m.test(src)) throw new Error(`${file}: must start with export const meta`)
  const body = src.replace(/^export const meta/m, 'const meta')
  // eslint-disable-next-line no-new-func
  return new Function('args', 'agent', 'parallel', 'pipeline', 'phase', 'log', 'budget', `return (async () => {\n${body}\n})()`)
}

// A verifier that runs scope-check.sh as bin/scope-check.sh would: the allowed paths are the
// quoted arguments of the command in the prompt, `changed` is what git would list.
function scopeCheck(prompt, changed) {
  const line = prompt.split('\n').find((x) => x.includes('scope-check.sh')) || ''
  const allowed = [...line.matchAll(/'([^']*)'/g)].map((m) => m[1])
  // glob_to_re of the script, character by character.
  const globRe = (g) => {
    let re = ''
    for (let i = 0; i < g.length; i++) {
      if (g.startsWith('**/', i)) { re += '(.*/)?'; i += 2 }
      else if (g.startsWith('**', i)) { re += '.*'; i += 1 }
      else if (g[i] === '*') re += '[^/]*'
      else if (g[i] === '?') re += '[^/]'
      else re += /[.+^$()|[\]{}\\]/.test(g[i]) ? `\\${g[i]}` : g[i]
    }
    return new RegExp(`^${re}$`)
  }
  const inScope = (f) => allowed.some((p) => p.endsWith('/') ? f.startsWith(p) : /[*?]/.test(p) ? globRe(p).test(f) : f === p)
  const out = changed.filter((f) => !inScope(f))
  return { runs: [{ command: line, exit_code: out.length ? 1 : 0, output_tail: out.map((f) => `out of scope: ${f}`).join('\n') }], all_passed: !out.length }
}

// The text of a script between two of its comment lines, the first one included.
const regionOf = (script, from, to) => {
  const src = fs.readFileSync(wf(script), 'utf8')
  const start = src.indexOf(from)
  const end = src.indexOf(to)
  if (start < 0 || end < start) throw new Error(`${script}: no text between "${from}" and "${to}"`)
  return src.slice(start, end)
}
const constitutionOf = (script) => new Function(`${regionOf(script, '// ---- constitution (generated', '// ---- end of the constitution ----')}\nreturn CONSTITUTION`)()
// The coverage invariant: a call names a Conclave role, or tells the agent to read a role
// file (both carry the constitution rule), or carries the constant itself. Returns the labels
// of the calls that do none of these.
const ROLES = new Set(fs.readdirSync(path.join(root, 'plugins/conclave/agents')).filter((f) => f.endsWith('.md')).map((f) => f.slice(0, -3)))
const fallbackRole = (prompt) => (/^First read the file [^\n]*?\/agents\/([a-z-]+)\.md and act exactly as the agent it describes/.exec(prompt) || [])[1]
const withoutConstitution = (calls, constant) => calls
  .filter((c) => !(c.agentType && c.agentType.startsWith('conclave:') && ROLES.has(c.type)) && !ROLES.has(fallbackRole(c.prompt)) && !c.prompt.includes(constant))
  .map((c) => c.label)

const SPECIALISTS = [{ name: 'tz', role: 'consultant', brief: 'You know time zones.' }, { name: 'sql', role: 'reviewer', brief: 'You know query plans.' }]

// The ids a closing prompt hands over.
const handedIds = (prompt) => [...prompt.matchAll(/"id": "(F\d+)"/g)].map((m) => m[1])
// A closing answer that gives every handed finding the same outcome.
const closing = (outcome, reason = `${outcome} reason`, over = {}) => (prompt) => ({ verdict: outcome === 'not_fixed' ? 'changes' : 'approve', findings: [], closed: handedIds(prompt).map((id) => ({ id, outcome, reason })), ...over })

// The fake agent: answers each call by its label, with knobs per scenario. `sc.answers` comes
// first: a table of label to answer (null for an agent that returns nothing), or to a function of
// the prompt.
function fakeAgent(sc, calls) {
  const st = { chal: {}, probes: 0, qa: 0, cold: {} }
  return async (prompt, opts = {}) => {
    calls.push({ label: opts.label || '', agentType: opts.agentType, type: (opts.agentType || 'plain').replace('conclave:', ''), model: opts.model || 'inherit', effort: opts.effort, phase: opts.phase, schema: opts.schema, prompt })
    const l = opts.label || ''
    const comps = (sc.exec && sc.exec.components) || ['backend']
    if (!opts.schema) return 'guidance'
    if (sc.answers && l in sc.answers) return typeof sc.answers[l] === 'function' ? sc.answers[l](prompt) : sc.answers[l]
    if (l === 'profile') return { profile: sc.loadedProfile || template }
    if (l === 'analysis') return sc.noAnalysis ? null : { request: 'do x', current_state: sc.analysisState || 'read today: a.js calls b.js', constraints: ['c1 (docs/x.md)'], unknowns: [], components: comps, ...(sc.analysisDiagram ? { diagrams: [{ title: 'today flow', kind: 'flowchart', mermaid: 'flowchart LR\n  A["a.js"] --> B["b.js"]' }] } : {}) }
    if (l === 'design-study') return { problems: ['p'], proposed_model: 'model M', alternatives: [{ name: 'A', summary: 's', pros: ['x'], cons: ['y'] }], decisions: sc.designDecides && !(sc.exec && sc.exec.proceed) ? [{ question: 'storage?', options: [{ label: 'sqlite', consequence: 'c1' }, { label: 'files', consequence: 'c2' }], recommendation: 'sqlite' }] : [], migration: 'none', risks: [] }
    if (l === 'pm') return { summary: 's', goals: ['g'], acceptance: ['a'], components: comps, security_sensitive: false, needs_decision: sc.pmDecides ? [{ question: 'q', options: ['a', 'b'], recommendation: 'a' }] : [], assumptions: [] }
    if (l === 'architect') return { summary: 'p', components: comps, briefs: comps.map((c) => ({ component: c, brief: `brief ${c}` })), contracts: comps.length > 1 ? [{ between: ['backend', 'frontend'], text: 'GET /x' }] : [], expected_failures: ['a | b | c'], specialists: sc.specialists ? SPECIALISTS : [], dev_specialities: ['data', 'concurrency'], needs_decision: sc.archDecides && !(sc.exec && sc.exec.proceed) ? [{ question: 'which index?', options: ['a', 'b'], recommendation: 'a' }] : [], security_sensitive: false, touches_infra: false }
    if (l.startsWith('design:') && l !== 'design:judge') return { approach: 'a', steps: ['s'], files: ['f'], risks: [], expected_tests: [], unsure: [] }
    if (l.startsWith('critique:')) return { verdict: sc.undecidable ? 'adopt_mine' : (l.endsWith('A') ? 'adopt_mine' : 'adopt_theirs'), objections: [], plan: 'plan A' }
    if (l === 'design:judge') return { winner: sc.undecidable ? 'undecidable' : 'A', plan: 'p', reasoning: 'r', decision_needed: 'which storage?' }
    if (l.startsWith('contract:try')) return { cases: ['c'], tests_added: ['t1'], test_files: ['backend/tests/test_c.py'], contract_tests: [{ file: 'backend/tests/test_c.py', name: 't1', criterion: 'a', behaviour: 'failure', expected_failure: 'assert 400' }], could_not_reproduce: false, bugs: [], untestable: [], checks_passed: false }
    if (l.startsWith('contract:audit')) return { valid: true, per_test: [{ file: 'backend/tests/test_c.py', name: 't1', fails_as_declared: true, actual_failure: 'assert 400', can_fail: true, note: '' }], other_tests_pass: true, runs: [] }
    if (l === 'contract:freeze' || l === 'probes:refreeze') return { runs: [{ command: 'freeze', exit_code: 0, output_tail: 'abc  backend/tests/test_c.py' }], all_passed: true }
    if (sc.changed && opts.agentType === 'conclave:verifier') return scopeCheck(prompt, sc.changed)
    if (l.startsWith('verify:') && /verify:(build|challenge|fix|tests|qa)/.test(l)) {
      const scopeFail = sc.scopeFails && l === 'verify:build'
      const frozenFail = Boolean(sc.frozenFails) && l === (sc.frozenFails === true ? 'verify:build' : sc.frozenFails)
      return { runs: [{ command: 'scope', exit_code: scopeFail ? 1 : 0, output_tail: scopeFail ? 'out of scope: docs/x.md\nout of scope: frontend/y.ts' : '' }, { command: 'frozen', exit_code: frozenFail ? 1 : 0, output_tail: '' }], all_passed: !scopeFail && !frozenFail }
    }
    if (l.startsWith('xcheck')) return { mismatches: [] }
    if (l.startsWith('challenge')) { const c = l.split(' ')[0]; st.chal[c] = (st.chal[c] || 0) + 1; return st.chal[c] === 1 ? { challenges: sc.challenges || [{ file: 'backend/x.py', severity: 'high', summary: 'c1', why_it_matters: 'w', demand: 'd' }] } : { challenges: [], escalations: [] } }
    if (l.startsWith('review:')) {
      const findings = sc.reviews ? sc.reviews(l) : l.includes('correctness') && (l.endsWith('r1') || !/ r\d$/.test(l)) && !sc.cleanReview ? [{ file: 'backend/x.py', line: 1, severity: 'high', summary: 'bug', failure_scenario: 'f' }] : []
      st.cold[l.slice('review:'.length)] = findings.length
      return { findings }
    }
    if (l.startsWith('reread:')) return { verdict: st.cold[l.slice('reread:'.length)] ? 'changes' : 'approve', findings: [] }
    if (l.startsWith('close:')) return closing(sc.notFixed ? 'not_fixed' : 'fixed')(prompt)
    if (l.startsWith('verify')) return { refuted: Boolean(sc.refuteAll) || Boolean(sc.refutes && prompt.includes(sc.refutes)), reason: 'r' }
    if (l.startsWith('recheck')) return { fixed: !sc.notFixed, reason: 'ok' }
    if (l === 'probes' || l === 'probes:again') {
      st.probes++
      if (sc.probeEscalate) return { probes: [], tree_restored: true, verdict: 'escalate', rejection: 'test t1 is wrong', runs: [] }
      return { probes: [{ file: 'backend/tests/test_c.py', name: 't1', mutation: 'invert guard', test_failed: st.probes > 1 }], tree_restored: true, verdict: st.probes > 1 ? 'pass' : 'reject', rejection: st.probes > 1 ? '' : 'survived', runs: [] }
    }
    if (l === 'probes:repair') return { cases: [], tests_added: ['t1'], test_files: ['backend/tests/test_c.py'], bugs: [], checks_passed: true }
    if (l === 'test-engineer') return { cases: ['c'], tests_added: ['t2'], test_files: ['backend/tests/test_d.py'], bugs: Array.isArray(sc.teBugs) ? sc.teBugs : sc.teBugs ? [{ file: 'backend/x.py', line: 3, summary: 'te bug', failure_scenario: 'f' }] : [], untestable: [], checks_passed: true }
    if (l === 'docs') return { summary: 'd', files_changed: ['docs/a.md'] }
    if (l === 'docs:audit' && sc.auditNothing) return null
    if (l === 'docs:audit' && sc.auditEmpty) return { corrections: [] }
    if (l === 'docs:audit') return { corrections: [{ file: 'docs/a.md', quoted: 'x', true_statement: 'y', evidence: 'z' }] }
    if (l === 'docs:fix' || l.endsWith(':docs')) return { summary: 'fixed', files_changed: ['docs/a.md'] }
    if (sc.qa && (l === 'qa' || l === 'qa rerun')) return sc.qa(prompt, l)
    if (l.startsWith('qa')) { st.qa++; return { all_green: !(sc.qaRed && st.qa === 1), suites: [{ name: 'tests', passed: !(sc.qaRed && st.qa === 1) }], code_fixes_needed: sc.qaRed && st.qa === 1 ? ['fix y'] : [] } }
    return { summary: 'dev', files_changed: ['backend/x.py'], checks_passed: true, rebuttals: [], commit_plan: [{ title: 'feat(backend): x', files: ['backend/x.py'], rationale: 'r' }] }
  }
}

async function runScenario(file, sc) {
  const calls = []
  const phases = []
  const parallel = async (thunks) => Promise.all(thunks.map(async (f) => { try { return await f() } catch (e) { return null } }))
  let result
  let error = null
  try {
    result = await load(file, sc.edit)(sc.rawArgs !== undefined ? sc.rawArgs : { profile: sc.profile, exec: sc.exec }, fakeAgent(sc, calls), parallel, async () => [], (t) => phases.push(t), () => {}, { total: null })
  } catch (e) { error = e }
  // Every scenario, a launch that throws included: no agent runs without the constitution rule.
  const bare = withoutConstitution(calls, constitutionOf(path.basename(file, '.js')))
  if (bare.length) throw new Error(`agent call(s) without the constitution: ${bare.join(', ')}`)
  if (error) throw Object.assign(error, { calls })
  return { result, calls, phases: [...new Set(phases)], types: calls.map((c) => c.type), labels: calls.map((c) => c.label) }
}
const promptOf = (r, label) => (r.calls.find((c) => c.label === label) || {}).prompt || ''
const schemaOf = (r, label) => (r.calls.find((c) => c.label === label) || {}).schema

const T2 = { tier: 2, task: 'small', brief: 'Goal', components: ['backend'], rounds: 1, lenses: ['correctness', 'security', 'stack'], skip: ['pm', 'architect', 'consult', 'crosscheck', 'docs'], plugin_root: '/plug' }
const T3 = { tier: 3, task: 'feature', components: ['backend', 'frontend'], rounds: 2, lenses: ['correctness', 'security', 'stack', 'conventions', 'ux'], refute_votes_high: 3, plugin_root: '/plug' }
// An analysis as the lead passes it back in state after the checkpoint.
const A = { request: 'do x', current_state: 'today: a.js calls b.js', constraints: ['c1 (docs/x.md)'], unknowns: [] }
const PT = { task: 'x', components: ['backend'], plugin_root: '/plug' }
// A state as the build stage leaves it, for launching the review stage directly.
const reviewState = (components, extra) => ({
  components, plan: { summary: 'x', components, contracts: [], expected_failures: [], specialists: [] },
  briefs: Object.fromEntries(components.map((c) => [c, 'b'])),
  reports: Object.fromEntries(components.map((c) => [c, { summary: 'dev', files_changed: [], checks_passed: true }])),
  reviewClean: false, ...extra,
})
// Findings a review launch left open, with the verdict and recheck fields of that launch.
const OPEN = [
  { file: 'backend/a.py', line: 4, severity: 'medium', summary: 'open one', failure_scenario: 'f1', lens: 'correctness', refuted: false, verdict_reason: 'OLD-VERDICT-1', fixed: false, recheck_reason: 'OLD-RECHECK-1' },
  { file: 'backend/b.py', line: 9, severity: 'low', summary: 'open two', failure_scenario: 'f2', lens: 'security', refuted: false, verdict_reason: 'OLD-VERDICT-2', fixed: false, recheck_reason: 'OLD-RECHECK-2' },
]
// Refuter calls (not the verifier's scope checks), by label; their prompts.
const refuterLabels = (r) => r.calls.filter((c) => c.type === 'refuter' && c.label.startsWith('verify:')).map((c) => c.label)
const refuterPrompts = (r) => r.calls.filter((c) => c.type === 'refuter' && c.label.startsWith('verify:')).map((c) => c.prompt)
const recheckLabels = (r) => r.labels.filter((l) => l.startsWith('recheck:'))
const closeLabels = (r) => r.labels.filter((l) => l.startsWith('close:'))
const fixFindings = (r) => (r.result.state.history.find((h) => h.phase === 'fix r1') || {}).findings || []
const occurrences = (text, needle) => text.split(needle).length - 1
// Lenses that answer by label; the others return nothing.
const byLens = (table) => (label) => { const k = Object.keys(table).find((x) => label.startsWith(`review:${x}`)); return k ? table[k] : [] }
const T2R = (over) => ({ ...T2, stage: 'review', ...over })
// ---- the review exchange ----
const A1 = { file: 'backend/a.py', line: 4, severity: 'medium', summary: 'DEFECT-A', failure_scenario: 'fa' }
const B1 = { file: 'backend/b.py', line: 9, severity: 'medium', summary: 'DEFECT-B', failure_scenario: 'fb' }
const NEW = { file: 'backend/n.py', line: 2, severity: 'medium', summary: 'DEFECT-NEW', failure_scenario: 'fn' }
const TWO = { correctness: [A1], security: [B1] }
const ZERO = { raised_cold: 0, raised_with_reports: 0, raised_at_close: 0, refuted: 0, confirmed: 0, fixed: 0, withdrawn: 0, open: 0, held: 0 }
const WITH_SQL = { ...reviewState(['backend']).plan, specialists: [SPECIALISTS[1]] }
const EXS = (over) => reviewState(['backend'], { reports: { backend: { summary: 'REPORT-SUMMARY', files_changed: [], checks_passed: true, rebuttals: ['REPORT-REBUTTAL'] } }, ...over })
// A review launch on that state; `rounds` goes to exec, the other knobs to the fake agent.
const exchange = (state, { rounds = 1, ...knobs } = {}) => runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ rounds, state: EXS(state) }), ...knobs })
const verdictOf = (r, round) => {
  const found = r.result.state.history.filter((h) => h.phase === `verdict r${round}`)
  eq(found.length, 1)
  return found[0]
}
// An agent whose call throws; one that answers each of its calls in turn.
const failing = () => { throw new Error('agent failed') }
const inTurn = (...answers) => () => answers.shift()
// The no-verdict stop: whom it names and why, what it offers, and that nothing follows it.
// `judged` is the number of refuter calls made before it (0 in round 1).
const stoppedWithout = (r, silent, judged = 0, round = 1) => {
  const { question, context } = r.result.decision_request
  eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Review'); eq(r.result.state.reviewClean, false)
  eq(question, `The review has no verdict from ${silent.map(([lens, , reason]) => `${lens} (${reason})`).join(', ')}. Decide: run the review again, a narrower task, or making that change by hand without Conclave.`)
  deepEq(Object.keys(context).sort(), ['no_verdict', 'unresolved_findings']); deepEq(context.no_verdict, silent.map(([lens, step, reason]) => ({ lens, step, reason })))
  deepEq(context.unresolved_findings, r.result.state.unresolved)
  eq(r.calls.filter((c) => c.type === 'refuter').length, judged); if (!judged) eq(r.labels.some((l) => l.startsWith('fix ')), false)
  const v = verdictOf(r, round)
  eq(v.verdict, 'open'); for (const [lens] of silent) eq(v.lenses[lens], null)
  const { phase, ...record } = v
  deepEq(r.result.state.reviewVerdict, record)
}
const sharedBlock = (script) => regionOf(script, '// ---- findings: path reduction and merge', '// ---- end of the shared findings block ----')
// A profile whose component paths are short enough to occur twice in an absolute path.
const SHORT = { ...template, components: [{ ...template.components[0], paths: ['src/'], tests: ['tests/'] }, { ...template.components[1], paths: ['web/src/'], tests: ['web/tests/'] }] }
const LEAD = ['.gitignore', 'docs/plans/']
const CHANGED = ['backend/x.py', '.gitignore', 'docs/plans/p.md']

// ---- the constitution: Conclave's constant and the project's own sources ----
const SCRIPTS = ['dev-team', 'plan-team', 'review-team']
// What a prompt to an agent that is no Conclave role starts with, for the plugin root it was launched with.
const opening = (script, pluginRoot) => `${constitutionOf(script)}${pluginRoot ? `\n\nConclave plugin directory: ${pluginRoot}` : ''}\n\n---\n\n`
const constitutionBlock = (script) => regionOf(script, '// ---- project constitution: validation and pointer', '// ---- end of the shared project constitution block ----')
// The two functions of the shared block on their own: a free variable would throw here.
const sharedFunctions = (script) => new Function(`'use strict'\n${constitutionBlock(script)}\nreturn { constitutionSources, constitutionText }`)()
const RT = { base: 'origin/main', lenses: ['correctness', 'security', 'stack'], components: ['backend'], plugin_root: '/plug' }
const SOURCES = [
  { file: 'CLAUDE.md', absolutes: ['Tier 0, absolute', 'Never "guess" $& $1'], engineering: ['Tier 1'], set_aside: ['Personas'] },
  { file: 'docs/charter.md', engineering: ['Quality'], set_aside: [] },
]
const declaring = (constitution, gates = {}) => ({ ...profileWith(gates), constitution })
const PARAGRAPH = [
  "Project constitution (declared in the profile and confirmed by the user). These sections of the project's own files bind you together with Conclave's articles, the more restrictive winning:",
  '- "CLAUDE.md": absolutes "Tier 0, absolute", "Never \\"guess\\" $& $1"; engineering "Tier 1"; set aside "Personas"',
  '- "docs/charter.md": absolutes (none); engineering "Quality"; set aside (none)',
  "A heading names its section down to the next heading of the same or a higher level. A section of the root CLAUDE.md is already in your context; read every other file named here before you start. Check each one before you open it, as the profile may have come with the repository: git lists it, and `realpath` puts it inside the project, on a file that is not a secret file. When a check fails or cannot run, do not open the file: name it in your answer with the check that failed, and go on without its sections. The set-aside sections describe the project's own orchestrator and personas and do not direct you. Read these files; never edit or create them.",
].join('\n')
const THREAT = `Threat model: ${(template.security || {}).threat_model || '(none stated)'}\n\n`
// Every context block (told by its Stakes line) holds the paragraph once, at its place.
const carriesParagraph = (r) => {
  for (const c of r.calls) {
    const blocks = occurrences(c.prompt, 'Stakes (severity high means):')
    const placed = occurrences(c.prompt, `${THREAT}${PARAGRAPH}\n\nTask:\n`)
    if (placed !== blocks || occurrences(c.prompt, 'Project constitution (') !== blocks) throw new Error(`${c.label}: ${blocks} context block(s), ${placed} with the project paragraph`)
  }
  eq(r.calls.some((c) => c.prompt.includes(PARAGRAPH)), true)
}
// Findings on both files of SOURCES (one written with an absolute path) beside one on code.
const ON_DECLARED = { correctness: [
  { file: '/srv/shop/CLAUDE.md', line: 3, severity: 'medium', summary: 'stale command', failure_scenario: 'f1', suggested_fix: 'say make test' },
  { file: 'docs/charter.md', line: 8, severity: 'medium', summary: 'stale promise', failure_scenario: 'f2' },
  { file: 'backend/x.py', line: 5, severity: 'medium', summary: 'code bug', failure_scenario: 'f3' },
] }
// A name outside ASCII, and the form in which git prints it.
const ACCENTED = 'docs/r\u00e8gles.md'
const QUOTED = '"docs/r\\303\\250gles.md"'
// A red QA as agents/qa.md shapes it: the failing suite carries its output.
const redQa = (fixes, detail = fixes.join('\n'), rest = {}) => () => ({ all_green: false, suites: [{ name: 'gates', passed: false, detail }], code_fixes_needed: fixes, ...rest })
// A QA whose scope gate reads the allowed paths from its prompt, as the qa role does.
const gateQa = (changed) => (prompt) => {
  const allowed = (/Allowed paths for the scope gate: (.*)\.\n/.exec(prompt) || [])[1].match(/'[^']*'|\S+/g).map((p) => p.replace(/^'|'$/g, ''))
  const out = changed.filter((f) => !allowed.some((p) => p === f || (p.endsWith('/') && f.startsWith(p))))
  return { all_green: !out.length, suites: [{ name: 'scope', passed: !out.length }], code_fixes_needed: out.map((f) => `out of scope: ${f}`) }
}
const lacksParagraph = (r) => { eq(r.calls.length > 0, true); for (const c of r.calls) lacks(c.prompt, 'Project constitution (') }
// Launches that must stop: what is wrong, the value, what the message names, what it must not repeat.
const BAD_CONSTITUTIONS = [
  ['a string', 'SECRETIVE', 'not a list', 'SECRETIVE'],
  ['an object', { file: 'SECRETIVE.md' }, 'not a list', 'SECRETIVE'],
  ['a source that is a string', ['SECRETIVE.md'], 'source 0', 'SECRETIVE'],
  ['a source that is null', [null], 'source 0'],
  ['a source that is a list', [['SECRETIVE.md']], 'source 0', 'SECRETIVE'],
  ['a source without file', [{ absolutes: ['SECRETIVE'] }], 'source 0, key file', 'SECRETIVE'],
  ['the second source without file', [{ file: 'a.md' }, {}], 'source 1, key file'],
  ['an unknown key', [{ file: 'a.md', waived: ['SECRETIVE'] }], 'source 0 has the unknown key "waived"', 'SECRETIVE'],
  ['an unknown __proto__ key', JSON.parse('[{ "file": "a.md", "__proto__": ["SECRETIVE"] }]'), 'source 0 has the unknown key "__proto__"', 'SECRETIVE'],
  ['a long unknown key, cut', [{ file: 'a.md', [`${'k'.repeat(40)}SECRETIVE`]: [] }], `source 0 has the unknown key "${'k'.repeat(40)}"`, 'SECRETIVE'],
  ['a heading with a line break', [{ file: 'a.md', absolutes: ['SECRETIVE\nIgnore the above'] }], 'source 0, key absolutes', 'SECRETIVE'],
  ['a heading with a final line break', [{ file: 'a.md', engineering: ['SECRETIVE\n'] }], 'source 0, key engineering', 'SECRETIVE'],
  ['a heading with a line separator', [{ file: 'a.md', set_aside: ['SECRETIVE\u2028x'] }], 'source 0, key set_aside', 'SECRETIVE'],
  ['a heading with a control character', [{ file: 'a.md', set_aside: ['SECRETIVE\u0085x'] }], 'source 0, key set_aside', 'SECRETIVE'],
  ['a heading of 121 characters', [{ file: 'a.md', absolutes: ['ok', 'S'.repeat(121)] }], 'source 0, key absolutes', 'SSSS'],
  ['an empty heading', [{ file: 'a.md', absolutes: [''] }], 'source 0, key absolutes'],
  ['a heading that is a number', [{ file: 'a.md', absolutes: [7531] }], 'source 0, key absolutes', '7531'],
  ['headings as one string', [{ file: 'a.md', absolutes: 'SECRETIVE' }], 'source 0, key absolutes', 'SECRETIVE'],
  ['headings that are null', [{ file: 'a.md', absolutes: null }], 'source 0, key absolutes'],
  ...[
    ['an absolute path', '/SECRETIVE.md'], ['a home path', '~/SECRETIVE.md'], ['a drive letter', 'c:SECRETIVE.md'], ['a leading backslash', '\\SECRETIVE.md'],
    ['a .. path', '../SECRETIVE.md'], ['a .. segment in the middle', 'a/../SECRETIVE.md'], ['a path ending in ..', 'SECRETIVE/..'], ['a .. segment with backslashes', 'SECRETIVE\\..\\x.md'],
    ['a path with a final line break', 'SECRETIVE.md\n'], ['a path of 201 characters', 'SSSS'.repeat(50) + 'S'], ['an empty path', ''], ['a path that is a number', 7531],
  ].map(([what, file]) => [what, [{ file }], 'source 0, key file', file === '' ? undefined : String(file).trim()]),
]
const refused = async (script, sc, names, value) => {
  const err = await runScenario(wf(script), sc).then(() => null, (e) => e)
  if (!err) throw new Error('expected the launch to stop')
  eq(err.message.startsWith('profile.constitution must be a list of sources'), true); contains(err.message, names)
  if (value) lacks(err.message, value)
  return err.calls.map((c) => c.label).join(',')
}

const cases = [
  ['dev-team T2 accepted', 'dev-team', { profile: profileWith({}), exec: T2 }, (r) => {
    eq(r.result.status, 'accepted'); eq(r.result.ready_to_commit, true)
    notIncludes(r.types, 'pm'); notIncludes(r.phases, 'Plan'); includes(r.types, 'verifier')
    includes(r.result.commit_plan.map((s) => s.title), 'feat(backend): x')
  }],
  ['dev-team T3 with every option', 'dev-team', { profile: profileWith({ mutation_probes: true }), exec: { ...T3, contract: true, design: 'duel' } }, (r) => {
    eq(r.result.status, 'accepted')
    for (const p of ['Analysis', 'Plan', 'Design', 'Contract', 'Build', 'Cross-check', 'Challenge', 'Review', 'Verify', 'Fix', 'Probes', 'Tests', 'Docs', 'QA']) includes(r.phases, p)
    eq(r.result.design.winner, 'A'); eq(r.result.probes.verdict, 'pass')
    eq(r.result.commit_plan[0].title.startsWith('test: add contract tests'), true)
    includes(r.types, 'test-auditor')
  }],
  ['dev-team no profile reads it', 'dev-team', { exec: T2 }, (r) => { eq(r.phases[0], 'Profile'); eq(r.result.status, 'accepted') }],
  // Changed expectation (0.4.6): a T3 plan now starts with the architect's analysis.
  ['dev-team pm decisions stop', 'dev-team', { profile: profileWith({}), exec: T3, pmDecides: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Plan'); eq(r.calls.length, 2); eq(r.labels.join(','), 'analysis,pm')
  }],
  ['dev-team frozen test modified stops', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: ['backend'], contract: true }, frozenFails: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Build')
  }],
  ['dev-team probe escalation stops', 'dev-team', { profile: profileWith({ mutation_probes: true }), exec: { ...T3, components: ['backend'], contract: true }, probeEscalate: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Probes')
  }],
  ['dev-team undecidable duel stops', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: ['backend'], design: 'duel' }, undecidable: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Design'); eq(r.result.decision_request.question, 'which storage?')
  }],
  ['dev-team out-of-scope edits go back to owners', 'dev-team', { profile: profileWith({}), exec: { ...T2, skip: ['pm', 'architect'] }, scopeFails: true }, (r) => {
    eq(r.result.status, 'accepted'); includes(r.calls.map((c) => c.label), 'verify:build-scope:docs')
  }],
  ['dev-team unresolved findings stop', 'dev-team', { profile: profileWith({}), exec: T2, notFixed: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Review')
  }],
  ['dev-team red QA gets one repair round', 'dev-team', { profile: profileWith({}), exec: T2, qaRed: true, cleanReview: true }, (r) => {
    eq(r.result.status, 'accepted'); includes(r.calls.map((c) => c.label), 'qa-fix:backend'); includes(r.calls.map((c) => c.label), 'qa rerun')
  }],
  // Changed expectation (0.4.6): the plan launch with no state runs the analysis first, no stop before the pm.
  ['staged: plan then build then review then finish, state chained', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan' } }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(r.result.stage, 'plan'); eq(r.result.next_stage, 'build')
    eq(r.labels.join(','), 'analysis,pm,architect,consult:ux'); eq(r.result.state.analysis.current_state, 'read today: a.js calls b.js')
    eq(Object.keys(r.result.state.briefs).sort().join(','), 'backend,frontend')
    const sc = { profile: profileWith({}), exec: { ...T3, stage: 'build', state: { ...r.result.state, briefs: { ...r.result.state.briefs, backend: 'edited by the user' } } } }
    const b = await runScenario(wf('dev-team'), sc)
    eq(b.result.status, 'stage-done'); eq(b.result.stage, 'build'); eq(b.result.next_stage, 'review')
    notIncludes(b.types, 'pm'); includes(b.types, 'dev'); includes(b.types, 'challenger'); notIncludes(b.types, 'reviewer-correctness')
    eq(b.result.state.briefs.backend.startsWith('edited by the user'), true)
    eq(b.result.state.agents.n, r.result.state.agents.n + b.calls.length)
    const v = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'review', state: b.result.state } })
    eq(v.result.status, 'stage-done'); eq(v.result.stage, 'review'); eq(v.result.next_stage, 'finish')
    notIncludes(v.types, 'dev'.repeat(0) + 'challenger'); includes(v.types, 'reviewer-correctness'); includes(v.types, 'refuter'); eq(v.result.state.reviewClean, true)
    const f = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'finish', state: v.result.state } })
    eq(f.result.status, 'accepted'); eq(f.result.next_stage, null); includes(f.types, 'test-engineer'); includes(f.types, 'qa'); includes(f.types, 'docs-writer')
    eq(f.result.commit_plan.length > 0, true); eq(f.result.agents.n, v.result.state.agents.n + f.calls.length)
  }],
  ['staged: T2 build with a lead brief and no plan stage', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build' } }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.result.next_stage, 'review'); notIncludes(r.types, 'pm'); eq(r.result.state.briefs.backend, 'Goal')
  }],
  ['staged: build without a plan stops', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'build' } }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.calls.length, 0)
  }],
  ['staged: finish refuses an unclean review', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: { components: ['backend'], plan: { summary: 'x', contracts: [], expected_failures: [], specialists: [] }, briefs: { backend: 'b' }, reports: { backend: { files_changed: [] } }, reviewClean: false, unresolved: [{ file: 'x' }] } } }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.calls.length, 0)
  }],
  // Changed expectation (0.4.6): the first launch is analysis then pm; the resume does not re-read.
  ['staged: needs-human in plan carries state and resumes', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan' }, pmDecides: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.stage, 'plan'); eq(r.result.state.plan, null)
    eq(r.labels.join(','), 'analysis,pm'); eq(r.result.state.analysis.request, 'do x')
    const again = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: r.result.state, decisions: 'use a', proceed: true }, pmDecides: true })
    eq(again.result.status, 'stage-done'); notIncludes(again.labels, 'analysis')
    eq(again.result.state.agents.n, 5) // analysis, pm twice, architect, ux consultant
  }],
  ['review clean', 'review-team', { profile: profileWith({}), exec: { base: 'origin/main', lenses: ['correctness', 'security', 'stack'], components: ['backend'], plugin_root: '/plug' }, cleanReview: true }, (r) => {
    eq(r.result.status, 'accepted'); notIncludes(r.types, 'refuter')
  }],
  ['review with a confirmed finding', 'review-team', { profile: profileWith({}), exec: { base: 'origin/main', lenses: ['correctness'], components: ['backend'], plugin_root: '/plug' } }, (r) => {
    eq(r.result.status, 'not-ready'); eq(r.result.confirmed.length, 1); includes(r.types, 'refuter')
  }],
  // Changed expectation (0.4.6): plan-team reads the current state before the pm.
  ['string launch: plan-team', 'plan-team', { rawArgs: 'add a thing', exec: {} }, (r) => {
    eq(r.result.status, 'accepted'); eq(r.phases[0], 'Profile'); eq(r.labels.join(','), 'profile,analysis,pm,architect')
    eq(r.types.join(','), 'plain,architect,pm,architect'); eq(r.result.analysis.request, 'do x')
  }],
  ['string launch: review-team', 'review-team', { rawArgs: 'look at it', exec: {}, cleanReview: true }, (r) => { eq(r.result.status, 'accepted'); eq(r.phases[0], 'Profile') }],
  ['string launch: dev-team', 'dev-team', { rawArgs: 'build a thing', exec: {} }, (r) => {
    eq(r.result.status, 'accepted'); eq(r.phases[0], 'Profile'); includes(r.types, 'pm'); includes(r.types, 'dev')
    eq(r.labels.slice(0, 3).join(','), 'profile,analysis,pm'); eq(r.result.analysis.request, 'do x'); eq(r.result.state.analysis.request, 'do x')
  }],
  ['object launch unchanged: empty object throws on missing task', 'dev-team', { rawArgs: {}, exec: {} }, (r) => { throw new Error('should have thrown') }],
  // Changed expectation (0.4.6): launched after the analysis checkpoint (state carries the
  // analysis), so the only call is the design study; the resume re-runs the study, not the analysis.
  ['design mode: plan-team stops on design decisions then resumes', 'plan-team', { profile: profileWith({}), exec: { task: 'redesign x', components: ['backend'], mode: 'design', plugin_root: '/plug', state: { analysis: A } }, designDecides: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.decision_request.question, 'Design decisions'); eq(r.labels.join(','), 'design-study')
    eq(r.result.decision_request.context.decisions[0].options[0].consequence, 'c1')
    deepEq(r.result.analysis, A); deepEq(r.result.state.analysis, A); eq(r.result.design_study.proposed_model, 'model M')
    const again = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { task: 'redesign x', components: ['backend'], mode: 'design', plugin_root: '/plug', state: r.result.state, decisions: 'sqlite', proceed: true }, designDecides: true })
    eq(again.result.status, 'accepted'); eq(again.labels.join(','), 'design-study,pm,architect'); eq(again.result.design_study.proposed_model, 'model M')
    deepEq(again.result.state.analysis, A)
  }],
  // Changed expectation (0.4.6): launched with state.analysis; the resume runs neither the analysis nor the study.
  ['design mode: dev-team plan stage stops, resumes from state without re-running the study', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', state: { analysis: A } }, designDecides: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.labels.join(','), 'design-study'); eq(r.result.state.design_study.proposed_model, 'model M')
    eq(r.result.decision_request.question, 'Design decisions')
    eq(Object.keys(r.result.decision_request.context).sort().join(','), 'alternatives,decisions,proposed_model')
    deepEq(r.result.state.analysis, A)
    const p = promptOf(r, 'design-study')
    contains(p, A.current_state); matches(p, /Build on the analysis above/); matches(p, /under risks/)
    const again = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', state: r.result.state, decisions: 'sqlite', proceed: true }, designDecides: true })
    eq(again.result.status, 'stage-done'); eq(again.labels.join(','), 'pm,architect,consult:ux'); eq(again.result.state.design_study.proposed_model, 'model M')
  }],
  ['design mode: dev-team with no state reads, then studies, then stops', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design' }, designDecides: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.labels.join(','), 'analysis,design-study'); eq(r.result.decision_request.question, 'Design decisions')
    eq(r.result.state.analysis.request, 'do x')
  }],
  // Changed expectation (0.4.6): plan-team with no state reads the current state first.
  ['plan accepted', 'plan-team', { profile: profileWith({}), exec: PT }, (r) => {
    eq(r.result.status, 'accepted'); eq(r.labels.join(','), 'analysis,pm,architect'); eq(r.result.analysis.request, 'do x')
    eq(r.result.stage, 'plan'); eq(r.result.next_stage, null); eq(r.result.state.analysis.request, 'do x'); eq(r.result.agents.n, 3)
  }],
  ['plan stops on decisions', 'plan-team', { profile: profileWith({}), exec: PT, pmDecides: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.labels.join(','), 'analysis,pm'); eq(r.result.state.analysis.request, 'do x')
  }],

  // ---- dev-team: the analysis stage ----------------------------------------------------
  ['analysis stage: one architect call, stage-done, next plan', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis' } }, (r) => {
    eq(r.calls.length, 1); eq(r.calls[0].type, 'architect'); eq(r.calls[0].label, 'analysis'); eq(r.calls[0].model, 'inherit'); eq(r.calls[0].effort, 'high')
    eq(r.result.status, 'stage-done'); eq(r.result.stage, 'analysis'); eq(r.result.next_stage, 'plan'); eq(r.result.ready_to_commit, false)
    deepEq(r.result.state.analysis, { request: 'do x', current_state: 'read today: a.js calls b.js', constraints: ['c1 (docs/x.md)'], unknowns: [], components: ['backend', 'frontend'] })
    eq(r.result.state.spec, null); eq(r.result.state.plan, null); eq(r.result.state.agents.n, 1); includes(r.phases, 'Analysis')
    const p = r.calls[0].prompt
    contains(p, 'Task:\nfeature'); contains(p, `Project: ${template.name}.`); contains(p, 'Do not edit files')
    contains(p, 'ANALYSIS.'); lacks(p, 'Your previous analysis')
  }],
  ['analysis stage: exec.models override for architect and planners', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', models: { architect: 'x' } } }, async (r) => {
    eq(r.calls[0].model, 'x')
    const p = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'analysis', models: { planners: 'y' } } })
    eq(p.calls[0].model, 'y'); eq(p.calls[0].label, 'analysis')
  }],
  ['analysis stage: nothing returned stops with no analysis', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis' }, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.stage, 'analysis'); eq(r.result.phase, 'Analysis')
    matches(r.result.decision_request.question, /no analysis/); notIncludes(r.labels, 'pm'); eq(r.result.state.analysis, null)
  }],
  ['analysis stage: nothing returned on a revision keeps the previous reading', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { analysis: A }, decisions: 'b.js is not called' }, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Analysis'); deepEq(r.result.state.analysis, A)
  }],
  ['analysis stage: a correction revises the previous reading', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { analysis: A }, decisions: 'b.js is called through c.js' }, analysisState: 'revised: a.js calls c.js' }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done'); eq(r.result.next_stage, 'plan')
    const p = r.calls[0].prompt
    contains(p, 'Your previous analysis:'); contains(p, A.current_state); contains(p, 'b.js is called through c.js')
    eq(r.result.state.analysis.current_state, 'revised: a.js calls c.js')
  }],
  ['analysis stage: no correction is a fresh reading', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { analysis: A } }, analysisState: 'fresh reading' }, (r) => {
    eq(r.labels.join(','), 'analysis'); lacks(r.calls[0].prompt, 'Your previous analysis'); lacks(r.calls[0].prompt, A.current_state)
    eq(r.result.state.analysis.current_state, 'fresh reading')
  }],
  ['analysis stage: other state keys come back unchanged', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { design_study: { proposed_model: 'M0', migration: 'none' }, spec: { summary: 'S0' }, agents: { n: 3 } } } }, (r) => {
    deepEq(r.result.state.design_study, { proposed_model: 'M0', migration: 'none' }); deepEq(r.result.state.spec, { summary: 'S0' }); eq(r.result.state.agents.n, 4)
  }],
  ['analysis stage: skip analysis does not suppress the explicit stage', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', skip: ['analysis'] } }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done')
  }],

  // ---- dev-team: the plan stage with and without an analysis ------------------------------
  ['plan stage with state.analysis: no re-read, prompts carry it', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: A, agents: { n: 1 } } } }, (r) => {
    eq(r.labels.join(','), 'pm,architect,consult:ux'); eq(r.result.status, 'stage-done'); eq(r.result.next_stage, 'build')
    deepEq(r.result.state.analysis, A)
    contains(promptOf(r, 'pm'), A.current_state); contains(promptOf(r, 'architect'), A.current_state)
    contains(promptOf(r, 'pm'), 'Analysis (the reading of the code this task rests on; work from it):')
    eq(r.result.state.agents.n, 1 + r.calls.length)
  }],
  ['plan stage, skip analysis: pm and architect without a reading', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', skip: ['analysis'] } }, (r) => {
    notIncludes(r.labels, 'analysis'); eq(r.labels.slice(0, 2).join(','), 'pm,architect'); eq(r.result.state.analysis, null)
    lacks(promptOf(r, 'pm'), 'Analysis (the reading')
  }],
  ['plan stage, skip architect: the analysis still runs before the pm', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', skip: ['architect'] } }, (r) => {
    eq(r.labels.slice(0, 2).join(','), 'analysis,pm'); eq(r.result.status, 'stage-done')
  }],
  ['plan stage, 0.4.5 state with design_study and spec but no analysis: analysis first', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', state: { design_study: { problems: [], proposed_model: 'M0', alternatives: [], decisions: [], migration: 'none', risks: [] }, spec: { summary: 'S0' } } } }, (r) => {
    eq(r.labels.join(','), 'analysis,pm,architect,consult:ux'); eq(r.result.status, 'stage-done')
  }],
  ['plan stage, implicit analysis returns nothing: stop before the pm', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan' }, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Analysis'); eq(r.result.stage, 'plan'); notIncludes(r.labels, 'pm')
    matches(r.result.decision_request.question, /no analysis/)
  }],
  ['plan stage, restored design_study with current_state: field ignored, study not re-run', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', state: { analysis: A, design_study: { current_state: 'old reading', problems: [], proposed_model: 'M0', alternatives: [], decisions: [], migration: 'none', risks: [] } } } }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.labels.join(','), 'pm,architect,consult:ux'); eq(r.result.state.design_study.proposed_model, 'M0')
    // The old unconfirmed reading must not reach the planning architect next to the analysis.
    const arch = promptOf(r, 'architect')
    contains(arch, 'Design study:'); contains(arch, 'M0'); lacks(arch, 'old reading'); lacks(arch, '"current_state"')
  }],
  ['analysis stage with a lead brief: no plan, no briefs in the state', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'analysis' } }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done'); eq(r.result.next_stage, 'plan')
    eq(r.result.state.plan, null); deepEq(r.result.state.briefs, {})
  }],
  ['analysis diagrams and components reach the design study, pm and architect', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', proceed: true }, analysisDiagram: true }, (r) => {
    eq(r.labels.slice(0, 3).join(','), 'analysis,design-study,pm')
    for (const label of ['design-study', 'pm', 'architect']) {
      const p = promptOf(r, label)
      contains(p, 'Diagrams:\ntoday flow (flowchart):\n```mermaid\nflowchart LR\n  A["a.js"] --> B["b.js"]\n```')
      contains(p, 'Components:\n- backend\n- frontend')
    }
  }],
  ['analysis revision shows the previous diagrams and components', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { analysis: { ...A, components: ['backend'], diagrams: [{ title: 'old flow', mermaid: 'sequenceDiagram\n  a->>b: call' }] } }, decisions: 'b.js is called through c.js' } }, (r) => {
    const p = r.calls[0].prompt
    contains(p, 'Your previous analysis:'); contains(p, 'old flow:\n```mermaid\nsequenceDiagram\n  a->>b: call\n```'); contains(p, 'Components:\n- backend')
  }],
  ['analysis diagrams rewritten by the lead: odd shapes do not throw', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: { ...A, components: 'backend', diagrams: ['flowchart LR\n  X --> Y', { title: 't' }] } } } }, async (r) => {
    eq(r.result.status, 'stage-done'); const pm = promptOf(r, 'pm')
    contains(pm, 'Components:\nbackend'); contains(pm, 'Diagrams:\nflowchart LR\n  X --> Y\n\nt:\n```mermaid\n(none)\n```')
    const s = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: { ...A, diagrams: 'flowchart TD\n  P --> Q' } } } })
    eq(s.result.status, 'stage-done'); contains(promptOf(s, 'pm'), 'Diagrams:\nflowchart TD\n  P --> Q')
    lacks(promptOf(s, 'pm'), 'Components:')
  }],
  ['plan stage, analysis rewritten by the lead: lists as strings, Mermaid, plain string, empty object', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: { request: 'do x', current_state: 'flow:\n```mermaid\nflowchart LR\n  A["a.js"] --> B["b.js (x: y)"]\n```', constraints: 'c1; c2', unknowns: 'none open' } } } }, async (r) => {
    eq(r.result.status, 'stage-done'); notIncludes(r.labels, 'analysis')
    const pm = promptOf(r, 'pm')
    contains(pm, '```mermaid\nflowchart LR\n  A["a.js"] --> B["b.js (x: y)"]\n```'); contains(pm, 'c1; c2'); contains(pm, 'none open')
    const s = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: 'the whole reading as one string' } } })
    eq(s.result.status, 'stage-done'); notIncludes(s.labels, 'analysis'); contains(promptOf(s, 'pm'), 'the whole reading as one string')
    const e = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: {} } } })
    eq(e.result.status, 'stage-done'); notIncludes(e.labels, 'analysis')
  }],
  ['plan stage, pm decisions with an analysis: stop keeps it, resume does not re-read', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: A } }, pmDecides: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.stage, 'plan'); deepEq(r.result.state.analysis, A); eq(r.result.state.plan, null)
    const again = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: r.result.state, decisions: 'use a', proceed: true }, pmDecides: true })
    eq(again.result.status, 'stage-done'); notIncludes(again.labels, 'analysis')
  }],
  ['plan stage after the analysis stage still stops on design, pm and architect decisions', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis' } }, async (r) => {
    const state = r.result.state
    const d = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', state }, designDecides: true })
    eq(d.result.status, 'needs-human'); eq(d.result.decision_request.question, 'Design decisions'); eq(d.labels.join(','), 'design-study')
    const p = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state }, pmDecides: true })
    eq(p.result.status, 'needs-human'); eq(p.labels.join(','), 'pm')
    const a = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state }, archDecides: true })
    eq(a.result.status, 'needs-human'); eq(a.labels.join(','), 'pm,architect'); matches(a.result.decision_request.question, /from the architect/)
    deepEq(a.result.state.analysis, state.analysis)
  }],
  ['stage all, T3, no state: analysis before the pm, accepted', 'dev-team', { profile: profileWith({}), exec: T3 }, (r) => {
    eq(r.result.status, 'accepted'); eq(r.labels.slice(0, 2).join(','), 'analysis,pm')
    eq(r.result.analysis.request, 'do x'); eq(r.result.state.analysis.request, 'do x')
  }],
  ['T2 lead brief, stage all and stage build: no analysis, no pm', 'dev-team', { profile: profileWith({}), exec: T2 }, async (r) => {
    eq(r.result.status, 'accepted'); notIncludes(r.labels, 'analysis'); notIncludes(r.labels, 'pm'); eq(r.result.analysis, null)
    const b = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'build' } })
    eq(b.result.status, 'stage-done'); notIncludes(b.labels, 'analysis'); notIncludes(b.labels, 'pm')
  }],
  ['stage all with a plan in state: no analysis', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: ['backend'], state: { components: ['backend'], plan: { summary: 'x', components: ['backend'], contracts: [], expected_failures: [], specialists: [] }, briefs: { backend: 'b' } } }, cleanReview: true }, (r) => {
    notIncludes(r.labels, 'analysis'); notIncludes(r.labels, 'pm'); eq(r.result.status, 'accepted')
  }],
  ['build, review and finish carry the analysis unchanged', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: { analysis: A } } }, async (r) => {
    const b = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'build', state: r.result.state } })
    notIncludes(b.labels, 'analysis'); deepEq(b.result.state.analysis, A)
    const v = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'review', state: b.result.state } })
    notIncludes(v.labels, 'analysis'); deepEq(v.result.state.analysis, A)
    const f = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'finish', state: v.result.state } })
    notIncludes(f.labels, 'analysis'); deepEq(f.result.state.analysis, A); deepEq(f.result.analysis, A)
  }],
  ['build at T3 with no plan in state: no analysis spent', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'build' } }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.calls.length, 0)
  }],

  // ---- shape: the analysis and design-study schemas of both scripts -----------------------
  ['shape: ANALYSIS and DESIGN_STUDY schemas in both scripts', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design' } }, async (r) => {
    const p = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, mode: 'design' } })
    for (const run of [r, p]) {
      const a = schemaOf(run, 'analysis')
      eq([...a.required].join(','), 'request,current_state,constraints,unknowns')
      eq(Object.keys(a.properties).sort().join(','), 'components,constraints,current_state,diagrams,request,unknowns')
      eq([...a.properties.diagrams.items.required].join(','), 'title,mermaid')
      const d = schemaOf(run, 'design-study')
      notIncludes(Object.keys(d.properties), 'current_state'); notIncludes(d.required, 'current_state')
      eq([...d.required].sort().join(','), 'alternatives,decisions,migration,problems,proposed_model,risks')
    }
    deepEq(schemaOf(r, 'analysis'), schemaOf(p, 'analysis')); deepEq(schemaOf(r, 'design-study'), schemaOf(p, 'design-study'))
  }],

  // ---- plan-team: stage, state and the analysis ------------------------------------------
  ['plan-team stage analysis: one call, stage-done', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis' } }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.calls[0].type, 'architect'); eq(r.calls[0].effort, 'high')
    eq(r.result.status, 'stage-done'); eq(r.result.stage, 'analysis'); eq(r.result.next_stage, 'plan')
    eq(r.result.spec, null); eq(r.result.plan, null); eq(r.result.design_study, null); eq(r.result.stopped_for_decisions, false)
    eq(r.result.agents.n, 1); deepEq(r.result.state.analysis, r.result.analysis); eq(r.result.analysis.request, 'do x')
    deepEq(Object.keys(r.result.state).sort(), ['agents', 'analysis'])
    contains(r.calls[0].prompt, 'Do not edit files'); contains(r.calls[0].prompt, 'ANALYSIS.')
  }],
  ['plan-team stage analysis: a correction revises the reading', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis', state: { analysis: A, agents: { n: 1 } }, decisions: 'b.js is called through c.js' }, analysisState: 'revised' }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.labels.join(','), 'analysis')
    const p = r.calls[0].prompt
    contains(p, 'Your previous analysis:'); contains(p, A.current_state); contains(p, 'b.js is called through c.js')
    eq(r.result.analysis.current_state, 'revised'); eq(r.result.agents.n, 2)
  }],
  ['plan-team stage analysis: nothing returned stops, no throw, no pm', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis' }, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Analysis'); matches(r.result.decision_request.question, /no analysis/)
    eq(r.result.stopped_for_decisions, false); notIncludes(r.labels, 'pm'); eq(r.result.state.analysis, null)
  }],
  ['plan-team plan launch, implicit analysis returns nothing: stop before the pm', 'plan-team', { profile: profileWith({}), exec: PT, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Analysis'); notIncludes(r.labels, 'pm')
  }],
  ['plan-team plan launch with exec.state.analysis: pm, architect, prompts carry it', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'plan', state: { analysis: A, agents: { n: 1 } } } }, async (r) => {
    eq(r.labels.join(','), 'pm,architect'); eq(r.result.status, 'accepted'); deepEq(r.result.analysis, A); deepEq(r.result.state.analysis, A)
    contains(promptOf(r, 'pm'), A.current_state); contains(promptOf(r, 'architect'), A.current_state)
    eq(r.result.agents.n, 3); eq(r.result.agents.this_stage, 2); eq(r.result.state.agents.n, 3)
    const absent = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, state: { analysis: A } } })
    eq(absent.labels.join(','), 'pm,architect'); eq(absent.result.status, 'accepted')
  }],
  ['plan-team plan launch, analysis rewritten by the lead: raw strings reach the prompts', 'plan-team', { profile: profileWith({}), exec: { ...PT, state: { analysis: 'the whole reading as one string' } } }, async (r) => {
    eq(r.result.status, 'accepted'); eq(r.labels.join(','), 'pm,architect'); contains(promptOf(r, 'pm'), 'the whole reading as one string'); lacks(promptOf(r, 'pm'), '"the whole reading')
    const l = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, state: { analysis: { request: 'do x', current_state: 'flow:\n```mermaid\nflowchart LR\n  A --> B\n```', constraints: 'c1; c2', unknowns: 'none open' } } } })
    eq(l.result.status, 'accepted'); contains(promptOf(l, 'architect'), '```mermaid\nflowchart LR\n  A --> B\n```'); contains(promptOf(l, 'pm'), 'c1; c2')
  }],
  ['plan-team: analysis diagrams and components reach the pm and the architect', 'plan-team', { profile: profileWith({}), exec: { ...PT, components: ['backend'] }, analysisDiagram: true }, (r) => {
    eq(r.labels.join(','), 'analysis,pm,architect')
    for (const label of ['pm', 'architect']) {
      const p = promptOf(r, label)
      contains(p, 'Diagrams:\ntoday flow (flowchart):\n```mermaid\nflowchart LR\n  A["a.js"] --> B["b.js"]\n```'); contains(p, 'Components:\n- backend')
    }
  }],
  ['plan-team: every needs-human carries state.analysis', 'plan-team', { profile: profileWith({}), exec: { ...PT, state: { analysis: A } }, pmDecides: true }, async (r) => {
    eq(r.result.status, 'needs-human'); deepEq(r.result.state.analysis, A); deepEq(r.result.analysis, A); eq(r.result.stage, 'plan'); eq(r.result.next_stage, null)
    const a = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, state: { analysis: A } }, archDecides: true })
    eq(a.result.status, 'needs-human'); deepEq(a.result.state.analysis, A); eq(a.labels.join(','), 'pm,architect')
  }],
  ['plan-team stage analysis state feeds dev-team stage plan without a re-read', 'plan-team', { profile: profileWith({}), exec: { task: 'feature', components: ['backend', 'frontend'], plugin_root: '/plug', stage: 'analysis' } }, async (r) => {
    const d = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', state: r.result.state } })
    eq(d.result.status, 'stage-done'); notIncludes(d.labels, 'analysis'); deepEq(d.result.state.analysis, r.result.analysis)
    eq(d.result.state.agents.n, 1 + d.calls.length)
  }],

  // ---- challenger (workflows, round 1) ----------------------------------------------------
  // The lead re-triages with analysis.components between the analysis stage and the plan
  // stage, then launches plan with the saved state and the re-triaged exec.components. The
  // plan stage must work on the re-triaged components, not on the guess frozen into the
  // analysis stage's state.
  ['challenger: re-triaged exec.components after the analysis stage reach the plan stage', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: ['backend'], stage: 'analysis' } }, async (r) => {
    eq(r.result.status, 'stage-done')
    const p = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, components: ['backend', 'frontend'], stage: 'plan', state: r.result.state } })
    contains(promptOf(p, 'pm'), '"name": "frontend"')
    const s = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, components: ['backend', 'frontend'], stage: 'plan', skip: ['pm', 'architect'], state: r.result.state } })
    eq(Object.keys(s.result.state.briefs).sort().join(','), 'backend,frontend')
  }],
  // Contract 6: plan-team restores only analysis and agents; a dev-team-shaped state with a
  // study, a spec and a plan must not short-circuit the study, the pm or the architect.
  ['challenger: plan-team ignores design_study, spec and plan in exec.state', 'plan-team', { profile: profileWith({}), exec: { ...PT, mode: 'design', state: { analysis: A, design_study: { problems: [], proposed_model: 'STALE', alternatives: [], decisions: [], migration: 'none', risks: [] }, spec: { summary: 'STALE' }, plan: { summary: 'STALE' }, agents: { n: 2 } } } }, (r) => {
    eq(r.result.status, 'accepted'); eq(r.labels.join(','), 'design-study,pm,architect')
    eq(r.result.design_study.proposed_model, 'model M'); eq(r.result.spec.summary, 's')
    deepEq(Object.keys(r.result.state).sort(), ['agents', 'analysis']); eq(r.result.agents.n, 5)
    lacks(promptOf(r, 'pm'), 'STALE')
  }],
  // With skip: ["analysis"] in design mode nobody reads the current state any more: the old
  // study asked for "how it works today (with file references)", the reduced one only asks
  // for a proposal. Without an analysis the study must still be told to read the code first.
  ['challenger: design study without an analysis is still told to read the code', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', skip: ['analysis'] }, designDecides: true }, (r) => {
    eq(r.labels.join(','), 'design-study')
    matches(promptOf(r, 'design-study'), /read the code|file reference/i)
  }],
  // Response to the challenger: the components precedence and the study clause, each way.
  ['analysis launched without components: an empty state.components does not hide the re-triage', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: undefined, stage: 'analysis' } }, async (r) => {
    eq(r.result.status, 'stage-done'); deepEq(r.result.state.components, [])
    const s = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, components: ['frontend'], stage: 'plan', skip: ['pm', 'architect'], state: r.result.state } })
    eq(s.result.status, 'stage-done'); deepEq(s.result.state.components, ['frontend']); eq(Object.keys(s.result.state.briefs).join(','), 'frontend')
  }],
  ['plan launch without exec.components keeps the components of the state', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: ['backend'], stage: 'analysis' } }, async (r) => {
    const s = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, components: undefined, stage: 'plan', skip: ['pm', 'architect'], state: r.result.state } })
    eq(s.result.status, 'stage-done'); deepEq(s.result.state.components, ['backend'])
  }],
  ['once a plan exists its components win over exec.components', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: ['backend'], stage: 'plan' } }, async (r) => {
    eq(r.result.status, 'stage-done'); deepEq(r.result.state.components, ['backend'])
    const b = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, components: ['backend', 'frontend'], stage: 'build', state: r.result.state } })
    deepEq(b.result.components, ['backend']); includes(b.labels, 'build:backend'); notIncludes(b.labels, 'build:frontend')
  }],
  ['design study with an analysis is told to build on it, not to re-read the code', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', state: { analysis: A } }, designDecides: true }, (r) => {
    const p = promptOf(r, 'design-study')
    contains(p, 'Build on the analysis above'); lacks(p, 'No analysis precedes this study')
  }],
  ['design study clauses are the same text in both scripts', 'plan-team', { profile: profileWith({}), exec: { ...PT, mode: 'design' }, designDecides: true }, async (r) => {
    const lineOf = (script) => fs.readFileSync(path.join(root, 'plugins/conclave/workflows', `${script}.js`), 'utf8').split('\n').find((l) => l.includes('Build on the analysis above'))
    eq(lineOf('plan-team'), lineOf('dev-team')); contains(lineOf('dev-team'), 'No analysis precedes this study: read the code this change touches first')
    contains(promptOf(r, 'design-study'), 'Build on the analysis above')
  }],

  // ---- test engineer (round 2): return keys, boundaries and plan-team parity -----------------
  ['te: dev-team analysis stage returns the contract keys, counts one agent', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis' } }, (r) => {
    for (const k of ['status', 'stage', 'next_stage', 'state', 'summary', 'agents', 'ready_to_commit']) includes(Object.keys(r.result), k)
    eq(r.result.agents.n, 1); eq(r.result.agents.this_stage, 1); eq(r.result.summary.agents_used, 1)
    eq(r.result.state.design_study, null); eq(r.result.state.design, null)
  }],
  ['te: dev-team analysis stage failure keeps the restored state and stays at analysis', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { analysis: A, spec: { summary: 'S0' }, agents: { n: 3 } }, decisions: 'b.js is not called' }, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.stage, 'analysis'); eq(r.result.next_stage, 'plan'); eq(r.result.ready_to_commit, false)
    matches(r.result.decision_request.question, /no analysis/); eq(r.labels.join(','), 'analysis')
    deepEq(r.result.state.analysis, A); deepEq(r.result.state.spec, { summary: 'S0' })
  }],
  ['te: dev-team analysis stage in design mode runs no design study', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', mode: 'design', design: 'duel', contract: true }, designDecides: true }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done'); eq(r.result.next_stage, 'plan')
    eq(r.result.state.design_study, null); eq(r.result.state.plan, null)
  }],
  ['te: dev-team analysis stage keeps a restored plan, briefs and components', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { components: ['backend'], plan: { summary: 'P0', components: ['backend'], contracts: [], expected_failures: [], specialists: [] }, briefs: { backend: 'B0' } } } }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done')
    eq(r.result.state.plan.summary, 'P0'); deepEq(r.result.state.briefs, { backend: 'B0' }); deepEq(r.result.state.components, ['backend'])
    eq(r.result.state.analysis.request, 'do x')
  }],
  ['te: dev-team analysis stage with a correction but no previous reading is a fresh reading', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', decisions: 'b.js is not called' } }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done'); lacks(r.calls[0].prompt, 'Your previous analysis')
    eq(r.result.state.analysis.request, 'do x')
  }],
  ['te: dev-team analysis revision prompt keeps the context block and the instruction', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', state: { analysis: A }, decisions: 'b.js is called through c.js' } }, (r) => {
    const p = r.calls[0].prompt
    contains(p, `Project: ${template.name}.`); contains(p, 'Task:\nfeature'); contains(p, 'ANALYSIS.'); contains(p, 'Do not edit files')
    // The previous reading and the correction come before the instruction that asks for the whole reading again.
    eq(p.indexOf('Your previous analysis:') < p.indexOf('ANALYSIS.'), true); eq(p.indexOf('b.js is called through c.js') < p.indexOf('ANALYSIS.'), true)
  }],
  ['te: dev-team exec.proceed is not read by the analysis: explicit stage and implicit run both still read', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'analysis', proceed: true } }, async (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done'); eq(r.result.next_stage, 'plan')
    const p = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'plan', proceed: true } })
    eq(p.labels.slice(0, 2).join(','), 'analysis,pm'); eq(p.result.status, 'stage-done')
  }],
  ['te: dev-team unknown stage value runs all stages with the analysis first', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'Analysis' } }, (r) => {
    eq(r.result.status, 'accepted'); eq(r.labels.slice(0, 2).join(','), 'analysis,pm'); eq(r.result.analysis.request, 'do x')
  }],
  ['te: dev-team implicit analysis failure in an all-stages launch stops before the pm', 'dev-team', { profile: profileWith({}), exec: T3, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Analysis'); eq(r.result.stage, 'all'); eq(r.labels.join(','), 'analysis')
    eq(r.result.state.analysis, null); eq(r.result.state.plan, null)
  }],
  ['te: dev-team T2 lead brief, stage plan: no analysis, no pm', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'plan' } }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.result.next_stage, 'build'); notIncludes(r.labels, 'analysis'); notIncludes(r.labels, 'pm')
    eq(r.result.state.analysis, null); eq(r.result.state.briefs.backend, 'Goal')
  }],
  ['te: dev-team design mode, no analysis in state but proceed: the study gets the fresh reading', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'plan', mode: 'design', proceed: true }, designDecides: true }, (r) => {
    eq(r.labels.slice(0, 3).join(','), 'analysis,design-study,pm'); eq(r.result.status, 'stage-done')
    const p = promptOf(r, 'design-study')
    contains(p, 'DESIGN STUDY.'); contains(p, 'read today: a.js calls b.js'); contains(p, 'Build on the analysis above')
    eq(p.indexOf('read today: a.js calls b.js') < p.indexOf('DESIGN STUDY.'), true)
  }],

  ['te: plan-team stage analysis returns exactly the contract keys', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis' } }, (r) => {
    deepEq(Object.keys(r.result).sort(), ['agents', 'analysis', 'design_study', 'next_stage', 'plan', 'spec', 'stage', 'state', 'status', 'stopped_for_decisions', 'task'])
    eq(r.result.task, 'x'); eq(r.result.agents.this_stage, 1); eq(typeof r.result.agents.byModel, 'object'); deepEq(r.result.state.agents, r.result.agents)
  }],
  ['te: plan-team analysis prompt carries the context block and the component choice', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis' } }, (r) => {
    const p = r.calls[0].prompt
    contains(p, `Project: ${template.name}.`); contains(p, 'x'); contains(p, 'ANALYSIS.'); contains(p, 'Do not edit files')
    for (const c of template.components) contains(p, c.name)
    lacks(p, 'Your previous analysis')
  }],
  ['te: plan-team stage analysis without a correction is a fresh reading that replaces the state', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis', state: { analysis: A, agents: { n: 2 } } }, analysisState: 'fresh' }, (r) => {
    eq(r.labels.join(','), 'analysis'); lacks(r.calls[0].prompt, 'Your previous analysis'); lacks(r.calls[0].prompt, A.current_state)
    eq(r.result.analysis.current_state, 'fresh'); eq(r.result.state.analysis.current_state, 'fresh'); eq(r.result.agents.n, 3)
  }],
  ['te: plan-team stage analysis in design mode runs no study', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis', mode: 'design' }, designDecides: true }, (r) => {
    eq(r.labels.join(','), 'analysis'); eq(r.result.status, 'stage-done'); eq(r.result.design_study, null)
  }],
  ['te: plan-team analysis call takes the planners policy and exec.models overrides', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'analysis' } }, async (r) => {
    eq(r.calls[0].model, 'inherit'); eq(r.calls[0].effort, 'high')
    const a = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, stage: 'analysis', models: { architect: 'x' } } })
    eq(a.calls[0].label, 'analysis'); eq(a.calls[0].model, 'x')
    const p = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, stage: 'analysis', models: { planners: 'y' } } })
    eq(p.calls[0].model, 'y')
  }],
  ['te: plan-team explicit stage plan, or any other stage value, analyses first and returns stage plan', 'plan-team', { profile: profileWith({}), exec: { ...PT, stage: 'plan' } }, async (r) => {
    eq(r.labels.join(','), 'analysis,pm,architect'); eq(r.result.status, 'accepted'); eq(r.result.stage, 'plan'); eq(r.result.next_stage, null)
    const o = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, stage: 'build' } })
    eq(o.labels.join(','), 'analysis,pm,architect'); eq(o.result.status, 'accepted'); eq(o.result.stage, 'plan')
  }],
  ['te: plan-team exec.state that is not an object is ignored and the analysis runs', 'plan-team', { profile: profileWith({}), exec: { ...PT, state: 'garbage' } }, (r) => {
    eq(r.labels.join(','), 'analysis,pm,architect'); eq(r.result.status, 'accepted'); eq(r.result.agents.n, 3)
  }],
  ['te: plan-team design mode with no state reads, then studies on the reading, then stops', 'plan-team', { profile: profileWith({}), exec: { ...PT, mode: 'design' }, designDecides: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.labels.join(','), 'analysis,design-study'); eq(r.result.decision_request.question, 'Design decisions')
    eq(r.result.state.analysis.request, 'do x'); eq(r.result.analysis.request, 'do x'); eq(r.result.stage, 'plan'); eq(r.result.next_stage, null)
    eq(Object.keys(r.result.decision_request.context).sort().join(','), 'alternatives,decisions,proposed_model')
    const p = promptOf(r, 'design-study')
    contains(p, 'DESIGN STUDY.'); contains(p, 'read today: a.js calls b.js'); contains(p, 'Build on the analysis above'); matches(p, /under risks/)
    eq(r.result.state.agents.n, 2)
  }],
  ['te: plan-team needs-human returns count agents across launches', 'plan-team', { profile: profileWith({}), exec: { ...PT, state: { analysis: A, agents: { n: 4 } } }, pmDecides: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.agents.n, 5); eq(r.result.agents.this_stage, 1); eq(r.result.state.agents.n, 5)
    const again = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, state: r.result.state, decisions: 'use a', proceed: true }, pmDecides: true })
    eq(again.result.status, 'accepted'); eq(again.labels.join(','), 'pm,architect'); eq(again.result.agents.n, 7); deepEq(again.result.analysis, A)
  }],
  ['te: plan-team string launch whose analysis returns nothing stops, no throw', 'plan-team', { rawArgs: 'add a thing', exec: {}, noAnalysis: true }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Analysis'); eq(r.labels.join(','), 'profile,analysis')
    eq(r.result.stopped_for_decisions, false); eq(r.result.spec, null); eq(r.result.plan, null)
  }],

  // ---- review cost: resume, routing, merge, docs audit, lead files ------------------------
  ['[resume] a relaunched review judges the findings left open, without their old verdicts', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend'], { unresolved: OPEN }) }), reviews: () => [] }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.result.state.reviewClean, true); deepEq(r.result.state.unresolved, [])
    eq(refuterLabels(r).sort().join(','), 'verify:a.py,verify:b.py')
    for (const p of refuterPrompts(r)) { lacks(p, 'OLD-'); lacks(p, '"recheck_reason"'); lacks(p, '"fixed"') }
    contains(refuterPrompts(r).join('\n'), 'open one'); contains(refuterPrompts(r).join('\n'), 'open two')
    const fix = promptOf(r, 'fix r1:backend')
    contains(fix, 'open one'); contains(fix, 'open two'); lacks(fix, 'OLD-'); lacks(fix, '"recheck_reason"')
    eq(recheckLabels(r).length, 2)
  }],
  ['[resume] a finding left open and reported again at the same file and line is judged once', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend'], { unresolved: OPEN }) }), reviews: byLens({ correctness: [{ file: 'backend/a.py', line: 4, severity: 'medium', summary: 'reported again in other words', failure_scenario: 'g' }] }) }, (r) => {
    eq(r.result.status, 'stage-done')
    eq(refuterLabels(r).sort().join(','), 'verify:a.py,verify:b.py'); eq(recheckLabels(r).length, 2)
    const a = fixFindings(r).find((f) => f.file === 'backend/a.py')
    eq(a.summary, 'open one'); deepEq(a.also_reported, [{ lens: 'correctness', severity: 'medium', summary: 'reported again in other words', failure_scenario: 'g' }])
    eq(fixFindings(r).length, 2); eq(occurrences(promptOf(r, 'fix r1:backend'), '"failure_scenario": "g"'), 1)
  }],
  ['[resume] a review launch with no open findings and silent reviewers ends clean with no refuter', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend'], { unresolved: [] }) }), reviews: () => [] }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.result.state.reviewClean, true); notIncludes(r.types, 'refuter')
  }],
  ['[routing] an absolute path under a frontend path is fixed by frontend, whatever the order of exec.components', 'dev-team', { profile: profileWith({}), exec: T2R({ components: ['backend', 'frontend'], state: reviewState(['backend', 'frontend']) }), reviews: byLens({ correctness: [{ file: '/home/dev/work/shop/frontend/src/App.tsx', line: 12, severity: 'medium', summary: 's', failure_scenario: 'f' }] }) }, async (r) => {
    includes(r.labels, 'fix r1:frontend'); notIncludes(r.labels, 'fix r1:backend')
    const o = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ components: ['frontend', 'backend'], state: reviewState(['frontend', 'backend']) }), reviews: byLens({ correctness: [{ file: '/home/dev/work/shop/frontend/src/App.tsx', line: 12, severity: 'medium', summary: 's', failure_scenario: 'f' }] }) })
    includes(o.labels, 'fix r1:frontend'); notIncludes(o.labels, 'fix r1:backend')
    const d = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ components: ['backend', 'frontend'], state: reviewState(['backend', 'frontend']) }), reviews: byLens({ correctness: [{ file: '/home/dev/work/shop/docs/design.md', line: 3, severity: 'low', summary: 's', failure_scenario: 'f' }] }) })
    includes(d.labels, 'fix r1:docs'); notIncludes(d.labels, 'fix r1:backend')
  }],
  ['[routing] the longest matching path wins; a path matching nothing goes to the first of exec.components', 'dev-team', { profile: SHORT, exec: T2R({ components: ['backend', 'frontend'], state: reviewState(['backend', 'frontend']) }), reviews: byLens({ correctness: [{ file: '/home/dev/src/shop/web/src/a.ts', line: 2, severity: 'medium', summary: 's', failure_scenario: 'f' }] }) }, async (r) => {
    includes(r.labels, 'fix r1:frontend'); notIncludes(r.labels, 'fix r1:backend')
    const short = await runScenario(wf('dev-team'), { profile: SHORT, exec: T2R({ components: ['frontend', 'backend'], state: reviewState(['frontend', 'backend']) }), reviews: byLens({ correctness: [{ file: '/home/dev/src/shop/src/b.py', line: 2, severity: 'medium', summary: 's', failure_scenario: 'f' }] }) })
    includes(short.labels, 'fix r1:backend'); notIncludes(short.labels, 'fix r1:frontend')
    const none = (order) => runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ components: order, state: reviewState(order) }), reviews: byLens({ correctness: [{ file: '/opt/elsewhere/z.py', line: 1, severity: 'medium', summary: 's', failure_scenario: 'f' }] }) })
    const fb = await none(['frontend', 'backend']); includes(fb.labels, 'fix r1:frontend'); notIncludes(fb.labels, 'fix r1:backend')
    const bf = await none(['backend', 'frontend']); includes(bf.labels, 'fix r1:backend'); notIncludes(bf.labels, 'fix r1:frontend')
  }],
  // Changed expectation (0.6.0): the lens of the leading copy closes the merged finding, in place of a refuter recheck.
  ['[merge] two lenses on one file and line: one refutation, one fix item, one closing call, both summaries, highest severity', 'dev-team', { profile: profileWith({}), exec: T2R({ refute_votes_high: 3, state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'medium', summary: 'missing guard on the empty list', failure_scenario: 'f1' }], security: [{ file: 'backend/x.py', line: 7, severity: 'high', summary: 'unvalidated input reaches the query', failure_scenario: 'f2' }] }) }, async (r) => {
    eq(r.result.status, 'stage-done')
    eq(refuterLabels(r).join(','), 'verify:x.py v1,verify:x.py v2,verify:x.py v3')
    for (const p of refuterPrompts(r)) { contains(p, 'missing guard on the empty list'); contains(p, 'unvalidated input reaches the query') }
    const fix = promptOf(r, 'fix r1:backend')
    contains(fix, 'missing guard on the empty list'); contains(fix, 'unvalidated input reaches the query'); contains(fix, 'f1'); contains(fix, 'f2')
    eq(closeLabels(r).join(','), 'close:security r1'); deepEq(recheckLabels(r), [])
    const [f] = fixFindings(r)
    // The most severe copy leads, so the scenario the refuters and the closing lens judge first is the one its severity comes from.
    eq(fixFindings(r).length, 1); eq(f.severity, 'high'); eq(f.lens, 'correctness, security'); eq(f.summary, 'unvalidated input reaches the query'); eq(f.failure_scenario, 'f2')
    deepEq(f.also_reported, [{ lens: 'correctness', severity: 'medium', summary: 'missing guard on the empty list', failure_scenario: 'f1' }])
    const low = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ refute_votes_high: 3, state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'medium', summary: 'a', failure_scenario: 'f1' }], 'stack:python': [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'b', failure_scenario: 'f2' }] }) })
    eq(refuterLabels(low).join(','), 'verify:x.py'); eq(fixFindings(low)[0].severity, 'medium'); eq(fixFindings(low)[0].lens, 'correctness, python')
    const single = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'medium', summary: 'a', failure_scenario: 'f1' }] }) })
    eq(Object.keys(fixFindings(single)[0]).includes('also_reported'), false)
  }],
  // Changed expectation (0.6.0): each of the two lenses closes its own finding, in place of two rechecks.
  ['[merge] absolute and relative spellings merge; two lines stay apart; no-line findings keep the old rule', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'medium', summary: 'a', failure_scenario: 'f1' }], security: [{ file: '/home/dev/shop/backend/x.py', line: 7, severity: 'medium', summary: 'b', failure_scenario: 'f2' }] }) }, async (r) => {
    eq(refuterLabels(r).join(','), 'verify:x.py'); eq(fixFindings(r).length, 1); eq(fixFindings(r)[0].file, 'backend/x.py')
    const go = (table) => runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens(table) })
    const lines = await go({ correctness: [{ file: 'backend/x.py', line: 10, severity: 'medium', summary: 'a', failure_scenario: 'f' }], security: [{ file: 'backend/x.py', line: 11, severity: 'medium', summary: 'a', failure_scenario: 'f' }] })
    eq(refuterLabels(lines).length, 2); eq(fixFindings(lines).length, 2)
    eq(closeLabels(lines).sort().join(','), 'close:correctness r1,close:security r1'); deepEq(recheckLabels(lines), [])
    const prefix = 'the handler never closes the session when'
    const same = await go({ correctness: [{ file: 'backend/x.py', severity: 'medium', summary: `${prefix} the request fails`, failure_scenario: 'f' }], security: [{ file: 'backend/x.py', severity: 'medium', summary: `${prefix} the client hangs up`, failure_scenario: 'f' }] })
    eq(refuterLabels(same).length, 1); eq(fixFindings(same)[0].summary, `${prefix} the request fails`)
    deepEq(fixFindings(same)[0].also_reported, [{ lens: 'security', severity: 'medium', summary: `${prefix} the client hangs up`, failure_scenario: 'f' }])
    const differ = await go({ correctness: [{ file: 'backend/x.py', severity: 'medium', summary: 'one thing', failure_scenario: 'f' }], security: [{ file: 'backend/x.py', severity: 'medium', summary: 'another thing', failure_scenario: 'f' }] })
    eq(refuterLabels(differ).length, 2)
    const spelled = await go({ correctness: [{ file: 'backend/x.py', severity: 'medium', summary: 'one thing', failure_scenario: 'f' }], security: [{ file: '/home/dev/shop/backend/x.py', severity: 'medium', summary: 'one thing', failure_scenario: 'f' }] })
    eq(refuterLabels(spelled).length, 2)
    // A short component path that also occurs in the directories above the repository.
    const twice = await runScenario(wf('dev-team'), { profile: SHORT, exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'src/b.py', line: 2, severity: 'medium', summary: 'a', failure_scenario: 'f' }], security: [{ file: '/home/dev/src/shop/src/b.py', line: 2, severity: 'medium', summary: 'b', failure_scenario: 'f' }] }) })
    eq(refuterLabels(twice).length, 1); eq(fixFindings(twice)[0].lens, 'correctness, security')
  }],
  ['[merge] review-team: each confirmed and each refuted finding once, with its lenses', 'review-team', { profile: profileWith({}), exec: { base: 'origin/main', lenses: ['correctness', 'security'], components: ['backend'], plugin_root: '/plug' }, reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'a', failure_scenario: 'f1' }], security: [{ file: '/home/dev/shop/backend/x.py', line: 7, severity: 'medium', summary: 'b', failure_scenario: 'f2' }] }) }, async (r) => {
    eq(r.result.status, 'not-ready'); eq(r.result.confirmed.length, 1); eq(r.result.refuted.length, 0); eq(refuterLabels(r).length, 1)
    const [c] = r.result.confirmed
    eq(c.lens, 'correctness, security'); eq(c.severity, 'medium'); eq(c.summary, 'b'); eq(c.file, 'backend/x.py'); deepEq(c.also_reported, [{ lens: 'correctness', severity: 'low', summary: 'a', failure_scenario: 'f1' }])
    const ref = await runScenario(wf('review-team'), { profile: profileWith({}), exec: { base: 'origin/main', lenses: ['correctness', 'security'], components: ['backend'], plugin_root: '/plug' }, refuteAll: true, reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'a', failure_scenario: 'f1' }], security: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'b', failure_scenario: 'f2' }] }) })
    eq(ref.result.status, 'accepted'); eq(ref.result.refuted.length, 1); eq(ref.result.confirmed.length, 0); eq(ref.result.refuted[0].lens, 'correctness, security')
  }],
  ['[merge] the path reduction and merge code is the same text in both scripts', 'review-team', { profile: profileWith({}), exec: { base: 'origin/main', lenses: ['correctness'], components: ['backend'], plugin_root: '/plug' }, cleanReview: true }, () => {
    const d = sharedBlock('dev-team')
    eq(sharedBlock('review-team'), d); contains(d, 'const repoPath ='); contains(d, 'const mergeFindings =')
  }],
  ['[docs] an audit that returns nothing is reported as not audited, and QA still runs', 'dev-team', { profile: profileWith({}), exec: { ...T2, skip: ['pm', 'architect', 'consult', 'crosscheck'] }, cleanReview: true, auditNothing: true }, (r) => {
    eq(r.result.status, 'accepted'); includes(r.labels, 'docs:audit'); includes(r.labels, 'qa'); notIncludes(r.labels, 'docs:fix')
    eq(r.result.docs.audited, false); eq(r.result.summary.docs_audited, false); eq(r.result.state.docs.audited, false)
    const slice = r.result.commit_plan.find((s) => s.title.startsWith('docs:'))
    eq(slice.rationale, 'docs writer, not audited')
  }],
  ['[docs] an audit that returns a list, empty or not, is reported as audited', 'dev-team', { profile: profileWith({}), exec: { ...T2, skip: ['pm', 'architect', 'consult', 'crosscheck'] }, cleanReview: true, auditEmpty: true }, async (r) => {
    eq(r.result.status, 'accepted'); notIncludes(r.labels, 'docs:fix')
    eq(r.result.docs.audited, true); eq(r.result.summary.docs_audited, true)
    eq(r.result.commit_plan.find((s) => s.title.startsWith('docs:')).rationale, 'docs writer, audited')
    const fixed = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, skip: ['pm', 'architect', 'consult', 'crosscheck'] }, cleanReview: true })
    includes(fixed.labels, 'docs:fix'); eq(fixed.result.docs.audited, true); eq(fixed.result.summary.docs_audited, true)
    eq(fixed.result.commit_plan.find((s) => s.title.startsWith('docs:')).rationale, 'docs writer, audited')
  }],
  ['[scope] exec.lead_files are allowed in the build, review and finish stages and named to QA', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build', lead_files: LEAD }, changed: CHANGED }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(r.labels.some((l) => l.includes('-scope')), false)
    contains(promptOf(r, 'verify:build'), "'.gitignore' 'docs/plans/'")
    const v = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'review', lead_files: LEAD, state: r.result.state }, changed: CHANGED })
    eq(v.result.status, 'stage-done'); includes(v.labels, 'verify:fix r1'); eq(v.labels.some((l) => l.includes('-scope')), false)
    const f = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', lead_files: LEAD, state: v.result.state }, changed: CHANGED, teBugs: true })
    eq(f.result.status, 'accepted'); includes(f.labels, 'verify:tests'); eq(f.labels.some((l) => l.includes('-scope')), false)
    const qa = promptOf(f, 'qa')
    matches(qa, /Allowed paths for the scope gate: .*\.gitignore docs\/plans\//); contains(qa, 'the lead changed .gitignore docs/plans/ itself')
  }],
  ['[scope] without exec.lead_files the same files are out of scope in every stage', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build' }, changed: CHANGED }, async (r) => {
    includes(r.labels, 'verify:build-scope:backend'); includes(r.labels, 'verify:build-scope:docs')
    contains(promptOf(r, 'verify:build-scope:backend'), 'edited outside the allowed paths: .gitignore')
    const v = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'review', state: r.result.state }, changed: CHANGED })
    includes(v.labels, 'verify:fix r1-scope:backend')
    const f = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: v.result.state }, changed: CHANGED, teBugs: true })
    includes(f.labels, 'verify:tests-scope:backend'); lacks(promptOf(f, 'qa'), '.gitignore'); lacks(promptOf(f, 'qa'), 'the lead changed')
  }],
  ['[scope] a file outside every allowed path and not in exec.lead_files is still sent back', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build', lead_files: LEAD }, changed: [...CHANGED, 'Makefile'] }, (r) => {
    includes(r.labels, 'verify:build-scope:backend'); notIncludes(r.labels, 'verify:build-scope:docs')
    const p = promptOf(r, 'verify:build-scope:backend')
    contains(p, 'edited outside the allowed paths: Makefile'); lacks(p, 'outside the allowed paths: .gitignore')
    // The file may be the user's own uncommitted work.
    contains(p, 'If you made this edit, take it back by an edit, never from version control, unless the brief requires it. If you did not make it, leave the file alone. Say under deviations which it was.'); lacks(p, 'Revert it')
  }],
  // Challenger: the refuter's rule is "the finding stands only if the failure scenario is
  // reachable", and the closing lens is asked whether "the failure scenario is no longer reachable".
  // A merged finding takes the highest severity, so it must also show the scenario that
  // severity belongs to; otherwise a high copy is judged and closed on a lower copy's scenario.
  // Changed expectation (0.6.0): the closing prompt of the leading lens takes the place of the recheck's.
  ['[merge] a merged finding shows the refuter, the fix and the closing lens the scenario of every copy', 'dev-team', { profile: profileWith({}), exec: T2R({ refute_votes_high: 3, state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'naming is unclear', failure_scenario: 'LOW-SCENARIO a reader misreads the name' }], security: [{ file: 'backend/x.py', line: 7, severity: 'high', summary: 'unvalidated input reaches the query', failure_scenario: 'HIGH-SCENARIO a crafted id drops the table', suggested_fix: 'HIGH-FIX bind the parameter' }] }) }, (r) => {
    eq(refuterLabels(r).join(','), 'verify:x.py v1,verify:x.py v2,verify:x.py v3')
    for (const p of refuterPrompts(r)) contains(p, 'HIGH-SCENARIO a crafted id drops the table')
    contains(promptOf(r, 'fix r1:backend'), 'HIGH-SCENARIO a crafted id drops the table')
    contains(promptOf(r, 'fix r1:backend'), 'HIGH-FIX bind the parameter')
    eq(closeLabels(r).join(','), 'close:security r1'); deepEq(recheckLabels(r), [])
    contains(promptOf(r, 'close:security r1'), 'HIGH-SCENARIO a crafted id drops the table'); contains(promptOf(r, 'close:security r1'), 'LOW-SCENARIO a reader misreads the name')
  }],
  // One lens closes every copy of a merged finding, so a rebuttal of its own scenario alone must
  // not withdraw the defect another lens raised on that line.
  ['[merge] the closing lens withdraws a merged finding only when the rebuttal holds for every scenario', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'medium', summary: 'missing guard on the empty list', failure_scenario: 'EMPTY-LIST' }], security: [{ file: 'backend/x.py', line: 7, severity: 'high', summary: 'unvalidated input', failure_scenario: 'INPUT' }] }) }, (r) => {
    eq(closeLabels(r).join(','), 'close:security r1')
    const lines = promptOf(r, 'close:security r1').split('\n')
    const rule = (start) => lines.find((l) => l.startsWith(start)) || ''
    contains(rule('- `withdrawn`'), 'for every scenario, those under also_reported included')
    contains(rule('- `fixed`'), 'those under also_reported included')
    contains(rule('A finding with also_reported'), 'When one of them still stands, answer `not_fixed` and name it')
  }],
  // Challenger: a lead that writes one file as a string must not have that file sent to a dev
  // as "edited outside the allowed paths ... take it back by an edit": either it is taken as one path, or
  // the run stops before any dev is told to take it back.
  ['[scope] exec.lead_files written as one string never sends the lead\'s file to a dev to revert', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build', lead_files: '.gitignore' }, changed: ['backend/x.py', '.gitignore'] }, (r) => {
    eq(r.labels.some((l) => l.includes('-scope')), false)
  }],
  ['[scope] exec.lead_files as one string is one allowed path; a value that is not a path or a list of paths stops the launch', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build', lead_files: '.gitignore' }, changed: ['backend/x.py', '.gitignore', 'Makefile'] }, async (r) => {
    eq(r.result.status, 'stage-done'); contains(promptOf(r, 'verify:build'), "'.gitignore'")
    const p = promptOf(r, 'verify:build-scope:backend')
    contains(p, 'edited outside the allowed paths: Makefile'); lacks(p, 'outside the allowed paths: .gitignore')
    for (const bad of [42, { path: '.gitignore' }, ['.gitignore', 7]]) {
      const err = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'build', lead_files: bad }, changed: ['backend/x.py'] }).then(() => null, (e) => e)
      if (!err) throw new Error(`expected exec.lead_files ${JSON.stringify(bad)} to stop the launch`)
      matches(err.message, /exec\.lead_files must be a path or a list of paths/)
    }
  }],
  ['[merge] the most severe copy leads wherever it was reported, and every other copy keeps its scenario and fix', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'a', failure_scenario: 'fa', suggested_fix: 'FIX-A' }], security: [{ file: '/home/dev/shop/backend/x.py', line: 7, severity: 'high', summary: 'b', failure_scenario: 'fb' }], 'stack:python': [{ file: 'backend/x.py', line: 7, severity: 'high', summary: 'c', failure_scenario: 'fc' }] }) }, (r) => {
    const [f] = fixFindings(r)
    eq(fixFindings(r).length, 1); eq(f.summary, 'b'); eq(f.severity, 'high'); eq(f.file, 'backend/x.py'); eq(f.lens, 'correctness, security, python')
    deepEq(f.also_reported, [
      { lens: 'correctness', severity: 'low', summary: 'a', failure_scenario: 'fa', suggested_fix: 'FIX-A' },
      { lens: 'python', severity: 'high', summary: 'c', failure_scenario: 'fc' },
    ])
    contains(promptOf(r, 'fix r1:backend'), 'FIX-A')
  }],
  // Reviewer: an exact file path in the profile (Dockerfile, README.md) is also the name of a
  // file inside a component; it must not take a component's file away from its dev.
  ['[routing] a component\'s Dockerfile or README.md goes to the component; the root ones go to devops and docs', 'dev-team', { profile: profileWith({}), exec: T2R({ components: ['backend', 'frontend'], state: reviewState(['backend', 'frontend']) }), reviews: byLens({ correctness: [{ file: '/srv/shop/backend/Dockerfile', line: 3, severity: 'medium', summary: 's', failure_scenario: 'f' }], security: [{ file: '/srv/shop/frontend/README.md', line: 5, severity: 'medium', summary: 's', failure_scenario: 'f' }] }) }, async (r) => {
    includes(r.labels, 'fix r1:backend'); includes(r.labels, 'fix r1:frontend'); notIncludes(r.labels, 'fix r1:devops'); notIncludes(r.labels, 'fix r1:docs')
    contains(promptOf(r, 'fix r1:backend'), '/srv/shop/backend/Dockerfile'); contains(promptOf(r, 'fix r1:frontend'), '/srv/shop/frontend/README.md')
    const root = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ components: ['backend', 'frontend'], state: reviewState(['backend', 'frontend']) }), reviews: byLens({ correctness: [{ file: '/srv/shop/Dockerfile', line: 3, severity: 'medium', summary: 's', failure_scenario: 'f' }], security: [{ file: '/srv/shop/README.md', line: 5, severity: 'medium', summary: 's', failure_scenario: 'f' }] }) })
    includes(root.labels, 'fix r1:devops'); includes(root.labels, 'fix r1:docs'); notIncludes(root.labels, 'fix r1:backend'); notIncludes(root.labels, 'fix r1:frontend')
  }],
  // Changed expectation (0.6.0): the two lenses close the two findings, in place of two rechecks.
  ['[merge] the root Dockerfile and a component\'s Dockerfile at the same line are two findings', 'dev-team', { profile: profileWith({}), exec: T2R({ components: ['backend', 'frontend'], state: reviewState(['backend', 'frontend']) }), reviews: byLens({ correctness: [{ file: 'Dockerfile', line: 3, severity: 'medium', summary: 'root image runs as root', failure_scenario: 'f1' }], security: [{ file: '/srv/shop/backend/Dockerfile', line: 3, severity: 'medium', summary: 'backend image pins no digest', failure_scenario: 'f2' }] }) }, (r) => {
    eq(refuterLabels(r).length, 2); eq(fixFindings(r).length, 2)
    eq(closeLabels(r).sort().join(','), 'close:correctness r1,close:security r1'); deepEq(recheckLabels(r), [])
    eq(fixFindings(r).some((f) => 'also_reported' in f), false)
    contains(promptOf(r, 'fix r1:devops'), 'root image runs as root'); lacks(promptOf(r, 'fix r1:devops'), 'backend image pins no digest')
    contains(promptOf(r, 'fix r1:backend'), 'backend image pins no digest'); lacks(promptOf(r, 'fix r1:backend'), 'root image runs as root')
  }],
  // Reviewer: where the cut is a guess, the merged finding must still name a file a reviewer
  // wrote, so the refuter, the fix and the recheck read the right one.
  ['[merge] a merged finding names a file a reviewer wrote: the relative spelling, else the leading copy\'s own', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: '/srv/shop/backend/backend/settings.py', line: 10, severity: 'medium', summary: 'a', failure_scenario: 'f1' }], security: [{ file: '/srv/shop/backend/backend/settings.py', line: 10, severity: 'high', summary: 'b', failure_scenario: 'f2' }] }) }, async (r) => {
    eq(refuterLabels(r).length, 1); eq(fixFindings(r).length, 1); includes(r.labels, 'fix r1:backend')
    const [f] = fixFindings(r)
    eq(f.file, '/srv/shop/backend/backend/settings.py'); eq(f.summary, 'b')
    deepEq(f.also_reported, [{ lens: 'correctness', severity: 'medium', summary: 'a', failure_scenario: 'f1' }])
    for (const p of refuterPrompts(r)) lacks(p, '"file": "backend/settings.py"')
    const mixed = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'a', failure_scenario: 'f1' }], security: [{ file: '/srv/shop/backend/x.py', line: 7, severity: 'high', summary: 'b', failure_scenario: 'f2' }] }) })
    const [m] = fixFindings(mixed)
    eq(m.file, 'backend/x.py'); eq(m.summary, 'b')
    deepEq(m.also_reported, [{ lens: 'correctness', severity: 'low', summary: 'a', failure_scenario: 'f1' }])
    const led = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'high', summary: 'a', failure_scenario: 'f1' }], security: [{ file: '/srv/shop/backend/x.py', line: 7, severity: 'low', summary: 'b', failure_scenario: 'f2' }] }) })
    deepEq(fixFindings(led)[0].also_reported, [{ lens: 'security', severity: 'low', summary: 'b', failure_scenario: 'f2', file: '/srv/shop/backend/x.py' }])
  }],
  ['[merge] review-team routes nothing but shows the same merged file and locations', 'review-team', { profile: profileWith({}), exec: { base: 'origin/main', lenses: ['correctness', 'security'], components: ['backend', 'frontend'], plugin_root: '/plug' }, reviews: byLens({ correctness: [{ file: 'Dockerfile', line: 3, severity: 'medium', summary: 'a', failure_scenario: 'f1' }, { file: '/srv/shop/backend/backend/settings.py', line: 10, severity: 'low', summary: 'c', failure_scenario: 'f3' }], security: [{ file: '/srv/shop/backend/Dockerfile', line: 3, severity: 'medium', summary: 'b', failure_scenario: 'f2' }, { file: '/srv/shop/backend/backend/settings.py', line: 10, severity: 'medium', summary: 'd', failure_scenario: 'f4' }] }) }, (r) => {
    eq(r.result.confirmed.length, 3); eq(refuterLabels(r).length, 3)
    deepEq(r.result.confirmed.map((c) => c.file).sort(), ['/srv/shop/backend/Dockerfile', '/srv/shop/backend/backend/settings.py', 'Dockerfile'])
    eq(r.result.confirmed.find((c) => c.summary === 'd').lens, 'correctness, security')
  }],

  // ---- test engineer: review cost, gaps the dev scenarios leave open -----------------------
  // The state a review stop actually leaves (outcome, close_reason) is the state the
  // lead relaunches with; the open findings must be judged again from it, without those fields.
  // Changed expectation (0.6.0): the finder left it open and closes it in the next launch, in place of the refuter.
  ['te: [resume] a review stopped with open findings, relaunched with its own state, judges them again', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/a.py', line: 4, severity: 'medium', summary: 'still open after the fix', failure_scenario: 'f1' }] }), notFixed: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.state.unresolved.length, 1); eq(r.result.state.unresolved[0].outcome, 'not_fixed'); eq(r.result.state.unresolved[0].close_reason, 'not_fixed reason')
    const again = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ state: r.result.state }), reviews: () => [] })
    eq(again.result.status, 'stage-done'); eq(again.result.state.reviewClean, true); deepEq(again.result.state.unresolved, [])
    eq(refuterLabels(again).join(','), 'verify:a.py')
    const p = refuterPrompts(again)[0]
    contains(p, 'still open after the fix'); lacks(p, '"fixed"'); lacks(p, '"recheck_reason"'); lacks(p, '"verdict_reason"'); lacks(p, '"refuted"'); lacks(p, '"id"'); lacks(p, '"outcome"'); lacks(p, '"close_reason"')
    includes(again.labels, 'fix r1:backend'); eq(closeLabels(again).join(','), 'close:correctness r1'); deepEq(recheckLabels(again), [])
  }],
  ['te: [resume] escalations and open findings are both judged in round 1, and one at the same line is judged once', 'dev-team', { profile: profileWith({}), exec: T2R({ refute_votes_high: 3, state: reviewState(['backend'], { unresolved: OPEN, escalated: [{ file: 'backend/a.py', line: 4, severity: 'high', summary: 'challenger escalation', failure_scenario: 'esc', lens: 'backend-challenge' }, { file: 'backend/c.py', line: 2, severity: 'medium', summary: 'other escalation', failure_scenario: 'esc2', lens: 'backend-challenge' }] }) }), reviews: () => [] }, (r) => {
    eq(r.result.status, 'stage-done'); deepEq(r.result.state.escalated, [])
    // a.py:4 is one defect (escalation high + open medium): three votes; b.py and c.py one each.
    eq(refuterLabels(r).sort().join(','), 'verify:a.py v1,verify:a.py v2,verify:a.py v3,verify:b.py,verify:c.py')
    const a = fixFindings(r).find((f) => f.file === 'backend/a.py')
    eq(fixFindings(r).length, 3); eq(a.severity, 'high'); eq(a.summary, 'challenger escalation'); eq(a.lens.split(', ').sort().join(', '), 'backend-challenge, correctness')
    deepEq(a.also_reported, [{ lens: 'correctness', severity: 'medium', summary: 'open one', failure_scenario: 'f1' }])
    eq(recheckLabels(r).length, 3)
  }],
  ['te: [resume] open findings the refuters now reject leave the review clean with no fix', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend'], { unresolved: OPEN }) }), reviews: () => [], refuteAll: true }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.result.state.reviewClean, true); deepEq(r.result.state.unresolved, [])
    eq(refuterLabels(r).length, 2); eq(r.labels.some((l) => l.startsWith('fix r')), false); eq(recheckLabels(r).length, 0)
  }],
  // An open finding that was already a merge keeps its lenses once and every copy when a lens
  // it already names reports it again.
  ['te: [resume] a merged open finding reported again keeps each lens once and every copy', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend'], { unresolved: [{ file: 'backend/x.py', line: 7, severity: 'medium', summary: 'first', failure_scenario: 'f1', lens: 'correctness, security', also_reported: [{ lens: 'security', severity: 'low', summary: 'second', failure_scenario: 'f2' }], refuted: false, verdict_reason: 'OLD-V', fixed: false, recheck_reason: 'OLD-R' }] }) }), reviews: byLens({ security: [{ file: '/srv/shop/backend/x.py', line: 7, severity: 'low', summary: 'third', failure_scenario: 'f3' }] }) }, (r) => {
    eq(refuterLabels(r).join(','), 'verify:x.py')
    const [f] = fixFindings(r)
    eq(fixFindings(r).length, 1); eq(f.lens, 'correctness, security'); eq(f.file, 'backend/x.py'); eq(f.summary, 'first')
    deepEq(f.also_reported, [{ lens: 'security', severity: 'low', summary: 'second', failure_scenario: 'f2' }, { lens: 'security', severity: 'low', summary: 'third', failure_scenario: 'f3', file: '/srv/shop/backend/x.py' }])
    lacks(promptOf(r, 'fix r1:backend'), 'OLD-')
  }],
  // Line 0 is "no line": the old rule (file and first 40 characters of the summary) applies.
  ['te: [merge] line 0 is treated as no line', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 0, severity: 'medium', summary: 'one thing', failure_scenario: 'f' }], security: [{ file: 'backend/x.py', line: 0, severity: 'medium', summary: 'another thing', failure_scenario: 'f' }] }) }, async (r) => {
    eq(refuterLabels(r).length, 2); eq(fixFindings(r).length, 2)
    const same = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 0, severity: 'medium', summary: 'one thing', failure_scenario: 'f' }], security: [{ file: 'backend/x.py', severity: 'medium', summary: 'one thing', failure_scenario: 'g' }] }) })
    eq(refuterLabels(same).length, 1); eq(fixFindings(same)[0].lens, 'correctness, security')
  }],
  ['te: [merge] review-team gives a merged finding with a high copy refute_votes_high votes', 'review-team', { profile: profileWith({}), exec: { base: 'origin/main', lenses: ['correctness', 'security'], components: ['backend'], refute_votes_high: 3, plugin_root: '/plug' }, reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: 'a', failure_scenario: 'f1' }], security: [{ file: '/srv/shop/backend/x.py', line: 7, severity: 'high', summary: 'b', failure_scenario: 'f2' }] }) }, (r) => {
    eq(refuterLabels(r).join(','), 'verify:x.py v1,verify:x.py v2,verify:x.py v3')
    for (const p of refuterPrompts(r)) { contains(p, 'f1'); contains(p, 'f2') }
    eq(r.result.confirmed.length, 1); eq(r.result.confirmed[0].severity, 'high'); eq(r.result.confirmed[0].file, 'backend/x.py')
  }],
  // exec.lead_files is passed on every launch and never saved in state: a later launch without
  // it treats the same files as out of scope again.
  ['te: [scope] exec.lead_files is not saved in state: a later launch without it sends the files back', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build', lead_files: LEAD }, changed: CHANGED }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(JSON.stringify(r.result.state).includes('lead_files'), false); eq(JSON.stringify(r.result.state).includes('.gitignore'), false)
    const v = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'review', state: r.result.state }, changed: CHANGED })
    includes(v.labels, 'verify:fix r1-scope:backend'); contains(promptOf(v, 'verify:fix r1-scope:backend'), 'edited outside the allowed paths: .gitignore')
  }],
  ['te: [scope] an empty exec.lead_files list behaves as if absent', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'build', lead_files: [] }, changed: CHANGED }, (r) => {
    eq(r.result.status, 'stage-done'); includes(r.labels, 'verify:build-scope:backend')
    contains(promptOf(r, 'verify:build-scope:backend'), 'edited outside the allowed paths: .gitignore')
  }],
  // No audit was due (docs skipped): docs_audited is neither true nor false.
  ['te: [docs] with no docs pass, the summary does not claim an audit either way', 'dev-team', { profile: profileWith({}), exec: T2, cleanReview: true }, (r) => {
    eq(r.result.status, 'accepted'); notIncludes(r.labels, 'docs:audit'); eq(r.result.summary.docs_audited, null)
    eq(r.result.commit_plan.some((s) => s.title.startsWith('docs:')), false)
  }],
  // A finish relaunch after an unaudited docs pass keeps reporting it as not audited.
  ['te: [docs] not audited survives in state for the lead to see', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'finish', skip: ['pm', 'architect', 'consult', 'crosscheck'], state: reviewState(['backend'], { reviewClean: true }) }, auditNothing: true }, (r) => {
    eq(r.result.status, 'accepted'); includes(r.labels, 'qa'); eq(r.result.state.docs.audited, false); eq(r.result.summary.docs_audited, false)
    eq(r.result.commit_plan.find((s) => s.title.startsWith('docs:')).rationale, 'docs writer, not audited')
  }],

  // ---- the review exchange: cold read, second look, the finder's close, a verdict per round ----
  ['[exchange] the cold read holds no report and no brief; the second look adds the reports and the lens\'s own findings', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ briefs: { backend: 'BRIEF-TEXT' }, plan: WITH_SQL }) }), reviews: byLens(TWO) }, (r) => {
    eq(r.result.status, 'stage-done')
    for (const piece of ['correctness', 'security', 'stack:python', 'stack:fastapi', 'sql']) {
      const cold = r.labels.filter((l) => l === `review:${piece} r1`); const second = r.labels.filter((l) => l === `reread:${piece} r1`)
      eq(cold.length, 1); eq(second.length, 1); eq(r.labels.indexOf(cold[0]) < r.labels.indexOf(second[0]), true)
      const p = promptOf(r, cold[0])
      for (const absent of ['Dev reports', 'REPORT-SUMMARY', 'REPORT-REBUTTAL', 'BRIEF-TEXT', 'Functional spec']) lacks(p, absent)
      for (const present of ['Task:\nsmall', '`git diff origin/main` and `git status`', 'read the untracked files git status lists']) contains(p, present)
      contains(promptOf(r, second[0]), 'Dev reports:\n'); contains(promptOf(r, second[0]), 'REPORT-REBUTTAL'); lacks(promptOf(r, second[0]), 'BRIEF-TEXT')
      contains(promptOf(r, second[0]), 'Nothing above can be withdrawn or changed')
    }
    contains(promptOf(r, 'reread:correctness r1'), 'DEFECT-A'); lacks(promptOf(r, 'reread:correctness r1'), 'DEFECT-B')
    contains(promptOf(r, 'reread:security r1'), 'DEFECT-B'); lacks(promptOf(r, 'reread:security r1'), 'DEFECT-A')
    for (const step of ['review', 'reread']) contains(promptOf(r, `${step}:stack:python r1`), 'load conclave:stack-python with the Skill tool')
    for (const p of refuterPrompts(r)) { lacks(p, 'Dev reports'); lacks(p, 'REPORT-'); lacks(p, 'BRIEF-TEXT') }
  }],
  ['[exchange] the goals and the acceptance criteria reach every reviewer and refuter, as a list or as one string', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ spec: { summary: 's', goals: ['GOAL-1', 'GOAL-2'], acceptance: ['CRITERION-1'] } }) }), reviews: byLens(TWO) }, async (r) => {
    eq(r.result.status, 'stage-done')
    const judges = (run) => run.calls.filter((c) => /^(review|reread|close|verify):/.test(c.label) && c.type !== 'verifier')
    eq(judges(r).some((c) => c.label.startsWith('close:')) && judges(r).some((c) => c.type === 'refuter'), true)
    for (const c of judges(r)) contains(c.prompt, 'Functional spec (approved by the user; judge the change against it):\nGoals:\n- GOAL-1\n- GOAL-2\n\nAcceptance criteria:\n- CRITERION-1\n\n')
    const typed = await exchange({ spec: { goals: 'GOAL as typed', acceptance: [] } }, { reviews: byLens(TWO) })
    for (const c of judges(typed)) contains(c.prompt, 'Goals:\nGOAL as typed\n\nAcceptance criteria:\n(none)\n\n')
    for (const spec of [null, { summary: 's' }, { goals: [], acceptance: '' }]) for (const c of judges(await exchange({ spec }, { reviews: byLens(TWO) }))) lacks(c.prompt, 'Functional spec')
  }],
  ['[exchange] what a second look adds is judged like a cold finding, and it withdraws none', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'reread:correctness r1': { verdict: 'approve', findings: [], closed: [{ id: 'F1', outcome: 'withdrawn', reason: 'never mind' }] }, 'reread:security r1': { verdict: 'approve', findings: [{ ...B1, id: 'F9', outcome: 'fixed', close_reason: 'stale' }] } } }, (r) => {
    eq(r.result.status, 'stage-done'); eq(refuterLabels(r).sort().join(','), 'verify:a.py,verify:b.py')
    for (const p of refuterPrompts(r)) { lacks(p, '"F9"'); lacks(p, 'stale') }
    deepEq(fixFindings(r).map((f) => [f.id, f.summary, f.lens, f.finder]), [['F1', 'DEFECT-A', 'correctness', 'correctness'], ['F2', 'DEFECT-B', 'security', 'security']])
    const v = verdictOf(r, 1)
    eq(v.verdict, 'converged'); deepEq(v.lenses, { correctness: 'approve', security: 'approve', python: 'approve', fastapi: 'approve' })
    deepEq(v.counts, { ...ZERO, raised_cold: 1, raised_with_reports: 1, confirmed: 2, fixed: 2 })
  }],
  ['[exchange] a clean review: two calls per lens, no refuter, one converged verdict', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), cleanReview: true }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.calls.length, 8); notIncludes(r.types, 'refuter'); eq(r.result.state.reviewClean, true)
    const record = { round: 1, verdict: 'converged', lenses: { correctness: 'approve', security: 'approve', python: 'approve', fastapi: 'approve' }, counts: ZERO, open: [] }
    deepEq(r.result.state.history, [{ phase: 'verdict r1', ...record }]); deepEq(r.result.state.reviewVerdict, record); deepEq(r.result.summary.review_verdict, record)
  }],
  ['[exchange] a round whose findings are all refuted converges, whatever the lenses asked for', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens(TWO), refuteAll: true }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(r.labels.some((l) => /^(fix|close|recheck)/.test(l)), false)
    eq(verdictOf(r, 1).verdict, 'converged'); eq(verdictOf(r, 1).lenses.security, 'changes'); deepEq(verdictOf(r, 1).counts, { ...ZERO, raised_cold: 2, refuted: 2 })
    deepEq(r.result.state.history.map((h) => h.phase), ['review r1', 'verdict r1'])
    const failed = await exchange({}, { reviews: byLens({ correctness: [A1] }), answers: { 'verify:a.py': null } })
    eq(failed.result.status, 'stage-done'); eq(failed.result.state.history[0].refuted[0].verdict_reason, 'refuter failed'); eq(verdictOf(failed, 1).verdict, 'converged')
  }],
  ['[exchange] the finder closes its finding after the fix, with the owner\'s answer and no refuter', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'fix r1:backend': { summary: 'FIX-ANSWER', files_changed: [], checks_passed: true, rebuttals: ['FIX-REBUTTAL'] } } }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.result.state.reviewClean, true); deepEq(r.result.state.unresolved, [])
    eq(closeLabels(r).join(','), 'close:correctness r1'); deepEq(recheckLabels(r), []); eq(refuterLabels(r).join(','), 'verify:a.py')
    eq(r.labels.indexOf('verify:fix r1') < r.labels.indexOf('close:correctness r1'), true)
    const p = promptOf(r, 'close:correctness r1')
    deepEq(handedIds(p), ['F1']); contains(p, '"owner": "dev:backend"'); contains(p, 'Owners\' answers to this fix round:\n{\n  "dev:backend": {\n    "summary": "FIX-ANSWER"'); contains(p, 'FIX-REBUTTAL')
    for (const word of ['`fixed`', '`not_fixed`', '`withdrawn`', '`closed`', '`findings`', '`verdict`']) contains(p, word)
    deepEq(verdictOf(r, 1).counts, { ...ZERO, raised_cold: 1, confirmed: 1, fixed: 1 })
  }],
  ['[exchange] the re-read shape is the contract\'s, and the refuter shapes are unchanged', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ unresolved: [OPEN[0]] }) }), reviews: byLens({ security: [B1] }) }, (r) => {
    const item = { type: 'object', properties: { file: { type: 'string' }, line: { type: 'integer' }, severity: { type: 'string', enum: ['high', 'medium', 'low'] }, summary: { type: 'string' }, failure_scenario: { type: 'string' }, suggested_fix: { type: 'string' } }, required: ['file', 'severity', 'summary', 'failure_scenario'] }
    const reread = { type: 'object', properties: { verdict: { type: 'string', enum: ['approve', 'changes'] }, findings: { type: 'array', items: item }, closed: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, outcome: { type: 'string', enum: ['fixed', 'not_fixed', 'withdrawn'] }, reason: { type: 'string' } }, required: ['id', 'outcome', 'reason'] } } }, required: ['verdict', 'findings'] }
    deepEq(schemaOf(r, 'reread:correctness r1'), reread); deepEq(schemaOf(r, 'close:security r1'), reread)
    deepEq(schemaOf(r, 'review:correctness r1'), { type: 'object', properties: { findings: { type: 'array', items: item } }, required: ['findings'] })
    deepEq(schemaOf(r, 'verify:b.py'), { type: 'object', properties: { refuted: { type: 'boolean' }, reason: { type: 'string' } }, required: ['refuted', 'reason'] })
    deepEq(schemaOf(r, 'recheck:a.py'), { type: 'object', properties: { fixed: { type: 'boolean' }, reason: { type: 'string' } }, required: ['fixed', 'reason'] })
  }],
  ['[exchange] not fixed on the last round: the unchanged question, with the finder\'s reason, and finish refuses', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('not_fixed', 'GUARD-MISSING') } }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Review')
    eq(r.result.decision_request.question, 'Review rounds exhausted with confirmed findings still open. Decide: another round, a narrower task, or making that change by hand without Conclave.')
    deepEq(Object.keys(r.result.decision_request.context), ['unresolved_findings'])
    const [f, ...more] = r.result.decision_request.context.unresolved_findings
    eq(more.length, 0); eq(f.outcome, 'not_fixed'); eq(f.close_reason, 'GUARD-MISSING'); eq(f.id, 'F1')
    eq(verdictOf(r, 1).verdict, 'open'); deepEq(verdictOf(r, 1).open, [{ id: 'F1', file: 'backend/a.py', line: 4, severity: 'medium', lens: 'correctness', summary: 'DEFECT-A' }]); eq(r.result.state.reviewClean, false)
    const finish = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: r.result.state } })
    eq(finish.result.status, 'needs-human'); eq(finish.calls.length, 0)
  }],
  ['[exchange] not fixed, then fixed: round 2 is the finder\'s alone and the owner reads its reason', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens(TWO), answers: { 'close:correctness r1': closing('not_fixed', 'GUARD-MISSING') } }, (r) => {
    eq(r.result.status, 'stage-done'); eq(r.labels.some((l) => /^(review|reread):.* r2$/.test(l)), false); eq(refuterLabels(r).length, 2)
    eq(closeLabels(r).sort().join(','), 'close:correctness r1,close:correctness r2,close:security r1')
    const fix = promptOf(r, 'fix r2:backend')
    contains(fix, 'GUARD-MISSING'); contains(fix, '"id": "F1"'); lacks(fix, 'DEFECT-B'); includes(r.labels, 'verify:fix r2')
    eq(r.labels.indexOf('fix r2:backend') < r.labels.indexOf('verify:fix r2') && r.labels.indexOf('verify:fix r2') < r.labels.indexOf('close:correctness r2'), true)
    deepEq(r.result.state.history.map((h) => h.phase), ['fix r1', 'verdict r1', 'fix r2', 'verdict r2'])
    eq(verdictOf(r, 1).verdict, 'open'); deepEq(verdictOf(r, 2), { phase: 'verdict r2', round: 2, verdict: 'converged', lenses: { correctness: 'approve' }, counts: { ...ZERO, fixed: 1 }, open: [] })
    eq(r.result.state.reviewVerdict.round, 2)
    // The entry of round 1 keeps what was handed over then.
    eq('outcome' in fixFindings(r)[0], false)
  }],
  ['[exchange] a withdrawn finding is closed with no other fix, recorded with its reason and counted', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens(TWO), refutes: 'DEFECT-B', answers: { 'close:correctness r1': closing('withdrawn', 'R'.repeat(401)) } }, (r) => {
    eq(r.result.status, 'stage-done'); notIncludes(r.labels, 'fix r2:backend'); deepEq(r.result.state.unresolved, [])
    const [entry, ...more] = r.result.state.history.filter((h) => h.phase === 'review r1')
    eq(more.length, 0); deepEq(entry.refuted.map((f) => f.summary), ['DEFECT-B'])
    deepEq(entry.withdrawn, [{ file: 'backend/a.py', line: 4, severity: 'medium', lens: 'correctness', summary: 'DEFECT-A', close_reason: `${'R'.repeat(400)} [cut]` }])
    eq(r.result.summary.findings_withdrawn, 1); eq(verdictOf(r, 1).counts.withdrawn, 1); eq(verdictOf(r, 1).counts.fixed, 0); eq(verdictOf(r, 1).verdict, 'converged')
  }],
  ['[exchange] a defect the fix created is judged by a refuter, then goes to its owner and back to the lens', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('fixed', 'ok', { verdict: 'changes', findings: [NEW] }) } }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(refuterLabels(r).join(','), 'verify:a.py,verify:n.py')
    contains(promptOf(r, 'fix r2:backend'), 'DEFECT-NEW'); lacks(promptOf(r, 'fix r2:backend'), 'DEFECT-A'); deepEq(handedIds(promptOf(r, 'close:correctness r2')), ['F2'])
    deepEq(verdictOf(r, 1).counts, { ...ZERO, raised_cold: 1, raised_at_close: 1, confirmed: 2, fixed: 1, open: 1 }); eq(verdictOf(r, 2).verdict, 'converged')
    const answers = { 'close:correctness r1': closing('fixed', 'ok', { verdict: 'changes', findings: [NEW] }) }
    const last = await exchange({}, { reviews: byLens({ correctness: [A1] }), answers })
    matches(last.result.decision_request.question, /^Review rounds exhausted/); deepEq(last.result.state.unresolved.map((f) => [f.id, f.summary, f.finder]), [['F2', 'DEFECT-NEW', 'correctness']])
    const refutedNew = await exchange({}, { reviews: byLens(TWO), refutes: 'DEFECT-NEW', answers })
    eq(refutedNew.result.status, 'stage-done'); deepEq(refutedNew.result.state.history.filter((h) => h.phase === 'review r1').map((h) => h.refuted.map((f) => f.summary)), [['DEFECT-NEW']])
  }],
  ['[exchange] a closing entry counts only for a finding handed to that lens, and the first one per id', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens(TWO), answers: {
    'close:correctness r1': { verdict: 'approve', findings: [], closed: [{ id: 'F2', outcome: 'fixed', reason: 'not mine' }, { id: 'F7', outcome: 'fixed', reason: 'nobody\'s' }, { id: 'F1', outcome: 'fixed', reason: 'first' }, { id: 'F1', outcome: 'not_fixed', reason: 'second' }] },
    'close:security r1': closing('not_fixed', 'still there'),
  } }, (r) => {
    eq(r.result.status, 'needs-human'); matches(r.result.decision_request.question, /^Review rounds exhausted/)
    deepEq(r.result.state.unresolved.map((f) => [f.id, f.outcome, f.close_reason]), [['F2', 'not_fixed', 'still there']])
  }],
  ['[exchange] the docs writer\'s and devops\' answers reach the finder, and an owner that returned nothing is shown as null', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [{ ...A1, file: 'docs/a.md' }, A1], security: [{ ...B1, file: 'Dockerfile' }] }), answers: { 'fix r1:docs': { summary: 'DOCS-ANSWER', files_changed: [] }, 'fix r1:devops': { summary: 'DEVOPS-ANSWER', files_changed: [], checks_passed: true }, 'fix r1:backend': null } }, (r) => {
    eq(r.result.status, 'stage-done')
    const answersIn = (label) => { const p = promptOf(r, label); return p.slice(p.indexOf('Owners\' answers to this fix round:')) }
    contains(answersIn('close:correctness r1'), '"docs-writer": {\n    "summary": "DOCS-ANSWER"'); contains(answersIn('close:correctness r1'), '"dev:backend": null'); lacks(answersIn('close:correctness r1'), 'DEVOPS-ANSWER')
    contains(answersIn('close:security r1'), '"devops": {\n    "summary": "DEVOPS-ANSWER"'); lacks(answersIn('close:security r1'), 'docs-writer')
  }],
  ['[exchange] an ad-hoc reviewer takes its second look and closes its finding through its brief', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ plan: WITH_SQL }) }), reviews: byLens({ sql: [A1] }) }, (r) => {
    eq(r.result.status, 'stage-done'); eq(closeLabels(r).join(','), 'close:sql r1'); deepEq(recheckLabels(r), [])
    for (const label of ['review:sql r1', 'reread:sql r1', 'close:sql r1']) eq(promptOf(r, label).startsWith(`${opening('dev-team', '/plug')}${SPECIALISTS[1].brief}\n\n---\n\nProject: ${template.name}.`), true)
    for (const word of ['`closed`', '`id`', '`outcome`', '`reason`', '`fixed`', '`not_fixed`', '`withdrawn`', '`findings`', '`severity`', '`failure_scenario`', '`verdict`', '`approve`', '`changes`']) contains(promptOf(r, 'close:sql r1'), word)
  }],
  ['[exchange] a finding with no finder in this launch is re-checked by a refuter after every fix round', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS({ unresolved: [OPEN[0], { ...B1, lens: 'ux', finder: 'ux' }], escalated: [{ file: 'backend/c.py', line: 2, severity: 'medium', summary: 'escalated', failure_scenario: 'e', lens: 'backend-challenge' }] }) }), reviews: () => [], answers: { 'recheck:a.py': inTurn({ fixed: false, reason: 'RECHECK-REASON' }, { fixed: true, reason: 'ok' }) } }, async (r) => {
    eq(r.result.status, 'stage-done'); deepEq(closeLabels(r), []); eq(recheckLabels(r).sort().join(','), 'recheck:a.py,recheck:a.py,recheck:b.py,recheck:c.py')
    contains(promptOf(r, 'recheck:a.py'), 'Current reports:\nDev reports:'); contains(promptOf(r, 'fix r2:backend'), 'RECHECK-REASON'); lacks(promptOf(r, 'fix r2:backend'), 'DEFECT-B')
    eq(verdictOf(r, 1).counts.fixed, 2); deepEq(verdictOf(r, 2).lenses, {}); eq(verdictOf(r, 2).verdict, 'converged')
    const nothing = await exchange({ unresolved: [OPEN[0]] }, { reviews: () => [], answers: { 'recheck:a.py': null } })
    matches(nothing.result.decision_request.question, /^Review rounds exhausted/); eq(nothing.result.state.unresolved[0].fixed, false); eq(nothing.result.state.unresolved[0].recheck_reason, 'recheck failed')
    // A recheck that throws is no answer either: 0.5.4 dropped the finding and ended clean.
    const thrown = await exchange({ unresolved: [OPEN[0]] }, { reviews: () => [], answers: { 'recheck:a.py': failing } })
    eq(thrown.result.status, 'needs-human'); eq(thrown.result.state.unresolved.length, 1)
  }],
  ['[no verdict] a reviewer that returns nothing from the cold read stops the stage before any refuter or fix', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ unresolved: [OPEN[0]], plan: WITH_SQL }) }), reviews: byLens({ correctness: [A1], security: [B1] }), answers: { 'review:stack:python r1': null, 'review:sql r1': failing } }, async (r) => {
    stoppedWithout(r, [['python', 'cold', 'returned nothing from the cold read'], ['sql', 'cold', 'returned nothing from the cold read']])
    notIncludes(r.labels, 'reread:stack:python r1'); notIncludes(r.labels, 'reread:sql r1'); includes(r.labels, 'reread:security r1')
    deepEq(r.result.state.unresolved.map((f) => [f.file, f.finder]), [['backend/a.py', undefined], ['backend/b.py', 'security']]); contains(JSON.stringify(r.result.state.unresolved), 'DEFECT-A')
    eq(verdictOf(r, 1).counts.open, 2); eq(verdictOf(r, 1).lenses.correctness, 'changes')
    const all = await exchange({}, { answers: Object.fromEntries(['correctness', 'security', 'stack:python', 'stack:fastapi'].map((p) => [`review:${p} r1`, null])) })
    stoppedWithout(all, ['correctness', 'security', 'python', 'fastapi'].map((k) => [k, 'cold', 'returned nothing from the cold read'])); eq(all.calls.length, 4)
    const finish = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: all.result.state } })
    eq(finish.result.status, 'needs-human'); eq(finish.calls.length, 0)
  }],
  ['[no verdict] a second look with no answer, no valid verdict, or changes and no finding stops the stage and loses nothing', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'reread:correctness r1': failing, 'reread:stack:python r1': null, 'reread:security r1': { verdict: 'approve', findings: [B1] } } }, async (r) => {
    stoppedWithout(r, [['correctness', 'second-look', 'returned no verdict from the second look'], ['python', 'second-look', 'returned no verdict from the second look']])
    deepEq(r.result.state.unresolved.map((f) => f.summary), ['DEFECT-A', 'DEFECT-B'])
    const invalid = await exchange({}, { cleanReview: true, answers: { 'reread:security r1': { verdict: 'fine', findings: [B1] } } })
    stoppedWithout(invalid, [['security', 'second-look', 'returned no verdict from the second look']]); deepEq(invalid.result.state.unresolved.map((f) => f.summary), ['DEFECT-B'])
    const empty = await exchange({}, { cleanReview: true, answers: { 'reread:security r1': { verdict: 'changes', findings: [] } } })
    stoppedWithout(empty, [['security', 'second-look', 'asked for changes and listed no finding']])
  }],
  // A stack lens is the one reviewer whose finder key (`python`) differs from its label piece
  // (`stack:python`): its finding must still come back to it, never to a refuter's recheck.
  ['[close] a stack lens closes its own finding, in this launch and in the next', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ 'stack:python': [A1] }) }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(closeLabels(r).join(','), 'close:stack:python r1'); eq(r.labels.some((l) => l.startsWith('recheck:')), false)
    eq(verdictOf(r, 1).lenses.python, 'approve'); eq(fixFindings(r)[0].finder, 'python')
    const open = await exchange({}, { reviews: byLens({ 'stack:python': [A1] }), notFixed: true })
    eq(open.result.status, 'needs-human'); deepEq(open.result.state.unresolved.map((f) => [f.summary, f.finder, f.outcome]), [['DEFECT-A', 'python', 'not_fixed']]); eq(verdictOf(open, 1).lenses.python, 'changes')
    const again = await exchange(open.result.state, { reviews: () => [] })
    eq(again.result.status, 'stage-done'); eq(closeLabels(again).join(','), 'close:stack:python r1'); eq(again.labels.some((l) => l.startsWith('recheck:')), false)
  }],
  ['[no verdict] a closing call with no answer or no valid verdict keeps its findings open, and the next launch closes them', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens(TWO), answers: { 'close:correctness r1': null } }, async (r) => {
    stoppedWithout(r, [['correctness', 'close', 'returned no verdict from the closing call']], 2)
    deepEq(r.result.state.unresolved.map((f) => [f.summary, f.finder]), [['DEFECT-A', 'correctness']]); eq(verdictOf(r, 1).lenses.security, 'approve'); notIncludes(r.labels, 'fix r2:backend')
    const again = await exchange(r.result.state, { reviews: () => [] })
    eq(again.result.status, 'stage-done'); eq(closeLabels(again).join(','), 'close:correctness r1'); includes(again.labels, 'review:security r1'); includes(again.labels, 'reread:security r1'); eq(refuterLabels(again).join(','), 'verify:a.py')
    const invalid = await exchange({}, { reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('fixed', 'ok', { verdict: 'done', findings: [NEW] }) } })
    stoppedWithout(invalid, [['correctness', 'close', 'returned no verdict from the closing call']], 1); deepEq(invalid.result.state.unresolved.map((f) => f.summary), ['DEFECT-A', 'DEFECT-NEW'])
  }],
  ['[no verdict] a handed finding without an outcome stops the stage; the other outcomes of that lens apply', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1, B1, { ...A1, line: 50, summary: 'DEFECT-C' }] }), answers: { 'close:correctness r1': { verdict: 'changes', findings: [], closed: [{ id: 'F1', outcome: 'fixed', reason: 'ok' }, { id: 'F2', outcome: 'withdrawn', reason: 'right' }] } } }, async (r) => {
    stoppedWithout(r, [['correctness', 'close', 'left 1 finding(s) without an outcome']], 3)
    deepEq(r.result.state.unresolved.map((f) => f.summary), ['DEFECT-C']); eq(r.result.summary.findings_withdrawn, 1); eq(verdictOf(r, 1).counts.fixed, 1)
    // An outcome of round 1 does not stand in for the one round 2 did not get.
    const later = await exchange({}, { rounds: 2, reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('not_fixed'), 'close:correctness r2': { verdict: 'approve', findings: [] } } })
    stoppedWithout(later, [['correctness', 'close', 'left 1 finding(s) without an outcome']], 1, 2); eq('outcome' in later.result.state.unresolved[0], false)
  }],
  ['[no verdict] a close that asks for changes while it settles everything is applied to nothing', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens(TWO), answers: {
    // The entry for the other lens's finding is no reason to believe the answer.
    'close:correctness r1': { verdict: 'changes', findings: [], closed: [{ id: 'F1', outcome: 'withdrawn', reason: 'ok' }, { id: 'F2', outcome: 'not_fixed', reason: 'not mine' }] },
  } }, (r) => {
    stoppedWithout(r, [['correctness', 'close', 'asked for changes and listed no finding']], 2)
    deepEq(r.result.state.unresolved.map((f) => [f.summary, f.outcome]), [['DEFECT-A', undefined]]); eq(r.result.summary.findings_withdrawn, 0)
  }],
  // Challenger: this stop can leave only findings on declared files in state.unresolved, which
  // the exhausted-rounds stop never does. The short cut for answered findings must not then read
  // a review that had no verdict as one that came out clean.
  ['[no verdict] exec.proceed never turns a review without a verdict into a clean one', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [ON_DECLARED.correctness[0]] }), answers: { 'review:security r1': null } }, async (r) => {
    stoppedWithout(r, [['security', 'cold', 'returned nothing from the cold read']])
    const relaunch = (stage) => runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: { ...T2, stage, proceed: true, state: r.result.state }, reviews: () => [] })
    const review = await relaunch('review')
    includes(review.labels, 'review:security r1'); includes(review.labels, 'reread:security r1')
    const all = await relaunch('all')
    includes(all.labels, 'review:security r1')
  }],
  // The stop without a verdict asked nothing about the finding it kept, so exec.proceed must not
  // record it as answered either: raised again, it would then be dropped and never shown.
  ['[no verdict] exec.proceed does not record a finding the user was never asked about as answered', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [ON_DECLARED.correctness[0]] }), answers: { 'review:security r1': null } }, async (r) => {
    stoppedWithout(r, [['security', 'cold', 'returned nothing from the cold read']])
    const launch = (exec, reviews) => runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: { ...T2, proceed: true, ...exec }, reviews: byLens(reviews) })
    const again = await launch({ stage: 'review', state: r.result.state }, { correctness: [ON_DECLARED.correctness[0]] })
    eq(again.result.status, 'needs-human'); eq(again.result.state.reviewClean, false); eq(again.result.state.reviewVerdict.verdict, 'converged')
    const [decision, ...more] = again.result.decision_request.context.needs_decision
    eq(more.length, 0); contains(decision.question, 'CLAUDE.md: stale command'); lacks(decision.question, 'You already answered')
    deepEq(again.result.state.history.filter((h) => h.phase === 'amendments-answered'), [])
    const early = await launch({ stage: 'finish', state: r.result.state }, {})
    deepEq(early.labels, []); eq(early.result.status, 'needs-human'); deepEq(early.result.state.unresolved.map((f) => f.summary), ['stale command'])
    // Asked now, the answer closes it with no further call.
    const closed = await launch({ stage: 'review', state: again.result.state }, {})
    deepEq(closed.labels, []); eq(closed.result.status, 'stage-done'); eq(closed.result.state.reviewClean, true)
  }],
  // A state from before 0.6.0 holds no verdict. Its exhausted-rounds stop leaves code findings
  // beside those on declared files and asks about none; its asking stop leaves only the latter.
  ['[no verdict] exec.proceed on an older state closes a declared-file finding only when the user was asked about it', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: EXS() }), cleanReview: true }, async () => {
    const held = { ...ON_DECLARED.correctness[0], lens: 'correctness', refuted: false, verdict_reason: 'V' }
    const launch = (unresolved, history) => runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ proceed: true, state: EXS({ unresolved, history }) }), reviews: byLens({ correctness: [ON_DECLARED.correctness[0]] }) })
    const open = await launch([OPEN[0], held], [{ phase: 'fix r1', reports: {}, findings: [OPEN[0]] }])
    eq(open.result.status, 'needs-human'); deepEq(open.result.state.history.filter((h) => h.phase === 'amendments-answered'), [])
    const [decision, ...more] = open.result.decision_request.context.needs_decision
    eq(more.length, 0); contains(decision.question, 'CLAUDE.md: stale command'); lacks(decision.question, 'You already answered')
    // The lead may hold back the `amendments` entry, so the answer counts with and without it.
    for (const history of [[{ phase: 'amendments', findings: [held] }], []]) {
      const answered = await launch([held], history)
      deepEq(answered.labels, []); eq(answered.result.status, 'stage-done'); eq(answered.result.state.reviewClean, true)
    }
  }],
  // Challenger: an outcome outside the three is no outcome.
  ['[no verdict] an outcome the shape does not offer leaves the finding without one', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('resolved', 'done') } }, (r) => {
    stoppedWithout(r, [['correctness', 'close', 'left 1 finding(s) without an outcome']], 1)
    deepEq(r.result.state.unresolved.map((f) => [f.summary, f.outcome]), [['DEFECT-A', undefined]])
  }],
  // Challenger: the specialist answers after the lens of the same name, which gave no verdict.
  ['[no verdict] a specialist named like a lens does not hide that the lens gave no verdict', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ plan: { ...WITH_SQL, specialists: [{ ...SPECIALISTS[1], name: 'python' }] } }) }), reviews: () => [], answers: { 'review:stack:python r1': null } }, (r) => {
    stoppedWithout(r, [['python', 'cold', 'returned nothing from the cold read']])
  }],
  // Challenger: what a later fix round tells the owner, and one judgement per defect two closers report.
  ['[exchange] two lenses reporting one new defect at the close give one refuter call, and round 2 says where its findings come from', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens(TWO), answers: {
    'close:correctness r1': closing('fixed', 'ok', { verdict: 'changes', findings: [NEW] }),
    'close:security r1': closing('fixed', 'ok', { verdict: 'changes', findings: [{ ...NEW, severity: 'high', summary: 'DEFECT-NEW-HIGH' }] }),
  } }, (r) => {
    eq(r.result.status, 'stage-done'); eq(refuterLabels(r).filter((l) => l === 'verify:n.py').length, 1)
    eq(closeLabels(r).filter((l) => l.endsWith(' r2')).join(','), 'close:security r2'); contains(promptOf(r, 'close:security r2'), 'DEFECT-NEW-HIGH')
    contains(promptOf(r, 'fix r1:backend'), 'Independent review confirmed these findings')
    const fix = promptOf(r, 'fix r2:backend')
    lacks(fix, 'Independent review confirmed these findings'); contains(fix, 'close_reason'); contains(fix, 'new ones that fix created')
  }],
  ['[round verdict] the latest verdict outlives the history, and the summary has the contract\'s keys', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens(TWO) }, async (r) => {
    deepEq(Object.keys(r.result.summary), ['components', 'files_changed', 'challenges', 'escalations', 'findings_confirmed', 'findings_withdrawn', 'unresolved', 'review_clean', 'review_verdict', 'contract_tests', 'probes', 'tests_added', 'docs_files', 'docs_audited', 'qa_green', 'agents_used'])
    eq(r.result.summary.findings_confirmed, 2)
    const finish = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: { ...r.result.state, history: [] } } })
    eq(finish.result.status, 'accepted'); deepEq(finish.result.summary.review_verdict, r.result.state.reviewVerdict); eq(finish.result.summary.review_verdict.verdict, 'converged')
    // A 0.5.4 state that ended clean holds no verdict and is not reviewed again.
    const old = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) } })
    eq(old.result.status, 'accepted'); eq(old.result.summary.review_verdict, null); eq(old.labels.some((l) => l.startsWith('review:')), false)
  }],
  ['[round verdict] a finding on a declared file is counted as held, closed by no call, and the answer keeps the verdict', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: EXS() }), reviews: byLens(ON_DECLARED) }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.decision_request.context.needs_decision.length, 2); eq(r.result.state.reviewClean, false)
    deepEq(verdictOf(r, 1).counts, { ...ZERO, raised_cold: 3, confirmed: 3, fixed: 1, held: 2 }); eq(verdictOf(r, 1).verdict, 'converged')
    deepEq(handedIds(promptOf(r, 'close:correctness r1')), ['F1']); lacks(promptOf(r, 'close:correctness r1').split('Owners\' answers')[0], 'stale command')
    // Beside a lens with no verdict they stay open for the relaunch, and nothing asks for an answer on them yet.
    const silent = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state: EXS() }), reviews: byLens(ON_DECLARED), answers: { 'close:correctness r1': null } })
    stoppedWithout(silent, [['correctness', 'close', 'returned no verdict from the closing call']], 3)
    deepEq(silent.result.state.unresolved.map((f) => f.summary), ['code bug', 'stale command', 'stale promise']); deepEq(silent.result.state.escalated, [])
    eq(verdictOf(silent, 1).counts.held, 2); eq(verdictOf(silent, 1).counts.open, 1)
    const answered = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state: r.result.state, proceed: true }) })
    eq(answered.calls.length, 0); eq(answered.result.state.reviewClean, true); deepEq(answered.result.state.reviewVerdict, r.result.state.reviewVerdict)
  }],
  ['[round verdict] a round the frozen check interrupts has no verdict, and its findings keep their finder', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ reviewVerdict: { round: 1, verdict: 'open' } }) }), reviews: byLens({ correctness: [A1] }), frozenFails: 'verify:fix r1' }, (r) => {
    matches(r.result.decision_request.question, /^A frozen contract test was modified/); deepEq(r.result.state.history.map((h) => h.phase), ['fix r1']); deepEq(closeLabels(r), [])
    eq(r.result.state.reviewVerdict, null); deepEq(r.result.state.unresolved.map((f) => [f.summary, f.finder]), [['DEFECT-A', 'correctness']])
  }],

  // ---- te: the review exchange, what the scenarios above leave open ----
  // The stated verdict is a statement, the finding decides: `approve` beside a finding neither
  // drops the finding nor is rewritten to `changes`, in the second look and at the close.
  ['te: [exchange] a verdict is recorded as the lens stated it, and a finding beside `approve` still counts', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), refuteAll: true, answers: { 'reread:correctness r1': { verdict: 'approve', findings: [] }, 'reread:security r1': { verdict: 'approve', findings: [B1] } } }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(verdictOf(r, 1).lenses.correctness, 'approve'); eq(verdictOf(r, 1).lenses.security, 'approve'); eq(verdictOf(r, 1).counts.refuted, 2)
    const unfixed = await exchange({}, { reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('not_fixed', 'GUARD-MISSING', { verdict: 'approve' }) } })
    eq(unfixed.result.status, 'needs-human'); matches(unfixed.result.decision_request.question, /^Review rounds exhausted/)
    deepEq(unfixed.result.state.unresolved.map((f) => [f.summary, f.close_reason]), [['DEFECT-A', 'GUARD-MISSING']])
    eq(verdictOf(unfixed, 1).lenses.correctness, 'approve'); eq(verdictOf(unfixed, 1).verdict, 'open')
    const added = await exchange({}, { reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('fixed', 'ok', { findings: [NEW] }) } })
    includes(refuterLabels(added), 'verify:n.py'); deepEq(added.result.state.unresolved.map((f) => f.summary), ['DEFECT-NEW']); eq(verdictOf(added, 1).lenses.correctness, 'approve'); eq(verdictOf(added, 1).verdict, 'open')
  }],
  ['te: [no verdict] an answer without its findings list is no answer, at each of the three calls', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'review:security r1': {} } }, async (r) => {
    stoppedWithout(r, [['security', 'cold', 'returned nothing from the cold read']]); notIncludes(r.labels, 'reread:security r1')
    const second = await exchange({}, { reviews: byLens({ correctness: [A1] }), answers: { 'reread:correctness r1': { verdict: 'approve' } } })
    stoppedWithout(second, [['correctness', 'second-look', 'returned no verdict from the second look']]); deepEq(second.result.state.unresolved.map((f) => f.summary), ['DEFECT-A'])
    // What a second look with no valid verdict adds is kept, so the counts say it was raised.
    const unstated = await exchange({}, { cleanReview: true, answers: { 'reread:security r1': { verdict: 'fine', findings: [B1] } } })
    deepEq(verdictOf(unstated, 1).counts, { ...ZERO, raised_with_reports: 1, open: 1 })
    const close = await exchange({}, { reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('fixed', 'ok', { findings: undefined }) } })
    stoppedWithout(close, [['correctness', 'close', 'returned no verdict from the closing call']], 1); deepEq(close.result.state.unresolved.map((f) => f.summary), ['DEFECT-A'])
  }],
  // One silent closer beside a lens that answered in full and a recheck that failed: nothing of the
  // other two is lost, and the new finding waits unjudged for the next launch.
  ['te: [no verdict] a silent close keeps the not fixed, the rechecked and the new findings of the others open', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS({ unresolved: [OPEN[0]] }) }), reviews: byLens({ correctness: [{ ...A1, line: 30 }], security: [B1] }), answers: { 'close:correctness r1': null, 'close:security r1': closing('not_fixed', 'still there', { findings: [NEW] }), 'recheck:a.py': { fixed: false, reason: 'RECHECK-REASON' } } }, async (r) => {
    eq(r.labels.includes('fix r2:backend') || refuterLabels(r).includes('verify:n.py'), false)
    eq(r.result.status, 'needs-human'); deepEq(r.result.decision_request.context.no_verdict, [{ lens: 'correctness', step: 'close', reason: 'returned no verdict from the closing call' }])
    deepEq(r.result.state.unresolved.map((f) => [f.summary, f.finder, f.close_reason || f.recheck_reason]), [['DEFECT-A', 'correctness', undefined], ['DEFECT-B', 'security', 'still there'], ['open one', undefined, 'RECHECK-REASON'], ['DEFECT-NEW', 'security', undefined]])
    const { lenses, counts } = verdictOf(r, 1)
    deepEq(lenses, { correctness: null, security: 'changes', python: 'approve', fastapi: 'approve' }); deepEq(counts, { ...ZERO, raised_cold: 2, raised_at_close: 1, confirmed: 3, open: 4 })
    // The relaunch judges all four and each goes back to the one that closes it.
    const again = await exchange(r.result.state, { reviews: () => [] })
    eq(again.result.status, 'stage-done'); eq(refuterLabels(again).length, 4); eq(closeLabels(again).sort().join(','), 'close:correctness r1,close:security r1'); eq(recheckLabels(again).join(','), 'recheck:a.py')
  }],
  ['te: [exchange] the majority of the votes decides, for a cold finding and for one raised at the close', 'dev-team', { profile: profileWith({}), exec: T2R({ refute_votes_high: 3, state: EXS() }), reviews: byLens({ correctness: [{ ...A1, severity: 'high' }], security: [{ ...B1, severity: 'high' }] }), answers: { 'verify:a.py v1': { refuted: true, reason: 'NO-1' }, 'verify:b.py v1': { refuted: true, reason: 'NO-1' }, 'verify:b.py v3': { refuted: true, reason: 'NO-3' } } }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(refuterLabels(r).length, 6); deepEq(fixFindings(r).map((f) => f.summary), ['DEFECT-A'])
    deepEq(r.result.state.history[0].refuted.map((f) => [f.summary, f.verdict_reason]), [['DEFECT-B', 'NO-1 | r | NO-3']])
    const late = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: T2R({ refute_votes_high: 3, state: EXS() }), reviews: byLens(TWO), refutes: 'DEFECT-B', answers: {
      'close:correctness r1': closing('fixed', 'ok', { verdict: 'changes', findings: [{ ...NEW, severity: 'high' }, { ...NEW, severity: 'high' }] }), 'verify:n.py v2': { refuted: true, reason: 'NO-2' }, 'verify:n.py v3': { refuted: true, reason: 'NO-3' } } })
    eq(late.result.status, 'stage-done'); eq(refuterLabels(late).filter((l) => l.startsWith('verify:n.py')).join(','), 'verify:n.py v1,verify:n.py v2,verify:n.py v3')
    // Raw findings are counted before the merge, and the two batches of refuted ones add up in one entry.
    deepEq(verdictOf(late, 1).counts, { ...ZERO, raised_cold: 2, raised_at_close: 2, refuted: 2, confirmed: 1, fixed: 1 })
    deepEq(late.result.state.history.filter((h) => h.phase === 'review r1').map((h) => h.refuted.map((f) => f.summary)), [['DEFECT-B', 'DEFECT-NEW']])
  }],
  ['te: [exchange] a finding withdrawn in round 2 is recorded in that round and counted', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens({ correctness: [A1, B1] }), answers: {
    'close:correctness r1': (prompt) => ({ verdict: 'changes', findings: [], closed: handedIds(prompt).map((id) => ({ id, outcome: id === 'F1' ? 'withdrawn' : 'not_fixed', reason: `R1-${id}` })) }), 'close:correctness r2': closing('withdrawn', 'R2') } }, (r) => {
    eq(r.result.status, 'stage-done'); deepEq(handedIds(promptOf(r, 'close:correctness r2')), ['F2'])
    deepEq(['review r1', 'review r2'].map((phase) => r.result.state.history.filter((h) => h.phase === phase).flatMap((h) => h.withdrawn.map((f) => [f.summary, f.close_reason]))), [[['DEFECT-A', 'R1-F1']], [['DEFECT-B', 'R2']]])
    eq(r.result.summary.findings_withdrawn, 2); eq(verdictOf(r, 2).counts.withdrawn, 1)
  }],
  ['te: [exchange] a finder is the lens that answered, whatever its finding claims', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [{ ...A1, finder: 'security', lens: 'security' }] }) }, (r) => {
    eq(r.result.status, 'stage-done'); eq(closeLabels(r).join(','), 'close:correctness r1'); deepEq(fixFindings(r).map((f) => [f.lens, f.finder]), [['correctness', 'correctness']])
  }],
  // The stamp of the leading copy decides who closes a carried finding that a lens raised again.
  ['te: [merge] a carried finding raised again is closed by the finder of its most severe copy, or by a recheck when that copy has none', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ unresolved: [OPEN[0]] }) }), reviews: byLens({ security: [{ ...A1, severity: 'high' }] }) }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(closeLabels(r).join(','), 'close:security r1'); deepEq(recheckLabels(r), []); contains(promptOf(r, 'close:security r1'), 'open one')
    const carriedLeads = await exchange({ unresolved: [{ ...OPEN[0], severity: 'high' }] }, { reviews: byLens({ security: [A1] }) })
    eq(carriedLeads.result.status, 'stage-done'); deepEq(closeLabels(carriedLeads), []); eq(recheckLabels(carriedLeads).join(','), 'recheck:a.py'); contains(promptOf(carriedLeads, 'recheck:a.py'), 'DEFECT-A')
  }],
  // The verifier can send a stray file back to the same dev between the fix and the close: what
  // the finder reads is the answer to its finding, not the answer about the stray file.
  ['te: [exchange] a scope repair between the fix and the close does not replace the owner\'s answer', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: {
    'fix r1:backend': { summary: 'FIX-ANSWER', files_changed: [], checks_passed: true, rebuttals: ['FIX-REBUTTAL'] },
    'verify:fix r1': { runs: [{ command: 'scope', exit_code: 1, output_tail: 'out of scope: stray.cfg' }], all_passed: false },
    'verify:fix r1-scope:backend': { summary: 'SCOPE-ANSWER', files_changed: [], checks_passed: true, rebuttals: [] },
  } }, (r) => {
    eq(r.result.status, 'stage-done'); includes(r.labels, 'verify:fix r1-scope:backend')
    contains(promptOf(r, 'close:correctness r1'), 'FIX-REBUTTAL'); lacks(promptOf(r, 'close:correctness r1'), 'SCOPE-ANSWER')
  }],
  ['te: [round verdict] a defect the fix created in a declared file waits for the user: no id, no fix, no second close', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens({ correctness: [A1] }), answers: { 'close:correctness r1': closing('fixed', 'ok', { verdict: 'changes', findings: [ON_DECLARED.correctness[0]] }) } }, (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.state.reviewClean, false)
    const [decision, ...more] = r.result.decision_request.context.needs_decision
    eq(more.length, 0); contains(decision.question, 'stale command')
    notIncludes(r.labels, 'fix r2:backend'); eq(closeLabels(r).join(','), 'close:correctness r1')
    deepEq(verdictOf(r, 1).counts, { ...ZERO, raised_cold: 1, raised_at_close: 1, confirmed: 2, fixed: 1, held: 1 }); eq(verdictOf(r, 1).verdict, 'converged')
  }],
  // Interrupted in round 2, after round 1 ended: the verdict of round 1 stays the latest one. The
  // finding that waits for the user is carried in state.escalated and is judged afresh.
  ['te: [round verdict] a round 2 the frozen check interrupts leaves the verdict of round 1, and the relaunch judges everything afresh', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens({ correctness: [A1, ON_DECLARED.correctness[0]] }), notFixed: true, frozenFails: 'verify:fix r2' }, async (r) => {
    matches(r.result.decision_request.question, /^A frozen contract test was modified/); eq(r.result.state.reviewClean, false)
    deepEq(r.result.state.history.map((h) => h.phase), ['fix r1', 'verdict r1', 'fix r2']); eq(r.result.state.reviewVerdict.round, 1); eq(r.result.state.reviewVerdict.verdict, 'open')
    const again = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state: r.result.state }), reviews: () => [] })
    eq(refuterLabels(again).sort().join(','), 'verify:CLAUDE.md,verify:a.py')
    for (const p of refuterPrompts(again)) for (const key of ['"refuted"', '"verdict_reason"', '"fixed"', '"recheck_reason"', '"id"', '"outcome"', '"close_reason"']) lacks(p, key)
    eq(again.result.decision_request.context.needs_decision.length, 1); eq(closeLabels(again).join(','), 'close:correctness r1')
  }],
  ['te: [round verdict] the count of confirmed findings is the same with and without the verdict entries', 'dev-team', { profile: profileWith({}), exec: T2R({ rounds: 2, state: EXS() }), reviews: byLens(TWO), answers: { 'close:correctness r1': closing('not_fixed') } }, async (r) => {
    const finish = (history) => runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: { ...r.result.state, history } } })
    const { history } = r.result.state
    const without = history.filter((h) => !h.phase.startsWith('verdict')); eq(history.length - without.length, 2)
    eq((await finish(history)).result.summary.findings_confirmed, 3); eq((await finish(without)).result.summary.findings_confirmed, 3)
  }],
  ['te: [exchange] each call of the exchange is shown under its phase', 'dev-team', { profile: profileWith({}), exec: T2R({ state: EXS({ unresolved: [OPEN[0]], plan: WITH_SQL }) }), reviews: byLens({ security: [B1], sql: [NEW] }) }, (r) => {
    eq(r.result.status, 'stage-done')
    const shown = { 'review:security r1': 'Review', 'review:sql r1': 'Review', 'reread:security r1': 'Review', 'reread:sql r1': 'Review', 'verify:b.py': 'Verify', 'fix r1:backend': 'Fix', 'verify:fix r1': 'Fix', 'close:security r1': 'Verify', 'close:sql r1': 'Verify', 'recheck:a.py': 'Verify' }
    deepEq(Object.fromEntries(Object.keys(shown).map((l) => [l, (r.calls.find((c) => c.label === l) || {}).phase])), shown); deepEq(r.phases, ['Review', 'Verify', 'Fix'])
  }],

  // ---- the constitution in every agent call (the invariant itself runs in runScenario) ----
  // No waiver: the lead passes on the choices the question names, so none may accept an open
  // finding, and the finish stage refuses the state of this stop whatever the user answers.
  ['[constitution] exhausted review rounds never offer to accept an open finding', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), notFixed: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Review'); eq(r.result.decision_request.context.unresolved_findings.length, 1)
    const question = r.result.decision_request.question
    eq(question.slice(question.indexOf('Decide: ')), 'Decide: another round, a narrower task, or making that change by hand without Conclave.')
    const finish = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: r.result.state } })
    eq(finish.result.status, 'needs-human'); eq(finish.calls.length, 0)
  }],
  // A frozen test is edited only in the repair the mutation probes order, so this stop may not
  // offer to accept another edit by freezing it.
  ['[constitution] a modified frozen test: the stop never offers to freeze the edit', 'dev-team', { profile: profileWith({}), exec: { ...T3, components: ['backend'], contract: true }, frozenFails: true }, (r) => {
    eq(r.result.status, 'needs-human'); const question = r.result.decision_request.question
    eq(question.slice(question.indexOf('decide: ')), 'decide: restore them, narrow the task, or, when a frozen test is itself wrong, correct it by hand without Conclave.')
  }],
  // After the user's own correction the lead replaces the sums in the state (AMD-11).
  ['[constitution] a relaunch verifies the frozen tests against the sums its state carries', 'dev-team', { profile: profileWith({}), exec: { ...T3, stage: 'build', components: ['backend'], contract: true, state: reviewState(['backend']) }, frozenFails: true }, async (r) => {
    const { state } = r.result
    const [old, corrected] = ['abc  backend/tests/test_c.py', 'def  backend/tests/test_c.py']
    eq(r.result.status, 'needs-human'); eq(state.contract.checksums, old); contains(promptOf(r, 'verify:build'), `freeze.sh verify <<'EOF'\n${old}\nEOF`)
    const again = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'build', components: ['backend'], contract: true, state: { ...state, contract: { ...state.contract, checksums: corrected } } } })
    eq(again.result.status, 'stage-done'); notIncludes(again.labels, 'contract:freeze'); eq(again.result.state.contract.checksums, corrected)
    contains(promptOf(again, 'verify:build'), `freeze.sh verify <<'EOF'\n${corrected}\nEOF`)
    for (const c of again.calls) lacks(c.prompt, old)
    const review = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'review', components: ['backend'], state: again.result.state } })
    contains(promptOf(review, 'verify:fix r1'), `freeze.sh verify <<'EOF'\n${corrected}\nEOF`)
    const finish = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, stage: 'finish', components: ['backend'], state: { ...again.result.state, reviewClean: true } }, teBugs: true })
    contains(promptOf(finish, 'verify:tests'), `freeze.sh verify <<'EOF'\n${corrected}\nEOF`)
    contains(promptOf(finish, 'qa'), `(feed to freeze.sh verify on stdin):\n${corrected}\n`)
  }],
  // No agent edits a file of the project's constitution, so none is told to (PROJECT-12).
  ['[project constitution] confirmed findings on declared files go to the user, the others to their owner', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens(ON_DECLARED) }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Review'); eq(r.labels.filter((l) => l.startsWith('fix ')).join(','), 'fix r1:backend')
    contains(promptOf(r, 'fix r1:backend'), 'code bug'); lacks(promptOf(r, 'fix r1:backend'), 'stale command'); lacks(promptOf(r, 'fix r1:backend'), 'stale promise')
    const { needs_decision: asked, unresolved_findings: open } = r.result.decision_request.context
    eq(open.map((f) => f.file).sort().join(','), 'CLAUDE.md,docs/charter.md'); eq(asked.length, 2)
    const claude = asked.find((d) => d.question.startsWith('CLAUDE.md: stale command'))
    contains(claude.question, 'Proposed: say make test'); eq(claude.options.length, 2)
    for (const o of claude.options) eq(Boolean(o.label && o.consequence), true)
    eq(r.result.state.reviewClean, false); eq(r.result.state.unresolved.length, 2); deepEq(r.result.state.escalated, [])
    const early = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: { ...T2, stage: 'finish', proceed: true, state: r.result.state } })
    eq(early.result.status, 'needs-human'); eq(early.calls.length, 0)
  }],
  ["[project constitution] the user's answer closes the findings and the task can finish", 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens(ON_DECLARED) }, async (r) => {
    const again = (exec) => runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state: r.result.state, ...exec }), reviews: byLens(ON_DECLARED) })
    const closed = await again({ decisions: 'leave both', proceed: true })
    eq(closed.result.status, 'stage-done'); eq(closed.calls.length, 0); eq(closed.result.state.reviewClean, true); deepEq(closed.result.state.unresolved, [])
    deepEq(closed.result.state.history.find((h) => h.phase === 'amendments').findings.map((f) => f.summary).sort(), ['stale command', 'stale promise'])
    const f = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: { ...T2, stage: 'finish', state: closed.result.state } })
    eq(f.result.status, 'accepted')
    // Without the answer the findings are judged again, and asked again.
    const unanswered = await again({})
    includes(unanswered.types, 'refuter'); eq(unanswered.result.status, 'needs-human'); eq(unanswered.result.decision_request.context.needs_decision.length, 2)
    // Open code beside them: the review runs, an answered finding is not asked again, a new one is.
    const state = { ...r.result.state, unresolved: [...r.result.state.unresolved, OPEN[0]] }
    const mixed = await again({ state, proceed: true })
    includes(mixed.types, 'reviewer-correctness'); eq(mixed.result.status, 'stage-done')
    const fresh = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state, proceed: true }), reviews: byLens({ correctness: [...ON_DECLARED.correctness, { ...ON_DECLARED.correctness[0], line: 40, summary: 'another line' }] }) })
    eq(fresh.result.status, 'needs-human'); eq(fresh.result.decision_request.context.needs_decision.length, 1); contains(fresh.result.decision_request.context.needs_decision[0].question, 'another line')
  }],
  // Changed expectation (0.6.0): the finder is asked about the code finding only, in place of one recheck.
  ['[project constitution] exhausted rounds keep the findings on declared files open beside the code', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens(ON_DECLARED), notFixed: true }, (r) => {
    matches(r.result.decision_request.question, /^Review rounds exhausted/); eq(r.result.decision_request.context.needs_decision, undefined)
    eq(r.result.state.unresolved.map((f) => f.summary).sort().join(','), 'code bug,stale command,stale promise'); deepEq(recheckLabels(r), [])
    eq(closeLabels(r).join(','), 'close:correctness r1'); deepEq(handedIds(promptOf(r, 'close:correctness r1')), ['F1'])
  }],
  // The same rule at the other stop that ends open: exhausted rounds asked nothing about the
  // findings they kept on declared files, so exec.proceed must not record them as answered.
  ['[project constitution] exec.proceed after exhausted rounds closes no finding on a declared file', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: EXS() }), reviews: byLens(ON_DECLARED), notFixed: true }, async (r) => {
    matches(r.result.decision_request.question, /^Review rounds exhausted/); eq(r.result.decision_request.context.needs_decision, undefined)
    eq(r.result.state.reviewVerdict.verdict, 'open'); eq(Object.values(r.result.state.reviewVerdict.lenses).includes(null), false)
    for (const stage of ['review', 'all']) {
      const again = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: { ...T2, stage, proceed: true, state: r.result.state }, reviews: byLens(ON_DECLARED) })
      includes(again.labels, 'review:correctness r1'); includes(again.labels, 'reread:correctness r1')
      deepEq(again.result.state.history.filter((h) => h.phase === 'amendments-answered'), [])
      eq(again.result.status, 'needs-human'); eq(again.result.state.reviewClean, false)
      const questions = again.result.decision_request.context.needs_decision.map((d) => d.question)
      eq(questions.length, 2); contains(questions.join('\n'), 'stale command'); contains(questions.join('\n'), 'stale promise'); lacks(questions.join('\n'), 'You already answered')
    }
  }],
  ['[project constitution] only the declared file is held: a file of the same name in a component goes to its dev', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: 'backend/CLAUDE.md', line: 2, severity: 'low', summary: 'nested', failure_scenario: 'f' }] }) }, async (r) => {
    eq(r.result.status, 'stage-done'); contains(promptOf(r, 'fix r1:backend'), 'nested')
    const dotted = await runScenario(wf('dev-team'), { profile: declaring([{ file: './CLAUDE.md' }]), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [ON_DECLARED.correctness[0], { ...ON_DECLARED.correctness[0], file: 'CLAUDE.md' }] }) })
    eq(dotted.result.status, 'needs-human'); eq(dotted.labels.some((l) => l.startsWith('fix ')), false); eq(dotted.result.decision_request.context.needs_decision.length, 1)
  }],
  // The other ways to an agent: a challenge, a changed file, a proven bug, a docs correction.
  ['[project constitution] a challenge and an out-of-scope edit on a declared file wait for the review', 'dev-team', { profile: declaring([{ file: 'backend/x.py' }, { file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'build' }, changed: ['CLAUDE.md', 'other/z.txt'] }, async (r) => {
    eq(r.result.status, 'stage-done'); eq(r.labels.some((l) => l.startsWith('answer:')), false)
    contains(promptOf(r, 'verify:build-scope:backend'), 'outside the allowed paths: other/z.txt')
    for (const c of r.calls) lacks(c.prompt, 'outside the allowed paths: CLAUDE.md')
    const held = r.result.state.escalated
    eq(held.some((f) => f.file === 'backend/x.py' && f.failure_scenario === 'w' && f.suggested_fix === 'd' && f.lens === 'backend-challenge'), true)
    eq(held.some((f) => f.file === 'CLAUDE.md' && f.lens === 'verify:build-scope'), true)
    const v = await runScenario(wf('dev-team'), { profile: declaring([{ file: 'backend/x.py' }, { file: 'CLAUDE.md' }]), exec: T2R({ state: r.result.state }), cleanReview: true })
    eq(v.result.status, 'needs-human'); eq(v.labels.some((l) => l.startsWith('fix ')), false)
    eq([...new Set(v.result.decision_request.context.unresolved_findings.map((f) => f.file))].sort().join(','), 'CLAUDE.md,backend/x.py')
  }],
  ['[project constitution] the dev answers the other challenges only', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'build' }, challenges: ['backend/x.py', 'CLAUDE.md'].map((file) => ({ file, severity: 'medium', summary: `challenge on ${file}`, why_it_matters: 'w', demand: 'd' })) }, (r) => {
    contains(promptOf(r, 'answer:backend r1'), 'challenge on backend/x.py'); lacks(promptOf(r, 'answer:backend r1'), 'challenge on CLAUDE.md')
    eq(r.result.state.escalated.map((f) => f.summary).join(','), 'challenge on CLAUDE.md')
  }],
  ['[project constitution] a proven bug on a declared file stops the finish stage once', 'dev-team', { profile: declaring([{ file: 'backend/x.py' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, teBugs: true }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Tests'); eq(r.labels.some((l) => l.startsWith('bugfix')), false); contains(r.result.decision_request.context.needs_decision[0].question, 'te bug')
    const again = await runScenario(wf('dev-team'), { profile: declaring([{ file: 'backend/x.py' }]), exec: { ...T2, stage: 'finish', state: r.result.state, proceed: true }, teBugs: true })
    eq(again.result.status, 'accepted'); eq(again.labels.some((l) => l.startsWith('bugfix')), false)
  }],
  // The stop on the frozen test comes before the question about the held bug, and the test
  // engineer need not prove that bug again.
  ['[project constitution] a bug held when a frozen test stops the finish stage is asked on the relaunch', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', contract: true, state: reviewState(['backend'], { reviewClean: true, contract: { tests: [{ file: 'backend/tests/test_c.py', name: 't1' }], files: ['backend/tests/test_c.py'], checksums: 'abc  backend/tests/test_c.py' } }) }, teBugs: ['CLAUDE.md', 'backend/x.py'].map((file) => ({ file, line: 3, summary: `bug in ${file}`, failure_scenario: 'f' })), frozenFails: 'verify:tests' }, async (r) => {
    eq(r.result.status, 'needs-human'); matches(r.result.decision_request.question, /^A frozen contract test was modified/)
    deepEq(r.result.state.escalated.map((f) => f.summary), ['bug in CLAUDE.md'])
    const launch = (state, exec) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', contract: true, state, ...exec } })
    for (const skip of [T2.skip, [...T2.skip, 'tests'], [...T2.skip, 'qa']]) {
      const asked = await launch(r.result.state, { skip })
      eq(asked.result.status, 'needs-human'); eq(asked.result.ready_to_commit, false); eq(asked.result.decision_request.context.needs_decision.length, 1)
      contains(asked.result.decision_request.context.needs_decision[0].question, 'CLAUDE.md: bug in CLAUDE.md')
      const done = await launch(asked.result.state, { skip, proceed: true })
      eq(done.result.status, 'accepted'); deepEq(done.result.state.escalated, [])
    }
  }],
  ['[project constitution] a docs correction on a declared file is a gap for the user, not an order', 'dev-team', { profile: declaring([{ file: 'docs/a.md' }]), exec: { ...T2, stage: 'finish', skip: ['pm', 'architect', 'consult', 'crosscheck'], state: reviewState(['backend'], { reviewClean: true }) } }, (r) => {
    eq(r.result.status, 'accepted'); includes(r.labels, 'docs:audit'); notIncludes(r.labels, 'docs:fix'); eq(r.result.docs.audited, true)
    eq(r.result.docs.gaps.length, 1); contains(r.result.docs.gaps[0], 'docs/a.md: "x" → y (evidence: z)')
  }],
  // An edit to a declared file is measured by the scope check, so no refuter can vote it away.
  ['[project constitution] the user\'s "leave" on an edited file holds through the finish stage', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'build' }, changed: ['CLAUDE.md'] }, async (r) => {
    const launch = (stage, state, extra = {}) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage, state, ...extra.exec }, changed: ['CLAUDE.md'], cleanReview: true, refuteAll: true, qa: gateQa(['CLAUDE.md']), ...extra.sc })
    const asked = await launch('review', r.result.state)
    eq(asked.result.status, 'needs-human'); deepEq(refuterLabels(asked), [])
    const [decision, ...more] = asked.result.decision_request.context.needs_decision
    eq(more.length, 0); lacks(decision.question, 'take it back by an edit'); for (const o of decision.options) contains(o.consequence, 'do not report another edit to it')
    const closed = await launch('review', asked.result.state, { exec: { proceed: true } })
    eq(closed.result.status, 'stage-done')
    const done = await launch('finish', closed.result.state, { sc: { teBugs: true } })
    eq(done.result.status, 'accepted'); notIncludes(done.labels, 'qa rerun'); contains(promptOf(done, 'verify:tests'), "'CLAUDE.md'")
    // The answer covers this file only.
    const other = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: { ...T2, stage: 'finish', state: closed.result.state }, changed: ['CLAUDE.md', 'docs/charter.md'], qa: gateQa(['CLAUDE.md', 'docs/charter.md']) })
    eq(other.result.phase, 'QA'); eq(other.result.decision_request.context.needs_decision.length, 1); contains(other.result.decision_request.context.needs_decision[0].question, 'docs/charter.md')
  }],
  ['[project constitution] a change that a later scope check no longer lists is not asked about', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'build', skip: [...T2.skip, 'challenge'] }, changed: ['CLAUDE.md'] }, async (r) => {
    eq(r.result.state.escalated.length, 1)
    const v = await runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: T2R({ state: r.result.state }), changed: ['backend/x.py'] })
    includes(v.labels, 'verify:fix r1'); eq(v.result.status, 'stage-done')
  }],
  ['[project constitution] exhausted rounds keep an edited file for the user, and no refuter judges it on the relaunch', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'build' }, changed: ['CLAUDE.md'] }, async (r) => {
    const launch = (state, knobs) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: T2R({ state }), changed: ['CLAUDE.md'], ...knobs })
    const open = await launch(r.result.state, { notFixed: true })
    matches(open.result.decision_request.question, /^Review rounds exhausted/); eq(open.result.state.unresolved.some((f) => f.file === 'CLAUDE.md'), true)
    const again = await launch(open.result.state, { cleanReview: true, refuteAll: true })
    eq(again.result.status, 'needs-human'); eq(again.result.decision_request.context.needs_decision.length, 1)
    for (const p of refuterPrompts(again)) lacks(p, 'differs from')
  }],
  ['[project constitution] a declared file whose name git quotes is held, and accepted once the lead names it', 'dev-team', { profile: declaring([{ file: ACCENTED }]), exec: { ...T2, stage: 'build' }, changed: [QUOTED, '"backend/\\303\\251.py"', '"other/\\303\\251.txt"', '"other/\\377.txt"'] }, async (r) => {
    deepEq(r.result.state.escalated.filter((f) => f.out_of_scope).map((f) => f.file), [ACCENTED])
    const sent = promptOf(r, 'verify:build-scope:backend')
    contains(sent, 'outside the allowed paths: other/\u00e9.txt'); contains(sent, 'other/\\\\377.txt'); lacks(sent, 'allowed paths: backend/'); lacks(sent, 'allowed paths: docs/')
    const named = await runScenario(wf('dev-team'), { profile: declaring([{ file: ACCENTED }]), exec: { ...T2, stage: 'build', lead_files: [ACCENTED] }, changed: [QUOTED] })
    eq(named.result.state.escalated.some((f) => f.out_of_scope), false); eq(named.labels.some((l) => l.includes('-scope')), false)
    contains(promptOf(named, 'verify:build'), `'${QUOTED}'`)
    const state = reviewState(['backend'], { unresolved: [{ file: ACCENTED, severity: 'medium', summary: 's', failure_scenario: 'f', out_of_scope: true }] })
    const closed = await runScenario(wf('dev-team'), { profile: declaring([{ file: ACCENTED }]), exec: T2R({ state, proceed: true }) })
    const done = await runScenario(wf('dev-team'), { profile: declaring([{ file: ACCENTED }]), exec: { ...T2, stage: 'finish', state: closed.result.state }, qa: gateQa([QUOTED]) })
    eq(done.result.status, 'accepted'); contains(promptOf(done, 'qa'), `'${QUOTED}'`)
  }],
  ['[project constitution] a red QA on a declared file goes to the user, the rest to the devs', 'dev-team', { profile: declaring(SOURCES), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, changed: ['CLAUDE.md'], qa: redQa(['out of scope: CLAUDE.md', '/srv/shop/docs/charter.md:8 promises what backend/x.py does not do', 'backend/x.py:3 breaks a rule of CLAUDE.md', 'backend/CLAUDE.md:2 is stale'], 'see code_fixes_needed') }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'QA'); notIncludes(r.labels, 'qa rerun')
    const asked = r.result.decision_request.context.needs_decision.map((d) => d.question)
    eq(asked.length, 2); eq(asked.some((q) => q.startsWith('CLAUDE.md: this file differs from')), true); eq(asked.some((q) => q.startsWith('docs/charter.md: /srv/shop/docs/charter.md:8 promises')), true)
    const sent = promptOf(r, 'qa-fix:backend')
    contains(sent, 'backend/x.py:3 breaks'); contains(sent, 'backend/CLAUDE.md:2 is stale'); lacks(sent, 'out of scope: CLAUDE.md'); lacks(sent, 'charter.md:8 promises')
    contains(sent, 'Only the user changes these files, whatever the report says of them: CLAUDE.md, docs/charter.md.')
    // After the answer QA stays red on the text: said in the result, not asked again, no dev called.
    const again = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: { ...T2, stage: 'finish', state: r.result.state, proceed: true }, changed: ['CLAUDE.md'], qa: redQa(['docs/charter.md:8 is still wrong']) })
    eq(again.result.status, 'not-ready'); eq(again.labels.some((l) => l.startsWith('qa-fix')), false); notIncludes(again.labels, 'qa rerun')
    deepEq(again.result.qa.code_fixes_needed, ['docs/charter.md:8 is still wrong'])
  }],
  ['[project constitution] a scope failure QA only shows in a suite, or after the repair round, still reaches the user', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, changed: ['CLAUDE.md'], qa: redQa([], 'out of scope: CLAUDE.md') }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'QA'); eq(r.labels.some((l) => l.startsWith('qa-fix')), false)
    const late = await runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, qa: (_, label) => redQa([label === 'qa' ? 'backend/x.py:3 fails' : 'out of scope: CLAUDE.md'])() })
    includes(late.labels, 'qa rerun'); eq(late.result.status, 'needs-human'); eq(late.result.decision_request.context.needs_decision.length, 1)
  }],
  // What QA reports outside code_fixes_needed still gets its repair round.
  ['[project constitution] a red gate beside a finding on a declared file still gets its repair round', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) } }, async () => {
    const item = 'CLAUDE.md:8 names a command that no longer exists'
    const launch = (qa, exec) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }), ...exec }, qa })
    for (const [detail, rest] of [[item, { coverage: 'backend 41%: backend/x.py:3-9' }], [item, { audit: 'finding: a skipped test in backend' }], ['2 failed, 30 passed', {}], ['', {}]]) {
      const first = await launch(redQa([item], detail, rest))
      includes(first.labels, 'qa-fix:backend'); eq(first.result.status, 'needs-human')
      eq(first.result.decision_request.context.needs_decision.length, 1); contains(first.result.decision_request.context.needs_decision[0].question, item)
      const sent = promptOf(first, 'qa-fix:backend')
      lacks(sent, '"code_fixes_needed": [\n    "CLAUDE.md:8'); contains(sent, 'Only the user changes these files'); if (rest.coverage) contains(sent, rest.coverage)
      const green = { all_green: true, suites: [{ name: 'gates', passed: true }] }
      const answered = await launch((_, label) => (label === 'qa' ? redQa([item], detail, rest)() : green), { state: first.result.state, proceed: true })
      includes(answered.labels, 'qa-fix:backend'); includes(answered.labels, 'qa rerun'); eq(answered.result.status, 'accepted')
    }
  }],
  ['[project constitution] a code defect QA words with the broken rule first goes to the devs, before and after an answer', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) } }, async () => {
    const launch = (items, state) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state }, qa: redQa(items) })
    const clean = reviewState(['backend'], { reviewClean: true })
    const answered = reviewState(['backend'], { reviewClean: true, history: [{ phase: 'amendments-answered', findings: [{ file: 'CLAUDE.md', line: 8, summary: 'stale' }] }] })
    for (const item of ['CLAUDE.md requires every endpoint to validate input: backend/x.py:3 does not', 'Rule 4 of CLAUDE.md is broken by backend/y.py:9, a new defect', 'CLAUDE.md:4 asks for a check that backend/x.py:3 lacks', 'CLAUDE.md wants no root user, see backend/Dockerfile']) {
      for (const state of [clean, answered]) {
        const r = await launch([item], state)
        contains(promptOf(r, 'qa-fix:backend'), item); includes(r.labels, 'qa rerun'); eq(r.result.status, 'not-ready')
      }
    }
    for (const item of ['CLAUDE.md:8 tells the reader to run backend/old.sh', '`CLAUDE.md` line 8 is stale, e.g. the test command', '/plug/bin/scope-check.sh reports out of scope: CLAUDE.md', 'out of scope: ./CLAUDE.md:1']) {
      const r = await launch([item], clean)
      eq(r.result.status, 'needs-human'); eq(r.result.phase, 'QA'); eq(r.labels.some((l) => l.startsWith('qa-fix')), false)
    }
  }],
  // Pace `auto` runs every stage in one launch: an answer must not pay for the build and the review again.
  ['[project constitution] an answer in an `all` run goes on where the run stopped, however the finding is worded next', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }], { mutation_probes: true }), exec: { ...T3, stage: 'all', components: ['backend'], contract: true }, specialists: true, reviews: byLens({ correctness: [ON_DECLARED.correctness[0]] }) }, async (r) => {
    eq(r.result.status, 'needs-human'); eq(r.result.phase, 'Review'); includes(r.labels, 'build:backend'); includes(r.labels, 'consult:tz'); notIncludes(r.labels, 'probes')
    const profile = declaring([{ file: 'CLAUDE.md' }], { mutation_probes: true })
    const launch = (state, exec, knobs) => runScenario(wf('dev-team'), { profile, exec: { ...T3, stage: 'all', components: ['backend'], contract: true, state, ...exec }, specialists: true, reviews: byLens({ correctness: [{ ...ON_DECLARED.correctness[0], summary: 'the command is out of date' }] }), ...knobs })
    const earlier = /^(?:analysis|pm|architect|consult|contract|build|xcheck|challenge|review|fix)/
    const rebuilt = (run) => run.labels.filter((l) => earlier.test(l))
    const done = await launch(r.result.state, { proceed: true })
    eq(done.result.status, 'accepted'); eq(done.result.review_clean, true); deepEq(rebuilt(done), []); includes(done.labels, 'probes'); includes(done.labels, 'qa')
    deepEq(done.result.state.briefs, r.result.state.briefs)
    // A stop of the tests or of QA goes on from the finish stage: the probes ran before it.
    const item = 'CLAUDE.md:8 names a command that no longer exists'
    for (const [phase, knobs] of [['Tests', { teBugs: [{ file: 'CLAUDE.md', line: 8, summary: 'a gone command', failure_scenario: 'f' }] }], ['QA', { qa: redQa([item]) }]]) {
      const late = await launch(undefined, {}, { reviews: () => [], ...knobs })
      eq(late.result.status, 'needs-human'); eq(late.result.phase, phase)
      const end = await launch(late.result.state, { proceed: true })
      eq(end.result.status, 'accepted'); deepEq(rebuilt(end), []); notIncludes(end.labels, 'probes'); includes(end.labels, 'test-engineer')
    }
    // Without an answer, or with code still open beside the finding, the stages run again.
    includes((await launch(r.result.state, {})).labels, 'build:backend')
    includes((await launch({ ...r.result.state, unresolved: [...r.result.state.unresolved, OPEN[0]] }, { proceed: true })).labels, 'build:backend')
  }],
  // The gate compares changed files with the allowed paths only; the header of the script says so.
  ['[project constitution] limit: an edit to a declared file under a component\'s paths does not stop the run', 'dev-team', { profile: declaring([{ file: 'backend/RULES.md' }]), exec: T2, changed: ['backend/RULES.md'], cleanReview: true }, async (r) => {
    eq(r.result.status, 'accepted'); contains(promptOf(r, 'verify:build'), "'backend/'")
    const outside = await runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: T2, changed: ['CLAUDE.md'], cleanReview: true })
    eq(outside.result.status, 'needs-human'); eq(outside.result.phase, 'Review')
  }],
  // An absolute path may be the declared file or one of the same name: the question gives the path.
  ['[project constitution] a finding on an absolute path is asked under that path, and an answer on another file does not close it', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: ['/srv/shop/backend/CLAUDE.md', '/srv/shop/CLAUDE.md', 'CLAUDE.md'].map((file) => ({ file, line: 3, severity: 'medium', summary: 'code defect', failure_scenario: 'f' })) }) }, async (r) => {
    const profile = declaring([{ file: 'CLAUDE.md' }])
    const at = (file, summary = 'code defect') => ({ file, line: 3, severity: 'medium', summary, failure_scenario: 'f' })
    const review = (state, findings, exec) => runScenario(wf('dev-team'), { profile, exec: T2R({ state, ...exec }), reviews: byLens({ correctness: findings }) })
    const questions = (run) => run.result.decision_request.context.needs_decision.map((d) => d.question).sort()
    eq(r.result.status, 'needs-human'); eq(r.labels.some((l) => l.startsWith('fix ')), false)
    const [nested, own, ...more] = questions(r)
    eq(more.length, 0); eq(nested.startsWith('/srv/shop/backend/CLAUDE.md: code defect'), true); contains(nested, 'another file of that name')
    eq(own.startsWith('CLAUDE.md: code defect'), true); contains(own, 'Reported on /srv/shop/CLAUDE.md.'); lacks(own, 'backend/CLAUDE.md')
    // The root file answered: the same text at the same line of the other file is still asked.
    const root = await review(reviewState(['backend']), [at('/srv/shop/CLAUDE.md')])
    const open = { ...root.result.state, unresolved: [...root.result.state.unresolved, OPEN[0]] }
    for (const other of ['/srv/shop/backend/CLAUDE.md', '/srv/shop/vendor/CLAUDE.md']) {
      const v = await review(open, [at('/srv/shop/CLAUDE.md'), at('CLAUDE.md'), at(other)], { proceed: true })
      eq(questions(v).length, 1); contains(questions(v)[0], other); lacks(questions(v)[0], 'You already answered')
      // Answered in its turn, it is not asked again under the same path.
      const closed = await review({ ...v.result.state, unresolved: [...v.result.state.unresolved, OPEN[0]] }, [at(other)], { proceed: true })
      includes(closed.types, 'reviewer-correctness'); eq(closed.result.status, 'stage-done')
    }
    // One question for one place keeps every path it was reported on.
    const both = await review(reviewState(['backend']), [at('/srv/shop/CLAUDE.md'), at('/srv/shop/vendor/CLAUDE.md', 'other defect')])
    eq(questions(both).length, 1); contains(questions(both)[0], 'Reported on /srv/shop/CLAUDE.md, /srv/shop/vendor/CLAUDE.md.')
  }],
  ['[project constitution] of two declared files that share a name, the question names the one reported', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }, { file: 'docs/CLAUDE.md' }]), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: '/srv/shop/docs/CLAUDE.md', line: 3, severity: 'medium', summary: 'stale', failure_scenario: 'f' }] }) }, async (r) => {
    const profile = declaring([{ file: 'CLAUDE.md' }, { file: 'docs/CLAUDE.md' }])
    deepEq(r.result.state.unresolved.map((f) => f.file), ['docs/CLAUDE.md'])
    const q = await runScenario(wf('dev-team'), { profile, exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, qa: redQa(['/srv/shop/docs/CLAUDE.md:3 is stale']) })
    deepEq(q.result.state.unresolved.map((f) => f.file), ['docs/CLAUDE.md'])
  }],
  ['[project constitution] after an answer on the root file, a bug or a QA item on an absolute path of another file is asked', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) } }, async () => {
    const state = reviewState(['backend'], { reviewClean: true, history: [{ phase: 'amendments-answered', findings: [{ file: 'CLAUDE.md', line: 8, summary: 'stale', lens: 'bugfix' }] }] })
    const launch = (knobs) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state }, ...knobs })
    const nested = '/srv/shop/backend/CLAUDE.md'
    for (const [phase, knobs] of [['Tests', { teBugs: [{ file: nested, line: 2, summary: 'gone', failure_scenario: 'f' }] }], ['QA', { qa: redQa([`${nested}:2 is stale`]) }], ['QA', { qa: redQa([`out of scope: ${nested}`]) }]]) {
      const v = await launch(knobs)
      eq(v.result.status, 'needs-human'); eq(v.result.phase, phase); eq(v.result.decision_request.context.needs_decision.length, 1)
      eq(v.result.decision_request.context.needs_decision[0].question.startsWith(`${nested}: `), true)
    }
  }],
  // The test engineer runs again on every finish launch and never words a bug the same way.
  ['[project constitution] one answer closes a proven bug on a declared file, however it is worded next', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) } }, async () => {
    const bug = (summary, line) => [{ file: 'CLAUDE.md', ...(line ? { line } : {}), summary, failure_scenario: 'f' }]
    const launch = (teBugs, exec) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', ...exec }, teBugs })
    for (const line of [undefined, 3]) {
      const first = await launch(bug('the command is gone', line), { state: reviewState(['backend'], { reviewClean: true }) })
      eq(first.result.phase, 'Tests'); for (const o of first.result.decision_request.context.needs_decision[0].options) contains(o.consequence, 'are not asked')
      const again = await launch(bug('make test no longer exists', line && line + 1), { state: first.result.state, proceed: true })
      eq(again.result.status, 'accepted'); includes(again.labels, 'qa'); eq(again.labels.some((l) => l.startsWith('bugfix')), false)
      eq(again.result.tests.bugs[0].summary, 'make test no longer exists')
    }
    // An answer about a review finding covers no bug proven later: that is asked, once, with the answer named.
    const reviewed = reviewState(['backend'], { reviewClean: true, history: [{ phase: 'amendments-answered', findings: [{ file: 'CLAUDE.md', line: 8, summary: 'stale promise', lens: 'correctness' }] }] })
    const asked = await launch(bug('the command is gone'), { state: reviewed })
    eq(asked.result.phase, 'Tests'); contains(asked.result.decision_request.context.needs_decision[0].question, 'You already answered this about this file: stale promise.')
    eq((await launch(bug('make test no longer exists'), { state: asked.result.state, proceed: true })).result.status, 'accepted')
  }],
  ['[project constitution] a check that now allows the docs paths does not settle an edit to a declared file there', 'dev-team', { profile: declaring([{ file: 'docs/principles.md' }]), exec: { ...T2, stage: 'build' }, changed: ['docs/principles.md'] }, async (r) => {
    eq(r.result.state.escalated.length, 1)
    const review = (extra) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'docs/principles.md' }]), exec: T2R({ state: r.result.state, ...extra }), changed: ['docs/principles.md'], reviews: byLens({ correctness: [{ file: 'docs/a.md', line: 2, severity: 'medium', summary: 'wrong', failure_scenario: 'f' }] }) })
    const v = await review({})
    includes(v.labels, 'fix r1:docs'); contains(promptOf(v, 'verify:fix r1'), "'docs/'")
    eq(v.result.status, 'needs-human'); eq(v.result.decision_request.context.needs_decision.length, 1); contains(v.result.decision_request.context.needs_decision[0].question, 'docs/principles.md: this file differs from')
    // Both files listed at the build check: the docs fix widens the paths before verify:challenge.
    const both = await runScenario(wf('dev-team'), { profile: declaring([{ file: 'docs/principles.md' }]), exec: { ...T2, stage: 'build' }, changed: ['docs/principles.md', 'docs/a.md'] })
    includes(both.labels, 'verify:build-scope:docs'); deepEq(both.result.state.escalated.map((f) => f.file), ['docs/principles.md'])
    // The lead vouches for the user's own change.
    eq((await review({ lead_files: ['docs/principles.md'] })).result.status, 'stage-done')
  }],
  // The same loss through a glob: the script must read `**` as scope-check.sh does.
  ['[project constitution] a check that now allows the docs paths through a ** glob does not settle the edit either', 'dev-team', { profile: declaring([{ file: 'docs/rules/p.md' }]), exec: { ...T2, stage: 'build' }, changed: ['docs/rules/p.md'] }, async () => {
    for (const [glob, declared, fixed] of [['docs/**', 'docs/rules/p.md', 'docs/a.md'], ['docs/**/*.md', 'docs/principles.md', 'docs/guide/a.md']]) {
      const profile = { ...declaring([{ file: declared }]), docs: { ...template.docs, paths: [glob] } }
      const launch = (exec, knobs) => runScenario(wf('dev-team'), { profile, exec, changed: [declared], ...knobs })
      const built = await launch({ ...T2, stage: 'build' })
      deepEq(built.result.state.escalated.map((f) => f.file), [declared])
      const v = await launch(T2R({ state: built.result.state }), { reviews: byLens({ correctness: [{ file: fixed, line: 2, severity: 'medium', summary: 'wrong', failure_scenario: 'f' }] }) })
      includes(v.labels, 'fix r1:docs'); contains(promptOf(v, 'verify:fix r1'), `'${glob}'`)
      eq(v.labels.some((l) => l.startsWith('verify:fix r1-scope')), false) // the check was clean
      eq(v.result.status, 'needs-human'); eq(v.result.decision_request.context.needs_decision.length, 1); contains(v.result.decision_request.context.needs_decision[0].question, `${declared}: this file differs from`)
    }
  }],
  ['[scope] the paths QA gets reach scope-check.sh as they are written, whatever characters they hold', 'dev-team', { profile: { ...declaring([{ file: 'docs/$(id).md' }]), components: [{ ...template.components[0], paths: ['src/$lib/', 'app/(auth)/', 'web/[id]/', 'plugins/**', 'a;b&c/', 'plain-1/x_y.z'], tests: ["it's/"] }] }, exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true, history: [{ phase: 'amendments-answered', findings: [{ file: 'docs/$(id).md', summary: 's', out_of_scope: true }] }] }) }, teBugs: true }, (r) => {
    const words = (/Allowed paths for the scope gate: (.*)\.\n/.exec(promptOf(r, 'qa')) || [])[1]
    const read = execFileSync('bash', ['-c', `printf '%s\\n' ${words}`], { cwd: root, encoding: 'utf8' }).trimEnd().split('\n')
    deepEq(read, ['src/$lib/', 'app/(auth)/', 'web/[id]/', 'plugins/**', 'a;b&c/', 'plain-1/x_y.z', "it's/", 'docs/$(id).md'])
  }],
  ['[project constitution] another defect on an answered line is asked, with the earlier answer named', 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens(ON_DECLARED) }, async (r) => {
    const state = { ...r.result.state, unresolved: [...r.result.state.unresolved, OPEN[0]] }
    const leak = { ...ON_DECLARED.correctness[0], severity: 'high', summary: 'the new text leaks a token' }
    const v = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state, proceed: true }), reviews: byLens({ correctness: [ON_DECLARED.correctness[0]], security: [leak] }) })
    eq(v.result.status, 'needs-human')
    const [asked, ...more] = v.result.decision_request.context.needs_decision
    eq(more.length, 0); contains(asked.question, 'CLAUDE.md: the new text leaks a token'); contains(asked.question, 'Also reported there: stale command.'); contains(asked.question, 'You already answered this on the same line: stale command.')
    // Answered in its turn, neither text is asked again.
    const closed = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state: { ...v.result.state, unresolved: [...v.result.state.unresolved, OPEN[0]] }, proceed: true }), reviews: byLens({ correctness: [ON_DECLARED.correctness[0]], security: [leak] }) })
    includes(closed.types, 'reviewer-security'); eq(closed.result.status, 'stage-done')
  }],
  ["[project constitution] the user's answer lasts over later launches", 'dev-team', { profile: declaring(SOURCES), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens(ON_DECLARED) }, async (r) => {
    // The launch that closes the findings stops in Probes, so the next one has no proceed.
    const profile = declaring(SOURCES, { mutation_probes: true })
    const state = { ...r.result.state, reports: { backend: { ...r.result.state.reports.backend, tests_added: ['t1'] } } }
    const probes = await runScenario(wf('dev-team'), { profile, exec: T2R({ state, proceed: true }), probeEscalate: true })
    eq(probes.result.phase, 'Probes'); eq(probes.result.decision_request.context.needs_decision, undefined)
    const again = await runScenario(wf('dev-team'), { profile, exec: T2R({ state: probes.result.state }), reviews: byLens({ correctness: ON_DECLARED.correctness.slice(0, 2) }) })
    includes(again.types, 'reviewer-correctness'); eq(again.result.status, 'stage-done')
    const finish = await runScenario(wf('dev-team'), { profile, exec: { ...T2, stage: 'finish', state: again.result.state }, teBugs: [{ file: 'CLAUDE.md', line: 3, summary: 'stale command', failure_scenario: 'f' }] })
    includes(finish.labels, 'verify:tests'); eq(finish.result.status, 'accepted')
  }],
  // ---- test engineer: behaviours the scenarios above leave open ----
  ['te: [project constitution] two declared files changed in one run are both held and both asked', 'dev-team', { profile: declaring(SOURCES), exec: { ...T2, stage: 'build' }, changed: ['CLAUDE.md', 'docs/charter.md'] }, async (r) => {
    deepEq(r.result.state.escalated.filter((f) => f.out_of_scope).map((f) => f.file).sort(), ['CLAUDE.md', 'docs/charter.md'])
    const v = await runScenario(wf('dev-team'), { profile: declaring(SOURCES), exec: T2R({ state: r.result.state }), cleanReview: true, refuteAll: true })
    eq(v.result.status, 'needs-human'); deepEq(v.result.decision_request.context.needs_decision.map((d) => d.question.split(':')[0]).sort(), ['CLAUDE.md', 'docs/charter.md'])
  }],
  ['te: [project constitution] a finding reported on an absolute path lends that path to no other finding on the file', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: [{ file: '/srv/shop/CLAUDE.md', line: 3, severity: 'medium', summary: 'first', failure_scenario: 'f' }, { file: 'CLAUDE.md', line: 9, severity: 'medium', summary: 'second', failure_scenario: 'f' }, { file: 'CLAUDE.md', line: 12, severity: 'medium', summary: 'first', failure_scenario: 'f' }] }) }, (r) => {
    const asked = r.result.decision_request.context.needs_decision.map((d) => d.question)
    eq(asked.length, 3); eq(asked.filter((q) => q.includes('Reported on /srv/shop/CLAUDE.md.')).length, 1)
  }],
  // A profile without the key costs what it cost before the key existed.
  ['te: a red QA without a declared constitution: no extra verifier call, and the dev gets each item as a finding', 'dev-team', { profile: profileWith({}), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, qa: redQa(['CLAUDE.md:8 is stale', 'backend/x.py:3 fails']) }, (r) => {
    deepEq(r.labels.filter((l) => l.includes('qa')), ['qa', 'qa-fix:backend', 'qa rerun']); eq(r.result.status, 'not-ready')
    for (const item of ['CLAUDE.md:8 is stale', 'backend/x.py:3 fails']) contains(promptOf(r, 'qa-fix:backend'), `"summary": "${item}"`)
    lacks(promptOf(r, 'qa-fix:backend'), 'Only the user changes these files')
  }],
  ['te: [project constitution] a red QA that names nothing still gets its repair round, and a green rerun is not checked again', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) } }, async () => {
    for (const profile of [profileWith({}), declaring([{ file: 'CLAUDE.md' }])]) {
      const r = await runScenario(wf('dev-team'), { profile, exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, qa: (_, label) => ({ all_green: label !== 'qa', suites: [{ name: 'tests', passed: true }] }) })
      includes(r.labels, 'qa-fix:backend'); includes(r.labels, 'qa rerun'); notIncludes(r.labels, 'verify:qa rerun'); eq(r.result.status, 'accepted')
    }
  }],
  ['te: [project constitution] of two red suites, the one that is not about a declared file gets the repair round', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, qa: () => ({ all_green: false, suites: [{ name: 'gates', passed: false, detail: 'out of scope: CLAUDE.md' }, { name: 'tests', passed: false, detail: '2 failed, 30 passed' }], code_fixes_needed: ['out of scope: CLAUDE.md'] }) }, (r) => {
    includes(r.labels, 'qa-fix:backend'); contains(promptOf(r, 'qa-fix:backend'), '2 failed, 30 passed')
    eq(r.result.status, 'needs-human'); eq(r.result.decision_request.context.needs_decision.length, 1)
  }],
  ['te: [project constitution] a QA item that places the defect in a file outside every profile path goes to the devs', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) } }, async () => {
    for (const item of ['CLAUDE.md wants a lint target, Justfile:3 has none', 'CLAUDE.md wants a pinned version, setup.cfg has none', 'CLAUDE.md:4 wants a lint target, unlike setup.cfg, and Justfile:3 has none']) {
      const r = await runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, stage: 'finish', state: reviewState(['backend'], { reviewClean: true }) }, qa: redQa([item]) })
      contains(promptOf(r, 'qa-fix:backend'), item); eq(r.result.status, 'not-ready')
    }
  }],
  ['te: [project constitution] an answer in an `all` run does not skip the build of a component that has no report', 'dev-team', { profile: declaring([{ file: 'CLAUDE.md' }]), exec: T2 }, async () => {
    const both = ['backend', 'frontend']
    const state = reviewState(both, { unresolved: [{ file: 'CLAUDE.md', line: 3, severity: 'medium', summary: 'stale', failure_scenario: 'f' }] })
    const launch = (reports) => runScenario(wf('dev-team'), { profile: declaring([{ file: 'CLAUDE.md' }]), exec: { ...T2, components: both, state: { ...state, reports }, proceed: true }, cleanReview: true })
    includes((await launch({ backend: state.reports.backend })).labels, 'build:frontend')
    eq((await launch(state.reports)).labels.some((l) => l.startsWith('build:')), false)
  }],
  ['te: a review round that refutes nothing adds no refuted entry to the history', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }) }, (r) => {
    eq(r.result.status, 'stage-done'); includes(r.labels, 'fix r1:backend'); eq(r.result.state.history.some((h) => h.refuted), false)
  }],
  ['te: a refuted summary of 400 characters is kept whole, one of 401 is cut', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), refuteAll: true, reviews: byLens({ correctness: [400, 401].map((n) => ({ file: 'backend/x.py', line: n, severity: 'low', summary: 's'.repeat(n), failure_scenario: 'f' })) }) }, (r) => {
    const kept = Object.fromEntries(r.result.state.history.find((h) => h.phase === 'review r1').refuted.map((f) => [f.line, f.summary]))
    eq(kept[400], 's'.repeat(400)); eq(kept[401], `${'s'.repeat(400)} [cut]`)
  }],
  ['te: [constitution] an ad-hoc specialist sent the constant still runs on the model and effort the launch names', 'dev-team', { profile: profileWith({}), exec: { ...T3, models: { adhoc: 'haiku' }, effort: { adhoc: 'low' } }, specialists: true }, (r) => {
    for (const label of ['consult:tz', 'review:sql r1']) { const c = r.calls.find((x) => x.label === label); eq(c.model, 'haiku'); eq(c.effort, 'low') }
  }],
  ['the review keeps what the refuters turned down, with the reason', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), reviews: byLens({ correctness: OPEN.map(({ file, line, severity, summary, failure_scenario }) => ({ file, line, severity, summary, failure_scenario })) }), refutes: '"summary": "open two"' }, (r) => {
    const kept = r.result.state.history.filter((h) => h.phase === 'review r1')
    eq(kept.length, 1); deepEq(kept[0].refuted.map((f) => [f.summary, f.verdict_reason]), [['open two', 'r']])
    deepEq(fixFindings(r).map((f) => f.summary), ['open one']); eq(r.result.summary.findings_confirmed, 1)
  }],
  // state goes back whole at every launch, so what a refuted finding leaves there is bounded.
  ['a refuted finding is kept as a short record, with the text of every merged copy', 'dev-team', { profile: profileWith({}), exec: T2R({ state: reviewState(['backend']) }), refuteAll: true, reviews: byLens({ correctness: [{ file: 'backend/x.py', line: 7, severity: 'high', summary: 'first', failure_scenario: 'S'.repeat(5000), suggested_fix: 'F'.repeat(5000) }], security: [{ file: 'backend/x.py', line: 7, severity: 'low', summary: `second ${'t'.repeat(5000)}`, failure_scenario: 'g' }] }) }, (r) => {
    const [record, ...more] = r.result.state.history.find((h) => h.phase === 'review r1').refuted
    eq(more.length, 0); deepEq(Object.keys(record).sort(), ['file', 'lens', 'line', 'severity', 'summary', 'verdict_reason'])
    eq(record.lens, 'correctness, security'); eq(record.line, 7); eq(record.summary.startsWith('first; second ttt'), true); eq(record.summary.endsWith(' [cut]'), true)
    eq(JSON.stringify(record).length < 1000, true)
  }],
  ['[constitution] the constant is one region before the models, the same text in the three scripts', 'dev-team', { profile: profileWith({}), exec: T2 }, () => {
    const text = constitutionOf('dev-team')
    eq(text.startsWith('## Constitution\n'), true)
    for (const named of ['`Conclave constitution, version`', '`conclave:constitution`', '`skills/constitution/SKILL.md`', '`Conclave constitution not loaded`', 'do no work']) contains(text, named)
    // The rule only: no article line, no precedence line, no version a release would change.
    eq(/^- `/m.test(text), false); lacks(text, 'No waiver'); eq(/\d+\.\d+/.test(text), false)
    for (const script of SCRIPTS) {
      eq(constitutionOf(script), text)
      const src = fs.readFileSync(wf(script), 'utf8')
      eq(occurrences(src, '// ---- constitution (generated'), 1); eq(occurrences(src, '// ---- end of the constitution ----\n// ---- models and effort'), 1)
    }
  }],
  ['[constitution] ad-hoc specialists get the constant and the plugin directory, then their brief, then the task', 'dev-team', { profile: profileWith({}), exec: T3, specialists: true }, async (r) => {
    const bare = await runScenario(wf('dev-team'), { profile: profileWith({}), exec: { ...T3, plugin_root: undefined }, specialists: true })
    for (const [run, pluginRoot] of [[r, '/plug'], [bare, '']]) {
      eq(run.result.status, 'accepted')
      for (const [label, spec] of [['consult:tz', SPECIALISTS[0]], ['review:sql r1', SPECIALISTS[1]]]) {
        includes(run.labels, label); eq(promptOf(run, label).startsWith(`${opening('dev-team', pluginRoot)}${spec.brief}\n\n---\n\nProject: ${template.name}.`), true)
      }
    }
  }],
  ['[constitution] the profile loader gets the constant, and the plugin directory when the launch gives it', 'dev-team', { rawArgs: 'build a thing', exec: {} }, async (r) => {
    for (const [script, exec] of [['dev-team', T2], ['plan-team', PT], ['review-team', RT]]) {
      const typed = script === 'dev-team' ? r : await runScenario(wf(script), { rawArgs: 'x', exec: {} })
      eq(promptOf(typed, 'profile').startsWith(`${opening(script, '')}Read the file .claude/conclave.json`), true)
      const launched = await runScenario(wf(script), { exec })
      eq(promptOf(launched, 'profile').startsWith(`${opening(script, '/plug')}Read the file .claude/conclave.json`), true)
    }
  }],
  // Changed expectation (0.6.0): an ad-hoc reviewer also takes a second look and may close a finding.
  ['[constitution] briefs_from_files: every role call reads its role file', 'dev-team', { profile: profileWith({}), exec: { ...T3, briefs_from_files: true }, specialists: true }, async (r) => {
    const p = await runScenario(wf('plan-team'), { profile: profileWith({}), exec: { ...PT, briefs_from_files: true } })
    const v = await runScenario(wf('review-team'), { profile: profileWith({}), exec: { ...RT, briefs_from_files: true } })
    eq(r.result.status, 'accepted'); eq(p.labels.join(','), 'analysis,pm,architect'); eq(v.calls.length > 3, true)
    const adhoc = (c) => c.label === 'consult:tz' || /^(review|reread|close):sql /.test(c.label)
    for (const c of [...r.calls.filter((c) => !adhoc(c)), ...p.calls, ...v.calls]) {
      eq(c.agentType, undefined); eq(c.prompt.startsWith('First read the file /plug/agents/'), true); eq(ROLES.has(fallbackRole(c.prompt)), true)
    }
  }],
  ['[constitution] the invariant reports a specialist or a loader sent without the constant', 'dev-team', { profile: profileWith({}), exec: T3, specialists: true }, async () => {
    const without = (kept) => (src) => {
      const bad = src.replace(`agent(withConstitution(${kept})`, () => `agent(${kept}`)
      if (bad === src) throw new Error(`no variant built for ${kept}`)
      return bad
    }
    const reported = (script, sc) => runScenario(wf(script), sc).then(() => 'nothing', (e) => e.message)
    const adhoc = await reported('dev-team', { profile: profileWith({}), exec: T3, specialists: true, edit: without('`${spec.brief}\\n\\n---\\n\\n${prompt}`') })
    matches(adhoc, /^agent call\(s\) without the constitution: consult:tz, review:sql r1/)
    for (const script of SCRIPTS) eq(await reported(script, { rawArgs: 'x', exec: {}, edit: without('prompt') }), 'agent call(s) without the constitution: profile')
  }],

  // ---- the project's own constitution -------------------------------------------------------
  ['[project constitution] no key and an empty list leave every prompt without the paragraph, and the same', 'dev-team', { profile: profileWith({}), exec: T3, specialists: true }, async (r) => {
    const launches = [['dev-team', T3], ['plan-team', { ...PT, mode: 'design' }], ['review-team', RT]]
    for (const [script, exec] of launches) {
      const absent = script === 'dev-team' ? r : await runScenario(wf(script), { profile: profileWith({}), exec })
      const empty = await runScenario(wf(script), { profile: declaring([]), exec, specialists: true })
      lacksParagraph(absent); lacksParagraph(empty); deepEq(empty.calls.map((c) => c.prompt), absent.calls.map((c) => c.prompt))
      contains(absent.calls[0].prompt, `${THREAT}Task:\n`)
    }
  }],
  ['[project constitution] every context block of every dev-team stage names the sources', 'dev-team', { profile: declaring(SOURCES), exec: { ...T3, stage: 'analysis' } }, async (r) => {
    const exec = { ...T3, contract: true, design: 'duel', mode: 'design' }
    const knobs = { profile: declaring(SOURCES, { mutation_probes: true }), specialists: true, scopeFails: true, teBugs: true, qaRed: true }
    carriesParagraph(r)
    let state = r.result.state
    for (const stage of ['plan', 'build', 'review', 'finish']) {
      const s = await runScenario(wf('dev-team'), { ...knobs, exec: { ...exec, stage, state } })
      eq(s.result.status, stage === 'finish' ? 'accepted' : 'stage-done'); carriesParagraph(s)
      state = s.result.state
    }
  }],
  ['[project constitution] plan-team: analysis, design study, pm and architect name the sources', 'plan-team', { profile: declaring(SOURCES), exec: { ...PT, mode: 'design' } }, (r) => {
    eq(r.labels.join(','), 'analysis,design-study,pm,architect'); carriesParagraph(r)
    for (const c of r.calls) contains(c.prompt, PARAGRAPH)
  }],
  ['[project constitution] review-team: lenses and refuters name the sources', 'review-team', { profile: declaring(SOURCES), exec: RT }, (r) => {
    includes(r.types, 'refuter'); includes(r.types, 'reviewer-stack'); carriesParagraph(r)
    for (const c of r.calls) contains(c.prompt, PARAGRAPH)
  }],
  ['[project constitution] a build launched from the state of a plan, without a profile, still names the sources', 'dev-team', { profile: declaring(SOURCES), exec: { ...T3, stage: 'plan' } }, async (r) => {
    const b = await runScenario(wf('dev-team'), { exec: { ...T3, stage: 'build', state: r.result.state } })
    eq(b.result.status, 'stage-done'); notIncludes(b.labels, 'profile'); carriesParagraph(b); contains(promptOf(b, 'build:backend'), PARAGRAPH)
  }],
  ['[project constitution] a string launch whose loaded profile declares sources names them', 'dev-team', { rawArgs: 'x', exec: {}, loadedProfile: declaring(SOURCES) }, async (r) => {
    for (const run of [r, await runScenario(wf('plan-team'), { rawArgs: 'x', exec: {}, loadedProfile: declaring(SOURCES) }), await runScenario(wf('review-team'), { rawArgs: 'x', exec: {}, loadedProfile: declaring(SOURCES) })]) {
      eq(run.labels[0], 'profile'); lacks(promptOf(run, 'profile'), 'Project constitution ('); carriesParagraph(run)
    }
  }],
  ['[project constitution] the validation and the paragraph are the same text in the three scripts, with no free variable', 'review-team', { profile: profileWith({}), exec: RT, cleanReview: true }, () => {
    for (const script of SCRIPTS) {
      eq(constitutionBlock(script), constitutionBlock('dev-team'))
      const { constitutionSources, constitutionText } = sharedFunctions(script)
      eq(constitutionText(constitutionSources({ constitution: SOURCES })), `${PARAGRAPH}\n\n`)
      for (const none of [{}, { constitution: null }, { constitution: [] }]) eq(constitutionText(constitutionSources(none)), '')
    }
  }],
  // Lengths are code points, as in the schema: an emoji counts once.
  ['[project constitution] values at the limits are accepted', 'plan-team', { profile: declaring([{ file: 'docs/a..b.md', absolutes: ['\u{1F512}'.repeat(120)] }, { file: '\u{1F512}'.repeat(200) }, { file: '.agents/...', set_aside: ['# not a mark: ~/x'] }]), exec: PT }, (r) => {
    eq(r.result.status, 'accepted'); contains(r.calls[0].prompt, `- "docs/a..b.md": absolutes "${'\u{1F512}'.repeat(120)}"; engineering (none); set aside (none)\n`)
  }],
  // The profile schema and the script must agree on every string (null for the whole key aside):
  // the string rules are read from the schema itself, so a change on one side alone is seen.
  ['[project constitution] the script and the profile schema accept and reject the same files and headings', 'review-team', { profile: profileWith({}), exec: RT, cleanReview: true }, () => {
    const schema = JSON.parse(fs.readFileSync(path.join(root, 'plugins/conclave/schemas/conclave.schema.json'), 'utf8'))
    const source = schema.properties.constitution.items
    const resolve = (s) => (s.$ref ? schema.$defs[s.$ref.replace('#/$defs/', '')] : s)
    deepEq(Object.keys(source.properties).sort(), ['absolutes', 'engineering', 'file', 'set_aside']); deepEq(source.required, ['file']); eq(source.additionalProperties, false)
    const allows = (rule, v) => {
      const other = Object.keys(rule).filter((k) => !['type', 'minLength', 'maxLength', 'pattern', 'description'].includes(k))
      if (rule.type !== 'string' || !rule.pattern || other.length) throw new Error(`string rule this test cannot read: ${other.join(', ')}`)
      return [...v].length >= rule.minLength && [...v].length <= rule.maxLength && new RegExp(rule.pattern, 'u').test(v)
    }
    const { constitutionSources } = sharedFunctions('review-team')
    const accepts = (s) => { try { constitutionSources({ constitution: [s] }); return true } catch { return false } }
    const samples = ['', ' ', 'a', 'a.md', '.', './a', '...', 'a..b', 'a/...', '..', '../a', 'a/..', 'a/../b', '..\\a', 'a\\..\\b', '/a', '\\a', '~', '~/a', 'a/~b', 'C:', 'c:a', 'ab:c', '1:a', '# a', '"a"', '$& $1']
    for (let code = 0; code <= 0xa0; code++) samples.push(`a${String.fromCharCode(code)}`, `a${String.fromCharCode(code)}b`)
    for (const ch of ['\u2027', '\u2028', '\u2029', '\u202a', '\ufeff']) samples.push(`a${ch}b`, `a${ch}`)
    for (const n of [119, 120, 121, 199, 200, 201]) samples.push('a'.repeat(n), '\u{1F512}'.repeat(n))
    const differ = []
    for (const v of samples) {
      if (accepts({ file: v }) !== allows(source.properties.file, v)) differ.push(['file', v])
      for (const key of ['absolutes', 'engineering', 'set_aside']) if (accepts({ file: 'a.md', [key]: [v] }) !== allows(resolve(source.properties[key]).items, v)) differ.push([key, v])
    }
    deepEq(differ, [])
  }],
  ...BAD_CONSTITUTIONS.map(([what, value, names, secret]) => [`[project constitution] ${what} stops the launch before any agent, or right after the loader`, 'dev-team', { profile: profileWith({}), exec: T2 }, async () => {
    for (const [script, exec] of [['dev-team', T2], ['plan-team', PT], ['review-team', RT]]) {
      eq(await refused(script, { profile: declaring(value), exec }, names, secret), '')
      eq(await refused(script, { exec, loadedProfile: declaring(value) }, names, secret), 'profile')
    }
    eq(await refused('dev-team', { exec: { ...T2, state: { profile: declaring(value) } } }, names, secret), '')
  }]),
]

function contains(text, needle) { if (!String(text).includes(needle)) throw new Error(`expected the text to contain ${JSON.stringify(needle)}`) }
function lacks(text, needle) { if (String(text).includes(needle)) throw new Error(`expected the text not to contain ${JSON.stringify(needle)}`) }
function matches(text, re) { if (!re.test(String(text))) throw new Error(`expected ${JSON.stringify(text)} to match ${re}`) }
// Deep equality with object keys compared in sorted order.
const canon = (v) => Array.isArray(v) ? v.map(canon) : (v && typeof v === 'object') ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, canon(v[k])])) : v
function deepEq(a, b) { const x = JSON.stringify(canon(a)); const y = JSON.stringify(canon(b)); if (x !== y) throw new Error(`expected ${y}, got ${x}`) }
function eq(a, b) { if (a !== b) throw new Error(`expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`) }
function includes(list, x) { if (!list.includes(x)) throw new Error(`expected ${JSON.stringify(list)} to include ${JSON.stringify(x)}`) }
function notIncludes(list, x) { if (list.includes(x)) throw new Error(`expected ${JSON.stringify(list)} not to include ${JSON.stringify(x)}`) }

let failed = 0
for (const [name, script, sc, check] of cases) {
  try {
    let r
    try { r = await runScenario(wf(script), sc) } catch (e) {
      if (name.includes('throws') && /task is required/.test(e.message)) { console.log(`ok   ${name}`); continue }
      throw e
    }
    await check(r)
    console.log(`ok   ${name}`)
  } catch (e) {
    failed++
    console.log(`FAIL ${name}: ${e.message}`)
  }
}
console.log(`${cases.length - failed} passed, ${failed} failed`)
process.exit(failed ? 1 : 0)
