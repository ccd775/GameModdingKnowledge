# 快速开始

从零开始做一个角色替换 Mod 的步骤顺序。每一步的细节在链接的文档里；遇到异常先停下合并和部署，回到对应的闸门
定位。可直接调用的三件套解析、LUT 注入和 UV 复制脚本在 [HD2 便携包](../../portable-kits/helldivers-2/README.md)。

## 项目目录

```text
Project/
  Ref/                 # 用户参考与供体，只读
  SOP.md               # 当前状态、证据、恢复命令
  Work/
    reference_unpacked/
    Reference/
    scripts/
    tools/
    contracts/
    reports/
    audits/
    candidates/
  Output/              # 只放被接受的交付物
```

`Ref/`、用户源 `.blend`、供体成品和已接受的发布包都当不可变输入。所有输入、工具、脚本、候选、报告和发布包都记录
SHA-256。中间产物只写 `Work/`，最终交付只写 `Output/`，公共知识只写本库。`SOP.md` 从
[模板](templates/Project-SOP.template.md) 开始。

## 步骤

1. **建立基线。** 记录源 `.blend`、参考 ZIP、供体三件套的路径、大小和 SHA-256；锁定参考身份；记录 Blender、AQ、
   HD2SDK、FileDiver、texconv 和游戏的版本；只读枚举游戏里相关 archive 的 patch 编号和哈希；确认部署和启动授权，
   默认都没有。见 [端到端流程](01_EndToEnd_Workflow.md) 闸门 0。
2. **解包并审计参考 Mod。** 三件套、manifest 到 FileID / 装备槽的映射、每个 Unit 的 LOD / 骨调色板 / section /
   bind。parser 报错先解决。见闸门 1。
3. **审计源模型**，把保存的非零形态键烘进 Basis。见闸门 1。
4. **先证明供体，再做目标模型。** 制作文件到成品 Unit 的对应、骨调色板、坐标空间、链轴方向。见闸门 1 和
   [资源合同](02_HD2_Resource_Contracts.md) §4–7。
5. **制作候选。** 保留角色比例；`LegacyWeightNames=True`、局部 `0_N`、object transform 为 identity、顶点在供体
   mesh-local；每次只改一个边界。非 IAS 构建的肩部在角色自己的骨架上摆锁骨和上臂，不吸附原生肩关节。见闸门 2、
   [资源合同](02_HD2_Resource_Contracts.md) §6 和 [骨架与权重](03_Rigging_Weights_Deformation.md)（肩部 §5.8）。
6. **姿态与局部闸门。** 标准姿态加上每次改绑的差分姿态；肩、腰髋、手指、头盔接口、腿脚专项；逐接缝报告改权前的
   自然权重误差。见 [验证闸门](06_Validation_And_Evidence.md) §5–6。
7. **编译与序列化回读。** 整 Unit 换入；多个目标用同一外观时每角色编译一次再克隆完整 Unit；隐藏原生装备用微型
   几何。见 [资源合同](02_HD2_Resource_Contracts.md) §4–5、§13 和 [编译与部署](05_Compilation_Merge_Package_Deploy.md) §2。
8. **材质与资源 ID。** sRGB / 线性、`-sepalpha`、总贴图预算、私有命名空间与完整 ID / high32 冲突扫描、Armor LUT
   splat 的三层合同；lilToon 材质要加动态血迹时见 §14。见 [材质与命名空间](04_Materials_Textures_Namespace.md)。
9. **串行合并，确定性打包。** AQ 任务串行；单一三件套、三成员 ZIP、隔离路径重打逐字节一致。见
   [编译与部署](05_Compilation_Merge_Package_Deploy.md) §3–6。IAS / PB 的 Arsenal 包按 §9.1 出三种材质，默认 lilToon；已有手工 PB Mod
   升级三种材质按 §9.2，换到另一套盔甲按 §9.3。
10. **部署与运行时。** 拿到明确授权后，选定新槽或精确旧版替换，部署精确三件套（[编译与部署](05_Compilation_Merge_Package_Deploy.md) §7）；
    运行时矩阵和截图记录见 [验证闸门](06_Validation_And_Evidence.md) §11。出现新问题，先记下截图哈希、版本和姿势，
    再回到最小的责任域修，不要同时重写全身。

出问题按症状查 [排障手册](07_Troubleshooting_Playbook.md)。
