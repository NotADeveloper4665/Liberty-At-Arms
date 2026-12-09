set(LIBERTY_XENON_RECOMP "" CACHE FILEPATH "Host XenonRecomp executable, built with Clang")
set(LIBERTY_XENON_SOURCE "" CACHE PATH "Pinned XenonRecomp source with its submodules")
option(LIBERTY_PPC_SMOKE_STATIC_ANDROID "Link the fixture statically for QEMU user-mode" OFF)
set(upstream_context "${LIBERTY_XENON_SOURCE}/XenonUtils/ppc_context.h")
set(simde_include "${LIBERTY_XENON_SOURCE}/thirdparty/simde")
if(NOT EXISTS "${LIBERTY_XENON_RECOMP}" OR NOT EXISTS "${upstream_context}" OR
   NOT EXISTS "${simde_include}/x86/avx.h")
  message(FATAL_ERROR "Set LIBERTY_XENON_RECOMP and LIBERTY_XENON_SOURCE; see docs/gta4/ppc-smoke.md")
endif()
if(NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  message(FATAL_ERROR "The pinned XenonRecomp context uses Clang; see docs/gta4/ppc-smoke.md")
endif()
find_package(Python3 3.10 REQUIRED COMPONENTS Interpreter)
set(fixture_dir "${CMAKE_CURRENT_BINARY_DIR}/fixture")
set(generated "${fixture_dir}/generated")
set(generated_sources "${generated}/ppc_recomp.0.cpp" "${generated}/ppc_func_mapping.cpp")
add_custom_command(
  OUTPUT ${generated_sources}
         "${generated}/ppc_recomp_shared.h" "${generated}/ppc_context.h" "${generated}/ppc_config.h"
  COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/generate.py"
          "${LIBERTY_XENON_RECOMP}" "${upstream_context}" "${fixture_dir}"
  DEPENDS generate.py make_fixture.py fixture.toml fixture_context.hpp
          "${LIBERTY_XENON_RECOMP}" "${upstream_context}"
  VERBATIM
)
add_executable(liberty_ppc_smoke runner.cpp ${generated_sources})
target_include_directories(liberty_ppc_smoke PRIVATE "${generated}" "${CMAKE_CURRENT_SOURCE_DIR}")
target_include_directories(liberty_ppc_smoke SYSTEM PRIVATE "${simde_include}")
target_link_libraries(liberty_ppc_smoke PRIVATE liberty_runtime)
if(ANDROID AND LIBERTY_PPC_SMOKE_STATIC_ANDROID)
  target_link_options(liberty_ppc_smoke PRIVATE -static)
endif()
if(NOT CMAKE_CROSSCOMPILING OR CMAKE_CROSSCOMPILING_EMULATOR)
  add_test(NAME liberty_translated_ppc_smoke COMMAND liberty_ppc_smoke)
endif()
