# 部署与回滚（ModManager）

本文以 Karin 1.3.0（`Karin Default Outfit Replacer`，`karin_replacer_v1_3_0.zip`）为例。1.3.0 只替换 Aiden 的默认服装
「私法制裁者」，包括模型和贴图；其他可购买服装、换装皮肤、囚服和剧情特殊服装不在范围内。之后的版本、Karin_Original 和
City Noir 用同样的方式安装。

## 前置条件

- PC 版《Watch Dogs》。
- NexusTools ModManager 装在游戏的 `bin` 目录：`<游戏安装目录>\bin\ModManager.exe`。版本要满足 `minTntVersion: 1.1.1`。
- 安装或调整 mod 前先退出游戏。
- 发布 ZIP 整个交给 ModManager 安装，不要解压，也不要手工复制或替换 DAT/FAT。mod 走自己的 FAT/DAT，不覆盖原版档案。

## 包的结构

ZIP 外层只有三个文件：`karin_replacer.dat`、`karin_replacer.fat`、`modconfig.json`。`modconfig.json` 里：

- `friendlyId`：同一个 mod 的各版本用同一个值，ModManager 装新版时会替换旧版。
- `packs`：FAT 文件名（不带扩展名）。
- `minTntVersion`：`1.1.1`。

NexusTools 1.1.13 的 `packs` 条件只有 `compatibleGameModes` 和 `compatibleVersions`，做不了「装了某个 mod 才启用」的补丁包。

换了 `friendlyId` 和 pack 名的 mod 可以和旧版同时装在 ModManager 里，但同一时间只能启用一个。例如 Karin_Original
（`friendlyId` 为 `karin_original_replacer`，pack 为 `karin_original`）和 `karin_replacer` 替换的是同一批文件。

## 安装

1. 退出游戏，打开游戏目录里的 `bin\ModManager.exe`，不要用其他同名的 mod 管理器。
2. 选择安装 mod（`Install Mod`），选发布 ZIP。
3. 确认列表里出现 `Karin Default Outfit Replacer`，版本 `1.3.0`，并且已启用。
4. 装了 Living City 时，把 Karin 移到 `Living_City` 上方；不要改变其他 mod 的启用状态或顺序。
   顺序反了会只换贴图、几何还是 Aiden，原因见 [1.3.0 生产管线](PIPELINE_DETAILS.md) §5。
5. 应用改动，从 ModManager 的启动入口或 Ubisoft Connect 启动游戏。
6. 进服装界面，装备默认服装「私法制裁者」。

## 装好后检查

- Aiden 的整个几何模型换成了 Karin，而不只是贴图变了。
- 角色正反朝向和移动方向一致。
- 双马尾首端和绿色发带孔位基本对齐。
- 头发和尾巴的颜色、光照正常，不发灰。
- 鞋底高度正常，鞋子前部完整，没有明显陷进地面。
- 围脖在站立、跑动和轻微抬头时没有夸张拉伸。

已知限制：少数持枪或插兜动作里仍有轻微手指变形，1.3.0 验收时作为已知限制接受。

## 升级、卸载与回滚

- **升级**：退出游戏，在 ModManager 里安装新版 ZIP。各版本的 `friendlyId` 相同，由 ModManager 替换旧版；不要让两个
  Karin 版本同时存在或同时启用。装完确认 Karin 已启用、仍在 `Living_City` 上方，再装备默认服装检查。
- **卸载**：退出游戏，在 ModManager 里禁用或移除 `Karin Default Outfit Replacer`，应用后启动游戏，确认默认服装恢复原样。
  不要连带移除 Living City 或改动其他无关 mod。
- **回滚**：1.3.0 的回滚点是冻结的 1.2.0（`dist/karin_replacer_v1_2_0.zip`）。退出游戏，在 ModManager 里移除或替换当前的
  1.3.0，安装 1.2.0；确认只启用一个 Karin 版本、仍在 `Living_City` 上方，再装备默认服装检查。

## 排障

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 只换了贴图，几何还是 Aiden | 装的是旧包，或 Karin 没有排在 `Living_City` 上方 | 确认装的是正式 ZIP；Karin 已启用且在 `Living_City` 上方；在 ModManager 里重装正式 ZIP 后重启游戏；确认装备的是默认服装 |
| 角色还是 Aiden | 当前服装不是默认服装，或 Karin 被其他角色替换 mod 覆盖 | 换回默认服装；检查 Karin 是否启用、是否被覆盖 |
| 头发或尾巴像旧版一样发灰 | 旧版资源还在生效 | 用 ModManager 重装当前正式 ZIP；确认没有同时启用旧版 Karin；保持 Karin 在 `Living_City` 上方后重启游戏 |
| 剧情服装没有替换 | 1.3.0 只替换默认服装 | 预期行为。1.6.0 起剧情强制模型（开场、受伤带血、囚服、车祸）也换成 Karin；开场过场和车祸闪回是预渲染视频，换不了 |
| 装了 The Fall of Windy City II 后脸发黑 | WC2 改写了 Aiden 的头部材质 | 用带私有头部材质的版本，见 [Windy City II 兼容](WINDY_CITY_2_COMPAT.md) |
| 安装后游戏起不来 | — | 退出游戏和 ModManager，暂时禁用 Karin 再试。能启动就重装正式 ZIP 并保持推荐顺序；还不行就回滚到 1.2.0。不要为排查这个 mod 批量禁用、删除或重排其他 mod |

## 核对发布包

安装前可以在发布包所在目录核对大小和哈希，与发布时记录的值一致再装；不一致就重新取得正式发布包。

```powershell
$package = Get-Item -LiteralPath '.\dist\karin_replacer_v1_3_0.zip'
$package.Length
(Get-FileHash -LiteralPath $package.FullName -Algorithm SHA256).Hash
```
