# 详细索引

本目录只放可复用的方法、项目案例和检查表，不放任何角色的构建产物或受版权限制的参考 Mod 内容。范围和各案例的证据级见
[README](README.md)。

## 第一次接手

1. [原则与证据等级](00-principles-and-evidence.md)
2. [端到端 SOP](10-end-to-end-sop.md)
3. [工具链与工作区](01-toolchain-and-workspace.md)
4. [参考模型与源文件审计](02-reference-and-source-audit.md)

## 按问题查

| 问题 | 文档 |
| --- | --- |
| 骨架映射、权重、角色比例异常 | [骨架、绑定与角色比例](03-rigging-retargeting-and-proportions.md) |
| 爆指、假性左右互换、source-fit、发根拉丝、正反对照回归 | [source-fit、动画与 procedural 排障](18-source-fit-bind-procedural-regression.md) |
| 「用 Zoey 动画」到底做什么，为什么 Louis 也能用 | [槽位、动画基准与 Zoey/TeenAngst](15-animation-basis-slot-and-zoey.md) |
| 高跟鞋、形态键、表情、VTA、编译后顶点预算 | [形态键、表情与几何](04-shape-keys-flexes-and-geometry.md) |
| 头发、耳朵、尾巴、裙摆、ragdoll | [附件、procedural 骨与物理](05-physics-and-procedural-bones.md) |
| VTF、Boomer 胆汁、低亮度自发光、透明 | [材质、贴图与 L4D2 shader](06_materials_vtf_boomer_glow.md) |
| L4N NekoToon：lilToon 翻译、NekoToon 上的胆汁 / 半透明 / 描边、无胆汁变体 | [L4N NekoToon](21-l4n-nekotoon-liltoon.md) |
| agent 在测试机上做实机检查：RCON、VScript、选 bot、还原 | [测试机实机测试](23-remote-runtime-testing.md) |
| QC、StudioMDL、HLMV | [QC、编译与模型预览](07-qc-compile-and-hlmv.md) |
| 手臂、HUD、VPK、安装与回滚 | [第一人称手臂、HUD、打包与发布](08-arms-hud-packaging-release.md) |
| 从用户 Blend 做第一人称手臂 | [从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md) |
| 已经看到异常，要快速定位 | [排障手册](09-debugging-playbook.md) |
| 新项目从零开始 | [端到端 SOP](10-end-to-end-sop.md) |
| 可复用脚本及其职责 | [自动化脚本目录](12-automation-script-catalog.md) |
| 外部资料与证据来源 | [证据来源与延伸阅读](13-sources-and-further-reading.md) |
| 直接开始一轮可追溯的构建 | [PowerShell 命令配方](14-command-recipes.md) |

## 案例

| 案例 | 看什么 |
| --- | --- |
| [Karin PT → Rochelle](11-karin-case-study.md) | 实测值和失败史：缩头缩肩、120 / 126 骨、高跟鞋、胆汁与自发光、自制手臂、手臂包挂载 |
| [Karin Cloth04 → Zoey](15-karin-cloth04-zoey-case-study.md) | 爆指、light 模型扶栏杆 idle 的假性左右互换、双马尾发根拉丝 |
| [Riptide → Louis](16-riptide-louis-case-study.md) | 加载崩溃与 VTX 越界、偏矮屈膝、半透明不生效 |
| [Karin Y → Witch](19-karin-y-witch-case-study.md) | Witch / Bride 双目标、四段手臂、Bride 悬空、双变体编译 |
| [Karin Nyako → Hunter](20-karin-nyako-hunter-case-study.md) | 待机张臂、歪头、world 不做 LBS 的 source-fit、本地序列分工 |
| [L4N 第二批 12 个替换](22-l4n-batch2-case-study.md) | 多车道批次、各特感槽位的坑（Tank 武器跟随、Witch 调色、Jockey 骑乘前倾、Smoker 舌头）、65,536 三角形上限、v0.2 半透明 / 胆汁修正 |

## 模板

- [项目检查表](templates/project-checklist.md)
- [接续状态模板](templates/project-state-template.md)
- [实机反馈模板](templates/runtime-test-report-template.md)
- [候选清单模板](templates/release-manifest-template.json)

## 项目报告的最小集合

每个新项目至少维护下面这些记录。文件名可以不同，职责不能缺：

| 建议文件 | 记录什么 |
| --- | --- |
| `PROJECT_STATE.md` | 当前阶段、当前候选、未决问题 |
| `source-lock.json` | 输入与工具的哈希锁 |
| `reports/source-audit.json` | Blend / VRM / 贴图审计 |
| `reports/native-target-contract.json` | 原生目标的路径、骨、附件、hitbox、sequence、物理接口 |
| `reports/rig-map.json` | 源骨到目标骨的映射表 |
| `reports/bind-strategy-and-pivot-contract.json` | 每个运行目标选的 bind 路线和支点来源 |
| `reports/composite-bind-basis-contract.json` | 核心骨旋转 / 支点的来源和逐骨覆盖 |
| `reports/geometry-bind-displacement-contract.json` | source-fit 目标的逐骨网格位移（应为零） |
| `reports/animation-contract.json` | 主动画族、校正来源、include 与 declaresequence |
| `reports/local-pose-sequence-contract.json` | `reference` / `CustomModel` / `ragdoll` 等本地序列的分工 |
| `reports/cross-variant-root-contract.json` | 多运行变体共享 bind 的 root / Pelvis 一致性 |
| `reports/pose-deformation.json` | 关节运动学与表面拉伸 |
| `reports/light-bind-relative-animation.json` | light 模型的严格参考差异与相对 bind 动作 |
| `reports/procedural-world-light-parity.json` | world / light 的 procedural 数据一致 |
| `reports/known-bad-negative-controls.json` | 已知坏版本在各检查上的预期失败 |
| `reports/material-contract.json` | 材质、VTF、胆汁与自发光 |
| `reports/compiled-model-contract.json` | 编译后二进制审计 |
| `reports/world-vertex-mapping.json` | VTX 原始索引映射与顶点预算 |
| `reports/source-arm-selection-contract.json` | 第一人称手臂选面 |
| `reports/source-arm-view-placement-and-weight-continuity.json` | 手臂的 view 空间放置与权重连续性 |
| `reports/compiled-view-arms-contract.json` | 编译后手臂审计 |
| `reports/hlmv-arms-screenshot-manifest.json` | HLMV 手臂截图清单 |
| `reports/hlmv-sequence-frame-control-manifest.json` | HLMV sequence / 帧的控制记录 |
| `reports/release/candidate-manifest.json` | 发布候选清单 |
| `reports/runtime/` | 实机反馈记录 |

## 维护本目录

新项目得到可复用的结论时：

1. 一般规律写进对应的专项文档；角色特有的数字写进案例，不写进正文规则。
2. 给出公开来源或最小复现。失败的方案要写清为什么失败，不只记最后成功的命令。
3. 旧结论被实机推翻时，保留旧方案并标 `rejected`，写明推翻它的证据。
4. 同步更新本索引和相关检查表。
