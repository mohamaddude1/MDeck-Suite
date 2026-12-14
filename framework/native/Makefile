# MDeck native build scaffolding (phase 5).
#
# Two modes, honestly separated:
#   make host   Host-stub build with the compiler on this box (gcc/clang).
#               Proves the portable C99 logic, visibility, soname and nm
#               gates. Produces NO car artifact.
#   make qnx    Real QNX build. Requires a licensed QNX SDP 6.5 (qcc
#               4.4.2,gcc_ntoarmv7le[_gpp]) and porter-supplied HU
#               framework libs in $(NBTEVO_FRAMEWORKS_DIR). Refuses
#               cleanly when either is absent -- that refusal is the
#               correct result on this box. Nothing BMW/QNX-proprietary
#               is bundled here; the porter supplies it under licence.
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
# MDeck compiles the strobe gates IN (upstream ships MSTROBE_GATES=0).
MSTROBE_GATES = 1

.PHONY: all host test qnx qnx-check clean
all: host

host: $(OUT)/test_native $(OUT)/test_workers $(OUT)/libMDeckCodes.so $(OUT)/mdeckcodes-qnx-stub
	@echo "host-stub build OK (no car artifact; QNX compile unverified)"

$(OUT):
	mkdir -p $(OUT)

$(OUT)/mdeck_logic.o: src/mdeck_logic.c include/mdeck_logic.h | $(OUT)
	$(HOST_CC) $(HOST_CFLAGS) -c $< -o $@

$(OUT)/mdeck_workers.o: src/mdeck_workers.c include/mdeck_workers.h | $(OUT)
	$(HOST_CC) $(HOST_CFLAGS) -c $< -o $@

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
	@if nm -D -u $(SO) | grep -Eq '[[:space:]]U[[:space:]]+mdeck_'; then \
	    echo "$(SO) imports an unlinked mdeck_ function" >&2; exit 1; fi
	@exports=$$(nm -D --defined-only $(SO) | awk '{print $$NF}' | sort); \
	if [ "$$exports" != "pluginAppInfo" ]; then \
	    echo "$(SO) exports [$$exports], want exactly [pluginAppInfo]" >&2; \
	    exit 1; fi
	@echo "nm gate OK: $(SO) exports=pluginAppInfo, no undefined mdeck_*"

# ---- QNX mode: turnkey on an SDP host, refusal here ----
qnx-check:
	@command -v qcc >/dev/null 2>&1 || { \
	    echo "REFUSED: qcc not found -- licensed QNX SDP 6.5 required" \
	         "(QNX_HOST=$(QNX_HOST)); nothing QNX-compiled" >&2; exit 1; }
	@qcc -V >/dev/null 2>&1 || { \
	    echo "REFUSED: qcc present but unlicensed (OwlDrive" \
	         "tools/build.sh:132 licence check)" >&2; exit 1; }
	@for lib in libAppFramework.A.so libCoreFramework.A.so; do \
	    test -f "$(NBTEVO_FRAMEWORKS_DIR)/$$lib" || { \
	        echo "REFUSED: missing private framework" \
	             "$(NBTEVO_FRAMEWORKS_DIR)/$$lib (porter-supplied," \
	             "never bundled)" >&2; exit 1; }; done
	@echo "QNX toolchain + framework inputs present"

qnx: qnx-check
	mkdir -p $(QNX_OUT)
	@for pair in libm.so:libm.so.2 libsocket.so:libsocket.so.3 \
	    libstdc++.so:libstdc++.so.6; do \
	    name=$${pair%:*}; versioned=$${pair#*:}; \
	    if test -f "$(NBTEVO_RUNTIME_DIR)/$$versioned"; then \
	        ln -sf "$(NBTEVO_RUNTIME_DIR)/$$versioned" "$(QNX_OUT)/$$name"; \
	    fi; done
	# C worker: CalgonDD build.sh:21 + iDriveDeck -mno-unaligned-access.
	QNX_HOST=$(QNX_HOST) QNX_TARGET=$(QNX_TARGET) \
	QNX_CONFIGURATION=$(QNX_CONFIGURATION) \
	qcc -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -include stddef.h \
	    -mno-unaligned-access -Wall -Wextra -Werror \
	    -DMSTROBE_GATES=$(MSTROBE_GATES) -Iinclude -O2 -fPIC \
	    -fvisibility=hidden -c src/mdeck_logic.c \
	    -o $(QNX_OUT)/mdeck_logic.o
	QNX_HOST=$(QNX_HOST) QNX_TARGET=$(QNX_TARGET) \
	QNX_CONFIGURATION=$(QNX_CONFIGURATION) \
	qcc -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -include stddef.h \
	    -mno-unaligned-access -Wall -Wextra -Werror \
	    -DMSTROBE_GATES=$(MSTROBE_GATES) -Iinclude -O2 -fPIC \
	    -fvisibility=hidden -c src/mdeck_workers.c \
	    -o $(QNX_OUT)/mdeck_workers.o
	# Plugin stub stands in for the RHMI C++ plugin until that port
	# exists; real plugin line (CalgonDD build.sh:22,46 + iDriveDeck
	# -D_QNX_SOURCE + OwlDrive visibility/exclude-libs):
	#   qcc -V4.4.2,gcc_ntoarmv7le_gpp -lang-c++ -Wc,-std=gnu++98 \
	#     -D_QNX_SOURCE -mno-unaligned-access -Wall -Wextra -Werror \
	#     -O2 -fno-exceptions -fvisibility=hidden \
	#     -fvisibility-inlines-hidden -fPIC -shared <plugin>.cpp \
	#     $(QNX_OUT)/mdeck_logic.o \
	#     $(NBTEVO_FRAMEWORKS_DIR)/libAppFramework.A.so \
	#     $(NBTEVO_FRAMEWORKS_DIR)/libCoreFramework.A.so \
	#     -L$(QNX_OUT) -lm -lsocket -Wl,--exclude-libs,ALL \
	#     -Wl,--allow-shlib-undefined -Wl,-soname,libMDeck<Name>.so
	QNX_HOST=$(QNX_HOST) QNX_TARGET=$(QNX_TARGET) \
	QNX_CONFIGURATION=$(QNX_CONFIGURATION) \
	qcc -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -include stddef.h \
	    -mno-unaligned-access -Wall -Wextra -Werror -Iinclude -O2 \
	    -fPIC -fvisibility=hidden -shared src/plugin_stub.c \
	    $(QNX_OUT)/mdeck_logic.o $(QNX_OUT)/mdeck_workers.o \
	    "$(NBTEVO_FRAMEWORKS_DIR)/libAppFramework.A.so" \
	    "$(NBTEVO_FRAMEWORKS_DIR)/libCoreFramework.A.so" \
	    -L$(QNX_OUT) -lm -lsocket -Wl,--exclude-libs,ALL \
	    -Wl,--allow-shlib-undefined -Wl,-soname,libMDeckCodes.so \
	    -o $(QNX_OUT)/libMDeckCodes.so
	@if arm-unknown-nto-qnx6.5.0eabi-nm -D -u $(QNX_OUT)/libMDeckCodes.so \
	    | grep -Eq '[[:space:]]U[[:space:]]+mdeck_'; then \
	    echo "libMDeckCodes.so imports an unlinked mdeck_ function" >&2; \
	    exit 1; fi
	@echo "QNX build OK (still needs parked-car gate before any install)"

clean:
	rm -rf $(OUT) $(QNX_OUT)
