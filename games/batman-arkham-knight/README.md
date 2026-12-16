# 蝙蝠侠：阿卡姆骑士（Batman: Arkham Knight）

## 范围

这里整理 PC 版《蝙蝠侠：阿卡姆骑士》（Rocksteady 改版 UE3，UEViewer 里是 `GAME_Batman4`，包 ArVer 863 / LicenseeVer 32995）里，
把 Karin 做成**新的可选蝙蝠侠皮肤**的可复用方法。来源是 2026-11-07 → 12-16 的三个模型、四条交付线：

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| Karin_Original v0.1 → v0.5.11（2026-11-09 → 11-17；2026-12-15 按用户要求整体删除） | 先做哈莉皮肤槽（v0.1–v0.2），再以 70 年代战衣包为底做蝙蝠侠皮肤槽（v0.3 起）；v0.5 起是「混合骨架」：把哈莉整组网格、布娃娃和 RFlaps 导入蝙蝠侠 70 年代包，借哈莉的次级物理链；修好倒地偶发崩溃（布娃娃缺 Spine3 body）、皮肤材质的顶点色位移、狐耳 jiggle；眨眼六轮后关闭 | `runtime-confirmed`：狐耳跟头（v0.5.3）、袜口与大腿不再穿插（v0.5.6）、不眨眼的 v0.5.11 整体，均由用户实机确认；Steam 版兼容只有静态核对和加载 |
| Karin_PicodraTech v1.0 → **v1.2.5**（文件夹 `KARINPT`，2026-12-06 → 12-16） | 第二个模型。表情改成把脸蒙到蝙蝠侠的 FcFX 骨、权重按 Karin 自己的形态键求解；v1.1 起保留 Karin 自己的比例（偏移骨）并加 lilToon 材质层；v1.2 起 10 节双马尾 / 狐尾链、胸部 jiggle、两张 4096 图集、倾倒修复；v1.2.1 袜口半透明渐变烘进贴图；v1.2.3 狐尾折叠的真正修复（身体网格父骨）；v1.2.5 运动跟随 + 鞋底贴地 | v1.2.5：`runtime-load-pass`（agent 2026-12-16 在测试机目测：横移跑时双马尾甩向身后、停下回位、滑翔时顺身体后飘、靴底在地面上）；v1.2.2 的蝴蝶结、双马尾软化、脖子空洞三项修复由用户实机确认；手感未经用户签收 |
| Karin_WatchCat v1.0 → **v1.1.4**（文件夹 `KARINWC`，2026-12-14 → 12-16） | 同一条流水线换第三个模型：单张 → 拆分图集、rim-UV 渐变流光、正片叠底 matcap；v1.1.3 按 unitypackage 的烘焙网格裁掉更新后 FBX 多出的右脚 | v1.1.4：`runtime-load-pass`（agent 2026-12-16 目测：右脚不再穿鞋、鞋底青色底边完整、横移跑拖尾）；带披风格只确认能在展柜里列出 |
| lilToon 材质层（两个模型共用） | 私有着色器：克隆着色器表、新 id、注入改写的 DXBC；matcap / 边缘光 / 自发光与流光；透明部件烘焙；卡通光照（要改全局延迟光照）跳过 | `runtime-load-pass`（agent 2026-12-14 起用探针贴图和截图逐项核对）；用户没有单独评价观感 |

快照：Steam 版（app 208650，build 13250859；2026-11-20 起）。开发前期用的是另一份全 DLC 安装，它的基础游戏文件与 Steam 版一致，4 个皮肤包里的
TFC 引用与 Steam 版逐条对上。**包内导出号、偏移、着色器 id、顶点工厂号、RFlaps 属性偏移、贴图组上限、崩溃地址都是 `build-sensitive`**；
拟合比例、物理调参、表情配对、贴图布局是 `case-derived`（Karin_Original / PicodraTech / WatchCat）。

本作的主要贡献：

- **新皮肤槽，不改游戏原文件**：每个 mod 是 `DLC\313100\<文件夹>\` 下的一个新文件夹（ini + 皮肤包 + UI 包 + 本地化），删掉文件夹就卸载；
  两个 mod 文件夹可以并存（[技术合同](TECHNICAL_CONTRACTS.md) §3）。
- **混合骨架借物理**：蝙蝠侠的战衣都没有能挂头发、裙子、尾巴的动态骨；把哈莉的头 / 身体 / 布娃娃 / RFlaps 整组导入蝙蝠侠 70 年代包，
  共有骨放在蝙蝠侠的位置，链骨挪到 Karin 的头发、外套、尾巴上（[技术合同](TECHNICAL_CONTRACTS.md) §6、[物理](PHYSICS.md)）。
- **自己的比例 = 偏移骨**：蝙蝠侠的动画带局部平移，只改参考骨架不起作用；在每根被动画驱动的骨和父骨之间插一根不被驱动的 `KO_<骨>`，
  偏移骨的镜像表项必须是恒等（[技术合同](TECHNICAL_CONTRACTS.md) §7）。
- **身体按头的骨骼变换、用自己的 RefSkeleton 蒙皮**：改父骨只改了头网格 → 狐尾后半段折到身下；`skel_check.py` 在每次构建末尾兜底（[技术合同](TECHNICAL_CONTRACTS.md) §8）。
- **RFlaps 在世界空间模拟**：游戏内探针证实；「没有惯性」是我们自己的硬半径加弹簧造成的（[物理](PHYSICS.md) §5）。
- **私有着色器**：着色器 id 的低 4 字节是以高 4 字节为种子的 DXBC CRC，记录尾部有绝对偏移，同 id 原位替换不生效
  （[着色器与 lilToon](SHADERS_AND_LILTOON.md) §3）。
- **表情只能靠蒙皮**：改 FaceFX 资源在游戏里从未生效，三轮诊断都没有找到原因；把脸蒙到 FcFX 骨上、按形态键解权重（[表情](FACE.md)）。

## 核心方法

- 包读写全部经自写的无头 CLI `upkcli`（直接调用 UPK Explorer 2.5.7.0 的程序集），加若干「原地、定长、改前校验原值、拒绝重复执行」的二进制补丁脚本。
- 源模型在 Blender 5.0 里拆件、拟合、搭混合骨架、重定向、蒙皮、导出 FBX（`scripts/run_phys.sh`）；导入、补丁链、lilToon 层、物理链、偏移骨、贴图组
  由一条命令 `scripts/bak_rt_chain.py` 串起来，末尾自动跑头 / 身体骨架一致性检查 `skel_check.py`；镜像表检查 `mirror_check.py` 另外对每个成品包跑
  （[构建流水线](BUILD_PIPELINE.md)）。
- 每轮先离线：成品包往返导出、Blender 姿势测试、FaceFX 姿势仿真、RFlaps 数值与上一版逐项对比；再到测试机上用 Photo Mode 和横移跑 / 滑翔看。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。
游戏装在另一台测试机上。v0.1–v0.3、v0.5–v0.5.2 的加载与崩溃测试和 2026-11-20 的 Steam 版加载由 agent 在测试机上做；其余 v0.x 的观感和问题
来自用户的截图、录像和描述；2026-12-14 起由 agent 自己部署并目测，用户另行反馈。**agent 的目测记为 `runtime-load-pass`（并写明场景）；`runtime-confirmed` 只用于用户确认的项目。**
结论再按 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 分类。未测场景见 [验证与发布](VALIDATION_AND_RELEASE.md) §5。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项、硬性规矩、旧结论的 supersede 关系
- [技术合同](TECHNICAL_CONTRACTS.md)：版本与工具、包结构、皮肤槽注册、RAddContent、导入器的坑、混合骨架、偏移骨与镜像表、头 / 身体骨架一致性、二进制补丁约定
- [构建流水线](BUILD_PIPELINE.md)：源模型准备 → 图集 → 拟合 → 混合骨架 → 重定向 → 权重 → 导出 → `bak_rt_chain.py`，模型更新时的核对
- [物理](PHYSICS.md)：RFlaps 数据结构与属性偏移、哈莉的链、狐耳与胸部 jiggle、10 节链、世界空间探针、各轮调参、边缘风
- [表情](FACE.md)：FaceFX 骨链接格式、眨眼六轮与被证伪的假设、按形态键求解 FcFX 权重
- [着色器与 lilToon](SHADERS_AND_LILTOON.md)：原版材质的坑、SeekFreeShaderCache、私有着色器、G-buffer、lilToon 三张层贴图、贴图组上限、半透明烘焙、卡通光照为什么跳过
- [排障手册](TROUBLESHOOTING.md)：症状 → 原因 → 处理
- [验证与发布](VALIDATION_AND_RELEASE.md)：离线闸门、测试机操作、测试存档、发布包与安装器、未测场景
- [案例：Karin PicodraTech / WatchCat](cases/KARIN_PICODRATECH_WATCHCAT.md)：从 Karin_Original v0.1 到 PT v1.2.5 / WatchCat v1.1.4 的版本轨迹与每轮证据

跨作参考：[lilToon 跨引擎](../../references/LILTOON_ACROSS_ENGINES.md)、[次级物理诊断](../../references/SECONDARY_PHYSICS_DIAGNOSTICS.md)、
[测试与打包卫生](../../references/TESTING_AND_PACKAGING_HYGIENE.md)。

## 公开边界

本目录只有文档：不含源模型、游戏包、提取出的网格 / 贴图 / 着色器字节码、FaceFX 数据、构建出的包、发行 zip、截图或录像，也不含 UPK Explorer、
TFC Installer、UE Viewer、3Dmigoto 反编译器或 `upkcli` 源码（`upkcli` 依赖 UPK Explorer 的私有程序集）。文中脚本名是独立工程里的相对路径，
本轮没有迁进便携包。导出号、偏移、着色器 id、调参数值都是快照 / 案例值，换版本或换模型时要按当前资源重新测量。
