# 构建流水线（恋活 / Koikatsu）

脚本在便携包 `portable-kits/koikatsu/scripts/`（`kkfit/` 是整角色构建器）。一个角色一份 JSON 配置（例子 `kkfit/chars/watchcat.json`），一条命令出 zipmod：

```
python kkfit/build_char.py kkfit/chars/<名>.json            # 几何、权重、UV、网格 JSON、Unity spec、清单 CSV、manifest、card_items.json
python kkfit/build_char.py kkfit/chars/<名>.json --unity    # 再跑 Unity 5.6（KKCharBuild）和三项离线检查
python kkfit/build_char.py kkfit/chars/<名>.json --unity --pack   # 再打 zipmod
python card_edit.py items <底卡.png> <输出卡.png> <outDir>/card_items.json
```

源模型只读；每个阶段的输入输出都在持久目录（部件导出、unitypackage 导出、lilToon 材质 dump、T 姿态抓取），构建输出每次重新生成。

## 1. 输入

| 输入 | 来源 | 脚本 |
| --- | --- | --- |
| 部件 FBX / 网格 | Optimized `.blend`（按部件导出，带权重和形态键基形） | `bl_export_parts.py`、`bl_fbx_meshes.py`、`bl_inventory.py`（Blender 4.3） |
| 源网格（原始 UV0） | VRChat unitypackage 里的 FBX / 网格资产 | `upk_meshes.py`、`upk_fbx_extract.py` |
| 渲染器表（mesh guid + fileID → 材质列表） | unitypackage 里的 prefab | `upk_renderers.py` |
| lilToon 材质（参数、贴图、贴图导入设置） | unitypackage 里的 `.mat` / `.meta` | `upk_liltoon_dump.py` → `mats.json` |
| KK 的 T 姿态抓取 | 桥接插件在 Maker 里抓：身体网格 + 权重、每个变换的矩阵、各渲染器烘焙出的 OBJ | `kkfit/kkcap.py` 读取 |

`upk_liltoon_dump.py` 的两个坑：`.mat` 可能是 CRLF 换行；一个包里可能有两个同名材质（例如两个角色各有一个 `Hair.mat`），按名字建表会后读盖先读。
现在原名留给 prefab 实际引用的那个（按 guid），另一个改名 `<名>__<guid 前 6 位>`。Blender 和 Unity 的材质名也可能不一样（`belt_2` ↔ `belt 2`），
配置里用 `matAlias` 对上。

已知问题（2026-12-23 迁入便携包时发现，未修）：`upk_liltoon_dump.py` 漏读 `m_Floats` / `m_Ints` / `m_Colors` 每一节的第一项（lilToon 材质里是 `_AAStrength` 和 `_AudioLinkDefaultValue`），这两项在 Unity 里保持着色器默认值。三张卡都是这样构建的；修法见便携包 README。

## 2. 重定向到 KK 的 T 姿态

`kkfit/retarget.py`：每个人形段（Hips、Spine、Chest、Neck、肩、上臂、前臂、手、手指、腿）用两端关节建一个仿射映射（原点 + 轴），沿轴按 KK / 源模型
长度拉伸，截面按两具身体实测的两个方向缩放（源模型 `Body_base` 和 KK `o_body_a` 的顶点分给最近的段）。头用相似变换对齐抓取到的 KK 脸
（带缩放的 ICP）。顶点按自己的源权重对这些映射做线性混合；非人形骨跟最近的人形祖先。

- **坐标**：Blender → Unity 是 u = (−bx, bz, −by)，这是镜像，导出三角形要反绕（`flip`）。不反的话 lilToon 的描边壳（Cull Front）会盖住整件衣服：
  外套变蓝、紧身衣变紫、头发变暗红。KK 原生网格（抓取的 OBJ）法线本来就朝外。
- **抓取的双重缩放**：桥接插件导出 OBJ 用的是 `BakeMesh`。Unity 5.6 的 `BakeMesh` 已经烘进了 lossyScale，插件又乘了一遍 `localToWorld`，缩放过的
  节点下的网格被放大两次（`cf_O_face` 0.9048、`a_n_*` 下的配饰 0.86–0.89）。`kkcap.obj()` 用该渲染器自己的变换做 V' = M·S⁻¹·M⁻¹·V 抵消，
  头皮实测误差 0.000 mm。这一修正让头的相似缩放从 1.123 变成 1.2411（`case-derived`）。
- **手持道具**：没有人形祖先的骨（刀、灯）默认跟 Hips。`segOverride` 让一棵子树刚性地跟某一段：只取旋转加均匀缩放，避免被肢体的轴向缩放拉长。
  加 `place` 把道具改摆到 KK 的某个点（枢轴骨 → 坐标，加欧拉角）。例：樱花之舞的刀在源里平举在左手，改挂左腰 `a_n_waist_L`，刀柄朝前上翘 15°；
  试过 30°，刀柄到了胸口。
- **挂在腰上的部件用全身缩放（v1.0.4）**：Hips 段的截面比例是按身体量的。本项目里 KK 的腰和源模型差不多宽（臀高处宽度比 0.96–1.0），整体
  却高 1.36 倍，所以 Hips 段是宽 0.84、高 1.46、深 0.99（行列式的立方根只有 1.07）。贴身的衣服之后还会经位移场推到 KK 身上，不受影响；
  挂在 Hips 上、不贴身的东西直接吃这套缩放：尾巴的宽只有第三方 PicodraTech 卡的 0.69、厚 0.66–0.76，腰包、蝴蝶结、腰带侧面的挂件
  宽 0.5–0.8。`segOverride` 的刚性分支为此加了几个键：
  - `scale`：数字、`"body"` 或缺省（段映射行列式的立方根，旧行为）。`"body"` = `Retarget.body_scale` = KK 颈高 / 源模型颈高（本项目 1.356）。
    参照：第三方卡的尾巴是源网格 ×1.52 放在 `a_n_waist` 下，乘上身高缩放 0.888 正好 1.35。
  - `pivot`：保持在段映射位置上的骨（名字或前缀）。`scale` 为 `"body"` 时缺省取子树里最浅的有权重骨：约束 ref 骨在 Hips 关节、身体正中，
    不能当枢轴；尾巴的 `Accessory__Hips` 也在正中，要显式写 `pivot: "Tail_"`。
  - `frame`：KK 变换名。缩放再沿它的局部轴按它的体型滑条拉伸（按体积归一），和原生挂在它下面的配饰一样；尾巴用 `a_n_waist`
    （本卡 `cf_s_waist01` 0.80 / 0.89 / 0.99），结果和第三方卡的尾巴外形一致。
  - `fitPivot`：枢轴再加上那里的身体拟合位移。配饰没有逐顶点拟合，不加的话尾巴根会差 1 cm 左右。
  - `subtree: false`：只覆盖根骨本身。樱花之舞背后的拖尾（四片垂纱，展开 ±0.7 m、拖到地上）只给结 `BackRibbon_Body`，垂纱继续跟身体。
  - 整圈贴腰的腰带不能这样覆盖：放大后浮在腰外，`push_out` 只往外推、不往里收。UF 只覆盖腰带的三个挂件分支 `Belt_A_1/B_1/C_1`。
  - 覆盖的键名是 `<段>#<根>`（同一段可以有多个覆盖）；按段判断左右时只取 `#` 前面的段名。
  - 检查：`kkfit/waist_islands.py <配置>` 列出腰部每个网格岛的「拟合后尺寸 /（源尺寸 × body 缩放）」，挂件明显小于 1 就该覆盖，贴腰的腰带宽度
    在 0.7 上下是正常的；`kkfit/export_cmp.py` + `bl_render_cmp.py` 出新旧配置的前 / 侧 / 背对照图；`ab_rest_mesh.py` 从第三方 bundle 里取配饰的
    静止网格，乘上抓取里父节点的世界矩阵就能在 KK 根空间里比。
  - 没改的：刀的 `place` 仍按 Hips 段行列式的立方根 1.067 缩放，比全身小 21%（刀柄位置是按用户意见调过的）。
- **改了名的部件**：Optimized 里改了名的部件（`Katana_Scabbard__2`）用 `srcAlias` 指回源网格；减过面、对不上的部件用 `useOriginalGeometry` 直接取源网格。

## 3. 还原原始 UV0

Optimized FBX 的 UV 是图集 UV，lilToon 的遮罩、滚动贴图都在原始 UV0 空间：重采样到图集会模糊，滚动的遮罩还会串到相邻岛。`kkfit/uvrestore.py`
按三角形匹配还原：每个 Optimized 三角形按重心在源三角形里找，三个角按位置对上（任意角序）就取源 UV0。能逐三角形对上就用索引；否则按配准。
WatchCat 16 个网格里 14 个完全对上；被减过面的 MachineEar 对不上的部分退回图集 UV。

源材质也从这一步带回：Optimized FBX 把材质并进了图集时（UnendingFlame），每个三角形原来的材质从渲染器表加源三角形标记
（tag = 源序号 · 100000 + 子网格）取回（`materialsFromSource`）。

## 4. 推出身体与贴身

重定向后的衣服还贴着源模型的身体形状，要贴到 KK 身体上：

| 配置键 | 作用 |
| --- | --- |
| （默认） | 衣服部件按到 KK 皮肤的位移场 `displace` 贴身 |
| `push` + `margins` | 推出 KK 皮肤，保持边距（紧身衣 3 mm、背带 5 mm、外套 6 mm 等） |
| `headPush` / `headMargin` | 头发推出 KK 头。KK 的 `cf_O_face` 是一张面具，只到额顶（y ≈ 1.568），没有后脑；射线打到面具边缘的要当作外部，不然会误推 53 mm |
| `footPush` / `footMargin` | 鞋推出 KK 脚（开口鞋） |
| `scalpCap` | KK 的额头比源模型的发际线高：把脸面具在眉毛以上、被头发盖住的部分复制一层、向外偏 2 mm，用头发 UV，头发缝里看到的是头发而不是皮肤 |
| `noFit` | 闭口鞋等硬件保持重定向后的原形（按 KK 身体外推会把高跟脚形压成平脚，鞋面皱、深色内衬翻出），脚交给身体遮罩藏 |
| `fitBlend: {部件: [y0, y1, inset]}` | y0 以下保持原形并向内收 inset，y1 以上正常贴身，中间线性过渡。用于原形鞋里的袜子：贴身后的袜子会从原形鞋里穿出（鞋面上一道道粉色条纹） |

规则：**身体可见的地方，压在上面的衣服必须完全贴身**，所以 `fitBlend` 的 y1 不能高于身体遮罩的上沿。WatchCat 鞋口最低处在脚跟约 0.116 m，
遮罩上沿 0.10、袜子过渡 [0.06, 0.10, 0.004]；遮罩再往上提就会在鞋口后面露出一圈空洞（`case-derived`）。

## 5. 身体遮罩

`kkfit/bodymask.py`，配置 `bodyMask: [部件…]`。在身体 UV0 上把被列出部件盖住的三角形隐藏：

- 从每个身体顶点沿自身法线、以及 4 cm 球内按面积加权的「包络法线」各打一段射线（向外 3 cm、向内 1.5 cm，`bodyMaskOuter` / `bodyMaskInner` 可调），
  碰到列出的部件就算盖住；三个角都盖住的三角形才隐藏。只用自身法线照不到凹处（uncensor 裆部的密网格、足弓）；按网格环平滑在密网格里又几乎不动，
  所以用固定半径的球。
- `bodyMaskBelow`：这个高度以下的身体全部隐藏。KK 的脚趾比卡琳的鞋长，射线够不到伸出去的趾尖；闭口鞋用 0.10 把脚踝以下整只脚藏掉，
  `bodyMaskInner` 0.05 让射线够到鞋里的脚。
- 上衣写原生 `OverBodyMask`（黑隐藏），其他槽写 KK_ChaAlphaMask 的 manifest 段（白隐藏）。两种极性和插件行为见
  [技术合同](TECHNICAL_CONTRACTS.md) §6。

## 6. 权重：从 KK 皮肤搬，按源模型的左右约束

衣服的 KK 权重取自「离顶点最近的 KK 皮肤点」（`kkfit/fit.py` 的 `transfer_weights`），每顶点保留 4 个最大的。先读抓取权重时把 uncensor 的额外骨
并到最近的原版祖先（[技术合同](TECHNICAL_CONTRACTS.md) §4）。

**跨左右的问题（v1.0.3 之前）**：源模型并脚站，两只鞋、两条袜子的内侧离中线不到 1 cm，最近的 KK 皮肤点常常落在另一条腿上，于是一个三角形一角绑左脚、
一角绑右脚。脚一分开就在两脚之间拉出一根横板（抬腿、蹲下时是竖条）。v1.0.2 的 WatchCat 鞋有 363 个这样的三角形、UnendingFlame 鞋有 863 个；
裆缝、裙子开衩、背带也有零星几十个。源网格里一个都没有；Maker 默认并脚站，所以一直没暴露。这条和引擎无关（`invariant`）。

修法：

1. **按源权重给顶点定边**：骨骼的左右按它重定向时跟随的肢体段算，不按骨名（UF 的 `Sleeve_L_*` 链挂在右前臂上；骨链骨经前缀映射回源骨再查段）。
   顶点的边 = 各骨左右按权重的加权和。
2. **明确属于一侧（|side| > 0.5）的顶点**，只在「没有任何角偏向另一侧超过 0.25」的身体三角形里找最近点。阈值 0.5 不够：臀缝旁边的三角形是
   waist02 0.53 加 siri_L 0.42。
3. **中间顶点**：源模型本身左右都绑（两侧都 ≥ 0.1，例如樱花之舞裙子开衩 L 0.43 / R 0.41）的，按源的左右比例混合两侧最近点的 KK 权重；只绑 Hips 的，
   按到两侧的距离差平滑混合，过渡带取 max(1 cm, 距离的一半)。离中线远的顶点结果和原来完全一样。
4. **构建时比较**每个部件「源模型的跨侧三角形数」和「最终权重的跨侧三角形数」，后者更多就构建失败，并打印前 3 个三角形。
5. **打包后**用 `bundle_crossside.py <bundle 或 zipmod>` 离线复查：骨骼左右按骨架里最近的 `cf_*_L/R` 祖先判断，顶点按加权左右超过 ±0.5 定边，
   有跨侧三角形时退出码 1。

v1.0.3 的权重改动范围（与 v1.0.2 比，全部在中线附近）：WatchCat 鞋 428 个顶点、外套 158、紧身衣 27、背带 3；UF 鞋 1,356；樱花之舞裙子 31。

## 7. lilToon 与 Unity 构建

- 按材质集裁 lilToon（配置 `lilNs` 给命名空间，`--unity` 时自动先跑 `liltoon_kk_features.py apply`），见 [着色器与 lilToon](SHADERS_AND_LILTOON.md)。
- `shaderAlias`：KK 跑不了的 lilToon 变体（宝石 `lts_gem`、折射 `lts_ref`）映射到不透明 `lts`，renderQueue 设为 −1。映射到 `lts_trans` 会让鞋尖消失。
- 渲染队列：混合（`_DstBlend` ≠ 0）、写深度、队列 ≤ 2350 的材质加 400（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §6）。
- spec → KMT 工程里的 `KKCharBuild.cs`（便携包 `scripts/unity/`）：导入贴图、建 lilToon 材质、建衣服 / 配饰 prefab（10 层、`BoneImplantProcess`、
  `DynamicBone`）、身体遮罩贴图作为具名资源（`extraAssets`）、打 bundle。
  - 运行：`Unity.exe -batchmode -nographics -quit -projectPath <KMT 工程> -executeMethod KKCharBuild.Build -kkspec Assets/<work>/spec.json -logFile <log>`。
  - 日志里 "Default texture must have a valid texture (texture dimension 3)" 是 lilToon 一个 3D 贴图属性的默认值，5.6 填不了，不影响。
  - **崩溃**：在未激活的 prefab 上设 `SkinnedMeshRenderer.updateWhenOffscreen` 会崩（断言 `IsValidHandle(renderer.m_Handle)`、0xC0000005，栈顶
    `SkinnedMeshRendererManager::HandleUpdateWhenOffscreenChange`），刚导入资源时最容易出现。这个值默认就是 false，不要设。
  - 裁 lilToon 时材质名带空格（`belt 2`）要用参数列表传；经过 shell 会被拆开，只裁了一半也会崩。
- 物理：配置 `physics: [{match: 骨链名前缀, damping, elasticity, stiffness, inert, radius, gravity}]`，`physicsDefault` 兜底，`off` 关掉某条链。

## 8. 离线检查（三项都过才打包）

| 检查 | 脚本 | 失败时 |
| --- | --- | --- |
| 每个着色器程序的贴图参数 ≤ 32 | `bundle_texcount.py <bundle>`（UnityPy 读 `m_TextureParams`，与播放器日志的数字一致） | 退出码 1；重新按材质集裁功能 |
| 衣服渲染器只用原版骨或植骨 | `bundle_bonecheck.py <bundle>` | 退出码 1；查抓取权重的骨并入 |
| 没有跨左右的三角形 | `bundle_crossside.py <bundle 或 zipmod>` | 退出码 1；查权重搬运 |

辅助：`ab_dump.py` / `ab_tree.py` / `ab_mono.py` 列 bundle 里的 prefab、层级、组件字段（DynamicBone 参数、植骨引用）；`card_dump.py` 看卡的槽位和扩展数据。

## 9. 出卡与交付

- `card_edit.py items <底卡> <输出卡> card_items.json`：把衣服槽、配饰槽（含挂点、发色）写进底卡的 outfit0，保留头型、滑条、ABMX 和脸的 ME。
  `card_add_accessory.py` 只加一个配饰，做材质测试件时用。
- 在测试机的 Maker 里读卡、存一次（生成封面），这张存出来的卡和 zipmod 一起交付。`kkctl save-card` 的路径必须是新文件。
- 交付目录：`release\`（zipmod + Maker 存的卡 + 截图）。覆盖发布时文件名和 GUID 不变；旧版 zipmod 从游戏的 `mods` 里删掉，不要并存。
