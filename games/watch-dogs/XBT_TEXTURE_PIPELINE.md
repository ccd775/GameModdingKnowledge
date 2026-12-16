# XBT 贴图管线

`char01` 的贴图是成对的流式 XBT：低流文件带完整 mip 链，`_high` 文件只有顶层一级。低流的文件头里写着高流的虚拟路径，
所以替换时保留原 XBT 的文件头和文件名，只换里面的 DDS。

两种做法：

- **texconv 配对构建**（1.3.0 用的）：`build_xbt_pair.py` 从一张 PNG 生成一对低流 / 高流（§2）。
- **不用 texconv**：便携包的 `xbt_encode.py` 保留原 XBT 和它的 DDS 头，逐个 mip 级用 Pillow 做 DXT1 / DXT5 编码；
  尺寸、格式、mip 数必须与原 XBT 一致。Karin_Original 的 VRM 路线用这一种。命令见[便携包](../../portable-kits/watch-dogs/README.md)。

其他已知的格式事实：

- 加大漫反射（VRM 构建器的 `texture_size`）只改 DDS 头和低流的 0x19 字节，布局沿用 char01 已有的贴图。
- 单文件贴图（整条 mip 链在一个文件里，WC2 自带的贴图就是这种）用高流的 XBT 前缀，0x19 字节改成 mip 总数。
  XBT 里的 4 字节 ID 可以沿用原文件的：WC2 新增的贴图也共用 ID，说明它不与路径绑定。做法见 [Windy City II 兼容](WINDY_CITY_2_COMPAT.md)。
- 发布构建不用 `xbt_tool.py --force`，它只用于格式实验。

## 1. 审计原版贴图

```powershell
python pipeline/audit_xbt_templates.py `
  .work/vanilla_char01/graphics/characters/char/char01 `
  .work/texture_audit
```

输出 `template_matrix.csv` 方便挑选，`template_matrix.json` 记录每个文件的完整元数据、哈希、低流 / 高流配对和校验问题。
退出码非零表示缺了某个流、有落单的高流文件，或者配对方式不符合预期。模板审计只在同一目录内配对，不递归猜测。

## 2. 构建一对流式贴图

```powershell
python pipeline/build_xbt_pair.py `
  source.png `
  donor/char01_head_v2_d2.xbt `
  donor/char01_head_v2_d2_high.xbt `
  output/directory
```

构建器把 PNG 转换两次：一次按低流原文件的尺寸和 mip 链，一次按高流原文件的尺寸、只出顶层一级。然后逐字节保留各自原 XBT
的文件头，注入对应的 DDS。输出文件名沿用原文件名，因为低流文件头里嵌着高流的虚拟路径。输出已存在时拒绝写入，除非显式给出
`--overwrite`。

带 alpha 测试的贴图，先检查源图和材质。可选参数 `--separate-alpha` 和 `--alpha-threshold 0.5` 可以用，但效果必须在游戏里目视确认。

## 3. 冒烟测试

```powershell
python pipeline/test_xbt_pair_pipeline.py
```

测试覆盖原版 `char01` 贴图里出现的全部 8 种配对签名：DXT1 和 DXT5、方形和长方形、每一档分辨率，DirectXTex 能解析，
原文件头逐字节保留，DDS 元数据和字节长度精确，`xbt_tool.py` 提取再注入逐字节一致，高流 DDS 不匹配时被拒绝。

## 4. 限制

- 构建器只接受 XBT 123 版、内含旧式 DXT1 或 DXT5 DDS 的成对原文件；单独的 XBT 和未知格式会被拒绝。
- 它不分配材质、不改 XBG、不做 UV 图集，也不判断哪张角色贴图属于哪个材质槽。
- 它不重新解释法线贴图的通道，不选择色彩空间转换，也不保证 BC 压缩质量。源图在转换前准备好，最终效果在游戏里检查。
- 随包的 `texconv.exe` 钉了哈希。换用别的可信版本时，要同时给出它的 SHA-256（`--texconv`、`--expected-texconv-sha256`）。
- 结构测试通过不能代替游戏里的渲染检查。
