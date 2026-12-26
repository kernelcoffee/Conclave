# Stack packs

## Format (`skills/stack-<name>/SKILL.md`)

One per stack listed in the schema enum. Sections: `## Idioms` (what good code looks
like), `## Review checklist` (what reviewers and challengers look for), `## Testing` (how
tests are written and run, fixtures, what counts as proof), `## Tooling` (lint, type
check, build, coverage report commands and their usual flags), `## Pitfalls` (what this
stack gets wrong under pressure). Packs are loaded by `dev`, `challenger`,
`reviewer-stack`, `test-engineer` and the lead at T0/T1.

## The packs

| Pack | Covers |
|---|---|
| `stack-python` | Typing, asyncio, exceptions, resources, pytest, ruff, mypy, pytest-cov |
| `stack-fastapi` | Routers, dependencies, sessions and transactions, schemas, WebSockets, schedulers |
| `stack-django` | Models and queries, migrations, forms and serializers, templates, auth and permissions, async views, tasks, pytest-django |
| `stack-typescript` | Strictness, narrowing, async, API type fidelity, vitest, tsc, eslint |
| `stack-react` | Hooks and effects, queries, state, rendering, forms, theme and layout, Playwright |
| `stack-cpp` | Standard modern C++: const and initialisation discipline, ownership and RAII, strong types, warnings as errors, sanitizers, clang-tidy, ctest |
| `stack-qt6` | Qt 6 on its own terms: object tree, signals and slots, threads and event loops, QML/C++ boundary, Qt SQL, Qt Test, clazy, qmllint |
| `stack-qt5` | Legacy Qt 5.15: what still applies, what is deprecated or missing, forward compatibility, qmake |
| `stack-rust` | Edition 2024 rules, ownership, error handling, async, unsafe, cargo clippy, cargo test, llvm-cov |
| `stack-lua` | Addon and script idioms, globals, event handlers, busted |
| `stack-shell` | bash strict mode, quoting, portability, shellcheck, bats |
| `stack-generic` | Fallback checklist for stacks without a pack |

One more pack, `writing-docs`, is not a stack: it tells the docs writer and the lead how
to structure a document and when a Mermaid diagram earns its place. It also holds the
`## Diátaxis` section (the four kinds, their directories and the small-step rule) that
applies to a project whose profile sets `docs.diataxis` to `true`.

The steps to add one are in [Adding a stack](../how-to/add-a-stack.md).
