# 第一人称手臂、HUD、打包与发布

从用户源模型做第一人称手臂的完整流程见 [从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md)。
本文管固定路径、HUD、散装文件树、VPK、候选清单、安装与回滚。文中 Karin 的面数、阈值、缩放和文件数都是
`case-derived`，只对它锁定的那份源文件和那个候选有效，不是通用的手臂参数。

## 1. 固定接口路径

每个 survivor 的世界模型、手臂和 HUD 路径是固定的。以 Rochelle 为例：

```text
models/survivors/survivor_producer.*
models/weapons/arms/v_arms_producer_new.*
materials/vgui/s_panel_lobby_producer.vtf
materials/vgui/s_panel_producer.vtf
materials/vgui/s_panel_producer_incap.vtf
```

这只是示例。新项目从当前游戏资源重新提取，不要按 survivor 的显示名猜文件名。

## 2. 第一人称手臂

### 2.1 检查项

- MDL / VVD / VTX 的 checksum 与版本；
- 目标 viewmodel 需要的骨和父子关系；
- 武器 attachment、袖口和手腕接缝；
- 每顶点最多三权重；
- 所有武器、换弹、推击、倒地和特殊动画。

结构审计通过后，仍要列出游戏内的武器冒烟测试：HLMV 覆盖不了所有 viewmodel 动作和遮挡。

### 2.2 来源分工

参考手臂只提供 viewmodel 接口，默认不提供可见几何：

- 用户 Blend：皮肤、前臂、袖套、腕饰、UV、法线和图集材质；
- 已验收的世界模型构建：同一源模型的最终 Basis、world bind、单位、权重和三角顺序；
- 同角色的成熟手臂参考：55 骨接口、bonemerge、idle / 比例动画，以及前臂辅助骨的 rest 和权重；
- 当前 survivor 的原生资源：目标路径和游戏兼容性检查。

### 2.3 在源 Blend 上选面，结果写成 manifest

选面在不可变的源 Blend 上做，输出一份 manifest：源文件哈希、逐对象的拓扑合同、排好序的 polygon 索引。
不要在已经重绑定的派生 Blend 上重跑权重阈值：重绑定会改变分数；但只要拓扑不变，polygon 索引可以原样映射过去。

Karin 对锁定源文件的实测规则：

| 对象 | 规则 | 结果 |
| --- | --- | ---: |
| `Body.003` / `Body` | `Shoulder_OFF`、`UpperArm_OFF`、`Elbow_OFF`、`LowerArm_OFF`、`Wrist_OFF`、`Hand_OFF`、`Finger_OFF` 中相对 Basis 位移 `>1e-7` 的顶点取并集；三角面的三个顶点都要在并集里 | 9,636 tris |
| `Body.006` / `ClothA_Blue` | 完整 mesh-edge 连通块，锁定源里四块分别为 `1134/750/90/90` 个三角面；空间 / 权重复核：`z_min>0.87`，且对应侧手臂骨平均权重 `>0.90` | 2,064 tris |
| `Body.001` 主袖 | 在 8,896 面的最大主体块里，对对应侧 19 根源骨（Shoulder、UpperArm、LowerArm、Hand 和五指各三节）求每顶点权重和；取每个面三个顶点分数的中位数，严格 `>0.6525174379348755`；再按共享完整边取最大的面区域 | 左右各 2,213 tris |
| `Body.001` 脱离的腕饰 | 排除最大主体块；按共享完整边求面连通块；要求 `z_min>0.75`、对应侧 19 骨平均权重 `>0.01`，且左侧 `x_min>0`、右侧 `x_max<0` | 左右各 958 tris |

最终闭包是 `Body=9636`、`ClothA=2064`、`ClothB=6342`，共 18,042 个三角面、54,126 个 SMD 角点，只允许 `Body`、
`ClothA_Blue`、`ClothB_Blue` 三个材质。组件编号和阈值都锁定在那份源文件上；换角色时保留算法和断言，不复制计数。

Karin 的原 Blend 和 Zoey 比例派生 Blend 在这三个对象上的顶点数、边、polygon 顺序和拓扑哈希完全一致，所以
manifest 的 polygon 索引可以直接用到派生 Blend 上。这项证明来自另一份选面审计报告和派生 Blend 的锁定哈希；
当时的选面合同本身只存了源哈希、规则、polygon 数组和总数。以后的 manifest 应直接内嵌逐对象的计数和拓扑哈希。
通用实现要先比较拓扑合同：不一致就停下来重建 manifest，不能按坐标近邻去猜索引。

### 2.4 从已验收的世界 SMD 精确抽取

稳定的路线：

```text
不可变的源 Blend
  -> 源 polygon 索引 manifest
  -> 已验收的重定向世界 Blend
  -> 已验收、已三角化的世界 SMD
  -> 按 manifest 精确复制「材质 + 3 个角点」的三角块
  -> 一个全局等比相似变换，保形放进 view rest 空间
  -> 只转移同角色参考里最近的唯一位置样本的权重
  -> 在源拓扑上做完整权重的平滑
  -> 最后一次裁 top-3 并归一化
  -> 复用参考的接口 / QC 编译正式 arms
```

这条路线比重新导出一个临时裁剪的 Blend 更容易证明来源：每个输出三角块都逐字节来自已验收的世界 SMD，
文件头也来自同一份 SMD。前提是网格已三角化，并且另有顺序回归证明 SMD 三角顺序等于 Blender 的 polygon 顺序。
Karin 当时的世界导出报告没有直接存 polygon 到三角的映射哈希；可信度来自最终抽取报告对 54,126 个角点做的
position / material / parent / UV / weight 回归，以及复制块的断言。以后的导出器应直接输出映射和哈希。
SMD 角点行开头是父骨 ID，不是 Blender 的顶点或 polygon 索引，不能拿它反推 manifest。

走 Blender 裁剪这条分支时，删 shape key 之前要把当前的 `Basis.co` 快照写回基础网格：
`snapshot Basis -> clear keys -> mesh.vertices.foreach_set(snapshot)`。只 clear 不写回，第一人称网格会回到旧的
Basis，整体错位。这也是 Karin 最终改用世界 SMD 精确抽取的原因之一。

### 2.5 55 骨参考只当接口

可以复用参考的 55 个 definebone、49 个 bonemerge、`idle`、`arml_proportions` 和前臂辅助骨的 rest 姿势。但 QC 的
`$bodygroup "arms" { studio "arms.smd" }` 必须指向 18,042 面的源派生 SMD，`$cdmaterials` 指向本项目的图集
命名空间。参考的三角面、旧材质名和旧材质目录都不能进入候选。

### 2.6 放进 view 空间：保形加权重平滑

Basis 修好之后，也不能默认逐 influence 的 bind 转换已经安全：VRD / 辅助骨折叠仍可能在相邻顶点之间造成局部
不连续。Karin 的最终做法：

- 一个全局相似变换（缩放 `1.072`、偏移 `[0,1.43,0.14]` Source 单位），保持源三角形的形状；
- 从同角色参考转移最近的唯一位置样本的权重；
- 沿源拓扑做 24 轮邻接平滑（self-weight `2.0`），中途不裁 top-3；
- 最后裁到最多三影响并归一化。

结果：54,126 条边的局部非均匀拉伸为 0；同坐标的权重一致；左右骨串零泄漏；三角形角点权重的 L1 最大差
`0.973790`（参考为 `0.950164`）。

### 2.7 被否决：改名搬运参考手臂

Karin 早期把 Picodra Ellis 手臂里定长的 `mechanic` 改成 `producer`，VVD / VTX 原样搬运。第一人称可见几何必须
来自用户提供的 Blend，这个方案做不到，已被用户否决（`rejected`）。不要把它当捷径恢复，也不要把旧报告里的
「结构兼容」写成视觉资产验收。对应的负面检查见 §7。

## 3. HUD

- 确认 lobby、panel、incap 三类目标路径。
- 保留需要的 alpha，不要只看 RGB 预览。
- 引擎可能继续用原生的 VMT 包装，替换包只需提供同路径的 VTF。
- 每张 VTF 解码预览，检查尺寸、格式、mip、alpha 和方向。

## 4. 组装散装文件树

每个候选写进新目录，例如：

```text
work/release_candidate_007/game/
```

组装器拒绝覆盖已有输出，只接收显式给出的输入路径。至少验证：

- world / arms 必需的配套文件齐全；
- world 的 MDL / VVD / VTX / PHY 和 arms 的 MDL / VVD / VTX 各自来自同一轮候选，不能只换其中一个；
- 所有 VMT / VTF 路径都能解析；
- 有 `addoninfo.txt`；
- 没有临时源文件、报告、`.pwl.vtf`、绝对路径或开发机路径；
- 没有预览别名、仅供编译的动画附加文件、DX80 / SW VTX、QC / SMD 或参考资产；
- 没有大小写不同的重复路径；
- 没有同步盘生成的 `*_冲突文件_*`、副本，或清单之外的多余文件；
- 后缀都在允许列表里。

配套文件按「族」整体对齐，不要按单个文件理解「只改了一点」：

| 族 | 常见运行文件 | 规则 |
| --- | --- | --- |
| world | MDL / VVD / VTX / PHY | MDL checksum 变了，PHY 即使碰撞壳几何没改，也要同轮生成并替换 |
| light | MDL / VVD / VTX | 合同写明没有 PHY 的，要拒绝多出来的 `.phy` |
| 第一人称 arms | MDL / VVD / VTX | 可以单独复用，但要对当前候选做哈希复用证明 |

多个运行时变体覆盖同一个角色时，每个目标路径仍是独立的一族：各自带上并审计自己的 MDL / VVD / VTX / PHY、
QC / collision / physics 来源和 checksum。共享可见网格不等于可以复制另一个变体的 PHY，也不要求 sequence /
physics 不同的 MDL 原始字节相同；哪些数据必须相等，用一份显式的跨变体 bind / root 合同说明。

复用上一个候选里没变的 arms、材质或 HUD 时，报告写 `reused_from_candidate`、上一份报告的哈希，并证明当前散装
条目的哈希相等。不要只链接一份带旧绝对路径的历史报告，就假定本轮还是同样的字节。

## 5. 打包并校验 VPK

用 L4D2 自带的 `vpk.exe`。打完不能只跑列表命令：验证器读出 VPK 里每个文件，和散装树里对应的文件逐字节比较。

报告至少包含：

- 条目数；
- 每个相对路径的大小、CRC 和哈希；
- 散装树与 VPK 之间的缺失、多余、不一致；
- VPK 整体大小和哈希。

文件数是项目实测值，不是固定标准。条目数、内容总字节数和 VPK 总大小都相同，也证明不了是同一个候选：两个版本
完全可能只做了等长的二进制改动，大小一样、整体哈希不同。Cloth04 Zoey 的 v1.2 和 v1.3 就是这样，条目数和 VPK
字节数都一样，整体哈希不同（见 [Cloth04 Zoey 案例](15-karin-cloth04-zoey-case-study.md)）。候选身份由逐条目
哈希加整个 VPK 的哈希一起确定。候选 VPK 通过后复制到正式发布路径，对正式 VPK 再做一次逐条目验证。

### 5.1 运行时的文件名

`vpk.exe l` 能离线列出内容，不代表 L4D2 的 Addons 管理器能用这个文件名挂载它。公开的相关 Source 分支里，
Addons 实现有一个固定大小的 addon 基名缓冲区；但这不是当前 L4D2 分支的完整源码证据，所以只当兼容风险，
不当已证实的唯一原因。发布名用短 ASCII 名，保守起见文件名主干不超过 32 个字符。构建检查分别记下完整文件名和
主干的字符数、编码后的字节数。

「列表里启用了，游戏里却是原版」时的挂载探针和取证步骤见 [排障手册](09-debugging-playbook.md) §2。
`show_addon_load_order` 和 `show_addon_metadata` 的输出是最强的引擎挂载证据；Add-ons 菜单的勾选框不算。

### 5.2 Karin SourceArms 的发布闭包

相对上一个候选：替换三件 arms 配套文件，删除旧 `materials/ko_komado_pt` 下的 14 件参考手臂材质，不新增其他
路径。中间出现过的几个散装树都不是最终交付。

正式运行名是 `KarinPT_Rochelle_SourceArms.vpk`。最早用的 66 字符长名已废弃：那两次地图测试时，还没有确认游戏
已把这个条目写成 enabled，长名本身也有兼容风险。长名包和短名包的内容逐字节相同。2026-08-14 经用户实机确认，
组合挂载修复后的短名候选生效并替换了 Rochelle（`runtime-confirmed`）；范围只到挂载和替换，不代表所有武器动作
和极限裁口都已通过（案例见 [Karin PT 案例](11-karin-case-study.md)）。

之后只改材质或 HUD 时，不能照搬上次的总字节数，但必须保持「实际路径 == 候选清单路径」。包里再出现
`ko_komado_pt`，即使 VPK 能打出来也判失败。

## 6. 候选清单

候选清单（manifest）是交付件的唯一索引。示意：

```json
{
  "candidate_id": "candidate_007",
  "status": "current",
  "vpk": {
    "path": "<absolute or project-relative path>",
    "size": 0,
    "sha256": "<hash>",
    "entry_count": 0
  },
  "source_lock_sha256": "<hash>",
  "animation_contract": {
    "output_slot": "<path>",
    "primary_animation_basis": "<Zoey/TeenAngst or proven exception>",
    "corrective_source_sha256": "<hash>",
    "sequence_contract_report": "<path>",
    "world_vertex_mapping_report": "<path>"
  },
  "runtime_variant_contract": {
    "targets": [],
    "shared_visible_bind": {"path": "<report>", "sha256": "<hash>"},
    "cross_variant_root_parity": {"path": "<report>", "sha256": "<hash>"}
  },
  "first_person_arms_contract": {
    "slot_interface_source": {"path": "<report>", "sha256": "<hash>"},
    "visible_geometry_source": {"path": "<report>", "sha256": "<hash>"},
    "geometry_selection_source": {"path": "<manifest>", "sha256": "<hash>"},
    "topology_contract": {"path": "<report>", "sha256": "<hash>"},
    "world_smd_extraction": {"path": "<report>", "sha256": "<hash>"},
    "viewmodel_abi_source": {"path": "<report>", "sha256": "<hash>"},
    "weight_guidance_source": {"path": "<report>", "sha256": "<hash>"},
    "compiled_arms_contract": {"path": "<report>", "sha256": "<hash>"},
    "hlmv_screenshot_manifest": {"path": "<report>", "sha256": "<hash>"}
  },
  "reports": [],
  "runtime_mount": "<evidence level; offline-accepted at packaging time>",
  "runtime_world_visual": "<evidence level>",
  "runtime_first_person_weapons": "<evidence level>",
  "supersedes": "candidate_006"
}
```

更完整的字段模板见 [release-manifest-template.json](templates/release-manifest-template.json)。

清单里还要记：

- `component_closure`：world / light / arms 各自预期的文件与 checksum；
- `reused_components`：复用的来源，以及本轮字节一致的证明；
- `expected_changes_from_previous` 和没变的那部分闭包；
- `negative_controls`：锁定的坏候选哈希、审计器结构版本、预期失败的检查项 ID；
- 原生的仅编译依赖黑名单（编译沙盒需要、但不能进包的游戏本体文件）；
- 源文件锁定里必需的角色是否齐全，而不只写「已列的项全部通过」；
- 运行时证据记录的列表（只追加，见 §10）。

动画合同必须进清单：同一个 Louis / Rochelle 输出路径可以合法地用 Zoey 主动画，只记 `target_survivor` 复现不出
corrective、include 和 sequence flags。编译后的 world 还要链接 VVD 顶点预算和 VTX 映射报告。

不要让后来的人从目录修改时间、文件名或「最大的那个 VPK」推断当前候选。

## 7. 防止把参考 mod 当成交付

曾经出现过交付包被怀疑其实是参考 mod 的情况。要从数据来源上预防：

- 候选的 MDL / VVD / VTX / PHY 与参考包、本项目编译输出逐一比较哈希；
- 比较材质名、骨数、贴图哈希和 modelname；
- VPK 内容逐字节等于本候选的散装树；
- HLMV 用唯一预览别名，截图里保留模型名，视角和长序列的要求见
  [QC、编译与 HLMV](07-qc-compile-and-hlmv.md) §7、§8；
- 候选清单指向生成这个候选的审计和编译报告。

「文件路径正确」证明不了内容来自本项目。

Karin 的检查：旧 Picodra 搬运版 arms 的 MDL、VVD、DX90.VTX 三个哈希锁为必拒；同时拒绝 arms MDL 里的
`mechanic`、`ko_komado_pt`、`clotha_pink`、`clothb_pink`，以及发布树里任何 `materials/ko_komado_pt/**`。正面检查
要求新的图集材质名 `Body`、`ClothA_Blue`、`ClothB_Blue` 和本项目的 `$cdmaterials` 命名空间。哈希负面检查和
字符串 / 路径检查要同时存在。

## 8. 候选差异与回归检查

新候选与上一个候选按「相对路径 + 哈希」比较。修材质时，world 的 MDL / VVD / VTX 不该变；修骨架时，HUD 不该变。
超出预期的变化要挡住交付，查清是源头数据出了问题还是构建目录被污染（各类修复该重建什么，见
[排障手册](09-debugging-playbook.md) §11）。

回归验证器要有正反两组：当前候选通过，锁定哈希的已知坏候选在预期的语义检查项上失败。不要只锁失败数量：
验证器加了检查项，总数就会变，故障特征却没变。坏候选意外通过、输入哈希对不上、反面报告缺失，都挡住发布。

## 9. 安装与回滚

安装器：

1. 定位明确的 addon 目标路径；
2. 目标已存在时，做带时间戳的备份并记下原哈希；
3. 复制候选，记下安装后的哈希；
4. 写安装清单。

卸载器：

1. 现有文件的哈希仍等于本次安装的哈希，才删除；
2. 用户改过文件，就停下，不覆盖；
3. 有备份时逐字节恢复，并验证原哈希。

先在一个假的游戏根目录里把安装、卸载完整走一遍，再交给用户。

## 10. 交付说明与发布后的证据

交付时写清：

- VPK 的绝对路径、大小和哈希；
- 这个候选比上一版改了什么；
- 做过哪些静态 / HLMV 检查；
- 哪些项目还要用户实机测；
- 怎么安装、怎么回滚；
- 已知限制和待观察的场景。

不要把「没跑自动化游戏测试」写成「未验证」，静态、HLMV 和游戏内三层分开写。

发布清单和最终报告是打包那一刻的快照，之后不再改。用户后来确认通过或发现失败时，另加一条只追加的运行时证据
记录，用 VPK 哈希、日期、验收范围和没覆盖的范围绑定这次反馈。
