# SPDX-License-Identifier: MIT
"""Fixtures that put fake binutils, or none, on PATH for the gates to run."""

import os
import shutil

import pytest


@pytest.fixture
def fake_tool(tmp_path, monkeypatch):
    """Return a function that puts a shell script on PATH under a tool's name."""
    directory = tmp_path / "fake-bin"
    directory.mkdir()
    monkeypatch.setenv("PATH", f"{directory}{os.pathsep}{os.environ['PATH']}")

    def install(name, script):
        tool = directory / name
        tool.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
        tool.chmod(0o755)

    return install


@pytest.fixture
def no_binutils(tmp_path, monkeypatch):
    """Leave git, which the gates also run, as the only program on PATH."""
    directory = tmp_path / "bare-bin"
    directory.mkdir()
    (directory / "git").symlink_to(shutil.which("git"))
    monkeypatch.setenv("PATH", str(directory))
