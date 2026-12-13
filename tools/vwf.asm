; Variable-width font for Duel Masters 2 - Kirifuda Shoubu Ver. (BD5J), ported from the Duel Masters 3 project
; (tools/vwf.asm there). DM2's text engine is an older version of DM3's: same renderers and tile layouts, but the
; state fields sit 0x0C lower and the 12-px font is 12x12 (drawn into rows 4-15 of a 12x16 cell).
;   state+0x1A == 0x08 : 8x8 1bpp font        (1 column of 1 tile per 8 px; tiles allocated after drawing)
;   state+0x1A == 0x0C : 12x12 4bpp font      (3 columns / 6 tiles per 24 px: top t,t+1,t+4 bottom t+2,t+3,t+5;
;                                              tiles allocated before drawing)
;   other              : 16x16 1bpp font      (2 columns / 4 tiles per 16 px: top t,t+1 bottom t+2,t+3; after)
; English (ASCII 0x20-0x7F, 0x7F = U-umlaut) uses en_vwf8 (8x8 mode) or en_font (12 / 16 px modes, 12x16 cells);
; everything else uses the game's fonts at their normal width (8 / 12 / 16 px).
; Assemble with armips: armips vwf.asm -strequ IN in.gba -strequ OUT out.gba
; Text state struct at 0x02010010 (DM3 offset - 0x0C):
;   +0x1A mode, +0x20 script pointer, +0x28 glyph code, +0x2C line start (tilemap index), +0x40 tilemap cursor,
;   +0x44 pixel x in the line (was: char count; newline resets it to 0),
;   +0x48 tile counter (advanced by 0x08004F98(n)), +0x7C VRAM tile base, +0x80 tilemap base, +0x84 box config
;   box config: +0x10 palette, +0x12 text color, +0x13 background color

.gba
.thumb
.open IN, OUT, 0x08000000

STATE      equ 0x02010010
ALLOC      equ 0x08004F99          ; void alloc_tiles(u16 n)  (thumb)
FONT12     equ 0x081153E8          ; Japanese 12x12 font (72 bytes: 6 bytes x 12 rows; background 2, ink 15)
FONT8JP    equ 0x081273E8          ; Japanese 8x8 font (original data, unchanged)
FONT16     equ 0x0810FD88          ; Japanese 16x16 font (32 bytes: tiles TL, TR, BL, BR)
VWF_AREA   equ 0x08F00000          ; new code and fonts (16 MB ROM; text is at 0x08800000-0x08BFFFFF)

; ---------------------------------------------------------------- hooks
; each hook replaces one renderer branch with: call vwf_char, then jump to the renderer's common tail
.macro vwf_hook, at, resume
.org at
    ldr  r3, [@@ptr]
    bl   @@bx_r3
    b    resume
@@bx_r3:
    bx   r3
.align 4
@@ptr:
    .word vwf_char + 1
.endmacro

hook_tw8:                          ; typewriter (dialogue), 8x8 branch       (DM3 0x4E08)
    vwf_hook 0x080050FE, 0x080051EA
hook_tw12:                         ; typewriter, 12 px branch                (DM3 0x4E4C)
    vwf_hook 0x08005140, 0x080051EA
hook_tw16:                         ; typewriter, 16x16 branch                (DM3 0x4EC8)
    vwf_hook 0x080051B4, 0x080051EA
hook_num8:                         ; inline numbers (buffer at state+0x6C)   (DM3 0x546A)
    vwf_hook 0x08005702, 0x080057CC
hook_num12:
    vwf_hook 0x0800573A, 0x080057CC
hook_num16:
    vwf_hook 0x0800579A, 0x080057CC
hook_name8:                        ; player name (<CMD 0A>)                  (DM3 0x55F2)
    vwf_hook 0x0800586A, 0x08005940
hook_name12:
    vwf_hook 0x080058A8, 0x08005940
hook_name16:
    vwf_hook 0x0800590E, 0x08005940

; the separate 8bpp string printer (0x3FA0) and the 4bpp 8x8 glyph routine (0x40A8) use a fixed-width 8x8 font
; with lowercase letters in 0x61-0x7A
.org 0x08003FFC
    .word en_font8
.org 0x080040E8
    .word en_font8

; ---------------------------------------------------------------- duel text buffers
; As in Duel Masters 3: the duel struct (0x02010854) has two 25-byte text buffers filled by copy_term (0x0802946C):
; 0x020108C0 (card names) and 0x020108D9 (cries, names, messages) are filled by copy_term and by copy_cardname
; (0x0801C998: a card's short name by card id, banks 1376BC / 1383E8); the byte after the second one, 0x020108F2
; (struct+0x9E), is the link-duel flag. An English string over 24 bytes would put its 0xFF terminator there and
; the duel would wait for a second GBA. copy_term now writes the whole string (<= 127 bytes) to a buffer at the
; top of EWRAM (zero in all 37 DM2 test states) and at most 24 bytes to the old one; the text commands that print
; a parameter (<CMD 0B> etc., handlers 0x4B78/0x4B8C/0x4BA0) read the new buffer. (First version hooked only
; copy_term: a duel test then showed old and new buffers with different names.)
OLD_CARD   equ 0x020108C0
OLD_MSG    equ 0x020108D9
NEW_CARD   equ 0x0203FE00
NEW_MSG    equ 0x0203FE80
LINE8      equ 0x0203FF00          ; 8x8-mode field memory of vwf_char, 0x70 bytes (zero in all 259 test RAM dumps)

.macro far_jump, at, reg, target    ; replaces a function entry (4-aligned) with ldr reg/bx reg to target
.org at
    ldr  reg, [@@ptr]
    bx   reg
@@ptr:
    .word target + 1
.endmacro

    far_jump 0x0802946C, r3, copy_term  ; copy_term(src, dest, terminator): copy up to terminator, add 0xFF
    far_jump 0x0801C998, r3, copy_cardname ; copy_cardname(card id, dest): short name, add 0xFF
    far_jump 0x08004B78, r2, param_0C   ; text command handlers: print the string at STATE+0x0C/+0x10/+0x14
    far_jump 0x08004B8C, r2, param_10
    far_jump 0x08004BA0, r2, param_14

; Deck Library build loop (0x0802C74A): its bank pointer table literal -> decklib_tab (names <= 8, comments <= 18
; bytes, so the copies stay inside the record; tools/decklib.py)
.org 0x0802C8F0
    .word decklib_tab

; Passwords (DM Center > Password; tools/pwtable.py): the check loop compares the input with pw_table (79 originals +
; 79 English words, ABC tab) instead of 0x6EA398, up to entry 157; pw_map turns a match 79-157 into its original
; 0-78 before the reward code, so both words give the same reward and share one used flag.
.org 0x080368A8
    .word pw_table
.org 0x080368E4
    cmp  r0, #157                  ; last entry (was 0x4E = 78)
.org 0x080368F4                    ; mov r7,r12 / lsl r0,r7,#16 / asr r4,r0,#16 / add r7,r0,#0 -> pw_map, which does
    ldr  r0, [@@pwlit]             ; all four itself and goes on at 0x080368FC (the literal covers exactly those
    bx   r0                        ; four instructions; nothing after them is skipped)
@@pwlit:
    .word pw_map + 1

; CPU duel heap (0x0801A914: base 0x02030000, size 0x10000) ends below the new buffers 0x0203FE00/FE80
.org 0x0801A916
    mov  r1, #0xFE                 ; size 0xFE00 (was mov r1,#0x80 / lsl r1,#9)
    lsl  r1, r1, #8

; ---------------------------------------------------------------- default player name
; New game (0x0802C9D0..0x0802CA09): the name buffer save+0x1A58 got しょうぶ + 4 spaces by eight immediate stores.
; Now a loop copies default_name (8 bytes); r2 = 0x20 and r3 = 1 afterwards, as the code that follows expects.
; The literal 0x0802CAF8 (was 0x1A59, no longer used) holds the string's address.
.org 0x0802C9D4
    ldr  r2, [default_name_lit]
    mov  r3, #0
default_name_loop:
    ldrb r0, [r2, r3]
    strb r0, [r1, r3]
    add  r3, #1
    cmp  r3, #8
    blt  default_name_loop
    mov  r2, #0x20
    mov  r3, #1
.area 0x0802CA0A - .
    .fill 0x0802CA0A - ., 0x00     ; padded with "lsl r0,r0,#0" (nop)
.endarea
.org 0x0802CAF8
default_name_lit:
    .word default_name

; ---------------------------------------------------------------- default deck name and trump-card message
; New game (0x0802CA14..0x0802CAB9) wrote deck 1's name (save+0xAB, 8 chars + FF: ショウデッキ) and its trump-card
; message (save+0xB4, 18 chars + FF: これが オレの きりふだ だ!!) by immediate stores. Now a loop copies default_deck
; (28 bytes). Picking a starter deck replaces the name with one of the five names at 0x086EB0A6 (8 chars + FF each),
; which are English too; the message stays.
.org 0x0802CA14
    mov  r1, r9
    add  r1, #0xAB
    ldr  r2, [default_deck_lit]
    mov  r3, #0
default_deck_loop:
    ldrb r0, [r2, r3]
    strb r0, [r1, r3]
    add  r3, #1
    cmp  r3, #28
    blt  default_deck_loop
    b    0x0802CABA
.align 4
default_deck_lit:
    .word default_deck
.area 0x0802CABA - .
    .fill 0x0802CABA - ., 0x00
.endarea
.org 0x086EB0A6
    .ascii "Flicker ", 0xFF, "Sunrise ", 0xFF, "Tropical", 0xFF, "Bulldozr", 0xFF, "Chromium", 0xFF

; ---------------------------------------------------------------- card names in the card lists
; Deck menu, deck tune, deck select and pack lists draw one pre-composed row pair per card (0x40 bytes per card id from
; 0x086587C0: row 0 = cost, 12 name cells (cells 3-14, one kana per 8-px tile of the list font 0x657E88), 枚; row 1 =
; icons, power) with the map copier 0x0802AE60. English names need more than the 256-tile font can hold, so they are
; drawn at run time: at the end of 0x0802AE60, every copied row that is a card's row 0 gets its name cells pointed at
; 12 slot tiles of the list font in the charblock of the target BG (slot = (map row / 2) mod 11, from column 16 (map row + 5) mod 11; the tiles of the
; kana, list_pool), and the card's English short name (text bank slots 3 / 4 = 1376BC / 1383E8, the hand-bar names)
; is drawn into them with the thin 5x7 font (en_vwf8, ink 15 on the font's background 2). VRAM is written with
; halfword read-modify-writes (byte writes to VRAM write both bytes).
LIST_TABLE equ 0x086587C0
LIST_CARDS equ 500
LAST_CARD  equ 497                 ; Parthia; records 498-500 have no name
LIST_A     equ 0x08666E6E          ; deck-tune card list (left): 0x2C per card id, row 0 = 10 name cells + cost
LIST_C     equ 0x0866C466          ; one-row card lines, 0x36 per card id: cells 4-15 = race / spell name (C)
LIST_D     equ 0x086604DA          ;   or card name (D)
BGTAB      equ 0x03000EC0          ; per BG: charblock base, map base (filled by the game)
MASTER     equ 0x08154788
; The hook replaces 0x0802AF82-0x0802AF8B (add sp,#0x30 / pop {r3,r4,r5} / mov r8..r10): it must run before the
; copier releases its frame. (First version: after add sp,#0x30, re-reserving the frame; an interrupt in between
; overwrote the locals and the game hung on the deck screens, depending on timing.)
.org 0x0802AF82
    ldr  r1, [list_hook_lit]
    bx   r1
.align 4
list_hook_lit:
    .word list_hook + 1
; the other row copier, 0x0802B4B4(src, index, w, h, dest index, palette, mode, bg): replaced 0x0802B576-0x0802B57F
; (add sp,#0x18 / pop {r3,r4,r5} / mov r8..r10), before its frame is released
.org 0x0802B576
    ldr  r1, [list_hook2_lit]
    bx   r1
.align 4
list_hook2_lit:
    .word list_hook2 + 1

; ---------------------------------------------------------------- new code / data in free space
.org VWF_AREA

; stack frame: [0] tilemap base, [4] VRAM base, [8] line start, [12] groups/columns, [16] mode,
;              [20] text color | background color << 8, [24] English glyph flag, [28] background word
vwf_char:
    push {r4-r7, lr}
    mov  r4, r8
    mov  r5, r9
    mov  r6, r10
    mov  r7, r11
    push {r4-r7}
    sub  sp, #32
    ldr  r7, =STATE

    mov  r0, r7
    add  r0, #0x7C
    ldr  r1, [r0, #0x04]           ; +0x80 tilemap
    str  r1, [sp, #0]
    ldr  r1, [r0, #0x00]           ; +0x7C VRAM tiles
    str  r1, [sp, #4]
    ldr  r1, [r7, #0x2C]
    str  r1, [sp, #8]
    ldr  r6, [r0, #0x08]           ; +0x84 box config
    ldrb r1, [r6, #0x12]           ; text color
    ldrb r2, [r6, #0x13]           ; background color
    lsl  r3, r2, #8
    orr  r3, r1
    str  r3, [sp, #20]
    ldr  r3, =0x11111111
    mul  r3, r2
    str  r3, [sp, #28]             ; background color in every nibble
    ldrb r0, [r7, #0x1A]
    str  r0, [sp, #16]             ; mode

    ; ---- glyph pointer r11, width r10, English flag
    ldrh r0, [r7, #0x28]
    mov  r5, #0
    ldr  r1, [sp, #16]
    mov  r2, r7
    add  r2, #0x84
    ldr  r2, [r2]                  ; the keyboard's input line (box config 0x086E7C2C; the message box below it
    ldr  r3, =0x086E7C2C           ; uses 0x086E7BC4) in password mode (0x02019DF5 = 3) keeps the original font:
    cmp  r2, r3                    ; the passwords are kana, and hiragana 0x61-0x7A would show as the English
    bne  @@not_pw                  ; lowercase letters that share their codes. Names, deck names and messages
    ldr  r2, =0x02019DF5           ; (modes 0-2) show the English font as before.
    ldrb r2, [r2]
    cmp  r2, #3
    beq  @@jp
@@not_pw:
    cmp  r0, #0x20
    bcc  @@jp
    cmp  r0, #0x80
    bcs  @@jp
    cmp  r1, #8
    bne  @@en12
    ldr  r2, =en_widths8
    ldrb r6, [r2, r0]
    cmp  r6, #0
    beq  @@jp
    ldr  r2, =en_vwf8
    lsl  r3, r0, #3
    add  r2, r3
    b    @@en_done
@@en12:
    ldr  r2, =en_widths
    ldrb r6, [r2, r0]
    cmp  r6, #0
    beq  @@jp
    ldr  r2, =en_font
    mov  r3, #96
    mul  r3, r0
    add  r2, r3
@@en_done:
    mov  r5, #1
    b    @@gdone
@@jp:
    cmp  r1, #8
    bne  @@jp12
    ldr  r2, =FONT8JP
    lsl  r3, r0, #3
    add  r2, r3
    mov  r6, #8
    b    @@gdone
@@jp12:
    cmp  r1, #0x0C
    bne  @@jp16
    ldr  r2, =FONT12
    mov  r3, #72
    mul  r3, r0
    add  r2, r3
    mov  r6, #12
    b    @@gdone
@@jp16:
    ldr  r2, =FONT16
    lsl  r3, r0, #5
    add  r2, r3
    mov  r6, #16
@@gdone:
    mov  r11, r2
    mov  r10, r6
    str  r5, [sp, #24]
    mov  r8, r6                    ; columns to allocate: x + glyph width
    ldr  r0, [r7, #0x44]           ; x
    mov  r9, r0

    ; ---- allocate column groups up to x + w (layouts as the original renderers)
    bl   gceil
    str  r0, [sp, #12]             ; groups already allocated in this line
    ldr  r0, [sp, #16]             ; 8x8 mode: a field redrawn from x = 0 (deck names, the card-detail race) first
    cmp  r0, #8                    ; allocates as many tiles as it had the last time, so a shorter English text
    bne  @@aw_done                 ; still covers all of the old one (the Japanese 8-px cells always did). Fields are
    ldr  r3, =LINE8                ; told apart by box config + line start + map base; 8 remembered, round robin.
    mov  r0, r9                    ; Never more than that field used before, so no field's tile budget is passed.
    cmp  r0, #0                    ; LINE8: +2 u16 groups allocated in this draw, +4 current entry, +8 next entry
    bne  @@aw_cont                 ; index, +0x10 table of 8 x (box config, line start + map base, groups)
    strh r0, [r3, #2]
    mov  r0, r7
    add  r0, #0x80
    ldr  r2, [r0, #0]              ; map base
    ldr  r1, [r0, #4]              ; box config
    ldr  r0, [r7, #0x2C]
    add  r2, r0                    ; + line start
    push {r4, r5}
    ldr  r4, =LINE8 + 0x10
    mov  r5, #8
@@aw_find:
    ldr  r0, [r4, #0]
    cmp  r0, r1
    bne  @@aw_nf
    ldr  r0, [r4, #4]
    cmp  r0, r2
    beq  @@aw_hit
@@aw_nf:
    add  r4, #12
    sub  r5, #1
    bne  @@aw_find
    ldr  r0, [r3, #8]              ; a new field: the next entry
    add  r5, r0, #1
    mov  r4, #7
    and  r5, r4
    str  r5, [r3, #8]
    mov  r4, #12
    mul  r0, r4
    ldr  r4, =LINE8 + 0x10
    add  r4, r0
    str  r1, [r4, #0]
    str  r2, [r4, #4]
    mov  r0, #0
    str  r0, [r4, #8]
    ldr  r0, =0x086E76B0           ; a deck-name field seen for the first time (Deck Menu / deck select, Deck Tune
    cmp  r1, r0                    ; header, Deck Library) starts at its full 8 tiles: the field may still show a
    beq  @@aw_new8                 ; longer name drawn before (a savestate, or an entry replaced meanwhile)
    ldr  r0, =0x086E7B5C
    cmp  r1, r0
    beq  @@aw_new8
    ldr  r0, =0x086E7BF8
    cmp  r1, r0
    bne  @@aw_hit
@@aw_new8:
    mov  r0, #8
    str  r0, [r4, #8]
@@aw_hit:
    str  r4, [r3, #4]
    ldr  r0, [r4, #8]              ; groups of the last draw here
    pop  {r4, r5}
    lsl  r0, r0, #3                ; in px (x = 0)
    cmp  r0, r6
    ble  @@aw_done
    mov  r8, r0
    b    @@aw_done
@@aw_cont:
    ldrh r0, [r3, #2]              ; groups really allocated in this draw (the first glyph may have taken more)
    ldr  r1, [sp, #12]
    cmp  r0, r1
    bls  @@aw_done
    str  r0, [sp, #12]
@@aw_done:
@@alloc_loop:
    mov  r0, r9
    add  r0, r8
    bl   gceil                     ; groups needed
    ldr  r1, [sp, #12]
    cmp  r1, r0
    bcc  @@alloc_more
    b    @@alloc_done
.pool                              ; (vwf_char is longer than a literal load reaches)
@@alloc_more:
    ldr  r1, [sp, #16]
    cmp  r1, #0x0C
    beq  @@allocC
    cmp  r1, #8
    beq  @@alloc8
    ; 16x16: tiles t..t+3 = [0x48], then advance the counter by 4
    ldr  r4, [r7, #0x48]
    bl   palent
    ldr  r1, [sp, #12]
    lsl  r1, r1, #1                ; first column = groups * 2
    ldr  r2, [sp, #8]
    add  r1, r2
    lsl  r1, r1, #1
    ldr  r2, [sp, #0]
    add  r1, r2
    strh r0, [r1, #0]              ; TL = t
    add  r0, #1
    strh r0, [r1, #2]              ; TR = t+1
    add  r0, #1
    mov  r2, r1
    add  r2, #64
    strh r0, [r2, #0]              ; BL = t+2
    add  r0, #1
    strh r0, [r2, #2]              ; BR = t+3
    mov  r0, r4
    mov  r1, #4
    bl   fillbg
    mov  r0, #4
    ldr  r3, =ALLOC
    bl   bx_r3
    b    @@alloc_next
@@alloc8:
    ; 8x8: tile t = [0x48], then advance the counter by 1
    ldr  r4, [r7, #0x48]
    bl   palent
    ldr  r1, [sp, #12]
    ldr  r2, [sp, #8]
    add  r1, r2
    lsl  r1, r1, #1
    ldr  r2, [sp, #0]
    add  r1, r2
    strh r0, [r1]
    mov  r0, r4
    mov  r1, #1
    bl   fillbg
    mov  r0, #1
    ldr  r3, =ALLOC
    bl   bx_r3
    b    @@alloc_next
@@allocC:
    ; 12 px: advance by 6 first, tiles t..t+5 = [0x48]
    mov  r0, #6
    ldr  r3, =ALLOC
    bl   bx_r3
    ldr  r4, [r7, #0x48]
    bl   palent
    ldr  r1, [sp, #12]
    lsl  r2, r1, #1
    add  r1, r2                    ; first column = groups * 3
    ldr  r2, [sp, #8]
    add  r1, r2
    lsl  r1, r1, #1
    ldr  r2, [sp, #0]
    add  r1, r2
    strh r0, [r1, #0]              ; col0 top    = t
    add  r0, #2
    add  r1, #64
    strh r0, [r1, #0]              ; col0 bottom = t+2 (columns 1 and 2: fill12, once the text reaches them)
    mov  r0, r4                    ; all six tiles in the box's background color (as the original fills the
    mov  r1, #6                    ; top rows and the unused half columns; the glyphs' own background 2 is
    bl   fillbg                    ; treated as transparent below)
@@alloc_next:
    ldr  r1, [sp, #12]
    add  r1, #1
    str  r1, [sp, #12]
    b    @@alloc_loop
@@alloc_done:
    ldr  r1, [sp, #12]             ; columns = groups * (1, 3 or 2)
    ldr  r2, [sp, #16]
    cmp  r2, #8
    bne  @@not8
    ldr  r3, =LINE8
    strh r1, [r3, #2]
    ldr  r2, [r3, #4]              ; the field's entry keeps the most it ever used
    cmp  r2, #0
    beq  @@cols_done
    ldr  r0, [r2, #8]
    cmp  r0, r1
    bcs  @@cols_done
    str  r1, [r2, #8]
    b    @@cols_done
@@not8:
    cmp  r2, #0x0C
    bne  @@cols16
    bl   fill12
    ldr  r1, [sp, #12]
    lsl  r0, r1, #1
    add  r1, r0
    b    @@cols_done
@@cols16:
    lsl  r1, r1, #1
@@cols_done:
    ldr  r0, [sp, #8]
    add  r0, r1
    str  r0, [r7, #0x40]           ; tilemap cursor after the last column

    ; ---- draw the glyph's visible pixels
    mov  r5, #0                    ; y
@@yloop:
    mov  r4, #0                    ; px
@@xloop:
    mov  r0, r10
    cmp  r4, r0
    bcs  @@xdone
    bl   getpix
    cmp  r0, #0
    beq  @@next
    mov  r6, r0                    ; color
    mov  r0, r9
    add  r0, r4                    ; X
    lsr  r1, r0, #3                ; column
    ldr  r2, [sp, #8]
    add  r1, r2
    cmp  r5, #8
    bcc  @@top
    add  r1, #32
@@top:
    lsl  r1, r1, #1
    ldr  r2, [sp, #0]
    ldrh r1, [r2, r1]              ; tilemap entry
    lsl  r1, r1, #22
    lsr  r1, r1, #17               ; (entry & 0x3FF) * 32
    ldr  r2, [sp, #4]
    add  r1, r2
    mov  r2, #7
    and  r2, r5
    lsl  r2, r2, #2
    add  r1, r2                    ; pixel row address
    mov  r2, #7
    and  r2, r0
    lsl  r2, r2, #2                ; nibble shift
    ldr  r3, [r1]
    mov  r0, #15
    lsl  r0, r2
    bic  r3, r0
    lsl  r6, r2
    orr  r3, r6
    str  r3, [r1]
@@next:
    add  r4, #1
    ldr  r0, [sp, #24]             ; English 12x16 cells and the 12x12 font hold 12 columns; 8x8 / 16x16 more
    ldr  r1, [sp, #16]
    cmp  r1, #8
    beq  @@wide
    cmp  r0, #0
    bne  @@narrow
    cmp  r1, #0x0C
    bne  @@wide
@@narrow:
    cmp  r4, #12
    bcc  @@xloop
    b    @@xdone
@@wide:
    cmp  r4, #16
    bcc  @@xloop
@@xdone:
    add  r5, #1
    ldr  r0, [sp, #16]
    cmp  r0, #8
    bne  @@rows16
    cmp  r5, #8
    bcc  @@yloop
    b    @@ydone
@@rows16:
    cmp  r5, #16
    bcc  @@yloop
@@ydone:

    mov  r0, r9                    ; advance x
    add  r0, r10
    str  r0, [r7, #0x44]

    add  sp, #32
    pop  {r4-r7}
    mov  r8, r4
    mov  r9, r5
    mov  r10, r6
    mov  r11, r7
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; 12 px mode: map columns 1 and 2 of each group (tiles t+1 / t+3 and t+4 / t+5, t from the column 0 entry) only once
; the line reaches them (x + w = r9 + r8). Mapping all three columns of the last group put a blank tile over the box's
; right border when a line ended past x 224 (text starts at x 8, groups of 24 px). Leaf, uses the caller's frame.
fill12:
    mov  r0, r9
    add  r0, r8
    ldr  r1, [sp, #24]             ; English glyph: its last 2 columns are spacing, never ink (a line whose spacing
    cmp  r1, #0                    ; alone passed x 232 put a blank tile over the border, PSP savestate 0)
    beq  @@f_jp
    sub  r0, #2
@@f_jp:
    add  r0, #7
    lsr  r3, r0, #3                ; columns reached
    mov  r2, #0                    ; first column of the group
@@fg:
    add  r0, r2, #1
    cmp  r0, r3
    bcs  @@fret
    ldr  r1, [sp, #8]
    add  r1, r2
    lsl  r1, r1, #1
    ldr  r0, [sp, #0]
    add  r1, r0                    ; &map[column 0, top]
    ldrh r0, [r1]
    add  r0, #1
    strh r0, [r1, #2]              ; col1 top    = t+1
    add  r0, #2
    add  r1, #64
    strh r0, [r1, #2]              ; col1 bottom = t+3
    add  r2, #2
    cmp  r2, r3
    bcs  @@fret
    add  r0, #2
    strh r0, [r1, #4]              ; col2 bottom = t+5
    sub  r0, #1
    sub  r1, #64
    strh r0, [r1, #4]              ; col2 top    = t+4
    add  r2, #1
    b    @@fg
@@fret:
    bx   lr

; r0 = number of column groups covering r0 pixels (mode in [sp+16]; leaf, uses the caller's frame)
gceil:
    ldr  r1, [sp, #16]
    cmp  r1, #8
    bne  @@g12
    add  r0, #7
    lsr  r0, r0, #3
    bx   lr
@@g12:
    cmp  r1, #0x0C
    bne  @@g16
    add  r0, #23
    ldr  r1, =0xAAAB               ; / 24
    mul  r0, r1
    lsr  r0, r0, #20
    bx   lr
@@g16:
    add  r0, #15
    lsr  r0, r0, #4
    bx   lr

; r0 = palette bits | tile r4 (leaf)
palent:
    mov  r0, r7
    add  r0, #0x84
    ldr  r0, [r0]
    ldrh r0, [r0, #0x10]
    lsl  r0, r0, #12
    orr  r0, r4
    bx   lr

; fill r1 tiles starting at tile r0 with the background word [sp+28] (leaf, caller's frame)
fillbg:
    lsl  r0, r0, #5
    ldr  r2, [sp, #4]
    add  r0, r2
    lsl  r1, r1, #3                ; words
    ldr  r2, [sp, #28]
@@fl:
    str  r2, [r0]
    add  r0, #4
    sub  r1, #1
    bne  @@fl
    bx   lr

; r0 = color of glyph pixel (r4 = px, r5 = y), 0 = transparent (leaf, caller's frame)
getpix:
    ldr  r3, [sp, #16]             ; mode
    ldr  r2, [sp, #24]             ; English flag
    cmp  r3, #8
    beq  @@p8
    cmp  r2, #0
    bne  @@pen
    cmp  r3, #0x0C
    beq  @@p12jp
    ; Japanese 16x16: byte = glyph[((y >= 8) * 2 + (px >= 8)) * 8 + (y & 7)]
    mov  r0, #0
    cmp  r5, #8
    bcc  @@q1
    mov  r0, #16
@@q1:
    cmp  r4, #8
    bcc  @@q2
    add  r0, #8
@@q2:
    mov  r1, #7
    and  r1, r5
    add  r0, r1
    mov  r1, r11
    ldrb r0, [r1, r0]
    mov  r1, #7
    and  r1, r4
    b    @@pbit
@@p8:
    mov  r1, r11
    ldrb r0, [r1, r5]              ; row y
    mov  r1, r4
@@pbit:
    lsl  r0, r1                    ; bit (7 - r1) -> bit 7
    mov  r1, #0x80
    tst  r0, r1
    beq  @@pzero
    ldr  r0, [sp, #20]
    mov  r1, #15
    and  r0, r1                    ; text color
    bx   lr
@@pzero:
    mov  r0, #0
    bx   lr
@@p12jp:                           ; Japanese 12x12: cell rows 4-15 = glyph rows 0-11
    sub  r0, r5, #4
    bmi  @@pzero
    lsl  r1, r0, #1
    add  r0, r1
    lsl  r0, r0, #1                ; (y - 4) * 6
    b    @@pnib
@@pen:                             ; English 12x16 cell: row y
    lsl  r0, r5, #1
    add  r0, r5
    lsl  r0, r0, #1                ; y * 6
@@pnib:
    lsr  r1, r4, #1
    add  r0, r1
    mov  r1, r11
    ldrb r0, [r1, r0]
    mov  r1, #1
    tst  r4, r1
    beq  @@plo
    lsr  r0, r0, #4
@@plo:
    mov  r1, #15
    and  r0, r1
    cmp  r3, #0x0C
    bne  @@p16e
    cmp  r0, #2                    ; 12 px mode: the glyphs' background 2 is transparent; every other color keeps
    bne  @@pret                    ; its index (ink 15, the icons' colors)
    mov  r0, #0
@@pret:
    bx   lr
@@p16e:
    cmp  r0, #15                   ; 16x16 mode, English glyph: ink only, in the text color
    bne  @@pzero
    ldr  r0, [sp, #20]
    mov  r1, #15
    and  r0, r1
    bx   lr

bx_r3:
    bx   r3

; ---------------------------------------------------------------- duel text buffers (see the hooks above)
copy_term:                         ; r0 src, r1 dest, r2 terminator
    push {r4-r7, lr}
    mov  r4, r0
    mov  r5, r1
    lsl  r1, r2, #24
    lsr  r1, r1, #24
    ldr  r3, =0x08029419           ; original length function (bytes before the terminator, trailing blanks cut)
    bl   bx_r3
    lsl  r6, r0, #24
    lsr  r6, r6, #24
    b    copy_both

copy_cardname:                     ; r0 card id, r1 dest (the original 0x0801C998, then copy_both)
    push {r4-r7, lr}
    mov  r5, r1
    lsl  r0, r0, #16
    lsr  r0, r0, #16
    ldr  r1, =0x081376BC           ; ids 0-255
    cmp  r0, #0xFF
    bls  @@lo
    ldr  r1, =0x081383E8           ; ids 256-511
    sub  r0, #0xFF
    sub  r0, #1
@@lo:
    lsl  r0, r0, #2
    ldr  r4, [r1, r0]
    mov  r6, #0
@@len:
    ldrb r0, [r4, r6]
    cmp  r0, #0xFC
    beq  copy_both
    add  r6, #1
    b    @@len

copy_both:                         ; r4 src, r5 dest, r6 length
    ldr  r7, =NEW_CARD
    ldr  r1, =OLD_CARD
    cmp  r5, r1
    beq  @@alt
    ldr  r7, =NEW_MSG
    ldr  r1, =OLD_MSG
    cmp  r5, r1
    beq  @@alt
    ldr  r3, =0xFFFF               ; any other destination: copy as before
    b    @@main
@@alt:
    mov  r0, r7
    mov  r1, r4
    mov  r2, r6
    mov  r3, #127
    bl   copy_n
    mov  r3, #24
@@main:
    mov  r0, r5
    mov  r1, r4
    mov  r2, r6
    bl   copy_n
    pop  {r4-r7}
    pop  {r0}
    bx   r0

copy_n:                            ; r0 dest, r1 src, r2 length, r3 room: copy whole characters, add 0xFF
    push {r4-r6, lr}
    mov  r4, #0
@@loop:
    cmp  r4, r2
    bcs  @@end
    ldrb r5, [r1, r4]
    lsr  r6, r5, #4
    cmp  r6, #0xF                  ; 0xF0-0xFF lead byte: two-byte character
    beq  @@two
    mov  r6, #1
    b    @@room
@@two:
    mov  r6, #2
@@room:
    add  r6, r4, r6
    cmp  r6, r3
    bhi  @@end
    strb r5, [r0, r4]
    add  r4, #1
    cmp  r4, r6
    bcs  @@loop
    ldrb r5, [r1, r4]
    strb r5, [r0, r4]
    add  r4, #1
    b    @@loop
@@end:
    mov  r5, #0xFF
    strb r5, [r0, r4]
    pop  {r4-r6}
    pop  {r0}
    bx   r0

param_0C:
    mov  r0, #0x0C
    b    param_common
param_10:
    mov  r0, #0x10
    b    param_common
param_14:
    mov  r0, #0x14
param_common:                      ; as the original handlers, but an old duel buffer reads the new one
    ldr  r1, =STATE
    ldr  r0, [r1, r0]
    ldr  r2, =OLD_CARD
    cmp  r0, r2
    bne  @@msg
    ldr  r2, =NEW_CARD
    b    @@chk
@@msg:
    ldr  r2, =OLD_MSG
    cmp  r0, r2
    bne  @@set
    ldr  r2, =NEW_MSG
@@chk:                             ; r0 old buffer, r2 new buffer
    push {r1, r3, r4, lr}
    ldrb r3, [r2]                  ; never written (0 from the power-on clear: savestate from before this patch):
    cmp  r3, #0                    ; copy the old 25-byte field into it, at most 24 bytes + 0xFF
    bne  @@use
    mov  r4, r2
    mov  r1, r0
    mov  r2, #0
@@len:
    cmp  r2, #25
    bcs  @@cp
    ldrb r3, [r1, r2]
    cmp  r3, #0xFF
    beq  @@cp
    add  r2, #1
    b    @@len
@@cp:
    mov  r0, r4
    mov  r3, #24
    bl   copy_n
    mov  r2, r4
@@use:
    mov  r0, r2
    pop  {r1, r3, r4}
    pop  {r2}
    mov  lr, r2
@@set:
    str  r0, [r1, #0x78]
    mov  r0, #6
    str  r0, [r1, #0x30]
    mov  r0, #0
    str  r0, [r1, #0x4C]
    bx   lr

.pool


; ---------------------------------------------------------------- card names in the card lists (see the hook above)
; entered from 0x0802AF82 with the copier's frame still in place: r12 = source pointer after the last row, locals
; at sp: +0 dest pointer after the last row, +0x0C source stride (entries, 0 = width),
; +0x10 width, +0x14 rows, +0x24 step (+1 / -1), +0x2C entries copied per row
list_hook:
    mov  r0, r12
    push {r4-r7, lr}
    mov  r4, r8
    mov  r5, r9
    mov  r6, r10
    mov  r7, r11
    push {r4-r7}
    mov  r8, r0                    ; source end
    ldr  r0, [sp, #0x24 + 0x0C]    ; stride
    cmp  r0, #0
    bne  @@st
    ldr  r0, [sp, #0x24 + 0x10]
@@st:
    lsl  r0, r0, #1
    mov  r9, r0                    ; source bytes per row
    ldr  r4, [sp, #0x24 + 0x14]    ; rows left to undo (h .. 1)
@@row:
    cmp  r4, #0
    beq  @@done
    mov  r0, r9
    mul  r0, r4
    mov  r1, r8
    sub  r0, r1, r0                ; source row
    lsl  r1, r4, #6
    ldr  r2, [sp, #0x24 + 0x00]
    sub  r1, r2, r1                ; dest row
    ldr  r2, [sp, #0x24 + 0x2C]
    ldr  r3, [sp, #0x24 + 0x24]
    bl   list_row
    sub  r4, #1
    b    @@row
@@done:
    pop  {r4-r7}
    mov  r8, r4
    mov  r9, r5
    mov  r10, r6
    mov  r11, r7
    pop  {r4-r7}
    pop  {r3}
    mov  lr, r3
    add  sp, #0x30
    ; the copier's own epilogue (replaced at 0x0802AF82)
    pop  {r3, r4, r5}
    mov  r8, r3
    mov  r9, r4
    mov  r10, r5
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; entered from 0x0802B576: r7 = source + w*h*2 (without the index offset), r2 = dest after the last row; locals at
; sp: +4 rows, +0x10 width, +0x14 index offset (bytes)
list_hook2:
    mov  r0, r7
    mov  r1, r2
    push {r4-r7, lr}
    mov  r4, r8
    mov  r5, r9
    mov  r6, r10
    mov  r7, r11
    push {r4-r7}
    mov  r8, r0                    ; source end (without offset)
    mov  r9, r1                    ; dest end
    ldr  r4, [sp, #0x24 + 0x04]    ; rows left (h .. 1)
@@row:
    cmp  r4, #0
    beq  @@done
    ldr  r1, [sp, #0x24 + 0x10]
    lsl  r1, r1, #16
    lsr  r1, r1, #15               ; w * 2
    mul  r1, r4
    mov  r0, r8
    sub  r0, r0, r1
    ldr  r1, [sp, #0x24 + 0x14]
    add  r0, r1                    ; source row
    lsl  r1, r4, #6
    mov  r2, r9
    sub  r1, r2, r1                ; dest row
    ldr  r2, [sp, #0x24 + 0x10]
    lsl  r2, r2, #16
    lsr  r2, r2, #16
    mov  r3, #1
    bl   list_row
    sub  r4, #1
    b    @@row
@@done:
    pop  {r4-r7}
    mov  r8, r4
    mov  r9, r5
    mov  r10, r6
    mov  r11, r7
    pop  {r4-r7}
    pop  {r3}
    mov  lr, r3
    add  sp, #0x18                 ; the copier's own epilogue (replaced at 0x0802B576)
    pop  {r3, r4, r5}
    mov  r8, r3
    mov  r9, r4
    mov  r10, r5
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; r0 source row, r1 dest row, r2 entries copied, r3 step (+1 / -1 as a signed word)
list_row:
    push {r4-r7, lr}
    mov  r4, r8
    mov  r5, r9
    mov  r6, r10
    mov  r7, r11
    push {r4-r7}
    sub  sp, #16                   ; [0] slot pool pointer, [4] charblock, [8] card id, [12] dest row
    str  r1, [sp, #12]
    mov  r8, r0                    ; source row
    ldr  r6, =list_tabs
@@tab:
    ldr  r4, [r6]                  ; table base (0 = end)
    cmp  r4, #0
    bne  @@tab1
    b    @@ret
@@tab1:
    mov  r0, r8
    sub  r4, r0, r4                ; offset into the table
    bmi  @@tnext
    ldrh r5, [r6, #4]              ; stride
    ldr  r7, =LIST_CARDS
    mul  r7, r5
    cmp  r4, r7
    bcs  @@tnext
    mov  r0, #0
@@div:                             ; card index = offset / stride, r4 = offset in the record
    cmp  r4, r5
    bcc  @@divd
    sub  r4, r5
    add  r0, #1
    b    @@div
@@tnext:
    add  r6, #12
    b    @@tab
@@divd:
    ldrh r5, [r6, #8]              ; bytes of the record's name row
    cmp  r4, r5
    bcc  @@inrow
    b    @@ret                     ; another row of the record
@@inrow:
    ldrb r5, [r6, #11]             ; 1 = rows not in card-id order: id from list_a_ids
    cmp  r5, #0
    beq  @@inorder
    ldr  r5, =LAST_CARD            ; list A has 497 card rows; 497-499 are other lines (499 = the trade screen's
    cmp  r0, r5                    ; empty offer, a row of dashes): left as the game drew them
    bcc  @@arow
    b    @@ret
@@arow:
    ldr  r5, =list_a_ids
    lsl  r0, r0, #1
    ldrh r0, [r5, r0]
    b    @@idok
@@inorder:
    add  r0, #1                    ; card id
@@idok:
    ldr  r5, =LAST_CARD            ; records after the last card are blank in Japanese: no name (id 0 = "")
    cmp  r0, r5
    bls  @@idreal
    mov  r0, #0
@@idreal:
    ldrb r5, [r6, #10]             ; text source (1 = list_types)
    lsl  r5, r5, #12
    orr  r0, r5
    str  r0, [sp, #8]
    lsr  r4, r4, #1                ; first cell copied
    ldrb r5, [r6, #6]
    sub  r4, r5                    ; slot cell of it (negative: before the name)
    ldrb r5, [r6, #7]
    mov  r12, r5                   ; name cells
@@tab_ok:
    mov  r10, r4
    mov  r11, r2                   ; count
    lsl  r3, r3, #24
    asr  r3, r3, #24
    mov  r9, r3                    ; step
    ldr  r5, =BGTAB                ; the BG whose map holds the dest row
    mov  r6, #0
@@bg:
    ldr  r7, [r5, #4]              ; map base
    sub  r0, r1, r7
    bmi  @@nextbg
    ldr  r2, =0x800
    cmp  r0, r2
    bcc  @@found
@@nextbg:
    add  r5, #8
    add  r6, #1
    cmp  r6, #4
    bcc  @@bg
    b    @@ret
@@found:
    ldr  r7, [r5, #0]
    str  r7, [sp, #4]              ; charblock
    lsl  r2, r0, #26
    lsr  r2, r2, #27               ; map column of the row's first cell
    lsr  r0, r0, #6                ; map row
    cmp  r2, #16                   ; slot = (row / 2) mod 11, or for a row starting at column >= 16 (row + 5) mod 11:
    bcs  @@right                   ; the trade screen (0x0805591E) shows two lists side by side on one BG, columns
    lsr  r0, r0, #1                ; 1 and 16, map rows 4 / 7 / 10 / 13 / 16: slots 2 3 5 6 8 left, 9 1 4 7 10 right
    b    @@mod
@@right:
    add  r0, #5
@@mod:
    cmp  r0, #11
    bcc  @@slot
    sub  r0, #11
    b    @@mod
@@slot:
    lsl  r2, r0, #1
    add  r2, r0
    lsl  r2, r2, #2                ; slot * 12
    ldr  r0, =list_pool
    add  r0, r2
    str  r0, [sp, #0]
    mov  r8, r0                    ; point the name cells at the slot tiles
    mov  r7, #0                    ; any name cell
    mov  r4, #0                    ; k
@@cell:
    cmp  r4, r11
    bcs  @@cells_done
    mov  r0, r9
    mul  r0, r4
    add  r0, r10                   ; slot cell
    cmp  r0, r12
    bcs  @@cnext                   ; (unsigned: also cells before the name)
    mov  r1, r8
    ldrb r1, [r1, r0]              ; slot tile
    mov  r0, r9
    mul  r0, r4
    lsl  r0, r0, #1
    ldr  r2, [sp, #12]
    add  r2, r0                    ; dest entry
    ldrh r0, [r2]
    lsr  r0, r0, #12
    lsl  r0, r0, #12
    orr  r0, r1
    strh r0, [r2]
    mov  r7, #1
@@cnext:
    add  r4, #1
    b    @@cell
@@cells_done:
    cmp  r7, #0
    beq  @@ret
    ldr  r5, [sp, #4]              ; clear the 12 slot tiles to the background (colour 2)
    mov  r4, #0
@@clr:
    mov  r1, r8
    ldrb r1, [r1, r4]
    lsl  r1, r1, #5
    add  r1, r5
    ldr  r2, =0x22222222
    mov  r3, #8
@@clw:
    str  r2, [r1]
    add  r1, #4
    sub  r3, #1
    bne  @@clw
    add  r4, #1
    cmp  r4, #12
    bcc  @@clr
    ldr  r0, [sp, #8]              ; the card's English short name, or its list_types text
    lsr  r1, r0, #12
    beq  @@short
    lsl  r0, r0, #20
    lsr  r0, r0, #19               ; id * 2
    ldr  r1, =list_types
    ldrh r6, [r1, r0]
    add  r6, r1
    b    @@got
@@short:
    ldr  r1, =MASTER
    mov  r2, #0xFF
    cmp  r0, r2
    bhi  @@hi
    ldr  r1, [r1, #12]             ; slot 3: bank 1376BC (ids 0-255)
    b    @@tb
@@hi:
    ldr  r1, [r1, #16]             ; slot 4: bank 1383E8 (ids 256-511)
    sub  r0, #0xFF
    sub  r0, #1
@@tb:
    lsl  r0, r0, #2
    ldr  r6, [r1, r0]              ; string
@@got:
    mov  r7, #1                    ; pen x
@@ch:
    ldrb r0, [r6]
    add  r6, #1
    cmp  r0, #0xF0
    bne  @@nolit
    ldrb r0, [r6]
    add  r6, #1
    b    @@draw
@@nolit:
    cmp  r0, #0xF0
    bcs  @@ret                     ; FC / FF / other control: end
@@draw:
    cmp  r0, #0x20
    bcc  @@ch                      ; full-width space etc.: nothing
    cmp  r0, #0x80
    bcs  @@ch
    ldr  r1, =en_widths8
    ldrb r1, [r1, r0]
    cmp  r1, #0
    beq  @@ch
    mov  r10, r1                   ; width
    ldr  r2, =en_vwf8
    lsl  r0, r0, #3
    add  r2, r0
    mov  r11, r2                   ; glyph rows
    mov  r5, #0                    ; y
@@gy:
    mov  r2, r11
    ldrb r3, [r2, r5]
    mov  r4, #0                    ; px
@@gx:
    cmp  r4, r10
    bcs  @@gynext
    mov  r0, #0x80
    lsr  r0, r4
    tst  r3, r0
    beq  @@gxnext
    add  r0, r7, r4                ; X
    cmp  r0, #96
    bcs  @@gxnext
    push {r3}
    lsr  r1, r0, #3
    mov  r2, r8
    ldrb r1, [r2, r1]              ; tile
    lsl  r1, r1, #5
    ldr  r2, [sp, #4 + 4]
    add  r1, r2
    lsl  r2, r5, #2
    add  r1, r2
    mov  r2, #7
    and  r2, r0
    lsr  r3, r2, #2
    lsl  r3, r3, #1
    add  r1, r3                    ; halfword address
    mov  r3, #3
    and  r3, r0
    lsl  r3, r3, #2                ; nibble shift
    ldrh r2, [r1]
    mov  r0, #15
    lsl  r0, r3
    orr  r2, r0
    strh r2, [r1]
    pop  {r3}
@@gxnext:
    add  r4, #1
    b    @@gx
@@gynext:
    add  r5, #1
    cmp  r5, #8
    bcc  @@gy
    add  r7, r10
    b    @@ch
@@ret:
    add  sp, #16
    pop  {r4-r7}
    mov  r8, r4
    mov  r9, r5
    mov  r10, r6
    mov  r11, r7
    pop  {r4-r7}
    pop  {r0}
    bx   r0
.pool

.align 4
list_tabs:                         ; base, stride, first name cell, name cells, bytes of the name row, text source,
                                   ; id map (list A is sorted by set / civilization, not by card id)
    .word LIST_TABLE
    .halfword 0x40
    .byte 3, 12
    .halfword 0x20
    .byte 0, 0
    .word LIST_A
    .halfword 0x2C
    .byte 0, 10
    .halfword 0x16
    .byte 0, 1
    .word LIST_C
    .halfword 0x36
    .byte 4, 12
    .halfword 0x36
    .byte 1, 0
    .word LIST_D
    .halfword 0x36
    .byte 4, 12
    .halfword 0x36
    .byte 0, 0
    .word 0
.align 4
list_types:                        ; table C text: race or spell name per card id (tools/listtype.py)
    .incbin "../build/list_c.bin"
.align 4
list_a_ids:                        ; card id of each list A row (tools/listtype.py)
    .incbin "../build/list_c_a.bin"
.align 4
list_pool:                         ; 11 slots x 12 tiles: the list font's kana tiles (0x0B-0x9C) except the 4 of じゅもん
    .incbin "../build/list_pool.bin"

.align 4
default_name:                      ; 8 characters, space padded (lowercase = the codes 0x61-0x7A)
    .ascii "Shobu   "
default_deck:                      ; deck name (8 chars), FF, trump-card message (18 chars), FF
    .ascii "My Deck ", 0xFF, "My trump card!!   ", 0xFF
.align 4
en_widths:
    .incbin "../build/en_widths.bin"
.align 4
en_widths8:
    .incbin "../build/en_widths8.bin"
.align 4
en_vwf8:
    .incbin "../build/en_vwf8.bin"
.align 4
en_font8:
    .incbin "../build/en_font8.bin"
.align 4
en_font:
    .incbin "../build/en_font.bin"

; Deck Library records: bounded names / comments (see tools/decklib.py)
.include "../build/decklib.asm"

; password match index: an English entry (79-157) -> its original (0-78); r12 = index (0 for a wrong password),
; out: r7 = index << 16, r4 = index, r0 = index << 16 (as the replaced instructions left them)
.align 2
pw_map:
    mov  r4, r12
    lsl  r4, r4, #16
    asr  r4, r4, #16
    cmp  r4, #79
    blt  @@pm_orig
    sub  r4, #79
    mov  r12, r4
    ldr  r0, =0x02019E2E           ; the matched index the loop stored
    strb r4, [r0]
@@pm_orig:
    lsl  r0, r4, #16
    add  r7, r0, #0
    ldr  r1, =0x080368FD
    bx   r1
.pool

; the password table (tools/pwtable.py)
.include "../build/pwtable.asm"

.if . > VWF_AREA + 0x10000
.error "VWF area overflow"
.endif
.close
