# 骨架重定向推广到一轮 Karin 包（2026-12-12）

范围：把新整理出的骨架重定向做法（用角色自己的比例改善游戏内骨架表现）推广到这一轮的四个 RE4 包。
方法本身见 [RE Engine 骨架比例](../../../references/RE_ENGINE_SKELETON_PROPORTIONS.md) 和 Ichel_Replace_Leon r4。本文只记录
把方法用到另外四个包时新学到的东西。四个包都只做了离线验收，没有实机测试。

| 包 | 新候选 | 主要改动 |
| --- | --- | --- |
| Karin_WatchCat_Replace_Leon | r2 | `cha000.skeleton.5` + 腰腿重定向绑定 + 102 个 cha0 列表的骨盆修正 |
| Karin_PicodraTech_Replace_Leon | r2 | 同上（同一 G 框架，数值相同） |
| Karin_SSF_Replace_Krauser | r12 | 只做骨盆修正（她的 FBXSKEL 已是自身比例），共享列表改为私有副本 |
| Karin_PicodraTech_Replace_Ada | r5 | `cha2` / `cha800` FBXSKEL + 重定向绑定 + 动作位移键重定 + 骨盆修正，共享列表改为私有副本 |

## 1. 先查包里有没有运行时骨架

网格里绑了源 T 姿势手臂，但包里没有 `cha000.skeleton.5`（Leon）或 `*.fbxskel.5`（Ada），游戏里手臂仍挂在原生关节上
（9b3d r1/r2 的同一个坑）。一轮四个 Karin 包里有三个是这样。审计方法：比较身体网格的绑定局部位移和原生骨架；差值
超过 1e-4 m 而包里没有骨架文件，就说明运行时并没有用上这组绑定。

## 2. 原路径的 cha0 骨盆补丁会影响别的角色

Leon 的 `cha0_*` 列表不只 Leon 播放：

- 主线 NPC Ada（`ch2a200_body` → `ch0CommonBank.motbank`，与 Leon 共用同一个库）；
- 主线 Krauser（`chb7.motbank` 引用 `cha0_general / damage / enemy / wp5000h`）；
- 佣兵 Krauser 和所有佣兵角色（`ch6CommonBank.motbank`）。

所以在原路径上改骨盆（Ichel r4、Karin Leon r2）会让这些角色的蹲姿也降约 3.7 cm，站立不受影响。
需要隔离时，把共享列表复制到同长度的私有路径（例：`/ch/cha0/` → `/ch/kr70/`、`/ch/ada0/`；
`ch0common` → `ad0common`；`ch6common` → `kr6common`），并改写引用它们的库：角色专属库（`chb7`、`chf7`、
`chi2_jack`、`cha8`）原地改；共享库复制到私有路径，再改身体 PFB 里那一处库路径（同长度 UTF-16 字符串，
`ch2a200_body` / `ch6i2z0_body` 各 2 处）。motbank 的结构是偏移表加内联 UTF-16 路径，没有哈希，同长度替换是安全的。
私有路径要先确认官方 PAK 和 DLC PAK 里都不存在。

## 3. 自身比例 FBXSKEL 也需要骨盆修正（Krauser）

SSF r11 的 FBXSKEL 用的是 Karin 自己的比例（骨盆 0.888 m），而 Krauser 的动作把 Hip 平移按他的高度（1.049 m）
绝对写入。离线 FK 测得：站立时脚离地 13–15 cm，行走 12–16 cm，跑步约 18 cm，蹲姿约 6 cm。修正方法与 Leon 相同
（腿部接触匹配），她的腿链要带上 Hip 和 Thigh 之间的 Hip_LV / Hip_RV。修正后与原版 Krauser 相比，中位偏差 ≤0.6 cm。
动作把 Hip z 写成 0，覆盖了她 FBXSKEL 里的 −4.4 cm；这正好让她的脚踝落在原版脚踝的位置，所以不用处理。

## 4. 动作里写了全身位移键（Ada cha8 与艾达篇过场）

Leon 的身体动作只对 root / Hip / Null_Offset / Wep 写位移键。Ada 的佣兵/艾达篇 cha8 列表和艾达篇过场（cha800_00 /
cha804_00）却对多达 80 个关节写位移键，大多正好等于原生静止值。这些键会把重定向后的关节拉回原位，所以要逐条轨道归类：

- `abs`：所有键距原生静止值 ≤2 cm → 每个键加上（新静止值 − 原生静止值）。原始浮点逐键加；量化格式改解包基值
  （0x20000 / 0x40000 / 0x80000：浮点 3,4,5；0x70000：4,5,6；0x21000–0x23000：1,2,3）；单轴格式（0x41000–0x43000）逐键改
  该轴，另两轴改常量；均匀格式（0x24000 / 0x44000）直接报错停止。
- `delta`：所有键都在 0 附近（叠加增量）→ 不动。
- `other` → 报告。Ada 实测：abs 6634 条，delta 1544 条，other 0 条。

两个格式陷阱：

- 同一段动作里，不同关节的常数轨道可能共用一个数据块（例：L/R Shin 和 L/R Foot 都存成 `(0, −0.38, 0)`），而它们的
  新静止值各不相同，不能原地改。做法是把该轨道的数据偏移改为指向本动作骨骼头里这个关节的位移（骨骼头已同步为新值）。
  动作没有骨骼头时，就删掉这条轨道：清掉 pos 标志位，把通道头指针加 20。之后由运行时骨架提供静止值。
- 动作的骨骼头（每行 80 字节，位移在 +32）也同步成新静止值。这样不论引擎把骨骼头当作绝对参考、偏移重定向基准还是
  叠加基准，结果都一致。这一点是推断，尚未实测。

艾达篇过场列表只在 DLC 包 `re_dlc_stm_2109300.pak` 里，提取时要在官方 PAK 之后回退到 DLC 包。
主线 Ada 的过场（cha200_00）和 Krauser 的艾达篇过场只写 root / Hip / Null_Offset / Wep，只需修骨盆。
面部列表把 Spine_2 写成模型空间（y≈1.2），由于 Spine_2 的世界位置保持不变，不用处理。

## 5. Ada 原生网格与原生 FBXSKEL 本来就不一致

`cha800_00` 网格和 `cha2` / `cha800` FBXSKEL 有四处不一致：root/Hip z 相差 1.7 cm（两者互相抵消，Hip 世界位置相同）、
Neck_1 旋转差 1.6°、R_Thumb3 位移差 1.8 mm（动作里写的是网格的值）。用网格校准骨架之前，先把这四个关节列为已知例外：
保留原生字节，闭合检查跳过它们。Ada 的腿下还有服装辅助骨和链骨（HolsterRing_s、*_Knit_s、*_Hip_Chain_*、
*_Zipper_Chain_* 等），它们随父框架刚性移动。趾尖骨名是 `*_Toe_End`，Leon 是 `*_ToeEnd`。

## 6. 高跟换平底的代价

Ada 穿高跟，Karin 穿平底鞋；脚框架保持原生，Karin 的趾关节相对原位前移 11.8 cm。Ada 蹲姿待机时右脚踮脚尖，Karin
较长的平底前脚掌会陷进地面约 5.7 cm。骨盆模型只用膝、踝和脚跟接触；加入脚尖接触会让走路时骨盆每步上下颠约 5 cm
（Ichel r4 已否决）。所以保留现有模型，把这一处记为已知限制，留给实机判断。

## 7. lilToon 版不必重跑

apply_liltoon 只改 MDF、贴图和母材质，从不动 Mesh、Chain、骨架或动作。所以新候选的 lilToon 包等于"旧 lilToon 包 +
基础包的新改动"：`rebase_liltoon.py` 会检查每个被带入的路径都没被 lilToon 改过、
不是 MDF/TEX/MMTR、没有路径丢失，并按原 lilToon 包在 modinfo 里插入的片段改名（PicodraTech 的旧包没改名，用 `--tag`）。
manifest 保持原包的覆盖范围。
例外：SSF 的 lilToon 版另用 `ssf_meshuv.py` 改写了三个身体 Mesh 的 Emission1 UV0，所以它的 Mesh 和基础包不同。
以后再改 Mesh（如下面第 8 节），要在两个包各自的 Mesh 上分别打补丁，不能把基础包的 Mesh 带进 lilToon 包。

## 8. 裙根挂在大腿上：大开腿站姿把短裙折叠（Krauser r13）

用户在低机位、两腿张开时看到大腿根和胯骨穿插，短裙前片被扭成 V 形。原因不在重定向，而在源模型：Unity 版 SSF 把前片和侧片
`SF_Skirt1`–`4` 的根骨直接挂在 UpperLeg 下，没有约束，腰带一圈的顶点也带约 50% 大腿权重。VRChat 的姿势幅度小，看不出问题；
Krauser 的防御、持刀站姿两腿张得很开，左右裙片各跟着同侧大腿转，在正中撕开、折叠。

修法是字节补丁，不重建网格：根骨改挂 Hip（local = inv(W_Hip) @ W_bone，世界矩阵和逆矩阵不变，要同时修父骨的子骨链表）；
裙子顶点上的大腿权重移到 Hip；腰带以下按高度和左右位置渐进跟随同侧大腿（下摆 50%，正中 ±3 cm 内减到 0），再把这三根骨头的
骨骼包围盒扩到新顶点。在 Krauser 动作帧下离线比较，翻折三角形从约 100 降到个位数；代价是大腿前抬时会从裙下顶出 2–3 cm
（迈步瞬间 5 cm）。只把根骨改挂 Hip、不加跟随时，抬起的大腿会顶出 6 cm。

没有走 Chain 碰撞：Krauser、Ashley 的原生 chain 都没有 `collisionFilterFlags` 的先例可参考（0 个碰撞体，节点 −1，组 0，
表头命中掩码全 0），而骨盆上已有的两个碰撞球在静止时就包住了裙片粒子；何况主线和展柜路线的 Chain 本来就不运行。
接 VRChat 模型时，先查裙子、外套下摆的根骨是否挂在大腿上。离线评估和渲染脚本见 Krauser 的 `krauser_skirt_eval.py` /
`krauser_skirt_render.py`，SOP r13 一节。只做了离线验收。

## 实现位置

- Leon：`Karin_WatchCat_Replace_Leon` / `Karin_PicodraTech_Replace_Leon` 的 `Scripts/retarget_binding.py`、
  `build_skeleton.py`、`patch_pelvis_motions.py`、`check_legs_r2.py`，SOP 中的 2026-12-12 r2 milestone。
- Krauser：`Karin_SSF_Replace_Krauser/Scripts/krauser_pelvis_retarget.py`（extract / build / gate）、
  `package_krauser_r12.py`，SOP 中的 r12 一节；短裙修正 `krauser_skirt_fix.py`、`package_krauser_r13.py`，SOP r13 一节。
- Ada：`Karin_PicodraTech_Replace_Ada/Scripts/retarget_binding.py`、`build_skeleton.py`、`motion_rerest.py`、
  `ada_motions.py`（extract / build / gate），SOP 中的 r5 milestone。
