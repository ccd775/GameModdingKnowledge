# Watch Dogs（看门狗，2014）

## 范围

这里整理 PC 版《Watch Dogs》（2014）主角 Aiden（`char01`）角色替换的可复用合同。替换的是 Aiden 的默认服装
「私法制裁者」，1.6.0 起也替换剧情强制模型；商店服装和 DLC 服装不在范围内。

| 交付 | 内容 | 最高证据级 |
| --- | --- | --- |
| Karin 1.3.0（2026-08-05） | 用户源模型 `karin_D7-E4-04_uv_optimized.blend` 经 Blender → FBX → ZModeler Compound → XBG → XBT/FAT/DAT → ModManager 生产；修了双马尾孔位、脖套动态和手部权重 | `runtime-confirmed`：用户实机验收；少数持枪、插兜动作有轻微手指变形，作为已知限制接受 |
| Karin 1.4、1.5（2026-10-03） | 纯 Python 写出 XBG，不再用 ZModeler；1.4 修正手指和脚跟的支点偏移，1.5 缩短锁骨、收窄肩宽 | `runtime-confirmed`；1.5 肩到上臂的过渡还略不自然 |
| Karin_Original 0.1.2（2026-10-03） | 从 VRM 直接构建，骨架贴合模型；之后整理成配置驱动的通用 VRM 构建器 | `runtime-confirmed`，只限读档、脸和眼睛 |
| Karin 1.6.0（蓝白服装）、Karin_Original 1.0.0（2026-10-06） | 次级物理：双马尾、尾巴、耳朵、头发、发带用链，大衣或裙子挂到模板自带的大衣布料上；剧情强制模型（开场、受伤带血、囚服、车祸）也换成 Karin | `runtime-confirmed`：用户实机验收并发布 |
| Karin City Noir 0.1.0–0.1.2（2026-10-07，试验） | 夹克用大衣布料改成披肩；构建器新增骨链悬挂、权重改挂、按槽位重排 UV 岛、加大漫反射 | 用户实机三轮：夹克跟随身体运动，跑动摆臂时手肘从披肩里穿出；重排 UV 后尾巴贴图正常；发带「镂空」未解决 |
| 私有头部材质（2026-10-10） | 与 The Fall of Windy City II（WC2）兼容：头部改用私有材质和私有贴图 | 实机测试：Karin_Original 1.0.1-test 装与不装 WC2 1.1.2 时脸都正常 |
| 面部表情（2026-10-24） | 改写面部定义 `char01_facial_definition.dpdx`，作为新条目打进包，眨眼、视线、张嘴跟随游戏的面部动画 | 实机一轮（Karin_Original 1.1.0-test）：嘴会动，眨眼闭不严，眼珠几乎不动；修正版（Karin_Original 1.1.1-test、蓝白 Karin 1.7.0-test）只有 `offline-accepted` |

开场过场和车祸闪回是预渲染视频，换不了。游戏 build 没有记录；文中的偏移、骨数和参数都是这份 PC 安装上的快照
（`build-sensitive` 或 `case-derived`）。ModManager 要满足 `minTntVersion 1.1.1`。

本作的主要贡献：

- **不用 ZModeler 写 XBG。** 以游戏已接受的 `char01.xbg` 为模板，原样保留材质表、骨架、逆绑定矩阵表和物理块，
  只重写调色板、LOD 表和 GPU 缓冲区。ZModeler 3 每台设备只有几天试用，旧路线难以长期维持。
- **矩阵表按文件绝对偏移 16 字节对齐。** 调色板长度一变就要重算矩阵表前的补零；照抄模板的补零会让矩阵表偏 8 字节，
  游戏在读档进度条过半时崩溃。
- **身体骨骼用 XBG 里的绑定位置，面部骨骼不用。** 缩短锁骨能在实机收窄肩宽，所以新模型让骨架贴合模型，不把网格拉到
  Aiden 的骨架上。`Facial_Hook` 下的骨骼由面部定义 dpdx 重建：要挪它们，就同时改 dpdx 里的静止平移，并把 dpdx
  作为新条目打进包；不做表情时脸只蒙皮到 `Head`。
- **物理块可以改写。** 节点 flags 的高 16 位是挂点序号，越界的节点不被模拟。链只跟随挂点骨骼的转动，匀速跑动时不会往后飘；
  大衣布料的静止形状取自粒子的绑定位置，可以外推和改挂；短裙要整块挂到胯部。
- **Living City 会让替换只剩贴图。** 它把 Aiden 改成模块化部件，只带 `char01.xbg` 的包会出现「贴图换了、几何还是 Aiden」。
  包里要带只把 Aiden 恢复成 `All` 部件的完整 `graphickit_models.lib`，Karin 排在 `Living_City` 上方。
- **头部用私有材质和私有贴图。** WC2 改写了 Aiden 的头部材质，共用这份材质的替换模型会按自己的 UV 去采样 Aiden 的贴图，脸发黑。

## 核心方法

- XBG 写出器有两种输入：FBX（蓝白 Karin，在 Blender 里做完修正后交接）和 VRM（Karin_Original、City Noir）。
  VRM 构建器一条命令从 VRM + 配置文件 + 已有的 char01 底包生成 XBG、XBT 和 ModManager 包；材质分槽、次级骨链、
  物理和表情都写在配置里。
- 写完做两道检查：逐值回读（`READBACK PASS`）和 GPU 缓冲区审计。ZModeler 路线对应的是全新进程回读加 GPU 审计。
  日志无 error、预览看得见都不能代替这两道检查。
- 贴图只用源模型的原始漫反射 RGB，emission、glow、bloom 遮罩单独处理、不合进漫反射。低流、高流 XBT 分别保留原文件头，
  注入尺寸和 mip 链匹配的 DDS；不用 texconv 时用 Pillow 逐级做 DXT 编码。
- 运行包只带声明过的 XBG、XBT、私有材质和兼容数据库，走 ModManager 的独立 FAT/DAT，不覆盖原版档案，也不动用户的其他 mod。
- 每个二进制候选写到新的版本化路径；发布包冻结后不再覆盖，运行时失败就回滚到上一个冻结包。
- 上实机前先离线渲染预览，对可疑部位模拟游戏会施加的骨骼变化（例如面部骨骼位置被重置），省一轮实机。
- ZModeler 路线保留作历史和对照：干净的双 LOD Compound，根层只有 `char01.skel` 和 `char01.mesh`，state 只有 `L0` / `L1`；
  FBX 导入时 axes、geometry 都是 `1.000`，axis system 选 Blender。

## 证据纪律

沿用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` / `runtime-confirmed`。
本作的实机证据来自用户验收和实机测试，每条只到写明的范围。例如 Karin_Original 0.1.2 只确认了读档、脸和眼睛，
脚是否悬空、双手持枪、尾巴和裙子穿模都没有单独确认（见 [不用 ZModeler 生成 XBG](XBG_WITHOUT_ZMODELER.md) §6）。

## 阅读入口

- [Agent 入口](AGENTS.md)：接手前核对项与硬性规矩
- [不用 ZModeler 生成 XBG](XBG_WITHOUT_ZMODELER.md)：模板 + 重写网格、文件布局、顶点格式、骨架修改、被推翻的假设
- [char01 物理](PHYSICS.md)：物理块格式、链和大衣布料的实测行为、参数、披肩
- [面部表情](FACE.md)：面部定义 dpdx 的格式与控制、平移眼睑、视线
- [Windy City II 兼容](WINDY_CITY_2_COMPAT.md)：私有头部材质和单文件贴图
- [角色替换流程](SOP_WATCH_DOGS_CHARACTER_REPLACEMENT.md)：Karin 的版本轨迹、修复合同、生产顺序、实机检查与恢复
- [1.3.0 生产管线](PIPELINE_DETAILS.md)：ZModeler 路线的发布记录：脚本、贴图与材质、Living City 数据库、运行包内容
- [ZModeler 操作清单](ZMODELER_OPERATOR_CHECKLIST.md)：历史路线的 GUI 步骤和检查
- [XBT 贴图管线](XBT_TEXTURE_PIPELINE.md)：低流 / 高流配对、模板审计、两种编码方式
- [部署与回滚](DEPLOYMENT_WATCH_DOGS_KARIN.md)：ModManager 安装、升级、回滚与排障
- 命令：[便携包](../../portable-kits/watch-dogs/README.md)

## 公开边界

本目录只有文档，不含源模型、模板 XBG、游戏资源、提取出的原生文件或发布包。XBG 写出器、VRM 构建器、物理、表情和打包脚本在
[便携包](../../portable-kits/watch-dogs/README.md)；1.3.0 的生产脚本（`pipeline/`）和 ZModeler 工程留在项目工作区，
这里只记录脚本职责、方法、结论和被推翻的假设。
