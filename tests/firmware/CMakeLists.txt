# These libnosys stubs warn at link time. --defsym binds each name to
# cross_probe_stub.cpp's stub without a C++ declaration of a C library name.
# GNU ld documents binding a symbol to an existing symbol's address:
# https://sourceware.org/binutils/docs-2.45/ld/Options.html (--defsym).
# Calls through a bound function name are UNCONFIRMED; probes never run.
# _sbrk and _exit stay with nosys.
set(PICO_SH2_PROBE_SYSCALLS _chown _close _execve _fork _fstat _getentropy
    _getpid _gettimeofday _isatty _kill _link _lseek _open _read _readlink _stat
    _symlink _times _unlink _wait _write)

# A freestanding cross-compiled image that exists to be measured and to prove
# the headers stand alone. Nothing runs it. Its sources are owned, so the strict
# target's warnings are errors here. No exceptions and no RTTI, and the nosys
# specs, make the link fail on any symbol that newlib and libnosys do not define,
# such as an SDK, RTOS or thread function (AR-4).
function(pico_sh2_add_cross_probe NAME)
    cmake_parse_arguments(PROBE "" "SOURCE" "LIBRARIES" ${ARGN})
    if(NOT PROBE_SOURCE OR PROBE_UNPARSED_ARGUMENTS)
        message(FATAL_ERROR "pico_sh2_add_cross_probe(${NAME}): SOURCE is "
            "required and nothing else is accepted but LIBRARIES")
    endif()
    add_executable(${NAME} ${PROBE_SOURCE} cross_probe_stub.cpp)
    set_target_properties(${NAME} PROPERTIES SUFFIX ".elf")
    target_compile_features(${NAME} PRIVATE cxx_std_20)
    target_link_libraries(${NAME} PRIVATE pico_sh2_strict ${PROBE_LIBRARIES})
    target_compile_options(${NAME} PRIVATE -fno-exceptions -fno-rtti)
    target_link_options(${NAME} PRIVATE --specs=nosys.specs)
    foreach(syscall IN LISTS PICO_SH2_PROBE_SYSCALLS)
        target_link_options(${NAME} PRIVATE
            LINKER:--defsym=${syscall}=pico_sh2_probe_unsupported)
    endforeach()
endfunction()

# The footprint probe uses static storage (tests/firmware/README.md; AR-4).
pico_sh2_add_cross_probe(pico_sh2_cross_probe
    SOURCE cross_probe.cpp
    LIBRARIES pico_sh2::core
)

# The heap gate must refuse this image's objects, which proves it detects an
# allocation (AR-1).
pico_sh2_add_cross_probe(pico_sh2_allocating_fixture
    SOURCE allocating_fixture.cpp
)
