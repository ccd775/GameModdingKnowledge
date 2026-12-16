# 刺客信条4 黑旗 记忆重置（Black Flag Resynced）

## 范围

这里整理 Steam《Assassin's Creed IV Black Flag Resynced》（App `3751950`）里，把 Karin 做成 Duncan Walpole 服装替换的
完整项目。参考 Kamzik123 的 Carl Johnson Playable 1.0，2026-07-22 开工，到 2026-09-06 用户确认 1.6.1 为止：

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| Karin Playable 1.0（Candidate R） | 独立 `patch_02`：两个反转绕序的 Mesh、2048 sRGB diffuse、平坦 `BC5_SNORM` 法线；参考 Material 和 specular 原样 | `runtime-load-pass`：agent 实机截图 8 项正常（Animus、夜间实战、走动、同步、跳跃、转镜头、重启读档）；9 项未测，以私用版发布 |
| Karin Playable 1.1（Candidate W） | 骨盆 / 大腿按骨轴拟合；纯 diffuse 的 8×8 优先级图集 | 实机定向观察：骨盆、短裤和纯 diffuse 方向成立；同时发现鞋底入地和接触阴影过重 |
| 几何修正 X–AI（未单独发布） | 按参考 mod 的鞋底接触面贴地、单 primitive、Mesh1 不投影、屈腿袜子修补、抬头抬领 | 鞋底高度经用户确认（Y）；X、Y 被否；后续几何随 1.5 起各版继承 |
| 1.5–1.6.0（AJ–AX） | 去掉 Edward 的原生牙齿 / 口腔：十个版本试了空目标、退化 LOD、全头、头部主表、叶子、共享表；同时修胸部、乳头、阴影、腰带。BuildID `24424450` 起改为向 boot 追加改指向 | 口腔方面全部 `runtime-rejected`（AV 眼睛跑到胸前，AX 使 NPC 头部消失） |
| Karin Playable 1.6.1（Candidate AY） | BuildID `24833802`：恢复共享 NPC 头部行；只把 Karin 服装里控制原生口腔的 `Active` Bool 从 1 改为 0，眼睛、骨骼、权重、贴图都不动 | `runtime-confirmed`：用户 2026-09-06 确认最后修复实机没有问题；全动作、全地图没有逐项测 |

1.0 到 AJ 在 BuildID `24326718` 上做，AK 到 AX 在 `24424450`，AY 在 `24833802`（[格式研究](FORMAT_RESEARCH.md) §1）。
资源 ID、偏移、TOC 行号是 `build-sensitive`，只对这三个 build 有效；顶点数、阈值、位移量是 `case-derived`。

本作的要点：

- **Forge v50 容器**：参考 `patch_02` 是 field 4 的 raw LZ4（BMS0 TOC 模式、BMS1 default 模式）；当前 boot 的原生条目是 BMS v3、
  field 8、Oodle Mermaid level 7。便携包带一个只读提取器和一个只换点名资源的 patch 重建器。
- **compact Mesh**：关节是 16 位全局索引，直接指向 759 项 MeshBone 表，没有骨调色板；326 个 CRC 匹配槽写当前 Skeleton 的
  inverse bind，其余 433 个槽保留模板。**三角形正面约定与 glTF 相反**，不反转就整片发黑。**只能单 primitive**：游戏不按
  `min_index` 当基顶点。
- **贴图**：diffuse 要 `-srgbi -srgbo`；法线 / specular 是有符号 `BC5_SNORM`；源的切线空间法线与 BFR 切线基不兼容，最终用平坦法线。
- **Material 字段**：阴影相关 flag 的位置从 EXE 的描述符例程读出，不靠 AnvilToolkit 猜。
- **部署**：游戏 8 月更新后，旧参考派生的独立 `patch_02` 启动即崩，改为按原生压缩参数向 boot（必要时连同 patch_01）的已有行追加
  改指向，带完整的事务、回滚和中断恢复。
- **隐藏原生部件**：参考 mod 自己在服装可见性规则里启用了 Edward 原生口腔。正确的改法是改服装实例的属性覆盖；改共享表会让
  NPC 丢头，置空头部主表会让眼睛跑位。

## 核心方法

- 先把参考 mod 逐资源拆开：哪两个 Mesh、哪个 Material、哪三张贴图、哪些 BuildTable，再让 Karin 在同一个绑定图里替换内容，
  不新增资源 ID。
- 每个候选只改一类东西，并有相对上一候选的字节级差异闸门；离线全绿只到 `offline-accepted`，安装通过只说明文件完整。
- 先做单变量对照再下结论：黑面靠纯品红对照定位到绕序，斑驳靠法线强度对照定位到切线基。
- 部署从「装文件」变成「事务」：先追加、`fsync`、读回，再改 TOC 行；失败就恢复行并截断；每一步都有精确的回滚点。
- 后期的实机测试全部由用户手动做，脚本不启动、不操作游戏。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。
1.0 的 8 项是 agent 实机截图；之后的实机证据主要来自用户的手动测试和截图，多数版本只记录了失败点。1.6.1 的确认范围以用户那次
实机为准，不外推到没报告的动作和地图。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项与硬性规矩
- [工具链](TOOLCHAIN.md)：工具版本与边界、便携脚本、项目脚本职责、实机输入桥
- [格式研究](FORMAT_RESEARCH.md)：build 指纹、Forge v50 与当前 boot、compact Mesh、MeshBone、TextureMap、Material 字段、
  BuildTable 与可见性、原生口腔 / 头部资源一览
- [角色替换](CHARACTER_REPLACEMENT.md)：输入锁定、参考资源、源审计、贴图与材质、拟合与绑定、资源编译、隐藏原生部件、打包、安装与实机
- [排障手册](TROUBLESHOOTING.md)：症状定位表与被证伪的假设
- [案例：Karin × Duncan](cases/KARIN_DUNCAN.md)：R 到 AY 的版本轨迹、每版交给用户的检查项、未解决项
- [便携包](../../portable-kits/assassins-creed-black-flag/README.md)：Forge v50 提取与 patch 重建的命令

## 公开边界

本目录只有文档，不含源模型、参考 mod、游戏资源、提取出的文件或发布包。构建、校验、安装脚本和报告留在私有项目工作区，
这里只记录脚本职责、方法、结论和被否的假设；便携包只带 Forge v50 提取和 patch 重建两个脚本，不是通用的模型转换器。
新角色要按这里的 Mesh / 骨骼合同自己写制作和编译脚本。
