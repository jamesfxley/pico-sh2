add_library(sh2_testing STATIC
    fake_hub.cpp
)
add_library(sh2::testing ALIAS sh2_testing)

target_sources(sh2_testing PUBLIC
    FILE_SET HEADERS
    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include
    FILES
        include/sh2/testing/fake_hub.hpp
        include/sh2/testing/frame_builder.hpp
)

target_include_directories(sh2_testing PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
)

target_compile_features(sh2_testing PUBLIC cxx_std_20)
target_link_libraries(sh2_testing
    PUBLIC sh2::sh2
    PRIVATE sh2_strict)
