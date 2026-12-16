# 技术合同（Onimusha: Way of the Sword）

> 类别标注：`invariant` = 与 build 无关的工程规则；其余为 `build-sensitive` 快照。
> 快照绑定：Steam 正式版 App `2638890` / build `24769601`；历史 Demo App `3974650` /
> build `23977550`。新 build 必须重新提取与复验。

## 1. 资源版本（build-sensitive）

| 资源 | Demo `23977550` | 正式版 `24769601` |
| --- | --- | --- |
| Mesh 扩展名 | `.mesh.251215606` | `.mesh.260209350` |
| Mesh **内部**版本 | `250203152` | `250203152`（未变） |
| GPU Cloth | `.gpuc.251215760` | `.gpuc.260209505` |
| TEX | `.tex.251111100` | 未变 |
| MDF | `.mdf2.51` | 未变 |
| Chain2 | `.chain2.17`（PFB `.18` 显式消费） | 未变 |
| FBXSKEL | `.fbxskel.7` | 未变 |
| MMTR（母材质） | 未记录 | `.mmtr.260605155`（游戏实际请求的后缀；基础 PAK 里的 `.260213795` 是旧副本，见 §9） |
| 官方 PAK | KPKA `4.2` feature `0x28` | 未变 |
| Mod PAK | KPKA `4.2` feature `0x00` | 未变 |

`invariant` 方法：Mesh/GPUC 的新后缀号不必靠猜，可由 PAK TOC 的 murmur3
`(lower, upper)` 对**反推**得到；先用已知量（`mdf2 -> [50, 51]`、`fbxskel -> [7]`）
自检反推器再上未知项。

跨 build 迁移的实测结论：Demo → 正式版三个可见槽的消费者骨架**逐位相同**（骨数、
骨名、`parentIndex` / `nextSiblingIndex` / `childIndex`、`boneRemapList` 与
local/inverse/world 三套矩阵全同），已冻结的 Mesh **只改扩展名**即可回读通过
（`RENAME-ONLY RETARGET: PASS`）。MDF51 donor 与 TEX 也逐字节相同。

## 2. 工具适配层（build-sensitive，但踩坑模式是 invariant）

- RE Mesh Editor `0.66` 不认识 `251215606` / `260209350`，会**错误近似到相邻世代**
  （本例为 RE9）。必须在导入/导出前安装显式映射
  `251215606 -> MHS3 remap -> internal 250203152`，并把该扩展名加入**六权重**压缩
  集合。`00/10` 槽可能带第二组 ExtraWeight 缓冲，按八权重处理会错。
  `invariant`：**插件的「版本近似」是静默的**，新后缀号必须显式声明，否则得到的是
  结构上自洽但语义错误的读写。
- MDF51 在本作**不是** 108 字节材质头，实包是 **104 字节**：在 MDF50 的
  `propertyCount` 之后插入一个 uint32 MMTR lookup。不得让旧 `file_re_mdf.py` 直接
  写 `.51`，必须走专用转换器。
- TEX `251111100` 不是 GDeflate：ALBD = `BC7 sRGB / [0,0]`，NRRO = `BC7 linear /
  [128,6]`，ALP = `BC4 / [0,0]`。

## 3. 角色槽位图（build-sensitive）

正式版 `ch001_00` 有 `00, 01, 02, 10, 20, 60, 70..75`（Demo 只有 `00/01/10/20/60`），
另有独立的 `ch001_01`，仅 `00` 槽。

| 模型 | 骨数 | 材质数 | 说明 |
| --- | ---: | ---: | --- |
| `ch001_00_00` | 317 | 14 | 服装 A，含 `Doufuku*` 布料链 |
| `ch001_00_10` | 423 | — | 脸 |
| `ch001_00_20` | 134 | — | 头发 / 头部附件 |
| `ch001_01_00` | 269 | 13 | 服装 B，含 `tasuki` / `Sode` / `HakamaYure` 链 |
| `ch001_00_02` | 26 | — | 小配件 |

`ch001_01` 没有自己的 `fbxskel`，复用 `ch001_00_90`。

**实机当前渲染的是 `ch001_01_00`（服装 B）。** 两套都必须替换才能覆盖全部场景 ——
本项目曾在一次发行里漏掉服装 B，只靠打包器的部署一致性闸门才拦下来。

替换策略：`00` 承载身体/服装/尾巴，`10` 承载脸，`20` 承载头发/头部附件，`01/60` 用
塌缩的屏蔽 Mesh（`01` 另配 4 字节 `GCLO` GPUC stub）。

`70` / `72` 是腰后的御守（串珠 / 带 `.sfur` 毛壳的毛穗），换成体型不同或穿和服的角色时会
从衣服里穿出。屏蔽法：原生 Mesh 逐字节保留，只把主顶点流的位置全部设成 Hip 的 rest 位置
（毛壳也藏进骨盆）；骨、材质、链、AABB 不动，引用这些部件的东西都不会断。
- 证据：Ramune VRM v0.1.0，build `24769601`，agent 本机实机普通形态背面看不到御守
  （`runtime-load-pass`）；鬼形态与过场没看。部件是用 REFramework 的已访问文件日志找到的。
- 风险（`hypothesis`）：顶点权重仍是原生的，骨一动，塌缩的点会随各自的骨离开 Hip。实机看到的
  待机背面没有露出；大动作、过场没看。这与排障表里「零位置占位网格裂成黑色破片」是同一类风险，
  区别只在点塌在身体内部而不是原点。
- 未试：带自己的链或碰撞的原生部件能否同样处理。最小检查：部署前后各截一张背面图。

方法（`case-derived`）：要藏的原生部件如果被别的资源引用，不要删文件或换成空 Mesh，先试「同一
文件、只改顶点位置」—— 引用链上的东西全部保持原样。

## 4. 骨绑定合同（invariant，已推翻旧结论）

> 早期 SOP 写「三个可见槽必须使用各自原生消费者骨序」，并当作硬约束。**这条被过度
> 推广了。**

实机证据：把 `317` 骨的身体 Mesh **原样**（零重映射）部署到 `269` 骨、骨序完全不同
的 `ch001_01_00`，姿态、动作跟随、手臂腿脚全部正常。

真实约束是：

- **Mesh 加权的骨必须在运行时骨架里按名字存在，且 rest 矩阵一致。**
- 骨序、骨数、未加权骨的差异都不影响。

与早期反例不矛盾：往 slot 20 追加身体骨后不被动画，是因为那些骨在头发部件的关节集里
**根本不存在**，按名字也绑不上。

实用推论：为新槽位/新服装做替换时，只要加权骨集合在目标骨架里齐全，同一份 Mesh 可
直接复用，无需重建。

## 5. 比例与 rest 合同（case-derived，但决策模式是 invariant）

- 所有可见几何共用**一次**相似变换 `target Hip @ uniform_scale @ inverse(source Hips)`，
  缩放取 `target Hip Z / source Hips Z`，使源 `Z = 0` 保持游戏地面。donor 只提供运行时
  骨名、顺序、父级与轴向。
- 与原生动画/IK 冲突的区域改用 **hybrid 闭包**：手臂 132 骨 + 腿部 40 骨恢复为原生
  全局 rest（并集 172，其余 145 骨保持 source-proportion baseline），再对实际加权的
  46 骨（38 臂 + 8 腿）做局部 aim 方向修复。详见 [骨骼与几何](RIG_AND_GEOMETRY.md)。
- 面部 `Eye.L/R` 权重稳定映射到 `Head`，不使用原生眼球枢轴 —— 脸绑单骨的代价是没有
  表情和独立眼动，这是**已接受的**边界，不是缺陷。
  收窄（2026-12-12，Ramune）：脸也可以保留原生 FACS blend shape 段、把源表情写进去，
  游戏会驱动这些通道（眨眼可见）。条件见 §8。

**第二条路线：改写 fbxskel 保留源比例（女漂泊者 v0.1.0，`runtime-load-pass`，agent 本机
待机与跑步）。**
- 运行时由 `ch001_00_90.fbxskel.7` 给出 base pose；`ch001_01` 与鬼形态 `ch001_50` 也用它。
  鬼形态 Mesh 骨表与它差 1.6 mm，所以 rest 从 fbxskel 本身推出，两种形态才一致。
- 每个核心关节取源骨长、原生方向；所有关节保持原生世界朝向。fbxskel 只改平移：骨记录
  `boneOff + i*64`，四元数在 `+0x10`，平移在 `+0x20`；旋转、缩放、层级、哈希逐字节不变。
  93 个关节里改了 68 个。
- 几何按每关节一个刚体矩阵烘进新 rest，按源权重混合；所有槽位骨表写同一套 rest。
- 辅助骨（武器、刀鞘、腰带控制、twist、HJ）按最近核心祖先的段长比例放置；
  Hip→Spine_0 只有 1 mm，所以退化段比例取 1。
- 代价：双手握持、手与身体的接触按武藏的臂长编写；刀鞘保持武藏的腰部偏移。
- 跨作的模型、两种等价写法与闸门见
  [RE Engine 骨架比例](../../references/RE_ENGINE_SKELETON_PROPORTIONS.md)。

## 6. 网格导出合同（invariant）

- 源 Shape Key（如隐藏脚面的 `Foot_OFF` / `Toe_OFF`）必须先烘焙再删除；隐藏面要按
  **锁定面积合同**精确删除（本例 3,888 个三角形），并保留共享的可见顶点。
- 导出前按实际半精度 UV、量化 normal/tangent、颜色 corner payload **拆点**。
- 单材质大网格先按最多 18,000 三角形预分块；最终每个 submesh 不超过 60,000 顶点，
  `has32BitIndexBuffer` 必须为 `0`。
- 法线用与位置相同的加权 affine delta 的 inverse-transpose 后归一化；位置验收通过后
  才拆成最终 export-corner topology，冻结可表示的 corner normal 并重算 tangent。
  分块不得改写 position/UV/color/weight/material/packed-normal 静态 payload。

## 7. 材质绕过（case-derived，双服装已实机确认）

本作的身体材质由 PFB 加载的 `*_mmi/mpi.user.3` 按 **Murmur3 名字哈希**命中并写参；
原生 Body 材质名会被强制覆盖成近黑。绕过方法是让所有非脸表面使用一个**原生消费者
从不命中**的材质名（本例 `ch001_00_20_hair_Mat`）。

验证方法（每个 build、每套服装都要重做）：对全部消费者 `user.3` 做名字与哈希扫描，
要求目标名 **0 命中**，同时确认原生名的命中数全部落在预期的 mmi 文件里。

残留风险（`hypothesis`，静态无法排除）：没有该 build 的 RSZ schema，无法证明消费者
不会按 **material index** 或整个 slot 写参。只能实机确认。

## 8. 面部 blend shape 段（格式 build-sensitive，写入方法 case-derived）

> 证据：正式版 `24769601`，Mesh `.mesh.260209350`（内部 `250203152`），2026-12-12，Ramune 案例
> （[cases/RAMUNE_SILKKITSUNE.md](cases/RAMUNE_SILKKITSUNE.md)）。编解码器是项目自写的；在原生脸
> `ch001_00_10` 与原生身体 `ch001_00_00`、`ch001_01_00` 上「剥离再注入」逐字节一致
> （`offline-accepted`）。写入的表情在游戏里被驱动（眨眼可见；agent 本机，普通形态，
> `runtime-load-pass`）。鬼形态、表情幅度、过场特写没有实机。

**原生结构**

- 武藏的脸：261 个 FACS 通道（`eyeClosed_L`、`jawOpen` 这类名字）+ 约 227 根面部关节 + 136 根
  bsControl 骨。通道只是小修正（脸的 target 包围盒约 ±5.5 / 7.3 / 5.7 mm），大动作靠关节。
  `eyeClosed_L` 让上眼睑平均只动 +0.005 mm —— **原生闭眼通道不闭眼**。
- 原生身体 Mesh（`ch001_00_00`、`ch001_01_00`）也带 blend shape 段；鬼形态的脸 `ch001_50_10` 没有
  这一段。
- 原生带 blend shape 的 Mesh 都有 6 个 LOD；法线重算表覆盖 LOD0–2。

**工具现状**

- RE Mesh Editor `0.66` 读写不了本作的 blend shape，导出的 Mesh 没有这一段。
- 社区 fork `RE-Mesh-Editor-MeshFixes` `v0.71` 按 RE9 布局只能读出头部，读不了数据区。
- 被否定的格式假设：RE9 的 11/10/11 位打包；「稀疏行」。两者都与实测不符。

**格式要点**（只列写入必需的部分）

- 头部：content flag `0x4` = 有 blend shape 段，`0x8` = 有分组 pivot 块；三个 u64 偏移（法线重算、
  blend shape 块、名字重映射），没有该段时三者为 0。
- 法线重算标记：16 字节 `(3, 0, 0, 0)`，值 = 表覆盖的 LOD 数。
- 顶点缓冲尾部依次是：顶点元素（16 字节对齐）→ 面表 → canonical 顶点表 → delta 数据区。两张表都能
  从几何重建（面表逐位一致；顶点表只在 44 个边界位上不同，游戏里的影响没有单独测）。
- 数据区：**稠密、按通道主序**，每行 3 字节（uint8 x/y/z，**127 = 0**）。target t 的子网格项 j、
  通道 c 在第 `rowOffset_j + c × (t 的总行数)` 行；每一行恰好用一次。
- 量化：**每个 target 一个对称包围盒**，所有通道共用；步长 `2s/255`，编码取 floor。解码是 `q/255`
  还是 `(q + 0.5)/255` 有半步歧义（满权重 ±3 cm 时差 0.12 mm）。
- active target 在前，inactive target 平铺 LOD 的其余顶点；通道名经 u16 重映射指向 Mesh 名字表。

**写入合同**

- 以原生普通形态脸为模板取 261 通道布局；一个 active target 覆盖脸槽的全部 submesh；没有配方的
  通道写零；写完立即解码，与目标差 ≤ 1 个量化步，否则拒绝出包。
- 脸只绑 Head 时，源模型的**完整**表情 shape 直接写进对应 FACS 通道（Ramune 32 个主通道；女漂泊者
  30 个，来自 MMD 变形）。不要指望原生通道或关节动画替你闭眼。
- RE Mesh Editor 导出会在 UV 缝上拆点：按**同一 submesh 内的位置**匹配回去，缝两侧的复制点拿同一个
  delta。复制 LOD 或降面会重排 submesh 时，submesh 也按位置匹配，不按序号。
- 没有该段的脸（鬼形态）可以按同一布局注入，离线校验通过；游戏里没有看过。
- 流式 Mesh 与额外缓冲不支持（编解码器直接报错），遇到时先扩编解码器。

**LOD 规则：带 blend shape 段的脸 Mesh 至少 3 个 LOD**

- 现象：只有 1 个 LOD（RE Mesh Editor 默认导出）时，**整张脸纯黑**；其它部位正常。
- 修法：重新导出，LOD1 / LOD2 是 LOD0 的逐顶点精确复制，再按 3 个 LOD 写两张表和标记 3。之后脸、
  眼睛、眼镜正常（`runtime-load-pass`，Ramune；女漂泊者沿用后正常加载）。
- 反证：1 LOD 的表上强行写标记 3，游戏加载时**崩溃** —— 标记就是表覆盖的 LOD 数，不能单改。
- 被拒绝的解释：delta 数据错（全部置零仍黑）；缺原生分组 pivot 块（补上 pivot 块与 flag `0x8` 仍黑；
  这一块之后一直保留，没证明必要也没证明无害）。
- 没有 blend shape 段的脸只有 1 个 LOD 也正常渲染（Karin 各版本）。
- 最小检查：同一张脸做「1 LOD + 段」「3 LOD + 段」两个候选，前者预期全黑、后者正常；只试过 1 和 3，
  2 个 LOD 是否够没有试。

## 9. 母材质（mmtr）与 LilToonRE 移植（build-sensitive）

> 证据：正式版 `24769601`，2026-12-12，Ramune SilkKitsune / VRM 的 LilToonRE 版。私有母材质加载、
> 外观生效（agent 本机，普通形态，`runtime-load-pass`）；VRM v0.1.2 的自发光强度由用户在游戏里认可
> （`runtime-confirmed`，只此一项）。鬼形态用的两个母材质没有实机。方法本体（DXIL 改写、私有路径、
> 层公式）见 RE4 技术合同 §4.8（`games/resident-evil-4-remake/TECHNICAL_CONTRACTS.md`），这里只记本作
> 不同之处。

**后缀：以游戏实际请求的为准**

- 游戏请求的是 `.mmtr.260605155`（REFramework 已访问文件日志）。
- 按哈希在 PAK 里能碰出同名的 `.260213795` 副本，那是基础 PAK 里的旧版本。第一次移植按它发出私有
  母材质：游戏请求的 `<私有名>.mmtr.260605155` 不存在，**关卡加载永久卡住，CPU 空闲，没有报错**。
  改成请求的后缀后正常加载。
- `invariant` 方法：同名资源在 PAK 里有多个后缀时，旧副本可能仍在包里；后缀以运行时的已访问文件
  日志为准，不以哈希碰撞结果为准。最小检查：日志里搜 `.mmtr.`。

**本作母材质的结构**

- 每个用到的母材质（`PL_Hair`、`PL_Skin`、`Onimusha_Skin`、`Onimusha_Cloth_Alpha`）有 72 个
  `PS_GBuffer` 变体：36 个 SM6.6 heap、16 个 SM6.6 table、20 个 SM6.x。
- RT0 自发光，编码同 RE4（`e·k·exposure/(1+max)`，a = 0.34）；RT1 反照率。
- pass 记录表**不是** RE4 / MHWs 的 0x108 / 0x110 步长布局。
- 每个 DXBC 容器后面跟一个 8 字节缓存键（不是容器的 SHA-256）。

**移植做法**

- 补丁后的容器**原位**放回（RE4 是追加到文件尾再改引用，本作的记录表不能这样改）：丢掉
  STAT / ILDN / ILDB / PRIV 腾出空间，再用一个 PRIV 段把容器填回原长度；放不下的着色器保留原生代码
  并报失败。
  本例 4 个母材质 × 72 = 288 个变体全部放下。
- 每个改过的容器重写缓存键（`sha256(新容器)[:8]`），沿用 MHWs 的结论（不改键时 MHWs 复用旧着色器）。
  本作不改键会不会复用旧管线**没有做负对照**（`reference-inferred`）。
- 改的是**私有副本**：`LilToonRE_<原名>.mmtr.260605155`，只有指向它的 MDF 受影响，原生母材质不动。
- 本例的层只读着色器自己的输出（「阴影色底」：`RT0 += albedo·tint·FLOOR`，`RT1 *= 1 − FLATTEN`），
  所以 heap、table、SM6.x 三族都能打。
- 私有路径要按角色或按包区分（RE4 规则）。Ramune 的 SilkKitsune LilToonRE 版与 VRM 包共用同一组私有
  文件名，只因为这些包本来就互斥。

未观察：鬼形态母材质、过场光照、不同画质档下 SM6.x 族是否被选中。
