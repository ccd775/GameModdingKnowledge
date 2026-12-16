# 开发工具与实机操作

脚本与源码在 [便携包](../../portable-kits/dragons-dogma-2/README.md)。

## 1. DD2Tool（REE-Lib 上的最小 CLI）

C# 源码约 900 行，依赖 kagenocookie/RE-Engine-Lib（commit `bf0e5e5`，2026-09-19，未修改）。REE-Lib 需要 C# 14 → .NET 10 SDK。

| 命令 | 作用 |
| --- | --- |
| `toc <pak> <out.tsv>` | 列出 PAK 条目（路径哈希、偏移、大小、压缩、加密）；remap 表另写 `<out>.remaps.tsv` |
| `resolve <pak> <old.list> <out.list> [ext=ver,...]` | 把旧路径表按新版本后缀改写，只保留 PAK 里存在的路径 |
| `extract <pak> <list> <regex> <outdir>` | 按路径表 + 正则提取 |
| `pack <out.pak> <staging>` | 把 `natives/...` 目录打成 KPKA |
| `meshinfo <mesh> <out.json>` | 骨表（名字、父、local / global 矩阵）、材质、组、LOD |
| `meshconv <in> <out> "DD2"` / `"DD2 (old v2)"` | 在 `260421070` 与 RE Mesh Editor 能读的 `240423143` 之间转换 |
| `meshreorder <in> <ref> <out>` | 按参照网格恢复骨序（参照里有的骨排在前面、同序） |
| `meshdiag` | 网格诊断 |
| `tex2dds <tex> <dds>` / `dds2tex <template.tex> <dds> <out>` | TEX ↔ DDS（写 TEX 时借模板头部） |
| `mdfinfo` / `mdfrt` / `mdfbuild <spec>` | MDF dump / 往返 / 按 spec 生成 |
| `chaininfo` / `chainrt` / `chainbuild <spec>` | chain dump（反射全部字段）/ 往返 / 按 spec 生成（[chain 物理](CHAIN_PHYSICS.md) §1）。2026-12 起组可带 `"nodes": {字段: [逐节点值]}`（末值重复），用于逐节角度表；新版重建旧 chain 逐字节一致（便携包里的 DD2Tool 是之前的版本） |
| `rszdump <rsz 资源目录> <pfb/user> <out> [depth]` | 需要与当前 build 匹配的 RSZ 模板（TU3.2 后官方模板过期） |

### Win10 上 .NET 10 的 CET 坑

未装 CET 内核修复的 Windows 10 19044 上，.NET 10 SDK 的 `csc.exe` / `VBCSCompiler.exe` / `MSBuild.exe` 等 apphost 带 `CETCOMPAT`
标记，启动即报 `Your Windows doesn't fully support CET`。处理：用**便携副本**的 SDK，只对副本里的 exe 清除 PE 调试目录中
`IMAGE_DEBUG_TYPE_EX_DLLCHARACTERISTICS` 的 bit0（`clear_cet_flag.py`，原文件备份为 `*.cet.bak`）。不要改系统级 dotnet。

## 2. 开发控制台（REFramework）

- `karin_dev.lua`（只在开发时装，不随 Mod 发行）每 15 帧轮询 `reframework/data/karin_dev/cmd.json` = `{"id", "lua"}`，
  对新 id 在游戏线程上 `load` + `pcall` 执行一次，把返回值写到 `result.json`。返回值必须可 JSON 序列化。
- 帮助函数表 `K`：`K.player()`（`app.CharacterManager:get_ManualPlayer()` 与其 GameObject）、`K.comp(go, type)`、`K.child` /
  `K.children`、`K.tname`、`K.str`、`K.mesh_res` / `K.mdf_res`（建资源并取 holder）。
- 客户端 `devcmd.py <file.lua | -e "code">`：原子写入 cmd.json（先写 `.tmp` 再 replace），按 id 等结果。
- 这是本项目最省时间的工具：不重启游戏就能读对象、试 setter、装临时 hook、录数据。

## 3. 查询脚本（devqueries）

| 脚本 | 用途 |
| --- | --- |
| `player_state.lua` / `mockup_state.lua` | 玩家 / 菜单模型（`app.GUIMenuMockupList`）的网格与材质资源路径等状态 |
| `audit_joints.lua` | 遍历一个角色的缓存（字段、joint 列表 / 数组、`List<app.X>` / `app.X[]` 里含结构体）：own / dangling / foreign joint 计数；验收要求 dangling = 0 |
| `audit_foreign_refs.lua` | 子物体与场景里其他角色（约 1.2 s）对玩家 joint 的引用及失效数 |
| `audit_scene_refs.lua` | 全场景每个 `via.Behavior` 按同样规则遍历（慢，会卡游戏数秒） |
| `container_joints.lua` / `native_refs.lua` / `ubt_lists.lua` | 容器里的 joint 缓存、脚本缓存的原生 `via.*` 对象类型、UpperBodyTransformer 列表长度 |
| `chain_probe.lua` | 每个 joint 的世界位置，以及 chain 把它从 base（静止）旋转转开了多少 |
| `chain_live.lua` | **在线调物理**：按 setting id 设组倍率 `set_GravityRate / set_DampingRate / set_ElasticRate / set_MotionForceCoef / set_AngleLimitCoef`，返回链尖下垂 |
| `skirt_rec.lua` + `skirt_get.lua` | **逐帧录制**：BeginRendering 前把裙节点和大腿骨换到 Hip 静止系（毫米整数）存进表，`NFRAMES` 帧后停；get 写 `karin_dev/skirt_rec.json` |

- **Lua 给 float 参数传 `1.0`，不要传 `1`**：整数会被当作整数位传入 float 参数，读回约 0（一次「全部倍率 = 1」的基线因此作废）。
- 录制配合按键脚本：开始录制 → 按住 W 走 N 秒 → 取数据 → Python 计算节点到身体表面的深度。读档后头一两秒游戏不认输入，先试按一次确认角色在动。
- 坐标系：点 `p` 的身体系坐标 = `conj(qHip)·(p − hipPos)`，Hip 局部 X = 上、Y = 角色右、Z = 前。
- 随从 / NPC：`party_build_log.lua`（只读，记录每次身体构建的网格 / 材质 / chain 与目标对象）。

### 3.1 实机物理调参工具（`Scripts/live_tune/`，2026-12，只在源工程里，便携包未收）

| 脚本 | 用途 |
| --- | --- |
| `q_rec.lua` | BeginRendering 时逐帧记所选关节相对 `BaseLocalRotation` 的转角（°）、根位置、双马尾与尾巴首末节高差 |
| `rates.lua` | `ChainGroup.changeSetting(id)` 把组换到测试库 setting；`set_DampingRate` / `set_GravityRate` 等倍率对每组持续生效 |
| `run_rec.py` + `summ_run.py` / `summ_joints.py` | 取前台锁、保持前台，依次按住 W、S 各 1.8 s 从同一位置往返，中途截图，取回数据；输出跑动段每节摆动 sd、末端上甩、站立高差 |
| `q_follow.lua` + `run_follow.py` + `summ_follow.py` | 尾巴 / 双马尾尖端在根坐标系里的偏移（运动跟随前后对照） |
| `q_shaperec.lua` + `plot_shape.py`；`q_shape.lua` | 13 节形状逐帧记录 + 侧视 / 俯视图；单帧形状，尾巴组 BlendRate 0 = 关物理看纯动画 |
| `q_nodevel.lua`；`q_tip.lua` + `summ_tip.py` | 求解器节点的世界位置 / 速度；任意链尖端 |
| `q_camlock.lua`、`burst.sh` | 锁镜头 yaw / pitch（从侧面看跑动）；按住键连拍 |
| `q_follow_ctl.lua` | 运动跟随原型（开发用，发行代码在替换脚本里） |
| `remote/`：`rdev.sh`、`em.sh`、`tex.sh`、`runrec.sh`、`q_groups.lua` | 远端测试机上的同类工具：发送开发命令、运行时改自发光参数、换贴图、尾巴逐帧录制 + 往返跑、链组列表 |

- **测试 setting 库**：在 spec 里追加 setting，`chainbuild` 依次编号，打成测试 PAK；运行时 `changeSetting(id)` 切换，不用重启就能比几套参数。
- REFramework 的帧回调**注册后不能注销**：录制脚本用「只注册一次的钩子 + 每次加载都替换的全局 STEP 函数」；改了数据表名就要换新钩子。
  脚本里的全局变量（如当前 setting、倍率）换值时要显式写成 nil，否则沿用上一次的值。
- 帧率会变（本机窗口客户区有时掉到 1920×1080，帧率约翻倍）：逐帧记录要带时间戳（`os.clock()` 是墙钟，1 ms 精度），速度阈值用 m/s。

## 4. 反汇编托管方法

`DD2.exe` 磁盘上的 `.text` 未加密：`pefile` + `capstone` 按 image base `0x140000000` 反汇编。崩溃日志里的 `DD2.exe + 0x…` 就是 RVA；
REFramework 的 `method:get_function()` 给出方法地址。托管方法第一个参数是 VM 上下文，`rdx` = this；字段偏移用
`field:get_offset_from_base()` 对照（注意泛型基类的 −8 偏差，见 [运行时注入](RUNTIME_INJECTION.md) §7），枚举值用静态字段 `get_data(nil)`。
皮肤烘焙状态机就是这样拆出来的。hook 前看相邻方法地址间距：间距 0x20 的极小 / 折叠函数不要 hook。

**读材质母版里的着色器**（自发光公式就是这样读出来的，[技术合同](TECHNICAL_CONTRACTS.md) §5.1）：`.mmtr` 里嵌着多个 DXBC 容器，逐个拆出来；
对原容器跑 Windows SDK 的 `dxc -dumpbin` 得到代码；把容器里的 STAT 块当 DXIL 块重组一个容器再 `dxc -dumpbin`，得到反射信息
（变量名、cbuffer 布局与偏移）。读出的公式只算 `reference-inferred`，要用运行时改参数的对照实验确认。

## 5. 驱动游戏（自动化）

- 游戏忽略瞬时按键 / 点击：用 AutoHotkey 按住式（按下—保持数十毫秒—抬起）。窗口在后台时不渲染，截图是旧帧，每批动作前先激活窗口。
- **菜单逐步截图核对**：菜单记住上次焦点；每次按确认（F）前用模板匹配 / 亮度核对高亮项，不符就右键退出。盲按键序列曾误触
  「中途保存并继续游戏」覆盖了一次中途存档。
- 游戏内重读档（不写存档）：暂停 → System → Save →「放弃保存直接回到标题界面」→ 是 → 标题「继续」。
- 标题画面：关 REFramework 菜单（Insert）→ Enter → 首项高亮后 F。
- 结束进程：`DD2.exe` 和 `CrashReport.exe` 一起杀，并循环确认进程消失（taskkill 后要几秒才退）。
- 压力脚本：对话手势、走动、跳跃、攻击、蹲、暂停菜单、装备界面，每轮查进程与日志 `Exception occurred|hook error`。
- 与同机其它游戏自动化会话共用一个「前台锁」文件，拿到锁才动前台窗口，用完释放。
- Python 里用 `subprocess` 调 Git Bash 时用 `shutil.which("bash")`；裸 `bash` 会命中 `System32\bash.exe`（WSL）。

### 5.1 本机 4K 窗口（2026-12，`Scripts/local4k/`，只在源工程里）

主开发机的游戏窗口是 3840×2160（窗口模式），桌面缩放 150 %。上面那批按 1280×720 量坐标 / 模板的脚本在这里**不能用**
（压力脚本会在暂停菜单里盲按 F；「Reset scripts」点击脚本也失效 → 换脚本就重启游戏，约 2 分钟）。

| 脚本 | 做法 |
| --- | --- |
| `shot.py` | DPI-aware 的 PrintWindow 截图，不抢焦点；**按标题含 `Dragon` 找窗口**（RE Engine 游戏的窗口类都是 `via`，按类名取第一个时截到过同机另一个会话的 RE4） |
| `enter4k.py` | Steam 启动 → 模板识别自动保存提示 /「开始游戏」/ 标题菜单，只在识别到时按 Enter → 核对菜单首行高亮 → F → 等玩家 Mod 的首次维护日志；模板搜索范围 ±60 px（客户区高度见过 2120 / 2126 / 2160） |
| `activate.ahk <hwnd> <ms>` | 把窗口拉到前台并保持：**游戏只在窗口真正处于前台时模拟** |
| `approach.py <对象名> <远> <步数> <近>` | 按「镜头→目标」方位用相机相对的 WASD 小步走近 / 后退，把某个角色放到镜头前 |
| `q_camlock.lua`（live_tune） | 每帧在 LateUpdateBehavior 写 `app.UsuallyCameraController._Angle`（x = pitch，y = yaw）锁定镜头 |
| `fglock.py` | 与同机其它游戏会话共用的前台锁 |

- 注入的鼠标移动不转镜头（所以要写镜头角度）；`app.Character.warp` 对玩家和 NPC 都无效（所以要走过去）。
- 窗口句柄每次重启游戏都要刷新；旧句柄会让 AHK 激活 / 按住键脚本挂起。
- 野外随从搭话菜单的光标位置：先看各行左侧亮度；背景是亮岩石时不可靠，改用「按 Up 前后截图差分」，变化最大的两行就是光标的新旧位置。
- 随从指令键 1 = Go、2 = Come、3 = Help、4 = Wait；让随从 Wait 后玩家后退，可以把她放在镜头前指定距离。

## 6. 第二台测试机

DLC 只装在另一台机器上时，用 SSH（命令、文件）+ 用户会话里的计划任务（桌面输入与截图）远程测试：

- SSH 会话在 session 0，看不到桌面，从 SSH 启动的游戏不会出现在用户屏幕上 → 游戏要经桌面动作启动。
- 远端放 DD2Tool + 便携 .NET 运行时、同一个开发控制台客户端、按 Mod 暂存目录，以及「游戏未运行时安装其一、先删另一个 Mod 的文件、打印哈希」的安装脚本。
- 看脸用暂停菜单 Photo（拍照模式）。远端存档同样先备份、只读档。
- 不留临时文件；关掉自己打开的窗口；批量操作前请用户别动那台机器的键鼠。
- 2026-12 的变化：测试机重装后游戏由 Mod 管理器管理，PAK 名带序号前缀，换测试包只覆盖对应的那一个（先备份、测后还原并核对哈希）；
  旧的远端工具目录随重装消失，只用作开发命令的中转目录。开发控制台的结果用 SSH 直接读 `result.json`（发送脚本自带的结果匹配不可靠）。
- 每批按键前先确认游戏窗口在前台：不在前台时输入法会吃掉字母键（F、W）；那台机器的桌面可能有别人同时在用。
