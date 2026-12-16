# Hitman: World of Assassination（杀手：暗杀世界）

## 范围

这里整理 Steam《HITMAN World of Assassination》（App `1659040`，安装目录 `HITMAN 3`）的角色替换方法，
来自 2026-07-22 的一项交付：

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| Karin Signature Suit 0.1.0 | 用 `karin_D7-E4-04` 替换 Agent 47 的默认西装 Signature Suit（不覆盖任务伪装）；SMF 源 Mod，manifest ID `DroyLouo.KarinD7E404` | `runtime-load-pass`：在 Dartmoor 的 `Death in the Family` 关卡选用 Signature Suit，Karin 模型、六槽贴图、站立、前进、蹲伏、拔手枪与瞄准都能运行；连续约 95 分钟后正常退出，没有新增 dump / WER。另两次运行覆盖主菜单和 Dubai 内容加载。运行由验证流程记录，没有用户验收的记录 |

游戏版本 3.270.1（`HITMAN3.exe` 3.270.1.0；部署前的 packagedefinition 对应 Steam build `23678892`）。
资源 ID、骨数、尺寸和字段值都是这个版本下的 `build-sensitive` 或 `case-derived` 快照。

0.1.0 是基础加载和基础动作的稳定测试包，不是 1.0：长发没有二级物理，瞄准时会多挡左侧视野，
翻越、ragdoll、跨地图 LOD 等都没测（[案例](cases/SIGNATURE_SUIT.md) §4）。

## 本作要点

- **weighted PRIM 只能借载体重建。** 47 的可动画身体是 weighted PRIM。Glacier 2 Blender 插件能读不能写，
  可行的路线是 RPKG Tool 2.34 的 GLB 重建：从载体 PRIM 导出 GLB，替换几何后按原名重建，
  容器和骨骼数据沿用载体。
- **骨架沿用参考 Mod 的女性载体。** 最终骨架是参考包可见载体的 235 关节女性骨架，头 / 身体碰撞也沿用它。
  早期以 47 的 S3 骨架为最终骨架的计划已放弃。源骨名与目标骨名没有一个相同，做的是完整重定向。
- **实体层按当前游戏重写。** 参考包是旧式 `chunk0patch1.rpkg`，资源依赖都还在，但实体层指向旧 TBLU；
  最终用针对当前 Signature Suit TEMP/TBLU 的 QuickEntity 补丁。
- **材质 ID 是依赖下标。** PRIM 的 raw material ID `1..6` 是依赖表下标（0 是 BORG），对应 MATI 和纹理组
  `x0..x5`，不是哈希尾号 `x1..x6`。
- **贴图尺寸跟随载体。** 图集升到 4096 的两版在游戏里分别于 71 秒和 36 秒崩溃；退回载体原生的
  2048 / 12 mip 后稳定。
- **SMF 已经负责 packagedefinition。** 参考 Mod 要求的 Package Definition Patcher / XTEA 不用装。参考 Mod 的
  前置说明不等于当前安装缺东西，先确认实际的加载框架是否已经做了同一件事。

## 核心方法

- 先审计参考包：每个文件替换了当前游戏的哪个资源、为什么要存在。按资源哈希和依赖判断，不看文件名猜。
- 源模型以 `.blend` 为准，导出前烘焙确定的形态键状态，再完整重定向到载体骨架。
- 六槽 GLB 只重建一次 PRIM，再和 BORG 一起打包回读，按骨名比较。
- 贴图按六槽图集重建 TEXT/TEXD，尺寸、mip 和 meta 与载体一致。
- 只通过 SMF 部署，不直接改游戏原包；部署前后各跑一次预检，部署后独立解包生成的 patch300 核对。
- 实机在一个明确的关卡里测，记录地图、服装、动作、运行时长和没覆盖的矩阵。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` /
`runtime-confirmed`。「能进游戏」只证明加载路径；比例、透明边缘、动作和视野遮挡要分别记录。
没有目标游戏安装或对应资源时，只能发布格式研究和源模型审计，不能说替换已完成。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项与硬性规矩
- [工具链](TOOLCHAIN.md)：固定版本、项目目录、脚本职责、构建顺序
- [角色替换](CHARACTER_REPLACEMENT.md)：资源表与实体补丁、源模型、骨架与坐标轴、六槽 GLB 与 PRIM、
  TEXT/TEXD、SMF 部署与回滚、部署后核对、实机矩阵
- [排障手册](TROUBLESHOOTING.md)：症状定位表与已被否定的做法
- [案例：Signature Suit](cases/SIGNATURE_SUIT.md)：方案与版本轨迹、运行记录、未解决项
- 便携包：[杀手 WOA 便携包](../../portable-kits/hitman-world-of-assassination/README.md)（PRIM GLB 校验、回环比较、六槽 TEXT/TEXD 重建）
- 跨作：[核心流程](../../references/CORE_WORKFLOW.md)

## 公开边界

本目录只有文档，不含源模型、参考 Mod、游戏资源、提取出的文件或发布包。项目目录 `Mods/Hitman3/`
（`docs/`、`work/`、`dist/`）不随本库分发；三个校验 / 重建脚本已进便携包，其余脚本这里只记录职责。
