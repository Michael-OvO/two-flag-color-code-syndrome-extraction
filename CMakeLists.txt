cmake_minimum_required(VERSION 3.20)
set(CMAKE_MAKE_PROGRAM, "../hack/ninja")
set(CXX, "/usr/bin/g++-11")
# set(CMAKE_C_COMPILER "gcc-11")
# set(CMAKE_CXX_COMPILER "g++-11")
project(steane)

SET(CMAKE_SHARED_LIBRARY_LINK_C_FLAGS "-rdynamic")
set(CMAKE_CXX_STANDARD 20)

# set(SIMD_WIDTH 256)
option(USE_NATIVE_SIMD "Build optimized for the current CPU only" OFF)

# inheriting the same compiler settings as for Stim
# see: https://github.com/quantumlib/Stim/blob/main/CMakeLists.txt
# Convert desired SIMD_WIDTH into machine architecture flags.
if(CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|I386|ARM64)$")
    if(USE_NATIVE_SIMD)
        set(MACHINE_FLAG "-march=native")
    elseif(NOT(SIMD_WIDTH))
        set(MACHINE_FLAG "-mno-avx2" "-msse2")
    elseif(SIMD_WIDTH EQUAL 256)
        set(MACHINE_FLAG "-mavx2" "-msse2")
    elseif(SIMD_WIDTH EQUAL 128)
        set(MACHINE_FLAG "-mno-avx2" "-msse2")
    elseif(SIMD_WIDTH EQUAL 64)
        set(MACHINE_FLAG "-mno-avx2" "-mno-sse2")
    endif()
else()
    set(MACHINE_FLAG "")
endif()

function(set_compile_opts target)
    if(NOT(MSVC))
        target_compile_options(${target} PRIVATE -O3 -Wall -Wpedantic -fno-strict-aliasing ${MACHINE_FLAG})
        target_link_options(${target} PRIVATE -pthread -O3)
    else()
        target_compile_options(${target} PRIVATE ${MACHINE_FLAG})
    endif()
endfunction()

function(entrypoint exec_name exec_cpp)
    add_executable(${exec_name} ${SRC} ${exec_cpp})
    target_link_libraries(${exec_name} PRIVATE ${LIBS})
    set_compile_opts(${exec_name})
endfunction()

set(SRC

    src/lib/config.h
    src/lib/config.cpp
    src/lib/file.h
    src/lib/flags.h
    src/lib/bare_ancilla.h
    src/lib/code_definitions.h

    src/lib/progress.cpp
    src/lib/progress.h
    src/lib/gf2.h

    src/lib/math.h
    src/lib/stats.h
    src/lib/linalg.h
    src/lib/format.h
    src/lib/errors.h

    src/lib/r8.h

    src/error_correction/syndrome_measurer.h
    src/error_correction/decoder.h
    src/error_correction/lut_decoder.h
    src/error_correction/single_flag_time_decoder.h
    src/error_correction/two_flag_time_decoder.h
    src/error_correction/time_decoder.h
    src/error_correction/time_decoder.cpp

    src/schema/schema.h
    src/schema/schema.cpp

    src/sim/device.h
    src/sim/device.cpp

    src/sim/pauli_frame_simulator_device.h
    src/sim/pauli_frame_simulator_device.cpp

    src/experiments/output.h
    src/experiments/experiment.h

    src/experiments/d5_decoder_layout.h
    src/experiments/d7_decoder_layout.h
    src/experiments/distance_profiles.h
    src/experiments/generic_monte_carlo_sim.h
    src/experiments/online_circuit_experiment.h
    src/experiments/online_circuit_experiment.tpp
)

set(TEST

    src/testing/mock_quantum_device.h
    src/testing/ops.h

    src/testing/ops_test.cpp
    src/testing/fake_syndrome_measurer.h

    src/sim/pauli_frame_simulator_device_test.cpp

    src/schema/schema_test.cpp

    src/lib/stats_test.cpp
    src/lib/linalg_test.cpp
    src/lib/flags_test.cpp
    src/lib/bare_ancilla_test.cpp

    src/error_correction/lut_decoder_test.cpp
    src/error_correction/time_decoder_test.cpp

    src/experiments/d5_decoder_layout_test.cpp
    src/experiments/d7_decoder_layout_test.cpp
)

if(CMAKE_CXX_COMPILER_VERSION VERSION_LESS 9.1)
    # this needs to be included on the DCC server, as they have GCC version < 9.1
    # https://en.cppreference.com/w/cpp/filesystem#Notes
    set(LIBFS stdc++fs)
else()
    set(LIBFS "")
endif()

set(LIBS
    ${LIBFS}
    Threads::Threads
    libstim
    fmt::fmt
    eigen
    tsl::sparse_map
    stduuid
    nlohmann_json::nlohmann_json
    git_version

    # Boost::headers
)

# #### Include fmt #####
include(FetchContent)
FetchContent_Declare(fmt
    GIT_REPOSITORY https://github.com/fmtlib/fmt.git
    GIT_TAG 9.1.0)
FetchContent_GetProperties(fmt)

if(NOT fmt_POPULATED)
    FetchContent_Populate(fmt)
    add_subdirectory(${fmt_SOURCE_DIR})
endif()

# #### Include eigen #####
include(FetchContent)
FetchContent_Declare(eigen
    GIT_REPOSITORY https://gitlab.com/libeigen/eigen.git
    GIT_TAG 3.4.0)
FetchContent_GetProperties(eigen)

if(NOT eigen_POPULATED)
    FetchContent_Populate(eigen)
    add_subdirectory(${eigen_SOURCE_DIR})
endif()

# #### Include stduuid #####
include(FetchContent)
FetchContent_Declare(stduuid
    GIT_REPOSITORY https://github.com/mariusbancila/stduuid.git
    GIT_TAG v1.2.3)
FetchContent_GetProperties(stduuid)

if(NOT stduuid_POPULATED)
    FetchContent_Populate(stduuid)
    add_subdirectory(${stduuid_SOURCE_DIR})
endif()

# #### Include Stim #####
include(FetchContent)
FetchContent_Declare(stim
    GIT_REPOSITORY https://github.com/quantumlib/stim.git
    GIT_TAG v1.8.0)
FetchContent_GetProperties(stim)

if(NOT stim_POPULATED)
    FetchContent_Populate(stim)
    add_subdirectory(${stim_SOURCE_DIR})
endif()

find_package(Threads REQUIRED)

# ### Include tsl::sparsemap ###
include(FetchContent)
FetchContent_Declare(sparse_map
    GIT_REPOSITORY https://github.com/Tessil/sparse-map.git
    GIT_TAG v0.6.2)
FetchContent_GetProperties(sparse_map)

if(NOT sparse_map_POPULATED)
    FetchContent_Populate(sparse_map)
    add_subdirectory(${sparse_map_SOURCE_DIR})
endif()

include_directories(BEFORE deps/tclap-1.4.0-rc1/include)

include(FetchContent)
FetchContent_Declare(nlohmann_json
    GIT_REPOSITORY https://github.com/nlohmann/json.git
    GIT_TAG v3.11.2)
FetchContent_GetProperties(nlohmann_json)

if(NOT nlohmann_json_POPULATED)
    FetchContent_Populate(nlohmann_json)
    add_subdirectory(${nlohmann_json_SOURCE_DIR})
endif()

include(cmake/CheckGit.cmake)
CheckGitSetup()

# # Experiments
entrypoint(online_decode src/experiments/online_decode.cpp)
entrypoint(offline_decode src/experiments/offline_decode.cpp)
entrypoint(find_488_d5_logicals src/experiments/find_488_d5_logicals.cpp)
entrypoint(lookup_tables src/experiments/lookup_tables.cpp)
entrypoint(verify_d5_configs src/experiments/verify_d5_configs.cpp)
entrypoint(fingerprint_config_check src/experiments/fingerprint_config_check.cpp)

# Configuration search (supports D5, D7, D9 via --distance parameter)
entrypoint(config_search src/experiments/config_search.cpp)

# D5 Monte Carlo simulation
entrypoint(d5_simulate src/experiments/d5_simulate.cpp)
entrypoint(d7_simulate src/experiments/d7_simulate.cpp)

# ###################### Test ##############################

# # Setting up Google Test ##
FetchContent_Declare(
    googletest

    # Specify the commit you depend on and update it regularly.
    URL https://github.com/google/googletest/archive/609281088cfefc76f9d0ce82e1ff6c30cc3591e5.zip
)

# if(CMAKE_COMPILER_IS_GNUCXX)
# set(GCOVR_PATH "/home/balopat/.virtualenvs/steane/bin/gcovr")
# set(CODE_COVERAGE_VERBOSE TRUE)
# list(APPEND CMAKE_MODULE_PATH "${CMAKE_SOURCE_DIR}/cmake")
# include(CodeCoverage)
# append_coverage_compiler_flags()
# set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -O0")
# set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -O0")

# set(COVERAGE_EXCLUDES "${CMAKE_SOURCE_DIR}/build/*" '_deps/*' 'build/_deps/*')
# setup_target_for_coverage_lcov(
# NAME ${PROJECT_NAME}_coverage_lcov
# EXECUTABLE steane_test
# DEPENDENCIES steane_test
# )
# setup_target_for_coverage_gcovr_html(
# NAME ${PROJECT_NAME}_coverage
# EXECUTABLE steane_test
# DEPENDENCIES steane_test
# )
# endif()

# For Windows: Prevent overriding the parent project's compiler/linker settings
set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

# # Setting up individual tests ##
enable_testing()

add_executable(steane_test ${TEST} ${SRC})

# gcov only available on Linux, skip on Apple
if(APPLE)
    target_link_libraries(steane_test gmock_main gtest_main ${LIBS})
else()
    target_link_libraries(steane_test gmock_main gtest_main ${LIBS} gcov)
endif()
target_compile_definitions(steane_test PUBLIC ${COMPILE_DEFS})

set_compile_opts(steane_test)

include(GoogleTest)
gtest_discover_tests(steane_test PROPERTIES DISCOVERY_TIMEOUT 600)

include(CTest)

enable_testing()
