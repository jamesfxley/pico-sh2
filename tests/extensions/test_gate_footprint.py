# SPDX-License-Identifier: MIT
"""These tests drive the size gate with synthetic objdump output (AR-4).

The fake listing is chosen by each test, so no cross toolchain is needed.
"""

import os
import subprocess
from pathlib import Path

import pytest
from house.api import Repo

from repo_tools import gate_footprint
from repo_tools.gate_footprint import GATE, sections

KIB = 1024
ELF = "build-x/probe.elf"
TABLE = (
    '[[footprint]]\nname = "probe"\nelf = "build-x/probe.elf"\n'
    "ram_kib = 8\nflash_kib = 32\n"
)


def listing(*rows):
    """Return objdump -h text for (name, size, vma, lma, flags) rows."""
    lines = ["Sections:", "Idx Name Size VMA LMA File off Algn"]
    for index, (name, size, vma, lma, flags) in enumerate(rows):
        lines.append(
            f"  {index} {name} {size:08x} {vma:08x} {lma:08x} 00001000 2**2",
        )
        lines.append("                  " + ", ".join(flags))
    return "\n".join(lines)


def image(*, ram, flash):
    return listing(
        (".text", flash, 0x8000, 0x8000, ("ALLOC", "LOAD", "READONLY", "CODE")),
        (".bss", ram, 0x20000000, 0x20000000, ("ALLOC",)),
    )


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "build-x").mkdir(parents=True)
    (root / "main.cpp").write_text("int main() {}\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "init", "--quiet"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "main.cpp"], check=True)
    budget = tmp_path / "footprint.toml"
    budget.write_text(TABLE, encoding="utf-8")
    monkeypatch.setattr(gate_footprint, "BUDGET", budget)
    return Repo(root, {"house": {"platform": "infra"}})


def fresh_image(repo, content=""):
    """Create an image newer than every source."""
    elf = repo.root / ELF
    elf.write_text(content, encoding="utf-8")
    later = (repo.root / "main.cpp").stat().st_mtime + 100
    os.utime(elf, (later, later))


def build(repo, monkeypatch, text):
    """Create a fresh image whose measured sections are `text`."""
    fresh_image(repo)
    monkeypatch.setattr(gate_footprint, "objdump", lambda _: text)


def test_sections_count_ram_and_flash_by_placement():
    ram, flash = sections(image(ram=300, flash=1000))
    assert (ram, flash) == (300, 1000)


def test_sections_leave_heap_and_stack_out_of_ram():
    text = listing(
        (".text", 64, 0x8000, 0x8000, ("ALLOC", "LOAD", "READONLY", "CODE")),
        (".heap", 4096, 0x20000000, 0x20000000, ("ALLOC",)),
        (".stack_dummy", 2048, 0x20001000, 0x20001000, ("ALLOC",)),
        (".data", 16, 0x20002000, 0x8040, ("ALLOC", "LOAD", "DATA")),
    )
    assert sections(text) == (16, 80)


def test_an_image_within_both_budgets_passes(repo, monkeypatch):
    build(repo, monkeypatch, image(ram=8 * KIB, flash=32 * KIB))
    result = GATE.run(repo, ())
    assert result.status == 0
    assert "static RAM 8.0 KiB of 8 KiB" in result.message


def test_ram_over_budget_fails_with_a_finding(repo, monkeypatch):
    build(repo, monkeypatch, image(ram=8 * KIB + 1, flash=100))
    result = GATE.run(repo, ())
    assert result.status == 1
    assert [finding.message for finding in result.findings] == [
        "probe: static RAM 8.0 KiB exceeds its 8 KiB budget",
    ]


def test_flash_over_budget_fails_with_a_finding(repo, monkeypatch):
    build(repo, monkeypatch, image(ram=100, flash=32 * KIB + 1))
    result = GATE.run(repo, ())
    assert result.status == 1
    assert "flash" in result.findings[0].message


def test_a_missing_image_cannot_run(repo):
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "no image at build-x/probe.elf" in result.message


def test_an_image_older_than_a_source_cannot_run(repo, monkeypatch):
    build(repo, monkeypatch, image(ram=1, flash=1))
    earlier = (repo.root / "main.cpp").stat().st_mtime - 100
    os.utime(repo.root / ELF, (earlier, earlier))
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "older than a tracked source" in result.message


def test_an_image_without_loaded_sections_cannot_run(repo, monkeypatch):
    build(repo, monkeypatch, listing((".bss", 4, 0x20000000, 0x20000000, ("ALLOC",))))
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "has no LOAD sections" in result.message


@pytest.mark.parametrize(
    ("lma", "flags", "ram"),
    [
        (0x10000000, ("ALLOC", "LOAD", "READONLY"), 16),
        (0x20000000, ("ALLOC", "LOAD", "READONLY"), 0),
        (0x20000000, ("ALLOC", "LOAD", "DATA"), 16),
    ],
)
def test_only_a_read_only_load_section_at_its_load_address_is_not_ram(
    lma, flags, ram,
):
    text = listing(
        (".data", 16, 0x20000000, lma, flags),
        (".debug_info", 64, 0, 0, ("CONTENTS", "READONLY")),
    )
    assert sections(text) == (ram, 16)


def test_the_gate_reads_the_section_headers_through_objdump(repo, fake_tool):
    fake_tool("arm-none-eabi-objdump", '[ "$1" = -h ] || exit 1\ncat "$2"')
    fresh_image(repo, image(ram=1024, flash=2048))
    result = GATE.run(repo, ())
    assert result.status == 0
    assert "static RAM 1.0 KiB of 8 KiB, flash 2.0 KiB of 32 KiB" in result.message


@pytest.mark.usefixtures("no_binutils")
def test_objdump_missing_from_path_cannot_run(repo):
    fresh_image(repo)
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "probe: arm-none-eabi-objdump is not on PATH" in result.message


def test_an_objdump_that_fails_cannot_run(repo, fake_tool):
    fake_tool("arm-none-eabi-objdump", "echo 'format not recognized' >&2\nexit 1")
    fresh_image(repo)
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "arm-none-eabi-objdump could not read" in result.message
    assert "format not recognized" in result.message


def row(**changes):
    """Return one [[footprint]] table; a None value leaves its key out."""
    values = {"name": '"p"', "elf": '"e"', "ram_kib": "1", "flash_kib": "1"}
    values.update(changes)
    keys = "".join(f"{key} = {value}\n" for key, value in values.items() if value)
    return f"[[footprint]]\n{keys}"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", "footprint.toml has no [[footprint]] table"),
        ("footprint = []", "footprint.toml has no [[footprint]] table"),
        ("footprint = 1", "footprint.toml has no [[footprint]] table"),
        ("footprint = [1]", "each table needs"),
        (row(name=None), "each table needs"),
        (row(name="1"), "each table needs"),
        (row(elf=None), "each table needs"),
        (row(elf="1"), "each table needs"),
        (row(ram_kib=None), "each table needs"),
        (row(ram_kib='"1"'), "each table needs"),
        (row(flash_kib=None), "each table needs"),
        (row(flash_kib="1.5"), "each table needs"),
        ("[[footprint", "cannot read footprint.toml"),
    ],
)
def test_an_invalid_budget_file_cannot_run(repo, text, expected):
    gate_footprint.BUDGET.write_text(text, encoding="utf-8")
    result = GATE.run(repo, ())
    assert result.status == 2
    assert expected in result.message


def test_an_unreadable_budget_file_cannot_run(repo):
    gate_footprint.BUDGET.unlink()
    result = GATE.run(repo, ())
    assert result.status == 2
    assert "cannot read footprint.toml" in result.message


@pytest.mark.parametrize(("flash", "status"), [(100, 2), (33 * KIB, 1)])
def test_a_missing_image_hides_no_other_verdict(repo, monkeypatch, flash, status):
    other = TABLE.replace('"probe"', '"other"').replace("probe.elf", "gone.elf")
    gate_footprint.BUDGET.write_text(other + TABLE, encoding="utf-8")
    build(repo, monkeypatch, image(ram=1, flash=flash))
    result = GATE.run(repo, ())
    assert result.status == status
    assert "other: no image at build-x/gone.elf" in result.message
    assert "probe (build-x/probe.elf)" in result.message


def test_an_argument_is_refused(repo):
    result = GATE.run(repo, ("--all",))
    assert result.status == 2
    assert result.message == "footprint accepts no arguments"


def test_the_gate_applies_only_with_a_budget_file(repo, monkeypatch):
    assert GATE.applies(repo) is True
    monkeypatch.setattr(gate_footprint, "BUDGET", Path("absent.toml"))
    assert GATE.applies(repo) == "no absent.toml"
