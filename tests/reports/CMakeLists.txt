house_cxx_add_module_test(sh2 reports
    SOURCES
        sensor_id_test.cpp
        q_point_test.cpp
        report_layout_test.cpp
        report_length_table_test.cpp
        decoders_test.cpp
        metadata_q_test.cpp
        timestamp_test.cpp
)

# Walks arbitrary cargoes through the report splitter and decoders.
house_cxx_add_fuzzer(sh2_report_fuzz
    PACKAGE sh2
    SOURCE report_fuzz.cpp
    LIBRARIES sh2::reports
    CORPUS corpus/sh2_report_fuzz
    RUNS 100000
)
