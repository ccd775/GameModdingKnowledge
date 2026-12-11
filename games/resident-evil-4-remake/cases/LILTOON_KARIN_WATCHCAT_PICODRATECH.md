# Case: lilToon shading for Karin WatchCat and PicodraTech (Leon, Ada)

> Status: injection, layer, flow, source-UV scroll, and alpha fade `runtime-confirmed`;
> the last WatchCat package (LILTOON5) is `offline-accepted`, runtime check pending
> Build: 22377325 (all concrete values are `case-derived` or `build-sensitive`)
> Dates: 2026-12-09 to 2026-12-10
> Contracts: [`TECHNICAL_CONTRACTS.md` §4.6, §4.8, §4.9](../TECHNICAL_CONTRACTS.md#48-custom-shading-in-a-private-master-liltoon-layer);
> MHWs port: `games/monster-hunter-wilds/TECHNICAL_CONTRACTS.md` §5.4 and
> `games/monster-hunter-wilds/cases/KARIN_LILTOON_VARIANTS.md`

The user supplied the Unity package of each avatar and asked for the Unity look:
lilToon toon shading, matcaps, and flowing emission. The base replacements
(WatchCat on Leon; PicodraTech on Leon and Ada) already existed. This work
added a shading layer on top of them and then corrected what the user saw.

## Sequence

| Step | Change | Result | Evidence |
| --- | --- | --- | --- |
| T1 | Diagnostic patch of `PS_GBuffer` in a private master copy | view-space normal colour and moving UV stripes on one material; time input works; heap family alone suffices | `runtime-confirmed`, figure showcase |
| T2 | lilToon layer: matcap x2, rim, emission (UV scroll, blink), per-material parameters | three materials under one master show three different settings | `runtime-confirmed` |
| T3/T4 | second emission layer; WatchCat package with layer | cyan flow lines and matcaps visible | `runtime-confirmed` |
| T5 | layer r4: 16-bit atlas -> source-UV map so a mask authored in source UV scrolls correctly | smooth map, band flows via both mesh UV and map | `runtime-confirmed` |
| T6/T7 | PicodraTech on Leon and Ada, one private master path per character | both load in the showcase | `runtime-confirmed` |
| T8a | layer r5 (full-resolution scroll mask) and dithered alpha on `PS_GBuffer` only | sock flow sharp; sock top became a **hard edge** | rejected |
| T8b | same discard added to `PS_ShadowCast` (depth prepass) | sock top fades as in Unity, on Leon and Ada | `runtime-confirmed`, remote test PC |
| T9 | WatchCat: metallic from Unity maps, `-sepalpha` masks and base pages, emission gain 1.0 | outfit white again; matcaps and flow visible at distance; flow animates in frame sequences | `runtime-confirmed`, remote test PC |
| LILTOON5 | base pages re-encoded with `-srgb`; template `DetailMap` nulled; package hash list rewritten | page 03 decodes to the source mean (181.8, mean abs diff 0.2); 203/203 detail slots nulled; 0 hash mismatches | `offline-accepted` |

## Rejected or superseded conclusions

- **"The chrome jacket is faithful"** (T4). Wrong. The source float `_Metallic`
  is 1, but Unity multiplies it by a metallic map that is black except buckles.
  The atlas had baked the float alone.
- **"The remaining wash-out is showcase exposure"** (T9). Partly wrong. The
  rewritten base pages had been sRGB-encoded twice (page mean 181.8 -> 213.7;
  dark print read as light gray). The vanilla pistol was also lifted in the
  showcase, so some exposure effect may remain; recheck with LILTOON5.
- **"Masks are fine because they look right up close."** The masks keep the rim
  mask in alpha, which is 0 for materials without rim. texconv's default mip
  filter then zeroed their RGB from mip 1, so matcap and emission disappeared
  at normal viewing distance. This also hit the delivered PicodraTech packages
  and MHWs v1.
- **Patching only the G-buffer pass for alpha** (T8a): see §4.8 for the
  depth prepass.

## Observations worth keeping

- lilToon "flow" with emission UV mode 4 is a colour cycle driven by
  (|N.V| + scroll * t) over a radial gradient (cyan <-> white, 2 s period here),
  not a band that moves across the surface. Judge it with a frame sequence, not
  a single frame.
- A gradient set as the emission gradient may be constant white (a no-op);
  check before porting it.
- Per-character private master paths (`..._r7.mmtr`, `..._r7_ada.mmtr`,
  `..._r7_wc.mmtr`) let Leon and Ada Mods be installed together.
- Version tags in `modinfo.ini` (`lilToon4`, `lilToon5`) keep variants apart in
  Fluffy; a plain click in Fluffy's list is ignored, hold the button about
  150 ms.
- The Unity reference views (front, side, back) were the acceptance
  reference; the user's back-view screenshot found the inherited rib detail.

## Not done

- Outline, shadow colour, backlight; hair (`Character_Hair`) and face masters.
- Source normal strength (`_UseBumpMap`, `_BumpScale`) not applied to the atlas
  normals.
- PicodraTech packages still carry the alpha-weighted-mip masks and the
  inherited rib detail; WatchCat LILTOON5 has not been run in game.

## Reproduce the checks

1. Decode each written TEX to PNG with the same colour space and compare per
   material with the source page (mean and mean absolute difference).
2. Decode mips 1-3 of every TEX with data in alpha and check RGB where A = 0.
3. Re-read every MDF and list `DetailMap` per prefix material.
4. Recompute SHA-256 of every ZIP entry against the package's `manifest.sha256`.
