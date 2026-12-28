# 恋活（Koikatsu / KK）

## 范围

这里整理 PC 版《恋活》（日版本体 + 中文整合包，Unity 5.6.2f1，BepInEx 5.4.22 + Sideloader）里，把 VRChat 向的 Karin 模型做成
**KK 人物卡 + 配套 zipmod** 的可复用方法。来源是 2026-12-18 → 12-28 的一个项目：三套服装（Karin_WatchCat / UnendingFlame / 樱花之舞），
共用一个第三方 headmod，衣服、头发、配饰跑原版 lilToon。

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| lilToon 移植（2026-12-18） | lilToon 2.4.1 的 BRP 着色器打 4 处补丁，在 Unity 5.6 编译；按材质集裁功能，把每个着色器程序压到 32 个贴图参数以内；Pass 着色器按 mod 加命名空间；配饰放 10 层 | `runtime-load-pass`（agent 在测试机的 Maker 里用耳机测试件逐项对照：卡通阴影、法线、自发光、动画） |
| 三张卡 v1.0.0（2026-12-19） | 从 Optimized FBX + unitypackage 自动构建：分段仿射重定向到 KK 的 T 姿态抓取、还原原始 UV0、推出身体、从 KK 皮肤搬权重、KMT 工程里建 prefab 打 bundle | `runtime-rejected`：用户在游戏场景里看到腰和脚拉出长条、露脚趾、裆部露皮（Maker 里没有暴露） |
| v1.0.1 / v1.0.2（2026-12-21） | 衣服只绑原版骨（uncensor 身体的额外骨并到原版祖先）；身体遮罩（上衣走原生 `OverBodyMask`，其他槽走 KK_ChaAlphaMask）；WatchCat 的闭口鞋不贴身（`noFit`），袜子用 `fitBlend` 过渡 | `runtime-load-pass`（agent 在 Maker 里用随机身体和 Default Body F 两具身体看过三张卡）；用户还没有在游戏里复查 |
| **v1.0.3**（2026-12-23） | 搬权重时按源模型的左右约束（脚一分开两脚之间拉出横板的根因）；半透明袜子的渲染队列排到 KK 皮肤之后 | `runtime-load-pass`（agent 在 CharaStudio 里同场景、同姿势、同机位做了 13 组前后对照）；Maker 和正式游戏里没看过 |
| v1.0.4（2026-12-28） | 挂在腰上的部件（尾巴、腰包、蝴蝶结、垂带、腰带挂件）改用全身缩放，不再跟 Hips 段的体型缩放；尾巴另带上 `a_n_waist` 的体型滑条 | `offline-accepted`（尾巴包围盒和粗细与同一具身体上的第三方 PicodraTech 尾巴相差 2% 以内；Blender 前后对照；三项离线检查通过）；CharaStudio、Maker、游戏里都没看过 |
| CharaStudio 拍照 / 短片（2026-12-23） | 自写 BepInEx 插件 `CcStudioCtl`：读请求文件执行命令（加角色、换地图、动作、相机、灯、超采样截图、定步长逐帧录制），全程不碰桌面 | 工具本身 `runtime-load-pass`（agent 用它拍了 11 张照片、3 段短片和 v1.0.3 的前后对照）；成片的观感用户没有单独评价 |

快照：`Koikatu.exe` / `CharaStudio.exe` 文件版本 5.6.2.10654012（BepInEx 日志里构建日期 2019-05-15），中文整合包，DLC `add01`–`add56`、
`studio00`–`studio10`，约 4,800 个 zipmod。插件版本见[技术合同](TECHNICAL_CONTRACTS.md) §1。**插件版本、整合包里的 UncensorSelector 设置、
地图号和动作号是 `build-sensitive`**；Unity 5.6 的限制（32 个贴图参数、没有内联采样器）是引擎版本决定的；拟合边距、遮罩阈值、物理参数是
`case-derived`（三套 Karin 服装）。

本作的主要贡献：

- **原版 lilToon 能直接跑**：KK 是 Unity 5.6、线性色彩空间、前向渲染，不必像 RE / UE3 / Source 那样拿别的着色器去近似；但「编译通过」
  和「游戏里真的在跑 lilToon」之间隔着两个坑：32 个贴图参数上限（超了就整个退回 Fallback `Unlit/Texture`，看着像对了）和配饰的层
  （[着色器与 lilToon](SHADERS_AND_LILTOON.md)）。
- **衣服只能绑原版骨**：KK 按骨名把衣服重绑到身体上，身体上没有的骨在运行时变成 null，顶点被拉向世界原点；Maker 里抓到的身体恰好带着
  这些骨时完全看不出来（[技术合同](TECHNICAL_CONTRACTS.md) §4）。
- **搬权重不能跨左右**：从「离顶点最近的身体点」搬权重，并脚站的模型两只鞋内侧离中线不到 1 cm，最近点落到另一条腿上；Maker 默认并脚，
  一直没暴露。按源模型自己的左右约束搬，并在构建和打包后各查一次跨侧三角形（[构建流水线](BUILD_PIPELINE.md) §6）。这条和引擎无关，
  任何「从目标身体搬权重」的项目都适用。
- **局部体型映射不能给挂件用**：分段重定向的每一段量的是身体的局部形状。KK 的腰和源模型差不多宽、整体却高 1.36 倍，Hips 段于是宽 0.84、
  高 1.46、深 0.99；贴身衣服之后会被推到身上，看不出来，挂在腰上的尾巴、腰包、蝴蝶结却被压窄压扁、竖着拉长。挂件改用全身缩放，并拿同一具身体上
  的第三方参照量尺寸（[构建流水线](BUILD_PIPELINE.md) §2）。
- **身体遮罩代替继续外推衣服**：换一具 uncensor 身体，皮肤会从紧身衣、鞋头里顶出来；在身体 UV 上把盖住的区域隐藏
  （[技术合同](TECHNICAL_CONTRACTS.md) §6）。
- **透明材质要排在 KK 皮肤之后**：KK 皮肤队列 2350，VRChat 的身体是 2000；沿用原件队列的半透明袜子先画、写深度，把后画的皮肤挡掉，
  透过袜子看到场景（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §6）。
- **不碰桌面的验证**：Maker 用 OpenKK 的桥接插件（MCP / 命令行），CharaStudio 用自写插件；截图、读存卡、换地图、录短片都经请求文件
  （[验证与发布](VALIDATION_AND_RELEASE.md)、[CharaStudio](STUDIO.md)）。

## 核心方法

- 头用第三方 headmod（本项目由用户决定沿用 `[Ashu]Karin`），脸和身体皮肤用 KK 原生材质；lilToon 只用在头发、配饰和衣服上。
- 一个角色一份 JSON 配置，一条命令 `build_char.py chars/<名>.json --unity --pack` 出 zipmod：Blender 导出部件 → unitypackage 导出源网格、
  渲染器表、lilToon 材质 → 重定向到 KK 的 T 姿态抓取 → 还原 UV0 → 推出身体 → 搬权重 → spec → Unity 5.6（KMT 工程）建 prefab、打 bundle
  → 三项离线检查 → 打 zipmod；`card_edit.py` 出卡（[构建流水线](BUILD_PIPELINE.md)）。
- 每轮先离线（贴图参数计数、骨名白名单、跨侧三角形），再在测试机的 Maker / CharaStudio 里看；Maker 里至少换两具身体。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。游戏只装在另一台测试机上；
Maker、CharaStudio 里的截图由 agent 经插件拍、自己看，记为 `runtime-load-pass` 并写明场景；`runtime-confirmed` 只用于用户确认的项目
（本项目到 2026-12-23 还没有）。结论再按 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 分类。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项、硬性规矩、被否定的旧结论
- [技术合同](TECHNICAL_CONTRACTS.md)：版本与插件、卡和类别号、zipmod / 清单 CSV、骨骼与植骨、衣服 prefab、身体遮罩与鞋槽、渲染队列、头模、OpenKK 能用什么
- [构建流水线](BUILD_PIPELINE.md)：`build_char.py` 的步骤、配置键、T 姿态抓取、UV0 还原、推出与贴身、权重搬运、手持道具、离线检查、出卡
- [着色器与 lilToon](SHADERS_AND_LILTOON.md)：4 处编译补丁、32 个贴图参数、UsePass 按名字解析、10 层、不支持的变体、渲染队列、脸和皮肤为什么用原生
- [CharaStudio](STUDIO.md)：`CcStudioCtl` 插件的命令、拍照与录制经验、室内 / 室外鞋
- [排障手册](TROUBLESHOOTING.md)：症状 → 原因 → 处理
- [验证与发布](VALIDATION_AND_RELEASE.md)：离线闸门、测试机上的 Maker 与 Studio、换身体测试、共享桌面、交付物
- [案例：Karin WatchCat / UnendingFlame / 樱花之舞](cases/KARIN_WATCHCAT_UF_SAKURA.md)：v1.0.0 → v1.0.3 的版本轨迹与每轮证据

跨作参考：[lilToon 跨引擎](../../references/LILTOON_ACROSS_ENGINES.md)、[测试与打包卫生](../../references/TESTING_AND_PACKAGING_HYGIENE.md)。
便携脚本：`portable-kits/koikatsu/`。

## 公开边界

本目录只有文档：不含游戏文件、整合包、源模型、unitypackage、提取出的网格 / 贴图、构建出的 bundle / zipmod、人物卡、截图或录像，
也不含第三方 mod（`[Ashu]Karin` 等）的任何内容。lilToon 要从上游获取（MIT）；OpenKK-AI-Port 是 GPL-3.0，本库只写我们怎么用它，
不复制它的代码。哈希、插件版本、地图号、调参数值都是快照 / 案例值，换整合包或换模型时要重新测量。
