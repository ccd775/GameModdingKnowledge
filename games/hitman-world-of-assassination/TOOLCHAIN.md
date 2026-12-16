# 工具链与脚本职责

## 固定版本

2026-07 项目实际用的版本。这是历史快照，不是推荐的最新版；获取入口见 [工具来源](../../references/TOOL_SOURCES.md)。

| 工具 | 版本 | 用途 | 项目内路径 |
| --- | --- | --- | --- |
| RPKG Tool CLI / GUI | 2.34.0 | 解包 RPKG；PRIM 导出 GLB、贴图导出 TGA；从 GLB / TGA 重建 PRIM、TEXT/TEXD；检查 RPKG | `tools\rpkg-2.34.0\rpkg-cli.exe` |
| Simple Mod Framework（SMF） | 2.33.40 | manifest、packagedefinition patch、部署、load order、回滚 | `tools\simple-mod-framework-2.33.40\` |
| GlacierKit | 1.12.15 | 资源检索、实体编辑、路径 / 哈希检查 | `tools\glacierkit-1.12.15\PFiles\GlacierKit\GlacierKit.exe` |
| Blender | 4.2.23 LTS | 源模型规范化、重定向、权重、UV / 材质、GLB 导出与离线预览 | `tools\blender-4.2.23-windows-x64\blender.exe` |
| io_scene_glacier（Glacier 2 Blender 插件） | 项目审计副本 | 只读检查 PRIM / BORG 格式和材质约定 | — |

- **不用 `latest` 替换固定版本。** 换版本要重新做一次导入 / 导出和回环测试，因为 PRIM 重建的约束
  （meta、轴向、joint 名）是对 RPKG 2.34 确认的。
- **下载后记工具锁。** 记录来源 URL、文件哈希和实际可执行文件版本，写进 `work\model\audit\tool_manifest.json`，
  不能只写「latest」。
- io_scene_glacier 能读 weighted PRIM，不能写，只用于研究和只读检查。
- SMF 2.33.40 自带 `Third-Party\h6xtea.exe`，负责 packagedefinition 的 patch，不需要另装 Package Definition
  Patcher 或 XTEA 工具（[角色替换](CHARACTER_REPLACEMENT.md) §6.4）。

## 项目目录

| 目录 / 文件 | 内容 |
| --- | --- |
| `karin_D7-E4-04.blend` / `.fbx` | 源模型，只读 |
| `参考\chunk0patch1.rpkg` | 参考 Mod，只读 |
| `config\` | 构建配置：`karin_build.json`（v3，4096）、`karin_build_2048_stable.json`（v5，最终） |
| `tools\` | 下载的固定版本工具 |
| `work\` | 解包结果与中间文件；破坏性编辑只在 `work\model\` 下的副本上做 |
| `mod\` | SMF 源 Mod（`mod\Karin.D7E404\`） |
| `dist\` | 最终交付 |

游戏目录是 `<steam-library>\steamapps\common\HITMAN 3`，资源在其下的 `Runtime`。

## 项目脚本

脚本的职责可以复用；路径、资源 ID 和目标常量是本项目专用的。

| 脚本 | 职责 | 便携包 |
| --- | --- | --- |
| `scripts\blender\extract_packed_images.py` | 从 `.blend` 提取内嵌贴图 | — |
| `scripts\blender\build_karin_six_slot.py` | 从重定向后的工作副本生成六槽生产 `.blend` 和 GLB | — |
| `scripts\build_texture_atlases.py` | 按配置生成确定的贴图图集 | — |
| `scripts\validate_prim_glb.py` | 检查 GLB 的几何、joint、材质、边界和 meta 是否满足 PRIM 重建要求 | 有 |
| `scripts\compare_prim_roundtrip.py` | 重建前后的 GLB 按骨名比较 | 有 |
| `scripts\rebuild_text_resources.py` | 从图集重建 TEXT/TEXD | 有 |
| `scripts\deployment_preflight.ps1` | 部署前后检查游戏版本、备份、目标路径和回滚安全 | — |
| `work\entity-migration\build_entity_migration.py` | 生成并校验当前 TBLU/TEMP 的实体补丁 | — |
| `work\smf-packaging-review\verify_smf_package.py` | 校验 SMF 源 Mod / 安装副本的文件树 | — |
| `tools\download_github_asset.ps1` | 下载固定版本的工具资产，供工具锁使用 | — |
| `tests\` | 16 个 Python 单元测试：`python -m unittest discover -s tests -v` | — |

便携包里的三个脚本用法见 [杀手 WOA 便携包](../../portable-kits/hitman-world-of-assassination/README.md)。

## 构建顺序

1. 提取参考包和当前 Runtime 的资源，列出哈希、类型、依赖和所属。
2. 审计 `.blend`，只烘焙确定要的形态键状态，做出到目标骨架的映射。
3. 按载体的轴向和节点名导出 GLB，带全部骨骼影响。
4. 重建 PRIM / TEXT / TEXD，解码结果，对照几何、材质、骨架和边界。
5. 组装 SMF 源 Mod，只经 SMF 部署，再独立解包生成的补丁核对。
6. 在一个明确的服装 / 关卡矩阵里实测；没测的动作照实记录，不从静态加载成功推断。

每一步的参数和完成标准见 [角色替换](CHARACTER_REPLACEMENT.md)。

## 参考资料

- Glacier Modding 的 suit modding 指南：<https://glaciermodding.org/docs/modding/hitman/guides/suitmodding/>
- Glacier 2 Blender 插件：<https://glaciermodding.org/docs/modding/hitman/tools/blender/>
- RPKG Tool：<https://github.com/glacier-modding/RPKG-Tool>
- Simple Mod Framework：<https://github.com/atampy25/simple-mod-framework>
- GlacierKit：<https://github.com/atampy25/glacierkit>

这些资料用来理解工具和格式；最终判断以当前游戏文件、参考包和回环测试为准。
