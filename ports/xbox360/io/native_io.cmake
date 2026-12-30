# Il chiamante deve avere gia' staged le firme/lifetime audio Nebula.
# Qui non si ricompilano i sorgenti condivisi di Nebula.
function(galaxy_add_xsdk_io target nebula_root)
  if(NOT TARGET SDL3::SDL3-static)
    message(FATAL_ERROR "Galaxy XSDK IO richiede SDL-xenon statico")
  endif()
  add_library(${target} STATIC
      "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/xam_provider.cpp"
      "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/xam_host_bridge.cpp"
      "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/audio_device_xsdk.cpp")
  target_compile_features(${target} PUBLIC cxx_std_20)
  target_compile_definitions(${target} PUBLIC NEBULA_XBOX360=1)
  target_include_directories(${target} PUBLIC
      "${nebula_root}/runtime/include" "${nebula_root}/native/include"
      "${CMAKE_CURRENT_FUNCTION_LIST_DIR}")
  target_link_libraries(${target} PUBLIC SDL3::SDL3-static)
endfunction()
