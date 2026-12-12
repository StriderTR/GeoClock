#!/usr/bin/env python3
"""Minimal TMS9900 + TMS9918A(Graphics II) emulator for testing GeoClock."""
from PIL import Image

PAL = [(0,0,0,0),(0,0,0),(33,200,66),(94,220,120),(84,85,237),(125,118,252),(212,82,77),(66,235,245),
       (252,85,84),(255,121,120),(212,193,84),(230,206,128),(33,176,59),(201,91,186),(204,204,204),(255,255,255)]
PAL[0] = (0,0,0)

class VDP:
    def __init__(s):
        s.ram = bytearray(16384); s.reg = [0]*8; s.addr = 0; s.second = False; s.lo = 0
        s.status = 0; s.writemode = False; s.buf = 0; s.bd_hist = []
    def wr_addr(s, b):
        if not s.second: s.lo = b; s.second = True
        else:
            s.second = False
            if b & 0x80:
                s.reg[b & 7] = s.lo
                if (b & 7) == 7: s.bd_hist.append(s.lo & 15)
            else:
                s.addr = ((b & 0x3F) << 8) | s.lo; s.writemode = bool(b & 0x40)
                if not s.writemode:
                    s.buf = s.ram[s.addr]; s.addr = (s.addr + 1) & 0x3FFF
    def wr_data(s, b):
        s.second = False
        s.ram[s.addr] = b; s.addr = (s.addr + 1) & 0x3FFF
    def rd_data(s):
        s.second = False
        v = s.buf; s.buf = s.ram[s.addr]; s.addr = (s.addr + 1) & 0x3FFF; return v
    def rd_status(s):
        v = s.status; s.status &= 0x1F; s.second = False; return v
    def render(s, scale=3):
        r = s.reg; img = Image.new('RGB', (256, 192), PAL[r[7] & 15])
        px = img.load()
        nb = (r[2] & 15) << 10; cb = 0x2000 if r[3] & 0x80 else 0; pb = 0x2000 if r[4] & 4 else 0
        if r[1] & 0x40:
            for y in range(192):
                for cx in range(32):
                    t = s.ram[nb + (y >> 3) * 32 + cx]
                    third = (y >> 3) >> 3
                    a = third * 2048 + t * 8 + (y & 7)
                    pat = s.ram[pb + a]; col = s.ram[cb + a]
                    fg, bg = PAL[col >> 4], PAL[col & 15]
                    if (col >> 4) == 0: fg = PAL[r[7] & 15]
                    if (col & 15) == 0: bg = PAL[r[7] & 15]
                    for b in range(8):
                        px[cx*8+b, y] = fg if pat & (0x80 >> b) else bg
            sat = (r[5] & 0x7F) << 7; spt = (r[6] & 7) << 11
            big = r[1] & 2; mag = r[1] & 1
            sprites = []
            for i in range(32):
                y = s.ram[sat + i*4]
                if y == 0xD0: break
                sprites.append((i, y, s.ram[sat+i*4+1], s.ram[sat+i*4+2], s.ram[sat+i*4+3]))
            for (i, y, x, n, c) in reversed(sprites):
                if y > 0xE0: y -= 256
                if c & 0x80: x -= 32
                col = c & 15
                if col == 0: continue
                size = 16 if big else 8
                if big: n &= 0xFC
                for yy in range(size):
                    for xx in range(size):
                        q = n*8 + (yy if xx < 8 else yy + 8) if big else n*8 + yy
                        if big: q = n*8 + yy + (16 if xx >= 8 else 0)
                        bits = s.ram[spt + q]
                        if bits & (0x80 >> (xx & 7)):
                            X, Y = x + xx, y + 1 + yy
                            if 0 <= X < 256 and 0 <= Y < 192: px[X, Y] = PAL[col]
        return img.resize((256*scale, 192*scale), Image.NEAREST)

KB = ["= \r     ", ".LO92SWX", ",KIE3DEC".replace("E3","83"), "MJU74FRV", "NHY65GTB", "/;P01AQZ"]
KB[2] = ",KI83DEC"
KEYMAP = {}
for _c, _s in enumerate(KB):
    for _r, _ch in enumerate(_s):
        if _ch != ' ' or (_c, _r) == (0, 1): KEYMAP[_ch] = (_c, _r)
KEYMAP[' '] = (0, 1); KEYMAP['\r'] = (0, 2)
FCTN = (0, 4)
SPECIAL = {1: [FCTN, KEYMAP['7']], 8: [FCTN, KEYMAP['S']], 9: [FCTN, KEYMAP['D']], 10: [FCTN, KEYMAP['X']], 11: [FCTN, KEYMAP['E']],
           15: [FCTN, KEYMAP['9']], 16: [FCTN, KEYMAP['=']]}
def code_to_matrix(code):
    if code in SPECIAL: return SPECIAL[code]
    if code == 13: return [KEYMAP['\r']]
    return [KEYMAP[chr(code)]]

class CPU:
    CYC_FRAME = 50000
    def __init__(s, image, base=0x6000):
        s.m = bytearray(65536); s.vdp = VDP()
        s.m[base:base+len(image)] = image
        s.m[0:4] = bytes([0x83,0xE0,0x00,0x24])           # reset vector
        s.m[0x0E:0x12] = bytes([0x83,0xE0,0x00,0x40])     # KSCAN vector (hooked)
        s.pc = 0; s.wp = 0x83E0; s.st = 0; s.cycles = 0; s.nextframe = s.CYC_FRAME
        s.frame = 0; s.keys = []; s.curkey = 0xFF; s.rom = (base, base+len(image))
        s.kbcol = 0; s.sound = []; s.ie_gated = False; s.cru = {}; s.card = None; s.card_base = 0x1100; s.halt = False; s.trace_bad = None; s.quit = False
    # --- memory
    def rb(s, a):
        a &= 0xFFFF
        if 0x8800 <= a < 0x8C00:
            if a & 2 == 0: return s.vdp.rd_data()
            return s.vdp.rd_status()
        if 0x4000 <= a < 0x6000:
            return s.card[a-0x4000] if (s.card and s.cru.get(s.card_base)) else 0
        return s.m[a]
    def wb(s, a, v):
        a &= 0xFFFF; v &= 255
        if 0x8400 <= a < 0x8800: s.sound.append(v); return
        if 0x8C00 <= a < 0x9000:
            if a & 2: s.vdp.wr_addr(v)
            else: s.vdp.wr_data(v)
            return
        if 0x6000 <= a < 0x8000 or a < 0x2000: return
        s.m[a] = v
    def rw(s, a):
        a &= 0xFFFE
        if 0x8800 <= a < 0x8C00: return (s.rb(a) << 8)
        if 0x4000 <= a < 0x6000:
            return (s.rb(a) << 8) | s.rb(a+1)
        return (s.m[a] << 8) | s.m[a+1]
    def ww(s, a, v):
        a &= 0xFFFE
        if 0x8C00 <= a < 0x9000: s.wb(a, v >> 8); return
        if 0x6000 <= a < 0x8000 or a < 0x2000: return
        s.m[a] = (v >> 8) & 255; s.m[a+1] = v & 255
    def fetch(s):
        w = s.rw(s.pc); s.pc = (s.pc + 2) & 0xFFFF; return w
    def R(s, n): return s.rw(s.wp + 2*n)
    def setR(s, n, v): s.ww(s.wp + 2*n, v & 0xFFFF)
    # --- operands: returns effective address (reg mode -> workspace address)
    def ea(s, mode, reg, byte):
        if mode == 0: return (s.wp + 2*reg) & 0xFFFF
        if mode == 1: return s.R(reg)
        if mode == 2:
            w = s.fetch()
            return (w + (s.R(reg) if reg else 0)) & 0xFFFF
        a = s.R(reg); s.setR(reg, a + (1 if byte else 2)); return a
    # --- flags
    def lae(s, v, byte=False):
        s.st &= ~0xE000
        if byte:
            v &= 255
            if v: s.st |= 0x8000
            if 0 < v < 128: s.st |= 0x4000
            if v == 0: s.st |= 0x2000
            if bin(v).count('1') & 1: s.st |= 0x0400
        else:
            v &= 0xFFFF
            if v: s.st |= 0x8000
            if 0 < v < 0x8000: s.st |= 0x4000
            if v == 0: s.st |= 0x2000
    def cmpflags(s, a, b, byte=False):
        if byte: sa = a if a < 128 else a - 256; sb = b if b < 128 else b - 256
        else: sa = a if a < 0x8000 else a - 0x10000; sb = b if b < 0x8000 else b - 0x10000
        s.st &= ~0xE000
        if a > b: s.st |= 0x8000
        if sa > sb: s.st |= 0x4000
        if a == b: s.st |= 0x2000
    def add(s, a, b, byte=False):
        m = 0xFF if byte else 0xFFFF; top = 0x80 if byte else 0x8000
        r = a + b; res = r & m
        s.lae(res, byte)
        s.st &= ~0x1800
        if r > m: s.st |= 0x1000
        if (~(a ^ b) & (a ^ res)) & top: s.st |= 0x0800
        return res
    def sub(s, d, sv, byte=False):  # d - sv
        m = 0xFF if byte else 0xFFFF; top = 0x80 if byte else 0x8000
        res = (d - sv) & m
        s.lae(res, byte)
        s.st &= ~0x1800
        if d >= sv: s.st |= 0x1000
        if ((sv ^ d) & (d ^ res)) & top: s.st |= 0x0800
        return res
    def jcond(s, k):
        L = s.st & 0x8000; A = s.st & 0x4000; E = s.st & 0x2000; C = s.st & 0x1000; O = s.st & 0x0800; P = s.st & 0x0400
        return {0: True, 1: (not A) and (not E), 2: (not L) or E, 3: bool(E), 4: bool(L) or bool(E), 5: bool(A),
                6: not E, 7: not C, 8: bool(C), 9: not O, 10: (not L) and (not E), 11: bool(L) and (not E), 12: bool(P)}[k]
    def kscan(s):
        s.curkey = 0xFF
        for (f0, f1, code) in s.keys:
            if f0 <= s.frame < f1: s.curkey = code
        s.m[0x8375] = s.curkey
    def step(s):
        pc0 = s.pc
        op = s.fetch(); s.cycles += 20
        if op >= 0x4000:
            code = op & 0xE000; byte = bool(op & 0x1000)
            sm, sr, dm, dr = (op >> 4) & 3, op & 15, (op >> 10) & 3, (op >> 6) & 15
            sa = s.ea(sm, sr, byte); da = s.ea(dm, dr, byte)
            sv = s.rb(sa) if byte else s.rw(sa)
            if code == 0x8000:
                dv = s.rb(da) if byte else s.rw(da); s.cmpflags(sv, dv, byte)
                if byte: s.st = (s.st & ~0x0400) | (0x0400 if bin(sv).count('1') & 1 else 0)
                return
            if code == 0xC000:
                s.lae(sv, byte)
                (s.wb(da, sv) if byte else s.ww(da, sv)); return
            dv = s.rb(da) if byte else s.rw(da)
            if code == 0xA000: r = s.add(dv, sv, byte)
            elif code == 0x6000: r = s.sub(dv, sv, byte)
            elif code == 0xE000: r = dv | sv; s.lae(r, byte)
            else: r = dv & ~sv; s.lae(r, byte)
            (s.wb(da, r) if byte else s.ww(da, r)); return
        if op >= 0x2000:
            code = op & 0xFC00; sm, sr, d = (op >> 4) & 3, op & 15, (op >> 6) & 15
            if code in (0x3000, 0x3400):
                cnt = (op >> 6) & 15 or 16
                byte = cnt <= 8
                sa = s.ea(sm, sr, byte)
                if code == 0x3000:
                    v = s.rb(sa) if byte else s.rw(sa)
                    if s.R(12) == 0x24: s.kbcol = v & 7
                else:
                    v = 0xFF
                    if s.R(12) == 0x06:
                        v = 0xFF
                        for (f0, f1, k) in s.keys:
                            if f0 <= s.frame < f1:
                                for (c_, r_) in code_to_matrix(k):
                                    if c_ == s.kbcol: v &= ~(1 << r_)
                    (s.wb(sa, v) if byte else s.ww(sa, v))
                    s.lae(v, byte)
                return
            sa = s.ea(sm, sr, False); sv = s.rw(sa)
            if code == 0x3800:
                p = sv * s.R(d); s.setR(d, p >> 16); s.setR(d+1, p & 0xFFFF); s.cycles += 40; return
            if code == 0x3C00:
                hi = s.R(d)
                if sv <= hi: s.st |= 0x0800; return
                n = (hi << 16) | s.R(d+1); s.st &= ~0x0800
                s.setR(d, n // sv); s.setR(d+1, n % sv); s.cycles += 100; return
            if code == 0x2800: r = s.R(d) ^ sv; s.setR(d, r); s.lae(r); return
            if code == 0x2000: dv = s.R(d); s.st = (s.st & ~0x2000) | (0x2000 if (dv & sv) == sv else 0); return
            if code == 0x2400: dv = s.R(d); s.st = (s.st & ~0x2000) | (0x2000 if (dv & sv) == 0 else 0); return
            raise RuntimeError('unsupported op %04X at %04X' % (op, pc0))
        if op >= 0x1000:
            k = (op >> 8) & 15
            if k in (13, 14):
                d = op & 255
                if d == 0: s.cru[s.R(12)] = (k == 13)
                return
            if k >= 13: raise RuntimeError('CRU bit op at %04X' % pc0)
            if s.jcond(k):
                d = op & 255; d = d - 256 if d > 127 else d
                s.pc = (s.pc + 2*d) & 0xFFFF
            return
        if op >= 0x0800:
            t = op & 0xFF00; c = (op >> 4) & 15; r = op & 15
            if c == 0:
                c = s.R(0) & 15
                if c == 0: c = 16
            v = s.R(r)
            if t == 0x0800:
                sv = v - 0x10000 if v & 0x8000 else v
                res = (sv >> c) & 0xFFFF; cy = (sv >> (c-1)) & 1
            elif t == 0x0900:
                res = (v >> c) & 0xFFFF; cy = (v >> (c-1)) & 1
            elif t == 0x0A00:
                res = (v << c) & 0xFFFF; cy = ((v << c) >> 16) & 1
                sgn = v & 0x8000; ov = 0
                for i in range(1, c+1):
                    if ((v << i) & 0x8000) != sgn: ov = 1
                s.st = (s.st & ~0x0800) | (0x0800 if ov else 0)
            else:
                cc = c % 16; res = ((v >> cc) | (v << (16 - cc))) & 0xFFFF; cy = (res >> 15) & 1
            s.setR(r, res); s.lae(res); s.st = (s.st & ~0x1000) | (0x1000 if cy else 0)
            s.cycles += 2*c; return
        if op >= 0x0400:
            t = op & 0xFFC0; sm, sr = (op >> 4) & 3, op & 15
            a = s.ea(sm, sr, False)
            if t == 0x0400:   # BLWP
                if a == 0x000E: s.kscan(); return
                nw = s.rw(a); npc = s.rw(a + 2); ow, opc, ost = s.wp, s.pc, s.st
                s.wp = nw; s.setR(13, ow); s.setR(14, opc); s.setR(15, ost); s.pc = npc
                if a == 0x0000 or nw == 0x83E0 and npc == 0x0024: s.quit = True
                return
            if t == 0x0440: s.pc = a; return
            if t == 0x0680: s.setR(11, s.pc); s.pc = a; return
            if t == 0x04C0: s.ww(a, 0); return
            if t == 0x0700: s.ww(a, 0xFFFF); return
            v = s.rw(a)
            if t == 0x0500: r = s.sub(0, v)
            elif t == 0x0540: r = (~v) & 0xFFFF; s.lae(r)
            elif t == 0x0580: r = s.add(v, 1)
            elif t == 0x05C0: r = s.add(v, 2)
            elif t == 0x0600: r = s.sub(v, 1)
            elif t == 0x0640: r = s.sub(v, 2)
            elif t == 0x06C0: r = ((v & 0xFF) << 8) | (v >> 8)
            else: raise RuntimeError('unsupported op %04X at %04X' % (op, pc0))
            s.ww(a, r); return
        # 0x0000-0x03FF
        t = op & 0xFFE0; r = op & 15
        if t == 0x0200: v = s.fetch(); s.setR(r, v); s.lae(v); return
        if t == 0x0220: v = s.fetch(); s.setR(r, s.add(s.R(r), v)); return
        if t == 0x0240: v = s.fetch(); x = s.R(r) & v; s.setR(r, x); s.lae(x); return
        if t == 0x0260: v = s.fetch(); x = s.R(r) | v; s.setR(r, x); s.lae(x); return
        if t == 0x0280: v = s.fetch(); s.cmpflags(s.R(r), v); return
        if t == 0x02E0: s.wp = s.fetch(); return
        if t == 0x0300: s.fetch(); return
        if t == 0x02A0: s.setR(r, s.wp); return
        if t == 0x02C0: s.setR(r, s.st); return
        if op == 0x0380:
            s.st = s.R(15); s.pc = s.R(14); s.wp = s.R(13); return
        raise RuntimeError('unsupported op %04X at %04X' % (op, pc0))
    def run_frames(s, n, maxpc_check=True):
        end = s.frame + n
        while s.frame < end and not s.quit:
            s.step()
            if s.cycles >= s.nextframe:
                s.nextframe += s.CYC_FRAME; s.frame += 1
                if not s.ie_gated or (s.vdp.reg[1] & 0x20): s.vdp.status |= 0x80
            if not (0x6000 <= s.pc < 0x8000 or 0x8300 <= s.pc < 0x8400 or s.pc < 0x2000 or 0x4000 <= s.pc < 0x6000):
                raise RuntimeError('PC wandered to %04X' % s.pc)
