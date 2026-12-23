// Batch builder for whole-character KK items (skinned clothes + skinned accessories) with lilToon materials.
// Unity 5.6.2f1 + KMT project. Run:
//   Unity.exe -batchmode -nographics -quit -projectPath <KMT_work> -executeMethod KKCharBuild.Build -kkspec <spec.json>
// The spec is written by Mods/kk/scripts/kkfit/build_char.py. Copy of record: Mods/kk/scripts/unity/KKCharBuild.cs
//
// Clothes prefab (like the [Ashu]Karin sample): root (ChaClothesComponent, BoneImplantProcess*, DynamicBone*)
//   -> cf_j_root (copy of the captured KK skeleton, extra chains inserted under KK bones) + cf_o_root -> meshes.
//   KK rebinds the renderers to the body by bone name and deletes the copy; ModBoneImplantor first moves each
//   implanted chain under the body bone named like its parent here.
// Accessory prefab: root (ChaAccessoryComponent, DynamicBone*) -> N_move -> own bones + meshes.
// Bind poses = bone.worldToLocal * mesh.localToWorld with the prefab at the origin, i.e. the captured T-pose.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static class KKCharBuild
{
    [Serializable] public class FloatProp { public string name; public float value; }
    [Serializable] public class ColorProp { public string name; public float r, g, b, a; }
    [Serializable] public class TexProp { public string name, path; public float sx = 1, sy = 1, ox, oy; }
    [Serializable] public class MatSpec
    {
        public string name, shader; public int renderQueue = -1; public string[] keywords;
        public FloatProp[] floats; public ColorProp[] colors; public TexProp[] textures;
    }
    [Serializable] public class TexSpec
    {
        public string path; public int textureType, sRGB = 1, wrapU, wrapV, filterMode = 1, mipmaps = 1;
        public int alphaIsTransparency, textureShape = 1, maxTextureSize = 2048;
    }
    [Serializable] public class BoneSpec { public string name, parent; public float[] p, r, s; }
    [Serializable] public class MeshRef { public string name, file; public string[] materials; public int recalcNormals; }
    [Serializable] public class Implant { public string src, dst; }
    [Serializable] public class DynSpec
    {
        public string root; public float damping, elasticity, stiffness, inert, radius, gx, gy, gz;
        public string[] exclusions;
    }
    [Serializable] public class ItemSpec
    {
        public string kind, prefab, thumb;
        public MeshRef[] meshes; public BoneSpec[] bones; public Implant[] implants; public DynSpec[] dynamicBones;
    }
    [Serializable] public class Spec
    {
        public string workDir, outDir, buildTarget, bundle, thumbBundle;
        public MatSpec[] materials; public TexSpec[] textures; public BoneSpec[] skeleton; public ItemSpec[] items;
        public string[] extraAssets;       // loaded by name at runtime (e.g. the top's OverBodyMask texture)
    }
    [Serializable] class MeshData
    {
        public float[] vertices, normals, uv; public int[] triangles, submeshStarts; public string[] bones;
        public int[] bwIdx; public float[] bwVal;
    }

    static string Arg(string name)
    {
        var a = Environment.GetCommandLineArgs();
        for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
        throw new Exception("missing argument " + name);
    }

    public static void Build()
    {
        var spec = JsonUtility.FromJson<Spec>(File.ReadAllText(Arg("-kkspec")));
        AssetDatabase.Refresh();
        var samplers = SamplerTextures(spec.workDir);
        foreach (var t in spec.textures) ImportTexture(t);
        AssetDatabase.Refresh();
        var mats = new Dictionary<string, Material>();
        foreach (var m in spec.materials) mats[m.name] = CreateMaterial(spec.workDir, m, samplers);

        var prefabs = new List<string>(); var thumbs = new List<string>();
        foreach (var it in spec.items)
        {
            prefabs.Add(it.kind == "clothes" ? Clothes(spec, it, mats) : Accessory(spec, it, mats));
            if (it.thumb == null || thumbs.Contains(it.thumb)) continue;
            ImportTexture(new TexSpec { path = it.thumb, mipmaps = 0, maxTextureSize = 256 });
            thumbs.Add(it.thumb);
        }
        if (spec.extraAssets != null) prefabs.AddRange(spec.extraAssets);
        // KMT stubs touch _Color* in edit mode: re-apply every material value last.
        foreach (var m in spec.materials) ApplyMaterial(mats[m.name], m, samplers);
        AssetDatabase.SaveAssets();

        Directory.CreateDirectory(spec.outDir);
        var builds = new[]
        {
            new AssetBundleBuild { assetBundleName = spec.bundle, assetNames = prefabs.ToArray() },
            new AssetBundleBuild { assetBundleName = spec.thumbBundle, assetNames = thumbs.ToArray() },
        };
        var target = (BuildTarget)Enum.Parse(typeof(BuildTarget), spec.buildTarget);
        var manifest = BuildPipeline.BuildAssetBundles(spec.outDir, builds, BuildAssetBundleOptions.ChunkBasedCompression, target);
        Debug.Log("KKCHAR bundle build " + (manifest != null ? "ok" : "FAILED") + " -> " + spec.outDir);
    }

    // ---------- hierarchy helpers ----------
    static Transform MakeBone(BoneSpec b, Transform parent)
    {
        var go = new GameObject(b.name);
        go.transform.SetParent(parent, false);
        go.transform.localPosition = new Vector3(b.p[0], b.p[1], b.p[2]);
        go.transform.localRotation = b.r != null && b.r.Length == 4 ? new Quaternion(b.r[0], b.r[1], b.r[2], b.r[3]) : Quaternion.identity;
        go.transform.localScale = b.s != null && b.s.Length == 3 ? new Vector3(b.s[0], b.s[1], b.s[2]) : Vector3.one;
        return go.transform;
    }

    static Dictionary<string, Transform> BuildBones(IEnumerable<BoneSpec> bones, Transform defaultParent, Dictionary<string, Transform> known)
    {
        var dict = known ?? new Dictionary<string, Transform>();
        var pending = bones.ToList();
        int guard = 0;
        while (pending.Count > 0 && guard++ < 10000)
        {
            var next = new List<BoneSpec>();
            foreach (var b in pending)
            {
                Transform parent;
                if (string.IsNullOrEmpty(b.parent)) parent = defaultParent;
                else if (!dict.TryGetValue(b.parent, out parent)) { next.Add(b); continue; }
                dict[b.name] = MakeBone(b, parent);
            }
            if (next.Count == pending.Count) throw new Exception("unresolved bone parents: " + string.Join(",", next.Select(x => x.name + "<-" + x.parent).ToArray()));
            pending = next;
        }
        return dict;
    }

    static SkinnedMeshRenderer AddSkinned(Spec spec, ItemSpec it, MeshRef mr, Transform parent, Dictionary<string, Transform> bones,
                                          Transform rootBone, Dictionary<string, Material> mats)
    {
        var md = JsonUtility.FromJson<MeshData>(File.ReadAllText(mr.file));
        int n = md.vertices.Length / 3;
        var v = new Vector3[n]; var nr = new Vector3[n]; var uv = new Vector2[n]; var bw = new BoneWeight[n];
        bool hasN = md.normals != null && md.normals.Length == md.vertices.Length;
        for (int i = 0; i < n; i++)
        {
            v[i] = new Vector3(md.vertices[3 * i], md.vertices[3 * i + 1], md.vertices[3 * i + 2]);
            if (hasN) nr[i] = new Vector3(md.normals[3 * i], md.normals[3 * i + 1], md.normals[3 * i + 2]);
            uv[i] = new Vector2(md.uv[2 * i], md.uv[2 * i + 1]);
            bw[i] = new BoneWeight
            {
                boneIndex0 = md.bwIdx[4 * i], boneIndex1 = md.bwIdx[4 * i + 1], boneIndex2 = md.bwIdx[4 * i + 2], boneIndex3 = md.bwIdx[4 * i + 3],
                weight0 = md.bwVal[4 * i], weight1 = md.bwVal[4 * i + 1], weight2 = md.bwVal[4 * i + 2], weight3 = md.bwVal[4 * i + 3],
            };
        }
        var mesh = new Mesh { name = mr.name };
        if (n > 65000) throw new Exception(mr.name + ": more than 65000 vertices (Unity 5.6 16-bit index)");
        mesh.vertices = v; mesh.uv = uv;
        if (hasN) mesh.normals = nr;
        int subs = md.submeshStarts.Length;
        mesh.subMeshCount = subs;
        for (int s = 0; s < subs; s++)
        {
            int a = md.submeshStarts[s], b = s + 1 < subs ? md.submeshStarts[s + 1] : md.triangles.Length;
            var tri = new int[b - a]; Array.Copy(md.triangles, a, tri, 0, b - a);
            mesh.SetTriangles(tri, s);
        }
        if (!hasN || mr.recalcNormals != 0) mesh.RecalculateNormals();
        mesh.RecalculateTangents();
        mesh.boneWeights = bw;

        var go = new GameObject(mr.name);
        go.transform.SetParent(parent, false);
        var smr = go.AddComponent<SkinnedMeshRenderer>();
        var bt = new Transform[md.bones.Length];
        var bp = new Matrix4x4[md.bones.Length];
        for (int i = 0; i < bt.Length; i++)
        {
            if (!bones.TryGetValue(md.bones[i], out bt[i])) throw new Exception(mr.name + ": bone not in prefab: " + md.bones[i]);
            bp[i] = bt[i].worldToLocalMatrix * go.transform.localToWorldMatrix;
        }
        mesh.bindposes = bp;
        mesh.RecalculateBounds();
        var meshPath = spec.workDir + "/Mesh/" + it.prefab + "__" + mr.name + ".asset";
        Directory.CreateDirectory(spec.workDir + "/Mesh");
        AssetDatabase.DeleteAsset(meshPath);
        AssetDatabase.CreateAsset(mesh, meshPath);
        smr.sharedMesh = mesh;
        smr.bones = bt;
        smr.rootBone = rootBone;
        smr.localBounds = new Bounds(Vector3.zero, Vector3.one * 4f);
        // updateWhenOffscreen stays at its default (false): setting it on an inactive prefab crashes Unity 5.6
        // (SkinnedMeshRendererManager::HandleUpdateWhenOffscreenChange, IsValidHandle assert) on fresh imports.
        var ms = new Material[mr.materials.Length];
        for (int i = 0; i < ms.Length; i++)
        {
            if (!mats.TryGetValue(mr.materials[i], out ms[i])) throw new Exception("material missing " + mr.materials[i]);
        }
        smr.sharedMaterials = ms;
        return smr;
    }

    static void AddDynamicBones(GameObject root, ItemSpec it, Dictionary<string, Transform> bones)
    {
        if (it.dynamicBones == null) return;
        foreach (var d in it.dynamicBones)
        {
            Transform r;
            if (!bones.TryGetValue(d.root, out r)) throw new Exception("dynamic bone root missing " + d.root);
            var db = root.AddComponent<DynamicBone>();
            db.m_Root = r;
            db.m_UpdateRate = 60f;
            db.m_Damping = d.damping; db.m_Elasticity = d.elasticity; db.m_Stiffness = d.stiffness; db.m_Inert = d.inert;
            db.m_Radius = d.radius;
            db.m_Gravity = new Vector3(d.gx, d.gy, d.gz);
            db.m_Colliders = new List<DynamicBoneCollider>();
            db.m_Exclusions = new List<Transform>();
            if (d.exclusions != null)
                foreach (var e in d.exclusions) { Transform t; if (bones.TryGetValue(e, out t)) db.m_Exclusions.Add(t); }
            db.m_notRolls = new List<Transform>();
        }
    }

    static string Save(Spec spec, ItemSpec it, GameObject root)
    {
        foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 10;  // KK "Chara" layer
        var path = spec.workDir + "/" + it.prefab + ".prefab";
        var prefab = PrefabUtility.CreatePrefab(path, root);
        prefab.SetActive(true);
        UnityEngine.Object.DestroyImmediate(root);
        EditorUtility.SetDirty(prefab);
        return path;
    }

    // ---------- clothes ----------
    static string Clothes(Spec spec, ItemSpec it, Dictionary<string, Material> mats)
    {
        var root = new GameObject(it.prefab); root.SetActive(false);
        var bones = BuildBones(spec.skeleton, root.transform, null);           // cf_j_root (parent "") under root
        if (it.bones != null) BuildBones(it.bones, root.transform, bones);
        var oroot = new GameObject("cf_o_root"); oroot.transform.SetParent(root.transform, false);
        var rends = new List<Renderer>();
        foreach (var mr in it.meshes) rends.Add(AddSkinned(spec, it, mr, oroot.transform, bones, bones["cf_j_root"], mats));
        var cc = root.AddComponent<ChaClothesComponent>();
        cc.rendNormal01 = new Renderer[0]; cc.rendNormal02 = new Renderer[0];       // empty: KK must not push _MainTex
        cc.rendAlpha01 = new Renderer[0]; cc.rendAlpha02 = new Renderer[0];
        cc.useColorN01 = cc.useColorN02 = cc.useColorN03 = false;
        cc.useColorA01 = cc.useColorA02 = cc.useColorA03 = false;
        cc.objOpt01 = new GameObject[0]; cc.objOpt02 = new GameObject[0];
        if (it.implants != null && it.implants.Length > 0)
        {
            var type = AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType("ModBoneImplantor.BoneImplantProcess")).FirstOrDefault(t => t != null);
            if (type == null) throw new Exception("ModBoneImplantor.BoneImplantProcess not found");
            foreach (var im in it.implants)
            {
                var c = root.AddComponent(type);
                type.GetField("trfSrc").SetValue(c, bones[im.src]);
                type.GetField("trfDst").SetValue(c, bones[im.dst]);
            }
        }
        AddDynamicBones(root, it, bones);
        return Save(spec, it, root);
    }

    // ---------- accessory ----------
    static string Accessory(Spec spec, ItemSpec it, Dictionary<string, Material> mats)
    {
        var root = new GameObject(it.prefab); root.SetActive(false);
        var move = new GameObject("N_move"); move.transform.SetParent(root.transform, false);
        var bones = BuildBones(it.bones, move.transform, null);
        var rends = new List<Renderer>();
        Transform rb = it.bones.Length > 0 ? bones[it.bones[0].name] : move.transform;
        foreach (var mr in it.meshes) rends.Add(AddSkinned(spec, it, mr, move.transform, bones, rb, mats));
        var acc = root.AddComponent<ChaAccessoryComponent>();
        acc.rendNormal = rends.ToArray();
        acc.useColor01 = acc.useColor02 = acc.useColor03 = false;
        acc.rendAlpha = new Renderer[0]; acc.rendHair = new Renderer[0];
        AddDynamicBones(root, it, bones);
        return Save(spec, it, root);
    }

    // ---------- materials (same as KKLilBuild) ----------
    static Texture2D[] SamplerTextures(string work)
    {
        var res = new Texture2D[2];
        string[] names = { "lilKK_repeat", "lilKK_clamp" };
        Directory.CreateDirectory(work);
        for (int i = 0; i < 2; i++)
        {
            var path = work + "/" + names[i] + ".png";
            if (!File.Exists(path))
            {
                var t = new Texture2D(4, 4, TextureFormat.RGBA32, false);
                var px = new Color32[16]; for (int k = 0; k < 16; k++) px[k] = new Color32(255, 255, 255, 255);
                t.SetPixels32(px); File.WriteAllBytes(path, t.EncodeToPNG());
                AssetDatabase.ImportAsset(path);
            }
            var imp = (TextureImporter)AssetImporter.GetAtPath(path);
            imp.wrapMode = i == 0 ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
            imp.filterMode = i == 0 ? FilterMode.Trilinear : FilterMode.Bilinear;
            imp.mipmapEnabled = false; imp.textureCompression = TextureImporterCompression.Uncompressed;
            imp.SaveAndReimport();
            res[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
        return res;
    }

    static void ImportTexture(TexSpec t)
    {
        var imp = (TextureImporter)AssetImporter.GetAtPath(t.path);
        if (imp == null) { AssetDatabase.ImportAsset(t.path); imp = (TextureImporter)AssetImporter.GetAtPath(t.path); }
        imp.textureType = t.textureType == 1 ? TextureImporterType.NormalMap : TextureImporterType.Default;
        imp.textureShape = t.textureShape == 2 ? TextureImporterShape.TextureCube : TextureImporterShape.Texture2D;
        imp.sRGBTexture = t.sRGB != 0 && t.textureType != 1;
        imp.wrapMode = t.wrapU == 1 ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
        imp.filterMode = (FilterMode)t.filterMode;
        imp.mipmapEnabled = t.mipmaps != 0;
        imp.alphaIsTransparency = t.alphaIsTransparency != 0;
        imp.maxTextureSize = t.maxTextureSize;
        imp.textureCompression = TextureImporterCompression.CompressedHQ;
        imp.SaveAndReimport();
    }

    static Material CreateMaterial(string work, MatSpec m, Texture2D[] samplers)
    {
        Directory.CreateDirectory(work + "/Mat");
        var path = work + "/Mat/" + m.name.Replace(" ", "_") + ".mat";
        var shader = AssetDatabase.LoadAssetAtPath<Shader>(m.shader);
        if (shader == null) throw new Exception("shader not found: " + m.shader);
        var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (mat == null) { mat = new Material(shader); AssetDatabase.CreateAsset(mat, path); }
        ApplyMaterial(mat, m, samplers);
        return mat;
    }

    static void ApplyMaterial(Material mat, MatSpec m, Texture2D[] samplers)
    {
        mat.shader = AssetDatabase.LoadAssetAtPath<Shader>(m.shader);
        mat.shaderKeywords = m.keywords ?? new string[0];
        foreach (var f in m.floats) mat.SetFloat(f.name, f.value);
        foreach (var c in m.colors) mat.SetColor(c.name, new Color(c.r, c.g, c.b, c.a));
        foreach (var t in m.textures)
        {
            var tex = AssetDatabase.LoadAssetAtPath<Texture>(t.path);
            if (tex == null) { Debug.LogError("KKCHAR texture missing " + t.path); continue; }
            mat.SetTexture(t.name, tex);
            mat.SetTextureScale(t.name, new Vector2(t.sx, t.sy));
            mat.SetTextureOffset(t.name, new Vector2(t.ox, t.oy));
        }
        mat.SetTexture("_lilKKRepeatTex", samplers[0]);
        mat.SetTexture("_lilKKClampTex", samplers[1]);
        mat.SetFloat("_lilKKSamplerTouch", 0f);
        mat.renderQueue = m.renderQueue;
        EditorUtility.SetDirty(mat);
    }
}
