"""Shared helpers of the gate script tests (tests/test_gate_*.py).

Each case builds a throwaway git repository in a temporary directory and runs the gate
script of this repository on it as a subprocess. Its first commit is on `main`, the base
ref; branch `change`, checked out, starts there. Git reads no global or system configuration
and no GIT_* variable of the caller, so a commit made here can only land in the throwaway
repository.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "plugins" / "conclave" / "bin"
BASH = shutil.which("bash")
TIMEOUT = 30
FAILS = []
SKIPS = []
PASSES = 0


def environment(tmp):
    """The caller's environment without its git settings, with an invented identity and a fixed locale."""
    dropped = ("XDG_CONFIG_HOME", "LANGUAGE")
    kept = {key: value for key, value in os.environ.items() if not key.startswith("GIT_") and key not in dropped}
    return {
        **kept,
        "HOME": str(tmp),
        "LC_ALL": "C.UTF-8",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CEILING_DIRECTORIES": str(tmp),
        "GIT_AUTHOR_NAME": "Test Author",
        "GIT_AUTHOR_EMAIL": "author@example.com",
        "GIT_COMMITTER_NAME": "Test Author",
        "GIT_COMMITTER_EMAIL": "author@example.com",
    }


def git(root, *args):
    done = subprocess.run(
        ["git", *args],
        cwd=root,
        env=environment(root.parent),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=TIMEOUT,
    )
    return done.stdout.strip()


def write(root, files):
    """Write each file (text or bytes) under root."""
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))


def commit(root, files=None):
    """Write the files, then commit everything in the working tree."""
    write(root, files or {})
    git(root, "add", "--all")
    git(root, "commit", "-q", "-m", "change")


def make_repo(tmp, files, name="repo"):
    """A repository at tmp/name whose files are committed on main; branch `change` is checked out."""
    root = tmp / name
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    top = git(root, "rev-parse", "--show-toplevel")
    if Path(top) != root:
        raise RuntimeError(f"the fixture repository resolves to {top}, not to {root}: nothing is committed")
    commit(root, files)
    git(root, "checkout", "-q", "-b", "change")
    return root


def advance_base(root, files):
    """Commit files on main, after the point `change` was branched from it."""
    git(root, "checkout", "-q", "main")
    commit(root, files)
    git(root, "checkout", "-q", "change")


def run(script, tmp, cwd, *args, stdin="", extra=None):
    """Exit code, stdout and stderr of a script of plugins/conclave/bin run in cwd."""
    try:
        done = subprocess.run(
            [BASH, str(BIN / script), *args],
            cwd=cwd,
            env={**environment(tmp), **(extra or {})},
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return -1, "", f"timed out after {TIMEOUT}s"
    return done.returncode, done.stdout, done.stderr


def record(label, ok, detail):
    global PASSES
    if ok:
        PASSES += 1
    else:
        FAILS.append(f"{label}: {detail}")


def skip(label, reason):
    SKIPS.append(f"{label}: {reason}")


def expect(label, result, code, lines):
    """Exit code and stdout lines exactly, in any order."""
    rc, out, err = result
    ok = rc == code and sorted(out.splitlines()) == sorted(lines)
    record(label, ok, f"expected exit {code} and {sorted(lines)!r}, got exit {rc} and {out.splitlines()!r}; stderr={err.strip()[-300:]!r}")


def misuse(label, result, reason):
    """Exit 2, nothing on stdout, the reason on stderr."""
    rc, out, err = result
    ok = rc == 2 and out == "" and reason in err
    record(label, ok, f"expected exit 2 and {reason!r} on stderr, got exit {rc}; stdout={out!r} stderr={err.strip()[-300:]!r}")


def main(names):
    """Run every test_* function of a test file, each in its own temporary directory."""
    for name, test in sorted(names.items()):
        if name.startswith("test_") and callable(test):
            with tempfile.TemporaryDirectory(prefix="gate-") as tmp:
                test(Path(tmp).resolve())
    print(f"{PASSES} passed, {len(FAILS)} failed, {len(SKIPS)} skipped")
    for skipped in SKIPS:
        print("  SKIP", skipped)
    for failure in FAILS:
        print("  FAIL", failure)
    sys.exit(1 if FAILS else 0)
