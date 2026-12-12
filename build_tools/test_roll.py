from test_term import *
def roll(datestr, secs, zone_presses=0, zkey='Z'):
    c = mk()
    seq = [ord(zkey)]*zone_presses + [ord(ch) for ch in datestr] + [13]
    ks, f = keys_for(seq); c.keys = ks
    c.run_frames(f + 5)
    f0 = c.frame; c.nextframe  # note commit resets FRMS; measure from here
    t0 = [var(c,n) for n in ('YR','MON','DAY','HR','MIN','SEC')]
    c.run_frames(secs*60)
    t1 = [var(c,n) for n in ('YR','MON','DAY','HR','MIN','SEC')]
    print(datestr, t0, '->', t1, ' (+%ds)' % secs)
roll('2602282359', 70)        # non-leap Feb 28 -> Mar 1
roll('2802282359', 70)        # leap year -> Feb 29
roll('2812312359', 70)        # year rollover
roll('2606302359', 70)        # 30-day month
roll('2601011200', 125)       # minute/hour counting
roll('2601010030', 5, 8, 'X') # zone +4h, local 00:30 Jan 1 => UTC Dec 31 20:30 (prev year)
