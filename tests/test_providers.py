# Tests for the Provider abstraction and MockProvider.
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

"""Mock provider: records calls, returns canned responses, configurable errors."""

from __future__ import annotations

import pytest

from verbai.providers import Provider, ProviderError, get_provider, list_providers
from verbai.providers.mock import MockProvider
from verbai.runtime import TextValue


def test_mock_provider_records_calls():
    p = MockProvider()
    p.run_inference(model="echo", input="hi")
    assert len(p.calls) == 1
    assert p.calls[0]["model"] == "echo"
    assert p.calls[0]["input"] == "hi"


def test_mock_provider_default_response():
    p = MockProvider()
    result = p.run_inference(model="echo", input="hello")
    assert isinstance(result, TextValue)
    assert result.value == "echo: 'hello'"


def test_mock_provider_canned_response():
    p = MockProvider()
    p.responses["echo"] = "fixed reply"
    assert p.run_inference(model="echo", input="x").value == "fixed reply"


def test_mock_provider_raises_after_threshold():
    p = MockProvider()
    p.error_after = 1
    p.error_message = "boom"
    p.run_inference(model="m", input="x")  # call 1 OK
    with pytest.raises(ProviderError, match="boom"):
        p.run_inference(model="m", input="x")  # call 2 fails


def test_provider_registry_returns_mock_instance():
    p = get_provider("mock")
    assert isinstance(p, MockProvider)


def test_provider_registry_lists_known():
    providers = list_providers()
    assert "mock" in providers


def test_provider_registry_unknown_raises():
    with pytest.raises(ProviderError, match="unknown provider"):
        get_provider("nonexistent-xyz")


def test_provider_base_run_inference_unimplemented():
    p = Provider()
    with pytest.raises(NotImplementedError):
        p.run_inference(model="m", input="x")


def test_provider_default_stream_yields_full():
    p = Provider()
    p.run_inference = lambda model, input, **kw: TextValue(f"{model}:{input}")
    chunks = list(p.stream(model="m", input="x"))
    assert len(chunks) == 1


def test_load_model_default():
    p = Provider()
    assert p.load_model("name") == "name"