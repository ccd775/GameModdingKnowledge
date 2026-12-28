# 排障手册

先从症状定位到最小的数据层，再改源头数据。不要在最终 VPK 里盲改，也不要用一次全量重建掩盖根因。
各表里的案例数值都是 `case-derived`。爆指、假性左右互换、source-fit 和发根拉丝的跨层决策树见
[Source-fit bind、动画接入与 procedural 回归排障](18-source-fit-bind-procedural-regression.md)。

## 1. 先分层

| 层 | 典型证据 | 先查什么 |
| --- | --- | --- |
| 源模型 | Blend / VRM 审计 | 单位、shape key、骨架、权重、材质连接 |
| 导出 | SMD / VTA | 骨变换、顶点、权重、材质名、第 0 帧 |
| QC / 编译 | StudioMDL 日志、MDL / VVD / VTX / PHY | warning、骨裁剪、sequence、checksum、include |
| 材质 | VMT / VTF 解码 | patch、贴图闭包、flags、mip、shader pass |
| 打包 | 散装文件树 / VPK 内容 | 缺失、多余、哈希、过期文件 |
| 运行 | HLMV / 游戏截图和录像 | 实际加载的对象、动作、光照、胆汁、物理 |

散装树本身就错，不用先查 VPK。HLMV 里唯一别名正确、游戏里却错，再查目标路径、挂载优先级和冲突的 addon。

## 2. 加载与挂载

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| Add-ons 菜单显示已启用，游戏里却完全是原版角色 | VPK 内容与已接受散装树是否一致；目标 world 四件是否齐全、与上一个已生效候选是否相同；已启用 VPK 里有没有同一目标路径；`addonlist.txt` 的实际状态和优先级；VPK 文件名长度（步骤见 §2.1） | VPK 没进入这次运行的搜索路径：文件名过长（兼容风险）、旧副本、启用状态或优先级、重启时序。修：同一个 VPK 改成唯一短名，在游戏关闭时预先启用，再完整重启 | 重做模型；只看菜单勾选框、磁盘上有文件或 `addonlist.txt` 内容就判定已挂载；只按文件名猜冲突 |
| 启用 mod 后地图加载时稳定崩溃，关掉就正常 | minidump 的异常码、模块、归一化偏移和调用栈；编译后 VVD LOD0 顶点数；逐 strip-group 的 VTX 索引映射（步骤见 §2.2） | 崩溃落在 `studiorender.dll` 的顶点 / 切线读取路径上时，多半是 world MDL / VVD / VTX 的数据坏了。Riptide：153,854 顶点、VTX 映射坏；修复候选 59,248 顶点、映射完整 | 把「启用才崩」当根因；同时拆 HUD、PHY、jiggle、flex 和材质；凭 StudioMDL 退出码 0、没有 warning、checksum 一致就认定 VTX 正确 |

### 2.1 挂载排查步骤

1. 用 Valve 的 `vpk.exe` 确认根路径没有多一层目录，并逐文件对比已接受的散装树。
2. 检查目标 world 的 MDL / VVD / VTX / PHY 是否齐全，和上一个已生效的候选逐字节比较。完全相同时，arms 或材质
   的变化不可能让世界模型单独回到原版。
3. 结构化扫描所有已启用 VPK 里的同一目标路径，核对 `addonlist.txt` 里的实际状态和优先级。
4. 检查运行时的 VPK 名：短 ASCII 主干，建议不超过 32 字符（理由见 [打包与发布](08-arms-hud-packaging-release.md)
   §5.1）。`vpk.exe` 能读长名，不代表游戏的 Addons 管理代码不会截断它。
5. 完全退出游戏，备份 `addonlist.txt` 并保持原编码，移走旧的 / 长名的副本，把同一个 VPK 以唯一短名放进
   `addons`、设为第一个启用项，再完整重启。不重编任何内容。
6. 在故障会话里执行 `show_addon_load_order` 和 `show_addon_metadata`。只有这两项能证明引擎实际挂载了它；
   独特的替换效果在复测中恢复，也可以记为挂载成功，但不能据此还原唯一根因。

Karin SourceArms 用 66 字符的文件名时，离线逐文件校验和世界模型闭包都正确（world 四件与此前已生效的 SelfIllum
候选完全相同，也没发现别的已启用 VPK 提供同一路径），游戏里却是原版 Rochelle。改用 31 字符的短名
`KarinPT_Rochelle_SourceArms.vpk`，没有重编任何内容，VPK 哈希不变；2026-08-14 经用户实机确认组合修复后 mod
生效（`runtime-confirmed`，见 [Karin PT 案例](11-karin-case-study.md)）。这次同时改了启用状态、旧副本、优先级和
重启时序，又没有故障会话的 load-order 输出，所以只把「短名 + 唯一副本 + 预先启用 + 完整重启」记为确认有效，
长名缓冲区只记为兼容风险，不说它是唯一根因。

### 2.2 加载崩溃排查步骤

1. 立刻复制所有 minidump，记下哈希、时间和候选 VPK 的哈希。
2. 比较异常码、模块、ASLR 归一化后的偏移和调用栈。反复落在同一偏移，说明是确定性的数据问题。
3. 反汇编故障点附近的指令，从寄存器还原顶点索引 / 基址，再映射回 MDL 的 bodypart / model / mesh、VTX 原始 ID
   与 VVD 上界。
4. 查编译后的 VVD LOD0：工程目标 `<=60,000`，`>=65,535` 拒绝。
5. 逐 strip-group 验证：VTX 原始索引在 mesh 内，加上 mesh 起点后在 model 内，最终的全局索引在 VVD 内；每个
   model 都覆盖完整。
6. 验证实际安装的 VPK 与发布哈希一致；扫描已启用 addon 里的相同目标路径，排除混包。
7. MDL / VVD / VTX / PHY 作为同一轮配套文件整体替换。`<60k` 且映射干净后仍然崩溃，再在同一几何基线上按
   动画 / flex、procedural / VRD、PHY、arms / HUD 分组二分。

案例见 [Riptide Louis 案例](16-riptide-louis-case-study.md)。

## 3. 体态、比例与落地

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| 缩头缩肩、上半身 / 腹部被拉长 | 源角色、同角色成熟参考、当前 SMD 和编译 MDL 的骨端点；最终 bind 骨架里有没有写进原生的 local 平移；include 顺序和比例 sequence flags | 把自定义网格或整套骨架硬对齐到原版 survivor 的比例，只留了动画接口，丢了角色的 rest 姿势。修：恢复角色 rest 骨架，用项目锁定 flags 的 autoplay 比例 delta 接上所选动画基准 | 拉伸网格去迁就 survivor 的身体 |
| 脚陷地或悬空 | 实测鞋底最低点和目标地面；单位；source / reference SMD 是否一致 | 多半是比例 target 的 pelvis 地面基准错，也可能是单位或 source / reference SMD 不一致。修：只在比例 target 里调 pelvis 平移，在 bind、idle、walk、run、crouch 下都检查 | 凭截图估值；给鞋、脚骨、网格、IK、bbox、布娃娃各做一份单独补偿 |
| 脚从鞋里露出来 | 每个同名的高跟 / 鞋型 shape key 的非零 delta | 高跟鞋或鞋型 shape key 没真正烘焙进 Basis。修：把有效的 key 烘焙进 Basis 和所有保留的相对 key，删掉已烘焙的 key 再导出 | 只看 shape key 的名字 |
| 明显偏矮还额外屈膝，但鞋底大致接地 | 输出槽位、主动画、corrective 来源与哈希、rest 骨架、sequence 合同分别核对；target、corrective 与编译 delta 中 Thigh / Calf / Foot / Toe 的 parent-local 平移和链长（步骤见 §3.1） | 把输出槽位当成了动画基准，或主 include 与 corrective 平移的来源不一致。错误的 subtract 压短了 Calf / Foot / Toe 链，Foot IK 只能在变短的腿上求解，于是又矮又弯。Riptide 的 Manager / Biker 混合基准让角色顶部矮了约 8.04 Source 单位，换成匹配的 TeenAngst corrective 后恢复 | 用 Pelvis 地面偏移修身高或腿长；移动 Foot / Toe 或鞋网格；从 `survivor_manager` 这类路径推断动作族；强求所有动画的腿都伸到 180 度 |

### 3.1 偏矮屈膝排查步骤

1. 分别核对输出槽位、主动画、corrective 来源与哈希、rest 骨架和 sequence 合同。
2. 对比 target、corrective 与编译 delta 中 Thigh / Calf / Foot / Toe 的 parent-local 平移和链长。
3. 在一帧 reference / rest 姿势里看腿链是否接近目标 rest；真实 idle 的制作姿势另外单独评估。
4. Zoey / TeenAngst 的 idle 本来就自然屈膝、带 foot IK。目标是消掉额外的链缩短，不是让所有动画的腿都伸直。
5. 接地和 corrective 链长是两个问题，分开修。

背景见 [Zoey 动画基准](15-animation-basis-slot-and-zoey.md) 和 [Riptide Louis 案例](16-riptide-louis-case-study.md)。

## 4. 骨架与动画

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| 编译成功，但骨数变少、附件骨消失 | 预期骨清单与编译后骨清单 | StudioMDL 裁掉了没有权重、也没有 procedural / VRD / attachment 引用的辅助骨。修：恢复真实的权重和 procedural 规则（[附件与物理](05-physics-and-procedural-bones.md) §2） | 只把缺的骨名重新写进 QC |
| bind 正常，动作严重扭曲 | 公共 ValveBiped 骨的父级是否匹配动画接口；local 平移是否混用了米和 Source 单位；比例 reference / target 是否放反；delta 旋转是否意外不是单位阵；include 顺序和 sequence 声明是否变了；同一根骨是否被重复预变换 | 上面任何一项 | 只看 bind 姿势就放行 |
| 待机像 T Pose；修了一次骨轴后头歪、下巴前伸 | 编译后比例 delta 与合同的差；各本地序列的位置 / 旋转来源；网格角点的 bind 位移（步骤见 §4.1） | 两个数据层同时出错：比例 delta 把 Forearm / Hand 的大侧轴误差带进了 idle；为了迁就原生 bind，又用逐骨 LBS 把头、头发、宽袖等可见网格预扭了。修：有证据的 Source 自定义旋转 + 源枢轴 + 零逐骨网格重烘焙（[Karin Nyako → Hunter 案例](20-karin-nyako-hunter-case-study.md)） | 当成一个问题继续转 Head 或整条手臂；用「原生旋转 + 全身 LBS 补偿」；直接拿 Blender / VRM 的 `bone.matrix_local` 当 ValveBiped 框架 |
| 手指放射状爆开，或双臂看起来左右互换 | 左右 clavicle / upperarm / forearm / hand / finger 的名称、索引、父骨和侧别符号；原始 parent-local 动画轨（步骤见 §4.2） | 名称、父链、侧别和原始动画都对、网格却离枢轴几个 Source 单位时，「左右互换」通常是旋转中心错了，不是动画真的互换；也可能用了错误的 corrective、纯长度 / 归一化轴算法或模型专用的静态修正。修：改用 source-fit 枢轴，或重新证明 target-fit bind | 看截图直接交换 L / R 骨名 |
| 手臂像折成四段，但 bind、L / R 和全局边长检查都正常 | 核心 Clavicle / UpperArm / Forearm / Hand 的名称、索引、父骨、world 旋转来源和枢轴来源；整条代表动画的 predelta FK + CPU LBS（步骤见 §4.3） | 先当成完整 bind 基底或关节运动学失败，而不是默认的权重问题；也可能是袖子、手套等服装辅助骨的权重来源错了。Witch v0.2 是「旧边长 / HLMV 检查都通过、游戏里仍折臂」的反例（[Karin Y → Witch 案例](19-karin-y-witch-case-study.md)） | 先交换 L / R；全局涂权重；放宽边长阈值；把整片袖子锁到上臂；因为名字含 `Arm` / `Sleeve` 就把服装辅助骨硬塞给 UpperArm |
| sequence 数变少、动作缺失 | `$declaresequence` 的总行数、去重后数量和重复项；编译后的 local / virtual sequence | 生成 QC 时把原生 `$declaresequence` 去重了；重复行也可能是接口的一部分。修：保留原始声明行和顺序 | 自动去重 |

### 4.1 T Pose 与歪头排查步骤

两个数据层并行查：

1. 对每根公共核心骨解码编译后的比例 delta，验证
   `actual_delta ~= target_bind_local_position - animation_bind_local_position`，并检查旋转 delta 是否符合合同。
   Forearm / Hand 的大侧轴误差会把 T Pose 漏进 idle。
2. 分别解码 `reference`、`CustomModel`、`ragdoll` 等一帧本地序列，确认各自用的是原生还是自定义的位置与旋转来源，
   不能默认三者姿势相同。
3. 统计每个 world 网格角点相对 source-fit 相似变换基线的 bind 位移。source-fit 候选的大部分网格如果又被逐骨 LBS
   移动过，头、头发、宽袖可能已被预扭，即使关节轨迹数值看起来已经修好。
4. 比较编译后的自定义 bind 与锁定的 Source 参考在 Head / Neck 上的四元数。
5. 合成真实 include ANI 的站立 / 蹲下帧，比较手腕相对锁骨的下倾、Head 的 world 四元数，以及已知好 / 已知坏的
   候选，不要只看静态 SMD。

### 4.2 爆指与假性左右互换排查步骤

1. 比较左右 clavicle / upperarm / forearm / hand / finger 的名称、索引、父骨和侧别符号。
2. 比较 light 与主模型的原始 parent-local 动画轨，而不是先比最终的 global 姿势。
3. 解码编译后比例 delta 的逐轴平移和四元数旋转，检查有没有用错 corrective、纯长度 / 归一化轴算法或模型专用的
   静态修正。
4. 计算每根手 / 指骨带权几何的质心、最近表面点和最远点到 bind 枢轴的距离，和源模型比较。
5. 对有代表性的 light 帧做编译后的 CPU 蒙皮，检查指骨段长、左右侧别、带权半径和三角绝对边长。

### 4.3 四段折臂排查步骤

1. 锁定核心 Clavicle / UpperArm / Forearm / Hand 的名称、索引、父骨、world 旋转来源和枢轴来源；检查子骨的
   parent-local 平移是否沿着预期的骨轴。
2. 对一整条代表动画做 predelta FK + CPU LBS：比较相对 bind 的肘部弯曲变化、肩到手的伸展 / 链长、上臂 / 前臂的
   长度漂移、数值是否有限、样本覆盖。只看最终 global 姿势或全局边长分位数不够。
3. 检查 Body、袖子、手套等对象从源到目标的权重来源链：服装辅助骨应沿最近的有效形变祖先回落。
4. 分别审计关节区的同侧 / 对侧泄漏、Forearm / UpperArm 主导权重、局部连续性，以及减面后的拓扑覆盖。
5. 确认是局部权重过渡问题之后，才在已审计的 bind 空间区域做最小平滑；保留其他影响，再重跑下游的比例、编译、
   姿势、HLMV 和打包审计。

## 5. 第一人称手臂

完整流程见 [从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md)，Karin 的选面规则和放置参数见
[打包与发布](08-arms-hud-packaging-release.md) §2。

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| 外形、材质或拓扑仍像参考 mod | 最终 arms 三件与参考三件的哈希；MDL 里的字符串和发布路径（步骤见 §5.1） | 只把参考 arms 内部的 `mechanic` 改成 `producer`，VVD / VTX 和参考材质原样搬运；骨架兼容被误当成「可见几何来自用户 Blend」的证明 | 把 55 骨、bonemerge、sequence 相同当成网格来源证明；恢复 Karin 项目里已被否决的改名搬运方案 |
| 三角面数对，但整体位置、大小或比例错 | 删 shape key 前是否把 Basis 快照写回；world-bind 顶点是否只做了刚体平移、没做 view-bind 转换（步骤见 §5.2） | 复制选中的网格后直接 `shape_key_clear()`：Blender 删 key 时不会把当前变换后的 Basis 坐标留在基础网格上，导出回到了旧 Basis | 认为「公式对了」就过关；用一个没记录拟合目标和残差的经验 Z 偏移 |
| 静态长刺没了，但腕口还有小拉片，或武器动作时可能撕裂 | 所有三角边的输出 / 源长度比（全局相似变换可以整体缩放，同一候选的局部比率必须一致）；同坐标角点权重是否相同；左右几何有没有对侧骨串的权重；三角形三个角点之间权重向量的最大 L1 差，与成熟参考比较 | Basis 已修，但逐 influence 的 bind 转换在 `VRD`、`Forearm_driven`、`Driven_ulna` 与 `Hand` 的离散映射边界上仍不连续；或最近参考点的权重逐点硬赋值后没沿源拓扑平滑。修：先在拓扑邻接上扩散完整权重，最后一次性裁 top-3 并归一化（Karin 的参数和结果见 [08](08-arms-hud-packaging-release.md) §2.6）；重编唯一别名，从正面和斜侧面看腕口、掌心、手指、肩口和脱离的腕饰 | 每轮平滑都裁 top-3；局部比率不一致还放行 |
| 漏了袖子 / 腕饰，或把胸腹、裙摆、耳机线带进视野 | 选面是否在源哈希锁定的原 Blend 上做；源与派生对象的顶点数、边 / polygon 顺序和拓扑哈希是否完全一致；面区域是否按共享完整边连通 | 在重绑定后的 Valve 权重上重算源阈值；用坐标长方体裁面；按共享单个顶点连通；把一次审计里的组件序号硬编码到另一个拓扑版本。修：在原 Blend 上生成 polygon 索引 manifest，权重阈值只在原源骨组上算，拓扑完全一致才复用索引；脱离的腕饰也按完整边连通块，加侧向权重 / 空间条件选。肩根裁切通常会在相机外留下开口，这本身不算失败 | 肩根开口在极限动作里可见时，把整个胸腹主体并进 viewmodel（只扩一圈或封住切环）；让 `Outer*`、`Code*`、`Pocket_String*`、`Back_Ribbon*` 留在最终正权重闭包里（出现即失败，它们不是腕饰骨） |
| 转手腕时袖子塌陷，或前臂像一根硬管 | 参考 55 骨里两侧的两根前臂辅助骨及其 rest 是否保留；`LowerArm` 的权重映射到了哪里 | 把全部 `LowerArm` 权重映射到普通 `Forearm`，丢了 `Forearm_driven` / `Driven_ulna` 的扭转分布；或把世界模型的 `VRD_L/R` 当成 55 骨接口里的节点。修：优先从同角色参考在共同 rest 空间里转移扭转权重 | 把 world 的 `VRD` 加进 view 接口（它只能按有证据的比例折叠成辅助骨权重） |

### 5.1 「像参考 mod」排查步骤

1. 接口和视觉来源分开审计。55 骨、bonemerge 和 sequence 相同只证明接口兼容，证明不了网格来源。
2. 最终 arms 的 MDL / VVD / VTX 与参考三件做哈希负面比较。
3. 扫描 MDL 字符串和发布路径，拒绝 `mechanic`、旧参考材质名和旧的 `$cdmaterials` 命名空间。
4. 候选只允许源图集的材质名，并链接源 polygon manifest、世界 SMD 抽取、已接受的 view 空间放置和权重连续性报告。
   逐 influence 的 bind 重定向如果被边长拉伸检查否决，只能当失败证据。

### 5.2 位置 / 大小错排查步骤

1. 删 key 前快照 `Basis.data[].co`，clear 后写回 `mesh.vertices[].co`，再更新网格。
2. 更稳的做法：从已验收的世界 SMD 按 manifest 精确抽取「材质 + 三个角点」的三角块，避免临时 Blend 的 Basis 状态
   成为隐式输入。
3. 对比 `selected_world_position` 和「旧的未烘焙位置经过锁定相似变换后」的最大 / RMS 误差，同时要求 UV、权重 ID、
   权重值和材质零差异。
4. 「公式正确」不是最终检查。逐权重做 `B_view * inverse(B_world)` 之后，必须比较所有三角边；辅助骨 / VRD 折叠
   让相邻点走了不同的空间分支时，改用统一的相似变换保形，再做有证据的同角色参考权重转移和拓扑平滑。

## 6. 单位与导出

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| 根骨正常，子骨平移小了约 52 倍 | `armature.scale` 与 `armature.data` 的 edit bone / local 平移 | 只设了 `armature.scale`，没缩放 armature data。修：对象矩阵保持单位阵，统一缩放 armature data 和每个唯一的网格 data block，重新导出所有 SMD / VTA / reference | 只改对象缩放 |
| VTA 和 SMD 尺寸不同 | VTA 与 SMD 第 0 帧的 bounds | VTA 没经过同一次单位转换，或导出中途卡住。修：结构化解析 VTA，只缩放 position | 连 normals、索引和帧信息一起改 |

## 7. 材质、胆汁与发光

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| 胆汁在皮肤 / 头发上可见，在大面积衣物上看不到 | 衣物材质里有没有 `$emissiveblend*` | EmissiveBlend 额外的加法 pass 不采样共享材质的 `$detail` / IT，干净的颜色层把污渍盖淡或盖掉；flow / emissive 参数放错还会让整件衣物按固定角落采样。修：删掉衣物的 `$emissiveblend*`，把作者 emission 强度和低亮度背景合成 SelfIllum 遮罩，在标准 `VertexLitGeneric` pass 里同时用胆汁 patch 和 SelfIllum；重建 VMT / VTF 与 VPK 后在游戏里复测（[材质](06_materials_vtf_boomer_glow.md) §8.1，Karin PT 已 `runtime-confirmed`） | 把 EmissiveBlend 的 strength 调低当修复；以为别的角色套同一公式就不用再验证 |
| 所有 VMT 都 include 了胆汁，游戏里还是没污渍 | include 是否精确为 `materials/models/survivors/survivors_it_shared.vmt`；根是否 `patch`、参数是否放在 `insert` 里；有没有本地 `$detail` 覆盖了共享胆汁；游戏是否实际加载了这个 VMT；有没有别的 shader pass 或 skin family 盖住显示；VPK 里的 VMT 是否等于刚生成的散装树 | 上面任何一项 | 怀疑 `$nodecal 1`（胆汁走 `$detail` 和 `IT` proxy，不是普通 decal） |
| VTF 有连续 alpha、VMT 写了 `$translucent`，游戏里仍不透明 | 解码最终 VTF 统计 `0 < alpha < 255` 的像素；SMD UV 是否采样到半透明区；`$alphatest` / `$translucent` / `$additive` 是否互斥（步骤见 §7.1） | 透明表面上还组合着 `$bumpmap` 和完整的 Phong 参数（Riptide v1.2）。修：从最小共享胆汁透明参数组开始隔离（[材质](06_materials_vtf_boomer_glow.md) §6） | 只检查参数和 alpha 就宣布通过；按材质名里的 `Cutout` 判断 alpha 模式 |
| 开了「微光」后表面变暗、失去正常照明 | SelfIllum 遮罩的数值和 tint | 遮罩用了 128/255 这类高值再乘很低的 tint。遮罩是正常光照与自发光之间的插值权重，高遮罩会压掉正常光照。修：普通区域遮罩约 8/255，作者亮区映射到约 16/255 | 用「高遮罩 + 低 tint」模拟低亮度 |
| 法线 mip 出现彩边 | 源法线图集里的纯黑未定义区 | 黑色区域在缩放 / 生成 mip 时被插值进来。修：缩放前把纯 `(0,0,0)` 改成中性 `(128,128,255)`，缩放后重新归一化，再验证绿通道方向 | 带着黑色空白区直接缩图 |
| VTF 校验器报常量遮罩上下翻转 | 这张遮罩是否已证明是常量 | 常量图和它的垂直翻转逐像素相同，方向检测没有可辨识的信号。修：对已证明是常量的遮罩豁免方向比较 | 对非常量的底图、法线、发光图也关掉方向检查 |
| （NekoToon）本该半透明的地方是一整块不透明的深色或灰褐色 | 这个材质开没开 `$outline`；atlas 里这块的 alpha 和 Unity 渲染对比 | 描边外壳不看 alpha；或优化器 atlas 没烘 lilToon AlphaMask 的 Value/Scale。修：去掉描边；按 lilToon 公式重烘（[L4N NekoToon](21-l4n-nekotoon-liltoon.md) §5） | 只调 alphatest 阈值或 `$alpha` |
| （NekoToon）胆汁在暗处接近纯黑，干净的地方相比之下过亮 | `$basetexture2lighting` | 1 = Multiply 层在已受光的底色上再被照一次。修：0 | 用 `$DarknessLimit 0` 提亮（模型会在暗处消失） |
| （NekoToon）胆汁斑块有的大有的小，远看有菱形格 | 胆汁是不是固定 UV 缩放；胆汁贴图 UV 岛外的背景有没有填 | 优化器 atlas 纹素密度不均；小 UV 岛的缝隙在低级 mip 渗进灰色。修：每页三平面烘焙，最近像素填背景 | 逐材质手调缩放 |
| （NekoToon）活的 Witch 荧光黄绿，展示假人正常 | `$allowdiffusemodulation` | NekoToon 默认 1，原版 Witch VMT 是 0。修：照原版写 0 | 改底色或 `$hsv` |

### 7.1 透明不生效排查步骤

不要再只查参数，按层隔离：

1. 解码最终 VTF，统计 `0 < alpha < 255` 的像素，不看源 PNG。
2. 用 SMD UV 证明帽檐、袖子或衣摆确实采样到这些半透明区。
3. 验证 `$alphatest` / `$translucent` / `$additive` 互斥。
4. 只替换这一张 VMT，做矩阵：原组合、`$phong 0` 但保留 bump、最小共享胆汁透明参数组，必要时加一个独立材质作对照；
   每次只改一个变量。
5. 最小共享胆汁参数组保留 basetexture / halflambert / nocull / nodecal / translucent / phong 0，先去掉 bump、其余
   Phong 参数、SelfIllum 和本地 detail。
6. 散装树、VPK 内条目和游戏实际加载的文件逐字节一致之后，再实机复测。

静态 alpha 完整只证明数据；shader combo 和第三人称排序要看游戏画面。

## 8. 物理与附件

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| 布娃娃碰撞壳离模型很远或严重错位 | 构建脚本是否预先变换了 physics 顶点 | physics 顶点被手工变换后，StudioMDL 又按骨名做了一次 bind 转换。修：去掉预变换，用原始碰撞壳和目标骨命名关系重编，验证同轮 MDL / PHY checksum 和 HLMV 叠加显示（[附件与物理](05-physics-and-procedural-bones.md) §10） | 再手工补一次反向变换 |
| PHY checksum 与 MDL 不匹配 | 输出目录里的文件是否来自同一轮编译 | 混用了不同编译轮次的文件。修：清空隔离输出，同轮重编 | 只替换其中一个配套文件 |
| 静止正常，动画时碰撞壳错位 | 动画序列下的叠加显示和父链 | 只检查了 bind 姿势，或骨父级不一致 | 只看 bind 姿势就放行 |
| 同一角色的某个 Bride / DLC / 特殊变体悬空，另一个变体正常 | 跨变体的动画 / 比例 root 合同（步骤见 §8.1） | 共享可见 bind 的几个目标没有用同一个完整的 canonical（位置 + 旋转）。修：统一正确的 canonical / 比例投影后重建两个目标，各自的原生 QC / collision / PHY 照样保留（[Karin Y → Witch 案例](19-karin-y-witch-case-study.md)） | 调鞋、Foot / Toe、`$illumposition`、bbox 或 PHY；移动网格或 PHY 顶点；单独再加第二个地面偏移（地面高度只归比例 target 的 Pelvis 管） |
| 头发、耳朵、尾巴抖动、爆炸 | VRM 到 Source 的单位 / 重力假设；链父级；首个动态代表骨和枢轴；刚度 / 阻尼上限；根部角度限制；有没有循环或断链 | 参数尺度、重力方向、父链或枢轴错。修：先锁锚点和 path-0 枢轴，再按附件类别用稳定的参数档限幅（[附件与物理](05-physics-and-procedural-bones.md) §3、§4） | 逐骨原样复制 VRM 数值 |
| 长发根部出现细条，整束头发被拉得很远 | 静态锚点和 `path_position=0` 的首动态段；代表骨是不是锚点的直接子骨（步骤见 §8.2） | 不是阻尼太低：多段 spring 折叠后误选了链中段 / 末端的骨当首动态代表，根部接缝绕远端枢轴转，力臂很长（Cloth04 v1.2，见 [Cloth04 Zoey 案例](15-karin-cloth04-zoey-case-study.md)）。修：代表骨改为首动态段、锚点的直接子骨，全量重建骨架和 world / light | 只调阻尼或角度（`$jigglebone length` 搬不动 bind 枢轴；角度降得再小，大半径照样拉丝）；只手改 QCI |

### 8.1 变体悬空排查步骤

1. 分别列出每个目标 canonical reference 完整的位置 + 旋转坐标系和哈希。
2. 比较投影后的 Pelvis、核心 / 完整投影 reference、root delta 与 world 部件是否应当相等。
3. 在同一 sequence、同样的相机 / 控件状态下验证 Ground 接触，排除 HLMV 取景造成的假象。
4. 共享可见 bind 的目标不相等时，统一正确的 canonical / 比例投影，再重建两个目标。

### 8.2 发根拉丝排查步骤

1. 从 VRM group 找到静态锚点和 `path_position=0` 的首动态段。
2. 要求动态目标的代表骨是锚点的直接子骨；比较编译后父骨到子骨的那一段与源 path-0 段。
3. 统计锚骨 / 动态骨共同加权的接缝顶点到枢轴的距离。
4. 用声明的角度做多轴正负 CPU 蒙皮，报告边长的最大值 / P99、绝对变化和根区位移。
5. 做只换枢轴的对照：换成近端枢轴，权重和角度都不动。畸变骤降即可确认主因。
6. 修源头的映射，重新生成 target、Blend 和全部 world / light 的 SMD / QC / MDL。
7. 枢轴正确后，再调 length、mass、stiffness、damping 和 angle，并验证 world / light 编译后的 procedural 数据
   全字段一致。

方法细节见 [附件与物理](05-physics-and-procedural-bones.md) §4–§6。

## 9. HLMV 与来源

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| HLMV 里正常，交付的 VPK 却像参考 / 原版模型 | VPK 里的 MDL 与本项目编译输出、参考包的哈希 | HLMV 通过虚拟文件系统加载了同路径的原版，或 VPK 是从错误的散装树打的。修：编译唯一预览别名（QC 除 `$modelname` 外与正式构建一致，比较输入哈希），从隔离的游戏根打开；用候选清单而不是目录扫描指定交付的 VPK（[QC、编译与 HLMV](07-qc-compile-and-hlmv.md) §7、§8） | 凭窗口标题或「看起来像」认定；只存一张正面图（看不到手背、掌心和腕饰） |
| HLMV 用绝对路径打不开，或模型浏览器显示错的模型 | `-game` 和预览 MDL 是否都用绝对路径；资源是否在隔离的 gameinfo 根下 | HLMV 的相对模型参数可能按启动目录而不是 `-game` 根解析，结果空白或打开错的模型。修：两处都用绝对路径；保留窗口标题、唯一别名、所选 sequence / frame 和 Ground / Bones / Origin 控件状态；多窗口自动化时锁定目标窗口并回读 frame | 只看截图文件名；拿不到可信视图时写通过，或只凭工具报错判模型失败（按 [07](07-qc-compile-and-hlmv.md) §9 记不可用，改用离线替代检查，最终由游戏实测决定） |

## 10. 构建与同步盘

| 症状 | 先查什么 | 常见原因与修法 | 别做什么 |
| --- | --- | --- | --- |
| VTEX 正常退出后，写回 / 删除 VTF 报 `PermissionError` | 是否只发生在同步目录里 | 同步客户端短暂占用了文件句柄。修：读取、删除、原子替换都用有次数和总时限的重试（Karin 用过约 30 秒上限），超时就保留中间文件并报错（[材质](06_materials_vtf_boomer_glow.md) §10） | 无限等待；强杀同步进程；大范围删除 |
| 静态验证通过，VPK 里仍有旧文件 | 实际文件集合是否等于预期闭包；VPK 内容与散装树逐字节比较 | 输出目录没清；验证器只查 SMD 引用的集合、没拒绝多余的 VMT / VTF；从旧散装树打包。修：输出到新目录。Karin source-derived arms 若仍带 14 件 `materials/ko_komado_pt/**`，说明参考 arms 材质还没移除 | 把「文件更多」理解成「更完整」 |
| 输出树里出现 `*_冲突文件_*` 或同步客户端的副本 | 输出树里有没有清单之外的文件 | 同步盘在并发写入或重命名时留下冲突副本。它即使没被 VMT 引用，也会破坏严格的内容闭包，还可能被误打进包。修：停止在这棵树上发布，保全并哈希冲突文件，用新的构建 / 候选目录重建；验证器拒绝任何不在预期清单里的文件 | 自动删掉不认识的冲突文件，然后宣称原树干净 |

## 11. 修复后的最小重建范围

| 修复内容 | 要重建 | 一般不应变化 |
| --- | --- | --- |
| VMT / VTF | 材质输出、散装树、VPK | MDL / VVD / VTX / PHY、HUD |
| shape key / 网格 | SMD / VTA、MDL / VVD / VTX、可能还有 PHY、VPK | HUD |
| 骨架 / 比例 | SMD / reference / QC、整套 MDL、HLMV、VPK | HUD、材质源图 |
| 附件 / procedural 枢轴 | 骨映射、target / 派生 Blend、world / light 的 SMD / QC / MDL、相关接口 / physics、VPK | HUD、基础材质；arms 只在共享骨受影响时重建 |
| physics | physics SMD / QC、同轮 MDL / PHY、VPK | HUD、基础 VTF |
| HUD | HUD VTF、散装树、VPK | world / arms 二进制 |

候选差异里出现表外的变化，就停止交付。

## 12. 排障记录格式

每次异常至少记下：

```text
症状：
候选哈希：
环境与复现步骤：
直接证据：
最初的假设：
已排除：
确认的根因：
改了哪份源头数据：
重建范围：
静态结果：
HLMV 结果：
实机复测状态：
正面回归报告：
已知坏候选 / 预期失败的检查项 ID：
```

失败的候选和报告保留，标成 `rejected`，免得后来的人再用。
