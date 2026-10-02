# verbai

> **Visibly Enhanced Reasoning Blocks for AI.**
> A Haskell-flavored DSL for AI model orchestration.

verbai is a scripting language and PyPI package for composing and orchestrating AI model calls — local and cloud, text and multi-modal. It is text-based, has a hybrid syntax (declarative tasks + procedural body), and treats every integration as a pluggable provider: Ollama, OpenAI, Anthropic, Gemini, Mistral, xAI, DeepSeek, Cohere, HuggingFace, OpenRouter, AWS Bedrock, Azure OpenAI, Vertex AI, Groq, Together.ai, Fireworks.ai, Replicate, MCP servers, HTTP APIs, webhooks, WebSockets, and more.

## Status

🚧 **Pre-alpha.** v0.1 is being built. The full language design spec is at [`docs/specs/2026-10-01-verbai-language-design.md`](docs/specs/2026-10-01-verbai-language-design.md). The v0.1 implementation plan is at [`docs/plans/2026-10-01-verbai-mvp.md`](docs/plans/2026-10-01-verbai-mvp.md). The language core, parser, interpreter, stdlib, and 13 example scripts all run end-to-end. v0.1 ships once examples 14–31 are added and PyPI publishing is wired.

## Quickstart

```bash
pip install verbai
verbai run examples/01_hello.verbai
```

You should see:

```
hello, world
```

## A taste of verbai

```verbai
-- hello.verbai
Print "hello, world"
```

```verbai
-- factorial.verbai
let factorial n =
    if n <= 1 then
        1
    else
        n * (factorial (n - 1))
    end

Print (factorial 10)         # 3628800
```

```verbai
-- first_inference.verbai
do
    result <- Run { provider = "mock" ; model = "echo" ; input = "hi" }
    Print result
end
```

## Installation

```bash
pip install verbai                # base
pip install verbai[ollama]        # + Ollama provider
pip install verbai[openai]        # + OpenAI provider
pip install verbai[cloud]         # + every remote API (incl. MiniMax)
pip install verbai[local]         # + every local runtime
pip install verbai[all]           # everything
```

v0.1 ships with only the Mock provider; the cloud and local extras raise
`NotImplementedError` until their respective tasks are picked up. The
provider ABC + registry are stable so adding a new provider is a single
`register_provider(MyProvider())` call.

## CLI

```
verbai --version                 # print version
verbai run <file.verbai>         # execute a script
verbai check <file.verbai>       # parse + structurally check, no execution
verbai fmt <file.verbai>         # format to stdout
verbai fmt <file.verbai> --write # rewrite the file in place
```

Exit codes: `0` success, `1` runtime error or missing file, `2` parse error.

## The example scripts in [`examples/`](examples/)

| #   | Script                       | Demonstrates                                          |
| --- | ---------------------------- | ----------------------------------------------------- |
| 01  | `01_hello.verbai`            | `Print "hello, world"`                                |
| 02  | `02_constants.verbai`        | `let NAME = ...` immutable bindings                   |
| 03  | `03_variables.verbai`        | module-scope `let` + do-block `<-` shadowing          |
| 04  | `04_expressions.verbai`      | arithmetic, comparison, string concat                 |
| 05  | `05_types.verbai`            | `Int`, `Float`, `Text`, `Bool`, `Nil`, `[...]`, `{...}`|
| 06  | `06_conditionals.verbai`     | `if ... then ... else ... end`                        |
| 07  | `07_loops.verbai`            | `ForEach list (x -> body)`                            |
| 08  | `08_functions.verbai`        | `let f x y = body` function declarations              |
| 09  | `09_recursion.verbai`        | self-recursive `let factorial n = ...`                |
| 10  | `10_lists.verbai`            | list literals, indexing, `ForEach`                    |
| 11  | `11_objects.verbai`          | object literals + field access                        |
| 12  | `12_errors.verbai`           | `try ... catch err -> ... end`                        |
| 13  | `13_first_inference.verbai`  | first model call via `Run { provider = ... ; ... }`   |

A full prose walk-through of examples 01–04 lives in
[`docs/cookbook.md`](docs/cookbook.md).

## Running the tests

```bash
pip install -e ".[dev]"
pytest                          # 158 passing
pytest --cov=verbai --cov-fail-under=85   # coverage gate (≥ 85 %)
```

## Design philosophy

verbai is an **octopus with tentacles**: a small, tight language core that reaches out to anything reachable from the runtime. The core handles language semantics, multi-modal types, error recovery, and capability checks; the tentacles are integrations — AI providers, MCP servers, HTTP APIs, webhooks, WebSockets, local processes, databases, env vars, and the file system. Every tentacle is implemented as a stdlib verb or a first-party provider; everything composes with everything else, in any order, in one script.

## License

Apache 2.0. See [LICENSE](LICENSE).