#!/usr/bin/env python3
"""Unicorn + pc98-clean-bios integration test for XFERHELP.SYS.

Boots the pc98-clean-bios ROM in Unicorn, loads XFERHELP.SYS via an MS-DOS
INIT Request Header, and exercises INT 18h (AH=00h/01h/02h) against real
PC-98 BIOS routines.
"""

from pathlib import Path
import os
import struct
import sys

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEAN_BIOS = Path(
    os.environ.get("PC98_CLEAN_BIOS", str(ROOT.parent / "pc98-clean-bios"))
)


def main() -> int:
    harness_dir = DEFAULT_CLEAN_BIOS / "unicorn-harness" / "bios"
    if not harness_dir.is_dir():
        print(f"Skipping Unicorn test: {harness_dir} not found")
        return 0

    sys.path.insert(0, str(harness_dir))
    import bios_harness as bh  # type: ignore
    from unicorn import UC_HOOK_INTR  # type: ignore
    from unicorn.x86_const import (  # type: ignore
        UC_X86_REG_AH,
        UC_X86_REG_AL,
        UC_X86_REG_AX,
        UC_X86_REG_BX,
        UC_X86_REG_DS,
        UC_X86_REG_DX,
        UC_X86_REG_ES,
        UC_X86_REG_SP,
        UC_X86_REG_SS,
    )

    banks = bh.load_banks()
    err = bh.need_banks(banks)
    if err:
        print(f"Skipping Unicorn test: {err}")
        return 0

    m = bh.Machine(banks, media=None)
    bh.run_post(m)
    uc = m.uc

    # Minimal DOS INT 21h stub (AH=35h get vector, AH=25h set vector)
    uc.mem_write(0x30080, b"\xcf")  # IRET at 3000:0080
    uc.mem_write(0x21 * 4, struct.pack("<HH", 0x0080, 0x3000))

    def on_int(uc_inst, intno, _user_data):
        if intno != 0x21:
            return
        ah = uc_inst.reg_read(UC_X86_REG_AH)
        al = uc_inst.reg_read(UC_X86_REG_AL)
        if ah == 0x35:
            seg, off = bh.ivt(m, al)
            uc_inst.reg_write(UC_X86_REG_BX, off)
            uc_inst.reg_write(UC_X86_REG_ES, seg)
        elif ah == 0x25:
            dx = uc_inst.reg_read(UC_X86_REG_DX)
            ds = uc_inst.reg_read(UC_X86_REG_DS)
            uc_inst.mem_write(al * 4, struct.pack("<HH", dx, ds))

    uc.hook_add(UC_HOOK_INTR, on_int)

    sys_data = (ROOT / "XFERHELP.SYS").read_bytes()
    uc.mem_write(0x10000, sys_data)
    _, _, strat_off, intr_off = struct.unpack_from("<IHHH", sys_data, 0)

    # MS-DOS INIT Request Header at 2000:0000
    uc.mem_write(0x20000, bytes([23, 0, 0]) + b"\x00" * 20)
    tramp = (
        b"\xbb\x00\x00"
        + b"\xb8\x00\x20\x8e\xc0"
        + b"\x9a" + struct.pack("<HH", strat_off, 0x1000)
        + b"\x9a" + struct.pack("<HH", intr_off, 0x1000)
        + b"\xf4"
    )
    uc.mem_write(0x30000, tramp)
    uc.reg_write(UC_X86_REG_SS, 0x4000)
    uc.reg_write(UC_X86_REG_SP, 0x1000)
    m.run(0x3000, 0x0000, budget=20000)

    status = struct.unpack_from("<H", uc.mem_read(0x20003, 2))[0]
    end_off, end_seg = struct.unpack_from("<HH", uc.mem_read(0x2000E, 4))
    seg18, _ = bh.ivt(m, 0x18)
    assert status == 0x0100, f"Unexpected INIT status: 0x{status:04x}"
    assert end_seg == 0x1000 and 0 < end_off < len(sys_data)
    assert seg18 == 0x1000, f"Expected IVT[18h] seg 0x1000, got 0x{seg18:04x}"

    def push_key(ax_val: int, shift_state: int) -> None:
        uc.mem_write(0x053A, bytes([shift_state]))
        uc.mem_write(0x0502, struct.pack("<H", ax_val))
        uc.mem_write(0x0524, struct.pack("<HH", 0x0502, 0x0504))
        uc.mem_write(0x0528, bytes([1]))

    def call_int18(ax_val: int) -> tuple[int, int]:
        code = b"\xb8" + struct.pack("<H", ax_val) + b"\xcd\x18\xf4"
        uc.mem_write(0x30100, code)
        uc.reg_write(UC_X86_REG_SS, 0x4000)
        uc.reg_write(UC_X86_REG_SP, 0x1000)
        m.run(0x3000, 0x0100, budget=50000)
        return uc.reg_read(UC_X86_REG_AX), uc.reg_read(UC_X86_REG_BX)

    # 1. Normal Space passes through unchanged
    push_key(0x3420, 0x00)
    ax1, bx1 = call_int18(0x0100)
    ax0, _ = call_int18(0x0000)
    assert (bx1 >> 8) == 1 and ax1 == 0x3420 and ax0 == 0x3420

    # 2. Ctrl+Space (0x3420 + CTRL shift bit) -> 0xB500
    push_key(0x3420, 0x10)
    ax1, bx1 = call_int18(0x0100)
    ax0, _ = call_int18(0x0000)
    assert (bx1 >> 8) == 1 and ax1 == 0xB500 and ax0 == 0xB500

    # 3. Ctrl+Space (0x3400 even after CTRL released) -> 0xB500
    push_key(0x3400, 0x00)
    ax1, bx1 = call_int18(0x0100)
    ax0, _ = call_int18(0x0000)
    assert (bx1 >> 8) == 1 and ax1 == 0xB500 and ax0 == 0xB500

    # 4. Plain XFER passes through unchanged
    push_key(0x3500, 0x00)
    ax0, _ = call_int18(0x0000)
    assert ax0 == 0x3500

    # 5. Ctrl+XFER -> 0xB500
    push_key(0x3500, 0x10)
    ax0, _ = call_int18(0x0000)
    assert ax0 == 0xB500

    print("All Unicorn + pc98-clean-bios tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
