# verbai v0.1 MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a working `pip install verbai` package with the language core (lexer, parser, AST, interpreter), CLI (`run`, `check`, `--version`), the Provider abstraction with a Mock provider, examples 1–13 from the spec curriculum, comprehensive tests, and a README quickstart.

**Architecture:** Pure-Python tree-walking interpreter. Source → Tokens → AST → Runtime values. Providers are pluggable Python classes behind a thin ABC. Stdlib verbs (`Print`, `LoadFrom`, `SaveTo`, `Env`, `Fallback`, `Retry`, `ForEach.Parallel`, `try`/`catch`) live in `prelude.verbai`. No GUI. No multi-modal types in v0.1 (just `Text`). No MCP/HTTP/WebSocket in v0.1.

**Tech Stack:** Python 3.10+ (CI tests 3.10–3.13). pytest for tests. Pure stdlib otherwise. Optional extras (`verbai[ollama]` etc.) declared in pyproject but unimplemented in v0.1 — they install as no-ops with `NotImplementedError` if used.

## v0.1 MVP Scope (the bite-sized tasks)

The plan below is intentionally tight. Each task is one component, has a clear deliverable, ends with a test cycle, and produces one commit.

### Phase 0 — Plan & repo hygiene (done before this plan)

- [x] Spec written and committed (`docs/specs/2026-10-01-verbai-language-design.md`)
- [x] README, LICENSE (Apache 2.0), AGENTS.md committed
- [x] `.gitignore` committed
- [x] Private GitHub repo created at `github.com/lordxmen2k/verbai`

### Task 1: Package skeleton + pyproject.toml + CLI entry point

**Files:**
- Create: `pyproject.toml`
- Create: `src/verbai/__init__.py`
- Create: `src/verbai/__main__.py`
- Create: `src/verbai/cli.py`
- Test: `tests/test_cli.py`

**Acceptance:** `pip install -e .` works; `verbai --version` prints `verbai 0.1.0`; `verbai --help` shows the subcommands.

### Task 2: Lexer

**Files:**
- Create: `src/verbai/source.py` (SourcePos + SourceMap helpers)
- Create: `src/verbai/lexer.py` (Token dataclass + TokenType enum + Lexer class)
- Test: `tests/test_lexer.py`

**Acceptance:** Tokenizes identifiers, integers, floats, strings (with escapes), keywords (`do`, `let`, `if`, `then`, `else`, `end`, `try`, `catch`), operators (`+`, `-`, `*`, `/`, `==`, `!=`, `<`, `>`, `<=`, `>=`, `|>`, `<-`, `=`, `,`, `;`), punctuation (`(`, `)`, `{`, `}`, `[`, `]`), comments (`--`), and EOF. Source positions accurate. Errors include `file:line:col`.

### Task 3: AST node types

**Files:**
- Create: `src/verbai/ast_nodes.py`

**Acceptance:** Dataclass node types for `Module`, `TaskDecl`, `LetDecl`, `DoBlock`, `Bind`, `ExprStmt`, `Identifier`, `IntLiteral`, `FloatLiteral`, `StringLiteral`, `BoolLiteral`, `ListLiteral`, `ObjectLiteral`, `CallExpr`, `FieldAccess`, `BinaryOp`, `UnaryOp`, `IfExpr`, `CaseExpr`, `CaseArm`, `LambdaExpr`, `PipeExpr`, `TryCatch`, `ForEach`. All nodes have `source_pos: SourcePos`.

### Task 4: Parser

**Files:**
- Create: `src/verbai/parser.py` (recursive-descent parser)
- Test: `tests/test_parser.py`

**Acceptance:** Parses `examples/01_hello.verbai` through `examples/13_first_inference.verbai` into correct AST. Round-trip test (parse → unparse → parse = same AST). All error cases produce AST nodes with `source_pos`, not exceptions, for the parser-level errors; runtime errors come from the interpreter.

### Task 5: Symbol table + scopes

**Files:**
- Create: `src/verbai/symbol_table.py`

**Acceptance:** Module-level scope, do-block local scope, immutable bindings, name resolution, shadowing detection.

### Task 6: Runtime values

**Files:**
- Create: `src/verbai/runtime.py` (Value types + RuntimeContext)

**Acceptance:** `Text`, `Int`, `Float`, `Bool`, `Nil`, `List`, `Object`, `Function`, `ProviderHandle` value types. Comparison + arithmetic. Source-positioned errors with `VerbError(kind, message, source_pos)`.

### Task 7: Interpreter — expressions

**Files:**
- Create: `src/verbai/interpreter.py`
- Test: `tests/test_interpreter.py`

**Acceptance:** Evaluates literal expressions, binary ops, unary ops, if/case, lambdas, list/object literals, field access, function calls (deferred to Task 9).

### Task 8: Interpreter — statements + do blocks + try/catch

**Files:**
- Modify: `src/verbai/interpreter.py`
- Test: `tests/test_interpreter.py` (extend)

**Acceptance:** `do` block evaluates top-to-bottom, `<-` binds, error short-circuits. `try { ... } catch Pattern -> ...` recovers. `let X = ...` at module scope creates immutable globals.

### Task 9: Provider abstraction + mock provider

**Files:**
- Create: `src/verbai/providers/__init__.py`
- Create: `src/verbai/providers/base.py` (Provider ABC, Capability, ProviderRegistry)
- Create: `src/verbai/providers/mock.py` (MockProvider for tests/examples)
- Test: `tests/test_provider_contract.py`

**Acceptance:** `MockProvider` records calls, returns canned responses, configurable errors. Provider contract test asserts the ABC surface. `ProviderRegistry.get("mock")` returns the registered instance.

### Task 10: Stdlib verbs — `Print`, `LoadFrom`, `SaveTo`, `Env`

**Files:**
- Create: `src/verbai/stdlib.py` (built-in verbs as Python callables)
- Test: `tests/test_stdlib.py`

**Acceptance:** Each verb is a callable the interpreter invokes. `Print` writes to stdout. `LoadFrom "path" as Text` reads a file. `SaveTo "path" data` writes a file. `Env "KEY"` reads env var (raises if missing).

### Task 11: `Run` verb + capability check

**Files:**
- Modify: `src/verbai/stdlib.py`
- Modify: `src/verbai/interpreter.py`

**Acceptance:** `Run { provider = "mock" ; model = "x" ; input = "..." }` calls the named provider with the named model and input. Returns the provider's output. Capability check at parse time fails if provider doesn't declare support.

### Task 12: `Fallback` + `Retry` + `ForEach.Parallel`

**Files:**
- Modify: `src/verbai/stdlib.py`
- Test: `tests/test_stdlib.py` (extend)

**Acceptance:** `Fallback` catches `ProviderError` from left expr and tries right. `Retry N (backoff = exponential)` retries N times. `ForEach.Parallel` runs over a list with bounded concurrency (use `concurrent.futures.ThreadPoolExecutor`).

### Task 13: Formatter (`verbai fmt`)

**Files:**
- Create: `src/verbai/format.py`
- Test: `tests/test_format.py`

**Acceptance:** Token-based formatter that canonicalizes whitespace. `verbai fmt file.verbai` prints to stdout; `verbai fmt --write file.verbai` updates the file. Idempotent (formatting a formatted file is a no-op).

### Task 14: CLI subcommands (`run`, `check`, `fmt`, `--version`)

**Files:**
- Modify: `src/verbai/cli.py`
- Test: `tests/test_cli.py` (extend)

**Acceptance:** `verbai run file.verbai` parses + executes. `verbai check file.verbai` parses + type-checks without executing. `verbai fmt ...` formats. `verbai --version` shows version. Exit codes: 0 success, 1 runtime error, 2 parse error.

### Task 15: Examples 01–13

**Files:**
- Create: `examples/01_hello.verbai`
- Create: `examples/02_constants.verbai`
- Create: `examples/03_variables.verbai`
- Create: `examples/04_expressions.verbai`
- Create: `examples/05_types.verbai`
- Create: `examples/06_conditionals.verbai`
- Create: `examples/07_loops.verbai`
- Create: `examples/08_functions.verbai`
- Create: `examples/09_recursion.verbai`
- Create: `examples/10_lists.verbai`
- Create: `examples/11_objects.verbai`
- Create: `examples/12_errors.verbai`
- Create: `examples/13_first_inference.verbai`
- Test: `tests/test_examples.py`

**Acceptance:** Each example parses + executes against the MockProvider. `tests/test_examples.py` runs each and asserts expected output. Examples are runnable cold-start with just `pip install verbai`.

### Task 16: README quickstart + cookbook chapter 1

**Files:**
- Modify: `README.md` (rewrite the Installation + Usage sections)
- Create: `docs/cookbook.md` (chapter 1: hello through expressions)

**Acceptance:** New user can `pip install verbai && verbai run examples/01_hello.verbai` and see output. Cookbook chapter 1 walks through examples 01–04 with prose.

### Task 17: Final test pass + coverage report

**Files:**
- Modify: various
- Test: full suite via `pytest --cov=verbai --cov-fail-under=85`

**Acceptance:** All tests pass on Windows + Python 3.12. Coverage ≥ 85% overall, ≥ 95% on `lexer.py`, `parser.py`, `interpreter.py`.

### Phase 5 — Manual PyPI release

**Steps (executed by the user, locally):**
1. `python -m build` to produce sdist + wheel
2. `twine check dist/*`
3. `twine upload dist/*` (using local PyPI credential in `~/.pypirc`, NOT in the repo)
4. Tag the commit: `git tag v0.1.0 && git push --tags`

## Out of scope for v0.1 MVP

These are in the spec but deferred to v0.2+:

- Multi-modal types (`Image`, `Audio`, `Video`, `:+` composition) — spec §7
- MCP integration — spec §10.1
- HTTP client, webhooks, WebSockets — spec §10.2–10.4
- Local processes, env-var + secret store — spec §10.5–10.6
- Databases (SQLite/Postgres/Redis) — spec §10.8
- 17 of 22 first-party providers (only Mock provider ships in v0.1) — spec §11
- Examples 14–31 — spec §6
- Type checker (capability check is the v0.1 substitute) — spec §4
- LSP / syntax highlighting

## Global Constraints (apply to every task)

- **Python:** 3.10+ syntax only; no walrus in type hints; match statements OK
- **Dependencies:** stdlib only. No third-party imports in core. Provider extras are stubs that raise `NotImplementedError`.
- **License:** Apache 2.0 header on every new `.py` file
- **Commits:** `feat:` / `fix:` / `test:` / `docs:` / `chore:` style. One logical change per commit.
- **No secrets:** no tokens, no API keys, no passwords anywhere in source.
- **Coverage:** ≥ 85% overall, ≥ 95% on critical-path modules.
