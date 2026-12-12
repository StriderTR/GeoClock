import ti99emu as E
class CPUG(E.CPU):
    def __init__(s, image, grom, base=0x6000):
        super().__init__(image, base)
        s.grom = bytearray(65536); s.grom[0x6000:0x6000+len(grom)] = grom
        s.gaddr = 0; s.gsecond = False
    def rb(s, a):
        a &= 0xFFFF
        if 0x9800 <= a < 0x9C00:
            if a & 2: return (s.gaddr >> 8) & 255
            v = s.grom[s.gaddr]; s.gaddr = (s.gaddr & 0xE000) | ((s.gaddr + 1) & 0x1FFF); s.gsecond = False; return v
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
