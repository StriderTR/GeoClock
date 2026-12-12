"""Data generators for GEOCLOCK F18C: GROM image + ROM tables."""
import math
from worldmap import raster
import gendata as G

# name, lat, lon, UTC offset hours, dst rule (0 none,1 US,2 EU,3 AU south,4 NZ)
CITIES = [
("PAGO PAGO",-14.3,-170.7,-11,0),("HONOLULU",21.3,-157.9,-10,0),("PAPEETE",-17.5,-149.6,-10,0),
("ANCHORAGE",61.2,-149.9,-9,1),("LOS ANGELES",34.1,-118.2,-8,1),("VANCOUVER",49.3,-123.1,-8,1),
("DENVER",39.7,-105.0,-7,1),("PHOENIX",33.4,-112.1,-7,0),("CALGARY",51.0,-114.1,-7,1),
("CHICAGO",41.9,-87.6,-6,1),("MEXICO CITY",19.4,-99.1,-6,0),("HOUSTON",29.8,-95.4,-6,1),
("NEW YORK",40.7,-74.0,-5,1),("TORONTO",43.7,-79.4,-5,1),("MIAMI",25.8,-80.2,-5,1),
("LIMA",-12.0,-77.0,-5,0),("BOGOTA",4.7,-74.1,-5,0),
("SANTIAGO",-33.4,-70.7,-4,0),("CARACAS",10.5,-66.9,-4,0),("HALIFAX",44.6,-63.6,-4,1),
("SAO PAULO",-23.6,-46.6,-3,0),("BUENOS AIRES",-34.6,-58.4,-3,0),
("PRAIA",14.9,-23.5,-1,0),
("REYKJAVIK",64.1,-21.9,0,0),("LONDON",51.5,-0.1,0,2),("LISBON",38.7,-9.1,0,2),("DAKAR",14.7,-17.5,0,0),("ACCRA",5.6,-0.2,0,0),
("PARIS",48.9,2.4,1,2),("MADRID",40.4,-3.7,1,2),("BERLIN",52.5,13.4,1,2),("ROME",41.9,12.5,1,2),
("LAGOS",6.5,3.4,1,0),("KINSHASA",-4.3,15.3,1,0),("ALGIERS",36.8,3.1,1,0),
("CAIRO",30.0,31.2,2,0),("JOHANNESBURG",-26.2,28.0,2,0),("ATHENS",38.0,23.7,2,2),("KYIV",50.4,30.5,2,2),
("MOSCOW",55.8,37.6,3,0),("ISTANBUL",41.0,29.0,3,0),("NAIROBI",-1.3,36.8,3,0),("RIYADH",24.7,46.7,3,0),("ADDIS ABABA",9.0,38.7,3,0),
("TEHRAN",35.7,51.4,3.5,0),
("DUBAI",25.2,55.3,4,0),("BAKU",40.4,49.9,4,0),("KABUL",34.5,69.2,4.5,0),
("KARACHI",24.9,67.0,5,0),("TASHKENT",41.3,69.2,5,0),("ALMATY",43.2,76.9,5,0),
("DELHI",28.6,77.2,5.5,0),("MUMBAI",19.1,72.9,5.5,0),("KOLKATA",22.6,88.4,5.5,0),("KATHMANDU",27.7,85.3,5.75,0),
("DHAKA",23.8,90.4,6,0),("YANGON",16.8,96.2,6.5,0),
("BANGKOK",13.8,100.5,7,0),("JAKARTA",-6.2,106.8,7,0),("HO CHI MINH",10.8,106.7,7,0),
("BEIJING",39.9,116.4,8,0),("SHANGHAI",31.2,121.5,8,0),("HONG KONG",22.3,114.2,8,0),("SINGAPORE",1.35,103.8,8,0),("MANILA",14.6,121.0,8,0),("PERTH",-31.9,115.9,8,0),
("TOKYO",35.7,139.7,9,0),("SEOUL",37.6,127.0,9,0),
("ADELAIDE",-34.9,138.6,9.5,3),("DARWIN",-12.5,130.8,9.5,0),
("SYDNEY",-33.9,151.2,10,3),("BRISBANE",-27.5,153.0,10,0),("MELBOURNE",-37.8,145.0,10,3),
("NOUMEA",-22.3,166.5,11,0),("AUCKLAND",-36.9,174.8,12,4),("SUVA",-18.1,178.4,12,0),
("APIA",-13.8,-171.8,13,0),("NUKUALOFA",-21.1,-175.2,13,0),
]

REMOVED = {"SUVA","PAPEETE","PAGO PAGO","NUKUALOFA","NOUMEA","APIA","PRAIA"}   # dot would sit over open water
# name -> (country, approx. area in square miles; city/municipal limits, rough estimates)
INFO = {
"HONOLULU":("UNITED STATES",601),"ANCHORAGE":("UNITED STATES",1706),"LOS ANGELES":("UNITED STATES",469),
"VANCOUVER":("CANADA",44),"DENVER":("UNITED STATES",155),"PHOENIX":("UNITED STATES",518),"CALGARY":("CANADA",319),
"CHICAGO":("UNITED STATES",234),"MEXICO CITY":("MEXICO",573),"HOUSTON":("UNITED STATES",671),
"NEW YORK":("UNITED STATES",302),"TORONTO":("CANADA",243),"MIAMI":("UNITED STATES",36),"LIMA":("PERU",1032),
"BOGOTA":("COLOMBIA",613),"SANTIAGO":("CHILE",247),"CARACAS":("VENEZUELA",300),"HALIFAX":("CANADA",2118),
"SAO PAULO":("BRAZIL",587),"BUENOS AIRES":("ARGENTINA",78),"REYKJAVIK":("ICELAND",106),"LONDON":("UNITED KINGDOM",607),
"LISBON":("PORTUGAL",38),"DAKAR":("SENEGAL",32),"ACCRA":("GHANA",54),"PARIS":("FRANCE",41),"MADRID":("SPAIN",233),
"BERLIN":("GERMANY",344),"ROME":("ITALY",496),"LAGOS":("NIGERIA",452),"KINSHASA":("DR CONGO",3848),
"ALGIERS":("ALGERIA",140),"CAIRO":("EGYPT",175),"JOHANNESBURG":("SOUTH AFRICA",635),"ATHENS":("GREECE",15),
"KYIV":("UKRAINE",321),"MOSCOW":("RUSSIA",989),"ISTANBUL":("TURKEY",2063),"NAIROBI":("KENYA",270),
"RIYADH":("SAUDI ARABIA",762),"ADDIS ABABA":("ETHIOPIA",203),"TEHRAN":("IRAN",293),"DUBAI":("UAE",1588),
"BAKU":("AZERBAIJAN",822),"KABUL":("AFGHANISTAN",106),"KARACHI":("PAKISTAN",1455),"TASHKENT":("UZBEKISTAN",128),
"ALMATY":("KAZAKHSTAN",125),"DELHI":("INDIA",573),"MUMBAI":("INDIA",233),"KOLKATA":("INDIA",79),
"KATHMANDU":("NEPAL",19),"DHAKA":("BANGLADESH",118),"YANGON":("MYANMAR",244),"BANGKOK":("THAILAND",606),
"JAKARTA":("INDONESIA",255),"HO CHI MINH":("VIETNAM",808),"BEIJING":("CHINA",6336),"SHANGHAI":("CHINA",2448),
"HONG KONG":("CHINA",428),"SINGAPORE":("SINGAPORE",281),"MANILA":("PHILIPPINES",17),"PERTH":("AUSTRALIA",2478),
"TOKYO":("JAPAN",847),"SEOUL":("SOUTH KOREA",234),"ADELAIDE":("AUSTRALIA",1258),"DARWIN":("AUSTRALIA",43),
"SYDNEY":("AUSTRALIA",4775),"BRISBANE":("AUSTRALIA",1367),"MELBOURNE":("AUSTRALIA",3858),"AUCKLAND":("NEW ZEALAND",1890),
}
# Hawaiian chain (too small to survive rasterising): Kauai, Oahu, Maui/Molokai, Big Island x2
HAWAII = [(13,47),(15,48),(16,49),(17,49),(17,50),(18,50),(18,51)]

def city_px(lat, lon):
    return int((lon + 180) * 256 / 360), min(127, int((90 - lat) * 128 / 180))

def place_cities():
    out = []
    for (n, la, lo, off, dst) in CITIES:
        if n in REMOVED: continue
        x, y = city_px(la, lo)
        out.append((n, la, lo, off, dst, x, y))
    missing = [c[0] for c in out if c[0] not in INFO]
    assert not missing, missing
    return out, []

def cell_tiles(cities):
    """group cities by 8x8 cell; build one composite dot tile per cell (code 192+)."""
    cells = {}
    for i, c in enumerate(cities):
        x, y = c[5], c[6]
        dx, dy = min(6, x & 7), min(6, y & 7)
        key = (x >> 3, y >> 3)
        cells.setdefault(key, []).append((dx, dy))
    order = sorted(cells)
    assert len(order) <= 64, len(order)
    tiles = []; code = {}
    for k, key in enumerate(order):
        t = [0]*8
        for (dx, dy) in cells[key]:
            for r in (dy, dy+1): t[r] |= (0xC0 >> dx) & 255
        tiles.append(t); code[key] = 192 + k
    return order, tiles, code

def scale_glyph(g8):
    """8x8 glyph -> four 8x8 tiles (TL,TR,BL,BR) of a bold 2x scaled glyph"""
    rows16 = []
    for r in range(8):
        b = g8[r]; w = 0
        for c in range(8):
            if b & (0x80 >> c): w |= (3 << (14 - 2*c))
        w |= (w >> 1)             # bolden
        rows16 += [w, w]
    tl = [(rows16[i] >> 8) & 255 for i in range(8)]
    tr = [rows16[i] & 255 for i in range(8)]
    bl = [(rows16[i] >> 8) & 255 for i in range(8, 16)]
    br = [rows16[i] & 255 for i in range(8, 16)]
    return tl, tr, bl, br

def build():
    cities, report = place_cities()
    font = G.font_bytes()                     # 91 glyphs, ASCII 32..122
    def glyph(ch): i = ord(ch) - 32; return font[i*8:i*8+8]
    LOGO = 'GEOCLOCK'
    uniq = []
    for ch in LOGO:
        if ch not in uniq: uniq.append(ch)
    logo_tiles = []; code_of = {}
    for ch in uniq:
        tl, tr, bl, br = scale_glyph(glyph(ch))
        base = 1 + len(logo_tiles) // 1
        code_of[ch] = base
        logo_tiles += [tl, tr, bl, br]
    # codes: letter k uses codes 1+4k .. 4+4k  (TL,TR,BL,BR)
    code_of = {ch: 1 + 4*i for i, ch in enumerate(uniq)}
    top = []; bot = []
    for ch in LOGO:
        c = code_of[ch]; top += [c, c+1]; bot += [c+2, c+3]
    order, dots, dcode = cell_tiles(cities)
    g = bytearray(b'\x00GCF'); S = {}
    def add(name, data):
        S[name] = len(g); g.extend(bytes(data))
    add('FONT', font)
    add('LOGO', [b for t in logo_tiles for b in t])
    add('DOTS', [b for t in dots for b in t])
    spr = [[0x00,0x18,0x3C,0x3C,0x3C,0x3C,0x18,0x00],[0x3C,0x7E,0xFF,0xFF,0xFF,0xFF,0x7E,0x3C],[0x10,0x10,0x10,0xFE,0x10,0x10,0x10,0x00]]
    add('SPR', [b for t in spr for b in t])
    bm = raster()
    for (hx, hy) in HAWAII: bm[hy][hx] = 1
    mapb = []
    for row in bm:
        for k in range(32):
            b = 0
            for j in range(8): b = (b << 1) | row[k*8 + j]
            mapb.append(b)
    rle = []; i = 0
    while i < len(mapb):
        v = mapb[i]
        if v in (0x00, 0xFF):
            n = 1
            while i + n < len(mapb) and mapb[i + n] == v and n < 255: n += 1
            rle += [v, n]; i += n
        else:
            rle.append(v); i += 1
    add('MAP', rle)
    import aidtext
    aid, NPG = aidtext.f18_pages()
    add('AID', aid)
    S['NPG'] = NPG
    countries = sorted({INFO[c[0]][0] for c in cities})
    add('CXY', [v for c in cities for v in (c[5], c[6])])
    add('CTRY', [b for nm in countries for b in nm.ljust(16).encode()])
    crec = []
    for (n, la, lo, off, dst, x, y) in cities:
        rec = bytearray(n.ljust(12).encode()[:12])
        rec.append(int(round(la)) & 255)
        lon = int(round(lo)); rec += bytes([(lon >> 8) & 255, lon & 255])
        rec.append(int(round(off * 4)) & 255); rec.append(dst)
        ctry, area = INFO[n]
        rec.append(countries.index(ctry)); rec += bytes([(area >> 8) & 255, area & 255])
        assert len(rec) == 20, len(rec)
        crec += list(rec)
    add('CITY', crec)
    assert len(g) <= 8192, len(g)
    g.extend(bytes(8192 - len(g)))
    return bytes(g), S, cities, report, top, bot, uniq

def tables():
    # tan(lat) Q8 for rows 0..63 (north half; rows are mirrored)
    tanl = []
    for r in range(64):
        lat = math.radians((63.5 - r) * 180 / 128)
        tanl.append(min(65535, int(round(256 * math.tan(lat)))))
    acs = [min(64, int(round(math.acos(min(1, a / 256)) * 128 / math.pi))) for a in range(256)]
    tand, srow, eot = [], [], []
    for i in range(92):
        doy = 4 * i + 2.5
        g = 2 * math.pi / 365 * (doy - 1)
        d = (0.006918 - 0.399912*math.cos(g) + 0.070257*math.sin(g) - 0.006758*math.cos(2*g)
             + 0.000907*math.sin(2*g) - 0.002697*math.cos(3*g) + 0.00148*math.sin(3*g))
        e = 229.18*(0.000075 + 0.001868*math.cos(g) - 0.032077*math.sin(g) - 0.014615*math.cos(2*g) - 0.040849*math.sin(2*g))
        tand.append(int(round(256 * math.tan(d))))
        srow.append(int(round(64 - math.degrees(d) * 128 / 180)))
        eot.append(int(round(e)))
    return tanl, acs, tand, srow, eot

def rom_data(cities, top, bot):
    tanl, acs, tand, srow, eot = tables()
    s = G.lines_data('TANL', tanl) + G.lines_bytes('ACS', acs) + G.lines_bytes('TAND', tand)
    s += G.lines_bytes('SROW', srow) + G.lines_bytes('EOTT', eot)
    # dot tile code for each city (192 + dy*7+dx), dx,dy clamped to 0..6
    order, dots, dcode = cell_tiles(cities)
    cells = []
    for key in order: cells += [key[0], key[1], dcode[key]]
    s += G.lines_bytes('CELLS', cells)
    s += '       BYTE 255,255,255\n'
    s += G.lines_bytes('NCITY', [len(cities)])
    s += G.lines_bytes('LOGOT', top) + G.lines_bytes('LOGOB', bot)
    return s

if __name__ == '__main__':
    g, S, cities, rep, top, bot, uniq = build()
    print('GROM sections', S, 'cities', len(cities)); print('\n'.join(rep))
    print('unique logo letters', uniq, 'top', top)
