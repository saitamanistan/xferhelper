# XFERHELPER Technical Specification

## Overview

On PC-98 DOS, Japanese input drivers (IMEs/FEPs) poll keystrokes via PC-98 BIOS `INT 18h` (`AH=01h` / `AH=00h`) and toggle Japanese input mode when they receive `AX=B500h` (`Ctrl+XFER`).

Modern PC keyboards and some emulators do not have a physical `XFER` key in a convenient location, or users prefer `Ctrl+Space`. `XFERHELPER` intercepts `INT 18h` and translates `Ctrl+Space` into `AX=B500h`.

## `INT 18h` Hook Behavior

`XFERHELPER` hooks `INT 18h` and passes all functions other than `AH=00h` and `AH=01h` directly to the previous `INT 18h` handler:

- `AH=00h` (Wait and read key):
  1. Calls the previous `INT 18h` handler.
  2. Applies the key translation rules to the returned `AX`.
- `AH=01h` (Sense key buffer):
  1. Calls the previous `INT 18h` handler.
  2. If `BH != 01h` (no key available), returns `AX` unchanged.
  3. Otherwise applies the key translation rules to `AX`.

### Translation Rules

1. **Space (`AH=34h`) with `Ctrl`**:
   - Triggered if `AL == 00h` **or** `(INT 18h AH=02h & 10h) != 0` (`CTRL` bit in PC-98 BIOS shift state).
   - Returns `AX = B500h` (`Ctrl+XFER`).
2. **`XFER` (`AH=35h`) with `Ctrl`**:
   - Triggered if `(INT 18h AH=02h & 10h) != 0` on BIOS implementations that return `3500h` instead of `B500h` while `Ctrl` is held.
   - Returns `AX = B500h` (`Ctrl+XFER`).

All other registers (`BX`, `CX`, `DX`, `SI`, `DI`, `DS`, `ES`, `BP`, `FLAGS`) are preserved.

## `XFERHELP.SYS` (MS-DOS Device Driver)

- **Format**: Raw binary (`format raw bin`), loaded at offset `0000h` of its allocated segment.
- **Device Header (`_TEXT:0000`)**:
  - `+0x00` (`dd`): `0xFFFFFFFF` (end of driver chain, patched by DOS)
  - `+0x04` (`dw`): `0x8000` (character device)
  - `+0x06` (`dw`): offset of `strategy_entry`
  - `+0x08` (`dw`): offset of `interrupt_entry`
  - `+0x0A` (`8 bytes`): `'XFERHLP$'`
- **Calling Convention**:
  - `strategy_entry` and `interrupt_entry` use `RETF` (`__far`) and preserve all caller registers.
  - Internal C helpers called from assembly (`dev_interrupt`, `handle_int18`) are explicitly marked `__cdecl` so Open Watcom does not use register-based `__watcall`.
- **INIT (`cmd == 0`)**:
  - Saves `INT 18h` via `INT 21h AH=35h AL=18h` and installs `int18_entry` via `INT 21h AH=25h AL=18h`.
  - Sets Request Header `+0x0E` (`End Address`) to `CS:resident_end_marker`, discarding initialization code after `INIT`.
  - Sets Request Header `+0x03` (`Status`) to `0x0100` (`DONE`).

## `XFERHELP.EXE` (MS-DOS TSR)

- **Format**: Standard 16-bit DOS `MZ` executable (small memory model, `-ms`).
- **Behavior**:
  - Saves and hooks `INT 18h` via `_dos_getvect(0x18)` / `_dos_setvect(0x18)`.
  - Prints installation banner to `stdout`.
  - Terminates and stays resident via `_dos_keep(0, resident_paras)`.
