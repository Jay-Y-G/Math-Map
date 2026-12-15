/* View-only links to existing graph nodes. No facts or edges are generated here. */
window.ATXNavigation = (() => {
  const bundle = JSON.parse(document.getElementById('atx-space-index').textContent);
  const fields = [
    ['construction','构造'], ['hypotheses','条件'], ['pi1','基本群'],
    ['abelianization','阿贝尔化'], ['homology','整数奇异同调（从 H₀ 起）'],
    ['cellular','胞腔边界'], ['smith','Smith 形'], ['euler','Euler 特征数'],
    ['proof_comparison','证明路线与缺口'],
  ];

  function element(tag, parent, value) {
    const result = document.createElement(tag);
    result.textContent = value;
    parent.append(result);
    return result;
  }

  function attach(host, focus, currentId) {
    const visible = currentId
      ? bundle.spaces.filter(s => s.links.some(link => link.id === currentId))
      : bundle.spaces;
    if (!visible.length) return;
    const section = element('details', host, '');
    section.className = 'atx-space-index';
    element('summary', section, '代数拓扑 · 跨领域空间对照');
    element('p', section, '显示索引。链接指向已有稳定 ID，计算和证明各自保留。');
    section.addEventListener('toggle', () => {
      if (!section.open || section.querySelector('.atx-space')) return;
      for (const space of visible) {
        const entry = element('details', section, '');
        entry.className = 'atx-space';
        entry.dataset.space = space.id;
        element('summary', entry, space.title);
        for (const [key, label] of fields) element('p', entry, label + ' · ' + space[key]);
        for (const link of space.links) {
          const button = element('button', entry, link.role + ' · ' + link.alias);
          button.type = 'button';
          button.className = 'link';
          button.dataset.nodeId = link.id;
          button.onclick = () => focus(link.id);
        }
      }
    });
  }
  return {attach};
})();
