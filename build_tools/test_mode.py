import sys, datetime
import tms9900asm as A
which = sys.argv[1]
if which == 'orig': from runtest import mk, var, syms
else: from run_f18 import mk, var, syms
dsr_out, dsyms = A.assemble(open('fakedsr.a99').read())
DSR = bytearray(A.to_image(dsr_out, base=0x4000))
UTC0 = datetime.timezone.utc
T0 = datetime.datetime(2026, 11, 22, 23, 4, 0, tzinfo=UTC0)      # true UTC at emulator frame 0 (17:04 CST)
st = {'devutc': False}
def true_now(c): return T0 + datetime.timedelta(seconds=c.frame / 60.0)
def text(dt, off_h):
    l = dt + datetime.timedelta(hours=off_h)
    return '%d,%02d/%02d/%02d,%02d:%02d:%02d' % ((l.weekday()+1)%7+1, l.month, l.day, l.year%100, l.hour, l.minute, l.second)
def dev(c):                                                        # what the PicoPEB would report right now
    t = text(true_now(c), 0 if st['devutc'] else -6).encode(); o = dsyms['CLKTXT'] - 0x4000
    c.card[o:o+len(t)] = t; c.card[dsyms['CLKLEN']-0x4000] = len(t)
def row(f): return datetime.datetime(2000+f[0], f[1], f[2], f[3], f[4], f[5], tzinfo=UTC0) if 1 <= f[1] <= 12 else None
import re
def screen_row(c, r):
    base = 0x2800 + r*32; out = ''
    for i in range(32):
        v = c.vdp.ram[base+i]; out += chr(v if 32 <= v < 123 else (v-96 if 128 <= v < 192 else 32))
    return out
def parse(c, r):
    m = re.search(r'(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d):(\d\d)', screen_row(c, r))
    return [int(m.group(1))-2000] + [int(m.group(i)) for i in range(2, 7)] if m else [0, 0, 0, 0, 0, 0]
if which == 'orig':
    def utc(c): return [var(c,n) for n in ('YR','MON','DAY','HR','MIN','SEC')]
    def loc(c): return [c.rw(0x8320+2*i) for i in range(6)]
else:
    def utc(c): return parse(c, 17)      # what is actually shown on the UTC row
    def loc(c): return parse(c, 18)      # ... and on the LOCAL row
def md(c): return 'UTC-mode' if c.rw(syms['FLAGS']) & 16 else 'local-mode'
def press(c, code, gap=170):
    dev(c); f0 = c.frame + 2; c.keys = [(f0, f0+4, code)]; c.run_frames(4 + gap)
def newc(devutc):
    st['devutc'] = devutc; c = mk(); c.card = bytearray(DSR); dev(c); c.run_frames(540); return c
ok_all = True
def check(c, label, tol=20):
    global ok_all
    zone = c.rw(syms['ZONE']); zone = zone - 65536 if zone > 32767 else zone
    u = row(utc(c)); l = row(loc(c)); w = true_now(c)
    eu = (u - w).total_seconds() if u else 1e9
    el = (l - (w + datetime.timedelta(minutes=30*zone))).total_seconds() if l else 1e9
    good = abs(eu) <= tol and abs(el) <= tol
    ok_all &= good
    print('  %-44s zone %+.1fh  UTC err %+5.0fs  LOCAL err %+5.0fs  %s CLKST=%d  %s' % (label, zone/2.0, eu, el, md(c), c.rw(syms['CLKST']), 'OK' if good else '*** WRONG'))
print('=== %s: your incident ===' % which)
c = newc(False)
for _ in range(6): press(c, ord('Z'), gap=130)
check(c, 'launch (PicoPEB local) + zone -6')
st['devutc'] = True                                                    # PicoPEB silently switches to UTC
dev(c); c.ww(syms['FLAGS'], c.rw(syms['FLAGS']) | 8); c.run_frames(200)  # the hourly resync
check(c, 'hourly resync, PicoPEB now reports UTC')
press(c, ord('S')); check(c, 'S pressed, PicoPEB still UTC (was the bug)')
st['devutc'] = False
dev(c); c.ww(syms['FLAGS'], c.rw(syms['FLAGS']) | 8); c.run_frames(200)
check(c, 'hourly resync, PicoPEB back to local')
print('=== %s: relaunch after the PicoPEB flipped to UTC ===' % which)
c = newc(True)
for _ in range(6): press(c, ord('Z'), gap=130)
u = row(utc(c)); print('  after zone -6 (assumes local):  UTC err %+.0fs  (expected ~ +21600: the oddity you saw)' % (u - true_now(c)).total_seconds())
press(c, ord('U'), gap=230); check(c, 'after pressing U (device reports UTC)')
press(c, ord('X'), gap=230); check(c, 'zone changed +1h (UTC must not move)')
press(c, ord('Z'), gap=230); check(c, 'zone back to -6 (UTC mode)')
print('RESULT:', 'ALL OK' if ok_all else 'FAILURES')
