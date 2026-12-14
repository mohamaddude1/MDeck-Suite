# MDeck native build scaffolding (phase 5).
#
# Two modes, honestly separated:
#   make host   Host-stub build with the compiler on this box (gcc/clang).
#               Proves the portable C99 logic, visibility, soname and nm
#               gates. Produces NO car artifact.
#   make qnx    REFUSES (Phase 15 D-M6): there is no real QNX
#               payload build yet -- no RHMI C++ plugin, DescFiles,
#               worker executable or HSFZ/lease sources exist, so
#               "qnx" must never emit a success banner over the
#               link-shape stub.  Native payload stays 0/15.
#   make qnx-stub
#               Stub link-shape compile only (plugin_stub.c,
#               pluginAppInfo returns NULL, no framework object).
#               Requires a licensed QNX SDP 6.5 (qcc
#               4.4.2,gcc_ntoarmv7le[_gpp]) and porter-supplied HU
#               framework libs in $(NBTEVO_FRAMEWORKS_DIR), hash-
#               checked in qnx-check.  The result is NOT a payload:
#               do not stage or install it.  Nothing BMW/QNX-
#               proprietary is bundled here; the porter supplies
#               it under licence.
#
# Flags mirror upstream (citations in README.md / ../QNX-PORT.md s2):
#   CalgonDD native/build.sh:21-22,32,46; iDriveDeck native/build.sh
#   :21-22 (adds -include stddef.h -mno-unaligned-access -D_QNX_SOURCE)
#   and its nm -D -u bd_ gate; OwlDrive tools/build.sh:33-38,83,90-93
#   (visibility-hidden, --exclude-libs,ALL, PIC libgcc, export list).
# -mno-unaligned-access is an ARM flag: host gcc/clang on x86 reject it
# (verified phase 5), so host mode omits it and QNX mode keeps it.

HOST_CC  ?= cc
HOST_CFLAGS = -std=c99 -Wall -Wextra -Werror -O2 -fPIC -fvisibility=hidden \
              -Iinclude
OUT = out-host

QNX_HOST ?= /opt/qnx650/host/linux/x86
QNX_TARGET ?= /opt/qnx650/target/qnx6
QNX_CONFIGURATION ?= /etc/qnx
NBTEVO_FRAMEWORKS_DIR ?= ./frameworks
NBTEVO_RUNTIME_DIR ?= ./runtime
QNX_OUT = out-qnx
# MDeck compiles the strobe gates IN (upstream ships MSTROBE_GATES=0,
# CalgonDD native/build.sh:97-99).  Consumed by src/mdeck_workers.c:
# MSTROBE_GATES=0 is a compile-time #error, no ungated build (P17).
MSTROBE_GATES = 1
# qcc lookup: PATH first, then $(QNX_HOST)/usr/bin/qcc -- upstream
# prepends that dir to PATH (CalgonDD/iDriveDeck native/build.sh:12,
# OwlDrive tools/build.sh:19); a porter with QNX_HOST set but PATH
# not exported must not false-refuse (Phase 17 D16-04).  Override
# with QCC=/path/to/qcc.
QCC ?= $(shell command -v qcc 2>/dev/null || \
    { test -x "$(QNX_HOST)/usr/bin/qcc" && \
      echo "$(QNX_HOST)/usr/bin/qcc"; })
QNX_NM ?= $(shell command -v arm-unknown-nto-qnx6.5.0eabi-nm 2>/dev/null || \
    { test -x "$(QNX_HOST)/usr/bin/arm-unknown-nto-qnx6.5.0eabi-nm" && \
      echo "$(QNX_HOST)/usr/bin/arm-unknown-nto-qnx6.5.0eabi-nm"; })

.PHONY: all host test qnx qnx-stub qnx-check clean
all: host

host: $(OUT)/test_native $(OUT)/test_workers $(OUT)/libMDeckCodes.so $(OUT)/mdeckcodes-qnx-stub
	@echo "host-stub build OK (no car artifact; QNX compile unverified)"

$(OUT):
	mkdir -p $(OUT)

$(OUT)/mdeck_logic.o: src/mdeck_logic.c include/mdeck_logic.h | $(OUT)
	$(HOST_CC) $(HOST_CFLAGS) -c $< -o $@

$(OUT)/mdeck_workers.o: src/mdeck_workers.c include/mdeck_workers.h | $(OUT)
	$(HOST_CC) $(HOST_CFLAGS) -DMSTROBE_GATES=$(MSTROBE_GATES) -c $< -o $@

$(OUT)/plugin_stub.o: src/plugin_stub.c include/mdeck_logic.h | $(OUT)
	$(HOST_CC) $(HOST_CFLAGS) -c $< -o $@

# Plugin shape: -shared -fPIC, soname, exclude-libs, visibility-hidden
# (OwlDrive tools/build.sh:37-38,83; CalgonDD native/build.sh:46).
$(OUT)/libMDeckCodes.so: $(OUT)/plugin_stub.o $(OUT)/mdeck_logic.o $(OUT)/mdeck_workers.o
	$(HOST_CC) -shared -fPIC -Wl,--exclude-libs,ALL \
	    -Wl,-soname,libMDeckCodes.so -o $@ $^ -lm
	@$(MAKE) --no-print-directory nm-gate SO=$@

# Worker shape: plain C99 executable (CalgonDD worker() minus MOST:
# MDeck is HSFZ-only; -lsocket exists only on QNX, host links -lm).
$(OUT)/mdeckcodes-qnx-stub: tests/test_native.c $(OUT)/mdeck_logic.o
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -O2 -Iinclude \
	    -DMDECK_HOST_STUB_WORKER -o $@ $^ -lm

$(OUT)/test_native: tests/test_native.c $(OUT)/mdeck_logic.o
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -O2 -Iinclude -o $@ $^ -lm

$(OUT)/test_workers: tests/test_workers.c $(OUT)/mdeck_workers.o
	$(HOST_CC) -std=c99 -Wall -Wextra -Werror -O2 -Iinclude -o $@ $^ -lm

test: host
	./$(OUT)/test_native tests/vectors.txt > $(OUT)/vectors.out
	./$(OUT)/test_workers tests/vectors_workers.txt > $(OUT)/vectors_workers.out
	@echo "native vectors ran: $$(wc -l < $(OUT)/vectors.out) lines, workers $$(wc -l < $(OUT)/vectors_workers.out) lines"

# Phase 9: gcc ASan+UBSan over the workers vectors. clang on this box
# has no sanitizer runtimes (libclang_rt missing); clang parity is
# covered unsanitized by tests/test_phase9_workers.py.
.PHONY: test-asan
test-asan: | $(OUT)
	gcc -std=c99 -Wall -Wextra -Werror -O1 -Iinclude \
	    -fsanitize=address,undefined -fno-sanitize-recover=all \
	    src/mdeck_workers.c tests/test_workers.c -o $(OUT)/test_workers_asan
	./$(OUT)/test_workers_asan tests/vectors_workers.txt > $(OUT)/vectors_workers_asan.out
	cmp $(OUT)/vectors_workers.out $(OUT)/vectors_workers_asan.out 2>/dev/null || \
	    ./$(OUT)/test_workers tests/vectors_workers.txt | cmp - $(OUT)/vectors_workers_asan.out
	@echo "workers ASan/UBSan OK"

# Post-link gates (iDriveDeck nm bd_ pattern -> mdeck_; OwlDrive
# export-list print): no undefined project symbols, sole export is
# pluginAppInfo.
.PHONY: nm-gate
nm-gate:
	@command -v nm >/dev/null 2>&1 || { \
	    echo "REFUSED: nm not found -- sole-export pluginAppInfo" \
	         "gate cannot run, not a silent pass" >&2; exit 1; }
	@if nm -D -u $(SO) | grep -Eq '[[:space:]]U[[:space:]]+(mdeck_|mw_)'; then \
	    echo "$(SO) imports an unlinked mdeck_/mw_ function" >&2; exit 1; fi
	@exports=$$(nm -D --defined-only $(SO) | awk '{print $$NF}' | sort); \
	if [ "$$exports" != "pluginAppInfo" ]; then \
	    echo "$(SO) exports [$$exports], want exactly [pluginAppInfo]" >&2; \
	    exit 1; fi
	@echo "nm gate OK: $(SO) exports=pluginAppInfo, no undefined mdeck_*/mw_*"

# ---- QNX mode: stub link shape only; real payload refuses ----
# Gate provenance (docs/phase16-team3-native.md gate table):
# qcc presence/licence + pair presence + compile/link flags are
# upstream-derived; the bounded-token qcc -V parse, the pair
# sha256 check AT BUILD TIME, and the qnx refusal / qnx-stub
# banner are MDeck-added safety (upstream hashes qualify cars
# at install time; no upstream build script hashes the pair or
# parses qcc -V output).  Pinned W20204I (= V20153I) hashes:
# iDriveDeck source/docs/installer-profiles.json:75-82.
PAIR_HASHES = libAppFramework.A.so:085b7f2a9f96734be51621a70a04c24d01525eb5e9852f45c845a7d2f4ae4c67 libCoreFramework.A.so:56705e56c349d9ae57a7782bd39b795cfc01391ba8ff155046f32fbe8ffad2cb

qnx-check:
	@test -n "$(QCC)" -a -x "$(QCC)" || { \
	    echo "REFUSED: qcc not found -- licensed QNX SDP 6.5 required" \
	         "(PATH and QNX_HOST=$(QNX_HOST)/usr/bin checked);" \
	         "nothing QNX-compiled" >&2; exit 1; }
	@"$(QCC)" -V >/dev/null 2>&1 || { \
	    echo "REFUSED: qcc present but unlicensed (OwlDrive" \
	         "tools/build.sh:132 licence check)" >&2; exit 1; }
	@"$(QCC)" -V 2>&1 | python3 -c "import re,sys; sys.exit(0 if re.search(r'(?<![0-9.])4\.4\.2(?![0-9]|\.[0-9])', sys.stdin.read()) else 1)" || { \
	    echo "REFUSED: qcc present but does not report 4.4.2" \
	         "as a bounded version token (14.4.20 / 4.4.20 /" \
	         "4.4.2.1 are not 4.4.2; SDP 8.0 evaluation is" \
	         "not SDP 6.5); nothing QNX-compiled" >&2; exit 1; }
	@for pair in $(PAIR_HASHES); do \
	    lib=$${pair%:*}; want=$${pair#*:}; \
	    test -f "$(NBTEVO_FRAMEWORKS_DIR)/$$lib" || { \
	        echo "REFUSED: missing private framework" \
	             "$(NBTEVO_FRAMEWORKS_DIR)/$$lib (porter-supplied," \
	             "never bundled)" >&2; exit 1; }; \
	    got=$$(python3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$(NBTEVO_FRAMEWORKS_DIR)/$$lib"); \
	    test "$$got" = "$$want" || { \
	        echo "REFUSED: private framework $$lib sha256" \
	             "$$got != pinned W20204I pair $$want;" \
	             "stop, do not build against an unknown pair" >&2; \
	        exit 1; }; done
	@echo "QNX toolchain 4.4.2 + pinned framework pair present"

qnx: qnx-check
	@echo "REFUSED: no real QNX payload build exists yet (no RHMI" \
	      "C++ plugin, DescFiles, worker executable or HSFZ/lease" \
	      "sources; MDeck-native QNX 0/15).  'make qnx-stub' builds" \
	      "the link-shape stub only -- NOT a payload, do not stage" \
	      "or install it." >&2; exit 1

qnx-stub: qnx-check
	mkdir -p $(QNX_OUT)
	@for pair in libm.so:libm.so.2 libsocket.so:libsocket.so.3 \
	    libstdc++.so:libstdc++.so.6; do \
	    name=$${pair%:*}; versioned=$${pair#*:}; \
	    if test -f "$(NBTEVO_RUNTIME_DIR)/$$versioned"; then \
	        ln -sf "$(NBTEVO_RUNTIME_DIR)/$$versioned" "$(QNX_OUT)/$$name"; \
	    else \
	        echo "NOTE: runtime $$versioned absent in" \
	             "$(NBTEVO_RUNTIME_DIR); stub is not stageable" \
	             "(it never is -- link shape only)"; \
	    fi; done
	# C worker: CalgonDD build.sh:21 + iDriveDeck -mno-unaligned-access.
	QNX_HOST=$(QNX_HOST) QNX_TARGET=$(QNX_TARGET) \
	QNX_CONFIGURATION=$(QNX_CONFIGURATION) \
	$(QCC) -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -include stddef.h \
	    -mno-unaligned-access -Wall -Wextra -Werror \
	    -DMSTROBE_GATES=$(MSTROBE_GATES) -Iinclude -O2 -fPIC \
	    -fvisibility=hidden -c src/mdeck_logic.c \
	    -o $(QNX_OUT)/mdeck_logic.o
	QNX_HOST=$(QNX_HOST) QNX_TARGET=$(QNX_TARGET) \
	QNX_CONFIGURATION=$(QNX_CONFIGURATION) \
	$(QCC) -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -include stddef.h \
	    -mno-unaligned-access -Wall -Wextra -Werror \
	    -DMSTROBE_GATES=$(MSTROBE_GATES) -Iinclude -O2 -fPIC \
	    -fvisibility=hidden -c src/mdeck_workers.c \
	    -o $(QNX_OUT)/mdeck_workers.o
	# Plugin stub stands in for the RHMI C++ plugin until that port
	# exists; it is NOT the upstream ABI (upstream pluginAppInfo
	# is a PluginAppInfo struct object, e.g. CalgonDD
	# native/src/mboost.cpp:783, built -Isdk against bmw_list.h;
	# the stub exports a same-named C function returning NULL).
	# Real plugin line (CalgonDD native/build.sh:22,44-46 +
	# iDriveDeck native/build.sh:22,50-52 + OwlDrive
	# tools/build.sh:37-38,83-85 visibility/exclude-libs):
	#   qcc -V4.4.2,gcc_ntoarmv7le_gpp -lang-c++ -Wc,-std=gnu++98 \
	#     -D_QNX_SOURCE -mno-unaligned-access -Wall -Wextra -Werror \
	#     -Isdk \
	#     -O2 -fno-exceptions -fvisibility=hidden \
	#     -fvisibility-inlines-hidden -fPIC -shared <plugin>.cpp \
	#     $(QNX_OUT)/mdeck_logic.o \
	#     $(NBTEVO_FRAMEWORKS_DIR)/libAppFramework.A.so \
	#     $(NBTEVO_FRAMEWORKS_DIR)/libCoreFramework.A.so \
	#     -L$(QNX_OUT) -lm -lsocket -Wl,--exclude-libs,ALL \
	#     -Wl,--allow-shlib-undefined -Wl,-soname,libMDeck<Name>.so
	QNX_HOST=$(QNX_HOST) QNX_TARGET=$(QNX_TARGET) \
	QNX_CONFIGURATION=$(QNX_CONFIGURATION) \
	$(QCC) -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -include stddef.h \
	    -mno-unaligned-access -Wall -Wextra -Werror -Iinclude -O2 \
	    -fPIC -fvisibility=hidden -shared src/plugin_stub.c \
	    $(QNX_OUT)/mdeck_logic.o $(QNX_OUT)/mdeck_workers.o \
	    "$(NBTEVO_FRAMEWORKS_DIR)/libAppFramework.A.so" \
	    "$(NBTEVO_FRAMEWORKS_DIR)/libCoreFramework.A.so" \
	    -L$(QNX_OUT) -lm -lsocket -Wl,--exclude-libs,ALL \
	    -Wl,--allow-shlib-undefined -Wl,-soname,libMDeckCodes.so \
	    -o $(QNX_OUT)/libMDeckCodes.so
	@test -n "$(QNX_NM)" -a -x "$(QNX_NM)" || { \
	    echo "REFUSED: arm-unknown-nto-qnx6.5.0eabi-nm not found" \
	         "(PATH and QNX_HOST=$(QNX_HOST)/usr/bin checked) --" \
	         "sole-export gate cannot run, stub not verified" >&2; \
	    exit 1; }
	@if "$(QNX_NM)" -D -u $(QNX_OUT)/libMDeckCodes.so \
	    | grep -Eq '[[:space:]]U[[:space:]]+(mdeck_|mw_)'; then \
	    echo "libMDeckCodes.so imports an unlinked mdeck_/mw_ function" >&2; \
	    exit 1; fi
	@exports=$$("$(QNX_NM)" -D --defined-only \
	    $(QNX_OUT)/libMDeckCodes.so | awk '{print $$NF}' | sort); \
	if [ "$$exports" != "pluginAppInfo" ]; then \
	    echo "libMDeckCodes.so exports [$$exports], want exactly [pluginAppInfo]" >&2; \
	    exit 1; fi
	@echo "QNX STUB link-shape only: plugin_stub.c, NOT a payload," \
	      "do not stage or install; MDeck-native QNX remains 0/15," \
	      "parked-car gate still required before any install"

clean:
	rm -rf $(OUT) $(QNX_OUT)
