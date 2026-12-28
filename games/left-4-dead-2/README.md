# Left 4 Dead 2（求生之路2）

## 范围

这里整理《Left 4 Dead 2》（Source 1）角色替换的可复用方法，来自 2026-08 的五个原版着色器（VertexLitGeneric）替换项目，以及 2026-12 的 L4N NekoToon 替换（第一批 WatchCat → Zoey，第二批 12 个），覆盖幸存者和特感。2026-12-18 起新的 L4D2 mod 只做 L4N 版：

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| Karin PT 替换 Rochelle | 世界模型保留同角色参考 Mod 的 126 骨 rest，用 Zoey/TeenAngst 动画加比例校正；衣物改用主 pass 内的低亮度自发光，接上 Boomer 胆汁；第一人称手臂从用户 Blend 制作 | `runtime-confirmed`：材质修复经用户实机确认（2026-08-08，衣物能沾上胆汁，微光正常）；自制手臂包能挂载并替换 Rochelle（2026-08-14），武器动作没有逐项测 |
| Karin Cloth04 替换 Zoey v1.0–v1.3 | source-fit 骨架、网格不逐骨重绑，修好爆指和「假性左右手互换」；双马尾折叠链改用首动态段做支点，修好发根拉丝 | `runtime-confirmed`（v1.3，用户实机验收 2026-08-18）；v1.0–v1.2 `runtime-rejected` |
| Riptide 替换 Louis（至 v1.3） | 世界顶点越过 16 位导致地图加载崩溃；按 Louis 槽位误用 Manager/Biker 校正导致偏矮、屈膝；半透明不生效 | v1.3 `offline-accepted`，等待用户复测；超顶点旧包和 v1.2 `runtime-rejected` |
| Karin Y 替换 Witch / Bride v0.1–v0.3 | 两个独立运行目标；重建复合 bind 基修好「四段手臂」，外袖按源父链回落到前臂；Bride 与普通 Witch 共用完整 canonical reference，修好悬空 | `runtime-confirmed`（v0.3，用户实机验收 2026-08-18）；v0.2 `runtime-rejected` |
| Karin Nyako 替换 Hunter | world、L4D1 world 和两套 claw 共四个目标；修好待机横向张臂，以及一次错误修正带来的歪头、下巴前伸 | `runtime-confirmed`（用户实机验收 2026-08-18） |
| WatchCat 替换 Zoey（L4N v0.1） | 第一个 NekoToon 包：lilToon 参数逐项翻译，rim-UV 滚动发光做成多帧 matcap，胆汁挂到 `$basetexture2` | `runtime-confirmed`（用户实机认可，2026-12-19） |
| L4N 第二批 12 个替换（v0.1 → v0.2） | 8 个幸存者 + Tank / Witch / Jockey / Spitter / Smoker；半透明以 Unity 渲染为准重烘，胆汁按每页三平面烘焙、`$basetexture2lighting 0`；另出无胆汁变体 | agent 在测试机实机检查（`runtime-load-pass`，2026-12-21 / 12-28）；v0.1 的半透明和胆汁被用户否决，v0.2 用户验收待定；无胆汁变体 `offline-accepted` |

另有 Charger、Francis、Smoker、Tank、Boomer、Spitter 等槽位的项目做到离线通过或在等人工复测，本库没有收录它们的案例。

骨数、偏移、阈值和文件数都是 `case-derived` 快照。2026-08 的案例没有记录当时的游戏 build 号（2026-12 的 L4N 测试机是 2.2.3.0、buildid 23990068）；接手时先记下当前的 Steam build，并按实际
挂载顺序重新提取原生资源。

## 本作要点

- **槽位、动画基准、角色 rest 是三个独立决策。** Louis 槽位照样用 Zoey/TeenAngst 的动作和比例校正；按槽位换成 Manager 校正
  会把腿链压短。动漫比例幸存者默认用 Zoey，特感按自己的槽位合同。
- **比例动画**：corrective 帧 = 动画基准的 local 平移 + 角色的 local 旋转，target 帧 = 角色 rest，StudioMDL `subtract` 得到只含平移的
  autoplay delta。地面修正只写在 target 的 Pelvis local Z 上。
- **两条 bind 路线二选一。** target-fit 把网格逐骨变换到目标 rest；source-fit 把目标支点放到源网格上、网格只做统一相似变换。
  Cloth04 的全 LBS 候选出现最高约 85 倍的边拉伸；Hunter 在 source-fit 上又叠了一次 LBS，结果歪头。同一个 Mod 的不同运行目标
  可以选不同路线，同一份几何不能两条都走。
- **旋转和支点要一起验收。** 名字、索引、父级全对，拼错了骨轴也会出现「四段手臂」（Witch）或待机张臂（Hunter）。
- **编译后的二进制才是合同。** 126 骨变 120 骨是 6 个 QuatInterp 辅助骨丢了；世界模型编译后的顶点越过 16 位范围时 StudioMDL 照样成功，
  VTX 却越界，地图加载时崩溃（工程上限取 LOD0 60,000）。
- **Boomer 胆汁**：衣物上的 EmissiveBlend 额外 pass 不接胆汁，改用主 pass 内的 `$selfillum` 遮罩。
- **第一人称手臂从用户源模型做**：参考手臂只提供骨架接口和权重指导，可见几何、UV 和材质来自用户的 Blend。挡视线的大件可以缩小或去掉，不必和世界模型一致（视野优先）。
- **L4N NekoToon 还原 lilToon。** 只装着色器（`game_shader_generic_neko.dll` + `shaders/fxc`）就能用；描边是不透明外壳、不看 alpha，半透明材质不开描边；优化器 atlas 没烘 lilToon 的 AlphaMask Value/Scale，半透明以 Unity 渲染为准；胆汁挂 `$basetexture2`、按每页烘焙、`$basetexture2lighting 0`；`$allowdiffusemodulation` 跟原版 VMT 走（活 Witch）。见 [L4N NekoToon](21-l4n-nekotoon-liltoon.md)。
- **单个 SMD ≤ 65,536 个三角形，一个模型 ≤ 32 个材质。** Jockey 一个 76,232 三角形的 SMD 编出了带 NaN 的 VVD；Tank 把 48 个材质折成 31 个 token。

## 核心方法

- 先锁定目标槽位的世界模型、light 模型、viewmodel、HUD、动画基准、PHY 和 include 合同，再审计参考 Mod 和源模型；参考 Mod
  的真实身份从 QC、骨骼和二进制判断，不看文件名。
- 每顶点最多 3 个权重；先合并映射到同一目标骨的权重再截断归一化，检查左右串骨和接缝连续性。
- 形态键、VTA、脚底和高跟鞋：先读源文件里保存的 key 值，再决定烘焙还是删除；Basis 不一定是作者想要的 rest。
- SMD 的 UV 由 Blender Source Tools 写入，V 轴由 StudioMDL 处理，导出前后不要再翻。
- 编译到隔离沙盒；编译后从 MDL / VVD / VTX / PHY 回读骨架、sequence、配套文件 checksum、VTX 原始索引覆盖、材质和物理。
  StudioMDL 退出码 0 不够。
- VPK 用确定的清单、逐文件哈希和带版本号的发布目录，可以回滚。HLMV 通过不等于游戏里通过。
- 实机验收由用户做；agent 做离线验证，2026-12 起也在测试机上做实机检查（[测试机实机测试](23-remote-runtime-testing.md)），不代替用户验收。已知坏版本的哈希和失败证据保留，作回归检查的反例。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。本作的
2026-08 的实机证据全部来自用户手工测试（截图、书面验收）；2026-12 起 agent 也在测试机上实机检查（RCON + VScript，见 [测试机实机测试](23-remote-runtime-testing.md)），记为 `runtime-load-pass`，用户验收另记。验收只覆盖实际测过的范围，没有逐武器、逐地图、逐 FOV 的矩阵。HLMV 崩溃或
拿不到画面时，既不算通过也不算失败。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项与硬性规矩
- [详细索引](DETAILS_INDEX.md)：按问题查文档、推荐的项目报告集
- [原则与证据等级](00-principles-and-evidence.md)
- [端到端 SOP](10-end-to-end-sop.md)
- [骨架、绑定与角色比例](03-rigging-retargeting-and-proportions.md)
- [槽位、动画基准与 Zoey/TeenAngst](15-animation-basis-slot-and-zoey.md)
- [source-fit、动画与 procedural 排障](18-source-fit-bind-procedural-regression.md)
- [排障手册](09-debugging-playbook.md)
- [L4N NekoToon：还原 lilToon 外观](21-l4n-nekotoon-liltoon.md)
- [测试机实机测试（RCON + VScript）](23-remote-runtime-testing.md)
- 案例：[Karin PT → Rochelle](11-karin-case-study.md)、[Cloth04 → Zoey](15-karin-cloth04-zoey-case-study.md)、
  [Riptide → Louis](16-riptide-louis-case-study.md)、[Karin Y → Witch](19-karin-y-witch-case-study.md)、
  [Nyako → Hunter](20-karin-nyako-hunter-case-study.md)、[L4N 第二批 12 个替换](22-l4n-batch2-case-study.md)
- 模板：[项目检查表](templates/project-checklist.md)、[接续状态](templates/project-state-template.md)、
  [实机反馈](templates/runtime-test-report-template.md)、[候选清单](templates/release-manifest-template.json)
- 便携脚本：[L4D2 便携包](../../portable-kits/left-4-dead-2/README.md)

## 公开边界

本目录只有文档，不含个人 VRM、源模型、参考 VPK、游戏原始模型和贴图，也不含发布包。项目目录在私有工作区的 `L4d2/` 下，
这里只记录方法、结论和被否决的做法。部分源模型的 VRM 许可禁止再分发（如 Karin Y 的 `OnlyAuthor`、`Redistribution_Prohibited`），
对应的 VPK 只作本地自用，公开发布前要取得作者授权。
