# 端到端流程

把一个用户源模型做成 L4D2 角色替换包的完整流程。每个阶段写清输入、产物和报告，满足退出条件再进下一阶段。
案例里的骨数、偏移、阈值和文件数都是个案值，新角色要从自己的审计重新算。

这里只列每一步做什么和退出条件，原理在各专题文档里。脚本职责见 [自动化脚本目录](12-automation-script-catalog.md)，
命令写法见 [命令配方](14-command-recipes.md)，逐项打勾用 [项目检查表](templates/project-checklist.md)。

## 阶段 0：建立项目状态

建好以下几样：

- `PROJECT_STATE.md`：当前阶段、最近通过的项、阻塞项、下一条命令（[模板](templates/project-state-template.md)）。
- `source-lock.json`：输入文件和工具的哈希。
- `reports/`：所有审计、验证、截图和候选清单。
- 单独的编译沙盒 `compile_sandbox`。
- 候选包的命名规则。当前候选只看候选清单，不用通配符或「最新文件」去推断。

退出条件：新接手的 agent 只读这几样，就知道当前用哪些输入、哪个候选、下一步做什么。

## 阶段 1：确定目标接口

1. 读游戏的 `gameinfo.txt`，确认实际挂载顺序。
2. 提取当前生效的原版 survivor 资源。
3. 审计输出槽位的世界模型路径、第一人称手臂、HUD、attachment、hitbox、flex 和物理接口。
4. 主动画族、比例校正（corrective）基准和 sequence 合同各自单独选定，不从输出槽位推断。
5. 审计参考 mod 的真实模型身份、动画来源、sequence flags 和版本。

退出条件：下面七项分别有结论，并写明来源和哈希：输出槽位、槽位接口、角色 rest 骨架、主动画族、
corrective 基准、sequence 合同、接地偏移的唯一来源（`ground_offset_owner`）。

动画基准的默认选择：

- 动漫比例的 survivor 默认用 Zoey（TeenAngst）的动画和 corrective 基准。只有另一套合同同时有成熟参考、
  编译结果和实机证据时才例外。
- Hunter、Witch 这类非 survivor 不套这条默认，锁定当前目标槽位、或同槽位成功参考的动画合同。

原因和反例见 [槽位、动画基准与 Zoey](15-animation-basis-slot-and-zoey.md)。

## 阶段 2：只读审计用户源模型

1. Blend 的场景、骨架、网格、材质、UV、权重和形态键。
2. VRM 的 humanoid、spring、collider 和参数。
3. 贴图连接，分清 base、normal、emission、alpha。
4. 模型单位、对象矩阵、bounds 和关键点。

退出条件：每个可见特征都能指到具体的数据来源；高跟鞋等必须保留的形态键已经定位到非零 delta。

## 阶段 3：确定骨架策略

原理见 [骨架、重定向与比例](03-rigging-retargeting-and-proportions.md) 和
[Source-fit bind 与 procedural 回归](18-source-fit-bind-procedural-regression.md)。

1. 评估同角色成熟参考的 rest 骨架和用户几何是否兼容。参考骨的 pivot 平移不自动当作最终 bind。
2. 建立显式的源骨到目标骨映射表，每行写目标骨、方法、置信度和理由。
3. 公共 ValveBiped 骨要满足已选主动画族的接口；它们不必和输出槽位同名。
4. 保留有权重的附件、头发、裙摆、耳朵、尾巴和 procedural 辅助骨。
5. 超出引擎限制的权重裁到每顶点最多三个影响，归一化，报告损失。
6. 两条 bind 路线二选一，不能叠加：
   - target-fit：网格变换到目标 rest，用逐骨 bind 空间的候选；
   - source-fit：骨架保留接口方向（ABI），pivot 贴合源网格，网格只做一次统一的相似变换（similarity）。
7. 比较候选时看带权重心与 pivot、接缝半径、全部边和三角形的拉伸、左右符号（side sign）和极端姿态。
8. 把核心骨的名字、索引、父级、pivot、世界旋转和坐标来源合成一份 bind 基准合同。旋转和 pivot 来自不同证据时，
   各自锁哈希，并验证子骨的局部轴、完整的世界变换和代表动作的关节运动学。
9. 服装、袖子和辅助骨沿源骨的父链，映射到最近的有效变形祖先骨；不按对象名把整件衣服塞给某根 UpperArm 或 Spine。
   减面计划单独保护肩、肘、腕和共享权重的接缝处的局部拓扑，并报告各区域减面前后的覆盖。
10. 核心骨旋转必须已经在 Source 接口坐标系里。Blender / VRM 的原始 `bone.matrix_local` 要显式做基变换，
    或者改用锁定的同槽位 Source 自定义参考。源里缺少的中间辅助骨，按已验证的偏移或累计段长比例插值，
    再从世界矩阵反求 local，不默认等分。
11. source-fit 以统一相似变换后的源几何为基线，量化额外的逐骨 bind 位移，要求为零或在容差内；
    target-fit 单独跑非零转换和边长检查。

退出条件：没有未映射的带权顶点、没有缺失的目标骨、没有零权重顶点；辅助骨保留策略已冻结；bind 路线、
bind 基准合同、局部拓扑和几何拒绝检查都有结构化报告。

## 阶段 4：单位、形态键和角色外形

1. 在派生 Blend 里按 Source 单位缩放 armature 数据和唯一的 mesh 数据，对象矩阵保持单位阵。
2. 必须常驻的形态键先审计 delta，再烘焙进 Basis 和其余所有相对形态键。
3. 删掉已经烘焙的常驻 key，否则导出或运行时会再叠加一次。
4. 保持原角色的身体比例，不把网格压成 survivor 的身材。

退出条件：重新审计显示单位正确、常驻形态已进 Basis、其他 flex key 仍在、脚在鞋内。细节见
[形态键、表情与几何](04-shape-keys-flexes-and-geometry.md)。

## 阶段 5：导出网格与表情

1. 用固定版本的 Blender Source Tools 导出 reference SMD、mesh SMD 和 VTA。
2. SMD 材质名用稳定的 ASCII 名字，和 VMT 计划一一对应。
3. 检查每顶点最大权重数、骨索引、三角形和 bounds。
4. 检查 VTA 第 0 帧和 SMD 的 bounds 一致，帧数和名字符合 flex 计划。
5. Blender 已经写完 VTA 但导出卡住时，可以结构化解析 VTA、只缩放 position（`rescale_vta.py`）；
   不要用字符串替换去改坐标。

退出条件：SMD 和 VTA 都能被独立解析，所有导出约定都有报告。

## 阶段 6：比例校正与动画接口

1. 生成 corrective SMD：公共 Valve 骨用**已选动画基准**的父级局部平移，优先从锁定的已编译动画 MDL 解码，
   反编译出的 SMD 只作交叉证据；corrective 的旋转等于自定义角色的 rest 旋转；自定义骨保持角色 bind。
2. 生成比例目标（proportion-target）SMD：用角色 bind；只有在有测量证据时才调整 Pelvis 的地面偏移。
3. QC 里用 frame-0 subtract 生成比例动画。`delta` / `predelta`、`post`、`hidden`、`autoplay` 这些 flags
   照当前已验证的 sequence 合同保留，不跨项目照抄。
4. 锁定合同里的 sequence 声明、include model 顺序和有意的重复项原样保留；不从各 include 的 sequence 并集重建，也不去重。
5. 接地问题不靠单独挪鞋、脚骨、网格、IK、bbox 或 ragdoll 来补。
6. 目标平移直接用角色的父级局部 rest 平移，不要先按原生骨轴归一化、只搬长度。
7. light 模型的本地序列分别生成两份报告：严格参考对比（只作诊断）和相对 bind 的运动对比（硬性检查）。
8. 同一个可见角色覆盖多个运行时变体时，每个目标的原生 QC、collision、PHY 分别锁定；同时比较共享的规范参考、
   投影后的 Pelvis、核心骨 / 全骨参考和 root 位移。接地偏移仍然只有 proportion-target 的 Pelvis 这一个来源。
9. 从原生或成功参考枚举 `reference`、`CustomModel`、`ragdoll` 等本地姿态 sequence，逐条记录帧数、位置来源和
   旋转来源。名字不同的单帧资源不能都写成同一个自定义姿态或投影姿态。
10. corrective / target 的帧数由 sequence 合同决定。`subtract` 引用的帧必须存在；多帧的静态 target 逐帧验证
    变换一致，不套 survivor 的单帧模板。

退出条件：

- corrective 的路径和哈希与主动画族匹配；
- corrective / target 的帧数、本地姿态 sequence 的位置与旋转来源和锁定合同一致；
- delta 旋转如预期是单位旋转；
- 编译后比例 sequence 的 flags、include 顺序、声明数和重复项与锁定合同一致；
- reference / rest 的腿链没有被压短；
- HLMV（或明确记录的替代检查）里 bind、idle、行走跑步都保持角色比例并且落地。

## 阶段 7：附件、procedural 骨与物理

细节见 [附件、procedural 骨与物理](05-physics-and-procedural-bones.md)。

1. 从 VRM 和成熟参考生成有上下限的 `$jigglebone` 配置，记录 spring 根、路径顺序、collider 以及换算和截断（clamp）。
2. 保留 procedural 辅助骨的权重和 VRD / 规则，否则 StudioMDL 会把这些骨裁掉。
3. 从原生 physics SMD 保留真正拥有 hull 顶点的骨和它们必要的祖先骨。
4. 换物理骨架前不要先预变换顶点：StudioMDL 会按骨名自己做 bind 转换，预变换等于做两次。多目标时，每个
   physics SMD 保持各自原生的局部 hull，只裁掉没用的节点、重映索引。
5. MDL 和 PHY 在同一次 StudioMDL 编译里生成，验证 checksum、solid 和 convex。
6. 多段 spring 折叠时，静态锚点和第一个动态段分开。动态代表骨必须是 VRM `path_position=0` 的直接子骨，
   不按带权顶点最多去选远端骨。
7. 先验证父级、pivot 和接缝，再调 length、mass、stiffness、damping 和 angle。`$jigglebone` 的 length
   不能用来挪 bind pivot。
8. 在设定角度的多轴正负方向上做 CPU 蒙皮，检查接缝边、根部位移和三角形退化。同一个审计器要让修复候选通过、
   已知坏候选按预期失败。
9. world 和 light 共用 procedural 合同时，逐字段比较 QCI 和编译结果里全部规则的 flags、length、mass、
   三向 stiffness / damping 和 angle。
10. source-fit 改了 pivot 之后，attachment 和 hitbox 分别审计局部坐标系和最终几何。父级旋转和坐标系没变时，
    局部值可以随角色 pivot 一起移动；坐标系或父级变了，就从锁定的全局参考反算新的局部值。hitbox 保留 hitgroup，
    只用身体 / 脸部白名单验证覆盖，排除头发、袖子、尾巴和饰品。

退出条件：目标骨数和辅助骨清单一致；折叠链的锚点、path-0 和 pivot 检查通过；procedural 正负回归和
world / light 一致性通过；PHY 没有 checksum 或骨引用错误。自定义 PHY 没证明可靠时，明确退回已验证的原生方案。

## 阶段 8：构建材质

细节见 [材质、VTF 与 Boomer 污渍](06_materials_vtf_boomer_glow.md)。

1. base、normal、emission、alpha 按每个材质真实的 UV 关系生成。
2. VTF 最大尺寸限制在当前 L4D2 VTEX 验证过的值，生成 mipmap。
3. normal 缩放后重新归一化；纯黑、没有定义的 normal 像素先改成 `(128,128,255)`。
4. 用 `invertgreen` 处理 Source 的 DirectX 法线方向。
5. 每个外露材质用 `patch` include `survivors_it_shared.vmt`，本地不要再占用 `$detail`。
6. 普通表面用低强度 SelfIllum；作者画的发光 mask 和低底光合成后仍走主 pass。
7. 必须显示 Boomer 污渍的衣物不用 EmissiveBlend 额外 pass。
8. 连续透明和 alphatest 分开处理；统计最终 VTF 的 alpha 直方图，并证明实际 SMD 的 UV 确实覆盖了半透明区域。
9. 连续透明在实机证明之前，先用最小的共享污渍配置：`$translucent 1`、`$phong 0`，不带 bump、其他 Phong 参数、
   SelfIllum 或本地 detail。
10. 删掉 PC 包用不到的 `.pwl.vtf`，验证 VTF 头的 flags。

退出条件：SMD 材质、VMT、VTF 严格闭合，没有多余的旧 VMT / VTF；污渍、微光和透明各有明确的实现，
并列出待实机确认的项。

## 阶段 9：生成 QC 并编译

细节见 [QC、编译与 HLMV](07-qc-compile-and-hlmv.md)。

1. QC 只由结构化审计结果和模板生成，不手抄参考文件。
2. 明确保留 modelname、cdmaterials、bodygroups、attachments、hitboxes、bbox / cbox、surfaceprop、flex / eyes、
   procedural、LOD、include 和 sequence。
3. 用 L4D2 自带的 StudioMDL，显式传 `-game <compile_sandbox>`。
4. 保存完整的 stdout / stderr。所有 warning 先当失败，分类后再放行。
5. 独立审计编译出的 MDL / VVD / VTX / PHY：版本、checksum、骨、动画、序列、材质和 include。
6. 顶点预算以编译后 VVD 的 LOD0 为准：工程目标 `<=60,000`，`>=65,535` 直接拒绝。
7. 逐 bodypart / model / mesh / strip group 审计 VTX 的原始顶点 ID：落在 mesh 内、model 内和 VVD 全局的范围里，
   并且完整覆盖。
8. 多个运行时目标分别审计伴随文件 checksum、VTX 映射、collision / physics 和 sequence / 接口。共享的可见几何
   只比较计划共享的规范化数据，不要求不同 model 族的 MDL 字节相同。
9. 从最终 target SMD 给所有需要锁定的骨生成 `$definebone`。当前工具链里，SMD 的原始旋转 `(rx,ry,rz)`（弧度）
   写进 QC 时按 `(ry,rz,rx)`（角度）排列。生成后从编译出的 MDL 读回名字、父级和世界变换做往返核对，不能只信文本换序。
10. 解码编译后比例动画的全部合同帧，验证 `delta.position ~= target_bind.position - animation_bind.position`
    和预期的旋转情况；逐条审计关键本地姿态 sequence 的位置和旋转来源。

退出条件：编译输出和输入合同对得上，没有未解释的 warning；VTX 映射零越界、零缺失、覆盖完整。
StudioMDL 返回 0、伴随文件 checksum 一致，都代替不了这一步。

## 阶段 10：HLMV 视觉检查

1. 编译一个唯一的预览别名（preview alias），和正式 QC 只差 `$modelname`。
2. 从隔离的游戏根启动 HLMV，`-game` 和预览 MDL 都用绝对路径。否则同名的原版模型或按 cwd 解析的相对路径
   可能被虚拟文件系统选中，看到的就不是本项目的模型。
3. 每个运行时变体在同一序列里覆盖开头、中间、结尾和高风险姿势；每个基础帧打开 Ground，至少一个中间诊断帧打开
   Ground + Origin Axis + Bones。
4. 检查 bind 正面 / 侧面、reference / rest 腿链、真实 idle 的自然屈膝、行走 / 跑步、受伤、表情、眼睛、附件、
   hitbox、物理叠加显示、角色身高、鞋底和地面。
5. 保存原始截图，带上窗口标题、唯一别名、sequence、帧号和控件状态，再拼成总览图。自动化要锁定目标窗口并
   回读 sequence 和帧号，避免多个窗口串控。
6. idle 和高风险动作另做编译后动作探针：把真实 include 的 ANI 和候选的比例动画 / FK 合成，比较手腕相对锁骨、
   肘弯、伸展距离、Head 四元数，并和已知好、已知坏的对照比。阈值按项目校准，不复制案例里的角度。

锁定的对照组和候选在同一个 HLMV 模块、同一位置一起崩溃时，记为 `unavailable_with_control_failure`，
改用编译后 MDL 解码、CPU 蒙皮、骨段 / pivot / 边形变检查和非空的离线渲染。HLMV 不可用不等于可以跳过实机。

退出条件：没有缩头缩肩、躯干拉长、脚穿出鞋、脚陷地、附件爆炸或物理错位；表面边长检查和全帧关节运动学检查
同时通过。HLMV 不可用时，独立的替代检查全部通过，并记录了限制。

## 阶段 11：第一人称手臂与 HUD

完整做法见 [从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md)，HUD 与打包见
[手臂、HUD、打包与发布](08-arms-hud-packaging-release.md)。

1. 提取目标 survivor 固定的手臂和 HUD 路径。
2. 分别声明六个来源：`visible_geometry_source`（可见几何）、`geometry_selection_source`（选面）、
   `viewmodel_abi_source`（viewmodel 接口）、`slot_interface_source`（槽位接口）、
   `weight_guidance_source`（权重参考）、`material_source`（材质）。
3. 在不可变的源 Blend 上，用形态键、源骨权重和完整的边连通块生成 polygon 索引清单（manifest）。
   只有源和派生 Blend 的拓扑完全一致时，才能把索引映射过去。
4. 删除形态键前，把当前 Basis 写回基础网格；优先按清单从已验收的 world SMD 精确抽取三角形块。
5. 用有证据的视图空间摆放保持源三角形的形状。逐影响的 bind 转换必须通过全部边的拉伸检查；
   不通过就改用重新拟合的全局相似变换，再只转移同角色参考的权重。
6. 权重沿源拓扑平滑，最后一次性裁到最多三个影响；验证同坐标权重一致、左右骨不串、三角角点 L1 差和辅助骨连续性。
7. 参考手臂只提供 ABI、rest、bonemerge、idle / 比例动画和权重参考。定长 token 替换、搬运参考的 VVD / VTX、
   沿用参考材质，都不能作为最终的可见手臂方案。
8. 编译正式路径和唯一的 HLMV 别名；做负面检查：参考伴随文件的哈希、token、材质命名空间和发布路径都不能出现。
9. HUD 的 VTF 保留需要的 alpha，沿用原生 VMT 接口；很多替换只需要提供 VTF 本身。

退出条件：源几何的来源链、viewmodel ABI、边与权重连续性、编译后的伴随文件和多角度 HLMV 都通过。
所有武器和特殊动作仍列为实机抽测项。

## 阶段 12：组装、VPK 与回滚

细节见 [手臂、HUD、打包与发布](08-arms-hud-packaging-release.md)。

1. 组装到全新的散装目录，拒绝覆盖旧目录。
2. 只放运行时需要的后缀；扫描绝对路径泄漏、大小写重复和缺失文件。
3. 出现同步盘生成的 `*_冲突文件_*`、未引用的副本或清单外的任何多余文件时，换一个新候选目录重建，
   不在旧目录上清理后继续发布。
4. 用游戏自带的 `vpk.exe` 打包。
5. 从 VPK 读出每个文件，和散装目录逐字节比较，记录 CRC 和 SHA-256。
6. 生成本候选专属的清单：VPK 路径、大小、哈希、条目数、动画合同和证据路径（[模板](templates/release-manifest-template.json)）。
7. 和上一个候选按「相对路径 + SHA」比较，只允许预期的文件变化。
8. 在假游戏根里测试安装和卸载：安装时备份被覆盖的文件；卸载只删哈希仍等于安装时的文件，并逐字节恢复备份。
9. 按伴随文件族整体处理：world 通常是 MDL / VVD / VTX / PHY；light 是 MDL / VVD / VTX，多出来的 PHY 要拒绝；
   手臂是独立的 MDL / VVD / VTX。复用没改动的组件时，本轮重新出一份哈希相等的证明。
10. 候选 VPK 和正式发布 VPK 两层都做条目集合、字节、CRC 和 SHA 比较。条目数和总大小相同不能证明是同一个候选。
11. 最终清单锁定正面回归和已知坏候选的负对照，并锁定预期变化的白名单和未变化文件的闭包。
12. 打包前重新哈希已接受的编译、姿态和材质审计输入。用显式白名单排除预览别名、只用于编译的动画、QC / SMD、
    DX80 / SW 文件、参考资源和任何残留的多余文件。

退出条件：VPK 内文件和散装目录完全一致；候选清单唯一；安装和回滚可以重复执行。

## 阶段 13：实机反馈

每次实机测试记录（[模板](templates/runtime-test-report-template.md)）：

- 游戏版本、地图、角色、第一 / 第三人称、光照条件；
- 测试的动作、武器、感染状态和复现步骤；
- 原始截图或录像；
- 观察、推断、排除的原因和下一步修复；
- 对应候选包的 SHA-256；
- 这次覆盖的范围，以及明确没覆盖的场景。

几项要分开记，不能合成一句「姿势正常」：角色总身高、reference / rest 腿链、idle 自带的屈膝、鞋底接地。
材质也一样：连续透明、alpha-test、Boomer 污渍和微光分别记；静态的 alpha 统计代替不了实机观感。

实机失败后，只改最小范围的源头文件，重跑受影响的下游阶段。没有理由就不要把骨架、材质、打包整条链重做一遍。

实机推翻了离线检查时，保留旧候选、截图和失败说明，指出离线检查漏掉的是哪一层数据，再给审计器补上这层覆盖。
旧报告不改写成「从未通过」。只有坏候选的输入哈希、报告 schema 和预期失败的检查项都已归档，才算有可重跑的机器负对照。

实机结果写进 `PROJECT_STATE.md` 和案例的版本表：版本、日期、谁测的（用户 / agent）、测了什么、没测什么。
发布清单记录的是打包时的状态，不回头改它。

## 交付内容

- 可部署的 VPK 和它的 SHA-256；
- 候选清单；
- 静态验证报告；
- HLMV 预览证据；对照组一起失败时，给出不可用记录，以及编译后解码、CPU 蒙皮、非空渲染的替代证据；
- 已知未完成的实机项；
- 安装与回滚说明；
- 更新后的 `PROJECT_STATE.md` 和排障记录。
