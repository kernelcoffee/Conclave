# Use a project's own constitution

Goal: make sections of your project's files bind Conclave's agents, together with Conclave's
own [articles](../reference/constitution.md).

## Steps

1. Put the rules in a file git lists inside the project, under headings you can name. The
   file must not be a secret file, nor a link that leaves the project or leads to a secret
   file.
2. Declare the sections. For a new profile, `/conclave:init` asks. On an existing profile
   without the `constitution` key, the lead asks at the next task at T1 or above. You can
   also write the key yourself:

   ```json
   "constitution": [
     {
       "file": "CLAUDE.md",
       "absolutes": ["Non-negotiables"],
       "engineering": ["Engineering rules"],
       "set_aside": ["Agent team"]
     }
   ],
   "docs": { "never": ["CLAUDE.md"] }
   ```

   | List | Put there |
   |---|---|
   | `absolutes` | sections that bind every role, for a question too |
   | `engineering` | sections that bind whoever changes or judges a change |
   | `set_aside` | sections that describe your own orchestrator or personas; they do not direct Conclave's agents |

   Headings are written without their `#` marks, and each names its section down to the next
   heading of the same or a higher level. Keep every declared file under `docs.never` as
   well; the lead and `/conclave:init` add it when they write your answer. To record that the
   project has no constitution, use `"constitution": []`.
3. Commit the profile.

## What success looks like

- At the start of each task the lead checks every declared file and heading, then reads the
  `absolutes` and `engineering` sections itself, at every tier, T0 and a question included.
- Every subagent that receives the task context block is told which files and sections bind
  it, and to check each file before opening it. The profile loader and the verifier's scope
  and freeze runs get a bare command prompt without it.
- Agents are told never to edit a declared file. A change one needs, a list of commands
  included, reaches you as proposed text.

## When a run stops on a declared file

A finding on a declared file, or a scope check that lists one, stops the run with one question
per finding. During the review the question comes only once the
[review has converged](../reference/exec.md#stops-about-the-projects-constitution); after a
stop that ended open, the review runs again first. Change or restore the file yourself, or
leave it as it is; the lead then relaunches. After your answer about a change to the file,
later scope checks and QA accept it, so **they no longer report edits to it**, an agent's
included.

## When it fails

| Symptom | Cause and fix |
|---|---|
| `profile.constitution must be a list of sources` | the key has the wrong shape; the message names the source index and key. `file` must be a relative path with no `..` segment, each heading one line of at most 120 characters |
| The lead names a file that fails its check | git does not list it, it is a secret file, or it resolves outside the project or onto a secret file; correct or drop that source. Nothing is launched with it until you do |
| The lead names a heading that no longer exists | rename it back or update the profile; at T1 or above the lead asks before going on |
| An agent edited a declared file and the run did not stop | the file lies under paths the scope check allows. The lead logs the file's sum before the first launch and compares it at each return; if it differs, confirm whether the change is yours before it is staged |
