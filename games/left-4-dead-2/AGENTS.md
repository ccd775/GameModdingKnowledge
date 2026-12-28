# Agent 入口（Left 4 Dead 2）

先读 [README](README.md) 和 [原则与证据等级](00-principles-and-evidence.md)，再按当前问题从 [详细索引](DETAILS_INDEX.md)
进入专项文档。本目录只提供方法和已被否决的做法；项目当前状态、构建脚本和报告在私有工作区的 `L4d2/<项目>/` 里。

## 接手一个任务前

1. 读项目自己的 `PROJECT_STATE.md`、锁文件、最近一次候选清单和失败记录；按 [端到端 SOP](10-end-to-end-sop.md) 确定当前在哪个阶段。
2. 验证输入、工具版本和候选的哈希再动手。锁失败就停下重新审计来源，不要删掉失败项继续。
3. 记下当前 Steam build，读 `gameinfo.txt` 按实际挂载顺序（`update -> dlc3 -> dlc2 -> dlc1 -> base -> hl2`）找原生资源。
4. 确认七项合同各自的来源：输出槽位、槽位接口、角色 rest、主动画族、比例校正基准、sequence / include、地面修正归属。
   每个运行目标（world、light、arms、L4D1 变体）各用哪条 bind 路线，也要写清楚。
5. 只读和当前问题相关的专项文档，不要无目的地重跑整条流水线。
6. 2026-12-18 起只做 L4N 版：材质用 NekoToon，不出 VertexLitGeneric 版。先读 [L4N NekoToon](21-l4n-nekotoon-liltoon.md)。

## 硬性规矩（各项目付过学费）

- **只用目标 L4D2 安装里的 `studiomdl` / `vtex` / `vpk` / `hlmv`。** 其他游戏和分支的模型版本、shader、打包细节都不同。
- **不要从输出槽位推断动画基准。** Riptide 按 Louis 槽位用了 `Manager.smd` 校正，腿链被压短，角色屈膝、偏矮。
- **同一份几何不要既 source-fit 又 target-fit。** Hunter 在 source-fit 的 world 网格上又做了逐骨 LBS 预变形，结果歪头、下巴前伸。
- **看起来左右手互换，先查 bind 支点，不要交换 L/R。** Cloth04 的骨名、索引、动画轨道都对，是 Karin 几何绕着参考模型的支点转。
- **编译后骨数从 126 变成 120 就是回归。** 那是 6 个 QuatInterp 辅助骨被 StudioMDL 裁掉了，能加载也不行。
- **世界模型编译后 LOD0 不超过 60,000 顶点，逐 mesh 审计 VTX 映射。** 越过 16 位范围时 StudioMDL 照样成功，Riptide 的包在地图
  加载期稳定崩溃。
- **地面只在比例 target 的 Pelvis local Z 修。** 移鞋、移脚骨、改 bbox 或 `$illumposition` 都会把几何、腿链和根位移问题混在一起。
- **衣物材质不用 EmissiveBlend。** 额外 pass 不接 Boomer 胆汁，Karin PT 早期的蓝色衣物因此沾不上污渍。
- **HLMV 用唯一的预览别名和绝对路径。** 同名路径会加载原版模型；相对路径按 HLMV 启动目录解析，可能打开空白或原版。
- **编译沙盒里的游戏本体依赖不进发布包**（`$includemodel` 的 MDL / ANI、`survivors_it_shared.vmt`）。
- **发布 VPK 用唯一的短 ASCII 文件名。** Karin PT 的手臂包用 66 字符长名时游戏仍显示原版 Rochelle；改短名、移走旧副本、预先启用、
  完整重启后生效（组合修复，没有单独确认长名是唯一原因）。
- **同步盘冲突副本出现时换新输出目录重建**，不要删掉后接着从原目录发布。
- **NekoToon 半透明材质不开描边。** 描边是一层不透明的外壳，不看 alpha；Riptide 的半透明白雨衣因此在游戏里成了深蓝色实心外套。
- **优化器 atlas 的 alpha 不当真。** 它没烘 lilToon AlphaMask 的 Value/Scale，ExoFrame 护目镜整个反了，减面前按它剔除还删掉了镜框。以 Unity 渲染为准，按 lilToon 公式重烘。
- **NekoToon 胆汁层 `$basetexture2lighting 0`，`$DarknessLimit` 保持默认。** 1 在暗处把胆汁照成纯黑；`$DarknessLimit 0` 让模型在暗室里消失。
- **`$allowdiffusemodulation` 照抄槽位原版 VMT。** NekoToon 默认 1，活的 Witch 会变成荧光黄绿。
- **单个 SMD ≤ 65,536 个三角形。** 超了 StudioMDL 写出带 NaN 的 VVD 或直接崩溃；按源物体拆成多个 `$body`。
- **测试机上不往游戏里打字。** 命令走 RCON、结果走 VScript 写文件；addonlist 和 config 每次现备份、逐字节还原（[测试机实机测试](23-remote-runtime-testing.md)）。
- **不要声称实机通过。** StudioMDL 成功、离线检查全绿、HLMV 或 CPU 蒙皮图正常都只是 `offline-accepted`；agent 在测试机上实机看到的记为 `runtime-load-pass`，用户验收另记。

## 报告口径

结论归到 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 之一。每次修复同时更新源头数据、派生产物、
验证报告、候选清单和状态文档。失败的候选和旧报告不删不改；后来的证据只收窄旧结论的适用范围，并写明被谁取代。
