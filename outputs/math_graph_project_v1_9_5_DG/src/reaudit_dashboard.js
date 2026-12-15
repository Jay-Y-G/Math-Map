(() => {
  const input = document.getElementById('reaudit-data');
  if (!input) return;
  const data = JSON.parse(input.textContent);
  const auditButton = document.getElementById('audit');
  const button = document.createElement('button');
  button.id = 'reaudit-dashboard';
  const view = JSON.parse(document.getElementById('view-config').textContent);
  const historical = view.knowledge_sha256 !== data.authority_sha256;
  button.textContent = historical ? 'V2.0 全图复审（历史）' : 'V2.0 全图复审';
  auditButton.after(button);
  const labels = {
    reviewed_written: '已审核书面证明', reviewed_written_with_cited_premise: '书面证明含外部前提',
    outline: '证明纲要', proof_not_supplied: '未定位材料', external_reference: '外部定理',
    material_unclassified: '材料未归类', source_support_without_proof: '来源支持',
    verified_step_binding: '具体步骤', legacy_linked_proof_object: '旧证明对象',
    target_route_without_edge_step: '仅目标路线', edge_rationale_only: '仅文字理由',
    l1_l2_to_l3: 'L1/L2 → L3', l3_to_l4: 'L3 → L4',
    same_grade_improved_proof: '等级相同、补齐证明', same_grade_expanded: '等级相同、范围扩展',
  };
  function put(parent, tag, text) {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    parent.append(element);
    return element;
  }
  function table(parent, title, headings, rows) {
    const block = put(parent, 'details');
    put(block, 'summary', title);
    const element = put(block, 'table');
    const head = put(put(element, 'thead'), 'tr');
    for (const title of headings) put(head, 'th', title).scope = 'col';
    const body = put(element, 'tbody');
    for (const row of rows) {
      const line = put(body, 'tr');
      for (const item of row) put(line, 'td', item);
    }
    return block;
  }
  function compare(parent, title, before, after) {
    const keys = [...new Set([...Object.keys(before), ...Object.keys(after)])];
    return table(parent, title, ['指标', 'V1.9.12', 'V2.0.10'],
      keys.map(key => [labels[key] || key, before[key] || 0, after[key] || 0]));
  }
  button.addEventListener('click', () => {
    const panel = document.getElementById('info');
    panel.replaceChildren();
    const root = put(panel, 'section');
    root.id = 'reaudit-panel';
    put(root, 'h2', 'V2.0 全图复审');
    put(root, 'p', '审计版 ' + data.version + ' · 审计所用数学数据为 V2.0.9');
    if (historical) put(root, 'p', '这是历史审计快照。当前地图版本为 ' + view.data_version + '。');
    const c = data.counts;
    put(root, 'p', c.nodes + ' 个实体 · ' + c.relations + ' 条关系 · ' + c.modules + ' 个模块 · ' + c.domains + ' 个领域');
    compare(root, '固定 211 个模块', data.fixed_before, data.fixed_after).open = true;
    table(root, '固定模块迁移', ['类型', '模块数'],
      Object.entries(data.migrations).map(([key, value]) => [labels[key], value]));
    table(root, '新增 69 模块与全量 280 模块', ['等级', '新增', '全量'],
      ['L0','L1','L2','L3','L4'].map(key => [key, data.added[key] || 0, data.all_modules[key] || 0]));
    table(root, '新增模块明细', ['模块', '领域', '等级', '范围'],
      data.added_modules.map(m => [m.id + ' ' + m.name, data.domain_names[m.domain], m.coverage_level, m.core_gap]));
    compare(root, '定理类证明状态', data.proof_before, data.proof_current);
    compare(root, '严格依赖定位', data.strict_before, data.strict_current);
    put(root, 'p', '跨领域严格关系 ' + data.cross_before + ' → ' + data.cross_current + ' 条。');
    put(root, 'p', '活跃待办 ' + data.active + ' 项。待办包含历史待核和技术任务。');
    table(root, '待办优先级', ['优先级', '记录数'], Object.entries(data.active_by_priority));
    const external = put(root, 'details');
    put(external, 'summary', '外部定理入口 · ' + data.external.length);
    const list = put(external, 'ul');
    for (const item of data.external) {
      const link = put(put(list, 'li'), 'button', item.alias + ' · ' + item.strict_downstream + ' 个严格下游');
      link.addEventListener('click', () => mathExplorer.focus(item.id));
    }
    table(root, 'V2.0 十轮建设', ['检查点', '主线', '新增实体', '新增严格边'],
      data.checkpoints.map(x => [x.version, x.scope, x.counts.added_nodes, x.counts.new_strict]));
    const next = put(root, 'details');
    put(next, 'summary', 'V2.1 候选顺序');
    const nextList = put(next, 'ol');
    for (const title of data.next) put(nextList, 'li', title);
  });
})();

