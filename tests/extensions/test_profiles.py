# SPDX-License-Identifier: MIT
"""These tests check the cross tree profiles without a cross compiler (AR-4)."""

import json
from types import SimpleNamespace

from repo_tools import profiles

SEARCH = (
    "ignored\n#include <...> search starts here:\n /one\n /two\n"
    "End of search list.\n"
)


def present(_):
    return "/usr/bin/arm-none-eabi-g++"


def absent(_):
    return None


def said(text):
    return lambda *_, **__: SimpleNamespace(stderr=text)


def test_a_missing_compiler_disables_the_tree_without_failing():
    profile = profiles.cross_profile("t", ("-mcpu=x",), which=absent)
    assert profile.name == "t"
    assert profile.enabled is False
    assert profile.cmake_args == ()


def test_the_tree_is_a_release_build_with_the_core_flags_and_toolchain():
    profile = profiles.cross_profile(
        "t", ("-mcpu=x", "-mthumb"), run=said(SEARCH), which=present,
    )
    assert profile.enabled is True
    assert "-DCMAKE_BUILD_TYPE=Release" in profile.cmake_args
    assert "-DCMAKE_CXX_FLAGS=-mcpu=x -mthumb" in profile.cmake_args
    assert "-DCMAKE_EXE_LINKER_FLAGS=-mcpu=x -mthumb" in profile.cmake_args
    assert f"-DCMAKE_TOOLCHAIN_FILE={profiles.TOOLCHAIN_FILE}" in profile.cmake_args
    assert profiles.TOOLCHAIN_FILE.is_file()


def test_system_includes_become_clang_tidy_arguments():
    profile = profiles.cross_profile("t", (), run=said(SEARCH), which=present)
    assert json.loads(profile.env["HOUSE_CLANG_TIDY_ARGS"]) == [
        "--extra-arg=-isystem/one",
        "--extra-arg=-isystem/two",
    ]


def test_an_unreadable_search_list_gives_no_arguments():
    assert profiles.system_includes((), run=said("nothing"), which=present) == []


def test_each_tree_is_configured_for_its_own_core():
    m33, m0plus = profiles.trees(run=said(SEARCH), which=present)
    assert m33.name == "cross-m33"
    assert m0plus.name == "cross-m0plus"
    m33_flags = (
        "-mcpu=cortex-m33 -mthumb -march=armv8-m.main+fp+dsp -mfloat-abi=softfp"
    )
    assert f"-DCMAKE_CXX_FLAGS={m33_flags}" in m33.cmake_args
    # AR-4 holds for a Cortex-M0+ image only if this tree compiles for ARMv6-M.
    assert "-DCMAKE_CXX_FLAGS=-mcpu=cortex-m0plus -mthumb" in m0plus.cmake_args
    assert "-DCMAKE_EXE_LINKER_FLAGS=-mcpu=cortex-m0plus -mthumb" in m0plus.cmake_args


def test_the_module_trees_are_the_two_cores():
    assert profiles.cross_m33.name == "cross-m33"
    assert profiles.cross_m0plus.name == "cross-m0plus"
