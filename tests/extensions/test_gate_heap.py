# SPDX-License-Identifier: MIT
"""These tests drive the heap gate with synthetic nm output (AR-1).

The fake symbol list is chosen by each test, so no cross toolchain is needed.
"""

import os
import subprocess
from pathlib import Path

import pytest
from house.api import Repo

from repo_tools import gate_heap
from repo_tools.gate_heap import ALLOCATION, GATE

TABLE = (
    'trees = ["build-x"]\n'
    '[[objects]]\nname = "library"\npath = "lib"\n'
    '[[objects]]\nname = "fixture"\npath = "fixture"\nexpect = "refused"\n'
)


def populate(root, symbols_by_directory):
    """Create one fresh object per directory; the fake nm reads its symbols."""
    later = (root / "main.cpp").stat().st_mtime + 100
    for directory in symbols_by_directory:
        path = root / "build-x" / directory / "a.cpp.obj"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"")
        os.utime(path, (later, later))


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.cpp").write_text("int main() {}\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "init", "--quiet"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "main.cpp"], check=True)
    table = tmp_path / "heap.toml"
    table.write_text(TABLE, encoding="utf-8")
    monkeypatch.setattr(gate_heap, "TABLE", table)
    return Repo(root, {"house": {"platform": "infra"}})


def symbols(monkeypatch, **by_directory):
    """Make the fake nm return the named symbols for each directory's object."""
    monkeypatch.setattr(
        gate_heap,
        "undefined",
        lambda obj: by_directory[obj.parent.name],
    )


@pytest.mark.parametrize(
    "name",
    [
        "malloc", "calloc", "realloc", "_malloc_r", "_calloc_r", "_realloc_r",
        "_Znwj", "_Znwm", "_Znwy", "_Znaj", "_ZnwjSt11align_val_t",
        "_ZnajSt11align_val_t", "_ZnwjRKSt9nothrow_t",
        "_ZnwjSt11align_val_tRKSt9nothrow_t",
    ],
)
def test_every_allocation_form_is_matched(name):
    assert ALLOCATION.search(name)


@pytest.mark.parametrize(
    "name",
    [
        "free", "_free_r", "_ZdlPv", "my_malloc", "mallocate", "memcpy",
        "__aeabi_idiv",
    ],
)
def test_deallocation_and_other_symbols_are_not_matched(name):
    assert not ALLOCATION.search(name)


def test_a_clean_library_and_a_refused_fixture_pass(repo, monkeypatch):
    populate(repo.root, ("lib", "fixture"))
    symbols(monkeypatch, lib=["memcpy"], fixture=["_Znwj"])
    result = GATE.run(repo, ())
    assert result.status == 0
    assert "control refused" in result.message


def test_an_allocating_library_fails_with_a_finding(repo, monkeypatch):
    populate(repo.root, ("lib", "fixture"))
    symbols(monkeypatch, lib=["malloc"], fixture=["_Znwj"])
    result = GATE.run(repo, ())
    assert result.status == 1
    assert [finding.message for finding in result.findings] == [
        "library [build-x]: malloc",
    ]


def test_a_fixture_that_is_not_refused_fails_the_control(repo, monkeypatch):
    populate(repo.root, ("lib", "fixture"))
    symbols(monkeypatch, lib=[], fixture=["memcpy"])
    result = GATE.run(repo, ())
    assert result.status == 1
    assert "control was not refused" in result.findings[0].message


def test_a_missing_object_directory_cannot_run(repo, monkeypatch):
    symbols(monkeypatch)
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "build the tree first" in result.message


def test_an_object_older_than_a_source_cannot_run(repo, monkeypatch):
    populate(repo.root, ("lib", "fixture"))
    symbols(monkeypatch, lib=[], fixture=["_Znwj"])
    earlier = (repo.root / "main.cpp").stat().st_mtime - 100
    os.utime(repo.root / "build-x" / "lib" / "a.cpp.obj", (earlier, earlier))
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "older than a tracked source" in result.message


def test_an_object_in_a_subdirectory_is_read(repo, monkeypatch):
    populate(repo.root, ("lib", "lib/sub", "fixture"))
    symbols(monkeypatch, lib=[], sub=["malloc"], fixture=["_Znwj"])
    result = GATE.run(repo, ())
    assert result.status == 1
    assert "library [build-x]: malloc" in result.findings[0].message


# The fake nm prints the object file's text, so each object holds its listing.
FAKE_NM = '[ "$1" = --undefined-only ] || { echo "U malloc"; exit 0; }\ncat "$2"'


def test_the_gate_reads_only_undefined_symbols_through_nm(repo, fake_tool):
    fake_tool("arm-none-eabi-nm", FAKE_NM)
    populate(repo.root, ("lib", "fixture"))
    for directory, symbol in (("lib", "memcpy"), ("fixture", "_Znwj")):
        path = repo.root / "build-x" / directory / "a.cpp.obj"
        path.write_text(f"\n         U {symbol}\n", encoding="utf-8")
    result = GATE.run(repo, ())
    assert result.status == 0
    assert "library [build-x]: 1 object(s), 0 allocation symbol(s)" in result.message
    assert "control refused" in result.message


@pytest.mark.usefixtures("no_binutils")
def test_nm_missing_from_path_cannot_run(repo):
    populate(repo.root, ("lib", "fixture"))
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "arm-none-eabi-nm is not on PATH" in result.message


def test_an_nm_that_fails_cannot_run(repo, fake_tool):
    fake_tool("arm-none-eabi-nm", "echo 'format not recognized' >&2\nexit 1")
    populate(repo.root, ("lib", "fixture"))
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "arm-none-eabi-nm could not read" in result.message
    assert "format not recognized" in result.message


ROW = '[[objects]]\nname = "n"\npath = "p"\n'
TREES = 'trees = ["build-x"]\n'


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (ROW, "needs a trees list"),
        ("trees = []\n" + ROW, "needs a trees list"),
        ('trees = "build-x"\n' + ROW, "needs a trees list"),
        ("trees = [1]\n" + ROW, "needs a trees list"),
        (TREES, "has no [[objects]] table"),
        (TREES + "objects = []\n", "has no [[objects]] table"),
        (TREES + "objects = 1\n", "has no [[objects]] table"),
        (TREES + "objects = [1]\n", "each table needs name and path"),
        (TREES + '[[objects]]\npath = "p"\n', "each table needs name and path"),
        (TREES + '[[objects]]\nname = "n"\n', "each table needs name and path"),
        (TREES + ROW + 'expect = "passed"\n', 'expect may only be "refused"'),
        ("[[objects", "cannot read heap.toml"),
    ],
)
def test_an_invalid_table_file_cannot_run(repo, text, expected):
    gate_heap.TABLE.write_text(text, encoding="utf-8")
    result = GATE.run(repo, ())
    assert result.status == 2
    assert expected in result.message


def test_an_unreadable_table_file_cannot_run(repo):
    gate_heap.TABLE.unlink()
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "cannot read heap.toml" in result.message


def two_trees():
    text = TABLE.replace('["build-x"]', '["build-x", "build-y"]')
    gate_heap.TABLE.write_text(text, encoding="utf-8")


def test_an_allocation_in_the_second_tree_alone_fails(repo, monkeypatch):
    two_trees()
    populate(repo.root, ("lib", "fixture"))
    later = (repo.root / "main.cpp").stat().st_mtime + 100
    for directory in ("lib", "fixture"):
        path = repo.root / "build-y" / directory / "a.cpp.obj"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"")
        os.utime(path, (later, later))
    found = {"build-x": [], "build-y": ["malloc"]}
    monkeypatch.setattr(
        gate_heap,
        "undefined",
        lambda obj: (
            ["_Znwj"] if obj.parent.name == "fixture" else found[obj.parts[-3]]
        ),
    )
    result = GATE.run(repo, ())
    assert result.status == 1
    assert [finding.message for finding in result.findings] == [
        "library [build-y]: malloc",
    ]


@pytest.mark.parametrize(("symbols_found", "status"), [([], 2), (["malloc"], 1)])
def test_a_missing_tree_hides_no_other_verdict(
    repo, monkeypatch, symbols_found, status,
):
    two_trees()
    populate(repo.root, ("lib", "fixture"))
    symbols(monkeypatch, lib=symbols_found, fixture=["_Znwj"])
    result = GATE.run(repo, ())
    assert result.status == status
    assert "library [build-y]: no objects under build-y/lib" in result.message
    assert "library [build-x]: 1 object(s)" in result.message


@pytest.mark.parametrize(
    ("name", "status"), [("a.c.o", 0), ("a.cpp.obj", 0), ("a.cpp.obj.d", 2)],
)
def test_both_object_suffixes_are_read(repo, monkeypatch, name, status):
    populate(repo.root, ("lib", "fixture"))
    obj = repo.root / "build-x" / "lib" / "a.cpp.obj"
    obj.rename(obj.with_name(name))
    symbols(monkeypatch, lib=[], fixture=["_Znwj"])
    result = GATE.run(repo, ())
    assert result.status == status
    expected = "1 object(s)" if status == 0 else "no objects under build-x/lib"
    assert f"library [build-x]: {expected}" in result.message


def test_an_argument_is_refused(repo):
    result = GATE.run(repo, ("--all",))
    assert result.status == 2
    assert result.message == "heap accepts no arguments"


def test_the_gate_applies_only_with_a_table_file(repo, monkeypatch):
    assert GATE.applies(repo) is True
    monkeypatch.setattr(gate_heap, "TABLE", Path("absent.toml"))
    assert GATE.applies(repo) == "no absent.toml"
