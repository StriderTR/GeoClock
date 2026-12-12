"""usage: python3 test_skip.py <GeoClock folder> orig|manual|f18|alt [new|old]"""
import sys, os, re, json
root, which = os.path.abspath(sys.argv[1]), sys.argv[2]
old = len(sys.argv) > 3 and sys.argv[3] == 'old'
f18 = which in ('f18', 'alt')
d = root + ('/F18C/build_tools' if f18 else '/build_tools')
os.chdir(d); sys.path.insert(0, d)
import tms9900asm as A
if f18:
    import run_f18 as H
    from ti99emu_f18 import CPUF18
    rom = open('GEOCLOCKF18%sC.bin' % ('ALT' if which == 'alt' else ''), 'rb').read()
    grom = open('GEOCLOCKF18G.bin', 'rb').read(); syms = H.syms
    mk = lambda: H.mk(rom, grom)
else:
    import runtest as H
    syms = H.syms
    if which == 'manual':
        img = open('GEOCLOCK-MANUALC.bin', 'rb').read(); H.img = img
    mk = H.mk
src = open('fakedsr.a99').read()
def build(s):
    o, sy = A.assemble(s); return bytearray(A.to_image(o, base=0x4000)), sy
takes80, ds = build(src)
assert src.count("       CI R6,>50\n") == 1
wants0, _ = build(src.replace("       CI R6,>50\n", "       CI R6,>00\n"))
never, _ = build(src.replace("       CI R6,>50\n", "       CI R6,>77\n"))
a = src.index('ENTP   MOV'); b = src.index('DONE   INCT'); 
silent, _ = build(src[:a] + 'ENTP   JMP ENTP\n' + src[b:])
P = F = 0
def ok(name, cond, extra=''):
    global P, F
    if cond: P += 1
    else: F += 1
    print(('  pass ' if cond else '  FAIL ') + name + (('   ' + str(extra)) if extra != '' else ''))
def new(card):
    c = mk(); c.card = bytearray(card) if card is not None else None; c.reqs = []
    st = c.step
    def step():
        if c.pc == syms['DSRCAL']: c.reqs.append((c.vdp.ram[0x3C00], c.vdp.ram[0x3C04]))
        return st()
    c.step = step; c.keys = []
    return c
V = lambda c, n: c.rw(syms[n])
def tm(c): return [V(c, n) for n in ('YR', 'MON', 'DAY', 'HR', 'MIN')]
def press(c, code, hold=8, after=60):
    c.keys = [(c.frame + 2, c.frame + 2 + hold, code)]; c.run_frames(hold + after)
def alive(c):
    press(c, ord('T')); r = V(c, 'ENTN') == 0
    press(c, 15); return r and V(c, 'ENTN') == 0xFFFF
BOOT = 600
def boot(card, held=None, hold_to=BOOT - 60):
    c = new(card)
    if held is not None: c.keys = [(0, hold_to, held)]
    c.run_frames(BOOT); return c
auto = which != 'manual'

print('normal start, device takes record length 80')
c = boot(takes80)
if auto: ok('time set from the clock', V(c, 'CLKST') == 2 and tm(c)[:4] == [26, 11, 14, 18], tm(c))
else:
    ok('no request at start (manual edition)', c.reqs == [])
    press(c, ord('S'), after=200); ok('S gets the time', V(c, 'CLKST') == 2, tm(c))
ok('one OPEN, with 80, then read and close', c.reqs == [(0, 80), (2, 80), (1, 80)], c.reqs)

if not old:
    print('device that only takes record length 0')
    c = boot(wants0)
    if not auto: press(c, ord('S'), after=200)
    ok('time set by the backup request', V(c, 'CLKST') == 2 and tm(c)[:4] == [26, 11, 14, 18], (V(c, 'CLKST'), tm(c)))
    ok('80 first, then 0', [r for r in c.reqs[:2]] == [(0, 80), (0, 0)] and len(c.reqs) == 4, c.reqs)
    ok('keys work', alive(c))
    print('device that refuses both')
    c = boot(never)
    if not auto: press(c, ord('S'), after=100)
    ok('error 10 reported, no hang', V(c, 'CLKST') == 10, V(c, 'CLKST'))
    ok('exactly two tries per attempt', c.reqs[:2] == [(0, 80), (0, 0)], c.reqs[:6])
    n = len(c.reqs); c.run_frames(600)
    ok('later retries are also pairs', len(c.reqs) % 2 == 0, len(c.reqs))
    ok('keys work', alive(c))
print('no clock card at all')
c = boot(None)
ok('status as before', V(c, 'CLKST') == (3 if auto else 0), V(c, 'CLKST'))
ok('keys work', alive(c))

print('silent device, SPACE not held')
c = new(silent); c.run_frames(BOOT)
if not auto: press(c, ord('S'), after=100)
ok('locks up inside the device (expected)', 0x4000 <= c.pc < 0x6000, hex(c.pc))

if not old:
    for label, card in (('silent device', silent), ('working device', takes80)):
        print(label + ', SPACE held at start')
        c = boot(card, 32)
        ok('manual status, no request', V(c, 'CLKST') == 0 and c.reqs == [], (V(c, 'CLKST'), c.reqs))
        ok('keys work', alive(c))
        for ch in 'SUZXU': press(c, ord(ch), after=90)
        press(c, ord('S'), after=400)
        ok('S U Z X never touch the device', c.reqs == [] and V(c, 'CLKST') == 0, (V(c, 'CLKST'), c.reqs))
        press(c, ord('T'))
        for ch in '2612241800': press(c, ord(ch), hold=4, after=8)
        press(c, 13, after=60)
        ok('typed time accepted', V(c, 'ENTN') == 0xFFFF and V(c, 'MON') == 12 and V(c, 'DAY') in (24, 25), tm(c))
        c.ww(syms['FLAGS'], c.rw(syms['FLAGS']) | 8); c.run_frames(60)       # a forced resync
        c.ww(syms['MIN'], 59); c.ww(syms['SEC'], 58); c.run_frames(600)       # across the hour
        ok('forced and hourly resync stay off', c.reqs == [] and alive(c), c.reqs)
    print('SPACE held a long time (still down on the clock screen)')
    c = new(silent); c.keys = [(0, 1500, 32)]; c.run_frames(1600)
    ok('harmless, keys work after release', c.reqs == [] and alive(c))
    print('some other key held at start')
    c = boot(takes80, ord('B'))
    if auto: ok('clock still read', V(c, 'CLKST') == 2, V(c, 'CLKST'))

print('held arrows')
out = []
for code in (9, 11):
    c = boot(takes80)
    x, y = V(c, 'HOMEX'), V(c, 'HOMEY')
    c.keys = [(c.frame + 2, c.frame + 122, code)]; c.run_frames(180)
    out.append((V(c, 'HOMEX') - x, V(c, 'HOMEY') - y))
print('  MOVE', out)
ok('cursor repeats while held', abs(out[0][0]) > 10 and abs(out[1][1]) > 10, out)
print('passes %d  failures %d' % (P, F))
