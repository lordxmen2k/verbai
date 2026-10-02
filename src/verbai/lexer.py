# verbai — tokenizer (lexer).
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

"""Hand-written tokenizer for verbai.

The lexer recognises:
    * identifiers and keywords (Haskell-flavored names: letters, digits,
      underscores, primes, with a leading letter/underscore)
    * integer and float literals
    * string literals with backslash escapes
    * operators and punctuation
    * line comments beginning with ``--``

Every token records its ``SourcePos``. The lexer never raises; it yields an
``ERROR`` token for unterminated strings or unknown characters, which the
parser then wraps in a ``SyntaxError`` with line/column information.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterator as TypingIterator

from verbai.source import SourceMap, SourcePos


class TokenType(str, Enum):
    """Every kind of token the lexer can produce.

    Inheriting from ``str`` lets us compare tokens with their literal value, but
    we still keep ``auto()`` to make iteration order deterministic.
    """

    IDENT = "IDENT"
    INT = "INT"
    FLOAT = "FLOAT"
    STRING = "STRING"
    TRUE = "TRUE"
    FALSE = "FALSE"
    NIL = "NIL"

    # Keywords
    LET = "LET"
    DO = "DO"
    END = "END"
    IF = "IF"
    THEN = "THEN"
    ELSE = "ELSE"
    CASE = "CASE"
    OF = "OF"
    TRY = "TRY"
    CATCH = "CATCH"
    RETURN = "RETURN"
    LAMBDA = "LAMBDA"  # ->

    # Operators / punctuation
    PLUS = "+"
    MINUS = "-"
    STAR = "*"
    SLASH = "/"
    PERCENT = "%"
    EQ = "=="
    NEQ = "!="
    LT = "<"
    GT = ">"
    LE = "<="
    GE = ">="
    PIPE = "|>"
    BIND = "<-"
    ASSIGN = "="
    COMMA = ","
    SEMI = ";"
    COLON = ":"
    DOT = "."
    BACKTICK = "`"
    BAR = "|"

    LPAREN = "("
    RPAREN = ")"
    LBRACE = "{"
    RBRACE = "}"
    LBRACKET = "["
    RBRACKET = "]"

    # Misc
    ARROW = "->"  # already covered by LAMBDA, kept for readability
    NEWLINE = "NEWLINE"  # significant at statement boundaries
    EOF = "EOF"
    ERROR = "ERROR"


@dataclass
class Token:
    type: TokenType
    value: str
    pos: SourcePos

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"Token({self.type.value}, {self.value!r}, {self.pos})"


# Map from identifier text to its keyword TokenType (or None for plain idents).
_KEYWORDS: dict[str, TokenType] = {
    "let": TokenType.LET,
    "do": TokenType.DO,
    "end": TokenType.END,
    "if": TokenType.IF,
    "then": TokenType.THEN,
    "else": TokenType.ELSE,
    "case": TokenType.CASE,
    "of": TokenType.OF,
    "try": TokenType.TRY,
    "catch": TokenType.CATCH,
    "return": TokenType.RETURN,
    "True": TokenType.TRUE,
    "False": TokenType.FALSE,
    "nil": TokenType.NIL,
    "Nil": TokenType.NIL,
}


# Punctuation / multi-character operators. Order matters — longest first.
_PUNCT: list[tuple[str, TokenType]] = [
    ("==", TokenType.EQ),
    ("!=", TokenType.NEQ),
    ("<=", TokenType.LE),
    (">=", TokenType.GE),
    ("|>", TokenType.PIPE),
    ("<-", TokenType.BIND),
    ("->", TokenType.LAMBDA),
    ("+", TokenType.PLUS),
    ("-", TokenType.MINUS),
    ("*", TokenType.STAR),
    ("/", TokenType.SLASH),
    ("%", TokenType.PERCENT),
    ("=", TokenType.ASSIGN),
    ("<", TokenType.LT),
    (">", TokenType.GT),
    (",", TokenType.COMMA),
    (";", TokenType.SEMI),
    (":", TokenType.COLON),
    (".", TokenType.DOT),
    ("`", TokenType.BACKTICK),
    ("|", TokenType.BAR),
    ("(", TokenType.LPAREN),
    (")", TokenType.RPAREN),
    ("{", TokenType.LBRACE),
    ("}", TokenType.RBRACE),
    ("[", TokenType.LBRACKET),
    ("]", TokenType.RBRACKET),
]


def _is_ident_start(ch: str) -> bool:
    return ch.isalpha() or ch == "_"


def _is_ident_continue(ch: str) -> bool:
    return ch.isalnum() or ch == "_" or ch == "'"


class Lexer:
    """Stateful lexer over a single source string.

    Usage::

        lex = Lexer(source, filename="script.verbai")
        for tok in lex.tokens():
            ...
    """

    def __init__(self, source: str, file: str = "<unknown>") -> None:
        self.src = source
        self.file = file
        self.map = SourceMap(source, file)

    # ------------------------------------------------------------------ API

    def tokens(self) -> TypingIterator[Token]:
        """Yield every token in the source, including synthetic NEWLINE/EOF."""
        while not self.map.eof:
            tok = self._next_token()
            if tok is None:
                continue  # whitespace or comment
            yield tok
        yield Token(TokenType.EOF, "", self.map.pos)

    def tokenize(self) -> list[Token]:
        """Return a list of all tokens (useful for parsers and tests)."""
        return list(self.tokens())

    # ----------------------------------------------------------- internals

    def _next_token(self) -> Token | None:
        ch = self.map.peek()
        if ch == " " or ch == "\t" or ch == "\r":
            self.map.advance()
            return None
        if ch == "\n":
            pos = self.map.pos
            self.map.advance()
            return Token(TokenType.NEWLINE, "\n", pos)
        if ch == "-" and self.map.peek(2) == "--":
            return self._consume_line_comment()
        # String literal
        if ch == '"':
            return self._consume_string()
        # Number literal (integer or float, including ".5")
        if ch.isdigit() or (ch == "." and len(self.map.peek(2)) >= 2 and self.map.peek(2)[1].isdigit()):
            return self._consume_number()
        # Identifier / keyword
        if _is_ident_start(ch):
            return self._consume_ident()
        # Punctuation / operators
        for text, ttype in _PUNCT:
            if self.map.peek(len(text)) == text:
                pos = self.map.pos
                self.map.advance(len(text))
                return Token(ttype, text, pos)
        # Unknown character
        pos = self.map.pos
        bad = self.map.peek()
        self.map.advance()
        return Token(TokenType.ERROR, bad, pos)

    def _consume_line_comment(self) -> None:
        while not self.map.eof and self.map.peek() != "\n":
            self.map.advance()
        return None

    def _consume_string(self) -> Token:
        start_pos = self.map.pos
        self.map.advance()  # opening "
        out: list[str] = []
        while not self.map.eof:
            ch = self.map.peek()
            if ch == '"':
                self.map.advance()
                return Token(TokenType.STRING, "".join(out), start_pos)
            if ch == "\n":
                # Strings cannot span lines unescaped in v0.1.
                return Token(TokenType.ERROR, "".join(out), start_pos)
            if ch == "\\":
                self.map.advance()
                if self.map.eof:
                    return Token(TokenType.ERROR, "".join(out), start_pos)
                esc = self.map.peek()
                self.map.advance()
                out.append(_decode_escape(esc))
                continue
            out.append(ch)
            self.map.advance()
        return Token(TokenType.ERROR, "".join(out), start_pos)  # unterminated

    def _consume_number(self) -> Token:
        start_pos = self.map.pos
        start_offset = self.map.offset
        is_float = False
        if not self.map.eof and self.map.peek() == ".":
            # Leading-dot float like ".5".
            is_float = True
            self.map.advance()
        else:
            while not self.map.eof and self.map.peek().isdigit():
                self.map.advance()
        if (
            not is_float
            and not self.map.eof
            and self.map.peek() == "."
            and self.map.peek(2)[1:2].isdigit()
        ):
            is_float = True
            self.map.advance()  # consume .
        if is_float:
            while not self.map.eof and self.map.peek().isdigit():
                self.map.advance()
        text = self.map.slice(start_offset, self.map.offset)
        if is_float:
            return Token(TokenType.FLOAT, text, start_pos)
        return Token(TokenType.INT, text, start_pos)

    def _consume_ident(self) -> Token:
        start_pos = self.map.pos
        start_offset = self.map.offset
        while not self.map.eof and _is_ident_continue(self.map.peek()):
            self.map.advance()
        text = self.map.slice(start_offset, self.map.offset)
        ttype = _KEYWORDS.get(text, TokenType.IDENT)
        return Token(ttype, text, start_pos)


def _decode_escape(ch: str) -> str:
    """Decode a single backslash escape. Unknown escapes pass through."""
    return {
        "n": "\n",
        "t": "\t",
        "r": "\r",
        '"': '"',
        "\\": "\\",
        "0": "\0",
    }.get(ch, ch)


__all__ = ["Lexer", "Token", "TokenType"]