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


def run_file(path: str, default_provider: str = "mock") -> Any:
    """Read and execute a .verbai file. Returns the last expression's value."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"file not found: {path}")
    source = p.read_text(encoding="utf-8")
    ctx = RuntimeContext(provider=default_provider)
    interp = Interpreter()
    # Bind the real implementation when the interpreter module is available.
    try:
        from verbai.interpreter import execute_source  # type: ignore

        return execute_source(source, str(p), ctx)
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
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"file not found: {path}")
    source = p.read_text(encoding="utf-8")
    from verbai.parser import parse_source  # type: ignore

    parse_source(source, str(p))


__all__ = [
    "ErrorKind",
    "Interpreter",
    "ProviderError",
    "RuntimeContext",
    "SourcePos",
    "VerbError",
    "check_file",
    "run_file",
    "run_source",
]