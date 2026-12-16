# 运行时注入：只把玩家构建成 Karin

钩子名、字段名、状态值是 `build-sensitive`（TU3.2 / 2026-10 / 2026-12 三个 build 相同，最后实测 `26256634`）；做法是 `invariant` 级经验。
脚本见便携包的 `reframework/karin_replacer.lua`（便携包里是 v1.3.0 的版本；§8 的随从脚本、§9 的替身处理和运动跟随只在源工程里）。

## 1. 方案选择

| 方案 | 结论 |
| --- | --- |
| 直接替换 `body_000_f.mesh` + 清空装备网格 | `rejected`：所有同性别 NPC 都变成 Karin，所有人的装备消失 |
| 自定义 part prefab + catalog 条目 | 需要新的 TU3.2 RSZ 模板，未做 |
| v1.0–v1.1：运行时在活角色上 `setMesh` + 重绑 joint 缓存 | 可用但有引擎侧残余崩溃（冷启动约 1/5），已被取代（§4） |
| **v1.2 起：游戏构建身体时递入 Karin 资源** | 现行；多次冷启动、重读档、压力测试 0 异常 |

## 2. 游戏自己的换身体流水线

读档、换区域、菜单 mockup 都走同一条：

`app.PartSwapper.swapBodyMesh` → `CharacterEditManager.requestBodyMesh` → 回调
`<swapBodyMesh>b__198_0(Dictionary<PartsInstantiate, SwapInfo>)`。`SwapInfo.Parts` 是临时部件 GO（如 `body_000_f`），
带 `app.PartSwapMeshHolder{_Mesh}`，由它的 `swap(via.render.Mesh 目标)` 把网格放上角色；皮肤材质同理（临时 GO
`body_runtime_human`，`app.PartSwapMaterialHolder{_Material}`）；chain 走 `app.PartSwapper.setBodyChainAsset(ChainResourceHolder)`。
之后游戏按新网格骨架建立 joint 表，重绑、物理、IK、动画全部自己完成。

## 3. 注入点与规则

1. **`PartSwapMeshHolder.swap` pre-hook**：目标 GO 名为 `ch000000_00`（玩家）或 `MockupModel_ch000000_00`（菜单模型），
   且 holder 当前网格路径以 `Character/_kit/body/` 开头 → `holder._Mesh = Karin`。
2. **`PartSwapMaterialHolder.swap` pre-hook**：路径以 `AppSystem/CharaEdit/ch000/Material/Runtime/body_` 开头 → Karin MDF。
3. **`setBodyChainAsset` pre-hook**：目标身体已是 Karin 网格，且参数是原生 `body_chain.chain` → 换成 Karin chain。
   Karin chain 需要她的骨，绝不能留在原生身体上。
4. **皮肤烘焙改道**（§5）与**体型编辑表清空**（§6）。
5. 运行时只做廉价维护：Karin 可见组 0..7 打开、原头部关闭、隐藏掩码 8191（hook `set_HideSwapObjects` 防止游戏改回，
   并记下游戏每次想要的值，以便原地重建为原生身体时还回）。

细则（多数来自审查发现）：

- **每次构建一个决定**：网格和材质两个 hook 相隔毫秒、顺序不定，必须共用一个决定（按目标 GO 地址，每种 hand-over 各用一次，
  下一次同类 hand-over 开新决定；2 s 只是兜底）。否则选项或资源就绪状态在两者之间变化时，会拿到「Karin 网格 + 原生材质」。
- **只替换女性人类**：体型取玩家 `PartSwapper:get_Meta()` 的 `_Gender` / `_Species`。网格路径只分男女、皮肤路径只分人 / 兽人，
  两个 hook 各看一半会漏。菜单模型的 `get_Meta()` 经 REFramework 读不出（「not a managed object」），它就是玩家本人：
  玩家身体当前是 Karin 时才替换。
- **holder 字段只在 `swap()` 期间是 Karin 的**：post-hook 在字段仍是她的时放回原值（用 `thread.get_hook_storage()` 传递），
  部件释放的正好是它自己的资源。**不要**对她的 holder `add_ref()` / `release()`：实测下一次构建时报「not a managed object」。
- **资源就绪**：在标题画面 `sdk.create_resource` 创建，5 s 后才递出（引擎没有就绪查询，只能按时间）；构建发生在窗口内则保持原样并记日志。
  递出前确认她的 holder 仍是活的托管对象，否则重建（这一次构建保持原样）。
- **失败即关闭**：两个 holder hook、`bakingProcessing` / `build` / `setupApplyEditScales` hook、枚举名、用到的每个字段、`get_Meta`、
  hook storage 任一缺失 → 不递出 Karin，日志列出缺哪项。
- **开关在下一次构建（读档）时生效**，不在活角色上切换。
- 第二个 Mod（Original）的脚本由生成器从同一份源码改名、改路径、改全局表名生成；两个脚本都装时后装的闲置（互斥）。
- 帧内顺序（`via.ModuleEntry`）：UpdateScene 183 < BeginPhysics 192 < UpdateBehavior 245 < UpdateMotion 261 < EndPhysics 329。
  从 UpdateBehavior 起物理 / 动力学 / 动画作业已在工作线程上读 joint；**改骨（表情、链回位）放在 UpdateScene 前**。

## 4. v1.1 的运行时 `setMesh` 路线（已取代，教训仍有效）

- `setMesh` **总会**重建 joint 表并释放旧 `via.Joint`（骨架相同也一样；原版男→女互换也崩）。游戏脚本缓存了约 150 个
  joint 引用（对话手势的手部 IK 首先崩）。
- 通用重绑：从根 GO **及全部子孙 GO** 的组件出发，最深 5 层，跟单个 `app.*` 对象，也进 `List<app.X>` / `app.X[]`
  （每个 ≤ 4096 元素），收集 `Owner == 根 Transform` 的 joint 槽位（实测 464 个槽位，约 250 个在容器里：IK 预设、动画控制器、
  脚锁、攀爬肢体 IK、道具缩放……；14 个在子物体上：箭矢显示、视觉标记、头顶 UI 锚点、草地传感器）。
  - 换前**原样写回并读回**每个槽位，证明每个都写得进去；**不要**先写别的 joint 再写回（上一帧的作业可能正在读）。
  - 写法：字段 `set_field`；`List` 用 `set_Item`；**数组只能 `arr[i] = j`**（`Array.SetValue` 返回成功但不写）；
    **结构体元素是副本**：`get_Item` → `set_field` → `set_Item(i, 副本)`，每次写后读回。
  - `UpperBodyTransformer.setupJoints()` / `onJointConstructed()` 都是追加，先清空列表再调。
- 引擎侧依赖要先断开再重建：子部件 `SharedSkeleton` `unshare()`、`via.motion.Chain` 关闭并清资源、关节类组件
  （JointConstraints / IkLeg2 / RetargetRig / IkMultiLookAt2 / Ragdoll / Colliders……）关闭；换后逐个 `reset / restart`。
- 时机：只在 UpdateScene；新目标出现满 8 s 且 `Motion.get_JointsConstructed`、`Chain.get_Setuped`、`IkLeg2.get_Setuped` 都就绪、
  皮肤烘焙空闲。
- 原件要按**路径**重新 `create_resource` + `add_ref` 钉住；游戏自己的 holder 不保证资源驻留，用它换回会得到无 joint 的角色。
- 做到以上全部，仍有引擎侧（非脚本）工作线程崩溃（栈只有作业分发 + 引擎数学代码）。这是改走 §2 流水线的直接原因。
- 不要 hook `via.render.Mesh.setMesh` 去改参数：REFramework 解析到的是真正的 native 函数，参数已是解包后的 native 资源指针。

## 5. 皮肤烘焙状态机（反汇编得到）

`app.BodyDetailEditor.bakingProcessing(Int32)->Boolean` 推进 `<Baking>k__BackingField`（`app.BodyDetailEditor.BakingProcess`）：

| 值 | 状态 | 值 | 状态 |
| --- | --- | --- | --- |
| 0 | None | 8 | MaterialBake_BodyBakedResource（读 `<BodyBakedResourceID>` 数组） |
| 1 | DynamicTextureTableSlotAssign | 10 | MaterialBake_ShareResource |
| 2 | ApplyPrepare | 11 | BakingCheck |
| 3 | ApplyPrepareWaiting | 12 | FinishingProcess |
| 4 | ApplyParam | 13 | FinishingProcessWaiting |
| 5 | ApplyParamWaiting | 14 | Completed |
| 6 | MaterialBake（调 `MaterialBakerController.build`） | 15 | Failed |
| 7 | MaterialBakeWaiting（等 `<Baked>`） | | |

- 模式 `<MaterialBake>`（None / RuntimeBake / ShareRuntimeBake / PreBake）在 5 分派：1 → 6，2 → 10，其他 → **直接 12**。
- `build` 在自定义身体上必崩（桩子网格、原生材质、把原生身体子网格藏进网格都试过）。
- 做法：pre-hook 看到 Karin 身体处于 5/6/7 → 置 12（游戏自己的非烘焙路线）。处于 3/4 时**登记它的 baker**，`build` pre-hook 对登记的
  baker `SKIP_ORIGINAL`，post-hook 撤销登记——因为**一次调用会连跑多个状态**（3 就绪后落进 4，4 参数应用完落进 5 → 6 → `build`），
  只在入口看状态永远命中不了 6。跳过后停在 7，下一次调用被改到 12。
- 反例（`rejected`）：只跳 `build` 不改状态 → 8 读空数组崩；整个 `bakingProcessing` 跳过 → 读档卡住。

## 6. 体型编辑表（捏人比例）

游戏构建身体时套用存档的捏人体型：`app.BodyEditor.setupApplyEditScales` 取 `CharacterEditManager.getBodyEditJointScale(gender)`
（每个滑条 → 每个 joint 的 `JointEditData`）放进 `_ApplyEditScales`；`BodyEditorRoot.applyEdit`（每次 10 个 joint）算出各 joint 的
local TRS 并烘进 **base** 位姿：缩放沿层级连乘进子 joint 位置，骨盆高度随身高。原生骨架为此预先放大（脊椎段比 Karin 长约 28%），
Karin 骨架则被压扁（上身、手臂、头下发 / 耳骨约缩到一半；用户实机发现）。

- 做法：Karin 身体上 `setupApplyEditScales` post-hook 把 `_ApplyEditScales` 置空——`applyEdit` 自己的「无表」路径直接报告完成，
  骨架 = 网格静止姿势（实测 base 位置与网格完全一致，Hip 0.9667）。
- `rejected`：只改 `_JointEditValueDict`（值在 `applyEdit` 内已被消费）；`applyJointScales` / `trySetJointScale` 管的是碰撞体缩放。
- 验证：`via.Joint.get_BaseLocalPosition` 读 base 位姿，与网格骨表比较。

## 7. REFramework 细节

- `field:get_offset_from_base()` 对 `app.BodyEditor`（泛型基类 `BodyEditorBase<PartSwapper>`）及部分枚举字段**比实际偏移小 8**
  （对照反汇编）；按名字 `get_field` / `set_field` 不受影响。
- 脚本重置（「Reset scripts」）时 `on_script_reset` 不在游戏更新时序里，不要在那里改游戏对象；需要交接的状态写到
  `reframework/data/<mod>/` 由新实例读取。
- 脚本重置后 `method:get_function()` 可能返回映像前的桩地址，hook 仍然生效。
- 枚举值用静态字段 `get_data(nil)` 读；读不到就当作 hook 缺失（失败即关闭）。

## 8. 推广到随从 / NPC（Karin Party，2026-12-06）

同一套构建时注入，目标从「玩家」推广到任意角色（案例见 [Karin Party](cases/KARIN_PARTY.md)）。下列 ID、字段名、哈希值都是 `build-sensitive`
（build `26256634`，agent 本机实测）；证据最高 `runtime-load-pass`。

**认角色**

- 对象名就是 `app.CharacterID`：玩家 `ch000000_00`，**主随从 `ch100000_00`**，其他随从 `ch100000_01..09` 和 `ch110xxx`（官方 / 野外随从），
  NPC `ch3xxxxx`；菜单模型 `MockupModel_<id>`（跟随所属角色的槽位）；标题画面角色 `PreviewModel_N`。
- `app.PawnManager`：`_MainPawn`（`app.Pawn`）、`_PartyPawnList`（`List<app.Pawn>`，角色在 `<CachedCharacter>k__BackingField`）、
  `_SavedPartyPawnList`（`List<app.CharacterID>`，读档时已可用）、`_PawnCharacterList`。雇佣随从的槽位按队伍顺序取
  （`_PartyPawnList` 的角色名，退到 `_SavedPartyPawnList`），主随从除外。
- 这里读到的 `MetaData._Gender` / `_Species` 是哈希值：女 `1910070090`、男 `2776536455`；人类 `2501532887`、兽人 `3666037007`。
  Party 不判性别种族；玩家 Mod 仍只替换女性人类（§3）。
- 读档顺序：**玩家最先构建，这时 `CharacterManager:get_ManualPlayer()` 还是 nil**；随从 / NPC 随后（玩家对象已存在）。标题画面上它也是 nil。
  所以「没有玩家就不递出」的守卫会把读档时的玩家本身挡掉（Party v0.1.0 / v0.1.1 玩家槽位从未生效）。玩家按对象名 `ch000000_00` 放行（玩家 Mod 一直这样做）。
- 没有存档（标题画面）时不递出；会话结束（玩家无效的第一轮）清空一次地址表，之后读档期间构建的角色保留、玩家有效后才开始维护。

**NPC、男体、兽人**

- NPC 的皮肤是 **PreBake** 材质（`AppSystem/CharaEdit/ch000/PreBake/body_prebake_{human,beastman}.mdf2`），玩家 / 随从是
  `Material/Runtime/body_runtime_*`：材质 hook 要认两种前缀。
- 部分 NPC 的构建只换材质不换网格（网格在预制体里），且材质与网格两个 hand-over 的先后不固定 →
  **材质只在同一决定里网格已经换成模型之后才递出**，否则由维护在烘焙空闲后 `set_Material`。不这样做，只换材质的构建会把模型材质放到原生网格上。
- 男体 `body_000_m`（187 骨）比女体少乳房、`C_Spine_2_Edit_ChestPositon_A`、`*_Leg_*_Twist_2`，多 `L/R_Armor_Shoulder(Offset)`；
  材质名相同；`body_chain.chain` 男女共用，clsp / jcns 分男女。兽人用同一套网格 + beastman 材质（DD2 没有尾巴 kit）。
- 模型网格在女性 192 骨之外加了 4 根不加权的男专有骨（[构建流水线](BUILD_PIPELINE.md) §8）。对照实验：不带这 4 根骨的 Original 资产（dev 模式）
  换到两个男性人类 NPC 上，构建、物理、表情正常，压力无崩溃——**男体本身不要求这 4 根骨**；加上是为了让按名字查骨的游戏代码在男体上也找得到。
- 每个角色都有 `via.render.ShellFurMesh`（平时关闭），游戏会不时给个别男性 NPC 打开（体毛）→ 模型身体上每轮维护时关掉。
- 烘焙改道、体型表置空、隐藏掩码、chain 替换、`K_*` 回位、表情、头像都统一按「身体网格路径属于模型注册表」判定，不看对象名。
- 槽位判定、配置（`reframework/data/karin_party/config.json`）与玩家 Mod 共存：检测到玩家 Mod 的全局表时不碰玩家，两者目标不重叠，可以同时安装。

**随从间歇「光身体」**（v0.1.2 修复；机理 `build-sensitive`，修复 `runtime-load-pass`）

- `app.PartSwapper` 每隔几秒重新评估一次装备（`_UpdateStatusOfSwapObjects` = true，每次约 120 帧）。这期间
  `lateUpdate → updateStatusOfSwapObjects → applyStatusOfEquipments → updateStatusOfBody` 每帧在 LateUpdateBehavior 里把身体的 parts
  设成「原生身体」的样子（只开基础组和指甲组），晚于每 5 帧一次的维护，于是这约 2 s 每帧都是光身体。
- **`via.render.Mesh.setPartsEnable` 的 `sdk.hook` 抓不到这次写入**（同时段对其他 mesh 每秒约 4.5 万次调用都抓到了），不要靠 hook 它拦截。
- 修复：`PartSwapper.updateStatusOfBody` post-hook——按模型身体的 PartSwapper 地址过滤、确认身体网格属于模型，再把 parts 0..15 打开。
- 定位方法与实测数据见 [Karin Party](cases/KARIN_PARTY.md) §4。玩家 Mod 同期没有出现这个窗口；遇到时同样处理（`hypothesis`，未观察）。
- 最小复现：随从站在镜头前，逐帧记 LateUpdateBehavior 前与 BeginRendering 前的 `getPartsEnable(2)` 和 `_UpdateStatusOfSwapObjects`，至少覆盖一个重新评估窗口。

**不要用的入口**

- `PartSwapper.requestSwapForRebindingImpl()`：在开发控制台直接调用 → `UpperBodyTransformer.applyHandIK` 崩溃（与 §4 的 joint 缓存崩溃同类）。
- `PartSwapper.requestSwap(7)`：不会重建身体。**身体重建只能靠读档**（雇佣随从在被召唤时也会重新构建，未实测）。

## 9. 过场里玩家的替身（PicodraTech v1.7.1 / Original v1.0.2 起，2026-12-09）

**现象**：用户实机反馈 v1.7.0 在部分全屏过场里仍是原来的角色。

**机理**（`build-sensitive`，build `26256634`）

- 过场（TimelineEvent / `app.DemoMediator`）和部分对话事件不让玩家本人出镜，而是另建一个**替身**：预制体
  `AppSystem/Clone/Prefab/CutSceneHumanClone.pfb`、`TalkEventHumanClone.pfb`，根对象名就是预制体名。
  替身上有 `app.CloneBuilder`、PartSwapper、BodyEditor、BodyDetailEditor，有 `head` 子对象，**没有 `app.Character`**。
- 替身走同一套换部件流程，构建钩子照常触发；旧脚本按对象名 `ch000000_00` 判定「是不是玩家」，放过了它。
- 离线读资源（未逐段实机）：过场的出场表是 `event/cutscene/cs/csNNNN/csNNNN_dynamicresource.user.3`，每个 `ActorItem` 的 `_Type`：
  0 = Clone、1 = 玩家本人、2 = 随从……。玩家本人（Type 1）一直是对的。36 段过场用玩家的替身（Type 0 且 `_CharacterID` = ch000000_00 = `2891076981`），
  例如 cs0150、cs0300、cs2000、cs7200；主随从的替身出现在 9 处（Karin Party 未处理）。

**识别**（`player_clone()`）

- 对象带 `app.CloneBuilder` 或 `app.TimelineEventCloneActor`，且不是 `MockupModel_*`（菜单模型的 `app.MockupBuilder` 本身也是 CloneBuilder，由菜单逻辑处理）。
- 对象名含 `ch000000_00`，或者反射读到的角色 ID 等于 `app.CharacterID.ch000000_00`，就是玩家的替身。ID 取自类型为 `app.CharacterID`
  的字段或 getter，沿父类型查找；跳过预制体默认值 `DefaultCharaID`、`_TestCharaID`。实测构建钩子触发时，CloneBuilder 的
  `<RequestCharaID>k__BackingField`、`<BuildCharaID>k__BackingField` 都已经是 `2891076981`。
- 只在玩家本人是 Karin 时处理；新选项 `cutscenes`（默认开）。不是玩家的替身只记一行日志 `copy X keeps its look: not the player (...)`
  （例如捏人界面的 `PreviewModel_N`，RequestCharaID `1857826560`）——用户报告某段过场仍是原角色时，先要这行日志。

**维护**：识别出的替身记进表，每轮维护可见性、隐藏掩码、表情、链回位；替身失效后删除，被重建成非 Karin 时还原为原生；读档时清空。
每 2 s 用 `findComponents(app.CloneBuilder)` 兜底，把已经穿着 Karin 网格的替身也纳入维护。

**怎样在不推进剧情的情况下测**

- **不要**直接 `instantiate` 替身预制体再 `requestBuild`：构建完约 1 s 必崩，栈在 `app.MaterialInterpolationBrainwash.addToList` ←
  `MaterialInterpolation.registToManager`（空列表）。关掉 Mod 也一样崩，与 Mod 无关；缺的是 `TalkEventManager.registerClonePrefab(prefab, MaterialInterpolationUserData)`。
- 走游戏自己的 `app.TalkEventManager`：`requestCloneInstantiate(890, 2891076981, 1)`（te5020200_110 = 890，是三个替身对话事件 890–892 之一；1 = Clone01）
  → `getClone(890, 1)` 取 `TalkEventClone`，其 `<CloneObject>k__BackingField` 就是替身 → `requestCloneView(...)` 显示
  （传入的 via.Position 不生效，替身出现在 (−8, −75, 2407)，直接 `set_Position` 移过来）→ 用完 `requestCloneUnview`、`requestCloneDestroy`。
- 结果（`runtime-load-pass`，agent 本机）：替身按 Karin 构建，身体、材质、比例、表情、链都换了；对话事件替身的半透明「幻影」效果是游戏自己的
  （对应 `requestCloneView` 的 `true` 参数）；移除后无残留、无报错。
- `TimelineEventManager.playTimelineEvent(owner, 2000, nil)` 在测试存档里不播放（`checkPlayTimelineEvent` 返回 false）：剧情过场需要剧情上下文。

**证据与范围**：SOP 记录用户随 v1.7.1 的反馈确认了过场替身（`runtime-confirmed`，但确认了哪几段过场没有记录）。未观察：剧情过场没有逐段播放；
Original v1.0.2 的脚本（同一份源码生成）没有单独实机运行；随从替身；替身上的运动跟随。
