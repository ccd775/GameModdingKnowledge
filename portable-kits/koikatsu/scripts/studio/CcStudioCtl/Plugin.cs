// CcStudioCtl: drive CharaStudio from request files, no desktop input.
// Requests: <game>\UserData\ccstudio\req\<id>.txt (one command per line; write as .tmp, then rename).
// Responses: <game>\UserData\ccstudio\res\<id>.txt (one result line per command, then "done").
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using BepInEx;
using Studio;
using UnityEngine;

namespace CcStudioCtl
{
    [BepInPlugin("ccd775.ccstudioctl", "CcStudioCtl", "0.1.0")]
    [BepInProcess("CharaStudio")]
    public class Plugin : BaseUnityPlugin
    {
        string root, reqDir, resDir, runDir;
        bool busy;
        float nextPoll;
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;

        void Awake()
        {
            root = Path.Combine(Paths.GameRootPath, "UserData\\ccstudio");
            reqDir = Path.Combine(root, "req"); resDir = Path.Combine(root, "res"); runDir = Path.Combine(root, "run");
            foreach (var d in new[] { reqDir, resDir, runDir }) Directory.CreateDirectory(d);
            File.WriteAllText(Path.Combine(root, "alive.txt"), DateTime.Now.ToString("s"));
            Logger.LogInfo("CcStudioCtl ready: " + root);
        }

        void Update()
        {
            if (busy || Time.realtimeSinceStartup < nextPoll) return;
            nextPoll = Time.realtimeSinceStartup + 0.25f;
            string[] files;
            try { files = Directory.GetFiles(reqDir, "*.txt"); } catch { return; }
            if (files.Length == 0) return;
            Array.Sort(files, StringComparer.Ordinal);
            var f = files[0];
            var id = Path.GetFileNameWithoutExtension(f);
            var run = Path.Combine(runDir, id + ".txt");
            try { if (File.Exists(run)) File.Delete(run); File.Move(f, run); } catch { return; }
            StartCoroutine(RunFile(id, run));
        }

        IEnumerator RunFile(string id, string path)
        {
            busy = true;
            var res = Path.Combine(resDir, id + ".txt");
            var tmp = res + ".part";
            var lines = File.ReadAllLines(path);
            using (var w = new StreamWriter(tmp, false, new UTF8Encoding(false)))
            {
                foreach (var raw in lines)
                {
                    var line = raw.Trim();
                    if (line.Length == 0 || line.StartsWith("#")) continue;
                    var ctx = new Ctx { line = line };
                    IEnumerator it = null;
                    try { it = Exec(ctx); }
                    catch (Exception e) { ctx.Err(e); }
                    while (it != null)
                    {
                        object cur;
                        try { if (!it.MoveNext()) break; cur = it.Current; }
                        catch (Exception e) { ctx.Err(e); break; }
                        yield return cur;
                    }
                    w.WriteLine((ctx.ok ? "ok   " : "ERR  ") + line + (ctx.msg.Length > 0 ? "  => " + ctx.msg : ""));
                    w.Flush();
                    if (!ctx.ok && ctx.line.StartsWith("!")) break;
                }
                w.WriteLine("done");
            }
            if (File.Exists(res)) File.Delete(res);
            File.Move(tmp, res);
            busy = false;
        }

        class Ctx
        {
            public string line; public bool ok = true; public string msg = "";
            public void Err(Exception e) { ok = false; msg = e.GetType().Name + ": " + e.Message; }
            public void Say(string s) { msg = msg.Length == 0 ? s : msg + " | " + s; }
        }

        static float F(string s) => float.Parse(s, IC);
        static int I(string s) => int.Parse(s, IC);
        static Vector3 V(string[] a, int i) => new Vector3(F(a[i]), F(a[i + 1]), F(a[i + 2]));
        static string S(float v) => v.ToString("0.###", IC);
        static string S(Vector3 v) => S(v.x) + " " + S(v.y) + " " + S(v.z);

        static Studio.Studio St => Singleton<Studio.Studio>.Instance;

        static List<OCIChar> Chars()
        {
            return St.dicObjectCtrl.OrderBy(kv => kv.Key).Select(kv => kv.Value).OfType<OCIChar>().ToList();
        }
        static OCIChar C(string s) => Chars()[I(s)];

        IEnumerator Exec(Ctx ctx)
        {
            var a = ctx.line.TrimStart('!').Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            var cmd = a[0].ToLowerInvariant();
            switch (cmd)
            {
                case "status":
                {
                    ctx.Say("studio=" + Singleton<Studio.Studio>.IsInstance() + " map=" + St.sceneInfo.map + " chars=" + Chars().Count);
                    foreach (var cam in Camera.allCameras.OrderBy(c => c.depth))
                        ctx.Say($"cam {cam.name} depth={S(cam.depth)} mask={cam.cullingMask:X} clear={cam.clearFlags} main={(cam == Camera.main)}");
                    int i = 0;
                    foreach (var c in Chars()) ctx.Say($"char {i++} {c.charInfo.fileParam.fullname} pos={S(c.oiCharInfo.changeAmount.pos)}");
                    yield break;
                }
                case "listmaps":
                {
                    var sb = new StringBuilder();
                    foreach (var kv in Singleton<Info>.Instance.dicMapLoadInfo.OrderBy(k => k.Key)) sb.AppendLine(kv.Key + "\t" + kv.Value.name);
                    File.WriteAllText(Path.Combine(root, "maps.tsv"), sb.ToString(), Encoding.UTF8);
                    ctx.Say("maps.tsv " + Singleton<Info>.Instance.dicMapLoadInfo.Count);
                    yield break;
                }
                case "listanims":
                {
                    var info = Singleton<Info>.Instance;
                    var sb = new StringBuilder();
                    foreach (var g in info.dicAnimeLoadInfo.OrderBy(k => k.Key))
                    {
                        Info.GroupInfo gi; info.dicAGroupCategory.TryGetValue(g.Key, out gi);
                        foreach (var c in g.Value.OrderBy(k => k.Key))
                        {
                            string cn = null; if (gi != null) gi.dicCategory.TryGetValue(c.Key, out cn);
                            foreach (var n in c.Value.OrderBy(k => k.Key))
                                sb.AppendLine($"{g.Key}\t{c.Key}\t{n.Key}\t{gi?.name}\t{cn}\t{n.Value.name}");
                        }
                    }
                    File.WriteAllText(Path.Combine(root, "anims.tsv"), sb.ToString(), Encoding.UTF8);
                    ctx.Say("anims.tsv");
                    yield break;
                }
                case "init": St.InitScene(false); yield return null; yield return null; yield break;
                case "map":
                {
                    St.AddMap(I(a[1]), false, true, true);
                    yield return null;
                    float t0 = Time.realtimeSinceStartup;
                    while (Singleton<Map>.Instance.isLoading && Time.realtimeSinceStartup - t0 < 120) yield return null;
                    for (int k = 0; k < 10; k++) yield return null;
                    ctx.Say("map=" + St.sceneInfo.map);
                    yield break;
                }
                case "add":
                {
                    var p = a.Length > 2 ? string.Join(" ", a, 1, a.Length - 1) : a[1];
                    if (!Path.IsPathRooted(p)) p = Path.Combine(Path.Combine(Paths.GameRootPath, "UserData\\chara\\female"), p);
                    if (!File.Exists(p)) throw new FileNotFoundException(p);
                    var before = Chars().Count;
                    var oci = AddObjectFemale.Add(p);
                    for (int k = 0; k < 5; k++) yield return null;
                    ctx.Say("char " + Chars().IndexOf(oci) + " " + oci.charInfo.fileParam.fullname + " (had " + before + ")");
                    yield break;
                }
                case "del": St.treeNodeCtrl.DeleteNode(C(a[1]).treeNodeObject); yield return null; yield break;
                case "pos": C(a[1]).oiCharInfo.changeAmount.pos = V(a, 2); yield break;
                case "rot": C(a[1]).oiCharInfo.changeAmount.rot = V(a, 2); yield break;
                case "scale": { var s = F(a[2]); C(a[1]).oiCharInfo.changeAmount.scale = new Vector3(s, s, s); yield break; }
                case "anim":
                {
                    var c = C(a[1]);
                    c.LoadAnime(I(a[2]), I(a[3]), I(a[4]), a.Length > 5 ? F(a[5]) : 0f);
                    yield return null;
                    var ai = c.oiCharInfo.animeInfo;
                    ctx.Say($"anime {ai.group} {ai.category} {ai.no}");
                    yield break;
                }
                case "speed": C(a[1]).animeSpeed = F(a[2]); yield break;
                case "pattern": C(a[1]).animePattern = F(a[2]); yield break;
                case "optparam": { var c = C(a[1]); c.animeOptionParam1 = F(a[2]); c.animeOptionParam2 = F(a[3]); yield break; }
                case "look": { var c = C(a[1]); c.ChangeLookEyesPtn(I(a[2]), true); c.ChangeLookNeckPtn(I(a[3])); yield break; }
                case "face":
                {
                    var ch = C(a[1]).charInfo;
                    ch.ChangeEyebrowPtn(I(a[2]), true); ch.ChangeEyesPtn(I(a[3]), true); ch.ChangeMouthPtn(I(a[4]), true);
                    yield break;
                }
                case "eyesopen": C(a[1]).ChangeEyesOpen(F(a[2])); yield break;
                case "mouthopen": C(a[1]).ChangeMouthOpen(F(a[2])); yield break;
                case "blink": C(a[1]).charInfo.ChangeEyesBlinkFlag(a[2] == "1"); yield break;
                case "hoho": C(a[1]).SetHohoAkaRate(F(a[2])); yield break;
                case "hand": C(a[1]).ChangeHandAnime(I(a[2]), I(a[3])); yield break;
                case "coord": C(a[1]).SetCoordinateInfo((ChaFileDefine.CoordinateType)I(a[2]), true); yield return null; yield break;
                case "clothes": C(a[1]).SetClothesState(I(a[2]), (byte)I(a[3])); yield break;
                case "cam":
                {
                    var cd = St.cameraCtrl.Export();
                    cd.Set(V(a, 1), V(a, 4), new Vector3(0, 0, -F(a[7])), a.Length > 8 ? F(a[8]) : cd.parse);
                    St.cameraCtrl.Import(cd);
                    yield return null;
                    yield break;
                }
                case "camget":
                {
                    var cd = St.cameraCtrl.Export();
                    ctx.Say($"cam {S(cd.pos)} {S(cd.rotate)} {S(-cd.distance.z)} {S(cd.parse)}");
                    yield break;
                }
                case "light":
                {
                    // light <intensity> <rotX> <rotY> [r g b] : the camera-following character light
                    var li = St.sceneInfo.charaLight;
                    li.intensity = F(a[1]); li.rot[0] = F(a[2]); li.rot[1] = F(a[3]);
                    if (a.Length > 6) li.color = new Color(F(a[4]), F(a[5]), F(a[6]));
                    St.cameraLightCtrl.Reflect();
                    yield break;
                }
                case "hideguide":
                {
                    St.treeNodeCtrl.SelectSingle(null, true);
                    St.workInfo.visibleAxis = false;
                    Singleton<GuideObjectManager>.Instance.SetVisibleTranslation();
                    yield break;
                }
                case "wait":
                {
                    float t0 = Time.realtimeSinceStartup, d = F(a[1]);
                    while (Time.realtimeSinceStartup - t0 < d) yield return null;
                    yield break;
                }
                case "shot":
                {
                    // shot <path> <w> <h> [ss]
                    yield return new WaitForEndOfFrame();
                    var p = Abs(a[1]);
                    Shot(p, I(a[2]), I(a[3]), a.Length > 4 ? I(a[4]) : 2);
                    ctx.Say(p);
                    yield break;
                }
                case "rec":
                {
                    // rec <dir> <frames> <fps> <w> <h> <ss> <cam0: tx ty tz rx ry rz d fov> [<cam1: 8 values>]
                    var dir = Abs(a[1]); Directory.CreateDirectory(dir);
                    int n = I(a[2]), fps = I(a[3]), w = I(a[4]), h = I(a[5]), ss = I(a[6]);
                    var c0 = Cam8(a, 7); var c1 = a.Length >= 23 ? Cam8(a, 15) : c0;
                    var prev = Time.captureFramerate;
                    Time.captureFramerate = fps;
                    try
                    {
                        for (int k = 0; k < n; k++)
                        {
                            float t = n > 1 ? (float)k / (n - 1) : 0f;
                            t = t * t * (3f - 2f * t);
                            var cd = St.cameraCtrl.Export();
                            var q = new float[8];
                            for (int j = 0; j < 8; j++) q[j] = Mathf.Lerp(c0[j], c1[j], t);
                            cd.Set(new Vector3(q[0], q[1], q[2]), new Vector3(q[3], q[4], q[5]), new Vector3(0, 0, -q[6]), q[7]);
                            St.cameraCtrl.Import(cd);
                            yield return new WaitForEndOfFrame();
                            Shot(Path.Combine(dir, k.ToString("00000") + ".jpg"), w, h, ss);
                        }
                    }
                    finally { Time.captureFramerate = prev; }
                    ctx.Say(dir + " " + n);
                    yield break;
                }
                case "fx": St.systemButtonCtrl.UpdateInfo(); St.cameraLightCtrl.Reflect(); yield break;
                case "rget": { MemberInfo m; var o = Resolve(Root(a[1]), a[2], out m); ctx.Say(Show(Get(o, m))); yield break; }
                case "rset":
                {
                    MemberInfo m; var o = Resolve(Root(a[1]), a[2], out m);
                    var t = MemberType(m);
                    Set(o, m, Parse(t, a, 3));
                    ctx.Say(Show(Get(o, m)));
                    yield break;
                }
                case "rcall":
                {
                    // rcall <root> <path.Method> [args...]  (overload picked by argument count; args parsed per parameter type)
                    var path = a[2]; var dot = path.LastIndexOf('.');
                    object o = Root(a[1]);
                    if (dot > 0) { MemberInfo pm; var po = Resolve(o, path.Substring(0, dot), out pm); o = Get(po, pm); }
                    var name = dot > 0 ? path.Substring(dot + 1) : path;
                    var args = a.Skip(3).ToArray();
                    var mi = o.GetType().GetMethods(BF).FirstOrDefault(x => x.Name == name && ParamSlots(x) == args.Length)
                             ?? throw new MissingMethodException(o.GetType().Name + "." + name + "/" + args.Length);
                    var vals = new List<object>(); int k = 0;
                    foreach (var p in mi.GetParameters()) { vals.Add(Parse(p.ParameterType, args, k)); k += Slots(p.ParameterType); }
                    var r = mi.Invoke(o, vals.ToArray());
                    if (r is IEnumerator en) { while (en.MoveNext()) yield return en.Current; }
                    ctx.Say(Show(r));
                    yield break;
                }
                case "rdump":
                {
                    object v = Root(a[1]);
                    if (a.Length > 2) { MemberInfo m; var o = Resolve(v, a[2], out m); v = Get(o, m); }
                    foreach (var f in v.GetType().GetFields(BF)) ctx.Say(f.Name + "=" + Show(f.GetValue(v)));
                    yield break;
                }
                case "savescene": St.SaveScene(); yield return null; ctx.Say("saved"); yield break;
                case "loadscene": St.LoadScene(Abs(a[1])); for (int k = 0; k < 30; k++) yield return null; yield break;
                default: throw new Exception("unknown command " + cmd);
            }
        }

        const BindingFlags BF = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;

        static object Root(string r)
        {
            switch (r)
            {
                case "studio": return St;
                case "scene": return St.sceneInfo;
                case "sysbtn": return St.systemButtonCtrl;
                case "cam": return St.cameraCtrl;
                case "maincam": return Camera.main;
                case "map": return Singleton<Map>.Instance;
                case "info": return Singleton<Info>.Instance;
                case "time": return typeof(Time);
                case "render": return typeof(RenderSettings);
                case "quality": return typeof(QualitySettings);
            }
            if (r.StartsWith("cha")) return Chars()[I(r.Substring(3))].charInfo;
            if (r.StartsWith("oci")) return Chars()[I(r.Substring(3))];
            if (r.StartsWith("go:")) return GameObject.Find(r.Substring(3));
            throw new Exception("unknown root " + r);
        }

        // walk "a.b.c[2].d" and return the owner of the last member
        static object Resolve(object root, string path, out MemberInfo last)
        {
            object cur = root; last = null;
            var parts = path.Split('.');
            for (int i = 0; i < parts.Length; i++)
            {
                var name = parts[i]; int idx = -1;
                var br = name.IndexOf('[');
                if (br > 0) { idx = I(name.Substring(br + 1, name.Length - br - 2)); name = name.Substring(0, br); }
                var type = cur as Type ?? cur.GetType();
                var inst = cur is Type ? null : cur;
                MemberInfo m = (MemberInfo)type.GetField(name, BF) ?? type.GetProperty(name, BF);
                if (m == null && cur is GameObject go && i == 0) { var comp = go.GetComponent(name); if (comp != null) { cur = comp; continue; } }
                if (m == null && cur is Component cc && i == 0) { var comp = cc.GetComponent(name); if (comp != null) { cur = comp; continue; } }
                if (m == null) throw new MissingMemberException(type.Name + "." + name);
                if (i == parts.Length - 1 && idx < 0) { last = m; return inst ?? (object)type; }
                cur = Get(inst ?? (object)type, m);
                if (idx >= 0) cur = ((IList)cur)[idx];
                if (cur == null) throw new NullReferenceException(name);
            }
            throw new Exception("indexed last element not supported");
        }

        static object Get(object o, MemberInfo m)
        {
            var inst = o is Type ? null : o;
            return m is FieldInfo f ? f.GetValue(inst) : ((PropertyInfo)m).GetValue(inst, null);
        }
        static void Set(object o, MemberInfo m, object v)
        {
            var inst = o is Type ? null : o;
            if (m is FieldInfo f) f.SetValue(inst, v); else ((PropertyInfo)m).SetValue(inst, v, null);
        }
        static Type MemberType(MemberInfo m) => m is FieldInfo f ? f.FieldType : ((PropertyInfo)m).PropertyType;
        static int Slots(Type t) => t == typeof(Vector3) ? 3 : t == typeof(Color) ? 4 : t == typeof(Vector2) ? 2 : 1;
        static int ParamSlots(MethodInfo mi) => mi.GetParameters().Sum(p => Slots(p.ParameterType));
        static object Parse(Type t, string[] a, int i)
        {
            if (t == typeof(bool)) return a[i] == "1" || a[i].ToLowerInvariant() == "true";
            if (t == typeof(int)) return I(a[i]);
            if (t == typeof(byte)) return (byte)I(a[i]);
            if (t == typeof(float)) return F(a[i]);
            if (t == typeof(string)) return a[i];
            if (t == typeof(Vector3)) return V(a, i);
            if (t == typeof(Vector2)) return new Vector2(F(a[i]), F(a[i + 1]));
            if (t == typeof(Color)) return new Color(F(a[i]), F(a[i + 1]), F(a[i + 2]), a.Length > i + 3 ? F(a[i + 3]) : 1f);
            if (t.IsEnum) return Enum.Parse(t, a[i]);
            throw new Exception("cannot parse " + t.Name);
        }
        static string Show(object v)
        {
            if (v == null) return "null";
            if (v is float fl) return S(fl);
            if (v is Vector3 v3) return S(v3);
            if (v is Color c) return S(c.r) + " " + S(c.g) + " " + S(c.b) + " " + S(c.a);
            if (v is Array arr) return "[" + string.Join(",", arr.Cast<object>().Select(Show).ToArray()) + "]";
            return v.ToString();
        }

        static float[] Cam8(string[] a, int i) => Enumerable.Range(0, 8).Select(j => F(a[i + j])).ToArray();
        static string Abs(string p) => Path.IsPathRooted(p) ? p : Path.Combine(Path.Combine(Paths.GameRootPath, "UserData\\ccstudio"), p);

        // Render every scene camera (not UI) into a supersampled RT and save as PNG/JPG.
        static void Shot(string path, int w, int h, int ss)
        {
            ss = Mathf.Clamp(ss, 1, 4);
            var big = RenderTexture.GetTemporary(w * ss, h * ss, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default);
            var cams = Camera.allCameras.Where(c => c.enabled && c.targetTexture == null && (c == Camera.main || (c.cullingMask & ~(1 << 5)) != 0 && c.depth >= Camera.main.depth && !c.orthographic))
                                        .OrderBy(c => c.depth).ToList();
            foreach (var c in cams) { var old = c.targetTexture; c.targetTexture = big; c.Render(); c.targetTexture = old; }
            var small = big;
            if (ss > 1)
            {
                small = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default);
                var mid = big;
                // halve repeatedly so every step is an exact 2x2 average
                int cw = w * ss, chh = h * ss;
                while (cw / 2 >= w && cw > w)
                {
                    cw /= 2; chh /= 2;
                    var nx = (cw == w) ? small : RenderTexture.GetTemporary(cw, chh, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default);
                    Graphics.Blit(mid, nx);
                    if (mid != big) RenderTexture.ReleaseTemporary(mid);
                    mid = nx;
                }
                if (mid != small) { Graphics.Blit(mid, small); if (mid != big) RenderTexture.ReleaseTemporary(mid); }
            }
            var prev = RenderTexture.active;
            RenderTexture.active = small;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            tex.Apply(false);
            RenderTexture.active = prev;
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllBytes(path, path.EndsWith(".jpg", StringComparison.OrdinalIgnoreCase) ? tex.EncodeToJPG(95) : tex.EncodeToPNG());
            UnityEngine.Object.Destroy(tex);
            if (small != big) RenderTexture.ReleaseTemporary(small);
            RenderTexture.ReleaseTemporary(big);
        }
    }
}
