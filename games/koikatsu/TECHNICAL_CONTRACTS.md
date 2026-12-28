# 技术合同（恋活 / Koikatsu）

数值和版本是 2026-12 的快照；标 `build-sensitive` 的换整合包要重测。

## 1. 版本、插件与工具链

**游戏**：日版本体 `Koikatu.exe` / `CharaStudio.exe`，文件版本 5.6.2.10654012（Unity 5.6.2），另有 `KoikatuVR.exe`（5.6.3）。中文整合包
（`InitSettingCN.exe`、`KK_Chinese` 插件），DLC `abdata\add01`–`add56`、`studio00`–`studio10`。`abdata` 约 25 GB、`mods` 约 49 GB。
`globalgamemanagers` 的 PlayerSettings：`m_ActiveColorSpace=1`（**线性**），前向渲染，4 盏像素光。

**与制卡相关的插件**（`build-sensitive`，整合包里共 192 个）：

| 插件 | 版本 | 用途 |
| --- | --- | --- |
| BepInEx | 5.4.22.0 | 加载器 |
| KKAPI（IllusionModdingAPI） | 1.42.1.1 | 插件 API |
| BepisPlugins（Sideloader、ExtensibleSaveFormat） | r18.2 | 读 zipmod；卡的扩展数据 |
| KKABMX | 4.4.6.3 | 骨骼缩放 |
| MaterialEditor（KK_Plugins） | 3.5.0.2 | 卡里的材质覆盖 |
| ModBoneImplantor | 1.1.2 | 衣服的额外骨植到原版骨上 |
| DynamicBoneEditor | 1.0.5.1 | DynamicBone 运行时调参 |
| KK_UncensorSelector | 3.11.8.1 | 换身体；本整合包 `Default As Random = true` |
| KK_ChaAlphaMask（nakay） | — | manifest 声明的身体遮罩（§6） |
| HairAccessoryCustomizer、MoreAccessories、KK_Stiletto、Madevil 系 | 各自版本 | 第三方卡会用到 |

**本机工具链**（只用于构建，不运行游戏）：

| 工具 | 版本 / 来源 | 备注 |
| --- | --- | --- |
| Unity | 5.6.2f1，官方安装包用 7-Zip 解包，不跑安装程序 | 5.6 只认旧式授权文件 `Unity_lic.ulf`；Hub 的新授权不认，要双击 `Unity.exe` 在授权窗口登录选 Personal，之后 batchmode 能跑 |
| KoikatsuModdingTools（KMT） | IllusionMods/KoikatsuModdingTools | Unity 5.6.2f1 工程，自带 `kk_shaders.unity3d`、ModBoneImplantor / AccessoryClothes 组件存根、SB3UGS 20.3.6 和示例。工作工程用它的副本，克隆保持干净 |
| SB3UGS | v21.0.3（GitHub enimaroah/SB3Utility） | 直接读写 `.unity3d`；本项目只在研究时用到 |
| Blender | 4.3.2 + 单独的用户配置目录（VRM 扩展、KKLive 插件） | 共享的 4.2.23 在那台机器上起不来（0xC0000135）；KKLive 按 4.2 写，5.0 能跑但不优先 |
| Python | UnityPy 1.25.3、kkloader | UnityPy 离线读 bundle；kkloader 读写人物卡 |
| .NET SDK | `net35` + `Microsoft.NETFramework.ReferenceAssemblies.net35` | 编 BepInEx 插件；引用从游戏拉回的 `Managed\*.dll` |
| OpenKK-AI-Port | zhenyan-ops/OpenKK-AI-Port（GPL-3.0） | 用它的桥接插件和 MCP 服务端（§9） |

注意 CharaStudio 和本篇用的是**两份不同的** `Assembly-CSharp.dll`（`CharaStudio_Data\Managed` 和 `Koikatu_Data\Managed`），插件引用哪个要分清。

## 2. 人物卡

- 卡是 PNG：前面是封面图，后面追加 `ChaFile`（Custom 外貌、Coordinate 七套服装 `0..6`、Parameter）和 ExtendedSave 扩展数据
  （MaterialEditor、KKABMX、各插件）。
- 头型、发型、衣服、配饰、贴图都是「类别号 + 条目 ID」。来自 mod 的条目由 Sideloader 的 UniversalAutoResolver 记成 GUID + 类别 + ID，
  加载时解析到当前安装的 zipmod。**卡离不开配套 zipmod。**
- 类别号（游戏 DLL 实读）：头型 100；头发后 / 前 / 侧 / 其他 101–104；上衣 105、下装 106、胸罩 107、内裤 108、手套 109、连裤袜 110、袜子 111、
  鞋 112（室内鞋、室外鞋两个槽同属 112）；配饰 120–130（`ao_hair=121`、`ao_head=122`）；外套部件 200–212；脸 / 身体贴图层 400–433。
- `clothesKind`：0 上衣 … 6 袜子，7 = 室内鞋、8 = 室外鞋；`shoesType` 0 / 1 决定当前穿哪一双。卡的两个鞋槽可以放不同的东西，
  也可以一个是 0（光脚）。
- 卡里的 ME 数据：贴图字典、贴图 / 颜色 / 浮点覆盖、渲染器属性。ME 只改运行时材质，**不改 zipmod**。贴图字典的 ID 存卡时可能重排，
  比较时解引用后比图。
- 本项目的出卡方式：拿一张已有的卡（第三方卡去掉衣服和配饰，保留头型、滑条、ABMX、脸的 ME）作底卡，用 `card_edit.py items` 按构建产出的
  `card_items.json` 写衣服槽和配饰槽，再在 Maker 里存一次卡（生成封面）。

## 3. zipmod 与清单 CSV

- zipmod 是 zip：根目录 `manifest.xml`（GUID、名称、版本、作者、游戏，插件段如 `<ChaAlphaMask>`），清单 CSV 在
  `abdata/list/characustom/<分发号>_<名>.csv`，bundle 在 `abdata/<路径>.unity3d`。CSV 里的 `MainAB` / `ThumbAB` 写虚拟路径，不带 `abdata/`。
- CSV 为 UTF-8 BOM，前三行是类别号、分发号、原生表路径（或 0）。`MainData` 必须等于 prefab 名；`ThumbTex` 是真实 Texture2D 名。
- 上衣（105）的表多出 `NormalData,StateType,Coordinate,NotBra,Sex,OverBodyMaskAB/OverBodyMask,OverBraMaskAB/OverBraMask,…,KokanHide` 等字段，
  不能套别的类别的表头；头型（100）表要带 `ShapeAnime`（`cf_anmShapeHead_00` TextAsset），写错头会缩成零。
- 衣服用原生着色器时 `MainTex` 和 `ColorMask` 两张图要进同一个 bundle；本项目的衣服全用 lilToon，不走调色盘。
- 本项目一个角色一个 bundle、一个 zipmod，GUID `ccd775.kk.karin_<名>`；覆盖发布时保持文件名和 GUID 不变，卡不用换。
  `pack_zipmod.py` 只打包，不改内容。
- Sideloader 遇到同 GUID 多版本只加载一个；旧版要删掉，不要留在 `mods` 下的任何位置。

## 4. 骨骼、植骨与运行时重绑

- 身体层级：`p_cf_body_00/cf_j_root/cf_n_height/cf_j_hips/...`；`cf_j_*` 是主驱动骨，`cf_s_*` 是形变辅助骨，`cf_d_*` 少量保留。
  头 `cf_j_head` 和 `cf_J_FaceBase` 是不同的变换。
- 衣服 prefab 里 `cf_j_root` 与 `cf_o_root` 同级，渲染器在 `cf_o_root` 下。**加载时 KK 按骨名把衣服渲染器重绑到身体的骨上，然后删掉衣服自带的
  `cf_j_root`。** 身体上找不到的骨在运行时是 null，挂在上面的顶点被拉向世界原点；角色离原点越远，拉出的条越长，所以游戏场景里是一道道平行
  长条，Maker 里角色在原点附近几乎看不出（`invariant`）。
- uncensor 身体可能带额外骨：每只脚 8 根趾骨 `cf_j_toes0_L` … `cf_j_toes30_L`、裆部 `cf_J_Vagina_*`。UncensorSelector 开着 `Default As Random`
  且卡里没有指定身体时，进游戏会随机换成别的身体。
- 规则：**衣服渲染器只用原版骨，或用 ModBoneImplantor 植进去的骨**。原版骨清单取 KMT 示例 `example_bra.prefab` 的 `cf_j_root` 子树
  （便携包 `kkfit/kk_vanilla_bones.txt`）；读抓取权重时把清单外的骨并到最近的原版祖先（趾骨 → `cf_j_toes_L/R`，裆部 → `cf_s_waist02`）。
  `bundle_bonecheck.py` 离线检查：衣服渲染器的每根骨要么在清单里，要么由本 prefab 的 `BoneImplantProcess` 植入。
- 运行时检查：在桥接插件的 `UserData\KKChara\` 下放 `capture.request`，读回的 `runtime-structure.json` 里查 blockers（"null ordered bone"）。
- 衣服自带的骨链（外套下摆、背带、腰包）用 ModBoneImplantor 植到原版骨上（`BoneImplantProcess`：`trfSrc` 是本衣服的辅助根，`trfDst` 是实际的
  原版父骨），摆动用 `DynamicBone` 组件。配饰用 `N_move` 子树里自己的骨，不植骨，不受上面的限制。
- 每个顶点最多 4 个骨权重；bundle 里的 `bones[]`、`bindposes[]`、顶点骨索引是一体的，不能各改各的。
- 单位是米。Blender → Unity 的坐标换算 u = (−bx, bz, −by) 是镜像，导出三角形要反绕（[构建流水线](BUILD_PIPELINE.md) §2）。

## 5. 衣服与配饰 prefab

- 衣服：`ChaClothesComponent`，正常状态渲染器进 `rendNormal01`，半脱进 `rendNormal02`（同一个 Maker 条目）。`objOpt01/02` 为空时 KK_ChaAlphaMask
  不比对 `ObjOpt`。连裤袜 `KokanHide=1`。本项目没有做半脱。
- 衣服型配饰：`ChaAccessoryClothes`，像衣服一样跟身体蒙皮（第三方样例里用来放额外的衣服件）。
- 普通配饰：`ChaAccessoryComponent`，`N_move` 是游戏的挂接 / 调整节点，可挂多条 DynamicBone。`useColor01–03` 要设为 0，否则游戏用调色盘覆盖材质的
  `_Color`。KMT 的组件存根在编辑器里 Awake 时会改 `_Color*`，所以 prefab 先以非激活状态建，材质参数最后再写一遍。
- 本项目的拆法（`case-derived`）：上衣一个槽放紧身衣 + 外套 + 背带 + 臂带 + 胸牌（一个 prefab、多块网格），手套、袜子、鞋各自的槽；头发、尾巴、
  耳机、刀等做成配饰（`ao_head` / `ao_hair` / 腰部），头发和尾巴的骨链挂 DynamicBone。
- 配饰的挂点（`a_n_*`）带着体型滑条的缩放：本卡 `a_n_waist` 在 `cf_s_waist01` 下，世界缩放 0.797 / 0.888 / 0.986，其中 0.888 是 `cf_n_height` 的
  身高缩放（`build-sensitive`，随卡的体型滑条变）。第三方卡在挂点的局部空间里建配饰，游戏里自然被滑条拉伸；本项目的构建把根空间里的结果用
  挂点世界矩阵的逆写进局部空间，所以这张卡的静止姿态就是构建算出来的样子，滑条改了才会再变形。要和第三方配饰比尺寸，先把它乘上挂点的世界矩阵。
- DynamicBone 参数（`damping, elasticity, stiffness, inert, radius, gravity`）在配置里按骨链名前缀给；VRM SpringBone 没有一对一换算，
  要在 Maker / Studio 里摆、停、转身实测。本项目的数值没有单独做过手感验收。

## 6. 身体遮罩与鞋槽

衣服是贴着抓取那具身体推出来的；换一具身体，裆部、脚的形状会变，皮肤从紧身衣、鞋头里顶出来。不继续外推衣服，而是把身体上被衣服盖住的区域隐藏。

- **上衣**：原生列表字段 `OverBodyMaskAB/OverBodyMask`。贴图 R 通道是正常状态的可见度，**黑色隐藏、白色保留**；G/B/A（半脱等）没有半脱件时全白。
  贴图作为具名资源打进角色 bundle，KK 按名字加载。
- **其他槽**：KK_ChaAlphaMask 插件，manifest 里写
  `<ChaAlphaMask><mask><category>…</category><id>…</id><abPath>bundle</abPath><abBodyMaskName>贴图名</abBodyMaskName></mask></ChaAlphaMask>`，
  贴图同样打进角色 bundle。**极性相反：白色隐藏**；R/G/B 依次对应状态 0/1/2。
- KK_ChaAlphaMask 的行为（读插件 IL 得知；`ilspycmd` 起不来时用便携包的 `cildump.py`）：
  - 只在高模角色上生效（Maker 是高模）。
  - 鞋的遮罩按当前鞋型取槽：kind 7 = 室内鞋（`shoesType` 0），kind 8 = 室外鞋（1）。本项目的卡两个鞋槽放同一双鞋。
  - 遮罩按 manifest 的 GUID + 类别 + ID 经 UAR 换成本地槽号匹配。
  - 合成在一张 8 槽的 RenderTexture 里做，再设给身体材质的 `_AlphaMask`。
  - 插件在游戏启动时注册，改了 manifest 要重启游戏。
  - Madevil PlusPack 的「ChaAlphaMask」窗口只管每张卡自己导入的遮罩；它显示空缩略图不代表 manifest 遮罩没生效。
  - 调试：`BepInEx\config\nakay.kk.ChaAlphaMask.cfg` 的 `Mask Texture Debug` 改成 true 再启动，身体旁边出现一块放大的合成遮罩
    （黄 = 可见，黑 / 绿 = 隐藏）；看完改回 false。
- 覆盖判定见 [构建流水线](BUILD_PIPELINE.md) §5。

## 7. 渲染队列与层

- KK 身体着色器 `Shader Forge/main_skin` 的队列是 AlphaTest−100 = **2350**；VRChat 的身体一般是 2000。沿用 VRChat 原件队列（2000–2350 之间）的半透明、
  写深度材质会先于皮肤画，写进的深度把皮肤挡掉，透过它看到的是场景（`invariant`，对 KK 原生皮肤）。处理见
  [着色器与 lilToon](SHADERS_AND_LILTOON.md) §6。
- 第三方样例里每个材质单独设 `SetRenderQueue_Custom`；本项目在构建时统一改材质的队列。
- 配饰 GameObject 要在 **10 层（Chara）**：Maker 的角色灯只照 10 层。KK 自带的着色器不走 Unity 光照，所以原生材质看不出这个问题。

## 8. 头模与脸

- headmod：类别 100，脸 `cf_O_face`（Basis + 81 键）、眉 `cf_O_mayuge`（Basis + 34 键），合计 115 键 = 眉 34 / 眼 28 / 嘴 53。游戏里 17 个眉槽、
  28 个眼槽、43 个嘴槽由 `FaceBlendShape` 的 `PtnSet[].Close/Open` 引用这些键的**全局索引**，换网格后必须重绑。
- 本项目没有自己做头模，沿用第三方 `[Ashu]Karin` 的 headmod（用户决定）；脸用 KK 原生面部材质。理由：腮红、眼泪、汗、妆面贴花、眼睛高光和
  视线都依赖原生面部着色器的属性；身体也是原生皮肤，脖子处明暗才接得上。原版 lilToon 的 Karin 脸本来就是不开阴影的平涂，换原生外观差别很小。
- 身体：原生滑条 + KKABMX，沿用底卡的值。OpenKK 的 P0 体型求解（原生滑条 + ABMX 残差）需要 Blender 和游戏共用同一个队列目录，本项目没用。

## 9. OpenKK-AI-Port：能用什么

OpenKK-AI-Port 是作者自己工程的去私有化导出：流程文档很细，但工具链钉死了 SHA-256，公开部分接不成一条能直接跑通的线。

**能直接用**：
- 游戏内桥接插件 `KKChara.BepInEx`（Maker 后台相机截图、读存卡、换装状态、姿势、热重载 zipmod、T 姿态抓取）和 `KKMEWearableController`
  （ME 读写；硬依赖 MaterialEditor 3.5.0.2、KKABMX 4.4.6.3）。两个插件只读写 `<游戏目录>\UserData\KKChara\` 下的队列文件。
- MCP 服务端（stdio，30 个工具：12 个 Maker + 18 个 ME / 身体），也有同功能的命令行版；可以在游戏那台机器上跑，经 SSH 接进 agent。
- KKLive Blender 插件的 P0 体型求解（原版在 Blender 4.3 / 5.0 上注册失败：属性注解里的列表推导式看不到模块全局变量 `GROUP_LABELS_ZH`；
  改成模块级预先生成 items 列表即可）。
- 头模算法说明、115 键清单、经验教训（空骨权重、半脱裁剪、接颈、Morph 往返、材质排查）。

**不能照用**：
- 服装「极速构建器」：公开的 BUILD / PREFLIGHT 要求 READY 状态的 release manifest，仓库里只有模板；资格测试作业和 donor 模板不在。
- 各工具的 tool-manifest 钉了 DLL 的 SHA-256，本地编出的 DLL 哈希不同会被拒。
- 13 个配饰运行时 SB3 插件依赖作者私有的 DLL，编不出来。
- 头模缺标准参考件（标准头颈 FBX、官方瞳孔 FBX、`PS_to_KK_Color.cube` 色表等）。
- 文档里的数值（倍率、毫米、骨角、颜色）都是作者案例的，不是通用参数。

结论：把 OpenKK 当参考实现和零件库——取它的桥接、MCP、KK 事实；构建链用自己的 Python + Blender + Unity 5.6 脚本（便携包 `portable-kits/koikatsu/`）。

## 10. 第三方参考样例的结构

用户提供的 `[Ashu]Karin` v2.0（Karin_PicodraTech 的 KK 版）证明「headmod + 八槽衣服 + 配饰发型 + ME 上色」在这套整合包里能跑。结构要点
（格式观察，不含其内容）：

- 头：headmod，`cf_O_face` 81 键、`cf_O_mayuge` 34 键（正好是 115 键 ABI），眼线、泪、牙、舌等其余网格沿用原版；脸色在卡的 ME 数据里。
- 衣服：一个 bundle 里 8 个 prefab（105–112 各一），各带 `ChaClothesComponent`；上衣带 `BodyMask` 字段，但 bundle 里并没有那张图；
  胸罩、手套的遮罩走 manifest 的 `ChaAlphaMask`。上衣、下装、内裤没有半脱。
- 发型和配饰：类别 122 的配饰，头发 / 尾巴挂 DynamicBone，两个「衣服型配饰」跟身体蒙皮。
- 卡：**鞋只放在室外槽**（室内槽为 0）。在 CharaStudio 里默认会光脚（[CharaStudio](STUDIO.md) §4）。
- 可改进处：贴图都是 4096² 未压缩 RGBA32（bundle 587 MB），6 条 DynamicBone 参数完全相同，混着其他角色的贴图，有空的植骨组件。

另有社区作者的完整 Karin（头模 + 全套衣服）。第三方作品可以研究结构、私下当依赖，不能二次分发。
