# 资源与导出合同

三件套结构、AQ 整 Unit 换入和坐标序列化来自 AQ 源码和多轮往返，记为 `invariant`，但绑定 AQ Modified 2.4.3。
具体的 Unit 数、FileID、draw 范围都是 `case-derived`。

## 1. patch 三件套

Mod 资源是同一个 stem 的三个文件：

```text
<archive_id>.patch_<index>
<archive_id>.patch_<index>.gpu_resources
<archive_id>.patch_<index>.stream
```

三个文件是一个发布单元。`.stream` 可以是合法的 0 字节文件，不能因为空就省略。缺文件、stem 不一致或成员改名都会
破坏这个结构。

patch 编号是安装位置，不是版本身份：

- Mod Manager 在安装和启停时可能重排编号。已安装的是哪一版，按同 stem 三件套的大小和 SHA-256 识别，不看包里
  原来的编号。
- 新部署选同一 archive 下高于当前最大值、且没被占用的编号。
- 不覆盖旧编号，也不要凭历史记录认定 live 文件还在。
- 发布包里的编号和报告、成员哈希、回滚路径绑在一起。

## 2. 资源类型与引用闭包

| 类型 | 内容 |
| --- | --- |
| `Unit` | 网格、LOD、transform / bind、局部骨调色板、材质 section |
| `Material` | 子材质参数、parent 引用、TextureMap 引用 |
| `TextureMap` | DDS 数据和采样元数据 |

最终闭包要满足：

```text
模型的材质引用
  -> 本地私有的子 Material，或已知的原版 parent
  -> 每个本地 TextureMap 都在最终 archive 里
  -> 不残留供体的本地子材质 / 贴图 ID
```

外部引用只允许已知的原版 parent。本地子 Material 和 TextureMap 必须私有化，否则同一 archive 命名空间里的另一个
Mod 会按加载顺序和它互相串贴图。ID 的生成和冲突扫描见 [材质与命名空间](04_Materials_Textures_Namespace.md)。

## 3. 目标 Unit 是全局资源

军械库里两个套装可能用同一个 Unit FileID。先建 `套装 -> 体型 -> 装备角色 -> Unit FileID` 图，按完整 FileID 去重
之后再编译。

- 覆盖一个 Unit，对这个 FileID 的所有使用方同时生效，不能按当前套装条件化。报告里列出主要目标和连带的使用方，
  实机矩阵也要覆盖后者。
- 「两个套装共用素材」只有在使用方图和目标 FileID 都相同时才成立。外观相似、文件名相似、RawMesh 字节相同都不够。

DR03 用共享 Unit 一次覆盖了 CM-10 和 EX-00，同时发现别的套装也在用同一件 hips 内衬，见
[DR03 案例](case-studies/Karin_DR03_CM10_EX00.md)。

## 4. AQ 整 Unit 换入

AQ Modified 2.4.3 导出时不是「目标 Unit + 新 RawMesh」，而是：

```text
Z_ObjectID -> 加载完整的供体 Unit entry
-> 用 Blender 对象替换供体的 RawMesh / section
-> 保存完整的供体 entry
-> 把输出 FileID 改写成 Z_SwapID_N 指定的目标
```

所以最终的目标 ID 带着供体的 TransformInfo、BoneInfo / 局部骨调色板、MeshInfo transform、inverse bind、材质
section / draw 结构，以及 entry 的其他元数据。由此：

1. 供体决定骨架和运行时变形，不能只按外观挑。
2. `Z_ObjectID` 必须指向已证明能运行、结构兼容的供体 Unit。
3. `Z_SwapID_N` 只决定最终 FileID，目标原有的 bind 不会保留。
4. 编译后要核对上面这些字段确实来自供体，不能只查目标 ID 和顶点数。

## 5. 多目标同外观：两种来源链，不能混用

多个装备目标用同一外观时，先决定最终 Unit 的 bind 从哪来。

**A. 保留目标原生 Unit。** 适用于 Slim / Stocky、槽位或动画合同确实不同，且每个目标原生 Unit 都已证明和制作几何
兼容的情况。每一套各自推导骨调色板、分件接缝和权重，分别编译。几何相同不能代替 bind 兼容的证明。

**B. 每个角色一个完整载体，再克隆。** 适用于多个目标应该得到完全相同的几何、坐标和绑定，但各目标原生的
`TransformInfo` / `BoneInfo` 不同的情况：

```text
每个逻辑角色选一个已证明的完整载体
-> 每个正 LOD 只编译一次
-> 保存、回读，锁定 TransformInfo 和核心 bone-bind
-> 把完整的序列化 Unit 克隆到各个目标 FileID
```

- 克隆带上完整的 TOC / GPU / Stream 数据，只改 entry FileID，不能只复制 RawMesh。同一角色所有目标的完整数据唯一
  哈希数必须是 1。
- 编译前后锁定 `TransformInfo`，以及由 `NumBones + RealIndices + inverse bind 矩阵` 组成的核心 bone-bind 签名。
- AQ 会因为材质 section 重建 BoneInfo 的 remap。给 remap 建允许列表，不要把 BoneInfo 整体哈希变化自动解释成
  bind 变了。
- 身体、头盔等角色可以用不同的载体，载体策略按角色声明。
- 载体的 header、TransformInfo、BoneInfo、MeshInfo、inverse bind 和 culling 作为一个整体保存、回读，不能从几个
  Unit 拼出一个看似能序列化的混合容器。
- 每个载体 RawMesh / LOD 用它自己实际的 `MeshInfoIndex` 和 `DEV_BoneInfoIndex`。不要因为当前合同常见
  `LOD0=M3/B0` 就硬编码到新载体上。

两个案例：Umbrella v1 把同一几何分别写进 RS6 / RS67 / RS100 的目标原生 Unit，游戏里全身、肩胯分离，头盔巨大
悬空；v2 改成每角色编译一次再克隆，`offline-accepted`，见 [Umbrella 案例](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)。
SSF v3 把同一肩臂几何写进缺少 shoulder 语义的目标原生 torso，再用 clavicle 回退和覆写掩盖不兼容；v4 改成六个
DS42 身体载体各编译一次、完整克隆到 FS-37 / SC-15，经用户实机验收（`runtime-confirmed`），见
[SSF 案例](case-studies/Karin_SSF_FS37_SC15.md)。

## 6. 制作对象合同

O44 / New_SR24 路线验证过的导出合同：

- `LegacyWeightNames=True`。
- 顶点组用局部骨调色板名 `0_N`，不用全局骨名；每个导出对象 / 材质 section 的 `0_N` 按该供体 Unit 的 BoneInfo
  显式映射。
- 网格不靠 Armature Modifier 参与导出。
- object transform 为 identity，顶点已经在供体的 mesh-local 坐标里。
- 每点最多 4 个 influence（O44 / New_SR24 的供体合同）。

这是可复用的模式，但换新供体仍要回读验证，不能假设所有插件版本和所有资源都一样。

## 7. 坐标空间

AQ 的 `GetMeshData` 直接序列化 `mesh.vertices[].co`，不会应用 Blender 的 object matrix；而 Unit 的 MeshInfo
transform 和 inverse bind 仍按供体 / 目标的合同生效。常见错误：

```text
armature 空间 / world 空间的顶点
  -> 被当成 mesh-local 直接写入
  -> 运行时 MeshInfo transform 再施加一次
  -> 整体偏移、拉伸、肢体错位
```

正确做法是把每一步变换写清楚：

```text
源对象 local
-> 源 armature / world
-> 可选的全局刚性 / 相似变换
-> 供体 armature
-> 供体 mesh-to-armature 的逆
-> 写进 vertices.co 的供体 mesh-local
```

验证刚性变换用齐次矩阵，分别检查位置、方向、尺度、行列式和反射，不要只比 bounds。

## 8. 局部骨调色板

同一个语义骨在不同 Unit / 材质里可能对应不同的 `0_N`。每个 Unit 都按自己的 BoneInfo 解析，不要建一张全局编号表
套给所有对象。每个导出对象检查：

- 所有顶点组都能解析到本 Unit 的骨调色板；未知或没用到的组没有非零权重。
- 每点 influence 数不超过格式上限。
- 权重归一，float32 序列化之后仍在容差内。
- 左右骨不跨侧污染。

### 8.1 跨 Unit 接缝：骨调色板交集与自然权重

Torso / Arm、Torso / Hips 这类对象复制了同一坐标边界时，共享权重的语义骨必须在最终来源链两侧的所有 Unit、所有
LOD 里都存在：

```text
shared_palette(profile, seam)
  = intersection(所有参与的最终来源链 Unit / LOD 的语义骨调色板)
```

- 保留目标原生 Unit 时，从各目标 / 体型的 BoneInfo 求交；走完整载体克隆时，从参与接缝的载体角色 / LOD 的
  BoneInfo 求交。两种来源链不能混用。
- 不从参考 Mod 照抄骨名。参考只提供方法，骨名由当前最终来源链的 BoneInfo 决定。DR03 里 Slim 用 clavicle、Stocky
  用 chest，就是交集算出来的 `case-derived` 结果。
- 不要把 Slim / Stocky 先压成一个全局最小交集。各体型的合法交集不同时，只复制受影响的制作角色，每个体型编译自己
  的权重；几何、UV、法线和材质仍可以冻结为相同。
- 报告语义点 / 边数、每个体型的逻辑面覆盖，以及实际序列化的行数。为了序列化而复制物理对象，不等于重复消费源面。
- 编译后把局部骨编号经实际 BoneInfo 的 `RealIndices` 还原成语义骨名，再比较两侧完整权重行。不要比较跨 Unit 的
  裸 `0_N` 数字。
- 任何共享骨覆写之前，先让接缝两侧各自按预定的最终来源链投影，报告自然完整权重行的逐点误差。自然误差已经是 0 时
  保留原权重，不要为了「整齐」再锁成单骨或加固定过渡圈。
- `max_weight_error_before_override` 很大，说明骨调色板 / 来源链 / 投影合同失败了，不是可以覆写的理由；覆写后误差
  为 0 也抹不掉覆写前的报警。
- 目标原生容器缺少参考证明必需的 shoulder / thigh 等语义时，先查是不是选错了最终来源链，不要直接降级到
  clavicle、chest、knee 或 root。
- 每条接缝单独决定要不要事后改权，记录理由、骨名、点数和前后误差。一条肩缝天然正确，不代表腰髋也正确；某条腰缝
  需要共享骨，也不等于可以改写肩缝。

## 9. rest 与 inverse bind

中立蒙皮应近似满足：

```text
rest_global[bone] * inverse_bind[bone] = identity
```

这只证明内部中立自洽，不证明游戏给的外部驱动矩阵和自定义 rest 相容。改 rest 时要同时验证：

- 每个 Unit / 骨调色板的 inverse bind 都重算对了。
- 相关父子骨的 origin 和 basis 连续。
- 供体源文件、编译后的 Unit 和外部运行时骨架三者一致。
- 真实或可证明的外部姿态下不产生剪切。

逐骨复制另一个角色的 origin，常在多权重边界上产生 `sum(weight * origin_delta)` 型的 LBS 剪切；neutral identity 不是
充分条件。骨轴和肢体重定向的做法见 [骨架与权重](03_Rigging_Weights_Deformation.md)。

## 10. LOD 与 Slim / Stocky

- 参考 Mod 可能让 Slim / Stocky 的数据逐字节相同，但目标 FileID 仍要分别覆盖。
- 复制 LOD 可以先保证形体一致，但有性能成本，要在发布说明里写明。真正的 LOD 优化是独立任务，要重做拓扑、权重、
  draw、AQ 往返和运行时切换的闸门。
- 每级 LOD 都验证 section 起点 / 数量、材质 ID、vertex stride、UV 和骨调色板，不能只看 LOD0。
- 可见角色的每个正 LOD 都要用可见、语义正确的材质。不能把 LOD1–LOD3 换成隐藏用的玻璃材质；临时复制 LOD0 时
  披露性能成本，并逐 LOD 回读。

## 11. 装备槽与接口归属

角色由多个可组合的槽位拼成。桥接几何要放在始终存在的那个身体槽：

- 颈口桥接放在 Helmet 上，换原版或别的头盔就没了。
- 腹部桥接如果横跨 Torso / Hip 两套动画语义，可能形成环状断层。
- 隐藏用 Unit 没覆盖全，旧衣服、外套、裤袜或鞋会重新出现。
- 完整头部编进 armor / body，同时把 Helmet Unit 隐藏，结果是穿盔甲时有头，单独的头盔槽是空的。

每个源面按实际使用它的槽位确定唯一归属：恰好出现一次，可见角色之间不重复，可见集合和隐藏集合互斥。完整角色替换
时，头、脸、发、耳和头饰通常归实际的 Helmet 目标，Torso 只放身体那一侧的几何。具体对象清单和目标 FileID 是
`case-derived`，要从当前 customization / manifest 和参考 Mod 重新测。

验证接口不只看「面在不在」，还要看：编译后 Unit 的顶高 / 底高；头、颈、躯干锚点的相对位置；动画中的合理重叠量和
接缝距离；原版装备和至少一个其他自定义可组合装备。

## 12. 材质 section 与 draw

每个 LOD 的 section 由材质 ID、起始 index 和 index 数组成。材质 ID 对了，起点或数量错一处，就可能刘海消失或采错
材质、一部分身体落进 gore / 透明 section，或者越界、漏面、渲染不可预测。

draw 数值要从当前序列化的 Unit 测出来，锁进项目合同。New_SR24 历史上 `54879` 和 `54882` 的差异说明：不要沿用旧
脚本里的魔数。

## 13. 隐藏用 Unit

隐藏原生装备要改可渲染几何，不能只把原材质换成透明、alpha 为 0 或玻璃。shader 仍可能产生底层不透明度、高光、
折射或排序效果；RE2310 v3 在游戏里显示成一层蓝色透明塑料。

可以用验证过的极小退化 / 塌缩 Unit，或当前工具链证明可行的零 draw section。要求：

- 与目标槽位和所有 LOD 一一对应。
- 正渲染 LOD 和 culling LOD 分开处理，不要把 culling body 当可见几何一起压缩。
- 保留目标 Unit 的 customization header、TransformInfo / BoneInfo、MeshInfo / LOD 结构、骨调色板、indices、
  section 和原材质合同，除非有逐字段的证据。
- 只把正渲染 LOD 的 position 流收缩到确定性的微型占位，回读有限值、权重、bounds 和 section。
- 格式、骨调色板、section、bounds 都合法；正 draw section 不依赖隐藏用的玻璃材质。
- 运行时确实看不见，也不崩溃。
- 作为冻结数据保存，之后修可见模型时不重新生成。

RE2310 v5 用 `1e-6 m` 级的占位，离线硬门是每轴 `<=2e-5 m`，覆盖 12 个隐藏 Unit 的 48 个渲染 LOD。这些数量和阈值
只对这个案例有效，新目标要从参考的占位、浮点精度、culling 和运行时结果重新校准。

最终包不能额外带参考 Mod 的旧子目录或多组 patch，它们可能以更高优先级把隐藏目标重新覆盖回来。

## 14. AQ 往返的比较层级

AQ 的 `Unit.Save()` 可能规范化 offset 或 material-slot 元数据，所以：

- Unit 用只加载（load-only）加独立的语义 / 来源检查。不把每个 Unit load-save 后字节完全一致当成无条件的格式事实。
- Material / TextureMap 在当前工具链里可以做 load-save 检查。
- 最终三件套仍要整档往返并比较数据身份，但要写明比较的是哪一层：语义相等、序列化字段相等、资源数据逐字节相同、
  整个三件套逐字节相同。四者不能互相替代。
