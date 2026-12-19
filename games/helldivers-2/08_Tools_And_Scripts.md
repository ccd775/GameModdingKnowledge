# 工具与脚本

工具能运行，不等于格式兼容。每个项目锁定工具版本、commit 和可执行文件 / 脚本的哈希，并用冻结的参考三件套
做兼容性探针。

下文列出的案例脚本都留在各自的项目目录里，不随本库发布，这里只记脚本名、职责和复用时要注意什么。
本库 [便携包](../../portable-kits/helldivers-2/README.md) 里有的脚本，直接链过去。

## 1. 工具分工

| 工具 | 用途 | 证明不了什么 |
| --- | --- | --- |
| Blender 4.2 LTS | 场景、网格、权重、UV、姿态、离线渲染和 Python 自动化 | 游戏的外部驱动、最终归档是否正确 |
| AQ Modified / ArchiveQT | HD2 Unit / Material / TextureMap 的导入、导出和归档读写 | 运行时的 shader / 动画是否正确；Unit 保存时会规范化部分字段 |
| HD2SDK CE | Stingray / HD2 资源结构与序列化库 | 版本不匹配时不能盲写当前游戏的资源 |
| FileDiver CLI | 当前游戏的归档 / FileID 映射和资源提取 | 参考 Unit 的制作文件与编译成品之间的对应 |
| DirectXTex `texconv` | DDS / BC7 / sRGB / alpha 的编码与解码 | 头正确不代表解码后的像素正确 |
| Armor LUT / splat 脚本（§3.4） | Armor LUT 机制、Piece 归属、IdMask / LUT、UV 接口、同 ID 注入和运行时矩阵 | 静态闭包不能提升为任务内 splat 通过 |
| PowerShell | 哈希、路径、进程、文件清单和串行流水线 | 不适合用宽泛的 glob 做部署 / 回滚删除 |
| Python | 二进制报告、确定性 ZIP、差分和统计 | 不要用临时的字符串解析去读结构化资源 |

## 2. 复现基线（New_SR24 V21 R2）

| 工具 | 版本 / commit | 位置 |
| --- | --- | --- |
| Blender | `4.2.23 LTS`，build `d0cbe84903e8` | 工作区公共目录里的便携版 |
| AQ Modified | `2.4.3`，commit `28b775689270ee079a3df007a691e9d7db4b277d` | Blender 插件环境 |
| HD2SDK CE | `3.9.6`，commit `c90e2f4088e444953899b8338711548e9d9c222c` | 项目 `Work/tools/` |
| FileDiver | `0.7.35` | 项目 `Work/tools/` |
| texconv | DirectXTex；新项目要记录实际的 EXE 版本和哈希 | 项目或公共工具目录 |

这是复现用的基线，不是「推荐最新版」。升级任何一个工具，先建新的环境矩阵：先只读解析冻结的参考三件套，
再在隔离目录里做往返。

## 3. 案例脚本

### 3.1 Karin Nyako RE2310：RefBindAxis

本库语义轴、肢体、shape key、原版盔甲隐藏和槽位方法的主要案例实现。肩部做法（上臂根闭合到原生肩关节）已被
[骨架与权重](03_Rigging_Weights_Deformation.md) §5.8 取代，复用时不要沿用脚本里的肩部映射。脚本里仍写着角色名、对象清单、FileID 和阈值，
不能直接拿来运行。

| 脚本 | 职责 | 可以复用的方法 |
| --- | --- | --- |
| `nyako_ref_bind_axis_retarget_v5.py` | rest 到 bind 的转换 | 有符号语义 basis（`+Y -> +X`）、最短弧旋转、骨段缩放、末端继承线性变换、法线 inverse transpose |
| `build_nyako_re2310_ref_bind_axis_v5.py` | 制作阶段构建 | 保存的 shape key current mix、游戏空间的肩部分件、每个面唯一的分件归属 |
| `audit_nyako_ref_bind_axis_geometry_v5.py` | 几何审计 | 有符号轴、完整三维镜像、前后方向、骨段闭合、shape key / 头盔闸门 |
| `compile_nyako_re2310_ref_bind_axis_v5.py` | 编译 | 覆盖全部可见 LOD、微米级隐藏占位、槽位归属、AQ 保存 / 回读 |
| `audit_compiled_ref_bind_axis_v5.py` | 编译后二进制审计 | 从最终 Unit 重算 bind 轴、镜像、腿链和隐藏合同 |
| `verify_nyako_re2310_ref_bind_axis_v5.py` | 独立验证 | 不复用 builder 内存状态的 AQ 回读与闭包检查 |

脚本里的 `0.2585172355 m` 包络、角色 / Unit 数、骨映射、占位大小和门限都是 `case-derived`。复用前把它们移到新项目的
合同里，用新的 Ref / 目标重新测量。

### 3.2 Karin Umbrella：完整载体与肩骨折叠

补充多目标完整 Unit、多对一肩骨和骨盆桥接。v2 只到 `offline-accepted`，不能当作实机验收过的模板直接复制。

| 脚本 | 职责 | 可以复用的方法 |
| --- | --- | --- |
| `umbrella_ref_bind_retarget_v2.py` | bind 转换 | UpperArm 为锚、保留载体 roll、最小闭合摆动、左右同一 basis、法线 inverse transpose |
| `build_umbrella_rs_candidate_v2.py` | 制作阶段构建 | Shoulder / UpperArm 多对一、游戏空间的分件归属、`torso -> hip -> leg`、共享权重行 |
| `compile_umbrella_rs_v2.py` | 可见 Unit 编译 | 每个角色一个载体、只编译一次、克隆完整 Unit、锁定 TransformInfo / 核心骨 bind |
| `package_umbrella_rs_v2.py` | 替换包打包 | 精确的旧三件套哈希闸门、只排除被替换那一版的全局碰撞扫描、确定性 ZIP |

脚本里的载体 FileID、肩部包络、骨盆切分、Material / TextureMap ID 和旧版的已安装哈希全部是 `case-derived`。
完整失败链见 [Umbrella 案例](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)。

### 3.3 Karin SSF：自然缝与 DS42 归属 Unit 克隆

流程是：先审计自然权重，只保留下半身必要的缝编辑，按 DS42 归属 Unit 编译并克隆，最后回读骨调色板和数据。
v4 经用户实机验收（`runtime-confirmed`）。

| 脚本 | 职责 | 可以抽出来的做法 |
| --- | --- | --- |
| `build_ssf_fs37_sc15_candidate_v4_ds42.py` | 制作阶段构建 | 从冻结的参考合同读取归属 / 骨调色板 / 投影；肩部不做分件后编辑；其他缝逐个接口处理 |
| `audit_ssf_v4_shoulder_seam.py` | 肩部姿态审计 | 中立姿态固定对应点、明确排除 clavicle 的只转 shoulder 的差分姿态、缝间隙 + 相邻边长比 + 运动覆盖 |
| `compile_ssf_fs37_sc15_v4_ds42.py` | 可见 Unit 编译 | 每个身体角色在归属 Unit 各 LOD 的实际下标里只编译一次，保存 / 回读后完整克隆到目标；头盔用目标原生 Unit 作为例外 |
| `audit_ssf_v4_compiled_ds42_palettes.py` | 编译后审计 | 最终语义骨调色板、已用顶点组覆盖、全 LOD 的 shoulder / thigh 链、同角色完整 Unit 数据一致 |
| `build_ssf_private_namespace_v4.py`、`package_ssf_fs37_sc15_v4.py` | 命名空间与打包 | 带版本的私有资源、对已安装内容做完整 ID / high32 扫描、严格的贴图总量预算、确定性三件套 ZIP |

脚本里的 171 点、DS42 归属 FileID、FS37 / SC15 目标、patch 编号、贴图尺寸和阈值全部是 `case-derived`。复用时保留
报告字段和「失败就停」的顺序，替换项目合同，不抄常量。完整失败链见 [SSF 案例](case-studies/Karin_SSF_FS37_SC15.md)。

### 3.4 Armor LUT / splat

做 Armor LUT / splat 前，先读当前项目自己的工具说明和对应症状的排障条目（[排障手册](07_Troubleshooting_Playbook.md) §5）。
本库只总结已在项目里复核过的结论。

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| [`inspect_patch.py`](../../portable-kits/helldivers-2/scripts/inspect_patch.py) | 只读清单、结构验证、非流式 DDS 反提取 | 要求三件套齐全 |
| [`inject_runtime_lut.py`](../../portable-kits/helldivers-2/scripts/inject_runtime_lut.py) | 按完整覆盖映射做确定性的多目标同 ID LUT 注入 | 先 `--dry-run`；映射格式见便携包说明 |
| [`collapse_lut_rows.py`](../../portable-kits/helldivers-2/scripts/collapse_lut_rows.py) | 有证据时，构建全 mip 各行相同的 LUT 探针 | 只接受 23×8 / 5 mip 的格式，新格式要重新审计 |
| [`copy_unit_uv_channels.py`](../../portable-kits/helldivers-2/scripts/copy_unit_uv_channels.py) | 在材质范围内复制兼容的 UV 分量 | 只有 shader / UV 接口已证明时才用 |
| [`stingray_archive.py`](../../portable-kits/helldivers-2/scripts/stingray_archive.py) | 上面几个脚本共用的归档解析与结构校验库 | — |
| `audit_id_mask_array.py` | `IdMasksArray` 行权重证据 | 没收进便携包 |

UV 的两类操作解决的是不同的采样器，不要合并成「复制三套 UV」：

- New_SR24 V22 没有把 UV0 直接复制到 UV1，而是用项目脚本 `write_karin_v22_body_oblique_uv1.py` 给身体顶点生成连续的
  斜投影，并逐三角形证明不退化。
- 用户实机截图随后暴露出独立的 DecalSheet UV2 缺口。V23 用通用的 `copy_unit_uv_channels.py` 在两个身体 Material 范围内
  做 UV0 → UV2，同时保持 UV1。

### 3.5 New_SR24 V24 / V25 的专用脚本

下面的 FileID、GPU 偏移、资源数和预期哈希都是 `case-derived`，只有方法和顺序可以复用。

| 脚本 | 职责 | 可以复用的方法 |
| --- | --- | --- |
| `audit_karin_v24_helmet_lut_ownership.py` | 从当前 customization 快照证明 Helmet 的 Piece / LUT 归属是独立的 | 先枚举全部 kit type，再以可见 Unit 为终点闭合覆盖 |
| `build_karin_v24_head_splat_candidate.py` | 只迁移头部 hybrid 材质、头部 UV1 / UV2 和 Helmet 同 ID LUT | 单一范围的改动 |
| `verify_karin_v24_helmet_splat.py` | 检查 40 个资源、DDS 接口、59,300 个头部顶点、精确差分和整档往返 | — |
| `generate_karin_v25_opaque_head_decalsheet.py` | 锁定源 DDS / PNG / texconv 哈希，保留 RGB、固定 alpha=255，做 BC7 回读的 alpha 和 RGB PSNR 闸门 | 跨 shader 迁移前重新分类 alpha 通道的语义，并解码验证 |
| `verify_karin_v25_opaque_head_decalsheet.py` | 从两个独立候选证明只改了指定 TextureMap 的 GPU 数据；验证 40 个 SDK 资源、归档里 DDS 头 / 数据的差异和整档往返 | 同上 |

### 3.6 通用脚本

打包、部署、复现、命名空间审计等通用脚本见 [工具目录说明](tools/README.md)。其中打包、部署和复现脚本参数化程度较高；
V17–V21 的 builder 和硬编码了 draw / 对象的脚本只作算法范例，不能直接套到新项目。

## 4. Blender 后台执行

```powershell
& '<BLENDER_EXE>' --background '<INPUT_BLEND>' --python '<SCRIPT.py>' -- `
  --report '<NEW_REPORT.json>' <other-args>
```

- Blender 的参数写在 `--` 前面，脚本的参数写在 `--` 后面。
- 用到 AQ 的脚本，启动后先验证插件模块和版本。
- 默认不加 `--factory-startup`，它可能让 AQ 没注册。
- 保存场景的脚本只写新的候选路径，不能覆盖用户的源 / 参考 Blend。
- 只读审计在运行前后核对输入 Blend 的哈希。
- 脚本需要临时的 Armature Modifier / 对象 / 组时，保存前清理掉，并验证制作合同。

## 5. AQ 串行队列

下面这些任务不能互相并行：

- 归档合并。
- Material / TextureMap 改写。
- AQ 资源 load-save 审计。
- 整档往返。
- 任何在共享 TEMP 里做的贴图解码 / 编码。

纯只读、完全不经过 AQ 临时文件的几何 / JSON 分析可以并行。拿不准就串行。

给 AQ 进程建独立的临时目录，并显式设置：

```powershell
$env:TEMP = '<fresh-project-temp>'
$env:TMP = '<fresh-project-temp>'
```

路径用当前项目里新建并确认过的目录，不要拿系统变量名去存别的含义，也不要让多个进程共享同一个路径。

## 6. 后台脚本、BlenderMCP 与桌面自动化的分工

- 可重复的网格、权重、姿态、AQ 编译和报告任务，优先用 `--background --python`。命令、输入哈希、报告和退出码
  比 GUI 操作更适合长线复现。
- BlenderMCP 或 Blender 界面适合交互观察、探索骨骼 / 材质和一次性的人工修形。结论稳定后要转写成脚本或精确的
  操作清单，并用保存后的 `.blend` 哈希和独立审计固定下来。
- `control-special-windows-apps` 这类桌面控制，只在普通的截图 / 输入路径操作不了 DCC、DirectX 游戏或特殊窗口时用。
  它是交互通道，不是模型、归档或运行时正确性的证据。
- 通过 Steam 启动游戏、写游戏的 `data` 目录、控制游戏界面，是三件需要分别授权的事。有桌面控制能力不代表得到了其中任何一项授权。
- 界面截图要记下对应文件 / 已部署三件套的哈希。不能只凭窗口标题、Mod 名或 patch 编号判断当前加载的是哪个候选。

## 7. FileDiver

FileDiver 用来从当前游戏版本建立归档 / FileID 映射：

- 解析前记录归档的 magic / 签名、版本和文件大小。解析器不认识新签名时就停下，不能把「0 个条目」或异常字段解读成目标不存在。
- 记录 CLI 版本和 EXE 哈希。
- 输出到 `Work/` 下的新目录，不写游戏的 `data`。
- 资源路径和 FileID 从当前游戏重新提取，不沿用几个月前参考 Mod 的映射。
- 结果做成机器可读的清单，不要只靠终端输出或人工记的文件名。

参考 Mod 的旧三件套能被 FileDiver / AQ 解析，不代表它能直接当当前游戏的目标编译基线。

反过来也一样：当前游戏的归档更新成工具还没证明支持的新容器时，不能临时用它替换已锁定的载体。把「当前目标的身份 /
读取方映射」和「已证明的制作 / bind 载体」分开记录来源，分别记格式兼容风险。Umbrella 构建期间观察到当前基础归档的
DSAR 签名和旧命名有变化，但没有独立的格式报告，所以这只是 `case-derived` 的观察，不能当作通用格式事实。

## 8. texconv

- 锁定 EXE 的版本 / 哈希和完整命令行。
- 输出目录每次新建，避免捡到旧的 DDS。
- BaseColor 明确 sRGB，数据贴图明确线性。
- 稀疏 alpha 评估或使用 `-sepalpha`。
- 逻辑不透明的 BC7 另做保 alpha 的探针；必要时用 `-bc x -aw 1000`，要求解码后的 alpha min / max 正好满足合同。
- mip 数、尺寸、format 与目标 TextureMap 的合同一致。
- 隔离编码两次，逐字节比较。
- 解码后统计亮度、alpha、ROI 和边缘像素。

原理和案例见 [材质、贴图与私有资源 ID](04_Materials_Textures_Namespace.md) §4–§6。

## 9. Blender 注册的插件与冻结的 SDK 版本不一致

本机 Blender 可能注册着一个 AQ 版本，脚本又动态加载另一个冻结的 HD2SDK。两边的 `Hd2ToolPanelSettings` 属性集不同时，
Material 的 `entry.Save()` 会因为界面 PropertyGroup 缺字段而失败。这不是资源坏了：

- 记录两个 `__init__.py` 的哈希 / 版本。
- 用冻结 SDK 底层的 `StingrayMaterial.Serialize` 比较 main 数据。
- Texture 照常 `Load/Save`，Unit 只做 load。
- 最后对整个 StreamToc 三件套做往返，要求逐字节一致。
- 报告里写明用的是这种分层验证，不能声称执行了实际没执行的界面级 Material Save。

## 10. PowerShell 哈希与进程检查

只读示例：

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '<PATH>'
Get-Process -Name helldivers2 -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath '<GAME_DATA>' -File |
  Where-Object Name -Like '<ARCHIVE>.patch_*'
```

部署 / 回滚用参数化、带哈希硬闸门的脚本。不要拿 `Get-ChildItem` 的结果去拼跨 shell 的删除命令。

## 11. 脚本分层与从项目脚本里抽取

每个项目按职责分开：

```text
inspect_*     只读探索，不出接受结论
analyze_*     统计 / 建立假设
build_*       从冻结输入生成新候选
compile_*     制作文件 -> 可见三件套
patch_*       单字段 / 单资源改写
merge_*       显式来源合并
audit_*       独立硬闸门与报告
validate_*    视觉 / 像素 / 姿态验证
package_*     确定性 ZIP
deploy_*      明确授权后的安全写入
verify_*      独立复现与最终确认
```

脚本拒绝覆盖已有输出，记录输入 / 输出哈希，闸门失败时返回非零退出码，报告里保持
`accepted == all(required_checks)`。

把项目脚本改成可复用的版本时：

- [ ] 去掉角色名、版本号和旧的 JSON schema 常量。
- [ ] 参数化归档 ID、patch 编号、目标 / 参考 Unit 的 FileID。
- [ ] 参数化对象、LOD、体型和局部骨调色板清单。
- [ ] 删掉硬编码的 draw 数、材质出现次数和资源数。
- [ ] 阈值移进项目合同，记录校准来源。
- [ ] 允许变化 / 必须冻结的范围写成输入清单。
- [ ] 绑定上游报告的 schema、路径、哈希和接受状态。
- [ ] 所有输出用独占创建，不覆盖。
- [ ] 失败时不留下会被误认成正式候选的 `Output` 文件。
- [ ] 在冻结的小样本上测成功、失败、输入变化、目标被占用等情况。

## 12. 网上资料的用法

社区论坛和 Mod 页面适合发现工具、版本变化和已知症状，但代替不了对当前资源的审计：

- 保存页面 URL、发布日期、适用的游戏 / 工具版本和结论摘要。
- 格式和插件行为优先用官方 / 项目源码和本地二进制验证。
- 下载的工具记录来源、版本、哈希，隔离测试。
- 社区说「能用」不等于本项目实机通过。
- 发布日期早于当前游戏更新的工具 / 教程，要重新做兼容性探针。

## 13. 社区工具链：一体化护甲系统（IAS）与 lilToon 材质插件（2026-12）

本库的案例都走 AQ Modified 2.4.3 路线，没有用过下面这套工具。这里只记录 2026-12-16 核对过的入口和版本，
供以后评估；用之前仍按 §2 的做法先做兼容性探针。

- **HD2 Integrated Armor System（IAS）**：作者 AQ_Ex（GitHub `Estecsky`）。2.x 是原生 patch 加游戏内 Lua 5.1；
  1.x 时代的 `HD2IndependentRig.addon64` / Bingus 路线已经废弃。
- 工具仓库：[HD2SDK-AQ-Edition](https://github.com/Estecsky/HD2SDK-AQ-Edition)、
  [HD2-BatchTool](https://github.com/Estecsky/HD2-BatchTool)、
  [HD2-PhysBoneTool](https://github.com/Estecsky/HD2-PhysBoneTool)、
  [AQ_Toolkit](https://github.com/Estecsky/AQ_Toolkit)。
- 教程只有 B 站视频：`BV11oa66ME5g`（制作速通，IAS 1.x 时代，作者提醒流程可能已变）、`BV13ya667EtR`（1.x 安装）、
  `BV1nJCczhEWF`（2.0 发布与安装，2026-12-08）。
- **lilToon → HD2 材质插件「天才の材质工坊」**：作者 MCの黑白，
  [MCBlackWhite/hd2-material-workshop](https://github.com/MCBlackWhite/hd2-material-workshop)（只发 release，AGPL）。
  教程 `BV1BLkezEEhG`（2026-12-05 发布版）；更早的内测流程见 `BV1jvsQ6qEHY` 第 2P。
- 当时能用的 IAS 2.x 制作环境：便携 Blender 4.3.2，用独立的配置目录装 AQ SDK 2.7.3、BatchTool 0.9.6、
  PhysBoneTool 0.9.7、材质工坊 0.4.111（插件在 Blender 4.0.2 / 4.3.2 上验证过），另需 Unity 2022.3.22f1。
  IAS 1.x 时代的环境（AQ 2.5.3）已过时。
- 2026-12 起 PB Runtime 的 lilToon 选项实际用了材质工坊 0.4.111。它的编译器结构（第 4 步 = E59 / E60、forward 宿主、
  `TEXCOORD24` 里的 UV0 / UV1）和在编译结果上加原生 splat 的补丁工具 `ltsplat` 见
  [材质与命名空间](04_Materials_Textures_Namespace.md) §14。工具是 AGPL 派生，放在 `Mods\HD2\lilToonSplat\tool\`，不进本库。
