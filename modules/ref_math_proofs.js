/**
 * Reference Math Proofs Module - 数学まとめタブ用 折りたたみ証明・導出レンダラ
 * `item.proofs` をアクセシブルな <details> 要素群として描画する。
 * 絵文字は一切使用せず、[[vec:...]] トークンおよび XSS エスケープを renderText 経由で処理する。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.RefMathProofs = api;
  }
  if (root && typeof root === 'object') {
    root.RefMathProofs = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  const VEC_TOKEN_RE = /\[\[vec:([A-Za-z0-9_′'+-]+)\]\]/g;

  function escapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function defaultRenderText(raw) {
    const escaped = escapeHtml(raw);
    return escaped.replace(VEC_TOKEN_RE, function (_, name) {
      return (
        '<span class="math-vec" aria-label="ベクトル' + name + '">' +
          '<span class="math-vec-arrow" aria-hidden="true">→</span>' +
          '<span class="math-vec-body">' + name + '</span>' +
        '</span>'
      );
    });
  }

  /**
   * まとめ項目の `proofs` 配列から折りたたみ証明セクションの HTML を生成する。
   * 初期状態ではすべて閉じた（open 属性なし）<details> として描画する。
   *
   * @param {object} item まとめ項目オブジェクト
   * @param {function(string): string} [renderText] テキスト描画・エスケープ関数
   * @returns {string} HTML 文字列（proofs が無い場合は空文字）
   */
  function renderProofs(item, renderText) {
    if (!item || !Array.isArray(item.proofs) || item.proofs.length === 0) {
      return '';
    }
    const formatFn = typeof renderText === 'function' ? renderText : defaultRenderText;
    const rows = [];

    for (let i = 0; i < item.proofs.length; i++) {
      const p = item.proofs[i];
      if (!p || typeof p !== 'object') continue;
      const title = typeof p.title === 'string' ? p.title.trim() : '';
      const body = typeof p.body === 'string' ? p.body.trim() : '';
      if (!title || !body) continue;

      rows.push(
        '<details class="ref-proof-item">' +
          '<summary class="ref-proof-summary">' +
            '<span class="ref-proof-title">' + formatFn(title) + '</span>' +
          '</summary>' +
          '<div class="ref-proof-body">' + formatFn(body) + '</div>' +
        '</details>'
      );
    }

    if (rows.length === 0) {
      return '';
    }

    return (
      '<div class="ref-detail-section ref-proofs-section">' +
        '<h4 class="ref-section-heading">公式の証明・導出</h4>' +
        '<div class="ref-proof-list">' +
          rows.join('') +
        '</div>' +
      '</div>'
    );
  }

  return {
    renderProofs: renderProofs
  };
});
