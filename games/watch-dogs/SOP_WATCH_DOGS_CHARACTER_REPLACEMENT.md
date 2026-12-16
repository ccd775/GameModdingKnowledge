# 角色替换流程（Karin）

蓝白 Karin（`karin_replacer`）的长线流程：1.3.0 走 Blender → FBX → ZModeler → XBG，1.4 起 ZModeler 这一步换成纯 Python
写出器。从 VRM 直接构建的 Karin_Original 见 §5.3。项目工作区（`.work/`、`pipeline/`）不公开，文中只保留构建仍依赖的几个路径。

## 1. 交付范围

- 《Watch Dogs》（2014，PC）。
- 只完整替换默认服装「私法制裁者」对应的 `char01.xbg`。1.3.0 不含商店换装、DLC、囚服、开场和剧情强制模型；
  1.6.0 起剧情强制模型也换成 Karin。
- 运行包用 NexusTools ModManager 的独立 FAT/DAT，不覆盖原版档案。
- 数据库重定向兼容 Living City 2.9.3，Karin 排在 `Living_City` 上方，原因见 [1.3.0 生产管线](PIPELINE_DETAILS.md) §5。
- 漫反射只用原始 RGB，emission、glow、bloom 遮罩不合进漫反射（[1.3.0 生产管线](PIPELINE_DETAILS.md) §4）。

## 2. 版本

| 版本 | 日期 | 改动 | 结果 |
| --- | --- | --- | --- |
| 1.0.0 | — | 首个完整替换基线 | 冻结（历史） |
| 1.2.0 | — | 比例、鞋底、头发材质和基础动态 | 实机通过；冻结，是 1.3.0 的回滚点 |
| 1.3.0 | 2026-08-05 | 1.2 遗留的双马尾首端、脖套动态和手部权重 | Blender、FBX、ZModeler、XBG、FAT/DAT、ModManager 各道哈希检查和实机动作检查通过，用户实机验收。手部明显改善，但少数持枪或插兜动作仍有轻微手指变形，作为已接受的限制保留，不阻断发布 |
| 1.4 | 2026-10-03 | 写出器代替 ZModeler；手指、脚跟的支点修正（§4.2） | 用户实机认可手指和脚跟 |
| 1.5 | 2026-10-03 | 两侧锁骨各缩短 4 cm，手臂居中（§4.3） | 用户实机认可：肩宽明显改善，骨架修改在游戏中生效；肩到上臂的过渡还略不自然 |
| 1.6.0 | 2026-10-06 | 次级物理（[char01 物理](PHYSICS.md)） | 用户实机验收并发布 |
| 1.6.1-test | 2026-10-10 | 私有头部材质（[Windy City II 兼容](WINDY_CITY_2_COMPAT.md)） | 从发布包生成，除头部外逐字节不变 |
| 1.7.0-test | 2026-10-24 | 用 `xbg_face.py` 加面部表情（[面部表情](FACE.md)） | 只有离线验证 |

## 3. 输入

- 用户源模型：`karin_D7-E4-04_uv_optimized.blend`。
- 净化后的源：`04_hair_subfloat_seam_repaired.blend`。
- 骨映射：`source_to_target_mapping.csv`。
- 原版 `char01.xbg`（模板），以及 ZModeler 导入、导出要用的三个附加文件 A/B/C。
- 私有中性头发材质：`droylouo-m-20260729190000-v6a.material.bin`。
- 兼容 Living City 的 `graphickit_models.lib`。

这些输入都记了 SHA-256，只读。破坏性处理输出到新的版本化路径，并核对输入的哈希没有变。

## 4. Blender 侧的修复合同

### 4.1 1.3 的修复（`fix_karin_v13_final_issues.py`）

- 手部保留同一手指相邻两节的渐变；不给 `Meta` 骨直接权重，不跨左右手分配权重；手部最多 4 个影响。
- 掌指连接处用四圈衰减的 `Hand` 混合：`0.8 / 0.6 / 0.4 / 0.2`。
- 双马尾整体 Z 位移固定为 `-0.03627 m`。两侧都要落在各自 62 个顶点的绿色发带孔内，按源模型归一化的误差
  `<= 0.5 mm`（最终两侧 0.119 / 0.122 mm）。
- 脖套高度缩放 `0.76`，后上缘再降 `0.010 m`；`Head` 权重上限 `0.20`，`Spine2` 权重上限 `0.25`。
- 1.3 不再改 1.2 已认可的身体比例、鞋底高度、头发 / 尾巴的中性材质和只用漫反射的贴图。

### 4.2 支点修正（1.4，`v14_fix.py`）

交接 FBX 时的方向修正步骤，用骨架空间的骨骼头 Y 在网格空间里做镜像，而两个空间的 Y 方向相反。结果每个顶点前后偏移
`−2·Σw·headY`：手指偏离指骨，握持时扭曲、拉长；脚相对小腿前移 7.3 cm。

`v14_fix.py` 只在手链（以 `Hand` 为锚）和脚链（以 `Calf` 为锚）内局部撤销这个偏移，头、颈和项圈不变。
**以后从 Blender 重新导出交接 FBX 时都要重新应用这一修正**（现在用 §4.3 的 `build_v15.py`），否则问题会复现。

### 4.3 缩短锁骨、手臂居中（1.5，`v15_fix.py`）

重定向把肩关节钉在 Aiden 的位置（上臂骨间距 0.373 m），Karin 的肩宽看起来像成年男性；手臂也带着 §4.2 的支点偏移
（上臂网格在骨骼前方约 5 cm）。`v15_fix.py` 做两件事：

- 手臂整棵子树以锁骨为锚撤销偏移，取代 `v14_fix` 的手链规则；手指相对手掌不变。
- **修改 XBG 骨架**：两侧锁骨各缩短 4 cm，上臂骨间距变成 0.293 m，和游戏自带的女性身体骨架
  `com_f_tor_completebody01` 的 0.287 m 相当；受影响的逆绑定矩阵和网格同步更新。

这是本项目第一次改骨架。依据是女性 NPC 的身体自带比例不同的同名骨架，并且能被 Aiden 的动作驱动；1.5 在实机确认了
骨架修改生效。以后重新导出时，用 `build_v15.py` 代替 `build_v14.py`。

## 5. XBG 的几条路线

### 5.1 写出器（1.4 起）

纯 Python 写出器从 FBX 生成 `char01.xbg`，代替 §6 的第 5–9 步。工具侧用 v1.3、v1.2、v4 三份 FBX 生成 XBG，
与对应的 ZModeler 输出逐角点比对：位置差 ≤ 0.06 mm，法线差 ≤ 1 字节；回读精确，GPU 缓冲区审计为 `PASS_CLEAN_TARGET`。
格式、合同和检查步骤见 [不用 ZModeler 生成 XBG](XBG_WITHOUT_ZMODELER.md)，命令见[便携包](../../portable-kits/watch-dogs/README.md)。
调色板长度和模板不同时，注意矩阵表的 16 字节对齐（同一文档 §3 第 1 条）。

### 5.2 ZModeler（1.3.0 及以前）

§6 的第 5–9 步，GUI 细节见 [ZModeler 操作清单](ZMODELER_OPERATOR_CHECKLIST.md)。保留作对照。

### 5.3 VRM 直接构建（Karin_Original）

源模型 `Mods/Shared/Models/Optimized/Karin_Original/Karin(Clone).vrm`，全流程用 Python 完成（项目目录 `.work/karin_original/`），
不需要 Blender、ZModeler 或 texconv。做法与蓝白 Karin 相反：骨架贴合模型，不把网格拉到 Aiden 的骨架上。

- 整体缩放到 Aiden 的腿长，摆成 Aiden 的绑定姿势。
- `char01` 的关节移到她的关节位置，骨骼朝向保持 Aiden 的；`Pelvis` 到 `Spine2` 保持 Aiden 的位置。
- 权重按人形骨骼映射，扭转骨比例沿用旧 Karin 的。
- 贴图装进同样的 4 个材质槽和 19 个 XBT 文件。

它是独立的 mod（`friendlyId` 为 `karin_original_replacer`，pack 为 `karin_original`），和 `karin_replacer` 替换同一批文件，
二者只能启用一个。

| 版本 | 问题 | 修复 |
| --- | --- | --- |
| 0.1.0 | 读档到一半崩溃：写出器照抄模板的补零，调色板从 66 变成 70 根骨后矩阵表偏了 8 字节 | 0.1.1：`xbg_codec.encode` 重新计算补零 |
| 0.1.1 | 能进游戏，但瞳孔盖住眼睑、偏向鼻子：面部动画把眼骨的局部位置重置为 Aiden 的，带 30% 眼骨权重的瞳孔被拉到眼睑前 | 0.1.2：瞳孔权重归到 `Head`，2026-10-03 实机确认修好 |

格式细节和结论见 [不用 ZModeler 生成 XBG](XBG_WITHOUT_ZMODELER.md) §3–§5；后来的通用 VRM 构建器见便携包。

## 6. 生产与检查顺序（FBX 路线）

1. 从冻结的 1.2 候选运行 `pipeline/fix_karin_v13_final_issues.py`；输出不覆盖源 blend。
2. 运行 `pipeline/audit_karin_ponytail_hole_alignment.py`、姿态检查和脖套姿态检查。
3. 套用只含漫反射的图集，构建双 LOD；UVSet1、材质、骨架和拓扑都不能变。
4. 导出 binary FBX 7400：`global_scale=0.01`、`-Z Forward / Y Up`、EDGE smoothing、423 根骨、四个原版材质、
   Color1、自定义法线、每个顶点最多 6 个权重。
5. ZModeler 导入：Axes `1.000`、Geometry `1.000`、axis system `Blender`；不要再乘 `0.01`。
6. 两个新 LOD 分别绑定原 `char01.skel`，删掉旧的原版几何，再建一个只有 `L0` / `L1` 的全新 `char01.mesh` Compound。
7. 根节点恰好是 `char01.skel` 和粗体的 `char01.mesh`；不能留下 `Pelvis`、独立 LOD、原版分支或第三个 state。
8. 导出后跑 GPU 缓冲区审计：必须正好是 `84,586 / 28,488`，没有原版的索引序列和三角形。
9. 在全新的 ZModeler 进程里回读 XBG，L0、L1 都显示完整 Karin。验证场景关闭时不保存。
10. 运行包正好 22 项：1 个 XBG、19 个只含漫反射的 XBT、1 个私有材质、1 个完整的 `graphickit_models.lib`
    （[1.3.0 生产管线](PIPELINE_DETAILS.md) §6）。

写出器路线把第 5–9 步换成写出器、逐值回读和 GPU 缓冲区审计（§5.1）。

## 7. 运行包构建（1.3.0）

候选构建：

```powershell
python pipeline\build_karin_runtime_v13.py `
  --raw-xbg .work\zmodeler_production\karin_char01_v13_hole_exact_final\output\graphics\characters\char\char01\char01.xbg `
  --expected-raw-xbg-sha256 $RawXbgSha256 `
  --staging-only
```

实机检查通过后发布：

```powershell
python pipeline\build_karin_runtime_v13.py `
  --raw-xbg .work\zmodeler_production\karin_char01_v13_hole_exact_final\output\graphics\characters\char\char01\char01.xbg `
  --expected-raw-xbg-sha256 $RawXbgSha256 `
  --publish --replace-staging
```

`$RawXbgSha256` 是冻结记录里 raw XBG 的哈希。构建器遇到以下情况直接拒绝：raw XBG 哈希不符、文件数变了、出现未知文件、
XBG 审计失败、打包和解包对不上、发布路径已存在。

- 1.3.0 已发布并冻结：不要为了「重建验证」删除或覆盖 `dist/karin_replacer_v1_3_0{,.zip}`，也不要对当前 `dist` 路径重跑发布命令。
  后续改动用新版本号和新发布目录。
- 这个构建器仍从 `.work/runtime_probe_build/karin_replacer_v1_1_0_v3j/workspace/` 继承 19 个冻结的漫反射贴图、私有材质和数据库。
  只要它还是恢复路径，就不要删这个目录。

## 8. ModManager 安装与实机检查

安装步骤见 [部署与回滚](DEPLOYMENT_WATCH_DOGS_KARIN.md)。装包测试时另外核对 ModManager 实时临时目录里的
DAT、FAT 和 config 与构建包逐字节一致；从 ModManager 启动游戏，只装备默认服装「私法制裁者」。

- **基础检查**：读档、待机、转身、前后行走；完整的 Karin、朝向和 LOD 都正常。
- **1.3 的重点**：
  - 手枪和步枪握持：不能有掌面爆开、手指大面积分层或严重反折。
  - 插兜和手机：指尖不能远远爆出；少数姿态里的轻微手指变形是 1.3 已接受的限制。
  - 双马尾首端：正面、背面、侧面都从绿色发带孔内起始。
  - 脖套：待机、跑动低头、抬头和转头时不过度拉伸，不和后脑、后发明显穿插。
- **回归检查**：鞋底、体态、头发 / 尾巴亮度、漫反射颜色，以及跑、跳、翻越、攀爬、驾驶都不能退化。

剧情强制切换到非默认模型只记录，不算本轮失败。默认服装出现 Aiden 的几何、崩溃、倒着走、手掌爆开、马尾根明显偏离孔位、
脖套严重穿模，都算回归失败。

## 9. 恢复与回滚

1. 恢复任务先读本文、[ZModeler 操作清单](ZMODELER_OPERATOR_CHECKLIST.md) 和最新的构建 / 冻结报告。
2. ZModeler 只开一个 Build 1244 实例；存档点只读，工作副本必须独立。
3. 磁盘证据和文档冲突时，以哈希核对通过的最新存档点和审计报告为准，并马上修正文档。
4. 1.3 在实机出问题：在 ModManager 里用同一个 `friendlyId` 安装冻结的 `dist/karin_replacer_v1_2_0.zip`，仍排在 Living City 上方。
5. 测试前的备份在 `.work/runtime_test_backups/v13_preinstall_20260805/`。回滚不动 Living City、原版档案和用户的其他 mod。

## 10. 规矩

通用规矩见 [Agent 入口](AGENTS.md)。这条路线另外的：

- 不编辑源 blend、原版模板、只读存档点和原版 DAT/FAT：它们是回到任何一步的起点。
- 不从别的 XBG 借来历不明的附加文件；附加文件只给 ZModeler 用，不进运行包。
- 不把替换网格拖进还含原版几何的旧 Compound（原因见 [操作清单](ZMODELER_OPERATOR_CHECKLIST.md) §7）。
- 不凭「看得见」「日志无 error」或文件头判断 XBG 合格：GPU 缓冲区审计和全新进程回读缺一不可。

## 11. 保留与清理

长期保留：不可变输入、1.2 / 1.3 的发布物和冻结记录、`.work/v13/` 下的 1.3 候选（35）和审计结果（38–42）、最终的图集 /
LOD / FBX / Z3D / XBG、最小的全新进程回读证据、构建审计和实机证据。

1.3 已正式冻结，可以删除被替代的重型候选、重复预览、临时对位渲染、ZModeler 逐次点击的截图和 `pipeline/__pycache__`。
不要批量改写历史审计，也不要删当前构建仍引用的 v1.1 v3j 工作区（§7）。最终用户的安装说明见 [部署与回滚](DEPLOYMENT_WATCH_DOGS_KARIN.md)。
