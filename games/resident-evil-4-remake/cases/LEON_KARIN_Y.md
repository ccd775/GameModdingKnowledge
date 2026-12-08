# Case: Karin_Y → Leon, native hit blood (r9-r11)

> Status: r9 `runtime-rejected` (no blood); r10 `runtime-confirmed` (user hit test
> 2026-12-08: blood visible, brightness normal); r11 `offline-accepted` (slower fade)
> Project: [`KarinYReplaceLeon/SOP.md`](../../../SOURCE_REFERENCES.md#local-only)
> Evidence: `KarinYReplaceLeon/Work/reports/r10-release.json`, `r11-release.json`,
> `Work/r10-blood/*/r10-build-report.json`, `Work/r11-blood/*/r11-build-report.json`;
> scripts `Scripts/build_r9_blood_uv2.py`, `build_r10_record_bind.py`, `build_r11_slow_fade.py`
> Build: 22377325 (all concrete values below are `case-derived`)

The goal was the game's own hit blood on a replacement, at normal brightness. An earlier attempt on
other Karin PAKs moved the materials onto a blood-capable master and the character turned very dark.
Karin_Y r8 already used blood-capable masters (`Character_Detail`, `Character_Player_Default`,
`BloodIntensity=1`) with its own correctly packed textures, so this case changed no material, master,
or texture. The shared contract is
[`TECHNICAL_CONTRACTS.md` §4.7](../TECHNICAL_CONTRACTS.md#47-dynamic-blood-dirt-and-wet-record-system).

## Sequence

| Candidate | Single variable | Result |
| --- | --- | --- |
| r9 | UV2 stream added to all 9 Karin meshes: UV1 islands rescaled to world area and shelf-packed with a 0.0025 gutter, hidden compatibility submeshes UV2 = 0; Ashley's borrowed wet mask (sampled via UV2) set to `NullWhite` | `runtime-rejected`: user walked into a group of enemies and took hits, no blood |
| r10 | In 23 costume/face PFBs, the first N `MaterialParam(RecordSys_rtt)` renamed from hidden native names to visible Karin materials (body: Skin, Fabric, MetalDark, MetalBlue; face: Skin) | `runtime-confirmed`: blood visible, brightness unchanged |
| r11 | `ReLibMarkStampController.IntervalFrameR/G/B/A` 24 to 240 in the same 23 PFBs (8 bytes each) | `offline-accepted`; fade expected about 10x slower, dirt and wet included |

## Reusable lessons

| Class | Lesson |
| --- | --- |
| `invariant` | Blood needs four links: master slot, UV2, PFB name binding, Stamp. A missing UV2 and a name binding that points at hidden materials both look the same in game (no blood), so check all four before changing anything. |
| `invariant` | The record binding is by material name, not index. Keeping native names on hidden compatibility submeshes (needed for gameplay lookups) silently steals the binding from the visible surface. |
| `build-sensitive` | `RecordSys_rtt` slot present: `Character_Detail`, `Character_Player_Default`. Absent: `Character_Hair`, `Character_ReflectiveTransparent`, `Character_FakeGem`, `Env_Default_Emissive`. |
| `case-derived` | Leon's native hair PFB (`cha000_21`) has no Stamp or record components; native Leon hair never shows blood either. Hair blood would need a different master and new PFB components; not attempted. |
| `case-derived` | PFBs whose MDF the Mod does not ship (alternate costume variants) were skipped: the native MDF has no Karin materials to bind. |
| `case-derived` | The no-fade face variant `cha000_11` uses interval 240, update 0, operand 0, which is a native example of a slower or frozen record layer. |
| `reference-inferred` | The earlier dark result came from rebinding a Character-layout NRMR that a converter had bound to the Env NRRC slot (B = 0, smoothness in A) straight into `Character_Player_Default`: native Character NRMR has B near 1. Native texture statistics and the repair are in [`BLOOD_REFURBISH_BATCH.md`](BLOOD_REFURBISH_BATCH.md); not yet runtime-checked. |

## Deployment note

Runtime tests used a single-file `re_chunk_000.pak.patch_007.pak` (KPKA v4, raw deflate) swapped in
with the game closed, followed by a hash check. The Fluffy ZIP carries the same staging tree.
