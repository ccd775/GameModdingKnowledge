# 案例：Karin 变体的 lilToon 材质层（ch03_060_000）

> 状态（按 build 分开）：
> - build `24705561`（exe `1.42.0.2`）：WatchCat / PicodraTech PT v1 `runtime-load-pass`（存档选择前的角色画面，未进存档）；
>   WatchCat v2 `runtime-load-pass`（主菜单，2026-12-13）；PicodraTech v2 `offline-accepted`；Karin_SSF v1 `runtime-confirmed`，
>   范围只有存档选择界面的角色（2026-12-12）
> - build `26623353`（exe `1.43.0.0`，2026-12-05 更新）：以上旧包全部**只剩脸**（WatchCat v2 由用户实机看到 = `runtime-rejected`，其余同理推断）；
>   为新 build 重建的 WatchCat / PicodraTech v3、SSF v2 `offline-accepted`，未实机
>
> 具体数值均为 `case-derived` 或 `build-sensitive`。日期：2026-12-09 → 2026-12-13
> 合同：[技术合同 §5.4、§5.5](../TECHNICAL_CONTRACTS.md)；方法本体见 RE4 的技术合同（`games/resident-evil-4-remake/TECHNICAL_CONTRACTS.md`）（私有母材质一节）
> 与 RE4 案例 WatchCat / PicodraTech（`games/resident-evil-4-remake/cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md`）、
> Karin_SSF（`games/resident-evil-4-remake/cases/KRAUSER_KARIN_SSF_LILTOON.md`）

用户要求把 RE4 上做出来的 lilToon 质感（matcap、边缘光、流光）也做到 MHWs 的 Karin 变体
（女装备 `ch03_060_000`，BoneSystem 路线）上。基础包来自变体流水线；lilToon 版是在基础包上
另出的新 ZIP（不改输入包），与基础版互斥。

## 经过

| 步骤 | 改动 | 结果 | 证据等级 |
| --- | --- | --- | --- |
| MH1 | 纯色探针分辨 `PS_GBuffer` 族；补丁容器沿用原尾哈希 | 补丁不生效 | `runtime-rejected` |
| MH1b | 尾哈希改为 `sha256(新容器)[:8]` | 探针颜色出现；`mhws_cb` 族在渲染角色 | `runtime-confirmed` |
| v1 | 两个变体套上 lilToon 层（母材质 r3，遮罩/参数贴图放 Detail_ALBD_R / Detail_NRRH_R） | 存档选择前加载无崩溃；debug 视图遮罩对位正确 | `runtime-load-pass` |
| v2 | 母材质按当前层代码重编（r5，含源分辨率滚动遮罩、16 位滚动速度）；遮罩 `-sepalpha` 重出；WatchCat 发光强度改为 Unity 原值、页 02/04 的 ALBD 套 HSVG | 解码核对：未改材质与 v1 一致，宝蓝束带 (71,154,213) → (3,125,225)；WatchCat v2 在旧 build 主菜单正常 | `offline-accepted`；WatchCat 旧 build `runtime-load-pass` |
| SSF v1 | 新底包 `KarinSSF_MHWs_v1`（变体流水线）+ 层 r8 母材质 be_r6 | 存档选择界面：头发、光环、翅膀都在；刃片在蓝六边形 ↔ 白之间循环（约 0.9 s 间隔四帧） | `runtime-confirmed`（仅存档选择界面） |
| 更新后 | 游戏更新到 `26623353`，用户装 WatchCat v2 | 只能看见脸；同一个包在 `24705561` 上正常 | `runtime-rejected`（新 build） |
| v3 / SSF v2 | 从新 PAK 的原版母材质重建 be_r7（r5 层代码）/ be_r8（r6 层代码），只换包里的母材质 | 构建、回读通过；当时本地测试机还是旧 build，未实机 | `offline-accepted` |

## 要点

- 本作底色是变体流水线的自发光配方（`EmissiveMap` = 反照率），lilToon 层在这里比 RE4
  含蓄；外套不像 RE4 那样出现镜面金属问题，因为 ALBD 的 A 固定为 255（非金属）。
- 一个已构建但过时的中间母材质（r4）比层代码的最后一次修改早，被作废：母材质与层贴图
  必须出自同一版层代码。
- PicodraTech 的袜口半透明渐变依赖 alpha test 变体与深度预通道补丁，本作尚未移植。
- 自测只到存档选择前的角色画面，避免写档。

## Karin_SSF（2026-12-12）

本作原先没有 SSF 的底包，先用变体流水线做了 `KarinSSF_MHWs_v1`，再套 lilToon。与 RE4 共用的步骤（源 UV 配准、底色补
Main2nd / Main3rd / HSVG、层 r8 的 Emission1 走源 UV、发光子网格 UV0 改写）见 RE4 的
Karin_SSF lilToon 案例（`games/resident-evil-4-remake/cases/KRAUSER_KARIN_SSF_LILTOON.md`）。本作不同之处：

- 底色重烤写本作的 ALBD 命名（`KSf_<页>_ALBD`）。
- 发光子网格 UV0 改写只涉及 1 个网格（1320 顶点），单一相似变换命中，残差约 1e-7；本作的 Mesh 用 Karin_Original 项目那份 RE Mesh Editor 读写。
- Unity 里刃片的发光是 0.7 透明；本作没有透明补丁，做成不透明。
- 母材质 be_r6 用自己的私有路径（`LilToonRE_Base_Equip_r6.mmtr`），不和 v2 的 r5 共用。
- **单帧看起来发白不是错误**：刃片的颜色是"蓝六边形 ↔ 白"的循环，单帧可能正好落在白段。判断流光要看帧序列。

## 2026-12-05 游戏更新（build 26623353）：lilToon 部件全部不可见

症状：用户在新 build 上装 WatchCat v2，**只能看见脸**；同一个包在旧 build `24705561` 上正常。远端 59 个文件与包逐字节一致，
不是安装问题。游戏没有崩溃，加载也正常。

原因（离线二进制比较）：这次更新替换了 `re_chunk_000.pak.patch_015.pak`，其中原版 `Base_Equip_NoMultiBlend.mmtr.240906211`
**文件后缀没变**，但容器头 `SDF\0` 后的版本 4 → 5，文件 17,095,892 → 20,217,355 字节，着色器容器 571 → 662 个。私有母材质是从旧版
打补丁的，新游戏不用它画，所有指向它的材质都不出现。脸和 Karin_Alpha 没有 lilToon 特性，仍用原版母材质，所以只剩脸。
SSF v1（r6）和 PicodraTech v2（r5）同理（推断，未实机）。

新版着色器的差异（第一个 `PS_GBuffer` 对比，`build-sensitive`）：

- Env cbuffer 5184 → 5216 B：寄存器 2 之后插了 32 B，浮点寄存器 ≥ 4 全部后移 2。层用到的 i32 reg 0（毫秒时间）和 reg 2（NullBlack 守卫）
  不变，原生代码对它们的读法也一致。
- 新增一个 t6 绑定和一个 16 B 的 StructuredBuffer；材质 cbuffer 的贴图索引仍在 reg 71–77；SceneInfo 632 B、寄存器和输入签名不变；RT4 写 xyzw。
- **入口处多了一个提前退出块**，对全部输出写 0（包括主路径不写的 RT4.xy）。

注入器的两处修改：

1. Env cbuffer 同时接受 5184 和 5216 两种大小。
2. 注入点改为**最后一组连续 `storeOutput` 之前**。原来取所有 store 里最靠前的一行，在新版会落进提前退出块，验证器报
   `Instruction does not dominate all uses`。

回归：用改后的注入器在旧源上重建 r5、r6，与已交付的母材质逐字节相同。新母材质 patched 48 / skipped 20（SM 6.2）/ failed 16
（`mhws_table`，按设计不做），r8 两次构建逐字节相同；仍然要 rehash（§5.4）。

重打包：只换母材质，其余条目逐字节不变。母材质路径换成新名字（r5 → r7、r6 → r8，同长度），MDF 里的 UTF-16 字符串原地替换，
替换次数等于 lilToon 材质数；modinfo 和 README 追加一行说明适用 build；读回校验，并用 RE Mesh Editor 读回 MDF 核对母材质路径。

| 包 | 适用 build | 母材质 | 实机 |
| --- | --- | --- | --- |
| WatchCat / PicodraTech PT v1 | `24705561` | be_r3 | 存档选择前加载 |
| WatchCat v2 | `24705561` | be_r5 | 主菜单正常；`26623353` 上只剩脸 |
| PicodraTech PT v2 | `24705561` | be_r5 | 未 |
| SSF v1 | `24705561` | be_r6 | 存档选择界面，流光循环可见 |
| WatchCat / PicodraTech PT v3 | `26623353` | be_r7 | 未 |
| SSF v2 | `26623353` | be_r8 | 未 |

中间的 build `25921695` 没有核对过。

被否定的假设：

- **「只剩脸是安装出了问题」**：远端文件与包逐字节一致。
- **「文件后缀没变，母材质就没变」**：后缀 `.240906211` 不变，容器版本、大小和着色器数都变了。

## 以后每次游戏更新

1. 记 Steam appmanifest 的 `buildid`；多台测试机先对齐 build，不同 build 的结果不能互相印证。
2. 从新 PAK 截取原版 `Base_Equip_NoMultiBlend` 母材质，与补丁所用的源比较 SHA-256、容器头版本、文件大小和着色器容器数。
3. 变了就用当前注入器从新源重建母材质（rehash），换新的私有路径重打包；旧包在 README 里写明只适用旧 build。
4. 实机先看"是不是只剩脸"：这是母材质不可用的特征症状。

## 未做

- v3 / SSF v2 在新 build 上的实机；PicodraTech 的袜口半透明；头发与脸；描边。
