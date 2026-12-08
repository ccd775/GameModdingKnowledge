# Case: blood refurbish of eight Leon/Ada replacement packages

> Status: all eight `offline-accepted` (2026-12-08); runtime check pending
> Build: 22377325 (all concrete values are `case-derived`)
> Method source: [`LEON_KARIN_Y.md`](LEON_KARIN_Y.md) r10/r11 (`runtime-confirmed` blood at normal brightness)
> Contract: [`TECHNICAL_CONTRACTS.md` §4.7](../TECHNICAL_CONTRACTS.md#47-dynamic-blood-dirt-and-wet-record-system)

After Karin Y on Leon showed native hit blood, the same four links were added to
the other Leon and Ada replacements. The packages fell into three classes. Each
needs a different amount of work.

| Class | Packages | Masters before | Work |
| --- | --- | --- | --- |
| A | 2 (own builds) | already blood-capable | PFB record names, fade interval, new UV2 |
| B | 3 (own builds) | `Character_Default` (no record slot) | master conversion from runtime-confirmed templates, then A |
| C | 3 (third-party VRC conversions, emission already off) | `Env_Default_Emissive` | texture repack, master conversion, UV2 rewrite in place, PAK patched in sequence, then A |

## Steps that generalised

1. **Survey first.** For every Mesh, MDF, and PFB, record UV count and vertex elements, the master and record
   slot of each material, record `MaterialParam` names, Stamps, and fade intervals. Each class above was
   decided from this survey, not from file names.
2. **Bind only what the package ships.** A PFB is retargeted only when it has record params, a Stamp, a
   single Mesh, and the package ships that Mesh and MDF. Targets are the visible, blood-capable materials
   by LOD0 triangle count, at most as many as the native params. Eyes and hair are excluded.
3. **Determinism.** Two independent builds per package must give the same staging digest, and two
   packaging runs must give identical bytes. After packing, re-extract and compare with staging.

## Class B: master conversion

Cloth went to `Character_Detail`, using the cut-out template of a sibling package. Skin went to
`Character_Player_Default`, using the Karin Y skin material. The source kept its name, flags, shader fields,
base textures, and shared property values. Two traps:

- `Character_Detail` names `SSSChannel` what `Character_Default` names `SSS_Channel`. Without an alias, the
  value is silently dropped.
- `DissolveRate` exists only in the source master. Dropping it is safe only at its neutral value.

## Class C: VRC-converted packages

| Observation | Evidence | Consequence |
| --- | --- | --- |
| The bound "NRMR" is Character layout: R/G normal, B 0, A 0.13-0.47 (highest on metal, so smoothness) | per-channel stats vs 8 native Env NRRC and 4 native Character NRMR | Env read it wrongly all along; a 10x emissive hid it |
| Rebinding it unchanged into a Character slot went dark | earlier runtime attempt | B = 0 lands where native has about 1 |
| Repair: NRMR to (R, G, 255, 255 - A), new path, BC7 with full mips | re-decode: B/A mean error < 1/255; resulting roughness 0.70-0.76 (native 0.55-0.9) | `reference-inferred` until runtime |
| Existing UV2 overlaps (body about 97%, face equals UV1) | rasterized overlap per visible submesh | UV2 rewritten in place; hair submeshes set to 0 |
| The converter's MDFs share strings | byte round trip fails, field round trip passes | compare material fields, not bytes |
| One PAK was packed by REE.Packer with per-entry checksums | KPKA entry field 6 non-zero on all entries | changed entries rewritten with checksum 0; others byte-identical |
| Some entries have no known path (audio, thumbnails, unreferenced MDF/PFB/TEX) | name resolution from known packages and PFB/MDF references | kept by hash in their original position; new textures appended |
| A main-game PFB points at the Mercenaries mesh path | PFB resource strings | the binding follows the mesh the PFB actually loads |

Encoder choice: re-encoding a noisy normal (neighbour difference about 20/255) costs about 8/255 mean
error in R/G with the quick BC7 mode. The best mode costs 6.4/255 and takes 30x longer, so the quick
mode is used, with a no-bias check.

## Open questions

- Runtime brightness of the class C repair, and whether `Character_Detail` shading suits the converted skin.
- Hair has no record slot in either master family, so hair blood is still out of scope (native Leon hair has none either).
