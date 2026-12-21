# SPDX-License-Identifier: MIT
"""The gate holds the library's cross-compiled objects free of heap allocation (AR-1).

Each [[objects]] table in heap.toml names one object directory of a cross tree.
The gate reads the symbols the objects leave undefined and finds the ones that
allocate: malloc, calloc, realloc, their reentrant forms and operator new.
The deallocation symbols are not checked, because a null `delete` allocates
nothing. A table with expect = "refused" names a fixture that the gate must
refuse; a clean fixture fails the control, so the gate proves it detects an
allocation.

A missing object directory, an object older than a source (as the footprint gate
defines one), a missing binutils tool and an unreadable table file are
CANNOT_RUN, never a pass.
"""

import re
import shutil
import subprocess
import tomllib
from pathlib import Path

from house.api import Finding, Result

from .gate_footprint import UnavailableError, newest_source

RULE = "CXX-11.1"
TABLE = Path(__file__).resolve().parent / "heap.toml"
NM = "arm-none-eabi-nm"
ALLOCATION = re.compile(
    r"^(?:(?:m|c|re)alloc|_(?:m|c|re)alloc_r|"
    r"_Zn[aw][jmy](?:St11align_val_t)?(?:RKSt9nothrow_t)?)$",
)


def undefined(obj):
    """Return the symbols an object file leaves undefined."""
    found = shutil.which(NM)
    if found is None:
        raise UnavailableError(f"{NM} is not on PATH")
    done = subprocess.run(
        [found, "--undefined-only", str(obj)],
        capture_output=True, text=True, check=False,
    )
    if done.returncode:
        raise UnavailableError(f"{NM} could not read {obj}: {done.stderr.strip()}")
    return [line.split()[-1] for line in done.stdout.splitlines() if line.strip()]


def table():
    """Return (trees, rows) from heap.toml; raise UnavailableError if unreadable."""
    try:
        data = tomllib.loads(TABLE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise UnavailableError(f"cannot read {TABLE.name}: {error}") from error
    trees, rows = data.get("trees"), data.get("objects")
    if not (
        isinstance(trees, list) and trees and all(isinstance(t, str) for t in trees)
    ):
        raise UnavailableError(f"{TABLE.name} needs a trees list of directory names")
    if not isinstance(rows, list) or not rows:
        raise UnavailableError(f"{TABLE.name} has no [[objects]] table")
    for row in rows:
        if not (
            isinstance(row, dict)
            and isinstance(row.get("name"), str)
            and isinstance(row.get("path"), str)
            and row.get("expect") in (None, "refused")
        ):
            raise UnavailableError(
                f"{TABLE.name}: each table needs name and path, and expect may "
                'only be "refused"',
            )
    return trees, rows


def objects(repo, directory, newest):
    """Return the fresh object files under a directory; raise UnavailableError."""
    # The Generic system names a cross object file `.obj`.
    found = (
        sorted(
            path for path in directory.rglob("*") if path.suffix in (".o", ".obj")
        )
        if directory.is_dir()
        else []
    )
    if not found:
        where = directory.relative_to(repo.root)
        raise UnavailableError(f"no objects under {where}; build the tree first")
    for path in found:
        if path.stat().st_mtime_ns < newest:
            raise UnavailableError(
                f"{path.relative_to(repo.root)} is older than a tracked source or "
                "an unignored one; rebuild before this gate",
            )
    return found


def check(repo, tree, row, newest):
    """Return (report, findings) for one row in one tree."""
    label = f"{row['name']} [{tree}]"
    files = objects(repo, repo.root / tree / row["path"], newest)
    symbols = [
        (path, symbol)
        for path in files
        for symbol in undefined(path)
        if ALLOCATION.search(symbol)
    ]
    report = f"{label}: {len(files)} object(s), {len(symbols)} allocation symbol(s)"
    findings = [
        Finding(path.relative_to(repo.root), 0, RULE, f"{label}: {symbol}")
        for path, symbol in symbols
    ]
    if row.get("expect") != "refused":
        return report, findings
    if findings:
        return f"{report}; control refused", []
    return report, [
        Finding(row["path"], 0, RULE, f"{label}: control was not refused"),
    ]


class Heap:
    provider = "cxx"
    name = "heap"
    group = "firmware"
    rules = (RULE,)

    def applies(self, _repo):
        return True if TABLE.is_file() else f"no {TABLE.name}"

    def run(self, repo, argv):
        if argv:
            return Result.cannot_run("heap accepts no arguments")
        try:
            trees, rows = table()
            newest = newest_source(repo)
        except UnavailableError as error:
            return Result.cannot_run(str(error))
        reports, unavailable, findings = [], [], []
        for tree in trees:
            for row in rows:
                try:
                    report, found = check(repo, tree, row, newest)
                except UnavailableError as error:
                    unavailable.append(f"{row['name']} [{tree}]: {error}")
                    continue
                reports.append(report)
                findings.extend(found)
        message = "; ".join([*reports, *unavailable])
        if findings:
            return Result.fail(*findings, message=message)
        if unavailable:
            return Result.cannot_run(message)
        return Result.ok(message)


GATE = Heap()
