# Agent 入口（黑旗 记忆重置）

先读 [README](README.md)，再按当前问题进入对应文档。通用流程见 [核心流程](../../references/CORE_WORKFLOW.md)。
本目录只提供方法和被证伪的假设；构建脚本和项目状态在私有项目工作区。

## 接手一个新任务前

1. 核对 Steam 的 BuildID（本目录最后的快照是 `24833802`），以及 `ACBlackFlag.exe`、`DataPC_boot.forge`、
   `DataPC_boot_patch_01.forge` 的指纹。build 变了就重新提取目标资源，复核资源 ID、TOC 行和 BMS 压缩参数
   （[格式研究](FORMAT_RESEARCH.md) §1–§2）。
2. 1.6.1 是对已有替换的一处局部修复。做新的角色替换，仍要对目标 Forge、Skeleton、Mesh、Material 和工具版本做完整清点。
3. 确认游戏目录的当前状态：boot 追加了哪些条目、哪些 TOC 行被改指向、patch_01 有没有被改、有没有激活的
   `DataPC_boot_patch_02.forge`。从 1.5.2 起本项目写的是 boot（和 patch_01），不是 patch_02。
4. 确认上一版的精确回滚点还在：原 TOC 行的备份、完整的原版 boot 备份。
5. 一版只改一类东西（几何、贴图、材质、阴影、可见性），否则实机反馈无法归因。

## 硬性规矩（本项目已付过学费）

- **只反转三角形索引顺序，法线切线不动。** BFR 的正面约定与 glTF 相反，不反转就整片发黑。
- **每个 Mesh 只用一个 primitive。** Y 拆成两个 primitive，离线全过，游戏里头发和布料被拉满全身：游戏不按 `min_index` 当基顶点。
- **不改目标 Skeleton，MeshBone 的 759 个槽全保留。** 326 个 CRC 匹配槽写当前 Skeleton 的 inverse bind，其余 433 个原样。
- **贴图参数照抄 [角色替换](CHARACTER_REPLACEMENT.md) §4.3–§4.4。** diffuse 漏了 `-srgbi` 会把 sRGB 套两次；作者法线全强度和
  0.25 强度在游戏里都斑驳，默认用平坦的 `BC5_SNORM` 法线。
- **Material 字段按 EXE 的描述符映射（`0x65` / `0x67` / `0x68`），不按 AnvilToolkit。** 它的 Material 序列化器不支持 BFR，
  按它猜出的「flag 14 = `IsAtlasMaterial`」是错的。
- **不要全局关投影。** AO 关掉 Material 的不透明投射后，角色的正常投影被破坏。保持 Mesh0 投影、Mesh1 不投影、flag12=1、flag14=0。
- **贴地以参考 mod 编译后的鞋底接触面为基准。** X 用自己历史版本的最低点，差了约 77.57 mm。不为贴地去动骨架、枢轴、IBM 或权重。
- **要隐藏原生部件，先查服装实例自己的可见性规则。** AX 清了 182 行共享面部表，NPC 头部消失、Karin 的口腔还在；AV 置空头部主表，
  眼睛跑到胸前。共享表、共享 Material、头部主表都不碰；离线断言再多也证明不了只影响玩家。
- **BuildID `24424450` 起不用独立 `patch_02`，改向 boot 已有行追加改指向。** AJ、AK 都启动失败。编码前先证明参数能逐字节复现原条目
  （本作是 Mermaid level 7）；同 ID 在 patch_01 有更高优先级的行就一起改（只改 boot 的 `0x24BBCF837FF` 不生效）。
- **boot 事务先追加、`fsync`、读回，再改行；失败就恢复行并截断。** 这是 1.5.2 之后每一版都能精确回滚的前提。游戏更新后不要绕过旧
  安装器的版本检查，也不要覆盖 Steam 更新的文件，写针对新 build 的恢复脚本。
- **脚本不启动、不操作、不结束游戏，安装器不杀用户的会话。** 实机测试由用户手动做；输入桥只在用户授权输入控制时用。
- **严格校验参数传全、输入用权威路径、不从旧候选整目录拷东西。** AI 第一次漏传根目录，少了两项检查，报告被隔离；严格校验绑定
  输入路径；整目录复制或以 T / U / 1.2 为底图会悄悄冲掉已接受的修正。
- **不要声称实机通过。** 离线全绿是 `offline-accepted`；安装和读回只说明文件完整；能进游戏是 `runtime-load-pass`；
  `runtime-confirmed` 只来自用户在具体范围内的确认。

## 报告口径

结论归到 `invariant` / `build-sensitive` / `case-derived` / `hypothesis` / `rejected` 之一。实机结果和文件校验分开记录；没测的
项保持「未测」，部分范围的私用发布只在用户明确停测并接受残余风险时才做。历史失败不删除，后来的证据只用来收窄旧结论，并写明
取代关系（例如 Material flag 14 的旧结论被 EXE 描述符映射取代）。
