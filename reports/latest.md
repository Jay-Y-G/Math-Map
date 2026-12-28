# R03-05-FIX1 ｜ 联合作用机制与自然区域因果验证

2026-12-28 UTC · PASSED / PENDING。承接 `R03-05` 独立实物外审（输入、复现与局部结构限定通过，作用条件接入、ATMS 资源安全与评价独立性 `PARTIAL`），在隔离环境中针对全部五项独审发现实施根因修正与实证验证：实现 100% 数据驱动的 ATMS 作用条件编译与 8 类认知状态接入、完成 13 项真实数学因果干预与三类架构（`Arch S` / `Arch E` / `Arch H`）对照、建立声明级输出专属隔离与防重复计权、修复 ATMS Phase 2 内循环与 Shadow 循环收敛检测漏洞，并升级竞争模型评测至五类归因拆解、18 项预冻结独立泛化、去边界池化双口径配对分层删边、强跨区新增与多顺序/反向增长测试。未修改数学权威、`main`、冻结基线、原 `R03-05` 交付、历史报告及既有独审工具；未批准最终空间模型，未启动 V3.1；无 Actions 运行、Artifact 或过期时间。开发自测不替代独立外审。

## 基线与输入透明度

- V3.0.9 冻结参考提交：`6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d`，tree `00b439fad467e087bb1628b5a768415074d4cb3c`，清单 SHA-256 `9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03`，数学权威 SHA-256 `9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936`，核心锁 SHA-256 `40fecff1d90121d93d2413368683ea63f958aa9b8a42cc7dc5b7cd041e242cfd`。
- 报告父提交：`89fdb0903428ced26cef6f8d3d3c973b9ff1809e`（`R03-05`），全部历史报告与 `PENDING` 字段未改；原 `R03-05` 基线结果完整保留于私有外审包 `data/r03_05_pre_fix1_baseline.json`。
- 当前隔离环境未接入 Notion 工具，且私有同步目录无 `R03-05_joint_review_20261228.txt` 之后的新增记录；按授权直接依据指令中全部独审发现并在原 `R03-05` 代码上逐一复现后完成修正。

## 一、ATMS 资源边界与循环收敛修正

- 在原 `R03-05` 引擎上精确复现两个独审反例：5 步链 `max_phase2_iterations=2` 静默返回 `NO_ROUTE_FOUND (cap_hit=False)`；66 步链 + 冲突原子 $x$ 快捷边在默认 64 轮下因 Phase 1 Gauss–Seidel 仅 3 轮收敛而 Phase 2 同步内循环缺少收敛检测截断于第 64 跳，随后被 Shadow Quarantine 1 跳污染而静默误判 `INSUFFICIENT_CONDITIONS (cap_hit=False)`。
- 在 `atms_bounded_engine_fix1.py` 对 Phase 1、Phase 2 外/内循环与 Shadow 循环全部补齐显式收敛检测，任意推导循环耗尽即置位 `cap_hit=True` 并强制返回 `RESOURCE_BOUNDED`。
- **8/8 边界测试全部通过**：5 步链 `cap=2→RESOURCE_BOUNDED (True)`、`cap=10→KNOWN_TRUE (False)`；66 步链 + 冲突快捷边 `cap=64→RESOURCE_BOUNDED (True)`、`cap=75→KNOWN_TRUE (False)`（$x\to$ `CONFLICT`）；Shadow 耗尽测试、10 步链容量扫描（`2/5/9→RESOURCE_BOUNDED`，`10/12/20→KNOWN_TRUE`）、3 项防静默截断、`CS04` 回归及 $k=6..14$ 菱形压力（16,384 理论环境 499 ms 有界）均通过。

## 二、作用条件真实接入、声明级专属隔离与 13 项因果干预

- 从冻结 V3.0.9 新增 6 个真实强跨区桥实体（`K-842B137E20`、`FA-RIESZ`、`PDE-RELLICH`、`K-4AAE22F72C`、`NI-RELATIVE-MINPOLY`、`K-BD1BBAC5DE`，Wave 1c），语料共 **181 真实实体**（359 原生关系含 192 严格边）、**44 条形式化超作用**、**100 条路线-声明映射（92 条唯一声明输出）**与 **5 组形式化条件等价簇**。
- **消除全部四项脱钩缺陷 (`AUDIT-S1`–`AUDIT-S4`)**：`evaluate_world_atms({})` 返回 **0 规则 / 0 作用 / 0 声明 / 0 簇**；全部条件与等价背景置 `"FALSE"` 后 `Arch S` 不变（ARI `1.000`），而 `Arch H (M4)` 与 `Arch E` 活跃作用 `36→0`、活跃簇 `4→0`，内区 ARI 分别降至 `0.584` / `0.573`；外部 `verdict_overrides` 真实传导至分区变动；删除单一前提 `K-F02BC8223C` 后 `ACT_A03` 严格零部分触发。
- **五组双路线声明级专属隔离**：按 `1 / k_active(claim)` 独立计权防重复计权。在 `INT-04`（$X \in L^1 \setminus L^2$）中 `ACT_D03` 判为 `REFUTED_COUNTEREXAMPLE`、`ACT_D04` 保持 `ACTIVE_EXECUTABLE`，共享声明 `PR-CEEXISTS#ce_exists_as_unique` 权重由 `0.5→1.0`，而 5 条 $L^2$ 专属声明全部失活、零泄漏至 `D04`；`INT-06`（`coord_formula`）与 `INT-06B`（`injective_trivial_kernel`）同等隔离。
- **13 项因果干预与三类架构对比**（8/8 认知状态实证覆齐：`STATIC_RELATION` / `POTENTIAL_CONDITIONAL` / `ACTIVE_EXECUTABLE` / `INSUFFICIENT_CONDITIONS` / `REFUTED_COUNTEREXAMPLE` / `CONFLICT` / `RESOURCE_BOUNDED` / `UNMODELED`）：
  - `INT-02` 删除非必要辅助提示：判决与三架构分区均零变动（ARI `1.000`）。
  - `INT-01/03/04/05/09/10`（删必要前提、非 $\sigma$-代数参数替换、$L^1\setminus L^2$ 范围切换、非阿基米德反例、正反冲突、`UNMODELED` 条件）：`Arch S` 完全盲视（ARI `1.000`）；`Arch H` 在保留全部静态基底关联的同时，全局从零重聚因模块度总权 $2m$ 归一化呈现远处漂移（`dist ARI = 0.676–0.914`），而**局部锚定更新在全部 10 项局部干预下实现远处未触及区 ARI = `1.000`** 且受触及邻域发生真实局部调整（`1–11` 节点变动）；单路线关闭 `INT-06/06B` 保持宏观地理稳定并精确更新局部声明可用性。
  - `INT-08` 恢复原条件：从零重算三架构逐字节可逆（ARI `1.000`），而状态锚定回退诚实测出滞后（`Arch H=0.725` / `Arch E=0.831`）。
  - `INT-11` 探索者掌握度分离（0% / 50% / 100%）：客观世界与分区逐比特不变（ARI `1.000`），探索者视图可用作用独立变化（`0→5→36`）。
  - `INT-12` 紧 ATMS 上限：全量非静默转为 `RESOURCE_BOUNDED`（`cap_hit=True`）。

## 三、竞争模型独立评测、去边界池化删边与多顺序/反向增长

详见 `reports/evidence/R03-05-FIX1/checks.json`。静态扫描确认零学科标签泄漏；编码前加密冻结 18 项泛化探针（`unseen_probes_r03_05_fix1.py`，SHA-256 `7f95d707efc6047cc11048c47d0d0d524e335e690e0c7d545f37146f56ab0a58`，运行时核验 `EXACT_MATCH_PRE_FROZEN`）：

- **五类归因拆解**：原 16 项防误聚合中，`M4` 诚实归因于“主动 `0` / 预置约束 `15` / 弃权 `1` / 错 `0`”（原 14 项防误分离 `M4` 为硬同区 `11` / 软覆盖 `3` / 错 `0`；`Arch E` 为硬 `13` / 软 `1`）。
- **18 项预冻结独立泛化**：`M0` `9/18`、`M1` `13/18`、`M2` `15/18`、`M3` `15/18`、`Arch S` `15/18`（缺动态声明隔离）、**`M4 (Arch H)` 与 `Arch E` 均 `18/18`**（其中 `U1_01/02` 透明标注为 ATMS 守卫辅助区分，其余 13 项结构探针与 3 项声明专属探针无预置壳约束；第三方真正盲测仍待外审端执行）。
- **配对种子（21..30）分层删 10% 边（去边界池化双口径：共同内部 / 全实体唯一单点 ARI）**：
  - 彻底取消 16 个 `BOUNDARY_MEMBRANE` 统一池化后，`M4 (Arch H)` 10 种子稳定度为 `0.790 / 0.796`，仅删严格边 `0.780 / 0.784`、端口 `0.938 / 0.939`、超作用 `0.836 / 0.829`、继承等价桥 `0.922 / 0.924`，**联合删 10% 边为 `0.728 / 0.721`**（诚实低于 `M1` `0.807 / 0.796`、`M3` `0.783 / 0.771` 与 `Arch E` `0.821 / 0.812`）。
- **强跨区 Wave 1c、三顺序与反向增长**：
  - Wave 1c（+6 强跨区桥）基区稳态 **`M4 (Arch H)` 最高（`0.954`）**，优于 `Arch E`（`0.876`）、`M3`（`0.883`）与 `M2`（`0.659`），且 `M4` 在 W1a/W1b 保持 `1.000` 与 `R18 14/14` 涌现。
  - 无状态模型 `M0`–`M3` 满足路径无关（三顺序与反向回退 ARI 均 `1.000`）；锚定增量模型 `M4 (Arch H)` 诚实呈现可量化顺序差（`A vs B = 0.964`、`A vs C = 0.961`、`A vs 批处理 = 0.746`）与三波反向回退滞后（`revW0 = 0.897`），且全量 ATMS 闭包耗时 `206.6 ms`（较 `M3` `19.0 ms` 约 10.9×）。

## 交付与边界

- 仅更新 `reports/history/R03-05-FIX1.md`、`reports/evidence/R03-05-FIX1/checks.json`、`reports/index.json` 与 `reports/latest.md`。
- 完整修正报告（33,494 字节）、181 实体形式化数据集、原 `R03-05` 保留基线、ATMS 边界验证、13 项因果干预数据、竞争模型基准与运行时画像、可主动切换数学条件的零外链离线交互原型 HTML（`R03-05-FIX1_causal_explorer.html`，1,021,487 字节，通过 `node --check` 语法检查）及全部可复现源码（共 20 文件 + `MANIFEST.json`，在干净临时解压目录验证全部 5 份确定性输出逐字节复现）已封装为私有外审包（374,827 字节，SHA-256 `279cb822e5eb320c2ffad49f6ae24c74b27809983848af57423cb581001a80c3`），连同完整报告与离线交互 HTML 存入既定私有交审子目录（保留原 `R03-05` 交付未动）并完成权限与回读校验，未公开原始证据。
- 暂不批准最终空间模型、不启动正式 V3.1；已停止写入，等待独立外审。
