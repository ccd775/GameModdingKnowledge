# 着色器与 lilToon（恋活 / Koikatsu）

## 1. 为什么能直接跑原版 lilToon

KK 是 Unity 5.6.2f1、线性色彩空间、前向渲染、4 盏像素光，和 VRChat 的 BRP 足够接近：不必像 RE Engine / UE3 / Source 那样拿游戏自己的着色器去近似，
可以把 lilToon 本身编进 bundle。分工（本项目的选择）：

- **脸、身体皮肤**：KK 原生（`Shader Forge/main_skin` 等）。腮红、眼泪、汗、妆面贴花、眼睛高光、视线都依赖原生面部着色器的属性，换成 lilToon
  可能全部失效；身体也用原生，脖子处的明暗才接得上。
- **头发、配饰、衣服**：原版 lilToon，参数取自 VRChat unitypackage 的材质。

## 2. 编进 Unity 5.6 的 4 处补丁

lilToon 2.4.1（MIT，上游 lilxyzw/lilToon）的 BRP 着色器，在 Unity 5.6 batchmode 里逐个编译报错找出 4 处，补丁脚本 `liltoon_kk_patch.py`：

1. `lts*.shader` 末尾的假 Pass（LightMode=Never，Unity 2022 防 UV 被裁的绕法）读 TEXCOORD4–7 和 SV_VertexID → 删掉（5.6 网格只有 UV0–3）。
2. `ZClip [...]` 是 2017.1 才有的 ShaderLab → 注释掉。
3. `LIL_FEATURE_IDMASK` 要 UV4–7 和 SV_VertexID → 关掉。
4. 5.6 没有内联采样器状态（`lil_sampler_linear_clamp` 报 "has no matching texture"）→ 两个共享采样器绑到两张隐藏的 4×4 白图（`_lilKKRepeatTex`
   重复 + 三线性、`_lilKKClampTex` 钳制 + 双线性，属性加进 Properties），并在顶点、前向片元（借 `BEFORE_OUTPUT` 钩子）、阴影投射、Meta 各阶段乘一个
   恒为 0 的 uniform `_lilKKSamplerTouch` 去「碰」一下这两张图；否则编译时把它们优化掉，采样器就绑不上。

另外：工程根下要放 5 个空的占位 include（`Packages/at.pimaker.ltcgi/...` 等 VRChat 包，都在未启用的 `#if` 分支里，但 5.6 导入时会扫描）。
`lilToon` 主着色器只是 UsePass 壳，实际代码在 `Hidden/ltspass_*` 里，打包时作为依赖一起进 bundle。

## 3. 编译通过 ≠ 在游戏里跑：32 个贴图参数

**Unity 5.6 播放器在 D3D11 下每个着色器程序最多 32 个贴图参数**（`invariant`，对 Unity 5.6）。原版 lilToon 的 FORWARD 用到 42–57 个；KK 读包时把这些 Pass
判为不支持，整个着色器退回 Fallback `Unlit/Texture`，画面只剩底色贴图，**看着像对了**。游戏根目录的 `output_log.txt`（Unity 播放器日志）里会有：

```
Shader 'Hidden/ltspass_opaque' uses 52 texture parameters, more than the 32 supported
Pass 'FORWARD' has no fragment shader
```

BepInEx 的 `LogOutput.log` 里没有这些。

解决办法照 lilToon 给 VRChat 优化时的做法，只开材质用到的功能：`liltoon_kk_features.py` 移植了 lilToon `lilToonSetting.cs` 的
`SetupShaderSettingFromMaterial` 和 `CheckTextures` 两套规则（MIT），按材质集改写 `ltspass_*.shader` 的 `LIL_FEATURE_*` 块：

```
python liltoon_kk_features.py apply <mats.json> <KMT 工程>/Assets/lilToon/Shader --ns <mod 命名空间>
```

WatchCat 全部 31 个材质合起来要 15 项功能、17 张贴图，裁完每个程序最多 22 个（`case-derived`）。每次打包后用 `bundle_texcount.py <bundle>` 离线核对
（UnityPy 读每个程序的 `m_TextureParams`，数字和播放器日志完全一致，超过 32 退出码 1）。换角色就用它的材质集重跑 `apply`。

## 4. UsePass 按名字解析：每个 mod 一个命名空间

`lilToon` 壳里的 UsePass 在播放器里**按名字**解析（序列化成 `m_UseName`）。两个 mod 如果都带名为 `Hidden/ltspass_*`、但裁法不同的着色器，会互相串用
（一个 mod 的材质用上另一个 mod 裁掉了功能的 Pass）。`--ns` 给每个 mod 的 Pass 着色器加命名空间，例如 `Hidden/ccd775_wc/ltspass_*`（`invariant`）。

## 5. 配饰放 10 层

Maker 的角色灯只照 10 层（Chara）。放在 0 层的 lilToon 只吃到深蓝的环境光，整件发暗发蓝；用 ME 把 Metallic 改成 0 几乎没变化，说明不是反射的问题。
第三方样例 bundle 里的对象全在 10 层；`KKCharBuild.cs` / `KKLilBuild.cs` 建 prefab 时全部设为 10。KK 自带的着色器不走 Unity 光照，所以原生皮肤看不出。

实机对照（agent 在测试机的 Maker 里，耳机 MachineEar + 徽章材质，`lts_twotrans`）：只打 4 处补丁时是 Fallback；裁功能后真正跑起来但在 0 层整件深蓝；
改到 10 层以后白色面板有卡通阴影，法线面板线、印字、蓝条都在；加强自发光的测试件条纹发青光，「红光」件整件发红；同一角度隔一秒的两张图有差别
（滚动发光在动）。与 VRChat 参考图的差异主要来自世界光照和后处理。

## 6. 渲染队列：透明材质要排在 KK 皮肤之后

KK 身体着色器 `Shader Forge/main_skin` 的队列是 AlphaTest−100 = 2350；VRChat 的身体一般 2000。WatchCat 的半透明袜子 `WF_Socks`（`lts_trans`，深度写入开）
沿用原件队列 2100，比皮肤先画，写进的深度把后画的皮肤挡掉，透过袜子看到的是场景。

规则：**混合（`_DstBlend` ≠ 0）且写深度、队列 ≤ 2350 的材质整体加 400**（袜子变成 2500）。`build_char.py` 在生成 spec 时统一处理。

同类未处理：宝石映射成不透明 `lts` 后还带着原件的叠加混合（`Mat_Gem` / `Mat_Plastic`：Dst=1、不写深度），排序上也可能被后画的东西盖掉；到 2026-12-23
没看到症状，没改（`hypothesis`）。

## 7. KK 不支持的变体与其他细节

- 宝石（`lts_gem`）、折射（`lts_ref`）KK 跑不了：配置 `shaderAlias` 映射到不透明 `lts.shader`，renderQueue 设为 −1。映射到 `lts_trans` 会让鞋尖消失。
- KK 配饰的 `useColor01–03` 设为 0，否则游戏用调色盘覆盖 lilToon 的 `_Color`。
- KMT 的 `ChaAccessoryComponent` 存根在编辑器里 Awake 时会改 `_Color*`：prefab 先以非激活状态建，材质参数最后再写一遍。
- 贴图注意 mip 的 alpha 和 sRGB / 线性（`textureColorSpace`），跨作经验见 `references/LILTOON_ACROSS_ENGINES.md`。

## 8. 拍照时的灯光（CharaStudio）

Studio 的角色灯只明显影响 KK 原生皮肤，lilToon 的头发和衣服几乎不变：灯调到 0.85 并转 10°–20° 后皮肤明显发暗、偏黄，衣服不变，看起来像皮肤材质出了问题。
画面过曝的根源是泛光。拍照时关泛光，角色灯保持 1.0 正面（[CharaStudio](STUDIO.md) §3）。

## 9. 未解决

- 从背后看，尾巴和后脑头发是一整块没有明暗的白色；正面和侧前方不明显。原因未查。
- 卡通明暗与 KK 原生皮肤的统一（皮肤走 KK 的 ramp，衣服走 lilToon 的阴影色）没有专门调过。
