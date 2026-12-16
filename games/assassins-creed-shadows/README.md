# 刺客信条：影（Assassin's Creed Shadows）

## 范围

这里整理 PC Steam 版《刺客信条：影》（App 3159330，BuildID 24716659，项目发行说明标的游戏内版本号 1.1.13；`ACShadows.exe`，
Anvil Pipeline，forge v42）里女主角奈绪江（Naoe）整体替换的可复用合同。主线是 2026-11-21 → 11-26 的女漂泊者（《鸣潮》校服 MMD 模型，PMX）
→ 奈绪江 v1.0 → v1.8；它建立在同一工程更早的 Karin 系列交付之上（2026-09-26 → 10-29），共用的合同一并收在这里，没有给 Karin 系列单独建案例。

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| 女漂泊者（校服）→ 奈绪江 v1.0 → v1.8 | 不论穿什么装备都是女漂泊者：Rover 的三级 LOD 原地顶替奈绪江身体 LODSelector 容器里的 LOD2–4，宿主去流式；奈绪江的脸 / 眼 / 牙、头发、眉、服装与护甲表列去掉，武器保留；4 个供体材质改写成 `ACR_Generic`；PMX 的 815 根骨精简到 255 骨以内，物理链（裙、侧飘带、发束、蝴蝶结、领结、耳坠、臂饰、胸）写进奈绪江头发物理骨架的 Reflex3 Physics v5 约束（100 个）；下颌 / 上眼睑 / 眼球用绑定偏移杠杆蒙到游戏面部骨；裙子与臀部靠蒙皮避开身体（Physics v5 没有碰撞）；新的 `DataPC_boot_patch_03.forge` 一个文件安装 | v1.0 能加载、外观与贴图正确：`runtime-load-pass`（agent 在测试 PC 上实机，2026-11-23）；v1.0 的裙子 / 辫子 / 飘带穿模：`runtime-rejected`（用户在测试 PC 上看过）；v1.2 去掉长辫、v1.3 后裙片跑停不再露出短裤：`runtime-load-pass`（agent 实机）；**v1.8 修好脸上的网点、整体发暗和嘴部暗椭圆**：`runtime-load-pass`（agent 在测试 PC 上用无损裁图量化对比，暂停菜单 + 黄昏游玩场景）；用户在原先出问题的另一台机器上复查没有记录；v1.4 的飘带、v1.7 的法线、眨眼幅度、对话口型、过场：未单独实测 |
| 前置：Karin 系列（PicodraTech → 奈绪江、UnendingFlame → 弥助、Karin_Original → 两人） | 同一套宿主 / 表 / prefetch / 材质 / 物理骨架 / 表情路线，加上弥助的过场头部替换预设、黑潮章节借用玩家视觉树的 NPC 的孪生行 | 比例（拟合 v2）、外观（合包 v1.5）、物理开始运行（状态块修复后的合包 v1.8）、眨眼（合包 v2.0）、眼球转动（合包 v2.1，幅度偏小）、弥助过场有 Karin（UF 弥助 v2.3）：`runtime-confirmed`（用户）；黑潮章节 Eamon / Nirmala 的孪生行（10-29）：`offline-accepted`，未实测 |

快照只对 BuildID 24716659 有效。**forge 布局、启动链文件、数据 ID、表的列号、骨 ID / 哈希、Reflex3 正文偏移**是 `build-sensitive`；拟合比例、
杠杆、物理参数、裙子 / 臀部的蒙皮参数是 `case-derived`（女漂泊者校服 PMX）。测试 PC 上的游戏 build 没有单独记录。

本作的主要贡献：

- **mip 的 alpha 会让抖动材质漏洞**（v1.8，本作花了三个错误版本才找到）：生成漫反射时用了 `texconv -keepcoverage 0.5`，它按一个因子缩放整级 mip 的 alpha；
  脸部图集几乎全不透明，只有底部一小块星形贴花带透明，算出的因子 < 1，于是 mip 0 完全不透明的皮肤在 mip 1–5 只剩 215 / 191 / 181 / 151 / 136。
  `ACR_Generic` 用抖动表现 alpha（`DirtheredAlpha = 1`），脸上按固定的屏幕格子漏掉 16–47 % 的像素，透出头内侧和口腔：近看是网点，越远漏得越多、
  脸越暗，嘴唇后面的口腔成了暗椭圆。去掉 `-keepcoverage` 后只有脸的漫反射变了，同一台测试 PC、同样的视角下网点消失（[技术合同](TECHNICAL_CONTRACTS.md) §9）。
- **一个新的 patch forge 接在启动链头**：`DataPC_boot_patch_03.forge` 压过链里的旧副本，不改原版文件；但数据文件只在被 prefetch 条目列出时才加载，
  任何新的跨文件引用都要改 forge 元数据里的 prefetch（缺了就是整片品红）。
- **不论装备的整体替换**：宿主是身体槽的 LODSelector（去流式后每个 LOD 描述都画容器里的网格），装备 / 头发 / 眉 / 脸的列去掉；
  过场的头部另有一张表，弥助的对话过场还会按对象身份把头换成「SimplifySkin」版本（`DialogueVisualOverridePreset`），黑潮章节的 NPC 借用玩家视觉树。
- **Reflex3 Physics v5 的两条硬规则**：每个约束集要带状态块（空的状态块让所有约束都不运行，2026-09-27 那几轮从录屏读出的物理「A/B」全是误判）；没有身体碰撞，
  裙子、飘带、辫子只能靠单侧摆角限位和蒙皮（裙子跟大腿、裙摆骨、臀部偏向骨盆、后裙片抄臀部的大腿份额）避开身体。
- **PMX 源的处理**：MMD 骨名映射到人形名、物理链按家族隔节保留以压进 255 骨、表情形态键映射到 `kuchi_A` / `blink_L/R`、高光叠层烘进底图、
  闭眼时上下眼睑都动的模型要放大上眼睑的目标（`--lid-gain`）。

## 核心方法

- 自写 `acsh_forge.py`（GFL 解码、forge v42 索引、按 ID 提取）、`acsh_locate.py`、`acsh_crawl.py`（沿 BuildTable / LODSelector 引用提取、解包、导出 XML、记引用图）；
  AnvilToolkit 1.3.6 经 AcsHarness 无界面调用（奥德赛的 AcoHarness 从它分出，奥德赛开发工具（`games/assassins-creed-odyssey/DEV_TOOLING.md`） §1）。
- 构建器 `build_mod.py` 由 JSON 配置驱动（宿主 LODSelector、替换网格、表、骨架、贴图目录、prefetch、克隆），一个 forge 可以带多个角色。
- Blender 5.0.1 上：PMX 准备（`prep_rover_pmx.py`）→ 图集 → 拟合（`fit_karin.py`）→ 表情（`face_rig.py`）→ 裙子与身体的蒙皮链 → 导出三级 LOD → `import-glb` →
  物理骨架（`make_phys_skel.py`）→ 贴图（`build_textures.py`）→ forge → 发行包。拟合、表情、导出脚本的奥德赛副本在
  [奥德赛便携包](../../portable-kits/assassins-creed-odyssey/README.md) 里（KP 骨朝向和材质配置不同），本作独有的 PMX / 蒙皮脚本不在本库。
- 每轮只让一类改动进入实机反馈；穿模先在 Blender 里用姿势集量「多少顶点进了身体、进了多深」，再改蒙皮或限位。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。
游戏装在另一台测试 PC 上：实机证据来自 agent 在测试 PC 上的截图 / 无损裁图、用户在测试 PC 或自己另一台机器上的截图、录像和描述，文档逐项写明是哪一种；
`runtime-confirmed` 只用于用户确认过的场景。结论再按 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 分类。
未测场景见 [验证与发布](VALIDATION_AND_RELEASE.md) §5。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项与硬性规矩
- [技术合同](TECHNICAL_CONTRACTS.md)：版本与工具、forge v42 与 patch_03、prefetch、奈绪江的可视图与数据 ID、宿主 LODSelector、坐标系、网格导入、`ACR_Generic` 材质、贴图与 mip alpha、Reflex3 Physics v5、表情、过场与借用视觉树的 NPC
- [构建流水线](BUILD_PIPELINE.md)：PMX 准备 → 图集 → 拟合 → 表情 → 裙子 / 臀部 / 头发的蒙皮链 → 导出与导入 → 物理骨架 → 贴图 → forge → 发行包，含离线姿势检查
- [排障手册](TROUBLESHOOTING.md)：症状 → 原因 → 处理（脸部网点一节列出全部被否定的假设）
- [验证与发布](VALIDATION_AND_RELEASE.md)：离线闸门、测试 PC 上的实机做法、发行包结构、同步盘的尾部损坏、证据分层与未测场景
- [案例：女漂泊者（校服）→ 奈绪江](cases/ROVER_NAOE.md)：v1.0 → v1.8 的每一轮与证据级

相关：同一个源模型在鬼武者里的案例 女漂泊者替换宫本武藏（`games/onimusha-way-of-the-sword/cases/MUSASHI_ROVER_SCHOOL.md`）；
Anvil 的其它作品 奥德赛（`games/assassins-creed-odyssey/README.md`）、大革命（`games/assassins-creed-unity/README.md`）、枭雄（`games/assassins-creed-syndicate/README.md`）；
贴图编码陷阱的跨作汇总 [lilToon 跨引擎](../../references/LILTOON_ACROSS_ENGINES.md) §4。

## 许可

- 源模型：《鸣潮》女漂泊者（school suit）1.05 MMD 模型（绑骨修模版），作者署名和完整条款见模型自带的使用说明。条款禁止：任何形式的再分发（改不改都不行）、
  商用及任何涉及金钱交易的使用、R18（色情、血腥、暴力……）/ 政治 / 宗教 / 违法用途、侮辱他人、冒充作者；允许改造，但不能改成别的角色或把部件移植到别的模型；
  最终版权归《鸣潮》的开发商。
- 因此带这个模型的 forge 和发行包只给用户自己的机器用，不公开发布。项目发行 README 的授权一节只要求再分发时遵守原模型条款，而条款本身不允许再分发；
  写新包的说明时要直接写明不可再分发。
  在以战斗为主的游戏里使用是否落入条款的「血腥、暴力」用途，由使用者自行判断，本库不下结论。
- Karin 系列各模型的许可见各自的来源，本目录不涉及它们的资产。

## 公开边界

不含源模型、游戏资源、提取出的数据文件 / XML、引用图与索引、构建出的网格 / 贴图 / 物理骨架 / forge、发行 zip、录像或截图，也不含 AnvilToolkit、
.NET、texconv、`Shadows.gfl`、mmd_tools 或项目脚本（本轮只有文档）。奈绪江的数据 ID、列号、骨哈希、Reflex3 偏移，以及拟合比例、杠杆、物理参数、
蒙皮参数是快照 / 案例值，换版本或换模型时要按当前资源重新测量。测试 PC 的机器名、远程控制工具的设备号、账号都不在这里。
