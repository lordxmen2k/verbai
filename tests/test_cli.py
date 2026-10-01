# Tests for the verbai CLI entry points.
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

"""Behavioural tests for the verbai CLI.

These tests call ``verbai.cli.main`` directly with a synthetic argv, so the
package does not have to be installed to run them.
"""

from __future__ import annotations

from verbai import __version__
from verbai.cli import main


def test_version_flag(capsys):
    exit_code = main(["--version"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == f"verbai {__version__}"


def test_no_args_prints_version(capsys):
    exit_code = main([])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == f"verbai {__version__}"


def test_help_lists_subcommands(capsys):
    import pytest

    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    captured = capsys.readouterr()
    assert exc.value.code == 0
    out = captured.out
    assert "run" in out
    assert "check" in out
    assert "fmt" in out


def test_run_missing_file(capsys):
    exit_code = main(["run", "does/not/exist.verbai"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does/not/exist.verbai" in captured.err or "exist" in captured.err


def test_check_missing_file(capsys):
    exit_code = main(["check", "does/not/exist.verbai"])
    captured = capsys.readouterr()
    assert exit_code == 1


def test_fmt_missing_file(capsys):
    exit_code = main(["fmt", "does/not/exist.verbai"])
    captured = capsys.readouterr()
    assert exit_code == 1