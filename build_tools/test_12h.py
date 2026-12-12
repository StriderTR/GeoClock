import sys, json
mode = sys.argv[1]; sys.argv = sys.argv[:1]
if mode == 'f18':
    from test_f18b import *
    def rows(c): 
        return [''.join(chr(x - 96 if x >= 128 else x) for x in c.vdp.ram[0x2A00+32*r:0x2A00+32*r+32]) for r in range(14)]
    mkc = lambda: card('5,11/14/26,18:42:07')
    def V(c, n): return var(c, n)
else:
    import test_aid_orig as T
    from test_aid_orig import *
    import gendata
    FNT = bytes(gendata.font_bytes())
    def rows(c):
        out = []
        for i in range(256):
            g = bytes(c.vdp.ram[0x1000+i*8:0x1000+i*8+8]); k = [k for k in range(91) if FNT[k*8:k*8+8] == g]
            out.append(chr(32+k[0]) if k else '?')
        s = ''.join(out); return [s[i:i+32] for i in range(0, 256, 32)]
    mkc = lambda: T.mk('5,11/14/26,18:42:07')
    def V(c, n): return T.var(c, n)
fails = 0
def ok(n, cond):
    global fails; print(('PASS ' if cond else 'FAIL ') + n); fails += (not cond)
def press(c, code, hold=4, gap=40):
    f0 = c.frame + 2; c.keys = [(f0, f0+hold, code)]; c.run_frames(hold+gap)
c = mkc(); c.run_frames(520)
r = rows(c); print(r[1].strip(), '|', r[2].strip())
ok('24h default', r[2].startswith('LOCAL 2026-11-14 18:42') and r[1].rstrip('\x00 ').endswith(':%02d' % V(c, 'SEC')) or r[2].startswith('LOCAL 2026-11-14 18:42'))
press(c, ord('H')); r = rows(c); print(r[1].strip(), '|', r[2].strip())
ok('H -> 12h UTC line 06:42 PM', r[1].startswith('UTC   2026-11-14 06:42') and r[1].rstrip('\x00 ').endswith('PM'))
ok('LOCAL line 06:42 PM', r[2].startswith('LOCAL 2026-11-14 06:42') and r[2].rstrip('\x00 ').endswith('PM'))
press(c, ord('H')); r = rows(c); print(r[1].strip(), '|', r[2].strip())
ok('H again -> 24h, no stale PM', r[2].startswith('LOCAL 2026-11-14 18:42') and r[2].rstrip('\x00 ').endswith(('0','1','2','3','4','5','6','7','8','9')) and 'PM' not in r[1]+r[2])
press(c, ord('H'))
for hh, exp in ((0, '12:'), (1,'01:'), (11,'11:'), (12,'12:'), (13,'01:'), (23,'11:')):
    c.ww(syms['HR'] if mode=='f18' else T.syms['HR'], hh); c.ww((syms if mode=='f18' else T.syms)['MIN'], 5)
    c.ww((syms if mode=='f18' else T.syms)['FLAGS'], c.rw((syms if mode=='f18' else T.syms)['FLAGS']) | 2); c.run_frames(30)
    r = rows(c); suf = 'AM' if hh < 12 else 'PM'
    ok('hour %d -> %s%s' % (hh, exp, suf), r[2][17:20] == exp and r[2].rstrip('\x00 ').endswith(suf))
# persists through aid
press(c, 1); press(c, 13, gap=80); r = rows(c); ok('12h survives aid', 'M' in r[2][22:])
press(c, ord('H')); press(c, 16, gap=20); ok('quit ok', c.quit)
print('FAILS', fails)
