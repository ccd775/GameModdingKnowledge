# chain `.55` 物理：生成、方向、静止姿势、裙摆角度限制

格式是 `build-sensitive`（DD2 `chain .55`，老式 chain，不是 chain2）；参数值是 `case-derived`。
生成器 `make_chain_spec.py` + `DD2Tool chainbuild`，运行时工具见 [开发工具](DEV_TOOLING.md) §3。

## 1. 文件怎么来

- **底座 = 原生 `body_chain.chain.55`**（胸部抖动、腰钩、背挂点照常工作），Karin 的链组追加在后面。
- setting 从原生 chain 克隆再改字段：长发 / 头发 / 尾巴 / 耳朵用 `hair_011.chain` 的 setting，缎带 / 绳用 `hair_001.chain`，
  外套 / 裙用 `mantle_523_f.chain`。克隆时清掉 wind 引用（`windId = 0`）。
- group 从同类原生 group 克隆（头发类模板 `hair_011` group 1，布类模板 `mantle_523_f` group 0），只改：名字和链尖哈希
  （`MurMur3` 骨名哈希，链按链尖名解析，再沿父骨往上取 `nodeCount` 个节点）、节点数、每节点 `collisionRadius`（根→尖线性插值）、
  `angleLimitDirection`、可选的节点字段与 group 字段覆盖（如 `clspFlags1`）。清掉子组。
- `chainbuild` spec 结构：`{"base", "output", "settings": {key: {file, index, set}}, "groups": [{joints, setting, template, radius,
  node, group, aldir}]}`。写完立即回读核对 group / setting 数。
- 嵌套链（父骨本身也在模拟）保持刚性，不建组。

## 2. `angleLimitDirection`（invariant 级，由原生 `hair_000` 反推验证）

- 每个节点存一个**摆动四元数**：从 +X 转到「该节点静止方向」，在**父骨空间**表示；静止方向 = 本骨 local 旋转 × X
  （RE 行主序 local 矩阵的第 0 行）。生成器 `swing_from_x(d)`：最短弧、无绕 X 扭转。
- 设为单位四元数 = 把静止方向当成「沿父骨 X 轴」：头部子链会朝上飞。
- group 的 `angleLimitDirectionMode` = BasePose；`angleMode` 可选 LimitCone / LimitOval / LimitHinge，半径 `angleLimitRadius`（rad）。
- 前提：次级骨局部 +X 指向子骨（[构建流水线](BUILD_PIPELINE.md) §1）。

## 3. 重力、弹簧与静止姿势

- 重力在 **setting 的 `gravity` 向量**里（默认 (0,−10,0)），节点 `gravityCoef` 关不掉它；要零重力就把 setting 的向量置零。
- 初版参数取自 VRM `secondaryAnimation`（stiffness / gravityPower / dragForce 按组），再按实机反馈调。
- **静止形状要有人维持**：Motion 只驱动核心约 81 根骨，`K_*` 链骨没有逐帧回位 → 链没有静止形状，重力把尾巴拖垂、
  双马尾不动。第二个模型的脚本打开 `CHAIN_REST_POSE`：每帧在 UpdateScene 前把 `K_*` 骨的 LocalRotation 设回
  BaseLocalRotation（130–140 根，约 0.3–0.7 ms）。第一个模型的参数是在没有回位时调出来的，当时保持关闭；
  **2026-12 起 PicodraTech（v1.4.0）也打开了回位**（每帧 182 根），旧参数随之重调，见 §7。「不回位的模型可以单靠重力 / 弹簧维持形状」已被证伪。
- 第二个模型的最终档（变体 O，spring / gravity m/s² / damping）：双马尾 0.03 / 0 / 0.015，尾巴 0.05 / 0 / 0.015（零重力、弱弹簧低阻尼，
  摆得开），侧发 0.08 / 1.8 / 0.05，裙 0.08 / 2.0 / 0.2。
- `Cheek_*` 这类骨要先查它带的是什么：Original 的 `Cheek_L/R` 加权的是脸部皮肤（VRM 的脸颊抖动），加链会让脸皮乱动（审查发现后撤回）；
  脸颊两侧的头发是 `Hair_side_*`。

## 4. 碰撞

- 角色碰撞来自原生 `body_female.clsp`（胶囊按原生身体尺寸）。group 的 `clspFlags1` 决定和哪些胶囊碰。
- 原生髋 / 脊椎胶囊包在 Karin 裙根周围，把裙子整片撑开（用户反馈裙摆翘得太高）→ 裙组只碰大腿：`clspFlags1 = "V15, V16"`、`clspFlags2 = "0"`。
- 代价：腹部 / 裆部没有碰撞体，裙片向内翻时没东西挡（§5）。

## 5. 裙摆角度限制（v1.0.1，走路时裙片翻进身体）

**现象**：向前走时裙片全部穿进身体，露出腹部、内裤、大腿根（用户截图）。16 片裙（`K_Skirt_0/8/1..7_L/R`），每片 4 节点、长约 29 cm。

**测量**（`skirt_rec.lua` 逐帧记每片 3 个节点 + 左右大小腿骨，在 Hip 静止系中，毫米整数；再用 Python 算深度）：

- 模板 mantle_523 的 `LimitOval` 半径 1.309（75°）+ 无髋部碰撞 → 走动时前片向内翻最多 18 cm，40–60% 的帧在腹部 / 裆部里面。
- 现场用 `via.motion.ChainGroup` 的倍率 setter 做对照：阻尼降到 0.25×、`MotionForceCoef` 0、弹簧 3× **都无效**；只有角度限制有效。

**迭代**：

| 版本 | 角度限制 | 结果 |
| --- | --- | --- |
| v1.0.0 | 模板 LimitOval 1.309 | 前片翻进身体（`runtime-rejected`） |
| f4 | 对称 LimitCone 0.26 | 不再翻进身体；但向外也被限住，抬腿时大腿推不动裙摆，碰撞把裙片往两侧推，大腿从相邻两片之间穿出（片间表面点深入大腿 7.7 cm）；用户实机反馈明显改善，只剩裙片最下端偶尔露出 |
| **f5** | LimitCone 0.45，锥轴 = 静止方向**向外**（离开裙根中心竖轴）转 0.25 rad | 向内约 0.20 rad（11°）、向外约 0.70 rad（40°）；用户本机确认问题解决（`runtime-confirmed`；f5 的逐帧数据未录） |

**外倾锥轴的算法**（`tilt_outward`）：取该 setting 所有链根在模型空间的水平中心 `(cx, cz)`；每条链的外向 `u = (root.x − cx, 0, root.z − cz)`；
对每个节点把 `u` 变到父骨空间，去掉沿静止方向 `d` 的分量得 `w`，锥轴 = `d·cos(a) + ŵ·sin(a)`，再 `swing_from_x`。
结果：每个节点的锥轴与静止方向夹角恰为 `a`（14.3°），且朝外。

**原生参考**：`pants_524/525_wl_f`（无碰撞的腰片）用 `LimitCone` 0.349 / 0.524；原生裙 / 腰布靠重力 + 多个 clsp 胶囊、无弹簧；
`mantle_523` 自己是 `LimitOval` 1.309 + `angleLimitDistance` 0.4 + `coefOfExternalForces` 0.71（披风可以大摆，裙子不行）。

**可迁移的结论**：没有碰撞体能挡的方向，用角度限制挡；限制要**非对称**——向身体内侧窄、向外宽，让肢体能把布推开而不是从片间穿出。
只有片间穿出、没有整体翻入时，再考虑节点胶囊——这是 PRAGMATA 的解法，见本库 `games/pragmata/CHAIN2_PHYSICS.md`。

## 6. 调参纪律

- 一次只动一组能归因的字段；同一版里多个改动一起被接受时，写「随 vX 一起被接受」。
- chain-only 修复版要证明相对上一版只有预期字段变化（f5 vs v1.0.0：只有 16 组 × 4 节点的 angleMode / angleLimitRadius / angleLimitDirection）。
- 加 profile 或改生成器后，另一个 profile 的 spec 必须逐字节不变。
- 生成器保留每一个历史变体（PicodraTech 的 `P140` / `P150` 复现 v1.4.0 / v1.5.0 的 spec），新版本先证明旧变体重建逐字节相同，再出新变体。
- **只在同一会话、同一路线上对照**：同设置的两次往返跑之间差异就很大；地形、障碍物会让摆幅差很多（贴着岩石或大型尸体时根本跑不动）。
- **看跑动，不只看原地扭身**：v1.7.1 原地扭身很柔软，跑动时尾巴仍是一根直棍（§9）。
- **别把一个链族的档位搬到另一个链族**：v1.4.0 把耳机线逐节放宽的角度表套到了双马尾上，双马尾根部被锁死（§7.1）。

## 7. DD2 求解器实测：阻尼主导软硬（PicodraTech v1.4.0 → v1.6.0，2026-12-06）

环境：build `26256634`（2026-12-06 更新，格式与依赖文件同 `25290080`，见 [技术合同](TECHNICAL_CONTRACTS.md) §6.1）、REFramework nightly 01424、
DD2Tool `chainbuild`（新增组字段 `"nodes": {字段: [逐节点值]}`，末值重复；新工具重建旧 chain 逐字节一致）。
测量者是 agent，在主开发机的游戏里（4K 窗口，测前备份存档、测后逐字节核对，见 [验证与发布](VALIDATION_AND_RELEASE.md) §6）。
参数数值都是 `case-derived`（Karin PicodraTech 的链长和骨架），结论的级别逐条标出。

### 7.1 三轮被否决的版本

| 版本（PAK 前 8 位） | 改动 | 用户实机反馈 | 事后定位的根因 |
| --- | --- | --- | --- |
| v1.3.0 | 无回位，方案 F | 2026-12 用户在自己的机器上反馈五处：耳朵没有弹性、只缓慢漂移；耳机线回正慢、意外下垂、稍一动就甩得很高；双马尾始终贴背下垂、不摆；尾巴始终水平伸着；脸颊两侧头发不对（`runtime-rejected`） | 不回位 → 弹簧目标 = 上一帧结果，没有回复力（§3） |
| v1.4.0（68b53c1f） | 打开回位；双马尾和耳机线共用 setting，根部角度 0.35 起每节 +0.1；spring 0.04–0.15、重力 0–1.5、damping 0.03–0.06；尾巴只碰大腿 | 尾巴一整块几乎不动；头发重、多数时候不动，跑动时腰以下纵向甩起（`runtime-rejected`） | 双马尾根部角度过紧（把耳机线的逐节放宽套到了双马尾上；13 个原生 hair kit 的发链每节都是 LimitCone 1.57）；回位后 spring 0.04 相对重力 1.5 太强，每节每步都被拉回静止位置。这两条被 v1.6.0 沿用并实测证实；当时另一条「阻尼太低让颠簸越积越大」来自玩具模型，被 v1.6.0 推翻 |
| v1.5.0（fb89629a） | 双马尾每节 1.57；spring 降到 0.015–0.04，重力 2–4，**damping 提到 0.08** | 比 v1.4.0 更差：双马尾更硬，尾巴仍像没有物理的一整块（`runtime-rejected`） | damping 照怪物猎人荒野的量级取（荒野 `calculateStepTime` 2.0，不可比），又用一个每帧一步的 Verlet 玩具模型「验证」了它 |

- `rejected`：「玩具模型能预测 DD2 的手感」。它不是 DD2 的求解器，只能比相对趋势；v1.5.0 的数字全部来自它，实机方向相反。
- `rejected`：「把荒野 / 鬼武者的 damping、spring 原样搬过来」。可以参考**形状与角度范围**，不能参考阻尼和弹簧的量级。
- 已排除的「尾巴像一整块」的原因：蒙皮（源模型每节各带一段、相邻混合）、嵌套（尾巴根的父骨 Hip 由动画驱动）、`springCalcType`（与原生头发同为 2）、
  freeze / blend 状态、回位时序（见 §7.2 帧序）。
- v1.4.0、v1.5.0 都只出包、没有在 agent 这边跑游戏；v1.6.0 起用户授权本机实机测量，才找到真正的旋钮。

### 7.2 实测结论

证据：全部是 agent 本机实机测量（`runtime-load-pass`）。「级别」列写适用范围：求解器行为只在 build `26256634` 上测过，标 `build-sensitive`。

| 结论 | 级别 | 最小复现 |
| --- | --- | --- |
| **damping 决定软硬**。DD2 原生长发只用 0.005–0.014（有型短发 spring 0.06–0.2，`hair_011` 另有 `springMaxVelocity` 0.015 限制回正速度） | `build-sensitive`（求解器行为）；数值 `case-derived` | 对 v1.5.0 的组运行时 `ChainGroup:set_DampingRate(0.125)`（0.08 → 0.01，传浮点）：跑动段各节转角均值 18–27°，常打到锥角上限；原值下双马尾第 6 / 8 节 sd 只有 0.8 / 2.8° |
| spring 扫描（damping 0.02）：spring 0.02 时双马尾第 6–8 节只摆 1.8–3.4°、尾巴中段 0.2–0.9°；0.01 时双马尾约 8–10°；0.005 时尾巴约 7–9° | `case-derived` | `ChainGroup:changeSetting(id)` 把组换到测试库 setting（spec 里追加 setting，chainbuild 依次编号） |
| **`angleLimitRadius` 是全锥角**：节点最大偏转约为它的一半（1.0 → 28.6°，1.57 → 45°）。v1.4.0 根部的 0.35 只允许 ±10° | `build-sensitive`（`.chain.55` 字段语义） | 逐帧记关节相对 `BaseLocalRotation` 的转角，看最大值 |
| 回位后 spring ≤ 0.01 时站立形状不变（双马尾末端比首节低 0.97–1.0 m，与高 damping 版本相同）；站立 15 s 各关节 sd ≤ 3°、二阶差分 ≤ 0.05°/帧²，不抖 | `case-derived` | 站立录 15 s |
| 低阻尼的代价：停下后约 2 s 内仍有 3–11° 的摆动（甩几下再停） | `case-derived` | 急停后继续录 |
| `set_ElasticRate` / `set_MotionForceCoef` 在这些组上测不出效果（setting 的 `coefOfElasticity` 为 0） | `build-sensitive` | 同一路线开关对照 |
| 帧序：UpdateScene（回位）→ … → PrepareRendering → chain 写关节 → UpdateEffect → BeginRendering。回位不会覆盖 chain 的输出 | `build-sensitive` | 在各阶段回调里读同一关节 |

现行 PicodraTech 表（v1.6.0 定稿，v1.7.x 沿用；`case-derived`）：

| 部位（setting） | spring | 重力 m/s² | damping | 逐节角度（rad，全锥角，根→梢） | 碰撞 |
| --- | --- | --- | --- | --- | --- |
| 双马尾 `hair_long` | 0.01 | 4 | 0.02 | 每节 1.57 | 模板 |
| 耳机线（单独的 `cord` setting，模板 `hair_011` #0） | 0.01 | 4 | 0.03 | min(0.35·(i+1), 1.57) | 模板 |
| 尾巴 `tail` | 0.005 | 2 | 0.02 | min(1.0+0.2·i, 1.57)；细分后 >8 节的组用 min(0.9+0.12·i, 1.2)（§8） | 只碰大腿 V15、V16 |
| 侧发 `hair` | 0.02 | 3 | 0.03 | 0.26·(i+1) | 模板 |
| 耳 `ear` | 0.15 | 0 | 0.06 | 0.4 | 模板（v1.4.0 定的值，之后未改、未实测） |
| 刘海 / 呆毛、缎带、外套 | 沿用方案 F（未实测，用户也未再提） | | | | |

`springMaxVelocity` 在 hair_long、cord、hair、tail 上都置 0。v1.6.0 PAK `fd641dde…`；变体 `P140` / `P150` 能逐字节复现 v1.4.0 / v1.5.0 的 spec。
实测（同一折返路线，跑动段每节摆动 sd）：双马尾 6.5–11.8°、尾巴 5.0–8.6°；跑动中末端最大上甩双马尾 0.2–0.25 m、尾巴约 0.27 m。
用户对 v1.6.0 的下一轮反馈只指出尾巴段数少、不够灵活，**头发参数没有被单独签收**。

**调参入口**（DD2 `.chain.55`）：偏硬、不动 → 先降 damping（0.01–0.03 之间），再降 spring；甩飞、打到上限 → damping 提到 0.03–0.04；
偏垂 → 降重力；静止形状靠回位 + spring 保持。

**离线碰撞检查**（`chain_rest_check.py <spec> <meshinfo> <clsp_dump.json>`：静止姿势下节点和段上采样点是否已在本组会碰的胶囊里）：
尾巴根段在 Spine_0 胶囊内 1 cm，加上 Hip 后在 Hip 内 5.6 cm（推出 = 尾巴被顶起）→ 尾巴只碰大腿。
`body_female.clsp` 的 V 位：V1 头、V2 颈、V3 Spine_2、V4 Spine_1、V5 Spine_0、V6 Hip、V7/V8 锁骨、V9–V14 手臂、V15/V16 大腿、V17/V18 小腿（`build-sensitive`）。

### 7.3 随从：更长的链照用同一阻尼（Karin Party v0.1.2，2026-12-06）

随从的物理变体 V 直接继承 PicodraTech 的 P 表。v1.6.0 定稿时曾预测：随从的链更长（双马尾 10 节约 1.2 m、尾巴 7 节），低阻尼下末端会甩得更开，
damping 可能要 0.03 左右。实测（Karin Y 放在玩家槽位，双马尾 1.25 m，在线切换 damping；`case-derived`，`runtime-load-pass`）：
0.02 时整条每节 sd 7.5–11.4°、上甩 0.15–0.29 m，与 PicodraTech v1.6.0 相当；0.03 / 0.04 时下半段降到 2–6°，又变僵；0.015 时上甩约 0.6 m。
→ `rejected`：「链更长就要更大的阻尼」。随从照用 v1.6.0 的表，不覆盖。细节见 [Karin Party](cases/KARIN_PARTY.md) §3。

## 8. 链的段数：尾巴细分（v1.7.0，2026-12-09）

用户实机反馈 v1.6.0 的尾巴物理段数偏少、不够灵活。源模型 6 节尾巴、最后一节没有末端点——**链只能摆动有下一个节点的骨，所以最后一节一直是硬的**。

- 构建时每节对半切成两节（`<bone>_m1`），再加一根不加权的末端骨（长度为最后一段的 0.25 倍）：13 个链节点。
- 权重按弧长重分：把每个带尾巴权重的顶点投影到关节折线上求弧长位置，在相邻两段中点之间做帽形线性插值，再乘以该顶点原来的尾巴总权重
  （444 个顶点，源模型尾长 0.6885）。
- 骨数预算（256 加权骨上限）：把不在任何链上、本来就刚性跟头的饰品骨的权重并入 `Head`（骨本身保留为关节），腾出名额：398 骨 / 249 加权。见 [构建流水线](BUILD_PIPELINE.md) §2。
- 尾巴的 spring 0.005、重力 2、damping 0.02 不变；除尾巴组外，spec 与 v1.6.0 的重新生成结果完全相同。随从的尾巴只有 7 节，没有细分。
- 细分后生成器的父子关系要从构建报告的 `extra_parents` 取，旧骨骼清单里的父子关系已经过时。
- 节点多了，每节锥角要相应收窄，但**先按「每节减半」收窄太狠**：

  | 角度表 | 跑动每节 sd | 顶到上限的帧占比 |
  | --- | --- | --- |
  | min(0.6+0.08·i, 0.8) | 4–7° | 20–42 % |
  | 运行时 `set_AngleLimitCoef(1.5)` 试探 | 4.6–10.6° | 1–17 % |
  | **定稿 min(0.9+0.12·i, 1.2)** | 5.4–11.2° | 根部 18 %，其余 4–10 % |

  站立时根节点也贴在上限上（重力往下拉，上限撑住形状），放宽后尾巴尖的静止高度没变。
- 测量（`runtime-load-pass`，agent）：远端测试机（装 DLC；发行说明记为 build `26256634`），`runrec.sh` 往返跑两次、约 1100 帧，速度 > 40（脚本内单位）的帧算跑动。
  v1.7.0 PAK `5f75b710…`。用户随后的反馈转向跑动时尾巴僵直（§9），细分本身没有被否决，也没有单独签收。

## 9. DD2 链不跟随世界运动：脚本运动跟随（v1.7.2，2026-12-10）

**现象**：用户实机反馈 v1.7.1 跑动时尾巴仍是僵直的一根，只有原地左右扭身时才有柔软的链式摆动，并判断缺的是角色在世界中移动时的物理（运动跟随）。
下面的实测证实了这个判断。

### 9.1 实测结论（build `26256634`，agent 本机实测，`runtime-load-pass`）

| 结论 | 级别 | 最小复现 |
| --- | --- | --- |
| 求解器节点在世界空间：`ChainGroup.getNodePosition` 是世界坐标，跑动时 `getNodePosition − getPrevNodePosition` ≈ 角色每帧位移 | `build-sensitive` | 跑动中读两者之差 |
| **匀速跑动不产生拖拽**：damping 只作用于相对角色自身运动的速度（若按世界速度阻尼，0.02 × 5 m/s 远大于重力 2，尾巴应被吹平，实测没有） | `build-sensitive`（由下两行的观察推断） | 见下一行的对照 |
| **关掉物理也一样**：尾巴组 `set_BlendRate(0)`（纯动画）跑同一路线，跑动中的形状和摆幅与开物理几乎相同。停下、转身时才有明显弯曲 | `build-sensitive` | 同一会话、同一路线，开 / 关各往返一次，逐帧记 13 节形状画侧视 / 俯视图 |
| **链每帧松弛到输入姿势**：站立时 spring 0 / 重力 10 的 setting 与基线形状完全相同（逐段长度、最大弯曲 67 mm 都一样，只有根部整体转一点）；重力倍率 ×0 与 ×10 尖端只差 5–8 cm；`set_GravityDirection` 把重力转向后方 ×3 只动 1.4 cm；双马尾同样 | `build-sensitive` | `changeSetting` 到零弹簧高重力的测试 setting，比较站立形状 |
| **输入姿势决定形状**：在回位之后把尾巴根绕角色右轴转 +40°，尾巴静止时就抬到水平（−40° 压到下方） | `build-sensitive` | 开发控制台里改一次根骨局部旋转 |

spring、重力只影响动态摆动，不决定静态形状。这和 v1.3.0 的现象（不回位时尾巴被拖到底）不矛盾：输入 = 上一帧结果时，松弛目标随之漂移。

已排除（`rejected`，用测试库 setting 逐个扫过）：`secondDamping` / `secondDampingSpeed`、`shockAbsorptionRate`（0 / 2 / 30）、
`coefOfExternalForces`（0 / 1）、`hardness`、`springCalcType`（Position / Rotation）以及一个未命名字段；
`via.motion.Chain.EnabledLocalCalculation` 为 false，各 FreezeRate 为 0 且跑动中不变；`app.CharacterChildControlForChain` 只在时间轴里控制 Blend / Enabled / Stabilize；
`MotionForceCoef` 不是回位来源。**结论：扫过的 chain setting 字段和 Chain 组件开关都不能产生世界运动拖拽，只能在输入姿势上做**
（没扫过的字段不排除，但没有线索）。

### 9.2 做法（`karin_replacer.lua`「motion follow」，只改脚本，PAK 不变）

- 时机：回位（pre UpdateScene）之后、chain 求解之前。
- 速度：角色根的世界水平速度，80 ms 平滑；单帧位移 > 1 m 或 dt > 0.1 s 视为瞬移、速度清零；单帧速度封顶 12 m/s。
- 目标偏转 = k·v（rad），朝速度反方向；在角色坐标系里分别限幅（向后 `max`、向前 `back`、侧向 `side`），经二阶弹簧（`hz`、`zeta`）跟随，弹簧状态本身也限幅（急停时回摆不进腿）。
- 转角按 `spread` 分到链的前几节：轴从第一节父骨的世界旋转换到局部，再沿静止旋转逐节传下去。链在这个输入上继续自己的动态。
- 出错时只停这个对象的运动跟随，回位照常；`physics` 关时不生效。选项 `motion_follow`（默认开）、`motion_strength`（0–2，乘 k 和三个限幅）立即生效。

| 链（`case-derived`） | 节（spread） | k rad/(m/s) | max | back | side | hz | zeta |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PicodraTech 尾巴（细分后前 4 节） | 0.4 / 0.25 / 0.2 / 0.15 | 0.09 | 0.7 | 0.15 | 0.45 | 1.0 | 0.6 |
| 双马尾、耳机线；Original 双马尾 | 前 3 节 0.5 / 0.3 / 0.2 | 0.06 | 0.4 | 0.1 | 0.3 | 1.2 | 0.6 |
| Original 尾巴 | 前 3 节 0.45 / 0.35 / 0.2 | 0.09 | 0.7 | 0.15 | 0.45 | 1.0 | 0.6 |

表里同时写两个模型的骨名，缺的跳过，所以同一份源码生成两份脚本。config 读取改为「与默认值同类型才接受」，以支持数值选项。

调参经过：原型第一次把 `back` 项符号写反（尾巴被往前推、卡在限幅上）；k 0.13 / zeta 0.35 时跑动尖端抬到根部以上、急停回摆到身体正下方 → 定稿 k 0.09 / zeta 0.6 + 状态限幅。

实测（同一路线往返，agent 本机，`runtime-load-pass`）：PicodraTech 跑动中尾巴尖相对根部的高度从 −450～−600 mm（直棍）→ 约 −200 mm；
Original −222 → −83 mm；侧面截图：跑动、冲刺时尾巴后飘近水平，双马尾略后飘，急停回摆停在身后。**用户手感未签收**（发行后待自测）。
发行：PicodraTech v1.7.2（PAK `168d80c8…` 与 v1.7.1 相同，lua `06234392…`）、Original v1.0.3（PAK `4fe56a2d…` 与 v1.0.1 相同，lua `aea8a880…`）；
PicodraTech 的发行脚本做过本机冒烟，Original 的发行脚本只比实测版多了速度封顶和 physics 条件两处（与 PicodraTech 相同）。
最小复现：选项 `motion_follow` 开 / 关各在同一路线往返一次，读尾巴尖在根坐标系里的高度（`q_follow.lua`）。

未测：骑乘 / 攀爬大型敌人、过场替身上的运动跟随、暂停菜单期间；Karin Party（随从）没有加运动跟随。

可迁移的经验：判断「链是否响应世界运动」，先做 `BlendRate 0` 对照——如果关掉物理跑动看起来一样，参数怎么调都没用，要改输入姿势。
其它 RE Engine 作的 chain2 是否同样如此，本目录未验证。
