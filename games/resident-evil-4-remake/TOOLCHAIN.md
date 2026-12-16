# 工具链与脚本分工

## 工具

Ashley、Luis、Merchant 几个案例项目（Steam build `22377325`）收敛到下面这套本地快照。它说明这些版本对锁定的 build
和资源可用，不是长期推荐。每个新项目都要固定版本、记录插件哈希，并做一次导入 / 导出 / 再导入的一致性测试；
Blender、游戏或 schema 更新之后尤其要做（技术合同 §9）。

| 工具 | 版本 | 用途 | 注意 |
| --- | --- | --- | --- |
| Blender | `4.5.12 LTS`，经项目固定的后台包装脚本调用 | 源清理、形态键烘焙、重定向、材质 / UV 制作、预览 | 每个项目固定版本；Blender 场景正确不证明 RE 运行时行为 |
| RE Mesh Editor | `0.66` | Mesh / FBXSKEL 导入导出、Mesh 合同检查 | 生成的 Mesh 要重新导入，比较序列化字段 |
| RE Chain Editor | `14.0` | Chain 拓扑、末端、rest 坐标系、碰撞体制作 | Chain 参数随 build 和分支变化 |
| RE Asset Library | `0.25`（按需） | 当前 build 的资源检查 | 偏移和 schema 从当前原生文件推导 |
| REasy schema 工具 | 项目锁定的 schema | PFB / RSZ 字段检查和补丁 | 同上 |
| DirectXTex（texconv） | 固定选项的 CPU BC7 | 确定性的 BC 贴图编解码、alpha 检查 | GPU 编码结果可能变；解码后的像素仍要做材质和实机检查；会改内容的参数（`-sepalpha`、`-srgb`）见技术合同 §4.6 |
| PowerShell / Python | — | 清点、报告、组包、哈希和确定性比较 | 所有路径和输出显式写出，不用通配的「最新」输入 |

PAK 的路径哈希、目录列表和 payload 提取用便携脚本 `re4_pak_analyze.py`（KPKA v4），命令见
[便携工具说明](../../portable-kits/resident-evil-4-remake/README.md)。

## 项目脚本的分工

各项目里有很多按职责划分的脚本。下面的名字是稳定的对照，新项目按它去找，或在当前项目里照着职责重写：

| 职责 | 代表脚本 | 产出 |
| --- | --- | --- |
| 项目 / 输入清点 | `New-ProjectInventory.ps1`、`inventory-native-consumers.py`、`extract-native-consumers.ps1` | 输入锁定和读取组件对照表 |
| 源审计 | `inspect_source_mesh.py`、`audit_*_source_semantics.py`、`audit_vrm_physics.py` | 网格 / 骨架 / UV / 材质 / 形态键报告 |
| 目标与参考审计 | `extract_current_merchant.py`、`extract_current_leon.py`、`Extract-SourceDonors.ps1` | 当前 build 的目标合同和参考合同 |
| 重定向 / 构建 | `build_*_meshes.py`、`enemy_bridge_retarget_overrides.py`、`build_retargeted_models.py` | 派生的 Blend / Mesh 和来源链报告 |
| 材质 / 贴图 | `build_*_materials.py`、`audit_*_texture_channels.py`、`build_texture_budget.py` | MDF / TEX、贴图预算和通道证据 |
| Chain / 物理 | `build_*_chains.py`、`audit_*_chain_semantics.py`、`audit_*_chain_frames.py`、`audit_vrm_physics.py` | 拓扑 / rest / 末端 / 碰撞体报告 |
| PFB / RSZ / 控制 | `audit_*_pfb_determinism.py`、`audit_*_control_hashes.py`、`Build-GpuClothDisablePatches.py` | 语义字段差分和确定性补丁 |
| 编译产物 / 运行时审计 | `audit_*_mesh_reimport.py`、`verify_mesh_roundtrip_semantics.py`、`verify_*_package.py` | 序列化闭包、包和运行时候选报告 |

## 推荐调用顺序

```text
New-ProjectInventory.ps1
  -> inventory-native-consumers.py
  -> inspect_source_mesh.py / audit_vrm_physics.py
  -> 建立显式的读取方映射和骨映射
  -> 构建 Mesh、材质、FBXSKEL 和 Chain 候选
  -> 审计 Mesh / 权重 / UV / 材质 / Chain 合同
  -> 重新导入生成的二进制，比较语义字段
  -> 需要时构建单变量的 PFB / RSZ / JCNS / 控制候选
  -> 校验确定性的包和确切的输出清单
  -> 获得授权后才部署，并跑绑定到候选的实机矩阵
```

代表脚本里的骨名、路线 ID、偏移、哈希和阈值不要抄进新项目，这些值属于脚本读取的当前 build 报告。
