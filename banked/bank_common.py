"""Shared helpers: turn GeoClock's GROM reads into reads from a selected ROM data bank, build the banked image."""
import re, math

def convert_grom(src):
    """GROM address/read instructions -> pointer in RAM (GP) + plain reads from the ROM window.
    GRMWA pair  : MOVB R1,@GRMWA / SWPB R1 / MOVB R1,@GRMWA     -> MOV R1,@GP / SWPB R1
    MOVB @GRMRD,Rn                                              -> MOV @GP,Rn / INC @GP / MOVB *Rn,Rn
    MOVB @GRMRD,@VDPWD                                          -> via R0 (saved in GT)"""
    src, n1 = re.subn(r'^(\S*[ ]+)MOVB R1,@GRMWA\n([ ]+)SWPB R1\n[ ]+MOVB R1,@GRMWA\n',
                      r'\1MOV R1,@GP\n\2SWPB R1\n', src, flags=re.M)
    src, n2 = re.subn(r'^(\S*[ ]+)MOVB @GRMRD,(R\d+)[ ]*$',
                      r'\1MOV @GP,\2\n       INC @GP\n       MOVB *\2,\2', src, flags=re.M)
    src, n3 = re.subn(r'^(\S*[ ]+)MOVB @GRMRD,@VDPWD[ ]*$',
                      r'\1MOV R0,@GT\n       MOV @GP,R0\n       INC @GP\n       MOVB *R0,@VDPWD\n       MOV @GT,R0', src, flags=re.M)
    left = [l for l in src.split('\n') if ('GRMRD' in l or 'GRMWA' in l) and 'EQU' not in l]
    assert not left, left
    return src, (n1, n2, n3)

def bank0_on_quit(src):
    """select bank 0 before the console reset, so the TI menu sees the cartridge header again (BANK0)"""
    src, n = re.subn(r'^(\S*[ ]+)BLWP @0[ ]*$', r'\1CLR @>6000\n       BLWP @0', src, flags=re.M)
    assert n == 1, n
    return src

def strip_header(src, name_text):
    """cut 'AORG >6000 ... EVEN' header; code now starts at >A000 in RAM"""
    a = src.index('       AORG >6000'); b = src.index('       EVEN', a) + len('       EVEN\n')
    return src[:a] + 'GP     EQU >3000\nGT     EQU >3002\n       AORG >A000\n       CLR @DSEL\n       B @START\n' + src[b:]

def payload_bytes(out):
    lo = 0xA000; hi = max(out)
    assert min(out) >= lo
    b = bytearray(hi - lo + 1)
    for a, v in out.items(): b[a - lo] = v
    if len(b) & 1: b.append(0)
    return bytes(b)

BOOT = '''*
* GEOCLOCK banked-ROM boot: cartridge header, boot code (bank 0) and RAM loader.
* Free and open source.  Created by Claude for The Classic Geek, 2026.
*
       AORG >6000
       DATA >AA01,>0000,>0000,>600C,>0000,>0000
       DATA >0000,>7F80
       BYTE %(nlen)d
       TEXT '%(name)s'
       BYTE 0
       EVEN
       AORG >6040
BOOT   LIMI 0
       LWPI >8300
       LI   R0,LDRSRC
       LI   R1,>2000
       LI   R2,(LDREND-LDRSRC)/2
BC1    MOV  *R0+,*R1+
       DEC  R2
       JNE  BC1
       B    @>2000
LDRSRC LI   R5,>A000
       LI   R6,%(payw)d
       CLR  R7
LB1    INCT R7
       CLR  @>6000(R7)
       LI   R1,>6040
       LI   R2,4000
       C    R6,R2
       JHE  LB2
       MOV  R6,R2
LB2    S    R2,R6
LB3    MOV  *R1+,*R5+
       DEC  R2
       JNE  LB3
       MOV  R6,R6
       JNE  LB1
       B    @>A000
LDREND EQU $
       END
'''

def make_image(asm, payload, datas, name):
    """banks: 0 boot | 1..nb payload | then each data image (list of (offset_in_window, bytes)) | pad to power of two"""
    CH = 0x1F80 - 0x40
    nb = math.ceil(len(payload) / CH); assert nb <= 3
    boot_src = BOOT % dict(name=name, nlen=len(name), payw=len(payload) // 2)
    out, _ = asm.assemble(boot_src)
    boot = asm.to_image(out, base=0x6000, size=0x2000, fill=0xFF)
    stub = bytes.fromhex('04e0600004606040')
    banks = [bytearray(boot)]
    for i in range(nb):
        b = bytearray(b'\xff' * 0x2000); c = payload[i*CH:(i+1)*CH]; b[0x40:0x40+len(c)] = c; banks.append(b)
    for off, data in datas:
        assert off + len(data) <= 0x1F80, (off, len(data))
        b = bytearray(b'\xff' * 0x2000); b[off:off+len(data)] = data; banks.append(b)
    n = 1
    while n < len(banks): n *= 2
    while len(banks) < n: banks.append(bytearray(b'\xff' * 0x2000))
    for b in banks: b[0x1F80:0x1F88] = stub
    return b''.join(bytes(b) for b in banks), nb
