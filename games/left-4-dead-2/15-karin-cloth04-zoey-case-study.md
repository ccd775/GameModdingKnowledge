# 案例：Karin Cloth04 替换 Zoey（2026-08）

项目目录 `L4d2/cloth04_replace_zoey`，输出槽位 Zoey（`survivor_teenangst`）。源模型
`Shared/Models/Optimized/Karin_Cloth04/Karin_C4_Optimized.blend`：17 个网格、214 骨、56,816 顶点、
10 个材质、3 张 4096 图集。同目录的 `karin_c4.vrm`（VRM 0.x，31 个 spring group、11 个 collider group）
只作动态意图的参考。参考 mod：`platinum 汎用04 1.12「zoey」.vpk`。它证明了一套能工作的 Zoey ABI、
动画和接口，但不带材质；它的静止骨架是按 Platinum 的几何定的，不是通用的角色骨架。原记录没有写游戏
build 号。文中数值都是本案个案值（`case-derived`），不能直接用到新角色。通用方法见
[Source-fit bind、动画接入与程序骨回归](18-source-fit-bind-procedural-regression.md)。

## 1. 版本轨迹

| 版本 | 改动 | 结果 |
| --- | --- | --- |
| v1.0 | Karin 几何绑定到 Platinum/Zoey 参考的静止支点 | `runtime-rejected`：实机截图里脸侧短发摆幅过大，手指爆开，普通 idle 双臂交叠 |
| v1.1 | 脸侧短发 `HairS1` / `HairS3` 收紧到 7.5°；仍以「前 118 骨的静止姿态与成功参考一致」为合同 | `runtime-rejected`：第二轮截图里手指仍爆开；light 模型扶栏杆的 idle 看起来左右手互换 |
| v1.2 | 改用 source-fit 骨架 + 不做 LBS 的 bind（`mode=none`）；双马尾的动态代表骨误选了远端段 | 离线发布闸门 67/67，`offline-accepted`；之后的倒地截图里手指爆开和假性左右互换都消失了，但双马尾发根拉丝，整束头发离开头部，`runtime-rejected` |
| v1.3 | 双马尾动态代表改为 VRM path 0 那一段，重建 world/light 程序骨，加正负对照闸门 | 离线发布闸门 73/73；经用户实机验收（2026-08-18，用户连续复测了 v1.0–v1.3），`runtime-confirmed` |

打包清单里的运行状态仍是 `pending_user_runtime_visual_test`，那是打包时还没收到反馈的快照，没有回写；
实机结论以本表为准。

v1.2 → v1.3 只允许 8 个文件变化：`addoninfo.txt`、world MDL/VVD/VTX/PHY、light MDL/VVD/VTX。
手臂、17 个材质文件、3 个 HUD 和 addonimage 的哈希不变。world checksum 变了，PHY 即使 hull 没改也要
随同一轮配套文件一起替换。

## 2. 转折点

### 2.1 「左右手像反了」不是左右交换

v1.1 的截图很像左手跑到了右手的位置。逐层审计后，左右 clavicle / upperarm / forearm / hand / finger 的
骨名、序号、父骨、权重的左右符号、light 原始动画的本地轨道都正确，没有左右交换。

真正的差异在 bind：v1.0 和 v1.1 把 Karin 几何绑定到 Platinum/Zoey 的静止支点上，Karin 手和手指的带权
几何质心比这些支点低约 `5..7` Source units。动画本身没错，但它绕着不属于这个网格的支点旋转，于是手指
放射状爆开，双臂在某些 idle 里横跨身体，看起来像左右互换。

诊断顺序：

1. 查骨名、序号、父骨和左右符号。
2. 查原始动画的 parent-local 轨道，不要只看最终的全局姿势。
3. 算每根变形骨的带权几何质心到 bind 支点的距离，并和源模型对比。
4. 前两项真的显示交换时才改左右映射；否则先修 bind 支点。

### 2.2 参考只锁 ABI 和旋转，不锁支点位置

v1.1 把「前 118 骨的静止姿态与成功参考一致」当成最终合同，第二轮实机证据推翻了它：参考 mod 的静止骨架
适合 Platinum 的几何，不自动适合 Karin。

v1.2 的 source-fit 目标：

- 保留全部 127 个骨名、顺序和父子关系；
- 保留前 70 根 Valve/接口骨的全局旋转；
- 有 Karin 源骨对应的 101 个目标支点，放到统一换算到 Source 单位后的源骨 head 上；
- 源模型缺的中间脊椎骨显式插值；没有映射的辅助骨保留父骨下的 local 偏移。

本案映射支点的最大误差 `1.5503e-5` su，前 70 根骨的全局旋转误差为 0。原则：ABI 和方向沿用游戏接口，
旋转中心服从实际被驱动的网格。

### 2.3 不用整模 LBS 重烘焙去迁就别人的骨架

曾评估过把每个顶点从 Karin 的静止姿态逐骨 LBS 重烘焙到 Platinum 的静止姿态。对跨多根骨的三角、宽袖、
服装和装饰，这不是刚体变换，本案最高出现约 85 倍的三角边长拉伸，方案被否决。

最终 bind 策略为 `none`：

- 所有网格的 Basis 和 shape key 只做同一个全局相似变换（Source 单位换算）；
- 权重只重映射、合并、裁到 top-3 并归一化；
- 不对顶点做逐骨的静止姿态重烘焙；
- 拓扑边长不变作为硬闸门：本案 17 个网格、150,257 条边，绝对和相对变化都是 0。

如果目标只是让游戏动画在源角色的比例上工作，先把骨支点贴合源模型，再用比例轨道连接动画的静止姿态；
不要用整模 LBS 把几何拉去迁就另一个角色的骨架。

### 2.4 折叠 spring 链：代表骨必须是第一段动态骨

双马尾每侧的源链是一个静态锚 `Hair_tail_*__2` 加 8 段 VRM spring，但 Source 骨数预算只给这条链两根
目标骨：静态的 `HairBack_*_001` 和动态的 `HairBack_*_002`。v1.2 按「保留控制 + 带权顶点最多」排序，
误选了 path 6 的 `Hair_tail_*_007` 来代表整条动态链。

这不是参数偏软，是铰链位置错了：

| 量 | v1.2（`Hair_tail_*_007`） | v1.3（path 0 `Hair_tail_*_001__2`） |
| --- | ---: | ---: |
| 动态支点到静态锚的距离 | 约 `37.2468` su | 约 `2.07328` su |
| 每侧 425 个根部共权过渡顶点到支点的平均距离 | 约 `35.7382` su | 约 `1.14953` su |
| ±35° CPU skin 下根部边的最大伸长 | `17.59` 倍 | `1.2291` 倍（加 v1.3 参数） |
| ±35° CPU skin 下贴头皮顶点的最大位移 | `19.67` su | `0.75263` su（加 v1.3 参数） |

折叠 spring 链时代表骨的选择顺序：VRM 根 / `path_position=0`，与静态锚是直接父子关系，最后才看带权
顶点数。v1.3 把 `HairBack_L/R_002` 锁定到 `Hair_tail_L/R_001__2`，它是 `path_position=0`，也是静态锚的
直接子骨。`jigglebone length` 只描述 Source 求解器的模拟长度，不能把错位的 bind 支点搬回发根；调低
stiffness、mass 或 angle 也修不了远端铰链。

v1.3 保持两骨权重和 127 骨预算，不加骨。双马尾首段参数（左右对称）：`length=4.5872`、`tip_mass=10`、
三个方向 `stiffness=100`、`damping=12`、`angle=20°`。world 和 light 用同一份编译后的程序骨数据，
38 条 `JiggleRule` 逐字段一致。

闸门同时要求新候选通过、v1.2 负面对照失败，防止审计器恒通过：根部 CPU skin 正向闸门通过，v1.2 失败；
编译后物理正向闸门 47/47，v1.2 负面对照失败 22 项。同一个审计器能让已知坏候选失败，才说明它覆盖了
运行时出错的那一层。

### 2.5 比例动画：对照候选自己的 bind，不是 Platinum 的姿势

记锁定的原生 `anim_teenangst.mdl` parent-local 静止姿态为 `C`，source-fit 目标的 local 静止姿态为 `T`。
v1.2 起 70 根公共骨的平移校正：

```text
delta.position = T.position - C.position
pelvis.delta.z += ground_lift
```

本案 ground lift 为 `+0.733109` su，70 根公共骨的旋转 delta 全是 identity。成功参考的平移和
`L_Finger02` / `R_Finger02` 的静态旋转只作诊断，不再是 Karin 的硬闸门。

所以和 Platinum 的绝对静止姿态/姿势严格相等必然是 false。正确的动画闸门不是逼两个 bind 不同的模型有
相同的全局姿势，而是证明：

- 左右骨名、序号、父骨和原始 parent-local 动画 ABI 不变；
- 候选的比例动画能在编译量化容差内重建候选自己的 bind；
- 动画相对各自 bind 的局部运动不变。

light 模型带 TeenAngst、ragdoll 和 DLC 开场等本地序列。source-fit 改了 bind 平移后，逐帧直接比较候选和
Platinum 的全局位置必然差几个 Source units，这本身不足以判失败。两类结论都保留：

- 与参考的严格比较：诊断用，预期为 false，用来量化 bind 和参数的差；
- 相对 bind 的运动合同：发布硬闸门，检查 9 条原始动画的 parent-local ABI、比例动画重建 bind 和相对 bind
  的平移。

本案报告记录 `strict_reference_equivalence.accepted=false`、`relative_to_bind_motion_contract.accepted=true`。
`R_Finger02` 约 `0.5236 rad` 的差，是 source-fit 的 identity 参数和 Platinum 模型专用静态校正之间的差，
不是原始动画的旋转 ABI 出错，更不是左右交换。不要删掉 strict false，也不要把相对 bind 的 true 写成
「与 Platinum 完全相同」：两者合起来说明模型有意用了不同的 bind，同时仍在用同一套游戏动画接口。

### 2.6 挂点和命中盒随支点重新表达

挂点的 local 位置定义在父骨的 bind 坐标系里。父骨全局旋转虽然没变，支点平移变了，直接照抄 Platinum 的
local 值仍会漂，本案旧值的最大全局漂移 `6.641827` su。做法：保留参考挂点的全局 bind 位置，再用
source-fit 父骨的逆矩阵求新的 local 位置。30 个挂点重新表达后最大全局位置误差 `7.63e-6` su。生成的
接口 QCI 要整块替换旧挂点，不能和旧块并存。

命中盒从最终 source-fit Blend 的身体几何重新拟合。本案只用 `Body`、`body_2`、`underwear`，排除头发、
耳、尾巴、袖子、裙摆和装饰，最终保留原生语义的 17 个命中盒 / hitgroup。按最近祖先骨把所有配饰顶点
卷进命中盒，会把双马尾卷进 head、尾巴卷进 pelvis，离身体很远也能被打中。

### 2.7 HLMV 崩溃不是姿态证据

L4D2 的 HLMV 直接打开旧 v1.1 和新 source-fit 的 world/light 时，都在 `studiorender.dll` 的同一位置异常退出
（`0xc000041d` / `0xc0000005`）。新旧都复现，所以既不能归咎于 source-fit，也不能据此判姿态通过或失败。

本案改用离线证据：解码编译后的 MDL、CPU skin、关键骨支点距离、指骨段长度、三角形变形和相对 bind 的动画。
最终 5/5 通过并生成 8 张非空姿态图，这只是 `offline-accepted`；HLMV 截图、Blender 渲染和 CPU skin 图都
不能当作游戏实测，最终仍由用户在游戏里复测。

## 3. 本案沉淀的其他做法

### 3.1 Crowbar `$definebone` 的角度顺序和 SMD 不同

同一根骨，Crowbar QC 和原始 SMD skeleton 的旋转三元组字段顺序不同。在本工具链上逐骨交叉验证后的换序：

```text
QC $definebone (rx, ry, rz) == SMD skeleton (ry, rz, rx)
```

SMD 用弧度，QC `$definebone` 用角度。例如 Pelvis 的 SMD 旋转 `(1.570796, 0, 0)` 对应 QC
`(0, 0, 89.999982)`。要读静止姿态数值时优先读反编译的 SMD，再用趾尖高度、髋部高度等几何常识核对。
v1.2 的最终 127 个 `$definebone` 直接从 source-fit 目标 SMD 生成，不从 QC 反推；生成后仍要从编译后的 MDL
做一次静止姿态往返核对，不能只信换序公式。

本文档早期曾把公式误记为 `(rz,rx,ry)`。它和 `generate_world_physics_contract.py`、原生 Hunter 的
Crowbar QC/SMD 以及已验收的编译结果都冲突，2026-08-18 已更正。旧对话或缓存摘要里可能还留着错误写法。

### 3.2 自己生成的 SMD 不要读回去

物理和命中盒拟合脚本读 `*.smd` 时，要排除自己上一轮写出的 `physics.smd` 和只有骨架的 reference，
否则盒体会一轮比一轮大，错误被固化。

### 3.3 L4D2 的 vtex 没有 `dxt1` 键

24 位 TGA 默认编成 DXT1；需要 alpha 时才用 `"dxt5" "1"` 和 `"numchannels" "4"`。在 VTEX 的 `.txt` 里
写 `dxt1` 会直接报 unsupported option。

### 3.4 图集名不证明有 Alpha

`*_Alpha` / `*_Transparent` 只是命名。本项目三张颜色图集的 alpha 全是 255，误开 `$translucent` 会让整片面
出问题。以图集的实际字节为准，并记下缺失的通道。

### 3.5 编译沙盒的依赖不能进 addon

隔离编译需要 `$includemodel` 对应的 MDL/ANI 和 `survivors_it_shared.vmt`，但这些都是游戏本体资产，只能放在
编译沙盒里，最终 VPK 的拒绝列表要把它们挡掉。

## 4. v1.3 个案数值

- 缩放 `52.49343832020997` su/m；ground lift `+0.733109` su。
- world/light 骨架：127 骨，101 个映射支点，前 70 根骨的全局旋转保持。
- bind：`mode=none`，17 个网格、56,816 顶点、95,300 个原始三角；最终 world 源 74,364 个三角。
- 比例动画：70 根公共骨 `T - C + ground`，旋转全是 identity；与 Platinum 严格相等为 false。
- world/light：LOD0 57,221 顶点，VTX 完整覆盖；30 个挂点、17 个命中盒。
- 动态骨：38 条 `JiggleRule` + 2 条 `QuatInterpRule`；`HairS1` / `HairS3` 为 7.5°，`HairBack_L/R_002`
  为 20°，其余 34 根为 35°；双马尾首段 `length 4.5872 / mass 10 / stiffness 100 / damping 12`。
- world：70 根 bonemerge、30 条 flex rule、950 个序列、16 个 PHY solid。
- light：70 根 bonemerge、11 条有序本地序列，无 PHY，无 `$includemodel`；相对 bind 的动画合同通过。
- 第一人称手臂：8,400 个 Cloth04 派生三角、53 骨、49 根 bonemerge，LOD0 5,346 顶点，VTX 覆盖
  5,346/5,346，与参考包的可见几何重合为 0。
- 材质：10 个 VMT + 7 个 VTF；低亮 mask 为 64x64 的常量 `(8,9,8)`；没有做独立的 Source eyeball。

## 5. 未解决 / 未检查

v1.3 的验收是整体验收，下面这些没有逐项测：

- 各种枪械、双枪、近战、药品和投掷物的第一人称动作；
- 各地图、各种 FOV 和分辨率、极端动画；
- 各材质在不同光照、bile、燃烧和 LOD 下的表现；
- 每根抖动骨链参数的单独评价。

另外：

- 眼睛没有做独立的 Source eyeball。
- L4D2 的 HLMV 打不开本案模型（§2.7），没有 HLMV 的姿态检查。
- 游戏 build 号没有记录。
