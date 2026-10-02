# verbai — Mock provider for tests and examples.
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

"""A provider that records calls and returns configurable canned responses.

Used by the v0.1 example suite and by tests that need to exercise Run/Fallback
without touching a real model API. Auto-registered when ``provider = "mock"``
is requested.
"""

from __future__ import annotations

from typing import Any

from verbai.providers import Provider
from verbai.providers import register_provider
from verbai.runtime import (
    ErrorKind,
    IntValue,
    ProviderError,
    TextValue,
    Value,
    VerbError,
)


class MockProvider(Provider):
    """Records every call; returns ``f"<model>: {input!r}"`` by default."""

    name = "mock"

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.responses: dict[str, str] = {}
        self.error_after: int | None = None
        self.error_message: str = "mock provider error"

    def run_inference(self, model: str, input: Any, **kwargs: Any) -> Value:
        self.calls.append({"model": model, "input": input, "kwargs": dict(kwargs)})
        if self.error_after is not None and len(self.calls) > self.error_after:
            raise ProviderError(self.error_message)
        if model in self.responses:
            return TextValue(self.responses[model])
        return TextValue(f"{model}: {input!r}")


register_provider(MockProvider())


__all__ = ["MockProvider"]
