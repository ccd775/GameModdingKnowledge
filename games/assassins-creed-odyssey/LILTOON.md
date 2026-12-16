# lilToon 层（内嵌的私有 ACD_Tex1 副本 + 替换的 G-buffer 像素着色器）

2026-12-13 → 12-16，把 Karin 模型在 Unity 里的 lilToon 外观（卡通明暗、matcap、边缘光、自发光与 Emission 2nd 流光、遮罩、半透明渐隐）带进奥德赛。
最终路线：在 Karin 的 LOD0 数据文件里**内嵌一份 `ACD_Tex1` 的私有副本**（材质模板 + 编译容器，全部换成新 ID、换上自己的 `MaterialTemplateHash`），
把副本里**全部 12 个 G-buffer 像素着色器（含 instanced 的 4 个）**换成项目自写的 HLSL；每个 Unity 材质的 lilToon 参数编进着色器里的常量表，
遮罩、matcap、渐变图烘进各图集页的 Mask0 贴图。原版模板和别的角色不受影响。

快照：Ubisoft Connect 版（产品 5059）v1.5.6，`ACOdyssey.exe`；AnvilToolkit 1.3.6 + AcoHarness；`fxc`（Windows SDK 10.0.19041，`/T ps_5_0 /O3`）；
系统 `d3dcompiler_47.dll` 的 `D3DDisassemble` 反汇编；Python（numpy、scipy、Pillow）；DirectXTex `texconv`；Blender 5.0（UnendingFlame 的 FBX 读取）。
**容器布局、常量缓冲偏移、排列编号、原版对象 ID 是 `build-sensitive`**；增益、阈值、表里的数值、私有 ID 和哈希是 `case-derived`。
跨引擎的通用做法见 [lilToon 跨引擎移植](../../references/LILTOON_ACROSS_ENGINES.md)；RE 引擎上的同类工作见
RE4 lilToon 案例（`games/resident-evil-4-remake/cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md`）。着色器和这一节的脚本是项目原创，没有进便携包。

## 1. 结论速览

| 结论 | 分类 | 证据 |
| --- | --- | --- |
| 内嵌在 LOD0 数据文件里的私有 `ACD_Tex1` 副本（新 ID、原版代码）能加载，Karin 和 v2 一样 | `invariant`（本作的做法） | `runtime-confirmed`，agent 对照（2026-12-15 P8） |
| 原版 `ACD_Tex1_ParallaxEmissive`（PE）模板只要真的驻留，Karin 就让游戏崩溃 | `rejected`（作为基底） | `runtime-rejected`，P1 / P3 / P5 / P6、B；原因未隔离 |
| 只被 Karin 引用的区域模板不会按需驻留（品红）；`patch.prefetching.manifest.json` 的增量能让它驻留 | `build-sensitive` | agent 对照（A / A0 品红 vs P7 有画面） |
| **玩家角色用 instanced 的 G-buffer 排列** | `build-sensitive` | `runtime-confirmed`，agent 对照（T2 / T2b 无变化，T2c 生效） |
| 常量缓冲 cb0 里有时间、太阳方向、玩家位置；任何常量缓冲里都没有场景曝光 | `build-sensitive` | 时间 / 太阳 / 玩家位置：T2c 实机；没有曝光：反射名离线判断 |
| 无光照自发光按白天可读来定，暗处会过曝、泛光、把自动曝光压低；改成「受光色相 + 极小的无光照份额」 | `invariant`（方法）+ `case-derived`（数值） | 旧强度：用户实机反馈 `runtime-rejected`；新强度：agent 在暗墓里 8 档扫描后选定，`runtime-load-pass` |
| 抖动镂空的部件要关掉材质的 Z 预通道 | `invariant`（方法） | 关掉后渐隐在实机可见（agent）；开着会怎样是推断 |
| 源 UV 上的细线要线性存储 + 膨胀 + 增益 | `case-derived` | sRGB 存储时离线算出远处暗约 7 倍；修正后实机可见（agent） |

交付物的证据（PicodraTech v3、WatchCat v1.1、UnendingFlame v1 / v1.1）见 [验证与发布](VALIDATION_AND_RELEASE.md) §4 和各案例。

## 2. 材质模板与编译容器（`build-sensitive`）

- 链：`Material` → `MaterialTemplate`（节点图：LightingStack、TextureObject、内联 HLSL 的 ShaderCustomCode、EditableMaterialProperty 列表）→ 引用
  `CompiledTemplateContainer` → **`CompiledMaterialTemplateContainer`**（类 `0x7AF98A66`），放在 `*_DX11` forge 里（`DataPC_DX11`、`DataPC_ACD_Greece_DX11` …），
  每个模板一个，和模板的数据文件同名。GFL 里有 222 个 MaterialTemplate、257 个这种容器（77 个在 `DataPC_DX11`）。
  `ACD_Tex1`：模板 `0x4077569BF5`（`DataPC_SharedGroup_00`）、容器 `0x164FD3A3873`（`DataPC_DX11`）。
- AnvilToolkit 1.3.6 能把容器导出成 XML，`compile-xml` 写回来**逐字节相同**（离线）。模板 XML 有 14 个空引用的填充字节同样被写成 0，
  要用 `build_mod.compile_fixed` 补回（[技术合同](TECHNICAL_CONTRACTS.md) §9）；T1 曾带着 0 发出去。
- `ShaderParams` / `ShaderConstants`：PropertyID = **CRC32(属性名)**；贴图按 Sampler2D 列表的顺序绑到 `t69 + 序号`，常量在 MaterialParams `cb3[OffsetInConstantGroup]`。
  AnvilToolkit 不认识的属性名会以 CRC32 数字导出。
- 代码：`Vertex/PixelShaderCodePermutations` = ShaderCodePermutation {CompiledCode = 普通的 DXBC SM5、UCodeHash、LowestShaderConfig}，按 UCodeHash 排序；
  `Vertex/PixelShaderPermutations` = {ShaderKey → UCodeHash}，按 ShaderKey 排序。
- **UCodeHash = MurmurHash3_x86_32(整个 DXBC blob, seed 0)**（三个容器的全部原版 blob，414/414；哈希相同 ⇔ 跨模板代码相同）。
  换代码后重算哈希、改所有引用、重新排序（`aco_ctc.py patch`）。T1 用了 CRC32，启动后崩溃；但 T1 同时用的是 PE（§3），单是哈希写错会不会崩没有单独测过。
- 材质 XML：属性是 `DynamicProperty Name="<属性名>"`，浮点 `BaseType="Float"`；贴图覆盖是 `TextureSelector`（`OverridenTextureMap` = 2、`MapGeneric` = 11，直接引用 TextureMap）。

**私有副本的做法**（`build_lt.py`）：

- 模板和容器作为 LOD0 数据文件里的两个新对象（排在网格、材质、贴图后面），模板的全部托管 ID（根、内联算子）和容器 ID 重映射到私有区段
  （PicodraTech：模板 `0x2A0CA5C0001`、容器 `…0002`、算子 `…0100` 起；WatchCat / UnendingFlame 用各自配置里的 `lt_base`），
  容器里的模板路径和模板里的容器路径都改指 `DataPC_patch_01\ACD_CHF_PLA_B01_A01_BodyKassandra_LOD0\…`。材质改指私有模板。
- **换上自己的 `MaterialTemplateHash`**：`0x4B4152494E4C54xx`（ASCII「KARINLT」+ 序号；PicodraTech LT4 = `05`、WatchCat = `07`、UnendingFlame = `08`）。
  当初是因为 P8 / T2（原版哈希）看起来和原版一模一样，以为引擎按这个哈希登记容器；后来查明 T2 没变化是 instanced 排列的原因（§4），
  所以**自己的哈希是否必要没有证明**（`hypothesis`）。保留它，避免和原版 `ACD_Tex1` 撞。
- 重新解包核对（离线）：材质 → 私有模板，模板 → 私有容器，21 个算子句柄都在副本内部解析，PS 哈希有序。

## 3. 路线：为什么是内嵌的 ACD_Tex1 副本

起点是带 7 个贴图槽、自带自发光输出的 PE 模板（`000001867BB59D56`，容器 `000001867BB59DD7`，都在 Greece 区域 forge）。逐步对照：

| 日期 | 构建 | 内容 | 结果 | 谁看的 |
| --- | --- | --- | --- | --- |
| 12-13 | T1 | PE 的私有副本内嵌进 LOD0，G-buffer PS 换成诊断层；UCodeHash 用了 CRC32、模板填充字节为 0 | 启动约 51 秒后崩溃，没有转储 | 用户（应用户要求部署，用户自己看） |
| 12-13 | T1B | T1 + murmur3 哈希 + 补回填充字节 | 崩溃 | agent |
| 12-13 | B | PE 的私有副本内嵌、**原版代码** | 标题和菜单正常，读档时崩溃 | agent |
| 12-13 | A / A0 | 不内嵌，材质直接用原版 PE 模板（A0 再把 Emissive Mult 设 0） | 不崩，Karin 整个品红 | agent |
| 12-15 | P1 | A + manifest 增量：身体 LODSelector 容器的条目加上 PE 模板、容器和它引用的一张云噪声法线 | 读档时崩溃 | agent |
| 12-15 | P3 / P5 / P6 | 填满 PE 的全部贴图槽（模板里视差高度图默认是空贴图）/ 再去掉 `ACD_Tex1` 专有的 `1:Layer0_ScaleU/V` / 再去掉导入的发光贴图 | 都崩溃 | agent |
| 12-15 | P4 | v2 的 LOD0 不变 + P1 的 manifest 增量 | 正常 | agent |
| 12-15 | P7 | 材质改用原版角色模板 `ACD_CHS_Tex1` + manifest 增量 | 正常，Karin 偏暗（参数没对上），不是品红 | agent |
| 12-15 | P8 | **`ACD_Tex1` 的私有副本内嵌**（新 ID、原版代码），不改 manifest | 正常，和 v2 一样 | agent |

结论：

1. **只被 Karin 引用的区域模板不会按需驻留**：A 的品红是模板 / 容器不在内存里时的回退材质。这收窄了 [技术合同](TECHNICAL_CONTRACTS.md) §3 里「根引用按需加载」的说法：
   网格和 `ACD_Tex1` 当时成立，是因为 `ACD_Tex1` 本来就常驻。
2. **`patch.prefetching.manifest.json` 的增量能让额外的模板驻留**（P7 对 A），manifest 改动本身无害（P4）。
3. **PE 一驻留，Karin 就让游戏崩溃**（P1 / P3 / P5 / P6，以及 B 的 PE 副本）。离线排除过：模板的能力标志与 `ACD_Tex1` 相同、VS / PS 排列键集合相同（103 / 48）、
   贴图 PropertyID 正确、网格输入（UV + 顶点色）相同。原因没有隔离，不再追。
4. **内嵌私有副本本身没问题**（P8）。12-13 根据 B 得出的「内嵌就是崩溃原因」被推翻（`rejected`）：B 崩是因为它是 PE。

没有走的路（只做了准备）：原地改原版 PE 容器（非 Karin 材质必须位精确不变，用一个空闲常量位区分 Karin）；劫持一对没人用的原版模板 / 容器
（`DONOTUSE_…` 之类）。T1C（反射名与原版一致的诊断 PS）、T1N（重编的等价原版 PS）构建过，没有进游戏。

`ACD_Tex1` 基底的代价：只有 3 张贴图（漫反射、法线、`SpecularOcclusion` = Mask0）和 `ScaleU` / `ScaleV` 两个常量。因为私有模板只给 Karin 用，
替换的 PS 可以重新定义三张贴图的含义：lilToon 遮罩放进 Mask0，参数放进着色器里的常量表，用材质常量选表（§6）。

## 4. G-buffer 合同

- PS 输出 5 个渲染目标（由原版反汇编读出，`build-sensitive`）：
  - o0 = 反照率 RGB + materialTableIndex / 255；
  - o1 = 法线（世界向量按 .zxy 排列，L1 归一化后 (b, c) → (b + c, b − c)，各 9 位，高位和 a 的符号放进 .z）+ 镜面遮蔽（Mask0 B）；
  - o2 = 运动矢量（x / y 各 12 位）+ 深度差；
  - o3 = 金属度、光泽度、湿度 × 0.5、0；
  - **o4 = 自发光 × `globalLightingScale.x`**，加在光照结果上（T2c 实机确认）。原版 `ACD_Tex1` 写 o4 = 0，但这个目标一直绑着。
- 世界法线 = 打包顺序向量的 `.yzx`。
- `ACD_Tex1` 的 G-buffer PS 共 12 个（3 张贴图、5 个 RT）：非 instanced 8 个（带 discard：066 / 070 / 076 / 084；不带：069 / 072 / 073 / 089），
  instanced 4 个（不带 discard：082 / 085；带：095 / 097）。编号是 `aco_dxbc.py dump` 的 blob 顺序。有 `SV_IsFrontFace` 的是双面版；
  带 discard 的做 LOD 溶解抖动、TAA 抖动、alpha test；不带的有 `[earlydepthstencil]`。
- **玩家角色用 instanced 排列**：T2 / T2b 只换了 8 个非 instanced PS，Karin 和 v2 一模一样；T2c 加上 4 个 instanced 后诊断层才出现。instanced 版的输入：
  InstanceID（v8）、正反面（v9）；materialTableIndex 经 `t62[t80[…]]` 取，湿度、TAA 抖动、溶解来自 `t80`，LOD 渐隐来自 `t84`。
- 替换的 PS 必须和原版 VS、RT 的签名对得上（`aco_dxbc.py sigcheck`，`build_lt.py` 每编一个都检查）；反射名沿用原版（`MaterialParams_srv` 等），
  额外只多读 cb0。`aco_ctc.patch` 会去掉只差一个空操作的重复替换代码，12 个 PS 实际是 8 个不同的变体。

## 5. 常量缓冲（`build-sensitive`）

| 缓冲 | 字段 | 说明 / 证据 |
| --- | --- | --- |
| cb0 FrameParams（8332 B） | `currentTime` [0].x | T2c：条纹在帧间移动 |
| | `mainPlayerPosition` [2] | Karin 是玩家时 = 她的根；流光从脚下往上走（LT3 实机） |
| | `SunLightParams.light.direction` [11] | **指向太阳**（T2c：侧视时受光面 N·L > 0） |
| | 太阳颜色 [12] | 白天亮度约 2^2.75 ≈ 6.7（诊断构建读出） |
| cb2 PassParams（1648 B） | `gradientAdjustMipBias` [0].w、`CameraTAAFadeStartDist` [0].z | |
| | `eyePosition` [1]、`worldToView` [17..19] | T2c 实机 |
| | `vPosToUV` [51] | 运动矢量用 |
| | **`globalLightingScale` [61]**（偏移 976） | o4 的乘数；白天诊断读出 (1, 1, 0, 0) |
| cb3 MaterialParams（`ACD_Tex1`，48 B） | [1].x `ScaleU`、[2].x `ScaleV` | 用作模式选择（§6） |
| cb4 InstanceParams（320 B） | 溶解 [16]、`wetnessBias` [17].y、`alphaTestValue` [17].z、`materialTableIndex` [17].w、TAA 抖动 [18].y | 非 instanced 版用；instanced 版改从 t80 读 |

- 采样器：s3 trilinearWrap、s4 standard。
- **cb0 在这个 pass 里是绑定的**：原版 `ACD_Tex1` 的 PS 不读它，但 `ACD_Tex1_UVAnim_AlphaTest` 的 G-buffer PS 读 `currentTime`（离线），T2c 实机确认能用。
- **没有场景曝光**：从反射名看，FrameParams、PassParams、InstanceParams 里都没有曝光值，InstanceParams 里也没有局部光照信息（离线）。G-buffer PS 不知道场景有多亮（§10）。

## 6. 每材质模式与常量表

- 模式藏在 `ScaleU` 的最低位：`ScaleU = asfloat(0x3F800000 + mode)`（1.0 加 mode 个 ulp，UV 缩放的变化约 1e-7）。mode 0（正好 1.0，所有原版材质）= 原版输出。
  PicodraTech：Clothing_A 1、Hair_Head 2、Skin_Face 3、Clothing_B 4；配置模型：图集页序号 + 1（`LT_NMODES` = 页数）。
- LT4 的每材质类别：Mask0 G = 类别 k / (NCLS − 1)，PS 按导数算出 mip、用 `Load` 取最近的 texel（不在材质之间插值）；表项 = (mode − 1) × NCLS + 类别。
  - PicodraTech（`pt_lt_masks.py`）：4 个部位 × 4 类，每项 16 行（后两行给流光，§9）。
  - 配置模型（`lt_masks.py`）：`LT_ROWS` 20、`LT_NCLS` 8；多出的行是发光贴图格 + `_EmissionMap_UVMode` + 滚动速度、发光贴图 `_ST`、两个 matcap 的权重和 lilToon 混合模式
    （正常 / 相加 / 滤色 / 相乘，按 `lilBlendColor`）、matcap 2 是否用 Mask0 A 当遮罩。参数完全相同的材质共用一类；一页超过 8 种时合并参数最接近的
    （日志打印 `merged classes`，UnendingFlame v1.1 的布料页就是这样）。改共用着色器后 PicodraTech 的 fxc 输出保持不变（回归）。
- Mask0（2048²，BC7_UNORM，`texconv -sepalpha`）：图集区 [0, 1792)² 存图集的 0.875 倍缩放（PS 采样 uv × 0.875）：
  R = `_EmissionMap`（或 blend 遮罩），G = 类别，B = `_MatCapBlendMask`，A = `_Emission2ndMap`（头发：`_RimColorTex`）；
  右列和底行是 256² 的格子（240 px 图 + 8 px 边，sRGB 字节，采样后平方近似线性），放 matcap 和 rim-UV 发光渐变图；流光条带在底行（§9）。
  因为 Mask0 B 被占了，**镜面遮蔽强制为 1**；法线贴图的 B / A 是常数（金属度 0、光泽度 70），没有可用的 ORM 遮蔽。

## 7. lilToon 到延迟 G-buffer 的翻译

| lilToon | 本作的做法 | 备注 |
| --- | --- | --- |
| 卡通明暗（阴影边界 / 模糊 / 强度） | 延迟光照不能逐材质换，于是把 **G-buffer 法线朝太阳弯**：ramp = lerp(1, lilTooning(N·L × 0.5 + 0.5, border, blur), strength)，让 N′·L = lerp(−0.1, 0.85, ramp)，弯曲度 0.85。受光面平、交界软，投影 / GI / 曝光仍由引擎负责。光泽度 × 0.35（弯过的法线会给整片均匀的高光） | 只按太阳弯；火把等局部光下的效果只粗看过（v3 的火光室内）。另一方案「o4 里加阴影色地板」没有试 |
| 阴影色 | albedo × lerp(阴影色 / max(rgb), 1, ramp)：只取色相，亮度下降交给引擎 | |
| matcap 1 / 2 | lilToon 透视 matcap UV（世界上方 = Z），结果加到 / 混进反照率（受光） | matcap 1 用 Mask0 B 当遮罩；`_MatCap*ShadowMask` 按 ramp 加权 |
| 边缘光 | lilTooning(pow(1 − \|N·V\|, power), border, blur) × 边缘光色，加到反照率（受光） | 头发用 `_RimColorTex`（Mask0 A，约覆盖头发的 92 %） |
| 自发光 + Wave 流光 | 颜色 × 遮罩 × (常亮份额 + 增益 × pulse(相位)) × 闪烁；相位 = frac(离玩家根部的高度 × 2.4 /m − t × 0.45 /s)，光带从脚下往上走；pulse 是 Wave.png 的剖面（前沿陡、尾巴长） | 发光色 × 2（`EM_GAIN`，LT3 时为了在白天读得出来）；有 Wave 遮罩的：常亮 0.5 + 脉冲增益 3；没有遮罩的（袜子）常亮 |
| Emission 2nd | 滚动遮罩换成常亮份额 + 按遮罩种类的脉冲增益（Wave 0.15 / 2.5、UVscroll_code 0.16 / 1.0、Electron 0.02 / 1.0） | 只有 PT 左袜的电路按源 UV 真滚动（§9） |
| rim-UV 自发光（`_EmissionMap_UVMode` 4） | 渐变图放进 Mask0 的一个格子，按 (\|N·V\|, \|N·V\|) × `_ST` + 滚动 × t 取值；Mask0 R 是静态 blend 遮罩 | WatchCat 的发光纹路（EC_Blue、EC_Mint、WF_Tide） |
| 透明（`_AlphaMask`，替换模式） | 抖动 discard（§8） | 头发透明卡片仍按 alpha test 50 % 镂空 |
| 描边 | 没做 | 可行方向：倒壳副本 + 无光照模板（如 `GFX_ACD_Mesh_Unlit`），未试 |

LT1 → LT3（12-15 下午）用的是按部位手填的表；LT1 的发光在白天太弱，LT2 / LT3 把线条提到约 2.2 倍、袜子 3 倍。LT4（12-15 晚）改成每个 Unity 材质一类、
参数从 unitypackage 读。白天显弱、暗处过亮的矛盾最后由 §10 的拆分解决。

## 8. 抖动半透明（PicodraTech 左袜的膝盖渐隐）

- lilToon 的 alpha 遮罩（`lts_trans_o`，`_AlphaMaskMode` 1 = 替换）写进 Clothing_A 漫反射的 alpha：2048 的 texel 图、缝隙按最近填充，`BC7_UNORM_SRGB` + `-sepalpha`。
- PS：alpha < 0.985 且小于一个每帧变化的交错梯度噪声阈值时 discard，TAA 把它解成细点。BC7 把 1.0 量化成约 0.996，所以 ≥ 0.985 当作不透明。
  LT4 去掉了 `[earlydepthstencil]`。
- **该部件的材质 `ZPrePassEnabled` 设 False**。理由（推断，没有做「开着预通道」的对照）：深度预通道不跑这段 discard，被丢弃像素的深度留在深度缓冲里，会挡住下面的皮肤。
  RE4 的同类问题（RE4 案例（`games/resident-evil-4-remake/cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md`） T8a / T8b）是另一种解法：在深度预通道的 PS 里做同样的 discard。
- `AlphaTestEnabled` 保持 False，所以阴影仍是实的（设计如此，阴影没有专门看）。
- 配置模型：只在含抖动类别的变体（opaque / cutout）上关预通道；WatchCat 的袜子（原模型约 57 % 半透明）同样用抖动近似；头发透明卡片列在 `no_dither` 里。
- 实机（agent，12-15 晚）：袜子在膝盖处融进皮肤。

## 9. 源 UV 上的细线流光（PicodraTech 左袜的电路）

- 来源：`PT_S3_Aurora_Socks` 的 Emission 2nd blend 遮罩是 `Electron_mask.png` 电路图，沿 v 以 −0.02 /s 滚动，叠在袜子遮罩上。LT4 第一版把它换成了统一的脉冲、
  整个部件画成不透明；用户在游戏里指出左腿短袜的流动纹理和膝盖附近的半透明渐变都没有出现（`runtime-rejected`）。
- 做法（`pt_lt_masks.py` 的 FLOW）：这一类的 Mask0 B / A 存源 UV（归一化到这一类的 UV 盒，表第 14 行）；它没有 matcap 1，Emission 2nd 贴图在那里恒为 1（脚本断言）。
  blend 遮罩存成 Mask0 底部 y ≥ 1792 的一条：x = 源 v（两端各 8 px 环绕垫），y = 源 u（只取遮罩用到的列，第 15 行）。PS 在 frac(v + 速度 × t) 处采样，lod − 0.75。
- **条带存线性字节**：先按 sRGB 字节存、过滤后再平方，远处的细线暗约 7 倍（离线算出，`rejected`）。
- **膨胀 1 px、`FLOW_GAIN` 2**：原图 3–4 px 的线在 4096 图里，到游戏镜头距离已不到一个像素；这是为了看得见的取舍，不是还原。
- 离线：BC7 解码后的 B / A 还原源 UV，中位误差约 1 px（4096 尺度）；条带查找在 t = 0、5 s 时和直接采样 `Electron_mask` 一致。
- 实机（agent，两张相隔 4 秒的截图）：袜子上能看到青色的电路方块和线，位置在两张之间移动（`runtime-load-pass`）。

## 10. 自发光与曝光（emission split，PicodraTech v3 / WatchCat v1.1）

**症状**（用户实机，12-16，LT4）：发光太亮，洞穴一类的场景尤其严重；游戏的曝光没有适应过来，暗处什么都看不见。

**机制**：

- o4 = 自发光 × `globalLightingScale.x`；白天诊断构建读出 `globalLightingScale` = (1, 1, 0, 0)，太阳亮度约 6.7，被太阳照亮的白色在 o4 单位里约为 2。o4 是绝对的场景亮度，
  后面的自动曝光再乘上去。
- 原版的数量级：`ACD_Tex1_Translucent_Emissive` 的 o4 = 遮罩 × 顶点 alpha × 材质倍率 × 约 1e-3 量级的颜色常数 × 光组强度 × `globalLightingScale.x`；
  一个原版 PE 材质的 `Emissive Mult` 是 0.00012（离线，反汇编和原版材质 XML）。从这两个样本看，原版自发光的量级远低于「受光的白色」
  （推断：没有在游戏里量过原版发光物的 o4）。
- 着色器拿不到曝光（§5）。暗墓和夜里的自动曝光约为白天的 1000 倍（项目估计）。旧 LT4 的无光照自发光约为 1（= 一面被太阳照亮的白墙），
  在那里过曝成白、泛光盖住整套服装、把曝光压低，环境就黑了；白天的阴影里它也让环境暗 3–7 %。

**电平扫描**（`--define KARIN_EM_AB=3`：8 档，每档 3 秒，脚下的颜色标记显示档位）。用户先把角色带进一个漆黑的墓穴并手动存档，agent 在那里逐档截图。
k = 无光照份额相对旧 LT4 的倍数，「画面中部亮度」是截图中部的平均亮度（0–255）：

| k | 画面中部亮度 | 外观 |
| --- | --- | --- |
| 2e-3 | 53 | 泛光盖住服装，环境暗约 20 % |
| 6.7e-4 | 47 | |
| 2.2e-4 | 37 | |
| 7.4e-5 | 39 | 发光线清楚，光晕小 |
| 2.5e-5 | 26 | 发光线清楚，光晕小，环境变化 < 10 % |
| 8.2e-6 | 24 | 只剩画进底色的（受光）线条 |
| 2.7e-6 | 20.5 | |
| 9e-7 | 19.3 | |

更早的扫描里，k 从 0.1 到 5e-4 看起来都一样（过曝 + 饱和的泛光）。墓的背景每一档都是黑的：游戏在那里要玩家点火把，发光照不亮周围。

**修正**（`lt_emission_split`，只在 LT4，Emission 2nd 混合之后）：

- 受光份额：albedo = lerp(albedo, emis / max(emis), saturate(max(emis) × `KARIN_EM_LIT`))，`KARIN_EM_LIT` = 0.6。发光色相画进反照率，被场景照亮：白天看得见，暗处跟着变暗。
- 无光照份额：emis × `KARIN_EM_ABS`（3e-5），亮度上限 `KARIN_EM_CAP`（1.2e-4）。
- 三个值都可以用 `build_lt.py --define NAME=VALUE` 按构建覆盖（§11）。

**证据**：模拟器（PicodraTech 4 个模式、WatchCat 7 个模式，8 个 PS 变体 × 300 个随机输入）0 个坏值，o4 最大 ≤ 0.001（`offline-accepted`）。
实机（agent，12-16）：PicodraTech 在墓里和火光照明的室内都是柔和的发光线，室内仍看得清；WatchCat 外套线条和徽章是柔和的蓝光、鞋上是青色线（`runtime-load-pass`）。
**没有在白天复看 v3**，用户还没有评价新的发光强度；白天现在只剩受光份额，如果偏弱，先用 `--define` 调 `KARIN_EM_LIT` / `KARIN_EM_ABS`。

被否定的假设：「无光照自发光按白天读得出来定（约等于受光白色）就行」（LT1–LT4，`rejected`：只在白天成立）。

## 11. 构建与测试开关

- `build_lt.py <base_build> <out> --stage <名>`（PicodraTech）或 `--config <模型> --lt-dir <lt_masks 输出>`（配置模型）。只改 LOD0 数据文件，其它 payload 文件原样复制；
  基底构建是 `build_mod.py` 的输出（PicodraTech 现在是 v2 那一次）。阶段 `t1 / t1c / t1n / b / a / a0 / a2 / chs / bt / t2… / lt1–lt4` 就是 §3 的对照表；
  每个阶段都能重建，所以旧阶段的构建可以删。
- 编译：`fxc /T ps_5_0 /E main /O3 /DTWOSIDED=… /DDISCARDS=… /DINSTANCED=…` 加阶段的宏，LT4 再加 `/I <karin_lt_table.hlsli 所在目录>`。
- `--define NAME=VALUE`（默认全关）：
  - `KARIN_EM_AB` = 1：每 6 秒在旧 LT4 / 拆分 / 拆分 ÷ 3 之间切换；= 2：4 档、每档 ÷ 2^n；= 3：8 档、每档 ÷ 3^n（§10 的扫描）。
  - `KARIN_EXPDIAG`：每 1.5 秒轮换显示 `globalLightingScale` 的四个分量和太阳亮度：脚下的颜色表示是哪个值，值按 round((log2|v| + 32) × 4) 编码成 8 位，
    每一位画在离根部不同高度的一条带上（亮 = 1），分隔线变白表示负数。从一张截图就能读出常量值。
  - `KARIN_DIAG`（T 系列诊断层）、`KEEP_ALL_SLOTS`（反射与原版一致的 T1C / T1N）。
- 贴图：Mask0 用 `BC7_UNORM` + `-sepalpha`（A 装的是数据）；带 alpha 的漫反射用 `BC7_UNORM_SRGB` + `-sepalpha`，镂空变体不用 `-keepcoverage`。

## 12. 离线验证

- `aco_dxbc.py`：`dump`（每个 DXBC blob → `.dxbc` + 反汇编）、`sigcheck`（替换的 PS 必须能和原版 VS、RT 链接）、`checksum`（DXBC 校验和，在 288 个原版 blob 上核对过）。
- `aco_dxbc_emu.py compare`：一个小型 SM5 解释器，在同一组随机插值量 / 常量 / texel 上跑原版和替换的 PS，逐位比较 o0–o4 和 discard 决策；
  支持 instanced（`ld` buffer / structured、InstanceID）、立即常量缓冲、`imul`、`sincos`、纹理 `ld`。
  **12-15 晚之前，两边 PS 采样到的纹理值都是垃圾**：之前的「位精确」成立但很弱。修好后：`KARIN_LT=0` 的构建对全部 12 个 PS 位精确（o0–o4 和 discard）；
  LT 构建在 8 个变体 × 300 个随机输入上有限、在范围内。
- 回读：重新解包 LOD0 核对引用（§2）；`build_lt.py` 日志里 `replacing 12 G-buffer PS` 和 `MaterialTemplateHash -> 0x4B4152494E4C54xx`。

## 13. 被否定 / 被取代的假设

| 假设 | 结果 | 依据 |
| --- | --- | --- |
| 用 PE（自带 7 个槽和自发光）当基底 | `rejected` | PE 一驻留就崩（§3） |
| 内嵌私有模板本身会崩（12-13，B 之后） | `rejected` | P8 能跑；B 崩是因为它是 PE |
| A 的品红是 PE 的自发光渐变造成的 | `rejected` | A0（Emissive Mult 0）还是品红；是模板没驻留 |
| 只换非 instanced 的 8 个 PS 就够 | `rejected` | T2 / T2b 没变化，T2c 才生效 |
| T2b 没变化是因为模板哈希 | 被取代 | 真正原因是 instanced 排列；自己的哈希保留，必要性未证 |
| UCodeHash 是 CRC32 | `rejected` | 414 / 414 个原版 blob 是 MurmurHash3_x86_32 |
| 流光条带存 sRGB 字节 | `rejected` | 远处暗约 7 倍 |
| 无光照自发光按白天可读来定 | `rejected` | 暗处过曝、压低曝光（用户实机） |
| UnendingFlame 没有 unitypackage（v1 用估计值） | 被取代 | 包一直在，只是同步晚到；v1.1 用真实参数（[案例](cases/KARIN_UNENDINGFLAME.md)） |

## 14. 未观察 / 未决

- PicodraTech v3 的发光在白天没有复看；用户对 v3 的发光没有评价。
- Emission 2nd 的图案（左袜电路以外）只在夜里明显，还没看过。
- WatchCat 的 rim-UV 发光：颜色看过；滚动和闪烁没有单独确认。
- 卡通明暗只按太阳弯法线；夜里、局部光下没有专门检查。
- 头发在源模型里没有 matcap；描边没做。
- 自己的 `MaterialTemplateHash` 是否必要、PE 为什么崩，都没有查清。
- UnendingFlame v1.1 的 lilToon 参数没有进游戏。
- DLC 区域、过场、照相模式下的外观都没看过。

## 15. 最小复现检查

1. 离线：LT 构建的日志有 `replacing 12 G-buffer PS`；用 `KARIN_LT=0` 编出的替换 PS 和原版逐个 `aco_dxbc_emu.py compare`，全部位精确；
   LT 构建的 PS 在随机输入上 0 个坏值、o4 ≤ 0.001。
2. 实机：先装一个诊断构建（反照率加明显的色调）。只换非 instanced 的 PS 时看不到变化、12 个都换才看到，就说明当前 build 的玩家仍走 instanced 排列。
3. 曝光：`--define KARIN_EM_AB=3` 构建，在最暗的可达室内每 3 秒截一张，按脚下颜色对应档位，选「线条清楚、环境亮度变化 < 10 %」的那档；再到白天户外看一次。
4. 抖动渐隐：近景和远景看袜口有没有硬边、下面的皮肤是否可见。
