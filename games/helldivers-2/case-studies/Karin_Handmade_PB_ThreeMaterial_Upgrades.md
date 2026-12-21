# 案例：三个手工 PB Mod 升级成三种材质（PicodraTech / Riptide / UnendingFlame，2026-12）

三个已有的手工 Karin Mod（原生材质、PhysBone Runtime PB Lua 0.7）按
[编译与部署](../05_Compilation_Merge_Package_Deploy.md) §9.1 升级成一个 Arsenal 包里的三种材质：lilToon（默认）/
lilToon+血迹 / 原版。几何、绑定、肩型、权重、LOD 和物理一律不动。流程见 §9.2；UnendingFlame 同时从 CPR-80 挪到
BFM-220「铁甲」，方法见 §9.3。

**状态**：三个包都由 agent 在构建机上离线构建并跑完全部闸门（2026-12-19，`offline-accepted`），**没有部署，没有进
游戏**。lilToon 的样子、虫液颜色、BFM-220 的运行时换装都还没人实机看过。

工作目录 `cc-hd2-upg3`（流程说明 + 三个子目录 `pt` / `rt` / `uf`），在构建机 D 盘根目录，不同步。成品在同步目录
`Mods\HD2\Karin_picodra_O44\Output`、`Mods\HD2\DS42\Output`、`Mods\HD2\UnendingFlame_Replace_BFM220\Output`。工具链：
Blender 4.3.2（独立配置目录）、材质工坊 `liltoon_hd2_next` 0.4.111、Unity 2022.3.22f1、ltsplat（WatchCat 那一轮的工具，
见 [WatchCat → CPR-80](WatchCat_CPR80_lilToon_Splat.md)）；游戏 build 25480438（本机）。三个源 VRM 的 meta 都禁止修改和
再分发，所有成品仅自用；本文不含网格、贴图、截图或工具代码。

## 1. 结论

- **手工 Mod 可以只换材质、不碰几何。** 唯一的 Unit 改动是材质工坊要求的 UV0–2 加宽（`.xy` 逐字节不变）；原生 shader
  只读 `.xy`，所以原版选项看到的输入和以前一样。
- **手工 UV1 是不是 tiler，决定要不要 Model_Splat。** PicodraTech 和 UnendingFlame 的 UV1 本来就是原生密度的 tiler，
  三个选项共用一个 Model；Riptide 的 UV1 是 atlas UV，要生成 Model_Splat。用 ltsplat `check-uv1` 判断，别凭印象。
- **画不进 atlas 的材质单独放。** 半透明雨衣（Riptide）留在 lilToon 材质文件夹里、按原样拷贝；UnendingFlame 的胯部
  透明材质 UV 不在 atlas 空间，放进每个选项都引用的 `Material_Shared`。
- **换甲只改 TOC 和别名。** UnendingFlame 的 23 个 CPR-80 Unit 变成 25 个 BFM-220 行，payload 一字节不改；原生材质的
  运行时 LUT 注入换成 BFM-220 自己的 LUT id（字节相同）。

## 2. 三个包

| 项 | PicodraTech → O-44 | Riptide → DS-42 | UnendingFlame → BFM-220 |
| --- | --- | --- | --- |
| Unit / Lua profile | 25 / 7 | 24 / 4 | 25 / 4（由 CPR-80 的 23 个重定向而来） |
| 手工材质 id | 2 个子材质，像素相同、自发光强度不同（20 / 30） | 1 个 atlas 子材质 + 1 个半透明雨衣 | 1 个 atlas 子材质 + 1 个透明胯部材质 |
| 加宽 | 11 个 Unit；14 个原样拷贝 | 11 个 Unit / 15 个 stream；13 个原样拷贝 | 9 个 Unit / 9 个 stream；16 个原样拷贝 |
| `check-uv1` | 可用：0.709 UV/m（原生 1.02 倍），带内 96% | 不可用：0.194 UV/m（0.28 倍），带内 9% | 可用：0.696 UV/m（1.00 倍），带内 95% |
| UV1 决定 | keep，共用 Model | generate（ABF，0.697 UV/m，带内 99.9%），Model_Splat 只差 UV1.xy | keep，共用 Model |
| lilToon albedo | 手工 DecalSheet 4096² | 手工 DecalSheet 4096² | 手工 DecalSheet 8192²（BC7 + mip 约 89 MB） |
| 正式包 | 66 842 132 B | 79 737 225 B | 171 820 754 B |

每个包另有一个仅测试用的 `…_SplatDebug_20261219.zip`，多一个「血迹调试」选项，和正式包同一个 Guid。三个包都连续打了
两次，逐字节一致；Riptide 和 PicodraTech 还从中间阶段整条重跑过一次，所有文件逐字节复现。

正式包 SHA-256：PicodraTech `3200cffd4cb69498717e08521771e8c62eb7e5287a51c906aee6c5041e5fb8a8`；Riptide
`ab7b43fbdf837195de34615120e5b240895bffa4a9d2f2d98847c87109575fe5`；UnendingFlame
`b738bd6011c8ed02202b3f44a0cf67f6a4289cc89798c924fe165023efc487b1`。

## 3. PicodraTech → O-44（先导）

- **UV 角色**：UV0 = UV2 = 颜色 atlas（DecalSheet 空间），UV1 是 tiler，每个岛 0.67–0.78 UV/m，接近原生 CPR-80 盔甲的
  0.6972 UV/m，原生 splat 本来就在它上面工作。所以不需要 Model_Splat，三个选项切换材质、共用一份几何。
- **两个材质 id**（`886b…` / `567d…`）：lilToon 的同一份材质 blob 绑两次（只差 8 字节名字），加宽、ltsplat、闸门都要
  两个 id 一起传。
- **共享 Unit**：胯、手臂、腿的 Unit 也被 DP-40、DP-11、TR-9 用，所以这个 Mod 也给这几套穿衣。升级前就是这样，没改。
- **atlas**：10 个格子按 NCC 定位，LOD0 面落在格子外为 0。Karin_Costume_DL 是修过图的副本（0.878），按网格位置 + 面数
  接受。
- **原版和 lilToon+血迹的差别是有意的**：手工原版绑了全零的污渍贴图（不要脏污）；lilToon+血迹用原生污渍 tiler，会出现
  脏污。README 写明。
- 第一次构建用了 `textureCompression` 0 的颜色 meta，albedo 成了 89 MB 的 RGBA8、材质 214 MB；换成 compression 2 的
  meta 后是 BC7（§9.2 的坑）。

## 4. Riptide → DS-42

- **UV 角色**：atlas 子材质的 UV0 = UV1 = UV2 = atlas UV（之前 DS42 的修复把 UV0 拷进了 UV1 / UV2），0.203 UV/m，约原生的
  0.29 倍，带不动原生密度的 tiler。`check-uv1` 判不可用，`--uv1 generate` 生成 Model_Splat；原版和 lilToon 两个选项保留
  手工 UV1（Armor LUT 的 tiler 读它）。
- **半透明雨衣在每个选项里都是原生的**。它的母材质（游戏的半透明 parent）只读 POSITION、NORMAL、TEXCOORD0、TEXCOORD15 和
  BLENDINDICES，从不读 TEXCOORD1。躯干 stream 里同时有 LOD0 的 atlas section 和 LOD1/2 的雨衣 section，生成 UV1 时雨衣顶点
  的 UV1 也变了，但雨衣不读它，不受影响。lilToon 文件夹里放一份逐字节相同的雨衣材质和贴图。
- **lilToon 主要在 LOD0 看得到**：除两条腿外，每个 Unit 只有 LOD0 画 atlas 子材质，LOD1–3 只有雨衣材质的 section。这是
  手工 Mod 自己的 LOD 结构，保持不变。
- **多出来的 Unit**：`c685929d146f37d9`（雨衣，绑定克隆自背心）不在 SDK 部件表里，但确实是 DS-42 盔甲 archive 的一行，保留。
  `cae35ee15168145f` 不属于 DS-42：唯一持有者是 RE-2310 的 archive，手工 patch 里它和 DS-42 的隐藏雨衣 Unit 逐字节相同，
  原生 DS42 源 patch 里也有，是手工 Mod 自己的选择。升级不改 Unit 集，保留它，README 列为冲突（Nyako 全甲包也带这个 id）。
- **atlas**：两个格子是同一张 UV1_B_Blue 的两种重着色（RGB NCC 0.69 / −0.15）。按网格位置接受，另加一个不看颜色的检验：
  格内面的 UV0 重心按格子映回源图空间，100% 落在 VRM 的 UV1_B_Blue 岛上（错位四分之一格的对照 55% / 46%）。
- **新做法**：AO 图放进 `_ShadowBorderMask`（材质工坊把它打进遮罩贴图）；源有三个 matcap，按 LOD0 面覆盖取前两个。
- **matcap 的 id 撞车**：材质工坊按 Unity GUID 派生贴图 id。Karin_matcap.png 在每个 Karin 包里都沿用同一个 GUID，Karin
  全甲 PB 包和 IAS 包已经用这个 id 装了不同的字节（第一次 id 扫描查出）。Riptide 把 matcap 换成本 Mod 自己的 GUID 打包，
  字节和导入设置不变。
- 源 unitypackage 的同步副本带 `.baiduyun.p.downloading` 旁文件（没同步完），改用另一条工作线已核对过哈希的副本。

## 5. UnendingFlame → BFM-220「铁甲」

- **重定向**（方法见 §9.3）：BFM-220 盔甲 archive 24 个 Unit + 头盔 1 个 = 25 行（角色：hidden 14、躯干 2、胯 2、左臂 2、
  右臂 2、头 1、左腿 1、右腿 1；体型：Stocky 9、Slim 9、Shared 7）。`pb_add_units` 加 25 行（4 行带 PB 别名），删掉 23 个
  CPR-80 行（无孤立 payload），`pb_lua_convert --extra-aliases` 写 4 份 profile。容器只多 4 行别名（+160 B）；不用
  `--extra-aliases`、把别名直接写进容器的另一条路得到相同字节。
- **BFM-220 有、CPR-80 没有的槽**：两件 hips accessory（Stocky / Slim）指向同体型的隐藏 CPR-80 hips armour payload（退化
  网格）；这两个 payload 本来就被一个 CPR-80 行共用，区段共享是对的。
- **不进合同的 Unit**：数据库里 BFM-220 的 kit 列了 25 件，第 25 件 `ea846ef460cc5ba0` 是 41 个 kit 共用的披风槽 Unit，不在
  archive 里，Mod 也从没换过它。
- **运行时 LUT**：三张 `Piece.MaterialLut` 注入（躯干 + 手臂、胯 + 腿、头盔）重写成 BFM-220 自己的 LUT id，只改 8 字节 id。
  数据库里这三个 LUT 只被 BFM-220 自己的 piece 引用（6 / 4 / 1）。
- **Slim 没有物理、腿是退化网格**，手工包就是这样，第一版保持；2026-12-21 起 Slim 有物理（见 §7）。
- **透明胯部材质**：胯部 Unit 单独一个 section 画透明子材质（游戏的透明 parent），3 712 个面 = 2 × 1 856 个 VRM Mat_Corset
  三角形；它的 UV0 在自己那张 512² 贴图的空间里，不在 atlas 上，lilToon 表达不了。放进 `Material_Shared`，每个 SubOption
  都引用。两个游戏 parent 都只读 TEXCOORD0–2 `.xy`，加宽后的胯部 stream 照样能用。
- **atlas**：8192² DecalSheet，2 730 / 2 731 px 网格，8 张图 NCC 0.956–0.996；Karin_Alpha 不在 atlas 里。Mat_Metal 不在 VRM
  的 UV 上，手工 atlas 把它画成一块纯灰（204, 204, 204），lilToon 靠金属 matcap 表现。
- **容器尾部**：先导包原样拷贝了容器尾部，prefix 长度是旧值，`find_container` 会拒绝（运行时只读 EOF footer，不影响运行）。
  这一包用 kit 的 `build_container` 重建，记录逐字节相同，prefix 长度是真值。
- **冲突**：旧的 UnendingFlame CPR-80 包、覆盖 BFM-220 的全甲 PB 包要停用。WatchCat CPR-80 包和它没有共同 id（6 张材质工坊
  贴图按内容寻址、字节相同），可以同时启用。

## 6. 还要实机看的

- 三个包的 lilToon（默认）选项：颜色和原版一致、阴影 / 边缘光 / matcap 的范围合理；Riptide 拉远后（LOD1+）以雨衣为主是正常的。
- lilToon+血迹：血迹出现；虫液颜色（WatchCat 第 1 轮显示成黑色，颜色兜底还没实机确认）；PicodraTech 的 lilToon+血迹会有
  脏污，原版没有。
- Riptide 的 Model_Splat：血迹分布在原生密度上，不出现大块拉伸。
- UnendingFlame：选 BFM-220 时 Stocky / Slim 都换装、头盔槽正确；CPR-80 恢复原版；原版选项没有摩尔纹（LUT 重键）。

## 7. 第二轮（2026-12-21）：发光强度和 Slim 物理

第一版实机看过后的结论：lilToon 发光偏弱，目标改为接近旧手工包的原生发光、略弱一点；Riptide 和 UnendingFlame
的 Slim 体型补上物理。

- **发光。** 在测试机上做了一个只用于对照的 zip（原版 + lilToon 线性 1.5 / 4.5 / 13.5 / 40），在 Arsenal 里放到配置最下面
  盖住正式包，飞船出生点重放同一组镜头动作截图。按发光核心像素数，40 和原版相当，13.5 约 70 %。PicodraTech 定为 20；
  Riptide 按 `rgb × a` 对齐（源 a = 0.5，rgb 40）；UnendingFlame 的源模型没有发光，不变。单位和标定方法见
  [材质文档](../04_Materials_Textures_Namespace.md) §14.4。lilToon 依旧没有泛光光晕，高强度下线条偏白。
- **Slim 物理。** Riptide（背心 / 躯干 / 雨衣）和 UnendingFlame（躯干 / 臀部 / 右臂）的 Slim 行改成 Stocky 的 TOC 克隆，
  共用已长骨的 payload，PB 配置用 alias 接上，profile 4 → 7 条；方法和坑见
  [编译与打包](../05_Compilation_Merge_Package_Deploy.md) §9.2 末尾。UnendingFlame 的合同里有物理的行变成 7 个，
  BFM-220 的 Slim 行经 CPR-80 的 Slim alias 落到 Stocky 配置。去掉孤立的 Slim payload 后，UnendingFlame 包从约 172 MB 降到 139 MB。
- **状态。** 发光值是实机对照得出的；新包本身（20 档、Slim 物理）只过了离线闸门，Slim 物理还要实机看。PicodraTech 的
  Slim 件有同样的缺口，没有补。测试结束后测试包从 Arsenal 库删掉、重新部署，配置和测试前逐项一致；测试时换下的盔甲也换回去了。

