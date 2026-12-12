export WATCOM := $(CURDIR)/.tools/watcom
export PATH := $(WATCOM)/binl64:$(PATH)
export INCLUDE := $(WATCOM)/h

WCC := wcc
WCL := wcl
WLINK := wlink

WCLFLAGS := -zq -bt=dos -ms -0 -os -wx -we
SYS_CFLAGS := -zq -bt=dos -ms -0 -os -wx -we -zu -s -zl

TARGET_EXE := XFERHELP.EXE
TARGET_SYS := XFERHELP.SYS

.PHONY: all setup test test-unicorn clean

all: $(TARGET_EXE) $(TARGET_SYS)

setup:
	chmod +x scripts/setup_watcom.sh
	./scripts/setup_watcom.sh

test: all
	python3 tests/test_binaries.py

PC98_CLEAN_BIOS ?= ../pc98-clean-bios

test-unicorn: all
	PC98_CLEAN_BIOS=$(PC98_CLEAN_BIOS) $(PC98_CLEAN_BIOS)/.venv/bin/python tests/test_unicorn_bios.py

$(TARGET_EXE): xfer_tsr.c
	$(WCL) $(WCLFLAGS) -fe=$@ $<

$(TARGET_SYS): xfer_sys.c
	$(WCC) $(SYS_CFLAGS) -fo=xfer_sys.obj $<
	$(WLINK) op quiet disable 1014,1023 format raw bin \
		file xfer_sys.obj name $@

clean:
	rm -f $(TARGET_EXE) $(TARGET_SYS) *.o *.obj *.err *.map
