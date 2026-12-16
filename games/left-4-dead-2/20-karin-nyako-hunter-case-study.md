# 案例：Karin Nyako 替换 Hunter（2026-08）

项目目录 `L4d2/nyako_replace_hunter`。源模型是 Karin Nyako 的 Blend 和 VRM；VRM 只用来参考 spring、碰撞体
语义和作者的动态意图。参考 mod 是用户给的一个动漫 Hunter 包（105 骨世界模型 + 40 骨手臂），它是有用的证据，
但不是完整的基准（§2.1）。目标是同时维护四套运行时文件：

- `models/infected/hunter.{mdl,vvd,dx90.vtx,phy}`
- `models/infected/hunter_l4d1.{mdl,vvd,dx90.vtx,phy}`
- `models/v_models/weapons/v_claw_hunter.{mdl,vvd,dx90.vtx}`
- `models/v_models/weapons/v_claw_hunter_l4d1.{mdl,vvd,dx90.vtx}`

原记录没有写游戏 build 号。文中的骨数、角度、误差、材质数都是本案个案值（`case-derived`），不能当别的角色
或别的特感的默认参数。通用方法见 [Source-fit bind、动画接入与程序骨回归](18-source-fit-bind-procedural-regression.md)。

## 1. 版本轨迹

| 候选 | 改动 | 结果 |
| --- | --- | --- |
| 早期候选 | 源关节位置混用 Hunter 旋转；编译出的 `a_proportions` 不等于目标 bind 减原生动画 bind | `runtime-rejected`：待机时双臂横向张开（§2.2） |
| 原生 bind 重定向（2026-08-16） | 53 根核心骨强制换成原生 Hunter 旋转，再用逐影响的 bind 空间 LBS 预变换整张世界网格 | `runtime-rejected`：用户截图里头歪、下巴前伸，手臂仍不对（§2.3）。这个包留作反例，不部署 |
| `dist/Karin_Nyako_Hunter.vpk` | 成功动漫 Hunter 的核心旋转 + Nyako 支点，世界网格不预扭；本地序列职责拆开；四个目标分别编译 | 经用户实机验收（2026-08-18）：待机横向张臂、上一版的歪头和下巴前伸都已解决，source-fit bind、动画职责拆分和编译闭包通过。`runtime-confirmed` |

打包报告和编译审计里的 `runtime_game_test: not_run_by_design` 是构建时的状态，没有回写；实机结论以本表为准。
各项目报告里的 accepted 只代表各自的静态/离线闸门。

## 2. 转折点

### 2.1 参考包、源模型和原生目标各管什么

参考包的限制：

- 世界模型 105 骨，其中 53 根原生核心骨 + 52 根额外骨；32 条抖动骨、17 个命中盒、5 个挂点，缺原生的
  `forward` 挂点，没有 PHY。
- 手臂 40 骨，缺原生的左右 Ulna/Wrist 四根骨，多了自定义的 twist/Armature 骨，不能直接当当前的 claw ABI。
- 材质闭包有问题：VMT 引用的名字和实际的 VTF 名对不上，缺完整的感染者燃烧 proxy，不能直接照抄。

当前游戏的原生目标：

- 世界模型 53 根核心骨、6 个挂点、17 个命中盒、Hunter 动画 include，以及 18 个 solid / 510 个三角的物理源；
- 两套 claw 各 41 骨，保留 Ulna/Wrist 接口；
- L4D2 和 L4D1 要分别编译、分别审计，不能复制编译好的配套文件只改名。

最终分工：参考包的 `Body.smd` 只提供成功动漫 Hunter 的核心骨全局旋转坐标系；Nyako 源提供关节支点、可见
几何、权重和动态骨；当前原生版本提供骨名/序号/父骨、挂点、命中盒、include、viewmodel ABI 和物理合同。
示例 mod 漏挂点、缺 PHY、少 viewmodel 骨或材质闭包有错时，只吸收它已被证明的那部分。

Nyako VRM 的 humanoid 映射也不能当基准：`leftEye` 实际指向 `Hair_tail_L`，`rightEye` 指向 `Ahoge`。眼、头、
身体的映射由最终 Blend、父链、权重和空间位置确认。VRM 的 spring / collider 转 Source 的一般限制见
[Karin Y 替换 Witch](19-karin-y-witch-case-study.md) §3.2。本案从 79 个 spring group、15 个 collider group、
36 个 collider 里选了 32 根动态骨做保守映射。

### 2.2 第一类错误：比例动画把 T-pose 的横向偏移叠进了 idle

早期候选混用了源关节位置和 Hunter 旋转，编译出的 `a_proportions` 又没有严格等于目标 bind 减原生动画 bind。
Forearm 和 Hand 的比例 delta 带约 `+8` Source units 的离轴分量，运行时把横向张臂一直叠在 idle 上：

- L Forearm 预期 delta 与实际 delta 的误差约 `8.94` su；
- L Hand 误差约 `9.13` su；
- 站立 idle 时手腕相对锁骨只向下约 `-9.41..-2.42°`，看起来接近横张。

这不是缺了 Hunter idle 动画，也不是简单的左右交换：53 根原生核心骨的名字、父骨和 include ABI 都在，
错在 bind 和比例动画的接口。

### 2.3 第二类错误：为迁就原生 bind 预扭整张可见网格

第一次修正把 53 根核心骨强制换成原生 Hunter 旋转，再用逐影响的 bind 空间 LBS 预变换整张世界网格。编译后的
骨骼运动学看起来更接近 Hunter，可见几何却被另一套静止坐标系整体扭了：

| 指标 | 被否决候选 |
| --- | ---: |
| 导出角点 | 146,196 |
| 位移超过 0.01 su 的比例 | 98.03% |
| 平均 bind 位移 | 11.7368 su |
| 最大 bind 位移 | 73.0668 su |

用户截图里头歪、下巴前伸，手臂也仍未达到预期。**骨关节轨迹接近正确，不等于带权网格的最终姿势正确。**
inverse bind 和预扭几何要单独审计，几何位移要作为硬闸门。

### 2.4 通过验收的世界模型 source-fit bind

1. 保留 53 根 Hunter 核心骨的骨名、序号和父骨。
2. 每根核心骨的全局旋转精确取自成功动漫 Hunter 的 `references/decompiled/reference_world/Body.smd`。
3. 有映射的核心骨，全局支点取统一换算到 Source 尺度后的 Nyako 关节。
4. 用 `parent_world^-1 * desired_world` 重新算 parent-local 变换。
5. 源模型没有直接对应的 `Spine1` / `Spine2`，按成功参考的脊柱累计段长比例插值，不用随手的 `1/3`、`2/3`。
   本案比例约为 `9.662279e-7` 和 `1.0`，这是兼容参考的项目值，看着反常也不能抄到新角色。近零的段长只要
   有证据，可能就是接口设计的一部分。
6. 32 根动态骨保留 Nyako 源的全局支点和旋转，再相对选定的目标父骨反算 local；不能把源的 local 矩阵直接
   接到已经换了坐标系的父骨上。
7. 世界网格只做统一的坐标和尺度变换以及权重映射，不做逐骨的静止姿态重烘焙。
8. 给全部 85 根目标骨生成 `$definebone`，防止 StudioMDL 朝动画基线重组自定义的静止姿态。

项目闸门结果：53 根核心骨的旋转最大误差 `0 rad`，支点最大误差 `0 su`；146,196 个世界角点的移动比例、
平均和最大位移全为 `0`。编译后 85/85 根骨的骨名和父骨与源一致，全局旋转往返最大误差 `0°`，全局位置最大
误差 `0.000023 su`。

只对齐头和关节位置不够：只搬骨的 head 定义不出能工作的骨轴，仍要建立完整的「旋转 + 支点 + 父骨」复合 bind
（Witch 的同类问题见 [Karin Y 替换 Witch](19-karin-y-witch-case-study.md) §2.1）。

为什么不直接用 Blender/VRM 的旋转：Blender 常用骨的 Y 轴表示骨长方向，ValveBiped/Source 接口的轴约定不同。
Nyako 原始 Blender 坐标系和能工作的 Source 坐标系，在 Head、UpperArm、Forearm 等处可差约 90 到 180°。
直接把 `bone.matrix_local` 当 Source 全局旋转，会造成 Head 滚转、手臂轴翻转或 twist 错位。做法是显式做
DCC 到 Source 的基转换，或者像本案一样锁定同槽位、同动画族、已被运行证明的 Source 自定义坐标系。后者仍是一个
新的复合 bind 候选，支点、局部轴、动画和几何闸门一项都不能因为「来自成功参考」而跳过。

### 2.5 Hunter 本地序列的职责不能混用

| 资产 / 序列 | 本案的正确内容 |
| --- | --- |
| 比例目标 / `a_proportions` 的 target | Nyako 支点 + 成功参考的自定义旋转 |
| 校正基准 / `reference.smd` | 原生 Hunter 的 local 平移 + 自定义旋转 |
| `CustomModel.smd` | 53 根核心骨用完整的原生 Hunter 姿势；32 根动态骨用自定义静止姿态 |
| `ragdoll.smd` | 53 根核心骨用完整的原生 Hunter 姿势；32 根动态骨用自定义静止姿态 |
| 编译后的 `a_proportions` | 目标减原生的纯平移 delta；旋转为 identity |

失败候选把 `reference`、`CustomModel`、`ragdoll` 都写成了同一套投影后的自定义姿势。这样即使 bind 或比例
delta 的某些静态数值变好了，默认序列和本地序列仍可能把 T-pose 的职责漏进运行姿势。资产名不能推断内容。

以上资产名和 101 帧是 Hunter 本案的合同，不是所有特感的固定模板。通用做法：从当前原生模型、同目标的成功
样本和编译后的序列反推每个本地序列的职责，并在最终 MDL 里逐序列比较位置和旋转的来源。

### 2.6 编译后的比例闸门和动作闸门

不要用「Y/Z 必须为零」代替真正的合同。本案最终 L Forearm 的 local 位置约为
`(10.515105, 0.020254, -0.010722)`，L Hand 约为 `(9.721514, -0.192526, 0.024775)`，这些小的离轴值来自已验证的
Source 坐标系，不是错误。每根公共骨真正要查的是：

```text
compiled_proportion_translation(b)
  ~= compiled_target_bind_local_position(b)
   - native_animation_bind_local_position(b)
compiled_proportion_rotation(b) ~= identity
```

最终两套世界模型都覆盖 53/53 根核心骨和 101 帧：平移最大误差 `0.003148004 su`（项目闸门 `0.05 su`），
旋转 identity 最大误差 `0`（项目闸门 `1e-4 rad`）。`CustomModel`、`ragdoll`、`reference` 另外各审计 52 根
非根核心骨；根骨因为 StudioMDL 的动画基被明确排除，并写明了原因。项目闸门为位置 `0.02 su`、旋转
`0.01 rad`，三组都通过。

HLMV 拿不到有效姿势时，本项目把 `anim_hunter.ani` 的真实 idle 帧、候选编译后的 bind 和 `a_proportions`
合成，比较手腕相对锁骨的向量和 Head 的四元数：

| 探针 | 最终候选 | 被否决 / 旧坏候选 |
| --- | --- | --- |
| `Idle_Standing_01` 左手下倾 | `-39.94..-35.96°` | 约 `-9.41..-5.29°` |
| `Idle_Standing_01` 右手下倾 | `-38.35..-33.45°` | 约 `-7.54..-2.42°` |
| `Idle_Crouching_01` frame 0 左 / 右 | `-63.01 / -55.38°` | `-28.96 / -22.99°` |
| idle 时 Head 与成功参考的最大旋转差 | 约 `0.000002°` | 不适用 |

这些角度只能作本案的正负对照。通用闸门要用兼容的已知好候选、已知坏候选和当前动画采样重新校准；关键是查
真实的关节运动学，而不是只看静态 SMD 或全局边长分位数。

### 2.7 挂点、命中盒、物理和两个世界模型变体

source-fit 改了支点后，不能默认挂点和命中盒是对的，也不能为了保留原版的世界坐标把它们反向拉离角色。
局部接口和最终几何关系要分开审计。本案结果：

- 6/6 个挂点保留，相对原生的 local 矩阵最大误差 `0.0000114`；
- `forward` 离可见面部最近表面 `0.139 su`；手、脚、blur 挂点也贴近对应几何；
- 17/17 个命中盒的骨、hitgroup、local min/max 与原生和成功参考逐项一致；
- 身体 + 脸部顶点的命中盒并集覆盖率 `89.44%`，外部距离 P99 `0.862 su`、最大 `1.949 su`；头发、尾巴和
  服饰不计入身体命中盒的覆盖闸门。

L4D2 和 L4D1 的世界模型用同一套自定义 bind，但各自按自己的 modelname 在同一轮里编译 MDL/VVD/VTX/PHY。
两份物理源可以相同，编译出的 PHY 仍不能互相复制，因为配套文件的 checksum 各属各的世界模型。

### 2.8 第一人称 claw 用另一种 bind 策略

参考 mod 的 40 骨手臂不是基准 viewmodel ABI。本案从当前原生 L4D2 / L4D1 各自的 41 骨 reference 建立目标，
保留 `L/R_Ulna` 和 `L/R_Wrist`，再把选定的 Nyako 手臂几何分别做 bind 空间重定向：每套源手臂 8,907 个三角，
编译后 LOD0 5,731 顶点，都没有 PHY。

世界模型用 source-fit 骨架、可见网格不做逐骨重烘焙；两套 claw 面向各自原生的 41 骨 viewmodel 静止姿态做
bind 空间重定向。同一个 Mod 可以按运行时目标选不同的 bind 策略，但同一份几何不能既做 source-fit 又做
target-fit。「世界模型不做 LBS」也不能扩成「整个 Mod 都禁止 bind 空间重定向」，策略属于具体的运行时目标和
具体几何，要分开选、分开验收。

### 2.9 HLMV 始终没有有效结果

第一次用相对的模型路径打开 HLMV，工具按启动时的工作目录而不是预期的编译沙盒解析，显示了错误路径下的红色
`ERROR`；之后 HLMV 进程不稳定，始终没拿到当前模型的有效姿势视图（路径规则见
[Karin Y 替换 Witch](19-karin-y-witch-case-study.md) §4.1）。因此本案从没把 HLMV 记为通过。离线阶段改用：
编译 bind 往返、编译后比例和序列的解码、真实 ANI 动作合成、关节向量、Head 四元数、几何位移和 VTX 映射。

HLMV 没有有效结果，既不是视觉通过，也不能证明模型失败。工具闸门不可用时，保留「未知」状态和替代证据，
最终仍由游戏实测来定。

## 3. 编译、材质与发布

- 两套世界模型各 85 骨、93 个序列、LOD0 33,816 顶点、18 个 solid 的 PHY；两套手臂各 41 骨、LOD0 5,731 顶点。
  四组模型都通过 MDL/VVD/VTX checksum、top-3 蒙皮和逐 bodypart/model/mesh/strip-group 的 VTX 映射检查。
- 材质闭包为 18 个 VMT + 7 个 VTF：4 张 DXT5 ColorAlpha、3 张 DXT1 法线、12 mip；透明只用 alphatest；
  所有 VMT 自带 Hunter 的燃烧 proxy。
- 包里是 14 个模型配套文件、18 个 VMT、7 个 VTF、2 个 addon 元数据文件；散装目录和 VPK 的路径、CRC、字节数、
  SHA-256 逐项一致。

数量都是本项目的个案值。通用的是：显式清单、打包前重新哈希编译和 UV 报告、拒绝 QC/SMD/参考资产/只供编译
用的文件、逐文件核对包内容。

被否决的原生 bind 重定向包连同报告和截图都保留。用户截图推翻静态推断后，要给漏掉的数据层补闸门，而不是把
旧报告改写成「从未通过」。

## 4. 未解决 / 未检查

最终候选是整体验收，下面这些没有逐项测：

- 各地图、每种攻击和扑击动作；
- L4D1 变体；
- 第一人称 claw；
- ragdoll、燃烧、材质；
- 每条抖动骨链、FOV。

另外：

- HLMV 始终没有取得有效的候选姿势视图，没有 HLMV 证据（§2.9）。
- 游戏 build 号没有记录。
