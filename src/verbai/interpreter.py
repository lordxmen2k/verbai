# verbai — tree-walking interpreter.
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

"""Tree-walking interpreter for verbai.

Walks a parsed :class:`Module` AST, evaluating expressions and executing
statements. Side effects (file IO, network calls) go through the
pluggable :mod:`verbai.stdlib` verbs.

The interpreter is a single class — :class:`Interpreter` — that owns the
execution context (symbol table, runtime registry) for a script run.
"""

from __future__ import annotations

from typing import Any, Callable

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
from verbai.runtime import (
    BoolValue,
    ErrorKind,
    FloatValue,
    FunctionValue,
    IntValue,
    ListValue,
    NilValue,
    ObjectValue,
    ProviderHandleValue,
    ProviderError,
    RuntimeContext,
    TextValue,
    Value,
    VerbError,
    add,
    eq,
    ge,
    gt,
    le,
    lt,
    mod,
    mul,
    ne,
    neg,
    sub,
    to_display_string,
    truediv,
)
from verbai.symbol_table import SymbolTable


# ---------------------------------------------------------------------------
# stdlib import is deferred to avoid a circular import at module load.
# ---------------------------------------------------------------------------


def _stdlib():
    from verbai import stdlib as s

    return s


# ---------------------------------------------------------------------------
# Interpreter
# ---------------------------------------------------------------------------


class Interpreter:
    """One-shot interpreter for a single :class:`Module`."""

    def __init__(self, ctx: RuntimeContext | None = None) -> None:
        self.ctx = ctx or RuntimeContext()
        self.globals = SymbolTable()
        self.scope = self.globals
        # Register built-in verbs (Print, LoadFrom, SaveTo, Env, Run, etc.)
        stdlib = _stdlib()
        for name, fn in stdlib.builtins().items():
            self.globals.define(name, fn)

    # ----- public entry points -----------------------------------------------

    def run_module(self, module: Module) -> Any:
        """Execute a parsed module. Returns the last expression's value (or None)."""
        self.scope = self.globals
        result: Any = None
        for stmt in module.statements:
            result = self.exec_stmt(stmt)
        return result

    # ----- statements --------------------------------------------------------

    def exec_stmt(self, stmt: Any) -> Any:
        if isinstance(stmt, LetDecl):
            return self.exec_let(stmt)
        if isinstance(stmt, DoBlock):
            return self.exec_do(stmt)
        if isinstance(stmt, ExprStmt):
            return self.eval_expr(stmt.expr)
        if isinstance(stmt, Bind):
            raise VerbError(
                ErrorKind.RUNTIME,
                "Bind statements are only valid inside `do` blocks",
                stmt.source_pos,
            )
        raise VerbError(
            ErrorKind.RUNTIME,
            f"unknown statement type: {type(stmt).__name__}",
            getattr(stmt, "source_pos", None),
        )

    def exec_let(self, stmt: LetDecl) -> None:
        value = self.eval_expr(stmt.value)
        self.scope.define(stmt.name, value, stmt.source_pos)

    def exec_do(self, stmt: DoBlock) -> Any:
        # A do-block has its own scope (for shadowing) but does NOT discard the
        # outer scope — bindings introduced here are visible after the block ends.
        outer = self.scope
        inner = outer.child()
        self.scope = inner
        try:
            result: Any = None
            for s in stmt.body:
                if isinstance(s, Bind):
                    value = self.eval_expr(s.value)
                    inner.define(s.name, value, s.source_pos)
                else:
                    # ExprStmt — execute, but allow Return to short-circuit
                    expr = s.expr if isinstance(s, ExprStmt) else s
                    if isinstance(expr, CallExpr) and isinstance(expr.callee, Identifier) and expr.callee.name == "Return":
                        ret_val = self._eval_call_args(expr.args)
                        if len(ret_val) == 0:
                            return None
                        return ret_val[0]
                    result = self.eval_expr(expr)
            return result
        finally:
            self.scope = outer

    # ----- expressions -------------------------------------------------------

    def eval_expr(self, expr: Any) -> Any:
        if isinstance(expr, IntLiteral):
            return IntValue(expr.value)
        if isinstance(expr, FloatLiteral):
            return FloatValue(expr.value)
        if isinstance(expr, StringLiteral):
            return TextValue(expr.value)
        if isinstance(expr, BoolLiteral):
            return BoolValue(expr.value)
        if isinstance(expr, NilLiteral):
            return NilValue()
        if isinstance(expr, Identifier):
            return self.scope.resolve(expr.name, expr.source_pos)
        if isinstance(expr, ListLiteral):
            return ListValue(items=[self.eval_expr(x) for x in expr.items])
        if isinstance(expr, ObjectLiteral):
            return ObjectValue(
                fields={k: self.eval_expr(v) for k, v in expr.fields}
            )
        if isinstance(expr, BinaryOp):
            return self.eval_binary(expr)
        if isinstance(expr, UnaryOp):
            return self.eval_unary(expr)
        if isinstance(expr, CallExpr):
            return self.eval_call(expr)
        if isinstance(expr, FieldAccess):
            obj = self.eval_expr(expr.obj)
            return self._field_access(obj, expr.name, expr.source_pos)
        if isinstance(expr, IndexAccess):
            obj = self.eval_expr(expr.obj)
            index = self.eval_expr(expr.index)
            return self._index_access(obj, index, expr.source_pos)
        if isinstance(expr, IfExpr):
            return self.eval_if(expr)
        if isinstance(expr, CaseExpr):
            return self.eval_case(expr)
        if isinstance(expr, LambdaExpr):
            return FunctionValue(
                params=expr.params,
                body=expr.body,
                closure=self.scope,
                source_pos=expr.source_pos,
            )
        if isinstance(expr, PipeExpr):
            value = self.eval_expr(expr.value)
            target = self.eval_expr(expr.target)
            return self._call_function(target, [PosArg(value=value, source_pos=expr.source_pos)], expr.source_pos)
        if isinstance(expr, TryCatch):
            return self.eval_try(expr)
        if isinstance(expr, ForEach):
            return self.eval_foreach(expr)
        if isinstance(expr, BlockExpr):
            return self.eval_block(expr)
        if isinstance(expr, DoBlock):
            return self.exec_do(expr)
        raise VerbError(
            ErrorKind.RUNTIME,
            f"unknown expression type: {type(expr).__name__}",
            getattr(expr, "source_pos", None),
        )

    def eval_binary(self, expr: BinaryOp) -> Any:
        # Short-circuit: `and` / `or` would belong here, but verbai v0.1 has
        # only the arithmetic + comparison ops, all eager.
        left = self.eval_expr(expr.left)
        right = self.eval_expr(expr.right)
        op = expr.op
        try:
            if op == "+":
                return add(left, right)
            if op == "-":
                return sub(left, right)
            if op == "*":
                return mul(left, right)
            if op == "/":
                return truediv(left, right)
            if op == "%":
                return mod(left, right)
            if op == "==":
                return eq(left, right)
            if op == "!=":
                return ne(left, right)
            if op == "<":
                return lt(left, right)
            if op == ">":
                return gt(left, right)
            if op == "<=":
                return le(left, right)
            if op == ">=":
                return ge(left, right)
        except VerbError:
            raise
        except Exception as exc:
            raise VerbError(ErrorKind.RUNTIME, str(exc), expr.source_pos) from exc
        raise VerbError(
            ErrorKind.RUNTIME,
            f"unknown binary operator: {op!r}",
            expr.source_pos,
        )

    def eval_unary(self, expr: UnaryOp) -> Any:
        if expr.op == "-":
            return neg(self.eval_expr(expr.operand))
        raise VerbError(
            ErrorKind.RUNTIME,
            f"unknown unary operator: {expr.op!r}",
            expr.source_pos,
        )

    def eval_call(self, expr: CallExpr) -> Any:
        callee = self.eval_expr(expr.callee)
        args = self._eval_call_args(expr.args)
        return self._call_function(callee, args, expr.source_pos)

    def _eval_call_args(self, args: list[Any]) -> list[PosArg | KeywordArg]:
        out: list[PosArg | KeywordArg] = []
        for a in args:
            if isinstance(a, PosArg):
                out.append(PosArg(value=self.eval_expr(a.value), source_pos=a.source_pos))
            elif isinstance(a, KeywordArg):
                out.append(KeywordArg(name=a.name, value=self.eval_expr(a.value), source_pos=a.source_pos))
        return out

    def _call_function(self, callee: Any, args: list[Any], source_pos: Any) -> Any:
        if isinstance(callee, FunctionValue):
            return self._call_user_function(callee, args, source_pos)
        if callable(callee):
            return self._call_builtin(callee, args, source_pos)
        raise VerbError(
            ErrorKind.TYPE,
            f"object of type {type(callee).__name__} is not callable",
            source_pos,
        )

    def _call_builtin(self, fn: Callable, args: list[PosArg | KeywordArg], source_pos: Any) -> Any:
        positional: list[Any] = []
        keyword: dict[str, Any] = {}
        for a in args:
            if isinstance(a, PosArg):
                positional.append(a.value)
            elif isinstance(a, KeywordArg):
                keyword[a.name] = a.value
        try:
            return fn(*positional, **keyword)
        except VerbError:
            raise
        except ProviderError:
            raise
        except Exception as exc:
            raise VerbError(ErrorKind.RUNTIME, str(exc), source_pos) from exc

    def _call_user_function(
        self, fn: FunctionValue, args: list[PosArg | KeywordArg], source_pos: Any
    ) -> Any:
        if len(args) != len(fn.params):
            raise VerbError(
                ErrorKind.ARITY,
                f"function expected {len(fn.params)} args, got {len(args)}",
                source_pos,
            )
        call_scope = fn.closure.child()
        for param, arg in zip(fn.params, args):
            value = arg.value if isinstance(arg, PosArg) else arg.value
            call_scope.define(param, value, source_pos)
        prev = self.scope
        self.scope = call_scope
        try:
            result: Any = None
            # Function body is a single expression.
            result = self.eval_expr(fn.body)
            return result
        finally:
            self.scope = prev

    def _field_access(self, obj: Any, name: str, source_pos: Any) -> Any:
        if isinstance(obj, ObjectValue):
            if name not in obj.fields:
                raise VerbError(
                    ErrorKind.NAME,
                    f"object has no field '{name}'",
                    source_pos,
                )
            return obj.fields[name]
        raise VerbError(
            ErrorKind.TYPE,
            f"cannot access field on {type(obj).__name__}",
            source_pos,
        )

    def _index_access(self, obj: Any, index: Any, source_pos: Any) -> Any:
        if isinstance(obj, ListValue) and isinstance(index, IntValue):
            try:
                return obj.items[index.value]
            except IndexError as exc:
                raise VerbError(
                    ErrorKind.RUNTIME,
                    f"list index {index.value} out of range",
                    source_pos,
                ) from exc
        if isinstance(obj, ObjectValue) and isinstance(index, TextValue):
            if index.value not in obj.fields:
                raise VerbError(
                    ErrorKind.NAME,
                    f"object has no field '{index.value}'",
                    source_pos,
                )
            return obj.fields[index.value]
        raise VerbError(
            ErrorKind.TYPE,
            f"cannot index {type(obj).__name__} with {type(index).__name__}",
            source_pos,
        )

    def eval_if(self, expr: IfExpr) -> Any:
        cond = self.eval_expr(expr.condition)
        if cond.truthy():
            return self.eval_expr(expr.then_branch)
        if expr.else_branch is not None:
            return self.eval_expr(expr.else_branch)
        return NilValue()

    def eval_case(self, expr: CaseExpr) -> Any:
        scrutinee = self.eval_expr(expr.scrutinee)
        for arm in expr.arms:
            pattern_value = self._match_pattern(arm.pattern, scrutinee)
            if pattern_value is _NO_MATCH:
                continue
            if arm.guard is not None:
                # Bind any pattern variables then evaluate the guard.
                saved = self._save_bindings()
                self._apply_pattern_bindings(arm.pattern, scrutinee, pattern_value, arm.source_pos)
                guard_result = self.eval_expr(arm.guard)
                self._restore_bindings(saved)
                if not guard_result.truthy():
                    continue
            # Bind and evaluate body.
            saved = self._save_bindings()
            self._apply_pattern_bindings(arm.pattern, scrutinee, pattern_value, arm.source_pos)
            try:
                return self.eval_expr(arm.body)
            finally:
                self._restore_bindings(saved)
        raise VerbError(
            ErrorKind.RUNTIME,
            "non-exhaustive case expression (no arm matched)",
            expr.source_pos,
        )

    def _match_pattern(self, pattern: Any, scrutinee: Any) -> Any:
        """Return a marker if the pattern matches. Used by :meth:`eval_case`."""
        if isinstance(pattern, CatchAll):
            return True
        # Default: literal-equality pattern.
        if isinstance(pattern, Identifier):
            return True  # identifier pattern always matches, binds the value
        # Otherwise evaluate the pattern as an expression and compare.
        pat_value = self.eval_expr(pattern)
        e = eq(pat_value, scrutinee)
        if isinstance(e, BoolValue) and e.value:
            return True
        return _NO_MATCH

    def _save_bindings(self) -> dict[str, Any]:
        return dict(self.scope._bindings)  # type: ignore[attr-defined]

    def _restore_bindings(self, saved: dict[str, Any]) -> None:
        self.scope._bindings = saved  # type: ignore[attr-defined]

    def _apply_pattern_bindings(
        self, pattern: Any, scrutinee: Any, _matched: Any, source_pos: Any
    ) -> None:
        if isinstance(pattern, CatchAll):
            return
        if isinstance(pattern, Identifier):
            # Don't bind `_` even though CatchAll is separate.
            if pattern.name != "_":
                self.scope.define(pattern.name, scrutinee, source_pos)
            return
        # Literal patterns don't introduce bindings.

    def eval_try(self, expr: TryCatch) -> Any:
        try:
            return self.eval_expr(expr.try_expr)
        except VerbError as err:
            pattern = expr.catch_pattern
            # The catch pattern is a string (identifier or '_') in our grammar.
            # Three cases:
            #   1. ``_``             -> always catch, no binding
            #   2. error-kind name   -> match by kind, no binding
            #   3. any other ident  -> bind the error to that name and catch
            if pattern == "_":
                return self.eval_expr(expr.catch_body)
            if pattern == err.kind.value:
                return self.eval_expr(expr.catch_body)
            if isinstance(err, ProviderError) and pattern == "ProviderError":
                return self.eval_expr(expr.catch_body)
            # Default: treat unknown identifier as a binding name.
            self.scope.define(pattern, err, expr.source_pos)
            return self.eval_expr(expr.catch_body)

    def eval_foreach(self, expr: ForEach) -> Any:
        source = self.eval_expr(expr.source_list)
        if not isinstance(source, ListValue):
            raise VerbError(
                ErrorKind.TYPE,
                f"for-each source must be a list, got {type(source).__name__}",
                expr.source_pos,
            )
        results: list[Value] = []
        for item in source.items:
            inner = self.scope.child()
            inner.define(expr.var_name, item, expr.source_pos)
            prev = self.scope
            self.scope = inner
            try:
                r = self.eval_expr(expr.body)
                results.append(r)
            finally:
                self.scope = prev
        return ListValue(items=results)

    def eval_block(self, expr: BlockExpr) -> Any:
        result: Any = None
        for s in expr.body:
            result = self.exec_stmt(s)
        if expr.final_expr is not None:
            result = self.eval_expr(expr.final_expr)
        return result


# Sentinel for non-matching patterns.
class _NoMatch:
    def __repr__(self) -> str:
        return "NO_MATCH"


_NO_MATCH = _NoMatch()


# ---------------------------------------------------------------------------
# Module entry points
# ---------------------------------------------------------------------------


def execute_source(
    source: str, filename: str = "<stdin>", ctx: RuntimeContext | None = None
) -> Any:
    """Parse + execute a verbai source string. Returns last value or None."""
    module = parse_source(source, filename)
    interp = Interpreter(ctx)
    return interp.run_module(module)


__all__ = ["Interpreter", "execute_source"]
