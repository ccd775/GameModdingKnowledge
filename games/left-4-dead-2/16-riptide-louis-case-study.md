# 案例：Karin Riptide 替换 Louis（2026-08）

项目目录 `L4d2/riptide_replace_louis`。源模型 `Karin_Riptide_GeneralWorkflow.blend`，旁边的 VRM 只作动态骨
和碰撞体意图的参考。原记录没有写游戏 build 号。各输入的分工：

| 输入 | 提供什么 |
| --- | --- |
| 用户提供的同角色成功参考 mod 及其派生 rig | 静止骨架、54 条抖动骨规则、2 根 VRD 辅助骨 |
| Zoey / TeenAngst | 主动画和比例校正基准 |
| 原生 Louis | 槽位接口、挂点、命中盒、PHY 和输出路径 |

输出路径：

- 世界模型 `models/survivors/survivor_manager.*`；
- 第一人称手臂 `models/weapons/arms/v_arms_louis.*`（不是 `manager_new`）；
- HUD `materials/vgui/select_louis.vmt`、`s_panel_manager.vmt`、`s_panel_manager_incap.vmt`。

文中所有数值（59,248 顶点、127 骨、54 条抖动骨规则、`-4.384326` 地面偏移、1,011 条声明、1,015 个序列、
五项 include、flags 12 等）都是本案个案值（`case-derived`），新角色要重新审计。能复用的是分层方法、
Source 的顶点上限、VTX 映射闸门和 Zoey 默认策略。

当前状态：v1.3 最终离线验证 21/21（`offline-accepted`），打包状态字段为 `pending_user_visual_retest_v1.3`，
等待用户实机复测。用户实机确认过的只有：旧的超顶点候选加载 `tumtara` 时崩溃；v1.2 能加载，但半透明
没有出现，角色额外屈膝、偏矮。

## 1. 版本轨迹

| 版本 | 改动 | 结果 |
| --- | --- | --- |
| 旧候选 | 世界模型 195,455 个三角、VVD LOD0 153,854 顶点、25 个 bodypart | `runtime-rejected`：启用后加载 `tumtara` 稳定崩溃，关掉 Mod 正常（§2.1） |
| v1.2 | 比例校正用 Louis 的 `Manager.smd`，继承 Biker 动画；半透明改为 `$translucent 1` | `runtime-rejected`：能加载；半透明没有出现；角色额外屈膝，比其他动漫 Mod 矮 |
| v1.3 | 比例校正改用 Zoey / TeenAngst；半透明改用简化参数；在全新目录里重新组装 | `offline-accepted`（21/21），等待用户实机复测 |

## 2. 转折点

### 2.1 首个崩溃：编译成功不代表 VTX 能跑

| 项目 | 旧失败候选 | 成功参考 |
| --- | ---: | ---: |
| 源三角 | 195,455 | 82,873 |
| VVD LOD0 顶点 | 153,854 | 65,474 |
| bodypart | 25 | 14 |

三份 minidump 都是：

```text
0xC0000005 read
studiorender.dll + 0x6894F
```

出错的指令在读 16 字节的 tangent/顶点数据。三次运行时的地址计算都落到全局顶点 `157,035`，而 VVD 最大的
合法索引只有 `153,853`。

逐个 VTX strip-group 解析后确认是配套文件内部自相矛盾，不是 addon 冲突：

- 至少 11,565 条 VTX 顶点记录越过所属 MDL mesh/model 的范围；
- VTX 引用的最大全局顶点为 160,349；
- bodypart 0..12 累计 63,861 个顶点仍合法，下一个 bodypart 首次越过 65,536，之后的映射逐渐损坏；
- 成功参考总共 65,474 个顶点，最大引用 65,473，映射完整；
- 游戏实际安装的 VPK 与发布包哈希一致；扫描 143 个已启用的 VPK，只有目标包提供 Louis 的世界模型和手臂路径。

根因：世界模型的总顶点越过 16 位安全范围后，StudioMDL/optimizer 静默生成了坏的 VTX。MDL/VVD/VTX/PHY 的
checksum 一致、StudioMDL 返回 0、每顶点最多三个权重，这些检查都没发现问题。

此后的闸门：

- 世界模型 LOD0 工程上限 `<= 60,000`，`>= 65,535` 直接拒绝。
- 不只看 VTX 头，逐 bodypart/model/mesh 验证：

  ```text
  original_mesh_vertex_index < mdl_mesh.vertex_count
  mesh.vertex_index_start + original_mesh_vertex_index < mdl_model.vertex_count
  ```

- 每个 model 的合法 VTX 映射集合要完整覆盖 `0..model.vertex_count-1`。
- `maximum_referenced_global_vertex + 1 == summed_model_vertices == VVD LOD0 count`。
- MDL/VVD/VTX/PHY 必须来自同一轮构建，checksum 一致。

正式的 RuntimeSafe 世界模型降到 10 个 bodypart、59,248 个编译顶点；59,413 条 VTX 引用完整覆盖
0..59,247，零缺失、零越界。

minidump 排障这次有效的顺序：

1. 立即复制全部 `.mdmp` 并算哈希保存，免得后续崩溃覆盖证据。
2. 比较异常码、模块和去掉 ASLR 后的偏移；三次偏移相同，说明是确定性的数据问题。
3. 反汇编出错指令，判断它在读顶点/tangent、物理、材质还是 UI 数据。
4. 从寄存器和前面的指令还原最终的索引和基址计算。
5. 把运行时索引映射回 MDL bodypart/model/mesh、VTX original ID 和 VVD 上界。
6. 同时做 VPK 哈希、配套文件 checksum 和已启用 addon 的路径冲突扫描，排除混包。
7. 先修和出错地址最吻合的数据层，再考虑 HUD、手臂、PHY、flex 或抖动骨。

不要看到「启用 Mod 才崩」就在所有功能上平均地猜。堆栈和越界索引已经指向世界模型的渲染数据时，先减几何、
做映射审计。

### 2.2 Louis 槽位不等于 Louis/Biker 动画基准

v1.2 用 Louis 的 `Manager.smd` 做比例校正，并继承 Biker 动画。用户截图里角色额外屈膝，比其他动漫 Mod 矮。
错误的基准把 parent-local 腿链压短了：

| 段 | v1.2 错误链 | Zoey 校正后 |
| --- | ---: | ---: |
| Calf L/R | 11.3811 / 11.3968 | 14.0974 / 14.0974 |
| Foot L/R | 13.1329 / 13.1328 | 14.4564 / 14.4563 |
| Toe L/R | 3.8522 / 3.8522 | 5.0465 / 5.0464 |

错误链的模拟包围范围是 `-0.729216..58.522029`；正确的 TeenAngst reference 是 `0.147763..66.564440`，
顶部恢复了约 8.04 Source units。

v1.3 的做法：

- 输出路径仍是 Louis 的 `survivor_manager`；
- 比例校正的公共骨平移取自当前原生的 `TeenAngst.smd`；
- 校正和目标的旋转都用 Riptide 的静止姿态，编译出的比例旋转 delta 为 identity；
- 成功 Louis 路径合同的 1,011 条声明保持原顺序：997 个不重名，14 个有意重复；
- include 顺序：TeenAngst 动画、TeenAngst gestures、Producer 回退、通用 gestures、Biker gestures；
  后三个是那份成功 Louis 路径合同的兼容回退，不改变以 Zoey 为主动画和基准；
- 编译出 1,015 个序列，尾部 `reference` flags=0、`proportions` flags=12。

自然屈膝和错误屈膝要分开：正确的 TeenAngst reference 里膝角接近 180°，说明静止姿态和比例的腿链是完整的；
但 Zoey 的真实站立/瞄准动画本身就有约 153..159° 的自然屈膝，还带脚部触地 IK。这是动画作者做的姿势，
不该靠继续调 Pelvis 或缩放腿链去消掉。Zoey 默认基准的规则见
[槽位、动画基准与 Zoey/TeenAngst](15-animation-basis-slot-and-zoey.md)。

### 2.3 接地和身高是两个问题

Riptide 最终鞋底的 bind 最低点为 4.442911，原生 Louis 的测量基准为 0.058585：

```text
g = 0.058585 - 4.442911 = -4.384326 Source units
```

这个值只写进比例目标的 Pelvis local Z。换成正确的 Zoey 校正后仍保留它；bind 网格和骨架、Foot/Toe、物理、
挂点、bbox、`$origin` 都没改。

v1.2 偏矮是错误的校正压短了腿链，不是地面偏移造成的。用 Pelvis 偏移去修屈膝和身高，或用 Foot/Toe/鞋网格
去修接地，会把两个问题混成一个没法审计的补丁。

### 2.4 半透明：VTF 有 alpha、写了 `$translucent` 还不够

目标是帽檐、袖子中段和雨衣下摆保留连续的半透明。

- 第一次实现用 `$alphatest 1`、reference 0.5，把连续的 alpha 裁成了二值。
- v1.2 改成 `$translucent 1`，VTF 也确实保留了 981,034 个半透明像素，但用户实机里透明效果仍没有出现。

已排除：

- 安装的 VPK 与发布包完全一致；
- DXT5 VTF 的 alpha 没丢；
- 原生 `survivors_it_shared.vmt` 里没有冲突的 alpha / Phong / bump 参数；
- MDL 已有 translucent 两遍绘制相关的 flag。

剩下的差异是 v1.2 在 translucent 表面上仍组合了 `$bumpmap` 和完整的 Phong 参数。v1.3 改用 Karin PT 项目里
已有的一套简化参数：

```vmt
"patch"
{
    "include" "materials/models/survivors/survivors_it_shared.vmt"
    "insert"
    {
        "$basetexture" "..."
        "$halflambert" "1"
        "$nocull" "1"
        "$nodecal" "1"
        "$translucent" "1"
        "$phong" "0"
    }
}
```

这一版保留了 bile 的共享 patch，去掉了 `$bumpmap` 和
`$phongalbedotint` / `$phongboost` / `$phongexponent` / `$phongfresnelranges`。静态的 shader 和 alpha 闸门
已通过，但半透明在游戏里能不能显示仍是 `hypothesis`，要等用户复测。

材质名里的 `Cutout` 是嵌在 SMD/MDL 里的历史名字，不决定实际的 alpha 模式。

### 2.5 参考 mod 不能直接照搬

参考包能运行，但只有 14 个文件，有这些限制：

- 65,474 个编译顶点，离 65,536 只差 62，不能当安全的工程目标；
- 没有世界模型的 `.phy`；
- 没有角色世界模型和手臂的 VMT/VTF，材质闭包不完整；
- 混用了 Zoey / Rochelle / Francis 的 include 和回退，不能当成原生 Louis 合同；
- 反编译出的 QC 有重复动画、独立 QCI 与内联声明重叠、自动命中盒没完整恢复等 Crowbar 产物。

它能证明一种 Louis 路径和动画的成功实现。正确做法是从中提取「已经跑通的有序接口」，再用当前原生槽位和
用户模型重建，而不是直接编译反编译出来的 QC。

### 2.6 第一人称、HUD 与发布

- 自定义手臂：65 骨、20,435 个编译顶点、每顶点最多三个权重，VTX 映射完整。
- 世界模型、手臂、材质、HUD 分别编译和验证，再组装进一个全新的散装目录。
- 修材质时世界模型和手臂的二进制不该变；修比例时 HUD 和 VTF 不该无故变。
- 百度同步盘曾生成 `*_冲突文件_*.vtf`。严格的闭包闸门正确地拒绝了旧输出目录；正式流程改为新建 v1.3 目录，
  而不是删掉来历不明的冲突文件后原地打包。
- 新候选晋级前，旧发布完整归档；正式 VPK 的包内文件再逐字节比较一次。

## 3. v1.3 个案数值

- 世界模型：127 骨、10 个 bodypart、59,248 顶点；54 条 `JiggleRule` + 2 根 `QuatInterp` 辅助骨；
  30 个挂点、17 个命中盒、18 个 PHY solid。
- 动画：5 条本地动画共 601 帧；1,015 个序列；Zoey 主动画合同通过。
- 手臂：65 骨、20,435 顶点。
- 材质：世界模型 8 个 VMT + 10 个 VTF；HUD 3 个 VMT + 3 个 VTF。
- 最终离线验证 21/21。

## 4. 未解决 / 未检查

- v1.3 还没有任何实机结果：半透明能否显示、屈膝和身高是否恢复、加载是否正常都待用户复测。
- 半透明失败的根因（translucent 表面上的 `$bumpmap` + Phong）只是排除法剩下的差异，没有单独验证。
- 第一人称手臂和 HUD 在游戏里的表现没有记录。
- 游戏 build 号没有记录。
