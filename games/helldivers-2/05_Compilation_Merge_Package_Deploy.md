# 编译、合并、打包、部署与回滚

这套流程在 New_SR24 的多个版本里反复跑过；最终的 V21 R2 通过 52/52 集成检查，两次独立构建逐字节一致。patch 编号
和资源计数是案例数据。

## 1. 编译前冻结

进编译前冻结：

- 制作 `.blend` 的 SHA-256。
- 供体三件套、目标 FileID 映射、局部骨调色板合同。
- 本次允许改变的对象、权重、rest 和材质 section。
- 编译脚本的 SHA-256 和参数。
- 输出目录：必须还不存在，且在 `Work/candidates/` 下。

编译脚本不能保存回原 `.blend`；运行前后重新哈希所有不可变输入。

## 2. 编译阶段

### 2.1 预检

写 archive 之前，遇到以下情况直接拒绝：

- 缺 `Z_ObjectID` / `Z_SwapID_N`。
- 供体 / 目标的数量或 ID 和项目清单不符。
- object transform 不是 identity。
- 有未知的 `0_N`、未加权点、超过 influence 上限、权重和异常。
- 材质 section 数或 LOD 数超出供体合同。
- draw 范围、vertex stride、UV 数和预期不符。
- 输入报告或脚本的哈希对不上。

### 2.2 可见 Unit 编译

按整 Unit 换入（[资源合同](02_HD2_Resource_Contracts.md) §4）编译可见 Unit。每个 Unit 的报告记录：

```text
target FileID
donor FileID
source object(s)
logical role / compile count
complete carrier FileID and locked triplet hash
clone target FileIDs, if used
LOD
vertex / triangle / index counts
material sections
local palette and BoneInfo
TransformInfo / MeshInfo / inverse-bind provenance
patch / gpu / stream byte ranges
```

走完整载体克隆（[资源合同](02_HD2_Resource_Contracts.md) §5 B）时还要报告：

- `compile_count_by_role == 1`。
- 保存 / 回读前后的 `TransformInfo` 和核心 bone-bind 签名一致。
- AQ 因材质 section 重建的 BoneInfo remap 落在允许列表内。
- 同一角色所有克隆目标的完整 TOC / GPU / Stream 数据唯一哈希数为 1。
- culling body 和本次不改的 Unit / LOD 保持冻结。

不要把同一 RawMesh 分别编进多个未证明兼容的目标原生 Unit，反例见
[Umbrella 案例](case-studies/Karin_Umbrella_RS6_RS67_RS100.md)。

### 2.3 编译后回读

用独立的读取路径解析刚生成的三件套：

- 目标 FileID 存在且不重复。
- 供体字段确实带过来了。
- RawMesh 和制作文件的位置、indices、UV、权重对应。
- 所有 LOD、Slim / Stocky、左右分件都在。
- 修改域以外的字段和 Unit 与冻结基线一致。

编译器自己打印的「成功」不是独立证据。

### 2.4 完整主包

把可见编译结果和冻结的隐藏用 Unit 合并，覆盖 manifest 里的完整目标集合。这一步只增加或替换明确列出的 Unit，不带
材质，也不带参考包里无关的数据。

### 2.5 材质流水线

模型和材质 patch 分开推进，到最后才合并。顺序：

```text
基础子材质 / 贴图
-> 头部特殊材质（头发、alpha）
-> 面部材质
-> 私有命名空间迁移
-> 模型的材质 ID 改写
-> opaque / AlphaClip 的最终 draw 修正
-> emission / 颜色的最终 patch
-> emission、sRGB、alpha 和引用闭包验证
```

每一步用新路径并出差分报告，不在前一阶段的文件上原地改。各步的材质细节见
[材质与命名空间](04_Materials_Textures_Namespace.md)。

## 3. AQ 并发限制

AQ 用共享的系统临时贴图路径。两个 Blender / AQ 进程同时做 archive 合并、材质改写或集成审计时，可能出现：

- 临时 DDS 被另一个进程替换。
- `OSError 22`。
- 单个资源 load-save 不一致。
- 报告失败，但最终三件套碰巧和成功候选同哈希。

所以：

1. 所有 AQ 写操作串行。
2. 集成审计也串行，避免读写共享的临时文件。
3. 必要时给单个进程指定独立的 `TEMP` / `TMP` 目录。
4. 任务结束后核对输入哈希没变。
5. 失败报告永远是失败。即使输出碰巧正确，也要串行重跑，生成新的接受报告。

`--factory-startup` 可能让 AQ 插件没注册。用 AQ 之前先做插件导入 / 版本预检，Blender 正常启动不代表 AQ 可用。

## 4. 合并检查

最终合并器验证：

- 资源类型和 FileID 唯一；资源数量和显式 manifest 完全一致。
- 每个资源的数据来自指定上游，SHA-256 和区间一致。
- GPU / stream 的 offset、size 和边界合法，不重叠。
- Unit 用只加载的语义验证，Material / TextureMap 按工具能力 load-save。
- 模型 -> 子 Material -> TextureMap 的引用闭合。
- 私有的完整 ID 和 high32 ID 不和供体或已安装资源冲突。
- 最终 Head / 特殊 draw 的材质 ID、起点 / 数量逐 LOD 正确。
- 整个 archive 往返后，三个文件达到项目定义的字节身份。

合并报告绑定所有上游正式报告的路径和哈希，拒绝 `accepted != true` 的绑定报告。

## 5. 确定性三成员 ZIP

- 成员恰好是 patch、`.gpu_resources`、`.stream` 三个，顺序固定。
- `ZIP_STORED`，不用可能随库版本变化的压缩参数。
- 时间戳固定为 1980-01-01 00:00:00，文件 mode 固定。
- 写完后 `testzip()` / CRC 通过；每个成员解包后的 SHA-256 与源三件套一致。
- 输出 ZIP 和报告的路径必须还不存在，不覆盖旧的发布证据。
- 打包器不写 live 的游戏 data 目录。

已验证的实现入口见 [tools/README.md](tools/README.md)：项目脚本检查源三件套哈希、固定 ZIP 元数据并写机器报告。

## 6. 独立复现

「重跑同一命令」至少要：

1. 用新的输出目录和报告路径。
2. 输入三件套、脚本和参数完全相同。
3. 涉及 AQ 时串行、隔离临时目录。
4. 比较两份打包报告的源 / 成员合同。
5. 比较两个 ZIP 的大小、SHA-256 和逐字节内容。
6. 再次确认输入文件前后没变。

复制第一份 ZIP 不算第二次构建。

## 7. 部署

部署是写外部状态，只在用户明确授权后执行。生成了替换包不等于拿到了部署授权。

### 7.1 先选定部署模式

| 模式 | 用途 | 前提 |
| --- | --- | --- |
| 新槽安装（默认） | 新 Mod，或可以和旧版共存的新版本 | 目标三个路径都不存在；patch 编号高于同 archive 当前最大值 |
| 精确旧版替换（例外） | 用户明确要求替换同一 Mod 来源链里的某个旧版 | live 三件套逐个匹配已诊断旧版的哈希；碰撞扫描只排除这一个旧三件套；新旧版不能以任何编号共存；任一 live 哈希变了就停止 |

替换优先让 Mod Manager 先禁用 / 卸载精确的旧版，再装替换包。直接替换文件需要另外的明确授权、可恢复的旧三件套和
逐文件的前后哈希。替换包不能当成随便找个空槽就能装的包。替换时能不能沿用旧的私有资源 ID，见
[材质与命名空间](04_Materials_Textures_Namespace.md) 的命名空间一节。

### 7.2 前置条件

- `helldivers2.exe` 没在运行，暂存之后再查一次。
- 游戏数据目录解析后恰好是 `...\Helldivers 2\data`。
- 源三件套的三个哈希和发布报告一致。
- 部署模式已选定并满足对应前提。新槽：目标三个路径不存在、编号高于当前最大值；替换：archive 和编号恰好等于被
  替换的来源链，旧三件套哈希完全匹配。
- 部署报告的输出路径不存在。

### 7.3 安全写入

```text
源文件 -> 游戏 data 里唯一的隐藏临时文件
       -> flush + fsync
       -> SHA-256 校验
       -> 再查游戏进程和该模式的目标条件
       -> 逐个成员原子改名
       -> 部署后 SHA-256 校验
```

中途失败时，只回滚 / 删除本次生成、且哈希仍匹配的精确文件，不用递归删除、glob 或「清理所有 patch」之类的命令。
替换模式要在写入前记录可恢复的旧三件套，不能只留旧文件名而没有内容和哈希。

### 7.4 直拷与部署报告

这类 patch Mod 的部署单元就是精确的三个文件，不需要 Arsenal。新槽模式直接复制到空目标；替换模式先由已授权的
流程移除或替换哈希匹配的旧版。不要额外复制 ZIP、manifest、参考 Mod 子目录或多个候选三件套。

部署报告至少记录：

- 时间、游戏目录、archive ID、patch 编号，以及部署前后的编号列表。
- 源文件和已安装文件三份的路径、大小、SHA-256。
- `deployment_mode: new_slot | exact_lineage_replacement`。新槽记 `preexisting_files_overwritten: false`；替换记旧
  三件套的路径 / 大小 / SHA-256、旧文件是 Mod Manager 先移除的还是被精确替换的、备份恢复位置，以及
  `old_and_new_coexist: false`。不允许没有记录的覆盖。
- `game_launched: false`，除非另有单独的启动证据。
- 回滚需要的精确路径和哈希。

## 8. 回滚

回滚不是「删掉最新的 patch」：

1. 确认游戏没在运行。
2. 逐个读取部署报告里的三个精确路径。
3. 三个都在，且 SHA-256 和部署报告一致。
4. 只删这三个文件。
5. 任何一个对不上，就停下来，报告外部状态变了。

历史编号、文件名排序、修改时间都不能代替哈希匹配。

## 9. 发布物整理

- `Output/` 只放当前接受的交付物和绑定报告。
- 被用户拒绝、闸门失败或被取代的包，可恢复地移到 `Work/candidates/<原因>_do_not_use/`。不删失败证据，它们是防止
  回归的输入。
- ZIP 里不放 `.blend1`、autosave、TEMP、预览、日志或解码出的贴图。
- 发布说明如实写明复制的 LOD、gibs、splat、透明或其他没验证的限制。

### 9.1 角色 Mod 的变体规范：IAS / PB Runtime × 三种材质（2026-12-19 起）

上面的三成员 ZIP 是 AQ 路线的单一三件套。走 IAS 或 PhysBone Runtime（PB Lua 0.7）的角色 Mod 用 HD2 Arsenal 的
manifest ZIP 交付，变体规范是：

- **骨架路线两种**：IAS 包和 PB Runtime 包分开出。
- **材质三种**：原版（原生材质）、lilToon（材质工坊编译）、lilToon+血迹（lilToon 加原生动态 splat，见
  [材质与命名空间](04_Materials_Textures_Namespace.md) §14）。三者做成一个包里的「材质」单选组（Arsenal radio），
  每个 SubOption 引用自己的 Model / Material / Textures 文件夹；lilToon+血迹用 `Model_Splat`，另两个共用原 Model。
- **默认是 lilToon。** manifest v1 没有 Default 键，Arsenal 把第一个 SubOption 当默认，所以 lilToon 排第一。
- **调试 / 标记选项只进测试包。** 例如「血迹调试」只放在单独的 `…_SplatDebug` 包里；正式包里不能有调试材质，
  打包脚本要断言这一点。测试包和正式包用同一个 Guid，同时只启用一个。
- 这之前的规范是 2×2（IAS / PB × lilToon / 原版），lilToon+血迹是 2026-12-19 加的第三种。
- **IAS 包里的 splat 没有证明过。** 目前只在 PB 0.7 包里实机看到过血迹；IAS 用自己的材质和重定向链路，加 splat 前
  要先单独验证。
- 材质单选不能做成 Arsenal 选项时，再退回到按材质拆成独立的包。其他贴图版本（同一角色的不同涂装）一律拆成独立包。

### 9.2 手工 PB Mod 升级成三种材质，不动几何（2026-12）

适用：已有一个手工做的 PB 0.7 Mod，材质是原生的（Armor LUT 子材质），要按 §9.1 补上 lilToon 和 lilToon+血迹，而
几何、绑定、肩型、权重、LOD 和物理都不能动。2026-12-19 用这条流程升级了三个包（PicodraTech / O-44、Riptide / DS-42、
UnendingFlame / BFM-220），都只过了离线闸门（`offline-accepted`），没有进游戏，见
[三个手工 PB Mod 的升级](case-studies/Karin_Handmade_PB_ThreeMaterial_Upgrades.md)。

产出的文件夹：

| 文件夹 | 内容 |
| --- | --- |
| `Model` | 手工 patch 的全部 Unit、Lua profile 和 HD2PBX01 容器；画 Mod 材质的 stream 加宽 UV0–2，其余 Unit 原样拷贝 |
| `Material_Native` | 手工材质和贴图（含运行时 LUT 注入、自发光），payload 逐字节相同 |
| `Material_lilToon` | 一个 atlas lilToon 材质，绑在手工 Mod 的每个材质 id 下，加它的贴图 |
| `Model_Splat` | 只在手工 UV1 不能当 tiler 时才有，和 `Model` 只差 UV1.xy |
| `Textures_lilToonSplat`、`Material_lilToonSplat` | ltsplat 的输出：lilToon 贴图拷贝 + 两张私有 tiler；补丁后的材质（同一批 id） |
| `Material_Shared` | 可选：画不进 atlas 的手工材质，每个 SubOption 都引用 |

步骤（每一步闸门不过就非零退出）：

1. **输入。** 从同步盘复制到本地再用：每次读同步盘都放进带超时的子进程，源文件哈希两次、副本回读；有
   `.baiduyun.p.downloading` 旁文件的不用，记进报告。
2. **证据。** 清点 Unit、材质 id、贴图；每个 UV 通道的角色（atlas / tiler / DecalSheet）；原生 parent 的 VS 只读
   TEXCOORD0–2 `.xy`；atlas 格子 → 源 VRM 图片（NCC）→ 材质，LOD0 面落在格子外必须为 0。材质 id 在这里找，别假设。
3. **拆分。** 把手工 patch 拆成 `Model` 和 `Material_Native`。手工 `.gpu_resources` 里贴图 payload 和 Unit buffer
   交错排列，中间还有一段孤立区间，所以**按 entry 的范围切，不按类型块切**。闸门：每个 entry 恰好进一个输出、字节
   相同；容器记录相同；Unit → 材质、材质 → 贴图的闭包完整。
4. **lilToon 包。** 从源 Unity 包的 `.mat` 读参数，按 atlas 格子把阴影强度、阴影色、边缘光、matcap 遮罩、自发光画成
   逐像素遮罩，做成一个 atlas lilToon 材质；albedo 直接用手工 DecalSheet，lilToon 和原版颜色一致。unitypackage 要确定
   性（固定时间戳、guid 由种子派生），丢掉的特性逐项写进报告。按材质分 section 的路线被否决：要改手工 LOD 的 section
   和 UV，违反几何规则。
5. **材质工坊编译 + 第 6 步补全。** scene / identify / compile / export，再用无头补全（能逐字节复现已发布的 IAS lilToon
   材质）得到完整材质；同一份 blob 绑到手工 Mod 的每个材质 id（只差 8 字节名字）。
6. **加宽。** 只在画 Mod 自己材质的 stream 上把 UV0–2 从 vec2 扩成 vec4，`.xy` 不变，`.zw` 放切线载荷。**不画 Mod
   材质的 Unit 原样字节拷贝**：加宽函数会把每个 buffer 重新按 64 字节对齐，不跳过的话 PicodraTech 25 个 Unit 全变，
   而该变的只有 11 个。闸门：逐 Unit 的差异只在描述字和载荷里；`pb_lua_convert` 对结果回答 "already converted"。
7. **splat（ltsplat）。** 先 `check-uv1`：覆盖 ≥ 0.95、零面积 ≤ 0.05、密度在原生 0.697 UV/m 的 0.5–2 倍之间、带内
   ≥ 0.8 才算可用。可用就 `--uv1 keep`，Model_Splat 和 Model 逐字节相同、不发，三个选项共用 Model；不可用就
   `--uv1 generate`，记下原因，lilToon+血迹选项改用 Model_Splat。然后生成 splat 材质（每个 Mod 一个唯一的 id salt，
   派生两张私有 tiler 的 id）、跑 `checks --formula`，必须 `CHECKS PASSED`。
8. **检查与打包。** id 扫描（已安装 patch、游戏 slim bundle、兄弟包）；原生链接；Unit 集和物理相等；每份报告和磁盘
   上的字节一致；打包规则同 §9.1，连打两次比哈希。

坑：

- **贴图压缩跟着 `.png.meta` 走。** 材质工坊读 DefaultTexturePlatform 的 `textureCompression`：0 → RGBA8，1 → BC1，
  2 → BC7。先导包第一次用了 0 的颜色 meta，albedo 成了 89 MB 的 RGBA8、材质 214 MB；换成 compression 2 的 meta。
  rim 贴图按设计是 RGBA8。
- **一个 Mod 可能有好几个材质 id。** PicodraTech 有两个子材质 id（像素相同、自发光强度不同）。每个 id 都要绑定，
  都要传给加宽、ltsplat 和闸门。
- **SM 5.1 的原生 shader 用 ISG1 签名块（不是 ISGN），D3D11 创建不了。** 原生链接按签名检查：读 TEXCOORD0–2 `.zw` 算
  失败，IA 默认值没问题；加宽后的结论要和加宽前一致。Armor LUT parent 的 141 个 VS 里有 39 个要第 2 / 3 套骨骼
  （BLENDINDICES1/2），加宽前后一样建不出输入布局，按「和游戏验证过的基线结论相同」接受。
- **Arsenal 默认启用第一个 SubOption**（Arsenal 0.36.2 `extractFromManifest` 静态读出），lilToon 排第一。
- **许可读源 avatar VRM 的 meta，不读 Mod 重新导出的 VRM**：UniVRM 导出时写宽松的默认值。三个源 VRM 都禁止修改和
  再分发，README 写「仅自用」。
- **修过图的 atlas 格子 NCC 偏低**（PicodraTech 的 Karin_Costume_DL 0.88）。按网格位置 + 面数接受，报告里写明；
  能做的话再加一个不看颜色的检验（格内面映回源 UV 岛的命中率，对照错位格子）。
- **同一个 Unity GUID 会撞贴图 id。** 材质工坊按 GUID 派生贴图 id，Karin 各包共用的 matcap GUID 已被别的包用不同字节
  占了；换成本 Mod 自己的 GUID 打包。
- 本机装着同一 Mod 的旧包时，id 扫描会命中，属预期，README 列为冲突。

各包的不同点（详见案例）：

- **PicodraTech / O-44**：手工 UV1 本来就是原生密度的 tiler（0.709 UV/m），不需要 Model_Splat，三个选项共用一个 Model。
- **Riptide / DS-42**：手工 UV1 就是 atlas UV，密度只有原生的 0.28 倍，要生成 Model_Splat。半透明雨衣在每个选项里都
  保持原生。手工 LOD1–3 基本只画雨衣材质，所以 lilToon 主要在 LOD0 看得到。另有一个来自 RE-2310 archive 的 Unit
  `cae35ee15168145f`，是雨衣的一份拷贝，保留并列为冲突。
- **UnendingFlame**：胯部的透明材质 UV 不在 atlas 上，放进 `Material_Shared`；lilToon atlas 8192²。

**Slim 孪生件补物理（2026-12-21）。** 手工包里 Slim 件在 PB 之前和 Stocky 件逐字节相同；0.6.x 工具包只能给一对
孪生件中的一个长骨（needle 分不出相同的逆绑定表），所以只有 Stocky 有物理，Slim 体型没有。0.7 Lua 运行时没有
needle，可以补：

1. `pb_remove_units --allow-orphan` 删掉 Slim 行；
2. `pb_add_units --clone "<slim> <stocky>"` 把 Slim 行重新加成 Stocky 的克隆，共用已长骨的 payload 区间，并输出
   `alias <slim> <stocky>`；
3. 把 alias 行追加到 `.gpu_resources` 尾部容器的 `lua_units.txt`（其余容器记录不变）；
4. 按 id 排序 TOC 后再跑 `pb_lua_convert`，Slim 行得到 alias profile（或 Stocky 行得到，见下）。

旧的 Slim payload 成了孤立区间，由车道的拆分按 entry 范围丢弃；拆分只允许非零孤立字节落在修补前 Slim 行的原区间里。
闸门：PB 前的底包里两件逐字节相同；工具包里 Slim 和 Stocky 只差蒙皮分量（bone_index / bone_weight），mesh 记录相同；
两条转换路线（容器 alias / `--extra-aliases`）结果相同；其余 entry 和容器记录不变；每对孪生件两边解析出的配置都
等于原发布版 Stocky 的配置。

坑：

- **哪一边拿完整 profile 取决于 entry 顺序。** 共用同一份转换结果的几个 Unit，`pb_lua_convert` 把完整 profile 给
  entry 顺序里的第一个，其余写 alias。车道拆分会按 id 重排 TOC，之后转换器复查会拒绝（"profile … does not match the
  rig any more"）。所以转换前先按 id 排序（只动 TOC，EntryIndex = 位置 + 原基数），闸门比的是解析后的配置，不比 profile 文本。
- 车道里写死「4 条 profile」的闸门要改成从合同 / 实际行数算。
- 换盔甲的车道（§9.3）：`pb_add_units` 会沿 alias 链解析，所以 BFM-220 的 Slim 行先 alias 到 CPR-80 的 Slim 行，
  CPR-80 行删掉之后自动落到 Stocky 的配置上；合同里有物理的行从 4 变成 7。

2026-12-21 用这条补了 Riptide（背心 / 躯干 / 雨衣）和 UnendingFlame（躯干 / 臀部 / 右臂）；PicodraTech 的 Slim 件
有同样的缺口，还没补。

### 9.3 把手工 Mod 换到另一套盔甲：TOC 克隆（方法 A，2026-12）

UnendingFlame 原本替换 CPR-80，升级时一起挪到 BFM-220「铁甲」。payload 一字节不改，只改 TOC、PB 别名和运行时 LUT
的 id。离线通过，未实机（[案例](case-studies/Karin_Handmade_PB_ThreeMaterial_Upgrades.md) §5）。这一步在 §9.2 的拆分
之前做，重定向后的三件套就是 §9.2 的输入。

1. **目标合同。** 从本机游戏读新盔甲的盔甲 archive 和头盔 archive 的 TOC，得到 Unit 列表，记下游戏 build 和 TOC 哈希。
   每行写角色（head / torso / hips / left_arm / right_arm / left_leg / right_leg / hidden）、体型（Stocky / Slim /
   Shared）和对应的旧 Unit。和 SDK 部件表、覆盖合同、旧盔甲的合同交叉核对，再用游戏的 armor-set 数据库查共享：
   BFM-220 的 25 个 Unit 没有一个被别的 kit 用。SDK 部件表只列可见槽（13 行），archive 里还有隐藏伴随件：BFM-220
   一共 25 行，其中 14 行 hidden。kit 里列出、但不在 archive 里的共用件（41 个 kit 共用的披风槽 Unit）不进合同。
2. **加 TOC 行**（`pb_add_units`）。每个新 Unit 一行，指向同槽、同体型旧 Unit 的 payload 区段。隐藏伴随件指向 Mod 的
   占位 / 退化 payload（LOD0–3 一个零面积三角形）。新盔甲有、旧盔甲没有的槽（BFM-220 的 hips accessory）指向同一体型
   的隐藏 hips armour 件。
3. **删旧行。** `pb_add_units` 只加不删，所以要单独一步删掉旧盔甲的行；不删的话 Mod 还会继续给旧盔甲穿衣，和旧盔甲的
   其他包冲突。闸门：每删一行文件小 80 B；剩下的 header 只有偏移（−80·n）和 EntryIndex 变；payload 区不变；没有孤立的
   payload。
4. **别名。** HD2PBX01 容器里的 rig 记录仍用旧 id，所以每个带绑定的新行都要一行 `alias <新 id> <旧 id>`，交给
   `pb_lua_convert --extra-aliases`。期望行数 = 带绑定的新行数 − 仍然是 TOC 行的旧 id 数（删完旧行后是 0）。
   UnendingFlame 是 4 行（头、Stocky 躯干、Stocky 胯、Stocky 右臂）。
5. **运行时 LUT 重键。** 原生材质的 `Piece.MaterialLut` 注入换成新盔甲自己的 LUT id，字节相同，只改 8 字节 id。留在旧
   id 下，注入到不了新盔甲的 Unit（摩尔纹回来），还会改到原版或别的旧盔甲包。先用数据库确认新 LUT id 只被新盔甲自己的
   piece 引用（[材质与命名空间](04_Materials_Textures_Namespace.md) §13.4）。
6. **重新过闸门。**
   - Unit 集 == 合同行；没有任何旧 Unit id 或旧 LUT id 残留；
   - 每行的 payload 和它的旧源逐字节相同；
   - 容器记录除别名外不变，needle / rig 相同；
   - `pb_lua_convert` 回答 "already converted"，profile 等于原发布的，只有名字和 unit 不同；
   - 材质和贴图逐字节相同（LUT 只重键）；README 写新盔甲名、列冲突，不再写旧盔甲。

方法 B（WatchCat 的按角色构建器：基础三件套 + 每角色一份 payload，只输出合同行）不适合这里：UnendingFlame 每个槽有
不同的 Stocky / Slim payload，构建器每个角色只认一份，Slim 会丢。只有新 archive 要很多 Mod 没有 payload 的隐藏行时再
考虑方法 B。

## 10. 命令示例

路径和哈希都是占位，换成当前项目的值：

```powershell
python .\Work\scripts\package_karin_hd2_single_triplet.py `
  --source-patch .\Work\candidates\final\Main\ARCHIVE.patch_BUILD `
  --archive-id 0123456789abcdef `
  --patch-index 12 `
  --expected-patch-sha256 <PATCH_SHA> `
  --expected-gpu-sha256 <GPU_SHA> `
  --expected-stream-sha256 <STREAM_SHA> `
  --output-zip .\Output\character_v1_patch12.zip `
  --report .\Output\character_v1_patch12-package.json
```

部署命令不要放进无人复核的自动流水线，执行前重新确认授权和 live 目录。
