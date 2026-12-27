#!/usr/bin/env python3
"""Offline tests for plugins/conclave/bin/scope-check.sh.

    python3 -I tests/test_gate_scope_check.py

The cases named test_limit_* show what the gate does not see, or reports although the change
is in scope. Exit 1 when a case fails.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate_fixtures as fixtures
from gate_fixtures import commit, expect, git, make_repo, misuse, write

SCRIPT = "scope-check.sh"
USAGE = "scope-check.sh <base-ref> <prefix-or-glob>..."


def check(root, *args, cwd=None):
    return fixtures.run(SCRIPT, root.parent, cwd or root, *args)


def out_of_scope(*names):
    return [f"out of scope: {name}" for name in names]


def change_in_each_state(root, directory):
    """One committed, one staged, one unstaged and one untracked change; their paths."""
    names = [f"{directory}/a{i}.py" for i in range(1, 5)]
    commit(root, {names[0]: "committed\n"})
    write(root, {names[1]: "staged\n"})
    git(root, "add", names[1])
    write(root, {names[2]: "unstaged\n", names[3]: "untracked\n"})
    return names


def test_in_scope_each_argument_form(tmp):
    root = make_repo(tmp, {"src/a2.py": "2\n", "src/a3.py": "3\n", "other/b.py": "b\n"})
    names = change_in_each_state(root, "src")
    forms = {
        "a prefix ending in /": ["src/"],
        "a glob with *": ["src/*.py"],
        "a glob with ?": ["src/a?.py"],
        "a glob with ** at the end": ["src/**"],
        "a glob with **/ spanning no directory": ["src/**/a*.py"],
        "a glob with **/ at the start": ["**/a*.py"],
        "exact paths": names,
        "an absolute prefix": [f"{root}/src/"],
        "absolute paths": [f"{root}/{name}" for name in names],
        "an absolute glob": [f"{root}/src/*.py"],
    }
    for label, arguments in forms.items():
        expect(f"in scope: {label}", check(root, "main", *arguments), 0, [])
    expect("in scope: run from a subdirectory", check(root, "main", "src/", cwd=root / "other"), 0, [])
    commit(root)
    expect("in scope: nothing differs from the base", check(root, "HEAD", "nowhere/"), 0, [])


def test_out_of_scope_lines(tmp):
    root = make_repo(tmp, {"src/a2.py": "2\n", "src/a3.py": "3\n", "lib/gone.py": "g\n", "lib/kept.py": "k\n"})
    names = change_in_each_state(root, "src")
    for label, arguments in {
        "another prefix": ["lib/"],
        "a directory without its /": ["src"],
        "a glob for another extension": ["src/*.js"],
        "a dot in a glob is a dot": ["sr./a?.py"],
        "* stays inside one directory": ["*.py", "*"],
        "? is one character": ["src/?.py"],
        "a prefix that is only part of the path": ["rc/"],
    }.items():
        expect(f"out of scope: {label}", check(root, "main", *arguments), 1, out_of_scope(*names))
    expect("out of scope: only the files outside are printed", check(root, "main", names[0], names[3]), 1, out_of_scope(names[1], names[2]))
    (root / "lib" / "gone.py").unlink()
    expect("out of scope: a deleted file", check(root, "main", "src/"), 1, out_of_scope("lib/gone.py"))


def test_other_special_characters_are_literal(tmp):
    """Only `*` and `?` are special: a directory named with brackets admits no neighbour a pattern would match."""
    root = make_repo(tmp, {"README": "r\n"})
    for name, neighbour, forms in (
        ("app/[id]/p.py", "app/i/p.py", ["app/[id]/", "app/[id]/p.py", "app/[id]/*.py", "app/[id]/**", "**/[id]/?.py"]),
        ("app/(auth)/p.py", "app/auth/p.py", ["app/(auth)/", "app/(auth)/*", "**/(auth)/**"]),
        ("src/$lib/p.js", "src/lib/p.js", ["src/$lib/", "src/$lib/*.js"]),
        ("a+b/p.js", "aab/p.js", ["a+b/", "a+b/*.js"]),
        ("x{1,2}/p.js", "xx/p.js", ["x{1,2}/", "x{1,2}/*.js"]),
        ("p|q/p.js", "p", ["p|q/", "p|q/*.js"]),
    ):
        write(root, {name: "x\n"})
        for form in forms:
            expect(f"in scope: {name} under {form}", check(root, "main", form), 0, [])
        (root / name).unlink()
        write(root, {neighbour: "x\n"})
        for form in forms:
            expect(f"out of scope: {neighbour} under {form}", check(root, "main", form), 1, out_of_scope(neighbour))
        (root / neighbour).unlink()


def test_misuse(tmp):
    root = make_repo(tmp, {"src/a.py": "a\n"})
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()
    misuse("no argument", check(root), USAGE)
    misuse("a base ref and no prefix", check(root, "main"), USAGE)
    misuse("a first argument starting with --", check(root, "--base", "main", "src/"), USAGE)
    misuse("an unknown base ref", check(root, "no-such-ref", "src/"), "unknown base ref: no-such-ref")
    misuse("an empty prefix", check(root, "main", "src/", ""), "empty prefix")
    misuse("the repository root as an absolute prefix", check(root, "main", f"{root}/"), "empty prefix")
    misuse("outside a git repository", check(root, "main", "src/", cwd=elsewhere), "not inside a git repository")


def test_git_failure_is_not_a_pass(tmp):
    root = make_repo(tmp, {"src/a.py": "a\n"})
    write(root, {"other/b.py": "b\n"})
    (root / ".git" / "index").write_bytes(b"not an index")
    misuse("git cannot list the changes", check(root, "main", "src/"), "git could not list the changed files")


def test_base_ref_named_like_a_directory(tmp):
    root = make_repo(tmp, {"main/a.py": "a\n", "src/a.py": "a\n"})
    write(root, {"src/a.py": "changed\n", "main/a.py": "changed\n"})
    expect("the base ref main beside a directory main/", check(root, "main", "src/"), 1, out_of_scope("main/a.py"))
    expect("the same with every change in scope", check(root, "main", "src/", "main/"), 0, [])


def test_rename_out_of_unowned_path_flagged(tmp):
    root = make_repo(tmp, {"other/moved.py": "one\ntwo\nthree\nfour\n", "src/a.py": "a\n"})
    git(root, "mv", "other/moved.py", "src/moved.py")
    expect("a staged move into an allowed path", check(root, "main", "src/"), 1, out_of_scope("other/moved.py"))
    commit(root)
    expect("a committed move into an allowed path", check(root, "main", "src/"), 1, out_of_scope("other/moved.py"))
    expect("a move between two allowed paths", check(root, "main", "src/", "other/"), 0, [])


def test_limit_ignored_file_not_seen(tmp):
    root = make_repo(tmp, {".gitignore": "build/\n", "src/a.py": "a\n"})
    write(root, {"build/out.py": "o\n"})
    expect("a file git ignores, outside every argument", check(root, "main", "src/"), 0, [])


def test_limit_quoted_path_reported(tmp):
    root = make_repo(tmp, {"src/a.py": "a\n"})
    write(root, {"src/caf\u00e9.py": "c\n"})
    quoted = 'src/caf\\303\\251.py'
    expect("an untracked in-scope file with a non-ASCII name", check(root, "main", "src/"), 1, [f'out of scope: "{quoted}"'])
    commit(root)
    expect("a committed in-scope file with a non-ASCII name", check(root, "main", "src/"), 1, [f'out of scope: "{quoted}"'])


def test_line_break_in_a_name_forges_no_line(tmp):
    root = make_repo(tmp, {"src/a.py": "a\n"})
    write(root, {"x\nout of scope: src/a.py": "x\n"})
    expect("a file name with a line break stays on one line", check(root, "main", "src/"), 1, ['out of scope: "x\\nout of scope: src/a.py"'])


def test_limit_base_tip_not_branch_point(tmp):
    root = make_repo(tmp, {"src/a.py": "a\n", "other/b.py": "b\n"})
    commit(root, {"src/a.py": "changed\n"})
    fixtures.advance_base(root, {"other/b.py": "changed on the base only\n"})
    expect("a file changed only on the base", check(root, "main", "src/"), 1, out_of_scope("other/b.py"))
    expect("the same change against the branch point", check(root, git(root, "merge-base", "main", "HEAD"), "src/"), 0, [])


if __name__ == "__main__":
    fixtures.main(globals())
