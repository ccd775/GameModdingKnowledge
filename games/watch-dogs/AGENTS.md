# Agent 入口（Watch Dogs）

先读 [README](README.md)，再按当前问题进入对应文档：写 XBG、改骨架看 [不用 ZModeler 生成 XBG](XBG_WITHOUT_ZMODELER.md)，
物理看 [char01 物理](PHYSICS.md)，表情看 [面部表情](FACE.md)，装了 WC2 脸发黑看 [Windy City II 兼容](WINDY_CITY_2_COMPAT.md)，
蓝白 Karin 的长线流程看 [角色替换流程](SOP_WATCH_DOGS_CHARACTER_REPLACEMENT.md)，贴图看 [XBT 贴图管线](XBT_TEXTURE_PIPELINE.md)。
命令在[便携包](../../portable-kits/watch-dogs/README.md)。ZModeler 从 2026-10-03 起不再需要，
[操作清单](ZMODELER_OPERATOR_CHECKLIST.md) 只作历史和对照。

## 接手一个新任务前

1. 分清是哪个包：蓝白 Karin（`karin_replacer`，FBX 交接）、Karin_Original（`karin_original_replacer`，VRM 构建器）
   还是 City Noir（VRM 构建器）。它们替换同一批文件，ModManager 里同一时间只能启用一个。
2. 看 ModManager 的启用状态和顺序：Karin 排在 `Living_City` 上方。不要删除、禁用或重排用户的其他 mod。
3. 确认模板：写出器和 VRM 构建器的模板 XBG 必须是 ZModeler 布局，加物理还要带 Aiden 原版物理块。
   本项目用的是 1.3.0 包里的 `E886A8DB` 条目。
4. 项目工作区里磁盘证据和文档冲突时，以哈希核对过的最新存档点和审计报告为准，并马上修正文档。

## 硬性规矩（本项目已付过学费）

- **调色板长度和模板不同时，确认矩阵表起点 `% 16 == 0`。** Karin_Original 0.1.0 照抄了模板的补零，调色板从 66 变成
  70 根骨后矩阵表偏了 8 字节，游戏在读档进度条过半时崩溃。旧 Karin 各版调色板都是 66，所以一直没暴露。
- **写完 XBG 必须回读并做 GPU 缓冲区审计。** 文件头、字符串、「预览看得见」「日志无 error」都发现不了 GPU 缓冲区里
  混进了原版三角形（ZModeler 路线把替换网格拖进旧 Compound 时就会这样）。
- **不要只在 XBG 里挪面部骨骼。** 面部动画会把它们重置回 Aiden 的位置；Karin_Original 0.1.1 的瞳孔因此被拉到眼睑前，
  成了斗鸡眼。要挪就同时改 dpdx（见 [面部表情](FACE.md)），不做表情时脸只蒙皮到 `Head`。
- **FBX 路线从 Blender 重新导出时，重新应用支点修正**（用 `build_v15.py`，不是 `build_v14.py`）。方向修正步骤把两个
  Y 轴方向相反的空间混用，不修的话手指偏离指骨、脚相对小腿前移约 7 cm（见 [角色替换流程](SOP_WATCH_DOGS_CHARACTER_REPLACEMENT.md) §4）。
- **漫反射只用原始 RGB。** 把 emission、glow、bloom 遮罩合进漫反射后，发光区域在游戏里变白。
- **头部用私有材质和私有贴图。** 改写 Aiden 头部材质的 mod（WC2）排在上方时，共用原版路径的脸会发黑；
  即使替换包也覆盖同名贴图，排在上方的 WC2 照样胜出。
- **物理节点的挂点序号不能越界。** 越界的节点不被模拟。早期尾巴和裙子不动，就是自由节点用了 `0x10000`，而挂点列表只有一项。
- **每个二进制候选写到新的版本化路径。** 存档点只读，失败的结果留作证据，不覆盖。
- **已发布的版本不重建、不覆盖。** 改了任何资源就换新版本号和新发布目录；回滚靠的是冻结的上一版包。
- **不改原版 DAT/FAT，不动用户的其他 mod。** 替换全部走 ModManager 的独立 FAT/DAT，卸载和回滚只在 ModManager 里换 Karin 这一项。
- **ZModeler、ModManager 和游戏的键鼠操作用 `control-special-windows-apps`。** ZModeler 同时只开一个 Build 1244 实例；
  不记录、不复制 ZModeler 许可证、Ubisoft 账号等凭据。
- **不要声称实机通过。** 结构检查、回读和离线渲染全部通过也只是 `offline-accepted`；实机只看过读档，就只能写到读档。

## 报告口径

结论归到 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 之一。实机结论写明版本和看过的范围。
历史失败不删除；后来的证据只用于收窄旧结论的适用范围。
