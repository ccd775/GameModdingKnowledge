# Resident Evil 4（2023）重制版

## 范围

这里整理 Steam《Resident Evil 4》重制版（RE Engine）角色替换的可复用合同，来自 2026-08 到 2026-12 的十四个 Karin 案例、一个 Ramune 案例和一份新源模型评估：

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| [Karin Y → Ashley](cases/ASHLEY_KARIN_Y.md)（2026-08-04） | 身体、静态脸和头、材质、替换服装 `cha101` 路由、二级运动；本工作区卡加载运行时隔离实验的主场 | 33 号候选的默认服装累积外观 `runtime-confirmed`；之后合并几何修正的 37 号 `offline-accepted`；右长袖只能有限下垂，作为已知限制接受 |
| [Karin Riptide → Luis](cases/LUIS_KARIN_RIPTIDE.md)（2026-08-04） | 主线和佣兵的 Luis：静态脸、材质、二级运动、路线别名、当前 build 控制补丁，Fluffy 包 52 个运行时资源 | r4 `offline-accepted`，实机未测；实机反馈只来自更早的包 |
| [Karin Wasakura → Luis](cases/LUIS_KARIN_WASAKURA.md)（2026-08-06） | 主线和佣兵里所有读取 Luis 资源的槽位 | r5 经用户实机验收（2026-08-06）：图集、前发和丝带、身体比例、鞋底触地、裙子外形；`runtime-confirmed` |
| [Karin Cloth04 → Merchant](cases/MERCHANT_KARIN_CLOTH04.md)（2026-08-06，未完成） | 商人路由 `cha700` | R1–R4 都 `runtime-rejected`；R4 第一次完整呈现角色，但商店近景里凉鞋外侧鞋底穿到地面以下；R5 只有计划 |
| [Karin DR03 → Merchant](cases/MERCHANT_KARIN_DR03.md)（2026-08-06） | 商人路由 `cha700` | R4（去掉背包的动态 Chain 组、保留静态层级）经用户实机验收，`runtime-confirmed` |
| [Karin Chrome → Merchant](cases/MERCHANT_KARIN_CHROME.md)（2026-08-06） | 商人路由 `cha700` | R2（未绑定材质的袖带改用专用材质，整个角色刚性上移 `2.771882 mm`）经用户实机验收，`runtime-confirmed` |
| [Karin Nyako → Ada](cases/ADA_KARIN_NYAKO.md)（2026-08-06） | Normal / Thin 两个互斥包，覆盖主线、Figure、佣兵；静态脸 | R9 Thin 经用户实机验收，范围只到平底站姿修复（`runtime-confirmed`）；Normal `offline-accepted`，实机未测 |
| [Karin SSF → Krauser](cases/KRAUSER_KARIN_SSF.md)（2026-08-07） | 主线、变体、Figure、佣兵 | r11 经用户实机验收：第 14 章的过渡不再阻挡正常使用，只读安装目录快照逐项一致；`runtime-confirmed`，范围只到这一项。之后的 r12 骨盆修正、r13 短裙修正只做了离线 |
| [Karin Umbrella → Leon](cases/LEON_KARIN_UMBRELLA.md)（2026-08-07） | 主线和佣兵槽位；另有可选的语音附加包（Ashley 语音路径别名，技术合同 §10） | v7 经用户实机验收（2026-08-07）：中央刘海和双马尾的形状，加上 v6 已确认的手指、双马尾根、尾巴弯曲；`runtime-confirmed` |
| [Karin_Y → Leon 原生受击血迹](cases/LEON_KARIN_Y.md)（2026-12-08） | 9 个 Mesh 加 UV2，23 个 PFB 的记录系统改按可见材质名绑定，褪色间隔 | r10 经用户受击测试：有血，亮度正常（`runtime-confirmed`）；r11 慢褪色 `offline-accepted` |
| [血迹批量翻新](cases/BLOOD_REFURBISH_BATCH.md)（2026-12-08） | 8 个 Leon / Ada 替换包分三类补上原生血迹，其中 3 个是第三方 VRC 转换包 | 全部 `offline-accepted`，实机未测 |
| [lilToon 着色层](cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md)（2026-12-09/10） | WatchCat → Leon、PicodraTech → Leon / Ada：私有母材质 DXIL 补丁、matcap、边缘光、流光、抖动半透明 | 注入、层、流光、源 UV 滚动、alpha 渐隐在展柜 `runtime-confirmed`；最后的 WatchCat LILTOON5 `offline-accepted` |
| [骨架重定向推广](cases/KARIN_RETARGET_ROUND_2026-12-12.md)（2026-12-12） | WatchCat / PicodraTech Leon r2、SSF Krauser r12（另有 r13 短裙修正）、PicodraTech Ada r5 | `offline-accepted`，实机未测 |
| [Karin_SSF → Krauser lilToon](cases/KRAUSER_KARIN_SSF_LILTOON.md)（2026-12-12） | r11 底包上的 lilToon 层 r8：重烤主色叠层、Emission1 走源 UV、退化图集 UV 改写、MDF `GPUBufferOffset` 写出坑、借槽测试锁定角色 | r11 lilToon 包在 Extras 展柜借槽 `runtime-confirmed`，范围只到展示路线外观；r12 / r13 lilToon 组合 `offline-accepted` |
| [Ramune Salt Line → Leon](cases/LEON_RAMUNE_SALTLINE.md)（2026-12-14） | 从 unitypackage 做起的无图集底包和 lilToon 层 r9（Glitter、替身光 Backlight）；展柜灰黑布诊断；Fluffy 包只放 natives | lilToon BLOOD 版 `runtime-load-pass`：最终包只在展柜看过，只差两个参数的诊断包进过一局佣兵；血迹 `not-observed` |
| [新源模型评估检查表：DOA Kasumi](cases/SOURCE_ASSESSMENT_DOA_KASUMI.md)（2026-12-16） | 保存版本、许可、变体、身高与姿势、真正的头骨、骨骼面部、物理、影响数等十项检查 | `reference-inferred`，尚未选目标角色 |

所有路线、资源后缀、骨数、偏移、哈希、变换和 Chain 参数都是 `build-sensitive` 或 `case-derived` 快照，只对
build `22377325` 有效。

与其它 RE Engine 目录的关系：MHWs（`games/monster-hunter-wilds/`）与鬼武者（`games/onimusha-way-of-the-sword/`）
记录了几条可以迁移的**方法**（常量不能迁移）：REFramework 版本决定散装贴图 / 未加密 PAK 能不能加载；
MDF 引用的贴图找不到时，资源构建会挂起而不是崩溃；隐藏部位要保留引擎挂点骨；引擎 NullNRRO 的粗糙度是 0.5。
lilToon 层移植到 MHWs 的做法见 MHWs 技术合同 §5.4。

## 本作要点

- **PFB 两层绑定**（Ada）：只改 PFB 资源表、RSZ 组件字段保持原生时，身体、脸、头发仍不可见；两层同步完整的
  Mesh / MDF / Chain 路径后才出现。Fluffy 启用条目却部署了零个文件时，截图里的原生角色不能算对包的结论。
- **材质查找崩溃的取证**（Krauser）：顺着调用位置和哈希的推进，一步步补齐固定的材质查找序列；查找闭合不等于
  跨数组的结构闭合；仅供查询的兼容材质要有经读取方证明的隐藏承载子网格；查询集合按读取方推导，已有的 MDF 别名全部闭合；
  第 14 章的事件过渡激活了另一个读取方族（Figure）。
- **UV 流按位置路由**（Wasakura）：固定版本的导出器把第 0 层写成运行时 UV1，和 active 标记无关。同一案例还有源比例、碰撞体单位、
  末端辅助骨、触地，以及两侧裙片改静态层级。
- **只在运行时出现的问题**：DR03 的背包解算按分支改成静态回退后通过；Chrome 的常亮白来自一组没绑定材质的源图元，
  脚低于地面来自运行时的世界接触偏移。
- **动画平移和源比例是两份合同**（Leon / Umbrella）：同一案例还有动作专用的小关节枢轴审计、刚性壳的关节边界、
  覆盖全部保留对象的保存形态、按最终 rest 重建 Chain 坐标系、固定的带权弹簧锚、按分支的末端语义和变形链密度。
  它的语音附加包靠字节证明的 Wwise 角色路径别名、全语言依赖闭包、用引擎哈希对恢复缺失路径，并对独立 PAK 做碰撞和确定性检查。
- **鞋和地面**（Ada）：脚骨角度不能代替平底鞋底，要拟合鞋的低接触平面；同一案例还有按变体求值的形态可见性、
  分段的袖子坐标系、对称的静态胸部策略，以及一个末端完整的尾巴候选（离线通过，静止效果实机未观察）。
- **2026-12 的三轮**：原生受击血迹的四环闭合、lilToon 私有母材质，以及把骨架重定向推广到一轮包时发现的跨角色副作用。
  之后 lilToon 层又在 Karin_SSF Krauser（r8）和 Ramune Leon（r9）上推进：图集漏掉的主色叠层、材质转换后的 MDF 写出坑、
  展柜对深色的误判、只放 natives 的 Fluffy 包；另有一份新源模型评估检查表（DOA Kasumi）。

## 核心方法

- 先建立当前 build 的读取组件对照表和输入锁定，再动 Blender 或二进制。
- 按读取槽位分区几何，建立完整的父骨闭包、归一化且有上限的权重，以及逐行的源 → 目标骨映射。
- 把 Mesh、MDF、子网格材质索引，以及查询这些索引的游戏组件当成一份合同；只靠 MDF 查找通过，不等于结构闭合。
- 源 UV 意图、导出后的 UV 流、材质采样、透明度、自发光和法线分开审计。
- Chain 的拓扑、rest 坐标系、末端、参数和碰撞分开改；一个分支被实机拒绝，不等于整个角色的绑定失败。
- PFB / RSZ / JCNS 的修改必须来自当前 build，并有语义字段差分、序列化回读、确定性构建和绑定到候选的实机报告。
- 高跟鞋、脚骨方向、鞋底平面和地面接触是不同的命题，一个角度或一个最低点证明不了全部。
- 游戏原生的受击血迹 / 污渍 / 湿身要四环闭合：母材质有 `RecordSys_rtt` 槽；网格有 UV2；PFB 的
  `MaterialParam(RecordSys_rtt)` 按材质名指向可见材质；同一个 PFB 有 Stamp。为了出血换母材质、却不重映射打包通道，
  会让角色变暗（技术合同 §4.7，Leon / Karin_Y 案例）。
- 原生母材质没有的效果（lilToon 的 matcap、边缘光、流光、色调校正），可以给母材质的**私有副本**里的 DXIL 打补丁，
  只让 mod 的材质指向它；每个材质的参数放进空闲的贴图槽。半透明渐变还要给深度预通道 `PS_ShadowCast` 打同样的补丁。
  照 Unity 源材质核对图集：金属度要乘金属度贴图，HSVG 不在图集里，模板继承来的细节贴图（RibStitch 罗纹）要清掉；
  texconv 对 alpha 里存独立数据的贴图要加 `-sepalpha`，sRGB 格式要加 `-srgb`（技术合同 §4.6、§4.8、§4.9，lilToon 案例）。
  层 r8 让 Emission1 走源 UV，r9 加了 Glitter 和替身光 Backlight（G-buffer 通道没有光方向）；lilToon 的主色叠层
  （Main2nd / Main3rd）也不在图集里；材质转换后写 MDF 前把 `GPUBufferOffset` 置 0 并读回（Ramune、Karin_SSF lilToon 案例）。
- Fluffy 包只放 `natives/` 和 `modinfo.ini`，README 与清单放在 ZIP 旁边（验证与发布 §11）。本机简单测试只看 Extras 展示模型；
  存档里没解锁的角色借已解锁的槽位看（验证与发布 §12，Karin_SSF lilToon 案例）。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` /
`runtime-confirmed`。本作的实机证据都来自用户测试，范围只到用户报告过的场景，其余记 `not-observed`。
实机拒绝停止这个候选的晋级，但保留已被单独证明的离线子结论；新 build、工具或 schema 出现时重新提取、重新验证。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项与硬性规矩
- [详细索引](DETAILS_INDEX.md)：全部文件的一行说明
- [证据与权威](EVIDENCE_AND_AUTHORITY.md)：证据等级的判定条件、以谁为准、实机反馈怎么记
- [角色替换 SOP](CHARACTER_REPLACEMENT_SOP.md)：按闸门推进的完整流程
- [技术合同](TECHNICAL_CONTRACTS.md)：读取方、Mesh 与骨架、MDF / TEX、Chain、PFB / JCNS、语音别名
- [排障手册](TROUBLESHOOTING.md)：按症状定位，已被证伪的捷径
- [验证与发布](VALIDATION_AND_RELEASE.md)：离线闸门、确定性打包、部署、实机测试矩阵
- [工具链](TOOLCHAIN.md)：工具版本和脚本分工
- [按阶段核对清单](AGENT_CHECKLIST.md)
- [项目记录模板](templates/PROJECT_RECORDS.md)
- 案例：见上面的交付表
- 跨作：[RE Engine 骨架比例与运行时 base pose](../../references/RE_ENGINE_SKELETON_PROPORTIONS.md)：谁在写每根骨的 local T、两种等价写法、缩放锚点、闸门与参考实现

## 公开边界

本目录只有文档和轻量模板，不含模型、贴图、参考 mod、游戏 PAK 或发布包。案例文档保留失败和证据边界，
用来复现思路，而不是复制私有资源。
