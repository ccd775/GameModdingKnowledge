# 验证与发布

## 1. 工具级闸门（开工前）

可用命令：`chainrt` / `mdfrt`（chain / MDF 读入写出比较）、`meshconv` 往返、`meshinfo`、`toc` + `resolve` + `extract`。本项目实际做过的：

- 新 build：dump 新 TOC，用旧路径表 resolve，把依赖的原生文件与上一 build 逐字节比较（[技术合同](TECHNICAL_CONTRACTS.md) §6）。
- 原生 `body_000_f` 经 `meshconv "DD2 (old v2)"` 转给 RE Mesh Editor 0.66 作 Blender 参照；Karin 网格经 `meshinfo` 回读骨表。
- 原生 chain 用 `chaininfo` dump 全部字段作模板与参照（`angleMode`、`angleLimitRadius`、碰撞标志）。

## 2. 构建后闸门

构建脚本里的断言与检查：

- 加权骨 ≤ 256（断言）；每顶点 ≤ 8 影响；`meshreorder` 后前 192 根骨与 `body_000_f` 同名同序。
- `chainbuild` 写完立即回读，打印 group / setting 数。
- profile 之间互不影响：改一个 profile 后另一个的 spec / 资产逐字节不变（`cmp`）。
- 生成的第二个 Lua 脚本与生成器同步（`make_original_lua.py --check`）。
- 确定性：同一源两次构建逐字节一致；修复版与上一版逐字段比较（`chaininfo` 两版 diff），只有预期变化。

建议再加（本项目靠实机发现，未做成离线闸门）：`K_*` 骨 +X 指向子骨；每个 chain 节点的 `angleLimitDirection` 与静止方向一致；
4 个兼容材质名在网格与 MDF 里都在。

## 3. 实机闸门

1. 备份存档并记哈希；只读档、不存档。
2. 冷启动 → 标题 → 继续 → 日志出现首次完整维护（`Karin on <GO>`）判定进入游戏；`Exception occurred|hook error` 计数为 0。
3. 装备界面预览、暂停菜单头像（菜单模型）都是 Karin；强制重建装备 / 身体部件后保持。
4. 压力脚本（对话手势、走动、跳跃、攻击、蹲、暂停菜单、装备界面）多轮，进程存活、日志无异常。
   （现有压力脚本按 1280×720 量坐标，4K 窗口下不能用，见 [开发工具](DEV_TOOLING.md) §5.1。）
5. 「放弃保存回标题 + 读档」重建一次；REFramework「Reset scripts」一次（4K 窗口下点击脚本失效，换脚本改为重启游戏）。
6. 表情各通道在拍照模式下强制满幅截图；物理按用户关注的动作录制或截图。
   **物理要看跑动**（同一路线往返、逐帧录关节或链尖），不只看站立和原地扭身；对照组必须同一会话、同一路线（[chain 物理](CHAIN_PHYSICS.md) §6）。
7. 过场替身（v1.7.1 起）：用 `app.TalkEventManager` 的替身接口生成一次玩家的替身，确认按 Karin 构建、移除后无残留（[运行时注入](RUNTIME_INJECTION.md) §9）。
8. 随从 / NPC（Karin Party）：逐帧记录 parts 至少覆盖一个装备重新评估窗口；菜单模型与 HUD 头像各看一次；远近各截几张。
9. 收尾：存档与备份逐字节比较；游戏目录只留发行文件（开发控制台、探针移走）。具体做法见 §6。

## 4. 发行包

```text
<Mod>_DD2_vX.Y.Z/
  pak_mods/<Mod>.pak
  reframework/autorun/<mod>.lua
  README.md
<Mod>_DD2_vX.Y.Z.zip
<Mod>_DD2_vX.Y.Z.sha256.txt   （README、PAK、Lua、zip 的 SHA-256）
```

- README 写：前置（REFramework nightly，版本）、安装（把两个目录复制到游戏根目录）、与另一个替换 Mod 互斥、卸载（删两个文件）、
  只替换女性人类玩家、开关在下次读档生效、已知限制、**更新记录**（每版改了什么、哪些只改了数据没改脚本）。
- 旧版本移到 `_superseded/`，不覆盖。没有交给用户的版本（如 Party v0.1.1）也照样归档，README 写明「未发布」及原因。
- 只改脚本的版本（PicodraTech v1.7.2、Original v1.0.2 / v1.0.3）PAK 与上一版逐字节相同，README 写明「升级只需覆盖 lua」，sha256 清单可以证明。
- 两个玩家 Mod 互斥；Karin Party 可与任一玩家 Mod 同时安装（玩家归玩家 Mod，随从归 Party）。Party 的打包脚本检查开发开关默认关（`dev = false`）。
- 游戏本体 PAK 从不改动。还原 = 删除 `dinput8.dll`、`pak_mods/<Mod>.pak`、`reframework/autorun/<mod>.lua`、`reframework/data/<mod>*`。

## 5. 证据分层（本项目）

| 项 | 级别 |
| --- | --- |
| `pak_mods` 注入的独立路径资源被脚本引用后加载 | `runtime-load-pass` |
| 构建时注入（网格 / 材质 / chain）、烘焙改道、体型表清空 | `runtime-confirmed`（v1.2.0：agent 多次冷启动、重读档、压力 0 异常；用户本机使用） |
| 装备预览、暂停头像、拍照模式 | agent 实机观察（拍照模式只在测试机上看过） |
| PicodraTech chain（方案 F，不回位） | 随 v1.0 – v1.2 被用户接受（未单独签收）；v1.3.0 未改 chain 参数（`K_Belt_String_1_L/R` 的权重并回父骨后，这两条短链不再带顶点，影响可忽略）。2026-12 用户在 v1.3.0 上反馈耳朵、耳机线、双马尾、尾巴、侧发五处问题 → `runtime-rejected`，被 v1.4.0 起的回位 + 新表取代 |
| PicodraTech v1.4.0 / v1.5.0 物理 | 都被用户实机否决（`runtime-rejected`）：v1.4.0 尾巴一整块、头发重；v1.5.0 比 v1.4.0 更硬 |
| PicodraTech v1.6.0 物理表（v1.7.x 沿用） | agent 本机实机测量（`runtime-load-pass`）；用户下一轮反馈只指出尾巴段数少，头发参数没有被单独签收 |
| 尾巴细分（v1.7.0） | agent 在远端测试机实测角度占比（`runtime-load-pass`）；没有被否决，也没有单独签收 |
| 自发光 v1.7.0（MaskMap 路线） | `runtime-rejected`：用户实机看到整套服装都在发光 |
| 自发光 v1.7.1（`EquiipmentVfxMap` 的 A = 蒙版） | agent 本机洋红对照 + 用户随 v1.7.1 的反馈确认（`runtime-confirmed`）；强度只在夜间选定，白天未验证 |
| 过场替身（PicodraTech v1.7.1 起） | agent 用对话事件替身接口实测（`runtime-load-pass`）+ 用户随 v1.7.1 的反馈确认（`runtime-confirmed`，确认了哪几段过场没有记录）；剧情过场没有逐段播放；Original v1.0.2 的同一份代码没有单独运行 |
| 运动跟随（PicodraTech v1.7.2 / Original v1.0.3） | agent 本机同一路线往返录尖端高度 + 侧面截图，两个模型都测过（`runtime-load-pass`）；用户手感未签收 |
| Original 物理 o4 的双马尾 / 尾巴摆幅 | 用户确认裙子差不多合适；最后一次加大双马尾 / 尾巴摆幅未单独确认 |
| Original v1.0.1 裙摆外倾锥 | `runtime-confirmed`（用户本机确认问题解决；逐帧数据只录了 v1.0.0 与 f4） |
| 表情（眨眼、张嘴、视线） | agent 在测试机实机逐通道验证（强制满幅截图 + 实时录制）；用户未单独确认，幅度常数未签收 |
| 2026-10 更新 / DLC 下原样可用 | agent 在测试机实机自测；Original 另经用户本机（无 DLC）实测 |
| 2026-12 更新（build 26256634）下原样可用 | agent 本机复核依赖文件 + Original v1.0.1 读档、物理、表情（`runtime-load-pass`） |
| Karin Party v0.1.2：主随从、菜单模型、HUD 头像、玩家槽位、光身体修复 | agent 在已有主随从的存档里实测（`runtime-load-pass`）；用户反馈未记录 |
| Karin Party：男性人类角色上的构建 | agent 用 NPC 实测三个模型（`runtime-load-pass`）；男性 / 兽人**随从**外观未测 |
| 男性、兽人玩家 | 玩家 Mod 设计上保持原样（不替换），未逐项实测 |

**未测场景**：剧情过场逐段播放、攀爬大型魔物、梯子、布娃娃 / 死亡、角色编辑（新建角色 / 整容）时的构建、骑乘、长时间开放世界游玩；
随从 / NPC 缓存玩家 joint 的情况（序章牢房 30 个角色实测为 0）；运动跟随在骑乘 / 攀爬 / 过场替身 / 暂停菜单期间；
Karin Party 的雇佣随从、男性 / 兽人随从外观、性能、随从替身。

## 6. 本机实机测试的做法（2026-12）

2026-12-06 起用户授权在主开发机上测 Karin Party 与 PicodraTech 物理；2026-12-09 v1.7.0 一轮用户改为在远端测试机上测，
同日 v1.7.1 起又授权回到本机。**测试在哪台机器上做、能不能动游戏目录，每一轮按用户最新的决定**；只要求出包时只出包，不部署、不跑游戏。

**存档**

- 测前备份整个存档目录并记 `.sha`，测后逐字节核对四个文件（`data00-1.bin`、`data000.bin`、`data001Slot.bin`、`data004Slot.bin`）。
  同一个 Steam userdata 下 RE4（`2050650`）的存档文件名相同，别核到 DD2（`2054970`）以外的目录。
- **只读档、不存档**，退出 = 结束进程（连 `CrashReport.exe`）。
- 「只读档」挡不住**自动存档**：走动中触发过自动存档（可能是升级，改了 `data000.bin` / `data00-1.bin`），阵亡后选「从自动保存重新开始」会写 `data00-1.bin`。
  每出现一次就再备份一个版本（测前 / 自动存档后 / 测后），还原与否交给用户决定；手动档不受影响。
- 不经用户同意不推进剧情（推进会自动存档并云同步）。需要剧情状态时（如需要主随从），用用户已有的、带这个状态的存档。

**换装与还原**

- 本机游戏目录平时装着用户的版本。测另一个 Mod 前，把现有 Mod 的两个文件移到带时间戳的暂存目录；测后移回，并与 `Output/` 里的发行文件核对哈希。
- 远端测试机由 Mod 管理器管理，PAK 名带序号前缀：只覆盖对应的那一个 PAK（先备份），测后拷回并核对哈希；清空开发控制台的 cmd / result。
- 收尾时游戏目录与测前逐字节一致（发行文件 + 开发控制台），配置文件还原。

**操作**

- 4K 窗口、按标题找窗口、保持前台、镜头锁定等脚本见 [开发工具](DEV_TOOLING.md) §5.1。
- 每次按确认前截图核对；读档后常有野外随从上前搭话（菜单默认「雇佣」，移到「放弃」再确认），天黑时弹「时间流逝」教程（F 翻页到最后再关）。
- 同机若有别的会话在跑另一个 RE Engine 游戏，共用前台锁，少抢焦点；换脚本就重启游戏（约 2 分钟），不用 4K 下失效的「Reset scripts」点击脚本。
- 物理对照：同一会话、同一路线往返；记录带时间戳（帧率会变），速度阈值用 m/s。
