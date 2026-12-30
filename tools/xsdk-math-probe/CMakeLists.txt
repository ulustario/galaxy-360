cmake_minimum_required(VERSION 3.24)
project(galaxy_nebula_math_probe LANGUAGES C CXX)
set(NEBULA_SOURCE "" CACHE PATH "Pinned checkout of keepvaibin/nebula")
option(GALAXY_MATH_HOST "Host scalar audit only, not Xenon" OFF)
if(NOT EXISTS "${NEBULA_SOURCE}/native/math/src/nebula_math.c")
  message(FATAL_ERROR "Specify NEBULA_SOURCE: checkout 4f40d958b58e6d96e5063c68abd56e605c601869")
endif()
find_program(GIT git REQUIRED)
execute_process(COMMAND "${GIT}" -C "${NEBULA_SOURCE}" rev-parse HEAD
    OUTPUT_VARIABLE NEBULA_SHA OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
if(NOT NEBULA_SHA STREQUAL "4f40d958b58e6d96e5063c68abd56e605c601869")
  message(FATAL_ERROR "Probe requires pinned Nebula revision, got ${NEBULA_SHA}")
endif()
execute_process(COMMAND "${GIT}" -C "${NEBULA_SOURCE}" diff --quiet HEAD -- 
    native/include/nebula_types.h native/math/include/nebula_math.h native/math/src/nebula_math.c
    RESULT_VARIABLE MATH_DIRTY)
if(NOT MATH_DIRTY EQUAL 0)
  message(FATAL_ERROR "Probe requires original unmodified math source at the pinned revision")
endif()
if(NOT GALAXY_MATH_HOST AND (NOT COMMAND xsdk_add_xex OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4))
  message(FATAL_ERROR "Use the open xsdk PPC32 toolchain or explicitly opt into the host audit")
endif()
add_executable(galaxy_nebula_math_probe probe.c "${NEBULA_SOURCE}/native/math/src/nebula_math.c")
target_include_directories(galaxy_nebula_math_probe PRIVATE
    "${NEBULA_SOURCE}/native/include" "${NEBULA_SOURCE}/native/math/include")
target_compile_features(galaxy_nebula_math_probe PRIVATE c_std_11)
# Original math.c expects the game's force-included type declarations.
# Keep the scalar path and original operation grouping; no FMA/fast math.
target_compile_options(galaxy_nebula_math_probe PRIVATE -include nebula_types.h -UNDEBUG
    -U__SSE2__ -U__ARM_NEON -fno-fast-math -ffp-contract=off -fno-strict-aliasing)
target_link_libraries(galaxy_nebula_math_probe PRIVATE m)
if(GALAXY_MATH_HOST)
  target_compile_definitions(galaxy_nebula_math_probe PRIVATE GALAXY_MATH_HOST)
  enable_testing()
  add_test(NAME galaxy_nebula_math_probe COMMAND galaxy_nebula_math_probe)
else()
  xsdk_add_xex(galaxy_nebula_math_probe NAME "Galaxy 360 Nebula math probe")
endif()
