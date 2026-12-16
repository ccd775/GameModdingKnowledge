# 公共运行层

从交接包根运行，项目输出与知识库分开。`modkit.py` 使用标准库，不部署或启动游戏。

```powershell
python -B portable-kits/common/modkit.py init ../MyMod --game watch-dogs
python -B portable-kits/common/modkit.py inventory ../MyMod/Ref --output ../MyMod/Work/input-files.json
python -B portable-kits/common/modkit.py verify ../MyMod/Ref --manifest ../MyMod/Work/input-files.json
python -B portable-kits/common/modkit.py doctor ../MyMod/project.json
python -B portable-kits/common/modkit.py checkpoint ../MyMod source-1 --status research --note "已审计源，下一步提取目标骨架" --report Work/input-files.json
python -B portable-kits/common/modkit.py inventory ../MyMod/Output/stage --output ../MyMod/Work/stage-files.json
python -B portable-kits/common/modkit.py package ../MyMod/Output/stage --manifest ../MyMod/Work/stage-files.json --output ../MyMod/Output/candidate-1.zip
```

`init` 只接受新目录；`verify` 比较完整集合、大小与 SHA-256，新增文件也失败。manifest 写在输入树之外。`checkpoint` 追加命名记录，不根据状态文字伪造验收。`package` 精确装包，固定时间戳和顺序并逐成员回读，不能代替游戏资源编译器。

在 project.json 的 tools 中写目标机器配置：
```json
{"blender": {"path": "tools/blender/blender.exe", "sha256": "填写实测64位SHA256"}}
```
`doctor` 检查路径和哈希，不执行外部工具，也不推断格式兼容。

## Blender 源审计

`scripts/audit_blend_source.py` 来自 L4D2 项目，读取 mesh、armature、材质、UV、shape keys、权重和纹理信息，不修改或保存源文件。先加载源文件，再执行脚本：

```powershell
& $Blender --factory-startup --background --disable-autoexec --python-exit-code 1 ../MyMod/Ref/source.blend --python portable-kits/common/scripts/audit_blend_source.py -- --output ../MyMod/Work/reports/source.json
```

## RE Engine 骨架比例（格式无关的参考实现）

`scripts/re_proportion_retarget.py`（需要 numpy）实现 [RE Engine 骨架比例](../../references/RE_ENGINE_SKELETON_PROPORTIONS.md) 的写法甲：关节世界朝向保持原生、只改 local 平移；链骨取源骨长与原生方向，分支骨保留源偏移，辅助骨按轴向/径向拆分（比例 = 新段长 / 原生段长），短于 2 cm 的段比例取 1，短于 2 mm 的段没有方向（旋转继承），终端关节显式继承旋转；输出每关节的几何矩阵供 LBS 烘焙，并带闸门（只改平移、FK 读回、链方向、钉住骨、左右差、bind 闭包负对照、腿误差曲线、边长比、双手相对偏移）。不读写任何游戏格式：把 base pose 提供者的世界 rest 喂进去，平移用各游戏自己的写入器写回。

```powershell
python -B portable-kits/common/scripts/re_proportion_retarget.py solve ../MyMod/Work/retarget-plan.json --output ../MyMod/Work/reports/retarget.json
python -B portable-kits/common/scripts/re_proportion_retarget.py legcurve --thigh 0.40 --shin 0.43 --native-thigh 0.42 --native-shin 0.41
```

计划文件格式见脚本开头。闸门不通过时退出码为 1。
