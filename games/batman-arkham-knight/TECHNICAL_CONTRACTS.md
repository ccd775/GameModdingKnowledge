# 技术合同

除标注外，均在 Steam 版 build 13250859（2026-11-20 起）或与它基础文件一致的开发期安装上实测；导出号、偏移、地址都是这个版本的（`build-sensitive`）。

## 1. 版本与工具

- 游戏：Steam app 208650，build 13250859；`Binaries\Win64\BatmanAK.exe`（开发期安装上 104 360 448 字节）。开发期安装和 Steam 版的基础文件一致，
  4 个皮肤包里 Texture2D 的 TFC 引用（缓存名、偏移、大小）与 Steam 版的 TFC 逐条对上（2026-11-20，`offline-accepted`，用诊断版 `upkcli` 的
  `tfcrefs` 命令核对）。
- 包格式：UE3 ArVer 863 / LicenseeVer 32995，UEViewer 里是 `GAME_Batman4`。
- 第三方工具（都由用户自备，不随本库发布）：

  | 工具 | 版本 | 用途与注意 |
  | --- | --- | --- |
  | UPK Explorer | 2.5.7.0（.NET 6 WPF，附 pdb） | 包读写、FBX 导入、对象导出 / 导入。v0.5 用 GUI（pywinauto UIA 驱动，`DOTNET_ROLL_FORWARD=Major` 跑在 .NET 8 上）；其余全部经 `upkcli` |
  | TFC Installer | 2.5.7.0 | 只在调研时用，最终方案把贴图放进包内，不改 TFC |
  | UE Viewer（umodel） | build 1590（2022-12-23） | 只读：盘点骨架、导出 psk / gltf、检查 AnimSet 轨道 |
  | ilspycmd | 9.1 | 反编译 UPK Explorer 程序集；要 `DOTNET_gcServer=0` 并用 `dotnet exec`，否则 CET 断言崩溃 |
  | 3Dmigoto cmd_Decompiler + fxc | 1.3.16 | 反编译 / 重编译 base pass 像素着色器（[着色器与 lilToon](SHADERS_AND_LILTOON.md)） |
  | Blender | 5.0（5.0.1） | 拆件、拟合、骨架、权重、导出、姿势测试；后台跑加 `--factory-startup` |
  | UnityPy | — | 读 unitypackage 里的 lilToon 材质参数和烘焙网格 |
  | texconv（DirectXTex） | — | lilToon 层贴图的 DDS 编码 |

- 自写的 `upkcli`（net8.0-windows，运行时从 `UPKX_DIR` 解析 `UPK.Utils.dll` / `UPK Explorer.dll`，环境变量 `DOTNET_gcServer=0`）：

  | 命令 | 作用 |
  | --- | --- |
  | `info` / `names` / `offsets` | 名字 / 导入 / 导出计数；名字表与导入；每个导出的文件偏移、大小、类、路径（原地补丁定位用） |
  | `bones <包> <网格>` | 带索引、父索引、局部位置 / 旋转的骨表，材质槽和每段的 matIdx |
  | `props <包> <路径后缀\|索引> [类]` | 递归打印属性，数组里的名字和对象引用 |
  | `export-fbx` / `export-dds` / `dds2png` / `png2dds` | 网格与贴图进出；`png2dds` 支持 `fmt:"bc3"`、`mips:false` |
  | `import <job.json>` | FBX → 指定 LOD、段材质、贴图注入、改名，按 GUI 流程存包（未压缩）；选项 `updateSkeleton`、`keepMaterialSlots`、`keepRootRotation` |
  | `insert-bones <job.json>` | 往 RefSkeleton 里插不被动画驱动的偏移骨，重排网格里所有骨索引（§7） |
  | `setprops <job.json>` | 按属性路径改值（RFlaps 调参用，只改值不改结构） |
  | `dump` / `uexpr` | 反射打印已解析对象（ShaderCache 等）；解析 UniformExpressionSet（贴图槽对应） |

## 2. 包结构与属性（`build-sensitive`）

- 名字表、导入表、导出表在**文件末尾**；导出项里是 `SerialSize, SerialOffset` 两个 i32。往包尾追加数据、再改导出项的偏移，是原地加长一个导出的办法
  （私有着色器缓存就是这样写的）。
- Batman4 的属性序列化是按对象内偏移的紧凑 tag（UEViewer `SerializeBatmanProps`），没有类布局就解不出属性名。属性名从游戏自己的 `Engine.upk` /
  `BmGame.upk` 里的类导出读：声明顺序是导出列表的倒序（`offsets` 列出类属性）。RFlaps 各类的偏移见 [物理](PHYSICS.md) §1。
- 皮肤包 `Playable_<角色>_<皮肤>_SF.upk` 里有：`RAddContentPlayerCharacterMesh`（皮肤入口）、SkeletalMesh（头 / 身体 / 披风 / 插槽骨架）、PhysicsAsset
  （布娃娃，`RFlapsAsset_0` 是它的子对象）、FaceFXAsset、AnimTree（大量 `RSkelControl_FeedConstraint` 肌肉修正）、SeekFreeShaderCache（导出 0）。
- 骨架规模：蝙蝠侠 70 年代包 头 213 骨 / 15 材质槽、身体 112 / 5、披风 78 骨（7 条 × 10 节）、腰带 1 骨；默认战衣 V2 头 473、身体 298。
  哈莉（DLC）头 283（完整骨架 + 头发、刘海、FcFX）、身体 201（没有 `Bip01_Head`）。
- 贴图：原版全部 DXT1（法线也是 RGB DXT1），大图在 TFC 里，包内只有 ≤ 128 px 的 mip。`upkcli import` 注入的贴图带全部 mip 放在包内，所以成品皮肤包
  约 146–161 MB。替换贴图的规则：同像素格式、同宽高比、边长是原图的 2 的幂次倍。

## 3. 皮肤槽注册（`runtime-load-pass`，两个 mod 文件夹并存自 2026-12-14 起）

```text
<游戏目录>\DLC\313100\<文件夹>\
  Config\BmGame.ini                     [Bmgame.RGameInfo] +DLCBundlesInstalled="<唯一的包名>"
                                        .ShowcaseItems=( Page="Players", Item="BatmanKarinT", Skin="Playable_Batman_KarinT",
                                          Levels="Showcase_Ambient_Background|Showcase_Players_Batmanmk2", Camera="HumanL",
                                          SortIndex=124, Unlocked=TRUE, DLC=TRUE )   每个格一行
  CookedPCConsole\Playable_Batman_<X>_SF.upk          皮肤包
  CookedPCConsole\Showcase_UI_Batman<X>_SF.upk        展柜图标包
  Localization\INT\GFxUI.int            UTF-16LE 带 BOM；[Showcase] 段，<Item>=名字、<Item>_Desc=说明
```

- **包名前缀决定归属角色**：`Playable_Batman_*` 是蝙蝠侠的皮肤。ini 里另有一行原版默认战衣（`BatmanMk2` / `Playable_Batman_Std`，SortIndex 100），
  沿用社区模板，作用是解锁默认版本。
- **包内改名**：皮肤包和它的顶层组（`DLC_Batman_70s_Mesh`、`DLC_Batman_70s_Materials`、`Batman_BM3_V2_Materials` 等）都改成 Karin 专用的名字，
  避免和同时加载的原版撞对象路径；`Character_Shared_BM3` 一类外部导入的挂点不改。改名前用 `names` 确认这些名字没有被指向外部包的导入用到。
  FaceFX 对象名也按等长 tag 改（`Batman` → `KarinT` 等 6 个字符，`patch_facefx_rename.py`）。
- **展柜图标包**是 `Showcase_UI_Batman1970_SF` 的改名副本，`Thumb_I1`（92×204 DXT1，无 mip）换成 Karin 头像。
- 本项目用过的格：PicodraTech `KarinT` / `KarinTN`（SortIndex 124 / 125，FaceFX tag `KarinT` / `KarinU`），WatchCat `KarinW` / `KarinWN`（126 / 127，
  `KarinW` / `KarinV`）。`*N` 是无披风格（§4）。
- 观察（`runtime-load-pass`）：
  - 剧情和 AR 挑战都用选中的皮肤（用户在剧情里实测过 v0.3）；剧情里强制换战衣的段落是否绕开皮肤槽没有测。
  - 展柜的 3D 预览永远是原版蝙蝠侠（预览关卡决定），测不到我们的包；格号随别的 mod 增删而移动。
  - v0.5.2 第一次部署时第二个新格不出现；把 ini 里两行的顺序对调后出现，原因不明（没有提出可检验的假设）。之后的发布都沿用能出现的顺序。
  - 游戏运行时也能替换皮肤包，重新进剧情就加载新文件（v0.2）；安装器仍要求先退出游戏。

## 4. RAddContentPlayerCharacterMesh

- 字段：`MainMesh`（头，挂完整骨架）、`BodyMesh`、`CapeMesh`、`PhysicsAsset`、`EyeMatIndex`、`BeltMatIndex`，70 年代款另有 `StandaloneBeltMesh`。
  `EyeMatIndex` / `BeltMatIndex` 按**索引**指材质槽（70 年代包 13 / 3），所以导入时要保住槽列表（§5）。
- 身体网格没有 `Bip01_Head`，运行时按名字从头组件取骨骼变换（§8 的前提）。
- `+0xA0` 的 DWORD 是 3 个打包的 bool（`BmGame.upk` 的类声明）：bit0 `DisableHeadDepthBias`、bit1 `UpgradedBatsuit`、bit2 `bUseDamageMeshes`。
  蝙蝠侠 70 年代 / Std 和 Batgirl 存 6，Azrael 存 1。`patch_head_depth_bias.py` 改成 7（关头部深度偏移）；它不是袜子穿插的原因（`rejected`），但补丁一直保留。
- 混合骨架包里：`MainMesh` / `BodyMesh` / `PhysicsAsset` 指哈莉的头、身体、布娃娃副本；`EyeMatIndex` / `BeltMatIndex` = 0；头的 `FaceFXAsset` 指蝙蝠侠的 FaceFX，
  `FaceFXBoneToRefBone` 41 项（按骨名把蝙蝠侠 FaceFX 骨映射到哈莉骨架索引）；`ExtraSocketMeshes` = `Batman_BM3_Socket_Rig_Head`（道具挂点；臂刃上的挂点会丢）。
- **无披风格**：披风母材质是 BLEND_Masked、用 `Alpha_Map` 做遮罩；把披风的 `Cape_A` 换成包内 256² 全黑 DXT1，整件 APEX 披风连同阴影都被裁掉，
  结构不用动（v0.5.2 起，agent 实机：战斗、倒地、结算正常，尾巴露出）。
- **腰带**：`StandaloneBeltMesh` 换成 2 mm 的单三角形（`scripts/bl/tiny.py`），藏在躯干里；单骨 FBX 在 Blender 里会被读成空物体，脚本里重建骨架。

## 5. FBX 导入器（UPK Explorer 2.5.7.0，经 `upkcli import`）

| 行为 | 后果 | 对策 |
| --- | --- | --- |
| 忽略网格节点的变换 | 网格落在错误的坐标系 | 网格数据先换到被替换网格的局部坐标系（Z-up、cm） |
| 只接受同一骨架；`updateSkeleton` 只能改已有骨的位置，不能加骨 | 加不了次级骨 | 混合骨架（§6）；偏移骨用 `insert-bones`（§7） |
| 权重按 LOD 上限归一化：LOD0 6、LOD1 / 2 4 | 多余影响被丢 | PicodraTech 起自己裁到每顶点 4 根（日志里 `over=0`） |
| 每网格顶点 < 65 535 | — | 游戏内顶点数比 Blender 多（切线 / UV 拆分）：PT 头 10 856 → 15 689、身体 33 913 → 41 442；WatchCat 头 16 570、身体 55 538 |
| 删掉没有段在用的材质槽（`OnGeometryDataLoaded`） | `EyeMatIndex` 越界 | `keepMaterialSlots`：反射恢复原槽列表，重排段索引、平移 LOD 偏移 |
| 完全重合的面（双面复制）被合并或打乱 | 往返导出是碎三角、UV 乱 | 反向副本往内偏 0.3 mm（`DOUBLE_SIDE_GAP`） |
| Blender 导出的 FBX 让根骨绕 Z 转 180° | 整个角色转向 | `keepRootRotation`（默认开，只在 `updateSkeleton` 时生效） |
| 按 FBX 的父骨写局部变换，但保留包里的父索引 | 父骨不一致时静止姿势错位（狐尾折叠的根源，§8） | 导入前在底包里改父骨（`patch_bone_parent.py`），头和身体都改 |
| 形态键不导入 | 表情只能走骨骼 | [表情](FACE.md) §4 |
| 哈莉格式的网格不带顶点色流 | 皮肤 MIC 的顶点色位移按默认值推开顶点（v0.5–v0.5.5 的袜口锯齿） | `patch_vdisp_zero.py`（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §1） |
| GUI：只改 SkeletalMesh 属性且属性块大小变了时，存包按旧偏移照抄网格数据 | 存出的网格读不出（Invalid DataRange） | 同一次会话里顺手改一个材质槽，让网格整个重新序列化 |

已验证的往返：哈莉头 / 身体原样往返 `boneMismatch 0`；Blender 往返只有 `Bip01`、`Spine2` 有小数第 2 位舍入差；存出的包可重读、重导出（`offline-accepted`）。

## 6. 混合骨架（v0.5 起的底包）

- **为什么**：远端扫描了全部 `Playable_Batman_*_SF`。带 RFlaps 的战衣只有默认战衣 Std（V2 骨架，几套 V2 战衣共用：腰包 ×6、肩甲螺栓、胸甲片、
  胸带、臀部修正）、Oldsuit（胸肌、胸标）、ZurEnArrh（肩 ×2），没有任何能挂双马尾、裙摆、尾巴的链状骨；腰带骨由 AnimTree 程序约束驱动，
  披风是 APEX（`reference-inferred` → 扫描结果，`offline-accepted`）。
- **以 70 年代包为底、导入哈莉**，而不是以哈莉包为底再复制披风：披风母材质的着色器在 70 年代包的 ShaderCache 里，搬走会渲染失败。
- GUI 里把哈莉整组 `DLC0_HarleyQuinn_Mesh`（头、身体、FaceFX、3 个插槽、3 棵 AnimTree、布娃娃 + RFlaps，共 1190 个对象）以新对象导入 70 年代原包；
  外部引用：13 个哈莉 MIC → NULL（之后由网格导入按路径设材质），`Catwoman_Ragdoll` 物理材质 → 本包的 `Batman_Ragdoll`。抽样 15 个对象属性逐行一致。
- 骨架（`scripts/bl/hybrid_skel*.py`）：骨集合用哈莉的 283 根；蝙蝠侠也有的 130 根用蝙蝠侠 70 年代的静止帧（位置误差 0，动画带平移，必须一致）；
  哈莉独有的骨跟随父骨刚性移动；物理链整条刚性挪到 Karin 的特征上，**链长不变**（RFlaps 粒子偏移存在骨骼局部坐标里）。
- 缺 83 根蝙蝠侠骨（头盔 ×11、面罩切换 ×46、臂刃 ×6、`Gauntlet_Screen`、`UpArmTwist2`、二头 / 三头肌 Flappy、腰带 ×14）：加载、战斗、滑翔、倒地都正常
  （`runtime-load-pass`），唯一的问题是下面的崩溃。臂刃挂点、战斗音效跟踪骨 `BM_*_Arm_Blade` 没有单独检查。
- **倒地偶发崩溃**（v0.5，`build-sensitive` 地址）：第二次倒地时 Fatal error。UE3 只写 `BmGame\Logs\UE3AutoReportDump0000.txt` 地址表，要从
  `%LOCALAPPDATA%\CrashDumps` 的 dump 加上运行中进程内存里的已解密代码分析。崩溃点 `BatmanAK.exe+0x4c118f2`（`cmp [rcx+0x7c],0`，body 实例有效性检查），
  调用者 `+0x4603bc0` 在布娃娃权重超过阈值时按「骨 → body」表取 body、**不检查 −1**。蝙蝠侠布娃娃 19 个 body，哈莉的缺 `Bip01_Spine3`（哈莉有 Neck、
  没有 Spine3，蝙蝠侠反之），70 年代披风组件跟的就是 Spine3。`Bodies[-1]` 读到的碰巧是可读指针时不崩，所以偶发。
  修复 `patch_spine3_body.py`：把哈莉的 Neck body 挪到 Spine3（胶囊 TM、`Bounds[17]` 换算到 Spine3 坐标系，Neck–Spine2 / Head–Neck 两个关节改成
  Spine3–Spine2 / Head–Spine3）；Batman4 的 FMatrix 每行按 W,X,Y,Z 存。修复后复测 2 轮原崩溃条件不崩（`runtime-load-pass`；偶发问题 2 轮不能证明消除，
  但 −1 索引已从数据上去掉）。
- 已知遗留：哈莉布娃娃其余 16 个关节框架按哈莉骨架做，共有骨换成蝙蝠侠位置后静止时不完全对齐，倒地瞬间可能抽动一下；没有观察到。

## 7. 自己的比例：偏移骨（PT v1.1 / WatchCat v1.0 起）

- **事实**（`build-sensitive`）：蝙蝠侠的 AnimSet `bAnimRotationOnly = false`（`Anim_Batman_JB_Com_SF`；UEViewer Batman4 位标志偏移 0x5C、掩码 1，
  值 0x1BD8 → 0）。动画每帧写骨骼局部平移，所以改 RefSkeleton 改不了比例。v0.4 的「偏移绑定」（关节保持蝙蝠侠的，网格不贴骨）被这一节取代。
- **机制**：在被动画驱动的骨 B 和父骨 P 之间插一根没有动画轨道的 D（P → D → B）。D 保持参考姿势，B 落在 `P + R_P (offset_D + t_B,anim)`；
  令 `offset_D = Karin 局部 − 蝙蝠侠局部`，再把 B 自己的参考局部值改回蝙蝠侠的，关节就落在 Karin 的位置。
  `bak_rt_chain.py` 的取法：蝙蝠侠 70 年代头网格里有的骨算「被驱动」，偏移 ≥ 0.05 cm 才插；结果 77 根 `KO_*`，头网格 283 → 360 骨。只有头网格需要，
  身体按名字取头的组件空间变换。`insert-bones` 会重排网格里所有骨索引（LOD 必需 / 活动骨、分块骨表、FaceFX 映射、镜像表、上半身列表、骨质量、调查骨）。
- **参考局部值取蝙蝠侠自己的 `DLC_Batman_70s_Skin_Head`**。混合骨架底包的锁骨、脚趾偏 6–8 cm，拿它当参考会把误差带进偏移（`rejected`）。
- 关节位置（`scripts/bl/retarget_skel.py`）：每根映射到的蝙蝠侠骨移到 Karin 的关节；静止帧按「蝙蝠侠的骨段 → Karin 的骨段」的最短旋转转过去
  （手按中指和指缝方向取完整朝向，手指继承手的转动），这样 Karin 自己的 T 姿势不用重摆就能绑；扭转骨放在她骨段的同一比例处；头移到她的头关节但
  **朝向不变**（FaceFX 在蝙蝠侠头空间里写面部骨的绝对旋转）；其余蝙蝠侠骨（脸、眼、HeadNub 等）刚性跟随父骨。
- 整体缩放：`fit.py` 的 `retarget` 档统一乘 `S_LEG` = 蝙蝠侠腿长 / Karin 腿长（两个模型都约 1.785，`case-derived`），再整体抬高 `LIFT`
  （[构建流水线](BUILD_PIPELINE.md) §8）。
- 实机（`runtime-load-pass`，agent 2026-12-14，PT v1.1）：站立、跑、翻越、落地、滑翔都正常，无崩溃；带披风格的披风从较窄的肩部正常张开。
- **镜像表**：头网格的 `CharacterMirrorBones` 每根骨一项（`SourceBoneIndex`、`ShuffleRotation`、`FlipRotation`、`FlipTranslation`）。v1.1 / v1.0 的
  `insert-bones` 给偏移骨复制了子骨的项：`KO_Bip01_Pelvis` 抄到骨盆的 `ShuffleRotation 27`（wzyx），恒等旋转经镜像变成绕前向轴 180°，播放镜像动画时全身翻过来、
  镜像混合一半时躺倒 90°（用户在实机里看到 W+D 斜走、爬栏杆、勾爪飞行时倾倒 / 翻转，`runtime-rejected`）。偏移骨的局部旋转是恒等，它的镜像必须保持恒等：
  `ShuffleRotation 228`（xyzw）、`FlipRotation 0`；`FlipTranslation` 沿用子骨的（偏移和子骨的平移在同一个父坐标系里）；镜像对象是子骨镜像骨上方的那根偏移骨。
  修复后 agent 实机（2026-12-15）：W+D / S+A / 侧移、上栏杆蹲伏、滑翔落地、勾爪飞行都保持直立（`runtime-load-pass`）。
- `mirror_check.py <包>`：偏移骨里「镜像会把恒等变成旋转」的项（shuffle 没把 w 留在原位，或 FlipRotation 翻 w）计数，以及共有骨与蝙蝠侠不同的项计数，
  两个都必须是 0。

## 8. 头 / 身体骨架一致性（PT v1.2.3 / WatchCat v1.1.2 起）

- **事实**（`invariant`，本作；由错位量和游戏里的折叠位置吻合推出）：身体网格用头网格（模拟之后）的组件空间骨骼变换、按**身体自己的 RefSkeleton**
  算逆绑定矩阵——包里不存逆矩阵，导入器只写局部变换和父索引，逆矩阵在加载时算。所以同名骨在两个网格里的静止姿势必须一致。
- 事故：v1.2 起狐尾 / 双马尾的 10 节链把 B1 改挂到 A5 下（`chains.reparent_map`），但只改了**头网格**的父骨；狐尾网格在**身体**里（身体蒙皮 A1..B5 全部
  10 节）。身体的 B1 仍挂 `Flappy_Skirt`，局部变换却按 A5 写 → 身体静止姿势里 B1..B5 偏 63–96 cm、转 127°，狐尾后半段整体刚性错位到胯下
  (13, −2, 60) 至小腿前方 (12, 42, 23)。和物理参数无关，所以 v1.2.2 调硬无效。
- 修复：`bak_rt_chain.py` 导入前对身体网格也跑 `patch_bone_parent.py`，只做「新父骨在身体里存在且索引在前」的对（三条链的 B1 → A5；双马尾根 →
  `Bip01_Head` 在身体里没有 Head，跳过，身体也不蒙双马尾骨）。新旧包只差 3 个字节（身体网格三个 B1 的 ParentIndex）。
- `skel_check.py <包>`：比较身体与头网格每根共有骨的组件空间静止姿势（容差 0.05 cm / 0.05°；头网格祖先链经过身体没有的骨的跳过，例如挂在
  `Bip01_Head` 下的双马尾根和耳朵 rig），不一致就以 1 退出；已接在 `bak_rt_chain.py` 末尾。旧包狐尾 B1..B5 五根不一致，新包 0。
- 实机：v1.2.3 / v1.1.2 部署后没有专门测；用户下一轮反馈只说狐尾偏硬、没有再报折叠；agent 在 v1.2.5 候选 A 上看滑翔时狐尾沿腿向后飘、无穿插
  （`runtime-load-pass`）。

## 9. 二进制补丁约定

- 一律**原地、定长、改前校验原值**，重复执行时报错；用 `upkcli offsets` 找导出的文件偏移，用 `upkcli props` 读回核对。
- 已用到的格式（`build-sensitive`）：
  - FMeshBone 44 字节：四元数、位置、名字、ParentIndex、BoneColor（`patch_bone_parent.py`）。
  - FMatrix 每行按 W,X,Y,Z 存（`patch_spine3_body.py`）。
  - MIC 贴图参数：引用位于 `ExpressionGUID` 前 24 字节，标签 `10 00 08 00`（`patch_texparam.py`）。
  - MIC `ScalarParameterValues` 元素 58 字节：name 标签、float 标签、`ExpressionGUID` 结构（标签里存的是属性名索引，不是 `Guid`）、None（`patch_vdisp_zero.py`）。
  - 枚举型 ByteProperty 的值是 8 字节 FName（名字索引, number），换值就是换 FName（`patch_lodgroup.py`）。
- 补丁脚本一览（顺序见 [构建流水线](BUILD_PIPELINE.md) §6）：

  | 脚本 | 改什么 |
  | --- | --- |
  | `patch_texparam.py` | 服装 / 皮肤 MIC 的微法线贴图引用改指包内平法线 |
  | `patch_spine3_body.py` | 布娃娃 Neck body → Spine3（§6）；重定向骨架用 `RETARGET=1` 跳过它的约定检查 |
  | `patch_ear_rig.py` | 狐耳 jiggle：AnimTree 控制骨改名脱钩、约束对调与调参（[物理](PHYSICS.md) §3） |
  | `patch_head_depth_bias.py` | RAddContent `+0xA0` 6 → 7 |
  | `patch_vdisp_zero.py` | 皮肤 MIC 加两个 `Vector_Displacement_Value(From Max) = 0` |
  | `patch_facefx_rename.py` | FaceFX 对象名和 actor 名等长改名 |
  | `patch_twintail.py` | 哈莉辫子 rig 的三脚架弹簧与重力 |
  | `patch_chains.py` | 10 节链、胸部 jiggle、断横向约束、调参（`--tune` 只改数值） |
  | `patch_lodgroup.py` | `Head_D` / `Torso_D` 的 LODGroup |
  | `patch_bone_parent.py` | 网格 RefSkeleton 的父索引 |
