# PROJECT_STATE

复制到项目根，每轮更新。新接手的 agent 读完本文件，应该知道当前用哪些输入、哪个候选、下一步做什么。
证据级用本库五级：`reference-inferred` / `offline-accepted` / `runtime-load-pass` / `runtime-rejected` /
`runtime-confirmed`。

## 当前目标

一句话：目标 survivor、角色源模型、当前阶段。

## 权威输入

| 类型 | 路径 | SHA-256 | 用途 |
| --- | --- | --- | --- |
| Blend | `<path>` | `<hash>` | 几何 / 骨架 / 形态键 |
| VRM | `<path>` | `<hash>` | spring / collider 意图 |
| 原生目标 | `<path or report>` | `<hash>` | 游戏接口 |
| 参考 mod | `<path>` | `<hash>` | `<具体用途>` |

## 固定工具

| 工具 | 版本 | SHA-256 | 路径 |
| --- | --- | --- | --- |
| Blender | `<version>` | `<hash>` | `<path>` |
| StudioMDL | `<version>` | `<hash>` | `<path>` |
| VTEX | `<version>` | `<hash>` | `<path>` |
| VPK | `<version>` | `<hash>` | `<path>` |

## 角色与动画合同

| 合同 | 当前选择 | 来源报告 | SHA-256 或有序摘要 |
| --- | --- | --- | --- |
| 输出槽位 | `<survivor / path>` | `<原生审计>` | `<hash>` |
| 槽位接口 | `<手臂 / HUD / attachment / hitbox / 物理>` | `<report>` | `<hash>` |
| 角色 rest 骨架 | `<自定义 reference>` | `<report>` | `<hash>` |
| bind 路线 | `<target-fit mesh 或 source-fit skeleton>` | `<pivot / 边长报告>` | `<hash>` |
| bind 基准合同 | `<核心旋转 + pivot + 父级合同>` | `<report>` | `<来源哈希 / 骨轴检查>` |
| 几何 bind 位移 | `<source-fit 残差或 target-fit 变换>` | `<逐角点报告>` | `<moved / mean / max>` |
| 主动画族 | `<Zoey / TeenAngst 或已证明的例外>` | `<report>` | `<有序 include>` |
| corrective 基准 | `<reference SMD>` | `<report>` | `<hash>` |
| 本地姿态 sequence 分工 | `<reference / CustomModel / ragdoll 或目标的对应项>` | `<编译后报告>` | `<帧数 / 位置来源 / 旋转来源>` |
| light 运动合同 | `<严格对比（诊断）+ 相对 bind（硬性检查）>` | `<report>` | `<覆盖范围>` |
| procedural 合同 | `<world / light 一致 + 折叠链根部>` | `<report>` | `<hash>` |
| sequence 合同 | `<成功的合同>` | `<report>` | `<总数 / 去重数 / 重复项 / flags>` |
| 接地校正 | `<数值和单位>` | `<测量报告>` | 唯一来源：proportion-target 的 Pelvis local Z |
| 多变体 root 一致 | `<规范参考 / Pelvis / 核心骨 / 全骨 / root 相等，或不适用>` | `<report>` | `<各目标的来源 / 哈希>` |

## 当前候选

- 候选 ID：`<id>`
- 状态：`working` / `current` / `superseded` / `rejected`
- VPK：`<path>`
- SHA-256：`<hash>`
- 候选清单：`<path>`
- 最高证据级：`<五级之一>`
- 静态检查：`pass` / `fail` / `pending`
- 编译后 VVD / VTX 映射检查：`pass` / `fail` / `pending`
- HLMV：`pass` / `fail` / `pending` / `unavailable`（对照组一起失败）
- 实机：挂载 `<状态>`；世界模型视觉 `<状态>`；第一人称武器 `<状态>`（未测写 `pending-user-test`）
- 已知坏候选负对照：`<候选哈希 / 报告 / 预期失败的检查 ID>`
- 复用的组件：`<组件 / 来自哪个候选 / 本轮哈希相等证明>`

## 已通过

- `<有证据的项>`

## 当前失败 / 阻塞

- 现象：`<symptom>`
- 证据：`<截图 / 报告 / 日志>`
- 已确认的根因：`<根因或未知>`
- 要改的源头文件：`<file>`

## 未验证的假设

- `<假设，以及需要什么证据>`

## 下一步（只写一个动作）

```powershell
<exact next command>
```

预期输入：`<路径 / 哈希>`

预期产物：`<路径>`

成功条件：`<可以机器检查的条件>`

## 不要做

- 不改原始输入，只在派生文件上操作。
- 不从目录里的所有 VPK 猜当前候选，以候选清单为准。
- 上游检查失败时不跑下游。
- 不把项目实测参数当成通用值。
- 不回头改历史清单来补记发布后的实机结果，实机结果记在下面的版本表里。

## 版本表

| 版本 / 候选 | 日期 | 改动 | 证据级 | 测试范围与结果（谁测的、测了什么、没测什么） |
| --- | --- | --- | --- | --- |
| `<id>` | `<YYYY-MM-DD>` | `<change>` | `<level>` | `<scope / result>` |
