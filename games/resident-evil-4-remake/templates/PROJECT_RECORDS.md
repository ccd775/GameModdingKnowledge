# 项目记录模板

给项目本地 SOP 和报告用的可复制结构。下面是给人读的模板；自动闸门要读的数据，项目还要另外输出机器可读的 JSON / CSV。
YAML / JSON 的字段名和枚举值保持英文，方便脚本读取；字段含义见[证据与权威](../EVIDENCE_AND_AUTHORITY.md)。

## 项目头

```markdown
# <项目名> SOP

## 目标

<一个可度量的结果。>

## 用户边界

- 启动游戏：允许 / 禁止
- 操作 Mod 管理器：允许 / 禁止
- 写游戏目录：允许 / 禁止
- 以会变动的已部署目录作为构建依据：允许 / 禁止
- 进程守卫边界：仅工作区 / 部署 / 实机
- 交付物：研究 / 资源 / 包 / 已安装的候选

## 证据等级

- reference-inferred
- offline-accepted
- runtime-load-pass
- runtime-rejected
- runtime-confirmed

被否定的窄命题另标结论分类 rejected，用下面的「被否定的假设」模板记。

## 锁定的输入

| 作用 | 路径 | 大小 | SHA-256 | 许可 / 范围 |
| --- | --- | ---: | --- | --- |

## build 与工具

| 项 | 版本 / build | SHA-256 / 来源 | 状态 |
| --- | --- | --- | --- |

## 明确排除

- <不支持的路线、面部动画、无关的参考 payload 等>
```

## 读取组件对照表

```markdown
| 路线 / 模式 | 运行时路径 | 类型 / 版本 | 读取角色 | 当前来源 | 参考证据 | 计划动作 | 证据 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| campaign/default | ... | mesh/... | body | patch PAK 命中 | 参考 mod 路径 | replace | offline-accepted |
| alternate | ... | chain/... | 探针未命中 | missing | 仅参考 | 保持缺失 | reference-inferred |
```

机器可读的行还应包含：

```json
{
  "route_family": "campaign-default",
  "runtime_path": "natives/STM/...",
  "resource_type": "mesh",
  "resource_version": "从当前 build 读取",
  "role": "body",
  "current_archive": "解析出的 PAK 身份",
  "current_sha256": "...",
  "reference_sha256": "... 或 null",
  "consumer_evidence": ["pfb 路径", "运行时日志", "原生依赖"],
  "action": "replace",
  "canonical_artifact": "项目内相对路径的生成产物",
  "evidence_level": "offline-accepted",
  "notes": ""
}
```

## 源到运行时的语义记录

每个材质的 UV 合同记录按位置的路由，不只记制作时的 active 层：

```yaml
source_material: <名字>
source_intended_uv: <层 / 语义>
authoring_layers_in_order: []
authoring_active_layer: <名字>
exporter_identity: <版本 / 哈希>
serialized_runtime_stream: <UV1/UV2 等>
runtime_material_sample: <流 / 字段>
loop_corner_coverage: <匹配数/预期数>
locked_source_comparison: pass | fail
self_roundtrip_only: false
```

游戏组件在普通的可见子网格遍历之外查询材质参数时，记录完整的索引流向：

```yaml
consumer_component: <PFB/RSZ 类型和实例>
consumer_resource: <当前 build 的路径/哈希>
query_material_name: <名字>
query_material_hash: <哈希>
query_property_names_and_hashes: []
lookup_array: <MDF/Mesh/组件表>
returned_material_index: <值或运行时推导>
downstream_index_consumers:
  - <数组/组件，以及反汇编/schema 证据>
mesh_material_index: <值>
mdf_material_index: <值>
index_equivalence_proof: exact-order | explicit-name-remap | unresolved
visible_triangle_count: <n>
backing_submesh_required: true | false | unresolved
backing_submesh:
  vertices: <n>
  triangles: <n>
  nondegenerate: true | false
  serialized_reimport: pass | fail
  vertex_layout_unchanged: true | false
  rig_remap_and_bone_bounds_unchanged: true | false
visible_submesh_semantics_unchanged: true | false
evidence_paths: []
```

每个转换过的碰撞体，保留足以发现单位错误和过时变换的数据：

```yaml
source_collider: <id>
source_units: <值>
source_center: []
final_world_center: []
target_owner_bone: <名字>
serialized_local_offset: []
local_offset_magnitude: <值>
reconstructed_world_center: []
world_reconstruction_error: <值>
scale_relative_bound: <值>
negative_control: <报告/id>
```

跨越动画分段的服装或挂件，写明静态迁移和物理迁移各归谁：

```yaml
segment_id: <left-forearm-sleeve 等>
source_anchor: <骨>
target_anchor: <骨>
source_roots: []
static_positive_groups: []
physical_bones: []
transform_matrix: []
static_physical_max_matrix_delta: <值>
target_parent_checks: []
focused_pose_checks: []
```

鞋：不要把脚形、贴合、朝向和地面放置压成一个高度值：

```yaml
side: left | right
saved_foot_shape: <键/值/报告>
foot_to_shoe_fit: <测量/报告>
sole_source_object: <名字>
contact_surface_coverage: <面/顶点，或声明的表面选择器>
sole_plane_normal: []
sole_plane_rms: <值>
sole_tilt_to_target_plane_degrees: <值>
front_back_height_delta: <值>
independent_floor_reference: <来源/报告>
floor_residual: <值>
static_physical_shared_matrix: true | false
runtime_ik_contact: pass | fail | not-observed
```

## 候选记录

```yaml
candidate_id: 03_terminal_dummy_dynamic_roots
parent_candidate: 02_static_fallback
game_build_id: <build>
claim_scope: candidate
artifact_kind: tree
applicable_gates: [mesh, chain, manifest, deterministic-build]
fact_class: case-derived
declared_variable: <一个资源，或一组连贯的语义改动>
expected_diff:
  paths_added: []
  paths_removed: []
  paths_changed: []
expected_unchanged:
  path_count: <n>
  manifest_or_report: <路径/哈希>
matched_baseline: <路径/id>
build_parameters: []
manifest_sha256: <sha256>
offline_checks:
  parser_roundtrip: pass
  semantic_diff: pass
  deterministic_build: pass
  package_reextract: pass-or-not-applicable
runtime_status: not-run | runtime-load-pass | runtime-rejected | runtime-confirmed
runtime_scope:
  routes: []
  costumes: []
  scenarios: []
limitations: []
evidence_paths: []
rollback_candidate: <id>
```

## 被否定的假设

```markdown
### <假设 ID>：<窄命题>

- 候选：`<id>`
- 基线：`<配对的 id>`
- 确切变量：`<字段/资源>`
- 测试范围：`<build/路线/章节/是否冷启动>`
- 观察：`<发生了什么>`
- 被否定的说法：`<这个结果否定了什么>`
- 没被否定的：`<附近更宽的、仍然开放的可能>`
- 证据：`<报告/日志/截图>`
```

## 实机反馈记录

```yaml
date_utc: <ISO-8601>
reporter: user
candidate_id: <id>
archive_sha256: <sha256>
package_binding:
  method: hash-repeated | unique-immediate-handoff | context-scoped-multiple-handoff | install-tree-manifest | unresolved
  qualification: <无，或确切的限定>
game_build_id: <build>
cold_start: true | false | not-observed
route: <campaign/mercenaries 等>
costume: <名字/id>
chapter_or_entry: <位置>
action_pose: <idle/run/aim 等>
camera_and_lighting: <视角/光照条件>
observations:
  - layer: static-geometry | physics | transparency | routing | loading
    result: <描述>
    visual_orientation: <画面上的方位：左 / 右 / 越过身体，或 not-applicable>
    source_branch_identity: <已验证的骨名/集合，或 unresolved>
    identity_evidence: <配对候选/报告，或 none>
blocking_symptoms: []
positive_observations: []
process_state_at_capture: <观察到的状态，或 not-observed>
deployment_evidence:
  manager_entry_enabled: true | false | not-observed
  deployed_file_count: <n 或 not-observed>
  sampled_target_hashes: []
attachments:
  - <截图/日志路径>
evidence_level_after_record: runtime-load-pass | runtime-rejected | runtime-confirmed
untested_scope: []
scope_limitations: []
```

`package_binding.method` 的取值：`hash-repeated` 用户复述了哈希；`unique-immediate-handoff` 唯一一次交付后用户随即验收；
`context-scoped-multiple-handoff` 一次交了几个包，按连续的缺陷—复测上下文对应到其中一个；`install-tree-manifest`
用安装目录的清单和哈希对应；`unresolved` 对应不上。按上下文对应时（`unique-immediate-handoff`、
`context-scoped-multiple-handoff`），在 `qualification` 里写明限定，例如用户没有复述哈希。
这次反馈否定的窄命题，另用「被否定的假设」模板记。

## 发布记录

```markdown
## 发布候选

- 包：`<路径>`
- 大小：`<字节>`
- SHA-256：`<sha256>`
- 清单摘要：`<sha256>`
- 支持的 build / 平台：`<值>`
- 运行时资源数 / 总文件数：`<n> / <n>`
- 覆盖的路线：`<列表>`
- 互斥变体 / 同路径冲突：`<列表>`
- 证据等级：`<值>`
- 实机验证：`<范围，或 not-run-user-owned>`
- 操作 / 进程边界：`<仅工作区，或部署 / 实机守卫>`
- 已知限制：`<列表>`
- 禁止资源审计：`pass`
- 两次构建确定性：`pass`
- 干净重新解压：`pass`
- 安装 / 冲突 / 移除说明：`<路径>`
- 源 / 许可限制：`<摘要>`
```

## 恢复 / 交接块

```text
目标：
用户授权边界：
当前证据等级：
锁定的输入和哈希：
游戏 build / 平台：
固定的工具 / schema：
当前读取组件对照表：
当前候选：
候选文件数 / 清单摘要：
相对上一个已验收基线的确切差异：
规范的安装状态，或未安装的边界：
上次审计时的进程：
已完成的离线检查：
已完成的实机场景：
最近一次针对具体候选的实机反馈：
实机正面观察的范围：
被否定的假设：
已知限制：
下一个单变量：
确切的恢复命令：
证据目录：
回滚步骤：
取代了什么：
```
