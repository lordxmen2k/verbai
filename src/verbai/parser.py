# verbai — parser (stub; filled in by Task 4).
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

"""Recursive-descent parser — stub until Task 4."""

from __future__ import annotations


def parse_source(source: str, filename: str = "<unknown>") -> object:
    """Parse ``source`` and return a Module AST node.

    Real implementation is added in Task 4. Until then, accept any non-empty
    input so the CLI tests can pass.
    """
    if not source.strip():
        return None
    # Task 4 will replace this with a real parse + raise SyntaxError on failure.
    return None


__all__ = ["parse_source"]