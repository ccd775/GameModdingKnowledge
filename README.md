如果你觉得内容有帮助，可以前往https://ifdian.net/a/ccd775 赞助我以获得贴贴！
# Game Modding Shared Knowledge

供人和 agent 接续长线 Mod 项目的知识库与便携工具包。它包含三十六款游戏的实际项目方法、成功与失败记录（其中二十七款附便携工具包）、19 个原项目迁移脚本、MK1 参数化工具、对马岛 / 西之绝境 / 战神5 构建器、浪人崛起的 KT 引擎格式工具、龙之信条2 的 DD2Tool 与 REFramework 注入脚本、师父的 UE 4.26 编辑器插件与 Blender 构建器、幻兽帕鲁的 UE 5.1 编辑器插件与 KawaiiPhysics 离线模拟器、漫威蜘蛛侠2 的 i30 格式读写与安装器、往日不再的 UE 4.11 烘焙动画蓝图插节点与面部权重求解工具、巫师3 次世代版的 bundle / metadata.store 读写与 dyng / mimic 生成器、刺客信条：奥德赛的 forge v28 原地安装器与 Reflex3 物理骨架生成器、刺客信条：大革命的内嵌副本扫描与附加骨架物理生成器、刺客信条：枭雄的双主角构建链与按内容比对、自带 Python 的安装包、霍格沃茨之遗的更新后网格补丁（HLMeshProbe）与动画蓝图生成插件、死亡搁浅2 的 Decima 流图 / 链接表读写与按组核对的发行安装器、影之刃零的 UE 5.7 Chaos 布料 / CopyPose 动画蓝图插件与 usmap 修正、仁王3 的资源表注入器、NUNO type-4 骨链写入与 G1T v0066 编解码、仁王2 的 3DMigoto 绘制替换构建器（合并骨骼调色板、弹簧链计算着色器）与存档换装器、王国之泪的 TotkMdl（无界面驱动 Switch Toolbox）构建链与存档发装备工具、恋活的整角色构建器（按源模型左右约束搬权重、身体遮罩、lilToon 裁到 32 张贴图）与 CharaStudio 控制插件和公共运行工具；不需要注册 Skill。

## 从这里开始

1. 阅读 [PLAYBOOK.md](PLAYBOOK.md)，选择当前项目需要的阶段。
2. 打开相应 [便携工具说明](portable-kits/README.md)，用脚本的 --help 确认参数。
3. 创建独立项目，记录当前 build、源模型、工具和候选。暂停时保存下一步与证据。
4. 按当前游戏资源适配角色专属构建脚本；离线检查和实机验收分别记录。

| 游戏 | 知识入口 | 已验证历史范围 |
| --- | --- | --- |
| 真人快打1 | [MK1](games/mortal-kombat-1/README.md) | 多角色可见效果验收、骨架/骨盆/材质与 IoStore 排障；2026-11 起 VRM 弹簧链物理 + 54 个表情 morph 翻新（Karin Original 李梅 1.0.0 经用户实机验收；T1000 改走原生槽名、柯南的剑恢复只有 agent 实机查看，用户未签收）；从零构建 Ichel→Nitara v4、Karin Wasakura→Kitana v2 已安装，离线门禁通过，修复版待实机复看（两源只限私人使用，只记方法）；未宣称全动作通过；联网前须卸载 mod，从未带 mod 联网测试 |
| 龙之信条2 | [Dragon's Dogma 2](games/dragons-dogma-2/README.md) | Karin PicodraTech v1.7.2 / Karin Original v1.0.3 替换玩家角色 + Karin Party v0.1.2 随从按槽位替换（不限性别 / 种族）（build 26256634 + DLC）：不改原生文件，REFramework Lua 在游戏构建身体时递入网格 / 材质 / chain，皮肤烘焙改道、体型表清空、骨驱动表情；同一注入推广到随从 / NPC 与过场里玩家的替身；实测 DD2 chain 阻尼主导软硬、链不响应世界运动 → 脚本运动跟随；自发光范围来自 EquiipmentVfxMap 的 A 通道。用户确认：Original 裙摆外倾锥、PicodraTech v1.7.1 的发光范围与过场替身（段落未记录）；物理 v1.4.0 / v1.5.0 被用户否决后 v1.6.0 经本机实测重调；运动跟随与 Party（主随从、菜单、头像、光身体修复）为 agent 实测，用户手感未签收；剧情过场逐段 / 攀爬 / 死亡未测，玩家 Mod 只替换女性人类，雇佣 / 男性 / 兽人随从未测 |
| 鬼武者：新生 | [Onimusha WotS](games/onimusha-way-of-the-sword/README.md) | Karin→宫本武藏 v1.11.0：几何与 chain2 v17 次级物理均由用户实机确认；女漂泊者（校服）v0.1.0：改写动画骨架 fbxskel 的平移以保留她自己的比例（跨作方法见 [RE Engine 骨架比例](references/RE_ENGINE_SKELETON_PROPORTIONS.md)），全身自发光、金色呼吸印记与发光眼睛（私有母材质），普通形态的待机与跑步由 agent 本机实机，合掌时两手交错（用户截图）；Ramune（SilkKitsune 和服 / VRM）v0.1.0–v0.1.2：自写编解码器把源表情写进原生 FACS blend shape 通道（带该段的脸须 ≥ 3 个 LOD，否则整张纯黑），LilToonRE 私有母材质按游戏请求的 `.mmtr.260605155` 原位打补丁，屏蔽穿模的原生御守，普通形态由 agent 本机实机，VRM v0.1.2 的发光强度由用户实机认可；末节指骨修复与自身骨架版只做了离线验证；鬼形态、战斗、过场未测；仅散装文件路线可用（REFramework nightly 01470 默认关闭散装加载） |
| 怪物猎人：荒野 | [MHWs](games/monster-hunter-wilds/README.md) | Karin_Original→女装备 ch03_060_000 r6（BoneSystem 独立骨骼）：武器挂点、野外地图、裙摆碰撞与哑光材质经用户验收；依赖新版 REFramework 散装贴图加载；表情未单独签收。WatchCat / PicodraTech PT / SSF 的 lilToon 材质层（私有母材质 DXIL 补丁）：旧 build 24705561 上 v1 和 WatchCat v2 加载确认，SSF v1 在存档选择界面看到流光（都没进存档）；2026-12-05 的更新（build 26623353）重建了原版母材质，旧包只剩脸，为新 build 重建的 v3 / SSF v2 未实机 |
| 地平线：西之绝境 | [Horizon Forbidden West](games/horizon-forbidden-west/README.md) | Karin_Original 替换贝塔 1.1.0（经 Mod Manager 角色切换扮演）：过场动画中的手指修复经用户确认；面部绑到 719 面部骨（照片模式表情可用，不眨眼）；裙摆、双马尾、尾巴借用 Beta 的 PBD 粒子摆动，经用户认可（2026-10-24）；身体只换 LOD0 |
| 战神：诸神黄昏 | [God of War Ragnarök](games/god-of-war-ragnarok/README.md) | Karin_Original 替换奎托斯与同伴芙蕾雅：外观与行走由 agent 实机自测；用户实机看过芙蕾雅并反馈膝盖穿模，已修正共享源模型（烘焙 `kisekae_Knee`）后重建，修复版用户未单独确认；无次级物理与表情 |
| 对马岛之魂 导演剪辑版 | [Ghost of Tsushima](games/ghost-of-tsushima/README.md) | Karin 替换忠赖的铠甲：PicodraTech 第四构建经用户实机验收；Karin_Original 经用户认可（未指明版本，当时发布为 v4）（均为 2026-09-30，场景未逐项列出）；只替换 LOD0，无次级物理 |
| 鬼泣5 | [DMC5](games/devil-may-cry-5/README.md) | KarinPT→V：标题画面经用户确认；Karin_Original→Nero / Dante / V 三包 v1.2：Nero / Dante 实战经用户验收（含裙摆碰撞修复），V 实战与过场经用户确认（含过场拉伸修复）；Nero / Dante 的过场修补、魔人形态、立绘未检查 |
| 真三国无双 起源 | [DW Origins](games/dynasty-warriors-origins/README.md) | Karin PicodraTech→鸾翼将装：修复接缝/外套脏/翻领发糊（源模型重烘焙、UV 切开重排）经用户实机验收，脸部"可接受"；Karin_Original→鸾翼将装 v20261002a：从 FBX 构建、复用同网格的脸、按原版辅助骨分布迁移权重，仅由 agent 读档在旅馆/装备界面截图验证，用户未验收；无次级物理 |
| 浪人崛起 | [Rise of the Ronin](games/rise-of-the-ronin/README.md) | Karin_Picodra：头发 / 脸 / 下身材质 / 背标 / 上衣 UV / 手指动画逐项经用户验收（20260908f 为基线）；20261004a 的腿部分段权重、13 张共用贴图恢复（NPC 发白）与下身 SHADING 仅离线检查；Karin_Original 从 FBX 构建，两种头部变体由 agent 实机自测；伊切尔 20261222e 的血迹、表情、头发 / 猫耳物理经实机认可（专题 BLOOD_FACE_PHYSICS）；室内绑腿未解决 |
| 剑星 | [Stellar Blade](games/stellar-blade/README.md) | Karin_Original→EVE 初始服装 `CH_P_EVE_09` v1.0：从 VRM 完整构建（UE 4.26 SB 分支，IoStore）；后处理 AnimBP 由编辑器插件无界面生成（ControlRig、运行时改腿长、28 个 KawaiiPhysics，物理链借用游戏骨架配件链）；比例、材质、物理与裙摆穿模修复经用户实机验收；表情未在游戏里检查，服装变体未替换 |
| 杀手暗杀世界 | [Hitman WOA](games/hitman-world-of-assassination/README.md) | Karin Signature Suit 0.1.0：Dartmoor 关卡里站立、前进、蹲伏、拔枪瞄准都能运行（验证流程记录，没有用户验收记录）；长发没有二级物理，翻越、ragdoll、跨地图 LOD 未测 |
| 看门狗 | [Watch Dogs](games/watch-dogs/README.md) | Karin 默认服装 1.3.0；2026-10-03 起用纯 Python 直接写 XBG，不再需要 ZModeler（1.4 / 1.5、Karin_Original 0.1.2 经用户实机认可）；链与大衣布料物理、Windy City II 兼容（私有头部材质）经用户实机验收；面部表情第一轮实机只确认嘴会动，眨眼和视线的修正版未实机。附通用 VRM 构建器 |
| 刺客信条黑旗记忆重置 | [Black Flag Resynced](games/assassins-creed-black-flag/README.md) | Karin 替换 Duncan 服装：1.0 起独立 patch，1.6.1 只关掉服装里的原生口腔开关，经用户实机确认（2026-09-06）；全动作、全地图没有逐项测 |
| 生化危机4重制版 | [RE4R](games/resident-evil-4-remake/README.md) | 十三个 Karin 案例（Ashley、Luis、商人、Ada、Krauser、Leon），多数经用户实机验收，范围在各案例里写明；原生受击血迹和 lilToon 材质层（私有母材质 DXIL 补丁）实机确认；2026-12 的骨架重定向推广只做了离线 |
| 求生之路2 | [L4D2](games/left-4-dead-2/README.md) | 五个案例：Karin PT→Rochelle、Cloth04→Zoey、Karin Y→Witch / Bride、Nyako→Hunter 经用户实机验收；Riptide→Louis v1.3 离线通过，等待复测；2026-12 起只做 L4N NekoToon 版：WatchCat→Zoey 经用户认可，第二批 12 个替换 v0.2 待用户验收 |
| 绝地潜兵2 | [HD2](games/helldivers-2/README.md) | 八个案例：lilToon+血迹（原生动态 splat 权重写进声明了同名变量的 lilToon 材质，血迹经用户实机确认，虫液待复测）；三个手工 PB Mod 不动几何升级成三种材质、UnendingFlame 用 TOC 克隆从 CPR-80 换到 BFM-220（离线通过，未实机）；非 IAS 窄肩做法（摆角色自己的锁骨和上臂，取代冰箱肩，agent 实机目测一次）；SR-24 的 V19 / V23、SSF→FS-37 v4、DR03 v2 颜色经用户实机确认；Armor LUT splat 多数分支未实机。附 IAS 2.x 社区工具链指引 |
| PRAGMATA | [Pragmata](games/pragmata/README.md) | Karin_Original→Hugh、Karin_kipfel→Diana v0.3.0：从源模型完整构建（refskel / 原生 rest 两条骨架路线、Env_Emissive 材质、从零插入 chain2 与 prefab 组件、裙摆碰撞体与节点胶囊）经用户验收；另为 Gamer JP 的两个替换 mod 加装物理（phys3 用户认可）；无表情，GPU 发丝与其它服装未覆盖 |
| 师父 | [Sifu](games/sifu/README.md) | Karin_Original→女主默认服装 v6：从 VRM 构建（W 骨架、游戏面部姿势资产驱动表情、眼球转动）、后处理动画蓝图里的 RigidBody 骨链、NvCloth 裙摆（插件补上 backstop）；裙摆按用户实机反馈改了五轮后「基本好了」；另外四个 Karin 模型（两套 PicodraTech、Umbrella、Y）v1 只做了离线检查，未进游戏；对话口型、过场、第 2/3 套服装未测 |
| 幻兽帕鲁 | [Palworld](games/palworld/README.md) | Karin_Original→女性玩家默认服装 r4：从 VRM 构建（Karin 自己的比例、11 个面部形变、隐藏发型），服装层动画蓝图里 7 个 KawaiiPhysics 节点；加载、物理运行、眨眼经用户实机确认；r3 手感偏硬、跑动时大腿穿出裙片，r4 用 KawaiiPhysics 1.17.1 的离线移植在游戏跑步动画上复现后重调，手感待用户判断；其余表情、游泳 / 滑翔 / 战斗中的裙摆未测 |
| 漫威蜘蛛侠2 | [Marvel's Spider-Man 2](games/marvels-spider-man-2/README.md) | Karin_Original→Peter / Miles 全部 108 个战衣与便装模型（v1：一次拟合按骨架签名批量写入、面部骨骼表情、裙子权重、头比例 1.45，用户实机验收）；v2：逆向 AnimDynamics 每帧门控后，把弹簧物理挂到带面罩战衣共用的头 actor 上（NeverCull、关节包围球、HeadManager 补胯部关节），91 套带面罩战衣经用户抽查确认；便装与 young 无物理，拍照模式 / 过场 / boss 战未逐项测 |
| 往日不再 | [Days Gone](games/days-gone/README.md) | Karin_Original→迪肯 t31（`days_gone_classic` 分支，Bend 改版 UE 4.11）：全部几何放进头部网格，往游戏的烘焙动画蓝图里插入 91 个逐骨 AnimDynamics 弹簧与 10 个 CopyBone；表情蒙到迪肯的 280 个面部关节，眨眼用网格专用放大骨，对话口型按 17 个口型逐顶点解权重；物理、眨眼、口型、头发幅度各经用户实机确认；照片模式右侧双马尾会被拉伸（未修），过场、骑车与其它服装未逐项测 |
| 巫师3 次世代版 | [The Witcher 3](games/the-witcher-3/README.md) | Karin_Original→杰洛特 v0.4.3（5.01，DX12）：不改脚本，覆盖全部 817 个杰洛特物品模板，发型物品承载整个 Karin 网格和 dyng 次级物理，头部物品带从形状键解出的 Karin 自己的表情骨架；dyng 靠挂锚点、滚转规则、刚性形状链接和头部碰撞代理保形，双马尾 / 侧发停下后的形状和跑动不穿脸经用户实机确认（「看起来好了」）；v0.4.4 修走动时髋侧穿出裙子，离线通过、待用户实测；骑马、HairWorks、游戏内 NPC 对话未测 |
| 刺客信条：奥德赛 | [AC Odyssey](games/assassins-creed-odyssey/README.md) | Karin_Original→卡珊德拉 v8（Ubisoft Connect v1.5.6）：不论装备的整角色替换（VisualMaster 去掉装备列，头部 / 头发表去掉脸和发型，Karin 的 LOD0 / LOD1 原地顶替卡珊德拉专属的身体 LOD，`ACD_Tex1` 材质），原地追加安装到 patch_01、SharedGroup 和 DLC forge 里的每一份副本；次级物理放进重建的头发物理骨架（Reflex3 type 21 记录），下颌 / 眼睑 / 虹膜用绑定偏移杠杆蒙到卡珊德拉的头部骨架；模型与材质、双马尾物理、v8 的眼睑（低增益、常态稳定）经用户实机确认，眨眼按测量换算预计只闭约 20–35 %。2026-12 加了 lilToon 层：LOD0 里内嵌 `ACD_Tex1` 的私有模板副本，12 个 G-buffer 像素着色器（玩家走 instanced 排列）换成自写 HLSL，每个 Unity 材质一类参数；着色器读不到曝光，发光拆成受光色相 + 在暗墓里扫描选出的极小无光照份额。Karin_PicodraTech v3、Karin_WatchCat v1.1、Karin_UnendingFlame v1 经 agent 在测试机上看过加载、外观和物理（未调），UnendingFlame v1.1 只做了离线核对，用户尚未评价这几个交付版 |
| 刺客信条：大革命 | [AC Unity](games/assassins-creed-unity/README.md) | Karin_Original→亚诺 v7（Steam build 21970519）：不论装备的整角色替换（装备表去掉全部可视列、身体也去掉，Karin 的 LOD0–3 原地顶替亚诺头部容器里的 LOD，武器模板材质）；同一批表对象内嵌在 189 个数据文件里，每一份按自己的版本改，原地追加安装到 21 个 forge；次级物理是新的附加骨架（BallJoint 没有弹簧，用从原版统计出的锥偏移约定做重力补偿），裙片经 CommonData 与大腿胶囊碰撞；模型与材质由 agent 本机实机确认，物理保形与摆动、跑动时裙子与大腿的碰撞经用户实机确认（「v7 可以了」）；表情未单独评价，菜单模型、旧时代服装、过场、DLC 亡者之王自己的亚诺表未测或未处理 |
| 刺客信条：枭雄 | [AC Syndicate](games/assassins-creed-syndicate/README.md) | Karin_Original→雅各布 + 伊薇 v5：不论装备的两主角整体替换（20 张装备 / 头部表去掉可视列，Karin 的 LOD0–3 原地顶替两人的头部 LOD，武器模板材质），表和头部 LOD 内嵌在 38 个数据文件的 318 份副本里、每一份按自己的版本改；骨没有名字，按 CRC32 还原；新的附加骨架挂在头部表的头发单元格上，双马尾隔节模拟加逐节分级（相邻链节都模拟会抖，`LocalOwnGravity` 做回弹被实机证伪）；源模型膝盖形态键失效和百褶裙卡通法线分别修正；替换、物理与表情经用户实机确认（「两个角色都被正确替换了，有物理有表情」），v5 的物理手感、膝盖与裙片经用户确认（「看起来可以」）；发行包自带嵌入式 Python、不依赖 PowerShell，自动找 Steam / Ubisoft Connect / Epic，按内容比对副本、不锁版本，但只在构建机的一份非商店版副本上实机过；过场是预渲染视频，开膛手杰克 DLC 的老年双胞胎未处理 |
| 刺客信条：影 | [AC Shadows](games/assassins-creed-shadows/README.md) | 女漂泊者（《鸣潮》校服 PMX）→ 奈绪江 v1.8（Steam BuildID 24716659）：不论装备的整体替换（身体槽 LODSelector 去流式、三级 LOD 原地顶替，脸 / 发 / 眉 / 服装列去掉，供体材质改写成 `ACR_Generic`），一个新的 `DataPC_boot_patch_03.forge` 安装、新引用必须加 prefetch；PMX 的 815 根骨精简进 255 骨，100 个 Reflex3 Physics v5 约束（状态块必需；没有碰撞 → 单侧限位 + 裙子 / 臀部蒙皮链），绑定偏移杠杆做下颌 / 眼睑 / 眼球；v1.8 查明脸部网点、发暗与嘴部暗椭圆是 `texconv -keepcoverage` 压低了 mip alpha、被抖动 alpha 镂空（v1.5–v1.7 的三个假设被实机否定），agent 在测试 PC 上单变量量化确认消失；加载、删辫、跑停后裙由 agent 实机，用户在原出问题机器上的复查、眨眼 / 口型 / 过场未测；前置 Karin 系列（比例、物理运行、眨眼、弥助过场预设）经用户确认 |
| 死亡搁浅2 | [Death Stranding 2](games/death-stranding-2/README.md) | Karin_Original→主角山姆（Porter 外观）v34 / v34f（DS2.exe 1.0.48.0）：id-daemon 工具写进 Porter 现有槽位（裙子和尾巴进长外套、耳朵刘海进山姆头发 LodMesh、有表情版的脸进脸皮 LOD2），核心补丁补导入工具不更新的字段，链接表原位重指外观表 6 套、山姆头发 / 面部部件与装备靴；借外套 / 背包带 / 头发的 PBD 粒子做物理，RigLogic 解码 + 眼睑杠杆做张嘴和眨眼，改名 CorrosionRate 去掉时间雨腐蚀的灰层；外观、去头发、裙子 / 尾巴 / 双马尾 / 耳朵物理、装备靴、不再发灰经用户或 agent 实机确认，张嘴经用户确认；淋浴时仍有山姆的湿发（未解决），过场替身未处理；发行安装器在用户自己的流图上按组核对后追加新包文件。v35（2026-11-16）不重做 mod 移植到 Steam 1.10.89.0（组对应、核心三方合并成字节补丁、链接按记录重编码、安装器按版本选 manifest），有表情版去掉山姆的晒伤层，两个变体经 agent 在 1.10.89 上实机；另有给玩家的只读数据收集工具 |
| 霍格沃茨之遗 | [Hogwarts Legacy](games/hogwarts-legacy/README.md) | Karin_Original→黑魔法套装（2026-10，游戏版本 1613387，2025-01 光追 / 序列化更新之后）：原版 UE 4.27 cook 后补上更新新增的 section 字段并按游戏写回参考姿势，借用游戏材质实例（女版克隆到空闲路径），部件数据资产注入动画类跑 CopyPose → AnimDynamics 次级物理，56 个同名形变接游戏面部驱动；拟合五轮、物理四轮后用户实机确认；女巫版 v1.0 玩几分钟后崩溃，经崩溃转储定位为网格带了骨架外的骨，v1.1 修复后用户实机未再崩溃。2026-12（游戏版本 2206568，旧包照常加载）：v1.2 给已有材质实例加 MM_Prop 默认排列里的 Emissive Map / Emissive Brightness，发光贴图由已 cook 的贴图克隆换 mip、不用 UE，虹膜和丝带发光经用户实机确认；工作树丢失后从发行产物反推骨架重建流水线，做出互斥的 PicodraTech v1.0、SSF v1.0 → v1.1 两个变体（7 页图集拼进 5 个实例、机械翼补背面），头部经 agent 主菜单截图可见，SSF v1.0 机械翼背面消失（用户实机），v1.1 待复查；男版物理 / 表情、变体服装的物理与发光、过场与战斗大动作未测 |
| 影之刃零 | [Phantom Blade Zero](games/phantom-blade-zero/README.md) | Karin_Original→主角「魂」v3（Steam buildid 26266538，UE 5.7.4 改版，IoStore）：成年两套默认服装与序章少年魂从 VRM 完整构建，Chaos 骨骼网格布料（裙摆用平滑外壳模拟 + backstop、双马尾、尾巴、耳朵、刘海），MetaHuman 曲线名的形变；成年头槽 0 会被换成动态材质实例（脸放槽 1），平时眨眼放在睫毛片上、过场用头上缩进去的第二张脸；外观、裙摆五轮、刘海、耳朵、眨眼、过场有脸经用户实机确认（「这次看起来都好了」）；v3 身体补回原版的 4 根武器子骨（醉剑丢剑与判定），只读回、未实机复测；第二个模型 Karin_PicodraTech v1（7 段布料、合成尾巴贴图）构建并装进游戏，用户未反馈；第三个模型 Lenko lk4（PMX 源，外套按方位扇区缩短、肩宽重解、长发跟随躯干 + 逐粒子 backstop、每段布料自己的碰撞资产）经四轮实机反馈后用户确认；第四个模型流萤·春日手信（PMX 源，2026-11-04 更新后的 buildid 26367565 上运行）：手和前臂由 Animation 重定向固定为魂的尺寸，成年整体放大 1.13、手指沿弯曲轴收拢、腿加粗、贴身短裙的碰撞资产截短而不缩细，四轮截图反馈后只剩手偏大，最后一版用户未反馈；其它服装、关闭 groom 时的过场未测 |
| 仁王3 | [Nioh 3](games/nioh-3/README.md) | Karin_Original→女性主角（v2.0.0.2，忍者 / 武士两种流派）：不用 DLL，改写 `root.rdb` / `root.rdx` 指向新容器；Karin 写进两件上衣，其余 13 个模型三角形塌缩，贴图走 TextureAlias 染色变体的贴图表；脸蒙到游戏共享的面部骨（权重 > 1、负的头骨权重）；Karin VRM 的 37 条弹簧链改成 NUNO type-4 骨链，需要 MESH_LOD 类型 2 组 + 独立缓冲 + 物理注册表 + 精确的每材质计数才在关卡里模拟；模型与材质、表情、物理（build21）、袜子里的皮肤（build23）经用户实机确认，裙摆臀部碰撞 build24 待实机；可再部署包从玩家自己的数据生成塌缩模型；同一工具链又做了伊切尔（由 PMX 转换的 FBX，主菜单外观确认）和 Lenko（直接读 PMX；按角色重拟合碰撞组、外套跟着短裙的链、三组闭眼姿势按原版比例，lenko4 用户实机确认）；过场、死亡、NPC、其它染色未测 |
| 仁王2 | [Nioh 2](games/nioh-2/README.md) | Karin_Original→女性主角 build5（1.25 首发版；隼套装外观 + 长马尾 + 测试存档的脸）：不改游戏文件，3DMigoto（Nioh 2 Mod Enabler 1.1）按 IB 跳过原版角色的全部绘制，Karin 由右护手和原版脸两次绘制代画，每帧用计算着色器按全局骨号把 8 件护甲的调色板拼成两个合并调色板（u8 骨号上限 85），帧戳 + 匀速外推解决关卡里的绘制顺序错位；眨眼由眼睑骨下落量驱动 Karin 自己的闭眼形态键（用户实机确认）；Mod 自己的弹簧链计算着色器模拟双马尾、狐尾、狐耳、鬓发和 16 条裙摆链，裙子权重从身体抄并渐变到大腿；刘海、双马尾、裙子不穿模、狐耳回弹由 agent 实机确认，build5（隐藏没挂钩的布料着色器画的裆前布条、调软狐尾）用户看后「不错」；换装器改存档五件护甲的外观字段（agent 实机 runtime-load-pass）；Steam 当前版本（1.27 / 1.28.x）、过场、其它表情未测 |
| 生化危机 安魂曲 | [RE9 Requiem](games/resident-evil-requiem/README.md) | Karin_Original→里昂 / 格蕾丝 v1.2.0：从源模型完整构建（refskel 路线、全部部件与 mdf2 变体、chain2 物理与无 Chain2 身体 prefab 注入、CollisionTarget=Self 让 chain2 自带碰撞体生效）；仅在「游戏模型」展柜由 agent 截图与运行时探针验证，实际游玩未测、用户未验收；另修复用户自制 Leon Karin 的乳胶感材质（离线） |
| 塞尔达传说：王国之泪 | [TotK](games/zelda-tears-of-the-kingdom/README.md) | Karin_Original→Link 的火焰套装 Armor_1061 v7c（1.2.0，yuzu 系模拟器 LayeredFS）：Switch Toolbox 另存的模型当基础，TotkMdl 无界面写 BFRES（重建平滑矩阵表、材质改名避开染色动画、逐形状浮点权重）；不改 Havok cloth，借用布料驱动的骨骼做物理（双马尾、24 根裙骨、兽尾、面颊发、刘海、负权重的狐耳；按驱动三角形区分铰链和万向节），嘴型 NNLS 拟合到 Link 的面部骨，带符号、可大于 1 的权重做眨眼；贴图、裙摆、眨眼、狐耳与刘海经用户实机确认（v6d「可以了」）；v7–v7c 的头身比例、脖子、肩膀、腿只做了离线检查；可再部署包带安装器和按哈希表定位防具包的存档工具，未实机 |
| 蝙蝠侠：阿卡姆骑士 | [Batman: Arkham Knight](games/batman-arkham-knight/README.md) | Karin 作为新的可选蝙蝠侠皮肤（Steam build 13250859，UE3 UPK，DLC 文件夹新增皮肤槽、不改原文件）：混合骨架借哈莉 DLC 的 RFlaps 物理链，偏移骨 KO_* 保留 Karin 自己的比例（偏移骨镜像表项必须恒等），私有着色器（新 id = 前缀 + DXBC CRC）承载 lilToon 层，脸蒙到 FcFX 骨按形态键解权重（改 FaceFX 从未生效，不眨眼）；Karin_Original v0.5.11 的狐耳、袜口与大腿、不眨眼整体经用户实机确认（已撤下）；PicodraTech v1.2.5 / WatchCat v1.1.4 的运动跟随（探针证实 RFlaps 在世界空间模拟）与鞋底着地由 agent 在测试机目测，v1.2.2 的蝴蝶结、双马尾、脖子修复经用户确认，手感待用户签收；表情未实机检查，卡通光照跳过，WatchCat 带披风格未进游戏 |
| 恋活 | [Koikatsu](games/koikatsu/README.md) | Karin WatchCat / UnendingFlame / 樱花之舞做成 KK 人物卡 + zipmod（Unity 5.6.2f1 中文整合包）：头沿用第三方 headmod，衣服 / 头发 / 配饰跑原版 lilToon（4 处编译补丁、每个程序裁到 32 张贴图以内、Pass 着色器按 mod 加命名空间、配饰放 10 层），分段仿射重定向到 KK 的 T 姿态抓取、还原原始 UV0、衣服只绑原版骨、身体遮罩、按源模型左右约束从 KK 皮肤搬权重、透明材质排到 KK 皮肤（2350）之后；v1.0.0 的游戏内长条与露皮被用户否决后修复，v1.0.2 由 agent 在 Maker 里换两具身体查看，v1.0.3 由 agent 在 CharaStudio（自写控制插件）做前后对照；v1.0.4（2026-12-28）把尾巴、腰包、蝴蝶结等挂件从 Hips 段的体型缩放改成全身缩放，离线核对与第三方 PicodraTech 卡的尾巴比例一致，未进游戏看；用户尚未在游戏里复查 |

## 独立交接与验证

```powershell
python -m pip install -r requirements.txt
python -B tests/test_portable_tools.py
python -B tools/check_repository.py
python -B tools/export_kit.py --all --output ../Modding-Portable-Exports --zip
```

输出二十七份不依赖父仓库的目录，以及对应 ZIP/文件哈希清单。每份包含该游戏文档、脚本、公共层和安装依赖说明。[验证记录](portable-kits/VALIDATION.md) 明确哪些进行了组件测试，哪些还需要专用工具和游戏实测。

## 下载便携包

[v0.2.0 Release](https://github.com/ccd775/GameModdingKnowledge/releases/tag/v0.2.0) 提供十款附便携工具包的游戏的独立目录 ZIP，以及对应的文件 SHA-256 清单（同名 `.files.json`）。下载后解压整个包，从包内 README.md 开始。[v0.1.0 Release](https://github.com/ccd775/GameModdingKnowledge/releases/tag/v0.1.0) 保留原六游戏包，不再更新。

| 游戏 | 独立便携 ZIP |
| --- | --- |
| 真人快打1 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/mortal-kombat-1.zip) |
| 地平线：西之绝境 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/horizon-forbidden-west.zip) |
| 战神：诸神黄昏 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/god-of-war-ragnarok.zip) |
| 对马岛之魂 导演剪辑版 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/ghost-of-tsushima.zip) |
| 杀手暗杀世界 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/hitman-world-of-assassination.zip) |
| 看门狗 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/watch-dogs.zip) |
| 黑旗记忆重置 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/assassins-creed-black-flag.zip) |
| 生化危机4重制版 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/resident-evil-4-remake.zip) |
| 求生之路2 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/left-4-dead-2.zip) |
| 绝地潜兵2 | [下载](https://github.com/ccd775/GameModdingKnowledge/releases/download/v0.2.0/helldivers-2.zip) |

浪人崛起、龙之信条2、师父、幻兽帕鲁、漫威蜘蛛侠2、往日不再、巫师3、奥德赛、大革命、霍格沃茨之遗、枭雄、死亡搁浅2、影之刃零、仁王3、王国之泪与仁王2的便携包是 v0.2.0 之后加入的，还不在 Release 里，请用下面的命令自行导出。

单独导出某一款时运行（导出目录旁会生成同名 ZIP 和 `.files.json` 清单）：

```powershell
python -B tools/export_kit.py --game watch-dogs --output ../WatchDogs-Portable --zip
```

## 内容与证据

跨游戏参考：[RE Engine 骨架比例](references/RE_ENGINE_SKELETON_PROPORTIONS.md)、[lilToon 跨引擎移植](references/LILTOON_ACROSS_ENGINES.md)、[次级物理诊断](references/SECONDARY_PHYSICS_DIAGNOSTICS.md)、[测试与发布卫生](references/TESTING_AND_PACKAGING_HYGIENE.md)、[核心流程](references/CORE_WORKFLOW.md)。

[工具来源](references/TOOL_SOURCES.md)、[迁移清单](portable-kits/PROVENANCE.json)、[能力边界](references/CAPABILITY_GAPS.md)、[项目模板](templates/)、[机器目录](CATALOG.json)。

历史项目命令可能依赖未迁移的角色脚本。文档里的结论来自不公开的项目报告，这些报告不随仓库发布，见 [来源说明](SOURCE_REFERENCES.md)。旧知识中的固定骨数、偏移、材质 ID 和阈值是案例值；新项目以当前资源测量为准。

原模型、参考 Mod、游戏资源、账号、DLL 和私人候选不随仓库发布。原创文档和脚本的使用权说明见 [NOTICE.md](NOTICE.md)。
