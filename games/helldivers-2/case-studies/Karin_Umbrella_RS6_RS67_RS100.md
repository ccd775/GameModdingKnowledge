# 案例：Karin Umbrella 替换 RS6 / RS67 / RS100（2026-08）

源模型：Karin Umbrella。目标：用同一个模型替换 RS6、RS67、RS100 三套的身体和头盔。
载体：身体用锁定的 DS42 完整 Unit，头盔用已验收的 RE2310 v5 只含头部的完整 Unit（见 [Karin Nyako RE2310](Karin_Nyako_RE2310.md)）。
项目目录 `HD2/Umbrella_Replace_RS6RS67RS100`。原文没有记录 Steam build 号；构建期间游戏基础 archive 有格式变化（§9）。
下文的载体 FileID、点数、误差、贴图面积都是个案值。

## 1. 版本轨迹

| 版本 | 改动 | 结果 |
| --- | --- | --- |
| v1 | 同一份几何分别写进三个目标各自的原生 Unit；源 `Shoulder` 投到 clavicle，`UpperArm` 投到 shoulder | 离线资源集合、几何计数、贴图闭包都能解析；左右肩端点闭合 `0` 和约 `5.96e-8 m`。用户实机截图（2026-08-08，`runtime-rejected`）：RS6 肩膀与大臂断开、双腿与胯断开；RS67、RS100 的身体、腿、尾巴等分件整体错位，比例 / 绑定全方位分离；RS100 头盔巨大且悬空 |
| v2 | 每个逻辑分件选一个完整载体，编译一次再完整克隆；`Shoulder` + `UpperArm` 折叠到一根游戏肩骨；下身归属改成 torso → hip → leg；头部刚性绑 `head`；按同槽替换沿用 v1 的私有 ID | 离线通过（`offline-accepted`），没有实机测试。冻结为几何 / 绑定基线 |
| v3 | Armor LUT splat 恢复：私有材质迁到原生 Armor LUT parent；10 个 `Piece.MaterialLut` 同 ID 覆盖；33 个可见 Unit 写 UV1 / UV2 | 离线通过（2026-08-08，`offline-accepted`）。没有部署，没有实机测试 |

转折点：

- v1 的三个目标用的是同一份 RawMesh，离线看几何完全一样，实机却各错各的。差分定位到：三个目标各自保留了不同的 `TransformInfo`、
  `BoneInfo` 和逆 bind（§2）。
- 肩部端点闭合已经到 `1e-8 m` 级，实机仍断：端点闭合只说明选定的父子端点闭合，不说明源 / 目标肩部骨的语义数量、Torso / Arm 驱动、
  完整 Unit 的 bind 或外部动画约定正确。
- RS100 头盔巨大悬空和 RS67 / RS100 全身分离是同一个根因，不是头盔模型尺寸问题（§6）。

## 2. v1 被拒：几何相同不等于运行时相同

v1 隐含的闸门是错的：

```text
各目标 RawMesh payload 相同  =>  运行时变换 / bind 相同      （错误）
```

运行时结果由四样东西共同决定：

```text
运行时结果 = 网格局部空间里的 RawMesh
          + MeshInfo / TransformInfo
          + BoneInfo / 局部骨调色板 / 逆 bind
          + 外部动画骨架
```

其中任何一项换了来源，几何字节完全相同也可能整体缩放、悬空或沿分件爆开。多目标共用同一份几何时，要检查完整 Unit 的约定。

## 3. 多目标替换：每个分件编译一次，再克隆完整 Unit

v2 为七个逻辑分件各选一个完整载体：torso、left_arm、right_arm、hip、left_leg、right_leg 用锁定的 DS42 完整 Unit；
helmet 用 RE2310 v5 只含头部的完整 Unit。每个分件只跑一次 AQ 网格编译：

1. 加载完整载体 Unit。
2. 锁定 TransformInfo 和核心 BoneInfo / 逆 bind 签名。
3. 替换每个正渲染 LOD 的 RawMesh。
4. 保存并重新加载载体 Unit。
5. 证明 bind / header 签名保持不变。
6. 把序列化后完整的 Toc / GPU / Stream payload 克隆到每个目标 FileID。

克隆只改 entry 的 FileID，不把新生成的 RawMesh 再编进目标原生容器。最终同一分件各目标的完整 Unit payload 必须逐字节相同。

这是「各目标外观和绑定应完全一致」时的方案，不是说所有项目都要共用一个载体。Slim / Stocky 或某个槽位确实需要不同的动画 / 骨调色板约定时，
按体型用不同的完整载体。不能接受的是中间状态：共享一份几何，却没有证据地混用多个目标的 bind。本案身体和头盔用不同载体，
说明载体按逻辑分件决定，不必把全身塞进同一条来源链。

## 4. 肩部的四层约定

本案在 RE2310 / DS42 方法的基础上，补上了「源两根肩部骨折叠到目标一根肩骨」的处理。

### 4.1 轮廓和面归属先行

- 保留源当前形态键混合里的肩帽、肩胛、腋下和近端上臂轮廓。
- 先按源权重语义选出 shoulder / UpperArm 候选面，再把面心转到参考阈值所在的游戏空间，分 Torso / Arm。
- 每个源面恰好归一个分件；缝边复制源顶点，不移动顶点去「补肩峰」。
- 上背绳带、颈饰等附件保持自己的拓扑和归属，不能被宽松的手臂包络吞进 Arm。

局部抬肩峰、外扩肩帽、缩放上臂只能暂时改变静态剪影，修不了 bind、面归属或动态接缝。

### 4.2 先比较源骨语义数和载体关节语义数

Umbrella 源骨架一侧有 `Shoulder` 和 `UpperArm` 两组权重，DS42 载体在这里主要只有一个 `l_shoulder` / `r_shoulder` 关节。v2 折叠为：

```text
Shoulder.L + UpperArm.L -> l_shoulder
Shoulder.R + UpperArm.R -> r_shoulder
```

这不是能直接搬到别的参考上的骨名表。只有目标完整载体的实际骨调色板、父子链和已验证的参考都证明「两个源语义应由一个目标关节驱动」时才折叠。
目标 Torso / Arm 没有这根公共骨时，按实际 Unit / LOD 骨调色板交集选 clavicle、chest 或按体型拆分（见 [DR03](Karin_DR03_CM10_EX00.md)），不要硬套 `shoulder`。

### 4.3 折叠后的肩部变换锚在真实上臂段，保留载体 roll

`Shoulder` 和 `UpperArm` 合并到一根游戏肩骨时，几何校正以源 `UpperArm` 为起点、`LowerArm` 为子骨，不拿较短的装饰 / 肩带 `Shoulder` 段当肱骨长度：

```text
u = normalize(source LowerArm origin - source UpperArm origin)
v = normalize(target elbow origin - target shoulder origin)

R_base  = R_target_shoulder * C_source_to_game * inverse(R_source_upperarm)
R_close = shortest_arc(normalize(R_base * u), v)
L       = R_close * R_base * axial_scale_along(u)
t       = target_shoulder_origin - L * source_upperarm_origin
```

`R_base` 保留 DS42 肩部完整坐标系的 roll；`R_close` 只补上闭合真实父子轴所需的最小摆动。这样既不丢载体已验证的肩袖方向，
也不会因为源骨的显示轴和真实 `UpperArm -> LowerArm` 链不一致留下端点误差。

肩和肘不要无条件用同一个算法：本案肩部用「载体完整坐标系 + 最小闭合摆动」，肘和腿这些宽几何用父子最短弧旋转，
避免不镜像的原始 roll 让左右袖子反向扭转。

左右两侧用同一个有符号语义基。镜像由源骨架本身和完整三维闸门证明，不要再人工给右侧乘一个相反符号。

### 4.4 Torso / Arm 缝边：同位置、同完整权重行

中立姿态共点只证明 `p_left(0) == p_right(0)`，两侧权重不同，动作中照样分开。固定源顶点对应后，同时要求：

- 两侧中立位置在序列化精度下相同。
- 两侧完整权重行相同，不只是主导骨相同。
- 这些权重骨在两侧完整载体的所有正 LOD 骨调色板里都存在。
- 在 shoulder / elbow 有相对运动的差分姿态里，用固定的对应集合算摆姿后的缝；不要在摆姿后重新最近点配对。

v2 左右肩段端点闭合误差约 `2.98e-8 m` 和 `8.94e-8 m`，Torso / Arm 共享位置和权重误差都是 0。这些是离线数值，不是游戏内通过的证据。

本模型肩口是开放、多组件的衣物，v2 的共享点不是单闭环：左、右固定对应点分别 209、212 个，候选报告里 `closed_matching_boundary_loops` 和
`boundary_edges_match_by_source_vertex` 都是 false。开放拓扑本身不该判死，但边集合不一致说明 v2 还缺最终序列化后的差分姿态缝证据，
不能只凭位置 / 权重误差为 0 就说肩部实机通过。

## 5. 骨盆：不要从 Torso 直接跨到 Leg

v1 的胯腿断开也暴露了分件图的错误。v2 把下身归属改成 `torso -> hip -> left_leg / right_leg`，Torso 与 Leg 直接相连算硬失败。共享顶点按接口分别统一：

- torso / hip：用双方载体都支持的躯干骨。
- hip / leg：hips 与同侧 thigh 受控混合。
- 左右胯中央的共享点：hips。

本案统一了 750 个骨盆共享源顶点，最大权重误差从 `1.0` 降到 `0.0`；torso / leg 直接共享点为 0。切分高度和具体骨名属于本模型和载体；
通用约定是接口图连续、双方骨调色板都能表达、位置和完整权重行一致、不允许跨层直连。

## 6. 头盔巨大悬空：先查载体，不先缩模型

RS100 头盔巨大悬空和 RS67 / RS100 全身分离同源：目标原生 Unit 的网格 / bind 容器与写入的几何不兼容。v2 把整个头部刚性绑到 `head`，
只编进 RE2310 v5 的头部载体，再把完整 Unit 克隆到三个头盔目标。

遇到类似症状，先比较最终 Unit 的 `MeshInfo` 变换、`TransformInfo`、`BoneInfo`、逆 bind 和头部锚点。直接在 Blender 里缩小 / 下移头盔，
可能只让一个目标暂时对齐，另外两个目标或动画姿态反而更糟。

## 7. 私有 ID 和版本身份

### 7.1 同槽替换时沿用私有 ID 的例外

v2 沿用了 v1 的 1 个私有 Material 和 11 个私有 TextureMap ID，前提是它被打包成已诊断错误版 `patch_3` 的原位替换，并明确禁止两版共存。打包闸门：

1. 已安装的 `patch_3` 三件套哈希与被拒的 v1 完全相同。
2. 碰撞扫描只排除这一个将被替换的三件套。
3. 扫描其余所有已部署 patch 的同类型完整 ID、任意类型完整 ID、high32 和目标 Unit ID。
4. ZIP 仍用同一组三个成员名，部署方式是替换，不是共存。

旧版可能残留在别的 index、需要两版共存、或已安装槽位的哈希已经变了，就必须生成全新命名空间重新编译。「同一个 mod 的更新」不是可以忽略 ID 冲突的普遍理由。

v1 和 v2 的 `.stream` 恰好完全相同，TOC 和 GPU 不同。版本身份要绑定完整三件套，不能只看 patch index、修改时间或其中一个文件。

### 7.2 已安装位置会变

已安装的 v2 后来被 Mod Manager 重排到 `patch_2`，不在包名里的 `patch_3` 了；当前已安装的 `patch_3` 属于另一个补丁。
v3 只能先用 Mod Manager 停用 / 卸载精确的 v2 再安装，不能把包里的 `patch_3` 手工覆盖到当前的 `patch_3` 上。

## 8. v3：Armor LUT splat 恢复

v2 的几何和绑定不变，但私有材质仍用 Advanced parent，33 个可见 Unit 的 UV1 / UV2 全是 0。v3 分三块独立处理（机制见
[材质、UV 与命名空间](../04_Materials_Textures_Namespace.md)）：

1. 私有 Material 迁到原生 Armor LUT parent `0xf5ebd93181fdf00c`，完整保留 `11 textures / 25 variables` 的接口和 binding 顺序。
2. 从当前 armor-set 快照枚举 RS6 / RS67 / RS100 的 armor 和 helmet 的全部 Piece，给 10 个只属于这六个 kit 的 `Piece.MaterialLut` 加同 ID 的中性覆盖。
3. 在 33 个可见 Unit、132 个 mesh、2,730,732 个被引用顶点上写明确的 UV：UV0 保持 atlas；UV1 用跨 Unit / LOD 连续的全局绑定姿态斜投影；UV2 逐字节复制 UV0。

复制正确的 Armor LUT parent 不能证明 splat 生效，因为 Piece 会在生成时覆盖静态 MaterialLut；反过来，只覆盖运行时 LUT 而 UV1 / UV2 全是 0，
覆盖层也没有有效坐标。最终闸门要同时覆盖 Material 接口、Piece 归属、运行时 LUT 内容、UV 语义和部署环境里的资源提供者。

v3 相对 v2 的差分限定为：1 个私有 Material、11 个私有静态 TextureMap、10 个运行时 LUT TextureMap、33 个可见 Unit 的 UV GPU 字节。
71 个 Unit 的主 payload / stream、38 个隐藏用 Unit 的 GPU 和其他资源都不变。贴图面积基础层 8,980,461、含全部 mip 9,177,695，都低于 4096 × 4096 上限。

## 9. 冻结载体，不静默跟随游戏更新

构建期间，游戏当前的基础 archive 已经变成 DSAR，旧目标 archive 名也变了。v2 没有把解析失败的当前游戏文件临时拿来当载体，
继续用哈希锁定、能解析的 DS42 / RE2310 载体。

游戏更新后 parser、archive 根目录或目标身份变了，先建立新格式的证据，再显式升级载体来源。不要因为「当前文件更新了」就静默替换已证明的
TransformInfo / BoneInfo 来源，否则格式变化和绑定变化混在同一次修复里，出了问题分不清。这个 DSAR 观察没有独立格式报告，只算本案观察。

## 10. 被否定的做法

| 做法 | 后果 |
| --- | --- |
| 同一份 RawMesh 分别编进不同目标的原生 Unit | 各目标保留不同的变换 / bind，整体比例、分件和头盔错位 |
| 只比较顶点数、bounds 或中立姿态 | 查不出外部骨架约定和动态缝的不一致 |
| `Shoulder` 和 `UpperArm` 随意映到两根目标骨 | 可能出现双关节、段长错误或 Torso / Arm 不同驱动 |
| 端点闭合为 0 就宣布肩部通过 | 端点闭合不覆盖语义折叠、分件缝、完整 Unit bind 和外部动画约定 |
| 折叠后以源 `Shoulder` 小段作肱骨锚点 | 实际 `UpperArm -> LowerArm` 端点闭合不了 |
| 肩部只做最短弧、丢掉载体坐标系 | 链轴闭合了，但丢了已验证的 roll 和肩袖方向 |
| 中立姿态缝边共点就验收 | 完整权重行不同，举臂时分开 |
| Torso 直接切到左右 Leg | 胯部没有连续的归属 / 骨调色板过渡，容易出现环状裂缝 |
| 看到巨大头盔先手工缩放 | 掩盖 Unit 容器 / bind 的根因，只对个别目标或姿态碰巧有效 |
| 复用旧私有 ID 又让旧版共存 | 加载顺序决定用谁的材质或贴图 |
| 游戏更新后没证据就换参考 archive | 格式变化和绑定变化混在一次修复里，来源说不清 |

## 11. 未解决 / 未检查

- v2、v3 都没有实机测试；v3 没有部署，splat 效果没有任何游戏内证据。
- v2 的肩缝缺最终序列化后的差分姿态证据（边集合不一致），肩部不能算实机通过。
