# 项目脚本说明

公开可运行的脚本在 [HD2 便携包](../../../portable-kits/helldivers-2/README.md)。本页列的是各项目目录里用过、验证过的私有脚本，
脚本本身不随本库发布，这里只记脚本名、所属项目、职责和复用注意。工具职责与调用约束见 [工具与脚本](../08_Tools_And_Scripts.md)。

复制到新项目前，先去掉项目专用的 schema 名和常量，再重新锁定脚本哈希。

## 通用性较高的脚本

都来自 New_SR24 项目。

| 脚本 | 职责 | 复用注意 |
| --- | --- | --- |
| `audit_reference_units.py` | 只读解析参考 Unit | 需要 Blender 4.2 且 AQ 已注册；输入一律不保存 |
| `audit_blend_geometry_contract.py` | 检查 Blend 的对象、拓扑、Basis 等几何约定 | 阈值要按项目重定 |
| `validate_karin_hd2_pose_regression.py` | 姿态 / 边长回归 | 姿势、对象类别和阈值都带项目语义，先抽象再用 |
| `package_karin_hd2_single_triplet.py` | 单个三件套的确定性 ZIP | 参数化较好；schema 名仍带 New_SR24 |
| `deploy_karin_hd2_single_triplet.py` | 安全直拷部署 | 只适用于新槽，严格拒绝覆盖；原位替换旧版要另走「精确旧哈希」检查流程。执行前都要用户授权 |
| `verify_karin_hd2_single_triplet_reproducibility.py` | 两次构建 ZIP 的复现验证 | schema 常量要改成新项目的 |
| `audit_private_namespace.py` | 私有命名空间审计 | 要重建目标资源和已安装资源清单 |
| `audit_conflict_namespace.py` | 与参考 mod（O44）的 ID 冲突审计 | 专为 O44 写的，只当算法范例 |

## 专项算法范例

这些脚本不能直接当通用工具跑，但里面的审计方法可以借鉴。

| 主题 | 脚本 | 项目 |
| --- | --- | --- |
| 参考源与编译结果的对应 | `compare_o44_source_authoring_geometry.py` | New_SR24 |
| 参考 rest / 逆 bind 提取 | `extract_o44_donor_full_bind_contract.py` | New_SR24 |
| 坐标 / 形体不变量 | `analyze_o44_d7_shape_invariants.py` | New_SR24 |
| 局部骨调色板与骨映射 | `analyze_c4_o44_donor_mapping.py` | New_SR24 |
| 源几何来源核对 | `audit_karin_v10_source_geometry_preservation.py` | New_SR24 |
| 连通片语义 | `audit_c4_nosleeve_component_semantics_v17.py` | New_SR24 |
| 姿态异常边定位 | `audit_karin_hd2_pose_edge_outliers.py` | New_SR24 |
| 面部贴图 UV / 区域 | `audit_karin_face_atlas_uv.py` | New_SR24 |
| 材质像素对比 | `validate_karin_face_shadow_comparison.py` | New_SR24 |
| 最终引用闭包 | `audit_karin_hd2_v21_integration.py` | New_SR24 |
| 肩部 / 肢体语义轴 rest→bind | `nyako_ref_bind_axis_retarget_v5.py` | Karin_Nyako_RE2310 |
| 肩部游戏空间分件与形态键烘焙 | `build_nyako_re2310_ref_bind_axis_v5.py` | Karin_Nyako_RE2310 |
| 有符号轴 / 镜像 / 闭合几何闸门 | `audit_nyako_ref_bind_axis_geometry_v5.py` | Karin_Nyako_RE2310 |
| 编译后 bind / 隐藏件 / 头盔槽检查 | `audit_compiled_ref_bind_axis_v5.py` | Karin_Nyako_RE2310 |
| Shoulder / UpperArm 多对一折叠，载体 roll 加最小摆动 | `umbrella_ref_bind_retarget_v2.py` | Umbrella_Replace_RS6RS67RS100 |
| torso → hip → leg 归属与缝桥接 | `build_umbrella_rs_candidate_v2.py` | Umbrella_Replace_RS6RS67RS100 |
| 每分件编译一次 + 完整 Unit 克隆 | `compile_umbrella_rs_v2.py` | Umbrella_Replace_RS6RS67RS100 |
| 原位替换旧版的打包与碰撞检查 | `package_umbrella_rs_v2.py` | Umbrella_Replace_RS6RS67RS100 |

对应的方法和失败经过见 [案例](../case-studies/)。

## 工具版本基线

New_SR24 最终链用的版本：

- Blender `4.2.23 LTS`，build hash `d0cbe84903e8`
- AQ Modified `2.4.3`，commit `28b775689270ee079a3df007a691e9d7db4b277d`
- HD2SDK Community Edition `3.9.6`，commit `c90e2f4088e444953899b8338711548e9d9c222c`
- FileDiver CLI `0.7.35`，EXE 哈希记在项目 SOP
- DirectXTex `texconv`，用于 BC7 / sRGB / `-sepalpha`；新项目要记下实际 EXE 版本和哈希

这是复现实例，不是推荐的最新版。升级任一工具后，先对冻结的参考三件套做只读解析和往返兼容探针。

## Blender 调用

需要 AQ 的脚本一般这样跑：

```powershell
& '<BLENDER_EXE>' --background '<AUTHORING_BLEND>' --python '<SCRIPT>' -- <SCRIPT_ARGS>
```

- `--` 之后才是脚本参数。
- 不要默认加 `--factory-startup`，它可能让 AQ 不注册。
- 同一时间只跑一个 AQ archive 写入 / 往返任务。
- 输出和报告写到不存在的新路径。
- 会保存 `.blend` 的脚本要明确写到副本，不能让参考或源文件成为输出。

## 移植到新项目

优先参数化这些：

- archive ID、目标 / 载体 FileID 清单
- 对象类别和 LOD 列表
- 局部骨调色板映射
- 正式报告的 schema
- 允许改动 / 必须冻结的资源集合
- 姿态集和阈值
- 材质 / 贴图的私有命名空间清单

不要只替换版本号字符串。硬编码的 draw 数、资源数、对象名、局部骨索引，都要从新项目的输入重新量。
