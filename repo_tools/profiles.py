# SPDX-License-Identifier: MIT
"""The cross trees build the library for two Arm cores with arm-none-eabi-gcc (AR-4).

House reads a profile's name, enabled flag, CMake arguments and environment.
A tree is disabled, never an error, where the compiler is absent.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
TOOLCHAIN_FILE = ROOT / "cmake" / "arm-none-eabi.cmake"
COMPILER = "arm-none-eabi-g++"
# The core flags of the two supported targets. clang-tidy needs the system
# include directories of the multilib that these flags select.
# softfp is the float ABI the Pico SDK builds RP2350 with: without it GCC
# defaults to soft, and the measured image would lack the FPU code that a
# consumer runs. Keep it after -mcpu and -march, the order the SDK uses.
CORTEX_M33_FLAGS = (
    "-mcpu=cortex-m33", "-mthumb", "-march=armv8-m.main+fp+dsp", "-mfloat-abi=softfp",
)
CORTEX_M0PLUS_FLAGS = ("-mcpu=cortex-m0plus", "-mthumb")
SEARCH_LIST = re.compile(
    r"#include <\.\.\.> search starts here:\n(.*?)\nEnd of search list",
    re.DOTALL,
)


def system_includes(flags, run=subprocess.run, which=shutil.which):
    """Return clang-tidy arguments naming the cross compiler's system includes.

    Returns nothing for an absent compiler or an unreadable search list. The
    configure step reports a missing toolchain.
    """
    if which(COMPILER) is None:
        return []
    said = run(
        [COMPILER, "-std=c++20", *flags, "-x", "c++", "-E", "-v", "-"],
        input="", capture_output=True, text=True, check=False,
    ).stderr
    found = SEARCH_LIST.search(said)
    if found is None:
        return []
    return [f"--extra-arg=-isystem{line.strip()}" for line in found[1].splitlines()]


def cross_profile(name, flags, run=subprocess.run, which=shutil.which):
    """Return the Release tree for one core, enabled when the compiler exists."""
    if which(COMPILER) is None:
        return SimpleNamespace(
            name=name, enabled=False, cmake_args=(), env={}, sync_overlay={},
        )
    joined = " ".join(flags)
    return SimpleNamespace(
        name=name,
        enabled=True,
        cmake_args=(
            f"-DCMAKE_TOOLCHAIN_FILE={TOOLCHAIN_FILE}",
            "-DCMAKE_BUILD_TYPE=Release",
            f"-DCMAKE_CXX_FLAGS={joined}",
            f"-DCMAKE_EXE_LINKER_FLAGS={joined}",
        ),
        env={"HOUSE_CLANG_TIDY_ARGS": json.dumps(system_includes(flags, run, which))},
        sync_overlay={},
    )


def trees(run=subprocess.run, which=shutil.which):
    """Return the Cortex-M33 and the Cortex-M0+ tree, in that order."""
    return (
        cross_profile("cross-m33", CORTEX_M33_FLAGS, run, which),
        cross_profile("cross-m0plus", CORTEX_M0PLUS_FLAGS, run, which),
    )


cross_m33, cross_m0plus = trees()
