# 角色替换：方法

本文按阶段写 Karin（源模型 `karin_D7-E4-04`）替换 Duncan Walpole 服装时用到的方法。数值都是这个案例的
`case-derived` 值，资源 ID 和偏移是 `build-sensitive`（build 见 [格式研究](FORMAT_RESEARCH.md) §1）。
版本先后和实机结果见 [案例](cases/KARIN_DUNCAN.md)，按症状查见 [排障手册](TROUBLESHOOTING.md)。
命令里的 `scripts\` 是私有项目的脚本，不随本库发布，职责见 [工具链](TOOLCHAIN.md) §3；尖括号是占位路径。

## 1. 输入锁定

- 源 `.blend`、`.fbx` 和参考 mod 文件都不原地修改。工具需要可写输入时拷进工作区；原件不改名、不规范化。
- 每个二进制转换步骤前后都记 SHA-256。
- 只保留一个规范的 Blender 工作文件；做破坏性的网格、UV、材质、骨架改动之前先存检查点。
- 源的不可变检查点用原子的逐字节复制，不在 Blender 里另存。同时把 blend 里打包的 PNG 原字节导出，
  以完整 SHA-256 命名；然后在新的 Blender 进程里重新打开校验：

  ```powershell
  & '<steam-library>\steamapps\common\Blender\blender.exe' `
    --factory-startup --background --disable-autoexec `
    --python scripts\stage_source_blend.py -- `
    --source karin_D7-E4-04.blend

  & '<steam-library>\steamapps\common\Blender\blender.exe' `
    --factory-startup --background --disable-autoexec `
    --python scripts\stage_source_blend.py -- --verify-only
  ```

- 检查点按阶段分：源审计、参考提取、拓扑与材质、目标绑定、游戏资源、最终 Forge。每个目录的
  `MANIFEST.sha256` 只在文件被所属程序正常关闭之后生成。
- 续作时先读状态记录和最新报告；重新哈希源模型、FBX、参考 Forge 并与记录对比，然后才跑转换器。
  未验收的候选放候选目录，只有实机验收过的才进发布目录。新钉住的工具版本、下载来源、哈希和格式发现随手记下。
  工具重开不了自己的输出、或者脚本报告不能被独立解析时，不晋级。基础检查：

  ```powershell
  python scripts\validate_workspace.py
  python scripts\check_input_handoff.py
  ```

- 开工时清点所有输入的大小、时间戳和 SHA-256，读参考 mod 的说明和发布页，确认目标 PC 版已安装并记下 build。
- 游戏 build：记 AppID、BuildID / TargetBuildID 和 EXE、boot、patch_01 的指纹。Steam 在项目期间更新过两次，
  所以每次提取原资源、注入、启动测试之前都要重新清点。

「完整模型」的意思：源里所有有意可见的网格和材质区域都要保留，除非渲染对比证明它是隐藏的重复面或内部面。
附件骨不被目标支持，是重定向 / 重刷权重的问题，不是删几何的理由。

## 2. 参考资源

参考 mod 是 Kamzik123 的 [Carl Johnson Playable 1.0](https://www.nexusmods.com/assassinscreedblackflagresynced/mods/121)。
它用一个 `DataPC_boot_patch_02.forge` 替换 Duncan 的服装：两个 Mesh、一个 Material、三张 TextureMap，
外加 boot 补丁链的元数据（结构见 [格式研究](FORMAT_RESEARCH.md) §2–§6）。

1. 只对工作区里的一次性副本跑 `extract_forge_v50_bms.py`；脚本拒绝直接读参考 mod 原件。Forge Injector 的
   输出只作背景参考，不能独立证明这个 field-4 patch 的内容。
2. 导出所有资源和一份机读清单：资源 ID、类型、存储大小、解码大小、BMS 块、校验数据。
3. 认出 Duncan 服装的 Mesh LOD、Skeleton / 骨调色板、Material、TextureSet / TextureMap、
   EntityBuilder / BuildTable 链接，以及 5 个 boot 补丁元数据资源。
4. 用 `parse_bfr_reference_meshes.py` 解析目标 Mesh，在 Blender 里导入它生成的 GLB。被引用的贴图各导出一份
   无损可编辑文件，再留一份带 GPU 格式元数据的数据副本。
5. 原样重打包一次，对比资源表和解码资源。整文件逐字节一致最好；偏移 / 顺序合法变化时不强求。

验收：每个参考资源都有 ID / 类型映射；原样重建能打开并通过校验；目标 GLB 在 Blender 里导入后骨架有效。

参考资源后来还有两个用处：Carl 编译后的鞋底接触面是 Karin 脚底贴地的基准（§5.4）；参考 mod 注入的
BuildTable 里的 solver 目标是找原生部件的入口（§7）。参考 mod 在服装可见性规则里显式启用了 Edward 的原生口腔，
这是后期口腔问题的根源。

## 3. 源模型审计

审计报告包括：

- 物体、网格、骨架、骨、材质、图像、动画的数量；
- 每个网格的顶点 / 边 / 三角形数，UV、颜色、自定义法线层；
- 生效的修改器、形态键、约束、非均匀变换和缩放；
- 材质到贴图的节点图、图像路径、打包状态、尺寸、通道、色彩空间、缺失文件；
- 顶点组影响数、无权重顶点、最大影响数；
- 包围盒、身高、前 / 上轴、静止姿势、面部和布料组件。

审计要能在无界面 Blender 里复现：

```powershell
& '<steam-library>\steamapps\common\Blender\blender.exe' `
  --factory-startup --background --disable-autoexec `
  --python scripts\audit_blend.py -- `
  --input karin_D7-E4-04.blend `
  --output <source_blend_audit.json> `
  --markdown <source_blend_audit.md>
```

Karin 的结果（2026-07-22）：24 个外部图像路径全部失效，但 24 个图像数据块都打包在 blend 里；没有无权重顶点，
也没有超过 4 个正权重影响的顶点。

骨分类和贴图分析：

```powershell
& '<steam-library>\steamapps\common\Blender\blender.exe' `
  --factory-startup --background --disable-autoexec `
  --python scripts\analyze_source_bones.py

python scripts\analyze_source_textures.py
```

骨分类只是准备阶段的提示，不能当成自动删骨列表。三视图预览：

```powershell
& '<steam-library>\steamapps\common\Blender\blender.exe' `
  --factory-startup --background --disable-autoexec `
  --python scripts\render_source_preview.py -- `
  --input karin_D7-E4-04.blend `
  --output-dir <source_previews>
```

之后每个拓扑、材质、绑定、LOD 检查点都要对照这三个视角看一遍。

## 4. 拓扑、材质与贴图

### 4.1 预处理

- 去掉造成穿插的隐藏 / 内部几何（先存检查点）；处理重复面、坏法线、非流形接缝、游离几何、退化三角形、
  不支持的修改器。
- 删形态键之前，把四个外观选择烘焙进网格：`Ahoge_big=1`、`Hair_tail_volume_up=1`、`Foot_OFF=1`、`Toe_OFF=1`。
  另存一个保留全部原始形态键的检查点，因为 AnvilToolkit 的预设故意不导出形态键。
- 删掉 269,199 个零权重分配，归一化权重。
- 准备好的源：10 个网格、47,052 个 Blender 顶点、88,512 个三角形、243 骨的源骨架；三视图渲染与原文件逐像素一致。
  导出成 GLB 后是两个 Mesh、59,368 个顶点记录。
- 只有目标的 primitive 数 / 材质槽布局要求时，才合并材质和图集；源 UV 兼容就保留。
- 按参考材质的约定烘焙目标 PBR 通道，保留 alpha 语义和法线图的手性 / 通道打包；贴图尺寸取 2 的幂，BC 压缩格式、mip 数、
  sRGB / 线性标志和通道排列都与目标一致。

验收：渲染和视口里没有缺贴图、坏 alpha、翻法线、重叠的重复面或不支持的节点依赖。

### 4.2 图集

两个 Mesh 共用一个 Material，所以全部材质要进一张图集。

**第一版（1.0）**：4096 × 4096 的 4×4 图集，每格 1,024 像素、间隙 24 像素，用了 11 个材质格。16 位 RGB 的无损
母版只作制作用；运行时贴图缩到 2048，带完整 12 级 mip。不要拿 8 位的拼图预览解码图当输入。图集清单就是
UV 重映射合同：编译两个 Mesh 之前，每个源面都要套用它所属材质的变换。

```powershell
python scripts\build_karin_texture_atlas.py
```

UV 原点要换算。图集偏移按底部原点记，glTF 是顶部原点：

```text
v_offset_gltf = 1 - bottom_offset - scale
```

早期直接用底部原点的偏移，采到了错误的行，包括没用的白格。证明这条换算用的是一个「源图集对照」：
保留全部 88,512 个三角形，只改 UV0 / UV1。

**第二版（W，1.1 起一直用到 1.6.1）**：2048 正方、间隙 16 像素，左下原点的 8×8 格：

| 槽 | 格矩形 `[x,y,w,h]` | 格数 |
| --- | ---: | ---: |
| Body | `[0,0,4,4]` | 16 |
| ClothB | `[4,0,4,3]` | 12 |
| ClothA | `[4,3,4,2]` | 8 |
| Face | `[4,5,2,3]` | 6 |
| Hair | `[0,4,2,4]` | 8 |
| HairTransparent | `[2,4,2,2]` | 4 |
| Costume | `[6,5,2,2]` | 4 |
| KarinAlpha | `[2,6,2,2]` | 4 |
| KarinCostume | `[6,7,1,1]` | 1 |
| Ruru（共用） | `[7,7,1,1]` | 1 |

六个主要槽占 54/64 格（84.375%），四个附件槽占 10/64。`Costume_1` 和 `Costume_Metalic` 共用 Ruru 格，
是因为它们的 diffuse / alpha 像素完全一致、运行时法线又是平的；以后要用作者法线就得拆开。

- 一律从源里打包的原始 diffuse 构建，不拿 T、U、1.2 的图集当底图。emissive 输入可以检测出来做审计，
  但实际应用数必须是 0。
- 闸门：11 个材质合同、10 个物理槽、64/64 格、检测到 2 个 emissive 源但应用 0 个、20 个按分辨率重建的格完全一致、
  两张完整图集一致、59,368 个 UV 采样点 RGB MAE 低于 18 且 alpha MAE 低于 4。

  ```powershell
  python scripts\build_karin_priority_atlas_v11.py
  python scripts\validate_karin_priority_atlas_v11.py
  ```

- mip 渗色的边界要在报告里写明，不能说「整条 mip 链都隔离」：LOD 5 是间隙小于一个 texel 的界限，LOD 6 起 UV 足迹
  可能碰到相邻槽，LOD 9 起跨槽聚合不可避免，LOD 11 是全图一个 texel。

  ```powershell
  python scripts\validate_karin_priority_atlas_mip_v11.py `
    --dds <最终 diffuse DDS> `
    --manifest <priority_atlas_manifest.json> `
    --build-state <priority_atlas_build_state.json> `
    --uv-audit <priority_atlas_uv_alpha_sampling_audit.json> `
    --report <report.json> --markdown <report.md>
  ```

- 换了图集就要重编两个 Mesh：用 T 的静止模式，带新图集清单和审计，对不可变的准备好的 GLB 重新重定向，反转绕序再编译。
  只改 UV 的闸门（`validate_candidate_w_uv_only_change.py`）只允许 `TEXCOORD_0/1` 变，要求 UV0 = UV1；位置、法线、
  切线、颜色、关节、权重、索引、拓扑、inverse bind，动态 / 影响 / precompute / 索引缓冲，以及静态流里所有非 UV 字节
  都必须逐字节不变。

### 4.3 Diffuse

源 PNG 本来就是 sRGB。`texconv` 必须同时给 `-srgbi -srgbo`；漏了 `-srgbi` 会把 sRGB 传递函数套两次，被否掉的那一版
就是这样。

```powershell
$texconv = '<texconv-may2026.exe>'
& $texconv -f BC3_UNORM_SRGB -m 0 -w 2048 -h 2048 -dx10 `
  -srgbi -srgbo -y -o <输出目录> <diffuse 图集.png>

# texconv 按源文件名命名输出。这一步只把 DX10 头里的 alpha mode 改成 0，并证明压缩数据没变。
python scripts\normalize_dds_dx10_alpha_mode.py <texconv 输出.dds> <..._alpha0.dds> --mode 0
```

### 4.4 法线与 specular

- 法线图集打包成 DirectX −Y：图集构建器把绿通道翻一次；Blender 预览时再翻一次回到 OpenGL +Y，然后才接
  Normal Map 节点；有符号 DDS 编码器不再翻。
- 有符号 BC5：法线 X / Y 转成有符号浮点，经 `R32G32_FLOAT` 中间格式，再用 `texconv -f BC5_SNORM -m 0 -dx10 -y`
  写成显式的 DX10 有符号 DDS。
- 法线强度：P 用全强度的作者法线，强烈斑驳；Q 把 XY 强度降到 0.25 并用参考 specular，仍明显斑驳；R 用 0.0，
  表面干净。原因是源的切线空间法线和 BFR 运行时的切线基不兼容（UV 量化对 Mikk 切线的影响见 §4.7）。
  强度 0 得到中性的切线空间图，光照仍来自 Mesh 顶点法线。除 1.2 观察版外，之后各版都用平坦法线（W 起沿用 W 的那张）。
- specular：1.0 起沿用参考的 16×16、5 级 mip、DXGI 84 specular，不替换。

```powershell
python scripts\build_bfr_signed_bc5_dds.py `
  --normal <karin_normal_atlas_2048.png> `
  --specular <karin_specular_atlas_2048.png> `
  --normal-strength 0.0 `
  --output-dir <dds_snorm_flat>
```

把 DDS 编成 TextureMap，再独立校验：

```powershell
python scripts\build_bfr_textures_from_dds.py `
  --diffuse <..._alpha0.dds> `
  --normal <平坦法线.dds> `
  --specular <参考 specular.dds> `
  --output <compiled 目录>

python scripts\verify_bfr_compiled_textures.py --compiled-dir <compiled 目录>
```

晋级条件：报告为 `PASS`；所有替换 mip 与归一化后的输入逐字节一致；D3D12 的行填充和放置填充全为零；提取回来的
DDS 逐字节一致；有符号通道的语义检查通过。1.0 的三资源表面包还做了描述符独立解析、D3D12 足迹重建和全部 29 个
mip 的逐一比对。

### 4.5 Alpha

- 材质上有 Alpha 插槽，不代表贴图里真有透明度：审计出的四条路由指向 RGB PNG（隐含 alpha = 1.0），包括透明头发
  材质。重建或丢弃 alpha 之前，先对照源渲染确认原意。
- `Karin_Alpha` 是软覆盖：阈值 128 时 base mip 只有约 2.19% 的 texel 通过。
- 改 compact Material 之前先从当前游戏资源确认 alpha 字段（[格式研究](FORMAT_RESEARCH.md) §6.1）。扫描只读
  Forge TOC 选中的 2,993 个顶层 Material，把同游戏的 mode-1 样例导出到工作区，不写游戏归档：

  ```powershell
  python scripts\scan_bfr_alpha_display_materials.py

  & '<steam-library>\steamapps\common\Blender\blender.exe' `
    --background --python scripts\render_karin_alpha_thresholds.py -- `
    --input <karin_source_baked.blend> `
    --alpha-audit <karin_alpha_material_compatibility.json> `
    --output-dir <karin_alpha_threshold_previews>

  python scripts\build_karin_alpha_threshold_comparison.py
  python scripts\build_bfr_alpha_test_material_candidates.py
  ```

- alpha-test 的 Material A / B / C 三个变体离线通过了解析再序列化和窄字节白名单，但实机候选序列没有采纳，只留作
  审计记录。1.0 的 Material 与参考逐字节一致，三个 TextureMap ID 也不变。以后要改 Material：起新的候选名，
  解析再序列化一致，整文件字节白名单，再完整重跑实机范围。作者原意的 alpha-test、软 alpha 的失效、深度、阴影和
  排序都还是没做的实验。

### 4.6 局部改色：U 的袜子

适用于只需要让两块 `Body.006 / ClothA_Blue` 袜子 / 护腿表面不再吃到早先「emissive 与 diffuse 取最大值合并」的情况。
UV 布局、权重、Mesh、法线、Material 和 specular 都不重建。选中的连通块 ID 是 0 和 2，来源绑定到
`karin_D7-E4-04_uv_optimized.blend` 的哈希。

```powershell
& '<steam-library>\steamapps\common\Blender\blender.exe' `
  --background karin_D7-E4-04_uv_optimized.blend `
  --python scripts\audit_sock_texture_regions.py -- `
  --output-root <sock_texture 诊断目录> `
  --object Body.006 --mask-size 512

python scripts\build_sock_diffuse_only_mask.py
python scripts\build_candidate_u_sock_diffuse_atlas.py
python scripts\validate_candidate_u_sock_diffuse_atlas.py
```

- 图集构建器从 T 的图集出发：4 倍超采样光栅化两个连通块，用硬三角形掩码，膨胀 16 个制作像素（运行时每格内 8 像素），
  RGB 从原始打包 diffuse 恢复，alpha 原样拷 T 的。
- 要求：掩码外 RGB 零变化，alpha 零变化，膨胀后的掩码与其他 ClothA 几何零重叠。2048 下改了 32,224 个 RGB 像素；
  两个连通块必须保持蓝色，近白像素比例低于校验器阈值。
- 只按 §4.3 重编 diffuse，复用 T 的平坦法线和参考 specular，再跑 `verify_bfr_compiled_textures.py` 和
  `validate_candidate_u_compiled_diffuse.py`。两个 Mesh 和法线必须与 T 逐字节一致，Material 和 specular 与参考一致；
  重建 Forge 后再用 `validate_candidate_u_delta.py` 证明一遍。

后来 W 用「纯 diffuse 图集、零 emissive 合并」从根上取代了这个局部修正（§4.2）。

### 4.7 材质实验的顺序（V 实验室）

V 是隔离的研究分支，所有探针都基于已安装的 U（SockDiffuse）。不要用 T 的 Forge 作输入，否则会悄悄丢掉袜子修正。

开始前：

1. 核对已安装、候选目录、权威提取副本三处的 U Forge 哈希一致；
2. 核对 T 的回滚备份没变；
3. 确认游戏没在运行（之后手动安装时也一样）；
4. 一次只装一个未定变量；每观察完一项，恢复 U 并重新核对哈希，再做下一类。

只读汇总闸门 `build_candidate_v_material_lab_handoff.py` 要报 `PASS_OFFLINE_LAB_READY_RUNTIME_UNTESTED` 且
`baseline_unchanged=true`。

**原生材质边界**：只对钉住的提取结果跑三个分析器，审计过的 Material、TextureSet、TextureMap 要能逐字节往返。
槽 4 是 `ZoneMap`，不要把 Karin 的自发光颜色绑上去（[格式研究](FORMAT_RESEARCH.md) §6.2）。

```powershell
python scripts\analyze_bfr_native_duncan_materials.py
python scripts\analyze_bfr_native_texture_sets.py
python scripts\reconstruct_bfr_native_emissive_dds.py
```

**多材质 Mesh**：写出器按 [格式研究](FORMAT_RESEARCH.md) §3 的结构写多 primitive：每个 primitive 一段连续的局部顶点，
三角形索引重映射为从零开始的 UInt16，`MinIndex` / `StartIndex` 累积，每个 primitive 顶点数不超过 32,767，按同样顺序
追加一条 instancing 记录、一个外部 Material 引用和一个正的 UV 密度。

```powershell
python scripts\build_bfr_meshes_from_glb.py --expect-identity --output-dir <postchange_identity>
python scripts\selftest_bfr_multimaterial_mesh.py --output-dir <final_verification>
```

两项都要通过：两个不同的 Material ID、严格往返逐字节一致、拒绝越界的局部索引、32 个 primitive 共 33,312 个顶点
（总数超过 Int16，每个 primitive 都低于有符号 Int16 上限）；旧的单 primitive 重建仍完全一致。这只证明 Mesh 序列化，
不证明 Forge 能分配新的 Material 资源（重建器做不到），也不能用它改写原生 ClusteredMesh。后来 Y 证明游戏不接受
这种多 primitive（§6.3）。

**切线空间法线**：先把 UV0 和 UV1 量化到 1/2048，再算 MikkTSpace；在切线 / 手性不连续处拆顶点；编译 Mesh；
把作者法线从搬运过来的旧 TBN 重投影到量化 UV 后的最终 Mikk TBN。编译后两个 Mesh 有 31,910 和 27,886 个顶点，
通过严格的 Mesh / MeshBone 校验。烘焙覆盖 620,082 个三角形采样、566,034 个不同 texel，重叠处一致性均值
0.9999956824，在正半球处理之前没有任何样本 Z 为负。+Y 和 −Y 两个 `BC5_SNORM` 变体都带完整 12 级 mip；
不要凭名字选符号，要实机选。实机顺序：

1. A：只换平坦法线；
2. A：同机位同光照下，只换 +Y 法线、只换 −Y 法线；
3. 需要检查通道交换时才做 +X / −X；
4. B：Mikk 拆分的 Mesh + 平坦法线，单独看几何 / TBN 的变化；
5. 最后只出一个 C（+Y）或 D（−Y）。

A 类探针只声明替换法线 `0x000000BAC7CA10DB`；B / C / D 类声明两个 Mesh 加法线。全部显式保留 SockDiffuse
`0x000000BAC7CA10DA`。离线已备好 +Y、−Y、5 个常量轴资源和 8 个基于 SockDiffuse 的 Forge 探针。

**Specular、SpecGloss、WaterFlow**：spec 的 R / G 含义未知。依次看 R-only、G-only、RG、四象限，之后才能在两个互斥的
语义图集（RG 或 GR）里选一个。法线固定后再看 `Layer0_SpecGloss` 0.0、0.25、0.5、2.0。法线和 spec 都定了，才看
`NG_WaterFlow_Intensity` 0.25 和 1.0。离线已备好 6 个 spec 图和 4 个 SpecGloss 探针，各只改一个资源；2 个 WaterFlow
探针只针对 compact Material，不能证明全局湿润行为。所有探针都要从权威路径上的 U Forge 派生，不能用哈希相同、路径不同
的副本：严格校验同时绑定输入路径、大小和哈希。

**自发光**：`scan_local_bfr_feature_templates.py` 只扫已提取的资源，原始 ASCII 或 CRC 命中只是线索。在
MaterialTemplate / 运算符的结构证明绑定、并且单变量实机探针成功之前，不打包作者的自发光图集。

V 在每个选中的行为被直接观察之前都算「实机未测」。不要把未定的法线符号、spec 通道、SpecGloss、WaterFlow、多材质分配
或自发光合进同一个初始 Forge。

**1.2 整合观察版**：V 的单变量探针建好之后，1.2 把它们一次性合进来装上。这偏离了上面的单变量规矩，不代表这些材质语义
已被接受。它只从权威的 U Forge 构建（不从游戏目录里的文件构建），替换五项：

| 资源 | 1.2 的内容 |
| --- | --- |
| Mesh0、Mesh1 | 量化 UV + Mikk 拆分（v3） |
| Material `0x000000BAC7CA10D9` | `NG_WaterFlow_Intensity=0.25`，`Layer0_SpecGloss` 保持 1.0 |
| 法线 `0x000000BAC7CA10DB` | 重投影的 DirectX −Y `BC5_SNORM` |
| specular `0x000000BAC7CA10DC` | 语义 RG（R = specular，G = gloss） |

diffuse 声明为唯一保留项（SockDiffuse）。不要整目录复制编译好的法线 / spec，那个目录里附带的 diffuse 可能是 T 的，
会把袜子修正悄悄冲掉。

```powershell
python scripts\build_karin_v12_integrated.py
python scripts\build_karin_v12_integrated.py --verify
python scripts\build_karin_v12_integrated.py --install
```

构建出错即停，要求所有 1.2 输出路径事先不存在；安装器核对包、要求游戏里是 U、查两次 `ACBlackFlag`、新建并核对 U 的备份、
在同目录写临时文件后原子替换。装完不再改发布包。计划的实机检查：固定机位的白天 / 阴影 / 夜间；干燥与雨中或近水；头发和
ClothB 的斑驳；皮肤、布料、头发、金属的高光平衡；两块袜子；骨盆 / 短裤开口；移动、攀爬、游泳、战斗、存读档。
`WaterFlow=0.25` 置信度最低，要记下它是无效、有用还是明显错。1.2 不含多材质资源和作者自发光。实机结论没有记录，之后被 W 取代。

## 5. 拟合与绑定

### 5.1 骨与 inverse bind

1. 把参考目标 GLB 导入工作场景，不改它的静止姿势、骨名 / 索引、层级和缩放。
2. 把 Karin 对齐到目标 bind 姿势和比例。导出坐标和参考 GLB 核对过之后，再应用物体变换。
3. 权重转移或重建到目标的形变骨上：最多 8 个影响，归一化，量化成和为 255 的 8 个字节。关节索引直接指向不可变的
   759 项 MeshBone 顺序（[格式研究](FORMAT_RESEARCH.md) §3）。
4. inverse bind：326 个 CRC 匹配槽写当前 Skeleton `0x000002242390EC10` 的矩阵，其余 433 个槽逐字节保留模板
   （同上 §4）。用 `validate_compiled_meshbone_authority.py` 校验。
5. 手工修正肩、肘、腕 / 手指、髋、膝、踝、颈 / 下颌、外套 / 裙状部件和装备接触处。用代表性的极限姿势检查轮廓、
   关节体积、自穿插和武器 / 跑酷的接触点。
6. 目标资源支持时才保留面部网格或辅助骨；否则有意地用刚性或头骨绑定。

验收：没有无权重顶点、无效骨引用、权重溢出、材质 / primitive 不匹配；姿势检查通过目视评审。

### 5.2 附件骨的退路

源里的附件链在目标上没有一一对应时，按顺序：

1. 有语义匹配的原生目标链就复用；
2. 头上的刚性附件、耳朵、眼睛、光环件绑到最近的目标头 / 颈骨，保留它们在源静止姿势下的变换；
3. 可变形的头发、尾巴、缎带、外套片按局部渐变重刷到已验证的头、脊柱、骨盆或四肢骨上。做不出二次运动也要保留完整轮廓；
4. 只有编译后的目标骨架接受新增的索引、并且动画测试证明变换稳定时，才保留源的辅助骨。GLB 导出成功不算证明。

### 5.3 绑定模式：从 `rigid_hybrid_pivots` 到轴向骨盆

1.0 用 `rigid_hybrid_pivots`：正面 / 四分之三 / 背面 PBR 渲染，以及肩、肘、髋、膝的三个压力姿势都通过人工评审。
直接拷贝骨滚转的版本和旧的只平移的长脖子输出都被否。

S（UV 优化版源模型 + 同一模式）出了问题：大腿根过高、短裤不完整。原因是这个模式把拟合后的 root 和两侧 UpLeg 原点
映射到了几乎同一高度，而源里 root 到 UpLeg 有 86.424 mm 的落差；于是绑在 root 上的短裤被往下拉，绑在腿上的大腿
上段被往上推。没有缺失任何顶点、三角形、alpha 或 Costume 分区。

T 改用 `rigid_hybrid_grounded_axial_pelvis`，默认不重刷 Hips / UpLeg 权重：

1. 保留全局拟合的 root 和 UpLeg 原点，源的骨盆间距和短裤轮廓不变；
2. 对 UpLeg→膝、膝→踝、踝→趾三段，各用 `A = R * (I + (s - 1) * u * u^T)`：两个端点都对上，只沿源骨轴 `u` 缩放，
   横向粗细不变；
3. 法线用 `inverse(transpose(A))` 变换；切线用 `A` 变换后对最终法线正交化；
4. 索引、关节顺序、关节分配、权重、颜色、UV0 / UV1 和 inverse bind 都不变。绕序只在下游的派生件里反转。

离线阈值：

- root 到 UpLeg 的源间距保持在 2 mm 内；
- 大腿上段 / 过渡区相对全局源的中位偏移不超过 5 mm；
- 膝、踝、趾端点误差不超过 `1e-6` m；
- 固定世界坐标下的鞋底最低点与 S 相差不超过 5 mm；
- 下肢的稳健边（源 / 静止边长至少 1 mm）：静态 p95 不超过 1.10，离群不超过 150，相邻位移跳变 p95 不超过 5.2 mm；
- 法线 / 切线有限、在数值容差内是单位长度且互相正交；
- 保留静止的正面 / 四分之三 / 背面，以及 knee45、组合、纯屈髋 55°、纯外展 55° 的渲染做对比。

T 的结果：静态稳健 p95 / 离群为 1.09569 / 122；固定世界鞋底差 −2.124 mm；稳健姿势 p99 屈髋 55° 为 1.4151、外展 55°
为 1.2466。全边 / 亚毫米边的比值照记，但不当通过指标，因为接近零长度的静止边会让比值不稳定。被否的方案：
grounded-rigid（1.23459 / 1530），以及五个分布式贴地原型（最好的也有 503 个离群）。

外展 55° 的边审计不支持实机前重写权重：四个候选的逐顶点目标权重字节等价；T 和 grounded-rigid 在稳健的前 1% 边里有
99.25% 重合、前 0.1% 里 97.01% 重合；长尾集中在源 `Body` 和 `ClothA_Blue` 的腰中部和大腿内侧。原始导入的全边 p99
3.9956 只是亚毫米边精度的诊断记录，不说明轴向缩放让权重退化。

离线通过不等于实机通过。目标的 Hips / UpLeg 枢轴与拟合源仍差约 44.947 / 60.027 mm，小腿 / 脚的轴向缩放约
1.09345 / 1.07017，个别极端边仍在。需要局部重刷时从轴向 GLB 派生，不要把旧的 hipsfix `motion_guard` GLB 用到这个
候选上。构建只在受保护的 T 配置里生成，不覆盖 S、R、1.0 发布或游戏目录：

```powershell
python scripts\build_v11_downstream.py --candidate-profile t --self-test
python scripts\build_v11_downstream.py --candidate-profile t --plan --through release
python scripts\build_v11_downstream.py --candidate-profile t --execute --through release `
  --release-timestamp 2026-07-24T06:00:00+00:00
```

### 5.4 脚底贴地

T / W 的静止最低点比 R / S 低。W 实机里鞋底轻微入地。

**X 的做法（被否）**：`groundDelta = 0.002123795449733734 m`，来自 W / T 的最低 Y −82.070983946 mm 与 R / S 的
−79.947188497 mm 之差，只加在源 ClothA / ClothB 分段上：

```text
deltaY = groundDelta
       * smoothstep(0.50, 0.95, FootWeight)
       * (1 - smoothstep(-0.050, 0.030, y))
```

`FootWeight` 是对应一侧 Foot / FootThumb 影响之和。编译后只有量化位置 Y 变了：Mesh0 1,896 个顶点、Mesh1 317 个；
Mesh0 的最低量化码从 −1345 回到 R / S 的 −1310。闸门：稳健局部边比 ≥ 0.95，相邻位移跳变 ≤ 1.0 mm，面法线最大变化
< 2°。UV、法线、切线、颜色、关节、权重、IBM、拓扑、索引与 W 一致，静态流的非位置字节和影响 / precompute / 索引缓冲
也与 W 一致。实机脚仍入地：这个修正对齐的是 R / S 的历史静止最低点，不是游戏鞋子的接触面。W 与 Carl 的接触面实际差约
79.69 mm，X 少抬了约 77.566745 mm。

**Y 的做法（鞋底高度经用户实机确认正确）**：以 Carl 编译后的全局鞋底接触最低点 −0.002380443739127781 m 为基准，
W 的是 −0.0820709839463234 m，取精确差：

```text
groundCorrectionY = +0.07969054020719561 m
```

- 给 ClothA / ClothB 分连通块。`maxY <= 0.160 m` 且 Foot / FootThumb 最大权重超过 0.50 的连通块算刚性鞋，整块平移这个
  常量，局部形状和顶点标架完全不变；
- 其他活动的下肢链布料：

  ```text
  deltaY = groundCorrectionY
         * smoothstep(0, 0.001, LowerChainWeight)
         * (1 - smoothstep(0.050, 0.650, y))
  ```

- 渐变区的法线用解析的逆转置更新，切线用前向的局部 Y 缩放更新，再在保持手性的前提下重新正交化；
- 不为贴地去动骨架、root、Hips、Foot / Toe 枢轴、inverse bind 或权重，也不整体平移所有顶点。

```powershell
python scripts\build_candidate_y_hybrid_footfit.py
python scripts\validate_candidate_y_hybrid_footfit.py
```

验收：全局最低点 −2.380444 mm；无翻面；没有未授权的属性变化；刚性连通块的标架完全保持。离线预览渲染未反转绕序的贴地 GLB
（不是游戏绕序的拆分 GLB）：两 Mesh、759 骨、59,368 顶点、88,512 三角形的导入合同和三个视角都非空；脚部四视角用 Carl 的
固定基准 −0.002380443737 m，要求误差在 0.5 mm 以内，实测与 Carl 只差 −0.000112 mm。这是静态几何闸门，不代表动画、
地形、IK 或游戏内阴影。

### 5.5 屈腿漏肤与短脖子

Z 实机暴露两个问题：屈腿姿势下两条腿都漏出皮肤，左短袜最明显；头被压扁，脖子太短，下巴反复穿进领子。

- AF：在 Z 的几何上局部修补屈腿时的袜子 / 皮肤覆盖（`sock11218_local_relief`），保持已确认的鞋底高度。Blender 姿势
  检查通过，从未单独安装。
- AI：在 AF 上做严格的「安全空间抬头」，除头 / 领的位置外与 AF 逐字节一致：
  1. 每个完整的、由 Head 驱动的连通块整体上移 40 mm；
  2. 受影响的领子组件刚性上移 24 mm（头部抬升的 0.60），头与领的相对间距净变 16 mm；
  3. 只有 Body 的颈部过渡用钉住的空间椭圆混合：`y_zero=1.470 m`、`y_full=1.560 m`、`xScale=0.080 m`、
     `zScale=0.055 m`、`zCenter=-0.008 m`，径向内 / 外 `1.1/2.4`；
  4. AF 的 UV、法线、切线、颜色、关节、权重、索引、骨架 / IBM、腿部修补、脚底高度和所有非位置属性不变。

AI 的结果：静态下巴 / 领子间隙 13.297139 mm，落在源模型的理想区间 11.9–15.4 mm 内。两套独立构建器产出逐字节相同的
GLB；没有翻面，没有新增退化三角形。两个局部领子权重变体（`0.35/0.15` 和 `0.55/0.25`）让动态穿插总数上升，被否；AI 保留
原权重。动态领子检查里 AF → AI 的碰撞对数：静止 129→0、俯仰 313→137、颈头组合 315→130、左右偏航 276→96 和 281→105。
连通块 87 在 AF 静止时就有 19 处静态穿插、AI 为 0，通用的「按自身静止归一化」比较器因此报警，尽管绝对对数只降不升
（19→0、7→4、7→5、4→4、4→4）。这个报警照记，不豁免。人工评审：头颈七个固定视角通过；屈腿两侧零严重入体采样、零入地。
以上都只是 Blender 里的验收。

构建用 Blender 自带的 Python 和 NumPy 1.24.3：

```powershell
$candidatePy = '<steam-library>\steamapps\common\Blender\4.2\python\bin\python.exe'
& $candidatePy scripts\build_candidate_ah_safe_head_lift.py
& $candidatePy scripts\validate_candidate_ah_safe_head_lift.py
& $candidatePy scripts\build_candidate_ah_safe_head_lift.py `
  --output-root <candidate_ai\strict_safe_spatial_head_lift> `
  --report <build.json> `
  --markdown <build.md>
& $candidatePy scripts\summarize_candidate_ai_head_collar_dynamic_qa.py
```

报告里带时间戳，重新构建会改变报告字节。要重建就建到新的检查点，重新钉住校验器和清单，不覆盖已验收的证据。

### 5.6 胸部

持枪容量升级后某些姿势下胸口露肤。这是蒙皮间隙问题，不是贴图问题：上胸衣物约 83.39% 跟 Spine2、16.00% 跟 Neck，
藏在下面的皮肤约 98.89% 跟 Spine2、0.94% 跟 Neck；局部静态间隙最小只有 0.303 mm。

**AK（1.5.1）**：只对被覆盖的正面 Body 权重做对齐，并做拓扑安全的向内缩进。只处理从顶点 21580 开始的正面 Body 连通块；
背面连通块和所有 ClothA 字节不变。结果：462 个位置顶点、176 个权重顶点变化，最大 `-Z` 缩进 1.797855563 mm。要求：
零翻面，新旧法线点积最小 ≥ 0.80，面积比 0.75–1.30，边长比 0.80–1.30，权重归一，拓扑、UV、法线、切线、颜色、索引和
衣物数据不变。

**chest v2**：只处理下胸带的实验方向，被 v3 取代（v3 不覆盖 v2 的文件）。

**AM chest v3（1.5.3）**：此前的缩进排除了已经穿透（`gap <= 0`）的顶点，下胸带的实际回退不到 1 mm。不透明的罩杯盖住的
Body 表面深约 10–20 mm，把整个胸部表面往里压不可行。v3 从固定的 AK GLB 出发，三步各自过闸门：

1. 深层遮罩：质心投影在任一罩杯或下胸带内侧至少 6 mm 的 1,357 个 Body 三角形改成退化三角形（遮罩涉及 860 个顶点）；
   只被这些三角形引用的 553 个顶点，用确定性的二分匹配分给 553 个不同的退化「保留三角形」（§6.5）；
2. 活动边界：129 个位置顶点最多回退 6 mm，138 个 Body 权重顶点匹配到覆盖它的衣物；
3. 下胸带稳定：255 个非接缝的下胸带顶点做稳定处理；55 个罩杯与下胸带的接缝顶点的位置、关节、权重字节完全不变。

Spine2 绕 X 的五个俯仰姿势扫描：下胸带零浅层穿越；每个罩杯只允许它那三个固定的、6 mm 封顶的边界顶点，每个姿势不超过
三个，在记录的投影间隙定义下深度不超过 2.1 mm；活动三角形零翻面；静止和姿势下的边长比闸门都通过。编译后 Body 和 ClothA
都零丢顶点。发布校验唯一的豁免是通用解析器对这 1,357 个计划内退化三角形的一刀切禁令，其余 Mesh 断言全开。

**AN chest v4（1.5.4）**：1.5.3 的截图里还能看到乳头。它们不是罩杯边界残留的三角形，而是两块独立的 Body 连通块
（各 311 顶点 / 589 三角形），在 v3 遮罩之外。v4 把这 1,178 个三角形改成退化三角形，用确定性的 622 个保留三角形分配保住
全部 31,548 个顶点的引用。这一步不改任何位置、权重、UV、法线、切线、颜色或非乳头索引。

### 5.7 布料层间距与腰带

当前 Material 里没有能单独调 Karin AO 强度的安全属性，所以 AP 保留正常阴影，只拉开实测的布料对布料距离。

- AT（属于 1.5.6）：把背部两块完整、互不相连的外层布料连通块刚性外移 6 mm，内部拓扑不变。正好 1,673 个 POSITION 顶点
  变化；拓扑、法线、切线、UV、颜色、关节、权重、材质、Body 皮肤、头发、脸都不变。代理闸门：ClothB `<5 mm` 的样本
  290→20，中位间隙 6.939→10.776 mm；当时还记了 ClothA `<5 mm` 199→60、中位 4.807→7.633 mm；零翻面，刚性块的边长 /
  面积保持。
- AU（1.5.7）：AT 把黑色腰带错当成后背 ClothA 的 AO 层。受影响的是 `ClothA_Blue` 的连通块 29（最小顶点 15,188，
  342 顶点 / 560 三角形），外移 6 mm 后在游戏姿势下掉到了白短裤后面。修复：只把这 342 个 POSITION 元素恢复成 AN 的字节，
  UV、权重、索引、法线、切线、颜色、三角形归属和图集都不变。于是 Mesh1 与 AN 逐字节一致，Mesh0 仍与 AT 一致，保留合理的
  1,331 顶点 ClothB 后层外移和 290→20 的改善。ClothA 199→60 的说法随之撤回，恢复腰带后那一对是 199→199。

## 6. LOD 与资源编译

### 6.1 Mesh 编译要求

- 和参考资源一致：单 primitive 布局、完整的 format 1 顶点语义、16 位索引、全局骨顺序、剔除包围盒、Material ID、资源身份，
  以及三角形正面约定。
- 参考 Mesh 的所有非几何字段都从解析出的模板原样保留。
- 拒绝：缺 `TANGENT`；缺第二套 UV / 颜色；缺第二套关节 / 权重；关节 CRC 顺序变了；非数字的材质名；几何超出模板剔除范围
  （除非明确评审过扩展）。
- 保留参考的绑定图：两个 Mesh 都引用 Material `0x000000BAC7CA10D9`，它直接引用三张 TextureMap。不要发明顶层 TextureSet
  或新的资源 ID。
- 每个编译出的 Mesh / Material / TextureMap 都用项目自己的解析器重新解析并对比语义报告；注入后再独立解码最终 Forge。
  AnvilToolkit 能重新打开只是补充，不算数。

### 6.2 绕序

BFR 的正面约定与 glTF 相反（[格式研究](FORMAT_RESEARCH.md) §3）。从晋级的制作 GLB 生成一个只反转每个三角形索引顺序的
派生件，法线和切线不动，再编译。绕序合同要报出与参考相同的负号。Candidate N 用反转绕序加纯品红 diffuse 在游戏里大面积
正常显示，证明黑面是绕序造成的，不是材质绑定。

```powershell
python scripts\build_karin_reversed_winding_variant.py `
  --input <制作 GLB> `
  --output <..._reversed.glb> `
  --report <winding_contract.json> `
  --expected-input-sha256 <制作 GLB 的 SHA-256>

python scripts\build_bfr_meshes_from_glb.py `
  --input <..._reversed.glb> `
  --output-dir <compiled_reversed_winding>

python scripts\parse_bfr_reference_meshes.py `
  --inputs <asset_009_00000081786E922F.compiled.bin> <asset_010_0000009611D6CEAE.compiled.bin> `
  --output-dir <strict_reparse>

python scripts\validate_compiled_meshbone_authority.py `
  --compiled <asset_009_...bin> <asset_010_...bin> `
  --report <meshbone_authority_validation.json>
```

验收：编译出的资源能解析、能再导出、引用有效，脚本化的顶点 / 骨 / 材质 / 贴图检查通过，几何法线点积与参考同号（负）。

### 6.3 只用单 primitive

Y 为了只让头发和布料不投影，把每个 Mesh 拆成两个 primitive（重复同一个 Material 和 UV 密度 8.0，第二个
`shadow_caster=false`）。离线的 59,368 个顶点记录、88,512 个有向三角形多重集、两个非空 primitive 都对得上，也没有新资源。
实机里头发和布料被拉满整个角色：第二个 primitive 的索引是局部从零开始的，靠 `min_index` 当基顶点；离线解析器按这个基顶点
重建，所以 clustered 表面检查都通过了，但游戏没有这样用，第二个 primitive 索引到了无关的顶点。

所以每个 Mesh 只用一个 primitive，即使同一 Material、同一三角形集合、离线几何检查全过也不行。这条否掉的是未经证明的
compact Mesh primitive / 索引合同，不是 Y 的贴地几何（Z 用单 primitive 编译同一几何，拉伸就消失了）。

### 6.4 位置量化与包围盒

- Y 的单 primitive 基线编译用了 `--allow-expand-extents`：

  ```powershell
  python scripts\build_bfr_meshes_from_glb.py `
    --candidate <..._hybrid_footfit_reversed.glb> `
    --output-dir <compiled_single> `
    --allow-expand-extents
  ```

- AI 起以 Z 的单 primitive Mesh 为模板编译，显式给公共位置量化系数 `--quantization-factor 2.02`，故意不加
  `--allow-expand-extents`；32 字节的局部包围盒记录与 Z 逐字节一致。2.02 是必须的，因为 AI 超出了原来 2.0 m 的位置范围；
  余量 1.552105 mm 和 8.838415 mm，分量最大误差 0.030833368 mm 和 0.030822329 mm。编译器不给这个参数时默认仍是 2.0，
  原样重建的回归测试通过。

  ```powershell
  python scripts\build_bfr_meshes_from_glb.py `
    --candidate <karin_candidate_ai_reversed_winding.glb> `
    --templates <Z 的 asset_009_00000081786E922F.compiled.bin> <Z 的 asset_010_0000009611D6CEAE.compiled.bin> `
    --output-dir <compiled> `
    --quantization-factor 2.02

  python scripts\validate_candidate_ai_runtime_meshes.py
  ```

- 之后的 AK、AM、AN 都用同样的 Z 模板、当前 Skeleton 权威和 2.02，包围盒不变。

### 6.5 退化三角形与保留顶点

要在 Karin 自己的 Mesh 里藏掉一部分面（胸部深层、乳头），做法是把三角形改成退化三角形，不删顶点。只被这些三角形引用的
顶点，要用确定性的二分匹配各分配一个退化的「保留三角形」，让编译器的顶点域保持完整（全部 31,548 个顶点仍被引用，零丢弃）。
遮罩、独占顶点、保留三角形和分配结果的哈希都钉在构建脚本里。

通用的 Mesh 审计器会拒绝退化三角形。豁免只能针对计划内的精确列表（固定的 Mesh ID、索引窗口、哈希、三角形三元组），其他任何
通用审计错误都按失败处理。原生选择器 LOD 的退化做法见 [格式研究](FORMAT_RESEARCH.md) §7。

### 6.6 阴影投射

W 实机里头发与脸、衣服与裤子之间的接触阴影过重。diffuse 只用源原图，法线是平的，COLOR_0 / COLOR_1 里也没有空间 AO。
不要靠提亮 diffuse、恢复自发光或改 SpecGloss 去掩盖阴影。各次尝试：

| 版本 | 改动 | 结果 |
| --- | --- | --- |
| X | Material `0x67`（`IsExcludedFromScreenSpaceShadows`）`00 -> 01`，589 字节进、589 字节出，只改这一个字节；保持 `ShadowCasterOpaque=1`，期望地面影子保留 | 看不出变化。Material 的不透明投射和 Mesh 投射两条路都开着，这个结果也不能单独确定该字段 |
| Y | 每个 Mesh 拆成投射 / 不投射两个 primitive。投射：Body、Face、鞋和其他非头发非布料分段；不投射：Hair、HairTransparent 和非鞋的 ClothA / ClothB 连通块 | 拉伸，见 §6.3 |
| Z / AI / AM | 单 primitive；Mesh0 投射，Mesh1 只把已有的 `shadow_caster` 改成 0（Mesh1 偏移 `0x1AB8BE`） | 后来定为已接受的阴影合同 |
| AN | 两个 Mesh 都 `shadow_caster=false` | 预期去掉头发、脸、皮肤和衣服之间的常规阴影图自阴影，代价是地面影子可能变弱 |
| AO | 在 AN 基础上 Material `0x65: 01 -> 00`、`0x67: 00 -> 01` | 角色的正常投影被破坏（`runtime-rejected`） |

AP 起恢复 Z / AI / AM 的合同，一直用到 1.6.1：Mesh `0x81786E922F` `shadow_caster=true`，Mesh `0x9611D6CEAE`
`shadow_caster=false`，Material flag12（`ShadowCasterOpaque`）= 1、flag14（`IsExcludedFromScreenSpaceShadows`）= 0，
与参考 Material 的取值相同。布料对布料的近距离阴影另用 §5.7 的刚性外移处理。X 当时备好的退路是单独试 Material
`ShadowCasterOpaque=0` 或 Mesh `ShadowCaster=false`，两者不互相组合、也不与 X 组合。

### 6.7 LOD

先做 LOD0 并编译；确认 Duncan 服装实际加载哪些资源之后，再生成低 LOD。Karin 的替换一直只有两个 Mesh。处理原生选择器时，
嵌入和外部的每一级 LOD 都要覆盖到（AK 覆盖了牙齿选择器的全部 5 级），交给用户的检查也要包括各个距离。

## 7. 隐藏原生部件

结论：要让某个原生部件只对 Karin 不显示，从服装实例的属性覆盖找起，共享的头部表和原生几何保持不动（AY，
`runtime-confirmed`）。下面的「不要做」每一条都在本项目里实机失败过。

### 7.1 先查服装自己的可见性规则

1. 打开 Karin 服装条目 `0x24EB3F06DB8` 里嵌的视觉 BuildTable，列出所有 `VisualPropertyNodeSolver` 规则的目标、属性路径和值
   （格式见 [格式研究](FORMAT_RESEARCH.md) §8.1）。
2. 本例里第 20004 列把原生口腔选择器 `0x256689B49E2` 的 `Active` 设为 `true`。AY 只把这一个 Bool 从 1 改成 0：资源大小
   9,047 字节不变，所有列 / 目标 ID、Skeleton 依赖、眼睛权重、其余 30 条规则、bundle 索引和服装条目里其余 11 个资源都不变。
   另一个被启用的原生眼球选择器 `0x1F4353D91FE` 不动。独立解码器核对唯一的载荷改动在存储条目的第 11,792 字节（资源内第
   8,990 字节），其余资源不变，重编码逐字节一致。
3. 一份涉及 1,109 条规则的大范围可见性列表草案没有部署，标为 `DISCARDED_NOT_DEPLOYED`。

```powershell
python scripts\build_candidate_ay_v161_local_mouth_switch.py
python scripts\install_candidate_ay_v161_local_mouth.py plan
python scripts\install_candidate_ay_v161_local_mouth.py install
python scripts\install_candidate_ay_v161_local_mouth.py verify
python scripts\install_candidate_ay_v161_local_mouth.py rollback   # 回到恢复后的 AU 状态
```

### 7.2 定位原生资源

1. 旧版黑旗的文件列表只能提供命名线索，Resynced 重新分配了对象 ID（[格式研究](FORMAT_RESEARCH.md) §8.4）。
2. 枚举注入的 BuildTable 里所有 `VisualPropertyNodeSolver.TargetGraphicObject`，再用选择性条目提取器从已安装的 Resynced
   `DataPC_boot.forge` 取出候选 LODSelector。
3. 解析每个 LOD Mesh，包括外部依赖。包围盒、连通块、骨和渲染预览都要与目标部件吻合。选择器里有眼睛高度的双侧球体或其他
   头部几何，就排除；不要移除整个头部或眼睛选择器。
4. 只凭截图不能定位资源；只凭几何相似或「图上可达」也不能选叶子。从根展开所有自定义选项的闭包是离线可能性图，不是运行时
   选中的行。
5. 引用链要靠解析出的行（例如 `GraphicObject / Handle`），不要按相邻 ID 推断。

### 7.3 不要做

- 把 solver 的 `TargetGraphicObject` 置零（AJ）：零是空 ClassID，不是通配符，牙齿照样显示。改这张表时也不要动保留字节
  `0x1FFA`、删列、整表置空，或碰四个 Duncan 服装选择器。
- 退化原生选择器的 LOD（AK / AM、AN、AO、AP、AU）：先后换了五批选择器，每批都确实改到了、也确实是口腔、头部或面部附件的
  几何，但都不是被服装规则启用的那个口腔。
- 置空头部主表引用 `0x227F7B610C3`（AV）：头部主表还管眼睛骨架，两只眼睛离开眼窝跑到胸前。
- 只清 dynamic-head 子树的叶子 Handle（AW）：眼睛回来了，牙齿也回来了。
- 清眼睛骨架根下 182 个 GraphicObject（AX）：那些是 NPC 共用表，NPC 头部消失，Karin 的口腔仍在。离线断言再多、面部引用
  闭包再完整，也证明不了改动只影响玩家。也不要清 key2 或 `0x228EA92F0B2` 根。
- 关掉共享 Material（例如 `0x22752155CA7`）：玩家闭包之外还有非玩家 Mesh 在用。
- 置空上层的 BuildTable、Skeleton、选择器、标签、依赖或 Material 引用。真要在 BuildTable 里压几何，只在行级的
  `GraphicObject / Handle` 叶子上做（AW 的规矩；但 AW 本身也没有藏住口腔）。

### 7.4 替换原生 LOD 几何（历史做法）

确实要替换原生几何时：镜像原生的解析拓扑，选择器连同嵌入的 LOD 作为一个顶层条目，外部 LOD 各作一个顶层条目；选择器类数据
逐字节不变，只改 clustered 索引窗口。AK 的三个顶层条目是：选择器 `0x00000244130CE35A`（类型 `0x51DC6B80`，带嵌入 Mesh
`...75F6`、`...7604`、`...7612`），Mesh `0x00000244130CE35B` 和 `0x0000024D485A75E8`（类型 `0x415D9568`）。同 ID 在
patch_01 有高优先级行时 patch_01 也要改（[格式研究](FORMAT_RESEARCH.md) §2.3）。

## 8. 打包与 Forge 写入

打包或注入成功只是结构验证。顶点布局、骨调色板、材质引用、贴图格式或预取元数据不兼容，都可能让游戏崩溃。每个发布候选都要
独立重新提取，并与请求的替换逐一比对；「写入成功」本身从不算数。

### 8.1 独立 patch_02（R–AK）

这条路在 BuildID `24326718` 下可用；`24424450` 起不能再用（[格式研究](FORMAT_RESEARCH.md) §2.3）。

- 在候选目录里建新的薄 patch Forge，不覆盖参考归档。每个候选都从不可变的参考 Forge 重建，不对已安装的 Forge 打二进制补丁。
- 重建 → 复制到一次性目录 → 独立提取 → 严格载荷校验：

  ```powershell
  python scripts\rebuild_forge_v50_patch.py `
    --input <参考 DataPC_boot_patch_02.forge 的副本> `
    --output <候选目录>\DataPC_boot_patch_02.forge `
    --report <rebuild.json> `
    --replace 0x00000081786E922F=<Mesh0> `
    --replace 0x0000009611D6CEAE=<Mesh1> `
    --replace 0x000000BAC7CA10DA=<diffuse> `
    --replace 0x000000BAC7CA10DB=<平坦法线>

  Copy-Item <候选目录>\DataPC_boot_patch_02.forge <一次性目录>\DataPC_boot_patch_02.forge

  python scripts\extract_forge_v50_bms.py <一次性目录>\DataPC_boot_patch_02.forge `
    --output-root <一次性目录>\extracted `
    --json-output <extraction.json> `
    --markdown-output <extraction.md>

  python scripts\validate_final_forge_payload.py `
    --reference-report <参考提取报告.json> `
    --final-report <extraction.json> `
    --reference-root <参考解码目录> `
    --final-root <一次性目录>\extracted `
    --replacement 0x00000081786E922F=<Mesh0> `
    --replacement 0x0000009611D6CEAE=<Mesh1> `
    --replacement 0x000000BAC7CA10DA=<diffuse> `
    --replacement 0x000000BAC7CA10DB=<平坦法线> `
    --preserve 0x000000BAC7CA10D9 `
    --preserve 0x000000BAC7CA10DC `
    --package <候选目录>\DataPC_boot_patch_02.forge `
    --rebuild-report <rebuild.json> `
    --json-output <payload.json> `
    --markdown-output <payload.md>
  ```

- 严格载荷校验把「替换了哪些、显式保留哪些、其余逐字节不变」全部绑死，并证明候选目录里的包、暂存 Forge、重建报告和独立提取
  出的资源彼此逐字节一致；它还会重新哈希源输入，证明它们没变。参考和最终的根目录要显式传：AI 第一次重建时漏了，报告少了两项
  路径绑定检查，这份报告被隔离，不能当发布证据。
- 每个候选再跑一个相对上一候选的语义差异闸门（例如 W 相对 T / U 只允许两个 Mesh 和 diffuse 不同；X 相对 W 只允许两个 Mesh 和
  Material 不同）。
- 不要只替换已有发布目录里的 Forge；改了任何东西就出新的版本目录。
- 从 AK 起，独立 Forge 只作「解码内容的离线权威」：AK 以 AI 的 Forge 为输入只替换 Body，再追加牙齿条目；AM 的 chest v3 独立
  Forge 只用于校验，不部署到 `24424450`。

### 8.2 向 boot 追加改指向（BuildID 24424450 起，AL–AY）

1. 只流式读取 Forge 头、FAT / TOC 和要改的那几个顶层 ID；钉住原版 boot 的大小和哈希。
2. 标定压缩器：用选定的原生编码参数重编码所有选中的原条目，必须逐字节复现（本作是 Mermaid level 7，
   [格式研究](FORMAT_RESEARCH.md) §2.2）。不要因为两个 Oodle DLL 都能解就用 Kraken / Normal。
3. 解码内容不变，只换容器。AL 的四个服装条目解码后与 AK 逐字节一致（包括 104 字节后缀、资源顺序和数据），只把 BMS 换成原生
   参数。新内容（如 chest v3）先在独立的离线权威 Forge 里构建和校验，再编码成 boot 条目；条目解码后要还原出与权威 Forge 相同的
   bundle 和数据，Body 和 ClothA 与编译文件逐字节一致，其余服装资源不变。
4. 规划：先只读地算出追加后完整 boot 的大小和哈希（虚拟构建）。AM 用 Python 和独立的 PowerShell 流式实现各算一次，结果一致。
   虚拟计算要能复现输入的哈希，并确认读的过程中文件身份没变。安装器常量或任何替换字节变了，就重新独立复现。
5. 同 ID 在 patch_01 有更高优先级的行时，patch_01 也要追加改指向（AP 起是 boot + patch_01 双归档事务）。
6. 部署前跑独立校验：重新编译 Mesh、解码所有新条目、确认输入权威是上一版的精确状态；校验器不读写游戏目录。
7. 换部署路径时先隔离变量：AL 第 1 阶段只放服装四行、不带任何原生牙齿覆盖，让用户的启动测试只检验容器路径。如果仍然崩溃，
   回滚 AL 去查 bundle 的语义，不再加资源；能启动，再按同样的原生参数重建牙齿链，作为单独可审的阶段部署。
8. 分阶段时用代码级开关锁住没准备好的阶段：AL 第二阶段（牙齿）的安装器设了 `COMBINED_STAGE2_TRANSACTION_READY=False`，
   要等 chest v2 条目、它的行权威和合并后的完整 boot 哈希都并入同一个原子事务才打开；一份 JSON 批准绕不过它。

### 8.3 发布包

- `build_private_release.py` 绑定 Forge、严格载荷报告、游戏清单和钉住的实机证据；出错即停，不覆盖已有的发布目录或 ZIP；生成
  确定性的五文件目录和归档。1.0 的目录正好是 `DataPC_boot_patch_02.forge`、`INSTALL_AND_ROLLBACK.md`、`RUNTIME_SCOPE.md`、
  `release_manifest.json`、`SHA256SUMS.txt`。

  ```powershell
  python scripts\build_private_release.py --self-test
  python scripts\build_private_release.py
  python scripts\build_private_release.py --verify
  ```

- 1.1（W）起是六文件；W 的发布器要求被取代的 U 版 1.1 发布已有备份，只允许六个发布文件，并证明 1.0 的目录没被改动。
- 发布清单里的状态照实写：1.0 写的是「结构通过、实机部分覆盖」（8 项观察通过、9 项未测）；1.5、1.5.1 发布时写的是
  「结构通过、实机待测」。

## 9. 安装与实机

### 9.1 安装前

- 游戏必须是关的。安装器只查 `ACBlackFlag` 进程，不杀进程；不要为了让检查通过去结束用户正在玩的会话。
- boot 事务前还要关掉 Steam 和所有 `steamwebhelper`、Ubisoft Connect / `upc` 和所有 `UplayWebCore`、Forge Injector、
  AnvilToolkit，并确认没有激活的 `DataPC_boot_patch_02.forge`。
- 核对 BuildID、EXE、patch_01 和当前 boot 都是预期的精确状态。

### 9.2 patch_02 安装器（T–AK）

- 要求游戏目录里的 Forge 是上一候选的精确哈希；进程查两次（替换前紧接着再查一次）；先建不可覆盖的逐字节备份并核对；在游戏
  目录里写临时文件，原子替换；读回核对；写 `INSTALLATION_RECORD.json`。
- 子命令：`--preflight-only`、`--install`（AI 起要加 `--execute-install`）、`--verify-installed`。
- 安装通过只说明文件完整，不是实机验收。

### 9.3 boot 事务（AL–AY）

- 持有共享的 Windows 事务互斥量，以独占（共享模式为零）的方式打开 boot（双归档时连同 patch_01）。
- 校验 BuildID、静态文件和不可变的完整原版 boot 备份；第一次时建一份不可覆盖的完整备份并哈希。
- 第一次写游戏文件之前，先保存要改的原 TOC 行、对应载荷的备份文件、基线清单和日志。
- 先追加所有新条目并 `fsync`，读回核对，再改行；只改 offset / size，ID 和类型不变；再 `fsync`；逐条读回已安装的条目，哈希整个归档。
- 改动之后任何失败（AX 起捕获任何 `BaseException`）：恢复全部原行，把归档截断回基线长度。
- 中断恢复：没有最终安装记录时，只有当持久日志和原生行都精确、每个目标行要么是完整的原生行要么是完整的计划行、文件尾是替换
  条目的精确前缀、并且把这些行归一化后能复现阶段哈希，才自动恢复；未知或写了一半的 TOC 行一律拒绝。AX 的合成测试在提交 37 行
  后注入一个撕裂的第 38 行，证明能完整恢复。
- 提交顺序：AW 先提交 6 个 patch_01 叶子行，再提交 91 个 boot 叶子行，最后恢复根行 9,163。
- 装后检查：完整 boot 哈希、patch_01 哈希、patch_02 不存在、BuildID、EXE，以及几个不该变的对照根。
- 子命令：`--plan` 或 `--preflight-only`，`--install --execute-install`，`--verify-installed`，`--rollback --execute-rollback`；
  AV 起简写为 `preflight` / `plan`、`install`、`verify`、`rollback`。

### 9.4 回滚

- patch_02 时期：关游戏，拷回上一版的备份 Forge，替换后核对精确哈希，保留旁边的安装记录。BuildID `24424450` 下旧的 1.5 Forge
  保持禁用，复制进证据目录，但它不是这个 build 的回滚点。
- boot 时期：回滚恢复保存的原行，截掉本阶段追加的尾部，结果必须等于上一阶段的精确哈希。回滚不消耗也不替换完整原版备份。部署或
  回滚之后都保持启动器关闭。

### 9.5 游戏更新之后

- BuildID `24833802` 更新了 EXE 和 patch_01，boot 没动。不要关掉旧安装器的版本检查，也不要覆盖 Steam 更新的文件。
- 写专门的恢复脚本：钉住新 build 的身份和两份历史备份清单，恢复 AW / AX 改过的 182 行 boot，只截掉已备份的追加尾，boot 回到
  精确的 AU 状态。被截掉的尾部有备份可恢复，里面只有被取代的 mod 数据。

  ```powershell
  python scripts\recover_shared_heads_build24833802.py apply
  ```

- AY 的安装器再从不可变的原版 boot 恢复此前各版改过的 21 行共享 Mesh / LODSelector 行。之后只允许四个已知的 Karin 服装行与原版
  TOC 不同；把这四行归一化后，整个原版 boot 前缀的哈希必须等于原版 boot 的哈希。这样检查的是每一个共享 boot 资源字节，而不只是
  一份选出来的头部列表。它在追加前保存 22 行基线和候选载荷，`fsync` 并读回后才提交，同时锁住两个归档，安装前后都核对 patch_01、
  EXE 和 BuildID。

### 9.6 实机

- 最低限度：启动、读档、在衣柜里选 Duncan 的服装，并保留直接证据。
- 公开或全面的结论还要测过场、跑酷、战斗、游泳、船上玩法、湿润 / 光照、远近 LOD 切换、重启。不要拿一张无关的截图推断通过。
- 只有在用户明确停测并接受记录下的残余风险时，才发「有记录的部分范围」私用版；没测的行一律保持「未测」。
- 1.0 阶段准备过一个经审计的实机输入桥，只在用户授权输入控制时使用（[工具链](TOOLCHAIN.md) §4）。从 AI / AJ 起，构建和安装
  脚本都不启动、不操作、不结束游戏，实机测试全部由用户手动做。
- 实机结果和文件校验分开记录。每版交给用户检查的内容见 [案例](cases/KARIN_DUNCAN.md) §3。
