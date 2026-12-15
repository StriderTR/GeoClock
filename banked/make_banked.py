#!/usr/bin/env python3
"""Build the banked-ROM editions of GeoClock (single file each; FinalGROM + PicoPEB).

    python3 banked/make_banked.py            builds all four editions into banked/out/
    python3 banked/make_banked.py regular    only the Graphics II editions
    python3 banked/make_banked.py f18        only the Pico9918/F18A editions

How it works (same layout as Wizard's Hangman, "layout D"):
  bank 0       cartridge header + boot code + RAM loader
  banks 1-2    the program, copied into 32K expansion RAM at >A000 and run from there
  data bank(s) what used to be the GROM file (map, fonts, help pages, cities). It stays selected while the
               program runs, so every GROM read becomes a plain read from the ROM window at >6000.
               (F18A edition: help pages are a second data bank, selected only while a help page is copied.)
The program is converted automatically by bank_common.py; the sources in build_tools/ are not changed.
Before the console reset on quit, bank 0 is selected again so the TI menu sees the cartridge header.
"""
import os, sys, re, json, shutil, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'out'); sys.path.insert(0, HERE)
from bank_common import convert_grom, bank0_on_quit, strip_header, payload_bytes, make_image

def pick_banks(asm, src, extra_equ):
    """the data bank numbers depend on the program size (number of payload banks), so try 1..3"""
    for nb in (1, 2, 3):
        equ = ''.join('%-6s EQU >%04X\n' % (k, 0x6000 + 2 * (nb + i + 1)) for i, k in enumerate(extra_equ))
        out, syms = asm.assemble(equ + src); pay = payload_bytes(out)
        if -(-len(pay) // 8000) == nb: return pay, syms, nb
    raise SystemExit('program too big for the RAM loader')

def build_regular():
    work = tempfile.mkdtemp(); d = os.path.join(work, 'bt'); shutil.copytree(os.path.join(REPO, 'build_tools'), d)
    os.chdir(d); sys.path.insert(0, d)
    import tms9900asm as A
    subprocess.run([sys.executable, 'build.py'], check=True, capture_output=True)
    src = open('geoclock.a99').read(); G = open('GEOCLOCKG.bin', 'rb').read()
    assert 'AUTOSYNC EQU 1 ' in src
    for name, text, title in (('GeoClock8.bin', src, 'GEOCLOCK'),
                              ('GeoClockManual8.bin', src.replace('AUTOSYNC EQU 1 ', 'AUTOSYNC EQU 0 '), 'GEOCLOCK MANUAL')):
        s, cnt = convert_grom(text); s = bank0_on_quit(s); s = strip_header(s, title)
        pay, syms, nb = pick_banks(A, s, ['DSEL'])
        img, _ = make_image(A, pay, [(0, G[:0x1F80])], title)
        open(os.path.join(OUT, name), 'wb').write(img)
        print('%-22s %6d bytes  program %d bytes in %d bank(s)  (%d GROM accesses converted)' % (name, len(img), len(pay), nb, sum(cnt)))
    json.dump(syms, open(os.path.join(OUT, 'GeoClock_syms.json'), 'w'))

def build_f18():
    work = tempfile.mkdtemp(); d = os.path.join(work, 'f18'); shutil.copytree(os.path.join(REPO, 'F18C', 'build_tools'), d)
    os.chdir(d); sys.path.insert(0, d)
    # in a temporary copy only: put the help pages (AID) last in the data so the rest fits one data bank
    s = open('gendata_f18.py').read()
    blk = "    import aidtext\n    aid, NPG = aidtext.f18_pages()\n    add('AID', aid)\n    S['NPG'] = NPG\n"
    assert blk in s
    s = s.replace(blk, "    import aidtext\n    aid, NPG = aidtext.f18_pages()\n    S['NPG'] = NPG\n")
    s = s.replace("    add('CITY', crec)\n", "    add('CITY', crec)\n    add('AID', aid)\n    S['END'] = len(g)\n")
    open('gendata_f18.py', 'w').write(s)
    import tms9900asm as A
    import build_f18 as B
    S, g = B.S, B.g
    dataA = g[:S['AID']]; dataB = g[S['AID']:S['END']]
    assert len(dataA) <= 0x1F80 and len(dataB) <= 0x1F80 - 0x40
    for name, rev, title in (('GeoClockF18-8.bin', 0, 'GEOCLOCK F18A'), ('GeoClockF18Alt8.bin', 1, 'GEOCLOCK F18A ALT')):
        src = B.assemble_all(1, rev)
        src = re.sub(r'G_AID  EQU >[0-9A-F]{4}', 'G_AID  EQU >6040', src)
        src, cnt = convert_grom(src); src = bank0_on_quit(src); src = strip_header(src, title)
        old = "       LI R2,448\n       BL @GCOPY\n"
        assert src.count(old) == 1
        src = src.replace(old, "       LI R2,448\n       CLR @DSEL2\n       BL @GCOPY\n       CLR @DSEL\n")
        pay, syms, nb = pick_banks(A, src, ['DSEL', 'DSEL2'])
        img, _ = make_image(A, pay, [(0, dataA), (0x40, dataB)], title)
        open(os.path.join(OUT, name), 'wb').write(img)
        print('%-22s %6d bytes  program %d bytes in %d bank(s)  (%d GROM accesses converted)' % (name, len(img), len(pay), nb, sum(cnt)))
    json.dump(syms, open(os.path.join(OUT, 'F18_syms.json'), 'w'))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all',):
        for w in ('regular', 'f18'): subprocess.run([sys.executable, __file__, w], check=True)
    elif which == 'regular': build_regular()
    elif which == 'f18': build_f18()
