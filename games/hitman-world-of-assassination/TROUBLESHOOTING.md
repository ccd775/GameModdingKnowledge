# 排障手册

数值和资源 ID 是游戏 3.270.1、RPKG Tool 2.34.0、SMF 2.33.40 下的快照。§ 编号指 [角色替换](CHARACTER_REPLACEMENT.md)。

## 症状定位表

| 症状 | 成因 | 处理 | 证据级 |
| --- | --- | --- | --- |
| 游戏运行约 71 秒崩溃，allocator abort 在 TEXT 流式释放路径 | 图集升到 4096，但 36 个 `hash_size_in_video_memory` 仍是 2048 载体的值 | 图集、mip 和 meta 退回载体原生的 2048 / 12 mip（§5.3） | `runtime-rejected`（v3） |
| 字段改对后约 36 秒崩溃，形态是 XAudio 回调虚表损坏 | 未定；与 v5 只差 4096 图集和 mip | 同上；退回原生尺寸后三次运行都正常退出 | `runtime-rejected`（v4）；v5 `runtime-load-pass` |
| 游戏里模型横躺 | glTF 导出开了 `+Y Up` | `export_yup=False`；不对载体额外旋转或 Apply Transform（§3.3） | RPKG 2.34 源码与回环确认 |
| 跨关卡加载崩溃 | 初始服装的角色资源不在 `chunk0` | 全部资源放进 `content\chunk0` | 已知约束 |
| 几何没改，回建后权重仍有小量变化 | RPKG 把四个 byte 权重一起量化、归一化 | 最终 PRIM 只重建一次（§4.1） | `offline-accepted` |
| 回环比较里 raw joint index 或浮点权重对不上 | RPKG 会重排 skin 的 joint 顺序并量化权重 | 按 joint 名比较；阈值见 §4.3 | `offline-accepted` |
| 单独的最终 PRIM 导不出 GLB | 导出需要它的 BORG | 与可见 BORG 一起放进临时 `chunk0` 打包后再导出（§4.3） | `offline-accepted` |
| 重新打包后整份 `.meta` 的哈希变了 | RPKG 重算 package offset、packed size 和 final size（offset `8..10`、`32..34`） | 只比资源身份、引用表、依赖 flags / hashes、内存字段和 offset 40 | `offline-accepted` |
| textured 预览 GLB 报颜色属性 `fail`、6 个 warning | 预览导出器不输出 specular，省略 `COLOR_0` | 改用 non-textured 导出核对顶点色（§7.2） | `offline-accepted` |
| 部署后的预检报 blocker | 检测到 SMF 管理的 patch300 和变了的 packagedefinition | 已部署时的预期结果，不是部署失败 | 工具层 |
| 启动后只看到 Launcher | Launcher 等待点 Play | 由用户点 Play；Launcher 还活着不等于游戏已启动 | 工具层 |
| 瞄准时左侧视野被挡得比 47 多 | Karin 的头更大、头发更长 | 未处理，记为 0.1.0 的已知限制 | 实机运行（run 3） |
| ClothA / ClothB 的发光标记不随光照自发光 | `basic_discard` 角色 MATE 没有可用的 emissive sampler | emission mask 用 Screen、强度 0.4 烘进 diffuse，只保留颜色 | 设计如此 |
| FBX 输入少了 `Dots Stroke` 材质、46 根骨尾端变了 | FBX 导出丢失信息 | 以 `.blend` 为准，FBX 只作故障恢复 | `offline-accepted` |

## 容易弄错的地方

- **纹理组从 `x0` 数。** PRIM 的 raw material ID `1..6` 是依赖下标（dependency 0 是 BORG），对应 MATI 和
  纹理组 `x0..x5`。按哈希尾号去对会错成 `x1..x6`（§1.2、§5.1）。
- **`x6` 也要打包。** 可见网格不用 group `x6`，但它在依赖闭包里；3 TEXT + 3 TEXD 用参考包原件。
- **meta 要成套。** RPKG 2.34 重建 weighted PRIM 时，`metas\` 里的 `HASH.PRIM.glb.meta` 和 `HASH.PRIM.meta`
  两个都要，只复制前者不够；重建 TEXT/TEXD 时，`.TEXT.tga.meta`、`.TEXT.meta` 和对应的 `.TEXD.meta` 缺一不可。
- **cutout 边缘要在游戏里看。** diffuse（头 `0x49`，RPKG Tool 报为 `DXGI_FORMAT_BC2_TYPELESS`）的编码路径会把
  中间 alpha 二值化，头发和脸部的边缘只能在游戏近景和多种光照下判断；0.1.0 还没看过。

部署、配置和回滚上的注意事项（packagedefinition 基线、`config.json` 只改字段、不删整个 `Mods`）见
[Agent 入口](AGENTS.md) 和 §6。

## 已被否定的做法

- **用 Glacier 2 Blender 插件做完整角色**：它能读 weighted PRIM，不能写（§4）。
- **只改骨名套用目标骨架**：源与目标的同名骨为 0，必须完整重定向。
- **直接复用参考包的实体层**：它是旧版本的实体层，改用当前 TEMP/TBLU 的 QuickEntity 补丁（§1.3）。
- **4096 图集只修 `hash_size_in_video_memory`**：v4 静态完全正确，运行时仍崩溃（§5.3）。
- **再装 Package Definition Patcher / XTEA**：SMF 已经做了，再 patch 一次只会多一个写入者（§6.4）。
- **以 Agent 47 的 S3 骨架为最终骨架**：已放弃，经过见 [案例](cases/SIGNATURE_SUIT.md) §1。
