#include <dos.h>
#include <i86.h>
#include <stdint.h>
#include <stdlib.h>

/*
 * XFERHELPER MS-DOS TSR (XFERHELP.EXE)
 *
 * Hooks PC-98 BIOS INT 18h (AH=00h / AH=01h) and maps Ctrl+Space
 * (and Ctrl+XFER when BIOS returns plain 3500h) to AX=B500h (Ctrl+XFER).
 */

extern char _end;

static void (__interrupt __far *old_int18)(void);

static void call_old_int18(union INTPACK __far *r)
{
    uint16_t ax_val = r->w.ax;
    uint16_t bx_val = r->w.bx;

    _asm {
        mov ax, ax_val
        mov bx, bx_val
        pushf
        call dword ptr old_int18
        mov ax_val, ax
        mov bx_val, bx
    }

    r->w.ax = ax_val;
    r->w.bx = bx_val;
}

static uint8_t get_shift_state(void)
{
    uint8_t al_val = 0;

    _asm {
        mov ah, 0x02
        pushf
        call dword ptr old_int18
        mov al_val, al
    }

    return al_val;
}

void __interrupt __far new_int18(union INTPACK r)
{
    uint8_t orig_ah = r.h.ah;

    if (orig_ah != 0x00 && orig_ah != 0x01) {
        _chain_intr(old_int18);
    }

    call_old_int18(&r);

    /* AH=01h only returns a valid key in AX when BH == 01h. */
    if (orig_ah == 0x01 && r.h.bh != 0x01) {
        return;
    }

    if (r.h.ah == 0x34 && (r.h.al == 0x00 || (get_shift_state() & 0x10) != 0)) {
        r.w.ax = 0xB500; /* Ctrl+XFER */
        return;
    }

    if (r.h.ah == 0x35 && (get_shift_state() & 0x10) != 0) {
        r.w.ax = 0xB500; /* Ctrl+XFER */
    }
}

int main(void)
{
    static const char msg[] =
        "XFERHELPER TSR installed (Ctrl+Space -> Ctrl+XFER)\r\n";
    unsigned written;
    unsigned resident_paras;
    unsigned ds_seg = 0;

    old_int18 = _dos_getvect(0x18);
    _dos_setvect(0x18, new_int18);

    _dos_write(1, msg, sizeof(msg) - 1, &written);

    _asm { mov ds_seg, ds }
    resident_paras = (ds_seg - _psp) + (((unsigned)(uintptr_t)&_end + 15U) >> 4);
    _dos_keep(0, resident_paras);

    return 0;
}
