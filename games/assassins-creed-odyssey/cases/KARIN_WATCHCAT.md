# 案例：Karin_WatchCat → 卡珊德拉（2026-12-15 → 12-16）

游戏：PC Ubisoft Connect 版（产品 5059）v1.5.6，`ACOdyssey.exe`。源模型：Karin_WatchCat 的优化 blend（7 张图集页）、VRM 和 unitypackage（lilToon 材质），
不随本库发布。

**需求**（2026-12-15 晚）：给 WatchCat 和 UnendingFlame 各做一个卡珊德拉的整体替换，装配物理和表情，尽量还原 lilToon 材质效果，提供可重新部署的包。
两个模型和 Karin_Original / PicodraTech 替换同一组数据文件，共用安装器和状态文件，同一时间只能装一个。同一轮的另一个模型见 [UnendingFlame](KARIN_UNENDINGFLAME.md)。

## 1. 流程

配置驱动的流水线（[构建流水线](../BUILD_PIPELINE.md) §9），`configs/wc.json`：

| 步骤 | WatchCat | 说明 |
| --- | --- | --- |
| 预处理 | `prep_strip_uuid.py` 去掉 17 根骨名上的 UUID 后缀 | 不去掉的话链根名字和物理参数行对不上 |
| 拟合 | `fit_karin.py --scale auto --ground -0.008 --foot-scale 1.0 --foot-squash 0.8 --phys <21 个链根>` | 比例 1.7655；173 根 KP 骨 |
| 表情 | `face_rig.py` 参数 = v8（褶骨 25°、下颌 6°、虹膜挂视线骨） | 眨眼 `explained` 0.985，下颌 0.758 |
| 导出 | `export_karin_lods.py --config wc --ratios 0.7,0.35 --keep-full Body` | LOD0 88 967 个三角面、63 913 个 GLB 顶点（16 位索引的预算内）、212 根骨；LOD1 44 484 个三角面 |
| 物理骨架 | `aco_phys_skel.py --params phys_params_v1.json` | 178 根骨、86 条记录；机械耳刚性（[物理](../PHYSICS.md) §7） |
| 材质 | `build_mod.py --config wc` | 7 页 → 12 个 `ACD_Tex1` 材质（ID 段 `0x2A0CA5F…`，需要镂空的页多一个 cutout 变体，alpha test 128）；第 02–06 页法线翻 G（[技术合同](../TECHNICAL_CONTRACTS.md) §8） |
| 源 UV | `pt_vrm_srcuv.py` 对 VRM，`--alias "belt_2=belt 2"`，对重新三角化的段放宽匹配 | 124 036 / 127 506 个三角形对上；没对上的主要是 VRM 里没有的机械耳 |
| lilToon 参数 | `unitypkg_dump.py`（导出前缀 `wc2_`） | 每个 Unity 材质的阴影、matcap、边缘光、自发光参数和贴图 |
| 遮罩与表 | `lt_masks.py wc` | 7 页、最多 7 类（Gear 页），没有合并 |
| lilToon 构建 | `build_lt.py --config wc` | 私有模板哈希 `0x4B4152494E4C5407` |

lilToon 层里 WatchCat 特有的部分（[lilToon](../LILTOON.md) §7、§8）：

- **rim-UV 渐变自发光**：外套、徽章、背带、织带、紧身衣、手套、鞋子上的发光纹路在 lilToon 里是 `_EmissionMap_UVMode` 4，渐变图（EC_Blue、EC_Mint、WF_Tide）按 |N·V| 采样、
  带滚动。做法是把渐变图放进 Mask0 的一个格子，PS 在 |N·V| 处取值，Mask0 R 当静态遮罩。
- matcap 用各材质自己的图（金属、光泽、皮革等）和 lilToon 的混合方式（正常、相加、相乘）；头发用边缘光遮罩。
- 袜子在源模型里约 57 % 半透明，用抖动镂空近似（材质关掉 Z 预通道）；头发透明卡片不抖动，按 alpha test 50 % 镂空。
- 机械耳在 VRM 里没有对应网格，没有源 UV，只有底色和基础明暗。

## 2. 版本轨迹

| 版本 | 日期 | 改动 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| v1 | 12-15 晚 | 上面的流程；包里同时放 lilToon 版和基础版 | 测试机的远程端口映射大半时间不通；恢复后用户正在用测试机的桌面，测试在读档前停下，用户随后要求只交包、暂不连远端 | **没有进游戏** |
| v1.1 | 12-16 | v1 + 发光拆分（色相画进反照率 + 3e-5 × 旧值的无光照份额，[lilToon](../LILTOON.md) §10）；基础版不变 | 黄昏、室内、墓穴：外观、镂空正常，外套线条和徽章是柔和的蓝光、鞋上是青色线；外套、双马尾、尾巴的物理没有乱飞或穿插 | `runtime-load-pass`（agent 截图）；物理没调 |

v1.1 包 `ACOd_KarinWatchCat_v1.1`（私有）：lilToon 版 LOD0 SHA-256 `5f1d37fa…`，基础版 `b55677df…`；zip 49 562 474 字节，SHA-256 `6dada24e…`。
v1 的 zip 在 `payload_basic\` 里带进了同步客户端的一个上传临时文件（安装器只读 `*.data`，所以无害）；v1 的目录和 zip 已被 v1.1 取代
（[验证与发布](../VALIDATION_AND_RELEASE.md) §3）。

## 3. 未观察与已知限制

- 物理是首版估计，只在上面几个场景里粗看过；跑动、战斗、骑马没专门看；用户还没有评价。
- 眨眼、虹膜、嘴没有专门检查（参数和 v8 相同，预计眨眼只闭约 20–35 %，[表情](../FACE.md) §11）。
- rim-UV 发光的颜色看过，滚动和闪烁没有单独确认；白天的发光强度（只剩受光份额）没有专门看。
- 没有描边；`Karin_Alpha`（脸红、泪痕等叠加层）去掉了；贴图 2048。
- DLC 区域、过场没有看。

## 4. 关键判断

- **按配置参数化，而不是再复制一份脚本**：页、材质映射、ID 区段、lilToon 来源都放进 `configs/wc.json`；共用脚本加功能后确认 PicodraTech 的输出不变。
- **骨名先清理**：源骨架的 UUID 后缀会让前缀匹配的参数表静默漏掉整条链，先清掉再列链根。
- **v1 没跑就被 v1.1 取代**：发光强度的问题在 PicodraTech 上先暴露，WatchCat 直接带着修正进游戏，所以 WatchCat 不带拆分的版本没有实机记录。
