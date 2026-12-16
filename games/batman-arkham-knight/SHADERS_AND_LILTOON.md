# 着色器与 lilToon

材质路线、私有着色器和 lilToon 层。着色器 id、导出号、顶点工厂号、常量缓冲寄存器、贴图槽都是 Steam build 13250859 的（`build-sensitive`）；
lilToon 参数和贴图布局是 `case-derived`（PicodraTech / WatchCat）。跨作对比见 [lilToon 跨引擎](../../references/LILTOON_ACROSS_ENGINES.md)。

## 1. 原版材质路线与坑

只用已经证明可靠的两类材质：**皮肤类**（蝙蝠侠头的 `Batman_BM3_V2_head_Unmasked_MAT_INST`，母材质 `SKIN_DECOWL_MASTER_MAT`）给脸、皮肤、头发；
**亮度为 1 的布料**（`DLC_Batman_70s_Torso_MIC`，母材质 `Character_MASTER_MAT`）给服装。各向异性头发材质、亮度 4 的材质、带自发光的材质都不碰。

| 现象 | 原因 | 处理 | 证据 |
| --- | --- | --- | --- |
| 头发、耳朵、双马尾在只有环境光的地方是黑色漆皮状，只剩白色边缘高光（v0.1，哈莉槽） | 哈莉的各向异性头发材质（`Character_Hair_Mat`：Metal_Mask 0.5、Reflectivity 0.7，方向依赖切线） | 头发段改用皮肤类材质（v0.2 用哈莉空闲的靴子 MIC，Conductivity 0） | `runtime-load-pass`（agent，同一院子复测哑光白） |
| 脸上一条黑带盖住鼻子和嘴（v0.3） | DECOWL 母材质的 `Cowl_Multiplier_Map` 默认引用按蝙蝠侠头 UV 画的面罩遮罩，用来乘暗 | `Head_Cowl_Mask` 换成 256² 全白。**用 DECOWL 材质时必须一起换** | `runtime-load-pass`（agent） |
| 全身细密的脏凹凸（v0.3） | MIC 里的微法线：服装 `Micro_Fabric_N` 平铺 ×25，皮肤 `Skin_Micro_Detail(_With_Spots)_N` ×15 | `patch_texparam.py` 把引用改指包内的平法线 | 用户反馈来源；修复后未再报告 |
| 袜口锯齿状穿插、站立时大腿顶穿裙片（v0.5–v0.5.5） | 皮肤母材质的 `WorldPositionOffset` 由静态开关 `Enable_Vector_Displacement` 打开（MIC 里 = 1），位移 = 顶点色 × `Vector_Displacement_Value(From Max)`（默认 2.19428，有两个同名表达式）；蝙蝠侠自己的头顶点色基本是中性 128（= 不动），而 v0.5 起导入的哈莉格式网格**没有顶点色流**，默认值把每个顶点推开最多约 2.2 cm、方向逐顶点不同。所有离线检查都看不到 | `patch_vdisp_zero.py`：把 MIC 里两个本来就是 0 的面部标量项改名成 `Vector_Displacement_Value(From Max)`、值 0、GUID 换成母材质两个同名表达式的 GUID | `runtime-confirmed`（用户，v0.5.6） |
| 同上（v0.5.5 的假设） | 「RAddContent 开着头部深度偏移，皮肤被往镜头方向推」 | 关掉（`patch_head_depth_bias.py`）无效 | `rejected` |
| 没有腮红、眼睛高光，发梢边缘偏硬 | 游戏没有可用的半透明角色材质 | 删掉 `Karin_Alpha` 段；lilToon 的透明部件烘进不透明贴图（§7） | 已知限制 |

- 皮肤类贴图常量（v0.3 起）：R 贴图 (170, 146, 116)，SSS 是 DXT5 常量 (149, 75, 31, 0)，皱纹法线换平的，皱纹 / 微细节遮罩全黑；服装 R (23, 159, 124)。
- 顶点色位移修好后，头、脸、头发回到建模位置（之前一直被推开约 2 cm）——修一个材质 bug 会顺带改变「看起来正常」的东西，验收时要说明。

## 2. SeekFreeShaderCache（`build-sensitive`）

- 每个皮肤包自带着色器缓存（导出 0；PicodraTech 包约 0.9 MB、200 个 DXBC：94 PS / 106 VS，只有 ISGN / OSGN / SHEX，没有反射）。包里导出的母材质
  （SKIN_DECOWL、Gauntlet、Eyeball、Teeth、披风）和 MIC 自带的静态排列（StaticPermutationResource）的着色器都在这个缓存里，所以服装 MIC 的母材质虽然是导入，
  它的排列着色器也在本包。
- 布局（`scripts/bak_shadercache.py`）：

  ```text
  u16 0 | i32 priority | u8 platform | i32 compressedCache(0) | i32 nShaders | shaders | i32 nMaps | maps
  shader: FName type | id(8) | typeHash(20) | u32 skip(绝对偏移) | i32 n | u32 sizes[n]（sizes[3] = 代码长度）
          | u8 platform | u8 frequency（0 VS，3 PS）| i32 codeLen | DXBC | 尾部：id(8) FName type typeHash ... → skip
  map:    StaticParameterSet{guid base, 开关 32B×n, 分量遮罩 44B×n, 法线 29B×n, 地形 32B×n} | i32 ver | i32 lver | u32 skip
          | i32 n {FName key, id8, FName type} | i32 nMesh {i32 n {FName, id8, FName}; FName 顶点工厂}
          | guid matId | FString 名字 | StaticParameterSet（再一次）| UniformExpressionSet | i32 platform → skip
  ```

- 材质着色器表按 StaticParameterSet（`BaseMaterialId` + 开关）索引，着色器按 8 字节 id 去重。原样重编码自检逐字节一致（`selftest`）。
- 本作用到的表：头 MIC → SKIN_DECOWL 排列，GPU 蒙皮（顶点工厂 681）的 base pass PS `1b2db3568aeb19c6`、实例矩阵顶点工厂（724 / 725）的 `a0f33643e68b9a3b`；
  服装 MIC → Character_MASTER 排列，`ca10b3e5e670fcf4` / `ae707b82ea714735`。

## 3. 私有着色器（2026-12-14 起，`runtime-load-pass`）

- **id 规则**：id = 4 字节前缀（cook 时的哈希）+ `appMemCrc(DXBC, seed = 前缀)`（UE3 的 MSB-first CRC32，多项式 0x04C11DB7）。游戏按代码校验 / 推导低 4 字节，
  低半不是这个 CRC 的记录永远找不到，材质转而尝试编译，加载卡死。
- **记录尾部的绝对偏移**：尾部 +72（VS）/ +76（PS）存着顶点工厂参数结束处的绝对文件偏移，加载器拿它和当前读位置比，不等就当过期丢掉 → 表不完整 → 卡死。
  挪动过的记录必须重写这个值。
- **同 id 原位替换不生效**：T1B 诊断包（只换代码、保留 id）在游戏里没有显示出改动（`runtime-rejected`）。新代码一律用新 id，材质用私有键：
  - 头：母材质在包里 → 等长改名 `SKIN_DECOWL_MASTER_MAT` → `SKIN_KARINL_MASTER_MAT`，换新的材质资源 GUID，克隆它的基础表；MIC 的 StaticParameterSet 指向新 GUID；
  - 服装：母材质是导入，改不了 → 往 MIC 的静态开关列表里**加一项**（新 GUID），得到独一无二的键；MIC 因此变长，整个导出搬到文件末尾、改导出项。
  - 克隆后的表里，被替换的着色器换成新 id 的新记录，其余照旧引用原记录；重建的缓存追加到文件末尾、改导出 0 的偏移；最后重新解析，逐条校验 id 规则。
- **两个 base pass PS 都要换**（顶点工厂 681 和 724 / 725），只换一个时另一种绘制路径还是原版。
- 改写方法：3Dmigoto `cmd_Decompiler` 反编译原版 PS → 插入 lilToon 片段 → fxc 重编 → 核对输入 / 输出签名逐字节一致（float2 输入用数组，防止被打包进别的寄存器）。
  原版里使用被挪用贴图的采样换成中性值（平法线等），保持原版的法线 / albedo 计算不变。

## 4. G-buffer 与可用输入

- base pass PS 输出：o0 自发光 rgb（HDR，叠加）、o1 世界法线 ×0.5 + 0.5、o2 albedo（a = 材质 ID）、o3 高光参数、o4 速度、o5 喷溅距离。
  输入：v0 / v1 切线 / 法线、v2 UV0、v3 屏幕坐标、v6 平移后的世界坐标。
- 全局 cb1：0–3 ViewProjection、9 PreViewTranslation、11–13 视图旋转、19 / 22 屏幕映射、**31.x = 游戏时间（秒）**（时间探针确认）。UE3 是 Z-up 左手系。
- 视线 = −平移后的世界坐标。头的 724 / 725 变体只有裁剪空间位置：用 cb1 的前三行解出平移后的世界坐标。matcap 坐标系：B = normalize(up − V·V.z)，T = V × B。
- 延迟渲染：G-buffer 阶段拿不到真实灯光方向，所以 lilToon 的「光照相关」部分（卡通阴影、阴影色）在这里做不了（§8）。

## 5. lilToon 层（`scripts/bak_liltoon.py`）

- 三张层贴图，放进 Karin 用不到的贴图槽：

  | 贴图 | 格式 | 内容 |
  | --- | --- | --- |
  | MASK | RGBA8 2048 + mip（线性） | R matcap1 遮罩、G matcap2 遮罩、B 自发光（静态图烘进去，或 WatchCat 的混合遮罩）、A 边缘光遮罩 |
  | AUX | RGBA8 2048，最近邻 mip，`Load` 读 mip 0 | R = 材质槽 << shift \| 半步；G、B、A = 512² matcap / 自发光图块（预乘、sRGB 编码）；PicodraTech 的右半边放 12 位源 UV |
  | LAYER | DXT5 2048 + mip | 流光的滚动遮罩（源 UV 空间） |

- 槽位（2026-12-14 用探针贴图在游戏里确认）：头 AUX = t1（`Micro_Normal_Map`）、MASK = t3（`Micro_Normal_Map_Mask`）、没有 LAYER；服装 MASK = t9（`Cloth_Mask`）、
  AUX = t2（`Micro_Normal_Map`）、LAYER = t7（`Anisotropic Ramp`）。贴图本身写进包里空闲的 Texture2D 导出（头那套：MASK → `Head_N_Extend`、AUX → `Head_N_DeCowl_Compress`、
  LAYER → `Head_WM`；拆分图集后服装另一套：AUX → `Legs_N`、MASK → `Arms_N`、LAYER → `Legs_D`），再改 MIC 的贴图参数指过去。
- **探针**：AUX 的 (430, 50) 和 MASK 的 (807, 1100) 各放一个 5×5 的已知值块（mip 安全），着色器读到才启用；AUX (0, 0) 是 sRGB 标定像素，决定按 sRGB 视图还是线性解码。
- **`PF_A8R8G8B8` 的字节序**：文件头写 A8R8G8B8（B, G, R, A），但游戏的 D3D11 渲染器把它建成 R8G8B8A8 资源，着色器的 `.x` 是第 0 个字节。载荷要按
  R, G, B, A 写（探针：写 (88, 0, 0, 0) 读回 (0, 0, 88, 0)）。`upkcli` 原样拷字节。
- 参数表：每个材质槽 16 个 float4（matcap ×2 的颜色与混合 / 主色 / 图块 / 模式、边缘光、自发光、混合遮罩的闪烁、第 14 / 15 行 = 自发光图块与滚动 / 旋转）；
  参数组少于 15 个时 shift = 4（15 个槽，槽 0 = 没有 lilToon），否则 3（31 个槽）。WatchCat 17 组参数 → shift 3（id 步长 8）；PicodraTech shift 4。
- 混合模式按 `lilBlendColor`：0 normal、1 add、2 screen、3 multiply。PicodraTech 的 matcap 全是 add；WatchCat 用正片叠底（3）。边缘光是 add。
- **自发光**：
  - WatchCat：全部是 lilToon 的 rim-UV 渐变（`_EmissionMap_UVMode` = 4，滚动）→ 渐变图做成 AUX 图块，按 (|N·V|, |N·V|) 采样，按 `lilCalcUV` 的顺序旋转 / 滚动；
    MASK.b = `_EmissionBlendMask`。10 个图块排成 4×4。
  - PicodraTech 的 UV0 自发光：v1.1 把「图 × 混合遮罩」烘成静态的 MASK.b；2026-12-15 新模型的 Pulse 材质在 v1.2 用 `pt3` 档流动：LAYER_b = 3 张滚动遮罩（A8R8G8B8 2048），AUX_b 下半 =
    源 UV 图，着色器按源 UV 采样并滚动。agent 实机：连拍可见光带沿线移动；v1.2.1 的袜子电路纹两次进 Photo Mode 位置不同（在流动）。
- **PIL 的预乘陷阱**：PIL 缩放 RGBA 时按预乘 alpha 重采样，A = 0 的地方 RGB 被清零——lilToon 遮罩的 A 是边缘光遮罩，整页 RGB 会被抹掉。
  遮罩页一律**逐通道**合成 / 缩放（`wc_atlas.py compose`）。
- 不要把任何文件叫 `aux.*`：Windows 保留设备名，写不出来或写到别处。
- 实机（agent）：PT v1.1 边缘光等正常；WatchCat v1.0 青色自发光（外套条带、挂带、鞋、耳朵）；v1.2 / v1.1 新材质、背后狐狸 logo、Pulse 流动。
  遗留：皮肤偏白（matcap 叠进 albedo），可调，未处理。

## 6. 贴图精度：贴图组上限

- `Head_D` / `Torso_D` 是 4096 BC1，但 LODGroup = `TEXTUREGROUP_CharacterHigh`；`BmSystemSettings.ini` 的 `[SystemSettings]` 把这个组封顶在 MaxLODSize 2048，
  没有任何画质档覆盖它 → 游戏里一直只显示 2048 的 mip（v1.1 及以前）。
- `TEXTUREGROUP_Character` 在画质档 1–5 都是 4096（LODBias 1 / 0 / 0 / 0 / −1）。`patch_lodgroup.py` 把两个贴图属性里的 FName 换掉（8 字节，原地），读回核对。
- 再把头（脸 / 皮肤 / 头发）和服装拆成两张 4096 图集（[构建流水线](BUILD_PIPELINE.md) §3）。agent 实机（2026-12-15）：WatchCat 正面 / 背面贴图清晰。
- 换别的贴图前先查它的组：同样的封顶会让任何「升到 4096」的工作白做。

## 7. 透明部件烘焙（PicodraTech v1.2.1）

- 左腿短袜 `PT_S3_Aurora_Socks`（lilToon `lts_trans_o`，`_AlphaMask` 模式 1）的袜口是半透明渐变；游戏没有半透明角色材质，服装图集是 DXT1，袜下皮肤也被删了。
- lilToon 里这种部件在 matcap / 边缘光 / 自发光之前先预乘，各 `*ApplyTransparency` = 1（这只袜子核对过），再 One / OneMinusSrcAlpha 叠在身后的东西上。
  身后就是腿，所以等价于：颜色 = a·袜 + (1 − a)·腿部肤色（线性空间，肤色取最近 8 个皮肤三角形的贴图颜色中位数），mc1 / mc2 / 边缘光 / 自发光 1 / 2 遮罩 × a。
  `scripts/pt_alpha_fade.py` 输出只改动褪色页的贴图和遮罩，其余用硬链接。
- UV 缝隙里的像素（拼图边缘 16 px）要连颜色一起从袜内最近的像素复制，否则图集打包留下的外扩像素会在渐变两侧露出蓝边。
- agent 实机（2026-12-15）：袜口约 30 px 从腿部颜色渐变到青色，没有硬边，电路纹清晰、在流动（`runtime-load-pass`）。

## 8. 卡通光照：为什么跳过

- 全局光照是分块计算着色器：`FTileShadingComputeShaderTSCS_<模式><2 位>NVOPS_<9 种>`（Standard / Wetness / Snow / Dust / Pollen…）加
  `FRecomposeComputeShaderTSCS_<模式><3 位>`，在全局着色器缓存 `GlobalShaderCache-PC-D3D-SM5.bin` 里（2098 个着色器）。Recompose 对材质 ID ≠ 0（皮肤 SSS）用单独的
  漫反射辐照度 × albedo 重组，是卡通 ramp 的候选挂点。
- 要做就得让 Karin 的 G-buffer 写一个专用材质 ID，再改基础游戏文件里的全局着色器：影响整个游戏，安装器要备份 / 还原、核对哈希。2026-12-13 曾按这个方案规划；
  2026-12-14 起的要求是「只能改全局光照就跳过」，所以没做（`reference-inferred`，只做了解析，没有改过）。
