import sys, json
import aidtext, tms9900asm as A
from grom_cpu import CPUG
from ti99emu import code_to_matrix
img = open(sys.argv[1] if len(sys.argv) > 1 else 'GEOCLOCKC.bin', 'rb').read(); grom = open('GEOCLOCKG.bin', 'rb').read()
syms = json.load(open('syms.json'))
pages, NP = aidtext.orig_pages()
dsr_out, dsyms = A.assemble(open('fakedsr.a99').read()); DSRIMG = bytearray(A.to_image(dsr_out, base=0x4000))
FONT = img[syms['FONT'] - 0x6000: syms['FONT'] - 0x6000 + 728]
def mk(text=None):
    c = CPUG(img, grom); c.m[0x6000:0x6000+len(img)] = img; c.pc = syms['START']; c.wp = 0x83E0
    if text:
        d = bytearray(DSRIMG); t = text.encode()
        d[dsyms['CLKTXT']-0x4000:dsyms['CLKTXT']-0x4000+len(t)] = t; d[dsyms['CLKLEN']-0x4000] = len(t); c.card = d; c.card_ref = d
    return c
def var(c, n): return c.rw(syms[n])
def press(c, code, hold=4, gap=30):
    f0 = c.frame + 2; c.keys = [(f0, f0 + hold, code)]; c.run_frames(hold + gap)
def screen(c):
    out = []
    for i in range(256):
        g = bytes(c.vdp.ram[0x1000 + i*8: 0x1000 + i*8 + 8])
        ch = [k for k in range(95) if FONT[k*8:k*8+8] == g]
        out.append(chr(32 + ch[0]) if ch else '?')
    s = ''.join(out); return [s[i:i+32] for i in range(0, 256, 32)]
def page_rows(n):
    b = pages[256*(n-1):256*n].decode(); return [b[i:i+32] for i in range(0, 256, 32)]
fails = 0
def ok(name, cond):
    global fails
    print(('PASS ' if cond else 'FAIL ') + name); fails += (not cond)
def fl(c): return c.rw(syms['FLAGS'])
def colors(c): return [c.vdp.ram[0x3000 + r*256] for r in range(8)]
c = mk('5,11/14/26,18:42:07'); c.run_frames(520)
ok('synced NTP before aid', var(c, 'CLKST') == 2)
base = screen(c); col0 = colors(c); home0 = (var(c, 'HOMEX'), var(c, 'HOMEY')); sec0 = var(c, 'SEC')
print(base[0]); print(base[1])
press(c, 1, gap=60)
ok('FCTN+7 opens page 1', screen(c) == page_rows(1) and fl(c) >> 8 == 1)
c.run_frames(200); ok('clock keeps ticking, page intact', var(c, 'SEC') != sec0 and screen(c) == page_rows(1))
for n in range(2, NP + 1):
    press(c, 9, gap=40); ok('FCTN+D -> page %d' % n, screen(c) == page_rows(n))
press(c, 9, gap=40); ok('next wraps to page 1', screen(c) == page_rows(1))
press(c, 8, gap=40); ok('FCTN+S from 1 wraps to %d' % NP, screen(c) == page_rows(NP))
press(c, 11, gap=40); ok('FCTN+E back', screen(c) == page_rows(NP-1))
press(c, 10, gap=40); ok('FCTN+X next', screen(c) == page_rows(NP))
press(c, 32, gap=40); ok('SPACE next (wrap to 1)', screen(c) == page_rows(1))
for k in (ord('Q'), 16, ord('T'), ord('S'), ord('Z')): press(c, k, gap=40)
ok('Q / FCTN+= / T / S / Z ignored', screen(c) == page_rows(1) and not c.quit and var(c, 'ENTN') == 0xFFFF)
press(c, 13, gap=100)
ok('ENTER exits aid', fl(c) >> 8 == 0)
r = screen(c)
ok('panel restored', r[0] == base[0] and r[6:] == base[6:] and colors(c) == col0)
ok('clock rows live', r[1].startswith('UTC') and r[2].startswith('LOCAL'))
ok('home unchanged', (var(c, 'HOMEX'), var(c, 'HOMEY')) == home0)
press(c, 1, gap=40); press(c, 15, gap=100); ok('open then FCTN+9 exits (no quit)', fl(c) >> 8 == 0 and not c.quit and screen(c)[0] == base[0])
press(c, 1, gap=40); press(c, 1, gap=100); ok('FCTN+7 toggles closed', fl(c) >> 8 == 0 and screen(c)[0] == base[0])
press(c, 16, gap=20); ok('FCTN+= quits after aid', c.quit)
c = mk('5,11/14/26,18:42:07'); c.run_frames(520)
h = var(c, 'HOMEX'); press(c, 1, gap=40)
for _ in range(6): press(c, 9, hold=3, gap=3)
ok('arrows ignored while aid open', var(c, 'HOMEX') == h)
press(c, 13, gap=60)
for _ in range(6): press(c, 9, hold=3, gap=3)
ok('arrows work after exit', var(c, 'HOMEX') != h)
c = mk(); c.run_frames(520)
press(c, ord('2')); press(c, ord('6')); e0 = c.rw(syms['ENTN'])
press(c, 1, gap=40); press(c, 9, gap=40); press(c, 13, gap=100)
ok('entry mode preserved across aid (%d -> %d)' % (e0, c.rw(syms['ENTN'])), c.rw(syms['ENTN']) == e0 == 2)
for ch in '11141200': press(c, ord(ch))
press(c, 13, gap=60); ok('entry completes after aid', c.rw(syms['ENTN']) == 0xFFFF and [var(c, n) for n in ('YR', 'MON', 'DAY')] == [26, 11, 14])
print('FAILS', fails)
