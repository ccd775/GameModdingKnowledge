# 附件、procedural 骨与物理

本文讲头发、耳朵、尾巴、衣摆这类附件的 procedural 骨，以及布娃娃碰撞壳（PHY）。权重上限等引擎行为来自
本项目验证过的 L4D2 v48/v49 MDL 路径；文中 Karin 的骨数、节点数都是 `case-derived`，换角色要重新算。

问题同时牵涉 mesh bind、比例、light 动画或折叠链长刺时，先读
[Source-fit bind、动画接入与 procedural 回归排障](18-source-fit-bind-procedural-regression.md)。
按症状定位见 [排障手册](09-debugging-playbook.md) §4、§8。

## 1. 三套运动系统分开处理

| 系统 | 用途 | 数据来源 |
| --- | --- | --- |
| 普通骨骼蒙皮 | 身体和刚性附件跟着动画走 | Blend 权重与 ValveBiped 动画接口 |
| procedural / jiggle | 头发、耳朵、尾巴、衣摆的二次运动 | VRM spring 的意图、成熟参考 mod、`$jigglebone` / VRD |
| 布娃娃物理（ragdoll） | 死亡或物理状态下的碰撞壳（hull） | 原生 survivor 的 physics 接口与定制 PHY |

VRM spring 的参数直接抄成 Source 数值，通常不对；布娃娃碰撞壳也不能当附件碰撞用。

## 2. 辅助骨要有引用才留得下来

StudioMDL 会裁掉没被网格、动画、附件或 procedural 规则引用的骨。只在 QC 里写 `$jigglebone` 不一定够：
辅助骨的权重或 procedural 定义一旦缺失，编译后骨数就会下降，整段附件链可能失效。

每根自定义骨记下：父骨、有权重的顶点数、最大权重与总权重、是否出现在 jiggle / VRD / attachment / hitbox /
physics 中、最终保留的理由。

编译前后比较：

- 预期骨清单与最终骨清单，以及父子关系；
- JiggleRule 与 QuatInterp 的数量；
- VRD 规则是否命中正确的骨；
- bind 姿势下的骨端点误差；
- 动画姿势下附件根部是否连续。

Karin PT 最终 126 骨，其中 61 根 JiggleRule、6 根 QuatInterp。一个 120 骨的候选是回归：6 根辅助骨被裁掉了。
数字不通用；要比的是「预期的辅助骨集合」，编译成功不算数。

## 3. 从 VRM spring 换算参数

先原样保存源意图：spring group、joint 顺序、center、stiffness、drag、gravity、hit radius、collider group 和 offset。

再按链的类别分参数档：

- 短耳朵、发饰：高刚度、小角度；
- 长发束：中刚度、中阻尼，沿链逐段递减；
- 尾巴：角度可以大，但要限制根部；
- 衣摆：限制横向穿体，必要时减少自由度。

每个参数档记下数值从哪来、限幅多少。先在 HLMV 里用 idle 和运动序列查爆炸、翻转和停不下来的摆动，再进游戏。

## 4. 折叠 spring 链：先定铰链

源链：

```text
A(static anchor) -> D0(first dynamic) -> D1 -> ... -> Dn
```

骨数预算不够、要折成 `A' -> D'` 时，`D'` 的代表骨必须是 VRM 审计确认的 `D0`：通常 `path_position=0`，
并且是 `A` 的直接子骨。`D1..Dn` 的权重可以并进来，但不能因为远端某根骨带权顶点更多，就让它当首个动态枢轴。

两个长度要分清：

```text
d_hinge  = length(head(D0) - head(A))
L_jiggle = length(tail(D0) - head(D0))
```

`d_hinge` 决定网格绕哪里转，`L_jiggle` 是 Source 求解器模拟的长度。`$jigglebone` 的 length、mass、stiffness、
damping、angle 都搬不动错误的 bind 枢轴。所以调参顺序固定为：

父骨 / 代表骨 / 枢轴 / 权重 / 轴向 → length → mass / stiffness / damping / angle → 运行时碰撞。

没有显式静态锚点时，保留或新建 spring root 的非动态父控制骨。骨预算内凑不出安全的铰链，就明确改为静态
（这条链不做物理）：这比在错误枢轴上保留物理好。

## 5. 用 CPU 蒙皮探针找因果

运行时出现发根细条、长发主体离开头部或附件长刺时，可以对编译后的 bind 做角度探针。对骨 `j`：

```text
S_j    = G_j_pose * inverse(G_j_bind)
v_pose = sum_j weight_j * S_j * v_bind
```

在动态骨的 local 轴上施加声明角度上限的正、负旋转，至少统计：

- 锚骨与动态骨共同加权的接缝边：`length_pose / length_bind` 的 P99 和最大值；
- 根区动态顶点相对 bind 的最大位移和分位位移；
- 三角形的绝对边长、绝对变化量和新增退化面；
- 父骨到动态骨这一段与源 path-0 段的长度比；
- 带权点到枢轴的半径（bind 与 pose 各算一次）。

长度接近零的微小边会把比率放大，所以同时报绝对长度和绝对变化；微边只作诊断，不作闸门。

只换枢轴的对照实验：把枢轴改到 `D0`，权重、旋转和角度都不变。畸变骤降，主因就是枢轴而不是参数；
不降，再查权重梯度、旋转轴、父链和双重 bind 变换。

几何上，半径 `r` 的点转过角度 `theta` 后位移约为：

```text
displacement = 2 * r * sin(theta / 2)
```

这就是远端枢轴的大力臂没法靠阻尼修好的原因。

同一个审计器要让修复候选通过，也要让锁定哈希的已知坏候选在预期的检查项上失败（正反对照的规矩见
[打包与发布](08-arms-hud-packaging-release.md) §8）。

## 6. world 与 light 的 procedural 逐字段一致

world 与 light 设计为共享可见骨架和附件物理时，两者从同一个生成源构建，并比较：

- QCI 里 jiggle 的名称、顺序、唯一性和全部字段；
- 编译后骨的名称 / 索引 / 父骨、procedural 类型和 flags；
- length、tip mass、pitch / yaw / along 的 stiffness 与 damping、angle；
- 普通骨 / JiggleRule / QuatInterp 的完整清单；
- QCI 到 MDL 之间只允许有据可查的浮点量化误差。

只比规则数，或只比刚改的两根骨不够，别的附件可能悄悄漂移。world 与 light 的 sequence 和 PHY 不同，
MDL 文件哈希不要求相同；共享的 procedural 数据要逐字段一致。

## 7. 每顶点最多三根骨

本项目验证过的 L4D2 v48/v49 路径里，每个顶点最多受三根骨影响。处理顺序：

1. 保留最高的三个权重；
2. 归一化；
3. 报告删掉的权重总量、单点最大损失和受影响的顶点数；
4. 重点看肩、胯、裙摆根部、手腕和面部。

不能留下零权重顶点，也不能有指向不存在的骨的权重。

## 8. source-fit 之后的 attachment 与 hitbox

source-fit 改了枢轴位置之后，attachment 和 hitbox 不能凭「原生那几行还在 QC 里」判对，也不能一律反算回
原版的 world 坐标。先看它们挂在什么上：

- 新父骨的 Source 旋转框架和已验证接口一致，只是枢轴随角色的解剖位置变了：原来的 local attachment / hitbox
  可以保留，world 点跟着父骨枢轴平移是正常的。
- 父骨框架、父骨本身或旋转变了：先锁定要保留的参考 global 变换，再用
  `local = inverse(new_parent_world) * reference_global` 重新表达；挂在被裁掉的骨上时，沿原生骨树往上找最近的
  保留祖先。
- 不要为了保住原版的 world 点，把手、脚、面部挂点拉离自定义角色的实际表面。

attachment 至少比较：名称 / 父骨 / local 矩阵、相对父骨枢轴的偏移和旋转、到对应可见几何的最近距离、编译后的
数量。参考 mod 可能缺少当前原生版本新增的 `forward` 等接口，以当前原生资源为准。

hitbox 先保留 hitgroup 语义，再在最终 bind 框架里验证 local bounds 与几何覆盖。拟合和统计只用身体白名单网格，
排除头发、耳朵、尾巴、裙摆、宽袖和饰品，否则配饰会把碰撞盒撑大。报告身体 / 脸部的覆盖率，以及没覆盖到的点的
P99 与最大距离；视觉附件不需要进伤害 hitbox。

## 9. 精简布娃娃碰撞壳

原生 physics SMD 可能声明很多节点，真正拥有碰撞壳顶点的骨却很少。做法：

1. 解析每个三角形 / 顶点实际属于哪根骨；
2. 保留所有拥有碰撞壳的骨；
3. 补上它们到根骨的必要祖先，保持层级合法；
4. 删除完全没用到的节点；
5. 碰撞壳的拓扑、材质和关节关系保持可解释。

Karin：原生 Rochelle physics 声明 79 个节点，其中 18 根骨拥有碰撞壳，补上祖先后用 21 个节点、490 个三角形。
这只是一个精简示例。

## 10. 不要让 physics 被变换两次

StudioMDL 会按同名骨的 bind 姿势转换 physics 几何。如果先手工把 physics 顶点从原生骨架变换到自定义骨架，
StudioMDL 再按骨名转换一次，就是双重变换，碰撞壳会严重错位。

- bind 转换交给 StudioMDL，这一步它有明确定义；
- 没有独立的数学审计，不要预先变换 physics 顶点；
- 对比编译前的 physics SMD 和编译后 HLMV 里的叠加显示；
- 静止姿势和动画姿势都要看。

## 11. PHY 完整性

自定义 `.phy` 要满足：

- 和 MDL 在同一次 StudioMDL 运行里生成，checksum 与 MDL 一致；
- 只引用最终 MDL 里存在的骨；
- solid / convex 数与报告一致；
- 没有把旧的 `.phz` 或过期的 `.phy` 误打进包；
- HLMV 叠加显示里与网格对得上。

证明不了自定义 PHY 正确，就明确改用验证过的退路，并写进候选清单。参考 mod 没有 `.phy`，可能是有意依赖原生
行为，不一定是遗漏。

### 多个运行时变体，各有一份 PHY

一个角色可能同时覆盖普通 / 特殊皮肤、DLC 的 Bride、world / light 或别的运行时路径。共享可见几何不等于可以
复制同一份 QC / collision / PHY：每个目标都锁定自己的原生 physics 来源、模型路径、同轮配套文件的 checksum，
以及 solid / convex 审计。几个目标设计为共享同一套 bind / 比例时，把 canonical、root 与地面一致性放进
动画 / 模型源的合同里比较，不要靠复制或平移另一个目标的 PHY 来补。

安全的转换边界不变：physics SMD 保持碰撞壳原来的 local 坐标，只裁没用的节点、保留必要祖先、重映射节点索引，
让 StudioMDL 按骨名做一次 bind 转换。不要把目标 rest 或网格变换预先写进碰撞壳，再让 StudioMDL 转第二次。
双目标下 Bride 悬空、两份 PHY 各自保留的例子见 [Karin Y → Witch 案例](19-karin-y-witch-case-study.md)。

## 12. HLMV 检查

HLMV 能用时看：

- bind 姿势下碰撞壳是否罩住头、躯干和四肢；
- idle、walk、run、crouch、injured 下碰撞壳是否跟着走；
- 耳朵、头发、尾巴、光环、衣摆根部没有断开；
- jiggle 不持续放大、不翻转、不高速抖动；
- 贴近地面的附件不会一直穿地；
- physics 骨与视觉骨之间没有明显的坐标系或单位差。

HLMV 在参考控制组上同样崩溃时，按 [QC、编译与 HLMV](07-qc-compile-and-hlmv.md) §9 记为不可用，改用离线替代
检查。替代检查不等于游戏实测，实机状态仍是待测。

## 13. 完成标准

- 预期骨、辅助骨、procedural 类型与编译结果逐项对上；
- 权重影响数和损失报告通过；
- VRM 到 Source 的换算假设已经写下；
- 折叠链的静态锚点、首个动态代表骨、父骨到子骨的段长和接缝半径已验证；
- CPU 蒙皮探针：修复候选通过，已知坏候选按预期失败；
- 设计为共享的 world / light procedural 数据逐字段一致；
- PHY 的 checksum、骨、solid / convex 与报告一致；
- HLMV 静止和动画叠加显示通过，或按控制组失败规则记为不可用，并通过离线替代检查；
- 附件碰撞和布娃娃行为没在游戏里看过的，写「实机待测」。
