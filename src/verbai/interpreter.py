# verbai — interpreter (stub; filled in by Tasks 7-8).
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

"""Tree-walking interpreter — stub until Tasks 7-8."""

from __future__ import annotations

from typing import Any


def execute_source(source: str, filename: str, ctx: Any) -> Any:
    """Execute ``source`` and return the value of the last expression.

    The real implementation is added by Tasks 7-8. Until then, we accept any
    input and return ``None``.
    """
    return None


__all__ = ["execute_source"]