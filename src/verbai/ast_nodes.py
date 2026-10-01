# verbai — AST node definitions.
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

"""Dataclass AST nodes for verbai.

Every node carries a ``source_pos`` for accurate error messages. The structure
mirrors the spec's hybrid syntax: declarative tasks sit alongside a procedural
``do`` block that uses monadic ``<-`` bindings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from verbai.source import SourcePos


# ---------------------------------------------------------------------------
# Top-level statements
# ---------------------------------------------------------------------------


@dataclass
class Module:
    """A whole .verbai file: a sequence of top-level statements."""

    statements: list[Any]  # list[Stmt]
    source_pos: SourcePos


@dataclass
class LetDecl:
    """Top-level immutable binding: ``let NAME = EXPR``."""

    name: str
    value: Any  # Expr
    source_pos: SourcePos


@dataclass
class TaskDecl:
    """Declarative task surface (``Load Model ...`` / ``Run Prompt ...``).

    The v0.1 implementation treats the task surface as syntactic sugar over a
    function call into the same stdlib verbs the procedural body uses.
    """

    keyword: str  # the verb on the left of the declaration, e.g. "Load", "Run"
    args: list[Any]  # the trailing positional/keyword args
    source_pos: SourcePos


@dataclass
class DoBlock:
    """A ``do ... end`` procedural block."""

    body: list[Any]  # list[Stmt]
    source_pos: SourcePos


@dataclass
class Bind:
    """``x <- EXPR`` inside a ``do`` block."""

    name: str
    value: Any  # Expr
    source_pos: SourcePos


@dataclass
class ExprStmt:
    """An expression used as a statement (its value is ignored)."""

    expr: Any  # Expr
    source_pos: SourcePos


# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------


@dataclass
class Identifier:
    name: str
    source_pos: SourcePos


@dataclass
class IntLiteral:
    value: int
    source_pos: SourcePos


@dataclass
class FloatLiteral:
    value: float
    source_pos: SourcePos


@dataclass
class StringLiteral:
    value: str
    source_pos: SourcePos


@dataclass
class BoolLiteral:
    value: bool
    source_pos: SourcePos


@dataclass
class NilLiteral:
    source_pos: SourcePos


@dataclass
class ListLiteral:
    items: list[Any]  # list[Expr]
    source_pos: SourcePos


@dataclass
class ObjectLiteral:
    fields: list[tuple[str, Any]]  # ordered (key, value) pairs
    source_pos: SourcePos


@dataclass
class FieldAccess:
    obj: Any  # Expr
    name: str
    source_pos: SourcePos


@dataclass
class IndexAccess:
    obj: Any  # Expr
    index: Any  # Expr
    source_pos: SourcePos


@dataclass
class BinaryOp:
    op: str
    left: Any  # Expr
    right: Any  # Expr
    source_pos: SourcePos


@dataclass
class UnaryOp:
    op: str
    operand: Any  # Expr
    source_pos: SourcePos


@dataclass
class CallExpr:
    """A function call: ``F arg1 arg2`` or ``F { key = value }``."""

    callee: Any  # Expr
    args: list[Any]  # list[Arg] (positional + keyword)
    source_pos: SourcePos


@dataclass
class KeywordArg:
    name: str
    value: Any  # Expr
    source_pos: SourcePos


@dataclass
class PosArg:
    value: Any  # Expr
    source_pos: SourcePos


@dataclass
class IfExpr:
    """``if COND then A else B`` (used as an expression)."""

    condition: Any  # Expr
    then_branch: Any  # Expr
    else_branch: Any  # Expr | None
    source_pos: SourcePos


@dataclass
class CaseArm:
    """One arm of a ``case ... of ...`` expression."""

    pattern: Any  # Expr or CatchAll
    guard: Any  # Expr | None
    body: Any  # Expr
    source_pos: SourcePos


@dataclass
class CatchAll:
    """The ``_`` pattern in a case arm."""

    source_pos: SourcePos


@dataclass
class CaseExpr:
    arms: list[CaseArm]
    scrutinee: Any  # Expr
    source_pos: SourcePos


@dataclass
class LambdaExpr:
    params: list[str]
    body: Any  # Expr
    source_pos: SourcePos


@dataclass
class PipeExpr:
    """``x |> f`` desugars to ``f x``."""

    value: Any  # Expr
    target: Any  # Expr
    source_pos: SourcePos


@dataclass
class TryCatch:
    """``try EXPR catch Pattern -> EXPR``."""

    try_expr: Any  # Expr
    catch_pattern: Any  # str (identifier) or list[str]
    catch_body: Any  # Expr
    source_pos: SourcePos


@dataclass
class ForEach:
    """``ForEach list (x -> body)`` / ``ForEach.Parallel list ...``."""

    source_list: Any  # Expr
    var_name: str
    body: Any  # Expr
    parallel: bool
    concurrency: Any  # Expr | None
    on_error: str | None  # "continue" | "abort" | None
    source_pos: SourcePos


@dataclass
class BlockExpr:
    """``{ stmt; ... ; expr }`` — a block of statements ending in an expression.

    Used for try-block bodies and ``do`` blocks-as-expressions. The ``body``
    holds statements; the trailing expression (if any) is its value.
    """

    body: list[Any]  # list[Stmt]
    final_expr: Any  # Expr | None
    source_pos: SourcePos


__all__ = [
    "BinaryOp",
    "Bind",
    "BlockExpr",
    "BoolLiteral",
    "CallExpr",
    "CaseArm",
    "CaseExpr",
    "CatchAll",
    "DoBlock",
    "ExprStmt",
    "FieldAccess",
    "FloatLiteral",
    "ForEach",
    "Identifier",
    "IfExpr",
    "IndexAccess",
    "IntLiteral",
    "KeywordArg",
    "LambdaExpr",
    "LetDecl",
    "ListLiteral",
    "Module",
    "NilLiteral",
    "ObjectLiteral",
    "PipeExpr",
    "PosArg",
    "SourcePos",
    "StringLiteral",
    "TaskDecl",
    "TryCatch",
    "UnaryOp",
]