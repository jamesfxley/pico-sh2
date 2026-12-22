# SPDX-License-Identifier: MIT
# Cross toolchain for the cross trees (AR-4): arm-none-eabi-gcc, with no SDK.
# The profile in repo_tools/profiles.py supplies the core flags.
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)

find_program(PICO_SH2_ARM_GCC arm-none-eabi-gcc REQUIRED)
find_program(PICO_SH2_ARM_GXX arm-none-eabi-g++ REQUIRED)
set(CMAKE_C_COMPILER "${PICO_SH2_ARM_GCC}")
set(CMAKE_CXX_COMPILER "${PICO_SH2_ARM_GXX}")

# No hosted runtime exists to link a test executable during compiler checks.
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
