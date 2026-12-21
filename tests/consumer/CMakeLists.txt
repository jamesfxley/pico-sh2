cmake_minimum_required(VERSION 3.26)
project(pico_sh2_consumer_smoke LANGUAGES CXX)

# A host consumer runs. A cross consumer has no runtime to link against, so it
# is compiled and not linked, and nothing runs it. A cross package omits the
# fake hub, which only a host consumer links.
if(CMAKE_CROSSCOMPILING)
    set(PICO_SH2_CONSUMER_SOURCE cross_smoke.cxx)
else()
    set(PICO_SH2_CONSUMER_SOURCE consumer_smoke.cxx)
endif()

# Checks installed exports that in-tree aliases can hide.
# This consumer must be skipped by lint (root .lintignore).
find_package(pico_sh2 REQUIRED)

if(CMAKE_CROSSCOMPILING)
    add_library(consumer_smoke OBJECT ${PICO_SH2_CONSUMER_SOURCE})
else()
    add_executable(consumer_smoke ${PICO_SH2_CONSUMER_SOURCE})
endif()

# Every public module is named, so a missing installed target fails here even
# if the aggregate no longer references it.
target_link_libraries(consumer_smoke PRIVATE
    pico_sh2::core
    pico_sh2::util
    pico_sh2::shtp
    pico_sh2::reports
    pico_sh2::sh2
)
if(NOT CMAKE_CROSSCOMPILING)
    target_link_libraries(consumer_smoke PRIVATE pico_sh2::testing)
endif()

target_compile_features(consumer_smoke PRIVATE cxx_std_20)

# Warnings fail here because .lintignore excludes these units from clang-tidy.
# House's CMake helpers, such as house_cxx_add_strict_target(), are unavailable
# in this standalone installed-package consumer, so strict options are stated
# directly.
set(PICO_SH2_CONSUMER_WARNINGS
    -Wall
    -Wextra
    -Wpedantic
    -Wconversion
    -Wsign-conversion
    -Wshadow
    -Wold-style-cast
    -Wformat=2
    -Werror
)
set_source_files_properties(${PICO_SH2_CONSUMER_SOURCE} PROPERTIES
    COMPILE_OPTIONS "${PICO_SH2_CONSUMER_WARNINGS}")
