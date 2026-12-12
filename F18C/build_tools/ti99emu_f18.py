"""F18A-class VDP + GROM model, written from the PICO9918/F18A programmer's reference."""
from PIL import Image
import ti99emu as E

TI = [(0,0,0),(0,0,0),(33,200,66),(94,220,120),(84,85,237),(125,118,252),(212,82,77),(66,235,245),
      (252,85,84),(255,121,120),(212,193,84),(230,206,128),(33,176,59),(201,91,186),(204,204,204),(255,255,255)]

class VDPF18(E.VDP):
    def __init__(s):
        super().__init__()
        s.reg = [0]*64; s.unlock_n = 0; s.unlocked = False
        s.pal = [((c[0]>>4)<<8)|((c[1]>>4)<<4)|(c[2]>>4) for c in TI] + [0]*48
        s.pal_idx = 0; s.pal_hi = None; s.log = []
    def wr_addr(s, b):
        if not s.second: s.lo = b; s.second = True; return
        s.second = False
        if b & 0x80:
            r = b & 0x3F if s.unlocked else b & 7
            v = s.lo
            if (b & 0x3F) == 57:
                if (v & 0xFC) == 0x1C:
                    s.unlock_n += 1
                    if s.unlock_n >= 2: s.unlocked = True
                    if not s.unlocked: s.reg[1] = v     # on first write a stock VDP would alias R1
                return
            s.unlock_n = 0
            s.reg[r] = v
            if r == 7: s.bd_hist.append(v & 15)
            if r == 47: s.pal_idx = v & 63; s.pal_hi = None
            if r == 50 and v & 0x80: s.unlocked = False; s.reg = [0]*64
        else:
            s.addr = ((b & 0x3F) << 8) | s.lo
            if not (b & 0x40):
                s.buf = s.ram[s.addr]; s.addr = (s.addr + 1) & 0x3FFF
    def wr_data(s, b):
        s.second = False
        if s.reg[47] & 0x80:                      # palette data port mode
            if s.pal_hi is None: s.pal_hi = b
            else:
                if s.pal_idx < 64: s.pal[s.pal_idx] = ((s.pal_hi & 15) << 8) | b
                s.pal_hi = None
                if s.reg[47] & 0x40:
                    s.pal_idx += 1
                    if s.pal_idx > 63: s.reg[47] &= 0x7F
                else: s.reg[47] &= 0x7F
            return
        s.ram[s.addr] = b; s.addr = (s.addr + 1) & 0x3FFF
    def rd_status(s):
        sel = s.reg[15] & 15
        s.second = False; s.reg[47] &= 0x7F; s.pal_hi = None
        if sel == 1 and s.unlocked: return 0xE0
        if sel == 0:
            v = s.status; s.status &= 0x1F; return v
        return 0
    def rgb(s, idx):
        w = s.pal[idx & 63]; return (((w >> 8) & 15) * 17, ((w >> 4) & 15) * 17, (w & 15) * 17)
    def render(s, scale=3):
        r = s.reg; rows = 30 if r[49] & 0x40 else 24; H = rows * 8
        bd = s.rgb(r[7] & 15)
        pix = [[bd] * 256 for _ in range(H)]
        if not (r[1] & 0x40): return Image.new('RGB', (256*scale, H*scale), bd)
        # BML
        if r[31] & 0x80 and (r[1] & 0x40):
            base = r[32] << 6; w = r[35] or 256; stride = (w + 3) >> 2; hgt = r[36]; top = r[34]; x0 = r[33]
            pal = (r[31] & 15) << 2; trans = r[31] & 0x20
            for row in range(hgt):
                y = top + row
                if y >= H: break
                for x in range(w):
                    byte = s.ram[(base + row*stride + (x >> 2)) & 0x3FFF]
                    v = (byte >> (6 - 2*(x & 3))) & 3
                    if trans and v == 0: continue
                    if x0 + x < 256: pix[y][x0 + x] = s.rgb(pal | v)
        def tiles(nbase, cbase, palsel):
            pb = (r[4] & 7) << 11
            for ty in range(rows):
                for tx in range(32):
                    n = s.ram[(nbase + ty*32 + tx) & 0x3FFF]
                    col = s.ram[(cbase + (n >> 3)) & 0x3FFF]
                    fg, bg = col >> 4, col & 15
                    for yy in range(8):
                        pat = s.ram[(pb + n*8 + yy) & 0x3FFF]
                        for xx in range(8):
                            idx = fg if pat & (0x80 >> xx) else bg
                            if idx: pix[ty*8+yy][tx*8+xx] = s.rgb((palsel << 4) | idx)
        tiles((r[2] & 15) << 10, r[3] << 6, r[24] & 3)
        # sprites (8x8), under TL2
        sat = (r[5] & 0x7F) << 7; spt = (r[6] & 7) << 11; pal = (r[24] >> 4) & 3
        n_spr = r[51] if rows == 30 else 32
        spr = []
        for i in range(min(32, n_spr)):
            y = s.ram[sat+i*4]
            if rows == 24 and y == 0xD0: break
            spr.append((s.ram[sat+i*4], s.ram[sat+i*4+1], s.ram[sat+i*4+2], s.ram[sat+i*4+3]))
        for (y, x, n, c) in reversed(spr):
            if y > 0xE0: y -= 256
            if c & 0x80: x -= 32
            col = c & 15
            if col == 0: continue
            for yy in range(8):
                bits = s.ram[spt + n*8 + yy]
                for xx in range(8):
                    if bits & (0x80 >> xx):
                        X, Y = x + xx, y + 1 + yy
                        if 0 <= X < 256 and 0 <= Y < H: pix[Y][X] = s.rgb((pal << 4) | col)
        if r[49] & 0x80: tiles((r[10] & 15) << 10, r[11] << 6, (r[24] >> 2) & 3)
        img = Image.new('RGB', (256, H))
        img.putdata([p for row in pix for p in row])
        return img.resize((256*scale, H*scale), Image.NEAREST)

class CPUF18(E.CPU):
    def __init__(s, image, grom, base=0x6000):
        super().__init__(image, base)
        s.vdp = VDPF18(); s.grom = bytearray(65536)
        s.grom[0x6000:0x6000+len(grom)] = grom
        s.gaddr = 0; s.gsecond = False; s.grom_reads = 0
    def rb(s, a):
        a &= 0xFFFF
        if 0x9800 <= a < 0x9C00:
            if a & 2: return (s.gaddr >> 8) & 255
            v = s.grom[s.gaddr]; s.gaddr = (s.gaddr & 0xE000) | ((s.gaddr + 1) & 0x1FFF); s.gsecond = False
            s.grom_reads += 1; return v
        return super().rb(a)
    def wb(s, a, v):
        a &= 0xFFFF
        if 0x9C00 <= a < 0xA000:
            if a & 2:
                if not s.gsecond: s.gaddr = (s.gaddr & 0x00FF) | (v << 8); s.gsecond = True
                else: s.gaddr = (s.gaddr & 0xFF00) | v; s.gsecond = False
            return
        super().wb(a, v)
    def rw(s, a):
        if 0x9800 <= (a & 0xFFFE) < 0x9C00: return s.rb(a) << 8
        return super().rw(a)
    def ww(s, a, v):
        if 0x9C00 <= (a & 0xFFFE) < 0xA000: return s.wb(a, v >> 8)
        super().ww(a, v)
