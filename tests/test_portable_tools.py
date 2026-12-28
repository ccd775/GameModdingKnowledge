"""Synthetic fixtures only. No game installation or private model is required."""
from __future__ import annotations
import importlib.util
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
import ast

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
KITS = ROOT / 'portable-kits'


def module(game, name):
    path = KITS / game / 'scripts' / f'{name}.py'
    if game == 'common' and name == 'modkit':
        path = KITS / game / 'modkit.py'
    if not path.is_file():
        raise unittest.SkipTest(f'{game} is not included in this single-game export')
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


def cli(game, name, *args, ok=True):
    path = KITS / game / 'scripts' / f'{name}.py'
    if not path.is_file():
        raise unittest.SkipTest(f'{game} is not included in this single-game export')
    process = subprocess.run([sys.executable, '-B', str(path), *map(str, args)], capture_output=True, text=True)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{name}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def dds(width=4, height=4, mips=1, dxgi=None, payload=b'\0' * 8):
    header = bytearray(148 if dxgi is not None else 128)
    header[:4] = b'DDS '
    for offset, value in ((4, 124), (12, height), (16, width), (28, mips), (76, 32)):
        struct.pack_into('<I', header, offset, value)
    header[84:88] = b'DX10' if dxgi is not None else b'DXT1'
    if dxgi is not None:
        struct.pack_into('<5I', header, 128, dxgi, 3, 0, 1, 0)
    return bytes(header) + payload


def xbt(texture):
    header = struct.pack('<3I', 0x00584254, 123, 48) + b'\0' * 36
    return header + texture


def glb(points=None):
    binary, accessors, views = bytearray(), [], []
    def add(values, fmt, component, kind):
        while len(binary) % 4: binary.append(0)
        offset = len(binary)
        for row in values: binary.extend(struct.pack('<' + fmt, *row))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(binary) - offset})
        accessors.append({'bufferView': len(views) - 1, 'componentType': component, 'count': len(values), 'type': kind})
        return len(accessors) - 1
    attrs = {
        'POSITION': add(points or [(0,0,0),(1,0,0),(0,1,0)], '3f', 5126, 'VEC3'),
        'NORMAL': add([(0,0,1)] * 3, '3f', 5126, 'VEC3'),
        'TEXCOORD_0': add([(0,0),(1,0),(0,1)], '2f', 5126, 'VEC2'),
        'JOINTS_0': add([(0,0,0,0)] * 3, '4B', 5121, 'VEC4'),
        'WEIGHTS_0': add([(1,0,0,0)] * 3, '4f', 5126, 'VEC4'),
        'COLOR_0': add([(1,1,1,1)] * 3, '4f', 5126, 'VEC4')}
    indices = add([(0,),(1,),(2,)], 'H', 5123, 'SCALAR')
    identity = (1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
    ibms = add([identity], '16f', 5126, 'MAT4')
    while len(binary) % 4: binary.append(0)
    document = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(binary)}],
                'bufferViews': views, 'accessors': accessors, 'materials': [{'name': 'Synthetic'}],
                'nodes': [{'name':'root'}, {'name':'mesh_0', 'mesh':0, 'skin':0}],
                'skins':[{'joints':[0], 'inverseBindMatrices':ibms}], 'scenes':[{'nodes':[0,1]}], 'scene':0,
                'meshes':[{'name':'mesh_0', 'primitives':[{'attributes':attrs, 'indices':indices, 'material':0}]}]}
    encoded = json.dumps(document).encode()
    encoded += b' ' * (-len(encoded) % 4)
    body = struct.pack('<II', len(encoded), 0x4E4F534A) + encoded + struct.pack('<II', len(binary), 0x004E4942) + binary
    return struct.pack('<4sII', b'glTF', 2, len(body) + 12) + body


class PortableTools(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding portable ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_project_resume_and_no_overwrite(self):
        m = module('common', 'modkit')
        project = self.root / 'project'
        m.initialize(project, 'left-4-dead-2')
        m.checkpoint(project, 'inspect-1', 'research', 'Need a target rig', ['project.json'])
        self.assertEqual(m.read_json(project/'history/inspect-1.json')['status'], 'research')
        with self.assertRaises(FileExistsError): m.initialize(project, 'left-4-dead-2')
        with self.assertRaises(FileExistsError): m.checkpoint(project, 'inspect-1', 'pass', '', [])

    def test_manifest_drift_and_deterministic_zip(self):
        m = module('common', 'modkit')
        data = self.root/'data'; data.mkdir(); (data/'space name.txt').write_text('synthetic')
        manifest = self.root/'manifest.json'
        m.inventory(data, manifest)
        self.assertEqual(len(m.verify(data, manifest)), 1)
        a = m.package(data, manifest, self.root/'one.zip')
        b = m.package(data, manifest, self.root/'two.zip')
        self.assertEqual(a['sha256'], b['sha256'])
        (data/'extra.txt').write_text('unexpected')
        with self.assertRaises(ValueError): m.verify(data, manifest)

    def test_empty_and_escape_refused(self):
        m = module('common', 'modkit')
        with self.assertRaises(ValueError): m.inventory(self.root, self.root/'manifest.json')
        for path in ('../escape', '/absolute', 'X:/escape', 'x\\escape'):
            with self.assertRaises(ValueError): m.relative_file(self.root, path)

    def test_xbt_payload_roundtrip(self):
        source = self.root/'low.xbt'; source.write_bytes(xbt(dds()))
        extracted = self.root/'texture.dds'; output = self.root/'result.xbt'
        cli('watch-dogs','xbt_tool','extract',source,extracted)
        cli('watch-dogs','xbt_tool','inject',source,extracted,output)
        self.assertEqual(source.read_bytes(), output.read_bytes())
        cli('watch-dogs','xbt_tool','inject',source,extracted,source,ok=False)
        extracted.write_bytes(dds(width=8))
        cli('watch-dogs','xbt_tool','inject',source,extracted,self.root/'bad.xbt',ok=False)

    def test_prim_roundtrip_positive_and_negative(self):
        m = module('hitman-world-of-assassination', 'compare_prim_roundtrip')
        source = self.root/'0000000000000001.PRIM.glb'; source.write_bytes(glb())
        output = self.root/'roundtrip.glb'; output.write_bytes(glb())
        self.assertEqual(m.compare(source, output)['status'], 'pass')
        output.write_bytes(glb([(0,0,0),(1.5,0,0),(0,1,0)]))
        self.assertEqual(m.compare(source, output)['status'], 'fail')

    def test_prim_validator_rejects_truncated_binary(self):
        source = self.root/'0000000000000001.PRIM.glb'; source.write_bytes(b'glTF')
        cli('hitman-world-of-assassination','validate_prim_glb',source,'--skip-meta',ok=False)

    def test_forge_rebuild_and_independent_extract(self):
        import lz4.block
        m = module('assassins-creed-black-flag', 'rebuild_forge_v50_patch')
        resource_type, resource_id = 0x85C817C3, 42
        def resource(payload):
            return struct.pack('<IQBQI', resource_type, len(payload)+12, 0, resource_id, resource_type) + payload
        asset = resource(b'synthetic ' * 80)
        index = m.build_bundle_index([{'object_id':resource_id, 'decoded_size':len(asset), 'reserved':b'\0'*6}], b'')
        first = m.encode_bms(index, 1, 65536, True, lz4.block)[0]
        second = m.encode_bms(asset, 1, 65536, False, lz4.block)[0]
        entry = first + second
        fat = m.FORGE_HEADER.size
        start = fat + m.FAT_HEADER.size
        toc = start + len(entry)
        data = m.FORGE_HEADER.pack(b'scimitar',0,50,fat,1,0) + m.FAT_HEADER.pack(1,toc,0xFFFFFFFFFFFFFFFF)
        data += entry + m.FAT_ROW.pack(start,resource_id,len(entry),resource_type)
        source = self.root/'source.forge'; source.write_bytes(data)
        replacement = self.root/'replacement.bin'; replacement.write_bytes(resource(b'replacement ' * 80))
        for name in ('one','two'):
            cli('assassins-creed-black-flag','rebuild_forge_v50_patch','--input',source,
                '--output',self.root/f'{name}.forge','--report',self.root/f'{name}.json','--replace',f'42={replacement}')
        self.assertEqual((self.root/'one.forge').read_bytes(), (self.root/'two.forge').read_bytes())
        cli('assassins-creed-black-flag','extract_forge_v50_bms',self.root/'one.forge',
            '--output-root',self.root/'decoded','--json-output',self.root/'extract.json','--markdown-output',self.root/'extract.md')
        report = json.loads((self.root/'extract.json').read_text())
        self.assertTrue(report['validation']['all_passed'])
        self.assertEqual(report['oodle']['libraries'], {})
        self.assertEqual(source.read_bytes(), data)
        with self.assertRaises(m.RebuildError): m.parse_outer_forge(data[:20])

    def test_l4d2_vta_custom_contract(self):
        source = self.root/'face.vta'; output = self.root/'scaled.vta'; smd = self.root/'ref.smd'
        source.write_text('version 1\nnodes\n0 "root" -1\nend\nskeleton\ntime 0\n0 0 0 0 0 0 0\n'
                          'time 1 # smile\n0 0 0 0 0 0 0\nend\nvertexanimation\ntime 0\n'
                          '0 0 0 0 0 0 1\n1 1 0 0 0 0 1\n2 0 1 0 0 0 1\ntime 1\n0 0 0 1 0 0 1\nend\n')
        smd.write_text('version 1\ntriangles\nmat\n0 0 0 0 0 0 1 0 0 0\n0 2 0 0 0 0 1 0 0 0\n0 0 2 0 0 0 1 0 0 0\nend\n')
        args = ['--input', source, '--output', output, '--reference-smd', smd,
                '--input-units-per-meter','1','--output-units-per-meter','2', '--report',self.root/'vta.json',
                '--expected-nodes','1','--expected-frames','2']
        cli('left-4-dead-2','rescale_vta',*args)
        self.assertIn('0 0.000000 0.000000 2.000000 0 0 1', output.read_text())
        cli('left-4-dead-2','rescale_vta',*args,ok=False)

    def test_vpk_crc_and_path_boundary(self):
        m = module('left-4-dead-2', 'extract_vpk_entries')
        source = self.root/'synthetic.vpk'; payload=b'synthetic payload'
        source.write_bytes(struct.pack('<III',0x55AA1234,1,0)+payload)
        row={'path':'models/test.bin','metadata_size':0,'archive_index':0x7FFF,'offset':0,'size':len(payload),'crc32':zlib.crc32(payload)}
        m.extract_one(source,self.root/'out',row,False)
        self.assertEqual((self.root/'out/models/test.bin').read_bytes(),payload)
        with self.assertRaises(ValueError): m.safe_destination(self.root,'../escape')
        row['crc32'] = 0
        with self.assertRaises(IOError): m.extract_one(source,self.root/'bad',row,False)

    def test_re4_pak_extract_and_corrupt_bounds(self):
        m = module('resident-evil-4-remake','re4_pak_analyze')
        payload = b'MESH' + b'synthetic '*80
        compressor=zlib.compressobj(wbits=-15); encoded=compressor.compress(payload)+compressor.flush()
        lo,hi = m.path_hash('natives/stm/synthetic.mesh.1')
        source=self.root/'test.pak'
        source.write_bytes(struct.pack('<4sIII',b'KPKA',4,1,0)+struct.pack('<6Q',lo|(hi<<32),64,len(encoded),len(payload),1,0)+encoded)
        output=self.root/'mesh.bin'
        cli('resident-evil-4-remake','re4_pak_analyze','extract-index',source,0,output)
        self.assertEqual(output.read_bytes(),payload)
        cli('resident-evil-4-remake','re4_pak_analyze','extract-index',source,-1,self.root/'bad',ok=False)
        source.write_bytes(source.read_bytes()[:64])
        with self.assertRaises(ValueError): m.read_entries(source)

    def test_hd2_triplet_and_lut(self):
        m=module('helldivers-2','stingray_archive')
        patch=self.root/'synthetic.patch_0'
        main=b'synthetic'
        data=bytearray(72); struct.pack_into('<4I',data,0,m.MAGIC,1,1,0)
        data.extend(struct.pack('<QQQII',0,m.UNIT_ID,1,0,0))
        data.extend(struct.pack('<7Q6I',1,m.UNIT_ID,184,0,0,0,0,len(main),0,0,0,0,1));data.extend(main)
        patch.write_bytes(data);Path(str(patch)+'.gpu_resources').write_bytes(b'');Path(str(patch)+'.stream').write_bytes(b'')
        cli('helldivers-2','inspect_patch',patch,'--report',self.root/'triplet.json')
        invalid=bytearray(data);struct.pack_into('<I',invalid,160,999999);patch.write_bytes(invalid)
        cli('helldivers-2','inspect_patch',patch,ok=False)
        payload=bytearray();w,h=23,8
        for mip in range(5):
            for row in range(h): payload.extend(struct.pack('<4e',float(row),0,0,1)*w)
            w,h=max(1,w//2),max(1,h//2)
        source=self.root/'lut.dds';source.write_bytes(dds(23,8,5,10,bytes(payload)))
        out=self.root/'collapsed.dds'
        cli('helldivers-2','collapse_lut_rows','--source-dds',source,'--source-row',3,'--output-dds',out,'--report',self.root/'lut.json')
        self.assertEqual(source.read_bytes()[:148],out.read_bytes()[:148])
        self.assertEqual(struct.unpack_from('<e',out.read_bytes(),148)[0],3.0)
        self.assertEqual(out.read_bytes()[148:148+184],out.read_bytes()[148+184:148+368])

    def test_all_cli_help(self):
        for path in KITS.glob('*/scripts/*.py'):
            if path.stem in ('stingray_archive','audit_blend_source'): continue
            if path.parents[1].name == 'ghost-of-tsushima' and got_missing(): continue
            if path.parents[1].name == 'horizon-forbidden-west' and hfw_missing(): continue
            if path.parents[1].name == 'god-of-war-ragnarok' and gowr_missing(): continue
            if path.parents[1].name == 'watch-dogs' and path.stem not in WD_STDLIB_SCRIPTS and wd_missing(pil=True): continue
            if path.parents[1].name == 'rise-of-the-ronin' and path.stem in RONIN_NUMPY_SCRIPTS and ronin_missing(): continue
            if path.parents[1].name == 'dragons-dogma-2' and path.stem in DD2_NUMPY_SCRIPTS and dd2_missing(): continue
            if path.parents[1].name == 'sifu' and sifu_missing(path.stem): continue
            if path.parents[1].name == 'marvels-spider-man-2' and sm2_missing(path.stem): continue
            if path.parents[1].name == 'days-gone' and dg_missing(path.stem): continue
            if path.parents[1].name == 'the-witcher-3' and w3_missing(path.stem): continue
            if path.parents[1].name == 'assassins-creed-odyssey' and aco_missing(path.stem): continue
            if path.parents[1].name == 'assassins-creed-unity' and acu_missing(path.stem): continue
            if path.parents[1].name == 'hogwarts-legacy' and hl_missing(path.stem): continue
            if path.parents[1].name == 'nioh-3' and n3_missing(path.stem): continue
            if path.parents[1].name == 'nioh-2' and n2_missing(path.stem): continue
            if path.parents[1].name == 'assassins-creed-syndicate' and acs_missing(path.stem): continue
            if path.parents[1].name == 'death-stranding-2' and ds2_missing(path.stem): continue
            if path.parents[1].name == 'zelda-tears-of-the-kingdom' and totk_missing(path.stem): continue
            if path.parents[1].name == 'koikatsu': continue   # project CLIs read sys.argv (no --help); see KoikatsuTools
            cli(path.parents[1].name,path.stem,'--help')


GOT_DEPENDENCIES = ('numpy', 'scipy', 'etcpak', 'texture2ddecoder', 'PIL')


def got_missing():
    return [m for m in GOT_DEPENDENCIES if importlib.util.find_spec(m) is None]


def got(name):
    """GoT builder module; skipped with the install hint when the kit's extra requirements are absent."""
    if not (KITS / 'ghost-of-tsushima').is_dir():
        raise unittest.SkipTest('ghost-of-tsushima is not included in this single-game export')
    if got_missing():
        raise unittest.SkipTest('pip install -r portable-kits/ghost-of-tsushima/requirements.txt (missing '
                                + ', '.join(got_missing()) + ')')
    return module('ghost-of-tsushima', name)


class GhostOfTsushimaTools(unittest.TestCase):
    """Builder modules on synthetic data. A full build needs the game install and a VRM and is not run here."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding got ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_got_psarc_stores_data_raw_and_aligned(self):
        arc = got('gotarc')
        files = [(f'/bitmaps/hero_kamakura_armor_chest_mtl.msac.{c}.synthetic.sps', bytes([i]) * (40 + i))
                 for i, c in enumerate('dnsg')]
        big = bytes((i * 7) % 251 for i in range(70000))
        files.append(('/meshes/hero_kamakura_armor_all_ranks.xmesh', big))
        out = self.root / 'mod.psarc'
        arc.write_psarc(str(out), files)
        raw = out.read_bytes()
        self.assertEqual(raw[:4], b'PSAR')
        for _, data in files[1:4]:                              # non-zero payloads: padding cannot fake a hit
            self.assertGreater(raw.find(data), 0)               # file data stored as is, not zlib
        self.assertEqual(raw.find(big) % 8192, 0)              # >= 64 KiB starts on an 8192 boundary
        back = arc.Psarc(str(out))
        for name, data in files:
            self.assertEqual(back.extract(name), data)
        back.s.f.close()                                     # Psarc keeps its stream open

    def test_got_weight_and_normal_packing(self):
        fmt = got('gotfmt')
        import numpy as np
        bones = np.array([[5, 7, 9, 0], [3, 0, 0, 0]])
        weights = np.array([[0.5, 0.3, 0.2, 0.0], [1.0, 0.0, 0.0, 0.0]])
        b, packed = fmt.quantize_weights(bones, weights)
        self.assertEqual(b[1].tolist(), [3, -1, -1, -1])
        implicit = 255 - packed[:, :3].astype(int).sum(1)       # bone 0 weight is not stored
        self.assertLessEqual(abs(implicit[0] - 127.5), 1)
        self.assertEqual(implicit[1], 255)
        v = np.random.default_rng(1).normal(size=(50, 3))
        v /= np.linalg.norm(v, axis=1, keepdims=True)
        q = fmt.pack_n10(v)
        dec = np.stack([q & 1023, (q >> 10) & 1023, (q >> 20) & 1023], 1) / 1023.0 * 2 - 1
        self.assertLess(np.abs(dec - v).max(), 2.0 / 1023)

    def test_got_decimate_keeps_border_and_faces(self):
        dec = got('decimate')
        import numpy as np
        n = 12
        g = np.stack(np.meshgrid(np.arange(n), np.arange(n), indexing='ij'), -1).reshape(-1, 2).astype(float)
        tris = []
        for i in range(n - 1):
            for j in range(n - 1):
                a, b, c, d = i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1
                tris += [(a, b, c), (a, c, d)]
        mesh = dict(pos=np.c_[g, np.zeros(len(g))], tris=np.array(tris), uv=g / (n - 1),
                    joints=np.zeros((len(g), 4), int), weights=np.tile([1.0, 0, 0, 0], (len(g), 1)))
        target = int(len(g) * 0.8)
        out, stats = dec.decimate(mesh, target)
        self.assertLessEqual(stats['verts'][1], target)
        border = {tuple(p) for p in g if p[0] in (0, n - 1) or p[1] in (0, n - 1)}
        self.assertTrue(border <= {tuple(p[:2]) for p in out['pos']})
        faces = {tuple(sorted(t)) for t in out['tris'].tolist()}
        self.assertEqual(len(faces), len(out['tris']))
        P, T = out['pos'], out['tris']
        normal_z = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])[:, 2]
        self.assertTrue((normal_z > 0).all())

    def test_got_atlas_pixels_follow_uv(self):
        atlas = got('atlas')
        import numpy as np
        from PIL import Image
        items = []
        for key, (cx, cy), blue in (('a', (21, 31), 60), ('b', (40, 12), 200)):
            grid = np.zeros((64, 64, 4), np.uint8)              # per-pixel gradient: any offset changes the colour
            grid[..., 0] = np.arange(64)[None, :] * 4
            grid[..., 1] = np.arange(64)[:, None] * 4
            grid[..., 2] = blue                                 # alpha stays 0: colour must survive resampling
            uv = np.array([[cx + 0.5, cy + 0.5], [cx - 5, cy - 6], [cx + 6, cy - 6], [cx + 6, cy + 6],
                           [cx - 5, cy + 6]]) / 64.0
            items.append(dict(img=Image.fromarray(grid, 'RGBA'), uv=uv, key=key,
                              tris=np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]])))
        # scale 1 is checked exactly (any one-pixel shift fails); the downscaled page only catches gross
        # mapping errors (axis swap, wrong scale), its tolerance allows about one page pixel of gradient
        for size, tol in ((64, 0), (24, 6)):
            page, uvs, info = atlas.build_page(items, (size, size))
            if size == 24:
                self.assertLess(info['scale'], 1.0)
            px = np.asarray(page.convert('RGBA')).astype(int)
            self.assertTrue((px[..., 2] > 0).all())             # empty page area is filled from the pieces
            for it, uv in zip(items, uvs):
                src = np.asarray(it['img']).astype(int)
                for k in (0, 1, 2, 3, 4):                       # centre and the four island corners
                    sx, sy = np.clip(np.floor(it['uv'][k] * 64 + (it['uv'][0] * 64 - it['uv'][k] * 64) * 0.2), 0, 63).astype(int)
                    x, y = np.clip(np.floor((uv[k] + (uv[0] - uv[k]) * 0.2) * size), 0, size - 1).astype(int)
                    with self.subTest(size=size, key=it['key'], vertex=k):
                        self.assertLessEqual(np.abs(px[y, x, :3] - src[sy, sx, :3]).max(), tol + 4 / info['scale'] * (tol > 0))

    def test_got_hang_pose_and_rest_solve(self):
        bk = got('build_karin')
        import numpy as np
        nb = bk.NBONES
        parents = [-1] * nb
        for side in (0, 1):
            ua, fa = (499, 505) if side == 0 else (546, 553)
            chain = [ua] + [b for b, _ in bk.LIMBS['leftUpperArm' if side == 0 else 'rightUpperArm'][2]]
            for p, c in zip(chain, chain[1:]):
                parents[c] = p
            parents[fa] = ua
        J = np.zeros((nb, 3))
        J[499], J[546] = (-1.6, 18.2, 147.0), (-1.6, -18.2, 147.0)
        J[505], J[553] = (-4.1, 47.3, 147.0), (-4.1, -47.3, 147.0)
        tgt = {'neck': np.array([0.3, 0, 147.8]), 'leftUpperArm': np.array([-0.5, 9.8, 144.8]),
               'rightUpperArm': np.array([-0.5, -9.8, 144.8]), 'leftLowerArm': J[505], 'rightLowerArm': J[553]}
        kj = {'neck': np.array([0, 0, 100.0]), 'leftUpperArm': np.array([0, 6.8, 98.0]),
              'rightUpperArm': np.array([0, -6.8, 98.0]), 'leftLowerArm': np.array([0, 25.8, 98.0]),
              'rightLowerArm': np.array([0, -25.8, 98.0])}
        maps, S, moving = bk.hang_pose({'kj': kj, 'tgt': tgt}, J, parents, 75.0, 1.45)
        for h, b in (('leftUpperArm', 499), ('rightUpperArm', 546)):
            root = maps[h][1]                                 # turned 75 degrees down, the root reaches her shoulder
            self.assertLess(np.linalg.norm(S[b, :3, :3] @ root + S[b, :3, 3] - tgt[h]), 1e-9)
        P = np.array([[0, 8.0, 140.0], [0, 20.0, 146.0], [0, 12.0, 145.0]])
        Pa = P + np.array([0, 4.0, -6.0])
        N = np.tile([0, 0, 1.0], (3, 1))
        bones = np.array([[10, 0, 0, 0], [500, 0, 0, 0], [10, 500, 0, 0]])
        weights = np.array([[1.0, 0, 0, 0], [1.0, 0, 0, 0], [0.5, 0.5, 0, 0]])
        x, n, moved = bk.rest_from_hang(P, N, bones, weights, S, moving, {500: (Pa, N)})
        self.assertEqual(moved, 2)
        self.assertTrue(np.array_equal(x[0], P[0]))            # torso-only vertices keep the torso fit
        self.assertLess(np.abs(x[1] - Pa[1]).max(), 1e-9)       # arm-only vertices land on the arm map
        R, t = S[500, :3, :3], S[500, :3, 3]
        posed = 0.5 * x[2] + 0.5 * (R @ x[2] + t)               # mixed vertex: exact in the hang pose
        self.assertLess(np.abs(posed - (0.5 * P[2] + 0.5 * (R @ Pa[2] + t))).max(), 1e-9)

    def test_got_builder_refuses_missing_inputs(self):
        got('gotfmt')                                           # same skip rules as the module tests
        out = self.root / 'mod.psarc'
        vrm = self.root / 'model.vrm'
        vrm.write_bytes(b'glTF')
        game = self.root / 'game'
        (game / 'cache_pc' / 'psarc').mkdir(parents=True)
        texconv = self.root / 'texconv.exe'
        texconv.write_bytes(b'not the real tool')
        base = ('--profile', 'picodra', '--out', out)
        cases = [
            ((), 'must name the source VRM file'),
            (('--vrm', vrm, '--game', self.root / 'missing'), 'must be the game folder'),
            (('--vrm', vrm, '--game', game, '--expected-texconv-sha256', '0' * 64), 'needs --texconv'),
            (('--vrm', vrm, '--game', game, '--texconv', self.root / 'missing.exe'), 'is not a file'),
            (('--vrm', vrm, '--game', game, '--texconv', texconv, '--expected-texconv-sha256', '0' * 64),
             'does not match'),
        ]
        for extra, message in cases:
            with self.subTest(message=message):
                process = cli('ghost-of-tsushima', 'build_karin', *base, *extra, ok=False)
                self.assertIn(message, process.stderr)
                self.assertFalse(out.exists())


GOWR_DEPENDENCIES = ('numpy', 'scipy', 'PIL', 'lz4', 'etcpak', 'texture2ddecoder')
GOWR_KIT = KITS / 'god-of-war-ragnarok'


def gowr_missing():
    return [m for m in GOWR_DEPENDENCIES if importlib.util.find_spec(m) is None]


def gowr_names():
    return [p.stem for p in (GOWR_KIT / 'scripts').glob('*.py')]


def gowr(name):
    """GoWR builder module; skipped with the install hint when the kit's extra requirements are absent.
    Modules of the same name loaded from anywhere else are dropped first, so the kit imports its own siblings."""
    if not GOWR_KIT.is_dir():
        raise unittest.SkipTest('god-of-war-ragnarok is not included in this single-game export')
    if gowr_missing():
        raise unittest.SkipTest('pip install -r portable-kits/god-of-war-ragnarok/requirements.txt (missing '
                                + ', '.join(gowr_missing()) + ')')
    scripts = (GOWR_KIT / 'scripts').resolve()
    for stem in gowr_names():
        loaded = sys.modules.get(stem)
        if loaded is not None and Path(getattr(loaded, '__file__', None) or '.').resolve().parent != scripts:
            sys.modules.pop(stem)
    return module('god-of-war-ragnarok', name)


def gowr_mesh_def(comps, vcount, icount, buf_offs, ind_off, ind_stride=2):
    """One synthetic MESH_ entry holding one definition, laid out where mesh.parse_mesh reads it."""
    b = bytearray(0x400)
    struct.pack_into('<II', b, 0xC, 0x14, 1)                  # header offset (table at 0x20) and def count
    o = 0x40
    struct.pack_into('<I', b, 0x20, o - 0x20)                  # self-relative pointer to the def
    struct.pack_into('<I', b, o + 0x30, ind_off)
    struct.pack_into('<I', b, o + 0x3C, buf_offs[0])
    struct.pack_into('<II', b, o + 0x44, vcount, icount // 3)
    struct.pack_into('<I', b, o + 0x5C, icount)
    struct.pack_into('<II', b, o + 0x60, 0x100, 0x180)         # component / buffer-offset tables, def-relative
    struct.pack_into('<Q', b, o + 0x68, 0x1234)
    b[o + 0x80], b[o + 0x81], b[o + 0x84] = len(buf_offs), ind_stride, len(comps)
    for j, c in enumerate(comps):
        struct.pack_into('<5B', b, o + 0x100 + 8 * j, *c)
    for j, off in enumerate(buf_offs):
        struct.pack_into('<I', b, o + 0x180 + 4 * j, off)
    return bytes(b)


def gowr_geo(np, sizes):
    """Synthetic geometry: one triangle strip per part; `sizes` maps part name -> vertex count."""
    P, IDX, part_of_tri, stats, base = [], [], [], {}, 0
    for k, (name, n) in enumerate(sizes.items()):
        P.append(np.c_[np.arange(n) * 0.01 + k, np.zeros(n), np.arange(n) % 2])
        tris = np.array([[i, i + 1, i + 2] for i in range(n - 2)]) + base
        IDX.append(tris)
        part_of_tri.append(np.full(len(tris), k))
        stats[name] = dict(verts=n)
        base += n
    P = np.concatenate(P)
    V = len(P)
    return dict(P=P, N=np.tile([0, 0, 1.0], (V, 1)), T=np.tile([1.0, 0, 0], (V, 1)), UV=np.zeros((V, 2)),
                INF=[[(0, 1.0)]] * V, IDX=np.concatenate(IDX), part_of_tri=np.concatenate(part_of_tri), stats=stats)


def gowr_fbx_nodes(specs, start):
    """Binary FBX 7.4 node records (12-byte headers); spec = (name, encoded props, children, has_null)."""
    out = bytearray()
    for name, props, children, null in specs:
        pb = b''.join(props)
        body_start = start + len(out) + 13 + len(name) + len(pb)
        body = gowr_fbx_nodes(children, body_start) if children else b''
        if null:
            body += bytes(13)
        out += struct.pack('<III', body_start + len(body), len(props), len(pb)) + bytes([len(name)]) + name + pb + body
    return bytes(out)


def gowr_fbx(filler, vertices):
    def s(b):
        return b'S' + struct.pack('<I', len(b)) + b
    def arr(code, fmt, values, enc):
        data = struct.pack('<%d%s' % (len(values), fmt), *values)
        data = zlib.compress(data) if enc else data
        return code + struct.pack('<III', len(values), enc, len(data)) + data
    specs = [
        (b'FBXHeaderExtension', [], [(b'FBXHeaderVersion', [b'I' + struct.pack('<i', 1003)], [], False),
                                     (b'Creator', [s(b'synthetic' + b'x' * filler)], [], False)], True),
        (b'Objects', [], [(b'Geometry', [b'L' + struct.pack('<q', 42), s(b'body_2\x00\x01Geometry'), s(b'Mesh')],
                           [(b'Vertices', [arr(b'd', 'd', vertices, 1)], [], False),
                            (b'PolygonVertexIndex', [arr(b'i', 'i', [0, 1, -3], 0)], [], False),
                            (b'Misc', [b'Y' + struct.pack('<h', 7), b'C\x01', b'F' + struct.pack('<f', 1.5),
                                       b'D' + struct.pack('<d', 2.5), b'R' + struct.pack('<I', 3) + b'raw'], [], False),
                            (b'Properties70', [], [], True)], True)], True),
        (b'Connections', [], [(b'C', [s(b'OO'), b'L' + struct.pack('<q', 42), b'L' + struct.pack('<q', 0)], [], False)], True),
    ]
    body = b'Kaydara FBX Binary  \x00\x1a\x00' + struct.pack('<I', 7400) + gowr_fbx_nodes(specs, 27) + bytes(13)
    pad = -(len(body) + 20) % 16 or 16                         # footer padding ends on a 16-byte boundary
    magic = bytes.fromhex('f85a8c6adef5d97eece90ce3758f290b')
    return body + bytes(range(16)) + bytes(4) + bytes(pad) + struct.pack('<I', 7400) + bytes(120) + magic


def gowr_glb():
    """VRM-like GLB: mesh 'Body' plus 'body_2' whose two sparse POSITION targets are kisekae_Ankle and kisekae_Knee."""
    binary, views, accessors = bytearray(), [], []
    def view(raw):
        while len(binary) % 4: binary.append(0)
        views.append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(raw)})
        binary.extend(raw)
        return len(views) - 1
    def dense(rows):
        a = {'bufferView': view(b''.join(struct.pack('<3f', *r) for r in rows)), 'componentType': 5126,
             'count': len(rows), 'type': 'VEC3', 'min': [min(c) for c in zip(*rows)], 'max': [max(c) for c in zip(*rows)]}
        accessors.append(a)
        return len(accessors) - 1
    def sparse(count, idx, vals):
        accessors.append({'componentType': 5126, 'count': count, 'type': 'VEC3',
                          'min': [min(c) for c in zip(*vals)], 'max': [max(c) for c in zip(*vals)],
                          'sparse': {'count': len(idx),
                                     'indices': {'bufferView': view(struct.pack('<%dI' % len(idx), *idx)), 'componentType': 5125},
                                     'values': {'bufferView': view(b''.join(struct.pack('<3f', *v) for v in vals))}}})
        return len(accessors) - 1
    base = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)]
    face = dense([(0, 2, 0), (1, 2, 0), (0, 3, 0)])
    pos = dense(base)
    ankle = sparse(4, [0], [(0.125, 0, 0)])
    knee = sparse(4, [1, 3], [(0, 0, 0.5), (0, -0.25, 2.0)])
    while len(binary) % 4: binary.append(0)
    document = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(binary)}], 'bufferViews': views,
                'accessors': accessors,
                'meshes': [{'name': 'Body', 'primitives': [{'attributes': {'POSITION': face}}]},
                           {'name': 'body_2', 'extras': {'targetNames': ['kisekae_Ankle', 'kisekae_Knee']},
                            'primitives': [{'attributes': {'POSITION': pos},
                                            'targets': [{'POSITION': ankle}, {'POSITION': knee}]}]}]}
    encoded = json.dumps(document).encode()
    encoded += b' ' * (-len(encoded) % 4)
    body = struct.pack('<I4s', len(encoded), b'JSON') + encoded + struct.pack('<I4s', len(binary), b'BIN\0') + bytes(binary)
    return struct.pack('<4sII', b'glTF', 2, len(body) + 12) + body, dict(pos=pos, ankle=ankle, knee=knee, face=face)


def gowr_rig(np, positions, parents):
    """Skeleton blob in the layout rig.parse_rig reads: local matrices (row-vector translation) after the bone table."""
    n = len(positions)
    mo = ((0x18 + n * 32 + 15) & ~15) + 0x50
    b = bytearray(mo + 128 * n)
    struct.pack_into('<H', b, 0x10, n)
    for i, (p, par) in enumerate(zip(positions, parents)):
        struct.pack_into('<h', b, 0x1E + 8 * i, par)
        local = np.eye(4)
        local[3, :3] = np.subtract(p, positions[par]) if par >= 0 else p
        struct.pack_into('<16f', b, mo + 64 * i, *local.reshape(-1))
    return bytes(b)


class GodOfWarRagnarokTools(unittest.TestCase):
    """Builder modules on synthetic data. A full build needs the game install, Blender fits and the source model."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding gowr ')
        self.root = Path(self.temp.name)
        for stem in gowr_names() if GOWR_KIT.is_dir() else ():   # fresh modules: charbuild caches part sizes
            sys.modules.pop(stem, None)

    def tearDown(self): self.temp.cleanup()

    @classmethod
    def tearDownClass(cls):
        for stem in gowr_names() if GOWR_KIT.is_dir() else ():
            sys.modules.pop(stem, None)

    def test_gowr_joint_layouts_roundtrip(self):
        mesh, enc, dec = gowr('mesh'), gowr('encode'), gowr('decode')
        import numpy as np
        P = np.array([[0.1, 1.2, -0.3], [0.5, 1.0, 0.25], [-0.4, 0.1, 0.0], [0.2, 1.5, 0.75]])
        N = np.array([[0, 0, 1.0], [0, 1.0, 0], [0.6, 0.8, 0], [0, -0.6, 0.8]])
        geo = dict(P=P, N=N, T=np.tile([1.0, 0, 0], (4, 1)), UV=np.zeros((4, 2)), IDX=np.array([[0, 1, 2], [2, 1, 3]]))
        def ramp(joints, first):                               # descending weights summing to 1
            ws = np.linspace(first, 1.0, len(joints)); ws /= ws.sum()
            return list(zip(joints, ws.tolist()))
        layouts = [  # joints component, weights component, influences carried, per-vertex influences
            ((9, 2, 4), (10, 2, 3), 10, [ramp([1447, 2000, 3, 4, 5, 6, 7, 8, 9, 10], 3.0),
                                         [(163, 0.5), (175, 0.3), (2047, 0.2)], [(318, 1.0)],
                                         ramp(list(range(20, 31)), 4.0)]),
            ((9, 2, 4), (10, 2, 2), 7, [ramp([3000, 2048, 1447, 12, 13, 14, 15], 3.0),
                                        [(65000, 0.75), (1, 0.25)], [(2500, 1.0)], ramp(list(range(40, 49)), 5.0)]),
            ((9, 4, 4), (10, 3, 1), 4, [ramp([1500, 2, 3, 4], 4.0), [(900, 0.6), (901, 0.4)], [(7, 1.0)],
                                        ramp(list(range(60, 66)), 3.0)]),
        ]
        for jc, wc, k, inf in layouts:
            with self.subTest(joints=jc, weights=wc):
                stride1 = mesh.DT_SIZE[jc[1]] * jc[2] + mesh.DT_SIZE[wc[1]] * wc[2]
                comps = [(0, 0, 3, 0, 0), (1, 3, 1, 12, 0), (*jc, 0, 1), (*wc, mesh.DT_SIZE[jc[1]] * jc[2], 1)]
                offs = [0, enc.align(4 * 16)]
                ind_off = enc.align(offs[1] + 4 * stride1)
                m = mesh.parse_mesh(gowr_mesh_def(comps, 4, 6, offs, ind_off))[0]
                self.assertEqual((m.strides, m.buf_offs, m.ind_off), ([16, stride1], offs, ind_off))
                self.assertEqual(enc.max_influences(m), k)
                buf = bytearray(ind_off + 16)
                enc.write_in_place(buf, m, dict(geo, INF=inf), None, None)
                out, idx = dec.decode(m, bytes(buf))
                self.assertEqual(np.array(idx).reshape(-1, 3).tolist(), geo['IDX'].tolist())
                self.assertTrue(np.array_equal(np.array(dec.pos_of(out))[:, :3], P.astype(np.float32)))
                normals = np.array([v[0][:3] for v in out[(1, 3, 1)]])
                self.assertLess(np.abs(normals - N).max(), 2 / 512)
                want = enc.limit_influences(inf, k)             # the 11-influence vertex keeps its 10/7/4 largest
                for vi, (got, exp) in enumerate(zip(dec.skin_of(m, out), want)):
                    gw = {}
                    for j, w in got:
                        gw[j] = gw.get(j, 0.0) + w
                    self.assertEqual({j for j, w in gw.items() if w > 0.002}, {j for j, _ in exp}, (vi, got))
                    self.assertLess(max(abs(gw[j] - w) for j, w in exp), 0.006)
                if wc == (10, 2, 2):                            # eight u16 slots: 7 joints, 8th zero, no 11-bit packing
                    raw = struct.unpack_from('<8H', buf, offs[1])
                    self.assertEqual(raw, (3000, 2048, 1447, 12, 13, 14, 15, 0))
                    raw = struct.unpack_from('<8H', buf, offs[1] + stride1)
                    self.assertEqual(raw, (65000, 1, 65000, 65000, 65000, 65000, 65000, 0))   # padded with joint 1

    def test_gowr_single_group_lodpack_roundtrip(self):
        bm, packs = gowr('build_mesh'), gowr('packs')
        import lz4.frame
        buffers = {0x2a5ef0f242a705b6: bytes(range(256)) * 3 + b'x', 0x167745b9b547165b: b'\x01' * 1000, 0x10: b'abc'}
        path = self.root / 'Mod Pack.lodpack'
        bm.write_lodpack_single_group(str(path), buffers)
        data, toc = path.read_bytes(), Path(str(path) + '.toc').read_bytes()
        head = 16 + 24 + 24 * len(buffers)
        self.assertEqual(struct.unpack_from('<IIQ', data, 0), (1, 3, 1 << 32))
        self.assertEqual((toc, len(data)), (data[:head], head + sum(map(len, buffers.values()))))
        lz = self.root / 'lz4.toc'
        lz.write_bytes(lz4.frame.compress(toc))
        for source in (path, Path(str(path) + '.toc'), lz):
            groups, members, _ = packs.read_lodpack_toc(str(source))
            self.assertEqual(groups, [(head, max(buffers), sum(map(len, buffers.values())))])
            self.assertEqual(set(members), set(buffers))
        offsets = [members[h][1] for h in sorted(buffers)]
        self.assertEqual(offsets, sorted(offsets))                 # members follow each other in hash order
        for h, b in buffers.items():
            gi, mo, size = members[h]
            self.assertEqual((gi, size, data[head + mo:head + mo + size]), (0, len(b), b))

    def test_gowr_slot_planning_and_fallback(self):
        cb = gowr('charbuild')
        import numpy as np
        geos = {'full': gowr_geo(np, {'a': 30, 'b': 20, 'c': 10}), '0.5': gowr_geo(np, {'a': 15, 'b': 10, 'c': 6})}
        levels = ['full', '0.5']
        # best common level first, then the leftover room upgrades parts in list order
        self.assertEqual(cb.fit_parts(['a', 'b'], levels, geos, 45, 1000), [('a', 'full'), ('b', '0.5')])
        self.assertIsNone(cb.fit_parts(['a', 'b'], levels, geos, 20, 1000))
        self.assertEqual(cb.fit_parts(['a'], levels, geos, 100, 50), [('a', '0.5')])    # index room decides
        groups = [dict(lods=[dict(dist=12.34, meshes=[7, 5])]),
                  dict(lods=[dict(dist=1.0, meshes=[9]), dict(dist=50.0, meshes=[])])]
        room = {5: (100, 1000), 7: (4, 1000), 9: (16, 1000)}
        plan, chosen = cb.plan_groups(groups, {0: [['a'], ['c']], 1: [['a', 'c']]}, room.__getitem__, geos)
        # slot 7 cannot hold even the coarsest 'c', so 'c' moves to the main slot 5
        self.assertEqual(plan, {5: ('mixed', [('a', 'full'), ('c', 'full')]), 9: ('mixed', [('a', '0.5')])})
        self.assertEqual(chosen[5], dict(group=0, lod=0, dist=12.3, room=(100, 1000),
                                         levels={'a': 'full', 'c': 'full'}, verts=40))
        self.assertEqual((chosen[9]['dropped'], chosen[9]['verts']), (['c'], 15))   # lowest priority dropped
        with self.assertRaises(SystemExit):
            cb.plan_groups(groups, {1: [['a']]}, {9: (3, 1000)}.__getitem__, geos)

    def test_gowr_fbx_roundtrip_and_edit(self):
        fb = gowr('fbxbin')
        import numpy as np
        pattern = [0.0, 1.0, 0.5] * 20
        for filler in range(16):                                   # covers the "already aligned: pad 16" footer
            with self.subTest(filler=filler):
                src, out = self.root / f'src{filler}.fbx', self.root / f'out{filler}.fbx'
                src.write_bytes(gowr_fbx(filler, pattern))
                fb.FBX(str(src)).save(str(out))
                self.assertEqual(out.read_bytes(), src.read_bytes())
        src = self.root / 'src0.fbx'
        f = fb.FBX(str(src))
        geo = f.objects()[0]
        self.assertEqual(geo.props[1].value(), b'body_2\x00\x01Geometry')
        vp = geo.find(b'Vertices')[0].props[0]
        self.assertEqual(vp.value().tolist(), pattern)
        new = np.random.default_rng(3).normal(size=len(pattern))   # less compressible: the file length changes
        vp.set_array(new)
        out = self.root / 'edited.fbx'
        f.save(str(out))
        self.assertNotEqual(out.stat().st_size, src.stat().st_size)
        g = fb.FBX(str(out))
        gp = g.objects()[0].find(b'Vertices')[0].props[0]
        self.assertTrue(np.array_equal(gp.value(), new))
        self.assertEqual(struct.unpack_from('<III', gp.raw)[1], 1)  # still zlib-compressed
        before = {c.name: [p.raw for p in c.props] for c in f.objects()[0].children if c.name != b'Vertices'}
        after = {c.name: [p.raw for p in c.props] for c in g.objects()[0].children if c.name != b'Vertices'}
        self.assertEqual(after, before)
        pad = len(g.tail) - 16 - 4 - 140
        self.assertTrue(0 <= pad <= 16)
        self.assertEqual((g.body_len + 20 + pad) % 16, 0)          # padding recomputed: ends on a 16-byte boundary
        self.assertEqual((g.tail[:20], g.tail[-140:]), (f.tail[:20], f.tail[-140:]))

    def test_gowr_bake_knee_vrm_sparse_target(self):
        bk, gu = gowr('bake_knee'), gowr('gltf_util')
        import numpy as np
        data, ai = gowr_glb()
        src, dst = self.root / 'model.vrm', self.root / 'baked.vrm'
        src.write_bytes(data)
        report = bk.bake_vrm(str(src), str(dst), ['kisekae_Knee'])
        self.assertEqual(src.read_bytes(), data)
        self.assertEqual(report['kisekae_Knee']['verts'], 2)
        self.assertTrue(report['position_bounds_updated'])
        g, g0 = gu.GLB(str(dst)), gu.GLB(str(src))
        self.assertTrue(np.allclose(g.read(ai['pos']), [[0, 0, 0], [1, 0, 0.5], [0, 1, 0], [1, 0.75, 2.0]]))
        idx, val = g.read_sparse(ai['knee'])
        self.assertEqual((idx.tolist(), np.abs(val).max()), ([1, 3], 0.0))     # indices kept, values zeroed
        acc = g.json['accessors']
        self.assertEqual((acc[ai['knee']]['min'], acc[ai['knee']]['max']), ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0]))
        self.assertEqual((acc[ai['pos']]['min'], acc[ai['pos']]['max']), ([0.0, 0.0, 0.0], [1.0, 1.0, 2.0]))
        for other in ('ankle', 'face'):                           # other target and other mesh untouched
            self.assertTrue(np.array_equal(g.read(ai[other]), g0.read(ai[other])))
            self.assertEqual(acc[ai[other]], g0.json['accessors'][ai[other]])

    def test_gowr_rigspec_mirror_stacked_joint(self):
        rs = gowr('rigspec')
        import numpy as np
        # GoW: +X is the character's right. Left knee: FK control 4 and deforming child 5 sit on one joint.
        pos = [(0, 1.0, 0), (0.1, 1.0, 0), (-0.1, 1.0, 0), (0.1, 0.5, 0), (-0.1, 0.5, 0), (-0.1, 0.5, 0),
               (0.1, 0.05, 0.02), (-0.1, 0.05, 0.02)]
        par = [-1, 0, 0, 1, 2, 4, 3, 5]
        rig = gowr_rig(np, pos, par)
        n, parents, P = rs.world(rig)
        self.assertEqual((n, parents), (8, par))
        self.assertTrue(np.allclose(P, pos, atol=1e-6))
        self.assertEqual(rs.mirror(P, 3, parents), 4)     # tie broken by the parent that mirrors bone 3's parent
        self.assertEqual(rs.mirror(P, 6, parents), 7)
        core = dict(Hips=0, Spine=0, Chest=0, Neck=0, Head=0)
        right = dict(hip=1, kn=3, an=6, Index=[3, 6])
        spec = rs.make_spec(rig, core, right)
        self.assertEqual(spec['Left'], dict(hip=2, kn=4, an=7, Index=[4, 7]))
        spec = rs.make_spec(rig, core, right, pad_joint=6, left_override=dict(kn=5))
        self.assertEqual(spec['Left'], dict(hip=2, kn=5, an=7, Index=[4, 7]))    # override only replaces its role
        self.assertEqual((spec['core'], spec['Right'], spec['pad_joint']), (core, right, 6))
        self.assertTrue(np.allclose(spec['joints'][6], [-0.1, 0.02, 0.05]))       # Blender (-x, z, y)
        json.dumps(spec)

    def test_gowr_game_folder_and_lazy_dll(self):
        gd = gowr('gamedir')
        from unittest import mock
        with mock.patch.dict(os.environ):
            os.environ.pop('GOWR_GAME', None)
            gd.set_game(None)
            with self.assertRaises(SystemExit) as cm:
                gd.wad_dir()
            self.assertIn('GOWR_GAME', str(cm.exception))
            gd.set_game(self.root / 'nowhere')
            with self.assertRaises(SystemExit) as cm:
                gd.game_root()
            self.assertIn('exec/wad/pc_le', str(cm.exception))
            game = self.root / 'game'
            (game / 'exec' / 'wad' / 'pc_le').mkdir(parents=True)
            os.environ['GOWR_GAME'] = str(game)
            gd.set_game(None)
            self.assertEqual(Path(gd.wad_dir()), game / 'exec' / 'wad' / 'pc_le')
            agc = gowr('agctex')                                   # imports without the game DLL
            self.assertIsNone(agc._api)
            self.assertEqual(agc.parse_tsharp(bytes(32))['width'], 1)
            with self.assertRaises(SystemExit) as cm:              # first real use looks for the DLL
                agc.AgcTexture(bytes(32))
            self.assertIn('libSceAgcTextureTool.dll', str(cm.exception))


HFW_DEPENDENCIES = ('numpy', 'scipy', 'PIL')
HFW_SHARED_NAMES = ('atlas', 'vrm')                       # same module names as the GoT kit


def hfw_missing():
    return [m for m in HFW_DEPENDENCIES if importlib.util.find_spec(m) is None]


def hfw(name):
    """HFW builder module; skipped with the install hint when the kit's extra requirements are absent."""
    if not (KITS / 'horizon-forbidden-west').is_dir():
        raise unittest.SkipTest('horizon-forbidden-west is not included in this single-game export')
    if hfw_missing():
        raise unittest.SkipTest('pip install -r portable-kits/horizon-forbidden-west/requirements.txt (missing '
                                + ', '.join(hfw_missing()) + ')')
    for shared in HFW_SHARED_NAMES:                        # build_hfw must import the HFW atlas / vrm
        sys.modules.pop(shared, None)
    return module('horizon-forbidden-west', name)


class HorizonForbiddenWestTools(unittest.TestCase):
    """Builder modules on synthetic data. A full build needs h2 exports of the game, the h2 tool and a VRM."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding hfw ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    @classmethod
    def tearDownClass(cls):
        for shared in HFW_SHARED_NAMES:
            sys.modules.pop(shared, None)

    @staticmethod
    def submesh(np, name, points, nuv=1, slots=4, bone=0):
        n = len(points)
        return dict(name=name, nuv=nuv, textures=[('tex_a', 0)], pos=np.asarray(points, float),
                    nrm=np.tile([0, 0, 1.0], (n, 1)), col=np.tile([255, 128, 0, 255], (n, 1)),
                    uv=[np.linspace(0, 1, 2 * n).reshape(n, 2) for _ in range(nuv)],
                    bi=[[bone] * slots for _ in range(n)], bw=[[1.0] + [0.0] * (slots - 1) for _ in range(n)],
                    faces=np.array([[0, 1, 2]]))

    def test_hfw_ascii_roundtrip(self):
        H = hfw('hfwascii')
        import numpy as np
        bones = [dict(name='hipsBone', parent=-1, pos=[0, 0, 1.0], quat=[0, 0, 0, 1]),
                 dict(name='C_Spine_sjnt_0', parent=0, pos=[0, 0.01, 1.1], quat=[0, 0, 0.5, 0.866025])]
        upper = self.submesh(np, 'b2c4_215_sm1', [[0.1, 0.2, 0.3], [0.4, -0.5, 0.6], [-0.7, 0.8, 0.9]],
                             nuv=3, slots=8, bone=1)
        upper['bi'] = [[1, 0, 1, 1, 1, 1, 1, 1]] * 3
        upper['bw'] = [[0.5, 0.25, 0.25] + [0.0] * 5] * 3
        meshes = [self.submesh(np, 'b2c4_215_sm0', np.eye(3)), upper]
        path = self.root / 'lod0_215.ascii'
        H.write(path, meshes, bones=bones)
        text = path.read_bytes()
        self.assertNotIn(b'\r', text)                         # the h2 tool reads LF text
        self.assertNotIn(b'nan', text.lower())
        back_bones, back = H.read_meshes(path, has_skeleton=True)
        self.assertEqual([(b['name'], b['parent']) for b in back_bones], [('hipsBone', -1), ('C_Spine_sjnt_0', 0)])
        self.assertEqual([b['name'] for b in H.read_skeleton(path)], ['hipsBone', 'C_Spine_sjnt_0'])
        for m, r in zip(meshes, back):
            self.assertEqual((r['name'], r['nuv'], r['textures']), (m['name'], m['nuv'], m['textures']))
            self.assertLess(np.abs(r['pos'] - m['pos']).max(), 1e-6)
            self.assertTrue(np.array_equal(r['col'], m['col']))
            for u in range(m['nuv']):
                self.assertLess(np.abs(r['uv'][u] - m['uv'][u]).max(), 1e-6)
            self.assertEqual(r['bi'], m['bi'])
            self.assertLess(np.abs(np.array(r['bw']) - np.array(m['bw'])).max(), 1e-6)
            self.assertTrue(np.array_equal(r['faces'], m['faces']))

    def test_hfw_core_patch_and_refusal(self):
        H = hfw('hfwascii')
        import numpy as np
        script = KITS / 'horizon-forbidden-west/scripts/patch_bounds.py'
        consts = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(script.read_text(encoding='utf-8')).body
                  if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                  and n.targets[0].id in ('BOXES', 'CS_NBT')}
        core = bytearray(4096)
        box_at, nbt_at, o = {}, {}, 64
        for name, (mn, _) in consts['BOXES'].items():
            struct.pack_into('<6f', core, o, *mn, *(np.array(mn) + 0.25))
            box_at[name], o = o, o + 64
        for name, (vc, nbt) in consts['CS_NBT'].items():
            struct.pack_into('<I', core, o, 7)                # SkinInfo type 24 bytes before the count pair
            struct.pack_into('<ii', core, o + 24, vc, nbt)
            nbt_at[name], o = o + 24, o + 64
        bones = [dict(name='hipsBone', parent=-1, pos=[0, 0, 0], quat=[0, 0, 0, 1])]
        karin = {('lod0_215.ascii', 1): [[-2.0, 0.1, 1.2], [0.3, 0.2, 1.3], [0.1, -0.3, 2.4]],
                 ('lod0_260.ascii', 0): [[1.5, 0.9, -0.5], [0.1, 0.1, 0.2], [0.0, 0.0, 0.9]],
                 ('lod0_625.ascii', 0): [[0.3, 0.4, 2.5], [-0.1, 0.0, 1.5], [0.0, 0.1, 1.6]]}
        (self.root / 'ascii').mkdir()
        for f in sorted({f for f, _ in karin}):
            subs = [self.submesh(np, f'sm{i}', karin.get((f, i), np.eye(3))) for i in range(2)]
            H.write(self.root / 'ascii' / f, subs, bones=bones)
        path = self.root / '02_19A7C73A.core'
        path.write_bytes(bytes(core))
        cli('horizon-forbidden-west', 'patch_bounds', path, self.root)
        out = path.read_bytes()
        for name, (mn, content) in consts['BOXES'].items():
            pts = np.concatenate([np.array(karin[(f, i)]) for f, i in content])
            want_min = np.minimum(mn, pts.min(0) - 0.02)
            want_max = np.maximum(np.array(mn) + 0.25, pts.max(0) + 0.02)
            got = np.array(struct.unpack_from('<6f', out, box_at[name]))
            with self.subTest(box=name):
                self.assertLess(np.abs(got - np.r_[want_min, want_max]).max(), 1e-5)
        for name, (vc, nbt) in consts['CS_NBT'].items():
            with self.subTest(skininfo=name):
                self.assertEqual(struct.unpack_from('<I', out, nbt_at[name] - 24)[0], 5)
                self.assertEqual(struct.unpack_from('<ii', out, nbt_at[name]), (vc, -1))
        bad = bytearray(core)                                 # one part is not CsNbtGen: refuse, file untouched
        struct.pack_into('<I', bad, next(iter(nbt_at.values())) - 24, 6)
        path.write_bytes(bytes(bad))
        process = cli('horizon-forbidden-west', 'patch_bounds', path, self.root, ok=False)
        self.assertIn('expected 7', process.stdout + process.stderr)
        self.assertEqual(path.read_bytes(), bytes(bad))

    def test_hfw_weight_quantize_and_cover_test(self):
        bh = hfw('build_hfw')
        import numpy as np
        acc = np.array([[0.1, 0.6, 0.0, 0.3, 0.001], [0, 0, 1.0, 0, 0]])
        bi, bw = bh.quantize(acc, 2)
        self.assertEqual(bi[0].tolist(), [1, 3])
        self.assertLess(np.abs(bw[0] - [0.6 / 0.9, 0.3 / 0.9]).max(), 1e-12)
        self.assertEqual((int(bi[1][0]), bw[1].tolist()), (2, [1.0, 0.0]))
        with self.assertRaises(ValueError):
            bh.quantize(np.zeros((1, 3)), 2)
        c = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
        quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        tri = np.array([[c[a], c[b], c[d]] for a, b, _, d in quads] + [[c[b], c[e], c[d]] for _, b, e, d in quads])
        P = np.array([[0, 0, 0.0], [0.2, 0.1, 0.0], [3.0, 0, 0]])
        N = np.array([[1.0, 0, 0], [0, 0, 1.0], [1.0, 0, 0]])
        self.assertEqual(bh.enclosed(P, N, tri, dist=1.5).tolist(), [True, True, False])
        self.assertEqual(bh.enclosed(P[:1], N[:1], tri, dist=0.5).tolist(), [False])   # cover farther than dist

    def test_hfw_atlas_mask_merge_keeps_separate_islands(self):
        atlas = hfw('atlas')
        import numpy as np
        from PIL import Image
        img = Image.new('RGBA', (64, 64), (90, 120, 150, 255))
        # two triangles whose bounding boxes overlap but whose footprints do not touch
        uv = np.array([[0.1, 0.1], [0.6, 0.1], [0.1, 0.6], [0.9, 0.9], [0.4, 0.9], [0.9, 0.4]])
        items = [dict(img=img, uv=uv, tris=np.array([[0, 1, 2], [3, 4, 5]]), key='a')]
        self.assertEqual(atlas.build_page(items, (128, 128))[2]['pieces'], 1)
        page, uvs, info = atlas.build_page(items, (128, 128), mask_merge=True)
        self.assertEqual(info['pieces'], 2)
        self.assertEqual(page.size, (128, 128))
        # a mirrored copy on the same footprint still shares one piece
        twin = [dict(img=img, uv=uv[:3].copy(), tris=np.array([[0, 1, 2]]), key='a'),
                dict(img=img, uv=uv[:3].copy(), tris=np.array([[0, 2, 1]]), key='a')]
        page, uvs, info = atlas.build_page(twin, (128, 128), mask_merge=True)
        self.assertEqual(info['pieces'], 1)
        self.assertLess(np.abs(uvs[0] - uvs[1]).max(), 1e-12)

    def test_hfw_pose_fk_keeps_pivots(self):
        pp = hfw('pose_preview')
        import numpy as np
        sk = [dict(name='root', parent=-1, pos=[0, 0, 0], quat=[0, 0, 0, 1]),
              dict(name='arm', parent=0, pos=[0, 0, 1.0], quat=[0, 0, 0, 1]),
              dict(name='hand', parent=1, pos=[0, 0, 2.0], quat=[0, 0, 0, 1])]
        M = pp.fk(sk, {'arm': pp.rot([1, 0, 0], 90)})
        self.assertTrue(np.allclose(M[0], np.eye(4)))
        self.assertTrue(np.allclose(M[1] @ [0, 0, 1.0, 1], [0, 0, 1.0, 1]))          # rotation about its own pivot
        self.assertTrue(np.allclose(M[2] @ [0, 0, 2.0, 1], [0, -1.0, 1.0, 1]))       # child follows
        m = dict(pos=np.array([[0, 0, 2.0]]), bi=[[2, 0]], bw=[[0.5, 0.5]])
        self.assertTrue(np.allclose(pp.skin(m, M), [[0, -0.5, 1.5]]))

    def test_hfw_face_closest_point_and_sampling(self):
        FH = hfw('face_hfw')
        import numpy as np
        rng = np.random.default_rng(3)
        A, B, C = (rng.normal(size=(40, 3)) for _ in range(3))
        p = rng.normal(size=(40, 3)) * 2
        bary = FH.closest_on_triangles(p, A, B, C)
        self.assertLess(np.abs(bary.sum(1) - 1).max(), 1e-9)
        self.assertGreaterEqual(bary.min(), -1e-9)
        q = bary[:, :1] * A + bary[:, 1:2] * B + bary[:, 2:] * C
        g = np.array([(u, v) for u in np.linspace(0, 1, 81) for v in np.linspace(0, 1, 81) if u + v <= 1])
        for i in range(len(p)):                           # no point of a dense grid on the triangle is closer
            grid = A[i] + g[:, :1] * (B[i] - A[i]) + g[:, 1:] * (C[i] - A[i])
            self.assertLessEqual(np.linalg.norm(p[i] - q[i]), np.linalg.norm(grid - p[i], axis=1).min() + 1e-9)
        # weights interpolate barycentrically at the closest surface point; slot and dense weights agree
        X = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0.0]])
        T = np.array([[0, 1, 2], [1, 3, 2]])
        bi = np.array([[0, 0], [1, 0], [2, 0], [3, 0]])
        bw = np.array([[1.0, 0], [1.0, 0], [1.0, 0], [1.0, 0]])
        W, d = FH.Surface(X, T, bi, bw, 4).sample(np.array([[0.25, 0.25, 0.5]]))
        self.assertTrue(np.allclose(W, [[0.5, 0.25, 0.25, 0]]))
        self.assertAlmostEqual(float(d[0]), 0.5)
        Wd, _ = FH.Surface(X, T, None, np.eye(4), 4).sample(np.array([[0.25, 0.25, 0.5]]))
        self.assertTrue(np.allclose(Wd, W))
        a = rng.normal(size=(9, 3))                       # the landmark warp hits its landmarks
        b = a + rng.normal(size=(9, 3)) * 0.1
        self.assertLess(np.abs(FH.rbf_apply(FH.rbf_fit(a, b), a) - b).max(), 1e-8)

    def test_hfw_particle_chain_weights(self):
        bh = hfw('build_hfw')
        import numpy as np
        s = np.array([0.0, 0.05, 0.5, 1.0])               # position along the part, root to tip
        acc = np.zeros((4, 8))
        acc[:, 0] = 1                                     # everything on the root bone
        p = dict(acc=acc.copy())
        self.assertEqual(bh.chain_physics(p, [[1, 2], [3, 4], [5, 6]], s, 0.2), 3)
        self.assertTrue(np.allclose(p['acc'].sum(1), 1))
        self.assertTrue(np.allclose(p['acc'][0], acc[0]))  # s = 0 keeps its weights
        self.assertAlmostEqual(p['acc'][1, 0], 1 - 0.25 * 0.25 * (3 - 2 * 0.25))   # smoothstep(0.05 / 0.2)
        self.assertTrue(np.allclose(p['acc'][2], [0, 0, 0, 0.5, 0.5, 0, 0, 0]))   # middle level, shared
        self.assertTrue(np.allclose(p['acc'][3], [0, 0, 0, 0, 0, 0.5, 0.5, 0]))   # tip level

    def test_hfw_palm_frame_aligns_hands(self):
        F = hfw('fit_hfw')
        import numpy as np
        wrist = np.array([1.0, 2, 3])
        knuckles = wrist + np.array([[2, -1.5, 0.3], [2.2, -0.5, 0.1], [2.1, 0.5, 0], [1.8, 1.4, -0.2]])
        frame, length, span = F.palm_frame(wrist, knuckles)
        self.assertTrue(np.allclose(frame.T @ frame, np.eye(3)))
        self.assertAlmostEqual(np.linalg.det(frame), 1.0)
        self.assertAlmostEqual(length, np.linalg.norm(knuckles[1] - wrist))
        q, _ = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))
        R = q * np.sign(np.linalg.det(q))                 # a proper rotation
        frame2, length2, span2 = F.palm_frame(R @ wrist + 5, knuckles @ R.T + 5)
        self.assertTrue(np.allclose(frame2 @ frame.T, R))  # frame to frame recovers the hand's rotation
        self.assertAlmostEqual(length2, length)
        self.assertAlmostEqual(span2, span)


class MK1Tools(unittest.TestCase):
    def test_mk1_synthetic_suite_and_cli(self):
        scripts = ROOT/'games/mortal-kombat-1/scripts'
        if not scripts.is_dir():
            self.skipTest('MK1 is not included in this single-game export')
        process = subprocess.run(
            [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(scripts), '-p', 'test_*.py'],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(process.returncode, 0, process.stdout+'\n'+process.stderr)
        self.assertIn('Ran 18 tests', process.stderr)
        for name in ('mk1_checks.py', 'psk_index_plan.py', 'atlas_quadrants.py'):
            process = subprocess.run([sys.executable, '-B', str(scripts/name), '--help'],
                                     cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(process.returncode, 0, process.stdout+'\n'+process.stderr)


WD_DEPENDENCIES = ('numpy',)
WD_STDLIB_SCRIPTS = ('xbt_tool', 'audit_xbt_templates', 'build_xbt_pair', 'extract_fat8', 'repack_fat8',
                     'char01_paths', 'package_mod')
# synthetic char01-like skeleton: name, parent index, local translation (identity rotations)
WD_NODES = (('char01', -1, (0, 0, 0)), ('Pelvis', 0, (0, 0, 1.0)), ('Spine', 1, (0, 0, 0.1)), ('Spine1', 2, (0, 0, 0.1)),
            ('Spine2', 3, (0, 0, 0.1)), ('Neck', 4, (0, 0, 0.15)), ('Head', 5, (0, 0.02, 0.1)), ('L_Eye', 6, (-0.03, 0.08, 0.06)),
            ('R_Eye', 6, (0.03, 0.08, 0.06)), ('L Clavicle', 4, (-0.02, 0, 0.12)), ('L UpperArm', 9, (-0.16, 0, 0)),
            ('L Forearm', 10, (-0.28, 0, 0)))
WD_MATERIALS = ('graphics\\_synthetic\\synthetic_head.material.bin', 'graphics\\_synthetic\\synthetic_coat.material.bin')


def wd_missing(pil=False):
    return [m for m in WD_DEPENDENCIES + (('PIL',) if pil else ()) if importlib.util.find_spec(m) is None]


def wd(name, pil=False):
    """Watch Dogs XBG/XBT module; skipped with the install hint when numpy (and Pillow) are absent."""
    if not (KITS / 'watch-dogs' / 'scripts' / 'xbg_codec.py').is_file():
        raise unittest.SkipTest('watch-dogs is not included in this single-game export')
    if wd_missing(pil):
        raise unittest.SkipTest('pip install -r requirements.txt -r portable-kits/watch-dogs/requirements.txt (missing '
                                + ', '.join(wd_missing(pil)) + ')')
    return module('watch-dogs', name)


def wd_entry(text, h=0):
    raw = text.encode() + b'\0'
    return struct.pack('<II', h, len(raw)) + raw + b'\0' * (-len(raw) % 4)


def wd_submesh(np, codec, material, vertex_type, bones, lift=0.0):
    """Triangle fan with max(3, len(bones)) vertices; vertex i is fully weighted to bones[i % len(bones)]."""
    n = max(3, len(bones))
    angle = np.linspace(0, np.pi, n)
    pos = np.c_[0.1 * np.cos(angle), np.full(n, 0.05), 1.2 + lift + 0.1 * np.sin(angle)]
    w = np.zeros((n, 4), np.uint8)
    w[:, 0] = 255
    b = np.full((n, 4), -1, np.int64)
    b[:, 0] = [bones[i % len(bones)] for i in range(n)]
    uv = np.c_[np.linspace(0, 1, n), np.linspace(1, 0, n)]
    return codec.Submesh(material, vertex_type, pos, np.tile([0, 1.0, 0], (n, 1)), uv, np.zeros((n, 2)),
                         np.tile(np.array([254, 254, 254, 255], np.uint8), (n, 1)), w, b,
                         np.array([[0, i + 1, i] for i in range(1, n - 1)]))


def wd_template(path, palette_len=2, nodes_spec=WD_NODES, materials=WD_MATERIALS, slots=((0, 0x17BA, 6), (1, 0x179A, (1, 2))),
                physics=None):
    """Write a synthetic char01-like template XBG: material slots, nodes (name, parent, local t), inverse binds,
    a physics block (physics(file offset) -> bytes, or a filler) and one LOD submesh per (slot, vertex type, bones)."""
    import numpy as np
    xm, codec = wd('xbg_model'), wd('xbg_codec')
    out = bytearray(0x8C)
    out[:4] = b'MOEG'
    out += struct.pack('<I', len(materials)) + b''.join(wd_entry(m) for m in materials)
    out += struct.pack('<I', len(materials)) + b''.join(
        wd_entry(m.split('\\')[-1].split('.')[0]) + struct.pack('<I', i) for i, m in enumerate(materials))
    out += struct.pack('<I', 1) + wd_entry('char01', 0xCC97FA4A) + struct.pack('<I', 1)
    palette_offset = len(out)
    palette = list(range(palette_len))
    out += struct.pack('<I', palette_len) + struct.pack(f'<{palette_len}H', *palette) + b'\0' * (2 * palette_len % 4)
    out += struct.pack('<II', 1, len(nodes_spec))
    world, nodes = [], []
    for b, (name, parent, t) in enumerate(nodes_spec):
        out += struct.pack('<I7f2H', 0x64, *t, 0, 0, 0, 1, parent & 0xFFFF, b) + wd_entry(name)
        world.append(np.array(t, float) + (world[parent] if parent >= 0 else 0))
        nodes.append({'name': name, 'parent': parent & 0xFFFF, 'b': b, 'xf': (*t, 0, 0, 0, 1), 'flags': 0x64})
    nodes_end = len(out)
    out += struct.pack('<II', len(nodes_spec), len(nodes_spec))
    out += b'\0' * (-len(out) % 16)
    for p in world:
        inv = np.eye(4)
        inv[:3, 3] = -p
        out += inv.T.astype('<f4').tobytes()  # row-vector layout, as stored by the game
    out += physics(len(out)) if physics else b'SYNTHETIC-PHYSICS-BLOCK.' * 2
    fake = xm.Xbg(bytes(out), palette, palette_offset, nodes, len(out))
    fake.nodes_end = nodes_end
    lod = [wd_submesh(np, codec, slot, vtype, list(bones) if isinstance(bones, tuple) else [bones], lift=-0.5 * (i > 0))
           for i, (slot, vtype, bones) in enumerate(slots)]
    path.write_bytes(codec.encode(fake, [lod, lod]))
    return xm.load(path)


def wd_fbx(path, bone='Head', material='synthetic_coat.material.bin'):
    """Minimal binary FBX 7400: two skinned LOD quads (Body_LOD0/1) with one material and one bone."""
    def prop(v):
        if isinstance(v, str):
            raw = v.encode()
            return b'S' + struct.pack('<I', len(raw)) + raw
        if isinstance(v, int):
            return b'L' + struct.pack('<q', v)
        kind, values = v
        data = struct.pack(f'<{len(values)}{kind}', *values)
        return kind.encode() + struct.pack('<III', len(values), 0, len(data)) + data

    def node(offset, name, props=(), children=()):
        body = b''.join(prop(p) for p in props)
        start = offset + 13 + len(name) + len(body)
        kids = b''
        for child in children:
            kids += node(start + len(kids), *child)
        if children:
            kids += b'\0' * 13
        return struct.pack('<III', start + len(kids), len(props), len(body)) + bytes([len(name)]) + name.encode() + body + kids

    mat, limb = 900, 901
    objects = [('Material', (mat, material + '\x00\x01Material', '')), ('Model', (limb, bone + '\x00\x01Model', 'LimbNode'))]
    conns = []
    for k, model in enumerate((100, 200)):
        geom, skin, cluster = model + 1, model + 2, model + 3
        objects += [
            ('Geometry', (geom, f'Body_LOD{k}\x00\x01Geometry', 'Mesh'), [
                ('Vertices', (('d', [0, 0, 1, 0.1, 0, 1, 0.1, 0, 1.2, 0, 0, 1.2]),)),
                ('PolygonVertexIndex', (('i', [0, 1, 2, -4]),)),
                ('LayerElementNormal', (0,), [('MappingInformationType', ('ByPolygonVertex',)),
                                              ('ReferenceInformationType', ('Direct',)), ('Normals', (('d', [0, -1, 0] * 4),))]),
                ('LayerElementUV', (0,), [('Name', ('UVMap',)), ('MappingInformationType', ('ByPolygonVertex',)),
                                          ('ReferenceInformationType', ('Direct',)), ('UV', (('d', [0, 0, 1, 0, 1, 1, 0, 1]),))]),
                ('LayerElementMaterial', (0,), [('MappingInformationType', ('AllSame',)),
                                                ('ReferenceInformationType', ('IndexToDirect',)), ('Materials', (('i', [0]),))])]),
            ('Model', (model, f'Body_LOD{k}\x00\x01Model', 'Mesh')),
            ('Deformer', (skin, 'Skin\x00\x01Deformer', 'Skin')),
            ('Deformer', (cluster, 'Cluster\x00\x01SubDeformer', 'Cluster'),
             [('Indexes', (('i', [0, 1, 2, 3]),)), ('Weights', (('d', [1.0] * 4),))])]
        conns += [('C', ('OO', geom, model)), ('C', ('OO', mat, model)), ('C', ('OO', skin, geom)),
                  ('C', ('OO', cluster, skin)), ('C', ('OO', limb, cluster))]
    data = b'Kaydara FBX Binary  \x00\x1a\x00' + struct.pack('<I', 7400)
    for top in (('Objects', (), objects), ('Connections', (), conns)):
        data += node(len(data), *top)
    path.write_bytes(data + b'\0' * 13)


def wd_fat(folder, blobs):
    """Uncompressed FAT v8 / DAT pair with entries sorted by hash, each file 16-byte aligned."""
    dat, entries = bytearray(), bytearray()
    for h in sorted(blobs):
        dat += b'\0' * (-len(dat) % 16)
        entries += struct.pack('<4I', h, 0, len(blobs[h]), len(dat) >> 3)
        dat += blobs[h]
    fat = folder / 'pack.fat'
    fat.write_bytes(b'3TAF' + struct.pack('<3I', 8, 0, len(blobs)) + bytes(entries) + b'\0' * 8)
    fat.with_suffix('.dat').write_bytes(bytes(dat))
    return fat


class WatchDogsXbgTools(unittest.TestCase):
    """ZModeler-free XBG writer, skeleton patch, FAT v8 and texconv-free XBT on synthetic data."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding wd ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_wd_xbg_palette_growth_keeps_matrix_table_aligned(self):
        import numpy as np
        xm, codec, skel = wd('xbg_model'), wd('xbg_codec'), wd('xbg_skeleton')
        template = wd_template(self.root / 'template.xbg')
        tpl_table = (template.nodes_end + 8 + 15) & ~15
        self.assertEqual(tpl_table % 16, 0)
        block = template.data[tpl_table:template.lod_offset]
        self.assertEqual(len(template.palette), 3)
        # palettes of 1, 3, 7 and 10 bones move the node table end by -4, 0, +8 and +12 bytes against the template's 3;
        # +8 is the in-game crash case (66 -> 70 bones) when the template padding was copied verbatim
        for bones in ([6], [1, 2, 6], list(range(1, 8)), list(range(1, 11))):
            with self.subTest(palette=len(bones)):
                lods = [[wd_submesh(np, codec, 1, 0x179A, bones)]] * 2
                path = self.root / f'palette_{len(bones)}.xbg'
                path.write_bytes(codec.encode(template, lods))
                x = xm.load(path)
                table = (x.nodes_end + 8 + 15) & ~15
                self.assertEqual(sorted(x.palette), sorted(bones))
                self.assertFalse(any(x.data[x.nodes_end + 8:table]))
                self.assertEqual(x.data[table:x.lod_offset], block)  # the inverse binds start on the 16-byte boundary
                sk = skel.Skeleton(path)
                worst = max(np.abs(sk.bind[n] @ sk.inv_bind[b] - np.eye(4)).max() for b, n in sk.node_of_b.items())
                self.assertLess(worst, 1e-6)
                scale, back = codec.decode(x)
                for want, got in zip(lods, back):
                    self.assertTrue(np.array_equal(want[0].triangles, got[0].triangles))
                    self.assertTrue(np.array_equal(want[0].weights, got[0].weights))
                    self.assertTrue(np.array_equal(np.where(want[0].weights > 0, want[0].bones, -1), got[0].bones))
                    # ZModeler quantization (int)(x / scale + 0.5) truncates toward zero, so negatives err by up to 1.5 steps
                    self.assertLessEqual(np.abs(want[0].positions - got[0].positions).max(), 1.5 * scale)

    def test_wd_fbx_to_xbg_cli_readback_and_conventions(self):
        import numpy as np
        xm, codec = wd('xbg_model'), wd('xbg_codec')
        template, fbx, out = self.root / 'template.xbg', self.root / 'karin.fbx', self.root / 'out' / 'char01.xbg'
        wd_template(template)
        wd_fbx(fbx)
        result = cli('watch-dogs', 'build_xbg_from_fbx', '--fbx', fbx, '--template-xbg', template, '--output', out,
                     '--report', self.root / 'report.json')
        self.assertIn('READBACK PASS', result.stdout)
        cli('watch-dogs', 'build_xbg_from_fbx', '--fbx', fbx, '--template-xbg', template, '--output', out, ok=False)
        cli('watch-dogs', 'build_xbg_from_fbx', '--fbx', fbx, '--template-xbg', template, '--output', template, '--force', ok=False)
        x = xm.load(out)
        _, lods = codec.decode(x)
        self.assertEqual(len(lods), 2)
        sub = lods[0][0]
        self.assertEqual((sub.material, sub.vertex_type), (1, 0x179A))  # FBX material name -> template slot
        expected = {(0.0, 0.0, 1.0), (-0.1, 0.0, 1.0), (-0.1, 0.0, 1.2), (0.0, 0.0, 1.2)}  # (-x, -y, z)
        self.assertEqual({tuple(np.round(p, 4) + 0.0) for p in sub.positions}, expected)
        self.assertEqual(len(sub.triangles), 2)
        head_b = next(n['b'] for n in x.nodes if n['name'] == 'Head')
        self.assertTrue(np.all(sub.bones[:, 0] == head_b) and np.all(sub.weights[:, 0] == 255))
        # the CCW FBX fan is stored CW: the geometric normal points against the stored normal
        tri = sub.positions[sub.triangles[0]]
        self.assertLess(np.cross(tri[1] - tri[0], tri[2] - tri[0]) @ sub.normals[sub.triangles[0][0]], 0)
        self.assertTrue(np.allclose(sorted(sub.uv0[:, 1]), [0, 0, 1, 1], atol=1e-4))

    def test_wd_skeleton_patch_moves_joint_and_children(self):
        import numpy as np
        skel = wd('xbg_skeleton')
        src, targets, out = self.root / 'template.xbg', self.root / 'targets.json', self.root / 'narrow.xbg'
        wd_template(src)
        before = skel.Skeleton(src)
        new = before.head('L UpperArm') + np.array([0.04, 0, 0])  # 4 cm shorter clavicle
        targets.write_text(json.dumps({'L UpperArm': new.tolist()}))
        report = json.loads(cli('watch-dogs', 'xbg_skeleton_patch', src, targets, out).stdout)
        self.assertEqual(report['moved_nodes'], 2)  # L UpperArm and its child L Forearm
        after = skel.Skeleton(out)
        self.assertTrue(np.allclose(after.head('L UpperArm'), new, atol=1e-6))
        self.assertTrue(np.allclose(after.head('L Forearm') - before.head('L Forearm'), [0.04, 0, 0], atol=1e-6))
        self.assertTrue(np.allclose(after.head('Head'), before.head('Head')))
        worst = max(np.abs(after.bind[n] @ after.inv_bind[b] - np.eye(4)).max() for b, n in after.node_of_b.items())
        self.assertLess(worst, 1e-6)
        cli('watch-dogs', 'xbg_skeleton_patch', src, targets, out, ok=False)
        targets.write_text(json.dumps({'No Such Bone': [0, 0, 0]}))
        cli('watch-dogs', 'xbg_skeleton_patch', src, targets, self.root / 'bad.xbg', ok=False)

    def test_wd_fat8_repack_replace_and_extract(self):
        if not (KITS / 'watch-dogs' / 'scripts' / 'repack_fat8.py').is_file():
            raise unittest.SkipTest('watch-dogs is not included in this single-game export')
        repack = module('watch-dogs', 'repack_fat8')
        self.assertEqual(repack.path_hash('graphics/characters/char/char01/char01.xbg'), 0xE886A8DB)
        coat = repack.path_hash('graphics/_synthetic/coat.xbt')
        blobs = {0x10: b'MOEG' + b'\1' * 21, coat: b'TBX\0' + b'\2' * 40, 0xFFFFFFF0: b'other' * 3}
        src = wd_fat(self.root, blobs)
        replacement, texture = self.root / 'new.xbg', self.root / 'new.xbt'
        replacement.write_bytes(b'MOEG' + b'\3' * 50)
        texture.write_bytes(b'TBX\0' + b'\4' * 9)
        out = self.root / 'out' / 'pack.fat'
        cli('watch-dogs', 'repack_fat8', src, out, f'00000010={replacement}', f'graphics/_synthetic/coat.xbt={texture}')
        cli('watch-dogs', 'repack_fat8', src, out, ok=False)
        cli('watch-dogs', 'repack_fat8', src, self.root / 'x.fat', f'00000099={replacement}', ok=False)
        cli('watch-dogs', 'extract_fat8', out, self.root / 'ex')
        self.assertEqual((self.root / 'ex' / '00000010.xbg').read_bytes(), replacement.read_bytes())
        self.assertEqual((self.root / 'ex' / f'{coat:08X}.xbt').read_bytes(), texture.read_bytes())
        self.assertEqual((self.root / 'ex' / 'FFFFFFF0.bin').read_bytes(), blobs[0xFFFFFFF0])
        cli('watch-dogs', 'extract_fat8', out, self.root / 'ex', ok=False)
        fat = out.read_bytes()
        offsets = [struct.unpack_from('<I', fat, 16 + 16 * i + 12)[0] << 3 for i in range(3)]
        self.assertEqual([o % 16 for o in offsets], [0, 0, 0])
        self.assertEqual(fat[16 + 48:], src.read_bytes()[16 + 48:])  # trailer kept

    def test_wd_xbt_encode_keeps_donor_layout(self):
        wd('xbt_encode', pil=True)
        from PIL import Image
        donor = bytearray(xbt(dds(8, 8, mips=4, payload=bytes(56))))  # DXT1 8x8: 32 + 8 + 8 + 8 bytes
        struct.pack_into('<I', donor, 48 + 80, 4)  # DDPF_FOURCC
        donor_path, png, out = self.root / 'donor.xbt', self.root / 'source.png', self.root / 'out.xbt'
        donor_path.write_bytes(bytes(donor))
        Image.new('RGB', (16, 16), (200, 40, 90)).save(png)
        result = cli('watch-dogs', 'xbt_encode', png, donor_path, out)
        self.assertIn("'mips': 4", result.stdout)
        data = out.read_bytes()
        self.assertEqual(len(data), len(donor))
        self.assertEqual(data[:48 + 128], bytes(donor[:48 + 128]))
        self.assertNotEqual(data[48 + 128:], bytes(56))
        cli('watch-dogs', 'xbt_encode', png, donor_path, out, ok=False)

# synthetic char01 template for the VRM builder: (name, parent, world position), identity rotations, arms in an A-pose
WD_HUMAN_WORLD = (
    ('char01', -1, (0, 0, 0)), ('Pelvis', 0, (0, 0, 1.0)), ('Spine', 1, (0, 0, 1.1)), ('Spine1', 2, (0, 0, 1.2)),
    ('Spine2', 3, (0, 0, 1.3)), ('Neck', 4, (0, 0, 1.5)), ('Head', 5, (0, 0.02, 1.6)),
    ('L_Eye', 6, (-0.03, 0.08, 1.68)), ('R_Eye', 6, (0.03, 0.08, 1.68)),
    ('L Clavicle', 4, (-0.02, 0, 1.42)), ('L UpperArm', 9, (-0.18, 0, 1.42)), ('L Forearm', 10, (-0.36, 0, 1.24)),
    ('L Hand', 11, (-0.53, 0, 1.07)),
    ('R Clavicle', 4, (0.02, 0, 1.42)), ('R UpperArm', 13, (0.18, 0, 1.42)), ('R Forearm', 14, (0.36, 0, 1.24)),
    ('R Hand', 15, (0.53, 0, 1.07)),
    ('L Thigh', 1, (-0.1, 0, 0.95)), ('L Calf', 17, (-0.1, 0, 0.5)), ('L Foot', 18, (-0.1, 0, 0.08)),
    ('L Toe', 19, (-0.1, 0.12, 0.02)),
    ('R Thigh', 1, (0.1, 0, 0.95)), ('R Calf', 21, (0.1, 0, 0.5)), ('R Foot', 22, (0.1, 0, 0.08)),
    ('R Toe', 23, (0.1, 0.12, 0.02)))
WD_HUMAN_MATERIALS = tuple(f'graphics\\_synthetic\\{s}.material.bin' for s in ('head', 'coat', 'hair', 'lashes'))
# synthetic VRM 1.0 (glTF: left = +X, up = +Y, forward = +Z): name, parent, world position, humanoid bone, material
WD_VRM_NODES = (
    ('Armature', -1, (0, 0, 0), None, None), ('Hips', 0, (0, 0.60, 0), 'hips', 'Cloth'),
    ('Spine', 1, (0, 0.70, 0), 'spine', 'Body'), ('Chest', 2, (0, 0.80, 0), 'chest', 'Cloth'),
    ('Neck', 3, (0, 0.95, 0), 'neck', 'Body'), ('Head', 4, (0, 1.00, 0), 'head', 'Face'),
    ('EyeL', 5, (0.03, 1.08, 0.05), 'leftEye', 'Lashes'), ('EyeR', 5, (-0.03, 1.08, 0.05), 'rightEye', 'Face'),
    ('ShoulderL', 3, (0.03, 0.92, 0), 'leftShoulder', 'Body'), ('UpperArmL', 8, (0.10, 0.92, 0), 'leftUpperArm', 'Body'),
    ('LowerArmL', 9, (0.30, 0.92, 0), 'leftLowerArm', 'Body'), ('HandL', 10, (0.50, 0.92, 0), 'leftHand', 'Body'),
    ('ThumbL1', 11, (0.52, 0.91, 0.02), 'leftThumbMetacarpal', 'Body'),
    ('ThumbL2', 12, (0.54, 0.90, 0.03), 'leftThumbProximal', 'Body'),
    ('ShoulderR', 3, (-0.03, 0.92, 0), 'rightShoulder', 'Body'), ('UpperArmR', 14, (-0.10, 0.92, 0), 'rightUpperArm', 'Body'),
    ('LowerArmR', 15, (-0.30, 0.92, 0), 'rightLowerArm', 'Body'), ('HandR', 16, (-0.50, 0.92, 0), 'rightHand', 'Body'),
    ('UpperLegL', 1, (0.08, 0.58, 0), 'leftUpperLeg', 'Body'), ('LowerLegL', 18, (0.08, 0.32, 0), 'leftLowerLeg', 'Body'),
    ('FootL', 19, (0.08, 0.05, 0), 'leftFoot', 'Body'), ('ToesL', 20, (0.08, 0.0, 0.08), 'leftToes', 'Body'),
    ('UpperLegR', 1, (-0.08, 0.58, 0), 'rightUpperLeg', 'Body'), ('LowerLegR', 22, (-0.08, 0.32, 0), 'rightLowerLeg', 'Body'),
    ('FootR', 23, (-0.08, 0.05, 0), 'rightFoot', 'Body'), ('ToesR', 24, (-0.08, 0.0, 0.08), 'rightToes', 'Body'),
    ('Hair_tail_L', 5, (0.06, 1.05, -0.06), None, 'Hair'), ('Hair_tail_L.001', 26, (0.07, 0.90, -0.07), None, 'Hair'),
    ('Skirt_root', 1, (0, 0.55, 0), None, None), ('Skirt_F', 28, (0, 0.50, 0.08), None, 'Cloth'),
    ('Skirt_B', 28, (0, 0.50, -0.08), None, 'Cloth'), ('Skirt_F.001', 29, (0, 0.42, 0.09), None, 'Cloth'))
WD_VRM_COLORS = {'Face': (230, 200, 190, 255), 'Body': (240, 210, 200, 255), 'Cloth': (40, 60, 120, 255),
                 'Hair': (250, 240, 200, 255), 'Lashes': (20, 10, 10, 200)}
WD_VRM_PROFILE = {
    'materials': {'Face': {'slot': 'head'}, 'Lashes': {'slot': 'lashes'}, 'Cloth': {'slot': 'coat', 'spec': 'cloth'},
                  'Body': {'slot': 'coat', 'spec': 'skin'}, 'Hair': {'slot': 'hair'}},
    'chains': [{'match': 'Hair_tail_', 'under': 'head', 'to': 'Spine2', 'shares': [0.0, 0.5]},
               {'match': 'Skirt_', 'under': 'hips', 'to_side': ['L Thigh', 'R Thigh'], 'shares': [0.3]}]}


def wd_human_template(path):
    nodes = []
    for name, parent, p in WD_HUMAN_WORLD:
        base = WD_HUMAN_WORLD[parent][2] if parent >= 0 else (0, 0, 0)
        nodes.append((name, parent, tuple(a - b for a, b in zip(p, base))))
    return wd_template(path, palette_len=4, nodes_spec=tuple(nodes), materials=WD_HUMAN_MATERIALS,
                       slots=((0, 0x17BA, 6), (1, 0x179A, (1, 2)), (2, 0x179A, 6), (3, 0x11BA, 6)))


def wd_vrm(path, vrm0=False):
    """Synthetic humanoid VRM: one skinned triangle per bone, each fully weighted to its bone.

    vrm0=True writes the VRM 0.x form: VRM extension, humanBones list, VRM 0.x thumb names, facing -Z."""
    import io
    from PIL import Image
    binary, views, accessors = bytearray(), [], []

    def view(data):
        while len(binary) % 4:
            binary.append(0)
        views.append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data)})
        binary.extend(data)
        return len(views) - 1

    def acc(rows, fmt, component, kind):
        accessors.append({'bufferView': view(b''.join(struct.pack('<' + fmt, *r) for r in rows)),
                          'componentType': component, 'count': len(rows), 'type': kind})
        return len(accessors) - 1

    flip = (-1, 1, -1) if vrm0 else (1, 1, 1)
    world = [tuple(c * f for c, f in zip(p, flip)) for _, _, p, _, _ in WD_VRM_NODES]
    gl_nodes = [{'name': name} for name, *_ in WD_VRM_NODES]
    for i, (name, parent, _, _, _) in enumerate(WD_VRM_NODES):
        base = world[parent] if parent >= 0 else (0, 0, 0)
        gl_nodes[i]['translation'] = [a - b for a, b in zip(world[i], base)]
        if parent >= 0:
            gl_nodes[parent].setdefault('children', []).append(i)
    joints = list(range(1, len(WD_VRM_NODES)))
    ibm = acc([(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -world[j][0], -world[j][1], -world[j][2], 1) for j in joints],
              '16f', 5126, 'MAT4')
    names = list(WD_VRM_COLORS)
    images, materials = [], []
    for k, name in enumerate(names):
        img = Image.new('RGBA', (8, 8), WD_VRM_COLORS[name])
        img.putpixel((k, k), (255, 0, 0, 255))
        buf = io.BytesIO()
        img.save(buf, 'PNG')
        images.append({'name': name, 'mimeType': 'image/png', 'bufferView': view(buf.getvalue())})
        materials.append({'name': name, 'pbrMetallicRoughness': {'baseColorTexture': {'index': k}}})
    primitives = []
    for mat_index, name in enumerate(names):
        pos, nrm, uv, jt, wt = [], [], [], [], []
        for i, (_, _, _, _, mat) in enumerate(WD_VRM_NODES):
            if mat != name:
                continue
            x, y, z = world[i]
            pos += [(x, y, z), (x + 0.01 * flip[0], y, z), (x, y - 0.01, z + 0.005 * flip[2])]  # mirrored for vrm0
            nrm += [(0, 0, 1)] * 3
            uv += [(0.3, 0.3), (0.5, 0.3), (0.3, 0.5)] if name == 'Lashes' else [(0.1, 0.1), (0.9, 0.1), (0.1, 0.9)]
            jt += [(joints.index(i), 0, 0, 0)] * 3
            wt += [(1.0, 0, 0, 0)] * 3
        attrs = {'POSITION': acc(pos, '3f', 5126, 'VEC3'), 'NORMAL': acc(nrm, '3f', 5126, 'VEC3'),
                 'TEXCOORD_0': acc(uv, '2f', 5126, 'VEC2'), 'JOINTS_0': acc(jt, '4H', 5123, 'VEC4'),
                 'WEIGHTS_0': acc(wt, '4f', 5126, 'VEC4')}
        primitives.append({'attributes': attrs, 'indices': acc([(i,) for i in range(len(pos))], 'H', 5123, 'SCALAR'),
                           'material': mat_index})
    gl_nodes.append({'name': 'Body', 'mesh': 0, 'skin': 0})
    human = {h: i for i, (_, _, _, h, _) in enumerate(WD_VRM_NODES) if h}
    if vrm0:
        rename = {'leftThumbMetacarpal': 'leftThumbProximal', 'leftThumbProximal': 'leftThumbIntermediate'}
        ext = {'VRM': {'humanoid': {'humanBones': [{'bone': rename.get(h, h), 'node': i} for h, i in human.items()]}}}
    else:
        ext = {'VRMC_vrm': {'specVersion': '1.0', 'humanoid': {'humanBones': {h: {'node': i} for h, i in human.items()}}}}
    while len(binary) % 4:
        binary.append(0)
    document = {'asset': {'version': '2.0'}, 'extensionsUsed': list(ext), 'extensions': ext,
                'buffers': [{'byteLength': len(binary)}], 'bufferViews': views, 'accessors': accessors,
                'images': images, 'textures': [{'source': k} for k in range(len(images))], 'materials': materials,
                'nodes': gl_nodes, 'skins': [{'joints': joints, 'inverseBindMatrices': ibm}],
                'meshes': [{'name': 'Body', 'primitives': primitives}], 'scenes': [{'nodes': [0, len(gl_nodes) - 1]}], 'scene': 0}
    encoded = json.dumps(document).encode()
    encoded += b' ' * (-len(encoded) % 4)
    body = struct.pack('<II', len(encoded), 0x4E4F534A) + encoded + struct.pack('<II', len(binary), 0x004E4942) + binary
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, len(body) + 12) + body)


def wd_donor(width, height, fourcc=b'DXT1'):
    """Donor XBT: DDS with a full mip chain of zero blocks and the FOURCC flag set."""
    mips, payload, w, h = 0, 0, width, height
    while True:
        mips += 1
        payload += max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * (8 if fourcc == b'DXT1' else 16)
        if w == 1 and h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
    data = bytearray(xbt(dds(width, height, mips=mips, payload=bytes(payload))))
    struct.pack_into('<I', data, 48 + 80, 4)
    data[48 + 84:48 + 88] = fourcc
    return bytes(data)


def wd_base_pack(folder, template_path):
    """Base char01 replacer pack: template XBG, donor XBTs for every char01 stream, one private entry, modconfig."""
    paths, repack = module('watch-dogs', 'char01_paths'), module('watch-dogs', 'repack_fat8')
    blobs = {repack.path_hash(paths.XBG): template_path.read_bytes(),
             repack.path_hash('graphics/_synthetic/private_hair.material.bin'): b'PRIVATE-MATERIAL'}
    for key in paths.TEXTURES:
        for p in paths.texture_paths(key):
            blobs[repack.path_hash(p)] = wd_donor(8, 4, b'DXT5') if key == paths.LASHES_KEY else wd_donor(8, 8)
    fat = wd_fat(folder, blobs)
    (folder / 'modconfig.json').write_text(json.dumps({'friendlyId': 'base_mod', 'name': 'Base', 'author': 'synthetic',
                                                       'packs': ['pack'], 'version': '1.0.0', 'configVersion': 1,
                                                       'modsRecommendedBelowPriority': ['living_city']}))
    return fat, blobs


class WatchDogsVrmBuilder(unittest.TestCase):
    """Generic VRM -> char01 builder on a synthetic humanoid; the real check is the Karin_Original
    reproduction recorded in VALIDATION.md."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding wd vrm ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_wd_vrm_build_end_to_end(self):
        import numpy as np
        wd('build_from_vrm', pil=True)
        xm, codec, skel, paths, repack = (wd(n) for n in ('xbg_model', 'xbg_codec', 'xbg_skeleton', 'char01_paths', 'repack_fat8'))
        template = self.root / 'template.xbg'
        wd_human_template(template)
        base = self.root / 'base'
        base.mkdir()
        fat, blobs = wd_base_pack(base, template)
        vrm, profile, out = self.root / 'model.vrm', self.root / 'profile.json', self.root / 'out'
        wd_vrm(vrm)
        profile.write_text(json.dumps(WD_VRM_PROFILE))
        args = ('--vrm', vrm, '--profile', profile, '--base-fat', fat, '--out-dir', out, '--package', '--pack', 'synthetic',
                '--friendly-id', 'synthetic_replacer', '--name', 'Synthetic', '--version', '0.1.0')
        self.assertIn('READBACK PASS', cli('watch-dogs', 'build_from_vrm', *args).stdout)
        cli('watch-dogs', 'build_from_vrm', *args, ok=False)  # non-empty output directory
        report = json.loads((out / 'build_report.json').read_text())
        self.assertEqual(report['facing'], '+Z (VRM 1.0)')
        scale = report['scale']
        self.assertAlmostEqual(scale, 0.87 / 0.53, places=6)  # template thigh-to-foot over the model's
        # joints: torso pivots stay, limbs move to the model's scaled joints
        before, after = skel.Skeleton(template), skel.Skeleton(out / 'char01.xbg')
        self.assertTrue(np.allclose(after.head('Pelvis'), before.head('Pelvis'), atol=1e-6))
        self.assertTrue(np.allclose(after.head('L Thigh'), scale * np.array([-0.08, 0, 0.58]), atol=1e-5))
        self.assertTrue(np.allclose(after.head('L UpperArm')[0], -scale * 0.10, atol=1e-5))
        # repose: the forearm points the template's way, and its vertices lie along the new forearm
        f, h = after.head('L Forearm'), after.head('L Hand')
        tmpl = before.head('L Hand') - before.head('L Forearm')
        self.assertGreater((h - f) @ tmpl / np.linalg.norm(h - f) / np.linalg.norm(tmpl), 0.9999)
        x = xm.load(out / 'char01.xbg')
        _, lods = codec.decode(x)
        b = {n['name']: n['b'] for n in x.nodes}

        def vertices_on(sub, bone):
            return [dict(zip(r_b[r_w > 0].tolist(), r_w[r_w > 0].tolist())) for r_b, r_w in zip(sub.bones, sub.weights)
                    if bone in r_b[r_w > 0]]

        coat = next(s for s in lods[0] if s.material == 1)
        fore = coat.positions[coat.bones[:, 0] == b['L Forearm']] - f
        along = fore[np.argmin(np.abs(np.linalg.norm(fore, axis=1) - 0.01 * scale))]  # the vertex 1 cm down the T-pose arm
        self.assertGreater(along @ (h - f) / np.linalg.norm(along) / np.linalg.norm(h - f), 0.99)
        # weights: eye -> Head, hair chain level 1 -> half to Spine2, skirt level 0 -> 30 % split over both thighs
        lashes = next(s for s in lods[0] if s.material == 3)
        self.assertTrue(all(v == {b['Head']: 255} for v in vertices_on(lashes, b['Head'])))
        hair = next(s for s in lods[0] if s.material == 2)
        self.assertIn({b['Head']: 128, b['Spine2']: 127}, vertices_on(hair, b['Spine2']))
        self.assertIn({b['Head']: 255}, vertices_on(hair, b['Head']))
        # skirt vertices on the centre line (x = 0): 0.7 Pelvis, 0.15 per thigh
        self.assertIn({b['Pelvis']: 179, b['L Thigh']: 38, b['R Thigh']: 38}, vertices_on(coat, b['Pelvis']))
        # textures: two coat textures stacked, lashes cropped; package keeps untouched entries
        layout = json.loads((out / 'textures' / 'layout.json').read_text())
        self.assertEqual(layout['materials']['Cloth']['rect'], [0.0, 0.0, 1.0, 0.5])
        self.assertEqual(layout['materials']['Body']['rect'], [0.0, 0.5, 1.0, 1.0])
        self.assertGreater(layout['materials']['Lashes']['rect'][2], 1.0)
        new_fat = out / 'package' / 'synthetic.fat'
        new_dat = new_fat.with_suffix('.dat').read_bytes()
        entries = {h_: new_dat[o:o + s] for h_, o, s in module('watch-dogs', 'extract_fat8').read_entries(new_fat.read_bytes())}
        self.assertEqual(entries.keys(), blobs.keys())
        changed = {h_ for h_ in entries if entries[h_] != blobs[h_]}
        expect = {repack.path_hash(paths.XBG)} | {repack.path_hash(p) for k, (slot, kind) in paths.TEXTURES.items()
                                                  if slot != 'head' or kind == 'd' for p in paths.texture_paths(k)}
        self.assertEqual(changed, expect)  # head normal/specular and the private material stay
        cfg = json.loads((out / 'package' / 'modconfig.json').read_text())
        self.assertEqual((cfg['friendlyId'], cfg['packs'], cfg['author']), ('synthetic_replacer', ['synthetic'], 'synthetic'))
        self.assertTrue((out / 'synthetic_replacer_v0_1_0.zip').is_file())

    def test_wd_vrm0_facing_and_thumb_names(self):
        import numpy as np
        wd('vrm_fit', pil=True)
        fit_mod, model, skel = wd('vrm_fit'), wd('vrm_model'), wd('xbg_skeleton')
        template = self.root / 'template.xbg'
        wd_human_template(template)
        sk = skel.Skeleton(template)
        v1, v0 = self.root / 'v1.vrm', self.root / 'v0.vrm'
        wd_vrm(v1)
        wd_vrm(v0, vrm0=True)
        m0 = model.load(v0)
        self.assertEqual(m0.humanoid['leftThumbMetacarpal'], 12)  # VRM 0.x leftThumbProximal
        self.assertEqual(m0.humanoid['leftThumbProximal'], 13)  # VRM 0.x leftThumbIntermediate
        a, b = fit_mod.build_fit(v1, sk), fit_mod.build_fit(v0, sk)
        self.assertFalse(np.array_equal(a.axes, b.axes))
        for name in sk.names:
            self.assertTrue(np.allclose(a.aiden_world[name], b.aiden_world[name], atol=1e-9), name)
        for pa, pb in zip(a.parts, b.parts):
            self.assertTrue(np.allclose(pa.positions, pb.positions, atol=1e-9))

    def test_wd_vrm_profile_errors_and_grid(self):
        wd('vrm_textures', pil=True)
        tex, model = wd('vrm_textures'), wd('vrm_model')
        self.assertEqual(tex.cells(2, 16), [(0, 0, 16, 8), (0, 8, 16, 8)])
        self.assertEqual(tex.cells(3, 16), [(0, 0, 8, 8), (8, 0, 8, 8), (0, 8, 8, 8)])
        vrm = self.root / 'model.vrm'
        wd_vrm(vrm)
        m = model.load(vrm)
        partial = {'materials': {k: v for k, v in WD_VRM_PROFILE['materials'].items() if k != 'Hair'}}
        with self.assertRaises(ValueError):
            tex.compose(m, partial, self.root / 'a')
        grid = {'materials': {**WD_VRM_PROFILE['materials'], 'Hair': {'slot': 'coat'}}}
        layout = tex.compose(m, grid, self.root / 'b', {'coat': (8, 8)})
        self.assertEqual(layout['materials']['Hair']['rect'], [0.0, 0.5, 0.5, 1.0])  # third cell of a 2x2 grid
        self.assertNotIn('char01_hair_v2_d', layout['textures'])


# ---------------------------------------------------------------- Watch Dogs physics (xbg_physics, vrm_physics)
WD_COAT_ANCHORS = ('L Thigh', 'R Thigh', 'Pelvis', 'Spine', 'Spine1', 'Spine2')


def wd_jiggle(smu, node, anchor='Spine2'):
    return smu.Obj(offset=0, params=(0.0, -9.8, 0.9, 0.9, 0.7, 0.1, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0), type=4, sub=2, flag=0,
                   nodes=[(node, 0.01, 0, 0.0, 0.0)], anchors=[anchor])


def wd_physics_block(pos, particles=(), collar=(), coat=True):
    """Synthetic physics block at file offset pos: FCB part, a jiggle, [a coat cloth (header 2,0,1, two thigh capsules,
    particle records), a collar chain], and a table (one kind-2 entry inside the kept objects, one pointing at the
    collar, one kind-6 entry)."""
    import numpy as np
    smu = wd('smu_format')
    out = bytearray(struct.pack('<II', 1, 8) + b'nbCF' + b'\0' * 4)
    out += struct.pack('<I', 3 if coat else 1)
    out += smu.write_object(wd_jiggle(smu, 'Ph_Jig_Synthetic_SMUJiggle'), pos + len(out))
    if not coat:
        return bytes(out + struct.pack('<I', 0))
    cloth = bytearray(struct.pack('<I12f3I', 0, 0.0, -12.5, 1.75, 1.5, 1.0, 1.0, 0.15, 0.015, 0.1, 0.01, 0.0, 0.0, 2, 0, 1))
    cloth += struct.pack('<III', 0, 0, 2)  # lists A, B empty; C: two thigh capsules pointing down the legs
    for bone in ('L Thigh', 'R Thigh'):
        cloth += smu._name_bytes(bone)
        cloth += b'\0' * (-(pos + len(out) + len(cloth)) % 16)
        cloth += np.diag([1.0, -1.0, -1.0, 1.0]).astype('<f4').tobytes() + struct.pack('<7f', 0.06, 0, 0, 0.06, 0, 0, 0.4)
    cloth += struct.pack('<II', 0, len(particles))  # list D empty, particle records
    for name, flags in particles:
        cloth += smu._name_bytes(name) + struct.pack('<fIff', 0.0255, flags, 0.5, 0.5)
    cloth += struct.pack('<I', len(WD_COAT_ANCHORS)) + b''.join(smu._name_bytes(a) for a in WD_COAT_ANCHORS)
    out += cloth
    chain = smu.Obj(offset=0, params=(0.0, -9.8, 1.0, 1.0, 1.0, 0.1, 0.1, 0.0, 0.0, 0.1, 0.0, 0.0), type=4, sub=1, flag=0,
                    nodes=[(n, 0.01, 1 if i == 0 else 0x10000, 0.0, 0.0) for i, n in enumerate(collar)],
                    anchors=['Spine2'], links=[(i, i + 1, 1) for i in range(len(collar) - 1)])
    out += smu.write_object(chain, pos + len(out))
    cut = 1 + len(particles)
    out += struct.pack('<I', 3) + struct.pack('<HHHHf', 2, 2, 1, 0, 0.5) + struct.pack('<HHHHf', cut, 2, 1, 0, 1.0)
    out += struct.pack('<HH', 0, 6) + b'\0' * 20
    return bytes(out)


WD_PHYS_COLLAR = tuple(f'Ph_Pl_Sweater_Colar_SMUNode_{i}' for i in range(1, 5))


def wd_physics_template(path):
    """The synthetic human template plus physics nodes: a jiggle node, a ring of 12 coat particles on the Pelvis
    (two pinned), two particles on a thigh helper, one pinned on the Spine, and four spare collar nodes."""
    import numpy as np
    world = list(WD_HUMAN_WORLD)
    idx = {n: i for i, (n, _, _) in enumerate(world)}
    world.append(('Ph_Jig_Synthetic_SMUJiggle', idx['Spine2'], (0, -0.1, 1.3)))
    particles = []
    for k in range(12):
        a = np.radians(30 * k + 15)
        z = 0.85 if k < 6 else 0.78
        world.append((f'PL_Coat_SMUNode_{k + 1}', idx['Pelvis'], (0.12 * np.sin(a), -0.12 * np.cos(a), z)))
        particles.append((f'PL_Coat_SMUNode_{k + 1}', (2 << 16) | (1 if k in (0, 6) else 0)))
    world.append(('Rfx_LThigh_Back', idx['L Thigh'], (-0.1, -0.05, 0.85)))
    helper = len(world) - 1
    for k, p in ((13, (-0.14, -0.1, 0.8)), (14, (-0.16, 0.0, 0.72))):
        world.append((f'PL_Coat_SMUNode_{k}', helper, p))
        particles.append((f'PL_Coat_SMUNode_{k}', 0))
    world.append(('PL_Coat_SMUNode_15', idx['Spine'], (0, -0.13, 1.05)))
    particles.append(('PL_Coat_SMUNode_15', (3 << 16) | 1))
    for i, n in enumerate(WD_PHYS_COLLAR):
        world.append((n, idx['Spine2'], (0.02 * i, -0.08, 1.42)))
    nodes = []
    for name, parent, p in world:
        base = world[parent][2] if parent >= 0 else (0, 0, 0)
        nodes.append((name, parent, tuple(float(a - b) for a, b in zip(p, base))))
    return wd_template(path, palette_len=4, nodes_spec=tuple(nodes), materials=WD_HUMAN_MATERIALS,
                       slots=((0, 0x17BA, 6), (1, 0x179A, (1, 2)), (2, 0x179A, 6), (3, 0x11BA, 6)),
                       physics=lambda pos: wd_physics_block(pos, particles, WD_PHYS_COLLAR))


class WatchDogsPhysics(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding wd physics ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_wd_smu_object_round_trip(self):
        import numpy as np
        smu = wd('smu_format')
        m = tuple(np.eye(4).reshape(-1))
        o = smu.Obj(offset=0, params=tuple(float(i) for i in range(12)), type=4, sub=1, flag=1,
                    spheres=[('_Jaw', m, 0.04)], capsules=[('Head', m, (0.08, 0, 0, 0.08, 0, 0, 0.15))],
                    nodes=[('Ph_A', 0.01, 1, 0.0, 0.0), ('Ph_B', 0.02, 0x10000, 0.0, 0.0)], anchors=['Facial_Hook', 'Head'],
                    links=[(0, 1, 1)])
        for pos in (0, 4, 12):
            raw = b'\xAA' * pos + smu.write_object(o, pos)
            r = smu.Reader(raw, pos)
            back = smu.parse_object(r)
            self.assertEqual(r.p, len(raw))
            self.assertEqual((back.params, back.type, back.sub, back.flag), (o.params, 4, 1, 1))
            self.assertEqual([n for n, *_ in back.nodes], ['Ph_A', 'Ph_B'])
            self.assertEqual([f for _, _, f, _, _ in back.nodes], [1, 0x10000])
            self.assertEqual((back.anchors, back.links), (['Facial_Hook', 'Head'], [(0, 1, 1)]))
            self.assertEqual(back.spheres[0][0], '_Jaw')
            self.assertAlmostEqual(back.capsules[0][2][6], 0.15, places=6)
            m_at = raw.index(struct.pack('<16f', *m))
            self.assertEqual(m_at % 16, 0)  # matrices are aligned to the file offset
        bad = bytearray(smu.write_object(o, 0))
        name_at = bytes(bad).index(b'_Jaw') - 8  # a wrong name hash is rejected
        bad[name_at:name_at + 4] = b'\0\0\0\0'
        with self.assertRaises(ValueError):
            smu.parse_object(smu.Reader(bytes(bad), 0))

    def test_wd_physics_chain_rig_move_and_colliders(self):
        import numpy as np
        phys, smu, skel, xm, codec = (wd(n) for n in ('xbg_physics', 'smu_format', 'xbg_skeleton', 'xbg_model', 'xbg_codec'))
        nodes = WD_NODES + tuple((n, 4, (0.02 * i, -0.08, 0.12)) for i, n in enumerate(WD_PHYS_COLLAR[:3]))
        path = self.root / 'template.xbg'
        wd_template(path, palette_len=2, nodes_spec=nodes, physics=lambda pos: wd_physics_block(pos, coat=False))
        before = skel.Skeleton(path)
        x = xm.load(path)
        b0, b1 = phys.block_range(x)
        starts = phys.object_starts(x.data, b0, b1)
        self.assertEqual(len(starts), 1)
        keep_end = smu.parse_object(smu.Reader(x.data, starts[0])).end
        head = before.head('Head')
        points = [head + (0, -0.1, 0), head + (0, -0.15, -0.1), head + (0, -0.18, -0.2)]
        o = smu.Obj(offset=0, params=(0.0, -4.0, 0.15, 0.15, 0.15, 0.1, 0.1, 0.0, 0.0, 0.1, 0.0, 0.0), type=4, sub=1,
                    flag=1, anchors=['Head'])
        chain = {'nodes': list(WD_PHYS_COLLAR[:3]), 'parent': 'Head', 'points': points, 'object': o,
                 'radius': [0.01, 0.02, 0.01], 'link_kinds': [1, 1]}
        rigged, report = phys.edit(path.read_bytes(), [chain], keep_objects=(1, keep_end), phys_table=struct.pack('<I', 0),
                                   fix_anchor=True)
        self.assertEqual((report['edited_nodes'], report['objects']), (3, 2))
        out = self.root / 'rigged.xbg'
        out.write_bytes(rigged)
        after, y = skel.Skeleton(out), xm.load(out)
        for n, p in zip(chain['nodes'], points):
            i = after.index[n]
            self.assertTrue(np.allclose(after.head(n), p, atol=1e-5))
            self.assertEqual(after.names[after.parent[i]], 'Head')
            self.assertTrue(np.allclose(after.bind[i] @ after.inv_bind[after.b[i]], np.eye(4), atol=1e-4))
            k = chain['nodes'].index(n)
            d = points[k + 1] - points[k] if k < 2 else points[k] - points[k - 1]  # local +Y runs down the chain
            self.assertGreater(after.bind[i][:3, 1] @ d / np.linalg.norm(d), 0.999)
        c0, c1 = phys.block_range(y)
        self.assertEqual(y.data[c0 + 20:c0 + 20 + keep_end - (b0 + 20)], x.data[b0 + 20:keep_end])  # jiggle kept verbatim
        r = smu.Reader(y.data, c0 + 20 + keep_end - (b0 + 20))
        rigged_chain = smu.parse_object(r)
        self.assertEqual([f for _, _, f, _, _ in rigged_chain.nodes], [1, 0, 0])  # one anchor -> free nodes use index 0
        self.assertEqual(struct.unpack_from('<I', y.data, r.p)[0], 0)
        self.assertEqual(r.p + 4, c1)
        _, lods_before = codec.decode(x)
        _, lods_after = codec.decode(y)
        self.assertTrue(np.array_equal(lods_before[0][0].positions, lods_after[0][0].positions))
        # move: push a node out, hang another from the Pelvis; world binds and inverse binds stay consistent
        moved, rep = phys.move(path.read_bytes(), {'L_Eye': before.head('L_Eye') + (0, 0.05, 0)},
                               {WD_PHYS_COLLAR[2]: 'Pelvis'})
        self.assertEqual((rep['moved_nodes'], rep['reparented_nodes']), (1, 1))
        out2 = self.root / 'moved.xbg'
        out2.write_bytes(moved)
        m2 = skel.Skeleton(out2)
        i = m2.index[WD_PHYS_COLLAR[2]]
        self.assertEqual(m2.names[m2.parent[i]], 'Pelvis')
        self.assertTrue(np.allclose(m2.bind[i], before.bind[i], atol=1e-5))
        self.assertTrue(np.allclose(m2.head('L_Eye'), before.head('L_Eye') + (0, 0.05, 0), atol=1e-5))
        for k in range(len(m2.names)):
            self.assertTrue(np.allclose(m2.bind[k] @ m2.inv_bind[m2.b[k]], np.eye(4), atol=1e-4))
        # export-colliders reads the objects of an XBG (here the rigged one) into JSON
        cols = self.root / 'colliders.json'
        cli('watch-dogs', 'xbg_physics', 'export-colliders', '--xbg', out, '--out', cols)
        data = json.loads(cols.read_text())
        self.assertEqual(sorted(data['objects']), ['Ph_Jig_Synthetic_SMUJiggle', WD_PHYS_COLLAR[0]])
        cli('watch-dogs', 'xbg_physics', 'export-colliders', '--xbg', out, '--out', cols, ok=False)  # no overwrite

    def test_wd_vrm_physics_end_to_end(self):
        import numpy as np
        wd('build_from_vrm', pil=True)
        phys, smu, skel, xm, codec = (wd(n) for n in ('xbg_physics', 'smu_format', 'xbg_skeleton', 'xbg_model', 'xbg_codec'))
        template = self.root / 'template.xbg'
        wd_physics_template(template)
        base = self.root / 'base'
        base.mkdir()
        fat, _ = wd_base_pack(base, template)
        vrm = self.root / 'model.vrm'
        wd_vrm(vrm)
        cloth_part = 'Body/' + str(list(WD_VRM_COLORS).index('Cloth'))
        physics = {'colliders': {'hair': [{'from': 'Ph_Synthetic_SMUNode_1', 'fallback': 'body'}, {'legs': True}]},
                   'chains': [{'start': 'Hair_tail_L', 'attach': 'Head', 'colliders': 'hair', 'gravity': -4.0,
                               'damping': 0.15, 'pull': 0.1, 'radius': [0.01, 0.02, 0.01], 'pool': 'collar'}],
                   'cloth': {'joints': 'Skirt_', 'skip': ['Skirt_root'], 'gravity': -2.0, 'damping_scale': 0.12, 'k': 4,
                             'sigma': 0.08, 'thigh_radius': 0.07, 'hang_from_pelvis': True},
                   'double_sided': [cloth_part]}
        profile = self.root / 'profile.json'
        profile.write_text(json.dumps({**WD_VRM_PROFILE, 'chains': [], 'physics': physics}))
        cols = self.root / 'colliders.json'
        m = tuple(np.eye(4).reshape(-1).tolist())
        cols.write_text(json.dumps({'schema': 'watchdogs.physics_colliders.v1', 'objects': {
            'Ph_Synthetic_SMUNode_1': {'spheres': [], 'capsules': [['Spine2', m, [0.09, 0, 0, 0.09, 0, 0, 0.2]]]}}}))
        runs = {}
        for tag, extra in (('file', ('--colliders', cols)), ('derived', ())):
            out = self.root / tag
            result = cli('watch-dogs', 'build_from_vrm', '--vrm', vrm, '--profile', profile, '--base-fat', fat,
                         '--out-dir', out, *extra)
            self.assertIn('READBACK PASS', result.stdout)
            runs[tag] = out
        out = runs['file']
        report = json.loads((out / 'build_report.json').read_text())['physics']
        self.assertEqual((report['objects_kept'], report['objects_dropped']), (2, 1))
        self.assertEqual((report['table_entries'], report['table_dropped'], report['global_cut']), (3, 1, 16))
        self.assertEqual(report['anchors_switched'], 3)  # two thigh-hung particles, one spine-pinned one
        self.assertEqual(report['double_sided'], [cloth_part])
        x, sk = xm.load(out / 'char01.xbg'), skel.Skeleton(out / 'char01.xbg')
        b0, b1 = phys.block_range(x)
        coat = phys.coat_object_offset(x.data, b0, b1)
        prm = struct.unpack_from('<12f', x.data, coat + 4)
        self.assertAlmostEqual(prm[1], -2.0, places=6)
        self.assertAlmostEqual(prm[2], 1.75 * 0.12, places=6)
        caps = phys.coat_capsules(x.data, coat)
        self.assertAlmostEqual(struct.unpack_from('<f', x.data, caps['L Thigh'])[0], 0.07, places=6)
        names = [n for n in sk.names if n.startswith('PL_Coat_SMUNode_')]
        flags = {n: struct.unpack_from('<I', x.data, o)[0] for n, o in phys.coat_particle_flags(x.data, coat, names).items()}
        for n in ('PL_Coat_SMUNode_13', 'PL_Coat_SMUNode_14', 'PL_Coat_SMUNode_15'):
            self.assertEqual(sk.names[sk.parent[sk.index[n]]], 'Pelvis')
            self.assertEqual(flags[n] >> 16, 2)
        self.assertEqual(flags['PL_Coat_SMUNode_15'] & 1, 1)  # still pinned, now to the Pelvis
        # block: jiggle and coat kept, the collar chain replaced by the hair chain, the collar table entry dropped
        fcb = struct.unpack_from('<I', x.data, b0 + 4)[0]
        self.assertEqual(struct.unpack_from('<I', x.data, b0 + 8 + fcb)[0], 3)
        starts = phys.object_starts(x.data, b0, b1)
        hair = smu.parse_object(smu.Reader(x.data, starts[-1]))
        self.assertEqual(hair.anchors, ['Facial_Hook', 'Head'])
        self.assertEqual([f for _, _, f, _, _ in hair.nodes], [1, 0x10000])
        # colliders: the file's Spine2 capsule, then the template's thigh capsules as they were (0.06, not 0.07)
        self.assertEqual([c[0] for c in hair.capsules], ['Spine2', 'L Thigh', 'R Thigh'])
        self.assertAlmostEqual(hair.capsules[0][2][0], 0.09, places=6)
        self.assertAlmostEqual(hair.capsules[1][2][0], 0.06, places=6)
        for n, *_ in hair.nodes:
            self.assertIn(n, WD_PHYS_COLLAR)
            self.assertEqual(sk.names[sk.parent[sk.index[n]]], 'Head')
        xd = xm.load(runs['derived'] / 'char01.xbg')
        d0, d1 = phys.block_range(xd)
        derived = smu.parse_object(smu.Reader(xd.data, phys.object_starts(xd.data, d0, d1)[-1]))
        # without --colliders the "from" item falls back to capsules built from the skeleton (chest, neck, head)
        self.assertEqual([c[0] for c in derived.capsules], ['Spine2', 'Neck', 'Head', 'L Thigh', 'R Thigh'])
        self.assertAlmostEqual(derived.capsules[0][2][0], 0.12, places=6)
        # weights: skirt level-1 vertices on coat particles, the hair tail on the chain nodes; the skirt has back faces
        _, lods = codec.decode(x)
        b_of = {n['name']: n['b'] for n in x.nodes}
        used = {int(bb) for sub in lods[0] for row_b, row_w in zip(sub.bones, sub.weights) for bb in row_b[row_w > 0]}
        self.assertTrue(used & {b_of[n] for n in names})
        self.assertTrue(used & {b_of[n] for n, *_ in hair.nodes})
        parts = json.loads((out / 'build_report.json').read_text())['parts']
        self.assertIn(cloth_part + '/back', [p['part'] for p in parts])

class WatchDogsFace(unittest.TestCase):
    """Facial definition (.dpdx), translation eyelids, dpdx rewrite, seam-aware face matching, FAT entry add/drop."""

    def test_wd_dpdx_round_trip_and_items(self):
        import numpy as np
        dp = wd('dpdx_format')
        rng = np.random.default_rng(1)
        for _ in range(100):
            q = rng.normal(size=4)
            q /= np.linalg.norm(q)
            self.assertGreater(abs(float(np.dot(dp.decode_quat(dp.encode_quat(q)), q))), 0.999)
        self.assertTrue(np.allclose(dp.decode_quat(dp.NO_ROTATION), (0, 0, 0, 1), atol=1e-3))
        self.assertEqual(dp.encode_quat(dp.decode_quat(dp.NO_ROTATION)), dp.NO_ROTATION)
        item = dp.Item.translation_only(32, (0.01, -0.0457, 0.0))
        self.assertEqual(item.control, 32)
        self.assertTrue(np.allclose(item.translation, (0.01, -0.0457, 0.0), atol=dp.UNIT))
        with self.assertRaises(ValueError):
            dp.Item.translation_only(1, (5.0, 0.0, 0.0))
        turn = dp.Item(struct.pack('<I3hH', dp.encode_quat((np.sin(0.2), 0, 0, np.cos(0.2))), 0, 0, 0, 42))
        turn.scale_rotation(0.5)
        self.assertAlmostEqual(2 * np.arccos(turn.rotation[3]), 0.2, places=2)
        bones = [dp.Bone((0, 0, 0, 1), (0.01, 0.02, 0.03), dp.name_hash('L_Eye'), [item, turn]),
                 dp.Bone((0, 0, 0, 1), (0.0, 0.0, 0.0), dp.name_hash('_Jaw'), [])]
        raw = dp.dump(dp.Dpdx(2, bones, [0x11, 0x22]))
        back = dp.load(raw)
        self.assertEqual(dp.dump(back), raw)
        self.assertEqual(back.bone('L_Eye').delta(42).raw, turn.raw)
        self.assertIsNone(back.bone('_Jaw').delta(42))
        with self.assertRaises(ValueError):
            dp.load(raw[:-4])

    def test_wd_face_translation_fit(self):
        import numpy as np
        vf = wd('vrm_face')
        rng = np.random.default_rng(2)
        dirs = np.array([[0.0, 0.0, -0.045], [0.018, 0.0, -0.043]])
        tgt = rng.uniform(0, 0.5, size=(300, 2)) @ dirs
        basis, shares = vf._translations(tgt, 2)
        self.assertTrue((shares >= 0).all())
        self.assertLessEqual(shares.sum(1).max(), 1 + 1e-9)
        got = shares @ basis
        self.assertLess(np.sqrt(((tgt - got) ** 2).sum() / (tgt ** 2).sum()), 0.02)
        one, s1 = vf._translations(tgt, 1)
        self.assertAlmostEqual(float(s1.max()), 1.0, places=6)
        self.assertGreater(float(one[0] @ np.array([0, 0, -1.0])), 0)  # the main direction points along the motion
        self.assertTrue(np.allclose(vf._nnls(np.eye(3), np.array([2.0, 1.0, -1.0])), (1, 0, 0)))  # best capped support
        self.assertTrue(np.allclose(vf._nnls(np.eye(3), np.array([2.0, 1.0, -1.0]), cap=False), (2, 1, 0)))

    def test_wd_facial_definition_writes_lid_translations(self):
        import numpy as np
        from types import SimpleNamespace
        dp, vf = wd('dpdx_format'), wd('vrm_face')
        names = ['Head', 'Facial_Hook', '_ELid_U_L', 'L_Eye']
        parent = [-1, 0, 1, 1]
        turn = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])  # Facial_Hook: 90 degrees about z
        local = [np.eye(4) for _ in names]
        local[0][:3, 3] = (0, 0, 1.6)
        local[1][:3, :3] = turn
        local[2][:3, 3] = (0.08, 0.06, 0.03)
        local[3][:3, 3] = (0.09, 0.07, 0.03)
        bind = []
        for i, p in enumerate(parent):
            bind.append(local[i] if p < 0 else bind[p] @ local[i])
        sk = SimpleNamespace(names=names, parent=parent, index={n: i for i, n in enumerate(names)},
                             local=np.array(local), bind=np.array(bind))

        def rot(axis, frac):
            a = 0.68 * frac / 2
            return struct.pack('<I', dp.encode_quat((*(np.array(axis) * np.sin(a)), np.cos(a))))

        def definition():
            lid = [dp.Item(rot((0, 1, 0), 0.2) + struct.pack('<3hH', 0, 0, 0, 18))]  # another axis: no closing
            lid += [dp.Item(rot((1, 0, 0), k) + struct.pack('<3hH', 0, 0, 0, c)) for c, k in ((32, 1.0), (50, 0.445), (51, -0.3))]
            return dp.Dpdx(2, [dp.Bone((0, 0, 0, 1), tuple(local[2][:3, 3]), dp.name_hash('_ELid_U_L'), lid),
                               dp.Bone((0, 0, 0, 1), (0.05, 0.07, 0.03), dp.name_hash('L_Eye'), [])], [0] * 60)

        move = np.array([0.0, 0.0, -0.04])
        face = vf.FaceRig(world={}, moved=['L_Eye'], lids=[vf.LidMove('_ELid_U_L', 'L', move, True)], follow_scale=0.5)
        raw, report = vf.facial_definition(definition(), sk, face)
        back = dp.load(raw)
        items = back.bone('_ELid_U_L').items
        self.assertEqual([it.control for it in items], [32, 50])  # the opening (51) and other-axis (18) controls go
        want = turn.T @ move  # parent (Facial_Hook) space
        self.assertTrue(np.allclose(items[0].translation, want, atol=dp.UNIT))
        self.assertTrue(np.allclose(items[1].translation, 0.5 * 0.445 * want, atol=2 * dp.UNIT))
        self.assertTrue(all(struct.unpack_from('<I', it.raw)[0] == dp.NO_ROTATION for it in items))
        self.assertTrue(np.allclose(back.bone('L_Eye').rest_t, local[3][:3, 3]))  # a moved bone takes the XBG's rest
        self.assertAlmostEqual(report['lid_follow']['L']['50'], 0.445, places=2)
        face.moved = []
        with self.assertRaises(ValueError):  # L_Eye's rest would disagree with the XBG
            vf.facial_definition(definition(), sk, face)

    def test_wd_xbg_face_alignment_and_seams(self):
        import numpy as np
        from types import SimpleNamespace
        xf = wd('xbg_face')
        rng = np.random.default_rng(3)
        src = rng.normal(size=(200, 3))
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        q *= np.sign(np.linalg.det(q))
        dst = 1.6 * src @ q.T + np.array([0.1, -0.2, 1.5])
        s, r, t = xf.umeyama(src, dst)
        self.assertAlmostEqual(s, 1.6, places=9)
        self.assertTrue(np.allclose(r, q) and np.allclose(t, (0.1, -0.2, 1.5)))
        _, i = xf.nearest(src, src[[7, 3, 3, 150, 0]] + 1e-4, chunk=2)
        self.assertEqual(i.tolist(), [7, 3, 3, 150, 0])
        # a seam: rows 0 and 4 sit at one position; each XBG mesh must take the copy on its own side
        pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 0], [-1, 0, 0], [0, -1, 0]], float)
        face = SimpleNamespace(aligned=pos, triangles=np.array([[0, 1, 2], [1, 3, 2], [4, 5, 6]]))
        _, near = xf.match_rows(face, pos[[0, 1, 2, 3]], np.array([[0, 1, 2], [1, 3, 2]]))
        self.assertEqual(near.tolist(), [0, 1, 2, 3])
        _, near = xf.match_rows(face, pos[[4, 5, 6]], np.array([[0, 1, 2]]))
        self.assertEqual(near.tolist(), [4, 5, 6])

    def test_wd_fat8_write_adds_and_drops_entries(self):
        if not (KITS / 'watch-dogs' / 'scripts' / 'repack_fat8.py').is_file():
            raise unittest.SkipTest('watch-dogs is not included in this single-game export')
        repack, extract = module('watch-dogs', 'repack_fat8'), module('watch-dogs', 'extract_fat8')
        entries = {0x10: b'a' * 5, 0x20: b'b' * 17}
        dat = b'a' * 5 + b'\0' * 11 + b'b' * 17
        fat = (b'3TAF' + struct.pack('<3I', 8, 0, 2) + struct.pack('<4I', 0x10, 0, 5, 0)
               + struct.pack('<4I', 0x20, 0, 17, 2) + b'\0' * 4)
        self.assertEqual({h: dat[o:o + n] for h, o, n in extract.read_entries(fat)}, entries)
        new_fat, new_dat = repack.write(fat, {0x20: b'b' * 17, 0x28E502D9: b'Dp' * 9})
        got = {h: new_dat[o:o + n] for h, o, n in extract.read_entries(new_fat)}
        self.assertEqual(got, {0x20: b'b' * 17, 0x28E502D9: b'Dp' * 9})
        self.assertEqual(struct.unpack_from('<I', new_fat, 12)[0], 2)
        self.assertEqual([o % 16 for _, o, _ in extract.read_entries(new_fat)], [0, 0])
        with self.assertRaises(SystemExit):
            repack.write(fat[:-4] + b'\1\0\0\0', entries)


RONIN_KIT = KITS / 'rise-of-the-ronin'
RONIN_NUMPY_SCRIPTS = ('leg_weights', 'uv1_rechart')
RONIN_DEPENDENCIES = ('numpy', 'scipy', 'PIL')


def ronin_missing():
    return [m for m in RONIN_DEPENDENCIES if importlib.util.find_spec(m) is None]


def ronin(name, numpy=False):
    """Rise of the Ronin module; the leg tool is skipped with the install hint when numpy / scipy are absent."""
    if not RONIN_KIT.is_dir():
        raise unittest.SkipTest('rise-of-the-ronin is not included in this single-game export')
    if numpy and ronin_missing():
        raise unittest.SkipTest('pip install -r portable-kits/rise-of-the-ronin/requirements.txt (missing '
                                + ', '.join(ronin_missing()) + ')')
    return module('rise-of-the-ronin', name)


def ronin_chunk(magic, body, version=b'0000'):
    return magic + version + struct.pack('<I', 12 + len(body)) + body


def ronin_g1m(joints, binds, materials, vertices, palettes, submeshes, indices, mm_extra=0):
    """Minimal little-endian G1M: FM1G (MM1G count at +24), SM1G, MM1G, GM1G with the nine gust sections.
    joints: (bone id, parent storage index, local position); storage order = list order, bone ids may be sparse.
    vertices: list of (position, weights[8], palette slots[8]); one vertex buffer of stride 36."""
    ids = [0xFFFF] * (max(b for b, _, _ in joints) + 1)
    for j, (b, _, _) in enumerate(joints):
        ids[b] = j
    head = struct.pack('<2I4H', 0, 0, len(joints), len(ids), 1, 0) + struct.pack(f'<{len(ids)}H', *ids)
    head += b'\0' * (-(12 + len(head)) % 16)
    joint_offset = 12 + len(head)
    sm = head[:0] + struct.pack('<I', joint_offset) + head[4:]
    for _b, parent, pos in joints:
        sm += struct.pack('<3fi4f4f', 1, 1, 1, parent, 0, 0, 0, 1, *pos, 1)
    mm = struct.pack('<I', len(binds)) + b''.join(struct.pack('<16f', *[v for r in m for v in r]) for m in binds)
    fm = struct.pack('<4I', 0, 0, 0, len(binds) + mm_extra)
    secs = []
    mat = b''.join(struct.pack('<4I', 0, len(s), 0, 0) + b''.join(struct.pack('<6H', i, 0, t, 0, 1, 1) for i, t in s)
                   for s in materials)
    secs.append((0x00010002, len(materials), mat))
    vb = struct.pack('<4I', 0, 36, len(vertices), 0) + b''.join(
        struct.pack('<3f4e4e8B', *p, *w[:4], *w[4:], *s) for p, w, s in vertices)
    secs.append((0x00010004, 1, vb))
    attrs = [(0, 0x02, 0, 0), (12, 0x0B, 1, 0), (20, 0x0B, 1, 1), (28, 0x05, 2, 0), (32, 0x05, 2, 1)]
    secs.append((0x00010005, 1, struct.pack('<2I', 1, 0) + struct.pack('<I', len(attrs)) +
                 b''.join(struct.pack('<2H4B', 0, off, typ, 0, sem, layer) for off, typ, sem, layer in attrs)))
    secs.append((0x00010006, len(palettes), b''.join(
        struct.pack('<I', len(p)) + b''.join(struct.pack('<3I', g, 0, b) for g, b in p) for p in palettes)))
    ib = struct.pack('<3I', len(indices), 16, 0) + struct.pack(f'<{len(indices)}H', *indices)
    ib += b'\0' * (-len(ib) % 4)
    secs.append((0x00010007, 1, ib))
    secs.append((0x00010008, len(submeshes), b''.join(
        struct.pack('<14I', 0, 0, pal, 0, 0, 0, mat_i, 0, 0, 3, voff, vcnt, ioff, icnt)
        for pal, mat_i, voff, vcnt, ioff, icnt in submeshes)))
    body = b'DX1\0' + struct.pack('<I6f', 0, *([0.0] * 6)) + struct.pack('<I', len(secs))
    for magic, count, payload in secs:
        body += struct.pack('<3I', magic, 12 + len(payload), count) + payload
    chunks = [ronin_chunk(b'FM1G', fm), ronin_chunk(b'SM1G', sm), ronin_chunk(b'MM1G', mm),
              ronin_chunk(b'GM1G', body, b'0440')]
    data = b''.join(chunks)
    return b'_M1G0037' + struct.pack('<4I', 24 + len(data), 24, 0, len(chunks)) + data


def ronin_g1t(fmt, log_w, log_h, mips, payload, storage=0):
    # 8-byte texture header, then a 12-byte extra header: size, 4 unknown bytes, u16 layers, storage flag, pad
    tex = bytes([mips << 4 | 1, fmt, log_h << 4 | log_w, 0, 0, 0, 0, 1]) + struct.pack('<I', 12) + bytes(4) + \
        bytes([0, 0, storage, 0])
    body = struct.pack('<I', 4) + tex + payload
    return b'GT1G0600' + struct.pack('<4I', 24 + len(body), 24, 1, 0) + body


class RiseOfTheRoninTools(unittest.TestCase):
    """KT engine formats on synthetic data. Real work needs the game's fdata_package_dx12."""

    # storage order: root, left thigh / knee / foot, right thigh / knee / foot; bone ids are sparse on purpose
    JOINTS = ((0, -1, (0, 0, 0)), (11, 0, (10, 90, 0)), (12, 1, (0, -40, 0)), (13, 2, (0, -40, 0)),
              (21, 0, (-10, 90, 0)), (22, 4, (0, -40, 0)), (23, 5, (0, -40, 0)))
    CHAINS = ((11, 12, 13), (21, 22, 23))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding ronin ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def native(self, g, bone_world_pos):
        return g.native_bind([[1, 0, 0, bone_world_pos[0]], [0, 1, 0, bone_world_pos[1]], [0, 0, 1, bone_world_pos[2]],
                              [0, 0, 0, 1]])

    def legs(self, g, segmented, bones=(11, 12, 13, 21, 22, 23)):
        """Two legs of vertices from y 90 down to 2 plus a separate 3-vertex placeholder submesh. segmented: like the
        game (knee / foot split); otherwise everything below the knee on the knee bone (the defect)."""
        world = {11: (10, 90, 0), 12: (10, 50, 0), 13: (10, 10, 0), 21: (-10, 90, 0), 22: (-10, 50, 0), 23: (-10, 10, 0)}
        palette = [(0, 0)] + [(k + 1, b) for k, b in enumerate(bones)]
        binds = [self.native(g, (0, 0, 0))] + [self.native(g, world[b]) for _, b in palette[1:]]
        slot = {b: 3 * i for i, (_, b) in enumerate(palette)}
        verts = []
        for x, chain in ((10, self.CHAINS[0]), (-10, self.CHAINS[1])):
            for y in range(90, 0, -8):
                for dz in (-2.0, 2.0):
                    if y > 50:
                        w = {chain[0]: (y - 50) / 40, chain[1]: (90 - y) / 40}
                    elif segmented:
                        w = {chain[1]: y / 50, chain[2]: 1 - y / 50}
                    else:
                        w = {chain[1]: 1.0}
                    items = [(b, v) for b, v in w.items() if v > 0][:8]
                    ws = [v for _, v in items] + [0] * (8 - len(items))
                    ss = [slot[b] for b, _ in items] + [slot[items[0][0]]] * (8 - len(items))
                    verts.append(((x + dz / 4, y, dz), ws, ss))
        n = len(verts)
        tris = [i for k in range(0, n - 3, 2) for i in (k, k + 1, k + 2)]
        return ronin_g1m(self.JOINTS, binds, [[(0, 1)]], verts + verts[:3], [palette],
                         [(0, 0, 0, n, 0, len(tris)), (0, 0, n, 3, len(tris), 3)], tris + [n, n + 1, n + 2])

    def test_ronin_g1m_parse_hide_and_binds(self):
        g = ronin('g1m_tool')
        data = self.legs(g, True)
        m = g.parse(data)
        joints, by_id = g.skeleton(m)
        self.assertEqual(by_id[13], 3)
        self.assertEqual([round(v, 4) for v in joints[3]['world_p']], [10.0, 10.0, 0.0])
        self.assertTrue(all(abs(r['error']) < 1e-5 for r in g.bind_errors(m)))
        src = self.root / 'legs.g1m'; src.write_bytes(data)
        out = self.root / 'hidden.g1m'
        cli('rise-of-the-ronin', 'g1m_tool', 'hide', src, '--submeshes', '0', '--output', out)
        hidden = out.read_bytes()
        self.assertEqual(len(hidden), len(data))
        self.assertTrue(g.is_hidden(g.parse(hidden), g.parse(hidden).submeshes[0]))
        cli('rise-of-the-ronin', 'g1m_tool', 'hide', src, '--all', '--output', out, ok=False)      # never overwrites
        # a G1H is a header plus embedded G1Ms; hiding works through the container and keeps its length
        g1h = b'_H1G0000' + struct.pack('<2I', 0, 0) + data + b'\0' * 8 + data
        models = g.embedded_models(g1h)
        self.assertEqual([x.base for x in models], [16, 16 + len(data) + 8])
        both, edits = g.collapse(g1h, models[1], models[1].submeshes[:1])
        self.assertEqual(len(both), len(g1h)); self.assertEqual(both[:16 + len(data)], g1h[:16 + len(data)])
        self.assertTrue(edits)
        # appended binds raise MM1G and FM1G counts together
        grown, before = g.append_binds(data, [self.native(g, (1, 2, 3))])
        gm = g.parse(grown)
        self.assertEqual(len(g.binds(gm)), before + 1)
        self.assertEqual(struct.unpack_from('<I', grown, gm.chunks['FM1G'].offset + 24)[0], before + 1)
        self.assertEqual(struct.unpack_from('<I', grown, 8)[0], len(grown))

    def test_ronin_g1t_storage_constant_and_compare(self):
        t = ronin('g1t_tool')
        linear = bytes(range(256)) * (524288 // 256) + bytes(131072)          # BC1 1024x1024, 2 mips
        g1t = ronin_g1t(0x59, 10, 10, 2, linear)
        info = t.describe(g1t)[0]
        self.assertEqual((info['name'], info['width'], info['mips'], info['storage']), ('BC1', 1024, 2, 0))
        tiled = t.rewrite_storage(g1t, True)
        self.assertNotEqual(tiled, g1t)
        self.assertEqual(t.rewrite_storage(tiled, False), g1t)
        self.assertEqual(t.to_dds(tiled, t.describe(tiled)[0])[148:], linear[:524288])   # dds undoes the tiles
        for fmt, rgba, want in ((0x59, [8, 150, 232, 255], [8, 150, 231]), (0x5D, [32, 129, 0, 255], [32, 129]),
                                (0x5F, [12, 12, 12, 200], [12, 12, 12, 200]), (0x5C, [77, 0, 0, 255], [77])):
            unit = t.BLOCKS[fmt][0]
            src = ronin_g1t(fmt, 3, 3, 2, bytes(range(unit)) * 4 + bytes(range(unit)))
            out = t.constant(src, rgba)
            self.assertEqual(len(out), len(src))
            self.assertEqual(t.summary(out)['textures'][0]['uniform'], want)
        one = ronin_g1t(0x02, 0, 0, 1, struct.pack('<f', 1.0), storage=1)
        zero = t.constant(one, [0, 0, 0, 0], 0.0)
        self.assertEqual([i for i, (a, b) in enumerate(zip(one, zero)) if a != b], [len(one) - 2, len(one) - 1])
        a, b = self.root / 'a.g1t', self.root / 'b.g1t'
        a.write_bytes(one); b.write_bytes(zero)
        report = json.loads(cli('rise-of-the-ronin', 'g1t_tool', 'compare', a, b).stdout)
        self.assertEqual((report['identical'], report['same_layout']), (False, True))
        self.assertEqual(report['a']['textures'][0]['uniform'], [1.0])
        out = self.root / 'c.g1t'
        cli('rise-of-the-ronin', 'g1t_tool', 'constant', a, '--float', '1.0', '--output', out)
        self.assertEqual(out.read_bytes(), one)
        mips = json.loads(cli('rise-of-the-ronin', 'g1t_tool', 'mips', a, '--reference', b).stdout)
        self.assertTrue(mips['matches_reference'])

    def ronin_game(self, g, k):
        """root.rdb / root.rdx / two fdata packages: a kidsobjdb, two KTIDs, two models, two textures."""
        def kids_entry(name, first, refs=()):
            props = [(5, 1, 0xA0, struct.pack('<I', first))] + [(5, 1, 0xB0 + i, struct.pack('<I', r)) for i, r in enumerate(refs)]
            body = struct.pack('<4I', 0, name, 0x77, len(props)) + b''.join(struct.pack('<3I', t, n, p) for t, n, p, _ in props)
            body += b''.join(v for *_, v in props)
            body += b'\0' * (-len(body) % 4)
            return b'IDOK0000' + body
        m1, m2, k1, k2, t1, t2 = 0x11110001, 0x11110002, 0x22220001, 0x22220002, 0x33330001, 0x33330002
        kids = b'_DOK0000' + bytes(20) + b''.join([
            kids_entry(0x1000, m1, (0x2000,)), kids_entry(0x2000, k1), kids_entry(0x1001, m2, (0x2001,)),
            kids_entry(0x2001, k2), kids_entry(0x3001, t1), kids_entry(0x3002, t2)])
        model1 = ronin_g1m(self.JOINTS[:1], [self.native(g, (0, 0, 0))], [[(0, 1), (1, 2)]],
                           [((0, 0, 0), [1] + [0] * 7, [0] * 8)] * 4, [[(0, 0)]], [(0, 0, 0, 4, 0, 6)], [0, 1, 2, 1, 2, 3])
        model2 = ronin_g1m(self.JOINTS[:1], [self.native(g, (0, 0, 0))], [[(0, 5)]],
                           [((0, 0, 0), [1] + [0] * 7, [0] * 8)] * 4, [[(0, 0)]], [(0, 0, 0, 4, 0, 6)], [0, 1, 2, 1, 2, 3])
        tex1, tex2 = ronin_g1t(0x02, 0, 0, 1, struct.pack('<f', 1.0)), ronin_g1t(0x59, 2, 2, 1, bytes(8))
        resources = [(k.CHARACTER_EDITOR_DB, k.KIDSOBJDB_TYPE, kids), (k1, 0x8E39AA37, struct.pack('<4I', 0, 0x3001, 1, 0x3002)),
                     (k2, 0xBE144B78, struct.pack('<2I', 0, 0x3001)), (m1, k.G1M_TYPE, model1), (m2, k.G1M_TYPE, model2),
                     (t1, 0xAFBEC60C, tex1), (t2, 0xAFBEC60C, tex2)]
        packages = {0: bytearray(b'PDRK0000' + bytes(8)), 1: bytearray(b'PDRK0000' + bytes(8))}
        rdb = bytearray(b'_DRK0000' + struct.pack('<2I', 16, 0))
        for n, (h, typ, payload) in enumerate(resources):
            pkg, mode = n % 2, n % 3          # stored, zlib with u32 chunk sizes, zlib with u16 sizes + 8 bytes
            if mode == 0:
                stored, flags = payload, 0
            elif mode == 1:
                half = len(payload) // 2
                stored = b''.join(struct.pack('<I', len(z)) + z for z in (zlib.compress(payload[:half]), zlib.compress(payload[half:])))
                flags = 0x100000
            else:
                z = zlib.compress(payload)
                stored, flags = struct.pack('<H', len(z)) + bytes(8) + z, 0
            if len(stored) == len(payload):     # equal sizes mean "stored" to the reader, as in the game
                stored, flags = payload, 0
            offset = len(packages[pkg])
            entry = b'IDRK0000' + struct.pack('<3Q4I', 48 + len(stored), len(stored), len(payload), 0, h, typ, flags) + stored
            packages[pkg] += entry + b'\0' * (-len(entry) % 16)
            trailer = (struct.pack('<HII', 0x401, offset, len(entry)) + struct.pack('<H', 100 + pkg) + b'\0') if n % 2 == 0 else \
                (struct.pack('<HB3sII', 0x401, 0, b'\0\0\0', offset, len(entry)) + struct.pack('<H', 100 + pkg) + b'\0')
            rec = b'IDRK0000' + struct.pack('<QI4sQ4s3I', 0x30 + len(trailer), len(trailer), b'\0' * 4, len(payload),
                                            b'\0' * 4, h, typ, 0) + trailer
            rdb += rec + b'\0' * (-len(rec) % 4)
        game = self.root / 'game'; game.mkdir()
        (game / 'root.rdb').write_bytes(bytes(rdb))
        (game / 'root.rdx').write_bytes(struct.pack('<HhI', 100, -1, 0xF0000000) + struct.pack('<HhI', 101, -1, 0xF0000001))
        (game / '0xf0000000.fdata').write_bytes(bytes(packages[0])); (game / '0xf0000001.fdata').write_bytes(bytes(packages[1]))
        mod = self.root / 'mod'; mod.mkdir()
        (mod / '0x33330001.g1t').write_bytes(ronin_g1t(0x02, 0, 0, 1, struct.pack('<f', 0.0)))   # the 1.0 -> 0 defect
        (mod / '0x33330002.g1t').write_bytes(tex2)
        return game, mod, (m1, m2, t1, t2), (model1, tex1)

    def test_ronin_game_data_slots_and_shared_texture_audit(self):
        g, k = ronin('g1m_tool'), ronin('ktdata')
        game, mod, (m1, m2, t1, t2), (model1, tex1) = self.ronin_game(g, k)
        data = k.GameData(game)
        self.assertEqual(data.read(m1), model1)
        self.assertEqual(data.read(t1), tex1)
        self.assertEqual(k.ktid_candidates(m1, data.kids, data.records), [0x22220001])
        out = self.root / 'out'
        rows = json.loads(cli('rise-of-the-ronin', 'ktdata', 'extract', '--game-data', game, '--hash', hex(m1),
                              '--hash', hex(t1), '--output', out).stdout)
        self.assertEqual([r['file'] for r in rows], ['0x11110001.g1m', '0x33330001.g1t'])
        cli('rise-of-the-ronin', 'ktdata', 'extract', '--game-data', game, '--hash', hex(m1), '--output', out, ok=False)
        slots = json.loads(cli('rise-of-the-ronin', 'ktdata', 'slots', '--game-data', game, '--model', hex(m1),
                               '--mod-root', mod).stdout)
        rows = slots['tables'][0]['slots']
        self.assertEqual([(r['g1t'], r['mod']) for r in rows], [('0x33330001', 'changed'), ('0x33330002', 'same as game')])
        self.assertEqual(rows[0]['uses'][0]['type'], 'COLOR')
        audit = json.loads(cli('rise-of-the-ronin', 'ktdata', 'usage', '--game-data', game, '--mod-root', mod,
                               '--own-models', hex(m1)).stdout)
        self.assertEqual(audit['changed_and_shared'], ['0x33330001'])          # the other model draws it as DIRT
        self.assertEqual(audit['textures'][0]['examples'], ['0x11110002'])

    def test_ronin_kidsdb_edit(self):
        k = ronin('kidsdb_edit')
        def obj(name, kind, props):
            body = b''.join(struct.pack('<3I', 5, len(v), p) for p, v in props) + b''.join(struct.pack(f'<{len(v)}I', *v) for _, v in props)
            rec = b'IDOK0000' + struct.pack('<4I', 24 + len(body), name, kind, len(props)) + body
            return rec + b'\0' * (-len(rec) % 4)
        objs = obj(0x10, k.ASSIGNMENT, [(k.PAIRS, ()), (k.GROUPS, ()), (k.MATERIALS, ()), (k.MODE, (0,))]) + \
            obj(0x20, 0xD186CEEB, [(0x24C114F6, (7, 8, 7))]) + obj(0x30, 1, [(1, (7,))])
        data = b'_DOK0000' + struct.pack('<5I', 28 + len(objs), 0, 0, 0, 0) + objs
        src = self.root / 'db.bin'; src.write_bytes(data); out = self.root / 'a.kidsobjdb'; out2 = self.root / 'b.kidsobjdb'
        cli('rise-of-the-ronin', 'kidsdb_edit', 'replace', src, out, '20:7:9')
        new = out.read_bytes(); self.assertEqual(len(new), len(data))
        get = lambda d, n: k.properties(d, *k.objects(d)[n][:2])
        self.assertEqual(struct.unpack('<3I', get(new, 0x20)[0][3]), (9, 8, 9))
        self.assertEqual(struct.unpack('<I', get(new, 0x30)[0][3]), (7,))                    # other objects untouched
        cli('rise-of-the-ronin', 'kidsdb_edit', 'replace', src, self.root / 'x', '20:55:9', ok=False)
        cli('rise-of-the-ronin', 'kidsdb_edit', 'add-row', src, out2, '--object', '10', '--group', 'aa', '--material', 'bb')
        grown = out2.read_bytes(); self.assertEqual(len(grown), len(data) + 16)
        self.assertEqual(struct.unpack_from('<I', grown, 8)[0], len(grown))
        self.assertEqual([struct.unpack(f'<{p[1]}I', p[3]) for p in get(grown, 0x10)], [(0xaa, 0xbb), (0xaa,), (0xbb,), (2,)])
        self.assertEqual(get(grown, 0x20), get(data, 0x20))

    def test_ronin_onun_chains(self):
        from types import SimpleNamespace as N
        o = ronin('onun_info')
        entry = b''
        for eid, fixed, anchors in ((2, 156, 0), (3, 136, 1)):                  # both parameter block sizes, optional anchors
            entry += struct.pack('<7I', 14, 2, 1, 0, 2, anchors, eid) + bytes(12) + struct.pack('<I', fixed) + bytes(fixed - 4)
            entry += struct.pack('<I', 0) + bytes(36)
            entry += b''.join(struct.pack('<4fIff', 0, 50 - 5 * i, 0, 1, 0, i, 5 * i) for i in range(2))
            entry += struct.pack('<4I', 0, 100 + eid, 1, 200 + eid)
            entry += struct.pack('<4IIfIf', 0, 0x200003, 4, 2, 14, .5, 13, .5) * anchors
        data = b'ONUN5300' + struct.pack('<2I', 28 + len(entry), 1) + struct.pack('<3I', o.CHAINS, 12 + len(entry), 2) + entry
        e = o.chain_entries(N(data=data, chunks={'ONUN': N(offset=0, end=len(data))}))
        self.assertEqual([(x['id'], x['joints'], x['parameter_size'], len(x['anchors'])) for x in e],
                         [(2, [102, 202], 156, 0), (3, [103, 203], 136, 1)])
        self.assertEqual([b for b, _ in e[1]['anchors'][0]['bones']], [14, 13])
        self.assertEqual(e[0]['positions'][1], (0.0, 45.0, 0.0))

    def test_ronin_shader_blobs(self):
        s = ronin('shader_dump')
        def blob(stage, extra=b''):
            dxil = b'DXIL' + struct.pack('<2I', 12, stage << 16) + extra
            body = struct.pack('<I', 36) + dxil
            return b'DXBC' + bytes(16) + struct.pack('<3I', 1, 32 + len(body), 1) + body
        payload = b'pad' + blob(0) + blob(1) + blob(1, b'BLENDWEIGHT')
        z = zlib.compress(payload)
        entry = b'IDRK0000' + struct.pack('<3Q4I', 48 + 4 + len(z), 4 + len(z), len(payload), 0, 1, 2, 0x100000) + \
            struct.pack('<I', len(z)) + z
        self.assertEqual(s.unpack(entry), payload)
        found = s.blobs(payload)
        self.assertEqual([(b['stage'], b['blend_weights']) for b in found], [(0, False), (1, False), (1, True)])
        src = self.root / 'shader.file'; src.write_bytes(entry)
        cli('rise-of-the-ronin', 'shader_dump', src, '--output', self.root / 'dump')
        self.assertTrue((self.root / 'dump' / 'vertex-skin.dxil').is_file())

    def test_ronin_leg_reskin_follows_the_ankle(self):
        g, L = ronin('g1m_tool'), ronin('leg_weights', numpy=True)
        import numpy as np
        game_legs, broken = self.legs(g, True), self.legs(g, False)
        ref_path, tpl, out = self.root / 'ref.g1m', self.root / 'tpl.g1m', self.root / 'new.g1m'
        ref_path.write_bytes(game_legs); tpl.write_bytes(broken)
        chains = ['--left', '11,12,13', '--right', '21,22,23']
        cli('rise-of-the-ronin', 'leg_weights', 'reference', '--body', ref_path, '--wear', ref_path, '--skeleton', tpl,
            *chains, '--output', self.root / 'ref.npz')
        report = json.loads(cli('rise-of-the-ronin', 'leg_weights', 'apply', tpl, '--submesh', '0', '--reference',
                                self.root / 'ref.npz', '--foot-blend', '30', '25', '--output', out).stdout)
        self.assertEqual(report['palette_added'], [])            # every bone was already in the palette
        check = json.loads(cli('rise-of-the-ronin', 'leg_weights', 'check', tpl, out, '--submesh', '0').stdout)
        self.assertEqual(check['errors'], [])
        self.assertEqual(check['stored_weight_sum'], [1.0, 1.0])
        m0, m1 = g.parse(broken), g.parse(out.read_bytes())
        j0, b0 = g.skeleton(m0); j1, b1 = g.skeleton(m1)
        pose = {13: ('x', 35)}                                     # bend the left foot bone
        P, rest0 = L.skin(m0, m0.submeshes[0], L.worlds(m0)[0])
        _, q0 = L.skin(m0, m0.submeshes[0], L.posed_worlds(j0, b0, pose))
        _, rest1 = L.skin(m1, m1.submeshes[0], L.worlds(m1)[0])
        _, q1 = L.skin(m1, m1.submeshes[0], L.posed_worlds(j1, b1, pose))
        feet = (P[:, 1] < 20) & (P[:, 0] > 0)
        self.assertLess(float(np.abs(q0[feet] - rest0[feet]).max()), 1e-6)    # before: the foot ignores the ankle
        self.assertGreater(float(np.linalg.norm(q1[feet] - rest1[feet], axis=1).mean()), 0.5)
        # a bone the palette lacks (the foot) is appended with a native bind
        short = self.legs(g, False, bones=(11, 12, 21, 22, 23))
        grown, rep = L.reskin(short, 0, dict(np.load(self.root / 'ref.npz')), None,
                              ((11, 12, 13), (21, 22, 23)), (30.0, 25.0))
        self.assertEqual(rep['palette_added'], [13])
        gm = g.parse(grown)
        self.assertTrue(all(r['error'] < 1e-4 for r in g.bind_errors(gm) if r['joint'] == 13))
        self.assertQuantised(L)

    def assertQuantised(self, L):
        q = L.quantise({1: 0.333333, 2: 0.333333, 3: 0.333334, 4: 1e-5})
        self.assertEqual(sum(x for _, x in q), 1.0)
        self.assertTrue(all((x * 2048).is_integer() for _, x in q))
        self.assertEqual(len(q), 3)


DD2_NUMPY_SCRIPTS = ('build_karin_textures',)


def dd2_missing():
    return [m for m in ('numpy', 'PIL') if importlib.util.find_spec(m) is None]


def quat_rotate(q, v):
    """Rotate v by the unit quaternion q = (x, y, z, w)."""
    x, y, z, w = q
    t = [2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])]
    return [v[0] + w * t[0] + y * t[2] - z * t[1], v[1] + w * t[1] + z * t[0] - x * t[2],
            v[2] + w * t[2] + x * t[1] - y * t[0]]


def unit(v):
    n = sum(c * c for c in v) ** 0.5
    return [c / n for c in v]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def rot_rows(axis, deg):
    """Rotation by deg about axis, as rows = the rotated X, Y, Z axes (the RE row-major matrix convention)."""
    import math
    x, y, z = unit(axis)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = [[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
         [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
         [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]]
    return [[m[j][i] for j in range(3)] for i in range(3)]


def dd2_bone(name, parent, rows, pos, local_x):
    """meshinfo-style bone: global = 16 floats (rows 0..2 axes in model space, row 3 position), local row 0 = X."""
    glob = [c for r in rows for c in (*r, 0.0)] + [*pos, 1.0]
    return {'name': name, 'parent': parent, 'global': glob, 'local': [*unit(local_x), 0.0] + [0.0] * 12}


class DragonsDogma2Tools(unittest.TestCase):
    """Chain spec math, mesh header patch, CLSP reader and the dev console client, on synthetic data. DD2Tool (C#),
    the REFramework Lua scripts and the Blender scripts need .NET, the game or Blender and are not run here."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding dd2 ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_dd2_chain_spec_swing_and_tilt(self):
        import math
        m = module('dragons-dogma-2', 'make_chain_spec')
        for d in ([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, 0, -1], [0.3, -0.8, 0.5], [-0.99, 0.01, 0.1], [2, 2, -1]):
            q = m.swing_from_x(d)
            self.assertAlmostEqual(dot(q, q), 1.0, places=12)
            self.assertEqual(q[0], 0.0)                        # a swing: no twist about X
            for a, b in zip(quat_rotate(q, [1.0, 0.0, 0.0]), unit(d)):
                self.assertAlmostEqual(a, b, places=12)
        # skirt-like rig: four roots around a vertical axis off the origin, under a tilted hip; two-node chains whose
        # rest directions point mostly down, in rotated parent frames
        centre = (0.05, 0.9, -0.02)
        bones = [dd2_bone('Hip', None, rot_rows([0.3, 1.0, 0.2], 25), (0.0, 1.0, 0.0), [1, 0, 0])]
        groups = []
        for k in range(4):
            t = math.radians(90 * k + 10)
            pos = (centre[0] + 0.15 * math.cos(t), centre[1], centre[2] + 0.12 * math.sin(t))
            root, tip = f'K_Skirt_{k}', f'K_Skirt_{k}_1'
            bones.append(dd2_bone(root, 'Hip', rot_rows([math.cos(t), 0.4, math.sin(t)], 40 + 7 * k), pos,
                                  [0.2 * math.cos(t), -1.0, 0.25 * math.sin(t) + 0.1]))
            bones.append(dd2_bone(tip, root, rot_rows([0, 0, 1], 0), (pos[0], pos[1] - 0.1, pos[2]), [0.05, -1.0, 0.3]))
            groups.append({'joints': [root, tip], 'setting': 'skirt'})
        groups.append({'joints': ['K_Skirt_0'], 'setting': 'hair'})      # other settings are left alone
        angle = 0.25
        m.tilt_outward({'bones': bones}, groups, 'skirt', angle)
        self.assertNotIn('aldir', groups[-1])
        by = {b['name']: b for b in bones}
        cx = sum(by[g['joints'][0]]['global'][12] for g in groups[:4]) / 4
        cz = sum(by[g['joints'][0]]['global'][14] for g in groups[:4]) / 4
        for g in groups[:4]:
            r = by[g['joints'][0]]['global']
            u = [r[12] - cx, 0.0, r[14] - cz]                    # outward, horizontal, from the roots' centre axis
            self.assertEqual(len(g['aldir']), len(g['joints']))
            for j, q in zip(g['joints'], g['aldir']):
                pm = by[by[j]['parent']]['global']
                axes = [pm[4 * i:4 * i + 3] for i in range(3)]    # parent axes in model space
                d = by[j]['local'][0:3]                          # rest direction, parent frame
                v = quat_rotate(q, [1.0, 0.0, 0.0])               # cone axis, parent frame
                self.assertAlmostEqual(math.acos(max(-1.0, min(1.0, dot(v, d)))), angle, places=9)

                def to_model(c):
                    return [sum(c[i] * axes[i][k] for i in range(3)) for k in range(3)]
                self.assertGreater(dot(to_model(v), u), dot(to_model(d), u) + 1e-3)   # turned away from the axis
                up = [dot(axes[i], u) for i in range(3)]
                normal = [d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0]]
                self.assertAlmostEqual(dot(v, normal), 0.0, places=9)   # turned in the plane of d and u

    def test_dd2_patch_mesh_header(self):
        body = (struct.pack('<II', 0x4853454D, 251205828) + bytes(range(14)) + struct.pack('<H', 33411)
                + bytes(range(200, 240)))
        mesh = self.root / 'karin body.mesh.260421070'
        mesh.write_bytes(body)
        out = cli('dragons-dogma-2', 'patch_mesh_header', mesh).stdout
        self.assertIn('flags 33411 -> 4099', out)
        patched = mesh.read_bytes()
        self.assertEqual(struct.unpack_from('<H', patched, 22)[0], 4099)
        self.assertEqual(patched[:22] + patched[24:], body[:22] + body[24:])
        cli('dragons-dogma-2', 'patch_mesh_header', mesh, '--flags', 3)
        self.assertEqual(struct.unpack_from('<H', mesh.read_bytes(), 22)[0], 3)
        old = self.root / 'old.mesh.240423143'
        old_bytes = struct.pack('<II', 0x4853454D, 240423143) + bytes(32)
        old.write_bytes(old_bytes)
        cli('dragons-dogma-2', 'patch_mesh_header', old, ok=False)      # only the DD2 V3 (.260421070) layout
        self.assertEqual(old.read_bytes(), old_bytes)

    def test_dd2_clsp_dump_reads_presets(self):
        m = module('dragons-dogma-2', 'clsp_dump')
        self.assertEqual(m.murmur3(b'', 1), 0x514E28B7)              # MurmurHash3 x86_32 reference vectors
        self.assertEqual(m.murmur3(b'Hello, world!', 1234), 0xFAF6CDB3)
        self.assertEqual(m.name_hash('L_Breast'), 1164880656)          # the value DD2Tool (REE-Lib) prints for it
        capsule = bytearray(112)
        struct.pack_into('<IIIIii', capsule, 0, 1, m.name_hash('L_Leg_Upper'), m.name_hash(''), 0, 1 << 14, 0)
        struct.pack_into('<3f', capsule, 32, 0.1, 0.2, 0.3)
        struct.pack_into('<3f', capsule, 48, 0.4, 0.5, 0.6)
        struct.pack_into('<f', capsule, 64, 0.05)
        sphere = bytearray(112)
        struct.pack_into('<IIIIii', sphere, 0, 0, 0x1234, m.name_hash(''), 0, 0, 7)
        struct.pack_into('<4f', sphere, 32, 1.0, 2.0, 3.0, 0.25)
        clsp = self.root / 'synthetic.clsp.3'
        clsp.write_bytes(struct.pack('<IiQ', 0x50534C43, 2, 32) + bytes(16) + capsule + sphere)
        rows = m.parse(clsp, {m.name_hash('L_Leg_Upper'): 'L_Leg_Upper', m.name_hash(''): '<none>'})
        self.assertEqual([r['shape'] for r in rows], ['Capsule', 'Sphere'])
        self.assertEqual((rows[0]['joint'], rows[0]['pair'], rows[0]['flags1']), ('L_Leg_Upper', '<none>', 16384))
        self.assertEqual((rows[0]['p0'], rows[0]['p1'], rows[0]['r']), ([0.1, 0.2, 0.3], [0.4, 0.5, 0.6], 0.05))
        self.assertEqual((rows[1]['joint'], rows[1]['flags2'], rows[1]['pos'], rows[1]['r']),
                         ('0x1234', 7, [1.0, 2.0, 3.0], 0.25))
        meshinfo = self.root / 'meshinfo.json'
        meshinfo.write_text(json.dumps({'bones': [{'name': 'L_Leg_Upper'}]}))
        out = self.root / 'rows.json'
        cli('dragons-dogma-2', 'clsp_dump', clsp, meshinfo, '--json', out)
        self.assertEqual(json.loads(out.read_text())[0]['joint'], 'L_Leg_Upper')

    def test_dd2_devcmd_round_trip_and_missing_game(self):
        import time
        script = KITS / 'dragons-dogma-2' / 'scripts' / 'devcmd.py'
        if not script.is_file():
            self.skipTest('dragons-dogma-2 is not included in this single-game export')
        env = {k: v for k, v in os.environ.items() if k != 'DD2_GAME_DIR'}

        def run(*args):
            return subprocess.run([sys.executable, '-B', str(script), *map(str, args)], capture_output=True, text=True,
                                  env=env, timeout=30)
        missing = run('-e', 'return 1')
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn('DD2_GAME_DIR', missing.stderr)
        game = self.root / 'Dragons Dogma 2'
        self.assertNotEqual(run('-e', 'return 1', '--game-dir', game).returncode, 0)
        self.assertFalse(game.exists())                                  # nothing is created for a wrong folder
        (game / 'reframework').mkdir(parents=True)
        data = game / 'reframework' / 'data' / 'karin_dev'
        process = subprocess.Popen([sys.executable, '-B', str(script), '-e', 'return K.player() ~= nil', '--timeout', '20',
                                    '--game-dir', str(game)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   env=env)
        try:
            cmd, deadline = None, time.time() + 15
            while cmd is None and time.time() < deadline:            # stand in for karin_dev.lua: answer the command
                try:
                    cmd = json.loads((data / 'cmd.json').read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    time.sleep(0.05)
            self.assertIsNotNone(cmd)
            self.assertEqual(cmd['lua'], 'return K.player() ~= nil')
            (data / 'result.json').write_text(json.dumps({'id': cmd['id'], 'result': True}), encoding='utf-8')
            stdout, stderr = process.communicate(timeout=20)
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()
        self.assertEqual(process.returncode, 0, stderr)
        self.assertEqual(json.loads(stdout), {'id': cmd['id'], 'result': True})


SIFU_KIT = KITS / 'sifu'
SIFU_DEPENDENCIES = {'make_textures': ('numpy', 'PIL'), 'frames_to_gif': ('PIL',)}


def sifu_missing(script):
    """Modules a Sifu plain-Python script needs that are not installed (the other scripts use the standard library)."""
    return [m for m in SIFU_DEPENDENCIES.get(script, ()) if importlib.util.find_spec(m) is None]


def sifu_run(name, *args, env=None, ok=True):
    """Run a Sifu kit script with its own SIFU_* environment (profiles.py reads SIFU_MODELS_DIR at import time)."""
    path = SIFU_KIT / 'scripts' / f'{name}.py'
    if not path.is_file():
        raise unittest.SkipTest('sifu is not included in this single-game export')
    if sifu_missing(name):
        raise unittest.SkipTest('pip install -r requirements.txt -r portable-kits/sifu/requirements.txt (missing '
                                + ', '.join(sifu_missing(name)) + ')')
    full = {k: v for k, v in os.environ.items() if not k.startswith('SIFU_')}
    full.update(env or {}, PYTHONIOENCODING='utf-8')
    process = subprocess.run([sys.executable, '-B', str(path), *map(str, args)], capture_output=True, text=True,
                             encoding='utf-8', env=full, timeout=300)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{name}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def png(path, mode, size, colour):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new(mode, size, colour).save(path)


class SifuTools(unittest.TestCase):
    """Bone-chain tuning, textures, release packaging and burst GIFs on synthetic data. The Blender build, the UE
    Python, the PowerShell tools, the editor plugin (C++) and SifuExport (C#) need Blender, UE 4.26 or the game."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding sifu ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    @staticmethod
    def dynamics():
        """Two simulated chains on spare bones plus two kinematic colliders, in the layout dyn_stage.py writes."""
        def body(bone, length, radius, kinematic=False):
            return {'bone': bone, 'type': 'capsule', 'center': [length / 2, 0.0, 0.0], 'radius': radius,
                    'length': length, 'kinematic': kinematic}
        bodies = [body('pelvis', 20.0, 9.0, True), body('head', 18.0, 8.0, True),
                  body('cloth_a_01', 12.0, 2.0), body('cloth_a_02', 10.0, 1.5), body('acc_side_l', 8.0, 1.0)]
        joints = [{'child': b, 'parent': p} for b, p in (('cloth_a_01', 'pelvis'), ('cloth_a_02', 'cloth_a_01'),
                                                         ('acc_side_l', 'head'))]
        tune = dict(masses=[0.3, 0.2], freq=1.5, zeta=0.5, lin_damp=8.0, ang_damp=4.0, swing=[40, 30], twist=6,
                    collide=['pelvis'])
        chains = [{'name': 'A', 'bones': ['cloth_a_01', 'cloth_a_02'], 'tune': tune},
                  {'name': 'Hair_side_L', 'bones': ['acc_side_l']}]           # no tune: the module's CHAINS entry
        return {'bodies': bodies, 'joints': joints, 'chains': chains, 'rest_overlap_pairs': [['cloth_a_01', 'pelvis']]}

    def test_sifu_dyn_tuning_drives_and_collision_filter(self):
        import math
        m = module('sifu', 'dyn_tuning')
        dyn = self.dynamics()
        node = {'stale': True}
        report = m.apply(dyn, node)
        self.assertEqual(node, m.NODE)                                       # node replaced, not merged
        bodies = {b['bone']: b for b in dyn['bodies']}
        joints = {j['child']: j for j in dyn['joints']}

        def icom(b):                                                         # capsule inertia about its COM
            length = b['length'] + 2 * b['radius']
            return b['mass'] * (length * length / 12 + b['radius'] ** 2 / 4)
        # chain A: sub-chain inertia about each joint by the parallel-axis theorem along the straight chain
        a1, a2 = bodies['cloth_a_01'], bodies['cloth_a_02']
        self.assertEqual((a1['mass'], a2['mass'], a1['lin_damp'], a2['ang_damp']), (0.3, 0.2, 8.0, 4.0))
        s1, s2 = 12.0, 10.0
        isub = [icom(a1) + 0.3 * (s1 / 2) ** 2 + icom(a2) + 0.2 * (s1 + s2 / 2) ** 2, icom(a2) + 0.2 * (s2 / 2) ** 2]
        w = 2 * math.pi * 1.5
        for k, (bone, body) in enumerate((('cloth_a_01', a1), ('cloth_a_02', a2))):
            jt = joints[bone]
            self.assertEqual(jt['drive_stiffness'], round(w * w * isub[k] / icom(body), 1))
            self.assertEqual(jt['drive_damping'], round(2 * 0.5 * w * isub[k] / icom(body), 2))
            self.assertEqual((jt['swing1'], jt['swing2'], jt['twist']), ([40.0, 30.0][k],) * 2 + (6.0,))
            # acceleration drive on I_com gives the sub-chain its mode frequency about the joint
            self.assertAlmostEqual(jt['drive_stiffness'] * icom(body) / isub[k] / (w * w), 1.0, places=3)
            self.assertEqual(report['A'][k]['bone'], bone)
        side = m.CHAINS['Hair_side_L']
        self.assertEqual(bodies['acc_side_l']['mass'], side['masses'][0])
        self.assertEqual(joints['acc_side_l']['swing1'], float(side['swing'][0]))
        # collisions: only the chain's own colliders, plus pairs overlapping at rest; chains never touch each other
        expected = {('cloth_a_01', 'head'), ('cloth_a_02', 'head'), ('cloth_a_01', 'pelvis'), ('acc_side_l', 'pelvis'),
                    ('cloth_a_01', 'acc_side_l'), ('cloth_a_02', 'acc_side_l')}
        self.assertEqual(dyn['disable_pairs'], sorted([list(p) for p in expected]))
        self.assertNotIn(['cloth_a_02', 'pelvis'], dyn['disable_pairs'])
        self.assertNotIn(['acc_side_l', 'head'], dyn['disable_pairs'])
        # command line: re-tunes cloth.json in place, keeps the other sections, prints the per-joint report
        cloth = self.root / 'cloth.json'
        cloth.write_text(json.dumps({'cloth': [{'name': 'Cloth_Skirt'}], 'dynamics': self.dynamics(),
                                     'rigidbody': {'stale': True}}), encoding='utf-8')
        printed = json.loads(sifu_run('dyn_tuning', cloth).stdout)
        data = json.loads(cloth.read_text(encoding='utf-8'))
        self.assertEqual(data['dynamics'], json.loads(json.dumps(dyn)))
        self.assertEqual(data['rigidbody'], m.NODE)
        self.assertEqual(data['cloth'], [{'name': 'Cloth_Skirt'}])
        self.assertEqual(printed, json.loads(json.dumps(report)))

    def test_sifu_make_textures_channels_and_ue_build(self):
        if sifu_missing('make_textures'):
            self.skipTest('pip install -r portable-kits/sifu/requirements.txt (missing '
                          + ', '.join(sifu_missing('make_textures')) + ')')
        import numpy as np
        from PIL import Image
        models, work, remote = self.root / 'models', self.root / 'work y', 'Remote/work/y'
        colours = {'SkinFace': (200, 150, 120), 'HairCostume': (240, 240, 250), 'ClothUV123': (20, 30, 90),
                   'ClothUV4567': (180, 20, 40), 'AccentsProps': (90, 90, 90)}
        for page, colour in colours.items():                       # profile "y": Atlas_<page>_BaseColor.png pages
            png(models / 'Karin_Y_BlenderSafe' / 'textures' / f'Atlas_{page}_BaseColor.png', 'RGBA', (8, 8), colour + (37,))
            ao = Image.fromarray(np.array([[0, 128], [255, 64]], np.uint8), 'L')
            (work / 'ao').mkdir(parents=True, exist_ok=True)
            ao.save(work / 'ao' / f'AO_{page}.png')
        env = {'SIFU_MODELS_DIR': str(models)}
        out = sifu_run('make_textures', 'y', work, remote, env=env).stdout
        self.assertIn('TEXTURES_DONE 13 textures, 6 materials', out)
        tex = work / 'tex'
        flat, black = Image.open(tex / 'T_Karin_Flat_N.png'), Image.open(tex / 'T_Karin_Black.png')
        self.assertEqual((flat.mode, flat.size, black.mode, black.size), ('RGB', (64, 64), 'RGB', (16, 16)))
        self.assertTrue((np.asarray(flat) == [128, 128, 255]).all() and not np.asarray(black).any())
        for name, page, alpha in (('T_Y_SkinFace_CS', 'SkinFace', 255), ('T_Y_ClothUV123_C', 'ClothUV123', 0)):
            a = np.asarray(Image.open(tex / f'{name}.png'))
            self.assertEqual(a.shape, (2048, 2048, 4))                 # skin keeps alpha 255, cloth and hair 0 (W-like)
            self.assertTrue((a[..., 3] == alpha).all())
            src = Image.open(models / 'Karin_Y_BlenderSafe' / 'textures' / f'Atlas_{page}_BaseColor.png')
            self.assertTrue((a[..., :3] == np.asarray(src.convert('RGBA').resize((2048, 2048), Image.LANCZOS))[..., :3]).all())
        ao = np.array([[0, 128], [255, 64]]) / 255.0
        for name, rough, calpha, strength in (('T_Y_SkinFace_S_face', 140, 230, 0.6), ('T_Y_SkinFace_S_skin', 150, 230, 0.8),
                                              ('T_Y_HairCostume_S_hair', 115, 255, 0.9), ('T_Y_ClothUV123_S_cloth', 205, 255, 1.0)):
            s = np.asarray(Image.open(tex / f'{name}.png')).astype(int)
            self.assertEqual(s.shape, (2, 2, 4))                       # ComboMap: R rough, G metal 0, B AO, A mask
            self.assertTrue((s[..., 0] == rough).all() and not s[..., 1].any() and (s[..., 3] == calpha).all())
            want = np.round(np.clip(1.0 - strength * (1.0 - ao), 0, 1) ** 0.8 * 255)
            self.assertLessEqual(np.abs(s[..., 2] - want).max(), 1)
        cfg = json.loads((work / 'ue_build.json').read_text(encoding='utf-8'))
        self.assertEqual((cfg['fbx'], cfg['cloth_json'], cfg['out_json'], cfg['asset_dir']),
                         (remote + '/SK_W_MainChar_01.fbx', remote + '/cloth.json', remote + '/ue_build_out.json', 'Karin_Y'))
        self.assertEqual(sorted(cfg['textures']), sorted(p.stem for p in tex.glob('*.png')))
        self.assertTrue(all(path == f'{remote}/tex/{name}.png' for name, (path, _) in cfg['textures'].items()))
        self.assertEqual(cfg['textures']['T_Karin_Flat_N'][1], 'normal')
        face, body, cloth = cfg['materials']['Karin_Face'], cfg['materials']['Karin_Body'], cfg['materials']['Karin_Cloth123']
        self.assertEqual((face['parent'], face['BaseColor'], face['ComboMap'], face['textures']['Color_Old']),
                         ('w_head', 'T_Y_SkinFace_CS', 'T_Y_SkinFace_S_face', 'T_Y_SkinFace_CS'))
        self.assertEqual((body['parent'], body['ComboMap']), ('w_body', 'T_Y_SkinFace_S_skin'))
        self.assertEqual((cloth['parent'], cloth['Normal'], cloth['ComboMap']), ('w_cloth', 'T_Karin_Flat_N', 'T_Y_ClothUV123_S_cloth'))
        # --flat-dir copies existing files instead of generating them
        given, work2 = self.root / 'flat', self.root / 'work2'
        png(given / 'T_Karin_Flat_N.png', 'RGB', (2, 2), (1, 2, 3))
        png(given / 'T_Karin_Black.png', 'RGB', (2, 2), (4, 5, 6))
        (work2 / 'ao').mkdir(parents=True)
        for page in colours:
            (work2 / 'ao' / f'AO_{page}.png').write_bytes((work / 'ao' / f'AO_{page}.png').read_bytes())
        sifu_run('make_textures', 'y', work2, remote, '--flat-dir', given, env=env)
        self.assertEqual(Image.open(work2 / 'tex' / 'T_Karin_Flat_N.png').getpixel((1, 1)), (1, 2, 3))
        # without SIFU_MODELS_DIR the atlas pages are not found
        sifu_run('make_textures', 'y', self.root / 'work3', remote, ok=False)

    def test_sifu_package_release_folder_and_zip(self):
        import hashlib
        import zipfile
        pak = 'pakchunk99-KarinY_P'
        out, release = self.root / 'out', self.root / 'release'
        (out / 'y').mkdir(parents=True)
        (out / 'y' / f'{pak}.pak').write_bytes(b'synthetic pak ' * 100)
        (out / 'y' / f'{pak}.sig').write_bytes(b'synthetic sig')
        game = 'Games\\Steam\\steamapps\\common\\Sifu'
        sifu_run('package_release', 'y', 3, '2026-10-13', '--out-root', out, '--release-dir', release, '--game-dir', game + '\\')
        folder = release / pak
        self.assertEqual(sorted(p.name for p in folder.iterdir()), sorted([f'{pak}.pak', f'{pak}.sig', '安装说明.txt']))
        for ext in ('.pak', '.sig'):
            self.assertEqual((folder / f'{pak}{ext}').read_bytes(), (out / 'y' / f'{pak}{ext}').read_bytes())
        raw = (folder / '安装说明.txt').read_bytes()
        self.assertEqual(raw.count(b'\n'), raw.count(b'\r\n'))            # CRLF text for Windows users
        text = raw.decode('utf-8')
        self.assertIn('版本 v3（2026-10-13）', text)
        self.assertIn(f'   {game}\\Sifu\\Content\\Paks\\\r\n', text)          # trailing separator of --game-dir dropped
        for ext in ('.pak', '.sig'):
            self.assertIn(f'{pak}{ext}  {hashlib.md5((out / "y" / f"{pak}{ext}").read_bytes()).hexdigest()}', text)
        self.assertIn('苦无', text)                                         # the profile's own note
        with zipfile.ZipFile(release / f'{pak}_v3.zip') as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), [f'{pak}/{pak}.pak', f'{pak}/{pak}.sig', f'{pak}/安装说明.txt'])
            for name in z.namelist():
                self.assertEqual(z.read(name), (folder / name.split('/', 1)[1]).read_bytes())
        # the example path falls back to SIFU_GAME_DIR, then to a placeholder
        for env, want in (({'SIFU_GAME_DIR': 'Games\\Sifu'}, 'Games\\Sifu\\Sifu'), ({}, '<Steam 库>\\steamapps\\common\\Sifu\\Sifu')):
            target = self.root / f'release {len(env)}'
            sifu_run('package_release', 'y', 3, '2026-10-13', '--out-root', out, '--release-dir', target, env=env)
            self.assertIn(want, (target / pak / '安装说明.txt').read_text(encoding='utf-8'))
        # profiles without release text, and a missing release folder argument, are refused before anything is written
        bad = self.root / 'bad'
        sifu_run('package_release', 'karin_original', 1, '2026-10-13', '--out-root', out, '--release-dir', bad, ok=False)
        sifu_run('package_release', 'y', 1, '2026-10-13', '--out-root', out, ok=False)
        self.assertFalse(bad.exists())

    def test_sifu_frames_to_gif_timings_and_sheet(self):
        if sifu_missing('frames_to_gif'):
            self.skipTest('pip install -r requirements.txt (missing Pillow)')
        from PIL import Image
        cap = self.root / 'cap'
        cap.mkdir()
        for i, colour in enumerate(((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0))):
            Image.new('RGB', (20, 10), colour).save(cap / f'run_{i:03d}.jpg', quality=95)
        (cap / 'run.txt').write_text('0.0\n66.4\n133.0\n200.2', encoding='utf-8')
        out = sifu_run('frames_to_gif', cap, 'run', self.root / 'run').stdout
        self.assertIn('4 frames', out)
        with Image.open(self.root / 'run.gif') as gif:
            self.assertEqual((gif.n_frames, gif.size), (4, (20, 10)))
            durations = []
            for i in range(gif.n_frames):
                gif.seek(i)
                durations.append(gif.info['duration'])
        for got, want in zip(durations, (66, 67, 67, 100)):                 # GIF stores 10 ms units
            self.assertLess(abs(got - want), 10)
        sifu_run('frames_to_gif', cap, 'run', self.root / 'crop', 0, 0, 10, 5, 2)
        for name, size in (('run_sheet.jpg', (6 * 20, 10)), ('crop.gif', (10, 5)), ('crop_sheet.jpg', (2 * 10, 2 * 5))):
            with Image.open(self.root / name) as im:                          # sheet: 6 columns by default
                self.assertEqual(im.size, size)


PAL_KIT = KITS / 'palworld'
PAL_GROUPS = {'skirt', 'tail', 'twintails', 'sidehair', 'fronthair', 'ears', 'ribbons'}
PAL_SETTINGS = ('damping', 'stiffness', 'world_loc', 'world_rot', 'radius', 'limit_angle')


def pal_kit():
    if not PAL_KIT.is_dir():
        raise unittest.SkipTest('palworld is not included in this single-game export')
    return PAL_KIT


def pal_source(rel):
    return (pal_kit() / rel).read_text(encoding='utf-8')


def pal_functions(rel, names, **namespace):
    """Top-level functions of a Blender script compiled on their own (the script itself needs bpy at import time)."""
    tree = ast.parse(pal_source(rel))
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    if sorted(n.name for n in body) != sorted(names):
        raise AssertionError(f'{rel}: expected functions {names}, found {[n.name for n in body]}')
    exec(compile(ast.Module(body=body, type_ignores=[]), str(pal_kit() / rel), 'exec'), namespace)
    return namespace


def pal_strings(rel, function=None):
    """String constants of a script, or of one of its top-level functions."""
    tree = ast.parse(pal_source(rel))
    if function:
        tree = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == function)
    return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


class PalworldTools(unittest.TestCase):
    """Kawaii tune merge and curves, the tuning file, gen_ue_config.py and the PowerShell tools on synthetic data. The
    Blender build and simulator, the UE Python, the PalModTools plugin (C++) and PalExport (C#) need Blender, UE 5.1 or
    the game."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding palworld ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_pal_kawaii_merge_and_curve(self):
        tune = {'skirt': {'damping': 0.15, 'limit_angle': 65, 'gravity': [0, 0, -80], 'stiffness_curve': [[0, 1], [1, 0.7]],
                          'capsule_radius': {'thigh_l': 7.5}, 'extra_capsules': [{'bone': 'pelvis', 'a': [0, 0, 80],
                                                                                  'b': [1, 0, 80], 'radius': 9.0}],
                          'note': 'ignored'},
                'tail': {'capsules': [{'bone': 'pelvis', 'a': [-4, 0, 82], 'b': [4, 0, 82], 'radius': 9.75},
                                      {'bone': 'thigh_r', 'a': [-9, 0, 82], 'b': [-9, 1, 76], 'radius': 9.5}],
                         'capsule_radius': {'pelvis': 3.0}, 'dummy': 2.0, 'ring_levels': [1, 2], 'compliance': 'Rubber'}}
        ns = pal_functions('scripts/blender/kawaii_sim.py', ['merged', 'curve'], json=json, TUNE=tune)
        merged, curve = ns['merged'], ns['curve']
        # curves: linear multipliers over the length rate from the root, clamped to the end keys, 1.0 when absent
        keys = [[0, 1], [0.5, 0.8], [1, 0.5]]
        self.assertEqual(curve(None, 0.3), 1.0)
        self.assertEqual(curve([], 0.3), 1.0)
        for x, want in ((-1, 1.0), (0, 1.0), (0.25, 0.9), (0.5, 0.8), (0.75, 0.65), (1, 0.5), (2, 0.5)):
            self.assertAlmostEqual(curve(keys, x), want)
        # physics.json group (geometry and default dynamics) + physics_tune.json dynamics
        settings = dict(damping=0.25, stiffness=0.12, world_loc=0.8, world_rot=0.8, radius=2.5, limit_angle=40)
        derived = [{'bone': 'thigh_l', 'a': [9, 0, 80], 'b': [9, 1, 70], 'radius': 9.0, 'vrm_radius': 10.0},
                   {'bone': 'thigh_r', 'a': [-9, 0, 80], 'b': [-9, 1, 70], 'radius': 9.0, 'vrm_radius': 10.0}]
        skirt = {'name': 'skirt', 'roots': ['skirtA_02', 'skirtB_02'], 'settings': dict(settings), 'capsules': derived,
                 'gravity': [0, 0, -60]}
        before = json.dumps(skirt)
        m = merged(skirt)
        self.assertEqual(json.dumps(skirt), before)                          # the input group is not modified
        self.assertEqual(m['settings'], dict(settings, damping=0.15, limit_angle=65))
        self.assertEqual((m['gravity'], m['stiffness_curve'], m['roots']), ([0, 0, -80], [[0, 1], [1, 0.7]], skirt['roots']))
        self.assertNotIn('note', m)
        self.assertEqual([(c['bone'], c['radius']) for c in m['capsules']], [('thigh_l', 7.5), ('thigh_r', 9.0), ('pelvis', 9.0)])
        # explicit capsules replace the derived ones (radius overrides still apply) and are copied, not shared
        tail = merged({'name': 'tail', 'roots': ['cloth_A_01'], 'settings': dict(settings), 'capsules': derived})
        self.assertEqual([(c['bone'], c['radius']) for c in tail['capsules']], [('pelvis', 3.0), ('thigh_r', 9.5)])
        self.assertEqual((tail['dummy'], tail['ring_levels'], tail['compliance'], tail['settings']), (2.0, [1, 2], 'Rubber', settings))
        self.assertNotIn('gravity', tail)
        tail['capsules'][0]['radius'] = 99
        self.assertEqual(tune['tail']['capsules'][0]['radius'], 9.75)
        # every physics.json group needs a physics_tune.json entry
        with self.assertRaises(KeyError):
            merged({'name': 'ears', 'roots': ['ear_01'], 'settings': dict(settings)})

    def test_pal_physics_tune_covers_build_groups(self):
        tune = json.loads(pal_source('scripts/physics_tune.json'))['groups']
        # the groups build_pal.py writes to physics.json (group("<name>", ...) calls) all have tuning entries
        tree = ast.parse(pal_source('scripts/blender/build_pal.py'))
        built = {n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, 'id', None) == 'group'
                 and n.args and isinstance(n.args[0], ast.Constant)}
        self.assertEqual(built, PAL_GROUPS)
        self.assertEqual(set(tune), PAL_GROUPS)
        known = pal_strings('scripts/blender/kawaii_sim.py', 'merged')       # keys merged() reads; others are ignored
        number = (int, float)
        for name, t in tune.items():
            with self.subTest(group=name):
                self.assertFalse(set(t) - known, 'keys the simulator and ue_build_abp.py would ignore')
                for k in ('damping', 'stiffness', 'world_loc', 'world_rot'):
                    if k in t: self.assertTrue(0 <= t[k] <= 1, k)
                if 'radius' in t: self.assertGreater(t['radius'], 0)
                if 'limit_angle' in t: self.assertTrue(0 <= t['limit_angle'] <= 180)
                if 'gravity' in t: self.assertTrue(len(t['gravity']) == 3 and all(isinstance(v, number) for v in t['gravity']))
                for k in ('stiffness_curve', 'damping_curve', 'limit_angle_curve'):
                    if k in t:
                        xs = [p[0] for p in t[k]]
                        self.assertTrue(all(len(p) == 2 and p[1] >= 0 for p in t[k]) and xs == sorted(set(xs)))
                        self.assertTrue(0 <= xs[0] and xs[-1] <= 1)
                for c in t.get('capsules', []) + t.get('extra_capsules', []):
                    self.assertTrue(isinstance(c['bone'], str) and c['radius'] > 0 and len(c['a']) == len(c['b']) == 3)
        # merged against a synthetic physics.json: every node gets numeric settings, ue_build_abp.py reads all of them
        ns = pal_functions('scripts/blender/kawaii_sim.py', ['merged'], json=json, TUNE=tune)
        defaults = dict(damping=0.3, stiffness=0.15, world_loc=0.8, world_rot=0.8, radius=1.5, limit_angle=35)
        for name in sorted(PAL_GROUPS):
            g = ns['merged']({'name': name, 'roots': [f'{name}_01'], 'settings': dict(defaults), 'capsules': []})
            self.assertTrue(all(isinstance(g['settings'][k], number) for k in PAL_SETTINGS))
        abp = pal_strings('scripts/ue/ue_build_abp.py')
        self.assertTrue(set(PAL_SETTINGS) | {'gravity', 'dummy', 'capsules', 'stiffness_curve', 'damping_curve',
                                             'limit_angle_curve'} <= abp)

    def test_pal_gen_ue_config_paths_and_helpers(self):
        missing = [m for m in ('numpy', 'PIL') if importlib.util.find_spec(m) is None]
        if missing:
            self.skipTest('pip install -r requirements.txt -r portable-kits/palworld/requirements.txt (missing '
                          + ', '.join(missing) + ')')
        from PIL import Image
        script = pal_kit() / 'scripts' / 'gen_ue_config.py'
        player = 'Pal/Content/Pal/Model/Character/Player'
        listing = self.root / 'player list.txt'
        listing.write_text('\n'.join([
            'mounted 1 containers, 9 files',                                   # PalExport's stderr line (2>&1)
            f'{player}/Head/Head010/SK_Player_Female_Head010.uasset', f'{player}/Head/Head010/SK_Player_Female_Head010.uexp',
            f'{player}/Head/Head002/SK_Player_Female_Head002.uasset', f'{player}/Head/Head002/SK_Player_Male_Head002.uasset',
            f'{player}/Head/Head002/MI_Player_Female_Head002.uasset', f'{player}/Hair/Hair003/SK_Player_Hair003.uasset',
            f'{player}/Hair/Hair001/SK_Player_Hair001.uasset ', f'{player}/Hair/Hair001/SK_Player_Hair001_Physics.uasset']),
            encoding='utf-8')
        run = self.root / 'run 1'
        process = subprocess.run([sys.executable, '-B', str(script), str(run), str(listing)], capture_output=True, text=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn('heads 2 hairs 2', process.stdout)
        cfg = json.loads((run / 'ue_config.json').read_text(encoding='utf-8'))
        game = '/Game/Pal/Model/Character/Player'
        self.assertEqual(cfg['head_paths'], [f'{game}/Head/Head002/SK_Player_Female_Head002', f'{game}/Head/Head010/SK_Player_Female_Head010'])
        self.assertEqual(cfg['hair_paths'], [f'{game}/Hair/Hair001/SK_Player_Hair001', f'{game}/Hair/Hair003/SK_Player_Hair003'])
        self.assertEqual(cfg['hidden_material'], 'MI_Karin_Skin')
        for name, rgba in (('T_Karin_FlatN', (128, 128, 255, 255)), ('T_Karin_Black', (0, 0, 0, 255)),
                           ('T_Karin_SkinM', (0, 102, 255, 255)), ('T_Karin_SkinSSS', (176, 97, 79, 255))):
            spec = cfg['textures'][name]
            with Image.open(run / 'textures' / spec['file']) as im:
                self.assertEqual((im.mode, im.size, im.getpixel((3, 3))), ('RGBA', (4, 4), rgba))
        self.assertEqual((cfg['textures']['T_Karin_FlatN']['normal'], cfg['textures']['T_Karin_SkinSSS']['srgb']), (True, True))
        self.assertEqual(cfg['textures']['T_Karin_Body'], {'file': 'Karin_Body.png', 'srgb': True, 'normal': False})
        mats = cfg['materials']
        self.assertEqual(sorted(mats), ['MI_Karin_Costume', 'MI_Karin_Face', 'MI_Karin_Hair', 'MI_Karin_Skin'])
        self.assertEqual((mats['MI_Karin_Skin']['parent'], mats['MI_Karin_Face']['textures']['Base Texture']),
                         ('/Game/Pal/Material/Character/Common/MI_PalLit_HumanSkin', 'T_Karin_Face'))
        self.assertTrue(all(t in cfg['textures'] for m in mats.values() for t in m['textures'].values()))
        sock = cfg['body_sockets'][0]
        self.assertEqual((sock['name'], sock['bone']), ('Socket_BackWeapon_R', 'spine_03'))
        self.assertAlmostEqual(sock['loc'][0], 8.96 * 0.85)
        bad = subprocess.run([sys.executable, '-B', str(script), str(run)], capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)

    def test_pal_tools_environment_and_staging(self):
        import shutil
        tools = pal_kit() / 'tools'
        pwsh = shutil.which('pwsh')
        if not pwsh or sys.platform != 'win32':
            self.skipTest('needs PowerShell 7 (pwsh) on Windows')
        names = ('palx_run.ps1', 'cook_and_pack.ps1', 'verify_paks.ps1', 'run_py.ps1', 'build_plugin.ps1')
        env = {k: v for k, v in os.environ.items() if not k.startswith('PAL_')}

        def ps(script, *args, extra=None, ok=True):
            process = subprocess.run([pwsh, '-NoProfile', '-NonInteractive', '-File', str(script), *map(str, args)],
                                     capture_output=True, text=True, encoding='utf-8', errors='replace',
                                     env=dict(env, **(extra or {})), timeout=120)
            if (process.returncode == 0) != ok:
                raise AssertionError(f'{script}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
            return process.stdout
        # every tool parses, and stops before doing anything when its machine paths are not given
        driver = self.root / 'driver.ps1'
        driver.write_text("$r = [ordered]@{}\nforeach ($f in $args) {\n  $e = $null; $t = $null\n"
                          "  [void][System.Management.Automation.Language.Parser]::ParseFile($f, [ref]$t, [ref]$e)\n"
                          "  try { & $f *> $null; $m = 'ran' } catch { $m = \"$_\" }\n"
                          "  $r[(Split-Path $f -Leaf)] = @{ parse = $e.Count; error = $m } }\n$r | ConvertTo-Json -Compress\n",
                          encoding='utf-8')
        report = json.loads(ps(driver, *(tools / n for n in names)))
        for name, want in zip(names, ('PAL_GAME_DIR', 'PAL_WORK_ROOT', 'PAL_WORK_ROOT', 'PAL_UE_ROOT', 'PAL_UE_ROOT')):
            self.assertEqual(report[name]['parse'], 0, name)
            self.assertIn(want, report[name]['error'], name)
        # fake executables: PalExport echoes its arguments, repak lists the stage folder into the pak file
        echo, repak = self.root / 'echo.cmd', self.root / 'repak.cmd'
        echo.write_text('@echo off\r\necho ARGS %*\r\n', encoding='ascii')
        repak.write_text('@echo off\r\nif not "%~1"=="pack" exit /b 3\r\ndir /s /b /a-d "%~6" > "%~7"\r\n', encoding='ascii')
        work, game, project = self.root / 'work root', self.root / 'game dir', self.root / 'project'
        (work / 'tools').mkdir(parents=True)
        out = ps(tools / 'palx_run.ps1', 'ue', 'list', 'Player/', '-Exe', echo, extra={'PAL_WORK_ROOT': str(work), 'PAL_GAME_DIR': str(game)})
        self.assertIn(f'ARGS "{game}\\Pal\\Content\\Paks" "{work}\\tools\\Mappings.usmap" "{work}\\tools\\oo2core_9_win64.dll" '
                      f'"{work}\\extract\\ue" list Player/', out)
        out = ps(tools / 'verify_paks.ps1', 'r9', '-Exe', echo, '-Usmap', 'm.usmap', '-Oodle', 'o.dll', extra={'PAL_WORK_ROOT': str(work)})
        self.assertEqual(out.count(f'ARGS "{work}\\out\\r9" m.usmap o.dll "{work}\\extract\\verify_r9"'), 3)
        self.assertIn('VERIFY_DONE', out)
        cooked = project / 'Saved/Cooked/Windows/Pal/Content'
        content = {'Karin_Body_P': ['Pal/Model/Character/Player/Outfit/SK_Player_Female_Outfit_OldCloth001/SK_Player_Female_Outfit_OldCloth001.uasset',
                                    'Pal/Blueprint/Character/Player/Imp_Cloth/ABP_F_OldCloth001_Implimentation.uexp',
                                    'Mods/KarinPal/Textures/T_Karin_Body.uasset', 'Mods/KarinPal/Materials/MI_Karin_Skin.uasset'],
                   'Karin_Face_P': ['Pal/Model/Character/Player/Head/Head001/SK_Player_Female_Head001.uasset',
                                    'Pal/Model/Character/Player/Head/Head026/SK_Player_Female_Head026.ubulk'],
                   'Karin_HideHair_P': ['Pal/Model/Character/Player/Hair/Hair001/SK_Player_Hair001.uasset']}
        dummies = ['Pal/Model/Character/Skeleton/Human/SK_PalHuman_Skeleton.uasset',
                   'Pal/Blueprint/Character/Player/Female/ALI_HumanCloth.uasset',
                   'Pal/Model/Character/Player/Outfit/SK_Player_Female_Outfit_OldCloth001/MI_Other.uasset',
                   'Pal/Model/Character/Player/Head/Head001/SK_Player_Male_Head001.uasset']
        for rel in [r for v in content.values() for r in v] + dummies:
            (cooked / rel).parent.mkdir(parents=True, exist_ok=True)
            (cooked / rel).write_bytes(b'synthetic')
        ps(tools / 'cook_and_pack.ps1', '-SkipCook', '-Install', 't1', '-Repak', repak, extra={'PAL_WORK_ROOT': str(work), 'PAL_UE_ROOT': str(self.root / 'ue'),
           'PAL_PROJECT': str(project), 'PAL_GAME_DIR': str(game)})
        mods = game / 'Pal/Content/Paks/~mods'
        self.assertEqual(sorted(p.name for p in mods.iterdir()), sorted(f'{n}.pak' for n in content))
        for name, files in content.items():
            listed = (mods / f'{name}.pak').read_text(encoding='utf-8', errors='replace').splitlines()
            stage = work / 'stage' / 't1' / name
            self.assertEqual(sorted(listed), sorted(str(stage / 'Pal/Content' / f).replace('/', '\\') for f in files))
        ps(tools / 'cook_and_pack.ps1', '-SkipCook', '-Install', 't2', '-Repak', repak,
           extra={'PAL_WORK_ROOT': str(work), 'PAL_UE_ROOT': str(self.root / 'ue'), 'PAL_PROJECT': str(project)}, ok=False)
        self.assertFalse((work / 'out' / 't2').exists())                     # -Install without the game folder: refused first

    def test_pal_provenance_and_portability(self):
        import hashlib
        import re
        kit = pal_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/palworld/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/palworld/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith('ModTools/Palworld/') or r['source'] == 'PalModding/tools/palx_run.ps1')
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/palworld/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths, LF only, and no third-party plugin source (KawaiiPhysics is obtained separately)
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotIn(b'\r', data, rel)
            self.assertNotIn('kawaiiphysics', Path(rel).name.lower())

SM2 = 'marvels-spider-man-2'
# Spider-Man 2 scripts whose import (and --help) needs only the standard library; the others also need numpy and Pillow.
# scipy, etcpak and ALERT's dat1lib are imported on first use, so no script needs them for --help.
SM2_STDLIB_SCRIPTS = {'sm2_common', 'sm2_dat1', 'crc64_table', 'sm2_stage', 'sm2_install', 'i30_build', 'i30_texture',
                      'i30_actor', 'i30_actor_edit', 'sm2_index', 'sm2_find', 'sm2_extract', 'suit_models',
                      'test_actor_roundtrip'}


def sm2_missing(script):
    """numpy / Pillow that a Spider-Man 2 script imports and that are not installed."""
    if script in SM2_STDLIB_SCRIPTS:
        return []
    return [m for m in ('numpy', 'PIL') if importlib.util.find_spec(m) is None]


def sm2_header(pairs, fill):
    """i30 asset header: u32 type, u8 0, u8 pairs, u16 extra (0), then 8 bytes per pair."""
    return struct.pack('<IBBH', 0x98906B9F, 0, pairs, 0) + bytes([fill]) * (8 * pairs)


def sm2_archive(name):
    return name.encode('ascii').ljust(40, b'\0') + struct.pack('<QQIHI', 1, 2, 3, 4, 5)


def sm2_toc(dat1, inst, path, spans, ids, sizes, archives, tex_ids, tex_meta, headers):
    """Minimal i30 toc in the layout sm2_install.TOC reads: u32 magic, u32 size, DAT1 with its eight sections."""
    d = dat1.DAT1(struct.pack('<IIIHH', dat1.MAGIC, 0x51B8E006, 16, 0, 0))
    for tag, data in ((inst.T_SPANS, b''.join(struct.pack('<II', *s) for s in spans)),
                      (inst.T_IDS, struct.pack(f'<{len(ids)}Q', *ids)),
                      (inst.T_SIZES, b''.join(struct.pack('<IIIi', *s) for s in sizes)),
                      (inst.T_ARCH, b''.join(archives)),
                      (inst.T_TEXIDS, struct.pack(f'<{len(tex_ids)}Q', *tex_ids)),
                      (inst.T_TEXMETA, b''.join(tex_meta)),
                      (inst.T_TEXHDR, struct.pack('<I', len(tex_ids))),
                      (inst.T_HDRS, headers)):
        d.set(tag, data)
    body = d.save()
    data = struct.pack('<II', inst.TOC_MAGIC, len(body)) + body
    Path(path).write_bytes(data)
    return data


class MarvelsSpiderMan2Tools(unittest.TestCase):
    """.stage format, the release installer and the .actor object codec on synthetic data. Index, extraction, fitting,
    the batch / carrier builders and the offline readbacks need the game, ALERT's dat1lib and the source VRM."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding sm2 ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_sm2_stage_roundtrip_and_asset_ids(self):
        import zipfile
        st = module(SM2, 'sm2_stage')
        table = module(SM2, 'crc64_table').TABLE

        def reference(path):     # bitwise reflected CRC-64/ECMA-182, init = polynomial, no final xor; id = crc >> 2 | 1 << 63
            p = path.lower().replace('\\', '/')
            while '//' in p:
                p = p.replace('//', '/')
            crc = poly = 0xC96C5795D7870F42
            for b in p.encode('utf-8'):
                crc ^= b
                for _ in range(8):
                    crc = (crc >> 1) ^ (poly if crc & 1 else 0)
            return (crc >> 2) | 1 << 63
        self.assertEqual(table[1], 0xB32E4CBE03A75F6F)
        for path in ('a', 'configs/inventory/x.config', 'Characters\\Hero\\X.model', 'ü/ß.texture'):
            self.assertEqual(st.crc64_path(path), reference(path), path)
        # asset ids of the default Peter / Miles suits as listed by the game's toc
        peter = 'characters/hero/hero_spiderman_advanced/hero_spiderman_advanced.model'
        self.assertEqual(st.crc64_path(peter), 0xA6D53AE572ACCADC)
        self.assertEqual(st.crc64_path('characters/hero/hero_spiderman_miles_updated/hero_spiderman_miles_updated.model'),
                         0x841353C2023080D8)
        self.assertEqual(st.crc64_path('Characters\\Hero\\hero_spiderman_advanced//HERO_SPIDERMAN_ADVANCED.model'),
                         0xA6D53AE572ACCADC)
        # write -> read keeps order, spans, ids, headers, texture meta and payloads
        header, meta = sm2_header(2, 0x11)[:-3], bytes(range(72))      # 21 bytes: padding after it is exercised
        tex = st.crc64_path('characters/hero/x/textures/x_c.texture')
        assets = [(0, 0x8000000000000001, b'raw payload', None, None), (0, st.crc64_path(peter), b'model' * 9, header, None),
                  (1, tex, b'hd mips', None, None), (0, tex, b'sd mips', header, meta), (0, 0x8000000000000002, b'm', None, meta)]
        stage = self.root / 'synthetic mod.stage'
        st.write_stage(stage, assets, 'Synthetic', '', 'two spans')
        info, back = st.read_stage(stage)
        self.assertEqual(info, {'game': 'MSM2', 'format_version': 2, 'name': 'Synthetic', 'author': '',
                                'description': 'two spans'})
        self.assertEqual(back, [(s, a, h, t, d) for s, a, d, h, t in assets])
        with zipfile.ZipFile(stage) as z:
            names = z.namelist()
            self.assertEqual(names, ['info.json', '0/8000000000000001', '0/A6D53AE572ACCADC', f'1/{tex:016X}',
                                     f'0/{tex:016X}', '0/8000000000000002'])
            self.assertEqual(z.read(names[1]), b'raw payload')                 # no header / meta: stored as is
            blob = z.read(names[4])                                             # STG wrapper, header + meta
            self.assertEqual(struct.unpack_from('<4I', blob), (st.STG_MAGIC, 3, 21, 72))
            self.assertEqual((blob[16:37], blob[48:120], blob[128:]), (header, meta, b'sd mips'))
            blob = z.read(names[5])                                             # meta only
            self.assertEqual(struct.unpack_from('<4I', blob), (st.STG_MAGIC, 2, 0, 72))
            self.assertEqual((blob[16:88], blob[96:]), (meta, b'm'))
        self.assertEqual(st.stg_unwrap(b'STG'), (None, None, b'STG'))
        # entries may also be named by asset path; folders that are not span numbers are ignored
        other = self.root / 'paths.stage'
        with zipfile.ZipFile(other, 'w') as z:
            z.writestr('info.json', '{"name": "p"}')
            z.writestr('0/', b'')
            z.writestr('0/' + peter, b'by path')
            z.writestr('2\\' + peter.upper(), st.stg_wrap(b'x', header=header))
            z.writestr('docs/readme.txt', b'ignored')
        self.assertEqual(st.read_stage(other), ({'name': 'p'}, [(0, 0xA6D53AE572ACCADC, None, None, b'by path'),
                                                               (2, 0xA6D53AE572ACCADC, header, None, b'x')]))

    def test_sm2_install_status_uninstall(self):
        import warnings
        quiet = warnings.catch_warnings()
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        warnings.simplefilter('ignore', ResourceWarning)                      # the installer reads files with open().read()
        st, dat1, inst = module(SM2, 'sm2_stage'), module(SM2, 'sm2_dat1'), module(SM2, 'sm2_install')
        game = self.root / 'game dir'
        (game / 'd' / 'mods').mkdir(parents=True)
        (game / 'd' / 'mods' / 'mod7').write_bytes(b'stale')                   # left by an older install: removed
        a05, a10, a15, a20, a30 = (1 << 63 | k for k in (5, 10, 15, 20, 30))
        meta = lambda k: bytes([k]) * 72
        orig = sm2_toc(dat1, inst, game / 'toc', spans=[(0, 3), (3, 1)], ids=[a10, a20, a30, a20],
                       sizes=[(100, 0, 0, 0), (200, 0, 100, 16), (300, 1, 0, -1), (400, 1, 300, -1)],
                       archives=[sm2_archive('g\\a0'), sm2_archive('g\\a1')], tex_ids=[a20], tex_meta=[meta(1)],
                       headers=sm2_header(1, 0xA1) + sm2_header(1, 0xA2))
        inst.TOC(game / 'toc').save(self.root / 'resaved')                      # an untouched toc saves back byte for byte
        self.assertEqual((self.root / 'resaved').read_bytes(), orig)
        # a20: same-length header (in place) and new texture meta; a15: new, 2-pair header and meta; a05: new in span 1;
        # a10: longer header (appended, the old bytes stay)
        A, B, C, D = b'A' * 5, b'B' * 7, b'C' * 3, b'D' * 11
        one = self.root / 'one.stage'
        st.write_stage(one, [(0, a20, A, sm2_header(1, 0xB1), meta(2)), (0, a15, B, sm2_header(2, 0xB2), meta(3)),
                             (1, a05, C, None, None), (0, a10, D, sm2_header(2, 0xB4), None)], 'one', '')
        log = []
        report = inst.install(str(game), [str(one)], log.append)
        self.assertEqual([(r['mod'], r['span'], r['id'], r['size'], r['added'], r['header'], r['texmeta']) for r in report],
                         [(0, 0, f'{a20:016X}', 5, False, True, True), (0, 0, f'{a15:016X}', 7, True, True, True),
                          (0, 1, f'{a05:016X}', 3, True, False, False), (0, 0, f'{a10:016X}', 11, False, True, False)])
        self.assertTrue(any('created toc.BAK' in x for x in log))
        self.assertEqual((game / 'toc.BAK').read_bytes(), orig)
        self.assertEqual(sorted(p.name for p in (game / 'd' / 'mods').iterdir()), ['mod0'])
        self.assertEqual((game / 'd' / 'mods' / 'mod0').read_bytes(), A + B + C + D)
        t = inst.TOC(game / 'toc')
        self.assertEqual((t.spans, t.ids), ([[0, 4], [4, 2]], [a10, a15, a20, a30, a05, a20]))
        self.assertEqual([t.archive_name(i) for i in range(len(t.archives))], ['g\\a0', 'g\\a1', 'd\\mods\\mod0'])
        self.assertEqual(t.sizes, [[11, 2, 15, 56], [7, 2, 5, 32], [5, 2, 0, 16], [300, 1, 0, -1], [3, 2, 12, -1],
                                   [400, 1, 300, -1]])
        self.assertEqual([t.get_header(i) for i in range(3)], [sm2_header(2, 0xB4), sm2_header(2, 0xB2), sm2_header(1, 0xB1)])
        self.assertEqual(bytes(t.headers[:16]), sm2_header(1, 0xA1))
        self.assertEqual((t.tex_ids, bytes(t.tex_meta)), ([a15, a20], meta(3) + meta(2)))
        first = (game / 'toc').read_bytes()
        out = cli(SM2, 'sm2_install', '--game', game, 'status').stdout
        self.assertIn('archives 3', out)
        self.assertIn('mod0', out)
        self.assertIn('toc.BAK present', out)
        # two stages: mod0, mod1 in command-line order, the later one wins for the same asset; toc.BAK is kept
        two = self.root / 'two.stage'
        st.write_stage(two, [(0, a20, b'EE', None, None)], 'two', '')
        cli(SM2, 'sm2_install', '--game', game, 'install', one, two, '--report', self.root / 'report.json')
        t = inst.TOC(game / 'toc')
        self.assertEqual([t.archive_name(i) for i in (2, 3)], ['d\\mods\\mod0', 'd\\mods\\mod1'])
        self.assertEqual(t.sizes[t.ids.index(a20)], [2, 3, 0, 16])
        self.assertEqual([r['mod'] for r in json.loads((self.root / 'report.json').read_text())], [0, 0, 0, 0, 1])
        self.assertEqual((game / 'toc.BAK').read_bytes(), orig)
        # every install starts again from toc.BAK
        cli(SM2, 'sm2_install', '--game', game, 'install', one)
        self.assertEqual((game / 'toc').read_bytes(), first)
        self.assertEqual(sorted(p.name for p in (game / 'd' / 'mods').iterdir()), ['mod0'])
        cli(SM2, 'sm2_install', '--game', game, 'uninstall')
        self.assertEqual((game / 'toc').read_bytes(), orig)
        self.assertEqual(list((game / 'd' / 'mods').iterdir()), [])

    def test_sm2_actor_object_roundtrip(self):
        A = module(SM2, 'i30_actor')
        names = ['Transform', 'Light', 'Enabled', 'Count', 'Scale', 'Offset', 'Id', 'Model', 'Tags', 'Empty', 'Child',
                 'Nothing', 'Small', 'Signed']
        str_base = 16 + 12 * 2                                                  # two sections, no unknowns
        strings, offs = b'', {}
        for n in names:
            offs[n] = str_base + len(strings)
            strings += n.encode() + b'\0'

        def field(name, t, value):
            flags = (len(value) << 4 | 1) if isinstance(value, list) else 1 << 4
            return A.Field(name, offs[name], zlib.crc32(name.encode()), flags, 0, t, value)
        child = A.Obj([field('Small', A.T_U8, 7), field('Signed', A.T_I16, -3)])
        obj = A.Obj([field('Enabled', A.T_BOOL, True), field('Count', A.T_U32, 0xDEADBEEF), field('Scale', A.T_F32, 1.5),
                     field('Offset', A.T_F32, [0.25, -2.0, 8.0]), field('Id', A.T_ID, 0x8000000000001234),
                     field('Model', A.T_STR, A.Str('characters/x/x.model', 0x1234, 0x8000000000005678)),
                     field('Tags', A.T_STR, [A.Str('ab', 1, 2), A.Str('', 0, 0)]), field('Empty', A.T_U16, []),
                     field('Child', A.T_OBJ, child), field('Nothing', A.T_NULL, None)])
        want = {'Enabled': True, 'Count': 0xDEADBEEF, 'Scale': 1.5, 'Offset': [0.25, -2.0, 8.0], 'Id': 0x8000000000001234,
                'Model': 'characters/x/x.model', 'Tags': ['ab', ''], 'Empty': [], 'Child': {'Small': 7, 'Signed': -3},
                'Nothing': None}
        w = A.Writer()
        w.obj(obj)
        blob = bytes(w.b)
        self.assertEqual(struct.unpack_from('<4I', blob), (0, A.MARK, 10, len(blob) - 16))
        self.assertEqual(len(blob) % 4, 0)
        self.assertEqual(blob.index(struct.pack('<I', 0xDEADBEEF)) % 2, 1)     # values are packed without alignment
        by_off = {v: k for k, v in offs.items()}
        back, end = A.Reader(blob, 0, by_off.__getitem__).obj(0)
        self.assertEqual((end, back.to_py()), (len(blob), want))
        self.assertEqual((back.field('Model').value.h32, back.field('Model').value.h64), (0x1234, 0x8000000000005678))
        w2 = A.Writer()
        w2.obj(back)
        self.assertEqual(bytes(w2.b), blob)
        with self.assertRaises(ValueError):
            A.Reader(blob[:4] + b'\0' * 4 + blob[8:], 0, by_off.__getitem__).obj(0)
        # actor container: header, DAT1, strings block, ActorPriusBuilt rows, 16-aligned component data
        actor = A.Actor.__new__(A.Actor)
        actor.hdr_a, actor.hdr_b, actor.trailer, actor.unknowns, actor.refs = 0x40000000, 0x1234, b'', b'', []
        actor.tags, actor.order = [A.SEC_PRIUS, A.SEC_PRIUS_DATA], [A.SEC_PRIUS, A.SEC_PRIUS_DATA]
        actor.str_base, actor.strings = str_base, strings
        actor.sec = {A.SEC_PRIUS: b'', A.SEC_PRIUS_DATA: b''}
        actor.components = [A.Component(0x1111, 'Transform', offs['Transform'], 0xAAAA, 0, 0, 0, 0xFFFFFFFF, obj=obj),
                            A.Component(0x2222, 'Light', offs['Light'], 0xBBBB, 0, 0, 0, 0xFFFFFFFF)]
        raw = actor.save()
        parsed = A.Actor(raw)
        self.assertEqual(struct.unpack_from('<IBBHI', raw), (A.ACTOR_TYPE, 0, 1, 0, 0x40000000 | (len(raw) - 16)))
        self.assertEqual([(c.id, c.name, c.size) for c in parsed.components],
                         [(0x1111, 'Transform', len(blob)), (0x2222, 'Light', 0)])
        self.assertEqual((parsed.components[0].raw, parsed.components[0].obj.to_py(), parsed.components[1].obj),
                         (blob, want, None))
        self.assertEqual(parsed.find_string('Model'), offs['Model'])
        self.assertEqual(parsed.save(), raw)
        self.assertEqual(parsed.save(reencode=False), raw)
        self.assertNotIn('dat1lib', sys.modules)                              # ALERT is imported only to hash new names


DG_KIT = KITS / 'days-gone'
# Days Gone scripts that need only the standard library; the others import numpy.
DG_STDLIB_SCRIPTS = {'paklist', 'pakextract', 'pakwrite', 'uhdr', 'upkg', 'retarget_imports', 'retarget_inplace',
                     'shader_skips', 'fix_root_pose', 'patch_looks', 'make_pak', 'dgpaths'}


def dg_missing(script=None):
    """numpy, when a Days Gone script needs it and it is not installed"""
    if script in DG_STDLIB_SCRIPTS:
        return []
    return [m for m in ('numpy',) if importlib.util.find_spec(m) is None]


def dg_kit():
    if not DG_KIT.is_dir():
        raise unittest.SkipTest('days-gone is not included in this single-game export')
    return DG_KIT


def dg(name):
    dg_kit()
    if dg_missing(name):
        raise unittest.SkipTest('pip install -r portable-kits/days-gone/requirements.txt (missing numpy)')
    return module('days-gone', name)


def dg_run(name, *args, env=None, ok=True):
    """Run a Days Gone kit script with none of the caller's DG_* variables (plus env)"""
    path = dg_kit() / 'scripts' / f'{name}.py'
    full = {k: v for k, v in os.environ.items() if not k.startswith('DG_')}
    full.update(env or {}, PYTHONIOENCODING='utf-8')
    process = subprocess.run([sys.executable, '-B', str(path), *map(str, args)], capture_output=True, text=True,
                             encoding='utf-8', env=full, timeout=120)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{name}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def dg_fstr(s):
    b = s.encode('ascii') + b'\0'
    return struct.pack('<i', len(b)) + b


def dg_package(names, imports, exports, ver=500, licensee=34):
    """Minimal cooked UE4 package in the layout upkg.Package reads: summary, name table (with the 4-byte hash pairs of
    Bend's version 500 / licensee 34 packages), imports, exports, empty depends map, asset registry count, export data.
    imports: (class package, class name, outer, object name); exports: (class index, outer, name, data)."""
    ix = {n: i for i, n in enumerate(names)}
    hb = b'\0' * 4 if ver >= 504 or licensee >= 34 else b''
    def summary(total, name_off, imp_off, exp_off, dep_off, reg_off):
        return (struct.pack('<Iiiiii', 0x9E2A83C1, -6, 864, ver, licensee, 0) + struct.pack('<i', total)
                + dg_fstr('None') + struct.pack('<I', 0x80000000)
                + struct.pack('<8i', len(names), name_off, 0, 0, len(exports), exp_off, len(imports), imp_off)
                + struct.pack('<4i', dep_off, 0, reg_off, 0) + b'\x11' * 16
                + struct.pack('<3i', 1, len(exports), len(names)) + struct.pack('<HHHIi', 4, 11, 2, 0, 0) * 2
                + struct.pack('<IiIii', 0, 0, 0, 0, 0) + struct.pack('<iqii', reg_off, 0, 0, 0))
    name_blob = b''.join(dg_fstr(n) + hb for n in names)
    imp_blob = b''.join(struct.pack('<7i', ix[cp], 0, ix[cn], 0, outer, ix[n], 0) for cp, cn, outer, n in imports)
    name_off = len(summary(0, 0, 0, 0, 0, 0))
    imp_off = name_off + len(name_blob)
    exp_off = imp_off + len(imp_blob)
    dep_off = exp_off + 72 * len(exports)
    reg_off = dep_off + 4 * len(exports)
    total = off = reg_off + 4
    exp_blob = b''
    for cls, outer, name, data in exports:
        exp_blob += struct.pack('<iiiiiIii', cls, 0, outer, ix[name], 0, 0, len(data), off) + bytes(40)
        off += len(data)
    return (summary(total, name_off, imp_off, exp_off, dep_off, reg_off) + name_blob + imp_blob + exp_blob
            + bytes(4 * len(exports)) + bytes(4) + b''.join(e[3] for e in exports))


def dg_mesh(bones, extra_pose=None):
    """Synthetic cooked skeletal mesh: one export whose data holds the reference skeleton (bone infos, then local
    transforms quat xyzw / translation / scale) and, optionally, a second serialized copy of some transforms, then
    64 bytes of other data. bones: (name, parent, quat, translation)"""
    names = ['/Script/CoreUObject', '/Script/Engine', 'Package', 'Class', 'SkeletalMesh', 'Skeleton', 'None',
             '/Game/Karin/deacon_head_standard_Skeleton', 'deacon_head_standard_Skeleton', 'deacon_head_standard']
    names += [b[0] for b in bones]
    ix = {n: i for i, n in enumerate(names)}
    pose = b''.join(struct.pack('<10f', *q, *t, 1, 1, 1) for _, _, q, t in bones)
    data = (b'\0' * 8 + struct.pack('<i', len(bones)) + b''.join(struct.pack('<iii', ix[n], 0, p) for n, p, _, _ in bones)
            + struct.pack('<i', len(bones)) + pose + b'\0' * 8 + (extra_pose(pose) if extra_pose else b'') + b'\xcd' * 64)
    imports = [('/Script/CoreUObject', 'Package', 0, '/Script/Engine'), ('/Script/CoreUObject', 'Class', -1, 'SkeletalMesh'),
               ('/Script/CoreUObject', 'Package', 0, '/Game/Karin/deacon_head_standard_Skeleton'),
               ('/Script/Engine', 'Skeleton', -3, 'deacon_head_standard_Skeleton')]
    return dg_package(names, imports, [(-2, 0, 'deacon_head_standard', data)])


class DaysGoneTools(unittest.TestCase):
    """pak v3, package / reference skeleton, root pose, lid amplifier, vertex buffer, AnimDynamics spring and
    per-track anim tools, lid calibration and the PowerShell tools on synthetic data. The Blender scripts, the UE 4.11
    editor import / cook and DgExport (C#) need Blender, UE 4.11 or the game."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding days gone ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def test_dg_pak_v3_write_list_extract(self):
        import hashlib
        src = self.root / 'src'
        files = {'Characters/Deacon/parts/head/deacon_head_standard.uasset': bytes(range(256)) * 700,   # 3 zlib blocks
                 'Karin/Materials/Karin_Face.uasset': b'synthetic texture',
                 'Animation/Deacon/empty.uasset': b''}
        for rel, data in files.items():
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            (src / rel).write_bytes(data)
        for flag in ('', '--store'):
            pak = self.root / f'out{flag} 1.pak'
            out = dg_run('pakwrite', src, pak, *([flag] if flag else [])).stdout
            self.assertIn('3 files, mount ../../../BendGame/Content/', out)
            blob = pak.read_bytes()
            magic, ver, io, size = struct.unpack_from('<IIqq', blob, len(blob) - 44)
            self.assertEqual((magic, ver, io + size + 44), (0x5A6F12E1, 3, len(blob)))
            self.assertEqual(blob[-20:], hashlib.sha1(blob[io:io + size]).digest())
            listing = dg_run('paklist', pak).stdout.splitlines()
            self.assertEqual(listing[1], 'mount ../../../BendGame/Content/ count 3')
            rows = [l.split() for l in listing[2:]]
            self.assertEqual([r[3] for r in rows], sorted(files))                  # stored in sorted path order
            for usz, sz, comp, name in rows:
                self.assertEqual(int(usz), len(files[name]))
                self.assertEqual(comp, 'c1' if not flag and files[name] else 'c0')
                if comp == 'c1' and int(usz) > 1000:
                    self.assertLess(int(sz), int(usz))
            dest = self.root / f'x{flag}'
            self.assertIn('ok 3', dg_run('pakextract', pak, dest).stdout)
            for rel, data in files.items():
                self.assertEqual((dest / rel).read_bytes(), data)
        mounted = self.root / 'mount.pak'
        dg_run('pakwrite', src, mounted, '--mount', '../../../Other/Content/')
        self.assertIn('mount ../../../Other/Content/ count 3', dg_run('paklist', mounted).stdout)
        dg_run('pakwrite', src, ok=False)

    def test_dg_package_refskel_retarget_and_root_pose(self):
        import contextlib, io
        upkg, refskel, R, fix = dg('upkg'), dg('refskel'), dg('retarget_imports'), dg('fix_root_pose')
        import numpy as np
        h = 0.70710677
        bones = [('Armature', -1, (0, 0, 0, 1), (0, 0, 0)), ('Align', 0, (h, 0, 0, -h), (0, 0, 0)),
                 ('Hips', 1, (0, 0, 0, 1), (0, -97.1, 1.5)), ('spine', 2, (0, 0.6, 0, 0.8), (0, 10, 0)),
                 ('face_1544', 3, (0, 0, 0, 1), (1, 2, 3))]
        src = self.root / 'mesh.uasset'
        src.write_bytes(dg_mesh(bones, extra_pose=lambda pose: pose[:80]))   # a second copy of [Armature, Align]
        pkg = upkg.Package(src.read_bytes())
        self.assertTrue(pkg.hashes)
        self.assertEqual(pkg.obj_path(-4), '/Game/Karin/deacon_head_standard_Skeleton.deacon_head_standard_Skeleton')
        self.assertEqual(pkg.ref(pkg.exports[0]['Class']), 'import:Class /Script/Engine.SkeletalMesh')
        rs = refskel.read(src)
        self.assertEqual((rs['names'], rs['parents']), ([b[0] for b in bones], [b[1] for b in bones]))
        rot_x = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])                  # Align: quat (h, 0, 0, -h)
        self.assertTrue(np.allclose(rs['component'][2][:3, :3], rot_x, atol=1e-6))
        self.assertTrue(np.allclose(rs['component'][2][:3, 3], rot_x @ (0, -97.1, 1.5), atol=1e-5))
        spine = rs['component'][3][:3, :3]
        self.assertTrue(np.allclose(spine, rot_x @ refskel.quat_mat(0, 0.6, 0, 0.8), atol=1e-6))
        # retarget the skeleton import: the package grows by the new names, export data and offsets follow
        R.retarget(pkg, '/Game/Karin/deacon_head_standard_Skeleton', '/Game/Characters/Deacon/deacon_master_Skeleton')
        moved = self.root / 'retargeted.uasset'
        moved.write_bytes(pkg.write())
        q = upkg.Package(moved.read_bytes())
        self.assertEqual(q.obj_path(-4), '/Game/Characters/Deacon/deacon_master_Skeleton.deacon_master_Skeleton')
        self.assertEqual(q.export_data(0), pkg.export_data(0))
        self.assertEqual(q.s['TotalHeaderSize'] - pkg.s['TotalHeaderSize'],
                         sum(len(dg_fstr(n)) + 4 for n in ('/Game/Characters/Deacon/deacon_master_Skeleton', 'deacon_master_Skeleton')))
        self.assertTrue(np.allclose(refskel.read(moved)['component'], rs['component']))
        with self.assertRaises(SystemExit):                                   # unknown import: refused
            R.retarget(upkg.Package(src.read_bytes()), '/Game/Nope', '/Game/Other')
        # root pose: Armature -90 deg about X, Align identity, in every serialized copy; component poses from Align
        # down unchanged (identity * R == R * identity), so the bind matrices stay valid
        fixed = self.root / 'fixed.uasset'
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            fix.main(str(moved), str(fixed))
        self.assertIn('patched 2 copies', printed.getvalue())
        rf = refskel.read(fixed)
        self.assertTrue(np.allclose(rf['local'][0][:3, :3], rot_x, atol=1e-6))
        self.assertTrue(np.allclose(rf['local'][1][:3, :3], np.eye(3), atol=1e-6))
        self.assertTrue(np.allclose(rf['component'][1:], rs['component'][1:], atol=1e-5))   # Align and below
        fp = upkg.Package(fixed.read_bytes())
        po = rf['pose_offset'] - fp.exports[0]['SerialOffset']
        self.assertEqual(fp.export_data(0)[-144:-64], fp.export_data(0)[po:po + 80])   # the second copy is patched too
        with self.assertRaises(SystemExit):                                   # no [Armature, Align] pair to patch
            fix.main(str(self._plain_mesh()), str(self.root / 'x.uasset'))

    def _plain_mesh(self):
        path = self.root / 'plain.uasset'
        path.write_bytes(dg_mesh([('Root', -1, (0, 0, 0, 1), (0, 0, 5)), ('Head', 0, (0, 0, 0, 1), (0, 0, 150))]))
        return path

    def test_dg_blink_amp_lid_rest_pose(self):
        amp, refskel = dg('blink_amp'), dg('refskel')
        import numpy as np
        bones = [('Root', -1, (0, 0, 0, 1), (0, 0, 0)), ('Head', 0, (0, 0, 0.6, 0.8), (0, 2, 150)),
                 ('face_1544', 1, (0, 0, 0, 1), (3, 4, 5)), ('KB_Amp_L_Xn', 1, (0, 0, 0, 1), (2, 3, 4)),
                 ('KB_Blink_L_Xn', 3, (0, 0, 0, 1), (0.5, 0, 0))]
        src = self.root / 'mesh.uasset'
        src.write_bytes(dg_mesh(bones, extra_pose=lambda pose: pose))              # the whole pose array twice
        rig, cal = self.root / 'blink_rig.json', self.root / 'lid_calib.json'
        rig.write_text(json.dumps({'bones': {'KB_Blink_L_Xn': {'side': 'L', 'axis_head_local': [-1, 0, 0], 'magnitude': 1.2}}}))
        d_open, d_closed = np.array([0.17, -0.01, -0.14]), np.array([-0.61, -0.19, -0.01])
        cal.write_text(json.dumps({'face_1544': {'open': d_open.tolist(), 'closed': d_closed.tolist()}}))
        before = refskel.read(src)
        out = self.root / 'out.uasset'
        report = amp.main(str(src), str(out), str(rig), str(cal), str(self.root / 'report.json'))
        self.assertEqual(len(report['pose_copies']), 2)
        after = refskel.read(out)
        travel = d_open[0] - d_closed[0]
        L = after['local']
        S = np.linalg.norm(L[3][:3, :3], axis=0)                               # amplifier: R * diag(S)
        self.assertTrue(np.allclose(S, (1.2 / travel, amp.EPS, amp.EPS), atol=1e-5))
        self.assertTrue(np.allclose(L[3][:3, 0] / S[0], (1, 0, 0), atol=1e-6))    # Head X onto minus the lid axis (-X)
        self.assertTrue(np.allclose(L[4][:3, 3], np.array([3, 4, 5]) + d_open, atol=1e-5))
        self.assertTrue(np.allclose(after['component'][4][:3, 3], before['component'][4][:3, 3], atol=1e-4))   # lid rest
        for i in (0, 1, 2):
            self.assertTrue(np.allclose(after['local'][i], before['local'][i]))
        # closing the lid joint moves the lid bone by the magnitude along its axis (plus damped Y/Z motion)
        disp = np.array(report['bones']['KB_Blink_L_Xn']['closed_disp_head'])
        self.assertTrue(np.allclose(disp, (-1.2, 0, 0), atol=0.01))
        blob = out.read_bytes()
        first = after['pose_offset']
        self.assertEqual(blob[first:first + 200], blob[-264:-64])               # both copies carry the new pose
        self.assertEqual(json.loads((self.root / 'report.json').read_text())['verified_rest_positions'], True)

    def test_dg_skelmesh_normals_and_positions_in_place(self):
        N, P = dg('skelmesh_normals'), dg('skelmesh_positions')
        import numpy as np
        n = 1200
        k = np.arange(n)
        pos = np.c_[k % 12, (k // 12) % 10, k // 120].astype(np.float64) * 1.5 + 0.75   # no all-zero position
        uv = np.c_[(k % 37) / 37.0, (k % 41) / 41.0]
        v = np.zeros((n, 32), np.uint8)
        v[:, 0:4] = (255, 128, 128, 255)                                       # TangentX +X, W kept
        v[:, 4:8] = (128, 128, 255, 0)                                         # TangentZ +Z, W = binormal sign
        v[:, 8], v[:, 12] = 3, 255
        v[:, 16:28] = pos.astype('<f4').view(np.uint8).reshape(n, 12)
        v[:, 28:32] = uv.astype('<f2').view(np.uint8).reshape(n, 4)
        head = b'HEAD' * 8 + struct.pack('<6f', 1, 1, 1, 0, 0, 0) + struct.pack('<ii', 32, n)
        data = head + v.tobytes() + b'TAIL' * 4
        rng = np.random.default_rng(7)
        normal = rng.normal(size=(n, 3)) + (0, 0, 2.5)
        normal[7] = (0.3, 0.2, 0.9)
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        cpos, cuv, cn = [pos], [uv], [normal]
        # vertex 5: a second corner at the same position with another UV; vertex 7: a back face (same position and
        # UV, opposite normal) that must not win over the side the old normal (+Z) is on
        cpos += [pos[[5]], pos[[7]]]; cuv += [uv[[5]] + 0.25, uv[[7]]]; cn += [[(1.0, 0, 0)], -normal[[7]]]
        corners = {'pos': np.vstack(cpos), 'uv': np.vstack(cuv), 'normal': np.vstack(cn)}
        out, rep = N.patch(data, corners)
        self.assertEqual((rep['buffer_offset'], rep['vertices'], rep['unmatched']), (len(head), n, 0))
        self.assertGreaterEqual(rep['two_sided_resolved'], 1)
        self.assertEqual(len(out), len(data))
        w = np.frombuffer(out, np.uint8, n * 32, len(head)).reshape(n, 32)
        z = w[:, 4:7] / 127.5 - 1
        x = w[:, 0:3] / 127.5 - 1
        self.assertTrue(np.allclose(z, normal, atol=0.01))
        self.assertLess(np.abs((x * normal).sum(1)).max(), 0.02)
        self.assertTrue((w[:, 3] == 255).all() and (w[:, 7] == 0).all())
        self.assertEqual(w[:, 8:].tobytes(), v[:, 8:].tobytes())
        self.assertEqual((out[:len(head)], out[-16:]), (head, b'TAIL' * 4))
        # vertex moves: matched by position, other float copies outside the buffer are counted, not touched
        sel = np.arange(10)
        tail = b''.join(struct.pack('<3f', *p) for p in pos[sel])
        moves = {'old': pos[sel], 'new': pos[sel] + (0, 0, -0.5)}
        out2, rep2 = P.patch(out + tail, corners['pos'], moves)
        self.assertEqual((rep2['moved_buffer_vertices'], rep2['moves_matched'], rep2['other_copies_of_50_sampled']), (10, 10, 10))
        w2 = np.frombuffer(out2, np.uint8, n * 32, len(head)).reshape(n, 32)
        p2 = w2[:, 16:28].copy().view('<f4').astype(np.float64)
        self.assertTrue(np.allclose(p2[sel], pos[sel] + (0, 0, -0.5)))
        self.assertTrue(np.array_equal(p2[10:], pos[10:]))
        self.assertEqual(w2[:, :16].tobytes(), w[:, :16].tobytes())
        self.assertEqual(out2[-len(tail):], tail)
        with self.assertRaises(ValueError):
            N.find_buffer(data, pos + 100.0)

    def test_dg_abp_springs_quaternions_springs_and_names(self):
        S, refskel, upkg = dg('abp_springs'), dg('refskel'), dg('upkg')
        import numpy as np
        rng = np.random.default_rng(3)
        mats = [np.eye(3), np.diag([1.0, -1, -1]), np.diag([-1.0, 1, -1]), np.diag([-1.0, -1, 1])]   # 180 deg turns
        for _ in range(20):
            qm, r = np.linalg.qr(rng.normal(size=(3, 3)))
            qm = qm @ np.diag(np.sign(np.diag(r)))
            mats.append(qm * np.linalg.det(qm))
        for m in mats:
            q = S.quat_from_matrix(m)
            self.assertAlmostEqual(float(np.linalg.norm(q)), 1.0, places=9)
            self.assertTrue(np.allclose(refskel.quat_mat(*q), m, atol=1e-9))
        # one spring node per chain bone: k = I_pivot * omega^2 (box mass 1), damping = 1 - exp(-drag)
        names = ['Root', 'Head', 'KO_Hair_tail_L', 'KO_Hair_tail_L_001', 'KO_Hair_tail_L_002']
        at = [(0, 0, 0), (0, 0, 150), (8, 3, 160), (9, 5, 150), (10, 6, 138)]
        comp = np.tile(np.eye(4), (5, 1, 1))
        comp[:, :3, 3] = at
        rs = {'names': names, 'parents': [-1, 0, 1, 2, 3], 'component': comp}
        self.assertEqual(S.chain_bones(rs, 'KO_Hair_tail_L'), [(2, 3), (3, 4)])
        cfg = {'groups': [{'name': 'twin', 'chains': ['KO_Hair_tail_L'], 'omega': [15, 13], 'drag': 12, 'limit': [5, 7],
                           'planes': [{'kind': 'radial', 'bone': 'Head', 'center': [0, -2], 'margin': 0.5}]}]}
        specs = S.node_specs(rs, cfg)
        self.assertEqual([s['bone'] for s in specs], ['KO_Hair_tail_L', 'KO_Hair_tail_L_001'])
        for k, s in enumerate(specs):
            a, b = np.array(at[k + 2], float), np.array(at[k + 3], float)
            L = np.linalg.norm(b - a); d = L / 2
            I = (L * L + 4) / 12 + d * d
            self.assertAlmostEqual(s['k'], I * (15, 13)[k] ** 2)
            self.assertAlmostEqual(s['damping'], 1 - np.exp(-12))
            self.assertEqual((s['limit'], s['box'], s['offset'], s['gravity']), ((5, 7)[k], [2.0, L, 2.0], [0.0, d, 0.0], 0.0))
            com = a + (b - a) / L * d
            (pl,) = s['planes']
            n = com - (0, -2, com[2]); n[2] = 0; n /= np.linalg.norm(n)
            self.assertEqual((pl['bone'], pl['clear']), ('Head', 0.5))
            self.assertTrue(np.allclose(refskel.quat_mat(*pl['quat'])[:, 2], n, atol=1e-9))   # plane normal = frame Z
            dist = np.linalg.norm((com - (0, -2, com[2]))[:2])
            self.assertTrue(np.allclose(pl['pos'], np.array((0, -2, com[2])) + n * (dist - 0.5) - at[1], atol=1e-9))
        # bone FNames: a trailing _<number> without leading zeros is the instance number
        stub = type('Names', (), {'names': ['None'], 'name_index': upkg.Package.name_index})()
        def fname(s):
            i, num = struct.unpack('<ii', S.fname(stub, s))
            return stub.names[i], num
        self.assertEqual([fname(s) for s in ('KO_Skirt_0', 'KO_Ribbon_hand_L_1', 'KO_Skirt_0_001', 'Head', 'face_1544')],
                         [('KO_Skirt', 1), ('KO_Ribbon_hand_L', 2), ('KO_Skirt_0_001', 0), ('Head', 0), ('face', 1545)])

    def test_dg_anim_pertrack_track_decoding(self):
        A = dg('anim_pertrack')
        import numpy as np
        def hdr(nkeys, flags, fmt): return struct.pack('<i', nkeys | flags << 24 | fmt << 28)
        # translation, Float96NoW, all components, 3 keys spread over 5 frames (no frame table)
        blob = hdr(3, 0, A.ACF_Float96NoW) + b''.join(struct.pack('<3f', *t) for t in ((0, 0, 0), (2, 4, -6), (4, 4, 0)))
        # translation, Float96NoW, only X and Z stored (component flags 1 | 4), one key = constant
        blob += hdr(1, 5, A.ACF_Float96NoW) + struct.pack('<2f', 1.5, -2.5)
        # rotation, IntervalFixed32NoW: min / range per component, packed 11-11-10 bit keys, frame table (flag 8)
        rot_at = len(blob)
        blob += hdr(2, 7 | 8, A.ACF_IntervalFixed32NoW) + struct.pack('<6f', 0, 1, 0, 1, 0, 0.6)
        blob += struct.pack('<2I', 1023 << 21 | 1023 << 10 | 511, 1023 << 21 | 1023 << 10 | 1022) + bytes([0, 3]) + bytes(2)
        # rotation, Fixed48NoW, one key
        f48_at = len(blob)
        blob += hdr(1, 0, A.ACF_Fixed48NoW) + struct.pack('<3H', 32767, 32767, 32767 + 16384) + bytes(2)
        t, o = A._track(blob, 0, 5, False)
        self.assertEqual(o, 40)
        self.assertTrue(np.allclose(t, [(0, 0, 0), (1, 2, -3), (2, 4, -6), (3, 4, -3), (4, 4, 0)]))
        t, o = A._track(blob, o, 5, False)
        self.assertEqual(o, rot_at)
        self.assertTrue(np.allclose(t, [(1.5, 0, -2.5)] * 5))
        self.assertEqual(A._sizes(A.ACF_IntervalFixed32NoW, 7, True), (4, 24))
        q, o = A._track(blob, o, 4, True)
        self.assertEqual(o, f48_at)
        z = float(np.float32(0.6))
        mid = np.array([0, 0, z / 3, 1 + (np.sqrt(1 - z * z) - 1) / 3])
        self.assertTrue(np.allclose(q[0], (0, 0, 0, 1)) and np.allclose(q[3], (0, 0, z, np.sqrt(1 - z * z))))
        self.assertTrue(np.allclose(q[1], mid / np.linalg.norm(mid)))
        q, o = A._track(blob, o, 3, True)
        self.assertEqual(o, len(blob))
        z = 16384 / 32767
        self.assertTrue(np.allclose(q, [(0, 0, z, np.sqrt(1 - z * z))] * 3, atol=1e-6))

    def test_dg_lid_calib_and_machine_paths(self):
        from unittest import mock
        L, paths = dg('lid_calib'), dg('dgpaths')
        import numpy as np
        names = ['Root', 'Head', 'face_1544', 'face_1911']
        x = np.array([0.2, 0.18, -0.3, -0.6, -0.4, 0.17, 0.19])
        neutral = {'tracks': [{'bone_index': 2, 't': np.c_[x + 1, np.linspace(0, 0.6, 7) + 2, np.full(7, 3.0)]},
                              {'bone_index': 3, 't': np.c_[x[::-1] + 5, np.full(7, 1.0), np.linspace(-1, 1, 7)]}]}
        ref = {'tracks': [{'bone_index': 2, 't': np.array([[1.0, 2, 3], [9, 9, 9]])},
                          {'bone_index': 3, 't': np.array([[5.0, 1, 0], [9, 9, 9]])}]}
        out = L.calib(names, neutral, ref)
        self.assertTrue(np.allclose(out['face_1544']['open'], (0.17, 0.3, 0)))    # per-axis median over the frames
        self.assertTrue(np.allclose(out['face_1544']['closed'], (-0.6, 0.3, 0)))  # the frame lowest along X
        self.assertTrue(np.allclose(out['face_1911']['open'], (0.17, 0, 0)))
        self.assertTrue(np.allclose(out['face_1911']['closed'], (-0.6, 0, 0)))
        # command line: inputs under --cache in the DgExport / raw layout, output JSON with indent 1
        cache = self.root / 'cache dir'
        cache.mkdir()
        (cache / paths.SKEL_JSON).write_text(json.dumps({'bones': [{'name': n} for n in names]}), encoding='utf-8')
        seen = []
        def decode(path):
            seen.append(Path(path))
            return neutral if 'dcn_face_neutral' in str(path) else ref
        target = self.root / 'lid_calib.json'
        with mock.patch.object(L.A, 'decode', decode), mock.patch('sys.stdout', new=__import__('io').StringIO()):
            L.main(['--cache', str(cache), '--out', str(target)])
            L.main(['--cache', str(cache), '--out', str(self.root / 'right.json'), '--joints', 'face_1911'])
        base = cache.joinpath(*paths.ANIM_DIR)
        self.assertEqual(seen[:2], [base / 'facial/FaceMoods/dcn_face_neutral.uasset', base / 'misc/dcn_ref_pose.uasset'])
        self.assertEqual(json.loads(target.read_text()), out)
        self.assertTrue(target.read_text().startswith('{\n "face_1544": {\n  "open": [\n   0.1'))   # indent 1
        self.assertEqual(list(json.loads((self.root / 'right.json').read_text())), ['face_1911'])
        # machine paths come only from DG_CACHE / DG_MODELS_DIR; without them the scripts stop and name the variable
        clean = {k: v for k, v in os.environ.items() if not k.startswith('DG_')}
        with mock.patch.dict(os.environ, clean, clear=True):
            for call, var in ((paths.skel_json, 'DG_CACHE'), (paths.looks_dir, 'DG_CACHE'), (paths.karin_vrm, 'DG_MODELS_DIR')):
                with self.assertRaises(SystemExit) as stop:
                    call()
                self.assertIn(var, str(stop.exception))
        with mock.patch.dict(os.environ, dict(clean, DG_CACHE=str(cache), DG_MODELS_DIR=str(self.root))):
            self.assertEqual(paths.head_uemodel(), str(cache.joinpath(*paths.HEAD_UEMODEL)))
            self.assertEqual(paths.raw_content(), str(cache / 'raw' / 'BendGame' / 'Content'))
            self.assertEqual(paths.karin_vrm(), str(self.root / 'Karin_Original' / 'Karin(Clone).vrm'))
        self.assertIn('DG_CACHE', dg_run('lid_calib', '--out', self.root / 'x.json', ok=False).stderr)
        stage = self.root / 'stage'
        err = dg_run('make_pak', self.root / 'cooked', self.root / 'zz.pak', '--stage', stage, ok=False).stderr
        self.assertIn('DG_CACHE', err)
        self.assertFalse(stage.exists() or (self.root / 'zz.pak').exists())     # refused before anything is written

    def test_dg_tools_environment_and_install(self):
        import hashlib
        import shutil
        tools = dg_kit() / 'tools'
        pwsh = shutil.which('pwsh')
        if not pwsh or sys.platform != 'win32':
            self.skipTest('needs PowerShell 7 (pwsh) on Windows')
        env = {k: v for k, v in os.environ.items() if not k.startswith('DG_')}

        def ps(script, *args, extra=None, ok=True):
            process = subprocess.run([pwsh, '-NoProfile', '-NonInteractive', '-File', str(script), *map(str, args)],
                                     capture_output=True, text=True, encoding='utf-8', errors='replace',
                                     env=dict(env, **(extra or {})), timeout=120)
            if (process.returncode == 0) != ok:
                raise AssertionError(f'{script}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
            return process.stdout
        # every tool parses; the ones that touch the machine stop first when their paths are not given
        # (set_resolution.ps1 is only parsed: running it would change this machine's display mode)
        driver = self.root / 'driver.ps1'
        driver.write_text("param([string]$Dir)\n$r = [ordered]@{}\n"
                          "foreach ($f in Get-ChildItem -LiteralPath $Dir -Filter *.ps1) { $e = $null; $t = $null\n"
                          "  [void][System.Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$t, [ref]$e)\n"
                          "  $r[$f.Name] = @{ parse = $e.Count; error = 'not run' } }\n"
                          "function Run($name, [object[]]$a) { try { & (Join-Path $Dir $name) @a *> $null; $r[$name].error = 'ran' }"
                          " catch { $r[$name].error = \"$_\" } }\n"
                          "Run 'dgx_run.ps1' @('out', 'list'); Run 'cook.ps1' @('log'); Run 'ue_editor.ps1' @()\n"
                          "Run 'install_pak.ps1' @('00'); Run 'watch_launch.ps1' @()\n$r | ConvertTo-Json -Compress\n",
                          encoding='utf-8')
        report = json.loads(ps(driver, tools))
        self.assertEqual(sorted(report), sorted(p.name for p in tools.glob('*.ps1')))
        want = {'dgx_run.ps1': 'DG_GAME_DIR', 'cook.ps1': 'DG_WORK_ROOT', 'ue_editor.ps1': 'DG_UE_ROOT',
                'install_pak.ps1': 'DG_WORK_ROOT', 'watch_launch.ps1': 'DG_WORK_ROOT', 'set_resolution.ps1': 'not run'}
        for name, value in report.items():
            self.assertEqual(value['parse'], 0, name)
            self.assertIn(want[name], value['error'], name)
        # dgx_run.ps1: DgExport gets the game's pak folder, <work>\out\<sub>, the command and its arguments
        work, game = self.root / 'work root', self.root / 'game dir'
        echo = self.root / 'echo.cmd'
        echo.write_text('@echo off\r\necho ARGS %*\r\necho GC %DOTNET_gcServer%\r\n', encoding='ascii')
        out = ps(tools / 'dgx_run.ps1', 'raw', 'list', 'deacon_head', '-Exe', echo,
                 extra={'DG_WORK_ROOT': str(work), 'DG_GAME_DIR': str(game)})
        self.assertIn(f'ARGS "{game}\\BendGame\\Content\\Paks" "{work}\\out\\raw" list deacon_head', out)
        self.assertIn('GC 0', out)
        # install_pak.ps1: hash-checked move from staging into ~mods, the previous pak kept in disabled_mods
        staged, mods = work / 'staging' / 'zz_Karin_P.pak', game / 'BendGame' / 'Content' / 'Paks' / '~mods'
        staged.parent.mkdir(parents=True)
        mods.mkdir(parents=True)
        staged.write_bytes(b'new synthetic pak')
        (mods / 'zz_Karin_P.pak').write_bytes(b'old synthetic pak')
        sha = hashlib.sha256(b'new synthetic pak').hexdigest()
        paths = {'DG_WORK_ROOT': str(work), 'DG_GAME_DIR': str(game)}
        self.assertIn('staged pak hash mismatch', ps(tools / 'install_pak.ps1', '0' * 64, extra=paths, ok=False))
        self.assertEqual((mods / 'zz_Karin_P.pak').read_bytes(), b'old synthetic pak')
        self.assertTrue(staged.is_file())
        self.assertIn('installed ' + sha[:12].upper(), ps(tools / 'install_pak.ps1', sha.upper(), extra=paths))
        self.assertEqual((mods / 'zz_Karin_P.pak').read_bytes(), b'new synthetic pak')
        self.assertEqual((work / 'disabled_mods' / 'zz_Karin_P_prev.pak').read_bytes(), b'old synthetic pak')
        self.assertFalse(staged.exists())
        self.assertIn('no staged pak', ps(tools / 'install_pak.ps1', sha, extra=paths, ok=False))

    def test_dg_provenance_and_portability(self):
        import hashlib
        import re
        kit = dg_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/days-gone/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/days-gone/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        sources = ('ModTools/DaysGone/pytools/', 'ModTools/DaysGone/src/DgExport/', 'ModTools/DaysGone/runs/t',
                   'Mods/DaysGone/Karin_Original_Deacon/Scripts/', 'DGModding/tools/')
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            if r['original_sha256'] is None:
                self.assertTrue(r['source'].startswith('new file written for the portable kit'), r['path'])
                self.assertTrue(r['modified_for_portability'])
            else:
                self.assertTrue(r['source'].startswith(sources), r['source'])
                self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/days-gone/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths; one line-ending style per file (migrated files keep the original's); no sys.path entry is a
        # written-in path; the rejected PhysX / AnimDynamics-retarget tools are not bundled
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertIn(data.count(b'\r\n'), (0, data.count(b'\n')), rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
        for name in ('physchain_v1.py', 'physasset_edit.py', 'abp_dynamics.py'):
            self.assertFalse(list(kit.rglob(name)), name)


W3_KIT = KITS / 'the-witcher-3'
W3_NUMPY_SCRIPTS = ('karin_face',)


def w3_missing(script):
    if script not in W3_NUMPY_SCRIPTS:
        return []
    return [m for m in ('numpy',) if importlib.util.find_spec(m) is None]


def w3_kit():
    if not W3_KIT.is_dir():
        raise unittest.SkipTest('the-witcher-3 is not included in this single-game export')
    return W3_KIT


def w3(name):
    w3_kit()
    if w3_missing(name):
        raise unittest.SkipTest('pip install -r portable-kits/the-witcher-3/requirements.txt (missing numpy)')
    return module('the-witcher-3', name)


def w3_run(name, *args, env=None, ok=True, sub='scripts'):
    """Run a Witcher 3 kit script with none of the caller's W3_* variables (plus env)"""
    path = w3_kit() / sub / f'{name}.py'
    full = {k: v for k, v in os.environ.items() if not k.startswith('W3_')}
    full.update(env or {}, PYTHONIOENCODING='utf-8')
    process = subprocess.run([sys.executable, '-B', str(path), *map(str, args)], capture_output=True, text=True,
                             encoding='utf-8', env=full, timeout=120)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{name}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def w3_ref(key):
    return {'_type': 'handle:IReferencable', '_vars': {'_reference': {'_value': key}}}


def w3_depot(path):
    return {'_type': 'handle:CResource', '_vars': {'_depotPath': {'_value': path}}}


def w3_bbox():
    return {'_vars': {k: {'_vars': {a: {'_type': 'Float', '_value': 0.0} for a in 'XYZW'}} for k in ('Min', 'Max')}}


def w3_vlq_str(raw):
    """Decode a CR2W String value (VLQ length, 0x80 = one-byte chars) -> (text, bytes used)."""
    b = raw[0]
    n, shift, p = b & 0x3F, 6, 1
    more = b & 0x40
    while more:
        n |= (raw[p] & 0x7F) << shift
        more, shift, p = raw[p] & 0x80, shift + 7, p + 1
    return raw[p:p + n].decode('latin-1'), p + n


def w3_props(buf, p):
    """CR2W property list -> ([(name index, type index, value)], end after the u16 0 terminator)."""
    out = []
    while True:
        ni = struct.unpack_from('<H', buf, p)[0]
        if ni == 0:
            return out, p + 2
        ti, size = struct.unpack_from('<HI', buf, p + 2)
        out.append((ni, ti, bytes(buf[p + 8:p + 4 + size])))
        p += 4 + size


def w3_cr2w(bone_names, tail=b'BUFFERDATA'):
    """Minimal CR2W in WolvenKit 7's form: a CSkeleton export whose 'bones' elements carry 'name' as StringAnsi
    (<len+1> chars 00) and nameAsCName, then a second export and trailing buffer bytes."""
    names = ['', 'CSkeleton', 'bones', 'array:SSkeletonBone', 'name', 'StringAnsi', 'nameAsCName', 'CName',
             'parentIndices', 'array:Int16', 'CDyngResource'] + list(bone_names)
    ix = {n: i for i, n in enumerate(names)}
    strtab, offs = bytearray(), []
    for n in names:
        offs.append(len(strtab))
        strtab += n.encode('latin-1') + b'\0'

    def prop(name, typ, value):
        return struct.pack('<HHI', ix[name], ix[typ], len(value) + 4) + value
    elems = b''
    for n in bone_names:
        b = n.encode('latin-1')
        elems += b'\0' + prop('name', 'StringAnsi', bytes([len(b) + 1]) + b + b'\0') + prop('nameAsCName', 'CName', struct.pack('<H', ix[n])) + b'\0\0'
    chunk0 = b'\0' + prop('bones', 'array:SSkeletonBone', struct.pack('<I', len(bone_names)) + elems) \
        + prop('parentIndices', 'array:Int16', struct.pack('<I', 2) + struct.pack('<hh', -1, 0)) + b'\0\0' + b'\x07\x07'
    chunk1 = b'\0' + b'\0\0' + b'OTHER-EXPORT'
    so = 160
    no = so + len(strtab)
    eo = no + 8 * len(names)
    d0 = eo + 24 * 2
    d1 = d0 + len(chunk0)
    nametab = b''.join(struct.pack('<II', o, zlib.crc32(n.encode('latin-1') + b'\0')) for o, n in zip(offs, names))
    exports = struct.pack('<HHIIIII', ix['CSkeleton'], 0, 0, len(chunk0), d0, 0, zlib.crc32(chunk0)) \
        + struct.pack('<HHIIIII', ix['CDyngResource'], 0, 0, len(chunk1), d1, 0, zlib.crc32(chunk1))
    tables = [(so, len(strtab), zlib.crc32(bytes(strtab))), (no, len(names), zlib.crc32(nametab)), (0, 0, 0), (0, 0, 0),
              (eo, 2, zlib.crc32(exports))] + [(0, 0, 0)] * 5
    header = bytearray(b'CR2W' + struct.pack('<I', 163) + bytes(152))
    total = d1 + len(chunk1) + len(tail)
    struct.pack_into('<II', header, 24, total, total)
    for t, row in enumerate(tables):
        struct.pack_into('<III', header, 40 + t * 12, *row)
    return bytes(header) + bytes(strtab) + nametab + exports + chunk0 + chunk1 + tail, ix


class TheWitcher3Tools(unittest.TestCase):
    """v5 bundle, v7 metadata.store, WolvenKit skeleton-name repair, item template / dyng / w3fac generators, staging,
    the face solver, the look-at roll check and the PowerShell tools on synthetic data. The Blender scripts need
    Blender 5.0 with Witcher3-Blender-Tools and the game's extracts."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding witcher 3 ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def _bundle_files(self):
        import hashlib
        noise = b''.join(hashlib.sha256(struct.pack('<I', i)).digest() for i in range(200))   # does not compress
        return [('Characters\\Models\\Karin\\Karin_Body.w2mesh', bytes(range(256)) * 64),
                ('characters\\models\\karin\\karin_body.w2mesh.1.buffer', noise),
                ('items\\bodyparts\\geralt_items\\coif\\c_01_mg__witcher.w2ent', b'tiny')]

    def test_w3_bundle_v5_write_read_extract(self):
        import hashlib
        B = w3('w3bundle')
        files = self._bundle_files()
        out = self.root / 'blob 0.bundle'
        total = B.write_bundle(str(out), files, compression=1)
        blob = out.read_bytes()
        self.assertEqual((blob[:8], total, len(blob)), (b'POTATO70', len(blob), len(blob)))
        self.assertEqual(struct.unpack_from('<QIHI', blob, 8), (len(blob), 304 * 3, 5, 304 * 3 + 0x20))
        version, _hdr, items = B.read_toc(str(out))
        self.assertEqual(version, 5)
        raw = {n.lower(): d for n, d in files}
        self.assertEqual([i.name for i in items], sorted(raw))                  # lower-case, sorted
        for it in items:
            data = raw[it.name]
            self.assertEqual(it.offset % 4096, 0)
            self.assertEqual((it.size, it.crc, it.hash), (len(data), zlib.crc32(data), hashlib.md5(data).digest()))
            self.assertEqual(it.comp, 1 if it.name.endswith('.w2mesh') else 0)   # zlib only when it is smaller
            self.assertEqual(B.read_item(str(out), it), data)
        compressed = [i for i in items if i.comp][0]
        self.assertLess(compressed.zsize, compressed.size)
        # legacy v3 TOC (320-byte entries) reads back the same
        v3 = self.root / 'v3.bundle'
        B.write_bundle(str(v3), files, compression=1, version=3)
        version3, _h, items3 = B.read_toc(str(v3))
        self.assertEqual(version3, 3)
        self.assertEqual([(i.name, B.read_item(str(v3), i)) for i in items3], [(i.name, raw[i.name]) for i in items])
        # command line: pack a tree, list -v (9 tab-separated columns, name last), extract by pattern
        tree = self.root / 'tree'
        for name, data in files:
            p = tree.joinpath(*name.split('\\'))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        packed = self.root / 'packed.bundle'
        self.assertIn('packed 3 files', w3_run('w3bundle', 'pack', tree, packed, '--compression', '1').stdout)
        rows = [l.split('\t') for l in w3_run('w3bundle', 'list', '-v', packed).stdout.splitlines()]
        self.assertEqual([len(r) for r in rows], [9] * 3)
        self.assertEqual([r[8] for r in rows], sorted(raw))
        dest = self.root / 'x'
        w3_run('w3bundle', 'extract', packed, '-p', 'characters\\models\\*', '-o', dest)
        got = sorted(p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file())
        self.assertEqual(got, ['characters/models/karin/karin_body.w2mesh', 'characters/models/karin/karin_body.w2mesh.1.buffer'])
        self.assertEqual((dest / 'characters/models/karin/karin_body.w2mesh.1.buffer').read_bytes(), files[1][1])

    def test_w3_metadata_store_v7_tables(self):
        B, W, M = w3('w3bundle'), w3('w3metadata_write'), w3('w3metadata')
        self.assertEqual((W.fnv1a64(b''), W.fnv1a64(b'a')), (0xcbf29ce484222325, 0xaf63dc4c8601ec8c))
        for v in (0, 1, 63, 64, 8191, 8192, 10 ** 7, -5, -100000):
            self.assertEqual(M.R(W.vlq(v)).vlq(), v)
        content = self.root / 'content'
        content.mkdir()
        a, b = content / 'a.bundle', content / 'b.bundle'
        B.write_bundle(str(a), [('a\\x.w2mesh', b'mesh' * 50), ('a\\x.w2mesh.1.buffer', b'b1' * 40),
                                ('a\\x.w2mesh.2.buffer', b'b2' * 40), ('b\\c\\y.xbm', b'old texture')], compression=1)
        B.write_bundle(str(b), [('b\\c\\y.xbm', b'new texture!' * 30), ('z.txt', b'z')], compression=1)
        out = w3_run('w3metadata_write', content).stdout
        self.assertIn("bundles=['a.bundle', 'b.bundle']", out)
        st = M.read_store(str(content / 'metadata.store'), verbose=False)
        self.assertEqual(st['version'], 7)
        name = lambda off: M.strtab_at(st, off)
        n_fi, fi = st['file_infos']
        infos = [struct.unpack_from('<8I', fi, i * 32) for i in range(n_fi)]
        self.assertEqual(infos[0], (0,) * 8)                                    # null record
        by_name = {name(r[0]): (k, r) for k, r in enumerate(infos) if k}
        self.assertEqual(sorted(by_name), ['a\\x.w2mesh', 'a\\x.w2mesh.1.buffer', 'a\\x.w2mesh.2.buffer', 'b\\c\\y.xbm', 'z.txt'])
        n_fe, fe = st['file_entries']
        entries = [struct.unpack_from('<QIIII', fe, i * 24) for i in range(n_fe)]
        n_bi, bi = st['bundle_infos']
        self.assertEqual((n_fe, n_bi), (1 + 6, 1 + 2))
        # y.xbm is in both bundles: its first entry is the later bundle's, chained to the earlier one
        fid, info = by_name['b\\c\\y.xbm']
        first = entries[info[4]]
        self.assertEqual((first[3], first[4]), (fid, 2))
        self.assertEqual((entries[first[2]][3], entries[first[2]][4]), (fid, 1))
        self.assertEqual(info[3], len(b'new texture!' * 30))
        # buffers: x.w2mesh owns .1 and .2 in order; buffers have no FileInit / hash rows
        fid_x, info_x = by_name['a\\x.w2mesh']
        self.assertEqual(info_x[6], 2)
        self.assertEqual(st['buffers'][info_x[5]:info_x[5] + 2], [by_name['a\\x.w2mesh.1.buffer'][0], by_name['a\\x.w2mesh.2.buffer'][0]])
        n_fin, fin = st['file_inits']
        inits = [struct.unpack_from('<iii', fin, i * 12) for i in range(n_fin)]
        n_dir, dirs = st['dir_inits']
        dir_rows = [struct.unpack_from('<iI', dirs, i * 8) for i in range(n_dir)]
        def full_path(fid_, dir_id, off):
            parts = [name(off)]
            while dir_id:
                n_off, dir_id = dir_rows[dir_id]
                parts.insert(0, name(n_off))
            return '\\'.join(parts)
        self.assertEqual(sorted(full_path(*r) for r in inits), ['a\\x.w2mesh', 'b\\c\\y.xbm', 'z.txt'])
        n_h, hashes = st['hashes']
        rows = [struct.unpack_from('<QQ', hashes, i * 16) for i in range(n_h)]
        self.assertEqual(rows, sorted(rows))
        self.assertEqual({h: f for h, f in rows}, {W.fnv1a64(n.encode()): by_name[n][0] for n in ('a\\x.w2mesh', 'b\\c\\y.xbm', 'z.txt')})
        self.assertEqual(st['tail'], b'')
        self.assertIn('version 7', w3_run('w3metadata', content / 'metadata.store').stdout)

    def test_w3_cr2w_skeleton_name_fix(self):
        F = w3('fix_cr2w_skeleton_names')
        long_name = 'Hair_tail_L_' + 'x' * 60                                  # > 63 chars: two-byte VLQ length
        bones = ['pelvis', 'Skirt_root', long_name]
        data, ix = w3_cr2w(bones)
        src, dst = self.root / 'karin body.w3dyng', self.root / 'fixed.w3dyng'
        src.write_bytes(data)
        out = w3_run('fix_cr2w_skeleton_names', src, dst).stdout
        self.assertIn('fixed 3 bone names', out)
        d = dst.read_bytes()
        tables = [struct.unpack_from('<III', d, 40 + t * 12) for t in range(10)]
        (so, sn, sc), (no, nc, nn) = tables[0], tables[1]
        self.assertEqual((sc, nn), (zlib.crc32(d[so:so + sn]), zlib.crc32(d[no:no + nc * 8])))
        off, h = struct.unpack_from('<II', d, no + ix['StringAnsi'] * 8)
        self.assertEqual(d[so + off:d.index(b'\0', so + off)], b'String')       # type renamed in place
        self.assertEqual(h, F.fnv1a32(b'String\0'))
        eo, ec, ecrc = tables[4]
        self.assertEqual(ecrc, zlib.crc32(d[eo:eo + ec * 24]))
        ex = [struct.unpack_from('<HHIIIII', d, eo + i * 24) for i in range(ec)]
        chunk = d[ex[0][4]:ex[0][4] + ex[0][3]]
        self.assertEqual(ex[0][6], zlib.crc32(chunk))
        props, end = w3_props(chunk, 1)
        self.assertEqual(chunk[end:], b'\x07\x07')
        bones_val = props[0][2]
        p, got = 4, []
        for _ in range(struct.unpack_from('<I', bones_val, 0)[0]):
            sprops, p = w3_props(bones_val, p + 1)
            (ni, ti, val), (ni2, _t2, cn) = sprops
            self.assertEqual((ni, ti, ni2), (ix['name'], ix['StringAnsi'], ix['nameAsCName']))   # the String slot
            text, used = w3_vlq_str(val)
            self.assertEqual(used, len(val))
            got.append((text, struct.unpack('<H', cn)[0]))
        self.assertEqual(got, [(n, ix[n]) for n in bones])
        self.assertEqual(props[1][2], struct.pack('<I', 2) + struct.pack('<hh', -1, 0))     # other properties untouched
        # the following export moved by the saved bytes; its data and the trailing buffer are unchanged
        shrink = len(data) - len(d)
        self.assertEqual(shrink, 2)          # <len+1> chars 00 -> <VLQ len> chars: 1 byte per short name, 0 for the 72-char one
        old_ex1 = struct.unpack_from('<HHIIIII', data, 160 + len(b''.join(n.encode() + b'\0' for n in ix)) + 8 * len(ix) + 24)
        self.assertEqual(ex[1][4], old_ex1[4] - shrink)
        self.assertEqual(d[ex[1][4]:ex[1][4] + ex[1][3]], data[old_ex1[4]:old_ex1[4] + old_ex1[3]])
        self.assertTrue(d.endswith(b'BUFFERDATA'))
        self.assertEqual(struct.unpack_from('<II', d, 24), (len(d), len(d)))
        h = bytearray(d[:160])
        struct.pack_into('<I', h, 32, 0xDEADBEEF)
        self.assertEqual(struct.unpack_from('<I', d, 32)[0], zlib.crc32(bytes(h)))
        # a file without a CSkeleton export is refused
        plain = bytearray(data)
        struct.pack_into('<H', plain, 160 + len(b''.join(n.encode() + b'\0' for n in ix)) + 8 * len(ix), ix['CDyngResource'])
        (self.root / 'plain').write_bytes(bytes(plain))
        self.assertIn('no CSkeleton chunk', w3_run('fix_cr2w_skeleton_names', self.root / 'plain', ok=False).stderr)

    def _coif_json(self):
        chunks = {
            'CItemEntity #1': {'_type': 'CItemEntity', '_vars': {'Components': {'_elements': [
                w3_ref('CAnimDangleComponent #2'), w3_ref('CMeshComponent #5'), w3_ref('CFurComponent #6'), w3_ref('CFurComponent #8')]}}},
            'CAnimDangleComponent #2': {'_type': 'CAnimDangleComponent', '_vars': {'AttachmentsReference': {'_elements': [
                w3_ref('CMeshSkinningAttachment #4'), w3_ref('CMeshSkinningAttachment #7'), w3_ref('CMeshSkinningAttachment #9')]}}},
            'CAnimDangleConstraint_Dyng #3': {'_type': 'CAnimDangleConstraint_Dyng', '_vars': {
                'wind': {'_type': 'Float', '_value': 3.0}, 'dyng': w3_depot('characters\\models\\geralt\\coif\\model\\c_02_mg__half_tail.w3dyng'),
                'useOffsets': {'_type': 'Bool', '_value': True}}},
            'CMeshSkinningAttachment #4': {'_type': 'CMeshSkinningAttachment', '_vars': {'child': w3_ref('CMeshComponent #5')}},
            'CMeshComponent #5': {'_type': 'CMeshComponent', '_vars': {'name': {'_type': 'String', '_value': 'c_02_mg__hair_tie'},
                                                                       'mesh': w3_depot('characters\\models\\geralt\\coif\\model\\c_02_mg__hair_tie.w2mesh'),
                                                                       'boundingBox': w3_bbox()}},
            'CFurComponent #6': {'_type': 'CFurComponent', '_vars': {'mesh': w3_depot('fur_hair.w2mesh')}},
            'CMeshSkinningAttachment #7': {'_type': 'CMeshSkinningAttachment', '_vars': {'child': w3_ref('CFurComponent #6')}},
            'CFurComponent #8': {'_type': 'CFurComponent', '_vars': {'fur': w3_depot('halftail_gap.fur')}},   # no mesh
            'CMeshSkinningAttachment #9': {'_type': 'CMeshSkinningAttachment', '_vars': {'child': w3_ref('CFurComponent #8')}},
        }
        imports = [{'_className': 'CDyngResource', '_depotPath': 'c_02_mg__half_tail.w3dyng', '_flags': 0},
                   {'_className': 'CMesh', '_depotPath': 'c_02_mg__hair_tie.w2mesh', '_flags': 0},
                   {'_className': 'CFurMeshResource', '_depotPath': 'halftail_gap.fur', '_flags': 0}]
        nested = json.loads(json.dumps({'_chunks': chunks, '_imports': imports}))
        outer = json.loads(json.dumps(chunks))
        outer['CEntityTemplate #0'] = {'_type': 'CEntityTemplate', '_vars': {'flatCompiledData': nested}}
        return {'_chunks': outer, '_imports': json.loads(json.dumps(imports))}

    def test_w3_item_templates(self):
        src = self.root / 'c_01_mg__witcher.w2ent.json'
        src.write_text(json.dumps(self._coif_json()), encoding='utf-8')
        dyng, mesh, stub = 'characters\\models\\karin\\karin_body.w3dyng', 'characters\\models\\karin\\karin_body.w2mesh', 'characters\\models\\karin\\karin_stub.w2mesh'
        dst = self.root / 'coif.json'
        w3_run('make_dangle_item_template', src, dst, dyng, mesh, stub, '--fur', 'drop', '--wind', '0', '--gravity', '0',
               '--bbox', '-0.8', '-0.8', '-0.05', '0.8', '0.5', '2.2')
        d = json.loads(dst.read_text(encoding='utf-8'))
        for level in (d, d['_chunks']['CEntityTemplate #0']['_vars']['flatCompiledData']):
            ch = level['_chunks']
            self.assertFalse([k for k in ch if 'CFurComponent' in k or k in ('CMeshSkinningAttachment #7', 'CMeshSkinningAttachment #9')])
            self.assertIn('CMeshSkinningAttachment #4', ch)
            con = ch['CAnimDangleConstraint_Dyng #3']['_vars']
            self.assertEqual(list(con), ['dyng', 'gravity', 'useOffsets', 'wind'])       # class property order
            self.assertEqual((con['dyng']['_vars']['_depotPath']['_value'], con['wind']['_value'], con['gravity']),
                             (dyng, 0.0, {'_type': 'Float', '_value': 0.0}))
            mc = ch['CMeshComponent #5']['_vars']
            self.assertEqual(mc['mesh']['_vars']['_depotPath']['_value'], mesh)
            self.assertEqual([mc['boundingBox']['_vars']['Max']['_vars'][a]['_value'] for a in 'XYZ'], [0.8, 0.5, 2.2])
            refs = lambda arr: [e['_vars']['_reference']['_value'] for e in arr['_elements']]
            self.assertEqual(refs(ch['CItemEntity #1']['_vars']['Components']), ['CAnimDangleComponent #2', 'CMeshComponent #5'])
            self.assertEqual(refs(ch['CAnimDangleComponent #2']['_vars']['AttachmentsReference']), ['CMeshSkinningAttachment #4'])
            self.assertEqual([(i['_className'], i['_depotPath']) for i in level['_imports']], [('CDyngResource', dyng), ('CMesh', mesh)])
        # --fur stub keeps the fur components and makes the ones with a mesh render the stub; dampening only when given
        stubbed = self.root / 'stub.json'
        w3_run('make_dangle_item_template', src, stubbed, dyng, mesh, stub, '--fur', 'stub', '--dampening', '0.95')
        s = json.loads(stubbed.read_text(encoding='utf-8'))
        self.assertEqual(s['_chunks']['CFurComponent #6']['_vars']['mesh']['_vars']['_depotPath']['_value'], stub)
        self.assertNotIn('mesh', s['_chunks']['CFurComponent #8']['_vars'])
        self.assertEqual(list(s['_chunks']['CAnimDangleConstraint_Dyng #3']['_vars']), ['dyng', 'dampening', 'useOffsets', 'wind'])
        self.assertEqual(s['_chunks']['CAnimDangleConstraint_Dyng #3']['_vars']['wind']['_value'], 3.0)
        self.assertEqual([i['_className'] for i in s['_imports']], ['CDyngResource', 'CFurMeshResource', 'CMesh', 'CMesh'])
        # empty item: only the template and the item entity stay, without components or imports
        empty = self.root / 'empty.json'
        self.assertIn('dropped chunks', w3_run('make_empty_item_template', src, empty).stdout)
        e = json.loads(empty.read_text(encoding='utf-8'))
        self.assertEqual(sorted(e['_chunks']), ['CEntityTemplate #0', 'CItemEntity #1'])
        self.assertEqual((e['_chunks']['CItemEntity #1']['_vars']['Components']['_elements'], e['_imports']), ([], []))
        nested = e['_chunks']['CEntityTemplate #0']['_vars']['flatCompiledData']
        self.assertEqual(list(nested['_chunks']), ['CItemEntity #1'])
        # single-mesh item (no-physics layout): negative bounding box values are positional arguments
        one = self.root / 'mesh_item.json'
        w3_run('make_mesh_item_template', src, one, mesh, 'karin_body', '-0.75', '-0.8', '-0.02', '0.75', '0.4', '2.2')
        o = json.loads(one.read_text(encoding='utf-8'))['_chunks']['CMeshComponent #5']['_vars']
        self.assertEqual(o['mesh']['_vars']['_depotPath']['_value'], mesh)
        self.assertEqual([o['boundingBox']['_vars']['Min']['_vars'][a]['_value'] for a in 'XYZ'], [-0.75, -0.8, -0.02])

    def test_w3_head_item_template(self):
        chunks = {
            'CItemEntity #1': {'_type': 'CItemEntity', '_vars': {'Components': {'_elements': [
                w3_ref('CMimicComponent #2'), w3_ref('CMeshComponent #4'), w3_ref('CMeshComponent #6'),
                w3_ref('CNormalBlendComponent #8'), w3_ref('CWetnessComponent #10')]}}},
            'CMimicComponent #2': {'_type': 'CMimicComponent', '_vars': {'mimicFace': w3_depot('characters\\models\\geralt\\head\\model\\h_01_mg__geralt.w3fac'),
                                                                         'AttachmentsReference': {'_elements': [w3_ref('CMeshSkinningAttachment #3'), w3_ref('CHardAttachment #9')]}}},
            'CMeshSkinningAttachment #3': {'_type': 'CMeshSkinningAttachment', '_vars': {'child': w3_ref('CMeshComponent #4')}},
            'CMeshComponent #4': {'_type': 'CMeshComponent', '_vars': {'mesh': w3_depot('characters\\models\\geralt\\head\\model\\h_01_mg__geralt.w2mesh'), 'boundingBox': w3_bbox()}},
            'CMeshComponent #6': {'_type': 'CMeshComponent', '_vars': {'mesh': w3_depot('characters\\models\\geralt\\head\\model\\eyes.w2mesh')}},
            'CNormalBlendComponent #8': {'_type': 'CNormalBlendComponent', '_vars': {}},
            'CHardAttachment #9': {'_type': 'CHardAttachment', '_vars': {'child': w3_ref('CNormalBlendComponent #8')}},
            'CWetnessComponent #10': {'_type': 'CWetnessComponent', '_vars': {}},
            'CNormalBlendAttachment #11': {'_type': 'CNormalBlendAttachment', '_vars': {}},
            'CMaterialInstance #12': {'_type': 'CMaterialInstance', '_vars': {}},
        }
        src = self.root / 'h_01_mg__geralt.w2ent.json'
        src.write_text(json.dumps({'_chunks': chunks, '_imports': [{'_className': 'CMimicFace', '_depotPath': 'x', '_flags': 0}]}), encoding='utf-8')
        fac, mesh, stub = 'characters\\models\\karin\\karin_face.w3fac', 'characters\\models\\karin\\karin_face.w2mesh', 'characters\\models\\karin\\karin_stub.w2mesh'
        dst = self.root / 'head.json'
        w3_run('make_head_item_template', src, dst, fac, mesh, stub)
        d = json.loads(dst.read_text(encoding='utf-8'))
        ch = d['_chunks']
        self.assertEqual(sorted(ch), ['CItemEntity #1', 'CMeshComponent #4', 'CMeshComponent #6', 'CMeshSkinningAttachment #3',
                                      'CMimicComponent #2', 'CWetnessComponent #10'])
        self.assertEqual(ch['CMimicComponent #2']['_vars']['mimicFace']['_vars']['_depotPath']['_value'], fac)
        self.assertEqual(ch['CMeshComponent #4']['_vars']['mesh']['_vars']['_depotPath']['_value'], mesh)
        self.assertEqual(ch['CMeshComponent #4']['_vars']['boundingBox']['_vars']['Max']['_vars']['Z']['_value'], 2.25)
        self.assertEqual(ch['CMeshComponent #6']['_vars']['mesh']['_vars']['_depotPath']['_value'], stub)   # eyes -> stub
        refs = lambda arr: [e['_vars']['_reference']['_value'] for e in arr['_elements']]
        self.assertEqual(refs(ch['CItemEntity #1']['_vars']['Components']),
                         ['CMimicComponent #2', 'CMeshComponent #4', 'CMeshComponent #6', 'CWetnessComponent #10'])
        self.assertEqual(refs(ch['CMimicComponent #2']['_vars']['AttachmentsReference']), ['CMeshSkinningAttachment #3'])
        self.assertEqual([(i['_className'], i['_depotPath']) for i in d['_imports']], [('CMimicFace', fac), ('CMesh', mesh), ('CMesh', stub)])

    def test_w3_dyng_and_w3fac_json(self):
        f = lambda v=0.0: {'_type': 'Float', '_value': v}
        vec4 = lambda: {'_vars': {k: f() for k in 'XYZW'}}
        mat = lambda: {'_type': 'Matrix', '_vars': {ax: {'_vars': {k: f() for k in 'XYZW'}} for ax in 'XYZW'}}
        arr = lambda proto: {'_elements': [proto]}
        res = {k: arr({'_type': 'CName', '_value': ''}) for k in ('nodeNames', 'nodeParents', 'collisionParents')}
        res.update({k: arr(f()) for k in ('nodeMasses', 'nodeStifnesses', 'nodeDistances', 'linkLengths', 'collisionRadiuses', 'collisionHeights')})
        res.update({k: arr({'_type': 'Int32', '_value': 0}) for k in ('linkTypes', 'linkAs', 'linkBs', 'triangleAs', 'triangleBs', 'triangleCs')})
        res.update({k: arr(mat()) for k in ('nodeTransforms', 'collisionTransforms')})
        sk = {'bones': arr({'_type': 'SSkeletonBone', '_vars': {'nameAsCName': {'_type': 'CName', '_value': 'old'}}}),
              'parentIndices': arr({'_type': 'Int16', '_value': -1}),
              'rigdata': arr({'_type': 'EngineQsTransform', '_vars': {'Position': vec4(), 'Rotation': vec4(), 'Scale': vec4()}})}
        template = self.root / 'c_02_mg__half_tail.w3dyng.json'
        template.write_text(json.dumps({'_chunks': {'CDyngResource #0': {'_type': 'CDyngResource', '_vars': res},
                                                    'CSkeleton #1': {'_type': 'CSkeleton', '_vars': sk}}}), encoding='utf-8')
        nodes = [{'name': 'pelvis', 'parent': 'Root', 'parent_index': -1, 'mass': 1.0, 'stiffness': 0.0, 'distance': 0.0,
                  'local': [[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 1.0]], 'pos': [0, 0, 1.0], 'rot': [0, 0, 0, 1]},
                 {'name': 'Tail', 'parent': 'pelvis', 'parent_index': 0, 'mass': 1.0, 'stiffness': 2.0, 'distance': 0.035,
                  'local': [[0, 1, 0], [-1, 0, 0], [0, 0, 1], [0, -0.1, 0]], 'pos': [0, -0.1, 0], 'rot': [0, 0, 0.7071, 0.7071]},
                 {'name': 'Tail_001', 'parent': 'pelvis', 'parent_index': 0, 'mass': 0.6, 'stiffness': 2.0, 'distance': 0.075,
                  'local': [[0, 1, 0], [-1, 0, 0], [0, 0, 1], [0, -0.2, 0]], 'pos': [0, -0.2, 0], 'rot': [0, 0, 0.7071, 0.7071]}]
        spec = {'nodes': nodes, 'links': [{'type': 0, 'length': 0.1, 'a': 1, 'b': 2}, {'type': 1, 'length': 0.05, 'a': 0, 'b': 2}],
                'triangles': [[1, 2, -1]]}
        (self.root / 'spec.json').write_text(json.dumps(spec), encoding='utf-8')
        out = self.root / 'karin_body.w3dyng.json'
        self.assertIn('nodes=3 links=2 triangles=1', w3_run('make_dyng', self.root / 'spec.json', template, out).stdout)
        d = json.loads(out.read_text(encoding='utf-8'))
        r, s = d['_chunks']['CDyngResource #0']['_vars'], d['_chunks']['CSkeleton #1']['_vars']
        vals = lambda k: [e['_value'] for e in r[k]['_elements']]
        self.assertEqual((vals('nodeNames'), vals('nodeParents'), vals('nodeDistances')), (['pelvis', 'Tail', 'Tail_001'], ['Root', 'pelvis', 'pelvis'], [0.0, 0.035, 0.075]))
        self.assertEqual((vals('linkTypes'), vals('linkAs'), vals('linkBs'), vals('triangleCs')), ([0, 1], [1, 0], [2, 2], [-1]))
        self.assertEqual((vals('collisionRadiuses'), vals('collisionHeights'), vals('collisionParents')), ([0.0] * 3, [0.006] * 3, vals('nodeNames')))
        m = r['nodeTransforms']['_elements'][1]['_vars']
        self.assertEqual([[m[ax]['_vars'][k]['_value'] for k in 'XYZW'] for ax in 'XYZW'], [[0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 1, 0], [0, -0.1, 0, 1]])
        for bone, n in zip(s['bones']['_elements'], nodes):
            self.assertEqual(list(bone['_vars']), ['name', 'nameAsCName'])            # the String name WolvenKit drops
            self.assertEqual((bone['_vars']['name'], bone['_vars']['nameAsCName']['_value']), ({'_type': 'String', '_value': n['name']}, n['name']))
        self.assertEqual([e['_value'] for e in s['parentIndices']['_elements']], [-1, 0, 0])
        rig = s['rigdata']['_elements'][2]['_vars']
        self.assertEqual([rig['Position']['_vars'][k]['_value'] for k in 'XYZW'], [0, -0.2, 0, 1.0])
        self.assertEqual([rig['Scale']['_vars'][k]['_value'] for k in 'XYZW'], [1.0] * 4)
        # w3fac: 6 anchors kept, a placer (child of head) + bone pair per face bone, mapping = the bones, translation-only
        # poses scaled by POSE_GAIN (jaw_open_a x1.3), all-zero transforms written empty, every track gets its String name
        anchors = ['torso3', 'l_shoulder', 'r_shoulder', 'neck', 'head', 'hroll']
        bone = lambda n: {'_type': 'SSkeletonBone', '_vars': {'nameAsCName': {'_type': 'CName', '_value': n}}}
        rigq = lambda: {'_type': 'EngineQsTransform', '_vars': {'Position': vec4(), 'Rotation': vec4(), 'Scale': vec4()}}
        fac = {'_chunks': {
            'CMimicFace #0': {'_type': 'CMimicFace', '_vars': {'mapping': arr({'_type': 'Int32', '_value': 0}),
                                                              'mimicPoses': {'_elements': [{'_elements': []}, {'_elements': []}]}}},
            'CSkeleton #1': {'_type': 'CSkeleton', '_vars': {'bones': {'_elements': [bone(n) for n in anchors + ['old_face_bone']]},
                                                            'parentIndices': {'_elements': [{'_type': 'Int16', '_value': i - 1} for i in range(7)]},
                                                            'rigdata': {'_elements': [rigq() for _ in range(7)]}}},
            'CSkeleton #2': {'_type': 'CSkeleton', '_vars': {'bones': {'_elements': [bone('root')]},
                                                            'tracks': {'_elements': [bone('jaw_open_a'), bone('brow_left_up')]}}}}}
        ftemplate = self.root / 'h_01_mg__geralt.w3fac.json'
        ftemplate.write_text(json.dumps(fac), encoding='utf-8')
        fspec = {'anchors': anchors, 'bones': [{'name': 'kf_00', 'local': [0.01, 0.02, 0.03]}, {'name': 'kf_01', 'local': [0.04, 0.05, 0.06]}],
                 'poses': [[[0.001, 0, 0], [0, 0, 0]], [[0, 0.002, 0], [0, 0, 0.003]]], 'pose_names': ['jaw_open_a', 'brow_left_up']}
        (self.root / 'face.json').write_text(json.dumps(fspec), encoding='utf-8')
        fout = self.root / 'karin_face.w3fac.json'
        self.assertIn('bones=10 mapped=2 poses=2 nonzero=3', w3_run('make_w3fac', self.root / 'face.json', ftemplate, fout).stdout)
        g = json.loads(fout.read_text(encoding='utf-8'))['_chunks']
        sk1 = g['CSkeleton #1']['_vars']
        self.assertEqual([b['_vars']['nameAsCName']['_value'] for b in sk1['bones']['_elements']],
                         anchors + ['placer_kf_00', 'kf_00', 'placer_kf_01', 'kf_01'])
        self.assertEqual([p['_value'] for p in sk1['parentIndices']['_elements']][6:], [4, 6, 4, 8])
        self.assertEqual([sk1['rigdata']['_elements'][8]['_vars']['Position']['_vars'][k]['_value'] for k in 'XYZW'], [0.04, 0.05, 0.06, 1.0])
        self.assertEqual([m['_value'] for m in g['CMimicFace #0']['_vars']['mapping']['_elements']], [7, 9])
        poses = g['CMimicFace #0']['_vars']['mimicPoses']['_elements']
        self.assertAlmostEqual(poses[0]['_elements'][0]['_vars']['X']['_value'], 0.0013)
        self.assertEqual(poses[0]['_elements'][1], {'_type': 'EngineQsTransform', '_vars': {}})
        self.assertEqual([poses[1]['_elements'][1]['_vars'][k]['_value'] for k in 'XYZ'], [0.0, 0.0, 0.003])
        for t in g['CSkeleton #2']['_vars']['tracks']['_elements']:
            self.assertEqual(t['_vars']['name']['_type'], 'String')
        bad = dict(fspec, anchors=['head'] + anchors[1:])
        (self.root / 'bad.json').write_text(json.dumps(bad), encoding='utf-8')
        self.assertIn('template anchor order', w3_run('make_w3fac', self.root / 'bad.json', ftemplate, fout, ok=False).stderr)

    def test_w3_build_mod_stage_and_pack(self):
        B = w3('w3bundle')
        rows = ['items\\bodyparts\\geralt_items\\trunk\\bare\\t_01_mg__body.w2ent',
                'Items\\BodyParts\\Geralt_Items\\Heads\\h_01_mg__geralt.w2ent',
                'items\\bodyparts\\geralt_items\\coif\\c_01_mg__witcher.w2ent',
                'items\\bodyparts\\geralt_items\\scabbards\\s_01_mg__sword.w2ent',
                'dlc\\ep1\\data\\items\\bodyparts\\geralt_items\\gloves\\g_02_mg__ofir.w2ent',
                'items\\bodyparts\\geralt_items\\trunk\\bare\\t_01_mg__body.w2ent',    # in a later bundle too
                'items\\bodyparts\\ciri_items\\heads\\h_01_wa__ciri.w2ent',
                'characters\\models\\geralt\\body\\model\\t_01_mg__body.w2mesh']
        listing = self.root / 'all bundles.tsv'
        listing.write_text(''.join(f'blob{i}.bundle\tv5\t1\t10\t8\t4096\t00000000\t{"0" * 32}\t{n}\n' for i, n in enumerate(rows)), encoding='utf-8')
        tpl = {}
        for k in ('empty', 'head', 'coif'):
            tpl[k] = self.root / f'{k}.w2ent'
            tpl[k].write_bytes(f'CR2W {k}'.encode())
        extra = self.root / 'depot'
        (extra / 'characters' / 'models' / 'karin').mkdir(parents=True)
        (extra / 'characters' / 'models' / 'karin' / 'karin_body.w2mesh').write_bytes(b'karin mesh')
        stage = self.root / 'stage'
        out = w3_run('build_mod', 'stage', stage, '--empty', tpl['empty'], '--head', tpl['head'], '--coif', tpl['coif'],
                     '--extra', extra, '--listing', listing).stdout
        self.assertIn("{'gloves': 1, 'coif': 1, 'heads': 1, 'trunk': 1, 'extra': 1}", out)   # sorted paths (dlc\ first)
        files = {p.relative_to(stage).as_posix(): p.read_bytes() for p in stage.rglob('*') if p.is_file()}
        self.assertEqual(files, {'items/bodyparts/geralt_items/trunk/bare/t_01_mg__body.w2ent': b'CR2W empty',
                                 'items/bodyparts/geralt_items/heads/h_01_mg__geralt.w2ent': b'CR2W head',
                                 'items/bodyparts/geralt_items/coif/c_01_mg__witcher.w2ent': b'CR2W coif',
                                 'dlc/ep1/data/items/bodyparts/geralt_items/gloves/g_02_mg__ofir.w2ent': b'CR2W empty',
                                 'characters/models/karin/karin_body.w2mesh': b'karin mesh'})
        mod = self.root / 'mods' / 'modKarin'
        self.assertIn('packed 5 files', w3_run('build_mod', 'pack', stage, mod).stdout)
        _v, _h, items = B.read_toc(str(mod / 'content' / 'blob0.bundle'))
        self.assertEqual([i.name for i in items], sorted(n.replace('/', '\\') for n in files))
        w3_run('w3metadata_write', mod / 'content')
        self.assertTrue((mod / 'content' / 'metadata.store').is_file())
        # without --listing the default comes from W3_WORK; unset, the command names the variable
        self.assertIn('W3_WORK', w3_run('build_mod', 'stage', self.root / 's2', '--empty', tpl['empty'], ok=False).stderr)

    def test_w3_face_solver(self):
        K = w3('karin_face')
        import numpy as np
        P = np.array([(x * 0.005, y * 0.005, 0.0) for y in range(-10, 10) for x in range(-10, 10)])
        self.assertTrue(np.allclose(K.side_mask(np.array([[-0.012, 0, 0], [0, 0, 0], [0.012, 0, 0]]), 'R', 0.012), (0, 0.5, 1)))
        self.assertTrue(np.allclose(K.side_mask(np.array([[-0.012, 0, 0], [0.012, 0, 0]]), 'L', 0.012), (1, 0)))
        self.assertTrue(np.allclose(K.side_mask(P, None, 0.012), 1))
        A = np.abs(np.random.default_rng(5).normal(size=(12, 3))) + 0.1
        self.assertTrue(np.allclose(K.nnls(A, A @ np.array([0.5, 0.0, 1.2])), (0.5, 0.0, 1.2), atol=1e-8))
        jaw = np.where((P[:, 1] < -0.02)[:, None], (0.0, 0.0, -0.004), 0.0)
        brow = np.where((P[:, 1] > 0.025)[:, None], (0.0, 0.003, 0.0), 0.0)
        left = brow * K.side_mask(P, 'L', 0.012)[:, None]
        targets = [('jaw_open_a', jaw), ('brow_up', brow), ('brow_left_up', left), ('unmapped', np.zeros_like(P))]
        res = K.solve(P, targets, n_bones=12, k_near=4, rounds=3)
        W, a = res['weights'], res['activity']
        self.assertEqual((res['bones'].shape, W.shape, res['trans'].shape), ((12, 3), (len(P), 12), (4, 12, 3)))
        self.assertTrue(np.allclose(W.sum(1), a, atol=1e-6))                     # each row sums to the activity share
        self.assertLessEqual(int((W > 0).sum(1).max()), 4)
        self.assertTrue(((a >= 0) & (a <= 1)).all() and (a[np.abs(jaw).sum(1) > 0] == 1).all())
        errs = {n: e for n, e, _norm in res['errors']}
        self.assertEqual(errs['unmapped'], 0.0)
        self.assertLess(errs['jaw_open_a'], 0.2)                                # step fields: blurred only at the edges
        self.assertLess(max(errs.values()), 0.5)
        self.assertLess(res['history'][-1], res['history'][0])
        C1, lab1 = K.kmeans(P, np.ones(len(P)), 5)
        C2, lab2 = K.kmeans(P, np.ones(len(P)), 5)
        self.assertTrue(np.array_equal(C1, C2) and np.array_equal(lab1, lab2))   # seeded

    def test_w3_lookat_roll_check(self):
        if importlib.util.find_spec('numpy') is None:
            self.skipTest('needs numpy')
        import math
        x = (1 / math.sqrt(2), 0.0, -1 / math.sqrt(2))
        z = (1 / math.sqrt(2), 0.0, 1 / math.sqrt(2))                          # parent Z orthogonalised against X
        y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
        def spec(cols):
            child = [sum(cols[i][k] * (0.5, 0.0, -0.5)[k] for k in range(3)) for i in range(3)]   # R^T @ offset
            return {'nodes': [{'name': 'head', 'parent': 'Root', 'parent_index': -1, 'local': [[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 1.6]]},
                              {'name': 'Hair_side_L', 'parent': 'head', 'parent_index': 0, 'local': [list(c) for c in cols] + [[0, 0, 0]]},
                              {'name': 'Hair_side_L_001', 'parent': 'Hair_side_L', 'parent_index': 1, 'local': [[1, 0, 0], [0, 1, 0], [0, 0, 1], child]}],
                    'triangles': [[1, 2, -1]]}
        def err(cols):
            path = self.root / 'spec.json'
            path.write_text(json.dumps(spec(cols)), encoding='utf-8')
            out = w3_run('rule_check', path, sub='scripts/checks').stdout
            line = [l for l in out.splitlines() if 'Hair_side_L ' in l][0]
            return float(line.split('errZrule=')[1].split()[0])
        self.assertAlmostEqual(err((x, y, z)), 0.0, places=3)                   # built by the rule
        rolled = (x, z, tuple(-c for c in y))                                    # rolled 90 deg about X
        self.assertAlmostEqual(abs(err(rolled)), 90.0, places=3)

    def test_w3_machine_paths_and_tools_environment(self):
        from unittest import mock
        import shutil
        paths = w3('w3paths')
        clean = {k: v for k, v in os.environ.items() if not k.startswith('W3_')}
        with mock.patch.dict(os.environ, clean, clear=True):
            for call, var in ((paths.game, 'W3_GAME_DIR'), (paths.work, 'W3_WORK'), (paths.source_fbx, 'W3_SOURCE_FBX'),
                              (paths.wolvenkit_cli, 'W3_WORK')):
                with self.assertRaises(SystemExit) as stop:
                    call()
                self.assertIn(var, str(stop.exception))
            self.assertEqual(paths.addon_module(), 'bl_ext.user_default.witcher3_tools')
        work = self.root / 'work root'
        with mock.patch.dict(os.environ, dict(clean, W3_WORK=str(work), W3_GAME_DIR=str(self.root), W3_ADDON_MODULE='w3tools')):
            self.assertEqual(paths.work('uncook', 'x.w2rig'), os.path.join(str(work), 'uncook', 'x.w2rig'))
            self.assertTrue(paths.work_dir('uncook').endswith(os.sep))
            self.assertEqual(paths.wolvenkit_cli(), os.path.join(str(work), 'tools', 'wk7', 'WolvenKit.CLI.exe'))
            self.assertEqual((paths.game('bin'), paths.addon_module()), (os.path.join(str(self.root), 'bin'), 'w3tools'))
        pwsh = shutil.which('pwsh')
        if not pwsh or sys.platform != 'win32':
            self.skipTest('needs PowerShell 7 (pwsh) on Windows')
        tools = w3_kit() / 'tools'

        def ps(script, *args, extra=None, ok=True):
            process = subprocess.run([pwsh, '-NoProfile', '-NonInteractive', '-File', str(tools / script), *map(str, args)],
                                     capture_output=True, text=True, encoding='utf-8', errors='replace',
                                     env=dict(clean, **(extra or {})), timeout=120)
            if (process.returncode == 0) != ok:
                raise AssertionError(f'{script}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
            return process.stdout + process.stderr
        driver = self.root / 'parse.ps1'
        driver.write_text("param([string]$Dir)\n$r = [ordered]@{}\nforeach ($f in Get-ChildItem -LiteralPath $Dir -Filter *.ps1) {\n"
                          "  $e = $null; $t = $null\n  [void][System.Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$t, [ref]$e)\n"
                          "  $r[$f.Name] = $e.Count }\n$r | ConvertTo-Json -Compress\n", encoding='utf-8')
        parsed = subprocess.run([pwsh, '-NoProfile', '-NonInteractive', '-File', str(driver), str(tools)], capture_output=True, text=True, timeout=120)
        self.assertEqual(json.loads(parsed.stdout), {'pipeline.ps1': 0, 'prepare.ps1': 0, 'wk.ps1': 0})
        # each tool stops and names the missing variable before it touches the machine
        self.assertIn('W3_GAME_DIR', ps('prepare.ps1', ok=False))
        self.assertIn('W3_WORK', ps('prepare.ps1', '-GameDir', self.root / 'game', ok=False))
        self.assertIn('W3_WOLVENKIT_DIR', ps('prepare.ps1', '-GameDir', self.root / 'game', '-WorkRoot', work, ok=False))
        self.assertIn('W3_WORK', ps('pipeline.ps1', ok=False))
        self.assertIn('W3_BLENDER', ps('pipeline.ps1', '-WorkRoot', work, ok=False))
        self.assertIn('W3_GAME_DIR', ps('pipeline.ps1', '-WorkRoot', work, '-SkipBlender', '-Deploy', ok=False))
        self.assertIn('W3_WORK', ps('wk.ps1', '-Mode', 'cr2w2json', '-InputPath', 'x.w2ent', ok=False))
        # wk.ps1 runs the given CLI per input and fails when it reports ERROR
        good, bad = self.root / 'fake wk.cmd', self.root / 'bad wk.cmd'
        good.write_text('@echo off\r\necho converted %*\r\n', encoding='ascii')
        bad.write_text('@echo off\r\necho ERROR cannot read\r\n', encoding='ascii')
        self.assertIn('OK ' + str(self.root / 'a b.w2ent'), ps('wk.ps1', '-Mode', 'cr2w2json', '-InputPath', self.root / 'a b.w2ent', '-Exe', good))
        self.assertIn('WolvenKit conversion failed for 1 file', ps('wk.ps1', '-Mode', 'json2cr2w', '-InputPath', 'x.json', '-Exe', bad, ok=False))

    def test_w3_provenance_and_portability(self):
        import hashlib
        import re
        kit = w3_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/the-witcher-3/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/the-witcher-3/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        sources = ('Mods/巫师3重置版/Tools/scripts/', 'agent-session-scratchpad/', 'W3Work/scratch/')
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            if r['original_sha256'] is None:
                self.assertTrue(r['source'].startswith('new file written for the portable kit'), r['path'])
                self.assertTrue(r['modified_for_portability'])
            else:
                self.assertTrue(r['source'].startswith(sources), r['source'])
                self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/the-witcher-3/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths; one line-ending style per file; no sys.path entry is a written-in path
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertIn(data.count(b'\r\n'), (0, data.count(b'\n')), rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)


ACO_KIT = KITS / 'assassins-creed-odyssey'
# Odyssey kit scripts whose import (and --help) needs more than the standard library
ACO_DEPS = {'aco_phys_skel': ('numpy',), 'aco_pose_sim': ('numpy',), 'glb_rotate': ('numpy',), 'glb_info': ('numpy',),
            'build_mod': ('PIL', 'numpy'), 'build_atlas': ('PIL',), 'normal_curl': ('numpy', 'PIL')}


def aco_missing(script):
    return [m for m in ACO_DEPS.get(script, ()) if importlib.util.find_spec(m) is None]


def aco_kit():
    if not ACO_KIT.is_dir():
        raise unittest.SkipTest('assassins-creed-odyssey is not included in this single-game export')
    return ACO_KIT


class AssassinsCreedOdysseyTools(unittest.TestCase):
    """Provenance and portability of the Odyssey kit. Real work needs the game, AnvilToolkit 1.3.6 or Blender 5.0; the
    equivalence of the changed scripts with the project originals was checked by hand (VALIDATION.md)."""

    def test_aco_provenance_and_portability(self):
        import hashlib
        import re
        kit = aco_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/assassins-creed-odyssey/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/assassins-creed-odyssey/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith(('Mods/ACOd/scripts/', 'Mods/ACOd/tools/AcoHarness/')), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/assassins-creed-odyssey/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths; one line-ending style per file (migrated files keep the original's); no sys.path entry is a
        # written-in path; the private remote-screenshot helpers and the package .cmd wrappers are not bundled
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertIn(data.count(b'\r\n'), (0, data.count(b'\n')), rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
        for name in ('rshot.sh', 'rshots.sh', 'shrink_shot.ps1'):
            self.assertFalse(list(kit.rglob(name)), name)
        self.assertFalse(list(kit.rglob('*.cmd')))

    def aco_numpy_pil(self, script):
        aco_kit()
        if aco_missing(script):
            raise unittest.SkipTest('pip install -r portable-kits/assassins-creed-odyssey/requirements.txt and Pillow (missing '
                                    + ', '.join(aco_missing(script)) + ')')
        import numpy as np
        from PIL import Image
        return np, Image

    def test_aco_normal_curl_sign(self):
        # a height field baked with green toward the image top (vanilla Odyssey) correlates negatively; flipping the
        # convention turns the sign. Near-black texels (empty atlas space, every channel < 10) carry a fine pattern of
        # the opposite convention: the sign only survives because they are skipped (without the mask both are ~0)
        np, Image = self.aco_numpy_pil('normal_curl')
        r, c = np.mgrid[0:128, 0:128].astype(np.float64)

        def baked(h, green_up):   # x = right (col), y = up (-row): ny = -dh/dy = +dh/drow
            dr, dc = np.gradient(h)
            n = np.dstack([-dc, dr if green_up else -dr, np.ones_like(h)])
            return n / np.linalg.norm(n, axis=2, keepdims=True)

        def image(green_up):
            img = np.round((baked(np.sin(r / 6.0) * np.sin(c / 9.0) + 0.5 * np.sin((r + c) / 13.0), green_up) + 1) * 127.5)
            dark = baked(1.5 * np.sin(r / 1.3) * np.sin(c / 1.7), not green_up)
            img[:, :48] = np.round(4.5 + 4.5 * dark / np.abs(dark).max(axis=(0, 1)))[:, :48]
            return img.astype(np.uint8)

        with tempfile.TemporaryDirectory(prefix='modding aco ') as d:
            up, down = Path(d, 'up.png'), Path(d, 'down.png')
            Image.fromarray(image(True)).save(up)
            Image.fromarray(image(False)).save(down)
            self.assertLess(int(np.asarray(Image.open(up))[:, :48].max()), 10)
            out = cli('assassins-creed-odyssey', 'normal_curl', up, down).stdout.splitlines()
        v = [float(line.rsplit(':', 1)[1]) for line in out]
        self.assertLess(v[0], -0.5)
        self.assertGreater(v[1], 0.5)

    def test_aco_build_mod_normal_png(self):
        # atlas normal -> ACD_Tex1 normal: empty (black) space made flat before the resize (no tilted seam texels at the
        # island edge), G flipped on request, B = metalness 0, A = gloss
        np, Image = self.aco_numpy_pil('build_mod')
        bm = module('assassins-creed-odyssey', 'build_mod')
        src = np.zeros((64, 64, 3), np.uint8)
        src[:, 32:] = (160, 200, 230)
        with tempfile.TemporaryDirectory(prefix='modding aco ') as d:
            Image.fromarray(src).save(Path(d, 'n.png'))
            for flip in (False, True):
                out = np.asarray(Image.open(bm.normal_png(str(Path(d, 'n.png')), flip, 70, 32, str(Path(d, f'o{flip}.png')))))
                self.assertEqual(out.shape, (32, 32, 4))
                self.assertTrue((out[..., 2] == 0).all() and (out[..., 3] == 70).all())
                xy = out[..., :2].astype(np.float64) / 127.5 - 1
                tilt = np.linalg.norm(xy, axis=2)
                want = np.array([160, 200], np.float64) / 127.5 - 1
                want /= np.linalg.norm(np.append(want, 230 / 127.5 - 1))
                self.assertLess(tilt.max(), np.linalg.norm(want) + 0.1)    # no black-mix seam (those tilt ~0.9)
                self.assertLess(tilt[:, :12].max(), 0.02)                  # filled space stays flat
                g = out[16, 28:, 1].astype(int)
                self.assertTrue((g < 128).all() if flip else (g > 128).all(), g)


ACU_KIT = KITS / 'assassins-creed-unity'
# Unity kit scripts whose import (and --help) needs more than the standard library
ACU_DEPS = {'acu_phys_skel': ('numpy',), 'head_bones': ('numpy',), 'glb_rotate': ('numpy',), 'glb_info': ('numpy',),
            'build_mod': ('PIL',)}


def acu_missing(script):
    return [m for m in ACU_DEPS.get(script, ()) if importlib.util.find_spec(m) is None]


def acu_kit():
    if not ACU_KIT.is_dir():
        raise unittest.SkipTest('assassins-creed-unity is not included in this single-game export')
    return ACU_KIT


def acu_forge_file(path, entries, tables=2):
    """synthetic forge v27: entries [(id, name, bytes)], index split over `tables` chained tables"""
    path.parent.mkdir(parents=True, exist_ok=True)
    chunks = [entries[i::tables] for i in range(tables)]
    body = bytearray(b'scimitar\0' + struct.pack('<IQ', 27, 64))
    body += b'\0' * (64 - len(body))
    hdr = len(body)
    body += b'\0' * 44
    tpos = []
    for _ in chunks:
        tpos.append(len(body))
        body += b'\0' * 48
    at = {}
    for oid, _, data in entries:
        at[oid] = len(body)
        body += data
    for ti, ch in enumerate(chunks):
        idx = len(body)
        for oid, _, data in ch:
            body += struct.pack('<qQi', at[oid], oid, len(data))
        names = len(body)
        for oid, name, data in ch:
            row = bytearray(0xC0)
            struct.pack_into('<I', row, 0, len(data))
            row[44:44 + len(name)] = name.encode()
            body += row
        struct.pack_into('<IIqqIIqq', body, tpos[ti], len(ch), 0, idx, tpos[ti + 1] if ti + 1 < len(chunks) else -1,
                         0, len(ch) - 1, names, 0)
    struct.pack_into('<IIqqiIIq', body, hdr, len(entries), 0, 0, 0, 0, len(entries), tables, tpos[0])
    path.write_bytes(body)


class AssassinsCreedUnityTools(unittest.TestCase):
    """Synthetic forges, payloads and skeleton templates. Real work needs the game, AnvilToolkit 1.3.6 or Blender 5.0; the
    equivalence of the changed scripts with the project originals was checked on the build PC (VALIDATION.md)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding acu ')
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_acu_provenance_and_portability(self):
        import hashlib
        import re
        kit = acu_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/assassins-creed-unity/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/assassins-creed-unity/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith(('Mods/ACU/scripts/', 'Mods/ACU/tools/AcuHarness/')), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/assassins-creed-unity/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths; one line-ending style per file (migrated files keep the original's); no sys.path entry is a
        # written-in path; the local game-window helpers and .cmd wrappers are not bundled
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertIn(data.count(b'\r\n'), (0, data.count(b'\n')), rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
        for name in ('gsnap.py', 'game_input.ahk'):
            self.assertFalse(list(kit.rglob(name)), name)
        self.assertFalse(list(kit.rglob('*.cmd')))

    def acu_game(self, name='Game Dir'):
        game = self.root / name
        A, B, C = 0x70CF6709B, 0x313DB95D16, 0x1842175574
        acu_forge_file(game / 'DataPC.forge', [(A, 'CN_P_Arno', b'a' * 50), (B, 'CN_U_FR_Arno_Head', b'b' * 40), (7, 'Other', b'o' * 9)])
        acu_forge_file(game / 'DataPC_patch_01.forge', [(A, 'CN_P_Arno', b'A' * 70), (B, 'CN_U_FR_Arno_Head', b'B' * 44)])
        acu_forge_file(game / 'dlc_11' / 'DataPC_11_dlc.forge', [(C, 'DataAI_UIDataRoot', b'c' * 33)], tables=1)
        (game / 'ACU.exe').write_bytes(b'MZ')
        pay = self.root / 'src' / 'payload'
        (pay / 'forge' / 'DataPC_patch_01.forge').mkdir(parents=True)
        (pay / 'forge' / 'dlc_11__DataPC_11_dlc.forge').mkdir(parents=True)
        (pay / f'{A:016X}_CN_P_Arno.data').write_bytes(b'generic' * 5)
        (pay / 'forge' / 'DataPC_patch_01.forge' / f'{A:016X}_CN_P_Arno.data').write_bytes(b'patch' * 9)
        (pay / 'forge' / 'dlc_11__DataPC_11_dlc.forge' / f'{C:016X}_UI.data').write_bytes(b'ui' * 13)
        (pay / f'{B:016X}_CN_U_FR_Arno_Head.data').write_bytes(b'head' * 11)
        (pay / 'skip.tsv').write_text(f'{B:016X}\tDataPC.forge\n')
        return game, pay, (A, B, C)

    def test_acu_install_variants_skip_xz_and_uninstall(self):
        acu_kit()
        forge = module('assassins-creed-unity', 'acu_forge')
        game, pay, (A, B, C) = self.acu_game()
        forges = ['DataPC.forge', 'DataPC_patch_01.forge', os.path.join('dlc_11', 'DataPC_11_dlc.forge')]
        vanilla = {f: (game / f).read_bytes() for f in forges}
        (pay / 'vanilla_sizes.tsv').write_text(''.join(f'{f}\t{len(vanilla[f])}\n' for f in forges), encoding='utf-8')
        index = cli('assassins-creed-unity', 'acu_forge', 'index', *(game / f for f in forges)).stdout.splitlines()
        self.assertEqual(len(index), 6)
        self.assertIn(f'dlc_11{os.sep}DataPC_11_dlc.forge\t0\t{C:016X}', '\n'.join(index))
        out = cli('assassins-creed-unity', 'acu_install', 'install', pay, '--game', game).stdout
        self.assertIn(f'{A:016X}\t2 copies', out)
        rows = lambda f: {oid: (off, size) for _, oid, off, size, _ in forge.read_index(str(game / f))}
        read = lambda f, oid: (game / f).read_bytes()[rows(f)[oid][0]:][:rows(f)[oid][1]]
        self.assertEqual(read('DataPC.forge', A), b'generic' * 5)                # generic payload
        self.assertEqual(read('DataPC_patch_01.forge', A), b'patch' * 9)         # forge variant wins
        self.assertEqual(read('DataPC_patch_01.forge', B), b'head' * 11)
        self.assertEqual(read('DataPC.forge', B), b'b' * 40)                     # skip.tsv keeps this copy vanilla
        self.assertEqual(read(forges[2], C), b'ui' * 13)
        self.assertIn('"forges"', cli('assassins-creed-unity', 'acu_install', 'status', '--game', game).stdout)
        cli('assassins-creed-unity', 'acu_install', 'install', pay, '--game', game, ok=False)   # state exists
        cli('assassins-creed-unity', 'acu_install', 'uninstall', '--game', game)
        self.assertEqual({f: (game / f).read_bytes() for f in forges}, vanilla)
        self.assertFalse((game / '.karin_acu_state.json').exists())
        # a release-style .tar.xz payload, found through ACU_GAME_DIR
        import tarfile
        txz = self.root / 'payload_t.tar.xz'
        with tarfile.open(txz, 'w:xz') as t:
            t.add(pay, arcname='payload')
        env = dict(os.environ, ACU_GAME_DIR=str(game))
        script = ACU_KIT / 'scripts' / 'acu_install.py'
        for cmd in (['install', str(txz)], ['uninstall']):
            r = subprocess.run([sys.executable, '-B', str(script), *cmd], capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual({f: (game / f).read_bytes() for f in forges}, vanilla)
        # another game version (or another mod) in a forge: refused before anything is written
        with (game / 'DataPC.forge').open('ab') as f:
            f.write(b'x')
        r = cli('assassins-creed-unity', 'acu_install', 'install', pay, '--game', game, ok=False)
        self.assertIn('differ from the vanilla game', r.stdout + r.stderr)
        self.assertFalse((game / '.karin_acu_state.json').exists())
        # a copy without payload or skip line (only patch_01 has a CN_P_Arno variant now): refused
        (pay / 'vanilla_sizes.tsv').unlink()
        (pay / f'{A:016X}_CN_P_Arno.data').unlink()
        r = cli('assassins-creed-unity', 'acu_install', 'install', pay, '--game', game, ok=False)
        self.assertIn(f'{A:016X} in DataPC.forge', r.stdout + r.stderr)
        self.assertFalse((game / '.karin_acu_state.json').exists())

    def test_acu_release_zip_installs(self):
        acu_kit()
        import tarfile
        import zipfile
        game, pay, _ = self.acu_game()
        z = self.root / 'rel' / 'Karin_ACU_test.zip'
        r = subprocess.run([sys.executable, '-B', str(ACU_KIT / 'scripts' / 'make_release.py'), str(z), f'v7={pay}'],
                           capture_output=True, text=True, env=dict(os.environ, ACU_GAME_DIR=str(game)))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with zipfile.ZipFile(z) as zf:
            self.assertEqual(sorted(zf.namelist()), ['README.txt', 'acu_install.py', 'install_v7.cmd', 'payload_v7.tar.xz',
                                                     'status.cmd', 'uninstall.cmd'])
            self.assertIn(b'install "payload_v7.tar.xz" %*', zf.read('install_v7.cmd'))
            zf.extractall(self.root / 'pkg')
        with tarfile.open(self.root / 'pkg' / 'payload_v7.tar.xz') as t:
            sizes = t.extractfile('payload/vanilla_sizes.tsv').read().decode()
        self.assertIn(f'DataPC.forge\t{(game / "DataPC.forge").stat().st_size}', sizes)
        before = (game / 'DataPC_patch_01.forge').read_bytes()
        for cmd in (['install', 'payload_v7.tar.xz', '--game', str(game)], ['uninstall', '--game', str(game)]):
            r = subprocess.run([sys.executable, '-B', 'acu_install.py', *cmd], cwd=self.root / 'pkg', capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((game / 'DataPC_patch_01.forge').read_bytes(), before)

    def test_acu_phys_skeleton_rules_offsets_and_collision(self):
        import re
        acu_kit()
        if acu_missing('acu_phys_skel'):
            raise unittest.SkipTest('numpy is not installed')
        s = 0.70710678
        nodes = [
            {'name': 'Reference', 'children': [1]},
            {'name': 'Hips', 'translation': [0, 0, 1.0], 'children': [2, 3, 4, 7]},
            {'name': 'LeftUpLeg', 'translation': [0.1, 0, -0.05]},
            {'name': 'RightUpLeg', 'translation': [-0.1, 0, -0.05]},
            {'name': 'KP_Skirt_0', 'translation': [0, -0.1, 0], 'rotation': [0, s, 0, s], 'children': [5]},   # local X down
            {'name': 'KP_Skirt_0_001', 'translation': [0.15, 0, 0], 'children': [6]},
            {'name': 'KP_Skirt_0_end', 'translation': [0.15, 0, 0]},
            {'name': 'KP_Tail', 'translation': [0, 0.1, 0], 'rotation': [0, 0, s, s], 'children': [8]},       # local X back
            {'name': 'KP_Tail_001', 'translation': [0.1, 0, 0], 'children': [9]},
            {'name': 'KP_Tail_002', 'translation': [0.1, 0, 0], 'children': [10]},
            {'name': 'KP_Tail_end', 'translation': [0.1, 0, 0]},
        ]
        doc = json.dumps({'asset': {'version': '2.0'}, 'nodes': nodes, 'skins': [{'joints': list(range(len(nodes)))}]}).encode()
        doc += b' ' * (-len(doc) % 4)
        glb = self.root / 'karin_lod0_acu.glb'
        glb.write_bytes(b'glTF' + struct.pack('<II', 2, 20 + len(doc)) + struct.pack('<I', len(doc)) + b'JSON' + doc)
        tpl = self.root / 'ACU_U_Arno_Hair.Skeleton.xml'
        tpl.write_text('<?xml version="1.0" encoding="utf-8"?>\n<Object ID="77" Type="Skeleton">\n'
                       '    <DynamicSmallArray Name="Bones" Type="ObjectPtr">\n    </DynamicSmallArray>\n'
                       '    <ObjectPtr Name="RootBone" PointerType="Link">\n        <Link Name="RootBone" Path="1">1</Link>\n'
                       '    </ObjectPtr>\n    <Unsigned32 Name="SkeletonKey">5</Unsigned32>\n'
                       '    <Unsigned32 Name="SkeletonHierarchyKey">5</Unsigned32>\n</Object>', encoding='utf-8')
        out = self.root / 'a' / 'karin_phys.Skeleton.xml'
        out.parent.mkdir()
        cli('assassins-creed-unity', 'acu_phys_skel', tpl, glb, out, '--id', 323218444032, '--report', self.root / 'a' / 'r.json')
        x = out.read_text(encoding='utf-8')
        self.assertIn('<Object ID="323218444032"', x)
        # the v3 crash rules: depth-first order, Index = position, ChildBoneCount = DESCENDANTS, a key of its own
        names = re.findall(r'<Hash32 Name="BoneID" HashValue="([^"]+)"', x)
        self.assertEqual(names, ['Reference', 'Hips', 'KP_Skirt_0', 'KP_Skirt_0_001', 'KP_Skirt_0_end',
                                 'KP_Tail', 'KP_Tail_001', 'KP_Tail_002', 'KP_Tail_end'])           # thighs: not KP ancestors
        counts = re.findall(r'<Unsigned16 Name="Index">(\d+)</Unsigned16>\s*<Unsigned16 Name="ChildBoneCount">(\d+)<', x)
        self.assertEqual([(int(i), int(c)) for i, c in counts], [(0, 8), (1, 7), (2, 2), (3, 1), (4, 0), (5, 3), (6, 2), (7, 1), (8, 0)])
        keys = re.findall(r'<Unsigned32 Name="Skeleton(?:Hierarchy)?Key">(\d+)<', x)
        self.assertEqual(len(set(keys)), 1)
        self.assertNotEqual(keys[0], '5')
        self.assertEqual(x.count('Type="BallJointBoneModifier"'), 4)                    # tail step 2: links 0 and 2
        self.assertEqual(x.count('<Reference Name="LiteRagdoll" Type="LiteRagdoll" PointerType="Null" />'), 4)
        self.assertEqual(x.count('<ObjectPtr Name="OrientationBone" PointerType="Null" />'), 4)
        self.assertEqual(x.count('"GlobalOwnGravity">2'), 2)                             # the skirt joints collide
        # gravity compensation: the hanging skirt link swings outward (-Y = forward), the horizontal tail upward
        joints = {j['bone']: j for j in json.loads((self.root / 'a' / 'r.json').read_text())['joints']}
        self.assertAlmostEqual(joints['KP_Skirt_0']['pitch'], -14, places=2)
        self.assertAlmostEqual(joints['KP_Skirt_0']['yaw'], 0, places=2)
        self.assertAlmostEqual(joints['KP_Tail']['yaw'], -12, places=2)
        self.assertAlmostEqual(joints['KP_Tail']['pitch'], 0, places=2)
        lr = (self.root / 'a' / 'karin_phys.LiteRagdoll.xml').read_text(encoding='utf-8')
        self.assertIn('<Object ID="323218444034" Type="LiteRagdoll"', lr)
        self.assertEqual(lr.count('Type="LiteRagdollShape"'), 4)                        # two capsules per thigh
        cd = (self.root / 'a' / 'karin_phys.BallJointCommonData.xml').read_text(encoding='utf-8')
        self.assertIn('<Float Name="LastBoneLength">0.15</Float>', cd)
        out2 = self.root / 'b' / 'karin_phys.Skeleton.xml'
        out2.parent.mkdir()
        cli('assassins-creed-unity', 'acu_phys_skel', tpl, glb, out2, '--no-collide')
        self.assertNotIn('GlobalOwnGravity', out2.read_text(encoding='utf-8'))
        self.assertIn('<Object ID="77"', out2.read_text(encoding='utf-8'))              # no --id: the template's
        self.assertEqual(sorted(p.name for p in out2.parent.iterdir()), ['karin_phys.Skeleton.xml'])
        out3 = self.root / 'c' / 'karin_phys.Skeleton.xml'
        out3.parent.mkdir()
        cli('assassins-creed-unity', 'acu_phys_skel', tpl, glb, out3, '--capsule-scale', 2)
        self.assertIn('<Float Name="Radius">0.26</Float>', (self.root / 'c' / 'karin_phys.LiteRagdoll.xml').read_text(encoding='utf-8'))

    def test_acu_objs_to_tsv(self):
        acu_kit()
        log = self.root / 'objs.log'
        log.write_text('== DataPC_ACU_Paris.forge\nOBJ\t0000002DFA9960D6\tBody_Custom\t000000070CF6709B_CN_P_Arno\n'
                       'OBJ\t0000002DFA9960D6\tBody_Custom\t0000001842175574_DataAI_UIDataRoot\nERR\tbad\tX\nDONE 3\n'
                       '== dlc_11\\DataPC_11_dlc.forge\nOBJ\t00000026A4C11760\tHeads\t000000070CF6709B_CN_P_Arno\n', encoding='utf-8')
        out = cli('assassins-creed-unity', 'objs_to_tsv', self.root / 't.tsv', log).stdout
        self.assertIn('3 rows, 3 data files', out)
        self.assertIn('ERR DataPC_ACU_Paris.forge: ERR\tbad\tX', out)
        self.assertEqual((self.root / 't.tsv').read_text(encoding='utf-8').splitlines()[0],
                         'DataPC_ACU_Paris.forge\t000000070CF6709B\tCN_P_Arno\t0000002DFA9960D6')

    def test_acu_missing_variables_stop_before_writing(self):
        acu_kit()
        env = {k: v for k, v in os.environ.items() if not k.startswith('ACU_')}
        for script, args, names in (('build_mod', [self.root / 'mesh', self.root / 'out'], 'ACU_DOTNET, ACU_HARNESS'),
                                    ('scan_objs', [self.root / 'o.log', '70CF6709B', 'Paris'], 'ACU_DOTNET, ACU_HARNESS, ACU_CACHE')):
            if acu_missing(script):
                continue
            r = subprocess.run([sys.executable, '-B', str(ACU_KIT / 'scripts' / f'{script}.py'), *map(str, args)],
                               capture_output=True, text=True, env=env)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(names, r.stdout + r.stderr)
            self.assertFalse((self.root / 'out').exists() or (self.root / 'o.log').exists())


ACS_KIT = KITS / 'assassins-creed-syndicate'
# Syndicate kit scripts whose import (and --help) needs more than the standard library
ACS_DEPS = {'acs_phys_skel': ('numpy',), 'head_bones': ('numpy',), 'glb_rotate': ('numpy',), 'glb_info': ('numpy',),
            'build_mod': ('PIL',), 'make_meshes': ('PIL',)}


def acs_missing(script):
    return [m for m in ACS_DEPS.get(script, ()) if importlib.util.find_spec(m) is None]


def acs_kit():
    if not ACS_KIT.is_dir():
        raise unittest.SkipTest('assassins-creed-syndicate is not included in this single-game export')
    return ACS_KIT


def acs_print(data):
    import hashlib
    return f'{len(data)}:{hashlib.sha1(data).hexdigest()}'


class AssassinsCreedSyndicateTools(unittest.TestCase):
    """Synthetic forges, payloads, GLBs and skeleton templates. Real work needs the game, AnvilToolkit 1.3.6 or Blender 5.0;
    the equivalence of the changed scripts with the project originals was checked on the build PC (VALIDATION.md)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding acs ')
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def run_kit(self, name, *args, env=None, cwd=None, ok=True):
        full = {k: v for k, v in os.environ.items() if not k.startswith('ACS_')}
        full.update(env or {})
        r = subprocess.run([sys.executable, '-B', str(acs_kit() / 'scripts' / f'{name}.py'), *map(str, args)],
                           capture_output=True, text=True, env=full, cwd=cwd)
        if (r.returncode == 0) != ok:
            raise AssertionError(f'{name}: exit {r.returncode}\n{r.stdout}\n{r.stderr}')
        return r

    def test_acs_provenance_and_portability(self):
        import hashlib
        import re
        kit = acs_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/assassins-creed-syndicate/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/assassins-creed-syndicate/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith(('Mods/AC枭雄/scripts/', 'Mods/AC枭雄/tools/AcsyHarness/')), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/assassins-creed-syndicate/' + s for s in bundled), sorted(r['path'] for r in rows))
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertIn(data.count(b'\r\n'), (0, data.count(b'\n')), rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
        # the local game-window helpers, the save converter and .cmd wrappers are not bundled
        for name in ('gsnap.py', 'game_input.ahk', 'convert_save.py'):
            self.assertFalse(list(kit.rglob(name)), name)
        self.assertFalse(list(kit.rglob('*.cmd')))

    def acs_payload(self, build):
        """payload built from `build`: variants for two forges, a skip line, vanilla.tsv of the build game's copies"""
        A, B, C = 0x0FE84A8684, 0x14B2685216, 0x47C93F09B4
        dlc = os.path.join('dlc_20', 'DataPC_ACVI_London_20_dlc.forge')
        pay = self.root / 'payload'
        for fg, oid, data in (('DataPC_ACVI_London.forge', A, b'NEW-A-london'), ('DataPC_ACVI_London.forge', B, b'NEW-B-london'),
                              (dlc, A, b'NEW-A-dlc20'), (dlc, B, b'NEW-B-dlc20')):
            d = pay / 'forge' / fg.replace(os.sep, '__')
            d.mkdir(parents=True, exist_ok=True)
            (d / f'{oid:016X}_obj.data').write_bytes(data)
        (pay / 'skip.tsv').write_text(f'{C:016X}\tDataPC_ACVI_London.forge\n', encoding='utf-8')
        return pay, (A, B, C), dlc

    def acs_build_game(self):
        A, B, C = 0x0FE84A8684, 0x14B2685216, 0x47C93F09B4
        game = self.root / 'build game'
        acu_forge_file(game / 'DataPC_ACVI_London.forge', [(A, 'Head', b'a1' * 40), (B, 'EvieHead', b'b' * 30), (C, 'FightClub', b'c' * 20),
                                                           (7, 'Other', b'o' * 9)])
        acu_forge_file(game / 'dlc_20' / 'DataPC_ACVI_London_20_dlc.forge', [(A, 'Head', b'a2' * 50), (B, 'EvieHead', b'b' * 30)], tables=1)
        (game / 'ACS.exe').write_bytes(b'MZ')
        return game

    def test_acs_install_matches_copies_by_content(self):
        acs_kit()
        forge = module('assassins-creed-syndicate', 'acs_forge')
        build = self.acs_build_game()
        pay, (A, B, C), dlc = self.acs_payload(build)
        rows = lambda g, f: {oid: (off, size) for _, oid, off, size, _ in forge.read_index(str(g / f))}
        read = lambda g, f, oid: (g / f).read_bytes()[rows(g, f)[oid][0]:][:rows(g, f)[oid][1]]
        prints = ''.join(f'{f}\t{oid:016X}\t{acs_print(read(build, f, oid))}\n'
                         for f, oid in (('DataPC_ACVI_London.forge', A), ('DataPC_ACVI_London.forge', B), ('DataPC_ACVI_London.forge', C), (dlc, A), (dlc, B)))
        (pay / 'vanilla.tsv').write_text(prints, encoding='utf-8')
        # the build game itself: every copy identical, install / uninstall byte for byte
        vanilla = {p: p.read_bytes() for p in build.rglob('*.forge')}
        out = self.run_kit('acs_install', 'install', pay, '--game', build).stdout
        self.assertIn('4 copies to replace, 4 identical to the build source', out)
        self.assertEqual(read(build, dlc, A), b'NEW-A-dlc20')
        self.assertEqual(read(build, 'DataPC_ACVI_London.forge', C), b'c' * 20)          # skip.tsv
        self.run_kit('acs_install', 'install', pay, '--game', build, ok=False)          # state exists
        self.run_kit('acs_install', 'uninstall', '--game', build)
        self.assertEqual({p: p.read_bytes() for p in build.rglob('*.forge')}, vanilla)
        # another version: other forge sizes, no dlc_20, a changed copy, a known copy in a new forge, an unknown copy
        other = self.root / 'other game'
        acu_forge_file(other / 'DataPC_ACVI_London.forge', [(1, 'Pad', b'p' * 99), (A, 'Head', b'a1' * 40), (B, 'EvieHead', b'b-mod' * 7),
                                                           (C, 'FightClub', b'c' * 20)])
        acu_forge_file(other / 'DataPC_New.forge', [(A, 'Head', b'a2' * 50), (B, 'EvieHead', b'b-unknown')], tables=1)
        (other / 'ACS.exe').write_bytes(b'MZ')
        vanilla = {p: p.read_bytes() for p in other.rglob('*.forge')}
        out = self.run_kit('acs_install', 'install', pay, env={'ACS_GAME_DIR': str(other)}).stdout
        self.assertEqual(read(other, 'DataPC_ACVI_London.forge', A), b'NEW-A-london')    # same bytes as the build source
        self.assertEqual(read(other, 'DataPC_ACVI_London.forge', B), b'NEW-B-london')    # differs: replaced anyway, listed
        self.assertEqual(read(other, 'DataPC_New.forge', A), b'NEW-A-dlc20')             # matched by content
        self.assertEqual(read(other, 'DataPC_New.forge', B), b'b-unknown')               # no payload: vanilla, listed
        for s in ('skipped: 2', "another forge's variant: 1", 'replaced anyway (uninstall restores them): 1', 'left vanilla: 1',
                  '3 copies to replace, 1 identical'):
            self.assertIn(s, out)
        self.run_kit('acs_install', 'uninstall', env={'ACS_GAME_DIR': str(other)})
        self.assertEqual({p: p.read_bytes() for p in other.rglob('*.forge')}, vanilla)
        # nothing of the payload in the game, or a forge of another version: refused before anything is written
        none = self.root / 'unrelated'
        acu_forge_file(none / 'DataPC.forge', [(9, 'X', b'x')], tables=1)
        r = self.run_kit('acs_install', 'install', pay, '--game', none, ok=False)
        self.assertIn('nothing to install', r.stdout + r.stderr)
        data = bytearray((none / 'DataPC.forge').read_bytes())
        struct.pack_into('<I', data, 9, 30)
        (none / 'DataPC_ACVI_London.forge').write_bytes(bytes(data))
        r = self.run_kit('acs_install', 'install', pay, '--game', none, ok=False)
        self.assertIn('forge version 30', r.stdout + r.stderr)
        self.assertFalse((none / '.karin_acs_state.json').exists())

    def test_acs_release_zip_prints_and_installs(self):
        import tarfile
        import zipfile
        acs_kit()
        forge = module('assassins-creed-syndicate', 'acs_forge')
        build = self.acs_build_game()
        pay, (A, B, C), dlc = self.acs_payload(build)
        embed = self.root / 'python-0.0.0-embed-amd64.zip'
        with zipfile.ZipFile(embed, 'w') as z:
            z.writestr('python.exe', b'MZ')
            z.writestr('python314._pth', 'python314.zip\n.\n')
        rel = self.root / 'rel' / 'Karin_ACS_test.zip'
        self.run_kit('make_release', rel, f's2={pay}', '--python', embed, env={'ACS_GAME_DIR': str(build)})
        r = self.run_kit('make_release', rel, f's2={pay}', env={'ACS_GAME_DIR': str(build)}, ok=False)   # no embeddable Python
        self.assertIn('ACS_PYTHON_EMBED', r.stdout + r.stderr)
        with zipfile.ZipFile(rel) as z:
            self.assertEqual(sorted(z.namelist()), ['README.txt', 'acs_install.py', 'install_s2.cmd', 'payload_s2.tar.xz',
                                                    'python/python.exe', 'python/python314._pth', 'status.cmd', 'uninstall.cmd'])
            cmd = z.read('install_s2.cmd')
            self.assertTrue(cmd.isascii() and b'\r\n' in cmd)
            self.assertIn(b'"python\\python.exe" -I -B acs_install.py install "payload_s2.tar.xz" %*', cmd)
            z.extractall(self.root / 'pkg')
        with tarfile.open(self.root / 'pkg' / 'payload_s2.tar.xz') as t:
            prints = t.extractfile('payload/vanilla.tsv').read().decode()
        rows = {oid: (off, size) for _, oid, off, size, _ in forge.read_index(str(build / dlc))}
        copy = (build / dlc).read_bytes()[rows[A][0]:][:rows[A][1]]
        self.assertIn(f'{dlc}\t{A:016X}\t{acs_print(copy)}', prints)
        self.assertEqual(len(prints.splitlines()), 5)                                     # 4 variants + 1 skip line
        before = {p: p.read_bytes() for p in build.rglob('*.forge')}
        for c in (['install', 'payload_s2.tar.xz', '--game', str(build)], ['uninstall', '--game', str(build)]):
            r = subprocess.run([sys.executable, '-B', 'acs_install.py', *c], cwd=self.root / 'pkg', capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            if c[0] == 'install':
                self.assertIn('4 identical to the build source', r.stdout)
        self.assertEqual({p: p.read_bytes() for p in build.rglob('*.forge')}, before)

    def test_acs_glb_names_crc32_and_alias(self):
        import zlib
        acs_kit()
        nodes = [{'name': str(zlib.crc32(b'Hips')), 'children': [1, 2]}, {'name': str(zlib.crc32(b'Spine'))},
                 {'name': 'JAW', 'extras': {'Name': str(zlib.crc32(b'Fx_Jaw'))}}, {'name': '12345'}]
        doc = json.dumps({'asset': {'version': '2.0'}, 'nodes': nodes, 'skins': [{'joints': [0, 1, 2, 3]}]}).encode()
        doc += b' ' * (-len(doc) % 4)
        src = self.root / 'probe.glb'
        src.write_bytes(b'glTF' + struct.pack('<II', 2, 20 + len(doc)) + struct.pack('<I', len(doc)) + b'JSON' + doc)
        out = self.root / 'named.glb'
        names = self.root / 'names.json'
        r = self.run_kit('glb_names', src, out, '--dict', names)
        self.assertIn('named 3 nodes (1 toolkit aliases replaced), 1 numeric joints left', r.stdout)
        got = json.loads(out.read_bytes()[20:20 + struct.unpack_from('<I', out.read_bytes(), 12)[0]])
        self.assertEqual([n['name'] for n in got['nodes']], ['Hips', 'Spine', 'Fx_Jaw', '12345'])
        self.assertEqual(json.loads(names.read_text(encoding='utf-8'))[str(zlib.crc32(b'Fx_Jaw'))], 'Fx_Jaw')

    def test_acs_phys_skeleton_syndicate_fields_and_grading(self):
        import re
        acs_kit()
        if acs_missing('acs_phys_skel'):
            raise unittest.SkipTest('numpy is not installed')
        s = 0.70710678
        nodes = [{'name': 'Reference', 'children': [1]},
                 {'name': 'Hips', 'translation': [0, 0, 1.0], 'children': [2, 3, 4, 7, 13]},
                 {'name': 'LeftUpLeg', 'translation': [0.1, 0, -0.05]},
                 {'name': 'RightUpLeg', 'translation': [-0.1, 0, -0.05]},
                 {'name': 'KP_Skirt_0', 'translation': [0, -0.1, 0], 'rotation': [0, s, 0, s], 'children': [5]},
                 {'name': 'KP_Skirt_0_001', 'translation': [0.15, 0, 0], 'children': [6]},
                 {'name': 'KP_Skirt_0_end', 'translation': [0.15, 0, 0]},
                 {'name': 'KP_Hair_tail_L', 'translation': [0.1, 0.1, 0.6], 'rotation': [0, s, 0, s], 'children': [8]}]
        for i in range(5):  # links 1..4, then the end
            nodes.append({'name': f'KP_Hair_tail_L_00{i + 1}' if i < 4 else 'KP_Hair_tail_L_end', 'translation': [0.08, 0, 0]})
            if i < 4:
                nodes[-1]['children'] = [len(nodes)]
        nodes += [{'name': 'KP_Ear_L', 'translation': [0.05, 0, 0.75], 'rotation': [0, -s, 0, s], 'children': [14]},
                  {'name': 'KP_Ear_L_end', 'translation': [0.05, 0, 0.012]}]   # ~14 deg off vertical
        doc = json.dumps({'asset': {'version': '2.0'}, 'nodes': nodes, 'skins': [{'joints': list(range(len(nodes)))}]}).encode()
        doc += b' ' * (-len(doc) % 4)
        glb = self.root / 'karin_lod0_acs.glb'
        glb.write_bytes(b'glTF' + struct.pack('<II', 2, 20 + len(doc)) + struct.pack('<I', len(doc)) + b'JSON' + doc)
        tpl = self.root / 'ACVI_CHR_P_JacobFrye_Hair.Skeleton.xml'
        tpl.write_text('<?xml version="1.0" encoding="utf-8"?>\n<Object ID="77" Type="Skeleton">\n'
                       '    <DynamicSmallArray Name="Bones" Type="ObjectPtr">\n    </DynamicSmallArray>\n'
                       '    <ObjectPtr Name="RootBone" PointerType="Link">\n        <Link Name="RootBone" Path="1">1</Link>\n'
                       '    </ObjectPtr>\n    <Unsigned32 Name="SkeletonKey">5</Unsigned32>\n'
                       '    <Unsigned32 Name="SkeletonHierarchyKey">5</Unsigned32>\n</Object>', encoding='utf-8')
        out = self.root / 'a' / 'Karin_Phys_jacob.Skeleton.xml'
        out.parent.mkdir()
        self.run_kit('acs_phys_skel', tpl, glb, out, '--id', 0xC04B410F00, '--report', self.root / 'a' / 'r.json')
        x = out.read_text(encoding='utf-8')
        nbones = len(re.findall(r'<Hash32 Name="BoneID"', x))
        self.assertEqual(x.count('<String Name="MirroringTag"></String>'), nbones)          # Syndicate bone fields
        self.assertEqual(x.count('<Bool Name="EnablePoseDrivenWrinkles">False</Bool>'), nbones)
        self.assertNotIn('GlobalOwnGravity', x)                                              # skirt collides with GlobalGravity
        self.assertEqual(x.count('Path="Karin\\Karin_Phys.BallJointCommonData">'), 2)                # both skirt links
        joints = {j['bone']: j for j in json.loads((self.root / 'a' / 'r.json').read_text())['joints']}
        tail = {j['chain_index']: j['angle'] for b, j in joints.items() if b.startswith('KP_Hair_tail')}
        self.assertEqual(tail, {0: 6, 2: 10, 4: 14})                                          # links 0 / 2 / 4, graded cones
        self.assertEqual(joints['KP_Ear_L']['angle'], 9)
        self.assertNotEqual((joints['KP_Ear_L']['yaw'], joints['KP_Ear_L']['pitch']), (0, 0))  # upright: leans to vertical

    def test_acs_missing_variables_stop_before_writing(self):
        acs_kit()
        for script, args, names in (('build_mod', [self.root / 'mesh', self.root / 'out'],
                                     'ACS_DOTNET, ACS_HARNESS, ACS_TEXCONV, ACS_SRC_TEX, ACS_TEMPLATES, ACS_CACHE'),
                                    ('scan_objs', [self.root / 'o.log', '0FE84A8684', 'London'], 'ACS_DOTNET, ACS_HARNESS, ACS_CACHE'),
                                    ('make_meshes', [self.root / 'out'], 'ACS_BLENDER, ACS_SRC_BLEND, ACS_TEMPLATES')):
            if acs_missing(script):
                continue
            r = self.run_kit(script, *args, ok=False)
            self.assertIn(names, r.stdout + r.stderr)
            self.assertFalse((self.root / 'out').exists() or (self.root / 'o.log').exists())



HL_KIT = KITS / 'hogwarts-legacy'
# Hogwarts Legacy scripts that import numpy (make_tex also Pillow); the package patchers and build_mod use the standard library.
HL_NUMPY_SCRIPTS = ('dyn_params', 'feel_sim', 'swing_check', 'hlskel', 'make_tex')
HL_TAG = 0x9E2A83C1
HL_STAGES = ('fit', 'params', 'export', 'import', 'cook', 'assemble', 'pack')
HL_BIPED = (('Reference', None, (0, 0, 0)), ('Hips', 'Reference', (0, 0, 95)), ('Spine', 'Hips', (0, 0, 8)),
            ('Spine1', 'Spine', (0, 0, 10)), ('Spine2', 'Spine1', (0, 0, 10)), ('Spine3', 'Spine2', (0, 0, 10)),
            ('Neck', 'Spine3', (0, 0, 12)), ('Head', 'Neck', (0, 0, 10)), ('LeftShoulder', 'Spine3', (4, 0, 8)),
            ('LeftArm', 'LeftShoulder', (12, 0, 0)), ('LeftForeArm', 'LeftArm', (25, 0, 0)), ('RightShoulder', 'Spine3', (-4, 0, 8)),
            ('RightArm', 'RightShoulder', (-12, 0, 0)), ('RightForeArm', 'RightArm', (-25, 0, 0)), ('LeftUpLeg', 'Hips', (9, 0, -5)),
            ('LeftLeg', 'LeftUpLeg', (0, 0, -42)), ('RightUpLeg', 'Hips', (-9, 0, -5)), ('RightLeg', 'RightUpLeg', (0, 0, -42)))
# dynamic chains: root name, HL parent, first joint (UE cm), direction, bones, segment length, part
HL_CHAINS = (('Skirt_F', 'Hips', (6, 11, 93), (0.24, 0.44, -1), 3, 8.0, 'KarinBody'),
             ('Skirt_B', 'Hips', (-6, -11, 93), (-0.24, -0.44, -1), 3, 8.0, 'KarinBody'),
             ('Hair_tail_L', 'Head', (8, -4, 165), (0.3, -0.2, -1), 4, 12.0, 'KarinHair'),
             ('Ear_L', 'Head', (5, 0, 175), (0.3, 0, 1), 2, 5.0, 'KarinHair'))
HL_MI = ('Upper_M/Jacket_DarkArtsDeluxe01:HUM_M_Upp_DarkArtsDeluxe01', 'Lower_M/Pants_DarkArtsDeluxe01:HUM_M_Low_DarkArtsDeluxe01',
         'Accessory/Mask_M/DarkArtsDeluxe01:HUM_M_Mask_DarkArtsDeluxe01', 'Accessory/Scarf_M/DarkArtsDeluxe01U:HUM_M_Acc_DarkArtsDeluxe01U',
         'Hat_M/DarkArtsDeluxe01:HUM_M_Hat_DarkArtsDeluxe01')


def hl_missing(script):
    if script not in HL_NUMPY_SCRIPTS:
        return []
    return [m for m in (('numpy', 'PIL') if script == 'make_tex' else ('numpy',)) if importlib.util.find_spec(m) is None]


def hl_kit():
    if not HL_KIT.is_dir():
        raise unittest.SkipTest('hogwarts-legacy is not included in this single-game export')
    return HL_KIT


def hl(name):
    hl_kit()
    if hl_missing(name):
        raise unittest.SkipTest('pip install -r portable-kits/hogwarts-legacy/requirements.txt (missing numpy)')
    return module('hogwarts-legacy', name)


def hl_run(name, *args, env=None, ok=True):
    """Run a Hogwarts Legacy kit script with none of the caller's HL_* variables (plus env)"""
    path = hl_kit() / 'scripts' / f'{name}.py'
    full = {k: v for k, v in os.environ.items() if not k.startswith('HL_')}
    full.update(env or {}, PYTHONIOENCODING='utf-8')
    process = subprocess.run([sys.executable, '-B', str(path), *map(str, args)], capture_output=True, text=True,
                             encoding='utf-8', env=full, timeout=120)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{name}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def hl_fstr(s):
    b = s.encode('latin1') + b'\0'
    return struct.pack('<i', len(b)) + b


def hl_package(names, imports, exports, preload=()):
    """Minimal UE 4.27 cooked legacy package in the layout uasset.Package reads and writes: summary (no custom
    versions, one generation), name map with zero hashes, imports (class package, class name, outer, object name),
    exports (class, outer, name, data, first_dep, deps[4]), an opaque depends map + asset registry block, preload
    dependencies. The .uexp is the export data plus the package tag; BulkDataStartOffset points at that tag.
    Returns (uasset bytes, uexp bytes)."""
    ix = {n: i for i, n in enumerate(names)}
    eng = struct.pack('<HHHI', 4, 27, 2, 0) + hl_fstr('++UE4+Release-4.27')

    def summary(total, name_off, exp_off, imp_off, dep_off, ar_off, bulk, preload_off):
        return (struct.pack('<Iiiiii', HL_TAG, -7, 864, 522, 0, 0) + struct.pack('<i', total) + hl_fstr('None')
                + struct.pack('<I', 0x80000000) + struct.pack('<8i', len(names), name_off, 0, 0, len(exports), exp_off, len(imports), imp_off)
                + struct.pack('<5i', dep_off, 0, 0, 0, 0) + b'\x11' * 16 + struct.pack('<3i', 1, len(exports), len(names))
                + eng + eng + struct.pack('<IiIi', 0, 0, 0, 0) + struct.pack('<iqi', ar_off, bulk, 0)
                + struct.pack('<3i', 0, len(preload), preload_off))
    name_blob = b''.join(hl_fstr(n) + bytes(4) for n in names)
    imp_blob = b''.join(struct.pack('<7i', ix[cp], 0, ix[cn], 0, outer, ix[n], 0) for cp, cn, outer, n in imports)
    name_off = len(summary(0, 0, 0, 0, 0, 0, 0, 0))
    imp_off = name_off + len(name_blob)
    exp_off = imp_off + len(imp_blob)
    dep_off = exp_off + 104 * len(exports)
    ar_off = dep_off + 4 * len(exports)
    preload_off = ar_off + 4
    total = off = preload_off + 4 * len(preload)
    exp_blob = b''
    for cls, outer, name, data, first_dep, deps in exports:
        exp_blob += (struct.pack('<7i', cls, 0, 0, outer, ix[name], 0, 0) + struct.pack('<qq', len(data), off)
                     + bytes(12 + 16 + 4) + struct.pack('<3i', 0, 1 if outer == 0 else 0, first_dep) + struct.pack('<4i', *deps))
        off += len(data)
    head = summary(total, name_off, exp_off, imp_off, dep_off, ar_off, off, preload_off)
    ua = head + name_blob + imp_blob + exp_blob + bytes(4 * len(exports)) + bytes(4) + b''.join(struct.pack('<i', p) for p in preload)
    assert len(ua) == total
    return ua, b''.join(e[3] for e in exports) + struct.pack('<I', HL_TAG)


def hl_write(path, package):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(package[0])
    path.with_suffix('.uexp').write_bytes(package[1])
    return path


def hl_tag(ix, name, typ, size, extra=b''):
    """FPropertyTag (UE 4.27): Name, Type, Size, ArrayIndex, [type data], HasPropertyGuid = 0"""
    return struct.pack('<6i', ix[name], 0, ix[typ], 0, size, 0) + extra + b'\0'


def hl_obj(ix, name, ref):
    return hl_tag(ix, name, 'ObjectProperty', 4) + struct.pack('<i', ref)


HL_PROPS = ['None', 'ObjectProperty', 'IntProperty', 'BoolProperty', 'ArrayProperty', 'StructProperty', 'MapProperty',
            'NameProperty', '/Script/CoreUObject', '/Script/Engine', '/Script/Phoenix', 'Package', 'Class', 'SkeletalMesh']


def hl_piece_da(name, meshes=('SK_Master', 'HoodHair', 'Kit_Up_HatA'), tail=bytes(4)):
    """CharacterPiece data asset: SortPriority, bHideHair (BoolProperty), DefaultMesh, MeshOverrides (array of structs
    holding a Mesh ObjectProperty each), None, then the 4-byte tail; a second export follows. The first export's
    preload groups are [1, 0, 2, 1], the second's [0, 1, 0, 0]."""
    names = HL_PROPS + ['CharacterPieceDataAsset', 'Default__CharacterPieceDataAsset', 'DefaultMesh', 'SortPriority', 'bHideHair',
                        'MeshOverrides', 'Mesh', 'CharacterMeshOverride', 'SubObject', name]
    imports = [('/Script/CoreUObject', 'Package', 0, '/Script/Phoenix'), ('/Script/CoreUObject', 'Class', -1, 'CharacterPieceDataAsset'),
               ('/Script/Phoenix', 'CharacterPieceDataAsset', -1, 'Default__CharacterPieceDataAsset')]
    for m in meshes:
        names += [f'/Game/RiggedObjects/{m}', m]
        imports += [('/Script/CoreUObject', 'Package', 0, f'/Game/RiggedObjects/{m}'), ('/Script/Engine', 'SkeletalMesh', -len(imports) - 1, m)]
    ix = {n: i for i, n in enumerate(names)}
    refs = [-(5 + 2 * i) for i in range(len(meshes))]
    elements = b''.join(hl_obj(ix, 'Mesh', r) + struct.pack('<ii', ix['None'], 0) for r in refs[1:])
    inner = hl_tag(ix, 'MeshOverrides', 'StructProperty', len(elements), struct.pack('<ii', ix['CharacterMeshOverride'], 0) + bytes(16))
    array = struct.pack('<i', len(refs) - 1) + inner + elements
    data = (hl_tag(ix, 'SortPriority', 'IntProperty', 4) + struct.pack('<i', 7) + hl_tag(ix, 'bHideHair', 'BoolProperty', 0, b'\x01')
            + hl_obj(ix, 'DefaultMesh', refs[0]) + hl_tag(ix, 'MeshOverrides', 'ArrayProperty', len(array), struct.pack('<ii', ix['StructProperty'], 0))
            + array + struct.pack('<ii', ix['None'], 0) + tail)
    sub = struct.pack('<ii', ix['None'], 0) + bytes(4)
    return hl_package(names, imports, [(-2, 0, name, data, 0, (1, 0, 2, 1)), (-2, 1, 'SubObject', sub, 4, (0, 1, 0, 0))],
                      preload=(-5, -2, -3, -1, -5))


def hl_outfit_ga(name, slots=('Upper', 'Lower', 'Socks', 'Shoes')):
    """GearAppearance DA: OutfitItems map (NameProperty -> struct with a CharacterPiece ObjectProperty, plus an
    IntProperty on two entries), then a Version IntProperty and None."""
    names = HL_PROPS + ['GearAppearanceItemDefinition', 'OutfitItems', 'CharacterPiece', 'Variant', 'Version', name] + list(slots)
    imports = [('/Script/CoreUObject', 'Package', 0, '/Script/Phoenix'), ('/Script/CoreUObject', 'Class', -1, 'GearAppearanceItemDefinition')]
    for s in slots:
        names += [f'/Game/Data/DA_HUM_F_{s}', f'DA_HUM_F_{s}']
        imports += [('/Script/CoreUObject', 'Package', 0, f'/Game/Data/DA_HUM_F_{s}'), ('/Script/Phoenix', 'CharacterPieceDataAsset', -len(imports) - 1, f'DA_HUM_F_{s}')]
    names.append('CharacterPieceDataAsset')
    ix = {n: i for i, n in enumerate(names)}
    entries = b''
    for i, s in enumerate(slots):
        entries += struct.pack('<ii', ix[s], 0) + hl_obj(ix, 'CharacterPiece', -(4 + 2 * i))
        entries += (hl_tag(ix, 'Variant', 'IntProperty', 4) + struct.pack('<i', i) if i % 2 else b'') + struct.pack('<ii', ix['None'], 0)
    value = struct.pack('<ii', 0, len(slots)) + entries
    data = (hl_tag(ix, 'OutfitItems', 'MapProperty', len(value), struct.pack('<4i', ix['NameProperty'], 0, ix['StructProperty'], 0)) + value
            + hl_tag(ix, 'Version', 'IntProperty', 4) + struct.pack('<i', 3) + struct.pack('<ii', ix['None'], 0) + bytes(4))
    return hl_package(names, imports, [(-2, 0, name, data, 0, (0, 0, 2, 0))], preload=(-2, -1))


def hl_mi(folder, token):
    """Cooked material instance whose name map holds its package path, texture paths in the same folder and the
    export ends with a 20-byte hash."""
    base = f'/Game/RiggedObjects/Characters/Human/Clothing/{folder}'
    names = HL_PROPS + ['MaterialInstanceConstant', f'{base}/Materials/MI_{token}', f'MI_{token}', f'{base}/Textures/T_{token}_D', f'T_{token}_D']
    imports = [('/Script/CoreUObject', 'Package', 0, '/Script/Engine'), ('/Script/CoreUObject', 'Class', -1, 'MaterialInstanceConstant'),
               ('/Script/CoreUObject', 'Package', 0, f'{base}/Textures/T_{token}_D'), ('/Script/Engine', 'Texture2D', -3, f'T_{token}_D')]
    names.append('Texture2D')
    ix = {n: i for i, n in enumerate(names)}
    data = struct.pack('<ii', ix['None'], 0) + bytes(4) + bytes(range(20))
    return hl_package(names, imports, [(-2, 0, f'MI_{token}', data, 0, (0, 0, 1, 0))], preload=(-4,))


def hl_quat(R):
    import math
    w = math.sqrt(max(0.0, 1 + R[0][0] + R[1][1] + R[2][2])) / 2
    x = math.copysign(math.sqrt(max(0.0, 1 + R[0][0] - R[1][1] - R[2][2])) / 2, R[2][1] - R[1][2])
    y = math.copysign(math.sqrt(max(0.0, 1 - R[0][0] + R[1][1] - R[2][2])) / 2, R[0][2] - R[2][0])
    z = math.copysign(math.sqrt(max(0.0, 1 - R[0][0] - R[1][1] + R[2][2])) / 2, R[1][0] - R[0][1])
    return [x, y, z, w]


def hl_fit_dir(np, folder):
    """skel_ext.json (HL_BIPED with identity rotations + HL_CHAINS, X along each chain as fit.py builds them) and
    dyn_chains.json in folder. Returns {bone: global position}."""
    folder.mkdir(parents=True, exist_ok=True)
    bones, glob, idx = [], {}, {}
    for name, parent, t in HL_BIPED:
        idx[name] = len(bones)
        glob[name] = np.array(t, float) + (glob[parent] if parent else 0)
        bones.append({'name': name, 'parent': idx[parent] if parent else -1, 't': list(map(float, t)), 'r': [0, 0, 0, 1], 's': [1, 1, 1]})
    chains = []
    for root, parent, start, direction, n, seg, part in HL_CHAINS:
        x = np.array(direction, float); x /= np.linalg.norm(x)
        up = np.array([0, 0, 1.0]) if abs(x[2]) < 0.999 else np.array([1.0, 0, 0])
        y = np.cross(up, x); y /= np.linalg.norm(y); z = np.cross(x, y)
        R = np.stack([x, y, z], 1)
        q = hl_quat(R.tolist())
        qx, qy, qz, qw = q
        assert np.allclose(R, [[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
                               [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
                               [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])
        names = [f'{root}_{k:02d}' for k in range(n)]
        for k, b in enumerate(names):
            idx[b] = len(bones)
            glob[b] = np.array(start, float) + x * seg * k
            if k == 0:
                bones.append({'name': b, 'parent': idx[parent], 't': (glob[b] - glob[parent]).tolist(), 'r': q, 's': [1, 1, 1]})
            else:
                bones.append({'name': b, 'parent': idx[names[k - 1]], 't': [seg, 0.0, 0.0], 'r': [0, 0, 0, 1], 's': [1, 1, 1]})
        chains.append({'root': names[0], 'end': names[-1], 'bones': names, 'parent': parent, 'seg_len': seg, 'parts': [part]})
    (folder / 'skel_ext.json').write_text(json.dumps({'bones': bones}), encoding='utf-8')
    (folder / 'dyn_chains.json').write_text(json.dumps(chains, indent=1), encoding='utf-8')
    return glob


HL_FAKE_TOOL = r'''import json, os, shutil, sys
from pathlib import Path
tool, args = sys.argv[1], sys.argv[2:]
rec = {'tool': tool, 'args': args, 'cwd': os.getcwd(), 'skip_native': os.environ.get('CUE4PARSE_SKIP_NATIVE')}
if tool == 'blender':
    print('Blender 4.0.2 (synthetic)')
    if '--factory-startup' in args:
        print('dynamic bones 95 chains [...]'); print('part KarinBody verts 1 ' + 'x' * 300); print('noise'); print('head morphs 56 of 56')
    else:
        print('EXPORTED KarinBody all bones'); print('EXPORTED Empty game bones only, 95 removed'); print('Blender quit')
elif tool == 'ue':
    if '-run=pythonscript' in args:
        rec['script'] = [a[len('-script='):] for a in args if a.startswith('-script=')]
        rec['ue_build'] = json.load(open(os.environ['HL_UE_BUILD']))
        print('LogInit: Display: [HLK] ALL noise'); print('LogPython: Warning: [HLK] karin skeleton rename True')
        print('LogPython: Warning: [HLK] materials skipped'); print('LogPython: Warning: [HLK] ALL DONE')
    else:
        content = Path('Saved/Cooked/WindowsNoEditor/Phoenix/Content/RiggedObjects/Characters/Human')
        for rel in json.loads(os.environ['FAKE_COOKED']):
            for ext in ('.uasset', '.uexp'):
                (content / rel).parent.mkdir(parents=True, exist_ok=True); (content / rel).with_suffix(ext).write_bytes(rel.encode())
        print('LogCook: Display: cooked'); print('LogCook: Error: synthetic error line')
elif tool == 'probe':
    src, dst = Path(args[1]), Path(args[2])
    rec['inputs'] = sorted(p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file())
    shutil.copytree(src, dst)
    print('patched one'); print('WARN not a clean UE4.27 mesh'); print('verify ok (3 meshes)'); print('WARN not a clean UE4.27 mesh')
elif tool == 'retoc':
    if args[0] == 'to-zen':
        files = sorted(p.relative_to(args[3]).as_posix() for p in Path(args[3]).rglob('*') if p.is_file())
        rec['files'] = files
        for ext in ('.utoc', '.ucas', '.pak'):
            Path(args[4]).with_suffix(ext).write_text(ext + '\n' + '\n'.join(files), encoding='utf-8')
        print('converting'); print('wrote container')
    else:
        print('checking'); print('verified')
with open(os.environ['FAKE_LOG'], 'a', encoding='utf-8') as f:
    f.write(json.dumps(rec) + '\n')
'''


class HogwartsLegacyTools(unittest.TestCase):
    """AnimDynamics node settings, the offline feel / skirt checks, the legacy-package patchers (uasset round trip,
    AnimClass injection, GA slot and OutfitItems edits, hair MeshOverrides, MI clones) and the stage driver on
    synthetic data. The Blender scripts, the UE 4.27 editor side, the HLKTools plugin (C++), HLMeshProbe (C#) and
    retoc need the real tools and the game."""

    def setUp(self):
        import warnings
        self.temp = tempfile.TemporaryDirectory(prefix='modding hogwarts legacy ')
        self.root = Path(self.temp.name)
        self.quiet = warnings.catch_warnings()   # uasset.Package leaves its reads to the garbage collector
        self.quiet.__enter__()
        warnings.simplefilter('ignore', ResourceWarning)

    def tearDown(self):
        self.quiet.__exit__(None, None, None)
        self.temp.cleanup()

    def test_hl_dyn_params_feel_and_swing(self):
        import math
        hl_kit()
        if hl_missing('dyn_params'):
            self.skipTest('pip install -r portable-kits/hogwarts-legacy/requirements.txt (missing numpy)')
        import numpy as np
        fit = self.root / 'fit f'
        glob = hl_fit_dir(np, fit)
        cfg = json.loads((hl_kit() / 'configs' / 'dyn.json').read_text(encoding='utf-8'))
        out = hl_run('dyn_params', fit, hl_kit() / 'configs' / 'dyn.json', fit / 'dyn_nodes.json').stdout
        self.assertEqual(out.strip().splitlines()[-1], "nodes per part {'KarinBody': 6, 'KarinHair': 4}")
        nodes = json.loads((fit / 'dyn_nodes.json').read_text())
        bound = {p: [n['BoundBone']['BoneName'] for n in v] for p, v in nodes.items()}
        self.assertEqual(bound['KarinBody'], [f'Skirt_{s}_{k:02d}' for s in 'FB' for k in range(3)])
        self.assertEqual(bound['KarinHair'], ['Hair_tail_L_00', 'Hair_tail_L_02', 'Ear_L_00', 'Ear_L_01'])  # twintail sim_every 2
        category = {'Skirt': 'skirt', 'Hair': 'twintail', 'Ear': 'ear'}
        chain = {c[0]: c for c in HL_CHAINS}
        spheres = {'KarinBody': 0, 'KarinHair': 0}
        for part, group in nodes.items():
            for n in group:
                bone = n['BoundBone']['BoneName']
                root = chain[bone.rsplit('_', 1)[0]]
                S = dict(cfg['defaults'], **cfg['settings'][category[bone.split('_')[0]]])
                d = n['AngularDampingOverride']
                self.assertTrue(0 < d < 1, bone)
                self.assertEqual(d, n['LinearDampingOverride'])
                self.assertTrue(n['bAngularSpring'] and n['AngularSpringConstant'] > 0, bone)
                R, b, D = n['BoxExtents']['X'], n['BoxExtents']['Y'], -n['LocalJointOffset']['X']
                self.assertAlmostEqual(D, R * S.get('com_frac', 0.5), places=6)
                # gravity 0: the spring alone gives the chain's static bend per g; below the 0.99999 cap the damping
                # gives the category's damping ratio at the node's own frequency
                if S['gravity'] == 0:
                    sim = len(range(0, root[4], S.get('sim_every', 1)))
                    self.assertAlmostEqual(n['AngularSpringConstant'], 980 * D / math.radians(S['defl'] / sim), delta=0.051)
                    w = math.sqrt(n['AngularSpringConstant'] / ((R * R + b * b) / 12 + D * D))
                    if d < 0.99999:
                        self.assertAlmostEqual(-math.log(1 - d) / (2 * w), S['zeta'], delta=0.01)
                lo, hi = n['ConstraintSetup']['AngularLimitsMin'], n['ConstraintSetup']['AngularLimitsMax']
                if bone.startswith('Skirt'):   # tilting outward (toward the frame's +Z) is Swing.Y < 0
                    self.assertEqual((lo['Y'], hi['Y'], lo['Z'], hi['Z']), (-S['limit_out'], S['limit_in'], -S['limit_side'], S['limit_side']))
                else:
                    self.assertEqual((lo['Y'], hi['Y'], lo['Z'], hi['Z']), (-S['limit'], S['limit'], -S['limit'], S['limit']))
                # collision spheres sit on collider bones and never start inside the body
                self.assertEqual(n['bUseSphericalLimits'], bool(n['SphericalLimits']))
                for s in n['SphericalLimits']:
                    spheres[part] += 1
                    self.assertEqual(s['LimitType'], 'Outer')
                    off = s['SphereLocalOffset']
                    centre = glob[s['DrivingBone']['BoneName']] + np.array([off['X'], off['Y'], off['Z']])   # collider bones are unrotated
                    direction = np.array(root[3], float)
                    com = glob[bone] + direction / np.linalg.norm(direction) * D
                    self.assertGreaterEqual(np.linalg.norm(com - centre) - s['LimitRadius'], S['body_radius'] + 0.3 - 0.006, bone)
                    self.assertLessEqual(s['LimitRadius'], max(c[-1] for c in S['colliders']))
        self.assertGreater(spheres['KarinBody'], 0)
        self.assertGreater(spheres['KarinHair'], 0)
        # offline checks read the same files
        line = hl_run('feel_sim', fit / 'dyn_nodes.json', 'KarinHair', 'Hair_tail_L').stdout.strip()
        import re
        m = re.fullmatch(r'Hair_tail_L\s+nodes 2 f ([\d.]+) Hz \| start peak +([\d.]+) deg \| running trail +(-?[\d.]+) \| '
                         r'after stop peak +([\d.]+), swings past centre (\d+), settles <3deg in ([\d.]+|nan) s', line)
        self.assertTrue(m, line)
        self.assertTrue(0 < float(m.group(1)) < 1.2 and float(m.group(2)) > 0, line)
        lines = hl_run('swing_check', fit).stdout.strip().splitlines()
        self.assertEqual(len(lines), 6)
        for side, phi, text in zip(('Left',) * 3 + ('Right',) * 3, ('+55', '+70', '-30') * 2, lines):
            self.assertRegex(text, rf'^{side} +thigh {re.escape(phi)} deg: samples inside thigh before \d+ \(max [\d.]+ cm\) after \d+ \(max [\d.]+ cm\); nodes at limit \d+$')
        # the driver's params stage runs the same script for every gender
        work = self.root / 'work dir'
        for g in 'mf':
            hl_fit_dir(np, work / f'fit_{g}')
        (work / 'dyn.json').write_bytes((hl_kit() / 'configs' / 'dyn.json').read_bytes())
        lines = hl_run('build_mod', '--work', work, 'params').stdout.splitlines()
        self.assertEqual([lines[0]] + lines[2::2], ['=== params'] + ["nodes per part {'KarinBody': 6, 'KarinHair': 4}"] * 2)
        self.assertTrue(all(l.startswith('+ ') and 'dyn_params.py' in l and f'fit_{g}' in l for l, g in zip(lines[1::2], 'mf')), lines)
        self.assertEqual((work / 'fit_f' / 'dyn_nodes.json').read_bytes(), (fit / 'dyn_nodes.json').read_bytes())

    def test_hl_uasset_roundtrip_and_anim_class(self):
        U = hl('uasset')
        src = hl_write(self.root / 'in dir' / 'DA_Upp.uasset', hl_piece_da('DA_Upp'))
        out = hl_run('uasset', src, self.root / 'rt.uasset').stdout
        self.assertIn('roundtrip uasset identical: True', out)
        self.assertIn('roundtrip uexp identical: True', out)
        before = U.Package(str(src))
        self.assertEqual([before.import_path(i) for i in (3, 4)], ['/Game/RiggedObjects/SK_Master', '/Game/RiggedObjects/SK_Master.SK_Master'])
        abp = '/Game/RiggedObjects/Characters/Human/Karin_F/ABP_Karin_F_Body'
        dst = self.root / 'out dir' / 'DA_Upp.uasset'
        dst.parent.mkdir()
        out = hl_run('da_animclass', src, dst, abp).stdout
        self.assertIn('export 1: DA_Upp cls=-2 outer=0', out)
        p = U.Package(str(dst))
        n = len(before.imports)
        self.assertEqual([p.import_path(n + i) for i in range(3)],
                         [abp, abp + '.ABP_Karin_F_Body_C', abp + '.Default__ABP_Karin_F_Body_C'])
        self.assertEqual([p.nstr(p.imports[n + i]['class_name']) for i in range(3)], ['Package', 'AnimBlueprintGeneratedClass', 'ABP_Karin_F_Body_C'])
        self.assertEqual(p.nstr(p.imports[n + 2]['class_package']), abp)
        # AnimClass ObjectProperty before the export's terminating None; the rest of the data is unchanged
        old = before.exports[0]['data']
        at = old.rindex(struct.pack('<ii', before.names.index('None'), 0) + bytes(4))
        tag = struct.pack('<6i', p.names.index('AnimClass'), 0, p.names.index('ObjectProperty'), 0, 4, 0) + b'\0' + struct.pack('<i', -(n + 2))
        self.assertEqual(p.exports[0]['data'], old[:at] + tag + old[at:])
        self.assertEqual(p.exports[1]['data'], before.exports[1]['data'])
        # the CDO joins export 1's SerializationBeforeCreate group; export 2's dependencies move along
        self.assertEqual(p.preload, [-5, -(n + 3), -2, -3, -1, -5])
        self.assertEqual((p.exports[0]['deps'], p.exports[1]['first_dep']), ([1, 0, 3, 1], 5))
        # header offsets: exports follow the new header, BulkDataStartOffset points at the package tag again
        ua, ue = dst.read_bytes(), dst.with_suffix('.uexp').read_bytes()
        self.assertEqual((p.exports[0]['offset'], p.exports[1]['offset']), (p.total_header, p.total_header + len(p.exports[0]['data'])))
        self.assertEqual(p.total_header, len(ua))
        self.assertEqual(p.bulk_start, len(ua) + len(ue) - 4)
        self.assertEqual(ue[-4:], struct.pack('<I', HL_TAG))
        # refused: data after None that is not the 4-byte tail, before anything is written; a non-legacy summary
        bad = hl_write(self.root / 'bad.uasset', hl_piece_da('DA_Bad', tail=bytes(8)))
        self.assertIn('unexpected export tail', hl_run('da_animclass', bad, self.root / 'bad_out.uasset', abp, ok=False).stderr)
        self.assertFalse((self.root / 'bad_out.uasset').exists())
        raw = bytearray(src.read_bytes()); struct.pack_into('<i', raw, 4, -4)
        (self.root / 'v4.uasset').write_bytes(raw); (self.root / 'v4.uexp').write_bytes(src.with_suffix('.uexp').read_bytes())
        with self.assertRaises(AssertionError):
            U.Package(str(self.root / 'v4.uasset'))

    def test_hl_outfit_hair_and_mi_patches(self):
        U = hl('uasset')
        ga = hl_write(self.root / 'ga in' / 'DA_GA_Outfit_072_F.uasset', hl_outfit_ga('DA_GA_Outfit_072_F'))
        before = U.Package(str(ga))
        # ga_slot_patch: Socks and Shoes point at the Lower piece; same size, .uasset untouched
        dst = self.root / 'DA_GA_slots.uasset'
        out = hl_run('ga_slot_patch', ga, dst, 1, 2, 3).stdout
        self.assertIn('CharacterPiece refs [-4, -6, -8, -10]', out)
        self.assertEqual(dst.read_bytes(), ga.read_bytes())
        after = U.Package(str(dst))
        old, new = before.exports[0]['data'], after.exports[0]['data']
        self.assertEqual(len(old), len(new))
        pat = struct.pack('<6ib', before.names.index('CharacterPiece'), 0, before.names.index('ObjectProperty'), 0, 4, 0, 0)
        refs = [struct.unpack_from('<i', new, i + len(pat))[0] for i in range(len(new)) if new.startswith(pat, i)]
        self.assertEqual(refs, [-4, -6, -6, -6])
        # ga_edit: drop entries; the map tag size, SerialSize and BulkDataStartOffset follow, Version stays
        dst = self.root / 'DA_GA_edit.uasset'
        out = hl_run('ga_edit', ga, dst, 'Socks', 'Shoes').stdout
        self.assertIn("entries ['Upper', 'Lower', 'Socks', 'Shoes']", out)
        edited = U.Package(str(dst))
        data = edited.exports[0]['data']
        removed = len(old) - len(data)
        self.assertEqual(removed, 45 + 74)                                # Socks (key, CharacterPiece, None) + Shoes (+ Variant)
        self.assertEqual(struct.unpack_from('<i', data, 16)[0], struct.unpack_from('<i', old, 16)[0] - removed)
        self.assertEqual(struct.unpack_from('<ii', data, 41), (0, 2))   # map value: nothing to remove, 2 entries
        self.assertEqual((data[:16], data[20:41]), (old[:16], old[20:41]))
        self.assertEqual(data[41:41 + 8 + 45 + 74], struct.pack('<ii', 0, 2) + old[49:49 + 45 + 74])   # Upper, Lower kept
        self.assertTrue(data.endswith(old[-41:]))                         # Version, None, tail
        self.assertEqual(edited.bulk_start, before.bulk_start - removed)
        self.assertEqual(len(dst.with_suffix('.uexp').read_bytes()), len(data) + 4)
        # hair_override_patch: every MeshOverrides[].Mesh -> DefaultMesh
        hair = hl_write(self.root / 'DA_Hair.uasset', hl_piece_da('DA_Hair'))
        out = hl_run('hair_override_patch', hair, self.root / 'DA_Hair_out.uasset').stdout
        self.assertEqual(out.count(' -> -5'), 2)
        p = U.Package(str(self.root / 'DA_Hair_out.uasset'))
        pat = struct.pack('<6ib', p.names.index('Mesh'), 0, p.names.index('ObjectProperty'), 0, 4, 0, 0)
        data = p.exports[0]['data']
        self.assertEqual([struct.unpack_from('<i', data, i + len(pat))[0] for i in range(len(data)) if data.startswith(pat, i)], [-5, -5])
        self.assertEqual(len(data), len(U.Package(str(hair)).exports[0]['data']))
        none = hl_write(self.root / 'DA_NoOverrides.uasset', hl_piece_da('DA_NoOverrides', meshes=('SK_Master',)))
        self.assertIn('no MeshOverrides', hl_run('hair_override_patch', none, self.root / 'none_out.uasset', ok=False).stderr)
        self.assertFalse((self.root / 'none_out.uasset').exists())
        # mi_clone: same-length replacements in the whole package, offsets and the trailing hash unchanged
        mi = hl_write(self.root / 'MI_HUM_M_Upp_DarkArtsDeluxe01.uasset', hl_mi('Upper_M/Jacket_DarkArtsDeluxe01', 'HUM_M_Upp_DarkArtsDeluxe01'))
        dst = self.root / 'MI_HUM_F_Upp_DarkArtsDeluxe01.uasset'
        out = hl_run('mi_clone', mi, dst, 'Upper_M/Jacket_DarkArtsDeluxe01=Upper_F/Jacket_DarkArtsDeluxe01',
                     'HUM_M_Upp_DarkArtsDeluxe01=HUM_F_Upp_DarkArtsDeluxe01').stdout
        self.assertEqual(out.splitlines(), ['.uasset Upper_M/Jacket_DarkArtsDeluxe01 x2 HUM_M_Upp_DarkArtsDeluxe01 x4',
                                            '.uexp Upper_M/Jacket_DarkArtsDeluxe01 x0 HUM_M_Upp_DarkArtsDeluxe01 x0'])
        p, q = U.Package(str(mi)), U.Package(str(dst))
        self.assertEqual(q.names, [n.replace('Upper_M/', 'Upper_F/').replace('HUM_M_', 'HUM_F_') for n in p.names])
        self.assertEqual((q.total_header, q.exports[0]['data']), (p.total_header, p.exports[0]['data']))
        self.assertEqual(dst.with_suffix('.uexp').read_bytes()[-24:-4], bytes(range(20)))
        err = hl_run('mi_clone', mi, self.root / 'MI_x.uasset', 'HUM_M_=HUM_FF_', ok=False).stderr
        self.assertIn('AssertionError', err)
        self.assertFalse((self.root / 'MI_x.uasset').exists())

    def test_hl_build_mod_dry_run_and_refusals(self):
        work = self.root / 'work dir'
        work.mkdir()
        tools = {'HL_BLENDER': self.root / 'no blender.exe', 'HL_UE_CMD': self.root / 'no ue.exe', 'HL_PROBE': self.root / 'no probe.exe',
                 'HL_RETOC': self.root / 'no retoc.exe', 'HL_PROJECT': self.root / 'no project'}
        # every missing setting is named before anything runs
        err = hl_run('build_mod', 'fit', 'pack', ok=False).stderr
        self.assertIn('set HL_WORK (--work), HL_BLENDER (--blender), HL_RETOC (--retoc)', err)
        self.assertIn('HL_PROJECT (--project), HL_PROBE (--probe)', hl_run('build_mod', '--work', work, 'assemble', ok=False).stderr)
        self.assertEqual(hl_run('build_mod', '--work', work, 'bake', ok=False).returncode, 2)
        self.assertEqual(hl_run('build_mod', '--work', work, '--genders', 'f x', 'params', ok=False).returncode, 2)
        # missing tools, hand-made inputs and unreplaced placeholders: refused before any stage starts
        (work / 'fit_f.json').write_bytes((hl_kit() / 'configs' / 'fit_f.json').read_bytes())
        env = dict({k: str(v) for k, v in tools.items()}, HL_WORK=str(work))
        err = hl_run('build_mod', '--genders', 'f', *HL_STAGES, env=env, ok=False).stderr
        for text in ('HL_BLENDER not found', 'HL_UE_CMD not found', 'HL_PROBE not found', 'HL_RETOC not found', 'no Phoenix.uproject',
                     'fit_f.json still has placeholders <HL_WORK> <KARIN_FBX>', 'ue_build_f.json',
                     'dyn.json', 'DA_HUM_F_Upp_DarkArtsDeluxe01_Master.uasset', 'DA_HUM_F_Hair_StuHair18_PrincessLong_Bangs1.uexp',
                     'MI_HUM_M_Hat_DarkArtsDeluxe01.uasset', 'DA_GA_Outfit_072_F.uasset'):
            self.assertIn(text, err)
        self.assertEqual(sorted(p.name for p in work.iterdir()), ['fit_f.json'])
        # dry run: the commands of every stage in order, nothing written; the pak name follows the genders
        (work / 'fit_f.json').write_text('{}', encoding='utf-8')
        out = hl_run('build_mod', '--genders', 'f', '--dry-run', *HL_STAGES, env=env).stdout
        self.assertEqual([l for l in out.splitlines() if l.startswith('===')], ['=== ' + s for s in HL_STAGES])
        scripts = hl_kit() / 'scripts'
        for text in (str(scripts / 'blender' / 'fit.py'), str(scripts / 'dyn_params.py'), str(scripts / 'blender' / 'export_fbx.py'),
                     '-script=' + ('"%s"' if os.name == 'nt' else '%s') % (scripts / 'ue' / 'ue_import.py'), '-run=cook -targetplatform=WindowsNoEditor -CookAll',
                     'patch', 'ABP_Karin_F_Body', 'ABP_Karin_F_Hair', 'HUM_M_Hat_DarkArtsDeluxe01=HUM_F_Hat_DarkArtsDeluxe01',
                     'to-zen --version UE4_27 mod_mf/legacy_hl mod_mf/out/zzz_KarinDarkArts_F_P.utoc', 'verify mod_mf/out/zzz_KarinDarkArts_F_P.utoc'):
            self.assertIn(text, out)
        self.assertNotIn('ABP_Karin_M_Hair', out)
        self.assertEqual(sorted(p.name for p in work.iterdir()), ['fit_f.json'])
        out = hl_run('build_mod', '--dry-run', 'assemble', 'pack', env=env).stdout
        self.assertIn('zzz_KarinDarkArts_MF_P.utoc', out)
        self.assertIn('ABP_Karin_M_Hair', out)
        self.assertLess(out.index('mod_m'), out.index('mod_f'))

    def test_hl_build_mod_stages_with_fake_tools(self):
        U = hl('uasset')
        work, project = self.root / 'work dir', self.root / 'ue project'
        project.mkdir()
        (project / 'Phoenix.uproject').write_text('{}', encoding='utf-8')
        fake = self.root / 'fake tool.py'
        fake.write_text(HL_FAKE_TOOL, encoding='utf-8')
        env = {'HL_WORK': str(work), 'HL_PROJECT': str(project), 'FAKE_LOG': str(self.root / 'calls.jsonl')}
        for tool, var in (('blender', 'HL_BLENDER'), ('ue', 'HL_UE_CMD'), ('probe', 'HL_PROBE'), ('retoc', 'HL_RETOC')):
            if os.name == 'nt':
                shim = self.root / f'fake {tool}.cmd'
                shim.write_text(f'@"{sys.executable}" -B "{fake}" {tool} %*\r\n', encoding='utf-8')
            else:
                shim = self.root / f'fake {tool}'
                shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" -B "{fake}" {tool} "$@"\n', encoding='utf-8')
                shim.chmod(0o755)
            env[var] = str(shim)
        human = 'Phoenix/Content/RiggedObjects/Characters/Human'
        cooked = {'f': ['Clothing/Upper_F/Jacket_DarkArtsDeluxe01/SK_HUM_F_Upp_DarkArtsDeluxe01_Master',
                        'Hair/Hair_F/STUHair13/SK_HUM_F_Hair_StuHair13_Loose_LowBun_Master',
                        'Hair/Hair_F/STUHair18/SK_HUM_F_Hair_STUHair18_PrincessLong_Bangs1_Master',
                        'Heads/AVA_YF_Head_Emily/SK_Young_F_Head_Emily_Master', 'Karin_F/ABP_Karin_F_Body'],
                  'm': ['Clothing/Upper_M/Jacket_DarkArtsDeluxe01/SK_HUM_M_Upp_DarkArtsDeluxe01_Master',
                        'Hair/Hair_M/StuHair03/SK_HUM_M_Hair_StuHair03_ShavedBob_Master', 'Karin_M/ABP_Karin_M_Body']}
        stubs = ['Clothing/Upper_F/Jacket_DarkArtsDeluxe01/Materials/MI_HUM_F_Upp_DarkArtsDeluxe01',
                 'Clothing/Upper_M/Jacket_DarkArtsDeluxe01/Materials/MI_HUM_M_Upp_DarkArtsDeluxe01']
        env['FAKE_COOKED'] = json.dumps(cooked['f'] + cooked['m'] + stubs)
        for g in 'mf':
            gu = g.upper()
            (work / f'fit_{g}').mkdir(parents=True)
            (work / f'fit_{g}' / 'skel_ext.json').write_text('{"bones": []}', encoding='utf-8')
            (work / f'fit_{g}.json').write_text('{"out_dir": "fit"}', encoding='utf-8')
            (work / f'ue_build_{g}.json').write_text(json.dumps({'fit_dir': f'fit_{g}', 'textures': [{'src': 'Skin_D.png'}], 'meshes': []}), encoding='utf-8')
            hl_write(work / 'dami' / f'DA_HUM_{gu}_Upp_DarkArtsDeluxe01_Master.uasset', hl_piece_da(f'DA_HUM_{gu}_Upp_DarkArtsDeluxe01_Master'))
            hl_write(work / 'ga_out2' / f'DA_GA_Outfit_072_{gu}.uasset', hl_outfit_ga(f'DA_GA_Outfit_072_{gu}'))
        for h in ('DA_HUM_F_Hair_StuHair13_Loose_LowBun_Master', 'DA_HUM_F_Hair_StuHair18_PrincessLong_Bangs1', 'DA_HUM_M_Hair_StuHair03_ShavedBob'):
            hl_write(work / 'hairda_out' / f'{h}.uasset', hl_piece_da(h))
        for mi in HL_MI:
            folder, token = mi.split(':')
            hl_write(work / 'dami' / f'MI_{token}.uasset', hl_mi(folder, token))
        out = hl_run('build_mod', 'fit', 'export', 'import', 'cook', 'assemble', 'pack', env=env).stdout
        lines = out.splitlines()
        shown = [l for l in lines if not l.startswith('+ ')]
        calls = [json.loads(l) for l in (self.root / 'calls.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual([c['tool'] for c in calls], ['blender'] * 4 + ['ue'] * 3 + ['probe'] * 2 + ['retoc'] * 2)
        self.assertTrue(all(c['skip_native'] == '1' for c in calls))
        # fit / export / import: only the build.sh grep lines, cut at 200 characters; HLK lines start at [HLK]
        self.assertEqual(shown[:5], ['=== fit', 'dynamic bones 95 chains [...]', 'part KarinBody verts 1 ' + 'x' * 177, 'head morphs 56 of 56',
                                     'dynamic bones 95 chains [...]'])
        self.assertEqual(calls[0]['args'][:4], ['-b', '--factory-startup', '--python', str(hl_kit() / 'scripts' / 'blender' / 'fit.py')])
        self.assertEqual(calls[0]['args'][4:], ['--', str(work.resolve() / 'fit_m.json')])
        self.assertEqual(calls[3]['args'], ['-b', str(work.resolve() / 'fit_f' / 'fit.blend'), '--python', str(hl_kit() / 'scripts' / 'blender' / 'export_fbx.py'),
                                            '--', str(work.resolve() / 'fit_f'), str(work.resolve() / 'fit_f.json')])
        self.assertIn('=== export\nEXPORTED KarinBody all bones\nEXPORTED Empty game bones only, 95 removed\nEXPORTED KarinBody', '\n'.join(shown))
        self.assertIn('=== import\n[HLK] karin skeleton rename True\n[HLK] ALL DONE\n[HLK] karin skeleton rename True', '\n'.join(shown))
        for c, g in zip(calls[4:6], 'mf'):
            self.assertEqual((c['script'], c['cwd']), ([str(hl_kit() / 'scripts' / 'ue' / 'ue_import.py')], str(project.resolve())))
            self.assertEqual(c['ue_build'], {'fit_dir': f'fit_{g}', 'textures': [], 'meshes': []})   # textures only with --textures
            self.assertEqual(c['args'][0], str(project.resolve() / 'Phoenix.uproject'))
        self.assertIn('cook rc=0 errors=1', shown)
        self.assertIn('LogCook: Error: synthetic', (work / 'cook.log').read_text(encoding='utf-8'))
        # assemble: per-gender cooked files (no stub Materials), the GA DA is in the tree when the probe patches it
        for c, g in zip(calls[7:9], 'mf'):
            self.assertEqual(c['args'], ['patch', str(work.resolve() / f'mod_{g}' / 'legacy'), str(work.resolve() / f'mod_{g}' / 'legacy_hl'),
                                         str(work.resolve() / f'fit_{g}' / 'skel_ext.json')])
            want = sorted([f'{human}/{rel}{ext}' for rel in cooked[g] for ext in ('.uasset', '.uexp')]
                          + [f'Phoenix/Content/Data/GearAppearances/Outfit/DA_GA_Outfit_072_{g.upper()}{ext}' for ext in ('.uasset', '.uexp')])
            self.assertEqual(c['inputs'], want)
        self.assertEqual(shown.count('      2 WARN not a clean UE4.27 mesh'), 2)
        self.assertEqual(shown.count('      1 verify ok (3 meshes)'), 2)
        f_hl = work / 'mod_f' / 'legacy_hl' / human
        for path, abp in ((work / 'mod_m' / 'legacy_hl' / human / 'Clothing/Upper_M/Jacket_DarkArtsDeluxe01/DA_HUM_M_Upp_DarkArtsDeluxe01_Master.uasset', 'Karin_M/ABP_Karin_M_Body'),
                          (work / 'mod_m' / 'legacy_hl' / human / 'Hair/Hair_M/StuHair03/DA_HUM_M_Hair_StuHair03_ShavedBob.uasset', 'Karin_M/ABP_Karin_M_Hair'),
                          (f_hl / 'Clothing/Upper_F/Jacket_DarkArtsDeluxe01/DA_HUM_F_Upp_DarkArtsDeluxe01_Master.uasset', 'Karin_F/ABP_Karin_F_Body'),
                          (f_hl / 'Hair/Hair_F/STUHair13/DA_HUM_F_Hair_StuHair13_Loose_LowBun_Master.uasset', 'Karin_F/ABP_Karin_F_Hair'),
                          (f_hl / 'Hair/Hair_F/STUHair18/DA_HUM_F_Hair_StuHair18_PrincessLong_Bangs1.uasset', 'Karin_F/ABP_Karin_F_Hair')):
            p = U.Package(str(path))
            self.assertIn(f'/Game/RiggedObjects/Characters/Human/{abp}', [p.import_path(i) for i in range(len(p.imports))], path)
            self.assertIn('AnimClass', p.names)
        for mi in HL_MI:
            folder, token = mi.split(':')
            ffolder, ftoken = folder.replace('_M/', '_F/'), token.replace('HUM_M_', 'HUM_F_')
            names = U.Package(str(f_hl / 'Clothing' / ffolder / 'Materials' / f'MI_{ftoken}.uasset')).names
            self.assertIn(f'/Game/RiggedObjects/Characters/Human/Clothing/{ffolder}/Materials/MI_{ftoken}', names)
            self.assertFalse([n for n in names if 'HUM_M_' in n or '_M/' in n])
            self.assertIn(f'.uasset {folder} x2 {token} x4 .uexp {folder} x0 {token} x0 ', shown)
        self.assertFalse(list((work / 'mod_m').rglob('MI_*')))
        self.assertIn('m files: 6', shown)    # cooked 3, GA, Upper DA, hair DA
        self.assertIn('f files: 14', shown)   # cooked 5, GA, Upper DA, 2 hair DAs, 5 MI clones
        # pack: both trees merged, retoc to-zen + verify from the work folder, the three container files in the tar.xz
        self.assertEqual([c['args'] for c in calls[9:]], [['to-zen', '--version', 'UE4_27', 'mod_mf/legacy_hl', 'mod_mf/out/zzz_KarinDarkArts_MF_P.utoc'],
                                                          ['verify', 'mod_mf/out/zzz_KarinDarkArts_MF_P.utoc']])
        self.assertEqual(calls[9]['cwd'], str(work.resolve()))
        self.assertEqual(len(calls[9]['files']), 2 * (6 + 14))     # .uasset + .uexp of both trees
        import hashlib
        import tarfile
        xz = work / 'mod_mf' / 'KarinDarkArts.tar.xz'
        with tarfile.open(xz) as t:
            self.assertEqual(t.getnames(), [f'zzz_KarinDarkArts_MF_P.{e}' for e in ('pak', 'ucas', 'utoc')])
            self.assertEqual(t.extractfile('zzz_KarinDarkArts_MF_P.ucas').read(), (work / 'mod_mf' / 'out' / 'zzz_KarinDarkArts_MF_P.ucas').read_bytes())
        self.assertEqual(shown[-3:], ['wrote container', 'verified', 'xz %d sha256 %s' % (xz.stat().st_size, hashlib.sha256(xz.read_bytes()).hexdigest()[:16])])
        # a failing tool stops the build with its exit status
        bad = self.root / ('bad retoc.cmd' if os.name == 'nt' else 'bad retoc')
        bad.write_text('@exit /b 3\r\n' if os.name == 'nt' else '#!/bin/sh\nexit 3\n', encoding='utf-8')
        if os.name != 'nt':
            bad.chmod(0o755)
        self.assertIn('exited with 3', hl_run('build_mod', 'pack', env=dict(env, HL_RETOC=str(bad)), ok=False).stderr)

    def test_hl_provenance_and_portability(self):
        import hashlib
        import re
        kit = hl_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/hogwarts-legacy/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/hogwarts-legacy/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith('Mods/霍格沃茨之遗/Karin_Original/tools/'), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/hogwarts-legacy/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths, LF only, no written-in sys.path entry; configs use only the documented placeholders
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotIn(b'\r', data, rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
        for cfg in (kit / 'configs').glob('*.json'):
            self.assertLessEqual(set(re.findall(r'<[A-Z][A-Z0-9_]*>', cfg.read_text(encoding='utf-8'))), {'<HL_WORK>', '<KARIN_FBX>'}, cfg.name)
        # not bundled: the shell driver, the remote-machine helpers and the virtual pad tool
        self.assertFalse([p for p in kit.rglob('*') if p.suffix in ('.sh', '.exe', '.dll', '.patch') or 'remote' in p.parts or 'vpad' in p.name.lower()])


DS2_KIT = KITS / 'death-stranding-2'
DS2_DEPS = ('numpy', 'scipy', 'PIL', 'lz4')
DS2_STDLIB_SCRIPTS = {'make_links'}


def ds2_missing(script=None):
    if script in DS2_STDLIB_SCRIPTS:
        return []
    return [m for m in DS2_DEPS if importlib.util.find_spec(m) is None]


def ds2_kit():
    if not DS2_KIT.is_dir():
        raise unittest.SkipTest('death-stranding-2 is not included in this single-game export')
    return DS2_KIT


def ds2(name):
    ds2_kit()
    if ds2_missing():
        raise unittest.SkipTest('pip install -r portable-kits/death-stranding-2/requirements.txt (missing '
                                + ', '.join(ds2_missing()) + ')')
    return module('death-stranding-2', name)


def ds2_crc32c(data):
    """Decima string checksum: CRC32C, initial value 0, no final xor"""
    c = 0
    for x in data:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ (0x82F63B78 if c & 1 else 0)
    return c


def ds2_graph(groups, files, locators, spans, type_hashes, type_index, subgroups, link_size, tail=b'\x07' * 12):
    """synthetic streaming_graph.core with the release installer's layout: groups are dicts with GroupID, NumObjects,
    GroupSize and the twelve uint32 starts / counts; files are names; locators / spans plain tuples"""
    o = bytearray(16) + b'\x01'
    o += struct.pack('<I', len(type_hashes)) + b''.join(struct.pack('<Q', h) for h in type_hashes)
    tt = struct.pack('<5i', 0, 2, len(type_index), len(type_index), 1) + struct.pack(f'<{len(type_index)}H', *type_index)
    o += struct.pack('<I', len(tt)) + tt
    o += struct.pack('<Qi', len(files) - 1, link_size)
    o += struct.pack('<I', len(locators)) + b''.join(struct.pack('<Q', (off << 24) | fi) for fi, off in locators)
    o += struct.pack('<I', 2) + struct.pack('<2I', 5, 6)                                   # ArrayTable
    o += struct.pack('<I', len(spans)) + b''.join(struct.pack('<Iii', *s) for s in spans)
    keys = ('SubGroupStart', 'SubGroupCount', 'RootStart', 'RootCount', 'SpanStart', 'SpanCount', 'TypeStart',
            'TypeCount', 'LinkStart', 'LinkSize', 'LocatorStart', 'LocatorCount')
    o += struct.pack('<I', len(groups))
    for g in groups:
        o += struct.pack('<iiq', g['GroupID'], g['NumObjects'], g['GroupSize'])
        o += struct.pack('<12I', *(g.get(k, 0) for k in keys)) + struct.pack('<I', 0)
    o += struct.pack('<I', len(subgroups)) + b''.join(struct.pack('<I', s) for s in subgroups)
    o += struct.pack('<I', 0) + struct.pack('<I', 0)                                       # RootUUIDs, RootIndices
    o += struct.pack('<I', len(files))
    for f in files:
        b = f.encode()
        o += struct.pack('<II', len(b), ds2_crc32c(b)) + b
    o += struct.pack('<I', len(files)) + b''.join(struct.pack('<I', 0) for _ in files)    # PackFileOffsets
    o += struct.pack('<I', len(files)) + b''.join(struct.pack('<II', 1, 4) if f.endswith('.core.stream')
                                                  else struct.pack('<I', 0) for f in files)
    o += tail
    return struct.pack('<QI', 0x929D7AF6A30CD1C5, len(o)) + bytes(o) + bytes(4)


def ds2_read_graph(data):
    """the fields the installer touches, read back independently"""
    p = 12 + 17
    n = struct.unpack_from('<I', data, p)[0]; p += 4 + 8 * n
    n = struct.unpack_from('<I', data, p)[0]; p += 4 + n
    p += 12
    n = struct.unpack_from('<I', data, p)[0]
    locs = [struct.unpack_from('<Q', data, p + 4 + 8 * i)[0] for i in range(n)]; p += 4 + 8 * n
    n = struct.unpack_from('<I', data, p)[0]; p += 4 + 4 * n
    n = struct.unpack_from('<I', data, p)[0]
    spans = [struct.unpack_from('<Iii', data, p + 4 + 12 * i) for i in range(n)]; p += 4 + 12 * n
    n = struct.unpack_from('<I', data, p)[0]; p += 4 + 68 * n
    n = struct.unpack_from('<I', data, p)[0]; p += 4 + 4 * n
    p += 8
    files = []
    n = struct.unpack_from('<I', data, p)[0]; p += 4
    for _ in range(n):
        ln, crc = struct.unpack_from('<II', data, p)
        files.append((data[p + 8:p + 8 + ln].decode(), crc)); p += 8 + ln
    def arrays():
        nonlocal p
        out = []
        n = struct.unpack_from('<I', data, p)[0]; p += 4
        for _ in range(n):
            m = struct.unpack_from('<I', data, p)[0]
            out.append(list(struct.unpack_from(f'<{m}i', data, p + 4))); p += 4 + 4 * m
        return out
    pfo, pfl = arrays(), arrays()
    return dict(size=struct.unpack_from('<I', data, 8)[0], locs=locs, spans=spans, files=files, pfo=pfo, pfl=pfl,
                tail=data[p:])


class DeathStranding2Tools(unittest.TestCase):
    """Link records, the UITexture extra data, stream-only collapse jobs, the project's link-table versions, the
    machine-path variables and the release installer (on a synthetic streaming graph) on synthetic data. The builder,
    the core patcher and the importer / packer steps need the game, id-daemon's tools and Odradek's type tables."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding death stranding 2 ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    def env(self, **set_):
        e = {k: v for k, v in os.environ.items() if not k.startswith('DS2_')}
        e.update({k: str(v) for k, v in set_.items()})
        return e

    def test_ds2_link_records_roundtrip(self):
        graph = ds2('graph')
        recs = [((None, 5), 1), ((None, 8191), 2), ((None, 8192), 3), ((3, 82), 2), ((50107, 0), 4), ((40, 0), 2)]
        buf = b''.join(graph.encode_link(*r) for r, _ in recs)
        self.assertEqual([len(graph.encode_link(*r)) for r, _ in recs], [n for _, n in recs])
        g = graph.Graph.__new__(graph.Graph)
        g._links, g.groups = buf, [{'LinkStart': 0}]
        self.assertEqual(list(g.links(0)), [r for r, _ in recs])
        # padded records (relink keeps the byte length): zero-valued leading groups decode to the same value
        padded = graph.encode_link(None, 82, length=3) + graph.encode_link(3, 82, length=4) + graph.encode_link(None, 5, length=2)
        g._links = padded
        self.assertEqual(list(g.links(0, with_pos=True)), [(None, 82, 0, 3), (3, 82, 3, 7), (None, 5, 7, 9)])
        with self.assertRaises(ValueError):
            graph.encode_link(None, 8192, length=2)                 # a 2-byte local record holds 13 bits only
        self.assertEqual(ds2('ds2rtti').type_hash('StreamingGraphResource'), 0x929D7AF6A30CD1C5)

    def test_ds2_ui_texture_extra_data(self):
        rtti = ds2('ds2rtti')
        def info(n):
            body = struct.pack('<hHHHBBBBBBBB', 0, 1024, 32, 0, 1, 0x4B, 0, 1, 0, 0xA9, 0xFF, 0) + bytes(range(16))
            return body + struct.pack('<4i', 12 + n, n, 0, 0) + bytes(n)
        small = info(16)
        buf = b'\x00' + struct.pack('<ii', len(small), 0) + small + b'NEXT'
        r = rtti.Reader(buf); obj = {}
        rtti.EXTRA['UITexture'](None, r, obj)
        self.assertEqual((obj['Unk00'], obj['BigTexture'], r.pos), (0, None, len(buf) - 4))
        self.assertEqual((obj['SmallTexture']['Header']['Width'], len(obj['SmallTexture']['Data']['EmbeddedData'])), (1024, 16))
        self.assertNotIn('UITexture', rtti.UNSUPPORTED_EXTRA)
        bad = b'\x00' + struct.pack('<ii', len(small) - 1, 0) + small
        with self.assertRaises(AssertionError):
            rtti.EXTRA['UITexture'](None, rtti.Reader(bad), {})

    def test_ds2_stream_only_collapse_jobs(self):
        H = ds2('ds2ascii')
        exp, sk, out = self.root / 'export g', self.root / 'skeletons', self.root / 'collapse'
        (exp / 'lod0').mkdir(parents=True); sk.mkdir()
        bones = [dict(name='Root', parent=-1, pos=[0, 0, 0], quat=[0, 0, 0, 1]),
                 dict(name='Head', parent=0, pos=[0, 0, 1.6], quat=[0, 0, 0, 1])]
        (sk / 'ABCD_skel_0.ascii').write_text('2\nRoot\n-1\n0 0 0 0 0 0 1\nHead\n0\n0 0 1.6 0 0 0 1\n', encoding='utf-8')
        def sub(name, n, z):
            pos = [[0.1 * k, 0.02 * k, z + 0.01 * k] for k in range(n)]
            return dict(name=name, nuv=2, textures=[('t', 0)], pos=pos, nrm=[[0, 0, 1]] * n, col=[[255] * 4] * n,
                        uv=[[[0.1, 0.2]] * n, [[0.5, 0.5]] * n], bi=[[1, 0, 0, 0]] * n,
                        bw=[[0.7, 0.3, 0, 0] if k % 2 else [1.0, 0, 0, 0] for k in range(n)],
                        faces=[[k, k + 1, k + 2] for k in range(n - 2)])
        H.write(exp / 'lod0' / 'ABCD_0.ascii', [sub('mesh_7_sm_0_material_a', 5, 1.5), sub('mesh_7_sm_1_material_b', 4, 1.7)])
        (exp / 'lod0' / 'export.log').write_text('Mesh 7 with skeleton ABCD 0 bones 2\n', encoding='utf-8')
        cli('death-stranding-2', 'gen_collapse', out, sk, f'{exp}:abcd:123', '--stream-only')
        jobs = json.loads((out / 'jobs.json').read_text())
        self.assertEqual(len(jobs), 1)
        j = jobs[0]
        self.assertEqual((j['gid'], j['group'], j['lod'], j['mesh'], j['skel'], j['verts'], j['stream_only']),
                         (123, 'abcd', 0, 7, 'ABCD_skel_0.ascii', [5, 4], True))
        self.assertEqual(sorted(j['prims']), ['0', '1'])
        _, meshes = H.read_meshes(j['ascii'], has_skeleton=True)
        for m, n, nf in zip(meshes, (5, 4), (3, 2)):
            self.assertEqual((len(m['pos']), len(m['faces'])), (n, nf))                     # counts kept
            self.assertEqual(len({tuple(p) for p in m['pos'].round(6)}), 1)                 # one point
            self.assertEqual({tuple(w) for w in m['bw']}, {(1.0, 0.0, 0.0, 0.0)})            # one joint, full weight
        # without --stream-only the jobs carry no flag
        cli('death-stranding-2', 'gen_collapse', self.root / 'c2', sk, f'{exp}:abcd:123')
        self.assertNotIn('stream_only', json.loads((self.root / 'c2' / 'jobs.json').read_text())[0])

    def test_ds2_make_links_versions(self):
        ds2_kit()
        def triples(v):
            words = cli('death-stranding-2', 'make_links', v, '--print').stdout.split()
            self.assertEqual(len(words) % 3, 0)
            return [tuple(words[i:i + 3]) for i in range(0, len(words), 3)]
        v10, v13, v13f, v11, v12 = (triples(v) for v in ('v10', 'v13', 'v13f', 'v11', 'v12'))
        self.assertEqual((len(v10), len(v13), len(v13f), len(v11), len(v12)), (121, 122, 123, 149, 180))
        for n in (0, 2, 4, 5, 6, 7):
            self.assertIn(('31123:279', f'VariantDefs.Variant#{n}', '50107:0'), v13)
        self.assertNotIn(('31123:279', 'VariantDefs.Variant#8', '50107:0'), v13)        # the 3-byte DeadbodyBag record
        self.assertIn(('50108:43', 'MeshResource', '50108:595'), v13)
        self.assertNotIn(('50108:43', 'MeshResource', '50108:595'), v13f)
        self.assertEqual(set(v13f) - set(v13), {('50120:1', 'RuntimeMeshes.Mesh#0', '50120:186'),
                                                ('50120:1', 'RuntimeMeshes.Mesh#1', '50120:186')})
        self.assertEqual(set(v13) - set(v10), {('31123:32822', 'TextureSet', '67704:0')})
        self.assertIn(('50110:166', '@74406:0', '75978:0'), v11)
        self.assertNotIn(('50110:166', '@74406:0', '75978:0'), v13)
        self.assertIn(('31123:47608', '@79289:0', '75978:0'), v12)
        # v14f: the expression build's face materials drop Sam's sunburn alpha; v14 (no face) is v13
        v14, v14f = triples('v14'), triples('v14f')
        self.assertEqual(v14, v13)
        self.assertEqual(len(v14f), 128)
        self.assertEqual(set(v14f) - set(v13f), {(f'50120:{e}', '@67648:9', '75978:0') for e in (51, 89, 91, 176, 183)})
        process = subprocess.run([sys.executable, '-B', str(DS2_KIT / 'scripts' / 'make_links.py'), 'v13'],
                                 capture_output=True, text=True, env=self.env())
        self.assertNotEqual(process.returncode, 0)
        self.assertIn('DS2_MODDING', process.stdout + process.stderr)

    def test_ds2_machine_path_variables(self):
        ds2('graph')
        scripts = DS2_KIT / 'scripts'
        def run(name, *args, **env):
            return subprocess.run([sys.executable, '-B', str(scripts / f'{name}.py'), *map(str, args)],
                                  capture_output=True, text=True, env=self.env(**env))
        for name, args, var in (('group_keys', ('50108',), 'DS2_GAME_DIR'), ('relink', (self.root / 'l.stream',), 'DS2_GAME_DIR'),
                                ('rigdec', (), 'DS2_MODDING'), ('hair_used', (), 'DS2_MODDING'),
                                ('make_release', (self.root, self.root / 'r', 't'), 'DS2_MODDING')):
            p = run(name, *args)
            self.assertNotEqual(p.returncode, 0, name)
            self.assertIn(var, p.stdout + p.stderr, name)
        self.assertFalse((self.root / 'l.stream').exists())
        self.assertFalse((self.root / 'r').exists())
        # DS2_TYPES_DIR picks the type tables; the clean root redirect needs DS2_MODDING\clean to exist
        probe = ('import graph, sys; print(graph.TYPES_DIR); print(graph.VANILLA_ROOT); print(graph.game_root())')
        p = subprocess.run([sys.executable, '-B', '-c', probe], cwd=scripts, capture_output=True, text=True,
                           env=self.env(DS2_TYPES_DIR=self.root / 'types', DS2_MODDING=self.root, DS2_GAME_DIR=self.root / 'game'))
        self.assertEqual(p.stdout.split('\n')[:3], [str(self.root / 'types'), str(self.root / 'clean'), str(self.root / 'game')], p.stderr)

    def test_ds2_release_installer_patch_uninstall_and_refusal(self):
        import hashlib
        import shutil
        ds2_kit()
        shell = shutil.which('powershell') or shutil.which('pwsh')
        if not shell:
            self.skipTest('needs Windows PowerShell or pwsh')
        files = ['cache:package/package.00.00.core', 'cache:package/package.01.00.core.stream',
                 'cache:package/package.18.00.core.stream', 'cache:package/streaming_links.stream']
        hashes = [0x1111, 0x2222, 0x3333, 0x4444]
        links = bytearray(range(64))
        groups = [dict(GroupID=100, NumObjects=3, GroupSize=500, SpanStart=0, SpanCount=2, TypeStart=0, TypeCount=3,
                       LinkStart=0, LinkSize=16, LocatorStart=0, LocatorCount=3, SubGroupStart=0, SubGroupCount=1),
                  dict(GroupID=200, NumObjects=2, GroupSize=1 << 33, SpanStart=2, SpanCount=1, TypeStart=3, TypeCount=2,
                       LinkStart=16, LinkSize=8, LocatorStart=3, LocatorCount=1, SubGroupStart=1, SubGroupCount=0),
                  dict(GroupID=300, NumObjects=1, GroupSize=40, SpanStart=3, SpanCount=1, TypeStart=5, TypeCount=1,
                       LinkStart=24, LinkSize=40, LocatorStart=4, LocatorCount=1, SubGroupStart=1, SubGroupCount=2)]
        type_index = [0, 2, 3, 1, 1, 2]
        subgroups = [300, 100, 200]
        spans = [(0, 100, 0), (1, 120, 4096), (1, 60, 8192), (0, 40, 100)]
        locs = [(1, 512), (1, 1024), (2, 77), (1, 2048), (1, 4096)]
        graph = ds2_graph(groups, files, locs, spans, hashes, type_index, subgroups, len(links))
        game = self.root / 'game dir'
        pkg = game / 'LocalCacheWinGame' / 'package'
        pkg.mkdir(parents=True)
        (pkg / 'streaming_graph.core').write_bytes(graph)
        (pkg / 'streaming_links.stream').write_bytes(bytes(links))
        mod = self.root / 'release kit'
        (mod / 'NoExpression').mkdir(parents=True)
        shutil.copyfile(DS2_KIT / 'scripts' / 'release' / 'install.ps1', mod / 'install.ps1')
        archive = bytes(range(256)) * 40
        (mod / 'NoExpression' / 'karin.core.stream').write_bytes(archive)
        def fingerprint(g, sub):
            th = b''.join(struct.pack('<Q', hashes[type_index[g['TypeStart'] + i]]) for i in range(g['TypeCount']))
            return dict(NumObjects=g['NumObjects'], GroupSize=g['GroupSize'], SubGroupCount=g['SubGroupCount'],
                        SpanCount=g['SpanCount'], TypeCount=g['TypeCount'], LinkSize=g['LinkSize'],
                        LocatorCount=g['LocatorCount'], types_sha1=hashlib.sha1(th).hexdigest(), subgroups=sub,
                        links_sha1=hashlib.sha1(bytes(links[g['LinkStart']:g['LinkStart'] + g['LinkSize']])).hexdigest())
        manifest = dict(format=1, title='synthetic', built_from_exe='1.0.48.0', graph_type_hash='929D7AF6A30CD1C5',
                        archive=dict(file='karin.core.stream', size=len(archive), sha256=hashlib.sha256(archive).hexdigest().upper()),
                        groups=[dict(gid=100, check=fingerprint(groups[0], [300]),
                                     spans=[dict(k=1, vanilla_length=120, offset=262144, length=130)],
                                     locators=[dict(k=0, offset=393216), dict(k=2, offset=400000)],
                                     link_edits=[dict(rel=4, old=bytes(links[4:6]).hex(), new='8152')]),
                                dict(gid=300, check=fingerprint(groups[2], [100, 200]), spans=[], locators=[],
                                     link_edits=[dict(rel=10, old=bytes(links[34:35]).hex(), new='7f')])])
        (mod / 'NoExpression' / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        def install(*args):
            return subprocess.run([shell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(mod / 'install.ps1'),
                                   *args, '-GameDir', str(game)], capture_output=True, text=True, errors='replace',
                                  timeout=120)
        p = install('-Variant', 'NoExpression')
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        new = (pkg / 'streaming_graph.core').read_bytes()
        r = ds2_read_graph(new)
        self.assertEqual(r['size'], len(new) - 16)                                         # object, then 4 zero bytes
        self.assertEqual(r['files'][:4], [(f, ds2_crc32c(f.encode())) for f in files])
        self.assertEqual(r['files'][4], ('cache:package/package.99.00.core.stream', ds2_crc32c(b'cache:package/package.99.00.core.stream')))
        self.assertEqual((r['pfo'][4], r['pfl'][4], r['pfl'][1], r['pfl'][0]), ([], [4], [4], []))
        self.assertEqual(r['tail'], b'\x07' * 12 + bytes(4))
        self.assertEqual(r['spans'], [spans[0], (4, 130, 262144), spans[2], spans[3]])
        self.assertEqual(r['locs'], [(393216 << 24) | 4, (1024 << 24) | 1, (400000 << 24) | 4, (2048 << 24) | 1, (4096 << 24) | 1])
        ln = (pkg / 'streaming_links.stream').read_bytes()
        expect = bytearray(links); expect[4:6] = b'\x81\x52'; expect[34] = 0x7F
        self.assertEqual(ln, bytes(expect))
        self.assertEqual((pkg / 'package.99.00.core.stream').read_bytes(), archive)
        state = json.loads((game / 'KarinMod_backup' / 'state.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(state['installed_graph'], hashlib.sha256(new).hexdigest().upper())
        # installing again first uninstalls the old copy
        self.assertEqual(install('-Variant', 'NoExpression').returncode, 0)
        self.assertEqual((pkg / 'streaming_graph.core').read_bytes(), new)
        p = install('-Uninstall')
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(((pkg / 'streaming_graph.core').read_bytes(), (pkg / 'streaming_links.stream').read_bytes()), (graph, bytes(links)))
        self.assertFalse((pkg / 'package.99.00.core.stream').exists() or (game / 'KarinMod_backup').exists())
        # a copy whose touched group differs (one link byte of group 300): nothing is written
        changed = bytearray(links); changed[40] ^= 1
        (pkg / 'streaming_links.stream').write_bytes(bytes(changed))
        p = install('-Variant', 'NoExpression')
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn('300', p.stdout)
        self.assertEqual(((pkg / 'streaming_graph.core').read_bytes(), (pkg / 'streaming_links.stream').read_bytes()), (graph, bytes(changed)))
        self.assertFalse((pkg / 'package.99.00.core.stream').exists() or (game / 'KarinMod_backup').exists())

    def test_ds2_port_merge_span_and_group_records(self):
        pr = ds2('port_release')
        v0 = bytes(range(32))
        v1 = bytearray(v0); v1[3:5] = b'\xf3\xf4'; v1[10] = 0xFA; v1[20] = 0xE0               # the game update
        m = bytearray(v0); m[10] = 0x77; m[12] = 0x66                                       # the mod (10: both)
        runs, changed, conflicts = pr.merge_span(v0, bytes(v1), bytes(m), base=1000)
        self.assertEqual([(o, bytes(b)) for o, b in runs], [(1003, b'\xf3\xf4'), (1020, b'\xe0')])
        self.assertEqual((changed, conflicts), (4, 1))
        self.assertEqual(pr.merge_span(v0, v0, bytes(m)), ([], 0, 0))
        with self.assertRaises(ValueError):
            pr.merge_span(v0, bytes(v1), bytes(m[:-1]))
        # Graph.links runs on into the next group's records; group_records stops at the group's LinkSize
        graph, mg = ds2('graph'), ds2('mapgroups')
        g = graph.Graph.__new__(graph.Graph)
        a, b = graph.encode_link(None, 5) + graph.encode_link(3, 82), graph.encode_link(None, 7)
        g._links, g.groups = a + b, [{'LinkStart': 0, 'LinkSize': len(a)}, {'LinkStart': len(a), 'LinkSize': len(b)}]
        self.assertEqual([r[:2] for r in mg.group_records(g, 0)], [(None, 5), (3, 82)])
        self.assertEqual([r[:2] for r in mg.group_records(g, 1)], [(None, 7)])
        self.assertEqual(len(list(g.links(0))), 3)

    def test_ds2_port_group_mapping(self):
        import hashlib
        mg = ds2('mapgroups')

        class Build:
            """the parts of graph.Graph that build_map reads"""
            def __init__(self, groups, roots, data, subs):
                self.groups, self.data, self.subs = groups, data, subs
                self.res = dict(TypeTableData=bytes(20) + struct.pack('<2H', 0, 1), TypeHashes=[0xA, 0xB], RootUUIDs=roots)
                self.group_by_id = {x['GroupID']: i for i, x in enumerate(groups)}
            def group_spans(self, gi): return [(gi, 0, len(self.data[gi]))]
            def read_file(self, fi, off, ln): return self.data[fi]
            def subgroups(self, gi): return self.subs.get(gi, [])

        def grp(gid, n, size, ts, tc, rs, rc):
            return dict(GroupID=gid, NumObjects=n, GroupSize=size, TypeStart=ts, TypeCount=tc, RootStart=rs, RootCount=rc)
        old = Build([grp(10, 3, 100, 0, 2, 0, 1), grp(11, 1, 40, 1, 1, 1, 1), grp(12, 1, 8, 1, 1, 2, 0), grp(13, 1, 8, 1, 1, 2, 0)],
                    ['u1', 'u2'], [b'a', b'b', b'cccccccc', b'dddddddd'], {0: [2]})
        # the new build: IDs moved, group 11's root UUID changed, the two look-alike groups listed the other way round
        new = Build([grp(20, 1, 8, 1, 1, 2, 0), grp(15, 3, 100, 0, 2, 0, 1), grp(16, 1, 40, 1, 1, 1, 1), grp(19, 1, 8, 1, 1, 2, 0)],
                    ['u1', 'u9'], [b'dddddddd', b'a', b'b', b'cccccccc'], {1: [3]})
        gmap, how, pending = mg.build_map(old, new, [0, 1, 2, 3], None)
        self.assertEqual((gmap, pending), ({0: 1, 1: 2, 2: 3, 3: 0}, []))
        self.assertEqual((how[0], how[1], how[2]), ('unique key', 'key without roots', 'core data'))
        # the old build's files gone: its data comes from the collected report's per-span SHA-1s
        old.data = {}
        old.read_file = lambda *a: (_ for _ in ()).throw(OSError('gone'))
        known = {12: (hashlib.sha1(b'cccccccc').hexdigest(),), 13: (hashlib.sha1(b'dddddddd').hexdigest(),)}
        self.assertEqual(mg.build_map(old, new, [2, 3], known)[0], {2: 3, 3: 0})

    def test_ds2_release_installer_picks_the_ported_manifest(self):
        import hashlib
        import shutil
        ds2_kit()
        shell = shutil.which('powershell') or shutil.which('pwsh')
        if not shell:
            self.skipTest('needs Windows PowerShell or pwsh')
        files = ['cache:package/package.00.00.core', 'cache:package/package.01.00.core.stream',
                 'cache:package/streaming_links.stream']
        hashes = [0x1111, 0x2222, 0x3333]
        links = bytearray(range(40))
        # a later build: the mod's group 100 (subgroup 300) is now 105 (305), with a new group 102 in between
        groups = [dict(GroupID=105, NumObjects=3, GroupSize=500, SpanStart=0, SpanCount=1, TypeStart=0, TypeCount=2,
                       LinkStart=0, LinkSize=16, LocatorStart=0, LocatorCount=1, SubGroupStart=0, SubGroupCount=1),
                  dict(GroupID=102, NumObjects=1, GroupSize=10, SpanStart=1, SpanCount=1, TypeStart=2, TypeCount=1,
                       LinkStart=16, LinkSize=8, LocatorStart=1, SubGroupStart=1),
                  dict(GroupID=305, NumObjects=1, GroupSize=40, SpanStart=2, SpanCount=1, TypeStart=2, TypeCount=1,
                       LinkStart=24, LinkSize=16, LocatorStart=1, SubGroupStart=1)]
        type_index = [0, 1, 2]
        graph = ds2_graph(groups, files, [(1, 512)], [(0, 100, 0), (0, 10, 200), (0, 40, 300)], hashes, type_index,
                          [305], len(links))
        game = self.root / 'game dir'
        pkg = game / 'LocalCacheWinGame' / 'package'
        pkg.mkdir(parents=True)
        (pkg / 'streaming_graph.core').write_bytes(graph)
        (pkg / 'streaming_links.stream').write_bytes(bytes(links))
        mod = self.root / 'release kit'
        (mod / 'Expression').mkdir(parents=True)
        shutil.copyfile(DS2_KIT / 'scripts' / 'release' / 'install.ps1', mod / 'install.ps1')
        archive = bytes(range(256)) * 16
        (mod / 'Expression' / 'karin.core.stream').write_bytes(archive)
        g = groups[0]
        th = b''.join(struct.pack('<Q', hashes[type_index[g['TypeStart'] + i]]) for i in range(g['TypeCount']))
        check = dict(NumObjects=3, GroupSize=500, SubGroupCount=1, SpanCount=1, TypeCount=2, LinkSize=16, LocatorCount=1,
                     types_sha1=hashlib.sha1(th).hexdigest(), subgroups=[305],
                     links_sha1=hashlib.sha1(bytes(links[0:16])).hexdigest())
        arch = dict(file='karin.core.stream', size=len(archive), sha256=hashlib.sha256(archive).hexdigest().upper())
        made = dict(format=1, title='synthetic', built_from_exe='1.0.48.0', graph_type_hash='929D7AF6A30CD1C5',
                    archive=arch, groups=[dict(gid=100, check=dict(check, subgroups=[300]), spans=[], locators=[],
                                               link_edits=[])])
        patched = bytearray(archive); patched[5:7] = b'\xaa\xbb'; patched[1000] = 0xCC
        ported = dict(made, built_from_exe='9.9.9.0', ported_from='1.0.48.0',
                      groups=[dict(gid=105, check=check, spans=[dict(k=0, vanilla_length=100, offset=2048, length=90)],
                                   locators=[dict(k=0, offset=4096)],
                                   link_edits=[dict(rel=2, old=bytes(links[2:4]).hex(), new='8105')])],
                      archive_patch=[dict(offset=5, hex='aabb'), dict(offset=1000, hex='cc')],
                      patched_sha256=hashlib.sha256(bytes(patched)).hexdigest().upper())
        (mod / 'Expression' / 'manifest.json').write_text(json.dumps(made), encoding='utf-8')
        (mod / 'Expression' / 'manifest_9.9.9.0.json').write_text(json.dumps(ported), encoding='utf-8')
        def install(*args):
            return subprocess.run([shell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(mod / 'install.ps1'),
                                   *args, '-GameDir', str(game)], capture_output=True, text=True, errors='replace',
                                  timeout=120)
        p = install('-Variant', 'Expression')
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('9.9.9.0', p.stdout)
        r = ds2_read_graph((pkg / 'streaming_graph.core').read_bytes())
        self.assertEqual((r['spans'][0], r['locs'][0]), ((3, 90, 2048), (4096 << 24) | 3))
        self.assertEqual((pkg / 'streaming_links.stream').read_bytes()[:6], bytes([0, 1, 0x81, 0x05, 4, 5]))
        self.assertEqual((pkg / 'package.99.00.core.stream').read_bytes(), bytes(patched))
        state = json.loads((game / 'KarinMod_backup' / 'state.json').read_text(encoding='utf-8-sig'))
        self.assertEqual(state['game_build'], '9.9.9.0')
        self.assertEqual(install('-Uninstall').returncode, 0)
        self.assertEqual(((pkg / 'streaming_graph.core').read_bytes(), (pkg / 'streaming_links.stream').read_bytes()), (graph, bytes(links)))
        # a damaged archive (the patched copy's SHA-256 is off): nothing is written, no temp file left
        (mod / 'Expression' / 'manifest_9.9.9.0.json').write_text(json.dumps(dict(ported, patched_sha256='0' * 64)), encoding='utf-8')
        p = install('-Variant', 'Expression')
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertEqual(((pkg / 'streaming_graph.core').read_bytes(), (pkg / 'streaming_links.stream').read_bytes()), (graph, bytes(links)))
        self.assertEqual(sorted(x.name for x in pkg.iterdir()), ['streaming_graph.core', 'streaming_links.stream'])
        self.assertFalse((game / 'KarinMod_backup').exists())

    def test_ds2_provenance_and_portability(self):
        import hashlib
        import re
        kit = ds2_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/death-stranding-2/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in (kit / 'scripts').rglob('*') if p.is_file())
        self.assertEqual(sorted(r['path'] for r in rows), files)
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith('Mods/DeathStranding2/.work/'), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/death-stranding-2/' + s for s in bundled), files)
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            text = (ROOT / rel).read_bytes().decode('utf-8-sig')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
            self.assertNotRegex(text.lower(), r'kln55mi|baidusync|droylouo', rel)
        # not bundled: the remote-desktop helpers, the detached build launcher, shell scripts and binaries
        self.assertFalse([p for p in kit.rglob('*') if p.suffix in ('.sh', '.cmd', '.bat', '.exe', '.dll')])
        self.assertFalse([p for p in kit.rglob('*.json') if p.name.startswith(('types_', 'extensions_'))])

PBZ_KIT = KITS / 'phantom-blade-zero'


def pbz_kit():
    if not PBZ_KIT.is_dir():
        raise unittest.SkipTest('phantom-blade-zero is not included in this single-game export')
    return PBZ_KIT


def pbz_usmap(structs, names, ver=3):
    """Synthetic uncompressed usmap (names, no enums, structs as (name, super, [(prop name, type byte)]))."""
    body = bytearray(struct.pack('<I', len(names)))
    for n in names:
        e = n.encode(); body += struct.pack('<H', len(e)) + e
    body += struct.pack('<I', 0) + struct.pack('<I', len(structs))
    for sn, sup, props in structs:
        body += struct.pack('<ii', names.index(sn), names.index(sup) if sup else -1) + struct.pack('<HH', len(props), len(props))
        for i, (pn, ty) in enumerate(props):
            body += struct.pack('<HBi', i, 1, names.index(pn)) + bytes([ty])
    return struct.pack('<HB', 0x30C4, ver) + struct.pack('<i', 0) + struct.pack('<BII', 0, len(body), len(body)) + bytes(body)


class PhantomBladeZeroTools(unittest.TestCase):
    """Kit checks on synthetic data. Builds need Blender, UE 5.7 and the game; they are not run here."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding pbz ')
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_pbz_usmap_fix_removes_inherited(self):
        pbz_kit()
        names = ['Base', 'Child', 'GrandChild', 'A', 'B', 'C']
        # Dumper-7 writes every struct with its whole PropertyLink chain: own properties plus all inherited ones
        src = self.root / 'raw.usmap'
        src.write_bytes(pbz_usmap([('Base', None, [('A', 2)]), ('Child', 'Base', [('B', 3), ('A', 2)]),
                                   ('GrandChild', 'Child', [('C', 5), ('B', 3), ('A', 2)])], names))
        out = self.root / 'fixed.usmap'
        process = cli('phantom-blade-zero', 'usmap_fix', src, out, '--dump', '^(Child|GrandChild)$')
        self.assertIn('removed 3 inherited entries', process.stdout)
        self.assertIn('struct GrandChild : Child', process.stdout)
        self.assertEqual(out.read_bytes(), pbz_usmap([('Base', None, [('A', 2)]), ('Child', 'Base', [('B', 3)]),
                                                      ('GrandChild', 'Child', [('C', 5)])], names))
        # a same-named property of another type is the struct's own, not an inherited one
        src.write_bytes(pbz_usmap([('Base', None, [('A', 2)]), ('Child', 'Base', [('A', 3), ('A', 2)])], names))
        self.assertIn('removed 1 inherited entries', cli('phantom-blade-zero', 'usmap_fix', src, out).stdout)
        bad = self.root / 'bad.usmap'
        bad.write_bytes(b'\0\0' + src.read_bytes()[2:])
        cli('phantom-blade-zero', 'usmap_fix', bad, self.root / 'x.usmap', ok=False)
        self.assertFalse((self.root / 'x.usmap').exists())

    def test_pbz_builders_need_env_before_writing(self):
        kit = pbz_kit()
        for name, src_var in (('build_pbz.py', 'PBZ_SOURCE_VRM'), ('build_pt.py', 'PBZ_SOURCE_BLEND'), ('build_lenko.py', 'PBZ_SOURCE_PMX'),
                              ('build_ff.py', 'PBZ_SOURCE_PMX')):
            text = (kit / 'scripts/blender' / name).read_text(encoding='utf-8')
            ast.parse(text)
            for var in ('PBZ_WORK', src_var):
                self.assertIn(f'_need("{var}"', text, name)
            # the run folder is created only after the variables were checked
            self.assertLess(text.index(f'_need("{src_var}"'), text.index('os.makedirs(RUN'), name)
            # the vanilla body's bones missing from the vanilla armature are added; the leader keeps the vanilla set
            self.assertIn('REPORT["body_bones_added"] = EXTRA', text, name)
            self.assertIn('make_armature("ArmatureLeader", [n for n in ORDER if n not in EXTRA])', text, name)
        for path in (kit / 'scripts/ue').rglob('*.py'):
            ast.parse(path.read_text(encoding='utf-8-sig'))

    def test_pbz_lenko_cloth_contracts(self):
        kit = pbz_kit()
        lenko = (kit / 'scripts/blender/build_lenko.py').read_text(encoding='utf-8')
        for var in ('PBZ_MMD_TOOLS', 'PBZ_HELPER_TEXTURES'):
            self.assertLess(lenko.index(f'_need("{var}"'), lenko.index('os.makedirs(RUN'), var)
        # long hair follows the upper chest below the nape as one bone (split over the spine bones it kinked at each joint)
        self.assertIn('acc[V("spine_05")] += 1.0 - h', lenko)
        self.assertIn('REPORT["hair_follow"] = hair_follow("bhair")', lenko)
        # per-particle backstop distances for the back hair and the twin tails
        self.assertIn('"per_vertex": [', lenko)
        self.assertIn('hair_backstop("MI_Lenko_HairBackSim", 0.2)', lenko)
        self.assertIn('hair_backstop("MI_Lenko_HairTailSim", 0.2)', lenko)
        cpp = (kit / 'ue/PBZModTools/Source/PBZModTools/Private/PBZModToolsLibrary.cpp').read_text(encoding='utf-8')
        # CreateNewBody returns the bone's existing body: only a new body is emptied, so shapes on one bone accumulate
        self.assertIn('const bool bNewBody = PA->FindBodyIndex(Bone) == INDEX_NONE;', cpp)
        self.assertEqual(cpp.count('Setup->AggGeom.EmptyElements();'), 1)
        self.assertLess(cpp.index('if (bNewBody)'), cpp.index('Setup->AggGeom.EmptyElements();'))
        self.assertIn('TryGetArrayField(TEXT("per_vertex"), PV)', cpp)
        self.assertIn('per_vertex=%d', cpp)
        ue = (kit / 'scripts/ue/lk/ue_cloth.py').read_text(encoding='utf-8')
        self.assertIn('PAS[c.get("collision")]', ue)
        run_all = (kit / 'tools/run_all.ps1').read_text(encoding='utf-8-sig')
        self.assertIn("lk = @('lk', 'pt')", run_all)          # Lenko forks first, then PicodraTech's, then the shared scripts
        self.assertIn("lk = 'z_LenkoPBZ_P'", run_all)
        self.assertIn("lk = 'LenkoPBZ'", (kit / 'tools/mkcontainer.ps1').read_text(encoding='utf-8-sig'))

    def test_pbz_firefly_contracts(self):
        kit = pbz_kit()
        ff = (kit / 'scripts/blender/build_ff.py').read_text(encoding='utf-8')
        for var in ('PBZ_MMD_TOOLS', 'PBZ_HELPER_TEXTURES'):
            self.assertLess(ff.index(f'_need("{var}"'), ff.index('os.makedirs(RUN'), var)
        # overlay layers sharing the base mesh's vertices: faces deleted alone, the PMX normals re-applied per role
        self.assertIn('normals_split_custom_set_from_vertices', ff)
        # hand / finger joints keep Hun's offsets (Animation): the adult is scaled so the forearm stretch is Lenko's
        self.assertIn('ADULT_UP = 1.13', ff)
        self.assertIn('(ADULT_UP if VARIANT == "adult" else 1.0)', ff)
        self.assertIn('rad = math.sqrt(st) if seg in ("upperarm", "lowerarm") and st > 1.0 else 1.0', ff)
        self.assertIn('HAND_CAP = 1.0 ', ff)
        # finger meshes move along the knuckle line (the curl axis) only, the same offset on all three segments
        self.assertIn('lat = jn["index"] - jn["pinky"]; lat = norm(lat - np.dot(lat, fd) * fd)', ff)
        self.assertIn('OFS[V(f"{f}_{g}_{s}")] = dl * lat', ff)
        # legs: per-vertex radial thickening, hips under the skirt untouched, fading out at the ankle
        self.assertIn('LEG_F = 1.10', ff)
        self.assertIn('ramp = smooth(t, 0.35, 0.6) if bone.endswith("UpperLeg") else 1.0 - smooth(t, 0.7, 0.95)', ff)
        # skirt collision asset: shapes trimmed to the rest shape, thigh capsules keep their radius and start lower
        self.assertIn('cloth_collision_skirt{VCFG[\'suffix\']}.json', ff)
        self.assertIn('if float(seg_dist(SKIRT_SIM_P, a2, b_).min()) - STH - 0.3 >= R_: break', ff)
        self.assertIn('"collision": "skirt"', ff)
        self.assertIn('for tag in ("hair", "jacket", "skirt"):', (kit / 'scripts/ue/ff/ue_cloth.py').read_text(encoding='utf-8'))
        run_all = (kit / 'tools/run_all.ps1').read_text(encoding='utf-8-sig')
        self.assertIn("ff = @('ff', 'lk', 'pt')", run_all)
        self.assertIn("ff = 'z_FireflyPBZ_P'", run_all)
        self.assertIn("ff = 'FireflyPBZ'", (kit / 'tools/mkcontainer.ps1').read_text(encoding='utf-8-sig'))
        inst = (kit / 'release/firefly/install.ps1').read_text(encoding='utf-8-sig')
        self.assertIn("$Names = 'z_FireflyPBZ_P.pak', 'z_FireflyPBZ_P.ucas', 'z_FireflyPBZ_P.utoc'", inst)
        self.assertIn("'z_LenkoPBZ_P.pak', 'z_LenkoPBZ_P.ucas', 'z_LenkoPBZ_P.utoc'", inst)
        self.assertIn("$BuildId = '26367565'", inst)
        self.assertLess(inst.index('包内文件缺失或损坏'), inst.index('foreach ($f in $found) { Remove-Item'))
        # the package's README carries the model's credit and rules
        readme = (kit / 'release/firefly/README.txt').read_text(encoding='utf-8-sig')
        self.assertIn('流云景', readme)
        self.assertIn('请勿二次配布', readme)
        # the launchers are written by the packer (no .cmd files in the kit)
        self.assertIn('LAUNCH = ', (kit / 'release/firefly/pack_ff.py').read_text(encoding='utf-8'))

    def test_pbz_powershell_names_and_installer(self):
        import re
        kit = pbz_kit()
        auto = {'_', 'args', 'error', 'lastexitcode', 'psscriptroot', 'env', 'true', 'false', 'null'}
        for path in list((kit / 'tools').glob('*.ps1')) + [kit / 'release/install.ps1', kit / 'release/firefly/install.ps1']:
            text = path.read_text(encoding='utf-8-sig')
            spell = {}
            for v in re.findall(r'\$(?:env:)?([A-Za-z_][A-Za-z0-9_]*)', text):
                spell.setdefault(v.lower(), set()).add(v)
            # PowerShell names are case-insensitive: two spellings would be one variable
            # (install.ps1: $dir in Find-GameDir and the $Dir parameter of Get-GameBuild live in different functions)
            ok = auto | ({'dir'} if path.name == 'install.ps1' else set())
            clash = {k: v for k, v in spell.items() if len(v) > 1 and k not in ok}
            self.assertFalse(clash, f'{path.name}: {clash}')
        inst = (kit / 'release/install.ps1').read_text(encoding='utf-8-sig')
        self.assertIn("$Names = 'z_KarinPBZ_P.pak', 'z_KarinPBZ_P.ucas', 'z_KarinPBZ_P.utoc'", inst)
        self.assertIn("$OtherNames = 'z_KarinPT_P.pak', 'z_KarinPT_P.ucas', 'z_KarinPT_P.utoc'", inst)
        self.assertIn("Get-Process PBZ", inst)
        # the install removes the other Karin package only after the package's own files passed the hash check
        self.assertLess(inst.index('包内文件缺失或损坏'), inst.index('foreach ($f in $found) { Remove-Item'))
        mktest = (kit / 'tools/mktest.ps1').read_text(encoding='utf-8-sig')
        self.assertNotIn('Remove-Item "$dst\\*"', mktest)   # other mods in ~mods stay

    def test_pbz_provenance_and_portability(self):
        import hashlib
        import re
        kit = pbz_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/phantom-blade-zero/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/phantom-blade-zero/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith(('ModTools/PBZ/', 'PBZModding/', 'new file written for the portable kit')), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/phantom-blade-zero/' + s for s in bundled), sorted(r['path'] for r in rows))
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            text = (ROOT / rel).read_bytes().decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
            self.assertNotRegex(text, r'(?i)PBZX_AES\s*=\s*["\']?[0-9a-f]{16}', rel)   # no key written in
        self.assertFalse([p for p in kit.rglob('*') if p.suffix in ('.sh', '.cmd', '.bat', '.exe', '.dll', '.usmap', '.utoc', '.ucas', '.pak')])


N3_KIT = KITS / 'nioh-3'
# Nioh 3 kit scripts whose import (and --help) needs more than the standard library. The locators, n3inject.py,
# karin_install.py, g1m_tool / g1t_tool / ktdata, n3ichel/pmx_read.py and the offline checks' --help use the standard
# library.
N3_DEPS = {'n3_g1t': ('numpy',), 'n3_g1t_resize': ('numpy',), 'fpose': ('numpy',), 'g1a': ('numpy',), 'g2a': ('numpy',),
           'face_bones': ('numpy',), 'g1m_render': ('numpy', 'matplotlib'), 'n3_conform': ('numpy', 'scipy'),
           'n3_physics': ('numpy', 'scipy'), 'n3_face': ('numpy', 'scipy'), 'n3_build_g1m': ('numpy',),
           'n3_registry': ('numpy',), 'n3_validate_g1m': ('numpy',), 'n3_textures': ('numpy', 'PIL'),
           'n3_miaomiao': ('numpy',),
           'ichel_build': ('numpy', 'PIL'), 'ichel_conform': ('numpy', 'scipy'), 'ichel_physics': ('numpy', 'scipy'),
           'ichel_source': ('numpy', 'scipy'), 'lenko_build': ('numpy', 'PIL'), 'lenko_coll': ('numpy',),
           'lenko_conform': ('numpy', 'scipy'), 'lenko_physics': ('numpy', 'scipy'), 'lenko_pmx': ('numpy',),
           'lenko_source': ('numpy',), 'lenko_view': ('numpy', 'matplotlib', 'PIL')}
N3_NOT_COMMANDS = ('blender_shapekeys', 'n3_common', 'n3_g1m_physics')      # a Blender script and two libraries
N3_SHARED_NAMES = ('g1m_tool', 'g1t_tool', 'ktdata')                       # same module names as the Ronin kit's
# migrated files that keep the original's CRLF line endings; every other kit file is LF
N3_CRLF = {'scripts/n3inject.py', 'scripts/extract_many.py', 'scripts/face_bones.py', 'configs/vanilla.json',
           'scripts/checks/vanilla_blink.py'} | {
    f'scripts/n3build/{n}.py' for n in ('n3_build_g1m', 'n3_common', 'n3_face', 'n3_g1m_physics', 'n3_physics',
                                       'n3_registry', 'n3_validate_g1m')} | {
    f'scripts/n3lenko/{n}.py' for n in ('lenko_conform', 'lenko_physics', 'lenko_source')}
N3_G1M, N3_G1T, N3_KTID, N3_NAMES = 0x563BDEF1, 0xAFBEC60C, 0x8E39AA37, 0xBF6B52C7
N3_IDENTITY = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def n3_missing(script):
    return [m for m in N3_DEPS.get(script, ()) if importlib.util.find_spec(m) is None]


def n3_kit():
    if not N3_KIT.is_dir():
        raise unittest.SkipTest('nioh-3 is not included in this single-game export')
    return N3_KIT


def n3_need(*mods):
    n3_kit()
    missing = [m for m in mods if importlib.util.find_spec(m) is None]
    if missing:
        raise unittest.SkipTest('pip install -r portable-kits/nioh-3/requirements.txt (missing ' + ', '.join(missing) + ')')


def n3_module(rel):
    """Kit module by path below scripts/ (e.g. 'n3build/n3_g1m_physics'); the Ronin kit's copies of the shared
    format modules are dropped from sys.modules first so the Nioh 3 ones load."""
    path = n3_kit() / 'scripts' / f'{rel}.py'
    for shared in N3_SHARED_NAMES + (path.stem,):
        sys.modules.pop(shared, None)
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = obj
    spec.loader.exec_module(obj)
    return obj


def n3_run(rel, *args, env=None, ok=True, script=None):
    """Run a kit script (path below scripts/, or `script`) with none of the caller's N3_* variables (plus env)."""
    path = script or n3_kit() / 'scripts' / rel
    full = {k: v for k, v in os.environ.items() if not k.startswith('N3_')}
    full.update(env or {}, PYTHONIOENCODING='utf-8')
    process = subprocess.run([sys.executable, '-B', str(path), *map(str, args)], capture_output=True, text=True,
                             encoding='utf-8', env=full, timeout=300)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{rel}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def n3_package(folder, resources, slots=(100, 101), extra_rdx=()):
    """Nioh 3 package folder: root.rdb (32-byte _DRK header; every record a 4-byte parameter block and a 13- or
    17-byte fdata trailer), root.rdx and one 0x<hash>.fdata per slot (entries with an 8-byte parameter block; stored,
    zlib with u32 chunk sizes, or zlib with a u16 size + 8 bytes). resources: [(hash, type, payload)], round robin
    over the containers. extra_rdx: (slot, fdata hash) pairs whose container is not written."""
    folder.mkdir(parents=True, exist_ok=True)
    fdatas = [0xF0000000 + i for i in range(len(slots))]
    packs = [bytearray(b'PDRK0000' + struct.pack('<2I', 0x10, 0)) for _ in slots]
    rdb = bytearray(b'_DRK0000' + struct.pack('<2I', 32, 0) + bytes(16))
    for n, (h, typ, payload) in enumerate(resources):
        c, mode = n % len(slots), n % 3
        stored, flags = payload, 0
        if mode == 1:
            half = len(payload) // 2
            stored = b''.join(struct.pack('<I', len(z)) + z for z in (zlib.compress(payload[:half]), zlib.compress(payload[half:])))
            flags = 0x100000
        elif mode == 2 and len(zlib.compress(payload)) < 0x10000:        # u16 size: small payloads only
            z = zlib.compress(payload)
            stored = struct.pack('<H', len(z)) + bytes(8) + z
        if len(stored) == len(payload):            # equal sizes mean "stored" to the reader
            stored, flags = payload, 0
        fparams = struct.pack('<2I', 0xF00D0000 | n, 0x11)
        offset = len(packs[c])
        entry = b'IDRK0000' + struct.pack('<3Q4I', 48 + len(fparams) + len(stored), len(stored), len(payload), 0x31 + n, h,
                                          typ, flags) + fparams + stored
        packs[c] += entry + b'\0' * (-len(entry) % 16)
        trailer = (struct.pack('<HII', 0x401, offset, len(entry)) if n % 2 == 0 else
                   struct.pack('<HB3sII', 0x401, 0, bytes(3), offset, len(entry))) + struct.pack('<H', slots[c]) + b'\0'
        params = struct.pack('<I', 0xA0000000 | n)
        rec = b'IDRK0000' + struct.pack('<QI4sQ4I', 0x30 + len(params) + len(trailer), len(trailer), bytes(4), len(payload),
                                        0x50 + n, h, typ, 0) + params + trailer
        rdb += rec + b'\0' * (-len(rec) % 4)
    for pack, fh in zip(packs, fdatas):
        struct.pack_into('<I', pack, 12, len(pack))
        (folder / f'0x{fh:08x}.fdata').write_bytes(bytes(pack))
    (folder / 'root.rdb').write_bytes(bytes(rdb))
    (folder / 'root.rdx').write_bytes(b''.join(struct.pack('<HhI', s, -1, f) for s, f in list(zip(slots, fdatas)) + list(extra_rdx)))
    return {h: p for h, _, p in resources}


def n3_kids(entries):
    """kidsobjdb: entries (name, type, [(property, u32 value)]); the first property's value is the entry's first value"""
    out = b'_DOK0000' + bytes(20)
    for name, typ, props in entries:
        body = struct.pack('<4I', 0, name, typ, len(props)) + b''.join(struct.pack('<3I', 5, 1, p) for p, _ in props)
        body += b''.join(struct.pack('<I', v) for _, v in props)
        out += b'IDOK0000' + body + b'\0' * (-len(body) % 4)
    return out


def n3_model(sets=(0,), verts=4):
    """Rise of the Ronin G1M fixture (ronin_g1m): one root joint, one palette, `verts` vertices on the root; one
    submesh per entry of `sets` (its texture set), each drawing the same triangles"""
    tris = [0, 1, 2] + ([1, 2, 3] if verts > 3 else [])
    return ronin_g1m(((0, -1, (0, 0, 0)),), [N3_IDENTITY], [[(s, 1 + s)] for s in sorted(set(sets))],
                     [((0, i, 0), [1] + [0] * 7, [0] * 8) for i in range(verts)], [[(0, 0)]],
                     [(0, m, 0, verts, 0, len(tris)) for m in sets], tris)


def n3_with_chunks(g1m, *chunks):
    """the G1M with chunks appended (file size and chunk count follow)"""
    body = g1m[24:] + b''.join(chunks)
    return g1m[:8] + struct.pack('<4I', 24 + len(body), 24, 0, struct.unpack_from('<I', g1m, 20)[0] + len(chunks)) + body


def n3_gm_section(gt, g1m, magic, count, payload):
    """the G1M with one more G1MG section (GM1G is the last chunk of ronin_g1m)"""
    gm = gt.parse_chunks(g1m)[0]['GM1G'].offset
    out = bytearray(g1m + struct.pack('<3I', magic, 12 + len(payload), count) + payload)
    for at in (gm + 8, 8):
        struct.pack_into('<I', out, at, struct.unpack_from('<I', out, at)[0] + 12 + len(payload))
    struct.pack_into('<I', out, gm + 44, struct.unpack_from('<I', out, gm + 44)[0] + 1)
    return bytes(out)


def n3_prim(shape, bone, size, centre, rows=((1, 0, 0), (0, 1, 0), (0, 0, 1))):
    """112-byte LLOC primitive: 0 shape, 1 bone id, 2 = -1, 4-6 semi-axes, 8-10 / 12-14 / 16-18 rotation rows,
    20-22 centre in bone space, 23 = 1.0"""
    b = bytearray(112)
    struct.pack_into('<2Ii', b, 0, shape, bone, -1)
    struct.pack_into('<3f', b, 16, *size)
    for i, r in enumerate(rows):
        struct.pack_into('<3f', b, 32 + 16 * i, *r)
    struct.pack_into('<4f', b, 80, *centre, 1.0)
    return bytes(b)


def n3_lloc(entries):
    """LLOC chunk: (magic, version, size, 1), subchunk (0x20001, size, entries), entry = (flags, n, n primitives)"""
    body = b''.join(struct.pack('<2I', flags, len(prims)) + b''.join(prims) for flags, prims in entries)
    sub = struct.pack('<3I', 0x20001, 12 + len(body), len(entries)) + body
    return b'LLOC0010' + struct.pack('<2I', 16 + len(sub), 1) + sub


def n3_onun(entries):
    """ONUN (version 0036) with one type-4 subchunk; entries: (entry id, anchor bone, [skeleton storage per point]),
    one chain each, one LLOC index (A = 1), the anchor bound with weight 1"""
    blob = b''
    for eid, anchor, storages in entries:
        n = len(storages)
        b = struct.pack('<7I', anchor, n, 1, 1, n, 1, eid) + bytes(168) + struct.pack('<I9f', 0, 1, 0, 0, 0, 1, 0, 0, 0, 1)
        for i in range(n):
            b += struct.pack('<4fIff', 0, 150 - 5 * i, 0, 1.0, 0x80000000 if i == 0 else 0, i / (n - 1), 5.0 if i else 0.0)
        b += struct.pack('<I', 0) + b''.join(struct.pack('<2I', i, st) for i, st in enumerate(storages))
        blob += b + struct.pack('<4I', 0, 3 | (24 << 16), 4, 1) + struct.pack('<If', anchor, 1.0)
    sub = struct.pack('<3I', 0x30004, 12 + len(blob), len(entries)) + blob
    return b'ONUN0036' + struct.pack('<2I', 16 + len(sub), 1) + sub


def n3_mesh_lod(groups):
    """MESH_LOD body: one block (36-byte head, c1 at +12) of groups (type, NUN id, [submeshes]) named like the body"""
    out = struct.pack('<9I', 0, 0, 0, len(groups), 0, 0, 0, 0, 0)
    for typ, nun, subs in groups:
        out += b'@EE29F247'.ljust(16, b'\0') + struct.pack('<HHII', typ, 0, nun, len(subs)) + struct.pack(f'<{len(subs)}I', *subs)
    return out


def n3_g1t_file(fmt, log_size, bpe, blk, fill):
    """Single planar square G1T, version 0066, storage 3 (G1T_FORMAT.md): mips down to 4x4 for BC; a mip of at least
    one 64 KB tile is tiled (row-major tiles of plain linear rows; meta1 = tiles x, tiles y, 0, first tile), the
    smaller ones are packed raw into the tail (meta2 = row bytes, size, 0xBAADBAAD x 2); every tile deflated at
    zlib level 6 behind a u32 size. fill(n) -> n bytes. Returns (file, {(mip, 0): linear image})."""
    tw, th = {8: (128, 64), 16: (64, 64)}[bpe]
    mips = log_size + 1 - (2 if blk == 4 else 0)
    meta1, meta2, tiles, tail, images = [], [], [], b'', {}
    for mip in range(mips):
        e = max(1, (1 << log_size >> mip) // blk)
        img = images[mip, 0] = fill(e * e * bpe)
        if len(img) >= 65536:
            nx, ny = -(-e // tw), -(-e // th)
            meta1.append((nx, ny, 0, len(tiles)))
            rows = [img[r * e * bpe:(r + 1) * e * bpe].ljust(nx * tw * bpe, b'\0') for r in range(e)]
            rows += [bytes(nx * tw * bpe)] * (ny * th - e)
            tiles += [b''.join(rows[ty * th + y][tx * tw * bpe:(tx + 1) * tw * bpe] for y in range(th))
                      for ty in range(ny) for tx in range(nx)]
        else:
            meta2.append((e * bpe // blk, len(img), 0xBAADBAAD, 0xBAADBAAD))
            tail += img
    zb = b'0000' + struct.pack('<8i', 36 + 16 * (len(meta1) + len(meta2)) + 8 * len(tiles) + 8, 128, 65536, len(meta1),
                               len(tiles), len(meta2), 1, len(tail)) + b''.join(struct.pack('<4I', *m) for m in meta1 + meta2)
    texture = bytes([mips << 4, fmt, log_size << 4 | log_size, 0, 0x00, 0x10, 0x21, 0x12]) + struct.pack('<IfHBB', 12, -1.0, 0, 3, 0)
    blobs = [struct.pack('<I', len(c)) + c for c in (zlib.compress(t, 6) for t in tiles)]
    pos, table = 32 + 4 + len(texture) + len(zb) + 8 * len(tiles) + 8, b''
    for b in blobs:
        table += struct.pack('<2I', pos, len(b))
        pos += len(b)
    body = struct.pack('<I', 4) + texture + zb + table + struct.pack('<2I', pos, len(tail)) + b''.join(blobs) + tail
    return b'GT1G6600' + struct.pack('<6I', 32 + len(body), 32, 1, 10, 0, 0) + body, images


class Nioh3Tools(unittest.TestCase):
    """Synthetic root.rdb / root.rdx / fdata packages and G1M / G1T / LLOC / ONUN / registry fixtures. Real work needs
    the game's package folder, the build inputs (N3_BUILD), the source VRM and Blender 4.0.2; the build chain and the
    offline checks were compared with the project originals on real data (VALIDATION.md)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding nioh 3 ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    @classmethod
    def tearDownClass(cls):
        for name in N3_SHARED_NAMES:
            sys.modules.pop(name, None)

    def test_n3_help_build_chain_and_checks(self):
        kit = n3_kit()
        scripts = sorted(p for d in ('n3build', 'checks', 'n3ichel', 'n3lenko') for p in (kit / 'scripts' / d).glob('*.py')
                         if p.stem not in N3_NOT_COMMANDS)
        self.assertEqual(len(scripts), 33)
        from concurrent.futures import ThreadPoolExecutor
        runnable = [p.relative_to(kit / 'scripts').as_posix() for p in scripts if not n3_missing(p.stem)]
        with ThreadPoolExecutor(8) as pool:          # the top-level scripts are in test_all_cli_help
            for rel, process in zip(runnable, pool.map(lambda rel: n3_run(rel, '--help'), runnable)):
                self.assertIn('usage:', process.stdout, rel)
        # without N3_BUILD the build steps stop as soon as they need a path, naming the variable
        if importlib.util.find_spec('numpy'):
            for rel, args in (('n3build/n3_registry.py', ['ninja']), ('checks/lloc_dump.py', ['0x6a0d18db'])):
                self.assertIn('N3_BUILD is not set', n3_run(rel, *args, ok=False).stderr)

    def test_n3_build_dir_and_vrm_come_from_the_environment(self):
        from unittest import mock
        n3_need('numpy', 'scipy')
        common = n3_module('n3build/n3_common')
        with mock.patch.dict(os.environ):
            os.environ.pop('N3_BUILD', None)
            model = common.ORIG / '0x5548953f.g1m'                 # joining stays lazy
            with self.assertRaises(SystemExit) as e:
                model.read_bytes()
            self.assertIn('N3_BUILD', str(e.exception))
            os.environ['N3_BUILD'] = str(self.root)
            self.assertEqual(Path(model), self.root / 'orig' / '0x5548953f.g1m')
            self.assertEqual((str(common.BUILD / 'g1m'), common.BUILD.name), (str(self.root / 'g1m'), self.root.name))
            (common.BUILD / 'g1m').mkdir()
            self.assertTrue((self.root / 'g1m').is_dir())
        physics = n3_module('n3build/n3_physics')
        physics.VRM = None
        with self.assertRaises(SystemExit) as e:
            physics.springs()
        self.assertIn('N3_VRM', str(e.exception))
        doc = json.dumps({'nodes': [{'name': 'Hair.tail L'}, {'name': 'Hair.tail L 001'}, {'name': 'Skirt.0'}],
                          'extensions': {'VRMC_springBone': {'springs': [{'joints': [{'node': 0}, {'node': 1}]},
                                                                         {'joints': [{'node': 2}]}]}}}).encode()
        vrm = self.root / 'Karin model.vrm'
        vrm.write_bytes(struct.pack('<4sII', b'glTF', 2, 20 + len(doc)) + struct.pack('<I4s', len(doc), b'JSON') + doc)
        physics.VRM = str(vrm)
        self.assertEqual(physics.springs(), [('Hair_tail_L', ['Hair_tail_L', 'Hair_tail_L_001']), ('Skirt_0', ['Skirt_0'])])

    def test_n3_inject_install_verify_restore(self):
        k = n3_module('ktdata')
        inject = n3_module('n3inject')
        pkg = self.root / 'Nioh 3' / 'package'
        res = [(0x11110001, N3_G1M, b'model' * 40), (0x33330001, N3_G1T, bytes(range(256)) * 3),
               (0x22220001, N3_KTID, struct.pack('<4I', 0, 0x3001, 1, 0x3002))]
        n3_package(pkg, res)
        vanilla = {n: (pkg / n).read_bytes() for n in ('root.rdb', 'root.rdx')}
        mod = self.root / 'mod files'
        mod.mkdir()
        new_tex, new_ktid = b'KARIN' * 99, struct.pack('<2I', 0, 0x3002)
        (mod / '0x33330001.g1t').write_bytes(new_tex)
        (mod / '0x22220001.ktid').write_bytes(new_ktid)
        (mod / 'notes.txt').write_text('not an override')
        out = n3_run('n3inject.py', 'install', pkg, mod).stdout
        self.assertIn('installed 2 overrides into 0x4b415249.fdata (slot 102,', out)
        self.assertIn('records changed: 2 (unexpected: 0) total 3 vs 3', out)
        for n, b in vanilla.items():
            self.assertEqual((pkg / f'{n}.original').read_bytes(), b)
        self.assertEqual((pkg / 'root.rdx').read_bytes(), vanilla['root.rdx'] + struct.pack('<HhI', 102, -1, 0x4B415249))
        game = k.GameData(pkg)
        self.assertEqual([game.read(h) for h in (0x11110001, 0x33330001, 0x22220001)], [b'model' * 40, new_tex, new_ktid])
        # each rebuilt record keeps its type, entry type and parameter block, the new fdata entry the old one's
        old = k.parse_rdb(pkg / 'root.rdb.original', pkg / 'root.rdx.original')
        rdb = (pkg / 'root.rdb').read_bytes()
        for h in (0x33330001, 0x22220001):
            self.assertEqual(inject.rdb_record_parts(rdb, game.records[h]), inject.rdb_record_parts(vanilla['root.rdb'], old[h]))
            self.assertEqual(inject.fdata_entry_parts(game.records[h], pkg), inject.fdata_entry_parts(old[h], pkg))
            self.assertEqual((game.records[h].type_hash, game.records[h].fdata_hash), (old[h].type_hash, 0x4B415249))
        state = json.loads((pkg / 'n3inject.json').read_text())
        self.assertEqual((state['fdata'], state['slot'], [f['hash'] for f in state['files']]),
                         ('0x4b415249', 102, ['0x22220001', '0x33330001']))
        n3_run('n3inject.py', 'verify', pkg, mod)
        installed = (pkg / 'root.rdb').read_bytes()
        n3_run('n3inject.py', 'install', pkg, mod)                 # a reinstall starts from the backups again
        self.assertEqual((pkg / 'root.rdb').read_bytes(), installed)
        self.assertIn('restored vanilla', n3_run('n3inject.py', 'restore', pkg).stdout)
        for n, b in vanilla.items():
            self.assertEqual((pkg / n).read_bytes(), b)
        self.assertFalse((pkg / '0x4b415249.fdata').exists() or (pkg / 'n3inject.json').exists())
        # an override that is not in root.rdb is refused before anything is written
        (mod / '0x99999999.g1t').write_bytes(b'x')
        self.assertIn('is not in root.rdb', n3_run('n3inject.py', 'install', pkg, mod, ok=False).stderr)
        self.assertEqual(((pkg / 'root.rdb').read_bytes(), (pkg / '0x4b415249.fdata').exists()), (vanilla['root.rdb'], False))
        (mod / '0x99999999.g1t').unlink()

        def game_update(tag):            # the game rewrites root.rdb / rdx and its containers (update, file check)
            new = self.root / tag
            n3_package(new, res + [(0x44440001, N3_NAMES, tag.encode() * 9)])
            for p in new.iterdir():
                (pkg / p.name).write_bytes(p.read_bytes())
            return {n: (new / n).read_bytes() for n in ('root.rdb', 'root.rdx')}

        n3_run('n3inject.py', 'install', pkg, mod)
        update = game_update('update one')
        out = n3_run('n3inject.py', 'install', pkg, mod).stdout     # stale backups: back up the game's files instead
        self.assertIn('were replaced by the game since the last install', out)
        self.assertIn('records changed: 2 (unexpected: 0) total 4 vs 4', out)
        self.assertEqual((pkg / 'root.rdb.original').read_bytes(), update['root.rdb'])
        n3_run('n3inject.py', 'restore', pkg)
        self.assertEqual({n: (pkg / n).read_bytes() for n in update}, update)
        n3_run('n3inject.py', 'install', pkg, mod)
        update = game_update('a second game update')                # another length: another root.rdb
        out = n3_run('n3inject.py', 'restore', pkg).stdout          # never copies an older backup over the game's files
        self.assertIn('kept them, dropped the old backups', out)
        self.assertEqual({n: (pkg / n).read_bytes() for n in update}, update)
        self.assertFalse([p.name for p in pkg.iterdir() if p.name.endswith('.original') or p.name in ('n3inject.json', '0x4b415249.fdata')])

    @unittest.skipUnless(os.name == 'nt', 'karin_install.py checks for a running game with tasklist (Windows)')
    def test_n3_karin_install_checks_vanilla_and_round_trips(self):
        import hashlib
        import shutil
        kit = n3_kit()
        k = n3_module('ktdata')
        game = self.root / 'Nioh 3 game'
        pkg = game / 'package'
        model, tex = n3_model(), bytes(range(200))
        n3_package(pkg, [(0x4BA258DF, N3_G1M, model), (0x8B541440, N3_G1T, tex)])
        before = {p.name: p.read_bytes() for p in pkg.iterdir()}
        (self.root / 'body.g1m').write_bytes(model)
        n3_run('g1m_tool.py', 'hide', self.root / 'body.g1m', '--all', '--output', self.root / 'hidden.g1m')
        hidden, new_tex = (self.root / 'hidden.g1m').read_bytes(), b'atlas' * 50
        sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
        data = self.root / 'Karin package'
        (data / 'files').mkdir(parents=True)
        (data / 'files' / '0x8b541440.g1t').write_bytes(new_tex)
        (data / 'collapse.txt').write_text('0x4ba258df\n')
        (data / 'package.json').write_text(json.dumps({'0x4ba258df': sha(hidden), '0x8b541440': sha(new_tex)}))
        # another game version: refused before anything is staged or installed
        (data / 'vanilla.json').write_text(json.dumps({'0x4ba258df': sha(model), '0x8b541440': sha(b'other version')}))
        err = n3_run('karin_install.py', 'install', game, '--data', data, ok=False).stderr
        self.assertIn('1 vanilla resources differ from Nioh 3 v2.0.0.2 (0x8b541440', err)
        after = {p.name: p.read_bytes() for p in pkg.iterdir()}
        self.assertEqual(sorted(set(after) - set(before)), ['root.rdb.original', 'root.rdx.original'])   # first-use backups
        self.assertEqual(({n: after[n] for n in before}, after['root.rdb.original']), (before, before['root.rdb']))
        self.assertFalse((data / 'staging').exists())
        self.assertIn('has no root.rdb', n3_run('karin_install.py', 'verify', self.root, '--data', data, ok=False).stderr)
        # the right version, from the kit (--data) ...
        (data / 'vanilla.json').write_text(json.dumps({'0x4ba258df': sha(model), '0x8b541440': sha(tex)}))
        out = n3_run('karin_install.py', 'install', game, '--data', data).stdout
        self.assertIn("staged 2 overrides (1 collapsed from this game's files)", out)
        self.assertIn('install OK', out)
        live = k.GameData(pkg)
        self.assertEqual((live.read(0x8B541440), live.read(0x4BA258DF)), (new_tex, hidden))
        self.assertIn('2 of 2 overrides in place', n3_run('karin_install.py', 'verify', game, '--data', data).stdout)
        n3_run('karin_install.py', 'uninstall', game, '--data', data)
        self.assertEqual({n: (pkg / n).read_bytes() for n in before}, before)
        self.assertFalse((pkg / '0x4b415249.fdata').exists() or (data / 'staging').exists())
        # ... and from the release layout: installer beside files/, tools/ beside it, no --data
        shutil.copy(kit / 'scripts' / 'karin_install.py', data)
        (data / 'tools').mkdir()
        for n in ('ktdata.py', 'n3inject.py', 'g1m_tool.py'):
            shutil.copy(kit / 'scripts' / n, data / 'tools')
        release = data / 'karin_install.py'
        self.assertIn('install OK', n3_run('karin_install.py', 'install', game, script=release).stdout)
        self.assertIn('2 of 2 overrides in place', n3_run('karin_install.py', 'verify', game, script=release).stdout)
        n3_run('karin_install.py', 'uninstall', game, script=release)
        self.assertEqual({n: (pkg / n).read_bytes() for n in before}, before)

    def test_n3_g1t_storage3_roundtrip_constant_and_resize(self):
        import random
        n3_need('numpy')
        g = n3_module('n3_g1t')
        rnd = random.Random(3)
        bc1, images = n3_g1t_file(0x59, 9, 8, 4, rnd.randbytes)        # BC1 512: mip 0 = 2 tiles, mips 1-7 in the tail
        bc7, images7 = n3_g1t_file(0x5F, 8, 16, 4, rnd.randbytes)      # BC7 256: mip 0 = exactly one tile
        for blob, imgs, tiled in ((bc1, images, 1), (bc7, images7, 1)):
            head, texs = g.parse(blob)
            self.assertEqual((head['version'], head['count'], texs[0]['storage']), ('6600', 1, 3))
            kinds = [r['kind'] for r in g.layout(texs[0])]
            self.assertEqual(kinds, ['tiled'] * tiled + ['tail'] * (len(imgs) - tiled))
            self.assertEqual(g.decode_images(blob, texs[0]), imgs)
        src = self.root / 'bc1 template.g1t'
        src.write_bytes(bc1)
        info = json.loads(n3_run('n3_g1t.py', 'info', src).stdout)['textures'][0]
        self.assertEqual((info['format'], info['width'], info['mips'], info['zlib_block']['chunk_count'],
                          info['zlib_block']['tail_size']), ('0x59 BC1', 512, 8, 2, 43688))
        self.assertTrue(info['chunks']['all_inflate_to_window'])
        # decode to a DDS and encode it back onto the template: the same file (chunks deflated at level 6)
        n3_run('n3_g1t.py', 'dds', src, '--output', self.root / 'all.dds')
        n3_run('n3_g1t.py', 'encode', src, self.root / 'all.dds', '--output', self.root / 'same.g1t')
        self.assertEqual((self.root / 'same.g1t').read_bytes(), bc1)
        self.assertIn('refusing to overwrite', n3_run('n3_g1t.py', 'encode', src, self.root / 'all.dds', '--output',
                                                      self.root / 'same.g1t', ok=False).stderr)
        # new pixels: the images change, headers and meta tables stay the template's
        dds_blob = (self.root / 'all.dds').read_bytes()
        new = dds_blob[:148] + rnd.randbytes(len(dds_blob) - 148)
        (self.root / 'new.dds').write_bytes(new)
        n3_run('n3_g1t.py', 'encode', src, self.root / 'new.dds', '--output', self.root / 'new.g1t')
        out = (self.root / 'new.g1t').read_bytes()
        t2 = g.parse(out)[1][0]
        self.assertEqual(g.decode_images(out, t2), g.dds_images(t2, g.read_dds(new)))
        q = t2['z']['data_start'] - 8 * t2['z']['chunk_count'] - 8
        self.assertEqual(out[12:q], bc1[12:q])
        # another size is refused by encode and written by n3_g1t_resize with the template's header
        small_payload = rnd.randbytes(43688)                             # BC1 256, 7 mips down to 4x4
        (self.root / 'small.dds').write_bytes(dds(256, 256, 7, 71, small_payload))
        self.assertIn('template needs', n3_run('n3_g1t.py', 'encode', src, self.root / 'small.dds', '--output',
                                               self.root / 'x.g1t', ok=False).stderr)
        n3_run('n3_g1t_resize.py', src, self.root / 'small.dds', '--output', self.root / 'small.g1t')
        small = (self.root / 'small.g1t').read_bytes()
        ts = g.parse(small)[1][0]
        self.assertEqual((ts['width'], ts['height'], ts['mips'], ts['format'], small[36 + 3:36 + 20]),
                         (256, 256, 7, 0x59, bc1[36 + 3:36 + 20]))
        self.assertEqual(b''.join(g.decode_images(small, ts)[m, 0] for m in range(7)), small_payload)
        # constant: every mip one block value; BC7 mode 6 reproduces the shading constant exactly
        res = json.loads(n3_run('n3_g1t.py', 'constant', src, '--rgba', '128,128,255,255', '--output', self.root / 'flat.g1t').stdout)
        flat = (self.root / 'flat.g1t').read_bytes()
        unit = g.constant_unit(0x59, [128, 128, 255, 255], None)
        self.assertTrue(all(img == unit * (len(img) // 8) for img in g.decode_images(flat, g.parse(flat)[1][0]).values()))
        self.assertEqual(res['decoded_value'], g.unit_value(0x59, unit))
        (self.root / 'bc7.g1t').write_bytes(bc7)
        res = json.loads(n3_run('n3_g1t.py', 'constant', self.root / 'bc7.g1t', '--rgba', '10,10,10,160', '--output',
                                self.root / 'shade.g1t').stdout)
        self.assertEqual(res['decoded_value'], [10, 10, 10, 160])

    def test_n3_lloc_extra_ellipsoids_and_collision_sets(self):
        from unittest import mock
        n3_need('numpy')
        build = self.root / 'build'
        (build / 'orig').mkdir(parents=True)
        legs = [n3_prim(5, 3, (20.0, 6.0, 6.0), (10.0, 0.0, 0.0)),
                n3_prim(5, 4, (20.0, 6.0, 6.0), (10.0, 0.0, 0.0), rows=((0, 1, 0), (-1, 0, 0), (0, 0, 1)))]
        donor = n3_with_chunks(n3_model(), n3_lloc([(0, [n3_prim(6, 2, (9.0, 9.0, 9.0), (0.0, 0.0, 0.0))]), (0x10, legs)]))
        (build / 'orig' / '0x6a0d18db.g1m').write_bytes(donor)           # the 'legs' / 'skirt' sets: entry 1
        own = n3_prim(6, 10, (5.0, 5.0, 5.0), (1.0, 2.0, 3.0))
        chest = n3_with_chunks(n3_model(), n3_lloc([(0, [own])]))
        with mock.patch.dict(os.environ, {'N3_BUILD': str(build)}):
            ph = n3_module('n3build/n3_g1m_physics')
            b, n = ph.lloc_entry_bytes('0x6a0d18db', 1, ph.KARIN_HIPS)
            self.assertEqual((n, struct.unpack_from('<2I', b), b[8:8 + 224]), (4, (0x10, 4), b''.join(legs)))
            for i, (bone, size, centre) in enumerate(ph.KARIN_HIPS):     # appended ellipsoids, cloned from primitive 0
                p = b[8 + 112 * (2 + i):8 + 112 * (3 + i)]
                self.assertEqual(struct.unpack_from('<2I', p), (5, bone))
                self.assertEqual(struct.unpack_from('<3f', p, 16), size)
                self.assertEqual(struct.unpack_from('<12f', p, 32), (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0))
                self.assertEqual(struct.unpack_from('<3f', p, 80), centre)
                self.assertEqual(p[8:16] + p[28:32] + p[92:], legs[0][8:16] + legs[0][28:32] + legs[0][92:])
            self.assertEqual(ph.lloc_entry_bytes('0x6a0d18db', 1), (struct.pack('<2I', 0x10, 2) + b''.join(legs), 2))
            # new_lloc appends each named set once, after the model's own entries, and lists them per chain
            chains = [{'collide': ['skirt']}, {'collide': ['legs', 'skirt']}, {'collide': []}]
            chunk, entries, prims = ph.new_lloc(chest, ph.gt.embedded_models(chest)[-1], chains)
        self.assertEqual(([c['lloc'] for c in chains], entries, prims), ([[1], [2, 1], []], 3, 7))
        hips = [b[8 + 112 * i:8 + 112 * (i + 1)] for i in range(4)]
        self.assertEqual(chunk, n3_lloc([(0, [own]), (0x10, hips), (0x10, legs)]))

    def test_n3_registry_and_material_counts(self):
        n3_need('numpy')
        gt = n3_module('g1m_tool')
        build = self.root / 'build'
        (build / 'orig').mkdir(parents=True)
        (build / 'g1m').mkdir()
        model = n3_model(sets=(0, 1, 0, 1, 0), verts=3)                  # 5 submeshes on texture sets 0 / 1
        model = n3_gm_section(gt, model, 0x00010009, 1, n3_mesh_lod([(0, 0xFFFFFFFF, [0]), (0, 0xFFFFFFFF, [1]),
                                                                    (2, 0x2710, [2]), (2, 0x2711, [3]), (2, 0x2712, [4])]))
        model = n3_with_chunks(model, n3_onun([(21, 2, [1, 2]), (22, 12, [3, 4, 5]), (23, 2, [6, 7])]))
        self.assertEqual([s['material'] for s in gt.parse(model).submeshes], [0, 1, 0, 1, 0])
        (build / 'g1m' / '0x5548953f.g1m').write_bytes(model)
        reg = struct.pack('<10I', 1, 2, 1, 0, 0xAAAA0001, 2, 0, 1, 0, 7)  # 1 set of 2 materials, one type-5 entry, no type 4
        counts = struct.pack('<16I', 0xC0, 0, 1, 0, 0, 1, 0, 0, 0xC1, 0, 1, 0, 0, 1, 0, 0)
        (build / 'orig' / '0x5583ad7d.bin').write_bytes(reg)
        (build / 'orig' / '0x5c3826bd.bin').write_bytes(counts)
        env = {'N3_BUILD': str(build)}
        self.assertIn('type-4 entries 3', n3_run('n3build/n3_registry.py', 'ninja', env=env).stdout)
        # (x, id) per type-4 entry in ONUN order, x = its index among the entries drawn with the same material
        self.assertEqual((build / 'g1m' / '0x5583ad7d.bin').read_bytes(),
                         struct.pack('<16I', 1, 2, 1, 3, 0xAAAA0001, 2, 0, 1, 0, 7, 0, 21, 0, 22, 1, 23))
        self.assertEqual((build / 'g1m' / '0x5c3826bd.bin').read_bytes(),
                         struct.pack('<16I', 0xC0, 0, 3, 0, 0, 1, 0, 0, 0xC1, 0, 2, 0, 0, 1, 0, 0))
        self.assertIn('type4 x3 parse exact', n3_run('nuno4.py', build / 'g1m' / '0x5548953f.g1m').stdout)
        # the samurai registry from a given model, without counts
        (build / 'orig' / '0xedd65b47.bin').write_bytes(reg)
        (self.root / 'other model.g1m').write_bytes(model)
        n3_run('n3build/n3_registry.py', 'samurai', '--g1m', self.root / 'other model.g1m', '--no-counts', env=env)
        self.assertEqual(((build / 'g1m' / '0xedd65b47.bin').is_file(), (build / 'g1m' / '0xf48ad487.bin').exists()), (True, False))
        # refused: a registry that already lists type-4 entries, a material without submeshes
        (build / 'orig' / '0x5583ad7d.bin').write_bytes(struct.pack('<12I', 1, 2, 1, 1, 0xAAAA0001, 2, 0, 1, 0, 7, 0, 9))
        self.assertIn('already lists type-4', n3_run('n3build/n3_registry.py', 'ninja', env=env, ok=False).stderr)
        (build / 'orig' / '0x5583ad7d.bin').write_bytes(reg)
        (build / 'orig' / '0x5c3826bd.bin').write_bytes(counts + struct.pack('<8I', 0xC2, 0, 1, 0, 0, 1, 0, 0))
        self.assertIn('material 2 has no submeshes', n3_run('n3build/n3_registry.py', 'ninja', env=env, ok=False).stderr)

    def test_n3_locators_on_a_synthetic_package(self):
        k = n3_module('ktdata')
        gt = n3_module('g1m_tool')
        pkg = self.root / 'game package'
        m1, k1, t1, t2, names = 0x11110001, 0x22220001, 0x33330001, 0x33330002, 0x44440001
        kids = n3_kids([(0x1000, 0x77, [(0xA0, m1), (0xB0, 0x2000)]), (0x2000, 0x77, [(0xA0, k1)]),
                        (0x3001, 0x77, [(0xA0, t1)]), (0x3002, 0x77, [(0xA0, t2)])])
        model = ronin_g1m(((0, -1, (0, 0, 0)),), [N3_IDENTITY], [[(0, 1), (1, 2)]],
                          [((0, i, 0), [1] + [0] * 7, [0] * 8) for i in range(4)], [[(0, 0)]], [(0, 0, 0, 4, 0, 6)],
                          [0, 1, 2, 1, 2, 3])
        n3_package(pkg, [(k.CHARACTER_EDITOR_DB, k.KIDSOBJDB_TYPE, kids), (m1, N3_G1M, model),
                         (k1, N3_KTID, struct.pack('<4I', 0, 0x3001, 1, 0x3002)), (t1, N3_G1T, b'T1' * 300),
                         (t2, N3_G1T, b'T2' * 400), (names, N3_NAMES, b'\0\0KarinChest\0ninja_top\0')],
                   extra_rdx=((102, 0xF00000FF),))                         # a container the folder lacks
        for n in ('root.rdb', 'root.rdx'):
            (pkg / f'{n}.original').write_bytes((pkg / n).read_bytes())
        self.assertIn('records 6', n3_run('census.py', pkg).stdout)
        self.assertIn('rdx 3 missing 1', n3_run('missing.py', pkg).stdout)
        out = self.root / 'extracted'
        self.assertIn('ok 3 failed 0', n3_run('extract_many.py', pkg, out, hex(m1), hex(t1), hex(k1)).stdout)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ['0x11110001.g1m', '0x22220001.ktid', '0x33330001.g1t'])
        self.assertEqual((out / '0x11110001.g1m').read_bytes(), model)
        found = n3_run('ktid_find.py', pkg, hex(t1)).stdout
        self.assertIn("KTID 0x22220001 {0: '0x33330001', 1: '0x33330002'}", found)
        self.assertIn('matches 1', found)
        refs = n3_run('model_refs.py', pkg, hex(m1)).stdout
        self.assertIn('entry 0x00001000', refs)
        self.assertIn('  entry 0x00002000', refs)
        raw = n3_run('raw_ref.py', pkg, 'all', hex(t1)).stdout
        self.assertIn(f'in 0x{k.CHARACTER_EDITOR_DB:08X}', raw)
        self.assertIn('hits 1', raw)
        self.assertIn('entry 0x00003001 type 0x00000077', n3_run('alias_entry.py', pkg, hex(k.CHARACTER_EDITOR_DB), hex(t1)).stdout)
        alias = n3_run('alias_ktid.py', pkg, hex(k.CHARACTER_EDITOR_DB), '--ktid', hex(k1), '--tex', hex(t2)).stdout
        self.assertIn("KTID 0x22220001 [(0, '0x00003001', '0x33330001'), (1, '0x00003002', '0x33330002')]", alias)
        self.assertIn('alias object 0x00003002 -> 0x33330002', alias)
        params = n3_run('rec_params.py', pkg, hex(t1)).stdout
        self.assertIn('rdb params 4 030000a0', params)
        self.assertIn('params 8', params)
        self.assertIn('type 1 tex 0x33330001 size 600 used 1', n3_run('slot_defaults.py', pkg, '1', '2').stdout)
        n3_run('dump_names.py', pkg, self.root / 'names.txt')
        self.assertIn('KarinChest | ninja_top', (self.root / 'names.txt').read_text(encoding='utf-8'))
        # KTID edits write a new payload and never overwrite a file
        setref, repoint = self.root / 'set.ktid', self.root / 'repoint.ktid'
        n3_run('ktid_setref.py', pkg, hex(k1), setref, '1=0x3001')
        self.assertEqual(setref.read_bytes(), struct.pack('<4I', 0, 0x3001, 1, 0x3001))
        n3_run('ktid_setref.py', pkg, hex(k1), setref, '1=0x3001', ok=False)
        self.assertIn('slots not found: [7]', n3_run('ktid_setref.py', pkg, hex(k1), self.root / 'x.ktid', '7=0x3001', ok=False).stderr)
        n3_run('ktid_repoint.py', pkg, hex(k1), repoint, f'0={hex(t2)}')
        self.assertEqual(repoint.read_bytes(), struct.pack('<4I', 0, 0x3002, 1, 0x3002))
        # collapse: the listed models from the first search dir holding them; a missing one is reported
        hidden = self.root / 'hidden'
        hidden.mkdir()
        res = n3_run('collapse_set.py', hidden, '0x11110001', '0x99999999', '--from', self.root / 'nowhere', out).stdout
        self.assertIn('0x11110001 ok', res)
        self.assertIn('0x99999999 MISSING', res)
        h = (hidden / '0x11110001.g1m').read_bytes()
        self.assertEqual(len(h), len(model))
        self.assertTrue(all(gt.is_hidden(gt.parse(h), s) for s in gt.parse(h).submeshes))

    def test_n3_etw_reads_and_phase_tools(self):
        k = n3_module('ktdata')
        pkg = self.root / 'package'
        r1, r2, r3 = 0x11110001, 0x33330001, 0x33330002
        n3_package(pkg, [(r1, N3_G1M, b'm' * 300), (r2, N3_G1T, b'a' * 500), (r3, N3_G1T, b'b' * 700)])
        recs = k.parse_rdb(pkg / 'root.rdb', pkg / 'root.rdx')

        def row(eid, t, pid, **cols):           # tracerpt CSV row of Microsoft-Windows-Kernel-File
            r = [''] * 25
            r[0], r[1], r[8], r[15] = 'Microsoft-Windows-Kernel-File', eid, pid, str(t)
            for i, v in cols.items():
                r[int(i[1:])] = v
            return r

        dev = '\\Device\\HarddiskVolume3\\Games\\Nioh 3\\package\\'
        rows = [['Event Name', 'Type'],
                row('12', 10, '4242', c19='0xA', c24=dev + '0xf0000000.fdata'), row('12', 11, '4242', c19='0xB', c24=dev + '0xf0000001.fdata'),
                row('12', 12, '99', c19='0xC', c24=dev + '0xf0000000.fdata'),
                row('15', 20, '4242', c20='0xA', c18=hex(recs[r1].fdata_offset), c23='0x40'),
                row('12', 30, '4242', c24='\\Device\\HarddiskVolume3\\trace\\MARK_01_menu.txt'),
                row('15', 40, '4242', c20='0xB', c18=hex(recs[r2].fdata_offset), c23=hex(recs[r2].fdata_full_size)),
                row('15', 41, '99', c20='0xC', c18=hex(recs[r1].fdata_offset), c23='0x40'),
                row('12', 50, '4242', c24='\\Device\\HarddiskVolume3\\trace\\MARK_02_level.txt'),
                row('15', 60, '4242', c20='0xA', c18=hex(recs[r1].fdata_offset), c23=hex(1 << 20))]
        trace = self.root / 'trace file.csv'
        trace.write_text('\n'.join(', '.join(r) for r in rows) + '\n', encoding='utf-8')
        out = n3_run('etw_reads.py', trace, pkg, self.root / 'reads.json').stdout
        self.assertIn("game pid 4242 container opens {'4242': 2, '99': 1}", out)
        reads = json.loads((self.root / 'reads.json').read_text())
        phases = {p['name']: p['resources'] for p in reads['phases']}
        self.assertEqual(list(phases), ['before_01_menu', '01_menu', '02_level'])
        self.assertEqual({n: sorted(v) for n, v in phases.items()},
                         {'before_01_menu': ['0x11110001'], '01_menu': ['0x33330001'], '02_level': ['0x11110001', '0x33330002']})
        self.assertEqual((phases['01_menu']['0x33330001']['type'], phases['before_01_menu']['0x11110001']['bytes_read']), ('g1t', 64))
        common = n3_run('phase_diff.py', self.root / 'reads.json', 'g1m', 'before_01_menu', '02_level').stdout
        self.assertIn('g1m [1, 1] common 1', common)
        self.assertIn('1 only in 01_menu', n3_run('phase_only.py', self.root / 'reads.json', 'g1t', '01_menu', '02_level').stdout)
        self.assertIn('0 only in 02_level', n3_run('phase_only.py', self.root / 'reads.json', 'g1t', '02_level', '01_menu', '800').stdout)

    def test_n3_miaomiao_save_appearance(self):
        """Synthetic encrypted save: cipher round trip, apply / clear touch only the five armour slots and the checksum,
        unknown layouts are refused, and the CLI's --in-place writes a backup that restore puts back."""
        import random
        n3_need('numpy')
        import numpy as np
        m = n3_module('n3_miaomiao')
        # first keystream bytes of the fixed header key, checked against a real save ("RNNUSR" decrypts)
        self.assertEqual(m.header_keystream(16).tobytes().hex(), '31d530acb6d67a46c87cc851f5d4c3ca')
        rnd = random.Random(3)
        p = bytearray(m.SAVE_SIZE)
        p[:8] = m.MAGIC
        struct.pack_into('<QIIII', p, 0x10, 76561199999999999, m.HEADER_SIZE, m.BODY_SIZE, 1767225600, 0)
        struct.pack_into('<I', p, 0x28, 150)
        p[m.BODY_KEY_OFFSET:m.BODY_KEY_OFFSET + 64] = bytes(rnd.randrange(256) for _ in range(64))
        cur = m.RECORDS_START
        struct.pack_into('<II', p, cur, 0x938A61DD, 0x100)                 # some other record first
        cur += 8 + 0x100
        entry = 12 + 2 * m.APPEARANCE_SLOTS
        struct.pack_into('<III', p, cur, m.APPEARANCE_TAG, 4 + 2 * entry, 2)
        rec, offs = cur, {}
        for i, style in enumerate(m.STYLES):
            q = cur + 12 + i * entry
            struct.pack_into('<III', p, q, m.STYLE_ENTRY_TAG, 4 + 2 * m.APPEARANCE_SLOTS, m.APPEARANCE_SLOTS)
            values = [0x1234 + k if k % 3 == 0 else 0 for k in range(m.APPEARANCE_SLOTS)]
            values[32:37] = (0x1000 + i, 0, m.HIDDEN, 0x2000 + i, 0x3000 + i)
            struct.pack_into(f'<{m.APPEARANCE_SLOTS}H', p, q + 12, *values)
            offs[style] = q + 12
        struct.pack_into('<I', p, m.SEED_OFFSET, 0x7F45)
        struct.pack_into('<I', p, m.CHECKSUM_OFFSET, m.compute_checksum(bytes(p)))
        plain = bytes(p)
        cipher = m.encrypt(plain)
        self.assertNotEqual(cipher[:8], plain[:8])
        self.assertEqual(m.decrypt(cipher), plain)

        out, changes, count = m.make_candidate(cipher, 'karin')
        new = m.decrypt(out)
        allowed = {m.CHECKSUM_OFFSET + k for k in range(4)}
        for style in m.STYLES:
            for slot in range(m.APPEARANCE_SLOTS):
                o = offs[style] + 2 * slot
                if slot in m.ARMOR_SLOTS:
                    self.assertEqual(m.u16(new, o), m.KARIN_TARGETS[style][slot][0])
                    allowed |= {o, o + 1}
                else:                                                         # weapon looks untouched
                    self.assertEqual(m.u16(new, o), m.u16(plain, o))
        a, b, c = (np.frombuffer(x, np.uint8) for x in (plain, new, cipher))
        diff = set(np.flatnonzero(a != b).tolist())
        self.assertLessEqual(diff, allowed)
        self.assertEqual(diff, set(np.flatnonzero(c != np.frombuffer(out, np.uint8)).tolist()))
        self.assertEqual(count, len(diff))
        self.assertEqual(m.make_candidate(out, 'karin')[1:], ([], 0))
        cleared = m.make_candidate(out, 'clear')[0]
        self.assertTrue(all(m.u16(m.decrypt(cleared), offs[s] + 2 * k) == m.SHOW_EQUIPPED for s in m.STYLES for k in m.ARMOR_SLOTS))
        self.assertEqual(m.make_candidate(cleared, 'karin')[0], out)

        def broken(mutate):
            q = bytearray(plain); mutate(q)
            struct.pack_into('<I', q, m.CHECKSUM_OFFSET, m.compute_checksum(bytes(q)))
            return m.encrypt(bytes(q))
        flipped = bytearray(cipher); flipped[offs['ninja'] + 3] ^= 1           # checksum no longer matches
        for data in (bytes(flipped), cipher[:-1], broken(lambda q: struct.pack_into('<I', q, rec + 8, 3)),
                     broken(lambda q: struct.pack_into('<I', q, offs['ninja'] - 4, 41)),
                     broken(lambda q: struct.pack_into('<I', q, rec, 0x11111111))):
            with self.assertRaises(ValueError):
                m.make_candidate(data, 'karin')

        # command line: inspect, --out, and on Windows --in-place with backup + restore
        save = self.root / 'acc 1' / 'SAVEDATA00' / 'SAVEDATA.BIN'
        save.parent.mkdir(parents=True)
        save.write_bytes(cipher)
        self.assertIn('等级 150', n3_run('n3_miaomiao.py', 'inspect', save).stdout)
        n3_run('n3_miaomiao.py', 'apply', save, '--out', self.root / 'out.bin')
        self.assertEqual((self.root / 'out.bin').read_bytes(), out)
        self.assertEqual(save.read_bytes(), cipher)
        if os.name == 'nt':
            n3_run('n3_miaomiao.py', 'apply', save, '--in-place')
            self.assertEqual(save.read_bytes(), out)
            manifest, = (save.parent / 'MiaomiaoBackups').glob('*.json')
            n3_run('n3_miaomiao.py', 'restore', save, manifest)
            self.assertEqual(save.read_bytes(), cipher)

    def test_n3_provenance_and_portability(self):
        import hashlib
        import re
        kit = n3_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/nioh-3/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/nioh-3/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith(('Mods/Nioh3/tools/', 'Mods/Nioh3/release/Karin_Nioh3/',
                                                    'Mods/Nioh3/(session scratchpad)/')), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/nioh-3/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths, machine / user names or written-in sys.path entries; CRLF only where the original had it
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        crlf = set()
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotRegex(text.lower(), r'kln55mi|desktop-|baidusync|droylouo|tenoke|uuremote|nioh3work', rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
            self.assertIn(data.count(b'\r\n'), (0, data.count(b'\n')), rel)
            if b'\r\n' in data:
                crlf.add(rel.split('/', 2)[2])
        self.assertEqual(crlf, N3_CRLF)
        # case data: resource hashes and sha256 of the vanilla v2.0.0.2 resources only
        self.assertTrue(all(re.fullmatch(r'0x[0-9a-f]{8}', h) for h in (kit / 'configs' / 'collapse.txt').read_text().split()))
        vanilla = json.loads((kit / 'configs' / 'vanilla.json').read_text())
        self.assertTrue(vanilla and all(re.fullmatch(r'0x[0-9a-f]{8}', h) and re.fullmatch(r'[0-9a-f]{64}', s) for h, s in vanilla.items()))
        # not bundled: the test-machine shell helpers, .cmd wrappers, binaries, game data
        self.assertFalse([p for p in kit.rglob('*') if p.suffix in ('.sh', '.cmd', '.bat', '.exe', '.dll', '.g1m', '.g1t',
                                                                       '.fdata', '.zip') or 'remote' in p.parts])



TOTK_KIT = KITS / 'zelda-tears-of-the-kingdom'
# TotK kit scripts whose import (and --help) needs more than the standard library; byml7.py and assemble_package.py
# use the standard library only.
TOTK_DEPS = {'build_karin': ('numpy',), 'retarget': ('numpy',), 'tk': ('numpy',), 'fska': ('numpy',),
             'face_anim': ('numpy',), 'face_rig': ('numpy', 'scipy'), 'pose_test': ('numpy',), 'face_preview': ('numpy',),
             'swing_test': ('numpy',), 'mc': ('zstandard',), 'totkfs': ('zstandard',), 'package': ('zstandard',),
             'txtg': ('numpy', 'zstandard'), 'make_textures': ('numpy', 'PIL', 'zstandard'),
             'make_icons': ('numpy', 'PIL', 'zstandard')}
TOTK_SCRIPTS = ('build_karin', 'retarget', 'tk', 'mc', 'totkfs', 'txtg', 'byml7', 'fska', 'face_anim', 'face_rig',
                'make_textures', 'make_icons', 'package', 'pose_test', 'face_preview', 'swing_test', 'assemble_package')
TOTK_ARMOR_HASH = 0x754E8549          # String64Array of the armor pouch in progress.sav


def totk_missing(script):
    return [m for m in TOTK_DEPS.get(script, ()) if importlib.util.find_spec(m) is None]


def totk_kit():
    if not TOTK_KIT.is_dir():
        raise unittest.SkipTest('zelda-tears-of-the-kingdom is not included in this single-game export')
    return TOTK_KIT


def totk(name):
    """Import a TotK kit script; its sibling imports (retarget, tk, ...) must not resolve to another kit's module."""
    totk_kit()
    if totk_missing(name):
        raise unittest.SkipTest(f'{name} needs ' + ', '.join(totk_missing(name)))
    for n in TOTK_SCRIPTS:
        sys.modules.pop(n, None)
    return module('zelda-tears-of-the-kingdom', name)


def totk_murmur3(data, seed=0):
    """Reference MurmurHash3 x86_32 (the GameData flag-name hash)."""
    M = 0xFFFFFFFF
    c1, c2, h, n = 0xCC9E2D51, 0x1B873593, seed, len(data) // 4

    def mix(k):
        k = (k * c1) & M
        k = ((k << 15) | (k >> 17)) & M
        return (k * c2) & M
    for i in range(n):
        h ^= mix(int.from_bytes(data[4 * i:4 * i + 4], 'little'))
        h = ((h << 13) | (h >> 19)) & M
        h = (h * 5 + 0xE6546B64) & M
    tail = data[4 * n:]
    if tail:
        h ^= mix(int.from_bytes(tail, 'little'))
    h ^= len(data)
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & M
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & M
    return h ^ (h >> 16)


def totk_save(bools, arrays):
    """Synthetic progress.sav: magic, hash-table end at 8, (hash, value) entries from 0x20 with section markers
    (hash 0, value = type: 0 Bool, 17 String64Array); each String64Array value is the offset of u32 count + 64-byte names."""
    entries = [(0, 0)] + [(totk_murmur3(k.encode()), v) for k, v in bools.items()] + [(0, 17)]
    end = 0x20 + 8 * (len(entries) + len(arrays))
    blobs, offset = [], end
    for h, names in arrays:
        entries.append((h, offset))
        blob = struct.pack('<I', len(names)) + b''.join(n.encode().ljust(64, b'\0') for n in names)
        blobs.append(blob)
        offset += len(blob)
    head = struct.pack('<III', 0x01020304, 0, end).ljust(0x20, b'\0')
    return head + b''.join(struct.pack('<II', h, v) for h, v in entries) + b''.join(blobs)


def totk_names(data, offset):
    count = struct.unpack_from('<I', data, offset)[0]
    return [data[offset + 4 + 64 * i:offset + 68 + 64 * i].split(b'\0')[0].decode() for i in range(count)]


def totk_bool(data, name):
    h = totk_murmur3(name.encode())
    end = struct.unpack_from('<I', data, 8)[0]
    for o in range(0x20, end, 8):
        if struct.unpack_from('<I', data, o)[0] == h:
            return struct.unpack_from('<I', data, o + 4)[0]
    return None


class ZeldaTotkTools(unittest.TestCase):
    """Kit checks on synthetic data. Builds need TotkMdl (Switch Toolbox), Blender and a romfs dump; not run here."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding totk ')
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_totk_mc_sarc_and_restbl_roundtrip(self):
        mc, fs = totk('mc'), totk('totkfs')
        raw = bytes(range(256)) * 50 + b'tail'
        packed = mc.mc_compress(raw)
        self.assertEqual(packed[:8], b'MCPK\x01\x01\x00\x00')
        flags = struct.unpack_from('<I', packed, 8)[0]
        self.assertEqual((flags >> 5) << (flags & 0xF), 0x4000)   # decompressed size rounded up to 4 KB
        self.assertEqual(mc.mc_decompress(packed), raw)
        src = self.root / 'raw.bfres'
        src.write_bytes(raw)
        cli('zelda-tears-of-the-kingdom', 'mc', 'c', src, self.root / 'x.bfres.mc')
        cli('zelda-tears-of-the-kingdom', 'mc', 'd', self.root / 'x.bfres.mc', self.root / 'y.bfres')
        self.assertEqual((self.root / 'y.bfres').read_bytes(), raw)
        cli('zelda-tears-of-the-kingdom', 'mc', 'x', src, self.root / 'z', ok=False)
        # SARC: names sorted by hash, FRES data aligned to 4 KB, exact read-back
        files = {'Model/a.bfres': b'FRES' + bytes(60), 'Actor/b.byml': b'YB\x07\x00' + bytes(12), 'c.txt': b'hello'}
        sarc = fs.sarc_write(files)
        self.assertEqual(fs.sarc_read(sarc), files)
        self.assertEqual(sarc.index(b'FRES' + bytes(60)) % 0x1000, 0)
        self.assertEqual(struct.unpack_from('<I', sarc, 8)[0], len(sarc))
        self.assertEqual(fs.zs_decompress(fs.zs_compress(sarc)), sarc)
        # RESTBL: crc32 entries sorted, name entries for collisions; unchanged table round-trips byte for byte
        crc = {zlib.crc32(p.encode()): s for p, s in (('Model/a.bfres', 0x1000), ('TexToGo/b.txtg', 0x2000))}
        table = b'RESTBL' + struct.pack('<IIII', 1, 0xA0, len(crc), 1)
        table += b''.join(struct.pack('<II', c, crc[c]) for c in sorted(crc))
        table += b'Pack/Actor/x.pack'.ljust(0xA0, b'\0') + struct.pack('<I', 0x300)
        rt = fs.Restbl(table)
        self.assertEqual(rt.to_bytes(), table)
        self.assertEqual((rt.get('Model/a.bfres'), rt.get('Pack/Actor/x.pack'), rt.get('nope')), (0x1000, 0x300, None))
        rt.set('Model/new.bfres', 0x5000)
        rt.set('Pack/Actor/x.pack', 0x400)
        again = fs.Restbl(rt.to_bytes())
        self.assertEqual((again.get('Model/new.bfres'), again.get('Pack/Actor/x.pack'), len(again.crc)), (0x5000, 0x400, 3))

    def test_totk_retarget_stretch_and_radial(self):
        import numpy as np
        rt = totk('retarget')
        ps, pd = np.array([0.0, 0.5, 0.0]), np.array([0.1, 0.7, 0.0])
        d = np.array([0.0, -1.0, 0.0])
        T = rt.similarity(ps, pd, np.eye(3), 1.4, d, stretch=1.2, radial=1.1)
        apply = lambda x: (T @ np.append(x, 1.0))[:3]
        np.testing.assert_allclose(apply(ps), pd)
        # along the segment: s * stretch; across it: s * radial (v7c legs)
        np.testing.assert_allclose(apply(ps + [0, -0.1, 0]) - pd, [0, -0.1 * 1.4 * 1.2, 0])
        np.testing.assert_allclose(apply(ps + [0.1, 0, 0.05]) - pd, [0.1 * 1.4 * 1.1, 0, 0.05 * 1.4 * 1.1])
        # stretch 1 and radial 1: plain similarity, the direction is ignored
        np.testing.assert_allclose(rt.similarity(ps, pd, np.eye(3), 2.0, d)[:3, :3], 2 * np.eye(3))
        R = rt.rot_between(np.array([0, 1.0, 0]), np.array([1.0, 0, 0]))
        np.testing.assert_allclose(R @ [0, 1, 0], [1, 0, 0], atol=1e-12)
        self.assertAlmostEqual(float(np.linalg.det(R)), 1.0)

    def test_totk_swing_test_on_a_synthetic_head(self):
        totk_kit()
        if totk_missing('swing_test'):
            self.skipTest('swing_test needs numpy')
        import numpy as np
        # ear verts: negative weight on Momi_A_2_L above y 1.70 (Head takes the rest); one centre-bang vertex
        ear = [(0.07, 1.72, 0.0), (0.08, 1.80, 0.02), (0.087, 1.877, 0.046)]
        bang = (0.0, 1.58, 0.09)
        hair = {'name': 'KarinOri_Hair', 'pos': [list(p) for p in ear] + [list(bang)],
                'boneNames': [['Momi_A_2_L', 'Head']] * 4, 'boneWeights': [[-0.3, 1.3]] * 3 + [[0.3, 0.7]]}
        face = {'name': 'KarinOri_Face', 'pos': [[0, 1.6, 0.1]], 'boneNames': [['Head']], 'boneWeights': [[1.0]]}
        src = self.root / 'head.json'
        src.write_text(json.dumps({'models': [{'shapes': [hair, face]}]}))
        out = self.root / 'sw'
        out.mkdir()
        p = cli('zelda-tears-of-the-kingdom', 'swing_test', out, src, 'x')
        self.assertIn('L ear verts 3', p.stdout)
        self.assertIn('centre-bang verts 1', p.stdout)

        def hinge(deg):   # Momi_A_2_L: hinge about z through (0.100, 1.6055, 0.046)
            a = np.radians(deg)
            Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            c = np.array([0.100, 1.6055, 0.046])
            return lambda x: Rz @ (np.asarray(x) - c) + c
        posed = json.loads((out / 'sw_side30.json').read_text())['models'][0]['shapes']
        self.assertEqual([s['name'] for s in posed], ['KarinOri_Hair', 'KarinOri_Face'])
        got = np.array(posed[0]['pos'])
        m = hinge(30)
        want = [np.asarray(x) - 0.3 * (m(x) - np.asarray(x)) for x in ear] + [np.asarray(bang) + 0.3 * (m(bang) - np.asarray(bang))]
        np.testing.assert_allclose(got, want, atol=1e-9)
        # running (back hair) does not move ears that only borrow Momi_A_2 (v6d)
        np.testing.assert_allclose(json.loads((out / 'sw_run45.json').read_text())['models'][0]['shapes'][0]['pos'],
                                   hair['pos'], atol=1e-12)

    def test_totk_save_tool_on_a_synthetic_save(self):
        import shutil
        kit = totk_kit()
        exe = shutil.which('powershell') or shutil.which('pwsh')
        if not exe:
            self.skipTest('needs Windows PowerShell or pwsh')
        self.assertEqual(totk_murmur3(b'hello'), 0x248BFA47)       # public MurmurHash3 x86_32 test vector
        script = kit / 'release/tools/Give-KarinArmor.ps1'
        # the tool refuses to write while an emulator runs; its messages are in the console code page, so check here
        busy = subprocess.run([exe, '-NoProfile', '-NonInteractive', '-Command',
                               "@(Get-Process | Where-Object { $_.ProcessName -match "
                               "'^(yuzu|suyu|sudachi|citron|eden|torzu|Ryujinx)' }).Count"], capture_output=True, text=True)
        if busy.stdout.strip() != '0':
            self.skipTest(f'an emulator is running on this machine ({busy.stdout.strip()})')

        def run(path, *extra, ok=True):
            p = subprocess.run([exe, '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(script),
                                '-SavePath', str(path), '-BackupDir', str(self.root / 'bk'), *extra],
                               capture_output=True, text=True, errors='replace')
            self.assertEqual(p.returncode == 0, ok, p.stdout + p.stderr)
            return p
        pouch = ['Armor_001_Head', 'Armor_1061_Upper', '', 'Armor_002_Lower'] + [''] * 296
        bools = {'IsGet.Armor_1061_Head': 0, 'IsGetAnyway.Armor_1061_Head': 0, 'IsGet.Armor_1061_Lower': 0,
                 'IsGet.Armor_1061_Upper': 1, 'IsGet.Weapon_Sword_001': 0}
        other = (0x11111111, ['Weapon_Sword_001', 'Weapon_Sword_002'])
        for armor_hash in (TOTK_ARMOR_HASH, 0x22222222):   # by hash, and the fallback by content
            slot = self.root / f'case_{armor_hash:08x}' / 'slot_00'
            slot.mkdir(parents=True)
            save = slot / 'progress.sav'
            before = totk_save(bools, [other, (armor_hash, pouch)])
            save.write_bytes(before)
            (slot / 'caption.jpg').write_bytes(b'jpg')
            run(save, '-DryRun')
            self.assertEqual(save.read_bytes(), before)
            self.assertFalse((self.root / 'bk').exists())
            run(save)
            after = save.read_bytes()
            self.assertEqual(len(after), len(before))
            offset = struct.unpack_from('<I', before, struct.unpack_from('<I', before, 8)[0] - 4)[0]
            names = totk_names(after, offset)
            # empty slots only, in order; the Upper the save already has is skipped
            self.assertEqual(names[:6], ['Armor_001_Head', 'Armor_1061_Upper', 'Armor_1061_Head', 'Armor_002_Lower',
                                         'Armor_1061_Lower', ''])
            self.assertEqual(totk_names(after, struct.unpack_from('<I', before, struct.unpack_from('<I', before, 8)[0] - 12)[0]),
                             other[1])
            self.assertEqual([totk_bool(after, k) for k in bools], [1, 1, 1, 1, 0])
            changed = [i for i in range(len(before)) if before[i] != after[i]]
            allowed = set()
            for i in (2, 4):
                allowed |= set(range(offset + 4 + 64 * i, offset + 68 + 64 * i))
            for k in ('IsGet.Armor_1061_Head', 'IsGetAnyway.Armor_1061_Head', 'IsGet.Armor_1061_Lower'):
                o = before.index(struct.pack('<I', totk_murmur3(k.encode())))
                allowed |= set(range(o + 4, o + 8))
            self.assertTrue(changed and set(changed) <= allowed)
            backups = list((self.root / 'bk').iterdir())
            self.assertEqual(len(backups), 1)
            self.assertTrue(backups[0].name.startswith('slot_00_'))
            self.assertEqual((backups[0] / 'progress.sav').read_bytes(), before)
            self.assertEqual((backups[0] / 'caption.jpg').read_bytes(), b'jpg')
            run(save)                                       # a second run changes nothing and makes no backup
            self.assertEqual(save.read_bytes(), after)
            self.assertEqual(len(list((self.root / 'bk').iterdir())), 1)
            shutil.rmtree(self.root / 'bk')
        bad = self.root / 'bad.sav'
        bad.write_bytes(bytes(64))
        run(bad, ok=False)

    def test_totk_assemble_package_full_and_lite(self):
        import zipfile
        kit = totk_kit()
        mod = self.root / 'build' / '00_Karin_Original'
        (mod / 'romfs/Model').mkdir(parents=True)
        (mod / 'romfs/Model/a.bfres.mc').write_bytes(b'MCPK')
        related = self.root / 'related.zip'
        with zipfile.ZipFile(related, 'w') as z:
            z.writestr('load/01_Kalin_Base/romfs/Model/b.bfres.mc', b'base')
            z.writestr('load/02_Visuals_UltraCam/exefs/main.npdm', b'cam')
            z.writestr('sdmc/UltraCam/TOTK/settings.ini', b'ini')
        out = self.root / 'pkg'
        args = ('--mod', mod, '--related', related, '--version', 'vT', '--out', out)
        p = cli('zelda-tears-of-the-kingdom', 'assemble_package', *args)
        self.assertIn('Full: 9 files', p.stdout)
        self.assertIn('Lite: 8 files', p.stdout)
        title = 'load/0100F2C0115B6000'
        for edition in ('Full', 'Lite'):
            d = out / f'Karin_Original_{edition}_vT'
            self.assertEqual((d / f'{title}/00_Karin_Original/romfs/Model/a.bfres.mc').read_bytes(), b'MCPK')
            self.assertEqual((d / f'{title}/01_Kalin_Base').is_dir(), edition == 'Full')
            self.assertEqual((d / 'sdmc/UltraCam/TOTK/settings.ini').read_bytes(), b'ini')
            self.assertEqual((d / 'README.md').read_bytes(), (kit / 'release/README.md').read_bytes())
            for ps1 in ('Install.ps1', 'Give-KarinArmor.ps1'):
                self.assertEqual((d / 'tools' / ps1).read_bytes(), (kit / 'release/tools' / ps1).read_bytes())
            self.assertEqual((d / 'install.bat').read_bytes(),
                             b'@echo off\r\nchcp 65001 >nul\r\npowershell -NoProfile -ExecutionPolicy Bypass -File '
                             b'"%~dp0tools\\Install.ps1" %*\r\npause\r\n')
            self.assertIn(b'tools\\Give-KarinArmor.ps1', (d / 'give_armor.bat').read_bytes())
            files = sorted(f'{d.name}/' + q.relative_to(d).as_posix() for q in d.rglob('*') if q.is_file())
            self.assertEqual(sorted(zipfile.ZipFile(d.with_name(d.name + '.zip')).namelist()), files)
        # nothing is overwritten, and missing inputs are refused before anything is written
        cli('zelda-tears-of-the-kingdom', 'assemble_package', *args, ok=False)
        with zipfile.ZipFile(self.root / 'partial.zip', 'w') as z:
            z.writestr('load/02_Visuals_UltraCam/exefs/main.npdm', b'cam')
        p = cli('zelda-tears-of-the-kingdom', 'assemble_package', '--mod', mod, '--related', self.root / 'partial.zip',
                '--version', 'vT', '--out', self.root / 'pkg2', ok=False)
        self.assertIn('load/01_Kalin_Base', p.stderr)
        self.assertFalse((self.root / 'pkg2').exists())

    def test_totk_builders_need_the_work_tree(self):
        kit = totk_kit()
        text = (kit / 'scripts/build_karin.py').read_text(encoding='utf-8')
        # --help and the TOTK_WORK check come before the build folder is created
        self.assertLess(text.index('tk.need_work()'), text.index('os.makedirs(WORK'))
        self.assertIn("os.environ.get('TOTK_WORK')", (kit / 'scripts/tk.py').read_text(encoding='utf-8'))
        for name in ('face_anim', 'make_textures', 'make_icons', 'package', 'txtg'):
            self.assertIn("os.environ.get('TOTK_WORK')", (kit / f'scripts/{name}.py').read_text(encoding='utf-8'), name)
        for path in (kit / 'scripts').rglob('*.py'):
            ast.parse(path.read_text(encoding='utf-8'))
        if not totk_missing('build_karin'):
            env = dict(os.environ, TOTK_WORK=str(self.root / 'missing'))
            p = subprocess.run([sys.executable, '-B', str(kit / 'scripts/build_karin.py')], env=env,
                               capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('Set TOTK_WORK', p.stderr)
            self.assertFalse((self.root / 'missing').exists())
        # the C# projects take their dependency folders as MSBuild properties / an environment variable
        projects = {'tools/TotkMdl/TotkMdl.csproj': '$(SwitchToolboxDir)', 'tools/NxExtract/NxExtract.csproj': '$(LibHacDll)',
                    'tools/bphcl_probe/ptprobe.csproj': '$(PhysicsToolDir)'}
        for rel, prop in projects.items():
            self.assertIn(prop, (kit / rel).read_text(encoding='utf-8'), rel)
        self.assertIn('PHYSICSTOOL_DIR', (kit / 'tools/bphcl_probe/Program.cs').read_text(encoding='utf-8'))

    def test_totk_provenance_and_portability(self):
        import hashlib
        import re
        kit = totk_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/zelda-tears-of-the-kingdom/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/zelda-tears-of-the-kingdom/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith(('TotKWork/', 'Mods/王国之泪/Karin_Original/kit/',
                                                    'new file written for the portable kit')), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/zelda-tears-of-the-kingdom/' + s for s in bundled), sorted(r['path'] for r in rows))
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            text = (ROOT / rel).read_bytes().decode('utf-8-sig')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotRegex(text.lower(), r'kln55mi|desktop-|baidusync|droylouo|uuremote|totkwork', rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
        # not bundled: shell / batch wrappers (assemble_package.py writes the .bat files), binaries, game data
        self.assertFalse([p for p in kit.rglob('*') if p.suffix in ('.sh', '.cmd', '.bat', '.exe', '.dll', '.zip', '.mc',
                                                                       '.bfres', '.txtg', '.zs', '.sav', '.npz')])

N2_KIT = KITS / 'nioh-2'
# commands that import numpy / scipy before parsing their arguments (they are also imported as libraries); every
# other Nioh 2 command parses first, so its --help needs only the standard library
N2_DEPS = {'findmodel': ('numpy',), 'fa_mesh': ('numpy',), 'bones': ('numpy',), 'gamemesh': ('numpy',),
           'n2_skel': ('numpy',), 'n2_conform': ('numpy', 'scipy'), 'n2_build': ('numpy', 'scipy'),
           'n2_miaomiao': ('numpy',)}
N2_NOT_COMMANDS = ('common', 'simpy', 'test2')     # simcheck libraries: they load the build data when imported
N2_LOCAL_NAMES = ('g1m_tool', 'ktpack', 'n2lnk', 'fa_mesh', 'bones')    # g1m_tool: same name as the Ronin / Nioh 3 copy
# kit files that keep the original's CRLF line endings; every other kit file is LF
N2_CRLF = {'scripts/n2lnk.py', 'scripts/n2_build.py'} | {
    f'scripts/simcheck/{n}' for n in ('README.md', 'anim.py', 'anim2.py', 'common.py', 'simpy.py')}
N2_VS, N2_PS = '73278b6e00000000', 'b2f60a9e522cd98f'
N2_EQUIPPED = {'head': (0xDC89, 0xF4E5), 'torso': (0x0C1F, 0x591C), 'arms': (0xE6FE, 0x6B10),
               'waist': (0xAAC9, 0x741F), 'feet': (0x3C4C, 0x3C4C)}      # (item, current look)
N2_CELLS = {'head': 37, 'torso': 7, 'arms': 1, 'waist': 2, 'feet': 31}


def n2_missing(script):
    return [m for m in N2_DEPS.get(script, ()) if importlib.util.find_spec(m) is None]


def n2_kit():
    if not N2_KIT.is_dir():
        raise unittest.SkipTest('nioh-2 is not included in this single-game export')
    return N2_KIT


def n2_need(*mods):
    n2_kit()
    missing = [m for m in mods if importlib.util.find_spec(m) is None]
    if missing:
        raise unittest.SkipTest('pip install -r portable-kits/nioh-2/requirements.txt (missing ' + ', '.join(missing) + ')')


def n2_module(rel):
    """Kit module by path below scripts/; the kit's own module names (and other kits' g1m_tool) are dropped from
    sys.modules first so the Nioh 2 copies load"""
    path = n2_kit() / 'scripts' / f'{rel}.py'
    for name in N2_LOCAL_NAMES + (path.stem,):
        sys.modules.pop(name, None)
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = obj
    spec.loader.exec_module(obj)
    return obj


def n2_run(rel, *args, env=None, ok=True):
    """Run a kit script (path below scripts/) with none of the caller's N2_* variables (plus env)."""
    full = {k: v for k, v in os.environ.items() if not k.startswith('N2_')}
    full.update(env or {}, PYTHONIOENCODING='utf-8')
    process = subprocess.run([sys.executable, '-B', str(n2_kit() / 'scripts' / rel), *map(str, args)],
                             capture_output=True, text=True, encoding='utf-8', env=full, timeout=300)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{rel}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def n2_k300(entries):
    """archive_XX.lnk (n2lnk.py): 0x20-byte header ('K300', 0, u64 count, u64 file size, u64 alignment 0x800), count x
    (u64 offset, size, stored size, zip flag), entries 0x800-aligned. entries: (payload, zipped). A zipped payload is
    16 KB chunks: u32 (compressed size | 0x8000) + zlib data, or the raw size + the raw bytes when zlib does not shrink
    the chunk; every chunk padded to 16 bytes."""
    pos = -(-(0x20 + 32 * len(entries)) // 0x800) * 0x800
    first, table, blobs = pos, [], []
    for payload, zipped in entries:
        stored = payload
        if zipped:
            stored = bytearray()
            for i in range(0, len(payload), 0x4000):
                chunk = payload[i:i + 0x4000]
                z = zlib.compress(chunk)
                if len(z) < len(chunk):
                    stored += struct.pack('<I', len(z) | 0x8000) + z
                else:
                    stored += struct.pack('<I', len(chunk)) + chunk
                stored += bytes(-len(stored) % 16)
            stored = bytes(stored)
        table.append((pos, len(payload), len(stored), int(zipped)))
        blobs.append(stored + bytes(-len(stored) % 0x800))
        pos += len(blobs[-1])
    head = b'K300' + struct.pack('<IQQQ', 0, len(entries), pos, 0x800) + b''.join(struct.pack('<4Q', *t) for t in table)
    return head + bytes(first - len(head)) + b''.join(blobs)


def n2_ktpack(magic, items, extra=b''):
    """KT generic pack (ktpack.py): magic, u32 0x01010000, header size 0x30, total size, n, n, 0, offset table, size
    table, extra pack (or 0), 0; offsets relative to the pack, items 16-aligned, the extra pack after them"""
    n = len(items)
    pos = -(-(0x30 + 8 * n) // 16) * 16
    offs, body = [], b''
    for item in items:
        offs.append(pos + len(body))
        body += item + bytes(-len(item) % 16)
    px = pos + len(body) if extra else 0
    head = magic + struct.pack('<10I', 0x01010000, 0x30, pos + len(body) + len(extra), n, n, 0, 0x30, 0x30 + 4 * n, px, 0)
    head += struct.pack(f'<{n}I', *offs) + struct.pack(f'<{n}I', *map(len, items))
    return head + bytes(pos - len(head)) + body + extra


def n2_g1m():
    """ronin_g1m: 4 vertices (stride 36) on palette entries 0 / 1 (BLENDINDICES = entry x 3), two triangles"""
    verts = [((0, 100, 0), [1] + [0] * 7, [0] * 8), ((10, 100, 0), [0.5, 0.5] + [0] * 6, [0, 3] + [0] * 6),
             ((0, 110, 0), [0, 1] + [0] * 6, [0, 3] + [0] * 6), ((10, 110, 5), [1] + [0] * 7, [3] + [0] * 7)]
    eye = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    return ronin_g1m(((0, -1, (0, 0, 0)), (1, 0, (0, 100, 0))), [eye, eye], [[(0, 1)]], verts, [[(0, 0), (1, 1)]],
                     [(0, 0, 0, 4, 0, 6)], [0, 1, 2, 1, 3, 2])


def n2_game(root):
    """<root>/Nioh 2/archive/archive_00.lnk: e0 MDLTEXPK (G1M_PACK with the G1M, EXARG000 with a G1T; zipped), e1 the
    bare G1M (stored), e2 random bytes (zipped: raw chunks), e3 a stored entry with whole zero pages.
    Returns (game dir, G1M, its vertex buffer bytes, entries)."""
    import random
    g1m = n2_g1m()
    gt = n2_module('g1m_tool')
    vb = gt.parse(g1m).vertex_buffers[0]
    vbytes = g1m[vb['offset']:vb['offset'] + vb['stride'] * vb['count']]
    g1t = b'GT1G0600' + struct.pack('<4I', 40, 24, 0, 0) + bytes(16)
    pack = n2_ktpack(b'MDLTEXPK', [n2_ktpack(b'G1M_PACK', [g1m])], n2_ktpack(b'EXARG000', [g1t]))
    rnd = random.Random(2)
    entries = [(pack + bytes(40000), True), (g1m, False), (bytes(rnd.randrange(256) for _ in range(40000)), True),
               (b'\1' + bytes(4 * 4096) + b'\1', False)]
    game = root / 'Nioh 2'
    (game / 'archive').mkdir(parents=True)
    (game / 'archive' / 'archive_00.lnk').write_bytes(n2_k300(entries))
    return game, g1m, vbytes, entries


def n2_frame_dump(folder, vbytes, palettes):
    """3DMigoto frame analysis of skinned draws sharing one vertex / index buffer: per draw vb0 (.buf + .txt layout:
    POSITION0 f32 x3 @0, BLENDWEIGHT0 f16 x4 @12, BLENDINDICES0 u8 x4 @28, NORMAL0 unorm8 x4 @32), ib (R16, 6 indices),
    vs-cb0 (5 header float4 rows, then 3 rows per palette entry) and log.txt. palettes: {draw: [3x4 matrices]}"""
    folder.mkdir(parents=True)
    elems = [('POSITION', 'R32G32B32_FLOAT', 0), ('BLENDWEIGHT', 'R16G16B16A16_FLOAT', 12),
             ('BLENDINDICES', 'R8G8B8A8_UINT', 28), ('NORMAL', 'R8G8B8A8_UNORM', 32)]
    vtxt = 'stride: 36\nfirst vertex: 0\nvertex count: 4\ntopology: trianglelist\n' + ''.join(
        f'element[{i}]:\n  SemanticName: {s}\n  SemanticIndex: 0\n  Format: {f}\n  InputSlot: 0\n  AlignedByteOffset: {o}\n'
        f'  InputSlotClass: per-vertex\n  InstanceDataStepRate: 0\n' for i, (s, f, o) in enumerate(elems)) + '\nvertex-data:\n\n'
    itxt = 'byte offset: 0\nfirst index: 0\nindex count: 6\ntopology: trianglelist\nformat: DXGI_FORMAT_R16_UINT\n\n0 1 2\n1 3 2\n'
    log = ''
    for draw, pal in palettes.items():
        tail = f'-vs={N2_VS}-ps={N2_PS}'
        for slot, h, buf, txt in (('vb0', '1a2b3c4d', vbytes, vtxt), ('ib', '5e6f7a8b', struct.pack('<6H', 0, 1, 2, 1, 3, 2), itxt)):
            (folder / f'{draw:06d}-{slot}={h}{tail}.buf').write_bytes(buf)
            (folder / f'{draw:06d}-{slot}={h}{tail}.txt').write_text(txt)
        rows = [0.0] * 20 + [v for m in pal for r in m for v in r]
        (folder / f'{draw:06d}-vs-cb0={draw:08x}{tail}.buf').write_bytes(struct.pack(f'<{len(rows)}f', *rows))
        log += f'{draw:06d} DrawIndexed(IndexCount:6, StartIndexLocation:0, BaseVertexLocation:0)\n'
    (folder / 'log.txt').write_text(log)


def n2_save(m, seed=1, cells=None, equipped=None, flags=1):
    """decrypted SAVEDATA.BIN with the Complete Edition layout (n2_miaomiao.py): header, body sub-keys at 0x40,
    integrity flags, gear area, equipment table (the project's test_tool.py fixture)"""
    import random
    rnd = random.Random(seed)
    cells = dict(N2_CELLS, **(cells or {}))
    equipped = dict(N2_EQUIPPED, **(equipped or {}))
    p = bytearray(m.SAVE_SIZE)
    p[:8] = m.MAGIC
    p[8:12] = bytes.fromhex('00050221')
    struct.pack_into('<IIII', p, 0x10, 1638, m.HEADER_SIZE, m.BODY_SIZE, 0)
    struct.pack_into('<I', p, 0x20, 1767225600)
    struct.pack_into('<I', p, m.LEVEL_OFFSET, 258)
    p[m.BODY_KEY_OFFSET:m.BODY_KEY_OFFSET + 64] = bytes(rnd.randrange(256) for _ in range(64))
    for i in range(m.HEADER_SIZE, m.SAVE_SIZE, 4096):                  # some non-zero "game data"
        p[i:i + 8] = bytes(rnd.randrange(256) for _ in range(8))
    for off in m.INTEGRITY_FLAGS:
        p[off] = flags
    table = [13, 16, 0, 0, 0, 0, 0, 21, 38, 5, 4]
    for slot, index, _ in m.SLOTS:
        table[index] = cells[slot]
        if cells[slot] < m.GEAR_SLOTS:
            base = m.GEAR_START + m.GEAR_SIZE * cells[slot]
            struct.pack_into('>HH', p, base, *equipped[slot])
            p[base + 4:base + 24] = bytes.fromhex('0100c800c80078003c8601008000000105000000')
    struct.pack_into(f'<{m.EQUIP_COUNT}I', p, m.EQUIP_TABLE, *table)
    return bytes(p)


class Nioh2Tools(unittest.TestCase):
    """Synthetic K300 archives, KT packs, a G1M, a 3DMigoto frame analysis and save files. Real work needs the game's
    archive/ folder, a frame dump on the game machine, the build inputs (N2_BUILD), texconv and the Mod Enabler's
    d3dcompiler_46.dll; the builder and the offline checks were compared with the project originals on real data
    (VALIDATION.md)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='modding nioh 2 ')
        self.root = Path(self.temp.name)

    def tearDown(self): self.temp.cleanup()

    @classmethod
    def tearDownClass(cls):
        for name in N2_LOCAL_NAMES + ('n2_build', 'n2_miaomiao', 'n2_armor', 'gamemesh'):
            sys.modules.pop(name, None)

    def test_n2_help_subfolders_and_build_dir(self):
        kit = n2_kit()
        scripts = sorted(p for d in ('checks', 'simcheck') for p in (kit / 'scripts' / d).glob('*.py')
                         if p.stem not in N2_NOT_COMMANDS)
        self.assertEqual(len(scripts), 12)                # 2 checks + 10 simcheck commands
        from concurrent.futures import ThreadPoolExecutor
        rels = [p.relative_to(kit / 'scripts').as_posix() for p in scripts]
        with ThreadPoolExecutor(8) as pool:          # the top-level scripts are in test_all_cli_help
            for rel, process in zip(rels, pool.map(lambda rel: n2_run(rel, '--help'), rels)):
                self.assertIn('usage:', process.stdout, rel)
        # without N2_BUILD the checks stop before reading anything, naming the variable
        needs = ['checks/simtest.py', 'checks/eartest.py', 'check_skin.py']
        if importlib.util.find_spec('numpy'):        # simcheck: common.py checks it after importing numpy
            needs += ['simcheck/rest_check.py', 'simcheck/tailtune.py']
        for rel in needs:
            self.assertIn('N2_BUILD is not set', n2_run(rel, ok=False).stderr, rel)
        # the help of the builder, the archive and frame-dump tools names their positional inputs
        for rel, words in (('n2_build.py', ('work_dir', '--texconv')), ('findmodel.py', ('--game-dir', 'N2_GAME_DIR')),
                           ('n2lnk.py', ('index', 'extract', 'many', 'locate'))):
            if not n2_missing(Path(rel).stem):
                out = n2_run(rel, '--help').stdout
                self.assertTrue(all(w in out for w in words), (rel, out))

    def test_n2_k300_archive_ktpack_and_verify(self):
        game, g1m, vbytes, entries = n2_game(self.root)
        adir = game / 'archive'
        # n2lnk: index, extract, many, locate
        n2_run('n2lnk.py', 'index', adir, self.root / 'index.jsonl')
        index = [json.loads(l) for l in (self.root / 'index.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual([(r['e'], r['size'], r['zip']) for r in index], [(i, len(p), int(z)) for i, (p, z) in enumerate(entries)])
        self.assertEqual([bytes.fromhex(r['magic'])[:8] for r in index[:2]], [b'MDLTEXPK', g1m[:8]])
        self.assertTrue(struct.unpack_from('<I', bytes.fromhex(index[0]['zhead']))[0] & 0x8000)      # a zlib chunk first
        for e, (payload, _) in enumerate(entries):
            n2_run('n2lnk.py', 'extract', adir, 0, e, self.root / f'e{e}.bin')
            self.assertEqual((self.root / f'e{e}.bin').read_bytes(), payload, e)
        (self.root / 'list.txt').write_text('0 1 bare.g1m\n0 2\n\n', encoding='utf-8')
        n2_run('n2lnk.py', 'many', adir, self.root / 'list.txt', self.root / 'many out')
        self.assertEqual(sorted(p.name for p in (self.root / 'many out').iterdir()), ['00_000002.bin', 'bare.g1m'])
        self.assertEqual((self.root / 'many out' / 'bare.g1m').read_bytes(), g1m)
        # locate: the first entry whose [offset, offset + max(stored, size)) holds the offset (a compressed entry's
        # span reaches past its stored bytes, as in the original), so probe the last entry
        self.assertEqual(n2_run('n2lnk.py', 'locate', adir, 0, hex(index[3]['off'] + 100)).stdout.split()[:2], ['0', '3'])
        self.assertIn('usage:', n2_run('n2lnk.py', ok=False).stderr)
        # ktpack: models / textures of an MDLTEXPK, a G1M_PACK and a bare G1M
        kp = n2_module('ktpack')
        pack = entries[0][0]
        (mo, ms), = kp.models(pack)
        self.assertEqual(pack[mo:mo + ms], g1m)
        (to, ts), = kp.textures(pack)
        self.assertEqual(pack[to:to + 4], b'GT1G')
        self.assertEqual(kp.models(g1m), [(0, len(g1m))])
        self.assertEqual(kp.models(n2_ktpack(b'G1M_PACK', [g1m, g1m]))[1][1], len(g1m))
        self.assertEqual((kp.models(b'EXARG000' + bytes(40)), kp.textures(g1m)), ([], []))
        # g1m_index: one fingerprint per model vertex buffer (the MDLTEXPK and the bare G1M); --zip-only
        import hashlib
        n2_run('g1m_index.py', adir, self.root / 'index.jsonl', self.root / 'vb.jsonl')
        vbs = [json.loads(l) for l in (self.root / 'vb.jsonl').read_text(encoding='utf-8').splitlines()]
        fp = hashlib.sha1(vbytes[:96]).hexdigest()[:16]
        self.assertEqual([(r['e'], r['model'], r['vb'], r['stride'], r['count'], r['fp']) for r in vbs],
                         [(0, 0, 0, 36, 4, fp), (1, 0, 0, 36, 4, fp)])
        self.assertEqual(vbs[0]['g1m_off'], mo)
        n2_run('g1m_index.py', adir, self.root / 'index.jsonl', self.root / 'zip.jsonl', '--zip-only')
        self.assertEqual([json.loads(l)['e'] for l in (self.root / 'zip.jsonl').read_text(encoding='utf-8').splitlines()], [0])
        # n2verify: clean archive (a stored entry with zero pages is only flagged), a loose file, then a broken chunk
        (game / 'data.bin').write_bytes(b'\1' + bytes(3 * 4096))
        n2_run('n2verify.py', game, self.root / 'verify.txt')
        log = (self.root / 'verify.txt').read_text(encoding='utf-8')
        self.assertIn('archive_00: 4 entries, bad 0, zero-page flags 1', log)
        self.assertIn('ZEROPAGE a00 e3 raw size 16386', log)
        self.assertIn('file data.bin: 12289 bytes, zero pages 2', log)
        self.assertRegex(log, r'DONE bad=0 ')
        lnk = bytearray((adir / 'archive_00.lnk').read_bytes())
        lnk[index[0]['off'] + 8] ^= 0xFF                                   # inside the first zlib stream
        (adir / 'archive_00.lnk').write_bytes(bytes(lnk))
        n2_run('n2verify.py', game, self.root / 'verify2.txt')
        log = (self.root / 'verify2.txt').read_text(encoding='utf-8')
        self.assertRegex(log, r'BAD a00 e0 off ')
        self.assertRegex(log, r'DONE bad=1 ')

    def test_n2_frame_dump_match_and_skeleton(self):
        n2_need('numpy')
        import numpy as np
        game, g1m, vbytes, _ = n2_game(self.root)
        n2_run('n2lnk.py', 'index', game / 'archive', self.root / 'index.jsonl')
        n2_run('g1m_index.py', game / 'archive', self.root / 'index.jsonl', self.root / 'vb.jsonl')
        eye = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]
        lift = [[1, 0, 0, 0], [0, 1, 0, 5], [0, 0, 1, 0]]
        turn = [[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0]]
        fa = self.root / 'FrameAnalysis 1'
        n2_frame_dump(fa, vbytes, {7: [eye, lift], 9: [lift, turn]})
        # fa_parse: per-draw shaders, hashes, layouts, counts
        out = n2_run('fa_parse.py', fa, '--json', self.root / 'fa.json').stdout
        self.assertRegex(out, r'(?m)^   7 vs=73278b6e00000000 ps=b2f60a9e522cd98f ib=5e6f7a8b first=0 cnt=6 vb0=1a2b3c4d s36 n4 SKIN')
        draws = {d['draw']: d for d in json.loads((self.root / 'fa.json').read_text())}
        self.assertEqual(draws[9]['vb0']['layout'], ['POSITION0:R32G32B32_FLOAT@0+0', 'BLENDWEIGHT0:R16G16B16A16_FLOAT@0+12',
                                                     'BLENDINDICES0:R8G8B8A8_UINT@0+28', 'NORMAL0:R8G8B8A8_UNORM@0+32'])
        self.assertEqual(draws[7]['calls'], ['DrawIndexed(IndexCount:6, StartIndexLocation:0, BaseVertexLocation:0)'])
        fm = n2_module('fa_mesh')
        mesh = fm.load_draw(str(fa), draws[7])
        self.assertEqual(mesh['POSITION0'].tolist(), [[0, 100, 0], [10, 100, 0], [0, 110, 0], [10, 110, 5]])
        self.assertEqual(mesh['tris'].tolist(), [[0, 1, 2], [1, 3, 2]])
        self.assertEqual(mesh['BLENDINDICES0'][:, :2].tolist(), [[0, 0], [0, 3], [0, 3], [3, 0]])
        # fa_list: one row for the (vb0, ib) pair, both draws listed
        rows = n2_run('fa_list.py', fa, self.root / 'fa.json').stdout.splitlines()
        self.assertEqual(rows[-1], '1')
        self.assertTrue(rows[0].startswith('7 73278b6e b2f60a9e 1a2b3c4d - 5e6f7a8b 4 2 ') and rows[0].endswith(' 3 [7, 9]'), rows)
        # fa_match by fingerprint, findmodel by vertex count + decoded positions (archive, cache, N2_GAME_DIR)
        out = n2_run('fa_match.py', fa, self.root / 'fa.json', self.root / 'vb.jsonl').stdout
        self.assertEqual(out.strip(), '7 vb0 1a2b3c4d stride 36 n 4 -> [(0, 0, 0, 0, 4), (0, 1, 0, 0, 4)]')
        args = (fa, self.root / 'fa.json', self.root / 'vb.jsonl', self.root / 'hits.json', 7)
        self.assertIn('N2_GAME_DIR is not set', n2_run('findmodel.py', *args, ok=False).stderr)
        n2_run('findmodel.py', *args, '--cache', self.root / 'cache', env={'N2_GAME_DIR': str(game)})
        hits = json.loads((self.root / 'hits.json').read_text())
        self.assertEqual([(h['a'], h['e'], h['model'], h['vb']) for h in hits['7']], [(0, 0, 0, 0), (0, 1, 0, 0)])
        self.assertEqual(sorted(p.name for p in (self.root / 'cache').iterdir()), ['00_00000.bin', '00_00001.bin'])
        (self.root / 'hits.json').unlink()
        n2_run('findmodel.py', *args, '--cache', self.root / 'cache')            # from the cache, no game folder
        self.assertEqual(json.loads((self.root / 'hits.json').read_text()), hits)
        # bones.py: palette matrices matched across draws -> global ids; gamemesh: per-vertex global ids
        n2_run('bones.py', fa, self.root / 'fa.json', self.root / 'bones.json', 7, 9)
        bones = json.loads((self.root / 'bones.json').read_text())
        self.assertEqual({d: {e: v['gid'] for e, v in t['entries'].items()} for d, t in bones['draws'].items()},
                         {'7': {'0': 0, '1': 1}, '9': {'0': 1, '1': 2}})
        self.assertEqual([bones['draws']['7']['entries'][e]['mass'] for e in '01'], [1.5, 2.5])
        self.assertEqual(np.array(bones['mats']).tolist(), [eye, lift, turn])
        gm = n2_module('gamemesh').load(str(fa), str(self.root / 'fa.json'), str(self.root / 'bones.json'), [9])
        self.assertEqual(gm[9]['gid'][:, :2].tolist(), [[1, 1], [1, 2], [1, 2], [2, 1]])
        self.assertEqual(gm[9]['w'][1, :2].tolist(), [0.5, 0.5])
        # n2_skel: a joint is where the parent and child matrices agree (neck: gid 2 -> 3 rotates about q)
        q = np.array([0.0, 156.0, 0.5])
        R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
        mats = [np.c_[np.eye(3), np.zeros(3)].tolist()] * 9
        mats[3] = np.c_[R, q - R @ q].tolist()
        (self.root / 'skel.json').write_text(json.dumps({'mats': mats, 'draws': {}}))
        n2_run('n2_skel.py', self.root / 'skel.json', self.root / 'joints.json')
        joints = json.loads((self.root / 'joints.json').read_text())
        self.assertLess(np.abs(np.array(joints['joints']['neck']) - q).max(), 0.05)
        self.assertEqual(joints['joints']['clav_L'], [4.0, 150.0, 0.0])          # both identity: the seed
        self.assertEqual(joints['labels']['head'], 8)

    def test_n2_build_texconv_and_weights(self):
        from unittest import mock
        n2_need('numpy', 'scipy')
        with mock.patch.dict(os.environ):
            os.environ.pop('N2_TEXCONV', None)
            nb = n2_module('n2_build')
            self.assertIsNone(nb.TEXCONV)
            work = self.root / 'work dir'
            with self.assertRaises(FileNotFoundError):                      # stops at fa3/fa3.json, after texconv
                nb.main(str(work), str(self.root / 'out'))
            self.assertEqual(nb.TEXCONV, str(work / 'texconv' / 'texconv.exe'))
            nb.TEXCONV = None
            with self.assertRaises(FileNotFoundError):
                nb.main(str(work), str(self.root / 'out'), str(self.root / 'tc.exe'))
            self.assertEqual(nb.TEXCONV, str(self.root / 'tc.exe'))
        # f16 weights: strongest first, the last weight makes the sum exactly 1, padding repeats the first bone
        ids, w = nb.pack_weights({'g1': 0.3, 'g2': 0.6, 'g3': 0.1, 'g4': 0.00001}, 4)
        self.assertEqual((ids, sum(w), w[3]), (['g2', 'g1', 'g3', 'g2'], 1.0, 0.0))
        nb.dds_const(str(self.root / 'c.dds'), [10, 20, 30, 40])
        d = (self.root / 'c.dds').read_bytes()
        self.assertEqual((d[:4], d[84:88], struct.unpack_from('<I', d, 128)[0], len(d), d[148:152]),
                         (b'DDS ', b'DX10', 28, 148 + 64, bytes([10, 20, 30, 40])))

    def test_n2_miaomiao_save_appearance(self):
        n2_need('numpy')
        import numpy as np
        m = n2_module('n2_miaomiao')
        # first keystream bytes of the fixed header key: the Nioh 1 / Nioh 3 value (the Nioh 3 one decrypts real saves)
        self.assertEqual(m.header_keystream(16).tobytes().hex(), '31d530acb6d67a46c87cc851f5d4c3ca')
        plain = n2_save(m)
        cipher = m.encrypt(plain)
        self.assertNotEqual(cipher[:8], m.MAGIC)
        self.assertEqual(m.decrypt(cipher), plain)
        for data in (b'\0' * 100, bytes(m.SAVE_SIZE)):
            with self.assertRaises(ValueError):
                m.decrypt(data)
        # apply: only the five look fields and the four integrity flags change, CTR keeps the delta in place
        out, report, count = m.make_candidate(cipher, 'karin')
        self.assertEqual([r['slot'] for r in report], ['手', '腰', '胴', '脚', '头'])      # by offset
        new = m.decrypt(out)
        info = m.validate(new)
        allowed = set(m.INTEGRITY_FLAGS)
        for slot, _, _ in m.SLOTS:
            s = info['slots'][slot]
            self.assertEqual((s['look'], s['item']), (m.KARIN_TARGETS[slot], N2_EQUIPPED[slot][0]))
            allowed |= {s['offset'], s['offset'] + 1}
        self.assertEqual(info['flags'], [0, 0, 0, 0])
        a, b, c, o = (np.frombuffer(x, np.uint8) for x in (plain, new, cipher, out))
        diff = set(np.flatnonzero(a != b).tolist())
        self.assertLessEqual(diff, allowed)
        self.assertEqual(diff, set(np.flatnonzero(c != o).tolist()))
        self.assertEqual(count, len(diff))
        self.assertEqual(m.make_candidate(out, 'karin'), (out, [], 0))                     # idempotent
        done = {slot: (N2_EQUIPPED[slot][0], m.KARIN_TARGETS[slot]) for slot in N2_EQUIPPED}
        self.assertEqual(m.make_candidate(m.encrypt(n2_save(m, equipped=done)), 'karin')[1:], ([], 0))   # flags kept
        cleared, report, _ = m.make_candidate(out, 'clear')
        self.assertEqual(len(report), 4)               # the torso item is the Hayabusa robe itself: its own look
        self.assertTrue(all(m.validate(m.decrypt(cleared))['slots'][s]['look'] == N2_EQUIPPED[s][0] for s in N2_EQUIPPED))
        _, lines = m.describe(out)
        self.assertIn('五个部位都已是 Karin 需要的外观。', lines)
        # refusals: empty slot, item of another slot, unknown flag values, unknown items
        for kw, msg in ((dict(cells={'head': 0xFFFFFFFF}), '头部位没有穿护甲'),
                        (dict(cells={'feet': 600}, equipped={'feet': (0, 0)}), '脚部位没有穿护甲'),
                        (dict(equipped={'head': (0x0C1F, 0x0C1F)}), '部位和物品类型对不上'),
                        (dict(flags=7), '完整性标志'),
                        (dict(equipped={s: (0x0001, 0x0001) for s in N2_EQUIPPED}), '大多无法识别')):
            with self.assertRaisesRegex(ValueError, msg):
                m.validate(n2_save(m, **kw))
        # command line: inspect, --out, refusal of BACKUP.BIN, and on Windows --in-place with backup + restore
        save = self.root / '1638' / 'SAVEDATA00' / 'SAVEDATA.BIN'
        save.parent.mkdir(parents=True)
        save.write_bytes(cipher)
        self.assertIn('等级 258', n2_run('n2_miaomiao.py', 'inspect', save).stdout)
        n2_run('n2_miaomiao.py', 'apply', save, '--out', self.root / 'out.bin')
        self.assertEqual(((self.root / 'out.bin').read_bytes(), save.read_bytes()), (out, cipher))
        (save.parent / 'BACKUP.BIN').write_bytes(cipher)
        self.assertIn('SAVEDATA.BIN', n2_run('n2_miaomiao.py', 'apply', save.parent / 'BACKUP.BIN', '--in-place', ok=False).stderr)
        if os.name == 'nt':
            n2_run('n2_miaomiao.py', 'apply', save, '--in-place')
            self.assertEqual(save.read_bytes(), out)
            manifest, = (save.parent / 'MiaomiaoBackups').glob('*.json')
            self.assertEqual(json.loads(manifest.read_text(encoding='utf-8'))['status'], 'verified')
            n2_run('n2_miaomiao.py', 'restore', save, manifest)
            self.assertEqual(save.read_bytes(), cipher)

    def test_n2_provenance_and_portability(self):
        import hashlib
        import re
        kit = n2_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/nioh-2/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/nioh-2/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertTrue(r['source'].startswith(('Mods/Nioh2/_build/tools/', 'Mods/Nioh2/tools/n2miaomiao/')), r['source'])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/nioh-2/' + s for s in bundled), sorted(r['path'] for r in rows))
        # the shared KT module stays byte-identical to the other kits' copies
        for other in ('rise-of-the-ronin', 'nioh-3'):
            if (KITS / other / 'scripts' / 'g1m_tool.py').is_file():
                self.assertEqual((kit / 'scripts' / 'g1m_tool.py').read_bytes(), (KITS / other / 'scripts' / 'g1m_tool.py').read_bytes())
        # no machine paths, machine / user names or written-in sys.path entries; CRLF only where the original had it
        drive = re.compile(r'(?i)(?<![\w<])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        crlf = set()
        for rel in files:
            data = (ROOT / rel).read_bytes()
            text = data.decode('utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotRegex(text.lower(), r'kln55mi|desktop-|baidusync|droylouo|tenoke|uuremote|nioh2work', rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
            self.assertIn(data.count(b'\r\n'), (0, data.count(b'\n')), rel)
            if b'\r\n' in data:
                crlf.add(rel.split('/', 2)[2])
        self.assertEqual(crlf, N2_CRLF)
        # not bundled: one-off probes, .cmd wrappers, binaries, game data, frame dumps, build outputs
        self.assertFalse([p for p in kit.rglob('*') if p.suffix in ('.sh', '.cmd', '.bat', '.exe', '.dll', '.zip', '.hlsl',
                                                                       '.dds', '.png', '.vb', '.ib', '.buf', '.npz', '.bin')])
        self.assertFalse([p for p in kit.rglob('*.py') if p.stem in ('cmpvb', 'mwheads', 'mwheads2', 'survey', 'findcount',
                                                                    'lidscan', 'test_tool')])


# --- RE Engine proportion retarget (common, format-free) ------------------------------------------
RPR_JOINTS = [  # name, parent, position (Y up, metres); A-pose arms 45 degrees down
    ('root', None, (0, 0, 0)), ('Hip', 'root', (0, 1.0, 0)), ('Spine_0', 'Hip', (0, 1.001, 0)),
    ('Spine_1', 'Spine_0', (0, 1.2, 0)), ('Spine_2', 'Spine_1', (0, 1.4, 0)), ('Neck', 'Spine_2', (0, 1.5, 0)),
    ('Head', 'Neck', (0, 1.6, 0)), ('Sword', 'Hip', (0.2, 1.0, 0.1))]
for _s, _x in (('L_', 1.0), ('R_', -1.0)):
    _d = (_x * math.sqrt(0.5), -math.sqrt(0.5), 0.0)
    _ua = (_x * 0.18, 1.45, 0.0)
    _fa = tuple(_ua[i] + 0.30 * _d[i] for i in range(3))
    _ha = tuple(_fa[i] + 0.25 * _d[i] for i in range(3))
    RPR_JOINTS += [
        (_s + 'Shoulder', 'Spine_2', (_x * 0.05, 1.45, 0)), (_s + 'UpperArm', _s + 'Shoulder', _ua),
        (_s + 'Twist', _s + 'UpperArm', tuple(_ua[i] + 0.15 * _d[i] + (0.01 if i == 2 else 0) for i in range(3))),
        (_s + 'Forearm', _s + 'UpperArm', _fa), (_s + 'Hand', _s + 'Forearm', _ha),
        (_s + 'IndexF1', _s + 'Hand', tuple(_ha[i] + 0.06 * _d[i] + (0.02 if i == 2 else 0) for i in range(3))),
        (_s + 'PinkyF1', _s + 'Hand', tuple(_ha[i] + 0.05 * _d[i] - (0.02 if i == 2 else 0) for i in range(3))),
        (_s + 'Thigh', 'Hip', (_x * 0.1, 0.95, 0)), (_s + 'Shin', _s + 'Thigh', (_x * 0.1, 0.5, 0)),
        (_s + 'Foot', _s + 'Shin', (_x * 0.1, 0.08, 0)), (_s + 'Toe', _s + 'Foot', (_x * 0.1, 0.02, 0.12))]
RPR_HELPERS = {'root', 'Sword', 'L_Twist', 'R_Twist'}


def rpr_native(m):
    import numpy as np
    names = [j[0] for j in RPR_JOINTS]
    parents = [names.index(j[1]) if j[1] else -1 for j in RPR_JOINTS]
    world = np.zeros((len(names), 4, 4))
    for i, (_, _, pos) in enumerate(RPR_JOINTS):
        world[i] = np.eye(4)
        # arbitrary native joint frames: the method must not care what they are
        world[i][:3, :3] = m.axis_angle((math.sin(i), math.cos(i), 0.5), 0.3 * i)
        if names[i] == 'Spine_1':
            world[i][:3, :3] *= 1.1      # a non-1 scale must survive read-back
        world[i][:3, 3] = pos
    return m.Skeleton(names, parents, world)


def rpr_plan(m, native):
    mapping = {n: n for n in native.names if n not in RPR_HELPERS}
    aim = {'Hip': 'Spine_0', 'Spine_2': 'Neck', 'L_Hand': 'L_IndexF1', 'R_Hand': 'R_IndexF1'}
    roll = {'L_Hand': ('L_IndexF1', 'L_PinkyF1'), 'R_Hand': ('R_IndexF1', 'R_PinkyF1')}
    return m.Plan(mapping, aim, roll, {'Hip'})


def rpr_positions(native):
    import numpy as np
    return {n: native.world[i][:3, 3].copy() for i, n in enumerate(native.names)}


class REProportionRetarget(unittest.TestCase):
    def setUp(self):
        if importlib.util.find_spec('numpy') is None:
            self.skipTest('numpy not installed')
        self.m = module('common', 're_proportion_retarget')
        self.native = rpr_native(self.m)
        self.plan = rpr_plan(self.m, self.native)

    def test_rpr_identity_source_changes_nothing(self):
        import numpy as np
        r = self.m.solve(self.native, rpr_positions(self.native), self.plan)
        self.assertLess(np.max(np.abs(r['world'] - self.native.world)), 1e-9)
        for name, g in r['geometry'].items():
            self.assertLess(np.max(np.abs(g - np.eye(4))), 1e-9, name)
        gates = self.m.check(self.native, r)
        self.assertTrue(gates['passed'], gates['errors'])
        self.assertEqual(r['degenerate'], ['Hip'])           # the 1 mm Hip -> Spine_0
        self.assertEqual(r['kind']['Spine_0'], 'branch')

    def test_rpr_tpose_source_with_native_lengths_lands_on_native_rest(self):
        import numpy as np
        src = rpr_positions(self.native)
        for s, angle in (('L_', math.pi / 4), ('R_', -math.pi / 4)):
            pivot = src[s + 'UpperArm'].copy()
            turn = self.m.axis_angle((0, 0, 1), angle)
            for n in ('Forearm', 'Hand', 'IndexF1', 'PinkyF1'):
                src[s + n] = pivot + turn @ (src[s + n] - pivot)
        r = self.m.solve(self.native, src, self.plan)
        self.assertLess(np.max(np.abs(r['world'] - self.native.world)), 1e-9)
        # source geometry at the T-pose hand is carried onto the native (A-pose) hand
        moved, _ = self.m.bake([src['L_Hand']], [[0]], [[1.0]], [r['geometry']['L_Forearm']])
        self.assertLess(np.max(np.abs(moved[0] - self.native.world[self.native.index['L_Hand']][:3, 3])), 1e-9)
        # terminal joints inherit their parent's rotation explicitly, never a silent identity
        self.assertTrue(np.allclose(r['rotation']['L_IndexF1'], r['rotation']['L_Hand']))
        self.assertFalse(np.allclose(r['rotation']['L_IndexF1'], np.eye(3)))
        self.assertIn('inherit', r['kind']['L_IndexF1'])

    def test_rpr_lengths_change_translations_only(self):
        import numpy as np
        src = rpr_positions(self.native)
        for s in ('L_', 'R_'):
            ua, fa = src[s + 'UpperArm'].copy(), src[s + 'Forearm'].copy()
            shift_fa = (fa - ua) * -0.1                     # upper arm x0.9
            for n in ('Forearm', 'Hand', 'IndexF1', 'PinkyF1'):
                src[s + n] = src[s + n] + shift_fa
            fa = src[s + 'Forearm']
            shift_h = (src[s + 'Hand'] - fa) * -0.2         # forearm x0.8
            for n in ('Hand', 'IndexF1', 'PinkyF1'):
                src[s + n] = src[s + n] + shift_h
            shin, foot = src[s + 'Shin'].copy(), src[s + 'Foot'].copy()
            shift_f = (foot - shin) * 0.1                   # shin x1.1
            for n in ('Foot', 'Toe'):
                src[s + n] = src[s + n] + shift_f
        r = self.m.solve(self.native, src, self.plan)
        gates = self.m.check(self.native, r)
        self.assertTrue(gates['passed'], gates['errors'])
        nl, rl, i = self.native.local(), r['local'], self.native.index
        self.assertTrue(np.allclose(rl[i['L_Hand']][:3, 3], nl[i['L_Hand']][:3, 3] * 0.8))
        self.assertTrue(np.allclose(rl[i['R_Foot']][:3, 3], nl[i['R_Foot']][:3, 3] * 1.1))
        self.assertAlmostEqual(r['ratio']['L_UpperArm'], 0.9)
        # helper: axial part scales with the upper arm, the 1 cm radial part stays
        nat_twist = self.native.world[i['L_Twist']][:3, 3] - self.native.world[i['L_UpperArm']][:3, 3]
        new_twist = r['world'][i['L_Twist']][:3, 3] - r['world'][i['L_UpperArm']][:3, 3]
        axis = np.array([math.sqrt(0.5), -math.sqrt(0.5), 0])
        self.assertAlmostEqual(float(new_twist @ axis), float(nat_twist @ axis) * 0.9)
        self.assertAlmostEqual(float(new_twist[2]), 0.01)
        # Hip is pinned and its bone is degenerate: the sword keeps its native offset exactly
        self.assertTrue(np.allclose(r['world'][i['Sword']][:3, 3], self.native.world[i['Sword']][:3, 3]))
        self.assertTrue(np.allclose(r['world'][i['Hip']], self.native.world[i['Hip']]))
        self.assertLess(max(gates['left_right_length_diff'].values()), 1e-9)

    def test_rpr_short_phalanx_still_aims_and_pinned_child_keeps_ratio(self):
        import numpy as np
        m = self.m
        pts = {'root': (0, 0, 0), 'Hand': (0, 1, 0), 'F1': (0.04, 1, 0), 'F2': (0.057, 1, 0), 'F3': (0.074, 1, 0)}
        names = list(pts)
        world = np.zeros((5, 4, 4))
        for i, n in enumerate(names):
            world[i] = np.eye(4)
            world[i][:3, 3] = pts[n]
        native = m.Skeleton(names, [-1, 0, 1, 2, 3], world)
        src = {n: np.array(v, float) for n, v in pts.items()}
        src['F3'] = src['F2'] + 0.017 * np.array([math.cos(math.radians(60)), -math.sin(math.radians(60)), 0])
        r = m.solve(native, src, m.Plan({n: n for n in names[1:]}))
        self.assertEqual(r['degenerate'], [])                 # a 1.7 cm bone is not degenerate
        self.assertEqual(r['kind']['F3'], 'chain+inherit')
        off = r['world'][4][:3, 3] - r['world'][3][:3, 3]
        self.assertTrue(np.allclose(off, [0.017, 0, 0]))      # native direction, source length
        self.assertTrue(m.check(native, r)['passed'])
        # a pinned aim child keeps its native offset, so helpers along that bone keep ratio 1
        nat = rpr_positions(self.native)
        src = dict(nat)
        src['Head'] = nat['Neck'] + (nat['Head'] - nat['Neck']) * 0.8
        free = m.solve(self.native, src, self.plan)
        self.assertAlmostEqual(free['ratio']['Neck'], 0.8)
        pinned = rpr_plan(m, self.native)
        pinned.pinned = {'Hip', 'Head'}
        self.assertAlmostEqual(m.solve(self.native, src, pinned)['ratio']['Neck'], 1.0)

    def test_rpr_check_catches_a_moved_mapped_pin(self):
        r = self.m.solve(self.native, rpr_positions(self.native), self.plan)
        self.assertTrue(r['kind']['Hip'].startswith('pinned'))   # Hip is mapped and pinned
        r['local'][self.native.index['Hip']][1, 3] += 0.01
        r['world'][self.native.index['Hip']][1, 3] += 0.01
        gates = self.m.check(self.native, r)
        self.assertFalse(gates['passed'])
        self.assertTrue(any('pinned' in e for e in gates['errors']), gates['errors'])

    def test_rpr_ambiguous_aim_is_refused(self):
        plan = rpr_plan(self.m, self.native)
        del plan.aim['Hip']
        with self.assertRaises(ValueError):
            self.m.solve(self.native, rpr_positions(self.native), plan)

    def test_rpr_bind_closure_negative_control(self):
        import numpy as np
        base = {n: self.native.world[i] for i, n in enumerate(self.native.names)}
        bind = {n: m.copy() for n, m in base.items()}
        self.assertTrue(self.m.bind_closure(bind, base, ['L_Hand', 'Spine_1'])['passed'])
        bind['L_Hand'] = bind['L_Hand'] @ self.m.translation([0, 0.001, 0])
        self.assertFalse(self.m.bind_closure(bind, base, ['L_Hand', 'Spine_1'])['passed'])
        self.assertFalse(self.m.bind_closure(bind, base, [])['passed'])
        self.assertFalse(self.m.bind_closure(bind, base, ['Missing'])['passed'])

    def test_rpr_leg_curve_and_bake_normals(self):
        import numpy as np
        flat = self.m.leg_error_curve(0.45, 0.42, 0.45, 0.42)
        self.assertLess(max(abs(r['sink_m']) + abs(r['drift_m']) for r in flat), 1e-12)
        longer = self.m.leg_error_curve(0.45, 0.47, 0.45, 0.42, (0, 90))
        self.assertAlmostEqual(longer[0]['sink_m'], 0.05)
        self.assertNotAlmostEqual(longer[1]['sink_m'], 0.05)
        turn = np.eye(4)
        turn[:3, :3] = self.m.axis_angle((0, 0, 1), math.pi / 2)
        p, n = self.m.bake([[1, 0, 0]], [[0]], [[1.0]], [turn], normals=[[1, 0, 0]])
        self.assertTrue(np.allclose(p[0], [0, 1, 0]) and np.allclose(n[0], [0, 1, 0]))

    def test_rpr_hand_contact_shift(self):
        import numpy as np
        arm = {'UpperArm': [0.1893, 1.4046, -0.0364], 'Forearm': [0.3826, 1.2307, -0.0342],
               'Hand': [0.5598, 1.0705, 0.055]}
        native = {f'{s}_{n}': np.array(p) * ([1, 1, 1] if s == 'L' else [-1, 1, 1])
                  for s in 'LR' for n, p in arm.items()}
        left, right = ['L_UpperArm', 'L_Forearm', 'L_Hand'], ['R_UpperArm', 'R_Forearm', 'R_Hand']
        same = self.m.hand_contact_shift(native, native, left, right)
        self.assertLess(same['shift_m'], 1e-12)
        uniform = {n: p * 0.9 for n, p in native.items()}  # shoulders and arms scale together
        self.assertLess(self.m.hand_contact_shift(native, uniform, left, right)['shift_m'], 1e-12)
        # narrow shoulders, slightly shorter arms (the Onimusha Rover case): hands cross ~12.7 cm
        narrow = {}
        for s, sign in (('L', 1), ('R', -1)):
            ua = np.array([0.1024 * sign, 1.3825, -0.0755])
            fa = ua + 0.863 * (native[f'{s}_Forearm'] - native[f'{s}_UpperArm'])
            narrow.update({f'{s}_UpperArm': ua, f'{s}_Forearm': fa,
                           f'{s}_Hand': fa + 0.891 * (native[f'{s}_Hand'] - native[f'{s}_Forearm'])})
        shift = self.m.hand_contact_shift(native, narrow, left, right)
        self.assertAlmostEqual(shift['shoulder_ratio'], 0.541, places=3)
        self.assertAlmostEqual(shift['arm_ratio'], 0.877, places=3)
        self.assertAlmostEqual(shift['lateral_m'], -0.127, places=3)

    def test_rpr_cli_solve_json(self):
        native = self.native
        doc = {'native': {'names': native.names, 'parents': native.parents,
                          'world': native.world.reshape(len(native.names), 16).tolist()},
               'source': {k: v.tolist() for k, v in rpr_positions(native).items()},
               'mapping': self.plan.mapping, 'aim': self.plan.aim,
               'roll': {k: list(v) for k, v in self.plan.roll.items()}, 'pinned': ['Hip']}
        plan_path, out = self.root_dir() / 'plan.json', self.root_dir() / 'out.json'
        plan_path.write_text(json.dumps(doc), encoding='utf-8')
        cli('common', 're_proportion_retarget', 'solve', plan_path, '--output', out)
        result = json.loads(out.read_text(encoding='utf-8'))
        self.assertTrue(result['gates']['passed'])
        self.assertEqual(result['kind']['L_Hand'], 'chain')

    def root_dir(self):
        if not hasattr(self, '_temp'):
            self._temp = tempfile.TemporaryDirectory(prefix='modding rpr ')
            self.addCleanup(self._temp.cleanup)
        return Path(self._temp.name)


KK_KIT = KITS / 'koikatsu'
KK_LOCAL = ('bodymask', 'build_char', 'fit', 'geom', 'kkcap', 'retarget', 'uvrestore', 'viz', 'kk_liltoon_spec',
            'liltoon_kk_features', 'liltoon_kk_patch', 'pack_zipmod', 'bundle_crossside', 'bundle_bonecheck')


def kk_kit():
    if not KK_KIT.is_dir():
        raise unittest.SkipTest('koikatsu is not included in this single-game export')
    return KK_KIT


def kk_need(*mods):
    kk_kit()
    missing = [m for m in mods if importlib.util.find_spec(m) is None]
    if missing:
        raise unittest.SkipTest('pip install -r portable-kits/koikatsu/requirements.txt (missing ' + ', '.join(missing) + ')')


def kk_module(test, rel):
    """Kit module by path below scripts/ (e.g. 'kkfit/fit'). The kit's module names are dropped from sys.modules before
    loading and again at cleanup, and its folder leaves sys.path, so other kits' fit / retarget are not shadowed."""
    path = kk_kit() / 'scripts' / f'{rel}.py'
    folder = str(path.parent)

    def restore():
        for name in KK_LOCAL:
            sys.modules.pop(name, None)
        while folder in sys.path:
            sys.path.remove(folder)
    restore()
    test.addCleanup(restore)
    sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location(path.stem, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = obj
    spec.loader.exec_module(obj)
    return obj


def kk_run(rel, *args, env=None, ok=True, cwd=None):
    """Run a kit script (path below scripts/) with none of the caller's KK_* variables (plus env)."""
    full = {k: v for k, v in os.environ.items() if not k.startswith('KK_')}
    full.update(env or {}, PYTHONIOENCODING='utf-8')
    process = subprocess.run([sys.executable, '-B', str(kk_kit() / 'scripts' / rel), *map(str, args)], cwd=cwd,
                             capture_output=True, text=True, encoding='utf-8', env=full, timeout=300)
    if (process.returncode == 0) != ok:
        raise AssertionError(f'{rel}: exit {process.returncode}\n{process.stdout}\n{process.stderr}')
    return process


def kk_legs(np, gap=0.01, r=0.05, n=24, rings=7, height=0.3):
    """Two vertical leg cylinders (Unity root space, Y up), their inner faces `gap` apart about x = 0; left leg at x < 0.
    Returns V, F, outward N and the side of each vertex (+1 left, -1 right). F winds like the captured KK meshes
    (the right-hand cross product points inward)."""
    V, F, N, S = [], [], [], []
    for side, cx in ((1, -(r + gap / 2)), (-1, r + gap / 2)):
        base = len(V)
        for j in range(rings):
            for i in range(n):
                a = 2 * math.pi * i / n
                V.append((cx + r * math.cos(a), height * j / (rings - 1), r * math.sin(a)))
                N.append((math.cos(a), 0.0, math.sin(a)))
                S.append(side)
        for j in range(rings - 1):
            for i in range(n):
                a, b = base + j * n + i, base + j * n + (i + 1) % n
                F += [(a, b, a + n), (b, b + n, a + n)]
    V, F, N = np.array(V), np.array(F), np.array(N)
    if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F].mean(1)).sum() > 0:
        F = F[:, [0, 2, 1]]
    return V, F, N, np.array(S)


def kk_upk(path, assets):
    """.unitypackage = tar.gz of <guid>/pathname, <guid>/asset, <guid>/asset.meta. assets: (guid, path, bytes, meta text)"""
    import io
    import tarfile
    with tarfile.open(path, 'w:gz') as t:
        for guid, rel, data, meta in assets:
            for leaf, payload in (('pathname', (rel + '\n00').encode()), ('asset', data),
                                  ('asset.meta', meta.encode() if meta is not None else None)):
                if payload is None:
                    continue
                info = tarfile.TarInfo(f'{guid}/{leaf}')
                info.size = len(payload)
                t.addfile(info, io.BytesIO(payload))


def kk_mat(name, shader_guid, tex_guid=None, queue=2450):
    tex = f'{{fileID: 2800000, guid: {tex_guid}, type: 3}}' if tex_guid else '{fileID: 0}'
    return f'''%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!21 &2100000
Material:
  serializedVersion: 6
  m_Name: {name}
  m_Shader: {{fileID: 4800000, guid: {shader_guid}, type: 3}}
  m_ShaderKeywords: _NORMALMAP
  m_LightmapFlags: 4
  m_CustomRenderQueue: {queue}
  m_SavedProperties:
    serializedVersion: 3
    m_TexEnvs:
    - _MainTex:
        m_Texture: {tex}
        m_Scale: {{x: 2, y: 1}}
        m_Offset: {{x: 0.5, y: 0}}
    - _BumpMap:
        m_Texture: {{fileID: 0}}
        m_Scale: {{x: 1, y: 1}}
        m_Offset: {{x: 0, y: 0}}
    m_Ints: []
    m_Floats:
    - _AAStrength: 1
    - _Cutoff: 0.5
    - _UseShadow: 1
    m_Colors:
    - _AudioLinkDefaultValue: {{r: 0, g: 0, b: 2, a: 0.75}}
    - _Color: {{r: 1, g: 0.5, b: 0.25, a: 1}}
'''.replace('\n', '\r\n').encode()                     # Unity writes .mat files with CRLF on Windows


class KoikatsuTools(unittest.TestCase):
    def tmp(self):
        if not hasattr(self, '_temp'):
            self._temp = tempfile.TemporaryDirectory(prefix='modding kk ')
            self.addCleanup(self._temp.cleanup)
        return Path(self._temp.name)

    def test_kk_bone_sides_weight_side_and_cross_side(self):
        kk_need('numpy', 'scipy')
        import numpy as np
        fit = kk_module(self, 'kkfit/fit')
        sides = fit.bone_sides(['cf_j_foot_L', 'UpperLeg_R', 'Breast_L_001', 'cf_j_hips', None, 'Sleeve_L', 'cf_s_waist02'])
        self.assertEqual(sides.tolist(), [1, -1, 1, 0, 0, 1, 0])
        ws = fit.weight_side(np.array([1.0, -1.0, 0.0]), [[0, 1], [0, 2], [2, 2]], [[0.75, 0.25], [0.5, 0.5], [0.0, 0.0]])
        self.assertTrue(np.allclose(ws, [0.5, 0.5, 0.0]))
        side = np.array([0.9, 0.8, -0.7, -0.4, 0.0])
        T = [[0, 1, 2], [0, 1, 3], [3, 4, 0], [2, 3, 4]]
        self.assertEqual(fit.cross_side_tris(side, T), 1)              # only (0, 1, 2) has > 0.5 and < -0.5
        self.assertEqual(fit.cross_side_tris(side, T, th=0.3), 3)

    def test_kk_transfer_weights_keeps_each_shoe_on_its_leg(self):
        kk_need('numpy', 'scipy')
        import numpy as np
        fit = kk_module(self, 'kkfit/fit')
        V, F, N, S = kk_legs(np)
        cap = type('Capture', (), {})()
        cap.V, cap.F, cap.N = V, F, N
        cap.skin_names = ['cf_j_leg01_L', 'cf_j_leg01_R', 'cf_j_waist01']
        cap.BI = np.zeros((len(V), 4), np.int32)
        cap.BI[:, 0] = np.where(S > 0, 0, 1)
        cap.W = np.zeros((len(V), 4), np.float32)
        cap.W[:, 0] = 1.0
        bf = fit.BodyFit(cap, V.copy(), F, np.zeros(len(V)))           # the source body already is the KK body
        self.assertTrue(bf.valid.all())
        X = np.array([[0.002, 0.15, 0.0],      # inner face of the LEFT shoe, past the midline: nearer the right leg
                      [0.0, 0.15, 0.0],        # midline, Hips-only (free)
                      [0.004, 0.15, 0.0],      # free, 1 mm from the right leg, 9 mm from the left
                      [-0.06, 0.15, 0.052],    # front of the left leg
                      [0.0, 0.15, 0.0]])       # free, the source splits it 70 / 30 between the legs
        self.assertLess(np.abs(bf.displace(X, np.zeros(len(X))) - X).max(), 1e-9)

        def named(idx, val):
            out = []
            for row_i, row_v in zip(idx, val):
                d = {}
                for b, w in zip(row_i, row_v):
                    if w > 0:
                        d[cap.skin_names[b]] = d.get(cap.skin_names[b], 0.0) + float(w)
                out.append(d)
            return out
        plain = named(*bf.transfer_weights(X)[:2])
        self.assertEqual(plain[0], {'cf_j_leg01_R': 1.0})                # the bar between the feet (v1.0.2)
        idx, val, dist = bf.transfer_weights(X, side=[1, 0, 0, 1, 0], lr=[np.nan] * 4 + [0.7])
        rows = named(idx, val)
        self.assertEqual(rows[0], {'cf_j_leg01_L': 1.0})
        self.assertAlmostEqual(rows[1]['cf_j_leg01_L'], 0.5, places=5)
        self.assertAlmostEqual(rows[1]['cf_j_leg01_R'], 0.5, places=5)
        self.assertAlmostEqual(rows[2]['cf_j_leg01_L'], 0.1, places=5)   # band max(1 cm, half the distance)
        self.assertAlmostEqual(rows[2]['cf_j_leg01_R'], 0.9, places=5)
        self.assertEqual(rows[3], {'cf_j_leg01_L': 1.0})
        self.assertAlmostEqual(rows[4]['cf_j_leg01_L'], 0.7, places=5)
        self.assertTrue(np.allclose(val.sum(1), 1.0))
        self.assertAlmostEqual(float(dist[0]), 0.003, places=6)        # distance stays the plain closest point
        # a left-shoe triangle (inner face, front, midline corner) joins the legs with the plain weights only
        sides = fit.bone_sides(cap.skin_names)
        idx0, val0, _ = bf.transfer_weights(X)
        self.assertEqual(fit.cross_side_tris(fit.weight_side(sides, idx0, val0), [[0, 3, 1]]), 1)
        self.assertEqual(fit.cross_side_tris(fit.weight_side(sides, idx, val), [[0, 3, 1]]), 0)

    def test_kk_push_out_and_body_mask(self):
        kk_need('numpy', 'scipy', 'PIL')
        import numpy as np
        from PIL import Image
        fit = kk_module(self, 'kkfit/fit')
        bodymask = kk_module(self, 'kkfit/bodymask')
        V, F, N, S = kk_legs(np)
        cap = type('Capture', (), {})()
        cap.V, cap.F, cap.N = V, F, N
        bf = fit.BodyFit(cap, V.copy(), F, np.zeros(len(V)))
        X = np.array([[-0.103, 0.14, -0.003], [-0.103, 0.16, -0.003], [-0.103, 0.15, 0.004]])   # 2 mm inside the leg
        self.assertTrue((bf.signed(X)[0] < 0).all())
        Y = bf.push_out(X, np.array([[0, 1, 2]]), margin=0.003)
        sd = bf.signed(Y)[0]
        self.assertTrue(((sd > 0.0025) & (sd < 0.0045)).all(), sd)
        # a sleeve 1 cm outside the left leg between y 0.07 and 0.23 covers the body rings at y 0.10 / 0.15 / 0.20
        left = S > 0
        Vl, Nl = V[left], N[left]
        sleeve_V = np.array([(-0.055 + 0.06 * math.cos(a), y, 0.06 * math.sin(a))
                             for y in (0.07, 0.23) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
        sleeve_F = np.array([f for i in range(24) for f in ((i, (i + 1) % 24, i + 24), ((i + 1) % 24, (i + 1) % 24 + 24, i + 24))])
        hit = bodymask.covered(Vl, Nl, sleeve_V, sleeve_F)
        ring_y = np.round(Vl[:, 1], 3)
        self.assertTrue(hit[np.isin(ring_y, [0.1, 0.15, 0.2])].all())
        self.assertFalse(hit[np.isin(ring_y, [0.0, 0.05, 0.25, 0.3])].any())
        uv = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], float)
        img = bodymask.raster(uv, np.array([[0, 1, 2], [1, 3, 2]]), np.array([True, False]), size=64)
        self.assertEqual((int(img[50, 10]), int(img[10, 50])), (255, 0))   # UV v up: the first triangle is the lower left
        bodymask.save_native_top(img, self.tmp() / 'top.png')
        bodymask.save_alphamask_plugin(img, self.tmp() / 'plugin.png')
        top = np.array(Image.open(self.tmp() / 'top.png'))
        plugin = np.array(Image.open(self.tmp() / 'plugin.png'))
        self.assertEqual(top.shape, (64, 64, 4))
        self.assertEqual(top[50, 10].tolist(), [0, 255, 255, 255])        # native OverBodyMask: R black hides
        self.assertEqual(top[10, 50].tolist(), [255, 255, 255, 255])
        self.assertEqual(plugin[50, 10].tolist(), [255, 255, 255])        # KK_ChaAlphaMask: white hides
        self.assertEqual(plugin[10, 50].tolist(), [0, 0, 0])

    def test_kk_capture_folds_uncensor_bones_and_undoes_double_scale(self):
        kk_need('numpy')
        import numpy as np
        kkcap = kk_module(self, 'kkfit/kkcap')
        d = self.tmp() / 'tpose'
        d.mkdir()
        arrays = {'runtimePositions': (np.array([[0, 0, 0], [0.1, 0, 0], [0, 0.1, 0]], '<f4'), 3),
                  'runtimeNormals': (np.tile(np.array([0, 0, 1], '<f4'), (3, 1)), 3),
                  'triangles:0': (np.array([[0, 1, 2]], '<i4'), 3), 'uv0': (np.zeros((3, 2), '<f4'), 2),
                  'uv1': (np.zeros((3, 2), '<f4'), 2),
                  'weights': (np.array([[0.6, 0.4, 0, 0], [1, 0, 0, 0], [1, 0, 0, 0]], '<f4'), 4),
                  'boneIndices': (np.array([[1, 0, 0, 0], [2, 0, 0, 0], [0, 0, 0, 0]], '<i4'), 4),
                  'bindPoses': (np.tile(np.eye(4, dtype='<f4').ravel(), (3, 1)), 16)}
        files = []
        for k, (role, (a, comps)) in enumerate(arrays.items()):
            a.tofile(d / f'{k}.bin')
            files.append({'role': role, 'file': f'{k}.bin', 'components': comps})
        bones = [{'name': 'cf_j_toes_L', 'parentPath': 'p_cf_body_00/cf_j_root/cf_j_foot_L', 'skinIndex': 0},
                 {'name': 'cf_j_toes0_L', 'parentPath': 'p_cf_body_00/cf_j_root/cf_j_toes_L', 'skinIndex': 1},
                 {'name': 'cf_J_Vagina_B', 'parentPath': 'p_cf_body_00/cf_j_root/cf_s_waist02', 'skinIndex': 2}]
        snapshot = {'dataFiles': files, 'bones': bones, 'skinBoneCount': 3}
        M = [0.9, 0, 0, 0, 0, 0.9, 0, 1.5, 0, 0, 0.9, 0.02, 0, 0, 0, 1]
        structure = {'transforms': [
            {'identity': {'name': 'cf_O_face', 'canonicalPath': 'p_cf_body_00/cf_O_face'}, 'worldMatrix': M,
             'parentCanonicalPath': 'p_cf_body_00'},
            {'identity': {'name': 'cf_j_toes_L', 'canonicalPath': 'p_cf_body_00/cf_j_root/cf_j_toes_L'},
             'worldMatrix': [1, 0, 0, 0.1, 0, 1, 0, 0.02, 0, 0, 1, 0.12, 0, 0, 0, 1],
             'parentCanonicalPath': 'p_cf_body_00/cf_j_root'}], 'dynamicBones': []}
        (d / 'body-native-snapshot.json').write_text(json.dumps(snapshot), encoding='utf-8')
        (d / 'runtime-structure.json').write_text(json.dumps(structure), encoding='utf-8')
        local = np.array([[0.0, 0.0, 0.1], [0.1, 0.0, 0.1], [0.0, 0.1, 0.1]])
        baked = local * 0.81 + [0, 1.5, 0.02]                          # BakeMesh scale, then localToWorld again
        (d / '015_cf_O_face.obj').write_text(''.join(f'v {x} {y} {z}\n' for x, y, z in baked) + 'f 1/1 2/2 3/3\n',
                                             encoding='utf-8')
        cap = kkcap.Capture(str(d))
        self.assertEqual(cap.skin_remap, {'cf_j_toes0_L': 'cf_j_toes_L', 'cf_J_Vagina_B': 'cf_s_waist02'})
        self.assertEqual(cap.skin_names, ['cf_j_toes_L', 'cf_j_toes0_L', 'cf_J_Vagina_B', 'cf_s_waist02'])
        self.assertEqual(cap.BI.tolist(), [[0, 0, 0, 0], [3, 0, 0, 0], [0, 0, 0, 0]])
        self.assertTrue(np.allclose(cap.W[0], [1, 0, 0, 0]))           # 0.6 + 0.4 on the same bone after the fold
        self.assertTrue(np.allclose(cap.pos('cf_j_toes_L'), [0.1, 0.02, 0.12]))
        Vf, Ff = cap.obj('cf_O_face')
        self.assertTrue(np.allclose(Vf, local * 0.9 + [0, 1.5, 0.02]), Vf)
        self.assertEqual(Ff.tolist(), [[0, 1, 2]])
        snapshot['bones'][2]['parentPath'] = ''                        # an extra bone with no vanilla ancestor
        (d / 'body-native-snapshot.json').write_text(json.dumps(snapshot), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'cf_J_Vagina_B has no vanilla ancestor'):
            kkcap.Capture(str(d))

    def test_kk_retarget_maps_and_uv_restore(self):
        kk_need('numpy', 'scipy')
        import numpy as np
        retarget = kk_module(self, 'kkfit/retarget')
        uvrestore = kk_module(self, 'kkfit/uvrestore')
        self.assertEqual(retarget.to_unity([1.0, 2.0, 3.0]).tolist(), [-1.0, 3.0, -2.0])   # Blender -> Unity (mirror)
        a0, a1 = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.6, 0.05])
        b0, b1 = np.array([0.1, 0.9, 0.0]), np.array([0.1, 0.45, 0.0])
        M = retarget.affine(a0, a1, b0, b1, 'fwd', (1.2, 0.8))
        self.assertTrue(np.allclose(retarget.apply(M, np.stack([a0, a1])), np.stack([b0, b1])))
        Fa = retarget.frame(a0, a1, 'fwd')
        self.assertTrue(np.allclose(Fa.T @ Fa, np.eye(3)) and abs(np.linalg.det(Fa) - 1) < 1e-12)
        rng = np.random.default_rng(3)
        A = rng.normal(size=(30, 3))
        c, s_ = math.cos(0.4), math.sin(0.4)
        R = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
        s, R2, t = retarget.umeyama(A, 1.3 * A @ R.T + [0.1, 0.2, 0.3])
        self.assertAlmostEqual(s, 1.3, places=9)
        self.assertTrue(np.allclose(R2, R) and np.allclose(t, [0.1, 0.2, 0.3]))
        # UV0 restore: the optimized part has its own vertex order, triangle order and corner rotation; the grid is
        # jittered so no triangle is isosceles (index_map picks corners by edge-length shape)
        g = np.array([(x * 0.01, y * 0.01, 0.0) for y in range(4) for x in range(4)])
        g[:, :2] += rng.uniform(-0.002, 0.002, (16, 2))
        T = np.array([f for y in range(3) for x in range(3)
                      for f in ((y * 4 + x, y * 4 + x + 1, y * 4 + x + 4), (y * 4 + x + 1, y * 4 + x + 5, y * 4 + x + 4))])
        uv = g[:, :2] * 50 + 0.1
        Ssub = np.repeat([0, 1], 9)
        order = rng.permutation(16)
        new = np.empty(16, int)
        new[order] = np.arange(16)
        co = g[order]
        shuffle = rng.permutation(len(T))
        rolled = np.array([np.roll(T[i], k) for i, k in zip(shuffle, rng.integers(0, 3, len(T)))])
        tri_uv, ok, src = uvrestore.restore(co, new[rolled], [dict(V=g, uv=uv, T=T, S=Ssub)])
        self.assertTrue(ok.all())
        self.assertTrue(np.allclose(tri_uv, uv[rolled]))
        self.assertEqual(src.tolist(), Ssub[shuffle].tolist())
        same = np.array([np.roll(t_, 1) for t_ in T])                  # same triangle order, rotated corners
        m_uv, m_ok = uvrestore.index_map(g, same, g, T, uv)
        self.assertTrue(m_ok.all() and np.allclose(m_uv, uv[same]))
        self.assertIsNone(uvrestore.index_map(g, same, g, np.tile(T, (5, 1)), uv))   # > 64 extra source triangles

    def test_kk_liltoon_patch_on_synthetic_shaders(self):
        kk_kit()
        root = self.tmp() / 'Shader'
        (root / 'Includes').mkdir(parents=True)
        shader = '''Shader "lilToon"
{
    Properties
    {
        [HideInInspector] _lilToonVersion ("Version", Int) = 44
        _MainTex ("Texture", 2D) = "white" {}
    }
    SubShader
    {
        Pass
        {
            Name "FORWARD"
            ZClip [_ZClip]
            HLSLPROGRAM
            #define LIL_FEATURE_IDMASK
            ENDHLSL
        }
        Pass
        {
            Tags {"LightMode" = "Never"}
            HLSLPROGRAM
            float4 uv4 : TEXCOORD4;
            ENDHLSL
        }
    }
}
'''
        (root / 'lts.shader').write_text(shader, encoding='utf-8')
        files = {'lil_common_input.hlsl': 'TEXTURE2D(_MainTex);\nSAMPLER(lil_sampler_trilinear_repeat);\nSAMPLER(lil_sampler_linear_clamp);\n',
                 'lil_common_vert.hlsl': ('        LIL_V2F_OUT_BASE.positionCS     = vertexInput.positionCS;\n'
                                          '        LIL_TRANSFER_SHADOW_CASTER(input, LIL_V2F_OUT_BASE);\n'
                                          '        LIL_TRANSFER_METAPASS(input,LIL_V2F_OUT_BASE);\n'),
                 'lil_pass_meta.hlsl': '        metaInput.Albedo = abs(fd.albedo);\n'}
        for name, text in files.items():
            (root / 'Includes' / name).write_bytes(text.replace('\n', '\r\n').encode())   # lilToon ships CRLF
        first = kk_run('liltoon_kk_patch.py', root)
        self.assertIn('lts.shader fake pass x1, ZClip x1, IDMASK x1, KK sampler props', first.stdout)
        out = (root / 'lts.shader').read_text(encoding='utf-8')
        self.assertNotIn('"LightMode" = "Never"', out)
        self.assertNotIn('float4 uv4 : TEXCOORD4;', out)
        self.assertIn('// KK/Unity 5.6: fake UV-stripping pass removed', out)
        self.assertIn('// ZClip [_ZClip]  (KK/Unity 5.6: ShaderLab 2017.1+)', out)
        self.assertIn('// #define LIL_FEATURE_IDMASK', out)
        self.assertIn('Name "FORWARD"', out)
        props = out.index('_lilToonVersion')
        self.assertTrue(props < out.index('_lilKKRepeatTex ("KK sampler repeat", 2D)') < out.index('_MainTex ("Texture"'))
        inc = {n: (root / 'Includes' / n).read_text(encoding='utf-8') for n in files}
        self.assertIn('#define lil_sampler_linear_clamp     sampler_lilKKClampTex', inc['lil_common_input.hlsl'])
        self.assertNotIn('\r', inc['lil_common_input.hlsl'])
        self.assertEqual(inc['lil_common_vert.hlsl'].count('+= LIL_KK_SAMPLER_TOUCH; // KK/Unity 5.6 sampler binding'), 3)
        self.assertIn('metaInput.Albedo.r += LIL_KK_SAMPLER_TOUCH;', inc['lil_pass_meta.hlsl'])
        before = {p.name: p.read_bytes() for p in root.rglob('*') if p.is_file()}
        self.assertEqual(kk_run('liltoon_kk_patch.py', root).stdout, '')          # idempotent
        self.assertEqual(before, {p.name: p.read_bytes() for p in root.rglob('*') if p.is_file()})
        (root / 'Includes' / 'lil_common_vert.hlsl').write_text('        LIL_V2F_OUT_BASE.positionCS = 0;\n', encoding='utf-8')
        bad = kk_run('liltoon_kk_patch.py', root, ok=False)
        self.assertIn('anchor found 0 times, expected 1 (lilToon version changed?)', bad.stderr)

    def test_kk_liltoon_features_report_apply_and_namespace(self):
        kk_kit()
        feats = kk_module(self, 'liltoon_kk_features')
        mats = {
            'Body': {'shader': 'lts.shader', 'floats': {'_UseShadow': 1.0, '_ShadowReceive': 0.5, '_UseRim': 1.0, '_UseEmission': 0.0},
                     'colors': {'_MainTex_ScrollRotate': [0, 0, 0, 0], '_MainTexHSVG': [0, 1, 1, 1], '_Shadow3rdColor': [0, 0, 0, 0]},
                     'tex': {'_ShadowColorTex': {'path': 'a.png'}, '_MainTex': {'path': 'm.png'}}},
            'Coat': {'shader': 'lts_o.shader', 'floats': {'_UseEmission': 1.0, '_UseBumpMap': 1.0, '_IDMask1': 1.0},
                     'colors': {'_EmissionMap_ScrollRotate': [0, 0, 1, 0], '_OutlineTexHSVG': [0, 1, 1, 1]},
                     'tex': {'_EmissionMap': {'path': 'e.png'}, '_BumpMap': {'path': 'n.png'}, '_OutlineTex': {}}},
            'Ring': {'shader': 'lts.shader', 'floats': {'_RimDirStrength': 0.5}, 'colors': {}, 'tex': {}},
            '_textures': {}}
        f, t = feats.features(mats['Body'])
        self.assertEqual((f, t), ({'SHADOW', 'RECEIVE_SHADOW', 'RIMLIGHT'}, {'ShadowColorTex'}))
        f, t = feats.features(mats['Coat'])
        self.assertEqual((f, t), ({'EMISSION_1ST', 'NORMAL_1ST', 'ANIMATE_EMISSION_UV', '!IDMASK'}, {'EmissionMap', 'BumpMap'}))
        self.assertEqual(feats.features(mats['Ring'])[0], {'RIMLIGHT_DIRECTION'})
        self.assertEqual(feats.define_block({'RIMLIGHT_DIRECTION', 'POM'}, set(), ''),          # nested without parent
                         '#define LIL_FEATURE_Main2ndDissolveNoiseMask\n#define LIL_FEATURE_Main3rdDissolveNoiseMask\n'
                         '#define LIL_FEATURE_DissolveNoiseMask\n')
        mp = self.tmp() / 'mats.json'
        mp.write_text(json.dumps(mats), encoding='utf-8')
        report = kk_run('liltoon_kk_features.py', 'report', mp)
        self.assertIn('UNION feats=8 tex=3', report.stdout)
        self.assertIn('!IDMASK', report.stdout)
        self.assertIn("unknown materials: ['Nope']", kk_run('liltoon_kk_features.py', 'report', mp, 'Nope', ok=False).stderr)
        sd = self.tmp() / 'Shader'
        sd.mkdir()
        pass_shader = '''Shader "Hidden/ltspass_opaque"
{
    SubShader
    {
        HLSLINCLUDE
            #define LIL_FEATURE_ANIMATE_MAIN_UV
            // #define LIL_FEATURE_IDMASK
            #define LIL_FEATURE_MainGradationTex
        ENDHLSL
        Pass
        {
            Name "FORWARD"
        }
    }
}
'''
        (sd / 'ltspass_opaque.shader').write_text(pass_shader, encoding='utf-8')
        (sd / 'lts.shader').write_text('Shader "lilToon"\n{\n    SubShader\n    {\n        UsePass "Hidden/ltspass_opaque/FORWARD"\n    }\n}\n',
                                       encoding='utf-8')
        run = kk_run('liltoon_kk_features.py', 'apply', mp, sd, '--ns', 'mymod', 'Body', 'Coat')
        self.assertIn("patched: ['ltspass_opaque.shader'] feats=6 tex=3", run.stdout)
        self.assertIn('namespaced references: 2', run.stdout)
        expected = ['SHADOW', 'RECEIVE_SHADOW', 'EMISSION_1ST', 'ANIMATE_EMISSION_UV', 'NORMAL_1ST', 'RIMLIGHT',
                    'Main2ndDissolveNoiseMask', 'Main3rdDissolveNoiseMask', 'BumpMap', 'ShadowColorTex', 'EmissionMap',
                    'DissolveNoiseMask']
        block = ''.join(f'            #define LIL_FEATURE_{x}\n' for x in expected)
        out = (sd / 'ltspass_opaque.shader').read_text(encoding='utf-8')
        self.assertEqual(out, pass_shader.replace('''            #define LIL_FEATURE_ANIMATE_MAIN_UV
            // #define LIL_FEATURE_IDMASK
            #define LIL_FEATURE_MainGradationTex
''', block).replace('"Hidden/ltspass_opaque"', '"Hidden/mymod/ltspass_opaque"'))
        self.assertIn('UsePass "Hidden/mymod/ltspass_opaque/FORWARD"', (sd / 'lts.shader').read_text(encoding='utf-8'))
        kk_run('liltoon_kk_features.py', 'apply', mp, sd, '--ns', 'other', 'Body', 'Coat')
        again = (sd / 'ltspass_opaque.shader').read_text(encoding='utf-8')
        self.assertEqual(again, out.replace('Hidden/mymod/', 'Hidden/other/'))   # same block, namespace replaced
        (sd / 'ltspass_cutout.shader').write_text('Shader "Hidden/ltspass_cutout" {}\n', encoding='utf-8')
        self.assertIn('feature block not found in ltspass_cutout.shader',
                      kk_run('liltoon_kk_features.py', 'apply', mp, sd, 'Body', ok=False).stderr)

    def test_kk_unitypackage_dump_renderers_and_spec(self):
        kk_kit()
        g = lambda k: f'{k:032x}'
        shader, tex, hair_a, hair_z, std, fbx, prefab = (g(k) for k in (0x51, 0x7e, 0xa1, 0xa2, 0xa3, 0xfb, 0x9f))
        tex_meta = ('fileFormatVersion: 2\nguid: x\nTextureImporter:\n  mipmaps:\n    enableMipMap: 0\n    sRGBTexture: 1\n'
                    '  textureType: 1\n  wrapU: 1\n  wrapV: 1\n  filterMode: 2\n  maxTextureSize: 4096\n')
        prefab_text = f'''%YAML 1.1
--- !u!1 &100
GameObject:
  m_Name: Body
--- !u!137 &200
SkinnedMeshRenderer:
  m_GameObject: {{fileID: 100}}
  m_Materials:
  - {{fileID: 2100000, guid: {hair_z}, type: 2}}
  m_Mesh: {{fileID: 4300000, guid: {fbx}, type: 3}}
'''
        pkg = self.tmp() / 'model.unitypackage'
        kk_upk(pkg, [(shader, 'Assets/lilToon/Shader/lts.shader', b'Shader "lilToon" {}', None),
                     (tex, 'Assets/Model/Tex/body.png', b'not really a png', tex_meta),
                     (hair_a, 'Assets/A/Hair.mat', kk_mat('Hair', shader, queue=2000), ''),
                     (hair_z, 'Assets/Z/Hair.mat', kk_mat('Hair', shader, tex), ''),
                     (std, 'Assets/Z/Std.mat', kk_mat('Std', g(0x33)), ''),
                     (fbx, 'Assets/Model/body.fbx', b'FBX stand-in', 'fileIDToRecycleName:\n    4300000: Body\n'),
                     (prefab, 'Assets/Model/Karin.prefab', prefab_text.encode(), '')])
        listing = kk_run('upk_fbx_extract.py', pkg).stdout
        self.assertIn('Assets/Model/body.fbx', listing)
        kk_run('upk_fbx_extract.py', pkg, self.tmp() / 'fbx')
        self.assertEqual((self.tmp() / 'fbx/Assets/Model/body.fbx').read_bytes(), b'FBX stand-in')
        kk_run('upk_renderers.py', pkg, self.tmp() / 'renderers.json')
        rows = json.loads((self.tmp() / 'renderers.json').read_text(encoding='utf-8'))
        self.assertEqual(rows, [{'prefab': 'Assets/Model/Karin.prefab', 'go': 'Body', 'kind': 'smr',
                                 'mesh': {'guid': fbx, 'fileID': '4300000', 'path': 'Assets/Model/body.fbx', 'name': 'Body'},
                                 'materials': ['Hair']}])
        dump = self.tmp() / 'dump'
        run = kk_run('upk_liltoon_dump.py', pkg, dump)
        self.assertIn("name clash 'Hair': kept Assets/Z/Hair.mat (prefab-referenced: True)", run.stdout)
        mats = json.loads((dump / 'mats.json').read_text(encoding='utf-8'))
        self.assertEqual(sorted(mats), ['Hair', 'Hair__' + hair_a[:6], '_textures'])   # the Standard material is not lilToon
        h = mats['Hair']
        self.assertEqual((h['path'], h['shader'], h['renderQueue'], h['keywords']), ('Assets/Z/Hair.mat', 'lts.shader', 2450, ['_NORMALMAP']))
        self.assertEqual(h['tex'], {'_MainTex': {'path': 'Assets/Model/Tex/body.png', 'scale': [2.0, 1.0], 'offset': [0.5, 0.0]}})
        # the first entry of m_Floats / m_Colors is not read (see the kit README), the rest are
        self.assertEqual((h['floats']['_Cutoff'], h['floats']['_UseShadow'], h['colors']['_Color']), (0.5, 1.0, [1.0, 0.5, 0.25, 1.0]))
        self.assertEqual(mats['Hair__' + hair_a[:6]]['renderQueue'], 2000)
        self.assertEqual(mats['_textures']['Assets/Model/Tex/body.png'],
                         {'textureType': 1, 'sRGB': 1, 'wrapU': 1, 'wrapV': 1, 'filterMode': 2, 'mipmaps': 0,
                          'alphaIsTransparency': 0, 'textureShape': 1, 'maxTextureSize': 4096, 'guid': tex})
        self.assertEqual((dump / 'tex/Assets/Model/Tex/body.png').read_bytes(), b'not really a png')
        project = self.tmp() / 'KMT'
        kk_run('kk_liltoon_spec.py', dump, project, 'Work', self.tmp() / 'spec.json', 'Hair')
        spec = json.loads((self.tmp() / 'spec.json').read_text(encoding='utf-8'))
        self.assertEqual((project / 'Assets/Work/Tex/Tex__body.png').read_bytes(), b'not really a png')
        m = spec['materials'][0]
        self.assertEqual((m['name'], m['shader'], m['renderQueue']), ('Hair', 'Assets/lilToon/Shader/lts.shader', 2450))
        self.assertEqual(m['textures'], [{'name': '_MainTex', 'path': 'Assets/Work/Tex/Tex__body.png', 'sx': 2.0, 'sy': 1.0, 'ox': 0.5, 'oy': 0.0}])
        self.assertEqual(spec['textures'][0]['path'], 'Assets/Work/Tex/Tex__body.png')
        self.assertNotIn('guid', spec['textures'][0])

    def test_kk_pack_zipmod_layout(self):
        kk_kit()
        import hashlib
        import zipfile
        root = self.tmp() / 'bundles'
        (root / 'chara/me').mkdir(parents=True)
        (root / 'chara/me/karin.unity3d').write_bytes(b'UnityFS bundle')
        (root / 'chara/me/karin.unity3d.manifest').write_text('skipped', encoding='utf-8')
        (root / 'chara/me/amask_shoes.png').write_bytes(b'png mask')
        (root / 'bundles').write_bytes(b'Unity build manifest bundle')      # no extension: not packed
        manifest = self.tmp() / 'manifest.xml'
        manifest.write_text('<manifest schema-ver="1"><guid>me.kk.test</guid></manifest>\n', encoding='utf-8')
        lists = self.tmp() / 'lists'
        lists.mkdir()
        csv = lists / 'me_karin_105.csv'
        csv.write_text('105,,\n0,,\n0,,\n1,0,1\n', encoding='utf-8-sig')
        out = self.tmp() / 'out dir/karin.zipmod'
        run = kk_run('pack_zipmod.py', out, manifest, root, csv)
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.namelist(), ['manifest.xml', 'abdata/chara/me/amask_shoes.png', 'abdata/chara/me/karin.unity3d',
                                            'abdata/list/characustom/me_karin_105.csv'])
            self.assertTrue(all(i.compress_type == zipfile.ZIP_STORED for i in z.infolist()))
            self.assertEqual(z.read('abdata/chara/me/karin.unity3d'), b'UnityFS bundle')
            self.assertEqual(z.read('abdata/list/characustom/me_karin_105.csv'), csv.read_bytes())
        self.assertIn(hashlib.sha256(out.read_bytes()).hexdigest(), run.stdout.splitlines()[-1])

    def test_kk_cli_help_and_environment(self):
        kk_need('numpy', 'scipy')
        help_ = kk_run('kkfit/build_char.py', '--help')
        self.assertIn('KK_KMT_PROJECT', help_.stdout)
        self.assertIn('KK_UNITY', help_.stdout)
        self.assertIn('relative to the\ncurrent directory', help_.stdout)
        self.assertIn('usage: python build_char.py', kk_run('kkfit/build_char.py', ok=False).stdout)
        work = self.tmp() / 'work root'
        work.mkdir()
        (work / 'char.json').write_text(json.dumps({'outDir': 'build/x', 'model': 'work/x/fbx'}), encoding='utf-8')
        bad = kk_run('kkfit/build_char.py', 'char.json', cwd=work, ok=False)
        self.assertIn('set KK_KMT_PROJECT (see --help); nothing was written', bad.stderr)
        bad = kk_run('kkfit/build_char.py', 'char.json', '--unity', cwd=work, ok=False,
                     env={'KK_KMT_PROJECT': str(self.tmp() / 'kmt')})
        self.assertIn('set KK_UNITY ', bad.stderr)
        self.assertFalse((work / 'build').exists() or (self.tmp() / 'kmt').exists())
        # without --unity the KMT project is enough to start: the relative outDir is made under the current directory
        # (then the build stops at the missing model export)
        kk_run('kkfit/build_char.py', 'char.json', cwd=work, ok=False, env={'KK_KMT_PROJECT': str(self.tmp() / 'kmt')})
        self.assertTrue((work / 'build/x').is_dir())
        # me_set / me_inv: environment first, then OpenKK's client from KK_ME_MCP_SRC (a stub here)
        self.assertIn('KK_ME_MCP_SRC is not set', kk_run('remote/me_set.py', 'revert', ok=False).stderr)
        self.assertIn('KK_GAME_DIR is not set', kk_run('remote/me_set.py', 'revert', ok=False,
                                                       env={'KK_ME_MCP_SRC': str(self.tmp())}).stderr)
        self.assertIn('usage: python me_inv.py <out.json>', kk_run('remote/me_inv.py', ok=False).stderr)
        stub = self.tmp() / 'mcp src' / 'kkchara'
        stub.mkdir(parents=True)
        (stub / '__init__.py').write_text('', encoding='utf-8')
        (stub / 'me_control.py').write_text('''import json
def control_root(game):
    return game + "|root"
def validate_selection(res, action, sel):
    return {"expectedTargetCount": 2}
class Session:
    def __init__(self, root, timeout):
        print("STUB", root, timeout)
    def call(self, action, args=None):
        print("CALL", action, json.dumps(args, sort_keys=True))
        return {"success": True, "materials": []}
''', encoding='utf-8')
        env = {'KK_ME_MCP_SRC': str(stub.parent), 'KK_GAME_DIR': str(self.tmp() / 'game'), 'ME_OBJ': 'Clothing'}
        run = kk_run('remote/me_set.py', 'float', 'Mat_*', '_Cutoff', '0.25', env=env)
        self.assertIn(f"STUB {self.tmp() / 'game'}|root 60", run.stdout)
        self.assertIn('"floatValue": 0.25', run.stdout)
        self.assertIn('"objectType": "Clothing"', run.stdout)
        self.assertIn("set-float ['Mat_*', '_Cutoff', '0.25'] targets 2 True", run.stdout)
        kk_run('remote/me_inv.py', self.tmp() / 'inv.json', env=env)
        self.assertEqual(json.loads((self.tmp() / 'inv.json').read_text(encoding='utf-8')), {'success': True, 'materials': []})

    def test_kk_studio_client_queue_and_response(self):
        kk_kit()
        import shutil
        import time
        self.assertIn('--studio-dir', kk_run('studio/st.py', '--help').stdout)
        req = self.tmp() / 'shot.txt'
        req.write_text('status\nshot final/a.jpg 640 360 2\n', encoding='utf-8')
        self.assertIn('set KK_STUDIO_DIR', kk_run('studio/st.py', req, ok=False).stderr)
        game = self.tmp() / 'game'
        late = kk_run('studio/st.py', req, '0.2', ok=False, env={'KK_GAME_DIR': str(game)})
        self.assertIn('TIMEOUT after 0.2s', late.stdout)
        queued = list((game / 'UserData/ccstudio/req').glob('*-shot.txt'))
        self.assertEqual([q.read_bytes() for q in queued], [req.read_bytes()])
        studio = self.tmp() / 'ccstudio'
        env = {k: v for k, v in os.environ.items() if not k.startswith('KK_')}
        p = subprocess.Popen([sys.executable, '-B', str(kk_kit() / 'scripts/studio/st.py'), str(req), '20',
                              '--studio-dir', str(studio)], stdout=subprocess.PIPE, text=True, env=env)
        try:
            for _ in range(200):                                        # the plugin side: pick the request up, answer
                found = list((studio / 'req').glob('*.txt')) if (studio / 'req').is_dir() else []
                if found:
                    break
                time.sleep(0.05)
            self.assertTrue(found)
            (studio / 'res').mkdir(exist_ok=True)
            (studio / 'res' / found[0].name).write_text('ok   status  => studio=True\ndone\n', encoding='utf-8')
            out, _ = p.communicate(timeout=30)
        finally:
            if p.poll() is None:
                p.kill()
        self.assertEqual((p.returncode, out), (0, 'ok   status  => studio=True\ndone\n'))
        pwsh = shutil.which('pwsh')
        if pwsh:
            r = subprocess.run([pwsh, '-NoProfile', '-NonInteractive', '-File', str(kk_kit() / 'scripts/studio/kst.ps1'),
                                'x', '5', 'status'], capture_output=True, text=True, encoding='utf-8',
                               errors='replace', env=env, timeout=120)   # pwsh may shorten the line with a UTF-8 ellipsis
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('KK_STUDIO_HOST', r.stdout + r.stderr)

    def test_kk_bundle_check_bone_sides(self):
        kk_need('UnityPy')
        crossside = kk_module(self, 'bundle_crossside')
        bonecheck = kk_module(self, 'bundle_bonecheck')

        class Ptr:
            def __init__(self, path_id, name=None, father=None):
                self.path_id, self.name, self.father = path_id, name, father

            def read(self):
                go = type('GameObject', (), {'m_Name': self.name})()
                return type('Transform', (), {'m_GameObject': type('Ref', (), {'read': lambda s: go})(),
                                              'm_Father': self.father})()
        root = Ptr(1, 'cf_j_root')
        forearm = Ptr(2, 'cf_j_forearm01_R', root)
        sleeve = Ptr(4, 'Sleeve_L_02', Ptr(3, 'Sleeve_L_01', forearm))    # UF's left-named chain on the right arm
        cache = {}
        self.assertEqual([crossside.bone_side(p, cache) for p in (sleeve, Ptr(5, 'cf_j_thigh00_L', root),
                                                                Ptr(6, 'cf_j_spine01', root), Ptr(0))], [-1, 1, 0, 0])
        self.assertEqual(cache[4], -1)
        self.assertIn('cf_j_root', bonecheck.VANILLA)
        self.assertIn('cf_s_waist02', bonecheck.VANILLA)
        self.assertNotIn('cf_j_toes0_L', bonecheck.VANILLA)
        self.assertGreater(len(bonecheck.VANILLA), 300)

    def test_kk_provenance_and_portability(self):
        import hashlib
        import re
        kit = kk_kit()
        rows = [r for r in json.loads((KITS / 'PROVENANCE.json').read_text(encoding='utf-8-sig'))
                if r['path'].startswith('portable-kits/koikatsu/')]
        files = sorted(p.relative_to(ROOT).as_posix() for p in kit.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        own = {'portable-kits/koikatsu/' + n for n in ('README.md', 'toolchain.json', 'requirements.txt')}
        self.assertEqual(sorted(r['path'] for r in rows), sorted(set(files) - own))
        for r in rows:
            data = (ROOT / r['path']).read_bytes()
            self.assertEqual((hashlib.sha256(data).hexdigest(), len(data)), (r['portable_sha256'], r['portable_bytes']), r['path'])
            self.assertEqual(r['source'], 'Mods/kk/scripts/' + r['path'][len('portable-kits/koikatsu/scripts/'):])
            self.assertEqual(r['modified_for_portability'], r['portable_sha256'] != r['original_sha256'], r['path'])
        bundled = json.loads((kit / 'toolchain.json').read_text(encoding='utf-8'))['bundled_scripts']
        self.assertEqual(sorted('portable-kits/koikatsu/' + s for s in bundled), sorted(r['path'] for r in rows))
        # no machine paths, host or user names, or written-in sys.path entries
        drive = re.compile(r'(?i)(?<![\w<%])[a-z]:[\\/](?![\\/])|[\\/]users[\\/]')
        for rel in files:
            text = (ROOT / rel).read_text(encoding='utf-8')
            self.assertFalse(drive.search(text), f'{rel}: {drive.search(text)}')
            self.assertNotRegex(text.lower(), r'kln55mi|desktop-|baidusync|droylouo|kkwork|cc-kk', rel)
            self.assertNotRegex(text, r'sys\.path\.insert\(0, *r?[\'"]', rel)
        cfg = json.loads((kit / 'scripts/kkfit/chars/watchcat.json').read_text(encoding='utf-8'))
        for key in ('outDir', 'model', 'upk', 'dump', 'capture', 'thumbImage'):
            self.assertFalse(Path(cfg[key]).is_absolute() or ':' in cfg[key] or cfg[key].startswith('/'), key)
        csproj = (kit / 'scripts/studio/CcStudioCtl/CcStudioCtl.csproj').read_text(encoding='utf-8')
        self.assertNotIn('<KKRef>', csproj)
        self.assertNotIn('BaseOutputPath', csproj)
        self.assertIn("Condition=\"'$(KKRef)' == ''\"", csproj)


if __name__ == '__main__': unittest.main(verbosity=2)
