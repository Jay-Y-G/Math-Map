# 权威数据模式与稳定身份

唯一当前写入权威是 data/math_knowledge_graph.json。data/base_v1_2_1.json、audit_v*/baseline、旧批次与旧HTML是历史快照；graph_data_payload.txt和HTML是派生品。V1.7.1保持dataset_version=1.7.0-GT，显示版本单独为1.7.1。

| 类别 | 核心字段与引用 |
|---|---|
| 节点 | id、display_id、name、aliases、kinds、domains、catalog_memberships、statement、hypotheses、scope、proofs、source_records、references、审核与备注 |
| 关系 | id、source、target、type、conditions、reason、verification_status、strict_eligible、proof_id、references/source_record |
| 证明 | proofs[].node_id指独立证明纲要，证明节点proof_for指命题；proof_id指所选路线的纲要；可有未闭合外部前提 |
| 来源 | source_records.source_id→sources；references[]→references；aliases保留原编号和来源；原文payload不被显示参数改写 |
| 审查 | audit_*中的entity_ids→节点或关系；每条记录带理由/条件/定位等，不与普通来源支持混作机器认证 |
| 目录 | modules.parent_domain→domains；membership_overlays作同ID附加入口；显示组由原始topic/proof记录派生 |
| 邻接 | relations为事实边；relation_index为全量同步索引；旧节点prerequisites/downstream是保留的历史快照，不作唯一当前查询索引 |

schemas/knowledge.schema.json是向后兼容的JSON Schema剖面；tools/knowledge_api.py执行唯一性、端点/来源/证明/审查/别名引用、全量邻接一致性和严格DAG检查。它不是数学证明器，也没有声称实现所有JSON Schema关键字。

ID规则：现有mg:UUID永不因改名/排序/归属或坐标变化重新计算。display_id和原编号是检索别名，不能代替规范ID。新身份需明确独立数学对象/版本，先语义排重，再分配一次ID并登记来源；禁止仅按同名自动合并。合并需显式别名/重定向迁移与证据，不静默删除被引用ID；本轮没有执行合并。
严格边沿前提→使用者方向；只有strict_eligible=true且类型为logical_dependency或definition_dependency进入严格闭包。equivalence在对称导航可双向发现，但不自动转换为证明使用。条件、路线与审核状态必须伴随迁移。

兼容性发现：6个旧证明纲要缺review_status，验证器给legacy_missing_review_status警告，含义未知，绝不默认为已审核。这与另外6个歧义标题不是同一组。历史4条未解原文引用也没有被伪造为已解决。

任意新前端必须保留未识别扩展字段；不能只导出画出来的节点或预算内的边。数学JSON完整对象可导出；发布文件保持原字节SHA，浏览器导出以解析值完整一致验收，换行/缩进不保证原字节形式。