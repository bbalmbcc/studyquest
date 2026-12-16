/**
 * Reference Module - 公式・解法・暗記まとめタブ
 * 数学・英語・現代文/古典・化学の要点整理と関連問題の直接出題を担う
 */
window.Reference = (function () {
  let refData = { categories: [], items: [] };
  let getQuestionsFn = null;
  let activeCategory = 'all';
  let searchQuery = '';
  let selectedItemId = '';
  let mobileDetailOpen = false;
  let searchBound = false;

  const DEFAULT_CATEGORIES = [
    { id: 'math', label: '数学', icon: '∑', color: 'var(--math)' },
    { id: 'english', label: '英語', icon: 'A', color: 'var(--eigo)' },
    { id: 'japanese', label: '現代文・古典', icon: '文', color: 'var(--kokugo)' },
    { id: 'chemistry', label: '化学', icon: '化', color: 'var(--rika)' }
  ];

  function refIconSvg(name, extraClass) {
    if (typeof window !== 'undefined' && window.Icons && typeof window.Icons.svg === 'function') {
      return window.Icons.svg(name, extraClass);
    }
    return '';
  }

  function refIconText(name, text, extraClass) {
    if (typeof window !== 'undefined' && window.Icons && typeof window.Icons.iconText === 'function') {
      return window.Icons.iconText(name, text, extraClass);
    }
    return escapeHtml(text);
  }

  function escapeHtml(str) {
    if (typeof window !== 'undefined' && window.UI && typeof window.UI.escapeHtml === 'function') {
      return window.UI.escapeHtml(str);
    }
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function escapeAttr(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function formatDisplayText(raw) {
    let text = String(raw == null ? '' : raw);
    if (typeof window !== 'undefined' && window.Symbols && typeof window.Symbols.formatMathChem === 'function') {
      try {
        text = window.Symbols.formatMathChem(text);
      } catch (e) {}
    }
    return text;
  }

  const VEC_TOKEN_RE = /\[\[vec:([A-Za-z0-9_′'+-]+)\]\]/g;

  function renderText(raw) {
    const escaped = escapeHtml(formatDisplayText(raw));
    return escaped.replace(VEC_TOKEN_RE, function (_, name) {
      return (
        '<span class="math-vec" aria-label="ベクトル' + name + '">' +
          '<span class="math-vec-arrow" aria-hidden="true">→</span>' +
          '<span class="math-vec-body">' + name + '</span>' +
        '</span>'
      );
    });
  }

  // 検索用にベクトル記法・上付き・下付き・全角記号をASCII相当へ緩やかに正規化する
  function normalizeForSearch(raw) {
    const subSupMap = {
      '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4',
      '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9',
      '⁺': '+', '⁻': '-',
      '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4',
      '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9',
      'ₙ': 'n', 'ᵣ': 'r', 'ₖ': 'k', 'ₓ': 'x', 'ᵧ': 'y',
      '＋': '+', '−': '-', '×': '*', '÷': '/', '≦': '<=', '≧': '>=',
      '　': ' '
    };
    return String(raw == null ? '' : raw)
      .replace(/\[\[vec:(.*?)\]\]/g, '$1')
      .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₀₁₂₃₄₅₆₇₈₉ₙᵣₖₓᵧ＋−×÷≦≧　]/g, ch => subSupMap[ch] || ch)
      .replace(/\^/g, '')
      .toLowerCase()
      .replace(/\s+/g, ' ')
      .trim();
  }

  function getCategories() {
    return Array.isArray(refData.categories) && refData.categories.length > 0
      ? refData.categories
      : DEFAULT_CATEGORIES;
  }

  function getCategoryMeta(catId) {
    return getCategories().find(c => c.id === catId) || { id: catId, label: catId, icon: '総', color: 'var(--accent)' };
  }

  function getAllItems() {
    return Array.isArray(refData.items) ? refData.items : [];
  }

  function getLoadedQuestionIdSet() {
    if (typeof getQuestionsFn !== 'function') return null;
    const qs = getQuestionsFn();
    if (!Array.isArray(qs) || qs.length === 0) return null;
    const set = new Set();
    for (const q of qs) {
      if (q && q.id) set.add(q.id);
    }
    return set;
  }

  function isExcludedId(qid) {
    return Boolean(
      qid &&
      typeof window !== 'undefined' &&
      window.Storage &&
      typeof window.Storage.isExcluded === 'function' &&
      window.Storage.isExcluded(qid)
    );
  }

  function getActiveQuestionCount(item) {
    if (!item || !Array.isArray(item.questionIds)) return 0;
    const validSet = getLoadedQuestionIdSet();
    const seen = new Set();
    let count = 0;
    for (const qid of item.questionIds) {
      if (!qid || seen.has(qid)) continue;
      seen.add(qid);
      if (validSet && !validSet.has(qid)) continue;
      if (isExcludedId(qid)) continue;
      count++;
    }
    return count;
  }

  function itemMatchesQuery(item, normQuery) {
    if (!normQuery) return true;
    const parts = [
      item.title,
      item.subtitle,
      item.subjectName,
      item.unitName,
      item.summary,
      item.tips,
      ...(Array.isArray(item.keywords) ? item.keywords : []),
      ...(Array.isArray(item.steps) ? item.steps : []),
      ...(Array.isArray(item.formulas) ? item.formulas.flatMap(f => [f.label, f.expr]) : []),
      ...(Array.isArray(item.proofs) ? item.proofs.flatMap(p => [p && p.title, p && p.body]) : []),
      item.example ? item.example.problem : '',
      item.example ? item.example.solution : ''
    ];
    const haystack = normalizeForSearch(parts.filter(Boolean).join(' '));
    const tokens = normQuery.split(' ').filter(Boolean);
    return tokens.every(tok => haystack.includes(tok));
  }

  function getFilteredItems() {
    const items = getAllItems();
    const normQuery = normalizeForSearch(searchQuery);
    return items.filter(item => {
      if (activeCategory !== 'all' && item.category !== activeCategory) return false;
      return itemMatchesQuery(item, normQuery);
    });
  }

  function getSelectedItem() {
    const filtered = getFilteredItems();
    if (filtered.length === 0) return null;
    const found = filtered.find(it => it.id === selectedItemId);
    return found || filtered[0];
  }

  function bindSearchEvents() {
    if (searchBound || typeof document === 'undefined') return;
    const input = document.getElementById('ref-search-input');
    const clearBtn = document.getElementById('ref-search-clear');
    if (input) {
      input.addEventListener('input', (e) => {
        setSearchQuery(e && e.target ? e.target.value : '');
      });
      searchBound = true;
    }
    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        if (input) input.value = '';
        setSearchQuery('');
        if (input && typeof input.focus === 'function') input.focus();
      });
    }
  }

  function renderCategoryTabs() {
    const container = typeof document !== 'undefined' ? document.getElementById('ref-category-tabs') : null;
    if (!container) return;

    const allItems = getAllItems();
    const normQuery = normalizeForSearch(searchQuery);
    const matchesSearch = allItems.filter(it => itemMatchesQuery(it, normQuery));
    const tabs = [
      { id: 'all', label: 'すべて', icon: 'all', count: matchesSearch.length },
      ...getCategories().map(cat => ({
        id: cat.id,
        label: cat.label,
        icon: cat.icon,
        count: matchesSearch.filter(it => it.category === cat.id).length
      }))
    ];

    container.innerHTML = tabs.map(tab => {
      const isActive = activeCategory === tab.id;
      let tabIconHtml = '';
      if (tab.id === 'all') {
        tabIconHtml = refIconSvg('book') || '全';
      } else if (tab.id === 'chemistry' || tab.icon === String.fromCodePoint(0x1F9EA)) {
        tabIconHtml = refIconSvg('flask') || '化';
      } else {
        tabIconHtml = escapeHtml(tab.icon);
      }
      return '<button type="button" class="ref-cat-tab' + (isActive ? ' active' : '') + '" role="tab"' +
        ' data-ref-cat="' + escapeAttr(tab.id) + '"' +
        ' aria-selected="' + (isActive ? 'true' : 'false') + '"' +
        ' onclick="Reference.selectCategory(\'' + escapeAttr(tab.id) + '\')">' +
        '<span class="ref-cat-icon" aria-hidden="true">' + tabIconHtml + '</span>' +
        '<span class="ref-cat-label">' + escapeHtml(tab.label) + '</span>' +
        '<span class="ref-cat-count">' + tab.count + '</span>' +
        '</button>';
    }).join('');
  }

  function renderCardList(filtered, activeItem) {
    const listEl = typeof document !== 'undefined' ? document.getElementById('ref-card-list') : null;
    if (!listEl) return;

    if (filtered.length === 0) {
      listEl.innerHTML =
        '<div class="card ref-empty-state">' +
          '<div class="ref-empty-icon" aria-hidden="true">' + refIconSvg('search') + '</div>' +
          '<div class="ref-empty-title">該当するまとめが見つかりません</div>' +
          '<p class="ref-empty-desc">検索キーワードを変えるか、カテゴリを「すべて」に戻してください。</p>' +
          '<button type="button" class="btn btn-sm btn-secondary" onclick="Reference.resetFilters()">条件をリセット</button>' +
        '</div>';
      return;
    }

    listEl.innerHTML = filtered.map(item => {
      const meta = getCategoryMeta(item.category);
      const isSelected = Boolean(activeItem && activeItem.id === item.id);
      const activeCount = getActiveQuestionCount(item);
      const isEnglish = item.category === 'english';
      const hasEnglishUI = isEnglish && typeof window !== 'undefined' && window.RefEnglishUI && typeof window.RefEnglishUI.renderPreview === 'function';
      const previewFormula = Array.isArray(item.formulas) && item.formulas[0] ? item.formulas[0].expr : '';
      const previewHtml = hasEnglishUI
        ? window.RefEnglishUI.renderPreview(item, renderText)
        : (previewFormula ? '<div class="ref-item-formula-preview">' + renderText(previewFormula) + '</div>' : '');

      return '<article class="card ref-item-card' + (isSelected ? ' is-selected' : '') + '" data-ref-id="' + escapeAttr(item.id) + '">' +
        '<button type="button" class="ref-item-select-btn" aria-pressed="' + (isSelected ? 'true' : 'false') + '" onclick="Reference.selectItem(\'' + escapeAttr(item.id) + '\', { openDetail: true })">' +
          '<div class="ref-item-top">' +
            '<span class="ref-badge-cat" style="--ref-cat-color:' + escapeAttr(meta.color) + '">' + escapeHtml(meta.label) + '</span>' +
            '<span class="ref-badge-unit">' + renderText(item.subjectName) + ' / ' + renderText(item.unitName) + '</span>' +
          '</div>' +
          '<h3 class="ref-item-title">' + renderText(item.title) + '</h3>' +
          (item.subtitle ? '<p class="ref-item-subtitle">' + renderText(item.subtitle) + '</p>' : '') +
          previewHtml +
        '</button>' +
        '<div class="ref-item-footer">' +
          '<span class="ref-item-qcount' + (activeCount === 0 ? ' is-zero' : '') + '">演習可能 ' + activeCount + '問</span>' +
          '<div class="ref-item-actions">' +
            '<button type="button" class="btn btn-sm btn-secondary ref-btn-detail" onclick="Reference.selectItem(\'' + escapeAttr(item.id) + '\', { openDetail: true })">解説を見る</button>' +
            '<button type="button" class="btn btn-sm btn-primary ref-btn-quick-quiz" onclick="Reference.launchQuiz(\'' + escapeAttr(item.id) + '\')">' + refIconText('target', '解く') + '</button>' +
          '</div>' +
        '</div>' +
      '</article>';
    }).join('');
  }

  function renderDiagramHtml(item) {
    if (!item || !item.diagramId) return '';
    if (typeof window === 'undefined' || !window.RefDiagrams || typeof window.RefDiagrams.getDiagramSvg !== 'function') {
      return '';
    }
    const svg = window.RefDiagrams.getDiagramSvg(item.diagramId);
    if (!svg) return '';
    const meta = typeof window.RefDiagrams.getDiagramMeta === 'function'
      ? window.RefDiagrams.getDiagramMeta(item.diagramId)
      : null;
    const title = meta && meta.title ? meta.title : 'ビジュアル図解';
    const caption = meta && meta.caption ? meta.caption : '';
    return (
      '<div class="ref-detail-section ref-diagram-card" data-diagram-id="' + escapeAttr(item.diagramId) + '">' +
        '<div class="ref-diagram-header">' +
          '<span class="ref-diagram-badge">図解</span>' +
          '<span class="ref-diagram-title">' + escapeHtml(title) + '</span>' +
        '</div>' +
        '<div class="ref-diagram-frame">' + svg + '</div>' +
        (caption ? '<p class="ref-diagram-caption">' + escapeHtml(caption) + '</p>' : '') +
      '</div>'
    );
  }

  function renderDetailPanel(item) {
    const detailEl = typeof document !== 'undefined' ? document.getElementById('ref-detail-pane') : null;
    if (!detailEl) return;

    if (!item) {
      detailEl.innerHTML =
        '<div class="card ref-detail-empty">' +
          '<p class="text-muted">左の一覧（または上のカード）から単元を選択すると、公式・解法手順・例題が表示されます。</p>' +
        '</div>';
      return;
    }

    const meta = getCategoryMeta(item.category);
    const activeCount = getActiveQuestionCount(item);
    const totalLinked = Array.isArray(item.questionIds) ? item.questionIds.length : 0;

    const isEnglishDetail = item.category === 'english';
    const hasEnglishFormulasUI = isEnglishDetail && typeof window !== 'undefined' && window.RefEnglishUI && typeof window.RefEnglishUI.renderFormulas === 'function';
    const formulasHtml = hasEnglishFormulasUI
      ? window.RefEnglishUI.renderFormulas(item, renderText)
      : (Array.isArray(item.formulas) ? item.formulas : []).map(f =>
          '<li class="ref-formula-row">' +
            '<div class="ref-formula-label">' + renderText(f.label) + '</div>' +
            '<div class="ref-formula-expr">' + renderText(f.expr) + '</div>' +
          '</li>'
        ).join('');
    const proofsHtml = (typeof window !== 'undefined' && window.RefMathProofs && typeof window.RefMathProofs.renderProofs === 'function')
      ? window.RefMathProofs.renderProofs(item, renderText)
      : '';

    const stepsHtml = (Array.isArray(item.steps) ? item.steps : []).map((st, idx) =>
      '<li class="ref-step-row">' +
        '<span class="ref-step-num" aria-hidden="true">' + (idx + 1) + '</span>' +
        '<span class="ref-step-text">' + renderText(st) + '</span>' +
      '</li>'
    ).join('');

    const ex = item.example || {};
    const countLabel = activeCount === totalLinked
      ? '対応問題 ' + activeCount + '問'
      : '出題可能 ' + activeCount + ' / ' + totalLinked + '問';

    detailEl.innerHTML =
      '<div class="card ref-detail-card">' +
        '<div class="ref-detail-mobile-bar">' +
          '<button type="button" class="btn btn-sm btn-secondary" id="btn-ref-back-list" onclick="Reference.closeDetail()">← 一覧に戻る</button>' +
        '</div>' +
        '<div class="ref-detail-header">' +
          '<div class="ref-item-top">' +
            '<span class="ref-badge-cat" style="--ref-cat-color:' + escapeAttr(meta.color) + '">' + escapeHtml(meta.label) + '</span>' +
            '<span class="ref-badge-unit">' + renderText(item.subjectName) + ' / ' + renderText(item.unitName) + '</span>' +
          '</div>' +
          '<h3 class="ref-detail-title">' + renderText(item.title) + '</h3>' +
          (item.subtitle ? '<p class="ref-detail-subtitle">' + renderText(item.subtitle) + '</p>' : '') +
        '</div>' +
        '<div class="ref-detail-cta-bar">' +
          '<span class="ref-detail-qcount' + (activeCount === 0 ? ' is-zero' : '') + '">' + escapeHtml(countLabel) + '</span>' +
          '<button type="button" class="btn btn-primary ref-launch-btn" id="btn-ref-start-quiz" onclick="Reference.launchQuiz(\'' + escapeAttr(item.id) + '\')">' + refIconText('target', 'この内容の問題を解く') + '</button>' +
        '</div>' +
        '<div class="ref-detail-section">' +
          '<h4 class="ref-section-heading">' + refIconText('pin', '要点・考え方') + '</h4>' +
          '<p class="ref-summary-text">' + renderText(item.summary) + '</p>' +
        '</div>' +
        renderDiagramHtml(item) +
        (formulasHtml ? '<div class="ref-detail-section"><h4 class="ref-section-heading">' + refIconText('ruler', '重要公式・ルール') + '</h4><ul class="ref-formula-list">' + formulasHtml + '</ul></div>' : '') +
        proofsHtml +
        (stepsHtml ? '<div class="ref-detail-section"><h4 class="ref-section-heading">' + refIconText('compass', '解法・読解手順') + '</h4><ol class="ref-step-list">' + stepsHtml + '</ol></div>' : '') +
        (ex.problem ? '<div class="ref-detail-section ref-example-box"><h4 class="ref-section-heading">' + refIconText('edit', '例題と解法') + '</h4><div class="ref-example-problem"><strong>【例題】</strong>' + renderText(ex.problem) + '</div><div class="ref-example-solution"><strong>【解答】</strong>' + renderText(ex.solution || '') + '</div></div>' : '') +
        (item.tips ? '<div class="ref-tips-box"><strong>' + refIconText('bulb', '減点防止・ひっかけ注意:') + '</strong> ' + renderText(item.tips) + '</div>' : '') +
      '</div>';
  }

  function render() {
    if (typeof document === 'undefined') return;
    bindSearchEvents();

    const input = document.getElementById('ref-search-input');
    if (input && input.value !== searchQuery) {
      input.value = searchQuery;
    }
    const clearBtn = document.getElementById('ref-search-clear');
    if (clearBtn) {
      clearBtn.hidden = !searchQuery;
    }

    renderCategoryTabs();

    const filtered = getFilteredItems();
    const activeItem = getSelectedItem();
    if (activeItem) {
      selectedItemId = activeItem.id;
    }

    const countEl = document.getElementById('ref-result-count');
    if (countEl) {
      countEl.textContent = filtered.length + '件のまとめを表示中';
    }

    const workspace = document.getElementById('ref-workspace');
    if (workspace && workspace.classList) {
      workspace.classList.toggle('has-mobile-detail', Boolean(mobileDetailOpen && activeItem));
    }

    renderCardList(filtered, activeItem);
    renderDetailPanel(activeItem);
  }

  function setData(data, questionsGetter) {
    if (data && typeof data === 'object') {
      refData = {
        categories: Array.isArray(data.categories) ? data.categories : DEFAULT_CATEGORIES,
        items: Array.isArray(data.items) ? data.items : []
      };
    }
    if (typeof questionsGetter === 'function') {
      getQuestionsFn = questionsGetter;
    }
    if (refData.items.length > 0 && !refData.items.some(it => it.id === selectedItemId)) {
      selectedItemId = refData.items[0].id;
    }
    render();
  }

  function init(options) {
    if (options && typeof options === 'object') {
      if (options.data) setData(options.data, options.getQuestions);
      else if (typeof options.getQuestions === 'function') getQuestionsFn = options.getQuestions;
    }
    bindSearchEvents();
    render();
  }

  function selectCategory(categoryId) {
    activeCategory = categoryId || 'all';
    mobileDetailOpen = false;
    render();
  }

  function setSearchQuery(query) {
    searchQuery = String(query == null ? '' : query);
    mobileDetailOpen = false;
    render();
  }

  function resetFilters() {
    activeCategory = 'all';
    searchQuery = '';
    mobileDetailOpen = false;
    const input = typeof document !== 'undefined' ? document.getElementById('ref-search-input') : null;
    if (input) input.value = '';
    render();
  }

  function selectItem(itemId, opts) {
    selectedItemId = itemId;
    if (opts && opts.openDetail) {
      mobileDetailOpen = true;
    }
    render();
    if (opts && opts.openDetail && typeof document !== 'undefined') {
      const detailEl = document.getElementById('ref-detail-pane');
      if (detailEl && typeof detailEl.scrollIntoView === 'function') {
        detailEl.scrollIntoView({ behavior: 'auto', block: 'nearest' });
      }
    }
  }

  function closeDetail() {
    mobileDetailOpen = false;
    render();
  }

  function launchQuiz(itemId) {
    const item = getAllItems().find(it => it.id === itemId) || getSelectedItem();
    if (!item) {
      if (typeof window !== 'undefined' && window.UI && typeof window.UI.showToast === 'function') {
        window.UI.showToast('関連するまとめ項目が見つかりません', 'warning');
      }
      return false;
    }
    if (typeof window !== 'undefined' && window.App && typeof window.App.startReferenceQuiz === 'function') {
      return window.App.startReferenceQuiz(item);
    }
    return false;
  }

  return {
    init,
    setData,
    render,
    selectCategory,
    setSearchQuery,
    resetFilters,
    selectItem,
    closeDetail,
    launchQuiz,
    getFilteredItems,
    getSelectedItem,
    getAllItems,
    getActiveQuestionCount,
    formatDisplayText,
    renderText,
    normalizeForSearch
  };
})();
