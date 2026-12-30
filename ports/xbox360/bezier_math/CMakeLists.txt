cmake_minimum_required(VERSION 3.24)
project(galaxy_bezier_math LANGUAGES C CXX)
set(NEBULA_SOURCE "" CACHE PATH "Checkout Nebula fissato")
option(GALAXY_MATH_HOST "Audit GNU ELF host" OFF)
if(GALAXY_MATH_HOST)
  set(GALAXY_TUNABLE_HOST ON CACHE BOOL "Audit host" FORCE)
endif()
add_subdirectory(../petari_math petari-math EXCLUDE_FROM_ALL)
add_subdirectory(../native_tunable native-tunable EXCLUDE_FROM_ALL)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
if(NOT CMAKE_NM OR NOT CMAKE_OBJCOPY)
  message(FATAL_ERROR "Toolchain deve fornire nm e objcopy GNU")
endif()
set(petari "${NEBULA_SOURCE}/native/petari")
set(math "${NEBULA_SOURCE}/native/math/include")
set(checked native/petari/src/Game/Map/BezierRail.cpp
  native/petari/include/Game/Map/BezierRail.hpp native/petari/include/Game/Map/RailPart.hpp
  native/petari/include/Game/Util/MathUtil.hpp native/petari/include/Game/Util/Table.hpp
  native/petari/include/Game/Util/PlacementUtil.hpp native/petari/include/Game/Util/StringUtil.hpp
  native/petari/include/Game/Util/Tunable.hpp native/petari/include/NebulaGpu.h
  native/petari/include/ModelFileNumbers.h native/petari/include/NebulaGpuTypes.h
  native/math/include/nebula_color.h native/include/nebula_game_api.h native/include/nebula_frame_list.h
  native/include/nebula_limits.h runtime/src/render/materials/nebula_limits.hlsli)
execute_process(COMMAND "${GIT}" -C "${NEBULA_SOURCE}" diff --quiet HEAD -- ${checked} RESULT_VARIABLE dirty)
if(NOT dirty EQUAL 0)
  message(FATAL_ERROR "Sorgenti BezierRail selezionati modificati")
endif()
add_library(galaxy_bezier_raw OBJECT "${petari}/src/Game/Map/BezierRail.cpp")
target_link_libraries(galaxy_bezier_raw PRIVATE galaxy_native_math galaxy_native_tunable)
add_dependencies(galaxy_bezier_raw galaxy_stage_tunable)
# Prima l'header di staging, che garantisce record nebtun densi.
target_include_directories(galaxy_bezier_raw BEFORE PRIVATE
  "$<TARGET_PROPERTY:galaxy_native_tunable,INTERFACE_INCLUDE_DIRECTORIES>"
  "${petari}/include" "${math}")
target_compile_options(galaxy_bezier_raw PRIVATE -include nebula_types.h -fno-builtin -fno-math-errno -ffunction-sections -fdata-sections)
set(out "${CMAKE_CURRENT_BINARY_DIR}/bezier-native.o")
set(remap "${CMAKE_CURRENT_SOURCE_DIR}/../petari_math/remap_math_imports.py")
add_custom_command(OUTPUT "${out}" COMMAND "${Python3_EXECUTABLE}" "${remap}"
  --nm "${CMAKE_NM}" --objcopy "${CMAKE_OBJCOPY}" "$<TARGET_OBJECTS:galaxy_bezier_raw>" "${out}"
  DEPENDS galaxy_bezier_raw $<TARGET_OBJECTS:galaxy_bezier_raw> "${remap}" VERBATIM)
set_source_files_properties("${out}" PROPERTIES EXTERNAL_OBJECT TRUE GENERATED TRUE)
add_library(galaxy_bezier_math STATIC "${out}")
set_target_properties(galaxy_bezier_math PROPERTIES LINKER_LANGUAGE CXX)
target_link_libraries(galaxy_bezier_math PUBLIC galaxy_petari_math galaxy_native_tunable)
add_executable(galaxy_bezier_rail_probe probe.cpp)
add_dependencies(galaxy_bezier_rail_probe galaxy_stage_tunable)
target_link_libraries(galaxy_bezier_rail_probe PRIVATE galaxy_bezier_math)
target_include_directories(galaxy_bezier_rail_probe BEFORE PRIVATE "$<TARGET_PROPERTY:galaxy_native_tunable,INTERFACE_INCLUDE_DIRECTORIES>")
target_link_options(galaxy_bezier_rail_probe PRIVATE -Wl,--gc-sections)
target_compile_options(galaxy_bezier_rail_probe PRIVATE -UNDEBUG)
if(GALAXY_MATH_HOST)
  enable_testing()
  add_test(NAME galaxy_bezier_rail_probe COMMAND galaxy_bezier_rail_probe)
else()
  xsdk_add_xex(galaxy_bezier_rail_probe NAME "Galaxy original Bezier rail")
endif()
