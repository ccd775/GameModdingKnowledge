# 案例：Karin × Duncan Walpole（2026-07-22 – 2026-09-06）

目标：把 Karin 做成 Duncan Walpole 服装（Duncan's Robes）的完整私用替换。参考 mod 是 Kamzik123 的 Carl Johnson Playable 1.0；
源模型是 `karin_D7-E4-04.blend` / `.fbx`，1.1 起改用 UV 优化版 `karin_D7-E4-04_uv_optimized.blend`。源模型、参考 mod、
游戏资源和发布包都不随本库发布。游戏 build 先后是 `24326718`、`24424450`、`24833802`（[格式研究](../FORMAT_RESEARCH.md) §1）。

候选按字母编号（R、S、T …… AY），发布版另有版本号。Mesh0 = `0x00000081786E922F`，Mesh1 = `0x0000009611D6CEAE`。

## 1. 版本轨迹

### 1.1 1.0 之前：把模型正确显示出来（BuildID 24326718）

| 候选 | 改动 | 结果 | 学到了什么 |
| --- | --- | --- | --- |
| 原样重建 | 参考 patch 解码后按同样布局重新压缩，资源不变 | 进到可玩的船上存档，没有容器级崩溃（`runtime-load-pass`） | 重打包路径可用；不涉及 Karin 资源 |
| 早期编译 | Karin Mesh 没反转绕序；某版 diffuse 漏了 `-srgbi` | 表面发黑；颜色套了两次 sRGB | — |
| J、K | 绑定和 Mesh UV 的诊断 | J 证明两个 Mesh 经参考 Material 直接找到三张 TextureMap | 不需要自造 TextureSet 或新 ID |
| N | 反转绕序 + 纯品红 diffuse | 大面积纯色正常显示 | 发黑是绕序，不是材质绑定 |
| O | 反转绕序 + 512 的正确 sRGB diffuse | Animus、实战、运动中都正常渲染 | diffuse 链路正确 |
| P | 恢复 2048 的作者表面贴图（全强度法线） | 强烈斑驳 | — |
| Q | 参考 specular + 法线 XY 强度 0.25 | 仍明显斑驳 | 降强度不够 |
| R → **1.0** | 参考 Material 和 specular 原样；改四个资源：两个反转绕序的 Mesh、2048 正确 sRGB diffuse、强度 0 的平坦 `BC5_SNORM` 法线 | 表面干净。agent 实机截图 8 项正常：Animus、夜间实战、背面与走动、同步、跳跃、较亮光照下转镜头、重启读档进实战（`runtime-load-pass`）。之后用户手动关掉会话、停止继续测 R；9 项未测（§3），作为已知风险以私用版发布 | 源切线空间法线与 BFR 切线基不兼容，先用平坦法线 |

### 1.2 1.1 与几何修正

| 候选 | 版本 / 日期 | 改动 | 结果 | 学到了什么 |
| --- | --- | --- | --- | --- |
| S | — | UV 优化版源模型，绑定仍用 `rigid_hybrid_pivots` | 大腿根过高、短裤不完整 | root 与两侧 UpLeg 被映射到几乎同一高度（源落差 86.424 mm）；没有缺任何几何 |
| T | 1.1 暂存；2026-07-24 安装 | `rigid_hybrid_grounded_axial_pelvis`：保留骨盆间距，下肢按骨轴缩放 | 离线阈值全过；没有单独的实机结论 | 见 [角色替换](../CHARACTER_REPLACEMENT.md) §5.3 |
| U | 1.1 首版；2026-07-24 安装 | 只把两块袜子 / 护腿的 diffuse 恢复为原色 | 没有单独的实机结论；后被 W 取代 | 发白来自 emissive 与 diffuse 的取最大值合并 |
| V | 离线实验室 | 量化 UV 后重算 Mikk 并重投影法线、spec / gloss / WaterFlow 探针、多 primitive 写出器 | 离线全部就绪，没有构建整合 Forge | 单变量顺序见 [角色替换](../CHARACTER_REPLACEMENT.md) §4.7 |
| 1.2 | 2026-07-24 安装 | V 的改动一次装上：Mikk 拆分 Mesh、重投影 −Y 法线、语义 RG specular、SpecGloss 1.0、WaterFlow 0.25 | 实机结论没有记录；被 W 取代 | 违背单变量规矩的整合观察版 |
| W → **1.1** | 发布 | 纯 diffuse 的 8×8 优先级图集（零 emissive 合并），只改 UV 重编两个 Mesh；平坦法线；参考 Material 和 specular | 实机定向观察（穿 Duncan Walpole's Robes）：骨盆 / 短裤修正和纯 diffuse 方向成立；鞋底轻微入地；发与脸、衣与裤之间接触阴影过重 | — |
| X | 2026-07-25 安装 | 脚部布料按 R / S 的最低点抬 2.12 mm；Material `0x67`（`IsExcludedFromScreenSpaceShadows`）00→01 | 脚仍入地，发-脸阴影仍重（`runtime-rejected`）；未发布 | 基准取错：该对齐游戏鞋子的接触面，差约 77.57 mm；单开这个 flag 看不出效果 |
| Y | 2026-07-25 安装 | 按 Carl 的鞋底接触面抬 79.69 mm（刚性鞋块整块平移）；每个 Mesh 拆两个 primitive，第二个不投影 | 用户确认鞋底高度正确；同一截图里头发和布料严重拉伸（`runtime-rejected`） | 游戏不按 `min_index` 当基顶点，只能单 primitive；贴地几何保留 |
| Z | 2026-07-25 安装 | Y 的几何改回单 primitive；Mesh1 `shadow_caster` 1→0（偏移 `0x1AB8BE`） | 鞋底高度对，拉伸消失；但屈腿时两腿漏肤（左短袜最明显），头被压扁：脖子太短，下巴反复穿领子。未替换 1.1 发布 | — |
| AF | 离线 | 屈腿袜子 / 皮肤局部修补 | Blender 姿势检查通过，从未安装 | — |
| AI | 2026-07-26 安装 | AF + 头部连通块上移 40 mm、领子刚性上移 24 mm、颈部椭圆过渡；位置量化 2.02 | 安装通过；被 AJ 取代前没有回报实机结果。它的几何此后一直被继承 | 两个领子权重变体增加动态穿插，被否 |

### 1.3 口腔、部署方式与收尾

| 候选 | 版本 / 日期 | 改动 | 结果 | 学到了什么 |
| --- | --- | --- | --- | --- |
| AJ | **1.5**；2026-07-26 安装 | AI + 服装视觉 BuildTable `0x330557EC362` 里 `TargetGraphicObject` 的 8 字节置零（同尺寸） | 牙齿没被藏住；BuildID `24424450` 下反复以退出码 3 退出，禁用后游戏正常启动（`runtime-rejected`） | 空 ClassID 不是「隐藏」 |
| AK | **1.5.1** | 恢复 AI 的 BuildTable；胸部权重对齐 + 内缩；牙齿选择器 5 个 LOD 退化，作为 3 个顶层条目镜像原生拓扑；仍是独立 patch_02 | 用户启动即崩溃（`runtime-rejected`） | 推翻「AJ 的空目标导致崩溃」；共同因素是旧参考派生的独立容器 |
| AL | **1.5.2** | 第 1 阶段：只有服装四行，解码内容与 AK 相同，改用原生 BMS 参数追加进 boot 并改指向。牙齿三行另备为第 2 阶段，安装被代码锁住 | 启动检查交给用户，结果没有单独记录；1.5.3 在它之上安装后能进游戏截图 | — |
| AM | **1.5.3**；2026-08-08 | chest v3 服装条目 + 三条牙齿链，一个事务改四行 | 用户截图：`0x244130CE35A` 是牙齿，但不是游戏里那个 Edward 面部变体；看得见的乳头是 v3 遮罩外的独立连通块 | — |
| AN | **1.5.4** | chest v4（乳头两连通块退化）；4 条口腔选择器 12 个 Mesh 退化；两个 Mesh 都不投影；13 行事务 | 牙齿仍在 | 这四条也不是唯一来源 |
| AO | **1.5.5** | 服装视觉表也引用了 Edward 全头选择器 `0x245C69AAA0C`，它说话时会动，当时判断这是唯一能解释「牙齿在每次只换牙齿后都还在动」的链。退化它的 4 个 LOD（共 53,083 三角形）；Material `0x65` 01→00、`0x67` 00→01；两行事务 | 牙齿仍在；角色的正常投影被破坏（两个假设都 `runtime-rejected`） | 全局关投影不可取 |
| AP（含 AT） | **1.5.6** | 玩家根闭包里 2 条活跃口腔选择器的 9 个 Mesh 退化（boot 5 行 + patch_01 1 行）；背部外层布料刚性外移 6 mm；恢复 Z / AI / AM 的阴影合同；7 行双归档事务 | 口腔投在脸上的阴影消失，但一个尖形的原生面部附件还在；腰带掉到白短裤后面 | patch_01 的高优先级同 ID 行要一起改 |
| AU | **1.5.7** | 面部附件 `0x219100E82CE` 的 5 个 LOD 退化（patch_01 三行）；腰带 342 个顶点恢复原位；boot 1 行 + patch_01 3 行 | 可见的口腔没变（`runtime-rejected`） | — |
| AV | **1.5.8**；2026-08-30 否 | 面部根表里对头部主表 `0x227F7B610C3` 的 9 字节引用置空（boot 第 9,163 行，单行事务） | 牙齿和牙龈消失，但两只眼睛离开眼窝出现在胸前（`runtime-rejected`） | 头部主表还管眼睛骨架；不再置空整个头部主表 |
| AW | **1.5.9**；2026-08-30 否 | 恢复根行；清 dynamic-head 子树里 97 个叶子 GraphicObject Handle（boot 91 条 + patch_01 6 条），与眼睛骨架子树零交集 | 眼睛回位，牙齿和口腔几何回来（`runtime-rejected`） | 46 张解析不了的 key4 表里没有 GraphicObject，剩下的头不来自漏掉的 key4 叶子 |
| AX | **1.6.0**；2026-09-05 否 | 清眼睛骨架根 `0x228EA92F0B2` 下 91 张叶子表的 182 个 GraphicObject Handle；离线校验极其完整，改动严格限制在 182 个 ID 窗口内 | NPC 头部消失，Karin 的口腔仍在（`runtime-rejected`） | 这些是 NPC 共用表。断言再多也证明不了只影响玩家 |
| 恢复 | BuildID `24833802` | 9 月更新只改了 EXE 和 patch_01。恢复 AW / AX 改过的 182 行 boot，截掉已备份的追加尾 | boot 回到精确的 AU | 不绕过旧安装器的版本检查 |
| AY | **1.6.1** | 服装可见性规则里原生口腔 `0x256689B49E2` 的 `Active` Bool 1→0；恢复此前各版改过的 21 行共享 Mesh / LODSelector；眼睛、骨骼、权重、贴图都不动 | 用户 2026-09-06 确认最后这次修复实机没有问题（`runtime-confirmed`） | 正解在服装实例的属性覆盖里 |

1.6.1 的最终内容 = AU 的服装条目（W 的图集和平坦法线、Y 的贴地、AF 的腿部、AI 的头颈、AK / AM / AN 的胸部、AT 的 ClothB
外移、AU 的腰带恢复、Mesh0 投影 / Mesh1 不投影）再改一个 Bool。

## 2. 转折点

- **黑面**：第一反应是怀疑材质绑定。N 用纯品红做单变量对照，一步定位到三角形绕序。
- **斑驳**：降法线强度（Q）不够，平坦法线（R）才干净。后来 V 找到更深的原因：1/2048 的 UV 量化让小 UV 岛上的 Mikk 切线变了。
- **骨盆**：S 看起来像「缺了几何」，其实是 root 与 UpLeg 的枢轴高度塌在一起。先查几何是否齐全，再查绑定映射。
- **贴地**：X 拿自己历史版本的最低点当基准，差了约 77.57 mm。Y 改用参考 mod 编译后的鞋底接触面，一次就对。
- **多 primitive**：Y 的离线检查全过，因为离线解析器用了游戏并不使用的 `min_index` 基顶点假设。离线自洽不能证明游戏接受。
- **游戏更新**：AJ、AK 两个独立 patch_02 在新 build 下都启动失败，AK 推翻了「是 AJ 的空目标导致崩溃」。改为按原生压缩参数
  （先逐字节复现原条目）向 boot 追加改指向，此后的版本都能进游戏。
- **口腔**：从 AJ 到 AX 的十个口腔版本都在下游找「哪块几何是牙齿」，改动的层级一换再换（单个目标 → LOD → 全头 → 头部主表 →
  叶子 → 共享表），两次越界（AV 眼睛跑到胸前，AX NPC 头部消失）。最后回到上游：参考 mod 自己在服装规则里把原生口腔设为 `Active`，
  改一个 Bool 就解决。
- **腰带**：AT 只看「布料间距 < 5 mm 的样本数」这个代理指标，没看清被移动的是哪块部件，把腰带当成了 AO 层。

## 3. 交给用户检查的项与未测范围

1.0 明确未测的 9 项：近距离正面 / 脸、持续跑动 / 待机、跑酷 / 攀爬、战斗、游泳、船 / 雨 / 湿润、过场 / 近距离面部动画、远距离 / LOD、
完整的光照 / 阴影 / 湿表面矩阵。

之后各版交给用户的检查项（大多没有逐项回报，只记录了失败点）：

| 版本 | 检查项 |
| --- | --- |
| T | 待机 / 蹲、走 / 跑、跳 / 攀、战斗、游泳、屈髋 / 外展、膝窝、靴裤边界、短裤开口、鞋底穿插 |
| W | 其余动作、过场、存读档、远近 LOD |
| X | 双脚在待机、走跑、斜坡、楼梯、起跳落地、蹲下时的接地；同样阳光 / 阴影下的发-脸和上衣-裤子接触阴影，且正常地面影子保留。flag 无效或地面影子消失都算假设失败 |
| Y | 双脚在待机和地形过渡中的接地、抬高后不悬空、接触阴影是否减轻、地面影子是否保留 |
| AI | ① 坐、蹲、深屈膝时两条袜子和露出的皮肤，尤其左短袜；② 待机、移动、斜坡、楼梯、起跳、落地时的两个鞋底；③ 静止、俯仰、左右偏航时的脖子长度、下巴 / 领子间隙、肩部过渡、附件接缝；④ 发-脸和衣物自阴影、Mesh0 的地面影子轮廓、Mesh1 头发 / 布料稳定；⑤ q=2.02 且包围盒不变后的近 / 远机位和 LOD / 剔除；⑥ 走、跑、攀爬、战斗、游泳、过场、坐姿动画、存读档 |
| AJ | 静止 / 说话 / 过场、眨眼和眼睛可见、移动、跑酷、战斗、袜腿覆盖、鞋底接触，以及继承的 AI 几何 |
| AK | 全部 5 级距离 LOD、面部动画和眼睛、每一档持枪容量、胸部形变姿势、继承的回归矩阵 |
| AL | 启动 |
| AM | 启动、所有牙齿 LOD、升级手枪后的胸部姿势、蓝色下胸带形变、继承几何 |
| AN | 多个距离的近景 / 过场牙齿、持枪升级姿势下的两侧乳头、白天和夜间的脸 / 衣服亮度、地面影子的取舍 |
| AO | 各距离的说话 / 过场牙齿、混合光照下的自阴影、地面影子的取舍 |
| AP | 近 / 中 / 远 LOD 下说话和过场的牙齿及其在脸上的阴影；正常的地面 / 投影是否恢复；亮暗场景下背部布料层的 AO；6 mm 外移带来的轮廓或接缝变化；继承的胸、袜、脚、颈、UV、武器 |
| AU | 各 LOD 下说话和过场中的尖形面部物体、静止和动画中的黑腰带、保留的 ClothB AO 改善、正常投影，以及继承项和启动 |
| AV | 闭嘴和说话时、正面 / 侧面 / 低角度、多个 LOD 下的原生牙齿和牙龈；Karin 的脸、眼睛、头发、服装、腰带、武器、身体动画、投影、启动和继承修正 |
| AW | 眨眼、注视、转头、说话、过场、LOD 切换中眼睛都在眼窝里，胸前没有眼睛碎片；正面 / 侧面 / 低角度看不到牙齿和牙龈；腰带、胸、袜、脚、颈、头发、衣服、武器、UV、颜色、AO、投影保持 |
| AX | 眼睛位置和动画正确；说话、过场、近 / 侧 / 低角度、LOD 切换中原生牙齿、牙龈和全头几何都不出现；继承项 |
| AY | NPC 头部完整；说话和低角度时 Karin 脸上不透出原生口腔；Karin 眼睛正确；服装、腰带、腿和脚的修正保留 |

未解决 / 未检查：

- 1.6.1 的确认范围以用户的那次实机为准；全动作、全地图、上面各表的逐项矩阵没有逐一回报。
- 1.2 的实机结论没有记录。V 实验室的法线符号、spec 通道、SpecGloss、WaterFlow 都没有在实机里选定；最终版仍是平坦法线和参考
  specular，作者法线的表面细节没有进游戏。
- 作者的自发光没有打包（槽 4 是 `ZoneMap`，自发光绑定未证实）。作者原意的 alpha-test、软 alpha、深度和排序没有做。
- 多材质运行时资源做不了：重建器不能分配新的 Material / Texture 资源，游戏也不接受多 primitive。
- 4096 贴图没有在游戏里验证；图集在 LOD 6 起可能跨槽渗色。
- W 报告的发-脸、衣-裤接触阴影，最终靠「Mesh1 不投影 + ClothB 外移 6 mm」处理，没有单独的实机评价记录。
- AN 的乳头退化、AM 的 chest v3 没有单独的实机结论记录。
- T 之后仍有的离线残差：目标 Hips / UpLeg 枢轴与拟合源差约 44.947 / 60.027 mm，小腿 / 脚的轴向缩放约 1.09345 / 1.07017，
  个别极端边仍在；AI 的连通块 87 比较器报警照记未豁免。
- 面部附件 `0x219100E82CE` 的零售语义名未知。原生眼球选择器 `0x1F4353D91FE` 仍按服装规则启用，没有单独检查。
- 1.6.1 装在 boot 的追加尾和四行改指向上。游戏再更新时，按 [角色替换](../CHARACTER_REPLACEMENT.md) §1、§9.5 重新清点 build
  和 patch_01 的同 ID 覆盖，没有在新 build 上验证过。

## 附：各版脚本

都是私有项目脚本，不随本库发布；子命令的含义见 [角色替换](../CHARACTER_REPLACEMENT.md) §9。

| 版本 | 构建 / 校验 | 安装 / 发布 |
| --- | --- | --- |
| R / 1.0 | `rebuild_forge_v50_patch.py`、`extract_forge_v50_bms.py`、`validate_final_forge_payload.py` | `build_private_release.py`（`--self-test`、无参数、`--verify`） |
| T | `build_v11_downstream.py --candidate-profile t`（`--self-test`；`--plan --through release`；`--execute --through release --release-timestamp`） | — |
| U | `audit_sock_texture_regions.py`、`build_sock_diffuse_only_mask.py`、`build_candidate_u_sock_diffuse_atlas.py`、`validate_candidate_u_sock_diffuse_atlas.py`、`validate_candidate_u_compiled_diffuse.py`、`validate_candidate_u_delta.py` | `build_candidate_u_release.py`（无参数、`--verify`） |
| V | `analyze_bfr_native_duncan_materials.py`、`analyze_bfr_native_texture_sets.py`、`reconstruct_bfr_native_emissive_dds.py`、`selftest_bfr_multimaterial_mesh.py`、`scan_local_bfr_feature_templates.py`、`build_candidate_v_material_lab_handoff.py` | — |
| 1.2 | `build_karin_v12_integrated.py`（无参数、`--verify`） | 同一脚本 `--install` |
| W | `build_karin_priority_atlas_v11.py`、`validate_karin_priority_atlas_v11.py`、`validate_karin_priority_atlas_mip_v11.py`、`validate_candidate_w_uv_only_change.py`、`validate_candidate_w_forge_delta.py` | `build_candidate_w_release.py`、`publish_candidate_w_v11.py`（都是无参数、`--verify`）；`install_candidate_w_v11.py`（`--install`、`--verify-installed`） |
| X | `build_candidate_x_groundfix.py`、`validate_candidate_x_groundfix.py`、`build_candidate_x_screen_space_shadow_material.py`、`validate_candidate_x_forge_delta.py` | `install_candidate_x_v11.py`（`--install`、`--verify-installed`） |
| Y | `build_candidate_y_hybrid_footfit.py`、`validate_candidate_y_hybrid_footfit.py`、`build_candidate_y_selective_shadow.py`、`validate_candidate_y_forge_delta.py --candidate-y-forge-sha256 <哈希> --candidate-y-mesh-sha256 <ID>=<哈希>` | `install_candidate_y_v11.py`（`--preflight-only`、`--install`、`--verify-installed`） |
| Z | `build_candidate_z_mesh1_shadow_hotfix.py`、`validate_candidate_z_forge_delta.py`（参数形式同 Y） | `install_candidate_z_v11.py`（同 Y） |
| AI | `build_candidate_ah_safe_head_lift.py`、`validate_candidate_ah_safe_head_lift.py`、`summarize_candidate_ai_head_collar_dynamic_qa.py`、`validate_candidate_ai_runtime_meshes.py`、`build_candidate_ai_forge_pipeline.py forge --execute --expected-mesh0-sha256 <哈希> --expected-mesh1-sha256 <哈希> --expected-compile-contract-sha256 <哈希>` | `install_candidate_ai_v11.py`（`--preflight-only`、`--install --execute-install`、`--verify-installed`，都带 `--target-forge-sha256` 和 `--release-manifest-sha256`） |
| AJ | `build_candidate_aj_v15_teeth_suppression.py`（`--execute-build`、`--verify`） | `install_candidate_aj_v15.py`（`--preflight-only`、`--install --execute-install`、`--verify-installed`）；`build_candidate_aj_v15_release.py`（`--publish`、`--verify`） |
| AK | `build_candidate_ak_chest_hidden_skin_relief.py`、`build_candidate_ak_native_teeth_degenerate_lods.py`、`build_candidate_ak_teeth_forge_entries.py`（`--input`、`--output`、`--report`）、`validate_candidate_ak_v151_release.py` | `build_candidate_ak_v151_release.py --verify`；`install_candidate_ak_v151.py`（同 AJ） |
| AL | `build_candidate_al_boot_injection_entries.py`、`build_candidate_al_stage2_teeth_entries.py` | `install_candidate_al_boot_redirect.py`（`--preflight-only`、`--install --execute-install`、`--verify-installed`、`--rollback --execute-rollback`）；`install_candidate_al_stage2_teeth_redirect.py --preflight-only`（安装被代码锁住） |
| AM | `build_candidate_am_chest_v3.py`、`compile_candidate_am_chest_v3_meshes.py`、`build_candidate_am_chest_v3_outfit_entry.py`、`validate_candidate_am_chest_v3_release.py`、`plan_candidate_am_v153_combined_redirect.py` | `install_candidate_am_v153_combined_redirect.py`（同 AL 的四个子命令） |
| AN | `build_candidate_an_nipple_suppression.py`、`compile_candidate_an_v154_meshes.py`、`build_candidate_an_v154_outfit_entry.py`、`build_candidate_an_v154_runtime_teeth_entries.py`、`validate_candidate_an_v154_independent.py` | `install_candidate_an_v154_combined_redirect.py`（`--plan`、`--install --execute-install`、`--verify-installed`、`--rollback --execute-rollback`） |
| AO | `build_candidate_ao_v155_native_head_entry.py`、`build_candidate_ao_v155_combined_shadow_material.py`、`build_candidate_ao_v155_combined_outfit_entry.py`、`validate_candidate_ao_v155_combined_independent.py` | `install_candidate_ao_v155_dual_redirect.py`（同 AN） |
| AP | `build_candidate_ap_v156_live_oral_entries.py`、`build_candidate_at_v156_rigid_outer_clearance.py`、`build_candidate_at_v156_outfit_entry.py` | `install_candidate_ap_v156_dual_archive.py`（同 AN） |
| AU | `build_candidate_au_v157_player_facial_attachment.py`、`validate_candidate_au_v157_independent.py`、`build_candidate_au_v157_belt_restore.py`、`build_candidate_au_v157_outfit_entry.py` | `install_candidate_au_v157_dual_archive.py`（同 AN） |
| AV | `BfrBuildTableHarness`（`parse`、`null-build-table-reference`，见 [工具链](../TOOLCHAIN.md) §3）、`build_candidate_av_v158_head_subtable_suppression.py`、`validate_candidate_av_v158_independent.py` | `install_candidate_av_v158_boot.py`（`preflight`、`install`、`verify`、`rollback`） |
| AW | `build_candidate_aw_v159_leaf_graphics.py`、`validate_candidate_aw_v159_independent.py` | `install_candidate_aw_v159_dual_archive.py`（同 AV） |
| AX | `build_candidate_ax_v160_eye_skeleton_graphics.py`、`validate_candidate_ax_v160_independent.py` | `install_candidate_ax_v160_boot.py`（同 AV） |
| AY | `recover_shared_heads_build24833802.py apply`、`build_candidate_ay_v161_local_mouth_switch.py` | `install_candidate_ay_v161_local_mouth.py`（`plan`、`install`、`verify`、`rollback`） |
