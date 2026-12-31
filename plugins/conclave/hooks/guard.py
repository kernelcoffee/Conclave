#!/usr/bin/env python3
"""Conclave guardrails: ground rules the harness enforces on every tool call.

Modes (first argument):
  pre   PreToolUse   deny a call that breaks a rule (exit 2, reason on stderr), or ask
                     the user first (one permissionDecision ask, only when nothing denied)
  post  PostToolUse  redact secret-looking values from a tool result
  stop  Stop / SubagentStop  refuse a final message that contains a secret

Rules (names used in the deny reason and in CONCLAVE_ALLOW):
  read-secret-file     Read, Grep, Glob, Bash and Edit/Write on secret files (a heredoc
                       body that only cat or tee show or write, or that git commit/tag/notes
                       -F - or gh --body-file - read as a message, is text, not filenames,
                       unless it is unquoted and has a `$` or backtick for bash to expand;
                       a `-m` or `--body` value from `"$(cat <<'EOF' ...)"` is text too)
  write-secret         a secret literal in the text of a file tool or a Bash command: a
                       quoted value after a credential key, or a bare one unless it is an
                       expression (a call, a member path, an index, an environment lookup
                       or a template placeholder; in a config file only the last two) or,
                       in the code of a source file (not its strings or comments), a plain
                       identifier; or a known-prefix token anywhere. Never a key name alone
  commit-secret        git add/commit of a secret file or secret content
  send-data-out        request bodies, uploads or literal credentials to hosts outside
                       the allowlist (localhost and private ranges, CONCLAVE_ALLOWED_HOSTS)
  subagent-no-git      git commit/push/tag and gh pr merge from a subagent
  protect-history      push to the default branch, force push, branch deletion,
                       reset --hard, rewriting pushed history, clean -f, stash drop
  destructive-command  rm -r outside the project or on the project root, sudo,
                       global installs, global git config, home config edits, pipe to shell.
                       A removal and a recursive chmod, chown or chgrp read `$HOME`, `$PWD` and
                       the temp-dir variables as the paths the hook trusts. A target that still
                       holds a `$`, a backtick or a process substitution, or whose variable may
                       give the shell another path, cannot be read: it asks the user from the main
                       session and is denied from a subagent.
                       CONCLAVE_ALLOW=destructive-command skips both
  stay-in-project      Write/Edit or a writing Bash command outside the project directory
                       (temp dirs, the scratchpad and ~/.claude are allowed)
  no-secret-in-output  a final message that contains a secret literal or known-prefix token
  commit-approval      git commit/push/tag and gh pr/release from the main session always
                       ask the user first (a permission prompt); allow it with
                       CONCLAVE_ALLOW=commit-approval when the user said so
  pii                  personal or identifiable information (email addresses, phone
                       numbers, home-directory paths, the local git identity, card,
                       IBAN or national id numbers) in written files, heredoc text,
                       staged changes, commit or PR text, or data sent out; in the author,
                       maintainer, contributor and owner fields of plugin.json,
                       marketplace.json, package.json, pyproject.toml and Cargo.toml an
                       email or the git identity is a public contact. A hit asks the user
                       from the main session (permissionDecision ask) and denies from a
                       subagent (agent_id set), which cannot carry the prompt;
                       CONCLAVE_ALLOW=pii skips both

Overrides come from the environment Claude Code was started with, never from the command
line (an inline CONCLAVE_* assignment is itself denied):
  CONCLAVE_ALLOW=rule,rule       skip these rules ("all" skips everything)
  CONCLAVE_ALLOWED_HOSTS=a.com,b.org   extra hosts data may be sent to
  CONCLAVE_PII_ALLOW=you@your.org,Your Name      values the pii rule accepts (a public contact)

What a command of a Bash call is. The text is read with the grammar of bash, and each command is
judged once, with its own words. A newline or an operator ends a command, and a command starts after
a reserved word (`then`, `do`, `{`, `!`) and in a function body. The script of `$( )`, backticks and
`<( )`, of `bash -c` and `eval`, and of a heredoc that a shell reads are commands of the text too,
and so is a heredoc whose text a substitution or a pipe gives to a shell, `eval` or `source` to run.
The word that a `${NAME:-word}` puts in such a script is read as a part of it. A heredoc body that
is only shown, written or taken as a message is text: it holds no command. A body fed to any other
program is read as arguments of that program. No rule reads a comment, except the scan of the whole
text for secrets.
A text that cannot be followed, such as one with an unclosed quote, is read flat from the command that
holds the opener: each line and each operator starts a command, and a comment is read as words. The
flat part is read a second time as if a newline were a blank, with the quotes of its words removed,
and once as a single command for the send, git and gh rules. So a word on a later line can be judged
as an argument of a command before it.
No value is followed: no assignment, `for` list, function call or `cd`.

A deny or ask reason never contains the matched value. This is a tripwire against mistakes, not a
security boundary: a command can always be written in a way the parser does not see.
"""

import bisect
import fnmatch
import json
import math
import os
import re
import shlex
import subprocess
import sys
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from enum import StrEnum
from functools import cache, cached_property, partial
from pathlib import Path
from typing import NamedTuple, NoReturn

# ---- configuration -----------------------------------------------------------
ALLOW = {r.strip() for r in os.environ.get("CONCLAVE_ALLOW", "").split(",") if r.strip()}
EXTRA_HOSTS = {h.strip().lower() for h in os.environ.get("CONCLAVE_ALLOWED_HOSTS", "").split(",") if h.strip()}
HOME = Path.home()

SECRET_FILE_GLOBS = [
    ".env",
    ".env.*",
    ".envrc",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.jks",
    "*.keystore",
    "id_rsa*",
    "id_dsa*",
    "id_ecdsa*",
    "id_ed25519*",
    "*.ppk",
    "credentials",
    "credentials.json",
    "credentials.yml",
    "credentials.yaml",
    "service-account*.json",
    "*.tfvars",
    "*.tfstate",
    "*.tfstate.*",
    "secrets.*",
    "secret.*",
    "*.secret",
    "*.secrets",
    ".netrc",
    "_netrc",
    ".pgpass",
    ".my.cnf",
    ".git-credentials",
    ".htpasswd",
    "secring.gpg",
    "private-key*",
    "*.private",
    "token",
    "token.*",
    "*.token",
    "kubeconfig",
]
SECRET_FILE_EXCEPTIONS = [".env.sample", ".env.example", ".env.template", ".env.dist", ".env.schema", "*.pub"]
# Directories under $HOME whose files are credentials or machine configuration.
PROTECTED_HOME_DIRS = [
    ".ssh",
    ".aws",
    ".gnupg",
    ".kube",
    ".docker",
    ".azure",
    ".config/gh",
    ".config/gcloud",
    ".config/hub",
    ".netrc",
    ".git-credentials",
    ".npmrc",
    ".pypirc",
    ".bashrc",
    ".zshrc",
    ".profile",
    ".bash_profile",
]
PROTECTED_HOME_PATHS = [HOME / d for d in PROTECTED_HOME_DIRS]
SYSTEM_DIRS = [
    "/etc",
    "/usr",
    "/bin",
    "/sbin",
    "/lib",
    "/lib64",
    "/boot",
    "/var",
    "/opt",
    "/root",
    "/dev",
    "/proc",
    "/sys",
]

# The key words of a credential assignment; a text without one cannot match it.
CREDENTIAL_KEYS = (
    r"password|passwd|pwd|secret|token|api[_-]?key|apikey|access[_-]?key|private[_-]?key|client[_-]?secret"
    r"|auth[_-]?token|secret[_-]?key|encryption[_-]?key|signing[_-]?key"
)
CREDENTIAL_KEY = re.compile(rf"(?i)\b(?:{CREDENTIAL_KEYS})\b")

# (name, compiled regex). Specific token formats first; the generic assignment rule is
# filtered by length, entropy and placeholder words to keep test fixtures out.
SECRET_PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("AWS secret access key", re.compile(r"(?i)aws_secret_access_key\s*[=:]\s*['\"]?[A-Za-z0-9/+=]{40}")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})\b")),
    ("GitLab token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("Slack webhook", re.compile(r"https://hooks\.slack\.com/services/T[A-Za-z0-9]+/B[A-Za-z0-9]+/[A-Za-z0-9]+")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Stripe key", re.compile(r"\b[sr]k_live_[0-9a-zA-Z]{24,}\b")),
    ("Anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("OpenAI key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("SendGrid key", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\b")),
    ("Twilio key", re.compile(r"\bSK[0-9a-fA-F]{32}\b")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("PyPI token", re.compile(r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{20,}")),
    ("Discord token", re.compile(r"\b[MN][A-Za-z0-9_-]{23,}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,}\b")),
    ("Telegram bot token", re.compile(r"\b[0-9]{8,10}:AA[A-Za-z0-9_-]{33}\b")),
    ("JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    (
        "connection string with password",
        re.compile(
            r"(?i)\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp|mssql|oracle)://[^:/\s'\"]+:(?P<value>[^@/\s'\"]{4,})@"
        ),
    ),
    ("basic auth in URL", re.compile(r"(?i)\bhttps?://[^:/\s'\"@]+:(?P<value>[^@/\s'\"]{4,})@[^\s'\"]+")),
    ("bearer token", re.compile(r"(?i)\bbearer\s+(?P<value>[A-Za-z0-9._~+/=-]{20,})")),
    (
        # key and separator on one line (`=`, `:`, `:=` or `=>`, never `==` or `:==`); the
        # value on that line, or as the first word of a later line after blank lines when
        # it is quoted or a single word (no `:`, `=` only as base64 padding) that no
        # separator follows. credential_literal takes a value on a later line only in the
        # forms each text kind allows (loose_value).
        "credential assignment",
        re.compile(
            rf"(?i)\b(?P<key>{CREDENTIAL_KEYS})\b"
            r"[ \t]*(?P<sep>:=|=>|[:=])(?![=>])[ \t]*"
            r"(?:(?:\r?\n[ \t]*)*?\r?\n[ \t]*(?=['\"`]|[^\s'\"`,;:=]{8,}={0,3}(?!\S)(?![ \t]*[:=])))?"
            r"['\"`]?(?P<value>[^\s'\"`,;]{8,})"
        ),
    ),
]
GENERIC = {"connection string with password", "basic auth in URL", "bearer token", "credential assignment"}
PLACEHOLDER = re.compile(
    r"^(?:\$|\{\{|<|%|\*{3,}|x{4,}|your|my|the|change|example|placeholder|dummy|fake|test|sample|todo|tbd|none|null|nil|redacted|secret|password|token|key|value|string|path|file|user|admin|hunter2|\.\.\.|-+$|_+$|0+$|1+$|abc|123)",
    re.I,
)

MAX_SCAN_BYTES = 1_000_000

# ---- personal and identifiable information ------------------------------------------
PII_ALLOW = {v.strip().lower() for v in os.environ.get("CONCLAVE_PII_ALLOW", "").split(",") if v.strip()}
# Files whose job is to name people; the pii rule does not apply to them.
PII_EXEMPT_FILES = ["LICENSE*", "LICENCE*", "COPYING*", "AUTHORS*", "CONTRIBUTORS*", "MAINTAINERS*", "CODEOWNERS", ".mailmap", "NOTICE*"]
EMAIL = re.compile(r"(?<![\w.+-])([A-Za-z0-9._%+-]{1,64})@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![\w-])")
SAFE_EMAIL_DOMAINS = re.compile(r"(?:^|\.)(?:example\.(?:com|org|net)|example|test|invalid|localhost|local|users\.noreply\.github\.com|noreply\.github\.com)$", re.I)
SAFE_EMAIL_LOCAL = re.compile(r"^(?:no-?reply|donotreply|do-not-reply|noreply\+.*|git|nobody|root|postmaster|security|support|admin|info|hello|contact|webmaster|user|someone|test|foo|bar|me|you|name|email|first\.last)$", re.I)
PHONE = re.compile(r"(?<![\w+])\+\d{1,3}[ .-]?\(?\d{1,4}\)?(?:[ .-]?\d{2,4}){2,4}(?!\w)")
HOME_PATH = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\{1,2}Users\\{1,2})([A-Za-z0-9._-]+)")
SAFE_HOME_USERS = {"user", "username", "me", "you", "name", "runner", "ubuntu", "vscode", "node", "app", "dev", "developer", "example", "your-name", "yourname", "<user>", "$user", "public", "default", "shared"}
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b")
US_SSN = re.compile(r"(?<!\d)(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?!\d)")
FR_NIR = re.compile(r"(?<!\d)[12] ?\d{2} ?(?:0[1-9]|1[0-2]) ?(?:\d{2}|2[AB]) ?\d{3} ?\d{3} ?\d{2}(?!\d)")


def luhn_ok(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def iban_ok(raw):
    s = raw.replace(" ", "")
    if not 15 <= len(s) <= 34:
        return False
    moved = s[4:] + s[:4]
    num = "".join(str(int(c, 36)) for c in moved)
    return int(num) % 97 == 1


_LOCAL_IDENTITY = None


def local_identity(cwd):
    """The machine's own identity: git user.name/email, the login name, the home path."""
    global _LOCAL_IDENTITY
    if _LOCAL_IDENTITY is None:
        ident = set()
        for key in ("user.email", "user.name"):
            rc, out = git(["config", "--get", key], cwd or os.getcwd())
            v = out.strip()
            if rc == 0 and v and (key == "user.email" or len(v.split()) >= 2):
                ident.add(v)
        login = os.environ.get("USER") or os.environ.get("LOGNAME") or HOME.name
        if login and login.lower() not in SAFE_HOME_USERS and len(login) >= 3:
            ident.add(str(HOME))
        _LOCAL_IDENTITY = {v for v in ident if v.lower() not in PII_ALLOW}
    return _LOCAL_IDENTITY


def pii_exempt(path):
    name = Path(str(path)).name if path else ""
    return bool(name) and any(fnmatch.fnmatch(name.upper(), g.upper()) for g in PII_EXEMPT_FILES)


# Package manifests name their authors on purpose. In these fields an email address or the
# local git identity is a public contact; every other kind of pii still counts there, and
# the rest of the manifest is scanned as usual.
JSON_CONTACT_KEYS = {"author", "authors", "maintainers", "contributors", "owner"}
# Where each JSON manifest names its contacts, by path from the root ("[]" is an array
# item): the keys of the top-level object, and in marketplace.json each plugin's author.
JSON_CONTACT_PLACES = {
    "plugin.json": {(): JSON_CONTACT_KEYS},
    "package.json": {(): JSON_CONTACT_KEYS},
    "marketplace.json": {(): JSON_CONTACT_KEYS, ("plugins", "[]"): {"author"}},
}
JSON_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[{}\[\],:]')
# TOML manifests name their contacts in `authors = [...]` or `maintainers = [...]`, one line
# or several, under these tables only; a quoted `]` does not end the array. Anything the
# pattern cannot read is left to the normal scan.
TOML_CONTACT_TABLES = {"pyproject.toml": {"project", "tool.poetry"}, "Cargo.toml": {"package", "workspace.package"}}
TOML_CONTACT = re.compile(
    r"""(?m)^[ \t]*(?:authors|maintainers)[ \t]*=[ \t]*(\[(?:"(?:[^"\\\n]|\\.)*"|'[^'\n]*'|[^\]"'])*\])"""
)
TOML_TABLE = re.compile(r"(?m)^[ \t]*(\[\[?)[ \t]*([^\[\]\n]*?)[ \t]*\]")
# Strings and comments, so that a line inside a multi-line string is not read as a key.
TOML_INERT = re.compile(r'"""(?:[^\\]|\\.)*?"""|\'\'\'.*?\'\'\'|"(?:[^"\\\n]|\\.)*"|\'[^\'\n]*\'|#[^\n]*', re.S)
CONTACT_MANIFESTS = JSON_CONTACT_PLACES.keys() | TOML_CONTACT_TABLES.keys()


class _JsonLevel:
    """An object or array met while walking a JSON manifest's tokens."""

    def __init__(self, bracket, in_contact, contact_keys, path):
        self.bracket = bracket
        self.in_contact = in_contact  # the whole container is a contact value
        self.contact_keys = contact_keys  # keys of this object that hold a contact
        self.path = path
        self.key = None
        self.expect_key = bracket == "{"


def json_contact_spans(text, places):
    """Spans of the string values under the contact keys at the given places of a JSON document."""
    try:
        json.loads(text)
    except (json.JSONDecodeError, RecursionError):
        return []
    spans = []
    stack = []
    for m in JSON_TOKEN.finditer(text):
        tok = m.group(0)
        top = stack[-1] if stack else None
        in_contact = top is not None and (
            top.in_contact or (top.bracket == "{" and not top.expect_key and top.key in top.contact_keys)
        )
        if tok in ("{", "["):
            path = () if top is None else (*top.path, top.key if top.bracket == "{" else "[]")
            keys = places.get(path, set()) if tok == "{" and not in_contact else set()
            stack.append(_JsonLevel(tok, in_contact, keys, path))
        elif tok in ("}", "]"):
            stack.pop()
        elif tok == ":":
            top.expect_key = False
        elif tok == ",":
            top.expect_key = top.bracket == "{"
        elif top is not None and top.expect_key:
            top.key = json.loads(tok)
        elif in_contact:
            spans.append(m.span())
    return spans


def toml_contact_spans(text, tables):
    """Spans of the `authors` and `maintainers` arrays of the given tables of a TOML document."""
    inert = [m.span() for m in TOML_INERT.finditer(text)]
    multiline = [(s, e) for s, e in inert if text.startswith(('"""', "'''"), s)]

    def is_inert(pos):
        return any(s <= pos < e for s, e in inert)

    headers = []
    for m in TOML_TABLE.finditer(text):
        if not is_inert(m.start(1)):
            name = re.sub(r"[ \t]*\.[ \t]*", ".", m.group(2))
            headers.append((m.start(), name if m.group(1) == "[" else None))
    spans = []
    for m in TOML_CONTACT.finditer(text):
        start, end = m.span(1)
        if any(s < end and start < e for s, e in multiline):  # the array is not inside a string
            continue
        table = next((name for pos, name in reversed(headers) if pos < m.start()), None)
        if table in tables:
            spans.append((start, end))
    return spans


def public_contact_spans(path, text):
    """Character spans of a manifest's author and maintainer fields; empty for other files."""
    name = Path(str(path)).name if path else ""
    if not text:
        return []
    if name in JSON_CONTACT_PLACES:
        return json_contact_spans(text, JSON_CONTACT_PLACES[name])
    if name in TOML_CONTACT_TABLES:
        return toml_contact_spans(text, TOML_CONTACT_TABLES[name])
    return []


def find_file_pii(path, text, cwd=None):
    """find_pii for the content of a file: exempt files skip it, manifest contact fields are public."""
    if pii_exempt(path):
        return []
    return find_pii(text, cwd, public_contact_spans(path, text))


def find_pii(text, cwd=None, public=()):
    """Return [(kind, line)] for personal or identifiable values in text. Never the value.

    `public` holds character spans of public-contact fields: an email address or the local
    git name or email inside one is not reported; any other kind is.
    """
    hits = []
    if not text:
        return hits

    def add(kind, pos, contact=False):
        if contact and any(start <= pos < end for start, end in public):
            return
        hits.append((kind, text.count("\n", 0, pos) + 1))

    for m in EMAIL.finditer(text):
        local, domain = m.group(1), m.group(2)
        token_start = max(text.rfind(c, 0, m.start()) for c in " \t\n'\"`<>()[]") + 1
        between = text[token_start : m.start()]
        scheme_end = between.find("://")
        if scheme_end >= 0 and not re.search(r"[/?#]", between[scheme_end + 3 :]):
            continue  # userinfo in a URL (scheme://user:pass@host), not an address; a query is not
        if m.group(0).lower() in PII_ALLOW or SAFE_EMAIL_DOMAINS.search(domain) or SAFE_EMAIL_LOCAL.match(local):
            continue
        if domain.lower() in ("anthropic.com",) and local.lower().startswith("noreply"):
            continue
        add("email address", m.start(), contact=True)
    for m in PHONE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 9 <= len(digits) <= 15 and m.group(0).strip().lower() not in PII_ALLOW:
            add("phone number", m.start())
    for m in HOME_PATH.finditer(text):
        user = m.group(1).lower()
        if user in SAFE_HOME_USERS or user.startswith(("$", "<", "{", "%")) or f"/home/{user}" in PII_ALLOW:
            continue
        add("home-directory path naming a user", m.start())
    for m in CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and len(set(digits)) > 3 and luhn_ok(digits):
            add("payment card number", m.start())
    for m in IBAN.finditer(text):
        try:
            if iban_ok(m.group(0)):
                add("IBAN", m.start())
        except ValueError:
            continue
    for m in US_SSN.finditer(text):
        add("national id number", m.start())
    for m in FR_NIR.finditer(text):
        if len(re.sub(r"\D", "", m.group(0))) >= 13:
            add("national id number", m.start())
    for value in local_identity(cwd):
        # every occurrence: one inside a public-contact field must not hide one outside it.
        # The home path is never a contact, whatever field it sits in.
        idx = text.find(value)
        while idx >= 0:
            add("the local user's identity (git name or email, home path)", idx, contact=value != str(HOME))
            idx = text.find(value, idx + 1)
    return hits


PII_PLACEHOLDER = "a placeholder (user@example.com, /home/user, ~/...) or a relative path"


def pii_detail(where: str, hits: list[tuple[str, int]]) -> str:
    """One finding of the pii rule: the place and the kinds, never a value."""
    kinds = ", ".join(sorted({k for k, _ in hits}))
    first = min(line for _, line in hits)
    return f"{where} contains personal or identifiable information ({kinds}; first at line {first})."


def listing(entries: list[str], cap: int = 5) -> str:
    """Up to cap distinct entries, sorted, and how many more there are."""
    items = sorted(set(entries))
    more = f" and {len(items) - cap} more" if len(items) > cap else ""
    return ", ".join(items[:cap]) + more


def is_subagent(data: dict) -> bool:
    """True for a call from a subagent. agent_id is set only there; agent_type alone is also
    sent from the main thread of a session started with an agent (`--agent`, or a plugin's
    settings.json), so it does not tell the two apart."""
    return bool(data.get("agent_id"))


def report_pii(data: dict, finding: str) -> None:
    """pii asks the user from the main session and denies from a subagent, which cannot carry
    the prompt to the user. The ask is only collected here: mode_pre emits it at the end, so
    any rule that denies the same call wins."""
    if is_subagent(data):
        deny(
            "pii",
            f"{finding} A subagent cannot confirm this: replace it with {PII_PLACEHOLDER}, or stop and hand it "
            "back so the main session makes the change and the user is asked.",
        )
        return
    if skipped("pii", finding):
        return
    PENDING_PII.append(finding)


# Asks, collected during the checks and emitted as one "ask" only if no rule denied:
# commit-approval actions, pii findings and unreadable targets (destructive-command) from the
# main session.
PENDING_ASK: list[str] = []
PENDING_PII: list[str] = []
PENDING_UNREADABLE: list[str] = []
TEMP_PREFIXES = ["/tmp", "/var/tmp", "/dev/shm"]


# ---- helpers -----------------------------------------------------------------
def skipped(rule: str, detail: str) -> bool:
    """True when CONCLAVE_ALLOW skips rule; says so on stderr with the detail."""
    if rule in ALLOW or "all" in ALLOW:
        print(f"Conclave guardrail [{rule}] skipped by CONCLAVE_ALLOW: {detail}", file=sys.stderr)
        return True
    return False


def deny(rule, detail):
    if skipped(rule, detail):
        return
    print(
        f"Conclave guardrail [{rule}]: {detail} Do not work around this; if the action is right, tell the user and let them do it.",
        file=sys.stderr,
    )
    sys.exit(2)


def entropy(s):
    if not s:
        return 0.0
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in counts.values())


def looks_real(value):
    """Filter for the generic patterns: long enough, varied enough, not a placeholder."""
    v = value.strip("'\"` ")
    if len(v) < 12 or PLACEHOLDER.match(v):
        return False
    if v.startswith(("$", "${", "{{", "<", "%(", "os.environ", "process.env", "getenv", "env.")):
        return False
    if entropy(v) < 3.0:
        return False
    classes = sum(bool(re.search(p, v)) for p in (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^A-Za-z0-9]"))
    return classes >= 2


# The credential assignment pattern fires on a literal only, never on a key name alone. A
# value in quotes is a literal. A bare value that passes looks_real is a literal unless
#   (a) it is an expression by its syntax: a call `name(...)`, a member path `a.b.c`, an
#       index `a[...]`, an environment lookup or a template placeholder; outside source
#       text a name in a call or member path that looks random is not code (random_name);
#   (b) it is a plain identifier and the text is source code.
# What a text is (TextKind) comes from where it comes from, never from its shape: the file a
# tool writes or a command shows, the place of a command word, a message channel. Source
# text takes (a) and (b), config text only the lookups and placeholders of (a), every other
# kind all of (a) and nothing else. In source text a key inside a string or a comment is
# data (source_inert_spans).
CONFIG_SUFFIXES = {
    ".env", ".ini", ".cfg", ".conf", ".cnf", ".properties", ".toml", ".tfvars", ".yaml", ".yml", ".json",
    ".jsonc", ".sh", ".bash", ".zsh", ".ksh", ".ps1", ".psm1", ".bat", ".cmd", ".mk", ".dockerfile",
    ".containerfile", ".service", ".socket", ".timer",
}
CONFIG_NAMES = {
    ".env", ".envrc", ".npmrc", ".pypirc", ".netrc", ".pgpass", ".yarnrc", ".gemrc", "environ",
    ".bashrc", ".zshrc", ".profile", ".bash_profile", "dockerfile", "containerfile", "makefile", "gnumakefile",
}
CONFIG_NAME_PREFIXES = (".env.", "dockerfile.", "containerfile.")
SOURCE_SUFFIXES = {
    ".py", ".pyi", ".pyw", ".ipynb", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx", ".vue",
    ".svelte", ".java", ".kt", ".kts", ".scala", ".groovy", ".gradle", ".go", ".rs", ".c", ".h", ".cc",
    ".cpp", ".cxx", ".hh", ".hpp", ".hxx", ".m", ".mm", ".swift", ".cs", ".fs", ".vb", ".rb", ".php",
    ".pl", ".pm", ".lua", ".r", ".jl", ".dart", ".ex", ".exs", ".erl", ".hrl", ".clj", ".cljs", ".hs",
    ".ml", ".mli", ".elm", ".zig", ".nim", ".sol", ".qml",
}
# A template or copy of a file is read as the file: app.ini.example, settings.py.in.
TEMPLATE_SUFFIXES = {".example", ".sample", ".template", ".tmpl", ".tpl", ".dist", ".default", ".in", ".orig", ".bak"}
# The interpreter a `#!` line names, behind `env` and its options when it is env.
SHEBANG = re.compile(r"#![ \t]*(?:\S*/)?(?:env[ \t]+(?:-\S*[ \t]+)*)?(?P<prog>[^\s/]+)")
SHEBANG_SOURCE = re.compile(
    r"(?:python|pypy|node|nodejs|deno|bun|ts-node|tsx|ruby|perl|php|lua|luajit|rscript|julia|groovy|"
    r"kotlin|scala|swift|elixir|escript|dart)[\d.]*",
    re.I,
)
# Template placeholders looks_real does not already skip: `%{name}`, a format or interpolation
# field `{name}` or `#{name}`, tox `{env:NAME}`, Concourse `((name))`, Maven `@name@`.
PLACEHOLDER_FORM = re.compile(r"%\{[^{}\s]+\}|#?\{[A-Za-z_][^{}\s]*\}|\(\([\w.:-]+\)\)|@[A-Za-z_][\w.-]*@", re.A)
# An identifier, and the link to the next one in a member path: `.`, `?.`, `!.`, `!!.`, `->`,
# `::`, with `#` for a JavaScript private field. `$` is a name character in JavaScript and PHP.
NAME = re.compile(r"[A-Za-z_$][\w$]*", re.A)
MEMBER_LINK = re.compile(r"(?:\.|\?\.|!!?\.|->|::)#?(?P<name>[A-Za-z_$][\w$]*)", re.A)
# The parts of a name: a word (`Client`, `client`), an acronym, digits, punctuation. A name
# of 12 or more characters with one or two letter parts in a fifth of it or more is
# random, not a word chain: `Hq7Lm2Pz9Rt4Kw8Vb`, base64, but not `oauth2ClientSecretV3`.
NAME_PART = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+|[^A-Za-z\d]+", re.A)
RANDOM_NAME_MIN = 12
BRACKETS = {"(": ")", "[": "]", "{": "}"}
# What may end an expression: a non-null mark, then closers of the call it is an argument of.
EXPRESSION_TAIL = re.compile(r"[!?]{0,2}[)\]};]*")
# (b): a plain identifier, in source text also a type name with generic arguments, an array or
# nullable mark, a union, a reference, and the closers of a call it is an argument of.
# Possessive quantifiers keep the match linear on a long value.
TYPE_NAME = r"[A-Za-z_]\w*+(?:<[\w<>\[\].:?]*+)?[!?]?"
SOURCE_NAME = re.compile(rf"[&*]{{0,2}}{TYPE_NAME}(?:\|{TYPE_NAME})*+[)\]}}>]*+", re.A)
# A single English word: what starts a sentence on the line after `password:`, not a value.
PROSE_WORD = re.compile(r"[A-Z]?[a-z]+(?:-[A-Za-z]?[a-z]+)*[.!?]?|[A-Z]+")
# What may follow a value alone on a later line: a comment.
VALUE_LINE_TAIL = re.compile(r"[ \t]*(?:[ \t]#[^\n]*)?\r?")
# A fenced block in prose, the kind its info string names (fence_kind), and an inline code span.
FENCE = re.compile(r"(?m)^[ \t]{0,3}(?P<mark>`{3,}|~{3,})[ \t]*(?P<info>[^\n]*)$")
FENCE_LANG = re.compile(r"[\w+-]+")
CODE_RUN = re.compile(r"`+|\n")
# A diff file header (`--- a/app.ini` then `+++ b/app.py`, or `+++` alone), a run of removed
# lines, and the first line after the header that is not part of a hunk (`diff --git`,
# `commit`, a blank line); a head or tail header (`==> app.py <==`); a grep location
# (`src/app.py:3:`, `src/app.py-3-`, `src/app.py:`).
DIFF_HEADER = re.compile(r"(?m)^(?:--- (?:a/)?(?P<old>\S+)[^\n]*\n)?\+\+\+ (?:b/)?(?P<path>\S+)[^\n]*$")
REMOVED_RUN = re.compile(r"(?m)(?:^-[^\n]*(?:\n|\Z))+")
HUNK_END = re.compile(r"(?m)^(?![ +\-@\\])")
HEAD_HEADER = re.compile(r"(?m)^==> (?P<path>[^\n]+?) <==[ \t]*$")
GREP_LOCATION = re.compile(r"(?m)^(?P<path>[^\s:]+?(?=:\d+[:-])|[^\s:]+?\.\w+(?=:|-\d+-))", re.A)
# What may open a string or a comment in source text (source_inert_spans): a triple quote
# (Python, Kotlin, Scala, Swift, C# raw), a Rust raw string `r#"`, a C# verbatim `@"`, a
# backtick (JavaScript template, Go raw string), a quote, `//`, `/*`, `<!--`, `#`, `--`, `;`,
# a backslash that escapes the next character, and a newline.
SOURCE_EVENT = re.compile(r"\"\"\"|'''|(?<![\w$])b?r#+\"|(?<![\w$])\$?@\$?\"|[`\"'#;\n\\]|//|/\*|<!--|--", re.A)
STRING_PREFIX_CHARS = "rRbBuUfF"
STRING_CLOSE = {
    '"': re.compile(r'\\.|"|\n', re.S),
    "'": re.compile(r"\\.|'|\n", re.S),
    "`": re.compile(r"\\.|`", re.S),
    '"""': re.compile(r'\\.|"""', re.S),
    "'''": re.compile(r"\\.|'''", re.S),
}
VERBATIM_CLOSE = re.compile(r'""|"')
INDENT = re.compile(r"[ \t]*")


class TextKind(StrEnum):
    """Where a scanned text comes from, which decides how a bare credential value is read."""

    SOURCE = "source"  # a code file: (a) and (b)
    CONFIG = "config"  # env, ini, toml, yaml, json, properties, shell, Dockerfile: lookups and placeholders
    FREE = "free"  # prose, a document, a final message, tool output: (a)
    DATA = "data"  # a Bash command, its words and arguments: (a)
    OUTBOUND = "outbound"  # a URL or a request argument that leaves the machine: (a)


# Kinds where a value on a later line than its key may be a first word followed by more
# text, or sit at the start of the line (loose_value).
LOOSE_LINE_KINDS = {TextKind.FREE, TextKind.CONFIG}
# The kind of a fenced block by its label: source for a programming language, config, data
# for a shell, free for prose, a diff and any label not listed (fence_kind).
FENCE_KINDS = {
    **dict.fromkeys(
        ("python", "py", "python3", "py3", "ipython", "pycon", "javascript", "js", "jsx", "mjs", "cjs", "typescript",
         "ts", "tsx", "rust", "rs", "go", "golang", "java", "kotlin", "kt", "kts", "swift", "c", "h", "cpp", "c++",
         "cc", "cxx", "hpp", "objc", "objective-c", "objectivec", "cs", "csharp", "fsharp", "fs", "vb", "vbnet",
         "rb", "ruby", "php", "lua", "scala", "dart", "elixir", "ex", "exs", "erlang", "erl", "haskell", "hs",
         "sql", "perl", "pl", "r", "julia", "jl", "clojure", "clj", "cljs", "groovy", "gradle", "ocaml", "ml",
         "elm", "zig", "nim", "solidity", "sol", "vue", "svelte", "qml"),
        TextKind.SOURCE,
    ),
    **dict.fromkeys(
        ("yaml", "yml", "json", "jsonc", "json5", "ini", "cfg", "conf", "cnf", "properties", "toml", "env", "dotenv",
         "dockerfile", "docker", "makefile", "make", "systemd", "hcl", "tf", "terraform", "tfvars", "nginx",
         "apache", "apacheconf", "ssh-config", "sshconfig", "gitconfig", "xml", "csv", "tsv", "http"),
        TextKind.CONFIG,
    ),
    **dict.fromkeys(
        ("sh", "bash", "zsh", "ksh", "shell", "console", "shell-session", "powershell", "ps1", "bat", "cmd"),
        TextKind.DATA,
    ),
    **dict.fromkeys(
        ("text", "txt", "plain", "plaintext", "markdown", "md", "log", "output", "none", "diff", "patch", "udiff"),
        TextKind.FREE,
    ),
}

Region = tuple[int, int, TextKind]
Layout = Callable[[str], list[Region]]


def path_kind(path: str | os.PathLike[str]) -> TextKind | None:
    """The kind the name of a file gives its content, or None when the name does not say."""
    name = Path(str(path)).name.lower()
    while Path(name).suffix in TEMPLATE_SUFFIXES:
        name = Path(name).stem
    suffix = Path(name).suffix
    if (
        suffix in CONFIG_SUFFIXES
        or name in CONFIG_NAMES
        or name.startswith(CONFIG_NAME_PREFIXES)
        or ".env." in name
    ):
        return TextKind.CONFIG
    return TextKind.SOURCE if suffix in SOURCE_SUFFIXES else None


def shebang_kind(first_line: str) -> TextKind | None:
    """The kind a `#!` line gives a script: source for a language interpreter, config for a
    shell, None otherwise."""
    m = SHEBANG.match(first_line)
    if m is None:
        return None
    prog = m.group("prog")
    if prog in SHELLS:
        return TextKind.CONFIG
    return TextKind.SOURCE if SHEBANG_SOURCE.fullmatch(prog) else None


def text_kind(path: str | os.PathLike[str], text: str = "") -> TextKind:
    """The kind of text, the content of the file at path: by its name, else by its `#!` line,
    else free text."""
    return path_kind(path) or shebang_kind(text.split("\n", 1)[0]) or TextKind.FREE


def closing(value: str, i: int) -> int | None:
    """The offset of the bracket that closes the one at i; None when value ends first (the
    pattern cut it at a space, a quote or a comma) or -1 when a bracket closes out of turn."""
    stack = []
    for k in range(i, len(value)):
        c = value[k]
        if c in BRACKETS:
            stack.append(BRACKETS[c])
        elif c in ")]}":
            if c != stack.pop():
                return -1
            if not stack:
                return k
    return None


def random_name(name: str) -> bool:
    """True when a name looks random rather than a chain of words: 12 or more characters,
    a fifth of them or more in parts of one or two letters (NAME_PART)."""
    if len(name) < RANDOM_NAME_MIN:
        return False
    short = sum(1 for part in NAME_PART.findall(name) if part[0].isalpha() and len(part) <= 2)
    return short * 5 >= len(name)


def code_expression(value: str, names_checked: bool = False) -> bool:
    """(a) on a bare value: a call, a member path or an index. A reference or dereference
    mark may come first (&cfg.token), a non-null mark and the closers of an enclosing call
    last. With names_checked, a name of the path that looks random (random_name) makes it
    a dotted token, not code. Placeholders are tested by credential_literal."""
    v = value.lstrip("&*")
    if len(value) - len(v) > 2:
        return False
    m = NAME.match(v)
    if m is None or (names_checked and random_name(m.group())):
        return False
    i, shaped = m.end(), False
    while i < len(v):
        link = MEMBER_LINK.match(v, i)
        if link:
            if names_checked and random_name(link.group("name")):
                return False
            i, shaped = link.end(), True
            continue
        j = i + (v[i] == "!")  # a macro call: env!(...)
        if j < len(v) and v[j] in "([":
            end = closing(v, j)
            if end is None:
                return True  # the value stops inside the arguments
            if end < 0:
                return False
            i, shaped = end + 1, True
            continue
        break
    return shaped and EXPRESSION_TAIL.fullmatch(v, i) is not None


def code_spans(text: str, start: int, end: int) -> list[Region]:
    """The inline code spans between start and end: a run of backticks to the next run of the
    same length on its line."""
    spans: list[Region] = []
    opened: re.Match[str] | None = None
    for run in CODE_RUN.finditer(text, start, end):
        if run.group() == "\n":
            opened = None
        elif opened is None:
            opened = run
        elif len(run.group()) == len(opened.group()):
            spans.append((opened.end(), run.start(), TextKind.SOURCE))
            opened = None
    return spans


def fence_kind(info: str) -> TextKind:
    """The kind of a fenced block by its info string: source with no label, else the kind
    FENCE_KINDS gives its first word, free text for a label it does not list."""
    if not info:
        return TextKind.SOURCE
    lang = FENCE_LANG.match(info)
    return FENCE_KINDS.get(lang.group().lower(), TextKind.FREE) if lang else TextKind.FREE


def markdown_layout(text: str) -> list[Region]:
    """A final message: a fenced block has the kind of its label (fence_kind), a fence left
    open is free text to the end, an inline code span is source, the rest is free text."""
    fences: list[Region] = []
    opened: tuple[str, int, int, TextKind] | None = None
    for f in FENCE.finditer(text):
        mark, info = f.group("mark"), f.group("info").strip()
        if opened is None:
            opened = (mark[0], len(mark), f.end(), fence_kind(info))
        elif mark[0] == opened[0] and len(mark) >= opened[1] and not info:
            fences.append((opened[2], f.start(), opened[3]))
            opened = None
    if opened is not None:
        fences.append((opened[2], len(text), TextKind.FREE))
    regions: list[Region] = []
    pos = 0
    for fence in fences:
        regions += code_spans(text, pos, fence[0])
        regions.append(fence)
        pos = fence[1]
    return regions + code_spans(text, pos, len(text))


def diff_layout(text: str) -> list[Region]:
    """Diff or patch output: the hunk lines under a `+++` header have the kind of the file it
    names, its removed (`-`) lines the kind of the file the `---` line before it names; any
    other line (the next file's `diff --git`, a commit header in git log -p) ends them."""
    headers = list(DIFF_HEADER.finditer(text))
    regions: list[Region] = []
    for k, h in enumerate(headers):
        limit = headers[k + 1].start() if k + 1 < len(headers) else len(text)
        hunk_end = HUNK_END.search(text, h.end() + 1, limit)
        stop = hunk_end.start() if hunk_end else limit
        new = text_kind(h.group("path"))
        old = text_kind(h.group("old")) if h.group("old") else new
        pos = h.end()
        if old is not new:
            for run in REMOVED_RUN.finditer(text, pos, stop):
                if run.start() > pos:
                    regions.append((pos, run.start(), new))
                regions.append((run.start(), run.end(), old))
                pos = run.end()
        if pos < stop:
            regions.append((pos, stop, new))
    return regions


def head_layout(text: str) -> list[Region]:
    """head or tail output over several files: the lines under `==> f <==` have f's kind."""
    headers = list(HEAD_HEADER.finditer(text))
    return [
        (h.end(), headers[k + 1].start() if k + 1 < len(headers) else len(text), text_kind(h.group("path")))
        for k, h in enumerate(headers)
    ]


def grep_layout(text: str) -> list[Region]:
    """grep output: a line whose location names a file has that file's kind after it."""
    regions: list[Region] = []
    for loc in GREP_LOCATION.finditer(text):
        end = text.find("\n", loc.end())
        regions.append((loc.end(), len(text) if end < 0 else end, text_kind(loc.group("path"))))
    return regions


def opens_string(text: str, line: int, i: int) -> bool:
    """True when the quote at i opens a string: it starts its line or follows a character
    that is not part of a word, or a string prefix (f'', rb""). An apostrophe inside a
    word (don't) opens nothing."""
    j = i - 1
    while j >= line and i - j <= 2 and text[j] in STRING_PREFIX_CHARS:
        j -= 1
    return j < line or not (text[j].isalnum() or text[j] == "_")


def string_end(text: str, opener: str, start: int, end: int) -> tuple[int, int]:
    """(end of the content, end of the closing quote) of the string whose opener ends at
    start: a backslash escapes the next character; a one-quote string left open ends with
    its line, any other with the text."""
    close = STRING_CLOSE[opener]
    k = start
    while (c := close.search(text, k, end)) is not None:
        if c.group()[0] == "\\":
            k = c.end()
        elif c.group() == "\n":
            return c.start(), c.start()
        else:
            return c.start(), c.end()
    return end, end


def inert_end(text: str, e: re.Match[str], line: int, indent_end: int, end: int) -> tuple[int, int] | None:
    """(end of the content, where code resumes) of the string or comment SOURCE_EVENT found
    at e, on the line that starts at line and whose indentation ends at indent_end; None
    when e opens neither. A comment runs to the end of its line, a block comment to its
    closer; one left open, like a multi-line string, runs to the end of the text."""
    tok, i, after = e.group(), e.start(), e.end()
    nxt = text[after : min(after + 1, end)]
    if tok in ('"', "'"):
        return string_end(text, tok, after, end) if opens_string(text, line, i) else None
    if tok in STRING_CLOSE:
        return string_end(text, tok, after, end)
    if tok.endswith('"'):
        if "#" in tok:  # Rust r#"..."#: no escapes, closed by a quote and as many #
            closer = '"' + "#" * tok.count("#")
            k = text.find(closer, after, end)
            return (end, end) if k < 0 else (k, k + len(closer))
        k = after  # C# @"...": no escapes, "" is a quote
        while (c := VERBATIM_CLOSE.search(text, k, end)) is not None:
            if c.group() == '"':
                return c.start(), c.end()
            k = c.end()
        return end, end
    if tok in ("/*", "<!--"):
        closer = "*/" if tok == "/*" else "-->"
        k = text.find(closer, after, end)
        return (end, end) if k < 0 else (k, k + len(closer))
    blank_after = nxt in ("", "\n", "\r", " ", "\t")
    comment = (
        tok == "//"
        or (tok == "#" and (blank_after or nxt in ("#", ":") or (i == line and text.startswith("!/", after, end))))
        or (tok == "--" and (i == line or text[i - 1] in " \t") and (blank_after or text.startswith("[[", after, end)))
        or (tok == ";" and i == indent_end and (blank_after or nxt == ";"))
    )
    if not comment:
        return None
    k = text.find("\n", after, end)
    return (end, end) if k < 0 else (k, k)


def source_inert_spans(text: str, start: int, end: int) -> tuple[list[int], list[int]]:
    """The (starts, ends) of the contents of the strings and comments of the source text
    text[start:end], in one pass: quoted strings, triple-quoted strings (Python, Kotlin,
    Scala, Swift, C# raw), backtick strings (JavaScript and TypeScript templates, Go raw
    strings), Rust raw strings, C# verbatim strings; `//`, `#`, `--` and `;` line comments
    and `/* */` and `<!-- -->` block comments. Only a `#` before a blank, `#`, `:` or a
    shebang path, a `--` between blanks and a `;` that starts its line open a comment, so
    a JavaScript private field, a decrement or a statement end does not."""
    starts: list[int] = []
    ends: list[int] = []
    line = pos = start
    indent_end = INDENT.match(text, line, end).end()
    while (e := SOURCE_EVENT.search(text, pos, end)) is not None:
        tok = e.group()
        if tok == "\n" or (tok == "\\" and text.startswith("\n", e.end(), end)):
            line = pos = text.index("\n", e.start()) + 1
            indent_end = INDENT.match(text, line, end).end()
            continue
        if tok == "\\":
            pos = e.end() + 1
            continue
        span = inert_end(text, e, line, indent_end, end)
        if span is None:
            pos = e.end()
            continue
        starts.append(e.end())
        ends.append(span[0])
        pos = span[1]
        newline = text.rfind("\n", e.end(), pos)
        if newline >= 0:
            line = newline + 1
            indent_end = INDENT.match(text, line, end).end()
    return starts, ends


class Scan:
    """One text being scanned for secrets: its kind, and the regions (fenced blocks, code
    spans, the files a diff, head or grep shows) a layout gives a kind of their own. Lines,
    regions and the strings and comments of source text are read once, when a match first
    needs them."""

    def __init__(self, text: str, kind: TextKind, layout: Layout | None = None) -> None:
        self.text = text
        self.kind = kind
        self.layout = layout
        self._inert: dict[tuple[int, int], tuple[list[int], list[int]]] = {}

    @cached_property
    def newlines(self) -> list[int]:
        return [m.start() for m in re.finditer("\n", self.text)]

    @cached_property
    def regions(self) -> tuple[list[int], list[Region]]:
        regions = self.layout(self.text) if self.layout else []
        return [r[0] for r in regions], regions

    def line_start(self, pos: int) -> int:
        i = bisect.bisect_left(self.newlines, pos)
        return self.newlines[i - 1] + 1 if i else 0

    def line_end(self, pos: int) -> int:
        i = bisect.bisect_left(self.newlines, pos)
        return self.newlines[i] if i < len(self.newlines) else len(self.text)

    def kind_at(self, pos: int) -> TextKind:
        starts, regions = self.regions
        i = bisect.bisect_right(starts, pos) - 1
        return regions[i][2] if i >= 0 and pos < regions[i][1] else self.kind

    def segment(self, pos: int) -> tuple[int, int]:
        """The region holding pos, or the stretch between two regions."""
        starts, regions = self.regions
        i = bisect.bisect_right(starts, pos) - 1
        if i >= 0 and pos < regions[i][1]:
            return regions[i][0], regions[i][1]
        return (regions[i][1] if i >= 0 else 0), (starts[i + 1] if i + 1 < len(starts) else len(self.text))

    def inert(self, pos: int) -> bool:
        """True when pos sits inside a string or a comment of the source text around it."""
        seg = self.segment(pos)
        if seg not in self._inert:
            self._inert[seg] = source_inert_spans(self.text, *seg)
        starts, ends = self._inert[seg]
        i = bisect.bisect_right(starts, pos) - 1
        return i >= 0 and pos < ends[i]

    def kind_of_key(self, pos: int) -> TextKind:
        """The kind of the text at a key; in source text, data inside a string or a comment
        (a connection string, a pasted fixture, a docstring, a note)."""
        kind = self.kind_at(pos)
        return TextKind.DATA if kind is TextKind.SOURCE and self.inert(pos) else kind


def loose_value(m: re.Match[str], scan: Scan) -> bool:
    """True when the value of a credential assignment match sits on a later line than its key
    and that line is not indented, or holds more than the value and a comment: a form only
    free and config text take (LOOSE_LINE_KINDS)."""
    text, start = scan.text, m.start("value")
    if text.find("\n", m.end("sep"), start) < 0:
        return False
    line = scan.line_start(start)
    quoted = start > line and text[start - 1] in "'\"`"
    alone = quoted or VALUE_LINE_TAIL.fullmatch(text, m.end("value"), scan.line_end(start)) is not None
    return not (text[line] in " \t" and alone)


def credential_literal(m: re.Match[str], scan: Scan) -> bool:
    """True when the value of a credential assignment match is a literal: quoted, or bare and
    neither (a) nor (b) for the kind of the text at its key. Never reports the value."""
    text, value, start = scan.text, m.group("value"), m.start("value")
    before = text[start - 1] if start else ""
    kind = scan.kind_of_key(m.start("key"))
    if loose_value(m, scan) and (kind not in LOOSE_LINE_KINDS or PROSE_WORD.fullmatch(value)):
        return False  # the next statement or command in code and in a shell, a sentence in prose
    if before in ("'", '"'):
        return True
    if PLACEHOLDER_FORM.fullmatch(value):
        return False
    if kind is TextKind.CONFIG:
        return True
    if code_expression(value, names_checked=kind is not TextKind.SOURCE):
        return False
    # a backtick opens a template string in code and a code span or substitution elsewhere:
    # only an expression inside it is not a literal
    return before == "`" or kind is not TextKind.SOURCE or SOURCE_NAME.fullmatch(value) is None


def generic_value(name: str, rx: re.Pattern[str], m: re.Match[str], scan: Scan) -> str | None:
    """The value a generic pattern matched, or None when it is not a real-looking literal.
    find_secrets and redact both decide through this one function."""
    value = m.group("value") if "value" in rx.groupindex else m.group(0)
    if not looks_real(value):
        return None
    if name == "credential assignment" and not credential_literal(m, scan):
        return None
    return value


def find_secret_lines(
    text: str, kind: TextKind = TextKind.FREE, layout: Layout | None = None
) -> list[tuple[str, int, int]]:
    """Return [(pattern name, first line, last line)] for secret-looking values in text; kind
    is where the text comes from, layout gives regions of it a kind of their own."""
    hits: list[tuple[str, int, int]] = []
    if not text:
        return hits
    scan = Scan(text, kind, layout)
    for name, rx in SECRET_PATTERNS:
        line, counted = 1, 0
        for m in rx.finditer(text):
            if name in GENERIC and generic_value(name, rx, m, scan) is None:
                continue
            line += text.count("\n", counted, m.start())
            counted = m.start()
            hits.append((name, line, line + text.count("\n", m.start(), m.end())))
    return hits


def find_secrets(text: str, kind: TextKind = TextKind.FREE, layout: Layout | None = None) -> list[tuple[str, int]]:
    """Return [(pattern name, line number)] for secret-looking values in text, as
    find_secret_lines does, with the line each one starts on."""
    return [(name, first) for name, first, _ in find_secret_lines(text, kind, layout)]


def redact(text: str, kind: TextKind = TextKind.FREE, layout: Layout | None = None) -> tuple[str, int]:
    """Replace secret-looking values in text; returns (new_text, count). kind and layout as
    for find_secrets."""
    count = 0

    def sub(name, rx):
        nonlocal text
        scan = Scan(text, kind, layout)

        def repl(m):
            nonlocal count
            if name in GENERIC:
                if generic_value(name, rx, m, scan) is None:
                    return m.group(0)
                count += 1
                start, end = m.span("value") if "value" in rx.groupindex else m.span(0)
                whole = m.group(0)
                return whole[: start - m.start()] + f"[REDACTED {name}]" + whole[end - m.start() :]
            count += 1
            return f"[REDACTED {name}]"

        text = rx.sub(repl, text)

    for name, rx in SECRET_PATTERNS:
        sub(name, rx)
    return text, count


# The answers about a path are kept for the length of the call: a text that is read flat gives the same
# words several times.
@cache
def is_secret_file(path):
    name = Path(str(path)).name
    if not name:
        return False
    if under_protected_home(path):
        return True
    if any(fnmatch.fnmatch(name, g) for g in SECRET_FILE_EXCEPTIONS):
        return False
    return any(fnmatch.fnmatchcase(name.lower(), g.lower()) for g in SECRET_FILE_GLOBS)


@cache
def resolve(path, cwd):
    p = Path(os.path.expanduser(str(path)))
    if not p.is_absolute():
        p = Path(cwd) / p
    try:
        return p.resolve()
    except (OSError, RuntimeError):
        return p


@cache
def path_parts(path: str | os.PathLike[str]) -> tuple[str, ...]:
    """The anchor of a path, empty for a relative one, then its names. normcase changes a path on
    Windows only, where pathlib compares two paths without regard to case."""
    p = Path(os.path.normcase(path))
    return (p.anchor, *(p.parts[1:] if p.anchor else p.parts))


def under_any(path: str | os.PathLike[str], folders: Sequence[tuple[str, ...]]) -> bool:
    """Whether path is one of the folders, given as their parts, or below one. It answers what
    Path.relative_to does, which is far too slow on a miss for a command with thousands of paths."""
    parts = path_parts(path)
    return any(parts[: len(folder)] == folder for folder in folders)


def under(path, root):
    return under_any(path, (path_parts(root),))


PROTECTED_HOME_PARTS = [path_parts(d) for d in PROTECTED_HOME_PATHS]
SYSTEM_PARTS = [path_parts(d) for d in SYSTEM_DIRS]
TEMP_PARTS = [path_parts(d) for d in TEMP_PREFIXES]


@cache
def under_protected_home(path):
    p = Path(os.path.expanduser(str(path)))
    if not p.is_absolute():
        return False
    return under_any(p, PROTECTED_HOME_PARTS)


@cache
def resolved_folder(folder: str) -> Path:
    return Path(folder).resolve()


def is_temp(path, data):
    if under_any(path, TEMP_PARTS):
        return True
    for key in ("scratchpad_dir",):
        if data.get(key) and under(path, resolved_folder(data[key])):
            return True
    for env in ("TMPDIR", "TMP", "TEMP"):
        if os.environ.get(env) and under(path, resolved_folder(os.environ[env])):
            return True
    return under(path, HOME / ".claude")


def project_dir(data):
    return resolved_folder(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd())


def inside_project(path, data):
    p = resolve(path, data.get("cwd") or os.getcwd())
    return under(p, project_dir(data)) or is_temp(p, data)


def git(args, cwd):
    return git_answer(tuple(args), cwd)


@cache
def git_answer(args: tuple[str, ...], cwd: str) -> tuple[int, str]:
    """The exit code and stdout of a git command, 1 and nothing when it cannot run. Kept for the length
    of the call: the hook runs before the command it judges, so the repository does not change."""
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, errors="replace", timeout=15)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def default_branch(cwd):
    rc, out = git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], cwd)
    if rc == 0 and out.strip():
        return out.strip().split("/", 1)[-1]
    for cand in ("main", "master"):
        if git(["show-ref", "--verify", "--quiet", f"refs/heads/{cand}"], cwd)[0] == 0:
            return cand
    return "main"


def current_branch(cwd):
    rc, out = git(["symbolic-ref", "--short", "HEAD"], cwd)
    return out.strip() if rc == 0 else ""


def head_is_pushed(cwd):
    rc, up = git(["rev-parse", "--abbrev-ref", "@{upstream}"], cwd)
    if rc != 0 or not up.strip():
        return False
    return git(["merge-base", "--is-ancestor", "HEAD", up.strip()], cwd)[0] == 0


# ---- command parsing -----------------------------------------------------------
# output_reading, the PostToolUse side, reads OPERATORS, WRAPPERS, SHELLS and ASSIGNMENT as they are: a
# change there changes how a tool result is redacted. What only the scanner knows stands beside them:
# `builtin` in wrapper_end, SCRIPT_SHELL and SHELL_ASSIGNMENT.
OPERATORS = {";", "&&", "||", "|", "|&", "&", "(", ")", ";;"}
WRAPPERS = {"sudo", "env", "nice", "time", "nohup", "command", "exec", "stdbuf", "ionice", "doas", "timeout"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish"}
# The names of the shells that run a heredoc or a pipe as their script, also with a version (`bash-5.2`).
SCRIPT_SHELL = re.compile(r"(?:r?ba|z|da|r?k|mk|lk|pdk|a|ya|po|t?c|fi)?sh(?:-?[0-9][0-9.]*+)?")
SHELL_VARIABLES = {"$SHELL", "${SHELL}", "$BASH", "${BASH}"}
# With one of these and no command, sudo and doas start a shell.
ROOT_SHELL_OPTIONS = {"-s", "-i", "--shell", "--login"}
# With one of these a shell reads its script from its input, whatever words follow.
SHELL_INPUT_OPTION = re.compile(r"-[A-Za-rt-z]*+s[A-Za-z]*+")
# The options whose value is a file that the shell runs first, and the variables that name one.
STARTUP_OPTIONS = ("--rcfile", "--init-file")
STARTUP_ASSIGNMENT = re.compile(r"(?:BASH_)?ENV\+?=<\(")
SOURCES = {".", "source"}
# The files that are an open descriptor of the shell itself.
DESCRIPTOR_FILE = re.compile(r"/(?:dev|proc/[^/]+)/fd/[0-9]+")
# The descriptor in front of a redirection that the scanner leaves unmarked: a long one, or a variable.
LONG_DESCRIPTOR = re.compile(r"[0-9]+|\{[A-Za-z_][A-Za-z0-9_]*\}")


def strict_tokens(cmd):
    """Shell words and operators of cmd, or None when its quotes do not balance."""
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>")
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        return list(lex)
    except ValueError:
        return None


def tokenize(cmd):
    toks = strict_tokens(cmd)
    return cmd.split() if toks is None else toks


# The removal check must tell a redirection from a file to remove, and the words alone cannot:
# `rm '>' .` reads like `rm > .` and `rm 2 >f` like `rm 2>f`. The scanner below knows what is quoted
# and what is glued, so it marks each operator and its descriptor, and a word without a mark is
# judged as a file.
IO_DUPLICATORS = {">&", "<&"}
# One digit: a longer number is an argument to some shells, and to bash when it is too large.
DESCRIPTOR = re.compile(r"[0-9](?=[<>](?!\())")
DUPLICATED = re.compile(r"[0-9]+|-")
# Stands for the raw text of a substitution where a word is judged as a path: its slashes and `..`
# are not part of the path. No variable name can be read across it.
UNKNOWN_PART = "$()"
# The same in a text that is read flat, where a parenthesis would end the command that holds it.
FLAT_PART = "$"
# A value that is only a name holds nothing of that kind, and stays as it is written.
NAMED_VALUE = re.compile(r"\$\{[A-Za-z0-9_]+\}")
# The path form of a word that is made of substitutions and variables only.
VANISHING = re.compile(rf"(?:{re.escape(UNKNOWN_PART)}|\$[A-Za-z_][A-Za-z0-9_]*+|{NAMED_VALUE.pattern})++")
# What stands in front of the word that `${NAME:-word}`, `${NAME=word}` or `${NAME:+word}` gives.
WORD_GIVEN = re.compile(r"!?(?:[A-Za-z_][A-Za-z0-9_]*+|[0-9]++|[@*#?$!-])(?:\[.*?\])?:?[-=+]", re.S)
GIVING_EXPANSION = re.compile(r"\$(?:\\\n)*+\{" + WORD_GIVEN.pattern, re.S)
# Between the words that the shell makes of one given outside quotes. No word holds a NUL.
SPLIT = "\0"
BLANK_RUN = re.compile(r"[ \t\n]+")


class Word(str):
    """A shell word that carries more than its text."""

    # its role in a redirection: `op` for the operator, `fd` for the descriptor number in front of it
    redirect: str | None = None
    # the word with each substitution as one UNKNOWN_PART, for a rule that judges a path or a host
    path: str | None = None
    # the words the command receives when each `${NAME:-word}` in it gives its word, and those that an
    # extended pattern such as `@(a|b)` stands for
    given: tuple[str, ...] = ()
    # in a text that is read flat: its quotes pair, and the copy of its command without quotes tells
    # which path it names
    quoted: bool = False
    # it is a `$( )` outside quotes with nothing but variables and other substitutions beside it, which
    # may give no word, or a wrapper such as `sudo`
    vanishes: bool = False
    # what follows the last substitution of a word with a `$( )` outside quotes: the whole name of the
    # file when that gives nothing or ends in a slash
    tail: str = ""
    # the words it receives when what stands between backticks in it is an `echo`: they were always
    # judged as its arguments
    printed: tuple[str, ...] = ()
    # the exact text the shell passes on, when the word is itself a script, and where in it stand the
    # substitutions, whose commands are those of the text around it: start, end, and what each gives
    script: str | None = None
    read: tuple[tuple[int, int, str], ...] = ()


def path_form(word: str) -> str:
    """The word as a path or a host is judged: what a substitution holds is no part of it."""
    form = getattr(word, "path", None)
    return word if form is None else form


def script_form(word: str) -> str:
    form = getattr(word, "script", None)
    return word if form is None else form


def spans_read(word: str, at: int = 0) -> dict[int, tuple[int, str]]:
    """The substitutions of a word that is read as a script from the offset at on."""
    return {at + start: (at + end, given) for start, end, given in getattr(word, "read", ())}


# ---- heredocs ----------------------------------------------------------------------
# Commands that show or write their input as it is.
TEXT_SINKS = {"cat", "tee"}
# Commands that start no shell, whatever shell one of their words names.
STARTS_NO_SHELL = TEXT_SINKS | {"git", "gh", "grep"}
# Subcommands that take a heredoc or an argument as message text and never run it.
GIT_MESSAGE_SUBS = {"commit", "tag", "notes"}
# Those whose message is scanned for personal data.
GIT_SCANNED_SUBS = ("commit", "tag")
GH_BODY_SUBS = {("pr", "create"), ("pr", "edit"), ("pr", "comment"), ("pr", "review"), ("pr", "merge"),
                ("issue", "create"), ("issue", "edit"), ("issue", "comment"), ("release", "create"),
                ("release", "edit")}
# Options whose `-` value makes git or gh read stdin as the message, and the ones that open an
# editor, which would inherit that stdin.
GIT_STDIN_OPTS = ("-F", "--file")
GH_STDIN_OPTS = ("-F", "--body-file", "--notes-file")
EDITOR_OPTS = {"-e", "--edit", "--editor"}
# git global options that can make git run a configured command (an editor, a hook, a pager).
GIT_CONFIG_OPTS = ("-c", "--config-env", "--exec-path")
# Options whose value is message text, not a file. A short git cluster such as `-am` ends in
# -m after flags that take no value.
GIT_MESSAGE_OPTS = {"-m", "--message"}
GIT_SHORT_MESSAGE = re.compile(r"-[asnvqeziop]*m")
GH_MESSAGE_OPTS = {"-b", "--body", "-t", "--title", "--subject", "-n", "--notes"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# What the shell itself takes for an assignment in front of a command: also `NAME+=` and `NAME[expr]=`,
# where expr may hold brackets of its own (`a[${b[0]}]=`).
SHELL_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\[.*?\])?\+?=", re.S)


def _message_args(toks):
    """Arguments after the subcommand when toks is a git or gh command that takes message text."""
    sub, args = git_parts(toks)
    if sub in GIT_MESSAGE_SUBS:
        return args
    if toks and Path(toks[0]).name == "gh" and len(toks) >= 3 and (toks[1], toks[2]) in GH_BODY_SUBS:
        return toks[3:]
    return None


def _names_stdin(args, opts):
    """True when args give `-` as the value of one of opts: `-F -`, `-F-`, `--file=-`."""
    for k, a in enumerate(args):
        for o in opts:
            attached = o + ("=-" if o.startswith("--") else "-")
            if a == attached or (a == o and args[k + 1 : k + 2] == ["-"]):
                return True
    return False


def _stdin_message(before, words):
    """True when a git or gh stage reads its stdin as message text and nothing it runs reads it. before
    is what stands in front of its words.

    That takes `-F -` (git commit/tag/notes) or `--body-file -` (gh), no editor option, and
    no `-c` or variable assignment that could name an editor or a hook to run instead.
    """
    if any(SHELL_ASSIGNMENT.match(t) for t in before):
        return False
    if any(t in EDITOR_OPTS for t in words):
        return False
    if Path(words[0]).name == "git":
        sub, args = git_parts(words)
        options = words[1 : len(words) - len(args) - 1]
        if sub not in GIT_MESSAGE_SUBS or any(t.startswith(GIT_CONFIG_OPTS) for t in options):
            return False
        return _names_stdin(args, GIT_STDIN_OPTS)
    args = _message_args(words)
    return args is not None and _names_stdin(args, GH_STDIN_OPTS)


def _message_option(prefix, prev, git):
    """True when a word that starts with prefix, after the word prev, is a message option's value."""
    if git:
        if prefix.startswith("--message=") or (not prefix.startswith("--") and GIT_SHORT_MESSAGE.match(prefix)):
            return True
        return not prefix.startswith("-") and (prev in GIT_MESSAGE_OPTS or bool(GIT_SHORT_MESSAGE.fullmatch(prev)))
    long_opts = tuple(o + "=" for o in GH_MESSAGE_OPTS if o.startswith("--"))
    short_opts = tuple(o for o in GH_MESSAGE_OPTS if not o.startswith("--"))
    if prefix.startswith(long_opts) or (not prefix.startswith("--") and prefix.startswith(short_opts)):
        return True
    return not prefix.startswith("-") and prev in GH_MESSAGE_OPTS


# ---- the commands of a command text --------------------------------------------------
# One walk of the raw text, with the grammar of bash, finds every command and makes its words. The
# reader that decides where a command ends is the one that decides what its words are, so a command
# is judged with its own words and no others. A text it cannot follow is read flat (flat_commands).
NESTING_LIMIT = 64
# Characters of nested scripts read in one call; past the limit a script is read flat. No text a
# system passes to a shell comes near it.
READING_LIMIT = 1_000_000
SCRIPT_DEPTH = 3

BLANKS = re.compile(r"(?:[ \t]|\\\n)*+")
CONTINUED = re.compile(r"(?:\\\n)*+")
PLAIN_RUN = re.compile(r"""[^ \t\n;&|()<>'"\\$`]++""")
METACHARACTERS = " \t\n;&|()<>"
WORD_END = " \t\n;&|)"
CONTROL_OPERATOR = re.compile(r";;&|;;|;&|;|&&|&|\|\||\|&|\|")
PIPES = ("|", "|&")
CONTINUING = ("&&", "||", *PIPES)  # an operator at the end of a line goes on with the next one
IO_TOKEN = re.compile(r"&>>|&>|<<<|<<-|<<|<&|<>|<|>>|>&|>\||>")
QUOTED_RUN = re.compile(r'[^"\\$`]++')
SINGLE_QUOTED = re.compile(r"'([^']*+)'")
ANSI_QUOTED = re.compile(r"'((?:[^'\\]|\\.)*+)'", re.S)
ANSI_ESCAPE = re.compile(
    r"""\\(?:(?P<letter>[abeEfnrtv\\'"?])|(?P<octal>[0-7]{1,3})|x(?P<hex>[0-9A-Fa-f]{1,2})"""
    r"|u(?P<short>[0-9A-Fa-f]{1,4})|U(?P<long>[0-9A-Fa-f]{1,8})|c(?P<control>.))",
    re.S,
)
ANSI_LETTERS = {
    "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v",
    "\\": "\\", "'": "'", '"': '"', "?": "?",
}
BACKTICK_BODY = re.compile(r"(?:[^`\\]|\\.)*+", re.S)
# The backslashes the shell drops from the text of backticks before it reads that text.
BACKTICK_ESCAPE = re.compile(r"\\([`$\\])")
QUOTED_BACKTICK_ESCAPE = re.compile(r'\\([`$\\"])')
# The same for the body of a heredoc with an unquoted delimiter.
BODY_ESCAPE = re.compile(r"\\(?:([`$\\])|\n)")
EXPANSION = re.compile(r"[\\$`]")
BRACE_RUN = re.compile(r"""[^}'"\\$`<>]++""")
BRACKET_RUN = re.compile(r"""[^\[\]'"\\$`]++""")
# The pieces of a text in which a bracket or a parenthesis is searched for its match.
QUOTED_OR_ONE = r"""\\.|\$\$|\$'(?:[^'\\]|\\.)*+'|'[^']*+'|"(?:[^"\\]|\\.)*+"|`(?:[^`\\]|\\.)*+`|."""
# How many times its own length a text may be searched for the closers of brackets.
SEARCHES = 16
NESTED_PIECE = {
    "(": re.compile(r"""[^()'"\\`$]++|""" + QUOTED_OR_ONE, re.S),
    "[": re.compile(r"""[^\[\]'"\\`$]++|""" + QUOTED_OR_ONE, re.S),
}
EMPTY_PARENS = re.compile(r"\((?:[ \t]|\\\n)*+\)")
# The start of `a[i + 1]=`, whose blanks and operators end no word in front of a command, and its end.
SUBSCRIPTED = re.compile(r"[A-Za-z_][A-Za-z0-9_]*+(?=\[)")
SUBSCRIPT_END = re.compile(r"\]\+?=")
WORD_BREAK = r"(?=[ \t\n;&|()<>]|\Z)"
IN_WORD = re.compile(r"(?:[ \t\n]|\\\n|#[^\n]*)*+in" + WORD_BREAK)
ESAC_WORD = re.compile("esac" + WORD_BREAK)
TIME_OPTIONS = re.compile(rf"(?:[ \t]++(?:-p|--){WORD_BREAK})*+")
COPROC_NAME = re.compile(
    r"[ \t]*+[A-Za-z_][A-Za-z0-9_]*+(?=[ \t]*+\(|[ \t]++(?:\{|\[\[|if|while|until|for|select|case)" + WORD_BREAK + ")"
)
EXTENDED_PATTERN = "?*+@!"
RESERVED = {
    "if", "then", "elif", "else", "fi", "while", "until", "do", "done", "for", "select", "case", "esac",
    "function", "{", "}", "!", "coproc", "time", "[[",
}
FLAT_DROPPED = RESERVED - {"[["}
FLAT_TOKEN = re.compile(
    r"\n|;;&|;;|;&|;|&?[<>]++[&|]?|&&|&|\|\||\|&|\||[()`]"
    r"|[A-Za-z_][A-Za-z0-9_]*+\[[^\n;&|()<>`\[\]]*+\]\+?=[^ \t\n;&|()<>`]*+|[^ \t\n;&|()<>`]++"
)
# The words and operators that shlex makes of a text whose quotes pair.
PAIRED_TOKEN = re.compile(
    r"""[ \t\r\n]++|[;&|()<>]++|(?:[^ \t\r\n;&|()<>'"\\]++|\\.|'[^']*+'|"(?:[^"\\]|\\.)*+")++""", re.S
)
QUOTED_PIECE = re.compile(r"""\\(.)|'([^']*)'|"((?:[^"\\]|\\.)*)\"""", re.S)
# The characters that end a word of a flat text, and what stands for each inside a quoted one.
HIDDEN = {ord(ch): 0xF0000 + ord(ch) for ch in METACHARACTERS + "`"}
SHOWN = {hidden: ch for ch, hidden in HIDDEN.items()}
JOINED_LINE = re.compile(r"\\(\n|.)", re.S)
SHELL_SCRIPT_OPTION = re.compile(r"-[A-Zabd-z]*+c[A-Za-z]*+")
SHELL_VALUE_OPTION = re.compile(r"[-+][A-NP-Za-np-z]*+[oO][A-Za-z]*+|--rcfile|--init-file")


# Plain classes: the hook starts anew for every tool call, and importing dataclasses costs each call
# several milliseconds.
class Command:
    """A simple command of a command text, with its own words and no others."""

    __slots__ = (
        "op", "piped", "words", "body", "pipe_to", "into", "message", "flat", "unquoted", "header",
        "items", "nested", "outputs", "docs", "pipeline", "stage", "within", "holder", "direct", "top", "loose",
        "substituted", "place", "start", "scripts", "takes", "opens", "keeps", "yields", "fed", "finished",
    )

    def __init__(
        self, op: str = "", piped: bool = False, words: list[str] | None = None, flat: bool = False,
        unquoted: bool = False, header: bool = False, items: bool = False,
    ) -> None:
        self.op = op  # the operator written before it; a newline is `;`
        self.piped = piped  # it reads a pipe, its own or that of the compound around it
        self.words: list[str] = [] if words is None else words
        self.body: list[str] = []  # words of the heredoc bodies it reads as data
        self.pipe_to: Command | None = None  # the simple command its output goes to
        self.into: list[Command] = []  # or those of the compound that it goes to
        # heredoc text that it takes from stdin as a git or gh message, or that a pipe carries to it
        self.message = ""
        self.flat = flat  # from the flat reading
        self.unquoted = unquoted  # a flat command again, with the quotes of its words removed
        self.header = header  # words that no command receives: a list, a pattern, a test, array items
        # what only the reader uses
        self.items = items  # the items of an array literal
        self.nested: list[Command] = []
        self.outputs: list[Command] = []  # those of nested that stand in a `>( )`
        self.docs: list[_Heredoc] = []
        self.pipeline: _Pipeline | None = None
        self.stage = 0  # its place in the pipeline
        self.within: list[Command] = []  # the commands of the compound it ends
        self.holder: _Holder | None = None
        self.direct = False  # in no substitution of the outer text
        self.top = False  # nor in a compound of it
        self.loose = False  # holds a substitution outside quotes
        self.substituted: list[int] = []  # its words with a quoted one
        self.place = 0  # of a command in a substitution: which word of the outer command that stands in
        self.start = 0  # where the command itself begins, after assignments and wrappers
        self.scripts: list[Command] | None = None  # those of its `-c` script, or of what it gives to eval
        self.takes: bool | None = None  # its input runs as a script
        self.opens: bool | None = None  # an `exec` that only redirects, see only_redirects
        self.keeps: bool | None = None  # a body that is read as a script may be its own input too
        self.yields = False  # its output runs as a script
        self.fed = False  # the bodies of its heredocs were read as scripts
        self.finished = False


class Script:
    """What a command text holds."""

    __slots__ = ("commands", "flat_from", "uncommented", "bodies", "values", "reread", "whole")

    def __init__(self, commands: list[Command], flat_from: int | None, uncommented: str, reader: "_Reader") -> None:
        self.commands = commands
        self.flat_from = flat_from  # where the flat reading begins
        self.uncommented = uncommented
        self.bodies = reader.bodies  # (files written, text body)
        self.values = reader.values  # bodies used as an argument
        # The flat part read again as shlex splits it and with the quotes of its words removed, and once
        # as a single command: a quoted path, or an argument of several lines, is judged no less strictly
        # than it was before the text was read flat.
        self.reread = reader.reread
        self.whole = reader.whole


class _Pipeline:
    __slots__ = ("stages", "plain", "known", "written", "targets", "readers")

    def __init__(self) -> None:
        self.stages: list[Command] = []
        self.plain = True  # simple commands only, with nothing written in front of them
        # what _Reader.classify finds, once for all the bodies of the pipeline
        self.known = False
        self.written: list[str] = []  # the files it writes, when no stage runs or sends its input
        self.targets: list[str] | None = None  # the same when a body it reads is text, None when it is not
        self.readers: list[Command] = []  # the stages that take their input as a message


class _Holder:
    """The word of a command whose quoted `$( )` is being read."""

    __slots__ = ("command", "index", "pieces", "count")

    def __init__(self, command: Command, index: int, pieces: list[str]) -> None:
        self.command = command
        self.index = index
        self.pieces = pieces
        self.count = len(pieces)  # those in front of the substitution

    def prefix(self) -> str:
        """What the word holds before it. Joined only when asked for: a word may hold thousands."""
        return "".join(self.pieces[: self.count])


class _Cut:
    """The last point between two commands with nothing open: a flat reading begins there."""

    __slots__ = ("at", "count", "op", "piped", "pipeline", "feeds")

    def __init__(
        self, at: int = 0, count: int = 0, op: str = "", piped: bool = False, pipeline: _Pipeline | None = None,
        feeds: tuple[int, int] | None = None,
    ) -> None:
        self.at = at
        self.count = count  # commands read before it
        self.op = op
        self.piped = piped
        self.pipeline = pipeline  # what the command after it belongs to
        self.feeds = feeds  # the commands whose output goes to that one


class _Heredoc:
    __slots__ = ("delimiter", "quoted", "strip", "cut", "body", "expanded")

    def __init__(self, delimiter: str, quoted: bool, strip: bool, cut: _Cut) -> None:
        self.delimiter = delimiter
        self.quoted = quoted
        self.strip = strip
        self.cut = cut
        self.body = ""
        self.expanded: tuple[str, dict[int, tuple[int, str]]] | None = None  # see _Reader.expanded_body


class _Compound:
    __slots__ = ("kind", "start", "piped", "pipeline", "feeds")

    def __init__(
        self, kind: str, start: int, piped: bool, pipeline: _Pipeline, feeds: tuple[int, int] | None
    ) -> None:
        self.kind = kind
        self.start = start  # index of its first command
        self.piped = piped
        self.pipeline = pipeline
        self.feeds = feeds  # the commands whose output it reads


class _Unfollowed(Exception):
    """The walk met a text it cannot follow."""


class _Parts:
    """The pieces of a word, in the forms Word carries."""

    def __init__(self) -> None:
        self.value: list[str] = []
        self.script: list[str] = []
        self.path: list[str] = []
        self.given: list[str] = []
        self.loose = False  # a `$( )` outside quotes is in it
        # which of the pieces is a pattern, its alternatives, and whether it may match nothing
        self.choices: list[tuple[int, list[str], bool]] = []
        self.printed: list[str] | None = None  # kept from the first `echo` between backticks on
        self.read: list[tuple[int, int, str]] = []
        self.length = 0  # of the script form

    def add(self, value: str, script: str | None = None, path: str | None = None, given: str | None = None) -> None:
        script = value if script is None else script
        path = value if path is None else path
        self.value.append(value)
        self.script.append(script)
        self.path.append(path)
        self.given.append(path if given is None else given)
        if self.printed is not None:
            self.printed.append(path)
        self.length += len(script)

    def add_substitution(self, raw: str, given: str = UNKNOWN_PART) -> None:
        self.read.append((self.length, self.length + len(raw), given))
        self.add(raw, path=UNKNOWN_PART, given=given)

    def add_echo(self, raw: str, printed: str) -> None:
        """The same for one that prints words the text names."""
        if self.printed is None:
            self.printed = list(self.path)
        self.add_substitution(raw)
        self.printed[-1] = printed

    def add_pattern(self, raw: str, letter: str, alternatives: list[str]) -> None:
        """Add the group of an extended pattern; the piece in front of it ends in the letter that makes it
        one. `!( )` stands for every name but its alternatives, so it names none."""
        if letter:
            self.given[-1] = self.given[-1][:-1]
        if letter != "!":
            self.choices.append((len(self.given), alternatives, letter in ("?", "*")))
        self.add(raw, path="*", given=letter + "*")

    def tail(self) -> str:
        """What follows the last substitution of a word with a `$( )` outside quotes."""
        return "".join(self.path).rpartition(UNKNOWN_PART)[2] if self.loose else ""

    def without_optional(self) -> list[str]:
        """The pieces, with nothing in the place of each pattern that may match nothing."""
        optional = {at for at, _, may_be_empty in self.choices if may_be_empty}
        return ["" if at in optional else piece for at, piece in enumerate(self.given)]

    def chosen(self) -> list[str]:
        """The words that the patterns of the word stand for: the word without those that may match
        nothing, and each alternative alone and in the place of its pattern, or only alone when those
        words would be longer than any path."""
        pieces = self.without_optional()
        words = ["".join(pieces)] if any(may_be_empty for *_, may_be_empty in self.choices) else []
        length = (sum(map(len, pieces)) + len(pieces)) * sum(len(alternatives) for _, alternatives, _ in self.choices)
        for at, alternatives, _ in self.choices:
            words += alternatives
            if length <= LONGEST_PATH:
                before, after = "".join(pieces[:at]), "".join(pieces[at + 1 :])
                words += [before + alternative + after for alternative in alternatives]
        return list(dict.fromkeys(words))

    def word(self) -> str:
        value, script, path = "".join(self.value), "".join(self.script), "".join(self.path)
        if value == script == path:
            return value
        word, given = Word(value), "".join(self.given)
        word.script, word.path, word.read = script, path, tuple(self.read)
        if self.loose:
            word.vanishes = VANISHING.fullmatch(path) is not None
            word.tail = self.tail()
        if given != path or self.choices:
            forms = [given, *self.chosen()] if given != path else self.chosen()
            word.given = tuple(part for form in forms for part in form.split(SPLIT) if part)
        if self.printed is not None:
            word.printed = tuple(part for part in "".join(self.printed).split(SPLIT) if part)
        return word


def ansi_text(quoted: str) -> str:
    """The text of `$'...'`. It ends at a NUL, as in the shell, and holds nothing that a path or an
    output stream refuses: an exception in a hook blocks nothing."""

    def octets(m: re.Match[str]) -> bytes:
        if m["letter"]:
            return ANSI_LETTERS[m["letter"]].encode()
        if m["octal"]:
            return bytes([int(m["octal"], 8) & 0xFF])
        if m["hex"]:
            return bytes([int(m["hex"], 16)])
        if m["control"]:
            return b"\x7f" if m["control"] == "?" else bytes([ord(m["control"]) & 0x1F])
        code = int(m["short"] or m["long"], 16)
        return ("\ufffd" if code > 0x10FFFF or 0xD800 <= code <= 0xDFFF else chr(code)).encode()

    pieces: list[bytes] = []
    at = 0
    for m in ANSI_ESCAPE.finditer(quoted):
        pieces += [quoted[at : m.start()].encode("utf-8", "surrogatepass"), octets(m)]
        at = m.end()
    text = b"".join(pieces) + quoted[at:].encode("utf-8", "surrogatepass")
    return text.split(b"\0", 1)[0].decode("utf-8", "replace")


class _Reader:
    """One walk of one text. It never denies: check_bash judges what it returns."""

    def __init__(
        self, text: str, depth: int, level: int, spent: list[int], known: dict[int, tuple[int, str]],
        outer: bool = False,
    ) -> None:
        self.text = text
        # the substitutions that the text around this one has read: start, end and what each gives
        self.known = known
        self.known_starts = sorted(known)
        # the text to search for a closer in: no quote or bracket that one of those spans holds is one
        self.plain = with_spans(text, [(at, known[at][0], "\0" * (known[at][0] - at)) for at in self.known_starts])
        self.end = len(text)
        self.depth = depth  # scripts given to a shell around this text
        self.level = level  # contexts open around the current offset
        self.spent = spent
        self.outer = outer  # the text of the call itself
        self.is_body = False  # a heredoc body, whose double quotes are letters
        self.cut = _Cut()
        self.comments: list[tuple[int, int]] = []
        self.closers: dict[int, int | None] = {}  # offset of a `(` or `[` seen by matching: its closer
        self.searched = 0  # characters that matching has gone over
        self.bodies: list[tuple[list[str], str]] = []
        self.values: list[str] = []
        self.reached: dict[tuple[int, Callable[[Command], bool]], Command | None] = {}  # see downstream
        self.handed: dict[tuple[int, Callable[[Command], bool]], bool] = {}  # see hands_on
        self.asked: list[list[Command]] = []  # see option_script; kept so that their ids stay their own
        self.messages: dict[int, int | None] = {}  # see message_place
        self.reread: list[Command] = []
        self.whole: list[Command] = []
        self.listed: list[Command] = []  # the commands of this text, for input_runs
        self.runs: bool | None = None

    # ---- words
    def deeper(self) -> None:
        self.level += 1
        if self.level > NESTING_LIMIT:
            raise _Unfollowed

    def at_word(self, i: int) -> bool:
        """True when a word starts at i; `<(` and `>(` start one."""
        return i < self.end and (self.text[i] not in METACHARACTERS or self.text.startswith(PROCESS_SUBSTITUTIONS, i))

    def word(self, i: int, scope: "_Scope", owner: Command, extended: bool = True) -> tuple[str, int, bool]:
        """(the word at i, the offset after it, whether it is written without any quoting). extended
        reads `!(...)` and the like as a pattern; where a command may start, `!` is a word of its own."""
        text = self.text
        run = PLAIN_RUN.match(text, i)
        if run and (run.end() == self.end or text[run.end()] in WORD_END):
            return run[0], run.end(), True
        parts, bare = _Parts(), True
        while i < self.end:
            run = PLAIN_RUN.match(text, i)
            if run:
                parts.add(run[0])
                i = run.end()
                if extended and text.startswith("(", i) and text[i - 1] in EXTENDED_PATTERN:
                    after, alternatives = self.pattern_group(i + 1, scope, owner)
                    parts.add_pattern(text[i:after], text[i - 1], alternatives)
                    i, bare = after, False
                continue
            if text.startswith("\\\n", i):
                i += 2
                continue
            after = self.piece(i, parts, scope, owner, direct=True)
            if after is None:
                break
            i, bare = after, False
        return parts.word(), i, bare

    def piece(self, i: int, parts: _Parts, scope: "_Scope", owner: Command, direct: bool = False) -> int | None:
        """Read the quoted piece or the substitution at i, outside double quotes; None when there is none."""
        text, ch = self.text, self.text[i]
        if i in self.known:
            return self.substitution_read(i, parts, quoted=False)
        if ch == "'":
            close = self.plain.find("'", i + 1)
            if close < 0:
                raise _Unfollowed
            self.literal(i + 1, close, parts)
            return close + 1
        if ch == '"':
            return self.double_quotes(i + 1, parts, scope, owner, direct)
        if ch == "\\":
            if i + 1 == self.end:  # the line it continues is missing
                raise _Unfollowed
            parts.add(text[i + 1])
            return i + 2
        if ch == "$":
            return self.dollar(i, parts, scope, owner, quoted=False)
        if ch == "`":
            return self.backticks(i, parts, owner, quoted=False)
        if text.startswith(PROCESS_SUBSTITUTIONS, i):
            before = len(owner.nested)
            after = self.substitution(i + 2, scope, owner, ")")
            if ch == ">":
                owner.outputs += owner.nested[before:]
            owner.loose = True
            parts.add_substitution(text[i:after])
            return after
        return None

    def literal(self, start: int, stop: int, parts: _Parts, decoded: Callable[[str], str] = str) -> None:
        """Add the text between single quotes. What the text around this one gives in it is expanded
        already, so it is a substitution there and no letters."""
        for at in self.known_starts[bisect.bisect_left(self.known_starts, start) :]:
            if at >= stop:
                break
            parts.add(decoded(self.text[start:at]))
            start = self.substitution_read(at, parts)
        parts.add(decoded(self.text[start:stop]))

    def substitution_read(self, i: int, parts: _Parts, quoted: bool = True) -> int:
        """Take the substitution at i as it is: its commands are judged with the text around this one."""
        end, given = self.known[i]
        parts.loose = parts.loose or (not quoted and self.text.startswith("$(", i))
        parts.add_substitution(self.text[i:end], given if quoted else BLANK_RUN.sub(SPLIT, given))
        return end

    def double_quotes(self, i: int, parts: _Parts, scope: "_Scope", owner: Command, direct: bool = False) -> int:
        """Read up to the closing double quote. Before a `$` or a backtick the word keeps the backslash,
        which tells it from a live one, and the script form drops it."""
        text = self.text
        parts.add("")
        while i < self.end:
            run = QUOTED_RUN.match(text, i)
            if run:
                parts.add(run[0])
                i = run.end()
            elif text[i] == '"':
                return i + 1
            elif text[i] == "\\":
                escaped = text[i + 1 : i + 2]
                if escaped in ('"', "\\"):
                    parts.add(escaped)
                elif escaped != "\n":
                    parts.add("\\" + escaped, script=escaped if escaped in ("$", "`") else None)
                i += 2
            elif text[i] == "$":
                i = self.dollar(i, parts, scope, owner, quoted=True, direct=direct)
            else:
                i = self.backticks(i, parts, owner, quoted=True)
        raise _Unfollowed

    def dollar(
        self, i: int, parts: _Parts, scope: "_Scope", owner: Command, quoted: bool, direct: bool = False
    ) -> int:
        """Read what the `$` at i introduces; the text of a substitution stays in the word as written."""
        text = self.text
        if i in self.known:
            return self.substitution_read(i, parts)
        at = CONTINUED.match(text, i + 1).end()
        opener, given = text[at : at + 1], UNKNOWN_PART
        if opener == "'" and not quoted:
            ansi = ANSI_QUOTED.match(self.plain, at)
            if not ansi:
                raise _Unfollowed
            self.literal(*ansi.span(1), parts, ansi_text)
            return ansi.end()
        if opener == '"' and not quoted:
            return self.double_quotes(at + 1, parts, scope, owner, direct)
        if opener == "(":
            after = self.arithmetic_end(at)
            if after is not None:
                self.deeper()
                self.calculation(at + 2, after - 2, scope, owner)
                self.level -= 1
            else:
                holder = _Holder(owner, len(owner.words), parts.value) if quoted and direct else None
                after = self.substitution(at + 1, scope, owner, ")", holder)
                if quoted:
                    owner.substituted.append(len(owner.words))
                else:
                    owner.loose = parts.loose = True
        elif opener == "{":
            after, given = self.braces(at + 1, scope, owner, quoted)
        elif opener == "[":
            after = self.brackets(at + 1, scope, owner, quoted)
        elif opener == "$":  # the process id: the second `$` opens nothing
            parts.add("$$")
            return at + 1
        else:
            parts.add("$")
            return i + 1
        raw = text[i:after]
        if NAMED_VALUE.fullmatch(raw):
            parts.add(raw)
        else:
            parts.add_substitution(raw, given)
        return after

    def backticks(self, i: int, parts: _Parts, owner: Command, quoted: bool) -> int:
        """Read the script between the backtick at i and the next unescaped one, whatever it holds."""
        text = self.text
        if i in self.known:
            return self.substitution_read(i, parts)
        close = BACKTICK_BODY.match(self.plain, i + 1).end()
        if not text.startswith("`", close):
            raise _Unfollowed
        body = (QUOTED_BACKTICK_ESCAPE if quoted else BACKTICK_ESCAPE).sub(r"\1", text[i + 1 : close])
        inner: list[Command] = []
        self.read(body, inner, self.depth)
        self.hold(owner, inner)
        printed = None
        if quoted:
            owner.substituted.append(len(owner.words))
        else:
            owner.loose = True
            printed = echoed_words(inner)
        if printed:
            parts.add_echo(text[i : close + 1], printed)
        else:
            parts.add_substitution(text[i : close + 1])
        return close + 1

    def hold(self, owner: Command, commands: list[Command]) -> None:
        """Add the commands of a substitution in the word of the owner that is being read."""
        for command in commands:
            command.place = len(owner.words)
        owner.nested += commands

    def substitution(self, i: int, scope: "_Scope", owner: Command, closer: str, holder: _Holder | None = None) -> int:
        """Read the script of a substitution up to its closer: its commands come after the owner."""
        self.deeper()
        inner = _Scope(self, closer, scope.busy_line(), holder)
        after = inner.run(i)
        self.level -= 1
        self.hold(owner, inner.commands)
        return after

    def braces(self, i: int, scope: "_Scope", owner: Command, quoted: bool) -> tuple[int, str]:
        """The offset after the `}` of the `${` whose content starts at i, and what the expansion gives:
        its word when it has one, as in `${NAME:-word}`. A bare `{` is not counted."""
        text = self.text
        if text[i : i + 1] in (" ", "\t", "\n", "|"):
            # `${ cmd; }` and `${| cmd; }` run a script since bash 5.3
            owner.loose = True
            return self.substitution(i + 1, scope, owner, "}"), UNKNOWN_PART
        self.deeper()
        content = _Parts()
        while i < self.end:
            run = BRACE_RUN.match(text, i)
            if run:
                content.add(run[0] if quoted else BLANK_RUN.sub(SPLIT, run[0]))
                i = run.end()
            elif text[i] == "}":
                self.level -= 1
                given = "".join(content.given)
                word = WORD_GIVEN.match(given)
                return i + 1, given[word.end() :] if word else f"${{{given}}}"
            elif quoted and (text[i] == "'" or text.startswith("$'", i)):
                # the pair hides a `}`, and a substitution inside it runs all the same
                start, close = self.apostrophes(i)
                # with a `}` and a double quote in the pair, sh may take each quote for a letter, and run
                # what is between
                brace = text.find("}", start, close)
                if brace >= 0 and text.find('"', brace, close) >= 0:
                    raise _Unfollowed
                content.add(with_spans(text, self.expansions(start, close, scope, owner), start, close))
                i = close + 1
            elif quoted and text[i] == "$":
                i = self.dollar(i, content, scope, owner, quoted=True)
            elif quoted and text[i] == "`":
                i = self.backticks(i, content, owner, quoted=True)
            else:
                after = None if quoted and text[i] in "<>" else self.piece(i, content, scope, owner)
                if after is None:
                    content.add(text[i])
                i = after or i + 1
        raise _Unfollowed

    def apostrophes(self, i: int) -> tuple[int, int]:
        """Where the text between the single quotes at i starts and ends. After a `$` an escaped quote does
        not end it."""
        pair = SINGLE_QUOTED.match(self.plain, i) if self.text[i] == "'" else ANSI_QUOTED.match(self.plain, i + 1)
        if not pair:
            raise _Unfollowed
        return pair.span(1)

    def brackets(self, i: int, scope: "_Scope", owner: Command, quoted: bool) -> int:
        """The offset after the `]` of the `$[` whose content starts at i. Quotes hide a bracket, and no
        substitution. A shell that does not know the form ends a command at an operator there, and between
        double quotes it takes the next one for the end of the string: such a text is not followed."""
        text, opened, unused = self.text, 1, _Parts()
        begun, spans = i, []
        self.deeper()
        while i < self.end:
            run = BRACKET_RUN.match(text, i)
            if run:
                i = run.end()
            elif text[i] in "[]":
                opened += 1 if text[i] == "[" else -1
                i += 1
                if not opened:
                    self.level -= 1
                    rest = with_spans(text, spans, begun, i - 1)
                    if not quoted and any(end in rest for end in ";&|\n"):
                        owner.nested += flat_commands(rest)
                    return i
            elif text[i] == "\\":
                i += 2
            elif text[i] == '"':
                if quoted and not self.is_body:
                    raise _Unfollowed
                i = self.double_quotes(i + 1, unused, scope, owner)
            elif text[i] == "'" or text.startswith("$'", i):
                start, close = self.apostrophes(i)
                if quoted and not self.is_body and text.find('"', start, close) >= 0:
                    raise _Unfollowed
                self.expansions(start, close, scope, owner)
                i = close + 1
            else:
                at = i
                i = (
                    self.dollar(i, unused, scope, owner, quoted=True) if text[i] == "$"
                    else self.backticks(i, unused, owner, quoted=True)
                )
                spans.append((at, i, FLAT_PART))
        raise _Unfollowed

    def pattern_group(self, i: int, scope: "_Scope", owner: Command) -> tuple[int, list[str]]:
        """The offset after the `)` of an extended pattern such as `!(a|b)`, whose content starts at i, and
        its alternatives, with those of a pattern inside it."""
        self.deeper()
        content, alternatives = _Parts(), []
        while i < self.end:
            run = PLAIN_RUN.match(self.text, i)
            if run:
                content.add(run[0])
                i = run.end()
            elif self.text[i] in "|)":
                forms = ["".join(content.given), "".join(content.without_optional())]
                if tail := content.tail():
                    forms.append(tail)
                alternatives += [form.replace(SPLIT, " ") for form in dict.fromkeys(forms)]
                content = _Parts()
                i += 1
                if self.text[i - 1] == ")":
                    self.level -= 1
                    return i, alternatives
            elif self.text[i] == "(":
                letter = self.text[i - 1] if self.text[i - 1] in EXTENDED_PATTERN else ""
                begun = i
                i, inner = self.pattern_group(i + 1, scope, owner)
                content.add_pattern(self.text[begun:i], letter, inner)
                alternatives += inner if letter != "!" else []
            else:
                after = self.piece(i, content, scope, owner)
                if after is None:
                    content.add(self.text[i])
                i = after or i + 1
        raise _Unfollowed

    def expansions(self, i: int, stop: int, scope: "_Scope", owner: Command) -> list[tuple[int, int, str]]:
        """Read the substitutions between i and stop, where quotes and `#` stop none of them, and return
        where they stand, for with_spans. One that goes on after stop is not followed: what is there would
        be read twice, and so once more for each one around it."""
        read, unused = [], _Parts()
        while found := EXPANSION.search(self.text, i, stop):
            at = found.start()
            if found[0] == "\\":
                i = at + 2
            elif found[0] == "$":
                i = self.dollar(at, unused, scope, owner, quoted=True)
            else:
                i = self.backticks(at, unused, owner, quoted=False)
            if found[0] == "\\":
                continue
            if i > stop:
                raise _Unfollowed
            read.append((at, i, UNKNOWN_PART))
        return read

    def calculation(self, i: int, stop: int, scope: "_Scope", owner: Command, ends: str = ";\n") -> None:
        """Read what stands between `((` and `))`. A comment or a quote may have misled arithmetic_end:
        where one of ends could end a command, the text is read flat as well. The words of real
        arithmetic name no command that a rule judges."""
        spans = [(start, end, FLAT_PART) for start, end, _ in self.expansions(i, stop, scope, owner)]
        rest = with_spans(self.text, spans, i, stop)
        if any(end in rest for end in ends):
            owner.nested += flat_commands(rest)

    def arithmetic_end(self, i: int) -> int | None:
        """The offset after the `))` when the `((` at i is arithmetic: the `)` that closes the second
        parenthesis is followed by another. None for anything else, such as nested subshells."""
        text = self.text
        if not text.startswith("((", i):
            return None
        close = self.matching(i + 1)
        return close + 2 if close is not None and text.startswith(")", close + 1) else None

    def matching(self, i: int) -> int | None:
        """The offset of the closer of the `(` or `[` at i, outside quotes, or None. Each one met on the
        way is remembered, so that `((((` is not searched once for each."""
        if i not in self.closers:
            # a quote in a comment misleads the search, and may hide the openers after it from the next
            if self.searched > SEARCHES * self.end:
                raise _Unfollowed
            opener = self.text[i]
            closer = BRACKETS[opener]
            opened: list[int] = []
            at = i
            while at < self.end:
                piece = NESTED_PIECE[opener].match(self.plain, at)
                if piece[0] == opener:
                    opened.append(at)
                    self.closers[at] = None
                elif piece[0] == closer:
                    self.closers[opened.pop()] = at
                    if not opened:
                        break
                at = piece.end()
            self.searched += at - i
        return self.closers[i]

    # ---- what the walk leaves to do, once every pipeline is known
    def read(
        self, text: str, out: list[Command], depth: int, known: dict[int, tuple[int, str]] | None = None
    ) -> None:
        """Read a script inside this text and add its commands to out."""
        inner = _read(text, depth, self.level + 1, self.spent, known or {})
        out += inner.commands
        self.reread += inner.reread
        self.whole += inner.whole
        words_given = with_words_given(text, known) if known else None
        if words_given:
            # the shell around it gives the word of `${NAME:-word}` before the script is read, and an
            # operator in that word ends a command of the script
            again = _read(words_given[0], depth, self.level + 1, self.spent, words_given[1])
            listed = _Listed()
            listed.unseen(inner.commands + inner.reread)
            out += listed.unseen(again.commands)
            self.reread += listed.unseen(again.reread)
            self.whole += again.whole

    def finish(self, commands: list[Command], out: list[Command]) -> None:
        """Add each command to out, then the scripts it runs, then its substitutions."""
        for command in commands:
            if command.finished:
                out.append(command)
                # the text around it tells only now that its output is a script
                if command.yields and not command.fed and self.depth < SCRIPT_DEPTH:
                    for doc in command.docs:
                        self.heredoc_script(command, doc, out)
                continue
            command.finished = True
            self.prepare(command)
            self.mark_yielding(command)
            scripts: list[Command] = []
            for doc in command.docs:
                self.heredoc(command, doc, scripts)
            if command.words or command.body:
                out.append(command)
            out += command.scripts
            out += scripts
            self.finish(command.nested, out)

    def prepare(self, command: Command) -> None:
        """Find where the command begins and read the script of its `bash -c` or `eval`, once."""
        if command.scripts is not None:
            return
        command.scripts = []
        if not command.header:
            command.start = wrapper_end(command.words)
            self.inner_script(command.words[command.start :], command.scripts)

    def inner_script(self, toks: list[str], out: list[Command]) -> None:
        """Read the script of `bash -c` or of `eval`."""
        head = Path(toks[0]).name if toks else ""
        if self.depth >= SCRIPT_DEPTH:
            return
        if head in SHELLS:
            found, place = shell_options(toks)
            if found and place is not None:
                script = toks[place]
                self.read(script_form(script), out, self.depth + 1, spans_read(script))
        elif head == "eval":
            args = own_arguments(toks)
            if args[:1] == ["--"]:
                args = args[1:]
            known, at = {}, 0
            for arg in args:
                known |= spans_read(arg, at)
                at += len(script_form(arg)) + 1
            self.read(" ".join(script_form(a) for a in args), out, self.depth + 1, known)

    # ---- where a script comes from, when no word holds it
    def takes_script(self, command: Command) -> bool:
        """True when the input of the command runs as a script: a shell that no option gives one, also
        behind the words of another command, in a `>( )`, in the compound that the command ends, or in
        the script that the command gives to a shell or to eval."""
        if command.takes is None:
            command.takes = False
            self.prepare(command)
            command.takes = not command.header and (
                starts_shell(command)
                or any(self.hands_on(c, self.takes_script) for c in command.within)
                or any(self.hands_on(c, self.takes_script) for c in command.outputs)
                or any(self.hands_on(c, self.takes_script) or runs_unknown(c) for c in self.option_script(command))
            )
        return command.takes

    def option_script(self, command: Command) -> list[Command]:
        """The commands of the script that an option gives to the shell of the command. inner_script reads
        only that of a shell which is the command itself, by a name in SHELLS, and those are judged. What
        is read here only tells whether they run the input."""
        if command.scripts or self.depth >= SCRIPT_DEPTH:
            return command.scripts or []
        words, shell = command.words, shell_place(command.words, command.start)
        found, place = shell_options(words[shell:]) if shell is not None else (False, None)
        if not found or place is None:
            return []
        script = words[shell + place]
        read = _read(script_form(script), self.depth + 1, self.level + 1, self.spent, spans_read(script))
        self.asked.append(read.commands)
        return read.commands

    def hands_on(self, command: Command, runs: Callable[[Command], bool]) -> bool:
        """True when runs holds for a command of a compound or of a pipe, or for one in a substitution of
        it: that one reads the same input, unless it has another."""
        key = (id(command), runs)
        if key not in self.handed:
            self.handed[key] = runs(command) or any(
                self.hands_on(c, runs) for c in command.nested if not (c.docs or other_input(c.words, inherited=True))
            )
        return self.handed[key]

    def runs_input(self, stage: Command) -> bool:
        """True for a command that reads a pipe and runs what it reads."""
        return self.hands_on(stage, self.runs_pipe)

    def runs_pipe(self, stage: Command) -> bool:
        """The same as takes_script for a command that reads a pipe, which `source /dev/stdin` runs too."""
        return self.takes_script(stage) or (not stage.header and sources_input(stage.words[stage.start :]))

    def input_runs(self, command: Command) -> bool:
        """True for an `exec` that only redirects, in a text where some command runs its input: that input
        may be the one which the `exec` opens."""
        if command.opens is None:
            command.opens = only_redirects(command)
        if not command.opens:
            return False
        if self.runs is None:
            self.runs = False
            commands = list(self.listed)
            while commands and not self.runs:
                one = commands.pop()
                self.runs = self.runs_input(one)
                commands += one.nested
        return self.runs

    def mark_yielding(self, command: Command) -> None:
        """Mark the commands in the substitutions of this one whose output runs as a script: they stand
        where a shell, `eval`, `source` or `.` takes its script from, in a word or in the file that is
        its input."""
        if not command.nested or command.header:
            return
        places: set[int] = set()
        yields = command.yields or self.downstream(command, self.runs_input) is not None
        if not yields:
            words, start = command.words, command.start
            toks = words[start:]
            shell = shell_place(words, start)
            if shell is not None:
                places.add(shell + (shell_options(words[shell:])[1] or 0))
                places.update(k for k in range(shell + 1, len(words)) if words[k - 1] in STARTUP_OPTIONS)
            if toks:
                places.update(k for k in range(start) if STARTUP_ASSIGNMENT.match(words[k]))
            if toks[:1] == ["eval"]:
                places.update(start + k for k in own_places(toks))
            elif toks and toks[0] in SOURCES:
                places.update(start + k for k in own_places(toks)[:1])
            if self.takes_script(command) or sources_input(toks) or self.input_runs(command):
                places.update(k for k in range(1, len(words)) if words[k - 1] in ("<", "<<<"))
        for inner in command.nested:
            inner.yields = inner.yields or yields or inner.place in places

    def heredoc(self, command: Command, doc: _Heredoc, scripts: list[Command]) -> None:
        """Classify a heredoc body once: text that nothing runs, a script, or data for a program."""
        body = doc.body
        expands = not doc.quoted and ("$" in body or "`" in body)
        argument = False
        pipeline = self.classify(command)
        if pipeline.targets is not None:
            self.bodies.append((pipeline.targets, body))
            # the first of its readers takes the body; the ones after it read what that one writes
            first = bisect.bisect_left(pipeline.readers, command.stage, key=lambda reader: reader.stage)
            for reader in pipeline.readers[first : first + 1]:
                # an expanding body stays among the words of the command it is attached to
                if not expands or reader is not command:
                    reader.message += body
            if not expands:
                return
        else:
            if pipeline.written:  # inside a compound the words are judged, and what goes to a file as well
                self.bodies.append((pipeline.written, body))
            use = self.argument_use(command)
            if use in ("other", "argument") and self.outer:
                self.values.append(body.rstrip("\n"))
            if use in ("message", "argument") and not expands:
                return
            argument = use is not None
            sender = self.downstream(command, _sends)
            if sender:
                sender.message += body
        fed = (
            command.yields or self.takes_script(command) or self.downstream(command, self.runs_input) is not None
            or self.input_runs(command)
        )
        known: dict[int, tuple[int, str]] = {}
        if fed and self.depth < SCRIPT_DEPTH:
            self.heredoc_script(command, doc, scripts)
            if command.keeps is None:
                head = command.words[command.start : command.start + 1]
                command.keeps = command.opens or (
                    bool(head) and not (command.within or names_shell(head[0]) or Path(head[0]).name in TEXT_SINKS)
                )
            if not command.keeps:
                return
        elif not doc.quoted:
            body, known = self.expanded_body(command, doc)
        # the words of a substitution are those of its commands
        body = with_spans(
            body,
            [(start, end, UNKNOWN_PART) for start, (end, _) in known.items() if body.startswith(("$(", "`"), start)],
        )
        # as an argument the body is one word, unless a double quote in it ends that word
        command.body += data_words(f'"{body}"' if argument else body)

    def heredoc_script(self, command: Command, doc: _Heredoc, scripts: list[Command]) -> None:
        """Read the body of a heredoc as a script."""
        command.fed = True
        body, known = (doc.body, {}) if doc.quoted else self.expanded_body(command, doc)
        self.read(body, scripts, self.depth + 1, known)

    def expanded_body(self, command: Command, doc: _Heredoc) -> tuple[str, dict[int, tuple[int, str]]]:
        """What the shell gives a program of an unquoted body: its substitutions run, and are left as
        written, and its backslashes are dropped. With where those stand. Made once: a body that is read
        as data, and then as a script, would be read twice for each heredoc around it."""
        if doc.expanded is None:
            expands = "$" in doc.body or "`" in doc.body
            doc.expanded = unescaped_body(doc.body, self.body_expansions(doc.body, command) if expands else [])
        return doc.expanded

    def downstream(self, command: Command, wanted: Callable[[Command], bool]) -> Command | None:
        """The first command that the output of this one reaches through pipes and for which wanted holds.
        A command with a heredoc of its own reads that instead. The answer is remembered for each one met
        on the way, so that a long pipeline is not walked once for each body."""
        met: list[tuple[int, Callable[[Command], bool]]] = []
        found = None
        while target := command.pipe_to or command.into:
            key = (id(target), wanted)
            if key in self.reached:
                found = self.reached[key]
                break
            stages = [command.pipe_to] if command.pipe_to else command.into
            if command.pipe_to and command.pipe_to.docs:
                break
            met.append(key)
            found = next((c for c in stages if not c.docs and wanted(c)), None)
            if found:
                break
            command = stages[-1]  # each command of a compound writes to what follows the compound
        self.reached.update(dict.fromkeys(met, found))
        return found

    def classify(self, command: Command) -> _Pipeline:
        """The pipeline of the command, with the files it writes when each of its stages shows its input,
        writes it or takes it as a message. A body it reads is text at the top level only."""
        pipeline = command.pipeline
        if pipeline.known:
            return pipeline
        pipeline.known = True
        if not (command.direct and pipeline.plain):
            return pipeline
        targets, readers = [], []
        for stage in pipeline.stages:
            words = own_words(stage.words)
            if not words or stage.loose:
                return pipeline
            if Path(words[0]).name not in TEXT_SINKS:
                if not _stdin_message(stage.words[: wrapper_end(stage.words)], words):
                    return pipeline
                readers.append(stage)
            targets += [path_form(words[k + 1]) for k in range(len(words) - 1) if words[k] in REDIRECTS]
            if Path(words[0]).name == "tee":
                targets += [
                    path_form(w) for k, w in enumerate(words[1:], 1)
                    if not w.startswith("-") and w not in REDIRECTS and words[k - 1] not in REDIRECTS
                ]
        pipeline.written = targets
        if command.top:
            pipeline.targets, pipeline.readers = targets, readers
        return pipeline

    def argument_use(self, command: Command) -> str | None:
        """How the outer command uses the `"$(cat <<EOF ...)"` that command, its `cat`, is in.

        "message" when it is the value of a git or gh message option (`-m`, `--body`), "argument" for
        any other argument after the subcommand of such a command (`-F` names a file), "other" when
        the outer command is something else or not at the top level, or the substitution comes before
        the subcommand, where it may run (`git -c core.editor=...`), None when command is not in that
        form.
        """
        if command.holder is None or command.words != ["cat"] or not _alone(command):
            return None
        holder, outer = command.holder, command.holder.command
        if not outer.top:
            return "other"
        first = self.message_place(outer)
        if first is None:
            return "other"
        prev = outer.words[holder.index - 1] if holder.index > first else ""
        message = _message_option(holder.prefix(), prev, Path(outer.words[outer.start]).name == "git")
        return "message" if message else "argument"

    def message_place(self, outer: Command) -> int | None:
        """Where the arguments begin of a git or gh command that takes message text, or None when it is
        none or something in front of them may run a substitution. Found once for all its words."""
        if id(outer) not in self.messages:
            args = _message_args(outer.words[outer.start :])
            first = None if args is None or outer.loose or not _alone(outer) else len(outer.words) - len(args)
            if first is not None and outer.substituted and outer.substituted[0] < first:
                first = None
            self.messages[id(outer)] = first
        return self.messages[id(outer)]

    def body_expansions(self, body: str, command: Command) -> list[tuple[int, int, str]]:
        """The shell expands an unquoted body before the program reads it: its substitutions run.
        Return where they stand in the body, and what each gives."""
        inner = _Reader(body, self.depth, self.level, self.spent, {})
        inner.is_body = True
        read: list[tuple[int, int, str]] = []
        holder = Command(header=True)
        scope = _Scope(inner, None, blocked=False)
        i = 0
        try:
            while found := EXPANSION.search(body, i):
                i = found.start()
                if found[0] == "\\":
                    i += 2
                    continue
                inner.cut, start, parts = _Cut(i), i, _Parts()
                if found[0] == "$":
                    i = inner.dollar(i, parts, scope, holder, quoted=True)
                else:
                    i = inner.backticks(i, parts, holder, quoted=False)
                if parts.read:
                    read.append((start, i, parts.read[0][2]))
        except _Unfollowed:
            holder.nested += flat_commands(body[inner.cut.at :])
        inner.finish(holder.nested, command.nested)
        self.reread += inner.reread
        self.whole += inner.whole
        return read


class _Scope:
    """The commands of one script: a whole text, or a substitution up to its closer."""

    def __init__(self, reader: _Reader, closer: str | None, blocked: bool, holder: _Holder | None = None) -> None:
        self.reader = reader
        self.text = reader.text
        self.closer = closer
        self.blocked = blocked  # a heredoc written before this script still waits for its body
        self.holder = holder
        self.commands: list[Command] = []
        self.stack: list[_Compound] = []
        self.open_parens = 0
        self.pending: list[_Heredoc] = []
        self.ended: int | None = None  # the first command of the compound just closed
        self.feeds: tuple[int, int] | None = None  # the commands whose output goes to the next one
        self.begin(0)

    def begin(self, i: int, op: str = "") -> None:
        """Start a command at i."""
        around = self.stack[-1].piped if self.stack else False
        self.cur = Command(op=op, piped=op == "|" or around)
        self.may_start = True  # a reserved word counts here
        self.closed = False  # after the end of a compound: only redirections belong to it
        self.timed = False  # only `time` and its options are written so far
        self.operand = False  # the next word belongs to a redirection
        self.first = False  # the only word so far may be the name of a function
        self.marked = False
        self.assigning = True  # every word so far is an assignment
        self.stage = len(self.commands)
        if op not in PIPES:
            self.pipeline, self.feeds = _Pipeline(), None
        if self.closer is None and not self.open_parens:
            self.reader.cut = _Cut(i, len(self.commands), op, self.cur.piped, self.pipeline, self.feeds)

    def finish_command(self) -> None:
        cur = self.cur
        if not (cur.words or cur.docs or cur.nested):
            return
        if self.marked:
            settle_marks(cur.words)
        cur.direct = self.reader.outer and self.closer is None
        cur.top = cur.direct and not self.stack
        cur.pipeline = self.pipeline
        cur.stage = len(self.pipeline.stages)
        cur.holder = None if self.stack else self.holder
        self.pipeline.stages.append(cur)
        self.commands.append(cur)
        if self.feeds and not self.closed:
            for command in self.commands[slice(*self.feeds)]:
                command.pipe_to = command.pipe_to or cur
            self.feeds = None
        self.cur = Command()

    def busy_line(self) -> bool:
        return self.blocked or bool(self.pending)

    def give_up(self) -> NoReturn:
        """A heredoc that cannot be read: the flat reading takes the command that holds it too."""
        if self.closer is None and self.pending:
            self.reader.cut = self.pending[0].cut
        raise _Unfollowed

    def run(self, i: int) -> int:
        """Read commands from i up to the closer, and return the offset after it."""
        text, end = self.text, self.reader.end
        self.begin(i)
        while True:
            i = BLANKS.match(text, i).end()
            if i >= end:
                if self.closer or self.open_parens or self.pending or any(c.kind == "case" for c in self.stack):
                    self.give_up()
                self.finish_command()
                return end
            ch = text[i]
            if ch == "#":
                i = self.comment(i)
            elif ch == "\n":
                i = self.newline(i)
            elif ch == "(":
                i = self.open_paren(i)
            elif ch == ")":
                if not self.leave("("):
                    if self.closer != ")" or self.pending:
                        self.give_up()
                    self.finish_command()
                    return i + 1
                i += 1
            elif self.reader.at_word(i):
                if ch == "}" and self.closer == "}" and not self.stack and (self.may_start or self.closed):
                    if self.pending:
                        self.give_up()
                    self.finish_command()
                    return i + 1
                i = self.word(i)
            elif ch in "<>" or text.startswith("&>", i):
                i = self.redirection(i)
            else:
                i = self.operator(i)

    # ---- the ends of a command
    def comment(self, i: int) -> int:
        close = self.reader.plain.find("\n", i)
        close = self.reader.end if close < 0 else close
        self.reader.comments.append((i, close))
        return close

    def newline(self, i: int) -> int:
        cur = self.cur
        empty = not (self.closed or cur.words or cur.docs or cur.nested)
        goes_on = empty and cur.op in CONTINUING
        op = cur.op if empty else ";"
        if not goes_on:
            self.finish_command()
        if self.pending:
            i = self.read_bodies(i)
        elif self.blocked:
            self.give_up()
        else:
            i += 1
        if not goes_on:
            self.begin(i, op)
        return i

    def operator(self, i: int) -> int:
        found = CONTROL_OPERATOR.match(self.text, i)
        op = found[0]
        self.finish_command()
        if op in (";;", ";&", ";;&"):
            if self.pop_to(("case",)):
                return self.patterns(found.end())
            op = ";"
        self.feeds = (self.stage, len(self.commands)) if op in PIPES else None
        self.begin(found.end(), op)
        return found.end()

    # ---- compounds
    def enter(self, kind: str, i: int) -> None:
        """Open a compound command: its commands read the pipe that it reads."""
        self.reader.deeper()
        self.pipeline.plain = False
        self.stack.append(_Compound(kind, self.stage, self.cur.piped, self.pipeline, self.feeds))
        self.feeds = None
        self.open_parens += kind == "("
        self.begin(i)

    def pop_to(self, kinds: tuple[str, ...]) -> bool:
        """Drop what is open inside the innermost compound of one of kinds, in the same parentheses."""
        for at in range(len(self.stack) - 1, -1, -1):
            if self.stack[at].kind in kinds:
                self.reader.level -= len(self.stack) - at - 1
                del self.stack[at + 1 :]
                return True
            if self.stack[at].kind == "(":
                return False
        return False

    def leave(self, *kinds: str) -> bool:
        """Close the innermost compound of one of kinds, if any. What follows is its redirections."""
        if not self.pop_to(kinds):
            return False
        self.finish_command()
        done = self.stack.pop()
        self.reader.level -= 1
        self.open_parens -= done.kind == "("
        self.pipeline = done.pipeline
        self.feeds = None
        if done.feeds:
            inside = self.commands[done.start :]
            for command in self.commands[slice(*done.feeds)]:
                command.into = command.into or inside
        self.close()
        self.stage = done.start
        self.ended = done.start
        return True

    def close(self) -> None:
        self.pipeline.plain = False
        self.cur = Command()
        self.ended = None
        self.closed = True
        self.may_start = self.timed = self.first = self.marked = self.assigning = False

    def open_paren(self, i: int) -> int:
        empty = EMPTY_PARENS.match(self.text, i)
        if empty and self.first and len(self.cur.words) == 1:
            return self.function_body(empty.end())
        if self.closed or self.operand or (self.cur.words and not self.timed):
            # after a word this is no shell syntax; what is inside is still judged as commands
            self.finish_command()
            self.begin(i)
        after = self.reader.arithmetic_end(i)
        if after is not None:
            return self.arithmetic(i, after)
        self.enter("(", i + 1)
        return i + 1

    def arithmetic(self, i: int, after: int, loop: bool = False) -> int:
        """`(( ))` holds no word, but a substitution in it runs. loop is True after `for`."""
        header = Command(header=True)
        self.reader.deeper()
        read = self.reader.expansions if loop else self.reader.calculation
        read(i + 2, after - 2, self, header)
        self.reader.level -= 1
        self.close_header(header)
        return after

    def add_header(self, header: Command) -> None:
        if header.words or header.nested:
            self.commands.append(header)

    def close_header(self, header: Command) -> None:
        """The end of `[[ ]]` or `(( ))`: a substitution in it reads the input that a redirection gives it."""
        self.add_header(header)
        self.close()
        self.ended = len(self.commands) - 1 if header.nested else None

    def function_body(self, i: int) -> int:
        """After the name of a function: its body is judged where it is written, and reads no pipe."""
        i = self.skip_lines(i)
        self.cur = Command()
        self.begin(i)
        self.cur.piped = False
        self.pipeline.plain = False
        return i

    def skip_lines(self, i: int) -> int:
        """The offset of the next word, past blank lines and comments."""
        while True:
            i = BLANKS.match(self.text, i).end()
            if self.text.startswith("#", i):
                i = self.comment(i)
            elif self.text.startswith("\n", i):
                if self.blocked:
                    self.give_up()
                i = self.read_bodies(i) if self.pending else i + 1
            else:
                return i

    def reserved(self, word: str, i: int) -> int:
        """A reserved word that ends at i, where a command may start."""
        text, reader = self.text, self.reader
        if word == "time":
            options = TIME_OPTIONS.match(text, i)
            self.cur.words += [word, *options[0].split()]
            self.timed = True
            return options.end()
        if self.timed:
            self.cur.words.clear()
            self.timed = False
        around = self.stack[-1].kind if self.stack else ""
        if word in ("then", "elif", "else", "do"):
            if word == "do" and around == "for":
                self.stack[-1].kind = "loop"
            self.begin(i)
        elif word == "{" and around == "for":
            self.stack[-1].kind = "{"
            self.begin(i)
        elif word in ("if", "{", "while", "until"):
            self.enter("loop" if word in ("while", "until") else word, i)
        elif word in ("fi", "done", "esac", "}"):
            opened = {"fi": ("if",), "done": ("loop", "for"), "esac": ("case",), "}": ("{",)}[word]
            if not self.leave(*opened):
                self.close()
        elif word in ("for", "select"):
            return self.loop_header(i)
        elif word == "case":
            return self.case_header(i)
        elif word == "[[":
            return self.test(i)
        elif word == "function":
            _, i, _ = reader.word(BLANKS.match(text, i).end(), self, self.cur)
            i = BLANKS.match(text, i).end()
            empty = EMPTY_PARENS.match(text, i)
            return self.function_body(empty.end() if empty else i)
        else:  # `!` and coproc: the next word is in command position
            self.pipeline.plain = False
            if word == "coproc":
                name = COPROC_NAME.match(text, i)
                return name.end() if name else i
        return i

    def loop_header(self, i: int) -> int:
        text, reader = self.text, self.reader
        self.enter("for", i)
        i = BLANKS.match(text, i).end()
        if text.startswith("((", i):
            after = reader.arithmetic_end(i)
            if after is None:
                raise _Unfollowed
            self.arithmetic(i, after, loop=True)
            self.begin(after)
            return after
        header = Command(header=True)
        if reader.at_word(i):
            _, i, _ = reader.word(i, self, header)
        if IN_WORD.match(text, i):
            i = BLANKS.match(text, self.skip_lines(i) + len("in")).end()
            while reader.at_word(i) and text[i] != "#":
                word, i, _ = reader.word(i, self, header)
                header.words.append(word)
                i = BLANKS.match(text, i).end()
        self.add_header(header)
        self.begin(i)
        return i

    def case_header(self, i: int) -> int:
        header = Command(header=True)
        self.enter("case", i)
        i = BLANKS.match(self.text, i).end()
        if not self.reader.at_word(i):
            raise _Unfollowed
        word, i, _ = self.reader.word(i, self, header)
        header.words.append(word)
        self.add_header(header)
        if not IN_WORD.match(self.text, i):
            raise _Unfollowed
        return self.patterns(self.skip_lines(i) + len("in"))

    def patterns(self, i: int) -> int:
        """Read the patterns of a clause of `case` up to their `)`, which closes nothing."""
        i = self.skip_lines(i)
        self.cur = Command()
        if ESAC_WORD.match(self.text, i):
            self.leave("case")
            return i + len("esac")
        if self.text.startswith("(", i):
            i += 1
        header = Command(header=True)
        while True:
            i = BLANKS.match(self.text, i).end()
            if self.text.startswith(")", i):
                break
            if self.text.startswith("|", i):
                i += 1
            elif self.reader.at_word(i):
                word, i, _ = self.reader.word(i, self, header)
                header.words.append(word)
            else:
                raise _Unfollowed
        self.add_header(header)
        self.begin(i + 1)
        return i + 1

    def test(self, i: int) -> int:
        """`[[ ]]` ends at the word `]]`, whatever its parentheses: a pattern may hold one."""
        header = Command(header=True)
        while True:
            i = self.skip_lines(i)
            if self.reader.at_word(i):
                word, i, bare = self.reader.word(i, self, header)
                if bare and word == "]]":
                    break
                header.words.append(word)
                if bare and word == "=~":
                    i = self.regex(self.skip_lines(i), header)
            elif self.text.startswith(("(", ")", "<", ">", "|", "&&"), i):
                i += 2 if self.text.startswith("&&", i) else 1
            else:  # the end of the text, or an operator that no test holds
                raise _Unfollowed
        self.close_header(header)
        return i

    def regex(self, i: int, header: Command) -> int:
        """Read the operand of `=~` at i. In its groups blanks and operators are text, a `|` ends no word,
        and a `#` after either starts no comment. The header takes the words between them."""
        reader, parts, opened, begun = self.reader, _Parts(), 0, i
        while i < reader.end:
            run = PLAIN_RUN.match(self.text, i)
            if run:
                parts.add(run[0])
                i = run.end()
            elif self.text.startswith("\\\n", i):
                i += 2
            elif not reader.at_word(i):
                if not opened and self.text[i] not in "(|":
                    break
                opened += {"(": 1, ")": -1}.get(self.text[i], 0)
                header.words.append(parts.word())
                parts = _Parts()
                i += 1
            else:
                i = reader.piece(i, parts, self, header)
        if opened or self.text[begun:i] in ("", "]]"):
            raise _Unfollowed
        header.words.append(parts.word())
        header.words = [word for word in header.words if word]
        return i

    def array(self, i: int) -> int:
        """The items of `NAME=( )`, after the parenthesis. The command goes on after them."""
        header = Command(header=True, items=True)
        while True:
            i = self.skip_lines(i)
            if self.text.startswith(")", i):
                break
            if not self.reader.at_word(i):
                raise _Unfollowed
            word, i, _ = self.reader.word(i, self, header)
            header.words.append(word)
        i += 1
        self.cur.loose = self.cur.loose or header.loose
        if header.words or header.nested:
            self.cur.nested.append(header)
        if self.reader.at_word(i):
            glued, i, _ = self.reader.word(i, self, self.cur)
            self.cur.words[-1] += glued
        return i

    # ---- the words of a command
    def word(self, i: int) -> int:
        text, reader = self.text, self.reader
        descriptor = DESCRIPTOR.match(text, i)
        if descriptor and (i == 0 or text[i - 1] in " \t\n"):
            word = Word(descriptor[0])
            word.redirect = "fd"
            self.cur.words.append(word)
            self.marked = True
            self.operand = self.may_start = False
            return i + 1
        if self.operand:
            word, i, _ = reader.word(i, self, self.cur)
            self.cur.words.append(word)
            self.operand = False
            return i
        if self.closed:
            self.finish_command()
            self.begin(i)
        assigned, begun = self.subscripted(i) if self.assigning else None, i
        if assigned:
            word, i, bare = text[i:assigned], assigned, True
            if reader.at_word(i):
                value, i, _ = reader.word(i, self, self.cur)
                word += value
        else:
            word, i, bare = reader.word(i, self, self.cur, extended=not self.may_start)
        if self.may_start and bare and word in RESERVED:
            return self.reserved(word, i)
        self.cur.words.append(word)
        self.first = self.may_start and bare
        self.may_start = self.timed = False
        # a quote in the name or in front of the `=` makes the word a command name
        self.assigning = self.assigning and (
            assigned is not None or SHELL_ASSIGNMENT.match(text[begun:i].replace("\\\n", "")) is not None
        )
        if text.startswith("(", i) and SHELL_ASSIGNMENT.fullmatch(word):
            self.first = False
            return self.array(i + 1)
        return i

    def subscripted(self, i: int) -> int | None:
        """The offset after the `=` when an assignment to an array element, `NAME[expr]=`, starts at i."""
        name = SUBSCRIPTED.match(self.text, i)
        close = self.reader.matching(name.end()) if name else None
        found = SUBSCRIPT_END.match(self.text, close) if close is not None else None
        if not found:
            return None
        # a shell without arrays ends a command at an operator there
        self.reader.calculation(name.end() + 1, close, self, self.cur, ends=";&|\n")
        return found.end()

    def redirection(self, i: int) -> int:
        found = IO_TOKEN.match(self.text, i)
        self.may_start = self.timed = self.first = False
        if self.closed and self.ended is not None and not self.cur.within:
            self.cur.within = self.commands[self.ended :]
        if found[0] in ("<<", "<<-"):
            return self.heredoc(found.end(), strip=found[0] == "<<-")
        word = Word(found[0])
        word.redirect = "op"
        self.cur.words.append(word)
        self.marked = self.operand = True
        return found.end()

    # ---- heredocs
    def heredoc(self, i: int, strip: bool) -> int:
        """Read the delimiter: quotes are removed from it and nothing is expanded."""
        text = self.text
        i = BLANKS.match(text, i).end()
        parts, quoted = _Parts(), False
        while i < self.reader.end:
            run = PLAIN_RUN.match(text, i)
            if run:
                parts.add(run[0])
                i = run.end()
            elif text.startswith("\\\n", i):
                i += 2
            elif text[i] in "'\"\\":
                quoted = True
                i = self.reader.piece(i, parts, self, self.cur)
            elif text.startswith("$$", i):
                parts.add("$$")
                i += 2
            elif text[i] == "$" and text[i + 1 : i + 2] not in ("(", "{", "[", "'", '"'):
                parts.add("$")
                i += 1
            elif text[i] in "$`":
                raise _Unfollowed
            else:
                break
        delimiter = "".join(parts.script)
        if "\n" in delimiter or not (delimiter or quoted):
            raise _Unfollowed
        doc = _Heredoc(delimiter, quoted, strip, self.reader.cut)
        self.cur.docs.append(doc)
        self.pending.append(doc)
        return i

    def read_bodies(self, i: int) -> int:
        """Read the bodies that wait for the newline at i, and return where the commands go on."""
        text, plain, end = self.text, self.reader.plain, self.reader.end
        for n, doc in enumerate(self.pending, 1):
            at = i + 1
            held = ""  # lines that a backslash joins to the next one
            first = at  # where the joined line starts
            body: list[str] = []
            while True:
                if at > end:
                    self.give_up()
                close = plain.find("\n", at)
                close = end if close < 0 else close
                line = plain[at:close]
                if not doc.quoted and (len(line) - len(line.rstrip("\\"))) % 2 and close < end:
                    held += line[:-1]
                    at = close + 1
                    continue
                whole = held + line
                if doc.strip:
                    whole = whole.lstrip("\t")
                if whole == doc.delimiter:
                    i = close
                    break
                if self.closer and whole.startswith(doc.delimiter):
                    # `EOF)` ends the body of a heredoc inside `$( )`, and `EOF}` inside `${ }`; of any
                    # other line that starts with the word, bash versions disagree
                    if held or n < len(self.pending) or whole[len(doc.delimiter)] != self.closer:
                        self.give_up()
                    doc.body = "".join(body)
                    self.pending.clear()
                    return at + len(line) - len(whole) + len(doc.delimiter)
                if close == end:
                    self.give_up()
                joined = text[first : close + 1]
                # the program reads the line without the tabs, and so may a heredoc inside the body
                body.append(joined.lstrip("\t") if doc.strip else joined)
                held, at = "", close + 1
                first = at
            doc.body = "".join(body)
        self.pending.clear()
        return min(i + 1, end)


def unescaped_body(body: str, read: list[tuple[int, int, str]]) -> tuple[str, dict[int, tuple[int, str]]]:
    """The text a program reads from an unquoted heredoc body, its substitutions left as written, and
    where these stand in it."""
    out, known, at, length = [], {}, 0, 0
    for start, end, given in [*read, (len(body), len(body), "")]:
        plain = BODY_ESCAPE.sub(lambda m: m[1] or "", body[at:start])
        length += len(plain)
        if end > start:
            known[length] = (length + end - start, given)
        out += [plain, body[start:end]]
        length += end - start
        at = end
    return "".join(out), known


def with_words_given(
    text: str, known: dict[int, tuple[int, str]]
) -> tuple[str, dict[int, tuple[int, str]]] | None:
    """The script with the word of each `${NAME:-word}` in the place of the expansion, and where the other
    substitutions then stand in it. None when no such word holds a blank or an operator: one that is a
    single word starts no command."""
    out, kept, at, length, changed = [], {}, 0, 0, False
    for start in sorted(known):
        end, given = known[start]
        if GIVING_EXPANSION.match(text, start, end):
            other = given.replace(SPLIT, " ")
            changed = changed or any(ch in METACHARACTERS for ch in other.replace(UNKNOWN_PART, ""))
        else:
            other = text[start:end]
            kept[length + start - at] = (length + start - at + len(other), given)
        out += [text[at:start], other]
        length += start - at + len(other)
        at = end
    return ("".join(out) + text[at:], kept) if changed else None


def settle_marks(words: list[str]) -> None:
    """Drop every mark of a command where a word after an operator starts with a dash. The removal
    check skips such a word as an option; here it is a file, or `>&-` with an argument glued to it,
    and neither would be judged."""
    marked = [w for w in words if isinstance(w, Word) and w.redirect]
    if any(
        getattr(before, "redirect", None) == "op"
        and after.startswith("-")
        and not (after == "-" and before in IO_DUPLICATORS)
        for before, after in zip(words, words[1:])
    ):
        for word in marked:
            word.redirect = None


def _alone(command: Command) -> bool:
    return command.pipeline.plain and len(command.pipeline.stages) == 1


def file_names(word: str) -> list[str]:
    """The names of the file that a word leads to: those that a default gives, else its own. A slash
    inside `${NAME##*/}` is no part of the path."""
    return [
        form if form.startswith("${") and form.endswith("}") else form.rsplit("/", 1)[-1]
        for form in getattr(word, "given", ()) or (path_form(word),)
    ]


def names_shell(word: str) -> bool:
    return word in SHELL_VARIABLES or any(SCRIPT_SHELL.fullmatch(name) for name in file_names(word))


def may_name_shell(toks: list[str]) -> bool:
    """True when a variable or a substitution gives the name of the command and its words fit a shell that
    reads a script: `$sh -s`, but not `$KUBECTL apply`, which would run a file of that name."""
    if not any(name.startswith("$") for name in file_names(toks[0])):
        return False
    found, place = shell_options(toks)
    return found or input_is_script(toks, place)


def input_is_script(toks: list[str], place: int | None) -> bool:
    """True for a shell that runs its input, or a substitution in the place of a file. No option gives it
    a script, and the file that it is to run stands at place."""
    return (
        place is None
        or any(SHELL_INPUT_OPTION.fullmatch(word) for word in toks[1:place])
        or toks[place].startswith(PROCESS_SUBSTITUTIONS)
        or toks[place] == "/dev/stdin"
        or DESCRIPTOR_FILE.fullmatch(toks[place]) is not None
    )


def shell_place(words: list[str], start: int) -> int | None:
    """Where the name of the shell stands that the command begun at start may run: it is the command, or
    a word of one that may start another, as in `nice -n 5 bash` or `ssh host bash`, or its name is not
    known. An unknown name is looked for in the place of the command only, which a wrapper may have
    given one value more, as in `nice -n 5 $sh`: any other word that a variable gives may be a file."""
    if start >= len(words) or names_shell(words[start]):
        return start if start < len(words) else None
    if Path(words[start]).name in STARTS_NO_SHELL:
        return None
    place = next((start + k for k in own_places(words[start:]) if names_shell(words[start + k])), None)
    if place is not None:
        return place
    places = [start, start + 1] if start and words[start - 1].startswith("-") else [start]
    return next((k for k in places if k < len(words) and may_name_shell(words[k:])), None)


def starts_shell(command: Command) -> bool:
    """True for a shell that no option gives a script: it reads one from its input. So does `source` or
    `.` when its file is a substitution, which reads the same input, or an open descriptor."""
    words, start = command.words, command.start
    if start >= len(words):
        return any(Path(w).name in ("sudo", "doas") for w in words) and not ROOT_SHELL_OPTIONS.isdisjoint(words)
    shell = shell_place(words, start)
    if shell is not None and not shell_options(words[shell:])[0]:
        return True
    return words[start] in SOURCES and any(
        spans_read(w) or DESCRIPTOR_FILE.fullmatch(w) for w in own_arguments(words[start:])[:1]
    )


def sources_input(toks: list[str]) -> bool:
    return bool(toks) and toks[0] in SOURCES and own_arguments(toks)[:1] == ["/dev/stdin"]


def only_redirects(command: Command) -> bool:
    """True for an `exec` without a command: its redirections stay open for the commands after it."""
    words = command.words
    if command.header or "exec" not in words[: command.start]:
        return False
    return all(LONG_DESCRIPTOR.fullmatch(word) for word in own_arguments(words[words.index("exec") :]))


def reads_pipe(command: Command, toks: list[str]) -> bool:
    """True when a shell in a compound that reads a pipe takes its script from there: no option and no file
    gives it one, and no redirection of its own gives it another input."""
    found, place = shell_options(toks)
    return not (found or command.docs or other_input(toks)) and input_is_script(toks, place)


def other_input(toks: list[str], inherited: bool = False) -> bool:
    """True when a redirection of the command gives it another input than the one around it. inherited
    leaves out a `<( )`, whose commands read the one around it and may pass it on."""
    return any(
        word in ("<", "<>", "<<<") and getattr(word, "redirect", None) and getattr(before, "redirect", None) != "fd"
        and not (after == "/dev/stdin" or DESCRIPTOR_FILE.fullmatch(after) or (inherited and after.startswith("<(")))
        for before, word, after in zip(["", *toks], toks, toks[1:])
    )


def runs_unknown(command: Command) -> bool:
    """True when a variable or a substitution gives the command itself, as in `eval "$line"`."""
    if command.header or command.start >= len(command.words):
        return False
    return command.words[command.start].startswith(("$", "`"))


def echoed_words(commands: list[Command]) -> str | None:
    """The words that a lone `echo` or `printf` prints, with SPLIT between them, else None."""
    toks = own_words(commands[0].words) if len(commands) == 1 else []
    if not toks or command_name(toks) not in ECHOES:
        return None
    return SPLIT.join(path_form(w) for w in own_arguments(toks))


def _sends(command: Command) -> bool:
    """True for a command whose message text a rule judges: a request, a commit or a tag, a gh command
    that publishes. Any other git or gh command, such as `git stripspace`, may only filter what it
    reads, so the text goes on to the next stage."""
    toks = own_words(command.words)
    if command.header or not toks:
        return False
    return command_name(toks) in HTTP_TOOLS or git_parts(toks)[0] in GIT_SCANNED_SUBS or gh_publishes(toks) is not None


def own_places(toks: list[str]) -> list[int]:
    """Where the arguments of a command stand, without the redirections the scanner marked."""
    return [
        k for k in range(1, len(toks))
        if not getattr(toks[k], "redirect", None) and getattr(toks[k - 1], "redirect", None) != "op"
    ]


def own_arguments(toks: list[str]) -> list[str]:
    return [toks[k] for k in own_places(toks)]


def shell_options(toks: list[str]) -> tuple[bool, int | None]:
    """Whether an option of a shell command introduces a script, and where the script stands, which is
    the first word after the options; without such an option, where the file stands that it runs. `-c`
    counts in a cluster such as `-lc` or `-ce`; after the name of a script file only `-c` alone is looked
    for, since the options there are those of the file."""
    found = value = False
    file = None
    places = own_places(toks)
    for n, k in enumerate(places):
        word = toks[k]
        if word == "--" and not found:
            return False, places[n + 1] if file is None and n + 1 < len(places) else file
        if word.startswith(("-", "+")):
            found = found or word == "-c" or (file is None and bool(SHELL_SCRIPT_OPTION.fullmatch(word)))
            value = file is None and bool(SHELL_VALUE_OPTION.fullmatch(word))
        elif value:
            value = False
        elif found:
            return True, k
        elif file is None:
            file = k
    return found, None if found else file


def unquoted(raw: str) -> str:
    """The word that shlex reads from the raw text of one word."""

    def text(piece: re.Match[str]) -> str:
        if piece[3] is None:
            return piece[piece.lastindex]
        # between double quotes a backslash escapes only a double quote or a backslash
        return re.sub(r'\\(["\\])', r"\1", piece[3])

    return QUOTED_PIECE.sub(text, raw)


def paired_spans(text: str) -> list[tuple[int, int]] | None:
    """Where the raw words and operator runs of a text stand, or None when its quotes do not pair."""
    out, at = [], 0
    while at < len(text):
        token = PAIRED_TOKEN.match(text, at)
        if not token:
            return None
        if token[0][0] not in " \t\r\n":
            out.append(token.span())
        at = token.end()
    return out


def paired_tokens(text: str) -> list[str] | None:
    spans = paired_spans(text)
    return None if spans is None else [text[start:end] for start, end in spans]


def data_words(body: str) -> list[str]:
    """The words of a heredoc body that a program reads as data: no line is a command and no character
    an operator. Quotes that pair hold a word together, as in `print("see the .env file")`."""
    tokens = paired_tokens(body)
    if tokens is None:
        tokens = re.split(r"[\s;&|()<>]+", body)
    words = (re.sub(r"""['"\\]""", "", token) for token in tokens if token.strip(";&|()<>"))
    return [word for word in words if word]


def link_pipes(commands: list[Command]) -> list[Command]:
    for before, after in zip(commands, commands[1:]):
        if after.op in PIPES:
            before.pipe_to = after
    return commands


def flat_commands(
    text: str, op: str = "", piped: bool = False, quoted: Sequence[tuple[int, int]] = ()
) -> list[Command]:
    """The commands of a text that the walk cannot follow: each line, operator and backtick starts one,
    quotes and comments mean nothing, and no redirection is marked. What it judges beyond the commands
    of the text is mostly text the shell refuses to run. The script that one of them gives to `eval` or
    `bash -c` is read by _Reader.finish. quoted is where words with quotes stand that another reading
    keeps whole: the path of each is judged there, and its pieces are marked here. A command that begins
    inside of one is judged here only."""
    out: list[Command] = []
    cur = Command(op=op, piped=piped, flat=True)
    begun, spans = 0, iter(quoted)  # where the command begins, and the quoted words from here on
    start, end = next(spans, (len(text), len(text)))
    named = False  # the next word is the name of a function
    timed = False  # `time` stands before it, and may have options
    for found in FLAT_TOKEN.finditer(text):
        token = found[0]
        if token[0] in "\n;|()`" or token in ("&", "&&"):
            if cur.words:
                out.append(cur)
            elif token in "\n(`" and cur.op:
                continue  # an operator at the end of a line, or before a parenthesis, goes on
            op = ";" if token == "\n" else token
            cur, timed, begun = Command(op=op, piped=op == "|", flat=True), False, found.end()
        elif cur.words or not (named or token in FLAT_DROPPED or (timed and token in ("-p", "--"))):
            while end <= found.start():
                start, end = next(spans, (len(text), len(text)))
            cur.words.append(as_quoted(token) if begun <= start <= found.start() else token)
        else:
            named, timed = token == "function", timed or token == "time"
    if cur.words:
        out.append(cur)
    return link_pipes(out)


def shlex_commands(text: str, op: str = "", piped: bool = False) -> list[Command]:
    """The commands of a text as shlex splits it, or as blanks do when its quotes do not pair: a
    newline is a blank, and only an operator that stands alone ends a command."""
    tokens = paired_tokens(text)
    words = text.split() if tokens is None else [unquoted(token) for token in tokens]
    out: list[Command] = []
    cur = Command(op=op, piped=piped, flat=True)
    for word in words:
        if word in OPERATORS:
            if cur.words:
                out.append(cur)
            cur = Command(op=word, piped=word == "|", flat=True)
        else:
            cur.words.append(word)
    if cur.words:
        out.append(cur)
    return link_pipes(out)


def as_quoted(token: str) -> Word:
    word = Word(token)
    word.quoted = True
    return word


def without_quotes(command: Command) -> Command:
    """The flat command with each word whose own quotes pair as shlex reads it. The words of the command
    itself are marked where they differ: the path they name is judged here and not there as well."""
    words = [unquoted(word) if paired_tokens(word) else word for word in command.words]
    for k, (written, word) in enumerate(zip(command.words, words)):
        if written != word:
            command.words[k] = as_quoted(written)
    return Command(op=command.op, piped=command.piped, words=words, flat=True, unquoted=True)


def flat_readings(text: str, op: str, piped: bool) -> tuple[list[Command], list[Command]]:
    """The flat commands of a text, with the quotes of their words and without. When the quotes of the
    whole text pair, a word without them keeps its blanks and operators."""
    spans = paired_spans(text)
    if spans is None:
        begun = flat_commands(text, op, piped)
        return begun, [without_quotes(command) for command in begun]
    spans = [(start, end) for start, end in spans if any(ch in text[start:end] for ch in "'\"\\")]
    whole = with_spans(text, [(start, end, unquoted(text[start:end]).translate(HIDDEN)) for start, end in spans])
    bare = flat_commands(whole, op, piped)
    for command in bare:
        command.unquoted = True
        command.words = [word.translate(SHOWN) for word in command.words]
    return flat_commands(text, op, piped, spans), bare


class _Listed:
    """The commands listed so far of a text that is read flat. Two that agree in all that the rules read
    of them get one verdict: their words, in each form and with their marks, and those of the command
    their output goes to."""

    def __init__(self) -> None:
        self.seen: set[tuple[object, ...]] = set()
        self.numbers: dict[tuple[object, ...], int] = {}  # one for each list of words
        # the number of each command that others feed, which is kept so that its id stays its own
        self.sinks: dict[int, tuple[Command, int]] = {}

    def number(self, words: list[str]) -> int:
        forms = tuple(
            (str(w), path_form(w), getattr(w, "given", ()), getattr(w, "tail", ""), getattr(w, "redirect", None))
            for w in words
        )
        return self.numbers.setdefault(forms, len(self.numbers))

    def sink(self, command: Command | None) -> int | None:
        if command is None:
            return None
        if id(command) not in self.sinks:
            self.sinks[id(command)] = (command, self.number(command.words))
        return self.sinks[id(command)][1]

    def unseen(self, found: list[Command]) -> list[Command]:
        """Those not listed yet, each once."""
        new = []
        for command in found:
            key = (
                command.piped, command.op, command.header, command.flat, command.message, self.number(command.words),
                tuple(command.body), self.sink(command.pipe_to),
            )
            if key not in self.seen:
                self.seen.add(key)
                new.append(command)
        return new


def read_flat(reader: _Reader, cut: _Cut, before: list[Command]) -> Script:
    """The commands read before the cut, and the text from there on read flat."""
    # what the text around this one has read is not read a second time
    spans = [
        (start, end, given.replace(SPLIT, " ").replace(UNKNOWN_PART, FLAT_PART))
        for start, (end, given) in reader.known.items() if start >= cut.at
    ]
    rest = with_spans(reader.text, spans, cut.at)
    begun, bare = flat_readings(rest, cut.op, cut.piped)
    if cut.pipeline and cut.op in PIPES:
        cut.pipeline.plain = False  # its last stages are not known
        for command in before[slice(*cut.feeds)] if cut.feeds and begun else ():
            command.pipe_to = command.pipe_to or begun[0]
    reader.listed = before + begun
    commands: list[Command] = []
    reader.finish(before, commands)
    flat: list[Command] = []
    reader.finish(begun, flat)
    listed = _Listed()
    listed.unseen(flat)
    if "\\\n" in rest:
        # the shell joins the lines of a continued command, though not after a comment: read both ways
        joined = JOINED_LINE.sub(lambda m: "" if m[1] == "\n" else m[0], rest)
        for readings, more in zip((begun, bare), flat_readings(joined, cut.op, cut.piped)):
            readings += more
    again = [*shlex_commands(rest, cut.op, cut.piped), *begun, *bare]
    for command in listed.unseen(again):
        found: list[Command] = []
        reader.finish([command], found)
        reader.reread += [command, *listed.unseen(found[1:])]
    single = Command(op=cut.op, piped=cut.piped, flat=True)
    single.words = [w for c in shlex_commands(rest) for w in c.words]
    if single.words:
        reader.whole += listed.unseen([single])
    comments = [(start, end, "") for start, end in reader.comments if end <= cut.at]
    return Script(commands + flat, cut.at, with_spans(reader.text, comments), reader)


def read_followed(reader: _Reader) -> Script:
    """The commands of a text, read flat from the first one that the walk cannot follow."""
    level, scope = reader.level, _Scope(reader, None, blocked=False)
    try:
        scope.run(0)
    except _Unfollowed:
        reader.level = level
        return read_flat(reader, reader.cut, scope.commands[: reader.cut.count])
    reader.listed = scope.commands
    commands: list[Command] = []
    reader.finish(scope.commands, commands)
    return Script(commands, None, with_spans(reader.text, [(*span, "") for span in reader.comments]), reader)


def _read(
    text: str, depth: int, level: int, spent: list[int], known: dict[int, tuple[int, str]], outer: bool = False
) -> Script:
    spent[0] += len(text) - sum(end - start for start, (end, _) in known.items())
    readings = [read_followed, lambda reader: read_flat(reader, _Cut(), [])]
    if not outer and (spent[0] > READING_LIMIT or level > NESTING_LIMIT):
        del readings[0]
    for reading in readings:
        try:
            return reading(_Reader(text, depth, level, spent, known, outer))
        except Exception:
            # The one broad handler of this file. An exception in a hook is an exit code that blocks
            # nothing, so a fault of the scanner must not let the call through: the whole text is read
            # flat instead, or, when that fails too, only split, and every rule still judges it.
            continue
    return Script(flat_commands(text), 0, text, _Reader(text, depth, level, spent, {}, outer))


def with_spans(text: str, spans: list[tuple[int, int, str]], at: int = 0, stop: int | None = None) -> str:
    """The text from at up to stop, with another text in place of each span."""
    kept = []
    for start, end, other in spans:
        kept += [text[at:start], other]
        at = end
    return "".join(kept) + text[at:stop]


def read_script(text: str) -> Script:
    """Every command of a command text, each once, in the order of the text; the commands of a script
    that a command runs, and then of its substitutions, come right after it. It never raises."""
    return _read(text, 0, 0, [0], {}, outer=True)


def command_words(command: Command) -> list[str]:
    """The command and its arguments, after the assignments and wrappers in front of it. A heredoc
    body is an argument only of a command that has a name."""
    toks = strip_wrappers(command.words)
    return toks + command.body if toks else []


def segments(text: str) -> list[tuple[str, list[str]]]:
    """(operator, words) of each command of a text, the wrappers in front of it removed. The operator
    is `|` for every command that reads a pipe. No rule calls it: it is the short view of read_script
    that the in-process tests compare, without what check_bash also judges of a text read flat."""
    return [
        ("|" if command.piped else command.op, command_words(command))
        for command in read_script(text).commands
        if not command.header
    ]


def redirection_end(toks: list[str], i: int) -> int:
    """The offset after the redirection that the scanner marked at i, or i when there is none."""
    roles = [getattr(tok, "redirect", None) for tok in toks[i : i + 2]]
    if roles[0] == "op":
        return min(i + 2, len(toks))
    if roles[1:] == ["op"] and (roles[0] == "fd" or LONG_DESCRIPTOR.fullmatch(toks[i])):
        return min(i + 3, len(toks))
    return i + (roles[0] == "fd")  # the descriptor of a heredoc stands alone


def gives_way(toks: list[str], i: int) -> bool:
    """True for a substitution that may give no word, or the wrapper of the word that follows it."""
    return (
        getattr(toks[i], "vanishes", False) and i + 1 < len(toks) and not getattr(toks[i + 1], "redirect", None)
    )


def wrapper_end(toks: list[str]) -> int:
    """How many words stand in front of the command itself: assignments, redirections, wrappers with their
    options, and a substitution that another word follows, as in `$(command -v sudo) rm x`,
    `env $(cat vars) rm x` or `sudo -u $(id -un) rm x`."""
    i = 0
    while i < len(toks):
        t = toks[i]
        if SHELL_ASSIGNMENT.match(t):
            i += 1
        elif (after := redirection_end(toks, i)) > i:
            i = after
        elif Path(t).name in WRAPPERS or t == "builtin":
            i += 1
            # skip wrapper options such as `timeout 30` or `sudo -u user`
            while i < len(toks):
                after = redirection_end(toks, i)
                if after == i and (
                    toks[i].startswith("-") or gives_way(toks, i)
                    or (Path(t).name == "timeout" and re.match(r"^\d", toks[i]))
                ):
                    after += 1
                if after == i:
                    break
                i = after
        elif gives_way(toks, i) and not toks[i + 1].startswith("-"):
            i += 1
        else:
            break
    return i


def own_words(words: list[str]) -> list[str]:
    """The command and its arguments. A redirection in front of it counts as one behind it, or behind the
    name of a command that writes to its last argument."""
    end, i, redirections = wrapper_end(words), 0, []
    while i < end:
        after = redirection_end(words, i)
        redirections += words[i:after]
        i = max(after, i + 1)
    own = words[end:]
    at = 1 if redirections and own and Path(own[0]).name in WRITE_VERBS else len(own)
    return own[:at] + redirections + own[at:]


def strip_wrappers(toks: list[str]) -> list[str]:
    """own_words of toks. It denies an inline CONCLAVE_* assignment."""
    if any(t.startswith("CONCLAVE_") and SHELL_ASSIGNMENT.match(t) for t in toks[: wrapper_end(toks)]):
        deny(
            "destructive-command",
            "an inline CONCLAVE_* assignment is not an override; overrides come from the environment Claude Code was started with.",
        )
    return own_words(toks)


def git_parts(toks):
    """For a git command: (subcommand, args after it) with global options removed."""
    if not toks or Path(toks[0]).name != "git":
        return None, []
    i = 1
    while i < len(toks):
        t = toks[i]
        if t in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"):
            i += 2
            continue
        if t.startswith("-"):
            i += 1
            continue
        return t, toks[i + 1 :]
    return None, []


# ---- rules: Bash -----------------------------------------------------------------
DATA_FLAGS = {
    "-d",
    "--data",
    "--data-raw",
    "--data-binary",
    "--data-urlencode",
    "--data-ascii",
    "-F",
    "--form",
    "--form-string",
    "-T",
    "--upload-file",
    "--json",
    "--post-data",
    "--post-file",
    "--body-data",
    "--body-file",
}
HTTP_TOOLS = {"curl", "wget", "http", "https", "httpie", "xh", "aria2c"}
TRANSFER_TOOLS = {"scp", "sftp", "rsync", "ftp", "nc", "ncat", "netcat", "socat", "telnet"}
LOCAL_HOST = re.compile(
    r"^(?:localhost|127\.\d+\.\d+\.\d+|0\.0\.0\.0|::1|\[::1\]|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+|[^.]+\.local|[^.]+\.localhost|host\.docker\.internal)$",
    re.I,
)


def command_name(toks: list[str]) -> str:
    return Path(path_form(toks[0])).name


def host_of(url):
    m = re.match(r"^(?:[a-z][a-z0-9+.-]*://)?(?:[^/@\s]*@)?([^/:?#\s]+)", url, re.I)
    return m.group(1).lower() if m else ""


def host_allowed(host):
    if not host or LOCAL_HOST.match(host):
        return True
    return host in EXTRA_HOSTS or any(host.endswith("." + h) for h in EXTRA_HOSTS)


def check_outbound(data, op, toks, message=""):
    """message is the heredoc text that a pipe brings to the command."""
    if not toks:
        return
    head = command_name(toks)
    forms = [path_form(t) for t in toks]
    if head in HTTP_TOOLS:
        urls = [
            t
            for t in forms[1:]
            if re.match(r"^(?:https?|ftp)://", t, re.I) or re.match(r"^[a-z0-9.-]+\.[a-z]{2,}(?:[/:]|$)", t, re.I)
        ]
        hosts = [host_of(u) for u in urls]
        sends = any(
            t in DATA_FLAGS
            or t.startswith(tuple(f + "=" for f in DATA_FLAGS))
            or re.match(r"^-[A-Za-z]*[dFT][A-Za-z]*$", t)
            for t in forms[1:]
        )
        method = next(
            (
                toks[i + 1].upper()
                for i, t in enumerate(toks)
                if t in ("-X", "--request", "--method") and i + 1 < len(toks)
            ),
            "",
        )
        sends = sends or method in ("POST", "PUT", "PATCH") or op == "|" or any(t.startswith("@") for t in toks[1:])
        if sends:
            phits = find_pii(" ".join([*toks[1:], message]))
            if phits:
                report_pii(data, pii_detail(f"the `{head}` request", phits))
        # each argument leaves the machine as the shell wrote it
        literal_credential = any(find_secrets(t, TextKind.OUTBOUND) for t in toks[1:])
        if literal_credential:
            deny(
                "send-data-out",
                f"`{head}` carries a literal credential-looking value in its arguments; use an environment variable the user set, and only toward an allowed host.",
            )
        if sends and not all(host_allowed(h) for h in hosts):
            bad = ", ".join(h for h in hosts if not host_allowed(h)) or "an unknown host"
            deny(
                "send-data-out",
                f"`{head}` would send data to {bad}. Only localhost, private ranges and CONCLAVE_ALLOWED_HOSTS may receive request bodies or uploads.",
            )
    if head in TRANSFER_TOOLS:
        targets = [t for t in forms[1:] if not t.startswith("-")]
        hosts = []
        for t in targets:
            m = re.match(r"^(?:[^@\s:]+@)?([^:/\s]+):", t)
            if m:
                hosts.append(m.group(1).lower())
        if head in ("nc", "ncat", "netcat", "socat", "telnet"):
            hosts.extend(
                t.lower() for t in targets if re.match(r"^[a-z0-9.-]+\.[a-z]{2,}$|^\d+\.\d+\.\d+\.\d+$", t, re.I)
            )
        if any(not host_allowed(h) for h in hosts):
            deny(
                "send-data-out",
                f"`{head}` would transfer data to {', '.join(h for h in hosts if not host_allowed(h))}, which is not an allowed host.",
            )


def check_git(data, toks, staging, message=""):
    """message is the heredoc text that the command reads, as its commit or tag message. staging is the
    Staging of the whole call."""
    sub, args = git_parts(toks)
    if not sub:
        return
    cwd = data.get("cwd") or os.getcwd()
    in_sub = is_subagent(data)
    forms = [path_form(a) for a in args]
    flags = [a for a in forms if a.startswith("-")]
    positional = [a for a in forms if not a.startswith("-")]

    if sub in ("commit", "push", "tag") and in_sub:
        deny(
            "subagent-no-git",
            f"`git {sub}` from a subagent ({data.get('agent_type') or 'unknown role'}). Only the main session commits, after the user approves.",
        )
    if sub in ("commit", "push", "tag") and not in_sub:
        PENDING_ASK.append(f"git {sub}")
    if sub in GIT_SCANNED_SUBS:
        msg = " ".join([*args, message])
        hits = find_pii(msg, cwd)
        if hits:
            report_pii(data, pii_detail(f"the `git {sub}` message", hits))
    if sub == "config" and any(f in ("--global", "--system") for f in flags):
        deny(
            "destructive-command",
            "`git config --global/--system` changes the user's identity or tooling for every repository. Use repo-local config.",
        )
    if sub == "commit":
        if "--amend" in flags and head_is_pushed(cwd):
            deny("protect-history", "`git commit --amend` would rewrite a commit that is already on the remote.")
        scan_staged(
            data,
            cwd,
            include_unstaged=any(f in ("-a", "--all") for f in flags)
            or any(re.match(r"^-[a-zA-Z]*a", f) for f in flags),
        )
    elif sub == "add":
        scan_add(data, forms, staging)
    elif sub == "push":
        check_push(cwd, flags, positional)
    elif sub == "reset" and any(f in ("--hard", "--merge") for f in flags):
        deny("protect-history", "`git reset --hard` discards uncommitted work. Use `git stash` or a specific path.")
    elif sub in ("rebase", "filter-branch", "filter-repo", "replace") and head_is_pushed(cwd):
        deny("protect-history", f"`git {sub}` would rewrite history that is already on the remote.")
    elif sub == "branch" and any(f in ("-D", "--delete", "-d") and True for f in flags):
        force = any(f in ("-D", "--force", "-f") or re.match(r"^-[a-zA-Z]*D", f) for f in flags)
        targets = positional
        if force or any(t == default_branch(cwd) for t in targets):
            deny(
                "protect-history",
                "force-deleting a branch (or deleting the default branch) loses commits. Use `git branch -d` on a merged branch, or let the user do it.",
            )
    elif sub == "branch" and any(f in ("-f", "--force", "-M") for f in flags):
        deny("protect-history", "`git branch -f/-M` moves or renames a branch in place; let the user do it.")
    elif sub in ("checkout", "restore", "switch"):
        wholesale = any(p in (".", ":/", "./", "*") for p in positional) and not (sub == "checkout" and "-b" in flags)
        if sub == "checkout" and positional and positional[0] == ".":
            wholesale = True
        if wholesale and not any(f in ("--staged", "-S") for f in flags):
            deny(
                "destructive-command",
                f"`git {sub}` on the whole tree discards every uncommitted change. Name the file, or let the user do it.",
            )
    elif sub == "clean" and any(f in ("-f", "--force") or re.match(r"^-[a-zA-Z]*f", f) for f in flags):
        deny(
            "destructive-command",
            "`git clean -f` deletes untracked files for good. Run it with `-n` to list them and let the user decide.",
        )
    elif sub == "stash" and positional and positional[0] in ("drop", "clear"):
        deny("destructive-command", f"`git stash {positional[0]}` discards saved work.")
    elif sub == "update-ref" and any(f in ("-d", "--delete") for f in flags):
        deny("protect-history", "`git update-ref -d` deletes a ref.")
    elif sub == "reflog" and positional and positional[0] in ("expire", "delete"):
        deny("protect-history", "pruning the reflog removes the safety net for recovering commits.")
    elif sub == "gc" and any(f.startswith("--prune") for f in flags):
        deny("protect-history", "`git gc --prune` removes unreachable commits for good.")


def check_push(cwd, flags, positional):
    if any(
        f in ("--force", "-f", "--force-with-lease", "--force-if-includes", "--mirror", "--all", "--prune")
        or re.match(r"^-[a-zA-Z]*f", f)
        or f.startswith("--force-with-lease=")
        for f in flags
    ):
        deny(
            "protect-history",
            "force, mirror, all-branches or pruning pushes rewrite or delete remote history. Push the branch plainly, or let the user do it.",
        )
    if any(f in ("--delete", "-d") for f in flags) or any(p.startswith(":") for p in positional[1:]):
        deny("protect-history", "deleting a remote branch; let the user do it.")
    if any(p.startswith("+") for p in positional[1:]):
        deny("protect-history", "a `+refspec` is a force push.")
    default = default_branch(cwd)
    targets = []
    if len(positional) >= 2:
        for spec in positional[1:]:
            dst = spec.split(":", 1)[1] if ":" in spec else spec
            targets.append(dst.rsplit("/", 1)[-1])
    else:
        cur = current_branch(cwd)
        if cur:
            targets.append(cur)
    if default in targets:
        deny(
            "protect-history",
            f"pushing to the default branch `{default}`. Push a feature branch and open a pull request, or let the user push.",
        )


HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def staged_pii_kinds(cwd, path, lines):
    """pii kinds on the added lines of one staged file; lines are (line number, text).

    A manifest is scanned whole from the index, so its contact fields are known, and only
    hits on added lines count. Any other file, or a manifest git cannot show, is scanned
    line by line.
    """
    if pii_exempt(path):
        return []
    if Path(path).name in CONTACT_MANIFESTS:
        rc, blob = git(["cat-file", "blob", f":{path}"], cwd)
        if rc == 0:
            numbers = {n for n, _ in lines}
            return [kind for kind, n in find_file_pii(path, blob, cwd) if n in numbers]
    return [kind for _, text in lines for kind, _ in find_pii(text, cwd)]


def git_batch(args: list[str], request: list[str], cwd: str) -> bytes | None:
    """stdout of a git command fed one request per line on stdin; None when it fails."""
    try:
        r = subprocess.run(
            ["git", *args], cwd=cwd, input="".join(f"{q}\n" for q in request).encode(), capture_output=True, timeout=15
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def staged_blobs(cwd: str, paths: list[str]) -> dict[str, str]:
    """The staged content of each of paths, read with one `git cat-file --batch-check` for
    the sizes and one `git cat-file --batch` for the blobs of MAX_SCAN_BYTES or less; a
    path git cannot show, or a larger blob, is left out."""
    names = [p for p in paths if "\n" not in p]
    check = "--batch-check=%(objectname) %(objecttype) %(objectsize)"
    sizes = git_batch(["cat-file", check], [f":{p}" for p in names], cwd)
    lines = sizes.decode(errors="replace").splitlines() if sizes else []
    if len(lines) != len(names):
        return {}  # one answer per request, or the answers cannot be matched to the paths
    oids: dict[str, list[str]] = {}
    for path, line in zip(names, lines, strict=True):
        parts = line.split()
        if len(parts) == 3 and parts[1] == "blob" and parts[2].isdigit() and int(parts[2]) <= MAX_SCAN_BYTES:
            oids.setdefault(parts[0], []).append(path)
    out = git_batch(["cat-file", "--batch"], list(oids), cwd) if oids else None
    blobs: dict[str, str] = {}
    pos = 0
    while out is not None and pos < len(out):
        newline = out.find(b"\n", pos)
        header = out[pos:newline].split() if newline >= 0 else []
        if len(header) != 3 or not header[2].isdigit():
            break
        size = int(header[2])
        content = out[newline + 1 : newline + 1 + size].decode(errors="replace")
        for path in oids.get(header[0].decode(errors="replace"), []):
            blobs[path] = content
        pos = newline + 1 + size + 1  # the content ends with a newline of its own
    return blobs


def staged_secrets(cwd: str, added: dict[str, list[tuple[int, str]]]) -> list[str]:
    """`path (pattern name)` for each secret-looking value on the added lines of the staged
    files. Only a credential assignment depends on the kind of a file, so a file whose added
    lines hold no credential key word is scanned line by line as free text, and the others
    whole from the index, with the kind their name or `#!` line gives, so that a string, a
    comment or a value on the next line is read in its place; a hit counts when it touches
    an added line. A file the index cannot give is scanned line by line with that kind."""
    keyed = {path for path, lines in added.items() if any(CREDENTIAL_KEY.search(text) for _, text in lines)}
    blobs = staged_blobs(cwd, sorted(keyed)) if keyed else {}
    report = []
    for path, lines in added.items():
        if path not in keyed:
            report += [f"{path} ({name})" for _, text in lines for name, _ in find_secrets(text)]
            continue
        blob = blobs.get(path)
        first = next((text for n, text in lines if n == 1), None)
        if first is None:
            first = blob.split("\n", 1)[0] if blob is not None else ""
        kind = path_kind(path) or shebang_kind(first) or TextKind.FREE
        if blob is None:
            report += [f"{path} ({name})" for _, text in lines for name, _ in find_secrets(text, kind)]
            continue
        numbers = sorted(n for n, _ in lines)
        for name, first_line, last_line in find_secret_lines(blob, kind):
            k = bisect.bisect_left(numbers, first_line)
            if k < len(numbers) and numbers[k] <= last_line:
                report.append(f"{path} ({name})")
    return report


# Diff output in one shape whatever the user's config: no color or external driver, a/ and
# b/ prefixes, raw paths. Run from the top of the work tree, diff.relative hides nothing.
DIFF_FIXED = ["--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/"]
RAW_NAMES = ["-c", "core.quotePath=false"]


@cache
def staged_secret_files(cwd: str, include_unstaged: bool) -> tuple[str, list[str]] | None:
    """The top of the work tree and the secret files a commit would take; None when git cannot say."""
    rc, top = git(["rev-parse", "--show-toplevel"], cwd)
    if rc != 0:
        return None
    top = top.rstrip("\n")
    rc, names = git([*RAW_NAMES, "diff", "--cached", "--name-only", *DIFF_FIXED], top)
    if rc != 0:
        return None
    listed = names.split()
    if include_unstaged:
        listed += git([*RAW_NAMES, "diff", "--name-only", *DIFF_FIXED], top)[1].split()
    return top, [n for n in listed if is_secret_file(n)]


@cache
def staged_findings(top: str, include_unstaged: bool) -> tuple[str, str]:
    """What the added lines of a commit hold: the files with secret-looking values, then those with
    personal information, each as its reason lists them and empty when there is none."""
    rc, diff = git([*RAW_NAMES, "diff", "--cached", "-U0", *DIFF_FIXED] + (["HEAD"] if include_unstaged else []), top)
    if rc != 0:
        return "", ""
    current = ""
    lineno = 0
    in_header = False  # between `diff --git` and the first hunk, `+++ ` names the file
    added = {}  # path -> [(line number in the staged file, text)]
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            in_header = True
        elif in_header and line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("@@ "):
            in_header = False
            m = HUNK_HEADER.match(line)
            lineno = int(m.group(1)) if m else 0
        elif not in_header and line.startswith("+"):
            added.setdefault(current, []).append((lineno, line[1:]))
            lineno += 1
    report = staged_secrets(top, added)
    pii_report = []
    for path, lines in added.items():
        pii_report.extend(f"{path} ({kind})" for kind in staged_pii_kinds(top, path, lines))
    return ", ".join(sorted(set(report))[:5]), listing(pii_report)


def scan_staged(data, cwd, include_unstaged=False):
    """Judge what a commit would take. A text may hold thousands of commits: what they take is worked
    out once and reported for each."""
    staged = staged_secret_files(cwd, include_unstaged)
    if staged is None:
        return
    top, secret_files = staged
    for n in secret_files:
        deny("commit-secret", f"`{n}` is a secret file; unstage it (`git reset -- {n}`) and add it to .gitignore.")
    secrets, personal = staged_findings(top, include_unstaged)
    if secrets:
        deny(
            "commit-secret",
            f"the staged changes contain secret-looking values: {secrets}. Move them to an ignored file or an environment variable.",
        )
    if personal:
        report_pii(data, f"the staged changes contain personal or identifiable information: {personal}.")


FIND_ROOTS = ["rev-parse", "--show-toplevel", "--show-prefix"]
LIST_CHANGED = ["ls-files", "-o", "-m", "--exclude-standard", "--"]
WILDCARD = re.compile(r"[\\*?\[]")
# A pathspec whose matches are told here as git tells them: its wildcards are `*`, `?` and a plain set.
SIMPLE_PATHSPEC = re.compile(r"(?:[^\x00-\x1f\\\[]|\[[A-Za-z0-9]+\])+")
# The magic that is read here: `:/`, `:!`, `:^`, which a second colon may end, and their long forms.
SHORT_MAGIC = re.compile(r":([/!^]*)(:?)")
LONG_MAGIC = re.compile(r":\(((?:top|exclude|literal|glob)(?:,(?:top|exclude|literal|glob))*)\)")
# In short magic each of these is a magic of its own, and git refuses the ones it does not know.
OTHER_MAGIC = frozenset("\"#%&',-;<=>@_`~")
# A path that git accepts in every work tree and lists nothing for, and the exclusion that leaves nothing
# out: every other exclusion lists a part of its files.
NO_FILE = ":(top,literal).git"
EXCLUDES_NOTHING = ":(top,exclude,literal).git"
# Stands for the paths of a `git add` that stages everything; a word that starts with a dash is no path.
EVERYTHING = "--all"
# Bytes of paths given to one process; the systems the hook runs on take 1 MB or more.
LONGEST_REQUEST = 200_000
# The first paths of a call are asked about one by one, so that a denial among them comes early. The files
# of a command are looked at in groups of paths, of this size first and then twice the last.
FIRST_PATHS = 16
# Fewer paths than this are asked about one by one: a file found among more takes a process or two more.
SMALLEST_BATCH = 4
# More patterns than this in one command are compared with the files that a check stops at, not with all.
MANY_PATTERNS = 64
# Files looked at for each path to learn that none of several paths has a finding: a process costs more.
FILES_PER_PATH = 8


def added_paths(args: list[str]) -> list[str]:
    """The paths that the arguments of `git add` name, EVERYTHING alone when it stages everything."""
    paths = [a for a in args if not a.startswith("-")]
    everything = any(a in ("-A", "--all", "-u", "--update") for a in args) or any(p in (".", ":/", "./") for p in paths)
    return [EVERYTHING] if everything or not paths else paths


def in_chunks(paths: Sequence[str]) -> Iterator[Sequence[str]]:
    start, size = 0, FIRST_PATHS
    while start < len(paths):
        yield paths[start : start + size]
        start, size = start + size, size * 2


class Kind(StrEnum):
    """How a path can be asked about together with others."""

    NAME = "name"  # it names a file or a folder
    PATTERN = "pattern"  # it has wildcards, or lies in another repository
    EXCLUSION = "exclusion"
    REFUSED = "refused"
    ALONE = "alone"


class Pathspec(NamedTuple):
    kind: Kind
    # The path or pattern from the top of the work tree; empty when the files it matches are not told here.
    place: str = ""
    wild: bool = False  # place is a pattern
    # What git is asked instead: the same words without wildcards, when a folder has that name.
    instead: str = ""


class ListedFiles:
    """Lines of git, by the place of their files from the top of the work tree."""

    def __init__(self, lines: list[str], top: str, base: str) -> None:
        self.lines = lines
        self.readable = True
        self.plain = True  # git compares the bytes of other characters one by one
        self.names: list[tuple[str, str]] = []  # with a slash at the end for the folder of another repository
        self.files: set[str] = set()
        self.below: dict[str, list[str]] = {}  # the lines of a file, or of the files in a folder
        for line in lines:
            bare = listed_path(line)
            if bare is None:
                self.readable = False
                return
            self.plain = self.plain and line.isascii() and bare == line
            place = os.path.normpath(base + bare)[len(top) + 1 :]
            if bare.endswith("/"):
                self.names.append((f"{place}/", line))
            else:
                self.names.append((place, line))
                self.files.add(place)
            while place:
                self.below.setdefault(place, []).append(line)
                place = place.rpartition("/")[0]

    def of(self, path: str, spec: Pathspec) -> list[str] | None:
        """The lines that a path matches, None when they do not tell."""
        if not self.lines:
            return []
        if not self.readable or not spec.place:
            return None
        own = self.below.get(spec.place, [])
        if spec.wild:
            if not self.plain:
                return None
            literal = set(own)
            matches = re.compile(fnmatch.translate(spec.place)).match
            return [line for name, line in self.names if matches(name) or line in literal]
        if path.endswith("/") and spec.place in self.files:
            return None  # `a/` matches a submodule `a` and no file `a`
        return own


class ChangedFiles:
    """What git lists as changed or untracked for the paths that the `git add` commands of a call name.

    A process per path takes the hook past its time limit, so one process is asked about many paths. Its
    answer is what git lists for each of them, together; which path a file belongs to is worked out only
    where a check needs it. The paths of later commands are asked about ahead of time only in the number
    already asked, so they never hold up the denial of the command that is judged."""

    def __init__(self, paths: list[str], cwd: str) -> None:
        self.cwd = cwd
        self.paths = list(dict.fromkeys(paths))
        self.position = {path: i for i, path in enumerate(self.paths)}
        self.asked: set[str] = set()
        self.answers: dict[str, list[str]] = {}
        # The number in answers_together of the lines that hold the files of a path, among those of others.
        self.shared: dict[str, int] = {}
        self.answers_together: list[list[str]] = []
        self.holds: dict[tuple[int, Callable[[str], object]], bool] = {}
        self.accepted: dict[tuple[str, Callable[[str], object]], tuple[str, ...]] = {}
        self.unexcluded: dict[Callable[[str], object], ListedFiles] = {}
        self.pathspecs: dict[str, Pathspec] = {}

    def named(self, path: str) -> list[str]:
        """The files git lists for path alone, or path itself when git refuses it."""
        if path not in self.answers:
            if path == EVERYTHING:
                rc, out = git(["status", "--porcelain", "--untracked-files=all"], self.cwd)
                lines = [line for line in out.splitlines() if line.strip()] if rc == 0 else []
                self.answers[path] = [line[3:].split(" -> ")[-1] for line in lines]
            else:
                rc, out = git([*LIST_CHANGED, path], self.cwd)
                self.answers[path] = out.split() if rc == 0 else [path]
        return self.answers[path]

    def matching(self, paths: Sequence[str], wanted: Callable[[str], object]) -> Iterator[str]:
        """The files of paths that wanted accepts, in the order of the paths and as often as they are named."""
        self.ask(paths)
        for some in in_chunks(paths):  # a file found early is not held up by the files of the paths far behind
            yield from self.search(some, wanted)

    def ask(self, paths: Sequence[str]) -> None:
        """Ask about the paths of one command, except where search does it: exclusions and many patterns."""
        fresh = [path for path in dict.fromkeys(paths) if path not in self.asked]
        before = len(self.asked)
        self.asked.update(fresh)
        if len(self.asked) <= FIRST_PATHS:
            for path in fresh:
                self.named(path)
            return
        kinds: dict[Kind, list[str]] = {}
        for path in fresh:
            kinds.setdefault(self.pathspec(path).kind, []).append(path)
        for path in kinds.get(Kind.REFUSED, ()):
            self.answers[path] = [path]
        for path in kinds.get(Kind.ALONE, ()):
            self.named(path)
        exclusions = kinds.get(Kind.EXCLUSION, [])
        if exclusions and self.named(EXCLUDES_NOTHING) == [EXCLUDES_NOTHING]:  # an index that git cannot read
            self.answers.update((path, [path]) for path in exclusions)
        names, patterns = kinds.get(Kind.NAME, []), kinds.get(Kind.PATTERN, [])
        if names:
            self.ask_together(self.with_later(names, Kind.NAME, before))
        if 0 < len(patterns) <= MANY_PATTERNS:
            self.ask_together(self.with_later(patterns, Kind.PATTERN, before))

    def with_later(self, group: list[str], kind: Kind, most: int) -> list[str]:
        """The group and the next paths of its kind, up to most in all."""
        out = list(group)
        for i in range(self.position.get(group[0], len(self.paths)), len(self.paths)):
            if len(out) >= most:
                break
            path = self.paths[i]
            if path not in self.asked and self.pathspec(path).kind is kind:
                self.asked.add(path)
                out.append(path)
        return out

    def ask_together(self, paths: list[str]) -> None:
        if len(paths) < SMALLEST_BATCH:
            return
        listed = self.listed(paths)
        for path, lines in self.owners(listed).items():
            self.answers[path] = [name for line in lines for name in line.split()]
        together = [line for lines, _ in listed for line in lines]
        if len(together) <= FILES_PER_PATH * len(paths):
            self.shared.update((path, len(self.answers_together)) for path in paths if path not in self.answers)
            self.answers_together.append(together)

    def unknown(self, paths: Sequence[str], wanted: Callable[[str], object]) -> list[str]:
        """The paths without an answer, except where the lines they share with others hold no file that
        wanted accepts."""
        out = []
        for path in dict.fromkeys(paths):
            if path in self.answers:
                continue
            number = self.shared.get(path)
            if number is not None and (number, wanted) not in self.holds:
                names = (name for line in self.answers_together[number] for name in line.split())
                self.holds[number, wanted] = any(map(wanted, names))
            if number is None or self.holds[number, wanted]:
                out.append(path)
        return out

    def search(self, paths: Sequence[str], wanted: Callable[[str], object]) -> Iterator[str]:
        """matching, for paths that ask has seen."""
        unknown = self.unknown(paths, wanted)
        together = [path for path in unknown if self.pathspec(path).kind is not Kind.EXCLUSION]
        found: dict[str, list[str]] = {}
        if len(together) >= SMALLEST_BATCH:
            found = self.owners(self.hits(together, wanted))
            if any(path not in found and path not in self.answers for path in together):
                half = len(paths) // 2
                yield from self.search(paths[:half], wanted)
                yield from self.search(paths[half:], wanted)
                return
        left = set(unknown).difference(found)
        for path in paths:
            if path in left or path in self.answers:
                yield from self.accept(path, wanted)
            else:
                yield from (name for line in found.get(path, ()) for name in line.split() if wanted(name))

    def holding(self, paths: Sequence[str], wanted: Callable[[str], object]) -> tuple[tuple[str, ...], ...]:
        """The files of paths that wanted accepts, each at least once, in groups without an order."""
        self.ask(paths)
        groups, exclusions = [], []
        for some in in_chunks(paths):  # those of matching, for which git has answered
            unknown = self.unknown(some, wanted)
            together = [path for path in unknown if self.pathspec(path).kind is not Kind.EXCLUSION]
            exclusions += [path for path in unknown if self.pathspec(path).kind is Kind.EXCLUSION]
            if len(together) >= SMALLEST_BATCH:
                lines = [line for hits, _ in self.hits(together, wanted) for line in hits]
                groups.append(tuple(name for line in lines for name in line.split() if wanted(name)))
                together = []
            groups += [self.every(path, wanted) for path in dict.fromkeys(some) if path in self.answers or path in together]
        groups += self.not_excluded(exclusions, wanted)
        return tuple(group for group in groups if group)

    def not_excluded(self, exclusions: list[str], wanted: Callable[[str], object]) -> Iterator[tuple[str, ...]]:
        """holding, for exclusions: of the files that wanted accepts, those that one of them leaves in."""
        whole = self.every(EXCLUDES_NOTHING, wanted) if exclusions else ()
        if not whole:
            return
        if wanted not in self.unexcluded:
            lines = git([*LIST_CHANGED, EXCLUDES_NOTHING], self.cwd)[1].split("\n")
            self.unexcluded[wanted] = ListedFiles([line for line in lines if any(map(wanted, line.split()))], *self.roots)
        files = self.unexcluded[wanted]
        rest = set(files.lines)
        for path in exclusions:
            if not rest:
                break
            left_out = files.of(path, self.pathspec(path))
            if left_out is None:
                left_in = self.every(path, wanted)
                yield left_in
                rest = {line for line in rest if not set(filter(wanted, line.split())).issubset(left_in)}
            else:
                rest.intersection_update(left_out)
        if rest:
            whole = tuple(name for line in files.lines if line not in rest for name in line.split() if wanted(name))
        yield whole

    def accept(self, path: str, wanted: Callable[[str], object]) -> Iterator[str]:
        """The files of one path that wanted accepts; they are looked at once, however many commands name it."""
        kept = self.accepted.get((path, wanted))
        if kept is not None:
            yield from kept
            return
        found = []
        excludes = path not in self.answers and self.pathspec(path).kind is Kind.EXCLUSION
        if not excludes or any(True for _ in self.accept(EXCLUDES_NOTHING, wanted)):
            for name in self.named(path):
                if wanted(name):
                    found.append(name)
                    yield name
        self.accepted[path, wanted] = tuple(found)

    def every(self, path: str, wanted: Callable[[str], object]) -> tuple[str, ...]:
        return self.accepted.get((path, wanted)) or tuple(self.accept(path, wanted))

    def hits(self, paths: list[str], wanted: Callable[[str], object]) -> list[tuple[list[str], list[str]]]:
        """listed, with only the lines of the files that wanted accepts."""
        listed = self.listed(paths)
        return [([line for line in lines if any(map(wanted, line.split()))], group) for lines, group in listed]

    def listed(self, paths: list[str]) -> list[tuple[list[str], list[str]]]:
        """The lines git prints for names and patterns together, each time with the paths they are for.
        A path that git refuses is left out and has its answer."""
        # A repository inside this one is listed for the folder it is in, but not once another path of the
        # same process may match below it: folders are asked about apart from the patterns.
        specs = [(path, self.pathspec(path)) for path in paths]
        names = [(path, spec.instead or path) for path, spec in specs if spec.kind is Kind.NAME or spec.instead]
        patterns = [(path, path) for path, spec in specs if spec.kind is Kind.PATTERN]
        out = []
        for group in (names, patterns):
            start = 0
            while start < len(group):
                end, size = start, 0
                while end < len(group) and size < LONGEST_REQUEST:
                    size += len(os.fsencode(group[end][1])) + 9  # its end and its pointer
                    end += 1
                out += self.printed(group[start:end])
                start = end
        return out

    def printed(self, group: list[tuple[str, str]]) -> list[tuple[list[str], list[str]]]:
        """listed, for one group of paths, each with the words that git is asked. One path that git refuses
        makes the process fail for all, so the group is then split until that path is found."""
        rc, out = git([*LIST_CHANGED, *(words for _, words in group)], self.cwd)
        if rc == 0:
            return [([line for line in out.split("\n") if line], [path for path, _ in group])]
        if len(group) == 1 or git([*LIST_CHANGED, NO_FILE], self.cwd)[0] != 0:  # an index that git cannot read
            self.answers.update((path, [path]) for path, _ in group)
            return []
        half = len(group) // 2
        return self.printed(group[:half]) + self.printed(group[half:])

    def owners(self, listed: list[tuple[list[str], list[str]]]) -> dict[str, list[str]]:
        """The lines of each path among those listed for several; a path is left out when the lines do
        not tell."""
        out: dict[str, list[str]] = {}
        untold: set[str] = set()
        for lines, paths in listed:
            files = ListedFiles(lines, *self.roots)
            told = {path: own for path in paths if (own := files.of(path, self.pathspec(path))) is not None}
            if len(told) == len(paths) and len({line for own in told.values() for line in own}) < len(set(lines)):
                told = {}  # git matches in a way that is not known here
            untold.update(path for path in paths if path not in told)
            for path, own in told.items():
                out.setdefault(path, []).extend(own)
        return {path: own for path, own in out.items() if path not in untold}

    def pathspec(self, path: str) -> Pathspec:
        if path not in self.pathspecs:
            self.pathspecs[path] = self.read_pathspec(path)
        return self.pathspecs[path]

    def read_pathspec(self, path: str) -> Pathspec:
        alone, refused = Pathspec(Kind.ALONE), Pathspec(Kind.REFUSED)
        if not path or path == EVERYTHING or not passable(path) or self.read_otherwise:
            return alone
        if not self.in_work_tree:
            return refused
        top, base = self.roots
        if not top:
            return alone
        rest, magic = path, set[str]()
        if path.startswith(":"):
            read = LONG_MAGIC.match(path) or SHORT_MAGIC.match(path)
            rest = path[read.end() :]
            magic = set(read[1].split(",") if read.re is LONG_MAGIC else read[1])
            if read.re is SHORT_MAGIC and path.startswith(":("):
                return alone
            if read.re is SHORT_MAGIC and not read[2] and rest[:1] in OTHER_MAGIC:
                return alone if git([*LIST_CHANGED, f":{rest[0]}x"], self.cwd)[0] == 0 else refused
            if {"literal", "glob"} <= magic:
                return refused
        exclusion, literal = bool(magic & {"!", "^", "exclude"}), "literal" in magic
        if not rest and not exclusion:
            return alone
        if not magic & {"/", "top"}:
            full = self.full(rest, top, base)
            if full is None:
                return refused
            if full != top and not full.startswith(f"{top}/"):
                return alone  # git may refuse it
        elif rest.startswith("/") and not exclusion:
            # git looks for this one from the root of the file system, where it fails or lists what it finds
            if os.path.lexists(rest) or (WILDCARD.search(rest) and not literal):
                return alone
            return Pathspec(Kind.NAME, rest, instead=NO_FILE)
        else:
            full, base = f"{top}/{rest}", ""  # git takes it as it is written
        place = full[len(top) + 1 :]
        # In a folder whose name has a wildcard git takes every name for a pattern, though it matches
        # that folder as it is written.
        in_wild_folder = not rest.startswith("/") and WILDCARD.search(base[len(top) + 1 :])
        pattern = not literal and WILDCARD.search(place)
        wild = bool(pattern and (not in_wild_folder or WILDCARD.search(rest)))
        nested = in_repository_below(full, top)
        instead = f":(top,literal){place}" if pattern and is_folder(full) and not nested else ""
        kind = Kind.EXCLUSION if exclusion else Kind.PATTERN if pattern or nested else Kind.NAME
        untold = instead or rest.rpartition("/")[2] in (".", "..") or "glob" in magic
        # `a*/` matches folders of other repositories only
        if wild and (in_wild_folder or rest.endswith("/") or not SIMPLE_PATHSPEC.fullmatch(place)):
            untold = True
        return Pathspec(kind, instead=instead) if untold else Pathspec(kind, place.rstrip("/"), wild)

    @cached_property
    def read_otherwise(self) -> bool:
        """Whether the environment changes what every pathspec means to git."""
        for name in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
            if os.environ.get(name):
                return True
        return False

    @cached_property
    def in_work_tree(self) -> bool:
        """Whether git finds a work tree; without one it refuses every path."""
        return git(FIND_ROOTS, self.cwd)[0] == 0

    @cached_property
    def roots(self) -> tuple[str, str]:
        """The top of the work tree and the folder a relative path starts from, both empty when they
        cannot be read."""
        found = git(FIND_ROOTS, self.cwd)[1].split("\n")
        if len(found) != 3 or not found[0].startswith("/"):
            return "", ""
        top = found[0].rstrip("/")
        return top, f"{top}/{found[1]}"

    def full(self, path: str, top: str, base: str) -> str | None:
        """The path from `/` with its place in the work tree, found as git finds it: an absolute path may
        reach the top through links. None when git is sure to refuse it as outside the work tree."""
        if not path.startswith("/"):
            place = os.path.normpath(base[len(top) + 1 :] + path)
            # also when it comes back into the work tree after leaving it
            return None if f"{place}/".startswith("../") else os.path.normpath(f"{top}/{place}")
        full = "/" + os.path.normpath(path).lstrip("/")
        if f"{full}/".startswith(f"{top}/"):
            return full
        for folder in (*folders_above(full, 1), full):
            real = real_path(folder)
            if real == top:
                return top + full[len(folder) :]
            if spelling(real) == spelling(top):
                return full  # the same folder where the file system ignores case or the form of an accent
        return None


@cache
def spelling(path: str) -> str:
    """A path without its case and the form of its accents."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", path).casefold())


def in_repository_below(full: str, top: str) -> bool:
    """Whether a folder between the top and the path is a repository of its own, or may be one."""
    return any(os.path.exists(f"{folder}/.git") for folder in folders_above(full, len(top) + 1))


def listed_path(line: str) -> str | None:
    """The path of a line of git, which writes some characters as escapes between quotes; None when it
    cannot be read back."""
    if "\ufffd" in line:  # stands for bytes that are no text
        return None
    if not line.startswith('"'):
        return line
    try:
        return line[1:-1].encode("ascii").decode("unicode_escape").encode("latin-1").decode(errors="surrogateescape")
    except UnicodeError:
        return None


@cache
def is_folder(path: str) -> bool:
    return os.path.isdir(path)


def folders_above(path: str, start: int) -> Iterator[str]:
    """The folders on the way to a path, from its first slash after start, as far as they exist."""
    end = path.find("/", start)
    while end > 0 and is_folder(path[:end]):
        yield path[:end]
        end = path.find("/", end + 1)


@cache
def real_path(path: str) -> str:
    return os.path.realpath(path)


def passable(path: str) -> bool:
    """Whether a process can be given the path as an argument."""
    try:
        return b"\0" not in os.fsencode(path)
    except UnicodeEncodeError:
        return False


def text_to_stage(cwd: str, name: str) -> str | None:
    full = Path(cwd) / name
    try:
        if full.is_file() and full.stat().st_size <= MAX_SCAN_BYTES:
            return full.read_text(errors="ignore")
    except OSError:
        return None
    return None


@cache
def secret_to_stage(cwd: str, name: str) -> tuple[str, int] | None:
    """The first secret-looking value of a file to stage, as its kind and line."""
    text = text_to_stage(cwd, name)
    return next(iter(find_secrets(text, text_kind(name, text))), None) if text else None


@cache
def pii_to_stage(cwd: str, name: str) -> list[str]:
    text = text_to_stage(cwd, name)
    return sorted({kind for kind, _ in find_file_pii(name, text, cwd)}) if text else []


class Staging:
    """What the `git add` commands of a call would stage. A text may hold thousands of them."""

    def __init__(self, paths: list[str], cwd: str) -> None:
        self.cwd = cwd
        self.changed = ChangedFiles(paths, cwd)
        self.holds_secret = partial(secret_to_stage, cwd)
        self.holds_pii = partial(pii_to_stage, cwd)

    def secrets(self, paths: Sequence[str]) -> Iterator[str]:
        """The reason of each secret file and of each file with a secret-looking value, in this order."""
        for name in self.changed.matching(paths, is_secret_file):
            yield f"`{name}` is a secret file; do not stage it, add it to .gitignore."
        for name in self.changed.matching(paths, self.holds_secret):
            kind, line = self.holds_secret(name)
            yield f"`{name}` contains a secret-looking value ({kind}, line {line}); do not stage it."

    def personal(self, paths: Sequence[str]) -> str:
        return pii_listing(self.cwd, self.changed.holding(paths, self.holds_pii))


@cache
def pii_listing(cwd: str, groups: tuple[tuple[str, ...], ...]) -> str:
    """The files of the groups as a reason lists them. Commands that stage the same files share it."""
    return listing([f"{name} ({kind})" for names in groups for name in names for kind in pii_to_stage(cwd, name)])


def scan_add(data, args, staging: Staging):
    paths = added_paths(args)
    for reason in staging.secrets(paths):
        deny("commit-secret", reason)
    personal = staging.personal(paths)
    if personal:
        report_pii(data, f"the files to stage contain personal or identifiable information: {personal}.")


RM_LIKE = {"rm", "shred", "unlink", "rmdir"}
GLOBAL_INSTALLS = [
    (
        ("npm",),
        lambda a: (
            ("-g" in a or "--global" in a) and any(x in a for x in ("install", "i", "add", "uninstall", "rm", "link"))
        ),
    ),
    (("yarn",), lambda a: a[:1] == ["global"]),
    (("pnpm",), lambda a: "-g" in a or "--global" in a),
    (
        ("pip", "pip3"),
        lambda a: a[:1] == ["install"] and ("--user" in a or not any(k in " ".join(a) for k in ("--target", "-t "))),
    ),
    (("cargo",), lambda a: a[:1] == ["install"]),
    (("gem",), lambda a: a[:1] == ["install"] and "--user-install" not in a),
    (("go",), lambda a: a[:1] == ["install"]),
    (
        ("brew", "apt", "apt-get", "dnf", "yum", "pacman", "zypper", "snap", "flatpak", "port", "choco", "winget"),
        lambda a: True,
    ),
]


def removal_words(toks: list[str]) -> list[str]:
    """The arguments of a removal command that can name a file to remove. Left out: a redirection
    operator, its descriptor number, the descriptor it duplicates and the target /dev/null. Every
    other redirection target is judged like an argument."""
    out = []
    for before, word in zip(toks, toks[1:]):
        if getattr(word, "redirect", None):
            continue
        if getattr(before, "redirect", None) == "op" and (
            word == "/dev/null" or (before in IO_DUPLICATORS and DUPLICATED.fullmatch(word))
        ):
            continue
        out.append(word)
    return out


TRUSTED_NAMES = ("HOME", "PWD", "TMPDIR", "TMP", "TEMP")
ANY_TRUSTED_NAME = "|".join(TRUSTED_NAMES)
# The variables the check reads, written `$NAME` or `${NAME}` and nothing else: `${HOME:?}` or
# `$HOMEDIR` is another expansion. After a backslash the `$` is no reference: the word `\$HOME/x`,
# which a script in double quotes leaves, would read as a relative path once replaced.
TRUSTED_REFERENCE = re.compile(rf"(?<!\\)\$(?:({ANY_TRUSTED_NAME})(?![A-Za-z0-9_])|\{{({ANY_TRUSTED_NAME})\}})")
# The same names with quotes or backslashes anywhere before their last letter. `"$P"WD` is another
# variable followed by letters, and its word loses the quotes that tell it from `$PWD`.
QUOTING = r"""["'\\]*"""
QUOTED_REFERENCE = re.compile(rf"\${QUOTING}(?:\{{{QUOTING})?({'|'.join(QUOTING.join(n) for n in TRUSTED_NAMES)})")
# `NAME=`, `NAME+=` and `NAME:=` (as in `${NAME:=x}`), wherever they stand in the text.
REASSIGNED = re.compile(rf"(?<![A-Za-z0-9_])({ANY_TRUSTED_NAME})(?:\+|:)?=")
# A value that the shell splits into several words, or matches against files, outside quotes.
SPLIT_VALUE = re.compile(r"[\s*?\[]")
# The kernel takes no longer path (PATH_MAX on Linux), and resolving one built from thousands of
# references would run past the hook's timeout.
LONGEST_PATH = 4096
PROCESS_SUBSTITUTIONS = ("<(", ">(")
UNREADABLE_MARKS = ("$", "`", *PROCESS_SUBSTITUTIONS)
SHOWN_WORD_LENGTH = 120
# The options of shred that take a value, alone or at the end of a cluster such as `-un`.
SHRED_VALUE_OPTION = re.compile(r"-[fuvxz]*[ns]|--iterations|--size|--random-source")
PERMISSION_COMMANDS = {"chmod", "chown", "chgrp"}
# Meant for a mode. `+-=` is a range that holds `/`, `.`, the digits and `<` too, so a path that
# starts with one is taken for a mode.
MODE_WORD = re.compile(r"^[0-7]{3,4}$|^[ugoa]*[+-=]")
# A mode written like an option (`-w`, `-x,g+r`, `-644`).
DASH_MODE = re.compile(r"-[rwxXstugoa0-7,+=][rwxXstugoa0-7,+=-]*")


def trusted_values(data: dict, raw: str) -> dict[str, str]:
    """The value of each variable the check replaces in a target: what the hook itself knows, never
    what the shell will hold. A name that the command text assigns, or writes with quotes inside it,
    is left out, and its value is not followed. A temp variable counts only as an absolute path: the
    shell would not expand a `~` in it, and resolve would."""
    values = {"HOME": str(HOME), "PWD": str(data.get("cwd") or os.getcwd())}
    for name in ("TMPDIR", "TMP", "TEMP"):
        value = os.environ.get(name) or ""
        if value.startswith("/"):
            values[name] = value
    left_out = set(REASSIGNED.findall(raw))
    for reference in QUOTED_REFERENCE.finditer(raw):
        if any(quote in reference[0] for quote in "\"'\\"):
            left_out.add(re.sub(QUOTING, "", reference[1]))
    return {name: value for name, value in values.items() if name not in left_out}


def read_target(word: str, trusted: dict[str, str], paired: bool) -> tuple[str, bool]:
    """The word with its references to trusted variables replaced, and whether it still cannot be
    read. The text is for judging only: a reason names the word as it is written. paired is False for
    a word of the flat reading, which may have kept the quotes around its path."""
    word = path_form(word)
    if not any(mark in word for mark in UNREADABLE_MARKS):
        return word, False

    def value(reference: re.Match[str]) -> str:
        name = reference[1] or reference[2]
        if name not in trusted:
            return reference[0]
        # `$PWD$X`: the unknown part may start with a slash, so it is not read as the end of the name
        known = TRUSTED_REFERENCE.match(word, reference.end())
        if word[reference.end() : reference.end() + 1] in ("$", "`") and not (known and (known[1] or known[2]) in trusted):
            return trusted[name] + "/"
        return trusted[name]

    def unreplaced(reference: re.Match[str]) -> str:
        return "" if (reference[1] or reference[2]) in trusted else reference[0]

    text = TRUSTED_REFERENCE.sub(value, word)
    if len(text) > LONGEST_PATH:
        return word, True
    # looked for in the written word: the name of a trusted directory may hold a `$` itself
    left = TRUSTED_REFERENCE.sub(unreplaced, word)
    opaque = "$" in left or "`" in left or any(mark in word for mark in PROCESS_SUBSTITUTIONS)
    replaced = [m for m in TRUSTED_REFERENCE.finditer(word) if (m[1] or m[2]) in trusted]
    if replaced and not opaque:
        # A trusted path that does not start the word the shell makes would read as a relative one:
        # `"/x` on unbalanced quotes, where the words keep theirs, and `{/x,build}` in a brace
        # expansion. The brace of `${NAME}` itself is no expansion.
        before = TRUSTED_REFERENCE.sub(unreplaced, word[: replaced[-1].start()])
        kept_quotes = not paired and ('"' in word or "'" in word)
        # the word no longer tells whether quotes keep the value whole
        split = any(SPLIT_VALUE.search(trusted[m[1] or m[2]]) for m in replaced)
        opaque = kept_quotes or "{" in before or split
    return text, opaque


def removal_reasons(head: str, word: str, path: Path, recursive: bool, project: Path, data: dict) -> list[str]:
    """Why a removal of path is denied, naming the word as it is written; empty when it is not."""
    reasons = []
    named = named_word(word)
    if str(path) in ("/", str(HOME)) or path == project or under(path, project / ".git"):
        reasons.append(f"`{head}` on `{named}` would remove the project, its history or the home directory.")
    if not (under(path, project) or is_temp(path, data)):
        reasons.append(f"`{head}` on `{named}` is outside the project directory.")
    if recursive and under_protected_home(path):
        reasons.append(f"`{head} -r` on a protected home path.")
    return reasons


def permission_off_limits(path: Path, project: Path, data: dict) -> bool:
    """True for a path whose permissions or owner are never changed recursively."""
    return path in (Path("/"), HOME, project) or not (under(path, project) or is_temp(path, data))


def recursive_removal(head: str, toks: list[str]) -> bool:
    return head == "shred" or any(t == "--recursive" or re.match(r"^-[a-zA-Z]*[rR]", t) for t in toks[1:])


def recursive_permissions(toks: list[str]) -> bool:
    return any(t == "--recursive" or re.match(r"^-[a-zA-Z]*R", t) for t in toks[1:])


def without_shred_values(words: list[str]) -> list[str]:
    """The arguments of shred without the count, size or file that an option takes as its next word."""
    out = []
    rest = iter(words)
    for word in rest:
        out.append(word)
        if word == "--":
            break
        if SHRED_VALUE_OPTION.fullmatch(word):
            next(rest, None)
    return out + list(rest)


def unread_removals(data: dict, head: str, toks: list[str], read: Callable[[str], tuple[str, bool]]) -> list[str]:
    """Judge the targets of a removal again with the trusted variables replaced, and return those
    that still cannot be read."""
    cwd = data.get("cwd") or os.getcwd()
    project = project_dir(data)
    recursive = recursive_removal(head, toks)
    words = removal_words(toks)
    unread = []
    for word in without_shred_values(words) if head == "shred" else words:
        if word.startswith("-"):
            continue
        text, opaque = read(word)
        if text != path_form(word):
            for reason in removal_reasons(head, word, resolve(text, cwd), recursive, project, data):
                deny("destructive-command", reason)
        if opaque:
            unread.append(word)
    return unread


def unread_permissions(data: dict, head: str, args: list[str], read: Callable[[str], tuple[str, bool]]) -> list[str]:
    """The same for the arguments of a recursive chmod, chown or chgrp. The first positional is the
    mode or the owner, which may stay unread, unless an option gives it."""
    cwd = data.get("cwd") or os.getcwd()
    project = project_dir(data)
    # `--ref` is the shortest form GNU takes for --reference
    given = any(t.startswith("--ref") or (head == "chmod" and DASH_MODE.fullmatch(t)) for t in args)
    unread = []
    for i, word in enumerate(t for t in args if not t.startswith("-")):
        # tested on the word as written: a replaced path starts with a slash and would match
        form = path_form(word)
        if MODE_WORD.match(form) and not any(mark in form for mark in PROCESS_SUBSTITUTIONS):
            continue
        text, opaque = read(word)
        if text != form and permission_off_limits(resolve(text, cwd), project, data):
            deny("destructive-command", f"recursive `{head}` outside the project or on its root.")
        if opaque and (i > 0 or given):
            unread.append(word)
    return unread


def without_pii(word: str) -> str:
    """The word as it is written, or without what its substitutions hold when that names a person."""
    form = path_form(word)
    return form if form != word and find_pii(word) else word


def named_word(word: str) -> str:
    """The word for a denial: as it is written, or on one line when it holds a control character."""
    shown = without_pii(word)
    return shown if shown.isprintable() else shown_word(shown)


def shown_word(word: str) -> str:
    """The word on one line and cut, for a prompt: a substitution can hold lines of prose."""
    word = without_pii(word)
    shown = "".join(ch if ch.isprintable() else " " for ch in word[:SHOWN_WORD_LENGTH])
    return shown + ("..." if len(word) > SHOWN_WORD_LENGTH else "")


def report_unreadable(data: dict, action: str, words: list[str]) -> None:
    """Targets the check cannot read ask the user from the main session and are denied from a
    subagent, like a pii finding (report_pii): the ask is collected here and any denial wins."""
    names = listing([f"`{shown_word(word)}`" for word in words])
    finding = f"{action} on {names}: the check cannot read a target that holds a shell variable or a substitution."
    if is_subagent(data):
        deny(
            "destructive-command",
            f"{finding} A subagent cannot confirm this: write the path out in full, which is the intended remedy "
            "and not a workaround, or stop and hand the command back so the main session runs it and the user is asked.",
        )
        return
    if skipped("destructive-command", finding):
        return
    PENDING_UNREADABLE.append(finding)


def check_unread_targets(data: dict, script: Script, judged: list[tuple[Command, list[str]]]) -> None:
    """The targets of the removals and recursive permission changes of a whole call, read with the
    trusted variables replaced. It runs once, after every other check of the call, so that a definite
    violation anywhere in the text is the one named, from a subagent too. judged holds each command
    of the script with its words. A comment gives no variable a value. The words of a text that is read
    flat are named as they are written, so their unquoted form is not judged here."""
    if not any(mark in script.uncommented for mark in UNREADABLE_MARKS):
        return
    trusted = trusted_values(data, script.uncommented)
    for command, toks in judged:
        if command.unquoted:
            continue
        read = partial(read_target, trusted=trusted, paired=not command.flat)
        head = command_name(toks) if toks else ""
        if head in RM_LIKE:
            action, unread = f"`{head}`", unread_removals(data, head, toks, read)
        elif head in PERMISSION_COMMANDS and recursive_permissions(toks):
            action, unread = f"recursive `{head}`", unread_permissions(data, head, toks[1:], read)
        else:
            continue
        if unread:
            report_unreadable(data, action, unread)


def check_destructive(data, op, toks, env_hint=False):
    """env_hint is True when the text of the call names a virtual environment, where pip installs."""
    if not toks:
        return
    head = command_name(toks)
    cwd = data.get("cwd") or os.getcwd()
    project = project_dir(data)
    if head in ("sudo", "doas", "su"):
        deny("destructive-command", "`sudo` is never run by the team; tell the user what needs root.")
    if head in RM_LIKE:
        recursive = recursive_removal(head, toks)
        for t in removal_words(toks):
            if t.startswith("-") or getattr(t, "quoted", False):
                continue
            for reason in removal_reasons(head, t, resolve(path_form(t), cwd), recursive, project, data):
                deny("destructive-command", reason)
    if head in PERMISSION_COMMANDS:
        if recursive_permissions(toks) and any(
            permission_off_limits(resolve(t, cwd), project, data)
            for t in map(path_form, toks[1:])
            if not t.startswith("-") and not MODE_WORD.match(t) and not getattr(t, "quoted", False)
        ):
            deny("destructive-command", f"recursive `{head}` outside the project or on its root.")
        if "777" in toks:
            deny("destructive-command", "mode 777 makes files writable by everyone.")
    if head in ("mkfs", "fdisk", "parted", "dd") or any(t.startswith("of=/dev/") for t in toks):
        deny("destructive-command", f"`{head}` touches devices or partitions.")
    if head in ("crontab",) and "-r" in toks:
        deny("destructive-command", "`crontab -r` removes every scheduled job.")
    if op == "|" and head in SHELLS:
        deny(
            "destructive-command",
            "piping downloaded or generated text into a shell runs it unread. Save it to a file in the project, read it, then run it.",
        )
    args = toks[1:]
    for names, pred in GLOBAL_INSTALLS:
        if head in names:
            # python -m pip install → treat like pip
            if pred(args):
                if head in ("pip", "pip3") and (env_hint or "/bin/pip" in toks[0]):
                    break
                deny(
                    "destructive-command",
                    f"`{head} {' '.join(named_word(path_form(a)) for a in args[:2])}` installs outside the project. Use the project's environment (venv, node_modules, a pinned tool in the build) or ask the user to install it.",
                )
    if head == "python" or head == "python3":
        if (
            args[:2] == ["-m", "pip"]
            and args[2:3] == ["install"]
            and not env_hint
            and "/bin/python" not in toks[0]
            and "--target" not in args
            and "-t" not in args
        ):
            deny("destructive-command", "`python -m pip install` outside a virtual environment installs globally.")


WRITE_VERBS = {"tee", "cp", "mv", "install", "mkdir", "touch", "ln", "truncate", "dd", "rsync"}
REDIRECTS = {">", ">>", ">|", "&>", "&>>"}


def check_scope_bash(data, toks):
    cwd = data.get("cwd") or os.getcwd()
    if not toks:
        return
    head = command_name(toks)
    toks = [path_form(t) for t in toks]
    targets = []
    # the scanner makes each redirection operator a word; a quoted `>` reads the same here
    for i, t in enumerate(toks):
        if t in REDIRECTS or t == ">" or t == ">>":
            if i + 1 < len(toks):
                targets.append(toks[i + 1])
    if head in WRITE_VERBS:
        positional = [t for t in toks[1:] if not t.startswith("-")]
        if head in ("cp", "mv", "install", "ln", "rsync") and len(positional) >= 2:
            targets.append(positional[-1])
        elif head in ("tee", "mkdir", "touch", "truncate"):
            targets.extend(positional)
    if head == "sed" and any(t == "-i" or t.startswith("-i") for t in toks[1:]):
        targets.extend(t for t in toks[1:] if not t.startswith("-") and "/" in t)
    for t in targets:
        if t.startswith("/dev/") or getattr(t, "quoted", False):
            continue
        if under_protected_home(t):
            deny(
                "destructive-command",
                f"writing to `{named_word(t)}`, a credential or machine-configuration path in the home directory.",
            )
        p = resolve(t, cwd)
        if under_any(p, SYSTEM_PARTS):
            deny("destructive-command", f"writing to `{named_word(t)}` under a system directory.")
        if not inside_project(t, data):
            deny(
                "stay-in-project",
                f"writing to `{named_word(t)}`, outside the project directory. Only the project, temp dirs and the scratchpad are writable.",
            )


def check_secret_tokens(toks):
    """A word is judged as it stands and, when it holds a `${NAME:-word}` or a pattern such as `@(a|b)`,
    with that word or each alternative in its place: the command opens the file that it names. So is what
    follows a `$( )`, as in `$(git rev-parse --show-cdup).env`."""
    for word in toks:
        for t in (path_form(word), *getattr(word, "given", ()), getattr(word, "tail", "")):
            if not ("/" in t or t.startswith(".") or t.lower() in ("credentials", "token", "kubeconfig")):
                continue
            if is_secret_file(t):
                name = Path(t).name
                if find_pii(name):  # a default is text that the reason need not show
                    name = Path(path_form(word)).name
                deny(
                    "read-secret-file",
                    f"`{named_word(name)}` is a secret file; its contents never enter the context. Use the sample or ask the user for the variable name.",
                )


GH_PUBLISHING = {("pr", "create"), ("pr", "merge"), ("pr", "comment"), ("pr", "review"), ("pr", "edit"),
                 ("issue", "create"), ("issue", "comment"), ("issue", "edit"), ("release", "create"),
                 ("release", "edit"), ("gist", "create"), ("repo", "create")}


def gh_publishes(toks: list[str]) -> tuple[str, str] | None:
    """The two words after `gh` when the command may publish what it is given, else None."""
    if len(toks) < 3 or command_name(toks) != "gh":
        return None
    pair = (path_form(toks[1]), path_form(toks[2]))
    return pair if pair in GH_PUBLISHING or pair[0] == "api" else None


def check_gh(data, toks, message=""):
    """message is the heredoc text that the command reads, as its body."""
    pair = gh_publishes(toks)
    if pair is None:
        return
    if is_subagent(data):
        deny("subagent-no-git", f"`gh {' '.join(pair)}` from a subagent publishes on the user's behalf; only the main session does, after approval.")
    hits = find_pii(" ".join([*toks[3:], message]), data.get("cwd"))
    if hits:
        report_pii(data, pii_detail(f"the `gh {' '.join(pair)}` text", hits))
    if pair in GH_PUBLISHING:
        PENDING_ASK.append(f"gh {' '.join(pair)}")


ECHOES = {"echo", "printf"}


def names_config(targets: list[str]) -> bool:
    return any(text_kind(path_form(t)) is TextKind.CONFIG for t in targets)


def echoed_to_config(commands: list[Command]) -> list[str]:
    """The text of each echo or printf whose output a redirect or a following tee writes to
    a config file: the arguments joined as the command prints them."""
    out = []
    into_config: dict[int, bool] = {}  # by the command that many of them may feed
    for command in commands:
        words = own_words(command.words)
        if command.header or not words or command_name(words) not in ECHOES:
            continue
        written = names_config([words[k + 1] for k in range(len(words) - 1) if words[k] in REDIRECTS])
        if command.pipe_to and not written:
            if id(command.pipe_to) not in into_config:
                sink = own_words(command.pipe_to.words)
                into_config[id(command.pipe_to)] = bool(sink) and command_name(sink) == "tee" and names_config(
                    [w for w in sink[1:] if not w.startswith("-") and w not in REDIRECTS]
                )
            written = into_config[id(command.pipe_to)]
        if not written:
            continue
        args = [w for k, w in enumerate(words[1:], 1) if w not in REDIRECTS and words[k - 1] not in REDIRECTS]
        while args and args[0].startswith("-"):
            args.pop(0)  # echo -e, -n
        text = " ".join(args).replace("\\n", "\n")
        out.append(text)
    return out


def written_pii(bodies: list[tuple[list[str], str]], cwd: str | None) -> list[tuple[str, list[tuple[str, int]]]]:
    """(file name, hits) for each file that a heredoc body with personal data is written to, each distinct
    finding once. Only the name of a file bears on the reading, and only a manifest has one of its own, so
    a body that goes to a thousand files is scanned once."""
    found: list[tuple[str, list[tuple[str, int]]]] = []
    names_of: dict[int, dict[str, str]] = {}  # by target list: how to scan for each name that is not exempt
    seen: set[tuple[object, ...]] = set()
    for targets, body in bodies:
        if id(targets) not in names_of:
            names = dict.fromkeys(Path(target).name for target in targets)
            names_of[id(targets)] = {n: n if n in CONTACT_MANIFESTS else "" for n in names if not pii_exempt(n)}
        names = names_of[id(targets)]
        hits = {scan: find_file_pii(scan, body, cwd) for scan in set(names.values())}
        findings = {scan: (frozenset(kind for kind, _ in h), min(n for _, n in h)) for scan, h in hits.items() if h}
        key = (id(targets), frozenset(findings.items()))
        if findings and key not in seen:
            seen.add(key)
            found += [(name, hits[scan]) for name, scan in names.items() if scan in findings]
    return found


DECLARERS = {"export", "readonly", "declare", "typeset", "local"}


def shell_assignments(commands: list[Command]) -> list[str]:
    """The `NAME=value` words the shell assigns: the leading assignments of each command, also
    after a wrapper such as env, those that start the items of an array, and the arguments of
    export, readonly, declare, typeset and local. The shell reads their values as strings."""
    out: list[str] = []
    for command in commands:
        if command.header and not command.items:
            continue
        end = wrapper_end(command.words)
        out += [word for word in command.words[:end] if SHELL_ASSIGNMENT.match(word)]
        rest = command.words[end:]
        if not rest or Path(rest[0]).name not in DECLARERS:
            continue
        for word in rest[1:]:
            if SHELL_ASSIGNMENT.match(word):
                out.append(word)
            elif not word.startswith("-"):  # declare -x
                break
    return out


def readings(toks: list[str]) -> list[list[str]]:
    """The words of a command and, when an `echo` stands between backticks in it, the words with those
    of the `echo` in its place."""
    printed = [w for tok in toks[1:] for w in getattr(tok, "printed", ()) or (tok,)]
    return [toks, toks[:1] + printed] if printed != toks[1:] else [toks]


def paths_to_add(commands: list[list[str]]) -> list[str]:
    """The paths that the `git add` commands among these name."""
    out: list[str] = []
    for words in commands:
        sub, args = git_parts(words)
        if sub == "add":
            out += added_paths([path_form(a) for a in args])
    return out


def check_bash(data):
    cmd = data["tool_input"].get("command") or ""
    if not cmd.strip():
        return
    # Every word reaches a program as written (NAME=value, --flag=value, -e NAME=value, echo
    # arguments) and message text (git -m, -F - heredocs, gh --body and --title) leaves the
    # machine, so the whole command is data: a bare value is a literal unless it is an
    # expression, whatever fence or backticks surround it.
    hits = find_secrets(cmd, TextKind.DATA)
    if hits:
        deny(
            "write-secret",
            f"the command contains a secret-looking value ({hits[0][0]}). Reference the secret through an environment variable the user set instead.",
        )
    script = read_script(cmd)
    commands = script.commands + script.reread
    # an inline CONCLAVE_* assignment is denied here, before any other check
    judged = [(command, command_words(command)) for command in commands if not command.header]
    # A heredoc body read as text is prose, not filenames; it is still scanned whole for
    # secrets (above) and, when it goes to a file, for pii like the Write tool's content.
    # Commit and PR text from a heredoc is scanned by the git and gh checks below.
    for command, toks in judged:
        check_secret_tokens(toks or command.body)
    for command in commands:
        if command.header:
            check_secret_tokens(command.words)
    # the shell reads an assigned value as a string, as a config file does
    if any(find_secrets(word, TextKind.CONFIG) for word in shell_assignments(commands)):
        deny(
            "write-secret",
            "the command assigns a secret-looking value to a shell variable. Reference the secret through an environment variable the user set instead.",
        )
    check_secret_tokens(script.values)
    kinds: dict[int, set[TextKind | None]] = {}  # what the names of a target list say, once for all its bodies
    for targets, body in script.bodies:
        if id(targets) not in kinds:
            kinds[id(targets)] = {path_kind(t) for t in targets}
        named = kinds[id(targets)]
        if TextKind.CONFIG in named or (None in named and text_kind("", body) is TextKind.CONFIG):
            for name, line in find_secrets(body, TextKind.CONFIG):
                deny(
                    "write-secret",
                    f"the heredoc text contains a secret-looking value ({name}, line {line}). Keep secrets in an ignored file or an environment variable and reference them by name.",
                )
    for text in echoed_to_config(commands):
        for name, _ in find_secrets(text, TextKind.CONFIG):
            deny(
                "write-secret",
                f"the command writes a secret-looking value ({name}) to a config file. Keep secrets in an ignored file or an environment variable and reference them by name.",
            )
    for name, phits in written_pii(script.bodies, data.get("cwd")):
        report_pii(data, pii_detail(f"the heredoc text for `{name}`", phits))
    env_hint = any(name in script.uncommented for name in ("activate", "venv", "VIRTUAL_ENV"))
    read = [(command, readings(toks)) for command, toks in judged]
    # own_words: the denial that command_words makes keeps its place in the order of the checks
    whole = [own_words(command.words) + command.body for command in script.whole]
    named = paths_to_add([words for _, both in read for words in both] + whole)
    staging = Staging(named, data.get("cwd") or os.getcwd())
    for command, both in read:
        op = "|" if command.piped else command.op
        for words in both:
            check_outbound(data, op, words, command.message)
            check_git(data, words, staging, command.message)
            check_gh(data, words, command.message)
            # the pipe of a compound runs only in a shell that takes its script from there
            check_destructive(data, op if command.piped and reads_pipe(command, words) else command.op, words, env_hint)
            check_scope_bash(data, words)
    for command in script.whole:
        toks = command_words(command)
        check_outbound(data, "|" if command.piped else command.op, toks)
        check_git(data, toks, staging)
        check_gh(data, toks)
    check_unread_targets(data, script, judged)


# ---- rules: file tools -------------------------------------------------------------
def check_read(data):
    path = data["tool_input"].get("file_path") or data["tool_input"].get("path") or ""
    if path and is_secret_file(path):
        deny(
            "read-secret-file",
            f"`{Path(path).name}` is a secret file; its contents never enter the context. Use the sample file or ask the user for the variable name.",
        )


def new_text(inp: dict) -> str:
    """The text a file tool writes: Write content, Edit new_string, MultiEdit edits and
    NotebookEdit new_source."""
    parts = [inp.get(k) for k in ("content", "new_string", "new_source")]
    edits = inp.get("edits")
    if isinstance(edits, list):
        parts += [e.get("new_string") for e in edits if isinstance(e, dict)]
    return "\n".join(p for p in parts if isinstance(p, str))


def check_write(data):
    inp = data["tool_input"]
    path = inp.get("file_path") or inp.get("notebook_path") or ""
    content = new_text(inp)
    if path:
        if is_secret_file(path):
            deny(
                "read-secret-file",
                f"`{Path(path).name}` is a secret file; the team does not create or edit credentials. Write a `.sample` and tell the user which variables to set.",
            )
        if under_protected_home(path):
            deny(
                "destructive-command", f"`{path}` is a credential or machine-configuration path in the home directory."
            )
        p = resolve(path, data.get("cwd") or os.getcwd())
        if under_any(p, SYSTEM_PARTS):
            deny("destructive-command", f"`{path}` is under a system directory.")
        if not inside_project(path, data):
            deny(
                "stay-in-project",
                f"`{path}` is outside the project directory. Only the project, temp dirs and the scratchpad are writable.",
            )
    # a markdown cell of a notebook is prose, whatever the notebook's language
    kind = TextKind.FREE if inp.get("cell_type") == "markdown" else text_kind(path, content)
    hits = find_secrets(content, kind)
    if hits:
        name, line = hits[0]
        deny(
            "write-secret",
            f"the content contains a secret-looking value ({name}, line {line} of the new text). Keep secrets in an ignored file or an environment variable and reference them by name.",
        )
    phits = find_file_pii(path, content, data.get("cwd"))
    if phits:
        report_pii(data, pii_detail(f"the new text for `{Path(path).name}`", phits))


def check_webfetch(data):
    url = data["tool_input"].get("url") or ""
    if find_secrets(url, TextKind.OUTBOUND):
        deny("send-data-out", "the URL carries a credential-looking value.")
    hits = find_pii(url, data.get("cwd"))
    if hits:
        report_pii(data, pii_detail("the WebFetch URL", hits))


# ---- modes -------------------------------------------------------------------------
def mode_pre(data):
    tool = data.get("tool_name", "")
    if tool == "Bash":
        check_bash(data)
    elif tool in ("Read", "Grep", "Glob", "NotebookRead"):
        check_read(data)
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        check_write(data)
    elif tool == "WebFetch":
        check_webfetch(data)
    # Every check has run and none denied: emit the asks, as one object.
    reasons = []
    if PENDING_PII:
        findings = " ".join(dict.fromkeys(PENDING_PII))
        reasons.append(
            f"Conclave rule [pii]: {findings} Confirm only if this is intended; otherwise use "
            f"{PII_PLACEHOLDER}, or add a public contact to CONCLAVE_PII_ALLOW."
        )
    if PENDING_UNREADABLE:
        distinct = list(dict.fromkeys(PENDING_UNREADABLE))
        findings = " ".join(distinct[:5]) + (f" and {len(distinct) - 5} more commands." if len(distinct) > 5 else "")
        reasons.append(
            f"Conclave rule [destructive-command]: {findings} Approve only if you know what each of these "
            "expands to; otherwise have the path written out in full."
        )
    if PENDING_ASK and "commit-approval" not in ALLOW and "all" not in ALLOW:
        actions = ", ".join(dict.fromkeys(PENDING_ASK))
        reasons.append(f"Conclave rule [commit-approval]: {actions} needs your explicit approval.")
    if reasons:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": " ".join(reasons),
            }
        }))


def redact_any(obj, kind: TextKind = TextKind.FREE, layout: Layout | None = None):
    total = 0
    if isinstance(obj, str):
        new, n = redact(obj, kind, layout)
        return new, n
    if isinstance(obj, list):
        out = []
        for item in obj:
            new, n = redact_any(item, kind, layout)
            out.append(new)
            total += n
        return out, total
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            new, n = redact_any(v, kind, layout)
            out[k] = new
            total += n
        return out, total
    return obj, 0


def named_files(words: list[str]) -> list[str]:
    """The file names a command line may show: each word, the path after a `REV:` or an
    `--opt=`, so `git show HEAD:app.ini` and `--file=app.ini` count."""
    names = []
    for w in words:
        if w.startswith("-") and "=" not in w:
            continue
        names += [w, w.rsplit(":", 1)[-1], w.split("=", 1)[-1]]
    return names


def config_or_free(files: list[str]) -> TextKind:
    """Config when one of files is a config file, else free text."""
    return TextKind.CONFIG if any(text_kind(f) is TextKind.CONFIG for f in files) else TextKind.FREE


# Commands whose output is environment variables or stored configuration: the head alone,
# or the head with one of these subcommands.
ENV_DUMP_HEADS = {"set", "export", "declare", "typeset"}
ENV_DUMP_FLAGS = {"-p", "-x", "-px", "-xp"}
ENV_DUMP_SUBCOMMANDS = {
    "heroku": {"config"},
    "docker": {"inspect"},
    "podman": {"inspect"},
    "kubectl": {"describe", "get"},
    "vault": {"kv", "read"},
    "doppler": {"secrets"},
    "systemctl": {"show", "show-environment"},
}
COMPOSE_TOOLS = {"docker", "podman"}
# Commands whose output provably comes from the files they name: cat, head, tail, nl and
# sed -n print them; grep prints a location before each line; diff and git print a `+++`
# header before each file. The options of head, tail and sed that take a value.
SHOW_TOOLS = {"cat", "head", "tail", "sed", "nl"}
VALUE_OPTIONS = {
    "head": {"-n", "-c", "--lines", "--bytes"},
    "tail": {"-n", "-c", "--lines", "--bytes"},
    "sed": {"-e", "-f", "-l", "--expression", "--file", "--line-length"},
}
SED_SCRIPT_OPTIONS = ("-e", "-f", "--expression", "--file")
SED_QUIET = re.compile(r"-[A-Za-z]*n[A-Za-z]*|--quiet|--silent")
GREP_TOOLS = {"grep", "egrep", "fgrep", "rg", "ag", "ack"}
GIT_PATCH_SUBS = {"diff", "show", "log", "format-patch", "stash"}
# What may follow grep or diff in a pipeline and still print its lines as they were.
OUTPUT_FILTERS = {"head", "tail", "sort", "uniq", "grep", "egrep", "fgrep", "rg", "cat", "less", "more"}
PATCH_SUFFIXES = {".diff", ".patch"}


def simple_commands(words: list[str]) -> list[list[str]]:
    """words split at the shell operators."""
    commands: list[list[str]] = [[]]
    for w in words:
        if w in OPERATORS:
            commands.append([])
        else:
            commands[-1].append(w)
    return [c for c in commands if c]


def unwrapped(words: list[str], wrappers: set[str]) -> list[str]:
    """words after the leading assignments, options and wrappers (sudo, nice -n): the
    command and its arguments. Unlike strip_wrappers it never denies."""
    i = 0
    while i < len(words) and (ASSIGNMENT.match(words[i]) or words[i].startswith("-") or Path(words[i]).name in wrappers):
        i += 1
    return words[i:]


def shows_environment(words: list[str]) -> bool:
    """True when a simple command prints environment variables or stored configuration: env
    or printenv run on its own (also as the last word, after ssh, docker exec or kubectl
    exec), set, export, declare, heroku config, docker inspect, docker compose config,
    kubectl describe or get, vault kv or read, doppler secrets, systemctl show."""
    rest = unwrapped(words, WRAPPERS - {"env"})
    if not rest:
        return False
    head = Path(rest[0]).name
    if head in ENV_DUMP_HEADS:
        return all(w in ENV_DUMP_FLAGS for w in rest[1:])  # set, export -p; not set -e
    if "printenv" in rest or Path(rest[-1]).name == "env":
        return True
    sub = next((w for w in rest[1:] if not w.startswith("-")), "")
    if head == "docker-compose" or (head in COMPOSE_TOOLS and sub == "compose"):
        return "config" in rest
    return sub.split(":", 1)[0] in ENV_DUMP_SUBCOMMANDS.get(head, set())


def shown_files(head: str, args: list[str]) -> list[str]:
    """The files cat, head, tail, nl or sed -n print, or [] when the command may print
    something else (sed without -n). A sed script given as the first argument is not one."""
    if head == "sed" and not any(SED_QUIET.fullmatch(a) for a in args):
        return []
    script = head == "sed" and not any(a.startswith(SED_SCRIPT_OPTIONS) for a in args)
    files: list[str] = []
    value = False
    for a in args:
        if value:
            value = False
        elif a.startswith("-") and a != "-":
            value = a in VALUE_OPTIONS.get(head, set())
        elif script:
            script = False
        else:
            files.append(a)
    return files


def output_reading(data: dict) -> tuple[TextKind, Layout | None]:
    """How to read a tool result, from where it comes from: (kind, layout).

    A Read has the kind of its file, a patch file the kinds its `+++` headers name. Grep
    output, and that of a Bash grep, has the kind of the file each location names. diff
    and git diff/show/log output has the kind of the file each `+++` header names. cat,
    head, tail, nl or sed -n of source files alone is source, head or tail of several files
    has the kind each `==> f <==` header names. A command that prints the environment or
    stored configuration (shows_environment), or that names a config file, is config.
    Everything else is free text."""
    inp = data.get("tool_input") or {}
    tool = data.get("tool_name")
    if tool == "Read":
        path = inp.get("file_path") or ""
        if Path(path).suffix.lower() in PATCH_SUFFIXES:
            return TextKind.FREE, diff_layout
        return (text_kind(path) if path else TextKind.FREE), None
    if tool == "Grep":
        return config_or_free([f for f in (inp.get("path"), inp.get("glob")) if isinstance(f, str) and f]), grep_layout
    if tool != "Bash":
        return TextKind.FREE, None
    # read with tokenize, not command_words or strip_wrappers: those deny, a PreToolUse step
    words = tokenize(inp.get("command") or "")
    commands = simple_commands(words)
    if any(shows_environment(c) for c in commands):
        return TextKind.CONFIG, None
    kind = config_or_free(named_files(words))
    commands = [c for c in (unwrapped(c, WRAPPERS) for c in commands) if c]
    if not commands:
        return kind, None
    first, rest = commands[0], commands[1:]
    head, sub = Path(first[0]).name, git_parts(first)[0]
    filtered = all(Path(c[0]).name in OUTPUT_FILTERS for c in rest)
    if (head in GREP_TOOLS or sub == "grep") and filtered:
        return kind, grep_layout
    if (head == "diff" or sub in GIT_PATCH_SUBS) and filtered:
        return kind, diff_layout
    files = shown_files(head, first[1:]) if head in SHOW_TOOLS and not rest else []
    if head in ("head", "tail") and len(files) > 1:
        return kind, head_layout
    if files and all(text_kind(f) is TextKind.SOURCE for f in files):
        return TextKind.SOURCE, None
    return kind, None


def mode_post(data):
    resp = data.get("tool_response")
    if resp is None:
        return
    new, n = redact_any(resp, *output_reading(data))
    if n:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "updatedToolOutput": new,
                        "additionalContext": f"Conclave guardrail redacted {n} secret-looking value(s) from this tool result. Do not try to recover or reconstruct them.",
                    }
                }
            )
        )


def mode_stop(data):
    if data.get("stop_hook_active"):
        return
    text = data.get("last_assistant_message") or ""
    # prose, with its fenced blocks and code spans read as code
    hits = find_secrets(text, TextKind.FREE, markdown_layout)
    if hits:
        names = ", ".join(sorted({h[0] for h in hits}))
        print(
            json.dumps(
                {
                    "decision": "block",
                    "reason": f"Conclave guardrail [no-secret-in-output]: the final message contains what looks like a secret ({names}). Rewrite it without the value: say where the secret lives and how to set it, never what it is. Then stop.",
                }
            )
        )


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError) as e:
        print(f"Conclave guardrail: could not read hook input ({e}); allowing.", file=sys.stderr)
        return
    if "no-guard" in ALLOW or "all" in ALLOW:
        return
    if mode == "pre":
        mode_pre(data)
    elif mode == "post":
        mode_post(data)
    elif mode == "stop":
        mode_stop(data)


if __name__ == "__main__":
    main()
