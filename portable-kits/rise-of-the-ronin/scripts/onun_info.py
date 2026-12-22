#!/usr/bin/env python3
"""NUNO (ONUN) reader for Rise of the Ronin (chunk version 0035) and the FM1G counters that go with it.

  onun_info.py info  <model.g1m|g1h> [...]   list type-4 bone chains (id, parent bone, chains, points, colliders, anchors)
  onun_info.py check <model.g1m|g1h> [...]   compare the FM1G counters with what the other chunks hold; exit 1 on a mismatch

The rules hold without exception on the seven vanilla models with type-4 chains they were measured on. A model whose counters
disagree with its chunks crashes while loading a save (0xC0000005) or on the title screen.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g1m_tool as gt  # noqa: E402

CHAINS, CLOTH = 0x30004, 0x30005


def chain_entries(model):
    """Type-4 entries of a parsed model. Header word +20 is the number of anchor records and may be 0 in this game."""
    chunk = model.chunks.get('ONUN')
    if chunk is None:
        return []
    d, p, out = model.data, chunk.offset + 16, []
    for _ in range(gt.u32(d, chunk.offset + 12)):
        kind, size, count = struct.unpack_from('<3I', d, p)
        if kind == CHAINS:
            q = p + 12
            for _ in range(count):
                parent, points, chains, lists, points2, anchors, eid = struct.unpack_from('<7I', d, q)
                fixed = gt.u32(d, q + 40)          # parameter block size - 12: 156 on most models, 136 on some
                r = q + 40 + fixed
                starts = struct.unpack_from(f'<{chains}I', d, r); r += 40 * chains
                pos = [struct.unpack_from('<3f', d, r + 28 * i) for i in range(points)]; r += 28 * points
                groups = struct.unpack_from(f'<{lists}I', d, r); r += 4 * lists
                joints = [struct.unpack_from('<2I', d, r + 8 * i)[1] for i in range(points)]; r += 8 * points
                recs = []
                for _ in range(anchors):
                    first, _flags, _four, n = struct.unpack_from('<4I', d, r)
                    recs.append({'first_point': first, 'bones': [struct.unpack_from('<If', d, r + 16 + 8 * j) for j in range(n)]})
                    r += 16 + 8 * n
                out.append({'id': eid, 'parent': parent, 'chains': chains, 'points': points, 'points_word20': points2, 'starts': list(starts),
                            'positions': pos, 'collider_groups': list(groups), 'joints': joints, 'anchors': recs,
                            'parameter_size': fixed, 'parameters': d[q + 28:q + 40 + fixed]})
                q = r
            assert q == p + size, 'type-4 block size does not match its entries'
        p += size
    assert p == chunk.end, 'ONUN size does not match its blocks'
    return out


def expected_counters(model):
    """{FM1G byte offset: value the other chunks imply}."""
    d, e = model.data, chain_entries(model)
    joints, id_space, groups = struct.unpack_from('<HHI', d, model.chunks['SM1G'].offset + 20)
    want = {12: groups, 16: joints, 24: len(gt.binds(model)), 52: len(model.vertex_buffers), 56: len(model.attributes),
            64: len(model.palettes), 68: sum(len(p) for p in model.palettes), 72: len(model.index_buffers),
            76: len(model.submeshes), 80: len(model.submeshes)}
    lloc = model.chunks.get('LLOC')
    if lloc is not None:
        lists = gt.u32(d, lloc.offset + 24); o = lloc.offset + 28; n = 0
        for _ in range(lists):
            k = gt.u32(d, o + 4); n += k; o += 8 + 112 * k
        want.update({96: lists, 100: n})
    if e:
        points, chains = sum(x['points'] for x in e), sum(x['chains'] for x in e)
        anchors = [a for x in e for a in x['anchors']]
        want.update({136: id_space, 276: len(e), 280: points, 284: chains, 288: sum(len(x['collider_groups']) for x in e),
                     292: points, 320: sum(x['parameter_size'] for x in e), 328: len(anchors), 332: sum(16 + 8 * len(a['bones']) for a in anchors)})
    return want


def mismatches(model):
    f = model.chunks['FM1G']
    return {k: {'fm1g': gt.u32(model.data, f.offset + k), 'expected': v} for k, v in expected_counters(model).items()
            if f.offset + k + 4 <= f.end and gt.u32(model.data, f.offset + k) != v}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=('info', 'check')); ap.add_argument('files', nargs='+', type=Path)
    a = ap.parse_args(); bad = False; out = {}
    for path in a.files:
        m = max(gt.embedded_models(path.read_bytes()), key=lambda x: x.size)
        if a.command == 'info':
            out[path.name] = [{**{k: x[k] for k in ('id', 'parent', 'chains', 'points', 'collider_groups')},
                               'first_joint': x['joints'][0], 'anchor_bones': sorted({b for r in x['anchors'] for b, _ in r['bones']}),
                               'y_range': [round(min(p[1] for p in x['positions']), 2), round(max(p[1] for p in x['positions']), 2)]}
                              for x in chain_entries(m)]
        else:
            out[path.name] = mismatches(m); bad |= bool(out[path.name])
    print(json.dumps(out, indent=1))
    raise SystemExit(1 if bad else 0)


if __name__ == '__main__':
    main()
