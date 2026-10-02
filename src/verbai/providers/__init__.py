# verbai — provider registry.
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

"""Provider registry and base class for verbai.

Concrete providers live in :mod:`verbai.providers.<name>` modules. They
register themselves on import via :func:`register_provider`. The :func:`get_provider`
helper looks them up by name at runtime.
"""

from __future__ import annotations

from typing import Any

from verbai.runtime import ProviderError


class Provider:
    """Base class for all verbai providers.

    Subclasses must implement :meth:`run_inference`. Override :meth:`load_model`
    if the provider needs explicit setup; the default is a no-op returning the model name.
    Override :meth:`stream` if the provider supports token-by-token streaming;
    the default returns the full response in one chunk.
    """

    name: str = "base"

    def load_model(self, name: str, **kwargs: Any) -> Any:
        """Optionally pre-load a model. Default: identity."""
        return name

    def run_inference(self, model: str, input: Any, **kwargs: Any) -> Any:
        """Run a single inference call. Must return a verbai Value."""
        raise NotImplementedError(f"provider {self.name!r} does not implement run_inference")

    def stream(self, model: str, input: Any, **kwargs: Any) -> Any:
        """Default stream returns the full response as one chunk."""
        yield self.run_inference(model, input, **kwargs)


_REGISTRY: dict[str, Provider] = {}


def register_provider(provider: Provider) -> None:
    """Register a provider instance under ``provider.name``."""
    _REGISTRY[provider.name] = provider


def get_provider(name: str) -> Provider:
    """Look up a provider by name. Raises :class:`ProviderError` if missing.

    For providers that ship inside the verbai package, the corresponding
    module is imported on demand and registers itself.
    """
    if name not in _REGISTRY:
        # Built-in providers ship inside the package and self-register on import.
        _LAZY_IMPORTS = {
            "mock": "verbai.providers.mock",
            "minimax": "verbai.providers.minimax",
        }
        if name in _LAZY_IMPORTS:
            import importlib

            importlib.import_module(_LAZY_IMPORTS[name])
        if name not in _REGISTRY:
            raise ProviderError(
                f"unknown provider: {name!r} "
                f"(registered: {sorted(_REGISTRY)})"
            )
    return _REGISTRY[name]


def list_providers() -> list[str]:
    """Names of all currently registered providers."""
    return sorted(_REGISTRY)


__all__ = [
    "Provider",
    "get_provider",
    "list_providers",
    "register_provider",
]
