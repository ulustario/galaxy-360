cmake_minimum_required(VERSION 3.24)
project(galaxy_game_math_util LANGUAGES C CXX)
set(NEBULA_SOURCE "" CACHE PATH "Checkout Nebula fissato")
option(GALAXY_MATH_HOST "Audit GNU ELF host" OFF)
add_subdirectory(../petari_math petari-math EXCLUDE_FROM_ALL)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
if(NOT CMAKE_NM OR NOT CMAKE_OBJCOPY)
  message(FATAL_ERROR "Toolchain deve fornire nm e objcopy GNU")
endif()
set(petari "${NEBULA_SOURCE}/native/petari")
set(math "${NEBULA_SOURCE}/native/math/include")
set(checked native/petari/src/Game/Util/MathUtil.cpp native/petari/include/Game/Util/MathUtil.hpp
  native/petari/include/Game/Util/MtxUtil.hpp native/petari/include/Game/Util/SingletonHolder.hpp
  native/petari/include/Game/System/GameSystem.hpp native/petari/include/Game/System/GameSystemObjHolder.hpp
  native/petari/include/Game/System/NerveExecutor.hpp native/petari/include/Game/System/NebulaArena.hpp
  native/petari/include/Game/System/NebulaList.hpp native/petari/include/NebulaGpu.h
  native/petari/include/ModelFileNumbers.h native/petari/include/NebulaGpuTypes.h
  native/math/include/nebula_color.h native/include/nebula_game_api.h native/include/nebula_frame_list.h
  native/include/nebula_limits.h runtime/src/render/materials/nebula_limits.hlsli)
execute_process(COMMAND "${GIT}" -C "${NEBULA_SOURCE}" diff --quiet HEAD -- ${checked} RESULT_VARIABLE dirty)
if(NOT dirty EQUAL 0)
  message(FATAL_ERROR "Sorgenti MathUtil modificati")
endif()
add_library(galaxy_math_util_raw OBJECT "${petari}/src/Game/Util/MathUtil.cpp")
target_link_libraries(galaxy_math_util_raw PRIVATE galaxy_native_math)
target_include_directories(galaxy_math_util_raw PRIVATE "${petari}/include" "${math}")
target_compile_options(galaxy_math_util_raw PRIVATE -include nebula_types.h -fno-builtin -fno-math-errno -ffunction-sections -fdata-sections)
set(out "${CMAKE_CURRENT_BINARY_DIR}/game-math-util-native.o")
set(remap "${CMAKE_CURRENT_SOURCE_DIR}/../petari_math/remap_math_imports.py")
add_custom_command(OUTPUT "${out}" COMMAND "${Python3_EXECUTABLE}" "${remap}"
  --nm "${CMAKE_NM}" --objcopy "${CMAKE_OBJCOPY}" "$<TARGET_OBJECTS:galaxy_math_util_raw>" "${out}"
  DEPENDS galaxy_math_util_raw $<TARGET_OBJECTS:galaxy_math_util_raw> "${remap}" VERBATIM)
set_source_files_properties("${out}" PROPERTIES EXTERNAL_OBJECT TRUE GENERATED TRUE)
add_library(galaxy_game_math_util STATIC "${out}")
set_target_properties(galaxy_game_math_util PROPERTIES LINKER_LANGUAGE CXX)
target_link_libraries(galaxy_game_math_util PUBLIC galaxy_petari_math)
add_executable(galaxy_game_math_util_probe probe.cpp)
target_link_libraries(galaxy_game_math_util_probe PRIVATE galaxy_game_math_util)
target_link_options(galaxy_game_math_util_probe PRIVATE -Wl,--gc-sections)
target_compile_options(galaxy_game_math_util_probe PRIVATE -UNDEBUG)
if(GALAXY_MATH_HOST)
  enable_testing()
  add_test(NAME galaxy_game_math_util_probe COMMAND galaxy_game_math_util_probe)
else()
  xsdk_add_xex(galaxy_game_math_util_probe NAME "Galaxy collision math primitives")
endif()
