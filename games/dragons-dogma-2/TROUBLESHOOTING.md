# 排障手册

先看崩溃栈里的 `app.*` 类名或 `DD2.exe + 0x…` 偏移（RVA，可直接反汇编，见 [开发工具](DEV_TOOLING.md) §4）。

## 1. 崩溃（除标「社区报告」的行外均为本项目实测）

| 现象（崩溃栈 / 症状） | 原因 | 处理 |
| --- | --- | --- |
| 对话手势时 `app.UpperBodyTransformer.HandParentInfoHolder.initDataToApplyHandIK` | `setMesh` 总会重建 joint 表并释放旧 `via.Joint`；游戏脚本缓存了约 150 个 joint 引用 | 不在活角色上换身体（[运行时注入](RUNTIME_INJECTION.md) §2）；必须换时按名记录、换后重绑 |
| `app.PropsJointPosAdjuster.updateJointPos`（RIP 相同的两次） | 它的 `Info` 是 `List<ScaleInfo>`，**元素是结构体**，`get_Item` 返回副本，重绑写到了副本上；是否崩取决于那块内存是否被复用 | 结构体元素写回 `set_Item` 并读回核对（旧结论「进容器会崩」是误判） |
| 暗病：`SlamHandCtrl` / `HumanHandMotionCtrl` 的 `via.Joint[]` 一直失效 | `Array.SetValue` 不写入却返回成功 | 数组用 `arr[i] = j` 并读回 |
| 暗病：UBT 手臂 / 颈部列表每次换身体多一份（3 → 36） | `setupJoints` / `onJointConstructed` 都是追加 | 先清空再建 |
| 暗病：箭矢显示、视觉标记、头顶 UI、草地传感器的 joint 一直失效 | 只扫了根 GO 的组件 | 扫全部子孙 GO 的组件 |
| `app.BodyDetailEditor.bakingProcessing` | 皮肤烘焙途中换身体 | 等烘焙空闲；网格带原生材质名兼容桩 |
| 换身体后几毫秒～十几秒，工作线程 access violation（栈只有作业分发 + 引擎数学代码，符号是就近的无关方法名） | 引擎侧仍持有旧 joint / 网格：在 UpdateBehavior 里换、角色还在异步 setup 时换、chain 与 `SharedSkeleton` 仍绑旧 joint | 缓解：只在 UpdateScene 换、新目标等 8 s 且引擎就绪、断开再重建。根治：改走构建时注入 |
| 关闭替换后 7 ms 崩溃，日志「unresolved joints: root, Hip, …」 | 用游戏原 holder 换回，资源已不驻留 → 新 joint 表为空 | 按路径钉住原件 |
| 「Reset scripts」时 `setMesh` 内 access violation | 原件不驻留，且 `on_script_reset` 不在游戏更新时序里 | 重置回调里不改游戏，交接给新实例 |
| `create_resource` 后立刻用就崩 | 资源未加载完 | 预加载，按时间等 5 s |
| 构建时注入后 `MaterialBakerController.setupClusterSettings` / `build` 内崩溃（多为无栈硬崩） | 皮肤烘焙器处理不了自定义网格 | 烘焙状态机改道到 FinishingProcess |
| 只跳过 `build` → `bakingProcessing+0x447` 崩溃 | 下一状态读 `build` 才创建的 `<BodyBakedResourceID>` | 状态改到 FinishingProcess |
| pre-hook 判断「状态 == MaterialBake」从不命中，`build` 照跑并崩 | 一次调用里状态 4→5→6 连续执行 | 同时按 baker 登记跳过 `build` |
| 下一次构建时 `add_ref` 报「not a managed object」 | 对注入用的 holder 调了 `release()`，被释放 | 不对它 add_ref / release，post-hook 把字段放回原值 |
| 模组网格 + 原版 GPU Cloth → 崩溃或顶点炸成「纸团」；头盔 Wrap Deformer 炸网格 | 社区报告（本项目未复现） | 隐藏全部装备（掩码 8191）；身体上不挂原版 cloth |
| 缺 LOD 槽 → 崩溃 | 社区报告 | 每个 LOD 槽都写几何 |
| 「can't create a GPU buffer」 | TU3.2 mesh 头部 +72 没写 shape-key buffer 大小 | 写入 |
| 退出游戏时崩溃 / 卡住 | REFramework 01424 上游问题 | 无害；强杀时连 `CrashReport.exe` 一起杀 |
| 两次 REFramework 异常处理递归崩溃（ntdll AV，栈在 dinput8） | 未定位，未见与 Mod 相关 | 记录，继续观察 |
| 在开发控制台调 `PartSwapper.requestSwapForRebindingImpl()` → `app.UpperBodyTransformer.applyHandIK` 崩溃（build 26256634） | 与第一行同类：活角色上的重绑请求让缓存的 joint 失效 | 不要调用；`requestSwap(7)` 也不会重建身体，重建只能靠读档 |
| 直接 `instantiate` 替身预制体（`CutSceneHumanClone` / `TalkEventHumanClone`）再 `requestBuild`，约 1 s 后崩在 `app.MaterialInterpolationBrainwash.addToList` ← `MaterialInterpolation.registToManager` | 缺 `TalkEventManager.registerClonePrefab(prefab, MaterialInterpolationUserData)`；关掉 Mod 也崩，与 Mod 无关 | 用 `app.TalkEventManager` 的替身接口生成（[运行时注入](RUNTIME_INJECTION.md) §9） |

## 2. 非崩溃症状

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 启动后窗口全黑，日志每 11 s「Unhooking/Hooking D3D12」 | hook 了 `BodyEditorRoot.bind/postBind/unbind`（地址相距 0x20 的极小 / 折叠函数） | 不 hook 极小方法 |
| 上身、手臂、头被压扁约一半（v1.2 首版，用户发现） | 游戏把存档捏人体型连乘进 base 位姿 | Karin 身体上清空 `_ApplyEditScales` |
| Karin 只显示一部分 | 身体 Mesh 默认只开 group 0 | `setPartsEnable(1..7, true)` |
| 头发 / 装备 / 原头部叠在 Karin 身上 | 隐藏掩码被游戏改回 | hook `set_HideSwapObjects` 强制 8191；头部 `set_Enabled(false)` |
| 链朝上飞 | `angleLimitDirection` 是单位四元数，或 `K_*` 骨 +X 不指向子骨 | [chain 物理](CHAIN_PHYSICS.md) §2 |
| 尾巴下垂或水平杵着、双马尾不摆、耳机线回正慢又意外下垂（Original 早期版本；PicodraTech v1.3.0 及以前） | `K_*` 骨没有逐帧回位，链没有静止形状（弹簧目标 = 上一帧结果） | 打开 `CHAIN_REST_POSE`，再按 [chain 物理](CHAIN_PHYSICS.md) §3、§7 整表重调 |
| 裙摆翘太高 | 原生髋 / 脊椎胶囊包在裙根周围 | 裙组只碰大腿 `clspFlags1 = V15, V16` |
| 走路时裙片翻进身体（露腹部、内裤、大腿根） | 模板 75° 椭圆角度限制 + 腹部无碰撞 | 角度限制改窄，阻尼 / 弹簧无效 |
| 收窄后大腿从两片裙之间穿出 | 对称锥向外也被限住，大腿推不动裙摆 | 外倾锥（向内窄、向外宽） |
| 在线调参「全部倍率 = 1」后物理消失 | Lua 整数 `1` 传给 float setter，读回约 0 | 传 `1.0` |
| 表情卡住 | 原生头部失效后没有归零 | 失效即归零，3 s 后重收集 |
| 游戏内 Karin 贴图全是棋盘格（`--native-compat` 实验） | 贴图未驻留，原因未查 | 实验弃用 |
| 近距离镜头下猫耳和光环占满画面 | 模型尺寸 | 不是错误 |
| 某些技能让自定义网格不可见（社区报告） | 未实测 | 遇到时记录场景 |
| 随从（模型身体）间歇只剩皮肤：头发、衣服不见，武器和提灯正常；远处更容易看到，近处也有 | PartSwapper 每隔几秒重新评估装备约 2 s，期间 `updateStatusOfBody` 每帧在 LateUpdateBehavior 把 parts 设成只开基础组，晚于维护 | `updateStatusOfBody` post-hook 重开 parts；hook `setPartsEnable` 抓不到这次写入（[运行时注入](RUNTIME_INJECTION.md) §8） |
| 读档后随从 Mod 的玩家槽位不生效 | 读档时玩家最先构建，`get_ManualPlayer()` 还是 nil，被「标题画面不递出」的守卫挡住 | 按对象名 `ch000000_00` 放行 |
| 只换材质的 NPC 构建把模型材质放到了原生网格上（风险，设计时规避） | 部分 NPC 构建只换材质，网格 / 材质 hand-over 先后不固定 | 材质只在同一决定里网格已换成模型后才递出 |
| 部分全屏过场 / 对话事件里仍是原角色（v1.7.0 及以前） | 过场用玩家的替身（`app.CloneBuilder` 对象），对象名不是 `ch000000_00` | 按替身上的角色 ID 识别并维护（[运行时注入](RUNTIME_INJECTION.md) §9）；仍有漏网时看日志 `copy ... keeps its look` |
| 开了自发光后整套衣服都亮（v1.7.0） | 发光范围来自 `EquiipmentVfxMap` 的 A，默认贴图 Null_VfxCommon 的 A = 1；MaskMap 与发光无关 | 发光材质挂自己的 EVFX 贴图（A = 蒙版）（[技术合同](TECHNICAL_CONTRACTS.md) §5.1） |
| 尾巴一整块、头发重或硬（PicodraTech v1.4.0 / v1.5.0） | v1.4.0：双马尾根部角度锥太窄、回位后 spring 相对重力太强；v1.5.0：damping 提到 0.08 | 双马尾每节 1.57；双马尾 / 尾巴 spring 0.005–0.01、damping 0.02–0.03（[chain 物理](CHAIN_PHYSICS.md) §7） |
| 尾巴最后一节一直是硬的 | 链只能摆有下一个节点的骨，源模型最后一节没有末端点 | 加不加权的末端骨（[chain 物理](CHAIN_PHYSICS.md) §8） |
| 尾巴细分后 20–42 % 的帧顶在角度上限 | 每节锥角按「每节减半」收得太狠 | 放宽到 min(0.9+0.12·i, 1.2) |
| 跑动时尾巴是一根直棍，原地扭身时才柔软（v1.7.1） | DD2 的链每帧松弛到输入姿势，不响应世界运动；跑动时尾巴只随骨盆动画整根摆 | 脚本在输入姿势上做运动跟随（[chain 物理](CHAIN_PHYSICS.md) §9） |
| 截图截到了另一个 RE Engine 游戏 / 按键发错窗口 | 窗口类都是 `via`，按类名取了第一个 | 按标题含 `Dragon` 找窗口（[开发工具](DEV_TOOLING.md) §5.1） |
| 激活窗口 / 按住键的 AHK 脚本挂起 | 用了上次启动时的窗口句柄 | 每次重启游戏后刷新句柄 |
| 旧自动化脚本在本机 4K 窗口里点错、在暂停菜单里盲按 F | 坐标和模板是按 1280×720 量的 | 改用 4K 版本的脚本（[开发工具](DEV_TOOLING.md) §5.1） |
| 强制 LOD（`LODProcessor.setFixLodLevel`）没有效果 | 对各 section 的档位不起作用（原因未查） | 测距离相关的问题别靠它 |

## 3. 已被证伪的捷径

- 「同骨架的网格 `setMesh` 不会重建 joint」——会，原版男女互换也崩。
- 「进容器重绑会崩」——是结构体副本问题，写回即可。
- 「只跳过 `build` 就能绕开皮肤烘焙」——下一状态读空数组崩。
- 「改 `_JointEditValueDict` 就能去掉体型」——值在 `applyEdit` 内已被消费。
- 「调低阻尼 / 加大弹簧能把裙片拉出身体」——实测无效。
- 「hook `via.render.Mesh.setMesh` 改参数」——拿到的是 native 资源指针，塞托管 holder 得到空网格。
- 「REFramework LooseFileLoader 加载散装文件」——TU3.2 之后无效，只能走 `pak_mods`。
- 「hook `via.render.Mesh.setPartsEnable` 就能拦住游戏关掉 parts」——`updateStatusOfBody` 的写入不走这个入口。
- 「`PartSwapper.requestSwap(7)` 能在运行时重建身体」——不会；`requestSwapForRebindingImpl()` 则直接崩溃。
- 「直接实例化替身预制体就能测过场替身」——缺注册步骤必崩，与 Mod 无关。
- 「发光范围由 MaskMap 决定」——由 `EquiipmentVfxMap` 的 A 决定。
- 「照搬荒野 / 鬼武者的阻尼和弹簧量级，并用玩具模型验证」——v1.5.0 实机方向相反。
- 「更长的链要更大的阻尼」——随从实测 0.03 / 0.04 又变僵，照用 0.02。
- 「调 chain setting（阻尼、重力方向、冲击吸收、外力系数……）能让链在跑动时后飘」——扫过的字段都不行，链每帧松弛到输入姿势。
