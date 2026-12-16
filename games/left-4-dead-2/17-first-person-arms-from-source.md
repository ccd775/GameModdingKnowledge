# 从角色源模型制作第一人称手臂

目标不是让一个现成的手臂模型改个名能加载，而是同时做到三件事：

- 看得见的几何确实来自用户源模型；
- 骨架和动画符合目标 viewmodel 的接口；
- 最终 VPK 在游戏里真的被挂载。

文中标「Karin」的骨数、三角数、阈值、缩放和偏移，都是 Karin_PT 替换 Rochelle（项目 `Karin_PT_L4D2`，
源模型 `Karin_PT_Unified_Atlas.blend`）的个案值（`case-derived`），不要套到别的角色。
案例全貌见 [Karin 案例](11-karin-case-study.md)。

## 1. 六种来源分开记

第一人称手臂不是世界模型的简单裁剪版，也不是参考 Mod 的二进制改名版。每个候选都显式记下六种来源：

| 字段 | 负责什么 | 不能由它推断什么 |
| --- | --- | --- |
| `visible_geometry_source` | 皮肤、手指、袖子、腕饰的拓扑、UV、法线 | viewmodel 骨架接口 |
| `geometry_selection_source` | 哪些源三角面进入手臂，及其 polygon manifest | 编译后的动画兼容性 |
| `viewmodel_abi_source` | 节点表、父级、rest、definebone、bonemerge、idle / 比例动画 | 最终可见网格的来源 |
| `slot_interface_source` | 目标文件路径、目标幸存者接口、配套文件组合 | 角色比例和作者材质 |
| `weight_guidance_source` | 前臂扭转、手腕、手指在 view rest 中的权重分布 | 源模型的位置、UV、材质 |
| `material_source` | 允许的材质名、VMT / VTF 命名空间 | 可以用哪个参考网格 |

推荐分工：

- 用户提供的 Blend / VRM 是可见几何和材质意图的唯一来源。
- 已验收的世界模型构建提供已烘焙的 Basis、单位、world bind、法线、UV、权重和三角顺序。
- 同角色成熟手臂参考可以提供 viewmodel 接口、比例动画和 rest 空间的权重样本，但不因此拥有可见网格。
- 当前游戏的原生目标手臂提供目标路径，并作分支兼容性的对照组。

只有用户明确允许复用参考的可见资产时，参考网格才能当 `visible_geometry_source`。骨数相同、
StudioMDL 能编、HLMV 能开，都证明不了几何来自哪里。

## 2. 阶段 A：锁定输入与目标接口

开工前记下：

- 用户源 Blend / VRM / 贴图的路径、大小和哈希；
- 已验收的世界模型 Blend、world SMD 和导出报告的哈希；
- 目标原生 arms 的 MDL / VVD / VTX，及反编译出的接口；
- 参考 arms 的 MDL / VVD / VTX、QC、SMD 和材质闭包；
- L4D2 build，StudioMDL、HLMV、VPK 工具的路径和哈希；
- 正式目标路径，例如 Rochelle 的 `models/weapons/arms/v_arms_producer_new.*`。

原始输入只读。选面、坐标转换、权重转移、QC 生成、编译，每一步都写到新目录并输出 JSON 报告。
当前输入从锁定记录读，不要按「最新文件」或修改时间猜。

完成标准：六种来源已分开；源和参考都有哈希；目标的三件配套文件路径已在当前游戏资源里核实。

## 3. 阶段 B：在源模型上选三角面

### 3.1 按语义选，不按包围盒裁

可靠的选面依据：

- 手臂隐藏 / 显示 shape key 的非零顶点并集；
- 原角色骨组里 Shoulder、UpperArm、LowerArm、Hand 和五指的权重；
- 按共享完整边计算的面连通块；
- 源材质槽，以及明确的服装 / 腕饰对象；
- 侧向、最小高度和平均臂权重，只用于连通块级别的复核。

不要只按 X / Y / Z 长方体裁。宽袖、腕环、飘带和衣服主体常在空间上重叠，坐标裁剪容易漏掉袖套，
或者把胸腹、裙摆和装饰线带进第一人称。

连通关系按「共享完整边」定义。只共享一个顶点的部件在 Blender 里可能贴在一起，但不应合成一块。

### 3.2 选面结果写成 polygon 索引 manifest

manifest 至少记录：

```text
源 Blend 路径 + 哈希
对象名
顶点 / 边 / polygon 数
拓扑哈希，或有序的 polygon-顶点合同
选面规则和参数
排序去重后的 polygon 索引
三角数和材质名
各连通块的 bounds 和权重统计
```

权重阈值只在锁定的原始骨组上算。世界模型重新绑定后，即使拓扑没变，权重分布也可能变；在派生 Blend
上跑同样的阈值会选出不同的区域。正确顺序：先在原始源上生成 polygon 索引，再证明派生对象的顶点、边、
polygon 顺序和拓扑哈希完全一致，最后复用这些索引。

拓扑对不上就停下来重建 manifest，不要退回按坐标近邻去猜 polygon 对应。

### 3.3 肩口和脱离的腕饰

裁掉胸腹后，肩根通常会留下开口。这不算失败：成熟的 view arms 本来也常保留镜头外的上臂残段。
要在 HLMV 和游戏的极限动作里看它会不会露出来；会露的话，只外扩一圈切边或封住切口环，
不要把整个躯干并进 viewmodel。

脱离式的腕环、管线或袖口按独立的边连通块保留。不要拿某次审计产生的连通块序号当长期 ID，
要保存首面、面数、bounds、权重和拓扑签名。

最终的正权重闭包还要设语义硬排除。Karin 的 `Outer*` 属于腰和裙摆，`Code*` 是耳机线，
`Pocket_String*` 和 `Back_Ribbon*` 也不是手臂附件，任何一个出现在最终 arms 的正权重闭包里就判失败。
Karin 源模型的手臂链除手指外，没有需要新增到 view 接口的自定义附件骨；脱离的腕环和管件由标准手臂骨
加少量 Chest / Spine 权重驱动。

### 3.4 Karin 实测

三个对象的拓扑：

| 对象 | 顶点 / 边 / polygon |
| --- | --- |
| `Body.001` | 12794 / 36680 / 24044 |
| `Body.003` | 11895 / 35102 / 23228 |
| `Body.006` | 10950 / 31390 / 20464 |

shape key 的名字本身不算语义证据。七个 OFF key 在三个对象上都同名存在，只有 `Body.003` 有实际位移：

| key | 非零顶点 | 最小正位移 |
| --- | ---: | ---: |
| `Shoulder_OFF` | 332 | `0.0155216691` |
| `UpperArm_OFF` | 160 | `0.0207138371` |
| `Elbow_OFF` | 222 | `0.0188647344` |
| `LowerArm_OFF` | 160 | `0.0162176419` |
| `Wrist_OFF` | 128 | `0.0112709343` |
| `Hand_OFF` | 906 | `0.0050209208` |
| `Finger_OFF` | 3,106 | `0.0001368093` |

这些计数在 epsilon 从 `0` 到 `1e-5` 之间都稳定；`Body.001` 和 `Body.006` 上同名的七个 key 位移全为零。
所以要逐对象算实际位移，不能见到 `Hand_OFF` 这个名字就直接选面。

| 可见部分 | 选法 | 结果 |
| --- | --- | ---: |
| `Body.003` / `Body` | 七个手臂 OFF key 的非零顶点并集，三角面的三个顶点都要命中 | 9,636 tris |
| `Body.006` / `ClothA_Blue` | 四个连通块，经边连通、空间位置和臂权重共同确认 | 2,064 tris |
| `Body.001` 主袖 | 在主体连通块内按 19 根同侧源骨权重的中位数选面，再取最大的边连通区域 | 左右各 2,213 tris |
| `Body.001` 脱离腕饰 | 排除主体后，按边连通块、侧向、高度和平均臂权重复核 | 左右各 958 tris |

合计 `Body=9636`、`ClothA_Blue=2064`、`ClothB_Blue=6342`，共 18,042 tris。这些数只对那一份源文件有效。

Karin 的选面合同分在两份报告里：精确阈值和 polygon 索引一份，逐对象的计数和拓扑哈希由另一份审计证明，
而且两份都在工作目录 `work/` 下，清理时证据会丢。以后的构建器应把拓扑直接写进主 manifest，
合并后放进 `reports/`，由发布 manifest 记录路径和哈希。

## 4. 阶段 C：保住当前 Basis，优先从已验收的 world SMD 抽取

### 4.1 Blender 清 shape key 的陷阱

复制网格后直接删掉 shape key，可能丢掉派生 Blend 当前 `Basis` 里已经写入的比例 / 姿势变换。安全顺序：

```text
记下 key_blocks["Basis"].data[].co
  -> 清除 shape key
  -> 把记下的坐标写回 mesh.vertices[].co
  -> 更新网格
  -> 删除未选中的面
```

Karin 的一个失败候选就是先清了 key、没写回 Basis：它保留了派生骨架和权重，导出的却是旧坐标。
之后再正确的 bind 公式，也只会把错误输入放大成缩臂、错位和长刺。

### 4.2 已验收的 world SMD 是更稳的输入

如果 world SMD 的导出报告能证明：

- 最终 Basis、单位和 world bind 已经应用；
- 网格已三角化；
- SMD 三角顺序等于 Blender polygon 顺序；
- 材质、法线、UV 和权重已随世界模型验收；

就可以按 manifest 的 polygon 索引，从 world SMD 原样复制每个三角块。位置、法线、UV、材质、
权重骨 ID 和权重值、SMD 头都来自同一个已验收的来源，不会因为临时裁剪的 Blend 带进新的隐藏状态。

SMD 顶点行开头的骨 ID 是旧格式的后备 / 父骨字段，不是 Blender 的顶点或 polygon 索引。
只有导出时保存的顺序合同能把 polygon manifest 对应到 SMD。Karin 当时的 world 导出报告没有直接保存
polygon 到三角的映射哈希；最终的可信度来自抽取报告：对全部 54,126 个顶点角逐项回归位置、材质、父骨、
UV 和权重，并断言三角块是原样复制。以后的导出器应直接输出这份映射和哈希。

Karin 的抽取结果：`Body` 9,636、`ClothA_Blue` 2,064、`ClothB_Blue` 6,342 个三角面；位置最大误差不超过
`7.51e-6` Source 单位，材质、UV、权重骨 ID 和权重值零不一致。

完成标准：三角闭包等于 manifest；Basis 已明确烘焙；抽取结果与 world SMD 的原始三角块逐项一致。

## 5. 阶段 D：把世界模型几何放进 view rest 空间

### 5.1 逐影响骨换算只是候选

线性蒙皮假设下，把 world 骨 `s` 的 bind 顶点换到 view 骨 `m(s)`：

```text
p_view = sum_s w_s * B_view[m(s)] * inverse(B_world[s]) * p_world
```

法线用对应线性部分的逆转置，再重新归一化。映射到同一目标骨的权重先合并，再裁到引擎允许的最大影响数并归一化。

公式没错，离散的骨映射却可能不连续：相邻顶点分别落到 `VRD`、`Forearm_driven`、`Driven_ulna`、`Hand`
的不同空间分支，腕口就会出现长刺或拉片。Karin 的演进：

| 候选 | 边长比超过 10 倍 | 最大比 |
| --- | --- | --- |
| 旧候选（未烘 Basis） | 202 tris / 268 edges | `44.7794x` |
| 烘好 Basis、改用 world SMD 输入，仍逐影响骨换算 | 17 tris / 28 edges | `26.5340x` |
| 统一相似变换 | 局部非均匀拉伸为 0 | — |

所以 Basis 修复和辅助骨映射的连续性是两道独立的检查。

### 5.2 量三角边长

对每条源三角边 `e=(i,j)`：

```text
r_e = length(p'_i - p'_j) / length(p_i - p_j)
```

统一相似变换下所有 `r_e` 都等于同一个缩放值；局部比值大幅离群，说明拓扑被非均匀拉伸了。
至少报告 min、median、p99、max，以及 `>2x`、`>5x`、`>10x` 的计数。最显眼的竖刺消失，
不代表这一项通过。

### 5.3 保形相似变换 + 同角色最近点权重转移

有同角色成熟 view arms 时，职责再拆开：

1. 对源几何的位置和法线施加一个全局统一的相似变换（similarity），放进参考的 view rest 空间；
2. 源拓扑、UV、材质和法线的来源保持不变；
3. 只从参考 rest 空间的点样本复制 view 骨权重；
4. 沿源拓扑邻接平滑权重；
5. 平滑结束后一次性裁到最多三影响并归一化。

Karin 正式用的 `transfer_reference_arm_weights.py` 算法是：参考 SMD 各顶点角的位置四舍五入到五位小数后去重，
同位置重复角的权重先平均再归一化；然后对每个源顶点角按欧氏距离找最近的参考位置，复制该点的权重。
它不求最近三角面，不做重心插值，也没有材质或侧别约束。生成报告里把它简称为
`nearest rest-space surface sample`，这个标签不准确，以脚本实现和本文为准。

`transfer_reference_arm_surface_weights.py` 才是最近参考三角面 / 重心插值的实验分支，没有用于最终候选。
不要因为「surface」听起来更成熟就悄悄换算法；要比较参考距离、左右泄漏、同位置一致性和三角内顶点角连续性，
再重新确定正式候选。

不要每轮平滑后都裁到三影响。提前裁会不断丢掉弱影响，形成新的硬边。最近点权重没做连续性检查，
也不能当最终权重：逐点硬转移常在同一个三角形内部跳变。

Karin 最终实测：

- 全局缩放 `1.072`，偏移 `[0, 1.43, 0.14]` Source 单位；
- 54,126 个三角边样本的比值在 `1.071999999999585..1.072000000000341` 之间，局部非均匀拉伸为 0；
- 最近点权重沿拓扑平滑 24 轮，自身权重 `2.0`，最后一次裁到三影响；
- 实际带权骨 38 根，最多三影响；
- 同坐标权重不一致 0，左右骨链泄漏 0，跨中线三角 0；
- 三角内顶点角权重的 L1 差：p99 `0.647931`、p999 `0.783932`、max `0.973791`，`>1.0` 为 0。

`serialized_zero_weight_links=256` 是六位小数文本序列化留下的极小影响，属于清洁度记录；StudioMDL
编译后最多三影响的要求仍然满足。新脚本应在写 SMD 前删掉量化后为零的链接；这一项不阻断，也不是几何撕裂。

放置参数只属于 Karin。放置报告锁定了结果和参考距离（median `0.3442`、p90 `1.4114`、p99 `3.8680`、
max `6.7367` Source 单位），但没有记录 `1.072` / `[0,1.43,0.14]` 是怎么得来的：拟合目标、搜索过程、
骨或表面锚点、残差接受阈值都没有。这是复现链上的已知缺口，以后的放置报告要保存拟合方法、输入锚点、
目标函数、搜索边界和阈值。边长保形只能证明没有撕裂，证明不了位置对。

## 6. 阶段 E：绑定 viewmodel 接口与动画

世界模型和第一人称手臂是两个独立的编译目标。不要因为目标是 Rochelle，就把原生 Rochelle 的 66 骨 rest
直接套到动漫角色的手臂上，那会把手掌、手指、锁骨和前臂比例压回原生体型。

从成熟参考继承接口时，逐项锁定：

- SMD `nodes` 的名称、索引、父级和 frame 0 rest；
- QC `$definebone` 的行数、顺序和数值；
- `$bonemerge` 的行数和顺序；
- viewmodel 真正用到的前臂辅助骨和 `thumbroot`；
- `idle` 和比例动画的 SMD、flags，以及绝对 / delta 语义；
- bbox、illumposition、surfaceprop、contents 和 cdmaterials；
- 正式 modelname 和唯一的预览别名。

Karin 参考接口里的关键辅助骨，父骨都是同侧的 `Forearm`：

| 侧 | `thumbroot` 索引 | `Driven_ulna` 索引 / local X | `Forearm_driven` 索引 / local X |
| --- | ---: | --- | --- |
| L | 25 | `26 / 6.868280` | `27 / 3.358414` |
| R | 47 | `48 / 6.694323` | `49 / 3.201679` |

Karin 沿用参考的 55 节点、55 行 definebone、49 行 bonemerge，保留左右 `Forearm_driven`、`Driven_ulna`
和 `thumbroot`。最终检查要求节点的索引、名称、父级、rest 与锁定参考一致，55 行 definebone 和 49 行
bonemerge 逐行一致；编译后只有 `idle` 和 `arml_proportions` 两个序列，flags 分别为 `0` 和 `1289`。
`arml_proportions` 是隐藏、实时、循环、自动播放的**绝对**动画，不能套用世界模型的 delta 比例做法。

世界模型的 `VRD_L/R` 不属于这套 55 骨接口。优先靠同角色最近点权重转移加拓扑平滑，恢复前臂辅助骨的
权重分布；实在重做不了，才用项目里有证据的折叠比例。Karin 的后备比例：

```text
VRD_L -> 0.410034 L_Forearm_driven + 0.589966 L_Driven_ulna
VRD_R -> 0.362251 R_Forearm_driven + 0.637749 R_Driven_ulna
```

这些不是通用常量。

完成标准：可见 SMD 与参考 SMD 的哈希不同；节点、rest、QC、序列接口按合同一致；只属于世界模型的辅助骨
没有进入 view 接口；最多三影响，没有缺失骨。

## 7. 阶段 F：材质来源与拒收检查

第一人称材质复用本项目的图集，或放进本项目专有的命名空间。不要为了省事把参考手臂的 VMT / VTF 闭包一起打包。

Karin 允许的材质名和路径：

```text
Body
ClothA_Blue
ClothB_Blue
models/survivors/karin_pt/
```

拒收：

- 旧参考 arms 的 MDL、VVD、DX90.VTX 三件，按哈希列入拒收名单；
- 与参考 VVD / VTX 逐字节相同的配套文件；
- MDL 里出现 `mechanic`、`ko_komado_pt`、`clotha_pink`、`clothb_pink`；
- 参考 Mod 原来的五个材质名；
- 发布树里任何 `materials/ko_komado_pt/**`。

哈希、字符串、路径集合三种检查要同时做。只扫字符串会漏掉不含字符串的 VVD / VTX；只比哈希会漏掉
轻微重编过、仍带着旧材质的候选。

## 8. 阶段 G：QC、StudioMDL 与编译结果

QC 生成器可以从参考复制审计过的接口行，但下面几项要重写：

- `$modelname` 改成目标正式路径；
- `$bodygroup "arms" { studio "arms.smd" }` 指向从源模型生成的 SMD；
- `$cdmaterials` 改成本项目的命名空间；
- 预览版只改 `$modelname`，其他输入与正式 QC 同源。

每次 StudioMDL 编译后审计：

- 返回码，warning / error 分类；
- MDL / VVD / VTX 版本和共享 checksum；
- 编译后的骨、材质、序列数；
- 每顶点最大影响数；
- 正式配套文件的哈希；
- QC 输入哈希和工具哈希。

Karin 正式编译出 `v_arms_producer_new.mdl` / `.vvd` / `.dx90.vtx` 三件，checksum 一致。SourceIO 读回
55 骨、11,620 个编译顶点、18,042 tris、三个项目材质、最多三影响。另做的只读二进制核对确认：49 根编译骨
带 `0x40000 BONE_USED_BY_BONE_MERGE`，两个序列 flags 为 `0` 和 `1289`，两个动画都是一帧。

Karin 还缺一份机器可读的编译后接口合同，把编译后的节点顺序、父级、rest，49 个 merge 标志，序列和动画数
及 flags 汇总到一起。QC JSON 里的 55 / 49 计数和 SourceIO 读回的 55 骨代替不了它。以后的项目要加专用的
MDL 解析器，并让发布 manifest 记录这份合同的路径和哈希。

## 9. 阶段 H：HLMV 要证明加载的是谁

正式路径可能被游戏的虚拟文件系统解析到原版或别的 addon。给预览单独编译一个唯一别名，从隔离的 game root
加载；别名 QC 除 `$modelname` 外与正式 QC 同源。

至少保存这些视角：正面整体、斜侧面、左右腕口、掌心和手指、肩口切口或残段、宽袖和脱离腕饰，
可用时还有 idle / 比例序列。

单张正面图证明不了没有漏袖、腕环重叠、掌心破面或混入参考几何。截图保留窗口标题或模型路径；
必要时附上别名 QC 与正式 QC 的输入哈希差异。

Karin 最终只有正面和斜侧两张 HLMV 截图，能证明唯一别名静态加载、没有明显长刺；左右腕口、掌心手指、
肩口切口、背面和比例序列都没覆盖，完整的视角矩阵仍是证据缺口。HLMV 静态通过也不等于各种武器动作通过。

## 10. 阶段 I：组装、VPK 与运行时挂载

arms 的 MDL / VVD / VTX 三件在同一轮里原子替换。以上一版已接受的散装文件树为基线时，只允许 manifest
声明的路径变化；旧参考材质目录整个删掉，其他世界模型、HUD、材质文件哈希不变。

`vpk.exe l` 和逐文件的包内校验只能证明归档结构，证明不了这次游戏会话挂上了它。发布名用唯一、短的 ASCII 名，
保守起见不超过 32 字符。完全退出游戏后再安装，移走旧的长名包和覆盖同路径的包，然后完整启动。

运行时用这两条命令取证：

```text
show_addon_load_order
show_addon_metadata
```

Add-ons 菜单的勾选框、磁盘上文件存在、`addonlist.txt` 的静态内容，都不是最终的挂载证明。

Karin 的 SourceArms 包曾经离线完全正确、游戏里却显示原版 Rochelle，当时用的是 66 字符的长文件名。
离线核对过：包内文件与散装树逐字节一致；世界模型 MDL / VVD / VTX / PHY 与之前已生效的 SelfIllum 版本相同；
没有别的启用 VPK 提供同一 `survivor_producer` 路径；两次进图测试都发生在游戏把 SourceArms 条目写成
enabled 之前。修复没有重编任何文件，只是在游戏关闭时改用唯一短名 `KarinPT_Rochelle_SourceArms.vpk`、
移走旧的长名副本、在 `addonlist.txt` 里只启用一次并放在前面，然后完整重启。

2026-08-14 用户实机确认生效（`runtime-confirmed`）：包已挂载，Rochelle 被替换，不再回退原版；
源模型生成的手臂作为正式候选保留，不回退到参考 Mod 的二进制手臂。这次同时改了文件名、旧副本、启用状态、
优先级和重启时序，又没有故障会话的 `show_addon_load_order` 输出，所以只能确认组合修复有效，
不能把长文件名单独认定为根因。短 ASCII 名作为保守的发布规矩保留。

## 11. 实机测试顺序

先把「挂没挂上」和「动画对不对」分开：

1. 角色替换是否出现，第一人称是否不再回到原版；
2. 常用长枪、手枪 / 双枪、近战；
3. idle、瞄准、射击、换弹、推击；
4. 医疗包、药瓶、针、投掷物和携带物；
5. 倒地、受伤和其他特殊 viewmodel 状态；
6. 左右腕口、掌心、手指、肩口、袖子、腕饰与武器的穿插；
7. 不同 FOV / 分辨率下的构图。

每条结果记下候选的版本和哈希、地图、武器、动作、FOV、截图或录像，以及同时启用的其他 addon。
实机确认只覆盖实际测到的武器、地图和动作：Karin 2026-08-14 的确认只证明挂载和替换，各武器、换弹、推击、
药品、投掷物、倒地动作、FOV 和肩口极限姿势都没有逐项测过。

## 12. 反面做法

| 做法 / 现象 | 为什么失败 | 应做的检查 |
| --- | --- | --- |
| 在参考 MDL 里把 `mechanic` 定长替换成 `producer`，VVD / VTX 原样搬 | 只改了目标名，可见网格和材质仍来自参考 Mod | 源 polygon manifest、world SMD 来源链、旧哈希和命名空间拒收 |
| 按坐标框裁手臂 | 漏掉宽袖和腕饰，或带进胸腹、裙摆 | shape key、源骨权重、完整边连通块 |
| 在重新绑定后的 Valve 权重上重算源阈值 | 重绑定改变了权重，选面数量漂移 | 在原始源上生成索引，拓扑一致时映射 |
| 清 shape key 前没写回 Basis | 导出旧坐标，骨架和权重与网格不在同一空间 | 记下 Basis → 清除 → 写回，或从 world SMD 抽取 |
| 逐影响骨公式数值正确就直接发布 | 辅助骨 / VRD 映射在相邻顶点间不连续 | 三角边长比、HLMV 腕口检查 |
| 最近参考点权重逐点硬赋值 | 三角内部权重跳变，动作时撕裂 | 拓扑平滑、同位置一致、侧别泄漏、顶点角 L1 |
| 每轮平滑都裁到三影响 | 弱影响反复丢失，形成硬边 | 用完整权重迭代，最后一次才裁 |
| 用原生 Rochelle rest 代替同角色 view 接口 | 动漫手掌、手指、前臂比例被压回原生体型 | 槽位来源和 rest / 接口来源分开 |
| 保留参考的 `ko_komado_pt` 材质 | 外观和来源仍属于参考包 | 只允许项目图集命名空间，实际路径等于 manifest |
| HLMV 打开正式同名路径 | 可能加载到原版或别的 addon | 唯一别名 + 隔离 game root + 带窗口标题的截图 |
| VPK 包内校验通过就认为游戏已加载 | 归档正确和运行时挂载是两层 | load order / metadata、唯一短名、完整重启 |

## 13. 交接时要保存的报告

```text
source-lock.json
source-arm-selection-manifest.json
world-smd-extraction-report.json
view-space-placement-report.json
weight-transfer-and-continuity-report.json
arms-qc-contract.json
studiomdl-run.json
compiled-arms-contract.json
hlmv-screenshot-manifest.json
loose-tree-manifest.json
vpk-payload-validation.json
runtime-test-report.md
```

这些报告要能让接手的人回答四个问题：看到的三角面从哪来；为什么这套 55 骨（或别的）接口能驱动它；
编译输出用的是否仍是本项目的材质；这次游戏会话是否真的挂载了它。

## 14. 脚本与相关文档

Karin 各阶段用的脚本都在项目的 `src/scripts/` 下，职责见 [自动化脚本目录](12-automation-script-catalog.md)，
命令见 [命令配方](14-command-recipes.md)：

| 阶段 | 脚本 |
| --- | --- |
| 选面 | `build_source_arm_selection_manifest.py`、`audit_first_person_arm_components.py` |
| world SMD 抽取 | `extract_source_first_person_arms_from_world_smd.py` |
| view 空间放置 | `build_view_arms_rigid_alignment_smd.py` |
| 权重转移与平滑 | `transfer_reference_arm_weights.py`（正式）、`transfer_reference_arm_surface_weights.py`（实验）、`smooth_transferred_arm_weights.py` |
| 候选审计 | `audit_first_person_arms_surface_candidate.py` |
| QC | `generate_source_first_person_arms_qc.py` |
| 组装与 VPK 校验 | `assemble_source_arms_release.py`、`validate_vpk_tree.py` |
| 挂载修复 | `repair_runtime_mount_name.ps1` |

相关文档：

- [骨架、绑定与角色比例](03-rigging-retargeting-and-proportions.md)
- [QC、编译与模型预览](07-qc-compile-and-hlmv.md)
- [第一人称手臂、HUD、打包与发布](08-arms-hud-packaging-release.md)
- [排障手册](09-debugging-playbook.md)
- [Karin 案例](11-karin-case-study.md)
