/**
 * Reference Module - 公式・解法・暗記まとめタブ
 * 数学・英語・現代文/古典・化学の要点整理と関連問題の直接出題を担う
 */
window.Reference = (function () {
  let refData = { categories: [], items: [] };
  let itemsById = new Map();
  let getQuestionsFn = null;
  let isValidQuestionIdFn = null;
  let activeCategory = 'all';
  let searchQuery = '';
  let selectedItemId = '';
  let mobileDetailOpen = false;
  let searchBound = false;

  // 遅延読み込み・キャッシュ状態
  let lazyConfig = null;
  let indexLoaded = false;
  let indexLoadingError = '';
  let inFlightIndexLoad = null;
  const loadedCategories = new Set();
  const inFlightCategoryLoads = new Map();
  const searchIndexCache = new Map();
  let loadedIdSetCache = { ref: null, len: -1, first: null, last: null, set: null };

  const DEFAULT_CATEGORIES = [
    { id: 'math', label: '数学', icon: '∑', color: 'var(--math)' },
    { id: 'english', label: '英語', icon: 'A', color: 'var(--eigo)' },
    { id: 'japanese', label: '現代文・古典', icon: '文', color: 'var(--kokugo)' },
    { id: 'chemistry', label: '化学', icon: '化', color: 'var(--rika)' },
    { id: 'biology', label: '生物基礎', icon: '生', color: 'var(--rika)' },
    { id: 'info', label: '情報Ⅰ', icon: '情', color: 'var(--joho)' },
    { id: 'rekishi', label: '歴史総合', icon: '歴', color: 'var(--shakai)' },
    { id: 'sekaishi', label: '世界史探究', icon: '世', color: 'var(--shakai)' },
    { id: 'koukyou', label: '公共', icon: '公', color: 'var(--shakai)' }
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

  function rebuildItemIndex() {
    itemsById = new Map();
    const items = getAllItems();
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      if (it && it.id) {
        itemsById.set(it.id, it);
      }
    }
  }

  function isItemDetailed(item) {
    if (!item || typeof item !== 'object') return false;
    return Boolean(
      item.summary ||
      Array.isArray(item.formulas) ||
      Array.isArray(item.steps) ||
      Array.isArray(item.proofs) ||
      (item.example && item.example.problem)
    );
  }

  function getLoadedQuestionIdSet() {
    if (typeof getQuestionsFn !== 'function') return null;
    const qs = getQuestionsFn();
    if (!Array.isArray(qs) || qs.length === 0) return null;
    const len = qs.length;
    const first = qs[0];
    const last = qs[len - 1];
    if (
      loadedIdSetCache.set !== null &&
      loadedIdSetCache.ref === qs &&
      loadedIdSetCache.len === len &&
      loadedIdSetCache.first === first &&
      loadedIdSetCache.last === last
    ) {
      return loadedIdSetCache.set;
    }
    const set = new Set();
    for (let i = 0; i < len; i++) {
      const q = qs[i];
      if (q && q.id) set.add(q.id);
    }
    loadedIdSetCache = { ref: qs, len, first, last, set };
    return set;
  }

  function getExcludedLookupMap() {
    if (typeof window !== 'undefined' && window.Storage && typeof window.Storage.getExcluded === 'function') {
      try {
        return window.Storage.getExcluded() || {};
      } catch (e) {}
    }
    return null;
  }

  function isExcludedId(qid, exclMap) {
    if (!qid) return false;
    if (exclMap) {
      return Object.prototype.hasOwnProperty.call(exclMap, String(qid));
    }
    return Boolean(
      typeof window !== 'undefined' &&
      window.Storage &&
      typeof window.Storage.isExcluded === 'function' &&
      window.Storage.isExcluded(qid)
    );
  }

  function getActiveQuestionCount(item, prebuiltValidSet, prebuiltExclMap) {
    if (!item || !Array.isArray(item.questionIds)) return 0;
    const useCustomValidator = typeof isValidQuestionIdFn === 'function';
    const validSet = useCustomValidator
      ? null
      : (prebuiltValidSet !== undefined ? prebuiltValidSet : getLoadedQuestionIdSet());
    const exclMap = prebuiltExclMap !== undefined ? prebuiltExclMap : getExcludedLookupMap();
    const seen = new Set();
    let count = 0;
    const qids = item.questionIds;
    for (let i = 0; i < qids.length; i++) {
      const qid = qids[i];
      if (!qid || seen.has(qid)) continue;
      seen.add(qid);
      if (useCustomValidator) {
        if (!isValidQuestionIdFn(qid)) continue;
      } else if (validSet && !validSet.has(qid)) {
        continue;
      }
      if (isExcludedId(qid, exclMap)) continue;
      count++;
    }
    return count;
  }

  function getItemSearchHaystack(item) {
    if (!item || !item.id) return '';
    if (searchIndexCache.has(item.id)) {
      return searchIndexCache.get(item.id);
    }
    const previewParts = Array.isArray(item.preview)
      ? item.preview
      : (typeof item.preview === 'string' ? [item.preview] : []);
    const parts = [
      item.title,
      item.subtitle,
      item.subjectName,
      item.unitName,
      item.summary,
      item.tips,
      ...previewParts,
      ...(Array.isArray(item.keywords) ? item.keywords : []),
      ...(Array.isArray(item.steps) ? item.steps : []),
      ...(Array.isArray(item.formulas) ? item.formulas.flatMap(f => [f.label, f.expr]) : []),
      ...(Array.isArray(item.proofs) ? item.proofs.flatMap(p => [p && p.title, p && p.body]) : []),
      item.example ? item.example.problem : '',
      item.example ? item.example.solution : ''
    ];
    const haystack = normalizeForSearch(parts.filter(Boolean).join(' '));
    searchIndexCache.set(item.id, haystack);
    return haystack;
  }

  function itemMatchesQuery(item, normQuery, queryTokens) {
    if (!normQuery) return true;
    const haystack = getItemSearchHaystack(item);
    const tokens = queryTokens || normQuery.split(' ').filter(Boolean);
    for (let i = 0; i < tokens.length; i++) {
      if (!haystack.includes(tokens[i])) return false;
    }
    return true;
  }

  function getFilteredItems(searchMatches) {
    if (Array.isArray(searchMatches)) {
      if (activeCategory === 'all') return searchMatches;
      return searchMatches.filter(item => item.category === activeCategory);
    }
    const items = getAllItems();
    const normQuery = normalizeForSearch(searchQuery);
    const tokens = normQuery ? normQuery.split(' ').filter(Boolean) : null;
    return items.filter(item => {
      if (activeCategory !== 'all' && item.category !== activeCategory) return false;
      return itemMatchesQuery(item, normQuery, tokens);
    });
  }

  function getSelectedItem(filteredList) {
    const filtered = Array.isArray(filteredList) ? filteredList : getFilteredItems();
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

  function renderCategoryTabs(precomputedSearchMatches) {
    const container = typeof document !== 'undefined' ? document.getElementById('ref-category-tabs') : null;
    if (!container) return;

    let matchesSearch = precomputedSearchMatches;
    if (!Array.isArray(matchesSearch)) {
      const allItems = getAllItems();
      const normQuery = normalizeForSearch(searchQuery);
      const tokens = normQuery ? normQuery.split(' ').filter(Boolean) : null;
      matchesSearch = normQuery
        ? allItems.filter(it => itemMatchesQuery(it, normQuery, tokens))
        : allItems;
    }
    const countsByCat = Object.create(null);
    for (let i = 0; i < matchesSearch.length; i++) {
      const c = matchesSearch[i].category;
      countsByCat[c] = (countsByCat[c] || 0) + 1;
    }
    const tabs = [
      { id: 'all', label: 'すべて', icon: 'all', count: matchesSearch.length },
      ...getCategories().map(cat => ({
        id: cat.id,
        label: cat.label,
        icon: cat.icon,
        count: countsByCat[cat.id] || 0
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

  function renderCardList(filtered, activeItem, prebuiltValidSet, prebuiltExclMap) {
    const listEl = typeof document !== 'undefined' ? document.getElementById('ref-card-list') : null;
    if (!listEl) return;

    if (lazyConfig && !indexLoaded && getAllItems().length === 0) {
      if (indexLoadingError) {
        listEl.innerHTML =
          '<div class="card ref-empty-state">' +
            '<div class="ref-empty-title">まとめデータの読み込みに失敗しました</div>' +
            '<p class="ref-empty-desc">' + escapeHtml(indexLoadingError) + '</p>' +
            '<button type="button" class="btn btn-sm btn-primary" onclick="Reference.ensureIndexLoaded(true)">再試行</button>' +
          '</div>';
      } else {
        listEl.innerHTML =
          '<div class="perf-skeleton-list" aria-busy="true" aria-label="まとめを読み込み中">' +
            '<div class="card perf-skeleton-card"></div>' +
            '<div class="card perf-skeleton-card"></div>' +
            '<div class="card perf-skeleton-card"></div>' +
          '</div>';
      }
      return;
    }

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

    const validSet = prebuiltValidSet !== undefined ? prebuiltValidSet : (typeof isValidQuestionIdFn === 'function' ? null : getLoadedQuestionIdSet());
    const exclMap = prebuiltExclMap !== undefined ? prebuiltExclMap : getExcludedLookupMap();

    listEl.innerHTML = filtered.map(item => {
      const meta = getCategoryMeta(item.category);
      const isSelected = Boolean(activeItem && activeItem.id === item.id);
      const activeCount = getActiveQuestionCount(item, validSet, exclMap);
      const isEnglish = item.category === 'english';
      const hasEnglishUI = isEnglish && typeof window !== 'undefined' && window.RefEnglishUI && typeof window.RefEnglishUI.renderPreview === 'function';
      const previewFormula = Array.isArray(item.formulas) && item.formulas[0]
        ? item.formulas[0].expr
        : (Array.isArray(item.preview) ? (item.preview[0] || '') : (item.preview || ''));
      const englishPreviewSource = Array.isArray(item.formulas)
        ? item
        : (Array.isArray(item.preview)
            ? { formulas: item.preview.map(expr => ({ expr })) }
            : (typeof item.preview === 'string' && item.preview ? { formulas: [{ expr: item.preview }] } : null));
      const previewHtml = hasEnglishUI
        ? (englishPreviewSource ? window.RefEnglishUI.renderPreview(englishPreviewSource, renderText) : '')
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

  function renderDetailPanel(item, prebuiltValidSet, prebuiltExclMap) {
    const detailEl = typeof document !== 'undefined' ? document.getElementById('ref-detail-pane') : null;
    if (!detailEl) return;

    if (!item) {
      if (lazyConfig && !indexLoaded && !indexLoadingError) {
        detailEl.innerHTML =
          '<div class="card ref-detail-card perf-detail-skeleton" aria-busy="true">' +
            '<div class="perf-skeleton-line perf-skeleton-line--title"></div>' +
            '<div class="perf-skeleton-line"></div>' +
            '<div class="perf-skeleton-line perf-skeleton-line--short"></div>' +
          '</div>';
        return;
      }
      detailEl.innerHTML =
        '<div class="card ref-detail-empty">' +
          '<p class="text-muted">左の一覧（または上のカード）から単元を選択すると、公式・解法手順・例題が表示されます。</p>' +
        '</div>';
      return;
    }

    const meta = getCategoryMeta(item.category);
    const activeCount = getActiveQuestionCount(item, prebuiltValidSet, prebuiltExclMap);
    const totalLinked = Array.isArray(item.questionIds) ? item.questionIds.length : 0;

    // 遅延読み込みモードで詳細カテゴリ未取得の間は、見出しとCTAを即時表示しつつ詳細スケルトンを出す
    if (lazyConfig && !isItemDetailed(item) && !loadedCategories.has(item.category)) {
      const countLabelPending = activeCount === totalLinked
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
            '<span class="ref-detail-qcount' + (activeCount === 0 ? ' is-zero' : '') + '">' + escapeHtml(countLabelPending) + '</span>' +
            '<button type="button" class="btn btn-primary ref-launch-btn" id="btn-ref-start-quiz" onclick="Reference.launchQuiz(\'' + escapeAttr(item.id) + '\')">' + refIconText('target', 'この内容の問題を解く') + '</button>' +
          '</div>' +
          '<div class="perf-detail-skeleton" aria-busy="true" aria-label="解説を読み込み中">' +
            '<div class="perf-skeleton-line"></div>' +
            '<div class="perf-skeleton-line perf-skeleton-line--short"></div>' +
            '<div class="perf-skeleton-line"></div>' +
          '</div>' +
        '</div>';
      return;
    }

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

  function mergeCategoryItems(catItems) {
    if (!Array.isArray(catItems) || catItems.length === 0) return;
    const incomingMap = new Map();
    for (let i = 0; i < catItems.length; i++) {
      const it = catItems[i];
      if (it && it.id) incomingMap.set(it.id, it);
    }
    const nextItems = refData.items.map(existing => {
      if (!existing || !existing.id || !incomingMap.has(existing.id)) return existing;
      const full = incomingMap.get(existing.id);
      incomingMap.delete(existing.id);
      searchIndexCache.delete(existing.id);
      return {
        ...existing,
        ...full,
        preview: existing.preview !== undefined ? existing.preview : full.preview,
        subjectIds: Array.isArray(existing.subjectIds) ? existing.subjectIds : full.subjectIds
      };
    });
    // インデックスに無かった新規項目があれば末尾に追加
    incomingMap.forEach(extra => {
      searchIndexCache.delete(extra.id);
      nextItems.push(extra);
    });
    refData.items = nextItems;
    rebuildItemIndex();
  }

  async function ensureCategoryLoaded(categoryId) {
    if (!lazyConfig || !categoryId || categoryId === 'all') return true;
    if (loadedCategories.has(categoryId)) return true;
    if (inFlightCategoryLoads.has(categoryId)) {
      return inFlightCategoryLoads.get(categoryId);
    }
    if (typeof fetch !== 'function') return false;

    const prefix = lazyConfig.categoryUrlPrefix || 'data/references_cat_';
    const url = prefix + encodeURIComponent(categoryId) + '.json?t=' + Date.now();
    const promise = (async () => {
      try {
        const res = await fetch(url);
        if (!res || !res.ok) throw new Error('HTTP ' + (res ? res.status : 'error'));
        const data = await res.json();
        if (data && Array.isArray(data.items)) {
          mergeCategoryItems(data.items);
          loadedCategories.add(categoryId);
        }
        render();
        return true;
      } catch (e) {
        console.warn('Reference category load error:', categoryId, e);
        return false;
      } finally {
        inFlightCategoryLoads.delete(categoryId);
      }
    })();
    inFlightCategoryLoads.set(categoryId, promise);
    return promise;
  }

  async function ensureIndexLoaded(forceRetry) {
    if (!lazyConfig) return true;
    if (indexLoaded && !forceRetry) return true;
    if (inFlightIndexLoad) return inFlightIndexLoad;
    if (typeof fetch !== 'function') return false;

    indexLoadingError = '';
    const indexUrl = (lazyConfig.indexUrl || 'data/references_index.json') + '?t=' + Date.now();
    inFlightIndexLoad = (async () => {
      try {
        let res = await fetch(indexUrl);
        let isFullFallback = false;
        if (!res || !res.ok) {
          // フォールバック: 完全な references.json を取得する
          res = await fetch('data/references.json?t=' + Date.now());
          isFullFallback = true;
        }
        if (!res || !res.ok) throw new Error('HTTP ' + (res ? res.status : 'error'));
        const data = await res.json();
        if (data && Array.isArray(data.items)) {
          refData = {
            categories: Array.isArray(data.categories) && data.categories.length > 0
              ? data.categories
              : DEFAULT_CATEGORIES,
            items: data.items
          };
          rebuildItemIndex();
          searchIndexCache.clear();
          indexLoaded = true;
          if (isFullFallback) {
            for (let i = 0; i < refData.items.length; i++) {
              if (refData.items[i] && refData.items[i].category) {
                loadedCategories.add(refData.items[i].category);
              }
            }
          }
          if (refData.items.length > 0 && !itemsById.has(selectedItemId)) {
            selectedItemId = refData.items[0].id;
          }
        }
        render();
        const active = getSelectedItem();
        if (active && active.category && !loadedCategories.has(active.category)) {
          await ensureCategoryLoaded(active.category);
        }
        return true;
      } catch (e) {
        indexLoadingError = e && e.message ? e.message : String(e);
        render();
        return false;
      } finally {
        inFlightIndexLoad = null;
      }
    })();
    return inFlightIndexLoad;
  }

  function configureLazy(options) {
    lazyConfig = options && typeof options === 'object' ? { ...options } : { indexUrl: 'data/references_index.json', categoryUrlPrefix: 'data/references_cat_' };
    if (typeof lazyConfig.getQuestions === 'function') {
      getQuestionsFn = lazyConfig.getQuestions;
    }
    if (typeof lazyConfig.isValidQuestionId === 'function') {
      isValidQuestionIdFn = lazyConfig.isValidQuestionId;
    }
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

    if (lazyConfig && !indexLoaded && getAllItems().length === 0) {
      renderCategoryTabs([]);
      const countElLoading = document.getElementById('ref-result-count');
      if (countElLoading) countElLoading.textContent = 'まとめを読み込み中...';
      renderCardList([], null, null, null);
      renderDetailPanel(null, null, null);
      ensureIndexLoaded(false);
      return;
    }

    const allItems = getAllItems();
    const normQuery = normalizeForSearch(searchQuery);
    const tokens = normQuery ? normQuery.split(' ').filter(Boolean) : null;
    const searchMatches = normQuery
      ? allItems.filter(it => itemMatchesQuery(it, normQuery, tokens))
      : allItems;

    renderCategoryTabs(searchMatches);

    const filtered = getFilteredItems(searchMatches);
    const activeItem = getSelectedItem(filtered);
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

    // 描画ループの外で 1 回だけ有効ID集合と除外マップを取得し O(85 × 20000) を根絶する
    const validSet = typeof isValidQuestionIdFn === 'function' ? null : getLoadedQuestionIdSet();
    const exclMap = getExcludedLookupMap();

    renderCardList(filtered, activeItem, validSet, exclMap);
    renderDetailPanel(activeItem, validSet, exclMap);

    if (lazyConfig && indexLoaded && activeItem && activeItem.category && !loadedCategories.has(activeItem.category) && !isItemDetailed(activeItem)) {
      ensureCategoryLoaded(activeItem.category);
    }
  }

  function setData(data, questionsGetter) {
    if (data && typeof data === 'object') {
      lazyConfig = null;
      indexLoaded = true;
      indexLoadingError = '';
      loadedCategories.clear();
      searchIndexCache.clear();
      refData = {
        categories: Array.isArray(data.categories) ? data.categories : DEFAULT_CATEGORIES,
        items: Array.isArray(data.items) ? data.items : []
      };
      rebuildItemIndex();
      for (let i = 0; i < refData.items.length; i++) {
        const it = refData.items[i];
        if (it && it.category && isItemDetailed(it)) {
          loadedCategories.add(it.category);
        }
      }
    }
    if (typeof questionsGetter === 'function') {
      getQuestionsFn = questionsGetter;
    }
    if (refData.items.length > 0 && !itemsById.has(selectedItemId)) {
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
    if (lazyConfig && indexLoaded && activeCategory !== 'all' && !loadedCategories.has(activeCategory)) {
      ensureCategoryLoaded(activeCategory);
    }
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
    const item = itemsById.get(itemId) || getAllItems().find(it => it.id === itemId) || getSelectedItem();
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

  function refreshCounts() {
    if (indexLoaded || (!lazyConfig && getAllItems().length > 0)) {
      render();
    }
  }

  return {
    init,
    setData,
    configureLazy,
    ensureIndexLoaded,
    ensureCategoryLoaded,
    refreshCounts,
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
