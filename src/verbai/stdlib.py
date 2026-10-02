# verbai — built-in stdlib verbs.
#
# Copyright 2026 Gerald Enrique Nelson Mc Kenzie
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Built-in verbs available in every script: Print, LoadFrom, SaveTo, Env, Run, etc.

Each verb is a plain Python callable. The interpreter looks them up by name in
the global symbol table. Provider-specific behavior (Run, Fallback, Retry,
ForEach.Parallel) is layered on top via :class:`verbai.providers.ProviderRegistry`.
"""

from __future__ import annotations

import os
import sys
from typing import Any, Callable

from verbai.runtime import (
    ErrorKind,
    IntValue,
    ListValue,
    NilValue,
    ObjectValue,
    ProviderError,
    TextValue,
    Value,
    VerbError,
    to_display_string,
)


def _as_text(v: Any) -> str:
    """Coerce a verbai value to a string for file paths / env names."""
    if isinstance(v, TextValue):
        return v.value
    raise VerbError(ErrorKind.TYPE, f"expected Text, got {type(v).__name__}")


def _as_int(v: Any) -> int:
    if isinstance(v, IntValue):
        return v.value
    raise VerbError(ErrorKind.TYPE, f"expected Int, got {type(v).__name__}")


# ---------------------------------------------------------------------------
# Print
# ---------------------------------------------------------------------------


def _print(*args: Any, sep: Any = None, end: Any = None) -> NilValue:
    """Print values to stdout, joined by ``sep`` (default space), ending with ``end`` (default newline)."""
    sep_str = " " if sep is None else _as_text(sep)
    end_str = "\n" if end is None else _as_text(end)
    parts = [to_display_string(a) for a in args]
    sys.stdout.write(sep_str.join(parts) + end_str)
    sys.stdout.flush()
    return NilValue()


# ---------------------------------------------------------------------------
# LoadFrom / SaveTo
# ---------------------------------------------------------------------------


def _load_from(path: Any, as_: Any = None) -> Value:
    p = _as_text(path)
    if not os.path.exists(p):
        raise VerbError(ErrorKind.IO, f"file not found: {p}")
    with open(p, "r", encoding="utf-8") as f:
        text = f.read()
    if as_ is None:
        return TextValue(text)
    as_str = _as_text(as_)
    if as_str == "Text":
        return TextValue(text)
    if as_str == "Image":
        return ObjectValue(
            fields={
                "__path__": TextValue(p),
                "__type__": TextValue("Image"),
                "__size__": IntValue(len(text)),
            }
        )
    raise VerbError(ErrorKind.TYPE, f"unsupported `as_` type: {as_str}")


def _save_to(path: Any, data: Any) -> NilValue:
    p = _as_text(path)
    text = to_display_string(data)
    parent = os.path.dirname(p)
    if parent and not os.path.exists(parent):
        os.makedirs(parent, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return NilValue()


# ---------------------------------------------------------------------------
# Env
# ---------------------------------------------------------------------------


def _env(name: Any, default: Any = None) -> TextValue:
    key = _as_text(name)
    if default is None:
        v = os.environ.get(key)
        if v is None:
            raise VerbError(
                ErrorKind.NAME,
                f"environment variable not set: {key}",
            )
        return TextValue(v)
    if isinstance(default, TextValue):
        v = os.environ.get(key, default.value)
        return TextValue(v)
    raise VerbError(ErrorKind.TYPE, f"`default` for Env must be Text, got {type(default).__name__}")


# ---------------------------------------------------------------------------
# Run — model invocation via the provider registry
# ---------------------------------------------------------------------------


def _run(*args: Any, **kwargs: Any) -> Value:
    """``Run { provider = ... ; model = ... ; input = ... }`` (or positional)."""
    # Coerce keyword args from verbai values to Python primitives.
    raw: dict[str, Any] = {}
    for k, v in kwargs.items():
        if isinstance(v, Value):
            v = _coerce_for_provider(v)
        raw[k] = v
    for i, a in enumerate(args):
        if isinstance(a, Value):
            a = _coerce_for_provider(a)
        raw[f"_arg{i}"] = a
    provider_name = raw.get("provider", "mock")
    model = raw.get("model", "")
    input_data = raw.get("input")
    if input_data is None:
        raise VerbError(
            ErrorKind.ARITY,
            "Run requires an `input` field",
        )
    # Lazy import to avoid circular dependency at module load.
    from verbai.providers import get_provider

    provider = get_provider(provider_name)
    # Don't pass `model`/`input`/`provider` through **raw — they were already
    # handled above and would collide with the named kwargs of run_inference.
    passthrough = {
        k: v for k, v in raw.items() if k not in ("model", "input", "provider")
    }
    try:
        return provider.run_inference(model=model, input=input_data, **passthrough)
    except ProviderError:
        raise
    except Exception as exc:
        raise ProviderError(f"provider {provider_name!r} failed: {exc}") from exc


def _coerce_for_provider(v: Value) -> Any:
    """Best-effort conversion of a verbai value to a Python primitive for provider calls."""
    if isinstance(v, TextValue):
        return v.value
    if isinstance(v, IntValue):
        return v.value
    if isinstance(v, (FloatValue := __import__("verbai.runtime", fromlist=["FloatValue"]).FloatValue)):
        return v.value
    if isinstance(v, (BoolValue := __import__("verbai.runtime", fromlist=["BoolValue"]).BoolValue)):
        return v.value
    if isinstance(v, NilValue):
        return None
    if isinstance(v, ListValue):
        return [_coerce_for_provider(x) for x in v.items]
    if isinstance(v, ObjectValue):
        return {k: _coerce_for_provider(val) for k, val in v.fields.items()}
    return to_display_string(v)


# ---------------------------------------------------------------------------
# Fallback / Retry / ForEach.Parallel
# ---------------------------------------------------------------------------


def _fallback(*exprs: Any) -> Any:
    """Try each expression in order; return the first that succeeds without raising ProviderError."""
    last_err: Exception | None = None
    for e in exprs:
        try:
            return e
        except ProviderError as err:
            last_err = err
            continue
        except VerbError as err:
            # Non-provider errors propagate immediately.
            if err.kind is not ErrorKind.PROVIDER:
                raise
            last_err = err
    if last_err is not None:
        raise last_err
    raise VerbError(ErrorKind.ARITY, "Fallback requires at least one expression")


def _retry(n: Any, *body: Any, backoff: Any = None) -> Any:
    """Retry ``body`` up to ``n`` times. ``backoff`` is a string ('exponential' for v0.1)."""
    import time
    attempts = _as_int(n) if n is not None else 3
    backoff_kind = "exponential" if backoff is None else _as_text(backoff)
    last_err: Exception | None = None
    for i in range(attempts):
        try:
            return body[0] if len(body) == 1 else body
        except (ProviderError, VerbError) as err:
            last_err = err
            if i < attempts - 1 and backoff_kind == "exponential":
                time.sleep(min(2 ** i, 30))
    if last_err is not None:
        raise last_err
    raise VerbError(ErrorKind.RUNTIME, "retry failed without an error (unreachable)")


def _for_each(source: Any, fn: Any, **kwargs: Any) -> ListValue:
    """``ForEach list (x -> body)`` or ``ForEach.Parallel list (x -> body)``."""
    from verbai.interpreter import Interpreter  # type: ignore
    from verbai.runtime import RuntimeContext  # type: ignore

    items = source.items if isinstance(source, ListValue) else None
    if items is None:
        raise VerbError(ErrorKind.TYPE, f"for-each source must be a list, got {type(source).__name__}")

    parallel = kwargs.get("parallel", False)
    on_error = kwargs.get("on_error", "abort")

    if not parallel:
        results: list[Value] = []
        for item in items:
            result = fn(item)
            results.append(result)
        return ListValue(items=results)

    # Parallel execution via thread pool.
    from concurrent.futures import ThreadPoolExecutor, as_completed
    concurrency = kwargs.get("concurrency", 8)
    if not isinstance(concurrency, IntValue):
        raise VerbError(ErrorKind.TYPE, f"concurrency must be Int, got {type(concurrency).__name__}")
    max_workers = concurrency.value
    results_by_index: dict[int, Value] = {}
    errors: list[Exception] = []
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        future_to_idx = {ex.submit(fn, item): i for i, item in enumerate(items)}
        for fut in as_completed(future_to_idx):
            idx = future_to_idx[fut]
            try:
                results_by_index[idx] = fut.result()
            except Exception as exc:
                if on_error == "continue":
                    errors.append(exc)
                else:
                    raise exc
    ordered = [results_by_index[i] for i in sorted(results_by_index)]
    return ListValue(items=ordered)


# ---------------------------------------------------------------------------
# Return (only meaningful inside a function; outside, treated as no-op)
# ---------------------------------------------------------------------------


def _return(*args: Any) -> Any:
    """Signal return from the enclosing function. Handled specially by the interpreter."""
    if len(args) == 0:
        return NilValue()
    return args[0]


# ---------------------------------------------------------------------------
# Public registry of built-ins
# ---------------------------------------------------------------------------


def builtins() -> dict[str, Callable]:
    """Return a fresh dict of name -> callable for the built-in verbs."""
    return {
        "Print": _print,
        "LoadFrom": _load_from,
        "SaveTo": _save_to,
        "Env": _env,
        "Run": _run,
        "Fallback": _fallback,
        "Retry": _retry,
        "ForEach": _for_each,
        "Return": _return,
    }


__all__ = ["builtins"]
