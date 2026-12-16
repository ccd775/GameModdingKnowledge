# Agent 入口（Hitman: World of Assassination）

先读 [README](README.md)，再按当前问题进入对应文档；跨作的通用流程见 [核心流程](../../references/CORE_WORKFLOW.md)。
本目录只提供方法和已被否定的做法；项目的完整 SOP、哈希基线、审计报告和构建脚本在项目目录 `Mods/Hitman3/`。

## 接手一个新任务前

1. 核对游戏版本（本目录快照：`HITMAN3.exe` 3.270.1.0）。版本或源资产哈希变了，就不要沿用实体索引：
   从当前 Runtime 重新提取 Signature Suit 的 TEMP/TBLU，重跑实体迁移校验（[角色替换](CHARACTER_REPLACEMENT.md) §1.3）。
2. 核对源资产（`.blend`、`.fbx`、参考包）和当前部署 / 备份的哈希。Karin 已部署时，
   `Runtime\packagedefinition.txt` 应等于部署后记录的哈希，不是部署前的干净基线。
3. 读 SMF 的 `config.json`，确认当前的 load order 再决定是否 Deploy。用户另有 `Realistic AI` 源 Mod，
   留在 `Mods` 里但不在 load order 中。
4. 先读项目里已有的审计报告（参考包、源模型、实体迁移、贴图），不要重新猜已经确认的资源关系。

## 硬性规矩（本项目已付过学费）

- **源文件只读。** `.blend`、`.fbx`、`参考\` 和游戏原始 RPKG 都不改，破坏性编辑只在 `work\model\` 下的副本上做。
  这样哈希基线随时能复核。
- **只通过 SMF 部署。** 不手工覆盖 Runtime 的 base / patch RPKG，`chunk0patch300.rpkg` 只由 SMF 生成或清理。
  SMF 同时管 packagedefinition 和回滚，手工改动会让回滚失控。
- **不装 Package Definition Patcher / XTEA。** SMF 2.33.40 已经 patch 了 packagedefinition，再来一次会给
  同一个文件多一个写入者。
- **初始服装的资源放 `chunk0`。** 不在 `chunk0` 时跨关卡加载会崩溃。
- **贴图尺寸、mip 和 meta 跟随载体。** 升到 4096 的 v3、v4 都在游戏里崩溃，v4 的静态检查还全部通过
  （[角色替换](CHARACTER_REPLACEMENT.md) §5.3）。
- **glTF 导出关 `+Y Up`**（`export_yup=False`），也不对载体旋转或 Apply Transform。打开的话游戏里模型横躺。
- **PRIM 只做一次最终重建，回环按骨名比较。** 几何不变的回建也会带来权重量化误差，RPKG 还会重排 joint 顺序。
- **重跑用新的空输出目录。** 现有输出目录是冻结的证据，混进新文件就没法对照。
- **不用 `latest` 替换固定版本的工具。** 换版本先重新做导入 / 导出和回环测试。
- **启动后核对进程。** 只出现 Launcher 时由用户点 Play；Launcher 还活着不等于游戏已经启动。
- **回滚不删整个 SMF `Mods`。** 会删掉用户原有的 `Realistic AI`。
- **不提前升 1.0.0。** 部署包独立解包、完整实机矩阵和卸载 / 回滚演练都通过后，才改 manifest 版本
  （[角色替换](CHARACTER_REPLACEMENT.md) §8.3）。

## 报告口径

结论归到 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 之一。
实机报告写清地图、服装、动作、运行时长和没覆盖的矩阵；每项记 PASS / FAIL / BLOCKED，失败项附截图、日志或复现步骤。
离线闸门全过、SMF 部署成功只算 `offline-accepted`；进游戏能运行是 `runtime-load-pass`。
