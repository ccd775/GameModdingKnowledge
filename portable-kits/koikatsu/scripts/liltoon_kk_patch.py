"""Patch lilToon 2.x (Built-in RP shaders) so it compiles under Koikatsu's Unity 5.6.2f1.

Usage: python liltoon_kk_patch.py <dir containing lts*.shader / ltspass_*.shader>
Edits the files in place (run on a copy of Assets/lilToon/Shader). Idempotent.

Fixes, each found by compiling in Unity 5.6 batchmode (a lilToon-only probe project):
  1. lts*.shader end with a fake "LightMode=Never" pass (Unity 2022 UV-stripping workaround) that reads
     TEXCOORD4-7 and SV_VertexID. Unity 5.6 meshes have UV0-3 only -> the pass is removed.
  2. ZClip [_ZClip] / [_OutlineZClip] / [_PreZClip] are ShaderLab 2017.1+ (parse error in 5.6) -> commented out (5.6 default = clip on).
  3. LIL_FEATURE_IDMASK reads UV4-7 + SV_VertexID -> disabled (WatchCat does not use the ID mask).
  4. Inline sampler states (2017.1+) are missing: "sampler 'lil_sampler_linear_clamp' has no matching texture".
     The two shared samplers are re-bound to hidden dummy textures (see SAMPLER_DECL_NEW); the dummies are
     declared as hidden properties next to _lilToonVersion so materials serialize them.
"""
import re
import sys
from pathlib import Path

FAKE_PASS = re.compile(
    r"\n[ \t]*Pass\s*\{\s*Tags\s*\{\s*\"LightMode\"\s*=\s*\"Never\"\s*\}.*?ENDHLSL\s*\}", re.S)


def patch(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8-sig")
    orig = text
    notes = []
    text, n = FAKE_PASS.subn("\n        // KK/Unity 5.6: fake UV-stripping pass removed (needs TEXCOORD4-7)", text)
    if n:
        notes.append(f"fake pass x{n}")
    text, n = re.subn(r"^([ \t]*)(ZClip \[_\w*ZClip\])[ \t]*$", r"\1// \2  (KK/Unity 5.6: ShaderLab 2017.1+)", text, flags=re.M)
    if n:
        notes.append(f"ZClip x{n}")
    text, n = re.subn(r"^([ \t]*)#define LIL_FEATURE_IDMASK[ \t]*$", r"\1// #define LIL_FEATURE_IDMASK  (KK/Unity 5.6: needs UV4-7 + SV_VertexID)", text, flags=re.M)
    if n:
        notes.append(f"IDMASK x{n}")
    if "_lilKKRepeatTex" not in text:
        props = ('        [HideInInspector] _lilKKRepeatTex ("KK sampler repeat", 2D) = "white" {}\n'
                 '        [HideInInspector] _lilKKClampTex ("KK sampler clamp", 2D) = "white" {}\n'
                 '        [HideInInspector] _lilKKSamplerTouch ("KK sampler touch", Float) = 0\n')
        text, n = re.subn(r"^[ \t]*\[HideInInspector\][ \t]*_lilToonVersion[^\n]*\n",
                          lambda m: m.group(0) + props, text, count=1, flags=re.M)
        if n:
            notes.append("KK sampler props")
    if text != orig:
        path.write_text(text, encoding="utf-8")
    return notes


SAMPLER_DECL_OLD = "SAMPLER(lil_sampler_trilinear_repeat);\nSAMPLER(lil_sampler_linear_clamp);\n"
SAMPLER_DECL_NEW = """// KK/Unity 5.6: no inline sampler states. The two shared samplers are bound to two hidden dummy textures
// (_lilKKRepeatTex: Repeat + Trilinear, _lilKKClampTex: Clamp + Bilinear; set them on every material).
// Unity 5.6 only binds a sampler whose texture survives compilation in that stage, so each stage "touches"
// both textures, scaled by _lilKKSamplerTouch (always 0, a uniform so the compiler cannot drop it).
TEXTURE2D(_lilKKRepeatTex);
SAMPLER(sampler_lilKKRepeatTex);
TEXTURE2D(_lilKKClampTex);
SAMPLER(sampler_lilKKClampTex);
float _lilKKSamplerTouch;
#define lil_sampler_trilinear_repeat sampler_lilKKRepeatTex
#define lil_sampler_linear_clamp     sampler_lilKKClampTex
#define LIL_KK_SAMPLER_TOUCH ((LIL_SAMPLE_2D_LOD(_lilKKRepeatTex, sampler_lilKKRepeatTex, float2(0.5, 0.5), 0).r + LIL_SAMPLE_2D_LOD(_lilKKClampTex, sampler_lilKKClampTex, float2(0.5, 0.5), 0).r) * _lilKKSamplerTouch)
#if !defined(BEFORE_OUTPUT)
    #define BEFORE_OUTPUT fd.col.r += LIL_KK_SAMPLER_TOUCH;
#endif
"""
VERT_POS_OLD = "        LIL_V2F_OUT_BASE.positionCS     = vertexInput.positionCS;\n"
VERT_POS_NEW = ("        LIL_V2F_OUT_BASE.positionCS     = vertexInput.positionCS;\n"
                "        LIL_V2F_OUT_BASE.positionCS.x  += LIL_KK_SAMPLER_TOUCH; // KK/Unity 5.6 sampler binding\n")


SHADOW_OLD = "        LIL_TRANSFER_SHADOW_CASTER(input, LIL_V2F_OUT_BASE);\n"
SHADOW_NEW = ("        LIL_TRANSFER_SHADOW_CASTER(input, LIL_V2F_OUT_BASE);\n"
              "        LIL_V2F_OUT_BASE.positionCS.x += LIL_KK_SAMPLER_TOUCH; // KK/Unity 5.6 sampler binding\n")
METAV_OLD = "        LIL_TRANSFER_METAPASS(input,LIL_V2F_OUT_BASE);\n"
METAV_NEW = ("        LIL_TRANSFER_METAPASS(input,LIL_V2F_OUT_BASE);\n"
             "        LIL_V2F_OUT_BASE.positionCS.x += LIL_KK_SAMPLER_TOUCH; // KK/Unity 5.6 sampler binding\n")
META_OLD = "        metaInput.Albedo = abs(fd.albedo);\n"
META_NEW = ("        metaInput.Albedo = abs(fd.albedo);\n"
            "        metaInput.Albedo.r += LIL_KK_SAMPLER_TOUCH; // KK/Unity 5.6 sampler binding\n")


def patch_includes(inc: Path) -> None:
    for name, old, new in (("lil_common_input.hlsl", SAMPLER_DECL_OLD, SAMPLER_DECL_NEW),
                           ("lil_common_vert.hlsl", VERT_POS_OLD, VERT_POS_NEW),
                           ("lil_common_vert.hlsl", SHADOW_OLD, SHADOW_NEW),
                           ("lil_common_vert.hlsl", METAV_OLD, METAV_NEW),
                           ("lil_pass_meta.hlsl", META_OLD, META_NEW)):
        p = inc / name
        text = p.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        if new in text:
            continue
        if text.count(old) != 1:
            raise SystemExit(f"{name}: anchor found {text.count(old)} times, expected 1 (lilToon version changed?)")
        p.write_text(text.replace(old, new), encoding="utf-8")
        print(name, "shared samplers -> dummy textures")


def main() -> int:
    root = Path(sys.argv[1])
    for p in sorted(root.glob("*.shader")):
        notes = patch(p)
        if notes:
            print(p.name, ", ".join(notes))
    patch_includes(root / "Includes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
