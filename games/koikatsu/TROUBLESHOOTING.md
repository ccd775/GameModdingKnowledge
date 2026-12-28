# 排障手册（恋活 / Koikatsu）

先确定症状出现在哪里（Maker / CharaStudio / 游戏场景）、哪具身体、什么姿势，再查下表。只在 Maker 抓取身体上、并脚站姿下看不出的问题很多。

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| lilToon 部件只有底色贴图，没有阴影、描边、发光 | 着色器程序超过 32 个贴图参数，退回 Fallback `Unlit/Texture`；`output_log.txt` 里有 "more than the 32 supported" | 按材质集裁功能（`liltoon_kk_features.py apply`），`bundle_texcount.py` 核对（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §3） |
| 一个 mod 的 lilToon 材质功能缺失，单独装时正常 | 另一个 mod 带了同名 `Hidden/ltspass_*`，UsePass 按名字串用 | 每个 mod 用自己的 `--ns` 命名空间 |
| lilToon 配饰整件发暗发蓝，改金属度无效 | 配饰在 0 层，Maker 的角色灯只照 10 层 | prefab 里所有对象设 10 层 |
| 外套变蓝、紧身衣变紫、头发变暗红 | 三角形没反绕，lilToon 描边壳（Cull Front）盖住了网格 | Blender → Unity 镜像换算后反绕三角形 |
| 双马尾上出现紫块和黑红条 | 包里两个同名 `Hair.mat`，按名字建表时用成了别的角色的头部图集 | 同名材质按 guid 区分（`upk_liltoon_dump.py`） |
| 游戏场景里腰、脚拉出一道道平行长条，Maker 里正常 | 衣服绑了 uncensor 身体特有的骨（趾骨、裆部骨），游戏随机换成没有这些骨的身体，运行时 null，顶点拉向世界原点 | 读权重时把额外骨并到原版祖先；`bundle_bonecheck.py`；`capture.request` 查 "null ordered bone"（[技术合同](TECHNICAL_CONTRACTS.md) §4） |
| 换一具身体后脚趾、裆部皮肤从衣服里顶出来 | 衣服是贴着抓取那具身体推出来的 | 身体遮罩（`bodyMask`，[构建流水线](BUILD_PIPELINE.md) §5） |
| 鞋面皱成一团，鞋里的深色内衬翻出来，鞋头发暗 | 闭口高跟鞋被按 KK 平脚外推 | `noFit` 保持原形，脚交给遮罩（`bodyMaskBelow`） |
| 鞋面上一道道粉色条纹 | 原形鞋里的袜子被贴身到 KK 脚上，从鞋里穿出 | `fitBlend` 让袜子在鞋里保持原形并内收 |
| 鞋口后面露出一圈空洞 | 身体遮罩上沿高于鞋口最低处 | 遮罩上沿压到鞋口以下（WatchCat 0.10，鞋口约 0.116） |
| 脚一分开，两脚之间拉出一根横板（抬腿、蹲下时是竖条） | 从 KK 皮肤搬权重时，鞋内侧离中线不到 1 cm，最近点落在另一条腿上，三角形跨左右 | 按源模型左右约束搬权重；`bundle_crossside.py`（[构建流水线](BUILD_PIPELINE.md) §6） |
| 裆缝、裙子开衩在分腿时拉丝 | 同上，中线附近的顶点 | 同上（中间顶点按源的左右比例 / 距离差混合） |
| 半透明袜子下看不到皮肤，透出背景 | 袜子队列 2100 早于 KK 皮肤 2350，又写深度 | 混合 + 写深度 + 队列 ≤ 2350 的材质加 400（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §6） |
| 鞋尖消失 | 宝石 / 折射变体映射成了 `lts_trans` | 映射到不透明 `lts`，renderQueue −1 |
| 尾巴变瘦；腰包、蝴蝶结、腰带挂件变窄变扁、被竖着拉长 | 挂在 Hips 上的非身体部件跟着 Hips 段的体型缩放（KK 的腰形：宽 0.84、高 1.46、深 0.99） | `segOverride` 的 `scale: "body"`，尾巴加 `frame: "a_n_waist"` 和 `fitPivot`；`waist_islands.py` 查（[构建流水线](BUILD_PIPELINE.md) §2） |
| 头发缝里看到额头皮肤 | KK 额头比源模型的发际线高 | `scalpCap` 头皮帽 |
| 头发被推出很远（约 5 cm） | KK 脸面具没有后脑，射线打到面具边缘 | 打到边缘的当作外部 |
| 头和配饰的拟合差约 10% | 桥接 OBJ 用 `BakeMesh` 后又乘了一遍变换，缩放节点下的网格放大两次 | `kkcap.obj()` 抵消（[构建流水线](BUILD_PIPELINE.md) §2） |
| 配饰颜色被调色盘覆盖 | `useColor01–03` 没设 0 | 设 0 |
| Unity 5.6 构建崩溃（`IsValidHandle(renderer.m_Handle)`，0xC0000005） | 在未激活 prefab 上设了 `updateWhenOffscreen` | 不设这个值 |
| 裁完 lilToon 后构建崩溃或只裁了一半 | 材质名带空格，经 shell 被拆开 | 用参数列表传 |
| CharaStudio 里第三方卡光脚 | 卡只在室外鞋槽放了鞋，Studio 默认穿室内鞋 | `rcall oci<i> SetShoesType 1`（[CharaStudio](STUDIO.md) §4） |
| CharaStudio 截图里有白圈 | 第二台相机 `Camera` 画手柄 | `rset go:Camera Camera.enabled 0` |
| Studio 成片皮肤发暗偏黄，衣服正常 | 角色灯调暗 / 转了角度；只影响原生皮肤 | 灯 1.0 正面，关泛光 |
| ChaAlphaMask 遮罩不生效 | 改了 manifest 没重启；或不是高模角色；或鞋型对不上槽 | 重启游戏；开 `Mask Texture Debug` 看合成图（[技术合同](TECHNICAL_CONTRACTS.md) §6） |
| 读第三方 / 同步盘里的卡或 zipmod 卡住 | 同步盘「仅在线」占位文件，读取会触发下载 | 用游戏目录里的实体副本 |
| 发按键无效（标题画面的快捷键） | 中文输入法吃键 | 不靠按键：点按钮，或干脆走插件（[验证与发布](VALIDATION_AND_RELEASE.md) §2） |

## 未解决

- 从背后看，尾巴和后脑头发是一整块没有明暗的白色（正面和侧前方不明显）。
- UF 的 `Mat_Gem` / `Mat_Plastic`（宝石映射成不透明 `lts`）还带着叠加混合、不写深度，排序上可能被盖掉；没看到症状。
