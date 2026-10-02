# verbai — symbol table for scope and name resolution.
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

"""Scope chain and name resolution for the verbai interpreter.

verbai bindings are immutable: ``define`` either succeeds (for a fresh
name in the current scope) or raises :class:`NameError`. Reassigning is
not allowed; rebind by introducing a new ``let`` at a deeper scope or by
shadowing with a nested ``do`` block.
"""

from __future__ import annotations

from typing import Any

from verbai.runtime import ErrorKind, VerbError


class SymbolTable:
    """A single lexical scope.

    Lookups walk the parent chain on miss. ``define`` always operates on the
    innermost scope — there is no global "set" from inside a nested scope.
    """

    __slots__ = ("_bindings", "_parent")

    def __init__(self, parent: "SymbolTable | None" = None) -> None:
        self._bindings: dict[str, Any] = {}
        self._parent = parent

    @property
    def parent(self) -> "SymbolTable | None":
        return self._parent

    def define(self, name: str, value: Any, source_pos: Any = None) -> None:
        """Bind ``name`` to ``value`` in this scope.

        Raises :class:`NameError` (a :class:`VerbError` subclass) if the name
        is already defined in this scope.
        """
        if name in self._bindings:
            raise VerbError(
                ErrorKind.NAME,
                f"name '{name}' is already defined in this scope",
                source_pos,
            )
        self._bindings[name] = value

    def resolve(self, name: str, source_pos: Any = None) -> Any:
        """Look up ``name`` in this scope or any parent scope.

        Raises :class:`NameError` if the name is not found.
        """
        scope: SymbolTable | None = self
        while scope is not None:
            if name in scope._bindings:
                return scope._bindings[name]
            scope = scope._parent
        raise VerbError(
            ErrorKind.NAME,
            f"name '{name}' is not defined",
            source_pos,
        )

    def has(self, name: str) -> bool:
        """True if ``name`` is bound in this scope chain."""
        scope: SymbolTable | None = self
        while scope is not None:
            if name in scope._bindings:
                return True
            scope = scope._parent
        return False

    def names(self) -> list[str]:
        """All names visible in this scope (does not include parents' hidden ones)."""
        return list(self._bindings.keys())

    def child(self) -> "SymbolTable":
        """Create a nested scope."""
        return SymbolTable(parent=self)


__all__ = ["SymbolTable"]
