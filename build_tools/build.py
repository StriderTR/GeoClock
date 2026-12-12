import tms9900asm as A, gendata
code = open('geoclock_code.a99').read()
text = open('geoclock_text.a99').read()
import aidtext
aidp, NPG = aidtext.orig_pages()
src = code + '\n* ---- strings\n' + text + '\n' + gendata.generate() + '\nNPGH   EQU %d\nG_AID  EQU >6100\nG_LC   EQU >7000\n' % (NPG * 256) + '       END\n'
open('geoclock.a99','w').write(src)
out, syms = A.assemble(src)
img = A.to_image(out)
open('GEOCLOCKC.bin','wb').write(img)
print('last used address >%04X  (%d bytes used of 8192)' % (max(out), max(out)-0x6000+1))
import json; json.dump(syms, open('syms.json','w'))
g = bytearray(b'\x00GCA'.ljust(256, b'\x00') + aidp); g += bytes(0x1000 - len(g)); g += bytes(gendata.font_bytes()[520:]); g += bytes(8192 - len(g)); assert len(g) == 8192
open('GEOCLOCKG.bin','wb').write(g)
# manual-only edition: no clock request at start-up
assert 'AUTOSYNC EQU 1 ' in src
open('GEOCLOCK-MANUALC.bin','wb').write(A.to_image(A.assemble(src.replace('AUTOSYNC EQU 1 ','AUTOSYNC EQU 0 '))[0]))
