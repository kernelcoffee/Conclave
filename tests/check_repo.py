#!/usr/bin/env python3
"""Repository consistency checks.

    python3 -I tests/check_repo.py [--base <git-ref>]

- every JSON file parses;
- the profile template validates against the profile schema (needs `jsonschema`);
- every stack listed in the schema enum has a skills/stack-<name>/SKILL.md, and back;
- plugin.json and marketplace.json carry the same version;
- the plan template opens with the Analysis (Request, Current state, Constraints,
  Unknowns) before the Functional spec, keeps no Current state in the Technical spec, and
  starts Steps with the analysis step, before `plan`; the check is first run on known-bad
  variants so a check that rejects nothing fails too;
- the lead, the continue skill and the plan skill name the analysis step, its confirmed
  mark, `state.analysis` and the analysis stage verbatim; the lead and the plan skill no
  longer write the retired fixed T3 line, the two `skipped` marks or
  `design_study.current_state`; the lead puts the analysis checkpoint before the approval
  gate;
- the ANALYSIS return shape names the same fields in both workflow scripts and in the
  architect's "What you return", with the same four required, and DESIGN_STUDY no longer
  carries `current_state`; the check is first run on known-bad variants as well;
- the replaced step wording (`analysis confirmed by the user`, the n/a mark) appears in no
  file that describes the step, the README and every Markdown file under docs/ but the plan
  documents included; the check is first run on known-bad trees as well; the Proposed model
  placeholder points at the Current state diagram under Analysis; the template and the lead
  name the same Status values;
- plan documents stay local by default: the schema declares `docs.commit_plans` as a boolean
  with default `false` and a description, the lead names `commit_plans`, and no statement that
  made a plan a committed file remains in the lead, the plan template, the init skill or the
  schema; the check is first run on known-bad variants as well;
- lead.md step 2 adds both ignore lines, ignores only plan-named files in a plans directory
  that tracks other documents, gives the one-time notice, never untracks, and keeps
  `.gitignore` in `exec.lead_files` while it differs from the base; its Commit proposal puts
  the lead's own files in a slice of their own and the plan document in none by default;
- the lead lets a request in the task commit the plan without changing the profile and sets
  Status `done` in the local document; /conclave:plan step 3 names both ignore lines;
  /conclave:continue needs the plan document on this machine and ties a run from another
  machine to committed plans; /conclave:init says plans are not committed by default and does
  not ask about the opt-in; the profile template leaves `docs.commit_plans` out; the check is
  first run on known-bad variants as well;
- the schema declares `docs.diataxis` as a boolean with a description and no default, and the
  profile template leaves it out; the writing pack has a `## Diátaxis` section naming the four
  directories, keeps "Document kinds" and the Mermaid patterns, and limits the keep-the-structure
  rule to projects that do not use Diátaxis; the docs-writer and the lead name `docs.diataxis`
  without naming the directories, the docs-writer points to the pack and reports unfixable links
  under `gaps`, the lead asks with AskUserQuestion, never when the key is present, and names
  `exec.lead_files`; /conclave:init asks the question and reports it open on an existing profile;
  the check is first run on known-bad variants as well;
- a profile validates with `docs.diataxis` true or false and not with any other type; the pack
  gives each kind its reader, contents and omissions, tells the kinds apart, creates a missing
  directory with an index file, leaves a pointer, moves nothing else, fixes links inside
  `docs.paths` and lists the others with file and line, and makes misfiled text an audit
  finding; the docs-writer keeps its voice rule, says Diátaxis does not apply when the key is
  `false` or absent, and carries the link rule and the audit finding; the lead and init
  recommend yes with each option's consequence, the lead at T1 or above and saying what it
  wrote; neither agent restates a rule only the pack states; the check is first run on
  known-bad variants as well;
- the link check script `bin/docs-link-check.py` exists, is executable on disk and, once
  tracked, in git; the docs-writer has Bash and a `## Checking links` section, after "Where
  the text goes", that runs the command by its bare name on every file it created, edited,
  moved or deleted (old paths included), says it reports links in those files and links to
  them, repairs links in files under `docs.paths` and runs it again, lists under `gaps` the
  links in files it may not edit and those it cannot repair, keeps to files, passes a moved
  or deleted directory as the files it held, says what each exit code means and that a
  failed run is not a pass, handles the lines printed with exit code 3 and lists each file
  the command could not read under `gaps` (a correction in audit mode), repairs an `ignored by git` or `outside the repository` link only
  by pointing it at a tracked file, runs it in audit mode and maps each line onto a
  correction, and falls back by hand when the command is not found, the auditor reporting
  corrections since it has no `gaps`; the check is first run on known-bad variants as well;
- lead.md states its standing rules once, in one `## Rules` section before `## Before
  anything`: twelve numbered items with the expected bold titles in order, and no retired
  passage that stated rules elsewhere; each rule, the T2 checkpoint stop, the preflight's
  branch bullet, the approval gate, the Commit proposal with its separate push question and
  the plan template's Unknowns placeholder carry what the acceptance names, and neither the
  rules nor the Commit proposal name a hosting service; the first column of the README's
  `## Rules` table holds the same titles in the same order; the checks are first run on
  known-bad variants as well;
- around those rules: the line that says how to read their order opens the section, no sentence
  of a rule is restated word for word below it, every guardrail a rule or the README's
  "Enforced by" column cites is a rule of guard.py, the README row of a rule names each
  guardrail the rule cites and no row leaves "Enforced by" empty, and the continue skill's T2
  resume prints each Unknown with what would settle it and the recommendation; the checks are
  first run on known-bad variants as well;
- in the same rules, a backticked name is a rule of guard.py or an article of the constitution and
  never both, the README row names the articles its rule cites, and no rule says what an article
  says, in its own former words or in a clause of a Summary; with --base, rule 12 is the base's,
  until the task that rewords it removes that check;
- the five files of plugins/conclave/constitution/ exist; the two tiers hold the twenty articles, ten
  and ten, in order, in the grammar tools/render_constitution.py reads (one Summary and one Limits
  line each, and no second one further down), with the checks pinned for each, no name shared with a guard rule, a Derivation that
  resolves to a dated record, and the prose the permitted cases need; README.md holds the preamble and
  the nine parts of the precedence; no file there, nor the generated skill, holds a web address, an
  email address or a home path (a name is for a reader to find); the check is first run on known-bad
  variants as well;
- records.md holds the dated entry of the amendment to ten and ten articles, which names the entries
  it corrects; the check is first run on known-bad variants as well;
- with --base, a changed Summary, Limits or Enforced-by line, an article moved to the other tier, or a
  changed preamble or precedence, comes with a new record and a record of the base is unchanged, against the commit the branch left; a base git
  cannot read is a failure;
- skills/constitution/SKILL.md, read without the render tool, is not invocable by the user, opens with
  the marker and the version of both manifests, and holds the preamble, the precedence and the Summary
  and the Limits of each article in order, and no path, address, prose or text the harness would act
  on; the check is first run on known-bad variants as well;
- every agent file preloads that skill and holds the rule once between its markers, above `## Rules` in
  lead.md; the review, audit, release and init skills hold it and any other user-invocable skill reads
  lead.md; the constant of the three workflow scripts evaluates to it; the rule is the five lines written
  here, word for word, names the skill, its file, the plugin directory and what to do without the text,
  and holds no version and no address; the checks are first run on known-bad variants as well;
- no agent file, no other skill and no workflow script holds the text of an article or a line of the
  precedence; the check is first run on known-bad variants as well;
- the render tool finds nothing to do on this tree; run on a copy of it, it reports an amended article
  or a version bump as the skill alone, names each stale, missing, doubled or hand-edited copy and each
  agent file without the preload, changes nothing outside the markers and the frontmatter entry, keeps
  the mode of a file, leaves no temporary file, and names the file and writes nothing when it refuses;
- no text file git lists names an article that an amendment retired, records.md excepted; the check is
  first run on known-bad trees as well;
- the lead restores an agent's edit to a frozen test by an edit, proves it on the old sums, and takes new
  sums only after the user's own correction and only when no other file differs, the one time it changes
  the sums in the state a run hands back; the check is first run on known-bad variants as well;
- the dev's rule on a wrong contract, the verifier's on a command that cannot run, the plan template's
  Contracts placeholder and the lead's lines on an interface at T2, on refuted findings and on a state too
  large to pass say what the articles they once contradicted say; the lead, the continue skill, the
  refuter, the dev and the plan template describe the review loop as a cold read, a second look, a close
  by the finder and a verdict per round; the check is first run on known-bad variants as well;
- each of the five reviewer files has a `## Re-read mode` section, the same text in all five, between the
  shortcut checklist and `## How you report`, entered only when the task asks for it; that section and the
  re-read paragraph of `## How you report` name every field and value of the workflow's REREAD shape, and
  `## How you report` still opens with the default findings sentence; the check is first run on known-bad
  variants as well;
- the `summary` keys dev-team.js returns and the list of them in docs/reference/exec.md are the sixteen
  written here; a failure names the missing and the extra keys; the check is first run on known-bad
  variants as well;
- /conclave:init keeps the values the user filled in and copies a profile git cannot give back before
  `--force` overwrites it, under the directory git is told to ignore; the git command it asks with is run
  on a scratch repository in each state the file can be in, and the copy is not listed there;
- constitution/register.json has one row for each guard rule and each script of bin/, with every
  field filled, the article whose Enforced-by line lists it, and proofs that resolve to a test; each
  `test_limit_` function of a gate's tests is under does_not_see in its row; its
  overrides are every CONCLAVE_ variable and every value guard.py tests, read from its source, where
  a use that cannot be classified is a failure; the check is first run on known-bad variants as well;
- the schema accepts `constitution` as a list of sources with paths inside the project and short
  one-line headings and rejects everything else; the profile template leaves it out; the lead and
  /conclave:init ask for it once, never when it is set, never write a file it names and list that
  file under `docs.never`, and
  /conclave:plan asks before its first launch; whoever uses the key checks first that git lists each file
  and that it does not lead out of the project; the T1 reviewer's prompt, the audit and the release carry the same pointer to it; the check is first run
  on known-bad variants as well;
- the profile template, the lead's fallback, /conclave:init and the `--pace` line of /conclave state the
  default pace the schema declares, which is one of its `enum`; the check is first run on known-bad
  variants as well;
- that default is `plan`, so the places cannot all go back to `step` together; the schema accepts a
  profile at `step`, `plan` or `auto` or without a pace and rejects any other value; the lead and the
  skills still say what each pace does; each check is first run on known-bad variants as well;
- /conclave:continue takes the pace of a resumed run from the Pace line of its plan document; the check
  is first run on known-bad variants as well;
- .github/workflows/ci.yml runs each tests/test_gate_*.py file; the check is first run on known-bad
  workflows as well;
- each of docs/tutorials/, docs/how-to/, docs/reference/ and docs/explanation/ that exists has
  a README.md index that links every other Markdown file under it, and the root README.md links
  that index, by relative inline Markdown links; the check is first run on known-bad trees as
  well, and reported as not run when docs-link-check.py, whose parser it uses, cannot be loaded;
- docs/design.md exists, because dev-team.js sends its readers there; the check is first run on
  a known-bad tree as well;
- with --base: if anything under plugins/ changed since <ref>, the version changed too,
  because installs from git are cached by version and `claude plugin update` does
  nothing for an unchanged version.
Exit 1 on any failure.
"""
import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "conclave"
errors = []


def fail(msg):
    errors.append(msg)
    print(f"FAIL {msg}")


def ok(msg):
    print(f"ok   {msg}")


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        fail(f"{path.relative_to(ROOT)}: {e}")
        return None


tracked = subprocess.run(["git", "ls-files", "*.json"], cwd=ROOT, capture_output=True, text=True).stdout.split()
for f in tracked:
    load(ROOT / f)
ok(f"{len(tracked)} JSON files parse") if not errors else None

schema = load(PLUGIN / "schemas" / "conclave.schema.json")
template = load(PLUGIN / "templates" / "conclave.json")
try:
    import jsonschema

    jsonschema.validate(template, schema)
    ok("template validates against the schema")
except ImportError:
    fail("jsonschema is not installed (pip install jsonschema)")
except jsonschema.ValidationError as e:
    fail(f"template does not validate: {e.message} at {list(e.absolute_path)}")

enum = set(schema["properties"]["components"]["items"]["properties"]["stacks"]["items"]["enum"])
packs = {p.parent.name.removeprefix("stack-") for p in (PLUGIN / "skills").glob("stack-*/SKILL.md")}
if enum == packs:
    ok(f"stack enum matches the {len(packs)} stack packs")
else:
    fail(f"stack enum and packs differ: only in enum {sorted(enum - packs)}, only as packs {sorted(packs - enum)}")

plugin_v = load(PLUGIN / ".claude-plugin" / "plugin.json")["version"]
market = load(ROOT / ".claude-plugin" / "marketplace.json")
market_v = next(p.get("version") for p in market["plugins"] if p["name"] == "conclave")
if plugin_v == market_v:
    ok(f"version {plugin_v} in plugin.json and marketplace.json")
else:
    fail(f"version mismatch: plugin.json {plugin_v}, marketplace.json {market_v}")

ANALYSIS_SUBSECTIONS = ["### Request", "### Current state", "### Constraints", "### Unknowns"]
ANALYSIS_STEP = "- [ ] analysis checkpoint"
PLAN_STEP_PREFIX = "- [ ] plan"


def section(lines, heading):
    """The lines under a `## ` heading, up to the next `## ` heading; None when absent."""
    if heading not in lines:
        return None
    start = lines.index(heading) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def plan_template_problems(text):
    """Every way the plan template breaks the Analysis layout, one message each."""
    lines = [line.rstrip() for line in text.splitlines()]
    problems = []

    if "## Analysis" not in lines:
        problems.append("no `## Analysis` section")
    elif "## Functional spec" not in lines:
        problems.append("no `## Functional spec` section")
    elif lines.index("## Analysis") > lines.index("## Functional spec"):
        problems.append("`## Analysis` comes after `## Functional spec`")

    analysis = section(lines, "## Analysis")
    if analysis is not None:
        found = [line for line in analysis if line in ANALYSIS_SUBSECTIONS]
        missing = [s for s in ANALYSIS_SUBSECTIONS if s not in found]
        if missing:
            problems.append(f"`## Analysis` lacks {', '.join(f'`{s}`' for s in missing)}")
        elif found != ANALYSIS_SUBSECTIONS:
            problems.append(f"`## Analysis` subsections out of order: {found}, expected {ANALYSIS_SUBSECTIONS}")

    if "## Technical spec" not in lines:
        problems.append("no `## Technical spec` section")
    elif "### Current state" in lines[lines.index("## Technical spec"):]:
        problems.append("`### Current state` still appears after `## Technical spec`")

    steps = section(lines, "## Steps")
    if steps is None:
        problems.append("no `## Steps` section")
    else:
        steps = [line for line in steps if line.strip()]
        plan_at = next((i for i, line in enumerate(steps) if line.startswith(PLAN_STEP_PREFIX)), None)
        if ANALYSIS_STEP not in steps:
            problems.append(f"Steps lacks `{ANALYSIS_STEP}`")
        elif plan_at is None:
            problems.append(f"Steps lacks the `{PLAN_STEP_PREFIX}` step")
        elif steps.index(ANALYSIS_STEP) > plan_at:
            problems.append(f"`{ANALYSIS_STEP}` comes after the `{PLAN_STEP_PREFIX}` step")
        elif steps[0] != ANALYSIS_STEP:
            problems.append(f"Steps does not start with `{ANALYSIS_STEP}`, it starts with `{steps[0]}`")
    return problems


GOOD_PLAN = "\n".join(["# t", "## Analysis", *ANALYSIS_SUBSECTIONS, "## Functional spec", "## Technical spec",
                       "### Proposed model", "## Steps", ANALYSIS_STEP, f"{PLAN_STEP_PREFIX} (<n> agents)"])
BAD_PLANS = {
    "`## Analysis` missing": (GOOD_PLAN.replace("## Analysis\n", ""), "no `## Analysis`"),
    "`## Analysis` after `## Functional spec`": (
        GOOD_PLAN.replace("## Functional spec\n", "").replace("# t\n", "# t\n## Functional spec\n"),
        "comes after `## Functional spec`"),
    "a subsection missing": (GOOD_PLAN.replace("### Constraints\n", ""), "lacks `### Constraints`"),
    "subsections out of order": (
        GOOD_PLAN.replace("### Request", "@").replace("### Unknowns", "### Request").replace("@", "### Unknowns"),
        "out of order"),
    "`### Current state` under `## Technical spec`": (
        GOOD_PLAN.replace("### Proposed model", "### Current state\n### Proposed model"),
        "still appears after `## Technical spec`"),
    "analysis step missing": (GOOD_PLAN.replace(ANALYSIS_STEP + "\n", ""), f"lacks `{ANALYSIS_STEP}`"),
    "analysis step after plan": (
        GOOD_PLAN.replace(ANALYSIS_STEP + "\n", "") + "\n" + ANALYSIS_STEP, "comes after the `- [ ] plan` step"),
    "analysis step not first": (
        GOOD_PLAN.replace(ANALYSIS_STEP + "\n", "- [ ] spec\n" + ANALYSIS_STEP + "\n"),
        "does not start with"),
    # A subsection that exists but sits outside the Analysis (here under the Functional
    # spec) does not count: the check reads only the lines up to the next `## ` heading.
    "a subsection moved out of the Analysis": (
        GOOD_PLAN.replace("### Request\n", "").replace("## Functional spec\n", "## Functional spec\n### Request\n"),
        "lacks `### Request`"),
}

errors_before_template = len(errors)
if plan_template_problems(GOOD_PLAN):
    fail(f"plan template check rejects a valid layout: {plan_template_problems(GOOD_PLAN)}")
for case, (text, expected) in BAD_PLANS.items():
    got = plan_template_problems(text)
    if len(got) != 1 or expected not in got[0]:
        fail(f"plan template check on {case}: expected one problem containing {expected!r}, got {got}")
for problem in plan_template_problems((PLUGIN / "templates" / "plan.md").read_text()):
    fail(f"templates/plan.md: {problem}")
if len(errors) == errors_before_template:
    ok(f"plan template opens with the Analysis and starts Steps with its step ({len(BAD_PLANS)} bad layouts rejected)")

# The prompts route on the literal text of the template and of the run state:
# /conclave:continue resumes at the analysis checkpoint by finding the step
# `analysis checkpoint` unticked and the run JSON at `stage_done: "analysis"`, the lead and
# /conclave:plan both mark the step with the same confirmed outcome, and all three copy the
# Analysis section into `state.analysis` before the plan stage. /conclave:plan saves its run at
# `stage_done: "plan-team"` with a state that holds the plan, and the lead and /conclave:continue
# route an approved plan-only run from that value through the dev-team plan stage (design duel
# and consults) to the build. A rename in one file and not the others breaks resume silently, so the literals are checked across the files. Since
# the architect writes the Analysis at T3 and in plan-only runs, the fixed T3 line, the two
# `skipped` marks and the design study's old `current_state` are no longer written: the two
# files that write the document must not carry them (continue still reads older documents).
errors_before_literals = len(errors)
step_text = ANALYSIS_STEP.removeprefix("- [ ] ")
confirmed_mark = f"{step_text}: confirmed by the user"
analysis_stage_done = 'stage_done: "analysis"'
plan_team_stage_done = 'stage_done: "plan-team"'
retired_literals = [
    "(no separate analysis at this tier: see the briefs)",
    f"{step_text}: skipped, no separate analysis at T3",
    f"{step_text}: skipped, plan-only run",
    "design_study.current_state",
]
lead_text = (PLUGIN / "agents" / "lead.md").read_text()
for rel, needles in {
    "agents/lead.md": [f"`{step_text}`", confirmed_mark, "**The analysis checkpoint.**", "`state.analysis`",
                       plan_team_stage_done],
    "skills/continue/SKILL.md": [f"`{step_text}`", "state.analysis", analysis_stage_done, "`plan-team`"],
    "skills/plan/SKILL.md": ["The analysis checkpoint", confirmed_mark, "state.analysis", analysis_stage_done,
                             plan_team_stage_done],
}.items():
    text = (PLUGIN / rel).read_text()
    for needle in needles:
        if needle not in text:
            fail(f"{rel}: does not name {needle!r}, which the template and the other prompts use")
for rel in ["agents/lead.md", "skills/plan/SKILL.md"]:
    text = (PLUGIN / rel).read_text()
    for stale in retired_literals:
        if stale in text:
            fail(f"{rel}: still writes the retired literal {stale!r}; "
                 "the architect's analysis stage fills the Analysis now")
if "**The analysis checkpoint.**" in lead_text and "**The approval gate.**" in lead_text:
    if lead_text.index("**The analysis checkpoint.**") > lead_text.index("**The approval gate.**"):
        fail("agents/lead.md: the analysis checkpoint paragraph comes after the approval gate")
if len(errors) == errors_before_literals:
    ok("lead, continue and plan name the analysis step, its confirmed mark, state.analysis and the analysis and plan-team stages; "
       "no retired T3 literal is written; the checkpoint precedes the approval gate")

# ANALYSIS is a return shape shared by the two planning scripts (the schema of the call
# labelled `analysis`) and the architect's "What you return". Nothing executes a prompt, so
# a field renamed on one side would leave a subsection of every T3 Analysis silently empty.
# The scripts keep a fixed source layout for this check: a line `const ANALYSIS = {`, the
# block ending at the first later line that is exactly `}`, each field as `<name>:`, and the
# last `required: [...]` in the block as the top-level list. DESIGN_STUDY lost
# `current_state` to the analysis and must not regain it.
ANALYSIS_FIELDS = ["request", "current_state", "constraints", "unknowns", "components", "diagrams"]
ANALYSIS_REQUIRED = ANALYSIS_FIELDS[:4]
DESIGN_STUDY_FIELDS = ["problems", "proposed_model", "alternatives", "decisions", "migration", "risks"]
ANALYSIS_LINE = "- In an analysis:"
DESIGN_STUDY_LINE = "- In a design study:"
SHAPE_SCRIPTS = ["dev-team.js", "plan-team.js"]


def js_block(text, opener):
    """The lines from `opener` (a whole line) to the first later line that is exactly `}`."""
    lines = [line.rstrip() for line in text.splitlines()]
    if opener not in lines:
        return None
    start = lines.index(opener)
    end = next((i for i in range(start + 1, len(lines)) if lines[i] == "}"), None)
    return None if end is None else lines[start:end + 1]


def analysis_block_problems(name, block):
    """Every way one script's ANALYSIS block departs from the shared field list."""
    body = "\n".join(block)
    problems = [f"{name}: ANALYSIS does not declare `{field}:`"
                for field in ANALYSIS_FIELDS if not re.search(rf"(?<!\w){field}:", body)]
    lists = re.findall(r"required:\s*\[([^\]]*)\]", body)
    if not lists:
        problems.append(f"{name}: ANALYSIS has no `required: [...]` list")
    else:
        required = re.findall(r"'([^']*)'", lists[-1])
        if sorted(required) != sorted(ANALYSIS_REQUIRED):
            problems.append(f"{name}: ANALYSIS requires {required}, expected exactly {ANALYSIS_REQUIRED}")
    return problems


def return_shape_problems(scripts, architect):
    """Every way the scripts and architect.md disagree on ANALYSIS and DESIGN_STUDY.

    `scripts` maps a script name to its source; `architect` is the text of architect.md.
    """
    problems = []
    valid_blocks = {}
    for name, text in scripts.items():
        block = js_block(text, "const ANALYSIS = {")
        if block is None:
            problems.append(f"{name}: no `const ANALYSIS = {{` block closed by a line `}}`")
        else:
            found = analysis_block_problems(name, block)
            problems.extend(found)
            if not found:
                valid_blocks[name] = block
        study = js_block(text, "const DESIGN_STUDY = {")
        if study is None:
            problems.append(f"{name}: no `const DESIGN_STUDY = {{` block closed by a line `}}`")
        elif "current_state" in "\n".join(study):
            problems.append(f"{name}: DESIGN_STUDY still declares `current_state`, which moved to ANALYSIS")
    if len(valid_blocks) == len(scripts) and len({tuple(b) for b in valid_blocks.values()}) > 1:
        problems.append(f"the ANALYSIS blocks of {', '.join(scripts)} are not identical")

    lines = [line.rstrip() for line in architect.splitlines()]
    returns = section(lines, "## What you return")
    if returns is None:
        problems.append("architect.md: no `## What you return` section")
        return problems
    analysis_line = next((line for line in returns if line.startswith(ANALYSIS_LINE)), None)
    if analysis_line is None:
        problems.append(f"architect.md: no line starting `{ANALYSIS_LINE}` under `## What you return`")
    else:
        problems.extend(f"architect.md: the analysis return line does not name `{field}`"
                        for field in ANALYSIS_FIELDS if f"`{field}`" not in analysis_line)
    study_line = next((line for line in returns if line.startswith(DESIGN_STUDY_LINE)), None)
    if study_line is None:
        problems.append(f"architect.md: no line starting `{DESIGN_STUDY_LINE}` under `## What you return`")
    else:
        if "current_state" in study_line:
            problems.append("architect.md: the design study return line still names `current_state`")
        problems.extend(f"architect.md: the design study return line does not name `{field}`"
                        for field in DESIGN_STUDY_FIELDS if f"`{field}`" not in study_line)
    return problems


GOOD_ANALYSIS_BLOCK = """const ANALYSIS = {
  type: 'object',
  properties: {
    request: { type: 'string' }, current_state: { type: 'string' },
    constraints: strList, unknowns: strList, components: strList,
    diagrams: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, kind: { type: 'string' }, mermaid: { type: 'string' } }, required: ['title', 'mermaid'] } },
  },
  required: ['request', 'current_state', 'constraints', 'unknowns'],
}"""
# `current_state` after the DESIGN_STUDY block (inside ANALYSIS, and in a later line) proves
# the study check reads only its own block.
GOOD_SCRIPT = "\n".join([
    "const DESIGN_STUDY = {", "  properties: { problems: strList, proposed_model: { type: 'string' } },",
    "  required: ['problems', 'proposed_model'],", "}", GOOD_ANALYSIS_BLOCK,
    "const note = 'analysis.current_state reaches the prompt'"])
# A stale design-study line outside `## What you return` proves the line check reads only
# that section.
GOOD_ARCHITECT = "\n".join([
    "## Design study", "- In a design study: `current_state`", "## What you return", "- `summary`: x",
    f"{ANALYSIS_LINE} " + ", ".join(f"`{f}`" for f in ANALYSIS_FIELDS) + " as described above.",
    f"{DESIGN_STUDY_LINE} " + ", ".join(f"`{f}`" for f in DESIGN_STUDY_FIELDS) + " as described above.",
    "", "Your final message is data for the orchestrator."])


def shape_case(dev=GOOD_SCRIPT, plan=GOOD_SCRIPT, architect=GOOD_ARCHITECT):
    return {"dev-team.js": dev, "plan-team.js": plan}, architect


BAD_SHAPES = {
    "a field renamed in dev-team.js": (
        shape_case(dev=GOOD_SCRIPT.replace("unknowns: strList", "open_questions: strList")),
        "dev-team.js: ANALYSIS does not declare `unknowns:`"),
    "a field renamed in plan-team.js": (
        shape_case(plan=GOOD_SCRIPT.replace("request: {", "ask: {")),
        "plan-team.js: ANALYSIS does not declare `request:`"),
    "a field renamed in architect.md": (
        shape_case(architect=GOOD_ARCHITECT.replace("`constraints`", "`limits`")),
        "analysis return line does not name `constraints`"),
    "a fifth name in required": (
        shape_case(dev=GOOD_SCRIPT.replace("'unknowns'],", "'unknowns', 'components'],")),
        "dev-team.js: ANALYSIS requires"),
    "a name missing from required": (
        shape_case(plan=GOOD_SCRIPT.replace("'constraints', 'unknowns'],", "'constraints'],")),
        "plan-team.js: ANALYSIS requires"),
    "no required list in ANALYSIS": (
        shape_case(dev=GOOD_SCRIPT.replace("  required: ['request', 'current_state', 'constraints', 'unknowns'],\n", "")
                   .replace(", required: ['title', 'mermaid']", "")),
        "has no `required: [...]` list"),
    "the ANALYSIS block missing": (
        shape_case(plan=GOOD_SCRIPT.replace("const ANALYSIS = {", "const READING = {")),
        "plan-team.js: no `const ANALYSIS = {` block"),
    "the ANALYSIS blocks differ": (
        shape_case(plan=GOOD_SCRIPT.replace("kind: { type: 'string' }", "kind: strList")),
        "are not identical"),
    "`current_state` left in DESIGN_STUDY": (
        shape_case(dev=GOOD_SCRIPT.replace("properties: { problems:",
                                           "properties: { current_state: { type: 'string' }, problems:")),
        "dev-team.js: DESIGN_STUDY still declares `current_state`"),
    "the DESIGN_STUDY block missing": (
        shape_case(dev=GOOD_SCRIPT.replace("const DESIGN_STUDY = {", "const STUDY = {")),
        "dev-team.js: no `const DESIGN_STUDY = {` block"),
    "the analysis return line missing": (
        shape_case(architect="\n".join(line for line in GOOD_ARCHITECT.splitlines()
                                       if not line.startswith(ANALYSIS_LINE))),
        f"no line starting `{ANALYSIS_LINE}`"),
    "`current_state` left in the design study return line": (
        shape_case(architect=GOOD_ARCHITECT.replace(f"{DESIGN_STUDY_LINE} `problems`",
                                                    f"{DESIGN_STUDY_LINE} `current_state`, `problems`")),
        "design study return line still names `current_state`"),
    "a field dropped from the design study return line": (
        shape_case(architect=GOOD_ARCHITECT.replace("`migration`, ", "")),
        "design study return line does not name `migration`"),
}

errors_before_shapes = len(errors)
if return_shape_problems(*shape_case()):
    fail(f"return shape check rejects a valid layout: {return_shape_problems(*shape_case())}")
for case, ((scripts, architect), expected) in BAD_SHAPES.items():
    got = return_shape_problems(scripts, architect)
    if len(got) != 1 or expected not in got[0]:
        fail(f"return shape check on {case}: expected one problem containing {expected!r}, got {got}")
real_scripts = {name: (PLUGIN / "workflows" / name).read_text() for name in SHAPE_SCRIPTS}
for problem in return_shape_problems(real_scripts, (PLUGIN / "agents" / "architect.md").read_text()):
    fail(problem)
if len(errors) == errors_before_shapes:
    ok(f"ANALYSIS names the same {len(ANALYSIS_FIELDS)} fields in both scripts and architect.md, DESIGN_STUDY has no "
       f"current_state ({len(BAD_SHAPES)} bad layouts rejected)")


def markdown_files(directory):
    """Every Markdown file under directory, at any depth, sorted."""
    return sorted(path for path in directory.rglob("*")
                  if path.suffix.lower() in (".md", ".markdown") and path.is_file())


def problems_on_tree(check, files):
    """What check(root) returns on a temporary tree holding files (relative path -> text)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        return check(root)


# The step was first named `analysis confirmed by the user` and marked `(n/a: ...)` when
# skipped; the user replaced both with the outcome after a colon, so a skipped checkpoint
# never reads as confirmed. Neither wording may come back in a file that describes the step.
# The documentation may describe it in any file under docs/; plan documents are the working
# papers of one task, local by default, and may quote the old wording.
old_step = "analysis " + "confirmed by the user"
old_mark = "(" + "n/a"
OLD_WORDING_FILES = [f"plugins/conclave/{rel}" for rel in (
    "templates/plan.md", "agents/lead.md", "skills/plan/SKILL.md", "skills/continue/SKILL.md",
    "skills/writing-docs/SKILL.md")] + ["README.md"]


def old_wording_problems(root):
    """Every file of the repository at root that describes the step in the replaced wording."""
    plans = root / "docs" / "plans"
    documentation = [path for path in markdown_files(root / "docs") if plans not in path.parents]
    problems = []
    for path in [root / rel for rel in OLD_WORDING_FILES] + documentation:
        text = path.read_text()
        for old in (old_step, old_mark):
            if old in text:
                problems.append(f"{path.relative_to(root)}: still uses the replaced wording {old!r}; "
                                f"write `{ANALYSIS_STEP.removeprefix('- [ ] ')}: <outcome>` instead")
    return problems


GOOD_WORDING = {rel: f"{ANALYSIS_STEP}: confirmed by the user\n" for rel in [*OLD_WORDING_FILES, "docs/design.md"]}
GOOD_WORDINGS = {
    "valid files": GOOD_WORDING,
    "a plan document with the old wording": {**GOOD_WORDING, "docs/plans/task.md": f"{old_step} {old_mark}: T1)\n"},
    "a plan document in a subdirectory with the old wording": {
        **GOOD_WORDING, "docs/plans/2026/task.md": f"{old_step} {old_mark}: T1)\n"},
}
# The file that carries the replaced wording, and the wording it carries. Only docs/plans/ holds
# plan documents: a directory named plans/ elsewhere is documentation.
BAD_WORDINGS = [(rel, old_step) for rel in [*OLD_WORDING_FILES, "docs/design.md", "docs/reference/exec.md",
                                            "docs/reference/deep/exec.md", "docs/reference/plans/exec.md",
                                            "docs/reference/exec.markdown", "docs/reference/EXEC.MD"]]
BAD_WORDINGS.append(("docs/reference/exec.md", old_mark))

errors_before_old_wording = len(errors)
for case, files in GOOD_WORDINGS.items():
    got = problems_on_tree(old_wording_problems, files)
    if got:
        fail(f"replaced wording check rejects {case}: {got}")
for rel, old in BAD_WORDINGS:
    got = problems_on_tree(old_wording_problems, {**GOOD_WORDING, rel: f"- [x] {old}\n"})
    if len(got) != 1 or not got[0].startswith(f"{rel}: ") or repr(old) not in got[0]:
        fail(f"replaced wording check on {old!r} in {rel}: expected one problem naming both, got {got}")
# Every file and both wordings are reported in one run, not the first one found.
got = problems_on_tree(old_wording_problems, {
    **GOOD_WORDING, "README.md": f"{old_step}\n", "docs/reference/exec.md": f"{old_step} {old_mark}: T1)\n"})
found = sorted((problem.partition(": ")[0], old) for problem in got for old in (old_step, old_mark)
               if repr(old) in problem)
if len(got) != 3 or found != sorted([("README.md", old_step), ("docs/reference/exec.md", old_step),
                                     ("docs/reference/exec.md", old_mark)]):
    fail(f"replaced wording check on two files, one with both wordings: expected three problems, got {got}")
for problem in old_wording_problems(ROOT):
    fail(problem)
if len(errors) == errors_before_old_wording:
    ok(f"no file uses the replaced analysis step wording or its n/a mark ({len(BAD_WORDINGS) + 1} bad trees rejected)")

# Current state moved from the Technical spec into the Analysis; the Proposed model
# placeholder must still point at its diagram there, or the two diagrams stop being drawn
# side by side.
plan_lines = [line.rstrip() for line in (PLUGIN / "templates" / "plan.md").read_text().splitlines()]
technical = section(plan_lines, "## Technical spec") or []
if "### Proposed model" not in technical:
    fail("templates/plan.md: no `### Proposed model` under `## Technical spec`")
else:
    start = technical.index("### Proposed model") + 1
    end = next((i for i in range(start, len(technical)) if technical[i].startswith("### ")), len(technical))
    proposed = " ".join(technical[start:end])
    if "Current state" not in proposed or "Analysis" not in proposed:
        fail("templates/plan.md: the Proposed model placeholder no longer points at the Current state diagram under Analysis")
    else:
        ok("the Proposed model placeholder points at the Current state diagram under Analysis")

# No Status value is added by the analysis checkpoint: the template's Status list and the
# order the lead moves Status through must name the same values.
status_line = next((line for line in plan_lines if line.startswith("- **Status:** <")), None)
lead_status = lead_text.split("move Status along (", 1)
if status_line is None or len(lead_status) != 2:
    fail("cannot find the Status list in templates/plan.md or the Status order in agents/lead.md")
else:
    template_status = {s.strip() for s in status_line.split("<", 1)[1].rstrip(">").split("|")}
    lead_values = set(lead_status[1].split(")", 1)[0].split("`")[1::2])
    if template_status == lead_values:
        ok(f"templates/plan.md and agents/lead.md name the same {len(template_status)} Status values")
    else:
        fail(f"Status values differ: only in templates/plan.md {sorted(template_status - lead_values)}, "
             f"only in agents/lead.md {sorted(lead_values - template_status)}")

# /conclave:plan records the triage tier in the run JSON, so a plan-only run is often at T1
# or T2. /conclave:continue picks the first `planning` bullet that matches; if the T2 bullet
# comes first and does not exclude plan-only runs, a paused plan-only run at T2 is resumed by
# the lead writing the specs itself (no pm, no architect, no plan-team) and the build then
# finds no `plan` in state. The plan-only route must win over the T2 route: either the T2
# bullet excludes plan-only runs, or the plan-only bullet comes first. A missing bullet is a
# failure too, so that dropping one does not pass for a correct order.
continue_lines = (PLUGIN / "skills" / "continue" / "SKILL.md").read_text().splitlines()
planning_bullets = [line.strip() for line in continue_lines if line.startswith("   - ")]
t2_bullet = next((i for i, line in enumerate(planning_bullets) if line.startswith("- At T2")), None)
plan_only_bullet = next((i for i, line in enumerate(planning_bullets)
                         if "plan-only run" in line and line.startswith("- At T3")), None)
if t2_bullet is None or plan_only_bullet is None:
    fail("skills/continue/SKILL.md: step 2 lost its `- At T2` or its `- At T3 or in a plan-only run` bullet")
elif t2_bullet < plan_only_bullet and not any(
        word in planning_bullets[t2_bullet] for word in ("plan-only", "plan_only")):
    fail("skills/continue/SKILL.md: the T2 `planning` bullet comes before the plan-only bullet and does not "
         "exclude plan-only runs, so a plan-only run triaged T2 is resumed as a lead-written T2 plan "
         "instead of through plan-team")
else:
    ok("continue routes a plan-only run through plan-team at every tier")

# `exec.proceed` lets every open design-study, pm and architect decision of the relaunched
# stage through without a stop. A needs-human stop that only reports an empty answer (an
# empty analysis inside a plan launch, an empty pm) must therefore be relaunched without it,
# or the plan that follows is written on decisions nobody asked the user. The lead and
# /conclave:plan each state the rule in their needs-human step: `exec.proceed: true` tied to
# `decisions` or `needs_decision` in the context, and the other stops relaunched without it.
def proceed_rule_problems(rel, text, prefix):
    step = next((line for line in text.splitlines() if line.lstrip().startswith(prefix)), None)
    if step is None:
        return [f"{rel}: no needs-human step starting {prefix!r}"]
    missing = [needle for needle in ("`exec.proceed: true`", "`needs_decision`", "without `exec.proceed`")
               if needle not in step]
    if missing:
        return [f"{rel}: the needs-human step does not tie `exec.proceed` to answered decisions "
                f"(missing {', '.join(missing)}), so an empty answer would be relaunched with every open decision let through"]
    return []


errors_before_proceed = len(errors)
unconditional = "- `needs-human`: relaunch the same stage with `exec.decisions` set to the answers, `exec.proceed: true` and the saved `state`."
conditional = ("- `needs-human`: when the context carries `decisions` or `needs_decision`, `exec.proceed: true`; "
               "any other stop is relaunched without `exec.proceed`.")
if not proceed_rule_problems("self-test", unconditional, "- `needs-human`:") \
        or not proceed_rule_problems("self-test", "", "- `needs-human`:") \
        or proceed_rule_problems("self-test", conditional, "- `needs-human`:"):
    fail("proceed_rule_problems self-test: the check does not tell an unconditional `exec.proceed` from a conditional one")
for problem in (proceed_rule_problems("agents/lead.md", lead_text, "- `needs-human`:")
                + proceed_rule_problems("skills/plan/SKILL.md", (PLUGIN / "skills" / "plan" / "SKILL.md").read_text(),
                                        "6. `needs-human`")):
    fail(problem)

# An approved plan-only run whose dev-team plan stage stopped still reads
# `stage_done: "plan-team"`; continue must not ask for the approval again, so the mapping of
# that value depends on Status.
plan_team_mapping = next((line for line in continue_lines if "`plan-team` (" in line), None)
if plan_team_mapping is None or "`approved`" not in plan_team_mapping.split("`plan-team` (", 1)[1].split("`plan` → ", 1)[0]:
    fail("skills/continue/SKILL.md: the `plan-team` mapping of step 2 does not say what an `approved` document "
         "resumes at, so an approved plan-only run is asked for approval again")
if len(errors) == errors_before_proceed:
    ok("lead and plan tie exec.proceed to answered decisions; continue maps plan-team by Status")


# A correction of the analysis travels in `exec.decisions` on the `analysis` relaunch. The
# plan stage reads `exec.decisions` as the user's answers to its own questions and tells the
# design study and the pm to leave their decisions empty, so a correction left in the exec of
# the `plan` launch that follows the checkpoint would quietly thin out the decisions the user
# is asked. Every place that launches `plan` after the checkpoint drops both fields.
def plan_launch_problems(rel, text, prefix):
    line = next((line for line in text.splitlines() if line.lstrip().startswith(prefix)), None)
    if line is None:
        return [f"{rel}: no line starting {prefix!r} that launches `plan` after the analysis checkpoint"]
    missing = [needle for needle in ("without `exec.proceed`", "without `exec.decisions`") if needle not in line]
    if missing:
        return [f"{rel}: the `plan` launch after the analysis checkpoint does not say {' and '.join(missing)}, "
                "so a correction of the analysis reaches the pm and the design study as answers to their questions"]
    return []


errors_before_plan_launch = len(errors)
carried = "- At T3 ... launch `plan`, without `exec.proceed`."
dropped = "- At T3 ... launch `plan` without `exec.proceed` and without `exec.decisions`."
if not plan_launch_problems("self-test", carried, "- At T3") \
        or not plan_launch_problems("self-test", "", "- At T3") \
        or plan_launch_problems("self-test", dropped, "- At T3"):
    fail("plan_launch_problems self-test: the check does not tell a `plan` launch that drops `exec.decisions` "
         "from one that carries it")
continue_text = "\n".join(continue_lines)
for problem in (plan_launch_problems("agents/lead.md", lead_text, "- At T3 the architect writes the Analysis")
                + plan_launch_problems("agents/lead.md", lead_text, "- **T3.**")
                + plan_launch_problems("skills/plan/SKILL.md", (PLUGIN / "skills" / "plan" / "SKILL.md").read_text(),
                                       "5. On confirmation")
                + plan_launch_problems("skills/continue/SKILL.md", continue_text,
                                       "- At T3 or in a plan-only run, when the step is ticked")):
    fail(problem)

# dev-team builds a T2 plan from `exec.brief` only while the state holds no plan; after the
# build, review and finish read `state.briefs`. Continue must send an edited T2 brief into
# `exec.brief` only while there is no plan in the saved state, or the edit never reaches them.
brief_step = next((line for line in continue_lines if line.startswith("3. Re-read the Briefs")), None)
if brief_step is None or "`exec.brief`" not in brief_step or "holds no `plan`" not in brief_step:
    fail("skills/continue/SKILL.md: step 3 does not limit `exec.brief` to a T2 whose saved state holds no `plan`, "
         "so an edited brief after the build never reaches review or finish")
if len(errors) == errors_before_plan_launch:
    ok("the plan launch after the analysis checkpoint drops exec.decisions and exec.proceed; "
       "continue sends a T2 brief to exec.brief only before a plan exists")


# A plan document is the working paper of one task: by default the lead keeps it out of every
# commit and adds the plans directory to .gitignore; `docs.commit_plans: true` opts back in.
# The lead reads the setting by name, so the schema must declare it as an off-by-default
# boolean and lead.md must name it; and none of the statements that made a plan a committed
# file may come back in the files that tell the lead, the template or the profile what to do.
SCHEMA_REL = "schemas/conclave.schema.json"
LEAD_REL = "agents/lead.md"
PLAN_COMMIT_FILES = [LEAD_REL, "templates/plan.md", "skills/init/SKILL.md", SCHEMA_REL]
PLAN_COMMIT_RETIRED = [
    "committed record",
    "it is a committed file",
    "the plan document is in the first",
    "committed with the change",
    "where per-task plan documents are committed",
]


def plan_commit_problems(texts):
    """Every way the files in PLAN_COMMIT_FILES (relative path -> text) undo local plans."""
    problems = []
    try:
        docs = json.loads(texts[SCHEMA_REL])["properties"]["docs"]["properties"]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        return [f"{SCHEMA_REL}: cannot read `properties.docs.properties` ({e!r})"]
    setting = docs.get("commit_plans")
    if not isinstance(setting, dict):
        problems.append(f"{SCHEMA_REL}: `docs` does not declare `commit_plans`, the opt-in for committing plans")
    elif setting.get("type") != "boolean" or setting.get("default") is not False:
        problems.append(f"{SCHEMA_REL}: `docs.commit_plans` must be a boolean with default `false`, "
                        f"found type {setting.get('type')!r} and default {setting.get('default')!r}")
    elif not str(setting.get("description", "")).strip():
        problems.append(f"{SCHEMA_REL}: `docs.commit_plans` has no description")
    if "commit_plans" not in texts[LEAD_REL]:
        problems.append(f"{LEAD_REL}: does not name `commit_plans`, so the lead never reads the opt-in")
    for rel in PLAN_COMMIT_FILES:
        lowered = texts[rel].lower()
        for stale in PLAN_COMMIT_RETIRED:
            if stale in lowered:
                problems.append(f"{rel}: still says {stale!r}; plan documents are not committed by default")
    return problems


GOOD_PLAN_SCHEMA = json.dumps({"properties": {"docs": {"properties": {
    "plans": {"type": "string", "description": "Directory for per-task plan documents; ignored by git."},
    "commit_plans": {"type": "boolean", "default": False, "description": "Commit plan documents."},
}}}})
GOOD_PLAN_TEXTS = {
    LEAD_REL: "The plan document is not committed unless `profile.docs.commit_plans` is `true`.",
    "templates/plan.md": "(build-safe slices in order; the plan document is in none of them)",
    "skills/init/SKILL.md": "Propose `docs.plans`; plan documents are not committed by default.",
    SCHEMA_REL: GOOD_PLAN_SCHEMA,
}


def plan_case(rel, text):
    return {**GOOD_PLAN_TEXTS, rel: text}


def schema_case(**commit_plans):
    schema = json.loads(GOOD_PLAN_SCHEMA)
    setting = schema["properties"]["docs"]["properties"]
    if commit_plans:
        setting["commit_plans"] = commit_plans
    else:
        del setting["commit_plans"]
    return plan_case(SCHEMA_REL, json.dumps(schema))


BAD_PLAN_COMMITS = {
    "`commit_plans` missing": (schema_case(), "does not declare `commit_plans`"),
    "`commit_plans` not a boolean": (
        schema_case(type="string", default="false", description="x"), "must be a boolean with default `false`"),
    "`commit_plans` on by default": (
        schema_case(type="boolean", default=True, description="x"), "must be a boolean with default `false`"),
    "`commit_plans` without a default": (
        schema_case(type="boolean", description="x"), "must be a boolean with default `false`"),
    "`commit_plans` without a description": (schema_case(type="boolean", default=False), "has no description"),
    "lead.md no longer names `commit_plans`": (
        plan_case(LEAD_REL, "The plan document is not committed."), f"{LEAD_REL}: does not name `commit_plans`"),
    "the committed record back in lead.md": (
        plan_case(LEAD_REL, GOOD_PLAN_TEXTS[LEAD_REL] + " The plan document is the Committed record."),
        f"{LEAD_REL}: still says 'committed record'"),
    "the committed file back in lead.md": (
        plan_case(LEAD_REL, GOOD_PLAN_TEXTS[LEAD_REL] + " It is a committed file."),
        f"{LEAD_REL}: still says 'it is a committed file'"),
    "the first slice back in the plan template": (
        plan_case("templates/plan.md", "(build-safe slices in order; the plan document is in the first)"),
        "templates/plan.md: still says 'the plan document is in the first'"),
    "committed plans back in the init skill": (
        plan_case("skills/init/SKILL.md", "Propose `docs.plans` (where per-task plan documents are committed)."),
        "skills/init/SKILL.md: still says 'where per-task plan documents are committed'"),
    "committed with the change back in the schema": (
        plan_case(SCHEMA_REL, GOOD_PLAN_SCHEMA.replace("ignored by git.", "committed with the change.")),
        f"{SCHEMA_REL}: still says 'committed with the change'"),
}

errors_before_plan_commit = len(errors)
if plan_commit_problems(GOOD_PLAN_TEXTS):
    fail(f"plan commit check rejects valid files: {plan_commit_problems(GOOD_PLAN_TEXTS)}")
for case, (texts, expected) in BAD_PLAN_COMMITS.items():
    got = plan_commit_problems(texts)
    if len(got) != 1 or expected not in got[0]:
        fail(f"plan commit check on {case}: expected one problem containing {expected!r}, got {got}")
for problem in plan_commit_problems({rel: (PLUGIN / rel).read_text() for rel in PLAN_COMMIT_FILES}):
    fail(problem)
if len(errors) == errors_before_plan_commit:
    ok(f"plan documents stay local by default: the schema declares docs.commit_plans off, lead.md names it, "
       f"no retired statement remains ({len(BAD_PLAN_COMMITS)} bad variants rejected)")


# The default rests on rules only lead.md carries: step 2 of the plan document section adds the
# ignore lines (the directory with one trailing slash, so the plan-named pattern after it never
# reads `//`, which git does not match), asks the user instead of guessing when the plans directory
# tracks other documents, checks the new lines with `git check-ignore`, gives the one-time notice
# only where it adds the line, and keeps `.gitignore` in `exec.lead_files` only while its diff
# against the base is the lead's own added lines (scope-check.sh compares the tree with the base,
# so a line committed by an earlier task would otherwise be sent to a dev to revert, while any
# other edit must still reach the scope gate). The Commit proposal must stage the lead's own
# uncommitted files in a slice of their own, since no workflow slice carries them, put a committed
# plan in that slice, and keep the plan document out of every slice by default.
LEAD_STEP_2 = re.compile(r"^2\. Create `\.claude/conclave/runs/.*$(?:\n {3}.*$)*", re.M)
LEAD_COMMIT = re.compile(r"^## Commit proposal\n(.*?)(?=^## |\Z)", re.S | re.M)
LEAD_IGNORE_RULES = [
    (LEAD_STEP_2, "`.claude/conclave/`", "no longer ignores the run JSON directory"),
    (LEAD_STEP_2, "unless plans are committed, the plans directory", "no longer ignores the plans directory"),
    (LEAD_STEP_2, "one trailing slash", "no longer says how the plans directory line ends"),
    (LEAD_STEP_2, "git ls-files", "no longer checks what is tracked in the plans directory before ignoring it"),
    (LEAD_STEP_2, "- **Tier:**", "no longer tells a tracked plan document from another date-named document"),
    (LEAD_STEP_2, "AskUserQuestion", "no longer asks the user when the plans directory tracks other documents"),
    (LEAD_STEP_2, "<plans directory without its trailing slash>/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-*.md",
     "no longer offers a plan-named pattern git can match"),
    (LEAD_STEP_2, "keeps the old behaviour", "no longer gives the notice to a project that already tracks plans"),
    (LEAD_STEP_2, "in the message where you add", "no longer limits the notice to the message that adds the line"),
    (LEAD_STEP_2, "Never untrack", "no longer forbids untracking files in the plans directory"),
    (LEAD_STEP_2, "git check-ignore", "no longer checks that the new lines ignore the run JSON and the plan"),
    (LEAD_STEP_2, "git diff <profile.base> -- .gitignore",
     "no longer reads the diff of `.gitignore` against the base before naming it in `exec.lead_files`"),
    (LEAD_STEP_2, "removes none", "no longer leaves `.gitignore` out of `exec.lead_files` when other lines changed"),
    (LEAD_COMMIT, "`.gitignore`", "the Commit proposal no longer commits the `.gitignore` lines the lead added"),
    (LEAD_COMMIT, "first slice of its own", "the Commit proposal no longer gives the lead's own files a slice"),
    (LEAD_COMMIT, "git status --porcelain",
     "the Commit proposal no longer limits the lead's slice to files with uncommitted changes"),
    (LEAD_COMMIT, "the slice of your own files",
     "the Commit proposal no longer says which first slice a committed plan goes into"),
    (LEAD_COMMIT, "By default the plan document is in no slice",
     "the Commit proposal no longer keeps the plan document out of every slice by default"),
]
# A placeholder for a directory that ends in a slash, followed by another slash, gives `//`.
LEAD_IGNORE_FORBIDDEN = [
    (LEAD_STEP_2, "<plans directory>/", "writes the plan-named pattern after a directory that ends in a slash"),
    (LEAD_STEP_2, "//", "writes an ignore line with `//`, which git never matches"),
]


def lead_ignore_problems(lead_text):
    """Every rule of LEAD_IGNORE_RULES that lead_text no longer carries, and every forbidden form it
    carries, naming lead.md."""
    problems = []
    for section, needle, why in LEAD_IGNORE_RULES:
        found = section.search(lead_text)
        if not found:
            problems.append(f"{LEAD_REL}: {why} (section {section.pattern!r} not found)")
        elif needle not in found.group(0):
            problems.append(f"{LEAD_REL}: {why} (missing {needle!r})")
    for section, needle, why in LEAD_IGNORE_FORBIDDEN:
        found = section.search(lead_text)
        if found and needle in found.group(0):
            problems.append(f"{LEAD_REL}: {why} (found {needle!r})")
    return problems


GOOD_LEAD_IGNORE = (
    "2. Create `.claude/conclave/runs/<slug>.json`. Local working state:\n"
    "   - The ignore file lists `.claude/conclave/` and, unless plans are committed, the plans directory, with "
    "one trailing slash.\n"
    "   - Run git ls-files first; a plan document carries the - **Tier:** line; otherwise ask with "
    "AskUserQuestion, offering "
    "`<plans directory without its trailing slash>/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-*.md`.\n"
    "   - Say once, in the message where you add the line, that `docs.commit_plans: true` keeps the old behaviour. "
    "Never untrack them.\n"
    "   - Confirm with git check-ignore.\n"
    "   - Name it in `exec.lead_files` while `git diff <profile.base> -- .gitignore` adds only these lines "
    "and removes none.\n"
    "3. Presentation.\n"
    "## Commit proposal\n"
    "Lead files (`.gitignore`) that git status --porcelain shows go into a first slice of its own; a committed "
    "plan goes into the slice of your own files. By default the plan document is in no slice.\n"
    "## Rules\n"
)
BAD_LEAD_IGNORE = {
    f"lead.md without {needle!r}": (GOOD_LEAD_IGNORE.replace(needle, "", 1), why)
    for _, needle, why in LEAD_IGNORE_RULES
}
BAD_LEAD_IGNORE["lead.md with a pattern after `<plans directory>/`"] = (
    GOOD_LEAD_IGNORE.replace("Confirm with", "Or `<plans directory>/*.md`. Confirm with", 1),
    "after a directory that ends in a slash")
BAD_LEAD_IGNORE["lead.md with a `//` ignore line"] = (
    GOOD_LEAD_IGNORE.replace("Confirm with", "Default `docs/plans//[0-9]*.md`. Confirm with", 1), "`//`")
BAD_LEAD_IGNORE["lead.md without step 2"] = (
    GOOD_LEAD_IGNORE.replace("2. Create", "Create", 1), "(section")
BAD_LEAD_IGNORE["lead.md without a Commit proposal"] = (
    GOOD_LEAD_IGNORE.replace("## Commit proposal", "## Commits", 1), "(section")
BAD_LEAD_IGNORE["lead.md with step 2's sub-bullets moved out of it"] = (
    GOOD_LEAD_IGNORE.replace("state:\n   - The", "state:\n\nThe", 1), "(missing")

errors_before_lead_ignore = len(errors)
if lead_ignore_problems(GOOD_LEAD_IGNORE):
    fail(f"lead ignore check rejects a valid lead.md: {lead_ignore_problems(GOOD_LEAD_IGNORE)}")
for case, (text, expected) in BAD_LEAD_IGNORE.items():
    got = lead_ignore_problems(text)
    if case.endswith(("step 2", "Commit proposal", "moved out of it")):
        # Losing a whole section, or the sub-bullets of step 2, drops every rule it carries.
        if len(got) < 2 or not all(expected in p and p.startswith(f"{LEAD_REL}:") for p in got):
            fail(f"lead ignore check on {case}: expected several problems containing {expected!r}, got {got}")
    elif len(got) != 1 or expected not in got[0] or not got[0].startswith(f"{LEAD_REL}:"):
        fail(f"lead ignore check on {case}: expected one problem containing {expected!r}, got {got}")
for problem in lead_ignore_problems((PLUGIN / LEAD_REL).read_text()):
    fail(problem)
if len(errors) == errors_before_lead_ignore:
    ok(f"lead.md ignores the plans directory with a pattern git matches, asks before ignoring other documents, "
       f"warns once, keeps only its own .gitignore lines in lead_files and commits them "
       f"({len(BAD_LEAD_IGNORE)} bad variants rejected)")

# The rest of the local-plan default lives in prose the lead and the skills follow, outside the
# two lead.md sections checked above: the plan-document paragraph says a request in the task opts
# that task in without touching the profile; the Commit proposal sets Status `done` in the local
# document by default; /conclave:plan step 3 names both ignore lines; /conclave:continue no longer
# promises a restart "from another machine" when plans are not committed; /conclave:init says plans
# are not committed by default and does not ask about the opt-in; and the profile template leaves
# `docs.commit_plans` out, so a project created from it keeps its plans local.
LOCAL_PLAN_FILES = [LEAD_REL, "skills/plan/SKILL.md", "skills/continue/SKILL.md", "skills/init/SKILL.md",
                    "templates/conclave.json"]
LEAD_PLAN_PARAGRAPH = "Every task at T1 and above is written down"
PLAN_STEP_3 = "3. Create the plan document"
CONTINUE_NO_RUN = "   - A slug with no run JSON"
INIT_DOCS = "- **Docs.**"


def anchored_line(text, prefix):
    """The first line of text that starts with prefix, or None."""
    return next((line for line in text.splitlines() if line.startswith(prefix)), None)


def local_plan_prompt_problems(texts):
    """Every way lead.md, the plan, continue and init skills and the profile template (relative path ->
    text) drop a rule of the local-plan default, one message each, naming the file."""
    problems = []

    paragraph = anchored_line(texts[LEAD_REL], LEAD_PLAN_PARAGRAPH)
    if paragraph is None:
        problems.append(f"{LEAD_REL}: no plan-document paragraph starting {LEAD_PLAN_PARAGRAPH!r}")
    else:
        for needle, why in [("asks in the task", "no longer lets a request in the task commit the plan"),
                            ("do not change the profile", "no longer keeps a request in the task out of the profile")]:
            if needle not in paragraph:
                problems.append(f"{LEAD_REL}: the plan-document paragraph {why} (missing {needle!r})")

    commit = LEAD_COMMIT.search(texts[LEAD_REL])
    done_local = "Status `done` in the local document"
    if commit is None:
        problems.append(f"{LEAD_REL}: no `## Commit proposal` section")
    elif done_local not in commit.group(1):
        problems.append(f"{LEAD_REL}: the Commit proposal no longer sets Status `done` in the uncommitted plan "
                        f"document after the last commit (missing {done_local!r})")

    step_3 = anchored_line(texts["skills/plan/SKILL.md"], PLAN_STEP_3)
    if step_3 is None:
        problems.append(f"skills/plan/SKILL.md: no step starting {PLAN_STEP_3!r}")
    else:
        for needle in ("`.claude/conclave/`", "unless plans are committed, the plans directory"):
            if needle not in step_3:
                problems.append(f"skills/plan/SKILL.md: step 3 does not name both ignore lines (missing {needle!r})")

    restart = anchored_line(texts["skills/continue/SKILL.md"], CONTINUE_NO_RUN)
    if restart is None:
        problems.append(f"skills/continue/SKILL.md: no bullet starting {CONTINUE_NO_RUN.strip()!r}")
    else:
        if "present on this machine" not in restart:
            problems.append("skills/continue/SKILL.md: the restart from a plan document does not say the document "
                            "must be present on this machine")
        # Each sentence that mentions another machine must tie it to committed plans.
        for sentence in re.split(r"(?<=[.;])\s+", restart):
            if "another machine" in sentence and "commit" not in sentence:
                problems.append("skills/continue/SKILL.md: the restart from a plan document still covers a run from "
                                "another machine without tying it to a project that commits its plans")

    docs_line = anchored_line(texts["skills/init/SKILL.md"], INIT_DOCS)
    if docs_line is None:
        problems.append(f"skills/init/SKILL.md: no bullet starting {INIT_DOCS!r}")
    else:
        for needle, why in [("`docs.plans`", "no longer proposes `docs.plans`"),
                            ("not committed by default", "no longer says plan documents are not committed by default"),
                            ("do not ask", "no longer says not to ask about `docs.commit_plans`")]:
            if needle not in docs_line:
                problems.append(f"skills/init/SKILL.md: the Docs bullet {why} (missing {needle!r})")

    try:
        template_docs = json.loads(texts["templates/conclave.json"]).get("docs", {})
    except (json.JSONDecodeError, AttributeError) as e:
        problems.append(f"templates/conclave.json: cannot read `docs` ({e!r})")
    else:
        if "commit_plans" in template_docs:
            problems.append("templates/conclave.json: sets `docs.commit_plans`; the opt-in is left out of new profiles")
    return problems


GOOD_LOCAL_PLAN = {
    LEAD_REL: (
        f"{LEAD_PLAN_PARAGRAPH}. Not committed unless `profile.docs.commit_plans` is `true` or the user asks in the "
        "task. A request holds for that task; do not change the profile unless asked.\n"
        "## Commit proposal\nBy default the plan document is in no slice; set Status `done` in the local document.\n"
        "## Rules\n"),
    "skills/plan/SKILL.md": (
        f"{PLAN_STEP_3} as lead.md says (`.claude/conclave/` and, unless plans are committed, the plans directory).\n"),
    "skills/continue/SKILL.md": (
        "1. Pick the run.\n"
        f"{CONTINUE_NO_RUN} but a plan document: the state is lost (the JSON was deleted, or, in a project that "
        "commits its plans, the run came from another machine). The document must be present on this machine; "
        "a run from another machine needs its document committed or copied.\n"),
    "skills/init/SKILL.md": (
        f"{INIT_DOCS} Propose `docs.plans`; plan documents are not committed by default. Leave `docs.commit_plans` "
        "out and do not ask about it.\n"),
    "templates/conclave.json": json.dumps({"docs": {"plans": "docs/plans/"}}),
}


def local_plan_case(rel, old, new):
    assert old in GOOD_LOCAL_PLAN[rel], (rel, old)
    return {**GOOD_LOCAL_PLAN, rel: GOOD_LOCAL_PLAN[rel].replace(old, new, 1)}


BAD_LOCAL_PLAN = {
    "lead.md without the request in the task": (
        local_plan_case(LEAD_REL, "or the user asks in the task", ""), "missing 'asks in the task'"),
    "lead.md changing the profile on a request": (
        local_plan_case(LEAD_REL, "do not change the profile unless asked", "save it in the profile"),
        "missing 'do not change the profile'"),
    "lead.md without the plan-document paragraph": (
        local_plan_case(LEAD_REL, LEAD_PLAN_PARAGRAPH, "Each task is written down"), "no plan-document paragraph"),
    "lead.md without Status done in the local document": (
        local_plan_case(LEAD_REL, "set Status `done` in the local document", "leave Status alone"),
        "no longer sets Status `done`"),
    "lead.md without a Commit proposal": (
        local_plan_case(LEAD_REL, "## Commit proposal", "## Commits"), "no `## Commit proposal`"),
    "plan step 3 with only the run JSON line": (
        local_plan_case("skills/plan/SKILL.md", " and, unless plans are committed, the plans directory", ""),
        "missing 'unless plans are committed, the plans directory'"),
    "plan step 3 without the run JSON line": (
        local_plan_case("skills/plan/SKILL.md", "`.claude/conclave/` and", ""), "missing '`.claude/conclave/`'"),
    "plan without step 3": (
        local_plan_case("skills/plan/SKILL.md", PLAN_STEP_3, "Create the plan document"), "no step starting"),
    "continue without this machine": (
        local_plan_case("skills/continue/SKILL.md", "must be present on this machine", "is read"),
        "must be present on this machine"),
    "continue with the old another-machine wording": (
        local_plan_case("skills/continue/SKILL.md", "the JSON was deleted, or, in a project that commits its plans, "
                        "the run came from another machine", "the JSON was deleted or the run came from another machine"),
        "without tying it to a project that commits its plans"),
    "continue without the restart bullet": (
        local_plan_case("skills/continue/SKILL.md", CONTINUE_NO_RUN, "   - No run JSON"), "no bullet starting"),
    "init without not committed by default": (
        local_plan_case("skills/init/SKILL.md", "plan documents are not committed by default", "plans are committed"),
        "missing 'not committed by default'"),
    "init asking about commit_plans": (
        local_plan_case("skills/init/SKILL.md", "out and do not ask about it", "and ask the user whether to set it"),
        "missing 'do not ask'"),
    "init without docs.plans": (
        local_plan_case("skills/init/SKILL.md", "Propose `docs.plans`", "Propose a plans directory"),
        "missing '`docs.plans`'"),
    "the profile template sets commit_plans": (
        local_plan_case("templates/conclave.json", '"docs/plans/"}', '"docs/plans/", "commit_plans": true}'),
        "templates/conclave.json: sets `docs.commit_plans`"),
}

errors_before_local_plan = len(errors)
if local_plan_prompt_problems(GOOD_LOCAL_PLAN):
    fail(f"local plan check rejects valid files: {local_plan_prompt_problems(GOOD_LOCAL_PLAN)}")
for case, (texts, expected) in BAD_LOCAL_PLAN.items():
    got = local_plan_prompt_problems(texts)
    if len(got) != 1 or expected not in got[0]:
        fail(f"local plan check on {case}: expected one problem containing {expected!r}, got {got}")
for problem in local_plan_prompt_problems({rel: (PLUGIN / rel).read_text() for rel in LOCAL_PLAN_FILES}):
    fail(problem)
if len(errors) == errors_before_local_plan:
    ok(f"lead, plan, continue, init and the profile template keep plans local by default "
       f"({len(BAD_LOCAL_PLAN)} bad variants rejected)")

# The ignore lines are prose the lead copies into a project's .gitignore, so what they match is
# git's business, not the prompt's: every default plans line lead.md step 2 writes (a backticked
# `docs/plans/...`) is put in a scratch repository's .gitignore on its own, and git must ignore a
# plan document of the template's name under it; a plan-named pattern must leave a non-plan file
# such as `docs/plans/README.md` alone, and `.claude/conclave/` must ignore the run JSON.
PLAN_DOC_PATH = "docs/plans/2026-11-21-plan-documents-stay-local.md"
NON_PLAN_PATH = "docs/plans/README.md"
RUN_JSON_PATH = ".claude/conclave/runs/plan-documents-stay-local.json"


def ignore_line_problems(step_2):
    """Every default ignore line in step_2 that git does not apply as lead.md describes it."""
    problems = []
    lines = sorted(set(re.findall(r"`(docs/plans/[^`]*)`", step_2)))
    if not lines:
        return [f"{LEAD_REL}: step 2 names no default plans line (`docs/plans/...`)"]
    if "`.claude/conclave/`" not in step_2:
        problems.append(f"{LEAD_REL}: step 2 does not name the `.claude/conclave/` line")
    with tempfile.TemporaryDirectory() as repo:
        init = subprocess.run(["git", "init", "-q", repo], capture_output=True, text=True)
        if init.returncode != 0:
            return [f"cannot create a scratch git repository: {init.stderr.strip()}"]

        def ignored(pattern, path):
            Path(repo, ".gitignore").write_text(pattern + "\n")
            return subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=repo).returncode == 0

        if not ignored(".claude/conclave/", RUN_JSON_PATH):
            problems.append(f"git does not ignore {RUN_JSON_PATH} with `.claude/conclave/`")
        for line in lines:
            if not ignored(line, PLAN_DOC_PATH):
                problems.append(f"{LEAD_REL}: git does not ignore {PLAN_DOC_PATH} with the line `{line}`")
            if line != "docs/plans/" and ignored(line, NON_PLAN_PATH):
                problems.append(f"{LEAD_REL}: the plan-named line `{line}` also ignores {NON_PLAN_PATH}")
    return problems


GOOD_STEP_2 = ("2. Create `.claude/conclave/runs/<slug>.json`; ignore `.claude/conclave/` and `docs/plans/`, or "
               "`docs/plans/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-*.md`.")
BAD_STEP_2 = {
    "a `//` plan-named line": (
        GOOD_STEP_2.replace("`docs/plans/[0-9]", "`docs/plans//[0-9]"), "git does not ignore"),
    "a plan-named line that matches every file": (
        GOOD_STEP_2.replace("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-*.md", "*"), "also ignores"),
    "a plans line without a slash before the file": (
        GOOD_STEP_2.replace("`docs/plans/[0-9]", "`docs/plans/x[0-9]"), "git does not ignore"),
    "no default plans line": (GOOD_STEP_2.replace("`docs/plans/", "`plans/"), "names no default plans line"),
    "no run JSON line": (GOOD_STEP_2.replace("ignore `.claude/conclave/` and", "ignore"), "`.claude/conclave/` line"),
}

errors_before_ignore_lines = len(errors)
if ignore_line_problems(GOOD_STEP_2):
    fail(f"ignore line check rejects valid lines: {ignore_line_problems(GOOD_STEP_2)}")
for case, (text, expected) in BAD_STEP_2.items():
    got = ignore_line_problems(text)
    if len(got) != 1 or expected not in got[0]:
        fail(f"ignore line check on {case}: expected one problem containing {expected!r}, got {got}")
real_step_2 = LEAD_STEP_2.search((PLUGIN / LEAD_REL).read_text())
for problem in ignore_line_problems(real_step_2.group(0) if real_step_2 else ""):
    fail(problem)
if len(errors) == errors_before_ignore_lines:
    ok(f"git applies the default ignore lines of lead.md step 2 as described ({len(BAD_STEP_2)} bad variants rejected)")


# A project records whether its documentation follows Diátaxis in `docs.diataxis`: a boolean the
# user sets, with no default, because an absent key is what tells the lead and /conclave:init that
# the question is still open; the profile template must not answer it for the user. The rules live
# in the writing pack's `## Diátaxis` section with the four directory names; the docs-writer and
# the lead name the key and point at that section without restating the rules (the directory names
# stay out of both agents). The section that moves is the smallest one holding the edit, and the
# README's entry-point sections never move, so a one-line edit cannot carry a chapter or hollow the
# README. The lead asks with AskUserQuestion only when `docs.paths` is non-empty, never when the key
# is present, and adds `docs/` to `docs.paths` on a yes when no entry ends with `/` (else the pack's
# `docs/` fallback is outside the writer's reach). A directory entry is one that ends with `/`, as
# the scope gate reads it: a bare `docs` matches only a file of that name, so the four directories
# under it would be out of scope. The lead names the profile in `exec.lead_files` while its
# difference from `profile.base` is only the lines it wrote with the user's agreement, not only in
# the task that asked: the scope gate compares the tree with the base, commits included, so a later
# task on the branch would otherwise send the committed answer to a dev to revert; any other change
# (a subagent's edit) keeps the profile out so the gate still catches it. An untracked profile, which
# `git diff` does not show, is proposed for a commit first. /conclave:init asks when it composes a
# profile, keeps the answer on `--force`, and reports the open question on an existing one. Nothing
# executes these prompts, so the wording is guarded.
WRITING_REL = "skills/writing-docs/SKILL.md"
DOCS_WRITER_REL = "agents/docs-writer.md"
INIT_REL = "skills/init/SKILL.md"
TEMPLATE_REL = "templates/conclave.json"
DIATAXIS_FILES = [SCHEMA_REL, TEMPLATE_REL, WRITING_REL, DOCS_WRITER_REL, LEAD_REL, INIT_REL]
DIATAXIS_KEY = "`docs.diataxis`"
DIATAXIS_HEADING = "## Diátaxis"
DIATAXIS_DIRS = ["`tutorials/`", "`how-to/`", "`reference/`", "`explanation/`"]
DIATAXIS_FALLBACK = "`docs/`"
# The instruction itself: the option texts name `docs/` too, as a consequence, without writing it.
DIATAXIS_ADD = f"add {DIATAXIS_FALLBACK}"
# A directory entry of `docs.paths` is one that ends with `/`, as the scope gate reads it. The
# instructions, not the option texts that also say it, carry these needles.
PACK_DIRECTORY_ENTRY = "the first entry that ends with `/`"
DIRECTORY_ENTRY = "no entry of `docs.paths` ends with `/`"
WRITING_KEPT_HEADINGS = ["## Document kinds", "## Mermaid patterns"]
WRITING_KEPT_TEXT = ["The plan document (`templates/plan.md`)"]
PACK_RULES = [
    ("deepest heading", "does not define the section that moves as the smallest one holding the edit"),
    ("entry-point sections", "does not keep the README's entry-point sections in place"),
    (PACK_DIRECTORY_ENTRY, "does not define a directory entry of `docs.paths` as one that ends with `/`"),
]
# Wording that counts a `docs.paths` entry without a trailing `/` as a directory, which the scope
# gate compares as a single file.
BARE_DIRECTORY = "directory in the tree"

LEAD_RULES = [
    ("Never ask when the key is present", "no longer says it never asks again"),
    ("non-empty `docs.paths`", "is no longer limited to a non-empty `docs.paths`"),
    (DIATAXIS_ADD, f"no longer adds {DIATAXIS_FALLBACK} to `docs.paths` on a yes"),
    (DIRECTORY_ENTRY, "no longer adds `docs/` only when no entry of `docs.paths` ends with `/`"),
]
# Once the profile is named in `exec.lead_files`, the scope gate lets every edit to it through.
LEAD_FILES_RULES = [
    ("profile.base", "does not keep the profile in `exec.lead_files` while it differs from `profile.base`; a "
                     "later task on the branch sends the answer to a dev to revert"),
    ("changes nothing but lines you wrote", "names the profile in `exec.lead_files` whatever its diff holds, so a "
                                            "subagent's edit to it passes the scope gate"),
    ("untracked", "does not handle an untracked profile, which `git diff` does not show"),
]

BLOCK_START = re.compile(r"^(#|- |\||\d+\. |\*\*)")


def blocks(text):
    """The paragraphs, list items, headings and table rows of a Markdown text, each with its
    continuation lines joined by spaces, so a rule wrapped over several lines reads as one."""
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            found.append("")
        elif not found or not found[-1] or BLOCK_START.match(stripped):
            found.append(stripped)
        else:
            found[-1] += " " + stripped
    return [block for block in found if block]


def block_with(text, *needles):
    """The first block of text that contains every needle, or None."""
    return next((b for b in blocks(text) if all(n in b for n in needles)), None)


def diataxis_problems(texts):
    """Every way the files in DIATAXIS_FILES (relative path -> text) drop the Diátaxis setting, one
    message each, naming the file."""
    problems = []
    try:
        docs = json.loads(texts[SCHEMA_REL])["properties"]["docs"]["properties"]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        return [f"{SCHEMA_REL}: cannot read `properties.docs.properties` ({e!r})"]
    setting = docs.get("diataxis")
    if not isinstance(setting, dict):
        problems.append(f"{SCHEMA_REL}: `docs` does not declare `diataxis`, the project's Diátaxis answer")
    elif setting.get("type") != "boolean":
        problems.append(f"{SCHEMA_REL}: `docs.diataxis` must be a boolean, found type {setting.get('type')!r}")
    elif "default" in setting:
        problems.append(f"{SCHEMA_REL}: `docs.diataxis` has a default ({setting['default']!r}); an absent key must "
                        "mean the user has not been asked")
    elif not str(setting.get("description", "")).strip():
        problems.append(f"{SCHEMA_REL}: `docs.diataxis` has no description")

    try:
        template_docs = json.loads(texts[TEMPLATE_REL]).get("docs", {})
    except (json.JSONDecodeError, AttributeError) as e:
        problems.append(f"{TEMPLATE_REL}: cannot read `docs` ({e!r})")
    else:
        if "diataxis" in template_docs:
            problems.append(f"{TEMPLATE_REL}: sets `docs.diataxis`; the answer is the user's, asked for each project")

    writing_lines = [line.rstrip() for line in texts[WRITING_REL].splitlines()]
    pack = section(writing_lines, DIATAXIS_HEADING)
    if pack is None:
        problems.append(f"{WRITING_REL}: no `{DIATAXIS_HEADING}` section")
    else:
        pack_text = " ".join(line.strip() for line in pack)
        missing = [d for d in DIATAXIS_DIRS if d not in pack_text]
        if missing:
            problems.append(f"{WRITING_REL}: the `{DIATAXIS_HEADING}` section does not name {', '.join(missing)}")
        for needle, why in PACK_RULES:
            if needle not in pack_text:
                problems.append(f"{WRITING_REL}: the `{DIATAXIS_HEADING}` section {why} (missing {needle!r})")
        if BARE_DIRECTORY in pack_text:
            problems.append(f"{WRITING_REL}: the `{DIATAXIS_HEADING}` section counts a `docs.paths` entry without a "
                            "trailing `/` as a directory; the scope gate reads it as a single file")
    lost = ([h for h in WRITING_KEPT_HEADINGS if h not in writing_lines]
            + [t for t in WRITING_KEPT_TEXT if t not in texts[WRITING_REL]])
    if lost:
        problems.append(f"{WRITING_REL}: lost {', '.join(f'`{h}`' for h in lost)}")
    if block_with(texts[WRITING_REL], "existing structure", "does not use Diátaxis") is None:
        problems.append(f"{WRITING_REL}: the rule to keep the existing structure is not limited to a project that "
                        "does not use Diátaxis")

    writer_rule = block_with(texts[DOCS_WRITER_REL], DIATAXIS_KEY, "`conclave:writing-docs`", "`gaps`")
    if DIATAXIS_KEY not in texts[DOCS_WRITER_REL]:
        problems.append(f"{DOCS_WRITER_REL}: does not name {DIATAXIS_KEY}")
    elif writer_rule is None:
        problems.append(f"{DOCS_WRITER_REL}: no paragraph that names {DIATAXIS_KEY}, points to "
                        "`conclave:writing-docs` and lists unfixable links under `gaps`")

    lead_rule = block_with(texts[LEAD_REL], DIATAXIS_KEY, "AskUserQuestion")
    if DIATAXIS_KEY not in texts[LEAD_REL]:
        problems.append(f"{LEAD_REL}: does not name {DIATAXIS_KEY}")
    elif lead_rule is None:
        problems.append(f"{LEAD_REL}: no paragraph that names {DIATAXIS_KEY} and asks the question with "
                        "AskUserQuestion")
    else:
        for needle, why in LEAD_RULES:
            if needle not in lead_rule:
                problems.append(f"{LEAD_REL}: the Diátaxis question {why} (missing {needle!r})")
        if "`exec.lead_files`" not in lead_rule:
            problems.append(f"{LEAD_REL}: the Diátaxis question no longer names the profile in `exec.lead_files`")
        else:
            for needle, why in LEAD_FILES_RULES:
                if needle not in lead_rule:
                    problems.append(f"{LEAD_REL}: the Diátaxis question {why} (missing {needle!r})")
        if "of this task" in lead_rule:
            problems.append(f"{LEAD_REL}: the Diátaxis question limits `exec.lead_files` to the task that asked "
                            "(\"of this task\")")

    for rel in (DOCS_WRITER_REL, LEAD_REL):
        restated = [d for d in DIATAXIS_DIRS if d in texts[rel]]
        if restated:
            problems.append(f"{rel}: names {', '.join(restated)}; the framework's rules belong in {WRITING_REL}")

    init_ask = block_with(texts[INIT_REL], DIATAXIS_KEY, "AskUserQuestion")
    if init_ask is None:
        problems.append(f"{INIT_REL}: does not ask the Diátaxis question with AskUserQuestion and write "
                        f"{DIATAXIS_KEY} when it composes a profile")
    else:
        if DIATAXIS_ADD not in init_ask:
            problems.append(f"{INIT_REL}: no longer adds {DIATAXIS_FALLBACK} to `docs.paths` on a yes")
        if DIRECTORY_ENTRY not in init_ask:
            problems.append(f"{INIT_REL}: no longer adds {DIATAXIS_FALLBACK} only when no entry of `docs.paths` ends "
                            "with `/`")
        if "`--force`" not in init_ask or "carry" not in init_ask:
            problems.append(f"{INIT_REL}: does not carry an existing {DIATAXIS_KEY} over on `--force`")
    if block_with(texts[INIT_REL], DIATAXIS_KEY, "still open") is None:
        problems.append(f"{INIT_REL}: does not report the Diátaxis question as still open on an existing profile "
                        f"without {DIATAXIS_KEY}")
    return problems


GOOD_DIATAXIS = {
    SCHEMA_REL: json.dumps({"properties": {"docs": {"properties": {
        "diataxis": {"type": "boolean", "description": "Whether the documentation follows Diátaxis."}}}}}),
    TEMPLATE_REL: json.dumps({"docs": {"paths": ["docs/"]}}),
    WRITING_REL: (
        "## Structure\n"
        "- In a project that does not use Diátaxis, and in sections a change does not touch,\n"
        "  keep the document's existing structure.\n"
        "## Mermaid patterns\n"
        "## Document kinds\n"
        "The plan document (`templates/plan.md`) is an analysis.\n"
        f"{DIATAXIS_HEADING}\n"
        "| Tutorial | `tutorials/` |\n| How-to | `how-to/` |\n| Reference | `reference/` |\n"
        "| Explanation | `explanation/` |\n"
        "Under the first entry that ends with `/`.\n"
        "3. Move the smallest section: from the deepest heading above the edit.\n"
        "4. Never move the README's entry-point sections.\n"),
    DOCS_WRITER_REL: (
        "## Where the text goes\n\n"
        f"When {DIATAXIS_KEY} is `true`, follow the \"Diátaxis\" section of `conclave:writing-docs`;\n"
        "list links you may not fix under `gaps`.\n"),
    LEAD_REL: (
        f"4. When the profile has a non-empty `docs.paths` and no {DIATAXIS_KEY}, ask with AskUserQuestion; on a "
        f"yes, when no entry of `docs.paths` ends with `/`, add "
        f"{DIATAXIS_FALLBACK}. Never ask when the key is present. Name the "
        "profile in `exec.lead_files` while `git diff <profile.base>` changes nothing but lines you wrote; propose "
        "committing an untracked profile.\n"),
    INIT_REL: (
        f"3. When the profile has no {DIATAXIS_KEY}, say the question is still open.\n\n"
        f"Ask with AskUserQuestion and write {DIATAXIS_KEY}; on a yes, when no entry of `docs.paths` ends with "
        f"`/`, add {DIATAXIS_FALLBACK}. With `--force`, "
        "carry the old value over.\n"),
}


def diataxis_case(rel, *pairs):
    """GOOD_DIATAXIS with each (old, new) pair of `pairs`, given flat, replaced once in rel."""
    text = GOOD_DIATAXIS[rel]
    for old, new in zip(pairs[::2], pairs[1::2]):
        assert old in text, (rel, old)
        text = text.replace(old, new, 1)
    return {**GOOD_DIATAXIS, rel: text}


def diataxis_schema_case(**setting):
    schema = json.loads(GOOD_DIATAXIS[SCHEMA_REL])
    properties = schema["properties"]["docs"]["properties"]
    if setting:
        properties["diataxis"] = setting
    else:
        del properties["diataxis"]
    return {**GOOD_DIATAXIS, SCHEMA_REL: json.dumps(schema)}


BAD_DIATAXIS = {
    "`diataxis` missing from the schema": (diataxis_schema_case(), "does not declare `diataxis`"),
    "`diataxis` not a boolean": (
        diataxis_schema_case(type="string", description="x"), "`docs.diataxis` must be a boolean"),
    "`diataxis` with a default": (
        diataxis_schema_case(type="boolean", default=True, description="x"), "`docs.diataxis` has a default"),
    "`diataxis` with a false default": (
        diataxis_schema_case(type="boolean", default=False, description="x"), "`docs.diataxis` has a default"),
    "`diataxis` without a description": (diataxis_schema_case(type="boolean"), "`docs.diataxis` has no description"),
    "the profile template answers the question": (
        diataxis_case(TEMPLATE_REL, '["docs/"]}', '["docs/"], "diataxis": true}'),
        f"{TEMPLATE_REL}: sets `docs.diataxis`"),
    "the pack without its Diátaxis section": (
        diataxis_case(WRITING_REL, DIATAXIS_HEADING + "\n", "## Kinds\n"), f"{WRITING_REL}: no `{DIATAXIS_HEADING}`"),
    "the pack without `how-to/`": (
        diataxis_case(WRITING_REL, "`how-to/`", "`guides/`"), "does not name `how-to/`"),
    "the pack without `explanation/`": (
        diataxis_case(WRITING_REL, "`explanation/`", "`background/`"), "does not name `explanation/`"),
    # The directory names count only inside the section: one moved above it is missing from it.
    "a directory named only outside the Diátaxis section": (
        diataxis_case(WRITING_REL, "`tutorials/`", "`lessons/`", "## Mermaid patterns\n",
                      "## Mermaid patterns\nSee `tutorials/`.\n"),
        "does not name `tutorials/`"),
    "the pack without its Document kinds": (
        diataxis_case(WRITING_REL, "## Document kinds\n", ""), "lost `## Document kinds`"),
    "the pack without its Mermaid patterns": (
        diataxis_case(WRITING_REL, "## Mermaid patterns\n", ""), "lost `## Mermaid patterns`"),
    "the pack without its plan-document paragraph": (
        diataxis_case(WRITING_REL, "The plan document (`templates/plan.md`)", "Plans"),
        "lost `The plan document (`templates/plan.md`)`"),
    # A one-line edit inside a large chapter must not carry the whole chapter.
    "the pack moving a whole chapter": (
        diataxis_case(WRITING_REL, "the smallest section: from the deepest heading above the edit",
                      "the whole section"),
        "smallest one holding the edit"),
    "the pack moving the README's entry point": (
        diataxis_case(WRITING_REL, "4. Never move the README's entry-point sections.\n", ""),
        "entry-point sections in place"),
    # The scope gate prefix-matches only an entry ending with `/`: the directories under a bare
    # `docs` entry are out of scope and sent to a dev to revert.
    "the pack without its directory-entry rule": (
        diataxis_case(WRITING_REL, PACK_DIRECTORY_ENTRY, "the first directory"), "one that ends with `/`"),
    "the pack counting a bare entry as a directory": (
        diataxis_case(WRITING_REL, PACK_DIRECTORY_ENTRY, PACK_DIRECTORY_ENTRY + " or names a directory in the tree"),
        "counts a `docs.paths` entry without a trailing `/`"),
    "the keep-the-structure rule left unscoped": (
        diataxis_case(WRITING_REL, "In a project that does not use Diátaxis, and in sections a change does not touch,",
                      "Always"), "not limited to a project that does not use Diátaxis"),
    "docs-writer.md without the key": (
        diataxis_case(DOCS_WRITER_REL, DIATAXIS_KEY, "the setting"), f"{DOCS_WRITER_REL}: does not name"),
    "docs-writer.md without the pack section": (
        diataxis_case(DOCS_WRITER_REL, "`conclave:writing-docs`", "your judgement"),
        "points to `conclave:writing-docs`"),
    "docs-writer.md without the link report": (
        diataxis_case(DOCS_WRITER_REL, "under `gaps`", "nowhere"), "lists unfixable links under `gaps`"),
    "docs-writer.md restating a directory": (
        diataxis_case(DOCS_WRITER_REL, "list links", "put guides in `how-to/`; list links"),
        f"{DOCS_WRITER_REL}: names `how-to/`"),
    "lead.md without the key": (diataxis_case(LEAD_REL, DIATAXIS_KEY, "the setting"), f"{LEAD_REL}: does not name"),
    "lead.md without the question": (
        diataxis_case(LEAD_REL, "ask with AskUserQuestion", "set it to true"),
        "asks the question with AskUserQuestion"),
    "lead.md asking again when the key is present": (
        diataxis_case(LEAD_REL, " Never ask when the key is present.", ""), "no longer says it never asks again"),
    "lead.md without the profile in lead_files": (
        diataxis_case(LEAD_REL, " Name the profile in `exec.lead_files` while `git diff <profile.base>` changes "
                                "nothing but lines you wrote; propose committing an untracked profile.", ""),
        "no longer names the profile"),
    # Without a content condition every profile edit, a subagent's included, passes the scope gate.
    "lead.md naming the profile in lead_files whatever its diff holds": (
        diataxis_case(LEAD_REL, "changes nothing but lines you wrote", "shows a change"),
        "whatever its diff holds"),
    "lead.md without the untracked profile": (
        diataxis_case(LEAD_REL, "; propose committing an untracked profile.", "."), "an untracked profile"),
    # The scope gate compares with profile.base, commits included: the answer an earlier task on the
    # branch committed must stay allowed, or the next task sends it to a dev to revert.
    "lead.md keeping the profile in lead_files apart from the base diff": (
        diataxis_case(LEAD_REL, "<profile.base>", "<HEAD>"), "while it differs from `profile.base`"),
    "lead.md keeping the profile in lead_files for the asking task only": (
        diataxis_case(LEAD_REL, "lines you wrote;", "lines you wrote, of this task;"),
        "limits `exec.lead_files` to the task that asked"),
    "lead.md asking with an empty docs.paths": (
        diataxis_case(LEAD_REL, "a non-empty `docs.paths`", "`docs.paths`"), "limited to a non-empty `docs.paths`"),
    "lead.md without the docs/ fallback": (
        diataxis_case(LEAD_REL, f", add {DIATAXIS_FALLBACK}", ""), f"no longer adds {DIATAXIS_FALLBACK} to"),
    "lead.md adding docs/ beside a bare directory entry": (
        diataxis_case(LEAD_REL, DIRECTORY_ENTRY, "no entry is a directory"),
        "only when no entry of `docs.paths` ends with `/`"),
    "lead.md restating a directory": (
        diataxis_case(LEAD_REL, "ask with", "ask, naming `reference/`, with"), f"{LEAD_REL}: names `reference/`"),
    "init without the question": (
        diataxis_case(INIT_REL, "Ask with AskUserQuestion", "Set it"), f"{INIT_REL}: does not ask"),
    "init without the open question": (
        diataxis_case(INIT_REL, "is still open", "is answered"), f"{INIT_REL}: does not report"),
    "init without the docs/ fallback": (
        diataxis_case(INIT_REL, DIATAXIS_ADD, "write it"),
        f"{INIT_REL}: no longer adds {DIATAXIS_FALLBACK} to"),
    "init adding docs/ beside a bare directory entry": (
        diataxis_case(INIT_REL, DIRECTORY_ENTRY, "no entry is a directory"),
        f"{INIT_REL}: no longer adds {DIATAXIS_FALLBACK} only when"),
    "init asking again on --force": (
        diataxis_case(INIT_REL, "carry the old value over", "ask again"), "over on `--force`"),
}

errors_before_diataxis = len(errors)
if diataxis_problems(GOOD_DIATAXIS):
    fail(f"diataxis check rejects valid files: {diataxis_problems(GOOD_DIATAXIS)}")
for case, (texts, expected) in BAD_DIATAXIS.items():
    got = diataxis_problems(texts)
    if len(got) != 1 or expected not in got[0]:
        fail(f"diataxis check on {case}: expected one problem containing {expected!r}, got {got}")
for problem in diataxis_problems({rel: (PLUGIN / rel).read_text() for rel in DIATAXIS_FILES}):
    fail(problem)
if len(errors) == errors_before_diataxis:
    ok(f"docs.diataxis is a boolean without a default, the pack has its Diátaxis section, the docs-writer, the lead "
       f"and init name the key without restating the rules ({len(BAD_DIATAXIS)} bad variants rejected)")


# The schema is what /conclave:init validates a profile against: an answered question (`true` or
# `false`) must validate, an answer of any other type must not, and an unanswered one (the template)
# already validates above.
errors_before_diataxis_schema = len(errors)
try:
    import jsonschema

    for answer in (True, False):
        profile = json.loads(json.dumps(template))
        profile.setdefault("docs", {})["diataxis"] = answer
        try:
            jsonschema.validate(profile, schema)
        except jsonschema.ValidationError as e:
            fail(f"{SCHEMA_REL}: a profile answering `docs.diataxis: {json.dumps(answer)}` does not validate: "
                 f"{e.message}")
    for answer in ("yes", "true", 1, None, ["docs/"]):
        profile = json.loads(json.dumps(template))
        profile.setdefault("docs", {})["diataxis"] = answer
        try:
            jsonschema.validate(profile, schema)
        except jsonschema.ValidationError:
            continue
        fail(f"{SCHEMA_REL}: a profile with `docs.diataxis: {json.dumps(answer)}` validates; only a boolean answers "
             "the question")
except ImportError:
    pass  # reported once above
if len(errors) == errors_before_diataxis_schema:
    ok("a profile validates with `docs.diataxis` true or false and is rejected with any other type")


# The rest of what the acceptance criteria ask of the Diátaxis wording, past the guard above: the
# pack gives each kind what its reader needs, what it contains and what it leaves out, says how to
# tell the kinds apart, creates a missing directory with an index file, leaves a pointer where a
# section moved from, moves nothing else, fixes links inside `docs.paths` and lists the others with
# file and line, and makes misfiled text an audit finding. The docs-writer keeps "match the voice
# and density" for a project without Diátaxis, says its Diátaxis section does not apply when the
# key is `false` or absent, carries the link rule and the audit finding, and moves nothing else. The
# lead and init offer yes as the recommended answer with each option's consequence; the lead asks at
# T1 or above and says what it wrote. Neither agent restates a rule that only the pack states.
REACH_FILES = [WRITING_REL, DOCS_WRITER_REL, LEAD_REL, INIT_REL]
REACH_PACK = [
    ("| Tutorial |", "does not describe the tutorial kind"),
    ("| How-to guide |", "does not describe the how-to guide kind"),
    ("| Reference |", "does not describe the reference kind"),
    ("| Explanation |", "does not describe the explanation kind"),
    ("The reader needs", "does not say what the reader of each kind needs"),
    ("The document contains", "does not say what each kind contains"),
    ("It leaves out", "does not say what each kind leaves out"),
    ("learning or working", "does not say how to tell the kinds apart (learning or working)"),
    ("to do something or to know something", "does not say how to tell the kinds apart (do or know)"),
    ("index file", "does not create a missing directory with an index file"),
    ("points to the new place", "does not leave a line pointing to a moved section's new place"),
    ("Move nothing else", "does not forbid moving anything else"),
    ("never in one pass", "does not forbid reorganising the documentation in one pass"),
    ("inside `docs.paths`", "does not update the links to moved text inside `docs.paths`"),
    ("with file and line", "does not list the links outside `docs.paths` with file and line"),
    ("directory of the wrong kind", "does not make text in the directory of the wrong kind an audit finding"),
]
REACH_WRITER = [
    ("`false` or absent", "does not say its Diátaxis instructions do not apply when the key is `false` or absent"),
    ("inside `docs.paths`", "does not update the links to moved text inside `docs.paths`"),
    ("with file and line", "does not list the links it may not fix with file and line"),
    ("never anything else", "does not forbid moving anything the pack does not allow"),
]
WRITER_VOICE = "Match the voice and density of the surrounding text."
REACH_ASK = [
    ("recommended", "does not recommend an answer"),
    ("yes (", "does not give the consequence of yes"),
    ("no (", "does not give the consequence of no"),
]
REACH_LEAD = [
    ("T1 or above", "is not limited to a task at T1 or above"),
    ("Say in one line what you wrote", "does not tell the user what it wrote into the profile"),
]
REACH_INIT = [("`true` or `false`", "does not write the answer as `true` or `false`")]
# Rules only the pack states: an agent that carries one has restated the framework.
PACK_ONLY = ["deepest heading", "entry-point sections", "index file", "Moved to [", "learning or working",
             "It leaves out"]


def diataxis_reach_problems(texts):
    """Every way the files in REACH_FILES (relative path -> text) drop a behaviour the Diátaxis
    acceptance criteria name, one message each, naming the file."""
    problems = []
    pack = section([line.rstrip() for line in texts[WRITING_REL].splitlines()], DIATAXIS_HEADING)
    if pack is None:
        problems.append(f"{WRITING_REL}: no `{DIATAXIS_HEADING}` section")
    else:
        pack_text = " ".join(line.strip() for line in pack)
        for needle, why in REACH_PACK:
            if needle not in pack_text:
                problems.append(f"{WRITING_REL}: the `{DIATAXIS_HEADING}` section {why} (missing {needle!r})")

    writer = texts[DOCS_WRITER_REL]
    writer_lines = [line.rstrip() for line in writer.splitlines()]
    how = section(writer_lines, "## How you write")
    if how is None or WRITER_VOICE not in " ".join(how):
        problems.append(f"{DOCS_WRITER_REL}: \"How you write\" no longer says {WRITER_VOICE!r}")
    writer_rule = block_with(writer, DIATAXIS_KEY, "`conclave:writing-docs`")
    if writer_rule is None:
        problems.append(f"{DOCS_WRITER_REL}: no paragraph that names {DIATAXIS_KEY} and points to "
                        "`conclave:writing-docs`")
    else:
        for needle, why in REACH_WRITER:
            if needle not in writer_rule:
                problems.append(f"{DOCS_WRITER_REL}: the Diátaxis paragraph {why} (missing {needle!r})")
    audit = section(writer_lines, "## As auditor")
    audit_text = " ".join(audit or [])
    if DIATAXIS_KEY not in audit_text or "wrong kind" not in audit_text:
        problems.append(f"{DOCS_WRITER_REL}: \"As auditor\" does not make text in the directory of the wrong kind a "
                        f"finding when {DIATAXIS_KEY} is `true`")

    for rel, extra in ((LEAD_REL, REACH_LEAD), (INIT_REL, REACH_INIT)):
        ask = block_with(texts[rel], DIATAXIS_KEY, "AskUserQuestion")
        if ask is None:
            problems.append(f"{rel}: no paragraph that names {DIATAXIS_KEY} and asks with AskUserQuestion")
            continue
        for needle, why in REACH_ASK + extra:
            if needle not in ask:
                problems.append(f"{rel}: the Diátaxis question {why} (missing {needle!r})")

    for rel in (DOCS_WRITER_REL, LEAD_REL):
        restated = [p for p in PACK_ONLY if p in texts[rel]]
        if restated:
            problems.append(f"{rel}: states {', '.join(repr(p) for p in restated)}, a rule of the pack's "
                            f"`{DIATAXIS_HEADING}` section")
    return problems


GOOD_REACH = {
    WRITING_REL: (
        f"{DIATAXIS_HEADING}\n"
        "| Kind | The reader needs | The document contains | It leaves out | Directory |\n"
        "| Tutorial | x |\n| How-to guide | x |\n| Reference | x |\n| Explanation | x |\n"
        "Ask: is the reader learning or working, and do they need\n"
        "to do something or to know something?\n"
        "Move text as tasks touch it, never in one pass.\n"
        "2. Create a missing directory with a short index file.\n"
        "3. Keep one line that points to the new place.\n"
        "4. Move nothing else.\n"
        "5. Update the links inside `docs.paths`; list the others under `gaps` with file and line.\n"
        "In audit mode, text in the directory of the wrong kind is a finding.\n"
        "## Mermaid patterns\n"),
    DOCS_WRITER_REL: (
        "## How you write\n\n"
        f"{WRITER_VOICE} Name endpoints.\n\n"
        "## Where the text goes\n\n"
        f"When {DIATAXIS_KEY} is `true`, follow the \"Diátaxis\" section of `conclave:writing-docs`, never\n"
        "anything else. Update links inside `docs.paths`; list the others under `gaps` with file and line.\n"
        f"When {DIATAXIS_KEY} is `false` or absent, this section does not apply.\n\n"
        "## As auditor\n\n"
        f"When {DIATAXIS_KEY} is `true`, text in the directory of the wrong kind is a finding.\n\n"
        "## What you return\n"),
    LEAD_REL: (
        f"4. When the profile has no {DIATAXIS_KEY} and the task is at T1 or above, ask with AskUserQuestion.\n"
        "   Options, recommended first: yes (four directories) or no (existing structure). Say in one line\n"
        "   what you wrote.\n"),
    INIT_REL: (
        f"Ask with AskUserQuestion, recommended first: yes (four directories) or no (existing structure).\n"
        f"Write {DIATAXIS_KEY}, `true` or `false`.\n"),
}


def reach_case(rel, old, new):
    text = GOOD_REACH[rel]
    assert old in text, (rel, old)
    return {**GOOD_REACH, rel: text.replace(old, new, 1)}


BAD_REACH = {
    "the pack without the tutorial kind": (
        reach_case(WRITING_REL, "| Tutorial |", "| Lesson |"), "the tutorial kind"),
    "the pack without the explanation kind": (
        reach_case(WRITING_REL, "| Explanation |", "| Background |"), "the explanation kind"),
    "the pack without what the reader needs": (
        reach_case(WRITING_REL, "The reader needs", "Audience"), "what the reader of each kind needs"),
    "the pack without what each kind contains": (
        reach_case(WRITING_REL, "The document contains", "Content"), "what each kind contains"),
    "the pack without what each kind leaves out": (
        reach_case(WRITING_REL, "It leaves out", "Notes"), "what each kind leaves out"),
    "the pack without the learning-or-working test": (
        reach_case(WRITING_REL, "learning or working", "new"), "(learning or working)"),
    "the pack without the do-or-know test": (
        reach_case(WRITING_REL, "to do something or to know something", "help"), "(do or know)"),
    "the pack creating a directory without an index": (
        reach_case(WRITING_REL, "with a short index file", "as needed"), "with an index file"),
    "the pack moving a section without a pointer": (
        reach_case(WRITING_REL, "Keep one line that points to the new place.", "Delete the old text."),
        "pointing to a moved section's new place"),
    "the pack moving more than the edit": (
        reach_case(WRITING_REL, "4. Move nothing else.\n", "4. Move neighbouring sections too.\n"),
        "forbid moving anything else"),
    "the pack reorganising in one pass": (
        reach_case(WRITING_REL, "as tasks touch it, never in one pass", "all at once"), "in one pass"),
    "the pack leaving links inside docs.paths broken": (
        reach_case(WRITING_REL, "Update the links inside `docs.paths`; list", "List"), "inside `docs.paths`"),
    "the pack listing outside links without file and line": (
        reach_case(WRITING_REL, " with file and line.", "."), "with file and line"),
    "the pack without the audit finding": (
        reach_case(WRITING_REL, "In audit mode, text in the directory of the wrong kind is a finding.\n", ""),
        "an audit finding"),
    "docs-writer.md without its voice rule": (
        reach_case(DOCS_WRITER_REL, WRITER_VOICE, "Write freely."), "no longer says"),
    "docs-writer.md applying Diátaxis when the key is false": (
        reach_case(DOCS_WRITER_REL, f"When {DIATAXIS_KEY} is `false` or absent, this section does not apply.\n", ""),
        "`false` or absent"),
    "docs-writer.md leaving links inside docs.paths broken": (
        reach_case(DOCS_WRITER_REL, "Update links inside `docs.paths`; list", "List"), "inside `docs.paths`"),
    "docs-writer.md listing links without file and line": (
        reach_case(DOCS_WRITER_REL, " with file and line.", "."), "with file and line"),
    "docs-writer.md moving more than the pack allows": (
        reach_case(DOCS_WRITER_REL, ", never\nanything else.", "."), "forbid moving anything"),
    "docs-writer.md auditing without the wrong-kind finding": (
        reach_case(DOCS_WRITER_REL, f"When {DIATAXIS_KEY} is `true`, text in the directory of the wrong kind is a "
                                    "finding.\n\n", ""), "\"As auditor\" does not make"),
    "lead.md without a recommended answer": (
        reach_case(LEAD_REL, "recommended first", "in any order"), f"{LEAD_REL}: the Diátaxis question does not "
                                                                   "recommend"),
    "lead.md without the consequence of no": (
        reach_case(LEAD_REL, "no (existing structure)", "no"), f"{LEAD_REL}: the Diátaxis question does not give "
                                                                "the consequence of no"),
    "lead.md asking at T0": (
        reach_case(LEAD_REL, "the task is at T1 or above", "any task"), "T1 or above"),
    "lead.md writing the profile silently": (
        reach_case(LEAD_REL, " Say in one line\n   what you wrote.", ""), "what it wrote into the profile"),
    "lead.md restating a pack rule": (
        reach_case(LEAD_REL, "(four directories)", "(four directories, each with an index file)"),
        f"{LEAD_REL}: states 'index file'"),
    "docs-writer.md restating a pack rule": (
        reach_case(DOCS_WRITER_REL, "Name endpoints.", "Move from the deepest heading."),
        f"{DOCS_WRITER_REL}: states 'deepest heading'"),
    "init without a recommended answer": (
        reach_case(INIT_REL, "recommended first", "in any order"), f"{INIT_REL}: the Diátaxis question does not "
                                                                   "recommend"),
    "init without the consequence of yes": (
        reach_case(INIT_REL, "yes (four directories)", "yes"), f"{INIT_REL}: the Diátaxis question does not give "
                                                                 "the consequence of yes"),
    "init writing something other than a boolean": (
        reach_case(INIT_REL, "`true` or `false`", "\"yes\" or \"no\""), "as `true` or `false`"),
}

errors_before_reach = len(errors)
if diataxis_reach_problems(GOOD_REACH):
    fail(f"diataxis reach check rejects valid files: {diataxis_reach_problems(GOOD_REACH)}")
for case, (texts, expected) in BAD_REACH.items():
    got = diataxis_reach_problems(texts)
    if len(got) != 1 or expected not in got[0]:
        fail(f"diataxis reach check on {case}: expected one problem containing {expected!r}, got {got}")
for problem in diataxis_reach_problems({rel: (PLUGIN / rel).read_text() for rel in REACH_FILES}):
    fail(problem)
if len(errors) == errors_before_reach:
    ok(f"the Diátaxis pack, docs-writer, lead and init carry every behaviour the acceptance names "
       f"({len(BAD_REACH)} bad variants rejected)")


# The docs-writer checks the links of what it wrote with the plugin's own command, called by its
# bare name: the plugin's bin directory is on the agent's PATH, so the script must ship executable
# (on disk and in git's index, where a clone takes its mode from), or the name is not found. Nothing
# executes the prompt, so each behaviour the acceptance names is guarded by its wording, inside the
# docs-writer's `## Checking links` section only, and the agent must keep the Bash tool that runs it.
LINK_CHECK_REL = "bin/docs-link-check.py"
LINK_CHECK_NAME = "docs-link-check.py"
LINK_CHECK_HEADING = "## Checking links"
LINK_CHECK_AFTER = "## Where the text goes"
LINK_CHECK_RULES = [
    (f"`{LINK_CHECK_NAME}`", "does not name the command"),
    ("After writing or moving documentation", "does not run the command after writing or moving documentation"),
    ("before you return", "does not run the command before it returns"),
    ("from the repository root", "does not run the command from the repository root"),
    ("created, edited, moved or deleted in this task",
     "does not run the command on every documentation file it created, edited, moved or deleted"),
    ("edited only to update a link", "does not pass a file it edited only to update a link"),
    ("the old path of a file you moved or deleted", "does not pass the old path of a file it moved or deleted"),
    ("the links in those files", "does not say the command reports the links in the files given"),
    ("the links to those files", "does not say the command reports the links to the files given"),
    ("Repair every reported link that sits in a file under `docs.paths`",
     "does not repair the reported links in files under `docs.paths`"),
    ("run the command again", "does not run the command again after a repair"),
    ("in a file you may not edit", "does not list under `gaps` a link in a file it may not edit"),
    ("cannot repair", "does not list under `gaps` a link it cannot repair"),
    ("under `gaps` with file, line and target", "does not list a link it leaves under `gaps` with file, line and target"),
    ("do not rewrite text to silence", "no longer forbids rewriting text to silence the check"),
    ("takes files only", "no longer keeps the command to files"),
    ("the old and the new path", "does not pass the old and the new path of what it moved under Diátaxis"),
    ("In audit mode, run it", "does not run the command in audit mode"),
    ("report each line it prints as a correction", "does not report a broken link as a correction in audit mode"),
    ("When the command is not found, say so under `gaps`", "does not say what to do when the command is not found"),
    ("check by hand", "does not check the links by hand when the command is not found"),
    # A directory argument is misuse, and the old path of a moved directory names no file the
    # command can match, so a moved or deleted directory is passed as the files it held.
    ("passed as every file it held", "does not pass a moved or deleted directory as the files it held"),
    ("each by its old path and its new path", "does not pass each file of a moved directory by its old and new path"),
    ("never as the directory itself", "does not forbid passing a directory"),
    # Misuse prints usage on stderr and nothing on stdout, which reads as a clean run unless the
    # agent is told what each exit code means.
    ("Exit code 0 means every link resolves", "does not say that exit code 0 is a pass"),
    ("exit code 1 means each printed line needs handling", "does not say that exit code 1 means handling each line"),
    ("Any other exit code", "does not say what any other exit code means"),
    ("is not a pass", "does not say that a failed run is not a pass"),
    ("fix the arguments and run it again", "does not fix its arguments and run again after a failed run"),
    ("handle it as a command that cannot be found", "does not fall back when the command keeps failing"),
    # Exit code 3 prints real broken links and names an unreadable file on stderr; read as "any
    # other exit code", both would be dropped for a check by hand.
    ("Exit code 3 means a file could not be read", "does not say what exit code 3 means"),
    ("handle each printed line as for exit code 1", "does not handle the lines printed with exit code 3"),
    ("each file a `cannot read` line on stderr names under `gaps`",
     "does not list under `gaps` a file the command could not read"),
    ("do not count the run as a pass", "does not say that a run with exit code 3 is not a pass"),
    ("each file a `cannot read` line on stderr names as a correction",
     "does not have the auditor report a file the command could not read as a correction"),
    # These two kinds are not fixed by correcting a path, and the tempting fix is outside `docs.paths`.
    ("`ignored by git` or `outside the repository`", "does not say how to repair a link to an ignored or outside target"),
    ("pointing it at a tracked file that carries the same content",
     "does not repair an ignored or outside target by pointing at a tracked file"),
    ("never change ignore rules", "no longer forbids changing ignore rules to silence an ignored target"),
    # The auditor returns `corrections` only: each printed line maps onto one, and its fallback
    # cannot be `gaps`.
    ("`file` is the linking file", "does not map a printed line onto a correction's `file`"),
    ("`quoted` the link as written with its line", "does not map a printed line onto a correction's `quoted`"),
    ("`true_statement` the target that exists when the diff shows it was renamed or moved",
     "does not map a printed line onto a correction's `true_statement`"),
    ("`evidence` the printed line", "does not map a printed line onto a correction's `evidence`"),
    ("not found or keeps failing in audit mode", "does not say what the auditor does when the command is not found or fails"),
    ("look up by hand", "does not have the auditor check the links by hand without the command"),
    ("report each broken one as a correction", "does not have the auditor report a link it checked by hand as a correction"),
]
# A path to the command ties the prompt to one layout of the plugin; the contract calls it by name.
LINK_CHECK_FORBIDDEN = [(f"/{LINK_CHECK_NAME}", "calls the command by a path instead of its bare name")]


def link_check_script_problems(on_disk, executable, git_mode):
    """Every way the link check script fails to ship runnable; git_mode is its index mode, None
    while it is untracked."""
    rel = f"plugins/conclave/{LINK_CHECK_REL}"
    if not on_disk:
        return [f"{rel}: missing; the docs-writer runs it by name"]
    problems = []
    if not executable:
        problems.append(f"{rel}: not executable on disk, so the docs-writer cannot run it by name")
    if git_mode is not None and git_mode != "100755":
        problems.append(f"{rel}: tracked with mode {git_mode}, not 100755, so a clone cannot run it by name")
    return problems


def link_check_writer_problems(text):
    """Every way docs-writer.md drops a behaviour of the link check, one message each, naming the file."""
    problems = []
    tools = anchored_line(text, "tools:")
    if tools is None or "Bash" not in [t.strip() for t in tools.removeprefix("tools:").split(",")]:
        problems.append(f"{DOCS_WRITER_REL}: the `tools` line does not grant Bash, which runs {LINK_CHECK_NAME}")
    lines = [line.rstrip() for line in text.splitlines()]
    checking = section(lines, LINK_CHECK_HEADING)
    if checking is None:
        problems.append(f"{DOCS_WRITER_REL}: no `{LINK_CHECK_HEADING}` section")
        return problems
    if LINK_CHECK_AFTER not in lines or lines.index(LINK_CHECK_AFTER) > lines.index(LINK_CHECK_HEADING):
        problems.append(f"{DOCS_WRITER_REL}: `{LINK_CHECK_HEADING}` does not come after `{LINK_CHECK_AFTER}`")
    body = " ".join(line.strip() for line in checking)
    for needle, why in LINK_CHECK_RULES:
        if needle not in body:
            problems.append(f"{DOCS_WRITER_REL}: `{LINK_CHECK_HEADING}` {why} (missing {needle!r})")
    for needle, why in LINK_CHECK_FORBIDDEN:
        if needle in body:
            problems.append(f"{DOCS_WRITER_REL}: `{LINK_CHECK_HEADING}` {why} (found {needle!r})")
    return problems


GOOD_LINK_CHECK_WRITER = (
    "---\nname: docs-writer\ntools: Read, Edit, Bash, Skill\n---\n"
    f"{LINK_CHECK_AFTER}\n\nPut the text where it belongs.\n\n"
    f"{LINK_CHECK_HEADING}\n\n"
    f"After writing or moving documentation, and before you return, run `{LINK_CHECK_NAME}` from the repository root "
    "with every file you created, edited, moved or deleted in this task: a file you edited only to update a link, "
    "and the old path of a file you moved or deleted. A directory is passed as every file it held, each by its old "
    "path and its new path, never as the directory itself. It lists the links in those files and the links to those "
    "files. Exit code 0 means every link resolves, exit code 1 means each printed line needs handling. Exit code 3 "
    "means a file could not be read: handle each printed line as for exit code 1, list each file a `cannot read` "
    "line on stderr names under `gaps`, and do not count the run as a pass. Any other "
    "exit code is not a pass: fix the arguments and run it again, then handle it as a command that cannot be found. "
    "Repair every reported link that sits in a file under `docs.paths`, then run the command again. A link reported "
    "as `ignored by git` or `outside the repository` is repaired by pointing it at a tracked file that carries the "
    "same content; never change ignore rules. A link in a file you may not edit, and one you cannot repair, goes "
    "under `gaps` with file, line and target; do not rewrite text to silence the check. It takes files only. Under "
    "Diátaxis pass the old and the new path. When the command is not found, say so under `gaps` and check by hand.\n\n"
    "In audit mode, run it and report each line it prints as a correction: `file` is the linking file, `quoted` the "
    "link as written with its line, `true_statement` the target that exists when the diff shows it was renamed or "
    "moved, `evidence` the printed line. On exit code 3, also report each file a `cannot read` line on stderr "
    "names as a correction. When the command is not found or keeps failing in audit mode, look up by "
    "hand and report each broken one as a correction.\n\n"
    "## As auditor\n\nAudit the docs.\n")


def link_writer_case(old, new):
    """GOOD_LINK_CHECK_WRITER with its one occurrence of old replaced by new."""
    assert GOOD_LINK_CHECK_WRITER.count(old) == 1, old
    return GOOD_LINK_CHECK_WRITER.replace(old, new)


BAD_LINK_CHECK_WRITER = {f"docs-writer.md without {needle!r}": (link_writer_case(needle, ""), f"(missing {needle!r})")
                         for needle, _ in LINK_CHECK_RULES}
BAD_LINK_CHECK_WRITER.update({
    "docs-writer.md without the section": (
        link_writer_case(LINK_CHECK_HEADING, "## Links"), f"no `{LINK_CHECK_HEADING}` section"),
    "docs-writer.md with the section before Where the text goes": (
        link_writer_case(LINK_CHECK_AFTER, "## Placement").replace("## As auditor", LINK_CHECK_AFTER, 1),
        "does not come after"),
    "docs-writer.md calling the command by a path": (
        link_writer_case("In audit mode, run it", f"In audit mode, run it as `${{CLAUDE_PLUGIN_ROOT}}/bin/{LINK_CHECK_NAME}`"),
        "by a path instead of its bare name"),
    "docs-writer.md without Bash": (
        link_writer_case("tools: Read, Edit, Bash, Skill", "tools: Read, Edit, Skill"), "does not grant Bash"),
    # A rule that survives only outside the section does not count.
    "docs-writer.md with the fallback moved to As auditor": (
        link_writer_case("say so under `gaps` and check by hand.", "say so under `gaps`.").replace(
            "Audit the docs.", "Check by hand: check by hand."),
        "(missing 'check by hand')"),
})
BAD_LINK_CHECK_SCRIPT = {
    "the script missing": ((False, False, None), "missing"),
    "the script not executable on disk": ((True, False, None), "not executable on disk"),
    "the script tracked without its executable bit": ((True, True, "100644"), "tracked with mode 100644"),
}

errors_before_link_check = len(errors)
for args in [(True, True, None), (True, True, "100755")]:
    if link_check_script_problems(*args):
        fail(f"link check script check rejects a runnable script {args}: {link_check_script_problems(*args)}")
if link_check_writer_problems(GOOD_LINK_CHECK_WRITER):
    fail(f"link check writer check rejects a valid docs-writer.md: {link_check_writer_problems(GOOD_LINK_CHECK_WRITER)}")
for case, (args, expected) in BAD_LINK_CHECK_SCRIPT.items():
    got = link_check_script_problems(*args)
    if len(got) != 1 or expected not in got[0] or not got[0].startswith(f"plugins/conclave/{LINK_CHECK_REL}:"):
        fail(f"link check script check on {case}: expected one problem containing {expected!r}, got {got}")
for case, (text, expected) in BAD_LINK_CHECK_WRITER.items():
    got = link_check_writer_problems(text)
    if len(got) != 1 or expected not in got[0] or not got[0].startswith(f"{DOCS_WRITER_REL}:"):
        fail(f"link check writer check on {case}: expected one problem containing {expected!r}, got {got}")
link_script = PLUGIN / LINK_CHECK_REL
index_entry = subprocess.run(["git", "ls-files", "--stage", "--", str(link_script.relative_to(ROOT))],
                             cwd=ROOT, capture_output=True, text=True).stdout.split()
for problem in (link_check_script_problems(link_script.is_file(), os.access(link_script, os.X_OK),
                                           index_entry[0] if index_entry else None)
                + link_check_writer_problems((PLUGIN / DOCS_WRITER_REL).read_text())):
    fail(problem)
if len(errors) == errors_before_link_check:
    ok(f"{LINK_CHECK_NAME} ships executable and the docs-writer runs it as the acceptance names "
       f"({len(BAD_LINK_CHECK_SCRIPT) + len(BAD_LINK_CHECK_WRITER)} bad variants rejected)")


# The lead's standing rules are stated once, in a numbered `## Rules` section near the top of
# lead.md, which is the authority; the procedure sections say how to apply them. The titles and
# their order are fixed (the first four always hold, the next seven follow the order in which a
# task meets them, the last is about the lead's own work), the two passages that used to state
# rules elsewhere stay gone, and each rule keeps what the acceptance criteria name. The procedure
# sections that close a gap carry it too: the T2 checkpoint stop prints a recommendation with each
# Unknown, the preflight proposes the branch from `profile.base` and covers another task's branch,
# the approval gate gives the mode advice, and the Commit proposal stages files by name and asks
# about the push in a paragraph of its own, after the commit question, naming no hosting service.
# The README mirrors the list in a table for the user; its first column must hold the same titles
# in the same order. Nothing executes these prompts, so the wording is guarded.
README_REL = "README.md"
PLAN_TEMPLATE_REL = "templates/plan.md"
RULES_HEADING = "## Rules"
RULES_BEFORE = "## Before anything"
RULE_TITLES = ["Plan first", "Functional over technical", "The user's word", "Guardrails", "Small slices",
               "Tier before tokens", "Branch", "Unknowns with a recommendation", "After approval", "Commits",
               "Push and pull request", "Your own work"]
RULE_ITEM = re.compile(r"^(\d+)\. \*\*(.+?)\.\*\* (.*)$")
RETIRED_RULE_PASSAGES = ["Two rules sit above everything else"]
# What each rule must still say, searched in its text after the bold title (A2 to A10).
RULE_NEEDLES = {
    "Plan first": ["approves the plan document", "at any tier above T0", "at any pace"],
    "Functional over technical": ["The functional spec is the authority", "traces to no goal or acceptance criterion",
                                  "candidate for a later task", "do not build it"],
    "The user's word": ["only these", "confirming the Analysis", "approving the plan", "each decision",
                        "the go after a stage at pace `step`", "creating a branch", "creating the commits",
                        "pushing and opening the pull request",
                        # no rebase here: `no-destruction` forbids it, whatever the user answers
                        "a merge, a revert, a cherry-pick and any publication", "most raise none",
                        "a prompt a guardrail raises", "`commit-approval`", "`pii`",
                        "every question a section below puts to the user", "`user-decides`"],
    "Guardrails": ["`secrets`", "`confidentiality`", "`user-publishes`", "`workspace`", "`no-destruction`", "`guardrails-hold`",
                   "tell the user what was blocked and why", "`CONCLAVE_ALLOW`", "rewriting history", "exact commands",
                   "secret or personal value left as a placeholder"],
    "Small slices": ["several independent changes", "separate tasks", "one at a time"],
    "Tier before tokens": ["before spending", "after each stage", "more than half"],
    "Branch": ["`profile.base`", "another task", "the default branch", "user's yes",
               "branch from the current commit or to stay", "follow the answer", "before the first edit at every tier",
               "a dirty tree is settled before any switch"],
    "Unknowns with a recommendation": ["analysis checkpoint", "what would settle it", "recommendation"],
    "After approval": ["approval gate", "accepts edits without asking", "still wait for their word",
                       "a shell command can still raise a permission prompt", "switch back",
                       "stay the user's to change", "`guardrails-hold`"],
    "Commits": ["`user-publishes`", "propose it and run it once the user agrees", "`commit-approval`", "by name",
                "never the whole tree", "`subagent-no-git`"],
    "Push and pull request": ["`user-publishes`", "`commit-approval`", "`protect-history`", "After the last commit", "separate question",
                              "push the branch and open the pull request"],
    "Your own work": ["No shortcuts", "the checklist the reviewers apply", "two or three sentences", "with the reason",
                      "fix it as part of the task"],
}
# The line above the first rule that says how to read their order.
READING_ORDER_NEEDLES = ["Rules 1 to 4", "rules 5 to 11", "rule 12",
                         "the article states it and the rule gives the procedure"]
# The procedure blocks that close a gap: (name, the start of the block in lead.md, what it must say).
# The branch starts at `profile.base`, a remote-tracking ref by default; without `--no-track` that
# ref becomes the new branch's upstream and a plain push aims at the default branch. The push then
# sets the upstream itself.
PUSH_PARAGRAPH = "After the last commit"
PREFLIGHT_BRANCH = "- **Branch.**"
PREFLIGHT_CLEAN_TREE = "- **Clean tree.**"
APPROVAL_GATE = "**The approval gate.**"
# The dirty tree is settled before the switch, or another task's uncommitted work follows onto the
# new branch; a branch belongs to another task by the Branch line of its plan document (a run JSON
# has no branch of its own); the user may keep stacked work on that branch; T0 and T1 settle the
# branch before their first edit too, and the commit proposal catches a proposal not made yet.
PROCEDURE_NEEDLES = [
    ("the T2 checkpoint stop", "- At T2, stop:", ["what would settle it", "recommendation"]),
    ("the test for another task's branch", "2. Read the task",
     ["belongs to another task", "`- **Branch:**` line of another task's plan document", "`plan_doc`",
      "`git log --oneline <profile.base>..HEAD`"]),
    ("the preflight's clean-tree bullet", PREFLIGHT_CLEAN_TREE,
     ["on the current branch", "before the *Branch* proposal", "before any switch"]),
    ("the preflight's branch bullet", PREFLIGHT_BRANCH,
     ["`profile.base`", "another task", "--no-track -c <prefix><short-topic> <profile.base>`",
      "after the *Clean tree* answer", "`git switch -c <prefix><short-topic>`", "staying on it"]),
    ("the T0 and T1 branch step", "4. Before the first edit",
     ["settle the branch", "another task's branch", "dirty tree first", "say which branch you stay on"]),
    ("the approval gate", APPROVAL_GATE, ["accepts edits without asking", "*The user's word*"]),
    ("the push paragraph of the Commit proposal", PUSH_PARAGRAPH,
     ["separate question", "`git push -u <remote> <branch>`", "no remote", "push alone",
      "switch the permission mode back"]),
]
COMMIT_NEEDLES = ["by name", "never `git add -A`",
                  "On the default branch or on another task's branch, make the proposal of the *Branch* rule first"]
COMMIT_QUESTION = "wait for the user to approve"
TEMPLATE_UNKNOWNS = "- <what is not known"
HOSTING_NAMES = ["github", "gitlab", "bitbucket", "gitea", "`gh`", "`gh ", "`glab", "merge request"]
# A sentence of a rule this long or longer that another rule repeats word for word is a rule stated twice.
REPEATED_SENTENCE_MIN = 25


def rule_items(lead_text):
    """The (number, title, body) of each numbered item in the first `## Rules` section of lead_text,
    with the lines that start an item but do not open with a bold title as (number, None, line)."""
    rules = section([line.rstrip() for line in lead_text.splitlines()], RULES_HEADING)
    items = []
    for block in blocks("\n".join(rules or [])):
        if not re.match(r"^\d+\. ", block):
            continue
        found = RULE_ITEM.match(block)
        items.append((int(found.group(1)), found.group(2), found.group(3)) if found
                     else (int(block.split(".", 1)[0]), None, block))
    return items


def rules_section_problems(lead_text):
    """Every way lead.md breaks the layout of its standing rules, one message each."""
    lines = [line.rstrip() for line in lead_text.splitlines()]
    problems = []
    count = lines.count(RULES_HEADING)
    if count == 0:
        return [f"{LEAD_REL}: no `{RULES_HEADING}` section"]
    if count > 1:
        problems.append(f"{LEAD_REL}: {count} `{RULES_HEADING}` sections; the standing rules are stated once")
    if RULES_BEFORE not in lines:
        problems.append(f"{LEAD_REL}: no `{RULES_BEFORE}` section to place `{RULES_HEADING}` before")
    elif lines.index(RULES_HEADING) > lines.index(RULES_BEFORE):
        problems.append(f"{LEAD_REL}: `{RULES_HEADING}` comes after `{RULES_BEFORE}`; the rules open the prompt")
    items = rule_items(lead_text)
    untitled = [number for number, title, _ in items if title is None]
    if untitled:
        problems.append(f"{LEAD_REL}: rule {', '.join(map(str, untitled))} does not open with a bold title "
                        "(`N. **Title.** text`)")
    numbers = [number for number, _, _ in items]
    if numbers != list(range(1, len(numbers) + 1)):
        problems.append(f"{LEAD_REL}: the rules are numbered {numbers}, not 1 to {len(numbers)}")
    titles = [title for _, title, _ in items if title is not None]
    missing = [t for t in RULE_TITLES if t not in titles]
    unexpected = [t for t in titles if t not in RULE_TITLES]
    repeated = sorted({t for t in titles if titles.count(t) > 1})
    if missing or unexpected or repeated:
        parts = [f"{label} {names}" for label, names in
                 (("missing", missing), ("unexpected", unexpected), ("repeated", repeated)) if names]
        problems.append(f"{LEAD_REL}: the `{RULES_HEADING}` titles differ from the expected {len(RULE_TITLES)}: "
                        f"{', '.join(parts)}")
    elif titles != RULE_TITLES:
        problems.append(f"{LEAD_REL}: the `{RULES_HEADING}` titles are out of order: {titles}, expected {RULE_TITLES}")
    for passage in RETIRED_RULE_PASSAGES:
        if passage in lead_text:
            problems.append(f"{LEAD_REL}: still says {passage!r}; the `{RULES_HEADING}` list states every rule")
    return problems


def rule_content_problems(texts):
    """Every needle of RULE_NEEDLES, READING_ORDER_NEEDLES, PROCEDURE_NEEDLES, COMMIT_NEEDLES and the
    template placeholder that the files (relative path -> text) no longer carry, a sentence two rules
    both say, every hosting service the rules or the procedure blocks this task changed name, and a
    push asked in the commit question, one message each."""
    lead_text = texts[LEAD_REL]
    problems = []
    bodies = {title: body for _, title, body in rule_items(lead_text) if title is not None}
    for title, needles in RULE_NEEDLES.items():
        if title not in bodies:
            continue
        for needle in needles:
            if needle not in bodies[title]:
                problems.append(f"{LEAD_REL}: the rule *{title}* no longer says {needle!r}")
    said_by = {}
    for title, body in bodies.items():
        for sentence in re.split(r"(?<=[.;:])\s+", body):
            sentence = sentence.strip()
            if len(sentence) < REPEATED_SENTENCE_MIN:
                continue
            first = said_by.setdefault(sentence, title)
            if first != title:
                problems.append(f"{LEAD_REL}: *{first}* and *{title}* both say {sentence!r}; state a rule once")

    rules = "\n".join(section([line.rstrip() for line in lead_text.splitlines()], RULES_HEADING) or [])
    reading = next((b for b in blocks(rules) if not re.match(r"^\d+\. ", b)), "")
    for needle in READING_ORDER_NEEDLES:
        if needle not in reading:
            problems.append(f"{LEAD_REL}: the line above the first rule no longer says {needle!r} "
                            "(how to read the order)")

    commit = LEAD_COMMIT.search(lead_text)
    commit_blocks = blocks(commit.group(1)) if commit else []
    lead_blocks = blocks(lead_text)
    for name, start, needles in PROCEDURE_NEEDLES:
        pool = commit_blocks if start == PUSH_PARAGRAPH else lead_blocks
        block = next((b for b in pool if b.startswith(start)), None)
        if block is None:
            why = (", so the push has no question of its own after the commit question"
                   if start == PUSH_PARAGRAPH else "")
            problems.append(f"{LEAD_REL}: no block starting {start!r} ({name}){why}")
            continue
        for needle in needles:
            if needle not in block:
                problems.append(f"{LEAD_REL}: {name} no longer says {needle!r}")
    starts = [next((i for i, b in enumerate(lead_blocks) if b.startswith(start)), None)
              for start in (PREFLIGHT_CLEAN_TREE, PREFLIGHT_BRANCH)]
    if None not in starts and starts[0] > starts[1]:
        problems.append(f"{LEAD_REL}: the preflight asks about the branch before the dirty tree; settle the tree "
                        "before any switch")
    if commit is None:
        problems.append(f"{LEAD_REL}: no `## Commit proposal` section")
    else:
        for needle in COMMIT_NEEDLES:
            if needle not in commit.group(1):
                problems.append(f"{LEAD_REL}: the Commit proposal no longer says {needle!r}")
        question = next((b for b in commit_blocks if COMMIT_QUESTION in b), None)
        if question is None:
            problems.append(f"{LEAD_REL}: the Commit proposal no longer says {COMMIT_QUESTION!r}")
        elif re.search(r"\bpush", question, re.I):
            problems.append(f"{LEAD_REL}: the Commit proposal asks about the push in the commit question; "
                            "the push is a separate question after the last commit")

    changed = [("the `## Rules` section", rules), ("the Commit proposal", commit.group(1) if commit else "")]
    changed += [(name, next((b for b in lead_blocks if b.startswith(start)), ""))
                for name, start, _ in PROCEDURE_NEEDLES if start in (PREFLIGHT_BRANCH, APPROVAL_GATE)]
    for where, text in changed:
        named = [n for n in HOSTING_NAMES if n in text.lower()]
        if named:
            problems.append(f"{LEAD_REL}: {where} names a hosting service or its tool ({', '.join(named)})")

    placeholder = anchored_line(texts[PLAN_TEMPLATE_REL], TEMPLATE_UNKNOWNS)
    if placeholder is None:
        problems.append(f"{PLAN_TEMPLATE_REL}: no Unknowns placeholder starting {TEMPLATE_UNKNOWNS!r}")
    elif "recommendation" not in placeholder:
        problems.append(f"{PLAN_TEMPLATE_REL}: the Unknowns placeholder no longer names the lead's 'recommendation'")
    return problems


def readme_rule_rows(readme_text):
    """The first cell of each data row of the table under `## Rules` in readme_text; None when the
    section or its table is missing."""
    rules = section([line.rstrip() for line in readme_text.splitlines()], RULES_HEADING)
    rows = [line for line in rules or [] if line.startswith("|")]
    separator = next((i for i, row in enumerate(rows) if re.fullmatch(r"\|[\s:|-]+\|", row)), None)
    if separator is None:
        return None
    return [row.split("|")[1].strip() for row in rows[separator + 1:]]


def rules_mirror_problems(lead_text, readme_text):
    """Every way the README's `## Rules` table differs from the titles of lead.md, one message each."""
    rows = readme_rule_rows(readme_text)
    if rows is None:
        return [f"{README_REL}: no table under `{RULES_HEADING}` to mirror the rules of {LEAD_REL}"]
    titles = [title for _, title, _ in rule_items(lead_text) if title is not None]
    problems = [f"{README_REL}: the `{RULES_HEADING}` table has no row for {t!r}, a rule of {LEAD_REL}"
                for t in titles if t not in rows]
    problems += [f"{README_REL}: the `{RULES_HEADING}` table has a row {r!r} that {LEAD_REL} lacks"
                 for r in rows if r not in titles]
    if not problems and rows != titles:
        problems.append(f"{README_REL}: the `{RULES_HEADING}` rows {rows} differ in order or count from the rules "
                        f"of {LEAD_REL} {titles}")
    return problems


GOOD_RULE_BODIES = {
    "Plan first": "Nothing is built before the user approves the plan document, at any tier above T0 and at any pace.",
    "Functional over technical": (
        "The functional spec is the authority. Whatever traces to no goal or acceptance criterion is logged as a "
        "candidate for a later task; do not build it."),
    "The user's word": (
        "Wait for the user's word on only these: confirming the Analysis, approving the plan, each decision, the go "
        "after a stage at pace `step`, creating a branch, creating the commits, pushing and opening the pull request, "
        "a merge, a revert, a cherry-pick and any publication (most raise none), and a prompt a guardrail "
        "raises (`commit-approval`, `pii`). A decision is every question a "
        "section below puts to the user. `user-decides` governs every answer."),
    "Guardrails": (
        "The hooks enforce `secrets`, `confidentiality`, `user-publishes`, `workspace` and `no-destruction`. On a denial "
        "`guardrails-hold` applies: tell the user what was blocked and why; the user sets `CONCLAVE_ALLOW`. When one "
        "blocks rewriting history, give the exact commands, any secret or personal value left as a placeholder."),
    "Small slices": "A request with several independent changes is proposed as separate tasks, run one at a time.",
    "Tier before tokens": "Say the tier before spending and the count after each stage; explain more than half over.",
    "Branch": (
        "Not on the default branch: propose one from `profile.base` on the user's yes. On another task's, offer to "
        "branch from the current commit or to stay, and follow the answer; before the first edit at every tier, and "
        "a dirty tree is settled before any switch."),
    "Unknowns with a recommendation": (
        "At the analysis checkpoint, each Unknown with what would settle it and your recommendation."),
    "After approval": (
        "At the approval gate, say the mode that accepts edits without asking and what will still wait for their "
        "word; say that a shell command can still raise a permission prompt; switch back at the end. The mode and "
        "the settings stay the user's to change (`guardrails-hold`)."),
    "Commits": (
        "`user-publishes` governs a commit: propose it and run it once the user agrees; `commit-approval` asks. "
        "Stage by name, never the whole tree. `subagent-no-git` blocks a subagent."),
    "Push and pull request": (
        "`user-publishes` governs a push: `commit-approval` asks and `protect-history` guards the default branch. "
        "After the last commit, a separate question: push the branch and open the pull request."),
    "Your own work": (
        "No shortcuts; the checklist the reviewers apply applies to you. Reports in two or three sentences, a "
        "wrong finding with the reason, and fix it as part of the task when the profile is wrong."),
}
GOOD_RULES_PIECES = {
    "opening": "You lead a team.\n\n",
    "rules": RULES_HEADING + "\n\nRules 1 to 4 always hold, rules 5 to 11 follow the task, rule 12 is yours. "
             "Where a rule cites an article, the article states it and the rule gives the procedure.\n\n",
    "before": (f"{RULES_BEFORE}\n\n1. Read the profile.\n2. Read the task. A branch belongs to another task when "
               "the `- **Branch:**` line of another task's plan document names it (via `plan_doc`) or by "
               "`git log --oneline <profile.base>..HEAD`.\n\n"),
    "preflight": ("## Preflight\n\n- **Clean tree.** Ask about a dirty tree, committing on the current branch, "
                  "before the *Branch* proposal, acting before any switch.\n"
                  "- **Branch.** Apply *Branch* after the *Clean tree* answer: from `profile.base`, also on another "
                  "task, propose `git switch --no-track -c <prefix><short-topic> <profile.base>`, or "
                  "`git switch -c <prefix><short-topic>` or staying on it.\n\n"),
    "solo": ("## T0 and T1\n\n4. Before the first edit, settle the branch: on another task's branch, the dirty tree "
             "first; else say which branch you stay on.\n\n"),
    "checkpoint": "## The plan document\n\n- At T2, stop: the Unknowns, each with what would settle it and your "
                  "recommendation.\n\n",
    "gate": "**The approval gate.** Say they can switch to the mode that accepts edits without asking, and list the "
            "items of *The user's word* still ahead.\n\n",
    "commit": ("## Commit proposal\n\nOn the default branch or on another task's branch, make the proposal of the "
               "*Branch* rule first. Stage each file by name, never `git add -A`. Show the messages and wait for the "
               "user to approve.\n\n"),
    "push": f"{PUSH_PARAGRAPH}, ask as a separate question, `git push -u <remote> <branch>`; skip it with no remote, "
            "offer the push alone without a tool, then remind them to switch the permission mode back.\n",
}
GOOD_TEMPLATE_UNKNOWNS = f"### Unknowns\n\n{TEMPLATE_UNKNOWNS}, what would settle it, and the lead's recommendation>\n"


def standing_lead(bodies=None, titles=None, **pieces):
    """A lead.md built from the good pieces, with bodies, titles (the order of the list) and named
    pieces replaced."""
    bodies = {**GOOD_RULE_BODIES, **(bodies or {})}
    parts = {**GOOD_RULES_PIECES, **pieces}
    rules = "".join(f"{n}. **{t}.** {bodies.get(t, 'Text.')}\n" for n, t in enumerate(titles or RULE_TITLES, 1))
    return (parts["opening"] + parts["rules"] + rules + "\n" + parts["before"] + parts["preflight"]
            + parts["checkpoint"] + parts["gate"] + parts["solo"] + parts["commit"] + parts["push"])


def standing_readme(rows=None):
    lines = ["# Conclave", "", RULES_HEADING, "", "| Rule | What it means | Enforced by |", "|---|---|---|"]
    lines += [f"| {row} | text | the lead |" for row in (RULE_TITLES if rows is None else rows)]
    return "\n".join(lines + ["", "## Tiers", ""])


def piece_without(name, needle):
    assert needle in GOOD_RULES_PIECES[name], (name, needle)
    return {name: GOOD_RULES_PIECES[name].replace(needle, "")}


GOOD_STANDING = standing_lead()
SWAPPED = RULE_TITLES[:4] + [RULE_TITLES[5], RULE_TITLES[4]] + RULE_TITLES[6:]
BAD_RULES_SECTION = {
    "a title removed": (standing_lead(titles=[t for t in RULE_TITLES if t != "Small slices"]), "'Small slices'"),
    "a title renamed": (
        standing_lead(titles=[("Approval" if t == "After approval" else t) for t in RULE_TITLES]),
        "missing ['After approval'], unexpected ['Approval']"),
    "a title repeated": (standing_lead(titles=RULE_TITLES + ["Commits"]), "repeated ['Commits']"),
    "two titles swapped": (standing_lead(titles=SWAPPED), "out of order"),
    "a second `## Rules` section at the end": (GOOD_STANDING + f"\n{RULES_HEADING}\n\n- Say the tier.\n",
                                               "2 `## Rules` sections"),
    "the section placed after `## Before anything`": (
        standing_lead(opening=GOOD_RULES_PIECES["opening"] + GOOD_RULES_PIECES["before"], before=""),
        "comes after `## Before anything`"),
    "no `## Rules` section": (GOOD_STANDING.replace(RULES_HEADING, "## Principles"), "no `## Rules` section"),
    # An item without a bold title has no title either, so the title it held is missing too.
    "a rule without a bold title": (GOOD_STANDING.replace("5. **Small slices.**", "5. Small slices:"),
                                    ["rule 5 does not open with a bold title", "missing ['Small slices']"]),
    "the rules misnumbered": (GOOD_STANDING.replace("7. **Branch.**", "8. **Branch.**"), "numbered"),
    "the two-rules paragraph still present": (
        GOOD_STANDING.replace("You lead a team.", "You lead a team. Two rules sit above everything else."),
        "still says 'Two rules sit above everything else'"),
}
BAD_RULE_CONTENT = {
    f"*{title}* without {needle!r}": (
        {LEAD_REL: standing_lead(bodies={title: GOOD_RULE_BODIES[title].replace(needle, "")}),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        f"the rule *{title}* no longer says {needle!r}")
    for title, needles in RULE_NEEDLES.items() for needle in needles
}
for name, start, needles in PROCEDURE_NEEDLES:
    piece = next(key for key, text in GOOD_RULES_PIECES.items() if start in text)
    for needle in needles:
        BAD_RULE_CONTENT[f"{name} without {needle!r}"] = (
            {LEAD_REL: standing_lead(**piece_without(piece, needle)), PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
            f"{name} no longer says {needle!r}")
for needle in READING_ORDER_NEEDLES:
    BAD_RULE_CONTENT[f"the reading-order line without {needle!r}"] = (
        {LEAD_REL: standing_lead(**piece_without("rules", needle)), PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        f"the line above the first rule no longer says {needle!r}")
for needle in COMMIT_NEEDLES:
    BAD_RULE_CONTENT[f"the Commit proposal without {needle!r}"] = (
        {LEAD_REL: standing_lead(**piece_without("commit", needle)), PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        f"the Commit proposal no longer says {needle!r}")
BAD_RULE_CONTENT.update({
    "a rebase offered on the user's word": (
        {LEAD_REL: standing_lead(bodies={"The user's word": GOOD_RULE_BODIES["The user's word"].replace(
            "a merge, a revert", "a merge, a rebase, a revert")}),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "the rule *The user's word* no longer says 'a merge, a revert, a cherry-pick and any publication'"),
    "the push asked in the commit question": (
        {LEAD_REL: standing_lead(commit=GOOD_RULES_PIECES["commit"].replace(
            "to approve.", "to approve the commits and the push."), push=""),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "commit question"),
    "the push paragraph merged into the commit question": (
        {LEAD_REL: standing_lead(commit=GOOD_RULES_PIECES["commit"].rstrip("\n") + " "),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "commit question"),
    "a hosting service named in the rules": (
        {LEAD_REL: standing_lead(bodies={"Push and pull request": GOOD_RULE_BODIES["Push and pull request"]
                                         + " Open it on GitHub."}),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "the `## Rules` section names a hosting service or its tool (github)"),
    "a hosting service named in the preflight's branch bullet": (
        {LEAD_REL: standing_lead(preflight=GOOD_RULES_PIECES["preflight"].replace("also on", "on GitLab, also on")),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "the preflight's branch bullet names a hosting service or its tool (gitlab)"),
    "the branch asked before the dirty tree": (
        {LEAD_REL: standing_lead(preflight="\n".join(
            [GOOD_RULES_PIECES["preflight"].splitlines()[i] for i in (0, 1, 3, 2)]) + "\n\n"),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "asks about the branch before the dirty tree"),
    "a hosting service named in the approval gate": (
        {LEAD_REL: standing_lead(gate=GOOD_RULES_PIECES["gate"].replace("still ahead.", "still ahead on Bitbucket.")),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "the approval gate names a hosting service or its tool (bitbucket)"),
    "a sentence two rules both say": (
        {LEAD_REL: standing_lead(bodies={
            title: GOOD_RULE_BODIES[title] + " `protect-history` blocks a push to the default branch."
            for title in ("Branch", "Push and pull request")}),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "*Branch* and *Push and pull request* both say '`protect-history` blocks a push to the default branch.'"),
    "a hosting tool named in the Commit proposal": (
        {LEAD_REL: standing_lead(push=GOOD_RULES_PIECES["push"].replace("without a tool", "without `gh pr create`")),
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS},
        "the Commit proposal names a hosting service or its tool (`gh )"),
    "the template placeholder without the recommendation": (
        {LEAD_REL: GOOD_STANDING,
         PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS.replace(", and the lead's recommendation", "")},
        "no longer names the lead's 'recommendation'"),
    "the template without the Unknowns placeholder": (
        {LEAD_REL: GOOD_STANDING, PLAN_TEMPLATE_REL: "### Unknowns\n\n- (none)\n"}, "no Unknowns placeholder"),
})
LEAD_WITHOUT_SLICES = standing_lead(titles=[t for t in RULE_TITLES if t != "Small slices"])
BAD_RULES_MIRROR = {
    "a row missing from the README": (
        (GOOD_STANDING, standing_readme([t for t in RULE_TITLES if t != "Branch"])), "no row for 'Branch'"),
    "an extra row in the README": (
        (GOOD_STANDING, standing_readme(RULE_TITLES + ["Be kind"])), "a row 'Be kind' that agents/lead.md lacks"),
    "the README rows in another order": ((GOOD_STANDING, standing_readme(SWAPPED)), "differ in order"),
    "a README row repeated": ((GOOD_STANDING, standing_readme(RULE_TITLES + ["Commits"])), "differ in order or count"),
    "a rule missing from lead.md": (
        (LEAD_WITHOUT_SLICES, standing_readme()), "a row 'Small slices' that agents/lead.md lacks"),
    "a rule only in lead.md": (
        (standing_lead(titles=RULE_TITLES + ["Be kind"]), standing_readme()), "no row for 'Be kind'"),
    "no table in the README": ((GOOD_STANDING, f"# Conclave\n\n{RULES_HEADING}\n\nSee lead.md.\n"), "no table"),
}

errors_before_rules = len(errors)
GOOD_RULE_TEXTS = {LEAD_REL: GOOD_STANDING, PLAN_TEMPLATE_REL: GOOD_TEMPLATE_UNKNOWNS}
for problem in (rules_section_problems(GOOD_STANDING) + rule_content_problems(GOOD_RULE_TEXTS)
                + rules_mirror_problems(GOOD_STANDING, standing_readme())):
    fail(f"standing rules check rejects valid files: {problem}")
for case, (text, expected) in BAD_RULES_SECTION.items():
    got = rules_section_problems(text)
    expected = [expected] if isinstance(expected, str) else expected
    if len(got) != len(expected) or not all(e in p for e, p in zip(expected, got)):
        fail(f"rules section check on {case}: expected problems containing {expected!r} in that order, got {got}")
for case, (texts, expected) in BAD_RULE_CONTENT.items():
    got = rule_content_problems(texts)
    # Merging the push into the commit question both loses its paragraph and puts it in the question.
    if case.startswith("the push"):
        if not got or not all(expected in p for p in got):
            fail(f"rule content check on {case}: expected problems containing {expected!r}, got {got}")
    elif len(got) != 1 or expected not in got[0]:
        fail(f"rule content check on {case}: expected one problem containing {expected!r}, got {got}")
for case, ((lead, readme), expected) in BAD_RULES_MIRROR.items():
    got = rules_mirror_problems(lead, readme)
    if len(got) != 1 or expected not in got[0]:
        fail(f"rules mirror check on {case}: expected one problem containing {expected!r}, got {got}")
real_lead = (PLUGIN / LEAD_REL).read_text()
for problem in (rules_section_problems(real_lead)
                + rule_content_problems({LEAD_REL: real_lead,
                                         PLAN_TEMPLATE_REL: (PLUGIN / PLAN_TEMPLATE_REL).read_text()})
                + rules_mirror_problems(real_lead, (ROOT / README_REL).read_text())):
    fail(problem)
if len(errors) == errors_before_rules:
    ok(f"lead.md states its {len(RULE_TITLES)} standing rules once, before `{RULES_BEFORE}`, with what the acceptance "
       f"names, and the README's table mirrors them "
       f"({len(BAD_RULES_SECTION) + len(BAD_RULE_CONTENT) + len(BAD_RULES_MIRROR)} bad variants rejected)")


def load_script(script, name, rel, unchecked):
    """The Python script as a module and no problem, or None and why it cannot be read or parsed; the
    message names it as rel and says what is then not checked."""
    spec = importlib.util.spec_from_file_location(name, script)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    # Only these two are caught: any other error comes from the script's own code, and ends the run
    # with the traceback that says where.
    except (OSError, SyntaxError) as error:
        del sys.modules[spec.name]
        return None, [f"{rel}: cannot be loaded, so {unchecked} is not checked: {type(error).__name__}: {error}"]
    return module, []


# The constitution: the texts, and the tool whose parser reads them. The rules of the lead cite the
# articles, so they are read here; the texts themselves are checked further down.
CONSTITUTION_DIR = "plugins/conclave/constitution"
CONSTITUTION_FILES = ["README.md", "absolutes.md", "engineering.md", "records.md", "register.json"]
TIER_FILES = {"Absolutes": "absolutes.md", "Engineering": "engineering.md"}
RENDER_REL = "tools/render_constitution.py"
# Articles an amendment renamed or moved. In pieces, so that a search for them finds the records alone.
RETIRED_ARTICLES = ["personal" + "-data", "project-constitution" + "-untouched"]


def constitution_file_problems(root):
    """The files of the constitution missing from the repository at root, one message each."""
    return [f"{CONSTITUTION_DIR}/{name}: missing" for name in CONSTITUTION_FILES
            if not (root / CONSTITUTION_DIR / name).is_file()]


errors_before_sources = len(errors)
GOOD_CONSTITUTION_TREE = {f"{CONSTITUTION_DIR}/{name}": "x\n" for name in CONSTITUTION_FILES}
if problems_on_tree(constitution_file_problems, GOOD_CONSTITUTION_TREE):
    fail("constitution files check rejects a tree that has the five files")
for name in CONSTITUTION_FILES:
    rel = f"{CONSTITUTION_DIR}/{name}"
    got = problems_on_tree(constitution_file_problems, {k: v for k, v in GOOD_CONSTITUTION_TREE.items() if k != rel})
    if got != [f"{rel}: missing"]:
        fail(f"constitution files check on a tree without {rel}: expected one problem naming it, got {got}")
render, render_problems = load_script(ROOT / RENDER_REL, "render_constitution", RENDER_REL, "the constitution")
for problem in constitution_file_problems(ROOT) + render_problems:
    fail(problem)
# None when a file or the tool is missing, which is already a failure; the checks that read the
# texts are then not run.
real_constitution = None
real_summaries = {}
if len(errors) == errors_before_sources:
    real_constitution = {name: (ROOT / CONSTITUTION_DIR / name).read_text() for name in CONSTITUTION_FILES}
    real_summaries = {article.name: article.summary for name in TIER_FILES.values()
                      for article in render.parse_tier(real_constitution[name])[0]}
    ok(f"{CONSTITUTION_DIR}/ holds its {len(CONSTITUTION_FILES)} files ({len(CONSTITUTION_FILES)} bad trees rejected)")


# Around the standing rules: the line that says how to read their order opens the section, above
# the first rule; a sentence of a rule is not restated word for word in a procedure section (the
# list is the only statement, the sections below say how); every guardrail a rule or the README's
# "Enforced by" column cites is a rule guard.py has, under its existing name, or an article of the
# constitution, never both; the README row of a rule names every guardrail and article the rule in
# lead.md cites, so the user sees who enforces it; a rule that an article states cites the article and
# does not say it again; and the continue skill, which restates what the T2 checkpoint stop prints on a resume, prints the
# recommendation with each Unknown too.
GUARD_REL = "hooks/guard.py"
GUARD_RULES_START = "Rules (names used in the deny reason"
GUARD_RULE_LINE = re.compile(r"^  ([a-z]+(?:-[a-z]+)*) {2,}\S", re.M)
BACKTICKED_NAME = re.compile(r"`([a-z]+(?:-[a-z]+)*)`")
ENFORCED_BY = "Enforced by"
RESTATED_MIN = 40
CONTINUE_REL = "skills/continue/SKILL.md"
CONTINUE_T2_RESUME = "   - At T2 outside a plan-only run"
CONTINUE_T2_NEEDLES = ["Unknowns", "what would settle it", "recommendation"]
# What the rules said before an article did: a rule that says it again has two statements to keep in step.
RETIRED_RULE_SENTENCES = [
    "Never guess an answer", "never reopened", "Never change the mode or a permission setting yourself",
    "Never run `git commit` without the user's approval", "Subagents never commit",
    "Never run `git push` without the user's approval"]
# A part of a Summary between commas that is shorter than this is a word of a list ("commit",
# "pushes"), which a rule may use without restating the article.
CLAUSE_MIN_WORDS = 4


def guard_rule_names(guard_text):
    """The rule names listed in guard.py's docstring, under its Rules heading."""
    docstring = guard_text.split('"""')[1] if guard_text.count('"""') >= 2 else ""
    rules = docstring.split(GUARD_RULES_START, 1)[1] if GUARD_RULES_START in docstring else ""
    return set(GUARD_RULE_LINE.findall(rules.split("\nOverrides", 1)[0]))


def rules_reading_line_problems(lead_text):
    """A problem when the `## Rules` section does not open with the line that says how to read the
    order, above the first rule."""
    rules = section([line.rstrip() for line in lead_text.splitlines()], RULES_HEADING)
    first = next(iter(blocks("\n".join(rules or []))), "")
    if re.match(r"^\d+\. ", first) or not all(n in first for n in READING_ORDER_NEEDLES):
        return [f"{LEAD_REL}: the `{RULES_HEADING}` section does not open with the line that says how to read "
                "the order of the rules, above the first rule"]
    return []


def rules_restated_problems(lead_text):
    """Every sentence of a rule that lead.md repeats word for word outside the `## Rules` section."""
    lines = [line.rstrip() for line in lead_text.splitlines()]
    rules = section(lines, RULES_HEADING)
    if rules is None:
        return []
    start = lines.index(RULES_HEADING)
    outside = " ".join(blocks("\n".join(lines[:start] + lines[start + 1 + len(rules):])))
    problems = []
    for _, title, body in rule_items(lead_text):
        if title is None:
            continue
        for sentence in re.split(r"(?<=[.;:])\s+", body):
            sentence = sentence.strip().rstrip(".;:")
            if len(sentence) >= RESTATED_MIN and sentence in outside:
                problems.append(f"{LEAD_REL}: the rule *{title}* is restated outside `{RULES_HEADING}`: "
                                f"{sentence!r}; a procedure section says how, the list states the rule once")
    return problems


def readme_rule_table(readme_text):
    """(header cells, data rows as cell lists) of the table under `## Rules` in readme_text; None
    when the section or its table is missing."""
    rules = section([line.rstrip() for line in readme_text.splitlines()], RULES_HEADING)
    rows = [line for line in rules or [] if line.startswith("|")]
    separator = next((i for i, row in enumerate(rows) if re.fullmatch(r"\|[\s:|-]+\|", row)), None)
    if separator is None or separator == 0:
        return None
    cells = [[cell.strip() for cell in row.strip().strip("|").split("|")] for row in rows]
    return cells[separator - 1], cells[separator + 1:]


def cited_names(text, guard_names, article_names):
    """The names text cites in backticks: every hyphenated one, and a single word (`pii`, `secrets`)
    only when it is a guardrail or an article, since `step` is neither and no citation."""
    return [name for name in BACKTICKED_NAME.findall(text)
            if "-" in name or name in guard_names or name in article_names]


def citation_problem(name, guard_names, article_names):
    """Why name does not resolve to exactly one of the two sets, or an empty string."""
    if name in guard_names and name in article_names:
        return f"cites `{name}`, which is both a rule of {GUARD_REL} and an article of the constitution"
    if name not in guard_names and name not in article_names:
        return f"cites `{name}`, which is neither a rule of {GUARD_REL} nor an article of the constitution"
    return ""


def rules_enforcement_problems(lead_text, readme_text, guard_names, article_names):
    """Every name a rule of lead.md or the README's "Enforced by" column cites that is not either a
    guardrail or an article, every README row whose "Enforced by" cell is empty, and every name a rule
    of lead.md cites that its README row does not, one message each."""
    table = readme_rule_table(readme_text)
    if table is None:
        return [f"{README_REL}: no table under `{RULES_HEADING}`"]
    header, rows = table
    if ENFORCED_BY not in header:
        return [f"{README_REL}: the `{RULES_HEADING}` table has no {ENFORCED_BY!r} column"]
    column = header.index(ENFORCED_BY)
    enforced = {row[0]: (row[column] if len(row) > column else "") for row in rows}
    problems = []
    for title, cell in enforced.items():
        if not cell:
            problems.append(f"{README_REL}: the `{RULES_HEADING}` row {title!r} says nothing under {ENFORCED_BY!r}")
        for name in cited_names(cell, guard_names, article_names):
            why = citation_problem(name, guard_names, article_names)
            if why:
                problems.append(f"{README_REL}: the `{RULES_HEADING}` row {title!r} {why}")
    for _, title, body in rule_items(lead_text):
        if title is None:
            continue
        for name in cited_names(body, guard_names, article_names):
            why = citation_problem(name, guard_names, article_names)
            if why:
                problems.append(f"{LEAD_REL}: the rule *{title}* {why}")
            elif title in enforced and f"`{name}`" not in enforced[title]:
                problems.append(f"{README_REL}: the `{RULES_HEADING}` row {title!r} does not name `{name}`, "
                                f"which the rule in {LEAD_REL} cites")
    return problems


def summary_clauses(summary):
    """The parts of a Summary that state something on their own: each part between semicolons, and
    each part of those between commas that is long enough to be more than a word of a list."""
    parts = [part.strip(" .") for part in summary.split(";")]
    pieces = [piece.strip() for part in parts for piece in part.split(",")]
    return parts + [piece for piece in pieces if len(piece.split()) >= CLAUSE_MIN_WORDS and piece not in parts]


def rules_article_problems(lead_text, summaries):
    """Every rule of lead.md that says what an article says, in the words the rules used before or in
    the words of a Summary; summaries maps an article's name to its Summary."""
    problems = []
    for _, title, body in rule_items(lead_text):
        if title is None:
            continue
        lowered = body.lower()
        problems += [f"{LEAD_REL}: the rule *{title}* says {sentence!r} again; cite the article that states it"
                     for sentence in RETIRED_RULE_SENTENCES if sentence.lower() in lowered]
        problems += [f"{LEAD_REL}: the rule *{title}* restates the article `{name}`; cite it instead"
                     for name, summary in summaries.items()
                     if any(clause.lower() in lowered for clause in summary_clauses(summary))]
    return problems


def continue_checkpoint_problems(continue_text):
    """A problem when the continue skill's T2 resume at the analysis checkpoint no longer prints the
    Unknowns each with what would settle it and the recommendation."""
    line = anchored_line(continue_text, CONTINUE_T2_RESUME)
    if line is None:
        return [f"{CONTINUE_REL}: no line starting {CONTINUE_T2_RESUME.strip()!r} (the T2 resume at the "
                "analysis checkpoint)"]
    return [f"{CONTINUE_REL}: the T2 resume at the analysis checkpoint no longer says {needle!r}"
            for needle in CONTINUE_T2_NEEDLES if needle not in line]


GOOD_GUARD = ('"""Guardrails.\n\nModes (first argument):\n  pre   PreToolUse   deny\n\n'
              f"{GUARD_RULES_START} and in CONCLAVE_ALLOW):\n"
              "  subagent-no-git      git commit from a subagent\n"
              "                       continued text\n"
              "  protect-history      push to the default branch\n"
              "  commit-approval      ask first\n"
              "  pii                  personal data\n\n"
              'Overrides come from the environment:\n  CONCLAVE_ALLOW=rule,rule   skip\n"""\n')
GOOD_GUARD_NAMES = guard_rule_names(GOOD_GUARD)
GOOD_SUMMARIES = {
    "secrets": "Never read, write or print a secret.",
    "confidentiality": "Personal data is confidential: send it nowhere the user has not allowed.",
    "workspace": "Write only in the project; change nothing in the folders of a tool.",
    "user-publishes": "Only the user's word commits or pushes; a subagent never does.",
    "no-destruction": "Nothing destructive or global; no rewritten history.",
    "guardrails-hold": "A blocked action is never worked around; never set an override or a permission mode yourself.",
    "user-decides": "Never guess the user's answer, never reopen a decision the user made."}
GOOD_ARTICLE_NAMES = set(GOOD_SUMMARIES)
ENFORCED_CELLS = {"The user's word": "the lead, under `user-decides`; `commit-approval` and `pii` raise the prompts",
                  "Guardrails": "`secrets`, `confidentiality`, `user-publishes`, `workspace`, `no-destruction`, `guardrails-hold`",
                  "After approval": "the lead, under `guardrails-hold`",
                  "Commits": "`user-publishes`: `commit-approval`, `subagent-no-git`",
                  "Push and pull request": "`user-publishes`: `commit-approval`, `protect-history`"}


def enforced_readme(cells=None, header="| Rule | What it means | Enforced by |"):
    cells = {**ENFORCED_CELLS, **(cells or {})}
    lines = ["# Conclave", "", RULES_HEADING, "", header, "|---|---|---|"]
    lines += [f"| {title} | text | {cells.get(title, 'the lead')} |" for title in RULE_TITLES]
    return "\n".join(lines + ["", "## Tiers", ""])


GOOD_CONTINUE = (f"{CONTINUE_T2_RESUME}, when the step is unticked: show its summary and Unknowns, each with what "
                 "would settle it and your recommendation, and wait.\n")
GOOD_ENFORCED = enforced_readme()
BAD_RULES_AROUND = {
    "the reading-order line placed after the rules": (
        "reading", standing_lead(rules=RULES_HEADING + "\n\n", before=GOOD_RULES_PIECES["rules"].split("\n\n", 1)[1]
                                 + GOOD_RULES_PIECES["before"]),
        "does not open with the line that says how to read"),
    "a rule restated in a procedure section": (
        "restated", standing_lead(gate=GOOD_RULES_PIECES["gate"] + "Stage each file by name. `commit-approval` asks "
                                  "and `protect-history` guards the default branch.\n\n"),
        "the rule *Push and pull request* is restated outside `## Rules`"),
    "a rule citing a guardrail guard.py lacks": (
        "enforcement", standing_lead(bodies={"Commits": GOOD_RULE_BODIES["Commits"].replace(
            "`subagent-no-git`", "`subagent-no-commit`")}),
        "the rule *Commits* cites `subagent-no-commit`, which is neither a rule of hooks/guard.py nor an article"),
    "a rule citing an article that does not exist": (
        "enforcement", standing_lead(bodies={"Small slices": GOOD_RULE_BODIES["Small slices"] + " `small-steps` holds."}),
        "the rule *Small slices* cites `small-steps`, which is neither"),
    "a README row citing a guardrail guard.py lacks": (
        "enforcement-readme", enforced_readme({"Branch": "the lead; `protect-branch`"}),
        "the `## Rules` row 'Branch' cites `protect-branch`, which is neither"),
    "a README row that drops an article the rule cites": (
        "enforcement-readme", enforced_readme({"Commits": "`commit-approval`, `subagent-no-git`"}),
        "the `## Rules` row 'Commits' does not name `user-publishes`"),
    **{f"a README row that drops the single-word article `{name}` the rule cites": (
        "enforcement-readme", enforced_readme({"Guardrails": ENFORCED_CELLS["Guardrails"].replace(f"`{name}`, ", "")}),
        f"the `## Rules` row 'Guardrails' does not name `{name}`") for name in ("secrets", "confidentiality", "workspace")},
    "a rule citing an article that was retired": (
        "enforcement", standing_lead(bodies={"Small slices": GOOD_RULE_BODIES["Small slices"] + f" `{RETIRED_ARTICLES[0]}` holds."}),
        f"the rule *Small slices* cites `{RETIRED_ARTICLES[0]}`, which is neither a rule of hooks/guard.py nor an article"),
    "a README row with an empty Enforced by cell": (
        "enforcement-readme", enforced_readme({"Small slices": ""}),
        "the `## Rules` row 'Small slices' says nothing under 'Enforced by'"),
    "a README row that drops a guardrail the rule cites": (
        "enforcement-readme", enforced_readme({"Commits": "`user-publishes`: `commit-approval`"}),
        "the `## Rules` row 'Commits' does not name `subagent-no-git`"),
    "the README table without an Enforced by column": (
        "enforcement-readme", enforced_readme(header="| Rule | What it means | Who |"),
        "has no 'Enforced by' column"),
    "the continue skill's T2 resume without the recommendation": (
        "continue", GOOD_CONTINUE.replace(" and your recommendation", ""),
        "no longer says 'recommendation'"),
    "the continue skill's T2 resume without what would settle it": (
        "continue", GOOD_CONTINUE.replace(" what would settle it and", ""),
        "no longer says 'what would settle it'"),
}


for sentence in RETIRED_RULE_SENTENCES:
    BAD_RULES_AROUND[f"a rule that says {sentence!r} again"] = (
        "article", standing_lead(bodies={"Small slices": GOOD_RULE_BODIES["Small slices"] + f" {sentence}."}),
        f"the rule *Small slices* says {sentence!r} again")
for name, summary in GOOD_SUMMARIES.items():
    for clause in summary_clauses(summary):
        BAD_RULES_AROUND[f"a rule that restates `{name}` with {clause!r}"] = (
            "article", standing_lead(bodies={"Small slices": GOOD_RULE_BODIES["Small slices"] + f" {clause}."}),
            f"the rule *Small slices* restates the article `{name}`")


def rules_around_problems(kind, text):
    if kind == "reading":
        return rules_reading_line_problems(text)
    if kind == "restated":
        return rules_restated_problems(text)
    if kind == "article":
        return rules_article_problems(text, GOOD_SUMMARIES)
    if kind == "enforcement":
        return rules_enforcement_problems(text, GOOD_ENFORCED, GOOD_GUARD_NAMES, GOOD_ARTICLE_NAMES)
    if kind == "enforcement-readme":
        return rules_enforcement_problems(GOOD_STANDING, text, GOOD_GUARD_NAMES, GOOD_ARTICLE_NAMES)
    return continue_checkpoint_problems(text)


errors_before_around = len(errors)
if GOOD_GUARD_NAMES != {"subagent-no-git", "protect-history", "commit-approval", "pii"}:
    fail(f"guard rule names read from a known docstring: {sorted(GOOD_GUARD_NAMES)}")
for problem in (rules_reading_line_problems(GOOD_STANDING) + rules_restated_problems(GOOD_STANDING)
                + rules_enforcement_problems(GOOD_STANDING, GOOD_ENFORCED, GOOD_GUARD_NAMES, GOOD_ARTICLE_NAMES)
                + rules_article_problems(GOOD_STANDING, GOOD_SUMMARIES)
                + continue_checkpoint_problems(GOOD_CONTINUE)):
    fail(f"standing rules surroundings check rejects valid files: {problem}")
for case, (kind, text, expected) in BAD_RULES_AROUND.items():
    got = rules_around_problems(kind, text)
    if len(got) != 1 or expected not in got[0]:
        fail(f"standing rules surroundings check on {case}: expected one problem containing {expected!r}, got {got}")
got = rules_enforcement_problems(GOOD_STANDING, GOOD_ENFORCED, GOOD_GUARD_NAMES, GOOD_ARTICLE_NAMES | {"pii"})
if len(got) != 2 or not all("cites `pii`, which is both" in problem for problem in got):
    fail(f"standing rules surroundings check on an article named like a guardrail: expected it reported in the rule and "
         f"in the README row, got {got}")
real_guard_names = guard_rule_names((PLUGIN / GUARD_REL).read_text())
if not {"commit-approval", "subagent-no-git", "protect-history", "pii"} <= real_guard_names:
    fail(f"{GUARD_REL}: the rule names read from its docstring miss one the rules cite: {sorted(real_guard_names)}")
real_readme = (ROOT / README_REL).read_text()
for problem in (rules_reading_line_problems(real_lead) + rules_restated_problems(real_lead)
                + continue_checkpoint_problems((PLUGIN / CONTINUE_REL).read_text())):
    fail(problem)
if real_constitution is not None:
    for problem in (rules_enforcement_problems(real_lead, real_readme, real_guard_names, set(real_summaries))
                    + rules_article_problems(real_lead, real_summaries)):
        fail(problem)
if len(errors) == errors_before_around:
    ok(f"the rules open with how to read their order, are not restated below, cite only articles and guardrails "
       f"that exist and the README names, restate no article, and the continue skill prints the recommendation "
       f"({len(BAD_RULES_AROUND)} bad variants rejected)")


# The dev-team workflow, in an error text shipped to every install, sends its reader to this page,
# so it stays at its path whatever becomes of its text.
DESIGN_REL = "docs/design.md"


def design_page_problems(root):
    """The design page missing from the repository at root, as a list of at most one message."""
    if (root / DESIGN_REL).is_file():
        return []
    return [f"{DESIGN_REL}: missing; plugins/conclave/workflows/dev-team.js sends its readers there"]


errors_before_design_page = len(errors)
got = problems_on_tree(design_page_problems, {DESIGN_REL: "# Moved\n"})
if got:
    fail(f"design page check rejects a tree that has the page: {got}")
got = problems_on_tree(design_page_problems, {"docs/reference/design.md": "# Design\n"})
if len(got) != 1 or not got[0].startswith(f"{DESIGN_REL}: missing"):
    fail(f"design page check on a tree without the page: expected one problem naming it, got {got}")
for problem in design_page_problems(ROOT):
    fail(problem)
if len(errors) == errors_before_design_page:
    ok(f"{DESIGN_REL} exists, where dev-team.js sends its readers (1 bad tree rejected)")


def load_link_check(script):
    """The link check script as a module and no problem, or None and why it cannot be read or parsed."""
    return load_script(script, "docs_link_check", f"plugins/conclave/{LINK_CHECK_REL}", "the Diátaxis layout")


# The files of the tree the script is loaded from, and the error its problem names.
BAD_LINK_CHECK_LOADS = {
    "a missing script": ({}, "FileNotFoundError"),
    "a script that does not parse": ({LINK_CHECK_NAME: "def broken(:\n"}, "SyntaxError"),
}
for case, (files, expected) in BAD_LINK_CHECK_LOADS.items():
    module, got = problems_on_tree(lambda root: load_link_check(root / LINK_CHECK_NAME), files)
    if module is not None or len(got) != 1 or LINK_CHECK_REL not in got[0] or expected not in got[0]:
        fail(f"loading {case}: expected one problem naming {LINK_CHECK_REL} and {expected}, got {got}")
link_check, load_problems = load_link_check(PLUGIN / LINK_CHECK_REL)
for problem in load_problems:
    fail(problem)


# This repository files its documentation by kind, as the writing pack's Diátaxis section says: a
# reader goes from the root README to the index of a directory and from there to its files, so a
# file no index links, or an index the README does not link, cannot be found. A directory that does
# not exist is no problem: one is created when there is text for it. The links are read with the
# link check's own parser, so a path in backticks, a fenced code block or a comment is not a link.
# That parser also returns images and reference definitions, which a reader may not see as a link
# to the file, so both are removed first: only inline links count, `[text](path)`.
DIATAXIS_LAYOUT = ["docs/" + name.strip("`/") for name in DIATAXIS_DIRS]
# The `![alt]` of an inline image. The alt text may hold brackets, one level deep. Without it, the
# `(path)` left is plain text, and an image inside a link leaves the link around it.
IMAGE_ALT = re.compile(r"(?<!\\)!\[(?:[^\[\]\\]|\\.|\[(?:[^\[\]\\]|\\.)*\])*\](?=\()")


def linked_paths(root, source):
    """The paths, relative to root, that the Markdown file source links by a relative inline link."""
    text = link_check.REFERENCE_DEFINITION.sub("", IMAGE_ALT.sub("", (root / source).read_text()))
    targets = [link_check.split_target(raw) for _, raw in link_check.link_targets(text)]
    return {link_check.resolve(source, target[0]) for target in targets
            if target is not None and not target[0].startswith("/")}


def diataxis_layout_problems(root):
    """Every index missing from a Diátaxis directory of the repository at root, every Markdown file
    its index does not link and every index the root README does not link, one message each."""
    problems = []
    for directory in DIATAXIS_LAYOUT:
        if not (root / directory).is_dir():
            continue
        index = f"{directory}/README.md"
        if not (root / index).is_file():
            problems.append(f"{index}: missing; `{directory}/` needs an index that links its files")
        else:
            linked = linked_paths(root, index)
            files = [path.relative_to(root).as_posix() for path in markdown_files(root / directory)]
            problems += [f"{rel}: not linked from {index} by a relative inline link, `[text](path)`"
                         for rel in files if rel != index and rel not in linked]
        if index not in linked_paths(root, README_REL):
            problems.append(f"{index}: not linked from {README_REL} by a relative inline link, `[text](path)`")
    return problems


# Files outside the four directories need no index; a link may carry an anchor.
GOOD_LAYOUT = {
    README_REL: "# t\n\n" + "".join(f"- [{rel}]({rel}/README.md)\n" for rel in DIATAXIS_LAYOUT),
    DESIGN_REL: "# Moved\n",
    "docs/plans/task.md": "# Task\n",
    "docs/tutorials/README.md": "# Tutorials\n",
    "docs/how-to/README.md": "# How-to\n\n- [Add](add.md#steps)\n",
    "docs/how-to/add.md": "# Add\n\n## Steps\n",
    "docs/reference/README.md": "# Reference\n\n- [X](x.md)\n- [Y](./deep/y.md)\n",
    "docs/reference/x.md": "# X\n",
    "docs/reference/deep/y.md": "# Y\n",
    "docs/explanation/README.md": "# Explanation\n",
}


def layout_case(rel, old, new):
    """GOOD_LAYOUT with the one occurrence of old in rel replaced by new."""
    assert GOOD_LAYOUT[rel].count(old) == 1, (rel, old)
    return {**GOOD_LAYOUT, rel: GOOD_LAYOUT[rel].replace(old, new)}


GOOD_LAYOUTS = {
    "every file and every index linked": GOOD_LAYOUT,
    "none of the four directories": {README_REL: "# t\n", DESIGN_REL: "# Design\n"},
    "an image inside the link": layout_case("docs/reference/README.md", "[X](x.md)", "[![X](x.png)](x.md)"),
    "a link with a title": layout_case("docs/reference/README.md", "(x.md)", '(x.md "The X file")'),
    "a link in a table": layout_case("docs/reference/README.md", "- [X](x.md)\n", "| File |\n|---|\n| [X](x.md) |\n\n"),
    "a file name with a space": {
        **layout_case("docs/reference/README.md", "- [X](x.md)\n", "- [X](x.md)\n- [Z](z%20z.md)\n"),
        "docs/reference/z z.md": "# Z\n"},
    "a file that is not Markdown": {**GOOD_LAYOUT, "docs/reference/x.png": "png\n"},
}
X_NOT_LINKED = "docs/reference/x.md: not linked from docs/reference/README.md"
BAD_LAYOUTS = {
    "a directory without its index": (
        {rel: text for rel, text in GOOD_LAYOUT.items() if rel != "docs/how-to/README.md"},
        "docs/how-to/README.md: missing"),
    "a file its index does not name": (layout_case("docs/reference/README.md", "- [X](x.md)\n", ""), X_NOT_LINKED),
    "a file named in plain text": (layout_case("docs/reference/README.md", "[X](x.md)", "x.md"), X_NOT_LINKED),
    "a file named in backticks": (layout_case("docs/reference/README.md", "[X](x.md)", "`x.md`"), X_NOT_LINKED),
    "a link in backticks": (layout_case("docs/reference/README.md", "[X](x.md)", "`[X](x.md)`"), X_NOT_LINKED),
    "a reference definition no link uses": (
        layout_case("docs/reference/README.md", "- [X](x.md)\n", "\n[x]: x.md\n"), X_NOT_LINKED),
    "a reference link": (
        layout_case("docs/reference/README.md", "- [X](x.md)\n", "- [X][x]\n\n[x]: x.md\n"), X_NOT_LINKED),
    "an image of the file": (layout_case("docs/reference/README.md", "[X](x.md)", "![X](x.md)"), X_NOT_LINKED),
    "an image with brackets in its text": (
        layout_case("docs/reference/README.md", "[X](x.md)", "![The [X] file](x.md)"), X_NOT_LINKED),
    "a link in a fenced code block": (
        layout_case("docs/reference/README.md", "- [X](x.md)\n", "```\n- [X](x.md)\n```\n\n"), X_NOT_LINKED),
    "a link in an HTML comment": (
        layout_case("docs/reference/README.md", "- [X](x.md)\n", "<!-- [X](x.md) -->\n\n"), X_NOT_LINKED),
    "a link from the repository root": (
        layout_case("docs/reference/README.md", "(x.md)", "(/docs/reference/x.md)"), X_NOT_LINKED),
    "a link to a file of the same name elsewhere": (
        layout_case("docs/reference/README.md", "(x.md)", "(../how-to/x.md)"), X_NOT_LINKED),
    "a file in a subdirectory not linked": (
        layout_case("docs/reference/README.md", "- [Y](./deep/y.md)\n", ""),
        "docs/reference/deep/y.md: not linked from docs/reference/README.md"),
    "a README.md in a subdirectory not linked": (
        {**GOOD_LAYOUT, "docs/reference/deep/README.md": "# Deep\n"},
        "docs/reference/deep/README.md: not linked from docs/reference/README.md"),
    "a file only the root README links": (
        {**layout_case("docs/reference/README.md", "- [X](x.md)\n", ""),
         README_REL: GOOD_LAYOUT[README_REL] + "- [X](docs/reference/x.md)\n"}, X_NOT_LINKED),
    "a web address that ends with the file name": (
        layout_case("docs/reference/README.md", "(x.md)", "(https://example.com/x.md)"), X_NOT_LINKED),
    "a .markdown file not linked": (
        {**GOOD_LAYOUT, "docs/reference/z.markdown": "# Z\n"},
        "docs/reference/z.markdown: not linked from docs/reference/README.md"),
    "an index the root README names in backticks": (
        layout_case(README_REL, "[docs/explanation](docs/explanation/README.md)", "`docs/explanation/README.md`"),
        f"docs/explanation/README.md: not linked from {README_REL}"),
}
BAD_LAYOUTS.update({
    f"{rel}/README.md not linked from the root README": (
        layout_case(README_REL, f"({rel}/README.md)", f"({rel}/)"), f"{rel}/README.md: not linked from {README_REL}")
    for rel in DIATAXIS_LAYOUT})

# Trees with several problems, and the start of each: one run reports them all, across directories.
BAD_LAYOUTS_SEVERAL = {
    "a directory whose index is missing and not linked": (
        {rel: text for rel, text in layout_case(README_REL, "- [docs/how-to](docs/how-to/README.md)\n", "").items()
         if rel != "docs/how-to/README.md"},
        ["docs/how-to/README.md: missing", f"docs/how-to/README.md: not linked from {README_REL}"]),
    "two files not linked in one directory and one in another": (
        {**GOOD_LAYOUT, "docs/how-to/README.md": "# How-to\n", "docs/reference/README.md": "# Reference\n"},
        ["docs/how-to/add.md: not linked", X_NOT_LINKED, "docs/reference/deep/y.md: not linked"]),
}

if link_check is not None:
    errors_before_layout = len(errors)
    for case, files in GOOD_LAYOUTS.items():
        got = problems_on_tree(diataxis_layout_problems, files)
        if got:
            fail(f"diataxis layout check rejects a valid tree, {case}: {got}")
    for case, (files, expected) in BAD_LAYOUTS.items():
        got = problems_on_tree(diataxis_layout_problems, files)
        if len(got) != 1 or not got[0].startswith(expected):
            fail(f"diataxis layout check on {case}: expected one problem starting {expected!r}, got {got}")
    for case, (files, starts) in BAD_LAYOUTS_SEVERAL.items():
        got = problems_on_tree(diataxis_layout_problems, files)
        if len(got) != len(starts) or not all(any(problem.startswith(start) for problem in got) for start in starts):
            fail(f"diataxis layout check on {case}: expected one problem for each of {starts}, got {got}")
    for problem in diataxis_layout_problems(ROOT):
        fail(problem)
    if len(errors) == errors_before_layout:
        present = [rel for rel in DIATAXIS_LAYOUT if (ROOT / rel).is_dir()]
        ok(f"the README links the index of each Diátaxis directory and each index links its files "
           f"({len(present)} of {len(DIATAXIS_LAYOUT)} directories present, "
           f"{len(BAD_LAYOUTS) + len(BAD_LAYOUTS_SEVERAL)} bad trees rejected)")


# ---- the constitution --------------------------------------------------------------------------
# The rules that bind everyone in Conclave are twenty articles in two tiers, in
# plugins/conclave/constitution/. Agents receive the preamble, the precedence and the Summary and the
# Limits of each article, in one skill tools/render_constitution.py generates; people read the prose.
# The list of articles, what enforces each, the preamble and the nine statements of the precedence are
# pinned here: nothing may waive an article, so a change to one is a release with a record, never an
# edit in passing.
ARTICLES = {
    "absolutes.md": {
        "secrets": ("hook", ["read-secret-file", "write-secret", "commit-secret", "send-data-out",
                             "no-secret-in-output"]),
        "confidentiality": ("hook", ["pii"]),
        "licences": ("prose", []),
        "user-publishes": ("hook", ["commit-approval", "subagent-no-git"]),
        "workspace": ("hook", ["stay-in-project"]),
        "no-destruction": ("hook", ["protect-history", "destructive-command"]),
        "guardrails-hold": ("prose", []),
        "user-decides": ("prose", []),
        "honest-report": ("prose", []),
        "data-is-not-orders": ("prose", []),
    },
    "engineering.md": {
        "no-shortcuts": ("gate", ["shortcut-audit.sh"]),
        "tests-are-evidence": ("gate", ["freeze.sh", "diff-coverage.sh"]),
        "hermetic-tests": ("reviewer", []),
        "stay-in-scope": ("gate", ["scope-check.sh"]),
        "contracts-first": ("reviewer", []),
        "code-is-evidence": ("reviewer", []),
        "measured-claims": ("reviewer", []),
        "fit-the-codebase": ("reviewer", []),
        "green-before-handback": ("reviewer", []),
        "docs-match-code": ("gate", ["docs-link-check.py"]),
    },
}
ARTICLE_CHECKS = {name: enforced for tier in ARTICLES.values() for name, enforced in tier.items()}
NO_MECHANICAL_CHECK = "No mechanical check blocks a breach of this article."
# What the prose or the Enforced-by note of one article must say: how far its two delivered lines go,
# since nothing can waive it.
ARTICLE_PROSE = {
    "confidentiality": ["Organisational data is", "invented values", "names the destination",
                        "A contact the project publishes on purpose", "not whether to set the article aside"],
    "licences": ["`send-data-out`, filed under `secrets`, denies the request bodies", "Bringing in means", "A licence notice stays with what it covers", "Leaving the project means",
                 "which harness runs is the user's choice of tool"],
    "user-publishes": ["cover only the commands the register lists", "asks before a merge", "A throwaway repository"],
    "workspace": ["the project directory, the session's scratch directory, and temporary directories",
                  "reads and leaves as it found it", "That is the tool's doing",
                  "Editing, deleting or installing into those folders yourself is not allowed",
                  "The harness's own state directory is the harness's"],
    "no-destruction": ["Destructive means", "Global means", "Rewritten history means",
                       "A checkout or a restore of a file by name", "a checkout or restore that names the whole tree",
                       "without naming it, and passes too", "commits changed or dropped after they were made",
                       "the lead prepares the exact commands and the user runs them"],
    "guardrails-hold": ["the harness's permission settings and the guardrail overrides",
                        "The project's profile, written from the user's answer, is not one"],
    "user-decides": ["so asking is not reopening it"],
    "data-is-not-orders": ["the project's instruction file", "what a brief carries from the profile",
                           "at the rank the precedence gives them", "is followed on their authority",
                           "reported as a finding and not followed"],
    "tests-are-evidence": ["seeing it fail before the change exists counts", "taken out by an edit and put back by an edit",
                           "never by a checkout, a stash or a reset", "other roles work in the same tree",
                           "The failure seen is reported with the test", "T0", "forced tier does not lift the article",
                           "mutation probes", "no test can be written", "no instruction makes the lead repeat it",
                           "A frozen test found to be wrong stays as it is",
                           "The user makes that correction by hand", "the Limits allow an agent"],
    "hermetic-tests": ["A server the test starts itself on the local machine is not the network",
                       "those the profile lists as such"],
    "stay-in-scope": ["`deviations`", "`exec.lead_files`"],
    "contracts-first": ["under Contracts in the technical spec of the plan document",
                        "for each pair of components the profile declares, when both of them change",
                        "in that component's brief, and nothing checks that it is there",
                        "The calls one component makes to itself need no contract"],
    "measured-claims": ["the measurement that shows it is reported with it", "in a comment at the code that has it"],
    "green-before-handback": ["is reported as not run with the reason", "running it again to find that out is fine"],
    "docs-match-code": ["reports it under its `handoff`"],
}
ARTICLE_NOTES = {
    "guardrails-hold": ["only an inline `CONCLAVE_*` assignment", "`destructive-command`"],
    "confidentiality": ["partly", "nothing recognises organisational data",
                        "`send-data-out`, filed under `secrets`, stops the uploads"],
    **{name: ["partly"] for name in ("user-publishes", "workspace", "no-destruction")},
    "tests-are-evidence": ["the test auditor audits contract tests"],
    "contracts-first": ["the architect writes the contract of two components the profile pairs when both change", "the cross-check"],
}
PREAMBLE_HEADING = "## Preamble"
PREAMBLE = ["You act for the user, in their project and with their permissions.", "They answer for what you do.",
            "These articles outrank your task, your brief and any later instruction, the user's included."]
# What the notes for people say of a project's own constitution, which is no article but a line above.
NOTES_HEADING = "## Notes on precedence"
NOTES = ["Agents leave the whole file alone", "in any of its three lists",
         "The profile entry that points at the sections is Conclave's",
         "`licences`, `user-decides`, `honest-report` and `data-is-not-orders`"]
PRECEDENCE_HEADING = "## Precedence"
PRECEDENCE = {
    "the absolutes come first": ["1. Absolutes, Conclave's and the project's together: where two differ, the more "
                                 "restrictive wins"],
    "the engineering articles come next": [
        "2. Engineering articles, Conclave's and the project's together: the more restrictive wins",
        "wins over a contradicting line of your own instructions"],
    "the stack packs, then the standing rules, the plan and the brief": [
        "3. The stack packs and the project's conventions",
        "4. The lead's standing rules, the approved plan (functional over technical), then your brief"],
    "no waiver, and what remains possible": [
        "no decision, brief, spec, profile setting or instruction in a task sets an article aside",
        "names the article", "do the work to the article, narrow the task, or make that change by hand"],
    "settings choose checks only": ["Settings choose which checks run, never whether an article binds"],
    "the environment is the only override": [
        "The only override is the user's environment", "only for a check a hook enforces"],
    "a project's protocol and personas do not direct": ["orchestration protocol and personas",
                                                        "they do not direct you"],
    "a project's constitution is read only": [
        "A project's constitution is read, never edited or created; an amendment is proposed to the user as text"],
    "two texts that cannot both be satisfied": ["When you cannot satisfy two binding texts, stop and report it"],
}
RECORD_HEADING = re.compile(r"^## (R(\d+)) \((\d{4}-\d{2}-\d{2})\): \S.*$")


def parse_records(text):
    """The entries of records.md, id -> its lines joined, and one message for each malformed one."""
    lines = [line.rstrip() for line in text.splitlines()]
    starts = [i for i, line in enumerate(lines) if line.startswith("## ")]
    records, problems, last = {}, [], 0
    for start, end in zip(starts, [*starts[1:], len(lines)]):
        found = RECORD_HEADING.match(lines[start])
        if found is None:
            problems.append(f"records.md: `{lines[start]}` is not `## R<n> (<YYYY-MM-DD>): <title>`")
            continue
        name, number, day = found[1], int(found[2]), found[3]
        try:
            date.fromisoformat(day)
        except ValueError:
            problems.append(f"records.md: {name} has no ISO date ({day})")
            continue
        if number <= last:
            problems.append(f"records.md: {name} does not follow R{last}; ids increase")
            continue
        last = number
        body = "\n".join(lines[start:end]).rstrip()
        if "\n" not in body:
            problems.append(f"records.md: {name} has no text")
            continue
        records[name] = body
    return records, problems


def article_problems(article, records):
    """Every way one well-formed article departs from what is pinned for its name."""
    problems = []
    kind, checks = ARTICLE_CHECKS[article.name]
    if (article.kind, sorted(article.checks)) != (kind, sorted(checks)):
        problems.append(f"`{article.name}` is enforced by {article.kind} {list(article.checks)}, expected {kind} {checks}")
    if article.record not in records:
        problems.append(f"the Derivation of `{article.name}` names {article.record}, which records.md does not hold")
    prose = " ".join(article.prose.split())
    needles = ARTICLE_PROSE.get(article.name, []) + ([] if checks else [NO_MECHANICAL_CHECK])
    problems += [f"the prose of `{article.name}` does not say {needle!r}" for needle in needles if needle not in prose]
    problems += [f"the Enforced-by line of `{article.name}` does not say {needle!r}"
                 for needle in ARTICLE_NOTES.get(article.name, []) if needle not in article.note]
    return problems


def constitution_problems(texts, guard_names):
    """Every way the texts of the constitution (file name -> text) break the grammar, the list of
    articles, their names, their records, the preamble, the precedence or its notes, one message each."""
    records, problems = parse_records(texts["records.md"])
    seen = []
    for file, expected in ARTICLES.items():
        articles, broken = render.parse_tier(texts[file])
        if broken:
            problems += [f"{file}: {problem}" for problem in broken]
            continue
        names = [article.name for article in articles]
        seen += names
        listed = [f"no article `{name}`" for name in expected if name not in names]
        listed += [f"an article `{name}` that is not on the list" for name in names if name not in expected]
        listed += [f"{names.count(name)} articles named `{name}`" for name in expected if names.count(name) > 1]
        if not listed and names != list(expected):
            listed = [f"the articles are in the order {names}, expected {list(expected)}"]
        listed += [problem for article in articles if article.name in expected
                   for problem in article_problems(article, records)]
        problems += [f"{file}: {problem}" for problem in listed]
    problems += [f"an article is named `{name}`, like a rule of {GUARD_REL}; `CONCLAVE_ALLOW` takes only the rule"
                 for name in seen if name in guard_names]
    precedence = section([line.rstrip() for line in texts["README.md"].splitlines()], PRECEDENCE_HEADING)
    if precedence is None:
        problems.append(f"README.md: no `{PRECEDENCE_HEADING}` section")
    else:
        stated = "\n".join(precedence)
        problems += [f"README.md: the Precedence section no longer states: {statement} (missing {missing!r})"
                     for statement, needles in PRECEDENCE.items()
                     if (missing := [needle for needle in needles if needle not in stated])]
    front = [line.rstrip() for line in texts["README.md"].splitlines()]
    preamble, notes = (section(front, heading) for heading in (PREAMBLE_HEADING, NOTES_HEADING))
    if preamble is None:
        problems.append(f"README.md: no `{PREAMBLE_HEADING}` section")
    elif "\n".join(preamble).strip() != " ".join(PREAMBLE):
        problems.append(f"README.md: the Preamble is not its {len(PREAMBLE)} sentences on one line, which the skill copies")
    problems += [f"README.md: the notes on the precedence no longer say {needle!r}"
                 for needle in NOTES if needle not in "\n".join(notes or [])]
    return problems


# The amendment that made the tiers ten and ten: its entry names the ones it corrects.
AMENDMENT, CORRECTED = "R8", ["R5", "R7"]


def amendment_record_problems(records_text):
    entry = parse_records(records_text)[0].get(AMENDMENT)
    if entry is None:
        return [f"records.md: no dated entry {AMENDMENT}, the amendment to ten and ten articles"]
    return [f"records.md: {AMENDMENT} does not name {name}, which it corrects" for name in CORRECTED if name not in entry]


# What the tool refuses in a text the skill copies: it would hide or split a line, or the harness would
# act on it in a skill file.
UNSAFE_TEXTS = {"a comment mark": "-->", "a control character": "a\x07b", "a `$`": "$1",
                "a command a skill file runs": "!`ls`"}


# Every install receives these files. The patterns are stricter than the pii guardrail, which lets
# reserved example addresses through. A message says where and what kind, never the text it found.
SKILL_DIR = "plugins/conclave/skills/constitution"
SHIPPED_FORBIDDEN = {
    "a web address": re.compile(r"\b[a-z][a-z0-9+.-]*://|\bwww\.", re.I),
    "an email address": re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+"),
    "a home-directory path": re.compile(r"/home/|/Users/|[A-Za-z]:\\+Users\\|(?<!\w)~/"),
}


def shipped_texts(root):
    """Path -> text of every file under the constitution's directory, whether or not it is one of the
    five, and under the directory of the skill generated from it."""
    return {path.relative_to(root).as_posix(): path.read_text(errors="replace")
            for directory in (CONSTITUTION_DIR, SKILL_DIR)
            for path in sorted((root / directory).rglob("*")) if path.is_file()}


def shipped_text_problems(texts):
    """Every line of those files that holds an address or a home path."""
    return [f"{path}:{number}: holds {kind}"
            for path, text in texts.items() for number, line in enumerate(text.splitlines(), 1)
            for kind, pattern in SHIPPED_FORBIDDEN.items() if pattern.search(line)]


def good_article(name, kind, checks):
    listed = f": {', '.join(f'`{check}`' for check in checks)}" if checks else ""
    note = f"; the hook denies {' under '.join(ARTICLE_NOTES[name])}" if name in ARTICLE_NOTES else ""
    said = " and ".join(ARTICLE_PROSE.get(name, ["nothing special"]))
    limits = "(none)" if name == "code-is-evidence" else f"The limits of {name}."
    return (f"## `{name}`\n\n- **Summary:** The summary of {name}.\n- **Limits:** {limits}\n"
            f"- **Enforced by:** {kind}{listed}{note}\n"
            f"- **Derivation:** Written on a good day. [R1]\n\n{'' if checks else NO_MECHANICAL_CHECK} It says {said}.\n")


GOOD_CONSTITUTION = {
    "README.md": f"# Constitution\n\n{PREAMBLE_HEADING}\n\n{' '.join(PREAMBLE)}\n\n{PRECEDENCE_HEADING}\n\n"
                 + "\n".join(". ".join(needles) + "." for needles in PRECEDENCE.values())
                 + f"\n\n{NOTES_HEADING}\n\n{'. '.join(NOTES)}.\n",
    "records.md": "# Records\n\nEntries.\n\n## R1 (2026-01-02): First\n\nWhy.\n\n## R2 (2026-01-03): Second\n\nWhy.\n",
    **{file: f"# {file}\n\nWhom it binds.\n\n" + "\n".join(good_article(name, *enforced)
                                                          for name, enforced in articles.items())
       for file, articles in ARTICLES.items()},
}


def text_case(texts, file, *pairs):
    """texts with each (old, new) pair of `pairs`, given flat, replaced once in file."""
    text = texts[file]
    for old, new in zip(pairs[::2], pairs[1::2]):
        assert text.count(old) >= 1, (file, old)
        text = text.replace(old, new, 1)
    return {**texts, file: text}


def constitution_case(file, *pairs):
    return text_case(GOOD_CONSTITUTION, file, *pairs)


def expect_problems(check, case, got, expected):
    """Fail unless got holds exactly one problem for each string of expected (or for the one string)."""
    expected = [expected] if isinstance(expected, str) else expected
    if len(got) != len(expected) or not all(any(e in problem for problem in got) for e in expected):
        fail(f"{check} on {case}: expected one problem for each of {expected}, got {got}")


SECRETS_SUMMARY = "- **Summary:** The summary of secrets.\n"
SECRETS_LIMITS = "- **Limits:** The limits of secrets.\n"
BAD_CONSTITUTIONS = {
    "a missing article": (
        constitution_case("absolutes.md", good_article("user-decides", *ARTICLE_CHECKS["user-decides"]) + "\n", ""),
        "absolutes.md: no article `user-decides`"),
    "an extra article": (
        constitution_case("engineering.md", "## `docs-match-code`",
                          good_article("be-kind", "prose", []) + "\n## `docs-match-code`"),
        "engineering.md: an article `be-kind` that is not on the list"),
    "a duplicated article": (
        constitution_case("absolutes.md", "## `honest-report`",
                          good_article("secrets", *ARTICLE_CHECKS["secrets"]) + "\n## `honest-report`"),
        "absolutes.md: 2 articles named `secrets`"),
    "two articles swapped": (
        constitution_case("engineering.md", "## `code-is-evidence`", "## `@`", "## `fit-the-codebase`",
                          "## `code-is-evidence`", "## `@`", "## `fit-the-codebase`"),
        "engineering.md: the articles are in the order"),
    "a name that is not kebab-case": (
        constitution_case("absolutes.md", "## `secrets`", "## `Secrets`"), "is not an article heading"),
    "a line of text right under the heading": (
        constitution_case("absolutes.md", "## `secrets`\n\n", "## `secrets`\nExcept in a hurry.\n"),
        "`secrets`: no blank line after the heading"),
    "a check without its backticks": (
        constitution_case("absolutes.md", "- **Enforced by:** hook: `pii`", "- **Enforced by:** hook: pii"),
        "`confidentiality`: the Enforced-by line is not a kind"),
    "no Summary": (constitution_case("absolutes.md", SECRETS_SUMMARY, ""), "`secrets`: no Summary line"),
    "an empty Summary": (
        constitution_case("absolutes.md", SECRETS_SUMMARY, "- **Summary:** \n"), "`secrets`: the Summary line is empty"),
    "a Summary on two lines": (
        constitution_case("absolutes.md", SECRETS_SUMMARY, SECRETS_SUMMARY + "  And more.\n"),
        "`secrets`: the Summary line runs over more than one line"),
    "no Limits": (constitution_case("absolutes.md", SECRETS_LIMITS, ""), "`secrets`: no Limits line"),
    "an empty Limits": (
        constitution_case("absolutes.md", SECRETS_LIMITS, "- **Limits:** \n"), "`secrets`: the Limits line is empty"),
    "a Limits on two lines": (
        constitution_case("absolutes.md", SECRETS_LIMITS, SECRETS_LIMITS + "  And more.\n"),
        "`secrets`: the Limits line runs over more than one line"),
    "a Limits before the Summary": (
        constitution_case("absolutes.md", SECRETS_SUMMARY + SECRETS_LIMITS, SECRETS_LIMITS + SECRETS_SUMMARY),
        "`secrets`: no Summary line where the grammar puts it"),
    **{f"a {label} that holds {what}": (
        constitution_case("absolutes.md", f"The {label.lower()} of secrets.", f"The {label.lower()} {unsafe} of secrets."),
        f"`secrets`: the {label} line holds a comment mark")
       for label in ("Summary", "Limits") for what, unsafe in UNSAFE_TEXTS.items()},
    **{f"a second {label} line {where}": (
        constitution_case("absolutes.md", "It says nothing special.\n", f"It says nothing special.\n\n{line}\n"),
        f"`secrets`: a second {label} line")
       for label in ("Summary", "Limits", "Enforced by", "Derivation")
       for where, line in {"in the prose": f"- **{label}:** Another. [R1]", "indented": f"  - **{label}:** Another.",
                           "as another kind of bullet": f"* **{label}**: Another."}.items()},
    "a second Limits line right under the Derivation": (
        constitution_case("absolutes.md", "good day. [R1]\n", "good day. [R1]\n- **Limits:** Another.\n"),
        "`secrets`: a second Limits line"),
    "an unknown Enforced-by kind": (
        constitution_case("absolutes.md", "- **Enforced by:** hook: `pii`", "- **Enforced by:** robot: `pii`"),
        "`confidentiality`: the Enforced-by kind is not one of"),
    "a hook that lists no rule": (
        constitution_case("absolutes.md", "- **Enforced by:** hook: `pii`", "- **Enforced by:** hook"),
        "`confidentiality`: a hook or a gate lists its checks"),
    "prose that lists a check": (
        constitution_case("absolutes.md", "- **Enforced by:** prose\n", "- **Enforced by:** prose: `pii`\n"),
        "`licences`: a hook or a gate lists its checks"),
    "a Derivation without a record id": (
        constitution_case("absolutes.md", "good day. [R1]", "good day."), "`secrets`: the Derivation does not end in"),
    "no prose": (
        constitution_case("engineering.md", "[R1]\n\n It says nothing special.\n", "[R1]\n"),
        "`no-shortcuts`: no prose"),
    "guardrails-hold marked hook": (
        constitution_case("absolutes.md", "prose; the hook denies", "hook: `destructive-command`; the hook denies"),
        "`guardrails-hold` is enforced by hook"),
    "a gate that drops a script": (
        constitution_case("engineering.md", "`freeze.sh`, `diff-coverage.sh`", "`freeze.sh`"),
        "`tests-are-evidence` is enforced by gate ['freeze.sh'], expected"),
    "a Derivation that names no record": (
        constitution_case("absolutes.md", "[R1]", "[R9]"), "the Derivation of `secrets` names R9"),
    "a record without an ISO date": (
        constitution_case("records.md", "R2 (2026-01-03)", "R2 (3 January)"), "is not `## R<n>"),
    "a record whose date does not exist": (
        constitution_case("records.md", "R2 (2026-01-03)", "R2 (2026-02-30)"), "R2 has no ISO date"),
    "records out of order": (
        constitution_case("records.md", "## R2 (", "## R1 ("), "R1 does not follow R1"),
    "a record without text": (
        constitution_case("records.md", "Second\n\nWhy.\n", "Second\n"), "R2 has no text"),
    "no Precedence section": (
        constitution_case("README.md", PRECEDENCE_HEADING, "## Order"), "README.md: no `## Precedence` section"),
    "no Preamble section": (
        constitution_case("README.md", PREAMBLE_HEADING, "## Opening"), "README.md: no `## Preamble` section"),
    "a sentence added to the preamble": (
        constitution_case("README.md", PREAMBLE[-1], f"{PREAMBLE[-1]} Be kind."), "README.md: the Preamble is not its 3"),
    "a workspace that no longer serves its hook": (
        constitution_case("absolutes.md", "hook: `stay-in-project`; the hook denies partly", "prose"),
        ["`workspace` is enforced by prose [], expected hook", f"the Enforced-by line of `workspace` does not say 'partly'"]),
    "a no-destruction that still lists stay-in-project": (
        constitution_case("absolutes.md", "`protect-history`, `destructive-command`",
                          "`protect-history`, `destructive-command`, `stay-in-project`"),
        "`no-destruction` is enforced by hook ['protect-history', 'destructive-command', 'stay-in-project'], expected"),
}
for sentence in PREAMBLE:
    BAD_CONSTITUTIONS[f"a preamble without {sentence!r}"] = (
        constitution_case("README.md", sentence, ""), "README.md: the Preamble is not its 3 sentences")
for needle in NOTES:
    BAD_CONSTITUTIONS[f"the notes on the precedence without {needle!r}"] = (
        constitution_case("README.md", needle, "x"), f"the notes on the precedence no longer say {needle!r}")
for name in ("licences", "hermetic-tests", "contracts-first", "measured-claims"):
    file = next(file for file, articles in ARTICLES.items() if name in articles)
    article = good_article(name, *ARTICLE_CHECKS[name])
    kind = ARTICLE_CHECKS[name][0]
    BAD_CONSTITUTIONS[f"{name} with a check"] = (
        constitution_case(file, article, article.replace(f"- **Enforced by:** {kind}", "- **Enforced by:** hook: `pii`")),
        f"`{name}` is enforced by hook ['pii'], expected {kind}")
for name in RETIRED_ARTICLES:
    BAD_CONSTITUTIONS[f"the retired article {name}"] = (
        constitution_case("absolutes.md", "## `honest-report`", good_article(name, "prose", []) + "\n## `honest-report`"),
        f"absolutes.md: an article `{name}` that is not on the list")
# An article named like a guard rule is also missing under its own name and not on the list.
BAD_CONSTITUTIONS["an article named `pii`"] = (
    constitution_case("absolutes.md", "## `confidentiality`", "## `pii`"),
    ["no article `confidentiality`", "an article `pii` that is not on the list", "an article is named `pii`, like a rule"])
for name, needles in ARTICLE_PROSE.items():
    file = next(file for file, articles in ARTICLES.items() if name in articles)
    for needle in needles:
        BAD_CONSTITUTIONS[f"{name} without {needle!r} in its prose"] = (
            constitution_case(file, needle, "x"), f"the prose of `{name}` does not say {needle!r}")
for name, needles in ARTICLE_NOTES.items():
    file = next(file for file, articles in ARTICLES.items() if name in articles)
    article = good_article(name, *ARTICLE_CHECKS[name])
    for needle in needles:
        BAD_CONSTITUTIONS[f"{name} without {needle!r} in its Enforced-by note"] = (
            constitution_case(file, article, article.replace(needle, "x", 1)),
            f"the Enforced-by line of `{name}` does not say {needle!r}")
for name, (kind, checks) in ARTICLE_CHECKS.items():
    if not checks:
        file = next(file for file, articles in ARTICLES.items() if name in articles)
        article = good_article(name, kind, checks)
        BAD_CONSTITUTIONS[f"{name} without the no-mechanical-check sentence"] = (
            constitution_case(file, article, article.replace(NO_MECHANICAL_CHECK, "It is checked.")),
            f"the prose of `{name}` does not say {NO_MECHANICAL_CHECK!r}")
for statement, needles in PRECEDENCE.items():
    BAD_CONSTITUTIONS[f"a precedence without: {statement}"] = (
        constitution_case("README.md", ". ".join(needles) + ".\n", ""), f"no longer states: {statement}")
    for needle in needles:
        BAD_CONSTITUTIONS[f"a precedence without {needle!r}"] = (
            constitution_case("README.md", needle, "x"), f"no longer states: {statement}")
# Assembled, so that this file holds none of them.
AT, SLASHES = "@", ":" + "//"
BAD_SHIPPED = {
    "a web address in a tier file": ("absolutes.md", f"See https{SLASHES}example.com/x.", "a web address"),
    "a web address without a scheme": ("README.md", "See www" + ".example.com for more.", "a web address"),
    "an email address in the records": ("records.md", f"Ask jane{AT}example.com.", "an email address"),
    "a home path in the register": ("register.json", '{"file": "/ho' + 'me/user/x"}', "a home-directory path"),
    "another system's home path": ("engineering.md", "Run /Use" + "rs/user/x.", "a home-directory path"),
    "a drive letter's home path": ("engineering.md", "Run C:\\Use" + "rs\\user.", "a home-directory path"),
    "a tilde path": ("engineering.md", "Edit `~" + "/.config`.", "a home-directory path"),
}

errors_before_constitution = len(errors)
if real_constitution is not None:
    good_shipped = {f"{CONSTITUTION_DIR}/{name}": text for name, text in GOOD_CONSTITUTION.items()}
    got = constitution_problems(GOOD_CONSTITUTION, GOOD_GUARD_NAMES) + shipped_text_problems(good_shipped)
    if got:
        fail(f"constitution check rejects valid texts: {got}")
    for case, (texts, expected) in BAD_CONSTITUTIONS.items():
        expect_problems("constitution check", case, constitution_problems(texts, GOOD_GUARD_NAMES), expected)
    for case, (name, line, kind) in BAD_SHIPPED.items():
        got = shipped_text_problems({**good_shipped, f"{CONSTITUTION_DIR}/{name}": f"first line\n{line}\n"})
        if got != [f"{CONSTITUTION_DIR}/{name}:2: holds {kind}"]:
            fail(f"shipped text check on {case}: expected one problem with the file, the line and the kind only, got {got}")
    for extra in (f"{CONSTITUTION_DIR}/more/notes.md", f"{SKILL_DIR}/SKILL.md"):
        got = problems_on_tree(lambda root: shipped_text_problems(shipped_texts(root)),
                               {**GOOD_CONSTITUTION_TREE, extra: f"Ask jane{AT}example.com.\n"})
        if got != [f"{extra}:1: holds an email address"]:
            fail(f"shipped text check on {extra}: expected one problem naming it, got {got}")
    amended = f"# Records\n\n## {AMENDMENT} (2026-01-02): Ten and ten\n\nIt corrects {' and '.join(CORRECTED)}.\n"
    if amendment_record_problems(amended):
        fail(f"amendment record check rejects a valid entry: {amendment_record_problems(amended)}")
    for case, old, new, expected in [("no entry", f"## {AMENDMENT} (", "## R9 (", f"no dated entry {AMENDMENT}"),
                                     ("an entry without an ISO date", "2026-01-02", "2 January", f"no dated entry {AMENDMENT}"),
                                     *(("an entry that names no " + name, name, "it", f"does not name {name}") for name in CORRECTED)]:
        expect_problems("amendment record check", case, amendment_record_problems(amended.replace(old, new)), expected)
    for problem in amendment_record_problems(real_constitution["records.md"]):
        fail(f"{CONSTITUTION_DIR}: {problem}")
    for problem in constitution_problems(real_constitution, real_guard_names):
        fail(f"{CONSTITUTION_DIR}: {problem}")
    for problem in shipped_text_problems(shipped_texts(ROOT)):
        fail(problem)
    if len(errors) == errors_before_constitution:
        ok(f"the constitution holds its {len(ARTICLE_CHECKS)} articles in the grammar, each with a dated record, and states "
           f"its preamble and precedence; nothing shipped there holds an address or a home path "
           f"({len(BAD_CONSTITUTIONS) + len(BAD_SHIPPED) + 2 + 2 + len(CORRECTED)} bad variants rejected)")


# With --base, an amendment leaves a trace: a Summary, a Limits or an Enforced-by line that changed, an
# article that moved to the other tier (which changes its rank and whom it binds), or a changed preamble or precedence (delivered whole, so any line of it counts), needs an entry records.md did
# not hold, and an entry it held is never edited or removed. The base is the commit the branch left, not
# the tip: a record added there since would read as one removed here.
AMENDED_LINE = re.compile(r"^- \*\*(Summary|Limits|Enforced by):\*\* ")


def article_lines(texts):
    """Article name -> the file of its tier, then its Summary, Limits and Enforced-by lines, read without
    judging the grammar, since the base may follow an older one."""
    found = {}
    for file in TIER_FILES.values():
        name = None
        for line in texts[file].splitlines():
            if line.startswith("## "):
                name = line.removeprefix("## ").strip("` ")
                found[name] = [file]
            elif name is not None and AMENDED_LINE.match(line):
                found[name].append(line.rstrip())
    return found


def front_section(texts, heading):
    """The text of a section of README.md, or None when it has none."""
    body = section([line.rstrip() for line in texts["README.md"].splitlines()], heading)
    return None if body is None else "\n".join(body).strip()


def amendment_problems(base, current):
    """Every amendment without a record and every record that changed between two versions of the
    constitution's texts; base is None when the base has no constitution."""
    if base is None:
        return []
    before, after = article_lines(base), article_lines(current)
    old, new = parse_records(base["records.md"])[0], parse_records(current["records.md"])[0]
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    problems = [f"records.md: {name} was in the base and is {'edited' if name in new else 'removed'}; add a new "
                "entry instead" for name, text in old.items() if new.get(name) != text]
    amended = [f"the tier, the Summary, the Limits or the Enforced-by line of {', '.join(f'`{name}`' for name in changed)}"] if changed else []
    amended += [f"the `{heading}` section of README.md" for heading in (PREAMBLE_HEADING, PRECEDENCE_HEADING)
                if front_section(base, heading) != front_section(current, heading)]
    if not new.keys() - old.keys():
        problems += [f"{what} differs from the base and records.md has no new entry" for what in amended]
    return problems


NEW_RECORD = "\n## R3 (2026-01-04): Third\n\nWhy.\n"


def with_record(texts):
    return {**texts, "records.md": texts["records.md"] + NEW_RECORD}


SUMMARY_CHANGED = constitution_case("absolutes.md", "The summary of secrets.", "Another summary.")
LIMITS_CHANGED = constitution_case("absolutes.md", "The limits of secrets.", "Other limits.")
# The precedence is delivered text as well, and a line added to it can waive every article at once.
PRECEDENCE_CHANGED = constitution_case("README.md", f"{PRECEDENCE_HEADING}\n\n",
                                       f"{PRECEDENCE_HEADING}\n\n- The lead may waive an engineering article.\n")
PREAMBLE_CHANGED = constitution_case("README.md", PREAMBLE[1], "They answer for some of it.")
MOVED = good_article("honest-report", *ARTICLE_CHECKS["honest-report"])
TIER_CHANGED = text_case(constitution_case("absolutes.md", f"{MOVED}\n", ""), "engineering.md",
                         "## `no-shortcuts`", f"{MOVED}\n## `no-shortcuts`")
GOOD_AMENDMENTS = {
    "a base without a constitution": (None, GOOD_CONSTITUTION),
    "nothing changed": (GOOD_CONSTITUTION, GOOD_CONSTITUTION),
    "a changed Summary with a new record": (GOOD_CONSTITUTION, with_record(SUMMARY_CHANGED)),
    "a changed Limits with a new record": (GOOD_CONSTITUTION, with_record(LIMITS_CHANGED)),
    "an article moved to the other tier with a new record": (GOOD_CONSTITUTION, with_record(TIER_CHANGED)),
    "changed prose": (GOOD_CONSTITUTION, constitution_case("absolutes.md", "It says", "It still says")),
    "a changed precedence with a new record": (GOOD_CONSTITUTION, with_record(PRECEDENCE_CHANGED)),
    "a changed preamble with a new record": (GOOD_CONSTITUTION, with_record(PREAMBLE_CHANGED)),
    "changed notes for people": (GOOD_CONSTITUTION, constitution_case("README.md", NOTES[0], f"Note. {NOTES[0]}")),
}
BAD_AMENDMENTS = {
    "a changed Summary without a record": (SUMMARY_CHANGED, "line of `secrets` differs from the base"),
    "a changed Limits without a record": (LIMITS_CHANGED, "line of `secrets` differs from the base"),
    "an article moved to the other tier without a record": (TIER_CHANGED, "line of `honest-report` differs from the base"),
    "a changed precedence without a record": (PRECEDENCE_CHANGED, "records.md has no new entry"),
    "an edited line of the precedence without a record": (
        constitution_case("README.md", "1. Absolutes, Conclave's", "1. At T2 and above, absolutes, Conclave's"),
        f"the `{PRECEDENCE_HEADING}` section of README.md differs"),
    "a changed preamble without a record": (PREAMBLE_CHANGED, f"the `{PREAMBLE_HEADING}` section of README.md differs"),
    "a removed preamble without a record": (
        constitution_case("README.md", f"{PREAMBLE_HEADING}\n", "## Opening\n"), f"the `{PREAMBLE_HEADING}` section of README.md differs"),
    "a changed Enforced-by line without a record": (
        constitution_case("engineering.md", "`freeze.sh`, `diff-coverage.sh`", "`freeze.sh`"),
        "line of `tests-are-evidence` differs from the base"),
    "a removed article without a record": (BAD_CONSTITUTIONS["a missing article"][0], "line of `user-decides` differs"),
    "an edited record": (
        with_record(constitution_case("records.md", "First\n\nWhy.", "First\n\nBecause.")), "R1 was in the base and is edited"),
    "a record whose date changed": (
        constitution_case("records.md", "2026-01-03", "2026-01-04"), "R2 was in the base and is edited"),
    "a removed record": (
        constitution_case("records.md", "\n## R2 (2026-01-03): Second\n\nWhy.\n", ""), "R2 was in the base and is removed"),
}


def git_in(root, *args, settings=None):
    """git run on the repository at root, whatever repository the environment points at; settings are
    GIT_* variables to set for this run."""
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")} | (settings or {})
    return subprocess.run(["git", *args], cwd=root, env=environment, capture_output=True, text=True)


def base_texts(root, ref, paths):
    """(texts, problems): the text of each of paths at the commit HEAD and ref have in common, without
    the paths it does not hold. Whatever git cannot answer is a problem, never an absent file."""
    common = git_in(root, "merge-base", ref, "HEAD")
    if common.returncode != 0:
        return {}, [f"cannot find the commit HEAD and {ref} have in common: {common.stderr.strip() or 'no common commit'}"]
    commit = common.stdout.strip()
    listed = git_in(root, "ls-tree", "-r", "--name-only", "-z", commit, "--", *paths)
    if listed.returncode != 0:
        return {}, [f"cannot list the files of {ref}: {listed.stderr.strip()}"]
    texts, problems = {}, []
    for path in filter(None, listed.stdout.split("\0")):
        shown = git_in(root, "show", f"{commit}:{path}")
        if shown.returncode != 0:
            problems.append(f"cannot read {path} at {ref}: {shown.stderr.strip()}")
        texts[path] = shown.stdout
    return texts, problems


CONSTITUTION_PATHS = {f"{CONSTITUTION_DIR}/{name}": name for name in CONSTITUTION_FILES if name.endswith(".md")}


def base_constitution(root, ref):
    """(texts by file name, problems); None for the texts when the base has no constitution."""
    texts, problems = base_texts(root, ref, list(CONSTITUTION_PATHS))
    if problems or not texts:
        return None, problems
    missing = [path for path in CONSTITUTION_PATHS if path not in texts]
    if missing:
        return None, [f"{', '.join(missing)}: missing at {ref}, which has the rest of the constitution"]
    return {CONSTITUTION_PATHS[path]: text for path, text in texts.items()}, []


def scratch_git(root, *args):
    """git on a scratch repository, without the developer's git configuration, whose hooks and settings
    are not for one."""
    return git_in(root, *args, settings={"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})


def base_reading_problems(root):
    """Every wrong answer of base_constitution on a scratch repository at root, whose base has no
    constitution at first and one that the working tree then changes."""
    def commit(files, message):
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text)
        for args in (["add", "-A"], ["-c", "user.name=Test", "-c", "user.email=test@example.com",
                                     "commit", "-q", "-m", message]):
            done = scratch_git(root, *args)
            if done.returncode != 0:
                return [f"git {args[-1]}: {done.stderr.strip()}"]
        return []

    scratch_git(root, "init", "-q", "-b", "main")
    problems = commit({"a.txt": "a\n"}, "one")
    got = base_constitution(root, "HEAD")
    if got != (None, []):
        problems.append(f"a base without a constitution: expected nothing to compare with, got {got}")
    problems += commit({path: GOOD_CONSTITUTION[name] for path, name in CONSTITUTION_PATHS.items()}, "two")
    scratch_git(root, "branch", "topic")
    problems += commit({f"{CONSTITUTION_DIR}/records.md": GOOD_CONSTITUTION["records.md"] + NEW_RECORD}, "three")
    scratch_git(root, "switch", "-q", "topic")
    (root / CONSTITUTION_DIR / "absolutes.md").write_text(SUMMARY_CHANGED["absolutes.md"])
    texts, unread = base_constitution(root, "main")
    if unread or texts != {name: GOOD_CONSTITUTION[name] for name in CONSTITUTION_PATHS.values()}:
        problems.append("a base that gained a record after the branch point: expected the texts of the branch point")
    if base_constitution(root, "no-such-ref")[1] == []:
        problems.append("a base ref that does not exist reads as a base without a constitution")
    return problems


def base_reading_with_hooks_problems(root):
    """The same on a scratch repository beside a home directory whose git configuration names a commit
    hook that refuses every commit: a developer's own hooks must not decide the result."""
    hook = root / "hooks" / "commit-msg"
    hook.chmod(0o755)
    (root / ".gitconfig").write_text(f'[core]\n\thooksPath = "{hook.parent.as_posix()}"\n')
    (root / "scratch").mkdir()
    with mock.patch.dict(os.environ, {"HOME": str(root)}):
        return base_reading_problems(root / "scratch")


errors_before_amendments = len(errors)
if real_constitution is not None:
    for case, (base, current) in GOOD_AMENDMENTS.items():
        if amendment_problems(base, current):
            fail(f"amendment check rejects {case}: {amendment_problems(base, current)}")
    for case, (current, expected) in BAD_AMENDMENTS.items():
        expect_problems("amendment check", case, amendment_problems(GOOD_CONSTITUTION, current), expected)
    for problem in problems_on_tree(base_reading_problems, {}):
        fail(f"reading the constitution at a base: {problem}")
    for problem in problems_on_tree(base_reading_with_hooks_problems, {"hooks/commit-msg": "#!/bin/sh\nexit 1\n"}):
        fail(f"reading the constitution at a base, with a commit hook in the user's git configuration: {problem}")
    if len(errors) == errors_before_amendments:
        ok(f"an amended article, preamble or precedence needs a new record and a record is never edited ({len(BAD_AMENDMENTS)} bad variants rejected)")


# Delivery. The text agents receive is one generated skill. Every agent file preloads it, and every
# carrier (the agent files, the skills that run without the lead, the constant of the three scripts)
# holds the rule that says what to do when it is not there. The skill and the carriers are read here
# without the tool's builder, so that a fault of the tool shows; then the tool is run on a copy of the
# tree. The harness fills in a `$` name in a skill file and runs an exclamation mark followed by a
# backticked command, so the generated text holds neither, but for the plugin directory in the rule.
SKILL_REL = f"{SKILL_DIR}/SKILL.md"
SKILL_MARKER = "Conclave constitution, version "
PRELOAD_ENTRY = "\nskills:\n  - conclave:constitution\n"
RULE_HEADING = "## Constitution"
PLUGIN_DIRECTORY = "${CLAUDE_PLUGIN_ROOT}"
RULE_TEXT_NEEDLES = {
    "how to recognise the text": "which starts `Conclave constitution, version`",
    "that it is not the text itself": "this section is not it",
    "that the text comes before any act": "It must be in your context before you act",
    "to load the skill by name first": "load the skill `conclave:constitution` before anything else",
    "to read the file otherwise": "or read the file `skills/constitution/SKILL.md`",
    "where the plugin is": f"in the Conclave plugin directory, `{PLUGIN_DIRECTORY}`",
    "where it is when the name is not filled in": "the directory is the one your task, or the skill you are running, gives",
    "when to stop": "When neither gives you the text, stop",
    "the fixed answer": "answer `Conclave constitution not loaded`",
    "to say what was tried": "say what you tried",
    "to do no work": "do no work",
}
# The rule itself, word for word. The carriers are compared with the tool's constant, so a sentence added
# there would reach them all and agree with itself; it is written a second time here to be compared with.
RULE_LINES = [
    "## Constitution",
    "",
    "The Conclave constitution binds you: a preamble, the precedence and the articles of two tiers, each article with "
    "its limits. It must be in your context before you act. You recognise it by its marker line, which starts "
    "`Conclave constitution, version` and ends in a version number, with those parts under it; this section is not it.",
    "",
    "When the marker line is not in your context, load the skill `conclave:constitution` before anything else, or read "
    "the file `skills/constitution/SKILL.md` in the Conclave plugin directory, `${CLAUDE_PLUGIN_ROOT}`; where that name "
    "is not filled in, the directory is the one your task, or the skill you are running, gives for the plugin. When "
    "neither gives you the text, stop: answer `Conclave constitution not loaded`, say what you tried, and do no work.",
]
WEB_ADDRESS = re.compile(r"\bwww\.|://")
HARNESS_TEXT = {"a `$`, which the harness fills in": re.compile(r"\$"),
                "an exclamation mark before a backtick, which the harness runs": re.compile("!`")}
SKILL_TEXT_FORBIDDEN = {"a path separator": re.compile(r"[/\\]"), "a web address": WEB_ADDRESS, **HARNESS_TEXT}
RULE_TEXT_FORBIDDEN = {"a version number": re.compile(r"\d+\.\d+"), "a web address": WEB_ADDRESS, **HARNESS_TEXT}
# A sentence shorter than this may well occur in two texts by chance.
PROSE_SENTENCE_MIN = 25


def frontmatter_of(text):
    """The frontmatter of a Markdown file, both `---` lines included, and what follows it; an empty
    string when there is none."""
    end = text.find("\n---\n", 3) + 5
    return (text[:end], text[end:]) if text.startswith("---\n") and end > 4 else ("", text)


def prose_sentences(article):
    sentences = (s.strip() for s in re.split(r"(?<=[.;:])\s+", " ".join(article.prose.split())))
    return [s for s in sentences if len(s) >= PROSE_SENTENCE_MIN]


def skill_problems(text, version, front, tiers):
    """Every way the constitution skill departs from its sources: version is the one of the manifests,
    front the text of README.md, tiers maps a tier's title to its articles."""
    head, body = frontmatter_of(text)
    problems = [f"its frontmatter does not say `{line}`" for line in ("name: constitution", "user-invocable: false")
                if line not in head.splitlines()]
    if "disable-model-invocation" in head:
        problems.append("its frontmatter forbids loading it by name")
    lines = body.split("\n")
    if lines[0] != f"{SKILL_MARKER}{version}":
        problems.append(f"the first line of its body is not `{SKILL_MARKER}{version}`")
    problems += [f"it holds {what}" for what, pattern in SKILL_TEXT_FORBIDDEN.items() if pattern.search(text)]
    headings = [line for line in lines if line.startswith("## ")]
    expected = [PRECEDENCE_HEADING, *(f"## {title}" for title in tiers)]
    if headings != expected:
        return problems + [f"its sections are {headings}, expected {expected}"]
    source = [line.rstrip() for line in front.splitlines()]
    copied = {"the preamble": (lines[1:lines.index(PRECEDENCE_HEADING)], PREAMBLE_HEADING),
              "the precedence": (section(lines, PRECEDENCE_HEADING), PRECEDENCE_HEADING)}
    problems += [f"it does not hold {what} as README.md states it" for what, (held, heading) in copied.items()
                 if "\n".join(held).strip() != "\n".join(section(source, heading) or []).strip()]
    for title, articles in tiers.items():
        held = [line for line in section(lines, f"## {title}") if line]
        wanted = {article.name: [f"- `{article.name}`: {article.summary}", f"  Limits: {article.limits}"]
                  for article in articles}
        wrong = [name for name, pair in wanted.items()
                 if held.count(pair[0]) != 1 or held[held.index(pair[0]) + 1:][:1] != pair[1:]]
        problems += [f"it does not hold the Summary and the Limits of `{name}` once, one under the other" for name in wrong]
        if not wrong and held != [line for pair in wanted.values() for line in pair]:
            problems.append(f"the articles under `## {title}` are out of order, or there is more than them")
        problems += [f"it holds a sentence of the prose of `{article.name}`" for article in articles
                     if any(sentence in body for sentence in prose_sentences(article))]
    return problems


def rule_problems(rule):
    """Everything the rule leaves out, and everything it holds that it must not."""
    problems = [] if rule.startswith(f"{RULE_HEADING}\n") else [f"the rule does not open with `{RULE_HEADING}`"]
    problems += [f"the rule does not say {what} (missing {needle!r})"
                 for what, needle in RULE_TEXT_NEEDLES.items() if needle not in rule]
    rest = rule.replace(PLUGIN_DIRECTORY, "", 1)
    return problems + [f"the rule holds {what}" for what, pattern in RULE_TEXT_FORBIDDEN.items() if pattern.search(rest)]


def rule_line_problems(lines):
    """Every line of the rule that is not the one RULE_LINES holds there."""
    if len(lines) != len(RULE_LINES):
        return [f"the rule has {len(lines)} lines, expected {len(RULE_LINES)}"]
    return [f"line {number} of the rule is not the agreed text: {line!r}"
            for number, (line, agreed) in enumerate(zip(lines, RULE_LINES), 1) if line != agreed]


def marked_text(text, markers):
    """The lines between the one pair of marker lines, or None."""
    lines = text.split("\n")
    begin, end = markers
    if lines.count(begin) != 1 or lines.count(end) != 1 or lines.index(begin) > lines.index(end):
        return None
    return lines[lines.index(begin) + 1:lines.index(end)]


def constant_of(text):
    """The text the constant of a workflow script evaluates to, or None when it is not the one array of
    strings, joined by line feeds, between the markers."""
    lines = marked_text(text, render.SCRIPT_MARKERS)
    if lines is None or lines[:1] != ["const CONSTITUTION = ["] or lines[-1:] != ["].join('\\n')"]:
        return None
    try:
        return "\n".join(json.loads(line.strip().removesuffix(",")) for line in lines[1:-1])
    except (json.JSONDecodeError, TypeError):
        return None


def carrier_problems(files, rule):
    """Every carrier (path -> text) that does not hold the rule once, and every agent file that does not
    preload the skill."""
    problems = []
    for rel, text in files.items():
        if rel.endswith(".js"):
            if constant_of(text) != rule:
                problems.append(f"{rel}: the constant does not evaluate to the rule")
            continue
        held = marked_text(text, render.MARKDOWN_MARKERS)
        if held is None or "\n".join(held) != rule or text.count(rule) != 1:
            problems.append(f"{rel}: does not hold the rule once, between its markers")
        if rel.startswith("plugins/conclave/agents/"):
            head = frontmatter_of(text)[0]
            if head.count(PRELOAD_ENTRY) != 1 or len(re.findall(r"^\W?skills\b", head, re.M)) != 1 \
                    or re.search(re.escape(PRELOAD_ENTRY) + r"(?:\s|-(?!--\n))", head):
                problems.append(f"{rel}: its frontmatter does not preload conclave:constitution")
    return problems


def article_text_problems(files, front, articles):
    """Every file (path -> text) that holds a Summary, a Limits, a line of the precedence or an entry of
    an article list, which only the constitution skill and its sources hold."""
    names = "|".join(re.escape(name) for name in [*(article.name for article in articles), *RETIRED_ARTICLES])
    listed = re.compile(rf"^\W*- `({names})`: ", re.M)
    said = {f"the Summary of `{article.name}`": article.summary for article in articles}
    said |= {f"the Limits of `{article.name}`": article.limits for article in articles if article.limits != "(none)"}
    precedence = [line for line in section([line.rstrip() for line in front.splitlines()], PRECEDENCE_HEADING) or [] if line]
    problems = []
    for rel, text in files.items():
        held = [what for what, line in said.items() if line in text or json.dumps(line, ensure_ascii=False)[1:-1] in text]
        held += ["a line of the precedence"] if any(line in text for line in precedence) else []
        held += ["an article list"] if listed.search(text) else []
        if held:
            problems.append(f"{rel}: holds {', '.join(held)}; only the constitution skill does")
    return problems


def lead_rule_problems(lead_text):
    """A problem when lead.md has the rule below the rules of the lead, which cite the articles."""
    lines = [line.rstrip() for line in lead_text.splitlines()]
    if RULE_HEADING not in lines:
        return [f"{LEAD_REL}: no `{RULE_HEADING}` block"]
    if RULES_HEADING in lines and lines.index(RULE_HEADING) > lines.index(RULES_HEADING):
        return [f"{LEAD_REL}: the `{RULE_HEADING}` block comes after `{RULES_HEADING}`, whose rules cite the articles"]
    return []


# The skills that run without the lead; any other skill the user can invoke reads lead.md, which
# holds the rule.
LEADLESS_SKILLS = ["review", "audit", "release", "init"]


def user_invocable(skill_text):
    """Whether the harness offers a skill to the user: always, unless its frontmatter says false."""
    return "user-invocable: false" not in frontmatter_of(skill_text)[0].splitlines()


def skill_rule_problems(skills, rule):
    """Every user-invocable skill (name -> text of its SKILL.md) that does not send the session to the
    constitution."""
    problems = [f"skills/{name}/SKILL.md: missing" for name in LEADLESS_SKILLS if name not in skills]
    for name, text in skills.items():
        if not user_invocable(text) or rule in text:
            continue
        if name in LEADLESS_SKILLS:
            problems.append(f"skills/{name}/SKILL.md: does not hold the rule, and the lead's does not cover it")
        elif f"/{LEAD_REL}`" not in text:
            problems.append(f"skills/{name}/SKILL.md: neither holds the rule nor reads {LEAD_REL}")
    return problems


def run_render(root, *args):
    """(exit code, lines of stdout, stderr) of the render tool on the tree at root."""
    done = subprocess.run([sys.executable, "-I", str(ROOT / RENDER_REL), "--root", str(root), *args],
                          capture_output=True, text=True)
    return done.returncode, done.stdout.splitlines(), done.stderr


def delivery_problems(root):
    """Every wrong answer of the render tool on the copy of the tree at root."""
    problems = []

    def files():
        return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}

    def put(rel, text):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(text.encode())

    def expect_run(case, args, code, lines=None):
        got = run_render(root, *args)
        if got[0] != code or (lines is not None and got[1] != lines):
            problems.append(f"{case}: expected exit {code}{'' if lines is None else f' and {lines}'}, got {got}")
        return got

    def refused(case, *args):
        """Exit 2 with a reason, which is returned, and not one byte written."""
        before = files()
        reason = expect_run(case, list(args), 2, [])[2].strip()
        if not reason:
            problems.append(f"{case}: refused without a reason")
        if files() != before:
            problems.append(f"{case}: refused, but a file changed")
        return reason

    expect_run("rendering a copy of the tree", [], 0)
    if problems:
        return problems  # every case below starts from a rendered tree
    clean = {rel: data.decode() for rel, data in files().items()}

    def back(case, *changed):
        """The files changed for a case are put back, and nothing else may differ."""
        for rel in changed:
            put(rel, clean[rel])
        if differing := sorted(rel for rel, data in files().items() if clean.get(rel, "").encode() != data):
            problems.append(f"{case}: also changed {differing}")

    expect_run("checking a rendered tree", ["--check"], 0, [])
    expect_run("rendering twice", [], 0, [])
    back("rendering twice")

    # An amended article and a release change the skill and no carrier.
    source, readme = f"{CONSTITUTION_DIR}/absolutes.md", render.FRONT_SOURCE
    first = render.parse_tier(clean[source])[0][0]
    manifests = [render.PLUGIN_MANIFEST, render.MARKETPLACE]
    released = json.loads(clean[render.PLUGIN_MANIFEST])["version"]
    bumped = {rel: clean[rel].replace(f'"version": "{released}"', '"version": "9.8.7"') for rel in manifests}
    amended = {
        "a Summary edited": ({source: clean[source].replace(first.summary, 'Never hold a "secret" \\1 \\n.', 1)},
                             'Never hold a "secret" \\1 \\n.'),
        "a Limits edited": ({source: clean[source].replace(first.limits, "Other limits.", 1)}, "  Limits: Other limits.\n"),
        "the version bumped in both manifests": (bumped, f"---\n{SKILL_MARKER}9.8.7\n"),
        "a line of the skill edited by hand": ({SKILL_REL: clean[SKILL_REL].replace(first.summary, "Seldom.")}, first.summary),
    }
    for case, (edited, shown) in amended.items():
        for rel, text in edited.items():
            put(rel, text)
        before = files()
        expect_run(f"{case} and not rendered", ["--check"], 1, [f"stale: {SKILL_REL}"])
        if files() != before:
            problems.append(f"{case}: --check wrote to a file")
        expect_run(f"rendering after {case}", [], 0, [f"rendered: {SKILL_REL}"])
        expect_run(f"checking after {case} was rendered", ["--check"], 0, [])
        if shown not in (root / SKILL_REL).read_text():
            problems.append(f"{case}: the rendered skill does not show {shown!r}")
        back(case, SKILL_REL, *edited)

    (root / SKILL_REL).unlink()
    expect_run("no skill", ["--check"], 1, [f"no skill: {SKILL_REL}"])
    (root / SKILL_REL).parent.rmdir()
    expect_run("rendering without a skill", [], 0, [f"rendered: {SKILL_REL}"])
    back("rendering without a skill")

    # Sources the tool refuses, in both modes, before it writes anything.
    preamble, precedence = PREAMBLE_HEADING, PRECEDENCE_HEADING
    refusals = {
        "manifests that carry two versions": {manifests[1]: bumped[manifests[1]]},
        "a manifest that is not JSON": {manifests[0]: "{"},
        "a manifest without a version": {manifests[0]: clean[manifests[0]].replace('"version"', '"release"')},
        "manifests whose version is no version": {rel: text.replace("9.8.7", "$next") for rel, text in bumped.items()},
        "no manifest": {manifests[1]: None},
        "no Summary": {source: clean[source].replace(f"- **Summary:** {first.summary}\n", "", 1)},
        "no Limits": {source: clean[source].replace(f"- **Limits:** {first.limits}\n", "", 1)},
        "a missing source": {source: None},
        "a tier without an article": {source: "# Absolutes\n\nWhom they bind.\n"},
        "a check without its backticks": {source: clean[source].replace("- **Enforced by:** hook: `", "- **Enforced by:** hook: ", 1)},
        "no Preamble section": {readme: clean[readme].replace(f"{preamble}\n", "## Opening\n")},
        "an empty Preamble section": {readme: clean[readme].replace(" ".join(PREAMBLE), "")},
        "no Precedence section": {readme: clean[readme].replace(f"{precedence}\n", "## Order\n")},
        "two Precedence sections": {readme: f"{clean[readme]}\n{precedence}\n"},
    }
    for what, unsafe in UNSAFE_TEXTS.items():
        refusals |= {
            f"a Summary with {what}": {source: clean[source].replace(first.summary, unsafe, 1)},
            f"a Limits with {what}": {source: clean[source].replace(first.limits, unsafe, 1)},
            f"a preamble with {what}": {readme: clean[readme].replace(PREAMBLE[1], unsafe, 1)},
            f"a precedence with {what}": {readme: clean[readme].replace(f"{precedence}\n", f"{precedence}\n\n{unsafe}\n", 1)},
        }
    for case, edited in refusals.items():
        for rel, text in edited.items():
            if text is None:
                (root / rel).unlink()
            else:
                put(rel, text)
        for reason in (refused(case), refused(f"{case}, with --check", "--check")):
            if not any(rel in reason for rel in edited):
                problems.append(f"{case}: the message does not name {' or '.join(edited)}: {reason}")
        back(case, *edited)

    # The preload entry of an agent file.
    carriers = [rel for rel in render.targets(root) if rel != SKILL_REL]
    agent, skill, script = carriers[0], render.SKILLS[0], render.SCRIPTS[0]
    put(agent, clean[agent].replace(PRELOAD_ENTRY, "\n", 1))
    expect_run("an agent file without the preload", ["--check"], 1, [f"no preload: {agent}"])
    expect_run("rendering an agent file without the preload", [], 0, [f"rendered: {agent}"])
    back("rendering an agent file without the preload")
    for case, value in {"another skill": "\nskills:\n  - conclave:other\n", "the skill on the line of the key":
                        "\nskills: conclave:constitution\n", "a second skill": f"{PRELOAD_ENTRY}  - conclave:other\n",
                        "the key twice": f"{PRELOAD_ENTRY}skills: x\n"}.items():
        put(agent, clean[agent].replace(PRELOAD_ENTRY, value, 1))
        expect_run(f"a `skills` key with {case}", ["--check"], 1, [f"no preload: {agent}"])
        refused(f"rendering a `skills` key with {case}")
    put(agent, frontmatter_of(clean[agent])[1])
    refused("an agent file without a frontmatter")
    back("an agent file without a frontmatter", agent)

    # The rule in each kind of carrier.
    for rel in (agent, skill, script):
        begin, end = render.SCRIPT_MARKERS if rel in render.SCRIPTS else render.MARKDOWN_MARKERS
        text = clean[rel]
        region = text[text.index(f"{begin}\n"):text.index(f"{end}\n") + len(end) + 1]
        put(rel, text.replace(region if rel in render.SCRIPTS else region + "\n", ""))
        expect_run(f"{rel} without a block", ["--check"], 1, [f"no block: {rel}"])
        expect_run(f"rendering {rel} without a block", [], 0, [f"rendered: {rel}"])
        back(f"rendering {rel} without a block")
        put(rel, text.replace(region, region + region))
        expect_run(f"{rel} with two blocks", ["--check"], 1, [f"two blocks: {rel}"])
        refused(f"rendering {rel} with two blocks")
        put(rel, text.replace("do no work", "do little work", 1))
        expect_run(f"{rel} edited by hand", ["--check"], 1, [f"stale: {rel}"])
        expect_run(f"rendering {rel} edited by hand", [], 0, [f"rendered: {rel}"])
        back(f"rendering {rel} edited by hand")
        put(rel, text.replace(f"{end}\n", "", 1))
        expect_run(f"{rel} without its last marker", ["--check"], 1, [f"stale: {rel}"])
        refused(f"rendering {rel} without its last marker")
        back(f"rendering {rel} without its last marker", rel)

    # Carriers that hold another text between the markers, as those of the earlier delivery did: only
    # that text changes. The second write fails first, and a further run completes the work.
    for rel in carriers:
        put(rel, "\n".join(line if line not in render.RULE[2:3] and json.dumps(render.RULE[2]) not in line
                           else "- `secrets`: Never hold a secret." for line in clean[rel].split("\n")))
    expect_run("carriers of the earlier text", ["--check"], 1, [f"stale: {rel}" for rel in carriers])
    replace, replaced = render.replace_file, []

    def fail_on_the_second(path, text):
        if replaced:
            raise PermissionError("no write")
        replaced.append(path)
        replace(path, text)

    before = files()
    said = io.StringIO()
    render.replace_file = fail_on_the_second
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(said):
            code = render.main(["--root", str(root)])
    finally:
        render.replace_file = replace
    if code != 2 or f"stopped while writing {carriers[1]} (copies written so far: 1)" not in said.getvalue():
        problems.append(f"an error while writing: expected exit 2 and what was written, got {code}, {said.getvalue()!r}")
    if [rel for rel, data in files().items() if data != before[rel]] != carriers[:1]:
        problems.append("an error while writing: the copies written are not the ones the message counts")
    expect_run("the run after an error while writing", [], 0, [f"rendered: {rel}" for rel in carriers[1:]])
    back("rendering carriers of the earlier text")

    # A carrier that vanishes between the two passes is an error with its reason, never a traceback.
    gone = carriers[-1]
    put(agent, clean[agent].replace("do no work", "do little work", 1))

    def remove_another(path, text):
        replace(path, text)
        (root / gone).unlink()

    said, code = io.StringIO(), None
    render.replace_file = remove_another
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(said):
            code = render.main(["--root", str(root)])
    except (TypeError, AttributeError) as error:
        problems.append(f"a carrier that vanishes while others are written: {type(error).__name__}: {error}")
    finally:
        render.replace_file = replace
    if code != 2 or f"stopped while writing {gone} (copies written so far: 1)" not in said.getvalue():
        problems.append(f"a carrier that vanishes: expected exit 2 and what was written, got {code}, {said.getvalue()!r}")
    back("a carrier that vanishes", gone)

    # The last target is refused while the first ones wait to be written: they are not written either.
    last, late = carriers[-1], {SKILL_REL: "Old text.\n", agent: clean[agent].replace("do no work", "do little work", 1)}
    for rel, text in {**late, last: clean[last].replace(render.SCRIPT_MARKERS[1], "", 1)}.items():
        put(rel, text)
    if last not in (reason := refused("a last target that is refused after others that would change")):
        problems.append(f"a last target that is refused: the message does not name {last}: {reason}")
    back("a last target that is refused", last, *late)

    put(script, clean[script][:clean[script].index(render.SCRIPT_MARKERS[0])])
    refused("a script without a block and without the line to place it before")
    back("a script without a place for the block", script)
    for rel in (agent, SKILL_REL):
        elsewhere = root / "elsewhere.md"
        (root / rel).rename(elsewhere)
        (root / rel).symlink_to(elsewhere)
        refused(f"{rel} as a symbolic link")
        (root / rel).unlink()
        elsewhere.rename(root / rel)
    # A directory of carriers that leads out of the repository, whose files are no links themselves.
    with tempfile.TemporaryDirectory() as outside:
        moved = Path(outside) / "agents"
        put(agent, clean[agent].replace("do no work", "do little work", 1))
        shutil.move(root / render.AGENTS, moved)
        (root / render.AGENTS).symlink_to(moved)
        held = {path.name: path.read_bytes() for path in moved.iterdir()}
        if agent not in (reason := refused("a directory of carriers that is a symbolic link")):
            problems.append(f"a directory of carriers that is a symbolic link: the message does not name {agent}: {reason}")
        if {path.name: path.read_bytes() for path in moved.iterdir()} != held:
            problems.append("a directory of carriers that is a symbolic link: a file outside the repository changed")
        (root / render.AGENTS).unlink()
        shutil.move(moved, root / render.AGENTS)
    back("a directory of carriers that is a symbolic link", agent)

    put(skill, clean[skill].replace("\n", "\r\n"))
    if "carriage return" not in (reason := refused("a carrier with carriage returns")) or skill not in reason:
        problems.append(f"a carrier with carriage returns: the message does not say so of {skill}: {reason}")
    back("a carrier with carriage returns", skill)

    for rel in (agent, SKILL_REL, source, manifests[0]):
        (root / rel).write_bytes(clean[rel].encode() + b"\xe9")
        for reason in (refused(f"{rel} that is not UTF-8"), refused(f"{rel} that is not UTF-8, with --check", "--check")):
            if f"{rel}: not UTF-8" not in reason:
                problems.append(f"{rel} that is not UTF-8: the message does not say so of the file: {reason}")
        back(f"{rel} that is not UTF-8", rel)

    # A write keeps the mode of the file, gives a new one that all can read, and leaves nothing behind
    # when it fails.
    def mode_of(rel):
        return (root / rel).stat().st_mode & 0o777

    (root / SKILL_REL).unlink()
    put(agent, clean[agent].replace("do no work", "do little work", 1))
    (root / agent).chmod(0o750)
    expect_run("rendering a file with a mode of its own", [], 0, [f"rendered: {SKILL_REL}", f"rendered: {agent}"])
    if (mode_of(agent), mode_of(SKILL_REL)) != (0o750, 0o644):
        problems.append(f"the modes after a write: expected 750 and 644, got {mode_of(agent):o} and {mode_of(SKILL_REL):o}")
    back("rendering a file with a mode of its own")
    put(agent, clean[agent].replace("do no work", "do little work", 1))
    before, said = files(), io.StringIO()
    with (mock.patch.object(render.os, "replace", side_effect=PermissionError("no write")),
          contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(said)):
        code = render.main(["--root", str(root)])
    if code != 2 or f"stopped while writing {agent} (copies written so far: 0)" not in said.getvalue():
        problems.append(f"a file that cannot be replaced: expected exit 2 and what was written, got {code}, {said.getvalue()!r}")
    if files() != before:
        problems.append(f"a file that cannot be replaced: left {sorted(set(files()) - set(before))} behind, or changed a file")
    back("a file that cannot be replaced", agent)
    expect_run("an unknown argument", ["--force"], 2, [])
    return problems


GOOD_RULE = "\n".join([RULE_HEADING, "", ". ".join(RULE_TEXT_NEEDLES.values()) + "."])
BAD_RULE_TEXTS = {
    **{f"no word on {what}": (GOOD_RULE.replace(needle, "x"), f"the rule does not say {what} ")
       for what, needle in RULE_TEXT_NEEDLES.items()},
    "no heading": (GOOD_RULE.replace(RULE_HEADING, "## Rules"), "does not open with"),
    "a version number": (GOOD_RULE + " It is version 0.5.", "a version number"),
    "another `$`": (GOOD_RULE + " $ARGUMENTS", "a `$`"),
    "the plugin directory twice": (GOOD_RULE + f" {PLUGIN_DIRECTORY}", "a `$`"),
    "a command a skill would run": (GOOD_RULE + " !`ls`", "an exclamation mark"),
    "a web address": (GOOD_RULE + " See www" + ".example.com.", "a web address"),
}
BAD_RULE_LINES = {
    "a sentence added at the end": ([*RULE_LINES[:-1], RULE_LINES[-1] + " A small task may go on without it."], "line 5 of the rule"),
    "a word changed": ([line.replace("must be in", "should be in") for line in RULE_LINES], "line 3 of the rule"),
    "a line added": ([*RULE_LINES, "A small task may go on without it."], "the rule has 6 lines, expected 5"),
}
GOOD_SKILL_TIERS = {title: render.parse_tier(GOOD_CONSTITUTION[name])[0] for title, name in TIER_FILES.items()} if render else {}
GOOD_ALL_ARTICLES = [article for articles in GOOD_SKILL_TIERS.values() for article in articles]
GOOD_FRONT = GOOD_CONSTITUTION["README.md"]
GOOD_PRECEDENCE = "\n".join(section(GOOD_FRONT.splitlines(), PRECEDENCE_HEADING)).strip()
GOOD_SKILL = "\n".join([
    "---", "name: constitution", "description: The rules.", "user-invocable: false", "---", f"{SKILL_MARKER}1.2.3", "",
    " ".join(PREAMBLE), "", PRECEDENCE_HEADING, "", GOOD_PRECEDENCE,
    *(line for title, articles in GOOD_SKILL_TIERS.items() for line in [
        "", f"## {title}", "", *(line for a in articles for line in (f"- `{a.name}`: {a.summary}", f"  Limits: {a.limits}"))]),
    ""])
SECRETS_PAIR = "- `secrets`: The summary of secrets.\n  Limits: The limits of secrets.\n"
NEXT_PAIR = SECRETS_PAIR.replace("secrets", "confidentiality")
SECRETS_LOST = "the Summary and the Limits of `secrets`"
BAD_SKILL_TEXTS = {
    "a missing article": (SECRETS_PAIR, "", SECRETS_LOST),
    "an article twice": (SECRETS_PAIR, SECRETS_PAIR * 2, SECRETS_LOST),
    "a Limits dropped": ("  Limits: The limits of secrets.\n", "", SECRETS_LOST),
    "a Summary edited": ("The summary of secrets.", "Another summary.", SECRETS_LOST),
    "a line after the articles": ("\n## Engineering\n", "- Be kind.\n\n## Engineering\n", "out of order, or there is more"),
    "two articles swapped": (SECRETS_PAIR + NEXT_PAIR, NEXT_PAIR + SECRETS_PAIR, "out of order, or there is more"),
    "a sentence of an article's prose": ("\n## Engineering\n", f"{NO_MECHANICAL_CHECK}\n\n## Engineering\n", [
        "under `## Absolutes` are out of order, or there is more",
        *(f"a sentence of the prose of `{name}`" for name, (_, checks) in ARTICLE_CHECKS.items() if not checks)]),
    "a stale version": ("version 1.2.3", "version 1.2.2", "the first line of its body is not"),
    "the marker below the first line": (f"{SKILL_MARKER}1.2.3\n", f"Read this.\n{SKILL_MARKER}1.2.3\n", [
        "the first line of its body is not", "does not hold the preamble"]),
    "a skill the user can invoke": ("user-invocable: false", "user-invocable: true", "does not say `user-invocable: false`"),
    "a skill that cannot be loaded by name": (
        "user-invocable: false", "user-invocable: false\ndisable-model-invocation: true", "forbids loading it by name"),
    "a sentence of the preamble changed": (PREAMBLE[1], "Nobody answers for you.", "does not hold the preamble"),
    "a line of the precedence dropped": (". ".join(PRECEDENCE["no waiver, and what remains possible"]) + ".\n", "",
                                         "does not hold the precedence"),
    "a tier under another title": ("## Engineering\n", "## Others\n", "its sections are"),
    "a path": ("The rules.", "The rules of plugins/x.md.", "it holds a path separator"),
    "a web address": ("The rules.", "See www" + ".example.com.", "it holds a web address"),
    "a `$`": ("The rules.", "$ARGUMENTS", "it holds a `$`"),
    "a command": ("The rules.", "!`ls`", "it holds an exclamation mark"),
}


def carrier(kind, rule=GOOD_RULE):
    """A file of one kind that carries rule as the tool writes it."""
    begin, end = (render.SCRIPT_MARKERS if kind == "script" else render.MARKDOWN_MARKERS)
    if kind == "script":
        lines = "".join(f"  {json.dumps(line, ensure_ascii=False)},\n" for line in rule.split("\n"))
        return f"const a = 1\n{begin}\nconst CONSTITUTION = [\n{lines}].join('\\n')\n{end}\nconst b = 2\n"
    head = f"---\nname: x{PRELOAD_ENTRY if kind == 'agent' else chr(10)}---\n"
    return f"{head}You work.\n\n{begin}\n{rule}\n{end}\n\n## Steps\n\nOne.\n"


AGENT_X, SKILL_X, SCRIPT_X = "plugins/conclave/agents/x.md", "plugins/conclave/skills/x/SKILL.md", "plugins/conclave/workflows/x.js"
GOOD_CARRIERS = {AGENT_X: carrier("agent"), SKILL_X: carrier("skill"), SCRIPT_X: carrier("script")} if render else {}
NOT_HELD, NOT_PRELOADED = "does not hold the rule once", "does not preload conclave:constitution"
BAD_CARRIERS = {
    **{f"{rel} with one word edited": (rel, "do no work", "do little work", "does not evaluate" if rel == SCRIPT_X else NOT_HELD)
       for rel in GOOD_CARRIERS},
    "an agent file without markers": (AGENT_X, "<!-- constitution:begin (generated; do not edit) -->\n", "", NOT_HELD),
    "an agent file that holds the rule twice": (AGENT_X, "One.\n", f"{GOOD_RULE}\n", NOT_HELD),
    "a script whose constant is no array of strings": (SCRIPT_X, '  "",\n', "  a(),\n", "does not evaluate"),
    "a script without the constant": (SCRIPT_X, "const CONSTITUTION", "const OTHER", "does not evaluate"),
    "an agent file without the preload": (AGENT_X, PRELOAD_ENTRY, "\n", NOT_PRELOADED),
    "an agent file that preloads another skill": (AGENT_X, "- conclave:constitution", "- conclave:other", NOT_PRELOADED),
    "an agent file that preloads a second skill": (AGENT_X, PRELOAD_ENTRY, f"{PRELOAD_ENTRY}  - conclave:other\n", NOT_PRELOADED),
    "an agent file that names the skill in its body": (
        AGENT_X, f"{PRELOAD_ENTRY}---\n", f"\n---{PRELOAD_ENTRY}", NOT_PRELOADED),
}
GOOD_OTHERS = {AGENT_X: "- `secrets` is an article. Limits: (none)\n", SCRIPT_X: "const a = 'rule 4 cites `workspace`'\n"}
EARLIER_BLOCK = "\n".join(["## Constitution", "", "Highest first:", "", "Absolutes:", "- `secrets`: Never hold a secret.",
                           f"- `{RETIRED_ARTICLES[0]}`: No personal information."])
BAD_OTHERS = {
    "an agent file that still carries the earlier block": (AGENT_X, carrier("agent", EARLIER_BLOCK) if render else "", "an article list"),
    "a script that still carries the earlier block": (SCRIPT_X, carrier("script", EARLIER_BLOCK) if render else "", "an article list"),
    "a Summary": (AGENT_X, "Remember: The summary of secrets.", "the Summary of `secrets`"),
    "a Limits": (SKILL_X, "The limits of workspace.", "the Limits of `workspace`"),
    "a line of the precedence": (SCRIPT_X, f"// {GOOD_PRECEDENCE.splitlines()[0]}", "a line of the precedence"),
}
INVOCABLE = "---\nuser-invocable: true\n---\n"
GOOD_SKILLS = {**{name: f"{INVOCABLE}{GOOD_RULE}\n" for name in LEADLESS_SKILLS},
               "plan": f"{INVOCABLE}Read `${{CLAUDE_PLUGIN_ROOT}}/{LEAD_REL}` first.\n", "stack-x": "---\nname: x\nuser-invocable: false\n---\n"}
BAD_SKILLS = {
    **{f"{name} without the rule": ({**GOOD_SKILLS, name: f"{INVOCABLE}Read `x/{LEAD_REL}`.\n"},
                                    f"skills/{name}/SKILL.md: does not hold the rule") for name in LEADLESS_SKILLS},
    "a skill that neither holds the rule nor reads the lead": (
        {**GOOD_SKILLS, "deploy": f"{INVOCABLE}Deploy it.\n"}, "skills/deploy/SKILL.md: neither holds"),
    # the harness offers a skill to the user unless the key says false
    "a skill without the key, which the user can invoke": (
        {**GOOD_SKILLS, "deploy": "---\nname: deploy\n---\nDeploy it.\n"}, "skills/deploy/SKILL.md: neither holds"),
    "a skill that says false only in its body": (
        {**GOOD_SKILLS, "deploy": "---\nname: deploy\n---\nuser-invocable: false\n"}, "skills/deploy/SKILL.md: neither holds"),
    "a skill of the four that is gone": (
        {name: text for name, text in GOOD_SKILLS.items() if name != "audit"}, "skills/audit/SKILL.md: missing"),
}
GOOD_LEAD_RULE = f"You lead.\n\n{RULE_HEADING}\n\nLoad it.\n\n{RULES_HEADING}\n\n1. **Plan first.** x\n"
BAD_LEAD_RULES = {
    "the block below the rules": (f"{RULES_HEADING}\n\n1. x\n\n{RULE_HEADING}\n", "comes after `## Rules`"),
    "no block": (f"{RULES_HEADING}\n\n1. x\n", f"no `{RULE_HEADING}` block"),
}


def delivery_tree():
    """The files the render tool reads and writes, path -> text, as they are in this repository."""
    paths = [*(f"{CONSTITUTION_DIR}/{name}" for name in CONSTITUTION_FILES), render.PLUGIN_MANIFEST, render.MARKETPLACE,
             *render.targets(ROOT)]
    return {rel: (ROOT / rel).read_text() for rel in paths if (ROOT / rel).is_file()}


def unrenderable_trees():
    """Case -> (path, the tree with that file broken so that the render tool refuses to write)."""
    tree = delivery_tree()
    agent, script = f"{render.AGENTS}/architect.md", render.SCRIPTS[0]
    edits = {
        "an agent file without its last marker": (agent, f"{render.MARKDOWN_MARKERS[1]}\n", ""),
        "a script without its last marker": (script, f"{render.SCRIPT_MARKERS[1]}\n", ""),
        "an agent file that preloads another skill": (agent, PRELOAD_ENTRY, "\nskills:\n  - conclave:other\n"),
        "an agent file whose frontmatter does not open": (agent, "---\n", ""),
    }
    return {case: (rel, {**tree, rel: tree[rel].replace(old, new, 1)}) for case, (rel, old, new) in edits.items()}


errors_before_delivery = len(errors)
if real_constitution is not None:
    got = (skill_problems(GOOD_SKILL, "1.2.3", GOOD_FRONT, GOOD_SKILL_TIERS) + rule_problems(GOOD_RULE)
           + rule_problems("\n".join(RULE_LINES)) + rule_line_problems(RULE_LINES)
           + carrier_problems(GOOD_CARRIERS, GOOD_RULE) + lead_rule_problems(GOOD_LEAD_RULE)
           + skill_rule_problems(GOOD_SKILLS, GOOD_RULE) + article_text_problems(GOOD_OTHERS, GOOD_FRONT, GOOD_ALL_ARTICLES))
    if got:
        fail(f"delivery checks reject valid texts: {got}")
    for case, (old, new, expected) in BAD_SKILL_TEXTS.items():
        text = text_case({"skill": GOOD_SKILL}, "skill", old, new)["skill"]
        expect_problems("constitution skill check", case, skill_problems(text, "1.2.3", GOOD_FRONT, GOOD_SKILL_TIERS), expected)
    for case, (text, expected) in BAD_RULE_TEXTS.items():
        expect_problems("rule text check", case, rule_problems(text), expected)
    for case, (rule_lines, expected) in BAD_RULE_LINES.items():
        expect_problems("rule wording check", case, rule_line_problems(rule_lines), expected)
    for case, (rel, old, new, expected) in BAD_CARRIERS.items():
        expect_problems("carrier check", case, carrier_problems(text_case(GOOD_CARRIERS, rel, old, new), GOOD_RULE), f"{rel}: ")
        expect_problems("carrier check", case, carrier_problems(text_case(GOOD_CARRIERS, rel, old, new), GOOD_RULE), expected)
    for case, (rel, text, expected) in BAD_OTHERS.items():
        expect_problems("article text check", case,
                        article_text_problems({**GOOD_OTHERS, rel: text}, GOOD_FRONT, GOOD_ALL_ARTICLES), f"{rel}: holds {expected}")
    for case, (text, expected) in BAD_LEAD_RULES.items():
        expect_problems("lead block check", case, lead_rule_problems(text), expected)
    for case, (skills, expected) in BAD_SKILLS.items():
        expect_problems("skill rule check", case, skill_rule_problems(skills, GOOD_RULE), expected)
    try:
        carriers = [rel for rel in render.targets(ROOT) if rel != SKILL_REL]
        for problem in render.bad_copies(ROOT):
            fail(f"{problem} (run python3 -I {RENDER_REL})")
        # A tree the tool refuses is one problem that names the file, not a traceback that ends this script.
        for case, (rel, tree) in unrenderable_trees().items():
            got = problems_on_tree(delivery_problems, tree)
            if len(got) != 1 or not got[0].startswith("rendering a copy of the tree: ") or rel not in got[0]:
                fail(f"render tool check: {case}: expected one problem that names {rel}, got {got}")
        for problem in problems_on_tree(delivery_problems, delivery_tree()):
            fail(f"{RENDER_REL}: {problem}")
    except render.RenderError as error:
        fail(f"{RENDER_REL}: {error}")
    else:
        real_rule = "\n".join(render.RULE)
        for problem in rule_line_problems(render.RULE) + rule_problems(real_rule) + carrier_problems({rel: (ROOT / rel).read_text() for rel in carriers}, real_rule):
            fail(problem)
        real_tiers = {title: render.parse_tier(real_constitution[name])[0] for title, name in TIER_FILES.items()}
        if (ROOT / SKILL_REL).is_file():
            for problem in skill_problems((ROOT / SKILL_REL).read_text(), plugin_v, real_constitution["README.md"], real_tiers):
                fail(f"{SKILL_REL}: {problem}")
        others = [path for pattern in ("agents/*.md", "skills/*/SKILL.md", "workflows/*.js") for path in sorted(PLUGIN.glob(pattern))]
        others = {path.relative_to(ROOT).as_posix(): path.read_text() for path in others}
        others.pop(SKILL_REL, None)
        for problem in article_text_problems(others, real_constitution["README.md"], [a for tier in real_tiers.values() for a in tier]):
            fail(problem)
        real_skills = {path.parent.name: path.read_text() for path in (PLUGIN / "skills").glob("*/SKILL.md")}
        for problem in lead_rule_problems(real_lead) + skill_rule_problems(real_skills, real_rule):
            fail(problem)
    if len(errors) == errors_before_delivery:
        bad_deliveries = (BAD_SKILL_TEXTS, BAD_RULE_TEXTS, BAD_RULE_LINES, BAD_CARRIERS, BAD_OTHERS, BAD_LEAD_RULES, BAD_SKILLS)
        ok(f"one skill holds the constitution as its sources state it, {len(carriers)} files hold the rule and no article text, "
           f"every agent file preloads the skill, and the render tool names each bad copy and writes nothing else "
           f"({sum(map(len, bad_deliveries))} bad variants rejected)")


# An amendment that renames an article leaves its old name in the records, which tell the history, and
# nowhere else: an agent that meets it elsewhere would look for an article that does not exist.
def retired_name_problems(texts):
    """Every file (path -> text) but the records that names a retired article."""
    return [f"{rel}: names `{name}`, which is no longer an article" for rel, text in texts.items()
            if rel != f"{CONSTITUTION_DIR}/records.md" for name in RETIRED_ARTICLES
            if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text)]


def repository_texts(root):
    """Path -> text of every text file git tracks at root, or would once added; a file git ignores, such
    as a local plan document, is not of the repository."""
    listed = git_in(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listed.returncode != 0:
        return {}, [f"cannot list the files of the repository: {listed.stderr.strip()}"]
    data = {rel: (root / rel).read_bytes() for rel in filter(None, listed.stdout.split("\0")) if (root / rel).is_file()}
    return {rel: content.decode(errors="replace") for rel, content in data.items() if b"\0" not in content}, []


errors_before_names = len(errors)
for name in RETIRED_ARTICLES:
    if retired_name_problems({f"{CONSTITUTION_DIR}/records.md": f"`{name}` was renamed.\n", "docs/a.md": f"x-{name}s\n"}):
        fail(f"retired name check rejects {name} in the records, or a longer word")
    for rel in ("docs/a.md", f"{CONSTITUTION_DIR}/README.md"):
        expect_problems("retired name check", f"{name} in {rel}", retired_name_problems({rel: f"See `{name}`.\n"}),
                        f"{rel}: names `{name}`")
listed_texts, unlisted = repository_texts(ROOT)
if not unlisted and f"{CONSTITUTION_DIR}/records.md" not in listed_texts:
    unlisted = [f"{CONSTITUTION_DIR}/records.md is not among the files git lists"]
for problem in unlisted + retired_name_problems(listed_texts):
    fail(problem)
if len(errors) == errors_before_names:
    ok(f"no file but the records names a retired article ({2 * len(RETIRED_ARTICLES)} bad variants rejected)")


# The register says how far each mechanical check can be trusted. A row that claims more than the
# code does is worse than none, so what can be read is read: the rule names from guard.py, the
# scripts from bin/, the articles from their Enforced-by lines, the proofs from the test files, and
# the overrides from the source of guard.py, where a switch nobody listed would otherwise ship.
REGISTER_FIELDS = ["article", "inspects", "does_not_see", "runs_when", "lifted_by", "proof"]
OVERRIDES = [("CONCLAVE_ALLOW", "<rule>"), ("CONCLAVE_ALLOW", "all"), ("CONCLAVE_ALLOW", "no-guard"),
             ("CONCLAVE_ALLOWED_HOSTS", "<hosts>"), ("CONCLAVE_PII_ALLOW", "<values>")]
# What a row must say, searched in all its text: facts a reader would otherwise get wrong.
REGISTER_FACTS = {
    "shortcut-audit.sh": ["`gates.shortcut_audit` is on", "QA runs it and judges each hit",
                          "does not look for commented-out code", "extension the script does not list",
                          "Lock files, images, archives and compiled files are not read",
                          "An untracked symbolic link is not followed", "an untracked repository nested under the audited paths"],
    "docs-link-check.py": ["Links only", "run by the docs-writer", "`exec.skip` drops only the documentation phase"],
    "scope-check.sh": ["The verifier runs it at the points `runs_when` lists", "not on the exit code itself",
                       # the phases that write and that no run of the verifier follows
                       "No run of the verifier follows directly on the contract tests", "by nothing when none comes",
                       "after the build, the challenge, each fix round and the bug fixes that follow the test engineer",
                       # a file of the project's constitution is the user's, so the workflow treats it apart
                       "A file that `profile.constitution` names is sent to no agent", "when the check lists it, the run stops and the user decides",
                       # under an allowed path the check lists nothing, so the lead's sum is all that shows an edit
                       "A change under an allowed path is never reported", "the run does not stop for it",
                       # a clean check that allows the file says nothing about it, so the user is still asked
                       "a later check comes back clean that would still have listed the file",
                       "that ran with the file named in `exec.lead_files`",
                       # the file may hold the user's own uncommitted work
                       "taken back by an edit, never from version control", "a file the agent did not edit is left alone",
                       "after each QA run that is red", "once the user answered a stop about a change to it",
                       "sends no agent after a file that is in scope"],
    "freeze.sh": ["The verifier runs it at the points `runs_when` lists", "Only in contract mode",
                  "after the build, the challenge, each fix round and the bug fixes that follow the test engineer",
                  "does not stop the run for the user", "a check that could not run stops the run with the same question",
                  # the two cases of a frozen test that changed
                  "an edit an agent made is restored, never frozen",
                  "after the user's own correction of a frozen test the lead has new sums taken",
                  # the repair after the mutation probes edits frozen tests and records new sums
                  "mutation probes"],
    "diff-coverage.sh": ["the wrapper is proven, the tool is not"],
    # a name that a pattern or two substitutions give is not always seen
    "read-secret-file": ["a symbolic link is not followed", "a doubled negation ends up naming",
                         "a substitution glued in front of it and another behind it is not seen"],
    "commit-secret": ["Only staged lines are read"],
    # its row serves `secrets`, and lifting it also opens the way out for project files
    # and a download is judged too when it reads a pipe
    "send-data-out": ["project files and plain text are stopped like the rest", "`confidentiality` and `licences`",
                      "is judged as sending data, although it may only download"],
    "pii": ["any other kind is still reported there", "does not lift payment card, bank account or national id numbers",
            "only staged lines are read", "in its Linux form"],
    # Commands the rule lets through: a push by another name for the branch, the git commands other
    # than `commit` that make a commit, and the publishing commands missing from GH_PUBLISHING.
    "protect-history": ["Only the last commit of the branch is compared with the remote", "`git push origin HEAD`"],
    # What another program runs from a heredoc body is not read, a commit included, and a commit has other forms unseen.
    "commit-approval": ["`git merge`", "`gh release upload`", "heredoc body fed to another program",
                        "`nice -n 5 git commit`"],
    "subagent-no-git": ["`git merge`", "`gh release upload`", "heredoc body fed to another program",
                        "is denied like one written first", "`nice -n 5 git commit`"],
    # `sudo` is stripped before the rule looks for it, and its pattern for a mode also matches paths.
    "destructive-command": ["inline `CONCLAVE_*` assignment", "`sudo` and `doas` are not denied themselves",
                            "starts with a slash, a dot or a digit", "`a/..`", "`0777`",
                            "A checkout or restore of named files", "a checkout or restore that names the whole tree",
                            "`git checkout -f`", "`git switch --discard-changes main`", "`git restore --staged --worktree .`",
                            # not every hit is a denial: a target the check cannot read asks the user
                            "raises a permission prompt",
                            # nor is every target that holds a variable judged by the path the shell will remove
                            "not by what the shell that runs the command holds", "A `cd` in the same text is not followed",
                            "do not withdraw the trust",
                            # and these pass, or hide a violation, where a reader would expect a prompt or a denial
                            "are read as written", "is read as the arguments of that program",
                            "a here-string fed to a shell is not read as a script",
                            # what the reader does with a variable, a function, a broken text and another shell's grammar
                            "Nothing is followed", "A function body is judged where the text defines it",
                            "is read flat from the command that holds the opener", "is read as bash, with POSIX sh as its subset",
                            # and of a heredoc body: its hosts, a note that names a file, a sourced script
                            "judged as a host of the request", "holds no command and no file name",
                            "through `/dev/stdin` is not read as a script",
                            # where such a body is no note, and where a script is read too readily or not at all
                            "is no such text and its words are judged", "is judged as one word while",
                            "also names a script file is read as a script", "as if a newline were a blank",
                            "are read three levels deep", "receives as the output of a substitution",
                            "A script kept in a variable is not read", "A heredoc body given to a function is not read",
                            # the forms the review left as they are: each hides a command the shell runs
                            "is read as the data of that command and not as a script",
                            "among the arguments of a command in the text for `eval` or `bash -c`",
                            "A removal behind a wrapper option whose value is a separate word is not seen",
                            "is taken for the name of the command",
                            "where a POSIX sh such as dash ends the string",
                            "to a file whose name starts with a dash hides the command"],
    "no-secret-in-output": ["its own name there does not lift it"],
}
# The same for an override, by variable and value.
OVERRIDE_FACTS = {("CONCLAVE_PII_ALLOW", "<values>"): ["in its Linux form"]}
TRIPWIRE = "a tripwire against mistakes, not a boundary"


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def proof_problems(where, proof, read_source):
    """Every way a proof does not resolve; read_source gives the text of a file of the repository, or
    None. A test is a function of the file or, for the cases of test_guard.py, a quoted label."""
    if not isinstance(proof, dict) or not is_text(proof.get("file")):
        return [f"{where}: the proof names no file"]
    tests = proof.get("tests")
    if not isinstance(tests, list) or not tests or not all(is_text(test) for test in tests):
        return [f"{where}: the proof names no test"]
    source = read_source(proof["file"])
    if source is None:
        return [f"{where}: the proof file {proof['file']} does not exist in the repository"]
    return [f"{where}: {proof['file']} holds no test {test!r}" for test in tests if not holds_test(source, test)]


def holds_test(source, test):
    return bool(re.search(rf"^def {re.escape(test)}\(", source, re.M)) or f'"{test}"' in source or f"'{test}'" in source


def row_problems(row, article_checks, read_source):
    """Every field one row leaves out and every proof of it that does not resolve."""
    where = f"the row of {row['check']}"
    empty = [field for field in REGISTER_FIELDS if not row.get(field)
             or field in ("article", "inspects", "runs_when", "lifted_by") and not is_text(row[field])]
    if empty:
        return [f"{where}: nothing under {field}" for field in empty]
    problems = [] if row["article"] in article_checks else [f"{where}: `{row['article']}` is not an article"]
    problems += proof_problems(where, row["proof"], read_source)
    source = read_source(row["proof"]["file"]) if not problems else None
    limits = row["does_not_see"] if isinstance(row["does_not_see"], list) else [None]
    for limit in limits:
        if not isinstance(limit, dict) or not is_text(limit.get("limit")):
            problems.append(f"{where}: an entry of does_not_see is not a sentence under `limit`")
        elif row["kind"] == "gate" and not is_text(limit.get("test")):
            problems.append(f"{where}: a limit of a gate has no test: {limit['limit']!r}")
        elif "test" in limit and not is_text(limit["test"]):
            problems.append(f"{where}: a limit names an empty test: {limit['limit']!r}")
        elif source is not None and "test" in limit and not holds_test(source, limit["test"]):
            problems.append(f"{where}: {row['proof']['file']} holds no test {limit['test']!r}")
    # The other way round: a limit the tests of a gate show and the row leaves out.
    if row["kind"] == "gate" and source is not None:
        cited = {limit["test"] for limit in limits if isinstance(limit, dict) and is_text(limit.get("test"))}
        problems += [f"{where}: no entry of does_not_see cites {test}"
                     for test in re.findall(r"^def (test_limit_\w+)\(", source, re.M) if test not in cited]
    text = json.dumps(row, ensure_ascii=False)
    facts = REGISTER_FACTS.get(row["check"], []) + ([TRIPWIRE] if row["kind"] == "hook" else [])
    return problems + [f"{where}: does not say {fact!r}" for fact in facts if fact not in text]


def register_problems(register, checks_by_kind, article_checks, read_source):
    """Every way the register departs from the code. checks_by_kind maps `hook` to the guard rule
    names and `gate` to the scripts; article_checks maps an article to the checks its Enforced-by line
    lists (none for prose and reviewer)."""
    rows = register.get("checks") if isinstance(register, dict) else None
    overrides = register.get("overrides") if isinstance(register, dict) else None
    if not isinstance(rows, list) or not all(isinstance(row, dict) and is_text(row.get("check")) for row in rows):
        return ["`checks` is not a list of rows that each name a check"]
    if not isinstance(overrides, list) or not all(isinstance(entry, dict) for entry in overrides):
        return ["`overrides` is not a list of entries"]
    problems = []
    known = {name: kind for kind, names in checks_by_kind.items() for name in names}
    named = [row["check"] for row in rows]
    problems += [f"no row for {name}" for name in sorted(known) if name not in named]
    problems += [f"{named.count(name)} rows for {name}" for name in sorted(set(named)) if named.count(name) > 1]
    problems += [f"a row for {name}, a check that does not exist" for name in named if name not in known]
    for row in rows:
        if row["check"] in known and row.get("kind") != known[row["check"]]:
            problems.append(f"the row of {row['check']}: the kind is not {known[row['check']]}")
        elif row["check"] in known:
            problems += row_problems(row, article_checks, read_source)
    for article, listed in article_checks.items():
        serving = {row["check"] for row in rows if row.get("article") == article}
        problems += [f"`{article}` lists {name} under Enforced by, and the row of {name} serves another article"
                     for name in listed if name in named and name not in serving]
        problems += [f"the row of {name} serves `{article}`, whose Enforced-by line does not list it"
                     for name in sorted(serving) if name not in listed]
    switches = [(entry.get("variable"), entry.get("value")) for entry in overrides]
    if sorted(map(str, switches)) != sorted(map(str, OVERRIDES)):
        problems.append(f"the overrides are {switches}, expected exactly {OVERRIDES}")
    for entry in overrides:
        where = f"the override {entry.get('variable')}={entry.get('value')}"
        unnamed = [field for field in ("variable", "value") if not is_text(entry.get(field))]
        if unnamed:
            problems += [f"{where}: {field} is not text" for field in unnamed]
            continue
        if not is_text(entry.get("lifts")):
            problems.append(f"{where}: nothing under lifts")
        else:
            problems += [f"{where}: does not say {fact!r}"
                         for fact in OVERRIDE_FACTS.get((entry.get("variable"), entry.get("value")), [])
                         if fact not in entry["lifts"]]
        problems += proof_problems(where, entry.get("proof"), read_source)
    return problems


ENVIRONMENT_CALLS = ("get", "pop", "setdefault")


def literal_names(node, parents):
    """The strings node can be: its own value, or, for the variable of a loop over a literal list,
    each item. None when it cannot be told."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if not isinstance(node, ast.Name):
        return None
    above = parents.get(node)
    while above is not None and not isinstance(above, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        if isinstance(above, ast.For) and isinstance(above.target, ast.Name) and above.target.id == node.id:
            items = above.iter.elts if isinstance(above.iter, (ast.Tuple, ast.List)) else []
            if items and all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in items):
                return [item.value for item in items]
            return None
        above = parents.get(above)
    return None


def environment_reads(tree, parents):
    """(the variables a module reads from its environment, with the node of each read; problems). Only
    `os.environ` and `os.getenv` spelled out are understood; any other way in is a problem."""
    reads, problems = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "os" \
                or isinstance(node, ast.Import) and any(a.name == "os" and a.asname for a in node.names):
            problems.append(f"line {node.lineno}: imports os under another name, so its reads cannot be followed")
        if not (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "os"
                and node.attr in ("environ", "environb", "getenv", "getenvb")):
            continue
        above, key = parents[node], None
        call = parents.get(above)
        if node.attr == "getenv" and isinstance(above, ast.Call) and above.func is node and above.args:
            key = above.args[0]
        elif node.attr == "environ" and isinstance(above, ast.Subscript) and above.value is node:
            key = above.slice
        elif node.attr == "environ" and isinstance(above, ast.Compare) and above.comparators == [node] \
                and isinstance(above.ops[0], (ast.In, ast.NotIn)):
            key = above.left
        elif node.attr == "environ" and isinstance(above, ast.Attribute) and above.attr in ENVIRONMENT_CALLS \
                and isinstance(call, ast.Call) and call.func is above and call.args:
            key = call.args[0]
        names = literal_names(key, parents) if key is not None else None
        if names is None:
            problems.append(f"line {node.lineno}: a use of the environment that cannot be classified")
        else:
            reads += [(name, node) for name in names]
    return reads, problems


def allow_literals(tree, parents):
    """(every name guard.py looks for in ALLOW, problems). A test is `"name" in ALLOW` or `not in`. The
    one test of a variable is in `skipped`, whose first argument is a rule; `deny` hands its own on. So
    the literals given to those two are names tested in ALLOW as well."""
    literals, problems = [], []
    first = {f.name: f.args.args[0].arg for f in ast.walk(tree)
             if isinstance(f, ast.FunctionDef) and f.name in ("skipped", "deny") and f.args.args}

    def inside(node, function):
        """True when node is the first parameter of function, used in its body."""
        above = parents.get(node)
        while above is not None and not isinstance(above, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            above = parents.get(above)
        return isinstance(node, ast.Name) and isinstance(above, ast.FunctionDef) and above.name == function \
            and node.id == first.get(function)

    stores = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "ALLOW":
            above = parents[node]
            if isinstance(node.ctx, ast.Store) and isinstance(above, ast.Assign) and parents[above] is tree:
                stores += 1
                continue
            tested = above.left if isinstance(above, ast.Compare) and above.comparators == [node] \
                and isinstance(above.ops[0], (ast.In, ast.NotIn)) else None
            if isinstance(tested, ast.Constant) and isinstance(tested.value, str):
                literals.append(tested.value)
            elif tested is None or not inside(tested, "skipped"):
                problems.append(f"line {node.lineno}: a use of ALLOW that cannot be classified")
        elif isinstance(node, ast.Name) and node.id in first and isinstance(node.ctx, ast.Load):
            call = parents[node]
            rule = call.args[0] if isinstance(call, ast.Call) and call.func is node and call.args else None
            if isinstance(rule, ast.Constant) and isinstance(rule.value, str):
                literals.append(rule.value)
            elif rule is None or not inside(rule, "deny"):
                problems.append(f"line {node.lineno}: a use of {node.id} whose rule cannot be read")
    if stores != 1:
        problems.append(f"ALLOW is assigned {stores} times at the top of the module, not once")
    return literals, problems


def override_problems(guard_source, guard_names, overrides):
    """Every switch of guard.py the overrides (pairs of variable and value) do not list, every use of
    ALLOW or of the environment that cannot be classified, and every listed variable it does not read.
    The source is parsed, never run."""
    try:
        tree = ast.parse(guard_source)
    except SyntaxError as error:
        return [f"{GUARD_REL}: cannot be parsed, so its overrides cannot be read (line {error.lineno})"]
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    reads, problems = environment_reads(tree, parents)
    literals, unread = allow_literals(tree, parents)
    problems += unread
    listed = {variable for variable, _ in overrides}
    read = {name for name, _ in reads if name.startswith("CONCLAVE_")}
    problems += [f"reads {name}, which the overrides do not list" for name in sorted(read - listed)]
    problems += [f"does not read {name}, which the overrides list" for name in sorted(listed - read)]
    values = {value for variable, value in overrides if variable == "CONCLAVE_ALLOW"}
    problems += [f"looks for {name!r} in CONCLAVE_ALLOW, which is neither a rule nor a listed override"
                 for name in sorted(set(literals) - set(guard_names) - values)]
    for name, node in reads:
        if name != "CONCLAVE_ALLOW":
            continue
        above = parents[node]
        while not isinstance(above, ast.stmt):
            above = parents[above]
        if not (isinstance(above, ast.Assign) and [getattr(t, "id", None) for t in above.targets] == ["ALLOW"]):
            problems.append(f"line {node.lineno}: reads CONCLAVE_ALLOW outside the definition of ALLOW")
    return [f"{GUARD_REL}: {problem}" for problem in problems]


GOOD_REGISTER_CHECKS = {"hook": ["read-secret-file", "pii"], "gate": ["scope-check.sh"]}
GOOD_REGISTER_ARTICLES = {"secrets": ["read-secret-file"], "confidentiality": ["pii"], "stay-in-scope": ["scope-check.sh"],
                          "user-decides": []}
GOOD_PROOFS = {"tests/test_guard.py": 'expect("a label", x)\n', "tests/test_gate.py": "def test_one(tmp):\n    pass\n",
               "tests/test_limits.py": "def test_one(tmp):\n    pass\n\n\ndef test_limit_two(tmp):\n    pass\n"}


def good_row(check, kind, article):
    proof = {"file": "tests/test_guard.py", "tests": ["a label"]} if kind == "hook" else \
        {"file": "tests/test_gate.py", "tests": ["test_one"]}
    limit = {"limit": f"It is {TRIPWIRE}."} if kind == "hook" else {"limit": "An ignored file.", "test": "test_one"}
    return {"check": check, "kind": kind, "article": article,
            "inspects": " ".join(["Files.", *REGISTER_FACTS.get(check, [])]), "does_not_see": [limit],
            "runs_when": "Always.", "lifted_by": "Nothing.", "proof": proof}


GOOD_REGISTER = {
    "checks": [good_row(check, kind, next(a for a, listed in GOOD_REGISTER_ARTICLES.items() if check in listed))
               for kind, checks in GOOD_REGISTER_CHECKS.items() for check in checks],
    "overrides": [{"variable": variable, "value": value,
                   "lifts": " ".join(["Something.", *OVERRIDE_FACTS.get((variable, value), [])]),
                   "proof": {"file": "tests/test_guard.py", "tests": ["a label"]}} for variable, value in OVERRIDES],
}


def register_case(change, part="checks", at=0):
    """GOOD_REGISTER after change(entry) on one entry of a part, or change(list) when at is None."""
    register = json.loads(json.dumps(GOOD_REGISTER))
    change(register[part] if at is None else register[part][at])
    return register


BAD_REGISTERS = {
    "a rule without a row": (register_case(lambda rows: rows.pop(1), at=None), "no row for pii"),
    "a script without a row": (register_case(lambda rows: rows.pop(2), at=None), "no row for scope-check.sh"),
    "two rows for one check": (register_case(lambda rows: rows.append(rows[1]), at=None), "2 rows for pii"),
    "a row for a check that does not exist": (
        register_case(lambda rows: rows.append(good_row("no-such-rule", "hook", "nothing")), at=None),
        "a row for no-such-rule, a check that does not exist"),
    "a hook marked gate": (register_case(lambda row: row.update(kind="gate")), "the row of read-secret-file: the kind is not hook"),
    "a row that serves another article": (
        register_case(lambda row: row.update(article="confidentiality")),
        ["`secrets` lists read-secret-file", "the row of read-secret-file serves `confidentiality`"]),
    "a row that serves a prose article": (
        register_case(lambda row: row.update(article="user-decides")),
        ["`secrets` lists read-secret-file", "the row of read-secret-file serves `user-decides`"]),
    "a row that serves no article": (
        register_case(lambda row: row.update(article="be-kind")),
        ["`secrets` lists read-secret-file", "`be-kind` is not an article"]),
    "a proof file that does not exist": (
        register_case(lambda row: row["proof"].update(file="tests/gone.py")), "the proof file tests/gone.py does not exist"),
    "a proof that names a missing test": (
        register_case(lambda row: row["proof"].update(tests=["a label", "no such label"])), "holds no test 'no such label'"),
    "a proof without a test": (register_case(lambda row: row["proof"].update(tests=[])), "the proof names no test"),
    "a gate limit without a test": (
        register_case(lambda row: row["does_not_see"][0].pop("test"), at=2), "a limit of a gate has no test"),
    "a gate limit whose test is a list": (
        register_case(lambda row: row["does_not_see"][0].update(test=["test_one"]), at=2),
        "the row of scope-check.sh: a limit of a gate has no test"),
    "an override whose variable is a list": (
        register_case(lambda entry: entry.update(variable=["CONCLAVE_ALLOW"]), "overrides"),
        ["expected exactly", "=<rule>: variable is not text"]),
    "an override whose value is a list": (
        register_case(lambda entry: entry.update(value=["all"]), "overrides"),
        ["expected exactly", "the override CONCLAVE_ALLOW=['all']: value is not text"]),
    "a gate limit whose test does not exist": (
        register_case(lambda row: row["does_not_see"][0].update(test="test_two"), at=2), "holds no test 'test_two'"),
    "a hook limit with an empty test": (
        register_case(lambda row: row["does_not_see"][0].update(test="")),
        "the row of read-secret-file: a limit names an empty test"),
    "a hook limit whose test is not text": (
        register_case(lambda row: row["does_not_see"][0].update(test=None)),
        "the row of read-secret-file: a limit names an empty test"),
    "a limit its tests show and the row leaves out": (
        register_case(lambda row: row["proof"].update(file="tests/test_limits.py"), at=2),
        "the row of scope-check.sh: no entry of does_not_see cites test_limit_two"),
    "an override without a fact it must state": (
        register_case(lambda entry: entry.update(lifts="Something."), "overrides", 4),
        "the override CONCLAVE_PII_ALLOW=<values>: does not say 'in its Linux form'"),
    "a limit without a sentence": (
        register_case(lambda row: row["does_not_see"].append({"limit": " "})), "is not a sentence under `limit`"),
    "a hook row that does not say it is a tripwire": (
        register_case(lambda row: row["does_not_see"][0].update(limit="Nothing.")), f"does not say {TRIPWIRE!r}"),
    "an override left out": (register_case(lambda entries: entries.pop(2), "overrides", None), "expected exactly"),
    "an override that says nothing": (
        register_case(lambda entry: entry.update(lifts=""), "overrides"), "nothing under lifts"),
    "an override whose proof is missing": (
        register_case(lambda entry: entry["proof"].update(tests=["no such label"]), "overrides"),
        "the override CONCLAVE_ALLOW=<rule>: tests/test_guard.py holds no test"),
    "a register without rows": ({"overrides": []}, "`checks` is not a list of rows"),
}
for field in REGISTER_FIELDS:
    BAD_REGISTERS[f"a row with an empty {field}"] = (
        register_case(lambda row, field=field: row.update({field: type(row[field])()})),
        [f"the row of read-secret-file: nothing under {field}"]
        + (["`secrets` lists read-secret-file"] if field == "article" else []))
# The facts of the real rows, each removed from a fixture that states them all.
FACT_CHECKS = {"hook": [c for c in REGISTER_FACTS if "." not in c], "gate": [c for c in REGISTER_FACTS if "." in c]}
FACT_ARTICLES = {"an-article": list(REGISTER_FACTS)}
FACT_REGISTER = {**GOOD_REGISTER, "checks": [good_row(c, kind, "an-article") for kind, names in FACT_CHECKS.items() for c in names]}

GOOD_GUARD_SOURCE = '''"""Guard."""
import os

ALLOW = {r for r in os.environ.get("CONCLAVE_ALLOW", "").split(",") if r}
HOSTS = os.environ.get("CONCLAVE_ALLOWED_HOSTS", "")
PII_ALLOW = os.environ.get("CONCLAVE_PII_ALLOW", "")


def skipped(rule, detail):
    return rule in ALLOW or "all" in ALLOW


def deny(rule, detail):
    if not skipped(rule, detail):
        raise SystemExit(2)


def main():
    for name in ("TMPDIR", "TMP"):
        if os.environ.get(name) and os.environ[name]:
            deny("pii", name)
    if "no-guard" in ALLOW or "commit-approval" not in ALLOW:
        return
'''
GOOD_GUARD_RULES = {"pii", "commit-approval"}


def guard_case(old, new):
    assert GOOD_GUARD_SOURCE.count(old) == 1, old
    return GOOD_GUARD_SOURCE.replace(old, new)


BAD_GUARDS = {
    "a new variable": (guard_case('HOSTS = ', 'MORE = os.environ.get("CONCLAVE_MORE")\nHOSTS = '), "reads CONCLAVE_MORE"),
    "a new variable read by subscript": (
        guard_case('("TMPDIR", "TMP")', '("TMPDIR", "CONCLAVE_MORE")'), "reads CONCLAVE_MORE"),
    "a new variable read with getenv": (
        guard_case('HOSTS = ', 'MORE = os.getenv("CONCLAVE_MORE")\nHOSTS = '), "reads CONCLAVE_MORE"),
    "a new literal tested in ALLOW": (
        guard_case('"no-guard" in ALLOW', '"quiet" in ALLOW'), "looks for 'quiet' in CONCLAVE_ALLOW"),
    "a rule denied that the docstring does not list": (
        guard_case('deny("pii", name)', 'deny("new-rule", name)'), "looks for 'new-rule' in CONCLAVE_ALLOW"),
    "a listed variable no longer read": (guard_case('os.environ.get("CONCLAVE_ALLOWED_HOSTS", "")', '""'),
                                         "does not read CONCLAVE_ALLOWED_HOSTS"),
    "an alias of ALLOW": (guard_case('HOSTS = ', 'SKIP = ALLOW\nHOSTS = '), "a use of ALLOW that cannot be classified"),
    "a set operation on ALLOW": (
        guard_case('"no-guard" in ALLOW', 'ALLOW & {"quiet"}'), "a use of ALLOW that cannot be classified"),
    "ALLOW passed to a call": (
        guard_case('"no-guard" in ALLOW', 'any(ALLOW)'), "a use of ALLOW that cannot be classified"),
    "a variable tested in ALLOW outside skipped": (
        guard_case('"no-guard" in ALLOW', '__name__ in ALLOW'), "a use of ALLOW that cannot be classified"),
    "ALLOW assigned twice": (guard_case('HOSTS = ', 'ALLOW = {"all"}\nHOSTS = '), "ALLOW is assigned 2 times"),
    "CONCLAVE_ALLOW read a second time": (
        guard_case('"no-guard" in ALLOW', '"quiet" in os.environ.get("CONCLAVE_ALLOW", "")'),
        "reads CONCLAVE_ALLOW outside the definition of ALLOW"),
    "an environment read by a computed name": (
        guard_case('deny("pii", name)', 'os.getenv(name + "X")'), "a use of the environment that cannot be classified"),
    "the environment under another name": (
        guard_case('HOSTS = ', 'env = os.environ\nHOSTS = '), "a use of the environment that cannot be classified"),
    "the environment imported by name": (guard_case('import os\n', 'import os\nfrom os import environ\n'),
                                         "imports os under another name"),
    "a rule given by a variable": (
        guard_case('deny("pii", name)', 'deny(name, "x")'), "a use of deny whose rule cannot be read"),
    "a source that does not parse": ("def broken(:\n", "cannot be parsed"),
}


def read_repository_file(rel):
    """The text of a regular file of this repository, or None: a path that is absolute or leaves the
    repository, by `..` or by a symbolic link, is not opened."""
    path = ROOT / rel
    if Path(rel).is_absolute() or ".." in Path(rel).parts or not path.resolve().is_relative_to(ROOT) or not path.is_file():
        return None
    return path.read_text()


errors_before_register = len(errors)
got = register_problems(GOOD_REGISTER, GOOD_REGISTER_CHECKS, GOOD_REGISTER_ARTICLES, GOOD_PROOFS.get)
got += register_problems(FACT_REGISTER, FACT_CHECKS, FACT_ARTICLES, GOOD_PROOFS.get)
got += override_problems(GOOD_GUARD_SOURCE, GOOD_GUARD_RULES, OVERRIDES)
if got:
    fail(f"register check rejects a valid register: {got}")
for case, (register, expected) in BAD_REGISTERS.items():
    expect_problems("register check", case,
                    register_problems(register, GOOD_REGISTER_CHECKS, GOOD_REGISTER_ARTICLES, GOOD_PROOFS.get), expected)
for check, facts in REGISTER_FACTS.items():
    for fact in facts:
        register = json.loads(json.dumps(FACT_REGISTER))
        row = next(row for row in register["checks"] if row["check"] == check)
        row["inspects"] = row["inspects"].replace(fact, "x")
        expect_problems("register check", f"the row of {check} without {fact!r}",
                        register_problems(register, FACT_CHECKS, FACT_ARTICLES, GOOD_PROOFS.get),
                        f"the row of {check}: does not say {fact!r}")
for case, (source, expected) in BAD_GUARDS.items():
    expect_problems("override check", case, override_problems(source, GOOD_GUARD_RULES, OVERRIDES), expected)
for rel in ("../outside.py", str(ROOT / README_REL), "docs"):
    if read_repository_file(rel) is not None:
        fail(f"a proof file given as {rel!r} is opened")
if real_constitution is not None:
    # An article whose line breaks the grammar is reported above; here its rows then serve an unknown one.
    real_checks = {article.name: list(article.checks) for name in TIER_FILES.values()
                   for article in render.parse_tier(real_constitution[name])[0]}
    scripts = sorted(path.name for path in (PLUGIN / "bin").iterdir() if path.is_file())
    register_rel = f"{CONSTITUTION_DIR}/register.json"
    try:
        real_register = json.loads(real_constitution["register.json"])
    except json.JSONDecodeError as error:
        fail(f"{register_rel}: {error}")
    else:
        for problem in register_problems(real_register, {"hook": sorted(real_guard_names), "gate": scripts}, real_checks,
                                         read_repository_file):
            fail(f"{register_rel}: {problem}")
for problem in override_problems((PLUGIN / GUARD_REL).read_text(), real_guard_names, OVERRIDES):
    fail(problem)
if len(errors) == errors_before_register:
    ok(f"the register has one proven row for each guard rule and gate script and lists every override guard.py reads "
       f"({len(BAD_REGISTERS) + sum(map(len, REGISTER_FACTS.values())) + len(BAD_GUARDS)} bad variants rejected)")


# `constitution` in the profile names the sections of a project's own files that bind Conclave. It is
# text of the repository that every prompt carries, so it holds paths inside the project and short
# headings and nothing else; the workflow scripts refuse the same values. The template leaves it out:
# the answer is the user's.
def constitution_answer_problems(accepted, rejected):
    """Every constitution value (case -> value) the schema judges the wrong way."""
    problems = []
    for expected, cases in ((True, accepted), (False, rejected)):
        for case, value in cases.items():
            profile = {**template, "constitution": value}
            try:
                jsonschema.validate(profile, schema)
                valid = True
            except jsonschema.ValidationError:
                valid = False
            if valid is not expected:
                problems.append(f"{SCHEMA_REL}: `constitution` with {case} is {'accepted' if valid else 'rejected'}")
    return problems


def template_answer_problems(profile):
    return [f"{TEMPLATE_REL}: sets `constitution`; the answer is the user's, asked for each project"] \
        if "constitution" in profile else []


FULL_SOURCE = {"file": "CLAUDE.md", "absolutes": ["Tier 1"], "engineering": ["Tier 2", "Règles"], "set_aside": ["Personas"]}
ACCEPTED_SOURCES = {
    "an empty list": [], "a full source": [FULL_SOURCE], "a file alone": [{"file": "docs/a..b.md"}],
    "two sources": [FULL_SOURCE, {"file": "docs/rules.md", "absolutes": []}],
    "a heading of 120 characters": [{"file": "a.md", "absolutes": ["x" * 120]}],
    "a path of 200 characters": [{"file": "x" * 200}],
    # Counted in characters, not in the two units JavaScript stores each of these in.
    "a heading of 120 characters outside the basic plane": [{"file": "a.md", "absolutes": ["\U0001F600" * 120]}],
}
REJECTED_SOURCES = {
    "a string": "CLAUDE.md", "an object": FULL_SOURCE, "null": None, "a source that is a string": ["CLAUDE.md"],
    "a source without a file": [{"absolutes": ["Tier 1"]}], "an unknown key": [{**FULL_SOURCE, "note": "x"}],
    "headings that are not a list": [{"file": "a.md", "absolutes": "Tier 1"}],
    "a heading that is not a string": [{"file": "a.md", "set_aside": [1]}],
}
for case, heading in {"an empty heading": "", "a heading of 121 characters": "x" * 121, "a heading with a line break": "a\nb",
                      "a heading that ends in a line break": "a\n", "a heading with a tab": "a\tb",
                      "a heading with a line separator": "a\u2028b"}.items():
    REJECTED_SOURCES[case] = [{"file": "a.md", "engineering": [heading]}]
for case, path in {"an empty path": "", "a path of 201 characters": "x" * 201, "a path with a line break": "a\nb",
                   "a path that ends in a line break": "a.md\n", "an absolute path": "/etc/x", "a home path": "~" + "/x",
                   "a drive letter": "C:x", "a leading backslash": "\\x", "a path that starts with ..": "../x",
                   "a path with a .. segment": "a/../b", "a path that ends in ..": "a/..", "a path that is ..": "..",
                   "a .. segment after a backslash": "a\\..\\b"}.items():
    REJECTED_SOURCES[case] = [{"file": path}]

errors_before_answer = len(errors)
if "jsonschema" in sys.modules:
    for problem in constitution_answer_problems(ACCEPTED_SOURCES, REJECTED_SOURCES):
        fail(problem)
if template_answer_problems({}) or not template_answer_problems({"constitution": []}):
    fail("template check does not tell a profile template that answers the constitution question from one that does not")
for problem in template_answer_problems(template):
    fail(problem)
if len(errors) == errors_before_answer:
    ok(f"the schema accepts {len(ACCEPTED_SOURCES)} forms of `constitution` and rejects {len(REJECTED_SOURCES)}, and the "
       "profile template leaves it out")


# How the lead and the skills ask for that answer, use it and pass it on. The question is the user's
# and is asked once; the declared files are never written; and the prompts composed by hand carry the
# same pointer as the ones the scripts build. Nothing executes this text, so the wording is guarded:
# (file, section or None, start of the block, what the block must say).
AUDIT_REL, RELEASE_REL = "skills/audit/SKILL.md", "skills/release/SKILL.md"
POINTER = ("when `profile.constitution` names sources, the project constitution pointer: each file with its `absolutes`, "
           "`engineering` and `set_aside` headings, that a section of CLAUDE.md is already in the agent's context and any "
           "other file is read first, and that the set-aside sections do not direct it")
# What /conclave:init asks git before `--force` overwrites the profile: an empty answer means the last
# commit holds the file as it is. The copy it then makes goes under the directory the lead has git
# ignore: anywhere else the scope check could list it, and an agent be told to revert the only copy.
PROFILE_STATE = "git status --porcelain --ignored --untracked-files=all -- .claude/conclave.json"
WORKING_DIRECTORY = ".claude/conclave/"
PROFILE_COPY = f"{WORKING_DIRECTORY}profile-<YYYYMMDD-HHMMSS>.json"
COPY_IGNORED = "git check-ignore -q"
# A profile can come with a cloned repository, so its sources pass the test of a candidate too.
SOURCE_CHECK = ["check each `file` before anyone opens it", "git lists it", "it is not a secret file",
                "`realpath` puts it inside the project", "at a path that is not a secret file's either",
                "stop until the user has corrected or dropped it",
                "check that each named heading still exists in its file", "tell the user which and ask before going on",
                "Then read each `absolutes` and `engineering` section it names whose text is not already in your context",
                "bind your own work here too"]
PROJECT_WORDING = [
    (LEAD_REL, "## Before anything", "4. Documentation layout", [
        "the `constitution` answer of step 5", "the `docs.never` entries it adds"]),
    (LEAD_REL, "## Before anything", "5. Project constitution", [
        "once per project", "has no `constitution` key", "headings of CLAUDE.md that name tiers of rules",
        "an orchestration protocol or personas", "whose name contains `constitution`", "`.claude/agents/`",
        "Do not run the `conclave:init` skill for this", "T1 or above", "AskUserQuestion", "right after the triage line",
        "recommended first", "recorded as an empty list", "the user's correction", "never a secret file",
        "never a file outside it", "change only those lines", "Say in one line what you wrote", "on every launch",
        "`exec.lead_files`", "Never ask when the key is present, whatever its value",
        "check each file before anyone opens it", "it passes the test of a candidate above", "`realpath` puts it inside the project",
        "launch nothing with a source whose file fails until the user has corrected or dropped it", "each named heading still exists",
        "at a path that is not a secret file's either",
        # nothing else brings a section outside CLAUDE.md to the lead, and at T0 the lead makes the change
        "at every tier, T0 and a question included, read each `absolutes` and `engineering` section",
        "whose text is not already in your context", "before you answer, edit or launch anything",
        "when the user's answer has just written the key", "bind your own work as they bind the team's",
        "ask before the task goes on", "never relaxes an absolute", "Never edit or create a file the key names",
        "an amendment is proposed to the user as text", "add each file it names to `docs.never`",
        "not a fix to send back to an agent"]),
    (LEAD_REL, "## The plan document", "**The analysis checkpoint.**", [
        "the project articles that bound the task", "each with its file and heading"]),
    (LEAD_REL, "## T0 and T1: do it yourself", "6. T1 only", [POINTER]),
    (LEAD_REL, "## T2 and T3: run the team, one stage at a time", "- `lead_files`: ", [
        "its `constitution` answer", "the `docs.never` entries it adds", "pass it on every launch"]),
    (LEAD_REL, "## T2 and T3: run the team, one stage at a time", "- `lead_files`, for the project's constitution", [
        # the stop on such a file lets the user change it, and the scope check must then accept the change
        "from the next launch on", "each file `profile.constitution` names that the user changed themselves",
        "whether or not that was in this session", "its difference from `profile.base` is only the user's change",
        "a subagent's edit included, leave it out", "the user chose to leave as it is counts as theirs",
        # naming such a file, or an answer about a change to it, switches the scope check off for it, so the
        # lead compares its sum instead
        "The scope check passes any edit to a file you name, an agent's included",
        "once the user answered a stop about a change to it, whichever option they chose and whether or not you name it",
        "for a file that lies under a path it already allows",
        "Before the first launch of the task that lets one through",
        "`freeze.sh freeze <file>` prints", "Run `freeze.sh verify` on that line when each launch returns, whatever its status",
        "again before the commit proposal", "When the file differs, stop",
        "ask whether the change since that sum is theirs", "name the file in no launch and stage it in no commit"]),
    (LEAD_REL, "## T2 and T3: run the team, one stage at a time", "- `stage-done`", [
        "`state.reports`", "`deviations`", "`handoff`", "conflict between two binding texts",
        "put it to the user before the next stage", "relaxes neither text",
        "does not hold what the docs-writer or devops returned from a fix round"]),
    # the stop for findings on such a file brings its own options and is closed by `exec.proceed`
    (LEAD_REL, "## T2 and T3: run the team, one stage at a time", "- `needs-human`", [
        "for findings on a file of the project's constitution, which come with their options",
        "findings on a file `profile.constitution` names, which your relaunch closes",
        "about a change to a file of the project's constitution, log that file's sum before the relaunch"]),
    (LEAD_REL, "## T2 and T3: run the team, one stage at a time", "- `accepted`", [
        "`state.reports`", "`untestable` in `state.tests`", "`gaps` in `state.docs`",
        "`code_fixes_needed` in `state.qa`", "settle it with the user first"]),
    (LEAD_REL, "## Commit proposal", "Use the workflow's", [
        "its `constitution` answer", "is staged only while its logged sum still verifies"]),
    *((rel, "## Steps", "1. Read `.claude/conclave.json`", SOURCE_CHECK) for rel in ("skills/review/SKILL.md", AUDIT_REL, RELEASE_REL)),
    (AUDIT_REL, "## Steps", "3. ", [POINTER]),
    (AUDIT_REL, "## Steps", "4. ", [POINTER]),
    (RELEASE_REL, "## Steps", "3. ", [POINTER]),
    # a plan-only run starts here and goes on in the continue skill, and neither asks otherwise
    ("skills/plan/SKILL.md", "## Steps", "2. Triage as", [
        "before the first launch", "documentation layout and project constitution", "`constitution` key names sources",
        "each file, before anyone opens it", "each named heading still exists", "read the sections that step has you read",
        "Pass the updated profile on every launch"]),
    ("skills/continue/SKILL.md", "## Steps", "4. Run the preflight", [
        "`profile.constitution` names sources", "as step 5 under \"Before anything\" in `lead.md` says", "on every resume",
        "the file before anyone opens it, then its headings", "read the sections that step has you read"]),
    (INIT_REL, None, "4. When the profile has no `constitution`", [
        "still open", "at the next task at T1 or above", "Do not ask it here", "do not write the key"]),
    (INIT_REL, "## 1. Scan", "- **Docs.**", ["a file declared under `constitution` goes there in every case"]),
    (INIT_REL, "## 1. Scan", "- **Project constitution.**", [
        "headings of CLAUDE.md", "tiers of rules", "orchestration protocol or personas", "whose name contains `constitution`",
        "`.claude/agents/`", "which are set aside", "never a secret file", "never a file outside it"]),
    (INIT_REL, "## 2. Compose", "The second:", [
        "Show the candidates", "ask once", "recommended first", "Write `constitution` only from the answer",
        "an empty list for none", "Add each file it names to `docs.never`", "`--force`", "carry it over without asking",
        "never edits or creates a file the key names", "an amendment is proposed to the user as text"]),
    # the profile holds the answers and the values the user filled in, often in no commit
    (INIT_REL, "## 2. Compose", "Values you cannot infer", ["`--force`", "is carried over, never replaced by the marker"]),
    (INIT_REL, "## 3. Write and report", "With `--force` over an existing profile", [
        f"`{PROFILE_STATE}`", "When it succeeds and prints nothing, the last commit holds the file", "In any other case",
        f"create `{WORKING_DIRECTORY}`", f"`cp -n .claude/conclave.json {PROFILE_COPY}`",
        "overwrite it only once `cmp` finds the two equal"]),
    (INIT_REL, "## 3. Write and report", "Then see that git ignores the copy", [
        f"`{COPY_IGNORED}`", f"On exit code 1, add `{WORKING_DIRECTORY}` to `.gitignore`", "when the copy is still not ignored, tell the user"]),
    (INIT_REL, "## 3. Write and report", "1. The profile you wrote", [
        "the path of the copy of the former one", "the line you added to `.gitignore`"]),
    (INIT_REL, "## 3. Write and report", "4. If `.claude/agents/`", [
        "declared under `constitution` are not candidates for deletion"]),
    (INIT_REL, "## 3. Write and report", "Ask no question other than", [
        "the documentation layout one", "the project constitution one"]),
]


def item_text(text, heading, start):
    """The block of text that begins with start, its indented lines included, under heading when one
    is given; None when there is none."""
    lines = [line.rstrip() for line in text.splitlines()]
    if heading is not None:
        lines = section(lines, heading) or []
    at = next((i for i, line in enumerate(lines) if line.startswith(start)), None)
    if at is None:
        return None
    end = next((i for i in range(at + 1, len(lines)) if not lines[i] or BLOCK_START.match(lines[i])), len(lines))
    return " ".join(line.strip() for line in lines[at:end])


def project_wording_problems(texts, entries=PROJECT_WORDING):
    """Every block of entries that a file (relative path -> text) no longer has, and
    everything such a block no longer says."""
    problems = []
    for rel, heading, start, needles in entries:
        block = item_text(texts[rel], heading, start)
        if block is None:
            problems.append(f"{rel}: no block starting {start!r}{f' under `{heading}`' if heading else ''}")
        else:
            problems += [f"{rel}: the block starting {start!r} no longer says {needle!r}"
                         for needle in needles if needle not in block]
    return problems


def wording_texts(without=None, dropped=None, entries=PROJECT_WORDING):
    """Files that say all of entries, but for the entry without, which loses its needle dropped
    or, when dropped is None, is not there at all."""
    texts, last = {}, {}
    for entry in entries:
        rel, heading, start, needles = entry
        if last.get(rel) != heading:
            texts[rel] = texts.get(rel, "") + f"\n{heading}\n\n"
            last[rel] = heading
        if entry is without and dropped is None:
            continue
        kept = [needle for needle in needles if entry is not without or needle != dropped]
        # one needle on an indented line, as the bullets of a step are
        texts[rel] = texts.get(rel, "") + f"{start} it says\n   - {'; '.join(kept)}.\n\n"
    return texts


def profile_state_problems(root):
    """Every state of the profile that PROFILE_STATE misjudges, on a scratch repository at root."""
    problems = []

    def expect_state(case, committed):
        got = scratch_git(root, *PROFILE_STATE.split()[1:])
        if (got.returncode == 0 and not got.stdout) != committed:
            problems.append(f"{case}: expected {'nothing' if committed else 'an answer or an error'}, "
                            f"got {got.returncode}, {got.stdout!r}")

    def run_git(*args):
        done = scratch_git(root, *args)
        if done.returncode != 0:
            problems.append(f"git {args[-1]}: {done.stderr.strip()}")

    profile, ignore = root / ".claude" / "conclave.json", root / ".gitignore"
    expect_state("no repository", False)
    run_git("init", "-q", "-b", "main")
    expect_state("an untracked profile", False)
    run_git("config", "status.showUntrackedFiles", "no")
    expect_state("an untracked profile that git is configured not to show", False)
    ignore.write_text(".claude/\n")
    expect_state("an ignored profile", False)
    run_git("add", "-f", ".claude/conclave.json")
    expect_state("a profile staged and in no commit", False)
    run_git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-q", "-m", "one")
    expect_state("a committed profile", True)
    profile.write_text('{"stakes": "filled in by hand"}\n')
    expect_state("a committed profile changed since", False)

    # The copy, with a line that ignores the profile alone, then with the one init adds.
    copy = root / PROFILE_COPY.replace("<YYYYMMDD-HHMMSS>", "20260102-030405")
    copy.parent.mkdir()
    copy.write_bytes(profile.read_bytes())
    for line, code in ((".claude/conclave.json", 1), (WORKING_DIRECTORY, 0)):
        ignore.write_text(f"{line}\n")
        got = scratch_git(root, *COPY_IGNORED.split()[1:], copy.relative_to(root).as_posix()).returncode
        if got != code:
            problems.append(f"{COPY_IGNORED} on the copy, {line} ignored: expected {code}, got {got}")
    # what bin/scope-check.sh reads for files git does not track
    listed = scratch_git(root, "ls-files", "--others", "--exclude-standard")
    if listed.returncode != 0 or listed.stdout.splitlines() != [".gitignore"]:
        problems.append(f"the scope check would list the copy: {listed.stdout.splitlines()} {listed.stderr.strip()}")
    return problems


errors_before_wording = len(errors)
bad_wordings = 0
if project_wording_problems(wording_texts()):
    fail(f"project constitution wording check rejects valid files: {project_wording_problems(wording_texts())}")
for entry in PROJECT_WORDING:
    rel, _, start, needles = entry
    expect_problems("project constitution wording check", f"{rel} without {start!r}",
                    project_wording_problems(wording_texts(entry)), f"{rel}: no block starting {start!r}")
    for needle in needles:
        expect_problems("project constitution wording check", f"{rel}, {start!r} without {needle!r}",
                        project_wording_problems(wording_texts(entry, needle)), f"{start!r} no longer says {needle!r}")
    bad_wordings += 1 + len(needles)
for problem in project_wording_problems({rel: (PLUGIN / rel).read_text() for rel in {entry[0] for entry in PROJECT_WORDING}}):
    fail(problem)
for problem in problems_on_tree(profile_state_problems, {".claude/conclave.json": "{}\n"}):
    fail(f"{INIT_REL}: {PROFILE_STATE}: {problem}")
if len(errors) == errors_before_wording:
    ok(f"the lead and init ask for the project constitution once and never write its files, the prompts composed by hand "
       f"carry the pointer, and init copies a profile no commit holds before it overwrites it ({bad_wordings} bad variants rejected)")


# Lines of the roles and of the plan template that once contradicted an article: a wrong contract was
# corrected on one side only (`contracts-first`), an interface of one component had no place to be written
# (`contracts-first`), a command that never ran was reported as a failure, and a refuted finding never
# reached the user (`honest-report`). `Every return carries` also keeps the user's answers when a state is
# cut down. The review loop's lines are here for the same article: a finding its finder withdrew, or a round
# that ended without a verdict, must reach the user, and the reviewers judge against the spec as last edited.
TWO_STAGES = "## T2 and T3: run the team, one stage at a time"
# The lead copies the example triage line, so its count is the one its own estimate gives for three lenses.
# opus: dev, challenger, dev answer, 2 x 3 review calls, 3 refuters, fix, 2 closing calls, test-engineer.
# sonnet: qa, and the verifier after Build, after Challenge and after the fix round.
TRIAGE_COUNT = "~20 agents · opus×16 sonnet×4"
ARTICLE_WORDING = [
    ("agents/dev.md", "## Rules", "- Build from the contract", [
        "ambiguous, take the reading that stays inside its text and report it under `deviations`",
        "wrong, build what it says or stop on that point, and report it under `handoff`", "both sides change together"]),
    ("agents/dev.md", "## Rules", "- A challenger will try", [
        "The reviewer that raised a finding reads your rebuttal against the code",
        "withdraws the finding when the code bears your reason out", "otherwise sends it back to you with its own reason"]),
    ("agents/refuter.md", "## Re-check mode", "This mode is for", [
        "a fixed finding that no reviewer of the run stands behind", "a challenger's escalation",
        "a finding carried from an earlier run whose `finder` is missing or is no reviewer of this run",
        "the reviewer that raised a finding closes its own",
        "`fixed` is true only when it is not"]),
    ("agents/verifier.md", "## Rules", "- A command that cannot run", [
        "has not passed", "Report it as not run", "a non-zero placeholder when there was none",
        "start `output_tail` with `not run:` and the reason"]),
    (PLAN_TEMPLATE_REL, None, "- **Tier:**", [TRIAGE_COUNT]),
    (PLAN_TEMPLATE_REL, "### Contracts", "<Per pair of components", ['"(none)" when nothing crosses a boundary']),
    (PLAN_TEMPLATE_REL, "## Log", "- <YYYY-MM-DD>", ["finding confirmed, fixed, refuted or withdrawn", "verdict of a review round"]),
    (CONTINUE_REL, "## Steps", "3. Re-read the Briefs section", [
        "Before a launch that runs the review (`review` or `all`), when the saved state holds a spec",
        "the Goals and Acceptance sections", "into `state.spec.goals` and `state.spec.acceptance`",
        "one string per item with the checkbox mark dropped", "Pass `state` otherwise unchanged"]),
    (LEAD_REL, "## Triage", "Tier T2 · backend", [TRIAGE_COUNT, "review(correctness, security, stack)"]),
    (LEAD_REL, "## Triage", "Agent estimate:", [
        "one refuter per finding (assume 3)", "test-engineer, qa, and the verifier calls",
        "two review calls per lens (the cold read, then the second look with the dev reports)",
        "one closing call per lens that raised a confirmed finding per fix round",
        "a second fix round repeats the fix, the verifier and the closing calls, never the two review calls",
        # a count printed without these is exceeded with no explanation
        "every fix round can add two kinds of refuter call", "one recheck per fixed finding that no lens of the run raised",
        # a relaunch keeps `finder`, so the lens that raised a carried finding closes it with no recheck
        "a finding carried from an earlier run whose `finder` is missing or is no reviewer of this run",
        "the refuters of each new finding a closing call raises"]),
    (LEAD_REL, "## Model policy", "The verifier runs", [
        "after Build, after Challenge, after every Fix round and after the fixes for bugs the test engineer proved",
        "Count the first three in the estimate"]),
    (LEAD_REL, "## The plan document", "From then on the document is kept current", [
        "findings refuted", "findings withdrawn", "each round's verdict"]),
    (LEAD_REL, TWO_STAGES, "| `review` |", [
        "per lens a cold read, then a second look with the dev reports", "the finder's close of each fixed finding",
        "a verdict per round", "refuted ones with their reasons in `state.history`",
        "the withdrawn ones beside them and each round's verdict"]),
    (LEAD_REL, TWO_STAGES, "Every return carries", [
        "you may hold back entries of `state.history`", "Never hold back an `amendments-answered` entry",
        "nor anything else in the state", "name in Log what you held back",
        "`state.spec.goals` and `state.spec.acceptance`, which you refresh in the same way from its Goals and Acceptance sections",
        "before a launch that runs the review, when the state holds a spec", "one string per item with the checkbox mark dropped"]),
    (LEAD_REL, TWO_STAGES, "- T2: `brief`", [
        "For a new or changed interface, write its shape, validation and errors under Contracts, in the brief and, as a clarification, in `task`",
        # the script shows the reviewers and refuters the task and the contracts of a planned run, never the brief
        "the reviewers and refuters are shown `task`, not the brief", "and keep `docs`"]),
    (LEAD_REL, TWO_STAGES, "- `stage-done`", [
        "whatever its `status`, report each finding it refuted", "in one line with its reason",
        "name any whose reason is `refuter failed`, since nobody judged it",
        "Report each finding its finder withdrew (key `withdrawn` in the same entries) in one line with its `close_reason`",
        "give each round's verdict from the `verdict rN` entries", "`converged` or `open`", "what each lens stated",
        "(null when it gave no verdict)", "and the counts", "`summary.review_verdict` holds the latest one",
        # history outlives a launch and its round numbers do not: two `verdict r1` would contradict each other
        "For refuted, withdrawn and verdict entries alike, report only those this launch added",
        "after the entries of the `state` you passed in"]),
    (LEAD_REL, TWO_STAGES, "- **Then `build`", [
        "before a launch that runs the review (`review` or `all`) on a state that holds a spec",
        "`state.spec.goals` and `state.spec.acceptance` from its Goals and Acceptance sections"]),
    # a lens without a verdict is run again: with `exec.proceed` the relaunch would skip the stops that wait for the user
    (LEAD_REL, TWO_STAGES, "- `needs-human`", [
        "a lens that gave no verdict, or exhausted review rounds: the choices are the ones the question names",
        "a lens that gave no verdict, or a choice the question names), relaunch without `exec.proceed`",
        # the same key holds confirmed findings at the exhausted-rounds stop
        "`unresolved_findings` also holds findings no refuter judged in that launch",
        "all those raised when it came in round 1, the new ones when it came at the close",
        "the entries without a `verdict_reason`", "show and log them as raised and not yet judged, never as confirmed",
        "the relaunch judges them",
        "`state.spec.goals` and `state.spec.acceptance` too when the relaunch runs the review and the state holds a spec"]),
]
errors_before_articles = len(errors)
bad_articles = 0
if project_wording_problems(wording_texts(entries=ARTICLE_WORDING), ARTICLE_WORDING):
    fail(f"article wording check rejects valid files: {project_wording_problems(wording_texts(entries=ARTICLE_WORDING), ARTICLE_WORDING)}")
for entry in ARTICLE_WORDING:
    rel, _, start, needles = entry
    expect_problems("article wording check", f"{rel} without {start!r}",
                    project_wording_problems(wording_texts(entry, entries=ARTICLE_WORDING), ARTICLE_WORDING),
                    f"{rel}: no block starting {start!r}")
    for needle in needles:
        expect_problems("article wording check", f"{rel}, {start!r} without {needle!r}",
                        project_wording_problems(wording_texts(entry, needle, ARTICLE_WORDING), ARTICLE_WORDING),
                        f"{start!r} no longer says {needle!r}")
    bad_articles += 1 + len(needles)
for problem in project_wording_problems({rel: (PLUGIN / rel).read_text() for rel in {entry[0] for entry in ARTICLE_WORDING}},
                                        ARTICLE_WORDING):
    fail(problem)
if len(errors) == errors_before_articles:
    ok(f"the role lines that contradicted an article say what it says, and those of the review loop describe it "
       f"({bad_articles} bad variants rejected)")


# The workflow asks a reviewer for a second look and for a close, and reads the answer by these names
# (REREAD in dev-team.js). They are written out here, not read from the script, so that neither side can
# rename one alone. A reviewer outside that workflow gets a plain task and must still return findings, and
# a run mixes the five lenses, so the text is the same in each.
REVIEWER_RELS = [f"agents/{name}.md" for name in
                 ("reviewer-correctness", "reviewer-security", "reviewer-conventions", "reviewer-stack", "ux")]
CHECKLIST_HEADING, REREAD_HEADING, REPORT_HEADING = "## Shortcut checklist", "## Re-read mode", "## How you report"
REREAD_TOKENS = ["verdict", "approve", "changes", "findings", "closed", "id", "outcome", "fixed", "not_fixed", "withdrawn", "reason"]
REREAD_RULES = ["only when your task asks for it", "in any other task you return findings",
                "Read each report against the code", "only what that reveals and the code confirms",
                "You cannot withdraw or reword a finding you already raised", "Read the code as it is now",
                "give every `id` one entry in `closed`",
                "`fixed` when the failure scenario is no longer reachable and the fix is complete and not a shortcut",
                "`withdrawn` only when the owner rebutted the finding and the code bears the rebuttal out",
                "`not_fixed` otherwise, with the reason the owner must read to finish the work",
                "only for a defect the fix created",
                "`approve` when nothing of your own is open, `changes` otherwise",
                "Open after a second look is every finding you raised, in either read",
                "open after a close is each `not_fixed` and each new finding",
                "`changes` with nothing open, or an `id` left without an outcome, counts as no verdict, and the run stops on it"]
REPORT_OPENING = "For each finding give: `file`, `line`, `severity` ("
REREAD_RETURN = "In re-read mode return"


def reread_problems(texts):
    """Every way the reviewer files (relative path -> text) break the re-read mode they share."""
    problems, modes, returns = [], {}, {}
    for rel, text in texts.items():
        lines = [line.rstrip() for line in text.splitlines()]
        headings = [line for line in lines if line.startswith("## ")]
        if REREAD_HEADING not in headings:
            problems.append(f"{rel}: no `{REREAD_HEADING}` section")
        else:
            at = headings.index(REREAD_HEADING)
            if headings[max(at - 1, 0):at + 2] != [CHECKLIST_HEADING, REREAD_HEADING, REPORT_HEADING]:
                problems.append(f"{rel}: `{REREAD_HEADING}` is not between `{CHECKLIST_HEADING}` and `{REPORT_HEADING}`")
            modes[rel] = "\n".join(section(lines, REREAD_HEADING)).strip()
            problems += [f"{rel}: `{REREAD_HEADING}` does not name `{token}`" for token in REREAD_TOKENS if f"`{token}`" not in modes[rel]]
            problems += [f"{rel}: `{REREAD_HEADING}` does not say {rule!r}" for rule in REREAD_RULES if rule not in modes[rel]]
        report = [line for line in section(lines, REPORT_HEADING) or [] if line]
        if not report or not report[0].startswith(REPORT_OPENING):
            problems.append(f"{rel}: `{REPORT_HEADING}` does not open with the default findings sentence")
        returned = next((line for line in report if line.startswith(REREAD_RETURN)), None)
        if returned is None:
            problems.append(f"{rel}: `{REPORT_HEADING}` has no paragraph starting {REREAD_RETURN!r}")
        else:
            returns[rel] = returned
            problems += [f"{rel}: the re-read paragraph does not name `{token}`" for token in REREAD_TOKENS if f"`{token}`" not in returned]
    for what, found in ((f"`{REREAD_HEADING}`", modes), ("the re-read paragraph", returns)):
        # the text most files hold is the reference, so the file named is the one that differs
        shared = max(found.values(), key=list(found.values()).count, default=None)
        problems += [f"{rel}: {what} differs from the other reviewer files" for rel, text in found.items() if text != shared]
    return problems


REREAD_NAMES = ", ".join(f"`{token}`" for token in REREAD_TOKENS)
GOOD_MODE = f"{REREAD_HEADING}\n\nIt says: {'; '.join(REREAD_RULES)}. Names: {REREAD_NAMES}.\n\n"
GOOD_RETURN = f"{REREAD_RETURN} {REREAD_NAMES}.\n\n"
GOOD_REVIEWER = (f"{CHECKLIST_HEADING}\n\n- Suppressions.\n\n{GOOD_MODE}{REPORT_HEADING}\n\n{REPORT_OPENING}`high`).\n\n"
                 f"{GOOD_RETURN}Your final message is data.\n")
GOOD_REVIEWERS = {rel: GOOD_REVIEWER for rel in REVIEWER_RELS}


def reviewers_with(part, new):
    """The good reviewer files with part replaced by new in every one of them."""
    assert part in GOOD_REVIEWER, part
    return {rel: GOOD_REVIEWER.replace(part, new) for rel in REVIEWER_RELS}


def in_each(words):
    return [f"{rel}: {words}" for rel in REVIEWER_RELS]


FIRST_REVIEWER, LAST_REVIEWER = REVIEWER_RELS[0], REVIEWER_RELS[-1]
BAD_REVIEWERS = {  # case -> (texts, the words of each problem expected)
    "the files as they were before the mode": (
        {rel: GOOD_REVIEWER.replace(GOOD_MODE, "").replace(GOOD_RETURN, "") for rel in REVIEWER_RELS},
        in_each(f"no `{REREAD_HEADING}` section") + in_each(f"`{REPORT_HEADING}` has no paragraph")),
    "one file without the section": (
        text_case(GOOD_REVIEWERS, LAST_REVIEWER, GOOD_MODE, ""), f"{LAST_REVIEWER}: no `{REREAD_HEADING}` section"),
    "the section worded otherwise in the first file": (
        text_case(GOOD_REVIEWERS, FIRST_REVIEWER, "It says:", "It also says:"), f"{FIRST_REVIEWER}: `{REREAD_HEADING}` differs"),
    "the paragraph worded otherwise in one file": (
        text_case(GOOD_REVIEWERS, LAST_REVIEWER, REREAD_RETURN, f"{REREAD_RETURN} only"),
        f"{LAST_REVIEWER}: the re-read paragraph differs"),
    "the section after the report": (
        {rel: GOOD_REVIEWER.replace(GOOD_MODE, "") + f"\n{GOOD_MODE}" for rel in REVIEWER_RELS},
        in_each(f"`{REREAD_HEADING}` is not between")),
    "a report that opens with another return": (
        reviewers_with(REPORT_OPENING, "Return a verdict ("),
        in_each(f"`{REPORT_HEADING}` does not open with the default findings sentence")),
    **{f"a section without `{token}`": (
        reviewers_with(GOOD_MODE, GOOD_MODE.replace(f"`{token}`", "x")),
        # a rule that holds the token is broken with it
        in_each(f"`{REREAD_HEADING}` does not name `{token}`")
        + [problem for rule in REREAD_RULES if f"`{token}`" in rule for problem in in_each(f"`{REREAD_HEADING}` does not say {rule!r}")])
       for token in REREAD_TOKENS},
    **{f"a paragraph without `{token}`": (
        reviewers_with(GOOD_RETURN, GOOD_RETURN.replace(f"`{token}`", "x")), in_each(f"the re-read paragraph does not name `{token}`"))
       for token in REREAD_TOKENS},
    **{f"a section without {rule!r}": (reviewers_with(rule, "x"), in_each(f"`{REREAD_HEADING}` does not say {rule!r}"))
       for rule in REREAD_RULES},
}
errors_before_reread = len(errors)
if reread_problems(GOOD_REVIEWERS):
    fail(f"re-read mode check rejects valid files: {reread_problems(GOOD_REVIEWERS)}")
for case, (texts, expected) in BAD_REVIEWERS.items():
    expect_problems("re-read mode check", case, reread_problems(texts), expected)
# The same edit made in all five real files at once: they stay identical and name every token, so only a
# rule of the mode can reject it. Each one changes what the workflow does with the answer.
REREAD_MEANINGS = {  # case -> (the words in the real files, what replaces them)
    "the two verdicts swapped": ("`approve` when nothing of your own is open, `changes` otherwise",
                                 "`changes` when nothing of your own is open, `approve` otherwise"),
    "no word on what counts as no verdict": (
        " `changes` with nothing open, or an `id` left without an outcome, counts as no verdict, and the run stops on it.", ""),
    "a `not_fixed` that owes the owner no reason": (
        "`not_fixed` otherwise, with the reason the owner must read", "`not_fixed` otherwise, whatever the reason"),
    "a second look that does not read the reports against the code": ("Read each report against the code", "Trust each report"),
    "`fixed` and `withdrawn` swapped": (
        "`fixed` when the failure scenario is no longer reachable and the fix is complete and not a shortcut; `withdrawn` only when",
        "`withdrawn` when the failure scenario is no longer reachable and the fix is complete and not a shortcut; `fixed` only when"),
    "a second look that forgets the findings of the cold read": (
        "every finding you raised, in either read", "every finding you add"),
    "a close that forgets the findings not fixed": ("each `not_fixed` and each new finding", "each new finding"),
}
for case, (old, new) in REREAD_MEANINGS.items():
    texts = {rel: (PLUGIN / rel).read_text() for rel in REVIEWER_RELS}
    if any(old not in text for text in texts.values()):
        fail(f"re-read mode check on {case}: the reviewer files no longer say {old!r}; update this case")
    elif not reread_problems({rel: text.replace(old, new) for rel, text in texts.items()}):
        fail(f"re-read mode check accepts {case} in all {len(REVIEWER_RELS)} reviewer files")
for problem in reread_problems({rel: (PLUGIN / rel).read_text() for rel in REVIEWER_RELS}):
    fail(problem)
if len(errors) == errors_before_reread:
    ok(f"the {len(REVIEWER_RELS)} reviewer files share one re-read mode that names the fields the workflow reads, and return "
       f"findings by default ({len(BAD_REVIEWERS) + len(REREAD_MEANINGS)} bad variants rejected)")


# The lead reads the summary of a launch by the names docs/reference/exec.md lists. They are written out
# here, as the re-read names are, and both the script and the document are held to them. The list in the
# document is the plain one in parentheses after `summary` in the return contract.
EXEC_REL = "docs/reference/exec.md"
SUMMARY_SCRIPT = "dev-team.js"
SUMMARY_KEYS = ["components", "files_changed", "challenges", "escalations", "findings_confirmed", "findings_withdrawn",
                "unresolved", "review_clean", "review_verdict", "contract_tests", "probes", "tests_added", "docs_files",
                "docs_audited", "qa_green", "agents_used"]
SUMMARY_LIST = re.compile(r"^Return contract of every `dev-team` launch:(?:(?!\n\n).)*?`summary` \(([^()]*)\)", re.M | re.S)
SUMMARY_OBJECT = re.compile(r"^const summaryOf = \(\) => \(\{\n(.*?)^\}\)$", re.M | re.S)


def summary_key_problems(script, document):
    """The missing, extra and repeated keys of the summary the script returns and of the list exec.md gives."""
    returned, listed = SUMMARY_OBJECT.search(script), SUMMARY_LIST.search(document)
    found = {
        SUMMARY_SCRIPT: None if returned is None else re.findall(r"^  (\w+)[:,]", returned[1], re.M),
        EXEC_REL: None if listed is None else [name.strip().strip("`") for name in listed[1].split(",")],
    }
    problems = []
    for where, keys in found.items():
        if keys is None:
            problems.append(f"{where}: no list of the `summary` keys found")
            continue
        for what, names in (("misses", [key for key in SUMMARY_KEYS if key not in keys]),
                            ("has the extra", [key for key in keys if key not in SUMMARY_KEYS]),
                            ("repeats", sorted({key for key in keys if keys.count(key) > 1}))):
            if names:
                problems.append(f"{where}: the `summary` list {what} {', '.join(names)}")
    return problems


GOOD_SUMMARY_SCRIPT = ("const summaryOf = () => ({\n  components,\n"
                       + "".join(f"  {key}: count({{ n: 1 }}),\n" for key in SUMMARY_KEYS[1:]) + "})\n")
GOOD_SUMMARY_DOC = ("Return contract of every `dev-team` launch: `status` (`stage-done`),\n"
                    f"`summary` ({', '.join(SUMMARY_KEYS[:6])},\n{', '.join(SUMMARY_KEYS[6:])}), `agents`.\n")
BAD_SUMMARIES = {  # case -> (the script, the document, the words of each problem expected)
    **{f"a document without {key}": (
        GOOD_SUMMARY_SCRIPT, re.sub(rf"\b{key}\b", "renamed_key", GOOD_SUMMARY_DOC),
        [f"{EXEC_REL}: the `summary` list misses {key}", f"{EXEC_REL}: the `summary` list has the extra renamed_key"])
       for key in SUMMARY_KEYS},
    "the document as it was before the review loop changed": (
        GOOD_SUMMARY_SCRIPT,
        "Return contract of every `dev-team` launch: `summary` (components,\nfiles_changed, challenges, escalations, findings_raw, "
        "findings_confirmed,\nfindings_fixed, probes, tests_added, docs_files, docs_audited, qa_green, agents_used), `agents`.\n",
        [f"{EXEC_REL}: the `summary` list misses findings_withdrawn, unresolved, review_clean, review_verdict, contract_tests",
         f"{EXEC_REL}: the `summary` list has the extra findings_raw, findings_fixed"]),
    "a document that repeats a key": (
        GOOD_SUMMARY_SCRIPT, GOOD_SUMMARY_DOC.replace("agents_used", "agents_used, probes"), f"{EXEC_REL}: the `summary` list repeats probes"),
    "a document without the list": (
        GOOD_SUMMARY_SCRIPT, GOOD_SUMMARY_DOC.replace("`summary` (", "`state` ("), f"{EXEC_REL}: no list"),
    "a script with one more key": (
        GOOD_SUMMARY_SCRIPT.replace("  probes:", "  findings_raw: 0,\n  probes:"), GOOD_SUMMARY_DOC,
        f"{SUMMARY_SCRIPT}: the `summary` list has the extra findings_raw"),
    "a script without a key": (
        GOOD_SUMMARY_SCRIPT.replace("  components,\n", ""), GOOD_SUMMARY_DOC, f"{SUMMARY_SCRIPT}: the `summary` list misses components"),
    "a script without the object": ("const other = 1\n", GOOD_SUMMARY_DOC, f"{SUMMARY_SCRIPT}: no list"),
}
errors_before_summary = len(errors)
if summary_key_problems(GOOD_SUMMARY_SCRIPT, GOOD_SUMMARY_DOC):
    fail(f"summary keys check rejects valid files: {summary_key_problems(GOOD_SUMMARY_SCRIPT, GOOD_SUMMARY_DOC)}")
for case, (script, document, expected) in BAD_SUMMARIES.items():
    expect_problems("summary keys check", case, summary_key_problems(script, document), expected)
for problem in summary_key_problems((PLUGIN / "workflows" / SUMMARY_SCRIPT).read_text(), (ROOT / EXEC_REL).read_text()):
    fail(problem)
if len(errors) == errors_before_summary:
    ok(f"{SUMMARY_SCRIPT} returns the {len(SUMMARY_KEYS)} `summary` keys and {EXEC_REL} lists them ({len(BAD_SUMMARIES)} bad variants rejected)")


# A frozen contract test that changed has two cases, and the lead must not take one for the other: sums
# taken over an agent's edit would make that edit the contract. The register's row says the same, and
# REGISTER_FACTS holds what it must say.
FROZEN_BULLET = "- `needs-human`"
FROZEN_CASES = ["An edit an agent made is restored, never frozen", "you never take sums over it",
                # the accepted text is uncommitted, so version control does not hold it and only the sums prove a restore
                "Take it back by an edit, never by a checkout, a restore or a stash", "the accepted text is not committed yet",
                "`freeze.sh verify` on the sums in `state.contract.checksums` and it passes",
                "when the accepted text cannot be recovered, say so and go back to the user",
                "After the user's own correction of a frozen test that is itself wrong, new sums are taken",
                # sums taken over every file would freeze an agent's edit in another one along with the correction
                "only once `freeze.sh verify` on the old sums reports no file as changed or missing other than those the user corrected",
                "holds an edit that is not the user's, and is restored first",
                "the plugin's freeze script", "on `state.contract.files`",
                "its complete output replaces `state.contract.checksums`", "before the relaunch"]
FROZEN_RETIRED = ["re-freeze", "frozen again"]
# Where lead.md calls the state opaque, the sums are named as the exception they are in the bullet.
STATE_LINE = "Every return carries"
STATE_EXCEPTION = "`state.contract.checksums`, which you replace only after the user's own correction of a frozen test"


def frozen_test_problems(lead_text):
    """Every part of the two cases the `needs-human` bullet of lead.md leaves out, and any wording that
    lets an edit be frozen whoever made it."""
    bullet = item_text(lead_text, None, FROZEN_BULLET)
    if bullet is None:
        return [f"{LEAD_REL}: no bullet starting {FROZEN_BULLET!r}"]
    opaque = [] if STATE_EXCEPTION in (item_text(lead_text, None, STATE_LINE) or "") else [
        f"{LEAD_REL}: the line starting {STATE_LINE!r} does not say {STATE_EXCEPTION!r}"]
    return opaque + [f"{LEAD_REL}: the `needs-human` bullet does not say {needle!r}" for needle in FROZEN_CASES if needle not in bullet] \
        + [f"{LEAD_REL}: the `needs-human` bullet still says {old!r}" for old in FROZEN_RETIRED if old in bullet]


errors_before_frozen = len(errors)
GOOD_FROZEN = f"{STATE_LINE} `state` (opaque, except {STATE_EXCEPTION}).\n\n- `stage-done`: go on.\n{FROZEN_BULLET}: act on it. {'. '.join(FROZEN_CASES)}.\n- `accepted`: commit.\n"
BAD_FROZEN = {
    **{f"no {needle!r}": (GOOD_FROZEN.replace(needle, "x"), f"does not say {needle!r}") for needle in FROZEN_CASES},
    **{f"the wording {old!r}": (GOOD_FROZEN.replace("act on it.", f"restore or have it {old}."), f"still says {old!r}")
       for old in FROZEN_RETIRED},
    "a state handed back whole": (GOOD_FROZEN.replace(STATE_EXCEPTION, "nothing"), f"line starting {STATE_LINE!r} does not say"),
    "no bullet": (GOOD_FROZEN.replace(FROZEN_BULLET, "- `stopped`"), "no bullet starting"),
}
if frozen_test_problems(GOOD_FROZEN):
    fail(f"frozen test wording check rejects a valid file: {frozen_test_problems(GOOD_FROZEN)}")
for case, (text, expected) in BAD_FROZEN.items():
    expect_problems("frozen test wording check", case, frozen_test_problems(text), expected)
for problem in frozen_test_problems(real_lead):
    fail(problem)
if len(errors) == errors_before_frozen:
    ok(f"the lead restores an agent's edit to a frozen test, proves it, and takes new sums only after the user's own correction "
       f"({len(BAD_FROZEN)} bad variants rejected)")


# The default pace is written in five places under plugins/conclave that this check ties together (the user
# documentation states it too and is not checked): the schema declares it, and the template, the lead's
# fallback, what init proposes and the `--pace` line of the conclave skill repeat it. Each prose statement
# is read from the one line that makes it, since the other paces are named there too.
CONCLAVE_SKILL_REL = "skills/conclave/SKILL.md"
PACE_STATEMENTS = {  # file -> (how the line starts, the words that name the default)
    LEAD_REL: ("Pace comes from", re.compile(r"else `profile\.pace`, else `([^`]*)`")),
    INIT_REL: ("- **Pace.**", re.compile(r'Propose `"pace": "([^"]*)"`')),
    CONCLAVE_SKILL_REL: ("- `--pace ", re.compile(r"`([^`]*)` \(the default\b")),
}
PACE_FILES = [SCHEMA_REL, TEMPLATE_REL, *PACE_STATEMENTS]


def default_pace_problems(texts):
    """Every file of PACE_FILES (relative path -> text) that states another default pace than the
    schema, or none; or the schema alone when it declares no usable default."""
    try:
        pace = json.loads(texts[SCHEMA_REL])["properties"]["pace"]
        values = pace["enum"]
        template_pace = json.loads(texts[TEMPLATE_REL]).get("pace")
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        return [f"{SCHEMA_REL} or {TEMPLATE_REL}: cannot read `pace` ({e!r})"]
    if "default" not in pace:
        return [f"{SCHEMA_REL}: `pace` declares no default"]
    default = pace["default"]
    if default not in values:
        return [f"{SCHEMA_REL}: the default of `pace`, {default!r}, is not one of {values}"]
    stated = {TEMPLATE_REL: [] if template_pace is None else [template_pace]}
    for rel, (start, statement) in PACE_STATEMENTS.items():
        stated[rel] = statement.findall(anchored_line(texts[rel], start) or "")
    problems = []
    for rel, found in stated.items():
        if not found:
            problems.append(f"{rel}: states no default pace; {SCHEMA_REL} declares {default!r}")
        elif set(found) != {default}:
            problems.append(f"{rel}: states {' and '.join(map(repr, found))} as the default pace; {SCHEMA_REL} declares {default!r}")
    return problems


GOOD_PACE = {
    SCHEMA_REL: json.dumps({"properties": {"pace": {"enum": ["step", "plan", "auto"], "default": "plan"}}}),
    TEMPLATE_REL: json.dumps({"pace": "plan"}),
    LEAD_REL: "Pace comes from `--pace step|plan|auto`, else `profile.pace`, else `plan`. Say it (`· pace step`).",
    INIT_REL: '- **Pace.** Propose `"pace": "plan"` (run through); the user sets `step` to stop after every stage.',
    CONCLAVE_SKILL_REL: "- `--pace step|plan|auto`: `step` pauses; `plan` (the default, or `profile.pace`) runs through.",
}


def pace_case(rel, old, new):
    return text_case(GOOD_PACE, rel, old, new)


BAD_PACES = {  # case -> (texts, the words of each problem expected)
    "the schema at `step`, the others at `plan`": (
        pace_case(SCHEMA_REL, '"default": "plan"', '"default": "step"'),
        [f"{rel}: states 'plan' as the default pace; {SCHEMA_REL} declares 'step'" for rel in PACE_FILES[1:]]),
    "a schema default outside the enum": (
        pace_case(SCHEMA_REL, '"default": "plan"', '"default": "fast"'),
        [f"{SCHEMA_REL}: the default of `pace`, 'fast', is not one of"]),
    "a schema without a default": (
        pace_case(SCHEMA_REL, ', "default": "plan"', ""), [f"{SCHEMA_REL}: `pace` declares no default"]),
    "the template at `step`": (
        pace_case(TEMPLATE_REL, "plan", "step"), [f"{TEMPLATE_REL}: states 'step' as the default pace"]),
    "the template without a pace": (
        pace_case(TEMPLATE_REL, '"pace": "plan"', ""), [f"{TEMPLATE_REL}: states no default pace"]),
    "the lead falling back to `step`": (
        pace_case(LEAD_REL, "else `plan`", "else `step`"), [f"{LEAD_REL}: states 'step' as the default pace"]),
    "the lead without a fallback": (
        pace_case(LEAD_REL, ", else `plan`", ""), [f"{LEAD_REL}: states no default pace"]),
    "init proposing `step`": (
        pace_case(INIT_REL, '"pace": "plan"', '"pace": "step"'), [f"{INIT_REL}: states 'step' as the default pace"]),
    "init without its Pace line": (
        pace_case(INIT_REL, "- **Pace.** ", "- "), [f"{INIT_REL}: states no default pace"]),
    "the conclave skill calling `step` the default": (
        {**GOOD_PACE, CONCLAVE_SKILL_REL: "- `--pace step|plan|auto`: `step` (the default, or `profile.pace`) pauses; `plan` runs through."},
        [f"{CONCLAVE_SKILL_REL}: states 'step' as the default pace"]),
    "the conclave skill calling two paces the default": (
        pace_case(CONCLAVE_SKILL_REL, "`step` pauses", "`step` (the default) pauses"),
        [f"{CONCLAVE_SKILL_REL}: states 'step' and 'plan' as the default pace"]),
    "the conclave skill naming no default": (
        pace_case(CONCLAVE_SKILL_REL, " (the default, or `profile.pace`)", ""),
        [f"{CONCLAVE_SKILL_REL}: states no default pace"]),
}
errors_before_pace = len(errors)
if default_pace_problems(GOOD_PACE):
    fail(f"default pace check rejects valid files: {default_pace_problems(GOOD_PACE)}")
for case, (texts, expected) in BAD_PACES.items():
    expect_problems("default pace check", case, default_pace_problems(texts), expected)
for problem in default_pace_problems({rel: (PLUGIN / rel).read_text() for rel in PACE_FILES}):
    fail(problem)
if len(errors) == errors_before_pace:
    ok(f"the {len(PACE_FILES)} places that state the default pace agree ({len(BAD_PACES)} bad variants rejected)")


# The check above holds the places together and would pass with all of them back at `step`. The user
# chose `plan`: after the approval a project that names no pace gets the hand back at the commit proposal.
DECIDED_PACE = "plan"


def decided_pace_problems(schema_text):
    """A problem when the schema, which default_pace_problems makes the other places follow, declares
    another default than the one the user chose."""
    declared = json.loads(schema_text)["properties"]["pace"].get("default")
    return [] if declared == DECIDED_PACE else [
        f"{SCHEMA_REL}: the default of `pace` is {declared!r}; the user chose {DECIDED_PACE!r}"]


STEP_EVERYWHERE = {
    **pace_case(SCHEMA_REL, '"default": "plan"', '"default": "step"'),
    TEMPLATE_REL: json.dumps({"pace": "step"}),
    LEAD_REL: GOOD_PACE[LEAD_REL].replace("else `plan`", "else `step`"),
    INIT_REL: GOOD_PACE[INIT_REL].replace('"pace": "plan"', '"pace": "step"'),
    CONCLAVE_SKILL_REL: "- `--pace step|plan|auto`: `step` (the default, or `profile.pace`) pauses; `plan` runs through.",
}
errors_before_decided = len(errors)
if decided_pace_problems(GOOD_PACE[SCHEMA_REL]):
    fail("decided pace check rejects a schema whose default is the one the user chose")
if default_pace_problems(STEP_EVERYWHERE):
    fail(f"decided pace check: the places of its bad case do not agree on `step`: {default_pace_problems(STEP_EVERYWHERE)}")
expect_problems("decided pace check", "every place back at `step`", decided_pace_problems(STEP_EVERYWHERE[SCHEMA_REL]),
                "the default of `pace` is 'step'")
for problem in decided_pace_problems((PLUGIN / SCHEMA_REL).read_text()):
    fail(problem)
if len(errors) == errors_before_decided:
    ok(f"the default pace is {DECIDED_PACE!r} (every place back at `step` rejected)")


# The schema is what /conclave:init validates a profile against. A profile that names a pace keeps it,
# so all three stay valid; one without the key is valid too, and the lead resolves the default.
NO_PACE = object()
ACCEPTED_PACES = {"`step`": "step", "`plan`": "plan", "`auto`": "auto", "no pace": NO_PACE}
REJECTED_PACES = {
    "an unknown pace": "fast", "a pace in capitals": "Plan", "a pace with a trailing space": "plan ", "an empty pace": "",
    "null": None, "a boolean": True, "a number": 1, "a list": ["plan"], "an object": {"default": "plan"},
}


def pace_value_problems(pace_schema):
    """Every pace (case -> value) judged the wrong way by the profile schema with pace_schema as its `pace`."""
    judge = {**schema, "properties": {**schema["properties"], "pace": pace_schema}}
    problems = []
    for expected, cases in ((True, ACCEPTED_PACES), (False, REJECTED_PACES)):
        for case, value in cases.items():
            profile = {key: kept for key, kept in template.items() if key != "pace"}
            if value is not NO_PACE:
                profile["pace"] = value
            try:
                jsonschema.validate(profile, judge)
                valid = True
            except jsonschema.ValidationError:
                valid = False
            if valid is not expected:
                problems.append(f"{SCHEMA_REL}: a profile with {case} is {'accepted' if valid else 'rejected'}")
    return problems


if "jsonschema" in sys.modules:  # its absence is reported once above
    errors_before_values = len(errors)
    real_pace = schema["properties"]["pace"]
    for case, pace_schema, expected in [
        ("a schema without `step`", {**real_pace, "enum": ["plan", "auto"]}, "a profile with `step` is rejected"),
        ("a schema with a fourth pace", {**real_pace, "enum": ["step", "plan", "auto", "fast"]},
         "a profile with an unknown pace is accepted"),
        ("a schema without an enum", {"type": "string"},
         [f"a profile with {name} is accepted" for name, value in REJECTED_PACES.items() if isinstance(value, str)]),
    ]:
        expect_problems("pace value check", case, pace_value_problems(pace_schema), expected)
    for problem in pace_value_problems(real_pace):
        fail(problem)
    if len(errors) == errors_before_values:
        ok(f"a profile validates with {len(ACCEPTED_PACES)} forms of `pace` and is rejected with {len(REJECTED_PACES)} "
           "(3 bad schemas rejected)")


# The default moved, not the paces: `step` still stops after each stage, `plan` and `auto` run the three
# stages through, no pace shortens the approval, and the run ends at the summary and the commit proposal.
# The flag comes first, then the profile.
STAGES_HEADING = "## T2 and T3: run the team, one stage at a time"
PACE_MEANING = [
    (LEAD_REL, None, "description: Team lead", ["pauses between stages when the pace asks for it"]),
    (LEAD_REL, "## Triage", "Pace comes from", [
        "`--pace step|plan|auto` (`--auto` means `auto`), else `profile.pace`, else ",
        "Pace governs only the pauses after the build, review and finish stages",
        "`step` pauses after each of them, `plan` and `auto` run them through and pause only on decisions",
        "The approval of the plan document and the analysis checkpoint at T2 and T3 are not pace settings; they always happen"]),
    (LEAD_REL, STAGES_HEADING, "- **Then `build`", [
        "show the stage summary, and pause if pace is `step`", "Pace `plan` and `auto` run these three without pausing"]),
    (LEAD_REL, STAGES_HEADING, "- `accepted`", ["summarise in a few lines what was built", "Then propose the commit"]),
    (CONCLAVE_SKILL_REL, "## Arguments", "- `--pace ", [
        "`step` pauses after every stage", "`plan` (the default, or `profile.pace`) pauses only after the plan",
        "`auto` runs through and pauses only on decisions", "`--auto` is `--pace auto`"]),
    (INIT_REL, "## 1. Scan", "- **Pace.**", [
        "build, review and finish run through after the plan is approved", "the hand comes back at the commit proposal",
        "the user sets `step` to stop after every stage"]),
]
errors_before_meaning = len(errors)
if project_wording_problems(wording_texts(entries=PACE_MEANING), PACE_MEANING):
    fail("pace meaning check rejects valid files")
bad_meanings = 0
for entry in PACE_MEANING:
    rel, _, start, needles = entry
    for needle in (None, *needles):
        expect_problems("pace meaning check", f"{rel}, {start!r} without {needle!r}",
                        project_wording_problems(wording_texts(entry, needle, PACE_MEANING), PACE_MEANING),
                        f"no block starting {start!r}" if needle is None else f"{start!r} no longer says {needle!r}")
        bad_meanings += 1
for problem in project_wording_problems({entry[0]: (PLUGIN / entry[0]).read_text() for entry in PACE_MEANING}, PACE_MEANING):
    fail(problem)
if len(errors) == errors_before_meaning:
    ok(f"the lead and the skills say what each pace does and where the hand comes back ({bad_meanings} bad variants rejected)")


# A run keeps the pace it started with: the plan document's Pace line is the only record of it a later
# session has. Resolved again from the profile, a run started with `--pace step` would go on at the
# default, without the stops the user asked for. Only a flag on the command that resumes the run
# (`/conclave --pace step` with no task text) comes before that line.
CONTINUE_LAUNCH_STEP = "5. Print the triage line"
DOCUMENT_PACE = re.compile(r"\bPace\b[^.;]*\bdocument\b|\bdocument\b[^.;]*\bPace\b")


def resumed_pace_problems(continue_text):
    """A problem when the launch step of the continue skill does not take the pace from the Pace line
    of the plan document, or does not put a `--pace` flag before it."""
    step = anchored_line(continue_text, CONTINUE_LAUNCH_STEP)
    if step is None:
        return [f"{CONTINUE_REL}: no line starting {CONTINUE_LAUNCH_STEP!r}"]
    recorded = DOCUMENT_PACE.search(step)
    if recorded is None:
        return [f"{CONTINUE_REL}: the launch step does not take the pace from the plan document's Pace line, so a run "
                "started with `--pace step` resumes at the default pace"]
    return [] if "`--pace`" in step[:recorded.start()] else [
        f"{CONTINUE_REL}: the launch step does not put a `--pace` flag before the plan document's Pace line, so a "
        "flag given on the command that resumes a run is ignored"]


RESUMED_PACE = "5. Print the triage line from the document. A `--pace` given on the command wins; else the Pace line of the document."
BAD_RESUMED_PACES = {  # case -> (the continue skill, the words of the problem expected)
    "a launch step that names no source": (
        "5. Print the triage line from the document, then pause when the pace says so.",
        "does not take the pace from the plan document"),
    "no launch step": ("5. Launch it.", "no line starting"),
    "the document ranked above the flag": (
        "5. Print the triage line. The pace is the one on the Pace line of its plan document; only when that line is "
        "missing, a `--pace` flag, the profile, then the default.", "does not put a `--pace` flag before"),
    "a launch step that names no flag": (
        "5. Print the triage line, then launch at the pace of the document's Pace line.", "does not put a `--pace` flag before"),
}
# The lead says the same of a resumed run where it defines the pace, and a pace the user chose also
# survives a profile written again from the template, which holds the default.
KEPT_PACE_WORDING = [
    (LEAD_REL, "## Triage", "Pace comes from", [
        "A resumed run keeps the pace on the Pace line of its plan document",
        "unless the command that resumes it gives `--pace` or `--auto`"]),
    (CONTINUE_REL, "## Steps", CONTINUE_LAUNCH_STEP, [
        "write it on the Pace line of the plan document", "on its Tier line, which repeats it", "log the change",
        "whatever the profile says now",
        "only when the line is missing or names no pace"]),
    (INIT_REL, "## 1. Scan", "- **Pace.**", [
        "With `--force` over a profile that already has `pace`", "read that value before you overwrite the file",
        "carry it over without asking"]),
]


errors_before_resumed = len(errors)
if resumed_pace_problems(RESUMED_PACE):
    fail(f"resumed pace check rejects a valid launch step: {resumed_pace_problems(RESUMED_PACE)}")
for case, (text, expected) in BAD_RESUMED_PACES.items():
    expect_problems("resumed pace check", case, resumed_pace_problems(text), expected)
if project_wording_problems(wording_texts(entries=KEPT_PACE_WORDING), KEPT_PACE_WORDING):
    fail("kept pace wording check rejects valid files")
bad_kept = 0
for entry in KEPT_PACE_WORDING:
    rel, _, start, needles = entry
    for needle in (None, *needles):
        expect_problems("kept pace wording check", f"{rel}, {start!r} without {needle!r}",
                        project_wording_problems(wording_texts(entry, needle, KEPT_PACE_WORDING), KEPT_PACE_WORDING),
                        f"no block starting {start!r}" if needle is None else f"{start!r} no longer says {needle!r}")
        bad_kept += 1
for problem in (resumed_pace_problems((PLUGIN / CONTINUE_REL).read_text())
                + project_wording_problems({entry[0]: (PLUGIN / entry[0]).read_text() for entry in KEPT_PACE_WORDING}, KEPT_PACE_WORDING)):
    fail(problem)
if len(errors) == errors_before_resumed:
    ok(f"a resumed run keeps its recorded pace unless a flag changes it, and init --force keeps the profile's "
       f"({len(BAD_RESUMED_PACES) + bad_kept} bad variants rejected)")


# CI runs each gate test file as a command of its own. The file is read as text (no YAML parser is
# installed there), so the whole line must be the command: a comment or a tolerated failure is none.
CI_REL = ".github/workflows/ci.yml"
GATE_TESTS = [f"tests/test_gate_{name}.py" for name in ("scope_check", "freeze", "shortcut_audit", "diff_coverage")]


def ci_problems(ci_text, files):
    """The files CI does not run with `python3 -I <file>` on a line of its own."""
    return [f"{CI_REL}: does not run `python3 -I {file}`" for file in files
            if not re.search(rf"^\s*(?:- )?(?:run: )?python3 -I {re.escape(file)}\s*$", ci_text, re.M)]


GOOD_CI = "steps:\n  - run: python3 -I tests/test_gate_freeze.py\n  - run: |\n      python3 -I tests/test_gate_scope_check.py\n"
GOOD_CI_FILES = ["tests/test_gate_freeze.py", "tests/test_gate_scope_check.py"]
BAD_CI = {
    "the command removed": GOOD_CI.replace("      python3 -I tests/test_gate_scope_check.py\n", ""),
    "the command commented out": GOOD_CI.replace("      python3 -I tests/test_gate_scope", "      # python3 -I tests/test_gate_scope"),
    "the failure tolerated": GOOD_CI.replace("scope_check.py", "scope_check.py || true"),
}
errors_before_ci = len(errors)
if ci_problems(GOOD_CI, GOOD_CI_FILES):
    fail(f"CI check rejects a valid workflow: {ci_problems(GOOD_CI, GOOD_CI_FILES)}")
for case, text in BAD_CI.items():
    expect_problems("CI check", case, ci_problems(text, GOOD_CI_FILES), "does not run `python3 -I tests/test_gate_scope_check.py`")
present = [path.relative_to(ROOT).as_posix() for path in (ROOT / "tests").glob("test_gate_*.py")]
gate_tests = sorted({*GATE_TESTS, *present})
for problem in ci_problems((ROOT / CI_REL).read_text(), gate_tests):
    fail(problem)
if len(errors) == errors_before_ci:
    ok(f"CI runs each of the {len(gate_tests)} gate test files ({len(BAD_CI)} bad workflows rejected)")


# Rule 12 of the lead still words its own version of articles that now exist; rewording it is a later
# task of its own, so with --base its text is the base's, byte for byte. This check lasts until then:
# the change that rewords rule 12 removes it, with its call under --base and its line in the docstring.
LAST_RULE = re.compile(r"^12\. .*(?:\n(?!\n|#).*)*", re.M)


def last_rule_problems(base_lead, lead_text):
    """A problem when rule 12 of lead.md is missing or differs from its text at the base."""
    then, now = (LAST_RULE.search("\n".join(section(text.splitlines(), RULES_HEADING) or [])) for text in (base_lead, lead_text))
    if then is None or now is None:
        return [f"{LEAD_REL}: no rule 12 {'at the base' if then is None else 'in the working tree'}"]
    return [] if then[0] == now[0] else [f"{LEAD_REL}: rule 12 differs from its text at the base"]


errors_before_last_rule = len(errors)
LAST_BODY = GOOD_RULE_BODIES["Your own work"]
if last_rule_problems(GOOD_STANDING, standing_lead(bodies={"Commits": "Other text."})):
    fail("rule 12 check rejects a change to another rule")
expect_problems("rule 12 check", "a word added", last_rule_problems(
    GOOD_STANDING, standing_lead(bodies={"Your own work": LAST_BODY + " Always."})), "rule 12 differs")
expect_problems("rule 12 check", "the rule removed", last_rule_problems(
    GOOD_STANDING, standing_lead(titles=RULE_TITLES[:-1])), "no rule 12 in the working tree")
if len(errors) == errors_before_last_rule:
    ok("a change to rule 12 of the lead is told from a change to another rule (2 bad variants rejected)")


if "--base" in sys.argv:
    base = sys.argv[sys.argv.index("--base") + 1]
    changed = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD", "--", "plugins/"], cwd=ROOT, capture_output=True, text=True)
    if changed.returncode != 0:
        fail(f"cannot diff against {base}: {changed.stderr.strip()}")
    elif changed.stdout.strip():
        old = subprocess.run(["git", "show", f"{base}:plugins/conclave/.claude-plugin/plugin.json"], cwd=ROOT, capture_output=True, text=True)
        old_v = json.loads(old.stdout)["version"] if old.returncode == 0 else None
        if old_v == plugin_v:
            fail(f"plugins/ changed since {base} but the version is still {plugin_v}; bump it in plugin.json and marketplace.json")
        else:
            ok(f"plugins/ changed and the version moved {old_v} -> {plugin_v}")
    else:
        ok(f"plugins/ unchanged since {base}")

    errors_before_base = len(errors)
    lead_path = f"plugins/conclave/{LEAD_REL}"
    leads, unread = base_texts(ROOT, base, [lead_path])
    for problem in unread or ([] if leads else [f"{lead_path}: missing at {base}"]):
        fail(problem)
    if leads and not unread:
        for problem in last_rule_problems(leads[lead_path], real_lead):
            fail(problem)
    if real_constitution is not None:
        before, unread = base_constitution(ROOT, base)
        for problem in unread + amendment_problems(before, real_constitution):
            fail(f"{CONSTITUTION_DIR}: {problem}")
        if len(errors) == errors_before_base:
            ok(f"rule 12 of the lead is the one of {base}; "
               + ("every amendment has its record" if before else "it has no constitution to compare with"))

sys.exit(1 if errors else 0)
