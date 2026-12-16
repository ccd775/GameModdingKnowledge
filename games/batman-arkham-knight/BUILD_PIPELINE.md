# 构建流水线

PicodraTech v1.2.5 / WatchCat v1.1.4 的做法。脚本名是独立工程里的相对路径（`scripts/`、`scripts/bl/`、`release/<版本>/`），本轮没有迁进便携包。
`<work>` 指工程外的持久工作目录。所有数值是 `case-derived`，换模型要重新量。

## 1. 总览

```text
源 FBX（+ unitypackage 的材质参数 / 烘焙网格）
  └ bl/pt_prep.py | bl/wc_prep.py          拆件、改骨名、烘非表情形态键、裁掉 Unity 网格没有的几何、导出 UV 清单
  └ wc_atlas.py <uvdump> <贴图> <out> split   两张 4096 游戏图集：head_d（脸 / 皮肤 / 头发）、torso_d（服装）
  └ bak_liltoon.py textures <档> <out>       lilToon 的 MASK / AUX / LAYER 贴图 + params.json
  └ bak_liltoon.py shaders <out>             改写后的 base pass 像素着色器（head / body 各两个变体）
  └ run_phys.sh pt|wc <src.blend> <src.json> <rt>
        fit.py retarget（对蝙蝠侠 70 年代网格）→ hybrid_skel_<m>.py → retarget_skel.py → fit.py retarget（对重定向后的混合骨架）
        → weights_<m>.py（含表情求解）→ export.py
  └ bak_rt_chain.py <jobs> <格> <fbx 目录> <work> <FaceFX tag> <lilToon 目录> --hyb <rt>/skel/hyb.json
        导入 → 补丁链 → lilToon → 双马尾 → 10 节链 → 偏移骨 → 贴图组 → skel_check
  └ mirror_check.py <成品包>                 （每个成品包单独跑）
  └ release/<版本>/mkrel.py                  以上一个发布 zip 为底换包、写 README / SHA256SUMS
```

## 2. 源模型准备

- `pt_prep.py`：核心人形骨改成 VRM 名（`Hips`、`LeftUpperLeg` 等，`fit.py` 按这些名字找），补不变形的 `<骨>_end`；按散件的主骨把网格分成
  **头网格**（`Body` = 脸，238 个形态键保留；`hair`；`hairacc` = 发饰、发绳、耳机、耳机线、光环、耳罩）和**身体网格**（`body_2` 皮肤、`clothA`、`coat`、
  `shoes`、`legacc`、`tail`）；烘掉非表情形态键；`Karin_Alpha`（腮红、高光等半透明叠加层）丢掉——游戏没有可用的半透明角色材质。
- `wc_prep.py` 是 WatchCat 版；`trim` 档按 unitypackage 的烘焙网格裁掉多出的几何（§8）。`dumpuv` 输出每个面的材质和 UV，给图集用。
- 头 / 身体的划分跟着游戏走：头网格（`MainMesh`）挂完整骨架，脸、头发、双马尾、狐耳都放在头里；身体网格按名字取头的骨骼变换（[技术合同](TECHNICAL_CONTRACTS.md) §4、§8）。

## 3. 图集

- 皮肤类部件用蝙蝠侠头的 SKIN_DECOWL MIC，服装用 70 年代躯干 MIC；每个 MIC 只有一张漫反射（`Head_D`、`Torso_D`），所以源模型的多页贴图要拼成图集。
- v1.0：`pt_atlas.py` 把 4 张 4096 源图各缩到 2048 拼进一张 4096，透明处 push-pull 填色；同一张图给 `Head_D` 和 `Torso_D`。
- WatchCat v1.0：`wc_atlas.py ... single`，6 页源图 → 一张 4096；每页切成 UV 连通块（1024 px 网格，膨胀 2 px），skyline 打包、不旋转、二分找最大的统一缩放；
  脸部页权重 1.5（缩放 0.556，其余 0.371）。
- v1.2 / v1.1 起 `split`：按游戏里的材质分成 `head_d`（脸、皮肤、头发）和 `torso_d`（全部服装和配件），各 4096。一页源图可能同时有两类（WatchCat 新版的
  第 01 页 = 脸 + 连体衣），所以按「虚拟页 = 页 + 10 × 是否服装」切块。拆分后清晰度约提高 1.4–2 倍，再加上贴图组修正（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §6）。
- 颜色先往透明处扩散（push-pull）再打包，打包后的空隙再扩散一次。lilToon 遮罩页用同一套块变换合成（`wc_atlas.py compose`），**逐通道**重采样
  （[着色器与 lilToon](SHADERS_AND_LILTOON.md) §5 的 PIL 预乘陷阱）。

## 4. 拟合、混合骨架与重定向（`run_phys.sh`）

1. `fit.py <源> <蝙蝠侠 70 年代头 / 身体 FBX> ... retarget`：Karin 绕地面原点统一缩放 `S_LEG`（蝙蝠侠腿长 / 她的腿长，两个模型都约 1.785），再整体抬高
   `LIFT`；报告里写 `karin_bones_fit`（她的关节在游戏坐标里的位置）。旧档 `harley` / `batman` / `batman2` / `hybrid` 是逐骨仿射拟合（v0.x），已不用。
2. `hybrid_skel_pt.py` / `hybrid_skel_wc.py`：在哈莉的骨集合上，共有骨取蝙蝠侠 70 年代的静止帧，哈莉独有骨刚性跟随，物理链整条刚性挪到 Karin 的
   双马尾、侧发、刘海、狐耳、外套下摆、狐尾、蝴蝶结、小腿飘带上；`chains.py` 把空出的裙链两两接成 10 节、逐节摆到发束 / 尾巴的关节上；写 `hyb.json`
   （`phys_chains`、`breasts`、`skirt_chains`）。
3. `retarget_skel.py`：蝙蝠侠骨移到 Karin 的关节并转静止帧（[技术合同](TECHNICAL_CONTRACTS.md) §7）；哈莉参考网格跟着重烘，作为躯干权重的传递源。
4. 再跑一次 `fit.py retarget`，以重定向后的骨架为目标。
5. `weights_pt.py` / `weights_wc.py`，然后 `export.py` 出 `karin_head.fbx` / `karin_body.fbx`。

## 5. 权重（`weights_pt.py` / `weights_wc.py`）

- 按源骨名的规则映射到混合骨架，没有规则的骨取最近祖先的规则（腰带、腿环跟骨盆 / 大腿，耳机、光环跟头）。
- 物理链：双马尾 → 10 节链（耳机线从第 3 节开始混进双马尾）；侧发 → 哈莉 `Fringe` 03–05；刘海 → `Fringe` 01 / 02；狐耳 → 哈莉胸部 jiggle rig；
  外套下摆 → 贴合的裙链，和下面的身体混合（下摆处裙链最多 60 %，`SKIRT_PHYS_MAX`）；狐尾 → 10 节链；狐尾上的蝴蝶结 → 狐尾链，系它的绳
  `Back_Ribbon_4..12` 按序号从躯干渐变到狐尾链（v1.2.2）；外套蝴蝶结的短垂带仍用哈莉的背后 flap；右小腿飘带 → 右靴带。
- 带链权重的外套顶点在静止姿势下推出身体 / 衣服至少 1.2 cm。
- **遮盖删面**（`hide_covered`，v0.5.4 袜子修法的推广）：面中心和每个顶点沿法线 4 cm 内都碰到衣服 / 鞋的皮肤面删掉；离开口 2 cm 内的留着并往里推
  （开口处 0，1 cm 内渐变到 6 mm）；**脖子区**（Spine3 − 5 cm 以上、|x| < 14 cm）永远不删——v1.2.1 删了领口下的皮肤，从下往上看领口里透空。
- 每顶点最多 4 根骨（自己裁，导入日志 `over=0`）。
- 表情：脸部顶点按形态键解 FcFX 权重（[表情](FACE.md) §4）；不蒙眼睑 / 眼球 / 舌头骨；眼部附近被别的脸部几何挡住的表情零件（白眼、爱心、星星、眼泪等）删掉。

## 6. 出包（`bak_rt_chain.py`）

参数：`<jobs 目录>`（`bk<格>a.json` / `bk<格>b.json` 模板）、`<格>`（`T` / `TN` / `W` / `WN`）、`<fbx 目录>`、`<work>`、`<FaceFX tag>`（6 字符）、
`<lilToon 目录>`，可选 `--hyb <hyb.json>`、`--from import|patch|lt`（从中间步骤重跑）。顺序固定：

1. （`--hyb`）复制底包，对**头网格**按 `chains.reparent_map` 改父骨（双马尾根挂到头下，每条下半链挂到上半链下），对**身体网格**只做新父骨存在且索引在前的对
   （[技术合同](TECHNICAL_CONTRACTS.md) §8）。底包不存在时回落到混合骨架底包，FBX 换成 `<fbx 目录>` 里的。
2. `upkcli import` a（网格写进底包，`updateSkeleton`）和 b（改名、贴图）。
3. 补丁链：`patch_texparam` → `patch_spine3_body`（`RETARGET=1`）→ `patch_ear_rig` → `patch_head_depth_bias` → `patch_vdisp_zero` → `patch_facefx_rename`。
4. lilToon：`bak_liltoon.build_package`（贴图进空闲导出、MIC 改指、私有着色器表）→ `patch_twintail` →（`--hyb`）`patch_chains`。
5. 偏移骨：按蝙蝠侠 70 年代头网格算偏移，写 `insert_bones.json`，`upkcli insert-bones` → `<work>/final/Playable_Batman_Karin<格>_SF.upk`。
6. `patch_lodgroup`，然后 `skel_check`（不一致则构建失败），最后打印成品包的大小和 SHA-256 前缀。

之后对每个成品包跑 `mirror_check.py`（两项都 0）。物理只改数值时：`patch_chains.py <成品包> <hyb.json> --tune`。

## 7. 离线核对（`offline-accepted`）

- `bl/posetest4.py`：滑翔（腿分开后摆）、跑步、举手、swing（甩动链骨）几个姿势，看穿模和撕裂；从**成品包往返导出**的网格做，不只看 Blender 里的源场景。
- 改了链或绑定：在 Blender 里转链骨 / flap 骨做拉伸测试，统计边的最大拉伸比（v1.2.2 蝴蝶结：9.7× → 2.8×，> 3× 的边 119 → 0）。
- `bl/pt_facesim.py`：用蝙蝠侠原版 FaceFX 姿势驱动往返导出的头，看口型、眉毛，确认眨眼前后逐像素相同。
- RFlaps：`rflaps.py` 读出两个包的约束和粒子，逐项对比，变了的应该只有这一轮要改的数值。
- 包：`skel_check`、`mirror_check`、`lodgroup ok`；和上一版逐字节比，差异应只落在预期的导出里（v1.2.3 只差 3 个字节）。

## 8. 模型更新时的核对

- **骨名会变**：WatchCat 新 FBX 的前片 `Jacket_Front1–3` 改成 `Jacket_Dense1–4`，按名字筛外套的规则静默漏掉，外套链掉到 5 条；PicodraTech 新 FBX 改成
  WatchCat 风格的骨名，用 `scripts/bl/pt_bone_map.json`（旧 → 新 249 条）在 `hybrid_skel_pt` / `weights_pt` 里做别名，规则仍按旧名写。
  更新后先对比新旧骨名清单，再信任任何按名字的筛选。
- **几何可能多出来**：WatchCat 2026-12-14 版 FBX 的连体衣比 unitypackage 里的烘焙网格 `RETARGETED__BodySuit`（7020 三角）多 340 个顶点 / 699 面，全在右鞋里
  （z 1.7–8.1 cm），游戏里脚尖穿出右鞋。`wc_prep.py` 的 `trim` 档删掉含「在参考点集里没有孪生点」顶点的面（参考 `scripts/bl/ref/wc_BodySuit_unity.npz`
  = Unity 顶点 × (−1)，Unity → Blender 三轴取反、无平移，孪生误差 < 1e-5 m），并断言剩 7020 三角。袜子的防穿形态键在两边都是空的，与此无关。
  用 UnityPy 读 unitypackage 的烘焙网格，和 FBX 逐网格比顶点 / 三角数。
- **鞋底在原点下面**：两个 VRM 模型的鞋底低于模型原点（WatchCat −2.6 cm、PicodraTech −2.2 cm；Unity 人形用 feet-bottom height 补偿，所以在 Unity 里看不出来），
  统一缩放后在游戏里陷进地面 4.6 / 3.9 cm（蝙蝠侠自己的鞋底在 −0.4 cm）。`fit.py` 的 `retarget` 在缩放后整体抬高 `LIFT = −最低顶点 z × S_LEG`
  （WatchCat 0.04644 m、PicodraTech 0.03850 m）。换模型时先看最低顶点相对原点。
- **同步盘里的冲突副本**：一次更新时新 FBX 先以冲突副本的名字出现，之后才替换主文件名。确认构建用的是哪一份（哈希），记进状态。
- lilToon 参数和贴图跟着 unitypackage 更新：WatchCat 新版是 7 页图集，PicodraTech 新版换了 Pulse 材质，都要重跑 `bak_liltoon.py textures`。

## 9. 可重建性

- 发布脚本 `mkrel.py` / `mkrel_wc.py` 以上一个发布 zip 为底（包括当前版本自己），只换皮肤包、改 README、重写 `SHA256SUMS.txt`。
- 删中间产物之前先证明能从剩下的东西逐字节重建：2026-12-15 / 12-16 两次清理前，都在剩余文件上重跑 `run_phys.sh`（`hyb.json` / `wH.json` / `fitB.json`
  与原来完全一致）和 `bak_rt_chain.py`，成品包与发布版逐字节相同。
- 任务 JSON 不引用会话临时目录；蝙蝠侠原版贴图、腰带网格、原版 FaceFX 数据都放在持久的 `<work>/base`、`<work>/<模型>/src` 里。
