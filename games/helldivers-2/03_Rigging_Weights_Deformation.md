# 骨架、权重与变形

本文讲《绝地潜兵2》角色替换里的坐标空间、rest 与 inverse bind、局部骨调色板、权重迁移、连通片、LOD、
肩腹接口和手指。

方法来源：

- 通用权重、手指和资源格式：New_SR24（[案例](case-studies/New_SR24.md)）。
- 肩部主方法（非 IAS 构建，2026-12 起）：在角色自己的骨架上摆锁骨和上臂、`Shoulder` 归 `chest`，见 §5.8 和
  [Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md)。
- 语义轴 rest→bind、肘腕连续（RefBindAxis）：[Karin Nyako RE2310](case-studies/Karin_Nyako_RE2310.md)。它的肩部做法
  （上臂根闭合到原生肩关节）已被 §5.8 取代。
- 跨体型的开放肩缝：[DR03](case-studies/Karin_DR03_CM10_EX00.md)。
- 源 Shoulder / UpperArm 折叠到目标单肩骨、按角色克隆完整 Unit、骨盆桥接：
  [Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)（v1 实机反例，v2 离线审计）。
- 自然肩缝权重优先、不用 clavicle 整圈覆写、差分姿态的运动骨集合、DS42 归属 Unit 克隆的实机正向证据：
  [SSF](case-studies/Karin_SSF_FS37_SC15.md) v4。

各项目的当前状态以项目目录为准。

用词：**Ref** 指用户指定的参考 Mod（它的制作 Blend 和编译后的三件套）；**参考 Unit** 指 AQ 替换时提供 entry 和
bind 的那个 Unit（New_SR24 里是 O44）；**载体**指按角色选定、只编译一次再整体克隆的完整 Unit。

证据口径：

- 标「格式行为」的条目由 AQ / HD2SDK 的代码路径、序列化字段或独立二进制回读确认，只对当时的工具版本成立
  （`build-sensitive`），换工具或游戏更新后要复测。
- 其余方法条目来自真实 Mod 的构建、审计或实机截图，实机证据级随条注明。方法可以迁移，模型尺寸、阈值和骨集合不能照抄。
- 骨数、点数、半径、阈值、FileID 都是 `case-derived`，汇总在 §12，新角色必须重测。

## 1. 三个互相独立的合同

一个能用的蒙皮模型要同时满足三条，任何一条都不能替另一条作证：

| 合同 | 内容 |
| --- | --- |
| 几何 | 顶点到底处在哪个 mesh-local 空间；是否还保持源角色的形体 |
| 绑定 | TransformInfo / MeshInfo / BoneInfo / inverse bind 是否同源、自洽 |
| 权重 | 每个 Unit / LOD 的局部骨调色板、每点权重、跨分件边界是否连续 |

- **AQ 整 Unit 替换带走的是参考 Unit 的整条 entry**（格式行为）。它保留参考 entry 的 `TransformInfo`、`BoneInfo`、
  `MeshInfo transform`、inverse bind 和 section 结构，再把 FileID 改成目标的 `Z_SwapID_N`。
  不是「目标 Unit 保留原 bind，只换 RawMesh」。详见 [资源合同](02_HD2_Resource_Contracts.md)。
- **几何看着对、中立姿态蒙皮是 identity、姿态渲染全绿，任何一项都不能单独证明游戏里正确。**
  New_SR24 V10 的 11/11 Unit、52/52 集成、9/9 局部闸门全部通过，仍被用户截图否决（`runtime-rejected`），
  因为测试用的驱动矩阵没有覆盖游戏的外部骨架合同。V11 的编译后外部驱动检查确认：候选自带的预览 rig 会给出假阳性。
- **保留源角色形象。** 默认保留源文件确认的保存外观（Basis，或保存时的 current shape mix），只允许有证据的
  全局刚性 / 等比变换和 rest 到 bind 的转换。不要按 HD2 原版骨长逐段拉伸肩、腹、大腿和脚。肩部例外地要在角色
  自己的骨架上摆锁骨和上臂（§5.8）：这是换姿，不是把肩拉到原生骨长；上臂根留在角色自己的宽度。
  New_SR24 比较过 C4 与 D7 的骨架：核心骨段同源，不需要去拟合原版体型。

## 2. 坐标空间与几何来源

### 2.1 写进去的一定是参考 Unit 的 mesh-local

- AQ 的 `GetMeshData` 直接序列化 `mesh.vertices[].co`，不会替你应用 Blender 的 object matrix；运行时仍会再套
  Unit 里的 `MeshInfo transform` 和 inverse bind（格式行为）。
- 把 world / armature 空间的点直接当 mesh-local 写进去，运行时会再套一次参考 Unit 的 transform，表现为整体偏移、
  肢体错位或非均匀拉伸。
- 制作输出把 object transform 归一成 identity，报告里记录完整矩阵链，不要只比较包围盒。

把变换链写清楚：

```text
p_source_object
  -> 源 object / armature 关系
  -> 已证明的全局刚性 / 相似变换（需要时）
  -> 参考 Unit 的 armature 空间
  -> inverse(参考 Unit 的 mesh-to-armature)
  -> p_donor_mesh_local，写入 vertices[].co
```

若 `p_armature` 已在参考 armature 空间，`M_mesh` 是参考 Unit 的 mesh-to-armature：

```text
p_mesh_local = inverse(M_mesh) * p_armature
```

矩阵的行列约定以当前 SDK 的转换函数为准，不要凭公式猜转置。

### 2.2 不要从导入骨的显示形状推断人体骨段

Stingray 骨导入 Blender 后通常显示成约 `0.05 m` 的编辑骨。bone roll 和 `matrix_local` 表示资源 transform 的方向，
不是「骨头 head 指向下一关节」的人体方向。New_SR24 V1–V3 直接用目标 edit-bone roll 做 A-Pose / 逐段拟合，
结果长发上翻、四肢拉伸。先从参考源模型和已编译的 Unit 证明关节 frame，再决定要不要做 rest 转换。

### 2.3 几何来源要独立于 bind 验证

保形项目冻结一条源几何公式，逐顶点核对：

```text
p_candidate = declared_bind_retarget(s * R * (inverse(M_source_armature) * M_source_object * p_source_frozen) + t)
```

- `p_source_frozen`：已证明的 Basis，或保存时的 current mix。
- `s / R / t`：唯一一个、能解释、有参考对应证据的全局相似变换。
- `declared_bind_retarget`：要由有符号语义轴和目标 bind 证明（§3.5）。
- 每个顶点都要能追溯到这条公式，或追溯到事先声明的局部几何改动。不允许无法追溯的区域缩放和「视觉修型」。

rest 一致并不能恢复已被静态拟合破坏的几何，几何来源和 bind 要分别验收。V10 的独立几何审计逐个 float32 分量
证明普通顶点和桥接顶点都来自源 Basis 公式，最大位置残差为 0。V10 的 `s=1.7514482660417752`、平移和
绕 Z 轴 180° 只属于 Karin / O44，不是 HD2 通用值。

## 3. Rest、层级与 inverse bind

### 3.1 LBS 基本关系

用齐次坐标表示线性混合蒙皮：

```text
p_pose = sum_i w_i * D_i * p_bind
D_i    = G_i_pose * inverse(G_i_rest)
sum_i w_i = 1
```

在 HD2 Unit 的参考 mesh-local 约定里，对骨语义 `i`：

```text
G_relative_i = inverse(G_mesh) * G_bone_i
inverse_bind_i = inverse(G_relative_i)
neutral_i = G_relative_i * inverse_bind_i ~= Identity
```

- `G_mesh` 来自该 LOD 的 `MeshInfo.TransformIndex` 指向的 TransformInfo；`G_bone_i` 来自 BoneInfo `RealIndices`
  对应的 TransformInfo。不能假定 mesh transform 总是 root（格式行为）。
- 当前 Stingray / AQ 路径把矩阵按转置的 row-major 存储。经 SDK 转成 Blender matrix 后，如果直接改原始 16 个 float，
  平移在索引 `12:15`（格式行为，V21 的手指编译器按此实现）。
- 改了 global TransformMatrix 的 origin，还要用 `inverse(parent_global) @ child_global` 重算对应的 local
  `Transforms[].pos`，并对每个 LOD 中受影响的 BoneInfo 行、按该 LOD 自己的 mesh transform 重算 inverse bind。
- 中立 identity 逐骨、逐 Unit、逐 LOD 检查，不要只看最终网格「好像没动」。

### 3.2 中立 identity 是必要条件，不是充分条件

候选 rest 和候选 inverse bind 按同一个错误假设生成时，`rest * inverse_bind ≈ I` 照样通过。V10 的中立最大残差只有
`2.4587e-7 m`，跨 Unit 的 origin / 骨段差为 0，实机仍严重扭曲（`runtime-rejected`）。

所以任何 bind 验收都要再用外部 rig 施加姿势，并在最终编译出的 Unit 上回读验证。外部 rig 取自参考 Unit、
且已在游戏里跑通过；New_SR24 从 O44 参考 Unit 提取了完整 bind 合同，作为外部预览 rig 和 bind 基线。

### 3.3 不要逐骨拼接不连续的 origin

把骨 `i` 的 rest origin 改动记作 `delta_o_i`，多权重点在中立附近的静态错位近似为：

```text
delta_p ~= sum_i w_i * delta_o_i
```

符号和旋转项取决于矩阵约定，结论不变：相邻骨的 origin 改动不连续，混合区就会剪切。

- 从不同来源逐骨拼 origin（New_SR24 V5 逐骨复制 O44 的 origin），多权重边界会出现 `sum(weight * origin_delta)`
  型静态剪切。用一套连续、可证明的 rest 来源。
- 改 rest 时优先保持一套已证明的全局来源。必须选择性改时，只改拓扑和 Unit 归属都明确隔离的语义，其余
  TransformInfo / inverse bind 行按字节冻结。
- 被移动的骨如果有不在修改范围内的后代，就不可能同时保持该后代的 global transform 不变。编译器要么传播改动，
  要么直接拒绝。V21 明确检查「手指骨下面没有挂非手指的后代」。

### 3.4 跨 Unit 一致

- 同一个可见关节语义出现在多个相邻 Unit 时，origin、父层级和 basis 要一致，否则要有专门的接口证明。
  混用不兼容的 rest 来源会跨 Unit 拉伸。
- 选择性预处理 rest 只适合语义归属封闭的 Unit；非目标骨行和所有相关后代要冻结或显式传播。
- V16 用 51 个 origin、按分件一致的基线；V21 合同含 49 个 origin，其中只允许改写 30 个手指 origin。
  这些计数不能推广到别的角色。

### 3.5 源 rest 到目标 bind：按语义轴逐骨烘焙

全局仿射只能把整个人放进目标的尺度和朝向，消不掉源 VRChat T-pose 和 HD2 / Ref bind pose 之间逐骨的 frame 差异。
如果顶点仍围绕源 rest 的枢轴排列、却由目标 inverse bind 驱动，肩臂、手指和腿脚会绕远端枢轴转开。

做法是先给每根源骨建立有符号的语义纵轴，再和目标的父子关节链对应。RE2310 里源 Blender 骨段沿 local `+Y`，
所选 Ref 的 HD2 `TransformInfo` 链沿 local `+X`，肩部和手指用：

```text
C_y_to_x = [[ 0, 1, 0],
            [-1, 0, 0],
            [ 0, 0, 1]]

D_b = G_b * L_b * C_y_to_x * inverse(S_b)
p_bind = sum_b(weight_b * D_b * p_source_affine)
```

- `S_b`：全局仿射之后的源 rest frame。
- `G_b`：Ref / 游戏的 bind frame。
- `L_b`：只沿目标链轴、由父子枢轴距离推出的长度配准。
- 左右用同一个语义 basis。源骨架本身已经镜像，不要再人为翻转一侧。
- 全局等比尺度留在 `p_source_affine` 里。构造刚性 frame 时只去掉骨 frame 的 scale，不要把角色尺度一起抵消。
- `L_b` 非均匀时，法线按每个 influence 线性部分的 inverse transpose 变换，再归一化。

肘、膝、踝的目标 raw bone roll 不一定左右镜像。宽袖和连续肢体优先用父子轴的最短弧旋转：

```text
u = normalize(source_child - source_parent)
v = normalize(target_child - target_parent)
Q = shortest_arc(u, v)
lambda = length(target_segment) / length(source_segment)
```

Hand 继承 LowerArm 的完整线性变换，在目标腕部重新锚定；Ball / Toe 同理继承 Foot。末端 frame 单独重建，
会在混合权重点产生腕 / 踝剪切。实现见 RE2310 v5 的 retarget 脚本（[工具与脚本](08_Tools_And_Scripts.md) §3.1）。

## 4. 局部骨调色板与制作合同

- O44 / AQ 路线用 `LegacyWeightNames=True`：顶点组名是每个对象自己的局部 `0_N`，不是全局骨数组下标（格式行为）。
- 同一语义骨在不同 Unit、LOD、section 里可能是不同的局部下标。语义到局部下标的映射要从各自的
  BoneInfo / RealIndices 显式解析，不要猜全局下标（格式行为）。
- O44 的制作网格没有持久化的 Armature Modifier。预览时可以临时加语义顶点组和 modifier，保存 / 导出前要恢复
  制作合同，并证明临时对象已经清掉。
- 每个导出网格的 object transform 是 identity，没有父级和 modifier 残留；所有正权重组都能解析；未知组不能有正权重。
- float64 里归一不代表 float32 / 打包后的权重仍合格。制作阶段和序列化之后各查一次。
- 权重污染审计先按严格的 `weight > 0.0` 枚举，再按空间、组件和权重大小判断。不要用显示阈值把极小权重藏掉，
  它们在大角度旋转下会被放大。
- 没有正权重不代表骨可以删。root、twist、toe、ball 这类辅助骨仍可能参与 TransformInfo 层级、mesh transform
  或动画传播，要按参考 Unit 保留和验证。V16 的 rest / 正权重审计逐项列出了 origin、辅助骨、49 根正权重骨和
  top-4 状态。
- New_SR24 / O44 每顶点最多 4 个 influence。换参考 Unit 要重新读格式，不要把 4 当成所有 HD2 资源的常量。

每个对象至少报告：

```text
vertex_count / triangle_count / topology digest
local palette semantic map
unweighted_vertices
vertices_over_influence_limit
max(abs(sum(weights)-1))
wrong-side positive weights
raw float32 weight digest + normalized semantic digest
```

## 5. 权重处理

### 5.1 先按连通片和用途分类

- 连续皮肤 / 衣料、分离的硬附件、袖口小片、腰带、短裤、鞋和飘带，不能用同一种迁移策略。
- 最近三角形重心插值适合把参考权重迁移到拓扑连续、语义对应的表面；在靠得很近但不相连的附件上会采到错误的表面。
- 材质 ID 不是可靠的组件选择器。New_SR24 有 130 个相关连通片共用同一个 Atlas 材质（V13 组件分析），
  要结合对象用途、组件 ID、拓扑、包围盒和权重语义来选。
- 小的刚性附件优先整片继承可信基线，或明确指定父骨语义；不要在片内按到参考表面的距离逐点混合。
- 每个改动过的组件都要有清单。

先生成连通片清单：

```text
object / LOD / component_id
vertices / faces / bounds / material set
winner-bone histogram / positive-bone set
changed-row count / implicated pose-edge count
```

### 5.2 赢家骨跳变是高价值报警

对顶点 `v` 定义赢家骨：

```text
winner(v) = argmax_b weight(v,b)
```

刚性小片的相邻顶点如果在语义相距很远的骨之间跳变，动画时通常会被撕开。V7 用最近表面迁移，短裤边的最大边长比
到 `19.2066`、右袖小片到 `15.8453`，根因就是相邻点采到了不同的参考表面。最后的做法是整片回退到可信权重，
只在连续边界做窄域过渡。

赢家骨相同也不等于连续，还要比较完整权重行和姿态边长。

### 5.3 保持局部语义质量，不要整行扩散

只允许一组骨在局部重新分配时，定义语义池 `P`：

```text
mass_P(v) = sum_(b in P) w(v,b)
q(v,b)    = w(v,b) / mass_P(v)
w_new(v,b) = mass_P(v) * q_new(v,b),  b in P
```

池外权重逐位保持，池的总质量守恒。这个方法只适用于「权重确实是根因、修改范围已经证明」的局部问题，
不能拿来掩盖错误的参考、错误的分件或错误的 rest frame。

### 5.4 肩部跨对象边界：按游戏空间分件，不手工雕形

RE2310 证明：分件要先解决 Torso / Arm 的面归属和腋下位置，再谈权重。肩形本身（锁骨和上臂怎么摆、权重给谁）
按 §5.8 做；本节只管分件。

1. 按源权重语义识别 shoulder / UpperArm 候选面。
2. 把面心转换到游戏空间，再套从精确 Ref 测得的躯干包络。游戏空间的阈值不能在源空间用。
3. 每个源面恰好分给一个分件；零归属、多归属和无法解析的面都直接判失败。
4. 分件边界复制顶点，不移动几何。从面归属和中立坐标冻结权威的缝点 / 缝边集合，其拓扑要和源 / Ref 的声明一致：
   Ref 证明是单闭环才强制单闭环；开放或多组件衣物允许开链，但两侧要覆盖声明集合、坐标一致、共享同一条完整权重行。
5. `BodyRope`、`Choker`、`Fuda`、`neck_ribbon` 这类 Torso 附件保持自己的分件，不套上臂轭部的规则。
6. 上背从颈部到腋下的绳子如果跨到了大臂，先判定为腋下 / 近端上臂分件错误，不要先改绳子的权重。

局部抬肩峰、外扩肩帽或缩放近端上臂，会做出圆肩、健硕肩和断面，这条仍然成立。但「肩部只做一次整体变换、
不许改形」已作废：Karin Nyako v5 的 `local_shape_edits` 虽然为空，上臂根却被闭合到原生肩关节，结果是宽平的冰箱肩
（§5.8）。当时拿来证明「参考没改过肩」的 Riptide DS42 `Body_base` 是作者已摆好姿势的中间体。

该案例的 Ref 包络是 `abs(game_x) <= 0.2585172355 m`，每侧 18 个坐标一致的边界点、单闭环、共享权重误差 `0.0`。
这些值只属于 [RE2310](case-studies/Karin_Nyako_RE2310.md)，新角色必须重测。

### 5.5 源多级肩链折叠到目标单肩骨

源骨架可能用 `Shoulder -> UpperArm -> LowerArm` 表达肩带 / 锁骨和真正的上臂，而目标的完整载体只提供一个主要的
肩部变形关节。先比较两边的语义骨数和最终 Unit / LOD 的骨调色板；只有 Ref 明确证明两组源权重都应由一个目标关节
驱动时，才做多对一：

```text
source Shoulder weights + source UpperArm weights
  -> one target shoulder semantic
```

折叠后的校正以真实的 `UpperArm -> LowerArm` 运动段为锚，不要把较短的源 Shoulder 显示段当肱骨：

```text
u = normalize(p_source_lowerarm - p_source_upperarm)
v = normalize(p_target_elbow - p_target_shoulder)

R0     = ortho(G_target_shoulder) * C_semantic * inverse(ortho(S_source_upperarm))
Qclose = shortest_arc(normalize(R0 * u), v)
A      = I + (lambda - 1) * u * transpose(u)
L      = Qclose * R0 * A
t      = p_target_shoulder - L * p_source_upperarm
```

- `R0` 保留已证明的载体肩部 frame 的 roll；`Qclose` 只补上让真实链轴闭合所需的最小摆动。
- 左右用同一个有符号语义 basis，不要额外翻转一侧。
- 源 Shoulder 和 UpperArm 折叠后共用同一个校正。只让其中一组闭合，会留下一块没测过的肩部权重区域。
- shoulder 和 elbow 可以用不同的 roll 策略。宽袖的 elbow 往往要用父子最短弧旋转，不要把肩部算法机械套到整条手臂。
- 非均匀 / 逐 influence 的线性变换下，法线用 inverse transpose 后再归一化。

证据级：Umbrella v2 `offline-accepted`。Umbrella v1 的肩部端点闭合已接近 0，仍因源骨语义拆分错误、缺少缝的闸门、
混用目标原生 Unit 的 bind，在游戏里断开（`runtime-rejected`）。端点闭合是必要闸门，不是「肩膀没问题」的充分条件。
算法、反例和数值见 [Umbrella 案例](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)。

**2026-12 起对非 IAS 构建已被 §5.8 取代**：上式的 `t = p_target_shoulder - L * p_source_upperarm` 把角色的上臂根
平移到原生肩关节，源 `Shoulder` 权重也给了目标 shoulder，两者合起来就是冰箱肩。VRM 类骨架改为 `Shoulder` → `chest`、
`UpperArm` 单独 → 同侧 shoulder，上臂根不平移。本节的 roll 保留、最短弧闭合和法线规则仍可用于肘以下的段。

### 5.6 自然缝权重优先，分件后的编辑逐个接口证明

分件产生重复的边界点后，先在预定的最终来源链里对两侧分别投影源权重，再比较完整的语义权重行：

```text
W_a_natural = project(source weights, final lineage of role A)
W_b_natural = project(source weights, final lineage of role B)
natural_error = distance(W_a_natural, W_b_natural)
```

- `natural_error=0`，且骨集合、分布与 Ref / 源一致时，保留自然权重。不要再把整条缝锁成 clavicle / chest / root，
  也不要为了「平滑」加固定两圈或固定比例的过渡。
- 覆写前的误差很大时，应触发骨调色板、归属 Unit 和投影映射的复查。只报告覆写后的误差等于把报警藏起来。
- 几何用的 rest 到 bind 校正和最终运行时权重必须是同一个骨语义。几何按 `D_shoulder` 烘焙后再改绑 clavicle，
  中立姿态可能闭合，差分动作仍会断。
- 分件后的每处缝编辑都要列出目标接口、改动点、骨语义、理由和改动前后对比。肩、腰、髋腿分别决定，不用全局开关。
- 缝的间隙只能抓到两侧分离。还要查手臂 / 腿内部相邻边的边长比，防止错误的过渡圈把裂缝挪到肢体中段。

证据级：SSF v4 `runtime-confirmed`。SSF v3 的 171 点肩缝在 clavicle 覆写后离线完全一致，游戏里肩线却不对、
上臂中段断裂（`runtime-rejected`）；v4 恢复自然的 `chest + side shoulder` 权重，并改用 DS42 归属 Unit 克隆，
经用户实机验收。完整失败链和数值见 [SSF 案例](case-studies/Karin_SSF_FS37_SC15.md)。

SSF v4 的实机验收针对肩缝连续和上臂断裂，没有记录对肩宽的判断；它的 bind 转换沿用 RE2310 的 Shoulder / UpperArm →
shoulder 映射。新的非 IAS 构建，肩部按 §5.8 做。

### 5.7 镜像要比较完整三维语义

- 左右源骨架通常已经镜像，同一个语义 basis 直接作用两侧，不要再手工加左右符号。
- 只比较 `abs(x)`、包围盒或径向距离，会掩盖前后方向相反。要比较完整三维质心、目标局部横向分量的符号和世界前后方向。
- 左右几何可以有真实的、有证据的不对称，但要由 Ref、拓扑或组件清单证明，不能把一侧转错解释成「模型不对称」。

### 5.8 非 IAS 构建的肩部：摆角色自己的骨架，不吸附原生肩关节

适用于所有不走 IAS 的角色替换（PB Runtime / 原生骨架蒙皮）：网格直接蒙到固定的陆战队员骨架，原生 `l_shoulder`
离中线 0.210 m，而少女体型的上臂根通常只有 0.12 m 左右。IAS 构建用 IAS 自己的重定向，不受影响。

**冰箱肩的成因**（Karin_Original v5、Nyako RE2310 v5）：

- 上臂根被平移到原生肩关节（§5.5 的 `t`），三角肌和袖子跟着往外搬，落肩起点从手工版的 148–155 mm 推到 218 mm。
- VRM `Shoulder_L` 映射到了 `l_shoulder`，肩顶留下一大片 chest / l_shoulder 长渐变（Nyako v5 肩关节 0.12 m 内 chest 占
  75.7%）。手臂放下时 chest 不动，宽平台钉在半空，站姿肩宽多出 5–6 cm。

**做法**（从手工的 Riptide / PicodraTech 逆向，Riptide 上半身用它重现到中位 15 µm、最大约 40 µm）：

1. 烘焙保存的形态键，整体相似变换一次。
2. 在角色自己的骨架上摆姿势，左右镜像：锁骨向下转（Karin 27°），上臂根随之下降、**留在角色自己的宽度**
   （Karin |x| ≈ 0.117 m）；上臂向下转（Karin 30°），径向不缩，沿轴缩放取「原生肘高 / 摆后段长」并限制在
   [0.95, 1.08]；前臂最短弧转到原生手腕；手和手指对齐原生手骨。
3. 衣服用同一个骨骼姿态场做 LBS（法线逆转置），袖子、绑带和皮肤一起动。
4. 权重：`Shoulder` / `Chest` / `Breast` → `chest`；`UpperArm` 及袖子骨 → 同侧 shoulder；`LowerArm` → 同侧 elbow；
   clavicle、twist 为 0。摆后 |x| ≥ 0.235 m 的上身顶点清掉 chest 再归一化，手臂单元不留 chest。
5. 切分：肩顶整块留在 Torso，接缝放在同侧 shoulder ≥ 0.98 的环上，两侧位置、法线、权重一致，导出量化后再查。
6. 腋下极端姿势穿插时，腋下一侧局部上抬，最多 7 mm。
7. 垂挂的链（长袖、飘带）制作时绕挂点转回重力方向，否则 PB 一开始就把它们甩回去、撕开蒙皮。

窄的原因：摆好后网格上臂比原生骨轴偏里、偏下、偏前几厘米，引擎绕原生肩关节放下手臂时，这个偏心转向身体内侧。

**离线验收门**（左右分别测；手臂绕原生肩关节再下垂 0° / 45° / 75° 做静态 LBS）：

| 项 | 门槛 | 手工版参考 |
| --- | --- | --- |
| 上臂根离中线 | 0.11–0.13 m | Riptide 0.117 |
| 落肩起点离中线 | 140–165 mm | PicodraTech 155 / Riptide 148 |
| 肩关节 0.12 m 内 `l_shoulder` 权重占比 | 0.68–0.85 | 0.73–0.79 |
| clavicle / twist 最大权重；手臂单元 chest | 0 / 0 | 0 |
| 下垂 45° 时肩关节高度半宽 | ≤ 0.250 m | 0.242 |
| 下垂 45° 时三角肌 / 袖子半宽 | ≤ 0.270 m | 0.258–0.265 |
| 接缝撕裂（0° / 45° / 75°） | ≤ 0.01 mm | 0 |
| 严格面片穿插（0°–75°） | 0 | — |
| 手腕枢轴误差 | ≤ 1 mm | — |

门槛是从手工版定的设计值（`case-derived`），不是引擎上限。Nyako 试点里权重占比被横过肩部的躯干绳饰拉低、75° 有
3–4 处真实的身体接触，原因和数值见 [Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md) §6。

证据级：方法逆向 `reference-inferred`（两份独立分析一致）；Nyako 全甲 PB 试点 `offline-accepted`，2026-12-18 agent
在测试机上目测一次（`runtime-load-pass`），用户结论待定。抬臂动作、锁骨自身动画、肘内侧和垂挂链都还要实机看。

## 6. 手指

### 6.1 两条已证伪的路线

- **把全部手指权重并到 `hand`**：不再扭曲，但手指完全不动。New_SR24 V4e 被用户否决。
- **保留手指权重，但序列化的枢轴离关节过渡区约 `114 mm`**：手指被拉成折线 / 长条。V7 被用户实机截图否决
  （`runtime-rejected`）。

### 6.2 用父子权重交集估计关节位置

对子手指骨 `c` 和它的父骨 `p`，用父子权重交集作为关节支撑：

```text
bridge_weight(v) = min(w(v,p), w(v,c))
origin(c) = sum_v bridge_weight(v) * world_position(v)
            / sum_v bridge_weight(v)
```

- 这样得到的枢轴落在实际的父子混合环上，而不是指尖、包围盒中心或 O44 另一个角色的关节。
- 公式里的 `world_position` 要先转换到预处理 rest / TransformInfo origin 所用的同一个冻结坐标空间。
  制作对象的 object matrix 不是 identity 时，不能直接把 Blender 的 world 坐标写进序列化 origin。
- 每根骨的过渡支撑都不能为空；左右、各手指、每级 LOD 的输入摘要和质心应一致，或在声明的容差内。
- 改了 origin 之后只重算对应手指的 inverse bind，所有非手指行保持基线不变。
- V21 是左右各 5 指、每指 3 节，共 30 根手指骨。

### 6.3 手指权重要局部化，但不能用一个距离阈值粗暴截断

- 袖口、饰件上的微量手指权重会在大角度旋转下拉出极长的尖刺。按连通片、手指权重占多数的支撑区和到最近枢轴的距离来定位。
- V5 初版曾把手指权重扩散到约 2000 个袖口 / 饰件顶点；清掉远端支撑后，30 根可动骨全部保留。
- 手指专项通过后，仍要对微型袖口附件跑非对称行走。附件保留自己的 elbow / hand 语义，不能吸收远端的微量手指权重；
  清掉的手指权重转给语义父骨（通常是 hand / elbow，要按组件证明）。
- 过渡区权重限制在合理的枢轴距离内，最多 4 个 influence。
- 「离最近手指枢轴超过 8 cm 清零」和 R2 的 3 点保护都只是 Karin 的诊断结果。新模型先看组件、权重大小和目标动画，
  不要照搬。

### 6.4 手指闸门必须真的转动手指骨

标准姿势不转手指骨，就发现不了手指的 bind 错误。手指专项至少检查：

- 30/30（或本模型全部）手指骨都有正权重点，并在确定性的握拳动作里产生位移。
- identity 姿势的最大误差接近浮点噪声；重复施加同一姿势，输出一致。
- 每个父子过渡环都不为空，质心与序列化的枢轴对齐。
- 手指权重占多数的顶点是局部的，没有污染远端的袖口 / 头发 / 饰件。
- 每根手指和整体的边长比 min / P99 / max / mean 都要看，不能只看平均值。
- 抬臂和双手握拳同时施加，覆盖耦合回归。
- 编译后从 Unit 反序列化 TransformInfo、BoneInfo 和权重，再跑同一套测试。

## 7. 分件接口：肩、腹、头颈、腿脚

按症状查表见 [排障手册](07_Troubleshooting_Playbook.md) §2–§3。本节写的是定位顺序和案例结论。

### 7.1 肩膀断开或变圆：按责任层逐层排查

前一层没闭合，不要进入下一层：

1. **参考身份**：精确的 Ref Blend、编译后的三件套和同角色源是否锁定。发现参考用错，就隔离所有由它派生的阈值、
   几何和候选，不在上面继续调肩。
2. **源轮廓**：源 current mix 里的肩帽、肩胛和腋下是否完整。候选里出现未授权的局部形变，先回滚；
   不要用局部抬肩峰重新雕形。肩又宽又平（冰箱肩）时，先查上臂根是不是被吸附到了原生肩关节、`Shoulder` 是不是
   给了同侧 shoulder（§5.8）。
3. **语义骨数**：源 Shoulder / UpperArm 与目标 clavicle / shoulder 怎么对应。非 IAS 构建按 §5.8：`Shoulder` → `chest`、
   `UpperArm` → 同侧 shoulder；§5.5 的多对一只作历史参考。
4. **自然权重**：任何缝编辑之前，两侧按最终来源链投影的权重是否已经一致；覆写前的误差有没有被保留下来，
   而不是被覆写后的 0 盖掉（§5.6）。
5. **分件**：中立姿态里是否已有切口；权威缝点 / 缝边集合是否符合声明的闭环或开放拓扑，两侧覆盖完整、共点、
   完整权重行相同；上背的绳子是否仍从颈部走到腋下（§5.4）。
6. **肩 frame**：上臂是否在角色自己的骨架上摆好（锁骨、上臂角度，沿轴缩放在上下限内），上臂根是否留在角色自己的
   宽度（§5.8）。
7. **语义轴**：源骨纵轴是否有符号地映到目标链轴；不能只比较骨矩阵的相对旋转。
8. **肘腕连续**：LowerArm 是否用父子最短弧旋转加轴向段长配准；Hand 是否继承 LowerArm 的线性变换并在腕部重新锚定。
9. **序列化与姿态**：完整 Unit 的 bind 来源链是否一致。在制作文件和最终编译的 Unit 上分别跑待机、敬礼、举臂、
   左右手摸头和非对称行走；中立姿态下固定缝的对应点，姿态后不重新配对；专项姿态显式排除待证伪的替代骨。
   同时查有符号轴、左右镜像、前后方向、骨段闭合、缝间隙、上臂相邻边长比，以及正面、背面、两侧近景。

非 IAS 肩型的做法和验收门见 [Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md)；分件方法见
[RE2310](case-studies/Karin_Nyako_RE2310.md)；开放的跨体型缝见
[DR03](case-studies/Karin_DR03_CM10_EX00.md)；源肩骨折叠和完整 Unit 反例见
[Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)；自然肩权重、错误过渡圈和归属 Unit 克隆的实机正向证据见
[SSF](case-studies/Karin_SSF_FS37_SC15.md)。

### 7.2 腹部黑带与断层

腹部「黑带」要先分清是几何断开、深色内衬露出，还是腹部被拉长（分类表见 [排障手册](07_Troubleshooting_Playbook.md) §3）。
New_SR24 V17–V19 的经过：

- **V17**（`runtime-rejected`）：把一个 328 点 / 480 三角面的环形壳从 `spine2` 改绑到 `chest`。标准的 176/176 姿势
  因为这两根骨相对运动不够而假阳性通过，游戏里露出巨大的黑带。此后凡是语义迁移，都要专门驱动「旧骨对新骨」的差分姿势，
  并做编译后的组件审计。
- **V18**：精确回滚权重后仍有黑带。原因是深色内衬本身在分层后暴露，不是 UV、法线或缺面。
- **V19**（`runtime-confirmed`）：把可见分界挪到隐藏区域，排除错误的内衬，让 Torso / Hip 边界共享参考 Unit 已证明的
  同一个语义权重。非对称缝的间隙从对照组的 `0.1373919814 m` 降到 0，之后用户确认断层消失。
  共享语义是 `spine1=1.0`，涉及 Torso 151 点、Hip 172 点；其他角色要从参考 Unit 和自身拓扑重新推导。

### 7.3 头颈高度问题不等于全身缩放

- 先查桥接面属于 Helmet 还是 Torso、Torso 顶部高度、头部锚点和动画的遮挡量。桥接面放在 Helmet 里，换原版或别的
  Mod 头盔时就消失了。
- 局部抬高 Helmet / 颈口会做出长脖子，New_SR24 V8 已证伪。
- 只有在最终编译出的 Unit 上测接口高度、并组合多种头盔，才能区分「缺桥接」「槽位归属错」「bind 高度错」。

### 7.4 鞋尖卷曲与肢体折叠

- **鞋尖上卷**：先查是不是既把 Toe 权重并到了 Foot，又把 Toe 几何额外转了一次。New_SR24 V4c 的鞋尖上卷就是这种
  双重处理，删掉几何覆盖就恢复了源轮廓。
- **腿脚大面积折叠或交叉**：先怀疑 rest 到 bind 没覆盖完整的 `thigh -> knee -> foot -> ball` 链，而不是脚模型本身。
  每段用有符号的父子轴、最短弧旋转和轴向段长配准；Ball / Toe 继承 Foot 的线性变换并重新锚定。
- **脚趾静态穿出鞋面**：先核对源 Blend 里保存的 shape key 组合。烘焙要早于法线、分件和 bind 转换，并证明拓扑 / UV /
  权重 / 面归属不变。Karin Nyako v4 漏了 `Foot_HighHeel=1.0`（涉及 1,886 个顶点，源最大位移 `0.0305432 m`），
  实机露脚趾被拒（`runtime-rejected`）。

### 7.5 平底鞋踮脚：把鞋底摆平，种到原生靴底上

- **症状**：平底鞋的角色在游戏里像踮着脚站。WatchCat → CPR-80（2026-12-18 版，用户实机测出）的原因有两个：脚部
  重定向把踝 → 趾轴转到原生踝 → 前掌轴上，鞋底跟着抬跟 4.1°；整体竖直抬升后，最低点仍比原生 CPR-80 靴底低 2.9 cm。
- **先查 shape key，别急着归零。** 有 `Foot_HighHeel` 这类键时先看鞋的内部：WatchCat 的运动鞋外面是平底，里面藏着
  内增高楔，`Foot_HighHeel` 必须保持 1。设成 0 时光脚和袜子平了，但从鞋尖穿出约 2.5 cm（与 §7.4 的 Nyako v4 同类）。
- **修法**：只在腿部，绕原生踝关节做一个刚性摆平：用鞋底平面（底部 2 mm 内的顶点做最小二乘平面）求最短旋转把它
  放平（WatchCat 3.56°），再竖直平移让最低点落在**原生靴底**的高度（CPR-80 腿部 Unit LOD0 的最小 z，−0.0211 m）。
  这个变换在鞋顶以下完整生效，到膝盖平滑淡出成 identity；法线用变换雅可比的逆转置。
- **验收**：编译后的腿部 Unit 两侧最低点等于原生靴底高度；前后接触点高差换成的俯仰角接近 0（WatchCat 4.13° → 0.42°）；
  膝盖以上逐位不变。参考高度要从**同一件原生装备**的腿部 Unit 量，不要沿用别的载体的地面高度。
- 细节见 [WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md) §3。

## 8. 变形指标

### 8.1 姿态边长比

对中立姿态的边 `e=(i,j)`：

```text
r_e = length(p_i_pose - p_j_pose) / length(p_i_neutral - p_j_neutral)
```

- 同时记录 min、P01、median、P99、max。P99 看整体退化，max 抓只影响 1–3 个附件点的尖刺，两者不能互相替代。
- 中立长度小于 epsilon 的边可以跳过除法，但要报告跳过的数量；姿态后出现非有限点或塌缩边，单独判失败。
- 分别统计全对象、改动区域相关的边、每个连通片和手指区域。全对象统计会把局部灾难稀释掉。

### 8.2 跨分件的缝

先在中立姿态建立固定的对应集合 `C`，姿态后计算：

```text
d_seam_max = max_((a,b) in C) length(p_a_pose - p_b_pose)
```

同时记录 mean / P95 / P99 / max 和最差的那一类。不要在姿态后重新做最近点匹配，那会把已经分开的点配到别的表面上，
掩盖裂缝。

### 8.3 差分姿态

- 把权重从骨 A 改绑到骨 B，就要构造让 A、B 产生足够相对运动的姿势。日常的 A-Pose、蹲伏、举臂可能完全覆盖不到。
- 肩臂要覆盖 shoulder、elbow、hand 之间的相对运动，并加上待机、敬礼和左右手摸头；腹部语义迁移要让 chest、spine2
  或目标 spine 明显相对运动。
- 差分姿态要声明运动骨和排除骨，并报告实际的运动覆盖。把待证伪的替代骨和正确的骨一起转，就没有制造相对运动，
  间隙为 0 也是假阳性（SSF）。
- 姿势覆盖也要设下限：脚本可能因为骨名没解析、modifier 没绑上或姿势没真正施加，而「全部等于 1」误判通过。

### 8.4 有符号轴、镜像与骨段闭合

源父子链向量 `u_source` 经 retarget 的线性部分 `D_linear` 变换后，与目标链向量 `u_target` 比较：

```text
axis_cosine = dot(normalize(D_linear * u_source), normalize(u_target))
```

- 保留符号，不要用 `abs(axis_cosine)`。180° 翻转会被绝对值掩盖。
- 查骨段端点闭合：父段变换后的源子枢轴，要落到目标子枢轴上。非 IAS 肩型（§5.8）的上臂根和肘故意不落在原生
  肩 / 肘上（偏里几厘米），只要求手腕枢轴闭合，肩部改用 §5.8 的验收门。
- shoulder / elbow / hand 的质心（肩部取强权重区）做完整三维镜像，同时查目标局部横向分量的符号和世界前后方向，
  不要只比左右的 `abs(x)`。
- 径向 RMS 对绕枢轴的旋转不敏感，转错 90° 半径可以完全不变。它只能做尺寸诊断，不能代替有符号方向。
- 编译后要从最终 Unit 的 TransformInfo、BoneInfo 和权重重新计算。用源 armature 姿态或 builder 内存里的矩阵，
  会把同一个错误假设再跑一遍。

### 8.5 包围盒只能做冒烟检查

包围盒对角线、中心位移和总高度能抓整体爆炸，抓不到肩缝、手指反折、短裤嵌入或整圈内衬分层。任何「整体包围盒正常」
的结论都要配合边长、缝、组件和近景渲染。

## 9. LOD、Slim / Stocky 与序列化覆盖

- 改动要覆盖所有可见 LOD 和所有目标体型的 Unit。只修 LOD0，镜头拉远或切换装备时会复发。
- 参考 Mod 的 LOD0–LOD3 即使是复制出来的，也要逐级验证；顶点数相同不代表 BoneInfo、section 或骨调色板相同。
- 同一个制作点可能在 Slim / Stocky、左右槽和四级 LOD 里序列化成多行。报告里同时给「语义点数」和「实际写入行数」。
- 编译后检查每级 LOD 的 `RealIndices`、inverse bind 行、正权重的局部下标、section 起点 / 数量和 mesh transform。
  制作阶段通过不能替代序列化之后的检查。
- 非目标 Unit、非目标 LOD 和隐藏用的占位数据要与冻结基线逐字节一致。

## 10. 已证伪的路线

| 路线 | 为什么看着合理 | 实际结果 | 出处 |
| --- | --- | --- | --- |
| 按 HD2 edit-bone roll / 骨长逐段拟合 | 容易和原版骨架「对齐」 | 源角色比例被拉坏，发丝和四肢方向异常 | New_SR24 V1–V3 |
| 把 armature / world 空间的点直接写进 `vertices.co` | Blender 预览位置正确 | 运行时再套一次 MeshInfo transform，二次偏移 | 格式行为 + New_SR24 |
| 只替换 RawMesh，以为目标 bind 会保留 | 目标 ID 没变 | AQ 实际带走的是参考 Unit 的整条 entry，bind 来源错 | 格式行为 |
| 逐骨复制 O44 的 origin | 参考 Unit 已在游戏里跑通，看起来最可信 | 相邻 origin 改动不连续，多权重点静态剪切 | New_SR24 V5 |
| 只验中立 identity | 残差很容易做到极小 | 错的 rest 和错的 inverse bind 可以互相抵消 | New_SR24 V6 / V10 |
| 只用候选自己的预览 rig | 预览内部自洽 | 不代表游戏的外部驱动空间 | New_SR24 V10 / V11 |
| 全模型迁移参考权重 | 参考 Unit 的动画已在游戏里跑通 | 连续身体局部改善，手臂、鞋和附件大量回归 | New_SR24 V12–V15 |
| 所有组件都按最近表面逐点混合 | 实现简单，表面距离小 | 短裤 / 袖饰跨到别的参考表面，赢家骨跳变 | New_SR24 V7 |
| 所有手指并到 hand | 手指不再爆炸 | 手指完全不动 | New_SR24 V4e |
| 手指权重对了就不测枢轴 | 30 根骨都有非零权重 | 枢轴离过渡环太远，手指变长条 | New_SR24 V7 |
| 只用固定的四个姿势 | 已覆盖举臂、蹲伏、移动 | 没驱动目标骨对的相对运动，漏掉整圈壳体分层 | New_SR24 V17 |
| 看到腹部黑带就补面 / 改贴图 | 看上去像空洞 | 可能是深色内衬，或跨槽权重语义不一致 | New_SR24 V17–V19 |
| 局部抬头 / 抬颈来解决头盔间隙 | 接口高度数字变正常了 | 角色出现超长脖子 | New_SR24 V8 |
| 只改一个 LOD / 一个体型 | 近景立刻改善 | 远景或切换 Slim / Stocky 时回归 | New_SR24 |
| 凭目录昵称 / 记忆选肩部参考 | 名字看着熟悉 | 在错误的肩形上一直迭代，所有派生阈值失效 | RE2310 用错参考的阶段 |
| 局部抬肩峰或外扩肩帽 | 静态图上能看到「肩峰」 | 圆肩、健硕肩、断面，破坏源角色体型 | RE2310 |
| 把上臂根吸附到原生肩关节，`Shoulder` 给同侧 shoulder | 端点闭合为 0，袖子正好套在原生骨上 | 肩顶平台拉长、chest 长渐变钉在半空，站姿宽 5–6 cm 的冰箱肩 | Karin_Original v5、Nyako RE2310 v5（§5.8） |
| 拿参考制作 Blend 里的 `Body_base` 当原始源，证明「肩没改过」 | 它和成品只差一个整体相似变换 | 它本身就是已摆好姿势的中间体；据此定下的「肩部不许改形」是错的 | 旧 Nyako 制作合同（§5.4、§5.8） |
| 在源空间用游戏空间的包络 | 阈值数值本身来自 Ref | 腋下边界被推向近端上臂 / 肘部，绳子跨到大臂 | RE2310 |
| 直接用 `R_target * transpose(R_source)` 对齐骨矩阵 | 数学上像 rest 的差值 | 源 `+Y` 映到目标 `+Y` 而不是链轴 `+X`，左右臂一前一后反折 | RE2310 RefBind v2 |
| 直接继承目标 elbow 的完整 roll | 目标 TransformInfo 最权威 | 左右 roll 不镜像，宽袖反向扭转 | RE2310 |
| 端点闭合接近 0 就宣布肩部通过 | 被测的父子端点确实闭合 | 没覆盖源骨语义数、缝的驱动和完整 Unit bind，游戏里仍会断 | Umbrella v1 |
| 同一个 RawMesh 分别编进不同的目标原生 Unit | 几何、顶点数、包围盒都相同 | TransformInfo / BoneInfo 不同，肩、胯、全身和头盔错位 | Umbrella v1 |
| Hand 用独立的固定 frame | 掌骨本身能对齐 | LowerArm / Hand 混合区剪切，腕缝和掌心朝向错 | RE2310 |
| 只验枢轴的径向 RMS | 手 / 指半径与 Ref 接近 | 绕枢轴转错 90° 仍能通过，漏掉有符号方向错误 | RE2310 RefBind v2 |

## 11. 推荐流程

### A. 冻结证据

1. 锁定用户指定参考的精确目录、制作 Blend、编译后的三件套、原始角色身份和文件哈希；旧参考的所有派生物隔离。
2. 证明参考的制作文件和已在游戏里跑通的成品，在顶点 / 三角形、骨调色板和 Unit 字段上一一对应。
3. 枚举所有目标 Unit、LOD、Slim / Stocky、section、MeshInfo transform 和 BoneInfo。走完整载体克隆路线时，
   同时冻结每个角色的载体和克隆目标集合。
4. 建立全局语义名到每个对象局部 `0_N` 的显式映射。

### B. 建立制作基线

1. 冻结保存中的全部非零 shape key 值，预先算出 current mix，再只对 shape key 做 `apply_mix` 烘焙。证明拓扑 / UV /
   权重 / 面归属不变，烘焙后不留 key。
2. 先应用唯一一个已证明的全局坐标变换，再按源 rest 到目标 bind 的语义轴逐 influence 烘焙；object matrix 归一为 identity。
3. 保留拓扑 / UV / 材质的来源；建立连通片清单。
4. 验证没有未加权点、不超 influence 上限、已归一、没有错侧权重。
5. 冻结几何、权重和场景元数据的 float32 摘要。

### C. 设计最小改动

1. 从最近一个已接受的基线分叉，不在被否决的候选上叠加未知变化。
2. 声明允许改变的对象、LOD、组件、顶点、骨和权重池。
3. 声明其余所有必须逐位不变的字段。
4. 连续表面用拓扑 / 重心迁移加窄域 harmonic 过渡；附件整片按语义保护。
5. 改 rest 时列出所有受影响的 TransformInfo、local transform、后代和每个 LOD 的 inverse bind 行。

### D. 制作阶段与外部姿态闸门

1. 核对几何、拓扑、UV、材质、对象属性是否按冻结合同保持；没有未授权的逐骨 / 区域缩放、头颈偏移或二次 Toe 旋转。
2. 实际改动集合恰好等于声明范围，范围外的原始权重行逐位不变。
3. 跑中立、举臂、蹲伏、非对称行走。
4. 针对问题再跑差分姿态、缝、有符号链轴、左右完整三维镜像、世界前后方向和骨段闭合。
5. 驱动用的 rig 取自已在游戏里跑通的参考 Unit，候选自己的 rig 不能当唯一证据。
6. 出正面、侧面、四分之三和问题区域近景，人工检查。

### E. 编译后二进制闸门

1. 整 Unit 编译所有可见 Unit。走载体克隆路线时，每个逻辑角色只编译一次，再克隆完整的序列化 Unit。
2. 独立回读最终 Unit，不拿同一个 builder 的内存对象当证据。
3. 逐 Unit / LOD 核对 TransformInfo、局部层级、MeshInfo、BoneInfo、inverse bind、骨调色板和权重。同一角色的克隆
   数据只能有 1 个唯一哈希。载体克隆路线要记录每个角色的编译次数、载体 ID 与哈希、克隆目标、数据一致性、
   TransformInfo 和核心骨 bind 的前后签名。
4. 在反序列化得到的数据上重跑中立、外部姿态、缝、手指和组件专项。
5. 非目标 Unit 和隐藏用的占位数据与冻结基线逐字节一致。
6. 隔离、串行地编译两次，比较三件套。AQ 的归档操作不要并行争用共享临时文件。

### F. 实机

1. 编译并离线验证完，仍然只是 `offline-accepted`。报告里分清制作阶段、编译 / 离线和实机三种状态，
   没进游戏验证不写实机通过。
2. 经明确授权后测：军械库和任务内、Slim / Stocky、远近 LOD、原版和自定义头盔、待机 / 奔跑 / 蹲伏 / 举臂 / 瞄准 /
   手指动作。
3. 用户截图可以推翻所有离线闸门。被推翻的候选标 `runtime-rejected` 并隔离，报告保留，供根因比较。
4. 用户手动验收只提升明确对应的那个候选、那个范围。没看到的部署过程、没提供的姿态矩阵、没执行的自动化测试，
   仍列为限制。

## 12. 案例数值（只作起点）

下面全部是 `case-derived`。新项目按单位尺度、拓扑密度、参考 Unit 对照和目标动画重新校准：

| 指标 | 案例值 / 结果 | 说明 |
| --- | --- | --- |
| 每点最大 influence 数 | 4 | O44 / New_SR24 的参考 Unit 合同 |
| 通用权重和误差 | `1e-4` | 标准姿态验证器；局部修改常收紧到 `1e-6` |
| 中立 bind 误差 | 约 `2e-6 m` 级的硬闸门 | 只证明内部自洽 |
| 标准边长比 P01 / P99 | `>=0.35 / <=3.0` | 宽松闸门，只做全身冒烟检查 |
| V21 手指边长比 | 绝对值 `0.25..2.25`，P99 `<=1.5`，mean `0.95..1.05` | 专项组合握拳 |
| V21 R2 手指 P99 | `1.438009 / 1.277000` | 离线跨姿势 |
| RE2310 肩部轴 | 最大 `25 deg`；目标局部 X `[0.10,0.25] m` | RefBindAxis v5，只适用于该角色；只管方向，不判断肩宽 |
| Karin 非 IAS 肩型 | 锁骨向下 27°、上臂向下 30°、上臂沿轴缩放 `[0.95,1.08]`、上臂根 \|x\| `0.117 m` | §5.8；Karin 各服装共用，其他角色重量 |
| Nyako PB 试点 | 落肩起点 148 / 149 mm；45° 半宽 0.2418 / 0.2419 m；权重占比 0.326 / 0.317（未过，绳饰所致） | `offline-accepted`；agent 实机目测一次 |
| RE2310 手臂镜像 | shoulder / elbow / hand `<=0.015 m` | 完整三维镜像，不是单轴绝对值 |
| RE2310 肩部前后 | 左右同号，差 `<=0.015 m` | 防止一臂前折、一臂后折 |
| RE2310 手臂闭合 | `<=0.002 m` | shoulder / elbow 的父子端点；§5.8 的非 IAS 肩型不闭合肩、肘，只查手腕 |
| RE2310 Torso / Arm 边界 | 每侧 18 点、单闭环、共享权重误差 `0.0` | Ref 游戏空间包络的案例结果 |
| RE2310 实测手臂镜像 | shoulder `5.8854e-5 m`；elbow `0.0015135 m`；hand `7.7340e-5 m` | v5 制作阶段审计，`offline-accepted` |
| Umbrella v2 肩部闭合 | 左 `2.98e-8 m`；右 `8.94e-8 m` | UpperArm 为锚、DS42 roll 加最小摆动；`offline-accepted` |
| Umbrella v2 中立肩缝 | 左 209 对、右 212 对；位置 / 权重误差 `0` | 开放的多组件边界；序列化后的差分姿态和实机都还没验 |

阈值的定法是「比已在游戏里跑通的参考 Unit 和已认可的基线更好，并能拒绝已知的失败样本」，不是让所有值都接近 1。
衣料、关节和夸张动画允许真实形变；真正危险的是非有限值、塌缩边、局部尖刺、跨组件撕裂和错误的骨语义。
