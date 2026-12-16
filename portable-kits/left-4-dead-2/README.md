# L4D2 便携包

先读 [端到端流程](../../games/left-4-dead-2/10-end-to-end-sop.md) 和 [自动化脚本目录](../../games/left-4-dead-2/12-automation-script-catalog.md)。本包只附带下面四个脚本；其余脚本带有角色或槽位常量，按新模型自己实现。

```powershell
python portable-kits/left-4-dead-2/scripts/extract_vpk_entries.py --vpk-exe $VpkExe --dir-vpk ../MyMod/Ref/pak01_dir.vpk --output ../MyMod/Work/native --entry models/survivors/survivor_teenangst.mdl --report ../MyMod/Work/extract.json
python portable-kits/left-4-dead-2/scripts/rescale_vta.py --input ../MyMod/Work/source.vta --reference-smd ../MyMod/Work/scaled.smd --output ../MyMod/Work/scaled.vta --input-units-per-meter 1 --output-units-per-meter 39.37007874 --expected-nodes 1 --expected-frames 2 --report ../MyMod/Work/vta.json
python portable-kits/left-4-dead-2/scripts/run_studiomdl.py --studiomdl $StudioMDL --game ../MyMod/Work/compile_sandbox --qc ../MyMod/Work/model.qc --log ../MyMod/Work/compile.log --report ../MyMod/Work/compile.json
python portable-kits/left-4-dead-2/scripts/validate_vpk_tree.py --vpk-exe $VpkExe --vpk ../MyMod/Output/addon.vpk --loose ../MyMod/Output/stage --report ../MyMod/Work/vpk.json
```

- `extract_vpk_entries.py`：支持没有 preload 数据的分卷包，以及数据内嵌在目录文件里的包。
- `rescale_vta.py`：单位、骨数和帧数都取自输入，示例里的 `1` / `2` 只是合成值。它只缩放 position、保留法线，并检查第 0 帧的 bounds 和缩放后的 SMD 一致。
- `run_studiomdl.py`：日志、报告和模型输出都必须是新的，已存在就报错，免得把旧产物当成这次的结果。它只证明编译返回 0、伴随文件齐全，代替不了对二进制的深度审计。隔离沙盒的 `gameinfo.txt` 要能挂载游戏的编译依赖；world、light、手臂各用自己的 QC。
- `validate_vpk_tree.py`：用 Valve 的 `vpk.exe` 打完包后运行，逐文件和散装目录比对。只支持没有 preload、数据全部内嵌的单文件 VPK。

这些脚本不会自动安装 mod，也不会操作 HLMV 或游戏。工具来源见 [工具来源](../../references/TOOL_SOURCES.md)。
