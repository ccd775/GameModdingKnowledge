# 案例：Karin_Y 替换 Leon，原生受击血迹（r9–r11）

> 状态：r9 `runtime-rejected`（没有血）；r10 `runtime-confirmed`（用户受击测试，2026-12-08：可见血迹，亮度正常）；
> r11 `offline-accepted`（淡出变慢）
> 项目：`KarinYReplaceLeon`；构建脚本 `Scripts/build_r9_blood_uv2.py`、`build_r10_record_bind.py`、`build_r11_slow_fade.py`
> Build：`22377325`（下文所有具体数值都是 `case-derived`）

目标是让替换角色显示游戏自己的受击血迹，并且亮度正常。早先在其他 Karin PAK 上的一次尝试把材质移到了能出血的母材质上，结果角色变得很暗。
Karin_Y r8 已经在用能出血的母材质（`Character_Detail`、`Character_Player_Default`、`BloodIntensity=1`），贴图也是自己正确打包的，
所以本案没有改任何材质、母材质或贴图。共享合同见[技术合同](../TECHNICAL_CONTRACTS.md) §4.7。

## 过程

| 候选 | 单一变量 | 结果 |
| --- | --- | --- |
| r9 | 给全部 9 个 Karin 网格加 UV2 流：UV1 的岛按世界面积缩放，以 0.0025 的间隙按行（shelf packing）排布，隐藏的兼容子网格 UV2 = 0；借来的 Ashley 湿身遮罩（经 UV2 采样）设为 `NullWhite` | `runtime-rejected`：用户走进一群敌人中挨打，没有血 |
| r10 | 在 23 个服装 / 脸部 PFB 里，把前 N 个 `MaterialParam(RecordSys_rtt)` 从隐藏的原生材质名改成可见的 Karin 材质名（身体：Skin、Fabric、MetalDark、MetalBlue；脸：Skin） | `runtime-confirmed`：可见血迹，亮度不变 |
| r11 | 同样的 23 个 PFB 里，`ReLibMarkStampController.IntervalFrameR/G/B/A` 从 24 改为 240（各 8 字节） | `offline-accepted`；预计淡出慢约 10 倍，污渍和湿身也一样 |

## 可复用的教训

| 分类 | 教训 |
| --- | --- |
| `invariant` | 出血需要四环：母材质槽、UV2、PFB 名称绑定、Stamp。缺 UV2，和名称绑定指向隐藏材质，在游戏里看起来一模一样（都没有血），所以改任何东西之前，四环都要查一遍。 |
| `invariant` | 记录绑定按材质名，不按索引。隐藏的兼容子网格保留原生名字（游戏逻辑查找需要），会把绑定从可见表面上悄悄抢走。 |
| `build-sensitive` | 有 `RecordSys_rtt` 槽：`Character_Detail`、`Character_Player_Default`。没有：`Character_Hair`、`Character_ReflectiveTransparent`、`Character_FakeGem`、`Env_Default_Emissive`。 |
| `case-derived` | Leon 的原生头发 PFB（`cha000_21`）没有 Stamp 和记录组件；原生 Leon 的头发也从不显示血迹。头发出血需要换母材质并新增 PFB 组件；没有尝试。 |
| `case-derived` | Mod 不带其 MDF 的 PFB（替代服装变体）被跳过：原生 MDF 里没有可绑定的 Karin 材质。 |
| `case-derived` | 不淡出的脸部变体 `cha000_11` 用间隔 240、update 0、operand 0，是一个原生的「更慢或冻结的记录层」示例。 |
| `reference-inferred` | 早先变暗，是因为把一张被转换器绑在 Env NRRC 槽里的 Character 布局 NRMR（B = 0，光滑度在 A）直接重新绑进了 `Character_Player_Default`：原生 Character NRMR 的 B 接近 1。原生贴图统计和修复见[出血翻新批次](BLOOD_REFURBISH_BATCH.md)；尚未实机检查。 |

## 部署说明

实机测试用一个单文件 `re_chunk_000.pak.patch_007.pak`（KPKA v4，raw deflate），在游戏关闭时换入，然后核对哈希。Fluffy ZIP 带的是同一棵暂存树。
