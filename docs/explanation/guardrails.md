# Guardrails (`hooks/`)

`hooks/hooks.json` registers `hooks/launch.py`, which [starts `hooks/guard.py`](#starting-a-hook),
on PreToolUse, PostToolUse, SubagentStop and Stop, for the tools listed under
[Hook commands](../reference/guardrails.md#hook-commands). A PreToolUse deny is exit code 2
with the reason on stderr: `Conclave guardrail [rule]: detail`. PostToolUse returns `updatedToolOutput` with secret-looking values redacted.
Stop and SubagentStop return `decision: block` once (never when `stop_hook_active`).

Facts the design rests on: a plugin cannot ship permission rules, so hooks are the only
enforcement it has; plugin hooks fire inside subagents with `agent_id` and `agent_type`
set, which is how `subagent-no-git` tells a subagent from the main session; no hook sees
assistant text before it is shown, so the output rule works on hand-backs and final
messages, not on streaming text. Bash rules [read the command text](#reading-a-command-text)
as bash would and judge every command they find in it, which is a tripwire, not a boundary.

Secret rules match a literal value, never a key name or a code expression. Known-prefix
tokens match anywhere; a bare value after a credential key is a secret unless it is
syntactically an expression (call, member path, index, environment lookup, template
placeholder) or, in the code of a source file, a plain identifier. The text kind comes
from where the text comes from, never its shape (`TextKind` in `guard.py`): source
(language extension or interpreter shebang), config (env, ini, toml, yaml, json, shell,
Dockerfile, systemd: lookups and placeholders only), data (the words of a Bash command),
outbound (curl arguments, WebFetch URLs) and free (prose, documents, tool output). A key
inside a string, docstring, template literal, raw string or comment of a source file
(`source_inert_spans`) is data: only expressions and placeholders pass. Outside source
text a member path or call with a random-looking name (`random_name`) is a literal, an
operator after a value never makes it an expression, and in free and config text a value
may sit on the next line (`loose_value`) and `=>` separates key and value. In a final
message inline code and unlabelled or programming-language fences are source (`fence_kind`),
fences labelled with a config or shell format take that kind (`hcl`, `nginx`, `xml`,
`http`, `properties` and `dockerfile` among them), and `text`/`log`/`output`, `diff`,
`patch` and unknown labels are free, as is a fence left open to the end. Secrets always
deny, redact or refuse; they are never asked about.

Three rules can ask instead of denying. `commit-approval` returns `permissionDecision: ask` for
commit, push, tag and publishing `gh` commands from the main session, collected during
the checks and emitted only when no other rule denied the same call; in a headless run
the ask resolves to not approved. `pii` guards personal or identifiable values in what
is written, staged, committed, published or sent, never in what is read or shown to the
user in the session: from the main session a hit asks, naming the kind and location but
not the value, so the developer confirms the change is intended; from a subagent
(`agent_id` set, which cannot carry the prompt) it denies, as `subagent-no-git` does.

`destructive-command` denies what it can judge and asks about what it cannot read. A target
of a removal, or of a recursive `chmod`, `chown` or `chgrp`, may hold a variable or a
substitution whose value only the shell that runs the command will have. The hook replaces
only the names it already trusts for written paths (`$HOME`, `$PWD`, the temp variables),
with its own values. For anything else only the person who knows the value can say whether
the call is safe, so the main session asks them. A subagent cannot carry the prompt: it is
denied, and either writes the path out or hands the command back to the main session. In a
headless run the ask resolves to not approved.

```mermaid
flowchart TD
    word["target word"] --> written{"violation as written?"}
    written -->|yes| deny["deny"]
    written -->|no| replace["replace $HOME, $PWD, temp variables"]
    replace --> judged{"violation once replaced?"}
    judged -->|yes| deny
    judged -->|no| readable{"can be read?"}
    readable -->|yes| pass["pass"]
    readable -->|no| sub{"subagent?"}
    sub -->|yes| deny
    sub -->|no| ask["ask"]
```

Both tests for a violation come before the one that can end in a prompt.

Rules and overrides are listed in the [guardrail reference](../reference/guardrails.md); the rule names are stable because
`CONCLAVE_ALLOW` refers to them. Adding a rule: a `check_*` function in `guard.py`, a
`deny("<rule>", ...)` call with a reason that never contains the matched value, cases
in `test_guard.py`, a row in that reference's table.

## Starting a hook

Every guarded tool call starts a new Python process, and Python keeps no bytecode cache for a
file it runs as a script: run directly, `guard.py` is compiled again on each call, about half of
the time a start takes. `launch.py` loads it as a module instead, so it is compiled once, into
`hooks/__pycache__/`, and again when its size or modification time changes. That holds where
the cache can be written: where it cannot, and no usable one is there, `guard.py` is compiled on
every start, at the cost of a direct run. When the launcher
was added, the median of 30 `pre` starts on one machine went from 117 ms to 55 ms. It hands the
call to the `main()` of `guard.py`, so modes, input and answers are those of `guard.py`, and
`python3 -I guard.py <mode>` still works.

The cache must not decide whether a call is judged. An absent, outdated or unwritable one is
handled by Python itself. A damaged one is not always: the hook can then end with an error, and
such a hook blocks nothing. So the launcher falls back to the source:

```mermaid
flowchart TD
    start["launch.py"] --> cached{"main() of guard.py loaded through the cache?"}
    cached -->|yes| run["main()"]
    cached -->|"no: an exception"| drop["remove the cache file"]
    drop --> source{"loads from source, cache not read?"}
    source -->|yes| run
    source -->|no| error["Python traceback, exit 1"]
```

The fallback covers loading only; `main()` runs once, outside it.

Python keeps no checksum of the code in a cache, so damage that still loads and runs is not
detected. That code can answer differently from the source, end with an error or crash the
interpreter, at each start, until the cache is deleted or `guard.py` changes. This gap is
accepted: a checksum of the cached code would close it and is not built.

A `guard.py` that cannot be compiled ends with Python's traceback and exit code 1, as a direct
run does: the launcher adds no verdict of its own. When the body of `guard.py` itself raises,
it has run twice before the error is reported. A traceback from such a failure, or from a
`main()` that raises, also holds the launcher's frames, so its text differs from a direct run's.

## Reading a command text

A rule can only judge a command it has found. One scanner of the raw text (`read_script`
in `guard.py`) finds the commands and makes their words in the same walk, so the reader
that ends a command is the one that decides what its words are. With one reader to split
and another to make words, a text they read differently leaves a command judged by no
rule, or judged with the words of the next line.

No value is followed (assignment, `for` list, function call): a target that names a
variable set that way cannot be read, and the rule says so instead of guessing. A `cd` is
not followed either, and raises no prompt: a relative path and `$PWD` are judged against
the directory of the call.

A heredoc can hold prose, a script or data, so what reads it decides:

```mermaid
flowchart TD
    body["heredoc body"] --> shell{"a shell reads it?"}
    shell -->|yes| script["script: its commands are judged"]
    shell -->|no| sink{"only cat, tee, git or gh message, at the top level?"}
    sink -->|no| data["words judged as arguments"]
    sink -->|yes| expands{"unquoted delimiter, with $ or backtick?"}
    expands -->|no| text["text: no command, no file name"]
    expands -->|yes| data
```

Text takes all three: a reader that only shows, writes or sends the body, at the top
level, and a body the shell leaves as written. In any other body that no shell reads, the
words are judged, and the substitutions of an unquoted one are judged as commands. The
secret scan of the whole text reads every body, whichever way it goes.

A body fed to another program is neither prose nor shell. Reading its lines as bash would
deny a patch or a Python program for what it merely contains, and dropping it would lose
the checks on a request body. So its words are arguments of that program, and what the
program runs from them is not seen.

In a text the scanner cannot follow, such as one with an unclosed quote, the commands
before the one that holds the opener are read normally, since the shell may run those
lines. From that command on the text is read flat, so nothing hides behind the quote. The
price is a denial now and then on a text the shell
would refuse. It raises no prompt of its own: the rules judge what the flat reading
finds. A fault inside the scanner takes the same path, because a hook that raises blocks
nothing.

The cost of finding more commands is more prompts and subagent denials: a commit on the
third line of a script asks, and `for f in a b; do rm -f "$f"; done` prompts because `$f`
is not followed. The [limits](../reference/guardrails.md#limits-to-know) list what is
still not found.
