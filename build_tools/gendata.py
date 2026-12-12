import math
from worldmap import raster, rle_rows

# THIRD-PARTY MATERIAL: the 5x7 text font (FONT5)
# Most of these glyphs (78 of 91, including all of ASCII 32-95) are identical to
# the classic font in Adafruit-GFX-Library, src/glcdfont.c. They are NOT covered
# by the Unlicense. They are distributed under the library's licence:
#
# Software License Agreement (BSD License)
#
# Copyright (c) 2012 Adafruit Industries.  All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# - Redistributions of source code must retain the above copyright notice,
#   this list of conditions and the following disclaimer.
# - Redistributions in binary form must reproduce the above copyright notice,
#   this list of conditions and the following disclaimer in the documentation
#   and/or other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE
# LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.
FONT5 = """00 00 00 00 00|00 00 5F 00 00|00 07 00 07 00|14 7F 14 7F 14|24 2A 7F 2A 12|23 13 08 64 62|36 49 56 20 50|00 08 07 03 00
00 1C 22 41 00|00 41 22 1C 00|2A 1C 7F 1C 2A|08 08 3E 08 08|00 80 70 30 00|08 08 08 08 08|00 00 60 60 00|20 10 08 04 02
3E 51 49 45 3E|00 42 7F 40 00|72 49 49 49 46|21 41 49 4D 33|18 14 12 7F 10|27 45 45 45 39|3C 4A 49 49 31|41 21 11 09 07
36 49 49 49 36|46 49 49 29 1E|00 00 14 00 00|00 40 34 00 00|00 08 14 22 41|14 14 14 14 14|00 41 22 14 08|02 01 59 09 06
3E 41 5D 59 4E|7C 12 11 12 7C|7F 49 49 49 36|3E 41 41 41 22|7F 41 41 41 3E|7F 49 49 49 41|7F 09 09 09 01|3E 41 41 51 73
7F 08 08 08 7F|00 41 7F 41 00|20 40 41 3F 01|7F 08 14 22 41|7F 40 40 40 40|7F 02 1C 02 7F|7F 04 08 10 7F|3E 41 41 41 3E
7F 09 09 09 06|3E 41 51 21 5E|7F 09 19 29 46|26 49 49 49 32|03 01 7F 01 03|3F 40 40 40 3F|1F 20 40 20 1F|3F 40 38 40 3F
63 14 08 14 63|03 04 78 04 03|61 59 49 4D 43|00 7F 41 41 41|02 04 08 10 20|00 41 41 41 7F|04 02 01 02 04|40 40 40 40 40|00 00 03 05 00|20 54 54 54 78|7F 48 44 44 38|38 44 44 44 20|38 44 44 48 7F|38 54 54 54 18|08 7E 09 01 02|0C 52 52 52 3E|7F 08 04 04 78|00 44 7D 40 00|20 40 44 3D 00|7F 10 28 44 00|00 41 7F 40 00|7C 04 78 04 78|7C 08 04 04 78|38 44 44 44 38|7C 14 14 14 08|08 14 14 18 7C|7C 08 04 04 08|48 54 54 54 20|04 3F 44 40 20|3C 40 40 20 7C|1C 20 40 20 1C|3C 40 30 40 3C|44 28 10 28 44|0C 50 50 50 3C|44 64 54 4C 44"""

def font_bytes():
    out = []
    for g in FONT5.replace('\n', '|').split('|'):
        cols = [int(h, 16) for h in g.split()]
        assert len(cols) == 5
        for r in range(8):
            b = 0
            for j, c in enumerate(cols):
                if (c >> r) & 1: b |= 0x80 >> (j + 1)
            out.append(b)
    assert len(out) == 91*8
    return out

def sun_tables():
    cot, srow, dec, eot = [], [], [], []
    for i in range(92):
        doy = 4*i + 2.5
        g = 2*math.pi/365*(doy - 1)
        d = (0.006918 - 0.399912*math.cos(g) + 0.070257*math.sin(g) - 0.006758*math.cos(2*g)
             + 0.000907*math.sin(2*g) - 0.002697*math.cos(3*g) + 0.00148*math.sin(3*g))
        e = 229.18*(0.000075 + 0.001868*math.cos(g) - 0.032077*math.sin(g) - 0.014615*math.cos(2*g) - 0.040849*math.sin(2*g))
        dd = math.degrees(d)
        t = math.tan(abs(d))
        cot.append(min(65535, int(round(256/t))) if t > 1e-6 else 65535)
        srow.append(int(round(64 - dd*128/180)))
        dec.append(int(round(dd*4)))
        eot.append(int(round(e)))
    return cot, srow, dec, eot

def tables():
    cost = [int(round(127*math.cos(2*math.pi*x/256))) for x in range(129)]
    atan = [min(63, int(round(128/math.pi*math.atan(i/16)))) for i in range(128)]
    return cost, atan

def lines_bytes(name, vals, per=16):
    s = ''
    for i in range(0, len(vals), per):
        s += ('%-6s' % (name if i == 0 else '')) + ' BYTE ' + ','.join(str(v) for v in vals[i:i+per]) + '\n'
    return s

def lines_data(name, vals, per=8):
    s = ''
    for i in range(0, len(vals), per):
        s += ('%-6s' % (name if i == 0 else '')) + ' DATA ' + ','.join(str(v) for v in vals[i:i+per]) + '\n'
    return s

def generate():
    cost, atan = tables(); cot, srow, dec, eot = sun_tables()
    rows = rle_rows(raster())
    flat = [b for r in rows for b in r]
    s = '* ---------------- generated data ----------------\n'
    s += '* FONT: 5x7 glyphs, mostly identical to Adafruit-GFX glcdfont.c\n'
    s += '* Copyright (c) 2012 Adafruit Industries.  All rights reserved.  BSD License.\n'
    s += '* Full conditions and disclaimer: THIRD_PARTY_NOTICES.txt\n'
    s += lines_bytes('FONT', font_bytes()[:520])   # lower case glyphs live in GEOCLOCKG.bin
    s += lines_bytes('COST', cost)
    s += lines_bytes('ATAN', atan)
    s += lines_data('COTT', cot)
    s += lines_bytes('SROW', srow) + lines_bytes('DECQ', dec) + lines_bytes('EOTT', eot)
    s += lines_bytes('MAPDAT', flat)
    return s

if __name__ == '__main__':
    print(generate()[:600])
