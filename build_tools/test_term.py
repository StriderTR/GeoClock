import math
from runtest import *
def keys_for(seq, start=480, hold=3, gap=3):
    ks=[]; f=start
    for code in seq:
        ks.append((f,f+hold,code)); f+=hold+gap
    return ks, f
def ref_day(y,m,d,hh,mm,lon,lat):
    import datetime
    t = datetime.datetime(2000+y,m,d,hh,mm)
    doy = t.timetuple().tm_yday
    g = 2*math.pi/365*(doy-1+(hh-12)/24)
    dec = (0.006918-0.399912*math.cos(g)+0.070257*math.sin(g)-0.006758*math.cos(2*g)+0.000907*math.sin(2*g)-0.002697*math.cos(3*g)+0.00148*math.sin(3*g))
    eot = 229.18*(0.000075+0.001868*math.cos(g)-0.032077*math.sin(g)-0.014615*math.cos(2*g)-0.040849*math.sin(2*g))
    ha = math.radians((hh*60+mm+eot)/4 + lon - 180)
    la = math.radians(lat)
    el = math.sin(la)*math.sin(dec)+math.cos(la)*math.cos(dec)*math.cos(ha)
    return el > 0
def test(datestr, zone_presses=0):
    c = mk()
    seq = [ord('Z')]*zone_presses + [ord(ch) for ch in datestr] + [13]
    ks, f = keys_for(seq); c.keys = ks
    c.run_frames(f + 150)
    t = [var(c,n) for n in ('YR','MON','DAY','HR','MIN','SEC')]
    y,m,d,hh,mm,_ = t
    base = 0x2000; bad=0; tot=0
    for yy in range(128):
        for cx in range(32):
            col = c.vdp.ram[base + (yy>>3)*256 + cx*8 + (yy&7)]
            isday = (col == 0x34)
            lon = (cx*8+4+0.5)*360/256-180; lat = 90-(yy+0.5)*180/128
            tot+=1
            if isday != ref_day(y,m,d,hh,mm,lon,lat): bad+=1
    print(datestr, 'zone', c.rw(syms['ZONE']), '-> UTC', t, ' ENTN', var(c,'ENTN'), ' map cell mismatch %.1f%%' % (100*bad/tot))
    return c
test('2606211200')
test('2612312359', 6)
test('2603201200', 0)
test('2609220300', 0)
c = test('2607011800', 0)
c.vdp.render().save('shot4.png')
