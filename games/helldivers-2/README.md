# Helldivers 2（绝地潜兵2）

## 范围

这里整理 Steam《Helldivers 2》角色替换 Mod 的可复用方法：在 Blender 里制作，用 AQ Modified（ArchiveQT）编译进
Stingray 的 Unit 资源，打成单个 patch 三件套。来自八个案例，最后核验 2026-12-19：

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| Karin C4 替换 SR-24 Ramune（New_SR24，V1–V25） | 从按原版骨架拟合走到「反推已运行供体 O44 的制作合同」；V19 用 spine1 桥接修好腹部整圈断层；V22–V25 压缩贴图预算，把身体和头部迁到 Armor LUT splat | `runtime-confirmed`：V19 腹部断层消失；V23 身体 clean color 与 splat 经用户截图确认。V22 / V24 `runtime-rejected`；V25 不透明头部 Decal 修复 `offline-accepted`，未部署；血液 / 虫液 / 酸液 / 天气的完整任务矩阵没测 |
| Karin Nyako 替换 RE2310 套装 | 精确参考锁定、游戏空间肩部分件、源 rest 到 HD2 bind 的语义轴（`+Y -> +X`）、腿链重定向、保存形态键烘焙、收缩几何隐藏原生盔甲、头部归 Helmet 槽；之后加 Armor LUT splat | v5 几何 / 绑定基线 `offline-accepted`；v1–v4 逐轮被否决；v6 `runtime-rejected`；v7 `offline-accepted`，截至 2026-08-08 未实机验证；肩宽做法 2026-12 被判错误并被 PB 肩型取代 |
| Karin DR03 替换 CM-10 / EX-00 | 按 FileID 建使用方图、已安装 Mod 劫持材质闭包、私有命名空间、跨体型骨调色板交集、开放肩口与序列化语义回读 | v2 颜色恢复 `runtime-confirmed`（用户截图）；v1 纯灰、v2 肩缝动作中断开均 `runtime-rejected`；v3 肩缝 `offline-accepted`，未做游戏内测试；之后被后续发布取代，后续发布沿用了它的肩缝证据 |
| Karin Umbrella 替换 RS6 / RS67 / RS100 | 每角色一个完整载体编译一次再克隆、源 Shoulder + UpperArm 折叠到单肩骨、`torso -> hip -> leg` 骨盆桥接、头盔载体、精确旧版替换打包；v3 加 Armor LUT splat | v1 `runtime-rejected`（用户截图）；v2 几何 / 绑定基线 `offline-accepted`；v3 `offline-accepted`，未部署，截至 2026-08-08 未实机验证 |
| Karin SSF 替换 FS-37 / SC-15 | 自然肩缝权重优先、DS42 载体按角色编译一次并克隆、下半身接缝单独处理、只用源材质实际绑定的贴图、严格总贴图预算 | v4 `runtime-confirmed`（用户手动实机验收，2026-08-09；部署和启动都由用户完成）；v1–v3 `runtime-rejected` |
| Karin Nyako 全甲 PB（非 IAS 肩型，2026-12） | 逆向手工 Riptide / PicodraTech 的窄肩：上臂根留在角色自己的宽度、在角色骨架上摆锁骨和上臂、`Shoulder` → `chest`，取代 RE2310 v5 的冰箱肩；离线肩部验收门 | `offline-accepted`（两项门槛未过，原因已查明）；2026-12-18 agent 实机目测一次（`runtime-load-pass`），用户结论待定 |
| Karin WatchCat 替换 CPR-80（PB 0.7，三种材质，2026-12） | 原生 Armor LUT 动态 splat 的静态反编译；在材质工坊编译好的 lilToon 材质上声明原生变量名和 `idata` layout，做出 lilToon+血迹；Model_Splat 的 UV1 按原生密度 0.697 UV/m 展开；平底鞋绕原生踝摆平、种到原生靴底；材质三选一的 Arsenal 包 | 血迹 `runtime-confirmed`（2026-12-19 用户实机，第 1 轮）；虫液第 1 轮显示成黑色，第 2 轮兜底和调试 v2 `offline-accepted` 待复测；平底鞋修复 `offline-accepted` |
| 三个手工 PB Mod 升级成三种材质（PicodraTech / O-44、Riptide / DS-42、UnendingFlame / CPR-80 → BFM-220，2026-12） | 几何、绑定、物理不动：按 entry 范围拆出 Model / Material_Native，只加宽画 Mod 材质的 Unit，`check-uv1` 决定共用 Model 还是生成 Model_Splat；UnendingFlame 换甲用 TOC 克隆 + 删旧行 + PB 别名 + LUT 重键，payload 不改 | 三个包 `offline-accepted`（2026-12-19 agent 离线构建并过闸门），未部署、未实机 |

复现基线是 New_SR24 最终的工具链：Blender 4.2.23 LTS、AQ Modified 2.4.3、HD2SDK Community Edition 3.9.6、
FileDiver CLI 0.7.35、DirectXTex `texconv`（commit 和用法见 [工具与脚本](08_Tools_And_Scripts.md)）。文档没有记录游戏
build 号。所有 FileID、骨名、点数、阈值和 patch 编号都是 `case-derived`，换模型、换目标或游戏更新后要重新测。
除了 New_SR24 V23 的身体，Armor LUT splat 和运行时的组件开关在各项目里仍待验证或在研究中，当前状态以项目 SOP
为准。

本作的主要贡献：

- **AQ 换入的是整个供体 Unit。** `Z_ObjectID` 指定的供体 entry 被完整加载、替换 RawMesh 后保存，再改写成
  `Z_SwapID_N` 的目标 FileID。目标带走的是供体的 TransformInfo、BoneInfo、MeshInfo 和 inverse bind，所以供体决定
  骨架和运行时变形。
- **多个目标用同一外观时，每个角色选一个完整载体，编译一次再克隆。** Umbrella v1 把同一 RawMesh 分别编进三个套装
  各自的原生 Unit，游戏里肩胯断开、全身分离、头盔巨大悬空；SSF v4 用 DS42 载体编译一次、只改 FileID 克隆完整 Unit，
  通过了用户实机验收。
- **肩缝先看自然权重。** 接缝两侧各自按最终来源链投影后，完整权重行已经一致就不要再覆写。SSF v3 把肩缝锁成
  `clavicle=1` 再加两圈过渡，离线全绿，游戏里肩线错、大臂中段折断。共享骨从实际 BoneInfo 的交集推导：DR03 的 Slim
  能用 clavicle，Stocky 只能用 chest。
- **非 IAS 构建不把上臂根吸附到原生肩关节。** 原生 `l_shoulder` 离中线 0.21 m，Karin 自己约 0.12 m。RE2310 v5 把上臂根
  拉到原生关节、`Shoulder` 给了 shoulder，做出宽平的「冰箱肩」。手工版在角色自己的骨架上摆锁骨（Karin 向下 27°）和
  上臂（向下 30°），`Shoulder` 归 `chest`，Riptide 上半身可以这样重现到约 40 µm。旧规矩「肩部不许改形」作废：它的
  依据是一个已摆好姿势的中间体（[Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md)）。
- **源 rest 到 HD2 bind 按语义轴转换。** RE2310 的 Blender / VRM 骨段纵轴是 local `+Y`，所选参考的 HD2
  `TransformInfo` 链轴是 local `+X`。直接用 `R_target * transpose(R_source)` 会让右臂前折、左臂后折，而 radial RMS
  对这种错转完全不敏感，要用有符号的链轴余弦。
- **材质闭包按安装环境审计。** DR03 v1 全身纯灰，是更高优先级的已安装 Mod 用了相同的 1 个子材质 ID 和 11 个
  TextureMap ID，劫持了整个材质闭包。本地子材质和贴图要用确定性私有 ID，扫描完整 64 位和 high32 冲突。
- **Armor LUT splat 要三层同时闭合**：Unit UV（UV1 给血液 / 污渍 tiler，UV2 给 DecalSheet 的作者颜色）、材质 ABI、
  运行时的 `Piece.MaterialLut`。New_SR24 V22 只写了 UV1，全身深灰金属；V24 把 Advanced atlas 的 alpha 当成 Decal
  覆盖，头发、眼睛、耳朵露出金属底层。
- **动态 splat 权重是有名字的材质变量。** 引擎按每个 program 自带的 layout 表把 `blood_weights_*`、`bug_gunk_weights_*`
  等拷进逐实例的 `idata`，位置由蒙皮前法线的 6 轴权重 × mesh Z 的冲洗遮罩 × UV1 上的 tiler 阈值程序化生成。声明了
  同名变量和 layout 记录的 lilToon 材质也能收到：WatchCat 的 lilToon+血迹实机显示了血迹
  （[材质与命名空间](04_Materials_Textures_Namespace.md) §13.6、§14）。
- **隐藏原生装备要收缩可渲染几何。** 换成玻璃材质，游戏里是一层蓝色透明塑料（RE2310 v3）。
- **patch 编号不是版本身份。** Mod Manager 会重排编号；已安装的是哪一版、停用和回滚哪一个，都按三件套哈希识别。

## 核心方法

- 一个 ZIP 只交付一个完整三件套（`.patch_N`、`.gpu_resources`、`.stream`）。
- 先审计目标 Unit 的 TransformInfo、BoneInfo、局部骨调色板、LOD、draw 范围、材质 section 和资源引用，再决定保留
  目标原生 Unit 还是走完整载体克隆。
- 保留源角色比例。rest / inverse bind、肩缝、手指、脚底、形态键和动态骨逐项处理，不按原生骨长逐段拉伸。
- UV 层存在不等于采样器语义正确：BaseColor、normal / NAR、decal、alpha、emission 和 LUT 分开验证。
- 资源闭包在安装环境和加载顺序下复核，不只看候选自身。
- 一个候选只改一个责任域（几何 / rest / 权重 / 材质 / draw），用逐位差分证明其余不变；修复从最近一次被接受的
  基线分叉。
- AQ 的写入和合并串行。编译后反序列化回读，第二次独立构建逐字节比较，之后才部署或进游戏验证。
- 部署、启动游戏、自动化测试分别授权。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` /
`runtime-confirmed`。已记录的实机证据来自用户截图和用户手动验收。离线闸门全绿只到 `offline-accepted`；实机确认只对
截图覆盖的范围有效，例如 New_SR24 V23 只确认了身体，头部另算。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项、硬性规矩与报告口径
- [快速开始](QUICKSTART.md)：项目目录和十步顺序
- [详细索引](DETAILS_INDEX.md)：文档分工、按问题查文档、结论分类示例
- [端到端流程](01_EndToEnd_Workflow.md)：闸门 0–4 与每轮迭代
- [资源合同](02_HD2_Resource_Contracts.md)：三件套、整 Unit 换入、多目标载体、坐标空间、骨调色板、装备槽、隐藏 Unit
- [骨架与权重](03_Rigging_Weights_Deformation.md)：rest / inverse bind、语义轴重定向、权重、手指与接缝
- [材质与命名空间](04_Materials_Textures_Namespace.md)：UV、DDS、透明与发光、私有 ID、贴图预算、Armor LUT splat、lilToon+血迹
- [编译与部署](05_Compilation_Merge_Package_Deploy.md)：编译阶段、AQ 串行、确定性 ZIP、部署模式与回滚、IAS / PB × 三种材质的变体规范、手工 PB Mod 升级、换甲重定向
- [验证闸门](06_Validation_And_Evidence.md)：证据层级，静态 / 姿态 / 序列化 / 材质 / 运行时闸门
- [排障手册](07_Troubleshooting_Playbook.md)：按症状定位
- [工具与脚本](08_Tools_And_Scripts.md)：版本、Blender 后台调用、FileDiver 与 texconv 纪律；脚本入口见
  [tools/README.md](tools/README.md)
- [交接清单](09_Agent_Handoff_Checklist.md)：每轮结束时更新什么
- 案例：[New_SR24](case-studies/New_SR24.md)、[Nyako RE2310](case-studies/Karin_Nyako_RE2310.md)、
  [Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md)、
  [WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md)、
  [三个手工 PB Mod 的升级](case-studies/Karin_Handmade_PB_ThreeMaterial_Upgrades.md)、
  [DR03 CM-10 / EX-00](case-studies/Karin_DR03_CM10_EX00.md)、
  [Umbrella RS6 / RS67 / RS100](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)、
  [SSF FS-37 / SC-15](case-studies/Karin_SSF_FS37_SC15.md)
- [项目 SOP 模板](templates/Project-SOP.template.md)，其余模板见 [详细索引](DETAILS_INDEX.md)
- [HD2 便携包](../../portable-kits/helldivers-2/README.md)：三件套解析、LUT 行折叠与注入、SDK UV 复制

## 公开边界

本目录只有文档和模板，不含游戏 patch、源模型、第三方 Mod、贴图、Material / TextureMap 数据或发布 ZIP。构建脚本
留在各项目目录（`HD2/<项目>/Work/scripts/`），这里只记录方法、结论和被拒绝的假设；其中通用的几个已迁入便携包。
