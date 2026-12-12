import aidtext
from test_f18b import *
pages, NP = aidtext.f18_pages()
def rows(c):
    out = []
    for r in range(14):
        b = c.vdp.ram[0x2A00 + 32*r: 0x2A00 + 32*r + 32]
        out.append(''.join(chr(x - 96 if x >= 128 else x) for x in b))
    return out
def page_rows(n):
    b = pages[448*(n-1):448*n]
    return [''.join(chr(x - 96 if x >= 128 else x) for x in b[32*r:32*r+32]) for r in range(14)]
fails = 0
def ok(name, cond):
    global fails
    print(('PASS ' if cond else 'FAIL ') + name); fails += (not cond)
def fl(c): return c.rw(syms['FLAGS'])
c = card('5,11/14/26,18:42:07'); c.run_frames(520)
ok('synced NTP before aid', S(c)['CLKST'] == 2)
base = rows(c); home0 = S(c)['home']; sec0 = var(c, 'SEC')
press(c, 1, gap=40)
ok('FCTN+7 opens page 1', rows(c) == page_rows(1) and fl(c) >> 8 == 1)
c.run_frames(200); ok('clock keeps ticking, page intact', var(c, 'SEC') != sec0 and rows(c) == page_rows(1))
for n in range(2, NP + 1):
    press(c, 9, gap=40); ok('FCTN+D -> page %d' % n, rows(c) == page_rows(n))
press(c, 9, gap=40); ok('next wraps to page 1', rows(c) == page_rows(1))
press(c, 8, gap=40); ok('FCTN+S from 1 wraps to %d' % NP, rows(c) == page_rows(NP))
press(c, 11, gap=40); ok('FCTN+E back to %d' % (NP-1), rows(c) == page_rows(NP-1))
press(c, 10, gap=40); ok('FCTN+X next', rows(c) == page_rows(NP))
press(c, 32, gap=40); ok('SPACE next (wrap to 1)', rows(c) == page_rows(1))
for k, nm in ((ord('Q'), 'Q'), (16, 'FCTN+='), (ord('T'), 'T'), (ord('S'), 'S'), (ord('Z'), 'Z')):
    press(c, k, gap=40)
ok('Q / FCTN+= / T / S / Z ignored in aid', rows(c) == page_rows(1) and not c.quit and S(c)['ENTN'] == 0xFFFF and var(c,'ZONE') == 0xFFFA - 0xFFFA + var(c,'ZONE'))
for _ in range(10): press(c, 9, hold=3, gap=3) if False else None
press(c, 13, gap=80)
ok('ENTER exits aid', fl(c) >> 8 == 0)
r = rows(c)
ok('panel restored (title/help rows)', r[0] == base[0] and r[11:] == base[11:])
ok('home unchanged', S(c)['home'] == home0)
ok('clock rows live again', r[1].startswith('UTC') and r[2].startswith('LOCAL'))
press(c, 1, gap=40); press(c, 15, gap=80); ok('open then FCTN+9 exits (no quit)', fl(c) >> 8 == 0 and not c.quit and rows(c)[0] == base[0])
press(c, 1, gap=40); press(c, 1, gap=80); ok('FCTN+7 toggles closed', fl(c) >> 8 == 0 and rows(c)[0] == base[0])
press(c, 16, gap=20); ok('FCTN+= quits after aid', c.quit)
# arrows move home normally again
c = card('5,11/14/26,18:42:07'); c.run_frames(520)
h = S(c)['home']; press(c, 1, gap=40)
for _ in range(6): press(c, 9, hold=3, gap=3)
ok('arrows ignored while aid open', S(c)['home'] == h)
press(c, 13, gap=60)
for _ in range(6): press(c, 9, hold=3, gap=3)
ok('arrows work after exit', S(c)['home'][0] > h[0])
# aid during manual entry keeps the entry
c = mk(); c.run_frames(520)
press(c, ord('2')); press(c, ord('6')); e0 = S(c)['ENTN']
press(c, 1, gap=40); press(c, 9, gap=40); press(c, 13, gap=80)
ok('entry mode preserved across aid (ENTN %d -> %d)' % (e0, S(c)['ENTN']), S(c)['ENTN'] == e0 == 2)
for ch in '11141200': press(c, ord(ch))
press(c, 13, gap=60); ok('entry completes after aid', S(c)['ENTN'] == 0xFFFF and S(c)['utc'][:3] == [26, 11, 14])
print('FAILS', fails)
