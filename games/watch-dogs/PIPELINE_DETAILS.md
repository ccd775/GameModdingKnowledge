# 1.3.0 生产管线（ZModeler 路线）

这是 Karin 1.3.0（2026-08-05 冻结）的生产记录。2026-10-03 起，下面的 ZModeler 步骤（双绑定、L0/L1 Compound、导出、
全新进程回读）可以换成纯 Python 写出器：1.4、1.5 和 Karin_Original 0.1.2 都由写出器生成并经实机认可，见
[不用 ZModeler 生成 XBG](XBG_WITHOUT_ZMODELER.md)。1.3.0 的记录保持不变。

操作顺序和构建命令见 [角色替换流程](SOP_WATCH_DOGS_CHARACTER_REPLACEMENT.md) §6–§7，ZModeler 的 GUI 步骤见
[操作清单](ZMODELER_OPERATOR_CHECKLIST.md)。

## 1. 发布状态

- 发布版 `Karin Default Outfit Replacer 1.3.0`，只完整替换 Aiden 的默认服装「私法制裁者」；商店服装、DLC 服装、
  囚服 / 开场模型和剧情强制模型不在范围内。
- 发布目录 `dist/karin_replacer_v1_3_0/` 和同名 ZIP。工具闸门全部通过，ModManager 实际装入的文件与构建包一致，
  用户 2026-08-05 实机验收。
- 已接受的限制：少数持枪和插兜动作里有轻微手指变形。
- 发布目录和冻结记录只读：不往 1.3.0 的路径里重建或覆盖，任何资源改动都换新版本号和新发布目录。
- 构建报告为 `PASS / published`。包的副本和干净解压的 ZIP 分别冻结在 `package/`、`zip_roundtrip/` 下，两份清单都与
  发布文件逐字节一致。

## 2. 生产链

```text
用户源模型 karin_D7-E4-04_uv_optimized.blend
  -> 净化后的只读源
  -> fix_karin_v13_final_issues.py
  -> 1.3 候选 blend（发带孔精确对齐）
  -> 双马尾 / 姿态 / 脖套审计
  -> 只用漫反射的图集，双 LOD
  -> 修正朝向的 FBX
  -> ZModeler 双绑定，干净的 L0/L1 Compound
  -> raw char01.xbg
  -> GPU 缓冲区审计 + 全新进程回读
  -> 材质表改指私有中性头发材质
  -> 22 项、兼容 Living City 的工作区
  -> FAT/DAT 打包、解包比对、可复现的 ZIP
  -> ModManager 安装，实机验收
  -> 1.3.0 冻结
```

| 阶段 | 结果 |
| --- | --- |
| 发带孔对齐 | 通过；两侧误差 0.119 / 0.122 mm |
| 姿态回归 | 全部通过 |
| 脖套姿态 | 6 个姿态全部通过 |
| 双 LOD | LOD0 45,003 顶点 / 84,586 三角形；LOD1 15,828 顶点 / 28,488 三角形 |
| XBG GPU 缓冲区审计 | `PASS_CLEAN_TARGET`，`84,586 / 28,488` |
| 全新进程回读 | L0、L1 都显示完整 Karin |
| 构建报告 | `PASS / published` |
| 冻结 | `PASS / USER_ACCEPTED` |

ZModeler 场景和 XBG 的闸门（双根、只有两个 state、精确面数、没有原版三角形）见 [操作清单](ZMODELER_OPERATOR_CHECKLIST.md) §7、§9。
只看文件头和字符串不够。

## 3. 生产脚本

| 脚本 | 职责 |
| --- | --- |
| `fix_karin_v13_final_issues.py` | 1.3 最终的手部、马尾根和脖套修改 |
| `audit_karin_ponytail_hole_alignment.py` | 两侧发带孔对齐检查 |
| `diagnose_karin_v13_hand_collapses.py` | 手部受力诊断 |
| `audit_karin_v13_components.py` | 最终部件检查 |
| `apply_karin_atlas_uv.py` | 套用冻结的只含漫反射的图集 UV 布局 |
| `build_karin_modules_lod.py` | 构建 LOD0 和 LOD1 |
| `build_karin_char01_fbx_handoff.py` | 生成交接用的二进制 FBX |
| `audit_karin_char01_fbx_handoff.py` | FBX 结构和内容检查 |
| `audit_karin_xbg_mesh_buffers.py` | XBG GPU 缓冲区检查（必做） |
| `build_karin_runtime_v13.py` | 中性材质补丁、22 项工作区、FAT/DAT、解包核对、发布 ZIP |
| `build_graphickit_default_all_redirect.py` | 实际生效的数据库改由别的 mod 提供时，重建完整的兼容 Living City 的模型数据库 |
| `xbt_tool.py`、`build_xbt_pair.py` | 保留原文件头的 XBT 处理（[XBT 贴图管线](XBT_TEXTURE_PIPELINE.md)） |

更早的 `v4`、`v5`、`v6`、`v11` 脚本、原生缩放探针和往原版模型上追加网格的脚本只作诊断和来源记录保留，不再用于生产。

## 4. 贴图与材质

- 只用模型原始的漫反射 RGB。emission、glow、bloom 遮罩不烘焙、不合成进漫反射：这一版游戏用不到这些遮罩，
  合进去之后发光区域变成白色。
- 运行包带 19 个冻结的 XBT。低流和 `_high` 流分别处理，保留原 XBT 的文件头和虚拟文件名。发布构建不用
  `xbt_tool.py --force`。
- 私有中性头发材质：`graphics/_materials/droylouo-m-20260729190000-v6a.material.bin`。
- 运行时补丁只改 XBG 材质表里头发槽的路径，网格和骨架数据逐字节不变。

## 5. 运行时几何选择（Living City）

Living City 把 `A_MainCharacters.char01_Aiden` 从原版的单个 `All` 部件改成模块化的头、躯干、腿和头部配件。
所以只带 `char01.xbg` 的包能换掉全部贴图，游戏画的却还是 Aiden 的几何。

发布包带一份完整的、核对过身份的兼容 Living City 的 `graphickit_models.lib`，只把这个模型的部件列表恢复成原版已有的
`All` 部件。不要换成原版数据库、只含一条记录的增量或临时的二进制修改。

- ModManager 里 Karin 必须排在 `Living_City` 上方。
- 不需要替换 `items.lib`、`graphickit_parts.lib`，也不需要模块化服装的 XBG。
- 这份数据库重定向兼容的是 Living City 2.9.3。

## 6. 运行包内容

内部工作区正好 22 个文件：

- 1 个 `char01.xbg`
- 19 个冻结的 XBT
- 1 个私有中性头发材质
- 1 个完整的兼容 Living City 的 `graphickit_models.lib`

ModManager ZIP 外层正好三个文件：`karin_replacer.dat`、`karin_replacer.fat`、`modconfig.json`。

不要放进源 BLEND / FBX / Z3D、PNG 预览、ZModeler 导入导出用的附加文件、骨架导出、自发光贴图、无关的数据库或其他服装。

## 7. 发布与回滚

运行时失败时，用同一个 `friendlyId` 重装 `dist/karin_replacer_v1_2_0.zip`，仍排在 Living City 上方；不改原版 FAT/DAT，
不动用户的其他 mod。步骤见 [部署与回滚](DEPLOYMENT_WATCH_DOGS_KARIN.md)。
