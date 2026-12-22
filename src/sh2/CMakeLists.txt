add_library(sh2_sh2 STATIC
    session.cpp
)
add_library(sh2::sh2 ALIAS sh2_sh2)

target_sources(sh2_sh2 PUBLIC
    FILE_SET HEADERS
    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include
    FILES
        include/sh2/sh2/channel_binding.hpp
        include/sh2/sh2/command.hpp
        include/sh2/sh2/feature.hpp
        include/sh2/sh2/flush.hpp
        include/sh2/sh2/frs.hpp
        include/sh2/sh2/hal_transport.hpp
        include/sh2/sh2/profile.hpp
        include/sh2/sh2/startup_phase.hpp
        include/sh2/sh2/session.hpp
        include/sh2/sh2/session_timing.hpp
        include/sh2/sh2/detail/deadline.hpp
        include/sh2/sh2/detail/startup.hpp
        include/sh2/sh2/detail/command_engine.hpp
        include/sh2/sh2/detail/frs_engine.hpp
        include/sh2/sh2/detail/input_router.hpp
        include/sh2/sh2/detail/tx_path.hpp
        include/sh2/sh2/session_counters.def
)

target_include_directories(sh2_sh2 PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
)

# Library and consumers must agree on the profile for a consistent Session layout.
# A custom header defines its type and SH2_ACTIVE_PROFILE (AR-5).
# The installed package retains the configured path.
set(SH2_PROFILE_HEADER "" CACHE FILEPATH
    "Header defining a consumer's sizing profile (AR-5); empty for none")
if(SH2_PROFILE_HEADER)
    if(SH2_PROFILE AND NOT SH2_PROFILE STREQUAL "default")
        message(FATAL_ERROR
            "SH2_PROFILE_HEADER and SH2_PROFILE=${SH2_PROFILE} "
            "both select a profile; set one")
    endif()
    if(NOT IS_ABSOLUTE "${SH2_PROFILE_HEADER}"
       OR NOT EXISTS "${SH2_PROFILE_HEADER}")
        message(FATAL_ERROR
            "SH2_PROFILE_HEADER must be an absolute path to an existing "
            "header: '${SH2_PROFILE_HEADER}'")
    endif()
    target_compile_definitions(sh2_sh2 PUBLIC
        "SH2_PROFILE_HEADER=\"${SH2_PROFILE_HEADER}\"")
elseif(SH2_PROFILE STREQUAL "large")
    target_compile_definitions(sh2_sh2 PUBLIC
        SH2_ACTIVE_PROFILE=::sh2::LargeProfile
        SH2_PROFILE_LARGE)
endif()

# Private includes expose umbrella version constants without linking back to core.
target_include_directories(sh2_sh2 PRIVATE
    $<BUILD_INTERFACE:${SH2_PUBLIC_INCLUDE_DIR}>
)

# Version definitions are private to the archive's compile-time check.
house_cxx_version_definitions(sh2_sh2 sh2 PRIVATE)

target_compile_features(sh2_sh2 PUBLIC cxx_std_20)
target_link_libraries(sh2_sh2
    PUBLIC sh2::util sh2::shtp sh2::reports
    PRIVATE sh2_strict)
