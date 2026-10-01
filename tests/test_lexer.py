# Tests for the verbai lexer.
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

"""Lexer coverage: identifiers, numbers, strings, keywords, punctuation, errors."""

from __future__ import annotations

import pytest

from verbai.lexer import Lexer, Token, TokenType


def lex(source: str) -> list[Token]:
    """Return the tokens from ``source``, stripping the trailing EOF."""
    toks = Lexer(source, "<test>").tokenize()
    assert toks[-1].type is TokenType.EOF
    return toks[:-1]


def test_empty_source_yields_only_eof():
    toks = Lexer("", "<test>").tokenize()
    assert len(toks) == 1
    assert toks[0].type is TokenType.EOF


def test_identifiers_and_keywords():
    toks = lex("let x = foo_bar'")
    assert [t.type for t in toks] == [
        TokenType.LET,
        TokenType.IDENT,
        TokenType.ASSIGN,
        TokenType.IDENT,
    ]
    assert toks[1].value == "x"
    assert toks[3].value == "foo_bar'"


def test_integer_and_float_literals():
    toks = lex("42 3.14 0 .5")
    assert [t.type for t in toks] == [
        TokenType.INT,
        TokenType.FLOAT,
        TokenType.INT,
        TokenType.FLOAT,
    ]
    assert toks[0].value == "42"
    assert toks[1].value == "3.14"
    assert toks[3].value == ".5"


def test_string_literal_simple():
    toks = lex('"hello, world"')
    assert toks[0].type is TokenType.STRING
    assert toks[0].value == "hello, world"


def test_string_literal_with_escapes():
    toks = lex(r'"line1\nline2\ttab\\back\"quote"')
    assert toks[0].value == "line1\nline2\ttab\\back\"quote"


def test_unterminated_string_yields_error_token():
    toks = lex('"oops')
    assert toks[0].type is TokenType.ERROR


def test_line_comment_skipped():
    toks = lex("-- this is a comment\nlet x = 1")
    # Filter NEWLINE because the comment ends right before the newline; we want
    # only the actual tokens here.
    filtered = [t for t in toks if t.type is not TokenType.NEWLINE]
    assert [t.type for t in filtered] == [
        TokenType.LET,
        TokenType.IDENT,
        TokenType.ASSIGN,
        TokenType.INT,
    ]


def test_operators_and_punctuation():
    src = "+ - * / % == != < > <= >= |> <- = , ; : ( ) { } [ ] `"
    toks = lex(src)
    expected = [
        TokenType.PLUS,
        TokenType.MINUS,
        TokenType.STAR,
        TokenType.SLASH,
        TokenType.PERCENT,
        TokenType.EQ,
        TokenType.NEQ,
        TokenType.LT,
        TokenType.GT,
        TokenType.LE,
        TokenType.GE,
        TokenType.PIPE,
        TokenType.BIND,
        TokenType.ASSIGN,
        TokenType.COMMA,
        TokenType.SEMI,
        TokenType.COLON,
        TokenType.LPAREN,
        TokenType.RPAREN,
        TokenType.LBRACE,
        TokenType.RBRACE,
        TokenType.LBRACKET,
        TokenType.RBRACKET,
        TokenType.BACKTICK,
    ]
    assert [t.type for t in toks] == expected


def test_lambda_arrow():
    toks = lex("x -> x + 1")
    assert [t.type for t in toks] == [
        TokenType.IDENT,
        TokenType.LAMBDA,
        TokenType.IDENT,
        TokenType.PLUS,
        TokenType.INT,
    ]


def test_keyword_recognition():
    toks = lex("do end if then else case of try catch return True False Nil")
    assert [t.type for t in toks] == [
        TokenType.DO,
        TokenType.END,
        TokenType.IF,
        TokenType.THEN,
        TokenType.ELSE,
        TokenType.CASE,
        TokenType.OF,
        TokenType.TRY,
        TokenType.CATCH,
        TokenType.RETURN,
        TokenType.TRUE,
        TokenType.FALSE,
        TokenType.NIL,
    ]


def test_newlines_are_tokens():
    toks = lex("a\nb")
    assert [t.type for t in toks] == [
        TokenType.IDENT,
        TokenType.NEWLINE,
        TokenType.IDENT,
    ]


def test_source_position_after_newline():
    toks = lex("a\nb")
    # b should be at line 2
    assert toks[2].pos.line == 2
    assert toks[2].pos.col == 1


def test_unknown_character_yields_error():
    toks = lex("a $ b")
    assert any(t.type is TokenType.ERROR for t in toks)


def test_position_on_second_line_for_token_after_comment():
    toks = lex("a\n-- comment\nb")
    # last IDENT is b at line 3
    b = [t for t in toks if t.type is TokenType.IDENT and t.value == "b"][0]
    assert b.pos.line == 3
    assert b.pos.col == 1


def test_pipe_operator_is_token():
    toks = lex("x |> f")
    assert [t.type for t in toks] == [
        TokenType.IDENT,
        TokenType.PIPE,
        TokenType.IDENT,
    ]


def test_backtick_for_namespaced_identifiers():
    # Backtick is exposed so the parser can later allow namespaced identifiers
    # like `Env`.
    toks = lex("`name`")
    assert toks[0].type is TokenType.BACKTICK
    assert toks[1].type is TokenType.IDENT
    assert toks[2].type is TokenType.BACKTICK


@pytest.mark.parametrize(
    "source, expected_value",
    [
        ("123", "123"),
        ("0", "0"),
        ("9", "9"),
    ],
)
def test_various_int_values(source, expected_value):
    toks = lex(source)
    assert toks[0].value == expected_value


def test_string_with_backslash_before_quote():
    toks = lex(r'"say \"hi\""')
    assert toks[0].value == 'say "hi"'