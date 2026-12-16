# 命令配方（PowerShell）

下面是 Karin 系列项目脚本的调用形态，用来快速搭一条可追溯的流水线。脚本职责见
[自动化脚本目录](12-automation-script-catalog.md)；大多数脚本在私有项目里，本库附带的几个见
[L4D2 便携包说明](../../portable-kits/left-4-dead-2/README.md)。每个脚本先在项目根跑一次 `--help`。
新项目的路径、文件名、survivor、骨数和 Pelvis 偏移都要重新填，命令里的值只是结构示例。

## 1. 统一变量

```powershell
$ProjectRoot = '<workspace>\Mods\L4d2\<ProjectName>'
$BlenderPath = Join-Path $ProjectRoot 'tools\Blender-<version>\blender.exe'
$SourceIoRoot = Join-Path $ProjectRoot 'tools\SourceIO-<version>'
$GameRoot = '<steam-library>\steamapps\common\Left 4 Dead 2'
$StudioMdlPath = Join-Path $GameRoot 'bin\studiomdl.exe'
$VtexPath = Join-Path $GameRoot 'bin\vtex.exe'
$VpkPath = Join-Path $GameRoot 'bin\vpk.exe'
$CompileSandbox = Join-Path $ProjectRoot 'work\compile_sandbox'
Set-Location -LiteralPath $ProjectRoot
```

任务路径不要存进 `$HOME` 这类系统变量。正式报告记录展开后的绝对路径和工具的 SHA-256。

## 2. 查看脚本参数

普通脚本：

```powershell
python src\scripts\verify_source_lock.py --help
```

依赖 `bpy` 的脚本必须用固定版本的 Blender 运行：

```powershell
& $BlenderPath --background --factory-startup `
  --python src\scripts\build_retargeted_world_blend.py -- --help
```

## 3. 验证 source lock

```powershell
python src\scripts\verify_source_lock.py `
  --lock source-lock.json `
  --report reports\source-lock-validation.json
```

有任何不一致就停下后续修改，先决定是恢复输入，还是有意更新锁并重新审计。

## 4. 审计 Blend 与形态键

```powershell
& $BlenderPath --background --factory-startup '<source.blend>' `
  --python src\scripts\audit_blend_source.py -- `
  --output reports\source\blend-audit.json

& $BlenderPath --background --factory-startup '<source.blend>' `
  --python src\scripts\audit_shape_key_deltas.py -- `
  --output reports\source\shape-key-deltas.json `
  --epsilon 0.000001
```

`epsilon` 是项目参数。报告里同时保留没经过阈值处理的最大位移（或足够的精度），免得小但有效的 key 被当成零。

## 5. 审计 VRM

```powershell
python src\scripts\audit_source_vrm.py `
  --blend '<source.blend>' `
  --vrm '<source.vrm>' `
  --output reports\source\vrm-audit.json
```

这是 Karin 的定制脚本，用到新角色时检查它的默认字段和角色名假设。

## 6. 生成骨映射

`build_rig_candidate_map.py` 的输入有：源审计、VRM、权重、参考 body / QC、当前原生 body / QC / 手臂 QC，
以及同角色模型探针。参数很多，先输出完整的 help，再把实际执行的命令存进报告：

```powershell
python src\scripts\build_rig_candidate_map.py `
  --project-root $ProjectRoot `
  --source-audit reports\source\blend-audit.json `
  --vrm-audit reports\source\vrm-audit.json `
  --reference-body '<reference-body.smd>' `
  --reference-qc '<reference.qc>' `
  --native-current-body '<native-body.smd>' `
  --native-current-qc '<native.qc>' `
  --native-current-arms-qc '<native-arms.qc>' `
  --output-json reports\rig\bone-map.json `
  --output-md reports\rig\bone-map.md
```

这只是结构示例，实际用到的额外审计参数不要省略。

## 7. 构建派生 Blend

脚本在当前打开的源 Blend 上运行，改动写进新的 output Blend：

```powershell
& $BlenderPath --background --factory-startup '<source.blend>' `
  --python src\scripts\build_retargeted_world_blend.py -- `
  --sourceio-root $SourceIoRoot `
  --target-model '<same-avatar-reference.mdl>' `
  --mapping reports\rig\bone-map.json `
  --output-blend work\blender\retargeted-world.blend `
  --output-report reports\build\retargeted-world.json `
  --max-influences 3
```

构建器必须拒绝覆盖原始 Blend。高跟鞋等常驻形态键在这一步按审计证据烘焙。

## 8. 导出 SMD / VTA

```powershell
& $BlenderPath --background --factory-startup 'work\blender\retargeted-world.blend' `
  --python src\scripts\export_world_smd.py -- `
  --addon-root '<BlenderSourceTools-addon-root>' `
  --output-dir work\modelsrc\world `
  --report reports\build\world-smd-export.json `
  --source-units-per-meter 52.49343832020997 `
  --include-shapes
```

只有在脚本和派生 Blend 都还没应用 Source 单位时，才传对应的缩放参数，避免缩放两次。以脚本当前的实现和报告为准。

## 9. 从源模型制作第一人称手臂

这里只示范各阶段怎么衔接，不提供可以跨角色照抄的 Karin 阈值。取舍见
[从角色源模型制作第一人称手臂](17-first-person-arms-from-source.md)。

先在不可变的源 Blend 上生成选面清单：

```powershell
& $BlenderPath --background --factory-startup '<immutable-source.blend>' `
  --python src\scripts\build_source_arm_selection_manifest.py -- `
  --output work\arms_from_source\source-selection-manifest.json
```

把 polygon 索引用到派生资源之前，另外比较每个对象的顶点 / 边 / polygon 顺序和拓扑哈希。项目脚本如果没把这些
写进主清单，就链接单独的拓扑审计，不能口头假设一致。

从已验收、已三角化的 world SMD 精确抽取三角形块：

```powershell
python src\scripts\extract_source_first_person_arms_from_world_smd.py `
  --selection-manifest work\arms_from_source\source-selection-manifest.json `
  --world-smd-report reports\build\world-smd-export.json `
  --retarget-report reports\build\retargeted-world-blend.json `
  --legacy-dir build\modelsrc\<character>\first_person_source `
  --output-dir build\modelsrc\<character>\first_person_source\corrected_world_bind `
  --report reports\arms_hud\world-smd-extract.json
```

构建器如果还要求 `--legacy-dir`，它只用于 Basis 坐标回归。新实现应把这个诊断输入改成可选或显式命名，
不要让历史上失败的产物变成正式的几何来源。

用重新拟合的单个相似变换保持所有源三角形的形状。每个材质 SMD 传一个 `--source`：

```powershell
python src\scripts\build_view_arms_rigid_alignment_smd.py `
  --source '<body-world-bind.smd>' `
  --source '<cloth-a-world-bind.smd>' `
  --source '<cloth-b-world-bind.smd>' `
  --target-reference '<same-avatar-reference-arms.smd>' `
  --scale '<fitted-uniform-scale>' `
  --x-offset '<fitted-x>' --y-offset '<fitted-y>' --z-offset '<fitted-z>' `
  --output build\modelsrc\<character>\first_person_source\arms-view-geometry.smd `
  --report reports\arms_hud\view-similarity.json
```

只有边长比例的局部非均匀拉伸为零（或在项目锁定的容差内），才进入权重阶段。然后只转移同角色参考的权重，
沿源拓扑保留全部影响做平滑，最后一次性取前 3：

```powershell
python src\scripts\transfer_reference_arm_weights.py `
  --source build\modelsrc\<character>\first_person_source\arms-view-geometry.smd `
  --reference '<same-avatar-reference-arms.smd>' `
  --output build\modelsrc\<character>\first_person_source\arms-view-reference-weights.smd `
  --report reports\arms_hud\reference-weight-transfer.json

python src\scripts\smooth_transferred_arm_weights.py `
  --source build\modelsrc\<character>\first_person_source\arms-view-reference-weights.smd `
  --iterations '<audited-count>' --self-weight '<audited-weight>' `
  --max-influences 3 `
  --output build\modelsrc\<character>\first_person_source\arms-view-final.smd `
  --report reports\arms_hud\reference-weight-smoothing.json
```

不要传 `--prune-every-iteration`，除非项目报告证明它比保留完整权重迭代更好。最后审计几何零变化、边长、
左右泄漏、同坐标权重和三角角点 L1：

```powershell
python src\scripts\audit_first_person_arms_surface_candidate.py `
  --source '<body-world-bind.smd>' --source '<cloth-a-world-bind.smd>' --source '<cloth-b-world-bind.smd>' `
  --geometry build\modelsrc\<character>\first_person_source\arms-view-geometry.smd `
  --candidate build\modelsrc\<character>\first_person_source\arms-view-final.smd `
  --reference '<same-avatar-reference-arms.smd>' `
  --output reports\arms_hud\surface-candidate-audit.json
```

再用 `generate_source_first_person_arms_qc.py` 绑定已审计的 ABI，编译正式路径；预览候选只改 `--model-name`：

```powershell
python src\scripts\generate_source_first_person_arms_qc.py `
  --reference-qc '<decompiled-reference-arms.qc>' `
  --arms-smd build\modelsrc\<character>\first_person_source\arms-view-final.smd `
  --reference-idle '<reference-idle.smd>' `
  --reference-proportion '<reference-proportion.smd>' `
  --model-name 'weapons\arms\v_arms_<target>_new.mdl' `
  --output-dir build\modelsrc\<character>\first_person_source\compile_final `
  --report reports\arms_hud\source-arms-qc.json

python src\scripts\run_studiomdl.py `
  --studiomdl $StudioMdlPath `
  --game $CompileSandbox `
  --qc build\modelsrc\<character>\first_person_source\compile_final\v_arms_<target>_new.qc `
  --log reports\compile\source-arms-studiomdl.log `
  --report reports\compile\source-arms-studiomdl.json

& $BlenderPath --background --factory-startup `
  --python src\scripts\audit_sourceio_model.py -- `
  --sourceio-root $SourceIoRoot `
  --model (Join-Path $CompileSandbox 'models\weapons\arms\v_arms_<target>_new.mdl') `
  --output reports\arms_hud\source-arms-sourceio-audit.json
```

专门的编译后 ABI 检查还要读最终 MDL 的有序骨 / 父级 / rest、bonemerge flags 和 sequence / 动画 flags；
SourceIO 的骨数统计代替不了。唯一别名的多角度 HLMV 检查做完后，再从已验收的 world / 材质 / HUD 散装目录里
整体替换三件手臂文件，并删掉旧的参考闭包：

```powershell
python src\scripts\assemble_source_arms_release.py `
  --accepted-tree work\release_<accepted-world-material-candidate>\game `
  --compiled-arms (Join-Path $CompileSandbox 'models\weapons\arms') `
  --output work\release_<source-arms-candidate>\game `
  --report reports\release\loose-tree-source-arms.json
```

## 10. 生成比例 SMD

```powershell
python src\scripts\generate_proportion_smd.py `
  --custom-reference work\modelsrc\world\avatar_reference.smd `
  --zoey-reference '<native-animation-reference.smd>' `
  --proportion-output work\modelsrc\world\anims\avatar_proportion.smd `
  --reference-output work\modelsrc\world\anims\avatar_native_reference.smd `
  --report reports\build\proportion.json `
  --pelvis-z-offset-source-units '<measured-value>'
```

`--zoey-reference` 是比例 corrective 的**动画基准输入**，不是输出槽位，也不是最终角色的 rest 骨架。
参数名沿用了 Karin 项目的叫法；换别的动画基准之前先确认脚本实现，不要只换文件路径。按本库默认的 Zoey 配置，
它锁定原生 TeenAngst reference SMD 的路径和 SHA-256；即使输出是 Louis 的 `survivor_manager.*`，
也不能把它自动改成 `Manager.smd`。报告里还要显式写出主动画基准、sequence 合同来源和接地偏移的来源。
背景见 [槽位、动画基准与 Zoey](15-animation-basis-slot-and-zoey.md)。

## 11. Flex、jiggle 与物理

```powershell
python src\scripts\generate_flex_include.py `
  --vta work\modelsrc\world\avatar_face.vta `
  --smd work\modelsrc\world\avatar_face.smd `
  --output src\qc\avatar-flex.qci `
  --report reports\build\flex.json

python src\scripts\generate_jigglebone_include.py `
  --mapping reports\rig\bone-map.json `
  --output src\qc\avatar-jiggle.qci `
  --report reports\build\jiggle.json

python src\scripts\prepare_physics_smd.py `
  --source '<native-physics.smd>' `
  --target-reference work\modelsrc\world\avatar_reference.smd `
  --output work\modelsrc\world\avatar_physics.smd `
  --report reports\build\physics.json
```

做 jiggle 的冒烟编译时，显式传同一个 `$StudioMdlPath`、`$CompileSandbox`，和一个新的冒烟目录。

## 12. 构建与验证材质

```powershell
python src\scripts\build_l4d2_atlas_materials.py `
  --audit reports\materials\blender-material-audit.json `
  --source-dir work\material_build\source_png `
  --build-dir work\material_build `
  --output-dir work\compile_sandbox\materials\models\survivors\<material-folder> `
  --vtex $VtexPath `
  --game $CompileSandbox `
  --report reports\materials\material-build.json `
  --markdown reports\materials\material-pipeline.md `
  --max-dimension 2048

python src\scripts\validate_l4d2_material_outputs.py `
  --sourceio-root $SourceIoRoot `
  --material-dir work\compile_sandbox\materials\models\survivors\<material-folder> `
  --materialsrc-dir work\material_build\materialsrc\models\survivors\<material-folder> `
  --smd-report reports\build\world-smd-export.json `
  --output reports\materials\material-validation.json `
  --preview reports\materials\vtf-contact-sheet.png
```

`2048` 是这套流程在 L4D2 VTEX 里验证过的上限，不代表源贴图要永久降到这个分辨率；原始的高分辨率源图要保留。

## 13. 生成 QC 并编译

`generate_world_qc.py` 需要完整的 attachment、hitbox、sequence、procedural、jiggle、flex、比例和（可选的）物理输入。
先用 `--help` 把参数填齐，看起来多余的原生合同也不要删。

```powershell
python src\scripts\run_studiomdl.py `
  --studiomdl $StudioMdlPath `
  --game $CompileSandbox `
  --qc '<generated-world.qc>' `
  --log reports\build\studiomdl.log `
  --report reports\build\studiomdl.json

python src\scripts\audit_compiled_world_contract.py `
  --sourceio-root $SourceIoRoot `
  --model work\compile_sandbox\models\survivors\<target>.mdl `
  --reference-model '<native-target.mdl>' `
  --output reports\build\compiled-world-contract.json
```

之后还要跑项目的编译后几何 / VTX 映射审计。最低要求：VVD LOD0 工程预算 `<=60000`，`>=65535` 拒绝；
每个 VTX 原始 ID 都在 mesh / model / VVD 范围内；每个 model 的顶点完整覆盖。`studiomdl.exe` 返回 0、
没有 warning、伴随文件 checksum 一致，都不是跳过这一步的理由。

## 14. 组装、打包和逐文件验证

每次都用新的候选目录：

```powershell
python src\scripts\assemble_release_tree.py `
  --world-dir work\compile_sandbox\models\survivors `
  --world-name '<target-model-stem>' `
  --world-materials work\compile_sandbox\materials\models\survivors\<material-folder> `
  --arms-hud-game build\arms_hud\<candidate>\game `
  --addoninfo src\runtime\addoninfo.txt `
  --output work\release_<candidate>\game `
  --report reports\release\loose-tree-<candidate>.json

& $VpkPath (Join-Path $ProjectRoot 'work\release_<candidate>\game')

python src\scripts\validate_vpk_tree.py `
  --vpk-exe $VpkPath `
  --vpk work\release_<candidate>\game.vpk `
  --loose work\release_<candidate>\game `
  --report reports\release\vpk-validation-<candidate>.json
```

先确认 `vpk.exe` 实际输出到了哪里，再写清单；不要假定目录里随便哪个 `.vpk` 就是这一轮的结果。
候选晋级到 `release/` 之后，再用正式 VPK 的路径跑一次逐条验证。条目数和文件大小相同不能证明身份，要锁整个 VPK 的 SHA-256。

## 15. 安装往返与最终验证

```powershell
python src\scripts\validate_installer_roundtrip.py `
  --release work\release_<candidate>\game.vpk `
  --work work\installer-roundtrip_<candidate> `
  --report reports\release\installer-roundtrip-<candidate>.json

python src\scripts\build_final_validation.py `
  --root $ProjectRoot `
  --output reports\release\final-validation-<candidate>.json
```

最后生成候选清单（[模板](templates/release-manifest-template.json)），写入 VPK 的绝对路径或项目相对路径、大小、
SHA-256、条目数和报告路径。运行时状态至少拆成 `runtime_mount`、`runtime_world_visual`、
`runtime_first_person_weapons` 三项，不要用一个 `runtime` 字段把「包没挂上」和「武器动作异常」混在一起。

用户复测的结果写进 `PROJECT_STATE.md` 和案例的版本表。已发布的清单和最终报告是打包时的记录，不回头改。

## 16. 短名挂载探针与运行取证

只在游戏完全退出、候选哈希已锁定、并且得到用户授权的游戏目录里执行。脚本会备份原 VPK 和 GBK 编码的
`addonlist.txt`，不会重新编译任何文件：

```powershell
& src\scripts\repair_runtime_mount_name.ps1 `
  -SourceVpk (Join-Path $ProjectRoot 'release\<short-name>.vpk') `
  -GameRoot (Join-Path $GameRoot 'left4dead2') `
  -BackupRoot (Join-Path $ProjectRoot 'work\runtime_backups') `
  -ReportPath (Join-Path $ProjectRoot 'reports\runtime\mount-repair.json') `
  -OldName '<old-or-long-name>.vpk' `
  -NewName '<unique-short-ascii-name>.vpk' `
  -ExpectedSha256 '<candidate-sha256>'
```

安装前后各用一次 `Get-FileHash` 证明是同一份包。完整重启游戏，在出问题或复测的那次会话里保存控制台输出：

```text
show_addon_load_order
show_addon_metadata
```

记录：VPK 文件名、stem 的字符数和编码后的字节数、`addonlist.txt` 的编码和状态、其他占用同路径的 addon、
完整重启和进入地图的时间。短名修复有效，只说明这一组挂载措施让包生效了，不能证明长文件名是唯一根因。

## 17. source-fit 与 procedural 的正负回归

各项目的脚本参数不同，先跑 `--help`。通用调用形态：

```powershell
python src\scripts\audit_<runtime-failure>.py `
  --candidate '<compiled-good-candidate>' `
  --contract '<rig/sourcefit/procedural-report>' `
  --output reports\regression\<candidate>-positive.json

python src\scripts\audit_<runtime-failure>.py `
  --candidate '<locked-known-bad-candidate>' `
  --contract '<matching-old-contract>' `
  --output reports\regression\<known-bad>-negative.json
```

最终检查同时要求：正面报告的必需检查 ID 全部通过；负面报告的输入 SHA 和锁定的坏版本一致，并在预期的检查 ID 上失败。
不要只要求「失败数大于零」。

Cloth04 项目里有两个可以直接运行的实例（在该项目根目录执行）：

```powershell
python src\scripts\audit_ponytail_root_skinning.py --help
python src\scripts\audit_compiled_ponytail_physics.py --help
```

前者做折叠链接缝的 CPU 蒙皮检查，后者做 world / light 编译后 procedural 数据的全字段一致性检查。
骨名、阈值和参数是 Cloth04 个案，不能照搬。

## 18. 每次正式构建保存什么

- 展开后的命令和工作目录；
- 输入文件的 SHA-256；
- 工具的路径、版本和 SHA-256；
- stdout、stderr、退出码；
- 产物清单和 SHA-256；
- 重试次数；
- 运行时长；
- 候选 ID。

命令成功、但报告里的检查失败，候选仍然算失败。
