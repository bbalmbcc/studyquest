/**
 * 連絡先メールアドレス保護モジュール
 * HTML・テンプレート上に平文メールアドレスや直接リンクを置かず、操作時のみ動的に組み立てて表示・コピーする。
 */
(function (global) {
  'use strict';

  const EMAIL_PARTS = ['d2V3ZTM1MTA0', 'Z21haWwu', 'Y29t'];
  const MAIL_SCHEME = ['mail', 'to:'].join('');

  function escapeText(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function iconHtml(name, text) {
    if (global.Icons && typeof global.Icons.iconText === 'function') {
      return global.Icons.iconText(name, text);
    }
    return escapeText(text);
  }

  function decodeBase64(b64) {
    if (typeof global !== 'undefined' && typeof global.atob === 'function') {
      return global.atob(b64);
    }
    if (typeof atob === 'function') {
      return atob(b64);
    }
    if (typeof Buffer !== 'undefined') {
      return Buffer.from(b64, 'base64').toString('utf8');
    }
    throw new Error('Base64 decoder is unavailable');
  }

  function resolveEmail() {
    const localPart = decodeBase64(EMAIL_PARTS[0]);
    const domainPart = decodeBase64(EMAIL_PARTS[1]) + decodeBase64(EMAIL_PARTS[2]);
    return localPart + String.fromCharCode(64) + domainPart;
  }

  function fallbackCopyText(text) {
    if (typeof document === 'undefined' || !document.body || typeof document.execCommand !== 'function') {
      return false;
    }
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '0';
    ta.style.left = '-9999px';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    if (typeof ta.focus === 'function') {
      try { ta.focus({ preventScroll: true }); } catch (e) { ta.focus(); }
    }
    ta.select();
    if (typeof ta.setSelectionRange === 'function') {
      ta.setSelectionRange(0, text.length);
    }
    let ok = false;
    try {
      ok = Boolean(document.execCommand('copy'));
    } catch (e) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  async function copyEmailText(text) {
    if (
      typeof navigator !== 'undefined' &&
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === 'function'
    ) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (e) {
        return fallbackCopyText(text);
      }
    }
    return fallbackCopyText(text);
  }

  function setupContainer(container) {
    if (!container || (container.dataset && container.dataset.contactInitialized === '1')) {
      return;
    }
    if (container.dataset) {
      container.dataset.contactInitialized = '1';
    }
    container.textContent = '';

    const doc = container.ownerDocument || document;
    const revealBtn = doc.createElement('button');
    revealBtn.type = 'button';
    revealBtn.className = 'btn btn-sm btn-secondary contact-reveal-btn';
    revealBtn.setAttribute('aria-expanded', 'false');
    revealBtn.innerHTML = iconHtml('mail', 'メールアドレスを表示');

    const slot = doc.createElement('span');
    slot.className = 'contact-email-slot';
    slot.hidden = true;
    slot.setAttribute('aria-live', 'polite');

    let copyTimer = null;

    const renderRevealedContent = () => {
      const address = resolveEmail();
      slot.textContent = '';

      const link = doc.createElement('a');
      link.className = 'contact-email-link';
      link.href = MAIL_SCHEME + address;
      link.textContent = address;

      const copyBtn = doc.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'btn btn-sm btn-secondary contact-copy-btn';
      copyBtn.innerHTML = iconHtml('copy', 'コピー');
      copyBtn.setAttribute('aria-label', 'メールアドレスをコピー');

      const feedback = doc.createElement('span');
      feedback.className = 'contact-copy-feedback';
      feedback.setAttribute('role', 'status');
      feedback.setAttribute('aria-live', 'polite');

      copyBtn.addEventListener('click', async () => {
        const copied = await copyEmailText(address);
        if (copyTimer) clearTimeout(copyTimer);
        if (copied) {
          feedback.innerHTML = iconHtml('check', 'コピーしました');
          if (global.UI && typeof global.UI.showToast === 'function') {
            global.UI.showToast('メールアドレスをコピーしました', 'success');
          }
        } else {
          feedback.textContent = 'コピーに失敗しました';
          if (global.UI && typeof global.UI.showToast === 'function') {
            global.UI.showToast('コピーに失敗しました', 'error');
          }
        }
        copyTimer = setTimeout(() => {
          feedback.textContent = '';
        }, 2500);
      });

      slot.appendChild(link);
      slot.appendChild(copyBtn);
      slot.appendChild(feedback);
    };

    revealBtn.addEventListener('click', () => {
      const nextExpanded = revealBtn.getAttribute('aria-expanded') !== 'true';
      revealBtn.setAttribute('aria-expanded', String(nextExpanded));
      if (nextExpanded) {
        renderRevealedContent();
        slot.hidden = false;
        revealBtn.innerHTML = iconHtml('eye-off', '非表示');
      } else {
        if (copyTimer) clearTimeout(copyTimer);
        slot.hidden = true;
        slot.textContent = '';
        revealBtn.innerHTML = iconHtml('mail', 'メールアドレスを表示');
      }
    });

    container.appendChild(revealBtn);
    container.appendChild(slot);
  }

  function init(root) {
    if (typeof document === 'undefined' && !root) return 0;
    const scope = root || document;
    const targets = scope.querySelectorAll('[data-contact-email]');
    targets.forEach((el) => setupContainer(el));
    return targets.length;
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', () => init(document));
    } else {
      init(document);
    }
  }

  global.ContactEmail = Object.freeze({
    init,
    resolveEmail
  });
})(typeof window !== 'undefined' ? window : globalThis);
