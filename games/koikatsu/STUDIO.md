# CharaStudio：拍照、短片与实机对照（恋活 / Koikatsu）

用途有两个：给交付的卡拍成片；以及在同场景、同姿势、同机位下做「改前 / 改后」对照，这是 v1.0.3 的主要实机证据。

## 1. 自写插件 `CcStudioCtl`

BepInEx 插件（`[BepInProcess("CharaStudio")]`，只在 Studio 里加载），源码在便携包 `scripts/studio/CcStudioCtl/`。全程不碰桌面：

- 请求：`<游戏目录>\UserData\ccstudio\req\<id>.txt`，一行一条命令；先写 `.tmp` 再改名，插件每 0.25 s 扫一次，取字典序最小的一个，挪到 `run\` 执行。
- 响应：`res\<id>.txt`，每条命令一行结果（`ok` / `ERR`），最后一行 `done`；先写 `.part` 再改名。
- 启动后写 `alive.txt`；`status` 返回 `studio=True` 才算就绪（冷启动约 2.5 分钟，整合包约 4,800 个 zipmod）。
- 客户端：游戏机上的 `st.py <请求.txt> [超时秒]` 排队并等结果；本机 `kst.ps1` 把请求文件经 SSH 传过去再调 `st.py`（主机名和目录用参数给）。
- 编译：`net35`，引用 `CharaStudio_Data\Managed\Assembly-CSharp.dll`（不是本篇那份）、`Assembly-CSharp-firstpass`、`UnityEngine`、`UnityEngine.UI`、
  `BepInEx`。源码复制到不同步的目录再 `dotnet build`（在同步盘里建会生成 `obj`）。
- 卸载：关 Studio 后删 `BepInEx\plugins\CcStudioCtl\` 和 `UserData\ccstudio\`。

## 2. 命令

| 命令 | 作用 |
| --- | --- |
| `status` | 场景、相机、角色列表 |
| `listmaps` / `listanims` | 导出 `maps.tsv`（本整合包 316 张地图）/ `anims.tsv`（4 万多个动作） |
| `init` / `map <no>` | 清空场景 / 换地图并等加载完 |
| `add <卡>` / `del <i>` | 加女角色（相对 `UserData\chara\female`）/ 删除；角色序号按加入顺序 |
| `pos` / `rot <i> x y z`、`scale <i> s` | 摆位 |
| `anim <i> g c n [t]`、`speed <i> v`、`pattern`、`optparam` | 动作（组 / 类 / 号，可选定格时刻）、速度、混合参数 |
| `look <i> 眼 脖子`（1 1 = 看镜头）、`face <i> 眉 眼 嘴`、`eyesopen`、`mouthopen`、`blink`、`hoho`、`hand` | 表情、视线、手型 |
| `coord <i> n`、`clothes <i> 槽 状态` | 换整套服装 / 单槽穿脱 |
| `cam tx ty tz rx ry rz 距离 fov`、`camget` | 相机；yaw 180 = 角色正面（角色朝 +Z） |
| `light 强度 rx ry [r g b]` | 跟随相机的角色灯 |
| `hideguide`、`fx` | 关手柄 / 中心点；刷新画面效果 |
| `shot <路径> w h [ss]` | 只渲染 Main Camera，超采样后存 jpg / png，不带 UI |
| `rec <目录> 帧数 fps w h ss <cam0 8 个数> [<cam1 8 个数>]` | `Time.captureFramerate` 定步长逐帧渲染，相机在两组参数间 smoothstep 插值；再用 ffmpeg 合成 mp4 |
| `rget` / `rset` / `rcall` / `rdump <根> <路径>` | 反射读写调用。根：`studio` `scene` `sysbtn` `cam` `maincam` `map` `info` `time` `render` `quality` `cha<i>` `oci<i>` `go:<对象名>` |
| `savescene` / `loadscene`、`wait` | 场景存取、等待 |

画面效果在 `scene` 的字段里（`enableBloom`、`enableDepth`、`depthFocalSize`、`enableVignette` …），改完调一次 `rcall studio systemButtonCtrl.UpdateInfo`。

请求文件的写法：`init` → `map` → `add` ×N → 摆位 → `anim` 定格（`anim i 7 22 3 0.62` + `speed i 0`）→ `light` / 效果 → `cam` / `shot`。
录制：`rec` 输出逐帧 jpg，`ffmpeg -framerate 30 -i %05d.jpg -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -movflags +faststart out.mp4`。

## 3. 拍摄经验（本整合包，`case-derived`）

- **截图里的白圈**：Studio 的第二台相机 `Camera`（depth 0，层 27/28/30）画的是手柄、中心点。`rset go:Camera Camera.enabled 0` 关掉；插件 0.1.0 截图时会带上它，
  下一版应只渲染 Main Camera。
- **皮肤变暗**：角色灯只明显影响 KK 原生皮肤，lilToon 部件几乎不变。过曝的根源是泛光：关泛光，灯保持 1.0 正面。
- **地图朝向**：花田（100019705）四面都能拍；神社（100019692）从 yaw 0 方向看是红枫远景，角色要转 180°；海滩（100019675）、未来大厅（100019737）、
  夜景天台（100019665）正面可用；演唱会舞台（100019685）的「ライブ フル」带走位，会退到麦克风架后面，不适合用。
- **原地不走位的舞**：`7 22 3`、`7 22 4`（スタジオ → ダンス 3 / 4）；`7 22 6` 会走位；挥手 `0 10 3` 只播一次。
- **站姿**：四人合影试过 41 个，好看的是 `0 1 12` 倚站、`0 1 27` 手势、`7 65 0` 举手。
- **画面**：泛光关、景深开（焦距 0.6、光圈 0.6）、暗角开；照片 2560×1440 / 1440×2560、2 倍超采样；短片 1080p30。

## 4. 室内鞋 / 室外鞋

Studio 里角色默认穿室内鞋（kind 7）。本项目的卡两个鞋槽放同一双鞋；第三方的 PicodraTech 卡只在室外槽放了鞋（室内槽为 0），默认光脚。
加角色后统一执行 `rcall oci<i> SetShoesType 1`。查卡的鞋槽用 `card_dump.py`，看 coord0 服装 id 的最后两位。

## 5. 用 Studio 做实机对照

v1.0.3 的验证做法（agent 在测试机上，`runtime-load-pass`）：

1. 旧版 zipmod 在游戏里，按固定请求文件拍一组：蹲姿、ダンス3 定格在 0.25 / 0.62 两个分腿时刻、站姿 `0 0 6`，脚部近景、袜子近景、胸前和背后，共 13 张。
2. 关 Studio，换新版 zipmod，同一请求文件再拍一组。
3. 左右拼图逐张看：两脚之间的横板没有了，半透明袜子下面的皮肤能看到了，其余部位前后看不出差别。

要点：同一请求文件、同一地图、同一定格时刻，只换 zipmod；改了 zipmod 要重启 Studio（Sideloader 启动时加载）。
