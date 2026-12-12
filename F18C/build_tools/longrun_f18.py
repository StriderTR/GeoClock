import datetime, sys, re
import tms9900asm as A
from run_f18 import mk, var, syms
dsr_out, dsyms = A.assemble(open('fakedsr.a99').read())
DSRIMG = bytearray(A.to_image(dsr_out, base=0x4000))
UTC0 = datetime.timezone.utc
def local_text(dt_utc, zone_halfhours):
    l = dt_utc + datetime.timedelta(minutes=30*zone_halfhours)
    return '%d,%02d/%02d/%02d,%02d:%02d:%02d' % ((l.weekday()+1)%7+1, l.month, l.day, l.year%100, l.hour, l.minute, l.second)
def set_clock(c, text):
    t = text.encode(); off = dsyms['CLKTXT'] - 0x4000
    c.card[off:off+len(t)] = t; c.card[dsyms['CLKLEN']-0x4000] = len(t)
def rd_utc(c): return [var(c,n) for n in ('YR','MON','DAY','HR','MIN','SEC')]
def row_text(c, r):
    # bitmap text rows are not readable as chars; decode via utc/local variables instead
    return None
def to_dt(f): return datetime.datetime(2000+f[0], f[1], f[2], f[3], f[4], f[5], tzinfo=UTC0)
def patch_rt(c, name):
    a = syms[name]; saved = bytes(c.m[a:a+2]); c.m[a] = 0x04; c.m[a+1] = 0x5B; return saved
def unpatch(c, name, saved):
    a = syms[name]; c.m[a:a+2] = saved
def run(hours, zone_hh, use_ppeb, glitch=None, seed_time=(26,11,14,18,0,0), show=True):
    c = mk()
    if use_ppeb:
        img = bytearray(DSRIMG); c.card = img
    true = datetime.datetime(2000+seed_time[0], *seed_time[1:], tzinfo=UTC0)
    if use_ppeb: set_clock(c, local_text(true, zone_hh))
    c.run_frames(520)
    # leave entry mode / start from known state
    for n, v in zip(('YR','MON','DAY','HR','MIN','SEC'), seed_time): c.ww(syms[n], v)
    c.ww(syms['ZONE'], zone_hh & 0xFFFF); c.ww(syms['ENTN'], 0xFFFF); c.ww(syms['FRMS'], 0)
    c.ww(syms['CLKST'], 2 if use_ppeb else 0)
    c.run_frames(5)
    sD = patch_rt(c, 'DTIME'); sR = patch_rt(c, "BMLUPD"); sU = patch_rt(c, 'UPDSPR')
    # unwind: ROM write protection in the emulator ignores writes to >6000, so patch via direct memory
    problems = []; hist = []; run.hist = hist
    restarts = 0
    def advance(secs):
        nonlocal true
        while secs > 0:
            step = min(400, secs); secs -= step
            true += datetime.timedelta(seconds=step)
            c.ww(syms['FRMS'], c.rw(syms['FRMS']) + 60*step)
            for _ in range(400):
                c.run_frames(1)
                f = c.rw(syms['FRMS']); f = f-65536 if f>32767 else f
                if f < 60: break
    for h in range(hours):
        sod = true.minute*60 + true.second
        secs = 3600 - sod if sod else 3600
        advance(secs - 1)                                 # all but the last second of the hour
        if use_ppeb:                                      # the device clock now reads the top of the hour
            t_next = true + datetime.timedelta(seconds=1)
            txt = local_text(t_next, zone_hh)
            if glitch:
                alt = glitch(h, t_next, zone_hh)
                if alt is not None: txt = alt
            set_clock(c, txt)
        advance(1)                                        # tick over the hour -> hourly resync runs
        c.run_frames(60)
        got = to_dt(rd_utc(c)); err = (got - true).total_seconds()
        zone_now = c.rw(syms['ZONE']); zone_now = zone_now-65536 if zone_now>32767 else zone_now
        hist.append((h+1, c.rw(syms['CLKST']), err))
        if abs(err) > 3 or zone_now != zone_hh:
            problems.append((h+1, true.isoformat(), 'UTC var error %+.0fs' % err, 'zone', zone_now, 'CLKST', c.rw(syms['CLKST'])))
        true += datetime.timedelta(seconds=1)            # the 60 frames above = 1 s of real time
    return problems
if __name__ == '__main__':
    mode = sys.argv[1]; hrs = int(sys.argv[2])
    if mode == 'ppeb':  p = run(hrs, -12, True)
    elif mode == 'manual': p = run(hrs, -12, False)
    elif mode == 'glitch': p = run(hrs, -12, True, glitch=lambda h,t,z: local_text(t,0) if h % 7 == 3 else None)
    print(mode, hrs, 'hours simulated;', len(p), 'problems'); [print(' ', x) for x in p[:8]]
