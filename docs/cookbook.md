# verbai Cookbook

> A walk-through of the first few verbai examples, with prose.

This cookbook chapter mirrors the structure of *The C Programming Language* and *The C++ Programming Language*: one short chapter, one concept, one motivating example, exercises at the end.

## Chapter 1 — Hello, bindings, expressions, types

verbai is a tree-walking interpreter written in pure Python. The implementation lives in [`src/verbai/`](src/verbai/). Source → tokens → AST → runtime values, with one Python file per stage (`lexer.py`, `parser.py`, `interpreter.py`).

### 1.1 The smallest possible verbai script — `examples/01_hello.verbai`

```verbai
Print "hello, world"
```

Run it:

```
$ verbai run examples/01_hello.verbai
hello, world
```

`Print` is a built-in **verb** — a plain Python callable registered in the global symbol table. The interpreter looks it up by name and invokes it. All of verbai's built-in verbs (`Print`, `LoadFrom`, `SaveTo`, `Env`, `Run`, `Fallback`, `Retry`, `ForEach`, `Return`) are implemented in [`src/verbai/stdlib.py`](src/verbai/stdlib.py).

### 1.2 Immutable `let` bindings — `examples/02_constants.verbai`

```verbai
let PI = 3.14
let NAME = "verbai"
let MAX_TOKENS = 4096
Print PI
Print NAME
Print MAX_TOKENS
```

```
$ verbai run examples/02_constants.verbai
3.14
verbai
4096
```

`let NAME = EXPR` at module scope is an **immutable binding**. Re-declaring the same name in the same scope raises `NameError`; to rebind, shadow it with a nested `do` block (see 1.3) or use a deeper lexical scope. This is closer to Haskell's `let` than to a Python assignment.

### 1.3 Module `let` vs do-block `<-` — `examples/03_variables.verbai`

```verbai
let global = 100

do
    local <- 50
    Print (global + local)
    Print local
end

Print global
```

```
$ verbai run examples/03_variables.verbai
150
50
100
```

Inside a `do` block, `<-` binds a new name in a child scope. `local` is visible only inside the block. `global` is still visible (lexical scoping — child looks up parents). After the block ends, `local` is gone but `global` retains the module-level value.

### 1.4 Expressions — `examples/04_expressions.verbai`

```verbai
Print (1 + 2 * 3)               -- 7  (precedence: * before +)
Print ((1 + 2) * 3)             -- 9  (explicit grouping)
Print (10 - 4)                  -- 6
Print (10 / 3)                   -- 3.333...
Print ("Hello, " + "world!")    -- "Hello, world!"
Print (5 == 5)                  -- True
Print (5 < 10)                   -- True
```

```
$ verbai run examples/04_expressions.verbai
7
9
6
3.3333333333333335
Hello, world!
True
True
```

**Important:** `Print` does **not** parse like a C function call where `Print 10 - 4` would mean `Print(10-4)`. The verbai call is **explicit paren'd**: `Print (10 - 4)` is unambiguous. `Print 10 - 4` parses as `Print(10) - 4`, which is a runtime type error (you can't subtract an Int from Nil). Wrap binary expressions in parens.

### 1.5 Types — `examples/05_types.verbai`

```verbai
Print 42                                  -- Int
Print 3.14                                -- Float
Print "hello"                             -- Text
Print True                                -- Bool
Print False                               -- Bool
Print nil                                 -- Nil
Print ([1, 2, 3])                         -- List of Int
Print ({ name = "verbai" ; version = 0 }) -- Object
```

```
$ verbai run examples/05_types.verbai
42
3.14
hello
True
False
Nil
[1, 2, 3]
{name = verbai, version = 0}
```

Object literals use **semicolon** between entries, not `commas` — commas are for lists. To pass a list or object as a single argument to a function, wrap it in parens: `Print ([1, 2, 3])` and `Print ({ ... })`. Without the parens the `{ ... }` is parsed as a **keyword-block call** (`f { key = value }`), which is something we'll see in chapter 2 when we meet `Run`.

## Try it yourself

1. Add a new example `06_handles_example.verbai` that prints your name and the current year, using `let` bindings.
2. Modify `01_hello.verbai` to greet yourself instead of the world.
3. In `04_expressions.verbai`, what does `Print (10 / 4)` print? Why?
4. Try writing `Print { foo = "baz" }` (no outer parens). What error do you get?

## Coming up

- Chapter 2: conditionals, loops, functions, recursion, lists, objects, errors, and the first model call (`Run`).