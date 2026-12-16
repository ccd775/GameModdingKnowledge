# 案例：Karin_SSF 替换 Krauser 的 lilToon 版（2026-12-12）

> 状态：r11 + lilToon 层的包 `runtime-confirmed`，范围只有 Extras 展示模型，而且是借另一个已解锁槽位的诊断（agent，本地测试机，2026-12-12）；
> r12 的 lilToon 包由换底工具生成，r13 的 lilToon 包是在它的 Mesh 上直接打短裙补丁，两者都是 `offline-accepted`。
> 用户后来在某个 lilToon 版上实机截图报告了短裙折叠（版本未注明，
> 见 [KARIN_RETARGET_ROUND_2026-12-12.md](KARIN_RETARGET_ROUND_2026-12-12.md) 第 8 节）
> Build：Steam `22377325`（包名与测试机 appmanifest 一致）。所有具体数值都是 `case-derived` 或 `build-sensitive`
> 工具：RE Mesh Editor 0.66（MDF 读写）、DXC 1.10.2611、texconv（`-sepalpha`，sRGB 格式加 `-srgb`）
> 底包：[KRAUSER_KARIN_SSF.md](KRAUSER_KARIN_SSF.md)（r11）。同一套层的 MHWs 版见 MHWs lilToon 案例（`games/monster-hunter-wilds/cases/KARIN_LILTOON_VARIANTS.md`）

## 与已有文档的分工

| 主题 | 写在哪里 |
| --- | --- |
| 层的基本做法、私有母材质、每角色一个母材质路径、mip / sRGB 陷阱、金属度核对、模板罗纹细节 | [LILTOON_KARIN_WATCHCAT_PICODRATECH.md](LILTOON_KARIN_WATCHCAT_PICODRATECH.md)、[技术合同](../TECHNICAL_CONTRACTS.md) |
| 换底工具（基础包改了 Mesh / Chain / 骨架 / 动作时不重跑 lilToon）、lilToon 包的 Mesh 与基础包不同时要分别打补丁、短裙修正 | [KARIN_RETARGET_ROUND_2026-12-12.md](KARIN_RETARGET_ROUND_2026-12-12.md) 第 7、8 节 |
| 层 r9（Glitter、Backlight）、Fluffy 只放 natives | [LEON_RAMUNE_SALTLINE.md](LEON_RAMUNE_SALTLINE.md) |
| 本页 | 底色缺 lilToon 主色叠层、层 r8（Emission1 走源 UV）、退化图集 UV 改写、材质转换与 MDF 写出坑、借槽测试锁定角色、截图、本机简单测试 |

## 1. 源数据与底色修正

- 源是一个新的 unitypackage：服装混用了几家的材质（Steel Snowflake、Velvet Sky Chromium、饰品、Karin / Chiffon 身体与头发）。
  **所有遮罩贴图按 sRGB 导入线性工程**，取值前要先线性化。
- 每个 blend 三角形的 Unity 源 UV：`.asset` 网格按索引对应（角点顺序 0,2,1，误差约 1e-6）；FBX 网格先做相似变换 ICP 配准，
  再按顶点集合找三角形（残差约 1e-7）。然后逐页把源 UV 和材质 id 栅格化到图集分辨率（外扩 16 px）。
- **图集底色缺 lilToon 的主色叠层**：HSVG（部分材质饱和度 0、V 1.25）和 Main2nd / Main3rd（薄荷 / 深色乘、青色、蓝鞋底）都没烤进图集。
  在线性空间按 lilToon 公式重烤 4 页 ALBD（V 增益不套，理由同 WatchCat：RE 的光照没有 lilToon 的上限）。
  结果：连体衣正面变成黑底青线、背后出现字样、袖子浅青、鞋底蓝，与 Unity 四视图一致。原来的底包是全白外套。
  这是继金属度、HSVG 之后第三类"图集没烤进去"的源材质意图：核对 Unity 材质时要把 `_Main2ndTex` / `_Main3rdTex` 也列进去。
- 流光来自两张 4096² 竖向渐变（蓝→青→白→青→蓝，叠细六边形网格），按源 V 滚动。同一贴图、tiling、滚动速度的 Emission 和 Emission2nd 合并成一层。

## 2. 层 r8：Emission1 也走源 UV

r4 的源 UV 映射和 r5 的高分辨率块原来只给 Emission2nd 用。r8 把同样的东西开给 Emission1（向后兼容，旧值时行为不变）：

- `EM_MISC.b ≈ 128`：Emission1 的 UV 从 tall layer 的源 UV 映射取；
- `EM_ST`（k = 24）：16 位 tiling，0 表示 1；
- `EM_HR.r`（k = 25）：第三块 [2048, 3072) 存一张 1024² 的发光色，按屏幕空间 LOD 与 512 tile 混合（同 r5 的 Emission2nd）。

母材质：RE4 `LilToonRE_Character_Detail_r8_ssf.mmtr`（`PS_GBuffer` + `PS_ShadowCast`，patched 32 / skipped 32 / failed 32）；
MHWs 版是 `LilToonRE_Base_Equip_r6.mmtr`（rehash，不与 v2 的 r5 共用路径）。

## 3. 发光子网格的图集 UV 是退化的：改写 UV0

翅膀刃片、光环发光环、两个 Point 圆盘用 Emission1，它们的图集 UV 是退化的：身体网格挤在 u 0.325–0.525 / v 0.563–0.67，
头部网格塌成一条 v = 0.67，图集里没有它们的页。Unity 里渐变是按源 UV 滚的，所以在图集 UV 上怎么调参数都不会对。

做法：把该材质子网格的 UV0（half2）原地改成 Unity 源 UV，文件大小不变。RE 子网格的顶点与 blend 里该材质所有部件的去重顶点做相似配准
（Blender (x, y, z) → RE (x, z, −y)，先按顶点数挑对象组合）；**只有双射且最大残差 < 1e-4 才写**。RE4 的 8 个网格（480 / 840 顶点）和
MHWs 的 1 个（1320 顶点）都被单一相似变换命中，残差约 1e-7。

后果：lilToon 包的身体 Mesh 从此和基础包不同。以后基础包再改 Mesh，要在两个包各自的 Mesh 上分别打补丁（重定向一轮第 7 节；
r13 的短裙补丁就是这样落到 lilToon 包上的，补丁位置和数值相同）。

Unity 里这层是 0.7 透明（`lts_twotrans`）。RE4 用私有常量 ATOC + 抖动 alpha 模拟；MHWs 没有透明补丁，做成不透明。

## 4. 材质转换与 MDF 写出坑

- 底包的材质名（`KS_*`）不是源材质名。`apply_liltoon.py --name-map` 用网格构建报告里的"源材质→类"表把 MDF 材质名映射回源材质名。
- 5 个材质不在 `Character_Detail` 上（4 个 `Env_Default_Emissive`、1 个 `Character_Default`）。`--convert` 把它们换成模板 `Character_Detail`
  材质（`KS_Mint_P2_Cutout`）的深拷贝，保留名字、顺序、本页的 BaseDielectric / NormalRoughness(Cavity) / ATOC(SSS) 贴图和 `AlphaTestRef`。
- **MDF 写出坑**（`runtime-rejected` → 修复后 `runtime-confirmed`）：RE Mesh Editor 0.66 写 MDF 时，`GPUBufferOffset` 非 0 就沿用读入值。
  转换改变了材质的贴图表 / 参数表大小以后，旧偏移错位，整个 MDF 读不回来，游戏里这个展示模型**一直转圈加载**（游戏没有崩溃）。
  修法：写之前把所有材质的 `GPUBufferOffset` 置 0，让写出器重算；每个写出的 MDF 立刻用同一解析器读回，核对材质名列表。
  技术合同里 MDF 写出器一段讲的是同一字段的另一面（没有 GPBF 块时不重算）。
- `--null-detail` 这次清掉的是模板继承的 `Leather6` 细节，不是 RibStitch：要查每个材质的 `DetailMap`，不要按贴图名找。
- `--replace-root` 可重复（底色 ALBD 一次，Emission1 网格一次）。`Character_Hair`（头发）不支持，保持原样。
- 结果：lilToon 73 处；母材质不支持 19；没有特性 14（脸）；不在清单里 22（原版残留材质）。

## 5. 借槽测试锁定角色的展示模型

测试存档里 Krauser 的展示模型和佣兵 Krauser 都没解锁。做法（诊断包，测完按哈希卸载，`case-derived`）：

1. 把 Krauser 的展示模型预制体（`figuremodel_figure01_390.pfb.17` = chf700 展示路线、`figure01_380` = chb700 战役路线）复制到一个
   已解锁槽位的路径（这里用威斯克 `figure00_100` 和艾达 `figure00_080`）。
2. 预制体里的对象名 `FigureModel_Figure01_3x0` / `Figure01_3x0_Body` 改成槽位自己的名字（同长度 UTF-16，原地替换）；动作路径不动。
3. 覆盖式安装，进 Extras 看对应槽位。

限制：换槽后**头发网格不显示**（chf700_20 / chb700_21）。原版 SSF 底包换槽后也一样，所以是换槽的副作用，不是材质问题。
这只验证展示路线的外观，不验证战役 / 佣兵路线，也不能当作 Krauser 槽位本身的加载证明。

## 6. 实机结果（展柜，借槽）

翅膀刃片上青色六边形和渐变按时间流动（两帧对比）；Point 圆盘发光；外套浅青、连体衣黑底青线、长袜白底青色全息块、鞋底蓝。
同角度的原版 SSF 底包是全白外套 + 黑翅膀。交付包与实测包只差 modinfo 和清单。

截图：启动时弹出的一个 UAC 对话框挡在游戏窗口前（它可能属于别的会话，没有去处理）。改用 `PrintWindow(hwnd, PW_RENDERFULLCONTENT)`
截游戏窗口本身，窗口被遮挡也能截到游戏画面。

## 7. 私有母材质路径：每个角色一个，每次重建一个

WatchCat 案例已经说过"每个角色一个私有母材质路径"。这里补两条：

- 路径名同时带层版本和角色后缀（`_r8_ssf`、`_r9_rsl`），这样同时安装的 Mod 不会共用一个文件，旧包和新包也不会争同一个路径。
- MHWs 游戏更新后重建的母材质换了新路径（r5→r7、r6→r8，同长度，原地改 MDF 里的字符串），见 MHWs lilToon 案例（`games/monster-hunter-wilds/cases/KARIN_LILTOON_VARIANTS.md`）。

## 8. 换底

r12 的 lilToon 包是用换底工具从 r11 lilToon 包生成的（带入 65 个基础包改动的路径），lilToon 层与实机过的版本逐字节相同。
工具的检查项见重定向一轮第 7 节。r13 改的是 Mesh，而 lilToon 包的 Mesh 与基础包不同（第 3 节），所以不能换底，
而是在 r12 lilToon 包自己的 Mesh 上打同一个短裙补丁（位置和数值相同，其余条目逐字节不变）。
层不变不等于组合实机过：两个组合都是 `offline-accepted`。

## 9. 本机"简单测试"的做法（RE4）

- 简单测试 = 只看 Extras 的展示模型（奖励内容 → 游戏模型 → 被替换的模型），拉近、旋转截几张。不进佣兵、不进主线，除非明确要求实战。
- 佣兵一局打完会写存档（见 [LEON_RAMUNE_SALTLINE.md](LEON_RAMUNE_SALTLINE.md)：解锁了一个关卡、记了一条纪录）。
- **主菜单会记住上次的位置。** 照着上次的按键序列盲按会走偏（Ramune 测试就这样误入了佣兵）。每一步菜单操作后都截图确认。
- 窗口可能被别的窗口挡住：用上面的 PrintWindow 截图。
- 测试用覆盖式安装，测完按哈希卸载，不留在游戏目录里。

## 被否定的假设

| 假设 | 为什么错 |
| --- | --- |
| 图集 UV 能承载 Emission1 的渐变滚动 | 发光子网格的图集 UV 是退化的（挤成一小块或一条线） |
| 写出器会重算 `GPUBufferOffset` | 只有值为 0 才重算；非 0 时沿用读入值 |
| 模板继承的细节只有 RibStitch | Krauser 的模板带的是 `Leather6` |
| 换槽后没有头发是 lilToon 改坏了 | 原版底包换槽后同样没有头发 |
| 图集底色已经代表 Unity 的颜色 | Main2nd / Main3rd 和 HSVG 都不在图集里 |

## 未观察

- 原槽位（Krauser 自己的展示模型）、战役、佣兵里的 lilToon 外观；头发的 lilToon（`Character_Hair` 不支持）。
- r12 / r13 lilToon 组合的加载与外观。

## 最小复现检查

1. 对每个写出的 MDF 用同一解析器读回，材质名列表与写出前一致；转换过的材质 `GPUBufferOffset` 是写出器重算的值，不是旧值。
2. 发光子网格的 UV0 改写报告：双射、最大残差 < 1e-4、文件大小不变。
3. 每个 Unity 材质列出 HSVG、Main2nd、Main3rd、金属度贴图是否为默认值；不是默认的，检查图集里有没有烤进去。
4. 借槽诊断包：预制体里只有对象名字符串变了，长度相同；测完按哈希卸载。
