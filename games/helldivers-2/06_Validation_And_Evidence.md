# 验证闸门与证据

离线自洽、编译成功、ArchiveQT 往返、确定性打包、游戏里正确，是五个不同的命题，要分别证明。

## 1. 证据层级与项目阶段

从弱到强：

1. 工具正常退出。
2. 制作文件的结构 / 静态检查通过。
3. Blender 内的姿态与差分检查通过。
4. 编译后 Unit 的语义 / 来源检查通过。
5. 最终 archive 的引用闭包和往返通过。
6. 两次独立构建逐字节一致。
7. 绑定实际部署哈希的运行时矩阵通过。

后一级不自动包含前一级，运行时可以推翻所有离线推断。New_SR24 多次在 52/52、176/176 离线通过之后被截图否决，这是
闸门设计必须面对的常态，不是例外。

1–6 都只是 `offline-accepted`。项目 SOP 的阶段按下表对应证据级：

| 阶段 | 含义 | 证据级 |
| --- | --- | --- |
| 盘点完成 | 输入、工具、授权已记录，还没改任何东西 | — |
| 制作通过 | 制作文件的静态与姿态闸门通过 | `offline-accepted` |
| 编译离线通过 | 编译后回读和集成闸门通过 | `offline-accepted` |
| 打包离线通过 | 确定性 ZIP 和复现通过 | `offline-accepted` |
| 已部署未启动 | 三件套已写入 `data`，没启动游戏 | `offline-accepted` |
| 实机通过 | 绑定部署哈希的矩阵达到项目标准 | `runtime-confirmed` |
| 实机否决 | 截图或实测发现问题 | `runtime-rejected` |
| 被取代 / 隔离不用 | 生命周期状态 | 保留原证据级 |

## 2. 报告最低字段

```json
{
  "$schema": "project-stage/v1",
  "accepted": false,
  "status": "diagnostic|accepted|rejected|superseded",
  "created_at": "ISO-8601",
  "tool_versions": {},
  "inputs": [],
  "outputs": [],
  "scope": {
    "allowed_changes": [],
    "frozen_domains": []
  },
  "checks": {},
  "metrics": {},
  "known_limits": [],
  "evidence": []
}
```

`accepted` 由所有硬门计算得出，不能手工改成 true。修了审计器之后输出 `r2` 新报告，保留 `r1`。

## 3. 输入来源

所有重要输入记录：

- 解析后的绝对路径、文件大小和 SHA-256；目录型输入记录 manifest / 文件列表摘要。
- 参考：精确目录、制作 Blend、编译三件套、原角色身份及各自的哈希。目录昵称和任务记忆不算来源。
- 工具 / 脚本的版本和 SHA-256。
- 前后哈希，证明只读输入没变。

上游报告不光要 `accepted: true`，还要绑定当前输入的哈希。路径相同但内容变了，就不能继续。

## 4. 制作文件静态闸门

**场景**

- 目标对象存在且名字唯一；没有意外隐藏或禁用的对象。
- object transform 符合合同；没有未声明的 modifier、constraint 或形态键状态。
- 保存中的非零形态键是权威外观时，报告完整的 `对象 -> key -> value`、烘焙顺序、current mix 的坐标误差，以及拓扑、
  UV、权重、材质索引、面归属不变的证明。
- 贴图来源存在且哈希匹配。

**几何**

- 顶点、三角形、indices 和拓扑摘要。
- 非有限的坐标 / UV / 权重为 0；退化面已处理或有显式例外。
- bounds、中心、轴向和尺度合理。
- 在声明的变换之后，与源几何的边长 / 局部体积保持一致。
- 修改域以外的顶点逐 float、逐位一致。

**权重**

- 没有未加权点；权重和误差在容差内；influence 数不超过目标上限；局部骨调色板全部能解析。
- 错侧骨、远距离手指骨和孤立的微小权重都审计过。
- Slim / Stocky 和 LOD 副本的预期一致性有证明。

**UV / 材质**

- 每个 loop 的 UV 数量和有限性；UV0 / UV1 / UV2 分别验证语义。
- 从当前 parent shader 记录 BaseData、动态 tiler、DecalSheet 各自读哪个 Unit UV 分量；验证被绑定贴图的采样坐标
  真的可达，不只检查资源引用。
- 材质槽 / section 数不超过目标。
- 透明面和不透明面的划分来自实际的 alpha 数据。

## 5. 姿态变形闸门

### 5.1 姿态集

起点：neutral；arm-up / 肩外展；左右 hand-to-head；crouch；不对称行走（asymmetric locomotion）；可组合装备的接口
姿态；单手 / 双手 finger curl。

差分姿态：一批顶点的权重从骨 A 改到骨 B 时，neutral 可能完全一致，只有 A、B 相对运动时才暴露断层。所以每次迁移
都要加一个让 `A^-1 * B` 差异最大的姿态，并对目标连通片单独检查。

### 5.2 指标

- 边长比 `posed_length / neutral_length`：p01 / p99 看整体分布，避免少数数值掩盖系统性拉伸；absolute min / max
  抓单条极端边。
- 接缝点对距离：肩、颈、腰、髋等跨对象接口。
- bounds 对角线比、对象对角线比、中心漂移。
- 左右跨侧比例和错侧赢家骨；连通片级的赢家骨 / 骨质量分布。
- 候选相对冻结基线的 posed 顶点差。
- 源骨段经重定向后与目标链的有符号轴余弦，不能取绝对值。
- 父段的端点闭合；末端继承接口的线性部分 / pivot 连续。
- shoulder / elbow / hand 和远端腿的完整三维镜像、目标局部横向分量的符号、世界前后方向。

New_SR24 的通用姿态脚本用过这些起点：权重和误差 `1e-4`、最多 4 个 influence、边长比 p01 / p99 `0.35..3.0`、
absolute `0.05..12.0`，标准全身姿态 `176/176`。先用源模型和供体建立分布、校准之后再锁定为本项目的门槛，不能当成
所有模型的标准。

### 5.3 渲染

至少渲染正面、侧面或四分之三侧，尺寸和相机固定。渲染只用于快速比对，不替代数值闸门，也不替代游戏。

## 6. 局部专项闸门

方法细节见 [骨架与权重](03_Rigging_Weights_Deformation.md)，案例阈值见
[Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md)、[RE2310](case-studies/Karin_Nyako_RE2310.md)、[DR03](case-studies/Karin_DR03_CM10_EX00.md)、
[Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)、[SSF](case-studies/Karin_SSF_FS37_SC15.md)。

### 6.1 肩部

- **参考锁定**：精确的参考 Blend / 三件套 / 源身份与输入哈希匹配；旧参考派生的报告不得进入当前来源链。
- **轮廓**：与源的 current mix / 同角色参考比较肩帽、肩胛、腋下和近端上臂；`local_shape_edits` 为空或有逐点授权。
  不能以「肩峰更明显」为理由接受圆肩、健硕肩。参考的制作 Blend 可能已经是摆好姿势的中间体，先确认它是不是真正的
  T-pose 源再拿来对照。
- **非 IAS 肩宽**：按 [骨架与权重](03_Rigging_Weights_Deformation.md) §5.8 的表逐项测，左右分开：上臂根离中线、落肩起点、
  肩关节附近 `l_shoulder` 权重占比、clavicle / twist 为 0、手臂单元无 chest、手臂再下垂 45° 时的肩关节高度和三角肌
  半宽、0° / 45° / 75° 接缝撕裂、严格穿插、手腕枢轴误差。上臂根被吸附到原生肩关节（|x| 约 0.21 m）直接判失败。
- **语义骨基数**：声明源 Shoulder / UpperArm 与最终来源链的 clavicle / shoulder 怎么对应；映射要由参考和全部载体 /
  目标 LOD 的骨调色板证明。非 IAS 构建默认 `Shoulder` → `chest`、`UpperArm` → 同侧 shoulder。
- **改权前的自然投影**：接缝两侧先各自按最终来源链独立投影，在任何事后改权之前记录完整权重行误差。大误差是骨
  调色板 / 载体 / 投影的报警，覆写后的 0 盖不住它。自然权重已一致时，不允许整片肩部覆写，也不允许人工固定过渡圈。
- **分件**：先转到阈值所属的空间再分面，每个源面恰好归属一次；从 neutral 的面归属冻结权威接缝点 / 边集合。参考证明
  是单闭环时才强制闭环；开放 / 多组件的衣物允许开链，但两侧要覆盖声明的集合，坐标和完整语义权重行一致。
- **附件走向**：上背从颈部绕到腋下的绳路没有跨过大臂；Torso 的附件没被手臂规则吞进去。
- **肩部 frame**：非 IAS 构建在角色自己的骨架上摆锁骨和上臂，上臂沿轴缩放在声明的上下限内（Karin [0.95, 1.08]），
  上臂根和肘不闭合到原生关节，前臂闭合到原生手腕。旧的多对一 frame（闭合 target shoulder -> elbow）已被取代。
- **有符号 bind 轴**：源纵轴映到目标父子链的正方向；检查目标局部的轴向 / 横向分量，不能只看 radial RMS。端点闭合
  单独通过不算肩部验收。
- **双侧运动**：shoulder / elbow / hand 做完整三维镜像，左右的世界前后方向同号。右臂前折、左臂后折是轴向合同失败，
  不是普通的权重不平滑。
- **肘 / 腕**：shortest-arc 段闭合、左右 roll 行为、LowerArm / Hand 线性部分与腕 pivot 连续。
- **姿态矩阵**：neutral、idle、salute、arm-up、左右 hand-to-head、不对称行走；正面、背面和两侧近景。
- **序列化后重跑**：用最终 Unit 的 TransformInfo / BoneInfo / 权重重跑，不能用源 armature 或 builder 内存里的矩阵
  代替。
- **动态接缝**：固定 neutral 的对应集合后施加 shoulder / elbow 差分姿态，不在 posed 状态重新做最近点配对。运动骨
  集合要显式排除待证伪的替代骨，并报告实际的运动权重覆盖率；同时测接缝间隙和肢体内部的邻接边长比。开放边界一样要过
  这道闸门。

### 6.2 腰腹

- 分别驱动 chest、spine1、spine2、hips 的相对运动。
- 环状外壳、内衬、腰带、短裤、身体皮肤按连通片检查。
- 前后都要看：背部断层可能被尾巴或长发挡住。
- 「面在」不等于动画下连续。
- 声明相邻的归属图。设计为 `torso -> hip -> leg` 时，torso / hip、hip / 左腿、hip / 右腿三条接缝分别冻结；任何
  torso 直接连 leg 的旁路都是硬失败。
- 每条接口的共享语义来自双方最终来源链的骨调色板，位置和完整权重行相同；具体用 spine、hips 还是 thigh 由当前载体
  推导。

### 6.3 手指

- 左右各 15 根语义骨（项目 / 骨架可能不同，以实际枚举为准）。
- 每根骨在准备好的姿态 / 外部姿态中都有非零运动。
- 过渡环的权重局部，pivot 距离合理。
- 单手 curl、双手 curl、抬臂加 curl 的交叉姿态。
- p99 和 absolute 边长比；检查附件有没有误带手指权重。

### 6.4 头盔接口

- 编译后 Torso 顶点的最高点、颈部桥接、头部锚点。
- 原版头盔和其他自定义头部。
- 不能靠拉长可见的脖子来弥补身体 / 头部接口整体偏低。
- 一个头部包覆盖多个目标时，比较完整 Helmet Unit 的 MeshInfo / TransformInfo / BoneInfo / inverse bind；刚性的
  `head=1.0` 本身排除不了巨大悬空或缩放错误。

### 6.5 腿脚与保存形态

- `thigh -> knee -> foot -> ball` 每段的有符号链轴、端点闭合、左右骨调色板和完整三维镜像。
- Foot / Ball 的线性部分和共享 pivot 连续；只有 neutral 和 bounds 正常，排除不了走路时双脚交叉。
- 报告保存的形态键 mix 已在法线、分件和重定向之前烘焙；鞋面近景确认脚趾不越过鞋底 / 鞋帮的轮廓。

## 7. 编译后 Unit 闸门

重新解析最终的序列化数据，检查：

- Unit 集合、类型、版本和 FileID；LOD / RawMesh 数量、stride、vertices / indices。
- TransformInfo、BoneInfo、MeshInfo transform、inverse bind 的来源；局部骨调色板和权重行。
- 材质 section、draw 起点 / 数量；GPU / stream 的 offset、size 和边界。
- 修改目标与冻结目标的精确差分。
- 可见角色与隐藏目标的集合互斥；每个源面 / 头部对象恰好由实际使用它的槽位拥有一次。
- 每个正渲染 LOD 的可见 / 微型几何 bounds；culling LOD 单独冻结。
- 隐藏用的正 draw 不拿透明 / 玻璃材质当隐藏的证据；用微型占位时，位置流要和原生可见几何不同，并低于项目校准的门限。
- Helmet 角色非空，骨调色板与目标槽兼容；Torso 不重复持有完整的头部。
- 可见角色每个正 LOD 都非空并使用正式材质；远 LOD 不回退到隐藏用玻璃或原生叠加几何。
- 载体克隆路线：每个逻辑角色的编译次数为 1；记录载体 ID / 输入三件套哈希和克隆目标集合，证明同角色目标的完整
  数据逐字节相同；编译前后锁定载体的 `TransformInfo` 和核心 bone-bind（NumBones、RealIndices、inverse bind），AQ
  因材质 section 产生的 remap 只能落在允许列表里。

不要拿加载器规范化过的 ShortID 和源字段的原始字节比较，先弄清 AQ 会规范化哪些字段。序列化假设错了就改审计器，
不要改正确的候选去迎合错误的闸门。

## 8. 材质与贴图闸门

- DDS 格式、尺寸、mip、sRGB 标志。
- 按 BaseColor、Normal / NAR、Data / Control、Emission、Material LUT 等语义分别累加 base-level
  `width * height`，并按 [材质与命名空间](04_Materials_Textures_Namespace.md) 的严格总预算比较。
- 解码后的平均 / 分位 luma 和关键 ROI。
- alpha 的 min / max / 直方图与裁切阈值。逻辑不透明的 BC7 解码后 alpha min / max 要满足项目的不透明硬门，不能只查
  源 PNG。
- normal / NAR 的中性值和通道语义。
- emission 颜色、强度和遮罩的乘积。
- 子材质 / parent / 材质 / 贴图的引用闭包；完整 64 位和 high32 / ShortID 冲突；模型实际引用次数和未引用资源。
- Armor LUT 路线分别记录 parent / 子材质 ABI、IdMasksArray + 静态 LUT、Unit UV 分量和运行时 `Piece.MaterialLut`
  覆盖图。运行时 LUT 的同 ID 覆盖要绑定当前的 armor-set 快照、全局引用计数、原生目标 DDS 和完整的反提取哈希。
- Advanced -> Armor LUT 之后加一道 clean color 闸门：作者 atlas 的空间图案必须出现。如果只有统一的灰 / 银 / 金属
  响应，即使 LUT 可达、SDK 往返通过，也要拒绝，先查 DecalSheet 的 UV ABI。

DDS 元数据正确不代表像素正确，必须解码回 PNG / 数组比较。

## 9. 归档与最终集成闸门

最终报告至少验证：

- 精确的资源计数和类型集合；每个资源的数据对应指定上游。
- 没有重复 ID、没有区间重叠，offset / size 有效。
- 所有模型材质引用闭合；私有命名空间与供体 / 当前已安装的资源隔离。
- 特殊 draw 合同逐 LOD 正确。
- AQ 能解析；整档往返达到声明的身份标准。
- 输入和上游报告没变。

工具环境混用时，分清「插件 UI 注册的 ABI」和「资源序列化的 ABI」。Blender 当前注册的 AQ PropertyGroup 比冻结的
HD2SDK 旧时，`entry.Save()` 可能因为缺场景属性而失败。这时不要伪造 UI 属性，也不要把环境错误算成候选失败：用冻结
SDK 的底层 `StingrayMaterial.Serialize` 对 main 数据直接往返，Texture 仍做 `Load/Save`，Unit 只 `Load`，最后仍要求
整个 StreamToc 三件套逐字节回写一致。报告写明用的是哪种验证模式。

## 10. 可复现性闸门

- 两个独立的最终三件套（构建能重跑时）逐字节一致；两个独立的 ZIP 逐字节一致。
- 打包报告的源 / 成员合同完全一致。
- 成员顺序、时间戳、mode、stored 压缩都固定。
- 两次构建都没写游戏 data，也没启动游戏。

## 11. 运行时证据

### 11.1 矩阵

| 维度 | 检查 |
| --- | --- |
| 场景 | 军械库、任务内 |
| 体型 | Slim、Stocky |
| 视角 | 正、背、侧、四分之三、近景 |
| LOD | 近、中、远；切换不跳变 |
| 动画 | 待机、跑动、蹲伏、举臂、瞄准、手指动作 |
| 接口 | 原版头盔、其他自定义头盔 / 可组合装备 |
| 材质状态 | clean，以及项目声明支持的 dirt / blood / gunk / acid |

改动的 Unit 被别的套装共用时，矩阵也要覆盖这些连带的使用方（[资源合同](02_HD2_Resource_Contracts.md) §3）。只有
完整矩阵达到项目标准才记 `runtime-confirmed`。

### 11.2 截图记录

每次反馈保留：时间；原图（不重新编码）和它的 SHA-256；已部署三件套的三个 SHA-256 和 patch 编号；游戏版本、体型、
装备组合、姿势、镜头；观察结论。用户的观察和 agent 的根因假设分开写。

### 11.3 怎么解读

- 静态通过、运行时失败：候选失败，说明缺了闸门，不是截图的「例外」。
- 一张截图里有多个症状时，按最小责任域拆开，不要一次改全身。
- 同一张截图分不清是材质还是几何时，先设计一个能排除其中一种假设的离线检查或下一张截图。

### 11.4 用户手动验收

用户手动验收可以作为 `runtime-confirmed` 证据，但要锁定精确的候选 / 包和验收范围，并分开记下：agent 没观察到的
部署过程、用户没提供的测试矩阵、没执行的自动化测试。验收不会自动传给下一个候选。SSF v4（2026-08-09）就是这样
记录的。

## 12. 失败与隔离

失败的产物：从 `Output/` 移出，放进带原因的 `Work/candidates/..._rejected_do_not_use/`；保留原文件名、哈希、失败
报告和截图关联；在 SOP 和案例的版本表里标明取代关系。

不要删失败记录。New_SR24 的多次回归，正是靠和旧候选逐位比较，才定位到错的三行附件权重。
