cmake_minimum_required(VERSION 3.25)
project(galaxy_game_archive LANGUAGES C CXX)
get_filename_component(repo "${CMAKE_CURRENT_SOURCE_DIR}/../../.." ABSOLUTE)
set(GALAXY_NEBULA_TREE "" CACHE PATH "Code-only checkout Nebula pin, con stage target applicati")
set(GALAXY_GAME_GROUP "bootstrap" CACHE STRING "bootstrap, gruppo Game esatto, oppure all")
option(GALAXY_GAME_HOST_AUDIT "Solo compile audit host, nessuna prova PPC" OFF)
option(GALAXY_NATIVE_HOST_GATE "Actual common native host missing-data gate" OFF)
option(GALAXY_NATIVE_HOST_POSITIVE_GATE "Actual positive host service attach with synthetic NBSTORE" OFF)
option(GALAXY_GAME_ENTRY_ARCHIVE_TEST "Scoped actual arena checkpoint in two game TU" OFF)
option(GALAXY_NATIVE_GAME_ENTRY_GATE "Actual game entry preasset regression" OFF)
option(GALAXY_NATIVE_GAME_INIT_GATE "Actual GameSystem::init prefix regression" OFF)
option(GALAXY_NATIVE_GAME_ARCHIVE_GATE "Actual GameSystem holder mandatory archive regression" OFF)
option(GALAXY_NATIVE_GAME_FONT_GATE "Actual GameSystem embedded NFNT regression" OFF)
option(GALAXY_NATIVE_GAME_SEQUENCE_GATE "Actual GameSystem nerve and sequence constructor regression" OFF)
option(GALAXY_NATIVE_GAME_SCENE_GATE "Actual Frame defaults and scene-controller constructor regression" OFF)
option(GALAXY_GAME_MESSAGE_ARCHIVE_TEST "Scoped actual object-holder message checkpoint" OFF)
option(GALAXY_NATIVE_GAME_MESSAGE_GATE "Actual object-holder message initialization" OFF)
option(GALAXY_NATIVE_GAME_CONTROLS_GATE "Actual complete object-holder control/display initialization" OFF)
if(GALAXY_NATIVE_GAME_CONTROLS_GATE AND NOT GALAXY_NATIVE_GAME_MESSAGE_GATE)
    message(FATAL_ERROR "Game controls gate needs shared message initialization")
endif()
option(GALAXY_NATIVE_LAYOUT_PLAIN_GATE "Actual bounded plain NLYT layout" OFF)
option(GALAXY_NATIVE_TPL_PLAIN_GATE "Actual TexMap and RenderTexture bounded TPL boundary" OFF)
option(GALAXY_GAME_ERROR_WATCHER_ARCHIVE_TEST "Strict diagnostic original GameSystem final init path" OFF)
option(GALAXY_NATIVE_GAME_ERROR_WATCHER_GATE "Actual complete GameSystem init and ErrorWatcher layout" OFF)
if(GALAXY_NATIVE_GAME_ERROR_WATCHER_GATE AND (NOT GALAXY_GAME_ERROR_WATCHER_ARCHIVE_TEST OR NOT GALAXY_NATIVE_GAME_CONTROLS_GATE))
    message(FATAL_ERROR "Game ErrorWatcher gate needs complete controls and staged sized layout")
endif()
if(GALAXY_NATIVE_GAME_MESSAGE_GATE AND (NOT GALAXY_NATIVE_GAME_SCENE_GATE OR NOT GALAXY_GAME_MESSAGE_ARCHIVE_TEST))
    message(FATAL_ERROR "Game message gate needs shared scene and holder checkpoint archive")
endif()
if(GALAXY_NATIVE_GAME_SCENE_GATE AND NOT GALAXY_NATIVE_GAME_SEQUENCE_GATE)
    message(FATAL_ERROR "Game scene gate needs shared sequence constructor")
endif()
if(GALAXY_NATIVE_GAME_SEQUENCE_GATE AND NOT GALAXY_NATIVE_GAME_FONT_GATE)
    message(FATAL_ERROR "Game sequence gate needs shared font holder")
endif()
if(GALAXY_NATIVE_GAME_FONT_GATE AND NOT GALAXY_NATIVE_GAME_ARCHIVE_GATE)
    message(FATAL_ERROR "Game font holder gate needs shared archive")
endif()
if(GALAXY_NATIVE_GAME_ARCHIVE_GATE AND NOT GALAXY_NATIVE_GAME_INIT_GATE)
    message(FATAL_ERROR "Game archive holder gate needs shared init prefix")
endif()
if(GALAXY_NATIVE_GAME_INIT_GATE AND NOT GALAXY_NATIVE_GAME_ENTRY_GATE)
    message(FATAL_ERROR "Game init prefix needs shared entry archive")
endif()
if(GALAXY_NATIVE_GAME_ENTRY_GATE AND (NOT GALAXY_NATIVE_HOST_POSITIVE_GATE OR NOT GALAXY_GAME_ENTRY_ARCHIVE_TEST))
    message(FATAL_ERROR "Game entry needs positive host and checkpoint archive")
endif()
if(GALAXY_NATIVE_HOST_POSITIVE_GATE AND NOT GALAXY_NATIVE_HOST_GATE)
    message(FATAL_ERROR "Positive host needs common native host services")
endif()
set(GALAXY_MATERIAL_PACK "" CACHE PATH "Optional verified native four-stage material bundle")
option(GALAXY_GAME_FRAME_PASS_GATE "Build original clear/copy/show GPU gate independently" OFF)
set(GALAXY_GLYPH_PACK "" CACHE PATH "Optional verified native two-stage glyph bundle")
set(GALAXY_PICTURE_PACK "" CACHE PATH "Optional verified native J2D capture-picture bundle")
if(NOT GALAXY_GAME_HOST_AUDIT AND (NOT XSDK OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4))
    message(FATAL_ERROR "Serve xsdk PPC32; host audit solo esplicito")
endif()
if(NOT CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    message(FATAL_ERROR "Questo archive usa la toolchain GNU xsdk")
endif()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
execute_process(COMMAND "${Python3_EXECUTABLE}" "${repo}/scripts/inventory_game_sources.py"
    --tree "${GALAXY_NEBULA_TREE}" --group "${GALAXY_GAME_GROUP}"
    --out "${CMAKE_CURRENT_BINARY_DIR}/game_inventory.json"
    --cmake "${CMAKE_CURRENT_BINARY_DIR}/game_sources.cmake"
    RESULT_VARIABLE status)
if(NOT status EQUAL 0)
    message(FATAL_ERROR "Inventario pinned fallito")
endif()
include("${CMAKE_CURRENT_BINARY_DIR}/game_sources.cmake")
set(petari "${GALAXY_NEBULA_TREE}/native/petari")
set(native "${GALAXY_NEBULA_TREE}/native")
# Replicare il vero fingerprint ABI del modulo, dopo gli adattamenti header.
file(GLOB_RECURSE headers "${petari}/include/*" "${native}/math/include/*" "${native}/include/nebula_prelude.h")
list(SORT headers)
set(abi_text "RMGE01")
foreach(h IN LISTS headers)
    file(SHA256 "${h}" hash)
    string(APPEND abi_text "${hash}")
endforeach()
string(SHA256 abi "${abi_text}")
string(SUBSTRING "${abi}" 0 16 abi)
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${headers})
list(TRANSFORM GALAXY_PINNED_GAME_SOURCES PREPEND "${GALAXY_NEBULA_TREE}/")
set_source_files_properties("${petari}/src/Game/System/NebulaMods.cpp"
    PROPERTIES COMPILE_DEFINITIONS "NEBULA_GAME_ABI=0x${abi}ull")
if(GALAXY_GAME_ENTRY_ARCHIVE_TEST)
    set_source_files_properties("${petari}/src/Game/System/GameSystem.cpp" "${petari}/src/Game/System/Arenas.cpp"
        PROPERTIES COMPILE_DEFINITIONS "GALAXY_NATIVE_GAME_ENTRY_TEST=1")
endif()
if(GALAXY_GAME_MESSAGE_ARCHIVE_TEST)
    set_source_files_properties("${petari}/src/Game/System/GameSystemObjHolder.cpp" PROPERTIES COMPILE_DEFINITIONS "GALAXY_NATIVE_GAME_ENTRY_TEST=1")
endif()
if(GALAXY_GAME_ERROR_WATCHER_ARCHIVE_TEST)
    set_property(SOURCE "${petari}/src/Game/System/GameSystem.cpp" "${petari}/src/Game/Screen/LayoutManager.cpp"
        APPEND PROPERTY COMPILE_DEFINITIONS "GALAXY_NATIVE_GAME_ERROR_WATCHER_TEST=1")
endif()
add_library(galaxy_raw_game STATIC ${GALAXY_PINNED_GAME_SOURCES})
target_include_directories(galaxy_raw_game BEFORE PRIVATE "${native}/math/include"
    "${petari}/include" "${native}/include")
target_compile_definitions(galaxy_raw_game PRIVATE VERSION=1 RMGJ01=0 RMGE01=1 RMGP01=2 RMGK01=3
    NEBULA_GAME_MODULE=1 NEBULA_XBOX360=1 NEBULA_RELEASE=1 _HAS_EXCEPTIONS=0)
set_target_properties(galaxy_raw_game PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS ON
    CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS ON INTERPROCEDURAL_OPTIMIZATION OFF)
# Equivalenti supportati da GCC; i flag Clang-only non vengono passati.
# Nessun -fpermissive, niente fast-math/LTO; preservare conversioni e warning ABI.
target_compile_options(galaxy_raw_game PRIVATE
    -fms-extensions -fno-fast-math -ffp-contract=off -fno-strict-aliasing
    -fno-math-errno -fno-stack-protector -fno-lto -U__SSE2__ -U__ARM_NEON
    -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers -Wno-sign-compare
    -Werror=return-type -Werror=format
    "SHELL:-include ${CMAKE_CURRENT_SOURCE_DIR}/gcc_c_bitcast.h"
    "SHELL:-include nebula_prelude.h"
    # Pari alla policy stock clang -Wno-c++11-narrowing: i sentinel legacy
    # -1 in tabelle unsigned e flag bool nonzero conservano la conversione.
    "$<$<COMPILE_LANGUAGE:CXX>:-Wno-narrowing;-fno-rtti;-fno-exceptions;-fno-sized-deallocation;-fno-aligned-new;-fcheck-new>")
# Una compile-only closure di gruppo non pretende di essere linkabile.
# L'archive all aggiunge i provider matematici veri gia' validati in Xenia
# e le 17 definizioni C originali, da isolare prima del link finale.
if(GALAXY_GAME_GROUP STREQUAL "all")
    # Compilare i wrapper senza prelude e senza macro libm del gioco.
    add_library(galaxy_game_c_runtime OBJECT
        "${native}/math/src/nebula_libc.c"
        "${repo}/ports/xbox360/native_math/native_math.c"
        "${repo}/ports/xbox360/native_math/native_libm.c"
        "${repo}/ports/xbox360/petari_math/sincos_private.cpp")
    target_include_directories(galaxy_game_c_runtime PRIVATE "${repo}/ports/xbox360/native_math"
        "${native}/include" "${native}/math/include")
    target_compile_definitions(galaxy_game_c_runtime PRIVATE
      NEBULA_MATH_SOURCE="${native}/math/src/nebula_math.c"
      NEBULA_LIBM_SOURCE="${native}/math/src/nebula_libm.c")
    target_compile_options(galaxy_game_c_runtime PRIVATE -fno-builtin -fno-math-errno
        -fno-fast-math -ffp-contract=off -fno-strict-aliasing -fno-lto -U__SSE2__ -U__ARM_NEON)
    set_target_properties(galaxy_game_c_runtime PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS ON
        CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS ON INTERPROCEDURAL_OPTIMIZATION OFF)
    target_sources(galaxy_raw_game PRIVATE $<TARGET_OBJECTS:galaxy_game_c_runtime>)
    if(NOT GALAXY_GAME_HOST_AUDIT)
        # Vero link di TUTTE le TU game + provider. Nessun main del gioco.
        add_executable(galaxy_full_game_attach_test full_attach_probe.cpp)
        target_compile_features(galaxy_full_game_attach_test PRIVATE cxx_std_17)
        target_include_directories(galaxy_full_game_attach_test PRIVATE "${native}/include")
        include("${repo}/ports/xbox360/game_allocator_link.cmake")
        galaxy_link_isolated_game(galaxy_full_game_attach_test galaxy_raw_game FULL_CRT WHOLE_ARCHIVE)
        xsdk_add_xex(galaxy_full_game_attach_test NAME "Galaxy original game full archive attach regression")
        if(GALAXY_NATIVE_HOST_GATE)
            include("${CMAKE_CURRENT_SOURCE_DIR}/native_host_gate.cmake")
            galaxy_add_native_host_gate("${GALAXY_NEBULA_TREE}")
        endif()
        if(GALAXY_NATIVE_LAYOUT_PLAIN_GATE)
            include("${repo}/ports/xbox360/nlyt/nlyt_gate.cmake")
            galaxy_add_nlyt_plain_gate("${GALAXY_NEBULA_TREE}")
        endif()
        if(GALAXY_NATIVE_TPL_PLAIN_GATE)
            include("${repo}/ports/xbox360/tpl/tpl_gate.cmake")
            galaxy_add_tpl_plain_gate("${GALAXY_NEBULA_TREE}")
        endif()
        if(V4X_ROOT)
            include("${repo}/ports/xbox360/material_bridge/frame_consumer/frame_consumer.cmake")
            galaxy_add_real_frame_site_gate("${GALAXY_NEBULA_TREE}" "${V4X_ROOT}")
            if(GALAXY_MATERIAL_PACK)
                galaxy_add_real_frame_gpu_gate("${GALAXY_NEBULA_TREE}" "${V4X_ROOT}" "${GALAXY_MATERIAL_PACK}")
            endif()
            if(GALAXY_GAME_FRAME_PASS_GATE)
                include("${repo}/ports/xbox360/material_bridge/pass_probe/pass_gate.cmake")
                galaxy_add_game_frame_pass_gate("${GALAXY_NEBULA_TREE}" "${V4X_ROOT}" "${GALAXY_MATERIAL_PACK}")
            endif()
            if(GALAXY_PICTURE_PACK)
                include("${repo}/ports/xbox360/material_bridge/capture_probe/picture_gate.cmake")
                galaxy_add_capture_picture_gate("${GALAXY_NEBULA_TREE}" "${V4X_ROOT}" "${GALAXY_PICTURE_PACK}")
            endif()
            if(GALAXY_GLYPH_PACK)
                include("${repo}/ports/xbox360/material_bridge/font_probe/glyph_gate.cmake")
                galaxy_add_glyph_gpu_gate("${GALAXY_NEBULA_TREE}" "${V4X_ROOT}" "${GALAXY_GLYPH_PACK}" "${CMAKE_CURRENT_BINARY_DIR}")
            endif()
        endif()
    endif()
endif()
message(STATUS "Game archive group: ${GALAXY_GAME_GROUP}, game ABI fingerprint ${abi}; compile-only until audited isolation + title link")
