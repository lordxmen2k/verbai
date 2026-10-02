# Tests for the symbol table / scoping.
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

"""Symbol table: define / resolve / nested scopes / shadowing."""

from __future__ import annotations

import pytest

from verbai.runtime import IntValue, VerbError, ErrorKind
from verbai.symbol_table import SymbolTable


def test_define_and_resolve():
    scope = SymbolTable()
    scope.define("x", IntValue(42), None)
    assert scope.resolve("x").value == 42


def test_undefined_raises():
    scope = SymbolTable()
    with pytest.raises(VerbError) as ei:
        scope.resolve("missing")
    assert ei.value.kind is ErrorKind.NAME


def test_nested_scope_resolves_outer():
    outer = SymbolTable()
    outer.define("x", IntValue(1), None)
    inner = outer.child()
    assert inner.resolve("x").value == 1


def test_shadowing_in_child_scope():
    outer = SymbolTable()
    outer.define("x", IntValue(1), None)
    inner = outer.child()
    inner.define("x", IntValue(2), None)
    assert inner.resolve("x").value == 2
    assert outer.resolve("x").value == 1


def test_redefine_in_same_scope_raises():
    scope = SymbolTable()
    scope.define("x", IntValue(1), None)
    with pytest.raises(VerbError):
        scope.define("x", IntValue(2), None)


def test_has_returns_true_for_bound():
    scope = SymbolTable()
    scope.define("x", IntValue(1), None)
    assert scope.has("x") is True
    assert scope.has("missing") is False


def test_names_returns_bounded():
    scope = SymbolTable()
    scope.define("a", IntValue(1), None)
    scope.define("b", IntValue(2), None)
    assert set(scope.names()) == {"a", "b"}