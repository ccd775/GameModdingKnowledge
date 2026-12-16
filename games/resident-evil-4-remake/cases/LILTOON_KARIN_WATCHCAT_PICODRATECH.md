# 案例：Karin WatchCat 与 PicodraTech 的 lilToon 着色（Leon、Ada）

> 状态：注入、着色层、流光、源 UV 滚动和 alpha 渐隐 `runtime-confirmed`；WatchCat 的最后一个包（LILTOON5）`offline-accepted`，待实机检查
> Build：`22377325`（所有具体数值都是 `case-derived` 或 `build-sensitive`）
> 日期：2026-12-09 至 2026-12-10
> 合同：[技术合同](../TECHNICAL_CONTRACTS.md) §4.6、§4.8、§4.9；
> MHWs 移植：`games/monster-hunter-wilds/TECHNICAL_CONTRACTS.md` §5.4 和 `games/monster-hunter-wilds/cases/KARIN_LILTOON_VARIANTS.md`

目标是在游戏里还原各模型在 Unity 里的样子：lilToon 卡通着色、matcap 和流动的自发光。输入是用户提供的每个模型的 Unity 包。
底层的替换（WatchCat 替换 Leon；PicodraTech 替换 Leon 和 Ada）已经存在。这次工作在它们上面加了一层着色，再逐项修正用户看到的问题。

## 过程

| 步骤 | 改动 | 结果 | 证据 |
| --- | --- | --- | --- |
| T1 | 在私有母材质副本里给 `PS_GBuffer` 打诊断补丁 | 一个材质上显示视图空间法线颜色和移动的 UV 条纹；时间输入可用；只改 heap 家族就够 | `runtime-confirmed`，Figure 鉴赏界面 |
| T2 | lilToon 层：两个 matcap、边缘光、自发光（UV 滚动、闪烁）、每材质参数 | 同一母材质下的三个材质显示三种不同设置 | `runtime-confirmed` |
| T3/T4 | 第二个自发光层；带着色层的 WatchCat 包 | 青色流光线和 matcap 可见 | `runtime-confirmed` |
| T5 | 层 r4：16 位的图集→源 UV 映射，让在源 UV 里画的遮罩能正确滚动 | 映射平滑，光带经网格 UV 和经映射都能流动 | `runtime-confirmed` |
| T6/T7 | PicodraTech 替换 Leon 和 Ada，每个角色一个私有母材质路径 | 两者都能在鉴赏界面加载 | `runtime-confirmed` |
| T8a | 层 r5（全分辨率滚动遮罩），只在 `PS_GBuffer` 上做抖动 alpha | 袜子上的流光清晰；袜口变成了**硬边** | 被拒 |
| T8b | 同样的 discard 加到 `PS_ShadowCast`（深度预通道） | 袜口像 Unity 里那样渐隐，Leon 和 Ada 都是 | `runtime-confirmed`，远程测试机 |
| T9 | WatchCat：金属度取自 Unity 贴图，遮罩和基础页用 `-sepalpha`，自发光增益 1.0 | 服装恢复白色；远处也能看到 matcap 和流光；流光在帧序列里有动画 | `runtime-confirmed`，远程测试机 |
| LILTOON5 | 基础页用 `-srgb` 重新编码；模板的 `DetailMap` 置空；重写包的哈希清单 | 第 03 页解码到源均值（181.8，平均绝对差 0.2）；203/203 个细节槽已置空；0 个哈希不符 | `offline-accepted` |

## 被否定或被取代的结论

- **「铬质夹克是忠实的」**（T4）。错。源浮点 `_Metallic` 是 1，但 Unity 会把它乘以一张金属度贴图，这张图除了扣子全是黑的。
  图集只烘焙了那个浮点值。
- **「剩下的发白是鉴赏界面的曝光问题」**（T9）。部分错。重写的基础页被 sRGB 编码了两次（页均值 181.8 → 213.7；深色印花读成了浅灰）。
  原版手枪在鉴赏界面里也被提亮了，所以可能还有一部分曝光因素；用 LILTOON5 复查。
- **「遮罩近看是对的，所以没问题」**。这些遮罩把边缘光遮罩放在 alpha 里，没有边缘光的材质这个值为 0。texconv 默认的 mip 过滤
  从 mip 1 开始把它们的 RGB 清零，于是在正常观看距离上 matcap 和自发光都消失了。已交付的 PicodraTech 包和 MHWs v1 也受影响。
- **只给 G-buffer 通道打 alpha 补丁**（T8a）：深度预通道的做法见[技术合同](../TECHNICAL_CONTRACTS.md) §4.8。

## 值得保留的观察

- lilToon 的「流光」在自发光 UV 模式 4 下，是由 (|N.V| + scroll * t) 在径向渐变上驱动的颜色循环（这里是青 ↔ 白，周期 2 秒），
  不是在表面上移动的光带。要用帧序列判断，不能看单帧。
- 设成自发光渐变的 gradient 可能是常白（等于没设）；移植前先查。
- 每个角色一个私有母材质路径（`..._r7.mmtr`、`..._r7_ada.mmtr`、`..._r7_wc.mmtr`），Leon 和 Ada 的 Mod 就能同时安装。
- `modinfo.ini` 里的版本标签（`lilToon4`、`lilToon5`）让变体在 Fluffy 里分开显示；在 Fluffy 列表里普通单击无效，要按住约 150 ms。
- 验收参考是 Unity 里的前、侧、背三视图；继承来的罗纹细节是在用户的背面截图里发现的。

## 没做的

- 描边、阴影色、背光；头发（`Character_Hair`）和脸部母材质。
- 源法线强度（`_UseBumpMap`、`_BumpScale`）没有应用到图集法线上。
- PicodraTech 包仍带着 alpha 加权 mip 的遮罩和继承来的罗纹细节；WatchCat LILTOON5 还没在游戏里跑过。

## 复现检查

1. 把每张写出的 TEX 用相同的色彩空间解码成 PNG，逐材质与源页比较（均值和平均绝对差）。
2. 对每张 alpha 里有数据的 TEX，解码 mip 1–3，检查 A = 0 处的 RGB。
3. 重新读取每个 MDF，按前缀材质列出 `DetailMap`。
4. 按包里的 `manifest.sha256`，重新计算每个 ZIP 条目的 SHA-256 并比对。
