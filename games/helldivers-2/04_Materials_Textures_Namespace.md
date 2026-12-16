# 材质、贴图、UV 与私有资源 ID

本文讲《绝地潜兵2》角色替换里的 UV 语义、DDS 编码、透明与自发光、draw / section 路由、Material / TextureMap
私有命名空间、贴图预算和 Armor LUT / splat。

方法来自 New_SR24（[案例](case-studies/New_SR24.md)），并由 [Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)、
[SSF](case-studies/Karin_SSF_FS37_SC15.md) 补充。证据口径：

- 工具和序列化行为只对当时的工具版本成立（`build-sensitive`）。
- New_SR24 等案例里的 ID、尺寸、数量、阈值都是 `case-derived`，不能抄到新项目。
- 实机结论随条注明证据级。用户截图可以推翻全部静态材质闸门。

按症状查表见 [排障手册](07_Troubleshooting_Playbook.md) §4–§5。

## 1. 五个独立的责任域

材质问题先拆成五块：

```text
UV 语义
贴图编码与像素
shader / child 参数
draw / section 路由
Material / TextureMap 资源 ID
```

- 看到发黑、过曝或透明异常，不要马上重做 atlas。一个候选只改一个责任域：先做单变量探针，再并入最终闭包。
- 模型按数值 Material ID 引用材质，不看 Blender 里的显示名；child Material 同样按数值 TextureMap ID 引用贴图。
- 源贴图的来源要由实际的材质节点 / 绑定、UV ROI 和文件哈希证明，不看同目录的文件名。磁盘上「看起来配套」、
  但材质并没有绑定的 normal / control 可能是废弃或错误的资产，要先做像素 / ROI 审计（SSF v1 头发偏暗就是这样，
  见 [排障手册](07_Troubleshooting_Playbook.md) §4）。
- AQ 的 load / save 只证明资源能解析、能重新序列化，不证明颜色、透明、光照和运行时的 draw 正确。

## 2. 先冻结材质与 draw 合同

每个 Unit、LOD、RawMesh 记录：

```text
raw_mesh_count
material_section_count
ordered list of (material_id, start_index, index_count)
total index coverage
child material parent / variables / texture references
```

### 2.1 材质槽与崩溃

- 替换 LOD 的材质槽或 section 数超过目标原生合同，可能一启动就崩溃。
- 新外观的分组在参考 / 目标允许的 section 内拆分或复用，不能随意增加 Blender 材质槽。
- 所有 LOD 都要查，只看 LOD0 会漏掉切换距离时的错误。
- AQ 导入旧 patch 时可能恢复不出原生的材质槽 ID，生成的槽位名不能当 ID 证据；要解析 Unit 里的数值 ID 和 draw range。
- 隐藏 / 回退网格可以带事先声明的原版材质作为哨兵。闸门锁定精确的 Unit / LOD / 位置 / 次数，不要一刀切禁止所有原版材质。

### 2.2 锁完整的三元组

闸门逐 LOD 比较：

```text
(material_id, start_index, index_count)
```

并验证 section 数、顺序、连续覆盖、无重叠、无越界。如果这次修复只该改材质路由，还要证明：

- 只改了预期数量的 64 位 Material ID 字段。
- GPU、stream、indices、UV、position、weights、BoneInfo 都没变。
- AQ 回读的 material table 与 raw-material table 匹配。
- 输入三件套的哈希没变。

New_SR24 V21 的 Head 每级 LOD 最终是 `(0,54882)` 和 `(54882,3324)` 两段，虽然都走同一个不透明脸部材质，
仍保留两个 draw。旧脚本硬编码的 `54879` 被闸门拒绝。这些数值不要抄到新项目。

## 3. UV 层存在不等于语义正确

当前验证过的不透明角色路线：

| UV | 语义 |
| --- | --- |
| UV0 | BaseColor / 角色 atlas |
| UV1 | gore / size 等附加效果数据 |
| UV2 | decal atlas |

三层都要验证 loop 数、有限性、取值范围、面的实际落点，以及各 section 与各 LOD 之间是否一致。HD2SDK 的
「复制三份 UV」只保证数量和布局，不会自动给出 UV1 / UV2 的语义。

把 UV0 复制到三层、或把后两层清零，基础颜色可能正常，但不能据此宣称支持 gore、血、污渍或 decal。O44 的 Advanced
材质是 `WoundPaintingEnabled=0`，UV1 / UV2 全零，所以 New_SR24 的基础材质不能宣称支持玩家血液、虫族粘液、
酸液或环境覆盖层。

换 parent 之后，要重新读取目标 parent shader 的分量映射。Advanced 常从 UV0 取作者 atlas，不代表 Armor LUT 也从 UV0
取同一张颜色图。已观察到 Armor LUT 用 UV0 取 BaseData / ID 遮罩、UV1 取动态 tiler、UV2 取 DecalSheet
（见 §13）。具体下标属于 parent shader 和游戏 build 的约定，不要凭这个案例写死。

## 4. BaseColor 与数据贴图的色彩空间

- BaseColor、肤色、衣服颜色通常用 `BC7_UNORM_SRGB`。
- NAR、normal、control、mask 按 shader 合同用线性格式，例如 `BC7_UNORM`。
- 只指定输出格式不一定够。源图没有明确的 sRGB 元数据时，`texconv` 要显式加 `-srgb`。
- 编码后重新解码 DDS，在固定的 alpha / ROI 下和源图比较；只查 DDS 头不够。

```powershell
texconv.exe -y -f BC7_UNORM_SRGB -srgb -w <W> -h <H> -m 1 `
  -o <fresh-output-dir> <source.png>
```

New_SR24 的错误路径把源图平均亮度 `102.80506` 抬到约 `139.7`，正确路径解码为 `102.81463`。这些数只说明要做像素回读，
不是通用阈值。

## 5. 稀疏 alpha 与 `-sepalpha`

RGBA 的 alpha 很稀疏时，BC7 联合压缩会让低 alpha 区参与 RGB 端点的选择，遮罩外的 RGB 变黑或变白。这时
material ID、UV、shader 可能全都正确。

处理：

1. 用 `texconv -sepalpha`。
2. 在两个新目录里分别编码，要求 DDS 逐字节一致。
3. 检查 format、尺寸、mip、头和数据。
4. 解码后分别比较遮罩内、遮罩外的 RGB 和 alpha。
5. 补丁只改目标 TextureMap 的 GPU 数据区间。

```powershell
texconv.exe -y -f BC7_UNORM_SRGB -srgb -sepalpha `
  -w <W> -h <H> -m 1 -o <fresh-output-dir> <source-rgba.png>
```

New_SR24 的脸部补光贴图编码时没加 `-sepalpha`，游戏里 Head 出现大片黑白。重新编码后只替换对应 TextureMap 的
GPU 区间，Material、ID 和槽位都不变。

## 6. 逻辑不透明的 BC7 alpha

源图 alpha 全是 255，不保证 BC7 回读还是 255。New_SR24 用普通 BC7 编码时曾解码出 alpha 251，可能重新触发
不想要的半透明 / 裁切。处理路线和稀疏 alpha 的 `-sepalpha` 不同：

1. 先把输入 alpha 明确写成 255。
2. 用穷举 BC7 搜索并提高 alpha 权重，例如 DirectXTex 的 `-bc x -aw 1000`。
3. 解码 DDS，要求 alpha 的 min / max 都是 255；同时记录 RGB 的 PSNR / ROI，防止只顾 alpha 损伤颜色。
4. 隔离编码两次，记录命令、工具哈希和输出 DDS 哈希。

## 7. 「Transparent」只是个名字

透明策略按实际 alpha 和目标 shader 决定：

- 统计 alpha 的 min / max、分位数和低于 cutoff 的像素数。
- 只统计目标面 / UV 实际用到的区域。
- 区分真镂空、浅半透明、全不透明，以及 alpha 被 shader 当成别的数据。
- 游戏不支持浅半透明时，几乎不透明的面片通常走 opaque。
- 对象名 / 材质名带 `Alpha` 或 `Transparent`，不是 AlphaClip 的证据。

New_SR24 的刘海最低 alpha 是 `0.996`，没有低于 `0.5` 的像素；最终四级 LOD 都走 opaque，模型里 AlphaClip 的引用数为 0。
早期的私有 AlphaClip 只是诊断阶段的做法，后来的实测推翻了这个假设。

## 8. 自发光、atlas alpha 与 AO 分开诊断

同一张 atlas 的 alpha 在 parent shader 里可能是自发光遮罩，而不是透明度。推荐顺序：

1. 读 parent / child 参数和 TextureMap 各槽的语义。
2. 统计 atlas alpha 的覆盖。
3. 只把自发光强度改成 0，其余字节冻结。
4. 单独修 sRGB。
5. 最后才改 alpha 或 parent。

O44 的 Advanced 材质里，颜色 / 自发光遮罩和强度 `20/30` 叠加上 C4 的非零 alpha，造成全身青白过曝。这不是单纯的
「贴图太白」。

### 8.1 换 parent 时要重新定义 alpha

同一个 TextureMap 的 RGB 能复用，不代表它的 alpha 在另一个 parent shader 里也能复用。Advanced 的 Color / Emission
atlas alpha 可能是补光或自发光遮罩；Armor LUT 的 DecalSheet alpha 可能直接控制作者颜色的覆盖。前者原样接到后者，
低 alpha 区就会露出 LUT 的金属底层，即使 RGB、UV、Material ID、命名空间和 LUT 全都正确。

处理：

1. 分别记录源槽和目标槽对 RGBA 四个通道的语义，不能只记贴图名。
2. 解码并统计全图和实际 UV ROI 的 alpha min / max、0 和 255 的像素数、分位数。
3. 目标 draw 逻辑上应全不透明、源 alpha 只是旧 shader 的数据时，做一份独立的不透明 Decal：RGB 保持，输入 alpha 固定 255。
4. 用保 alpha 的 BC7 编码（§6）并回读，要求 alpha min / max 正好是 255，同时记录 RGB 的 PSNR / ROI。
5. 补丁只改目标 TextureMap 的 GPU 数据；已验证的 Material、UV、LUT 和 Texture main 元数据保持不变。
   从归档反提取出的 DDS，`miscFlags2` 可能继承旧容器，和 texconv 输入头不同。验证锁定接口和像素数据即可，
   不要为了追求整份 DDS 哈希一致，在没证据的情况下改写元数据。

New_SR24 V24 的 2048² 头部 atlas RGB 完整，但 alpha 有 88.4498596% 为 0、最大只有 191、没有 255。从 Advanced 换到
Armor LUT 后，头发 / 眼睛 / 耳朵因为 Decal 覆盖缺失变成深灰金属（`runtime-rejected`）。V25 只把头部 Decal 的 alpha
固定为 255，解码出的 4,194,304 个像素全部是 255，RGB PSNR 60.3167 dB，其余资源不变（`offline-accepted`，未部署）。

### 8.2 动漫脸「脏」不一定是 AO

- 先确认 NAR 里的 AO 是否本来就是中性的。
- 把 diffuse 梯度、动态光、AO 和自发光拆开做 A/B。
- 用只含皮肤的遮罩，排除眼睛、眉毛、嘴线和刘海，做 ROI 像素闸门。
- 在强阴影和中等光照两个场景里做 ROI 统计，防止修暗处时把正常光照下的脸烧白。
- 不要长期用自发光抵消阴影，换个光照脸就会比身体亮。

New_SR24 的低强度脸部补光在离线强阴影下有效，游戏里脸却过亮。最终只把脸部自发光一个 float32 从 `0.18` 改成 `0`，
其他材质和 GPU 数据都不变。

## 9. 确定性的私有资源命名空间

两个 Mod 串贴图，根因通常不是 Unit ID，而是复用了参考 Mod 的本地 child Material 或 TextureMap ID：加载顺序决定
同一个 ID 最后解析到哪份数据。旧的 New_SR24 候选完整复用了 O44 的 2 个 child Material 和 6 个 TextureMap ID，
Unit ID 虽然不冲突，仍按加载顺序串了贴图。最终改用私有命名空间，4 个 Material + 10 个 TextureMap（具体 ID 不能复用）。

### 9.1 哪些要私有化

- 自定义的 child Material。
- child 引用的所有本地 TextureMap。
- 脸部、透明件、mask 等新增资源。
- 从参考 Mod 复制、但数据会改动的任何本地资源。

通常只共享已确认的原版 parent Material 引用，不修改原版 parent 本身。

### 9.2 稳定的 ID

给资源建立带版本的语义路径，例如：

```text
mods/<author>/<mod>/<version>/materials/<semantic>
mods/<author>/<mod>/<version>/textures/<semantic>
```

（按槽位组织时也可以用 `mods/<author>/<character>/<slot>/<version>`。）用和游戏一致的 Murmur64A 生成 64 位 ID，
清单里记录类型、语义、名称、旧 ID 和新 ID。不要随机生成；不要只改模型里的 Material ID 而漏改 child 里的
TextureMap 引用。

### 9.3 精确替换旧版时可以沿用旧 ID

同一批私有 ID 只有在下面四条同时成立时才能沿用：

1. 新包明确替换同一个 Mod 的旧版，而不是和它共存。
2. 游戏里装着的旧三件套逐份匹配已诊断过的那个版本的哈希。
3. 碰撞扫描只排除这一个即将被替换的三件套，其他归档全部扫描。
4. 打包 / 部署合同明确禁止新旧两版以不同的 patch 编号同时启用。

任何一份已安装文件的哈希变了、旧版可能有残留、普通的并存升级，或者作者证明不了版本来源，都要新建命名空间，
从 Material / TextureMap 闭包重新编译。Umbrella v2 的同槽替换是这个例外的离线案例（`offline-accepted`），
不代表「同一作者永远可以复用 ID」。见 [Umbrella 案例](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)。

SSF v4 虽然和 v1–v3 属于同一项目，普通升级时仍新建了带版本的命名空间，封包时重新扫描当前已安装 patch 的 TOC，
之后经用户实机验收（`runtime-confirmed`）。可复用的结论是「新版本默认用新命名空间，发布时扫描当前外部状态」，
具体 ID 不能复用。见 [SSF 案例](case-studies/Karin_SSF_FS37_SC15.md)。

### 9.4 两级碰撞扫描

同时检查：

- 完整的 64 位 ID。
- high32 / ShortID / thin ID。

扫描范围：最终候选、提供参考 Unit 的 Mod、其他参考 Mod、当前游戏安装的资源、工作区里的其他 Mod 和历史候选。
任何解析错误都让审计失败；只有本候选及其往返输出目录可以列为允许的根目录。

迁移后要求：

- 参考 Mod 的本地 ID 不再出现在模型材质或 child 的贴图引用里。
- 每个本地 TextureMap 引用都在最终归档里闭合。
- 每个运行时 Material 都被模型正确引用，或明确标为有意不引用。
- 完整 ID 和 high32 冲突都为 0。

## 10. 构建顺序也是合同

通用顺序：

```text
visible Unit compile
-> complete visible/hidden Unit merge
-> special Head draw/material
-> private face/special material
-> all child/texture private namespace migration
-> alpha-data-driven opaque/AlphaClip rewrite
-> frozen final material closure
-> final integration audit
```

每一步声明输入资源数、预期的 ID 出现次数和允许的变化量，计数对不上就失败停下。

命名空间迁移的中间产物可能只用来证明 ID 改写，不一定含完整的最终材质。最终合并要选明确冻结的那份材质闭包，
不要选文件时间最新的产物。

## 11. AQ 往返的分层

- **Material / TextureMap**：当前工具链可以做 AQ load-save，并要求适用的数据逐字节一致。
- **Unit**：`Unit.Save()` 会规范化偏移和材质槽元数据，不适合作为任意旧 Unit 的通用字节一致性闸门。
  只做 load，验证语义，同时要求 Unit 数据与已独立审计过的源一致。
- **归档**：最终三件套验证资源 key、精确集合、引用闭包、整档往返、输入不变和第二次独立构建。
- 空的 `.stream` 是合法文件，不能省掉。

AQ 的写入 / 往返任务必须串行。共享 TEMP 被争用时出现过 `all_resources_aq_validation_byte_exact=false`、`OSError 22`
和部分资源失败。必要时隔离 `TEMP/TMP`。失败的报告保留，重新生成 r2 / r3，不覆盖；失败任务的输出即使碰巧同哈希，
也不能当作绑定证据。运行细节见 [工具与脚本](08_Tools_And_Scripts.md) §5。

## 12. 贴图总面积预算

「单张不超过 4096」限制不住一个 Mod 同时带好几张大图。项目要求「全部贴图合计不超过 4096²」时，主闸门按包里
不同的私有 TextureMap FileID 汇总，不能让每个语义分类各拿一份 4096²：

```text
total_local_pixels
  = sum(width * height for each distinct packaged private TextureMap FileID)
total_local_pixels <= project_total_limit

semantic_pixels[k]
  = sum(width * height for each counted texture whose semantic == k)
sum(semantic_pixels.values()) == total_local_pixels
```

- 每个不同的私有 TextureMap ID 计一次，即使两个 ID 的 GPU 数据相同。只有先改写引用、真正去重之后才能少计。
- BaseColor、Normal / NAR、Data / Control、Emission、运行时 Material LUT 分别报小计，但小计不能代替总预算；
  不要把压缩后的字节数当像素面积。
- primary / secondary 引用完全相同的像素时，改写 child 引用，合并成一个本地 TextureMap，不要留两份重复的 DDS。
- 已经没有 Material 或 Unit 引用的诊断用 AlphaClip / 旧材质闭包要删掉；先证明引用数为 0，再移除资源。
- 降采样后重新验证 DDS 的 format、sRGB / 线性、mip、alpha 和关键 ROI。尺寸合规不代表内容正确。
- mip 链算不算进预算，由项目合同明确。本库默认的「4096²」指 base 级面积，显存 / 磁盘预算另算。
- 23×8 这类参数 LUT 是独立的语义，仍要计数，但不能拿它去抵 BaseColor 或 Normal 的预算。

案例（尺寸是 `case-derived`，算法可复用）：

| 案例 | 结果 |
| --- | --- |
| New_SR24 V22 | BaseColor `3072² + 2048² = 13,631,488`；Normal / NAR `4096² = 16,777,216`；Data `2048² = 4,194,304`；九张运行时 Material LUT 合计 `1,656` 像素 |
| Umbrella v2 | 11 个私有 TextureMap 的 base 级合计 `8,912,945 / 16,777,216` 像素；两张 2048² 主图和全部小依赖都计入，按严格总量合同 |
| SSF v4 | 11 个私有 TextureMap 合计 `4,718,641 / 16,777,216` 像素；两张 `2048x1024` 主图之外，停用的数据贴图和 shader 接口用的小贴图也全部计入 |

## 13. Armor LUT / splat 恢复的三层合同

迁移到 Armor LUT 不是「把 parent ID 换成 Armor LUT」。至少要分别证明三层：

```text
Unit UV ABI
  -> child/root Material ABI and static IdMasksArray/MaterialLut
    -> runtime HelldiverCustomizationKit -> Body -> Piece.MaterialLut
```

### 13.1 Material 与可见的接收者

- 原生 parent 是接口模板，不是中性的外观来源。克隆成私有 root 时，main / GPU 数据、thin ID 镜像、13 个槽 / 40 个变量
  等合同都要按当前模板重新测量。
- 从 Advanced 换到 Armor LUT 的 child，要重建完整的贴图槽和变量接口，不能只改 `ParentMaterialID`。
- 动漫脸可以在用户明确接受「这个 draw 没有 splat」时保留 Advanced child，避免 splat / AO 污染脸部，但这不是默认的
  完成条件。头部 / 头盔也要接收 splat 时，给头部重建混合型（hybrid）child，保留干净的脸部 atlas，
  并单独证明头部的 UV1 / UV2 和运行时 Helmet Piece 的 LUT。
- `IdMasksArray` 权重全零意味着回退到第 0 行。实际遮罩要和静态 LUT 一起审计，不能凭主导行的预览推断硬选择。

### 13.2 UV1 要有可用的坐标

声明了 UV1 / UV2 不等于有坐标。常量 `(0,1)` 会让目标采样退化。shader 证据要求身体有 UV1 时：

- 只选用目标身体 Material 的顶点，拒绝与脸部 / 其他 Material 共享的顶点。
- 用连续投影或已证明的源 UV 通道；相同的 float32 position 必须得到相同的 float32 UV，避免 Unit / LOD 接缝。
- 每个非退化的 3D 三角形都检查 UV 面积；完全退化和接近退化的都应为 0，或有明确的例外。
- main patch、stream、GPU 的长度保持不变；只允许被选顶点的目标 UV 分量字节区间变化。

New_SR24 V22 沿用了 O44 上搜索并验证过的全局斜投影基向量（作为方法），但对 SR24 的 10 个身体 Unit、40 个 mesh、
552,428 个顶点和 604,864 个三角形重新做了独立的退化闸门。具体基向量和计数不能抄到别的模型。

### 13.3 UV2 要让 DecalSheet 的作者颜色可达

连续的 UV1 只证明血 / 虫液 / 天气的 tiler 有坐标，不证明作者颜色 atlas 被采样了。从 Advanced 换到 Armor LUT 后，
如果干净的身体统一变成灰、银或黑色，而调 LUT 仍能改变金属度 / 粗糙度：

- 先从目标 shader 证明 DecalSheet 读的是哪个 Unit UV 分量，以及有没有严格的 `(0,1)` 开区间检查。
- 测量被选 Material 的实际 UV 值。常量 `(0,1)`、`(0,0)`，或只在结构上声明了、实际全填零的通道，都不是有效的 atlas 坐标。
- 源 Advanced 的作者 atlas 由 UV0 驱动、目标 Armor LUT 的 DecalSheet 由 UV2 驱动时，在没有跨 Material 共享顶点的前提下，
  可以按材质范围把 UV0 的字节复制到 UV2；UV1 保留专用的连续投影。
- 证明 main / stream、GPU 长度、UV0、UV1、模型和非目标 GPU 字节都不变，且每个目标 UV2 与源 UV0 逐字节一致。
- 干净颜色仍然要实机确认。Material / Texture / LUT / SDK 往返全绿，不能证明采样分支真的执行了。

### 13.4 Piece.MaterialLut 是运行时层

- 从当前游戏的 customization / armor-set 快照枚举所有相关的 kit type 和整套 Piece。按 kit type、体型、槽位、层统计
  每个非零 `MaterialLut` 的全局引用。至少查 armor 的 `kit_type=0` 和 helmet 的 `kit_type=1`，不要从「身体已恢复」
  推断头盔也覆盖到了。
- 只有影响范围已经证明并被接受的目标 ID 才能同 ID 覆盖。不要覆盖被广泛共享的 `PatternLut`。
- 每个目标保留自己的原生 ID 和 DDS 容器合同。可以填入经验证的源 LUT 的像素 / mip 内容，但不能把参考 Mod 的资源 ID
  带进发布包。
- 目标和源的 DDS 接口要完全匹配。目前见到的 Armor LUT 多为 `23x8`、5 个 mip、`R16G16B16A16_FLOAT`，游戏更新后要重审。
- 完整的覆盖映射要对应到 armor kit / 包、armor-set 快照的哈希、精确的 Piece 范围、正引用计数、原生目标 DDS 和归属报告。
- 注入后反提取每个目标 DDS，要求与选定内容逐字节一致；其他旧资源的数据全部保持。

### 13.5 New_SR24 V22–V25 的结果

| 版本 | 改动 | 结果 |
| --- | --- | --- |
| V22 | 贴图预算；身体换到 hybrid Armor LUT；身体连续 UV1；9 个运行时 LUT 同 ID 覆盖 | 离线全过；游戏里全身深灰金属（`runtime-rejected`）：只修了 UV1，漏了 DecalSheet 读的 UV2 |
| V23 | 唯一改动：10 个身体 Unit / 40 个 mesh / 552,428 个顶点做 UV0 → UV2 复制 | 用户确认身体干净颜色和 splat 恢复（`runtime-confirmed`，仅身体） |
| V24 | 头部另做 1 个 Unit / 4 个 mesh / 59,300 个顶点的 UV1 和 UV0 → UV2；补上独立的 Helmet LUT | 沿用了 Advanced 的 alpha，头发 / 眼睛 / 耳朵露出金属底层（`runtime-rejected`） |
| V25 | 只用一张贴图的数据修复头部 Decal 的 alpha 覆盖（§8.1） | `offline-accepted`，未部署、未实机复验 |

身体和头部要分别证明坐标可达、通道语义正确。完整的血 / 虫液 / 酸液 / 天气矩阵都还没通过。

## 14. 发布前核对

```text
[ ] 每级 LOD 的 section 数不超过目标合同
[ ] 每个 draw 的 material_id / start / count 精确，覆盖合法
[ ] 每张源贴图由实际材质绑定、UV ROI 和文件哈希证明；没有误用未绑定的邻近文件
[ ] UV0 / UV1 / UV2 的数量和语义分别通过
[ ] BaseColor 是 sRGB，数据贴图是正确的线性格式
[ ] 稀疏 alpha 的 BC7 已评估或使用 -sepalpha
[ ] DDS 解码后的像素和 ROI 比较通过
[ ] 每类语义的 base 级像素面积，以及总面积，不超过项目预算
[ ] 逻辑不透明的 BC7 BaseColor 解码后 alpha 仍满足不透明要求
[ ] 自发光、强度和 atlas alpha 的组合已审计
[ ] 跨 parent 时源 / 目标 alpha 的通道语义分别证明；Advanced 的自发光 / 补光 alpha 没被直接当成 Armor LUT 的 Decal 覆盖
[ ] AO、diffuse、动态光、自发光已分开诊断
[ ] child Material / TextureMap 全部私有化
[ ] 完整 64 位和 high32 / ShortID 冲突为 0
[ ] 模型 -> Material -> TextureMap 引用闭合
[ ] 参考 Mod 的本地 ID 不再出现在结构引用里
[ ] Material / TextureMap 的 AQ load-save 通过
[ ] Unit 只做 load，并独立核对数据一致
[ ] 整档三件套往返通过
[ ] 两次串行的独立构建逐字节一致
[ ] 所有输入的哈希前后不变
[ ] 离线通过没有写成实机通过
```
