# Agent 入口（龙之信条2）

先读 [README](README.md)，再按当前问题进入对应文档。项目当前状态在独立工程的 SOP 里，不在这里；
本目录只提供方法、合同和已被证伪的假设。

## 接手一个新任务前

1. 核对 `appmanifest_2054970.acf` 的 `buildid`（本目录快照为 `26256634`，2026-12-06 更新）。**build 变了 → 先 dump 新 TOC，
   核对格式后缀、依赖的原生文件是否逐字节相同、所有 hook / 字段 / 枚举名是否还在**（见 [技术合同](TECHNICAL_CONTRACTS.md) §6）。
2. 确认 REFramework nightly 的版本（实测 01424，≥01421 才会注入 `pak_mods/`）。REFramework 的 LooseFileLoader 在 TU3.2
   之后**无效**，只能走 PAK。
3. 备份存档（整个 `<Steam>/userdata/<id>/2054970/`，含 `remote/` 与 `remotecache.vdf`；Steam 云同步）并记哈希。
   同一个 userdata 下 RE4（`2050650`）的存档文件名相同，别核错目录。测试**只读档、不存档**，收尾时与备份逐字节比对；
   自动存档挡不住，出现就再备份一个版本，还原与否交给用户（[验证与发布](VALIDATION_AND_RELEASE.md) §6）。
4. 分清这一版改的是几何、材质、物理还是脚本；一版只让一类改动进入实机反馈。
5. 测试在哪台机器上做、能不能动游戏目录，按用户这一轮的决定；只要求出包时只出包。

## 硬性规矩（本项目已付过学费）

- **不替换原生身体文件。** `body_000_f.mesh` 被全体女性人类共用；替换只在目标角色（玩家、菜单模型、过场替身；随从 Mod 里是指定槽位）构建身体时发生。
- **身体重建只能靠读档。** 不要在开发控制台调 `PartSwapper.requestSwapForRebindingImpl()`（崩溃）；`requestSwap(7)` 不会重建。
- **不要直接实例化过场替身预制体。** 缺注册步骤，构建完约 1 s 必崩（与 Mod 无关）；走 `app.TalkEventManager` 的替身接口（[运行时注入](RUNTIME_INJECTION.md) §9）。
- **物理看跑动，不只看站立和原地扭身**；对照在同一会话、同一路线做。别作的阻尼 / 弹簧量级和玩具模型都不能预测 DD2 的手感（[chain 物理](CHAIN_PHYSICS.md) §7）。
- **不要在活角色上 `setMesh`。** 它总会重建 joint 表并释放旧 `via.Joint`，游戏脚本和引擎作业缓存着几百个 joint 引用；
  即便全部重绑，仍有引擎侧残余崩溃（[运行时注入](RUNTIME_INJECTION.md) §4）。走游戏自己的构建流水线。
- **`sdk.create_resource` 后不能立刻用。** 引擎没有就绪查询，按时间等（实测 5 s），不按帧数。
- **皮肤烘焙器处理不了自定义身体网格。** 必须把 `bakingProcessing` 改道到游戏自己的非烘焙路线，只跳过 `build` 会在下一状态崩溃。
- **体型编辑表要清空。** 游戏把存档捏人比例连乘进 joint base 位姿，原生骨架为此预先放大，Karin 骨架会被压扁一半。
- **失败即关闭。** 递出 Karin 所依赖的 hook / 字段 / 枚举任一缺失（游戏更新）就不递出，并在日志里列出缺哪项（范围见 [运行时注入](RUNTIME_INJECTION.md) §3）。
- **不 hook 极小方法。** hook 地址相距 0x20 的折叠函数导致启动黑屏、D3D12 反复重挂。
- **chain 节点的 `angleLimitDirection` 不能留单位四元数**，次级骨局部 +X 必须指向子骨。
- **Lua 给 float 参数传 `1.0` 不传 `1`。** 整数会按整数位传入，读回约 0（一次基线实验因此作废）。
- **游戏菜单自动化每次按确认前都要截图核对。** 菜单记住上次焦点，盲按键曾误触「中途保存并继续游戏」覆盖了一次中途存档。
- **强杀游戏时连 `CrashReport.exe` 一起杀**，否则 Steam 报「游戏已在运行」。
- **不要声称实机通过。** 离线闸门、逐字节重建、预览都只是 `offline-accepted`。

## 报告口径

结论归到 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 之一。
历史失败不删除；后来的证据只用于收窄旧结论的适用范围，并写明 supersedes 关系
（例：v1.1 的「进容器重绑会崩」被证伪为「结构体元素拿到的是副本」）。
