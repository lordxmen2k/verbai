# verbai — source position helpers.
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

"""Source-position bookkeeping shared by the lexer, parser, and runtime."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourcePos:
    """Position in a source file: 1-indexed line and column, plus filename.

    Both ``line`` and ``col`` start at 1 to match the convention used by every
    mainstream editor and compiler error message.
    """

    file: str
    line: int
    col: int

    def advance(self, chars: str) -> "SourcePos":
        """Return a new position after consuming ``chars`` from the source."""
        line, col = self.line, self.col
        for ch in chars:
            if ch == "\n":
                line += 1
                col = 1
            else:
                col += 1
        return SourcePos(self.file, line, col)

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return f"{self.file}:{self.line}:{self.col}"


class SourceMap:
    """Tracks the cursor while scanning source text.

    The lexer owns one ``SourceMap`` per input and advances it as it consumes
    characters. The parser also uses a ``SourceMap`` so that nodes it constructs
    carry accurate positions.
    """

    __slots__ = ("file", "_src", "_offset", "_line", "_col")

    def __init__(self, source: str, file: str = "<unknown>") -> None:
        self.file = file
        self._src = source
        self._offset = 0
        self._line = 1
        self._col = 1

    @property
    def offset(self) -> int:
        return self._offset

    @property
    def pos(self) -> SourcePos:
        return SourcePos(self.file, self._line, self._col)

    @property
    def eof(self) -> bool:
        return self._offset >= len(self._src)

    def peek(self, n: int = 1) -> str:
        return self._src[self._offset : self._offset + n]

    def advance(self, n: int = 1) -> None:
        """Move the cursor forward by ``n`` characters, updating line/col."""
        end = min(self._offset + n, len(self._src))
        for ch in self._src[self._offset : end]:
            if ch == "\n":
                self._line += 1
                self._col = 1
            else:
                self._col += 1
        self._offset = end

    def slice(self, start: int, end: int) -> str:
        return self._src[start:end]


__all__ = ["SourceMap", "SourcePos"]