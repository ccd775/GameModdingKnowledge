# 工具链与脚本职责

适用范围同 [格式研究](FORMAT_RESEARCH.md)。怎么用这些工具见 [角色替换](CHARACTER_REPLACEMENT.md)。

## 1. 工具

| 工具 | 版本 | 用途 | 边界 |
| --- | --- | --- | --- |
| Blender | 4.2.23 LTS（build `d0cbe84903e8`），Steam 版 `<steam-library>\steamapps\common\Blender\blender.exe` | 源 blend / FBX 审计、模型准备、预览和姿势检查；两种源格式都能加载 | 无界面调用一律 `--factory-startup --background --disable-autoexec`。头颈构建用它自带的 Python（`4.2\python\bin\python.exe`）和 NumPy 1.24.3 |
| 项目的 Forge v50 提取 / 重建脚本 | 项目自写；便携包带其中两个 | 最终的容器权威 | 见 §2 |
| AnvilToolkit | 1.3.6 | CRC 名字典、旧作 / Shadows 格式对照、glTF 预设研究，以及它附带的 Oodle DLL | 不是 BFR 编译器，见下 |
| Forge Injector（EncryptedStudios） | 标为 v4 的归档 | 外部行为对照；「追加并改指向」流程和当前 boot 格式的交叉核对 | 不能把 FBX / GLB / PNG 转成 BFR 资源。不作最终提取器、资源编译器或重打包器；GUI 显示成功不算发布依据 |
| DirectXTex `texconv` | 2026.5.8.1（`texconv-may2026.exe`，Microsoft Authenticode 有效） | 贴图编码 | 参数见 [角色替换](CHARACTER_REPLACEMENT.md) §4.3–§4.4 |
| Oodle | AnvilToolkit 1.3.6 附带的 oo2core v9 和 v7 DLL | field 8 的解码与交叉校验；当前 boot 条目的 Mermaid level 7 编码 | 只信这两个。另外下载的 `tools/codec/oo2core-9` 来源不可信，不加载。参考 patch 用不到 Oodle |
| Jormungandr | 源码检出 | 次要的格式研究和独立二进制核对 | 面向 Valhalla，不是最终编译器 |
| BfrBuildTableHarness | 项目自建的 .NET 工具 | 解析 BFR BuildTable、按资源 ID 置空 BuildTable 引用 | 见 §3 |

AnvilToolkit 的边界：

- 它的 `BlackFlagResynced` Forge 反序列化分支是空的，没有 v50 序列化器；Mesh、Skeleton、TextureMap 的支持列表里没有 BFR，
  Material 序列化器的支持列表里也没有（所以不能用它的旧分支推 BFR 的 Material 字段名）。强行走 Shadows 分支的探测误读出
  268,761,753 个目录槽，在文件尾失败。
- 它的 Blender 4.0 预设在 4.2 下要把已移除的旧属性 `export_colors` 换成 4.2 显式的顶点色导出属性，之后 glTF 往返通过
  （`check_anvil_gltf_preset.py` 负责转换）。这个预设故意不导出形态键。
- 有用的部分：本地 Anvil 哈希字典（例如核对 `Active` = `0x4CB2F934`）、源码里的字段定义（例如 `TargetGraphicObject` 是原始 ClassID）。
- 重新打开项目产物只作补充证据，不算数。

Forge Injector 的 GUI 会把参考 patch 第二个 default 模式的 BMS 当成「块数为零」拒绝（[格式研究](FORMAT_RESEARCH.md) §2.1）。
它的完整条目策略（替换条目追加在 TOC 之后，只改选中的行）是 boot 部署的参照；项目自己的实现仍要钉住 ID、行、哈希、进程状态、
完整备份、事务日志和写后读回。

## 2. 便携包里的两个脚本

用法和命令见 [便携包](../../portable-kits/assassins-creed-black-flag/README.md)。

- `extract_forge_v50_bms.py`：只读。解析外层表、两种 BMS 布局（TOC 模式；default 模式的原始 / 压缩块记录）、raw LZ4（field 4）、
  资源 envelope、大小、校验和与资源边界。field 8 要用 `--oodle-libs` 指向另行获取的 AnvilToolkit 1.3.6 v9 / v7 DLL：v9 解码、
  v7 独立核对，并保留对 DLL 原哈希的校验；不搜索也不加载 `tools/codec` 目录。项目里的版本还要求输入是工作区里的一次性副本，
  拒绝直接读参考 mod 原件。
- `rebuild_forge_v50_patch.py`：保留输入 Forge 的外层对象 ID、条目顺序、资源类型、不带类型的元数据条目和 bundle 索引的不透明
  后缀，只替换 `--replace ID=路径`（可重复）点名的解码资源。受影响的带类型条目按实测的 field-4 LZ4 BMS 布局重建，提交前再解一遍；
  envelope 的 ID / 类型对不上就拒绝。`--reencode-all` 用于原样重建。它针对观察到的连续布局 field-4 patch，**不是完整 boot 的通用
  重建器**；boot 条目的 Mermaid 编码和追加改指向不在便携包里。

便携包没有分发 Oodle DLL，便携测试也没有跑 Oodle 分支。

## 3. 项目脚本（不随本库发布）

只记职责。各候选专用的构建 / 安装脚本列在 [案例](cases/KARIN_DUNCAN.md) 附表。

| 脚本 | 职责 |
| --- | --- |
| `validate_workspace.py`、`check_input_handoff.py` | 续作时的基础检查 |
| `stage_source_blend.py` | 源 blend 的原子逐字节检查点和打包 PNG 原字节导出；`--verify-only` 在新进程里复核 |
| `audit_blend.py` | 源网格 / 骨架 / 材质 / 形态键 / 权重审计 |
| `analyze_source_bones.py`、`analyze_source_textures.py` | 源骨分类（只作提示）和贴图分析 |
| `render_source_preview.py` | 三视图预览 |
| `check_anvil_gltf_preset.py` | 把 AnvilToolkit 预设翻译成 Blender 4.2 的导出属性并做受控往返 |
| `parse_bfr_reference_meshes.py` | 解析 compact Mesh、导出 GLB、严格重解析 |
| `build_bfr_meshes_from_glb.py` | 把 GLB 编成 compact Mesh（`--input` / `--candidate`、`--templates`、`--output-dir`、`--quantization-factor`、`--allow-expand-extents`、`--expect-identity`） |
| `validate_compiled_meshbone_authority.py` | 校验 326 个 CRC 槽的 IBM 来自当前 Skeleton、433 个模板槽不变 |
| `build_karin_reversed_winding_variant.py` | 只反转三角形索引顺序的派生 GLB（`--input`、`--output`、`--report`、`--expected-input-sha256`） |
| `build_karin_texture_atlas.py`、`build_karin_priority_atlas_v11.py` | 4×4 图集（1.0）和 8×8 优先级图集（W 起） |
| `normalize_dds_dx10_alpha_mode.py` | 只改 DX10 头的 alpha mode（`--mode 0`），证明压缩数据不变 |
| `build_bfr_signed_bc5_dds.py` | 经 `R32G32_FLOAT` 写有符号 `BC5_SNORM` 法线 / specular（`--normal`、`--specular`、`--normal-strength`、`--output-dir`） |
| `build_bfr_textures_from_dds.py`、`verify_bfr_compiled_textures.py` | 把 DDS 编成 TextureMap 并独立校验 mip、填充、往返和有符号语义 |
| `scan_bfr_alpha_display_materials.py` 等 | 只读扫描同游戏的 alpha 显示 Material，生成 alpha-test 候选 |
| `validate_final_forge_payload.py` | 严格载荷校验：替换 / 保留 / 不变三类资源和包、报告、提取结果之间的一致性 |
| `selftest_bfr_multimaterial_mesh.py` | 多 primitive 写出器的自测 |
| `scan_local_bfr_feature_templates.py` | 在已提取资源里找特性模板的线索 |
| `build_private_release.py` | 确定性的私用发布目录和 ZIP（`--self-test`、`--verify`） |
| `recover_shared_heads_build24833802.py` | `24833802` 下恢复被 AW / AX 改过的共享头部行 |
| `runtime_input_bridge.ps1`、`send_runtime_key.ps1` | 实机输入桥，见 §4 |

BfrBuildTableHarness：

```powershell
& .\tools\BfrBuildTableHarness\build.ps1

dotnet .\tools\BfrBuildTableHarness\bin\manual\BfrBuildTableHarness.dll parse `
  <root_buildtable_parse.json> `
  <asset_000_00000227F7B5EC6C.bin>

dotnet .\tools\BfrBuildTableHarness\bin\manual\BfrBuildTableHarness.dll `
  null-build-table-reference `
  <patch_report.json> `
  <源 asset_000_00000227F7B5EC6C.bin> `
  <输出 asset_000_00000227F7B5EC6C.bin> `
  --resource-id 0x00000227F7B610C3
```

`parse` 要能把资源读到文件尾；`null-build-table-reference` 只允许改那一个 9 字节引用窗口（[格式研究](FORMAT_RESEARCH.md) §8.2）。

## 4. 实机输入桥

游戏以 High integrity 运行时，只能用经审计、锁定 PID 的本地输入桥 `runtime_input_bridge.ps1` 和客户端 `send_runtime_key.ps1`，
而且只在用户授权输入控制时使用。

- 指令只有 `KEY`、`CHORD`、`CLOSE`、`QUIT`；按键 / 组合键限于一个小的虚拟键白名单；
- 桥会核对固定的可执行文件路径、窗口和 PID，只开当前用户可访问的本地命名管道；
- 它是自动化辅助，不属于发布的 mod。

后期（AI / AJ 起）的构建和安装脚本一律不启动、不操作、不结束游戏，实机测试由用户手动做。
