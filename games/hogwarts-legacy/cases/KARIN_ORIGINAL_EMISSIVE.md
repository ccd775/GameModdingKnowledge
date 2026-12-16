# 案例：Karin_Original v1.2 自发光（2026-12-08）

游戏版本 `2206568`（主菜单右下角；Steam buildid `26707981`）。起点是女巫版 v1.1（[案例：Karin_Original](KARIN_ORIGINAL.md)，做于 `1613387`）。
工具：retoc 0.1.5、texconv（DirectXTex，版本没有记录）、Python 3、HLMeshProbe（CUE4Parse `2b8901c3` + 探针补丁，.NET 10）。没有用 UE。

**需求**：让材质自发光，先做 Karin_Original 的眼睛和头上的两条丝带，再推广到别的 Karin 模型
（推广见 [案例：PicodraTech / SSF 变体](KARIN_PICODRATECH_SSF.md)）。

## 1. 出发时的状况

- 游戏重装后版本变成 `2206568` / buildid `26707981`，存档还在。按 `1613387` 构建的 v1.1 包放进 `~mods` 照常加载，v1.2 直接在它上面改。
- 10 月的本机工作树（UE 占位工程的内容、拟合用的 blend）已经丢了。UE 4.27 只装在构建机上，不装到测试机。
- 所以 v1.2 走不用 UE 的路线：在测试机上改 v1.1 的 legacy 树（[构建流水线](../BUILD_PIPELINE.md) §12 路线 A）。

## 2. 做法

1. **取回完整的 legacy 树**：把游戏的 Paks 硬链接进一个临时目录（免得复制几十 GB），和 v1.1 的三件套放在一起 `retoc to-legacy`，mod 包里的导入才能还原成名字。
   retoc 会顺带把同路径原版网格的 `.ubulk` 从基础 chunk 合并进来，打包前删掉。
2. **找发光参数**：dump 原版 `MM_Prop` 子实例，其中 31 个没有静态参数覆盖的实例在用 `Emissive Map`（贴图）和 `Emissive Brightness`（标量）。
   Karin 的宿主实例（黑魔法套装女版的克隆实例）也没有静态覆盖，用的是同一个默认排列（[技术合同](../TECHNICAL_CONTRACTS.md) §3.1）。
3. **遮罩**：两张 2048 sRGB PNG。脸的 UV 上只留虹膜，颜色保持原来的瞳色；服装的 UV 上只留头上两条丝带，粉紫色，保留原贴图的条纹。
4. **构建**（`build_emis.cmd <眼睛亮度> <丝带亮度> <标签>`，一次一个完整的包）：
   1. 复制 legacy 树；texconv `-f BC7_UNORM_SRGB -srgb -m 0` 把两张 PNG 转成带整套 mip 的 DDS。
   2. `tex_clone.py`：克隆 mod 自己 cook 的 2048 BC7 漫反射贴图做发光贴图，包路径等长改名 `_D` → `_E`，逐个 mip 换成 DDS 的数据
      （[技术合同](../TECHNICAL_CONTRACTS.md) §3.2）。脸的 `_E` 克隆自面罩槽的脸贴图；丝带的 `_E` 用 2048 的皮肤贴图做模板，放在皮肤贴图旁边，由上衣实例引用。
   3. `mi_params.py`：面罩实例（承载脸）加 `Emissive Map` → 脸的 `_E`、`Emissive Brightness` = 4；上衣实例（服装图集，含头上丝带）加 `Emissive Map` → 丝带的 `_E`、
      `Emissive Brightness` = 6。GUID 抄原版。脚本最后读回并打印两个参数数组。
   4. `retoc to-zen` + `retoc verify`。

## 3. 结果

| 构建 | 参数 | 结果 |
| --- | --- | --- |
| e1 | 眼睛 4、丝带 6 | 2026-12-08 装到测试机，用户当天在游戏里看过：虹膜和丝带都发光，效果可以接受，不再调亮度。`runtime-confirmed` |

发行为 v1.2（内容 = v1.1 + 发光）：包名不变（`zzz_KarinDarkArts_F_P`），ucas 79 987 854 字节，SHA-256 前缀 `6740bc5e3e064f5a`；
发行 README 加了「发光」一节，从 1.1 升级直接覆盖三个文件。v1.0 / v1.1 的发行 zip 保留。

## 4. 结论

| 结论 | 分类 | 证据 |
| --- | --- | --- |
| `MM_Prop` 的默认排列有 `Emissive Map` + `Emissive Brightness`，给已有实例加上就生效 | `build-sensitive`（`2206568`） | `runtime-confirmed`（用户实机，v1.2） |
| 改已有实例的非静态参数不需要动尾部 20 字节的哈希 | `build-sensitive` | `runtime-confirmed`（两个改过的实例照常渲染） |
| 克隆已 cook 的贴图、按 mip 换数据，可以代替 UE cook 发光贴图 | `invariant`（UE 4.27 cooked 贴图布局） | `runtime-confirmed` |
| 按 `1613387` 构建的包在 `2206568` 上照常加载 | `build-sensitive` | `runtime-confirmed`（只到加载、渲染和发光，见 §6） |
| 效果 = 贴图 RGB × 亮度 | `hypothesis` | 与实机观感一致，没有反编译着色器 |

## 5. 被否定或收窄的说法

- 「HL 不能新建材质实例，所以加不了新效果」→ 收窄：不能新建，但已有实例可以加父材质默认排列里已有的非静态参数。
  `AGENTS.md` 里「不新建材质实例」这条规矩不变。
- 10 月记录的「HL 的菜单接受绝对坐标点击和按键」→ 在 `2206568` 的主菜单上不成立（[构建流水线](../BUILD_PIPELINE.md) §11）；是游戏更新还是输入方式造成的，没有查清。

## 6. 没有观察到的

- 亮度在白天、夜里、室内暗处各是什么样：用户确认发光时的光照条件没有记录。发行 README 写的「夜里和室内暗处也看得清」没有单独确认。
- 新版本上没有重新做 10 分钟连续游玩的闸门（[验证与发布](../VALIDATION_AND_RELEASE.md) §2）；v1.2 的物理、表情在新版本上没有单独评价。
- 过场特写里的发光、男版（不在发行包里）。
- [技术合同](../TECHNICAL_CONTRACTS.md) §2 的格式结论（section 多出的 uint32）没有在新版本上重新 dump 原版网格比较，只由 mod 网格照常加载渲染间接支持。

## 7. 最小复现检查

1. CUE4Parse dump 一个原版、没有静态参数覆盖的 `MM_Prop` 子实例，确认两个参数的名字、类型和 ExpressionGUID 与 [技术合同](../TECHNICAL_CONTRACTS.md) §3.1 一致。
2. 只改一个实例：`tex_clone.py` 克隆一张同尺寸的已 cook 贴图并换进一张纯色 DDS，`mi_params.py` 加两个参数，看它读回的参数数组。
3. `retoc to-zen` → `retoc verify` → 装进 `~mods`，在暗处看这个部件。
