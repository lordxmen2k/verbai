# Tests for the verbai CLI entry point.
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

"""Test the ``verbai`` CLI entry point (subcommand routing, exit codes).

Note: pytest's ``tmp_path`` fixture fails on this Windows host with
PermissionError, so we write into the working directory instead.
"""

from __future__ import annotations

import os
import pathlib

import pytest

import verbai.cli


@pytest.fixture
def hello_script():
    p = pathlib.Path.cwd() / "_test_cli_hello.verbai"
    p.write_text('Print "hi from cli"\n', encoding="utf-8")
    try:
        yield p
    finally:
        if p.exists():
            os.unlink(p)


def test_version_flag(capsys):
    rc = verbai.cli.main(["--version"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "verbai" in out


def test_no_args_shows_help(capsys):
    rc = verbai.cli.main([])
    out = capsys.readouterr().out
    assert rc == 0
    assert "verbai" in out.lower()


def test_run_subcommand_executes_script(hello_script, capsys):
    rc = verbai.cli.main(["run", str(hello_script)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "hi from cli" in out


def test_run_missing_file(capsys):
    rc = verbai.cli.main(["run", "nonexistent_xyz.verbai"])
    capsys.readouterr()
    assert rc == 1


def test_check_subcommand_passes_clean_script(hello_script):
    rc = verbai.cli.main(["check", str(hello_script)])
    assert rc == 0


def test_check_subcommand_reports_parse_error():
    p = pathlib.Path.cwd() / "_test_cli_bad.verbai"
    p.write_text("Print (\n", encoding="utf-8")
    try:
        rc = verbai.cli.main(["check", str(p)])
        assert rc == 2
    finally:
        if p.exists():
            os.unlink(p)


def test_fmt_subcommand_prints_to_stdout(hello_script, capsys):
    rc = verbai.cli.main(["fmt", str(hello_script)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "Print" in out


def test_fmt_subcommand_writes_in_place():
    p = pathlib.Path.cwd() / "_test_cli_src.verbai"
    p.write_text('Print "x"\n', encoding="utf-8")
    try:
        rc = verbai.cli.main(["fmt", str(p), "--write"])
        assert rc == 0
        content = p.read_text(encoding="utf-8")
        assert "Print" in content
    finally:
        if p.exists():
            os.unlink(p)


def test_run_runtime_error_exit_code():
    p = pathlib.Path.cwd() / "_test_cli_runtime.verbai"
    p.write_text('Print (1 / 0)\n', encoding="utf-8")
    try:
        rc = verbai.cli.main(["run", str(p)])
        assert rc == 1
    finally:
        if p.exists():
            os.unlink(p)


def test_check_missing_file(capsys):
    rc = verbai.cli.main(["check", "nonexistent.verbai"])
    capsys.readouterr()
    assert rc == 1


def test_fmt_missing_file(capsys):
    rc = verbai.cli.main(["fmt", "nonexistent.verbai"])
    capsys.readouterr()
    assert rc == 1