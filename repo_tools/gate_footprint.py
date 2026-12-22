# SPDX-License-Identifier: MIT
"""The gate holds the cross probe's static RAM and flash to their budgets (AR-4).

Each [[footprint]] table in footprint.toml names one image and its budgets.
Static RAM is allocated sections except read-only load images at their load
address, and heap and stack reservations; flash is every loaded section.

A missing image, an image older than a source, a missing binutils tool and an
unreadable budget file are CANNOT_RUN, never a pass. A source is a file that git
tracks, or does not ignore, and that matches BUILT_FROM.
"""

import shutil
import subprocess
import tomllib
from fnmatch import fnmatchcase
from itertools import pairwise
from pathlib import Path

from house.api import Finding, Result

KIB = 1024
RULE = "CXX-11.6"
BUDGET = Path(__file__).resolve().parent / "footprint.toml"
OBJDUMP = "arm-none-eabi-objdump"
# The last names the core flags of the cross trees, which every image depends on.
BUILT_FROM = (
    "*.cpp", "*.hpp", "*.def", "*.cmake", "*CMakeLists.txt", "repo_tools/profiles.py",
)


class UnavailableError(Exception):
    """The image, a tool or the budget file is missing or unreadable."""


def objdump(elf):
    """Return the section headers of an image."""
    found = shutil.which(OBJDUMP)
    if found is None:
        raise UnavailableError(f"{OBJDUMP} is not on PATH")
    done = subprocess.run(
        [found, "-h", str(elf)], capture_output=True, text=True, check=False,
    )
    if done.returncode:
        raise UnavailableError(f"{OBJDUMP} could not read {elf}: {done.stderr.strip()}")
    return done.stdout


def sections(listing):
    """Return placement-based (static RAM, flash) bytes from objdump -h output."""
    ram = flash = 0
    lines = listing.splitlines()
    for header, detail in pairwise(lines):
        parts = header.split()
        if len(parts) < 7 or not parts[0].isdigit():
            continue
        name = parts[1]
        size, vma, lma = (int(value, 16) for value in parts[2:5])
        flags = set(detail.replace(",", " ").split())
        if "LOAD" in flags:
            flash += size
        if (
            "ALLOC" in flags
            and not ({"LOAD", "READONLY"} <= flags and vma == lma)
            and name != ".heap"
            and not name.startswith(".stack")
        ):
            ram += size
    return ram, flash


def budgets():
    """Return the budget tables, each with the keys the gate reads."""
    try:
        data = tomllib.loads(BUDGET.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise UnavailableError(f"cannot read {BUDGET.name}: {error}") from error
    items = data.get("footprint")
    if not isinstance(items, list) or not items:
        raise UnavailableError(f"{BUDGET.name} has no [[footprint]] table")
    for item in items:
        if not isinstance(item, dict) or not (
            isinstance(item.get("name"), str)
            and isinstance(item.get("elf"), str)
            and isinstance(item.get("ram_kib"), int)
            and isinstance(item.get("flash_kib"), int)
        ):
            raise UnavailableError(
                f"{BUDGET.name}: each table needs name, elf, ram_kib and flash_kib",
            )
    return items


def newest_source(repo):
    """Return the newest modification time among the sources."""
    listed = repo.git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return max(
        (
            (repo.root / name).stat().st_mtime_ns
            for name in listed.split("\0")
            if any(fnmatchcase(name, pattern) for pattern in BUILT_FROM)
            and (repo.root / name).is_file()
        ),
        default=0,
    )


def measure(repo, item, newest):
    """Return (label, bytes, budget) rows for one image; raise UnavailableError."""
    elf = repo.root / item["elf"]
    if not elf.is_file():
        raise UnavailableError(f"no image at {item['elf']}; build the tree first")
    if elf.stat().st_mtime_ns < newest:
        raise UnavailableError(
            f"{item['elf']} is older than a tracked source or an unignored one; "
            "rebuild before this gate",
        )
    ram, flash = sections(objdump(elf))
    if flash == 0:
        raise UnavailableError(f"{item['elf']} has no LOAD sections; no flash measured")
    return [("static RAM", ram, item["ram_kib"]), ("flash", flash, item["flash_kib"])]


def describe(item, rows):
    text = ", ".join(
        f"{label} {size / KIB:.1f} KiB of {budget} KiB" for label, size, budget in rows
    )
    return f"{item['name']} ({item['elf']}): {text}"


class Footprint:
    provider = "cxx"
    name = "footprint"
    group = "firmware"
    rules = (RULE,)

    def applies(self, _repo):
        return True if BUDGET.is_file() else f"no {BUDGET.name}"

    def run(self, repo, argv):
        if argv:
            return Result.cannot_run("footprint accepts no arguments")
        try:
            items = budgets()
            newest = newest_source(repo)
            reports, unavailable, findings = [], [], []
            for item in items:
                try:
                    rows = measure(repo, item, newest)
                except UnavailableError as error:
                    unavailable.append(f"{item['name']}: {error}")
                    continue
                reports.append(describe(item, rows))
                findings.extend(
                    Finding(
                        item["elf"],
                        0,
                        RULE,
                        f"{item['name']}: {label} {size / KIB:.1f} KiB exceeds its "
                        f"{budget} KiB budget",
                    )
                    for label, size, budget in rows
                    if size > budget * KIB
                )
        except UnavailableError as error:
            return Result.cannot_run(str(error))
        message = "; ".join([*reports, *unavailable])
        if findings:
            return Result.fail(*findings, message=message)
        if unavailable:
            return Result.cannot_run(message)
        return Result.ok(message)


GATE = Footprint()
