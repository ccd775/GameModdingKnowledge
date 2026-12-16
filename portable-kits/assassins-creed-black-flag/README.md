# 黑旗记忆重置便携包

先读 [格式研究](../../games/assassins-creed-black-flag/FORMAT_RESEARCH.md) 和 [工具链](../../games/assassins-creed-black-flag/TOOLCHAIN.md)。项目的版本轨迹（到 AY / 1.6.1 为止，用户 2026-09-06 确认最后修复实机无问题，全动作 / 全地图没有逐项测）见 [案例](../../games/assassins-creed-black-flag/cases/KARIN_DUNCAN.md)。

```powershell
python portable-kits/assassins-creed-black-flag/scripts/extract_forge_v50_bms.py ../MyMod/Ref/patch.forge --output-root ../MyMod/Work/extract-1 --json-output ../MyMod/Work/extract-1.json --markdown-output ../MyMod/Work/extract-1.md
python portable-kits/assassins-creed-black-flag/scripts/rebuild_forge_v50_patch.py --input ../MyMod/Ref/patch.forge --output ../MyMod/Work/identity.forge --report ../MyMod/Work/identity.json --reencode-all
python portable-kits/assassins-creed-black-flag/scripts/rebuild_forge_v50_patch.py --input ../MyMod/Ref/patch.forge --output ../MyMod/Work/replaced.forge --report ../MyMod/Work/replaced.json --replace "0xRESOURCE_ID=../MyMod/Work/replacement.bin"
```

把 `RESOURCE_ID` 换成提取出的实际 ID。rebuild 保留 TOC、不带类型的条目和资源 envelope，支持观察到的连续布局 field-4 LZ4 patch，**不是完整 boot 的通用重建器**。

extract 支持 TOC 和 default 两种 BMS。LZ4 只依赖 `lz4` 包；遇到 field 8 才需要 `--oodle-libs` 指向另行获取的 AnvilToolkit 1.3.6 v7 / v9 DLL，脚本保留对 DLL 原哈希的校验。本包不分发 DLL，便携测试没有跑 Oodle 分支。

Mesh 格式、MeshBone / CRC、绕序、图集、材质探针和原生口腔的定位方法见 [角色替换](../../games/assassins-creed-black-flag/CHARACTER_REPLACEMENT.md)。新角色的 Mesh 写出器要按那里的合同自己适配。项目里直接写 boot 的候选安装器不能当通用部署器；要隐藏角色的原生部件，从服装实例的属性覆盖找起，不要清空 NPC 共用表。
