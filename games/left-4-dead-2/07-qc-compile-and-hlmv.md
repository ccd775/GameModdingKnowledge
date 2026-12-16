# QC、StudioMDL 编译与 HLMV 预览

本文讲怎样生成 QC、怎样编译、编译后查什么，以及 HLMV 预览能证明什么、不能证明什么。文中 Karin、Riptide 的
flags、行数和顶点数是 `case-derived`，不是所有 survivor 的常量。

## 1. QC 是接口声明，不是参考文件的复制品

QC 由「原生目标接口 + 自定义角色的审计报告」生成。至少显式管理：

- `$modelname` 与 `$cdmaterials`；
- `$body` / `$model`、bodygroup、skin family、LOD；
- reference SMD、VTA、flexdesc / controller / rules、eyeball 和 mouth；
- surfaceprop、contents、illumposition；
- bbox、cbox、hitbox；
- attachment；
- procedural / VRD 与 `$jigglebone`；
- physics collision；
- `$includemodel` 的顺序；
- `$declaresequence` 的原始顺序和重复行；
- 比例 delta 动画与 sequence。

参考 mod 的 QC 只提供实现线索。各部分的来源要分开：输出槽位的接口来自当前 L4D2 原生资源；角色几何和 rest
骨架来自用户源模型与同角色参考；主动画、corrective 和 sequence 合同单独选定。不要从 `$modelname` 或 survivor
文件名推断动画族。

## 2. 比例校正序列

成熟的动漫角色替换保留角色自己的 rest 比例，再用比例动画把选定的动画基准接过来。下面只示意语义，
flags 不能跨项目照抄：

```qc
$animation "a_proportions_corrective_animation" "anims/avatar_native_reference.smd" {
    fps 30
}

$animation "a_proportions" "anims/avatar_proportion_target.smd" {
    fps 30
    subtract "a_proportions_corrective_animation" 0
}

$sequence "proportions" { "a_proportions" <flags-from-locked-contract> }
```

名字可以改，语义要明确：reference 是要被减掉的基准，必须和主动画族匹配；target 是角色 bind 加地面校正后的
目标。编译后检查 sequence flags、帧数、骨数，以及平移 / 旋转 delta。项目自己的 pelvis 偏移只能来自测量。

`delta` / `predelta`、`post`、`hidden`、`autoplay` 的组合不是动漫模型的固定写法。Karin_PT / Rochelle 成功的
编译 flags 是 `1052`；Riptide / Louis 成功的是 `12`，而且不 hidden。两者都用 Zoey / TeenAngst 主动画，flags
却不能互抄。分层细节见 [替换槽位、动画基准与 Zoey/TeenAngst](15-animation-basis-slot-and-zoey.md)。

## 3. sequence 与 include 保持原样

- `$declaresequence` 不自动去重。同名重复可能是原生接口有意为之；记下总行数、去重后数量和重复明细。
- 声明表还承载着顺序、槽位和有意的重复，不要拿 include MDL 的 sequence 名称并集当来源。
- `$includemodel` 的顺序影响虚拟动画和 gesture 的解析，按已锁定的成功合同保留。
- 编译后比较 local animation、local sequence、virtual sequence 和最终总数。

Karin 的具体行数和 include 顺序见 [Karin PT 案例](11-karin-case-study.md)。

### 多个运行时目标

一个项目要覆盖多个运行时模型路径时，先分别审计各自的原生 QC、collision、physics、attachment / hitbox / IK
和配套文件。每个 `$modelname` 单独跑一次 StudioMDL，在各自的 MDL / VVD / VTX / PHY 里查 checksum。这些目标要
显示同一个自定义角色时，另建一份跨目标合同，比较共享可见 bind / 比例的 canonical reference、投影后的 Pelvis、
核心 / 完整投影 reference 和 root delta。可见网格相同，不代表能复制第一个目标的 QC / PHY，也不能让第二个目标
沿用另一套坐标系下的 canonical。PHY 这一侧见 [附件与物理](05-physics-and-procedural-bones.md) §11。

## 4. 编译前核对

- 源文件锁定校验通过；
- 所有 SMD / VTA / QCI / QC 路径存在，且都在项目内；
- SMD 的骨、权重、材质和 bounds 审计通过；
- 输出槽位、主动画基准、corrective 来源与哈希、rest 骨架、sequence 合同和地面偏移的归属，已分别记录；
- VTA 第 0 帧与 SMD 一致；
- 材质闭包已生成到隔离的游戏根目录；
- physics 骨与视觉骨的命名关系已审计；
- 输出目录里没有别的候选留下的 MDL 配套文件；
- QC 的 `$modelname` 明确是正式构建还是预览别名。

## 5. 调用 StudioMDL

用目标 L4D2 安装里的 `studiomdl.exe`，显式指定隔离的游戏根：

```powershell
& $StudioMdlPath -game $CompileSandbox $QcPath
```

建议套一层包装脚本，额外做到：

- 验证工具哈希；
- 抓 stdout、stderr、退出码、开始 / 结束时间；
- 记录完整命令和工作目录；
- 解析 warning / error；
- 枚举本轮生成的文件并算哈希；
- 不把旧输出当成本轮产物。

所有 warning 先当失败，再按证据分类（§10）。退出码 0 不够放行。

## 6. 编译后结构审计

至少检查：

- MDL 版本符合 L4D2 目标；
- MDL / VVD / VTX / PHY 的 checksum 互相一致；
- `$modelname`、surfaceprop、contents、flags；
- 骨数、名称、父骨、flags、procedural 类型；
- bind 姿势骨端点与预期骨架的误差；
- 每顶点的最大权重数；
- bodypart、model、mesh、材质名、skin family、LOD；
- 编译后 VVD LOD0 的总顶点数不超过项目预算：工程目标 `<=60,000`，`>=65,535` 直接拒绝；
- 逐 bodypart / model / mesh / strip-group 验证 VTX 的 `original_mesh_vertex_index` 落在 mesh 内、model 内和
  VVD 全局范围内，并要求每个 model 的顶点覆盖完整；
- attachment、hitbox、bbox / cbox；
- flex controller / rules 和眼球接口；
- local / virtual animation 与 sequence；
- include model 的路径与顺序；
- physics 的 solid / convex、骨引用与 checksum；
- 设计为共享的 world / light 几何，用规范化后的 VVD / VTX / 权重 / VTX 映射比较；sequence 和 PHY 不同的 MDL，
  不要求原始哈希相同；
- world / light 共享 procedural 时逐字段比较（字段清单见 [附件与物理](05-physics-and-procedural-bones.md) §6），
  不能只比 JiggleRule 的数量。

可以用 SourceIO 做独立解析，免得验证器和构建器共享同一个错误假设。但 SourceIO 能导入、能统计，不等于二进制
接口过关：骨序 / 父骨 / rest / flags、procedural 数据、sequence、VVD 影响、VTX 原始索引、checksum / PHY 仍要
专门的二进制验证器去读。

StudioMDL 返回 0、没有 warning、配套 checksum 一致、最多三权重，这些都代替不了 VTX 映射检查。Riptide 的
153,854 顶点世界模型满足所有这些表面条件，却因为 VTX 坏掉，在 `studiorender.dll` 里确定性地加载崩溃；修复
候选是 59,248 顶点、映射完整。见 [Riptide Louis 案例](16-riptide-louis-case-study.md)。

## 7. 唯一的预览别名

世界模型的正式路径通常和原版相同。HLMV 通过虚拟文件系统打开同名模型时，可能加载的是更新 / DLC / 本体里的
原版或别的 addon，而不是沙盒里的构建。所以另编一份预览 QC：

- 除 `$modelname` 外和正式 QC 字节一致，或由同一个生成器生成。报告里比较两份 QC 的规范化差异，只允许
  `$modelname` 不同；网格、骨架、材质、sequence 和输入哈希都相同。
- `$modelname` 用一个不会和游戏资源冲突的唯一相对路径。
- 编译到隔离的游戏根。
- HLMV 打开这个唯一别名，`-game` 沙盒路径和预览 MDL 路径都用绝对路径。相对的 MDL 参数可能按进程的工作目录
  解析，结果是空白或打开了错误的模型，不能拿来证明来源。

HLMV 的窗口标题、路径或「看起来像这个角色」都不能单独证明来源，还要用 MDL / VVD / VTX 哈希和正式输入对上。

预览只属于检查环境。预览的配套文件、仅供编译用的动画附加文件、DX80 / SW VTX、QC / SMD 和参考资产都要被
发布白名单拒绝。

## 8. HLMV 检查矩阵

| 视图 / 状态 | 重点 |
| --- | --- |
| bind 正面 / 侧面 / 背面 | 比例、头肩、四肢、鞋、材质、bounds |
| idle | 地面、呼吸造成的拉伸、附件根部 |
| walk / run | 步幅、脚滑 / 陷地、肩胯、衣摆 |
| crouch / injured | 极端弯曲、穿模、hitbox |
| flex controller | 眼睑、嘴、极端组合、VTA 爆点 |
| physics 叠加显示 | 碰撞壳对齐、骨跟随、单位 |
| LOD | 切换时轮廓、材质和附件是否跳变 |

截图保存两类：

1. 原始截图，带完整的 HLMV 标题、模型名和 sequence；
2. 方便快速审看的拼图，注明每格的源截图文件名。

视角至少有正面、背面、侧面 / 斜侧面；第一人称手臂再加能看到腕口、掌心、袖套的近景。一张正面图证明不了
没有复制参考几何，也证明不了腕饰没漏选。

长序列不要只截 bind 或随便选一帧。按项目定好的归一化进度，覆盖开头、中间、结尾和已知的高风险姿势；每个
运行时变体都跑同一个矩阵。每张基础帧记下 sequence、frame 和 Ground 状态，至少一张诊断帧再打开
Ground + Origin Axis + Bones。开多个 HLMV 窗口或用自动化时，先确认目标窗口的身份，操作后回读 sequence 和
frame 控件，不要凭截图文件名认定成功。

固定帧值、窗口句柄 / 进程号都是项目实现细节，不跨项目复制；能复用的是「序列明确、进度覆盖、控件回读、
原始截图可溯源」这套做法。HLMV 通过仍是离线证据，实机截图可以推翻它。

## 9. HLMV 证明不了的，以及 HLMV 不可用时

HLMV 证明不了：

- Boomer 胆汁真实的 `IT` proxy 行为；
- 各种地图光照下的 SelfIllum 与透明表现；
- 第一人称所有武器和特殊动作；
- 联机、服务器一致性和 addon 冲突；
- 完整的布娃娃 / 受击行为；
- 游戏内 LOD、血迹、燃烧、倒地等组合状态。

这些都进实机检查表。

HLMV 自己也可能不可用。锁定的参考控制组和候选在同一个 `studiorender.dll` 位置一起崩溃时，记下工具版本、
异常码和控制组结果，把 HLMV 状态记为 `unavailable_with_control_failure`。绝对路径、候选和控制组都拿不到可信
视图时，记为 `unknown` 或 `unavailable_with_control_failure`：既不能写通过，也不能只凭工具报错判模型失败。

这时用编译后 MDL 的解码（bind / sequence / 比例）、真实 ANI 合成、CPU 蒙皮、骨段 / 枢轴 / 边形变检查和非空的
离线渲染，作为发布前的视觉检查。替代结果不能写成 HLMV 通过，更不是游戏实测；最终状态仍由游戏实测决定。

## 10. 警告分类

| 类型 | 风险 | 处理 |
| --- | --- | --- |
| 缺骨 / 缺材质 / 缺动画 | 高 | 挡住这个候选，修源文件或 QC |
| 骨影响数过多 | 高 | 裁到三影响、归一化，并报告损失 |
| 零面积 / 退化几何 | 中到高 | 定位到面并修拓扑；大量此类警告不能直接忽略 |
| 未使用的骨被裁掉 | 高（附件骨 / 辅助骨时） | 和预期骨清单对比；恢复权重 / 规则，或证明该删 |
| collision / solid 警告 | 高 | 查 PHY 输入、骨和 checksum |
| 找不到材质 | 高 | 修 `$cdmaterials` 和材质闭包 |

项目可以维护一份允许清单，但每条都要有准确的警告原文、适用的工具哈希、解释和证明报告。

## 11. 完成标准

- StudioMDL 退出码 0，且 warning 全部分好类；
- 配套文件的 checksum、版本和路径正确；
- 编译后 VVD 顶点预算与逐 mesh 的 VTX → MDL → VVD 映射通过，零越界、零缺失；
- 编译后的接口与原生目标对上；
- 主动画、corrective、sequence 和 rest 骨架各自的合同与报告对上；
- 自定义骨 / 比例 / flex / physics 与源审计对上；
- 唯一别名的 HLMV 矩阵通过；或按控制组共同失败的规则记为不可用，并通过编译后解码 / CPU 蒙皮 / 非空渲染的替代检查；
- 还要游戏实测的项目已写进候选清单，而不是写成「已通过」。
