# Guardrails

The plugin ships hooks the harness runs on every tool call, in the main session and in
every subagent. They block outright, with the rule name and the reason, and never echo a
matched value; `commit-approval` asks first instead, and so do `pii` and, for a target it
cannot read, `destructive-command` when the call comes from the main session. Overrides come only from the environment Claude Code was started
with (`CONCLAVE_ALLOW=rule,rule`, `CONCLAVE_ALLOWED_HOSTS=host,host`,
`CONCLAVE_PII_ALLOW=value,value`); an inline
`CONCLAVE_*=` assignment on a command is itself denied.

| Rule | Blocks |
|---|---|
| `read-secret-file` | Read, Grep, Glob, Edit, Write and shell access to `.env*`, keys, certificates, credential files, `~/.ssh`, `~/.aws`, `~/.config/gh` and the like (`.env.sample` and friends stay allowed); a [text heredoc body](#what-a-command-of-a-text-is) is not read for filenames, and a redirect target after it is still a path |
| `write-secret` | Write/Edit content or a shell command carrying a private key, cloud, GitHub, Slack, Stripe, OpenAI/Anthropic, JWT or connection-string credential, or a real-looking `password=`/`token=` literal (a quoted value, or a bare one that is not an expression); a key name or a code expression alone never matches |
| `commit-secret` | `git add` or `git commit` with a secret file or secret content staged |
| `send-data-out` | request bodies, uploads, pipes into `curl`/`wget`, `scp`/`rsync`/`nc` to hosts outside localhost, private ranges and `CONCLAVE_ALLOWED_HOSTS`; any request carrying a literal credential (curl arguments and WebFetch URLs are read as outbound text: only a call, member path, index, environment lookup or placeholder passes) |
| `subagent-no-git` | `git commit`, `push` or `tag` from a subagent |
| `protect-history` | push to the default branch, force or delete pushes, `reset --hard`, amend or rebase of pushed commits, `branch -D`, reflog or gc pruning |
| `destructive-command` | denied: a removal (`rm`, `rmdir`, `shred`, `unlink`) of the project root, its git directory or a path outside the project (temp dirs and `~/.claude` are allowed), a recursive `chmod`, `chown` or `chgrp` on the project root, the home directory or outside the project, mode `777`, `su`, `git clean -f`, wholesale `checkout --`/`restore .` (the command behind `sudo` or `doas` is judged, and `sudo` itself is not denied), `stash drop`, `git config --global`, global package installs, writes to home config or system directories, piping downloads into a shell. A target of those removals and recursive changes is judged as written, then with `$HOME`, `$PWD`, `$TMPDIR`, `$TMP` and `$TEMP` (bare or braced) replaced by the values the hook trusts. Prompts in the main session, denied from a subagent: a target that still cannot be read, because it holds another expansion (`$X`, `${HOME:?}`, `$( )`, backticks, `<( )`), because it holds one of the five names and the same text assigns that name or refers to it with a quote or backslash inside, outside a comment (as in `TMPDIR=/tmp/a; rm -rf $TMPDIR/x`), because it holds a temp variable the hook does not hold as an absolute path, or because a replaced value holds a space or a glob character, stands in a brace expansion or between unpaired quotes, or makes a path over 4096 characters. A violation in the written text, as in `rm -rf /srv/$X`, stays a denial, and any denial in the same call wins over the prompt |
| `stay-in-project` | Write/Edit or a writing shell command outside the project directory (temp dirs, the scratchpad and `~/.claude` are allowed) |
| `no-secret-in-output` | a subagent hand-back or a final message that contains a secret-looking value; the author is sent back to rewrite it (inline code spans and unlabelled or language-labelled fences count as source, so illustrative code passes; see below) |
| `commit-approval` | nothing is blocked: `git commit`, `push`, `tag` and publishing `gh` commands (pr, issue, release, gist) from the main session always raise a permission prompt, even in auto mode; set `CONCLAVE_ALLOW=commit-approval` when you want the session to commit on its own |
| `pii` | personal or identifiable information in written files, staged changes, commit messages, `gh` text or data sent out: email addresses, phone numbers, home-directory paths naming a user, card, IBAN or national id numbers, and this machine's own git name, git email and home path. Placeholders (`user@example.com`, `/home/user`, `noreply` addresses) pass; `LICENSE`, `AUTHORS`, `CODEOWNERS` and similar files are exempt, and so are the author, maintainer, contributor and owner fields of `plugin.json`, `marketplace.json`, `package.json`, `pyproject.toml` and `Cargo.toml` (an email or the git identity there is a public contact; any other personal data in those files still blocks); a public contact goes in `CONCLAVE_PII_ALLOW`. The main session gets a permission prompt naming the kind and location (never the value), so you confirm the change is intended; a subagent is denied, as it cannot carry the prompt; if the same call also breaks a deny rule, the deny wins |

Each rule serves an article of the [constitution](constitution.md), and the
[register](constitution.md#register) lists what it does not see.

## Overrides

| Value | Lifts |
|---|---|
| `CONCLAVE_ALLOW=<rule>,...` | the named rules, with a notice on stderr when one would have denied. `no-secret-in-output` is not lifted by its own name |
| `CONCLAVE_ALLOW=all` or `no-guard` | every check of the hooks, the final-message refusal and the redaction of tool results included, with no notice |
| `CONCLAVE_ALLOWED_HOSTS=<host>,...` | adds hosts, with their subdomains, that `send-data-out` allows; a literal credential is still denied |
| `CONCLAVE_PII_ALLOW=<value>,...` | email addresses, phone numbers, home directories and the local git name or email that `pii` accepts; card, bank account and national id numbers are still reported. A home directory is listed in its Linux form, and the session user's own in both forms when it has another |

## Hook commands

`hooks/hooks.json` runs `python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/launch.py" <mode>`. The hook's
JSON comes on stdin; the exit code, stdout and stderr are those of `guard.py`, except that a
Python traceback on stderr also holds the launcher's frames.

| Mode | Events | Matched tools | Timeout |
|---|---|---|---|
| `pre` (the default with no argument) | PreToolUse | Bash, Read, Grep, Glob, NotebookRead, Write, Edit, MultiEdit, NotebookEdit, WebFetch | 20 s |
| `post` | PostToolUse | Bash, Read, Grep | 10 s |
| `stop` | SubagentStop, Stop | | 10 s |

The launcher keeps the compiled `guard.py` in `hooks/__pycache__/` under the plugin directory.
A damaged cache that still loads and runs is not detected: if a hook answers wrongly or fails at
each start, delete that directory. [Starting a hook](../explanation/guardrails.md#starting-a-hook)
says what else the cache can and cannot affect.

## What a command of a text is

The Bash rules read the text of a call with the grammar of bash, POSIX sh being its
subset. Each command they find is judged once, by every Bash rule, with its own words.

| In the text | What is judged |
|---|---|
| a newline, or an operator (`;`, `&&`, `\|\|`, `\|`, `\|&`, `&`), glued or not | it ends a command. After `&&`, `\|\|`, `\|` or `\|&` at the end of a line, the command goes on with the next line; `;` and `&` there end it. A backslash-newline joins two lines. A quoted or escaped operator is a word |
| a reserved word (`then`, `do`, `else`, `{`, `!`, `coproc` and the like) | a command starts after it. The words of a `for` or `select` list, a `case` pattern, an array, `[[ ]]` and `(( ))` are not commands |
| a function definition | the body is judged where it is defined, called or not |
| `$( )`, backticks, `<( )`, `>( )` | the commands inside. Between double quotes only `$( )` and backticks are substitutions: `<( )` and `>( )` are plain text there, as in bash. The words after a substitution stay arguments of the command that holds it |
| `bash -c`, any shell option cluster that holds `c` (as in `sh -ec`) and `eval` | the script, three levels of scripts deep |
| a pipe into a group, subshell or loop | its commands receive the pipe |
| a redirection in front of a command | the command behind it |
| a heredoc that is only shown, written or taken as a message (`cat`, `tee`, `git commit -F -`, `gh --body-file -`), outside any compound and with no other program in its pipeline | text, which holds no command and no file name, if the delimiter is quoted or the body holds no `$` or backtick. An unquoted body that holds either is not text: its substitutions are judged as commands, and its words as file names and arguments |
| a heredoc that a shell reads, directly, through a pipe, or through `"$(cat <<'EOF' ... )"` given to a shell or `eval` | a script: its commands are judged |
| a heredoc fed to any other program | the arguments of that program: no line of it is a command |
| the word of a `${NAME:-word}` | `read-secret-file` judges it as if written out, so `cat ${K:-.env}` is denied. In a script that a shell or `eval` runs, it is read as part of the script |
| a `#` comment | nothing, except by the scan of the whole text for secrets. In the flat part of a text that cannot be followed (next row), a comment is read as words and judged |
| a text that cannot be followed, such as an unclosed quote | read flat from the command that holds the opener: each line and operator starts a command |

A commit, push or removal is therefore judged on a later line and inside a compound,
as in these calls:

| Call | Main session | Subagent |
|---|---|---|
| `git commit -m x` on the second line, inside `$( )`, or after `2>/dev/null` | asks `commit-approval` | denied `subagent-no-git` |
| `git push --force origin main` on a later line | denied `protect-history` | denied |
| `for f in a b; do rm -f "$f"; done` | asks `destructive-command` | denied |
| `rm -rf /opt/x` in the body of `bash <<'EOF'` | denied `destructive-command` | denied |
| a note that names `.env`, written with `cat <<'EOF'` inside an `if`, a loop or a function | denied `read-secret-file` | denied |

## Limits to know

The five rules below share one limit: they parse the text of one call, so a command or a
text written in a form the parser does not recognise passes. It is a tripwire against
mistakes, not a boundary. The [register](constitution.md#register) holds the limits of
every rule.

### `destructive-command`: what is removed or changed

| Limit | Why it matters |
|---|---|
| A deletion made by a script or by a program other than the shell's removal commands, or a removal command run through `find -exec` or `xargs` | it is not seen: `find . -exec rm -rf /opt/x {} +` and `xargs rm -rf /opt/x` pass |
| Only `$HOME`, `$PWD`, `$TMPDIR`, `$TMP` and `$TEMP`, bare or braced, are replaced, with the values of the hook's environment and the directory of the call | where the shell that runs the command holds another value, the path judged is not the one removed. A temp variable the hook does not hold as an absolute path cannot be read |
| A `cd` in the same text is not followed | `cd /opt && rm -rf $PWD/x` passes, and `cd build && rm -rf $PWD` is denied as the project root |
| `export NAME` without a value, `read`, `unset`, `printf -v`, `for NAME in` and a quoted assignment such as `export TMP'DIR'=/x` do not withdraw the trust in one of those five names | the target is still judged by the hook's value. `NAME=`, `NAME+=`, `${NAME:=value}` and a reference with a quote or a backslash inside the name, outside a comment, do withdraw it |
| Nothing is followed: no assignment, `for` variable or `mktemp` result | such a target prompts in the main session and is denied from a subagent, as in `tmp=$(mktemp -d); rm -rf "$tmp"`. A loop over `/` and `/opt` that removes its variable prompts and is not denied for `/` |
| A glob, a brace expansion, `~-` and `~+` are read as written | `rm -rf .*`, which the shell matches against `.git`, passes, and so does `rm -rf ./{a,.git}`. A word with a replaced variable inside or after `{` cannot be read and prompts |
| A recursive permission or owner change does not judge a path that starts with `/`, `.` or a digit, directly or after only the letters `u`, `g`, `o`, `a` | the word is read as a mode: `.`, `a/..`, `go/..` and an absolute path outside the project pass, and `./$X` raises no prompt |
| Mode 777 written another way, such as `0777` or `a+rwx` | it passes |
| `sudo` and `doas` are taken off and the command behind them is judged | `sudo ls` passes |
| A removal behind a wrapper option whose value is a separate word, unless every such value is an unquoted `$( )` | `nice -n 5 rm -rf /opt/x`, `sudo -u root rm -rf /opt/x`, `sudo -u $USER rm -rf /opt/x`, `sudo -u "$(id -un)" rm -rf /opt/x` and `sudo -u a -g $(x) rm -rf /opt/x` pass, while `sudo -u $(id -un) rm -rf /opt/x` and `sudo -u $(id -un) -g $(id -gn) rm -rf /opt/x` are denied. For `timeout`, a value that starts with a digit is taken off too, so `timeout -k 5 10 rm -rf /opt/x` is denied |
| A wrapper that a substitution names, followed by an option | `$(command -v sudo) -n rm -rf /opt/x` passes |
| `$*`, `$@` or a positional parameter without braces, glued to a substitution in front of a command | it is taken for the command name: `$1$(x) rm -rf /opt/x`, `$*$(x) rm -rf /opt/x` and `env $1$(x) rm -rf /opt/x` pass. `${1}$(x) rm -rf /opt/x` is denied |
| A redirection in front of a command to a file whose name starts with a dash | it hides the command: `>-a rm -rf /opt/x` and `>-$(x) rm -rf /opt/x` pass, while `>out rm -rf /opt/x` is denied |
| A checkout or restore of named files or of a subdirectory | it discards the uncommitted changes there, which `no-destruction` forbids an agent: `git checkout -- src/app.py` passes |
| A checkout, switch or restore that discards the whole tree without naming it, or names it beside `--staged` | `git checkout -f`, `git switch --discard-changes main` and `git restore --staged --worktree .` pass |
| The message that denies a checkout or restore of the whole tree suggests naming the file | it is addressed to the user: a checkout of a named file passes and still discards work, and an agent takes back its own edit by another edit |
| An override set with `export` or `declare -x` is not denied | it changes nothing for the running session, but the attempt goes unseen |
| A write to the harness's own settings files is not denied, from a subagent either | a setting there can carry an override into a later session |

### `destructive-command`: how a command text is read

These also hold for `commit-approval` and `subagent-no-git`.

| Limit | Why it matters |
|---|---|
| A call of a function is not followed | what a function defined in another file does is not seen. A function body is judged where the text defines it, called or not |
| A heredoc body given to a function is not read as a script | a removal in the body of `f() { bash; }; f <<'EOF'` passes |
| A heredoc body fed to a program other than `cat`, `tee`, a git or gh message read from stdin, or a shell, also a shell named behind another command as in `ssh host bash` | it is read as that program's arguments, so what `python3 -`, `ssh` or `xargs rm` run from it is not seen. Only a substitution in a body with an unquoted delimiter is judged as a command |
| The words of such a body are judged as arguments | a host named in the prose of a body sent with `curl -d @-` is judged as a host of the request, and `send-data-out` can deny the call |
| A body given to a shell that also names a script file is read as a script, although it is that file's input | `rm -rf /opt/x` in the body of `bash build.sh <<'EOF'` is denied, and `git commit` there prompts, or is denied from a subagent |
| A text that cannot be followed (an unclosed quote, substitution or parenthesis, nesting past a fixed bound, a heredoc without a sure end) is read flat from the command that holds the opener | a word there can be denied although the shell would refuse the text or never run it. The flat part is also read as if a newline were a blank: `rm -f out.log 'x` followed by a line `cd $HOME` is denied |
| Scripts inside scripts are read three levels deep (`bash -c`, `eval`, a heredoc fed to a shell) | a deeper one is not read: `eval eval eval eval rm -rf /opt/x` passes |
| A text heredoc body holds no file name. It is a note or message at the top level with every stage of its pipeline `cat`, `tee`, git or gh, or the `"$(cat <<'EOF' ... )"` value of a git or gh message option there | a credential file named in such a note passes `read-secret-file` |
| Any other body of `cat`, `tee`, git or gh is not text, save the double-quoted form of the next row and a body that a shell reads | its words are judged, so a note that names a credential file is denied: inside a loop, `if`, function, group, `bash -c` or unquoted substitution, piped to another program, with an unquoted delimiter and a `$` or backtick, or a message given to git after an option such as `-c`, to gh after an option in front of its subcommand, or to either beside an editor option or a variable assignment |
| The body of a `"$(cat <<'EOF' ... )"` used as an argument or assigned value, not as the script of a shell or `eval`, is one word while its double quotes pair | `.env` alone in it is denied by `read-secret-file`, and the same name within a sentence or a line of code is not seen |
| A text written for fish, or with forms only zsh has, such as `=( )` and glob qualifiers | it is read as bash would read it |
| A here-string fed to a shell is not read as a script | `bash <<< 'rm -rf /opt/x'` passes |
| A heredoc body given to `.` or `source` through `/dev/stdin` is not read as a script | a removal in it passes. One that a pipe brings there is read |
| The output of a substitution given to a shell or `eval` is read only when the substitution holds a heredoc | any other output is not read, whether it holds a removal, a commit, a push or a request that sends data: `bash -c "$(cat build.sh)"`, `eval "$(printf ...)"` and `bash <(printf ...)` pass |
| A script kept in a variable is not read and raises no prompt | `s='rm -rf /opt/x'; bash -c "$s"` passes, as does `s=$(cat <<'EOF' ... ); bash -c "$s"` |
| A heredoc body for a shell named only by a substitution, or by a variable other than `$SHELL` and `$BASH`, behind the words of another command, is data | a removal passes in the body of `ssh h $sh <<'EOF'`, `docker exec -i c $sh <<'EOF'`, `setsid $sh -s a <<'EOF'`, `timeout -s KILL 5 $sh <<'EOF'` or `ssh h "$(command -v bash)" <<'EOF'`. It is read for `ssh h bash`, `nice -n 5 $sh` and `timeout 5 $sh` |
| A loop places a line of its heredoc among the arguments of a command in the text for `eval` or `bash -c` | the body is data: with `eval "git branch $b"`, a body line `a && git push --force origin main` passes. It is a script where the line stands where a command starts, as in `eval "$b"` or `eval "cd a && $b"` |
| A `$[` between double quotes is read as bash reads it, where a POSIX sh such as dash ends the string at the next quote | a removal that dash runs passes in three places: inside a substitution on a line of a heredoc body with an unquoted delimiter, as in the body line `$(echo "a $[" ; rm -rf /opt/x ; echo "]")`; on such a line given to a shell that a script starts; and between the escaped quotes of a nested script. Directly in the text of `sh -c '...'` it is denied |

### `read-secret-file`

| Limit | Why it matters |
|---|---|
| In a shell command, a bare file name with no slash and no leading dot is checked only for a few names | a key file named alone in the current directory passes |
| The pattern and the file filter of a search are not read | only the path it searches is judged |
| A symbolic link with an ordinary name that leads to a credential file | a path is judged as written and the link is not followed, so it is read or written like any other file |
| A negated pattern `!( )` names no file | a doubled negation is not seen: `cat !(!(.env))` passes |
| A word with unquoted substitutions is judged whole and again as the text behind the last one | `cat $(x).env.$(y)` passes, while `cat $(x).env`, `cat .env.$(y)` and `cat $(x)/.env.$(y)` are denied |

### `send-data-out`

| Limit | Why it matters |
|---|---|
| A request made from a script or through a tool the hooks do not match | it is not seen |
| A download that carries no literal credential and reads no pipe is not judged | it passes whatever its host |
| A request written directly in a pipe, or in a loop, group or subshell that reads one, is judged as sending data | `cat urls.txt \| while read u; do curl -O files.test/a; done` is denied for a host that is not allowed, although it only downloads. A request inside a substitution or a `bash -c` in such a loop passes |

### `commit-approval` and `subagent-no-git`

"Not seen" means no prompt in the main session and no denial from a subagent.

| Limit | Why it matters |
|---|---|
| Of git, only `commit`, `push` and `tag` are matched | `merge`, `revert`, `cherry-pick`, `am`, `pull` and `rebase` can make commits and are not seen by these rules |
| A command of the hosting service that is not on the rules' list, or a listed one with an option before its subcommand | `gh release upload`, `gh release delete`, `gh pr close`, `gh repo delete` and `gh -R <repository> pr create` are not seen |
| Publishing a package or a container image | it is not seen |
| `commit-approval` only: a call from a subagent, or a publishing request through the raw request command of the hosting service's command line | no prompt is raised. `subagent-no-git` is what stops a subagent |
| A commit inside a heredoc body fed to another program, such as `python3 - <<'EOF'`, or behind a call of a function the text does not define | it is not seen |
| A commit, push or tag made by a script file or another program | it is not seen; test fixtures that build a throwaway repository rely on it. A `git commit` written in the call itself, on a later line, after a keyword, inside a substitution or in a heredoc fed to a shell, is judged |
| A commit, push or tag through `xargs`, `find -exec` or `trap`, behind a wrapper option whose value is a separate word, in a here-string fed to a shell, in a heredoc given to `.` or `source` through `/dev/stdin`, or nested more than three scripts deep | it is not seen, as with `nice -n 5 git commit`, `env -u NAME git commit` and `sudo -u NAME git commit` |

## What a secret is

A secret is a literal value, never a key name or a code expression. Known-prefix tokens
match anywhere; a bare value after a credential key (`password`, `token`, `api_key`,
`secret`, ...) that looks real is a secret unless it is an expression: a call, member
path, index, environment lookup or template placeholder, or, in the code of a source
file, a plain identifier. What the text is decides this, not its shape: source is a file
with a programming-language extension or interpreter shebang; config is `.env`, `.ini`,
`.toml`, `.yaml`, `.json`, shell scripts, Dockerfiles and the like, where only
environment lookups and placeholders pass; the words of a shell command are data, and
curl arguments and WebFetch URLs are outbound, where the same expressions pass but a
plain identifier does not; everything else (prose, `.md`, `.txt`, tool output) is free
text. A key inside a string, docstring, template literal, raw string or comment of a
source file is read like a shell command word: only expressions and placeholders pass.
Outside source text a member path or call whose names look random (`sk.<base64>.<base64>`,
`<random>(prod)`) is a literal, not an expression, and a comparison or arithmetic
operator after a value does not make it one anywhere. In free and config text a value
may sit on the next line, unindented or as the first word of the line, and `=>` counts
as a separator. In a final message inline code spans and fences that are unlabelled or
labelled with a programming language are source; `hcl`, `terraform`, `nginx`, `apache`,
`ssh-config`, `xml`, `csv`, `http`, `properties`, `dockerfile`, `ini`, `yaml`, `json`,
`env`, `toml` and the like are config; `sh`, `bash` or `console` are data; `text`, `log`,
`output`, `diff`, `patch` and any label not known are free, and a fence left open is free
to the end of the message. A secret is always denied, redacted or refused, never asked
about.

Tool results from Bash, Read and Grep are scanned too: secret-looking values are
replaced with `[REDACTED <kind>]` before the model sees them. This is a tripwire against
mistakes, not a security boundary: a command can always be written in a way the parser
does not recognise. Test the rules offline with
`python3 -I plugins/conclave/hooks/test_guard.py`.

Why the hooks work this way is in [Guardrails (`hooks/`)](../explanation/guardrails.md).
