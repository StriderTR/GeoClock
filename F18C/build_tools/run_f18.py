import json
from ti99emu_f18 import CPUF18
rom = open('GEOCLOCKF18C.bin','rb').read(); grom = open('GEOCLOCKF18G.bin','rb').read()
syms = json.load(open('syms_f18.json'))
def mk(rom_=rom, grom_=grom):
    c = CPUF18(rom_, grom_); c.m[0x6000:0x6000+len(rom_)] = rom_
    c.pc = syms['START']; c.wp = 0x83E0; return c
def var(c, n): return c.rw(syms[n])
if __name__ == '__main__':
    import sys
    c = mk()
    inv = sorted((v,k) for k,v in syms.items() if 0x6000<=v<0x8000)
    def where(pc):
        b=None
        for v,k in inv:
            if v<=pc: b=k
        return b
    try:
        for n in range(30):
            c.run_frames(30)
            if c.vdp.reg[1] & 0x40: break
        print('frames', c.frame, 'display on', bool(c.vdp.reg[1]&0x40), 'pc', where(c.pc), 'border history', c.vdp.bd_hist)
    except Exception as e:
        print('ERR', e, where(c.pc), 'border', c.vdp.bd_hist)
    c.run_frames(60)
    c.vdp.render().save('f18_shot1.png')
    print('unlocked', c.vdp.unlocked, 'palette 32..35', [hex(p) for p in c.vdp.pal[32:36]])
