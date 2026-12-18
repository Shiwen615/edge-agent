"""Tests for the CLI entry point."""

import subprocess
import sys

import pytest

from edgeagent import __version__
from edgeagent.cli import main


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])

    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"edgeagent {__version__}"


def test_version_matches_package_metadata() -> None:
    assert __version__ == "0.1.0"


def test_python_m_entry_point() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "edgeagent", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == f"edgeagent {__version__}"


def test_no_command_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    assert "usage: edgeagent" in capsys.readouterr().out
