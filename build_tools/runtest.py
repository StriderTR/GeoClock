import sys, json
from ti99emu import CPU
img = open('GEOCLOCKC.bin','rb').read()
syms = json.load(open('syms.json'))
def mk():
    c = CPU(img); c.m[0x6000:0x6000+len(img)] = img
    c.pc = syms['START']; c.wp = 0x83E0; return c
def var(c, n): return c.rw(syms[n])
if __name__ == '__main__':
    c = mk()
    c.run_frames(60)
    print('frames', c.frame, 'pc %04X' % c.pc, 'ENTN', var(c,'ENTN'))
    c.vdp.render().save('shot1.png')
