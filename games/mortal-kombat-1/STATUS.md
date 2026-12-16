# 公开快照与证据边界

整理日期：2026-09-15。历史游戏基线为 Steam build 17941244；更换 build 后须重新提取原生合同。以下为维护者项目记录与用户反馈的整理，本次公开迁入只重新执行合成/便携性检查，没有重新运行游戏。

2026-12-16 追加了 2026-11-21 至 12-02 的记录：物理 + 表情翻新，以及两个从零构建案例。这次只整理文档并运行公开检查，没有运行游戏，也没有重跑构建。

| 案例 | 当前记录 | 不可推导的结论 |
| --- | --- | --- |
| Nyako Normal → Sindel | 用户接受贴图、原发隐藏、腿部修正版 | 不代表所有动画/皮肤/断肢通过 |
| PicodraTech | Tanya/LiMei pelvis-flat-v9、Mileena head-hide-v10曾接受；最新尾部三者tail-v11及Kitana tail-v2获接受 | 尾形恢复不是新增独立物理 |
| Riptide | Ermac v7、Noob v6、Ashrah v5当前可见效果接受 | 不跨角色统一覆盖版本/材质 |
| Karin Y | Rain/Smoke/Scorpion v9当前可见效果接受 | Rain Gear001_A/B/C是手杖；不能作为衣物隐藏 |
| Karin Chrome | Reiko/Liu Kang v6b接受；首次v6因Cook旧资产废弃 | 刚性掌面回退不是通用逐指方案 |
| UnendingFlame | Sektor/Kenshi/Cyrax v9接受肩线等可见效果 | 不按旧v8斜肩日志重修；保留接受的附属物隐藏 |
| Wasakura | 三角色v5获“脖子好了很多”反馈 | 45%跨度/约5cm不是跨角色常量 |
| 9b3d | T1000 v8曾正常，后在未切换装备/调色板、预览前18位角色后再次灰色颗粒；安装hash仍匹配v8。其它三角色v5b，腰部保持接受状态。2026-11-22 pg 1.1.0 改走原生槽名与已登记图集路径，agent实机滚完选人首行及对战中未再发灰 | 1.1.0只有agent观察（E3），用户未签收；不能宣称长期稳定，见[材质补丁](NATIVE_MATERIAL_PATCHING.md#t1000-历史接受后复发继续追查装备赋材质) |
| Umbrella | Homelander/Conan v8获“其他都还好，柯南的武器被意外隐藏了”；材质/身体/胯部当前可见效果接受。2026-11-22 Conan v9-weapon三件套逐字节进入pg 1.1.0并安装，agent实机在选人、对战和攻击中看到剑 | 武器恢复只有agent观察（E3），用户未签收 |
| 物理 + 表情翻新（pg 1.1.0，29角色） | 安装器verify通过；2026-11-22 agent实机看过Ghostface的脸、T1000贴图、Liu Kang腋下、Conan的剑、Kung Lao袖子、Quan Chi选人 | agent观察不等于用户签收；多名角色肩宽偏宽偏方为九月固有，Kenshi两层修正试点待用户判断，见[肩线](SHOULDER_CONTOURS.md#2026-11-翻新批次权重改不了肩宽两层修正试点)、[物理与表情](PHYSICS_FACE.md) |
| Karin Original 李梅 1.0.0 | 物理 + 表情于2026-11-21获用户实机验收 | 同管线另外五人未进游戏 |
| Ichel → Nitara（私有许可） | v4（部署包3.1.0 / 2.1.0）已安装，离线门禁通过，待实机复看 | 全LOD头发隐藏、耳朵与刘海改chest空间都只有离线证据；联网从未带mod测试，联网前卸载。见[案例](cases/ICHEL_NITARA.md) |
| Karin Wasakura（original源）→ Kitana（私有许可） | v2已安装，离线门禁通过，待用户复测 | 裙子跟腿后100°以上高踢仍预测会穿入；与九月Wasakura三角色不是同一条线。见[案例](cases/WASAKURA_KITANA.md) |

入口：[案例目录与流程](README.md)、[Umbrella与包依赖故障](cases/UMBRELLA_HOMELANDER_CONAN.md)、[9b3d调查](cases/9B3D_QUAD.md)、[Ichel → Nitara](cases/ICHEL_NITARA.md)、[Karin Wasakura → Kitana](cases/WASAKURA_KITANA.md)。

两个从零案例的源模型都只限私人使用，禁止再分发。本仓库只记录方法和测量，不含能还原模型的数据；它们的部署包也只在用户自己的电脑上使用。

历史文章中的“最终”“接受”“待测”必须连同上述后续反馈阅读。保存原机器报告，再追加新反馈和安装hash；不得把历史记录改成从未发生失败。

## 公开文件与本地证据

本目录包含原创文档、参数化源码、合成测试与空项目模板。原模型、游戏chunk、Cook/安装三件套、截图、私人验收JSON和角色专属硬编码脚本均不包含。文中反引号内的 `MK1/...`、`Work/...`、`SOP/...` 是原工程的证据名称，不是本仓库可下载路径，也不能据此执行命令。

公开工具入口为 [scripts/README.md](scripts/README.md)；已迁入脚本哈希见 [PROVENANCE](../../portable-kits/PROVENANCE.json)。其余本机证据说明见 [来源索引](../../SOURCE_REFERENCES.md)。二进制偏移、骨数、chunk ID、通道值和尺寸均属于各案例的观测值，需要在新输入上重测。
