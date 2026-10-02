# verbai — runtime values and execution context.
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

"""Runtime value types, errors, and the high-level interpreter entry points.

The full implementation is filled in by Tasks 6, 7, and 8 (plus stdlib). This
file will grow incrementally — each subsequent task adds more behaviour.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable


class ErrorKind(str, Enum):
    """Categorisation of runtime errors."""

    TYPE = "TypeError"
    NAME = "NameError"
    PROVIDER = "ProviderError"
    IO = "IOError"
    ARITY = "ArityError"
    DIVISION_BY_ZERO = "DivisionByZeroError"
    PARSE = "ParseError"
    CAPABILITY = "CapabilityError"
    RUNTIME = "RuntimeError"


@dataclass(frozen=True)
class SourcePos:
    """Position in a source file: 1-indexed line and column, plus filename."""

    file: str
    line: int
    col: int


@dataclass
class VerbError(Exception):
    """Runtime error carrying a source position, kind, and optional cause."""

    kind: ErrorKind
    message: str
    source_pos: SourcePos | None = None
    cause: Exception | None = field(default=None, repr=False)

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        loc = (
            f"{self.source_pos.file}:{self.source_pos.line}:{self.source_pos.col}"
            if self.source_pos
            else "<unknown>"
        )
        return f"{loc}: {self.kind.value}: {self.message}"


class ProviderError(VerbError):
    """Raised by a provider when a model call fails."""

    def __init__(
        self,
        message: str,
        source_pos: SourcePos | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(ErrorKind.PROVIDER, message, source_pos, cause)


# ---------------------------------------------------------------------------
# Value types — what the interpreter produces and consumes.
# ---------------------------------------------------------------------------


class Value:
    """Base class for verbai runtime values.

    Concrete subclasses are :class:`IntValue`, :class:`FloatValue`, etc.
    Values are immutable (with the exception of :class:`ListValue` and
    :class:`ObjectValue`, which behave like Python dicts / lists).
    """

    def truthy(self) -> bool:
        """What ``if``/``and``/``or`` see. False only for ``False`` and ``Nil``."""
        return True

    def type_name(self) -> str:
        return type(self).__name__

    def __repr__(self) -> str:  # pragma: no cover - debug
        return self.type_name()


@dataclass(frozen=True)
class IntValue(Value):
    value: int

    def truthy(self) -> bool:
        return self.value != 0

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class FloatValue(Value):
    value: float

    def truthy(self) -> bool:
        return self.value != 0.0

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class TextValue(Value):
    value: str

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class BoolValue(Value):
    value: bool

    def truthy(self) -> bool:
        return self.value

    def __str__(self) -> str:
        return "True" if self.value else "False"


@dataclass(frozen=True)
class NilValue(Value):
    def truthy(self) -> bool:
        return False

    def __str__(self) -> str:
        return "Nil"


@dataclass
class ListValue(Value):
    items: list[Value] = field(default_factory=list)

    def __str__(self) -> str:
        return "[" + ", ".join(str(x) for x in self.items) + "]"


@dataclass
class ObjectValue(Value):
    fields: dict[str, Value] = field(default_factory=dict)

    def __str__(self) -> str:
        body = ", ".join(f"{k} = {v}" for k, v in self.fields.items())
        return "{" + body + "}"


@dataclass
class FunctionValue(Value):
    """A user-defined function: parameters + body + defining scope."""

    params: list[str]
    body: Any  # AST node (Expr); evaluated lazily in the defining scope.
    closure: Any  # SymbolTable at definition time
    source_pos: Any = None

    def type_name(self) -> str:
        return "Function"


@dataclass
class ProviderHandleValue(Value):
    """A loaded model handle returned by ``Load Model ...``."""

    provider_name: str
    model_name: str

    def type_name(self) -> str:
        return f"ProviderHandle({self.provider_name}/{self.model_name})"


# ---------------------------------------------------------------------------
# Helpers for arithmetic and comparison.
# ---------------------------------------------------------------------------


def _coerce_num(a: Value, b: Value) -> tuple[float, float] | None:
    """Return (a, b) as floats if both are numeric, else None."""
    if isinstance(a, (IntValue, FloatValue)) and isinstance(b, (IntValue, FloatValue)):
        return (float(a.value), float(b.value))
    return None


def add(a: Value, b: Value) -> Value:
    """``+`` operator: numeric add or text concat."""
    nums = _coerce_num(a, b)
    if nums is not None:
        x, y = nums
        if isinstance(a, IntValue) and isinstance(b, IntValue) and float(x).is_integer() and float(y).is_integer():
            return IntValue(int(x + y))
        return FloatValue(x + y)
    if isinstance(a, TextValue) and isinstance(b, TextValue):
        return TextValue(a.value + b.value)
    raise VerbError(
        ErrorKind.TYPE,
        f"cannot add {a.type_name()} and {b.type_name()}",
    )


def sub(a: Value, b: Value) -> Value:
    nums = _coerce_num(a, b)
    if nums is None:
        raise VerbError(ErrorKind.TYPE, f"cannot subtract {a.type_name()} and {b.type_name()}")
    x, y = nums
    if isinstance(a, IntValue) and isinstance(b, IntValue):
        return IntValue(int(x - y))
    return FloatValue(x - y)


def mul(a: Value, b: Value) -> Value:
    nums = _coerce_num(a, b)
    if nums is None:
        raise VerbError(ErrorKind.TYPE, f"cannot multiply {a.type_name()} and {b.type_name()}")
    x, y = nums
    if isinstance(a, IntValue) and isinstance(b, IntValue):
        return IntValue(int(x * y))
    return FloatValue(x * y)


def truediv(a: Value, b: Value) -> Value:
    nums = _coerce_num(a, b)
    if nums is None:
        raise VerbError(ErrorKind.TYPE, f"cannot divide {a.type_name()} and {b.type_name()}")
    x, y = nums
    if y == 0:
        raise VerbError(ErrorKind.DIVISION_BY_ZERO, "division by zero")
    return FloatValue(x / y)


def mod(a: Value, b: Value) -> Value:
    if not (isinstance(a, IntValue) and isinstance(b, IntValue)):
        raise VerbError(ErrorKind.TYPE, "modulo requires integers")
    if b.value == 0:
        raise VerbError(ErrorKind.DIVISION_BY_ZERO, "modulo by zero")
    return IntValue(a.value % b.value)


def neg(a: Value) -> Value:
    if isinstance(a, IntValue):
        return IntValue(-a.value)
    if isinstance(a, FloatValue):
        return FloatValue(-a.value)
    raise VerbError(ErrorKind.TYPE, f"cannot negate {a.type_name()}")


def eq(a: Value, b: Value) -> Value:
    """Structural equality."""
    if type(a) is not type(b):
        return BoolValue(False)
    if isinstance(a, IntValue) and isinstance(b, IntValue):
        return BoolValue(a.value == b.value)
    if isinstance(a, FloatValue) and isinstance(b, FloatValue):
        return BoolValue(a.value == b.value)
    if isinstance(a, TextValue) and isinstance(b, TextValue):
        return BoolValue(a.value == b.value)
    if isinstance(a, BoolValue) and isinstance(b, BoolValue):
        return BoolValue(a.value == b.value)
    if isinstance(a, NilValue) and isinstance(b, NilValue):
        return BoolValue(True)
    if isinstance(a, ListValue) and isinstance(b, ListValue):
        if len(a.items) != len(b.items):
            return BoolValue(False)
        for x, y in zip(a.items, b.items):
            r = eq(x, y)
            if isinstance(r, BoolValue) and not r.value:
                return r
        return BoolValue(True)
    if isinstance(a, ObjectValue) and isinstance(b, ObjectValue):
        if a.fields.keys() != b.fields.keys():
            return BoolValue(False)
        for k in a.fields:
            r = eq(a.fields[k], b.fields[k])
            if isinstance(r, BoolValue) and not r.value:
                return r
        return BoolValue(True)
    return BoolValue(False)


def ne(a: Value, b: Value) -> Value:
    r = eq(a, b)
    if isinstance(r, BoolValue):
        return BoolValue(not r.value)
    return r


def lt(a: Value, b: Value) -> Value:
    nums = _coerce_num(a, b)
    if nums is not None:
        return BoolValue(nums[0] < nums[1])
    if isinstance(a, TextValue) and isinstance(b, TextValue):
        return BoolValue(a.value < b.value)
    raise VerbError(ErrorKind.TYPE, f"cannot compare {a.type_name()} and {b.type_name()}")


def gt(a: Value, b: Value) -> Value:
    nums = _coerce_num(a, b)
    if nums is not None:
        return BoolValue(nums[0] > nums[1])
    if isinstance(a, TextValue) and isinstance(b, TextValue):
        return BoolValue(a.value > b.value)
    raise VerbError(ErrorKind.TYPE, f"cannot compare {a.type_name()} and {b.type_name()}")


def le(a: Value, b: Value) -> Value:
    r_gt = gt(a, b)
    if isinstance(r_gt, BoolValue) and r_gt.value:
        return BoolValue(False)
    return eq(a, b)


def ge(a: Value, b: Value) -> Value:
    r_lt = lt(a, b)
    if isinstance(r_lt, BoolValue) and r_lt.value:
        return BoolValue(False)
    return eq(a, b)


def to_display_string(v: Value) -> str:
    """Stringify a value for ``Print`` and similar."""
    if isinstance(v, TextValue):
        return v.value
    if isinstance(v, NilValue):
        return "Nil"
    if isinstance(v, BoolValue):
        return "True" if v.value else "False"
    if isinstance(v, ListValue):
        return "[" + ", ".join(to_display_string(x) for x in v.items) + "]"
    if isinstance(v, ObjectValue):
        body = ", ".join(f"{k} = {to_display_string(v)}" for k, v in v.fields.items())
        return "{" + body + "}"
    return str(v)


# ---------------------------------------------------------------------------
# Stub entry points — fleshed out by later tasks.
# ---------------------------------------------------------------------------


class Interpreter:
    """Tree-walking interpreter.

    Created and extended by Tasks 7-12. For Task 1 this is a placeholder so
    the CLI can import the public symbols.
    """

    def __init__(self) -> None:
        self._impl: Callable[[str], Any] | None = None

    def run_source(self, source: str) -> Any:
        """Execute ``source verbatim and return the result of the last expression."""
        if self._impl is None:
            raise NotImplementedError(
                "Interpreter is not wired up yet — Tasks 6-8 in progress."
            )
        return self._impl(source)


@dataclass
class RuntimeContext:
    """Execution environment shared across an interpreter run."""

    provider: str = "mock"
    env: dict[str, str] = field(default_factory=lambda: dict(__import__("os").environ))


def _resolve_script(path: str) -> tuple[str, str]:
    """Return ``(source, display_label)``.

    1. If ``path`` exists on disk, read it.
    2. Otherwise, look inside the package's bundled ``examples/`` directory.
       This makes ``verbai run examples/01_hello.verbai`` work straight
       after ``pip install verbai``, even though the GitHub repo is private.
    """
    p = Path(path)
    if p.exists():
        return p.read_text(encoding="utf-8"), str(p)

    # Try the bundled package data.
    try:
        from importlib.resources import files

        bundled = files("verbai").joinpath(path)
        if hasattr(bundled, "read_text"):
            return bundled.read_text(encoding="utf-8"), str(path) + " (from installed package)"
    except (ModuleNotFoundError, FileNotFoundError, AttributeError):
        pass

    raise FileNotFoundError(f"file not found: {path}")


def run_file(path: str, default_provider: str = "mock") -> Any:
    """Read and execute a .verbai file. Returns the last expression's value."""
    source, label = _resolve_script(path)
    ctx = RuntimeContext(provider=default_provider)
    interp = Interpreter()
    # Bind the real implementation when the interpreter module is available.
    try:
        from verbai.interpreter import execute_source  # type: ignore

        return execute_source(source, label, ctx)
    except ImportError:  # pragma: no cover - covered in Task 7
        return interp.run_source(source)


def run_source(source: str, default_provider: str = "mock") -> Any:
    """Execute a verbai source string and return the last expression's value."""
    ctx = RuntimeContext(provider=default_provider)
    try:
        from verbai.interpreter import execute_source  # type: ignore

        return execute_source(source, "<stdin>", ctx)
    except ImportError:  # pragma: no cover
        interp = Interpreter()
        return interp.run_source(source)


def check_file(path: str) -> None:
    """Parse + structurally check a file without executing it."""
    source, _label = _resolve_script(path)
    from verbai.parser import parse_source  # type: ignore

    parse_source(source, str(path))


__all__ = [
    "BoolValue",
    "ErrorKind",
    "FloatValue",
    "FunctionValue",
    "IntValue",
    "Interpreter",
    "ListValue",
    "NilValue",
    "ObjectValue",
    "ProviderError",
    "ProviderHandleValue",
    "RuntimeContext",
    "SourcePos",
    "TextValue",
    "Value",
    "VerbError",
    "add",
    "check_file",
    "eq",
    "ge",
    "gt",
    "le",
    "lt",
    "mod",
    "mul",
    "ne",
    "neg",
    "run_file",
    "run_source",
    "sub",
    "to_display_string",
    "truediv",
]