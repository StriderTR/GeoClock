import math, datetime
from run_f18 import *
import gendata_f18 as D
def settime(c, y, mo, d, h, mi):
    for n, v in (('YR',y),('MON',mo),('DAY',d),('HR',h),('MIN',mi),('SEC',0)): c.ww(syms[n], v)
    c.ww(syms['ENTN'], 0xFFFF)                    # leave entry mode
    c.ww(syms['FLAGS'], c.rw(syms['FLAGS']) | 3)
def ref_night(y, mo, d, hh, mm, lon, lat):
    t = datetime.datetime(2000+y, mo, d); doy = t.timetuple().tm_yday
    g = 2*math.pi/365*(doy-1+(hh-12)/24)
    dec = (0.006918-0.399912*math.cos(g)+0.070257*math.sin(g)-0.006758*math.cos(2*g)+0.000907*math.sin(2*g)-0.002697*math.cos(3*g)+0.00148*math.sin(3*g))
    eot = 229.18*(0.000075+0.001868*math.cos(g)-0.032077*math.sin(g)-0.014615*math.cos(2*g)-0.040849*math.sin(2*g))
    ha = math.radians((hh*60+mm+eot)/4 + lon - 180); la = math.radians(lat)
    return (math.sin(la)*math.sin(dec)+math.cos(la)*math.cos(dec)*math.cos(ha)) <= 0
def check_map(c, y, mo, d, hh, mm):
    g, S = D.build()[:2]; raw = g[S['MAP']:S['AID']]; land = bytearray(); i = 0
    while len(land) < 4096:
        v = raw[i]; i += 1
        if v in (0, 255): land += bytes([v]) * raw[i]; i += 1
        else: land.append(v)
    assert len(land) == 4096
    bad = tot = 0; landbad = 0
    for row in range(128):
        for x in range(256):
            byte = c.vdp.ram[row*64 + (x >> 2)]
            v = (byte >> (6 - 2*(x & 3))) & 3
            night, lnd = v >> 1, v & 1
            want_land = (land[row*32 + (x >> 3)] >> (7 - (x & 7))) & 1
            if lnd != want_land: landbad += 1
            lon = (x + 0.5)*360/256 - 180; lat = 90 - (row + 0.5)*180/128
            tot += 1
            if bool(night) != ref_night(y, mo, d, hh, mm, lon, lat): bad += 1
    return bad, tot, landbad
if __name__ == '__main__':
    for (y,mo,d,hh,mm) in [(26,6,21,12,0),(26,11,14,18,42),(26,3,20,3,0),(26,12,21,0,0),(26,9,22,15,30)]:
        c = mk(); c.run_frames(400)
        settime(c, y, mo, d, hh, mm); c.run_frames(200)
        bad, tot, landbad = check_map(c, y, mo, d, hh, mm)
        print('20%02d-%02d-%02d %02d:%02d UTC: night/day pixel mismatch %5.2f%% (%d px), land plane errors %d' % (y,mo,d,hh,mm,100*bad/tot,bad,landbad))
