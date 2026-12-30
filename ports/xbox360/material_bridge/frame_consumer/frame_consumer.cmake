# This gate reuses the already-isolated whole-game archive. No duplicate
# source compilation or allocator/CRT remapping. Include from game_archive
# after galaxy_link_isolated_game(galaxy_full_game_attach_test ...).
function(galaxy_add_real_frame_site_gate nebula v4x)
    if(NOT XSDK OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4 OR NOT TARGET galaxy_full_game_attach_test_isolated_game)
        message(FATAL_ERROR "Real Frame site gate needs full isolated PPC game archive")
    endif()
    if(NOT EXISTS "${v4x}/third_party/vulkan-headers/include/vulkan/vulkan.h")
        message(FATAL_ERROR "Missing pinned Vulkan4Xenon API headers")
    endif()
    execute_process(COMMAND git -C "${v4x}" rev-parse HEAD OUTPUT_VARIABLE pin
        OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
    if(NOT pin STREQUAL "077b5e2a6e1d2944922e1402c712b5e50bcc3740")
        message(FATAL_ERROR "Vulkan4Xenon API pin mismatch")
    endif()
    set(target galaxy_real_frame_site_test)
    add_executable("${target}" "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/probe.cpp")
    target_compile_features("${target}" PRIVATE cxx_std_17)
    target_compile_definitions("${target}" PRIVATE NEBULA_XBOX360=1 NEBULA_RELEASE=1
        VERSION=1 RMGJ01=0 RMGE01=1 RMGP01=2 RMGK01=3)
    target_compile_options("${target}" PRIVATE -UNDEBUG -fno-fast-math -ffp-contract=off
        "SHELL:-include nebula_prelude.h")
    target_include_directories("${target}" PRIVATE "${nebula}/native/math/include"
        "${nebula}/native/petari/include" "${nebula}/native/include"
        "${v4x}/third_party/vulkan-headers/include")
    set(archive "${CMAKE_CURRENT_BINARY_DIR}/galaxy_full_game_attach_test.game.isolated.a")
    add_dependencies("${target}" galaxy_full_game_attach_test_isolated_game)
    target_link_libraries("${target}" PRIVATE "-Wl,--whole-archive" "${archive}" "-Wl,--no-whole-archive")
    set_property(TARGET "${target}" APPEND PROPERTY LINK_DEPENDS "${archive}")
    xsdk_add_xex("${target}" NAME "Galaxy genuine Frame site CPU consumption")
endfunction()
