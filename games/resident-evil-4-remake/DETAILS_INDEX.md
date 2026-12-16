# 详细索引

本目录是本工作区 RE4R mod 任务的共享入口。流程是通用的；所有 build `22377325` 的具体值都是案例快照，
不把任何项目的路线、版本、骨数、哈希、变换、材质名或调参值当成通用常量。内容分三层：

1. **共享合同**：怎么取证、构建、验证和打包。
2. **项目记录**：单个 mod 的当前状态，以项目为准。
3. **案例**：已完成或长期项目留下的教训和被否定的假设。

阅读顺序见 [AGENTS.md](AGENTS.md)，维护规则见其中「报告与维护口径」。

## 文件一览

| 文件 | 内容 |
| --- | --- |
| [README.md](README.md) | 交付总览、本作要点、核心方法 |
| [AGENTS.md](AGENTS.md) | 接手前核对项、硬性规矩、报告与维护口径 |
| [AGENT_CHECKLIST.md](AGENT_CHECKLIST.md) | 从摸底到交接的按阶段核对清单 |
| [EVIDENCE_AND_AUTHORITY.md](EVIDENCE_AND_AUTHORITY.md) | 证据等级的判定条件、结论分类、以谁为准、取代关系、实机反馈怎么记 |
| [CHARACTER_REPLACEMENT_SOP.md](CHARACTER_REPLACEMENT_SOP.md) | 端到端、按闸门推进的长期角色替换流程 |
| [TECHNICAL_CONTRACTS.md](TECHNICAL_CONTRACTS.md) | 读取方、Mesh、骨架、MDF / TEX（含记录系统血迹、私有母材质补丁、Unity 源材质审计）、Chain、PFB / JCNS、骨架、Wwise 语音别名的合同 |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | 按症状定位故障，以及已被证伪的捷径 |
| [VALIDATION_AND_RELEASE.md](VALIDATION_AND_RELEASE.md) | 离线验收闸门、确定性打包、部署和实机测试矩阵 |
| [TOOLCHAIN.md](TOOLCHAIN.md) | 工具版本、项目脚本分工和推荐调用顺序 |
| [cases/ASHLEY_KARIN_Y.md](cases/ASHLEY_KARIN_Y.md) | Karin Y 替换 Ashley：卡加载的运行时隔离、袖子物理 |
| [cases/LUIS_KARIN_RIPTIDE.md](cases/LUIS_KARIN_RIPTIDE.md) | Karin Riptide 替换 Luis：源保存状态、物理、挂件 |
| [cases/LUIS_KARIN_WASAKURA.md](cases/LUIS_KARIN_WASAKURA.md) | Karin Wasakura 替换 Luis（实机验收）：UV 流、碰撞体单位、源比例、触地、镜像裙片隔离 |
| [cases/MERCHANT_KARIN_CLOTH04.md](cases/MERCHANT_KARIN_CLOTH04.md) | Karin Cloth04 替换 Merchant：绑定空间、材质、触地 |
| [cases/MERCHANT_KARIN_DR03.md](cases/MERCHANT_KARIN_DR03.md) | Karin DR03 替换 Merchant：只在运行时出现的 Chain 问题和分支静态回退 |
| [cases/MERCHANT_KARIN_CHROME.md](cases/MERCHANT_KARIN_CHROME.md) | Karin Chrome 替换 Merchant：未绑定材质、自发光、刚性地面修正 |
| [cases/ADA_KARIN_NYAKO.md](cases/ADA_KARIN_NYAKO.md) | Karin Nyako 替换 Ada：PFB 资源表与 RSZ 两层绑定、源意图、袖子坐标系、部署证明、Chain 末端、平底鞋底接触坐标系 |
| [cases/KRAUSER_KARIN_SSF.md](cases/KRAUSER_KARIN_SSF.md) | Karin SSF 替换 Krauser：分阶段的加载 / 比例 / 崩溃诊断、材质查找推进、只靠 MDF 的假闭合、Mesh 隐藏兼容子网格、后期 Figure / 事件路线归属 |
| [cases/LEON_KARIN_UMBRELLA.md](cases/LEON_KARIN_UMBRELLA.md) | Karin Umbrella 替换 Leon：动画 rest 与比例分开、手指枢轴、刚性壳、头发和鞋的保存形状、Chain 坐标系、固定带权根、尾巴分段密度 |
| [cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md](cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md) | WatchCat / PicodraTech 在 Leon 和 Ada 上的 lilToon 着色层（2026-12-09/10）：私有母材质补丁、逐材质层贴图、抖动半透明与 `PS_ShadowCast` 预通道、Unity 源金属度审计、texconv 的 mip / sRGB 陷阱、继承来的罗纹细节 |
| [cases/LEON_KARIN_Y.md](cases/LEON_KARIN_Y.md) | Karin_Y 替换 Leon 的原生受击血迹（2026-12-08）：记录系统 UV2、PFB `RecordSys_rtt` 按材质名绑定（`runtime-confirmed`）、褪色间隔、头发的限制、早先换母材质为什么变暗 |
| [cases/BLOOD_REFURBISH_BATCH.md](cases/BLOOD_REFURBISH_BATCH.md) | 八个 Leon / Ada 替换包的血迹翻新（2026-12-08，`offline-accepted`）：三类包、母材质转换、VRC 贴图重打包、重叠的 UV2、按顺序修补 PAK |
| [cases/KARIN_RETARGET_ROUND_2026-12-12.md](cases/KARIN_RETARGET_ROUND_2026-12-12.md) | 骨架重定向推广到 WatchCat / PicodraTech Leon r2、SSF Krauser r12、PicodraTech Ada r5（2026-12-12，`offline-accepted`）：包里缺运行时骨架、cha0 骨盆补丁影响其他角色与私有副本重定向、自身比例 FBXSKEL 上的 Krauser 骨盆、Ada 全身动作位移键重定（共享块改指或丢弃）、高跟换平底的踮脚限制、lilToon 版变基、Krauser r13 裙根改挂 Hip |
| [cases/KRAUSER_KARIN_SSF_LILTOON.md](cases/KRAUSER_KARIN_SSF_LILTOON.md) | Karin_SSF 替换 Krauser 的 lilToon 版（2026-12-12，展柜借槽 `runtime-confirmed`）：图集缺 Main2nd / Main3rd / HSVG、层 r8、退化图集 UV 改写 UV0、MDF `GPUBufferOffset` 写出坑、借槽测试锁定角色、本机简单测试 |
| [cases/LEON_RAMUNE_SALTLINE.md](cases/LEON_RAMUNE_SALTLINE.md) | Ramune「Salt Line」替换 Leon（2026-12-14，lilToon 版 `runtime-load-pass`）：unitypackage → 无图集源、克隆底包的隔离门禁、层 r9（Glitter、替身光 Backlight）、头发转换、展柜灰黑布诊断、Fluffy 包只放 natives |
| [cases/SOURCE_ASSESSMENT_DOA_KASUMI.md](cases/SOURCE_ASSESSMENT_DOA_KASUMI.md) | 新源模型评估检查表（2026-12-16，`reference-inferred`），以 DOA Kasumi .blend 为例：保存版本、许可、真正的头骨、骨骼面部、无物理参数、辅助骨带来的 16–20 个影响 |
| [templates/PROJECT_RECORDS.md](templates/PROJECT_RECORDS.md) | 可复制的读取方对照、候选、交接和测试记录模板 |

## 以谁为准

- 范围和状态：用户当前的权限、排除项和验收标准 > 目标项目当前的 `AGENTS.md` 和最新未被取代的 `SOP.md` 里程碑 > 本知识库。
- 具体路径、数量、哈希、字段和二进制事实：这个候选绑定 SHA 的机器报告 > 从当前安装 build 新提取的资源 >
  源模型（制作外观）和参考 mod（在它声明的参考 / 对照用途内）> 案例、社区说法和记忆。

项目文字负责选定里程碑，不推翻那些报告里的字节和测量值；本库只教方法，不替代项目证据。更新的、绑定到具体候选的实机拒绝，
即使项目文字还没同步也立即生效。完整规则见[证据与权威](EVIDENCE_AND_AUTHORITY.md) §3。

## 证据等级与结论分类

证据五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。
结论分类：`invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected`。
`cha100`、`cha300`、`chi100` 这类路线、资源后缀、PFB 偏移、骨数、变换、透明度下限、Chain 参数和包哈希，
除非有当前证据，都按 `build-sensitive` 或 `case-derived` 对待。判定条件和复用方式见[证据与权威](EVIDENCE_AND_AUTHORITY.md) §1、§2。

## 证据放在哪

大的 JSON 报告、提取的原生资源、私有参考、模型和运行时候选都留在各自的项目目录（目录名写在每个案例开头）。
本库只存方法和简短结论，不复制私有或变化快的产物。
