#include <stdint.h>

/*
 * XFERHELPER MS-DOS Device Driver (XFERHELP.SYS)
 *
 * Hooks PC-98 BIOS INT 18h (AH=00h / AH=01h) and maps Ctrl+Space
 * (and Ctrl+XFER when BIOS returns plain 3500h) to AX=B500h (Ctrl+XFER),
 * allowing Japanese IME/FEP drivers to toggle Japanese input with Ctrl+Space.
 *
 * Load before your IME/FEP driver in CONFIG.SYS.
 */

void __far strategy_entry(void);
void __far interrupt_entry(void);
void int18_entry(void);
void __cdecl dev_interrupt(uint16_t req_off, uint16_t req_seg);
uint16_t __cdecl handle_int18(uint16_t ax, uint16_t bx, uint16_t orig_ax);

/*
 * MS-DOS device driver header + resident state placed at _TEXT:0000.
 */
void __declspec(naked) _sys_header_and_data(void)
{
    _asm {
        dd 0xFFFFFFFF           /* next_driver */
        dw 0x8000               /* attributes: Character device */
        dw offset strategy_entry
        dw offset interrupt_entry
        db 'X', 'F', 'E', 'R', 'H', 'L', 'P', '$'

    asm_req_hdr:
        dd 0
    asm_old_int18:
        dw 0, 0
    }
}

/* Strategy routine: save ES:BX Request Header pointer and RETF. */
void __declspec(naked) __far strategy_entry(void)
{
    _asm {
        mov word ptr cs:[0x0012], bx
        mov word ptr cs:[0x0014], es
        retf
    }
}

/* Interrupt routine: set DS=CS, invoke dev_interrupt() via cdecl, RETF. */
void __declspec(naked) __far interrupt_entry(void)
{
    _asm {
        push ax
        push bx
        push cx
        push dx
        push si
        push di
        push bp
        push ds
        push es

        mov ax, cs
        mov ds, ax
        mov es, ax
        push word ptr cs:[0x0014]
        push word ptr cs:[0x0012]
        call dev_interrupt
        add sp, 4

        pop es
        pop ds
        pop bp
        pop di
        pop si
        pop dx
        pop cx
        pop bx
        pop ax
        retf
    }
}

/* INT 18h hook entry point. */
void __declspec(naked) int18_entry(void)
{
    _asm {
        cmp ah, 0x00
        je hook_label
        cmp ah, 0x01
        je hook_label
        jmp dword ptr cs:[0x0016]

    hook_label:
        push ax                 /* orig_ax */
        pushf
        call dword ptr cs:[0x0016]

        push bp
        mov bp, sp
        push ds
        push es
        push cx
        push dx
        push si
        push di

        mov cx, cs
        mov ds, cx
        mov es, cx

        push word ptr [bp + 2]  /* orig_ax */
        push bx
        push ax
        call handle_int18
        add sp, 6

        pop di
        pop si
        pop dx
        pop cx
        pop es
        pop ds
        pop bp
        add sp, 2               /* discard orig_ax */
        iret
    }
}

static uint8_t get_shift_state(void)
{
    uint8_t al_val = 0;
    _asm {
        mov ah, 0x02
        pushf
        call dword ptr cs:[0x0016]
        mov al_val, al
    }
    return al_val;
}

uint16_t __cdecl handle_int18(uint16_t ax, uint16_t bx, uint16_t orig_ax)
{
    uint8_t orig_ah = (uint8_t)(orig_ax >> 8);
    uint8_t bh = (uint8_t)(bx >> 8);
    uint8_t ah = (uint8_t)(ax >> 8);
    uint8_t al = (uint8_t)(ax & 0xFF);

    /* AH=01h only returns a valid key in AX when BH == 01h. */
    if (orig_ah == 0x01 && bh != 0x01) {
        return ax;
    }

    if (ah == 0x34 && (al == 0x00 || (get_shift_state() & 0x10) != 0)) {
        return 0xB500; /* Ctrl+XFER */
    }

    if (ah == 0x35 && (get_shift_state() & 0x10) != 0) {
        return 0xB500; /* Ctrl+XFER */
    }

    return ax;
}

/* End of resident code/data; everything below is freed after INIT. */
void resident_end_marker(void) {}

static void do_init(uint16_t __far *req)
{
    uint16_t cs_val = 0;

    _asm {
        mov ax, 0x3518
        int 0x21
        mov word ptr cs:[0x0016], bx
        mov word ptr cs:[0x0018], es

        mov ax, cs
        mov cs_val, ax
        mov ds, ax
        mov dx, offset int18_entry
        mov ax, 0x2518
        int 0x21
    }

    /* Request Header +0x0E (word index 7): End Address (off, seg). */
    req[7] = (uint16_t)resident_end_marker;
    req[8] = cs_val;
}

void __cdecl dev_interrupt(uint16_t req_off, uint16_t req_seg)
{
    uint8_t __far *req8 = (uint8_t __far *)(((uint32_t)req_seg << 16) | req_off);
    uint16_t __far *req16 = (uint16_t __far *)req8;
    uint8_t cmd = req8[2];

    if (cmd == 0) {
        do_init(req16);
    }

    /* Request Header +0x03: Status = 0x0100 (DONE). */
    req8[3] = 0x00;
    req8[4] = 0x01;
}
