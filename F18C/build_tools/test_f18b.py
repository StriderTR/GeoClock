import sys
import tms9900asm as A
from run_f18 import *
from ti99emu import code_to_matrix
dsr_out, dsyms = A.assemble(open('fakedsr.a99').read())
DSRIMG = bytearray(A.to_image(dsr_out, base=0x4000))
def card(text):
    c = mk(); img = bytearray(DSRIMG); t = text.encode()
    img[dsyms['CLKTXT']-0x4000:dsyms['CLKTXT']-0x4000+len(t)] = t; img[dsyms['CLKLEN']-0x4000] = len(t)
    c.card = img; c.card_ref = img; return c
def S(c): 
    z = c.rw(syms['ZONE']); z = z-65536 if z>32767 else z
    return dict(utc=[var(c,n) for n in ('YR','MON','DAY','HR','MIN','SEC')], zone=z, CLKST=c.rw(syms['CLKST']), ENTN=c.rw(syms['ENTN']), home=(var(c,'HOMEX'),var(c,'HOMEY')))
def press(c, code, hold=4, gap=30):
    f0 = c.frame+2; c.keys = [(f0,f0+hold,code)]; c.run_frames(hold+gap)
if __name__ == '__main__':
    print('1 PPEB sync at boot   :', S((lambda c:(c.run_frames(520),c)[1])(card('5,11/14/26,18:42:07'))))
    print('2 no PPEB card        :', S((lambda c:(c.run_frames(520),c)[1])(mk())))
    c = mk(); c.run_frames(520)
    for ch in '2611141200': press(c, ord(ch))
    press(c, 13, gap=60); print('3 typed 2611141200    :', S(c))
    h0 = S(c)['home']
    for _ in range(12): press(c, 9, hold=3, gap=3)
    for _ in range(8): press(c, 10, hold=3, gap=3)
    print('4 FCTN+D x12, FCTN+X x8: home', h0, '->', S(c)['home'])
    c = card('5,11/14/26,18:42:07'); c.run_frames(520)
    for _ in range(6): press(c, ord('Z'), gap=120)
    print('5 zone UTC-6 (resync) :', S(c))
    press(c, 16, gap=20); print('6 FCTN+= quit flagged :', c.quit)
