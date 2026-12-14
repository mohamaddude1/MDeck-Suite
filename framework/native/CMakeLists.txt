# MDeck native scaffolding, CMake mirror of the Makefile.
#
# Three modes, honestly separated exactly like the Makefile
# (Phase 15 D-M6 / Phase 16 R-M1 -- this file used to build the
# link-shape stub under MDECK_QNX=ON on qcc presence alone):
#   (default)            Host-stub build. Proves portable C99
#                        logic/visibility/soname/nm gates.
#                        Produces NO car artifact.
#   -DMDECK_QNX=ON       REFUSES, parity with `make qnx`: no
#                        real QNX payload build exists yet (no
#                        RHMI C++ plugin, DescFiles, worker
#                        executable or HSFZ/lease sources), so
#                        it must never emit a success banner
#                        over the link-shape stub. The qnx-check
#                        gates run first, as in the Makefile.
#   -DMDECK_QNX_STUB=ON  Stub link-shape compile only
#                        (plugin_stub.c, pluginAppInfo returns
#                        NULL), parity with `make qnx-stub`.
#                        Requires licensed QNX SDP 6.5 qcc
#                        reporting bounded-token 4.4.2 and the
#                        porter-supplied HU framework pair,
#                        sha256-checked against the pinned
#                        W20204I pair below. The result is NOT
#                        a payload: do not stage or install it.
#                        MDeck-native QNX remains 0/15.
# Gate provenance: docs/phase16-team3-native.md gate table.
# The option split, banner, bounded-token qcc -V parse and
# build-time pair sha256 are MDeck-added safety, never
# upstream behaviour; upstream basis is cited per gate there.
# Toggling modes needs a fresh build directory (the C compiler
# is chosen before project(), as CMake requires).
# No BMW/QNX proprietary library is bundled or downloaded here;
# the porter supplies the pair under licence, link input only.
cmake_minimum_required(VERSION 3.16)

option(MDECK_QNX
  "Real QNX payload build (REFUSES: none exists yet, 0/15)" OFF)
option(MDECK_QNX_STUB
  "QNX stub link-shape compile only, NOT a payload (porter host)"
  OFF)
set(MDECK_QCC "" CACHE FILEPATH
  "Explicit qcc path (default: qcc on PATH)")
set(NBTEVO_FRAMEWORKS_DIR "" CACHE PATH
  "Porter-supplied HU framework link inputs (never bundled); \
default $ENV{NBTEVO_FRAMEWORKS_DIR} then <source>/frameworks, \
relative paths resolve against the source dir")
set(NBTEVO_RUNTIME_DIR "" CACHE PATH
  "Porter runtime sonames dir; default \
$ENV{NBTEVO_RUNTIME_DIR} then <source>/runtime")
# Phase 17 D16-04: honour the upstream environment names
# (CalgonDD/iDriveDeck native/build.sh:7-8) when no -D is
# given; -D still wins.  MDeck-added CMake plumbing, the
# env names/defaults are upstream.
if(NOT NBTEVO_FRAMEWORKS_DIR AND DEFINED ENV{NBTEVO_FRAMEWORKS_DIR})
  set(NBTEVO_FRAMEWORKS_DIR "$ENV{NBTEVO_FRAMEWORKS_DIR}")
endif()
if(NOT NBTEVO_RUNTIME_DIR AND DEFINED ENV{NBTEVO_RUNTIME_DIR})
  set(NBTEVO_RUNTIME_DIR "$ENV{NBTEVO_RUNTIME_DIR}")
endif()
if(NOT DEFINED ENV{QNX_HOST})
  set(_mdeck_qnx_host "/opt/qnx650/host/linux/x86")
else()
  set(_mdeck_qnx_host "$ENV{QNX_HOST}")
endif()

# Pinned W20204I (= V20153I) framework pair hashes, same pins
# as Makefile PAIR_HASHES / porter_readiness.EXPECTED_PAIR.
# Presence is not enough.
set(MDECK_PAIR_HASH_libAppFramework.A.so
  "085b7f2a9f96734be51621a70a04c24d01525eb5e9852f45c845a7d2f4ae4c67")
set(MDECK_PAIR_HASH_libCoreFramework.A.so
  "56705e56c349d9ae57a7782bd39b795cfc01391ba8ff155046f32fbe8ffad2cb")
# Bounded 4.4.2 token (Phase 16 R-L1): CMake regex has no
# lookahead/behind, so the flanking characters are consumed.
# 14.4.20 / 4.4.20 / 4.4.2.1 / 1.4.4.2 do not match;
# "gcc_ntoarmv7le 4.4.2" and "4.4.2,gcc_ntoarmv7le" do. Same
# rule as porter_readiness.QCC_442_RE and Makefile qnx-check.
set(MDECK_QCC_442_REGEX
  "(^|[^0-9.])4\\.4\\.2($|[^0-9.]|\\.[^0-9]|\\.$)")
set(MDECK_STUB_BANNER
  "QNX STUB link-shape only: plugin_stub.c, NOT a payload, \
do not stage or install; MDeck-native QNX remains 0/15, \
parked-car gate still required before any install")

if(MDECK_QNX OR MDECK_QNX_STUB)
  if(MDECK_QNX_STUB AND NOT MDECK_QNX)
    # Banner before the gates, so even a refused stub configure
    # cannot be mistaken for a payload build; repeated as a
    # post-build echo if the stub ever links.
    message(WARNING "${MDECK_STUB_BANNER}")
  endif()
  # ---- qnx-check mirror, same order/refusals as Makefile ----
  if(MDECK_QCC)
    set(_qcc "${MDECK_QCC}")
    if(NOT EXISTS "${_qcc}")
      message(FATAL_ERROR
        "REFUSED: qcc not found at MDECK_QCC=${_qcc} -- "
        "licensed QNX SDP 6.5 required; nothing QNX-compiled")
    endif()
  else()
    # Upstream prepends $QNX_HOST/usr/bin to PATH
    # (build.sh:12 / OwlDrive tools/build.sh:19).
    find_program(_qcc qcc HINTS "${_mdeck_qnx_host}/usr/bin")
    if(NOT _qcc)
      message(FATAL_ERROR
        "REFUSED: qcc not found -- licensed QNX SDP 6.5 "
        "required; nothing QNX-compiled")
    endif()
  endif()
  execute_process(COMMAND "${_qcc}" -V
    OUTPUT_VARIABLE _qcc_out ERROR_VARIABLE _qcc_err
    RESULT_VARIABLE _qcc_rc)
  if(NOT _qcc_rc EQUAL 0)
    message(FATAL_ERROR
      "REFUSED: qcc present but unlicensed (qcc -V exited "
      "${_qcc_rc}; OwlDrive tools/build.sh:132 licence check); "
      "nothing QNX-compiled")
  endif()
  string(REGEX MATCH "${MDECK_QCC_442_REGEX}" _qcc_ver
    "${_qcc_out}${_qcc_err}")
  if("${_qcc_ver}" STREQUAL "")
    message(FATAL_ERROR
      "REFUSED: qcc present but does not report 4.4.2 as a "
      "bounded version token (14.4.20 / 4.4.20 / 4.4.2.1 are "
      "not 4.4.2; SDP 8.0 evaluation is not SDP 6.5); "
      "nothing QNX-compiled")
  endif()
  if(NBTEVO_FRAMEWORKS_DIR)
    get_filename_component(_fw_dir "${NBTEVO_FRAMEWORKS_DIR}"
      ABSOLUTE BASE_DIR "${CMAKE_CURRENT_SOURCE_DIR}")
  else()
    set(_fw_dir "${CMAKE_CURRENT_SOURCE_DIR}/frameworks")
  endif()
  foreach(_lib libAppFramework.A.so libCoreFramework.A.so)
    if(NOT EXISTS "${_fw_dir}/${_lib}"
        OR IS_DIRECTORY "${_fw_dir}/${_lib}")
      message(FATAL_ERROR
        "REFUSED: missing private framework "
        "${_fw_dir}/${_lib} (porter-supplied, never bundled)")
    endif()
    file(SHA256 "${_fw_dir}/${_lib}" _got)
    string(TOLOWER "${_got}" _got)
    if(NOT _got STREQUAL "${MDECK_PAIR_HASH_${_lib}}")
      message(FATAL_ERROR
        "REFUSED: private framework ${_lib} sha256 ${_got} "
        "!= pinned W20204I pair ${MDECK_PAIR_HASH_${_lib}}; "
        "stop, do not build against an unknown pair")
    endif()
  endforeach()
  message(STATUS
    "QNX toolchain 4.4.2 + pinned framework pair present")
  if(MDECK_QNX)
    message(FATAL_ERROR
      "REFUSED: no real QNX payload build exists yet (no RHMI "
      "C++ plugin, DescFiles, worker executable or HSFZ/lease "
      "sources; MDeck-native QNX 0/15). "
      "'-DMDECK_QNX_STUB=ON' alone builds the link-shape stub "
      "only -- NOT a payload, do not stage or install it.")
  endif()
  # Runtime soname note, parity with Makefile qnx-stub: absent
  # sonames mean not stageable (it never is -- link shape only).
  if(NBTEVO_RUNTIME_DIR)
    get_filename_component(_rt_dir "${NBTEVO_RUNTIME_DIR}"
      ABSOLUTE BASE_DIR "${CMAKE_CURRENT_SOURCE_DIR}")
  else()
    set(_rt_dir "${CMAKE_CURRENT_SOURCE_DIR}/runtime")
  endif()
  foreach(_soname libm.so.2 libsocket.so.3 libstdc++.so.6)
    if(NOT EXISTS "${_rt_dir}/${_soname}")
      message(STATUS
        "NOTE: runtime ${_soname} absent in ${_rt_dir}; stub "
        "is not stageable (it never is -- link shape only)")
    endif()
  endforeach()
  set(CMAKE_C_COMPILER "${_qcc}")
endif()

project(mdeck_native C)

if(MDECK_QNX_STUB)
  # CalgonDD native/build.sh:21 + iDriveDeck -mno-unaligned-access.
  add_compile_options(-V4.4.2,gcc_ntoarmv7le -Wc,-std=c99
                      -include stddef.h -mno-unaligned-access)
else()
  add_compile_options(-std=c99)
endif()
# Gates compiled in on every surface; =0 is a compile #error
# in src/mdeck_workers.c (Phase 17 D16-04 consumer).
add_compile_definitions(MSTROBE_GATES=1)

add_compile_options(-Wall -Wextra -Werror -O2 -fPIC -fvisibility=hidden)
include_directories(include)

add_library(mdeck_logic STATIC src/mdeck_logic.c)
add_library(mdeck_workers STATIC src/mdeck_workers.c)

add_library(MDeckCodes SHARED src/plugin_stub.c)
target_link_libraries(MDeckCodes PRIVATE mdeck_logic mdeck_workers m)
set_target_properties(MDeckCodes PROPERTIES
  OUTPUT_NAME MDeckCodes
  BUILD_RPATH_USE_ORIGIN TRUE
  # Phase 17 D16-04: never embed the porter frameworks dir
  # as rpath (Makefile passes full pair paths, no rpath).
  SKIP_BUILD_RPATH TRUE
  BUILD_WITH_INSTALL_RPATH FALSE)
target_link_options(MDeckCodes PRIVATE
  -Wl,--exclude-libs,ALL -Wl,-soname,libMDeckCodes.so)
if(MDECK_QNX_STUB)
  target_link_options(MDeckCodes PRIVATE -Wl,--allow-shlib-undefined)
  target_link_libraries(MDeckCodes PRIVATE
    "${_fw_dir}/libAppFramework.A.so"
    "${_fw_dir}/libCoreFramework.A.so" socket)
endif()

# Post-link nm gate, parity with Makefile nm-gate / qnx-stub:
# no undefined mdeck_/mw_ symbols, sole export pluginAppInfo.
# Host mode uses nm, stub mode the QNX arm nm (Makefile name);
# a missing nm is a loud WARNING, never a silent pass.
if(MDECK_QNX_STUB)
  find_program(MDECK_NM arm-unknown-nto-qnx6.5.0eabi-nm
    HINTS "${_mdeck_qnx_host}/usr/bin")
else()
  find_program(MDECK_NM nm)
endif()
if(MDECK_NM)
  add_custom_command(TARGET MDeckCodes POST_BUILD
    COMMAND "${CMAKE_COMMAND}"
      "-DNM=${MDECK_NM}" "-DSO=$<TARGET_FILE:MDeckCodes>"
      -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/nm_gate.cmake"
    VERBATIM)
else()
  message(WARNING
    "nm gate SKIPPED: no nm found for this mode; sole-export "
    "pluginAppInfo / undefined mdeck_*/mw_* NOT verified")
endif()
if(MDECK_QNX_STUB)
  add_custom_command(TARGET MDeckCodes POST_BUILD
    COMMAND "${CMAKE_COMMAND}" -E echo "${MDECK_STUB_BANNER}"
    VERBATIM)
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
