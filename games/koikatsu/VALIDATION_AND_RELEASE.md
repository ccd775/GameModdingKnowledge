# 验证与发布（恋活 / Koikatsu）

## 1. 离线闸门

每次构建后、上测试机前：

| 闸门 | 命令 | 证据级 |
| --- | --- | --- |
| 着色器程序的贴图参数 ≤ 32 | `bundle_texcount.py <bundle>` | `offline-accepted` |
| 衣服渲染器只用原版骨或植骨 | `bundle_bonecheck.py <bundle>` | `offline-accepted` |
| 没有跨左右的三角形 | `bundle_crossside.py <bundle 或 zipmod>`；构建时每个部件还和源模型的跨侧数比较 | `offline-accepted` |
| 挂件比例 | `kkfit/waist_islands.py <配置>`：腰部网格岛的尺寸比（挂件约 1，贴腰的腰带宽度约 0.7）；和第三方参照比时用 `ab_rest_mesh.py` 量参照 | `offline-accepted` |
| 结构 | `ab_tree.py` / `ab_mono.py` 看 prefab 层级、组件字段（层、植骨引用、DynamicBone） | `offline-accepted` |
| 卡 | `card_dump.py` 看槽位、鞋型、配饰挂点、扩展数据 | `offline-accepted` |

这些只说明包的结构对，不说明游戏里看起来对。

## 2. 测试机上的 Maker（经桥接插件，不碰桌面）

OpenKK 的 `KKChara.BepInEx` + `KKMEWearableController` 装在游戏的 `BepInEx\plugins\KKChara\`，只读写 `UserData\KKChara\` 下的队列文件。

1. **启动**：拿锁（§3）→ 用 `/IT` 计划任务启动游戏（SSH 会话里起的窗口看不见），约 2 分钟到标题画面。
2. **进 Maker**：标题画面的快捷键被中文输入法吃掉，只能点按钮（每次点击前先点标题栏取焦点并确认前台窗口）。进 Maker 后不再碰桌面。
3. **之后全部走桥接**（MCP 服务端或同功能的命令行）：`status`、`load-card`、`camera-set` + `capture`（后台相机渲染 PNG，自动复原相机）、`save-card`
   （必须是新文件）、换装状态、姿势、ME 读写、`zipmod_reload`。截图缩成 JPEG 再拉回本机（远程链路单次传输别太大）。
4. **换身体**：Body 标签 > Uncensor Selector > Body，至少看抓取那具（带额外骨）和一具不同的（例如 "[Female] Default Body F"）。
5. **运行时 null 骨**：在 `UserData\KKChara\` 放 `capture.request`，读回的 `runtime-structure.json` 里查 blockers 有没有 "null ordered bone"。
6. **姿势**：Maker 默认并脚站；横板、裆缝、开衩要换分腿的姿势看。
7. 取景：偏航 180 是正面、0 是背面；正脸取目标 y ≈ 1.40、距离 1.0。capture 自带的 `framing: head` 在这类卡上会框住整个人（脸部渲染器的包围盒太大），不要用。

插件自带热键 F8（抓运行时网格）、Shift+F8（应用 fit-result.json），往游戏发按键时别碰这两个。

## 3. 测试机是共用的

游戏装在另一台机器上，那台的桌面同时有用户自己的 agent、其他游戏会话在用：

- 启动前查进程列表（有别的游戏在跑就不启动，等用户确认）、其他会话的命令文件、锁文件；用原子创建的方式拿锁，不要「先查再写」（曾经覆盖过别人的锁）。
- 只用 `/IT` 计划任务启动，不用 Win+R + 粘贴。
- 用完立即 `taskkill` 关游戏、删临时目录、释放锁。
- 通用规则见 `references/TESTING_AND_PACKAGING_HYGIENE.md`。

## 4. CharaStudio

拍成片和做前后对照，见 [CharaStudio](STUDIO.md)。Studio 里看到的记 `runtime-load-pass`，写明地图、姿势、定格时刻、机位。

## 5. 交付物

- 一个角色一个 zipmod（`ccd775_karin_<名>.zipmod`）+ 一张 Maker 存出来的卡（`ccd775_Karin_<名>.png`）+ 截图。卡依赖第三方 headmod，要写明。
- 覆盖发布：文件名和 GUID 不变，卡不用换；把旧版 zipmod 从游戏的 `mods` 里删掉，不要留备份在 `mods` 下（Sideloader 会扫到）。
- 交付件写进同步盘时，大文件先删再写、写完 fsync、逐个核对 SHA256（同步盘出过块被清零）。

## 6. 未测场景（到 2026-12-28）

- v1.0.4（挂件全身缩放）只做了离线核对，CharaStudio、Maker、游戏里都没看过：当时测试机的桌面被别的会话占着。
- v1.0.3 没有在 Maker 和正式游戏（H 场景、自由行动地图）里看过；v1.0.1 / v1.0.2 修的长条、露脚趾、裆部露皮，用户还没有在游戏里复查。
- 半脱状态没做；男性角色、KKS（Sunshine）没试。
- DynamicBone 手感没有单独验收（参数按链名给，只在 Studio 舞蹈里看过不炸）。
- 其他 uncensor 身体（除抓取身体和 Default Body F）没看。
- KK_ChaAlphaMask 只在高模角色上生效；游戏里用低模角色的场景下，鞋和其他非上衣槽的皮肤顶出没有查过。
