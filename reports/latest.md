# R03-03-LEAN-01 ｜ 有限维正交分解双路线依赖对照与多证明节点统计

2026-12-26 UTC · PASSED / PENDING。仅限隔离研究验证与脱敏归档，提交独立外审。未改变数学权威、main、冻结基线、历史报告、既有独审工具、工程版本或发布状态。无 Actions 运行、Artifact 或过期时间。

## 基线、输入与授权边界

- V3.0.9 冻结参考提交：`6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d`，tree `00b439fad467e087bb1628b5a768415074d4cb3c`，清单 SHA-256 `9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03`，数学权威 SHA-256 `9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936`，核心锁 SHA-256 `40fecff1d90121d93d2413368683ea63f958aa9b8a42cc7dc5b7cd041e242cfd`。
- 报告父提交：`795d7490611c7aae352d2f8f47d11c0264c88735`（`R03-02-LEAN-01`）。按用户通报，`R03-02-LEAN-01` 已在正交投影小样本范围内通过 ChatGPT 独立实跑外审；本轮严格遵守只增不改原则，未修改 `R03-02-LEAN-01` 历史报告及索引中的 `PENDING` 字段。
- 隔离工具链：`Lean (version 4.19.0, x86_64-unknown-linux-gnu, commit 6caaee842e94, Release)`，Mathlib `v4.19.0`（commit `c44e0c8ee63ca166450922a373c7409c5d26b00b`），`lake-manifest.json` SHA-256 `f65577b2257f823cfc381479da107ac6a0392287fbc43c2f091903d699b0f3c0`。官方缓存成功拉取 6,641/6,641 文件（exit 0），未回退源码编译。
- 禁止范围：未修改 `main`、冻结权威、`R03-02` 历史记录或既有独审工具，未触发正式 CI、Release 或 V3.1 建设，未自行开启下一轮。

## 实测：同命题双路线验证与门禁

- 主样本（唯一样本）：无环境完备性假设下的有限维子空间正交分解（`∀ x : E, ∃ p : E, p ∈ K ∧ x - p ∈ Kᗮ`，仅假设 `[FiniteDimensional 𝕜 K]`）。
  - 路线 A（完备性与变分投影）：经 `FiniteDimensional.complete` 取得 `CompleteSpace K`，由 `Submodule.HasOrthogonalProjection.ofCompleteSpace` 与 `Submodule.orthogonalProjection` 完成证明。
  - 路线 B（标准正交基显式求和）：不导入 `Projection.lean`、`PiL2.lean` 或 `FiniteDimension.lean`；以 `Module.finBasis` 取得有限基，经自包含初等代数 Gram-Schmidt 构造标准正交基并显式求和 `p = ∑ i, ⟪e i, x⟫ • e i`，再由内积双线性与 `Submodule.span_induction` 验正交性。
  - Mathlib v4.19.0 实现核查事实：Mathlib 自带的 `stdOrthonormalBasis`（经 `OrthonormalBasis.mkOfOrthogonalEqBot`）与 `gramSchmidt`（经一维 `orthogonalProjection`）内部均调用 `FiniteDimensional.complete` / `orthogonalProjection`。路线 B 因此采用独立初等代数 Gram-Schmidt 实现，以避免库实现暗中合并两条路线。
- 全部门禁与负对照结果（详见 `reports/evidence/R03-03-LEAN-01/checks.json`）：
  - 命题类型一致：结构相等 `true`，定义相等 `true`；
  - 公理检查：双路线均仅用 `propext`、`Classical.choice`、`Quot.sound`，无 `sorryAx`；
  - 环境完备性负对照：尝试合成 `CompleteSpace E` 按预期失败（exit 1，`failed to synthesize CompleteSpace E`）；
  - 路线排除检查：路线 A 在 `direct` 与 `controlled_transitive`（深度 2–3）均 0 命中正交基/Gram-Schmidt/有限和特征符号；路线 B 在 `direct` 与 `controlled_transitive` 均 0 命中 `orthogonalProjection`/`CompleteSpace`/`exists_norm_eq_iInf_of_complete_subspace` 特征符号；
  - 独立提取器合成测试：9/9 断言通过（exit 0），覆盖 `type`/`proof`/`definition` 位置、四类角色、实时 `InfoTree` 显式确认与自动插入确认、无 `InfoTree` 时注册实例不升级为自动插入、及缺失常量归 `unknown`。

## 实测：正交四维依赖对照摘要

独立洁净提取器记录四条正交轴：`location`（`type`/`proof`/`definition`）× `role`（`math_declaration`/`instance`/`aux_constant`/`unknown`）× `origin_evidence`（`explicit_confirmed`/`auto_inserted_confirmed`/`registered_instance`/`unknown`）× `distance`（`direct` 深度 1 / `controlled_transitive` 深度 2–3，核心前缀停扩并标记）。

- 陈述依赖（`direct | type`）：路线 A 40 项、路线 B 40 项，交集 40、对称差 0（`identical = true`）。
- 直接证明依赖（`direct | proof`）：路线 A 93 项 vs 路线 B 189 项（共享 66、A 独有 27、B 独有 123）。
  - `math_declaration`：A 13 vs B 70（共享 9 项为陈述绑定上下文符号；A 独有 4 项完备性/投影核心符号；B 独有 61 项有限基/Gram-Schmidt/有限和/内积线性符号）。
  - `instance`（均经实时 `InfoTree` + `[instImplicit]` 槽位确认为 `auto_inserted_confirmed`）：A 73 vs B 101（共享 50；A 独有 23 项拓扑/一致空间/度量/完备性实例链；B 独有 51 项代数/有限基/`Fin.fintype` 实例链）。
  - `aux_constant`：A 7 vs B 18（共享 7、A 独有 0、B 独有 11）；`origin_evidence = unknown`：A 6 vs B 30（策略/宏生成未归属项，单列保留）。
- 受控传递依赖（`controlled_transitive`，深度 2–3）：A 1,464 唯一常量 vs B 1,581 唯一常量（共享 804、A 独有 660、B 独有 777）。其中 `.olean` 传递层 `auto_inserted_confirmed = 0`，全部 408（A）/ 368（B）个传递实例严格保留为 `registered_instance`，全部 1,056（A）/ 1,213（B）个非实例传递常量严格标记为 `unknown`。
- 与 `R03-02-LEAN-01` 口径接口：已提供显式适配说明与 `comparable_directly = false` 标记，**禁止**将本轮四维统计与 `R03-02` 既有 13 声明统计直接等同比较。

## 补充实测：冻结权威 139 个多证明节点与严格边 `proof_id` 分布

只读分析冻结提交 `6d6ddd7d` 中的 `math_knowledge_graph.json`（未修改权威）：

- 全局 2,584 节点中，含 0/1/2/3 条 `proofs` 的节点数分别为 1,161 / 1,284 / 127 / 12，多证明节点共 **139** 个。
- 全局 3,391 条 `strict_eligible=true` 边中，621 条带 `proof_id`（618 条 `logical_dependency` + 3 条 `definition_dependency`），2,770 条为 `null`；621 条非空 `proof_id` **100% 匹配目标节点某条证明的 `node_id`**，0 条匹配 `route_id`。
- 全局携带 ≥2 个不同 `proof_id` 的目标节点数为 **0**（无论仅统计 `strict_eligible` 边或全部 6,176 条关系）。成因明确：139 个多证明节点中，每个节点拥有的不同 `proof.node_id` 数量分布为 `0 个: 43`、`1 个: 96`、`≥2 个: 0`；而不同 `proof.route_id` 分布为 `1 个: 60`、`2 个: 71`、`3 个: 8`（共 79 节点有 2–3 条 `route_id`，对应后续书面证明批次，但未创建独立 `node_id` 也未绑定到严格边 `proof_id`）。
- 指向 139 个多证明节点的 365 条严格入边中，107 条带单一 `proof_id`，258 条为 `null`（分布模式：全空 60、全标单一 `proof_id` 38、混合 28、无严格入边 13）；另有 2 个节点（`DG-NATURALITY`、`DG-STOKES`）具有 2 条 `proof_of` 入边但严格入边仍至多 1 个 `proof_id`。9 个代表样本（含 `K-652A6FA381` 单证明对照与 8 个多证明节点）及可复核脚本见私有外审包。

## 边界声明、缺失/阻塞与下一步建议

- 认知边界：不将 `registered_instance` 等同于编译器自动插入；不将双路线共享证明依赖等同于全局数学必要条件；结论严格限于 Lean 4.19.0 / Mathlib v4.19.0 下单一有限维正交分解样本；开发端自测不等于独立外审。
- 私有外审包与导出阻塞：完整源码、提取器、多证明统计脚本、全部原始日志及机器证据 JSON（26 文件 + `MANIFEST.json`）已封装为私有 ZIP（294,495 字节，SHA-256 `32079f601dc9b1b26b57e76e9b5b41bc5394a84ba91561d2f9e2c23374f3c173`），仅私有留存，未公开上传原始证据。当前远程环境无直接浏览器下载链接导出本地 ZIP，且未在未获单独授权前向私有云盘执行写入；导出需用户授权目标通道。
- 外审建议与所需授权：提交独立外审复核（独立重跑私有外审包、抽检四维分类、负对照、路线排除及 139 节点脚本）。本轮仅更新 `reports/history/R03-03-LEAN-01.md`、`reports/evidence/R03-03-LEAN-01/checks.json`、`reports/index.json` 与 `reports/latest.md`。任何后续研究扩展、私有包云盘导出或权威结构调整均须另行批准。
