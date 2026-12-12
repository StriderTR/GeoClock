#!/usr/bin/env python3
"""Tiny TMS9900 assembler (subset, xas99-style syntax) for the GeoClock build."""
import re, sys

F1 = {'SZC':0x4000,'SZCB':0x5000,'S':0x6000,'SB':0x7000,'C':0x8000,'CB':0x9000,
      'A':0xA000,'AB':0xB000,'MOV':0xC000,'MOVB':0xD000,'SOC':0xE000,'SOCB':0xF000}
F3 = {'COC':0x2000,'CZC':0x2400,'XOR':0x2800,'MPY':0x3800,'DIV':0x3C00}
F6 = {'BLWP':0x0400,'B':0x0440,'X':0x0480,'CLR':0x04C0,'NEG':0x0500,'INV':0x0540,
      'INC':0x0580,'INCT':0x05C0,'DEC':0x0600,'DECT':0x0640,'BL':0x0680,
      'SWPB':0x06C0,'SETO':0x0700,'ABS':0x0740}
F5 = {'SRA':0x0800,'SRL':0x0900,'SLA':0x0A00,'SRC':0x0B00}
F8 = {'LI':0x0200,'AI':0x0220,'ANDI':0x0240,'ORI':0x0260,'CI':0x0280}
J  = {'JMP':0x1000,'JLT':0x1100,'JLE':0x1200,'JEQ':0x1300,'JHE':0x1400,'JGT':0x1500,
      'JNE':0x1600,'JNC':0x1700,'JOC':0x1800,'JNO':0x1900,'JL':0x1A00,'JH':0x1B00,'JOP':0x1C00}

class AsmError(Exception): pass

def strip_comment(line):
    if line.startswith('*'): return ''
    out, q = [], False
    for ch in line:
        if ch == "'": q = not q
        if ch == ';' and not q: break
        out.append(ch)
    return ''.join(out).rstrip()

def split_args(s):
    args, cur, depth, q = [], '', 0, False
    for ch in s:
        if ch == "'": q = not q
        if not q:
            if ch == '(': depth += 1
            if ch == ')': depth -= 1
            if ch == ',' and depth == 0:
                args.append(cur.strip()); cur = ''; continue
        cur += ch
    if cur.strip(): args.append(cur.strip())
    return args

def ev(expr, syms, pc, strict):
    def rep(m):
        t = m.group(0)
        if t.startswith('>'): return str(int(t[1:], 16))
        if t.startswith("'"): return str(ord(t[1]))
        if t == '$': return str(pc)
        if t[0].isdigit(): return t
        if t in syms: return str(syms[t])
        if strict: raise AsmError('undefined symbol ' + t)
        return '0'
    e = re.sub(r">[0-9A-Fa-f]+|'.'|\$|[A-Za-z_][A-Za-z0-9_]*|\d+", rep, expr)
    try: return int(eval(e, {'__builtins__': {}}, {}))
    except Exception as ex: raise AsmError('bad expression %r (%s)' % (expr, ex))

def parse_operand(a):
    """returns (mode, reg, expr or None)"""
    u = a.upper()
    if re.fullmatch(r'R(\d+)', u) and int(u[1:]) < 16: return (0, int(u[1:]), None)
    m = re.fullmatch(r'\*R(\d+)(\+?)', u)
    if m: return (3 if m.group(2) else 1, int(m.group(1)), None)
    if a.startswith('@'):
        m = re.fullmatch(r'@(.*)\(R(\d+)\)', a, re.I)
        if m: return (2, int(m.group(2)), m.group(1))
        return (2, 0, a[1:])
    raise AsmError('bad operand ' + a)

def assemble(text, org_default=0x6000):
    lines = text.split('\n')
    syms = {}
    result = None
    for pas in (1, 2):
        pc = org_default; out = {}   # addr -> byte
        seen_labels = set()
        strict = (pas == 2)
        def emit_word(w):
            nonlocal pc
            if pc & 1: pc += 1
            out[pc] = (w >> 8) & 255; out[pc+1] = w & 255; pc += 2
        def emit_byte(b):
            nonlocal pc
            out[pc] = b & 255; pc += 1
        for ln, raw in enumerate(lines, 1):
            try:
                line = strip_comment(raw)
                if not line.strip(): continue
                label = None
                if not line[0].isspace():
                    parts = line.split(None, 1)
                    label = parts[0].rstrip(':')
                    line = parts[1] if len(parts) > 1 else ''
                line = line.strip()
                if line:
                    mo = line.split(None, 1)
                    op = mo[0].upper(); rest = mo[1].strip() if len(mo) > 1 else ''
                else: op = ''; rest = ''
                if op != 'TEXT' and rest:
                    q = False; cut = len(rest)
                    for i, ch in enumerate(rest):
                        if ch == "'": q = not q
                        if ch.isspace() and not q: cut = i; break
                    rest = rest[:cut]
                if op == 'EQU':
                    syms[label] = ev(rest, syms, pc, False if pas == 1 else True); continue
                if op in ('DATA','AORG','EVEN') or op in F1 or op in F3 or op in F6 or op in F5 or op in F8 or op in J or op in ('LWPI','LIMI','STWP','STST','RT','RTWP','NOP','SBO','SBZ','TB','LDCR','STCR'):
                    if op != 'AORG' and (pc & 1): pc += 1
                if label:
                    if pas == 1 and label in seen_labels: raise AsmError('duplicate label ' + label)  # DUPCHK
                    seen_labels.add(label); syms[label] = pc
                if not op: continue
                args = split_args(rest)
                E = lambda x: ev(x, syms, pc, strict)
                if op == 'AORG': pc = E(args[0])
                elif op == 'EVEN':
                    if pc & 1: pc += 1
                elif op == 'END': break
                elif op == 'DATA':
                    for a in args: emit_word(E(a) & 0xFFFF)
                elif op == 'BYTE':
                    for a in args: emit_byte(E(a))
                elif op == 'TEXT':
                    s = rest.strip()
                    assert s[0] == "'" and s[-1] == "'", 'TEXT needs quotes'
                    for ch in s[1:-1].replace("''", "'"): emit_byte(ord(ch))
                elif op == 'BSS': pc += E(args[0])
                elif op in F1:
                    s = parse_operand(args[0]); d = parse_operand(args[1])
                    emit_word(F1[op] | (d[0] << 10) | (d[1] << 6) | (s[0] << 4) | s[1])
                    if s[2] is not None: emit_word(E(s[2]) & 0xFFFF)
                    if d[2] is not None: emit_word(E(d[2]) & 0xFFFF)
                elif op in F3:
                    s = parse_operand(args[0]); d = parse_operand(args[1])
                    assert d[0] == 0
                    emit_word(F3[op] | (d[1] << 6) | (s[0] << 4) | s[1])
                    if s[2] is not None: emit_word(E(s[2]) & 0xFFFF)
                elif op in ('LDCR','STCR'):
                    sop = parse_operand(args[0]); n = E(args[1])
                    emit_word({'LDCR':0x3000,'STCR':0x3400}[op] | ((n & 15) << 6) | (sop[0] << 4) | sop[1])
                    if sop[2] is not None: emit_word(E(sop[2]) & 0xFFFF)
                elif op in F6:
                    s = parse_operand(args[0])
                    emit_word(F6[op] | (s[0] << 4) | s[1])
                    if s[2] is not None: emit_word(E(s[2]) & 0xFFFF)
                elif op in F5:
                    r = parse_operand(args[0]); c = E(args[1])
                    emit_word(F5[op] | ((c & 15) << 4) | r[1])
                elif op in F8:
                    r = parse_operand(args[0])
                    emit_word(F8[op] | r[1]); emit_word(E(args[1]) & 0xFFFF)
                elif op in ('LWPI','LIMI'):
                    emit_word({'LWPI':0x02E0,'LIMI':0x0300}[op]); emit_word(E(args[0]) & 0xFFFF)
                elif op in ('STWP','STST'):
                    emit_word({'STWP':0x02A0,'STST':0x02C0}[op] | parse_operand(args[0])[1])
                elif op in ('SBO','SBZ','TB'):
                    emit_word({'SBO':0x1D00,'SBZ':0x1E00,'TB':0x1F00}[op] | (E(args[0]) & 255))
                elif op == 'RT': emit_word(0x045B)
                elif op == 'RTWP': emit_word(0x0380)
                elif op == 'NOP': emit_word(0x1000)
                elif op in J:
                    tgt = E(args[0])
                    if tgt & 1: raise AsmError('odd jump target')
                    d = (tgt - (pc + 2)) // 2
                    if pas == 2 and not (-128 <= d <= 127): raise AsmError('jump out of range (%d) to %s' % (d, args[0]))
                    emit_word(J[op] | (d & 255))
                else: raise AsmError('unknown op ' + op)
            except AsmError as e:
                raise AsmError('line %d: %s\n   %s' % (ln, e, raw))
        result = out
    return result, syms

def to_image(out, base=0x6000, size=0x2000, fill=0x00):
    img = bytearray([fill]) * size
    for a, b in out.items():
        if not (base <= a < base + size): raise AsmError('address %04X outside image' % a)
        img[a - base] = b
    return bytes(img)

if __name__ == '__main__':
    out, syms = assemble(open(sys.argv[1]).read())
    open(sys.argv[2], 'wb').write(to_image(out))
    print('assembled, last address >%04X' % max(out))
