# Agent 入口（恋活 / Koikatsu）

先读 [README](README.md)，再按当前问题进入对应文档。项目当前状态在独立工程的 PROJECT_STATE / STATUS 里，不在这里；
本目录只提供方法、合同和已被否定的假设。

## 接手一个新任务前

1. **游戏在哪台机器上**：本项目的游戏只装在一台共用的测试机上，本机只有编译 / 参考用的文件（`Managed\*.dll`、BepInEx、几个原版
   bundle）。不要为了方便在本机复制一份游戏。测试机的桌面同时有用户自己的 agent 和其他会话在用：启动游戏前查锁文件、进程列表和
   其他会话的命令文件，用原子方式拿锁，用完立即关游戏、释放锁（[验证与发布](VALIDATION_AND_RELEASE.md) §3）。
2. **核对整合包**：插件版本（KKAPI、Sideloader、MaterialEditor、KKABMX、ModBoneImplantor、UncensorSelector、KK_ChaAlphaMask）和
   UncensorSelector 的 `Default As Random`。这些决定衣服运行时绑到哪具身体、遮罩怎么合成（[技术合同](TECHNICAL_CONTRACTS.md) §1、§4、§6）。
3. **卡依赖哪些 zipmod**：卡里的头型、衣服、配饰都是 GUID + 类别 + ID，交付时卡和 zipmod 一起给。本项目的卡依赖第三方 headmod，
   分发前要确认那个 mod 的条款。
4. **分清这一轮改的是哪一类**：几何 / 权重、遮罩、材质 / 队列、物理。一轮只让一类改动进入实机对照；改动范围写进版本说明
   （例如 v1.0.3 只动了权重和一个材质的队列）。
5. **能重建再动手**：每个角色的配置、源网格导出、lilToon 材质 dump、T 姿态抓取都要留在持久目录；构建输出（bundle、zipmod）每次重新生成。
   覆盖发布同名同 GUID 的新版时，卡不用换。

## 硬性规矩（本项目已付过学费）

- **lilToon 编译通过不算数**：Unity 5.6 播放器在 D3D11 下每个着色器程序最多 32 个贴图参数，超了整个着色器退回 Fallback，画面只剩底色贴图，
  看着像对了。每次打包后跑 `bundle_texcount.py`，再看游戏根目录的 `output_log.txt`（BepInEx 的日志里没有这类报错）
  （[着色器与 lilToon](SHADERS_AND_LILTOON.md) §3）。
- **两个 mod 的 lilToon Pass 着色器必须换名字**：`lilToon` 壳的 UsePass 在播放器里按名字解析，同名不同裁法的 `Hidden/ltspass_*` 会互相串用。
- **配饰对象放 10 层（Chara）**：Maker 的角色灯只照 10 层，放在 0 层的 lilToon 整件发暗发蓝。
- **衣服渲染器只能用原版骨或植骨**：T 姿态抓取时的身体如果是 uncensor，带着额外的趾骨和裆部骨；读权重时把它们并到最近的原版祖先。
  构建后 `bundle_bonecheck.py` 必须通过（[技术合同](TECHNICAL_CONTRACTS.md) §4）。
- **Maker 验收至少两具身体**：抓取时那具（带额外骨）和一具不同的（例如 Default Body F）。只用抓取身体验收发现不了 null 骨和皮肤顶出。
- **姿势要分腿**：Maker 默认并脚站，两脚之间的横板、裆缝、裙子开衩的问题都看不出来。用蹲姿、抬腿、舞蹈定格在分腿时刻再看。
- **搬权重必须按源模型的左右约束**：骨骼的左右按它重定向时跟随的肢体段算，不按骨名（UF 的 `Sleeve_L_*` 链挂在右前臂上）。
  构建时比较「源模型的跨侧三角形数」和「最终权重的跨侧三角形数」，后者更多就失败；打包后再跑 `bundle_crossside.py`
  （[构建流水线](BUILD_PIPELINE.md) §6）。
- **身体可见的地方，压在上面的衣服必须完全贴身**：闭口鞋保持原形时，鞋里的袜子要用 `fitBlend` 过渡，过渡上沿不能高于身体遮罩的上沿。
- **混合、写深度、队列 ≤ 2350 的材质要排到皮肤之后**（[着色器与 lilToon](SHADERS_AND_LILTOON.md) §6）。
- **Unity 5.6 构建**：不要在未激活的 prefab 上设置 `SkinnedMeshRenderer.updateWhenOffscreen`（必崩）；材质名带空格时用参数列表传，
  不要经 shell 拼接。
- **ME（MaterialEditor）改的是卡，不是 zipmod**：经桥接改的材质只在运行时生效，存卡才保留；要永久生效得回写 bundle。
- **CharaStudio 里第三方卡要切室外鞋**：Studio 默认穿室内鞋；只在室外槽放了鞋的卡会光脚（[CharaStudio](STUDIO.md) §4）。
- **不要声称实机通过。** 离线检查是 `offline-accepted`；agent 在 Maker / Studio 里看到的是 `runtime-load-pass`，要写明身体、姿势和场景。

## 报告口径

结论归到 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 之一。历史失败不删除；后来的证据只用于收窄旧结论的
适用范围，并写明 supersedes 关系。本项目的例子：

- 「第一版 lilToon 在 KK 里跑起来了」（12-18，只打了 4 处编译补丁）→ `rejected`：画面其实是 Fallback `Unlit/Texture`；播放器日志里有
  "uses 52 texture parameters, more than the 32 supported" 和 "Pass 'FORWARD' has no fragment shader"。裁功能后才真正跑起来。
- 「lilToon 配饰发暗发蓝是金属度 / 反射」→ `rejected`：ME 把 Metallic 改成 0 几乎没变化；真因是配饰在 0 层，角色灯不照。
- 「游戏里的长条是 Maker 和游戏的光照或 LOD 差异」→ `rejected`：Maker 抓取身体带额外骨，游戏里换成随机身体后这些骨变成 null
  （v1.0.1）。
- 「两只鞋在中线焊在一起，所以分腿时拉出横板」→ `rejected`：源模型左右各 4,859 个顶点，跨侧三角形为 0；横板来自从 KK 皮肤搬权重时
  最近点落在另一条腿上（v1.0.3）。
- 「排除阈值 0.5 足以把另一侧的身体三角形排除掉」→ 收窄为 0.25：臀缝旁边的三角形是 waist02 0.53 加 siri_L 0.42，0.5 会把它当成「不属于
  左侧」放进右侧的查询。
- 「鞋按身体外推（displace）就能贴合」→ 只对开口鞋成立：闭口高跟鞋被压成 KK 的平脚，鞋面皱、内衬翻出；闭口鞋改为 `noFit` + 身体遮罩
  （v1.0.2）。
- 「Unity 5.6 的 `IsValidHandle` 崩溃是首次导入的偶发问题」→ `rejected`：根因是在未激活 prefab 上设 `updateWhenOffscreen`；加了遮罩贴图后
  连崩三次才确认。
- 「Studio 里皮肤发暗是 KK 的材质问题」→ `rejected`：是拍摄时把角色灯调到 0.85 并转了角度；角色灯只明显影响 KK 原生皮肤，lilToon 部件
  几乎不变。灯保持 1.0 正面、关泛光。
