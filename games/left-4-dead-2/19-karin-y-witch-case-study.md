# 案例：Karin Y 替换 Witch 与 Bride（2026-08）

项目目录 `L4d2/Y_Replace_Witch`。源模型
`L4d2/Shared/Models/Optimized/Karin_Y_BlenderSafe/Karin_Y_GeneralWorkflow.blend`：37 个网格、198,156 顶点、
373,954 个三角、316 骨（270 根变形骨）、376 个 shape key 块、8 个材质族。同目录的 VRM 只作动态意图和许可
参考，不作为 Source 骨架、眼骨映射的依据。目标是两套独立的运行时文件：
`models/infected/witch.{mdl,vvd,dx90.vtx,phy}` 和 `models/infected/witch_bride.{mdl,vvd,dx90.vtx,phy}`。
参考 VPK 只提供 ABI、材质和编译结果作证据；它没有 QC/SMD/PHY 源文件，不能当成可复现的工程，也不能当成
最终可见资产的来源。原记录没有写游戏 build 号。文中数值都是本案个案值（`case-derived`），新角色要从自己的
源模型、原生目标、成熟参考、已知坏候选和运行时的视觉尺度重新计算所有闸门。

许可：源 VRM 元数据为 `OnlyAuthor`、`Redistribution_Prohibited`，禁止暴力和商业用途。成品只能本地自用；
公开上传、Workshop 发布或再分发前要取得作者的单独授权。用户验收不改变这一点。

## 1. 版本轨迹

| 版本 | 改动 | 结果 |
| --- | --- | --- |
| v0.1 | 首个候选 | 离线拒绝（`REJECTED_POSE_REGRESSION`）：Bride 根位移异常，手臂姿态不可信；证据是 HLMV 和离线失败截图 |
| v0.2 | Bride 根位移处理后的候选；手臂仍是旧的复合 bind 和袖子挂法（§2.1、§2.2） | `runtime-rejected`（`REJECTED_GAMEPLAY_ARM_RIG`）：Bride 已接地，但用户游戏截图里双臂像折成四段。全局三角边统计和 HLMV 固定抽帧都通过了 |
| v0.3（`Karin_Y_Witch_Local_v0_3`） | 自定义 bind 基；外袖改挂右前臂；两个目标共用完整的基准 reference；加关节运动学闸门 | `offline-accepted`（`ACCEPTED_OFFLINE`）；经用户实机验收（2026-08-18）：普通 Witch 和 Bride 的四段折断手臂、Bride 悬空都已修复，两个目标仍分别覆盖原生 Witch 路径并各带自己的编译配套文件和物理。`runtime-confirmed` |

打包时的 `runtime_game_test` 字段和旧清单保留打包当时的状态，实机结论以本表为准。

## 2. 转折点

### 2.1 四段手臂：复合 bind 基不相容

旧实现保留了原生 Witch 的全局旋转，却把 Karin T-pose 的关节位置塞进同一副骨架。骨名、序号、父骨和左右
都可能是对的，但 parent-local 平移的方向已经不沿目标骨轴：旧候选 Forearm/Hand 的平移约 `94%` 落在横向
分量上，idle 中肩到腕接近一条直线，原生的屈肘运动被投影成多段折线。

修法不是交换左右，也不是只把每根骨的 head 搬到源位置，而是选一套有证据的自定义 bind 基：保留目标 ABI 的
骨名、序号和父骨，用同一份自定义 reference 提供核心骨的全局旋转，用 Karin 的关节位置作支点，再重新算
local 变换。最终要验证：

- 骨轴指向子关节，尤其是 Clavicle → UpperArm → Forearm → Hand；
- bind 骨段的横向平移和轴偏离在项目容差内；
- 全长动画里的屈肘变化量与原生动作一致；
- 肩到手的伸展比例与上臂 + 前臂长度相符；
- 上臂和前臂长度在 91 帧里没有额外漂移。

本项目锁定的自定义 reference 是示例 mod 里已经编译成功的 `witch/shenti.smd`。它只对本项目有效，新项目要
选择并锁定自己的 reference。

同类的复合 bind 问题后来在 Hunter 替换里也出现了，但那次的错误修法又加了整网格 LBS 预变换，造成歪头和
下巴前伸，见 [Karin Nyako 替换 Hunter](20-karin-nyako-hunter-case-study.md)。两案能互相印证的是审计方法，
Witch 和 Hunter 之间的旋转、支点和阈值不能互用。通用方法见
[Source-fit bind、动画接入与程序骨回归](18-source-fit-bind-procedural-regression.md)。

### 2.2 外袖被当成了上臂

旧候选把 35 个 `TY_Arm*` / `TY_ArmStrap*` 源组强制挂到右 UpperArm。源模型的语义和 VRM spring 链都表明它们
属于右前臂的外袖链。皮肤和手套已经随 Forearm 弯曲，外袖还沿 UpperArm 下垂，画面上就多出一个假肘、假前臂。

修法：这些组按真实的源祖先骨回落到右 Forearm；减面时保护 Body 的臂环、`Ty_Outer` 的肘带和肩部的局部过渡。
不要把整片袖子硬塞给 UpperArm，也不要用全局平滑去抹局部问题；先按对象、空间区域和源权重的语义建立闸门。

### 2.3 Bride 悬空：基准只用了一半

Bride 的旋转导出基准只被部分采用：脚本取了 Bride 的根位置，却保留了另一套目标旋转。这样生成的
`proportions` autoplay predelta 同时带横移和抬高，编译后 Bride 的根位移比普通 Witch 多约 `+35.09`
Source units 横移和 `+36.71` Source units 抬高。HLMV 同一相机、同一序列里只剩脚在画面上方，所以不是取景问题。

修法：普通 Witch 和 Bride 的可见几何共用同一份完整的基准 reference（位置、旋转、投影后的
Pelvis / 核心 / 整体 / 根位移逐项比较），同时保留 Bride 自己的源局部物理和模型路径。不要用 `$illumposition`
或移动 PHY 去修视觉原点，autoplay 根位移不归它们管。

### 2.4 v0.2 为什么离线全过：要有关节运动学和局部表面两道闸门

v0.2 的全局三角边统计和 HLMV 固定抽帧都通过了，游戏里仍然失败。用户的实机截图优先于结构报告的
accepted；发布闸门因此加了关节运动学和按对象/局部区域的检查。

v0.3 用 schema v2 的姿态审计，覆盖 `Idle_Standing_Crying` 的 91 个连续帧，分两道：

1. **运动学闸门**：左右屈肘变化量、肩到手的伸展比例、上臂/前臂段长漂移、bind 重建和数值有限性；
2. **表面闸门**：全角色手臂、`Body_base`、`Ty_Outer` 肩/肘等对象和局部区域的边长拉伸分位数、绝对边长和
   样本覆盖。

全局边长 p99 代替不了关节运动学，局部的坏三角也可能被整模统计淹没。v0.3 的实测结果（只作本案校准）：
44/44 项通过，手臂合并 `p99/p99.9/max = 1.464187/1.772516/2.341558`，左右屈肘变化量最大误差分别约
`0.013069°` 和 `0.000944°`。这些数不能当别的模型的阈值，要用原生对照组、已知坏候选和可见尺度重新校准。

v0.2 这个反例目前只有用户的游戏截图和项目 SOP 里的历史，没有单独锁定的 schema v2 机读负面报告。它是有效的
运行时反例，但不能说「现有审计器能可复跑地拒绝 v0.2」。以后补负面对照时，要一起归档输入哈希、审计 schema
和预期失败的检查项 ID。

## 3. 源模型审计的两条提醒

### 3.1 先烘焙当前生效的 shape key

源 Blend 没有可直接复用的 Source action、constraint 或 driver；直接清掉 shape key 会丢掉当前默认体型。
审计发现多个服装和身体 key 的默认值是 `0.75`，头发的 `Ahoge_big` 和 `Hair_tail_volume_up` 是 `1.0`。
正确顺序：在派生副本里把当前的非零值烘焙进 Basis，按需传播到保留的相对 key，然后才删掉没用的 key。

不要把全部隐藏的或 `_OFF` 的 key 导成 VTA：这个源模型里有很多极端位移，可能爆模。只导出游戏明确需要的
flex，并重新审计 frame 0、最终拓扑和法线。方法见 [形态键、flex 与几何](04-shape-keys-flexes-and-geometry.md)。

### 3.2 VRM 动态骨不是 Source `$jigglebone` 参数表

VRM 的 spring group 和 collider 只能说明链的顺序、第一段动态骨、相对的刚度/阻尼和碰撞意图。Source 没有同构
的碰撞体求解器，转换时要用保守的角度、长度、刚度上限，并把锚点和第一段动态骨各设一道闸门。VRM 里损坏的
humanoid 眼骨映射也不能直接信，眼骨要从最终 Blend 和目标 ABI 单独确认。

## 4. 两个目标分开编译和审计

普通 Witch 和 Bride 共用动画接口，但原生骨数、抖动骨数、附加标记和物理来源都不同。两个目标要分别生成 QC、
分别编译、分别审计，只复制普通模型再改文件名不安全。要保留的流程：

- 两个 `$modelname` 各自独立编译，不共用陈旧的 MDL/VVD/VTX/PHY；
- 每个目标的 MDL/VVD/VTX/PHY checksum、骨、序列、挂点、命中盒、IK、include 和物理分别审计；
- `anim_witch.mdl` / `.ani` 只进编译沙盒，不进发布包（同 [Cloth04 案例](15-karin-cloth04-zoey-case-study.md) §3.5）；
- 预览 QC 和正式 QC 之间只允许有一处明确的、唯一的 modelname 差异；
- VTX 逐 bodypart/model/mesh/strip-group 做 original-index 映射审计，StudioMDL 返回 0 代替不了它（来由见
  [Riptide 案例](16-riptide-louis-case-study.md) §2.1）；
- PHY 让 StudioMDL 按最终同名骨转换，不要先手工预变换再让编译器转一次（见
  [Karin PT 案例](11-karin-case-study.md) §2.4）；每个目标都从同一轮编译带自己的 PHY。

参考包没有 PHY，不代表新模型可以不要 PHY；没有独立的物理证据时，要明确记下「依赖原生行为」这个决定，
不能默认安全。

### 4.1 HLMV 的固定检查和路径陷阱

HLMV 预览要用唯一别名和**绝对的** preview MDL 路径。相对的模型参数按 HLMV 启动时的工作目录解析，即使
`-game` 指向编译沙盒，也可能打开空白或原版模型。

本项目对两个目标都固定检查 `Idle_Standing_Crying` 的帧 `0, 22, 45, 68, 90`，每帧开 Ground；frame 45
另开 Ground + Origin Axis + Bones。多窗口环境下要锁定准确的 HWND，并回读 sequence/frame 控件，免得把另一个
模型窗口的状态当成当前候选。HLMV 的窗口标题、相对路径和单帧截图都证明不了包内文件的来源，也证明不了完整的
动作合同。HLMV 通过只是离线视觉闸门通过，用户的游戏截图可以推翻 HLMV 和旧的数值闸门。

### 4.2 发布

散装目录和 VPK 逐文件的字节数、CRC、SHA 相等；预览模型、参考源文件、QC/SMD 和 `anim_witch` 都不在包里。
每轮候选都保存：源模型锁定、模型构建与骨骼映射、姿态审计、编译二进制审计、HLMV 截图清单、打包校验、
失败候选，以及之后追加的用户验收。参考 VPK 能加载，既不代表它提供可复现的 QC/SMD/PHY，也不代表它的许可
允许再分发。

## 5. v0.3 个案数值

| 项目 | v0.3 实测 |
| --- | --- |
| 核心 bind | 53 根 ABI 核心骨；Karin 支点 + 锁定的自定义 bind 旋转 |
| 成品 | 两个目标都是 126 骨、85 个序列、LOD0 44,543 顶点、18 个 PHY solid，各自的配套文件 checksum 闭合 |
| 导出三角 | 47,276（源模型 373,954） |
| 姿态审计 | `Idle_Standing_Crying` 91 个连续帧，schema v2，44/44 |
| HLMV | 每个目标固定 5 帧，另加一帧 Ground + Origin Axis + Bones |

## 6. 未解决 / 未检查

- v0.3 是整体验收：各地图、武器、攻击、燃烧、ragdoll、抖动骨和 FOV 组合都没有逐项测。
- v0.2 的负面对照没有机读报告，现有审计器能否可复跑地拒绝它没有验证（§2.4）。
- 源许可禁止再分发，成品不能公开发布。
- 游戏 build 号没有记录。
