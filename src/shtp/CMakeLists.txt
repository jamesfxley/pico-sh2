add_library(sh2_shtp STATIC
    engine.cpp
    advertisement.cpp
)
add_library(sh2::shtp ALIAS sh2_shtp)

target_sources(sh2_shtp PUBLIC
    FILE_SET HEADERS
    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include
    FILES
        include/sh2/shtp/channels.hpp
        include/sh2/shtp/header.hpp
        include/sh2/shtp/advertisement.hpp
        include/sh2/shtp/engine.hpp
)

target_include_directories(sh2_shtp PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
)

target_compile_features(sh2_shtp PUBLIC cxx_std_20)
target_link_libraries(sh2_shtp PUBLIC sh2::util
    PRIVATE sh2_strict)
