#!/usr/bin/env python3
"""Static binary verification tests for XFERHELP.SYS and XFERHELP.EXE."""

from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parent.parent


def test_sys_binary() -> None:
    sys_path = ROOT / "XFERHELP.SYS"
    assert sys_path.is_file(), f"Missing {sys_path}"
    data = sys_path.read_bytes()
    assert 64 <= len(data) <= 1024, f"Unexpected XFERHELP.SYS size: {len(data)}"

    next_drv, attr, strat_off, intr_off = struct.unpack_from("<IHHH", data, 0)
    dev_name = data[10:18]

    assert next_drv == 0xFFFFFFFF, f"Expected next_driver=0xFFFFFFFF, got 0x{next_drv:08x}"
    assert attr == 0x8000, f"Expected attr=0x8000, got 0x{attr:04x}"
    assert 18 <= strat_off < len(data), f"Invalid strategy offset: 0x{strat_off:04x}"
    assert strat_off < intr_off < len(data), f"Invalid interrupt offset: 0x{intr_off:04x}"
    assert dev_name == b"XFERHLP$", f"Unexpected device name: {dev_name!r}"
    assert b"\x00\xb5" in data, "Expected 0xB500 (Ctrl+XFER) constant in XFERHELP.SYS"


def test_exe_binary() -> None:
    exe_path = ROOT / "XFERHELP.EXE"
    assert exe_path.is_file(), f"Missing {exe_path}"
    data = exe_path.read_bytes()
    assert len(data) > 512, f"Unexpected XFERHELP.EXE size: {len(data)}"
    assert data[:2] == b"MZ", f"Expected MZ header, got {data[:2]!r}"
    assert b"\x00\xb5" in data, "Expected 0xB500 (Ctrl+XFER) constant in XFERHELP.EXE"


def main() -> int:
    test_sys_binary()
    test_exe_binary()
    print("All binary verification tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
