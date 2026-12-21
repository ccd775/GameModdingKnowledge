# 材质、贴图、UV 与私有资源 ID

本文讲《绝地潜兵2》角色替换里的 UV 语义、DDS 编码、透明与自发光、draw / section 路由、Material / TextureMap
私有命名空间、贴图预算、Armor LUT / splat，以及 lilToon 材质加原生 splat。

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

### 13.6 原生动态 splat：权重从哪来、怎么铺（静态反编译，2026-12）

2026-12-18/19 对本机游戏 build 25480438（Steam 记录有一个待装的更新 25988413）的 Armor LUT parent
`0xf5ebd93181fdf00c` 做了只读 DXBC 分析，主 G-buffer PS 是 5 个 MRT 的那组。没有在游戏里跑。下面的寄存器、
常量、贴图和 UV 搭配是从字节码直接读的；「这是血 / 这是雪」之类的语义是推断。本节是 §13 三层合同下面的
shader 一层，不推翻 §13.1–§13.4 和 `HD2\RecoverArmorSplatLUT` 里 `hd2-armor-lut-splat-recovery` skill 的 UV / LUT / Piece 结论。

**权重是有名字的材质变量，引擎按实例拷进 `idata`。**

- 动态量一共 12 个：`blood_weights_positive/negative`、`bug_gunk_weights_positive/negative`、
  `weathering_dirt_weights_positive/negative`、`weathering_special_weights_positive/negative`（都是 float3），
  `weathering_special_case`、`frost_weight`、`burn_scorch_snow_melt_global_wetness`、`height_wetness_and_wash`。
- 它们在材质的 `c_per_object` 里有声明，但 PS 不读 cbuffer 里这份（RDEF 标 `[unused]`）。引擎把它们逐实例拷进
  per-instance 的 `idata`（`Buffer<float4>`），地址是 `instanceIndex * stride + c_per_object.ioffset`。
- 往哪个寄存器拷，由材质 GPU 数据里**每个 program 自带的一张 layout 表**决定：20 字节一条，
  `(name_hash, kind, 参数块里的源偏移, idata 字节偏移, size)`。
- `bug_gunk_minimum` 也有实例拷贝，但 PS 读的是 cbuffer 那份。
- parent 里这些权重默认全是 0，所以没被游戏代码碰过的静态材质不显示任何 splat。往这些变量写值的代码没找到
  （exe 加壳，名字和哈希都搜不到；数据侧的 Lua 里也没有）。
- 推论（血迹部分已由 §14.3 实机证明）：**一个材质只要自己的 `c_per_object` 声明了同名变量、layout 表把它们列进 `idata`，
  引擎就有地方写**；不需要是 Armor LUT。

**位置完全是程序化的，没有 splat 贴图、RT 或命中记录。**

- 方向权重：`W = sat(pos · sat(n) + neg · sat(-n))`，`n` 是**蒙皮前的 mesh 空间法线**（VS 直接把 NORMAL 传下来），
  所以 6 个轴跟着 bind 姿势的模型轴走，+Z 朝上。
- 冲洗 / 高度遮罩：`wash = sat(sat((z - hw.z) * 10) + 1 - hw.w)`，`z` 是蒙皮前的 mesh 空间 Z，`hw` 是
  `height_wetness_and_wash`。special 层另有一项用 `neg_special.z` 从脚往上填。
- 最后由 tiler 贴图在 **UV1** 上做阈值：`covB = sat(wBlood * B.a * 8 - 4)`，虫液同理，只是权重先和 `bug_gunk_minimum` 取大。
  布料吸收度高时阈值变软（`8 - 6p` / `4 - 3p`）。

**颜色公式**（`A` 是线性 albedo，`aB = B.a * covB`，`aG = G.a * covG`）：

```text
B = BloodTiler(uv1 * blood_scale * weathering_tile_factor)
G = BugTiler  (uv1 * gunk_scale  * weathering_tile_factor + 0.5)
A = lerp(A, A * (0.6, 0.016, 0.016), aB)            血：固定的暗红乘
A = lerp(A, blood_color^2.2, B.b * covB)            血：B 通道的色芯
A = lerp(A, A * (0.816, 0.835, 0.267), aG)          虫液：固定的黄绿乘
A = lerp(A, special_gunk_color^2.2, G.b * covG)     虫液：色芯
粗糙度 -> 0.1，specular -> 0.5（按 aB + aG）
法线：UV1 屏幕导数切线框架上的 tiler 法线，按 aG * gunk_normal_fade + aB * blood_normal_fade 替换细节法线
污渍：covD = sat(2 * (wDirt + D.a - 1))；A *= 1 - covD（只压暗，没有污渍颜色）；粗糙度 -> 1
```

当前 Armor LUT 的原生默认值：

| 变量 | 默认 | 变量 | 默认 |
| --- | --- | --- | --- |
| `blood_scale` | 0.25 | `blood_color` | (0.251, 0, 0.051) |
| `gunk_scale` | 0.3 | `special_gunk_color` | (0.494, 0.337, 0.133) |
| `weathering_tile_factor` | 8 | `blood_gunk_normal_intensity` | 0.7 |
| `bug_gunk_minimum` | 0 | `blood_normal_fade` / `gunk_normal_fade` | 0.5 / 0.8 |

hybrid（LUT + 自发光）parent `0xb2e46870a0dd5fb2` 的 `blood_scale` / `gunk_scale` 默认是 0.5，cbuffer 布局也不同。

其他要点：

- **血和虫液的 tiler 是同一张贴图**（`0xe21128ca48e27a13`，256²、9 mip、BC7）：RG 是法线 XY，B 是稀疏的色芯遮罩，
  A 是高度 / 覆盖。WeatheringDirt 256²、WeatheringSpecial 512²，同样 RG 法线。
- **没有单独的酸液通道。** 酸液只能走虫液通道，或者走 `special_gunk_color`（材质常量，不按实例写）。§13 / skill
  里「虫液 / 酸液」并列的写法指的是实机观察的分类，不是 shader 里的两条路径。
- 雪、霜、灼烧 / 余烬、湿润也在同一个 PS 里（`weathering_special_case == 2` 走雪分支，雪色来自引擎全局 `c_snow`）。
- **Advanced 家族只有伤口绘制**（`wound_painting_enabled`、wound 贴图数组、`impaired_zones`），`idata` 里没有任何
  `*_weights_*`，也没有虫液和污渍 tiler。把 Advanced 的 BloodTiler 换成中性贴图、`wound_painting_enabled=0`
  只关掉伤口血，跟 Armor 式的方向 splat 无关。
- **layout 随游戏 build 漂移。** 同一块 splat 变量在 stride 28 的 PS 里在 `idata` 7–19；stride 32/31/29 的变体整体
  后移 4；当前 hybrid 在 15–27；2026 年 7 月 O44 克隆的 parent 在 0–12，那时 `blood_color` 的 cbuffer 偏移也和现在不同；
  贴图槽也变了（现在槽 0 是 `CustomizationCamoTilerArray`，DecalSheet 移到槽 9，跟 §13 引用的 O44 时代 11 槽顺序不同）。
  每次游戏更新后从当前 parent 重新导出 layout，不抄旧偏移。私有 parent 克隆自带自己的表，内部是自洽的。
- 旧的 Karin Y 私有 parent 标记实验（改 parent 的 PS）实机**没有任何变化**：改过的 PS 没执行。任何依赖改 parent
  DXBC 的路线都要先实机证明。

## 14. lilToon 材质（材质工坊）与 lilToon+血迹

本节针对用社区插件「天才の材质工坊」（`liltoon_hd2_next` 0.4.111，AGPL-3.0，入口见
[工具与脚本](08_Tools_And_Scripts.md) §13）做的 lilToon 材质。案例见
[WatchCat → CPR-80](case-studies/WatchCat_CPR80_lilToon_Splat.md)。

### 14.1 材质工坊的结构（扩展前要知道的）

2026-12-18 只读梳理了插件源码，没有改插件：

- **第 4 步就是 E59 / E60 编译器**（`native_backend/compiler.py`）：E59 依次构建 world、UI、aux 三组 program，
  用 E60 的链接代码把 lilToon 的 helper 拼进宿主 DXBC。`bridge_core/native_pipeline.py` 里旧的
  `make_hlsl → patch_gpu` 不是当前第 4 步的扩展点。第 6 步（completion）把编译好的材质库和模型、贴图打进 patch。
- **lilToon 的 root 材质自带 GPU program**，宿主是一个 forward 的参考材质（CPU 端的 pass 解析到 `hdr_transparent`
  一系），不是 deferred G-buffer。所以「换到 Armor LUT root 上、保留原生 splat 代码、只替换表面」这条路会丢掉
  lilToon 自己的 toon 光照：Armor LUT 只往 G-buffer 写，光照由引擎的 deferred 做。
- **可以加 SRV 和引擎 cbuffer**：E60 的链接器能补 `dcl_resource` / `dcl_sampler`、RDEF 和外层绑定表；通用 world 拼接
  拒绝新 cbuffer，但 world exposure 已经有加 `c0` 加一个渲染器 SRV 的完整先例。贴图绑定链是
  usage 哈希 → TOC 里的 TextureMap ID；usage 哈希 → technique 的 CPU 输入序号；逐阶段的元数据 → 显式 `t#`。
  TOC 数组顺序不决定寄存器。
- **UV**：PS 在 `TEXCOORD24` 收到 UV0（`.xy`）和 UV1（`.zw`），UV2 / UV3 在 `TEXCOORD25`，`TEXCOORD28–31` 是
  切线、副切线、顶点色和原法线。completion 把 mesh 的 UV0–2 存成 `vec4_float`：`.xy` 是作者 UV，UV0.z 放切线符号，
  UV1.zw / UV2.zw 放八面体编码的切线 / 副切线。改 UV1 只能动 `.xy`。
- 插件里的「BloodDisabled」是 Original / Advanced 家族辅助表面用的中性 BloodTiler（4×4 的 `(.5,.5,0,0)`）加
  `wound_painting_enabled=0`，关的是伤口血（§13.6），和 Armor LUT 的 splat 无关。

### 14.2 lilToon+血迹：编译后补丁的设计

做法是在材质工坊**编译完成的** lilToon 材质上再打补丁，不改插件、不重新编译（重新编译会改掉每个 program）。
只改 world pass（20 个 block 的 program 0，共 40 个 VS / PS），其余 shader 实例逐字节不变。

- **声明原生变量名。** 每个 world block 新加一个 kind-0 cbuffer 输入，名字仍叫 `c_per_object`（原生 kind-0 的名字
  只有几种，自造的名字可能永远不被填），前 16 字节照抄引擎头（`exposure` / `ioffset` / `vertex_deformation_flags` /
  `material_wetness`），后面 21 个 splat 成员放在原生偏移上；TOC 加同名变量和原生默认值。依据：lilToon 的
  `base_color`、`metallic` 等 TOC 值就是按名字进 cbuffer 的。
- **加 `idata` layout 记录。** 实例化的 block 在 program 0 的 layout 表末尾按原生顺序追加 13 条记录（12 个动态量加
  `bug_gunk_minimum`），stride 相应加大（例：12 → 25 个寄存器），VS 里 4 处 `imad … l(stride)` 一起改。
  非实例化的 block 从新 cbuffer 读同一组值。
- **VS 算权重。** 用 NORMAL 解码出的 bind 姿势法线和 POSITION.z 算 `(wBlood, wBug, wDirt, wash)`，经两个新插值传给 PS。
- **PS 在 lilToon 光照之前拼进去。** 材质工坊的 PS 在 `prepareGeometry` 末尾把线性底色和法线写进一组表面缓存寄存器，
  后面所有 lilToon 代码（toon 阴影、rim、matcap、自发光）只读这组寄存器。helper 拼在缓存写完之后，改写底色和法线，
  lilToon 照常给 splat 后的表面打光。原生的湿润（粗糙度 → 0.1）没有对应项，用一个只算太阳的 Blinn-Phong 高光近似。
- **私有 tiler。** 血 / 虫液 tiler 和污渍 tiler 各复制一份成私有 TextureMap（BC7、mip、GPU 数据逐字节等于原生），
  ID 用 `murmur64a(作者前缀 + key)`，按 §9 做碰撞扫描。
- **Model_Splat。** tiler 用 UV1 采样，原 Model 的 UV1 通常是 atlas 一样的布局，密度不均。另出一份 `Model_Splat`：
  逐连通片用 Blender ABF 展开（或沿用自己的 UV0 岛，取畸变小的），缩放到原生密度 **0.697 UV/m**（实测原生 CPR-80
  盔甲 UV1 的面积加权值），只改 UV1.xy，其余字节不变。lilToon 和原版选项继续用原 Model。

已知限制：mesh 空间高度和原生不同（例如 WatchCat 躯干 z 0.48–1.71 m，原生 CPR-80 躯干约 ±0.38 m），涉水冲洗 /
湿润会在身上不同高度切开；UV1 按连通片展开，网格拆分处和 LOD 切换处会有接缝 / 跳变；雪、霜、灼烧没做。

### 14.3 状态（2026-12-19）

| 轮次 | 内容 | 结果 |
| --- | --- | --- |
| 第 1 轮 | 血 / 虫液 / 污渍 + 简单湿润高光；测试包带「血迹调试」选项 | 用户在测试机上实机测：飞船里调试网格全是青色（全部走实例 `idata` 路径，静态值到位）；任务里**血迹显示正确**，证明引擎会把动态权重写进一个声明了这些名字的非 Armor LUT 材质（`runtime-confirmed`，只限血）。**虫液显示成黑色** |
| 第 2 轮 | 离线分析：TOC / CPU layout / 编译后 PS 逐条对照原生，没找到打包错误；截图里几乎没有黄绿像素，黑块更像血的色芯（`blood_color^2.2` 接近黑）和污渍压暗，两者都忠于原生。仍然加了颜色兜底（颜色为 0 或 NaN 时用原生默认）、静态值兜底和调试 v2 | `offline-accepted`，待实机复测；复测前 splat 按实验性处理 |

虫液在 Terminid 任务里到底有没有收到权重、引擎会不会动态写 `special_gunk_color`，离线判断不了，靠调试视图回答。

**调试叠加层作为诊断方法**（只放进测试包）：

- UV1 棋盘格：偶数格显示发布版渲染，奇数格显示原始权重（R 血、G 虫液、B 污渍）。黑块旁边奇数格是红的 → 血色芯；
  是蓝的 → 污渍；Terminid 击杀后奇数格从不变绿 → 虫液权重没进这个材质（引擎侧限制，shader 修不了）。
- 每个 tiler 一条网格线：青色 = 实例 `idata` 路径，黄色 = cbuffer 路径，品红 = 用到了兜底（静态值没到）。
- 屏幕空间 4×4 色块面板：收到的 / 实际用的颜色和状态（绿 = TOC 默认，黄 = 动态写入，品红 = 兜底）、7 个静态值的
  条形、当前像素的原始权重。一张飞船截图加一张任务截图就能把几种原因分开。

这个思路通用：**引擎是否往自定义材质写数据，先做一个把「数据到没到、走哪条路径」直接画在模型上的调试变体**，
再调外观。

工具位置（AGPL 派生，不进本库）：同步副本 `Mods\HD2\lilToonSplat\`（`tool\README.md`、`research\NATIVE_SPLAT.md`、
`research\WORKSHOP_ARCH.md`），本机工作副本 `cc-hd2-ltsplat\`（在构建机 D 盘根目录，不同步）。工具 `ltsplat.py` 有 `material` / `model` /
`check-uv1` / `checks` / `formula` 几个命令；`checks` 在 17 个 IAS 库里的 lilToon 材质上也全部通过（离线）。

### 14.4 lilToon 自发光的单位和强度标定（2026-12-21）

- **改强度要重新编译。** 材质工坊把 lilToon 参数编进 HLSL 常量（`#define _EmissionColor float4(...)`），只改 TOC
  不起作用，要重跑第 4 步（约 2 分钟）。`.mat` 里的颜色由材质工坊的 `linear_colour` 转成线性：≤ 1 走 sRGB 曲线，
  > 1 走 `x**2.2`，所以要线性值 C > 1 就写 `C**(1/2.2)`。`_EmissionBlend` 声明为 Range(0,1)，加强度改 `_EmissionColor`。
- **单位是场景辐亮度，不是显示值。** lilToon 加上的量是 `_EmissionColor.rgb × a × albedo（_EmissionMainStrength = 1）
  × 遮罩`，加在 `fd.col.rgb *= radianceUnit` 之后；默认编译器的 world pass 不做曝光补偿（曝光适配那个候选标着
  `enabled_in_default_compiler=False`）。原生 Armor LUT 混合 parent 的发光是单独的加算 pass：
  `sRGB→linear(Emissive) × emissive_intensity`（O-44 手工包两个子材质分别是 20 和 30，发光贴图的线条约为
  (0.0006, 0.77, 1.0)）。两者在同一单位里，可以直接比。之前以为 lilToon 发光是曝光补偿后的显示值，是错的。
- **实机标定。** PicodraTech / O-44，飞船出生点同一组镜头，原版选项对比 lilToon 线性值 1.5 / 4.5 / 13.5 / 40。按发光
  核心（RGB 都 > 245）的像素数：40 和原版相当，13.5 约为原版的 70 %，4.5 约 15 %。发布值取 20（略弱于原版）。
  2026-12-19 版用的源值 0.165 在游戏里几乎看不出发光。
- **两个差别不是强度能补的。** lilToon 没有原版那样的泛光光晕；albedo 带红分量，强度一高线条就发白，原版发光贴图
  R ≈ 0，饱和后仍是青色。要更像原版的颜色，得给 `_EmissionColor` 压低红分量（这次没做）。
- **多个包对齐到同一水平时比 `rgb × a`。** Riptide 的源色是 (1, 1, 1, 0.5)，保留 a，rgb 取 40。
- **标定方法。** 测试 zip 只放 Model、一份共用贴图和各档材质（材质 payload 带 GPU program，各档不同），在 Arsenal
  里放在配置最下面盖住正式包；每档重启一次游戏，重放同一组镜头动作再截图。测完从库里删掉测试包、重新部署，拿
  `hd2a_data.json` 和测试前的副本对比，确认配置原样恢复。测试机上别人在用的配置不要动。

## 15. 发布前核对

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
