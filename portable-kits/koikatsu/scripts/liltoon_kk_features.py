"""lilToon feature stripping for KK (Unity 5.6 player: at most 32 texture parameters per shader program).

The stock lilToon pass shaders (ltspass_*.shader) define every LIL_FEATURE_* and reference 42-57 textures, so
KK rejects their FORWARD passes ("uses N texture parameters, more than the 32 supported") and falls back to
Unlit/Texture. lilToon itself strips features per project when it builds avatars (lilToonSetting.cs:
SetupShaderSettingFromMaterial + CheckTextures); this is a port of those rules for dumped materials.

usage:
  python liltoon_kk_features.py report <mats.json> [names...]          features per material and for the set
  python liltoon_kk_features.py apply  <mats.json> <Shader dir> [--ns NAME] [names...]
      rewrites the feature block of every ltspass_*.shader in <Shader dir> (run on the KMT copy, never on the
      pristine lilToon source); --ns renames Hidden/ltspass_* to Hidden/NAME/ltspass_* in every .shader there
  Check the built bundle with bundle_texcount.py (every program must stay <= 32).
"""
import json
import re
import sys
from pathlib import Path

ZERO4 = [0.0, 0.0, 0.0, 0.0]
HSVG = [0.0, 1.0, 1.0, 1.0]
DECAL_ANIM = [1.0, 1.0, 1.0, 30.0]

# (feature, float property that must be non-zero)
FLOAT_RULES = [
    ("SHADOW", "_UseShadow"), ("RIMSHADE", "_UseRimShade"), ("MAIN_GRADATION_MAP", "_MainGradationStrength"),
    ("MAIN2ND", "_UseMain2ndTex"), ("MAIN3RD", "_UseMain3rdTex"), ("ALPHAMASK", "_AlphaMaskMode"),
    ("EMISSION_1ST", "_UseEmission"), ("EMISSION_2ND", "_UseEmission2nd"), ("NORMAL_1ST", "_UseBumpMap"),
    ("NORMAL_2ND", "_UseBump2ndMap"), ("ANISOTROPY", "_UseAnisotropy"), ("REFLECTION", "_UseReflection"),
    ("MATCAP", "_UseMatCap"), ("MATCAP_2ND", "_UseMatCap2nd"), ("RIMLIGHT", "_UseRim"),
    ("RIMLIGHT_DIRECTION", "_RimDirStrength"), ("GLITTER", "_UseGlitter"), ("BACKLIGHT", "_UseBacklight"),
    ("PARALLAX", "_UseParallax"), ("POM", "_UsePOM"), ("AUDIOLINK", "_UseAudioLink"),
    ("AUDIOLINK_VERTEX", "_AudioLink2Vertex"), ("AUDIOLINK_LOCAL", "_AudioLinkAsLocal"), ("DITHER", "_UseDither"),
    ("SHADOW_LUT", "_ShadowColorType"),
]
# (feature, vector property, default value)
VECTOR_RULES = [
    ("ANIMATE_MAIN_UV", "_MainTex_ScrollRotate", ZERO4), ("MAIN_TONE_CORRECTION", "_MainTexHSVG", HSVG),
    ("ANIMATE_DECAL", "_Main2ndTexDecalAnimation", DECAL_ANIM), ("ANIMATE_DECAL", "_Main3rdTexDecalAnimation", DECAL_ANIM),
    ("ANIMATE_EMISSION_UV", "_EmissionMap_ScrollRotate", ZERO4), ("ANIMATE_EMISSION_UV", "_Emission2ndMap_ScrollRotate", ZERO4),
    ("ANIMATE_EMISSION_MASK_UV", "_EmissionBlendMask_ScrollRotate", ZERO4),
    ("ANIMATE_EMISSION_MASK_UV", "_Emission2ndBlendMask_ScrollRotate", ZERO4),
]
TEXTURES = """MainGradationTex MainColorAdjustMask Main2ndTex Main2ndBlendMask Main2ndDissolveMask Main2ndDissolveNoiseMask
Main3rdTex Main3rdBlendMask Main3rdDissolveMask Main3rdDissolveNoiseMask AlphaMask BumpMap Bump2ndMap Bump2ndScaleMask
AnisotropyTangentMap AnisotropyScaleMask AnisotropyShiftNoiseMask ShadowBorderMask ShadowBlurMask ShadowStrengthMask
ShadowColorTex Shadow2ndColorTex Shadow3rdColorTex RimShadeMask BacklightColorTex SmoothnessTex MetallicGlossMap
ReflectionColorTex ReflectionCubeTex MatCapTex MatCapBlendMask MatCapBumpMap MatCap2ndTex MatCap2ndBlendMask
MatCap2ndBumpMap RimColorTex GlitterColorTex GlitterShapeTex EmissionMap EmissionBlendMask EmissionGradTex
Emission2ndMap Emission2ndBlendMask Emission2ndGradTex ParallaxMap AudioLinkMask AudioLinkLocalMap DissolveMask
DissolveNoiseMask OutlineTex OutlineWidthMask OutlineVectorTex""".split()
# lilToon writes these three whatever the materials say (lilToonSetting.BuildShaderSettingString)
ALWAYS_TEX = ["Main2ndDissolveNoiseMask", "Main3rdDissolveNoiseMask", "DissolveNoiseMask"]
# order of the generated block (BuildShaderSettingString), with lilToon's nesting conditions
ORDER = """ANIMATE_MAIN_UV MAIN_TONE_CORRECTION MAIN_GRADATION_MAP MAIN2ND MAIN3RD DECAL ANIMATE_DECAL LAYER_DISSOLVE ALPHAMASK
SHADOW RECEIVE_SHADOW SHADOW_3RD SHADOW_LUT RIMSHADE EMISSION_1ST EMISSION_2ND ANIMATE_EMISSION_UV ANIMATE_EMISSION_MASK_UV
EMISSION_GRADATION NORMAL_1ST NORMAL_2ND ANISOTROPY REFLECTION MATCAP MATCAP_2ND RIMLIGHT RIMLIGHT_DIRECTION GLITTER
BACKLIGHT PARALLAX POM CLIPPING_CANCELLER DISTANCE_FADE AUDIOLINK AUDIOLINK_VERTEX AUDIOLINK_LOCAL DISSOLVE DITHER
UDIMDISCARD OUTLINE_TONE_CORRECTION OUTLINE_RECEIVE_SHADOW ANIMATE_OUTLINE_UV""".split()
NEEDS = {"DECAL": ("MAIN2ND", "MAIN3RD"), "ANIMATE_DECAL": ("MAIN2ND", "MAIN3RD"), "LAYER_DISSOLVE": ("MAIN2ND", "MAIN3RD"),
         "RECEIVE_SHADOW": ("SHADOW",), "SHADOW_3RD": ("SHADOW",), "SHADOW_LUT": ("SHADOW",),
         "ANIMATE_EMISSION_UV": ("EMISSION_1ST", "EMISSION_2ND"), "ANIMATE_EMISSION_MASK_UV": ("EMISSION_1ST", "EMISSION_2ND"),
         "EMISSION_GRADATION": ("EMISSION_1ST", "EMISSION_2ND"), "RIMLIGHT_DIRECTION": ("RIMLIGHT",), "POM": ("PARALLAX",),
         "AUDIOLINK_VERTEX": ("AUDIOLINK",), "AUDIOLINK_LOCAL": ("AUDIOLINK",)}


def features(mat):
    fl, co, tex = mat["floats"], mat["colors"], mat["tex"]
    nz = lambda k: abs(fl.get(k, 0.0)) > 0.0
    vec = lambda k: co.get(k)
    out = set()
    for feat, prop in FLOAT_RULES:
        if nz(prop):
            out.add(feat)
    for feat, prop, default in VECTOR_RULES:
        v = vec(prop)
        if v is not None and [round(x, 6) for x in v] != default:
            out.add(feat)
    if nz("_UseShadow") and any(fl.get(k, 0.0) > 0.0 for k in ("_ShadowReceive", "_Shadow2ndReceive", "_Shadow3rdReceive")):
        out.add("RECEIVE_SHADOW")
    if (vec("_Shadow3rdColor") or ZERO4)[3] != 0.0:
        out.add("SHADOW_3RD")
    if nz("_Main2ndTexIsDecal") or nz("_Main3rdTexIsDecal"):
        out.add("DECAL")
    for k in ("_Main2ndDissolveParams", "_Main3rdDissolveParams"):
        if (vec(k) or ZERO4)[0] != 0.0:
            out.add("LAYER_DISSOLVE")
    if (vec("_DissolveParams") or ZERO4)[0] != 0.0:
        out.add("DISSOLVE")
    if (vec("_DistanceFade") or ZERO4)[2] != 0.0:
        out.add("DISTANCE_FADE")
    if nz("_UDIMDiscardCompile"):
        out.add("UDIMDISCARD")
    if mat["shader"].endswith("_o.shader") or "outline" in mat["shader"].lower():
        if [round(x, 6) for x in (vec("_OutlineTex_ScrollRotate") or ZERO4)] != ZERO4:
            out.add("ANIMATE_OUTLINE_UV")
        if [round(x, 6) for x in (vec("_OutlineTexHSVG") or HSVG)] != HSVG:
            out.add("OUTLINE_TONE_CORRECTION")
        if nz("_OutlineLitShadowReceive"):
            out.add("OUTLINE_RECEIVE_SHADOW")
    # IDMASK stays off in KK (needs UV4-7 + SV_VertexID); report it so a material that needs it is noticed
    if any(nz(k) for k in [f"_IDMask{i}" for i in range(1, 9)] + [f"_IDMaskPrior{i}" for i in range(1, 9)]):
        out.add("!IDMASK")
    tset = {t for t in TEXTURES if tex.get("_" + t, {}).get("path")}
    return out, tset


def define_block(feats, texs, indent):
    lines = []
    for f in ORDER:
        if f in feats and (f not in NEEDS or any(n in feats for n in NEEDS[f])):
            lines.append(f"#define LIL_FEATURE_{f}")
    for t in TEXTURES:
        if t in texs or t in ALWAYS_TEX:
            lines.append(f"#define LIL_FEATURE_{t}")
    return "".join(indent + l + "\n" for l in lines)


def load(path, names):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    mats = {k: v for k, v in d.items() if not k.startswith("_")}
    if names:
        missing = [n for n in names if n not in mats]
        if missing:
            sys.exit(f"unknown materials: {missing}")
        mats = {n: mats[n] for n in names}
    return mats


def union(mats):
    fs, ts = set(), set()
    for m in mats.values():
        f, t = features(m)
        fs |= f
        ts |= t
    return fs, ts


def apply(shader_dir, feats, texs):
    block_re = re.compile(r"(    SubShader\s*\{\s*\n\s*HLSLINCLUDE\s*\n)((?:[ \t]*(?://\s*)?#define LIL_FEATURE_\w+.*\n)+)")
    done = []
    for p in sorted(Path(shader_dir).glob("ltspass_*.shader")):
        s = p.read_text(encoding="utf-8")
        m = block_re.search(s)
        if not m:
            sys.exit(f"feature block not found in {p.name}")
        indent = m.group(2)[:len(m.group(2)) - len(m.group(2).lstrip(" \t"))]
        s = s[:m.start(2)] + define_block(feats, texs, indent) + s[m.end(2):]
        p.write_text(s, encoding="utf-8", newline="\n")
        done.append(p.name)
    return done


def namespace(shader_dir, ns):
    """UsePass is resolved by name in the KK player (serialized m_UseName), so two mods that ship differently
    stripped Hidden/ltspass_* would pick up each other's passes. Give the pass shaders a per-mod name;
    idempotent (an existing namespace is replaced)."""
    pat = re.compile(r'"Hidden/(?:\w+/)?ltspass_')
    n = 0
    for p in sorted(Path(shader_dir).glob("*.shader")):
        s = p.read_text(encoding="utf-8")
        t, k = pat.subn(f'"Hidden/{ns}/ltspass_', s)
        if k and t != s:
            p.write_text(t, encoding="utf-8", newline="\n")
        n += k
    return n


if __name__ == "__main__":
    cmd, mats_path = sys.argv[1], sys.argv[2]
    if cmd == "report":
        mats = load(mats_path, sys.argv[3:])
        for n, m in mats.items():
            f, t = features(m)
            print(f"{n:28s} {m['shader']:22s} feats={len(f):2d} tex={len(t):2d}  {' '.join(sorted(f))} | {' '.join(sorted(t))}")
        fs, ts = union(mats)
        print(f"\nUNION feats={len(fs)} tex={len(ts)}\n  {' '.join(sorted(fs))}\n  {' '.join(sorted(ts))}")
    elif cmd == "apply":
        rest = sys.argv[4:]
        ns = None
        if rest[:1] == ["--ns"]:
            ns, rest = rest[1], rest[2:]
        mats = load(mats_path, rest)
        fs, ts = union(mats)
        fs.discard("!IDMASK")
        print("patched:", apply(sys.argv[3], fs, ts), f"feats={len(fs)} tex={len(ts)}")
        if ns:
            print("namespaced references:", namespace(sys.argv[3], ns))
    else:
        sys.exit(__doc__)
