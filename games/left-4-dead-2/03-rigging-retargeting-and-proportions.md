# 骨架、绑定与角色比例

把非 Source 角色做成 L4D2 替换模型时，骨架要同时满足两件事：保留角色自己的体态，又要接上游戏动画、武器、
附件、IK、碰撞和 bonemerge 依赖的接口。本文按主题讲映射、bind、单位、权重、比例动画、地面、sequence、
procedural 辅助骨和编译后审计。

文中「Karin PT」指替换 Rochelle 的项目（[案例](11-karin-case-study.md)）。它的骨数、偏移、误差和阈值都是
`case-derived` 值，只对该项目锁定的输入成立，新角色要从自己的审计重新算。

## 1. 四类来源各管什么

只拿目标幸存者的原生骨架当标准是不够的。每类来源只回答自己的问题：

| 来源 | 说了算的内容 | 不该由它决定的内容 |
| --- | --- | --- |
| 角色源文件 | 网格、原始权重、形态键、部件关系 | L4D2 骨名、sequence 与附件接口 |
| 同角色成熟 Mod | 角色在 Source 里已验证的 rest 骨架、层级、比例、辅助骨与物理骨取舍 | 当前目标槽位的全部原生接口细节 |
| 当前游戏原生模型 | 槽位路径、ValveBiped / 附件 / IK / hitbox / 物理接口；也可作为动画合同的证据之一 | 角色该是什么身材；也不能单凭输出槽位决定主动画、include 和 sequence |
| 编译后二进制 | StudioMDL 最终保留了什么 | 作者原本想保留什么 |

同角色成熟 Mod 是比例和 rest 骨架的首要证据，原生模型是接口的证据。两者冲突时，保留前者的骨位和体态，
通过 ValveBiped 骨名、层级和比例 delta 接上后者的动画，不要把角色拉成原生幸存者的身材。

最终以编译后的 `.mdl` / `.vvd` / `.vtx` 为准，不以 Blender 场景、SMD 或 QC 为准。StudioMDL 可能裁骨、改索引、
生成 procedural 骨或重排 sequence，编译成功只说明语法能接受。

**Karin PT 的分工：**

- Karin 原始模型：网格、原始权重、形态键。
- 已编译的同角色 Picodra Ellis 模型：126 骨 rest 骨架、父子层级、61 个 jigglebone 配置、6 个 QuatInterp 辅助骨。
- 当前 Rochelle 资源：幸存者槽位接口。
- Zoey 的动画模型和 rest 平移：动画体态与比例校正。

输出路径仍是 Rochelle（`survivor_producer`）。用 Zoey 做动画基准不等于把输出改成 Zoey：槽位路径、动画来源、
角色 rest 骨架是三个独立决策。Riptide 替换 Louis 再次验证了这一点：输出是 Louis `survivor_manager`，主动画仍用
Zoey/TeenAngst；按 Louis 槽位退回 Manager/Biker 校正会压短腿链，角色额外屈膝、偏矮。详见
[槽位与动画基准](15-animation-basis-slot-and-zoey.md)。

## 2. 先冻结骨架映射，再动网格

映射必须是一张能审计的数据表，不能只存在于 Blender 的重命名结果里。动网格前至少记录：

- 源骨名、源父骨、是否被顶点使用、顶点数和权重和。
- 目标骨名、目标父骨、是否存在于同角色参考和当前原生模型。
- 处理方式：直接映射、生成中间骨、折叠到祖先、保留自定义骨、procedural 辅助骨、忽略非变形骨。
- 权重处理：直接转移、按网格拆分、合并到目标骨、截断后归一化。
- 置信度、证据来源和变形风险。

建议顺序：

1. 盘点所有源骨，尤其是有实际权重的骨。
2. 锁定同角色参考的目标骨名、顺序、父子层级和 rest 变换。
3. 锁定目标槽位需要的 ValveBiped、武器、附件、IK、hitbox 和 bonemerge 接口。
4. 先映射核心链：Pelvis、腿、脊柱、颈头、锁骨、手臂、手和手指。
5. 再映射头发、服装、尾巴等角色骨，决定哪些链要折叠。
6. QuatInterp、VRD、jigglebone 等 procedural 辅助骨单独处理，不当普通装饰骨。
7. 确认每根有权重的源骨都有去向，才开始改权重和网格。

不要只按字符串相似度自动映射。`Chest` 可能对应 `Spine4`，而 `Spine1` / `Spine2` 可能是目标骨架保留的动画中间层；
按名字或编号配对会打乱躯干链。

### ValveBiped 核心接口

常见对应如下，实际以同角色参考和目标槽位为准：

| 源角色语义 | ValveBiped 目标 |
| --- | --- |
| Hips | `ValveBiped.Bip01_Pelvis` |
| UpperLeg / LowerLeg | `ValveBiped.Bip01_[L/R]_Thigh` / `_Calf` |
| Foot / Toes | `ValveBiped.Bip01_[L/R]_Foot` / `_Toe0` |
| Spine | `ValveBiped.Bip01_Spine` |
| 上胸 | 通常落到 `Spine1`、`Spine2`、`Spine4` 链中有证据指定的那一节 |
| Neck / Head | `ValveBiped.Bip01_Neck1` / `_Head1` |
| Shoulder / UpperArm / LowerArm / Hand | `_Clavicle` / `_UpperArm` / `_Forearm` / `_Hand` |
| 五指三节 | `_Finger0..4` 及对应的 `01` / `02`、`11` / `12` 等后续节 |

ValveBiped 骨不只供动画旋转，骨名和层级还被这些系统引用：

- `$bonemerge`，以及第一人称 / 第三人称部件合并；
- 武器握持骨、弹匣骨、枪栓骨；
- `$attachment`、枪口、眼睛、嘴、相机和物品挂点；
- `$ikchain`、`$ikautoplaylock` 和动画 IK rule；
- hitbox、ragdoll、碰撞关节；
- QuatInterp / VRD 等 procedural 骨的控制骨。

所以「看起来没有顶点权重」的 ValveBiped 骨不能随手删。先确认 QC 或编译后二进制有没有引用它；真要省略，就同步
改写所有引用，再用武器、附件和 IK 动作验证。

### Karin PT 的映射

| 项目 | 值 |
| --- | ---: |
| Karin 源骨 | 237 |
| 有权重的源骨 | 233 |
| Picodra 目标骨 | 126 |
| 与原生共有的 ValveBiped 骨 | 58 |
| 角色附件骨 | 68 |
| 由源骨直接控制的目标骨 | 113 |
| 折叠处理的源骨 | 124 |
| 其中有权重的 | 121 |
| 距 Source 128 骨上限的余量 | 2 |

核心对应为 `Hips -> Pelvis`、`Spine -> Spine`、`Chest -> Spine4`、`Neck -> Neck1`、`Head -> Head1`，以及左右腿、
手臂和五指链。`Spine1`、`Spine2` 等中间骨按 Picodra rest 骨架保留，不能因为 Karin 没有同名源骨就删掉。
左右 `Foot` / `Toes` 还要按网格分别分配到原生脚骨和 Picodra 辅助骨，不能一次全局重命名了事。

## 3. 旋转和支点是同一份 bind

骨名、索引、父级都对，骨架也不一定能正确驱动网格。每根核心骨的旋转基和支点（pivot）平移共同决定子骨的
parent-local 变换。把参考 / 原生的世界旋转和另一个角色 T-pose 的支点拼在一起，Forearm、Hand 或腿链会明显离轴，
哪怕静态 bind 看起来正常。

旋转和支点可以来自两个各自有证据的来源，但拼起来就是一个新的 bind 候选，要单独验收：

- 锁定每个来源、坐标换算和哈希，覆盖全部核心骨；
- 比较目标世界旋转 / 支点与计划值，不能只比骨名和父级；
- 对主要链检查子骨 local 平移相对骨轴的横向分量、父到子的骨段，以及带权几何到支点的半径；
- 在完整的代表性动画里检查肘 / 膝弯曲相对 bind 的变化、末端够到的距离和骨段长度漂移；
- 运动学有问题再去查权重和服装。不要先交换 L/R、全局平滑或放宽边长阈值。

这条要求的是「组合后要验收」，不是「必须沿用某个成功参考的旋转」。可量化的反例见
[Karin Y -> Witch 案例](19-karin-y-witch-case-study.md)（旧版 Forearm / Hand 约 94% 的平移落在横向分量上）。

**Blender / VRM 的骨矩阵不是 ValveBiped 旋转。** Blender 一般用骨的 Y 轴表示长度方向，Source 接口骨的主轴和
roll 约定可能完全不同；直接把 `bone.matrix_local` 当世界旋转，即使支点正确，也会出现 Head roll、UpperArm 翻轴
或 Hand twist（Nyako 的原始 Blender 骨与可用的 Source 骨在 Head、UpperArm、Forearm 等处相差约 90–180 度）。
两种可行做法：

- 显式做一次 DCC 到 Source 的骨轴换算；
- 锁定同一运行槽位、同一动画族、已有实机证据的 Source 自定义骨轴。

后者通常比临时用父子方向推导 swing / roll 更好复现，但新的「支点 + 旋转」组合仍要按上面的清单重新验收，
参考成功过不等于免检。见 [Karin Nyako -> Hunter 案例](20-karin-nyako-hunter-case-study.md)。

## 4. rest 骨架与两条 bind 路线

rest 骨架决定角色的静态比例。对动漫或非写实角色，正确目标通常是「同角色成熟 Mod 已验证的 Source rest 骨架」，
而不是原生幸存者的肩宽、头身比和腿长。建立目标骨架时完整复制：

- 骨名和骨索引约束；
- 父子层级；
- 每根骨的 parent-local 平移和旋转；
- 自定义骨和 procedural 辅助骨的 rest 变换；
- 要保留的 bonemerge、附件、hitbox 和物理引用。

然后先选 bind 路线。两条路线二选一，哪条也不是通用规定。

**target-fit（网格变换到目标 rest）**：目标 rest 骨架已被同角色成熟参考证明适合当前几何时，把网格从源 bind 空间
变换到目标 bind 空间。对源骨 `s`、映射目标 `m(s)`、源全局 bind 矩阵 `B_s`、目标全局 bind 矩阵 `B_t`，线性蒙皮候选为：

```text
v_target = sum_s weight_s * B_t[m(s)] * inverse(B_s[s]) * v_source
```

多根源骨折叠到同一目标骨时，先用各自的源 bind 矩阵算几何贡献，再合并同一目标的权重并归一化。这个公式只给出
候选：离散映射、辅助骨分支和宽大服装可能让跨骨三角形发生严重的非刚性拉伸，要用全拓扑的边长 / 三角形检查决定
是否采用。

**source-fit（骨架贴合源网格）**：目标骨架的名字、顺序、父级和接口方向能复用，但参考的支点平移不适合当前网格时，
把目标支点放到源骨头部（bone head）。网格、Basis、形态键和法线只做同一个全局相似变换（统一缩放、旋转、平移），
权重重映射后不再逐骨做 LBS 重烘。这时「只换骨架、不变换网格」是有意的：骨架已经进了源 bind 空间，再套一次上面的
公式就会把体型改两遍。

source-fit 的几何检查要把全局相似变换和逐骨位移分开记录。统一换算尺度和坐标之后，每个导出角点相对这条相似变换
基线的逐骨 bind 位移应为零或在量化容差内；如果大量角点又被 `B_target * inverse(B_source)` 移动了，说明同一份几何被
处理了两次。这条零位移检查只约束采用 source-fit 的那个运行目标，同一 Mod 的第一人称手臂等其他目标仍可独立选择
target-fit，接受非零变换（Hunter 案例就是 world 用 source-fit、两套 claw 用 target-fit）。

**源模型没有的动画辅助骨**不要按 `1/3`、`2/3` 随手插进主链。保留锁定接口的 parent-local 偏移，或按兼容参考的累计
段长比例插值，零 / 近零段长要作为明确约定记下来。拓扑看起来反常，但已有实机证据的辅助骨，不要为了「均匀」重排
（Hunter 的 `Spine1` / `Spine2` 插值比例约为 `9.662279e-7` 与 `1.0`）。

**服装、袖子和附件辅助骨的权重**不能按对象名或字符串前缀硬塞给某根 UpperArm / Spine。保留源骨到目标骨的来源链，
沿源父链找到最近的有效变形祖先，合并落到同一目标骨的权重，最后一次性截到 3 项并归一化。肩、肘、腕的重新刷权重或
平滑，只在 bind 空间里审计过的局部范围内做，并保留没参与修复的原有影响；同时报告同侧性、对侧泄漏、腕部上 / 下臂
的权重分布和局部样本覆盖。Witch 的反例：35 个外袖源组被按名字折到右 UpperArm，前臂已经弯了，袖子还沿上臂下垂，
画面上多出一个「假肘」。

激进减面会把关节带简化成少量长边，同样要把关节区当独立拓扑区域保护，做法见
[形态键与几何](04-shape-keys-flexes-and-geometry.md) §10。

两条路线都要用这些指标比较：核心骨的带权质心到支点的距离、接缝半径、全拓扑边长 / 三角形拉伸、左右侧符号、
极端姿态下的 CPU 蒙皮。Cloth04 案例里，全 LBS 候选在多个身体 / 服装区域出现最高约 85 倍的局部边拉伸，于是选了
source-fit 且不做 LBS；这个结果不能反推其他角色也必须不做 LBS。

要区分四种操作，它们不能互相替代，也不能重复做：

| 操作 | 解决什么 |
| --- | --- |
| 刚体对齐 | 整个角色统一旋转、平移和缩放，只解决坐标系差异 |
| bind 空间重定向（target-fit） | 逐骨把源比例变换到目标 rest 骨架 |
| source-fit 支点 | 保留目标接口，把目标旋转中心贴到实际源网格上 |
| 运行时比例 delta | 让游戏动画从原生 rest 平移适配到角色 rest 平移（§8） |

完整决策树和回归检查见 [source-fit 与 procedural 排障](18-source-fit-bind-procedural-regression.md)。

**Karin PT 的 rest：** 最终 126 骨的层级和变换直接保持 Picodra 参考，没有改成原生 Rochelle 或 Zoey 身材。
编译后与 Picodra 参考的比较：

| 指标 | 实测 | 本项目门槛 |
| --- | ---: | ---: |
| 共同骨 | 126 / 126 | 126 / 126 |
| 父骨不一致 | 0 | 0 |
| bone head RMSE | 0.0000056452 m | <= 0.0001 m |
| bone tail RMSE | 0.0025582207 m | <= 0.005 m |
| 最大端点误差 | 0.0287158857 m | <= 0.03 m |

最大端点误差来自 `ValveBiped.Bip01_R_Hand` 的 tail 表示差异，head 和层级都在门槛内。这些门槛是 Karin PT 的验收值，
不是通用容差。

## 5. 第一人称手臂的 bind

完整流程（选面、view 空间放置、权重连续性、QC、HLMV、VPK、实机）见
[从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md)，这里只讲骨架和 bind 这一层。

世界模型和第一人称手臂是两个独立编译目标。同角色的成熟手臂参考可以提供 viewmodel 骨架接口：节点表、索引、父级、
rest 变换、`$definebone`、`$bonemerge`、`idle` 和手臂比例 sequence。它不因此成为最终可见网格的来源：除非用户明确
同意复用，皮肤、袖子、腕饰、UV 和材质都要来自用户源模型。

源网格从已验收的 world bind 里取。逐影响 bind 变换可以作为候选；对 world 骨 `s` 和它的 view 目标 `m(s)`：

```text
p_view = sum_s weight_s * B_view[m(s)] * inverse(B_world[s]) * p_world
```

- 法线用对应的线性部分变换，再重新单位化。
- 写出前先合并映射到同一目标骨的权重，再截到最多 3 项并归一化。如果后面还要做拓扑权重平滑，迭代中途不要反复
  截 3 项，到最终写出前统一裁。
- 肩根处真实存在的 `Chest` / `Spine` 小权重不是附件权重，不能删，分别映射到 `ValveBiped.Bip01_Spine4` 和
  `ValveBiped.Bip01_Spine`。
- 公式对不等于离散映射连续。Karin PT 修完 Basis 后，仍有 17 个三角形因为 VRD / 辅助骨分支差异出现局部放大。
  所以要逐条比较变换前后的三角形边长，出现局部非均匀拉伸就放弃这条路线。

Karin PT 最终的保形路线：用一个统一的相似变换把源几何放进 view rest 空间，从同角色参考转移最近的唯一位置样本
权重，沿源拓扑平滑，最后才截 3 项。

- 相似变换：scale `1.072`，offset `[0,1.43,0.14]` Source units；54,126 条边的长度比完全一致（最大误差 `4.2e-13`），
  局部非均匀拉伸为 0。
- 权重还要满足：同坐标的顶点权重一致、左右骨链零泄漏、三角形角点 L1 连续性接近参考。Karin PT 平滑后最大
  `0.973790`，参考最大 `0.950164`。
- 统一相似变换只证明静态三角形形状不变，不证明武器动画里的蒙皮质量。还要过权重连续性检查、多角度 HLMV 和
  游戏内武器动作冒烟测试。

Karin PT 的 viewmodel 接口锁定为参考的 55 个节点、55 行 `$definebone`、49 行 `$bonemerge`，保留左右
`Forearm_driven`、`Driven_ulna` 和 `thumbroot`。世界模型的 `VRD_L` / `VRD_R` 是 QuatInterp 辅助骨，不放进 55 骨的
viewmodel。如果输入只剩 world 的 `VRD` 权重，又没法重新做表面转移，Karin PT 用过这样的折叠：

```text
VRD_L -> 0.410034 L_Forearm_driven + 0.589966 L_Driven_ulna
VRD_R -> 0.362251 R_Forearm_driven + 0.637749 R_Driven_ulna
```

这两个比例是项目实测的后备值，不是通用常量。更可靠的是把同角色参考的前臂扭转权重在共同 rest 空间里转移到
源几何上；参考只提供权重和骨架接口，不能把它的三角形或材质带进输出。

删除形态键前必须先保存 Basis，否则 bind 变换会得到整体偏移或错误比例，见
[形态键与几何](04-shape-keys-flexes-and-geometry.md) §3。

## 6. Source 单位

```text
1 Source unit = 1/16 foot = 0.75 inch = 1.905 cm = 0.01905 m
1 m = 52.49343832020997 Source units
```

SMD 里的骨平移和顶点坐标必须在同一个 Source 尺度。Blender / SourceIO 常以米显示导入结果，导出前要弄清工具会不会
自动换算，不能看视窗大小猜。

场景数据当前是米、导出器要 Source unit 时：

1. Armature 和 Mesh 的对象矩阵保持 identity。
2. 把 `armature.data` 里的 rest 骨数据统一乘 `52.49343832020997`。
3. 对每个唯一的 mesh data block，把基础网格和所有形态键坐标乘同一系数（Blender Source Tools 要启用形态键数据缩放）。
4. 再确认一次对象矩阵仍为 identity。
5. 重新导出所有 SMD 和 VTA，并重新生成依赖 rest 平移的 reference / 比例动画。
6. 回读 SMD，检查 Pelvis、头、手、脚和网格包围盒的数量级。

最终以重新导入编译后 MDL 的骨端点、包围盒和地面接触来确认单位，不以 Blender 视图「看起来正常」为证据。

典型错误是只把 `armature.scale` 改大：根骨看似正常，子骨的 parent-local 平移仍是米的数量级，编译后躯干压缩、四肢
错位或动画拉伸（排障表里的「子骨平移小约 52 倍」就是这个）。只缩放基础网格而漏了形态键，表情和服装形变会跳回旧尺度。

**Karin PT：** bind / rest 的 Pelvis Z 为 `38.591732` Source units，SourceIO 导入为 `0.73517251 m`，两者一致：

```text
38.591732 * 0.01905 = 0.7351724946 m
```

最终 10 个 SMD 的骨架和网格都是 Source unit，导出顶点最多 3 个权重。

## 7. 每顶点最多三个权重

这一代 Studio 模型格式每顶点可靠的骨影响上限是 3。导出前保证：

- 每个导出顶点最多 3 个非零影响；
- 权重非负，剔除近零项后重新归一化到 1；
- 没有指向已删除骨、未映射骨或错误索引的权重；
- 镜像接缝、肩腋、髋部、裙摆根部和长发根部单独做形变检查。

顺序不能反：先做完骨映射和折叠，把映射到同一目标骨的权重相加，再按目标骨截断并归一化。不要直接对所有顶点
「取前三名」了事；第三名和第四名接近的顶点要记录截断误差，并在极端姿势下检查。

建议输出的审计：最大影响数、1 / 2 / 3 权重顶点直方图、被截断的顶点数、丢弃权重的最大值和总和、归一化误差、
未解析骨名列表。

**Karin PT：** 构建报告确认 `maximum_influences = 3`。同角色 Picodra 原始 VVD 的 LOD0 也只有 1、2、3 权重：

| 影响数 | Picodra LOD0 顶点数 |
| ---: | ---: |
| 1 | 25,575 |
| 2 | 16,999 |
| 3 | 6,332 |

## 8. 比例动画（autoplay delta）

角色要保留自己的骨长和比例，又要播放原生动画时，用 corrective 和 target 两段动画生成平移比例差。所有数值都是
**parent-local 变换**，不是骨的世界坐标。帧数取自当前锁定的 sequence 合同：幸存者常见的是 corrective 和 target
各一帧，但已验证的特感合同也可能要求 target 把同一个静态姿势重复多帧（Hunter 为 101 帧）。

定义：

- `T(b)`：角色的 rest 变换，即比例 target。
- `C(b)`：动画基准角色的 corrective 变换。
- `g`：测得的 Pelvis 地面修正，只加在 Pelvis 的 target Z 上（§9）。

角色与动画基准共有的 ValveBiped 骨：

```text
T.position(b) = custom_rest.position(b)
T.rotation(b) = custom_rest.rotation(b)

C.position(b) = native_animation_rest.position(b)
C.rotation(b) = custom_rest.rotation(b)

T.position(Pelvis).z += g
```

角色独有的附件骨：

```text
C(b) = T(b) = custom_rest(b)
```

StudioMDL 在 frame 0 做：

```text
D = subtract(T, C[frame 0])
```

平移的校验式是 `delta_position(b) = T.position(b) - C.position(b)`。因为 `T.rotation == C.rotation`，编译后的旋转 delta
应为 identity。不要手算 Euler 角相减，让 StudioMDL 的 `subtract` 按动画格式生成 delta，再从二进制验证旋转通道。

Karin PT 用的 QC 写法：

```qc
$animation "a_proportions_corrective_animation" "anims/custom_animation_reference.smd" {
    fps 30
}

$animation "a_proportions" "anims/custom_proportion_target.smd" {
    fps 30
    subtract "a_proportions_corrective_animation" 0
}

$sequence "proportions" {
    "a_proportions"
    autoplay
    delta
    hidden
}
```

两份 SMD 都要：

- 和编译模型的节点表、父子层级完全一致；
- 含有 sequence 合同要求的帧，`subtract` 引用的 corrective 帧必须存在；
- target 是多帧静态重复时，每一帧覆盖同样的骨，并在量化容差内保持同一变换；
- 每个必需帧都给全部目标骨写变换，不只写 ValveBiped 子集；
- rest 骨架、单位或 Pelvis 修正一变就重新生成。

运行时，这个隐藏的 `autoplay + delta` sequence 把 `D` 叠加到 include 进来的原生动画上。它改的是动画所依据的局部骨
平移，不改模型的 bind 骨架，所以能保留角色的头身比、肩宽、腿长和附件骨位置。

**`C` 要来自已经选定的主动画基准**，不能自动取输出槽位的原生 reference。本库动漫角色默认的 Zoey 方案里，
`C.position` 取原生 TeenAngst 的 parent-local 平移。主动画 include 和 corrective 必须成套：TeenAngst include 配
Manager corrective，或 Biker include 配 TeenAngst corrective，都是混合合同。

- `C` 优先从锁定的已编译原生动画 MDL 解码，并记录 SHA-256。Crowbar 反编译出的 SMD 可能有版本、Euler 或量化差异，
  只作交叉证据。
- `T.position` 直接用角色的 parent-local rest，不要改写成 `normalize(C.position) * target_length`。动画基准和角色 rest
  的骨轴方向不完全相同时，纯长度算法会把姿势差混进平移 delta，沿 Clavicle、Hand 和 Finger 链累积成明显错位。
- 上面 QC 里的 `hidden + delta` 只是一种合同的写法。另一个已验证的 Louis 路径合同用 `autoplay + predelta`、不 hidden，
  编译 flags 为 12。按成功合同保留顺序和 flags，从最终 MDL 复核，不要在项目之间照抄。

有些特感 / 幸存者模型还有 `reference`、`CustomModel`、`ragdoll` 等本地序列源。名字不能说明内容，也不能因为都只有
一帧就写成同一个投影姿势。要从当前原生模型、同目标成功参考和编译后的 sequence 逐项确认：哪些序列用自定义 bind 旋转，
哪些必须用完整原生姿势，哪些只服务比例校正。发布前按序列比较所有非 root 核心骨的位置 / 旋转来源；root 如果因为
StudioMDL 的动画基准被排除，要写明原因和剩余覆盖数。Hunter 的具体分工见
[Karin Nyako -> Hunter 案例](20-karin-nyako-hunter-case-study.md)。

**Karin PT：** 两份动画各 126 个节点、一个 `time 0` 帧。58 根 Karin / Zoey 共有骨的 corrective 帧用「Zoey local 平移 +
Karin local 旋转」，68 根 Karin 独有骨在两帧里相同。

| 项目 | 值 |
| --- | ---: |
| 共有骨 | 58 |
| Karin 独有骨 | 68 |
| Pelvis 地面修正 `g` | +2.750011 Source units |
| `g` 的米值 | 0.05238770955 m |
| 比例 target 的 Pelvis Z | 41.341743 Source units |
| corrective Pelvis `(x,y,z)` | `(0, -1.441406, 35.343750)` |
| 编译前 Pelvis 平移 delta | `(0, 1.441406, 5.997993)` |
| 编译前 Head 平移 delta | `(-1.109414, 0.837336, 0.000003)` |

`41.341743 = 38.591732 + 2.750011`。`38.591732` 是没动过的 Karin bind / rest Pelvis Z，额外高度只存在于比例 target 动画里。

## 9. 地面与 Pelvis 修正

脚陷地先分清三种原因：

1. 鞋或高跟形态键没烘焙，网格鞋底本身就不在该在的位置（见 [形态键与几何](04-shape-keys-flexes-and-geometry.md)）。
2. Source 单位或 bind 空间错了，腿长和脚骨位置已经失真。
3. 骨架和网格都对，只是动画基准的地面高度和角色鞋底高度不同。

只有第 3 种适合用 Pelvis 比例偏移修。在最终 bind 网格、最终鞋形和最终 rest 骨架上求鞋底最低点，和动画预览的地平面
比较。修正值写进比例 target 的 Pelvis local Z：脚陷地通常是正值，悬空是负值。

不要用这些办法代替：

| 做法 | 为什么不行 |
| --- | --- |
| 整体抬高最终网格但不抬骨架 | 骨架和网格分离 |
| 单独移动 `Foot` / `Toe0` rest 骨 | 改变腿链与 IK |
| 改鞋子顶点掩盖动画高度 | 几何问题和动画问题混在一起 |
| 只调 `$bbox` / `$cbox` | 根本不改变渲染位置 |
| 改了 bind Pelvis 还沿用旧的比例 SMD | delta 基于旧的 rest |

Pelvis delta 会一致抬升整条骨架、附件和动画，所以这是唯一干净的修法。

同一个角色覆盖多个运行变体时（如普通 Witch 和 Bride），地面和根位移还需要跨变体核对：各变体保留自己的原生 QC、
碰撞 / PHY 语义；设计为共享的可见 bind 和比例，要逐项比较 canonical reference、投影后的 Pelvis、核心骨 / 全骨投影
reference 和 root delta。任何一个变体单独用了不同坐标系的 canonical 位置或旋转，都可能只让那一个角色悬空。这种
root 合同错误不能用 Foot、网格、PHY、bbox 或 `$illumposition` 补偿。见 [Karin Y -> Witch 案例](19-karin-y-witch-case-study.md)。

**Karin PT：** 做地面修正前先烘焙 `Body.003` 的 `Foot_HighHeel = 1.0`（1,886 个顶点，最大位移 `0.0305431835 m`）。
高跟几何正确后，才用 `+2.750011` Source units 的 Pelvis autoplay delta；bind 骨架、鞋网格、脚骨和包围盒都没动。

## 10. sequence 与 include 保真

幸存者的动画能力主要来自 `$includemodel` 和 sequence 合同。重建 QC 时从当前实际目标和成熟参考里提取，不要凭记忆重写。
逐项保真：

- `$includemodel` 的路径、大小写和顺序；
- 所有 `$declaresequence` 行的原顺序；
- 有意的重复声明，不能擅自去重或排序；
- 本地 animation / sequence 的数量、名称和尾部顺序；
- `reference`、`proportions` 等 sequence 的 flags、animation index 和帧数；
- IK chain、IK autoplay lock 和 sequence 里的 IK release rule。

sequence 索引可能被游戏代码、活动表或工具隐式依赖。名字都在，声明顺序一变，本地尾部 sequence 也会挪到别的索引。
所以验收要同时比「名称集合」和「有序列表 / 索引」。

不要把 include 进来的几百个动画重新烘焙到自定义骨架上。成熟做法是保留原生 include，通过 ValveBiped 接口和比例
delta 适配角色比例。

有独立本地序列的 light 模型，source-fit 项目要同时保留两份报告：

- **严格参考等价**：逐骨量化和参考的绝对差异，只作诊断。
- **相对 bind 的动作合同**：检查原始 parent-local 动画、候选比例对自身 bind 的重建、相对各自 bind 的动作。这是发布硬闸门。

角色 bind 有意不同时，前者可以是 false，后者必须是 true。不能因为绝对全局姿势不同就交换 L/R 骨或动画（Cloth04 的
light 模型就是 strict false、bind-relative true）。

**Karin PT：** include 顺序锁定为：

```qc
$includemodel "survivors/anim_teenangst.mdl"
$includemodel "survivors/gestures_TeenAngst.mdl"
$includemodel "survivors/anim_producer.mdl"
$includemodel "survivors/anim_gestures.mdl"
```

保留 928 行 `$declaresequence`，对应 924 个唯一名称和 4 个有意重复的声明：`AimMatrix_axe_Standing`、
`AimMatrix_Fry_Pan_Standing`、`AimMatrix_bat_Standing`、`NamVet_AimMatrix_Melee_Shove_Rifle_Standing`。

| 编译后 | 值 |
| --- | ---: |
| 本地 animation | 5 |
| 本地 sequence 总数 | 932 |
| `reference` | index 930，flags 1024，1 帧 |
| `proportions` | index 931，flags 1052，1 帧 |

`1052` 是 `HIDDEN | POST | AUTOPLAY | DELTA`，`reference` 保持隐藏。数量、尾部索引、flags 或 include 顺序变了，
模型能加载也算回归。

## 11. procedural 辅助骨：126 与 120

procedural 骨按编译后的类型和数据验收，不能只看骨名。要保存：

- 辅助骨名和父骨；
- procedural 类型，如 QuatInterp 或 JiggleRule；
- 控制骨名、trigger 数量和每个 trigger 的参数；
- `.vrd` 的原文和 QC 里的 `$proceduralbones` 引用；
- 辅助骨是否被顶点、附件或其他 procedural 骨间接依赖。

没有普通顶点权重的辅助骨，StudioMDL 仍可能因为 VRD、附件、bonemerge 或显式定义而保留它；反过来，源 SMD 里有节点
也不保证编译后还在。要解析 MDL 骨表和 procedural 数据。

**Karin PT：** 合格的 126 骨构成是：

```text
59 ordinary + 61 JiggleRule + 6 QuatInterp = 126
```

6 个 QuatInterp 辅助骨必须都在：

| 辅助骨 | 控制骨 | Trigger 数 |
| --- | --- | ---: |
| `L_Foot` | `ValveBiped.Bip01_L_Foot` | 4 |
| `L_Toe0` | `ValveBiped.Bip01_L_Toe0` | 2 |
| `R_Foot` | `ValveBiped.Bip01_R_Foot` | 4 |
| `R_Toe0` | `ValveBiped.Bip01_R_Toe0` | 2 |
| `VRD_L` | `ValveBiped.Bip01_L_Hand` | 4 |
| `VRD_R` | `ValveBiped.Bip01_R_Hand` | 4 |

QC 必须引用 `karin_picodra.vrd`。编译结果恰好是 **120 骨**时，通常不是「优化成功」，而是 6 个 QuatInterp 辅助骨全丢了：

```text
59 ordinary + 61 JiggleRule = 120
```

脚 / 脚趾和前臂 / 手部会在动画里失去参考模型的程序修正。120 骨的构建能加载也直接判回归。修复不是把骨名写回 QC，
而是恢复辅助骨的有效权重和 procedural 定义。

## 12. 编译后审计

每次正式编译后，用独立的解析器重读 MDL / VVD / VTX，不要复用生成 QC 时的内存数据。最低清单：

**骨架**

- 总骨数、完整骨名列表和索引；
- 每根骨的父索引，预期的骨是否都在；
- 与锁定的同角色参考比较全局 rest head / tail 或矩阵误差；
- 核心 ValveBiped 链的逐骨误差，不只看整体 RMSE；
- `USED_BY_BONE_MERGE`、顶点、附件、hitbox 等 flags；
- ordinary / JiggleRule / QuatInterp 的数量和 procedural 数据。

**权重与网格**

- VVD 最大影响数不超过 3；
- 权重引用的骨索引都合法；
- 关键辅助骨和自定义链仍有预期的权重或程序引用；
- LOD 顶点数、fixup、材质分片和网格边界没有异常变化。

**动画与 sequence**

- include model 的有序列表；
- 本地 animation 和 sequence 数量；
- `$declaresequence` 的有序名称和重复项；
- `reference` / `proportions` 的索引、flags、帧数和 animation index；
- 比例的旋转 delta 是否为 identity，平移 delta 是否与生成报告一致。

**画面抽查**

- 正面和侧面的 bind / reference 姿势；
- 站立、跑动、下蹲、倒地、攀爬、持枪、近战和双手武器；
- 头肩比例、脊柱长度、手腕扭转、膝肘弯曲、鞋底高度；
- 第一 / 第三人称的武器、附件、hitbox、ragdoll 和 bonemerge。

结构审计和画面检查分开记录。结构相同不保证蒙皮权重对，画面暂时正常也不保证 sequence 或辅助骨没丢。

**Karin PT 已接受的编译后结构：**

- 126 / 126 骨都在，父骨不一致 0；
- 59 ordinary、61 JiggleRule、6 QuatInterp，15 种 jiggle 参数组合；
- 58 根 bonemerge 骨；
- 10 个网格，SourceIO 导入 58,213 个顶点、88,512 个三角形；
- 5 个本地 animation、932 个本地 sequence；
- 比例旋转编译为 identity delta；
- include 顺序和尾部 sequence 索引与 §10 一致（928 条 declaresequence）；
- 最多 3 个权重，Pelvis 比例偏移 `+2.750011` Source units（§8）。

这是 Karin PT 的结构基线。后续构建偏离这些数，先解释差异、更新证据，不能只凭 StudioMDL 返回成功放行。

## 13. 典型失败

| 现象 | 常见根因 | 修正 |
| --- | --- | --- |
| **缩头缩肩**：头变小或下沉，肩窄、脖子短，像被塞进原生幸存者的体型 | 原生 rest 平移写进了 bind 骨架；用原生骨架的绝对位置重绑网格；corrective 与 target 旋转不同，多出旋转 delta；Chest / Spine4、Clavicle、Neck / Head 层级映射错；bind 空间重定向之外又烘了一遍绝对比例 | 恢复同角色参考的 rest 层级和变换，只经 ValveBiped 接口继承动画；按 sequence 合同重新生成只含平移的比例 delta（§8）；审计 Head、Neck、Clavicle、Spine4 的全局 head / tail。Karin PT 最早就是把角色向原版身体压缩，出现缩头缩肩和腹部拉伸 |
| **腹部与上半身拉伸**：腹部纵向拉长，胸腔和骨盆之间有空段，跑动或扭腰时更明显 | `Spine` / `Spine1` / `Spine2` / `Spine4` 错层或父链不一致；一部分骨用世界坐标、一部分用 parent-local；只缩放了 Armature 对象，子骨平移仍是米；网格没用源 / 目标 bind 矩阵变换，或 rest 变换应用了两次；折叠脊柱 / 服装根骨后没先合并权重就截到 3 个 | 逐层比较脊柱的 parent-local 平移、旋转和全局端点；确认对象矩阵 identity、骨架与所有形态键同尺度（§6）；按已选路线重建：target-fit 才用 bind 空间公式，source-fit 修目标支点、网格只做统一相似变换（§4）；检查全拓扑边长和躯干极端旋转 |
| **脚陷地或悬空**：鞋底穿地、脚踝压缩、左右鞋高度不同，或站立正常、动作中悬空 | 高跟 / 鞋底形态键没烘焙；单位错位，或脚链 rest 被原生骨架覆盖；用错动画基准生成 corrective；Pelvis 偏移写进了 bind 网格、Foot / Toe 骨或 bbox；rest 骨架或尺度变了，比例 SMD 没重建 | 先确认最终鞋几何和脚链，再测地面差；只在 target 帧的 Pelvis local Z 写修正并重做 frame 0 subtract（§9）；用站立、下蹲、跑动和 IK 锁脚动作验证 |
| **额外屈膝且偏矮**：bind 外形正常、能加载，但比同类 Mod 矮，所有站姿的膝盖都更弯 | 把输出槽位当成动画基准；include 和 corrective 属于不同动作族；Calf / Foot / Toe 的 parent-local 平移被错误 subtract 压短，脚部 IK 只能在变短的腿链上求解，异常被放大（Riptide v1.2 用 Louis `Manager.smd` 做 corrective） | 分别核对主 include 与 corrective 的来源和哈希；比较 target、corrective 和编译后 delta 的 Thigh / Calf / Foot / Toe 链长；在 reference 帧查 rest 腿链，真实 idle 里动画自带的自然屈膝另行接受。不要用 Pelvis 偏移、Foot / Toe 或鞋网格修腿长。见 [Riptide 案例](16-riptide-louis-case-study.md) |
| **手臂像四段折断**，静态 bind、L/R 和全局边长统计却正常；截图像左右手交换 | 不相容的世界旋转与源支点拼在一起，子骨 local 平移离轴；只用表面边长验收，漏了关节弯曲、肩到手距离和骨段长度；袖子 / 辅助骨按名字硬映射到上臂；肩肘腕减面过度或局部权重有硬断层 | 先审计核心链的 bind 基、子骨 local 轴、全帧肘弯曲变化、肩到手距离和骨段漂移（§3）；再按源祖先查服装来源链、同侧 / 对侧权重和局部拓扑（§4）。只修确认出错的那层源数据，然后重建 SMD、比例、QC、配套文件、姿态审计和画面证据。不要先交换 L/R、全局刷权重、把整片袖子锁到 UpperArm 或放宽边长阈值。见 [Witch 案例](19-karin-y-witch-case-study.md) |
| **待机仍横向张臂**；一次「对齐原生骨轴」的修正后关节轨迹更接近参考，可见的头、头发、袖子却整体扭歪（歪头、下巴前伸），手臂仍不对 | 几件独立的事：编译后的比例平移不等于「target bind local − 动画基准 local」，Forearm / Hand 的源 T Pose 横向位移被永久叠加（Hunter 旧版 L Forearm / L Hand 误差约 `8.94` / `9.13` su）；为迁就原生 rest 旋转，对已 source-fit 的 world 网格又做了全身 LBS 预变形，inverse bind 在运行时扭坏多权重几何；`reference`、`CustomModel`、`ragdoll` 被写成同一个姿势；把原始 DCC 骨轴当成 Source 接口骨轴 | 分别审计编译后的比例 / sequence 分工和 world 几何的 bind 位移。source-fit 候选恢复锁定的 Source 自定义旋转、源支点和零逐骨网格位移；再合成真实 include ANI 的站立 / 下蹲帧，比较手腕相对锁骨的向量、Head 四元数和已知好 / 坏版本。不要继续单独旋 Head，也不要用「子骨 local Y/Z 必须为零」代替「target − 原生」的 delta 合同。见 [Hunter 案例](20-karin-nyako-hunter-case-study.md) |
| **骨数从 126 变成 120**：能编译能显示，脚趾、脚腕、手腕或前臂的动态修正退化 | 没引用 `.vrd`；辅助骨名或控制骨对不上；生成的 QC 漏了 `$proceduralbones`；只按普通顶点权重裁骨，6 个 QuatInterp 辅助骨被 StudioMDL 删掉 | 恢复参考的 `.vrd`，核对 6 个辅助骨的控制骨和 trigger 数据，重新编译，从 MDL 骨表验证 `59 + 61 + 6 = 126`（§11）。SMD 节点表里有它们不算通过 |

## 14. 进实机测试前的检查

以下都满足才进实机测试：

1. 映射表覆盖全部有权重的源骨，没有说不清的丢骨。
2. 已明确选定 target-fit 或 source-fit；目标接口、父链、支点 / 端点和该路线的锁定证据都通过。source-fit 目标的逐骨网格
   位移相对统一相似变换基线为零；target-fit 目标另报变换和边长检查。同一份几何不能两条路线都走。
3. 核心骨 bind 基的旋转 / 支点来源、逐骨覆盖和子骨 local 轴检查已锁定；全帧关节弯曲、肩到手距离和核心骨段长度检查
   不能拿全局边长统计代替。
4. 核心 ValveBiped、武器、附件、IK、hitbox 和 bonemerge 引用都能解析。
5. VVD 每顶点不超过 3 个权重，已归一化，没有非法骨索引。
6. 骨、网格、形态键、物理和动画的 Source 单位一致。
7. 比例 target / corrective 的帧数和锁定的 sequence 合同一致，subtract 引用的帧存在；预期的静态帧逐帧一致，旋转 delta 为
   identity，Pelvis 修正只有一个归属。
8. 关键本地姿势序列的来源分工和编译后的「target − 原生」比例 delta 已逐骨验证；代表 idle 的手腕 / 头部探针与正反对照
   方向一致。
9. include 顺序、declaresequence 的顺序和重复、sequence 索引和 flags 通过二进制审计。
10. procedural 辅助骨的类型、控制骨和数据与参考一致。
11. 输出槽位、主动画、corrective 基准、rest 骨架、sequence 合同和地面修正归属分别记录；Zoey 方案里不能出现 Manager /
    Biker corrective。
12. 核心带权质心 / 支点、接缝半径、左右侧符号和极端姿态几何检查通过；已知坏版本在同一个回归检查里按预期失败。
13. light 模型的严格参考差异和相对 bind 的动作合同分开记录，不能从全局姿势差异推断 L/R 交换。
14. 同一角色有多个运行变体时，共享可见 bind 的 canonical / Pelvis / 核心骨 / 全骨 / root delta 一致，各变体自己的 QC 和
    物理配套文件也各自通过。
15. 正面 / 侧面比例和关键动作的画面检查没有缩头缩肩、躯干拉伸、脚陷地或武器错位。
