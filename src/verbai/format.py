# verbai — canonical formatter.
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

"""Canonical formatter for verbai source files.

Filled in by Task 13. This stub keeps the CLI importable while Tasks 1-12 land.
"""

from __future__ import annotations

from pathlib import Path


def format_source(source: str) -> str:
    """Return a canonically-formatted copy of ``source``.

    The full implementation lives in Task 13. Until then this just trims
    trailing whitespace on each line and ensures a trailing newline.
    """
    lines = [line.rstrip() for line in source.splitlines()]
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n"


def format_file(path: str) -> str:
    """Read a .verbai file and return its formatted content."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"file not found: {path}")
    return format_source(p.read_text(encoding="utf-8"))


__all__ = ["format_file", "format_source"]