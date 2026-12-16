# 验证与发布

## 1. 加载路线：散装文件是本 build 唯一可用的方式

正式版 build `24769601` 上的实测结论（`runtime-confirmed`）：

- **Mod PAK 不可用。** 游戏拒绝未加密的 Mod PAK，装上会得到 `file looks corrupted`
  启动中止。REFramework 官方 nightly 的 PAK 完整性绕过在本 build 失效，日志里能直接
  看到分诊线索：

  ```text
  Found pak_load_fn @ ..., using it as reference to find sha3_code_start!
  Found vmovups sequence of length 5 at ..., likely sha3_code_start!
  Found sha3_code_start @ ... using vmovups sequence!
  Could not find sha3_rsa_code_end, cannot restore unencrypted paks!
  ```

- **散装文件可用，且默认开启。** 同一份日志里 `LooseFileLoader_Enabled=true` /
  `LooseTextureLoader_Enabled=true`。散装文件不是 PAK，不经过签名校验，**绕开整个
  闸门**。

> **收窄（2026-12-12，Ramune 案例）**：上面的「默认开启」是 REFramework nightly `01414`
> （2026-09-04）那份日志里的值。nightly `01470` 新装到没有任何 Mod 的游戏里时，
> `re2_fw_config.txt` 还不存在，散装加载**默认关闭**，`natives/` 下一个文件都不会被读
> （agent 本机实机，build `24769601`）。
>
> - 测试部署器在用自带的 REFramework 时写一份最小配置：`LooseFileLoader_Enabled=true`，
>   需要清单时再加 `LooseFileLoader_LogLooseFiles=true`。
> - 随包 README 写明打开方法：游戏内按 Insert 打开 REFramework 菜单 → LooseFileLoader →
>   Enabled，或在 exe 旁的 `re2_fw_config.txt` 写 `LooseFileLoader_Enabled=true`，然后重启游戏。
> - 换 nightly 后重查默认值。最小检查：看配置文件里的这一行，再看已加载散装文件清单是否为空。
>
> 另一个有用的日志：REFramework 的**已访问文件日志**列出游戏实际请求的资源路径与后缀。
> Ramune 案例用它找到要屏蔽的原生部件，并确定母材质的真实后缀（[技术合同 §9](TECHNICAL_CONTRACTS.md)）。

因此现行安装方式是把 payload 直接铺到游戏根目录下的 `natives/STM/...`。卸载 = 删除
该 `natives` 目录，不覆盖任何官方文件。

验证散装文件是否**真的被采用**：REFramework 会写出一份已加载散装文件清单，逐条核对。
本项目据此确认除过场专用的一个 MDF 外全部生效。

`invariant`：PAK 与 ZIP 照旧构建并保留（供绕过修复后或分发使用），但 README 必须写明
「不要在本 build 上装 PAK」，且**主交付物是散装 ZIP**。

### 若要走 PAK 路线（备用，未关闭）

本项目推导过本 build 的补丁常量（EXE SHA-256、`IMAGE_SIZE`、PAK loader 函数区间、
`sha3_code_start`、SHA3 tail RVA 与 delta）。两个可复用的点：

- 上游的三个 tail 签名在本 EXE 上 **0 命中**，只有本地此前 build 推出的 RAX 形态签名
  命中 —— 签名要按 build 重推，不要指望上游。
- `SHA3_TAIL_DELTA` 必须**运行时实证**：静态读第一条 `vmovups` 会得到偏小的值
  （本例 `0x151` vs 真值 `0x159`），因为真正的起点是**基本块起点**。

补丁必须 build-scoped 且 fail-closed；游戏更新即失效。

## 2. 打包器血统规则

> 每个发行版有**自己的**打包器；所有此前的打包器保持**字节冻结**，使旧版本永远可
> 复现。

本项目已有五个打包器（Demo PAK 版 / 正式版迁移 / 物理版 / 几何修复版 / 阻尼版），彼此
派生但互不覆盖。派生时最容易漏的是**硬编码的自检守卫**（例如
`if STAGE_ROOT.name != "stage_physics": 拒绝清理`）—— 派生后第一次跑就会以
`FAIL: refusing to clean unexpected stage` 暴露，属于设计正确的失败。

## 3. 发布闸门

按依赖顺序，每一道都拦过真实错误：

1. **输入锁**：源模型、donor、原生提取件全部按 SHA-256 锁定。
2. **结构闸门**：对**自己追加生成**的二进制（本项目是 chain2）回读并断言
   `group / setting / node / 字节数` 四元组与数组边界。纯哈希锁挡不住「写了一半但
   哈希被一起更新」。
3. **部署一致性闸门（parity）**：逐文件比对 stage 与游戏 `natives/` 下的散装部署，
   **路径集合双向相等**（多一个文件也算失败）+ 每个文件 SHA-256 相同。
   理由：一个版本能被「冻结」的唯一依据是用户实机跑过；如果发行包和他跑的不是同一堆
   字节，这个冻结就没有意义。
   **这道闸门真的救过一次**：第二套服装的 Mesh 没有跟着更新，只有 `ch001_00` 的三个
   槽更新了 —— 而实机渲染的恰恰是第二套服装。没有它就会发出一个「修了但没生效」的包。
4. **PAK 反解**：只依赖内嵌 manifest 列包/解包，逐 payload 比 SHA-256。
5. **确定性双跑**：完整构建两次，PAK / PAK ZIP / 散装 ZIP 全部逐字节相同。
6. **终端用户校验**：把交付 ZIP 解到干净目录，核对条目数、根目录只有
   `natives/` 与 `README.txt`、无外层包装目录、每个 payload 与部署逐字节相同。

ZIP 要可复现：固定 `date_time`、条目排序、无外层包装目录。

第 6 道的「根目录只有 `natives/` 与 `README.txt`」适用于手工解压安装；给 Fluffy 装的
ZIP 根目录**只能有** `natives/`，见 §8。

## 4. 运行时状态必须分层写

本项目在这一条上被自己的继承代码咬过：派生的打包器原样打印了
`parity : ... byte-identical to the play-tested deployment` 和
`runtime status : PASS`，而当时那一版**根本没跑过游戏**。

规则：

- 打包器打印的文案、release report 的 `runtime_status`、以及**随包发出的 README**
  三处都要改，漏一处就会向用户撒谎。
- 同一个包里不同改动的验收级别不同时，**逐项分层写**。例如：
  某项「实机确认于某日」；某项「离线已验证，并在同一份部署里运行至今无缺陷报告，
  **但未被单独签收**」；某项「继承自更早版本的实机确认」。
- 「parity 通过」证明的是**部署一致**，不是**玩过**。这两句话不能互相替代。

## 5. 一个不容易发现的验证脚本陷阱

一次性写的校验脚本容易把**版本号写死**。本项目的 ZIP 校验脚本留着上一版的路径，于是
拿旧 ZIP 去比新部署，报了一个假的 `CONTENT MISMATCH`。把版本参数化之后才 PASS。

推论：**校验脚本失败时，先怀疑校验脚本自己指错了对象**，再怀疑产物。

## 6. Blender 无头构建的退出码不可信

`blender --background --python foo.py` 在脚本抛出未捕获异常时**仍然返回 exit 0**，
并照常打印 `Blender quit`。

判定标准要用产物和日志：grep `Traceback`；检查输出目录里的 `BUILD_INCOMPLETE` 标记
是否还在（成功时构建器会删掉它）；或核对 stdout 末尾的 `outputs` JSON 是否给出了全部
槽位的 SHA-256。另外 Blender 的 stdout 有缓冲，中途 `tail` 日志看不到进展**不代表
卡死**。

## 7. 在用户自己也玩的机器上实机自测（2026-12-12 起，Ramune / 女漂泊者）

用户允许 agent 在本机做简单的实机测试，而这台机器也是用户玩这个游戏的机器。规则
（`invariant`，本项目付过学费）：

- **任何启动游戏或发送按键的步骤之前，先单独检查游戏进程；在跑就停**，不启动、不发键、
  不部署。启动脚本遇到已在运行的游戏要返回非零退出码。
- **带闸门的步骤不要用管道串联。** 事故：一条 `部署 | tail && 启动 && 进存档按键` 的命令里，
  部署因为游戏在运行而拒绝，但退出码被管道换成了 `tail` 的 0；启动脚本当时不检查已有进程；
  进存档的按键序列（Insert、Esc、F×3、S）送进了用户正在打的战斗。拆成独立步骤，逐步检查退出码，或在
  shell 里打开 `pipefail`。
- **部署是事务**：部署前备份存档并记下哈希；测试中不在游戏里存档；撤部署时只删自己写的文件（逐个
  核对哈希），拒绝覆盖任何不是自己创建的文件；撤完再核对存档哈希（本项目每次都未变）。
- **用户自己装了 REFramework / Fluffy 之后**：只加 `natives/` 文件，不动用户的 `dinput8.dll` 和配置。
  用户配置里散装加载是关的，就拒绝部署，而不是替用户改；确实需要临时改，事先备份，结束时**逐字节
  还原**。测试部署不要和 Fluffy 的安装记录分叉（同 MHWs 的规矩）。
- 用户正在游戏里时撤不掉的测试部署，记下来，等游戏关闭后再撤（Ramune VRM v0.1.2 那次第二天才撤）。
- 用户叫停 agent 的测试、自己去看时，结论按用户看到的写；agent 没看到的项不写成实机。
- 覆盖面限制：鬼形态要满觉醒槽，本机测试存档的槽是空的，所以女漂泊者和 Ramune 的鬼形态都没在游戏里
  看过。要测鬼形态，先准备一个满槽的存档。
- 经 Steam 首次启动时会弹一次 UAC（游戏目录里的安装提示程序），agent 不能代答，需要用户处理。

## 8. 给 Fluffy 安装的散装 ZIP：只放 `natives/`（2026-12-12/13）

- 现象：Fluffy Mod Manager 把 ZIP 里的**每个条目**都拷进游戏目录；它的日志显示 `manifest.sha256`
  被装到了游戏 exe 旁边。用户随后把我们的包重新打成只有 `natives/` 的 ZIP，名字里去掉 build id；
  里面的文件与我们的逐字节相同（例：Ramune VRM v0.1.2 的 47 个文件）。SilkKitsune 与女漂泊者的包
  也被这样处理过。
- 做法：给 Fluffy 的 ZIP 只放 `natives/`，名为 `<名字>_v<版本>_loosefiles.zip`；README、manifest、
  release report 放在 ZIP **旁边**，用同一前缀。build id 写在 README 和 report 里。
- 闸门不变：ZIP 条目集合 == stage 的 `natives/` 路径集合，逐条 SHA-256 与 stage 相同；写到云同步目录
  之后再核一次哈希。
- 证据：用户的重打包副本与 Fluffy 日志（`case-derived`）。其它用 Fluffy 的游戏大概率相同，先看目标
  Output 目录里有没有用户改过名的副本。
