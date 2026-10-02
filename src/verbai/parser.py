# verbai — recursive-descent parser.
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

"""Recursive-descent parser for verbai.

Grammar (informal):

    module       := (stmt NEWLINE?)* EOF
    stmt         := let_decl | do_block | task_decl | expr_stmt
    let_decl     := 'let' IDENT '=' expr
    do_block     := 'do' (bind | expr_stmt)* 'end'
    bind         := IDENT '<-' expr
    expr_stmt    := expr

    expr         := pipe_expr
    pipe_expr    := binary_expr ('|>' binary_expr)*         # right-assoc
    binary_expr  := unary_expr (binop unary_expr)*
    unary_expr   := ('-' | 'not')* postfix_expr
    postfix_expr := primary ( call | '.' IDENT | '[' expr ']' )*
    primary      := literal | IDENT | '(' expr ')' | list_lit
                  |  object_lit | if_expr | case_expr | lambda
                  |  try_catch | foreach

    call         := (pos_arg | keyword_block)*
    keyword_block:= '{' (IDENT '=' expr (';' | ',')?)* '}'
    list_lit     := '[' (expr (',' expr)*)? ']'
    object_lit   := '{' (IDENT '=' expr (';' | ',')?)* '}'

    if_expr      := 'if' expr 'then' expr ('else' expr)?
    case_expr    := 'case' expr 'of' arm+ 'end'
    arm          := pattern ('|' guard)? '->' expr
    pattern      := '_' | expr

    lambda       := param_list '->' expr
    param_list   := IDENT (',' IDENT)*
                 |  IDENT
    try_catch    := 'try' (expr | '{' stmt* expr '}') 'catch' pattern '->' expr
    foreach      := 'ForEach' ['.Parallel'] expr '(' param_list '->' expr ')'
                 |  'ForEach' ['.Parallel'] expr '(' param_list ')'

The parser is a single-pass recursive-descent walker. ``NEWLINE`` tokens are
treated as soft separators — discarded unless needed to end a statement.
"""

from __future__ import annotations

from typing import Any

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
from verbai.lexer import Lexer, Token, TokenType
from verbai.source import SourcePos


class ParseError(SyntaxError):
    """Raised on any parser-level error. Carries ``file:line:col`` info."""

    def __init__(self, message: str, pos: SourcePos) -> None:
        super().__init__(f"{pos}: {message}")
        self.pos = pos
        self.message = message


class Parser:
    """Recursive-descent parser over a stream of tokens.

    Usage::

        mod = Parser(Lexer(source, "file.verbai").tokenize()).parse()
    """

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    # ------------------------------------------------------------------ API

    def parse(self) -> Module:
        return self.parse_module()

    # --------------------------------------------------------------- helpers

    @property
    def cur(self) -> Token:
        return self.tokens[self.pos]

    def _peek_kind(self, offset: int = 0) -> TokenType:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return TokenType.EOF
        return self.tokens[idx].type

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _expect(self, ttype: TokenType, what: str) -> Token:
        if self.cur.type != ttype:
            raise ParseError(
                f"expected {what} ({ttype.value!r}), got {self.cur.type.value!r}",
                self.cur.pos,
            )
        return self._advance()

    def _match(self, *types: TokenType) -> Token | None:
        if self.cur.type in types:
            return self._advance()
        return None

    def _skip_newlines(self) -> None:
        while self.cur.type == TokenType.NEWLINE:
            self.pos += 1

    def _is_at_stmt_end(self) -> bool:
        return self.cur.type in (
            TokenType.NEWLINE,
            TokenType.EOF,
            TokenType.SEMI,
            TokenType.RBRACE,
            TokenType.END,
        )

    # --------------------------------------------------------- top level

    def parse_module(self) -> Module:
        start = self.cur.pos
        stmts: list[Any] = []
        self._skip_newlines()
        while self.cur.type != TokenType.EOF:
            stmt = self._parse_statement()
            if stmt is not None:
                stmts.append(stmt)
            # Consume trailing separator(s)
            while self.cur.type in (TokenType.NEWLINE, TokenType.SEMI):
                self.pos += 1
        # Drop trailing-empty trailing NEWLINE whitespace
        return Module(statements=stmts, source_pos=start)

    def _parse_statement(self) -> Any:
        if self.cur.type == TokenType.LET:
            return self._parse_let_decl()
        if self.cur.type == TokenType.DO:
            return self._parse_do_block()
        # Otherwise: expression statement
        expr = self._parse_expr()
        return ExprStmt(expr=expr, source_pos=expr.source_pos)

    # ---------------------------------------------------- declarations

    def _parse_let_decl(self) -> LetDecl:
        start = self._expect(TokenType.LET, "'let'").pos
        name_tok = self._expect(TokenType.IDENT, "identifier")
        params: list[str] = []
        # Function-decl form: ``let NAME (IDENT)+ '=' expr`` desugars to
        # ``let NAME = (\IDENT+ -> expr)``. If we see ``=`` immediately after
        # the name, this is a plain value binding.
        while self.cur.type == TokenType.IDENT:
            params.append(self.cur.value)
            self._advance()
        self._expect(TokenType.ASSIGN, "'='")
        body = self._parse_expr()
        if params:
            value: Any = LambdaExpr(params=params, body=body, source_pos=body.source_pos)
        else:
            value = body
        return LetDecl(name=name_tok.value, value=value, source_pos=start)

    def _parse_do_block(self) -> DoBlock:
        start = self._expect(TokenType.DO, "'do'").pos
        body: list[Any] = []
        self._skip_newlines()
        while self.cur.type != TokenType.END and self.cur.type != TokenType.EOF:
            if self.cur.type == TokenType.BIND or (
                self.cur.type == TokenType.IDENT
                and self._peek_kind(1) == TokenType.BIND
            ):
                body.append(self._parse_bind())
            else:
                expr = self._parse_expr()
                body.append(ExprStmt(expr=expr, source_pos=expr.source_pos))
            # Skip separators inside do block
            while self.cur.type in (TokenType.NEWLINE, TokenType.SEMI):
                self.pos += 1
        self._expect(TokenType.END, "'end'")
        return DoBlock(body=body, source_pos=start)

    def _parse_bind(self) -> Bind:
        # Either `name <- expr` (Bind) or `IDENT <- expr` after seeing BIND
        start_pos = self.cur.pos
        if self.cur.type == TokenType.BIND:
            raise ParseError("expected identifier before '<-'", self.cur.pos)
        name_tok = self._expect(TokenType.IDENT, "identifier")
        self._expect(TokenType.BIND, "'<-'")
        value = self._parse_expr()
        return Bind(name=name_tok.value, value=value, source_pos=start_pos)

    # ----------------------------------------------------------- expressions

    def _parse_expr(self) -> Any:
        # Skip leading newlines so multi-line constructs like
        # `let f x = \n    body` and `if cond then \n    a \n    else \n    b`
        # parse cleanly. Statement separators (newlines between statements)
        # are still respected at the statement level — see _parse_statement
        # and _parse_do_block.
        self._skip_newlines()
        return self._parse_pipe()

    def _parse_pipe(self) -> Any:
        # Right-associative:  a |> b |> c   ==   a |> (b |> c)
        left = self._parse_binary(0)
        if self.cur.type == TokenType.PIPE:
            pipe_tok = self._advance()
            # Right-associative: recurse into _parse_pipe to consume the rest.
            right = self._parse_pipe()
            return PipeExpr(value=left, target=right, source_pos=left.source_pos)
        return left

    # Precedence climbing for binary operators.
    _PREC: list[tuple[tuple[TokenType, ...], str]] = [
        ((TokenType.EQ, TokenType.NEQ), "equality"),
        ((TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE), "comparison"),
        ((TokenType.PLUS, TokenType.MINUS), "additive"),
        ((TokenType.STAR, TokenType.SLASH, TokenType.PERCENT), "multiplicative"),
    ]

    # Set of all binary-operator token kinds (built lazily so the parser class
    # can refer to it in static helpers).
    @staticmethod
    def _build_binop_tokens() -> set[TokenType]:
        out: set[TokenType] = set()
        for grp in (
            (TokenType.EQ, TokenType.NEQ),
            (TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE),
            (TokenType.PLUS, TokenType.MINUS),
            (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT),
        ):
            out |= set(grp)
        return out

    _BINOP_TOKENS: set[TokenType] = _build_binop_tokens()

    def _should_not_start_call(self) -> bool:
        """Heuristic: don't start a call when the next token is a short primary
        (literal or identifier) followed by a binary operator.

        Examples where we DO want a call:
        - ``Print "hi"``          -> cur is STRING, next is EOF/NEWLINE.
        - ``Print (1 + 2)``       -> cur is LPAREN.
        - ``Print { a = 1 }``     -> cur is LBRACE.
        - ``Print x ; 1``        -> cur is IDENT, next is SEMI.
        - ``Print x , 1``         -> cur is IDENT, next is COMMA.
        - ``Print x y``           -> cur is IDENT, next is IDENT — ambiguous
                                     but in practice this is ``Print(x y)``.

        Examples where we want NO call:
        - ``Print 10 - 4``        -> cur is INT, next is MINUS.
        - ``Print x + 1``         -> cur is IDENT, next is PLUS.
        - ``Print "a" * 3``       -> cur is STRING, next is STAR.
        """
        t = self.cur.type
        if t in (TokenType.LPAREN, TokenType.LBRACE, TokenType.LBRACKET):
            return False
        if t not in (TokenType.IDENT, TokenType.INT, TokenType.FLOAT, TokenType.STRING):
            return False
        nxt = self._peek_kind(1)
        if nxt in self._BINOP_TOKENS or nxt in (TokenType.PIPE, TokenType.BAR):
            return True
        return False

    def _parse_binary(self, min_prec: int) -> Any:
        left = self._parse_unary()
        prec = min_prec
        while True:
            op_tok = self._find_binary_op(prec)
            if op_tok is None:
                return left
            op_token, op_str = op_tok
            prec = self._prec_of(op_token.type)
            self._advance()  # consume op
            right = self._parse_binary(prec + 1)
            left = BinaryOp(
                op=op_str,
                left=left,
                right=right,
                source_pos=left.source_pos,
            )
        return left

    def _find_binary_op(
        self, min_prec: int
    ) -> tuple[Token, str] | None:
        for idx, (ttypes, _name) in enumerate(self._PREC):
            if idx < min_prec:
                continue
            if self.cur.type in ttypes:
                return (self.cur, self.cur.value)
        return None

    def _prec_of(self, ttype: TokenType) -> int:
        for idx, (ttypes, _name) in enumerate(self._PREC):
            if ttype in ttypes:
                return idx
        return len(self._PREC)

    def _parse_unary(self) -> Any:
        if self.cur.type == TokenType.MINUS:
            op_tok = self._advance()
            operand = self._parse_unary()
            return UnaryOp(
                op=op_tok.value,
                operand=operand,
                source_pos=op_tok.pos,
            )
        return self._parse_postfix()

    def _parse_postfix(self) -> Any:
        expr = self._parse_primary()
        while True:
            if self.cur.type == TokenType.DOT:
                self._advance()
                name_tok = self._expect(TokenType.IDENT, "field name")
                expr = FieldAccess(
                    obj=expr, name=name_tok.value, source_pos=expr.source_pos
                )
            elif self.cur.type == TokenType.LBRACKET:
                self._advance()
                index = self._parse_expr()
                self._expect(TokenType.RBRACKET, "']'")
                expr = IndexAccess(
                    obj=expr, index=index, source_pos=expr.source_pos
                )
            elif self._can_start_call() and not (
                self.cur.type == TokenType.IDENT
                and self._peek_kind(1) == TokenType.ASSIGN
            ):
                # A following `IDENT =` belongs to the OUTER call's keyword
                # args, not to this expression's postfix call chain.
                #
                # Also avoid greedy call detection when the next token is a
                # bare literal/identifier followed by a binary operator — that
                # is, `Print 10 - 4` should parse as `Print(10 - 4)`, not
                # `Print(10, -4)`. We require the first call arg to be enclosed
                # in `(` / `{` (a clear grouping), or the next token after a
                # short literal/ident to NOT be a binary operator.
                if self._should_not_start_call():
                    return expr
                args = self._parse_call_args()
                expr = CallExpr(
                    callee=expr, args=args, source_pos=expr.source_pos
                )
            else:
                return expr

    def _can_start_call(self) -> bool:
        # A call can be followed by another call arg or by a keyword block.
        # Valid arg-starters: any expression primary MINUS structural separators
        # (LAMBDA, END, NEWLINE, EOF, SEMI, RBRACE, RPAREN, RBRACKET, THEN,
        # ELSE, OF, BAR, COMMA, ASSIGN, BIND, COLON, ARROW).
        # NOTE: MINUS is NOT a call-starter — after a primary like `10`, the
        # following `-` is a binary op, not a new call. `f -4` is written as
        # `f (-4)` to pass a negative literal.
        t = self.cur.type
        if t in (
            TokenType.IDENT,
            TokenType.STRING,
            TokenType.INT,
            TokenType.FLOAT,
            TokenType.TRUE,
            TokenType.FALSE,
            TokenType.NIL,
            TokenType.LBRACE,
            TokenType.LBRACKET,
            TokenType.LPAREN,
            TokenType.IF,
            TokenType.CASE,
            TokenType.TRY,
            TokenType.DO,
            TokenType.RETURN,
        ):
            return True
        return False

    def _parse_call_arg(self) -> Any:
        """Parse one positional argument: a primary plus its postfix chain,
        but NOT another bare call.

        ``add3 1 2 3`` parses as three separate args, not as ``add3(1(2(3)))``,
        because we stop after the first postfix call. To pass the result of a
        call, wrap it in parens: ``f (g x)``.
        """
        expr = self._parse_primary()
        # Field access and index access are fine; just no further call.
        while self.cur.type in (TokenType.DOT, TokenType.LBRACKET):
            if self.cur.type == TokenType.DOT:
                self._advance()
                name_tok = self._expect(TokenType.IDENT, "field name")
                expr = FieldAccess(
                    obj=expr, name=name_tok.value, source_pos=expr.source_pos
                )
            else:  # LBRACKET
                self._advance()
                index = self._parse_expr()
                self._expect(TokenType.RBRACKET, "']'")
                expr = IndexAccess(
                    obj=expr, index=index, source_pos=expr.source_pos
                )
        return expr

    def _parse_call_args(self) -> list[Any]:
        args: list[Any] = []
        while self._can_start_call():
            if self.cur.type == TokenType.LBRACE:
                # Could be a keyword block or an object literal expression.
                # Look ahead: if the next non-space tokens are IDENT '=' we treat
                # it as keyword args.
                if self._peek_is_keyword_block():
                    args.extend(self._parse_keyword_block_as_args())
                    # After a keyword block, calls don't continue (no further args).
                    break
                # Otherwise it is an object literal — treat as a positional arg.
                value = self._parse_object_literal()
                args.append(PosArg(value=value, source_pos=value.source_pos))
            elif self.cur.type == TokenType.IDENT and self._peek_kind(1) == TokenType.ASSIGN:
                # Inline keyword argument: `key = value`. The value uses
                # `_parse_primary` only so a following positional arg of the
                # outer call is not consumed as a nested call.
                name_tok = self._advance()
                self._expect(TokenType.ASSIGN, "'='")
                value = self._parse_primary()
                if self.cur.type == TokenType.DOT:
                    self._advance()
                    field_tok = self._expect(TokenType.IDENT, "field name")
                    value = FieldAccess(obj=value, name=field_tok.value, source_pos=value.source_pos)
                args.append(KeywordArg(name=name_tok.value, value=value, source_pos=name_tok.pos))
            else:
                # Positional arg: parse a single primary plus postfix chain
                # BUT not another bare call — otherwise `f g x` parses as
                # `f(g(x))` instead of `f(g, x)`. Users wanting `f(g(x))` write
                # `f (g x)` (the inner parens make `g x` one primary arg).
                value = self._parse_call_arg()
                args.append(PosArg(value=value, source_pos=value.source_pos))
        return args

    def _peek_is_keyword_block(self) -> bool:
        # Look for `IDENT '='` (possibly with newlines) within the brace.
        # We scan up to 32 tokens deep for the pattern.
        depth = 0
        for i in range(self.pos, min(self.pos + 64, len(self.tokens))):
            t = self.tokens[i]
            if t.type == TokenType.LBRACE:
                depth += 1
                continue
            if t.type == TokenType.RBRACE:
                depth -= 1
                if depth == 0:
                    return False  # empty {}
                continue
            if depth == 1:
                if t.type == TokenType.IDENT and i + 1 < len(self.tokens):
                    nxt = self.tokens[i + 1].type
                    if nxt == TokenType.ASSIGN:
                        return True
                # If we see a non-keyword-shape token first, it's an object literal.
                return False
        return False

    def _parse_keyword_block_as_args(self) -> list[KeywordArg]:
        self._expect(TokenType.LBRACE, "'{'")
        args: list[KeywordArg] = []
        self._skip_newlines()
        while self.cur.type != TokenType.RBRACE and self.cur.type != TokenType.EOF:
            name_tok = self._expect(TokenType.IDENT, "field name")
            self._expect(TokenType.ASSIGN, "'='")
            value = self._parse_expr()
            args.append(KeywordArg(name=name_tok.value, value=value, source_pos=name_tok.pos))
            if self.cur.type in (TokenType.SEMI, TokenType.COMMA, TokenType.NEWLINE):
                self.pos += 1
                self._skip_newlines()
            else:
                break
        self._expect(TokenType.RBRACE, "'}'")
        return args

    # --------------------------------------------------------------- primaries

    def _parse_primary(self) -> Any:
        tok = self.cur
        ttype = tok.type
        # Special identifiers: ForEach or a lambda-start.
        if ttype == TokenType.IDENT:
            if tok.value == "ForEach":
                return self._parse_foreach()
            if self._is_lambda_start():
                return self._parse_lambda()
        if ttype == TokenType.INT:
            self._advance()
            return IntLiteral(value=int(tok.value), source_pos=tok.pos)
        if ttype == TokenType.FLOAT:
            self._advance()
            return FloatLiteral(value=float(tok.value), source_pos=tok.pos)
        if ttype == TokenType.STRING:
            self._advance()
            return StringLiteral(value=tok.value, source_pos=tok.pos)
        if ttype == TokenType.TRUE:
            self._advance()
            return BoolLiteral(value=True, source_pos=tok.pos)
        if ttype == TokenType.FALSE:
            self._advance()
            return BoolLiteral(value=False, source_pos=tok.pos)
        if ttype == TokenType.NIL:
            self._advance()
            return NilLiteral(source_pos=tok.pos)
        if ttype == TokenType.IDENT:
            # Generic identifier (ForEach and lambdas handled above).
            self._advance()
            return Identifier(name=tok.value, source_pos=tok.pos)
        if ttype == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expr()
            self._expect(TokenType.RPAREN, "')'")
            return expr
        if ttype == TokenType.LBRACKET:
            return self._parse_list_literal()
        if ttype == TokenType.LBRACE:
            return self._parse_object_literal()
        if ttype == TokenType.IF:
            return self._parse_if_expr()
        if ttype == TokenType.CASE:
            return self._parse_case_expr()
        if ttype == TokenType.TRY:
            return self._parse_try_catch()
        if ttype == TokenType.DO:
            # ``do ... end`` as an expression — needed for try-catch bodies
            # like ``try do x <- Run ... end catch err -> ... end``.
            return self._parse_do_block()
        if ttype == TokenType.IDENT and tok.value == "ForEach":
            return self._parse_foreach()
        # Lambda: maybe `params -> expr`
        if self._is_lambda_start():
            return self._parse_lambda()
        raise ParseError(
            f"unexpected token {tok.type.value!r} ({tok.value!r})",
            tok.pos,
        )

    def _parse_list_literal(self) -> ListLiteral:
        start = self._expect(TokenType.LBRACKET, "'['").pos
        items: list[Any] = []
        self._skip_newlines()
        if self.cur.type != TokenType.RBRACKET:
            items.append(self._parse_expr())
            self._skip_newlines()
            while self.cur.type == TokenType.COMMA:
                self._advance()
                self._skip_newlines()
                if self.cur.type == TokenType.RBRACKET:
                    break
                items.append(self._parse_expr())
                self._skip_newlines()
        self._expect(TokenType.RBRACKET, "']'")
        return ListLiteral(items=items, source_pos=start)

    def _parse_object_literal(self) -> ObjectLiteral:
        start = self._expect(TokenType.LBRACE, "'{'").pos
        fields: list[tuple[str, Any]] = []
        self._skip_newlines()
        while self.cur.type != TokenType.RBRACE and self.cur.type != TokenType.EOF:
            name_tok = self._expect(TokenType.IDENT, "field name")
            self._expect(TokenType.ASSIGN, "'='")
            value = self._parse_expr()
            fields.append((name_tok.value, value))
            if self.cur.type in (TokenType.SEMI, TokenType.COMMA, TokenType.NEWLINE):
                self.pos += 1
                self._skip_newlines()
            else:
                break
        self._expect(TokenType.RBRACE, "'}'")
        return ObjectLiteral(fields=fields, source_pos=start)

    def _parse_if_expr(self) -> IfExpr:
        start = self._expect(TokenType.IF, "'if'").pos
        cond = self._parse_expr()
        self._expect(TokenType.THEN, "'then'")
        self._skip_newlines()
        then_branch = self._parse_expr()
        else_branch: Any = None
        # Allow newlines between then-branch and `else`.
        self._skip_newlines()
        if self.cur.type == TokenType.ELSE:
            self._advance()
            self._skip_newlines()
            else_branch = self._parse_expr()
        # Optional trailing `end` for multi-line if/then/else blocks.
        self._skip_newlines()
        if self.cur.type == TokenType.END:
            self._advance()
        return IfExpr(
            condition=cond, then_branch=then_branch, else_branch=else_branch, source_pos=start
        )

    def _parse_case_expr(self) -> CaseExpr:
        start = self._expect(TokenType.CASE, "'case'").pos
        scrutinee = self._parse_expr()
        self._expect(TokenType.OF, "'of'")
        self._skip_newlines()
        arms: list[CaseArm] = []
        while self.cur.type not in (TokenType.END, TokenType.EOF):
            arm = self._parse_case_arm()
            arms.append(arm)
            self._skip_newlines()
            if self.cur.type == TokenType.SEMI:
                self._advance()
                self._skip_newlines()
        self._expect(TokenType.END, "'end'")
        return CaseExpr(arms=arms, scrutinee=scrutinee, source_pos=start)

    def _parse_case_arm(self) -> CaseArm:
        start = self.cur.pos
        # Pattern: `_` or an expression
        if self.cur.type == TokenType.IDENT and self.cur.value == "_":
            pattern = CatchAll(source_pos=self.cur.pos)
            self._advance()
        else:
            pattern = self._parse_expr()
        guard: Any = None
        if self.cur.type == TokenType.BAR:
            self._advance()
            guard = self._parse_expr()
        self._expect(TokenType.LAMBDA, "'->'")
        body = self._parse_expr()
        return CaseArm(pattern=pattern, guard=guard, body=body, source_pos=start)

    def _parse_lambda(self) -> LambdaExpr:
        # `params -> body` where params is one or more IDENTs.
        params: list[str] = []
        first = self._expect(TokenType.IDENT, "parameter name")
        params.append(first.value)
        while self.cur.type == TokenType.COMMA:
            self._advance()
            nxt = self._expect(TokenType.IDENT, "parameter name")
            params.append(nxt.value)
        self._expect(TokenType.LAMBDA, "'->'")
        body = self._parse_expr()
        return LambdaExpr(params=params, body=body, source_pos=first.pos)

    def _should_not_start_call(self) -> bool:
        """Heuristic: don't start a call when the next token is a short primary
        (literal or identifier) followed by a binary operator.

        Examples where we DO want a call:
        - ``Print "hi"``          -> cur is STRING, next is EOF/NEWLINE.
        - ``Print (1 + 2)``       -> cur is LPAREN.
        - ``Print { a = 1 }``     -> cur is LBRACE.
        - ``Print x ; 1``        -> cur is IDENT, next is SEMI.
        - ``Print x , 1``         -> cur is IDENT, next is COMMA.
        - ``Print x y``           -> cur is IDENT, next is IDENT — ambiguous
                                     but in practice this is ``Print(x y)``.

        Examples where we want NO call:
        - ``Print 10 - 4``        -> cur is INT, next is MINUS.
        - ``Print x + 1``         -> cur is IDENT, next is PLUS.
        - ``Print "a" * 3``       -> cur is STRING, next is STAR.
        """
        t = self.cur.type
        if t in (TokenType.LPAREN, TokenType.LBRACE, TokenType.LBRACKET):
            return False
        if t not in (TokenType.IDENT, TokenType.INT, TokenType.FLOAT, TokenType.STRING):
            return False
        nxt = self._peek_kind(1)
        if nxt in self._BINOP_TOKENS or nxt in (TokenType.PIPE, TokenType.BAR):
            return True
        return False

    def _is_lambda_start(self) -> bool:
        # Lambda can start with: IDENT followed (after optional comma-separated idents) by LAMBDA.
        if self.cur.type != TokenType.IDENT:
            return False
        i = self.pos
        while i < len(self.tokens) and self.tokens[i].type == TokenType.IDENT:
            i += 1
        while i < len(self.tokens) and self.tokens[i].type == TokenType.COMMA:
            i += 1
            if i < len(self.tokens) and self.tokens[i].type == TokenType.IDENT:
                i += 1
            else:
                break
        return (
            i < len(self.tokens)
            and self.tokens[i].type == TokenType.LAMBDA
        )

    def _parse_try_catch(self) -> TryCatch:
        start = self._expect(TokenType.TRY, "'try'").pos
        # The try body is either a single expression or a `{ ... }` block.
        if self.cur.type == TokenType.LBRACE:
            self._advance()
            body_stmts: list[Any] = []
            self._skip_newlines()
            while self.cur.type != TokenType.RBRACE and self.cur.type != TokenType.EOF:
                if self.cur.type == TokenType.LET:
                    body_stmts.append(self._parse_let_decl())
                else:
                    expr = self._parse_expr()
                    body_stmts.append(ExprStmt(expr=expr, source_pos=expr.source_pos))
                while self.cur.type in (TokenType.NEWLINE, TokenType.SEMI):
                    self.pos += 1
                self._skip_newlines()
            self._expect(TokenType.RBRACE, "'}'")
            try_expr: Any = BlockExpr(
                body=body_stmts, final_expr=None, source_pos=start
            )
        else:
            try_expr = self._parse_expr()
        self._skip_newlines()
        self._expect(TokenType.CATCH, "'catch'")
        # Pattern: either `_` or an identifier (or dotted path)
        if self.cur.type == TokenType.IDENT and self.cur.value == "_":
            pattern = "_"
            self._advance()
        else:
            name_tok = self._expect(TokenType.IDENT, "error pattern")
            pattern = name_tok.value
        self._expect(TokenType.LAMBDA, "'->'")
        catch_body = self._parse_expr()
        # Optional trailing `end` — useful when the try sits inside a do-block
        # and we want the closing `end` to disambiguate from an outer `end`.
        self._skip_newlines()
        if self.cur.type == TokenType.END:
            self._advance()
        return TryCatch(
            try_expr=try_expr, catch_pattern=pattern, catch_body=catch_body, source_pos=start
        )

    def _parse_foreach(self) -> ForEach:
        start = self._expect(TokenType.IDENT, "'ForEach'").pos
        parallel = False
        if self.cur.type == TokenType.DOT:
            self._advance()
            kw = self._expect(TokenType.IDENT, "'Parallel'")
            if kw.value != "Parallel":
                raise ParseError(
                    f"expected 'Parallel' after 'ForEach.', got {kw.value!r}",
                    kw.pos,
                )
            parallel = True
        # Use primary-only so the source list does not greedily consume the
        # `(` that opens the body. For complex expressions, bind them first:
        #   let inputs = get_inputs() in ForEach inputs (x -> ...).
        source_list = self._parse_primary()
        if self.cur.type == TokenType.LBRACKET:
            # Allow `expr[0]` here as a special case (no further postfix).
            self._advance()
            index = self._parse_primary()
            self._expect(TokenType.RBRACKET, "']'")
            source_list = IndexAccess(obj=source_list, index=index, source_pos=source_list.source_pos)
        self._expect(TokenType.LPAREN, "'('")
        param_tok = self._expect(TokenType.IDENT, "loop variable name")
        self._expect(TokenType.LAMBDA, "'->'")
        body = self._parse_expr()
        self._expect(TokenType.RPAREN, "')'")
        return ForEach(
            source_list=source_list,
            var_name=param_tok.value,
            body=body,
            parallel=parallel,
            concurrency=None,
            on_error=None,
            source_pos=start,
        )


# --------------------------------------------------------------------- API


def parse_source(source: str, filename: str = "<unknown>") -> Module:
    """Lex ``source`` and parse it into a :class:`Module`.

    Raises :class:`SyntaxError` on any parse failure, with ``file:line:col``
    info embedded in the message.
    """
    tokens = Lexer(source, file=filename).tokenize()
    parser = Parser(tokens)
    try:
        return parser.parse_module()
    except ParseError as exc:
        raise SyntaxError(str(exc)) from exc


__all__ = ["parse_source", "Parser", "ParseError"]
