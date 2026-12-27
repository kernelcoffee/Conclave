#!/usr/bin/env bash
# Shortcut audit for a change: lists suppressions, skipped or focused tests, swallowed
# errors, debt markers, sleeps and weakened assertions that the change introduced
# relative to the tip of a base ref, the test assertions it removed, and whether the
# number of tests dropped. Exit 1 when anything was found; the caller judges whether a hit
# is justified. Exit 2 on misuse or when git or a file cannot be read.
#
#   shortcut-audit.sh <base-ref> --scope <path>... --tests <path>...
#
#   --scope   code audited for added-line markers
#   --tests   tests audited for added-line markers too, and where removed assertions and
#             test counts are measured (default: the --scope paths)
#
# A path is a directory, a file or a glob that names files or directories. In a glob, `*` and
# `?` stay within one segment and `**` spans directories; what lies under a directory it
# names is covered too, so `src/*` covers all of src/. Any other character, brackets
# included, stands for itself. Quote a glob: the shell would expand it to the files that
# still exist, and a deleted test would go unseen. A path that exists only at the base or
# only now is fine. Lock files, images, archives and compiled files are not read, an
# untracked symbolic link is not followed and an untracked nested repository is not read;
# the output names none of them. Runs from anywhere inside the repository; paths are
# relative to its top level.
set -uo pipefail

# These change how git reads every path below; with the first one set, no path would match.
unset GIT_LITERAL_PATHSPECS GIT_GLOB_PATHSPECS GIT_NOGLOB_PATHSPECS GIT_ICASE_PATHSPECS

usage() { sed -n '2,22p' "$0" >&2; exit 2; }

# Sets FORMS to the git paths that cover a path argument: itself and, for a glob, what lies
# under a directory it names. Git's glob form keeps `*` and `?` within one segment, but takes
# a `**` that is not a whole segment (`src/**.ts`) for a `*`; such a glob is also passed in the
# plain form, where every `*` and `?` spans directories, so that nothing it names is left out.
# Git reads `[` and a backslash as special: a path without `*` or `?` is passed as literal, and
# in a glob they are escaped; there the root is cut off first, because git finds it in an
# absolute path only as written. A leading `:(...)` also keeps a colon at the start of the path
# literal.
path_forms() {
  local glob="${1#"$ROOT"/}"
  [[ -n "$1" ]] || { echo "empty path" >&2; usage; }
  FORMS=(":(literal)$1")
  [[ "$glob" == *[*?]* ]] || return 0
  glob=$(printf '%s' "$glob" | sed 's/[[\\]/\\&/g')
  FORMS=(":(glob)$glob" ":(glob)${glob%/}/**")
  if [[ "$glob" == *[!/]'**'* || "$glob" == *'**'[!/]* ]]; then FORMS+=(":(top)$glob" ":(top)${glob%/}/*"); fi
}

[[ $# -ge 1 && "$1" != --* ]] || usage
BASE="$1"; shift
ROOT=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "not inside a git repository" >&2; exit 2; }
SCOPE=()
TESTS=()
mode=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --scope) mode=scope ;;
    --tests) mode=tests ;;
    --*) echo "unknown flag: $1" >&2; usage ;;
    *)
      case "$mode" in
        scope) path_forms "$1"; SCOPE+=("${FORMS[@]}") ;;
        tests) path_forms "$1"; TESTS+=("${FORMS[@]}") ;;
        *) echo "path given before --scope/--tests: $1" >&2; usage ;;
      esac ;;
  esac
  shift
done
[[ ${#SCOPE[@]} -gt 0 ]] || { echo "at least one --scope path is required" >&2; usage; }
[[ ${#TESTS[@]} -gt 0 ]] || TESTS=("${SCOPE[@]}")

cd "$ROOT" || exit 2
git rev-parse --verify --quiet "$BASE^{commit}" >/dev/null || { echo "unknown base ref: $BASE" >&2; exit 2; }

found=0
# Files whose lines nobody writes by hand, as git paths to leave out.
EXCLUDE=()
for name in package-lock.json yarn.lock pnpm-lock.yaml Cargo.lock poetry.lock uv.lock Pipfile.lock composer.lock; do
  EXCLUDE+=(":(exclude,glob)**/$name")
done
for ext in svg png jpg jpeg gif ico webp zip jar gz tgz bz2 xz 7z pdf woff woff2 ttf otf eot mp3 mp4 wav ogg bin so dll dylib a o pyc qm qrc; do
  EXCLUDE+=(":(exclude)*.$ext")
done

git_failed() { echo "git or a file could not be read; the audit is incomplete" >&2; exit 2; }

# Neither the user's git configuration nor an attribute must change what the audit reads.
# diff-index, unlike diff, runs no external or textconv filter and ignores the display
# settings (colour, algorithm). The options pin rename detection, and --text also reads a
# file git takes for binary.
DIFF=(git diff-index -p --text -M -l1000 --unified=0 "$BASE")

PATTERN='noqa|type: ?ignore|as any|@ts-ignore|@ts-expect-error|eslint-disable|pytest\.mark\.skip|pytest\.mark\.xfail|\.skip\(|\.only\(|\bxit\(|\bxtest\(|\bxdescribe\(|except Exception:|except:$|except BaseException:|suppress\(Exception|catch *\{ *\}|catch *\([a-zA-Z_]*\) *\{ *\}|\bTODO\b|\bFIXME\b|\bHACK\b|\bXXX\b|time\.sleep\(|waitForTimeout\(|QTest::qWait\(|std::this_thread::sleep_for\(|thread::sleep\(|assert True\b|status_code in \(|# pragma: no cover|#\[allow\(|#\[ignore|allow\(clippy|clang-tidy|NOLINT|cppcheck-suppress|luacheck: ?(ignore|no)|shellcheck disable|QSKIP\(|GTEST_SKIP\(|SKIP\(|@pytest\.mark\.flaky|retries ?[:=]'

# Added lines of tracked files: the working tree against the tip of the base. Headers are told
# from content by position (a file header runs from `diff --git` to the first `@@`), since an
# added line may itself start with `++`.
added_tracked() {
  "${DIFF[@]}" -- "${SCOPE[@]}" "${TESTS[@]}" "${EXCLUDE[@]}" \
    | LC_ALL=C awk '/^diff --git /{header=1} /^@@/{header=0; next} !header && /^\+/{print substr($0, 2)}'
}

# Markers in added lines, then in untracked files in full. Only code and tests are audited;
# prose legitimately names these markers, so keep docs out of --scope. Both path lists go in
# one call, so a file under --scope and --tests is read once. The pattern is matched against
# the line alone: a hit in an untracked file is printed as <path>:<line number>:<line>, and a
# marker word in the path is not a hit.
markers() {
  added_tracked | grep -anE -- "$PATTERN"
  # grep exits 1 when no line matches, more when it fails.
  [[ ${PIPESTATUS[0]} -eq 0 && ${PIPESTATUS[1]} -le 1 ]] || return
  git ls-files -z --others --exclude-standard -- "${SCOPE[@]}" "${TESTS[@]}" "${EXCLUDE[@]}" \
    | while IFS= read -r -d '' f; do
        # A link is not followed: its target is not part of the change.
        [[ -f "$f" && ! -L "$f" ]] || continue
        # grep takes a bare `-` for standard input, here the list of names still to read.
        [[ "$f" != "-" ]] || f="./-"
        grep -aHnE -- "$PATTERN" "$f" || [[ $? -eq 1 ]] || exit 2
      done
}

echo "== shortcut markers in added lines (vs $BASE)"
hits=$(markers) || git_failed
if [[ -n "$hits" ]]; then echo "$hits"; found=1; else echo "(none)"; fi

echo
echo "== assertions removed (vs $BASE)"
removed=$("${DIFF[@]}" -- "${TESTS[@]}" "${EXCLUDE[@]}" \
  | grep -aE '^-[[:space:]]*(assert |assert\(|assert_|expect\(|QCOMPARE\(|QVERIFY\(|QTRY_|EXPECT_|ASSERT_|REQUIRE\(|CHECK\(|assert\.|assert!|assert_eq!|assert_ne!|\[\[? )'; exit "${PIPESTATUS[0]}") || git_failed
if [[ -n "$removed" ]]; then echo "$removed"; found=1; else echo "(none)"; fi

echo
echo "== test counts (base -> now)"
# POSIX classes only: git may use the system's regex library, where `\s` is not whitespace.
TEST_DEF='^[[:space:]]*(async )?def test_|^[[:space:]]*(it|test)\(|^[[:space:]]*(it|test)\.each\(|^[[:space:]]*TEST(_F|_P)?\(|^[[:space:]]*TEST_CASE\(|^[[:space:]]*SCENARIO\(|^[[:space:]]*(private )?(Q_SLOT )?void test[A-Za-z0-9_]*\(|#\[(tokio::)?test|^[[:space:]]*@test |^[[:space:]]*it\('
TEST_EXT='\.(py|[cm]?[jt]s|[jt]sx|cpp|cc|cxx|h|hpp|rs|lua|bats|sh)'
# Test definitions are counted across the languages Conclave supports. Git resolves paths and
# globs the same way at the base and now; one that matches nothing counts as zero.
count_tracked() {
  # At the commit given or, without one, in the working tree: every tracked file, whether or
  # not an ignore rule matches it. Each match is printed as <path> NUL <match>, so the
  # extension is judged on the path.
  git grep --no-color --no-recurse-submodules -z -aoE -e "$TEST_DEF" "$@" -- "${TESTS[@]}" \
    | tr '\0' '\001' | grep -acE "$TEST_EXT"$'\001'
  [[ ${PIPESTATUS[0]} -le 1 ]]
}
count_untracked() {
  # `git grep --untracked` cannot do this: it leaves out tracked files an ignore rule matches.
  local test_file="$TEST_EXT\$"
  git ls-files -z --others --exclude-standard -- "${TESTS[@]}" \
    | while IFS= read -r -d '' f; do
        [[ -f "$f" && ! -L "$f" && "$f" =~ $test_file ]] || continue
        grep -aoE -- "$TEST_DEF" "$f" || [[ $? -eq 1 ]] || exit 2
      done | wc -l
}
before=$(count_tracked "$BASE") || git_failed
tracked=$(count_tracked) || git_failed
untracked=$(count_untracked) || git_failed
now=$((tracked + untracked))
echo "tests: $before -> $now"
if [[ "$now" -lt "$before" ]]; then echo "test count decreased"; found=1; fi
exit $found
