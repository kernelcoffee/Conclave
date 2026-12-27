#!/usr/bin/env python3
"""Offline tests for plugins/conclave/bin/diff-coverage.sh.

    python3 -I tests/test_gate_diff_coverage.py

The third-party tool is a stub that records its arguments and exits with the code the case
chooses: the wrapper is proven, diff-cover is not. PATH is one temporary directory with only
what the wrapper needs, so no installed diff-cover, Python module or pipx is ever run. Exit 1
when a case fails.
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate_fixtures as fixtures
from gate_fixtures import make_repo, misuse, record

SCRIPT = "diff-coverage.sh"
USAGE = "diff-coverage.sh <report> <base-ref> <fail-under>"
FILES = {"src/a.py": "a\n", "coverage.xml": "<coverage/>\n"}


def make_path(tmp, stub=True):
    """A directory to use as the whole PATH: links to git, sed and cat, and the stub when asked."""
    tools = tmp / ("tools" if stub else "tools-without-stub")
    tools.mkdir()
    for name in ("git", "sed", "cat"):
        (tools / name).symlink_to(shutil.which(name))
    if stub:
        diff_cover = tools / "diff-cover"
        diff_cover.write_text(f'#!{fixtures.BASH}\nprintf \'%s\\n\' "$@" > "$STUB_LOG"\nexit "$STUB_EXIT"\n', encoding="utf-8")
        diff_cover.chmod(0o755)
    return tools


def cover(root, tools, *args, cwd=None, stub_exit=0):
    """The script's result, and the arguments the stub received (None when it was not run)."""
    log = root.parent / "stub.log"
    log.unlink(missing_ok=True)
    extra = {"PATH": str(tools), "STUB_LOG": str(log), "STUB_EXIT": str(stub_exit)}
    result = fixtures.run(SCRIPT, root.parent, cwd or root, *args, extra=extra)
    return result, log.read_text(encoding="utf-8").splitlines() if log.exists() else None


def test_misuse(tmp):
    root = make_repo(tmp, FILES)
    tools = make_path(tmp)
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir()
    threshold = "fail-under must be an integer 0-100"
    for label, args, cwd, reason in (
        ("no argument", [], root, USAGE),
        ("two arguments", ["coverage.xml", "main"], root, USAGE),
        ("a threshold that is not a number", ["coverage.xml", "main", "abc"], root, threshold),
        ("a threshold above 100", ["coverage.xml", "main", "101"], root, threshold),
        ("a threshold below 0", ["coverage.xml", "main", "-1"], root, threshold),
        ("a threshold with decimals", ["coverage.xml", "main", "80.5"], root, threshold),
        ("a missing report", ["gone.xml", "main", "80"], root, "coverage report not found: gone.xml"),
        ("an unknown base ref", ["coverage.xml", "no-such-ref", "80"], root, "unknown base ref: no-such-ref"),
        ("an unknown argument", ["coverage.xml", "main", "80", "--nope"], root, "unknown argument: --nope"),
        ("--src-root without a value", ["coverage.xml", "main", "80", "--src-root"], root, USAGE),
        ("outside a git repository", ["coverage.xml", "main", "80"], elsewhere, "not inside a git repository"),
    ):
        result, received = cover(root, tools, *args, cwd=cwd)
        misuse(label, result, reason)
        record(f"{label}: diff-cover is not run", received is None, f"the stub received {received!r}")


def test_no_diff_cover_found(tmp):
    root = make_repo(tmp, FILES)
    result, _ = cover(root, make_path(tmp, stub=False), "coverage.xml", "main", "80")
    misuse("no diff-cover, no Python module, no pipx", result, "diff-cover is not installed")
    record("the install hint names a command", "pip install diff-cover" in result[2], f"stderr={result[2]!r}")


def test_tool_found_off_the_path(tmp):
    """With no diff-cover on the PATH: a virtualenv of the project, then the Python module, then pipx.
    Each one is the stub under another name, so its arguments and its exit code still tell."""
    root = make_repo(tmp, FILES)
    stub = make_path(tmp) / "diff-cover"
    tools = make_path(tmp, stub=False)
    wanted = ["coverage.xml", "--compare-branch=main", "--fail-under=80"]

    def expect_run(label, prefix):
        (rc, _, err), received = cover(root, tools, "coverage.xml", "main", "80", stub_exit=1)
        record(label, rc == 1 and received == prefix + wanted, f"exit {rc}, received {received!r}, stderr={err!r}")

    shutil.copy2(stub, tools / "pipx")
    expect_run("pipx, when nothing else is there", ["run", "diff-cover"])
    # answers `-c 'import diff_cover'` without a trace, as an interpreter that has the module would
    python = tools / "python3"
    python.write_text(f'#!{fixtures.BASH}\n[[ "$1" != "-c" ]] || exit 0\nexec "{stub}" "$@"\n', encoding="utf-8")
    python.chmod(0o755)
    expect_run("the Python module before pipx", ["-m", "diff_cover.diff_cover_tool"])
    for place in ("api/venv", "api/.venv", "venv", ".venv", "backend/.venv"):
        tool = root / place / "bin" / "diff-cover"
        tool.parent.mkdir(parents=True)
        shutil.copy2(stub, tool)
        expect_run(f"the virtualenv {place} before the module", [])
        tool.unlink()


def test_exit_code_passed_through(tmp):
    root = make_repo(tmp, FILES)
    tools = make_path(tmp)
    for code in (0, 1):
        (rc, _, err), received = cover(root, tools, "coverage.xml", "main", "80", stub_exit=code)
        record(f"diff-cover exits {code}: so does the script", rc == code and received is not None, f"exit {rc}, received {received!r}, stderr={err!r}")


def test_stub_receives_report_base_threshold(tmp):
    root = make_repo(tmp, FILES)
    tools = make_path(tmp)
    required = ["coverage.xml", "--compare-branch=main"]
    for label, args, cwd, expected in (
        ("the three arguments", ["80"], root, ["--fail-under=80"]),
        ("the lowest threshold", ["0"], root, ["--fail-under=0"]),
        ("the highest threshold", ["100"], root, ["--fail-under=100"]),
        ("a run from a subdirectory", ["80"], root / "src", ["--fail-under=80"]),
        (
            "--src-root and --include, each glob as one argument",
            ["80", "--include", "src/*.py", "my dir/*.py", "--src-root", "src"],
            root,
            ["--fail-under=80", "--src-root", "src", "--include", "src/*.py", "my dir/*.py"],
        ),
    ):
        (rc, _, err), received = cover(root, tools, "coverage.xml", "main", *args, cwd=cwd)
        record(f"diff-cover receives {label}", rc == 0 and received == required + expected, f"exit {rc}, received {received!r}, stderr={err!r}")


def test_limit_report_content_not_read(tmp):
    root = make_repo(tmp, {**FILES, "empty.xml": "", "stale.xml": "<coverage/>\n"})
    tools = make_path(tmp)
    fixtures.write(root, {"src/a.py": "changed after the report was made\n"})
    for name in ("empty.xml", "stale.xml"):
        (rc, _, err), received = cover(root, tools, name, "main", "80")
        record(f"{name} is handed over without a word", rc == 0 and received is not None and received[0] == name, f"exit {rc}, received {received!r}, stderr={err!r}")


if __name__ == "__main__":
    fixtures.main(globals())
