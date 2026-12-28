# 恋活（Koikatsu）便携工具

方法、合同和案例见 [游戏知识](../../games/koikatsu/README.md)，构建步骤和配置键见[构建流水线](../../games/koikatsu/BUILD_PIPELINE.md)，
lilToon 的移植细节见[着色器与 lilToon](../../games/koikatsu/SHADERS_AND_LILTOON.md)。
这里的脚本从项目脚本整理而来：写死的本机路径、SSH 主机和用户目录换成环境变量或参数，其余与项目文件逐字节相同
（迁移来源见 [PROVENANCE.json](../PROVENANCE.json)，每处便携改动见 [VALIDATION.md](../VALIDATION.md)）。

目录布局与项目相同：`kkfit/build_char.py` 按相对位置调用 `../kk_liltoon_spec.py`、`../liltoon_kk_features.py`、`../bundle_texcount.py`、
`../bundle_bonecheck.py`、`../bundle_crossside.py`、`../pack_zipmod.py`，`bundle_bonecheck.py` 读 `kkfit/kk_vanilla_bones.txt`，所以整棵 `scripts/` 要一起拷。

| 脚本 | 职责 | 依赖 |
| --- | --- | --- |
| `kkfit/build_char.py` | 整角色构建：读部件导出、unitypackage 导出、lilToon 材质和 T 姿态抓取，重定向、还原 UV0、推出身体、按左右约束搬 KK 权重、身体遮罩，写网格 JSON、Unity spec、清单 CSV、`manifest.xml`、`card_items.json`；`--unity` 再裁 lilToon、跑 Unity（`KKCharBuild`）和三项离线检查，`--pack` 打 zipmod | numpy、scipy、根目录的 Pillow；`--unity` 要 Unity 5.6.2f1 + KMT 工程 |
| `kkfit/kkcap.py` | 读 T 姿态抓取（身体网格、权重、每个变换的根空间矩阵、各渲染器的 OBJ）；把原版清单外的骨（uncensor 的趾骨、裆部骨）并到最近的原版祖先；抵消桥接 OBJ 的双重缩放 | numpy |
| `kkfit/retarget.py` | 分段仿射重定向（两端关节 + 轴向拉伸 + 两个截面比例），头用包围盒相似变换，非人形骨跟最近的人形祖先 | numpy、scipy |
| `kkfit/fit.py` | 位移场贴身、`push_out` 推出身体、`transfer_weights` 搬 KK 权重（有侧的顶点不取另一侧的皮肤，中间顶点按源模型比例或距离差混合）、`bone_sides` / `weight_side` / `cross_side_tris` | numpy、scipy |
| `kkfit/geom.py`、`uvrestore.py`、`bodymask.py`、`viz.py` | 最近点查询与网格平滑；按三角形匹配还原原始 UV0（逐序号、配准、逐岛、最近点）；身体遮罩（射线覆盖判定、UV0 栅格化、原生 `OverBodyMask` 与 KK_ChaAlphaMask 两种写法）；调试散点图 | numpy、scipy；`bodymask` 另需 Pillow，`viz` 需 matplotlib |
| `kkfit/waist_islands.py`、`kkfit/export_cmp.py` | 挂件比例检查：腰部每个网格岛「拟合后尺寸 /（源尺寸 × `body_scale`）」；新旧两份配置的部件几何导成 OBJ（KK 根空间，带抓取身体），给 `bl_render_cmp.py` 出对照图 | numpy、scipy（同 `build_char.py`，不跑 Unity） |
| `kkfit/kk_vanilla_bones.txt`、`kkfit/chars/watchcat.json` | 原版身体骨名清单（取自 KMT 示例 `example_bra.prefab` 的 `cf_j_root`）；一份完整的角色配置示例（路径已改成相对占位） | — |
| `bl_export_parts.py`、`bl_fbx_meshes.py`、`bl_inventory.py`、`bl_preview.py`、`bl_render_cmp.py` | Blender 里导出部件（静止姿态、形态键基形、循环 UV 与法线、权重）；FBX 网格导出（`upk_meshes.py` 调用）；盘点网格 / 材质 / 骨链；正背面 Workbench 预览；`export_cmp.py` 输出的新旧对照（前 / 侧 / 背，背面图里新版在左） | Blender 4.3（自带 numpy） |
| `upk_meshes.py`、`upk_renderers.py`、`upk_liltoon_dump.py`、`upk_fbx_extract.py` | unitypackage：源网格（二进制 `.asset` 用 UnityPy，FBX 经 Blender）；prefab 渲染器表（mesh guid + fileID → 每个子网格的材质）；全部 lilToon 材质的参数、贴图和贴图导入设置（同名材质按 prefab 引用取舍）；列出 / 解出 FBX | `upk_meshes` 要 numpy、UnityPy 和 Blender，其余标准库 |
| `liltoon_kk_patch.py` | 给 lilToon 2.x 的 BRP 着色器打 4 处 Unity 5.6 补丁（删假 Pass、注释 `ZClip`、关 `IDMASK`、共享采样器绑到两张隐藏贴图），幂等；锚点对不上时报错退出 | 标准库 |
| `liltoon_kk_features.py` | 按材质集算 lilToon 功能和贴图（`report`），改写 `ltspass_*.shader` 的 `LIL_FEATURE_*` 块（`apply`），`--ns` 给 Pass 着色器加按 mod 的命名空间 | 标准库 |
| `kk_liltoon_spec.py` | 把 `upk_liltoon_dump.py` 的输出转成 Unity 端 spec（拷贝贴图进 `Assets/<work>/Tex/`） | 标准库 |
| `unity/KKCharBuild.cs`、`unity/KKLilBuild.cs` | KMT 工程里的批处理构建：导入贴图、建 lilToon 材质、衣服 prefab（`ChaClothesComponent`、`BoneImplantProcess`、`DynamicBone`）或配饰 prefab（`N_move`），全部放 10 层，打 bundle | Unity 5.6.2f1 + KMT 工程（放进 `Assets/Editor/`） |
| `bundle_texcount.py`、`bundle_bonecheck.py`、`bundle_crossside.py` | 离线检查：每个着色器程序的贴图参数 ≤ 32；衣服渲染器只用原版骨或植骨；没有同时绑左右肢的三角形。不通过时退出码 1 | UnityPy |
| `ab_dump.py`、`ab_mono.py`、`ab_tree.py`、`ab_rest_mesh.py` | 看 bundle：类型统计、MonoBehaviour、材质着色器、蒙皮网格；DynamicBone / 植骨 / 衣服组件参数和贴图；prefab 层级、层、组件和蒙皮骨；某个 prefab 蒙皮网格的静止几何（prefab 根空间，可存 `.npy`，量第三方配饰尺寸用） | UnityPy |
| `pack_zipmod.py` | 打 zipmod（不压缩：bundle 已是 LZ4）：`manifest.xml`、`abdata/<bundle 相对路径>`（含遮罩 PNG）、`abdata/list/characustom/<CSV>`；打印 SHA-256 | 标准库 |
| `card_dump.py`、`card_edit.py`、`card_add_accessory.py` | 看卡（头、发、服装、配饰、扩展数据）；`base` 清空七套服装和相关插件数据、保留头和身体，`items` 按 `card_items.json` 放入 zipmod 条目并写 UAR；往某一套某个槽放一个配饰 | kkloader、msgpack |
| `studio/CcStudioCtl/`、`studio/st.py`、`studio/kst.ps1` | CharaStudio 插件（BepInEx，只在 CharaStudio 里加载）：读请求文件执行命令，不碰桌面；游戏机上的排队客户端；经 SSH 发请求的本地驱动 | 插件要 .NET SDK + net35 参考程序集；`st.py` 标准库；`kst.ps1` 要 pwsh、ssh、scp |
| `remote/me_set.py`、`remote/me_inv.py` | 经 OpenKK 的 MaterialEditor 控制器在 Maker 里改材质 float / 颜色 / 渲染队列 / 渲染器开关、撤销上一步；导出材质清单 | OpenKK-AI-Port 的 `kkchara.me_control`（不随包） |
| `remote/nullcheck.py <游戏目录>` | 在测试机上读最新的 KKChara 抓取，列出 "null ordered bone"（当前身体没有、衣服却绑着的骨）；先在 Maker 里 touch `UserData/KKChara/capture.request` | 标准库 |
| `cildump.py` | ilspycmd 起不来时的 .NET IL 反汇编（按 `类型::方法` 子串过滤） | dnfile、dncil |

## 环境变量

| 变量 | 谁用 | 含义 |
| --- | --- | --- |
| `KK_KMT_PROJECT` | `kkfit/build_char.py`（必需） | Unity 5.6.2f1 的 KMT 工作工程（KoikatsuModdingTools 的副本，里面有打过补丁的 lilToon 和 `Assets/Editor/KKCharBuild.cs`）。构建往它的 `Assets/<work>/` 写网格 JSON、贴图、缩略图、遮罩和 `spec.json` |
| `KK_UNITY` | `build_char.py --unity`（必需） | Unity 5.6.2f1 的 `Editor/Unity.exe` |
| `KK_STUDIO_DIR` | `studio/st.py`、`studio/kst.ps1` | `<游戏>/UserData/ccstudio`，插件的请求根。`st.py` 依次取 `--studio-dir`、`KK_STUDIO_DIR`、`<KK_GAME_DIR>/UserData/ccstudio`；`kst.ps1` 设了它（或 `-StudioDir`）才把它作为 `--studio-dir` 传过去 |
| `KK_GAME_DIR` | `st.py`（后备）、`remote/me_set.py`、`remote/me_inv.py`（必需） | 游戏根目录 |
| `KK_ME_MCP_SRC` | `remote/me_set.py`、`remote/me_inv.py`（必需） | OpenKK-AI-Port 的 `mcp/kk-maker-me-mcp/src`（里面是 `kkchara` 包） |
| `KK_STUDIO_HOST` | `studio/kst.ps1`（必需，或 `-SshHost`） | 装 CharaStudio 的机器的 SSH 别名 |
| `KK_STUDIO_REMOTE_DIR` | `studio/kst.ps1`（或 `-RemoteDir`） | 那台机器上放 `st.py` 和收件目录 `st/` 的文件夹，相对 SSH 登录目录，默认 `kkstudio` |
| `ME_OBJ` | `remote/me_set.py`（项目原有） | `Accessory` / `Clothing` / `Character` / `Hair`；`float` / `color` 默认 `Accessory`，`renderer` / `queue` 默认 `Character` |
| `PV_COLOR` | `bl_preview.py`（项目原有） | Workbench 的 `color_type`，默认 `TEXTURE` |

`CcStudioCtl.csproj` 的 `KKRef`（MSBuild 属性）要在命令行给：一个含 `CharaStudio_Data/Managed`、`Koikatu_Data/Managed`、`BepInEx/core` 的目录
（游戏本体，或从游戏拷出的这几个目录）。没给时构建报错退出。

`build_char.py` 缺变量时在写任何文件之前退出并说出变量名；`--help` 不需要变量。

## 命令

`build_char.py` 配置里的相对路径（`outDir`、`model`、`upk`、`dump`、`capture`、`thumbImage`、`extraSources`）**相对当前目录**解析，
所以把配置拷到自己的工作根目录、在那里运行。示例 `kkfit/chars/watchcat.json` 假定的工作根布局是：
`work/watchcat/{fbx,upk,dump}`（下面第 1、2 步的输出）、`work/capture/tpose`（T 姿态抓取）、`models/Karin_WatchCat/01_Front.png`（缩略图来源），
输出到 `build/karin_watchcat/`。`outDir` 会转成绝对路径再交给 Unity（Unity 的当前目录是 KMT 工程）。

```powershell
python -m pip install -r requirements.txt -r portable-kits/koikatsu/requirements.txt
$K = "$PWD/portable-kits/koikatsu/scripts"        # 在包根目录设好绝对路径，再切到自己的工作根目录
Set-Location <工作根>                              # 里面放拷过来并改好的 chars/watchcat.json
$B = '<Blender 4.3>/blender.exe'
$env:BLENDER_USER_RESOURCES = '<任务目录>/.blender_profile'     # 后台批处理不读用户自己的插件和偏好

# 1. 源模型（Optimized .blend / .fbx）：部件导出、盘点、预览
& $B -b --factory-startup --disable-autoexec --python $K/bl_export_parts.py -- <模型>.blend work/watchcat/fbx
& $B -b <模型>.blend --factory-startup --disable-autoexec --python $K/bl_inventory.py -- inventory.json
& $B -b --factory-startup --disable-autoexec <模型>.blend --python $K/bl_preview.py -- preview/wc 1600

# 2. unitypackage：源网格（原始 UV0）、渲染器表、lilToon 材质
python -B $K/upk_meshes.py <包>.unitypackage work/watchcat/upk $B
python -B $K/upk_renderers.py <包>.unitypackage work/watchcat/upk/renderers.json
python -B $K/upk_liltoon_dump.py <包>.unitypackage work/watchcat/dump
python -B $K/upk_fbx_extract.py <包>.unitypackage                # 只列出；再给一个目录就解出

# 3. lilToon：把上游 lilToon 的 Shader 目录拷进 KMT 工程后打补丁；看材质集要哪些功能
python -B $K/liltoon_kk_patch.py <KMT 工程>/Assets/lilToon/Shader
python -B $K/liltoon_kk_features.py report work/watchcat/dump/mats.json

# 4. 整角色（在工作根目录运行；配置里有 lilNs 时 --unity 先自动跑 liltoon_kk_features.py apply）
$env:KK_KMT_PROJECT = '<KMT 工作工程>'
$env:KK_UNITY = '<Unity 5.6.2f1>/Editor/Unity.exe'
python -B $K/kkfit/build_char.py --help
python -B $K/kkfit/build_char.py chars/watchcat.json                   # 几何、权重、UV、spec、清单 CSV、manifest、card_items.json
python -B $K/kkfit/build_char.py chars/watchcat.json --unity --pack    # 再跑 Unity 和三项检查，打 zipmod

# 5. 离线检查（--unity 时自动跑；打包后也可以单独查）
python -B $K/bundle_texcount.py <bundle>.unity3d          # 每个程序 ≤ 32 张贴图
python -B $K/bundle_bonecheck.py <bundle>.unity3d         # 衣服只用原版骨或植骨
python -B $K/bundle_crossside.py <mod>.zipmod             # 没有跨左右肢的三角形；可加渲染器名子串
python -B $K/ab_tree.py <bundle>.unity3d                  # 列出根；再给根名就打印层级
python -B $K/ab_dump.py <bundle>.unity3d
python -B $K/ab_mono.py <bundle>.unity3d

# 6. 打包与出卡
python -B $K/pack_zipmod.py <输出>.zipmod build/karin_watchcat/manifest.xml build/karin_watchcat/bundles <清单 CSV…>
python -B $K/card_dump.py <卡>.png
python -B $K/card_edit.py base <带头和身体的卡>.png base.png
python -B $K/card_edit.py items base.png <输出卡>.png build/karin_watchcat/card_items.json
python -B $K/card_add_accessory.py <输入卡>.png <输出卡>.png <guid> <清单 ID> <类别> <父节点> <服装号> <槽位> [名字]

# 7. 只做 lilToon 配饰（KKLilBuild）：kk_liltoon_spec.py 写材质和贴图，items 由调用方补进 spec
python -B $K/kk_liltoon_spec.py work/watchcat/dump <KMT 工程> <work> <KMT 工程>/Assets/<work>/spec.json <材质…>
& $env:KK_UNITY -batchmode -nographics -quit -projectPath <KMT 工程> -executeMethod KKLilBuild.Build -kkspec Assets/<work>/spec.json -logFile <日志>
```

`liltoon_kk_features.py apply <mats.json> <Shader 目录> [--ns 名字] [材质…]` 只改 KMT 工程里的那份，别在 lilToon 原始源码上跑。材质名带空格
（`belt 2`）时用参数列表传（`build_char.py` 就是这样调用的），经过 shell 会被拆开。每个 mod 用自己的 `--ns`：UsePass 在播放器里按名字解析，
两个 mod 都带 `Hidden/ltspass_*` 会互相串用。

### CharaStudio 插件

```powershell
# 源码拷到不同步的工作目录再编：bin/ 和 obj/ 写在 csproj 旁边
dotnet build <副本>/CcStudioCtl.csproj -c Release -p:KKRef=<游戏目录或参考副本>
# CcStudioCtl.dll 放进 <游戏>/BepInEx/plugins/CcStudioCtl/，启动 CharaStudio，等 UserData/ccstudio/alive.txt 出现

# 游戏机上：排队一个请求文件（一行一条命令）并等结果
python -B $K/studio/st.py req.txt 120 --studio-dir <游戏>/UserData/ccstudio
# 别的机器上：经 SSH 发（st.py 先放到那台机器的 <KK_STUDIO_REMOTE_DIR>/，收件目录 st/ 先建好）
$env:KK_STUDIO_HOST = '<SSH 别名>'
pwsh $K/studio/kst.ps1 shot1 180 "status" "init" "add <卡>.png" "cam 0 1 0 0 180 0 3 23" "shot final/a.jpg 2560 1440 2"
pwsh $K/studio/kst.ps1 rec1 600 -File rec.txt
```

请求写到 `<游戏>/UserData/ccstudio/req/<id>.txt`（先写 `.tmp` 再改名），结果在 `res/<id>.txt`：每条命令一行 `ok` / `ERR`，最后一行 `done`；
命令前加 `!` 时出错就停。命令：`status`、`listmaps`、`listanims`、`init`、`map`、`add`、`del`、`pos`、`rot`、`scale`、`anim`、`speed`、`pattern`、
`optparam`、`look`、`face`、`eyesopen`、`mouthopen`、`blink`、`hoho`、`hand`、`coord`、`clothes`、`cam`、`camget`、`light`、`hideguide`、`wait`、
`shot`、`rec`、`fx`、`rget` / `rset` / `rcall` / `rdump`（反射，根 `studio` `scene` `sysbtn` `cam` `maincam` `map` `info` `time` `render`
`quality` `cha<i>` `oci<i>` `go:<对象名>`）、`savescene`、`loadscene`。各命令的参数和拍摄经验见游戏知识里的 CharaStudio 页。

### Maker 里的 MaterialEditor 辅助

```powershell
$env:KK_ME_MCP_SRC = '<OpenKK-AI-Port>/mcp/kk-maker-me-mcp/src'
$env:KK_GAME_DIR = '<游戏目录>'
$env:ME_OBJ = 'Clothing'
python -B $K/remote/me_set.py color <材质名前缀> Color 1 0.5 0.5
python -B $K/remote/me_set.py renderer 'cf_hair_idol_b*' Enabled 0
python -B $K/remote/me_set.py revert
python -B $K/remote/me_inv.py inventory.json
```

这两个脚本要和游戏在同一台机器上跑：它们经 `<游戏>/UserData/KKChara` 下的队列文件和游戏里 OpenKK 的 ME 控制器插件通信。改动只在运行时生效，存卡才保留。

## 已验证的等价性

2026-12-23，本机（Python 3.14.0、numpy 2.5.2、scipy 1.18.0、Pillow 12.3.0）：项目原 `build_char.py`（只把 `PROJECT` 在运行时指到临时目录）
和便携版（`KK_KMT_PROJECT` 指到另一个临时目录）用同一份 WatchCat 输入（部件导出、unitypackage 导出、材质 dump、T 姿态抓取）各跑一次（不带 `--unity`）：
两边各写出 98 个文件，除 `spec.json` 里的两个临时根路径外逐字节相同，标准输出相同；便携版输出还与项目 v1.0.3 构建留在工作工程和构建目录里的
97 个文件（15 个网格 JSON、贴图副本、缩略图、鞋的遮罩、清单 CSV、`manifest.xml`、`card_items.json`、`report.json`、`used_materials.json`）逐字节相同，
`spec.json` 换掉工程和输出根路径后相同。`CcStudioCtl.csproj` 不给 `KKRef` 时报错退出，给了从游戏拷出的参考目录后零警告编译通过。

## 边界

- 不附带游戏文件、模型、贴图、bundle、卡、抓取数据、lilToon 或 OpenKK 的代码。
- **lilToon** 从上游自取（lilxyzw/lilToon，MIT License；项目用 2.4.1），拷进 KMT 工程后用 `liltoon_kk_patch.py` 打补丁；补丁只在 2.4.1 的 BRP 着色器上试过，锚点对不上会报错退出。
  `liltoon_kk_features.py` 的功能判定规则改写自 lilToon 编辑器代码 `lilToonSetting.cs` 的 `SetupShaderSettingFromMaterial`、`CheckTextures` 和
  `BuildShaderSettingString`（lilToon © lilxyzw，MIT License）；分发打过补丁的着色器时要带上 lilToon 的 LICENSE。
- **OpenKK-AI-Port**（zhenyan-ops，GPL-3.0）不随包：T 姿态抓取由它的桥接插件在 Maker 里产出，`kkcap.py` 只读它写出的文件格式
  （`body-native-snapshot.json`、`runtime-structure.json`、各渲染器的 OBJ）；`remote/` 的两个脚本运行时导入它的 `kkchara.me_control`。
- **KoikatsuModdingTools**（IllusionMods，MIT License）、Unity 5.6.2f1、Blender 4.3、BepInEx 与整合包插件（Sideloader、ModBoneImplantor、
  KK_ChaAlphaMask、MaterialEditor）都由用户自备。`KKCharBuild.cs` 用 KMT 里的组件存根和 `ModBoneImplantor.dll`。
- 构建器的默认值是 Karin 系 VRChat 模型的：人形骨名（`Hips`、`UpperLeg_L`、`MiddleProximal_L`…）、`faceMesh` = `Body`、`bodyMesh` = `Body_base`、
  植骨父节点表 `IMPLANT_PARENT`、KK 皮肤队列 2350；拟合边距、遮罩阈值、物理参数是三套 Karin 服装的数值（`case-derived`）。
- `manifest.xml` 的 `<author>` 和 `card_items.json` 的作者默认是项目发布者的署名，用配置键 `author` 改（`card_edit.py items` 读 `card_items.json` 里的
  `author`）；`card_add_accessory.py` 在 UAR 条目里写的 `Author` 是固定的（只是说明字段，解析看 GUID）。示例配置的 `guid`、`modName`、`listPrefix`、
  `bundle`、`thumbBundle`、`lilNs` 也带着同一个署名，做自己的 mod 时都要换。
- `upk_liltoon_dump.py` 读 `m_Floats`、`m_Ints`、`m_Colors` 时漏掉每一节的第一项（lilToon 材质里是 `_AAStrength` 和
  `_AudioLinkDefaultValue`）：节内匹配要求每项前面有换行，而第一项紧跟在节名那一行后面。没写进 spec 的属性在 Unity 里保持着色器默认值。
  项目的 dump 也是这样产出的，便携版没有改，以便与项目输出逐字节一致；要修就在 `section()` 返回的内容前补一个换行，并重新 dump。
- `kk_liltoon_spec.py` 只写材质和贴图；KKLilBuild 的 `items`（网格 JSON、prefab 名、缩略图）由调用方补，项目里做测试件用的那个脚本没有收进来。
- `build_char.py --unity` 遇到 Unity 5.6 首次导入时的 renderer-handle 崩溃会自动重跑一次。
- 没有迁入：项目里只对一台测试机有意义的包装（`*.cmd`、`lock.ps1`、`remote_jpg.ps1`、`remote_kk_inventory.ps1`、`remote_pack_kkref.ps1`、`kkshot.sh`、
  `kkcap.sh`）、SB3UGS 插件的批量编译脚本 `compile_sb3_plugins.ps1`、Blender 插件安装脚本 `blender_enable_addons.py`，以及另外两份角色配置
  （它们和 WatchCat 的配置同一格式）。
- 便携版没有在 Unity、Blender 或游戏里重跑；实机结论来自项目用原脚本做的构建（见游戏知识）。合成数据测试见 `tests/test_portable_tools.py` 的 `KoikatsuTools`。
