# 案例：Karin WatchCat / PicodraTech PT 的 lilToon 材质层（ch03_060_000）

> 状态：v1 `runtime-load-pass`（存档选择前的角色画面，未进存档）；v2 `offline-accepted`，未实机
> Build：exe `1.42.0.2` / build `24705561`（具体数值均为 `case-derived` 或 `build-sensitive`）
> 日期：2026-12-09 → 2026-12-10
> 合同：[技术合同 §5.4](../TECHNICAL_CONTRACTS.md)；方法本体见 RE4 技术合同 §4.8
> （`games/resident-evil-4-remake/TECHNICAL_CONTRACTS.md`）与 RE4 案例
> `games/resident-evil-4-remake/cases/LILTOON_KARIN_WATCHCAT_PICODRATECH.md`

用户要求把 RE4 上做出来的 lilToon 质感（matcap、边缘光、流光）也做到 MHWs 的两个 Karin 变体
（女装备 `ch03_060_000`，BoneSystem 路线）上。基础包来自变体流水线；lilToon 版是在基础包上
另出的新 ZIP（不改输入包），与基础版互斥。

## 经过

| 步骤 | 改动 | 结果 | 证据等级 |
| --- | --- | --- | --- |
| MH1 | 纯色探针分辨 `PS_GBuffer` 族；补丁容器沿用原尾哈希 | 补丁不生效 | `runtime-rejected` |
| MH1b | 尾哈希改为 `sha256(新容器)[:8]` | 探针颜色出现；`mhws_cb` 族在渲染角色 | `runtime-confirmed` |
| v1 | 两个变体套上 lilToon 层（母材质 r3，遮罩/参数贴图放 Detail_ALBD_R / Detail_NRRH_R） | 存档选择前加载无崩溃；debug 视图遮罩对位正确 | `runtime-load-pass` |
| v2 | 母材质按当前层代码重编（r5，含源分辨率滚动遮罩、16 位滚动速度）；遮罩 `-sepalpha` 重出；WatchCat 发光强度改为 Unity 原值、页 02/04 的 ALBD 套 HSVG | 解码核对：未改材质与 v1 一致，宝蓝束带 (71,154,213) → (3,125,225) | `offline-accepted` |

## 要点

- 本作底色是变体流水线的自发光配方（`EmissiveMap` = 反照率），lilToon 层在这里比 RE4
  含蓄；外套不像 RE4 那样出现镜面金属问题，因为 ALBD 的 A 固定为 255（非金属）。
- 一个已构建但过时的中间母材质（r4）比层代码的最后一次修改早，被作废：母材质与层贴图
  必须出自同一版层代码。
- PicodraTech 的袜口半透明渐变依赖 alpha test 变体与深度预通道补丁，本作尚未移植。
- 自测只到存档选择前的角色画面，避免写档。

## 未做

- v2 的实机加载；袜口半透明；头发与脸。
