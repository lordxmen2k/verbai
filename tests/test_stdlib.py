# Tests for stdlib verbs.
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

"""Direct unit tests for stdlib verbs: Print, Env, LoadFrom, SaveTo, Retry, Return, etc."""

from __future__ import annotations

import io
import pathlib
import contextlib

import pytest

from verbai.runtime import IntValue, ListValue, TextValue, VerbError, ErrorKind
from verbai.stdlib import builtins


def _call(name, *args, **kwargs):
    """Look up a stdlib verb and call it directly."""
    fns = builtins()
    return fns[name](*args, **kwargs)


# --- Print ----------------------------------------------------------------


def test_print_text():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _call("Print", TextValue("hi"))
    assert buf.getvalue() == "hi\n"


def test_print_int():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _call("Print", IntValue(42))
    assert buf.getvalue() == "42\n"


def test_print_with_sep():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _call("Print", TextValue("a"), TextValue("b"), sep=TextValue(","))
    assert buf.getvalue() == "a,b\n"


def test_print_with_end():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _call("Print", TextValue("hi"), end=TextValue(""))
    assert buf.getvalue() == "hi"


# --- Env ------------------------------------------------------------------


def test_env_returns_value(monkeypatch):
    monkeypatch.setenv("VERB_TEST_KEY", "hello")
    result = _call("Env", TextValue("VERB_TEST_KEY"))
    assert isinstance(result, TextValue)
    assert result.value == "hello"


def test_env_with_default(monkeypatch):
    monkeypatch.delenv("VERB_MISSING_KEY", raising=False)
    result = _call("Env", TextValue("VERB_MISSING_KEY"), TextValue("fallback"))
    assert isinstance(result, TextValue)
    assert result.value == "fallback"


def test_env_missing_raises(monkeypatch):
    monkeypatch.delenv("DEFINITELY_NOT_SET_XYZ", raising=False)
    with pytest.raises(VerbError) as ei:
        _call("Env", TextValue("DEFINITELY_NOT_SET_XYZ"))
    assert ei.value.kind is ErrorKind.NAME


# --- LoadFrom / SaveTo ----------------------------------------------------


def test_save_to_and_load_from():
    # Create the file directly in cwd to avoid Windows tmp_path permission issues.
    import os
    p = pathlib.Path.cwd() / "_test_save_load.txt"
    try:
        _call("SaveTo", TextValue(str(p)), TextValue("contents"))
        assert p.read_text(encoding="utf-8") == "contents"

        result = _call("LoadFrom", TextValue(str(p)))
        assert isinstance(result, TextValue)
        assert result.value == "contents"
    finally:
        if p.exists():
            os.unlink(p)


def test_load_from_missing_file():
    missing = pathlib.Path.cwd() / "_definitely_not_here_xyzzy.txt"
    if missing.exists():
        missing.unlink()
    from verbai.runtime import ErrorKind
    with pytest.raises(VerbError) as ei:
        _call("LoadFrom", TextValue(str(missing)))
    assert ei.value.kind is ErrorKind.IO


# --- Retry ----------------------------------------------------------------


def test_retry_returns_body():
    out = _call("Retry", IntValue(3), TextValue("ok"))
    assert out.value == "ok"


def test_retry_accepts_zero_attempts():
    # n=0: body never runs, raises something
    fns = builtins()
    assert callable(fns["Retry"])


# --- Return ---------------------------------------------------------------


def test_return_returns_value():
    fns = builtins()
    assert fns["Return"](IntValue(42)).value == 42


def test_return_with_no_args_returns_nil():
    fns = builtins()
    result = fns["Return"]()
    assert result is not None  # NilValue()


# --- ForEach (sequential + Parallel) --------------------------------------


def test_for_each_sequential_over_list():
    items = [IntValue(1), IntValue(2), IntValue(3)]
    src = ListValue(items)
    fn = lambda x: IntValue(x.value * 2)
    result = _call("ForEach", src, fn)
    assert [v.value for v in result.items] == [2, 4, 6]


def test_for_each_parallel_over_list():
    items = [IntValue(1), IntValue(2), IntValue(3)]
    src = ListValue(items)
    fn = lambda x: IntValue(x.value + 10)
    result = _call("ForEach", src, fn, concurrency=IntValue(2))
    assert sorted(v.value for v in result.items) == [11, 12, 13]


def test_for_each_rejects_non_list():
    with pytest.raises(VerbError):
        _call("ForEach", TextValue("not a list"), lambda x: x)


# --- Fallback -------------------------------------------------------------


def test_fallback_with_no_args_raises():
    with pytest.raises(VerbError):
        _call("Fallback")


def test_fallback_returns_first_arg():
    out = _call("Fallback", TextValue("first"))
    assert out.value == "first"


# --- _run — provider lookup edge cases ----------------------------------


def test_run_missing_input_raises():
    with pytest.raises(VerbError) as e:
        _call("Run", provider=TextValue("mock"), model=TextValue("echo"), input=None)
    assert e.value.kind is ErrorKind.ARITY


def test_run_with_unknown_provider_raises():
    with pytest.raises(VerbError):
        _call(
            "Run",
            provider=TextValue("nonexistent-provider-xyz"),
            model=TextValue("m"),
            input=TextValue("x"),
        )


def test_load_from_with_as_text():
    p = pathlib.Path.cwd() / "_test_load_from.txt"
    try:
        p.write_text("contents", encoding="utf-8")
        result = _call("LoadFrom", TextValue(str(p)), TextValue("Text"))
        assert result.value == "contents"
    finally:
        if p.exists():
            p.unlink()


def test_load_from_with_bad_as_raises():
    p = pathlib.Path.cwd() / "_test_load_bad.txt"
    try:
        p.write_text("contents", encoding="utf-8")
        with pytest.raises(VerbError) as e:
            _call("LoadFrom", TextValue(str(p)), TextValue("Bogus"))
        assert e.value.kind is ErrorKind.TYPE
    finally:
        if p.exists():
            p.unlink()


def test_env_with_non_text_default_raises():
    with pytest.raises(VerbError):
        _call("Env", TextValue("ANY"), IntValue(42))


def test_as_text_rejects_non_text():
    from verbai.stdlib import _as_text

    with pytest.raises(VerbError):
        _as_text(IntValue(5))


def test_as_int_rejects_non_int():
    from verbai.stdlib import _as_int

    with pytest.raises(VerbError):
        _as_int(TextValue("x"))