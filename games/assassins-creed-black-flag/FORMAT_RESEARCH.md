# 格式研究

适用范围：Steam《Assassin's Creed IV Black Flag Resynced》（App `3751950`），BuildID `24326718`、
`24424450`、`24833802`（见 §1）。资源 ID、偏移、TOC 行号都是这几个 build 下的 `build-sensitive`
快照；Karin 相关的顶点数、三角形数是 `case-derived`。工具的取舍见 [工具链](TOOLCHAIN.md)，
这些格式怎么用见 [角色替换](CHARACTER_REPLACEMENT.md)。

## 1. 游戏 build

| BuildID | 记录时间 | 变化 |
| --- | --- | --- |
| `24326718` | 2026-07-23 | 开工时的版本。参考 mod 的独立 `DataPC_boot_patch_02.forge` 可以用 |
| `24424450` | 2026-08 更新（depot manifest `4397710407098141927`） | `ACBlackFlag.exe`（478,845,280 字节）和 `DataPC_boot_patch_01.forge`（1,915,453,440 字节）变了；`DataPC_boot.forge`（25,640,534,016 字节）逐字节不变。旧的独立 `patch_02` 启动即退出（§2.3） |
| `24833802` | 2026-09 更新 | EXE 和 patch_01（2,058,878,976 字节）再次更新；boot 没被 Steam 改动（当时仍是 AX 安装后的状态） |

`24424450` 下 boot 没变，所以 Karin 目标资源和原生口腔资源的 ID 仍然有效；当时的 patch_01 也没有覆盖
这些顶层 ID。这只说明 ID 有效，不说明旧包能加载。

## 2. Forge v50 容器

### 2.1 参考 patch_02（BuildID 24326718）

- 外层 9 个条目：4 个带类型的资源 bundle，5 个不带类型的元数据 / 索引条目（boot 补丁链的元数据）。
  8 个可达的 BMS 块，共解出 15 个资源。
- 存储压缩字段是 `4`，不是 `8`。压缩记录是 raw LZ4 块。参考 patch 里没有 LZO1X，也没有 Oodle。
  早期笔记里「参考 Forge 是 LZO1X」的说法作废（`rejected`）。
- BMS0 是 TOC 模式；BMS1 是 default 模式，没有 TOC 的块数表。Forge Injector 的 GUI 因此把第二个
  BMS 当成「块数为零」拒绝。
- default 模式的压缩记录依次是：flag、存储大小、解码大小、Adler-32（种子 0）、raw LZ4 数据。
- 不要拿旧版 Forge 的经验推断 v50 的编解码含义。某一层只有在声明的输出大小和结构解析都通过时，才算解开。
- 原样重建：解码后再按同样的 field-4 布局确定性地重新压缩。整文件哈希会变，但所有解码资源逐字节一致，
  5 个不带类型的条目原样复制。这个结果是之后所有替换构建的基线。装进 BuildID `24326718` 能进到
  可玩的船上存档，没有容器级崩溃（`runtime-load-pass`，只证明重打包路径，不涉及 Karin 资源）。
- 补丁链元数据：新建更高编号的 patch 时，要把完整的 `PrefetchingFileInfos` 图带进对应的
  `PrefetchInfoOverrides` 父集，并更新 `DeletedFilesManifest`。像参考 mod 那样直接占用
  `DataPC_boot_patch_02.forge` 时，保留它已验证的元数据和资源，只改映射到的模型、材质、贴图条目。

### 2.2 当前 boot 的条目（BuildID 24424450）

- 4 个 Duncan 服装顶层行是 `0x24EB3F06DB8`（主条目，Karin 的两个 Mesh 和视觉 BuildTable 都在里面）、`0x24EB3F01215`、
  `0x24EB3F011DF`、`0x24EB3F011FB`。
- 这 4 个服装行和 3 个原生口腔行：BMS version 3，field 8，块大小 262,144 字节，两个 BMS 流都是 TOC 模式。
- 原生编码参数是 oo2core v9、compressor 9（Mermaid）、level 7。它能把选中的 7 个原条目的存储数据
  逐字节复现。Kraken / Normal 也能产出两个 Oodle DLL 都能解开的数据，但复现不了原字节，不采用。
- bundle 索引的每条记录带一段可变的 104 字节不透明后缀。重新封装时它、资源顺序和资源数据都原样保留，
  只换 BMS 容器。

### 2.3 TOC 行、覆盖优先级、追加改指向

- TOC 行 24 字节。顶层注入的做法是「按选中的资源 ID 追加，再改指向」：新条目追加到文件尾，
  只改这一行的 offset / size，ID 和资源类型不变。Forge Injector 的完整条目策略也是这样：替换条目放在 TOC 之后，
  只改选中的行。
- 嵌入子资源与某个 ID 撞车，不足以保证覆盖生效。要覆盖的资源要作为顶层条目出现（AK 因此按原生拓扑写了
  三个顶层条目，见 §7）。
- patch_01 可以有同 ID、优先级更高的行，这时只改 boot 不生效：
  - `0x24BBCF837FF` 在 patch_01 的 TOC 第 1216 行有另一份；
  - 面部附件 `0x219100E82CE`、`0x219100E82CF`、`0x21D0DA0E887` 在 boot 和 patch_01 各有一份不同的副本，
    生效的是 patch_01 的 TOC 第 1361、1362、1363 行。
- 对 `24424450` 的 patch_01 全量扫描过：全头选择器 `0x245C69AAA0C` 的目标 ID 在 patch_01 里没有顶层或嵌入的撞车。
- 玩家面部根 BuildTable `0x227F7B5EC6C` 在 boot 的 TOC 第 9,163 行。
- BuildID `24424450` 下，从旧参考 patch 派生的独立 `patch_02` 不能用：AJ 反复以退出码 3 退出（禁用后游戏
  正常启动）；结构校验全过的 AK 也启动即崩（两者都是 `runtime-rejected`）。剩下的共同因素是旧参考派生的
  独立容器，所以从 AL 起改为向 boot（必要时连同 patch_01）的已有行追加改指向，做法见
  [角色替换](CHARACTER_REPLACEMENT.md) §8.2。

### 2.4 资源类型 ID

| 类型 | ID |
| --- | --- |
| LODSelector | `0x51DC6B80` |
| Mesh | `0x415D9568` |
| `VisualPropertyNodeSolver` | `0x1D6F0AE7` |

## 3. Compact Mesh

参考 mod 替换两个 Mesh，共用 Material `0x000000BAC7CA10D9` 和同一张 759 项的 MeshBone 表。
后期脚本把 Mesh0 叫 Body、Mesh1 叫 ClothA，但两者都装着多个源分段（例如 Mesh0 里有 ClothB，Mesh1 里有眼睛）。

| 资源 | 参考 顶点 / 三角形 | 参考用到的骨 | Karin 1.0 顶点 / 三角形 |
| --- | ---: | ---: | ---: |
| Mesh0 `0x00000081786E922F` | 1,041 / 1,384 | 165 | 31,548 / 48,030 |
| Mesh1 `0x0000009611D6CEAE` | 627 / 948 | 382 | 27,820 / 40,482 |

- format 1：静态 / 动态 / 影响三条流分别 16 / 12 / 24 字节；最多 8 个影响；关节索引是无符号 16 位，
  直接索引 759 项 MeshBone 表；三角形索引是无符号 16 位。
- 没有逐 primitive 的骨调色板。旧的「42 骨调色板」假设在这里不成立（`rejected`），参考的两个 primitive
  本来就各用了 165 和 382 根全局骨。
- 8 个字节权重之和要正好等于 255。
- 解析再序列化逐字节一致；参考 GLB 重新编译成 Mesh 也逐字节一致。
- **正面约定与 glTF 相反**。参考两个 Mesh 的平均累积几何法线点积是 −0.90724 / −0.92922，最初编译的 Karin
  是 +0.93586 / +0.91670（`invariant`，本作所有 compact Mesh 适用）。
- UV 以 1/2048 精度存储，坐标最多移动 0.000244140625，但小 UV 岛上的 MikkTSpace 切线会明显变化：
  Hair 和 ClothB 的「存储切线 vs 量化后重算的 Mikk 切线」p05 点积降到约 −0.488 和 0.637。BFR 的 TBN
  打包再解析本身没问题：59,368 个源 / 目标顶点平均点积约 0.99999，手性零不一致。
- 位置量化：编译器默认范围是 2.0 m（factor 2.0）。每个 Mesh 有 32 字节的局部包围盒记录。
- `MeshInstancingData.shadow_caster`：每个 primitive 一个字节。Karin 的 UV 密度用 8.0。
- 多 primitive：原生 Duncan 的高 LOD 有三个局部索引分区，带累积的顶点 / 索引起点，以及平行的
  primitive、instancing、Material、UV 密度数组。compact 写出器能写这种结构，离线自测也通过，但游戏实机
  不按离线假设把 `min_index` 当基顶点用（Candidate Y，`runtime-rejected`）。本作只用单 primitive，
  见 [角色替换](CHARACTER_REPLACEMENT.md) §6.3。

## 4. MeshBone 与 Skeleton

- 当前 build 的权威 Skeleton 是 patch_01 资源 `0x000002242390EC10`。四个 Duncan / Walpole 顶层 BuildTable
  都经选择表 `0x0000020134EADF32` 解析到它。在参考的 759 项 MeshBone 表里，它匹配全部 326 个当前目标 CRC，
  位置 RMS 为 `3.75267399e-05`；第二好的全重叠候选差 90.55 倍。
- Skeleton 资源本身不改。Karin 的 Mesh 保留全部 759 个槽和元数据：326 个 CRC 匹配的槽写入当前 Skeleton 的
  inverse bind 矩阵，其余 433 个槽逐字节保留参考 Mesh 的模板矩阵。
- Mesh 里嵌的 MeshBone 表平铺出来不是 Skeleton 层级，父子关系要从本体游戏取。
- 眼睛：Mesh1 有 822 个眼睛顶点（每只 411），权重在 Head（槽 162）和 `FB_EyeRoot_L`（槽 210）或
  `FB_EyeRoot_R`（槽 212）上。通用身体 Skeleton 里没有这两个眼根 CRC，它们来自运行时选中的面部 Skeleton
  （见 §8.3）。

## 5. TextureMap

参考 Material 直接引用三张 TextureMap：diffuse `0x000000BAC7CA10DA`、法线 `0x000000BAC7CA10DB`、
specular `0x000000BAC7CA10DC`。

| 角色 | 格式 | Karin 的取值 |
| --- | --- | --- |
| diffuse | DXGI 78，`BC3_UNORM_SRGB` | 2048，12 级 mip，DX10 alpha mode 0 |
| 法线 | BFR 像素格式索引 10，gamma 0，DXGI 84 `BC5_SNORM` | 2048，12 级 mip，平坦（强度 0） |
| specular | 同上 | 沿用参考的 16×16、5 级 mip |

- 法线和 specular 是有符号的 DXGI 84。按无符号 DXGI 83 理解是错的（`rejected`）。
- 法线通道约定：打包进游戏的是 DirectX −Y。
- 每张 2048 的替换占 21,860 个 256 字节页；4096 全 mip 的探针占 87,396 页，没有在游戏里验证过。
- 编译后的 D3D12 足迹：行填充和放置填充都必须是零。
- 原生（platform 3）资源的像素格式表与 compact 资源不同：原生 Duncan 法线的索引 10 是 `BC7_UNORM`，
  compact 参考资源的索引 10 是 `BC5_SNORM`。不要把 compact 的表套到原生资源上。

## 6. Material

### 6.1 Compact 参考 Material

- `0x000000BAC7CA10D9`，589 字节，直接引用 §5 的三张 TextureMap，没有顶层 TextureSet。Candidate J 在游戏里
  证明两个 Mesh 就是经这个 Material 找到三张贴图的。
- 字节 `0x75` 是 `flags[28] = AlphaTestEnabled`，`0x76` 是 `TwoSided`（来自当前游戏的 Material 对照）。
  同一游戏里有 18 个 Material 用 Copy / display-mode 1 / alpha-test 的组合。
- 阴影相关字段由 BuildID `24424450` 的 EXE 确定：原始偏移 `0x036F7720` 处的 Material 描述符例程把字段 CRC
  和成员位访问立即数配对；把成员位 14 锚定到 compact flag 0，得到：

  ```text
  flag[12] / 0x65 = ShadowCasterOpaque
  flag[14] / 0x67 = IsExcludedFromScreenSpaceShadows
  flag[15] / 0x68 = IsAtlasMaterial
  ```

  这是按 CRC 与访问立即数配对得出的，不是按注册顺序猜的。AnvilToolkit 1.3.6 的 Material 序列化器支持列表里
  没有 Black Flag Resynced（`Game.BlackFlagResynced` 缺席），它的旧分支不能用来推字段名。Candidate X 复盘时
  一度把 flag 14 认作 `IsAtlasMaterial`，已被这张表推翻（`rejected`）。参考 Material 的取值是
  `0x65 = 01`、`0x67 = 00`。
- 可调参数：`Layer0_SpecGloss`（参考值 1.0）；`NG_WaterFlow_Intensity` 存在于 compact Material，但审计过的
  Duncan 原生 Material 里都没有，名字不能证明它控制雨湿、粗糙度变暗或全局水效果。当前 Material 里没有
  能单独调 Karin AO 强度的安全属性。

### 6.2 原生 Duncan 材质

- 3 个 Material，各 101 个 DynamicProperty；5 个 TextureSet / 槽组；原生的流式 TextureMap；
  一个 MaterialTemplate 依赖。审计过的 18 个资源都能逐字节往返。
- 面向着色器的选择器是 AlbedoMap、NormalMap、ZoneMap、GrungeMap。TextureSet 有 14 个槽；结构上的槽 4 由
  `ZoneMap` 选中，内容是分类 RGB 区域掩码，**不是自发光**。重建产物文件名里的 `emissive` 前缀只是历史命名。
- 渲染器字符串说明引擎有自发光 / GBuffer 和全局湿润能力。在已提取资源里做的有界扫描（202 次资源出现、
  5 个完整解析的 Material、1 个原生 MaterialTemplate）没有找到以这些特性命名的 DynamicProperty 或
  TextureSelector。模板里有两处原始的 `LightingEmissive` CRC，没有模板 / 运算符解析器之前只算线索
  （`hypothesis`）。

### 6.3 共享 Material

| Material | 谁在用 | 注意 |
| --- | --- | --- |
| `0x0000020D6679DD8D`（TextureSet `0x0000020E8A7D3ABD`） | 牙齿选择器 `0x244130CE35A` 和 4 条口腔选择器链 | 共享，不改 |
| `0x22752155CA7` | 活跃口腔选择器的 9 个 Mesh，另有两个非玩家 Mesh | 关掉它会影响玩家闭包之外的模型 |
| `0x1F613012A06` | 原生动态头部家族（§8.4） | 共享 |
| `0x21910093390`、`0x22DB3D2B109` | 面部附件 `0x219100E82CE` | 名字不能证明是牙齿 |

## 7. 原生 clustered Mesh（LODSelector 的 LOD）

- 一个 LODSelector 自带若干嵌入的 LOD Mesh（与选择器同一条目），另外引用外部的 LOD Mesh 条目。
- 每个 LOD Mesh 只有一个 clustered UInt16 三角形索引缓冲；另外五个非 clustered 的 MeshData 缓冲是空的；
  precompute 缓冲是蒙皮数据，不是第二条三角形流。所以不存在「另一条索引路径」。
- 有的 Mesh 有两个 primitive，对应两个 clustered 索引窗口（例如面部附件的 5 个 LOD 共 10 个 primitive）。
- 退化做法：只在索引窗口内把每个三角形 `(a,b,c)` 改成 `(a,a,a)`。选择器的类数据、Material 引用、envelope、
  包围盒、计数、顶点数据、蒙皮、blend shape 都不动。

## 8. BuildTable 与可见性

### 8.1 Karin 服装里的可见性规则（`0x00000330557EC362`）

这是 Karin 服装条目 `0x24EB3F06DB8` 里嵌的视觉 BuildTable，9,047 字节，32 列。它同时引用了 §8.4 里的
牙齿 / 口腔链和 Edward 完整动态头选择器 `0x245C69AAA0C`。

- `VisualPropertyNodeSolver`（`0x1D6F0AE7`）在这些 compact 资源里每个 50 字节。表里有 31 条实例可见性规则。
- 规则的第二个 PropertyPath 节点指向 `Active`，哈希 `0x4CB2F934`（用本地 Anvil 哈希字典核对过）。
- 第 20004 列指向原生口腔选择器 `0x256689B49E2`，它那一行的 Bool 在资源字节 8,990 处，值为 `true`：
  参考 mod 显式启用了 Edward 原生口腔。同一个字节在存储的服装条目里位于第 11,792 字节。
  另一个被启用的选择器 `0x1F4353D91FE` 是一对原生眼球（218 顶点、380 三角形、两根骨）。
- 口腔选择器 `0x256689B49E2` 从更新后的 patch_01 提取：其 LOD `0x256689B9806` 有 827 顶点、707 三角形、
  75 根面部骨，包围盒是紧凑的口腔范围。
- 最后一个 solver 的布局（AJ 时期测得，偏移相对资源起点）：

  | 偏移 | 内容 |
  | --- | --- |
  | `0x1FF2` | solver 哈希 |
  | `0x1FF6..0x1FF9` | mode |
  | `0x1FFA` | 保留字节，必须是 `00` |
  | `0x1FFB..0x2002` | `TargetGraphicObject`，UInt64，小端；原值 `5A E3 0C 13 44 02 00 00`（`0x244130CE35A`） |
  | 其后 | Mask 类 |

  AnvilToolkit 源码证明这个字段是原始 ClassID。零是可序列化的空 ClassID，不是通配符；实机里把它置零也
  藏不住牙齿（AJ，`runtime-rejected`）。AJ 的构建只在源哈希、目标偏移唯一、包装、列数、solver 哈希、mode、保留字节和其后的
  Mask 类全部吻合时才执行；结果是同尺寸的资源，只有这 8 字节不同。

### 8.2 行与引用的结构（用 BfrBuildTableHarness 解析）

- 玩家面部根 `0x227F7B5EC6C`，1,434 字节，可以完整解析到文件尾。它有 8 个行组件，制作顺序是
  `1,3,5,4,2,8,9,11`；按数字排序不是可靠的行不变量。
- 行键 1 里有唯一一个指向原生头部主表 `0x227F7B610C3` 的 BuildTable 引用，在字节 1,348。BuildTable 引用是
  9 字节：1 字节标记 + 8 字节 ID；AV 把「标记 1 + ID」改成「标记 3 + 零 ID」，字节长度、根 ID、行元数据和其余七个同级引用都不变。
  当时的分支边界检查证明被压掉的子树包含 `0x259BBD9F22D`、`0x23ACC3BE642`、`0x245C69AAA0C`，且不含四个 Karin / Duncan
  服装 BuildTable 和 Karin 的两个 Mesh；但它没有考虑眼睛骨架（§8.3）。
- `GraphicObject / Handle`：1 字节零标记 + 8 字节 ClassID。清空时只清 ID，保留标记和序列化长度。
- dynamic-head 子树有 149 张 BuildTable，其中 103 张能解析到文件尾；另外 46 张是复杂的路由 / 属性表（行键 key4），
  解析不了，里面也没有 GraphicObject 元数据。
- 眼睛骨架根 `0x228EA92F0B2` 自身没有直接的 GraphicObject 或 Skeleton 值。它的 91 张子叶子表各两行，
  182 行每行有一个原生 `GraphicObject / Handle` 和一个独立的 `Skeleton / Handle`，另有
  SkeletonStateModifier、其他 Handle、PropertyPath 和默认选择尾部。182 个 Skeleton 各不相同，都同时含
  `FB_EyeRoot_L` 和 `FB_EyeRoot_R` 的 CRC。

### 8.3 玩家面部的引用链

```text
眼睛骨架：  0x227F7B5EC6C -> 0x227F7B610C3 -> 0x227F7B963FC
              -> 0x228EA92F0B2 -> 运行时选中的面部 Skeleton
动态头几何：0x227F7B610C3 -> 0x246B97967AB -> 0x22A5CF92912
面部附件：  0x227F7B5EC6C -> 0x22ED455CD30 -> 0x22A5CFBC1C5
              -> 0x1FAFE239799 -> 0x1FE860BC624 -> 0x219100E82CE
```

- 眼睛骨架子树里有 182 个同时含两个眼根 CRC 的候选 Skeleton；dynamic-head 子树有 192 个 Skeleton，
  没有一个含这对 CRC。所以头部主表 `0x227F7B610C3` 管的不只是口腔几何，还管眼睛骨架。
- 面部附件链的最后一行是解析出的 `GraphicObject / Handle`，不是按相邻 ID 推的。
- 从根出发、展开所有自定义选项的完整闭包有 2,663 张 BuildTable、49,149 条带上下文的边、1,459 个几何条目。
  这是离线的「可能性图」，不是运行时实际选中的行状态。

### 8.4 原生口腔 / 头部资源一览

| 资源 | 内容 | 动过它的版本 | 结果 |
| --- | --- | --- | --- |
| 旧版 `CHR_Shared_MouthTeethEye_SELECTOR` `0x0000000104E53943` → `CHR_Shared_EyeTeeth` `0x000000003EE9A3C0`，Material `CHR_Shared_Teeth_Clean` `0x00000006C66E6789` | 原版黑旗文件列表里的名字 | — | 这些 ID 在 Resynced 的 boot 里不存在，只能当命名线索；不能据此认为 Resynced 的选择器里有眼睛 |
| `0x00000244130CE35A` | 牙齿选择器（扫参考 mod 注入的 BuildTable 里所有非空 solver 目标找到）。嵌入 LOD `0x0000024D485A75F6`、`0x0000024D485A7604`、`0x0000024D485A7612`，外部 LOD `0x00000244130CE35B`、`0x0000024D485A75E8`；所有顶点都在口腔范围内，单骨权重，多个上下齿形状的连通块，多视角预览里没有球体或眼睛高度的几何；另提取到的一个双侧眼睛候选不在这条链上；Material `0x20D6679DD8D` | AJ 置空目标；AK、AM 退化 5 个 LOD（1,212 三角形） | 是牙齿，但不是游戏里看到的那个 Edward 面部变体 |
| `0x00000245C69AAABE`、`0x00000245C69AAA1A`、`0x00000245C69AAADA`、`0x00000245C69AAB11` | 4 条并行口腔选择器，各有 1 个嵌入低 LOD 和外部高 / 中 LOD，每条 640 / 298 / 152 三角形，共 12 个 Mesh、4,360 三角形；都用口腔 Material 和口腔包围盒。相邻的头 / 脸选择器 `0x245C69AAA0C` 当时被刻意排除 | AN 退化 | 仍不是唯一的渲染来源 |
| `0x245C69AAA0C` | Edward 完整动态头选择器（575 字节），4 个嵌入的全头 LOD（30,989 / 13,041 / 6,158 / 2,895，共 53,083 三角形），带面部骨，说话时动 | AO 退化 | 牙齿仍在 |
| `0x259BBD9F22D`（5 个 LOD）、`0x23ACC3BE642`（4 个 LOD） | 玩家根闭包里的活跃口腔选择器，共 9 个 Mesh、4,060 三角形；`0x24BBCF837FF` 在 patch_01 有高优先级同 ID 行 | AP 退化 | 口腔在脸上的阴影消失，但一个尖形面部附件还在 |
| `0x219100E82CE` | 面部附件：5 个 LOD、10 个 primitive、2,763 三角形；开放、平面、尖形；外部高 LOD `0x219100E82CF`、中 LOD `0x21D0DA0E887` | AU 退化 | 可见的口腔没变。零售版的语义名未知 |
| `0x256BC0F5ABD` | 细长的竖直壳体 | 未动 | 外形与游戏里的物体不符，也不在玩家闭包里 |
| `0x227F7B610C3` | 原生头部主表 | AV 置空引用 | 牙齿、牙龈消失，但两只眼睛跑到胸前 |
| dynamic-head 子树的 97 个叶子 Handle | — | AW 清空 | 眼睛回位，牙齿回来 |
| `0x228EA92F0B2` 下的 182 个 GraphicObject | 解析到 93 个 LODSelector，全是同一个原生动态头家族：Mesh `0x21600C18186`、`0x21600C1818D`、`0x21600C18194`，Material `0x1F613012A06`；中 LOD 1,968 顶点、3,676 三角形、30 骨，全头包围盒 | AX 清空 | NPC 头部消失，Karin 口腔仍在：这些是 NPC 共用表 |
| `0x256689B49E2` | 被服装可见性规则显式启用的原生口腔（§8.1） | AY 把 `Active` Bool 置 0 | 修复，用户确认（`runtime-confirmed`） |
