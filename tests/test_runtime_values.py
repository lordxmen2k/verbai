# Tests for runtime Value types and arithmetic.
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

"""Direct unit tests for Value types, arithmetic, comparisons."""

from __future__ import annotations

import pytest

from verbai.runtime import (
    BoolValue,
    FloatValue,
    IntValue,
    ListValue,
    NilValue,
    ObjectValue,
    TextValue,
    add,
    sub,
    truediv,
    mod,
    mul,
    neg,
    eq,
    lt,
    gt,
    le,
    ge,
    ne,
    to_display_string,
)


def test_text_value_basics():
    v = TextValue("hello")
    assert v.value == "hello"


def test_int_value_arithmetic():
    a, b = IntValue(6), IntValue(3)
    assert add(a, b).value == 9
    assert sub(a, b).value == 3
    assert mul(a, b).value == 18
    assert truediv(a, b).value == 2
    assert mod(a, b).value == 0


def test_text_concat_through_add():
    assert add(TextValue("foo"), TextValue("bar")).value == "foobar"


def test_comparisons():
    assert eq(IntValue(1), IntValue(1)).value is True
    assert eq(IntValue(1), IntValue(2)).value is False
    assert lt(IntValue(1), IntValue(2)).value is True
    assert gt(IntValue(3), IntValue(2)).value is True
    assert le(IntValue(2), IntValue(2)).value is True
    assert ge(IntValue(3), IntValue(3)).value is True
    assert ne(IntValue(1), IntValue(2)).value is True


def test_list_value():
    lst = ListValue([IntValue(1), IntValue(2), IntValue(3)])
    assert len(lst.items) == 3
    assert lst.items[0].value == 1


def test_object_value():
    obj = ObjectValue({"a": IntValue(1), "b": TextValue("x")})
    assert obj.fields["a"].value == 1
    assert obj.fields["b"].value == "x"


def test_nil_and_bool_basics():
    assert NilValue() is not None
    assert BoolValue(True).value is True


def test_negation():
    assert neg(IntValue(5)).value == -5
    assert neg(FloatValue(2.5)).value == -2.5


def test_div_by_zero_raises():
    with pytest.raises((ZeroDivisionError, Exception)):
        truediv(IntValue(5), IntValue(0))


def test_to_display_string():
    assert to_display_string(TextValue("hi")) == "hi"
    assert to_display_string(IntValue(42)) == "42"
    assert to_display_string(BoolValue(True)) == "True"
    assert to_display_string(NilValue()) == "Nil"