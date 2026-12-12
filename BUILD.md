# Building XFERHELPER

## Prerequisites

- Linux x86_64 host (tested on Ubuntu/Debian)
- `make`, `bash`, `curl`, `tar`, `xz-utils`
- `python3` (for running `make test`)

## Toolchain Setup

`XFERHELPER` is built with **Open Watcom V2** (`wcc`, `wcl`, `wlink`). Run `make setup` once to download and extract the Open Watcom V2 snapshot into `.tools/watcom/`:

```sh
make setup
```

## Build Targets

```sh
make         # Build XFERHELP.EXE and XFERHELP.SYS
make test    # Build and run binary verification tests
make clean   # Remove build artifacts
```

## Compiler & Linker Flags

- `XFERHELP.EXE`: `wcl -zq -bt=dos -ms -0 -os -wx -we -fe=XFERHELP.EXE xfer_tsr.c`
- `XFERHELP.SYS`:
  - `wcc -zq -bt=dos -ms -0 -os -wx -we -zu -s -zl -fo=xfer_sys.obj xfer_sys.c`
  - `wlink op quiet disable 1014,1023 format raw bin file xfer_sys.obj name XFERHELP.SYS`
