// Batch builder for lilToon items in Koikatsu (Unity 5.6.2f1, KMT project).
// Run: Unity.exe -batchmode -quit -projectPath <KMT_work> -executeMethod KKLilBuild.Build -kkspec <Assets/.../spec.json>
// The spec is written by Mods/kk/scripts/kk_liltoon_spec.py (+ an item script such as liltest_machineear.py).
// Copy of record: Mods/kk/scripts/unity/KKLilBuild.cs
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

public static class KKLilBuild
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
    [Serializable] public class ItemSpec { public string prefab, mesh, thumb; public string[] materials; }
    [Serializable] public class Spec
    {
        public string workDir, outDir, buildTarget, bundle, thumbBundle;
        public MatSpec[] materials; public TexSpec[] textures; public ItemSpec[] items;
    }
    [Serializable] class MeshData { public float[] vertices, uv; public int[] triangles; }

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
            prefabs.Add(CreateAccessoryPrefab(spec.workDir, it, mats));
            if (thumbs.Contains(it.thumb)) continue;
            ImportTexture(new TexSpec { path = it.thumb, mipmaps = 0, maxTextureSize = 256 });
            thumbs.Add(it.thumb);
        }
        // KMT's ChaAccessoryComponent stub rewrites _Color* in edit mode: re-apply every value last.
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
        Debug.Log("KKLIL bundle build " + (manifest != null ? "ok" : "FAILED") + " -> " + spec.outDir);
    }

    static Texture2D[] SamplerTextures(string work)
    {
        var res = new Texture2D[2];
        string[] names = { "lilKK_repeat", "lilKK_clamp" };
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
        var path = work + "/Mat/" + m.name + ".mat";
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
            if (tex == null) { Debug.LogError("KKLIL texture missing " + t.path); continue; }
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

    static string CreateAccessoryPrefab(string work, ItemSpec it, Dictionary<string, Material> mats)
    {
        var md = JsonUtility.FromJson<MeshData>(File.ReadAllText(it.mesh));
        int n = md.vertices.Length / 3;
        var v = new Vector3[n]; var uv = new Vector2[n];
        for (int i = 0; i < n; i++)
        {
            v[i] = new Vector3(md.vertices[3 * i], md.vertices[3 * i + 1], md.vertices[3 * i + 2]);
            uv[i] = new Vector2(md.uv[2 * i], md.uv[2 * i + 1]);
        }
        var mesh = new Mesh { name = it.prefab + "_mesh", vertices = v, uv = uv, triangles = md.triangles };
        mesh.RecalculateNormals(); mesh.RecalculateTangents(); mesh.RecalculateBounds();
        var meshPath = work + "/" + it.prefab + "_mesh.asset";
        AssetDatabase.DeleteAsset(meshPath);
        AssetDatabase.CreateAsset(mesh, meshPath);

        // Built inactive so the KMT stub's ExecuteInEditMode Awake never runs (it would swap preview shaders).
        var root = new GameObject(it.prefab); root.SetActive(false);
        var move = new GameObject("N_move"); move.transform.SetParent(root.transform, false);
        var obj = new GameObject("o_" + it.prefab); obj.transform.SetParent(move.transform, false);
        obj.AddComponent<MeshFilter>().sharedMesh = mesh;
        var rend = obj.AddComponent<MeshRenderer>();
        var ms = new Material[it.materials.Length];
        for (int i = 0; i < ms.Length; i++) ms[i] = mats[it.materials[i]];
        rend.sharedMaterials = ms;
        var acc = root.AddComponent<ChaAccessoryComponent>();
        acc.rendNormal = new Renderer[] { rend };
        acc.useColor01 = acc.useColor02 = acc.useColor03 = false;
        acc.rendAlpha = new Renderer[0]; acc.rendHair = new Renderer[0];
        // KK layer 10 ("Chara"): the Maker/scene character lights cull every other layer, so a layer-0 lilToon
        // accessory gets only the dark ambient (seen 2026-12-18). Every object in the sample mods is on 10.
        foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 10;

        var path = work + "/" + it.prefab + ".prefab";
        var prefab = PrefabUtility.CreatePrefab(path, root);
        prefab.SetActive(true);
        UnityEngine.Object.DestroyImmediate(root);
        EditorUtility.SetDirty(prefab);
        return path;
    }
}
