# lilToon 外观跨引擎移植

**适用范围**
- 把 Unity lilToon 模型的外观（matcap、边缘光、自发光与流光、遮罩、半透明淡出）带进别的引擎的角色替换。
- 本文只写各作共通的做法、陷阱和闸门。着色器偏移、槽位名、参数数值留在各作文档里，不要跨作、跨 build 搬运。

**来源**（2026-12-09 → 12-28，各作证据等级以各自文档为准）
- 生化危机4重制版、怪物猎人：荒野：私有母材质 DXIL 补丁（RE4 案例（`games/resident-evil-4-remake/cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md`）、MHWs 案例（`games/monster-hunter-wilds/cases/KARIN_LILTOON_VARIANTS.md`））。
- 鬼武者：新生：原地补丁母材质（Ramune 案例（`games/onimusha-way-of-the-sword/cases/RAMUNE_SILKKITSUNE.md`））。
- 刺客信条：奥德赛：内嵌私有材质模板（lilToon（`games/assassins-creed-odyssey/LILTOON.md`））。
- 蝙蝠侠：阿卡姆骑士：着色器缓存里的私有着色器（着色器与 lilToon（`games/batman-arkham-knight/SHADERS_AND_LILTOON.md`））。
- 霍格沃茨之遗：只用原生材质参数做自发光，不改着色器（霍格沃茨之遗（`games/hogwarts-legacy/README.md`））。
- 绝地潜兵2：材质工坊编译的 lilToon 材质，编译后补丁加原生动态血迹（`games/helldivers-2/04_Materials_Textures_Namespace.md` §14）。
- 恋活：Unity 5.6 游戏，直接把原版 lilToon 编进 bundle（着色器与 lilToon（`games/koikatsu/SHADERS_AND_LILTOON.md`））。
- 求生之路2：第三方客户端补丁 L4N 的 NekoToon 着色器，参数几乎和 lilToon 一一对应，不改着色器（`games/left-4-dead-2/21-l4n-nekotoon-liltoon.md`）。

## 1. 核心结论

- **只改角色自己的着色，不动全局光照。** lilToon 的 matcap、边缘光、自发光、流光、遮罩都能在角色材质的 base pass / G-buffer 像素着色器里加出来。
  卡通明暗（toon ramp、阴影色）在延迟渲染里要改全局光照 pass，会影响全场景；蝙蝠侠：阿卡姆骑士因此跳过了它。
- **每个角色一份私有着色器 / 母材质。** 原生资源路径或 id 保持原样，别的角色和别的 mod 不受影响；一起安装的两个 mod 也不共用同一个私有文件。
- **参数从 Unity 资源里读，不要估。** lilToon 的材质参数、遮罩、渐变图都在 unitypackage 里，用 UnityPy 一类工具导出后按 lilToon 的公式复刻。
  奥德赛的 UnendingFlame v1 因为 unitypackage 晚到、先用了估计值，v1.1 改回真实参数。
- **游戏本身是 Unity 时先试原版 lilToon。** 恋活（Unity 5.6、线性、前向）可以直接跑 lilToon 本身，连卡通明暗都保留；但旧版 Unity 有自己的硬限制：
  5.6 播放器每个着色器程序最多 32 个贴图参数，超了整个着色器静默退回 Fallback，画面只剩底色、看着像对了。要按材质集裁功能，并离线数贴图参数。
- **游戏更新可能让补丁失效。** 补丁打在某一版母材质的字节上；游戏更新重建这份母材质后，旧补丁版本的材质整片不可见。每次更新后先检查。

## 2. 各引擎的落点

| 引擎（作品） | 落点 | 关键约束 |
| --- | --- | --- |
| RE Engine（RE4、MHWs） | 把母材质 `.mmtr` 复制到私有路径，补丁其中的 G-buffer 像素着色器（DXIL）；逐材质的层贴图和遮罩放进原生空闲槽位 | MHWs 的容器尾部带内容哈希（sha256 前 8 字节），不重算就会复用旧着色器；RE4 不需要。描述符堆下标为 −1 会导致 TDR，用 NullBlack 句柄兜底 |
| RE Engine（鬼武者：新生） | 原地补丁游戏实际请求的母材质 | 放到私有路径的母材质会让关卡加载卡死；记录表布局与 RE4 / MHWs 不同；每个容器有 8 字节缓存键要重算；只认游戏实际请求的版本后缀，基础包里同名旧后缀的副本是过时的 |
| Anvil（刺客信条：奥德赛） | 在角色数据里内嵌一份私有的材质模板副本 | 直接用原版模板会崩；玩家角色走 INSTANCED 版本的 G-buffer 排列；常量缓冲里有时间、太阳方向、玩家位置，没有场景曝光 |
| UE3（蝙蝠侠：阿卡姆骑士） | 着色器缓存里新增私有着色器记录 | 记录 id = 4 字节前缀 + 以前缀为种子的 DXBC CRC；记录尾部存绝对偏移，挪动后必须重定位，否则加载卡住；同 id 原地替换永远不生效，要用新 id；base pass 的两个像素着色器都要换 |
| Unity 5.6（恋活） | 原版 lilToon 2.4.1 打 4 处编译补丁，作为依赖打进角色 bundle | 每个程序 ≤ 32 个贴图参数（按材质集裁 `LIL_FEATURE_*`）；UsePass 在播放器里按名字解析，Pass 着色器要按 mod 加命名空间；配饰放角色层（10），否则角色灯不照；混合且写深度的材质队列要排到游戏皮肤（2350）之后 |
| UE4（霍格沃茨之遗） | 不改着色器：原生材质的默认排列已有 `Emissive Map` + `Emissive Brightness` 参数 | 只能做自发光；材质实例做不成双面，开放的单层片要复制一份反向面 |
| Source 1 + L4N（求生之路2） | 不改着色器：L4N 的 NekoToon 卡通着色器（只装着色器 DLL 即可），lilToon 参数逐项翻译成 VMT | 玩家必须装 L4N；描边是不透明外壳、不看 alpha；只有一层 `$basetexture2`，被 Boomer 胆汁占用；rim-UV 流光做成多帧 matcap |

同是 RE Engine，母材质容器里着色器记录的布局也逐作不同：RE4 在末尾追加（记录步长 0x108），MHWs 步长 0x110 且要重算尾部哈希，鬼武者只能原位放置并重写每个容器的缓存键。换作品时先探测记录表，不要照搬布局。
MDF 引用了但不存在的母材质，会让关卡加载静默卡住（无报错、CPU 空闲）；路径和后缀以 REFramework 的已访问文件日志为准，不要按 PAK 里的同名文件猜。

## 3. 层贴图与参数复刻

- **金属度：** Unity 的金属度 = `_Metallic × _MetallicGlossMap`。优化器生成的图集 ORM 可能把整片标成金属 1、粗糙 0（RE4 WatchCat 夹克因此偏暗、像镀铬）。先看 Unity 的 `_MetallicGlossMap`，再信图集。
- **rim-UV 渐变自发光**（`_EmissionMap_UVMode` = 4）：渐变图按 |N·V| 采样，不按网格 UV。奥德赛把它做成遮罩里的一格按 |N·V| 取值；阿卡姆骑士把渐变图排成图块并加流动。
- **正片叠底 matcap**（matcap 混合模式 3）：按 lilToon 的 `lilBlendColor` 公式复刻，不要当作加法。
- **半透明淡出**（`_AlphaMask` 等）：
  - 引擎有可用的 alpha test / dither：RE4 把遮罩写进私有通道，做 alpha test + 抖动丢弃；alpha test 的网格还会用 ShadowCast 像素着色器做深度预通道，那里要做同样的丢弃。
    奥德赛的抖动镂空要把该部件材质的 `ZPrePassEnabled` 关掉。
  - 引擎没有可用的半透明角色材质（阿卡姆骑士）：把淡出烘进颜色。颜色 = a·布料 + (1−a)·最近的皮肤（线性空间），lilToon 遮罩乘 a；图集缝隙的像素也要复制颜色，否则会渗出细条。
- **源 UV 上的细线**（电路纹、描边线）：线性存储 + 膨胀 + 增益，否则缩到图集分辨率后断线（奥德赛）。
- **遮罩合成：** PIL 对 RGBA 做缩放时按预乘 alpha 处理；遮罩的 A 通道若装的是边缘光遮罩，会把 RGB 一起抹掉。逐通道合成，再打包。
- **优化器图集丢掉的不只是金属度。** lilToon 的主色叠层（`_Main2ndTex` / `_Main3rdTex`）、HSVG 调色也不在图集里，要在线性空间按 lilToon 公式重烤反照率；发光子网格的图集 UV 可能退化成一小块或一条线，按源 UV 滚动的渐变还原不了，只能把该子网格 UV0 改回 Unity 源 UV（RE4 Karin_SSF）。
  能不拼图集就不拼：优化器的无图集交付保留源 UV 和每个源材质，遮罩直接画在源 UV 上（RE4 Ramune）。
- **优化器图集的 alpha 也不可信。** lilToon 的 AlphaMask（Replace / Multiply / Add / Subtract）带 Scale 和 Value，图集只烘了遮罩原值：Value ≠ 0 或 Scale ≠ 1 的地方 alpha 都错，Scale < 0 时整个反了（求生之路2 ExoFrame 护目镜：镜片不透明、镜框透明）。按图集 alpha 在减面前剔除会删掉看得见的几何。以 Unity 里的 lilToon 渲染为准，按 lilToon 公式重烘（`games/left-4-dead-2/21-l4n-nekotoon-liltoon.md` §5）。
- **G-buffer 通道没有光方向。** 逆光（Backlight）这类依赖光方向的特性只能用替身光，例如在「上方」和「−视线」之间插值；插值系数要在朝上的深色布料上检查。

## 4. 贴图编码陷阱

| 陷阱 | 现象 | 处理 | 出处 |
| --- | --- | --- | --- |
| texconv 输出 `_SRGB` 格式但没加 `-srgb` | PNG 被当作线性读入再编码，暗部抬高（64 → 137），整体发白 | 输出 sRGB 格式时加 `-srgb` | RE4 WatchCat |
| texconv 默认 mip 滤波按 alpha 加权颜色 | alpha 为 0 的像素从 mip 1 起颜色变黑；遮罩的 A 通道装边缘光遮罩时，远处 matcap / 发光消失 | 加 `-sepalpha`；修复前生成的遮罩、ALBD、法线全部重生成 | RE4 / MHWs |
| texconv `-keepcoverage` 用在大部分不透明、只有少量镂空的图集上 | 它按一个系数缩放整级 mip 的 alpha，不透明皮肤在 mip 1–5 降到 215 → 136；引擎把 alpha < 1 画成抖动，脸上出现规则网点、发暗、嘴部暗椭圆，越远越重 | 每个构建检查：mip 0 完全不透明的像素，在每一级 mip 的最小 alpha；只对真正需要覆盖率的贴图用该选项 | 刺客信条：影 v1.8（`games/assassins-creed-shadows/cases/ROVER_NAOE.md`） |
| UE3 `PF_A8R8G8B8` | 头里写 A8R8G8B8，载荷字节序是 R,G,B,A | 按载荷实际顺序写；文件名不要叫 `aux.*`（Windows 保留名） | 阿卡姆骑士 |
| 贴图组尺寸上限 | 4096 贴图在游戏里被降到 2048 | 查引擎的贴图组设置（阿卡姆骑士 `TEXTUREGROUP_CharacterHigh` 上限 2048，换成 `TEXTUREGROUP_Character`） | 阿卡姆骑士 |

## 5. 自发光与曝光

- **着色器读不到场景曝光时，未受光照的发光量要按最暗的场景定。** 奥德赛的墓穴、夜晚曝光按原版发光量级推算约为白天的 1000 倍（推断）；未受光照的自发光超过约 5e-4 ×「日光下的白」就会过曝、泛光，并把自动曝光拉低，暗处什么也看不见。
  做法：把发光色画进反照率（受光照，白天看得见），只保留极小的未受光照部分（奥德赛在暗墓里做 8 档扫描选 3e-5）。
- **色调映射会把高亮色漂白成白色。** 鬼武者的金色印记要加饱和、降峰值才保持金色。
- **贴花式发光要沿法线抬一点**（鬼武者 3 mm），否则被底层表面遮住。
- **展柜 / 模型查看器判断不了深色反照率。** RE4 展柜里黑色外套显成浅灰，反照率置 0 的诊断包仍读 136/255：灰来自底材质 PBR（模板的 Sheen、边缘光）加展柜曝光，不是反照率。
  先出一个只把该材质反照率置 0 的诊断包把两者分开，不要为了展柜去改反照率。另一个来源是替身逆光：lblend 太低（0.5）会把朝上的黑布照灰，交付用 0.9（Ramune 案例（`games/resident-evil-4-remake/cases/LEON_RAMUNE_SALTLINE.md`））。

## 6. 维护

- 基础包（网格、链、骨架、动作）改了，而 lilToon 只改材质和贴图时，用「变基」把基础包的改动带进 lilToon 包，不必重跑 lilToon 生成（RE4 `rebase_liltoon.py`，见 重定向一轮（`games/resident-evil-4-remake/cases/KARIN_RETARGET_ROUND_2026-12-12.md`））。
  例外：lilToon 版自己改过的网格（例如改写了自发光子网格的 UV）要在两份网格上分别打补丁。
- 改了材质的贴图数 / 属性数后，用回读检查 MDF。RE4 的 MDF 写出工具会保留非零的 `GPUBufferOffset`，写出的 MDF 读不回来，展柜一直转圈加载。
- 游戏更新后：比较原生母材质的 SHA-256 和容器头，不要只看资源后缀。MHWs 2026-12-05 的更新在后缀不变的情况下把容器版本从 4 升到 5，旧补丁版的 lilToon 材质整片消失、只剩脸，不崩溃；
  从新 PAK 重新补丁，旧包在旧 build 上照样能用（MHWs 案例（`games/monster-hunter-wilds/cases/KARIN_LILTOON_VARIANTS.md`））。
- 改注入器时只加辅助函数，再用旧层代码重建已交付的母材质，逐字节相同才算回归通过。母材质路径同时带层版本和角色后缀，一个角色一份。

## 7. 闸门

- 换掉所有可能画角色的着色器排列，并用一个整片染色的测试版证明换到了：奥德赛的玩家角色走 instanced 版本的 G-buffer 排列，只补非 instanced 的版本时画面毫无变化。
- 崩溃、洋红（缺着色器）、「没有变化」三种结果用只差一处的测试版区分；私有副本建在这个网格本来就在用的模板上，不要换成功能更多的模板（奥德赛：功能更全的原版模板一驻留就崩，只被 Karin 引用的模板不会按需驻留）。
- 离线着色器模拟器先验证它本身：奥德赛的模拟器修好之前贴图读取返回的是垃圾，之前的「逐位相同」结论不成立。
- 离线：回读每个私有着色器 / 母材质，确认 id、哈希、偏移已更新；回读贴图的格式、sRGB 标志和每一级 mip 的 alpha。
- 加载：先在最容易进入的场景确认不崩、不隐形；再到白天户外、室内暗处、夜晚各看一次发光是否过曝。
- 远景：拉远看 matcap、边缘光、发光是否还在（检查 mip）。
- 半透明 / 镂空：近景和远景都看边缘有没有硬边、有没有透出背面。
