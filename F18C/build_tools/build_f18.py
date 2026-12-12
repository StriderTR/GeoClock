import re, json, sys
import tms9900asm as A
import gendata_f18 as D

old = open('geoclock_code.a99').read()
def between(start, end, inc_end=False):
    a = old.index(start); b = old.index(end, a + 1)
    return old[a:b]
chunks = []
tk = between("* ---------------------------------------------------------- time keeping", "* ------------------------------------------------------------- display")
assert "       INC @MIN\n       LI R2,1\n       SOC R2,@FLAGS\n       A @TRIM,@FRMS" in tk
tk = tk.replace("       INC @MIN\n       LI R2,1\n       SOC R2,@FLAGS\n       A @TRIM,@FRMS", "       INC @MIN\n       MOV @MIN,R2\n       ANDI R2,1\n       JNE TKM2\n       LI R2,1\n       SOC R2,@FLAGS\nTKM2   A @TRIM,@FRMS")
chunks.append(tk)
chunks.append(between("* PUTN2:", "* ------------------------------------------------------------ map draw") if "* ------------------------------------------------------------ map draw" in old else between("* PUTN2:", "DRAWMAP DECT R10"))
chunks.append(between("SUNPOS MOV @MON,R1", "* RECOL:"))
dt = between("DTIME  DECT R10", "DHOME  DECT R10")
dt = dt.replace("LI R0,>1100", "LI R0,ROW17").replace("LI R0,>1200", "LI R0,ROW18").replace("LI R0,>1300", "LI R0,ROW19")
dt = dt.replace("       LI R3,SLOC\n       BL @PUTS\n       LI R7,SCR\n       BL @PUTDT\n       MOV *R10+,R11\n       RT",
                "       LI R3,SLOC\n       BL @PUTSB\n       LI R1,96\n       MOV R1,@CO\n       LI R7,SCR\n       BL @PUTDT\n       CLR @CO\n       MOV @CITYI,R1\n       JLT DTX\n       BL @DHOME\nDTX    MOV *R10+,R11\n       RT")
assert "DTX" in dt and "ROW18" in dt
chunks.append(dt)
dz = between("GEOCO  CLR R8", "HELP   DECT R10").replace("LI R0,>1500", "LI R0,ROW20")
chunks.append(dz)
kb = between("* ------------------------------------------------------------ keyboard", "* ------------------------------------------------- PPEB / TIPI PI.CLOCK")
assert "HQ     BLWP @0\n" in kb
chunks.append(kb.replace("HQ     BLWP @0\n", "HQ     B @F18QT\n"))
chunks.append(between("* ------------------------------------------------- PPEB / TIPI PI.CLOCK", "* ------------------------------------------------------------- splash"))
data = old[old.index("KTAB   BYTE"):old.index("VREGS  DATA")]
data += old[old.index("STAGT  TEXT"):old.index("NIB    BYTE")]
data += old[old.index("DAYS   BYTE"):old.index("SPRPAT BYTE")]
data += old[old.index("CUMD   DATA"):].split("\n")[0] + "\n"

g, S, cities, report, top, bot, uniq = D.build()
order, tiles, dcode = D.cell_tiles(cities)
equ = "* generated\nG_HDR  EQU >6000\n"
for k in ('FONT','LOGO','DOTS','SPR','MAP','AID','CXY','CTRY','CITY'):
    equ += "G_%-4s EQU >%04X\n" % (k, 0x6000 + S[k])
equ += "NPGH   EQU %d\n" % (S["NPG"] * 256)
equ += "NCT    EQU %d\nNDOTB  EQU %d\n" % (len(cities), len(tiles) * 8)

def T(label, s, pad=None):
    if pad: s = s.ljust(pad)
    return "%-6s TEXT '%s'\n       BYTE 0\n" % (label, s)
strings = "* ---- strings\n"
strings += T('STITLE','GEOCLOCK 99/4A F18A  FCTN+7=AID',32)
strings += T('SUTC','UTC   20') + T('SLOC','LOCAL 20') + T('SSUN','SUN   LAT ') + T('SHOM','HOME  LAT ')
strings += T('SLON','  LON ') + T('SZON','ZONE UTC') + T('STRM',' TRIM ') + T('SHZ','HZ ') + T('S00','00') + T('S30','30')
strings += T('SENT','LOCAL YYMMDDHHMM ') + T('SPAD5','     ') + T('SENT2','ENTER=SET FCTN+S=DEL FCTN+9=ESC',32)
strings += T('SHL1','T=SET Z/X=ZONE S=SYNC U=CLK:UTC',32) + T('SHL2','ESDX=MOVE ,/.=TRIM 5/6=HZ Q=QUIT',32)
strings += T('SHL3','MOVE THE CURSOR ONTO A CITY DOT',32)
strings += T('S24','   ') + T('SAM',' AM') + T('SPM',' PM')
strings += T('SP3','   ') + T('SP9',' '*9) + T('SP15',' '*15) + T('SP20',' '*20)
strings += T('SAREA','AREA ') + T('SSQMI',' SQ MI (EST)       ')
strings += T('SLAT','LAT ') + T('STIME','TIME ') + T('SUTC2','  UTC')
strings += T('S994','99/4A WORLD CLOCK') + T('SCRB','Created by:') + T('SCRC','The Classic Geek using Claude') + T('SEDN','F18A / PICO9918 EDITION')

def assemble_all(autosync=1, rev=0):
    main = open('f18_main.a99').read().replace("AUTOSYNC EQU 1 ", "AUTOSYNC EQU %d " % autosync)
    src = main + open('f18_ui.a99').read() + "\n".join(chunks) + "\n* ---- data\n" + data + strings + D.rom_data(cities, top, bot) + "\n" + equ + "       END\n"
    # equates must precede use in pass 1 for jump sizing only via EQU values: assembler handles forward refs
    if rev:
        # pixel 0 in the LOW bits of each BML byte (alternate packing)
        sp = ','.join('>%02X' % (((n>>3&1)<<0)|((n>>2&1)<<2)|((n>>1&1)<<4)|((n&1)<<6)) for n in range(16))
        assert 'SPRD   BYTE >00,>01,>04' in src
        import re as _re
        src = _re.sub(r'SPRD   BYTE [^\n]*', 'SPRD   BYTE ' + sp, src)
    return src

if __name__ == '__main__':
    for auto, rev, name in ((1, 0, 'GEOCLOCKF18C.bin'), (1, 1, 'GEOCLOCKF18ALTC.bin')):
        src = assemble_all(auto, rev)
        if not rev: open('geoclock_f18.a99', 'w').write(src)
        out, syms = A.assemble(src)
        img = A.to_image(out)
        open(name, 'wb').write(img)
        print(name, 'last address >%04X  (%d bytes of 8192)' % (max(out), max(out) - 0x6000 + 1))
    open('GEOCLOCKF18G.bin', 'wb').write(g)
    json.dump(syms, open('syms_f18.json', 'w'))
    print('GROM image', len(g), 'bytes; cities', len(cities), 'dot tiles', len(tiles)); print('\n'.join(report))
