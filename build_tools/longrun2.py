import datetime, sys
import tms9900asm as A
import longrun as L
from runtest import mk, var, syms
def build_dsr(path):
    out, dsyms = A.assemble(open(path).read()); return bytearray(A.to_image(out, base=0x4000)), dsyms
def run(hours, zone_hh, clock_fn, dsr_path='fakedsr.a99'):
    img, dsyms = build_dsr(dsr_path)
    L.DSRIMG[:] = img; L.dsyms.clear(); L.dsyms.update(dsyms)
    return L.run(hours, zone_hh, True, glitch=clock_fn)
