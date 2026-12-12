import tms9900asm as A
from runtest import mk, var, syms
dsr_out, dsyms = A.assemble(open('fakedsr.a99').read())
DSRIMG = bytearray(A.to_image(dsr_out, base=0x4000))
def card(text, card_on=True):
    c = mk()
    img = bytearray(DSRIMG)
    t = text.encode()
    off = dsyms['CLKTXT'] - 0x4000
    img[off:off+len(t)] = t
    img[dsyms['CLKLEN'] - 0x4000] = len(t)
    c.card = img if card_on else None
    c.card_ref = img; c.dsyms = dsyms
    return c
def settext(c, text):
    t = text.encode(); off = dsyms['CLKTXT'] - 0x4000
    c.card_ref[off:off+len(t)] = t; c.card_ref[dsyms['CLKLEN']-0x4000] = len(t)
def state(c):
    return dict(utc=[var(c,n) for n in ('YR','MON','DAY','HR','MIN','SEC')], zone=c.rw(syms['ZONE']) - (65536 if c.rw(syms['ZONE'])>32767 else 0),
                CLKST=c.rw(syms['CLKST']), ENTN=c.rw(syms['ENTN']))
if __name__ == '__main__':
    print('1 good US format      ', state((lambda c:(c.run_frames(500),c)[1])(card('5,11/14/26,18:42:07'))))
    print('2 AU format DD/MM/YY  ', state((lambda c:(c.run_frames(500),c)[1])(card('5,14/11/26,18:42:07'))))
    print('3 no DSR card         ', state((lambda c:(c.run_frames(500),c)[1])(card('x', card_on=False))))
    print('4 unsynced (1970)     ', state((lambda c:(c.run_frames(500),c)[1])(card('4,01/01/70,00:00:00'))))
    c = card('4,01/01/70,00:00:00'); c.run_frames(500)
    settext(c, '5,11/14/26,09:00:00'); c.run_frames(60*6)
    print('5 becomes valid later ', state(c))
    # 6 zone change re-syncs from clock
    from test_term import keys_for
    c = card('5,11/14/26,18:42:07'); c.run_frames(450)
    ks, f = keys_for([ord('Z')]*6, start=c.frame+10); c.keys = ks
    c.run_frames(f - c.frame + 200)
    print('6 zone -6h resync     ', state(c))
    c.vdp.render().save('shot6.png')
