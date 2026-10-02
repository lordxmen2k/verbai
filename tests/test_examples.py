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

"""Run every examples/*.verbai file via the interpreter; assert clean execution."""

from __future__ import annotations

from pathlib import Path

import pytest

from verbai.runtime import run_source

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def _example_files() -> list[Path]:
    return sorted(EXAMPLES_DIR.glob("*.verbai"))


@pytest.mark.parametrize("path", _example_files(), ids=lambda p: p.name)
def test_example_runs_clean(path: Path) -> None:
    """Each example must parse + execute against MockProvider without error."""
    source = path.read_text(encoding="utf-8")
    # If the script raises, the test fails with the underlying error.
    run_source(source, default_provider="mock")


def test_examples_directory_has_13_files() -> None:
    """Spec promises exactly 13 example files (NN_name.verbai)."""
    files = _example_files()
    assert len(files) == 13, (
        f"expected 13 examples, got {len(files)}: {[f.name for f in files]}"
    )


def test_hello_world_prints_expected() -> None:
    """Canonical smoke test: hello.verbai prints 'hello, world'."""
    import io
    import contextlib

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_source('Print "hello, world"\n', default_provider="mock")
    assert buf.getvalue() == "hello, world\n"