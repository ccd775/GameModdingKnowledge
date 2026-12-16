# 构建流水线

以 Rover v1.8 为准写出每一步；数值是 `case-derived`（女漂泊者校服 PMX），换模型时按当前资源重新量。Blender 一律 5.0.1 后台模式，路径给绝对路径。
本作独有的脚本（PMX 准备、图集、裙子 / 臀部 / 头发蒙皮、法线、物理骨架、贴图、构建）不在本库；拟合、表情、导出脚本的奥德赛副本在
[奥德赛便携包](../../portable-kits/assassins-creed-odyssey/README.md)，区别是本作 KP 骨的局部 −Z 沿链（奥德赛 +X）、导出配置是 `rover_naoe`。

```text
PMX ──prep_rover_pmx.py──► 源 blend、链根表、图集布局、PMX 物理表
源贴图 ──build_rover_atlas.py──► Face / Hair / Costume / Body 四张 2048 图集
奈绪江骨架 GLB + 源 blend ──fit_karin.py──► fit（+ fit.json：每根 KP 骨的父骨、长度、方向）
  ──face_rig.py --lid-gain 1.5──► 表情
  ──skirt_follow.py --ramp 0.5 --back 0.25──► skirt_hem.py ──► butt_blend.py --k 0.6 ──► skirt_butt_match.py
  ──（v1.1–v1.3：sash_follow.py，v1.4 撤掉）──► drop_islands.py --bones Braid（v1.2 起）──► hair_tips.py ──► face_normals.py（v1.7 起）
  ──export_karin_lods.py --profile rover_naoe --keep-full Face──► LOD 比例 1 / 0.5 / 0.25 的 GLB
  ──AcsHarness import-glb──► 宿主 LOD2 / 3 / 4 的 .Mesh ──mesh-binds──► binds.json
binds.json + fit.json + 参数表 ──make_phys_skel.py──► 物理骨架 XML（100 个约束）
图集 ──build_textures.py --profile rover_naoe --normal flat --template acr --mask1 median --mip-alpha plain──► 供体数据文件 + 顶层 mip RawAsset
配置 JSON ──build_mod.py──► DataPC_boot_patch_03.forge ──forge_check.py / compare_builds.py──► make_package.py ──► 发行包
```

## 0. 准备（一次）

- 编译 AcsHarness；`acsh_forge.py gfl-dump` 把 `Shadows.gfl` 解成 TSV（名字表）；`acsh_locate.py` 按需建 forge 索引，缓存放在会话临时目录（`ACSH_CACHE` 可改），丢了就重建。
- `acsh_crawl.py <输出> --depth N --follow BuildTable,LODSelector,… <根>` 从 `01_Visual_Player_Naoe` 抓奈绪江的可视图（提取、解包、导出 XML、`graph.json`），
  `acsh_tree.py` 打印树（[技术合同](TECHNICAL_CONTRACTS.md) §4）。
- patch 元数据（§2）、拟合骨架 GLB（`export-glb` 身体网格 + 骨架）、prefetch 表、改过的表 XML、Nirmala 克隆都来自 Karin 系列，Rover 直接沿用：
  它的第一份配置 = Karin_Original 奈绪江的配置换掉网格、物理骨架和贴图目录。

## 1. PMX 准备（`prep_rover_pmx.py`）

- 源：MMD 模型 70k 顶点、34 个材质、815 根骨、554 个刚体 / 879 个关节（65 条链、约 520 根动态骨）、126 个顶点形态。要用带 mmd_tools 扩展的 Blender，
  所以**不加 `--factory-startup`**。
- 骨：MMD 名改成 `fit_karin.adapt()` 认得的人形名（下半身 → Hips、上半身 → Spine、上半身2 → Chest、首 / 頭、肩 / 腕 / ひじ / 手首、腿用 D 骨 足D / ひざD / 足首D / 足先EX、手指、
  目 → LeftEye / RightEye）；上半身3 留作 Spine 的未映射子骨，拟合时按高度分给 Spine / Spine1。mmd_tools 的辅助骨（`_dummy_` / `_shadow_`）、IK 骨、根控制骨、
  零权重的结构骨删掉；挂在 IK 大腿上的腿包移到变形大腿上；骨尾指向下一个关节（拟合沿骨 Y 拉伸、KP 链方向取头 → 尾）。
- 防护（出错就停）：腿包的左右从它的 IK 父骨取；人形目标名只留给映射到的骨；每个材质的贴图文件必须和它的图集槽对上；改名分两阶段，避免撞名。
  mmd_tools 把两节裙骨的名字变成「.L」/「.R」（日文名里的左 / 右），按父骨归回原链族。
- **物理链压进 255 骨**：每个链族隔 k 节保留（裙 3、侧飘带 3、长辫 4、小辫 2 / 4 / 2、发带 / 领结 2、其它头发 1 或 2），删掉的节的权重按位置线性分给上下保留的骨；
  20 条裙链并成 10 条（奇数链 50/50 分给两边）；胸下 1–6 cm 的「衣摆」短链并进父骨。链根 = 链的静态锚骨（有的话），否则第一根动态骨。结果：815 → 263 根骨，
  37 个链根、153 根链骨。
- 表情：あ → `kuchi_A`，ウィンク２ / ｳｨﾝｸ２右 → `blink_L` / `blink_R`（按动的顶点在哪一侧定左右），其它形态丢掉。
- 材质：alpha 为 0 的隐藏件、表情叠层（脸红、表情符号）、UV 绕回的眼睛闪光丢掉；头发 / 刘海 / 虹膜的高光副本在 UV 相同时烘进底图。
  对象分成 Face（刚性、带形态键）、Hair、Body。

## 2. 图集（`build_rover_atlas.py`）

四张 2048 图集：Costume = 上衣贴图、Body = 下装贴图、Hair = 头发（上半）+ 刘海（下半）、Face = 脸（顶部 2048×1536）+ 眼睛 + 星形贴花（512 的槽）。
每个槽按 UV 窗口重采样（处理绕回），准备一步按反变换改 UV。分辨率：上衣、下装原样，脸纵向约 76 %，头发约 50 %，眼睛约 26 %，星形约 24 %。
**脸部图集是唯一带 alpha 的**（星形贴花和槽位底色），这正是 v1.8 那个 mip alpha 问题只落在脸上的原因（[技术合同](TECHNICAL_CONTRACTS.md) §9）。

## 3. 拟合（`fit_karin.py`）

- 策略（Karin 系列 v2，用户确认比例后定下）：关节位置由奈绪江的动画决定（改骨架静止姿势无效），所以网格拟合到她的关节上；全局比例 = 源模型躯干关节对奈绪江的最小二乘；
  躯干和头刚性（保持源形状，支点偏几厘米）；四肢关节对到奈绪江的关节；所有骨 `inherit_scale = NONE`。细节见 奥德赛构建流水线（`games/assassins-creed-odyssey/BUILD_PIPELINE.md`） §1.1（同一策略的副本）。
- Rover：`--scale auto --phys <链根表> --ground -0.012 --foot-scale 1.0 --foot-squash 0.8`。最小二乘比例 1.2225；大腿 / 小腿压到源的 0.90 / 0.91
  （奈绪江的腿比动漫比例短，腿看起来比原设计短约 10 %）；手臂约 1.0；肩关节每侧比源宽 2.5 cm，没有收窄（与 Karin_Original 的奈绪江拟合相同）。
- 脚：`--ground -0.012`（原版奈绪江的鞋底在绑定姿势里到 −0.014）；`--foot-squash` 只压脚踝以下的高度，鞋长鞋宽保持源模型的（等比缩小的鞋被用户嫌小）；
  抬升量沿小腿渐变到膝盖为 0，膝盖支点不动。
- 其它选项（Karin 系列）：`--shoulder-narrow 0.05`（弥助的肩关节离中线 18.7 cm，把上臂肩端和锁骨梢向身体收 5 cm，肩宽 48.7 → 40.5 cm；
  手臂侧平举时肩顶偏低）；`--fix-bones`（源骨架里长度为 0 的链沿蒙皮顶点的质心重建）；`--leg-girth`（后来撤掉：腿粗主要是弥助实体缩放 1.1 造成的）。
- 拟合后先渲染正 / 侧 / 背视图和源模型对比。从 SSH 会话渲染要用 Cycles CPU：Workbench / EEVEE 没有 OpenGL 上下文会访问冲突崩溃。

## 4. 表情（`face_rig.py`）

`face_rig.py <fit.blend> -- <源 blend> <out.blend> --lid-gain 1.5 --report <json>`：下颌 6°（解释 `kuchi_A` 的 53 %）、上眼睑绑定偏移、眼球 k 0.5
（[技术合同](TECHNICAL_CONTRACTS.md) §11）。拟合网格保持源模型的顶点顺序、头部是源的相似变换副本，所以能直接读形态键的位移。
`--lid-gain` 是为 Rover 加的（默认 1.0，旧模型不变）。渲染核对：增益 1.3 / 1.45 / 1.5 的半闭、全闭，1.5 闭满。

## 5. 裙子、臀部、头发的蒙皮链

Physics v5 没有身体碰撞，所以「裙子不穿进身体」只能靠蒙皮：裙子在身体会推到它的地方跟身体用同样的骨动。顺序有依赖，按下面跑。
每一步的效果都用 §11 的姿势集量「多少顶点进了身体、最深多少、边最多拉长几倍」，数值是 `offline-accepted`。

1. **`skirt_follow.py`**（Karin_Original v1.2 起）：每个物理裙顶点加上同侧大腿骨的权重 w = max · g · b · a：a = 横向离大腿的高斯（`--sigma`，默认 0.18）、
   b = 髋关节前方 1、后方 `--back`、g = 髋关节以下深度的平滑阶跃（`--ramp` × 裙摆深度处到满）；按面板最低的链骨取值，不按顶点（褶层会撕开）。
   Rover：`--ramp 0.5`（大腿根前方 3–6 cm 那一圈原来几乎不跟，跨步时 205 → 85 个顶点在大腿里，4.0 → 2.9 cm；边拉长 1.34 → 1.71；`--ramp 0.35` 拉到 2.1，否掉）；
   `--back 0.25`（0.35 时后中线从两条大腿各拿约 25 %，深蹲两腿一起抬时后裙摆被带着向前折进臀部，实机截图见案例 v1.1）。
2. **`skirt_hem.py`**（v1.1）：裙顶点上的大腿权重全部移到新的裙摆骨 `KP_SkirtHem_<链>_<L|R>`（父骨 = 同侧大腿，在该链髋高处那节链骨的坐标系里），
   这样裙摆随大腿抬起、又有自己的物理摆动（之前前摆 90 % 蒙在大腿上，几乎没有物理，实机看起来像钉在身前）。`--min 0.15` 以下的留在大腿上（14 根裙摆骨）。
   被否定：按顶点离大腿表面距离加权（相邻褶层权重差很大，跨步时边拉长 5.6 倍，穿模也没少）。
3. **`butt_blend.py --k 0.6`**（v1.1）：PMX 把臀部下半 90–100 % 蒙在大腿上，后腿向后伸时整个下臀跟着大腿顶出裙子（伸展 10–40° 时 195–413 个裙顶点、最深 8.6 cm）。
   髋关节后方、其下 3–13 cm（0 / 18 cm 处淡出）的身体顶点把 60 % 的大腿权重移给 Hips（555 个顶点）。伸展姿势降到 102–286 个、最深 4.1 cm，跑 / 走 0；
   k 0.8 几乎没再改善。加大裙子自身的跟随（`--back 0.6 / 0.85`）、把下段裙链挂到 Hips（边拉长 18 倍）都没用。原版奈绪江的臀部辅助骨也主要跟骨盆
   （50/50 混合一个骨盆固定的辅助骨和一个瞄准髋前 20 cm 姿势驱动点的 LookAt 辅助骨），支持这个方向。
4. **`skirt_butt_match.py`**（v1.3）：后裙片跟每条大腿 0.1–0.25（还从另一条大腿拿 0.05–0.09），下面的臀部跟自己的大腿 0.3–0.5，间隙只有 1–2.5 cm：
   伸展、膝外展、骨盆扭转都让臀部比布走得远（跑停时短裤从后褶里露出来）。做法：髋关节后方、贴近身体（3 cm 内满、6 cm 处淡出）的后裙顶点取它最近身体点的左右大腿份额；
   份额和目标在 3D 里按 3 cm 平均（`--blur`：褶层相距 1–1.5 cm 但隔着很多条边，不平均的话蹲下时内层褶面从外层透出来），再做 6 轮边平滑，改过的顶点修剪到 4 个影响。
   导出的 LOD0 上：跑停类姿势 119–174 → 4–54 个顶点，h20_ext40 272 → 118（4.4 → 2.2 cm），蹲姿 4–12 → 0；变差的只有 run_r 12 → 34（2.2 → 3.7 cm，后腿背面的最低裙边）；
   骨盆扭转 25° 的 396 → 280（右臀越过中线到左片后面，蒙皮解决不了）。被否定：近 / 远 5 / 8 cm、平滑 0–2 轮（边拉长到 8–57 倍）、在链骨线上取样（`--panel`，照样穿）。
5. **`sash_follow.py`**（v1.1–v1.3，**v1.4 撤掉**）：贴在裙面 1.5–4 cm 内的飘带顶点抄裙面的权重，裙摆以上的飘带链节 `off`，裙摆以下第一节改挂最低的裙链骨。
   站着不再沉进裙子，但用户觉得上段骑在褶上、下段挂在裙摆上的动作不协调，v1.4 恢复 v1.0 的完全自由物理并接受穿模。
6. **`drop_islands.py --bones Braid`**（v1.2，委托方要求去掉后脑所有辫子）：删掉对匹配骨的平均权重 ≥ 0.75 的整个网格岛（头发 15 个、身体 15 个：长辫、三条小辫、
   后颈短桩、辫上的发绳和飘带），并删掉清空了的顶点组，导出时这些骨被裁掉（241 → 231 根），物理骨架也跳过它们。后脑头皮那块（448 个顶点，平均 0.51）必须留：
   阈值降到 0.5 时它也被删，后颈露出浅色的内层头发。环头的编发、后蝴蝶结保留。
7. **`hair_tips.py`**（v1.1）：PMX 把整个后脑 / 后颈发团蒙在头骨上，只有分开的发束有链，后面的头发完全不动。借邻近发束的骨会撕开表面（各束摆向不同，边拉长 p99.9 1.2 → 2.4）；
   只给头骨上的顶点加摆又在辫根 / 束根处撕开 17–19 mm。做法：三根新的单骨摆 `KP_HairBack_135/180/225`（父骨 Head，支点在颅中心后 6 cm，梢到该方向的发梢，8.7–12.6 cm），
   每个头发顶点把**刚性**权重的 0.55 × 平滑阶跃（离颅中心 11.5 → 16.5 cm）× 淡出（19 → 25 cm）分给方位最近的两根摆；模拟权重不动，修剪到 4 个影响。
   离线：原来不动的发梢平均动 0.5–1.1 cm，进脖子 / 脸的头发不变。v1.2 删辫后要重跑一次（摆的梢不再平均进后颈短桩）。
8. **`face_normals.py`**（v1.7，保留）：脸部皮肤（UV v > 0.25 = 脸部贴图区；眼睛、星形槽不动）的角点法线换成焊接位置上的角度加权平滑法线，二面角 > 60° 处分扇区。
   PMX 的脸带《鸣潮》的卡通法线：正脸逐三角形和几何法线差 p50 28.5° / p90 68°，面积加权的平均法线比几何的低约 20°（几何 5° 向下、存的 26° 向下；身体皮肤 p50 1.5°）。
   它**不是网点的原因**（v1.7 实机照样有网点）；在游戏里有没有改善亮度没有单独看出来（v1.8 同时带着它）。`--smooth N`（Taubin 预平滑）会塌掉褶边，不用。
   要在导出的 GLB 上量法线，不只在 blend 里量。

## 6. 导出与导入

- `export_karin_lods.py <out> --profile rover_naoe --keep-full Face`：材质改名为供体 Material ID（十进制）、合并、三角化、白色顶点色、每顶点 ≤ 4 个归一化权重、
  骨架裁到有顶点组的骨和祖先（保持 < 256 根，8 位索引）；`--keep-full` 让脸不参加低 LOD 的减面、并拷回自定义法线（减面会毁掉它们：Karin 系列弥助的 0.25 LOD
  曾因此鼻子 / 嘴有脏阴影，只拷脸，双面发片上最近角点会拿到背面的法线）。导出时骨架用 `REST`（表情的眼睑骨在 blend 里摆在游戏的静止位置）。
- 网格骨数：v1.0 224 → 加 16 根裙摆骨 240（v1.1 最终是 14 根，238）→ 加三根头发摆 241 → 删辫 231。LOD0：56 380 个 GLB 顶点、75 980 个三角形，16 位索引；v1.7 的法线分扇区让脸部图元 3 952 → 4 991 个顶点。
- `AcsHarness import-glb karin_lod0|2|3.glb 0 body_lod2|3|4.Mesh 00000210DA31C37B|C3B0|C3E5`，再 `mesh-binds body_lod2.Mesh binds.json`。
- 核对：`glb_wrap.py` 把导出的 LOD 导回 Blender（只留前 4 个权重，和游戏拿到的一样），用 §11 的姿势集重量一遍，数字要和 blend 上的一致。

## 7. 物理骨架（`make_phys_skel.py`）

- `make_phys_skel.py <out.Skeleton.xml> --binds binds.json --fit <fit.json> --params <参数表>`（[技术合同](TECHNICAL_CONTRACTS.md) §10）。
  `--reparent "KP_a,KP_b=骨"` 把链挂到别的骨上（长辫 Braid9 挂 Spine1、小辫挂 Spine2；v1.2 删辫后要从 `--reparent` 里拿掉，否则报找不到骨）；
  `--attach` 让一条链跟另一条走；`--as` / `--body` 给弥助用（取被替换骨架的对象 ID 和 SkeletonKey，从身体骨架拉进四肢上的父链）。
- Rover v1.4 起的参数表（`case-derived`，100 个约束，逐条见 [案例](cases/ROVER_NAOE.md) §4）：裙链隔节、`local: both`、阻尼 0.88、按链方位的**只向外**单侧限位
  （向外 0.3、向内 0.02、侧向小且对称）；裙摆骨同样的限位、质心 0.1、模拟根；侧飘带回到 v1.0 的规则（限位 ±0.2、阻尼 0.84、隔节、世界重力、对称）；
  发束 `local: both`、限位 0.15–0.25、阻尼 0.9；后蝴蝶结根和胸前飘带根 `off`；耳坠、臂饰、胸、头发摆是模拟根。
- `phys_summary.py` 列出每个约束（父骨、限位、阻尼、重力），改参数表后逐条核对。重新生成的骨架只有随机的约束实例 UUID 不同；只改参数时比对的是那几个字节
  （例：v1.1 的长辫只改了 +240 阻尼和 +252…+264 限位）。

## 8. 贴图（`build_textures.py`）

`build_textures.py <out> --profile rover_naoe --normal flat --template acr --mask1 median --mip-alpha plain`：漫反射 BC3 sRGB 2048、完整 mip；平法线；
供体材质改写成 `ACR_Generic`；Mask1 换成中位数常量；不用 `-keepcoverage`。看输出里每张漫反射的 `min alpha of mip-0-opaque texels, mips 0-5`，
全不透明的部位必须是 [255] × 6（[技术合同](TECHNICAL_CONTRACTS.md) §9）。新开关的默认值都保持旧行为（`--mask1 vanilla`、`--mip-alpha coverage`），旧构建能逐字节重现。

## 9. forge（`build_mod.py`）

- `build_mod.py <构建目录> --config <角色.json> [--config <角色2.json>]`。配置字段：`lodselectors`（`unstream`、`descs: all_to_first`）、`meshes`（网格 ID → `.Mesh`）、
  `tables`（表 ID → XML）、`skeletons`、`objects`（其它类）、`tex`（贴图构建目录）、`prefetch`（TSV）、`clones`（[技术合同](TECHNICAL_CONTRACTS.md) §12）。
  被替换的对象保留原版 ID；对象按持有它的数据文件（链里最新的那份）分组，每个数据文件解包一次、改完重新打包；所有配置的 prefetch 编辑写进继承来的 patch_02 元数据。
- v1.8 的配置 = v1.7 换成新的贴图目录：宿主 `000001FFF391AB89` 和面罩 `0000021F83DA3745` 去流式；四个网格（三级 LOD + 空面罩）；
  `02_Head_Naoe`、`06_Eyebrows`、`04_Hair_Naoe`、`03_Outfit_Naoe`、`Head_Naoe`、`01_Body_Naoe`、12 张 `SubmeshBitMask`；物理骨架；prefetch；两组 Nirmala 克隆。
  forge 32 440 320 字节、77 个条目。

## 10. 发行包（`make_package.py`）

`make_package.py <forge> <包名> <README 模板>` → 包目录（forge、`install` / `uninstall` 的 `.ps1` + `.bat`、README、`SHA256SUMS.txt`）和 zip；
安装脚本取自第一个 Karin 包，代入 forge 的哈希。结构、安装器行为和交付前核对见 [验证与发布](VALIDATION_AND_RELEASE.md) §4。

## 11. 离线检查工具

- **姿势集穿模量化**（`analyze_pose.py <fit.blend> -- <poses.json> <out.json> [--reparent …] [--render <贴图> <前缀> <视角> --mark]`）：姿势 = 每根骨绕世界轴的转角序列；
  `lx` / `ly` 项把 KP 骨绕自己的 X / Y 转到限位，模拟物理摆到极限。实体 = 三个顶点都没有 KP 权重、主要蒙在骨盆 / 腿 / 下脊柱上的面（皮肤、短裤、袜子）；
  裙 / 飘带 / 领结 / 辫子的顶点到最近实体面的带符号距离 < −3 mm 算「在里面」；另算裙边拉长。`--mark` 把在里面的面涂红。用过的姿势集：走、左右跑、后踢、蹲、蹲走；
  深蹲（膝外展 30°、大腿屈 110–130°、骨盆前倾 20–25°）；后腿伸展；跑停（一腿屈 60° 膝外展 + 后腿后伸 25–40°、弓步、骨盆扭转 25°、伸展外旋）；长辫在限位上的包络。
- `body_pose.py`（摆姿势存 blend）+ `render_tex.py`（带贴图的 Cycles CPU 渲染，奈绪江坐标系的视角）：蹲、肘、膝、髋的撕裂检查。
- `hair_swing.py`：所有头发骨摆到限位（局部 / 世界一致轴、头后仰），量发梢位移、进脖子 / 脸的顶点和边拉长。
- `phys_summary.py`、`compare_builds.py`（两次构建按数据文件逐对象比）、`forge_check.py`（forge 的每个条目 = 某个输入文件，多重集相等；`--fix-tail`）、
  `verify_twins.py`（克隆与孪生行）。

## 12. 可重复性

- 同一 GLB 重新导入得到逐字节相同的网格和绑定；v1.7 前先用 v9 的 GLB 复现了 v9 的三个 `.Mesh`。
- 改共用脚本时新开关默认保持旧行为（`--lid-gain 1.0`、`--mask1 vanilla`、`--mip-alpha coverage`），重建上一版并用 `compare_builds.py` 证明只差预期的对象。
- 每版的变化面（`compare_builds.py`）：v1.3 只有三个宿主网格；v1.4 三个网格 + 物理骨架；v1.5 四个 Mask1 贴图和 7 个顶层 mip RawAsset；v1.6 加面罩数据文件；
  v1.7 只有三个宿主网格；v1.8 只有脸的 DiffuseMap 和 2 个顶层 mip RawAsset。
