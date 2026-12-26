# R03-03-LEAN-01-FIX1 ｜ 逐位置来源判定修正与扩展闭包口径界定

2026-12-26 UTC · PASSED / PENDING。更正并补充 `R03-03-LEAN-01` 的依赖来源确认机制与受控深度适用边界，提交独立外审。未修改 `main`、冻结基线、数学权威、`R03-03-LEAN-01` 历史报告及既有独审工具；无 Actions 运行、Artifact 或过期时间；未发布，未启动下一阶段。

## 基线、输入与被更正记录

- 被更正任务 ID：`R03-03-LEAN-01`（报告父提交 `b840dc43524b56e77741d015a787da02dfafbb17`）。保留原历史报告及原私有外审包（SHA-256 `32079f601dc9b1b26b57e76e9b5b41bc5394a84ba91561d2f9e2c23374f3c173`）不变，严格按只增不改追加本记录。
- V3.0.9 冻结参考提交：`6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d`，tree `00b439fad467e087bb1628b5a768415074d4cb3c`，清单 SHA-256 `9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03`，数学权威 SHA-256 `9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936`，核心锁 SHA-256 `40fecff1d90121d93d2413368683ea63f958aa9b8a42cc7dc5b7cd041e242cfd`。
- 隔离工具链与依赖锁：`Lean (version 4.19.0, x86_64-unknown-linux-gnu, commit 6caaee842e94, Release)`，Mathlib `v4.19.0`（commit `c44e0c8ee63ca166450922a373c7409c5d26b00b`），`lake-manifest.json` SHA-256 `f65577b2257f823cfc381479da107ac6a0392287fbc43c2f091903d699b0f3c0`。`RouteA.lean`、`RouteB.lean`、`NegativeControl.lean` 与 `R03-03-LEAN-01` 逐字节一致。

## 修正内容：逐位置来源判定与降级机制

针对独立外审在 `R03-03-LEAN-01` 中发现的两个可复现反例，重构 `R0303Lean/Extractor.lean`：

1. **按语法跨度拆分 `type` 与 `proof`/`definition` 来源（修复反例 2）**：`r0303_track` 从声明语法树分别提取签名跨度（`declSig`/`optDeclSig`）与体部跨度（`declVal*`），`InfoTree` 中 `.original` 显式常量与 `Meta.synthInstance` 合成结果均按位置字节偏移分别记入 `type` 集合或 `body` 集合，不再声明级合并；跨度缺失或落于两区之外的项不强行确认。
2. **以 `Meta.synthInstance` 结果事件作为自动插入必要证据，缺失则降级（修复反例 1）**：`origin_evidence` 扩展为五档正交取值：`explicit_confirmed`、`auto_inserted_confirmed`、`instance_slot_observed`、`registered_instance`、`unknown`。仅当实例位于 `[instImplicit]` 槽位且同位置跨度内观测到真实的 `trace.Meta.synthInstance` `result` 事件（经 `FormatWithInfos` 提取精确内核常量名，非字符串解析）时，才记为 `auto_inserted_confirmed`；若自定义 elaborator 直接构造实例项而未触发类型类搜索，则降级为 `instance_slot_observed`（实例槽位观察）。`.olean` 传递层不提升为 `auto_inserted_confirmed` 或 `instance_slot_observed`。

## 实测：双反例负对照、正常对照与原主样本回归

- **合成单测与反例验证（`SyntheticTest.lean`，15/15 PASS，exit 0）**：
  - 正常自动插入对照（`ctrl_normal_auto`）：`myInst` 在 `type` 与 `proof` 均判为 `auto_inserted_confirmed`；
  - 正常显式对照（`ctrl_normal_explicit`）：`myInst` 在 `type` 与 `proof` 均判为 `explicit_confirmed`；
  - 独审反例 1 负对照（`neg_ce1_custom_elab_no_synth`，自定义 elaborator 直接构造 `@prf Nat myInst 0` 无类型类搜索）：`proof` 侧 `myInst` 降级为 `instance_slot_observed`，非 `auto_inserted_confirmed` 亦非 `explicit_confirmed`；`type` 侧显式写出仍为 `explicit_confirmed`；
  - 独审反例 2 负对照（`neg_ce2_type_explicit_proof_auto`，陈述显式写 `myInst`、证明省略并自动合成）：`type` 侧判为 `explicit_confirmed`，`proof` 侧判为 `auto_inserted_confirmed`，互不污染；
  - 未追踪声明、`.olean` 传递层注册实例、辅助常量及缺失常量测试全部通过。
- **主样本与依赖集合回归（`RunAudit.lean` exit 0，`NegativeControl.lean` exit 1）**：
  - 命题结构相等 `true`、定义相等 `true`；双路线公理仍仅含 `propext`、`Classical.choice`、`Quot.sound`（无 `sorryAx`）；环境完备性负对照按预期失败（exit 1）。
  - 依赖常量集合相对 `R03-03-LEAN-01` **100% 保持一致**（路线 A：`direct|type` 40、`direct|proof` 93、`controlled_transitive` 1,464、总计 1,472；路线 B：`direct|type` 40、`direct|proof` 189、`controlled_transitive` 1,581、总计 1,608）。
  - 严格化后直接证明层（`direct|proof`）实例来源分布变化：路线 A 73 个实例拆分为 66 `auto_inserted_confirmed` + 7 `instance_slot_observed`；路线 B 101 个实例拆分为 75 `auto_inserted_confirmed` + 26 `instance_slot_observed`；原先合并自陈述跨度的 5 个 `math_declaration`（A：8→3，B：46→41）与未确认自动插入项如实退回 `unknown`。详见 `reports/evidence/R03-03-LEAN-01-FIX1/checks.json`。

## 受控深度与扩展声明闭包适用边界

- **受控深度（depth 1–3，核心前缀停扩）**：路线 A 排除 `elemGS`/`Module.finBasis`/`stdOrthonormalBasis`/`gramSchmidt`/`Finset.sum` 均 0 命中；路线 B 排除 `orthogonalProjection`/`FiniteDimensional.complete`/`exists_norm_eq_iInf_of_complete_subspace`/`CompleteSpace` 均 0 命中。该结论**仅适用于 depth 1–3 受控截断口径**。
- **无界扩展声明闭包（含 `.inductInfo.ctors`，无深度上限）**：路线 A 20,033 唯一常量，路线 B 15,278 唯一常量（共享 15,222、A 独有 4,811、B 独有 56）。复现并确认独审发现：**路线 B 的扩展声明闭包包含 `CompleteSpace` 与 `CompleteSpace.mk`**（共 2 项含 `CompleteSpace` 子串，经基础标量域 `RCLike` 构造子引入），但仍 **0 命中** `Submodule.orthogonalProjection`、`FiniteDimensional.complete`、`Submodule.exists_norm_eq_iInf_of_complete_subspace` 及 `Submodule.HasOrthogonalProjection.ofCompleteSpace`。
- **认知边界**：本轮仅界定实测闭包范围，不作全局数学必要性判断；开发端自测不等于独立外审。

## 交付与下一步

- 仅在 `engineering-reports` 新增 `reports/history/R03-03-LEAN-01-FIX1.md` 与 `reports/evidence/R03-03-LEAN-01-FIX1/checks.json`，更新 `reports/index.json` 与 `reports/latest.md`。
- 完整 FIX1 源码、双反例单测、原始日志及机器证据 JSON（21 文件 + `MANIFEST.json`）已独立封装为私有外审包（505,089 字节，SHA-256 `bd8e3eb9306a3358304bbbc7245a2c114e76dadba082f588812b4a75e7a8b1c6`），存放于已授权私有交审目录并完成下载回读核验，未公开原始证据。
- 已停止写入，等待独立外审复核与用户后续授权。
