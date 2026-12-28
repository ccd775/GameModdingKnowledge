# L4N NekoToon：在 L4D2 里还原 lilToon 外观

**适用范围**：把 Unity lilToon 模型（优化器 atlas 版）做成 L4D2 角色替换，材质全部用 L4N 的 NekoToon 着色器。2026-12-18 起本库的
L4D2 mod 只做 L4N 版，不再出原版 VertexLitGeneric（VLG）版；没装 L4N 的玩家不在考虑范围内。

**来源与证据**（2026-12-18 → 12-28）：

| 内容 | 证据 |
| --- | --- |
| WatchCat → Zoey v0.1（第一个 NekoToon 包，滚动发光 + 胆汁） | `runtime-confirmed`：用户实机看后认可（2026-12-19） |
| 第二批 12 个替换 v0.1（[案例](22-l4n-batch2-case-study.md)） | agent 在测试机实机过了一遍（2026-12-21）；用户随后指出半透明和胆汁的问题，这两项 `runtime-rejected` |
| v0.2 修正（半透明、胆汁 v2、`$basetexture2lighting 0`） | agent 在测试机实机 A/B（2026-12-28，`runtime-load-pass`）；用户验收待定 |
| 无胆汁变体 | `offline-accepted`（只做了静态检查） |

测试机上的实机流程见 [测试机实机测试](23-remote-runtime-testing.md)。

## 1. L4N 和只装着色器

- L4N（Left4Neko）是 Starfelll 做的 L4D2 客户端补丁，附带 NekoShaders（NekoToon 卡通、PBR 等）。原 Workshop 条目已下架，现在靠第三方整合包
  （GitHub `NPCodex/L4D2_Dxvk_32to64_Bridge-Nightlybuild`，v1.5.17 内含 L4N 2.55.0）流传。作者只保证游戏版本 2.2.4.3。
- **完整 L4N** 替换启动 exe、加载内存补丁 DLL；**只装着色器**就够用 NekoToon：`left4dead2/bin/game_shader_generic_neko.dll` +
  `left4dead2/shaders/fxc/*.vcs` + `materials/l4n`（共 43 个文件，DLL 只导入 tier0 和 kernel32），由引擎自己加载
  `game_shader_generic_*`。测试机（L4D2 2.2.3.0，buildid 23990068）上只装着色器就能正常渲染 NekoToon。启动加 `-insecure`。
- 参数文档是整合包里的 `left4dead2/shaders/fxc/nekotoon.vmt`（v3.1）。私有工作区 `L4d2/ref/L4N_NekoToon/` 留了整合包原件和调研摘要。
- L4N 的许可条款没找到。我们的包只引用着色器名 `NekoToon`，不带任何 L4N 文件；README 里写明需要 L4N（只装着色器即可）。

## 2. lilToon → NekoToon 对应

NekoToon 明显照着 lilToon 设计，大部分功能能一对一翻译。完整映射表在私有工作区 `L4d2/tools/liltoon2nekotoon/README.md`。

| lilToon | NekoToon | 要点 |
| --- | --- | --- |
| 1st/2nd Shadow | `$lightwarptexture`，每个材质一张 256×2 渐变图 | 第 0 行全白、第 1 行是阴影渐变；mask1.G = 阴影强度遮罩，作 V 坐标在两行间插值。渐变图按线性采样 |
| MatCap / MatCap2nd | `$matcap` / `$matcap2`，模式 Normal/Add/Screen/Multiply → 3/2/4/1 | 只开第 2 槽的材质挪到第 1 槽（NekoToon 要求先开 `$matcap`） |
| Rim / RimShade | `$rimlight` / `$rimshade*` | 边缘光没有颜色参数，Boost 用颜色亮度近似 |
| Outline | `$outline`，粗细 = `_OutlineWidth`(cm) / 2.54 | 外壳不看 alpha，见 §5 |
| Emission（UV0） | `$emission` + 发光遮罩 + `$emissiontint` | Blink 用 Sine 代理 |
| rim-UV 滚动发光（`_EmissionMap_UVMode 4`） | matcap 第 2 槽放多帧 matcap，AnimatedTexture 代理驱动 `$matcap2frame` | 见 §3 |
| `_Cull 0` | `$nocull 1` + `$flipbackfacenormal 1` | lilToon `lts_twotrans*` 也是双面 |
| cutout / 半透明 | `$alphatest` / `$translucent` | 判定 alpha 时先把材质区域向内收 6 像素，否则 UV 岛缝隙让每个材质都像半透明 |

做不了：Glitter、Main2nd/3rd（只有一层 `$basetexture2`，且被胆汁占用）、Dissolve、距离渐隐、Backlight（近似成边缘光）。不支持 `$phong`，反光用 matcap。
颜色按 Unity 线性工程处理：≤1 的颜色 sRGB 转线性，HDR 原样。

流程：`bl_dump_blend.py`（Blender 里导出 atlas UV 三角形）→ `xfer_nekotoon.py`（lilToon 遮罩从 Unity UV0 转到 atlas UV）→
`build_nekotoon.py`（VMT、遮罩、渐变图、matcap、manifest）→ `check_vtf.py`（VTF 头、解码、贴图闭包）→ `assemble_l4n.py`
（和模型 loose 树合成、拒绝不能发布的原版文件、vpk.exe 打包）。压缩格式（DXT1/DXT5/ATI1N）用 texconv 生成，vtex 出不了 ATI1N。

## 3. 滚动发光 = 多帧 matcap

rim-UV 渐变只取决于 |N·V| 和时间，正好等于 matcap 的半径。第 k 帧按 lilToon 的 ST / 滚动 / 旋转公式采样渐变图，存成多帧 matcap
（默认 128²、16 帧/秒，一个滚动周期一圈；WatchCat 用 2 秒 32 帧），AnimatedTexture 代理写 `$matcap2frame`（NekoToon 的 DLL 注册了这个参数），
Add、不受光，mask1.B 当发光遮罩。第 2 槽被占用后，原来的两张 Add matcap 合成一张放第 1 槽：两张都无遮罩时线性相加是精确的，有遮罩时按能量混合（近似）。
HDR 强度压到 1；正交视角近似。用户 2026-12-19 实机看后认可。

## 4. Boomer 胆汁

原版 `survivors_it_shared.vmt` 是 `$detail` + IT 代理；NekoToon 没有 `$detail`，改挂 `$basetexture2`：Multiply，tint `[2 2 2 α]`（= mod2x），
IT 代理 → `$itamount` → Equals → `$basetexture2tint[3]`。mask2.B 必须是 1。`survivor_it` 是游戏自带贴图，不随包发布。

**v1（固定 UV 缩放 3）被否决。** 优化器 atlas 各材质的纹素密度差到 7 倍（头发、尾巴稀，脸和饰品密），胆汁斑块大小差得离谱，半透明的头发和衣服还没有胆汁层。

**v2（v0.2 起）：每页 atlas 烘一张胆汁贴图。** 在绑定姿势的模型空间里把 `survivor_it` 三平面投影，周期固定（原版幸存者约 27 su；批次 2 用 24 su），
烘进 atlas UV，DXT1 带 mip，`$basetexture2scale 1`。UV 岛外的背景要用最近的已烘像素填：triangle-soup 式的 UV（Chrome 的头发材质 759 个岛、中位数 2 个三角形）
在低级 mip 会把中性灰渗进来，远看尾巴上出现菱形格。半透明的头发和衣服也加胆汁层（最外层的 Karin_Alpha 不加）。私有工具 `b2_bile.py`。

**`$basetexture2lighting 0`。** Multiply 层开着光照会在已受光的底色上再被照一次（光照平方）：亮处正常，暗处接近纯黑，对比之下干净的部分显得过亮。
测试机实机 A/B（c8m1 夜景近景，同一时刻四个角色）：lighting 1 近乎全黑，0.5 暗橄榄色，0 正常可读，且 0 不会自发光；TUMTaRA 白地板上都可读、1 偏暗。

**`$DarknessLimit 0` 不要用**：同一组 A/B 里开了它的角色在暗室里整个消失。保持默认。

**无胆汁变体**：从成品里删掉 `$basetexture2*` / `$itamount`，删掉 IT 代理和正文里引用这两个参数的代理（AnimatedTexture、Sine 等发光代理保留），
空的 Proxies 块整块去掉，删掉胆汁贴图，标题加标注。和普通版占同一槽位，只能启用一个。检查：只有胆汁相关的行被删、其余文件逐字节相同、贴图闭包完整。

## 5. 实测得到的坑

- **描边壳不看 alpha。** `$outline` 画的是一层不透明的背面外壳，颜色是描边色。大面积低 alpha 的半透明材质开了描边，透过去看到一整件描边色的壳
  （Riptide 半透明白雨衣在游戏里成了深蓝色实心外套）。半透明材质不开描边；头发的半透明边缘这类细条离线渲染看不出壳，可以保留。
- **优化器 atlas 的 alpha 不可信。** atlas 把 lilToon Replace 模式的 alpha 直接烘成遮罩原值，没有算 `_AlphaMaskValue` / `_AlphaMaskScale`：
  Riptide 雨衣（mask + 0.5）在 atlas 里是 0；ExoFrame 胸前薄膜（mask − 0.462）偏不透明；护目镜（1.021 − 0.92·mask，Scale < 0）整个反了，镜片不透明、镜框透明。
  拿这张 atlas 在减面前做 alpha 剔除，会把看得见的镜框整块删掉。做法：
  1. 在 Unity 里用 lilToon 渲染原 prefab 当参照（2022.3 内置管线，batch mode 出正面、四分之三、头部特写），不要只看 atlas。
  2. 按 lilToon 的公式（`_MainTex × _Color`、Main2nd、AlphaMask 的 Scale/Value）把底色和 alpha 重新烘进 atlas UV（私有工具 `xfer_color.py`）。
  3. 网格拓扑和 Unity 对不上（优化器减过面）时逐纹素转移：atlas 纹素 → Blender 网格上的点 → 仿射 ICP 对齐的 Unity FBX 三角形 → UV0 → 遮罩值。
  4. 被误删的几何从 Blender 网格补回 SMD（同一张 atlas UV，刚性绑到原来的骨），再编译。
- **`$allowdiffusemodulation`。** NekoToon 默认 1。游戏会给活的 Witch 调色，它的原版 VMT 写 0；照默认值，活 Witch 整只变成荧光黄绿（展示用的假人正常）。
  每个槽位跟原版 VMT 的值走：Witch 写 0，其余特感原版都是 1。
- **暗图上偏亮。** NekoToon 角色在 c8m1 这种阴雨夜图上显得很亮。L4N 作者的标定是 TUMTaRA 白地板旁边，亮处略亮于地板；在暗图上要另看。
- **半透明 + alphatest 的阈值要实测。** Riptide 的帽檐 / 手机壳材质按 lilToon 重烘后 alpha 都 ≥ 0.5，alphatest 阈值 0.4 会把透明手机壳画成不透明，0.6 才对。

## 6. 闸门

- 离线：每个 VMT 的着色器是 NekoToon、包里没有 VLG 的 VMT；贴图闭包（发布的贴图 + 游戏自带白名单）；`check_vtf` 解码最大一级 mip；VPK 与 loose 树逐条比对 CRC。
- 半透明材质：拿 Unity 参照图逐处比对（正面、侧面、透过半透明看后面），离线渲染时把描边壳也画出来。
- 胆汁：离线按低级 mip 看一遍远景（菱形格）；实机在亮图和暗图各看一次，同一时刻对比 lighting 档位。
- 每个特感槽位：对照原版 VMT 的代理（燃烧等）和 `$allowdiffusemodulation`；看活实体，不只看展示假人。
- 实机：只装着色器的 L4N + `-insecure`；TUMTaRA 白地板做亮度参照。
