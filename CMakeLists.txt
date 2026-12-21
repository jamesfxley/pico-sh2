cmake_minimum_required(VERSION 3.26)

include(cmake/house_bootstrap.cmake)

project(pico_sh2 VERSION 0.2.0 LANGUAGES CXX)

# A cross build is freestanding and omits the host-only test double; the
# library has no SDK or OS dependency. The helpers read CMAKE_CROSSCOMPILING.
house_cxx_common_settings(${CMAKE_CROSSCOMPILING})

# Every compiled source is owned, so -Werror applies to all of them.
house_cxx_add_strict_target(pico_sh2_strict)

# The named profile is validated here; src/sh2/CMakeLists.txt propagates its type.
house_cxx_declare_enum_option(PICO_SH2 NAME PROFILE
    DEFAULT default VALUES default large
    DOC "pico-sh2 sizing profile")

# Instrumentation precedes GoogleTest: mixed container instrumentation can
# produce false ASan container-overflow reports.
house_cxx_enable_sanitizers(PICO_SH2)

# Options precede subdirectories; an undeclared option reads as an empty string.
house_cxx_declare_tests_option(PICO_SH2)

# Enabling fuzzers without tests fails configuration. Non-Clang hosts omit
# fuzz targets.
house_cxx_declare_fuzzers_option(PICO_SH2)

# The cross-compiled probe is measured by the footprint gate and its objects
# are read by the heap gate (AR-1, AR-4). Nothing runs it. It is independent of
# GoogleTest and PICO_SH2_ENABLE_TESTS, which is off in cross builds. It defaults
# on only for a top-level cross build.
set(PICO_SH2_ENABLE_FIRMWARE_PROBE_DEFAULT OFF)
if(PROJECT_IS_TOP_LEVEL AND CMAKE_CROSSCOMPILING)
    set(PICO_SH2_ENABLE_FIRMWARE_PROBE_DEFAULT ON)
endif()
option(PICO_SH2_ENABLE_FIRMWARE_PROBE "Build the cross-compiled probe image"
    ${PICO_SH2_ENABLE_FIRMWARE_PROBE_DEFAULT})

# Installation defaults on only when this is the top-level project. A parent
# owns subproject exports and can enable this option before adding the project.
house_cxx_declare_install_option(PICO_SH2)

# When this project's targets are exported, the dependency must export too.
# Set its install mode before fetching, so it sees the selected mode.
house_cxx_propagate_install(PICO_SH2 EMB_UTIL)

# Public headers expose emb-util types, so installed packages depend on it too.
house_cxx_dependency(emb_util
    REPOSITORY "https://github.com/jamesfxley/emb-util.git"
    REVISION 196bd9863c59d186e8c004070183df3ba548b642)
house_cxx_make_available(emb_util)

add_subdirectory(src)

if(PICO_SH2_ENABLE_TESTS)
    house_cxx_enable_gtest()
    add_subdirectory(tests)
endif()

if(PICO_SH2_ENABLE_FIRMWARE_PROBE)
    add_subdirectory(tests/firmware)
endif()

if(PICO_SH2_ENABLE_INSTALL)
    set(PICO_SH2_EXPORT_TARGETS
        pico_sh2_strict
        pico_sh2_core
        pico_sh2_util
        pico_sh2_shtp
        pico_sh2_reports
        pico_sh2_sh2
    )

    # A cross build creates no fake-hub target to export.
    if(NOT CMAKE_CROSSCOMPILING)
        list(APPEND PICO_SH2_EXPORT_TARGETS pico_sh2_testing)
    endif()

    house_cxx_install_package(
        PACKAGE pico_sh2 VERSION ${PROJECT_VERSION}
        NAMESPACE pico_sh2
        TARGETS ${PICO_SH2_EXPORT_TARGETS}
        DEPENDS emb_util
    )
endif()
