# ZModeler 操作清单（Karin 1.3 的 `char01` Compound）

2026-10-03 起 ZModeler 不再是必需工具：纯 Python 写出器直接生成 `char01.xbg`，1.4、1.5 和 Karin_Original 0.1.2 都由它写出
并经实机认可，见 [不用 ZModeler 生成 XBG](XBG_WITHOUT_ZMODELER.md)。本清单记录 1.3.0 的 ZModeler 路线，供复现、核对和对照。

## 1. 用途

复现或核对默认服装「私法制裁者」的最终 `char01.xbg`。1.3.0 的双 LOD Compound、GPU 缓冲区审计、全新进程回读、
ModManager 安装和实机验收都已完成，没有做到一半的 GUI 步骤。商店服装、囚服、开场和剧情强制模型不在范围内。

- 工具：ZModeler 3.3.1 Build 1244。
- 下文的 `input/`、`project/`、`output/`、`audit/` 都相对于项目工作区里 1.3 最终版的 ZModeler 生产根
  （`.work/zmodeler_production/karin_char01_v13_hole_exact_final/`）。

## 2. GUI 规矩

1. 所有键鼠操作用 `control-special-windows-apps`。
2. 生产期间只开一个 ZModeler 实例，不要并行启动第二个。
3. 启动、关掉模态窗口或重启进程后，重新查找窗口句柄；输入前后都用 mss 截图确认。
4. 坐标只取自最新截图。长路径先由外部写进剪贴板，再发送 `Ctrl+A`、`Ctrl+V`。
5. 不记录、不复制许可证、Platform ID、Ubisoft 账号或任何凭据。
6. 出现许可证被拒（license denial）、空白渲染或进程不对时，先关掉错的实例，不在没确认的窗口里继续操作。
7. 不用 autosave 覆盖生产存档点。

## 3. 输入与恢复点

唯一可以导入的 FBX 是修正过朝向的 `karin_char01_scale001_orientation_fixed.fbx`：

- binary FBX 7400，423 根骨，四个原版材质槽（导出参数见 [角色替换流程](SOP_WATCH_DOGS_CHARACTER_REPLACEMENT.md) §6 第 4 步）；
- LOD0：45,003 顶点 / 84,586 三角形；
- LOD1：15,828 顶点 / 28,488 三角形。

恢复点（ZModeler 的 `.z3d` 存档点；下文的「工作副本」指从存档点复制出来、可以写的 `.z3d`）：

- 双绑定存档点：`project/char01_karin_v13_double_bound_checkpoint.z3d`。
- 最终 Compound 存档点：`project/char01_karin_v13_final_compound_checkpoint.z3d`，只读，不直接编辑。
- 最终 raw XBG：`output/graphics/characters/char/char01/char01.xbg`。

原版 XBG 的三个附加文件 A/B/C 只用于 ZModeler 导入、导出，必须取自本生产根的 `input/`，不进 mod 包。

## 4. 每次复现前

- [ ] 当前只有一个已授权的 Build 1244 进程。
- [ ] FBX、原版模板、双绑定存档点和最终存档点的哈希都对得上。
- [ ] 最终存档点保持只读；任何修改都从独立的工作副本开始。
- [ ] 输出只指向本生产根，不指向游戏目录、`refer/` 或原版资源。
- [ ] 已经读过本次步骤的成功条件和失败时的恢复点。

身份或哈希对不上就停下，不在 GUI 里猜着修。

## 5. FBX 导入与材质合并

1. 在空场景里导入上面那份 FBX。
2. 固定 `Rescale Axes=1.000`、`Rescale Geometry=1.000`、`Convert axis system=Blender`。
3. 不再乘 `0.01`，不改对象名、材质顺序或骨架。
4. 导入后应出现 `Pelvis`、`char01.mesh LOD0_REBUILT` 和 `char01.mesh LOD1_REBUILT`。
5. 把导入的暂存内容合并到含原版 `char01` 的工作副本时，`Merge Collisions` 固定为：
   - `Materials = Use from Scene`
   - `Objects = Autoresolve (rename)`
6. 新 LOD 只能用原版的四个材质槽，不能出现 `Material.001`、`[1]` 或 Default 面分配。

## 6. 双 LOD 绑定

LOD0 和 LOD1 各做一次：

1. 只显示原 `char01.skel` 和当前目标 LOD，隐藏旧 `char01.mesh`、独立的 `Pelvis` 和另一个 LOD。
2. 清掉旧 mark，在两脚之间的根部选中完整的 Skeleton Base；整副骨架一起高亮才算选中。
3. 重新显示目标 LOD，执行 `Rigging > Skeleton > Skin Bind`。
4. 日志必须明确写出当前 LOD 已与 `char01.skel` 绑定。出现单根 `Ph_...`、另一个 LOD、`already bind` 或 missing mark 都算失败。
5. 两个 LOD 都成功后，另存为新的双绑定工作副本；不要覆盖只读存档点。

## 7. 建立全新 Compound

1. 从双绑定存档点建一个可写的工作副本。
2. 删掉旧的原版 `char01.mesh` 和独立导入的 `Pelvis`；保留原 `char01.skel` 和两条已绑定的 LOD。
3. 选中 LOD0，激活全局 `L0`，在 Structure 页执行 `Convert to Compound`。
4. 把新 Compound 准确命名为 `char01.mesh`。
5. 点 Compound 标题旁的小锁图标，固定 Structure 的目标。
6. 激活全局 `L1`，把 LOD1 拖进空的 L1 state；源 LOD 的根应该随之消失。
7. state 列表只能有 `L0`、`L1`，不能出现第三个 state。
8. 分别激活 L0、L1，确认两者都显示完整 Karin，没有放射状碎片、空 state 或叠着原版几何。
9. 最终 Hierarchy 的根层恰好是：
   - `char01.skel`
   - 粗体的 `char01.mesh`
10. 不能留下独立的 `Pelvis`、`LOD*_REBUILT`、原版分支或无名根。
11. 保存工作副本，复制成新的只读存档点，记下大小和 SHA-256。

不要把替换网格拖进还含原版几何的旧 Compound：原版三角形会被追加到两个 GPU 缓冲区里，从文件头和预览上都看不出来。

## 8. 隔离导出 XBG

1. 输出固定为 `output/graphics/characters/char/char01/char01.xbg`。
2. 用 Watch Dogs XBG 过滤器；不勾 `Create .skeleton`，不改缩放、轴向、LOD 或材质选项。
3. 输出目录里只放同一份原版的附加文件 A/B/C 供转换器读取；它们不进运行包。
4. 导出前的截图要同时看得到双根、L0/L1 和输出路径。
5. 导出后记录完整日志、文件大小和 SHA-256。出现任何 error / failed 或第三个根都不能往下走。

## 9. 两道独立检查

两道都要过，缺一不可。

**GPU 缓冲区审计**

- [ ] 运行 `pipeline/audit_karin_xbg_mesh_buffers.py`，结果为 `PASS_CLEAN_TARGET`。
- [ ] L0 正好 84,586 个三角形，L1 正好 28,488 个。
- [ ] 描述符的索引覆盖连续，所有索引都在声明的流内。
- [ ] 没有原版的索引序列、原版三角形或多余的面。

**全新进程回读**

1. 完全退出 ZModeler，再启动唯一一个全新的 Build 1244 进程。
2. 导入最终 XBG：`Root folder` 指向包含 `graphics` 的验证根目录，勾选 `Retain mat-names`。
3. 根层仍然恰好是 `char01.skel` 和 `char01.mesh`。
4. Structure 列表仍然只有 L0、L1，两者都显示完整 Karin。
5. 关闭验证场景时选择不保存。

1.3.0 的冻结证据里有 L0、L1 两张回读截图。

## 10. 交给运行包构建器

raw XBG 交给 `pipeline/build_karin_runtime_v13.py`，它只接受指定的 raw XBG 哈希，只改材质表里头发槽的私有材质路径，
网格和骨架数据必须逐字节不变。运行包的内容和 ModManager 顺序见 [1.3.0 生产管线](PIPELINE_DETAILS.md) §5–§6，
命令见 [角色替换流程](SOP_WATCH_DOGS_CHARACTER_REPLACEMENT.md) §7。

## 11. 失败恢复

| 情况 | 处理 |
| --- | --- |
| 误点了 UI，还没保存 | 不保存直接关，从最近的只读存档点新建工作副本 |
| 工作副本已经误保存 | 留作失败证据，不覆盖存档点 |
| Compound 结构错了 | 回到双绑定存档点，重新建全新的 Compound |
| XBG 审计失败 | 保留隔离输出，不复制进运行时工作区或游戏目录 |
| 全新进程回读失败 | 验证场景不保存；生产存档点保持不变 |
| 哈希对不上 | 先查同步、路径和是否开了多个实例，不在 GUI 里继续试 |

每道正式检查只留输入哈希、关键的成功截图、输出哈希和审计结果，不记逐个坐标的点击流水账。
