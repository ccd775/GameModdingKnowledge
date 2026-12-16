# 构建流水线

命令和参数见 [便携工具包](../../portable-kits/hogwarts-legacy/README.md)；这里写每一步做什么、为什么。

## 1. 工具与环境

| 工具 | 版本 | 用途 |
| --- | --- | --- |
| Blender | 4.0.2，后台运行（2026-12 重建时用 Steam 版 4.0） | `fit.py` 拟合与部件构建、`export_fbx.py` 导出、预览渲染、变体源模型预处理 |
| Unreal Engine | 4.27.2（Epic 启动器版）+ PythonScriptPlugin + EditorScriptingUtilities | 占位工程 `Phoenix`：导入、材质槽、动画蓝图生成、cook |
| HLKTools 编辑器插件（C++） | 本项目源码；VS2022（MSVC 14.44）编译；2026-12 重建时装了 .NET Framework 4.8.1 SDK | 从 JSON 生成「CopyPoseFromMesh → AnimDynamics」动画蓝图 |
| HLMeshProbe（C#，CUE4Parse） | CUE4Parse 提交 `2b8901c3ee9818558ad33e2496a58d50b82e99db` + 本项目补丁，.NET 10 | 读 HL / 4.27 包、更新后格式补丁与参考姿势写回、JSON / 形变 dump |
| retoc | 0.1.5 | IoStore ↔ legacy |
| texconv（DirectXTex） | 版本没有记录 | 不用 UE 的发光贴图：PNG → BC7 sRGB DDS（§12） |
| Python | 3.12+（numpy；变体的贴图脚本另用 Pillow、scipy） | 物理参数、数据资产补丁、材质实例克隆 / 加参数、贴图克隆、UV 间烘遮罩、离线调参 |

环境注意：

- UBT 在只装了 VS2022 的机器上报「Could not find NetFxSDK install dir」：在 `HKCU\SOFTWARE\Microsoft\Microsoft SDKs\NETFXSDK\4.8` 建
  `KitsInstallationFolder` 指向一个空目录即可编译，编完删掉（2026-10）。2026-12 重建插件时，改为用 VS Installer 装上
  .NET Framework 4.8.1 SDK 再编译；注册表的办法那次没有再试。两种都是 `case-derived`。
- HLMeshProbe：`CUE4PARSE_SKIP_NATIVE=1 dotnet build -c Release`（跳过 CUE4Parse-Natives）；.NET 10 在不完全支持 CET 的 Windows 上崩溃，
  工程里加 `<CETCompat>false</CETCompat>`。**必须用打过探针补丁的 CUE4Parse 编译**：没打补丁的版本能 dump，但 `patch` 报 `MissingField RefPosePos`。
- 在 Git Bash 里调用时设 `MSYS_NO_PATHCONV=1`，否则 `/Game/...` 参数被改成 Git 安装目录下的路径。
- 原项目把工作目录 `subst` 成一个盘符，所有配置用该盘符的绝对路径；便携包改成相对路径和参数。`subst` 重启后不保留，开工前先重新映射。
- Git Bash 里的 MSYS 路径（`/<盘>/…`）Windows 版 Python 打不开，传给 Python 的路径写成盘符形式。

## 2. 提取与 dump

1. `retoc to-legacy` 按准确的资产名取：目标网格、`Biped_Skeleton`、女性网格（女性参考姿势）、目标材质实例、装备外观、角色部件数据资产、
   发型数据资产、动画蓝图、面部姿势资产、`DT_AvatarPresets`。
2. `HLMeshProbe json hl <目录> <过滤>` 出属性 JSON；`dump` 出几何 / 骨 / 权重 / 形变的紧凑 JSON；`probe` 看 section 布局；`mat` 看材质实例尾部哈希。
3. 由 dump 得到：游戏骨架 JSON（男 `Biped_Skeleton`，女为把女性网格参考姿势覆盖上去的版本）、参考网格（用于权重分配）、头部形变表。

## 3. Blender 拟合（`fit.py`）

输入：源模型 FBX、游戏骨架 JSON、参考网格 JSON、参数和部件表（`fit_<m|f>.json`）、形变映射（`face_map.json`）。
输出（工作目录）：`fit.blend`、`skel_ext.json`（游戏骨 + 动态骨的局部变换）、`dyn_chains.json`、各部件 FBX、`*_pos_ue.npy`、`fit_log.txt`。
细节见 [角色拟合](CHARACTER_FIT.md)。

## 4. 物理参数（`dyn_params.py`）

`dyn_chains.json` + `skel_ext.json` + `dyn.json`（按类别的目标手感）→ `dyn_nodes.json`（每个部件一组 AnimDynamics 节点设置）。
只改手感时从这一步开始（§10）。模型见 [物理](PHYSICS.md) §3。

## 5. 导出（`export_fbx.py`）

从 `fit.blend` 导出 `KarinBody`、`KarinHair`、`KarinHead`、`Empty`（髋部一个极小三角形）、`PhysProxy`、`Skeleton`（只有骨架的代理）。
骨架对象改名 `Armature`；FBX 用米、不做单位换算（UE 导入时换成厘米），`-Y` 向前、`Z` 向上，不加叶子骨。

**骨的取舍（v1.1 起）**：会变形到动态骨的网格（身体、头发）和 `Skeleton.fbx` 带全部骨；其余网格（头、空模型、`PhysProxy`）去掉游戏骨架里没有的骨。
它们引用游戏的 `Biped_Skeleton`，带着多余的骨会让游戏崩溃（[排障手册](TROUBLESHOOTING.md) §1）。导出日志每个网格一行 `EXPORTED <名字> all bones` 或
`game bones only, 95 removed`。

## 6. UE 导入（`ue_import.py`，Python commandlet）

按 `ue_build_<m|f>.json`：

1. 占位：`Biped_Skeleton`（第一次从 `Skeleton.fbx` 导入后改名）、`Biped_PhysicsAsset` / `SK_Biped_Physics_Shadows`（复制引擎教程里的物理资产即可）、
   `MM_Prop` 母材质和各宿主材质实例。都在游戏路径上，**不进包**。
2. 贴图（可选，`TEXTURES=1`）：D → BC7 + sRGB，N → 法线贴图，MRO → Masks 线性；LOD 组用角色组。
3. Karin 骨架：删掉旧的 Karin 目录和绑在它上面的网格，从 `Skeleton.fbx` 导入后改名为 `SK_Karin_<G>_Skeleton`。
4. 网格：每个目标路径**先删除再导入**（reimport 会沿用旧的导入设置）；身体 / 头发绑 Karin 骨架，头和空模型绑占位 `Biped_Skeleton`；
   头部打开形变导入。材质槽按名字指向宿主材质实例（新建列表整体写回，结构体副本问题）；头部挂物理资产；包围盒各向外扩 20。
   其余路径（`_Master_A/_B`、另一个脸型 / 发型预设）由第一个复制。
5. 动画蓝图：`unreal.HLKToolsLibrary.create_dynamics_anim_blueprint(路径, Karin骨架, CopyPose JSON, 节点 JSON)`，
   生成 `CopyPoseFromMesh（bUseAttachedParent、bCopyCurves）→ 局部转组件空间 → N 个 AnimDynamics → 组件转局部空间 → 输出`，编译保存。
   插件里 `UAnimGraphNode_AnimDynamics` 没有导出：按类名 `FindObject` 后用通用的 `NewNodeOfClass` 建节点，`Node` 结构体用反射 + JSON 填。

## 7. cook

`UE4Editor-Cmd <工程> -run=cook -targetplatform=WindowsNoEditor -CookAll`；日志里 `Error:` 计数必须为 0。

## 8. 组装（legacy 树）

1. 从 cook 输出复制 `RiggedObjects/Characters/Human` 下的文件，按性别过滤（女：路径含 `_F/`、`/AVA_YF_`、`/Hair_F/`），不复制占位材质实例。
2. 复制改好的装备外观 `DA_GA_Outfit_072_<G>`（袜子 / 鞋指向空裤子部件）。
3. `HLMeshProbe patch <legacy> <legacy_hl> skel_ext.json`：每个网格插入 section 字段、按骨名写回参考姿势，再按 HL 规则读回校验（`verify ok (N meshes)`）。
4. `da_animclass.py`：给上衣和发型的部件数据资产注入动画类（[技术合同](TECHNICAL_CONTRACTS.md) §6）；发型数据资产事先由 `hair_override_patch.py` 改过覆盖网格。
5. 只做女性版时：`mi_clone.py` 把男版材质实例克隆到 `_F` 路径（[技术合同](TECHNICAL_CONTRACTS.md) §3）。

## 9. 打包与安装

`retoc to-zen --version UE4_27 <legacy_hl> zzz_KarinDarkArts_<MF|F>_P.utoc` → `retoc verify` → 三件套。游戏关闭时复制进 `~mods`，原来的包先备份；
发行包结构见 [验证与发布](VALIDATION_AND_RELEASE.md) §3。

## 10. 快速路线

- 只改物理手感：`params → import → cook → assemble → pack`，不重跑 Blender（cook 是增量的，一轮约 1 分钟）。
- 只改材质分配：`ue_fixmat.py` 重新挂槽，不重新导入。
- 只改导出（如骨的取舍）：`export → import → cook → assemble → pack`（v1.1 实测 54 秒）。
- 只改发光亮度或发光贴图：不需要 UE，在已有的 legacy 树上走 §12 路线 A（texconv → `tex_clone.py` → `mi_params.py` → retoc）。
- 变体只改 `mi_ops.txt`（发光参数）：`assemble → pack`。

## 11. 远程测试机

原项目在另一台机器上跑游戏：命令和文件走 SSH，界面操作走用户会话里的计划任务。经验：

- 端口映射的带宽很小，单次传输超过约 2–3 MB 会卡住隧道；包先 xz（ucas 约压到 1/5），用限速的单连接流式上传，传完核对 SHA-256。
- 从 SSH 启动的游戏在 session 0，看不见；启动游戏走桌面输入（`steam://rungameid/990080`）。
- 隐藏的 PowerShell 会抢前台，游戏收不到模拟输入；在同一进程里 `AttachThreadInput + SetForegroundWindow` 再 `SendInput`，HL 的菜单接受绝对坐标点击和按键。
- 截图在远端缩成 JPEG 再取回；用户可能同时在看画面，镜头自己动了就停止输入。

2026-12（游戏版本 `2206568`）的补充，`case-derived`：

- 测试机上只放免安装的工具（按用户装的 .NET 10、retoc、HLMeshProbe、texconv、pwsh 7，用一个环境脚本加进 PATH）；UE 只装在构建机上。
  所以只改材质参数的构建（§12 路线 A）可以直接在测试机上做。
- 启动：桌面上 Win+R `steam://rungameid/990080`，Steam 可能先弹一个确认打开游戏的对话框。
- **标题画面**接受 1080p 下 (960, 760) 处按住约 150 ms 的点击，再按空格。
- **主菜单不接受 agent 的输入**：绝对坐标点击、方向键、虚拟手柄（A / 下）都没有反应；读档列表也一样。和 10 月「菜单接受绝对坐标点击和按键」的记录相反，
  是游戏更新还是输入方式造成的没有查清。
- 主菜单上显示最近角色的头和头发，但穿的是原版外套：agent 在这里能检查头部（眼睛、丝带、光环的发光），**检查不了服装**，服装要用户自己读一个穿黑魔法套装的存档。
- 在主菜单用 `taskkill /F` 结束游戏没有发现问题。
- 测试机桌面和其它会话、用户本人共用：按约定的锁文件协调，用户在玩时不抢输入。

## 12. 自发光的两条路线（2026-12）

参数和格式见 [技术合同](TECHNICAL_CONTRACTS.md) §3.1–3.2。两条路线最后都是给宿主实例加 `Emissive Map` + `Emissive Brightness`。

**路线 A：不用 UE，在已有的包上改**（v1.2 用的，`build_emis.cmd`）

1. 取回完整 legacy 树：游戏 Paks（硬链接）和 mod 三件套放在一起 `retoc to-legacy`，删掉合并进来的原版网格 `.ubulk`（[技术合同](TECHNICAL_CONTRACTS.md) §1）。
   这棵树留着，之后每次调参都从它复制一份。
2. 遮罩 PNG（和目标贴图同尺寸、sRGB）→ texconv `-f BC7_UNORM_SRGB -srgb -m 0` → DDS。
3. `tex_clone.py <模板 _D.uasset> <新 _E.uasset> <旧名>=<新名> <dds>`：每次打印 `cloned … N mips (M in .ubulk)`。
4. `mi_params.py <实例> <实例> "tex:Emissive Map=<贴图包路径>@<GUID>" "scalar:Emissive Brightness=<值>@<GUID>"`：每次打印 `add` / `set` 和读回的两个参数数组。
5. `retoc to-zen --version UE4_27` → `retoc verify`。

一轮只有几个脚本，适合按用户反馈调亮度（参数化成 `<眼睛亮度> <丝带亮度> <标签>`，每个标签一个独立的构建目录）。

**路线 B：有 UE 的完整流水线**（变体用的，`buildv.sh`）

- 发光贴图在 `ue_build.json` 里写成种类 `E`（BC7、sRGB、不压 alpha），和 D / N / MRO 一起 cook 到 `_E` 路径，随 `assemble` 进包。
- 实例不进 cook 输出（组装时排除 `/Materials/`）：女版克隆实例来自共用的补丁包（§13），`assemble` 末尾按变体的 `mi_ops.txt` 逐行调用 `mi_params.py`
  （格式：`<实例相对 Content 的包路径>|<操作>|<操作>…`）。

## 13. 工作树丢失后的重建（2026-12-08）

10 月的本机工作树（UE 工程内容、拟合 blend、dump）丢了。重建在一个 `subst` 出来的短盘符上，布局：

| 目录 | 内容 |
| --- | --- |
| `bl/` | Blender 脚本（`fit.py` 加了每模型参数，[角色拟合](CHARACTER_FIT.md) §6） |
| `py/` | Python 工具，加上 `ue_import.py`（贴图种类 `E`）和 `uv_transfer.py` |
| `ue/Phoenix` | 模板 UE 4.27 工程，含编译好的 HLKTools |
| `ue/<变体>` | 每个变体一个 UE 工程（第一次构建时从模板复制工程文件、配置和插件的源码 / 二进制） |
| `work/dumpf/F_Skeleton.json` | 女性骨架 JSON（260 根 HL 骨），见下 |
| `work/base_f/` | 9 个与模型无关的原版补丁包：装备外观 `072_F`、注入了动画类的上衣数据资产、两个发型数据资产、5 个女版克隆实例。各变体共用 |
| `work/v_<变体>/` | `fit.json`、`ue_build.json`、`dyn.json`、`mi_ops.txt`、`tex/`，需要时还有源模型预处理脚本 |
| `tools/hlmesh` | HLMeshProbe，从 CUE4Parse `2b8901c3` + 探针补丁重新编译 |

- **女性骨架从发行产物里反推**：v1.1 的身体网格在组装时已经按游戏写回了参考姿势（§8），读它的 RefSkeleton、只留 260 根 HL 骨，就是女性骨架 JSON；
  与原版女性骨架一致（`offline-accepted`）。
- **重建的验收**：用默认参数构建 Karin_Original，与 v1.1 比：顶点完全相同、同样 48 个包、网格大小相同；只有 Costume / Hair 两张贴图不同
  （重建时取自 VRM，分辨率一边 2048、一边 4096）。`offline-accepted`。
- 规矩：**先 `export` 再 `import`**。`fit.py` 自己也写一个 `Skeleton.fbx`，第一次导入用它会报 `FAILED TO MERGE BONES` 并弄坏 `Biped_Skeleton` 占位，
  只能清空 Content 重来。
- 写进同步盘的大文件要逐个核对哈希（同步盘出过块被清零的情况）。

## 14. 多变体：同一批目标、互相排斥

一个变体 = 同样的替换目标（女版黑魔法套装、脸型 / 发型预设）换一个源模型。各变体的包名不同（`zzz_KarinDarkArts_F_P`、`_Pico_F_P`、`_SSF_F_P`，
由 `PAK` 环境变量给），但资产路径完全相同，**一次只装一个**。

`buildv.sh <变体> <阶段…>`，阶段 `fit params export import cook assemble pack`：

| 阶段 | 做什么 |
| --- | --- |
| `fit` | Blender 跑 `fit.py <变体>/fit.json`，日志只留动态骨数、部件、形变数、法线、缺失的键、报错 |
| `params` | `dyn_params.py` → `dyn_nodes.json` |
| `export` | `export_fbx.py`（§5 的骨取舍规则不变） |
| `import` | 把变体的 `ue_build.json` 复制到固定位置，在变体自己的 UE 工程里跑 `ue_import.py` |
| `cook` | 同 §7，报 `rc` 和 `Error:` 计数 |
| `assemble` | 复制 cook 输出里的女版文件（排除实例）→ HLMeshProbe `patch` → 复制 `base_f` → 应用 `mi_ops.txt` |
| `pack` | `retoc to-zen` + `verify` |

- 新变体从一个已有变体的配置目录复制开始；每模型要改的是 `fit.json` 的源和每模型参数（[角色拟合](CHARACTER_FIT.md) §6）、`ue_build.json` 的贴图、`dyn.json` 的类别手感、`mi_ops.txt` 的亮度。
- 源模型不是 VRM 式骨架时先做预处理（SSF：[案例](cases/KARIN_PICODRATECH_SSF.md) §3.1），预处理的输出存 `.blend` 交给 `fit.py`。
- 贴图脚本（每变体一个）负责：图集页 → 5 个实例的槽（[技术合同](TECHNICAL_CONTRACTS.md) §3.4）、法线约定、MRO、发光贴图（模型自带的发光 + 从 Karin_Original v1.2 搬过来的眼睛 / 丝带遮罩）。
- 搬遮罩：头 / 头发和 Karin_Original 是同一批三角形时，按三角形从原 UV 烘到新 UV（`uv_transfer.py`）；三角形顺序对不上时先配对 UV 岛
  （三角形数 + 包围盒归一化形状，`eye_islands.py`），3D 顶点匹配在叠层的眼睛上会失败。
