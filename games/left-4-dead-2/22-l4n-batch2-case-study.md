# 案例：L4N 第二批，12 个 NekoToon 替换（2026-12-19 → 12-28）

8 个幸存者加 5 个特感（WatchCat → Zoey 是第一批，本批沿用其流程），全部是 L4N NekoToon 材质，源模型来自优化器 atlas 版。
方法见 [L4N NekoToon](21-l4n-nekotoon-liltoon.md)，实机流程见 [测试机实机测试](23-remote-runtime-testing.md)。

| 槽位 | 模型 | 槽位 | 模型 |
| --- | --- | --- | --- |
| Bill | Chrome | Rochelle | PicodraTech |
| Louis | Riptide | Coach | wasakura |
| Francis | Umbrella | Ellis | Cloth04 |
| Zoey | WatchCat（第一批） | Nick | Y |
| Tank（hulk 全部变体） | 樱花之舞 | Witch（witch + witch_bride） | 鹤羽 |
| Jockey | Hikarun | Spitter | Cage |
| Smoker（smoker + smoker_l4d1） | ExoFrame | | |

证据：v0.1 由 agent 在测试机实机过了一遍（2026-12-21，`runtime-load-pass`）；用户之后指出 Riptide / ExoFrame 半透明错误、胆汁不均和暗处发黑，
这几项 `runtime-rejected`，v0.2 修正后 agent 实机 A/B 过（2026-12-28），用户验收待定。下面的离线数值都是 `case-derived`。

## 1. 组织方式

- 一条车道一个模型，主控统一维护共享材质工具，车道要改就复制到自己的 `tools_nt/` 里改并交 diff。车道不连测试机，实机由主控集中测。
- 共用规则（摘要）：每模型 ≤ 128 骨、LOD0 ≤ 约 60,000 顶点、每顶点 ≤ 3 个影响；Blender → Source 只允许一次刚体变换 + 统一缩放；
  幸存者用 Zoey/TeenAngst 动画基准（[槽位与动画基准](15-animation-basis-slot-and-zoey.md)），特感用自己槽位的动画族；
  幸存者默认加胆汁层；原版 VMT 里有、NekoToon 能复现的代理（燃烧等）照做；第一人称手臂视野优先。
- 交付目录只放 `PROJECT_STATE.md`、锁文件、SOP、脚本、报告和发布包；中间产物放同步盘外的工作根，发布后删除。

## 2. 各槽位的发现

- **第一人称手臂视野优先。** WatchCat 手臂的整体 1.148 放大让手臂粗了 15%，被评为臃肿；本批不再整体加粗。Coach v0.1 的袖口是一个约三倍腕径的环，
  在实机的马格南、步枪视角里挡住下方约四分之一屏幕；v0.1.1 让袖子止于手腕（上前臂 ≤ 2.0 su，手腕约 1.3 su），只改手臂文件，实机复测只剩细细一圈。
  Tank 的手臂只留前臂、手和手指为主的三角形，和服袖口裁到前臂轴 2.6 su，太刀、灯笼、垂袖、飘带全去掉。
- **L4D1 幸存者的 light 模型。** 2.2.3.0 原版只有 `survivor_biker_light` 和 `survivor_teenangst_light`，Bill、Louis 做 `_light` 永远不会被加载；Francis 做了。
  L4D1 幸存者的手臂要在 L4D1 地图上用 `sb_takecontrol` 看（L4D2 地图上接管不了）。
- **Tank：** 太刀刚性绑左手链，悬浮鬼面刚性绑头部载体并保留偏移，离线在待机、跑、近战、投掷帧上漂移为 0，实机投掷动作跟随正常、能燃烧。
  Tank 骨架的 Neck/Head 是挂在 Spine3 下的静态载体，所以头和胸是刚性的。StudioMDL 一个模型最多 32 个材质：48 个 Blender 材质折成 31 个 token
  （小部件挪到同族底图页，四张拼接页 = [底 | 部件]，u' = u/2 + slot/2）。
- **Witch：** 见 [L4N NekoToon](21-l4n-nekotoon-liltoon.md) §5 的 `$allowdiffusemodulation`。v0.1.1 只改 20 个 VMT，实机确认。
- **Jockey：** 原版 Jockey 所有待机前倾约 75°，骑乘时长脊柱越过幸存者头顶；Hikarun 的躯干短 2.4 倍，直接映射时头埋进被骑者的头里。
  绑定里给 spine_0..4 和 neck 加一个后仰 55° 的旋转，骨盆、腿、手臂方向和头的朝向保持原版：站立 / 蹲待机前倾约 19–22°，骑乘时直立坐在肩上（实机不穿模）。
  **StudioMDL 单个 SMD 的三角形不能超过 65,536：** 76,232 个三角形的 SMD 编出来 VVD 里有 2,672 个 NaN 位置，67,000 个的子集直接崩溃，
  所有 < 65,536 的子集都干净。按源物体拆成三个 `$body`（身体 24,167 / 头发 21,445 / 衣服 30,620）后 NaN 为 0。
- **Spitter：** 373 根源骨减到 121 根（54 核心 + 67 jiggle）；核心旋转用原版，保留 Spitter 的姿态。实机待机、跑、吐酸近景没有绑定撕裂，能燃烧。
- **Smoker：** 两个世界变体共用一份网格，bodygroup 合同保留；舌头 attachment `smoker_mouth` 放在 Head1 的唇前 0.25 su（嘴的位置取 VRC 口型 aa 的区域）。
  她的腿约是动画腿长的 0.63，一个常量骨盆偏移让主要动作的脚底误差最小：站立浮起约 3.4 su，蹲和拖拽时下沉 2.9–3.9 su（离线 FK；原版的 ikrule 实机是否修正未确认）。
  实机舌头拉拽正常、能燃烧。
- **幸存者：** 世界模型 106–127 骨（70 根 Valve 前缀 + 服装 jiggle），LOD0 52k–59k 顶点；接口（attachment、hitbox、PHY、HUD）取输出槽位原版，
  手臂用槽位原版的 viewmodel ABI。实机 8 个世界模型和胆汁层都正常显示。

## 3. v0.2 修正（2026-12-28）

用户在 v0.1 上看到：Riptide 和 ExoFrame 本该半透明的地方是浅灰褐色不透明；胆汁覆盖不均（头发、尾巴大块，身体正常，部分头发没有）；暗处胆汁区接近纯黑。
四个根因和修法（细节见 [L4N NekoToon](21-l4n-nekotoon-liltoon.md) §4、§5）：

1. 描边外壳不看 alpha → Riptide 雨衣去掉描边。
2. 优化器 atlas 忽略 `_AlphaMaskValue/Scale` → 用 Unity 渲染原 prefab 做参照，按 lilToon 公式重烘 Riptide 和 ExoFrame 的受影响页。
   ExoFrame 护目镜的 alpha 和颜色从 Unity 逐纹素转移；车道减面前的 alpha 剔除删掉了镜框和 Head Gear 2，从 Blender 网格补回 2,401 个三角形
   （刚性绑 Head1，法线中位 cos 0.993），胸前薄膜改成半透明，腹部玻璃的 538 个三角形拆到一个新的半透明 token，其余护甲保持不透明带描边。
   重编译 0 警告，MDL 头只有校验和和多出的一个材质不同。
3. 胆汁按 atlas 纹素密度走 → 胆汁 v2（每页三平面烘焙，24 su，最近像素填背景）。
4. `$basetexture2lighting 1` 在暗处把胆汁层照黑 → 0（实机 A/B 定）。

实机（c8m1 + TUMTaRA）：Riptide 雨衣是白色半透明；ExoFrame 胸膜、腹部玻璃正常，透过镜片能看到眼睛。最近像素填充版胆汁只做了离线 mip 检查，没有再进游戏。

另出了 8 个幸存者的无胆汁变体（同槽位，只能启用一个），只做了静态检查。

## 4. 没解决的

- Cage 的 `CP_Shoulders`（lilToon mask + 0.494，Unity 里半透明）和樱花之舞的 `UV10_*`（cutout，mask + 0.3）与 Unity 有小差异，未改。
- ExoFrame 的爪子仍用带描边的 alphatest 护甲材质。
- 用户对 Jockey 前倾、Tank 头部刚性、Smoker 浮起、Spitter 弯腰时的外套还没有表态。
- 各车道对共享材质工具的补丁还没合并回去。
