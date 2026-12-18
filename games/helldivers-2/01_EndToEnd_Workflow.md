# 端到端流程

适用于完整角色或多装备槽的角色替换。单件武器或小道具也可以用同一套证据模型，只是姿态和装备矩阵可以缩小。

## 总体顺序

```text
证据采集 -> 供体对应证明 -> 制作 -> 姿态闸门 -> 编译
       -> 序列化回读 -> 材质闭包 -> 合并 -> 确定性打包
       -> 明确授权后部署 -> 运行时验证 -> 接受或隔离
```

模型处理、资源编译、材质修复和运行时判断不要混成一次说不清的导出。每个阶段都有输入哈希、输出哈希、机器报告和
单一的责任边界。

## 闸门 0：基线、授权与环境

输入：

- 用户源模型及所有外部贴图。
- 参考 Mod 的 ZIP、manifest 和所有三件套。
- 能正常运行的供体 Mod，以及它配套的制作源文件（如果有）。
- 当前游戏安装、版本、目标装备槽和替换对象。
- 用户对破坏性改模型、部署到游戏、启动验证分别给了什么授权，默认都没有。

动作：

1. 只读计算所有输入的 SHA-256、大小和时间戳。
2. 锁定 Blender、AQ、HD2SDK、FileDiver、texconv 的版本、commit / 哈希，以及游戏版本。
3. 按 [快速开始](QUICKSTART.md) 的目录建项目，`SOP.md` 从 [模板](templates/Project-SOP.template.md) 开始。
4. 只读枚举游戏 `data` 里目标 archive 现有的 patch 编号和哈希。
5. 状态记为「盘点完成」，没做的事明确写没做。

以下情况不往下走：

- 参考 ZIP 有路径穿越、CRC 错误或三件套不完整。
- 关键输入在审计过程中变了。
- 工具版本不明，或当前插件不能只读解析参考资源。
- 目标装备槽 / FileID 还靠猜。

## 闸门 1：参考、源模型与目标合同

### 参考身份

参考要同时锁定精确目录、制作 Blend、编译三件套、原角色身份、文件大小和 SHA-256。目录昵称、相似截图、旧任务的
记忆、另一个同名案例都不能当参考。用户纠正参考后，旧参考产生的几何、阈值、报告和派生候选立即降为历史拒绝证据，
不再影响当前构建。

### 参考 Mod 审计

1. 在隔离目录里先检查 ZIP 路径安全，再解包。
2. 找出每组 `ARCHIVE.patch_N` / `.gpu_resources` / `.stream` 三件套。
3. 用 FileDiver / HD2SDK / AQ 只读解析 Unit、Material、TextureMap。
4. 每个 Unit 记录 LOD、stride、UV 数、骨调色板、材质 section、draw 起点 / 数量、TransformInfo、BoneInfo、
   inverse bind。
5. 建立映射：

```text
manifest 选项
  -> archive id / patch 三件套
  -> 资源类型与 FileID
  -> 装备槽
  -> 可见还是隐藏
  -> Slim / Stocky / 共用
  -> LOD 与材质 section
```

映射要覆盖所有 manifest 选项。只编译可见身体、漏了隐藏用的叠加槽，参考 Mod 的原几何就会重新盖上来，或者和新模型
叠在一起。parser 报错、缺伴随文件或旧格式不兼容都要先解决；「工具没报错」不等于内容正确。

### 源模型审计

至少记录：

- 每个网格的顶点 / 面 / 三角形数、拓扑摘要、Basis 摘要、形态键数，以及保存中全部非零的 `对象 -> key -> value`。
- 骨架对象、骨数、实际带权重的骨、每顶点 influence 数、权重和误差、未加权点、错侧骨。
- UV 层名、loop 数、范围、重复 / 全零情况；材质槽、贴图来源、alpha 分布、色彩空间、打包图片。
- object / world / armature 变换、父子关系、parent inverse、modifier（包括 Armature Modifier）和坐标系。
- 退化三角形、非有限数据、零面积 UV、重复材质。
- neutral / 正 / 侧 / 四分之三渲染和全局 bounds。

### 烘焙保存的形态键

目标 Unit 不承载形态键时：先冻结保存中全部非零的 `对象 -> key -> value`，在内存里预计算 current mix，再只用
shape-key 的 `apply_mix` 烘进 Basis。这一步要早于分件、法线、面遍历和 rest-to-bind；烘完要证明坐标吻合，拓扑、UV、
权重、材质索引和面归属都没变。不要应用 evaluated dependency graph 的完整网格，活动的 Armature Modifier 会被烘两次；
也不要把形态键原样带进去指望游戏处理。RE2310 v4 漏烘 `Foot_HighHeel`，游戏里脚趾穿出鞋子，见
[RE2310 案例](case-studies/Karin_Nyako_RE2310.md)。

### 供体证明

先别问「怎样把角色塞进 HD2 骨架」，先问「已经能运行的供体，它的制作输入是怎样变成成品 Unit 的」。优先选同角色
或骨架相近、已在当前游戏里运行、并且拿得到配套源 `.blend` 的供体 Mod。要证明：

- 制作文件的顶点 / 三角形与编译后的 RawMesh 对应。
- 每个对象 / 材质的局部 `0_N` 骨调色板与供体 BoneInfo 对应。
- mesh-local、armature、world 三个空间的矩阵关系；供体的 mesh-local 坐标、TransformInfo 和 inverse bind 能闭合。
- 供体的 TransformInfo、BoneInfo、inverse bind、材质 section 从哪来；游戏装备槽实际用的 Unit ID 和 archive 映射。
- 供体在外部运行时驱动下的 rest 语义，而不只是 Blender 内部自洽。
- 源骨段纵轴与供体 / HD2 `TransformInfo` 链轴的有符号对应。不要假定 Blender 的 local `+Y` 就是目标的 local `+X`
  或 `+Y`。

供体源文件和成品对不上时，它最多是结构线索，不能当可写回的模板。没有这层证明，不要按 HD2 原生人形骨长逐段拉伸
角色，也不要从 edit-bone roll 猜人体关节的方向。

## 闸门 2：制作与模型处理

### 先冻结不变量

每个候选声明三件事：可以改哪些对象、顶点、权重行、骨、材质 ID、贴图或 draw；哪些几何、UV、拓扑、材质、rest、
非目标 Unit 必须逐位不变；这次候选要回答的唯一问题。例如「修肩缝」不授权调头高、腹部权重、腿部几何或材质。一个
候选只改一个声明的边界（几何 / rest / 权重 / 材质 / draw），用候选差分证明其余逐位不变。

### 几何

- 默认保留源角色比例。可以接受一个有证据的全局刚性 / 等比变换和刚性换姿，以及从源关节语义到目标 bind 的逐
  influence rest 转换。
- 不按 HD2 原版骨长逐段缩放手臂、腹部、大腿或脚。肩臂在角色自己的骨架上摆姿势、只做有上下限的沿轴配准（见下方
  「骨架与权重」的肩部条），不算逐段拉伸。
- 把 object matrix 应用到顶点、归一为 identity，确认写入的是供体 mesh-local 坐标（[资源合同](02_HD2_Resource_Contracts.md) §7）。
- 按材质 / 装备槽拆分时，拓扑、UV 和顶点语义保持可追溯。
- 删衣物用精确的对象 / 连通片 / 源面清单，同时声明保留集合；不按共享材质、空间邻近或模糊的名字扩大删除范围。
- 目标不支持形态键时，把确认的外观烘进 Basis 之后再冻结几何摘要。

### 骨架与权重

- 用供体 Unit 的局部骨调色板，不按全局骨名顺序猜（[资源合同](02_HD2_Resource_Contracts.md) §8）。
- 每点 influence 不超过目标上限（O44 / New_SR24 证实为 4）；权重归一，没有未绑定的点，没有明显的错侧骨。
- 连续身体表面和离散附件分开处理；附件不能被最近表面迁移随手吞进肩骨或胯骨。
- 改 rest 就要重算对应 Unit 的 inverse bind，并证明 neutral identity 和外部驱动语义。
- 显式证明源骨段纵轴与目标 `TransformInfo` 链轴的有符号对应。不一致时先构造语义基或父子 shortest-arc；不能直接把
  两个骨矩阵相乘、假定 bone roll 同义。
- 肘、腕和腿脚逐段检查端点闭合。Hand / Foot 这类混合接口继承父段的线性变换，在目标 pivot 重新锚定，除非有更强
  的语义 frame 证据。
- 肩部（非 IAS 构建，2026-12 起）：**不把角色的上臂根吸附到原生 `l_shoulder` / `r_shoulder`**，在角色自己的骨架上
  摆锁骨和上臂（Karin：锁骨向下 27°、上臂向下 30°、上臂沿轴缩放限 [0.95, 1.08]），上臂根留在角色自己的宽度，前臂
  转到原生手腕。权重 `Shoulder` / `Chest` / `Breast` → `chest`，`UpperArm` → 同侧 shoulder，`LowerArm` → 同侧 elbow，
  clavicle / twist 为 0。旧做法（Shoulder + UpperArm 多对一投影到目标 shoulder、上臂根闭合到原生肩关节）做出的就是
  宽平的「冰箱肩」，已被取代。做法和验收门见 [骨架与权重](03_Rigging_Weights_Deformation.md) §5.8 和
  [Nyako PB 肩型案例](case-studies/Karin_Nyako_PB_Shoulder.md)。端点闭合单项代替不了接缝、完整 Unit bind 和差分姿态。
- 从面归属冻结肩、腰髋的权威接缝点 / 边集合；闭环还是开放以源 / 参考为准，两侧位置和完整语义权重行一致。肩缝放在
  已经 100% 同侧 shoulder 的环上，肩顶整块留在 Torso。
- 任何接缝改权之前，按预定的最终来源链分别投影两侧的源权重，锁定自然误差。自然权重已一致时不做整片覆写和固定
  过渡圈；自然误差很大时先修载体 / 骨调色板 / 投影。每个接口单独声明事后改权，不用全身开关。规则见
  [资源合同](02_HD2_Resource_Contracts.md) §8.1，做法见 [骨架与权重](03_Rigging_Weights_Deformation.md)。

### UV 与材质准备

- UV0、UV1、UV2 各自验证语义（颜色、gore / 尺寸、decal），不用「复制三份 UV」代替。
- Advanced -> Armor LUT 时，从目标 shader 证明作者 DecalSheet 实际读哪个 UV 分量；连续的 UV1 不代表 UV2 上的颜色
  采样器可达。
- 材质槽数和 section 数不超过目标 LOD 合同。
- 真正需要镂空才用 AlphaClip；实际 alpha 接近 1 的浅透明可以按不透明处理。
- 编译前规划好本地材质和贴图的私有 ID 命名空间。
- 项目限制贴图总面积时，按包内每个不同的私有 TextureMap FileID 累加 base-level `width * height`，各语义小计不能
  各占一份总预算。

细节见 [材质与命名空间](04_Materials_Textures_Namespace.md)。

### 闸门 2 产出

- 冻结的制作 `.blend`。
- 机器可读的构建报告和输入 / 输出 SHA-256。
- neutral / 正 / 侧 / 四分之三渲染。
- 多姿态的边 / 接缝 / 连通片报告（[验证闸门](06_Validation_And_Evidence.md) §5–6）。
- 明确的候选差分，以及非目标部分逐位一致的证明。

## 闸门 3：编译、合并与离线验证

1. **可见 Unit 编译**：预检制作属性、骨调色板、材质 section 和供体 / 目标 ID；按整 Unit 换入编译全部可见 Unit；
   立即用独立路径回读，逐 LOD 检查几何、权重、BoneInfo、inverse bind 和 draw 范围。多个目标应共享同一 bind 时走
   完整载体克隆（[资源合同](02_HD2_Resource_Contracts.md) §5）。编译报告字段见
   [编译与部署](05_Compilation_Merge_Package_Deploy.md) §2。
2. **完整覆盖**：把可见 Unit 和冻结验证过的隐藏 Unit 合并，覆盖 manifest 图里的所有目标。要求：可见数据和可见
   编译源一致；隐藏数据和冻结源一致；非目标资源不变；GPU / stream 区间不重叠、边界有效；隐藏改的是可渲染几何，
   不只是换透明 / 玻璃材质，正 LOD 和 culling LOD 分开回读；头、身体、附件按实际使用的槽位恰好出现一次，可见集合
   和隐藏集合互斥。
3. **材质闭包**：按 [编译与部署](05_Compilation_Merge_Package_Deploy.md) §2.5 的顺序，每个阶段用新的候选路径。发布
   的 patch 编号由部署模式决定：新槽默认用新编号；精确旧版替换可以保留同一编号，但要绑定旧三件套的哈希并禁止共存。
4. **最终合并**：写 archive 的 AQ / Blender 任务串行；Unit 做只加载的语义验证，不依赖 `Unit.Save()` 的字节身份；
   Material / TextureMap 在适用时 load-save；最终 archive 做完整三件套往返、资源计数、引用闭包和数据来源核对
   （[编译与部署](05_Compilation_Merge_Package_Deploy.md) §3–4）。

## 闸门 3.5：确定性发布

1. 最终三件套的三个文件各算 SHA-256。
2. 生成恰好三个 stored 成员的 ZIP，固定顺序和时间戳。
3. 验证 CRC、大小、成员名和成员哈希。
4. 在隔离的新路径再打一次包。
5. 比较两个 ZIP 的大小、SHA-256 和逐字节内容。
6. 正式包和报告放进 `Output/`；失败的和旧的包移到 `Work/candidates/..._do_not_use/`。

这时证据级只到 `offline-accepted`。ZIP 合同见 [编译与部署](05_Compilation_Merge_Package_Deploy.md) §5–6。

## 闸门 4：部署与运行时

**授权**分别确认：能不能写游戏 `data`；能不能启动 Steam；能不能启动游戏并控制输入。只说「打包」不等于允许部署，
只说「部署」不等于允许启动。

**部署**按 [编译与部署](05_Compilation_Merge_Package_Deploy.md) §7：游戏进程没在运行；目标目录名和父目录严格匹配
预期的安装；先选定新槽还是精确旧版替换；临时副本 fsync 后校验哈希再原子改名；替换优先走 Mod Manager；中途失败只
回滚本次创建且哈希匹配的文件。

**运行时矩阵**和截图记录见 [验证闸门](06_Validation_And_Evidence.md) §11。

**接受与拒绝**：完整矩阵达到项目标准才记 `runtime-confirmed`。用户截图发现问题，当前包立即记 `runtime-rejected`，
不要拿全绿的离线报告去争辩。修复从最近一次被接受的基线分叉，不在被拒绝的候选上继续叠未知的改动。

## 每轮迭代

```text
问题截图及其哈希
-> 可证伪的根因假设
-> 最小的声明改动
-> 制作差分审计
-> 标准 + 针对性的姿态闸门
-> 编译后回读
-> 材质 / 集成闭包
-> 确定性打包
-> 更新状态和恢复命令
```

说不清这次到底改了哪几行权重、哪几个材质 ID、哪段 GPU 数据，就说明改动范围还太大，不要进最终合并。
