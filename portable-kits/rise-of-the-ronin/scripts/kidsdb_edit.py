#!/usr/bin/env python3
"""Edit a kidsobjdb payload (little-endian IDOK objects) for a loose RONPATCHER override named 0x<hash>.kidsobjdb.

  replace <in> <out> <object>:<old u32>:<new u32> [...]     same-size hash replacement inside the named objects
      runtime materials (0x2082ad97): <assignment object or variant table>:<old material object>:<new material object>
      physics link     (0xb290631c): <model object>:<old registry>:<donor registry>  and  :<old count table>:<donor count table>
  add-row <in> <out> --object H --group H --material H      one row for an assignment object whose material table is empty
                                                            (0x2082ad97, type 0xc4b9b28d; the file grows)
  show    <in> <object> [...]                               type and properties of the objects

All ids are hexadecimal. Every other object stays byte-identical. Existing output files are never overwritten.
Take the payload from the running game version; both tables are shared by the whole game and must be rebuilt after an update.
"""
import argparse
import json
import struct
from pathlib import Path

ASSIGNMENT, HEADER = 0xC4B9B28D, 28
PAIRS, GROUPS, MATERIALS, MODE = 0x34CF9E5C, 0xCEE5DDAE, 0x5EDA237E, 0x6AB12F24
SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 8: 4, 10: 8, 12: 12, 13: 16}


def objects(data):
    """{object id: (offset, size, type)}"""
    out, p = {}, HEADER
    while p < len(data):
        size = struct.unpack_from('<I', data, p + 8)[0]
        if size < 12:
            raise ValueError(f'bad record size at {p:#x}')
        if data[p:p + 8] == b'IDOK0000':
            name, kind = struct.unpack_from('<2I', data, p + 12); out[name] = (p, size, kind)
        p = (p + size + 3) & ~3
    return out


def properties(data, at, size):
    """[[type, count, property id, raw bytes]]"""
    n = struct.unpack_from('<I', data, at + 20)[0]; q = at + 24 + 12 * n; out = []
    for i in range(n):
        kind, count, prop = struct.unpack_from('<3I', data, at + 24 + 12 * i); k = SIZES[kind] * count
        out.append([kind, count, prop, bytes(data[q:q + k])]); q += k
    if q != at + size:
        raise ValueError('property table does not fill the object')
    return out


def replace(data, specs):
    out, objs, report = bytearray(data), objects(data), []
    for name, old, new in specs:
        at, size, _ = objs[name]; hits = []; needle = struct.pack('<I', old); i = data.find(needle, at + 24, at + size)
        while i >= 0:
            struct.pack_into('<I', out, i, new); hits.append(i - at); i = data.find(needle, i + 4, at + size)
        if not hits:
            raise ValueError(f'{old:#x} is not in object {name:#x}')
        report.append({'object': hex(name), 'old': hex(old), 'new': hex(new), 'offsets': hits})
    return bytes(out), report


def add_row(data, name, group, material):
    at, size, kind = objects(data)[name]
    if kind != ASSIGNMENT:
        raise ValueError('not an assignment object')
    add = {PAIRS: (group, material), GROUPS: (group,), MATERIALS: (material,)}; props = properties(data, at, size); done = 0
    for p in props:
        if p[2] in add:
            if p[0] != 5 or p[1]:
                raise ValueError('the material table is not empty')
            p[1], p[3] = len(add[p[2]]), struct.pack(f'<{len(add[p[2]])}I', *add[p[2]]); done += 1
        if p[2] == MODE:
            p[3] = struct.pack('<I', 2); done += 1
    if done != 4:
        raise ValueError('unexpected property set')
    rec = bytearray(data[at:at + 24]) + b''.join(struct.pack('<3I', *p[:3]) for p in props) + b''.join(p[3] for p in props)
    struct.pack_into('<I', rec, 8, len(rec)); end = (at + size + 3) & ~3
    out = bytearray(data[:at] + bytes(rec) + b'\0' * (-len(rec) % 4) + data[end:])
    where = [k for k in range(8, HEADER, 4) if struct.unpack_from('<I', data, k)[0] == len(data)]
    if len(where) != 1:
        raise ValueError('file size field not found')
    struct.pack_into('<I', out, where[0], len(out)); return bytes(out)


def write_new(path, data):
    if path.exists():
        raise SystemExit(f'refusing to overwrite {path}')
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)


def main():
    h = lambda s: int(s, 16)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    r = sub.add_parser('replace'); r.add_argument('src', type=Path); r.add_argument('out', type=Path); r.add_argument('specs', nargs='+')
    a = sub.add_parser('add-row'); a.add_argument('src', type=Path); a.add_argument('out', type=Path)
    for k in ('--object', '--group', '--material'):
        a.add_argument(k, required=True, type=h)
    s = sub.add_parser('show'); s.add_argument('src', type=Path); s.add_argument('objects', nargs='+', type=h)
    args = ap.parse_args(); data = args.src.read_bytes()
    if args.command == 'replace':
        out, report = replace(data, [tuple(int(x, 16) for x in t.split(':')) for t in args.specs]); write_new(args.out, out); print(json.dumps(report, indent=1))
    elif args.command == 'add-row':
        out = add_row(data, args.object, args.group, args.material); write_new(args.out, out); print(json.dumps({'bytes': [len(data), len(out)]}))
    else:
        objs = objects(data)
        for n in args.objects:
            at, size, kind = objs[n]
            print(hex(n), 'type', hex(kind), 'bytes', size)
            for t, c, p, raw in properties(data, at, size):
                print(f'  {p:#010x} type {t} x{c}', [hex(v) for v in struct.unpack(f'<{c}I', raw)] if t in (4, 5) else raw.hex())


if __name__ == '__main__':
    main()
