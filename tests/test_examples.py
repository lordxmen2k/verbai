# Integration tests that run every examples/*.verbai file end-to-end.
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

"""Run every examples/*.verbai file via the interpreter; assert clean execution.

Examples that hit real provider APIs are marked with ``@pytest.mark.real_api``
and excluded from the default test run (``pytest -m "not real_api"`` is the
project default — see ``pyproject.toml``).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from verbai.runtime import run_source

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def _example_files() -> list[Path]:
    return sorted(EXAMPLES_DIR.glob("*.verbai"))


def _real_api_files() -> set[str]:
    """Examples that need a live provider + API key in the environment."""
    return {"14_minimax_pong.verbai"}


@pytest.mark.parametrize("path", _example_files(), ids=lambda p: p.name)
def test_example_runs_clean(path: Path) -> None:
    """Each offline example must parse + execute against MockProvider without error.

    Real-API examples are skipped unless ``-m real_api`` is given.
    """
    if path.name in _real_api_files():
        pytest.skip(f"{path.name} requires a live provider; run with `-m real_api`")
    source = path.read_text(encoding="utf-8")
    run_source(source, default_provider="mock")


def test_examples_directory_has_at_least_13_files() -> None:
    """Spec promises at least 13 example files (NN_name.verbai)."""
    files = _example_files()
    assert len(files) >= 13, (
        f"expected >=13 examples, got {len(files)}: {[f.name for f in files]}"
    )


def test_hello_world_prints_expected() -> None:
    """Canonical smoke test: hello.verbai prints 'hello, world'."""
    import io
    import contextlib

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_source('Print "hello, world"\n', default_provider="mock")
    assert buf.getvalue() == "hello, world\n"


@pytest.mark.real_api
def test_example_14_minimax_pong_skipped_without_key() -> None:
    """``14_minimax_pong.verbai`` requires ``MINIMAX_API_KEY`` and live network.

    Run with ``pytest -m real_api`` after setting the env var.
    """
    import os

    if not os.environ.get("MINIMAX_API_KEY"):
        pytest.skip("MINIMAX_API_KEY not set; skipping real-API test")
    path = EXAMPLES_DIR / "14_minimax_pong.verbai"
    source = path.read_text(encoding="utf-8")
    run_source(source, default_provider="minimax")