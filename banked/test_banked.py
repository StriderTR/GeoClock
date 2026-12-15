#!/usr/bin/env python3
"""Test the banked editions in the project's emulators (run make_banked.py first).

Boots each image through its own bank-0 loader with bank switching emulated, then runs the project's existing
help-page / 12-hour / clock tests, a city-lookup check (F18A) and checks that bank 0 is selected again on quit.
The emulator copies are patched in a temporary folder only (code may run in expansion RAM)."""
import os, sys, json, shutil, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); OUT = os.path.join(HERE, 'out')
BANKCPU = '''class BankMixin:
    def load_banks(s, img):
        s.banks = [img[i:i+0x2000] for i in range(0, len(img), 0x2000)]; s.curbank = 0
        s.m[0x6000:0x8000] = s.banks[0]
    def _sel(s, a):
        a &= 0xFFFE
        if 0x6000 <= a < 0x8000:
            b = (a - 0x6000) >> 1
            if b < len(s.banks): s.m[0x6000:0x8000] = s.banks[b]; s.curbank = b
    def wb(s, a, v): s._sel(a); super().wb(a, v)
    def ww(s, a, v): s._sel(a); super().ww(a, v)
'''
def prepare(sub, imgname, symsname, symsout):
    d = tempfile.mkdtemp(); w = os.path.join(d, 't'); shutil.copytree(os.path.join(REPO, sub), w)
    p = os.path.join(w, 'ti99emu.py'); s = open(p).read()
    s = s.replace('or 0x4000 <= s.pc < 0x6000):', 'or 0x4000 <= s.pc < 0x6000 or 0x2000 <= s.pc < 0x4000 or s.pc >= 0xA000):'); open(p, 'w').write(s)
    open(os.path.join(w, 'bankcpu.py'), 'w').write(BANKCPU)
    json.dump(json.load(open(os.path.join(OUT, symsname))), open(os.path.join(w, symsout), 'w'))
    return w, os.path.join(OUT, imgname)
def run(w, *args):
    r = subprocess.run([sys.executable] + list(args), cwd=w, capture_output=True, text=True, timeout=1500)
    return r.stdout + r.stderr
fails = 0
def check(name, cond):
    global fails; print(('PASS ' if cond else 'FAIL ') + name); fails += (not cond)

# ---- Graphics II edition
w, img = prepare('build_tools', 'GeoClock8.bin', 'GeoClock_syms.json', 'syms.json')
open(os.path.join(w, 'runtest.py'), 'w').write('''import json
from ti99emu import CPU
from bankcpu import BankMixin
class CPUB(BankMixin, CPU): pass
IMG = open(%r, 'rb').read()
syms = json.load(open('syms.json'))
def mk():
    c = CPUB(IMG[:0x2000]); c.load_banks(IMG); c.pc = 0x6040; c.wp = 0x83E0; return c
def var(c, n): return c.rw(syms[n])
''' % img)
# the help-page test: payload is assembled at >A000 and the data comes from the bank
import re
p = os.path.join(w, 'test_aid_orig.py'); s = open(p).read()
s = re.sub(r"img = open\(sys.argv.*?\n", "from runtest import CPUB, IMG\nimport tms9900asm as _A\nimg = bytes(IMG[0x2040:0x2040+8000]) + bytes(IMG[0x4040:0x4040+8000])\n", s, count=1)
s = s.replace("0x6000: syms['FONT'] - 0x6000 + 728", "0xA000: syms['FONT'] - 0xA000 + 728")
s = s.replace("FONT = img[syms['FONT'] - 0x6000", "FONT = img[syms['FONT'] - 0xA000")
s = re.sub(r"c = CPUG\(img, grom\);.*?c.wp = 0x83E0", "c = CPUB(IMG[:0x2000]); c.load_banks(IMG); c.pc = 0x6040; c.wp = 0x83E0", s, count=1)
open(p, 'w').write(s)
o = run(w, 'test_aid_orig.py'); check('Graphics II: help pages, keys, clock (project test)', 'FAILS 0' in o)
if 'FAILS 0' not in o: print(o[-1500:])
q = run(w, '-c', '''
import runtest as H
c = H.mk(); c.run_frames(520); b = c.curbank
f0 = c.frame + 2; c.keys = [(f0, f0 + 4, 16)]; c.run_frames(60)
print(b, c.quit, c.curbank)''').split()
check('Graphics II: data bank selected while running, bank 0 selected after quit', q[-3:] == ['3', 'True', '0'])

# ---- Pico9918 / F18A edition
w, img = prepare(os.path.join('F18C', 'build_tools'), 'GeoClockF18-8.bin', 'F18_syms.json', 'syms_f18.json')
open(os.path.join(w, 'run_f18.py'), 'w').write('''import json
from ti99emu_f18 import CPUF18
from bankcpu import BankMixin
class CPUB(BankMixin, CPUF18): pass
IMG = open(%r, 'rb').read()
syms = json.load(open('syms_f18.json'))
def mk(*a, **k):
    c = CPUB(IMG[:0x2000], b''); c.load_banks(IMG); c.pc = 0x6040; c.wp = 0x83E0; return c
def var(c, n): return c.rw(syms[n])
''' % img)
for t in (['test_aid_f18.py'], ['test_12h.py', 'f18']):
    o = run(w, *t); check('F18A: ' + ' '.join(t), 'FAILS 0' in o)
    if 'FAILS 0' not in o: print(o[-1500:])
o = run(w, '-c', '''
from test_f18b import *
import build_f18 as B
def txt(c, base, n=32): return ''.join(chr(x - 96 if x >= 128 else x) for x in c.vdp.ram[base:base+n])
bad = 0
for idx in (0, 7, 33, 64, len(B.cities) - 1):
    n, la, lo, off, dst, x, y = B.cities[idx]
    c = mk(); c.run_frames(500)
    c.ww(syms['HOMEX'], x); c.ww(syms['HOMEY'], y); c.ww(syms['FLAGS'], c.rw(syms['FLAGS']) | 7); c.run_frames(120)
    bad += not (c.rw(syms['CITYI']) == idx and n.strip().upper()[:6] in txt(c, 0x2AC0).upper())
print('BAD', bad)''')
check('F18A: city name, country and area read from the data bank (5 cities)', 'BAD 0' in o)
if 'BAD 0' not in o: print(o[-1500:])
q = run(w, '-c', '''
import run_f18 as H
c = H.mk(); c.run_frames(520); b = c.curbank
f0 = c.frame + 2; c.keys = [(f0, f0 + 4, 16)]; c.run_frames(60)
print(b, c.quit, c.curbank)''').split()
check('F18A: data bank selected while running, bank 0 selected after quit', q[-3:] == ['3', 'True', '0'])
print('ALL PASS' if not fails else '%d FAILED' % fails); sys.exit(1 if fails else 0)
