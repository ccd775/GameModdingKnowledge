# 自动化脚本目录

这里按职责列出 Karin PT、Cloth04 Zoey、Riptide Louis、Y Witch、Nyako Hunter 几个项目里写过的脚本，供新项目参考设计。
脚本本体大多留在各自私有项目的 `src/scripts/` 下，不随本库发布。本库只附带下面五个：

| 脚本 | 位置 | 说明 |
| --- | --- | --- |
| [`extract_vpk_entries.py`](../../portable-kits/left-4-dead-2/scripts/extract_vpk_entries.py) | L4D2 便携包 | 从 VPK 精确提取指定条目 |
| [`rescale_vta.py`](../../portable-kits/left-4-dead-2/scripts/rescale_vta.py) | L4D2 便携包 | 结构化缩放 VTA |
| [`run_studiomdl.py`](../../portable-kits/left-4-dead-2/scripts/run_studiomdl.py) | L4D2 便携包 | 调用 StudioMDL 并记录日志和产物 |
| [`validate_vpk_tree.py`](../../portable-kits/left-4-dead-2/scripts/validate_vpk_tree.py) | L4D2 便携包 | VPK 与散装目录逐文件比对 |
| [`audit_blend_source.py`](../../portable-kits/common/scripts/audit_blend_source.py) | 公共运行层（来自 Karin PT 项目） | 只读审计 Blend |

用法和限制见 [L4D2 便携包说明](../../portable-kits/left-4-dead-2/README.md)。

**复用前先看实现。** 先跑 `python <script> --help`、读代码，检查有没有写死骨数、对象名、材质图集、survivor、
include 或声明表。Riptide 项目的教训是：职责可以复用，脚本不能原样调用。Karin PT 的比例、world QC、jiggle、
flex、图集、手臂 / HUD 和发布脚本都带有角色或槽位常量；新项目要么把算法参数化，要么写自己的项目脚本，
并把输入合同写进报告。

第一人称脚本的阶段关系和取舍见 [从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md)；
source-fit 和 procedural 回归见 [Source-fit bind 与 procedural 回归](18-source-fit-bind-procedural-regression.md)。
调用示例见 [命令配方](14-command-recipes.md)。

## 1. 输入与来源审计

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `verify_source_lock.py` | 验证输入和工具的哈希锁 | 见 §8 对必需角色清单的要求 |
| [`audit_blend_source.py`](../../portable-kits/common/scripts/audit_blend_source.py) | 只读审计 Blend 的场景、骨架、网格、材质和形态键 | 本库已附带 |
| `audit_source_vrm.py` | 审计 VRM 的 humanoid、spring、collider 和源信息 | Karin 定制，检查默认字段和角色名假设 |
| `audit_shape_key_deltas.py` | 计算每个网格、每个形态键的非零 delta 和位移 | `epsilon` 是项目参数 |
| [`extract_vpk_entries.py`](../../portable-kits/left-4-dead-2/scripts/extract_vpk_entries.py) | 从参考或原生 VPK 精确提取指定条目 | 本库已附带 |
| `audit_sourceio_model.py` | 用 SourceIO 独立检查 Source 模型 | — |
| `build_binary_lineage_probe.py` | 比较模型二进制的来源，防止误用原版或参考模型 | — |

## 2. 骨架与模型构建

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `build_rig_candidate_map.py` | 生成显式的源骨到目标骨映射，附证据 | — |
| `build_rig_map.py`（Cloth04） | 显式的多对一映射；折叠 spring 的代表骨必须是 path-0 的直接子骨，设为硬性检查 | 算法可复用，骨名和数量不能照搬 |
| `build_retargeted_world_blend.py` | 在派生 Blend 里构建最终骨架、单位、权重和常驻形态 | — |
| `generate_sourcefit_target.py` | source-fit：保留目标 ABI 和接口方向，把有源代表骨的 pivot 放到源骨 head，输出逐骨来源和 pivot 误差 | 项目实例 |
| `build_sourcefit_blend_prototype.py` | 构建不重做 LBS 的 source-fit 派生 Blend：网格只做统一相似变换，权重映射后取前 3，报告全部边、bounds 和重心 | — |
| `build_retargeted_models.py`（Witch） | 构建 source-fit / 自定义 bind 目标、权重来源链、局部拓扑保护和 bind 基准审计 | 算法职责可参考；骨名、对象、阈值不能原样调用 |
| `build_retargeted_models.py`（Hunter） | 53 根核心骨用锁定的动漫 Hunter Source 世界旋转加 Nyako pivot，动态骨保留源世界变换；world 量化不做 LBS 的残差，L4D2 和 L4D1 两套 claw 各自 target-fit | 算法可参考；骨数、Spine 比例、对象和目标路径不能照搬 |
| `audit_bind_geometry_contract.py` | 比较 target-fit 与 source-fit 候选的拓扑保形、pivot、左右符号和来源链；已知坏候选作负对照 | — |
| `compare_sourceio_skeletons.py` | 比较两个编译 / 导入骨架的名字、父级和 rest 变换 | — |
| `export_world_smd.py` | 从冻结的 Blend 导出 world SMD / VTA 和报告 | — |
| `generate_proportion_smd.py` | 从角色 bind 和**已选动画基准**生成比例 corrective / target SMD | 参数名里的 `zoey-reference` 指动画 corrective 的输入，不是输出槽位 |
| `generate_jigglebone_include.py` | 从最终骨映射生成验证过的 `$jigglebone` QCI | — |
| `generate_flex_include.py` | 生成 flexdesc / controller / rule include | — |
| [`rescale_vta.py`](../../portable-kits/left-4-dead-2/scripts/rescale_vta.py) | 结构化缩放 VTA 的 position，其他字段保持不变 | 本库已附带 |
| `audit_face_flex_export.py` | 审计 VTA 的帧、名字、拓扑和 bounds | — |
| `audit_export_packed_materials.py` | 检查导出网格的材质槽和 packed material 数据 | — |

## 3. 第一人称手臂与 HUD

按流水线顺序排列。

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `audit_first_person_arm_components.py` | 盘点 Blend 里完整的边连通部件、bounds、材质和臂骨影响，辅助制定源选面规则 | 含 Karin 的假设，不能原样泛化 |
| `build_source_arm_selection_manifest.py` | 在不可变的源 Blend 上，按形态键、原骨权重和完整边连通关系生成手臂的 polygon 索引清单；锁定源 SHA 和精确的三角形闭包 | — |
| `build_source_first_person_arms_blend.py` | 把源清单应用到拓扑完全一致的派生 world Blend：复制当前 Basis，清除 key 后写回网格，再裁出三件手臂部件 | — |
| `export_source_first_person_arms_smd.py` | 从裁剪后的 Blend 导出 126 骨 world-bind 手臂 SMD | 可审计的旁路，优先级低于从已验收 world SMD 抽取 |
| `extract_source_first_person_arms_from_world_smd.py` | 主路径：按清单从已验收的 world SMD 精确复制三角形块，验证 Basis 烘焙后的坐标、UV、权重和文件头 | — |
| `build_view_arms_rigid_alignment_smd.py` | 对源几何做一次全局统一相似变换，硬性验证所有三角形的边长比例不变 | 参数要来自同角色视图 rest / 骨 / 表面的拟合，不能只猜 Z 偏移 |
| `retarget_first_person_arms_smd.py` | 逐影响 `sum(w * B_view * inverse(B_world) * p)` 的候选生成和诊断，处理 VRD 后备折叠、取前 3 和归一化 | 必须配三角形边拉伸检查。Karin 最终因为残留的辅助骨不连续，没有走这条几何路线 |
| `align_first_person_arms_similarity.py` | 早期、分左右的相似变换试验 | 正式路径已换成硬验全部边长比例的刚性对齐构建器，这个留作诊断 |
| `transfer_reference_arm_weights.py` | Karin 最终骨拟合候选的权重来源：同角色参考里最近的唯一 rest 位置。参考角点按五位小数坐标去重并平均，再给每个源角点找最近点 | 只改权重；位置、法线、UV、拓扑和材质必须零变化 |
| `transfer_reference_arm_surface_weights.py` | 最近参考三角面 / 重心坐标转移加平滑的实验分支 | 除非报告证明它优于锁定候选，不要因为算法看起来更平滑就替换正式输入 |
| `smooth_transferred_arm_weights.py` | 沿源拓扑邻接平滑转移来的权重，默认最后才取前 3 和归一化，用来消除最近点权重的硬边；报告参数和影响闭包 | — |
| `audit_first_person_arms_surface_candidate.py` | 审计源 / 几何 / 候选三者：几何零变化、到参考的距离、左右泄漏、权重和、边和三角角点的连续性 | — |
| `generate_source_first_person_arms_qc.py` | 从成熟参考提取 55 个 definebone、49 个 bonemerge 和 idle / 比例 ABI；`$body`、材质路径、正式和预览的 `$modelname` 指向源模型派生的资源 | — |
| `compare_arms_audits.py` | 比较原生和候选的 viewmodel 接口 | — |
| `render_vtf_hud_previews.py` | 解码 HUD VTF，生成带 alpha 的预览 | — |
| `assemble_source_arms_release.py` | 组装源派生手臂候选：替换三件伴随文件，删掉旧的 14 件参考手臂材质，锁定文件闭包，并做旧哈希、命名空间和 token 的负面检查 | — |
| `build_rochelle_arms_hud.py` | 旧工具：搬运旧参考手臂的 token / VVD / VTX / 材质，并组装 HUD | 手臂部分已否决，只能用来审计旧候选或复现失败的来源链；只有显式的 HUD 子流程可以当历史实现参考 |

`build_rochelle_arms_hud.py` 是 Karin 早期的做法：把 `mechanic` 定长替换成 `producer`，原样搬运参考的 VVD / VTX
和 14 件材质。这个方案已被否决，因为第一人称手臂必须来自用户提供的 Blend，搬运参考二进制不满足。HUD 图仍可以
用独立、显式的输入处理，但不能借此把旧的手臂文件带回来。

## 4. 物理

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `prepare_physics_smd.py` | 从原生 physics 输入保留实际拥有 hull 的骨和必要的祖先骨 | — |
| `audit_physics_smd_binding.py` | 验证 physics SMD 的骨、绑定、顶点和转换假设 | — |
| `generate_world_physics_contract.py` | 从最终 target 和骨映射生成 definebone / jiggle QCI；支持角色专用的有界参数，锁定参数来源 | — |
| `audit_ponytail_root_skinning.py`（Cloth04） | 折叠 spring 根部的 CPU 蒙皮：验证 path-0 代表骨、骨段、接缝边和根部位移，并跑已知坏候选的负对照 | 骨名、阈值和参数是 Cloth04 个案 |
| `audit_compiled_ponytail_physics.py`（Cloth04） | 解码 world / light 编译后的 procedural 数据，逐字段验证父链、flags、length、mass、三向 stiffness / damping、angle，以及 world 与 light 是否一致 | 同上 |

## 5. 材质

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `build_l4d2_atlas_materials.py` | 处理 base / normal / emission，调用 VTEX，生成带污渍 patch 的 VMT / VTF | 构建器是材质的源头：不要直接改 `work/compile_sandbox/materials/` 下派生出来的 VMT，改了就会和生成器脱节 |
| `validate_l4d2_material_outputs.py` | 验证 VMT / VTF 闭包、shader 约定、flags、mip、方向和 mask | — |

L4N NekoToon 材质的脚本（`bl_dump_blend.py`、`xfer_nekotoon.py`、`build_nekotoon.py`、`check_vtf.py`、`assemble_l4n.py`，发布后修正用的 `xfer_color.py`、`b2_bile.py`）在私有工作区 `L4d2/tools/liltoon2nekotoon/`，便携包里还没有收录；做法见 [L4N NekoToon](21-l4n-nekotoon-liltoon.md)。测试机上的实机脚本见 [测试机实机测试](23-remote-runtime-testing.md)。

## 6. QC、编译与预览

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `generate_world_qc.py` | 从审计报告和 include 生成正式和预览 QC | — |
| [`run_studiomdl.py`](../../portable-kits/left-4-dead-2/scripts/run_studiomdl.py) | 用固定的工具和游戏根调用 StudioMDL，记录日志和产物 | 本库已附带 |
| `audit_compiled_world_contract.py` | 审计编译出的 MDL / VVD / VTX / PHY 与目标合同 | — |
| `audit_compiled_models.py`（Witch） | 双目标：逐 bodypart / model / mesh / strip group 验证编译后 VVD 预算和 VTX → MDL → VVD 的索引完整性 | StudioMDL 编译成功代替不了它 |
| `prepare_model_sources.py`（Witch） | 从双目标合同生成 QC / QCI / SMD，保留每个变体的 collision / PHY 来源，并比较共享的规范参考、Pelvis 和 root 投影 | 路径和原生数据块要重新审计 |
| `prepare_model_sources.py`（Hunter） | 从最终 target 生成全部 85 根骨的 `$definebone`，并拆分 corrective / reference、`CustomModel`、`ragdoll` 各自用自定义姿态还是原生姿态 | 数量和序列名是项目值 |
| `audit_compiled_models.py`（Hunter） | 深层 VTX 映射；53 根核心骨、101 帧比例动画的 target 减原生 delta；旋转为单位；三条本地姿态 sequence 的位置与旋转来源；root 排除并写明理由 | 帧数、骨数和阈值不能照搬 |
| `audit_pose_deformation.py` | 用 Source predelta、FK 和 CPU LBS 评估完整动画的表面边长和关节运动学（弯曲变化、伸展、骨段漂移，按对象和局部区域） | 必须有输入来源链、样本覆盖和已知坏候选 |
| `audit_light_animation_equivalence.py` | 同时输出严格参考对比（诊断）和相对 bind 的运动对比（硬性检查），逐帧逐骨覆盖 light 的本地序列 | — |
| `audit_light_idle_skinning.py` | 用编译后的 light 动画做 CPU LBS，检查左右、指骨段、pivot 半径、三角形绝对边长和退化 | — |
| `render_blend_preview.py` | 在 Blender 里生成绑定 / 材质预览 | — |
| `build_hlmv_preview_sheet.py` | 把 HLMV 原始截图拼成总览图 | — |
| `hlmv_window_action.ahk` 或同类工具 | 对准确的 HLMV 窗口和控件设置并回读 sequence、帧号，避免多窗口抢焦点串控 | 不要写死别的项目的 HWND、PID 或屏幕坐标 |
| `build_visual_pose_validation.py` / `render_compiled_pose_evidence.py` | HLMV 不可用时，生成编译后的姿态数据、离线姿态渲染，并检查图像非空 | 不能冒充游戏实测 |

## 7. 组装、验证与发布

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `assemble_release_tree.py` | 从显式给出的 world / 材质 / 手臂 / HUD 输入组装新的散装目录 | — |
| `stage_release.py` | 把通过检查的构建暂存为命名候选 | — |
| [`validate_vpk_tree.py`](../../portable-kits/left-4-dead-2/scripts/validate_vpk_tree.py) | 逐条读取 VPK 内的文件，和散装目录比较 CRC、SHA 和字节 | 本库已附带 |
| `validate_installer_roundtrip.py` | 在假游戏根里验证安装、备份、卸载和恢复 | — |
| `build_final_validation.py` | 汇总各阶段报告，形成最终的静态检查结论 | — |
| `build_release_manifest.py`（Cloth04） | 汇总 source-fit、light 相对运动、procedural 正负检查、组件闭包和 VPK 身份 | 清单参数和骨数是项目专用 |
| `package_release.py` | 项目实例：重新哈希编译和姿态审计的输入，按显式白名单组装散装目录，拒绝预览、参考和只用于编译的源文件，最后逐条验证 VPK 的 CRC、字节和 SHA | — |
| `repair_runtime_mount_name.ps1` | 游戏关闭时校验候选哈希，备份 GBK 编码的 `addonlist.txt` 和旧 VPK，把同一份包装成短 ASCII 名并设为第一个启用项，输出可回滚的报告 | — |

## 8. 写新脚本时

**输入、输出与出错**

- 输入路径显式给出，不从整个目录猜「最新文件」。
- 默认拒绝覆盖输出；只写项目或用户授权的范围。
- 输出 JSON 报告，需要时附 Markdown / PNG。报告包含工具版本、输入哈希、完整命令、时间和结果。
- 重试要有上限、间隔和最终错误。出错时不删可用于诊断的日志和中间产物。

**验证集合**

- 检查 `actual == expected`，不能只检查 expected 的子集存在。派生目录里多出来的或过期的文件要报失败。
- 常量图片的方向检查可以明确豁免，非恒定的图不能豁免。
- source-lock 要验证必需角色清单是否齐全，不只验已列出的项；跨项目借用的解析库、插件和正式检查脚本也要锁定。
- 回归器锁定正候选和已知坏候选的输入哈希、报告 schema 和预期失败的检查 ID；不允许空集合，也不允许恒通过。
- 复用上一候选的组件时，本轮重新出一份哈希相等的证明，不只引用历史报告的路径。

**动画与 bind**

- 构建报告显式写出 `output_slot`、`slot_interface_source`、`rest_skeleton_source`、`primary_animation_basis`、
  `corrective_source`（带 sha256）、`sequence_contract_source`、`ordered_includes` 和 `ground_offset_owner`。
- 不从 `$modelname`、survivor 文件名或输出目录推断动画基准或 corrective。
- declaration 和 include 用有序列表，记录总数、去重后的数量和重复项，不自动去重或排序。
- 比例动画的帧数由当前 sequence 合同决定，不写死成一帧；静态的重复帧逐帧覆盖，变换一致。
- 每条关键的本地姿态 sequence 显式记录帧数、位置来源和旋转来源，不根据 `reference` / `CustomModel` / `ragdoll`
  这些名字猜姿态。
- bind 基准报告区分名字 / 索引 / 父级、pivot、旋转和坐标来源；组合的来源不同时，额外输出子骨局部轴检查和代表动画的运动学检查。
- source-fit / 不做 LBS 的报告以全局相似变换后的源几何为基线，逐角点量化额外的 bind 位移；不能只写一个布尔值，
  也不能把这个零位移检查套到另外选了 target-fit 的 viewmodel 上。
- 从 target SMD 生成 `$definebone` 后，从编译出的 MDL 做全骨 rest 往返核对。原始 SMD 旋转写进当前 QC 字段时
  换序为 `(Y,Z,X)`，并从弧度转成角度；这个公式仍要用当前工具链和原生对照组交叉验证。
- 姿态回归器同时覆盖表面形变和关节运动学，按对象和局部区域输出样本与指标；全局的边长统计代替不了。
- 多运行时目标的脚本分别生成和审计各自的伴随文件族，同时把设计上共享的规范参考 / Pelvis / 核心骨 / 全骨 / root
  投影作为跨目标的相等检查。

**第一人称**

- 源选面报告包含源 Blend 的 SHA、对象拓扑合同、规则参数、每个对象的 polygon 索引和三角形 / 材质总数。
- 清单映射到派生 Blend 前，比较顶点、边、polygon 顺序和拓扑哈希；不允许悄悄退回按坐标就近匹配。
- 删除形态键前把当前 Basis 坐标烘回基础网格，并在报告里写明做了这一步。
- 第一人称参考资源分别声明 `abi_source` 和 `visible_geometry_source`；不能因为 55 骨兼容就推断网格的来源。
- 正式的手臂检查同时看：新伴随文件的正面哈希、旧参考伴随文件的负面哈希、允许的材质名、禁止的 token 和禁止的命名空间。

**预览与发布**

- HLMV 预览 QC 除唯一的 `$modelname` 外，和正式 QC 来自同一份输入，并保留多角度截图清单。
- HLMV 自动化要锁定目标窗口的身份，回读 sequence、帧号、Ground 等关键状态；截图文件名不能当控件状态的证据。
- 编译验证器读取最终的 VVD / VTX，执行 `<=60,000` 的工程预算和逐 mesh 映射完整覆盖。
- 发布脚本把预览别名、只用于编译的 include 附带文件、QC / SMD、DX80 / SW 和参考资源列进黑名单，不靠人工清理。

## 9. 推荐调用顺序

```text
验证 source lock
  -> 审计 Blend / VRM / 原生资源 / 参考 mod
  -> 生成骨映射
  -> 构建重定向后的派生 Blend
  -> 比较 target-fit 和 source-fit 候选（边长 / pivot / 接缝检查）
  -> 导出并审计 SMD / VTA
  -> 在不可变的源 Blend 上生成手臂 polygon 清单
  -> 核对清单和已验收 world 派生 Blend 的拓扑
  -> 从已验收的 world SMD 精确抽取手臂三角形块
  -> 拟合一个保形的视图空间变换，拒绝局部边拉伸
  -> 转移同角色参考的视图权重（参考只提供 ABI）
  -> 在源拓扑上平滑完整权重，最后取前 3
  -> 用只提供 ABI 的参考生成正式和唯一别名的手臂 QC
  -> 编译并审计源派生手臂 + 多角度 HLMV 检查
  -> 锁定输出槽位 / 动画基准 / corrective / sequence 合同
  -> 生成比例 / flex / jiggle / physics 输入
  -> 折叠链 CPU 蒙皮：正面通过 + 已知坏候选负对照
  -> 构建并验证材质
  -> 生成 QC
  -> 运行 StudioMDL
  -> 审计编译合同 + VVD 预算 + VTX 映射
  -> 审计 light 的相对 bind 运动 + world / light 的 procedural 字段一致
  -> HLMV 视觉检查
  -> 构建 HUD，组装源派生手臂的发布闭包
  -> 组装新的散装目录
  -> 打 VPK
  -> 验证 VPK 内的文件
  -> 验证安装往返
  -> 生成最终验证 + 候选清单
```

每个箭头都是一道检查：上游报告失败就不跑下游，免得错误一路带进最终的 VPK。
