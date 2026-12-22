add_library(sh2_reports STATIC
    decoders.cpp
)
add_library(sh2::reports ALIAS sh2_reports)

target_sources(sh2_reports PUBLIC
    FILE_SET HEADERS
    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include
    FILES
        include/sh2/reports/sensor_id.hpp
        include/sh2/reports/q_point.hpp
        include/sh2/reports/q_override.hpp
        include/sh2/reports/metadata_q.hpp
        include/sh2/reports/report_layout.hpp
        include/sh2/reports/report_length_table.hpp
        include/sh2/reports/sensor_event.hpp
        include/sh2/reports/decoders.hpp
        include/sh2/reports/timestamp.hpp
)

target_include_directories(sh2_reports PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
)

target_compile_features(sh2_reports PUBLIC cxx_std_20)
target_link_libraries(sh2_reports PUBLIC sh2::util
    PRIVATE sh2_strict)
