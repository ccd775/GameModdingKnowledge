# 详细索引（Helldivers 2）

[README](README.md) 是总览和交付表，[Agent 入口](AGENTS.md) 是接手规矩。这里列出各文档管什么、按问题该看哪里，
以及本作结论的分类示例。

## 文档分工

| 文档 | 内容 |
| --- | --- |
| [快速开始](QUICKSTART.md) | 项目目录和从零开始的步骤顺序 |
| [端到端流程](01_EndToEnd_Workflow.md) | 闸门 0–4：基线、参考与供体证明、制作、编译合并、发布、部署与运行时 |
| [资源合同](02_HD2_Resource_Contracts.md) | 三件套与 patch 编号、引用闭包、使用方图、整 Unit 换入、多目标来源链、坐标空间、骨调色板与接缝交集、LOD、装备槽归属、draw、隐藏 Unit |
| [骨架与权重](03_Rigging_Weights_Deformation.md) | rest / inverse bind、语义轴重定向、权重策略、肩缝、手指、变形指标、已证伪路线 |
| [材质与命名空间](04_Materials_Textures_Namespace.md) | UV、色彩空间、`-sepalpha`、透明与发光、私有 ID、构建顺序、贴图预算、Armor LUT splat、原生动态 splat 机制、材质工坊结构与 lilToon+血迹 |
| [编译与部署](05_Compilation_Merge_Package_Deploy.md) | 编译阶段与报告字段、AQ 并发限制、合并检查、确定性 ZIP、部署模式、回滚、IAS / PB × 三种材质的变体规范、手工 PB Mod 升级三种材质、换甲 TOC 重定向 |
| [验证闸门](06_Validation_And_Evidence.md) | 证据层级与项目阶段、报告字段、静态 / 姿态 / 局部 / 编译后 / 材质 / 集成 / 复现闸门、运行时证据 |
| [排障手册](07_Troubleshooting_Playbook.md) | 按症状定位根因 |
| [工具与脚本](08_Tools_And_Scripts.md) | 工具职责与版本、Blender 后台调用、AQ 串行队列、FileDiver 与 texconv 纪律 |
| [交接清单](09_Agent_Handoff_Checklist.md) | 每轮结束写进 SOP 的内容、交接摘要、关闭条件 |
| [tools/README.md](tools/README.md) | 已验证脚本的入口 |

模板：[项目 SOP](templates/Project-SOP.template.md)、[发布检查表](templates/Release-Checklist.md)、
[审计报告](templates/Audit-Report.template.json)、[基线清单](templates/Baseline-Manifest.template.json)。新项目先
复制到自己的项目目录再填项目常量；不要在本库里写项目状态。

## 按问题查

| 问题 | 先看 | 案例 |
| --- | --- | --- |
| 新项目从哪里开始 | [快速开始](QUICKSTART.md)、[流程](01_EndToEnd_Workflow.md) | — |
| 选哪个供体 / 载体，多个目标怎么共用外观 | [资源合同](02_HD2_Resource_Contracts.md) §4–5 | [Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)、[SSF](case-studies/Karin_SSF_FS37_SC15.md) |
| 全身拉伸、整体偏移 | [资源合同](02_HD2_Resource_Contracts.md) §4、§7，[排障](07_Troubleshooting_Playbook.md) | [New_SR24](case-studies/New_SR24.md) |
| 多个分件爆开、头盔巨大悬空 | [资源合同](02_HD2_Resource_Contracts.md) §5，[排障](07_Troubleshooting_Playbook.md) | [Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md) |
| 肩又宽又平（冰箱肩），非 IAS 构建的肩型 | [骨架与权重](03_Rigging_Weights_Deformation.md) §5.8，[验证闸门](06_Validation_And_Evidence.md) §6.1 | [Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md) |
| 肩膀变圆、断开、手臂前后反折 | [骨架与权重](03_Rigging_Weights_Deformation.md)，[验证闸门](06_Validation_And_Evidence.md) §6.1 | [RE2310](case-studies/Karin_Nyako_RE2310.md)、[DR03](case-studies/Karin_DR03_CM10_EX00.md)、[SSF](case-studies/Karin_SSF_FS37_SC15.md) |
| 腹部黑带、整圈断层，胯腿断开 | [验证闸门](06_Validation_And_Evidence.md) §6.2，[排障](07_Troubleshooting_Playbook.md) | [New_SR24](case-studies/New_SR24.md)、[Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md) |
| 手指扭曲或不动 | [骨架与权重](03_Rigging_Weights_Deformation.md)，[验证闸门](06_Validation_And_Evidence.md) §6.3 | [New_SR24](case-studies/New_SR24.md) |
| 原甲透明叠加、头盔槽为空 | [资源合同](02_HD2_Resource_Contracts.md) §11、§13 | [RE2310](case-studies/Karin_Nyako_RE2310.md) |
| 全身纯灰、两个 Mod 串贴图 | [材质与命名空间](04_Materials_Textures_Namespace.md)，[资源合同](02_HD2_Resource_Contracts.md) §2 | [DR03](case-studies/Karin_DR03_CM10_EX00.md) |
| splat 不生效、身体或头部深灰金属 | [材质与命名空间](04_Materials_Textures_Namespace.md)，[验证闸门](06_Validation_And_Evidence.md) §8 | [New_SR24](case-studies/New_SR24.md)、[Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md) |
| 动态血迹 / 虫液的权重从哪来、给 lilToon 材质加 splat | [材质与命名空间](04_Materials_Textures_Namespace.md) §13.6、§14 | [WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md) |
| lilToon+血迹里虫液发黑、要判断数据有没有进材质 | [材质与命名空间](04_Materials_Textures_Namespace.md) §14.3（调试叠加层），[排障](07_Troubleshooting_Playbook.md) §5 | [WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md) |
| 平底鞋踮脚、鞋底不平 | [骨架与权重](03_Rigging_Weights_Deformation.md) §7.5 | [WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md) |
| 包里放哪几种材质、默认哪个 | [编译与部署](05_Compilation_Merge_Package_Deploy.md) §9.1 | [WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md) |
| 已有手工 PB Mod 要加 lilToon / lilToon+血迹，几何和物理不动 | [编译与部署](05_Compilation_Merge_Package_Deploy.md) §9.2 | [三个手工 PB Mod 的升级](case-studies/Karin_Handmade_PB_ThreeMaterial_Upgrades.md) |
| 把 Mod 从一套盔甲挪到另一套（只改 TOC 和别名） | [编译与部署](05_Compilation_Merge_Package_Deploy.md) §9.3 | [三个手工 PB Mod 的升级](case-studies/Karin_Handmade_PB_ThreeMaterial_Upgrades.md) §5 |
| AQ 合并偶发失败、`OSError 22` | [编译与部署](05_Compilation_Merge_Package_Deploy.md) §3 | [New_SR24](case-studies/New_SR24.md) |
| 部署、替换旧版、回滚 | [编译与部署](05_Compilation_Merge_Package_Deploy.md) §7–8 | [Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)、[DR03](case-studies/Karin_DR03_CM10_EX00.md) |
| 离线全绿但游戏里仍错 | [验证闸门](06_Validation_And_Evidence.md) §1、§11 | 全部案例 |

## 案例

| 案例 | 主要教训 |
| --- | --- |
| [New_SR24](case-studies/New_SR24.md) | 从错误骨架拟合到供体制作合同；连通片级权重；差分姿态；私有 ID；AQ 串行；Armor LUT 的 UV1 / UV2 / alpha 语义和逐层冻结 |
| [Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md) | 非 IAS 构建的窄肩：上臂根不吸附原生肩关节、在角色自己的骨架上摆锁骨和上臂、`Shoulder` → `chest`；离线验收门；参考中间体误导旧合同 |
| [WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md) | 原生 splat 权重进非 Armor LUT 材质（血迹实机）；编译后补丁做 lilToon+血迹；Model_Splat 按原生 UV1 密度；调试叠加层分辨原因；平底鞋摆平种到原生靴底；三种材质的 Arsenal 包 |
| [三个手工 PB Mod 的升级](case-studies/Karin_Handmade_PB_ThreeMaterial_Upgrades.md) | 不动几何只换材质：按 entry 范围拆分、只加宽画 Mod 材质的 Unit、`check-uv1` 决定要不要 Model_Splat、画不进 atlas 的材质单独放；UnendingFlame 从 CPR-80 换到 BFM-220 的 TOC 克隆、删旧行、别名和 LUT 重键（离线，未实机） |
| [Nyako RE2310](case-studies/Karin_Nyako_RE2310.md) | 精确参考、游戏空间肩部分件（肩宽做法已被 PB 肩型取代）、语义轴与肘腕连续、腿链、形态键烘焙、几何收缩隐藏、头部归属 |
| [DR03 CM-10 / EX-00](case-studies/Karin_DR03_CM10_EX00.md) | 按 FileID 的使用方图、安装环境里的材质闭包劫持、跨体型骨调色板交集、开放肩口、序列化语义回读 |
| [Umbrella RS6 / RS67 / RS100](case-studies/Karin_Umbrella_RS6_RS67_RS100.md) | 完整 Unit 克隆、源双肩骨折叠、骨盆桥接、头盔载体、精确旧版替换 |
| [SSF FS-37 / SC-15](case-studies/Karin_SSF_FS37_SC15.md) | 自然肩缝权重、错误的 clavicle 覆写与人工过渡圈、DS42 载体克隆、髋腿例外、头发法线来源、严格贴图预算 |

各案例的版本状态和证据级见 [README](README.md) 的交付表。

## 结论分类示例

每条结论归到一类。本作的例子：

- `invariant`（绑定工具版本）：AQ Modified 2.4.3 的整 Unit 换入会带走供体 entry；`GetMeshData` 直接写
  `mesh.vertices[].co`；三件套是一个发布单元，`.stream` 可以为 0 字节。
- `build-sensitive`：目标 FileID 和 archive 名、Armor LUT 的 DDS 格式，以及 parser 能否解析当前 archive 容器，
  游戏更新后都要重审；Armor LUT 的 `idata` layout、cbuffer 偏移和贴图槽顺序（[材质与命名空间](04_Materials_Textures_Namespace.md) §13.6）也一样；换甲合同里各 archive 的 Unit 列表和 Piece LUT id（[编译与部署](05_Compilation_Merge_Package_Deploy.md) §9.3）也是。
- `case-derived`：Karin 的锁骨 27° / 上臂 30° 姿态和 §5.8 的肩部验收门数值、RE2310 的肩部游戏空间包络、DR03 的 Slim clavicle / Stocky chest、SSF 的 171 个肩缝点和 DS42
  载体 FileID、任何固定过渡圈的比例、New_SR24 的 `176/176` 等姿态阈值。新项目要重新测。
- 在项目里验证过的方法，例如「先审计自然最终来源链权重，再逐接缝决定要不要改权」（SSF v4 `runtime-confirmed`）。
  方法可以复用，数值仍是 `case-derived`。
- `case-derived`（补充）：WatchCat 的 3.56° 摆平角和 −0.0211 m 靴底高度、0.6972 UV/m 是 CPR-80 的实测值，别的装备要重新量。
- `rejected`：同一 RawMesh 编进多个 bind 不同的目标原生 Unit；用覆写后相等掩盖覆写前的误差；用玻璃材质隐藏原甲；
  `R_target * transpose(R_source)` 直接对齐骨矩阵；按 HD2 原生骨长逐段拟合；非 IAS 构建把上臂根吸附到原生肩关节、
  `Shoulder` 映射到同侧 shoulder；「肩部只做一次整体变换、不许改形」。
