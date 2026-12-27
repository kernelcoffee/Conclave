#!/usr/bin/env python3
"""Offline tests for plugins/conclave/bin/freeze.sh.

    python3 -I tests/test_gate_freeze.py

The case named test_limit_* shows what the gate does not see. Exit 1 when a case fails.
"""

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate_fixtures as fixtures
from gate_fixtures import expect, make_repo, misuse, record, write

SCRIPT = "freeze.sh"
USAGE = "freeze.sh freeze <file>..."
FILES = {"tests/a.py": "a = 1\n", "tests/my file.py": "b = 2\n", "src/c.py": "c = 3\n"}


# Some `sha256sum` implementations write a name that holds a space in single quotes in the
# status lines of `--check` (seen on the CI runner); GNU coreutils 9.10 writes it bare.
# The cases assert the verdict after the name, so the quotes are taken off before the
# comparison.
QUOTED_NAME = re.compile(r"^'(.+)': (.*)$")


def plain_names(out):
    return "".join(QUOTED_NAME.sub(r"\1: \2", line) + "\n" for line in out.splitlines())


def freeze(root, *args, cwd=None, stdin=""):
    rc, out, err = fixtures.run(SCRIPT, root.parent, cwd or root, *args, stdin=stdin)
    return rc, plain_names(out), err


def test_status_lines_read_the_same_quoted_or_bare(tmp):
    bare = "tests/a.py: OK\ntests/my file.py: FAILED open or read\n"
    quoted = "tests/a.py: OK\n'tests/my file.py': FAILED open or read\n"
    record("status lines: a bare name is left as it is", plain_names(bare) == bare, repr(plain_names(bare)))
    record("status lines: a quoted name reads as a bare one", plain_names(quoted) == bare, repr(plain_names(quoted)))
    sum_line = "0" * 64 + "  tests/my file.py\n"
    record("status lines: a sum line is left as it is", plain_names(sum_line) == sum_line, repr(plain_names(sum_line)))
    record("status lines: no output stays no output", plain_names("") == "", repr(plain_names("")))


def sums(*names):
    """The sum lines of FILES, computed here and not by the script."""
    return [f"{hashlib.sha256(FILES[name].encode()).hexdigest()}  {name}" for name in names]


def frozen(root):
    """What `freeze` records for the two test files."""
    _, out, _ = freeze(root, "freeze", "tests/a.py", "tests/my file.py")
    return out


def test_freeze_prints_sums_relative_to_root(tmp):
    root = make_repo(tmp, FILES)
    expect("freeze: relative paths", freeze(root, "freeze", "tests/a.py", "tests/my file.py"), 0, sums("tests/a.py", "tests/my file.py"))
    expect("freeze: absolute paths", freeze(root, "freeze", f"{root}/tests/a.py", f"{root}/src/c.py"), 0, sums("tests/a.py", "src/c.py"))
    expect("freeze: run from a subdirectory", freeze(root, "freeze", "tests/a.py", cwd=root / "src"), 0, sums("tests/a.py"))


def test_verify_identical(tmp):
    root = make_repo(tmp, FILES)
    recorded = frozen(root)
    intact = ["tests/a.py: OK", "tests/my file.py: OK"]
    expect("verify: unchanged files", freeze(root, "verify", stdin=recorded), 0, intact)
    expect("verify: run from a subdirectory", freeze(root, "verify", cwd=root / "src", stdin=recorded), 0, intact)
    write(root, {"src/c.py": "changed\n"})
    expect("verify: a file that was not frozen changed", freeze(root, "verify", stdin=recorded), 0, intact)


def test_verify_changed_or_missing(tmp):
    root = make_repo(tmp, FILES)
    recorded = frozen(root)
    write(root, {"tests/a.py": "a = 1 \n"})
    expect("verify: one byte added to a frozen file", freeze(root, "verify", stdin=recorded), 1, ["tests/a.py: FAILED", "tests/my file.py: OK"])
    (root / "tests" / "a.py").unlink()
    expect("verify: a frozen file is gone", freeze(root, "verify", stdin=recorded), 1, ["tests/a.py: FAILED open or read", "tests/my file.py: OK"])


def test_verify_damaged_sums(tmp):
    """The sums travel through a prompt and the lead's saved state: a line that is no longer one must not pass."""
    root = make_repo(tmp, FILES)
    first, second = frozen(root).splitlines()
    for label, damaged in (
        ("a sum cut short", f"{first}\n{second[8:]}\n"),
        ("a line of text among the sums", f"{first}\nsha256 sums of the tests\n{second}\n"),
        ("no sum at all", "nothing to see\n"),
    ):
        rc, out, err = freeze(root, "verify", stdin=damaged)
        record(f"verify: {label}", rc == 1, f"expected exit 1, got exit {rc}; stdout={out!r} stderr={err!r}")


def test_misuse(tmp):
    root = make_repo(tmp, FILES)
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()
    misuse("no command", freeze(root), USAGE)
    misuse("an unknown command", freeze(root, "thaw"), "unknown command: thaw")
    misuse("freeze without a file", freeze(root, "freeze"), "freeze needs at least one file")
    misuse("freeze with a missing file", freeze(root, "freeze", "tests/a.py", "tests/gone.py"), "no such file: tests/gone.py")
    misuse("verify with an argument", freeze(root, "verify", "tests/a.py", stdin=frozen(root)), "verify takes no arguments")
    misuse("verify with empty standard input", freeze(root, "verify"), "no checksums on stdin")
    misuse("verify with blank standard input", freeze(root, "verify", stdin=" \n\n"), "no checksums on stdin")
    misuse("outside a git repository", freeze(root, "verify", cwd=elsewhere, stdin=frozen(root)), "not inside a git repository")


def test_limit_unlisted_file_not_seen(tmp):
    root = make_repo(tmp, FILES)
    recorded = frozen(root)
    write(root, {"tests/new.py": "n = 1\n"})
    expect("a new test beside the frozen ones", freeze(root, "verify", stdin=recorded), 0, ["tests/a.py: OK", "tests/my file.py: OK"])


if __name__ == "__main__":
    fixtures.main(globals())
