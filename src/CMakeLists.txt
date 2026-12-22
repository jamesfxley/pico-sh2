set(SH2_PUBLIC_INCLUDE_DIR ${CMAKE_CURRENT_SOURCE_DIR}/include)

add_subdirectory(util)
add_subdirectory(shtp)
add_subdirectory(reports)
add_subdirectory(sh2)

# Build the hub emulator only for hosts; a cross build is freestanding.
if(NOT CMAKE_CROSSCOMPILING)
    add_subdirectory(testing)
endif()

add_library(sh2_core INTERFACE)
add_library(sh2::core ALIAS sh2_core)

target_sources(sh2_core INTERFACE
    FILE_SET HEADERS
    BASE_DIRS ${SH2_PUBLIC_INCLUDE_DIR}
    FILES
        ${SH2_PUBLIC_INCLUDE_DIR}/sh2/sh2.hpp
)

target_include_directories(sh2_core INTERFACE
    $<BUILD_INTERFACE:${SH2_PUBLIC_INCLUDE_DIR}>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
)

target_compile_features(sh2_core INTERFACE cxx_std_20)

target_link_libraries(sh2_core INTERFACE
    sh2::util
    sh2::shtp
    sh2::reports
    sh2::sh2
)
