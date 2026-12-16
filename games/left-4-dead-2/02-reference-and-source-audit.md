# 参考模型与源文件审计

动手改之前，先弄清每份输入是什么、来自哪里、负责什么。本文讲输入锁、参考 Mod 的真实身份、原生目标接口、动画合同，
以及 Blend / VRM / 贴图的审计。

## 1. 输入锁

对这些文件记录路径、大小、修改时间和 SHA-256：

- 用户提供的 `.blend`、`.vrm`、`.fbx` 和原贴图；
- 所有参考 `.vpk`，以及解包或反编译的结果；
- 原生目标角色的 MDL / VVD / VTX / PHY 和 VMT；
- 工具二进制和插件包。

工具锁不能只覆盖可执行文件。按「必需角色」清单记录 Blender、Blender Source Tools、SourceIO、Crowbar、StudioMDL、VTEX、
VPK，以及参与正式检查的项目脚本和版本。锁文件里「已列出的 14 项全部通过」不等于依赖清单完整：验证器还要检查必需角色有没有
漏项，尤其是从其他项目目录借来的解析库或插件。

之后只在派生副本上工作。每个会改变模型、贴图或编译结果的阶段前验证一次锁，正式发布前再验证一次；发现变化就停下来重新审计
来源。最终清单要链接本轮锁验证的路径和哈希。

**换盘符或换机器时**，「路径不存在」和「哈希变了」分开处理：

- 工作区内的文件优先记录项目相对路径或显式的逻辑根目录；工具必须保存绝对路径时，把「内容身份」和「物理位置」分开记。
- 旧的锁文件和报告是历史快照，不原地改写。给新候选生成明确的根目录重映射或新的锁，再用原来的字节 / SHA 证明内容没变。
- 只迁移确认属于同一工作区的路径字段，然后逐项重新验证；工具还在旧盘上时，不要全局替换盘符。
- 路径不存在不等于源内容变了，但旧的绝对路径验证器也不能假报通过。迁移记录写进锁验证结果，不能靠删掉失败项「恢复通过」。

## 2. 参考 Mod 的真实身份

不要按文件名判断参考 Mod 替换的是谁。至少检查：

- VPK 里的目标模型路径；
- MDL 内部的 `$modelname` 或等价元数据；
- 骨骼集合、include model、附件、hitbox；
- 材质和贴图路径；
- 是不是只有材质、没有世界模型；
- MDL 版本能不能被当前的 Crowbar / SourceIO 正确解析。

遇到过路径写的是 Rochelle、内部残留 Zoey 文本的模型，也遇到过只有材质的参考包被误当成完整的世界模型。身份说不清就不要
复制它的 QC。

## 3. 原生目标接口

从当前挂载顺序下实际生效的目标角色里提取：

- 世界模型的固定路径；
- 第一人称手臂的固定路径；
- ValveBiped 公共骨和父子关系；
- 附件（attachment）；
- hitbox、bbox、cbox、surfaceprop；
- bodygroup、skin family、LOD；
- `$includemodel` 的顺序；
- sequence 声明，包括重复项；
- flex controller、眼球和嘴部接口；
- 物理模型是否存在，以及它的 checksum 关系。

输出成机器可读的审计报告。它定义的是「游戏接口」，不是要把自定义角色拉成原版的身体。

### 动画合同单独审计

输出槽位不会自动给出动漫角色的动画基准，另建一份动画合同，至少记录：

- 主动画族，以及选它的证据；
- 比例校正的 rest 来源：路径、出处和 SHA-256。优先锁定已编译的原生动画 MDL / ANI，反编译的 reference SMD 只作交叉证据；
- `$declaresequence` 的有序行、总数、唯一数和重复明细；
- `$includemodel` 的路径、大小写、顺序，哪些是主动画、哪些是回退；
- `reference` / `proportions` 本地 sequence 的结构、flags 和帧数；
- 自定义 rest 骨架的独立来源；
- 地面偏移的测量来源和唯一归属。

文件名里有 Louis / Zoey / Rochelle，或 QC 里同时出现 TeenAngst / Producer / Biker，都不能单独证明主动画来源。要结合 include
顺序、sequence 解析、校正平移的来源和成功的实机证据判断。合同的具体内容见 [槽位与动画基准](15-animation-basis-slot-and-zoey.md)。

## 4. Blend 审计

审计脚本只读打开 Blend，输出：

- Blender 版本、场景和单位；
- armature 名、骨数、层级、约束、对象矩阵和 data 矩阵；
- 网格名、顶点 / 面数、材质槽、UV 层；
- 所有 vertex group 和每顶点最大影响数；
- 形态键名、relative key、实际有 delta 的顶点数和最大位移；
- 材质节点里 base / normal / emission / alpha 的连接关系；
- 缺失的外部文件和 packed data 状态；
- bounds、最低点和关键身体标记点。

只看形态键名字不够：同名 key 可能在多个网格上，只有一个有非零 delta（见 [形态键与几何](04-shape-keys-flexes-and-geometry.md) §1）。

## 5. VRM 审计

VRM 的 spring bone 数据能帮助理解作者意图，但不等于 Source 的 `$jigglebone`。记录：

- spring group 和 joint 顺序；
- center 节点；
- stiffness、drag、gravity power / direction、hit radius；
- collider group、节点、offset 和 radius；
- humanoid 骨映射；
- meta 和导出器版本（meta 里还有许可字段，Karin Y 的是 `OnlyAuthor`、`Redistribution_Prohibited`）。

然后把它们换成有稳定性限制的 Source 参数，并写清单位、时间步和重力方向的假设。转换方法见
[附件、procedural 骨与物理](05-physics-and-procedural-bones.md)。

VRM 的 humanoid 条目在 schema 上合法，不代表语义正确。要检查节点名、父链、左右、空间位置、是否属于蒙皮关节，以及眼、颌、
手足等关键映射是否落在合理的身体区域。Nyako 的源文件把 `leftEye` 指到了 `Hair_tail_L`，`rightEye` 指到了 `Ahoge`；照单全收
就会把头发动态链当成面部控制。损坏的映射只作审计记录，实际的骨映射由最终 Blend、网格权重和目标接口重新确认。

## 6. 贴图与材质审计

每个 Blender 材质建一张表：

| 字段 | 说明 |
| --- | --- |
| 材质名 | 最终 SMD / VMT 用稳定的 ASCII 名 |
| Base Color | 源图、色彩空间、alpha 的用途 |
| Normal | 源图、绿色通道方向、黑色的无定义像素 |
| Emission | 是否真的连上了；是颜色还是强度遮罩 |
| Alpha | translucent、alphatest，还是没用 |
| UV | 用哪个 UV 层，是否要重排 |
| 目标 VMT | 预期的 shader 和参数族 |

不要因为几个材质共用一张图集就给它们同样的 emission，要用实际 UV 三角形的覆盖范围确认某个材质有没有采样到发光区。
图集名字也不能证明有 alpha：Cloth04 名为 `*_Alpha` / `*_Transparent` 的三张颜色图集，alpha 全是 255。

## 7. 反编译参考的边界

- Crowbar 能处理受支持的 L4D2 v48 / v49 模型，有些社区模型版本无法完整反编译。
- 反编译失败不等于可以猜 QC。改用 SourceIO、二进制结构审计、VPK 内容、同角色的其他版本和运行表现交叉验证。
- 参考 Mod 的二进制、QC、材质和贴图只作证据，不能覆盖用户源模型的角色形象。
- 每个编译目标分别记录接口来源和可见几何来源（见 [原则与证据等级](00-principles-and-evidence.md) §4）。第一人称参考手臂即使
  能提供完整的节点、QC 和动画，也不能因此成为皮肤、袖子、UV、法线或材质的来源。
- 参考的配套文件要保存 SHA-256、材质名和命名空间，用作最终候选的反向检查：最终包里出现它们就失败（Karin PT 的参考手臂材质
  目录 `ko_komado_pt` 就按这个规则全部清除）。接口兼容报告只能证明接口，不能证明画面来自谁。

## 8. 审计完成的判据

进入修改前，要能回答：

- 目标角色的世界模型、手臂和 HUD 路径是什么？
- 原角色的几何、骨架、形态键和贴图分别以哪份文件为准？
- 哪个参考负责接口，哪个负责比例和附件？
- 世界模型和第一人称手臂各自的接口、可见几何、选面、权重指导和材质来源是什么？
- 输出槽位、槽位接口、自定义 rest、主动画、校正基准和 sequence 合同分别来自哪里？
- 所有输入和工具都锁了哈希吗？锁文件的必需角色清单完整吗，而不只是已列项都通过？
- 单位、对象矩阵、形态键、发光和透明意图都有机器报告证明了吗？
- 哪些结论仍只是等实机验证的 `hypothesis`？
