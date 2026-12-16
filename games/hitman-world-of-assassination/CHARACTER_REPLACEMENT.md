# 角色替换：Karin → Signature Suit

资源 ID、骨数、尺寸和字段值都是 `build-sensitive` 或 `case-derived` 快照：游戏 3.270.1，源模型
`karin_D7-E4-04`，参考包 `chunk0patch1.rpkg`。命令里的相对路径以项目根目录为准，游戏目录写作
`<steam-library>\steamapps\common\HITMAN 3`，工具路径见 [工具链](TOOLCHAIN.md)。

## 1. 目标与资源

只替换 Agent 47 的默认西装 Signature Suit，不覆盖任务伪装，与参考 Mod 一致。交付 SMF 源 Mod；
只在工具校验需要时才额外生成独立 RPKG。参考包是旧式 `chunk0patch1.rpkg`，只用来识别资源布局和可行的
替换策略；最终走 SMF，是为了降低游戏更新和与其他 Mod 冲突的风险。

### 1.1 取证

1. 用 RPKG Tool 导入参考包，列出全部资源的哈希、类型、依赖和删除列表。
2. 在当前 Runtime 里解析同哈希的资源，确认参考包是否还适配当前版本。
3. 找出 Signature Suit 的 charset、outfit TEMP/TBLU、身体 weighted PRIM、BORG、MATI、TEXT/TEXD、
   碰撞资源和 hitbox 相关资源。
4. 原版目标模型和全部依赖提取到 `work\carrier\original\`；参考包里对应的模型和依赖提取到
   `work\reference\extracted\`。两组都生成机器可读清单和 SHA-256。

完成标准：能回答参考包里每个文件替换了当前游戏的哪个资源、为什么要存在。覆盖关系按哈希和依赖判断，
不按文件名猜。

### 1.2 资源表（3.270.1）

| 资源 | PRIM | BORG |
| --- | --- | --- |
| 可见身体（weighted，取自参考包） | `00D11B968A0DA0AA` | `00BE1067BB335864` |
| 女性身体碰撞 | `009F932F166B84AA` | `00E6A8821E63B8BD` |
| 女性头部碰撞 | `0097F489BCD30E09` | `00BA47B9FA866AD2`（外部 BORG） |

当前 Signature Suit：TEMP `00FF8C6314EA882E`，TBLU `0046BB3BE76661CC`。

可见载体有 6 个视觉分区、235 个 joint。PRIM 的依赖表里，dependency `0` 是 BORG，`1..7` 是 MATI
`x0..x6`。六个分区的 raw material ID 依次是 `1..6`，这是依赖下标，所以可见槽位实际用 MATI `x0..x5`；
`x6` 不被可见分区使用，但仍在依赖闭包里。

### 1.3 实体补丁

参考包的 58 个非零外部依赖在当前 Runtime 里都还在，但它的实体层不能直接用：

- 覆盖的是旧 Knight TBLU `009E68E96BBF470A`，不是当前 TBLU；
- 漏了当前的 `knight_hair`；
- 重复使用实体 ID `806bb8a1909ee658`。

最终只用针对当前 Signature Suit 的 QuickEntity 补丁：
`mod\Karin.D7E404\content\chunk0\KarinSignatureSuit.entity.patch.json`。它用三个唯一实体 ID
`d7e4040000000001..3`，不出现旧 Knight TBLU。优先对现有 Signature Suit 资源做最小替换；只有需要新增
outfit 结构时，才做 charset / outfit / globaldata 的实体补丁。

```powershell
python work\entity-migration\build_entity_migration.py
```

`work\entity-migration\validation.json` 为 `status: pass`（20 项检查）才能继续打包。游戏版本或源资产变了，
不要沿用旧的实体索引：从当前 Runtime 重新提取 TEMP/TBLU，再跑一次。

部署后运行时 QuickEntity 的 body parts 恰好三项：Karin 可见 PRIM、女性身体碰撞、女性头部碰撞。

## 2. 源模型

- 输入以 `.blend` 为准（文件头 `BLENDER-v402`）。FBX 只作故障恢复：它丢了 `Dots Stroke` 材质，46 根骨的
  尾端也变了。两者不一致时以 `.blend` 为准。
- Karin：10 个网格、47,052 顶点、88,512 三角面、243 根形变骨、12 个材质；内嵌 17 张图
  （10 diffuse、5 normal、2 emission mask）。
- 只读载入 `.blend`，记录文件版本、对象、网格、骨架、动作、材质、图像、顶点 / 三角面数、UV、形态键和外部路径。
  所有改动都在 `work\model\` 下的副本上做：统一单位、轴向、对象变换和命名；去掉重复、不可见、无用的网格；
  修非法几何、法线、UV 和贴图路径；评估材质槽和贴图预算，需要时合并材质、重排 UV，并留下可复现的烘焙记录。
- 完成标准：没有缺失贴图、没有意外的负缩放、没有未应用的关键变换，并有完整的资产报告。
- 导出前烘焙当前可见的形态键，然后删除全部 morph target：`Body/Ahoge_big=1`、`Body/Hair_tail_volume_up=1`、
  `Body.003/Foot_OFF=1`、`Body.003/Toe_OFF=1`。

## 3. 骨架、权重与坐标轴

### 3.1 骨架

最终骨架是参考包可见载体的 235 关节女性骨架，配套的头 / 身体碰撞也沿用参考载体（§1.2）。
早期计划以 WoA 当前 Agent 47 的 S3 骨架为最终骨架，已放弃，经过见 [案例](cases/SIGNATURE_SUIT.md) §1。
Season 1 与 Season 2/3 的骨架互不兼容。

### 3.2 重定向与权重

- 源骨名与目标骨名完全相同的数量为 0，必须完整重定向，只改骨名不行。
- 初始身高比例估计 `1.383329` 只作起点；最终按头、肩、髋、膝、踝等关键点拟合。
- 自动转权重只是起点。逐个检查肩、肘、腕、手指、髋、膝、踝、颈、下颌，以及裙摆和头发区域；标准极限姿势下
  不能有明显爆点、关节断裂、未绑定顶点或错误的骨骼影响。
- 每顶点骨骼影响限制在载体支持的上限内，归一化，清掉零权重组。
- 至少做一个主 LOD；是否加 LOD 取决于载体结构和性能检查。
- 结果 `work\model\rig-prototype\karin_retargeted.blend`：目标 235 关节骨架，47,052 个原始顶点全部有权重，
  每顶点最多 4 个影响，已归一化。
- 长发和发尾刚性并入 head / pelvis 相关的权重，没有独立的二级物理。

### 3.3 坐标轴

以下四条用 RPKG 2.34 源码和真实回环确认过：

1. 不给载体额外旋转，不 Apply Transform。
2. 保留载体的 Armature、mesh parent 和 world matrix。
3. 把世界直立的 Karin 顶点写进载体 mesh local 时，用 `carrier.matrix_world.inverted() @ karin.matrix_world`。
4. glTF 导出关掉 `+Y Up`，即 Blender 参数 `export_yup=False`。打开的话，游戏里的模型会横躺。

## 4. 六槽 GLB 与 PRIM 重建

47 的可动画身体是 weighted PRIM。Glacier 2 Blender 插件能读不能写，所以走 RPKG Tool 的 GLB 重建：
它保留原资源的容器和骨骼数据，要求改过的网格名、骨骼影响和导出轴向与载体一致。

### 4.1 GLB 约束

- 文件名、`metas\HASH.PRIM.glb.meta` 和 `metas\HASH.PRIM.meta` 与载体完全配套。RPKG 2.34 重建
  weighted PRIM 时两个 meta 都要，只复制 `.PRIM.glb.meta` 不够。
- 恰好 6 个连续的 mesh datablock，后缀 `_0.._5`，每个只有一个 indexed triangle primitive；mesh / node
  名称保持载体要求的名字。
- 每个 mesh 的顶点数和索引能用 unsigned 16-bit 表示；所有顶点有权重，最多 4 个非零影响。
- 235 个 joint 的名称集合与载体完全一致，datablock 顺序不要求一致；不带 animation、morph target 和额外的 skin。
- 最终 PRIM 只重建一次：几何不变的 GLB 回建也会让权重产生小量的量化变化。

### 4.2 生成与重建

下面是这次的实际参数。现有 `production-final` 是冻结的证据，重新生成前先把三个 output / report
参数改到新的空目录。

```powershell
& tools\blender-4.2.23-windows-x64\blender.exe `
  --background --disable-autoexec work\model\rig-prototype\karin_retargeted.blend `
  --python scripts\blender\build_karin_six_slot.py -- `
  --config config\karin_build.json `
  --carrier work\reference\converted\reference-models\visible\00D11B968A0DA0AA.PRIM\PRIM\chunk0patch1.rpkg\00D11B968A0DA0AA.PRIM.glb `
  --output-blend work\model\production-final\karin_six_slot.blend `
  --output-glb work\model\production-final\00D11B968A0DA0AA.PRIM.glb `
  --report-dir work\model\production-final

python scripts\validate_prim_glb.py `
  work\model\production-final\00D11B968A0DA0AA.PRIM.glb `
  --carrier work\reference\converted\reference-models\visible\00D11B968A0DA0AA.PRIM\PRIM\chunk0patch1.rpkg\00D11B968A0DA0AA.PRIM.glb `
  --joint-policy exact `
  --json-out work\model\production-final\glb-validation.json

$primRebuildRoot = Join-Path (Resolve-Path work\model) `
  ('prim-rebuild-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $primRebuildRoot | Out-Null
New-Item -ItemType Directory -Path "$primRebuildRoot\metas" | Out-Null
Copy-Item -LiteralPath work\model\production-final\00D11B968A0DA0AA.PRIM.glb `
  -Destination $primRebuildRoot
Copy-Item -LiteralPath work\model\production-final\metas\00D11B968A0DA0AA.PRIM.glb.meta `
  -Destination "$primRebuildRoot\metas"
Copy-Item -LiteralPath work\model\production-final\metas\00D11B968A0DA0AA.PRIM.meta `
  -Destination "$primRebuildRoot\metas"
& tools\rpkg-2.34.0\rpkg-cli.exe -rebuild_prim_in $primRebuildRoot

python -m unittest discover -s tests -v
```

生产 GLB 的校验结果：6 mesh、58,625 个 glTF 拆分后的顶点、235 joints、1 skin、0 animation、0 morph、
0 error、0 warning。最终 raw PRIM 在 `work\model\production-final\REBUILT\00D11B968A0DA0AA.PRIM`。

### 4.3 回环

PRIM / TEXT / TEXD 的重建日志都要保存。完成标准：重建没有错误，回环后的网格数量、材质、骨骼和包围盒符合预期。

单独的 PRIM 导不出 GLB，要和可见 BORG 一起放进临时 `chunk0` 打包后再导出。再审计时保留同一份只读输入，
把 package、extracted 和 JSON 输出改到新的时间戳目录。

```powershell
& tools\rpkg-2.34.0\rpkg-cli.exe `
  -output_path work\model\production-final\roundtrip-package-with-borg `
  -generate_rpkg_quickly_from work\model\production-final\roundtrip-package-input-with-borg\chunk0

& tools\rpkg-2.34.0\rpkg-cli.exe `
  -filter 00D11B968A0DA0AA `
  -output_path work\model\production-final\roundtrip-extracted-with-borg `
  -extract_prim_to_glb_from work\model\production-final\roundtrip-package-with-borg\chunk0.rpkg

python scripts\validate_prim_glb.py `
  work\model\production-final\roundtrip-extracted-with-borg\00D11B968A0DA0AA.PRIM.glb `
  --carrier work\reference\converted\reference-models\visible\00D11B968A0DA0AA.PRIM\PRIM\chunk0patch1.rpkg\00D11B968A0DA0AA.PRIM.glb `
  --joint-policy exact `
  --json-out work\model\production-final\roundtrip-glb-validation.json

python scripts\compare_prim_roundtrip.py `
  work\model\production-final\00D11B968A0DA0AA.PRIM.glb `
  work\model\production-final\roundtrip-extracted-with-borg\00D11B968A0DA0AA.PRIM.glb `
  --json-out work\model\production-final\roundtrip-comparison.json
```

比较结果为 `pass`：索引、顶点色和按骨名解析后的 joint 影响全部一致。最大误差 position `1.5911e-5 m`、
normal `0.00392163`、UV `7.5102e-6`、weight `0.01144457`，都在脚本阈值内。

RPKG 会重排 skin 的 joint 顺序，并把四个 byte 权重一起量化、归一化，所以 raw joint index 和浮点权重不会
逐字节一致。回环只能按 joint 名比较。

## 5. 材质与 TEXT/TEXD

### 5.1 六槽映射

配置在 `config\karin_build.json`（最终版用 `config\karin_build_2048_stable.json`）：

| 槽位 | Karin 对象 | raw material ID | 纹理组 |
| ---: | --- | ---: | --- |
| 0 | `Body` | 1 | `...01A/02A/03A` |
| 1 | `Body.009 + Body.010` | 2 | `...11A/12A/13A` |
| 2 | `Body.003` | 3 | `...21A/22A/23A` |
| 3 | `Body.006` | 4 | `...31A/32A/33A` |
| 4 | `Body.001` | 5 | `...41A/42A/43A` |
| 5 | `Body.002 + Body.005 + Body.007 + Body.008` | 6 | `...51A/52A/53A` |

- 纹理组是 `x0..x5`，不是 `x1..x6`。raw material ID 是依赖下标（§1.2），不能按哈希尾号理解。
- 槽位 0、1、5 用 2×2 图集，其余用单格。UV cell 变换要和 `build_texture_atlases.py` 一致（行号从底部数起），
  并保留 8 px 的边缘外扩。
- 每个最终材质建立 Diffuse / Base Color、Normal、Spec / Rough / Metal 到 Glacier 贴图的映射。尺寸、压缩、
  alpha 和色彩空间与载体的 MATI / TEXT 一致。

### 5.2 贴图格式与发光

- normal 头 `0x55`，BC5。
- specular 头 `0x5A`，回环后是 RGBA8。Glacier specular 现在用的是保守估算值。
- diffuse 头 `0x49`，RPKG Tool 报为 `DXGI_FORMAT_BC2_TYPELESS`。当前的编码路径会把中间 alpha 二值化，
  头发和脸部的 cutout 边缘要在游戏近景里看。
- `ClothA_Blue`、`ClothB_Blue` 的 emission mask 用 Screen、强度 `0.4` 烘进 diffuse RGB，alpha 逐像素不变。
  当前 `basic_discard` 角色 MATE 没有可用的 emissive sampler，所以这只保留了发光标记的颜色，
  不是不受光照影响的真正自发光。

### 5.3 尺寸和 meta 跟随载体

最终版（v5）：18 张使用中的图集都是 2048×2048、12 mip，重建为 18 TEXT + 18 TEXD。36 个 meta 与载体
逐字节相同，offset 40 的值有两组：24 个是 `5,570,560`，12 个是 `2,785,280`。RPKG 回读后，meta 只允许
容器重写 offset `8..10` 和 `32..34`；offset 40、依赖区和资源身份必须不变。

不要升到 4096。v3 用 4096 图集（13 mip），却沿用了 2048 载体的 36 个 `hash_size_in_video_memory` 字段，
游戏运行到 71 秒时在 TEXT 流式释放路径触发 allocator abort。v4 把字段改成 normal / spec `22,347,776`、
diffuse `11,173,888`，静态包完全正确，36 秒时仍以 XAudio 回调虚表损坏的形态崩溃。v5 只把图集和 mip
退回载体原生值，实体、PRIM、BORG、MATI、哈希和六槽 UV 都不变，之后三次运行都没有崩溃
（[案例](cases/SIGNATURE_SUIT.md) §2）。

其他要求：

- group `x6` 不被可见网格使用，但仍在依赖闭包里；它的 3 TEXT + 3 TEXD 用参考包原件。所以包里是
  21 TEXT + 21 TEXD。
- RPKG 重建的输入里，`.TEXT.tga.meta`、`.TEXT.meta` 和对应的 `.TEXD.meta` 三个缺一不可。
- 重建后重新解包，资源二进制要与 `REBUILT` 目录逐文件一致（v3 的 36 个资源和 v5 都做过）。RPKG Tool
  把重建出的包写在 build 目录的 `RPKGS\chunk0.rpkg`。

### 5.4 命令

最终版（v5）：

```powershell
python scripts\build_texture_atlases.py `
  --config config\karin_build_2048_stable.json `
  --output-dir work\model\textures\atlases-v5-2048-stable

python scripts\rebuild_text_resources.py `
  --config config\karin_build_2048_stable.json `
  --atlas-dir work\model\textures\atlases-v5-2048-stable `
  --build-dir work\build\text-resources-2048-v5-stable `
  --rpkg-cli tools\rpkg-2.34.0\rpkg-cli.exe
```

v3 的完整参数，包括从 `.blend` 提取源图。4096 图集已弃用，留作对照；输出是 x0..x5 的 18 张
4096×4096 RGBA TGA，重建为 18 TEXT + 18 TEXD，每张 13 mip：

```powershell
& tools\blender-4.2.23-windows-x64\blender.exe `
  --background --factory-startup --disable-autoexec karin_D7-E4-04.blend `
  --python scripts\blender\extract_packed_images.py -- `
  --config config\karin_build.json `
  --output work\model\textures\source-v3

python scripts\build_texture_atlases.py `
  --config config\karin_build.json `
  --source-dir work\model\textures\source-v3 `
  --output work\model\textures\atlases-v3-x0-x5-emissive-baked

python scripts\rebuild_text_resources.py `
  --config config\karin_build.json `
  --atlas-dir work\model\textures\atlases-v3-x0-x5-emissive-baked `
  --carrier-text-dir work\reference\converted\reference-models\visible\00D11B968A0DA0AA.PRIM\TEXT\chunk0patch1.rpkg `
  --build-dir work\build\text-resources-4096-v3 `
  --rpkg-cli tools\rpkg-2.34.0\rpkg-cli.exe
```

重复运行时把输出目录改成新的空目录，核对后再替换正式输入，不覆盖现有的审计证据。

## 6. SMF 打包、部署与回滚

### 6.1 源 Mod

- 源 Mod `mod\Karin.D7E404\`：`manifest.json` + `content\chunk0\`。manifest 固定 `frameworkVersion`，
  列出 `contentFolders`、必要的 dependencies 和冲突说明。ID `DroyLouo.KarinD7E404`，实机验收前版本 `0.1.0`。
- SMF 安装副本：`tools\simple-mod-framework-2.33.40\Mods\Karin.D7E404`。
- `content\chunk0` 恰好 109 个文件：54 个 raw Glacier 资源（2 BORG、7 MATI、3 PRIM、21 TEXT、21 TEXD），
  对应的 54 个二进制 `.meta`，以及 1 个 `KarinSignatureSuit.entity.patch.json`。
- Signature Suit 这类初始服装的角色资源必须放在 `chunk0`，否则跨关卡加载会崩溃。

候选（`work\smf-packaging-review\final-candidate-v5-2048-stable`）、晋级后的源 Mod 和 SMF 安装副本都要校验：

```powershell
python work\smf-packaging-review\verify_smf_package.py `
  mod\Karin.D7E404 `
  --json-out work\smf-packaging-review\promoted-mod-validation.json

python work\smf-packaging-review\verify_smf_package.py `
  tools\simple-mod-framework-2.33.40\Mods\Karin.D7E404 `
  --json-out work\smf-packaging-review\installed-mod-validation.json
```

两项都要 `status: pass`、109 files、0 errors、0 warnings；三个目录的完整文件树哈希差异为 0。

### 6.2 SMF 配置

`config.json` 用游戏的绝对路径，load order 里只启用 Karin。已有的 `Realistic AI` 源目录保留，不自动加进
load order。下面只列要核对的字段，不能拿它覆盖整个 `config.json`，其余选项和数组都要保留：

```json
{
  "runtimePath": "<steam-library>\\steamapps\\common\\HITMAN 3\\Runtime",
  "retailPath": "<steam-library>\\steamapps\\common\\HITMAN 3\\Retail",
  "loadOrder": ["DroyLouo.KarinD7E404"]
}
```

### 6.3 部署

部署前备份 SMF 配置和当前 Mod 列表，记录 Runtime 里新增 / 变化文件的哈希和时间戳。不要手工覆盖原始的
base / patch RPKG；`chunk0patch300.rpkg` 只由 SMF 生成或清理。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\deployment_preflight.ps1 `
  -OutputPath .\work\deployment-preflight\ready-to-deploy.json `
  -AllowOverwrite

Set-Location .\tools\simple-mod-framework-2.33.40
& .\Deploy.exe --useConsoleLogging --doNotPause
Set-Location ..\..

powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\scripts\deployment_preflight.ps1 `
  -OutputPath .\work\deployment-preflight\post-deploy.json `
  -AllowOverwrite
```

- 部署前快照的 `readiness.safeToInvokeDeploy=true` 才运行 `Deploy.exe`。
- 部署后快照会报 blocker，因为它检测到 SMF 管理的 patch300 和变了的 packagedefinition。这是「已部署」的
  预期结果，不是部署失败。
- 部署后检查生成的补丁和日志（含 SMF 自己的 `Deploy.log`），不能有 `ERROR`、`WARN`、`failed`、`exception`。
  这次部署 8 秒完成，stderr 为空，退出码 0。

部署结果：新生成 `Runtime\chunk0patch300.rpkg`，`Runtime\packagedefinition.txt` 被改写；
`Runtime\chunk30.rpkg` 和 `Retail\thumbs.dat` 不变。

### 6.4 packagedefinition

参考 Mod 的页面要求装 Package Definition Patcher 或 XTEA Online Tool，那是因为手工复制 RPKG 时要提高
`packagedefinition.txt` 的 patch level。SMF 2.33.40 内置 `Third-Party\h6xtea.exe`，部署日志里有
`Patching packagedefinition`，所以不要再装 Nexus 113，也不要再跑在线 XTEA 工具。

用 SMF 自带的工具分别解密部署前后的文件核对过：部署前主要分区为 `patchlevel=4`；部署后 31 个分区全部是
`patchlevel=310`，已经覆盖 `chunk0patch300.rpkg`。重复 patch 会让同一个敏感文件多出第二个写入者，
回滚反而更难控制。

### 6.5 回滚

通常的做法：从 `config.loadOrder` 去掉 `DroyLouo.KarinD7E404`，重新运行 SMF Deploy。SMF 会清理旧的
patch300，按剩下的 load order 重建。游戏起不来时也先这样做，再核对 Runtime；保留用户的其他 Mod，
不要删游戏原包。

部署前备份在 `work\deployment-backup\20260722-165618-before-karin`，`backup-inventory.json` 记录了
11 个文件及其哈希：Runtime 的 `packagedefinition.txt`、25 字节的 `chunk30.rpkg`、Retail 的 `thumbs.dat`、
SMF 的 `config.json` 和 `cleanPackageDefinition.txt`，以及原有的 `Mods\Realistic AI`。部署前的基线里
没有 patch200..300，也没有编号大于 30 的 base chunk。

要逐字节恢复到部署前，先退出游戏，确认当前 patch 仍是部署时记录的那份文件，再执行：

```powershell
$gameRoot = '<steam-library>\steamapps\common\HITMAN 3'
$smfRoot = '<workspace>\Mods\Hitman3\tools\simple-mod-framework-2.33.40'
$backupRoot = '<workspace>\Mods\Hitman3\work\deployment-backup\20260722-165618-before-karin'
$patch = "$gameRoot\Runtime\chunk0patch300.rpkg"
$expectedPatchSha = '<部署时记录的 chunk0patch300.rpkg SHA-256>'

if (-not (Test-Path -LiteralPath $patch)) { throw "Missing deployed patch: $patch" }
if ((Get-FileHash -LiteralPath $patch -Algorithm SHA256).Hash -ne $expectedPatchSha) {
  throw 'Deployed patch differs from the recorded Karin build; do not delete it blindly.'
}

Remove-Item -LiteralPath $patch
Copy-Item -LiteralPath "$backupRoot\Runtime\packagedefinition.txt" `
  -Destination "$gameRoot\Runtime\packagedefinition.txt" -Force
Copy-Item -LiteralPath "$backupRoot\SMF\config.json" `
  -Destination "$smfRoot\config.json" -Force
Copy-Item -LiteralPath "$backupRoot\SMF\cleanPackageDefinition.txt" `
  -Destination "$smfRoot\cleanPackageDefinition.txt" -Force
```

- `chunk30.rpkg` 和 `thumbs.dat` 这次没变，不要顺手删除或覆盖；重算哈希发现变了，才从备份恢复对应文件。
- 不要删整个 SMF `Mods` 目录，那会删掉用户原有的 `Realistic AI`。
- 回滚后重跑 `deployment_preflight.ps1`：packagedefinition 与干净基线逐字节一致，
  `managedPatches200Through300=[]`、`baseChunksAbove30=[]`，`chunk30.rpkg` 的哈希回到基线。

完成标准：SMF 可以重复部署 / 卸载，卸载后 Runtime 回到部署前的状态。精确回滚还没有演练过。

## 7. 部署后的独立核对

### 7.1 闸门汇总（v5 全部通过）

| 检查 | 结果 |
| --- | --- |
| 当前 Signature Suit 实体迁移 | 通过（20 项检查） |
| 六槽 Blender / GLB 构建 | 通过 |
| 生产 GLB 约束 | 通过（0 error / 0 warning） |
| PRIM + BORG 回环 | 通过 |
| 离线六视图、姿势、脸与头发预览（v3） | 通过 |
| 18 TEXT + 18 TEXD 重建与二进制回环（v5） | 通过 |
| SMF 候选、源 Mod、安装副本 | 通过，三处完整文件树哈希差异为 0 |
| 部署前安全检查 | 通过 |
| SMF 正式部署 | 通过（工具层） |
| 实际 patch300 独立解包、实体、PRIM、六槽材质 | 通过 |
| 运行环境与启动路径审计 | 通过（只读准备） |
| Python 单元测试 | 通过（16 个） |

### 7.2 独立解包 patch300

实际的 `Runtime\chunk0patch300.rpkg` 解出 56 个资源：2 BORG、7 MATI、3 PRIM、21 TEXT、21 TEXD、
1 TEMP、1 TBLU。

- 当前 TEMP `00FF8C6314EA882E` 和 TBLU `0046BB3BE76661CC` 都在，旧 Knight TBLU 不在。
- 54 个自定义资源的 payload 与 `mod\Karin.D7E404` 逐字节一致；54 个 `.meta` 的资源身份、引用表、
  依赖 flags / hashes 和内存字段全部一致。整份 `.meta` 的哈希不会相等，因为 RPKG 重新打包会重算
  package offset、packed size 和 final size。
- 从部署包直接导出的可见 GLB，与受控的 PRIM + BORG 回环 GLB 逐字节一致；六槽、58,625 顶点、235 joints
  和误差阈值再次通过。
- textured 导出：mesh `_0.._5` 分别用 material `0..5`，material 6 只为依赖闭包保留。v5 实际使用的 18 张图
  都是 2048×2048，未使用的 x6 两张图也保持参考载体的 2048×2048。
- 运行时 QuickEntity 的 body parts 恰好三项（§1.3）。

复现时用新的 `<new-id>` 输出目录，不在旧的审计目录里混文件：

```powershell
& tools\rpkg-2.34.0\rpkg-cli.exe `
  -output_path work\deployed-validation\<new-id>\raw `
  -extract_from_rpkg '<steam-library>\steamapps\common\HITMAN 3\Runtime\chunk0patch300.rpkg'

& tools\rpkg-2.34.0\rpkg-cli.exe `
  -filter 00D11B968A0DA0AA `
  -output_path work\deployed-validation\<new-id>\prim `
  -extract_prim_to_glb_from '<steam-library>\steamapps\common\HITMAN 3\Runtime\chunk0patch300.rpkg'

python scripts\validate_prim_glb.py `
  work\deployed-validation\<new-id>\prim\00D11B968A0DA0AA.PRIM.glb `
  --joint-policy exact `
  --json-out work\deployed-validation\<new-id>\prim-validation.json

python scripts\compare_prim_roundtrip.py `
  work\model\production-final\00D11B968A0DA0AA.PRIM.glb `
  work\deployed-validation\<new-id>\prim\00D11B968A0DA0AA.PRIM.glb `
  --json-out work\deployed-validation\<new-id>\prim-roundtrip-comparison.json

& tools\rpkg-2.34.0\rpkg-cli.exe `
  -filter 00D11B968A0DA0AA `
  -output_path work\deployed-validation\<new-id>\textured `
  -extract_prim_textured_from '<steam-library>\steamapps\common\HITMAN 3\Runtime\chunk0patch300.rpkg'

& tools\rpkg-2.34.0\rpkg-cli.exe `
  -filter 00FF8C6314EA882E `
  -qn_format entity `
  -output_path work\deployed-validation\<new-id>\entity `
  -extract_entity_to_qn '<steam-library>\steamapps\common\HITMAN 3\Runtime'
```

RPKG 的 textured 预览导出器不输出 specular，也省略 `COLOR_0`。所以 `textured-vs-untextured-geometry.json`
对颜色属性报 `fail`，`textured-prim-validation.json` 报 6 个 warning。这只是预览 GLB 的导出路径：
直接导出的 non-textured 部署 PRIM 六个 mesh 都有 `COLOR_0`，并通过了精确的顶点色比较。

## 8. 实机验证

### 8.1 启动

启动前确认 `Deploy.exe`、`Launcher.exe`、`HITMAN3.exe` 都没在运行，然后用标准 Steam 上下文启动：

```powershell
$launchStarted = Get-Date
Start-Process -FilePath 'steam://rungameid/1659040'
```

只出现 Launcher 时，要由用户点 Play。Launcher 还活着，不等于游戏已经启动。

### 8.2 验证矩阵

「能显示」不等于完成。头部命中、布料与头发、第一人称遮挡、过场和 ragdoll 都要单独验证：

- 移动：默认站立、行走、奔跑、冲刺、蹲伏、翻越、攀爬、拖尸。
- 武器与交互：手枪、长枪、近战、投掷、瞄准、装填、制服目标。
- 场景：镜子、过场、任务简报与出口、湿身或雨天（材质支持时）。
- 近景：脸部和头发、肩颈、手指、裙摆与衣物穿插、近景 alpha、不同光照。
- 受击：被击中、爆炸、昏迷、死亡 ragdoll、头部命中判定、狭窄空间的碰撞。
- 地图：至少三张不同年代 / 分区的关卡，确认初始服装在 `chunk0` 下处处可用。
- 性能：1080p 下的近景与远景 LOD、帧时间和显存异常。
- 脚底接地：离线包围盒显示服装和足部的局部最低点需要专门做地面接触检查，不能从静态预览推断没有下陷。

每项记 PASS / FAIL / BLOCKED，失败项附截图、日志或明确的复现步骤。0.1.0 的覆盖范围见
[案例](cases/SIGNATURE_SUIT.md) §3。

### 8.3 版本号

部署包独立解包、完整实机矩阵和卸载 / 回滚演练都通过后，才把 manifest 从 `0.1.0` 升到 `1.0.0`，
并制作最终归档。
