# 验证与发布

## 1. 离线闸门

构建日志与读回：

- 导出：每个网格一行 `EXPORTED <名字> all bones` / `game bones only, N removed`；只有身体、头发、`Skeleton` 是 all bones。
- UE 导入日志：Karin 骨架改名成功、头部形变数（56）、两个动画蓝图的节点数（身体 58、头发 24）、`ALL DONE`。
- cook：`Error:` 计数 0。
- HLMeshProbe `patch`：`verify ok (N meshes)`（女版 21 个网格）。
- **骨集合**：引用 `Biped_Skeleton` 的网格不能有游戏骨架之外的骨（名字表里查不到 `Ear_L`、`Tail` 等）；引用 `SK_Karin_*_Skeleton` 的可以有。
- 材质：每个槽非空，指向宿主材质实例；女版包里不应引用男版材质实例或贴图。
- 数据资产：CUE4Parse 读回 `AnimClass`、发型 `MeshOverrides`、装备外观的袜子 / 鞋引用。
- retoc：`to-zen` 后 `verify` 通过。

自发光与变体（2026-12）：

- `tex_clone.py` 每张贴图打印 `cloned … <格式> <宽>x<高>, N mips (M in .ubulk)`，尺寸和 mip 数与模板一致。
- `mi_params.py` 读回每个宿主实例的 `ScalarParameterValues` / `TextureParameterValues`：`Emissive Brightness` 是预期的值，`Emissive Map` 指向包里确实有的 `_E` 贴图。
- 变体的贴图脚本打印发光覆盖率（例：`eye lit: orig … -> ssf …`、`lit fractions: eye … ribbon … cloth02 …`）：搬过来的遮罩覆盖率应该和原遮罩同一个量级，
  明显变少说明 UV 配对失败（检查方法，不是实测阈值）。
- 补背面的预处理每个网格打印 `two-sided <名字> +N faces`；没有输出就是没找到开放的块。
- 用默认参数重建 Karin_Original 时，与上一个发行版逐顶点、逐包比较（[构建流水线](BUILD_PIPELINE.md) §13）。

预览（agent 看图判断）：

- 上半身正面对比图（按脸高归一化，原模型 / 上一版 / 这一版）：比例、肩、颈。
- 形变组合渲染：左右、撕裂、凹陷。
- 物理候选：`feel_sim.py` 的峰值 / 过中心次数 / 收敛时间与已接受的 v12 比较；`swing_check.py` 的大腿穿透为 0。

## 2. 实机闸门

1. 首次前备份存档；游戏关闭时把三件套放进 `~mods`，用户原来的包先备份。
2. 存档要用替换目标的脸型 / 发型预设；测试女版用女性存档。
3. 装备界面看全身（换成黑魔法套装）→ 野外走、跑、冲刺看裙子 / 尾巴 / 双马尾 → 和 NPC 对话看眨眼和口型 → 戴帽子 / 拉起兜帽看头发。
4. **至少连续玩 10 分钟，包括任务流程**；结束后查 `Saved\Crashes` 有没有新的转储（v1.0 的崩溃发生在启动后 1–5 分钟）。
5. 收尾：关游戏，恢复用户原来的 mod 布局，删除截图。

自发光与变体的补充（2026-12）：

- 换变体前先把 `~mods` 里另一个 Karin 包挪走（资产路径相同），被换下的包备份起来。
- 发光在亮处和暗处（夜里、室内）各看一次，并记下光照条件。
- agent 在主菜单只能检查头部（眼睛、丝带、光环）；服装（身体发光、物理、机械翼等）要用户读一个穿黑魔法套装的存档（[构建流水线](BUILD_PIPELINE.md) §11）。
  报告里分开写「头部 agent 看过」「服装谁看过 / 没看过」。
- 有开放单层片的部件（翼、薄片饰品）要绕到背后看。

## 3. 发行包

```text
Karin_DarkArts_Witch_v<版本>.zip
  README.md
  zzz_KarinDarkArts_F_P.pak
  zzz_KarinDarkArts_F_P.ucas
  zzz_KarinDarkArts_F_P.utoc
```

README 写：版本和适配的游戏版本、需要什么（豪华版的黑魔法包服装）、安装（三个文件放进 `Phoenix\Content\Paks\~mods`，没有就新建）、
从旧版升级（覆盖）、卸载（删三个文件，存档不受影响）、**创建角色时选哪个脸型和发型**（序号按游戏列表从 1 数；脸型之后改不了，
发型可以去霍格莫德发廊改）、换装说明（哪些槽位变成空模型、袜子 / 鞋、帽子和兜帽下的头发）、功能、已知限制、更新记录、版权与原作者。
旧的测试版包名不同（`zzz_KarinDarkArts_P`），要先删掉，不要两个版本同时放。

变体（2026-12）：

| 变体 | 发行 zip | 包名 |
| --- | --- | --- |
| Karin_Original v1.2 | `Karin_DarkArts_Witch_v1.2.zip` | `zzz_KarinDarkArts_F_P` |
| PicodraTech v1.0 | `Karin_DarkArts_Witch_PicodraTech_v1.0.zip` | `zzz_KarinDarkArts_Pico_F_P` |
| SSF v1.1 | `Karin_DarkArts_Witch_SSF_v1.1.zip` | `zzz_KarinDarkArts_SSF_F_P` |

- 三个包替换的资产路径完全相同，包名不同只是为了能分开识别。两个变体 README 的开头写明同时只能装其中一个，安装第一步是删掉其它 Karin 版本的三个文件；
  Karin_Original v1.2 的 README 早于变体，没有提到它们（下次更新时补上）。两个包同时在 `~mods` 里时哪个生效没有测。
- 每个 README 都写全捏脸要求（和 Karin_Original 相同）、功能（物理覆盖哪些部件、发光有哪些部分、发光也要按脸型 / 发型生效）、
  已知限制（SSF：机械翼和光环没有物理、减面、5 个槽放不下 7 页图集导致部分贴图半分辨率）、更新记录、原作者版权。
- 旧版本的发行 zip 保留（v1.0 / v1.1 / v1.2、SSF v1.0）。

## 4. 证据分层（本项目）

| 项 | 级别 |
| --- | --- |
| 更新后格式补丁（section 字段 + 参考姿势写回）、网格加载与渲染 | `runtime-confirmed`（用户实机） |
| 拟合比例（头、腰、颈、肩、锁骨）与腿部皮肤修复 | `runtime-confirmed`（五轮反馈后「看起来可以了」） |
| 戴帽子 / 兜帽时的头发 | 修复后用户没再提；没有单独截图确认 |
| 原版 4.27 编译的动画蓝图 + 注入的 `AnimClass` | `runtime-confirmed`（用户从 v9 起逐轮反馈物理表现） |
| 物理手感 v12 | `runtime-confirmed`（「这次的挺好的了」） |
| 表情（眨眼、口型、视线）与脸部法线 | `runtime-confirmed`（「表情和物理效果都正常」） |
| 女版材质克隆（男版保持原版） | 女版 `runtime-confirmed`；男版保持原版是离线检查（包里没有男版资产），未进游戏看男存档 |
| 女巫版 v1.0 | `runtime-rejected`：启动后 64 / 130 / 310 秒崩溃 |
| 女巫版 v1.1 | `runtime-confirmed`（「玩了一会儿还可以，没有闪退」）；离线检查见 §1 |
| 男版（男存档） | 里程碑 1 实机通过；物理和表情只在两性合包里构建过，没有男存档的实机反馈；不在发行包里，也没用 v1.1 的导出规则重建 |
| v1.1 包在游戏版本 `2206568` 上加载 | `runtime-confirmed`（v1.2 在它上面实机）；只覆盖加载、渲染和发光 |
| v1.2 虹膜和头上丝带发光（眼睛 4、丝带 6） | `runtime-confirmed`（用户 2026-12-08 实机看过，保持亮度不调）；光照条件没有记录 |
| 流水线重建（默认参数重现 v1.1） | `offline-accepted`（顶点、包数、网格大小相同） |
| PicodraTech v1.0 / SSF v1.0 的头部、虹膜和丝带发光、SSF 光环 | `runtime-load-pass`（agent 主菜单截图） |
| SSF v1.0 服装 | 用户实机看过；机械翼从背后看大部分不见 → `runtime-rejected`（这一项） |
| SSF v1.1 机械翼补背面 | `offline-accepted`（装到测试机，等复查） |
| PicodraTech 服装（身体发光、外套下摆和丝带的物理） | `offline-accepted`：没有在游戏里看过 |

**未测场景**：过场动画特写、战斗中的大幅动作（踢腿、翻滚）下的裙子、坐下、骑扫帚 / 坐骑、长时间（超过一个游戏会话）、
其它套装的帽子和围巾与 Karin 的穿插、男版的物理和表情。2026-12 的补充：`2206568` 上的 10 分钟闸门（v1.2 没有重新做）；
两个变体的服装发光强度、物理、表情；SSF 机械翼靠墙 / 坐下 / 骑扫帚时的穿插；SSF v1.1 的背面；两个变体包同时安装时的行为。
