# 物理（RFlaps）

蝙蝠侠的皮肤骨架里没有能用的动态骨，次级物理全部借哈莉 DLC 皮肤的 RFlaps rig（混合骨架，[技术合同](TECHNICAL_CONTRACTS.md) §6）。
偏移、类名是 Steam build 13250859 上从 `Engine.upk` 读出的（`build-sensitive`）；调参数值是 `case-derived`（PicodraTech / WatchCat）。

## 1. 数据结构

- RFlaps 是 Rocksteady 自研的骨骼次级物理：`RFlapsAsset_0` 是布娃娃 PhysicsAsset 的子对象，类有 `RFlaps_BodySetup` 和
  `RFlaps_ConstraintSetup{Spring, Distance, Anim, AnimBlend, Collision, Cone}`。每个 body 对应一根骨，带若干粒子；粒子位置存在**骨骼局部坐标**里，
  约束按「骨名.粒子名」连接。所以把一条链整条刚性挪到新位置时链长保持原样，物理行为也基本保持。
- **Anim 约束**把粒子拉向一根帧骨（`ConstraintFrameBoneName`）的动画姿势；`ConstraintRadius` 默认 0 = 钉死。按 v0.5.3 耳朵和 v1.2.5 运动跟随的表现，
  半径相当于粒子相对目标的硬上限（推断，与两次实机表现一致）；Spring 是一直起作用还是只在超出半径后起作用，没有确认（`hypothesis`）。
- 属性偏移（`build-sensitive`，`scripts/rflaps.py` 读、`upkcli setprops` 写，只改值不改结构）：

  | 类 | 偏移 → 属性 |
  | --- | --- |
  | 粒子 | 0x08 Position、0x14 Radius、0x18 LinearDamping、0x1C QuadraticDamping、0x20 GravityEffectMultiplier |
  | Anim | 0x70 ConstrainedParticle、0x80 ConstraintFrameBoneName、0x88 ConstraintRadius、0x8C ConstraintOffset、0x98 Spring、0x9C Damping |
  | Spring | 0x90 SpringStrength、0x94 SpringLinearDamping、0x98 SpringQuadraticDamping、0x9C / 0xA0 Min / MaxLength、0xA4 ParticleMassBias、0xA8 flags |
  | Distance | 0x90 / 0x94 Min / MaxDistance、0x98 ParticleMassBias、0x9C flags（bit0 含半径、1 启用 min、2 启用 max、3 / 4 手动 min / max） |
  | Collision | 0x88 起 BoneNames[]、Friction、Restitution |
  | Body | 0x54 ConstraintSolverIterationCount、0x64 SpringStrengthForDistanceConstraint |

- 类里没有「世界空间 / 惯性 / 速度比例」一类的属性，也没有瞬移重置接口（APEX 布料有 `ForceApexClothingTeleportAndReset`），有地面平面碰撞。
  这些曾被当作「组件空间模拟」的证据，被实机探针推翻（§5）。

## 2. 哈莉的 rig（供体）

- 139 个 body、137 个弹簧约束、121 个碰撞约束（对比：猫女 43 个 body，刘海 12 节、鞭子 36 节；Batgirl 7 个，马尾 4 节）。
- 裙摆：16 条 5 节辐射链（`bone_skirt_row_*`，`Flappy_Skirt` 的子骨），每节一个粒子，Anim 约束到上一节的骨，半径 5–8 cm、弹簧 100–500，相邻链之间有横向
  Spring / Distance。辫子：`Bip01_*_Hair_02` + `Hair_Center` + 4 根无顶点的短骨（04 / 06 / 08 / 10），没有长链。另有刘海 `Flappy_Fringe_L/R`、手腕蝴蝶结、
  胸前环、靴带、胸部 jiggle（`Bip01_*_Breast` → `Flappy_*_Breast` / `_Corset`）、领子 jiggle（`Flappy_L/R/Bk_Collar_001`）、背后两节 flap。
- 碰撞体是哈莉布娃娃的胶囊（大腿半径 10.7–11.5 cm）；布娃娃没有 Spine1，Neck body 挪到了 Spine3（[技术合同](TECHNICAL_CONTRACTS.md) §6）。
- v0.5 起的分配：双马尾 ← 辫子 rig，侧发 ← `Fringe` 03–05，刘海 ← `Fringe` 01 / 02，外套下摆 / 裙子 ← 裙链，狐尾 ← 裙后中链，背后蝴蝶结 ← 背后 flap，
  右小腿飘带 ← 右靴带，狐耳 ← 胸部 jiggle。v0.5 实机（agent）：被围殴时双马尾明显甩动，物理在跑。

## 3. 狐耳与胸部的 jiggle

- **狐耳（v0.5.2 → v0.5.3，`runtime-confirmed`：用户确认 v0.5.3 的耳朵）**：耳朵原来全绑 `Bip01_Head`，是刚性的。改用哈莉的胸部 jiggle（跟随姿态的
  RFlaps 弹簧，正好是 Q 弹的手感；头上的链已被头发占用，靴带是自由下垂的，不适合竖着的耳朵）。UE3 局部 → Blender 局部的映射是 diag(1, −1, 1)（残差 9e-6）。
  v0.5.2 实机两个问题：
  1. 转头时耳朵不转、低头时耳朵保持躯干方向：哈莉的 AnimTree 在 `Bip01_*_Breast` 上有 `RSkelControl_PositionConstraint`（源骨 Spine2 15、Spine3 50、锁骨 35，
     位置 + 旋转），把 rig 根钉在胸口上——在骨架里改父骨等于没改。修法：把两个 control list 里的骨名改成网格里不存在的 `Flappy_L/R_Breast_OS`
     （哈莉自己的 AnimTree 就列着不存在的骨，说明可以容忍），控制不再绑定。
  2. rig 装反了：硬锚点 P2（半径 0）在乳房上方 12 cm，P1 是下面的质量点。v0.5.3 翻过来，P2 落在耳根；身体骨架里的 rig 留在胸口，否则哈莉身体的
     乳房顶点被带走，会改变 Karin 胸颈的权重来源。
  `patch_ear_rig.py`：P1 和闲置 `_Corset` 的 P0 约束对调（P1 原来只有 0.5 cm 半径、没有弹簧），P0 / P1 半径 3 cm、弹簧 100、阻尼 5（最大倾斜约 14°），
  粒子 LinearDamping 10 → 1、QuadraticDamping 0.5 → 0、重力 0（低头不耷拉、跑动时不被拖到最大偏角）。
- **胸部（v1.2 / v1.1 起，`runtime-load-pass`，没有单独评价）**：用领子 jiggle（`Flappy_L/R_Collar_001`，挂在各自的 `_Prnt` 下）：铰链的两个距离约束改指 P1
  变成球关节；质量点 P0 放在 10 cm 深处；Anim 半径 2 / 弹簧 100 / 阻尼 5；杠杆弹簧 600 / 20 / 2；重力 0.5、LinearDamping 3；肩部的排斥粒子 P5 挪到 rig 后面、
  用自己的父帧；右侧 rig 钉到自己的 `_Prnt`（哈莉的三个领子都用左边那个）；断开后领的耦合。

## 4. 双马尾与狐尾

- **PicodraTech v1.0**：双马尾只有辫子 rig 的两个 body（`Hair_02` + `Center`），整束一起甩；`Center` 的 P0 重力 1、只有到无顶点短骨的弹簧，直直垂进后背。
- **v1.1 / WatchCat v1.0（`patch_twintail.py`，agent 实机 2026-12-14：保持造型）**：`Center` 到 `Hair_04 / 06 / 08` 的弹簧改接到 `Hair_02` 钉在动画姿势上的
  P1 / P2 / P3，组成三脚架，按静止距离把 `Center` 的 P0 撑在建模的位置附近（弹簧 300 / 25 / 25，重力 0.25）。纯 FName 改动，结构不变。
- **v1.2 / v1.1 起的 10 节链**（`scripts/bl/chains.py` 摆骨、`scripts/patch_chains.py` 改约束）：外套只留 9 条裙链，空出的裙链两两接成 10 节（A1..A5 + B1..B5），
  逐节摆到 Karin 的发束 / 尾巴关节上（骨 k 在关节 k，UE3 局部 −Z 沿 k → k+1；粒子偏移 (0, 0, −L_k)）：
  - A1 的 Anim 帧骨改成 `Bip01_Head`（双马尾）/ `Bip01_Pelvis`（狐尾）；
  - B1 变成 A5 的普通子 body：姿态原点和距离约束从 B1 自己钉住的 P1 改到 A5 的梢部粒子；骨架里 B1 的父骨改成 A5（**头和身体两个网格都要改**，§6）；
  - 空出的链与其他链之间的每个 Spring / Distance 都断开：远端改接到同一条链的相邻粒子上；
  - 碰撞骨按链分配：双马尾上半段 Spine3 / Spine2 / 上臂 / 锁骨，下半段 Spine / 骨盆 / 大腿 / 前臂；狐尾是骨盆、Spine、大腿、小腿；
  - 每节的 Anim 半径按段长的比例从根到梢线性插值，弹簧按几何级数从根到梢变软，阻尼线性插值（`TUNE`，§7）。
  agent 实机（2026-12-15）：站立自然下垂，跑动 / 侧移时逐节弯曲，下落时散开。
- 小部件（袖子、腰带飘带等）没有物理：哈莉剩下的空闲 rig 不够分。

## 5. 运动跟随：RFlaps 在世界空间模拟

- 症状（用户，v1.2.3）：物理只随角色自己的动作动，跑动、飞行不产生惯性。
- 离线推断（`rejected`）：类里没有世界空间 / 惯性属性、没有瞬移重置、有地面平面碰撞，猫女刘海是 LinearDamping 20 + 1–4 cm 硬半径 → 「大概在组件空间模拟，
  游戏限制」。如果真是这样，就要在 RFlaps 之前用 AnimTree 的 `SkelControlTrail`（Engine 里有 `TrailRelaxation`、`FakeVelocity`、`bActorSpaceFakeVel`）
  人为加拖尾，这需要往包里加新对象、改 AnimTree 的控制列表。
- **探针**（单变量、极端值）：在无披风成品包上 `patch_chains --tune`，双马尾 / 狐尾弹簧 0、半径 10 倍段长、重力 1、LinearDamping 4。agent 实机（2026-12-16）：
  起跑时双马尾被甩到身后侧约 60–70° 并在跑动中保持，滑翔时顺着身体流向脚 → **世界空间模拟**（`runtime-load-pass`；这是引擎行为，按本 build 记为
  `build-sensitive`）。
- 真正原因：我们每节的 Anim 半径只有段长的 0.12–0.32 倍（梢部最多偏约 5 cm），再加每节 P0 都有弹簧拉回动画姿势，把惯性吃掉了。哈莉自己的发梢 P0 没有
  Anim 约束，是自由摆。v0.5.3 的耳朵 rig 其实已经按世界空间阻力调过（降 LinearDamping 防止跑动时被拖到最大偏角），只是当时没有据此下结论。
- 修法（`TUNE` 第 4 轮 = 游戏里测过的候选 A）：放宽梢部半径（双马尾 1.2 L、狐尾 0.8 L），给粒子加 LinearDamping 2（世界空间里的空气阻力，跑动 / 飞行时拖尾），
  双马尾重力降到 0.35 抵消放宽后的下垂。agent 实机：站立保持造型，横移跑时双马尾向后甩约 45°，停下回位，滑翔时沿腿向后飘，无穿插 / 破面。
  更强的候选 B 没有测。手感未经用户签收。

## 6. 狐尾折叠：调参无效的那一轮

- 症状（用户，PT v1.2.1 / WatchCat v1.1）：站立、蹲伏、滑翔时狐尾折到身体下方和前面，而不是保持造型。
- v1.2.2 的诊断（`rejected`）：Anim 半径是每节的硬上限，r/L = 0.08–0.20 让每节相对上一节偏 5–11°，10 节累计约 80°。调到 0.025–0.06（每节 1.4–3.4°，累计约 25°）、
  弹簧 400 → 150 后，用户实机仍看到同样的折叠。
- 真正原因：身体网格的 B1 父骨没改，静止姿势里狐尾后半段偏 63–96 cm（[技术合同](TECHNICAL_CONTRACTS.md) §8）。与物理无关。
- 教训：**症状在一轮明显的调参后原样不变，就去查绑定 / 骨架**；比较成品包里各网格的骨架，不只看 Blender 里的骨架。调硬的数值在 v1.2.4 放回去了。

## 7. 调参轮次（`case-derived`）

r = Anim 半径 / 段长（根 → 梢，线性），k = Anim 弹簧（根 → 梢，几何级数），d = Anim 阻尼，g = 重力倍数，pd = 粒子 LinearDamping / QuadraticDamping
（哈莉的裙链 1 / 1，她的头发 0.5–1.5）。粒子半径：双马尾 2.5 cm、狐尾 5 cm。

| 链 | 轮 | 版本 | r | k | d | g | pd | 结果 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 双马尾 | 1 | v1.2 开发中 | 0.10–0.35 | 350 → 90 | — | 0.12 | — | agent：蹲在边缘时向后伸直 |
| 双马尾 | 2 | v1.2 开发中 | 0.20–0.80 | 220 → 25 | — | 0.6 | — | agent：站立正常，蹲边缘时仍向后伸直（见 §8） |
| 双马尾 | 3 | PT v1.2–v1.2.1 / WC v1.1 | 0.10–0.30 | 200 → 8 | 6 → 2 | 0.6 | 1 / 1 | 用户反馈偏硬、不够柔软 |
| 双马尾 | 3' | PT v1.2.2–v1.2.4 / WC v1.1.1–v1.1.3 | 0.12–0.32 | 120 → 5 | 3 → 1 | 0.5 | 0.5 / 0.3 | 用户确认修好；之后报告没有运动跟随 |
| 双马尾 | 4 | PT v1.2.5 / WC v1.1.4 | 0.15–1.2 | 120 → 6 | 2 → 0.5 | 0.35 | 2 / 0.3 | agent：跑动拖尾约 45°、停下回位、滑翔顺身 |
| 狐尾 | 1 | PT v1.2–v1.2.1 / WC v1.1 | 0.08–0.20 | 120 → 12 | 5 → 2 | — | 1 / 1 | 用户报告折到身下（真因是骨架，§6） |
| 狐尾 | 2 | PT v1.2.2–v1.2.3 / WC v1.1.1–v1.1.2 | 0.025–0.06 | 400 → 150 | 8 → 5 | — | 1 / 1 | v1.2.2 仍折叠；v1.2.3 修好骨架后用户反馈偏硬 |
| 狐尾 | 3 | PT v1.2.4 / WC v1.1.3 | 0.08–0.20 | 120 → 12 | 5 → 2 | — | 1 / 1 | 没有单独评价 |
| 狐尾 | 4 | PT v1.2.5 / WC v1.1.4 | 0.10–0.8 | 120 → 12 | 4 → 1 | 0 | 2 / 0.5 | agent：滑翔沿腿后飘、无穿插 |

狐尾第 4 轮的重力 0 来自 VRM 里尾巴的设置（前几轮的值记录里没写，表中记为 —）。调参只改 `patch_chains.py` 的 `TUNE`，对成品包 `--tune` 原地生效；改完和上一版逐项对比 RFlaps，变的只应是这些数值
（v1.2.2：20 个双马尾粒子、30 个链 Anim 约束）。

## 8. 边缘风与其它观察

- **蹲在高处边缘时双马尾向后飘起**：第 1、2 轮先后归因于弹簧太硬、Anim 目标跟着头的姿势；之后每一组参数下都一样，蝙蝠侠的披风在同一处也被吹起，
  记为游戏的边缘风，与参数无关（`hypothesis`，没有找到对应的属性去证实）。由此引出的「Anim 目标读的是动画姿势、不是模拟后的父骨」也只是推断。
- v0.5 系列「站立时大腿穿出裙片、袜口锯齿」不是物理问题，是皮肤材质的顶点色位移（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §1）。
- 狐尾上的蝴蝶结（PicodraTech）原来绑在哈莉背后的自由 flap 上，滑翔时 flap 翻转，把离它 25 cm 以上的蝴蝶结拖离狐尾 → 拉伸破面；v1.2.2 改绑狐尾链后用户确认好了。
- 没测：过场切镜头时链会不会弹一下（RFlaps 没有瞬移重置接口）、水中、骑车 / 驾驶蝙蝠车、长时间游玩的稳定性。
