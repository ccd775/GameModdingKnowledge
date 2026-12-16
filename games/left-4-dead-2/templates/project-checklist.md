# L4D2 角色替换项目检查表

复制到新项目里逐项填写。表中涉及的数字都由本项目的审计得出，不沿用案例值。每一项的做法见
[端到端流程](../10-end-to-end-sop.md)。

## 输入与工具

- [ ] Blend / VRM / FBX / 贴图 / 参考 VPK 已记录路径、大小和 SHA-256
- [ ] 游戏 build ID 和挂载顺序已记录
- [ ] Blender、插件、SourceIO、Crowbar、StudioMDL、VTEX、VPK 已锁定版本和哈希
- [ ] source-lock 的必需角色齐全；跨项目借用的库、插件和正式检查脚本也已锁定
- [ ] 原始输入只读；派生 Blend 单独命名
- [ ] 已建立隔离的编译游戏根

## 目标接口

- [ ] 输出槽位和世界模型的目标路径已验证
- [ ] 第一人称手臂的目标路径已验证
- [ ] HUD 的 lobby / panel / incap 路径已验证
- [ ] 原生骨、attachment、hitbox、bbox / cbox、surfaceprop 已审计
- [ ] 槽位接口的来源和 SHA-256 已记录
- [ ] flex / 眼睛 / 物理 / LOD 合同已保存
- [ ] 覆盖多个运行时变体时：每个目标的 QC / collision / PHY 来源分别锁定；共享可见 bind 的规范参考、
      投影 Pelvis、核心骨 / 全骨参考和 root 位移的相等检查已定义

## 源模型

- [ ] 场景单位、对象矩阵和数据矩阵已审计
- [ ] 网格、材质槽、UV 和贴图连接已审计
- [ ] 所有形态键的实际 delta 已计算
- [ ] VRM 的 spring / collider / humanoid 已审计
- [ ] 缺失资源和 packed 数据已处理

## 骨架与几何

- [ ] 显式的源骨到目标骨映射已冻结
- [ ] bind 路线明确为 target-fit 或 source-fit，没有叠加两种 rest 变换
- [ ] source-fit：在相似变换基线之后逐角点量化了 bind 位移，为零或在容差内；target-fit：另行记录转换和边长检查
- [ ] 核心骨 bind 基准的名字 / 索引 / 父级、pivot、世界旋转、坐标来源和输入哈希分别锁定，组合后的世界变换已审计
- [ ] 没有把 DCC 原始骨坐标系直接当作 ValveBiped 旋转；中间辅助骨的偏移 / 累计段长比例有锁定的来源
- [ ] 关键子骨的局部轴和偏轴、带权点到 pivot 的半径、父到子的骨段已通过项目检查
- [ ] 核心骨的带权重心与 pivot、接缝半径、全部边和三角形的拉伸、左右符号已比较
- [ ] 服装 / 辅助骨的权重按有证据的源变形祖先映射，没有按对象名硬塞给不相干的骨
- [ ] 肩 / 肘 / 腕等高形变区域：减面前后的拓扑、局部权重连续性、同侧 / 对侧泄漏和样本覆盖已审计
- [ ] 普通骨和 procedural / 辅助骨的保留理由已记录
- [ ] 每顶点最多三个影响，权重损失已报告
- [ ] 没有零权重顶点，没有缺失的骨引用
- [ ] Source 单位作用在 armature 数据和唯一的 mesh 数据上，对象矩阵保持单位阵
- [ ] 必须常驻的形态键已烘焙进 Basis 和其余相对 key
- [ ] 脚在鞋内，鞋底基准已测量

## 动画与表情

- [ ] 输出槽位、角色 rest 骨架、主动画族、corrective 基准、sequence 合同分别记录
- [ ] 动漫比例 survivor 默认用 Zoey / TeenAngst；非 survivor 用当前槽位或同槽位已验证的动画合同；
      任何例外都有成熟参考、编译结果和实机证据
- [ ] corrective 来源的路径和 SHA-256 与主动画族匹配，不是从输出槽位推断的
- [ ] corrective 优先取自锁定的已编译原生动画 rest；公共骨的 corrective 平移来自动画基准，target 平移来自
      角色自定义 rest；没有用按骨轴归一化、只搬长度的 target 平移
- [ ] corrective 和 target 的旋转相同，编译后的 delta 旋转如预期是单位旋转
- [ ] corrective / target 的帧数来自锁定的 sequence 合同；`subtract` 引用的帧存在，静态重复帧逐帧一致，父链和语义正确
- [ ] Pelvis 接地偏移有测量证据，唯一来源是 proportion-target 的 Pelvis local Z
- [ ] sequence 声明的行数、去重数、有意的重复项和顺序与锁定合同一致
- [ ] include model 的路径、大小写和顺序与锁定合同一致
- [ ] reference / proportions 的尾部索引、flags，以及 hidden / delta / predelta / post 的语义与锁定合同一致
- [ ] `reference` / `CustomModel` / `ragdoll` 等关键本地姿态 sequence 的帧数、位置来源、旋转来源已逐骨审计
- [ ] Calf / Foot / Toe 的父级局部链长没有被 corrective 压短；reference 腿链和 idle 自带的屈膝分开审计
- [ ] 完整的代表动画做过关节运动学审计：肘 / 膝弯曲变化、末端伸展 / 链长、关键骨段长度漂移、数值有限、样本覆盖
- [ ] 表面边长检查按整个对象、主体和局部高风险区域分别统计；全局边长统计不代替关节运动学
- [ ] 用真实 include 的 ANI 加比例动画 / FK 做的手腕、头部（或同类）朝向探针，结果与已知好、已知坏的对照一致
- [ ] 有已知坏候选时，它的输入哈希、schema、预期失败的检查 ID 已锁定；没有机器负对照的，如实记下这个缺口
- [ ] VTA 第 0 帧与 SMD 一致
- [ ] flex controller / rule 闭合
- [ ] light：严格参考对比（诊断）和相对 bind 的运动对比（硬性检查）分开记录，序列、帧、骨全覆盖

## 物理与附件

- [ ] source-fit 之后，attachment 的父级 / 局部矩阵和到最终表面的距离通过；没有硬保留原版的世界坐标点
- [ ] hitbox 保留 hitgroup，用身体 / 脸部白名单验证覆盖；头发、袖子、尾巴、饰品没有主导拟合
- [ ] VRM 到 `$jigglebone` 的参数假设和截断已记录
- [ ] 折叠 spring 的静态锚点、VRM path-0 的第一个动态直接子骨、父到子的骨段已锁定
- [ ] 先验证 pivot / 权重 / 骨轴，再调 length / mass / stiffness / damping / angle；没有用参数掩盖错误的 pivot
- [ ] procedural 的 CPU 蒙皮：接缝边、根部位移和退化检查通过；已知坏候选在预期的检查 ID 上失败
- [ ] world / light 共享的 procedural 数据，全部规则逐字段一致
- [ ] 最终的辅助骨清单和编译结果一致
- [ ] 物理 hull 骨和必要祖先已验证；没有发生物理的双重 bind 变换
- [ ] 多变体的物理各自保持原生的局部 hull，只裁剪、重映，不靠平移或预变换去补 root / 接地
- [ ] MDL / PHY 的 checksum、solid、convex 和骨引用通过
- [ ] HLMV 里静止和动画状态下的物理叠加显示正常

## 材质

- [ ] SMD 材质与 VMT 一一对应
- [ ] VMT / VTF 的实际集合严格等于预期集合；没有打包 `.pwl.vtf` 和过期材质
- [ ] 所有外露材质 include 了 `survivors_it_shared.vmt`，本地没有覆盖 `$detail`
- [ ] normal：黑区已中性化，缩放后重新归一化，绿通道方向正确
- [ ] VTF 的尺寸、格式、mip、sRGB / normal flags 通过
- [ ] 普通微光和作者发光分层清楚
- [ ] 必须显示 Boomer 污渍的表面没有用会盖住它的额外发光 pass
- [ ] `$alphatest` / `$translucent` / `$additive` 互斥；透明组合只用已证明过的方案
- [ ] 最终 VTF 的 alpha 直方图符合用途，实际 SMD 的 UV 覆盖了预期的透明区域
- [ ] 没有实机证明的连续透明配置不带 bump、Phong 参数、SelfIllum 或本地 `$detail`

## QC、编译与 HLMV

- [ ] QC 由项目的源头文件生成
- [ ] 所有必需的目标骨都有 `$definebone`；SMD 到 QC 的旋转换序经原生对照组确认；编译后的 bind 往返核对通过
- [ ] StudioMDL 来自目标 L4D2 安装，`-game` 指向沙盒
- [ ] 所有 warning 已分类
- [ ] MDL / VVD / VTX / PHY 的 checksum 和版本正确
- [ ] 编译后 world 的 VVD LOD0 `<= 60,000`，没有碰到 `>=65,535` 的拒绝线
- [ ] VTX 原始 ID 都在 mesh / model / VVD 范围内，每个 model 的顶点零缺失、完整覆盖
- [ ] 编译后的骨、序列、材质、附件、hitbox、flex、include 合同通过
- [ ] 多运行时目标的伴随文件 checksum、VTX 映射和物理 / 接口分别闭合；共享数据的跨目标一致性通过
- [ ] 唯一的预览别名证明加载的是本项目的模型；预览 QC 和正式 QC 规范化后只差 `$modelname`
- [ ] 发布黑名单已验证能排除预览文件、只用于编译的动画、DX80 / SW、QC / SMD 和参考资源
- [ ] bind / 正面 / 侧面 / idle / walk / run / crouch / injured / flex / 物理 / LOD 预览通过
- [ ] 每个运行时变体都覆盖同一个代表 sequence 的开头、中间、结尾和高风险姿势；打开了 Ground，至少一个诊断帧
      打开 Ground + Origin Axis + Bones
- [ ] HLMV 的自动化或手工记录回读了唯一窗口、sequence、帧号和控件状态，不只靠截图文件名
- [ ] HLMV 和对照组一起失败时，已记录不可用的原因，并用编译后解码 / CPU 蒙皮 / 非空渲染替代；实机状态没有被误写成通过

## 手臂、HUD 与发布

- [ ] `visible_geometry_source`、`geometry_selection_source`、`viewmodel_abi_source`、`slot_interface_source`、
      `weight_guidance_source`、`material_source` 分别记录
- [ ] 源手臂的 polygon 清单锁定了源 SHA、选面规则、索引、材质和三角形闭包
- [ ] 源对象和派生对象的顶点 / 边 / polygon 顺序和拓扑哈希证明一致；不一致时没有退回按坐标就近匹配
- [ ] 删除形态键前已快照、清除、写回当前 Basis，或者从已验收的 world SMD 精确抽取
- [ ] 视图空间摆放的三角形边长比例通过，没有局部非均匀拉伸
- [ ] 权重：同坐标一致、左右骨零泄漏、三角角点 L1 接近已验收参考；取前 3 只在最终写出前做
- [ ] 手臂的节点 / rest / definebone / bonemerge / idle / 比例 ABI 通过，没有混入只属于 world 的辅助骨
- [ ] 正式 MDL / VVD / VTX 和参考的旧哈希不同；旧 token、旧材质命名空间、发布路径的负面检查通过
- [ ] 唯一 HLMV 别名下，正面、斜面、掌心、腕口、肩口、袖套和腕饰的预览通过
- [ ] HUD 的 alpha / 尺寸 / 方向预览通过
- [ ] 新的散装目录拒绝覆盖旧候选
- [ ] 没有缺失、多余、大小写重复、绝对路径泄漏；没有同步盘的 `*_冲突文件_*` 或清单外的副本
- [ ] VPK 每个文件和散装目录逐字节一致；候选 VPK 和正式发布 VPK 都做了条目集合 / 字节 / CRC / SHA 验证
- [ ] world / light / 手臂的伴随文件族整体闭合；复用的组件有本轮的哈希相等证明
- [ ] 与上一候选相比只有预期的路径变化
- [ ] 正候选通过、锁定的坏候选按预期失败；负对照的输入哈希、schema、检查 ID 已记录
- [ ] 清单指向唯一的当前 VPK 和它的 SHA-256
- [ ] 运行时 VPK 用唯一的短 ASCII stem，记录了字符数和编码后的字节数
- [ ] 假游戏根里的安装 / 回滚往返通过

## 实机

- [ ] 用 `show_addon_load_order` / `show_addon_metadata` 或同样强的证据证明候选确实挂载了
- [ ] 世界角色替换和第一人称手臂分别确认，没有把「还是原版角色」误判成模型数据错误
- [ ] 第一人称：长枪、手枪 / 双枪、近战、医疗 / 药品、投掷物、携带物
- [ ] 射击、换弹、推击、倒地和特殊 viewmodel 动作
- [ ] 左右腕口、掌心、手指、肩口、袖子 / 腕饰与武器的穿插；不同的 FOV 和分辨率
- [ ] 地图载入稳定，没有确定性的 studiorender / datacache 崩溃
- [ ] idle / walk / run / crouch / jump / injured / incap
- [ ] 表情、眼睛、嘴、附件的二次运动
- [ ] 角色总身高和同类基线相比合理
- [ ] reference / rest 腿链没有额外压缩
- [ ] idle / aim 的自然屈膝符合所选动画族，没有和 corrective 的错误混在一起
- [ ] 鞋底在 bind / idle / walk / run / crouch 中都接触地面
- [ ] Boomer 污渍覆盖所有外露材质
- [ ] 微光、作者发光和透明在多种光照下的表现
- [ ] ragdoll、受击、血迹、燃烧、LOD
- [ ] 截图 / 录像和复现步骤已归档，并对应到候选的 SHA-256
- [ ] 已记录这次覆盖的范围，以及明确没覆盖的动作、地图、FOV 和材质项

## 交付

- [ ] 提供了 VPK 的路径、大小和 SHA-256
- [ ] 说明了相对上一版的改动
- [ ] 静态、HLMV、实机三层状态分别说明
- [ ] 已知限制和待复测项写清楚
- [ ] 实机结果已写进 `PROJECT_STATE.md` 和案例的版本表（发布清单保持打包时的样子）；排障记录和知识库已更新
