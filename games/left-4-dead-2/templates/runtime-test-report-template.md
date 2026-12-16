# L4D2 实机测试记录

一次测试一份，保存在项目里。结论（版本、日期、谁测的、测了什么、没测什么、证据级）回填到 `PROJECT_STATE.md`
的版本表和案例的版本表。

## 候选

- 候选 ID：`<id>`
- VPK 路径：`<path>`
- VPK SHA-256：`<hash>`
- 游戏 build ID：`<id>`
- 测试时间：`<时间 / 时区>`
- 测试者：`<用户 / agent>`
- 测试方式：`<用户手测 / 自动化 / 混合>`
- 上一次测试：`<版本 / 日期，或无>`

## 环境

- 地图 / 章节：`<map>`
- survivor：`<target>`
- 运行时变体：`<普通 / Bride / light / DLC，或目标路径>`
- 其他启用的 addon：`<列表或无>`
- 图形设置和光照：`<details>`
- 第一 / 第三人称：`<view>`
- 运行时 VPK 文件名：`<name.vpk>`
- 文件名 / stem 的字符数和编码后字节数：`<counts>`
- `addonlist.txt` 的状态和编码：`<state / encoding>`
- 是否完整退出并重启：`是 / 否`
- `show_addon_load_order` 输出：`<文件或输出>`
- `show_addon_metadata` 输出：`<文件或输出>`

## 覆盖范围

- 这次测了：`<版本、问题链、动作和场景>`
- 没测、不能从「通过」推出来的：`<...>`

## 测试矩阵

| 场景 | 结果 | 证据 | 备注 |
| --- | --- | --- | --- |
| 候选确实挂载 | `pass/fail` | `<控制台 / 画面>` | 和菜单里的勾选状态分开记 |
| 世界模型替换 | `pass/fail` | `<file>` | 是否还是原版 survivor |
| 地图载入 / 重复载入 | `pass/fail` | `<file / dump>` | 崩溃时记下模块和偏移 |
| idle / walk / run / crouch / jump | `pass/fail` | `<file>` | |
| 肩 / 肘 / 腕或髋 / 膝 / 踝的关节链 | `pass/fail` | `<file>` | 有没有多出一段、反向弯曲、袖子 / 服装滞后 |
| injured / incap / ragdoll | `pass/fail` | `<file>` | |
| 第一人称长枪 | `pass/fail` | `<file>` | idle / fire / reload / shove |
| 第一人称手枪 / 双枪 | `pass/fail` | `<file>` | idle / fire / reload / shove |
| 第一人称近战 | `pass/fail` | `<file>` | swing / shove |
| 医疗、药品、投掷物、携带物 | `pass/fail` | `<file>` | 各类 viewmodel |
| 腕口 / 掌心 / 手指 / 肩口 | `pass/fail` | `<file>` | 左右、极限动作、不同 FOV |
| 袖套 / 腕饰 / 武器穿插 | `pass/fail` | `<file>` | |
| 总身高 / 头顶高度 | `pass/fail` | `<file>` | 和明确的基线比较 |
| reference / rest 腿链 | `pass/fail` | `<file>` | 排除 corrective 把腿链压短 |
| idle / aim 的自然屈膝 | `pass/fail` | `<file>` | 区分动画自带的姿势和额外屈膝 |
| 脚在鞋内 | `pass/fail` | `<file>` | 几何 / 形态键 |
| 鞋底接地 | `pass/fail` | `<file>` | bind / idle / walk / run / crouch 分开记 |
| 多变体的 root / 接地一致 | `pass/fail/不适用` | `<file>` | 同一角色的多个目标不应只有一个悬空或偏移 |
| 表情 / 眼睛 / 嘴 | `pass/fail` | `<file>` | |
| 头发 / 耳朵 / 尾巴 / 衣摆 | `pass/fail` | `<file>` | |
| Boomer 污渍覆盖全部表面 | `pass/fail` | `<file>` | |
| 普通微光 | `pass/fail` | `<file>` | |
| 作者发光区域 | `pass/fail` | `<file>` | |
| 连续透明 | `pass/fail` | `<file>` | 帽檐 / 薄纱 / 衣摆，以及排序 |
| alpha-test 切边 | `pass/fail` | `<file>` | 发丝 / 硬边 |
| 血迹 / 燃烧 / LOD | `pass/fail` | `<file>` | |

## 失败详情

- 现象：`<看到了什么>`
- 最小复现：`<steps>`
- 期望：`<expected>`
- 实际：`<actual>`
- 第一次出现的时间 / 动作：`<details>`
- 原始截图 / 录像：`<路径>`

## 分析

- 直接证据：`<facts>`
- 最初的假设：`<hypotheses>`
- 已排除：`<项和证据>`
- 确认的根因：`<根因或待定>`

## 后续

- 要改的源头文件：`<file>`
- 最小重建范围：`<阶段>`
- 复测条件：`<conditions>`
