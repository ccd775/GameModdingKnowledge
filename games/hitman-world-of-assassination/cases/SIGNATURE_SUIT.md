# 案例：Karin × Signature Suit（2026-07-22）

游戏 3.270.1（`HITMAN3.exe` 3.270.1.0；部署前的 packagedefinition 对应 Steam build `23678892`）。
源模型 `karin_D7-E4-04`（以 `.blend` 为准）。参考 Mod：一个替换 Signature Suit 的旧式 `chunk0patch1.rpkg`。
项目目录 `Mods/Hitman3/`。源模型、参考 Mod 和发布包都不随本库发布。方法见 [角色替换](../CHARACTER_REPLACEMENT.md)。

## 1. 方案与版本轨迹

| 阶段 | 做法 | 结果 |
| --- | --- | --- |
| 初始计划 | 以 WoA 当前 Agent 47 的 S3 骨架为最终骨架：导入 47 的 S3 BORG / weighted PRIM 作为比例和骨骼基准，把 Karin 调到 47 的 bind pose，保留 47 的骨名、层级和 bind 矩阵，再绑到 47 骨架上 | 放弃。改用参考包可见载体的 235 关节女性骨架 |
| 取证 | 审计参考包，以及当前 Signature Suit 的 TEMP/TBLU、可见与碰撞 PRIM、BORG、MATI、TEXT/TEXD 的依赖闭包 | 参考包 58 个外部依赖都还在当前 Runtime，但实体层指向旧 Knight TBLU、漏了 `knight_hair`、重复使用实体 ID；改写为当前 TBLU `0046BB3BE76661CC` 的 QuickEntity 补丁，20 项检查通过 |
| 重定向 | Karin 完整重定向到 235 关节女性载体，整理成六个可见槽位 | 全部顶点有权重、每顶点最多 4 个影响；生产 GLB、最终 PRIM 和两套碰撞资源完成 |
| v3 | 18 张使用中的图集升到 4096（13 mip），emission 烘进 diffuse；36 个 `hash_size_in_video_memory` 沿用 2048 载体的值 | 游戏运行 71 秒崩溃，allocator abort 在 TEXT 流式释放路径。`runtime-rejected` |
| v4 | 字段改为 normal / spec `22,347,776`、diffuse `11,173,888`；静态包完全正确 | 36 秒崩溃，XAudio 回调虚表损坏的形态。`runtime-rejected` |
| v5 = 0.1.0 | 图集和 mip 退回载体原生的 2048 / 12 mip；实体、PRIM、BORG、MATI、哈希和六槽 UV 不变 | 三次运行都正常退出（§2）。`runtime-load-pass` |

本库没有 v3 之前构建的记录。两次崩溃都有 dump；v4 与 v5 之间只差贴图尺寸和 mip，v4 崩溃的直接原因
没有定论（`hypothesis`：与 4096 贴图有关）。

关于放弃 S3 骨架：项目记录没有写明直接原因。能对上的事实有三条：

- 47 的身体是 weighted PRIM，Glacier 2 Blender 插件导不出来，只能经 RPKG Tool 从载体 GLB 重建，
  容器和骨骼数据沿用载体；
- 参考包的可见载体本身就是 235 关节的女性骨架，还带着配套的女性身体、头部碰撞，参考包又正是用来识别
  可行替换策略的；
- Season 1 与 Season 2/3 的骨架互不兼容。

归类 `hypothesis`：改用参考载体，是为了直接沿用一套已经在参考 Mod 里工作的骨架、碰撞和材质依赖。

## 2. v5 的运行记录

部署：SMF 日志 stderr 为空、退出码 0；独立解包 56 个资源，54 个自定义资源的 payload 逐字节一致；
16 个单元测试通过。三次运行都由验证流程记录（run 2 由验证脚本关闭游戏，run 3 留有截图），没有用户验收的记录。

| 运行 | 时长 | 覆盖 | 结束 |
| --- | --- | --- | --- |
| run 1 | 约 198 秒 | 进入主菜单 | Steam 记录退出码 0，没有 dump / WER |
| run 2 | 3,392.5 秒（56 分 32.5 秒），全程响应 | 在线主菜单、Dubai 内容加载、过场、规划菜单 | 验证脚本发送 `WM_CLOSE`，退出码 0，没有 dump / WER |
| run 3 | 5,694 秒（94 分 54 秒），全程响应 | 在 Career 库存和 Dartmoor 规划页选 `47's Signature Suit`，进入 `Death in the Family` 关卡：Karin 模型、六槽贴图、站立、前进、蹲伏、拔手枪与瞄准都能运行 | 正常关闭，退出码 0，没有 dump / WER |

0.1.0 作为「已完成实际角色加载和基础动作验证」的稳定测试包交付，manifest 版本保持 `0.1.0`。

## 3. 转折点

- **静态全对，运行时照样崩。** v4 把 meta 字段修对、静态检查全部通过，游戏仍然崩溃。最后靠只改一类东西
  （贴图尺寸和 mip 退回载体原生值）得到稳定版本。离线闸门通过只说明 `offline-accepted`。
- **参考 Mod 的前置说明不等于当前安装缺东西。** 它要求的 Package Definition Patcher / XTEA 是给手工复制
  RPKG 用的，SMF 已经做了同一件事（[角色替换](../CHARACTER_REPLACEMENT.md) §6.4）。
- **参考包的依赖都在，不代表实体层能用。** 资源层可以借，实体层要以当前 Runtime 的 TEMP/TBLU 为准重写。

## 4. 未解决 / 未检查

- 长发和发尾刚性并入 head / pelvis 的权重，没有二级物理。
- 瞄准时，Karin 较大的头部和长发比 47 原模型多挡住一些左侧视野。
- ClothA / ClothB 的发光标记只是烘进 diffuse 的颜色，不是真正的自发光。
- specular 是保守估算值；diffuse 的中间 alpha 被二值化。近景和多种光照下都没调过。
- 头 / 身体碰撞沿用女性参考载体，没有按 Karin 的外形重做；命中判定和穿插没测。
- 服装和足部局部最低点的地面接触没查，静态预览不能说明没有下陷。
- 动作：冲刺时序、行走 / 奔跑、翻越、攀爬、拖尸、近战、投掷、装填、长枪、制服目标、受击、爆炸、昏迷、
  死亡 ragdoll 都没测。
- 场景：镜子、过场里的模型表现、任务简报与出口、湿身 / 雨天、狭窄空间碰撞、第一人称遮挡没测。
- 地图：只在 Dartmoor 关卡里穿过 Signature Suit；跨年代 / 分区的地图和跨地图 LOD、1080p 下的帧时间与显存没测。
- 卸载和精确回滚没有演练（[角色替换](../CHARACTER_REPLACEMENT.md) §6.5）。
