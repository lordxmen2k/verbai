# verbai — language design spec

**Date:** 2026-10-01
**Status:** Draft for review
**Author:** Gerald Enrique Nelson Mc Kenzie (lordxmen2k)
**Repository:** `github.com/lordxmen2k/verbai` (private initially; may be open-sourced later)
**License:** Apache 2.0
**Package name (PyPI):** `verbai`

---

## 1. Purpose

`verbai` is a Haskell-flavored, hybrid-syntax DSL for composing and orchestrating AI model calls. It is a text-based language: declarative at the surface, monadic underneath, and structured to make verb calls composable via the capability-checked type system.

The design philosophy is **octopus-with-tentacles**: a small, tight core that reaches out to anything reachable from the runtime. The core handles language semantics, multi-modal types, error recovery, and capability checks; the tentacles are integrations — AI providers, MCP servers, HTTP APIs, webhooks, WebSockets, local processes, databases, env vars, and the file system. Every tentacle is implemented as a stdlib verb or a first-party provider; everything composes with everything else, in any order, in one script.

## 2. Backronym

**V**isibly **E**nhanced **R**easoning **B**locks for **A**I.

## 3. Decisions summary

| Decision | Choice | Rationale |
|---|---|---|
| Language shape | Hybrid (declarative + procedural) | Matches user intent: "n8n meets Python" |
| Syntax style | Haskell-flavored hybrid | Procedural layer is `do`/`<-`/`|>`; top layer is prose-flavored task verbs |
| Domain | AI model manipulation only | No infrastructure / container management |
| Capabilities | Inference + orchestration | Load, configure, call, chain, RAG, agent loops |
| Backend model | Pluggable providers | First-party support for MiniMax, OpenAI, Anthropic, Gemini, Mistral, xAI, DeepSeek, Cohere, HuggingFace, OpenRouter, AWS Bedrock, Azure OpenAI, Vertex AI, Groq, Together, Fireworks, Replicate + local (Ollama, llama.cpp, vLLM, LM Studio, TGI). Mix any number of providers in one script. |
| Runtime impl | Pure-Python interpreter | PyPI constraint; user distributes via `pip install verbai` |
| Distribution | PyPI package | `pip install verbai`; providers as optional extras |
| Repo hosting | User's personal GitHub | `github.com/lordxmen2k/verbai`; private initially |
| License | Apache 2.0 | Matches user's prior research projects; permissive enough to open-source later without relicensing pain |
| CLI | `verbai run`, `verbai repl`, `verbai fmt`, `verbai check` | Standard set |
| Python API | `import verbai` | Same engine, callable from Python |

## 4. Architecture

```
┌─────────────────────────────────────────────────────────┐
│  verbai source (.verbai files)                          │
│  Hybrid syntax: declarative tasks + procedural body     │
└──────────────────────────┬──────────────────────────────┘
                           │ parse
                           ▼
┌─────────────────────────────────────────────────────────┐
│  AST + Symbol table + Type info                        │
└──────────────────────────┬──────────────────────────────┘
                           │ execute
                           ▼
┌─────────────────────────────────────────────────────────┐
│  Interpreter ──calls──▶ Provider abstraction           │
│                                   │                    │
│                                   ▼                    │
│                          Pluggable providers:          │
│                          Ollama, OpenAI,               │
│                          Anthropic, custom…           │
└─────────────────────────────────────────────────────────┘
```

**The language** is a hybrid. A `.verbai` file is a sequence of top-level *declarative tasks* (`Load Model`, `Serve`, `Run Prompt`, `Pipe Output`, …) interleaved with a single optional *procedural body* that uses Haskell-flavored constructs (`do`, `let`, `|>`, pattern matching, type annotations, guards). Declarative tasks are syntactic sugar for procedures — the AST treats them as first-class statements, and the procedural layer can do everything the declarative layer can do.

**The interpreter** is a tree-walking evaluator written in pure Python. It walks the AST, resolves symbols via the symbol table, and calls into a thin `Provider` abstraction for any AI operation. Side effects (network calls, streaming) live entirely behind the Provider boundary.

**Providers** are Python classes implementing `Provider.load_model()`, `Provider.run_inference()`, `Provider.stream()`, etc. First-party providers: `OllamaProvider`, `OpenAIProvider`, `AnthropicProvider`. Users can subclass `Provider` for custom backends. Each provider declares its **modality-aware capability surface** (which of `Text`/`Image`/`Audio`/`Video` it accepts and produces, plus streaming, tool use, etc.) and the type system uses that surface for compatibility checks at parse time. See Section 7 for full multi-modal semantics.

## 5. Repository layout

```
verbai/
├── pyproject.toml              # PEP 621 metadata, optional extras
├── README.md
├── LICENSE                     # Apache 2.0
├── src/verbai/
│   ├── __init__.py             # public Python API
│   ├── __main__.py             # `python -m verbai` entry
│   ├── cli.py                  # argparse CLI: run, repl, fmt, check
│   ├── lexer.py                # tokenizer
│   ├── parser.py               # parser → AST
│   ├── ast_nodes.py            # AST node dataclasses
│   ├── symbol_table.py         # scope + name resolution
│   ├── typecheck.py            # optional static type-check pass
│   ├── interpreter.py          # tree-walking evaluator
│   ├── runtime.py              # execution env, error handling, hooks
│   ├── format.py               # formatter (`verbai fmt`)
│   ├── providers/
│   │   ├── __init__.py         # Provider base + registry
│   │   ├── base.py             # Provider ABC + Capability dataclass
│   │   ├── ollama.py           # pip install verbai[ollama]
│   │   ├── openai.py           # pip install verbai[openai]
│   │   ├── minimax.py          # pulled in via verbai[cloud] (home team)
│   │   ├── anthropic.py        # pip install verbai[anthropic]
│   │   ├── google.py           # pip install verbai[google]    (Gemini)
│   │   ├── mistral.py          # pip install verbai[mistral]
│   │   ├── xai.py              # pip install verbai[xai]       (Grok)
│   │   ├── deepseek.py         # pip install verbai[deepseek]
│   │   ├── cohere.py           # pip install verbai[cohere]
│   │   ├── huggingface.py      # pip install verbai[huggingface]
│   │   ├── openrouter.py       # pip install verbai[openrouter]
│   │   ├── bedrock.py          # pip install verbai[bedrock]   (AWS)
│   │   ├── azure_openai.py     # pip install verbai[azure]
│   │   ├── vertex.py           # pip install verbai[vertex]    (GCP)
│   │   ├── groq.py             # pip install verbai[groq]
│   │   ├── together.py         # pip install verbai[together]
│   │   ├── fireworks.py        # pip install verbai[fireworks]
│   │   ├── replicate.py        # pip install verbai[replicate]
│   │   ├── llamacpp.py         # pip install verbai[llamacpp]
│   │   ├── vllm.py             # pip install verbai[vllm]
│   │   ├── lmstudio.py         # pip install verbai[lmstudio]
│   │   ├── tgi.py              # pip install verbai[tgi]
│   │   └── http_generic.py     # generic OpenAI-compatible HTTP backend
│   └── stdlib/
│       └── prelude.verbai      # built-in verbs (`Load`, `Run`, `Pipe`, …)
├── tests/
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_interpreter.py
│   ├── test_providers.py       # mock providers, no real API calls
│   ├── test_provider_contract.py
│   └── integration/
│       ├── test_ollama_real.py     # optional, requires Ollama running
│       ├── test_openai_real.py     # optional, requires API key
│       └── test_anthropic_real.py  # optional, requires API key
├── examples/
│   ├── hello.verbai
│   ├── rag_pipeline.verbai
│   └── multi_model_fallback.verbai
├── docs/
│   ├── language_reference.md
│   ├── providers.md
│   └── cookbook.md
└── (no workflows in v0.1 — manual local release)
    ├── test.yml                # pytest on linux/mac/windows
    └── publish.yml             # build + publish to PyPI on tagged release
```

**Key choices:**
- `src/` layout — prevents accidental imports of the in-tree copy during testing; standard Python packaging best practice.
- File extension `.verbai` — distinct, signals the language, easy to register in an editor.
- Provider extras — base `pip install verbai` is pure-Python, no provider deps. Users opt into providers via single extras (`verbai[ollama]`, `verbai[openai]`, …) or meta-extras (`verbai[cloud]`, `verbai[local]`, `verbai[all]`). MiniMax ships inside `verbai[cloud]` rather than as a separate extra. Full list in Section 11.
- Real-API tests behind a marker — `pytest -m "not real_api"` by default; CI runs only the mock tests so we don't burn API credits or require Ollama on any CI runner.
- Manual PyPI release — tagging a commit and locally running `python -m build && twine upload dist/*` is the entire release pipeline for v0.1. No GitHub Actions.

## 6. Tutorial progression & example curriculum

verbai's teaching material follows the **classical C/C++-book progression**: introduce one concept at a time, each example builds on the previous, complexity grows incrementally, and you can read the cookbook cover-to-cover. The package ships an ordered set of `examples/NN_*.verbai` files and a parallel `docs/cookbook.md` that walks through them with prose explanations.

### 6.1 Curriculum

Every example is small (10–30 lines), self-contained, and runs end-to-end. The numeric prefix enforces the read order.

```
examples/
├── 01_hello.verbai                   -- Print "hello, world"
├── 02_constants.verbai               -- let MAX_TEMP = 0.7
├── 03_variables.verbai               -- let name = "Alice"
├── 04_expressions.verbai             -- arithmetic, string concat
├── 05_types.verbai                   -- Text, Number, Bool, modality types
├── 06_conditionals.verbai            -- if/else, case/of with guards
├── 07_loops.verbai                   -- for, while, ForEach
├── 08_functions.verbai               -- let f x = ...
├── 09_recursion.verbai               -- factorial, sum_to
├── 10_lists.verbai                   -- [], comprehensions, Map, Filter
├── 11_objects.verbai                 -- {key = val, ...}
├── 12_errors.verbai                  -- try/catch, Ok/Err
├── 13_first_inference.verbai         -- Run { model = ... ; input = ... }
├── 14_load_model.verbai              -- Load Model + Run
├── 15_streaming.verbai               -- Stream tokens
├── 16_multimodal_vision.verbai       -- Image input + Text output
├── 17_multimodal_tts_stt.verbai      -- Text<->Audio
├── 18_multimodal_image_gen.verbai    -- DALL-E style
├── 19_multimodal_video_gen.verbai    -- Sora / Runway style
├── 20_multimodal_pipeline.verbai     -- full text->image->caption->audio->video
├── 21_fallback.verbai                -- Fallback across providers
├── 22_retry.verbai                   -- Retry with exponential backoff
├── 23_parallel.verbai                -- ForEach.Parallel with bounded concurrency
├── 24_async.verbai                   -- Async / Await / Race
├── 25_mcp.verbai                     -- Connect MCP + use tool
├── 26_http.verbai                    -- HTTP POST / GET
├── 27_webhook_outbound.verbai        -- outbound webhook (e.g., Slack)
├── 28_serve.verbai                   -- inbound HTTP server (verbai as service)
├── 29_websocket.verbai                -- WebSocket client + handlers
├── 30_batch.verbai                   -- provider-native batch API
└── 31_full_project.verbai            -- a small real-world pipeline that combines everything
```

### 6.2 Pedagogical rules (apply to every example)

1. **One new concept per file.** A reader who has done all examples 01..N can understand example N+1 with no gaps.
2. **No unexplained forward references.** If example 24 uses `Async`, the term was defined in example 24 (or earlier). No using `Async` in example 12.
3. **Runnable from cold start.** Each example must run end-to-end with no setup beyond `pip install verbai[matching provider]`. Inline mocks for any provider that isn't required.
4. **Failure is OK.** Examples that demonstrate error handling intentionally trigger the error and show the recovery path.
5. **Naming is canonical.** Once a name is used, it never changes meaning in later examples.

### 6.3 `docs/cookbook.md`

The cookbook walks through each example in the same order as the file names, with prose explanations:

- **Why this concept exists** (the motivation)
- **The exact verb / syntax** introduced
- **A working example** (the same code as the file, annotated)
- **Common pitfalls** (what trips up newcomers)
- **Try it yourself** (one small modification to make)

This mirrors the structure of *The C Programming Language* (K&R) and *The C++ Programming Language* (Stroustrup): short chapter, one concept, motivating example, exercises.

### 6.4 Why this progression works

- **Builds mental models incrementally.** Readers aren't asked to hold 10 new ideas at once.
- **Each success is a checkpoint.** Run example N, see output, lock in the concept, move on.
- **Cumulative coverage.** By example 31, every feature in the language has been seen at least once in a working script.
- **Easy to extend.** Adding a new language feature means adding one or two new examples at the right position; existing examples don't change.

## 7. Surface syntax

```verbai
-- hello.verbai
Load Model "qwen3:7b" provider=ollama

Run Prompt {
    model       = qwen37
    input       = "Summarize the following text in one sentence."
    temperature = 0.3
}

do
    x   <- Run { model = qwen37 ; input = "Translate to French: ..." }
    out <- Pipe x -> Format { as = "json" }
    SaveTo "out.json" out
```

**Syntax rules:**
- String literals use plain double-quotes: `"qwen3:7b"`. Backslashes only when needed inside the string itself (`"say \"hi\""`).
- Newlines separate top-level declarations. No semicolons needed at the top level.
- `{ }` blocks for keyword-argument lists. `=` for assignment, `,` or `;` between fields.
- `do` starts a monadic procedural block; `<-` binds a step's output to a name; `Pipe` forwards data.
- `--` starts a line comment.

## 8. Control flow, iteration, and batching

Beyond the declarative task surface and the monadic `do` block, verbai supports constants, immutable bindings, list iteration, batching, pattern matching, and recursion. Everything below is part of the language's standard library or built-in syntax — no special interpreter support needed.

### 7.1 Constants

Top-level `let` declarations bind immutable values visible everywhere below them.

```verbai
let MAX_RETRIES        = 3
let DEFAULT_TEMPERATURE = 0.7
let API_KEY            = Env "OPENAI_KEY"
let MODELS             = ["qwen3:7b", "gpt-4o-mini", "claude-haiku"]

do
    Run { model = MODELS[0] ; temperature = DEFAULT_TEMPERATURE ; input = "..." }
```

Constants are evaluated lazily and memoized. A constant can reference earlier constants but not later ones — no forward references. The order at the top of the file matters.

### 7.2 Bindings inside `do` blocks

`do` blocks use `<-` for immutable bindings. Each name is bound once and cannot be reassigned — this is the Haskell-flavored guarantee.

```verbai
do
    x <- Run { model = qwen37 ; input = "..." }
    y <- Run { model = qwen37 ; input = x ++ " (summarized)" }
    -- x = something_else        -- SYNTAX ERROR: bindings are immutable
    Return (x, y)
```

To express state that changes, use the explicit state monad via `State` verbs or recursion — not reassignment.

### 7.3 Lists and list comprehensions

Lists are first-class values. List comprehensions mirror Haskell:

```verbai
let squares = [x * x | x <- [1..10]]
-- [1, 4, 9, 16, 25, 36, 49, 64, 81, 100]

let even_squares = [x * x | x <- [1..10], x `mod` 2 == 0]
-- [4, 16, 36, 64, 100]
```

Built-in list verbs: `Map`, `Filter`, `Fold`, `Length`, `Head`, `Tail`, `Reverse`, `Sort`, `Zip`, `Unzip`, `Range`.

### 7.4 Looping over data: `ForEach`

`ForEach` applies a verb (or lambda) to each element of a list and collects the results. Sequential by default; `ForEach.Parallel` for concurrency.

```verbai
-- Sequential ForEach
do
    inputs    <- LoadFrom "prompts.jsonl" as Text each
    responses <- ForEach inputs (prompt -> Run { model = qwen37 ; input = prompt })
    SaveTo "responses.jsonl" responses
```

```verbai
-- Parallel ForEach with bounded concurrency
do
    inputs    <- LoadFrom "prompts.jsonl" as Text each
    responses <- ForEach.Parallel inputs (prompt -> Run { model = qwen37 ; input = prompt })
                            concurrency = 8
                            on_error   = continue
    SaveTo "responses.jsonl" responses
```

`on_error = continue` lets the batch keep going when one item fails (failures are returned alongside successes); `on_error = abort` (default) stops the whole batch on first failure.

### 7.5 Pattern matching

```verbai
case response of
    Ok text              -> Print text
    Err ProviderError e  -> Print ("provider failed: " + e.message)
    Err NetworkError     -> Print "network down"
    Err e                -> Print ("other error: " + e.message)
```

Guards (`|`) refine patterns:

```verbai
case score of
    s | s > 0.9 -> Print "excellent"
    s | s > 0.7 -> Print "good"
    s | s > 0.5 -> Print "ok"
    _           -> Print "fail"
```

### 7.6 Recursion

Functions are first-class values. Recursion works as in Haskell:

```verbai
let factorial n = if n == 0 then 1 else n * factorial (n - 1)
Print (factorial 6)   -- 720

let sum_to n = if n == 0 then 0 else n + sum_to (n - 1)
Print (sum_to 100)   -- 5050
```

Tail-call optimization is part of the interpreter's contract so deep recursion doesn't blow the stack.

### 7.7 Batching (provider-native)

Beyond `ForEach.Parallel`, the `Batch` verb sends a list of requests as a single batch when the provider supports a batched API (OpenAI Batch API, Anthropic Message Batches, Google Batch, etc.).

```verbai
do
    inputs    <- LoadFrom "prompts.jsonl" as Text each
    responses <- Batch {
        model  = gpt-4o-mini
        inputs = inputs
        output = Text
        window = 24h         -- batch window
    }
    SaveTo "responses.jsonl" responses
```

`Batch` automatically uses the provider's batch endpoint when available; falls back to `ForEach.Parallel` when not. Cost-optimized for large workloads (50%+ discount on most providers' batch APIs).

### 7.8 Async / concurrency primitives

```verbai
do
    -- Spawn background work
    bg   <- Async (Long Running { model = qwen37 ; input = "..." })

    -- Continue with main work in parallel
    main <- Run { model = qwen37 ; input = "..." }

    -- Wait for background
    result <- Await bg
```

Built-ins: `Async`, `Await`, `Race` (whichever finishes first), `All` (all must succeed), `Any` (any one success), `Timeout` (cancel after duration).

These compose naturally — `Race [Run { ... }, Run { ... }, Run { ... }]` runs three inferences concurrently and takes the first to succeed.

## 9. Multi-modal support

verbai is **multi-modal at the type level**: every input/output socket is tagged with a modality, and the capability system enforces compatibility at compile time. The language treats `Text`, `Image`, `Audio`, and `Video` as first-class types. Higher-level uses (vision, TTS, STT, image-gen, video-gen) are composition patterns over those primitives.

### 7.1 Modality types

| Type | Subtypes | Examples |
|---|---|---|
| `Text` | — | plain strings, code, JSON literals |
| `Image` | jpg, png, webp, gif, raw bytes | `"cat.jpg"`, inline binary |
| `Audio` | mp3, wav, ogg, flac | `"speech.mp3"`, raw PCM |
| `Video` | mp4, webm, mov | `"out.mp4"`, raw stream |

### 7.2 Syntax per modality

```verbai
-- Vision: Image in → Text out
Run {
    model  = gpt-4o-vision
    input  = Image "cat.jpg" :+ "What do you see?"
    output = Text
}
```

```verbai
-- Speech-to-text: Audio in → Text out
Run {
    model  = whisper
    input  = Audio "recording.mp3"
    output = Text
}
```

```verbai
-- Text-to-speech: Text → Text in, Audio out
Run {
    model  = elevenlabs
    input  = Text "Hello, world."
    output = Audio "out.mp3"
}
```

```verbai
-- Image generation: Text → Image
Run {
    model  = dall-e-3
    input  = Text "A futuristic city at sunset"
    output = Image "city.png"
}
```

```verbai
-- Video generation: Text (+ optional Image) → Video
Run {
    model      = sora
    input      = Text "A cat playing piano"
    output     = Video "cat.mp4"
    duration   = 10s
    resolution = 1080p
}
```

The `:+` operator composes multi-modal inputs side-by-side (e.g., an image and a question for a vision model). It's just `+` for typed composition — not numeric addition.

### 7.3 Multi-modal pipeline

```verbai
do
    -- Step 1: generate an image from a text prompt
    img   <- Run {
        model  = dall-e-3
        input  = Text "A lone astronaut on Mars at dusk"
        output = Image "astronaut.png"
    }

    -- Step 2: describe the generated image with a vision model
    desc  <- Run {
        model  = gpt-4o-vision
        input  = img :+ "Write a one-paragraph poetic caption."
        output = Text
    }

    -- Step 3: convert the description to narration audio
    audio <- Run {
        model  = elevenlabs
        input  = desc
        output = Audio "narration.mp3"
    }

    -- Step 4: combine image + audio into a final video
    final <- Run {
        model  = runway-gen3
        input  = img :+ audio
        output = Video "story.mp4"
    }

    SaveTo "story.mp4" final
```

This example uses **all four modalities in one pipeline** and demonstrates how each step's output type feeds the next step's input.

### 7.4 Provider capability surface

Each provider declares what modalities its models accept and produce. The capability surface is part of the provider's public contract:

```python
class OpenAIVisionProvider(Provider):
    capabilities = {
        "gpt-4o-vision": Capability(
            inputs  = {Image, Text},
            outputs = {Text},
            stream  = True,
            tools   = True,
        ),
        "dall-e-3": Capability(
            inputs  = {Text},
            outputs = {Image},
            stream  = False,
            tools   = False,
        ),
    }
```

The capability check fails at parse time if a script passes a socket of the wrong modality:

```
$ verbai check broken.verbai
broken.verbai:7:12: socket type mismatch
  Run { model = dall-e-3 ; input = Image "cat.jpg" ; output = Image "x.png" }
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  provider 'openai' declares model 'dall-e-3' does not accept Image inputs
```

### 7.5 Modality literals

String paths (`"cat.jpg"`) are inferred to the right modality based on file extension. Inline binary literals use explicit type tags:

```verbai
input = Image #b"\\x89PNG\\r\\n\\x1a\\n..."  -- raw PNG bytes
input = Audio #wav <samples=44100 rate=48000>  -- raw PCM
```

### 7.6 Streaming multi-modal output

For models that stream partial outputs (image diffusion showing progressive steps, video models showing intermediate frames, audio TTS as it's synthesized), the streaming socket type uses the same `AsyncIterable[Modality]` shape:

```verbai
do
    frames <- Stream {
        model = runway-gen3
        input = Text "..."
        output = Video
    }
    frames |> ForEach SaveFrame "frames/"     -- save each frame as it arrives
```
- `provider=ollama` is a shorthand attribute on `Load Model`, equivalent to `Load Model { name = "qwen3:7b" ; provider = ollama }`.

## 10. Integrations

verbai is **integration-first**: scripts can talk to MCP servers, HTTP APIs, webhooks, WebSockets, local processes, databases, env vars, and the file system. All integration points are stdlib or first-party provider implementations — they compose with model verbs in any order, so a script can fetch context from an API, feed it to a model, post the result to a webhook, and stream progress over WebSocket.

### 8.1 MCP (Model Context Protocol)

MCP servers are first-class providers. The `MCPProvider` implementation wraps any MCP-compatible server and exposes its tools/resources/prompts as verbai verbs, with the modality-aware capability check enforced automatically.

```verbai
-- Connect to an MCP server (stdio transport, like a local subprocess)
Connect MCP "elevenlabs" {
    transport = stdio
    command   = "elevenlabs-mcp-server"
    args      = ["--port", "8080"]
}

-- Or HTTP transport
Connect MCP "elevenlabs-remote" {
    transport = http
    url       = "https://mcp.example.com/elevenlabs"
}

-- The MCP server's tools are now available as verbs.
-- Tool names map 1:1 to verbai verbs, prefixed with the server name.
do
    audio <- Run {
        provider = mcp:elevenlabs
        tool     = text_to_speech
        input    = { text = "Hello, world." ; voice_id = "Rachel" }
        output   = Audio "out.mp3"
    }
    SaveTo "out.mp3" audio
```

**What verbai gets from MCP automatically:**
- **Tool discovery**: `verbai mcp ls` lists tools from all connected MCP servers, with their typed inputs/outputs.
- **Capability check**: the tool's MCP input/output schema is mapped to verbai's modality types, so type errors are caught at compile time.
- **Resource reads**: MCP resources (file-like data exposed by a server) are usable as inputs via `Resource "name"` literals.
- **Prompt templates**: MCP prompt templates are usable via the `Prompt` verb.
- **Auth**: MCP servers carry their own auth metadata; verbai surfaces it through the same `Env` / `Secret` machinery as the rest of the language.

### 8.2 HTTP client

REST verbs (`HTTP.Get`, `HTTP.Post`, `HTTP.Put`, `HTTP.Patch`, `HTTP.Delete`) take structured inputs and return typed responses. Headers and bodies are native object literals. Response format is inferred from `Content-Type` or set explicitly.

```verbai
do
    resp <- HTTP.Post {
        url     = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = { "xi-api-api-key" = Env "ELEVENLABS_KEY" }
        body    = {
            text     = "Hello, world."
            model_id = "eleven_monolingual_v1"
        }
        response_format = Audio
    }
    SaveTo "out.mp3" resp
```

Auth helpers exist for common patterns (Bearer, Basic, API key headers) but any header can be passed explicitly. Connection pooling is automatic; per-request timeouts and retries are first-class verb arguments.

### 8.3 Webhooks

Two flavors — outbound (verbai calls a webhook) and inbound (verbai exposes an HTTP server that receives webhook calls).

**Outbound:**
```verbai
do
    HTTP.Post {
        url  = "https://hooks.slack.com/services/..."
        body = { text = "Pipeline complete." }
    }
```

**Inbound — verbai runs as a tiny HTTP service:**
```verbai
do
    Serve {
        port = 8080

        on POST "/webhook/inference" -> req -> do
            result <- Run { model = qwen37 ; input = req.body.prompt }
            Respond 200 { output = result }

        on GET  "/health" -> "OK"
    }
```

`Serve` blocks run forever (until Ctrl-C). Each handler is an ordinary `do` block; handlers can call model verbs, MCP tools, HTTP, file IO — anything else in the language. This is how a verbai script becomes a persistent service when needed.

### 8.4 WebSockets

```verbai
do
    stream <- WebSocket.Connect "wss://api.example.com/events"
    stream |> ForEach (event -> Print event)
```

Bidirectional — verbs can `Send` into a socket from any handler, including inside a `Serve` block, so a single verbai script can run a real-time WebSocket pipeline.

### 8.5 Local processes

```verbai
do
    output <- Exec "ffmpeg" ["-i", "in.mp4", "out.mp4"]
```

Stdout, stderr, and exit codes are returned as a structured value. Useful for shelling out to `ffmpeg`, `convert`, `whisper.cpp`, or any local binary that doesn't fit the provider pattern.

### 8.6 Environment variables / secrets

```verbai
Env "OPENAI_KEY"                       -- read env var, error if missing
Env "OPENAI_KEY" default = ""          -- with fallback
Secret "openai/key"                    -- read from OS secret store
                                         -- (Keychain on macOS, Credential
                                         --  Manager on Windows, libsecret
                                         --  on Linux)
```

Secrets are redacted in error messages, logs, and the `verbai repl` echo by default. Verbai flag `verbai run --show-secrets script.verbai` re-enables for local dev.

### 8.7 File IO

Standard verbs: `LoadFrom`, `SaveTo`, `AppendTo`, `Delete`, `ListDir`. Modality is inferred from extension or set explicitly with `as = ...`:

```verbai
text  <- LoadFrom "prompt.txt" as Text
image <- LoadFrom "cat.jpg"   as Image
SaveTo "out.png" image
```

### 8.8 Databases

Database access (`SQLite`, `Postgres`, `Redis`) is **deferred to v0.2** unless a v0.1 feature absolutely requires it. The integration surface is identical to MCP/HTTP — same verbs, same capability check. Tracked in Open Questions.

## 11. First-party provider catalog

verbai ships with **first-party providers for every major model API plus the most common local runtimes**. Each is a small Python class implementing the `Provider` ABC, declared as an optional extra in `pyproject.toml`. All providers register with `ProviderRegistry` and are accessible via `provider = name` in verbai scripts.

### 11.1 Remote / API providers (v0.1)

| Provider | Module | Pip extra | Notes |
|---|---|---|---|
| **MiniMax** (home team) | `providers/minimax.py` | bundled in `verbai[cloud]` | MiniMax-M3 / MiniMax-M2 / MiniMax H3 / MiniMax H3 Max. Full coverage across text, image, audio, video via one API key. No standalone extra — ships with the cloud bundle. |
| **OpenAI** | `providers/openai.py` | `verbai[openai]` | GPT-4o, GPT-4o-mini, o3, o4-mini, dall-e-3, gpt-image-1, whisper, tts-1, sora (when GA) |
| **Anthropic** | `providers/anthropic.py` | `verbai[anthropic]` | Claude Opus 4.5, Sonnet 4.5, Haiku 4.5; supports text + vision input |
| **Google Gemini** | `providers/google.py` | `verbai[google]` | Gemini 2.5 Pro/Flash, Imagen 4, Veo 3, Chirp 2 |
| **Mistral** | `providers/mistral.py` | `verbai[mistral]` | Mistral Large, Codestral, Pixtral 12B (vision) |
| **xAI** | `providers/xai.py` | `verbai[xai]` | Grok 3, Grok 3 mini; text + image understanding |
| **DeepSeek** | `providers/deepseek.py` | `verbai[deepseek]` | DeepSeek V3, R1; OpenAI-compatible API |
| **Cohere** | `providers/cohere.py` | `verbai[cohere]` | Command R+, Embed v3 |
| **HuggingFace** | `providers/huggingface.py` | `verbai[huggingface]` | Inference API for hosted models (any HF model with an inference endpoint) |
| **OpenRouter** | `providers/openrouter.py` | `verbai[openrouter]` | Meta-provider routing to 100+ models from one key |
| **AWS Bedrock** | `providers/bedrock.py` | `verbai[bedrock]` | Claude / Llama / Mistral / Titan via AWS; uses `boto3` |
| **Azure OpenAI** | `providers/azure_openai.py` | `verbai[azure]` | OpenAI models hosted on Azure (enterprise compliance) |
| **Vertex AI** | `providers/vertex.py` | `verbai[vertex]` | Gemini + Claude + Llama on Google Cloud |
| **Groq** | `providers/groq.py` | `verbai[groq]` | Fast inference for Llama, Mixtral, Gemma (sub-second latency) |
| **Together.ai** | `providers/together.py` | `verbai[together]` | Hosted open-weights (Llama, Qwen, DeepSeek) |
| **Fireworks.ai** | `providers/fireworks.py` | `verbai[fireworks]` | Fast hosted inference for open models |
| **Replicate** | `providers/replicate.py` | `verbai[replicate]` | Multi-model cloud inference (image, video, audio) |

### 11.2 Local runtime providers (v0.1)

| Provider | Module | Pip extra | Notes |
|---|---|---|---|
| **Ollama** | `providers/ollama.py` | `verbai[ollama]` | Local Ollama server; easiest local inference path |
| **llama.cpp** | `providers/llamacpp.py` | `verbai[llamacpp]` | Direct GGUF inference via `llama-cpp-python` |
| **vLLM** | `providers/vllm.py` | `verbai[vllm]` | High-throughput local serving |
| **LM Studio** | `providers/lmstudio.py` | `verbai[lmstudio]` | OpenAI-compatible local API exposed by LM Studio |
| **text-generation-inference** | `providers/tgi.py` | `verbai[tgi]` | HuggingFace TGI server (HTTP) |

### 11.3 Convenience extras

```bash
pip install verbai                        # base (no providers)
pip install verbai[local]                 # Ollama + llama.cpp + vLLM + LM Studio + TGI
pip install verbai[cloud]                 # All remote API providers, including MiniMax
pip install verbai[all]                   # Everything
```

The `[cloud]` and `[local]` meta-extras pull in the individual providers as dependencies so users don't have to enumerate.

### 11.4 Mixing providers in one script

The whole point of the provider model is that mixing is trivial:

```verbai
do
    img   <- Run { provider = openai    ; model = dall-e-3 ; input = Text "Sunset on Mars" ; output = Image "out.png" }
    desc  <- Run { provider = minimax   ; model = MiniMax-M3 ; input = img :+ "Describe" ; output = Text }
    audio <- Run { provider = openai    ; model = tts-1    ; input = desc ; output = Audio "out.mp3" }
    video <- Run { provider = replicate ; model = minimax-video ; input = img :+ audio ; output = Video "out.mp4" }
```

Three different providers, four different modalities, one script.

### 11.5 Adding a custom provider

Users can subclass `Provider` for a private or unsupported backend:

```python
from verbai.providers.base import Provider, Capability

class MyInternalLLM(Provider):
    capabilities = {
        "my-model-v1": Capability(
            inputs  = {Text},
            outputs = {Text},
            stream  = True,
            tools   = False,
        ),
    }

    def load_model(self, name, **kwargs): ...
    def run_inference(self, model, messages, **kwargs): ...
    def stream(self, model, messages, **kwargs): ...
```

Registered via `verbai.toml`:

```toml
[providers.my_internal]
module = "my_pkg.providers:MyInternalLLM"
config = { endpoint = "https://llm.internal.corp", api_key_env = "MY_LLM_KEY" }
```

## 12. Data flow & execution semantics

```
Source text
    │ lexer.py
    ▼
Tokens
    │ parser.py
    ▼
AST
    │ symbol_table.py
    │ typecheck.py
    ▼
Annotated AST
    │ interpreter.py
    ▼
Provider calls (Ollama / OpenAI / Anthropic / …)
    Stdlib calls (SaveTo, Format, …)
```

- Top-level declarative tasks run eagerly in source order; their side effects register in the env so the procedural body can reference them by name.
- `do` blocks are monadic — each step can fail and short-circuit; bindings are immutable.
- Streaming is explicit — verbs that stream return an `AsyncIterable[Token]` rather than a value; the interpreter handles backpressure and concurrency.
- Errors surface with source positions — parser records `line, column` on each AST node; runtime errors include `file:line:col: message`.
- Capability checks at parse-time — `Run Prompt { input: Image }` on a text-only Ollama model fails at parse time with "socket type mismatch". Modality, not just type, is checked.

## 13. Error handling & fallback patterns

Errors fall into three categories:

1. **Parse-time errors** — caught before execution begins (lexer, parser, type/socket mismatch). Exit code 2. All errors include `file:line:column: message` with a caret pointing at the offending token.
2. **Runtime errors** — provider errors (timeout, auth, rate limit, model not found, network down), user code errors, resource errors. Runtime raises `VerbError` carrying `source_pos`, `kind`, `message`, and optional `cause` chain. Exit code 1.
3. **Recoverable vs fatal** — distinguished by location. Inside `do`, errors short-circuit. Users catch with `try`/`catch`. At the top level, uncaught errors terminate the script.

**Four fallback patterns, all supported:**

```verbai
-- (a) Static fallback: catch and substitute a literal value
do
    result <- try {
        Run { provider = ollama ; model = qwen37 ; input = "..." }
    } catch ProviderError -> "Service unavailable, please retry."
    Print result
```

```verbai
-- (b) Single provider fallback: try the next verb on ProviderError
Run { provider = ollama ; model = qwen37 ; input = "..." }
    |> Fallback Run { provider = openai ; model = gpt-4o-mini ; input = "..." }
```

```verbai
-- (c) Multi-provider chain: try a list in order
Run { provider = ollama ; model = qwen37 ; input = "..." }
    |> Fallback [
        Run { provider = openai    ; model = gpt-4o-mini ; input = "..." },
        Run { provider = anthropic ; model = claude-haiku ; input = "..." },
    ]
```

```verbai
-- (d) Retry with exponential backoff, then provider fallback
do
    result <- Retry 3 (backoff = exponential) {
        Run { provider = ollama ; model = qwen37 ; input = "..." }
    } Catch ProviderTimeout -> Run { provider = openai ; model = gpt-4o-mini ; input = "..." }
    Print result
```

The `Fallback`, `Retry`, and `try`/`catch` combinators are **standard library functions** the interpreter calls into. Each provider error is automatically classified as transient (worth retry) vs permanent (skip to next fallback) based on the provider's own classification.

## 14. Testing strategy

| Layer | File(s) | Coverage target |
|---|---|---|
| Lexer | `tests/test_lexer.py` | 95%+ |
| Parser | `tests/test_parser.py` | 95%+ |
| Interpreter | `tests/test_interpreter.py` | 95%+ |
| Provider contract | `tests/test_provider_contract.py` | 100% (every first-party provider checked against shared protocol) |
| Providers (mock) | `tests/test_providers.py` | 95%+ |
| Providers (real) | `tests/integration/test_*_real.py` | opt-in via `pytest -m real_api` |
| End-to-end scripts | `tests/e2e/` | every `examples/*.verbai` runs and asserts expected output |

**Test defaults:**
- Linux + macOS + Windows
- Python 3.10, 3.11, 3.12, 3.13
- `pytest -m "not real_api"` is the default — no secrets required, no external services required
- Coverage gate: `pytest --cov=verbai --cov-fail-under=85` (critical-path modules targeted 95%+)

Real-API tests are documented in README; users run them locally with their own keys.

## 15. Distribution

**PyPI publish workflow (manual, v0.1):**
- Download the source tarball from the GitHub release (or build from a tagged commit)
- Build sdist + wheel locally: `python -m build`
- Publish locally: `twine upload dist/*` (using a local PyPI credential stored outside the repo)
- No CI, no GitHub Actions, no automated triggers — release is a deliberate local action

**First-time setup steps (executed during implementation phase):**
1. Create a PyPI API token at https://pypi.org/manage/account/token/ (scope: upload to `verbai` only)
2. Store it locally in `~/.pypirc` (NOT in the repo)
3. To release: `git tag v0.1.0 && git push --tags`, then download / build / upload as above

**Local installation for users:**
```bash
pip install verbai                  # base
pip install verbai[ollama]          # add Ollama provider
pip install verbai[openai]          # add OpenAI provider
pip install verbai[anthropic]       # add Anthropic provider
pip install verbai[google]          # add Google Gemini
pip install verbai[mistral]         # add Mistral
pip install verbai[xai]             # add xAI Grok
pip install verbai[deepseek]        # add DeepSeek
pip install verbai[cohere]          # add Cohere
pip install verbai[huggingface]     # add HuggingFace Inference API
pip install verbai[openrouter]      # add OpenRouter (meta-provider)
pip install verbai[bedrock]         # add AWS Bedrock
pip install verbai[azure]           # add Azure OpenAI
pip install verbai[vertex]          # add Vertex AI (GCP)
pip install verbai[groq]            # add Groq
pip install verbai[together]        # add Together.ai
pip install verbai[fireworks]       # add Fireworks.ai
pip install verbai[replicate]       # add Replicate
pip install verbai[llamacpp]        # add llama.cpp (local)
pip install verbai[vllm]            # add vLLM (local)
pip install verbai[lmstudio]        # add LM Studio (local)
pip install verbai[tgi]             # add text-generation-inference (local)
pip install verbai[local]           # meta: every local runtime
pip install verbai[cloud]           # meta: every remote API
pip install verbai[all]             # everything
```

## 16. CLI

```
verbai run <file.verbai>         # execute a script
verbai repl                      # interactive REPL
verbai fmt <file.verbai>         # format to stdout (or --write to file)
verbai check <file.verbai>       # parse + type-check, no execution
verbai --version                 # print version
```

## 17. Out of scope (this spec)

- Graphical editor / IDE (the language is text-based; GUI is a separate project if/when built)
- Training / fine-tuning loops
- Container / infrastructure orchestration
- Distributed execution (multiple machines)
- Browser-based execution

## 18. Open questions

None blocking the v0.1 spec. Items deferred to v0.2 or later:

**Deferred to v0.2:**
- Database providers (`SQLite`, `Postgres`, `Redis`) — same integration pattern as MCP/HTTP; deferred unless a v0.1 feature requires them
- LSP server for editor integration (syntax highlighting + autocomplete)
- `verbai watch` for hot-reload during script iteration

**Deferred to v0.3+:**
- Standard library growth: vector store, embeddings, document loaders
- Provider-side optimizations: batching, response caching, token accounting
- Distributed execution (multi-machine)
- Notebooks / live outputs (like Jupyter)

## 19. Glossary

- **Verb** — a callable unit in the language (`Load`, `Run`, `Pipe`, `SaveTo`, etc.)
- **Constant** — top-level `let` binding; visible to all subsequent code; lazy and memoized; no forward references.
- **Binding** — name-to-value association inside a `do` block (`x <- Run { ... }`). Immutable.
- **ForEach** — iteration verb that applies a verb or lambda to each element of a list.
- **ForEach.Parallel** — concurrent iteration with bounded `concurrency` and `on_error` policy.
- **Batch** — provider-batch-aware iteration that uses the provider's native batch API when available.
- **`Map`, `Filter`, `Fold`** — standard list combinators.
- **List comprehension** — `[expr | x <- list, ...]` syntax for declarative list construction.
- **`Async` / `Await`** — spawn background work; wait for completion.
- **`Race` / `All` / `Any`** — concurrency combinators over a list of verbs.
- **`Timeout`** — verb that cancels after N seconds.
- **Modality** — the kind of payload: `Text`, `Image`, `Audio`, `Video`. First-class types in verbai.
- **Modality literal** — typed syntax for inline content (`Image #b"..."`, `Audio #wav <...>`).
- **`:+`** — multi-modal composition operator; combines sockets of different modalities (e.g., `Image :+ Text`).
- **Vision** — usage pattern: `Image` input → `Text` output (image understanding). Built on the modality types, not a separate type.
- **TTS / STT** — usage patterns: text-to-speech and speech-to-text, built on `Text`/`Audio` primitives.
- **ImageGen / VideoGen** — usage patterns: text/image input → image/video output.
- **Socket type** — the input/output type of a verb's parameters, including modality tag.
- **Provider** — a pluggable backend implementation (Ollama, OpenAI, Anthropic, custom).
- **Capability surface** — the set of modalities a provider/model supports in input and output, plus streaming, tool use, etc.
- **Capability check** — parse-time validation that a verb call's socket modalities are supported.
- **`do` block** — monadic procedural block; binds step outputs to names
- **`Pipe`** — `|>` operator; forwards a value into a verb
- **`Fallback`** — combinator that tries the next expression on `ProviderError`
- **`Retry`** — combinator that retries N times with backoff before failing
- **try/catch** — error recovery inside `do` blocks.
- **MCP** — Model Context Protocol. JSON-RPC protocol for tool/resource/prompt exchange; verbai treats MCP servers as first-class providers.
- **MCP server** — a process or service that exposes tools/resources/prompts via the MCP protocol; verbai can `Connect MCP` and use its tools as verbs.
- **MCP transport** — `stdio` (subprocess) or `http` (HTTPS / SSE) wire format for MCP.
- **MCP tool** — a callable function exposed by an MCP server; verbai maps each one to a verb with typed inputs/outputs.
- **MCP resource** — a readable data source exposed by an MCP server; usable as a verbai input via `Resource "name"`.
- **Webhook** — an HTTP callback URL; verbai supports both outbound calls and inbound `Serve` handlers.
- **WebSocket** — bidirectional persistent connection; verbai exposes `Connect` / `Send` / `ForEach` verbs.
- **Serve** — the verbai inbound-webhook server mode; turns a script into a long-running HTTP service.
- **Env** — verbai verb for reading environment variables (`Env "KEY"`).
- **Secret** — verbai verb for reading from the OS secret store (Keychain / Credential Manager / libsecret). Values are redacted in logs.