#!/usr/bin/env python3
"""Generate the constitution skill, and the rule that sends every agent to it.

    python3 -I tools/render_constitution.py [--check] [--root DIR]

The sources are in plugins/conclave/constitution/: the `## Preamble` and `## Precedence` sections of
README.md, and the Summary and the Limits of each article of absolutes.md and engineering.md. The
version comes from plugin.json and marketplace.json, which must agree. From them the tool writes:

- plugins/conclave/skills/constitution/SKILL.md, whole: the one copy of the text agents receive;
- in every plugins/conclave/agents/*.md, the `skills` entry of the frontmatter that preloads it;
- the rule, the same short text everywhere, which says what to do when the constitution is not in the
  agent's context: between marker lines in every agent file and in the skills that run without the
  lead, and as one constant in the three workflow scripts. A file without the markers gets them:
  before its first `## ` heading, or before the `// ---- models and effort` line of a script.

Nothing else in a target is ever rewritten. The rule holds no version and no article, so an amended
article or a release changes the skill alone.

  --check      write nothing; print one line for each bad copy: `stale: <path>`, `no block: <path>` or
               `two blocks: <path>` for the rule, `no preload: <path>` for an agent file without the
               entry, `no skill: <path>` or `stale: <path>` for the skill
  --root DIR   the repository to work on (default: the one this script sits in)

Exit 0 when everything equals the sources, 1 when --check found a bad copy, 2 on misuse, a missing
source or target, a source that breaks the article grammar, manifests that cannot be read or do not
carry one version, or, when writing, a target whose markers do not pair or whose frontmatter has
another `skills` value. Nothing is written when a source or a target is refused. An error while
writing, such as a file that cannot be replaced, also exits 2 and can leave some copies rendered: the
message says so, --check lists the others and a second run completes them.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

CONSTITUTION = "plugins/conclave/constitution"
FRONT_SOURCE = f"{CONSTITUTION}/README.md"
TIERS = {"Absolutes": f"{CONSTITUTION}/absolutes.md", "Engineering": f"{CONSTITUTION}/engineering.md"}
PLUGIN_MANIFEST = "plugins/conclave/.claude-plugin/plugin.json"
MARKETPLACE = ".claude-plugin/marketplace.json"
AGENTS = "plugins/conclave/agents"
CONSTITUTION_SKILL = "plugins/conclave/skills/constitution/SKILL.md"
SKILLS = [f"plugins/conclave/skills/{name}/SKILL.md" for name in ("review", "audit", "release", "init")]
SCRIPTS = [f"plugins/conclave/workflows/{name}.js" for name in ("dev-team", "plan-team", "review-team")]

MARKDOWN_MARKERS = ("<!-- constitution:begin (generated; do not edit) -->", "<!-- constitution:end -->")
SCRIPT_MARKERS = ("// ---- constitution (generated from plugins/conclave/constitution/; do not edit) ----",
                  "// ---- end of the constitution ----")
SCRIPT_ANCHOR = "// ---- models and effort"

# The start of the first line of the skill's body, by which an agent recognises the text.
MARKER = "Conclave constitution, version "
SKILL_FRONTMATTER = [
    "---",
    "name: constitution",
    "description: The rules that bind every Conclave agent, as a preamble, their precedence and two tiers of articles, "
    "each with its limits. Every Conclave agent preloads this skill; load it by hand only when your instructions say "
    "it is missing from your context.",
    "user-invocable: false",
    "---",
]
# What preloads the skill in an agent file. Which form works is a fact about the harness, found by
# trying it; a change there is made here alone.
PRELOAD = ["skills:", "  - conclave:constitution"]
PRELOAD_KEY = re.compile(r"""["']?skills["']?\s*:""")

# The rule. A preload that did not happen leaves no trace, so the agent looks for the marker itself.
RULE = [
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

KINDS_WITH_CHECKS = ("hook", "gate")
KINDS = (*KINDS_WITH_CHECKS, "reviewer", "prose")
FIELDS = ("Summary", "Limits", "Enforced by", "Derivation")
REPEATED_FIELD = re.compile(rf"\s*[-*+]\s+\*\*({'|'.join(FIELDS)}):?\*\*")
ARTICLE_HEADING = re.compile(r"## `([a-z]+(?:-[a-z]+)*)`")
ENFORCED = re.compile(r"(?P<kind>[^:;]+)(?:: (?P<checks>`[^`]+`(?:, `[^`]+`)*))?(?:; (?P<note>.+))?")
DERIVATION = re.compile(r".+ \[(R\d+)\]")
VERSION = re.compile(r"\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.+-]+)?", re.ASCII)
# What would hide or split a line of the skill, or what the harness acts on in a skill file: it fills
# in a `$` name and runs an exclamation mark followed by a backticked command.
UNSAFE = re.compile("<!--|-->|[\u0000-\u001f\u007f-\u009f\u2028\u2029]|[$]|!`")
UNSAFE_NAMED = "a comment mark, a control character, a `$` or an exclamation mark before a backtick"


class RenderError(Exception):
    """A source the skill cannot be built from, or a target that cannot be written."""


class Article(NamedTuple):
    name: str
    summary: str
    limits: str
    kind: str
    checks: tuple[str, ...]
    note: str
    record: str
    prose: str


def section_body(source: str, lines: list[str], heading: str) -> list[str]:
    """The lines under the one `heading` line of the file source, up to the next `## ` line, without
    blank ends."""
    if lines.count(heading) != 1:
        raise RenderError(f"{source}: expected one `{heading}` section, found {lines.count(heading)}")
    start = lines.index(heading) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    return lines[start:end]


def parse_article(name: str, lines: list[str]) -> tuple[Article | None, str | None]:
    """The article whose heading is followed by lines, and the first way it breaks the grammar."""
    fields = {}
    if not lines or lines[0].strip():
        return None, f"`{name}`: no blank line after the heading"
    at = 1
    for label in FIELDS:
        prefix = f"- **{label}:** "
        if at >= len(lines) or not lines[at].startswith(prefix):
            return None, f"`{name}`: no {label} line where the grammar puts it"
        fields[label] = lines[at].removeprefix(prefix)
        if not fields[label].strip():
            return None, f"`{name}`: the {label} line is empty"
        at += 1
        if at < len(lines) and lines[at].strip() and not lines[at].startswith("- **"):
            return None, f"`{name}`: the {label} line runs over more than one line"
    for label in ("Summary", "Limits"):
        if UNSAFE.search(fields[label]):
            return None, f"`{name}`: the {label} line holds {UNSAFE_NAMED}"
    enforced = ENFORCED.fullmatch(fields["Enforced by"])
    if enforced is None:
        return None, f"`{name}`: the Enforced-by line is not a kind, then its checks after a colon, then a note after a semicolon"
    if enforced["kind"] not in KINDS:
        return None, f"`{name}`: the Enforced-by kind is not one of {', '.join(KINDS)}"
    kind, checks = enforced["kind"], tuple(re.findall(r"`([^`]+)`", enforced["checks"] or ""))
    if (kind in KINDS_WITH_CHECKS) != bool(checks):
        return None, f"`{name}`: a hook or a gate lists its checks after a colon, any other kind lists none"
    derivation = DERIVATION.fullmatch(fields["Derivation"])
    if derivation is None:
        return None, f"`{name}`: the Derivation does not end in a record id, `[R<n>]`"
    # Agents receive the first line of each field only, so another one would be a rule they never see.
    repeated = next(filter(None, map(REPEATED_FIELD.match, lines[at:])), None)
    if repeated:
        return None, f"`{name}`: a second {repeated[1]} line, below the four fields"
    prose = "\n".join(lines[at:]).strip()
    if not prose or lines[at].strip():
        return None, f"`{name}`: no prose after a blank line"
    return Article(name, fields["Summary"], fields["Limits"], kind, checks, enforced["note"] or "", derivation[1],
                   prose), None


def parse_tier(text: str) -> tuple[list[Article], list[str]]:
    """The articles of a tier file, in order, and one message for each section that breaks the grammar."""
    lines = text.split("\n")
    starts = [i for i, line in enumerate(lines) if line.startswith("## ")]
    articles, problems = [], []
    for start, end in zip(starts, [*starts[1:], len(lines)]):
        heading = ARTICLE_HEADING.fullmatch(lines[start])
        if heading is None:
            problems.append(f"`{lines[start]}` is not an article heading: a kebab-case name in backticks")
            continue
        article, problem = parse_article(heading[1], lines[start + 1:end])
        if problem:
            problems.append(problem)
        else:
            articles.append(article)
    if not starts:
        problems.append("no article")
    return articles, problems


def front_section(front: str, heading: str) -> list[str]:
    """The lines under heading in front, the text of README.md, as the skill copies them."""
    body = section_body(FRONT_SOURCE, front.split("\n"), heading)
    if not body or any(UNSAFE.search(line) for line in body):
        raise RenderError(f"{FRONT_SOURCE}: the `{heading}` section is empty or holds {UNSAFE_NAMED}")
    return body


def build_skill(version: str, front: str, tiers: dict[str, str]) -> str:
    """The text of the skill: front is the text of README.md, tiers maps a tier's title to the text of
    its file."""
    lines = [*SKILL_FRONTMATTER, f"{MARKER}{version}", "", *front_section(front, "## Preamble"),
             "", "## Precedence", "", *front_section(front, "## Precedence")]
    for title, text in tiers.items():
        articles, problems = parse_tier(text)
        if problems:
            raise RenderError(f"{TIERS[title]}: {'; '.join(problems)}")
        lines += ["", f"## {title}", ""]
        for article in articles:
            lines += [f"- `{article.name}`: {article.summary}", f"  Limits: {article.limits}"]
    return "\n".join([*lines, ""])


def read(path: Path) -> str:
    try:
        with open(path, encoding="utf-8", newline="") as file:
            return file.read()
    except UnicodeDecodeError as error:
        raise RenderError(f"{path}: not UTF-8: {error}") from error


def released_version(root: Path) -> str:
    """The version both manifests carry."""
    try:
        plugin = json.loads(read(root / PLUGIN_MANIFEST))
        listed = [entry["version"] for entry in json.loads(read(root / MARKETPLACE))["plugins"]
                  if entry["name"] == plugin["name"]]
        version = plugin["version"]
    # ValueError: not JSON
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise RenderError(f"cannot read the version in {PLUGIN_MANIFEST} and {MARKETPLACE}: "
                          f"{type(error).__name__}: {error}") from error
    if listed != [version]:
        raise RenderError(f"{PLUGIN_MANIFEST} has the version {version!r} and {MARKETPLACE} has {listed}")
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise RenderError(f"{PLUGIN_MANIFEST}: {version!r} is not a version number")
    return version


def skill_of(root: Path) -> str:
    """The text of the skill, built from the sources under root."""
    version = released_version(root)
    try:
        return build_skill(version, read(root / FRONT_SOURCE), {title: read(root / rel) for title, rel in TIERS.items()})
    except OSError as error:
        raise RenderError(f"cannot read the constitution: {error}") from error


def targets(root: Path) -> list[str]:
    """The paths, relative to root, of the files the tool writes: the skill, then the files that carry
    the rule. A path that is a symbolic link, or that leads out of root, is refused: the tool would
    write somewhere else. Only the skill may be absent."""
    agents = sorted(path.relative_to(root).as_posix() for path in (root / AGENTS).glob("*.md"))
    if not agents:
        raise RenderError(f"no agent file under {AGENTS}/")
    found = [CONSTITUTION_SKILL, *agents, *SKILLS, *SCRIPTS]
    for rel in found:
        path = root / rel
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise RenderError(f"{rel}: a symbolic link, or outside the repository")
        if not path.is_file() and (rel != CONSTITUTION_SKILL or path.exists()):
            raise RenderError(f"{rel}: missing, or not a file")
    return found


def is_agent(rel: str) -> bool:
    return rel.startswith(f"{AGENTS}/")


def rule_region(rel: str) -> tuple[str, list[str], str]:
    """(first marker, the lines between, last marker) for the target rel."""
    if rel in SCRIPTS:
        strings = [f"  {json.dumps(line, ensure_ascii=False)}," for line in RULE]
        begin, end = SCRIPT_MARKERS
        return begin, ["const CONSTITUTION = [", *strings, "].join('\\n')"], end
    begin, end = MARKDOWN_MARKERS
    return begin, RULE, end


def frontmatter_end(lines: list[str]) -> int:
    """The index of the `---` line that closes the frontmatter; 0 when there is no frontmatter."""
    return lines.index("---", 1) if lines[0] == "---" and "---" in lines[1:] else 0


def preload_state(lines: list[str]) -> tuple[bool, bool]:
    """Whether the frontmatter has a `skills` key, and whether that is exactly the entry."""
    end = frontmatter_end(lines)
    keys = [i for i in range(1, end) if PRELOAD_KEY.match(lines[i])]
    if len(keys) != 1:
        return bool(keys), False
    after = keys[0] + len(PRELOAD)
    # An indented line or another item under the entry, blank lines between or not, belongs to its value.
    following = next((line for line in lines[after:end] if line.strip()), "")
    return True, lines[keys[0]:after] == PRELOAD and not re.match(r"\s|-", following)


def with_preload(rel: str, text: str) -> str:
    """The text of an agent file with the entry in its frontmatter."""
    lines = text.split("\n")
    end = frontmatter_end(lines)
    if not end:
        raise RenderError(f"{rel}: no frontmatter to put the `skills` entry in")
    has_key, exact = preload_state(lines)
    if has_key and not exact:
        raise RenderError(f"{rel}: the `skills` key of its frontmatter is not exactly the entry `{' '.join(PRELOAD[1].split())}`")
    return text if exact else "\n".join([*lines[:end], *PRELOAD, *lines[end:]])


def insertion_point(rel: str, lines: list[str]) -> int:
    """The index of the line a new block goes before."""
    if rel in SCRIPTS:
        at = next((i for i, line in enumerate(lines) if line.startswith(SCRIPT_ANCHOR)), None)
        if at is None:
            raise RenderError(f"{rel}: no line starting `{SCRIPT_ANCHOR}` to place the constant before")
        return at
    at = next((i for i in range(frontmatter_end(lines), len(lines)) if lines[i].startswith("## ")), None)
    if at is None:
        raise RenderError(f"{rel}: no `## ` heading to place the block before")
    return at


def with_rule(rel: str, text: str) -> str:
    """The text of the target rel with the rule in it."""
    begin, content, end = rule_region(rel)
    lines = text.split("\n")
    first, last = lines.count(begin), lines.count(end)
    if first == last == 0:
        at = insertion_point(rel, lines)
        new = [begin, *content, end]
        if rel not in SCRIPTS:
            new = [*([""] if at and lines[at - 1] else []), *new, ""]
        return "\n".join([*lines[:at], *new, *lines[at:]])
    if first > 1 or last > 1:
        raise RenderError(f"{rel}: two blocks")
    if first != last or lines.index(begin) > lines.index(end):
        raise RenderError(f"{rel}: the first and the last marker line do not pair")
    return "\n".join([*lines[:lines.index(begin) + 1], *content, *lines[lines.index(end):]])


def read_skill(root: Path) -> str | None:
    """The text of the skill, or None when it is absent, which no other target may be."""
    path = root / CONSTITUTION_SKILL
    return read(path) if path.exists() else None


def rendered(rel: str, text: str) -> str:
    """What the carrier rel must hold, from the text it holds now."""
    if "\r" in text:
        raise RenderError(f"{rel}: holds a carriage return; the targets use plain line feeds")
    return with_rule(rel, with_preload(rel, text) if is_agent(rel) else text)


def held_and_wanted(root: Path, rel: str, skill: str) -> tuple[str | None, str]:
    """What the target rel holds now and what it must hold; skill is the text of the skill."""
    if rel == CONSTITUTION_SKILL:
        return read_skill(root), skill
    text = read(root / rel)
    return text, rendered(rel, text)


def rule_problem(rel: str, text: str) -> str:
    """What --check says of the rule in the target rel, or an empty string."""
    begin, content, end = rule_region(rel)
    lines = text.split("\n")
    if begin not in lines and end not in lines:
        return "no block"
    if lines.count(begin) > 1 or lines.count(end) > 1:
        return "two blocks"
    return "" if "\n".join(["", begin, *content, end, ""]) in f"\n{text}\n" else "stale"


def bad_copies(root: Path) -> list[str]:
    """One line for each thing that does not equal the sources."""
    skill = skill_of(root)
    problems = []
    for rel in targets(root):
        if rel == CONSTITUTION_SKILL:
            held = read_skill(root)
            found = ["no skill" if held is None else "stale" if held != skill else ""]
        else:
            text = read(root / rel)
            found = ["no preload" if is_agent(rel) and not preload_state(text.split("\n"))[1] else "",
                     rule_problem(rel, text)]
        problems += [f"{problem}: {rel}" for problem in found if problem]
    return problems


def replace_file(path: Path, text: str) -> None:
    """Write text to path in one step, keeping the file's mode; a new file can be read by all."""
    path.parent.mkdir(exist_ok=True)
    mode = path.stat().st_mode & 0o7777 if path.exists() else 0o644
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with open(descriptor, "w", encoding="utf-8", newline="") as file:
            file.write(text)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def write_copies(root: Path) -> list[str]:
    """Render every target; the paths that changed. Every source and target is read and rendered once
    before the first write, so a refusal leaves the tree as it was; each target is read again right
    before it is written, since another writer may be at work on the same file. An error from then on
    is raised with the number of copies already written."""
    skill = skill_of(root)
    found = targets(root)
    for rel in found:
        held_and_wanted(root, rel, skill)
    changed: list[str] = []
    for rel in found:
        try:
            held, wanted = held_and_wanted(root, rel, skill)
            if held != wanted:
                replace_file(root / rel, wanted)
                changed.append(rel)
        except (RenderError, OSError) as error:
            raise RenderError(f"stopped while writing {rel} (copies written so far: {len(changed)}): {error}. --check "
                              "lists the copies still to render; run again to complete them") from error
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate the constitution skill and the rule that sends every agent to it.")
    parser.add_argument("--check", action="store_true", help="write nothing; list the copies that differ")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, metavar="DIR",
                        help="the repository to work on")
    options = parser.parse_args(argv)
    try:
        if options.check:
            problems = bad_copies(options.root)
            print("".join(f"{problem}\n" for problem in problems), end="")
            return 1 if problems else 0
        for rel in write_copies(options.root):
            print(f"rendered: {rel}")
    except (RenderError, OSError) as error:
        print(f"render_constitution.py: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
