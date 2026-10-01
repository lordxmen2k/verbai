# verbai

> **Visibly Enhanced Reasoning Blocks for AI.**
> A Haskell-flavored DSL for AI model orchestration.

verbai is a scripting language and PyPI package for composing and orchestrating AI model calls — local and cloud, text and multi-modal. It is text-based, has a hybrid syntax (declarative tasks + procedural body), and treats every integration as a pluggable provider: Ollama, OpenAI, Anthropic, Gemini, Mistral, xAI, DeepSeek, Cohere, HuggingFace, OpenRouter, AWS Bedrock, Azure OpenAI, Vertex AI, Groq, Together.ai, Fireworks.ai, Replicate, MCP servers, HTTP APIs, webhooks, WebSockets, and more.

## Status

🚧 **Pre-alpha.** v0.1 is being designed and built. The full language design spec is at [`docs/specs/2026-10-01-verbai-language-design.md`](docs/specs/2026-10-01-verbai-language-design.md). The v0.1 implementation plan is at [`docs/plans/`](docs/plans/).

## A taste of verbai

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

```verbai
-- multi-modal: text -> image -> description -> audio -> video
do
    img   <- Run { provider = openai    ; model = dall-e-3 ; input = Text "Sunset on Mars" ; output = Image "out.png" }
    desc  <- Run { provider = minimax   ; model = MiniMax-M3 ; input = img :+ "Describe" ; output = Text }
    audio <- Run { provider = openai    ; model = tts-1    ; input = desc ; output = Audio "out.mp3" }
    video <- Run { provider = replicate ; model = minimax-video ; input = img :+ audio ; output = Video "out.mp4" }
```

## Installation (when v0.1 ships)

```bash
pip install verbai                # base
pip install verbai[ollama]        # + Ollama provider
pip install verbai[openai]        # + OpenAI provider
pip install verbai[cloud]         # + every remote API (incl. MiniMax)
pip install verbai[local]         # + every local runtime
pip install verbai[all]           # everything
```

## CLI

```
verbai run <file.verbai>         # execute a script
verbai repl                      # interactive REPL
verbai fmt <file.verbai>         # format to stdout (or --write to file)
verbai check <file.verbai>       # parse + type-check, no execution
verbai --version                 # print version
```

## Design philosophy

verbai is an **octopus with tentacles**: a small, tight language core that reaches out to anything reachable from the runtime. The core handles language semantics, multi-modal types, error recovery, and capability checks; the tentacles are integrations — AI providers, MCP servers, HTTP APIs, webhooks, WebSockets, local processes, databases, env vars, and the file system. Every tentacle is implemented as a stdlib verb or a first-party provider; everything composes with everything else, in any order, in one script.

## License

Apache 2.0. See [LICENSE](LICENSE).
