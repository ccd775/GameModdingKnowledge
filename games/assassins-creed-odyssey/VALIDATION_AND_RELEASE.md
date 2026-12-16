# 验证与发布

## 1. 离线闸门

- **索引与副本**：`aco_forge.py index` 能读全部 forge（版本 28）；`aco_locate.py find` 列出的每个目标 ID 的副本与预期一致（v1.5.6：表和身体容器在
  `DataPC_SharedGroup_00`、`DataPC_patch_01`、`dlc_43`、`dlc_58` 和 `DataPC_ACD_Connection` 里都有，[技术合同](TECHNICAL_CONTRACTS.md) §3）。
- **网格**：`import-glb` 的日志里顶点格式是 `Pos3s_Norm4ub_Col4ub_Tex2s_Joint4_8bit`、骨数 ≤ 255；`mesh-bones` 和原版比，同名骨的绑定位置差在 0.1 mm 内。
- **表情**：`face_rig.py` 的报告里眨眼的 `explained` 接近 1（v5 0.983）、下颌约 0.76；杠杆长度要和眼睛的尺度相称 —— 杠杆越长，非闭眼方向的姿势被放大得越多
  （v6 的 1.44 m 出了问题）。`pose_preview.py`：静止 = 原模型、眨眼的中间状态干净、扭转姿势在 0.5 权重下不撕裂；`aco_pose_sim.py` 看眼睑对各姿势的响应。
  **离线通过不代表实机通过**：v7 离线全部正常，实机被扫视驱动的偏移推翻。
- **物理骨架**：`aco_phys_skel.py` 的骨数和记录数与上一版一致，或者变化正好是这一版要改的。换模型时对着 `--report` 逐条链看一遍：
  参数按键合并，宽行的 `off` / `step` 会悄悄漏进去（[物理](PHYSICS.md) §2）。
- **自带法线贴图**：`normal_curl.py` 判断 G 的约定（原版 < 0）；转换后的贴图看 UV 岛边缘有没有接缝线（[技术合同](TECHNICAL_CONTRACTS.md) §8）。
- **改了共用脚本**：重建上一个已验收的版本做回归。骨架 XML 直接逐字节比；`.data` 容器每次构建都不同，要解包后逐个比内部文件。
- **payload**：每张表 `compile_fixed` 打印 `restored N null-ref padding bytes`；末行 `BUILD_OK`；7 个 `.data` 加 `skip.tsv`。改动大时把打好的数据文件重新解包
  核对对象（v1 做过）。
- **安装**：`install` 为每个 ID 打印它写进的 forge 列表；`status` 的 `source` 指向这一版的 payload。
- **lilToon 层**（[lilToon](LILTOON.md) §12）：`build_lt.py` 日志有 `replacing 12 G-buffer PS`（含 4 个 instanced）、新的 `MaterialTemplateHash`，每个 PS 过了签名检查；
  `KARIN_LT=0` 编出的 PS 在模拟器里对原版位精确（o0–o4、discard），交付的 LT 构建在 8 个变体 × 300 个随机输入上 0 个坏值、o4 ≤ 0.001；
  重新解包 LOD0，材质 → 私有模板 → 私有容器、算子句柄都在副本内；交付构建不带任何 `--define`。
- **共用着色器 / 表生成脚本改过**：PicodraTech 的表和 fxc 输出不变；配置模型的 `lt_masks.py` 加新功能后，WatchCat 的输出逐字节不变（UnendingFlame v1.1 时核对过）。

## 2. 实机闸门

1. 游戏关闭；`uninstall`（旧版）→ `install` → `status`。用户在测试机上时，先问再结束游戏。
2. 读测试存档：正面、背面、侧面截图看装备是否隐藏、有没有残留的辫子 / 脸、贴图是否正确。
3. 跑动、急停：裙片和大腿、双马尾 / 尾巴 / 耳朵的摆动。
4. 脸部特写：静止几秒和眨眼。眼睑的问题是几帧之内的切换，**请用户录 10–20 秒的录像**，逐帧看两只眼（[开发工具](DEV_TOOLING.md) §5）。
5. 对话 / 过场里的强表情（至今没做）。
6. lilToon 版（[lilToon](LILTOON.md) §15）：先确认不崩、Karin 不是品红；白天户外看明暗交界、matcap、发光；**再去一个暗处**（墓穴、洞穴或夜里）看发光有没有过曝、
   有没有把画面压黑 —— 只在白天看会漏掉曝光问题；拉远看 matcap / 发光 / 细线流光还在不在；近景、远景看抖动渐隐的边。
7. 收尾：退出游戏或留给用户；删掉测试机上的临时文件和计划任务；释放桌面锁；告诉用户测试期间写了哪些自动存档。

## 3. 可重新部署的包

v8 打成一个不依赖构建环境、能在别的机器上重新部署的包 `ACOd_KarinOriginal_v8`（zip 5 766 118 字节，SHA-256
`697c02e25bb6ecf29749114cc3d41447fcea55ad4b941cb98f6c6fa4455773b7`）。zip 含游戏数据和模型，**私有，不发布**；这里只记结构和做法。

```text
ACOd_KarinOriginal_v8\
  payload\           7 个数据文件 + skip.tsv（与用户实测的 build_v8 逐字节相同）
  aco_install.py     安装器（= 便携包 scripts/aco_install.py 的项目原件，SHA-256 7672e2bd…）
  _env.cmd           找游戏目录和 Python
  install.cmd        先卸载旧安装，再安装 payload\
  uninstall.cmd      卸载
  status.cmd         查看状态
  README.md          中文说明：内容、要求、安装 / 卸载、原理、注意事项（更新游戏前先卸载）、已知限制、文件
  BUILD_INFO.json    版本、游戏、状态、各步参数、每个 payload 文件的字节数与 SHA-256、安装器哈希
  MANIFEST.sha256    除它自己以外所有文件的 SHA-256
```

- `_env.cmd` 的查找顺序：第一个参数 → 环境变量 `ACO_GAME_DIR` → Ubisoft Connect 的注册表
  `HKLM\SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs\5059` 的 `InstallDir`。把 `/` 换成 `\`、去掉末尾的 `\`，要求目录里有 `ACOdyssey.exe`；
  Python 先找 `py -3`，再找 `python`。找不到时说明原因并给出手动指定的用法。
- `install.cmd`：`call _env.cmd %1` → `aco_install.py uninstall` → `aco_install.py install "%~dp0payload"` → 提示「更新或校验游戏文件前先 uninstall.cmd」。
  `uninstall.cmd` / `status.cmd` 同样先 `call _env.cmd %1`。任何一步失败都以非 0 退出。
- `.cmd` 文件不在便携包里（仓库不收 `.cmd`），按上面的描述重写即可；`aco_install.py` 用便携包的版本时，`_env.cmd` 设好的 `ACO_GAME_DIR` 照样生效。
- payload（v8）：

  | 文件 | 字节 | SHA-256 |
  | --- | --- | --- |
  | `00000103E739C903_ACD_CHF_PLA_Kassandra_VisualMaster.data` | 682 | `c64fc5e6f7082d7a5caa76cd63bcb97dee3ef61b2ff783b5eea0a20f4dd81f2c` |
  | `00000104280E464B_ACD_CHF_PLA_B01_A01_BodyKassandra.data` | 815 495 | `712b260e589e01f224b99d5f8d8b73ce0e83401f659bce29cf3746a00cce785a` |
  | `00000104280E4653_ACD_CHF_PLA_B01_A01_BodyKassandra_LOD0.data` | 4 890 287 | `2916cefafb4ab157e38fae20abd08d084bbfdb466f248bdf516295c7573b557e` |
  | `00000146D5F5EB4C_ACD_CHF_PLA_Kassandra_Hair.data` | 507 | `c145da0813d694407b3f06b4f7b4c2dbd4c5281c57a968ab6526cf5437bc4356` |
  | `0000016424DFAD4B_ACD_CHF_PLA_Kassandra_Head.data` | 1 485 | `f408e657be18c4d6a374fe254af1ad0805e64843c18e3cdde0dcfdb8b73a2985` |
  | `0000018482B71630_ACD_CHF_PLA_B01_A01_BodyKassandra_LOD1.data` | 305 434 | `62cff4b84813060a4fa38ca7d7f3e19f8bff67c282b1bbb610dd624231166fc5` |
  | `00000194D13C465D_ACD_CHF_PLA_Hair_NEW.data` | 15 537 | `640ab46440c5008611cfd52723c810bd1bfbda083cdb0738c6c4bb9d7abfe6af` |
  | `skip.tsv` | 46 | `83e8e43f3e3d215a588842f564b882d4889f27338bd81bf0b5dd50af443f4e70` |

- **实测重新部署（2026-10-23，测试机）**：把包解压后运行不带参数的 `install.cmd`：从注册表 `…\Installs\5059` 的 `InstallDir` 找到游戏目录，卸载了之前的安装
  状态，把每个 ID 写进全部副本（根目录和 `dlc_*` 下的 forge，包括 `dlc_58` 的 `DataPC_ACD_Connection`）；`status.cmd` 显示来源是包里的
  `payload`。payload 与用户实测的 build_v8 逐字节相同，实机结论按身份继承；这次重新部署本身记录的是安装层面的结果。

- **第二个包 `ACOd_KarinPicodraTech_v1`（2026-10-24）**：结构、安装器（SHA-256 `7672e2bd…`）、`.cmd` 入口与 v8 包相同，`BUILD_INFO.json` 和 `MANIFEST.sha256`
  由 `make_dist.py <包目录> <payload> <info.json>` 写出并打 zip（13 884 565 字节，SHA-256 `455a08b4b4c3934d5fc86b5a295673f3ee5ab5579b99d36e0f0e062d37668117`；
  payload 哈希见 [案例](cases/KARIN_PICODRATECH.md) §4）。payload 的 7 个 ID 与 v8 相同，两个包共用安装器和 `<游戏目录>\.karin_aco_state.json`；
  卸载只依据状态文件，所以按安装器的逻辑，任一包的 `install.cmd` 都会先卸掉另一个再装自己（当时是推断；2026-12-13 起在测试机上实际切换过，见下文）。`MANIFEST.sha256` 用 `sha256sum -c` 核对通过；2026-10-24 时**这个包没有装过**（后来装到了测试机上，[案例](cases/KARIN_PICODRATECH.md) §6）。

- **自带 Python（2026-10-28）**：两个包都加了 `python\`（python.org 3.13.9 embed-amd64，只留 `python.exe`、`python313.dll`、`python313.zip`、`python313._pth`、
  两个 VC 运行库和 LICENSE，约 9.8 MB），`_env.cmd` 优先用它，系统的 `py` / `python` 只作后备；入口只有 `.cmd`，不受 PowerShell 执行策略影响。
  payload 不变（哈希比对）；zip 变成约 12.3 MB / 20.4 MB（v8 包现在的 zip SHA-256 `ddf20986…`，上面的 `697c02e2…` 是 10-23 那一版）。在合成的游戏目录上测过：
  PATH 只有 system32、`PYTHONHOME` / `PYTHONPATH` 是乱值、包路径带空格、括号、`&`、引号和中文，安装 / 状态 / 卸载都正常、卸载后 forge 逐字节还原。
- **双 payload 包（2026-12-15 起）**：lilToon 版放 `payload\`（`install.cmd`），不带 lilToon 层的基础版放 `payload_basic\`（`install_basic.cmd`），
  lilToon 版在别的环境里出问题时可以直接换。两个 install 都先卸载再安装。

| 包（私有，不发布） | 日期 | zip | lilToon 版 LOD0 SHA-256 | 状态 |
| --- | --- | --- | --- | --- |
| `ACOd_KarinPicodraTech_v3` | 12-16 | 33 161 308 B，`2519f6eb…` | `acefd305…`（基础版 = v2，`1396f634…`） | agent 实机：墓穴、火光室内；白天未复看 |
| `ACOd_KarinWatchCat_v1.1` | 12-16 | 49 562 474 B，`6dada24e…` | `5f1d37fa…`（基础版 `b55677df…`） | agent 实机：黄昏、室内、墓穴 |
| `ACOd_KarinUnendingFlame_v1` | 12-15 构建，12-16 重新打包（payload 不变） | 38 476 446 B，`11ac010c…` | `86759fce…`（基础版 `69bdedfd…`） | agent 实机：火光室内 |
| `ACOd_KarinUnendingFlame_v1.1` | 12-16 | 38 534 134 B，`e0689a97…` | `e18c5d56…`（基础版同 v1） | **没有进游戏** |

- 四个包的安装器都是同一个（SHA-256 `7672e2bd…`），payload 都是同样的 7 个 ID 加 `skip.tsv`；`BUILD_INFO.json` 记每一步的参数和每个 payload 文件的字节数与哈希。
  PicodraTech v1 / v2 的包在 2026-12-16 的清理里删掉了（v2 的 payload 就是 v3 的 `payload_basic\`）；WatchCat v1 的包被 v1.1 取代后删掉；UnendingFlame v1 留到 v1.1 在游戏里看过为止。
- **打包卫生**：WatchCat v1 的 zip 在 `payload_basic\` 里带进了同步客户端的一个上传临时文件（安装器只读 `*.data`，所以无害）。之后一律在临时目录里组好包、打 zip，
  复制进发行目录后对 `MANIFEST.sha256` 再核对一次，并查一遍有没有同步客户端的临时文件（[开发工具](DEV_TOOLING.md) §7）。
- **包之间的切换已实测**（安装层面）：2026-12-13 测试包的 `install.cmd` 先按状态文件卸掉了 PicodraTech v1（patch_01 forge 回到原长）再追加；
  12-16 依次装了 PicodraTech v3、WatchCat v1.1、UnendingFlame v1 进游戏看，最后留下 PicodraTech v3。

## 4. 证据分层与未测场景

| 项目 | 证据级 |
| --- | --- |
| v1：Karin 网格和蒙皮在游戏里正确 | `runtime-load-pass`（agent 截图） |
| v1：品红色、装备仍显示（只改了 SharedGroup） | `runtime-rejected` |
| v2：贴图正确、装备和卡珊德拉的脸消失；辫子残留在后颈 | `runtime-load-pass`（agent）；用户：「整体看起来都还可以」；辫子 `runtime-rejected` |
| v3：背面 / 侧面没有辫子（弓和箭袋仍在） | `runtime-load-pass`（agent 截图） |
| 比例、模型与材质（v3 起） | `runtime-confirmed`（用户：「比例什么的都可以了」） |
| 双马尾、脸颊头发物理（v4 起） | `runtime-confirmed`（用户） |
| 尾巴 / 耳朵（v5 → v6） | v5 用户：尾巴「尚可」、耳朵「不够明显」；v6 的软化 `runtime-load-pass`，用户未单独评价 |
| 裙片只向外摆 + 跟随大腿（v5 起） | `runtime-load-pass`；之后没有再报穿模，用户未单独确认 |
| 眼睑 v8（褶骨 25°） | `runtime-confirmed`（用户 2026-10-23：「看起来可以了」） |
| 眼睑 v4 / v5 / v6 / v7 | `runtime-rejected`（[表情](FACE.md) §6） |
| 虹膜挂视线骨（v6 起） | 包含在 v8 的接受里；虹膜转动幅度没有单独确认 |
| 下颌（v5 起） | `runtime-load-pass`；幅度小，未专门调 |
| 安装器卸载 | 测试机上 forge 长度回到原值；合成 forge 上逐字节还原（便携包核对） |
| 包的重新部署 | 安装层面（注册表定位、卸载旧状态、写入全部副本、状态指向包） |
| Karin_PicodraTech v1（模型、材质、物理、表情） | `offline-accepted`（拟合渲染、姿势预览、材质 XML 回读；用户要求暂不做自主测试，没有安装） |
| 改过的共用脚本对 Karin_Original 的影响 | v8 重建：骨架 XML 逐字节相同、24 个内部文件逐个相同（离线） |
| Karin_PicodraTech v2（12-15 贴图转烘） | `runtime-load-pass`（agent：读档正常、新贴图显示） |
| lilToon 路线：内嵌私有 `ACD_Tex1` 副本能加载；PE 一驻留就崩；玩家走 instanced 排列 | agent 实机对照（[lilToon](LILTOON.md) §3、§4） |
| lilToon LT1–LT3（12-15） | `runtime-load-pass`（agent）；LT1 的发光白天太弱 |
| lilToon LT4（12-15 晚）：明暗交界、matcap 光泽、发光线、袜子常亮、没有错材质的斑块 | `runtime-load-pass`（agent 截图，白天和黄昏） |
| LT4 的左袜：没有流光、没有膝盖渐隐 | `runtime-rejected`（用户实机） |
| LT4 修正：左袜的电路流光和膝盖渐隐 | `runtime-load-pass`（agent，两张相隔 4 秒的截图） |
| LT4 的发光强度在洞穴 / 暗处 | `runtime-rejected`（用户实机：过亮、暗处看不见） |
| PicodraTech v3（发光拆分） | `runtime-load-pass`（agent：墓穴、火光室内）；白天未复看，用户未评价 |
| WatchCat v1（12-15） | 没有进游戏（被 v1.1 取代） |
| WatchCat v1.1 | `runtime-load-pass`（agent：黄昏、室内、墓穴；外观、镂空、发光，物理不乱飞不穿插） |
| UnendingFlame v1 | `runtime-load-pass`（agent：火光室内；外观、镂空，双马尾 / 尾巴 / 披风自然下垂） |
| UnendingFlame v1.1（真实 lilToon 参数） | `offline-accepted`（模拟器 8 × 300 无坏值）；**没有进游戏** |
| 包之间的切换 | 安装层面实测（12-13、12-16） |

未测或未做：对话和过场里的强表情（全闭 / 眯眼姿势在 25° 闭合下可能越过闭合位置，`hypothesis`）、DLC 区域（DLC forge 里的副本装了，但没去看）、
年老的（现代篇）卡珊德拉、其它游戏版本 / 平台、4K 贴图（现在 2048）、头发透明卡片的透明效果、物理链与身体的穿插、骑马 / 游泳 / 战斗中的
裙片和尾巴（未逐项检查）。2026-12 新增的未测或未做：PicodraTech v3 在白天的发光（只剩受光份额）、Emission 2nd 图案（左袜电路以外）在夜里的样子、WatchCat rim-UV 发光的滚动和闪烁、
UnendingFlame v1.1 的任何实机检查；WatchCat / UnendingFlame 的物理调校（只粗看过）、眨眼 / 虹膜 / 嘴（没有专门看）；三个 lilToon 版在 DLC 区域、过场、
照相模式下的外观；卡通明暗在局部光（火把）和夜里的效果（只看过一次火光室内）；描边没做。用户还没有对 v3、WatchCat v1.1、UnendingFlame 给出评价。

已知限制：眨眼预计只闭约 20–35 %（v7d 量出的褶骨眨眼峰值 5–9° ÷ 25°，v8 没有逐帧量过）；v7 录像里两眼有时不一样，v8 是否还看得出没有单独确认（`hypothesis`）；弓和箭袋仍显示；嘴的幅度小。
