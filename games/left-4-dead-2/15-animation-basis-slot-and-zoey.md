# 替换槽位、动画基准与 Zoey/TeenAngst

结论：**输出到哪个幸存者槽位，和用哪套动画基准，是两件独立的事。** Louis 模型可以照常覆盖
`survivor_manager.*`，同时使用 Zoey/TeenAngst 的动作族和比例校正基准。

本文只讲幸存者。Hunter、Witch 等感染者和其他非幸存者不走 Zoey 默认，用目标槽位自己的动画合同，
或同槽位已验证参考的合同（见 [Witch 案例](19-karin-y-witch-case-study.md)、
[Hunter 案例](20-karin-nyako-hunter-case-study.md)）。文中的 flags、序列数都是个案值。

## 1. 要分开记录的五项

不要用一个「目标角色」变量同时代表下面五件事：

| 项 | 决定什么 | 典型来源 |
| --- | --- | --- |
| 输出槽位 | VPK 覆盖路径、游戏内身份、语音和选择逻辑 | 当前游戏里实际生效的目标幸存者 |
| 槽位接口 | arms / HUD 路径、attachment、hitbox、物理、部分活动接口 | 目标槽位本身，以及成功的同槽位 Mod |
| 角色 bind / rest 骨架 | 静态骨长、头身比、肩宽、腿长、附件骨 | 同角色成熟 Mod 和用户源模型 |
| 主动画族 | idle、walk、run、aim、武器、gesture、IK 的动作来源 | 锁定的 include / 序列合同 |
| 比例校正基准 | `proportions` 自动播放时被减掉的 parent-local 平移基准 | 与主动画族匹配的一帧原生参考 SMD |

地面修正单独记成第六项测量值。它只属于比例目标帧里 Pelvis 的 local Z，与 Zoey 动画本身无关。

以 Louis 为例：

```text
输出槽位       = Louis / survivor_manager
槽位接口       = Louis 的 arms、HUD、attachment、hitbox、物理
角色 rest 骨架 = 动漫角色自己的 Source rest
主动画族       = Zoey / TeenAngst
校正基准       = 原生 TeenAngst 的 parent-local 平移
地面修正       = 当前模型鞋底实测值
```

这不是混搭出错，而是角色替换的正常分层。

## 2. 「用 Zoey 动画」包含两项

1. **Zoey/TeenAngst 的动作和序列族。** `anim_teenangst.mdl` 和 `gestures_TeenAngst.mdl` 提供主要的
   locomotion、idle、aim、武器、gesture 和 IK 动作。具体项目里可能还 include 了 Producer、通用 gestures
   或 Biker gestures 作兼容后备。后面多出的 include 不会自动改变主动画族，要结合 include 顺序、
   序列解析和校正帧来源判断。
2. **与动作族匹配的比例校正基准。** 公共 ValveBiped 骨的 parent-local 平移取原生 TeenAngst 的 rest
   （`TeenAngst.smd`，取值方式见 §7 第 4 步）；校正帧和目标帧都用自定义角色自己的 local 旋转。
   StudioMDL 在 frame 0 相减，得到只含平移的自动播放 delta，把 TeenAngst 动画的骨长基准接到
   角色自己的 rest 比例上。

两项要一致。只换 include 不换校正帧，或者校正帧换成 TeenAngst、主序列却仍用另一套不兼容的合同，
都是混合合同。

## 3. 常见误解

| 误解 | 实际 |
| --- | --- |
| 用 Zoey 动画就得替换 Zoey | 输出槽位仍可以是 Louis、Rochelle 或其他幸存者 |
| `$modelname` 要改成 `survivor_teenangst.mdl` | `$modelname` 由输出槽位决定 |
| 角色骨架要改成 Zoey 身材 | 自定义 bind / rest 保持同角色成熟比例 |
| 把 TeenAngst 平移直接写进最终 bind 骨架 | 这样会把角色拉成 Zoey 身材；TeenAngst 平移只用作被减掉的校正帧 |
| Zoey 会自动解决鞋底接地 | 地面修正是最终鞋几何与动画基准之间的独立测量 |
| Zoey 会带来 Louis 的 hitbox、arms、HUD、attachment 或 PHY | 这些仍来自输出槽位的接口 |
| QC 里出现 Biker / Producer include，主动画就不是 Zoey | 它们可能只是成功合同里的 gesture 或后备 |
| 动漫角色必须站成完全直膝 | Zoey 的 idle 本身就有自然屈膝和 foot IK |

## 4. 为什么动漫比例幸存者默认用 Zoey

本库的默认做法：动漫风格、动漫比例的幸存者，用 Zoey/TeenAngst 作主动画和校正基准；不要因为输出槽位是
Louis、Rochelle 就自动回退到 Manager / Biker / Producer 的 rest。这条默认不覆盖感染者和其他非幸存者。

这是本库从多个成功和失败案例里得出的工程选择，不是 Source 引擎对所有模型的定律。可以例外的情况：
新角色明确需要男性动作风格；或者另一动画族已有同类成熟 Mod、编译后二进制和游戏实机三方共同证明的
合同。例外时在报告里写清选择理由、参考文件哈希、include / 序列合同、编译结果和实机证据。

## 5. 校正帧的作用

定义：

- `T(b)`：比例目标帧中骨 `b` 的 parent-local transform；
- `C(b)`：校正帧中骨 `b` 的 parent-local transform；
- `g`：单独测得的 Pelvis 地面修正。

自定义角色与 TeenAngst 共有的接口骨：

```text
T.position(b) = custom_rest.position(b)
T.rotation(b) = custom_rest.rotation(b)

C.position(b) = teenangst_rest.position(b)
C.rotation(b) = custom_rest.rotation(b)

T.position(Pelvis).z += g
```

角色独有的附件骨：

```text
C(b) = T(b) = custom_rest(b)
```

StudioMDL 生成：

```text
D = subtract(T, C[frame 0])
```

运行时把 `D` 叠加到 TeenAngst 动画上。它修正的是动画的局部骨平移基准，不替换角色的 bind 骨架。
由于 `T.rotation == C.rotation`，编译后 `proportions` 的旋转 delta 应为 identity。

结果：动作来自 Zoey，身材仍是自定义角色。不限于 Zoey 的通用写法和注意事项（全部用 parent-local 值、
不用 normalize、地面修正只有一个所有者、帧数以序列合同为准）见
[source-fit 回归](18-source-fit-bind-procedural-regression.md) §4。

## 6. 序列、include 和 flags 不能跨项目照抄

「用 Zoey」不等于所有项目复制同一份 QC。

- `$declaresequence` 是有序的接口合同。不能从 include MDL 的序列名集合重新生成，也不能自动去重或排序。
- `$includemodel` 的路径、大小写和顺序按锁定的成功合同原样保留。
- `reference`、`proportions` 的 flags、是否 hidden、`delta` / `predelta` / `post` 语义，按该输出路径的成熟
  成功合同保留，并在编译后的 MDL 上复核。
- Karin_PT → Rochelle 的 `proportions` 编译 flags 为 `1052`；Riptide → Louis 的成功合同为 `12`。
  两者都以 Zoey 为主动画基准，但 flags 和声明表不能互换。

所以动画选择至少记两个来源：

```text
primary_animation_basis  = Zoey / TeenAngst
sequence_contract_source = <当前输出路径已验证的合同>
```

## 7. 流程

1. 锁定输出槽位的世界模型、arms、HUD 路径。
2. 锁定角色 rest 的证据，选 bind 路线：target-fit 网格才做逐骨的 bind 空间重定向；source-fit 骨架则把
   目标枢轴贴到源网格上，网格只做一个统一的相似变换。两条路线见
   [source-fit 回归](18-source-fit-bind-procedural-regression.md) §2。
3. 明确 `primary_animation_basis = Zoey / TeenAngst`。
4. 用哈希锁定原生 TeenAngst 动画 MDL / ANI，从编译后的 rest 解码校正平移；反编译出的参考 SMD 作交叉核对。
5. 从当前成功合同原样保留有序声明、重复项、include 和本地尾部序列结构。
6. 生成一帧校正帧：公共骨取 TeenAngst 平移，旋转取自定义角色。
7. 生成一帧目标帧：自定义 rest 的平移和旋转；只有 Pelvis 可以加上已测的地面修正。
8. StudioMDL 相减后，独立解析 MDL，核对 `proportions` 的旋转为 identity、平移与报告一致。
9. reference / rest 姿势和真实 idle 分开量化。reference 用来查腿链长度；idle 的自然屈膝属于动作表现。
10. 游戏内复测站立、行走、奔跑、蹲伏、受伤、持枪和 foot IK。
11. 有 light 模型本地序列时，严格参考比较作诊断，相对 bind 的运动比较作硬检查，两项分开记
    （见 [source-fit 回归](18-source-fit-bind-procedural-regression.md) §5）。

## 8. 报告字段与进实机前的检查

构建报告至少包含：

```json
{
  "output_slot": "<survivor/path>",
  "slot_interface_source": "<report/hash>",
  "rest_skeleton_source": "<report/hash>",
  "primary_animation_basis": "Zoey / TeenAngst",
  "corrective_source": {"path": "<native animation MDL or proven SMD>", "sha256": "<hash>"},
  "sequence_contract_source": "<report/hash>",
  "ordered_includes": [],
  "declaresequence": {"total": 0, "unique": 0, "duplicates": {}},
  "ground_offset": {"owner": "proportion-target Pelvis local Z", "value": 0}
}
```

进实机测试前要全部满足：

- 输出槽位没有被动画选择悄悄改掉。
- Zoey 方案的校正帧来自锁定的 TeenAngst 动画 rest，不是 Manager / Biker / Producer 的参考。
- 目标帧和校正帧的节点表、父链一致，各一帧（幸存者合同；感染者可能是多帧）。
- 公共骨平移分别来自自定义 rest 和 TeenAngst rest；角色独有骨在两帧里相同。
- 两帧旋转相同；编译后 `proportions` 的旋转 delta 为 identity。
- 有序 include、声明、去重后数量、重复明细和尾部序列 flags 与锁定合同一致。
- Calf / Foot / Toe 等 parent-local 链长没有被错误的校正帧压短。
- 地面修正只有一个所有者；bind 网格和骨架、Foot / Toe、attachment、物理、包围盒都没有被顺手移动。
- 目标帧平移逐轴等于自定义 parent-local rest，不用 `normalize(native_axis) * target_length` 去凑。
- light 模型相对 bind 的动画覆盖完整；严格参考比较因角色 bind 不同而为 false 时只作诊断，不据此交换左右。

## 9. 反面做法

- 按 Louis 槽位直接选 `Manager.smd` 校正帧和 Biker 主动画。
- 保留 TeenAngst include，却仍减 Manager 校正帧。
- 把 TeenAngst 平移写进最终 bind 骨架，角色被改成 Zoey 比例。
- 校正帧和目标帧的旋转不同，产生多余的旋转 delta。
- 把 include 的序列集合去重后重建 `$declaresequence`。
- 看到 idle 自然屈膝就继续调低 Pelvis，把动作姿势、腿链长度和鞋底接地混为一谈。
- 为了落地直接移动鞋网格、Foot / Toe 或包围盒。

Riptide → Louis 的定量反例见 [Riptide 案例](16-riptide-louis-case-study.md)。
