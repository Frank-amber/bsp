cmake_minimum_required(VERSION 3.14)
project(c_bsp C)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(bsp_core STATIC
    src/bsp_ringbuf.c
    src/bsp_crc16.c
    src/bsp_pid.c
)
target_include_directories(bsp_core PUBLIC include)

enable_testing()
add_executable(test_bsp_c tests/test_bsp_c.c)
target_link_libraries(test_bsp_c PRIVATE bsp_core)
if(UNIX)
    target_link_libraries(test_bsp_c PRIVATE m)
endif()
add_test(NAME bsp_c_unit_tests COMMAND test_bsp_c)
