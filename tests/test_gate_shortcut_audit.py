#!/usr/bin/env python3
"""Offline tests for plugins/conclave/bin/shortcut-audit.sh.

    python3 -I tests/test_gate_shortcut_audit.py

The cases named test_limit_* show what the gate does not see, or reports although the change
did not cause it. Exit 1 when a case fails.
"""

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate_fixtures as fixtures
from gate_fixtures import advance_base, commit, git, make_repo, misuse, record, skip, write

SCRIPT = "shortcut-audit.sh"
USAGE = "shortcut-audit.sh <base-ref> --scope <path>... --tests <path>..."

# The markers are put together at run time: the audit also reads this file, as an added test.
DEBT = "TO" + "DO"
SKIPPED = "@pytest.mark." + "skip"
FAMILIES = {
    "suppression": ["x = 1  # no" + "qa", "x = f()  # type: " + "ignore", "// eslint-" + "disable-next-line", "# shellcheck " + "disable=SC2086"],
    "skipped or focused test": [SKIPPED, "it.sk" + "ip('a', f)", "describe.on" + "ly('a', f)"],
    "swallowed error": ["except " + "Exception:", "    except" + ":", "try { f() } catch " + "{}"],
    "debt marker": [f"# {DEBT} later", "# FIX" + "ME", "# HA" + "CK"],
    "sleep": ["time.sl" + "eep(1)", "await page.waitFor" + "Timeout(500)"],
}

FILES = {
    "src/a.py": "a = 1\n",
    "tests/test_a.py": "def test_one():\n    assert a == 1\n\n\ndef test_two():\n    run()\n",
}


def audit(root, *args, base="main", cwd=None, extra=None):
    return fixtures.run(SCRIPT, root.parent, cwd or root, base, *(args or ("--scope", "src/", "--tests", "tests/")), extra=extra)


def report(markers=(), removed=(), before=2, now=2, base="main"):
    """The whole output of the script for these hits."""
    lines = [f"== shortcut markers in added lines (vs {base})", *(markers or ["(none)"])]
    lines += ["", f"== assertions removed (vs {base})", *(removed or ["(none)"])]
    lines += ["", "== test counts (base -> now)", f"tests: {before} -> {now}"]
    return lines + (["test count decreased"] if now < before else [])


def expect(label, result, code, lines):
    """Exit code and stdout lines exactly, in order."""
    rc, out, err = result
    record(label, rc == code and out.splitlines() == lines, f"expected exit {code} and {lines!r}, got exit {rc} and {out.splitlines()!r}; stderr={err.strip()[-300:]!r}")


def test_clean_change_prints_none(tmp):
    root = make_repo(tmp, FILES)
    commit(root, {"src/a.py": "a = 1\nb = 2\n"})
    write(root, {"tests/test_b.py": "def test_three():\n    assert b == 2\n", "src/empty.py": ""})
    expect("a clean change", audit(root), 0, report(now=3))
    expect("a clean change, from a subdirectory", audit(root, cwd=root / "src"), 0, report(now=3))
    expect("no --tests: the --scope paths are used", audit(root, "--scope", "tests/"), 0, report(now=3))


def test_scope_paths_stand_in_for_absent_tests_paths_only(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"src/a.py": "a = 2\n", "tests/test_a.py": "a = 1\n"})
    expect("no --tests: what lies outside --scope is not read", audit(root, "--scope", "src/"), 0, report(before=0, now=0))
    write(root, {"src/a.py": f"# {DEBT}\n"})
    expect("a marker under --scope, no --tests", audit(root, "--scope", "src/"), 1, report([f"1:# {DEBT}"], before=0, now=0))


def test_untracked_file_git_ignores_is_not_read(tmp):
    root = make_repo(tmp, {**FILES, ".gitignore": "build/\n"})
    write(root, {"src/build/out.py": f"# {DEBT}\n"})
    expect("a marker in a build product git ignores", audit(root), 0, report())


def test_untracked_count_takes_no_link_and_no_unlisted_extension(tmp):
    """Neither may stand in for a deleted test."""
    root = make_repo(tmp, FILES)
    write(root, {"tests/test_a.py": "def test_one():\n    assert a == 1\n", "tests/new.vue": "it('one', f)\n"})
    write(tmp, {"outside.py": "def test_far():\n    run()\n"})
    (root / "tests" / "test_far.py").symlink_to(tmp / "outside.py")
    expect("a test deleted beside a new link and a new .vue file", audit(root), 1, report(now=1))


def test_marker_families(tmp):
    root = make_repo(tmp, FILES)
    for family, markers in FAMILIES.items():
        for marker in markers:
            write(root, {"src/a.py": f"a = 1\n{marker}\n"})
            expect(f"{family}: {marker!r} in a tracked file", audit(root), 1, report([f"1:{marker}"]))
            write(root, {"src/a.py": "a = 1\n", "src/new.py": f"{marker}\n"})
            expect(f"{family}: {marker!r} in an untracked file", audit(root), 1, report([f"src/new.py:1:{marker}"]))
            (root / "src" / "new.py").unlink()


def test_marker_word_in_a_path_is_not_a_hit(tmp):
    root = make_repo(tmp, FILES)
    for name in ("src/no" + "qa/ok.py", "src/clang-" + "tidy/run.py", f"src/{DEBT}.py", f"tests/{DEBT}/check.py"):
        write(root, {name: "x = 1\ny = 2\n"})
        expect(f"no marker in {name}, untracked", audit(root), 0, report())
        git(root, "add", name)
        expect(f"no marker in {name}, staged", audit(root), 0, report())
        write(root, {name: f"x = 1\n# {DEBT}\n"})
        expect(f"a marker on line 2 of {name}, staged", audit(root), 1, report([f"2:# {DEBT}"]))
        git(root, "rm", "-q", "-f", "--cached", name)
        expect(f"a marker on line 2 of {name}, untracked", audit(root), 1, report([f"{name}:2:# {DEBT}"]))
        (root / name).unlink()


def test_marker_present_at_base_not_reported(tmp):
    root = make_repo(tmp, {**FILES, "src/old.py": f"# {DEBT}\nx = 1\n"})
    write(root, {"src/old.py": f"# {DEBT}\nx = 2\n"})
    expect("a marker the base already had", audit(root), 0, report())
    write(root, {"src/old.py": "x = 2\n"})
    expect("a marker the change removed", audit(root), 0, report())


def test_assertion_removed(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"tests/test_a.py": FILES["tests/test_a.py"].replace("assert a == 1", "run()")})
    expect("an assertion removed under --tests", audit(root), 1, report(removed=["-    assert a == 1"]))


def test_count_decreased(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"tests/test_a.py": "def test_one():\n    assert a == 1\n"})
    expect("a test deleted", audit(root), 1, report(now=1))


def test_count_drop_of_an_indented_test(tmp):
    indented = {
        "tests/test_c.py": "class TestC:\n{}    def test_kept(self):\n        run()\n",
        "tests/c.test.ts": "describe('c', () => {{\n{}  it('kept', f)\n}})\n",
    }
    deleted = {"tests/test_c.py": "    def test_gone(self):\n        run()\n", "tests/c.test.ts": "\tit('gone', f)\n"}
    root = make_repo(tmp, {"src/a.py": "a = 1\n", **{name: body.format(deleted[name]) for name, body in indented.items()}})
    # A git whose regex library, like the one git uses on macOS, reads `\\s` as the letter s.
    write(tmp, {"posix/git": f"#!{sys.executable} -I\nimport os, re, sys\nargs = sys.argv[1:]\nif args[0] == 'grep':\n    args = [re.sub(r'\\\\([A-Za-z])', r'\\1', arg) for arg in args]\nos.execv({shutil.which('git')!r}, ['git', *args])\n"})
    (tmp / "posix" / "git").chmod(0o755)
    posix = {"PATH": f"{tmp / 'posix'}{os.pathsep}{os.environ['PATH']}"}
    for name, body in indented.items():
        write(root, {name: body.format("")})
        expect(f"an indented test deleted from {name}", audit(root), 1, report(before=4, now=3))
        expect(f"the same in {name} with a POSIX regex library", audit(root, extra=posix), 1, report(before=4, now=3))
        write(root, {name: body.format(deleted[name])})


def test_count_drop_in_each_script_extension(tmp):
    names = [f"tests/a.test.{ext}" for ext in ("js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts")]
    body = "test('one', f)\n"
    root = make_repo(tmp, {"src/a.py": "a = 1\n", **{name: body for name in names}})
    for name in names:
        write(root, {name: "f()\n"})
        expect(f"a test deleted from {name}", audit(root), 1, report(before=8, now=7))
        write(root, {name: body, f"tests/new{Path(name).suffix}": body})
        expect(f"a test added in an untracked {Path(name).suffix} file", audit(root), 0, report(before=8, now=9))
        (root / "tests" / f"new{Path(name).suffix}").unlink()


def test_misuse(tmp):
    root = make_repo(tmp, FILES)
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()

    def call(*args, cwd=root):
        return fixtures.run(SCRIPT, tmp, cwd, *args)

    misuse("no argument", call(), USAGE)
    header = (fixtures.BIN / SCRIPT).read_text(encoding="utf-8").split("\nset -uo pipefail\n")[0]
    usage = call()[2]
    record("the usage text is the whole header comment", usage.splitlines() == header.splitlines()[1:], f"stderr={usage!r}")
    misuse("no base ref", call("--scope", "src/"), USAGE)
    misuse("an unknown flag", call("main", "--scope", "src/", "--nope"), "unknown flag: --nope")
    misuse("a path before a flag", call("main", "src/", "--scope", "src/"), "path given before --scope/--tests: src/")
    misuse("no --scope path", call("main", "--tests", "tests/"), "at least one --scope path is required")
    misuse("an empty --scope path", call("main", "--scope", ""), "empty path")
    misuse("an empty --tests path", call("main", "--scope", "src/", "--tests", ""), "empty path")
    misuse("an unknown base ref", call("no-such-ref", "--scope", "src/"), "unknown base ref: no-such-ref")
    misuse("outside a git repository", call("main", "--scope", "src/", cwd=elsewhere), "not inside a git repository")


def test_unread_change_is_not_a_pass(tmp):
    root = make_repo(tmp, FILES)
    incomplete = "the audit is incomplete"
    write(root, {"src/a.py": f"# {DEBT}\n"})
    rc, out, err = audit(root, "--scope", "src/", "--tests", str(tmp / "outside"))
    record("a --tests path outside the repository", rc == 2 and incomplete in err, f"exit {rc}; stdout={out!r} stderr={err!r}")
    label = "an untracked file that cannot be read"
    if os.geteuid() == 0:
        skip(label, "running as root")
        return
    write(root, {"src/a.py": "a = 1\n", "src/locked.py": f"# {DEBT}\n"})
    (root / "src" / "locked.py").chmod(0)
    rc, out, err = audit(root)
    record(label, rc == 2 and incomplete in err, f"exit {rc}; stdout={out!r} stderr={err!r}")


def test_count_drop_with_a_tests_path_absent_at_base(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"tests/test_a.py": "def test_one():\n    assert a == 1\n", "newer/test_n.py": "n = 1\n"})
    expect("a tests path that is new, one that lost a test", audit(root, "--scope", "src/", "--tests", "tests/", "newer/"), 1, report(now=1))
    expect("a tests path that never existed", audit(root, "--scope", "src/", "--tests", "nowhere/", "tests/"), 1, report(now=1))


def test_count_drop_under_a_glob(tmp):
    kept = {"unit/deep/test_c.py": "def test_c():\n    run()\n"}
    root = make_repo(tmp, {"src/a.py": "a = 1\n", "unit/test_b.py": "def test_b():\n    run()\n", **kept})
    (root / "unit" / "test_b.py").unlink()
    for pattern in ("unit/**", "unit/**/*.py", "**/test_*.py", "unit/**.py", "unit/**_?.py", "un**.py"):
        expect(f"a test deleted under the glob {pattern}", audit(root, "--scope", "src/", "--tests", pattern), 1, report(now=1))
    for pattern in ("unit/*.py", "unit/test_?.py", f"{root}/unit/*.py"):
        expect(f"a test deleted under the glob {pattern}", audit(root, "--scope", "src/", "--tests", pattern), 1, report(before=1, now=0))


def test_star_stays_within_one_segment(tmp):
    root = make_repo(tmp, {"src/a.py": "a = 1\n", "unit/test_b.py": "def test_b():\n    assert b == 1\n", "unit/deep/test_c.py": "def test_c():\n    assert c == 1\n"})
    write(root, {"unit/deep/test_c.py": f"# {DEBT}\ndef test_c():\n    run()\n", "unit/deep/test_d.py": f"# {DEBT}\ndef test_d():\n    run()\n"})
    for pattern, count in (("unit/*.py", 1), ("unit?*.py", 0), ("*.py", 0)):
        expect(f"changes in a deeper directory, --tests {pattern}", audit(root, "--scope", "src/", "--tests", pattern), 0, report(before=count, now=count))
        expect(f"changes in a deeper directory, --scope {pattern}", audit(root, "--scope", pattern, "--tests", "src/"), 0, report(before=0, now=0))
    (root / "unit" / "test_b.py").unlink()
    expect("a test added in a deeper directory hides no deleted one", audit(root, "--scope", "src/", "--tests", "unit/*.py"), 1, report(removed=["-    assert b == 1"], before=1, now=0))


def test_count_drop_with_overlapping_or_unexported_paths(tmp):
    root = make_repo(tmp, {**FILES, ".gitattributes": "tests/ export-ignore\n"})
    write(root, {"tests/test_a.py": "def test_one():\n    assert a == 1\n"})
    expect("each test counted once, export-ignore or not", audit(root, "--scope", "src/", "--tests", "tests/", "tests/test_a.py"), 1, report(now=1))


def test_marker_in_tests_path_outside_scope(tmp):
    root = make_repo(tmp, FILES)
    body = "def test_one():\n    assert a == 1\n\n\n{}def test_two():\n    run()\n"
    write(root, {"tests/test_a.py": body.format(f"{SKIPPED}\n")})
    expect("a skip marker added to a tracked test file", audit(root), 1, report([f"1:{SKIPPED}"]))
    expect("a file under --scope and --tests is read once", audit(root, "--scope", ".", "--tests", "tests/"), 1, report([f"1:{SKIPPED}"]))
    write(root, {"tests/test_a.py": FILES["tests/test_a.py"], "tests/test_b.py": f"{SKIPPED}\n"})
    expect("a skip marker in an untracked test file", audit(root), 1, report([f"tests/test_b.py:1:{SKIPPED}"]))


def test_marker_on_line_starting_with_plus_plus(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"src/a.py": f"a = 1\n++i; // {DEBT}\n++ b/x {DEBT}\n"})
    expect("markers on added lines that start with ++", audit(root), 1, report([f"1:++i; // {DEBT}", f"2:++ b/x {DEBT}"]))


def test_git_configuration_hides_nothing(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"src/a.py": f"# {DEBT}\n", "tests/test_a.py": "def test_one():\n    run()\n"})
    expected = report([f"1:# {DEBT}"], ["-    assert a == 1"], now=1)
    for key, value in (("diff.external", "true"), ("color.diff", "always"), ("color.ui", "always"), ("diff.noprefix", "true"), ("diff.algorithm", "patience"), ("submodule.recurse", "true"), ("grep.lineNumber", "true"), ("grep.column", "true"), ("grep.fullName", "true"), ("grep.patternType", "perl"), ("diff.relative", "true"), ("diff.interHunkContext", "5"), ("diff.ignoreSubmodules", "all"), ("diff.wordRegex", "."), ("diff.colorMoved", "zebra")):
        git(root, "config", key, value)
        expect(f"with {key}={value}", audit(root), 1, expected)
        git(root, "config", "--unset", key)
    git(root, "config", "diff.quiet.textconv", "true")
    write(root, {".git/info/attributes": "*.py diff=quiet\n"})
    expect("with a textconv filter", audit(root), 1, expected)
    git(root, "config", "--unset", "diff.quiet.textconv")
    git(root, "config", "diff.quiet.command", "true")
    expect("with an external diff driver set by an attribute", audit(root), 1, expected)


def test_git_environment_hides_nothing(tmp):
    root = make_repo(tmp, {**FILES, "Tests/test_z.py": "def test_z():\n    run()\n"})
    write(root, {"src/a.py": f"# {DEBT}\n", "tests/test_a.py": "def test_one():\n    run()\n"})
    expected = report([f"1:# {DEBT}"], ["-    assert a == 1"], now=1)
    for name in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
        for paths in (("src/", "tests/"), ("sr?/*.py", "test?/*.py")):
            expect(f"with {name}=1, paths {paths}", audit(root, "--scope", paths[0], "--tests", paths[1], extra={name: "1"}), 1, expected)


def test_tracked_test_file_matching_an_ignore_rule_is_counted(tmp):
    root = make_repo(tmp, FILES)
    write(root, {".git/info/exclude": "tests/\n", "src/a.py": "a = 2\n"})
    expect("tracked tests under an ignored directory, no test touched", audit(root), 0, report())
    write(root, {".git/info/exclude": "", "ignored-by-the-user": "test_*.py\n"})
    git(root, "config", "core.excludesFile", str(root / "ignored-by-the-user"))
    expect("tracked tests the user's core.excludesFile matches, no test touched", audit(root), 0, report())
    write(root, {"tests/test_ignored.py": "def test_three():\n    run()\n", "tests/check_new.py": "def test_four():\n    run()\n"})
    expect("an ignored untracked test is not counted, another one is", audit(root), 0, report(now=3))


def test_copy_detection_setting_hides_no_marker(tmp):
    body = "".join(f"line_{i} = {i}\n" for i in range(20)) + f"# {DEBT}\n"
    root = make_repo(tmp, {**FILES, "src/m.py": body})
    write(root, {"src/m.py": body + "z = 1\n", "src/copy.py": body})
    git(root, "add", "--all")
    expect("a marker in a copied file", audit(root), 1, report([f"21:# {DEBT}"]))
    git(root, "config", "diff.renames", "copies")
    expect("the same with diff.renames=copies", audit(root), 1, report([f"21:# {DEBT}"]))


def test_rename_detection_setting_changes_nothing(tmp):
    body = "def test_one():\n    assert a == 1\n" + "".join(f"line_{i} = {i}\n" for i in range(20))
    root = make_repo(tmp, {"src/a.py": "a = 1\n", "tests/test_a.py": body})
    git(root, "mv", "tests/test_a.py", "tests/test_b.py")
    expect("a test file renamed", audit(root), 0, report(before=1, now=1))
    git(root, "config", "diff.renames", "false")
    expect("the same with diff.renames=false", audit(root), 0, report(before=1, now=1))


def test_rename_limit_setting_changes_nothing(tmp):
    body = "def test_{0}():\n    assert {0} == 1\n" + "".join(f"line_{i} = {i}\n" for i in range(20))
    root = make_repo(tmp, {"src/a.py": "a = 1\n", **{f"tests/test_{n}.py": body.format(n) for n in "ab"}})
    for name in "ab":
        git(root, "mv", f"tests/test_{name}.py", f"tests/test_{name}_moved.py")
        write(root, {f"tests/test_{name}_moved.py": body.format(name) + "z = 1\n"})
    expect("two test files renamed and edited", audit(root), 0, report())
    git(root, "config", "diff.renameLimit", "1")
    expect("the same with diff.renameLimit=1", audit(root), 0, report())


def test_marker_in_a_tracked_file_git_treats_as_binary(tmp):
    root = make_repo(tmp, FILES)
    write(root, {".git/info/attributes": "*.py -diff\n", "src/a.py": f"# {DEBT}\n", "tests/test_a.py": FILES["tests/test_a.py"].replace("assert a == 1", "run()")})
    expect("a source file with the -diff attribute", audit(root), 1, report([f"1:# {DEBT}"], ["-    assert a == 1"]))
    write(root, {".git/info/attributes": "", "src/a.py": f"nul = '\0'\n# {DEBT}\n", "tests/test_a.py": FILES["tests/test_a.py"]})
    expect("a source file that holds a NUL byte", audit(root), 1, report([f"2:# {DEBT}"]))


def test_glob_that_names_directories(tmp):
    root = make_repo(tmp, {"src/a.py": "a = 1\n", "packages/x/tests/unit/test_a.py": FILES["tests/test_a.py"]})
    write(root, {"packages/x/tests/unit/test_a.py": f"{SKIPPED}\ndef test_one():\n    assert a == 1\n"})
    for pattern in ("packages/*/tests/", "packages/*/tests", "packages/?/tests/", "packages/**/tests/", "packages/x/**/tests/", "**/tests"):
        hits = report([f"1:{SKIPPED}"], now=1)
        expect(f"a test deleted and one skipped, --tests {pattern}", audit(root, "--scope", "src/", "--tests", pattern), 1, hits)
        expect(f"a skip marker added, --scope {pattern}", audit(root, "--scope", pattern, "--tests", "nowhere/"), 1, report([f"1:{SKIPPED}"], before=0, now=0))


def test_index_state_changes_nothing(tmp):
    root = make_repo(tmp, FILES)
    for name in FILES:
        os.utime(root / name, (1, 1))
    expect("files touched but not changed", audit(root), 0, report())
    write(root, {"src/new.py": f"# {DEBT}\n"})
    git(root, "add", "--intent-to-add", "src/new.py")
    expect("a marker in a file added with --intent-to-add", audit(root), 1, report([f"1:# {DEBT}"]))


def test_directory_named_like_an_excluded_file_is_read(tmp):
    root = make_repo(tmp, FILES)
    for name in ("src/x.bin/a.py", "src/yarn.lock/a.py"):
        write(root, {name: f"# {DEBT}\n"})
        expect(f"a marker in {name}, untracked", audit(root), 1, report([f"{name}:1:# {DEBT}"]))
        git(root, "add", name)
        expect(f"a marker in {name}, tracked", audit(root), 1, report([f"1:# {DEBT}"]))
        git(root, "rm", "-q", "-f", name)


def test_path_argument_forms(tmp):
    root = make_repo(tmp, {**FILES, "src/[id]/p.py": "p = 1\n"})
    write(root, {"src/[id]/p.py": f"# {DEBT}\n"})
    for path in ("src/[id]/", "./src/**/*.py", f"{root}/src/**/", f"{root}/s?c", "src/"):
        expect(f"a marker under --scope {path}", audit(root, "--scope", path, "--tests", "tests/"), 1, report([f"1:# {DEBT}"]))


def test_glob_with_other_special_characters_is_literal(tmp):
    root = make_repo(tmp, {"src/a.py": "a = 1\n", "app/[id]/test_p.py": FILES["tests/test_a.py"], "app/i/test_i.py": "i = 1\n"}, name="re[po]")
    write(root, {"app/[id]/test_p.py": f"{SKIPPED}\ndef test_one():\n    run()\n", "app/i/test_i.py": f"# {DEBT}\n"})
    marker, removed = [f"1:{SKIPPED}"], ["-    assert a == 1"]
    for pattern in ("app/[id]/*.py", "app/[id]/**", "app/[id]/**/*.py", "a?p/[id]/", "**/[id]", f"{root}/app/[id]/*.py", f"{root}/**/[id]/"):
        expect(f"a change under a directory with brackets, --tests {pattern}", audit(root, "--scope", "src/", "--tests", pattern), 1, report(marker, removed, now=1))
        expect(f"a marker under a directory with brackets, --scope {pattern}", audit(root, "--scope", pattern, "--tests", "nowhere/"), 1, report(marker, before=0, now=0))
    write(root, {"app/[id]/test_p.py": FILES["tests/test_a.py"], "app/i/test_i.py": "i = 1\n", "app/[id]/new.py": f"# {DEBT}\n"})
    expect("an untracked file under a glob with brackets", audit(root, "--scope", "app/[id]/*.py", "--tests", "src/"), 1, report([f"app/[id]/new.py:1:# {DEBT}"], before=0, now=0))
    write(root, {"back\\[x]/b.py": f"# {DEBT}\n"})
    expect("a glob with a backslash", audit(root, "--scope", "back\\[x]/*.py", "--tests", "src/"), 1, report([f"back\\[x]/b.py:1:# {DEBT}"], before=0, now=0))


def test_plain_path_with_special_characters_is_literal(tmp):
    root = make_repo(tmp, {"src/a.py": "a = 1\n", "app/[id].py": FILES["tests/test_a.py"], "app/i.py": FILES["tests/test_a.py"]}, name="re[po]")
    write(root, {"app/i.py": f"# {DEBT}\n", "app/d.py": f"# {DEBT}\ndef test_d():\n    run()\n"})
    for path in ("app/[id].py", "./app/[id].py", f"{root}/app/[id].py"):
        expect(f"changes beside the file, --tests {path}", audit(root, "--scope", "src/", "--tests", path), 0, report())
        expect(f"changes beside the file, --scope {path}", audit(root, "--scope", path, "--tests", "src/"), 0, report(before=0, now=0))
    write(root, {"app/[id].py": f"{SKIPPED}\ndef test_one():\n    run()\n"})
    for path in ("app/[id].py", "./app/[id].py", f"{root}/app/[id].py"):
        expect(f"a change in the file itself, --tests {path}", audit(root, "--scope", "src/", "--tests", path), 1, report([f"1:{SKIPPED}"], ["-    assert a == 1"], now=1))
    write(root, {":(top)x.py": f"# {DEBT}\n"})
    for path in (":(top)x.py", ":(top)x.*"):
        expect(f"a file named like a git path with options, --scope {path}", audit(root, "--scope", path, "--tests", "src/"), 1, report([f":(top)x.py:1:# {DEBT}"], before=0, now=0))


def test_untracked_file_named_like_the_script_is_read(tmp):
    root = make_repo(tmp, FILES)
    write(root, {f"src/{SCRIPT}": f"# {DEBT}\n"})
    expect("a marker in an untracked file named like the script", audit(root), 1, report([f"src/{SCRIPT}:1:# {DEBT}"]))
    git(root, "add", f"src/{SCRIPT}")
    expect("the same once staged", audit(root), 1, report([f"1:# {DEBT}"]))


def test_untracked_file_named_dash(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"-": f"# {DEBT} in dash\n", "src/new.py": f"# {DEBT}\n"})
    expect("a file named - and one listed after it", audit(root, "--scope", ".", "--tests", "tests/"), 1, report([f"./-:1:# {DEBT} in dash", f"src/new.py:1:# {DEBT}"]))


def test_untracked_link_not_followed(tmp):
    root = make_repo(tmp, {**FILES, "src/legacy.py": f"# {DEBT}\n"})
    write(tmp, {"outside.txt": f"{DEBT} from outside the repository\n"})
    links = {"src/compat.py": "legacy.py", "src/outside.txt": tmp / "outside.txt", "tests/outside.txt": tmp / "outside.txt", "tests/missing.txt": "nowhere"}
    for name, target in links.items():
        (root / name).symlink_to(target)
        expect(f"an untracked link {name}", audit(root), 0, report())
        git(root, "add", name)
        expect(f"the link {name} once staged", audit(root), 0, report())
        git(root, "rm", "-q", "-f", name)


def test_untracked_file_name_forms(tmp):
    root = make_repo(tmp, FILES)
    for name in ("caf\u00e9.py", "two words.py", "back\\slash.py", " lead.py"):
        write(root, {f"src/{name}": f"# {DEBT}\n"})
        expect(f"a marker in an untracked file named {name!r}", audit(root), 1, report([f"src/{name}:1:# {DEBT}"]))
        (root / "src" / name).unlink()


def test_untracked_nested_repository_skipped(tmp):
    root = make_repo(tmp, FILES)
    nested = root / "src" / "nested"
    nested.mkdir()
    git(nested, "init", "-q")
    write(nested, {"n.py": f"# {DEBT}\n"})
    commit(nested)
    expect("an untracked nested repository does not stop the audit", audit(root), 0, report())


def test_limit_commented_out_code_not_reported(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"src/a.py": "a = 1\n# b = compute(a)\n# if b:\n#     save(b)\n"})
    expect("a block of commented-out code", audit(root), 0, report())


def test_limit_generated_and_binary_files_not_read(tmp):
    names = ("src/logo.png", "src/icon.svg", "src/uv.lock", "package-lock.json")
    root = make_repo(tmp, {**FILES, **{name: "x\n" for name in names}})
    write(root, {name: f"{DEBT}\n" for name in names})
    expect("markers in tracked lock files and images", audit(root, "--scope", ".", "--tests", "tests/"), 0, report())
    write(root, {f"src/new/{Path(name).name}": f"{DEBT}\n" for name in names})
    expect("the same in untracked ones", audit(root, "--scope", ".", "--tests", "tests/"), 0, report())
    write(root, {"src/not-uv.lock": f"{DEBT}\n"})
    expect("a name that only ends like a lock file is read", audit(root), 1, report([f"src/not-uv.lock:1:{DEBT}"]))


def test_limit_test_in_unlisted_extension_not_counted(tmp):
    root = make_repo(tmp, {**FILES, "tests/a.test.vue": "it('one', f)\nit('two', f)\n"})
    write(root, {"tests/a.test.vue": "it('one', f)\n"})
    expect("a test deleted from a file whose extension the script does not list", audit(root), 0, report())


def test_limit_glob_covers_a_directory_it_names(tmp):
    root = make_repo(tmp, {"src/a.py": "a = 1\n", "unit/test_b.py": "def test_b():\n    run()\n"})
    (root / "unit" / "test_b.py").unlink()
    write(root, {"unit/deep/test_c.py": "def test_c():\n    run()\n"})
    expect("a test added under a directory `unit/*` names hides a deleted one", audit(root, "--scope", "src/", "--tests", "unit/*"), 0, report(before=1, now=1))


def test_limit_glob_expanded_by_the_shell(tmp):
    root = make_repo(tmp, {**FILES, "tests/test_b.py": "def test_three():\n    assert b == 2\n"})
    (root / "tests" / "test_b.py").unlink()
    expanded = [str(path.relative_to(root)) for path in root.glob("tests/*.py")]
    expect("a deleted test file, the glob expanded before the script sees it", audit(root, "--scope", "src/", "--tests", *expanded), 0, report())
    expect("the same with the glob passed as written", audit(root, "--scope", "src/", "--tests", "tests/*.py"), 1, report(removed=["-    assert b == 2"], before=3))


def test_limit_swapped_test_keeps_count(tmp):
    root = make_repo(tmp, FILES)
    write(root, {"tests/test_a.py": FILES["tests/test_a.py"].replace("test_two", "test_other")})
    expect("one test deleted and another added", audit(root), 0, report())


def test_limit_base_tip_not_branch_point(tmp):
    root = make_repo(tmp, {**FILES, "src/old.py": f"# {DEBT}\n"})
    commit(root, {"src/a.py": "a = 1\nb = 2\n"})
    advance_base(root, {"tests/test_b.py": "def test_three():\n    assert b == 2\n", "src/old.py": "x = 1\n"})
    expect("what only the base changed is held against the change", audit(root), 1, report([f"2:# {DEBT}"], ["-    assert b == 2"], before=3))
    point = git(root, "merge-base", "main", "HEAD")
    expect("the same change against the branch point", audit(root, base=point), 0, report(base=point))


if __name__ == "__main__":
    fixtures.main(globals())
