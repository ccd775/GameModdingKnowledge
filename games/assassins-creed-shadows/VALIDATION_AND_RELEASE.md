# 验证与发布

## 1. 离线闸门

- **PMX 准备**：防护全部通过（腿包左右、保留的人形名、贴图与图集槽、两阶段改名）；重跑准备一步的输出与上次相同。
- **拟合**：带贴图的正 / 侧 / 背渲染和源模型并排比；比例、脚底高度、肩宽和上一版一致，或者变化正是这一轮要改的。
- **表情**：`face_rig.py` 报告里下颌的解释比例、眨眼拟合；半闭 / 全闭渲染里眼睑盖住虹膜、没有撕裂。
- **蒙皮**：在同一套姿势集上（[构建流水线](BUILD_PIPELINE.md) §11）报出「进了身体的顶点数 / 最深」和边拉长；**在导出的 LOD0 上重量一遍**（`glb_wrap.py`，只留前 4 个权重），
  数字和 blend 上一致才算数。蹲、肘、膝的渲染没有撕裂。
- **物理骨架**：`phys_summary.py` 的约束数和上一版一致，或者变化正好是这一轮要改的；逐条看父骨、限位、阻尼、重力（参数表第一条匹配生效）；
  限位的极端姿势渲染过（`lx` / `ly` 项）。
- **贴图**：每张漫反射的 `diffuse_opaque_min_alpha_mips0_5`——不透明的部位必须是 [255] × 6（[技术合同](TECHNICAL_CONTRACTS.md) §9）；`--mask1 median` 时报告里有每个供体的中位数。
- **forge**：`forge_check.py` 报 `n/n`（每个条目 = 某个输入文件，多重集相等）；forge 的 SHA-256 等于构建清单；`compare_builds.py` 对上一版只差预期的对象；
  带克隆 / 孪生行的配置跑 `verify_twins.py`。
- **发行包**：zip 里的文件和 `SHA256SUMS.txt` 一致；包里的 forge 的哈希等于 `install.ps1` 里的 `$ModHash`；README 里的每条说法和证据一致
  （v1.0 发布前的审查改掉了几处夸大的说法：贴图分辨率、眼睑位移、新部件的物理标成未测）。
- 离线通过只算 `offline-accepted`。

## 2. 实机闸门（测试 PC）

1. 先确认这一轮要不要实机：用户可能只要包。要测时游戏必须关着；用包里的 `install.ps1` 装（或复制），核对装进去的 forge 的 SHA-256。
2. 启动 → 警告画面 → Animus → 继续 → 读档（游戏在机械硬盘上时约 4 分钟）。
3. 静态外观：Animus 菜单、物品栏 `I`（角色特写最好的地方）、装备界面（`H` 隐藏头饰）；正 / 侧 / 背。
4. 脸：「继续」后立刻 Esc，暂停菜单里角色正面、影棚光，是做脸部 A/B 最快的固定视角；取 1:1 PNG 裁图，同一帧取另一块皮肤作参照（[排障手册](TROUBLESHOOTING.md) §3）。
   再看一个游玩场景（黄昏 3/4 正面）比较脸和大腿的颜色。
5. 物理与穿模：游玩中跑、转身、急停、蹲、蹲走、冲刺翻越；从背后逐帧看急停。连拍 40–70 fps（`game_burst.py`）比单张截图可靠；菜单里物理是停的。
6. 表情：对话口型、眨眼（几帧之内的事，要录像；做法见 奥德赛开发工具（`games/assassins-creed-odyssey/DEV_TOOLING.md`） §5）。Rover 没有做到这一步。
7. 弥助：物品栏里按住 F 约 2 秒切换角色。
8. 收尾：只在菜单 / 物品栏里结束 `ACShadows`（不会写存档）；启动时拉起的 Ubisoft Connect 一起关掉；释放桌面锁；记下测试 PC 上装着哪个 forge。

## 3. 测试 PC 上的做法

- 游戏和用户都在另一台 PC 上；agent 经 SSH 和远程控制工具操作。**桌面和别的会话共用**：开始前看锁文件，有人占用就给占用者发消息而不是干等，只删自己的锁。
  通用规矩见 [测试与发布卫生](../../references/TESTING_AND_PACKAGING_HYGIENE.md) §1–§3。
- 本项目启动游戏用的是桌面操作（运行框里输入 `steam://rungameid/3159330`）；后来的跨项目规矩禁止「运行框 + 粘贴」（一次按键打进了别人的窗口），改用用户会话里的计划任务或脚本。
- 按键用 AutoHotkey 按住一段时间（瞬时按键会被丢掉），每批按键前把游戏窗口激活。Karin 系列早期在构建机上本地测试时，另一个会话可能在驱动别的游戏窗口，
  所有输入和截图都经过一个共享的前台锁文件。
- 文件：远程控制通道传 2–3 MB 以上会停滞，forge（约 32 MB）走另一条中转上传，到位后核对 SHA-256。每个版本的 forge 放在测试 PC 上自己的目录里，换回旧版只是一次复制。
- 截图：快速看用远端裁好的 JPEG；涉及明暗、网点的问题一定取 1:1 PNG。
- 通道中途断了：记下测试 PC 的状态（装着哪个 forge、游戏和 Ubisoft Connect 是否还开着、锁是否还在、装备界面里是否用 `H` 隐藏过服装），下次连上先收拾干净
  （关游戏、装上预定的版本、释放锁）。用户叫停测试时不自己重连。
- 曾有一次在构建机上误装了 mod（测试应在测试 PC 上做），发现后还原了构建机上原来的 `DataPC_boot_patch_03.forge`（哈希核对）。

## 4. 发行包与交付前核对

```text
RoverSchool_Naoe_v1.8\
  DataPC_boot_patch_03.forge   mod 本体
  install.ps1 / install.bat    安装（.bat 只是调用 .ps1）
  uninstall.ps1 / uninstall.bat
  README.md                    中英双语：功能、各版更新、说明、适用版本、安装 / 卸载、已知限制、致谢与授权、文件哈希
  SHA256SUMS.txt
```

- `install.ps1`：先核对 forge 的 SHA-256 等于 `$ModHash`；找游戏目录（参数 → Steam 注册表和 `libraryfolders.vdf` → Ubisoft Connect 注册表的 `Installs` → 手动输入，
  目录里要有 `ACShadows.exe`）；游戏在运行就拒绝；比较启动链三个原版 forge 的字节数并检查 `DataPC_boot_patch_04.forge`，不一致时警告并要求确认；
  已有同哈希的 patch_03 就说已安装，已有别的 patch_03 就改名成 `.bak_<时间>`；复制后再核对哈希。
- `uninstall.ps1`：只在 patch_03 是本 mod 的文件时删除它，并把最新的 `.bak_*` 还原回来。
- v1.8 的身份：forge 32 440 320 字节，SHA-256 `8F132CE5BC0BC5D2CD672264770B31A08C98D0326A52E1B1F2AFDF84E59ECF89`；zip 11 470 960 字节，
  SHA-256 `B73C98506B7C88A3545F3330857EB19EC146D60A09F84B0930EFC54B4BDD5DDA`。包里有模型资产，**私有，不发布**（[README](README.md) 许可一节）。
- **同步盘的尾部损坏**（本工程见过三次：Rover v1.0、Karin_Original 奈绪江 v1.3、Rover v1.6 的构建目录 forge）：forge 写完几分钟后，最后一个条目之后的零填充被换成了旧字节，
  文件时间戳不变，哈希和构建清单对不上；条目本身完好，把尾部清零正好恢复清单哈希。`forge_check.py <构建> --fix-tail` 只在清零确实恢复清单哈希时才改写
  （整体重写，用唯一的临时文件）。同样的事可能发生在发行目录：**交付前最后一刻重新算 zip 的哈希**，核对包内容和 `SHA256SUMS.txt`。
  同步盘写大文件的通用规矩见 [测试与发布卫生](../../references/TESTING_AND_PACKAGING_HYGIENE.md) §4。

## 5. 证据分层与未测场景

| 项目 | 证据级 |
| --- | --- |
| Rover v1.0：能加载，Animus 菜单与游玩中是女漂泊者，校服 / 裙 / 腿包 / 袜靴 / 手套 / 领结 / 发带 / 环头编发 / 耳坠正确，贴图清晰；跑动时裙子摆、长飘带转弯时外甩 | `runtime-load-pass`（agent，测试 PC，11-23） |
| Rover v1.0：蹲 / 跑时臀部和大腿根穿裙、前摆钉在身前、辫子无力且甩进身体、两条后飘带进腿 | `runtime-rejected`（用户在测试 PC 上） |
| Rover v1.0–v1.7：脸部网点 / 暗椭圆 | `runtime-rejected`（agent 与用户；v1.5 用户录像，v1.5 / v1.6 / v1.7 agent 在测试 PC 上） |
| v1.1 的中间构建 1：长辫跑动时拖在后面、前摆随前腿抬起 | `runtime-load-pass`（agent）；蹲走时短裤穿下后褶、站着飘带沉进裙子：`runtime-rejected`（agent / 用户） |
| v1.1 的中间构建 2：站着飘带在裙面上 | `runtime-load-pass`（测试 PC）；深蹲时后裙摆折进臀部：`runtime-rejected`（用户截图） |
| v1.1 最终构建 | `offline-accepted`（打了包，没进游戏） |
| v1.2：无长辫、后脑 / 后颈干净；跑动时头后没有东西，裙子和侧飘带在摆；侧视蹲 / 蹲走时后摆向外张、没有折 | `runtime-load-pass`（agent，11-24） |
| v1.2：跑后急停短裤从后褶露出 | `runtime-rejected`（用户截图） |
| v1.3：从背后逐帧看跑停、冲刺撞栅栏和翻越，后裙一直盖住臀部 | `runtime-load-pass`（agent，11-24）；空地上的冲刺急停没拍到 |
| v1.4：侧飘带回到 v1.0 的自由物理 | 装在测试 PC 上但没测（用户中止了测试）；设置与 v1.0 相同 |
| v1.5 / v1.6：装备界面显示正常 | `runtime-load-pass`（agent，11-25）；网点照旧 |
| v1.7：暂停菜单 | `runtime-load-pass`（agent，11-26）；网点照旧 |
| **v1.8：网点和嘴部暗椭圆消失，脸与大腿同亮** | `runtime-load-pass`（agent 在测试 PC 上量化：暂停菜单 + 黄昏游玩场景；与 v1.7 单变量对比） |
| v1.8 在用户那台游玩中看到网点的机器上 | 没有记录 |
| Rover 的眨眼幅度、眼球、对话口型 | `offline-accepted`（渲染）；游戏里没看 |
| Rover 的耳坠、臂饰、领结、后蝴蝶结的物理参数 | 新设，没有单独看 |
| Karin 系列：比例（拟合 v2）、外观（合包 v1.5）、物理运行（合包 v1.8）、眨眼（合包 v2.0）、眼球转动（合包 v2.1）、弥助过场（UF v2.3）、披风小腿段的根约束（UF v2.5） | `runtime-confirmed`（用户） |
| Karin 系列：黑潮章节的 Eamon / Nirmala 孪生行与克隆 | `offline-accepted`（`verify_twins.py`），未实测 |

未测或未处理：过场（Rover）、战斗、完整攀爬、骑马、游泳；遮脸头盔状态；商城外观加的行；04_Hair_Naoe 不加载物理骨架的那几行；
其它光照、距离、画质设置下的脸；Ubisoft Connect 版；4K 贴图；`DataPC_Japan*` / DLC forge 里的同 ID 对象是否也被 patch_03 压过；过场 NPC 视线偏低（原因未查明）。
