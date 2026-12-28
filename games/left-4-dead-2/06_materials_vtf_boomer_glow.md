# 材质：VTF、Boomer 胆汁与低亮度发光

本文讲 L4D2 幸存者世界模型替换里 `VertexLitGeneric` 材质的做法：Boomer 胆汁、VTF / VTEX、法线贴图、
低亮度发光和透明。机制来自游戏原生文件、参考 mod 和 Karin PT 的实机结果；§11 的数值只属于 Karin PT
（`case-derived`），别的角色要重新算、重新实测。静态检查、HLMV 预览和游戏实测各自能证明什么，见 §7。

L4N NekoToon 材质（2026-12-18 起本库只做这种）没有 `$detail`，胆汁、半透明和描边的做法都不同，见 [L4N NekoToon](21-l4n-nekotoon-liltoon.md)。

## 1. Boomer 胆汁怎么上到角色身上

游戏原生 VPK（安装目录 `left4dead2/pak01_dir.vpk`）里的 `materials/models/survivors/survivors_it_shared.vmt`，
核心内容是：

```vmt
VertexLitGeneric
{
    $detail "models\survivors\survivor_it.vtf"
    $detailscale 3
    $detailblendfactor ".001"
    $detailblendmode 0
    $ITAmount 0
    Proxies
    {
        IT
        {
            resultVar $ITAmount
        }
        Equals
        {
            srcVar1 $ITAmount
            resultVar $detailblendfactor
        }
    }
}
```

- `IT` proxy 从游戏状态取胆汁覆盖量，`Equals` 把 `$ITAmount` 写进 `$detailblendfactor`。
- `models/survivors/survivor_it.vtf` 作为 detail 层盖在角色材质上。
- 原生 Rochelle 的 `producer_body_it.vmt`、`producer_head_it.vmt` 都 patch 这个共享材质，她的 QC 里有普通和
  `_it` 两组 skin family。

所以判断 Boomer 兼容性，看的是共享材质、detail 和 proxy 这条链是否还在最终的着色器通道里，而不是 VMT 里
有没有 `$nodecal 0`。`$nodecal 1` 和胆汁是两回事：参考 mod 保留了 `$nodecal 1`，照样通过共享的
`$detail` / `IT` proxy 接收胆汁。

## 2. 世界材质：patch 原生共享材质

需要接收胆汁的普通幸存者世界材质，用 `patch` 包装原生共享材质：

```vmt
"patch"
{
    "include" "materials/models/survivors/survivors_it_shared.vmt"
    "insert"
    {
        "$basetexture" "models/survivors/example/example_color"
        "$bumpmap" "models/survivors/example/example_normal"
        "$halflambert" "1"
        "$nocull" "1"
        "$nodecal" "1"
    }
}
```

- 模型 SMD / DMX 实际引用的每个可见 `VertexLitGeneric` 世界材质都这样处理，不能只改身体或头。
- `include` 指向游戏自带的共享材质，mod 里通常不需要复制这个文件。
- 不要在 `insert` 里再写 `$detail`、`$detailblendfactor` 或同名 `IT` proxy，会覆盖或破坏共享的胆汁层。
- `EyeRefract`、纯加法特效等非标准材质不能照搬这个 patch，按各自着色器的能力单独判断。
- 原生角色也可以用 `_it` 第二组 skin family 切到胆汁材质。自定义的单皮肤模型直接 patch 共享材质更简单；
  如果走 `_it` 皮肤族，要同时验证 QC 的 `$texturegroup`、材质顺序和运行时的皮肤切换。

## 3. VTF / VTEX 构建

源图、VTEX 中间输入和游戏输出分开放：

```text
source_png/       原始或已锁定的 PNG
materialsrc/      VTEX 输入的 TGA 与同名 .txt
compile_sandbox/  VTEX 输出的 materials/.../*.vtf
game/             验证过、准备发布的散装 addon 树
release/          最终 VPK 与候选清单
```

- 已锁定的 PNG、Blend 和已验收的 VTF 不直接改，每次构建用独立的工作目录。
- 颜色带 alpha 时用能保存 alpha 的格式，例如 DXT5；不需要 alpha 的法线或遮罩可以按质量和体积预算用 DXT1。
- 必须生成完整 mip 链。只有最高一级的 VTF，在远处、缩放和斜视角下会明显闪烁、出锯齿。
- VMT 里的贴图路径从 `materials/` 之后写起，不带扩展名。打包前按不分大小写检查路径唯一。
- VTEX 可能多生成一份 `.pwl.vtf`。PC 世界材质不引用它，记录后删掉，别把用不到的平台副本打进 VPK。
- 记录 VTEX 命令、退出码、stdout / stderr、工具哈希、输入哈希、输出哈希、VTF 头信息，以及所有后处理改过的字节偏移。

VTEX `.txt` 常用配置：

```text
// color_alpha
"dxt5" "1"
"numchannels" "4"

// tangent-space normal
"normal" "1"
"invertgreen" "1"
"numchannels" "3"

// RGB mask
"numchannels" "3"
```

颜色空间：

- 颜色贴图按 sRGB 处理。
- 切线空间法线按线性数据处理：设 normal flag，不能同时带 sRGB flag。
- 发光遮罩按颜色还是按线性遮罩采样，要结合目标 Source 分支和实际着色器验证，不能只看 PNG 的 ICC 信息。
- 本项目用的 L4D2 VTEX 没法通过 `.txt` 的 `srgb` 键可靠地设置目标头标志。构建器如果要补写 VTF 头，
  只改已知的 flags 字段，并验证变化只发生在头偏移 `20..23`；不做没有审计的二进制改写。

## 4. 法线贴图

Blender / VRM 常见的切线法线是 OpenGL 约定，Source 1 的目标材质通常要 DirectX 方向。流程：

1. 确认源法线的约定，不按文件名猜。
2. 把未使用 UV 区域里的纯黑 `(0,0,0)` 改成中性法线 `(128,128,255)`。
3. 缩放时把 RGB 解码成向量，缩放后重新归一化，再编码回 RGB。
4. 绿色通道只翻一次。VTEX 用了 `invertgreen 1`，预处理脚本就不能再翻。
5. VTF 带 normal flag、不带 sRGB flag，mip 链完整。
6. 解码最终 VTF，检查向量长度、绿色通道方向、UV 岛边缘和 mip 污染。

黑色填充不处理，重采样时会把彩色法线混进 UV 岛边缘；绿通道翻两次，凹凸方向整个反过来。这两类问题光看
「VTF 编译成功」发现不了。

源资产没有皮肤 / 面部法线、粗糙度或金属度贴图时，不要悄悄伪造再说是还原。可以用保守的常量材质参数，
但要把缺的通道写成限制。

## 5. SelfIllum 低亮度发光

要和标准 `VertexLitGeneric` 光照、Boomer detail 共存时，用独立的 SelfIllum 遮罩：

```vmt
"$selfillum" "1"
"$selfillummask" "models/survivors/example/example_selfillum_mask"
```

- 用独立的 `$selfillummask`，不要默认占用 `$basetexture` 的 alpha：底图 alpha 往往还管着透明或 alpha-test。
  只写 `$selfillum 1` 不给遮罩，会回退到底图 alpha 这类隐式来源，可能和透明用途冲突，也没法稳定控制全身亮度。
- 遮罩是强度数据：黑色不发光，白色接近满强度。它是正常光照与自发光之间的插值权重，遮罩越高，正常光照被压得
  越多。所以不要用「高遮罩 + 很低的 tint」模拟低亮度（例如 128/255 的遮罩再乘很低的 tint），表面会变暗、
  失去正常照明。
- 动漫角色要的「夜里还能认出来」通常只需要很低的字节值，不要默认用纯白。
- 一张很小的常量 VTF 就能给整个材质提供均匀的低亮度填充。常量纹理也要带 mip，并解码最终 VTF 看压缩后的数值。
- 有作者发光图的部位，把源灰度重映射到一个低范围，而不是直接用 `0..255`。这样普通区域只有轻微填充，
  标记区域略强，正常受光也保留。
- SelfIllum 只让材质在暗处保持可见，不会给周围的地图投射动态光。
- 同一个大面积角色材质上不要同时叠 SelfIllum 和 EmissiveBlend，除非已经在 L4D2 的目标渲染路径上实机验证过。

## 6. 透明材质

透明不是一个统一的开关：

- `$alphatest 1` 是硬切边，适合发丝卡片这类边界明确的表面。用了独立的 SelfIllum 遮罩，就不必拿底图 alpha 当
  发光遮罩。
- `$translucent 1` 是连续透明，牵涉排序和不同的 shader combo。SelfIllum 加 translucency 的组合在当前流程里
  没有可靠的实机证据，默认不给透明材质发光。
- 不要为了让透明区域发光，悄悄把 `$translucent` 改成 `$alphatest`：玻璃、薄纱、翅膀和渐变透明原来的样子会被改掉。
- 双面显示看模型需要。Blender 里关了背面剔除，VMT 可以保留 `$nocull 1`，但要检查透明面的排序和重叠。

连续透明要同时查四层，缺一层都不算通过：

1. 源 opacity 里真的有 `0 < alpha < 255` 的像素；
2. 最终 VTF 用的是保留 alpha 的格式，解码后仍有连续的 alpha 分布；
3. 透明几何的 UV 确实采样到这些像素，而不是落在全不透明的区域；
4. 游戏运行时选中的 shader combo 确实显示出连续透明。

`$alphatestreference 0.5` 会把连续 alpha 二值化，源图里有灰度，也挡不住低于阈值的区域被整块丢掉。反过来，
VTF 有部分 alpha、VMT 写了 `$translucent 1`，也只证明数据和参数都在，证明不了带 `$bumpmap`、Phong、SelfIllum
或额外 pass 的组合在 L4D2 里显示正确。Riptide v1.2 就是这样：参数和 alpha 都对，运行时仍显示不透明
（见 [Riptide Louis 案例](16-riptide-louis-case-study.md)）。只把 `$alphatest` 改成 `$translucent`、其余
bump / Phong 参数原样保留，解决不了；要一次只改一个变量，用 VMT 矩阵去隔离（步骤见
[排障手册](09-debugging-playbook.md) §7）。

必须同时接收胆汁的连续透明表面，从这个最小参数组开始隔离：

```vmt
"patch"
{
    "include" "materials/models/survivors/survivors_it_shared.vmt"
    "insert"
    {
        "$basetexture" "models/survivors/example/example_color"
        "$halflambert" "1"
        "$nocull" "1"
        "$nodecal" "1"
        "$translucent" "1"
        "$phong" "0"
    }
}
```

它特意不含 `$bumpmap`、其他 `$phong*`、`$selfillum*`、`$detail`、`$additive` 和 `$alphatest`。这只是保守的
排障起点，不是所有透明材质都适用的引擎规律；透明排序和胆汁表现仍要实机确认。材质文件名里的 `Alpha`、
`Cutout`、`Translucent` 不决定行为，验证器要解析 VMT 参数。

## 7. 每一层检查能证明什么

**静态解析**：能证明构建确定、引用闭合、元数据合理，证明不了画面正确。

- VMT 能否解析、是不是 patch、是否 include `survivors_it_shared.vmt`；
- 是否错误地重定义了 `$detail`，是否残留 `$EmissiveBlend*`；
- SMD 材质名是否逐一对应到 VMT，VMT 引用的 VTF 是否存在；
- VTF 的 magic、版本、宽高、格式、flags、帧数、mip 数和哈希；
- 颜色 / 法线的 flags 是否正确互斥，alpha 是否保留；
- alpha 直方图是否有预期的透明 / 半透明 / 不透明区间，相关 SMD UV 是否真的落在这些区间；
- `$alphatest`、`$translucent`、`$additive` 是否互斥；连续透明材质是否残留没证明过的 bump / Phong / SelfIllum 组合；
- SelfIllum 遮罩解码后的最小值、最大值、均值、唯一值和空间覆盖率；
- 法线贴图的中性区、向量长度和通道方向；
- 散装文件树与从 VPK 再解出来的内容是否逐文件字节一致；
- VPK 里有没有意外的旧文件、没被引用的 VTF、大小写冲突或重复路径。

**HLMV / 离线预览**：

- 底色、法线方向、Phong、cubemap 和透明切边是否大致正确；
- 有没有紫黑棋盘、全黑材质、法线彩边、亮缝、透明区域变实心；
- 发光区域的位置是否和 UV / 作者遮罩一致。

HLMV 不能代替 L4D2 运行时：它不一定复现 `IT` proxy、Boomer 状态、地图光照、手电、第三人称透明排序和所有游戏
shader combo。

**只能在游戏里确认**：

- 亮图和暗图里的整体亮度：是轻微可见，还是全身发白；
- 胆汁是否连续盖住头、身体、两组衣物、头发和附件，尤其是所有带发光的材质；
- 胆汁逐渐变化或消退时，发光层会不会露出一份干净的底图；
- 手电、燃烧、受伤、血迹和环境 cubemap 下有没有异常叠加；
- `$translucent` 和 `$alphatest` 表面在第一 / 第三人称、不同距离和视角下的排序与边缘；
- 不同材质分块之间有没有亮度跳变或接缝。

游戏实测由用户手工做，agent 不跑自动化游戏测试。发布时写「静态检查通过，等用户实机复测」（`offline-accepted`）；
收到用户截图或明确反馈后，按反馈覆盖的范围升级，写明是哪个候选、谁测的、哪天。

## 8. 被否决的做法

### 8.1 大面积衣物用 EmissiveBlend（`rejected`）

Karin PT 的失败候选在 `ClothA_Blue`、`ClothB_Blue` 上用了：

```vmt
"$EmissiveBlendEnabled" "1"
"$EmissiveBlendBaseTexture" "..._color"
"$EmissiveBlendTexture" "..._emission"
"$EmissiveBlendFlowTexture" "vgui/white"
"$EmissiveBlendStrength" "1"
```

用户的实机截图里，头、耳、头发和身体都显示了胆汁，两块 EmissiveBlend 衣物仍是干净的（`runtime-rejected`）。
原因：EmissiveBlend 是一个额外的加法 pass，不采样共享材质的 `$detail` / `IT`，干净的衣物颜色层叠在胆汁之后，
把污渍盖淡或盖掉。参数职责还一度放反，让整件衣物的发光图按固定的 flow 角落采样。

结论的范围：

- 主要可见、又必须接收胆汁的大面积幸存者材质，不用 EmissiveBlend。
- EmissiveBlend 并不是在所有 Source 材质上都不能用。单独的只发光小几何、不需要胆汁的纯特效材质可以另行研究，
  但不能作为角色主衣物的默认做法。
- 把 strength 从 `1` 降到 `0.06` 只改变亮度，修不了缺 IT detail 的通道问题。

修复：删掉两件衣物的全部 `$emissiveblend*`，把作者 emission 强度和低亮度背景合成一张 SelfIllum 遮罩，
在标准 `VertexLitGeneric` pass 里同时用胆汁 patch 和 SelfIllum。2026-08-08 经用户实机确认
（`runtime-confirmed`）：衣物重新接收胆汁，微光表现符合预期，不再出现干净衣物盖住胆汁的问题。这次确认来自
用户的书面反馈，不覆盖透明排序、各种极端光照、第一人称手臂、动画和物理。别的角色即使用同一个公式，也要重新验证
自己的 UV、底图、遮罩、透明组合和游戏表现。案例经过见 [Karin PT 案例](11-karin-case-study.md)。

### 8.2 其他不要用的做法

| 做法 | 为什么不行 |
| --- | --- |
| 只写 `$selfillum 1`，不给独立遮罩 | 回退到底图 alpha 等隐式来源，和透明用途冲突，全身亮度控制不住（§5） |
| 同一个主材质同时开 SelfIllum 和 EmissiveBlend | 可能双重发光或触发没验证过的 shader combo，也解决不了 EmissiveBlend 的胆汁问题 |
| 给 `$translucent` 材质硬开 SelfIllum | 没有可靠的 L4D2 实机证据，可能出 shader combo、排序或 alpha 语义问题 |
| 为了发光把 translucency 改成 alpha-test | 破坏原本的渐变透明 |
| 看到 VTF 有连续 alpha 就宣布透明通过 | 只证明纹理数据；还要验证 UV 覆盖、VMT 模式和游戏 shader combo |
| 只把 `$alphatest` 改成 `$translucent`，bump / Phong 参数全留着 | Riptide v1.2：参数和 alpha 都对，运行时仍不透明（§6） |
| 在 patch 里加自己的 `$detail` | 覆盖共享材质的胆汁 detail |
| 把 `$nodecal 1` 当成胆汁失效的原因删掉 | 没碰到真正的 `IT` proxy / detail 机制 |
| 作者 emission 的白色区域用满值 SelfIllum 或 strength 1 输出 | 暗图里通常过亮，也和参考角色的低亮度量级不符 |
| 法线翻绿两次、法线标成 sRGB、保留黑色空白区再缩图 | 凹凸反转、光照错误或 UV 边缘彩缝（§4） |
| 不生成 mip，或只检查源 PNG | 证明不了最终 VTF 在游戏缩放时正常 |
| 先覆盖已有的发布 VPK 再验证 | 同步或构建一中断，就丢了可追溯的上一个候选 |

## 9. 静态核对清单

每次材质构建至少检查：

1. 枚举模型实际引用的材质名，和 VMT 一一对应。
2. 所有适用的世界 VMT 都是 patch，include 路径完全正确。
3. 没有本地 `$detail` 覆盖；修复版里主角色材质的 `$EmissiveBlend*` 数量为零。
4. 所有 `$basetexture`、`$bumpmap`、`$selfillummask` 路径都能解析。
5. VTF 头的 magic、版本、宽高、格式、flags、mip 和 alpha 符合用途。
6. 法线 VTF 有 normal flag、无 sRGB flag；颜色 VTF 的颜色空间标记符合构建约定。
7. 解码最终 VTF，不只查 TGA / PNG；统计 SelfIllum 遮罩的数值范围，检查压缩漂移。
8. 对 alpha 材质统计最终 VTF 的直方图，并用实际 SMD UV 证明透明几何采样到了预期区间。
9. alpha 模式互斥；连续透明参数组里的 bump / Phong / SelfIllum / detail 必须来自已锁定、实机验证过的合同，否则拒绝。
10. 检查大小写冲突、重复路径、没被引用的 VTF、残留的 `.pwl.vtf` 和旧候选文件。
11. 打包 VPK 后重新列出内容、解到新的隔离目录，逐文件比较哈希。
12. 报告里分开记「静态通过」「HLMV 预览结果」「用户游戏反馈」；没做的测试项写「未执行」。

## 10. 同步盘文件锁与可恢复构建

工作区在 BaiduSync 同步目录里时，同步客户端、索引器或杀毒扫描可能在 VTEX 刚写完 VTF 后短暂占用文件句柄。
常见表现是覆盖、补写 VTF 头或删除 `.pwl.vtf` 时报 `PermissionError`。这不是材质内容错了，但要有边界地处理：

- 构建到新的 `work/<run-id>/` 或编译沙盒，不在成功的候选上原地覆盖。
- 改之前锁定并哈希源 Blend、PNG、VRM 和工具；构建后再验一次输入哈希没变。
- 只对明确的单文件读、写、删除捕获 `PermissionError`；语法错误、工具失败、路径错误等异常要立刻暴露。
- 重试有次数和间隔上限，实际重试次数写进报告。Karin 的实现是最多 121 次、间隔 0.25 秒，约 30 秒的等待窗口；
  这是个案参数，不是固定标准。
- 每次重试都重新执行目标操作，不假定上次的部分写入已经成功。成功后重新读 VTF 头和哈希。
- 一直被锁就停止发布、保留工作目录。不要用大范围删除、强杀同步进程或覆盖上一版 VPK 来「解锁」。
- 锁得频繁时，可以在不同步的临时目录里完成 VTEX 编译和验证，再把验证过的封闭输出复制进 BaiduSync 工作树；
  复制后再比一次哈希。
- 发布用新文件名，候选清单指向当前候选。新候选通过静态验证后再更新指针，旧候选留作回退证据。

## 11. Karin PT 的个案数值

只适用于 Karin PT 的世界材质构建（项目目录 `L4d2/Karin_PT_L4D2`）。参考来源：CCD 材质包（低亮度数值）、
Picodra 材质参考包，以及游戏原生的共享材质。

材质与 VTF：

- 世界模型共 11 个 VMT，全部 patch `survivors_it_shared.vmt`，全部保留 `$nocull 1` 和 `$nodecal 1`
  （后者不妨碍原生 IT detail）。
- 10 个非透明材质用 SelfIllum；`Karin_Alpha` 是唯一不开 SelfIllum 的透明例外。
- 8 个没有作者发光图的材质用 `karin_global_selfillum_mask.vtf`；`ClothA_Blue` 与 `ClothB_Blue` 用各自作者
  emission 图集重映射后的 VTF 作 `$selfillummask`。
- 9 张由图集派生的世界 VTF 都是 `2048x2048`、12 级 mip；另有一张 `64x64`、7 级 mip 的常量遮罩。
- 颜色 + alpha 用 DXT5；法线和 SelfIllum 的 RGB 遮罩用 DXT1；常量 RGBA 遮罩用 DXT5。

低亮度数值：参考 CCD 材质包里的 `selfillum_mask.vtf` 解码后整张 RGB 恒为 `(8,9,8)`、alpha 255。Karin 据此取：

```text
全局常量遮罩：RGB (8, 9, 8)，alpha 255，64x64
作者发光遮罩：8 + round(source * 8 / 255)
作者发光输出范围：8..16
SelfIllum tint：默认白色，不再额外乘强度
```

没有标记的区域保持和参考相近的低亮度填充，作者白色标记区约为两倍遮罩字节值（约 3%–6%，只是设计量级）。
最终的感知亮度还受 Source 的颜色空间、压缩、地图曝光和材质颜色影响。这组数值随 SelfIllum 修复候选
（`Karin_PT_Rochelle_ZoeyProportions_BileGlowSelfIllum.vpk`）一起经用户实机确认（2026-08-08）；别的角色、
别的遮罩数值要重新实测。

法线与缺失通道：

- Clothing A、Clothing B 和 Hair 用源图集法线。
- 缩放前把纯黑未用区换成 `(128,128,255)`，缩放后重新归一化。
- VTEX 用 `invertgreen 1` 完成 OpenGL 到 Source / DirectX 的绿通道转换。
- Skin / Face 没有独立的源法线；源资产也没有能无损对应的粗糙度或金属度遮罩。流程没有伪造这些贴图。

验收状态：VMT / VTF 的结构、引用、格式、flags、mip、遮罩数值、VPK 内容一致性都能静态验证；EmissiveBlend 方案
被用户实测否决，SelfIllum 修复经用户实机确认（§8.1）。透明排序等不属于这次修复的运行项，按各自的证据判断。
