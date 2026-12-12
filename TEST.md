# Testing XFERHELPER

## 1. Automated Binary Verification

Run the built-in test suite after building:

```sh
make test
```

This executes `tests/test_binaries.py`, which verifies:

- `XFERHELP.SYS` exists, is non-empty, and has a valid MS-DOS character device header (`0xFFFFFFFF` next pointer, `0x8000` attribute, valid `strategy`/`interrupt` offsets, and `'XFERHLP$'` device name).
- `XFERHELP.EXE` exists, starts with the `MZ` signature, and is a valid 16-bit DOS executable.
- Both binaries contain the `0xB500` (`Ctrl+XFER`) return constant.

## 2. Unicorn + `pc98-clean-bios` Integration Test

If `pc98-clean-bios` is checked out beside this repo (`../pc98-clean-bios`, or set `PC98_CLEAN_BIOS`) with its `.venv` and built ROM banks, run:

```sh
make test-unicorn
```

This boots the `pc98-clean-bios` ROM in Unicorn, initializes `XFERHELP.SYS`, and tests `INT 18h` (`AH=00h` / `AH=01h`) for normal `Space`, `Ctrl+Space`, `XFER`, and `Ctrl+XFER`.
