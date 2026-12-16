# 来源与延伸阅读

外部资料用来解释机制、提供社区做法；本机当前的 L4D2 资源、项目报告和实机反馈才是本库结论的最终证据。
项目报告留在各自的私有项目目录里，不随本库发布。下面写清每个项目有哪几类证据、各自支持哪条结论，
完整经过看对应的案例文档。

## 1. 官方与第一方源码

- [Valve Source SDK 2013](https://github.com/ValveSoftware/source-sdk-2013)：公开的 Source 1 代码，用来理解
  studio model 结构、VertexLitGeneric 和附加 shader pass 的实现思路。
- [VertexLitGeneric DX9 helper](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/materialsystem/stdshaders/vertexlitgeneric_dx9_helper.cpp)：
  确认主 pass 里 detail / self-illum 相关的 combo、sampler 和处理顺序。
- [Emissive Scroll Blended pixel shader](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/materialsystem/stdshaders/emissive_scroll_blended_pass_ps2x.fxc)：
  确认 EmissiveBlend 是独立的加法 pass，以及 base / emissive / flow 各自采样什么。
- [Studio model 公共头文件 `studio.h`](https://github.com/ValveSoftware/source-sdk-2013/blob/master/src/public/studio.h)：
  MDL 里骨、动画、sequence、attachment、hitbox 等结构。
- [Alien Swarm `vaddons.cpp` 的定长 addon 名缓冲](https://github.com/NicolasDe/AlienSwarm/blob/master/src/game/client/swarm/gameui/swarm/vaddons.cpp#L275-L282)：
  只说明相关的 Source 分支存在文件名长度风险。它不是当前 L4D2 分支的完整源码，不能单独证明 Karin 的长文件名就是唯一根因。

Source SDK 2013 不是 L4D2 的完整源码。它能说明共享的 Source 1 机制；分支之间的差异要用 L4D2 自带的工具、
当前的游戏资源和实机测试确认。

## 2. 社区资料

- [Boomer bile textures guide](https://steamcommunity.com/sharedfiles/filedetails/?id=2241927774)：角色材质接入
  Boomer 污渍的社区做法（用户提供的资料）。

社区资料能证明某种做法可行，但代替不了当前游戏 VPK 里 `survivors_it_shared.vmt` 的实际内容。本库采用的
patch / include 结论已经和本机的原生文件交叉核对过。

## 3. 本机原生资源

每个项目按 `gameinfo.txt` 的挂载顺序重新定位：

- `materials/models/survivors/survivors_it_shared.vmt`；
- 目标 survivor 的 MDL / VVD / VTX / PHY；
- 目标的第一人称手臂；
- 目标 HUD 的 VMT / VTF；
- 动画 include model；
- L4D2 自带的 StudioMDL、VTEX、VPK 和 HLMV。

解包出来的副本记录路径、来源 VPK 条目和 SHA-256。

## 4. 各项目的证据

| 项目 | 案例 | 最高证据级 | 实机反例 |
| --- | --- | --- | --- |
| Karin PT → Rochelle | [Karin PT 案例](11-karin-case-study.md) | `runtime-confirmed`：SelfIllum 材质修复（2026-08-08）；短名挂载后的源派生第一人称手臂（2026-08-14） | EmissiveBlend 衣物不显示污渍；长文件名包回退成原版 Rochelle |
| Karin Cloth04 → Zoey | [Cloth04 Zoey 案例](15-karin-cloth04-zoey-case-study.md) | v1.3 `runtime-confirmed`（2026-08-18） | v1.0–v1.2 |
| Karin Riptide → Louis | [Riptide Louis 案例](16-riptide-louis-case-study.md) | v1.3 `offline-accepted`，等待实机复测 | 旧的超顶点包加载崩溃；v1.2 不透明、额外屈膝、偏矮 |
| Karin Y → Witch | [Y Witch 案例](19-karin-y-witch-case-study.md) | v0.3 `runtime-confirmed`（2026-08-18） | v0.2 四段手臂 |
| Karin Nyako → Hunter | [Nyako Hunter 案例](20-karin-nyako-hunter-case-study.md) | `runtime-confirmed`（2026-08-18） | 早期候选待机横向张臂；原生旋转 + LBS 预扭网格的候选歪头、下巴前伸 |

每条实机确认都只覆盖当时实际测到的范围，没有逐项列出的武器、地图、FOV、动作不算已测。范围见各案例。
引用项目结论时指到具体的报告，不要只写「之前已经验证」。

### 4.1 Karin PT → Rochelle

项目目录 `L4d2/Karin_PT_L4D2/`，入口是项目自己的 SOP、`PROJECT_STATE.md` 和 `source-lock.json`。项目报告覆盖：

- 工具链调研、参考 mod 与原生 QC 审计、Karin → Rochelle 骨映射、Picodra Ellis 的 world 元数据和导出流程；
- 第一人称手臂整条链：world SMD 抽取、相似变换骨拟合、参考权重转移、24 轮不剪枝的权重平滑、QC、SourceIO 审计、
  StudioMDL 编译；
- 发布与运行：散装目录报告（含旧参考哈希 / token / 命名空间的负面检查）、短名 VPK 验证、运行时挂载修复记录和其他运行时记录；
- 来源链审计：Zoey 比例、污渍 + SelfIllum 修复；污渍 + SelfIllum 最终版的材质输出验证；
- 关键 JSON 合同：编译后 world 的 Zoey 比例合同、Karin 按 Zoey 比例的接地、按 Zoey 比例重定向的派生 Blend、
  原生 Rochelle 物理与 Karin 高跟鞋绑定的对比、Rochelle 手臂兼容性。

使用时注意：

- 早期的手臂 / HUD 交接文档里有现已否决的参考二进制手臂捷径，只能当失败来源链的证据，不能当构建入口。
- Rochelle 手臂兼容性审计只证明公共 viewmodel ABI 覆盖到了，不证明当前可见手模的来源。
- HLMV 只归档了正面和斜面两张静态图，完整的视角矩阵没有归档。
- 源选面合同（polygon 索引和总数）和逐对象的拓扑、边哈希、形态键 delta 审计还放在项目的 `work/` 下，
  尚未整理进 `reports/`。

### 4.2 Karin Cloth04 → Zoey

项目目录 `L4d2/cloth04_replace_zoey/`，通用方法见
[Source-fit bind 与 procedural 回归](18-source-fit-bind-procedural-regression.md)。项目报告覆盖：

- source-fit bind、比例和 light：骨映射、source-fit target、bind 几何合同、编译后比例审计、编译后 light 动画等价审计；
- 双马尾的正负回归：根部 CPU 蒙皮和编译后物理，各有 v1.3 的正面结果和已知坏的 v1.2 负对照；
- 编译与发布：world / light 编译审计、发布 VPK 验证、最终验证。

v1.3 经用户实机验收（2026-08-18）。打包时的清单仍写着待实机测试，那是打包时的状态，不回改。
v1.0–v1.2 是实机反例，不再部署。

### 4.3 Karin Riptide → Louis

项目目录 `L4d2/riptide_replace_louis/`。项目报告覆盖：

- 加载崩溃和编译后的顶点映射：进入 `tumtara` 时崩溃的隔离诊断（2026-08-12）；三份 world 顶点映射——
  旧失败候选 153,854 个顶点、成功参考对照组 65,474 个、修复候选 59,248 个；v1.3 的编译模型审计。
- Zoey 动画、比例和接地：比例 / 身高 / 屈膝修复诊断（2026-08-13）；鞋底接地诊断（2026-08-12），
  其中的鞋底和 Pelvis 测量仍有效，但早期「Louis 槽位决定动画基准」的解释已被后续证据否定；v1.3 的 world QC 资源
  和 StudioMDL 记录。
- 透明材质与发布：UV2 运行时候选矩阵、v1.3 半透明说明和 alpha 模式图、v1.3 的最终验证和 VPK 验证。

证据状态：用户实机确认了旧的超顶点包加载即崩溃，以及 v1.2 能加载，但不透明、额外屈膝且偏矮（`runtime-rejected`）。
v1.3 的 world、动画、材质和 VPK 通过了离线检查（`offline-accepted`），仍在等实机复测。
静态 alpha、HLMV 和编译成功都不能升级成游戏实测通过。

### 4.4 Karin Y → Witch

项目目录 `L4d2/Y_Replace_Witch/`，双目标是普通 Witch 和 Bride。项目报告覆盖：

- bind、权重和局部拓扑：自定义 bind 旋转 + Karin pivot、核心骨覆盖、骨轴、权重来源链、局部平滑 / 减面检查。
  实现是 `build_retargeted_models.py`：算法可以读，骨名、对象、区域和阈值不能照搬。
- 双变体的规范参考、root 和物理：普通 / Bride 的规范参考、投影 Pelvis / 核心骨 / 全骨 / root 位移的相等检查，
  以及物理各自保持原生局部 hull 的做法。实现是 `prepare_model_sources.py`（双 QC / QCI / SMD 与 collision / PHY 投影）。
- 姿态、二进制和视觉：姿态形变审计（schema v2，全帧的表面加关节运动学），实现是 `audit_pose_deformation.py`
  （predelta FK / CPU LBS，阈值只属于本项目）；编译模型审计（双目标伴随文件、VTX 深层映射、PHY 和 checksum）；
  v0.3 的 HLMV 固定帧矩阵，以及 v0.2 时 HLMV 抽帧没能查出问题的说明；保留的 v0.2 游戏内四段手臂截图。
- 发布与许可：新散装目录和 VPK 的条目 / CRC / 字节 / SHA 闭包；源 VRM 的许可记录
  （`OnlyAuthor`、`Redistribution_Prohibited`，禁止 violent / commercial 用途）。

v0.3 经用户实机验收（2026-08-18），v0.2 仍是实机反例。项目里没有单独锁定的 v0.2 schema v2 负对照 JSON，
所以不能说已经有可重跑的机器负对照；以后补建时，输入哈希、schema 和预期失败的检查 ID 要一起归档。

### 4.5 Karin Nyako → Hunter

项目目录 `L4d2/nyako_replace_hunter/`。项目报告覆盖：

- 源审计：VRM 的 spring / collider，以及损坏的 humanoid 眼睛映射；
- 模型构建：成功参考的 Source 旋转 + Nyako pivot、32 根动态骨、world 不做 LBS 的位移，以及两套 claw 的 target-fit；
- 模型源生成：85 个 `$definebone`、Hunter 本地姿态 sequence 的分工、两套 world 物理来源；
- 编译审计：53 根核心骨 / 101 帧的比例 delta、旋转为单位、本地姿态的来源、四个模型的伴随文件和 VTX 深层映射；
- 待机横向张臂、整网格预扭导致歪头的正反诊断（2026-08-16）；
- 材质构建、导出 UV 审计和打包验证。

当前包经用户实机验收（2026-08-18）。被否决的「原生旋转 + LBS」候选是用户截图支持的实机反例，
但没有单独锁定 schema 的机器负对照 JSON，不能说当前审计器已有可重跑的完整负对照。

## 5. 参考 mod 的证据角色

- `ccd_unendingFlame`（`L4d2/ref/` 下）：已经在用 SelfIllum 和 survivor 污渍 patch 的材质做法。
- Karin / Picodra 参考：提供同角色的 rest 骨架、比例、附件链，以及第一人称 viewmodel ABI、idle / 比例动画和
  rest 空间的权重样本。它编译好的手臂网格和 `ko_komado_pt` 材质闭包已被用户否决，不能进入最终的可见资源。

参考包里的文件不能当最终交付的来源。候选 VPK 要用二进制来源比对、散装目录逐文件比对和 SHA-256 证明它来自本项目的构建。

## 6. 新增来源时记录什么

- 标题和 URL / 路径；
- 访问或提取日期；
- 来源类型：官方、本机原生、社区、源模型、静态报告、HLMV、实机；
- 它支持哪一条结论；
- 有没有版本或分支限制；
- 是否已被更高等级的证据推翻。

不堆没读过的链接，每个来源都要对应一条能验证的结论。
