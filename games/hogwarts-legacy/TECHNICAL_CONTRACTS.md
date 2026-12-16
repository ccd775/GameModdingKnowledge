# 技术合同

除标注外均为游戏版本 `1613387`（Steam buildid `20773316`）上的实测。§3.1–3.4（自发光、单面、槽位）测于 `2206568`（Steam buildid `26707981`，2026-12）。

## 1. 游戏与容器

- 引擎：WB 改过的 UE 4.27（工程名 `Phoenix`）。shipping exe 的段名被加固工具改过（`.ecode`、`.xpdata` 等），没有 PDB；
  `.pdata` 还能用来找函数边界。
- 资源是 IoStore：`Phoenix\Content\Paks\*.pak/.utoc/.ucas`（toc 版本 `PartitionSize`，container header `Initial`）。
- mod 放 `Phoenix\Content\Paks\~mods\`（没有就新建），三件套同名，命名沿用社区惯例 `zzz_<名字>_P`。
  游戏关闭时才能替换；同一资产路径被两个 mod 替换时只有一个生效。
- retoc 0.1.5：`to-legacy --version UE4_27 [--no-shaders] --filter <名字> <Paks目录> <输出>` 取原版资产（`--filter` 要写准确的资产名），
  `to-zen --version UE4_27 <legacy树> <out.utoc>` 打包，`verify` 校验。
- legacy 包用原版 UE 4.27 编辑器 cook（`-CookAll`，**不加** `-unversioned`）；带版本的序列化让 retoc 和 CUE4Parse 都能读。
- 游戏自带官方 mod 系统（Creator Kit 制作），本项目不用它；`~mods` 下的包照常加载（§8）。
- **版本变化（2026-12）**：游戏重装后主菜单显示 `2206568`，Steam buildid `26707981`。按 `1613387` 构建的 v1.1 包不重建也能加载；
  在它上面加了发光的 v1.2 由用户在这个版本上实机确认（`runtime-confirmed`，范围只到加载、渲染和发光，见 [案例：v1.2 自发光](cases/KARIN_ORIGINAL_EMISSIVE.md) §6）。
  §2 的格式结论没有在新版本上重新 dump 原版网格比较，只由「mod 网格照常加载渲染」间接支持（`build-sensitive`）。
- **mod 包转回 legacy**：把 mod 的三件套和游戏的 Paks 放在同一个目录里（项目用硬链接，免得复制几十 GB）再 `to-legacy`，得到导入都还原成名字的完整 legacy 树
  （原因按 IoStore 的设计推断：zen 包的导入按包 ID 记录，要基础容器才能解析）。输出里会多出同路径原版网格的 `.ubulk`（retoc 从基础 chunk 合并进来的，mod 的网格并不用它），重新打包前删掉；留着会怎样没有测。

## 2. 2025-01-30 更新后的骨骼网格格式

官方公告称这次更新改了「数据序列化 + 光追」。之后几乎所有旧网格 mod 失效（用户描述；本项目的旧版参考 mod 也要补丁后才能用）。

- `FSkelMeshRenderSection` 在 `bCastShadow` 之后多一个 uint32（值 1，推测是光追可见性）。原版 4.27 cook 的网格在每个 render section 的
  这个位置插入 `01 00 00 00`，然后修正导出表的 `SerialSize`、后续导出的 `SerialOffset` 和摘要里的 `BulkDataStartOffset`，
  游戏就能正常加载渲染（`runtime-confirmed`：用户本人在游戏里看到并验收）。CUE4Parse 已有这条规则（`GAME_HogwartsLegacy`，`FSkelMeshSection` +4）。
- 插入位置要去重：同一个包被解析两次会得到重复的 section 位置（HLMeshProbe 的 `patch` 用 `Distinct()`），否则校验失败。
- 骨影响数 ≤ 4（Creator Kit 的要求；本项目一直遵守）。旧的参考 mod 每顶点 6 个影响、渲染成灰色，
  但灰色的确定原因是材质槽为空（[排障手册](TROUBLESHOOTING.md) §2），超过 4 是否一定出问题没有单独测。
- 网格的参考姿势逐骨写成游戏的值：男 = `Biped_Skeleton`，女 = 女性网格自己的参考姿势（有 112 根骨与 `Biped_Skeleton` 不同，最多差 13 cm）。
  cook 后用 HLMeshProbe 按骨名写回 `FinalRefBonePose`（40 字节的 FTransform：四元数、平移、缩放）。不写回的效果没单独测。
- 形变目标（`UMorphTarget`）的格式与原版 4.27 相同，补丁器只需要整体平移后续导出的偏移。

## 3. 材质

- HL 的 `UMaterialInterface` 在导出末尾多一个 20 字节的 `FSHAHash`（CUE4Parse 读作 `CustomGameData`），每个材质实例都不同。
  自建的材质实例没有正确的哈希，**不新建**；借用游戏已有的材质实例（父材质 `MM_Prop`，贴图参数 D / N / MRO），
  在原贴图路径上 cook 自己的贴图来替换。
- 宿主：上衣 → 黑魔法套装上衣的材质实例（服装贴图），裤子 → 皮肤，面罩 → 脸，围巾 → 头发，帽子 → 透明图集（遮罩、双面）。
  这几个部件本身换成空模型，所以借它们的材质不会露出原样。
- 女性黑魔法套装（豪华版）没有自己的材质实例，直接用男版的 `MI_HUM_M_*DarkArtsDeluxe01*` 和贴图。只替换女性体型时，
  把原版材质实例的 legacy 包按字节克隆到游戏里没人用的 `_F` 路径，替换都等长（`Upper_M`→`Upper_F`、`HUM_M_`→`HUM_F_`），
  哈希和着色器图保持原样，贴图参数和流送数据随之指向 cook 在 `_F` 路径上的 Karin 贴图；男版的材质和贴图保持原版
  （`runtime-confirmed`，发行 v1.0 / v1.1）。
- UE 占位工程里材质实例只是占位（父材质是空的 `MM_Prop` 占位），只用来让网格的材质槽有正确的引用路径，不进包。

### 3.1 自发光：`MM_Prop` 默认排列里的两个参数（2026-12-08）

- 父材质 `MM_Prop` 不带静态开关的默认排列里有 `Emissive Map`（贴图参数）和 `Emissive Brightness`（标量参数）。证据：CUE4Parse dump 到的原版子实例里，
  有 31 个没有静态参数覆盖的 `MM_Prop` 子实例在用这两个参数；给 Karin 的宿主实例加上之后，虹膜和丝带在游戏里发光（`runtime-confirmed`，v1.2）。
- 宿主实例（黑魔法套装女版的克隆实例）本身没有静态参数覆盖，加参数不需要新的着色器。只有父材质默认排列里已有的参数才生效；
  带静态开关的实例、要打开静态开关才出现的参数都没有试过。
- **加参数 = 改实例的带标签属性**（`mi_params.py`）：`TextureParameterValues` / `ScalarParameterValues` 的每个元素是 `ParameterInfo{Name, …}`、
  `ParameterValue`、`ExpressionGUID`。新参数：复制数组的第一个元素，只改名字（名字表里没有就追加）、值和 GUID（都是定长），追加到数组末尾，
  再改数组个数、内层结构体标签的大小和数组属性标签的大小。贴图参数还要加 `Package` + `Texture2D` 两个导入，并像已有的贴图一样加进这个导出的
  serialize-before-create 预加载依赖。已有的同名参数原地改值。实例里没有对应数组时脚本不处理（没有实现整个数组的新增）。
- **尾部 20 字节的哈希不用动**：改的是它前面的属性区，v1.2 改过参数的两个实例照常渲染（`runtime-confirmed`）。所以「不新建材质实例」不等于
  「不能改材质实例」：已有实例的非静态参数可以加、可以改。
- ExpressionGUID 抄原版子实例里的值（`build-sensitive`，换版本先重新 dump）：`Emissive Map` = `F696C5AE-4EB391BD-414D8A92-4BC427B1`，
  `Emissive Brightness` = `4AD0A716-475D24BE-05B6C891-546778EB`（CUE4Parse 的四段 uint32 写法，按小端存）。填 0 能不能按名字匹配上没有测。
- 效果按「贴图 RGB × 亮度」理解：贴图里存发光颜色（虹膜 = 原贴图颜色 × 遮罩），亮度是整个实例共用的一个标量。一个实例上要有几种强度时，
  把相对强度烘进贴图（贴图值 = 目标强度 / 实例亮度 × 颜色）。这和实机观感一致，没有反编译着色器确认（`hypothesis`）。
- 发光贴图用 BC7 sRGB、不带 alpha、整套 mip。有 UE 时由 `ue_import.py` 的贴图种类 `E` cook；没有 UE 时克隆已 cook 的贴图（§3.2）。
- 帽子实例也是 `MM_Prop`（混合模式 Masked），一样接受这两个参数：SSF 变体把脸放在帽子槽，虹膜发光走它（`runtime-load-pass`，agent 主菜单截图）。
- 项目用过的亮度（`case-derived`）：虹膜 4，头上丝带 6，服装上模型自带的发光线条约 2。

### 3.2 不用 UE 做贴图：克隆已 cook 的贴图并换 mip（`tex_clone.py`）

- 模板是一张格式、尺寸、mip 数都和目标 DDS 相同的已 cook 贴图。v1.2 用 mod 自己 cook 的 2048 BC7 漫反射：脸的 `_D` 克隆成 `_E`；
  丝带的 `_E` 用 2048 的皮肤 `_D` 做模板、放在皮肤贴图旁边，由上衣实例引用（模板只看格式，和引用它的实例无关）。
- 包路径等长替换（`_D` → `_E`），所有偏移不动（和 `mi_clone.py` 同法）。
- 在 `.uexp` 里按像素格式字符串（长度前缀的 `PF_BC7` 等）定位 cooked 的 `FTexturePlatformData`：`FirstMipToSerialize`、mip 数，然后每个 mip 是
  批量数据头（flags、个数 / 大小、偏移；flags 有 `0x100` = 数据在 `.ubulk`，`0x100` 和 `0x1` 都没有 = 数据紧跟在头后面、内联在 `.uexp`；
  `0x2000` = 64 位大小）和尺寸。
  逐个 mip 原地覆盖成 DDS 的对应 mip。
- 脚本在这些情况直接停：像素格式字符串在 `.uexp` 里不唯一、`FirstMipToSerialize` 不是 0、数据放在 `.uexp` 末尾（flags `0x1`）、DDS 的尺寸 / mip 数 / 每个 mip 的字节数对不上。
- DDS：texconv `-f BC7_UNORM_SRGB -srgb -m 0`（整套 mip）。cook 出的布局、LOD 组、压缩设置都沿用模板。`invariant`（UE 4.27 的 cooked 贴图布局），
  本作 `runtime-confirmed`（v1.2）。

### 3.3 借来的实例是单面的：开放的单层片要补背面

- 实例的双面属性不是非静态参数，借用的实例改不了（`reference-inferred`：双面属于材质的基础属性，会改变着色器排列）。
- 后果（`runtime-rejected`，SSF v1.0，用户实机）：源模型里用关闭背面剔除的材质画的单层片（机械翼的光翼晶体、黑色刀片、发光点），从背后看大部分不见了。
- 处理（SSF v1.1，`offline-accepted`）：在拟合前的预处理里，逐个网格找「同一材质、面相连、带开放边」的块，复制这些面、反转绕序、把复制面的逐 loop 法线取反；
  闭合的块不动。背面剔除下每个方向只画一层，不会 z-fighting。代价是面数（SSF 的 6 个网格 +7964 面）。
- §3 开头把帽子实例记为「遮罩、双面」。如果想用它承载单层片，先读回确认它的双面属性；这个项目没有这样做（SSF 里帽子槽已经给了脸）。

### 3.4 女版可借用的 5 个实例与槽位分配

都是 `MM_Prop` 的子实例，贴图参数 D / N / MRO，加上 §3.1 的 E。按字节克隆到 `_F` 路径的那 5 个（§3 开头）：

| 实例 | Karin_Original | PicodraTech | SSF |
| --- | --- | --- | --- |
| 上衣 `MI_HUM_F_Upp_DarkArtsDeluxe01` | 服装（含头上丝带） | atlas-02：服装 A + 头上丝带 | p0 |
| 面罩 `MI_HUM_F_Mask_DarkArtsDeluxe01` | 脸 | atlas-03：服装 B | p2 / p3 / p6 各一个 2048 格 + 一格纯色发光 |
| 裤子 `MI_HUM_F_Low_DarkArtsDeluxe01` | 皮肤（空模型也用它） | atlas-00 不透明：皮肤 + 脸 | p1 |
| 围巾 `MI_HUM_F_Acc_DarkArtsDeluxe01U` | 头发 | atlas-01：头发 | p4 |
| 帽子 `MI_HUM_F_Hat_DarkArtsDeluxe01`（Masked） | 透明图集 | atlas-00 带 alpha（脸的透明层） | 4096 × 2048：p5 + 带 alpha 的 p0 |

- 源模型的图集页数多于 5 时，在预处理里把 UV 移进拼好的页（2048 格），没有贴图的纯色材质涂进它们自己的 UV 岛，
  没有贴图的发光材质把 UV 收到一格纯色的中心（[案例：PicodraTech / SSF](cases/KARIN_PICODRATECH_SSF.md) §3.2）。代价是那几页分辨率减半。
- 帽子槽上的 4096 × 2048 非正方形贴图能正常显示（`runtime-load-pass`，主菜单截图）。
- Unity 导出的法线贴图是 OpenGL 约定，换成 UE（DirectX）要翻绿通道；两个变体都这样做，实机上没有单独评价过法线（`offline-accepted`）。

## 4. 骨架

- `/Game/RiggedObjects/Characters/Biped_Skeleton`：260 根骨 + 7 根虚拟骨（运行时网格和骨架的骨数都按 +7 计）。
  原版头部网格用其中 140 根；身体部件用 105–117 根。骨架里有给布料 / 动力学用的 `dress_01..04_*`（8 个方向）、`LegDyn`、`HoodDyn`。
- **网格的每根骨都必须在它引用的骨架里。** 运行时按骨名把网格骨映射到骨架，找不到就是 -1；游戏的分层混合（按骨骼分层混合）
  拿它去查按骨架索引的权重表，读到无效数据而崩溃（`runtime-rejected` → 修复后 `runtime-confirmed`，[排障手册](TROUBLESHOOTING.md) §1）。
  编辑器里导入时会自动把缺的骨补进骨架，所以占位工程里看不出问题。
- `CopyPoseFromMesh` 直接用骨架 → 姿势的索引表，要求网格的每根骨都在它的骨架里。带动态骨的网格因此用自带骨架：
  `/Game/RiggedObjects/Characters/Human/Karin_<F|M>/SK_Karin_<F|M>_Skeleton`（游戏骨 + 95 根动态骨，无虚拟骨），随包发布。
  动画按骨名从身体复制，所以不需要游戏骨架的 GUID。
- FBX 里骨架对象必须叫 `Armature`：UE 只在根节点名字正好是 `Armature` 时把它剥掉，否则多出一根根骨。

## 5. 装备外观与角色部件

- 装备外观 `Data/GearAppearances/<槽>/DA_GA_<槽>_<NNN>_<M|F>` → `OutfitItems`（Upper / Lower / Socks / Shoes）→ 角色部件数据资产
  `DA_HUM_<M|F>_<部件>_*_Master`。部件按披风类型用 `MeshOverrides` 选网格变体（披风 A → `_Master_A`，RoyaltyRobe → `_Master_B`，B → 不换）。
- 黑魔法套装：`GA_Outfit_072`（服装）、`Back_112`（披风，`DA_HUM_*_Robe_DarkArtsDeluxe01_Master`，动画类 `ABP_Robe_ClothJoints`）、
  `Hand_003`、`Neck_011`、`Face_035`、`Head_073/074`。
- **腿部皮肤在袜子部件里。** 从 `OutfitItems` 删掉 Socks / Shoes，游戏会退回到存档肤色的光腿，穿过替换模型；
  改成让这两项的 `CharacterPiece` 指向空的裤子部件（等长修改）。
- 发型部件的 `MeshOverrides`：拉起兜帽 → 共用的 `HoodHair`，帽型 A / B → 共用的 `Kit_Up_HatA/B`，帽型 D → 空。
  替换后的头配上这些共用网格就是光头；把每个覆盖都指回 `DefaultMesh`（等长修改），不要替换共用网格（NPC 也在用）。
- 数据资产都是带标签属性（tagged property）的 legacy 包；改长度时要修属性标签的大小、导出的 `SerialSize` 和 `BulkDataStartOffset`。

## 6. 动画类与次级物理的宿主

- 没有 `AnimClass` 的角色部件用主姿势（master pose）跟随身体，网格上的 `PostProcessAnimBlueprint` **不会运行**。
- 有 `AnimClass` 的部件（披风、`*_Dynamics` 合并服装）自己跑动画实例：类里是 `CopyPoseFromMesh`（`bUseAttachedParent`）复制身体姿势，
  动力学在网格的 `*_PP` 后处理蓝图里。原版头发和裙子多数用 Chaos 布料，`dress_*` / `HoodDyn` 用单骨 AnimDynamics，模拟空间 Component。
- 注入 `AnimClass`：在部件数据资产里加 `ObjectProperty AnimClass` → import `ABP_X_C`（`/Script/Engine.AnimBlueprintGeneratedClass`），
  再把 CDO import `Default__ABP_X_C` 加进该导出的 SerializationBeforeCreate 预加载依赖。游戏接受原版 4.27 编译的动画蓝图
  （`runtime-confirmed`：v9 起物理在游戏里运行）。
- 本项目给上衣和两个发型的数据资产注入动画类；头部不注入（它跑游戏自己的面部动画）。

## 7. 面部、捏脸预设与存档

- 头部网格（`Biped_Skeleton`，140 根骨）有 144 个 FACS 风格的形变（`eye_blink_l`、`jaw_drop_mid`、`brows_up_in_l` …）。
  头部数据资产的 `FacialPoseAsset`（`SK_Young_M_Head_Master_Facial_Anim_PoseAsset`，42 个姿势：口型、眨眼、挑眉、眯眼、头 / 眼的俯仰偏转）
  输出 108 条曲线，按名字驱动形变，骨骼只动一点（下巴、牙、舌、眼几度）。替换的头只要有同名形变就能动（[表情](FACE.md)）。
- 头部数据资产只引用网格和面部姿势资产，没有 `AnimClass`；头部的动画类由角色蓝图给出，里面有按骨骼分层混合。
- 捏脸预设表 `Data/AvatarPresets/DT_AvatarPresets`（PresetType、Gender、DA、SortOrder）。女性脸型：第 1 个 = `Face001`（Emily，
  `AVA_YF_Head_Emily/SK_Young_F_Head_Emily_Master`），第 14 个 = `Face014`（Amita）。女性发型：第 8 个 = `Hair008`（`StuHair13` 低发髻），
  第 17 个 = `Hair037`（`StuHair18 PrincessLong_Bangs1`）；第 10 个是不带刘海的长直发，网格不同。男性测试存档：`FaceMale002` → `AVA_YM_Head_SC_AL`，
  `HairMale003` → `StuHair03 ShavedBob`。
- 霍格莫德发廊（`UI_BP_Salon`）只能改发型、眉毛、肤色，**脸型只能在创建角色时选**。
- 存档在 `%LOCALAPPDATA%\Hogwarts Legacy\Saved\SaveGames\<id>\`，`HL-<角色>-<槽>.sav`；`SaveGameList.sav` 列出角色和 `CharacterPresetData`。
  加一个外来存档：放成新的角色槽 `HL-0N-00.sav`；Steam 云会在启动时还原旧的 `SaveGameList.sav`，进程出现后立刻删掉它，游戏会按文件重建列表。

## 8. 崩溃报告器

- 游戏崩溃时写 `%LOCALAPPDATA%\Hogwarts Legacy\Saved\Crashes\<GUID>\`：`CrashContext.runtime-xml`（无符号的调用栈 `PCallStack`、模块表、启动后秒数）、
  `CrashUserData.json`、`Phoenix-Game-Shipping-<pid>_<时间>.dmp`（约 120 MB 的 minidump，含异常记录、寄存器、栈附近和寄存器指向的部分内存）。
  `Saved\Logs` 里没有游戏日志（只有 NGX）。
- `CrashUserData.json` 里有 `UnofficialModsPresent`（`~mods` 有包时为 `true`）和 `AnyModsInstalled` / `AnyModsActive`（官方 mod 系统）。
  弹窗里「建议卸载模组、改用官方模组」的话是按这个字段加的，**任何崩溃都会这样说**；没有发现主动检测或拦截非官方 mod 的迹象，
  `~mods` 下的包会照常加载运行。
