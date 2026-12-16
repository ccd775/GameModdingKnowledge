# 案例：Karin PT 替换 Rochelle（2026-08）

项目目录 `L4d2/Karin_PT_L4D2/`，当前状态和构建报告都在那里。源模型：
`Shared/Models/Optimized/Karin_PicodraTech/Karin_PT_Unified_Atlas.blend`；同目录的 VRM 只用来参考
spring 和碰撞体的意图。主要参考 mod：`L4d2/ref/ccd_unendingFlame/`；第一人称手臂另参考同角色 Picodra
手臂的骨架接口。输出槽位是 Rochelle（世界模型、第一人称手臂、HUD），动画接口用 Zoey，身体保持 Karin
原比例。原记录没有写游戏 build 号。文中的骨数、偏移、材质数都是本案个案值（`case-derived`），
不能直接用到别的角色。

## 1. 版本轨迹

本项目的候选没有编版本号。前四行是世界模型的早期问题，按问题列出，原记录没有写它们之间的先后。

| 候选 | 改动 | 结果 |
| --- | --- | --- |
| 早期比例 | 把 Karin 的绑定和体态向原版幸存者身体压缩 | 缩头缩肩，上半身和腹部被拉长，体态明显偏离原角色 |
| 早期高跟鞋 | `Foot_HighHeel` 没有烘焙进 Basis | 实机/预览里脚从鞋子里露出来 |
| 120 骨候选 | StudioMDL 裁掉了 6 根程序辅助骨 | 判为回归 |
| 早期物理 | 先预变换了顶点，StudioMDL 又按骨名做了一次 bind 转换 | 物理体错位（双重变换） |
| EmissiveBlend 材质 | `ClothA_Blue` / `ClothB_Blue` 用 EmissiveBlend 额外 pass 发光 | `runtime-rejected`：用户实机截图里头、耳、头发和身体有 bile，大面积蓝色衣物仍是干净的 |
| `Karin_PT_Rochelle_ZoeyProportions_BileGlowSelfIllum.vpk` | 两件衣物去掉全部 `$emissiveblend*`，改为主 pass 内的低强度 SelfIllum（§2.5） | 经用户实机验收（2026-08-08）：衣物能接上 Boomer bile，SelfIllum 微光正常，干净衣物层盖住 bile 的问题不再出现。`runtime-confirmed` |
| 参考手臂改名 | 把同角色 Picodra 手臂里的 `mechanic` 定长替换成 `producer`，VVD/VTX 逐字节照搬 | 否决：可见网格和材质仍来自参考包，不满足项目要求（第一人称可见网格必须来自用户提供的 Blend） |
| SourceArms，66 字符长文件名 | 从已验收的世界 SMD 抽取第一人称手臂（§2.6），删掉旧的 14 件 `ko_komado_pt` 手臂材质 | 游戏里仍显示完整的原版 Rochelle；离线校验全部正确 |
| `KarinPT_Rochelle_SourceArms.vpk` | 包内容不变，只做组合挂载修复（§2.7） | 经用户实机复测（2026-08-14）：Mod 挂载生效，Karin 替换了 Rochelle，不再回退原版。`runtime-confirmed`，范围限于挂载和替换 |

## 2. 转折点

### 2.1 比例：借 Zoey 的动画接口，不借原版身体

最早把 Karin 的体态向原版幸存者身体压缩，结果缩头缩肩、上半身拉长。最终方案：

- 保持 Karin/Picodra 同角色的静止骨架和身体比例；
- Valve 公共骨使用 Zoey 的动画接口；
- reference SMD 用原生 Zoey 的 local 平移 + Karin 的 local 旋转；
- target SMD 用 Karin 的 bind 变换；
- 两者之间用一条隐藏的 autoplay delta 比例序列连接，编译 flags 为 `1052`
  （`HIDDEN | POST | AUTOPLAY | DELTA`）。

比例目标只给 pelvis 加了 `2.750011` Source units（= `0.05238770955 m`），这是从地面接触量出来的个案值。
鞋、脚骨、网格、IK、bbox、ragdoll 都没有单独移动。

原生序列接口保留 928 行 `$declaresequence`（924 个不重名，4 个有意重复），编译后 932 个序列。
`$includemodel` 顺序保持：

1. `survivors/anim_teenangst.mdl`
2. `survivors/gestures_TeenAngst.mdl`
3. `survivors/anim_producer.mdl`
4. `survivors/anim_gestures.mdl`

Zoey 作为默认动画基准的规则见 [槽位、动画基准与 Zoey/TeenAngst](15-animation-basis-slot-and-zoey.md)。

### 2.2 高跟鞋：要算 delta，脚穿鞋和脚落地分开查

`Foot_HighHeel` 在 8 个网格上都有同名 key，但只有 `Body.003` 的 delta 非零，只看名字查不出来。
处理：把有效的高跟 delta 烘焙进 Basis 和所有保留的相对 key，再删掉 `Foot_HighHeel`，免得被应用两次。
共改动 1,886 个顶点，最大位移约 `0.0305431835 m`，其余 59 个 shape key 保留。

脚从鞋里露出来是形态键的问题，脚离地或陷地是比例目标的问题（§2.1），两者要分别诊断。

### 2.3 程序辅助骨：要有权重和规则，不只是骨名

120 骨候选是回归：6 根程序辅助骨被 StudioMDL 裁掉了。修法不是把骨名写回 QC，而是恢复这些辅助骨的
有效权重和程序骨定义。最终 126 骨 = 59 根普通骨 + 61 根 `JiggleRule` + 6 根 `QuatInterp`。

### 2.4 物理：不要替 StudioMDL 做第二遍 bind 转换

早期物理错位，是因为先预变换了顶点，StudioMDL 又按骨名做了一次 bind 转换。最终把转换交给 StudioMDL，
并用同一轮编译的 checksum 和 HLMV 物理叠加图核对。

### 2.5 材质：静态闭包证明不了额外 pass 能接 bile

静态验证认为 bile 的 include 是对的，但用户实机截图里只有头、耳、头发和身体有 bile，大面积蓝色衣物没有。
只有这两件衣物用了 EmissiveBlend，问题由此定位。失败原因：

- `ClothA_Blue` / `ClothB_Blue` 多了一个 EmissiveBlend pass；
- 这个 pass 不采样共享的 `$detail` / IT；
- 参数职责还一度放反，发光图按固定的 flow 角落采样；
- 干净的衣物颜色层画在污渍之后，视觉上把 bile 盖掉了。

最终做法：

- 两件衣物删掉全部 `$emissiveblend*`；
- 仍通过 `survivors_it_shared.vmt` 接 Boomer bile；
- 在标准 VertexLitGeneric pass 里用 `$selfillum` 和独立的 `$selfillummask`；
- 普通不透明材质用约 `(8,9,8)/255` 的低强度 mask；两张作者绘制的 emission 灰度图映射为
  `8 + round(source * 8 / 255)`，约 8..16/255，低亮背景和作者的发光区都保留；
- 透明材质保留正常光照的例外，不用没有证明过的 translucent + SelfIllum 组合；
- 世界模型共 11 个 VMT：8 个全局低光 + 2 个作者 mask + 1 个透明例外，EmissiveBlend 为零。

所有外露材质都用这个 patch 结构：

```vmt
patch
{
    include "materials/models/survivors/survivors_it_shared.vmt"
    insert
    {
        // material parameters
    }
}
```

这一版先过了静态验证，再经用户手工实机验收（2026-08-08，书面确认，没有附新截图）。这次是实机截图推翻了
静态验证：验证器没有覆盖「额外 shader pass 是否采样 bile」这一层，要补上。同一公式用到别的角色时，
UV、底图、mask、透明组合和游戏内表现都要重新验证。材质方法见
[材质、VTF 与 Boomer bile](06_materials_vtf_boomer_glow.md)。

### 2.6 第一人称手臂：可见几何必须来自源模型

Rochelle 的目标路径：

```text
models/survivors/survivor_producer.*
models/weapons/arms/v_arms_producer_new.*
materials/vgui/s_panel_lobby_producer.vtf
materials/vgui/s_panel_producer.vtf
materials/vgui/s_panel_producer_incap.vtf
```

早期做法是把同角色 Picodra 手臂里的 `mechanic` 定长替换成 `producer`，VVD/VTX 与参考包逐字节相同。
骨架兼容不代表可见网格来自用户的 Blend，这个方案被否决，只留作失败记录。交付包要能用清单和逐文件哈希
证明来自本项目，而不是参考包。

最终版从已验收的世界 SMD 按源多边形清单抽取：`Body=9636`、`ClothA_Blue=2064`、`ClothB_Blue=6342`，
共 18,042 个三角。参考手臂只提供 55 骨的 ABI、49 根 bonemerge、`idle` / 比例动画和同角色的权重参考。

- 可见几何统一做一个相似变换（scale `1.072`，offset `[0,1.43,0.14]` Source units），
  54,126 条边的局部非均匀拉伸为 0；
- 参考 SMD 的角点按五位小数坐标去重、平均，取最近点权重，沿源拓扑平滑 24 轮，最后一次性裁到 top-3；
  左右骨链零泄漏，三角角点权重 L1 差最大 `0.973790`；
- 旧的 14 件 `ko_komado_pt` 手臂材质全部删除；
- SourceIO 回读：55 骨、11,620 个编译顶点、18,042 个三角、3 个项目材质、每顶点最多 3 个影响；
  55 个 `$definebone`、49 根 bonemerge、`idle` / `arml_proportions` 序列与锁定的 ABI 一致；
- HLMV 用唯一别名打开（同名路径可能加载到原版），只看了正面和斜侧两个静态视角。

两条做法：

- 几何进入 view space 时先保三角形形状；权重转移后沿源拓扑平滑，并量化角点权重的连续性。
- 烘焙 Basis 只能修网格和骨架的整体错位，代替不了逐边检查辅助骨映射的连续性。

完整流程见 [从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md)。

### 2.7 挂载：包全对而游戏显示原版，先查挂载

同一份包内容用 66 字符长文件名时，游戏里是完整的原版 Rochelle。当时的离线核对：

- 包内文件与已验收的散装目录逐字节一致；
- 世界 MDL/VVD/VTX/PHY 与此前已生效的 SelfIllum 候选完全一致；
- 没找到另一个已启用的 VPK 提供同样的 `survivor_producer` 路径；
- 两次进地图测试，都发生在游戏最终把 SourceArms 条目写成 enabled 之前。

没有重编任何文件。游戏关闭时做组合修复：

1. 改用唯一的短 ASCII 文件名 `KarinPT_Rochelle_SourceArms.vpk`；
2. 移走旧的长名副本；
3. VPK 内容不变；
4. 在 `addonlist.txt` 里只启用一次，并放在前面；
5. 完整重启游戏。

用户复测确认生效（2026-08-14）后，source-derived 手臂留作正式候选，不回退到参考 mod 的二进制手臂。

这次同时改了文件名、旧副本、enabled 状态、优先级和重启时序，又没有故障会话的
`show_addon_load_order` 输出，所以只能说组合修复有效，不能把长文件名定为唯一根因。发布时仍用短 ASCII
文件名，这是保守做法。以后遇到包内文件、世界模型配套文件和材质闭包都正确，游戏却显示原版的情况，
先查 addon 挂载、优先级和重启时序，不要重做模型。见 [排障手册](09-debugging-playbook.md)。

## 3. 个案数值

骨架：

- 源到目标的映射 237 行：113 行直接映射，124 行并到祖先骨；
- 最终 126 骨（59 普通 + 61 `JiggleRule` + 6 `QuatInterp`），其中 58 根是原生公共 bonemerge 骨；
- 编译骨架对比预期静止骨架：父子关系不一致 0；head RMSE 约 `0.0000056452 m`，
  tail RMSE 约 `0.00255822 m`，最大端点误差约 `0.0287159 m`。

表情与权重：

- 脸部 VTA：base + 30 个 flex 帧；
- SMD 每顶点最多 3 个影响，没有未加权顶点，没有缺失的目标骨；
- Blender 导出脸部时如果在 VTA 完整写出后卡住，改用结构化的 VTA 重缩放，并验证 frame 0。

物理与抖动骨：

- 61 个 `$jigglebone` 块，15 套不同参数；
- 原生 Rochelle 物理 SMD 声明 79 个节点，其中 18 根骨真正有 hull；加上必要的祖先后用 21 个节点、
  490 个三角；
- 最终 PHY 18 个 solid，每个一个凸包。

VTF：

- 最大 2048，生成 mipmap；
- 颜色 + alpha 用 DXT5；本案的法线和 emission 用 DXT1；
- 法线里黑色的无定义像素先中性化，再缩放和归一化；用 `invertgreen`；
- L4D2 的 VTEX 不按预期接受文本 `srgb` 键，构建器直接补 VTF 头的 sRGB 位，并记录改动的字节偏移；
- 删除 VTEX 生成的 `.pwl.vtf`；
- 百度同步盘曾在 VTEX 退出后继续锁住 VTF，删除和写回都做有限重试，最多约 30 秒。

## 4. 未解决 / 未检查

- SelfIllum 的验收只覆盖 bile 和微光；透明排序、各种极端光照、第一人称手臂、动画和物理不在范围内。
- 透明材质 + SelfIllum 的组合没有验证，目前用正常光照的例外绕开。
- 第一人称手臂的验收只覆盖挂载和替换：各种武器、换弹、推击、药品、投掷物、倒地动作、FOV 和
  肩口极限姿态都没有逐项测。
- 手臂的 HLMV 只有正面和斜侧两个静态视角，掌心、两侧腕口、肩口、背面和武器动作都没看。
- 长文件名是否就是挂载失败的根因，没有单独验证（缺故障会话的 load-order 日志）。
- 游戏 build 号没有记录。
