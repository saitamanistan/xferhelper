# XFERHELPER

## Problem

On PC-98 DOS, Japanese IME / FEP drivers toggle Japanese input on `Ctrl+XFER` (`AX=B500h`). Modern keyboards and emulators often lack an easily reachable `XFER` key, and pressing `Ctrl+Space` prints `^@` instead of toggling the IME.

## Solution

`XFERHELPER` provides a tiny DOS device driver (`XFERHELP.SYS`) and TSR (`XFERHELP.EXE`) that intercept PC-98 BIOS `INT 18h` and convert `Ctrl+Space` into `Ctrl+XFER` (`AX=B500h`), letting you toggle Japanese input naturally with `Ctrl+Space`.

## Usage

Copy `XFERHELP.SYS` to `A:\XFERHELP.SYS` and load it **before** your IME/FEP driver in `CONFIG.SYS`:

```ini
DEVICE=A:\XFERHELP.SYS
```

Alternatively, run `XFERHELP.EXE` from `AUTOEXEC.BAT` or the DOS prompt.

## Build & Test

```sh
make setup   # Install Open Watcom V2 into .tools/watcom (first time only)
make test    # Build XFERHELP.SYS / XFERHELP.EXE and verify binaries
```

## Documentation

- [SPEC.md](SPEC.md) — Technical specification
- [BUILD.md](BUILD.md) — Build instructions
- [TEST.md](TEST.md) — Verification and QEMU testing guide
