# 工具链与工作区

## 1. 工具分工

| 工具 | 用途 | 要注意的 |
| --- | --- | --- |
| Blender LTS | 源模型审计、形态键烘焙、骨架 / 权重编辑、预览渲染 | 固定版本，插件行为可能随版本变化 |
| Blender Source Tools | 导出 SMD、VTA、DMX | 单位和 armature data 的缩放要专门检查 |
| SourceIO | 导入并独立检查 MDL / VTF / VMT | 只用来检查，不是本流程的 Source 1 导出器 |
| Crowbar | 反编译受支持的 MDL，查看 QC / SMD | 不是所有版本都能解，曾遇到 v53 只读出 header |
| `studiomdl.exe` | 编译 MDL / VVD / VTX / PHY | 必须来自目标 L4D2 安装和分支 |
| `vtex.exe` | 编译 VTF | L4D2 分支在尺寸、标志位和临时 `.pwl.vtf` 上有自己的行为 |
| `vpk.exe` | 构建和列出 VPK | 能列出不等于包内文件和 loose 目录一致 |
| HLMV | 快速检查模型、动画、hitbox 和物理 | 可能从挂载路径加载同名的原版模型 |

Karin PT 项目试过 Blender 4.2.23 和 4.5.12，最后固定在 4.5.12 LTS；Blender Source Tools 3.4.x、SourceIO 5.5.4、Crowbar 0.74。
这些是复现信息，不是长期推荐版本，新项目开始时重新确认当前稳定的组合。

## 2. 用游戏自带的编译器

各个 Source 1 游戏和分支的模型版本、shader、打包细节都不同。只用目标 L4D2 安装目录里的：

```text
bin/studiomdl.exe
bin/vtex.exe
bin/vpk.exe
bin/hlmv.exe
```

不要用 Garry's Mod、CS:S、Source SDK Base 或其他游戏的 StudioMDL 代替。记录 Steam build ID、可执行文件版本和 SHA-256。

## 3. 挂载顺序

原生资源的有效版本不一定在 `left4dead2/pak01_dir.vpk`。观察到的优先级是：

```text
update -> dlc3 -> dlc2 -> dlc1 -> base -> hl2
```

审计目标角色前先读当前的 `gameinfo.txt`，按实际的 SearchPaths 找最先命中的 QC / MDL / VMT。不要只解包 base 的 VPK。

## 4. 目录结构

```text
project/
  src/                 # 人工维护的源头数据
    scripts/
    qc/
    runtime/
  references/          # 哈希锁定的原生 / 社区参考
  tools/               # 固定版本的工具或其版本清单
  work/                # 可重建的中间产物
    compile_sandbox/   # 带 gameinfo.txt 的隔离游戏根
    material_build/
    release_<candidate>/
  build/               # 可交付的候选或稳定构建
  reports/             # JSON、Markdown、截图、哈希
  docs/
  PROJECT_STATE.md
  source-lock.json
```

`work/` 可以重建，但没确认候选清单之前不要批量删。

## 5. Source 单位

```text
1 Source unit = 1.905 cm = 0.01905 m
1 m = 52.49343832020997 Source units
```

Blender Source Tools 最常见的错误是只设 `armature.scale`：根骨看似正常，子骨的局部平移还是米。正确的换算步骤和验证见
[骨架与比例](03-rigging-retargeting-and-proportions.md) §6。

## 6. 隔离编译沙盒

`compile_sandbox` 至少包含：

```text
gameinfo.txt
models/
materials/
```

QC 用目标相对路径，StudioMDL 的 `-game` 指向沙盒。好处：

- 不污染正式安装；
- 固定 include 和材质的搜索范围；
- 给 HLMV 一个可重复的加载环境；
- 用唯一的预览别名排除原版同名模型被误加载。

编译需要的游戏本体资源（`$includemodel` 的 MDL / ANI、`survivors_it_shared.vmt` 等）只进沙盒，发布包要拒收它们。

## 7. Windows 与同步盘

- **百度同步盘可能在 VTEX 退出后继续占用输出文件。** 删除和写回 VTF 时做有限重试，例如 121 次、每次 0.25 秒，总共约 30 秒。
- **同步客户端会生成冲突副本**（如 `*_冲突文件_*.vtf`）。严格的闭包检查要把它们当清单外的多余文件报错；先保全并记下哈希，
  再在新的输出目录重建。不要自动删掉未知的冲突文件后接着从原目录发布：Riptide 就是靠闭包检查拒绝了带冲突副本的旧输出树。
- **工作区换盘符或换机器时**，旧的锁文件和报告是历史快照，不原地改写，处理方法见
  [参考与源文件审计](02-reference-and-source-audit.md) §1。
- **只清理已解析、确认位于项目内的路径。**
- **Blender、HLMV 这类 OpenGL / DirectX 窗口难以自动化时**，可以用 `control-special-windows-apps` 技能截图和输入，先完整读它的
  `SKILL.md`。
- **保存 HLMV 的原始截图**，画面里要有窗口标题、模型名和当前 sequence。裁剪图只用于汇总，不代替原图。

## 8. 工具版本锁模板

每个项目至少记录：

```json
{
  "game_build_id": "<steam build id>",
  "blender": {"version": "<version>", "sha256": "<hash>"},
  "blender_source_tools": {"version": "<version>", "sha256": "<hash>"},
  "sourceio": {"version": "<version>", "sha256": "<hash>"},
  "crowbar": {"version": "<version>", "sha256": "<hash>"},
  "studiomdl": {"path": "<path>", "sha256": "<hash>"},
  "vtex": {"path": "<path>", "sha256": "<hash>"},
  "vpk": {"path": "<path>", "sha256": "<hash>"}
}
```

路径用来复现，哈希用来证明实际用的是哪个二进制。
