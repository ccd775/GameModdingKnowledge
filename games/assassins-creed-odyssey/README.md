# 刺客信条：奥德赛（Assassin's Creed Odyssey）

## 范围

这里整理 PC 版《刺客信条：奥德赛》（Ubisoft Connect 产品 5059，v1.5.6，`ACOdyssey.exe`，AnvilNext 2.0，forge v28）里女主角
卡珊德拉（Kassandra）整体替换的可复用合同，来自 2026-10-19 → 12-16 的四个模型、六个交付：

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| Karin_Original → 卡珊德拉 v8 | 不论穿什么装备都是 Karin：VisualMaster 去掉装备列，头部表去掉脸 / 眼 / 睫毛等，头发表去掉发型和辫子；Karin 的 LOD0 / LOD1 原地顶替卡珊德拉专属的身体 LOD，带 4 个新的 `ACD_Tex1` 材质；次级物理（双马尾、侧发、脸颊发、丝带、裙片、耳、尾巴）放进重建的头发物理骨架 `ACD_CHF_PLA_Hair_NEW`（KP 骨 + Reflex3 物理记录）；下颌、上眼睑、虹膜用「绑定偏移杠杆」蒙到卡珊德拉的头部骨架上；原地追加安装到每一份副本 | 模型与材质（v3 起）：`runtime-confirmed`（用户：「比例什么的都可以了」）；双马尾 / 脸颊头发物理（v4）：`runtime-confirmed`；v8 的眼睑（常态睁开、稳定）：`runtime-confirmed`（用户 2026-10-23：「看起来可以了」）；v6 的尾巴 / 耳朵软化：`runtime-load-pass`，用户没有单独评价；对话 / 过场表情、DLC 区域：未测 |
| Karin_PicodraTech → 卡珊德拉 v1（2026-10-24） | 同一条流水线换第二个模型：每张 4096 图集一个 `ACD_Tex1` 材质，用图集自带的法线贴图（旋度测试判断 G 的约定，头发图集翻转）；34 个链根、180 根 KP 骨、107 条物理记录（外套下摆片、蝴蝶结、腰带、腿部缎带、狐耳、尾巴、胸等；耳机线 `--attach` 到双马尾）；表情参数同 v8 | `offline-accepted`（用户要求暂不做自主测试，没有安装；改过的共用脚本重建 v8 后内部文件逐个相同） |
| Karin_PicodraTech v2 → v3（2026-12-15 → 12-16） | v2：上游贴图更新转烘进 v1 的图集布局，网格 / 骨架 / 物理不动。v3：**lilToon 层** —— LOD0 里内嵌 `ACD_Tex1` 的私有副本（新 ID、自己的模板哈希），12 个 G-buffer PS（含玩家用的 instanced 4 个）换成自写 HLSL；每个 Unity 材质一类参数（卡通明暗靠把法线朝太阳弯、阴影色、matcap、边缘光、发光线 + 上行脉冲、左袜的源 UV 电路流光和抖动渐隐）；**发光拆分**（色相画进反照率 + 极小的无光照份额，在暗墓里 8 档扫描选值） | v2：`runtime-load-pass`（agent）；LT4 外观 `runtime-load-pass`（agent，白天 / 黄昏）；LT4 的左袜和暗处发光被用户实机否决、已修；v3 在墓穴和火光室内 `runtime-load-pass`（agent），白天未复看，用户未评价 |
| Karin_WatchCat v1.1（2026-12-15 → 12-16） | 配置驱动的流水线（7 页 → 12 个材质，cutout 变体）；lilToon 层同 v3，另有 rim-UV 渐变自发光（按 \|N·V\| 取 Mask0 里的渐变格）、抖动的袜子；178 根骨 / 86 条物理记录 | `runtime-load-pass`（agent：黄昏、室内、墓穴；物理只粗看、没调）；v1 没进游戏 |
| Karin_UnendingFlame v1 / v1.1（2026-12-15 → 12-16） | 同一流水线（5 页 → 8 个材质，细节法线）；没有 VRM，源 UV 从原始 Unity FBX 取；v1 的 lilToon 参数是估计值（unitypackage 同步晚到），v1.1 换成真实值；127 根骨 / 68 条物理记录；没有自发光 | v1：`runtime-load-pass`（agent：火光室内）；v1.1：`offline-accepted`，没进游戏 |

快照只对 v1.5.6 有效。**forge 的版本与布局、覆盖顺序里的 forge 名单、数据文件 ID 与 forge 索引号、表的列号、头部骨架的骨 ID 与姿势 ID
是 `build-sensitive`**；lilToon 层用到的编译容器布局、常量缓冲偏移、G-buffer 排列编号也是；拟合比例、眼睑的骨与增益、杠杆长度、物理参数、lilToon 表和发光增益是 `case-derived`（各模型）。

本作的主要贡献：

- **不论装备的整角色替换**：卡珊德拉的 VisualMaster 有一列（Outfit）装着全部装备的 MASTER 表，连随头饰变化的发型都在里面；去掉这一列，
  任何装备下都只剩身体和头。身体 LOD0 / LOD1 是卡珊德拉专属的独立数据文件，可以原地顶替；LOD2–4 是共用的女性身体，不能动。
- **每一份副本都要替换**：DLC forge（`dlc_43`、`dlc_58` 和其中的 `DataPC_ACD_Connection`）重新打包了卡珊德拉的表和容器，在主世界里压过
  `DataPC_SharedGroup_00`。v1 只改了 SharedGroup 那一份：装备还在、Karin 是品红色。
- **不重打 forge 的原地安装**：把新数据文件追加到每个持有该 ID 的 forge 末尾，改指 20 字节索引行和名字表里的大小；卸载写回原行并截断。
- **无界面驱动 AnvilToolkit 1.3.6**（AcoHarness）：补上它漏掉的奥德赛 schema、只用内联 mip 的贴图做模板、修复 XML 编译时空引用的填充字节。
- **奥德赛的 Reflex3 物理**比影 / 幻景的旧：骨架里的 `Reflex3Constraints.BinaryData` 是 `f32 3.1` + `[u8 类型][正文]` 记录；
  type 21 是 377 字节的 Physics 约束。直接写这个 blob，把 Karin 的物理链挂进卡珊德拉专属的头发骨架。
- **眼睑的增益取舍**：游戏里每一根会随眨眼转动的眼睑骨，同时还被眯眼、睁大、视线跟随、单眼扭转等 13–15 个姿势带动；
  只靠蒙皮时「常态睁开」和「完全眨眼」不能兼得。眼睑前后六轮（v4、v5、v6、v7d、v7、v8），用不对称的诊断构建和用户录像逐帧量出眼睑骨的实际角度，
  证伪了多骨抵消，最后选了低增益、稳定睁眼（[表情](FACE.md)）。
- **lilToon 层的落点**（[lilToon](LILTOON.md)）：材质模板编译成 `*_DX11` forge 里的 `CompiledMaterialTemplateContainer`（UCodeHash = MurmurHash3）；
  原版 PE 模板一驻留就崩、只被 Karin 引用的区域模板不会驻留，最后把 `ACD_Tex1` 的私有副本内嵌进 LOD0 数据文件。**玩家角色走 instanced 的 G-buffer 排列**，
  只换非 instanced 的 PS 看不到任何变化。cb0 里有时间、太阳方向、玩家位置，常量缓冲里没有场景曝光。
- **曝光安全的自发光**：G-buffer 的自发光是绝对亮度，暗处的自动曝光约为白天的 1000 倍；按白天定的无光照发光在洞穴里过曝、把曝光压低。
  拆成「色相画进反照率（受光）+ 约 3e-5 × 旧值的无光照份额」，用 `--define` 的扫描构建在暗墓里逐档截图选值。
- **配置驱动的多模型流水线**：每个模型一份 JSON（页、材质映射、ID 区段、lilToon 来源），`unitypkg_dump.py` 导出 lilToon 参数，VRM 或原始 FBX 提供源 UV。

## 核心方法

- 先用自写的 `aco_forge.py` 给全部 forge 建索引（forge 名字表里存着数据文件名，不需要文件列表就能按名字找），用 `aco_locate.py` 找出
  每个数据文件的全部副本和主世界里生效的那一份，再提取、解包成 schema XML。
- 源模型是 Karin_Original 规范化后的 blend（与本库未收录的刺客信条：影项目共用）。拟合、表情、导出脚本都是影项目脚本的奥德赛副本：
  奥德赛的原始坐标系和影的不同，拟合前把卡珊德拉的骨架 GLB 绕竖轴转 +90°，导出的 Karin LOD 再转 −90°（精确往返）。
- 网格经 AcoHarness 的 `import-glb` 写成奥德赛的顶点格式 v4；材质、纹理组、贴图从原版 XML / 贴图模板生成，放进 LOD0 的数据文件；
  表用 XML 改列再编译，编译后修补空引用的填充字节。
- 每轮只让一类改动进入实机反馈（模型与材质、物理、表情分开）。表情问题先在 Blender 里用头部骨架的原版姿势复现（`pose_preview.py`），
  看不清时做诊断构建，从用户录像里逐帧测量，再改参数。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。
游戏只装在另一台测试机上；实机证据来自用户的观察、截图和录像，以及 agent 在测试机上的截图，文档逐项写明是哪一种。
结论再按 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 分类。未测场景见 [验证与发布](VALIDATION_AND_RELEASE.md) §4。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项与硬性规矩
- [技术合同](TECHNICAL_CONTRACTS.md)：forge v28 布局、覆盖顺序与「每一份副本」（含模板驻留的收窄）、原地追加安装器、卡珊德拉的可视图与数据 ID（各模型的 ID 区段）、坐标系、网格导入、`ACD_Tex1` 材质与配置驱动材质、表与 XML 编译
- [构建流水线](BUILD_PIPELINE.md)：索引 → 提取 → 拟合 → 物理骨 → 表情 → 导出与导入 → 物理骨架 → payload → 安装，含拟合细节；源模型更新的贴图转烘、配置驱动模型、lilToon 构建
- [物理](PHYSICS.md)：Reflex3 type 21 记录、`Hair_NEW` 物理骨架重建、KP 骨朝向、各版参数与用户评价、裙片
- [表情](FACE.md)：头部骨架、绑定偏移杠杆模型、虹膜与下颌、眼睑 v4 → v8、诊断构建与录像分析、多骨抵消、最终的增益取舍
- [开发工具](DEV_TOOLING.md)：AnvilToolkit 与 AcoHarness、索引缓存、Blender 预览、测试机流程（共享桌面、启动、读档、崩溃）、录像逐帧分析、着色器工具、同步盘
- [排障手册](TROUBLESHOOTING.md)：症状 → 原因 → 处理
- [验证与发布](VALIDATION_AND_RELEASE.md)：闸门（含 lilToon 的离线与暗处实机闸门）、可重新部署的包结构（自带 Python、双 payload）、打包卫生、包之间的切换、未测场景
- [案例：Karin_Original](cases/KARIN_ORIGINAL.md)：v1 → v8 的每一轮与证据级
- [lilToon](LILTOON.md)：编译容器、私有模板副本、G-buffer 与常量缓冲合同、对照构建、lilToon → G-buffer 的翻译、抖动渐隐、源 UV 流光、发光与曝光、测试开关、离线验证
- [案例：Karin_PicodraTech](cases/KARIN_PICODRATECH.md)：换第二个模型时改了什么（材质配置、自带法线贴图、物理参数与 `--attach`）、离线核对、回归；2026-12 的 v2 贴图转烘、lilToon、v3 发光拆分
- [案例：Karin_WatchCat](cases/KARIN_WATCHCAT.md)：配置驱动流水线、rim-UV 自发光、v1 → v1.1
- [案例：Karin_UnendingFlame](cases/KARIN_UNENDINGFLAME.md)：没有 VRM 时从原始 FBX 取源 UV、估计参数被真实参数取代、类别合并
- [便携工具包](../../portable-kits/assassins-creed-odyssey/README.md)：forge / 安装 / 表 / 物理骨架 / 姿势模拟脚本、Blender 脚本、AcoHarness 源码

## 公开边界

不含源模型、游戏资源、提取出的数据文件 / XML、构建出的网格 / 贴图 / payload、发行 zip、录像或截图，也不含 AnvilToolkit、.NET、texconv、
`Odyssey.gfl` 或影项目的脚本。便携包里的脚本是项目脚本去掉本机路径后的副本；卡珊德拉的数据 ID、列号、骨 ID、姿势 ID 以及 Karin 的
增益、杠杆、物理参数是快照 / 案例值，换版本或换模型时要按当前资源重新测量。lilToon 层的着色器（`karin_gbuffer_tex1.hlsl`）、`build_lt.py`、`lt_masks.py`、`unitypkg_dump.py` 等脚本和模型配置是项目原创，但这一轮没有并进便携包；
文档里只描述做法，不收原版着色器的字节码或反汇编。
