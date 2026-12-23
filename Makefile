# make         build/gigaam (command line) and build/libtstt.a
# make shared  build/libtstt.dylib or build/libtstt.so for FFI
CC     ?= cc
CFLAGS ?= -O3 -std=c99 -Wall -Wextra -Wno-unused-function -Wno-unused-parameter
ARCH   ?= $(shell uname -m)
LIBS   := -lm -pthread
DEFS   := -DTSTT_GIGAAM -DTSTT_NO_TDT -DTSTT_NO_SERVE
HDRS   := $(wildcard src/*.h src/*.inc)

ifneq (,$(filter $(ARCH),arm64 aarch64))
  DEFS += -DTSTT_DISPATCH_ARM64
  KERNELS := neon dotprod fp16
  FLAGS_neon := -march=armv8-a -DTSTT_NO_DOTPROD -DTSTT_EMIT_ARM64_TABLES
  FLAGS_dotprod := -march=armv8.2-a+dotprod
  FLAGS_fp16 := -march=armv8.2-a+dotprod+fp16
  SRC_neon := src/kernels.c
  SRC_dotprod := src/kernels_arm64_sdot.c
  SRC_fp16 := src/kernels_arm64_fp16.c
else ifeq ($(ARCH),x86_64)
  DEFS += -DTSTT_DISPATCH_X86
  KERNELS := base avx2 vnni
  FLAGS_avx2 := -mavx2 -mfma -DTSTT_EMIT_X86_VNNI_TABLE
  FLAGS_vnni := -mavx2 -mfma -mavxvnni
  SRC_base := src/kernels.c
  SRC_avx2 := src/kernels.c
  SRC_vnni := src/kernels_x86_vnni.c
else
  $(error Supported architectures are arm64 and x86_64)
endif

OBJ := $(patsubst %,build/%.o,model frontend wav dispatch threads) $(patsubst %,build/k_%.o,$(KERNELS))

all: build/gigaam

build:
	mkdir -p $@

build/k_%.o: $(wildcard src/kernels*.c) $(HDRS) | build
	$(CC) $(CFLAGS) -fPIC $(DEFS) $(FLAGS_$*) -DTSTT_KNAME=tstt_kernels_$* -c $(SRC_$*) -o $@

build/%.o: src/%.c $(HDRS) | build
	$(CC) $(CFLAGS) -fPIC $(DEFS) -c $< -o $@

build/libtstt.a: $(OBJ)
	rm -f $@
	$(AR) rcs $@ $^

build/gigaam: cli/main.c build/libtstt.a
	$(CC) $(CFLAGS) $(DEFS) $^ $(LIBS) -o $@

ifeq ($(shell uname -s),Darwin)
SHARED := build/libtstt.dylib
$(SHARED): $(OBJ)
	$(CC) -dynamiclib $^ $(LIBS) -o $@
else
SHARED := build/libtstt.so
$(SHARED): $(OBJ)
	$(CC) -shared $^ $(LIBS) -o $@
endif
shared: $(SHARED)

clean:
	rm -rf build
.PHONY: all shared clean
