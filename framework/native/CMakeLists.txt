# MDeck native scaffolding, CMake mirror of the Makefile (phase 5).
# Host-stub by default; -DMDECK_QNX=ON switches the compiler/flags to
# the upstream QNX shape and refuses without qcc + framework inputs.
# No BMW/QNX proprietary library is bundled or downloaded here.
cmake_minimum_required(VERSION 3.16)
project(mdeck_native C)

option(MDECK_QNX "Build with licensed QNX SDP 6.5 qcc (porter host)" OFF)

if(MDECK_QNX)
  find_program(QCC qcc)
  if(NOT QCC)
    message(FATAL_ERROR
      "REFUSED: qcc not found -- licensed QNX SDP 6.5 required; "
      "nothing QNX-compiled")
  endif()
  set(NBTEVO_FRAMEWORKS_DIR "./frameworks" CACHE PATH
      "Porter-supplied HU framework link inputs (never bundled)")
  foreach(lib libAppFramework.A.so libCoreFramework.A.so)
    if(NOT EXISTS "${NBTEVO_FRAMEWORKS_DIR}/${lib}")
      message(FATAL_ERROR
        "REFUSED: missing private framework ${NBTEVO_FRAMEWORKS_DIR}/${lib}")
    endif()
  endforeach()
  set(CMAKE_C_COMPILER "${QCC}")
  # CalgonDD native/build.sh:21 + iDriveDeck -mno-unaligned-access.
  add_compile_options(-V4.4.2,gcc_ntoarmv7le -Wc,-std=c99
                      -include stddef.h -mno-unaligned-access)
  add_compile_definitions(MSTROBE_GATES=1)
else()
  add_compile_options(-std=c99)
endif()

add_compile_options(-Wall -Wextra -Werror -O2 -fPIC -fvisibility=hidden)
include_directories(include)

add_library(mdeck_logic STATIC src/mdeck_logic.c)
add_library(mdeck_workers STATIC src/mdeck_workers.c)

add_library(MDeckCodes SHARED src/plugin_stub.c)
target_link_libraries(MDeckCodes PRIVATE mdeck_logic mdeck_workers m)
set_target_properties(MDeckCodes PROPERTIES
  OUTPUT_NAME MDeckCodes
  BUILD_RPATH_USE_ORIGIN TRUE)
target_link_options(MDeckCodes PRIVATE
  -Wl,--exclude-libs,ALL -Wl,-soname,libMDeckCodes.so)
if(MDECK_QNX)
  target_link_options(MDeckCodes PRIVATE -Wl,--allow-shlib-undefined)
  target_link_libraries(MDeckCodes PRIVATE
    "${NBTEVO_FRAMEWORKS_DIR}/libAppFramework.A.so"
    "${NBTEVO_FRAMEWORKS_DIR}/libCoreFramework.A.so" socket)
endif()

add_executable(test_native tests/test_native.c)
target_link_libraries(test_native PRIVATE mdeck_logic m)

add_executable(test_workers tests/test_workers.c)
target_link_libraries(test_workers PRIVATE mdeck_workers)

enable_testing()
add_test(NAME native-vectors
  COMMAND test_native ${CMAKE_CURRENT_SOURCE_DIR}/tests/vectors.txt)
add_test(NAME workers-vectors
  COMMAND test_workers ${CMAKE_CURRENT_SOURCE_DIR}/tests/vectors_workers.txt)
