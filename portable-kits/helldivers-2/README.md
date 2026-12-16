# HD2 便携包

先读 [快速开始](../../games/helldivers-2/QUICKSTART.md) 和 [资源合同](../../games/helldivers-2/02_HD2_Resource_Contracts.md)。本包有五个脚本，其中 `stingray_archive.py` 是另外四个共用的库。

```powershell
python portable-kits/helldivers-2/scripts/inspect_patch.py ../MyMod/Ref/example.patch_0 --report ../MyMod/Work/inventory.json --extract-non-streaming-textures ../MyMod/Work/textures
python portable-kits/helldivers-2/scripts/collapse_lut_rows.py --source-dds ../MyMod/Work/native-lut.dds --source-row 3 --output-dds ../MyMod/Work/collapsed.dds --report ../MyMod/Work/lut.json --selection-reason "目标 Piece 行审计"
python portable-kits/helldivers-2/scripts/inject_runtime_lut.py --source-patch ../MyMod/Ref/example.patch_0 --mapping ../MyMod/Work/lut-map.json --output-patch ../MyMod/Work/candidate.patch_0 --dry-run
python portable-kits/helldivers-2/scripts/copy_unit_uv_channels.py --help
```

- `inspect_patch.py`：要求 `.patch_N`、`.gpu_resources`、`.stream` 三件套齐全；检查 TOC、类型分组、索引、资源键和数据范围，
  以及是否符合已观察到的 AQ 连续布局（类型分段、主 payload 都连续）。可以提取非流式的 DX10 TextureMap DDS。
- `collapse_lut_rows.py`：只接受 23×8、5 级 mip、DXGI 格式 10、共 2076 字节的 LUT；保留 header，每级 mip 的所有行都换成同一个审计过的源行。
  命令里的第 3 行只是示例，新格式要重新审计。
- `inject_runtime_lut.py`：mapping 文件要有 `schema`（值为 `hd2-runtime-material-lut-map-v1`）、`armor_kit`、`armor_set_snapshot_sha256`、
  `expected_source_hashes`、`targets`；每个 target 给出原生 / 源 DDS、ID 和归属证据。字段和校验见脚本里的 `validate_mapping_identity`、
  `validate_source_hashes`、`main`。先 `--dry-run`，再写新的三件套。
- `copy_unit_uv_channels.py`：要用所选 HD2SDK 支持的 Blender 运行；必填 `--sdk-dir`、输入三件套的 SHA-256、`--material-id` 和源 / 目标 UV。
  把 UV0 复制到 UV1 / UV2 只有在 shader 语义匹配时才合理，不能拿它自动修所有 splat 问题。

便携测试覆盖纯 Python 的 archive 和 LUT 部分，没有跑 SDK 的 Unit 编译，也没有进游戏任务。工具来源见 [工具来源](../../references/TOOL_SOURCES.md)。
