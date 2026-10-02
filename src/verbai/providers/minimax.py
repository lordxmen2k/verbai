# verbai — MiniMax provider for OpenAI-compatible chat completion.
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

"""MiniMax text provider (OpenAI-compatible Chat Completions).

Reads the API key from the ``MINIMAX_API_KEY`` environment variable. The key
is **never** read from source files; callers are responsible for injecting
it into the environment (typically via ``$MINIMAX_API_KEY`` from a shell
that sourced a ``.env`` or the user's secret store).

Endpoint:
    POST https://api.minimax.io/v1/chat/completions
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from verbai.providers import Provider
from verbai.providers import register_provider
from verbai.runtime import (
    ErrorKind,
    ProviderError,
    TextValue,
    Value,
    VerbError,
)


DEFAULT_BASE_URL = "https://api.minimax.io/v1"
DEFAULT_MODEL = "MiniMax-M3"
ENV_VAR = "MINIMAX_API_KEY"


class MiniMaxProvider(Provider):
    """Calls MiniMax's OpenAI-compatible Chat Completions endpoint."""

    name = "minimax"

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str | None = None,
        default_model: str = DEFAULT_MODEL,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key if api_key is not None else os.environ.get(ENV_VAR)
        self.default_model = default_model
        self.timeout = timeout

    def _require_key(self) -> str:
        if not self.api_key:
            raise ProviderError(
                f"MiniMax provider requires the {ENV_VAR} environment variable "
                "(set it before invoking this provider). "
                "Disable it in your MiniMax dashboard when finished."
            )
        return self.api_key

    def run_inference(self, model: str, input, **kwargs) -> Value:
        api_key = self._require_key()
        # Accept str or verbai TextValue.
        prompt = input.value if hasattr(input, "value") else str(input)
        url = f"{self.base_url}/chat/completions"
        body = {
            "model": model or self.default_model,
            "messages": [{"role": "user", "content": prompt}],
            "max_completion_tokens": int(kwargs.get("max_completion_tokens", 256)),
            "thinking": {"type": "disabled"},
        }
        # Let other OpenAI-compatible kwargs override.
        for optional in ("temperature", "top_p", "stream"):
            if optional in kwargs:
                body[optional] = kwargs[optional]

        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            raise ProviderError(
                f"minimax API returned HTTP {exc.code}: {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ProviderError(
                f"minimax API connection error: {exc.reason}"
            ) from exc
        except (TimeoutError, OSError) as exc:
            raise ProviderError(
                f"minimax API timeout / network error: {exc}"
            ) from exc

        # OpenAI-compatible shape: ``choices[0].message.content``.
        try:
            choices = payload["choices"]
            message = choices[0]["message"]
            content = message.get("content") or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise VerbError(
                ErrorKind.PROVIDER,
                f"minimax API returned an unexpected payload: {payload!r}",
            ) from exc

        return TextValue(content.strip())


register_provider(MiniMaxProvider())


__all__ = ["MiniMaxProvider", "DEFAULT_BASE_URL", "DEFAULT_MODEL", "ENV_VAR"]