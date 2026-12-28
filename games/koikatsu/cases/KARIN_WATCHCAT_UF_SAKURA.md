# 案例：Karin WatchCat / UnendingFlame / 樱花之舞 → 恋活人物卡（2026-12-18 → 12-28）

三套 Karin 服装（VRChat 模型，Optimized `.blend` + 原始 unitypackage）做成三张 KK 人物卡 + 三个 zipmod，作者标签 `ccd775`。头沿用第三方 `[Ashu]Karin` 的 headmod
（用户决定），脸和身体皮肤用 KK 原生材质，衣服、头发、配饰跑原版 lilToon。

## 部件去向（WatchCat 为例）

| 源部件 | KK 去向 |
| --- | --- |
| 脸（238 个形态键）、身体 | 不用：第三方 headmod + KK 身体；身体网格只作贴合和遮罩的参考 |
| 头发、猫耳 | 头部配饰，lilToon，DynamicBone（Hair_Root、front、side、Ribbon、Ear 各链） |
| 尾巴 | 腰部配饰，lilToon，DynamicBone |
| 耳机 MachineEar、胸牌 | 刚性配饰（耳机被减过面，用源网格） |
| 紧身衣 + 外套 + 背带 + 臂带 + 胸牌 | 上衣槽一个 prefab；外套 / 背带 / 腰包的骨链植骨 + DynamicBone；紧身衣和背带写身体遮罩 |
| 手套、袜子、鞋 | 109 / 111 / 112 槽 |

UnendingFlame 的 Optimized FBX 把材质并进了图集，材质从渲染器表和 UV 还原的源三角形标记取回；樱花之舞的刀从左手平举改挂左腰。

## 版本轨迹

| 版本 | 日期 | 改动 | 证据 |
| --- | --- | --- | --- |
| lilToon 测试件 v0.0.1–v0.0.3 | 12-18 | 只放耳机：4 处编译补丁 → 裁功能到 32 以内 → 10 层 | 第一版在 Maker 里像对了，其实是 Fallback（`runtime-rejected`，agent 查播放器日志发现）；裁功能后 0 层整件深蓝；10 层后卡通阴影、法线、发光、动画逐项对上（`runtime-load-pass`，agent 在 Maker） |
| v1.0.0 | 12-19 | 三张卡全流程：重定向、UV0 还原、推出、搬权重、lilToon、DynamicBone；修过绕序、抓取双重缩放、同名 `Hair.mat`、头皮帽、刀的位置 | agent 在 Maker 里用抓取身体看过；用户在游戏场景里看到腰和脚拉出长条、露脚趾、裆部露皮（`runtime-rejected`） |
| v1.0.1 | 12-21 | 衣服只绑原版骨（额外骨并到原版祖先），`bundle_bonecheck.py` 进构建 | 离线骨检查通过（`offline-accepted`）；同日被 v1.0.2 取代 |
| v1.0.2 | 12-21 | 身体遮罩（上衣原生 `OverBodyMask`，其他槽 KK_ChaAlphaMask）；WatchCat 鞋 `noFit` + `bodyMaskBelow` 0.10，袜子 `fitBlend` [0.06, 0.10, 0.004]；Unity 构建崩溃根因（`updateWhenOffscreen`） | agent 在 Maker 里用随机身体和 Default Body F 看三张卡（`runtime-load-pass`）；用户没有在游戏里复查 |
| CharaStudio 第一组成片 | 12-23 | 自写插件拍 9 张照片 + 2 段短片 | 拍摄中发现：WatchCat / UF 的鞋分腿时两脚之间拉出横板；用户在成片里看到 WatchCat 左腿的半透明袜子透出场景（`runtime-rejected`）；皮肤发暗是拍摄灯光设置，不是卡的问题 |
| **v1.0.3** | 12-23 | 搬权重按源模型左右约束（WC 鞋 363、UF 鞋 863 个跨侧三角形，另有背带、短裤、长袜、裙子开衩几十个）；半透明袜子队列 2100 → 2500；`bundle_crossside.py` 进构建 | 三个包跨侧三角形全部 0；CharaStudio 同场景同姿势 13 组前后对照：横板消失、袜子下能看到皮肤、其余不变（`runtime-load-pass`，agent）；Maker 和游戏里没看过 |
| 第二组成片 | 12-23 | v1.0.3 重拍，加入第三方 PicodraTech 卡共四人：11 张照片 + 3 段短片，第一组删除 | 用户指出 PicodraTech 光脚：那张卡只在室外鞋槽放了鞋，Studio 默认室内鞋；切 `SetShoesType 1` 后重拍 |
| **v1.0.4** | 12-28 | 用户拿 PicodraTech 卡对照，发现尾巴变瘦、腰部配饰被压扁。原因是挂在 Hips 上的非身体部件跟着 Hips 段的体型缩放；改成全身缩放 1.356，尾巴再带上 `a_n_waist` 的体型滑条。覆盖：三条尾巴、WatchCat 腰包 / 垂带 / 腹前带、UF 腰带三个挂件分支、樱花之舞前腰蝴蝶结和背后的结 | 尾巴包围盒 0.278×0.641×0.824 m 对参照 0.277×0.653×0.805，粗细一致；腰包、蝴蝶结的尺寸比从 0.6–0.7 回到 1 左右；Blender 前后对照；三项离线检查通过（`offline-accepted`）。CharaStudio、Maker、游戏里没看过 |

v1.0.4 的哈希（SHA256 前 8 位）：WatchCat `cd56c2b7`、UnendingFlame `e4439b9e`、樱花之舞 `da633c68`（v1.0.3 是 `b6c2148e` / `56c5327a` / `38975b31`）。文件名和 GUID 一直没变，卡没换。

## 这个案例留下的方法

1. **验收姿势和身体要「刁难」**：Maker 默认的并脚站姿和抓取身体，把 null 骨、皮肤顶出、跨侧权重三类问题全部藏住了。三类问题都是换身体或分腿才出现。
2. **从目标身体搬权重时守住源模型的拓扑语义**（左右、肢体段），并在构建时和源模型比较；这比事后在游戏里找横条便宜得多。
3. **同一请求文件、只换 zipmod 的前后对照**是最便宜的实机证据：插件驱动的 Studio 可以在几分钟内重拍同一组镜头。
4. **透明物体的队列要相对于游戏的皮肤队列重排**，不能沿用 VRChat 原件的数值。
5. **按身体局部形状量出来的映射只给身体和贴身衣服用**。挂件（尾巴、腰包、蝴蝶结）要保持源模型自己的比例，用全身缩放；尺寸拿同一具身体上的第三方
   参照量，比肉眼对比稳。

## 未做 / 未解决

- 半脱状态；男性角色；KKS 版。
- DynamicBone 手感没有单独验收。
- 背后看尾巴和后脑头发一整块白色、没有明暗。
- UF 宝石材质的叠加混合排序（未见症状）。
- v1.0.3 / v1.0.4 在 Maker 和正式游戏里的复查；v1.0.4 在 CharaStudio 里的前后对照。
- 刀仍按 Hips 段的均匀缩放 1.067（比全身小 21%）。
