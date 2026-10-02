# Tests for the MiniMax provider (offline unit tests; no network calls).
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

"""Unit tests for MiniMaxProvider. We stub the network call so no live API
is required (the integration test lives in test_examples.py under
``@pytest.mark.real_api``)."""

from __future__ import annotations

import json
from unittest import mock

import pytest

from verbai.providers import ProviderError, get_provider
from verbai.providers.minimax import ENV_VAR, MiniMaxProvider
from verbai.runtime import TextValue


def _fake_response(payload: dict, status: int = 200) -> mock.MagicMock:
    """Build a mock that mimics ``urllib.response.addinfourl``."""
    body = json.dumps(payload).encode("utf-8")
    resp = mock.MagicMock()
    resp.read.return_value = body
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    resp.status = status
    return resp


def test_provider_registers_under_minimax():
    p = get_provider("minimax")
    assert isinstance(p, MiniMaxProvider)


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    p = MiniMaxProvider(api_key=None)
    with pytest.raises(ProviderError, match=ENV_VAR):
        p.run_inference(model="MiniMax-M3", input="x")


def test_explicit_api_key_works_without_env(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    p = MiniMaxProvider(api_key="sk-test")
    with mock.patch("urllib.request.urlopen") as uopen:
        uopen.return_value = _fake_response(
            {"choices": [{"message": {"content": "hello"}}]}
        )
        result = p.run_inference(model="MiniMax-M3", input="hi")
    assert isinstance(result, TextValue)
    assert result.value == "hello"


def test_sends_bearer_auth_and_payload(monkeypatch):
    captured: dict = {}

    def fake_urlopen(req, timeout=None):
        captured["url"] = req.full_url
        captured["method"] = req.get_method()
        captured["auth_header"] = req.get_header("Authorization")
        captured["content_type"] = req.get_header("Content-type")
        captured["body"] = json.loads(req.data.decode("utf-8"))
        captured["timeout"] = timeout
        return _fake_response({"choices": [{"message": {"content": "ok"}}]})

    p = MiniMaxProvider(api_key="sk-abc")
    with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
        p.run_inference(model="MiniMax-M3", input="hello", max_completion_tokens=42)

    assert captured["url"] == "https://api.minimax.io/v1/chat/completions"
    assert captured["method"] == "POST"
    assert captured["auth_header"] == "Bearer sk-abc"
    assert captured["content_type"] == "application/json"
    assert captured["body"]["model"] == "MiniMax-M3"
    assert captured["body"]["messages"] == [{"role": "user", "content": "hello"}]
    assert captured["body"]["max_completion_tokens"] == 42
    assert captured["body"]["thinking"] == {"type": "disabled"}


def test_accepts_verbai_text_input(monkeypatch):
    p = MiniMaxProvider(api_key="sk-test")
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _fake_response({"choices": [{"message": {"content": "ok"}}]})

    with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
        p.run_inference(model="MiniMax-M3", input=TextValue("hello world"))
    assert captured["body"]["messages"][0]["content"] == "hello world"


def test_optional_kwargs_override():
    p = MiniMaxProvider(api_key="sk-test")
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _fake_response({"choices": [{"message": {"content": "ok"}}]})

    with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
        p.run_inference(
            model="MiniMax-M3",
            input="x",
            temperature=0.5,
            top_p=0.9,
            max_completion_tokens=10,
        )
    assert captured["body"]["temperature"] == 0.5
    assert captured["body"]["top_p"] == 0.9


def test_http_error_raises_provider_error():
    import urllib.error

    p = MiniMaxProvider(api_key="sk-test")

    def raise_http(*args, **kwargs):
        # Real urllib error class so the except clause matches.
        raise urllib.error.HTTPError(
            url="https://api.minimax.io/v1/chat/completions",
            code=401,
            msg="Unauthorized",
            hdrs={},
            fp=mock.MagicMock(read=lambda: b"unauthorized"),
        )

    with mock.patch("urllib.request.urlopen", side_effect=raise_http):
        with pytest.raises(ProviderError, match="401"):
            p.run_inference(model="MiniMax-M3", input="x")


def test_url_error_raises_provider_error():
    import urllib.error

    p = MiniMaxProvider(api_key="sk-test")
    with mock.patch(
        "urllib.request.urlopen",
        side_effect=urllib.error.URLError("dns failure"),
    ):
        with pytest.raises(ProviderError, match="connection error"):
            p.run_inference(model="MiniMax-M3", input="x")


def test_unexpected_payload_raises_verb_error():
    from verbai.runtime import VerbError

    p = MiniMaxProvider(api_key="sk-test")
    with mock.patch("urllib.request.urlopen") as uopen:
        uopen.return_value = _fake_response({"surprise": "data"})
        with pytest.raises(VerbError):
            p.run_inference(model="MiniMax-M3", input="x")


def test_default_model_when_blank():
    p = MiniMaxProvider(api_key="sk-test", default_model="MiniMax-M3.5")
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _fake_response({"choices": [{"message": {"content": "ok"}}]})

    with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
        # pass empty model — provider should fall back to default
        p.run_inference(model="", input="x")
    assert captured["body"]["model"] == "MiniMax-M3.5"


def test_custom_base_url():
    p = MiniMaxProvider(
        api_key="sk-test",
        base_url="https://api.example.com/",
    )
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["url"] = req.full_url
        return _fake_response({"choices": [{"message": {"content": "ok"}}]})

    with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
        p.run_inference(model="MiniMax-M3", input="x")
    # trailing slash on base_url should be stripped
    assert captured["url"] == "https://api.example.com/chat/completions"