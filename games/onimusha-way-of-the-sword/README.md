# Onimusha: Way of the Sword

## 范围

这里整理《鬼武者：新生》（Onimusha: Way of the Sword，RE Engine）主角替换的可复用
合同，来自 Karin PicodraTech 替换宫本武藏 `ch001_00` 的长线项目（Demo v1.0 → 正式版
v1.11.0）。所有具体后缀号、骨数、偏移和参数都是 `build-sensitive` 或 `case-derived`
快照，只对文中注明的 build 有效。

与 RE4R 目录的关系：同为 RE Engine，Mesh/MDF/TEX/PAK 的**方法**相通，但本作的资源
版本号、MDF51 头部布局、chain2 版本和加载路线都不同，**不能直接套用 RE4R 的常量**。
本作独有的主要贡献是 **chain2 v17 次级物理的完整读写与调参方法**。

## 状态（build `24769601`）

- Karin PicodraTech v1.11.0：几何与次级物理 `runtime-confirmed`（用户实机）。
- 女漂泊者 v0.1.0（2026-12-12）：普通形态待机、跑步 `runtime-load-pass`（agent 本机）；合掌时两手
  交错 `runtime-rejected`（用户截图）；鬼形态、战斗、过场未测。
- Ramune（2026-12-12/13）：SilkKitsune 与 VRM 的 v0.1.0 普通形态 `runtime-load-pass`（agent 本机，
  含脸的 FACS 表情、LilToonRE 私有母材质、御守屏蔽）；v0.1.1 的末节指骨修复 `offline-accepted`；
  VRM v0.1.2 的发光强度 `runtime-confirmed`（用户实机）；自身骨架版 OwnSkeleton v0.1.0
  `offline-accepted`，未运行；鬼形态从未在游戏里看到。

## 核心方法

- 先反推当前 build 的资源版本号（Mesh/GPUC 后缀由 PAK TOC 的 murmur3 对反推），
  再决定工具适配层，不要让旧插件按相近版本近似。
- 骨绑定**按名字**，不按索引：Mesh 加权骨只要在目标运行时骨架里同名存在且 rest 一致
  即可，骨序和骨数差异不影响。这条推翻了早期「必须复刻原生骨序」的硬约束。
- **比例由动画骨架 `ch001_00_90.fbxskel.7` 决定，Mesh 骨表只是逆绑定**；只改 Mesh rest
  会被 fbxskel 抵消。有两条已在实机跑过的路线：
  - Karin（v1.11.0，fbxskel 不改）：一次全局相似变换，加上局部方向修复；手臂、腿用
    原生 rest 闭包的 hybrid 方案。
  - 女漂泊者（v0.1.0，2026-12-12）：改写 fbxskel 的平移，换成源模型的骨长，方向和
    关节坐标系保持原生，几何烘进新 rest；她的比例因此保留下来。
  选哪条、怎么推广到其它 RE 作品，见
  [RE Engine 骨架比例](../../references/RE_ENGINE_SKELETON_PROPORTIONS.md)。
- chain2 的静止指向必须从 mesh 几何逐节点反算，不能沿用供体四元数；`angleLimitDir`
  表达在**父骨坐标系**。
- 调物理参数前先逐字段 diff：**从原生出发、只改已证明必须改的**；跨链族搬运档位是本
  项目三次返工的共同原因。
- 生产构建器一旦冻结就不再改，能力扩展走**运行时注入的版本化 runner**；每个发行版
  有自己的打包器，旧打包器保持冻结以维持旧版可复现。
- 脸可以保留原生 FACS blend shape 段、把源表情写进去（RE Mesh Editor 读写不了这一段，需要
  自写编解码器）；带这一段的脸 Mesh **至少 3 个 LOD**，否则整张纯黑。见技术合同 §8。
- 私有母材质（lilToon 层、自发光）按游戏实际请求的后缀发（本 build `.mmtr.260605155`），补丁容器
  原位放回并重写每个容器的缓存键。见技术合同 §9。
- 散装加载要显式打开：REFramework nightly `01470` 默认关闭；后缀、要屏蔽的原生部件都用
  REFramework 的已访问文件日志确认。见验证与发布 §1。

## RE Engine 跨作参考

MHWs（`games/monster-hunter-wilds/`）在另一个 build 上观察到相同的加载器依赖：旧
REFramework 找不到 `sha3_rsa_code_start` 时未加密 PAK 被忽略，没有 `LooseTextureLoader`
时散装贴图会让装备构建挂起、标题前黑屏；更新 REFramework 后散装贴图正常。另见其
「隐藏部位保留引擎挂点骨」与「NullNRRO 粗糙度 0.5」两条。

## 证据纪律

沿用本库的 `reference-inferred` / `offline-accepted` / `runtime-load-pass` /
`runtime-rejected` / `runtime-confirmed` 五级。本项目的特别教训：**离线闸门全绿与实机
通过是两件事**，v1.4–v1.6 都是离线全绿、实机拒绝。发行包内的运行时状态必须逐项分层
写明哪一项是实机确认、哪一项只是离线验证并随包发出。

## 阅读入口

- [技术合同](TECHNICAL_CONTRACTS.md)：资源版本、槽位、骨骼与网格导出合同，面部 blend shape 段，
  母材质后缀与 lilToon 移植
- [骨骼与几何](RIG_AND_GEOMETRY.md)：hybrid 闭包、方向重定向、末节指骨、地面接触
- [chain2 次级物理](CHAIN2_PHYSICS.md)：v17 格式、字段语义、调参方法
- [验证与发布](VALIDATION_AND_RELEASE.md)：加载路线、闸门、打包器血统、确定性、本机实机测试纪律、
  Fluffy 打包
- [排障手册](TROUBLESHOOTING.md)：症状导向的定位表与已被证伪的捷径
- [案例：Karin PicodraTech 替换宫本武藏](cases/MUSASHI_KARIN_PICODRATECH.md)
- [案例：女漂泊者（校服，自发光）替换宫本武藏](cases/MUSASHI_ROVER_SCHOOL.md)：改写 fbxskel
  保留源比例、MMD 贴花抬升、全身自发光母材质
- [案例：Ramune（SilkKitsune 和服 / VRM 外观）替换宫本武藏](cases/RAMUNE_SILKKITSUNE.md)：
  放弃 avatar 优化器、FACS blend shape 写入与 3 LOD 脸、LilToonRE 移植、自写 GLB 读取、屏蔽原生
  御守、自身骨架版、本机测试纪律与 Fluffy 打包
- 跨作：[RE Engine 骨架比例与运行时 base pose](../../references/RE_ENGINE_SKELETON_PROPORTIONS.md)

## 公开边界

本目录只有文档。不含模型、纹理、参考 Mod、游戏 PAK、提取出的原生资源或发布包；
构建脚本留在项目目录内，这里只记录方法、结论和被拒绝的假设。
