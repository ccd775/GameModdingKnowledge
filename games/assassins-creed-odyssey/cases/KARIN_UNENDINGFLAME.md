# 案例：Karin_UnendingFlame → 卡珊德拉（2026-12-15 → 12-16）

游戏：PC Ubisoft Connect 版（产品 5059）v1.5.6，`ACOdyssey.exe`。源模型：Karin_UnendingFlame 的优化 blend（5 张图集页，材质只剩图集材质）、原始 Unity FBX
（Unity 材质名、UV0、打包在里面的 lilToon 贴图）、unitypackage（见 §2，晚到）；没有 VRM。不随本库发布。

需求、共用安装器的约定和同一轮的另一个模型见 [WatchCat](KARIN_WATCHCAT.md)。

## 1. 流程

配置驱动的流水线（[构建流水线](../BUILD_PIPELINE.md) §9），`configs/uf.json`：

| 步骤 | UnendingFlame | 说明 |
| --- | --- | --- |
| 拟合 | `fit_karin.py --scale auto --ground -0.008 --foot-scale 1.0 --foot-squash 0.75 --phys <21 个链根>` | 比例 1.7655；115 根 KP 骨 |
| 表情 | `face_rig.py` 参数 = v8 | 眨眼 `explained` 0.982，下颌 0.760 |
| 导出 | `export_karin_lods.py --config uf --ratios 0.3,0.15 --keep-full Body` | 源网格很密：LOD0 85 768 个三角面、63 959 个 GLB 顶点、163 根骨；LOD1 42 884 个三角面；`Karin_Alpha`（408 个面）去掉 |
| 物理骨架 | `aco_phys_skel.py --params phys_params_v1.json` | 127 根骨、68 条记录；披风、腰带垂饰、左袖、项链（[物理](../PHYSICS.md) §7） |
| 材质 | `build_mod.py --config uf` | 5 页 → 8 个 `ACD_Tex1` 材质（ID 段 `0x2A0CA5D…`）；布料 / 金属 / 皮革绳子叠加细节法线（0.3 / 0.6 / 0.35）；法线 G 逐页判断（[技术合同](../TECHNICAL_CONTRACTS.md) §8） |
| 源 UV | 没有 VRM：`fbx_src_dump.py`（Blender 读原始 FBX：第一个 UV 层 = Unity UV0、Unity 材质名、导出打包的贴图）+ `fbx_srcuv.py`（质心最近、三个角点都在 1 mm 内） | 286 303 / 286 305 个三角形对上（优化器没改几何） |
| lilToon 参数 | v1：`uf_lil_synth.py` 估计；v1.1：`unitypkg_dump.py`（前缀 `uf2_`，35 个材质、21 个渲染器） | §2 |
| 遮罩与表 | `lt_masks.py uf` | 布料页 10 种材质超过每页 8 类：合并参数最接近的两对（Karin 服装的普通部分并入金属部分，鞋子布料并入布料） |
| lilToon 构建 | `build_lt.py --config uf` | 私有模板哈希 `0x4B4152494E4C5408`；源模型用到的材质都没开自发光，所以发光拆分对它没有作用 |

## 2. 参数来源：估计值 → 真实值

- 12-15 做 v1 时本机找不到这个模型的 unitypackage，于是 `uf_lil_synth.py` 估了一张表：Karin 本体的材质（身体、脸、头发、服装）沿用 PicodraTech 的值
  （FBX 的骨架名表明它是 PicodraTech 的变体），新服装材质用 lilToon 默认值，再按 matcap 图的样子估阴影强度和 matcap 混合方式。
- 12-16 查明 unitypackage 一直都在：测试机那边 12-15 下午就同步到了，本机约 10 小时后才到（[开发工具](../DEV_TOOLING.md) §7）。
  v1.1 改用真实参数：服装材质按原参数开了边缘光（估计值没有）；阴影颜色和强度、matcap 的强度和混合方式换成原值；源模型用到的材质都没开自发光。
- 导出脚本 `unitypkg_dump.py` 是这次重写的（12-15 用的临时脚本随清理丢了），对 WatchCat 的包逐字节重现了旧的导出结果；`lt_masks.py` 加了「超过 8 类就合并」后，
  WatchCat 的输出逐字节不变。

## 3. 版本轨迹

| 版本 | 日期 | 改动 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| v1 | 12-15 晚构建，12-16 重新打包（payload 不变，只改了说明） | 上面的流程，lilToon 参数是估计值 | 火光照明的室内：加载不崩，外观和镂空正常，双马尾、尾巴、披风自然下垂 | `runtime-load-pass`（agent 截图）；物理没调 |
| v1.1 | 12-16 | lilToon 参数换成 unitypackage 里的真实值；网格、骨架、物理、表情、贴图、基础版与 v1 相同 | 模拟器 8 个 PS × 300 个随机输入，0 个坏值 | `offline-accepted`；**没有进游戏**（用户当时正在用测试机的桌面） |

包（私有）：`ACOd_KarinUnendingFlame_v1`（lilToon 版 LOD0 `86759fce…`，zip `11ac010c…`）、`ACOd_KarinUnendingFlame_v1.1`（LOD0 `e18c5d56…`，zip `e0689a97…`）；
基础版两者相同（LOD0 `69bdedfd…`）。v1 留到 v1.1 在游戏里看过为止（[验证与发布](../VALIDATION_AND_RELEASE.md) §3）。

## 4. 未观察与已知限制

- **v1.1 没有任何实机检查**：边缘光、matcap 的新数值在游戏里是什么样没看过。
- 物理是首版估计（披风片 B 偏向后摆、A 对称），只在一个室内场景里粗看过；跑动、战斗、骑马没专门看；用户还没有评价。
- 眨眼、虹膜、嘴没有专门检查（参数和 v8 相同）。
- 布料页合并的两对类别参数相近，但合并后的那两类是近似值。
- 头发透明卡片按 alpha test 50 % 镂空；没有描边；贴图 2048。

## 5. 关键判断

- **宣布「源缺失」前先查另一台机器**：v1 的估计值是同步晚到造成的返工；估计值缺了服装的边缘光。
- **没有 VRM 就从原始 FBX 取源 UV**：优化 blend 丢了 Unity 材质和 UV0，原始 FBX 还在，三角形一一对得上。
- **每页类别有上限时合并最近的参数行**，并在日志里打印合并了谁，方便以后要求精确时再拆页。
