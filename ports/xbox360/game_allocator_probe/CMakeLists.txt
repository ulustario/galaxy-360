cmake_minimum_required(VERSION 3.25)
project(galaxy_game_allocator_probe LANGUAGES CXX)
if(NOT COMMAND xsdk_add_xex OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4)
    message(FATAL_ERROR "Gate allocatore reale: toolchain xsdk PPC32 necessaria")
endif()
get_filename_component(repo "${CMAKE_CURRENT_SOURCE_DIR}/../../.." ABSOLUTE)
set(GALAXY_NEBULA_TREE "" CACHE PATH "Sparse sorgenti raw Nebula pin")
if(NOT IS_DIRECTORY "${GALAXY_NEBULA_TREE}")
    message(FATAL_ERROR "Specificare il checkout raw (otto file codice, nessun asset)")
endif()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(staged "${CMAKE_CURRENT_BINARY_DIR}/pinned")
execute_process(COMMAND "${Python3_EXECUTABLE}" "${repo}/scripts/stage_allocator_probe.py"
    --tree "${GALAXY_NEBULA_TREE}" --out "${staged}" RESULT_VARIABLE status)
if(NOT status EQUAL 0)
    message(FATAL_ERROR "Staging allocatore fallito")
endif()
# Reconfigure se uno dei veri sorgenti/helper viene aggiornato.
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${repo}/scripts/stage_allocator_probe.py" "${repo}/scripts/stage_arena_memory_x360.py"
    "${GALAXY_NEBULA_TREE}/native/petari/src/Game/System/NebulaArena.cpp"
    "${GALAXY_NEBULA_TREE}/native/petari/include/Game/System/NebulaArena.hpp"
    "${GALAXY_NEBULA_TREE}/native/petari/include/Game/System/NebulaList.hpp"
    "${GALAXY_NEBULA_TREE}/native/include/nebula_game_api.h"
    "${GALAXY_NEBULA_TREE}/native/include/nebula_types.h"
    "${GALAXY_NEBULA_TREE}/native/include/nebula_frame_list.h"
    "${GALAXY_NEBULA_TREE}/native/include/nebula_limits.h"
    "${GALAXY_NEBULA_TREE}/runtime/src/render/materials/nebula_limits.hlsli")
add_library(galaxy_raw_game STATIC
    "${staged}/native/petari/src/Game/System/NebulaArena.cpp"
    "${repo}/tests/game_allocator_isolation_game.cpp")
target_compile_features(galaxy_raw_game PRIVATE cxx_std_17)
target_compile_definitions(galaxy_raw_game PRIVATE NEBULA_XBOX360=1)
target_compile_options(galaxy_raw_game PRIVATE -fno-sized-deallocation -fno-aligned-new
    -fcheck-new -fno-exceptions -fno-rtti -fno-lto -UNDEBUG
    -include "${staged}/stubs/panic.hpp")
target_include_directories(galaxy_raw_game PRIVATE "${staged}/stubs"
    "${staged}/native/petari/include" "${staged}/native/include")
set_target_properties(galaxy_raw_game PROPERTIES INTERPROCEDURAL_OPTIMIZATION OFF)
add_executable(galaxy_game_allocator_test "${repo}/tests/game_allocator_isolation_host.cpp"
    "${repo}/ports/xbox360/arena_memory_x360.cpp")
target_compile_features(galaxy_game_allocator_test PRIVATE cxx_std_17)
target_compile_options(galaxy_game_allocator_test PRIVATE -UNDEBUG)
target_include_directories(galaxy_game_allocator_test PRIVATE "${staged}/native/include")
include("${repo}/ports/xbox360/game_allocator_link.cmake")
galaxy_link_isolated_game(galaxy_game_allocator_test galaxy_raw_game)
xsdk_add_xex(galaxy_game_allocator_test NAME "Galaxy game allocator isolation regression")
