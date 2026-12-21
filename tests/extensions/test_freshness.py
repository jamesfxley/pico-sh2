# SPDX-License-Identifier: MIT
"""Both gates refuse an output that is older than any of its sources (AR-1, AR-4)."""

import os
import subprocess

import pytest
from house.api import Repo

from repo_tools import gate_footprint, gate_heap

ELF = "build-x/probe.elf"
OBJECT = "build-x/lib/a.cpp.obj"


def date(path, root, offset):
    """Give a file a time relative to the first source's."""
    stamp = (root / "main.cpp").stat().st_mtime + offset
    os.utime(path, (stamp, stamp))


def write(root, name, offset=200, *, tracked=True):
    """Write a file newer than the built outputs, and track it if asked."""
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n", encoding="utf-8")
    date(path, root, offset)
    if tracked:
        subprocess.run(["git", "-C", str(root), "add", "--force", name], check=True)


@pytest.fixture(params=["footprint", "heap"])
def built(request, tmp_path, monkeypatch):
    """Return (gate, repo, output) for one gate whose output is up to date."""
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "-C", str(root), "init", "--quiet"], check=True)
    (root / "main.cpp").write_text("int main() {}\n", encoding="utf-8")
    write(root, "main.cpp", 0)
    (root / ".gitignore").write_text("build-x/\nignored.cpp\n", encoding="utf-8")
    table = tmp_path / "table.toml"
    if request.param == "footprint":
        module, output = gate_footprint, ELF
        table.write_text(
            f'[[footprint]]\nname = "p"\nelf = "{ELF}"\n'
            "ram_kib = 1\nflash_kib = 1\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(module, "BUDGET", table)
        monkeypatch.setattr(module, "sections", lambda _: (1, 1))
        monkeypatch.setattr(module, "objdump", lambda _: "")
    else:
        module, output = gate_heap, OBJECT
        table.write_text(
            'trees = ["build-x"]\n[[objects]]\nname = "n"\npath = "lib"\n',
            encoding="utf-8",
        )
        monkeypatch.setattr(module, "TABLE", table)
        monkeypatch.setattr(module, "undefined", lambda _: [])
    write(root, output, 100, tracked=False)
    return module.GATE, Repo(root, {"house": {"platform": "infra"}}), output


@pytest.mark.parametrize(
    "name",
    [
        "a.cpp", "a b.cpp", "a.hpp", "a.def", "a.cmake", "CMakeLists.txt",
        "sub/CMakeLists.txt", "repo_tools/profiles.py",
    ],
)
def test_a_newer_tracked_source_makes_the_output_stale(built, name):
    gate, repo, output = built
    write(repo.root, name)
    result = gate.run(repo, ())
    assert result.status == 2
    assert f"{output} is older than a tracked source" in result.message


def test_a_newer_untracked_source_makes_the_output_stale(built):
    gate, repo, output = built
    write(repo.root, "new.cpp", tracked=False)
    result = gate.run(repo, ())
    assert result.status == 2
    assert f"{output} is older than a tracked source" in result.message


@pytest.mark.parametrize("name", ["ignored.cpp", "notes.md", "repo_tools/other.py"])
def test_a_newer_file_that_is_not_a_source_is_passed_over(built, name):
    gate, repo, _ = built
    write(repo.root, name, tracked=False)
    assert gate.run(repo, ()).status == 0


def test_a_deleted_tracked_source_is_passed_over(built):
    gate, repo, _ = built
    write(repo.root, "gone.cpp")
    (repo.root / "gone.cpp").unlink()
    assert gate.run(repo, ()).status == 0
