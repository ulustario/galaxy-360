# Link statico del solo archive gioco. Mai passare l'archive raw al linker host.
include_guard(GLOBAL)
function(galaxy_link_isolated_game target raw)
    cmake_parse_arguments(ISO "FULL_CRT;WHOLE_ARCHIVE" "" "" ${ARGN})
    if(ISO_UNPARSED_ARGUMENTS)
        message(FATAL_ERROR "Argomenti isolamento non riconosciuti")
    endif()
    if(NOT TARGET "${target}")
        message(FATAL_ERROR "Target finale Galaxy inesistente")
    endif()
    if(NOT XSDK OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4)
        message(FATAL_ERROR "Isolamento titolo: serve toolchain xsdk PPC32")
    endif()
    if(TARGET "${raw}")
        get_target_property(kind "${raw}" TYPE)
        if(NOT kind STREQUAL "STATIC_LIBRARY")
            message(FATAL_ERROR "Il gioco deve essere un unico archive statico")
        endif()
        set(input "$<TARGET_FILE:${raw}>")
        set(dep "${raw}")
    else()
        # Non accettiamo elenchi di .o/.a: tutti i riferimenti del gioco
        # devono essere rinominati assieme alle nove definizioni.
        if(NOT "${raw}" MATCHES "\\.a$" OR "${raw}" MATCHES ";" OR NOT IS_ABSOLUTE "${raw}")
            message(FATAL_ERROR "Specificare un unico archive gioco .a assoluto")
        endif()
        set(input "${raw}")
        set(dep "${raw}")
    endif()
    set(script "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../../scripts/isolate_game_allocator.py")
    foreach(tool nm objcopy ranlib)
        if(NOT EXISTS "${XSDK_TOOLCHAIN}/bin/powerpc-xsdk-elf-${tool}")
            message(FATAL_ERROR "Tool xsdk mancante: ${tool}")
        endif()
    endforeach()
    if(NOT EXISTS "${script}")
        message(FATAL_ERROR "Script isolamento gioco mancante: ${script}")
    endif()
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    if(ISO_FULL_CRT)
        set(crt_script "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../../scripts/isolate_game_crt.py")
        if(NOT EXISTS "${crt_script}")
            message(FATAL_ERROR "Script isolamento CRT gioco mancante")
        endif()
        set(crt_out "${CMAKE_CURRENT_BINARY_DIR}/${target}.game.crt.a")
        add_custom_command(OUTPUT "${crt_out}"
            COMMAND "${Python3_EXECUTABLE}" "${crt_script}" "${input}" "${crt_out}"
                --nm "${XSDK_TOOLCHAIN}/bin/powerpc-xsdk-elf-nm"
                --objcopy "${XSDK_TOOLCHAIN}/bin/powerpc-xsdk-elf-objcopy"
                --ranlib "${XSDK_TOOLCHAIN}/bin/powerpc-xsdk-elf-ranlib"
            DEPENDS "${dep}" "${crt_script}" "${script}" VERBATIM)
        set(input "${crt_out}")
        set(dep "${crt_out}")
    endif()
    set(out "${CMAKE_CURRENT_BINARY_DIR}/${target}.game.isolated.a")
    add_custom_command(OUTPUT "${out}"
        COMMAND "${Python3_EXECUTABLE}" "${script}" "${input}" "${out}"
            --nm "${XSDK_TOOLCHAIN}/bin/powerpc-xsdk-elf-nm"
            --objcopy "${XSDK_TOOLCHAIN}/bin/powerpc-xsdk-elf-objcopy"
            --ranlib "${XSDK_TOOLCHAIN}/bin/powerpc-xsdk-elf-ranlib"
        DEPENDS "${dep}" "${script}" VERBATIM)
    add_custom_target("${target}_isolated_game" DEPENDS "${out}")
    add_dependencies("${target}" "${target}_isolated_game")
    if(ISO_WHOLE_ARCHIVE)
        # Gate link di tutti i membri originali per scoprire ogni dipendenza.
        target_link_libraries("${target}" PRIVATE "-Wl,--whole-archive" "${out}" "-Wl,--no-whole-archive")
    else()
        target_link_libraries("${target}" PRIVATE "${out}")
    endif()
    set_property(TARGET "${target}" APPEND PROPERTY LINK_DEPENDS "${out}")
endfunction()
