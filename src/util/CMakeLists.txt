add_library(sh2_util INTERFACE)
add_library(sh2::util ALIAS sh2_util)

target_sources(sh2_util INTERFACE
    FILE_SET HEADERS
    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include
    FILES
        include/sh2/util/result.hpp
)

target_include_directories(sh2_util INTERFACE
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
)

target_compile_features(sh2_util INTERFACE cxx_std_20)

# Public headers expose emb_util::Result; other modules inherit this dependency.
target_link_libraries(sh2_util INTERFACE emb_util::core)
