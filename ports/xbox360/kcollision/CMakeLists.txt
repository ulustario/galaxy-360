cmake_minimum_required(VERSION 3.24)
project(galaxy_kcollision LANGUAGES C CXX)
set(NEBULA_SOURCE "" CACHE PATH "Checkout Nebula fissato")
option(GALAXY_MATH_HOST "Audit GNU ELF host" OFF)
if(GALAXY_MATH_HOST)
  set(GALAXY_TUNABLE_HOST ON CACHE BOOL "Audit host" FORCE)
endif()
add_subdirectory(../game_math_util game-math-util EXCLUDE_FROM_ALL)
add_subdirectory(../native_tunable native-tunable EXCLUDE_FROM_ALL)
find_program(GIT git REQUIRED)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
if(NOT CMAKE_NM OR NOT CMAKE_OBJCOPY)
  message(FATAL_ERROR "Toolchain deve fornire nm e objcopy GNU")
endif()
set(petari "${NEBULA_SOURCE}/native/petari")
set(math "${NEBULA_SOURCE}/native/math/include")
set(checked
  native/petari/src/Game/Map/KCollision.cpp native/petari/src/Game/Map/KCollisionPlus.cpp
  native/petari/src/Game/Util/Table.cpp native/petari/include/Game/Map/KCollision.hpp
  native/petari/include/Game/Camera/CameraPolygonCodeUtil.hpp native/petari/include/Game/Map/CollisionCode.hpp
  native/petari/include/Game/Map/CollisionDirector.hpp native/petari/include/Game/NameObj/NameObj.hpp
  native/petari/include/Game/Util/NameIndex.hpp native/petari/include/Game/Util/Functor.hpp
  native/petari/include/Game/Util/HashUtil.hpp native/petari/include/Game/Util/Table.hpp
  native/petari/include/Game/Util/StringUtil.hpp native/petari/include/Game/Util/Tunable.hpp
  native/petari/include/Game/Util/MathUtil.hpp native/petari/include/Game/System/NebulaArena.hpp
  native/petari/include/Game/System/NebulaList.hpp native/include/nebula_prelude.h
  native/include/nebula_float_cast.h native/include/nebula_format.h)
execute_process(COMMAND "${GIT}" -C "${NEBULA_SOURCE}" diff --quiet HEAD -- ${checked} RESULT_VARIABLE dirty)
if(NOT dirty EQUAL 0)
  message(FATAL_ERROR "Sorgenti KCollision modificati")
endif()
set(remap "${CMAKE_CURRENT_SOURCE_DIR}/../petari_math/remap_math_imports.py")
set(objects)
foreach(source IN ITEMS Map/KCollision Map/KCollisionPlus Util/Table)
  get_filename_component(name "${source}" NAME)
  set(raw "galaxy_${name}_raw")
  add_library("${raw}" OBJECT "${petari}/src/Game/${source}.cpp")
  target_link_libraries("${raw}" PRIVATE galaxy_native_math galaxy_native_tunable)
  add_dependencies("${raw}" galaxy_stage_tunable)
  target_include_directories("${raw}" BEFORE PRIVATE "$<TARGET_PROPERTY:galaxy_native_tunable,INTERFACE_INCLUDE_DIRECTORIES>" "${petari}/include" "${math}")
  target_compile_options("${raw}" PRIVATE -include nebula_prelude.h -fno-builtin -fno-math-errno -ffunction-sections -fdata-sections)
  set(out "${CMAKE_CURRENT_BINARY_DIR}/${name}-native.o")
  add_custom_command(OUTPUT "${out}" COMMAND "${Python3_EXECUTABLE}" "${remap}"
    --nm "${CMAKE_NM}" --objcopy "${CMAKE_OBJCOPY}" "$<TARGET_OBJECTS:${raw}>" "${out}"
    DEPENDS "${raw}" $<TARGET_OBJECTS:${raw}> "${remap}" VERBATIM)
  set_source_files_properties("${out}" PROPERTIES EXTERNAL_OBJECT TRUE GENERATED TRUE)
  list(APPEND objects "${out}")
endforeach()
add_library(galaxy_kcollision STATIC ${objects})
set_target_properties(galaxy_kcollision PROPERTIES LINKER_LANGUAGE CXX)
target_link_libraries(galaxy_kcollision PUBLIC galaxy_game_math_util galaxy_native_tunable)
add_executable(galaxy_kcollision_probe probe.cpp)
add_dependencies(galaxy_kcollision_probe galaxy_stage_tunable)
target_link_libraries(galaxy_kcollision_probe PRIVATE galaxy_kcollision)
target_include_directories(galaxy_kcollision_probe BEFORE PRIVATE "$<TARGET_PROPERTY:galaxy_native_tunable,INTERFACE_INCLUDE_DIRECTORIES>")
target_link_options(galaxy_kcollision_probe PRIVATE -Wl,--gc-sections)
target_compile_options(galaxy_kcollision_probe PRIVATE -UNDEBUG)
if(GALAXY_MATH_HOST)
  enable_testing()
  add_test(NAME galaxy_kcollision_probe COMMAND galaxy_kcollision_probe)
else()
  xsdk_add_xex(galaxy_kcollision_probe NAME "Galaxy original collision server")
endif()
