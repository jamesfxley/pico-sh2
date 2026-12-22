cmake_minimum_required(VERSION 3.26)

include(cmake/house_bootstrap.cmake)

project(sh2 VERSION 0.3.0 LANGUAGES CXX)

# A cross build is freestanding and omits the host-only test double; the
# library has no SDK or OS dependency. The helpers read CMAKE_CROSSCOMPILING.
house_cxx_common_settings(${CMAKE_CROSSCOMPILING})

# Every compiled source is owned, so -Werror applies to all of them.
house_cxx_add_strict_target(sh2_strict)

# The named profile is validated here; src/sh2/CMakeLists.txt propagates its type.
house_cxx_declare_enum_option(SH2 NAME PROFILE
    DEFAULT default VALUES default large
    DOC "sh2 sizing profile")

# Instrumentation precedes GoogleTest: mixed container instrumentation can
# produce false ASan container-overflow reports.
house_cxx_enable_sanitizers(SH2)

# Options precede subdirectories; an undeclared option reads as an empty string.
house_cxx_declare_tests_option(SH2)

# Enabling fuzzers without tests fails configuration. Non-Clang hosts omit
# fuzz targets.
house_cxx_declare_fuzzers_option(SH2)

# The cross-compiled probe is measured by the footprint gate and its objects
# are read by the heap gate (AR-1, AR-4). Nothing runs it. It is independent of
# GoogleTest and SH2_ENABLE_TESTS, which is off in cross builds. It defaults
# on only for a top-level cross build.
set(SH2_ENABLE_FIRMWARE_PROBE_DEFAULT OFF)
if(PROJECT_IS_TOP_LEVEL AND CMAKE_CROSSCOMPILING)
    set(SH2_ENABLE_FIRMWARE_PROBE_DEFAULT ON)
endif()
option(SH2_ENABLE_FIRMWARE_PROBE "Build the cross-compiled probe image"
    ${SH2_ENABLE_FIRMWARE_PROBE_DEFAULT})

# Installation defaults on only when this is the top-level project. A parent
# owns subproject exports and can enable this option before adding the project.
house_cxx_declare_install_option(SH2)

# When this project's targets are exported, the dependency must export too.
# Set its install mode before fetching, so it sees the selected mode.
house_cxx_propagate_install(SH2 EMB_UTIL)

# Public headers expose emb-util types, so installed packages depend on it too.
house_cxx_dependency(emb_util
    REPOSITORY "https://github.com/jamesfxley/emb-util.git"
    REVISION 196bd9863c59d186e8c004070183df3ba548b642)
house_cxx_make_available(emb_util)

add_subdirectory(src)

if(SH2_ENABLE_TESTS)
    house_cxx_enable_gtest()
    add_subdirectory(tests)
endif()

if(SH2_ENABLE_FIRMWARE_PROBE)
    add_subdirectory(tests/firmware)
endif()

if(SH2_ENABLE_INSTALL)
    set(SH2_EXPORT_TARGETS
        sh2_strict
        sh2_core
        sh2_util
        sh2_shtp
        sh2_reports
        sh2_sh2
    )

    # A cross build creates no fake-hub target to export.
    if(NOT CMAKE_CROSSCOMPILING)
        list(APPEND SH2_EXPORT_TARGETS sh2_testing)
    endif()

    house_cxx_install_package(
        PACKAGE sh2 VERSION ${PROJECT_VERSION}
        NAMESPACE sh2
        TARGETS ${SH2_EXPORT_TARGETS}
        DEPENDS emb_util
    )
endif()
