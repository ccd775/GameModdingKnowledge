# 技术合同

除标注外，均在 PC Steam 版（App 3159330，BuildID 24716659）上得到；数据 ID、列号、骨哈希、字节偏移都是这个 build 的（`build-sensitive`）。
「Karin 系列」指同一工程 2026-09-26 → 10-29 的 PicodraTech / UnendingFlame / Karin_Original 交付，「Rover」指女漂泊者校服（[案例](cases/ROVER_NAOE.md)）。

## 1. 版本与工具

- 游戏：`ACShadows.exe`，Steam App 3159330，BuildID 24716659。项目的发行说明写游戏内版本号 1.1.13；项目 SOP 另记「TU 1.1.11 据称是最后一个补丁」，
  两者没有核对过。Ubisoft Connect 版的文件结构据称相同，未实测。测试 PC 上的 build 没有单独记录。
- AnvilToolkit 1.3.6（第三方 GUI 程序，用户自备）经自写的 AcsHarness 无界面调用；奥德赛的 AcoHarness 就是从它分出来的，构建与调用方式见
  奥德赛开发工具（`games/assassins-creed-odyssey/DEV_TOOLING.md`） §1。影这一侧的无界面初始化（GUI 平时做的事，缺一不可）：`DataStorage.ActiveGame = Shadows`、
  `GlobalScimitarClassReader`、DirectXTex 路径、临时目录、工作目录 = 带 `Libs\` 和 `Lists\Shadows.gfl` 的 bin 目录、预加载名字表。
  AnvilToolkit 吞掉大多数异常，`ACSH_DEBUG=1` 打印 first-chance 异常。命令：`unpack-data`、`unpack-export`、`export-xml[-dir]`、`compile-xml`、`export-glb`、
  `import-glb`、`mesh-info`、`mesh-binds`、`reserialize`、`pack-data`、`make-patch-meta`、`pack-forge`、`prefetch-show` / `prefetch-edit`、`scan-refs`、`tex-info` /
  `tex-import` / `tex-export`、`reflex-xml`。
- AnvilToolkit 1.3.6 的已知缺口（`build-sensitive`，随工具版本）：
  - 写 16 位骨索引 + 8 权重的蒙皮有问题（1.3.7 修了，要登录 Nexus 下载，项目没有换）：保持 ≤ 255 根网格骨或 ≤ 4 权重，本项目两者都守；
  - `pack-forge` 写进文件头的标志是基础 forge 的值，要按 patch_02 改回（§2）；
  - 导入器写的 `LocalExtentMin/Max` 不可靠，要量包围盒就把 Mesh 导回 GLB；
  - `MeshInstancingData.MaterialType` 一律写 1（原版不透明 0、透明 2）；
  - Reflex3 读取器按幻景的格式解析，影的 Physics v5 正文会被读错（§10），物理 blob 用自写的 `reflex_raw.py`。
- 文件列表 `Shadows.gfl` 来自 Kamzik123/AnvilToolkit-Resources（Oodle v7 压缩，`acsh_forge.py gfl-dump` 解成 TSV）；类哈希 = 类名的 CRC32。
- 其它（构建机上的版本）：便携 .NET 9.0.18 运行 harness，.NET SDK 8 的 Roslyn 编译；Blender 5.0.1；mmd_tools 4.5.14（Blender 扩展，只有 PMX 准备一步用）；
  DirectXTex `texconv` 2026.5.8.1；Python 3（numpy、Pillow）。

## 2. forge v42 与启动链（`build-sensitive`）

- 启动链 `DataPC_boot.forge` → `DataPC_boot_patch_01.forge` → `DataPC_boot_patch_02.forge`（原版的链头）。**mod 是一个新文件
  `DataPC_boot_patch_03.forge`**，接在链头之后；原版文件一个都不改。安装 = 复制进游戏根目录（与 `ACShadows.exe` 同目录），卸载 = 删掉
  （Karin 系列与 Rover 全部版本都这样装，`runtime-load-pass`）。
- 同一个数据 ID 在链里出现多次时，越靠后的 forge 生效；`acsh_locate.py find <名字|十六进制 ID>` 按这个规则报出生效的那一份。名字会撞
  （`Head_F_Naoe` 既是材质也是骨架），优先用十六进制 ID。这和奥德赛「每一份副本都要替换」（奥德赛技术合同（`games/assassins-creed-odyssey/TECHNICAL_CONTRACTS.md`） §3）不同：
  影的启动链里写一份新的 patch 就够了。DLC / `DataPC_Japan*` 等其它 forge 里的对象没有逐一验证是否同样被压过。
- patch forge 的元数据：从 patch_02 取出 ID 16 / 145 / 193 / 4090 / 4088 的元数据对象，`AcsHarness make-patch-meta <目录> DataPC_boot_patch_02.forge <输出>`
  生成一个以 patch_02 为父的覆盖集（含全部 PrefetchingFileInfos 对象）和一个空的 DeletedFilesManifest 集。每换一个原版链头做一次。
- 打包：forge 目录 = 元数据文件 + `<n>_-_<名字>.data` → `AcsHarness pack-forge <目录> <out.forge>` → `acsh_forge.py fixheader <out.forge> <游戏>\DataPC_boot_patch_02.forge`。
- 数据文件：解开的目录里换文件（文件名和顺序不变），再 `pack-data <目录> <原 .data> <新 .data>`。
- 冲突：任何同样带 `DataPC_boot_patch_03.forge` 的 mod 只能装一个；Karin 系列各包与 Rover 包互斥。

## 3. prefetch 依赖（Karin 系列 diag4 起实机，`runtime-load-pass`）

- **数据文件只在「某个已加载的数据文件的 prefetch 条目列出它」时才加载**。forge 元数据里每个父 forge 有 PrefetchingFileInfos 和 PrefetchInfoOverrides：
  数据文件 ID → 依赖的数据文件 ID 列表。`AcsHarness prefetch-show` / `prefetch-edit`，`build_mod.py` 读一个 TSV 把编辑写进从 patch_02 继承来的元数据。
- 任何新的跨文件引用都要一行：宿主容器（`NaoeBody_T`）→ 供体材质所在的数据文件；改成 `ACR_Generic` 的供体 → `ACR_Generic` 模板和 FlatBlack 贴图；
  表 → 新克隆对象。**症状：整片均匀的品红色**（Karin diag1 / diag2）。
- Rover 沿用 Karin_Original 的 prefetch 表（含 Nirmala 克隆的依赖，§12）。v1.6 的空白面罩网格用面罩自己的材质，所以不需要新行。

## 4. 奈绪江的可视图与数据 ID（`build-sensitive`）

可视图：`Player_Naoe`（EntityBuilder）→ `Player_Naoe_VisualLoader` → `01_Visual_Player_Naoe` → `01_Body_Naoe`（骨架 `HumanBody_Skel_F_Naoe_Ath`）、
`02_Head_Naoe`、`04_Hair_Naoe`（HairStrands + MotionCloth）、`06_Eyebrows`、`03_Outfit_Naoe`（Armor / HeadSet / Accessories / Waist_KusarigamaSheath / Complete）、
`03_Shared_Visual`（SubmeshBitMask，按衣服隐藏身体的子网格）。BuildTable 行里的句柄是带 `Path` 的 `PointerType="Inlined"`，`acsh_crawl.py --follow BuildTable,LODSelector,…`
沿着它提取并记下引用图。

| 对象 | 数据 ID | Rover v1.8 的处理 |
| --- | --- | --- |
| `NaoeBody_T`（身体 LODSelector，`01_Body_Naoe` 列 10，107 骨调色板） | `000001FFF391AB89` | 宿主，去流式（§5） |
| 宿主容器里的 LOD2 / 3 / 4 网格 | `00000210DA31C37B` / `…C3B0` / `…C3E5` | ← Rover 的 LOD 比例 1 / 0.5 / 0.25 |
| `01_Body_Naoe` | `00000207C8110BF4` | 宿主列 + 借用视觉树的 NPC 的孪生行（§12） |
| `02_Head_Naoe` | `00000207C811E6E2` | 去掉列 5（脸 `Head_F_Asian_Naoe`）、21（眼 `Eyes_F_Naoe`）、23（牙 `NaoeBody_Teeth`）；列 8（头部骨架 `Head_F_Naoe`）保留 |
| `Head_Naoe`（过场的独特头部表，`06-Heads` → `02-HeadUniques`） | `000001F4D7536DD8` | 去掉原版脸 / 眉 / 眼（列 5 / 17 / 21），头部骨架列保持原版 |
| `03_Outfit_Naoe` | `00000207C8139404` | 去掉列 8 / 9 / 10（护甲、头饰、配饰），武器与刀鞘（列 12）保留 |
| `04_Hair_Naoe` | `00000207C812408B` | 去掉发型；列 37 的 `Naoe_HoodUp_HairCard_Skel`（物理宿主）保留 |
| `06_Eyebrows` | `00000225050E661D` | 隐藏眉毛 / 睫毛 |
| `SubmeshBitMask_01` … `_12` | `000001F2F436D325` … `…D40C` | 各加一列克隆（§12） |
| `Naoe_HoodUp_HairCard_Skel`（物理宿主） | `00000213C701C69B` | 换成生成的物理骨架（§10） |
| `Hood_Naoe_Iconic_Mask` 的 LODSelector / 容器里的 LOD1 网格 | `0000021F83DA3745` / `0000021F83DA8D27` | v1.6 起去流式 + 0.1 mm 的空网格（不是网点的原因，保留） |
| 供体材质：`Greaves_NaoeIconicSuneate_A` / `Skirt_NaoeIconicSkirt` / `Arm_L_NaoeIconicGlove` / `Dress_NaoeIconicKosode` | `2186735722113` / `2186735706061` / `2186735659022` / `2186735713815`（十进制） | Rover 的脸 / 身体 / 头发 / 上衣图集，材质改写成 `ACR_Generic`（§8） |

- 这四个「Iconic」供体只属于奈绪江，用它们现有的 ID 承载新贴图，不需要新的材质 ID。
- 全部 63 根 Karin 骨的 ID 都在身体调色板（107）和头部调色板（267）里（Karin 系列）。

## 5. 宿主 LODSelector 与表的编辑

- **宿主是身体槽**，与当前穿戴的装备 / 外观无关（用户存档里的外观不是 `Dress_Naoe_Shinobi`，所以按装备替换的路线一开始就放弃了）。
- **去流式**（`build_mod.unstream_lodselector`）：`IsStreamed = False`，StreamingHandles 置空，StreamObjectMaterials / UV0Density / BoneIDs 清空。
  流式 LODSelector 的 LOD0 / LOD1 经 StreamingHandle 加载、LOD2 才在容器的 `Object` 里；替换了网格的流式 LODSelector 什么也不画（Karin v1，`runtime-rejected`），
  去流式后每个描述都画容器里的网格（3 倍大眼球测试、diag1，`runtime-load-pass`）。去流式后描述 0–2 在 24 m 以内都画 LOD0。
- 59k 顶点的 LOD 常驻内存，只有玩家一个，项目判断可以接受（没有观察到卡顿，也没有专门测）。
- 表的编辑：导出 XML、删列或改单元格、`compile-xml`。原版 XML 重新编译逐字节相同（`SubmeshBitMask` 实测），`DialogueVisualOverridePreset` 也能逐字节往返。

## 6. 坐标系与骨 ID

| 坐标系 | 轴 |
| --- | --- |
| Blender 里（按 `blender_import_anvil_glb.py` 导入：不合并顶点、法线着色、`guess_original_bind_pose=True`、`bone_heuristic='BLENDER'`） | 前 +X、上 −Y、左 +Z（拟合、表情、姿势脚本都按这个写） |
| 原始数据 | AnvilToolkit 不做轴转换就写进 glTF；按 glTF 的 Y-up 换算，上面的 Blender 坐标系对应原始的 X 前、Y 左、Z 上（与 奥德赛技术合同（`games/assassins-creed-odyssey/TECHNICAL_CONTRACTS.md`） §6 的「影的原始坐标系」一致）。项目 SOP 的一处旁注写成「X 横向、Y 前」，与脚本实际用的轴矛盾，以脚本为准 |

- Blender → GLB（`export_yup=True`，按 AnvilToolkit 的 Blender 5.0 预设：只导出选中、带切线、全部权重、材质按十进制 Material ID 命名）还原原始坐标系，
  往返精确（`offline-accepted`）。GLB 的位置存成 1/Scale，节点缩放 = `Mesh.Scale`；`export-glb` 写出的位置要乘回网格缩放（奈绪江的是 3）。
- 骨名：已知的写可读名（`Hips`、`Spine2`、`Head`、`FB_*`），其余写十进制骨 ID；导入器把关节名映射回 CRC32 / 数字 ID，所以要保留奈绪江的骨名。
  **有名字的骨 ID = 名字的 CRC32**（`FB_Jaw_M` 1370822812、`Head` 130111906）。面部骨 `FB_*` 在各头部间共用（奈绪江的 HoodUp FBR 列出的 292 个 ID 全在弥助的头部骨架里）。
- 拟合用的骨架 GLB：`AcsHarness export-glb <out.glb> <身体网格> [<头部网格>] <身体骨架> [<头部骨架>]`。

## 7. 网格导入

- `AcsHarness import-glb <in.glb> <网格序号|名字> <out.Mesh> <目标网格 ID> [--joints 4]` 复刻 MeshViewer.ReplaceMesh 和 MeshImportOptions 的默认值：
  1 组颜色、1 组 UV、蒙皮数 = 关节数、自动缩放、影的顶点格式版本 5、超过 255 根网格骨才用宽索引。
- 输出是非簇化的 `MeshData`（`ClusteredMeshData` / MPH 为空，`KeepNonClusteredMeshData = True`），游戏里能画（2026-09-26 用 3 倍大眼球验证）。
- 一个图元 ≤ 42 根骨是文档里的典型上限（导入器报错就拆图元）；材质 = 图元，按材质名（十进制 Material ID）分。
- 网格往返几何精确（GLB 位置 = 1/Scale）。同一个 GLB 重新导入得到逐字节相同的 `.Mesh` 和 `mesh-binds` 输出（v1.7 前复核过 v9）。
- `mesh-binds <x.Mesh> <binds.json>`：每根网格骨的绑定矩阵（行向量 4×4，平移在第 4 行），物理骨架生成器用它。
- **游戏用网格自己的绑定矩阵蒙皮**：眨眼的绑定偏移在游戏里有效（Karin 合包 v2.0，用户确认），表情依赖这一点（§11）。
- 16 位索引缓冲（LOD0 56 380 个 GLB 顶点、75 980 个三角形）能画；98k 顶点、32 位索引的网格只在不渲染的宿主上试过，**能否渲染没有验证**。

## 8. 材质：`ACR_Generic`（Karin 系列起，`runtime-load-pass`）

- **奈绪江服装用的 `ACF_CHR_Customization` 不吃烘好的反照率**：它按区域遮罩（`MapOffsetBump` 槽、类型名「EmissiveMap」，RGB = 区域号）和染色板算颜色，
  每个原版纹素都在某个区域里；区域 1–6 有反照率常量和调色板索引，区域 0（黑）没有。全黑遮罩时 Karin 是一片紫色（diag1 / diag2，原因没有定：染色默认值或贴图没加载）。
- 做法：四个供体材质改写成 **`ACR_Generic`**（NPC 服装用的模板，例如 `Dress_F_Kosode_A`），同一个 ID：`acr_material.py` 以 `Dress_F_Kosode_A.Material`
  为模板，换成供体自己的材质 / 纹理组 / 漫反射 / 法线 ID；`AlphaTestValue` 128、`AlphaTestEnabled`、`TwoSided`；Layer0_Mask 留原版的
  `FlatBlack_BlackAlpha_Map`。模板实例带动态属性 **`DirtheredAlpha = 1`**（拼写原样）。
- `ACR_Generic` 实际采样：Layer0 / 1 的漫反射和法线、FlatBlack 的 Layer0_Mask，以及一个**没有名字的 TextureSelector**（DynamicProperty 哈希 2822658757 =
  MaterialTextureSet / MapType 7 / set 0）——**纹理组的第 7 槽**。`Dress_F_Kosode_A` 模板里这一槽是空的，但每个奈绪江供体纹理组在这里都放着自己服装的
  Mask1Map（`tex-info` 类型 `MapOcclusion`）。留着原版的话，供体衣服的污渍纹理（R = 污渍 0–156，G / B 变化）按那件衣服的 UV 印到新模型上：
  把护腿供体的遮罩画到 Rover 脸上的离线渲染里，嘴边有两块、脸颊有斑点。`build_textures.py --mask1 median` 把每个供体的 Mask1 换成 256² BC1 常量 =
  原版遮罩逐通道的中位数（Rover：脸 0/255/255、上衣 0/254/255、身体 11/255/255、头发 11/243/63；`case-derived`）。这一改动（v1.5）方向正确、保留，
  但**不是脸上网点的原因**：v1.5 在测试 PC 上和 v1.6 一样有网点（§9）；它在游戏里去掉了什么，没有单独看出来。区域遮罩（「EmissiveMap」）不被读。
  用 `--template acr` 的 Karin_Original 包（奈绪江 / 弥助）也带着原版 Mask1，没有重建。
- 四个供体纹理组结构相同（槽 0 / 1 / 4 / 7）；把脸换到克隆的材质 ID 上网点照样在（v1.7 前的诊断）。
- 法线贴图：原版 ACR 法线 R = X、G = Y、B = 0、A ≈ 0.9。Karin_PicodraTech 的图集已经是 Anvil 的 Y 约定（旋度测试，做法见
  奥德赛技术合同（`games/assassins-creed-odyssey/TECHNICAL_CONTRACTS.md`） §8），打成 BC7 (X, Y, 0, 230)；UnendingFlame 的要翻 G，细节法线按部位减弱
  （布 0.3、皮绳 0.35、金属 0.6，用户嫌 1.0 太凹凸）；Rover 和 Karin_Original 没有法线贴图，用共用的平法线 (128, 128, 0, 230)。

## 9. 贴图与 mip alpha（v1.8 的根因，`runtime-load-pass`：agent 在测试 PC 上实机量化）

- 漫反射：`texconv -f BC3_UNORM_SRGB -m 0 -dx10 -srgbi -srgbo`，2048²，完整 mip 链；`tex-import` 写回供体 TextureMap。**顶层的 mip 存在单独的 RawAsset 里**
  （构建目录 `raw\`），必须一起打进 forge；v1.8 相对 v1.7 只有脸的 DiffuseMap 和它的 2 个顶层 mip RawAsset 不同。
- **`-keepcoverage 0.5` 按一个因子缩放整级 mip 的 alpha**，让这一级 alpha > 0.5 的比例等于 mip 0 的。Rover 的脸部图集除了底部四分之一里的星形贴花和槽位底色，
  其它全不透明；算出的因子 < 1，于是 mip 0 是 255 的皮肤在 mip 1 / 2 / 3 / 4 / 5 起只剩 215 / 191 / 181 / 151 / 136（从 BC3 的 alpha 块解出；
  v1.0 起的每一版都这样）。身体、头发、上衣图集没有 alpha，因子 = 1，不受影响。
- **`ACR_Generic` 把 alpha < 1 画成固定屏幕格子的抖动镂空**，与 `AlphaTestValue` 128 无关：84 %–53 % 的 alpha 让脸漏掉 16–47 % 的像素，mip 越高漏得越多。
  于是近看是网点，远一点脸整体变暗（透出头内侧），嘴唇后面透出口腔成了暗椭圆。暂停菜单里的无损裁图：每 5 个像素 1 个、暗约 12 级，格向量 (1, −2) / (0, 5)，
  只在脸颊 / 下巴，同一帧里手臂的皮肤完全平滑（v1.7）。
- 修法：`build_textures.py --mip-alpha plain`（不用 `-keepcoverage`；默认 `coverage` 保持旧构建可复现）。报告逐张漫反射列出「mip 0 完全不透明的纹素在 mip 0–5 的最小 alpha」
  （`diffuse_opaque_min_alpha_mips0_5`），v1.8 四张都是 [255] × 6。
- 实机（测试 PC，v1.8 对 v1.7，同一视角）：暂停菜单脸颊的格子强度 11.6 → 0.6 级，高通 RMS 5.9 → 1.0（下巴 15.2 → 0.8 / 15.9 → 1.5；手臂参照 0.8 / 4.7）；
  黄昏游玩场景 3/4 正面没有网点、没有嘴部暗椭圆，脸部皮肤 RGB 115/81/85、同一帧大腿 116/82/86。**两版之间只有脸的漫反射 mip 变了**，所以这是一次单变量 A/B，
  因果归属可靠。
- 范围：只在一台测试 PC、一个暂停菜单视角和一个黄昏场景里量过；用户那台在游玩中看到网点的机器、其它光照 / 距离 / 画质设置下没有记录复查。
  为什么测试 PC 上只在近景 / 菜单里显眼、另一台机器在游玩中就显眼，没有查明（推测和分辨率 / 画质决定的 mip 选择有关，`hypothesis`）。
- 同一问题的影响面：Karin 系列 PicodraTech 的贴图集（脸的不透明区均值 mip 1–5 为 246 / 235 / 231 / 228 / 223，衣服、头发也有）和 UnendingFlame 的
  （243 / 240 / 243 / 253）有较轻的同类下降，项目记录称它们用的是 customization 模板，游戏里是否出现网点未验证、没有重建；Karin_Original 的干净。

## 10. 物理：Reflex3 Physics v5（`build-sensitive` 的布局）

- **宿主**：`Naoe_HoodUp_HairCard_Skel`（`04_Hair_Naoe` 列 37，奈绪江几乎每一行发型都加载它）。`make_phys_skel.py` 以原版为模板：保留它的父链副本
  （Reference … Head），从身体骨架补上 `Hips`，去掉它自己的发片骨，加入拟合生成的 `KP_*` 骨；KP 骨的局部变换 = inv(父骨绑定) · 绑定（取自 `mesh-binds`），
  所以静止姿势 = 网格绑定。一个 Reflex 集，每根非链根的 KP 骨一个 Physics v5 约束（292 字节的正文从原版头发集克隆）。
- 例外（未实测）：`04_Hair_Naoe` 的第 0、8 行（Onryo 套装第 4 行）不加载列 37，跟头饰状态有关；这些状态下物理骨架可能整个不在（`hypothesis`）。
- **blob 结构**（`reflex_raw.py`）：N 个集；集头 = magic `0x012B6441`、版本 2、reflexVersion、约束数、状态块大小、16 字节保留、状态块；约束头 = magic `0x012B3B2C`、
  id、16 字节实例 GUID、版本、LOD、sortDepth、正文大小、正文。`reflex_blob.py get|set` 在骨架 XML 和 `.bin` 之间搬。
- **状态块是必需的**（2026-10-07 查明，`invariant` 于本作）：每个原版集都带 `STAT` / `ESYS` 状态块（DEFT / STID = `0xB7B4F934`，CTID = 全部约束实例 GUID 按原始字节排序，
  WEGT = 每个 GUID 一个权重 1.0（0.0 = 关闭），SETS 每项 −1；原版即使 0 个约束也有 40–16 648 字节）。`reflex_raw.make_state` 能逐字节重建原版的状态块。
  此前的构建都写了空状态块，**一个约束都没运行**；2026-09-27 agent 从录屏读出的「物理在跑」是误读（用户看了 GIF：没有物理），那几轮的参数结论全部作废。
  修好后的第一版（Karin 合包 v1.8）用户确认物理在动。
- **Physics v5 正文偏移**（2026-09-27 解出）：+0 sortDepth、+4 LOD、+8 1.0、+12 骨 ID、+16 父骨 ID、+20 InitTransform 4×4 行（R = LocalRotation 的列约定，
  t = LocalPosition；对三个原版骨架核对过）、+84 父骨 ID、+124 useSwing、+128 重力、+132 useGravityNode、+136 gravityNode、+208 isGravityLocal、
  +236 质心距离、+240 摆动阻尼、+244 摆动的 isGravityLocal、+248 重力系数、+252 / +256 摆角下限 (x, y)、+260 / +264 摆角上限 (x, y)（弧度）、
  +268 evaluationVersion、+272 … +284 摆动轴 (x, y, z, w) = 骨在自己坐标系里指向子骨的方向（原版兜帽 (0, 0, −1)、弥助头发 (0, 1, 0)、躯干布 (1, 0, 0)；KP 骨用 −Z）。
- **参数的含义**（本作实测与原版对照，`case-derived` 的数值）：
  - 阻尼 = 每步保留的速度（越小越稳）；0.95 让双马尾一直弹，0.84–0.91 是常用范围。
  - 局部重力（`local: both`，+208 / +244）把每节拉向父骨的轴：头发、耳朵、尾巴、胸保持建模形状；布、绳、带子用世界重力。
  - 长链只模拟少数几节（`step`，或中间的节 `off`），质心约 0.2 m，像原版头发（≤ 4 个模拟节）；一串相同的短摆会互相放大，站着也抖
    （Karin 合包 v1.8 / v1.9 的用户反馈：双马尾、背后蝴蝶结站着也晃得厉害）。
  - `root: true` 连链根也模拟（1–2 节的胸、耳、耳坠）；父骨是身体骨的模拟根 sortDepth 写 0（原版 `Legwear_Naoe_Shinobi` 在小腿上的 v4 根、
    `Torso_Naoe_Peasant` 在 Spine1 上的根都是 0）。UnendingFlame 弥助 v2.5 的披风小腿段是第一个被用户确认会动的、挂在身体骨上的根约束。
  - 质心、限位都是每节自己的；参数表从上往下第一条匹配生效（模式是前缀 / 正则，`KP_Ear` 也匹配 `KP_Earring`），具体的行放前面。
- **摆角约定**（只对摆动轴 (0, 0, −1) 成立）：分量 x = 绕骨局部 X 的转角、y = 绕局部 Y，右手定则；KP 骨上（局部 Y 前、X 右、Z 上，链沿 −Z）+x 让梢部向前、
  +y 让梢部向角色的左。从原版奈绪江兜帽的发束限位推出（只许离开脸、向外张）；**x 的符号经 UnendingFlame 的披风实机确认，y 的符号没有确认**
  （Rover 的侧飘带站着沉进裙子，暗示 y 可能相反）。所以 Rover v1.1 起所有 y 限位都小且对称（±0.05–0.12），一个错的 y 符号也甩不进身体。
- **单侧限位**：一侧上限放在 0 而重力正好朝那一侧拉时，部件被钉在限位上（UnendingFlame v2.4 的披风小腿段：静止方向在竖直线后 4–9°，站着、屈膝都贴在小腿上）。
  朝身体那一侧留到量出的间隙为止（v2.5：`swing_x [−0.8, +0.1]`，+0.15 处第一次接触）。
- **没有身体碰撞**：原版用 Attachment v4 约束锚住链（兜帽 4 个、弥助头发 8 个），我们的没有也能跑。穿模只能靠单侧限位、把链挂到别的骨上（`--reparent`）、
  让一条链跟着另一条走（`--attach`，耳机线挂双马尾）、或者蒙皮（[构建流水线](BUILD_PIPELINE.md) §5）。
- **物理只在游戏时间流动时运行**：物品栏 / 装备界面里拖转模型后约 80 ms 帧差就回到静止基线（agent 实测）。画质设置不是物理不动的原因：
  用户测试机的 `effects_physicsimulation` 是 4（最高），构建机是 2，两边在状态块修好之前都没有物理。

## 11. 表情（下颌、上眼睑、眼球）

模型和推导见 奥德赛表情（`games/assassins-creed-odyssey/FACE.md`） §2–§4（绑定偏移杠杆最早就是在本作做出来的），这里只写本作的事实。

- 头部骨架列（`02_Head_Naoe` 列 8、过场表的头骨列）加载游戏共用的 `FB_*` 面部骨；表情就是把顶点蒙到这些被动画驱动的骨上，不新增骨。
- **下颌**：从源模型的 `kuchi_A` 形态键刚性拟合到 `FB_Jaw_M`（Karin：9° / 7°，解释 55 % / 43 %；Rover：6°，53 %）。Karin 系列在过场里嘴会动（用户确认）；
  Rover 对话口型没有实测。
- **上眼睑**：游戏的眼睑骨 `FB_EyelidTop_<侧>_02` 绕人类眼球的中心转，而这个中心正落在动漫模型更平的眼睛表面上，刚性蒙皮推不动眼睑（原版奈绪江 LOD0 校准：
  眼裂 9.6 mm，上眼睑绕横轴约 40° 闭合）。绑定偏移：网格绑定挪到眼后的虚拟支点（PicodraTech 杠杆 0.35 m、UnendingFlame 0.27 m），40° 时拟合 `blink_<侧>` 98.2 % / 97.3 %；
  blend 里眼睑骨摆在游戏的静止位置，导出时用 `pose_position = 'REST'`。Karin 合包 v2.0 起眨眼有效（用户确认）。
- **眼球**：虹膜顶点挂 `FB_Eyeball_<侧>`（哈希 255770710 / 4113694005），统一权重 k = 0.5、支点在虹膜中心正后方 1.4 个虹膜宽；用户反馈幅度偏小但会动（Karin 合包 v2.1）。
  **一个顶点只能挂一根偏移骨**（两根会交叉耦合杠杆），所以虹膜顶点不参与眨眼的偏移，留在眼球骨上；闭眼时眼睑仍盖住虹膜（渲染核对）。
- **Rover**：闭眼形态键里上眼睑下移约 15 mm、下眼睑上抬约 7 mm，游戏只转上眼睑；增益 1.0 时 40° 还留一条虹膜缝。`face_rig.py --lid-gain 1.5` 放大上眼睑的目标，
  让它走到下眼睑原来的位置（渲染核对）。游戏里的实际眨眼幅度没有实测。
- **被否定的做法**（`rejected`）：在附加骨架里复制 `FB_Brain_M` / `FB_EyeRoot` / `FB_EyelidTop` 并加 Orientation v3 约束、让 `KP_Lid` 跟随（`make_phys_skel --face/--head`，
  Karin 合包 v1.9）：游戏里眨眼完全没反应。2026-10-07 起不再用。
- 检查一版：`AcsHarness export-glb` 导回构建出的网格 + 离线模拟（静止误差 ≤ 0.7 mm，眼睑 40° 下移约 17 mm）。

## 12. 过场、弥助与借用玩家视觉树的 NPC（Karin 系列的合同，Rover 沿用其中奈绪江的部分）

- **奈绪江的过场**：独特头部来自 `06-Heads` → `02-HeadUniques` → `Head_Naoe`（`DataPC_boot`；行标签 159825762 = FBML 过场头部 + FBML 骨架）。
  身体槽放了新模型后，这张表只需去掉原版的脸 / 眼 / 眉，头部骨架列保持原版（过场面部动画）。Karin 系列在过场里显示正常、嘴会动（用户）。
  标签 1958371297 是藏身处的装备人台，不是过场。
- **弥助的对话过场**（Karin 系列 2026-10-08 查明；UF 弥助 v2.3 用户确认过场里是 Karin）：`DialogueVisualOverridePreset`（`Yasuke_DialogueOverridePreset`
  `000002054A29C249`、`_NoBeard` `0000021F1671870B`）在对话和过场里**按对象身份**把头部对象换成原版的「SimplifySkin」光头版本，不管它在哪个槽。
  之前三次改表、改槽、替换全部 13 个头部网格都看不到它。修法：`dialogue_override.py drop` 去掉头部条目，宿主放进 `01_Body_Yasuke` 第 1 行列 10（像奈绪江），
  头部表不放头部网格（列 5 去掉，列 8 骨架保留）。弥助的身体 `HumanBody_T` 是共用的男性身体，**不能替换**；人台 LODSelector 在玩家身上不渲染；
  `01_BodyHeight_Yasuke`（`00000205806A13E1`）把实体缩放设成 1.1（带标签的行 1.0），整体替换时改成 1.0（Karin 合包 v1.5，用户确认）；
  弥助的骨架颈 / 头高度和奈绪江相同（运行时缩放），拟合用奈绪江的比例 1.684。
- **找隐藏的替换**：`AcsHarness scan-refs <forge> <全部数据文件清单> <ID 列表>` 扫整条启动链 + `DataPC_Japan*` + DLC forge（约 10 分钟）。
  `Gameplay Settings` → `Head`（`SkeletonDestructionPartInfo`）也映射头部 LODSelector（只用于肢解）。`01_Technical_Player_*` → `02_ForceLOD0` 在某些标签下强制 LOD0。
- **借用玩家视觉树的 NPC**（2026-10-29，`offline-accepted`，未实测）：黑潮章节（`SP_FQ_Obsidian`）把 Eamon 建在 `02_Visual_Player_Yasuke` + 标签 3768901715 上、
  把 Nirmala 建在 `01_Visual_Player_Naoe` + 标签 1952741421 上，`SP_FQ_Obsidian_BuildTableDLCAddon` 只给他们加头 / 发 / 服装子表的行，
  于是我们改的身体槽、服装 / 头发 / 眉隐藏、BodyHeight 都落到他们身上（一位 mod 使用者的截图：Eamon 的头在 Karin 身上）。
  修法：`tag_twins.py` 在改过的行前插入原版行的「孪生」：过滤条件 ContainsAll[行标签 + 角色标签]，Weight 和 TaggedWeights 为 0（不会成为奈绪江 / 弥助的随机兜底），
  带上它的 DynamicResourcesPerRow；DLC 已经给该角色加行的表（`02_Head_*`、`04_Hair_Yasuke`）不做孪生，否则会压过 DLC 的行。
  行的优先级「匹配标签最多的行胜出，Weight 只在同等匹配或兜底时起作用」是从原版数据推断的（`hypothesis`）。
- **原地替换的资产要有原版克隆**：`build_mod` 的 `clones` 把原版数据文件按新 ID 重新打包（8 字节 ID 全部替换；新 ID 取未用段 `00000FCA52xxxxxx`，游戏最大约 `0000025E…`）：
  `NaoeBody_T` → `00000FCA52000001`（LOD2–4 → `…02`–`…04`，流式句柄仍指原版 LOD0 / LOD1 的数据文件）；`Naoe_HoodUp_HairCard_Skel` → `00000FCA52000011`
  （FBR `…12`），SkeletonKey 必须换成新的（2874471858 → 1658038624，骨架键每个骨架唯一）。身体子网格隐藏是按身体对象的：`clone_column.py` 给
  `SubmeshBitMask_01…12` 各加一列克隆。`verify_twins.py` 核对克隆映射回 ID 后与原版逐字节相同、孪生行权重为 0、prefetch 条目齐全。
- 商城外观也加行（`MTX_CHA_Meca`、`MTX_Yamaoka` 加 `01_Body_Naoe` 行，`MTX_Yamaoka` 加 `02_Head_Naoe` 行，`MTX_LiveProject06`、`EVT_ULC_EventCalendar` 加 `04_Hair_Naoe` 行）：
  穿着这些商城物品时原版的身体 / 头 / 发行可能胜出，没有检查。

## 13. 未解的运行时问题

- **过场里 NPC 看向主角时视线明显偏低**（Karin 系列起，Rover 的发行说明同样列为已知限制）：附加骨架里加入面部骨副本之前的版本也有，所以不是这些副本；骨架的非骨字段和原版模板相同、
  LookAt 数据全空。当时列的候选（未验证）：去掉的头部槽网格（脸 / 眼）、Karin 曾放在弥助的头部槽（视线目标可能取自头部可视对象）、弥助的 BodyHeight 1.0。
  用户把它列为可以不管的已知限制。
- **奈绪江兜帽面罩的加载路径**：表数据里唯一的路径（`03_Outfit_Naoe` 列 9 → `02_Outfit_Naoe_HeadSet` → `01_Outfit_Naoe_HeadSet_Shinobi`）已经被去掉，
  全部 23 个内容 forge 的原始扫描也没找到别的表路径，推断是运行时路径（界面预览、面罩拉起状态或行兜底）。它不是网点的原因，空网格保留；其它头饰的面罩没有处理。
- **遮脸头盔状态**：Karin 还放在弥助头部槽时（UF v2.2 以前），`02_Head_Yasuke` 里没有列 5 的行（全遮脸头盔状态）不显示角色；宿主移到身体槽之后没有复查。
  奈绪江的发行说明把遮脸头盔场景列为可能不显示，未测。
- **32 位索引的大网格**能否渲染没有验证（§7）。
