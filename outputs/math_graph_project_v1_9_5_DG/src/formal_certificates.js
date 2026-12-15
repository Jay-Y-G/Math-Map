/* Presentation only. Results are recomputed in Python during the offline build. */
window.MathFormalCertificates = (() => {
  const {certificates} = JSON.parse(document.getElementById('formal-certificates').textContent);
  const byNode = new Map();
  const operators = {and: '∧', or: '∨', imp: '→', eq: '='};
  const ruleNames = {
    premise: '全局前提', assume: '局部假设',
    andI: '∧I', andE: '∧E', orI: '∨I', orE: '∨E', impI: '→I', impE: '→E',
    notI: '¬I', notE: '¬E', botE: '⊥E', eqI: '=I', eqE: '=E',
    forallI: '∀I', forallE: '∀E', existsI: '∃I', existsE: '∃E', RAA: '经典反证',
  };

  function formula([tag, a, b]) {
    if (tag === 'var' || tag === 'const') return a;
    if (tag === 'pred' || tag === 'fun') return b.length ? a + '(' + b.map(formula).join(', ') + ')' : a;
    if (tag === 'bot') return '⊥';
    if (tag === 'not') return '¬' + formula(a);
    if (tag === 'forall' || tag === 'exists') return (tag === 'forall' ? '∀' : '∃') + a + '.(' + formula(b) + ')';
    return '(' + formula(a) + ' ' + operators[tag] + ' ' + formula(b) + ')';
  }

  for (const cert of certificates) {
    if (!byNode.has(cert.source_node_id)) byNode.set(cert.source_node_id, []);
    byNode.get(cert.source_node_id).push(cert);
  }

  function append(parent, tag, text = '') {
    const element = document.createElement(tag);
    element.textContent = text;
    parent.append(element);
    return element;
  }

  function render(box, certs) {
    for (const c of certs) {
      const details = append(box, 'details');
      append(details, 'summary', c.certificate_id + ' · ' + formula(c.target_statement));
      append(details, 'p', c.written_route);
      const gamma = Object.entries(c.assumptions).map(([id, f]) => id + ': ' + formula(f));
      append(details, 'p', '开放前提 Γ  ' + (gamma.join('；') || '∅') + ' ⊢ ' + formula(c.target_statement));
      append(details, 'p', '规则集 ' + c.logic_system + ' · 检查器 ' + c.checker_version +
        ' · 构建时结果 ' + c.checker_result.status);
      append(details, 'p', c.verification_scope);
      append(details, 'p', '证书 SHA-256  ' + c.checker_result.sha256).className = 'tiny raw';

      const list = append(details, 'ol');
      for (const s of c.derivation) {
        const params = s.variable_conditions;
        const item = append(list, 'li', s.step_id + '  ' + formula(s.conclusion) + '  [' +
          ruleNames[s.rule] + (s.premises.length ? ' · 引用 ' + s.premises.join(', ') : '') + ']');
        item.style.marginInlineStart = Math.min(3, s.scope.length) * 0.7 + 'em';
        if (s.scope.length) append(item, 'small', '　局部作用域 ' + s.scope.join(' › '));
        if (s.discharged_assumptions.length) append(item, 'small', '　撤销 ' + s.discharged_assumptions.join(', '));
        if (params.parameter) append(item, 'small', '　特征参数 ' + params.parameter);
        if (params.term) append(item, 'small', '　代入项 ' + formula(params.term));
        if (params.positions) append(item, 'small', '　' + (params.direction === 'reverse' ? '右向左' : '左向右') +
          '替换位置 ' + JSON.stringify(params.positions));
      }
      const source = append(details, 'a', '规则来源（联网访问）');
      source.href = 'https://forallx.openlogicproject.org/bookml/A3.html';
    }
  }

  function attach(node, host) {
    const certs = byNode.get(node);
    if (!certs) return;
    const box = append(host, 'details');
    box.className = 'formal-certificate';
    append(box, 'summary', '形式证明证书 · ' + certs.length + ' 个实例');
    append(box, 'p', '离线页面展示已记录的检查结果。独立检查器可重验；数学节点原审核等级保持不变。');
    box.addEventListener('toggle', () => {
      if (box.open && box.children.length === 2) render(box, certs);
    });
  }

  return {attach};
})();
