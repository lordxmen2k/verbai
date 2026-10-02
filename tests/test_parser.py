# Tests for the verbai parser.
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

"""Parser coverage: literals, operators, declarations, control flow."""

from __future__ import annotations

import pytest

from verbai.ast_nodes import (
    BinaryOp,
    Bind,
    BlockExpr,
    BoolLiteral,
    CallExpr,
    CaseArm,
    CaseExpr,
    CatchAll,
    DoBlock,
    ExprStmt,
    FieldAccess,
    FloatLiteral,
    ForEach,
    Identifier,
    IfExpr,
    IndexAccess,
    IntLiteral,
    KeywordArg,
    LambdaExpr,
    LetDecl,
    ListLiteral,
    Module,
    NilLiteral,
    ObjectLiteral,
    PipeExpr,
    PosArg,
    StringLiteral,
    TryCatch,
    UnaryOp,
)
from verbai.parser import parse_source


def parse(src: str) -> Module:
    """Parse ``src`` and assert we get a Module back."""
    mod = parse_source(src, "<test>")
    assert isinstance(mod, Module), f"expected Module, got {type(mod).__name__}"
    return mod


# ---------------------------------------------------------------------------
# Module + literals
# ---------------------------------------------------------------------------


def test_empty_source_yields_empty_module():
    mod = parse("")
    assert mod.statements == []


def test_int_literal_parses():
    mod = parse("42")
    [stmt] = mod.statements
    assert isinstance(stmt, ExprStmt)
    assert isinstance(stmt.expr, IntLiteral)
    assert stmt.expr.value == 42


def test_float_literal_parses():
    mod = parse("3.14")
    [stmt] = mod.statements
    assert isinstance(stmt, ExprStmt)
    assert isinstance(stmt.expr, FloatLiteral)
    assert stmt.expr.value == pytest.approx(3.14)


def test_string_literal_parses():
    mod = parse('"hello"')
    [stmt] = mod.statements
    assert isinstance(stmt.expr, StringLiteral)
    assert stmt.expr.value == "hello"


def test_bool_and_nil_literals():
    mod = parse("True\nFalse\nNil")
    types = [type(s.expr) for s in mod.statements if isinstance(s, ExprStmt)]
    assert types == [BoolLiteral, BoolLiteral, NilLiteral]
    assert mod.statements[0].expr.value is True
    assert mod.statements[1].expr.value is False


def test_identifier_parses():
    mod = parse("foo")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, Identifier)
    assert stmt.expr.name == "foo"


# ---------------------------------------------------------------------------
# Operators
# ---------------------------------------------------------------------------


def test_arithmetic_binary_ops():
    mod = parse("1 + 2 * 3")
    [stmt] = mod.statements
    # Should be 1 + (2 * 3) — multiplication binds tighter than addition.
    expr = stmt.expr
    assert isinstance(expr, BinaryOp) and expr.op == "+"
    assert isinstance(expr.left, IntLiteral) and expr.left.value == 1
    assert isinstance(expr.right, BinaryOp) and expr.right.op == "*"


def test_unary_minus():
    mod = parse("-x")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, UnaryOp)
    assert stmt.expr.op == "-"
    assert isinstance(stmt.expr.operand, Identifier)


def test_comparison_ops():
    mod = parse("a == b")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, BinaryOp)
    assert stmt.expr.op == "=="


def test_pipe_expr_desugars():
    mod = parse("x |> f")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, PipeExpr)
    assert isinstance(stmt.expr.value, Identifier)
    assert stmt.expr.value.name == "x"
    assert isinstance(stmt.expr.target, Identifier)
    assert stmt.expr.target.name == "f"


def test_pipe_right_associative_chain():
    mod = parse("a |> b |> c")
    [stmt] = mod.statements
    # a |> (b |> c) is the natural reading: pipe associates right.
    expr = stmt.expr
    assert isinstance(expr, PipeExpr)
    assert isinstance(expr.value, Identifier)
    assert isinstance(expr.target, PipeExpr)


# ---------------------------------------------------------------------------
# Let + do
# ---------------------------------------------------------------------------


def test_let_decl_parses():
    mod = parse("let x = 1")
    [stmt] = mod.statements
    assert isinstance(stmt, LetDecl)
    assert stmt.name == "x"
    assert isinstance(stmt.value, IntLiteral)
    assert stmt.value.value == 1


def test_let_decl_with_expression():
    mod = parse("let total = 1 + 2")
    [stmt] = mod.statements
    assert isinstance(stmt, LetDecl)
    assert stmt.name == "total"
    assert isinstance(stmt.value, BinaryOp)


def test_let_function_one_param_desugars_to_lambda():
    mod = parse("let double x = x * 2")
    [stmt] = mod.statements
    assert isinstance(stmt, LetDecl)
    assert stmt.name == "double"
    assert isinstance(stmt.value, LambdaExpr)
    assert stmt.value.params == ["x"]
    assert isinstance(stmt.value.body, LambdaExpr) is False
    # body is `x * 2` (a BinaryOp * Identifier "x" * IntLiteral 2)
    assert isinstance(stmt.value.body, BinaryOp)
    assert stmt.value.body.op == "*"


def test_let_function_multi_param():
    mod = parse("let add3 a b c = a + b + c")
    [stmt] = mod.statements
    assert isinstance(stmt, LetDecl)
    assert stmt.name == "add3"
    assert isinstance(stmt.value, LambdaExpr)
    assert stmt.value.params == ["a", "b", "c"]


def test_let_regular_binding_with_identifier_value_still_works():
    # Regression guard: `let x = y` must NOT be misparsed as `let x y = ...`.
    mod = parse("let x = y")
    [stmt] = mod.statements
    assert isinstance(stmt, LetDecl)
    assert stmt.name == "x"
    assert isinstance(stmt.value, Identifier)
    assert stmt.value.name == "y"


def test_do_block_with_bind_and_expr():
    src = (
        "do\n"
        "    x <- Run \"hello\"\n"
        "    Print x\n"
        "end\n"
    )
    mod = parse(src)
    [stmt] = mod.statements
    assert isinstance(stmt, DoBlock)
    bind, expr_stmt = stmt.body
    assert isinstance(bind, Bind)
    assert bind.name == "x"
    assert isinstance(bind.value, CallExpr)
    assert isinstance(expr_stmt, ExprStmt)
    assert isinstance(expr_stmt.expr, CallExpr)


def test_do_block_multiple_bindings():
    src = (
        "do\n"
        "    a <- Step1\n"
        "    b <- Step2 a\n"
        "    Return b\n"
        "end\n"
    )
    mod = parse(src)
    [stmt] = mod.statements
    assert isinstance(stmt, DoBlock)
    assert len(stmt.body) == 3


# ---------------------------------------------------------------------------
# if / case / lambda
# ---------------------------------------------------------------------------


def test_if_then_else_expression():
    mod = parse("if x == 0 then 1 else 2")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, IfExpr)
    assert isinstance(stmt.expr.then_branch, IntLiteral)
    assert stmt.expr.then_branch.value == 1
    assert isinstance(stmt.expr.else_branch, IntLiteral)
    assert stmt.expr.else_branch.value == 2


def test_case_with_guards():
    src = (
        "case score of\n"
        "    s | s > 0.9 -> \"great\"\n"
        "    s | s > 0.5 -> \"ok\"\n"
        "    _           -> \"fail\"\n"
        "end\n"
    )
    mod = parse(src)
    [stmt] = mod.statements
    assert isinstance(stmt.expr, CaseExpr)
    assert len(stmt.expr.arms) == 3
    # last arm is CatchAll
    assert isinstance(stmt.expr.arms[2].pattern, CatchAll)


def test_lambda_expr():
    mod = parse("x -> x + 1")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, LambdaExpr)
    assert stmt.expr.params == ["x"]
    assert isinstance(stmt.expr.body, BinaryOp)


# ---------------------------------------------------------------------------
# Collections and field access
# ---------------------------------------------------------------------------


def test_list_literal_empty_and_nonempty():
    mod = parse("[]\n[1, 2, 3]")
    empty = mod.statements[0].expr
    filled = mod.statements[1].expr
    assert isinstance(empty, ListLiteral)
    assert empty.items == []
    assert isinstance(filled, ListLiteral)
    assert [it.value for it in filled.items] == [1, 2, 3]


def test_object_literal_parses():
    mod = parse('{ name = "alice" ; age = 30 }')
    [stmt] = mod.statements
    assert isinstance(stmt.expr, ObjectLiteral)
    keys = [k for k, _ in stmt.expr.fields]
    assert keys == ["name", "age"]


def test_field_access_parses():
    mod = parse("obj.field")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, FieldAccess)
    assert stmt.expr.name == "field"


def test_index_access_parses():
    mod = parse("xs[0]")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, IndexAccess)


# ---------------------------------------------------------------------------
# Calls
# ---------------------------------------------------------------------------


def test_call_with_positional_arg():
    mod = parse('Print "hello"')
    [stmt] = mod.statements
    assert isinstance(stmt.expr, CallExpr)
    assert isinstance(stmt.expr.callee, Identifier)
    assert stmt.expr.callee.name == "Print"
    assert len(stmt.expr.args) == 1
    [arg] = stmt.expr.args
    assert isinstance(arg, PosArg)
    assert isinstance(arg.value, StringLiteral)


def test_call_with_keyword_args():
    mod = parse("Run { model = x ; input = \"hi\" }")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, CallExpr)
    assert all(isinstance(a, KeywordArg) for a in stmt.expr.args)
    assert [a.name for a in stmt.expr.args] == ["model", "input"]


def test_call_with_mixed_args():
    mod = parse('f 1 key = "v" 2')
    [stmt] = mod.statements
    assert isinstance(stmt.expr, CallExpr)
    assert len(stmt.expr.args) == 3
    assert isinstance(stmt.expr.args[0], PosArg)
    assert isinstance(stmt.expr.args[1], KeywordArg)
    assert isinstance(stmt.expr.args[2], PosArg)


# ---------------------------------------------------------------------------
# try / catch
# ---------------------------------------------------------------------------


def test_try_catch_parses():
    src = (
        'try {\n'
        '    Run { model = "x" }\n'
        '} catch ProviderError -> "fallback"\n'
    )
    mod = parse(src)
    [stmt] = mod.statements
    assert isinstance(stmt.expr, TryCatch)
    # The try body should be a BlockExpr containing the call.
    assert isinstance(stmt.expr.try_expr, BlockExpr)
    assert stmt.expr.catch_pattern == "ProviderError"


def test_try_catch_with_underscore_pattern():
    src = (
        'try Run { model = "x" }\n'
        "catch _ -> Nil\n"
    )
    mod = parse(src)
    [stmt] = mod.statements
    assert isinstance(stmt.expr, TryCatch)
    assert isinstance(stmt.expr.try_expr, CallExpr)
    assert stmt.expr.catch_pattern == "_"


# ---------------------------------------------------------------------------
# ForEach
# ---------------------------------------------------------------------------


def test_foreach_parses():
    mod = parse("ForEach inputs (x -> Print x)")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, ForEach)
    assert stmt.expr.parallel is False
    assert stmt.expr.var_name == "x"


def test_foreach_parallel_parses():
    mod = parse("ForEach.Parallel inputs (x -> Print x)")
    [stmt] = mod.statements
    assert isinstance(stmt.expr, ForEach)
    assert stmt.expr.parallel is True


# ---------------------------------------------------------------------------
# Round-trip-ish and source positions
# ---------------------------------------------------------------------------


def test_source_positions_are_accurate():
    src = "let x = 1\nlet y = 2"
    mod = parse(src)
    assert mod.source_pos.line == 1
    first, second = mod.statements
    assert first.source_pos.line == 1
    assert second.source_pos.line == 2


def test_binary_op_records_source_pos():
    mod = parse("1 + 2")
    [stmt] = mod.statements
    assert stmt.expr.source_pos.line == 1
    assert stmt.expr.source_pos.col == 1  # starts at first char


# ---------------------------------------------------------------------------
# Error cases — SyntaxError with position
# ---------------------------------------------------------------------------


def test_unexpected_token_raises_syntax_error():
    with pytest.raises(SyntaxError) as exc:
        parse("let = 1")  # missing name
    assert "1:" in str(exc.value)


def test_unterminated_string_raises_syntax_error():
    with pytest.raises(SyntaxError) as exc:
        parse('"oops')
    assert "1:" in str(exc.value)


def test_missing_end_raises_syntax_error():
    with pytest.raises(SyntaxError):
        parse("do\n    x <- 1\n")  # no closing `end`


def test_extra_close_brace_raises_syntax_error():
    with pytest.raises(SyntaxError):
        parse("}")


def test_top_level_binary_op_without_context_raises():
    # `+` cannot start a top-level statement.
    with pytest.raises(SyntaxError):
        parse("+ 1")


# ---------------------------------------------------------------------------
# Example-shaped inputs from the spec curriculum (existence only — executor
# lives in Task 7+).
# ---------------------------------------------------------------------------


def test_example_01_hello_parses():
    src = 'Print "hello, world"'
    mod = parse(src)
    assert isinstance(mod, Module)
    [stmt] = mod.statements
    assert isinstance(stmt, ExprStmt)


def test_example_03_variables_parses():
    src = (
        'let name = "Alice"\n'
        'let age  = 30\n'
        'Print name\n'
    )
    mod = parse(src)
    assert len(mod.statements) == 3


def test_example_06_conditionals_parses():
    src = (
        "if x > 0 then\n"
        '    Print "positive"\n'
        "else\n"
        '    Print "non-positive"\n'
        "end\n"
    )
    mod = parse(src)
    assert isinstance(mod, Module)


def test_example_10_lists_parses():
    src = "[1, 2, 3, 4, 5]"
    mod = parse(src)
    [stmt] = mod.statements
    assert isinstance(stmt.expr, ListLiteral)
    assert len(stmt.expr.items) == 5


def test_example_13_first_inference_parses():
    src = (
        'do\n'
        '    result <- Run { provider = "mock" ; model = "x" ; input = "hi" }\n'
        '    Print result\n'
        "end\n"
    )
    mod = parse(src)
    [stmt] = mod.statements
    assert isinstance(stmt, DoBlock)
