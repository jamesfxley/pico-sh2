house_cxx_add_module_test(sh2 core
    SOURCES
        sh2_test.cpp
)

# Version definitions stay on this test; sh2::core is an INTERFACE target
# whose definitions would reach installed consumers.
house_cxx_version_definitions(sh2_core_tests sh2 PRIVATE)
