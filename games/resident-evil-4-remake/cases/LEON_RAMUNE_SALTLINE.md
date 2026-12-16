# 案例：Ramune「Salt Line」替换 Leon（lilToon 层 r9：Glitter + Backlight）

> 状态：r1 LILTOON BLOOD `runtime-load-pass`（2026-12-14，agent，本地测试机）：最终包只在展柜看过；
> 与它同底包、只差两个材质参数的诊断包 T3 进了一局佣兵模式（第 5 节）。r1 LILTOON OFFLINE 没有单独实机；底包 r1 `offline-accepted`
> Build：Steam `22377325`（包名与测试机 appmanifest 一致）。所有具体数值都是 `case-derived` 或 `build-sensitive`
> 工具：Unity 2022.3.22f1、BlenderSafeAvatarFbxExporter v0.2.1、VRChatAvatarFBXOptimizer v2.9.1、底包锁定 Blender 4.0.2、
> RE Mesh Editor 0.66、DXC 1.10.2611（层工具链沿用）、texconv（DirectXTex 2026.5.8.1，`-bc q -sepalpha`）
> 前置：[LILTOON_KARIN_WATCHCAT_PICODRATECH.md](LILTOON_KARIN_WATCHCAT_PICODRATECH.md)（层的来历、私有母材质、mip / sRGB 陷阱）、
> [技术合同](../TECHNICAL_CONTRACTS.md)（私有母材质、Unity 源材质核对两节）、[KRAUSER_KARIN_SSF_LILTOON.md](KRAUSER_KARIN_SSF_LILTOON.md)（层 r8、MDF 写出坑、本机简单测试）
>
> **许可边界**：源模型是 Ramune（EMOLab）+ Salt Line Black（Délice Haute）+ 包带短发（VAlice_Bonyard）。VRM 元数据规定个人非营利使用、
> 禁止再分发。本页只记方法和引擎结论，不含模型、贴图、着色器字节或发布包，也不提供获取方式。

这是第一个从 unitypackage 一路做到 RE4 lilToon 包的项目：底包（网格、骨架、物理、表情、血迹）和 lilToon 层同时交付。
本页只记新学到的东西；层的基本做法见 WatchCat 案例。

## 1. 源链：unitypackage → BlenderSafe FBX → 不拼图集

| 步骤 | 做法 | 结果 | 证据 |
| --- | --- | --- | --- |
| Unity 批处理导出 | 2022.3.22f1 工程里烘焙预制体：只留激活的渲染器，删掉 331 个丢失脚本组件，内嵌贴图 | 烘焙后的预制体 | `offline-accepted` |
| FBX | 项目所有者自己的 BlenderSafeAvatarFbxExporter v0.2.1 | 22 个渲染器，`maxBindPoseErr` 0 | `offline-accepted` |
| 优化器图集模式 | VRChatAvatarFBXOptimizer v2.9.1 | **fail-closed**：Outer_Acc 的 `group_repair_accounting_uncertified`。工具禁止放宽这道门，没有放宽 | `rejected` |
| 优化器无图集模式 | `--no-atlas` | validation report 接受，作为权威模型 | `offline-accepted` |

无图集的后果（`invariant` 于这条路线）：每个源材质自成一页，网格 UV0 就是 Unity 源 UV0。lilToon 遮罩可以直接在源 UV 里画，
不再需要 WatchCat / SSF 那种图集→源 UV 映射（层 r4 的 tall layer），也不用把源金属度、HSVG 转到图集（技术合同里 Unity 源材质核对一节）。
代价是材质和贴图更多（19 个材质、37 张 TEX）。绘制开销没有测。

## 2. 底包：克隆 WatchCat Leon r2，只换源适配层

底包由一个代理克隆 `Karin_WatchCat_Replace_Leon` r2 工程做成（donor 本身是 `offline-accepted`，它的 r1 材质和 lilToon 变体实机过）。
只重写源适配层：源策略（唯一真源）、输入锁、源构建、PhysBone 提取、分区、材质表、面部源键。

- **隔离门禁**（新）：对 donor 已发布的 r2 OFFLINE 包比较，50 个 PFB 语义补丁、5 个 suppressor Mesh、5 个原生面部副本逐字节相同；
  路径集合只差私有贴图命名空间。这证明换源没有碰 Leon 一侧。
- **材质合同在底包阶段就定好**：每个源材质一个 RE 材质 `RamuneS_<源材质名>`（19 个）；除脸皮肤、脸部叠加层、头发外都用 `Character_Detail`；
  一开始就把 `DetailMap` 设成 `NullGrayArray`、`Detail_Cavity` 和 `RimColorDetail` 设成 0（WatchCat 罗纹的教训）；
  `ScarDetail_ON` 0，ScarDetail 两槽留模板路径，等 lilToon 后处理改指；
  Unity 里半透明或镂空的材质（`lts_trans*`、`_AlphaMaskMode` ≠ 0、`lts_cutout`）建在 alpha test 变体上，后面的抖动 alpha 补丁才有地方落。
  底包本身不改着色器、不碰 `.mmtr`。
- **高跟鞋的地面是鞋底**：源 70 高跟的鞋底在 avatar 原点下 2.01 cm（保存态 Heel_Hi 0.7 不抬骨架）。按"地面到头顶"缩放会整体陷地 2.95 cm，
  所以缩放 = Leon 头高 /（源头高 − 源鞋底高）= 1.44219。骨盆随动作修正时，她的脚跟接触点改用实测的鞋跟尖，Leon 一侧仍取踝正下方。
  保存态、脚与鞋的贴合、鞋与地的接触分三项记录。方法见 [RE Engine 骨架比例](../../../references/RE_ENGINE_SKELETON_PROPORTIONS.md)。
- **腿门禁排除腾空帧**：两套腿的最低接触点都高于 10 cm 的帧（被击飞）不计入最大误差，单独报告（最大 12.07 cm，阈值 12 cm）。
  两边都不着地时"接触匹配"不成立。阈值没有放宽。
- **物理**：68 个 PhysBone 全部有去向（转 Chain、静态、走原生面部骨或作者保存态已删除）；身体槽、头发槽各 37 组。
  只有一根骨的叶子链加一根不蒙皮的端点骨 `<leaf>_end`（5 / 7 cm），凑成两节点 Chain。VRChat 里角度上限只有 2–5° 的项圈、袖口布片按静态处理。
- **表情**：源 `blink` 形态重编码进 Leon 的眼睑控制骨，`vrc.v_aa` 校准口型通道（同 WatchCat）。离线：眨眼对源误差均值 0.105 mm（原生对照 13.0 mm）。
- **血迹**：A 类流程（[BLOOD_REFURBISH_BATCH.md](BLOOD_REFURBISH_BATCH.md)）：26 个 PFB 记录绑定改指可见材质，6 个 Mesh 加 UV2；
  头发槽和脸部叠加层没有绑定（同 donor）。

以上全部 `offline-accepted`（两次构建逐字节相同，全部门禁通过），没有一项在实机里单独验过。

## 3. 层 r9：Glitter 与 Backlight

层参数 k = 26–35，全 0 = 关，与 r8 之前的包兼容。

- **Glitter**：逐行移植 `lilCalcGlitter`（GLITTER_MIPMAP、ANTIALIAS 开，无形状贴图，Voronoi 用 lilToon 的 uint 哈希）。
  `_Time.x` = t / 20；相机前向取 SceneInfo 寄存器 6 的 xyz（`build-sensitive`）。
- **Backlight**：**RE 的 G-buffer 通道里没有光方向。** 用替身光 `L = normalize(lerp(up, −V, lblend))` 代入 lilToon 的 `dot(V, L)`；
  受光部分进反照率，不受光部分（×4）进自发光。lblend = 0.5 时替身光在"后上方"，朝上的黑布（胸口、肩）整片发灰；
  0.9 时基本只剩轮廓，接近 lilToon 逆光的观感（展柜胸口 152 → 144/255）。交付用 0.9。生成脚本的环境变量缺省值仍是 0.5，要显式传。
- **离线测试**：NumPy 版的 IR 上下文跑层代码，与一个独立的 HLSL→NumPy 移植对照。两个坑：`frac(sin(x) * 46203)` 是混沌的，
  参考实现这一步必须用 float32（float64 有 0.27% 像素对不上）；逆光要把法线扫到轮廓，正面法线测不出东西。
  结果：glitter 误差 ≤ 3e-4，逆光 ≤ 6e-7。
- **工具回归**：IR 注入器只加辅助函数、不改旧函数；用改后的工具和 r8 层代码重建，与已交付的 r8 逐字节相同。
- 母材质 `LilToonRE_Character_Detail_r9_rsl.mmtr`（这个角色专用）：heap 族 `PS_GBuffer` + `PS_ShadowCast` patched 32、SM 6.2 skipped 32、
  table 族 failed 32（按设计不做），两次构建相同。

## 4. 套用：遮罩直接画在源 UV 上

- 遮罩逐材质按源 UV 画（R matcap1、G matcap2、B glitter 颜色贴图、A 边缘光贴图，全部先线性化）；四个通道都是常量的材质共用一张 16² 白图。
  层贴图 1024²，无 mip。
- lilToon 套到 14 个 `Character_Detail` 材质和头发上。睫毛、眉毛（`Character_Hair`）和脸（`Character_Player_Default`）留在底包母材质。
- **头发转换**：`apply_liltoon.py --convert` 现在接受 `BaseShiftMap`（`Character_Hair` 的反照率）作来源，以底包身体材质为模板深拷贝，
  头发保留自己的 ALBD 和平法线 NRMR。`Character_Detail` 把 ALBD 的 alpha 当介电度，所以转换前先确认头发 ALBD 的 alpha ≈ 255（这里 254–255）。
- **跳过的**：袜子的 MatCap2nd（源贴图缺失，项目所有者决定不做）；Emission（源里是关掉的槽）。
- 清单的 `params` 字段可以覆盖 MDF 属性（长度必须一致，报告记旧值 / 新值），下面的诊断包就是这么做的。

## 5. 实机结果（2026-12-14，agent，本地测试机，覆盖式安装，每轮测完按哈希卸载）

| 测试包 | 改动 | 观察 | 范围 |
| --- | --- | --- | --- |
| T1 | r9 全开 | 展柜「里昂（夹克）」正常加载；外套、裙子浅灰（147/255，源底色中位 43） | 展柜 |
| T2 | 外套反照率置 0（debug 3），裙子另一诊断模式 | 外套仍读 136：反照率 + 自发光只占约 11；同一件外套在「里昂（礼服）」展示模型里是深炭色 | 展柜 |
| T3 | 外套 / 裙子 `Sheen` 0、`RimColorIntensity` 0 | 展柜没测到（菜单走偏进了佣兵）；佣兵实战里外套是黑的；走动、被抓、被击倒时外套和裙摆都在甩；被抓近景脸正常 | 佣兵一局 |
| 最终 | 默认增益 + lblend 0.9，无参数覆盖 | 展柜外套与 T1 相同（147），胸口 −8；脸、眼、头发、领巾、青色描边都在 | 展柜 |

结论：

- **展柜把黑布读成浅灰，不是反照率的问题。** 反照率置 0 仍有 136，剩下的来自底材质 PBR（模板 `Leg_Mat` 的 `Sheen` 0.1、
  `RimColorIntensity` 0.09、粗糙度 0.6）加展柜曝光。WatchCat T9 里原版手枪在展柜也被冲成约 121。展柜不能用来判断深色的绝对亮度；
  先排除 sRGB 二次编码（WatchCat 案例），再做反照率置 0 的诊断包。
- **实战是黑的，这一条只对 T3 成立。** T3 把 `Sheen` / `RimColorIntensity` 置了 0；最终包保留模板值，它在实战里的样子没有看过。
- Glitter 只在源 `_GlitterColorTex` 标出的小块里（外套约 1% 面积），自发光增益 0.15，展柜距离下分辨不出闪点；两帧差分只有裁切边的抖动噪声，
  没有错误像素。逆光出现在轮廓上。
- **血迹没看到**：这局只挨了抓取和徒手攻击，没有武器命中。血迹链路在离线门禁里通过，同一做法在 [LEON_KARIN_Y.md](LEON_KARIN_Y.md) 上实机确认过；
  本包仍是 `not-observed`。
- 副作用：佣兵一局打完会写存档（解锁了一个关卡，记了一条 0 分纪录）。测试做法见 [KRAUSER_KARIN_SSF_LILTOON.md](KRAUSER_KARIN_SSF_LILTOON.md) 的本机简单测试一节。

## 6. 打包：Fluffy 的 ZIP 里只放 natives 和 modinfo.ini

- Fluffy 会把 ZIP 里的每个条目都复制进游戏目录（Onimusha 的 Fluffy 日志里看到 `manifest.sha256` 被装到了 exe 旁边）。
  项目所有者自己的 RE4 包（Ichel r5）也是这个格式：只有 `natives/` + `modinfo.ini`，名字不带 build id。
- 所以交付 ZIP 里只有 `natives/` 和 `modinfo.ini`；README、逐文件 manifest、lilToon 报告放在 ZIP 旁边（`<zip>.README.md`、
  `<zip>.manifest.sha256`、`<包名>.liltoon.json`），build id 写进 README 和报告。确定性、重解压比对等门禁照旧。
- BLOOD 包的 natives 与实测的最终包逐字节相同；OFFLINE 包没有单独实测（层相同，底包少血迹绑定）。
- 证据：RE4 上是 `case-derived`（所有者的包格式）+ `reference-inferred`（复制行为是在 Onimusha 的 Fluffy 上观察到的）。
  这和 [验证与发布](../VALIDATION_AND_RELEASE.md) 里"根目录放文档和清单"的包门禁不一致，以本节为新做法。

## 7. 未观察 / 未做

- 血迹；OFFLINE 包；最终包的实战外观；主线、过场、艾达篇；Glitter 在近距离的可见度。
- 描边、阴影色、脸的 lilToon；袜子 MatCap2nd。
- 底包的已知限制照旧：骨架和动作对 Leon 是全局的，也会降低原版 NPC Ada / Krauser 的蹲姿（[KARIN_RETARGET_ROUND_2026-12-12.md](KARIN_RETARGET_ROUND_2026-12-12.md)）；
  过场、艾达篇、佣兵模式的动作没修补。

## 8. 最小复现检查

1. 重读包里每个改过的 MDF：材质名和改写前一致；lilToon 材质的 `mmtrPath` 是本角色的私有路径；ScarDetail 两槽指向层贴图；
   `DetailMap` 是 `NullGrayArray`。
2. 头发转换前解码 `BaseShiftMap`，统计 alpha 的最小值（应 ≈ 255）。
3. 展柜偏灰时，出一个只把该材质反照率置 0 的诊断包（清单 `debug 3`），比较同角度像素值；不降就不是反照率。
4. 列 ZIP 条目：只有 `natives/…` 和 `modinfo.ini`；natives 的哈希与实测包一致。
5. 跑层的 NumPy 对照测试，glitter / 逆光误差在上面的范围内。
