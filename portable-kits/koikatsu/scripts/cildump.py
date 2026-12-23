# CIL disassembler for .NET plugins when ilspycmd will not run (CET crash on this PC): pip install dnfile dncil
# usage: python cildump.py <dll> [Type::Method substrings...]
import sys, dnfile
from dncil.cil.body import CilMethodBody
from dncil.cil.body.reader import CilMethodBodyReaderBase
from dncil.clr.token import Token, StringToken, InvalidToken
from dncil.cil.error import MethodBodyFormatError

class R(CilMethodBodyReaderBase):
    def __init__(self, pe, row):
        self.pe = pe; self.offset = pe.get_offset_from_rva(row.Rva)
    def read(self, n):
        d = self.pe.get_data(self.pe.get_rva_from_offset(self.offset), n); self.offset += n; return d
    def tell(self): return self.offset
    def seek(self, o): self.offset = o; return o

pe = dnfile.dnPE(sys.argv[1])
def tokname(tok):
    try:
        if isinstance(tok, StringToken):
            v = pe.net.user_strings.get(tok.rid); return repr(getattr(v, "value", v))
        t = tok.table; rid = tok.rid
        tbl = {0x0A: 'MemberRef', 0x06: 'MethodDef', 0x04: 'Field', 0x01: 'TypeRef', 0x02: 'TypeDef', 0x2B: 'MethodSpec', 0x1B: 'TypeSpec'}.get(t)
        if tbl is None: return str(tok)
        row = getattr(pe.net.mdtables, tbl).rows[rid - 1]
        if tbl == 'MemberRef':
            cls = row.Class.row
            cn = getattr(cls, 'TypeName', None) or '?'
            return f'{cn}::{row.Name}'
        if tbl == 'MethodSpec':
            m = row.Method.row; return f'spec:{getattr(m, "Name", "?")}'
        return str(getattr(row, 'Name', None) or getattr(row, 'TypeName', tok))
    except Exception as e:
        return f'{tok}'
want = sys.argv[2:]
types = pe.net.mdtables.TypeDef.rows
for td in types:
    for mi in td.MethodList:
        m = mi.row
        full = f'{td.TypeName}::{m.Name}'
        if want and not any(w in full for w in want): continue
        if not m.Rva: continue
        try:
            body = CilMethodBody(R(pe, m))
        except MethodBodyFormatError as e:
            continue
        print(f'==== {full}')
        for ins in body.instructions:
            op = ins.operand
            s = tokname(op) if isinstance(op, Token) else ('' if op is None else str(op))
            print(f'  {ins.offset:04x} {ins.opcode.name:12s} {s}')
