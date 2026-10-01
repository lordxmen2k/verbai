# AGENTS.md

> Notes for AI agents (Claude Code, Codex, Cursor, Aider, Devin, Gemini CLI, etc.) working in this repo.

## What this repo is

`verbai` — a Haskell-flavored DSL for AI model orchestration, distributed as a PyPI package.

- **Spec:** [`docs/specs/2026-10-01-verbai-language-design.md`](docs/specs/2026-10-01-verbai-language-design.md) — the source of truth for what we're building. Read it before making non-trivial changes.
- **Plan:** [`docs/plans/`](docs/plans/) — ordered, bite-sized implementation tasks with TDD steps. Follow them in order.

## Ground rules

1. **Spec first.** If a change conflicts with the spec, update the spec first (with rationale) and then the code.
2. **TDD.** Write the failing test, see it fail, write the minimum to pass, commit. Every task in the plan follows this.
3. **Small commits.** One logical change per commit. Messages in `feat:` / `fix:` / `test:` / `docs:` / `chore:` style.
4. **No secrets in source.** No tokens, no API keys, no passwords. PyPI publishing is done locally from the command line using a local PyPI credential; nothing automated.
5. **Coverage gate is 85%.** Don't merge a PR that drops overall coverage below 85%, or critical-path modules below 95%.

## Conventions

- **Language:** Python 3.10+ (target). Test on 3.10–3.13 in CI.
- **Layout:** `src/verbai/` (PEP 621 src-layout). Tests in `tests/`. Examples in `examples/` with `NN_name.verbai` numeric prefixes (read in order).
- **Provider modules:** `src/verbai/providers/<name>.py`, each implementing the `Provider` ABC. Optional extras (`pip install verbai[ollama]`, `verbai[cloud]`, `verbai[local]`, `verbai[all]`).
- **File extension:** `.verbai` for scripts.
- **Test markers:** `pytest -m "not real_api"` is the default for CI. Real-API tests are opt-in.

## What NOT to do

- Don't add infrastructure orchestration features (Docker, container management, etc.). The spec explicitly excludes this.
- Don't add training/fine-tuning. v0.2+ only.
- Don't add a graphical editor in this repo. Out of scope.
- Don't commit provider SDK keys or test fixtures containing real keys. Use `Env "KEY"` indirection.
- Don't force-push to `main`. Use PRs even if working solo.

## Asking for help

If a task in the plan is ambiguous or you're unsure about a design choice, **stop and ask** rather than guessing. The spec is the tiebreaker.
