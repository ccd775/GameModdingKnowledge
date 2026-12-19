# 排障手册

先按症状选假设，再用最小的差分去证伪。不要从一张截图直接跳到大范围重绑或全身比例重做。

表里「先查什么」按顺序查。方法细节在 [骨架、权重与变形](03_Rigging_Weights_Deformation.md) 和
[材质、贴图与私有资源 ID](04_Materials_Textures_Namespace.md)。版本号指 New_SR24（[案例](case-studies/New_SR24.md)），
另有说明的除外；表里的数值都是 `case-derived`。

## 1. 骨架、形体与槽位

| 症状 | 先查什么 | 常见原因 | 别做什么 |
| --- | --- | --- | --- |
| 全身或局部明显拉伸 | ① 源、制作、编译后 RawMesh 的逐顶点坐标和矩阵链；② object matrix 是否 identity，AQ 是否确实没应用它；③ `Z_ObjectID` 参考 Unit 的 TransformInfo / BoneInfo 来源；④ 每个 Unit 解析 `0_N -> BoneInfo`，不只看组名；⑤ 父子链上 origin 改动是否连续；⑥ 用差分姿态和边长比找第一条异常边 | world / armature 空间的点写成了 mesh-local，运行时二次套 transform；把 Stingray edit-bone roll 当成人体骨段方向；按 HD2 原生骨长逐段拟合，比例被破坏；AQ 替换实际继承了参考 Unit 的 bind，制作时却按目标 bind 算；rest origin 逐骨替换不连续，多骨混合边界剪切；局部 `0_N` 映射错位 | 靠视觉缩放某个肢体去「对齐」；拿中立姿态成功证明动态正确；把全身权重自动重新归一后直接发布 |
| 肩、胯、腿、尾巴、头盔在同一套装备里同时比例 / 间距异常，或头盔巨大悬空 | ① 每个最终目标 Unit 的 `MeshInfo transform`、`TransformInfo`、`BoneInfo/RealIndices` 和 inverse bind 来源；② 编译器是否把同一个 RawMesh 分别注入多个目标原生 Unit，却默认它们的 bind 相容；③ 按逻辑角色统计完整的 Toc / GPU / Stream 数据哈希，本应相同却不同就继续做字段差分；④ 选一个已证明的完整载体做单角色探针：编译一次、锁定 bind 签名、只改 FileID 克隆完整 Unit；⑤ Helmet 单独查头部载体和锚点 | Unit 接口 / 来源链故障：同一几何编进了 bind 不同的目标原生 Unit。同一模型在一个目标上相对正常、在另两个目标上整体爆开，是目标原生 bind 不同的强信号（[Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md) v1，RS6 / RS67 / RS100） | 逐个部位刷权重或缩放；先做局部缩放 / 平移（只会让一个目标或中立画面对齐，同时把错误的 mesh-local / 容器关系固化下来）；拿刚性的 `head` 权重证明容器尺度正确 |
| 头发、腹部或单侧肢体完全消失 | 先查分件和面的覆盖，不先查骨权重：① 从权威源生成对象、连通片、源面和保存的 shape key 清单；② 每个源面是被显式删除，还是恰好归一个可见分件；③ 每个分件对应的目标 Unit、全部正 LOD、局部骨调色板、section 下标 / 数量和材质；④ 左右分件 / 目标清单是否完整 | 零归属或多归属的面；制作里有、编译后没有 → 编译的分件 / LOD / section 出错；编译后有、游戏里不显示 → 目标归属、剔除 / LOD 或材质；因为一个体型或 LOD 和另一个字节相同，就少写了目标 FileID | 用新增的重复几何掩盖缺失；按共享材质、空间接近或名字相似删衣物（删除要用精确的删除集合） |
| 头部 / 身体接口过低，头盔悬空 | ① 最终编译的 Torso 顶部与已验证参考的身体接口高度；② 桥接面属于 Helmet 还是 Torso（要归 Torso 这类常驻槽）；③ Helmet 与 Torso 的 Unit 是否用了不同的 rest 合同；④ 用原版头盔和其他自定义头部验证；⑤ 同时有其他分件比例问题时，查 Helmet 目标原生 Unit 与写入的 RawMesh 的完整 bind / 容器来源链 | 整个身体的锚点 / rest 有问题，而不是可见的颈部顶点；桥接面放在可替换的 Helmet 槽里，换头盔就消失 | 直接拉长脖子（V8 已证伪）；只用自家头部测（会掩盖接口错误）；先缩小或下移头盔 |
| 原版盔甲像一层透明塑料叠在模型外面 | 枚举全部要隐藏的目标和每个正渲染 LOD，另外识别剔除用的 LOD | 隐藏方法错：原生三角形仍在绘制，只是换成了 glass / alpha 材质；glass shader 仍会输出基础不透明度、高光、折射或排序效果 | 继续降低透明度；把「贴图 alpha=0」或「材质名 Transparent」当作看不见的证明 |
| 穿盔甲时有头，但头盔槽是空的 | 从 customization / 清单建立实际读取各槽位的映射 | 目标归属错：完整的头部被编进 armor / body 分件，Helmet Unit 却被隐藏了 | 整套同时装备来验证（会掩盖跨槽重复或缺失） |
| 大腿根嵌进骨盆，短裤消失 | 分别审计皮肤、短裤、腰带和腿带的连通片；对比源模型的姿态轮廓 | 最近三角形迁移把短裤 / 腿带当成了皮肤；thigh / hips 权重边界按空间距离切，没按连通片语义；骨 origin / rest 与源骨盆比例不一致 | 全模型直接复制参考权重（参考语义只作引导）；相邻但独立的刚性组件不加保护 |
| 腿和胯真正断开 | 分件归属图是不是从 Torso 直接跨到了 Leg | 设计为 `torso -> hip -> leg` 时，没有分别冻结 torso / hip 和 hip / leg 两条缝，Torso 与 Leg 直接共享的点数不为 0 | 用一条应急的 root 权重旁路掩盖缺失的 hip 桥接 |
| 平底鞋像踮着脚站 | ① 编译后腿部 Unit 的鞋底俯仰（前后接触点高差）；② 最低点和**同一件原生装备**腿部 Unit 的靴底高度差；③ 鞋里有没有内增高楔 | 脚部重定向把踝 → 趾轴转到原生轴上，鞋底跟着抬跟；竖直抬升的参考高度不对（WatchCat：抬跟 4.1°、低 2.9 cm） | 把 `Foot_HighHeel` 设成 0：带内楔的鞋会让脚从鞋尖穿出（[骨架、权重与变形](03_Rigging_Weights_Deformation.md) §7.5） |
| 鞋尖静态卷曲 | ① 源 / 候选的侧面轮廓和鞋底平面；② Toe / Foot 的几何覆盖与权重合并是否同时存在 | 「几何 rest 覆盖 + 已合并的权重」双重校正（V4c）；删掉几何覆盖即恢复源轮廓 | 既把 Toe 权重并进 Foot，又额外旋转 Toe 几何 |
| 走路、踏步时双脚交叉，或腿脚大面积折叠 | ① 完整腿链的有符号轴、骨段闭合、左右骨调色板、远端镜像、Foot / Ball 的线性变换与枢轴连续；② 左右腿的所有 LOD；③ 交替踏步时的正面和两侧近景，看脚到中线的距离和鞋面包覆 | 腿链只做了全局仿射，`thigh -> knee -> foot -> ball` 没做源 rest 到目标 bind 的转换 | 先怀疑脚模型本身 |
| 脚趾静态穿出鞋面 | 冻结保存中的 `对象 -> shape key -> 值`；用只动 shape key 的 current mix 烘焙，证明拓扑 / UV / 权重 / 面归属不变 | 保存时的高跟 / 鞋型 shape key 没在 retarget 前烘焙（Karin Nyako v4 漏了 `Foot_HighHeel=1.0`：1,886 个顶点，源最大位移 `0.0305432 m`，实机露脚趾被拒） | 把这个位移当通用阈值 |
| 手指拉成长条或反折 | 序列化的手指枢轴是否落在父子过渡环上（[骨架、权重与变形](03_Rigging_Weights_Deformation.md) §6.2） | 枢轴离过渡区约 114 mm（V7）；逐骨复制另一个角色的手指 rest origin，枢轴距离和父子关系不连续 | 把手指权重全并到 hand |
| 手指不扭曲，但完全不动 | 手指骨是否还有正权重点，握拳时是否产生位移（[骨架、权重与变形](03_Rigging_Weights_Deformation.md) §6.4） | 所有手指权重被并到了 hand（V4e，被用户否决） | 把「不扭曲」当成修好了 |
| 握拳时袖口 / 饰带飞出去 | 远离手指的组件上是否有微量手指权重 | 远端的微量手指权重在大角度旋转下被放大 | 用一个距离阈值一刀切 |

### 1.1 手指的正确方向

完整方法见 [骨架、权重与变形](03_Rigging_Weights_Deformation.md) §3.5、§6。要点：

- 保留完整的左右手指骨调色板和逐指关节。
- 在分件 / 导出之前，按每个 influence 把源 rest 顶点烘焙到 Ref / 游戏 bind，显式证明源骨纵轴到目标链轴的对应。
- Hand 继承 LowerArm 的线性变换并在腕部重新锚定，手指再用自己已证明的语义 frame，避免掌腕断开。
- 过渡区权重限制在合理的枢轴距离内，最多 4 个 influence。远离手指的附件清掉手指权重，转给语义父骨
  （通常是 hand / elbow，要按组件证明）。
- 验证 30/30 语义骨都在动、单手 / 双手握拳、抬臂加握拳、过渡环的边长比。

### 1.2 隐藏原版盔甲的做法

1. 枚举全部隐藏目标和每个正渲染 LOD，另外识别剔除用的 LOD。
2. 保留 Unit 元数据、TransformInfo / BoneInfo、LOD / MeshInfo、indices、sections、原材质和剔除用的形体。
3. 只把正渲染 LOD 的 position stream 收缩成确定性的微型占位，或者用当前工具 / 游戏已证明可行的零绘制合同。
4. 编译后回读包围盒、位置是否有限、权重、骨调色板和 sections；任何正绘制都不能依赖隐藏用的 glass 材质。
5. 游戏里在强光下从正面、背面和两侧确认没有面罩、绑带、板甲或透明轮廓。

### 1.3 头部归到头盔槽

1. 从 customization / 清单建立实际读取各槽位的映射。
2. 头部、脸、头发、耳朵和头部饰件只归可见的 Helmet 分件，并使用该目标能解析的头部骨调色板。
3. 从 Torso 移除同一批源面；每个源面 / 对象恰好出现一次。
4. Helmet 目标从隐藏集合挪到可见集合，两个集合互斥。
5. 盔甲和头盔分别装备来验证。

## 2. 肩部

| 症状 | 先查什么 | 常见原因 | 别做什么 |
| --- | --- | --- | --- |
| 肩又宽又平、像陆战队员（「双开门冰箱」），手臂放下后肩顶平台还悬着 | 上臂根离中线多远；VRM `Shoulder` 给了哪根骨；肩关节附近 chest / shoulder 权重占比 | 上臂根被吸附到原生肩关节（\|x\| 约 0.21 m），`Shoulder` 给了同侧 shoulder，肩顶留下 chest 长渐变（Nyako RE2310 v5） | 缩骨架、把袖子做细、局部削肩；正确做法是在角色自己的骨架上摆锁骨和上臂，`Shoulder` → `chest`（[骨架与权重](03_Rigging_Weights_Deformation.md) §5.8） |
| 肩膀圆、宽，像健壮体型 | 参考身份、源 current mix、局部形变清单 | 用错了参考；人工抬肩峰 / 外扩肩帽；腋下的面被分进了 Arm | 局部抬肩峰、外扩肩帽或缩放近端上臂去「做出肩峰」 |
| 肩根有一道直切的断面 | Torso / Arm 的面归属和权威缝的拓扑 | 漏面、重复面、声明的边界对不上、顶点不共点，或两侧完整权重行不同 | 不看拓扑声明，一律强制单闭环 |
| 上背的绳子从肩顶跨到大臂 | 游戏空间的分件和腋下位置 | 在源空间套用了游戏空间的包络，把腋下的切线推向了肘部 | 先改绳子的权重（先修面归属） |
| 右臂向前折、左臂向后折 | 有符号的源 / 目标链轴 | 源 local `+Y` 被映到了目标 local `+Y`，而目标链沿 `+X`（RE2310 RefBind v2） | 用 `R_target * transpose(R_source)` 代替有符号的语义轴证明；只用径向 RMS 验收方向（转错 90° 半径不变） |
| 左右宽袖反向扭转 | 肘部 roll 与父子轴 | 直接套用了不镜像的目标 raw roll | 给左右额外加相反的 basis 符号（镜像应由源骨架和完整三维闸门证明） |
| 腕口剪切、掌心方向错 | LowerArm / Hand 的连续性 | Hand 用了独立的固定 frame，没继承 LowerArm 的线性变换 | 为对齐掌骨单独重建 Hand frame |
| 端点闭合接近 0，肩还是断 | 源 / 目标的肩部语义骨数、缝、完整 Unit 的来源链 | 闭合只覆盖被测的那段校正；Shoulder / UpperArm 仍可能分到两根骨或用了不同的 bind；混用了目标原生 Unit 的 bind（Umbrella v1） | 把端点闭合、中立共点或包围盒正常中的任何一项写成「肩部已通过」 |
| 肩线不对，上臂中段出现折带 | 自然缝权重、几何校正用的骨、缝编辑加的过渡圈 | 几何按 shoulder 烘焙后又改绑到 clavicle；固定两圈的过渡把断缝挪到了上臂中段（[SSF](case-studies/Karin_SSF_FS37_SC15.md) v3） | 把肩缝整圈锁成 clavicle / chest / root，再用固定两圈插值去「平滑」；不先证明自然权重和最终 Unit 来源链 |
| 差分姿态里缝间隙为 0，游戏里仍断 | 姿态的运动骨和排除骨集合 | 把正确的 shoulder 和待证伪的 clavicle 一起转了，没有制造相对运动 | 用这种间隙为 0 宣布通过 |

排查顺序按 [骨架、权重与变形](03_Rigging_Weights_Deformation.md) §7.1 的九层逐层走：参考身份 → 源轮廓 → 语义骨数 →
自然权重 → 分件 → 肩 frame → 语义轴 → 肘腕连续 → 序列化与姿态。前一层没闭合不要进下一层。

非 IAS 构建的肩部主方法见 [Nyako PB 肩型](case-studies/Karin_Nyako_PB_Shoulder.md)；分件和语义轴见
[RE2310](case-studies/Karin_Nyako_RE2310.md)（它的肩宽做法已被取代）；开放的跨体型缝见 [DR03](case-studies/Karin_DR03_CM10_EX00.md)；
多对一肩骨和完整 Unit 反例见 [Umbrella](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)；自然权重与错误人工过渡圈的
实机对照见 [SSF](case-studies/Karin_SSF_FS37_SC15.md)。

## 3. 腹部黑带、锯齿空隙或巨大断层

先分清是材质还是几何：

| 症状 | 先查什么 | 常见原因 | 别做什么 |
| --- | --- | --- | --- |
| 黑色区域的轮廓随姿态扩张，能看到背景 | 断层上下边界的连通片和赢家骨；Torso / Hip 对应的边界点、语义权重；差分姿态下的缝 | 几何 / 权重断层（见下方几何原因） | 随手补一圈新面 |
| 黑色实体环仍遮挡身体，贴着表面，纹理连续性异常 | 断开的内衬 / 附件连通片、UV 落点和材质 | 深色内衬分层后露出来（V18 精确回滚权重后仍有黑带，就是这个原因）；或材质 / UV 问题 | 当成缺贴图或 AO |
| 前后都有环状断层 | torso / hip 壳体的骨语义 | 腹部环一部分由 chest / spine2 驱动，另一部分由 spine1 / hips 驱动（V17） | 只用标准姿势验收 |
| 没有开口，但腹部被拉长 | 几何来源、rest 来源、spine / chest 的权重过渡 | 这三项之一出错 | 缩放腹部去「对齐原版体型」 |

常见的几何原因：

- 桥接几何的归属错了，或被放进了可替换的 Helmet 槽。
- 腹部环一部分由 chest / spine2、另一部分由 spine1 / hips 驱动。
- 最近表面权重迁移穿过腰带 / 内衬 / 皮肤之间的空间邻近，忽略了拓扑上它们是不同组件。
- 脚本只修了制作对象，最终编译的 Unit 用的是另一个 LOD / 副本。

排查：

1. 列出断层上下边界的连通片和赢家骨。
2. 构造 chest–spine2、spine1–hips 相对运动最大的姿势。
3. 在制作文件和编译后的 Unit 里分别定位同一批语义顶点。
4. 查所有 LOD 和 Slim / Stocky 副本。
5. 比较最终的 draw / index，确认不是 section 漏了面。
6. 只回滚 / 重新分配目标权重行，冻结已确认的比例和材质。

V17–V19 的经过和最终做法（`spine1=1.0` 共享桥接）见 [骨架、权重与变形](03_Rigging_Weights_Deformation.md) §7.2。

## 4. 材质与贴图

| 症状 | 先查什么 | 常见原因 | 别做什么 |
| --- | --- | --- | --- |
| 全身青白过曝 | child 材质的自发光强度 / 颜色与 atlas alpha 的组合；关掉或降低自发光后，做精确的 float / 数据差分和解码亮度对比 | 参考 child 材质的自发光强度很高（O44 Advanced 是 `20/30`）；atlas alpha 非零，参与了自发光遮罩；BaseColor 的 BC7 没声明 sRGB，gamma 被抬高 | 当成 BaseColor 太亮；只看贴图 RGB |
| 整体普遍偏亮 | 自发光归零后，比较 sRGB 解码亮度 | BaseColor 编码没声明 sRGB，gamma 被抬高（错误路径把平均亮度从 `102.8` 抬到约 `139.7`） | 认定还是自发光的问题 |
| 头发局部异常偏暗 | normal 是否真的被源材质绑定；对应 UV 格子里是不是黑的 / 无效法线 | 用了源材质并没有绑定的邻近 normal 贴图（SSF v1） | 当成 atlas 底色坏了 |
| 刘海发黑 | Head 每级 LOD 每个 draw 的 material ID 和 start / count；私有 TextureMap 的闭包与冲突扫描；BaseColor / alpha 解码 | 第二个 draw 仍引用参考的 gore / 错误 child 材质；material ID 对了，但 draw 的 start / count 还是旧值；私有 TextureMap ID 没闭合，或与别的 Mod 冲突；BaseColor / alpha 编码污染 | 当成 UV 坏了；沿用旧的硬编码数值（如 `54879`） |
| 刘海消失 | 统计源 alpha 的 min / max 和低于阈值的像素比例 | 材质名显示 Transparent，被误套了 AlphaClip，实际 alpha 接近 1；alpha 通道 / 阈值用错；Head LOD 只重写了部分 draw | 先调 cutoff |
| Head 纯黑或纯白（大块黑白） | 解码 BC7，看遮罩外的 RGB；编码时是否用了 `-sepalpha` | 稀疏 alpha 与 BC7 联合压缩污染了遮罩外的 RGB；material ID 本身完全正确 | 当成命名空间冲突 |
| 动漫脸看着脏 | 先确认 NAR 里的 AO 是否本来就是中性的；再把 diffuse 梯度、动态光、AO、自发光拆开做 A/B | 主导项可能是 diffuse 梯度、动态光或自发光，不一定是 AO | 认定 AO 一定过重 |
| 脸比身体亮，或脸部过亮 / 过暗 | 先判断 AO、NAR、diffuse 梯度、动态光和自发光哪一项主导；在强阴影和中等光照两个场景做 ROI 统计 | 脸部自发光仍不为 0（离线补光有效，不代表游戏的 parent shader 下也该保留） | 当成 diffuse 清理过头；用自发光长期抵消阴影 |
| 两个 Mod 互相串贴图 | child Material / TextureMap 的完整 ID 和 high32 冲突 | 复用了参考 Mod 的本地 child Material 或 TextureMap ID，加载顺序决定同一 ID 解析到哪份数据 | 当成 Unit ID 冲突 |
| 一启动就崩溃 | 各级 LOD 的材质槽、section 数、draw range | 替换 LOD 的材质槽 / section 数超过了目标原生合同 | 当成骨架坏了 |
| AQ 导入后材质名变了 | 解析数值 ID | AQ 导入旧 patch 时恢复不出原生的材质槽 ID | 当成原 ID 变了；相信显示名 |
| 降了贴图尺寸，包还是异常大，或透明件又出现 | ① 按语义累加所有独立 TextureMap 的 base 级面积；② primary / secondary 是否带着内容相同、ID 不同的重复图；③ 已经没有 draw 引用的旧 AlphaClip、材质探针和贴图闭包是否仍被打包；④ 逻辑不透明的 BaseColor 解码后看 alpha | 普通 BC7 即使输入 alpha=255 也可能回读成 251 | 只列每张的最大尺寸；重新启用 AlphaClip（应改用提高 alpha 权重的编码探针）；拿 GPU / ZIP 体积下降证明材质和引用闭包正确 |

处理要点：

- **刘海**：源 alpha 最低仍约 `0.996`、没有像素低于 `0.5` 时按 opaque 处理；只重写 Head 各级 LOD 的目标 draw 的
  material ID；证明 GPU、indices、UV、权重不变；锁定当前实际的 draw start / count，不沿用旧数值。见
  [材质、贴图与私有资源 ID](04_Materials_Textures_Namespace.md) §2.2、§7。
- **Head 纯黑 / 纯白**：用 `texconv -sepalpha` 重新编码；TextureMap ID 和 Material 数据不变，只替换目标 GPU 区间；
  解码候选 DDS，比较 alpha 内外的 ROI、亮度和边界颜色；做 TextureMap load-save 和整档往返。见同文 §5。
- **串贴图**：建立稳定的命名空间，给所有本地 child Material / TextureMap 生成确定性的私有 64 位 ID，改写材质内部的
  贴图引用和模型的 material ID，原版 parent 可以保留外部引用；扫描当前游戏和工作区的完整 ID 与 high32 / ShortID
  碰撞；验证每个私有材质都按预期被模型引用、所有贴图闭合。见同文 §9。
- **包仍很大 / 透明件复发**：见同文 §6、§12。

## 5. Armor LUT / splat

| 症状 | 先查什么 | 常见原因 | 别做什么 |
| --- | --- | --- | --- |
| 迁移到 Armor LUT 后，仍没有血液 / 虫液 / 污渍 | 按层查：① child 是否真的迁移到了完整的 Armor LUT / hybrid 接口，而不只是换了 parent ID；② shader 读的 UV 分量是否有非恒定、非退化的坐标（「有 UV1」不算证据）；③ `IdMasksArray` 是否实际给出非零行权重，静态 `MaterialLut` 是否与之匹配；④ 当前装备的 `Piece.MaterialLut` 是否在生成时覆盖了静态 LUT；⑤ 覆盖映射是否漏了内衬、外甲、肩、附件、Slim / Stocky 或左右侧的 Piece；⑥ 游戏目录里实际部署的哈希是否就是想测的候选 | 以上任一层没闭合；同一个归档根目录下叠了多个候选 | 继续盲调 LUT 颜色 |
| lilToon+血迹：血迹正常，虫液是黑色 | 先上测试包的调试叠加层（[材质与命名空间](04_Materials_Textures_Namespace.md) §14.3）：黑块旁边的原始权重是红（血色芯）、蓝（污渍）还是绿（虫液）；色块面板的颜色状态是默认、动态写入还是兜底 | 血的色芯 `blood_color^2.2` 本来接近黑；污渍在原生里只压暗；虫液权重可能没进材质；颜色可能被写成 0 | 不看数据就改虫液颜色或系数；以为有单独的酸液通道（原生没有） |
| 颜色 / 粗糙度会变，但 splat 边界不变 | 按上一行的分层顺序继续查 | LUT 可达，但不是唯一的主导层 | 继续只调 LUT |
| 整件变灰、银、黑白，或出现棕灰摩尔纹 | DecalSheet 坐标、ID 遮罩的行权重、参考 LUT 与模型的耦合 | 这三项之一出错 | 把现象叫成「灰尘」 |
| 脸部 / Advanced 的 draw 正常，所有 Armor LUT 身体 draw 同时变成深灰反光金属 | 见 §5.1 | 作者颜色的采样器没执行：DecalSheet 读 UV2，而 UV2 是常量 `(0,1)`（V22） | 再改 LUT；把「贴图已绑定」当成「已采样」 |
| 身体 splat 已恢复，整个头部或头盔完全没有 | 见 §5.2 | Helmet 属于独立的 `kit_type=1`；头部仍是 Advanced child；头部的 UV1 / UV2 仍是常量（V23） | 继续改九个身体 LUT；顺手覆盖 `PatternLut`；把身体的 DecalSheet 贴图直接套到脸上 |
| 头部已迁移到 hybrid，UV 和 Helmet LUT 都闭合了，但头发 / 眼睛 / 耳朵呈深灰反光金属 | 见 §5.3 | Advanced 的 atlas alpha 被当成了 Armor LUT 的 Decal 覆盖（V24：alpha 有 88.4498596% 为 0） | 再改 UV 或 LUT；为了整份 DDS 哈希相等擅自改 Texture main 元数据 |
| 同 ID 覆盖 LUT 后，其他装备也被改了 | ① 从当前 armor-set 快照统计这个 LUT ID 的所有 Piece 和 armor kit，不只看目标套装；② 目标与源 DDS 的 148 字节头、尺寸、mip、format、array、总长和 GPU 数据是否全部一致；③ 注入后反提取每个目标 DDS，比较精确哈希 | 目标 ID 还被别的 kit 引用 | 用户没明确接受完整影响范围就默认同 ID 覆盖；在发布包里复用参考 Mod 的 LUT ID（参考只能提供像素内容证据）；只看 builder 的成功日志 |

方法细节见 [材质、贴图与私有资源 ID](04_Materials_Textures_Namespace.md) §13；原生 splat 的 shader 机制和 lilToon+血迹见 §13.6、§14。

### 5.1 身体全变深灰金属：作者颜色没被采样

1. 确认 DecalSheet 贴图槽确实绑定了作者的 BaseColor，但「已绑定」不等于「已采样」。
2. 从目标 parent shader 确认 DecalSheet 用的是 UV0 / UV1 / UV2 中哪一层，以及坐标范围的检查。
3. 对被选 Material 在编译后 Unit 里的顶点，统计该层的唯一值 / min / max。常量 `(0,1)` 可能被严格开区间直接拒绝。
4. 源颜色来自 UV0、目标 DecalSheet 来自 UV2 时，做按材质范围的 UV0 → UV2 单变量候选；保留专用的 UV1，不要再改 LUT。
5. 要求候选的 GPU 数据正好等于源 GPU 加上目标 UV2 的写入，再做干净颜色的实机复验。

### 5.2 身体有 splat，头部 / 头盔没有

1. 从 customization-set 重新枚举全部 kit type，确认 Helmet 是否属于独立的 `kit_type=1`、独立的归档 / set / kit。
2. 以可见的 Head / Helmet Unit 为终点反查 Material：它是否仍是 Advanced child，目标 Material 顶点的 UV1 / UV2 是否仍是常量。
3. 单独统计 Helmet 的 `Piece.MaterialLut` 全局引用和 `PatternLut`。只有影响范围已证明并被接受的 MaterialLut
   才能同 ID 覆盖，不要顺手覆盖 `PatternLut`。
4. 反提取原生 Helmet LUT，要求目标和验证过的源 DDS 接口完全一致，再保留目标的 ID / 头 / mip 合同注入内容。
5. 头部材质迁移要保留已接受的脸部 atlas 和颜色处理。
6. 身体的实机通过和头部 / 头盔的待验证分开记录。一个 Piece 成功不能提升整套装备的状态。

### 5.3 头发 / 眼睛 / 耳朵变金属：Decal alpha 覆盖

1. 先证明 RGB atlas 仍完整，冻结能区分「身体正常、头部金属」的前后截图。
2. 解码头部 Decal，统计 alpha min / max、0 和 255 的像素数、实际 UV ROI。大量 alpha=0 而 RGB 有内容，说明颜色可能被覆盖遮掉了。
3. 比较源 / 目标 parent 的 alpha 语义：Advanced 的 Color / Emission alpha 可能是补光 / 自发光遮罩，Armor LUT 的
   DecalSheet alpha 可能是作者颜色覆盖，两者不能等同。
4. 头部 draw 逻辑上应不透明时，做 RGB 保持、alpha=255 的独立 Decal；用保 alpha 的 BC7 编码，解码确认每个像素都是 255。
5. 只替换这个 TextureMap 的 GPU 数据，要求 Material、UV、LUT、Texture main、其他 GPU 区间和贴图预算都不变；
   双构建和整档往返仍要通过。
6. DDS 输入头和归档继承来的头里，`miscFlags2` 可以不同。宽高 / format / mip / array 相同、BC 数据逐字节一致时，
   不要为了整份 DDS 哈希相等去改 Texture main 元数据。

V25 只把 2048² 头部 Decal 的 alpha 固定为 255。这是一次贴图数据修复，不是骨架、UV 或 LUT 修复。

## 6. 工具与流程

| 症状 | 先查什么 | 常见原因 | 别做什么 |
| --- | --- | --- | --- |
| AQ 合并随机失败，或 `OSError 22`、往返偶发失败 | ① 是否并发跑了多个 Blender / AQ 进程；② 共享的 `TEMP/TMP` 是否被争用；③ AQ 插件是否在 `--factory-startup` 下没注册 | 并发争用共享临时目录；插件没注册 | 因为最终文件哈希碰巧相同，就把失败改判为成功；当成资源坏了 |
| 静态报告全绿，游戏里仍然错 | 验证缺了哪类外部合同：预览 rig 与游戏驱动矩阵不同；只测了中立姿态，没有骨 A / B 的相对运动；只测了覆写后的缝相同，没记录覆写前自然权重的失败；差分姿态把正确的骨和错误的替代骨一起转了；只测了制作文件，没查编译后的 Unit；只测自家头部，没测可组合的装备；只看了 LOD0 / Slim；材质往返正确，但 parent shader 的运行时语义不同 | 离线验证的观察面不覆盖游戏 | 继续在同一份离线报告里加检查项，却不改变观察面 |

AQ 出错时：串行重跑，给每个进程设隔离的临时目录（[工具与脚本](08_Tools_And_Scripts.md) §5），失败报告保留。

静态全绿、游戏仍错时，把实机症状转成一个新的、可以证伪的闸门，回到最近一个实机接受过的基线重新开始。
