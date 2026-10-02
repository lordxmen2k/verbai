# Tests for the interpreter exercising under-covered language features.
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

"""Run verbai source directly to exercise interpreter code paths the
examples don't reach (case, pipe, lambda, try/catch recovery, etc.).
"""

from __future__ import annotations

import contextlib
import io

import pytest

from verbai.runtime import run_source, IntValue, TextValue


def _run(source: str) -> str:
    """Execute a script, capturing stdout. Returns the printed text."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_source(source, default_provider="mock")
    return buf.getvalue()


# --- if/else --------------------------------------------------------------


def test_if_branch_picks_then():
    out = _run(
        'let x = 5\n'
        'if x > 0 then\n'
        '    Print "positive"\n'
        'else\n'
        '    Print "non-positive"\n'
        'end\n'
    )
    assert "positive" in out


def test_if_branch_picks_else():
    out = _run(
        'let x = -1\n'
        'if x > 0 then\n'
        '    Print "positive"\n'
        'else\n'
        '    Print "non-positive"\n'
        'end\n'
    )
    assert "non-positive" in out


# --- Lambda / first-class functions ---------------------------------------


def test_lambda_as_value():
    out = _run(
        'let double = (x -> x * 2)\n'
        'Print (double 21)\n'
    )
    assert out.strip() == "42"


def test_lambda_through_for_each():
    out = _run('ForEach [1, 2, 3] (x -> Print (x + 10))\n')
    assert out.strip().splitlines() == ["11", "12", "13"]


# --- Pipe -----------------------------------------------------------------


def test_pipe_passes_result_through():
    # x |> Print is same as Print x.
    out = _run('42 |> Print\n')
    assert out.strip() == "42"


# --- Index access ---------------------------------------------------------


def test_list_index_access():
    out = _run(
        'let xs = [10, 20, 30]\n'
        'Print (xs[1])\n'
    )
    assert out.strip() == "20"


# --- Object literals ------------------------------------------------------


def test_object_field_access():
    out = _run(
        'let cfg = { host = "x"; n = 7 }\n'
        'Print cfg.host\n'
        'Print cfg.n\n'
    )
    assert out.strip().splitlines() == ["x", "7"]


# --- Case expression ------------------------------------------------------


def test_case_literal_match():
    out = _run(
        'case 2 of\n'
        '    1 -> Print "one"\n'
        '    2 -> Print "two"\n'
        '    _ -> Print "other"\n'
        'end\n'
    )
    assert out.strip() == "two"


def test_case_wildcard_branch():
    out = _run(
        'case 99 of\n'
        '    1 -> Print "one"\n'
        '    _ -> Print "other"\n'
        'end\n'
    )
    assert out.strip() == "other"


# --- try / catch ----------------------------------------------------------


def test_try_recovers_from_runtime_error():
    # The try body is `Print (1 / 0)`; the catch returns 0.
    # If recovery works, `out` becomes 0; otherwise the script raises.
    source = (
        "do\n"
        "    out <- try\n"
        "        Print (1 / 0)\n"
        "    catch err ->\n"
        "        0\n"
        "    end\n"
        "    Print out\n"
        "end\n"
    )
    out = _run(source)
    assert out.strip() == "0"


# --- Booleans / comparisons ----------------------------------------------


def test_boolean_equality_in_print():
    out = _run('Print (1 == 1)\n')
    assert out.strip() == "True"


def test_boolean_inequality():
    out = _run('Print (1 != 2)\n')
    assert out.strip() == "True"


# --- String concat ----------------------------------------------------------


def test_string_concat():
    out = _run('Print ("foo" + "bar")\n')
    assert out.strip() == "foobar"


# --- Float arithmetic ----------------------------------------------------


def test_float_division():
    out = _run('Print (10 / 3)\n')
    assert out.strip().startswith("3.33")


# --- Nil literal ---------------------------------------------------------


def test_nil_prints_nil():
    out = _run('Print nil\n')
    assert out.strip() == "Nil"


# --- Shadowing inside do blocks ------------------------------------------


def test_do_block_shadowing():
    out = _run(
        'let x = 1\n'
        'do\n'
        '    x <- 2\n'
        '    Print x\n'
        'end\n'
        'Print x\n'
    )
    assert out.strip().splitlines() == ["2", "1"]