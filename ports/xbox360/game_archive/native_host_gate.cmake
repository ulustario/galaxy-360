# Real common native host. No renderer substitution and no data required.
function(galaxy_add_native_host_gate nebula)
    if(NOT XSDK OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4 OR NOT TARGET galaxy_full_game_attach_test_isolated_game)
        message(FATAL_ERROR "Common native host needs the actual full isolated PPC archive")
    endif()
    get_filename_component(repo "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../../.." ABSOLUTE)
    set(native "${nebula}/native")
    set(rt "${nebula}/runtime/src")
    set(host "${native}/host/host_main.cpp")
    if(NOT EXISTS "${rt}/asset_store_x360.cpp")
        message(FATAL_ERROR "Actual native AssetStore not staged")
    endif()
    # Host uses its own CRT / C++20. Only the game archive is symbol-isolated.
    set_source_files_properties("${host}" PROPERTIES COMPILE_DEFINITIONS "main=galaxy_native_host_main")
    # Due gate distinti, stessi provider host realmente compilati una volta.
    add_library(galaxy_native_host_common OBJECT
        "${nebula}/tools/test_driver/run_options.cpp"
        "${rt}/mod_plugins.cpp" "${rt}/luma.cpp" "${rt}/mods.cpp"
        "${rt}/texture_categories.cpp" "${rt}/dolphin_pack.cpp" "${rt}/mod_xml.cpp"
        "${rt}/atomic_file.cpp" "${rt}/save_files.cpp" "${rt}/asset_store_x360.cpp"
        "${rt}/crash_report.cpp" "${rt}/discord_presence.cpp"
        "${rt}/mii_import.cpp" "${rt}/mii_formats.cpp" "${rt}/pointer_control.cpp"
        "${repo}/ports/xbox360/arena_memory_x360.cpp")
    target_compile_features(galaxy_native_host_common PRIVATE cxx_std_20)
    target_compile_definitions(galaxy_native_host_common PRIVATE NEBULA_XBOX360=1 NEBULA_RELEASE=1 NEBULA_VERSION="2.0.1")
    target_compile_options(galaxy_native_host_common PRIVATE -fno-fast-math -ffp-contract=off -fno-lto)
    target_include_directories(galaxy_native_host_common PRIVATE "${native}/include" "${nebula}/runtime/include"
        "${rt}" "${repo}/ports/xbox360")
    set(targets galaxy_native_host_missing_data_test)
    if(GALAXY_NATIVE_HOST_POSITIVE_GATE)
        list(APPEND targets galaxy_native_host_positive_test)
    endif()
    if(GALAXY_NATIVE_GAME_ENTRY_GATE)
        list(APPEND targets galaxy_native_host_game_entry_test)
    endif()
    foreach(target IN LISTS targets)
        if(target STREQUAL "galaxy_native_host_positive_test")
            set(probe "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/native_host_positive.cpp")
            set(title "Galaxy genuine native host synthetic positive attach")
        elseif(target STREQUAL "galaxy_native_host_game_entry_test")
            set(probe "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/native_host_positive.cpp")
            set(title "Galaxy actual game entry preasset regression")
        else()
            set(probe "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/native_host_missing_data.cpp")
            set(title "Galaxy genuine native host missing data regression")
        endif()
        add_executable("${target}" "${probe}" "${host}" $<TARGET_OBJECTS:galaxy_native_host_common>)
        target_compile_features("${target}" PRIVATE cxx_std_20)
        target_compile_definitions("${target}" PRIVATE NEBULA_XBOX360=1 NEBULA_RELEASE=1 NEBULA_VERSION="2.0.1")
        target_compile_options("${target}" PRIVATE -fno-fast-math -ffp-contract=off -fno-lto)
        target_include_directories("${target}" PRIVATE "${native}/include" "${nebula}/runtime/include"
            "${rt}" "${repo}/ports/xbox360")
        if(target STREQUAL "galaxy_native_host_positive_test")
            target_compile_definitions("${target}" PRIVATE GALAXY_NATIVE_HOST_POSITIVE_TEST=1)
        elseif(target STREQUAL "galaxy_native_host_game_entry_test")
            target_compile_definitions("${target}" PRIVATE GALAXY_NATIVE_HOST_POSITIVE_TEST=1 GALAXY_NATIVE_GAME_ENTRY_HOST_TEST=1)
        endif()
        set(archive "${CMAKE_CURRENT_BINARY_DIR}/galaxy_full_game_attach_test.game.isolated.a")
        add_dependencies("${target}" galaxy_full_game_attach_test_isolated_game)
        target_link_libraries("${target}" PRIVATE "-Wl,--whole-archive" "${archive}" "-Wl,--no-whole-archive")
        set_property(TARGET "${target}" APPEND PROPERTY LINK_DEPENDS "${archive}")
        xsdk_add_xex("${target}" NAME "${title}")
    endforeach()
endfunction()
