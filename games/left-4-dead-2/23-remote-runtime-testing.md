# 测试机实机测试：RCON + VScript

2026-12-18 起，L4D2 的实机检查可以由 agent 在一台装了游戏的测试机上做（工作机上没装 L4D2）。这台机器的桌面和其他会话共用，所以整套做法围绕两件事：
不往游戏里敲键盘，测完把游戏和配置原样还回去。agent 在测试机上看到的结果记为 `runtime-load-pass`（agent 目视）；用户自己的验收仍然单独记。

通用的共享桌面规矩见 `references/TESTING_AND_PACKAGING_HYGIENE.md`。私有工作区的脚本在 `L4d2/tools/remote_test_kln55mi/`（README 有逐个脚本的说明）。

## 1. 环境和启动

- 先看任务列表和桌面锁：别的游戏在跑就等；锁用 CreateNew 原子创建（存在就失败，绝不覆盖），用完只删自己的锁。
- Steam 库里如果有过期的 appmanifest，`steam://rungameid/550` 可能找错库；直接启动 `left4dead2.exe`（同目录有 `steam_appid.txt`，Steam 在运行）。
- SSH 启动的窗口在桌面上看不见：用一次性的 `/IT` 计划任务启动，命令行 `-novid -console -insecure -usercon +rcon_password <随机> +map tumtara`。
  RCON 密码每次随机生成、只写进临时文件，测完把启动文件里的密码换回占位符并删掉临时文件。
- 关游戏：SSH 下 `taskkill /im` 关不掉，`/f` 可以，且不会改 `config.cfg`。

## 2. 为什么不用键盘

测试机开着中文输入法，控制台键（`）被输入法吞掉；每次 agent 调用都会有一个新的 PowerShell 窗口抢到前台，按 Shift 还会切换输入法状态。
所以完全不在游戏里打字：命令走 RCON，结果走 VScript 写文件，截图走桌面上的截图代理（只截、不发键）。

## 3. RCON + VScript

- 监听服务器的 RCON 绑在局域网 IP（192.168.x.x:27015），不是 127.0.0.1，要从 netstat 找。命令能执行（客户端变量如 `thirdperson`、`r_drawviewmodel`、
  `cl_drawhud` 也行），但回复是空的，`con_logfile` 经 RCON 设置也写不出东西。
- 结果用 VScript 输出：把 `.nut` 放进 `left4dead2/scripts/vscripts`（测完删除），`script_execute` 执行，`StringToFile` 写到 `left4dead2/ems/<name>`
  （UTF-16，带 NUL）。换地图后要重新执行这些脚本。
- `GetListenServerHost()` 在这里返回 null：用 `Entities.FindByClassname(.., "player")` + `!IsPlayerABot()` 找真人。
- 常用：传送 `SetOrigin` + `SnapEyeAngles`；变成某个幸存者 = 写 `m_survivorCharacter` + `SetModel`；胆汁 `HitWithVomit()`；切武器 `SwitchToItem`。
  `cam_idealyaw` 转不了第三人称镜头。
- **按角色编号选 bot，不按名字。** 订阅的 addon 会把 bot 改名（NamVet 变成 Bill），按名字排队就失效；`m_survivorCharacter` 才可靠。
- **第一人称手臂：** `sb_takecontrol <bot 名>` 接管能真正刷新手臂；改 `m_survivorCharacter` + `SetModel` 只有第一次刷新。旧身体要挪开，否则镜头在身体里面。
  L4D1 幸存者在 L4D2 地图上接管不了（bot 被改名成 "(1)Ellis"），要换 L4D1 地图。
- **特感：** `ZSpawn` + `nb_stop 1` 让它们停在原地但仍在播放动画（Witch 会定在 ragdoll 姿势）；`nb_stop 0` + 对自己 `notarget`，它们会去攻击 bot
  （骑乘、拉拽、吐酸都能看到）。要先 `sb_dont_shoot 1`，冻住后马上拍，否则很快被打死。点燃用 `DoEntFire(.., "Ignite", ..)`。

## 4. 地图

- **TUMTaRA**（Workshop 469986973，`map tumtara`；`changelevel` 不行）是首选：有展示假人和白地板（L4N 作者的亮度参照）。展示假人（`commentary_dummy`）播放
  `ragdoll` 序列 = 模型的参考姿势，看到 T-pose 不代表绑定坏了；要看动画用 bot + `sb_stop 1`。2026-12-28 那一轮地面在 z −203。
- c8m1 夜景适合看暗处，但订阅的 addon（坦克计时、8 人幸存者）会不停刷感染者把测试冲掉：`nb_delete_all`、`director_no_*`、关闪光灯。

## 5. 还原

- `addonlist.txt` 测前逐字节备份、测后逐字节还原（里面有非 ASCII 文件名，按 Latin-1 读写，绝不重新编码）；同槽位的其他替换测试时关掉。
  用户的 addonlist 在两次测试之间会变，备份每次现做，不要复用旧备份。
- `config.cfg` 同样每次现备份；旧的清理脚本从几天前的备份恢复配置，会覆盖用户后来的设置，已删除。
- 截图只处理自己编号段（≥ 100）的帧。旧的拼图脚本会消费并删除截图目录里的所有 `shot_*.png`，吃掉过别的会话的截图，已删除。
- 测完：强制关闭游戏 → 还原 addonlist 和配置 → 删 `.nut`、`ems` 输出、自己的截图 → 清 RCON 密码 → 释放桌面锁，并核对每一项。
