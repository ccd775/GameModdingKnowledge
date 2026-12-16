# 案例：Ramune（SilkKitsune 和服 / VRM 外观）替换宫本武藏

> 范围：VRChat 向 avatar 的两种来源（FBX：SilkKitsune 和服；同一角色的 VRM）替换普通形态
> `ch001_00` / `ch001_01` 与鬼形态 `ch001_50`，带次级物理、面部表情和 LilToonRE 材质层。
> 证据边界：正式版 App `2638890` / build `24769601`，2026-12-12 至 2026-12-13。
> 工具：REFramework nightly `01470`（测试开始时游戏里没有任何 Mod；当天稍后改用用户自己经 Fluffy
> 装的 REFramework，`dinput8.dll` 与 `01470` 逐字节相同，散装加载已开）；RE Mesh Editor `0.66`（加本作的显式版本映射，见
> [技术合同 §2](../TECHNICAL_CONTRACTS.md)）；Blender `4.5.12 LTS`（全部构建）；Blender `4.2.23` +
> VRChatAvatarFBXOptimizer `v2.9.1`（只用于后来放弃的优化器尝试）；项目自写的 blend shape 编解码器与
> GLB 读取器。
> 状态（逐项见文末清单）：普通形态 `runtime-load-pass`（agent 在本机实机自测）；VRM v0.1.2 的自发光
> 强度 `runtime-confirmed`（用户自己在游戏里看过，只针对这一项）；鬼形态在游戏里**从未看到过**。
>
> **许可边界**：模型的 VRM 元数据写明个人、非营利使用，不允许再配布，不允许改变；和服与头发另有
> Booth 商品条款。发行包只供用户个人使用，随包 README 写明不得分享。本页只记录方法与引擎结论，不含
> 模型、贴图、表情数据、母材质或发布包，也不说明获取方式。

## 版本轨迹

| 版本（日期，文件数） | 改动 | 证据 |
| --- | --- | --- |
| SilkKitsune v0.1.0（12-12，基础版 41 / LilToonRE 版 45） | FBX 原样进 RE 管线；全新材质名；32 个 FACS 通道承载表情；3 LOD 脸；每种形态 48 条链 | 普通形态 `runtime-load-pass`（agent）：材质、脸与眨眼、眼镜、链摆动、LilToonRE 外观；鬼形态、`ch001_01` 槽未见 |
| VRM v0.1.0（12-12，47） | VRM 外观，只出 LilToonRE 版；左耳后头花、刘海、胸部加物理；屏蔽武藏的御守 | 普通形态 `runtime-load-pass`（agent）：LilToonRE、脸与眨眼、渐变发、链摆动、未见胸部穿模、御守消失。之后用户在祈祷过场的截图里看到指尖反翘：末节指骨这一项 `runtime-rejected` |
| v0.1.1（12-12，三个包，43 / 47 / 47） | 末节指骨修复；两个 SilkKitsune 包补上御守屏蔽 | `offline-accepted`：要测时用户正在玩，没有进游戏 |
| VRM v0.1.2（12-12，47） | 自发光加强：FLOOR 0.2→0.8，FLATTEN 0.15→0.45 | 用户自己在游戏里看过，认可并要求打包：发光强度 `runtime-confirmed`；其余内容沿用 v0.1.1，没有被单独签收 |
| VRM OwnSkeleton v0.1.0（12-13，48） | 改写 fbxskel 平移，保留她自己的比例；作为 v0.1.2 旁边的独立包 | `offline-accepted`，没有在游戏里运行；离线已预测合掌与双手握持会交错 |

- 身份摘要（发行 ZIP 的 SHA-256 前 8 位）：SilkKitsune v0.1.0 基础版 `8D1462C6`、LilToonRE 版
  `ACD1A64B`；VRM v0.1.0 `065FAA1D`、v0.1.2 `D3629FB2`；OwnSkeleton v0.1.0 `53F82979`。
- 所有包替换同一组槽位，互斥，只能装一个。SilkKitsune LilToonRE 版与 VRM 包的私有母材质还用了同一组
  文件名（[技术合同 §9](../TECHNICAL_CONTRACTS.md)）。
- v0.1.x 的骨表保持武藏的原生 rest，四肢几何拉到他的关节上（武器、IK、地面接触需要）。这正是女漂泊者
  第一版被否决的做法；Ramune 这边没有被否决，OwnSkeleton 是用户后来额外要的一版。

管线（项目脚本，不在本库，只列名字）：`prepare_source.py` / `prepare_vrm.py` → `compose_pages.py` →
`make_contract.py` → `build_meshes.py` → `build_textures.py` / `build_materials.py` → 脸：`lod3_face.py` →
`inject_face.py` → `add_face_pivots.py` → `build_chains.py` → `wots_liltoon.py` + `apply_liltoon_wots.py` →
`collapse_mesh.py`（屏蔽件）→ `local_test.py` / `game.py`（实机）→ `package_release.py`。

## 源模型与优化器：放弃优化器，原样进管线

- 源：25 个 Mesh、115,425 顶点、217,076 三角形、611 骨、19 材质、3,151 个 shape key；身高小
  （Hips 0.770 m），统一缩放 ×1.3242 到武藏的 Hip。`Body2` 有 152 个无权重顶点，取最近有权重顶点的权重
  （最远 29.5 mm）。
- VRChatAvatarFBXOptimizer `v2.9.1` 跑了三次，**工具自带的校验**都没有通过（离线拒绝）：
  - 合图模式：一个**没有贴图**的纯色金色材质，UV 条带在同一个岛内部自己折回，3,791 处重叠；分区上限
    从 8 提到 16 也没用。整岛平移分不开岛内的重叠。
  - 不合图模式：`canonical_root_pose_follow` 失败，Hips 旋转时只有 56 % 的 `Body2` 顶点跟着转 —— 权重落在
    无父级的臀部骨和一整条重复的躯干骨链上。
- 决定：原 FBX 直接进 RE 构建。骨骼合并本来就是 RE 构建要做的事：所有权重落到武藏的原生骨表 + 追加链骨；
  `Shoulder_L` / `Shoulder.L` 两种拼写映射到同一原生关节，重复躯干映射到 Spine / Neck / Head，无父级臀部骨
  映射到 Hip。
- 贴图：五张 4096 页，每张源贴图**整张**放进一个格子（16 px 边缘外扩），只缩放、平移 UV，**不重烘**；
  无贴图的纯色材质塌到一个色块上，它的 UV 折叠因此无所谓。
- 皮肤页按 MToon 制作，接近 1.0 白，在游戏光照下被削成平白；构建时皮肤与脸页 albedo ×0.75（线性）。

不能推广的部分：优化器失败的原因是这个模型的具体拓扑与骨架。换一个模型应当先重试优化器；只有它自带的
校验不过、且失败项在 RE 构建里本来就会被处理（骨骼合并、整张贴图分页）时，才绕开它。

## 表情：写进原生 FACS blend shape 通道

格式与通用合同见 [技术合同 §8](../TECHNICAL_CONTRACTS.md)，这里只记本例。

- RE Mesh Editor `0.66` 读写不了本作的 blend shape；社区 fork `RE-Mesh-Editor-MeshFixes` `v0.71` 只能按 RE9
  布局读出头部，读不了本作的数据区。于是自写了编解码器（解码 / 剥离 / 注入 / 校验），在原生脸和两套原生
  身体上做「剥离再注入」逐字节一致。
- 原生 `eyeClosed_L` 平均只让上眼睑移动 +0.005 mm，**并不闭眼**（闭眼靠关节）。本例的脸只绑 Head，所以
  源模型的完整表情 shape 直接写进 FACS 通道，而不是指望游戏的关节动画。
- 32 个主通道承载源模型的 VRoid 表情（眨眼、眉、颊、唇、下颌），其余通道为零；一个 active target 覆盖
  脸部 4 个 submesh；回读误差 ≤ 1 个量化步（0.26 mm）。
- RE Mesh Editor 导出时在 UV 缝上拆点，注入时按**同一 submesh 内的位置**把文件顶点匹配回去（缝两侧的
  复制点拿同一个 delta）。
- 鬼形态的脸原本没有 blend shape 段，按同一套 261 通道布局注入，离线校验通过；游戏里没有看过。
- 实机（agent，普通形态）：眨眼可见；待机时眉毛略降、嘴唇微张、露出牙齿 —— 游戏在驱动这些通道。
  嘴唇微张写进了随包 README 的已知限制（游戏待机时也开着少量下颌 / 嘴唇动作，而源模型的嘴形比武藏的修正
  量大）。表情幅度够不够，用户没有单独确认。

### 脸全黑：LOD 数

第一次带 blend shape 段的脸在游戏里**整张纯黑**。逐项排除（agent 实机，普通形态）：

| 假设 | 检验 | 结论 |
| --- | --- | --- |
| delta 数据错 | 所有 delta 置零，仍然全黑 | 拒绝 |
| 缺少原生的分组 pivot 块 | 照原生补上 pivot 块与 content flag `0x8`，仍然全黑 | 拒绝（这一块之后一直保留，未证明必要） |
| LOD 数不够 | 原生 blend shape Mesh 都有 6 个 LOD，法线重算表覆盖 LOD0–2（标记 3）；我们的 Mesh 只有 1 个 LOD（标记 1） | **成立** |

- 只把标记改成 3、Mesh 仍是 1 个 LOD：游戏加载时崩溃。所以这个标记就是表覆盖的 LOD 数。
- 修法：重新导出脸，LOD1 / LOD2 是 LOD0 的逐顶点精确复制，再按 3 个 LOD 写表。之后脸、眼睛、眼镜都正常
  （`runtime-load-pass`）。女漂泊者案例照此做 3 LOD 脸，同样正常。

## 材质与 lilToon 移植

- 普通形态的 `00` / `20` / `ch001_01_00` 槽用**全新**材质名（从已证明可用的头发材质记录克隆），没有再出现
  身体近黑（[技术合同 §7](../TECHNICAL_CONTRACTS.md)）；脸保留原生脸材质名。鬼形态按页克隆鬼武者原生材质，
  特效贴图置空。
- LilToonRE 方法（私有母材质的 `PS_GBuffer` DXIL 补丁，与 RE4 同源）移植到本作时有三处不同，见
  [技术合同 §9](../TECHNICAL_CONTRACTS.md)：游戏请求的母材质后缀；补丁容器只能原位放回；每个容器后的
  8 字节缓存键。
- 用到的母材质：普通形态 `PL_Hair`（13 个材质）、`PL_Skin`（脸）；鬼形态 `Onimusha_Skin`（7）、
  `Onimusha_Cloth_Alpha`（3）。鬼形态的两个在游戏里没有看过。
- VRM 的 MToon 没有 matcap、边缘光、自发光或 UV 动画，外观靠阴影色（每个材质 shade/base 都是
  0.638 / 0.604 / 0.674）与 toony 0.95。G-buffer 看不到灯光，所以用 LilToonRE 的「阴影色底」：
  `RT0 += albedo·tint·FLOOR`，`RT1 *= 1 − FLATTEN`。
  - SilkKitsune 与 VRM v0.1.0 / v0.1.1：FLOOR 0.2 / FLATTEN 0.15，实机偏平、略带淡紫（agent）。
  - VRM v0.1.2：FLOOR 0.8 / FLATTEN 0.45。0.8 × 阴影色 ≈ 0.5 的有效底亮，与用户此前接受过的女漂泊者
    发光水平一致。用户实机认可。

## VRM 路线

- **自写 GLB 读取器**，不用 Blender 的 glTF 导入：这个 VRM 是 VRChat prefab 导出，有 5 条废弃躯干副本、
  FX 菜单和重名节点（1,614 个节点）。
  - 只从 `Armature/Hips` 下的 skin joint 建一个骨架（760 骨）；Mesh 用 `Σ w·world(joint)·IBM` 蒙到 bind
    pose（直接用节点变换最多差 4.5 mm）；稀疏 accessor 的 morph target 转成 shape key；材质按序号改名
    （原名重复）。
  - VRM 里的 springBone 列表属于一套没导出的服装，无用；没有表情预设，但脸 Mesh 带同一套 VRoid shape
    key，沿用同一张 FACS 映射。
  - VRM 没有法线贴图；和服 UV 与 FBX 相同，直接复用 FBX 的布料法线贴图。
- **头发渐变**：Unity 里白发向下渐变成蓝，VRM 导出只带了白色贴图和一张同布局的蓝色版。按每个纹素映射到的
  源高度混合（smoothstep 1.08 → 0.86 m）重烘；没有蓝色版的布局，用从另一对贴图学来的亮度 LUT 补蓝。
- **御守穿出**：背面看到毛穗和串珠从和服里穿出来，是武藏 `ch001_00` 的部件 `70`（串珠）与 `72`（毛穗，带
  `.sfur` 毛壳）。用 REFramework 的已访问文件日志找到它们。屏蔽法见 [技术合同 §3](../TECHNICAL_CONTRACTS.md)：
  原生 Mesh 逐字节保留，只把主顶点流的所有位置设成 Hip 的 rest 位置。
- **物理**：29 条身体链（含 `breast` 族：尾巴记录、springForce 0.45、damping 0.12、角度限制 20°、无碰撞；
  和服与腰带加权到胸骨上随之转动）+ 37 条头发链（含左耳后头花、刘海）。碰撞体从这个模型的顶点云拟合，
  每个模拟节点初始都在所有胶囊之外；头骨胶囊不必为刘海缩小。

## 末节指骨（v0.1.1）

- 用户截图（VRM v0.1.0，祈祷过场）：每个指尖都向上反翘。
- 原因与 Karin v1.10.0 相同：aim 子骨映射表没有 `*3`（末节）的子骨，末节保持 identity，而 F1 / F2 已经
  转了 68–76° 去贴武藏弯曲的 rest（[骨骼与几何 §4](../RIG_AND_GEOMETRY.md)）。
- 修法：末节继承父骨的 aim 旋转。重建只改动三个身体 Mesh，脸与头发逐字节不变。
- 状态 `offline-accepted`：没有在游戏里复看。v0.1.1 的随包 README 与 release report 沿用了 v0.1.0 的实机
  状态文字，没有分层写出「指骨修复未实机」—— 正是 [验证与发布 §4](../VALIDATION_AND_RELEASE.md) 要防的情况。

## 自身骨架版（OwnSkeleton v0.1.0）

走女漂泊者的 fbxskel 平移改写路线（[案例](MUSASHI_ROVER_SCHOOL.md)、
[RE Engine 骨架比例](../../../references/RE_ENGINE_SKELETON_PROPORTIONS.md) 写法甲），作为 VRM v0.1.2
旁边的独立包。材质、贴图、发光母材质与屏蔽件沿用 v0.1.2；重建的只有 7 个 Mesh、5 个链文件和 fbxskel。

- 离线闸门：
  - fbxskel diff 只有平移，93 个关节改了 68 个。鬼形态构建出的 fbxskel 只在鬼形态骨表没有的 5 个关节上
    与普通形态不同（≤ 1.5 mm），只发普通形态那份。
  - bind 闭包：每个槽位骨表 == 所发 fbxskel 的 FK，共享关节误差 0.000 mm；负对照（原生 fbxskel）
    94–116 mm。鬼形态身体骨表在小指、拇指上与 fbxskel 有微小旋转差，原生鬼形态 donor 也有同样的差。
  - submesh 材质与顶点数和 v0.1.2 相同，MDF 直接复用。
- 比例（对武藏）：上臂 ×0.93、前臂 ×0.95、大腿 ×0.92、小腿 ×1.04、Hip→Head ×0.83、Neck_0→Head ×0.66、
  肩宽 ×0.566；头部关节比他低约 9.4 cm。
- `hand_contact_shift`：臂长 ×0.943 对肩宽 ×0.566，两手在每个姿势里都近 14.3 cm（女漂泊者是 12.7 cm，
  用户在合掌时看到两手交错）。所以合掌与双手握刀**预计**会交错，随包 README 写为已知限制；不改外观的修法
  只有运行时 IK。
- 腿误差曲线：0° 时下沉 −1.9 cm 来自脚跟（踝更高，静止时鞋底贴地），120° 屈膝时漂移最多 4.5 cm
  （女漂泊者 5.0 cm）。
- 状态 `offline-accepted`：**没有在游戏里运行过**，交给用户自己看。

## 实机检查清单（哪些看过，哪些没有）

| 项 | 状态 |
| --- | --- |
| 普通形态材质（新材质名无近黑）、脸与眨眼、眼镜、头发渐变、链摆动、御守消失 | agent 实机，`runtime-load-pass` |
| LilToonRE 母材质加载与外观（普通形态） | agent 实机，`runtime-load-pass` |
| VRM v0.1.2 发光强度 | 用户实机，`runtime-confirmed`（只此一项） |
| 末节指骨 | v0.1.0 `runtime-rejected`（用户截图）；v0.1.1 修复 `offline-accepted` |
| SilkKitsune 包的御守屏蔽（v0.1.1） | `offline-accepted`（同一方法在 VRM 包上实机有效） |
| 鬼形态 `ch001_50` 全部内容（含无 blend shape 原生段的脸注入、鬼形态母材质） | **未见**：测试存档的觉醒槽是空的 |
| `ch001_01` 槽 | 未单独看 |
| OwnSkeleton v0.1.0 | 未运行 |
| 战斗、过场、表情幅度 | 未单独确认 |

## 结论索引（可复用部分）

| 结论 | 证据 | 适用范围 / 未观察 | 最小检查 |
| --- | --- | --- | --- |
| 脸可保留原生 FACS 段写入源表情 | 编解码回环逐字节一致（`offline-accepted`）；眨眼可见（`runtime-load-pass`） | build `24769601` 普通形态；鬼形态、表情幅度未见 | 剥离再注入原生脸 == 原文件；注入后解码误差 ≤ 1 量化步；实机看眨眼 |
| 带 blend shape 段的脸 Mesh 要 ≥ 3 个 LOD | 1 LOD 全黑、3 LOD 正常（agent 实机，Ramune）；女漂泊者沿用 3 LOD 脸后正常加载 | 同上；只试过 1 与 3 个 LOD | 同一张脸做「1 LOD + 段」「3 LOD + 段」两个候选对照 |
| 母材质按游戏请求的后缀发 | 已访问文件日志 + 旧后缀卡死 / 新后缀加载（agent 实机） | build `24769601`；后缀随 build 变 | 已访问文件日志里搜 `.mmtr.` |
| 散装加载需要显式打开 | nightly `01470` 不开时 `natives/` 不被读取（agent 实机） | 该 nightly；更新版需复查 | 看 REFramework 配置与已加载散装文件清单 |
| 原生小部件穿模时把位置塌缩到骨盆内 | 御守消失（agent 实机，VRM 包） | 只用于 `70` / `72`；有链或碰撞的部件未试 | 背面截图；已访问文件日志确认是哪个部件 |
| 测试纪律与 Fluffy 打包 | 本例事故与用户重打包的 ZIP | 用户自己也在玩的测试机 | 见 [验证与发布 §7–§8](../VALIDATION_AND_RELEASE.md) |

## 测试纪律（本例付过学费）

见 [验证与发布 §7](../VALIDATION_AND_RELEASE.md)。本例的具体事故（2026-12-12）：一条串起来的测试命令
（部署经管道接 `tail`，再接启动和进存档的按键脚本）里，部署因为游戏在运行而拒绝，但退出码被管道换成了
`tail` 的 0，启动脚本当时也不检查已有进程，于是按键序列送进了用户正在打的战斗。之后启动脚本遇到已在运行的
游戏直接返回 1，并规定任何发键步骤之前先单独检查游戏进程。

同一晚 v0.1.2 的测试部署因为用户在游戏里而没法撤，先记录在案，第二天游戏关闭后撤掉，核对存档哈希不变。
