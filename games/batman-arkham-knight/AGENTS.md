# Agent 入口（蝙蝠侠：阿卡姆骑士）

先读 [README](README.md)，再按当前问题进入对应文档。项目当前状态在独立工程的 PROJECT_STATE 里，不在这里；
本目录只提供方法、合同和已被证伪的假设。

## 接手一个新任务前

1. **核对游戏版本**：本目录快照是 Steam 版 build 13250859，包 ArVer 863 / LicenseeVer 32995。`bak_shadercache.py` 遇到别的包版本会直接断言失败。
   版本变了，先重新确认这些 `build-sensitive` 的东西再构建：补丁脚本写死的导出号（`patch_texparam` 的 `Exports[809]` / `[764]`，`bak_liltoon.py`
   断言 765 / 766 / 769 号导出的名字）、base pass 像素着色器 id、RFlaps 属性偏移（从 `Engine.upk` 重新读）、`BmSystemSettings.ini` 的贴图组上限、
   皮肤包的 TFC 引用（[技术合同](TECHNICAL_CONTRACTS.md) §1、§2）。
2. **看测试机上装了什么**：mod 是 `DLC\313100\` 下的文件夹（`KARINPT`、`KARINWC`）。**旧版或备份绝不能留在 `DLC\` 下的任何位置**，游戏会把它当成
   另一个皮肤包读进去；安装器把旧版移到 `<游戏目录>\_KarinModBackup\<时间>\`。
3. **测试机是共用的**：游戏和用户都在另一台机器上，用户自己的 agent 和应用也可能同时在用那个桌面。结束游戏、部署之前先确认用户不在用；
   多个会话按约定的锁文件协调，只删自己的锁；每一批按键前确认游戏窗口在前台（[验证与发布](VALIDATION_AND_RELEASE.md) §2）。
4. **分清这一轮改的是哪一类**：模型 / 权重、材质 / lilToon、物理、表情。一轮只让一类改动进入实机反馈。物理只改数值时，用
   `patch_chains.py <成品包> <hyb.json> --tune` 原地改成品包，不必重跑整条流水线。
5. **能重建再动手**：新版从上一个发布 zip 出发（`mkrel.py` / `mkrel_wc.py` 以它为底），任务 JSON 不能指向会话临时目录；
   混合骨架底包是 GUI 产物（UPK Explorer 导入 1190 个对象并改属性），没有脚本能从零重建，**保留它的持久副本**。

## 硬性规矩（本项目已付过学费）

- **比例不要靠改 RefSkeleton**：蝙蝠侠的 AnimSet `bAnimRotationOnly = false`，动画每帧写骨骼的局部平移。要 Karin 自己的比例，就用
  `upkcli insert-bones` 插偏移骨 `KO_<骨>`；参考局部值取**蝙蝠侠自己的 70 年代头网格**，不取混合骨架底包（它的锁骨、脚趾偏 6–8 cm）
  （[技术合同](TECHNICAL_CONTRACTS.md) §7）。
- **偏移骨的镜像表项必须是恒等**（ShuffleRotation 228、FlipRotation 0）。抄子骨的表项（如骨盆的 27）会让镜像动画把整个角色绕前向轴翻 180°。
  任何骨架改动之后跑 `mirror_check.py <包>`，两项计数都必须是 0。
- **改父骨要改所有共享这些骨的网格**：身体网格用头网格的组件空间骨骼变换、按自己的 RefSkeleton 蒙皮。每次构建末尾的 `skel_check.py` 必须报 0 不一致
  （[技术合同](TECHNICAL_CONTRACTS.md) §8）。
- **症状在调参后原样不变 → 查绑定和骨架，不再调参**（v1.2.2 把狐尾调硬三倍，折叠一点没变；原因是身体网格的父骨）。
- **不要在 FaceFX 上再花轮次**：v0.5.8–v0.5.10 三次改 Karin 包里的 FaceFX，游戏一次都没用（原因未知）。表情用蒙皮到 FcFX 骨的方式做，眨眼关闭
  （[表情](FACE.md)）。
- **新着色器代码 = 新 id**：id = 4 字节前缀 + 以前缀为种子的 `appMemCrc(DXBC)`；挪动的记录要重写尾部 +72 / +76 的绝对偏移；材质要有私有的
  StaticParameterSet 键；两个 base pass 像素着色器（顶点工厂 681 和 724 / 725）都要换（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §3）。
- **二进制补丁一律原地、定长、改前校验原值、重复执行时报错**。补丁链的顺序固定（[构建流水线](BUILD_PIPELINE.md) §6），不要手工跳步。
- **4096 贴图要同时改贴图组**：蝙蝠侠的 `Head_D` / `Torso_D` 属于 `TEXTUREGROUP_CharacterHigh`，`BmSystemSettings.ini` 把它封顶在 2048。
- **文件名**：不要把任何文件叫 `aux.*`（Windows 保留设备名）；按网格名生成的中间文件要防大小写冲突（`hair` 和 `Hair` 在 Windows 上是同一个文件）。
- **模型更新后先做三项对比**：新旧骨名清单、FBX 与 unitypackage 烘焙网格、最低顶点与模型原点（[构建流水线](BUILD_PIPELINE.md) §8）。
- **皮肤类材质的坑**：DECOWL 材质要把 `Cowl_Mask` 换成全白；哈莉格式的网格没有顶点色，皮肤 MIC 的顶点色位移要置 0（`patch_vdisp_zero.py`）；
  游戏没有可用的半透明角色材质，透明部件只能烘焙（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §1、§7）。
- **测试机操作**：游戏失去焦点就暂停；暂停菜单和主菜单会记住上次选中的项；恢复游戏用 Esc，任何 Enter 之前先截图确认光标；Photo Mode 里绝不按鼠标键；
  不用 Win+R + 粘贴启动游戏（[验证与发布](VALIDATION_AND_RELEASE.md) §2）。
- **不要声称实机通过。** Blender 姿势测试、FaceFX 仿真、往返导出、RFlaps 数值对比都只是 `offline-accepted`；agent 目测是 `runtime-load-pass`。

## 报告口径

结论归到 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 之一。
历史失败不删除；后来的证据只用于收窄旧结论的适用范围，并写明 supersedes 关系。本项目的例子：

- 「狐尾折到身下是 Anim 约束半径太宽，10 节累计能弯约 80°」（v1.2.2）→ `rejected`：调硬后用户实机仍看到折叠；真正原因是身体网格的 B1 父骨
  （v1.2.3，[物理](PHYSICS.md) §6）。
- 「RFlaps 大概在组件（角色局部）空间模拟，运动跟随是游戏限制」（v1.2.4，离线推断：类里没有世界空间 / 惯性属性、没有瞬移重置）→ `rejected`：
  弹簧 0、半径 10 倍段长的探针在跑动和滑翔时明显拖尾（v1.2.5，[物理](PHYSICS.md) §5）。
- 「头部深度偏移让皮肤压过袜子和裙子」（v0.5.5）→ `rejected`：关掉后照旧；真因是皮肤 MIC 的顶点色位移（v0.5.6，用户实机确认）。
- 「游戏复用同路径的原版 FaceFX」（v0.5.9）、「FaceFX 位置增量在骨骼自身坐标系」（v0.5.10）→ 都 `rejected`：改名、改坐标系后游戏里一模一样
  （[表情](FACE.md) §3）。
- 「蹲在边缘时双马尾向后伸直，是弹簧太硬 / Anim 目标跟着头」（物理第 1、2 轮）→ 收窄为：每一组参数下都一样，披风同样被吹起，记为游戏的边缘风
  （`hypothesis`，参数无关）。
