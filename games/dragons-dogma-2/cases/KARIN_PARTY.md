# 案例：Karin Party → 随从按槽位替换（2026-12-06）

第三个 Mod：把随从按槽位（主随从、雇佣随从 1 / 2，可选「其他随从」和按角色 ID 指定的任意角色）构建成指定的 Karin 模型，
**不限性别和种族**。三个模型：Karin Y / Unending Flame / Riptide（源 = 怪物猎人荒野项目的作者态 blend，只读复制；源模型不随本库发布）。

- 环境：Steam build `26256634`（2026-12-06 更新，格式与依赖文件同 `25290080`，见 [技术合同](../TECHNICAL_CONTRACTS.md) §6.1）、
  REFramework nightly 01424（TDB 83）、DD2Tool（REE-Lib `bf0e5e5`）、Blender 4.5.12 + RE Mesh Editor 0.66。
- 测试人：全部由 agent 在主开发机上做（4K 窗口，做法见 [验证与发布](../VALIDATION_AND_RELEASE.md) §6）。
  **用户对随从外观和手感的反馈没有记录**，所以本案例最高只到 `runtime-load-pass`。
- 注入方法与玩家 Mod 相同（[运行时注入](../RUNTIME_INJECTION.md) §2–§3）；推广到任意角色时新增的规则见 [运行时注入](../RUNTIME_INJECTION.md) §8。
- 脚本 `karin_party.lua`、门禁 `party_gates.py`、链计划 `karin_party_chains.py` 只在源工程里，**便携包里还没有**。

## 1. 版本轨迹

| 版本 | 改动 | 证据 | 身份（SHA-256 前 8 位：PAK / lua / zip） |
| --- | --- | --- | --- |
| v0.1.0 | 三个模型资产（女性 192 骨 + 4 根不加权的男专有骨）；`karin_party.lua`（槽位表、按角色 ID 的 `targets`、Runtime + PreBake 两种皮肤材质前缀、标题画面不递出）；物理 = 变体 V（继承当时 PicodraTech v1.4.0 的 P） | `runtime-load-pass`：先用 dev 模式把不带男专有骨的 Original 资产换到两个男性人类 NPC 上（构建、物理、表情正常）；再用 `targets` 把三个男性人类 NPC（`ch300225/226/227`）分别换成三个模型，完整显示，运行时骨架 487 / 350 / 380、男专有骨 / 乳房骨 / `Twist_2` / `KF_Iris` 都在，男性站姿 / 走路 / 蹲下正常，走跳蹲 4 轮 + 前台待机 30 s 无崩溃无报错；标题画面一个男兽人 NPC 换网格无崩溃（外观未见）。当时的存档没有主随从，**随从槽位未测** | 264456a6 / 9777089b / 1a58abd6 |
| v0.1.1 | 只重建 3 个 chain，物理继承 PicodraTech v1.5.0；脚本只改版本号 | `offline-accepted`：旧表重建与 v0.1.0 的 chain 逐字节一致；重建后门禁 3 个 PASS；PAK 的 TOC 与 v0.1.0 相同，只有 3 个 chain 内容不同。同日 PicodraTech v1.5.0 被用户实机否决（偏硬），v0.1.1 **没有交给用户** | 93793814 / fe1d66e5 / 35911b7f |
| **v0.1.2** | 物理 = PicodraTech v1.6.0 的表（实测后不覆盖，§3）；修玩家槽位从未生效；修随从间歇「光身体」（§4）；模型、材质、贴图同 v0.1.0 | `runtime-load-pass`：在已有主随从的存档里，主随从读档构建为 Karin Y（默认），换成 Flame 也正常，菜单模型与 HUD 头像同步；与玩家 Mod（Original v1.0.1）共存；玩家槽位实测 Karin Y 生效；近处 40 s、约 12 m 外 25 s 逐帧记录 0 帧光身体 | 4b875503 / cc9ee79f / b7a27a07 |

审查：modding 降档 → 主控自查（离线门禁 + 实机），未派审查席。

## 2. 资产

- 源 blend 经 `prepare_karin_variant.py` 转成构建约定，再走玩家 Mod 的同一条流水线（[构建流水线](../BUILD_PIPELINE.md) §8）；
  `build_karin_body.py --male-joints` 在女性 192 骨之外加 4 根男专有骨 `L/R_Armor_Shoulder(Offset)`（不加权，挂锁骨，
  位于本骨架 `X_Arm_Upper` 处，取男体静止旋转）。picodra / original profile 不开此项，输出逐字节不变。
- 资源路径 `Character/_karin_party/<v>/<v>_body.{mesh,mdf2,chain}`，三个模型合成一个 PAK（57 条）。
- 离线门禁 `party_gates.py`（全部通过才打包）：加权骨 ≤ 256；192 个原生骨名按原生顺序在前 + 4 根男专有骨；`meshinfo` 回读骨数与构建报告一致；
  每个 LOD 槽都写（2 个 LOD，子网格与 LOD0 相同）；可见组连续 0..N−1、N ≤ 16；MDF 引用的贴图都在、能回读、≤ 4096；
  chain 回读，并对**女、男两套 clsp** 做静止碰撞检查；Blender 静止姿势前后预览图。
- 链计划 `karin_party_chains.py`：从怪物猎人荒野项目移植分类规则（已在那边与用户实机调过）。发 / 耳 / 尾 = P 表，刘海 / 蝴蝶结 = F，
  裙 / 外套 = O 的外倾圆锥只碰大腿，袖子 = sleeve；静止时已在某个胶囊里的组去掉该胶囊位。与荒野的有意差异：嵌套组不模拟、随父链刚性运动。
  链计划不模拟的次级骨每帧回位、相对父骨不动，把它的权重并到父骨不改变变形——Karin Y 靠这一步压到 256 加权骨以内。

| 模型（`case-derived`） | 可见组 | 加权骨 | 总骨 | 链组 / 节点 | 顶点 |
| --- | --- | --- | --- | --- | --- |
| Karin Y | 9 | 250 | 487 | 64 / 231 | 48.7 万 |
| Unending Flame | 7 | 180 | 350 | 24 / 120 | 35.3 万 |
| Riptide | 11 | 190 | 380 | 30 / 136 | 30.2 万 |

简化：Karin Y 去掉左手苦无、纱衣做成不透明；Riptide 的透明塑料做成不透明（取 alpha 0 下的设计色）；贴图 2048；两个 LOD 用同一几何（原生身体 2.3 万顶点）。

## 3. 物理：继承 PicodraTech 的表，用实测否决「长链要更大阻尼」

- 变体 V = `dict(P_TABLE, …)` / `dict(P_RAMPS, …)`：PicodraTech 的 P 表一变，随从只需重建 chain、升补丁版本。
- 随从的链更长：双马尾 10 节约 1.2 m，尾巴 7 节 0.64–0.93 m 挂 Hip，侧发 4 节。v0.1.1 时用 PicodraTech 会话的玩具模型比较过
  （玩具模型的预测力随后被 v1.5.0 实机否决，见 [chain 物理](../CHAIN_PHYSICS.md) §7.1），这些数字不再作数。
- v1.6.0 的表出来时有一个预测：随从链更长，低阻尼下末端摆幅更大，damping 可能要 0.03 左右。v0.1.2 实测（`case-derived`）：

  | 双马尾 damping（Karin Y 放在玩家槽位，双马尾 1.25 m，在线切换） | 跑动段每节摆动 sd | 末端上甩 | 判断 |
  | --- | --- | --- | --- |
  | 0.015 | — | 约 0.6 m | 甩飞 |
  | **0.02**（= PicodraTech v1.6.0） | 7.5–11.4° | 0.15–0.29 m | 与 PicodraTech v1.6.0（10–12°、0.20–0.25 m）相当，采用 |
  | 0.03 / 0.04 | 下半段 2–6° | — | 又变僵 |

  → `rejected`：「链更长就要更大的阻尼」。在这个量级上，长链照用 0.02。
- 试验台用玩家槽位而不用随从本身：随从在战斗警戒时不跟随，跑动路线不可控。
- 最小复现：模型放到玩家槽位，开发控制台里对双马尾组 `set_DampingRate(x)`（传浮点），同一路线往返跑、逐帧录关节转角（[开发工具](../DEV_TOOLING.md) §3.1）。
- 未做：Flame / Riptide 的尾巴手感；随从没有运动跟随（[chain 物理](../CHAIN_PHYSICS.md) §9 只在两个玩家 Mod 里）；随从尾巴只有 7 节，没有细分。

## 4. 随从间歇「光身体」：定位方法

症状：随从（模型身体）间歇只画出皮肤组，头发、衣服（组 2–6）都不见，武器和提灯正常。远处更容易看到，近处同样出现（12 张连拍里 2 张）。
强制 LOD（`LODProcessor.setFixLodLevel`）对各 section 的档位不起作用，所以与 LOD 无关。

1. 逐帧记录：在 LateUpdateBehavior 前和 BeginRendering 前各读一次 `getPartsEnable(2)`，同时记 PartSwapper 的 `_UpdateStatusOfSwapObjects`。
   两者一一对应：游戏每隔几秒重新评估一次装备（每次约 120 帧），这期间每帧都是光身体。
2. 逐个 hook PartSwapper 的方法，比较调用前后的 parts：关掉 parts 的是
   `lateUpdate → updateStatusOfSwapObjects → applyStatusOfEquipments → updateStatusOfBody`（LateUpdateBehavior，晚于每 5 帧一次的维护）。
   原生身体在这里只保留基础组和指甲组，模型的头发和衣服在游戏看来就属于「被装备遮住的部分」。
3. `via.render.Mesh.setPartsEnable` 上的 `sdk.hook` 抓不到这次写入（同一时段对其他 mesh 每秒约 4.5 万次调用都抓到了）——这次写入不走这个入口。
4. 修复：`PartSwapper.updateStatusOfBody` post-hook，先按「模型身体的 PartSwapper」地址表过滤，再确认身体网格属于模型，把 parts 0..15 打开。

结论级别：机理 `build-sensitive`（26256634 实测）；修复 `runtime-load-pass`（Flame 主随从近处 40 s / 169 帧状态更新、约 12 m 外 25 s / 130 帧，均 0 帧光身体，8 张 4K 截图完整）。
同期玩家（Original v1.0.1）没有出现状态更新窗口；玩家 Mod 是否会遇到同类现象未观察（`hypothesis`：遇到时同样处理）。

## 5. 实测中的事故与操作要点

- 在开发控制台直接调 `PartSwapper.requestSwapForRebindingImpl()` → `UpperBodyTransformer.applyHandIK` 崩溃（与运行时换身体的 joint 缓存崩溃同类）。
  `requestSwap(7)` 不会重建身体。**身体重建只能靠读档**。
- 测试点附近有敌人，来回跑时玩家阵亡；阵亡界面「从自动保存重新开始」会写自动存档。走动中又触发过一次自动存档（可能是升级），
  自动存档对被改，手动档未变。测前、自动存档后、测后三个版本都备份了，用户决定不还原。后来的 LOD 测试中又自动存档一次，同样备份。
  → 「只读档、不存档」挡不住自动存档，见 [验证与发布](../VALIDATION_AND_RELEASE.md) §6。
- 野外随从会主动上前搭话，菜单默认停在「雇佣」：先 F 推进到菜单，再把光标移到「放弃」（第 4 项）后 F；注入的右键「取消」无效。不要在随从旁边按 F。
- 随从指令键 1 = Go、2 = Come、3 = Help、4 = Wait。让随从 Wait，再用 `approach.py` 后退，可以把她放在镜头前 12–20 m（远距离测试用）。
- 每个模型角色带 2 个 `MaterialBakerObject`（DrawDefault 开，输出到 31，Original 玩家也有）；关掉它们的 DrawDefault 前后 4K 平均帧时间都是 11.8 ms，保持不动。

## 6. 未观察 / 未完成

- 雇佣随从 1 / 2（存档里没有）；召唤、遣散后的槽位顺序变化。
- 男性、兽人**随从**的外观（男体只在人类 NPC 上走通，兽人只在标题画面 NPC 上走通了构建）。
- 性能：Karin Y 约 49 万顶点、LOD1 = LOD0，三个随从同时替换时的帧率未测。
- 过场里随从的替身：离线扫描显示主随从的替身出现在 9 处，Party 没有处理（玩家替身见 [运行时注入](../RUNTIME_INJECTION.md) §9）。
- 用户对外观和手感的反馈。
