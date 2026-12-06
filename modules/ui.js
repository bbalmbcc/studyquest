/**
 * UI Module - 画面遷移・テーマ・通知・モーダル・フォーカス制御
 */
window.UI = (function () {
  let currentScreen = 'home';
  const screens = ['home', 'subjects', 'quiz', 'results', 'settings'];
  const modalOpenerStack = [];
  let modalA11yInitialized = false;
  let quizActive = false;
  let hashGuardInitialized = false;

  function isQuizActive() {
    return quizActive;
  }

  function syncQuizTabVisibility() {
    if (typeof document === 'undefined') return;
    const navQuiz = (typeof document.getElementById === 'function' ? document.getElementById('nav-quiz') : null) ||
      (typeof document.querySelector === 'function' ? document.querySelector('[data-nav="quiz"]') : null);
    if (!navQuiz) return;

    if (quizActive) {
      navQuiz.hidden = false;
      if (typeof navQuiz.removeAttribute === 'function') {
        navQuiz.removeAttribute('hidden');
        navQuiz.removeAttribute('aria-hidden');
      }
    } else {
      navQuiz.hidden = true;
      if (typeof navQuiz.setAttribute === 'function') {
        navQuiz.setAttribute('hidden', '');
        navQuiz.setAttribute('aria-hidden', 'true');
      }
      if (typeof navQuiz.removeAttribute === 'function') {
        navQuiz.removeAttribute('aria-current');
      }
      if (navQuiz.classList && typeof navQuiz.classList.remove === 'function') {
        navQuiz.classList.remove('active');
      }
    }
  }

  function hasQuizUrlIntent() {
    if (typeof window === 'undefined' || !window.location) return false;
    const hash = typeof window.location.hash === 'string' ? window.location.hash.trim().toLowerCase() : '';
    if (hash === '#quiz' || hash === '#screen-quiz') return true;
    const search = typeof window.location.search === 'string' ? window.location.search : '';
    if (!search) return false;
    if (typeof URLSearchParams === 'function') {
      try {
        const params = new URLSearchParams(search);
        const screenParam = (params.get('screen') || '').trim().toLowerCase();
        const tabParam = (params.get('tab') || '').trim().toLowerCase();
        if (screenParam === 'quiz' || tabParam === 'quiz') return true;
      } catch (e) {}
    } else if (/[?&](?:screen|tab)=quiz(?:&|$)/i.test(search)) {
      return true;
    }
    return false;
  }

  function clearQuizUrlParams() {
    if (typeof window === 'undefined' || !window.location) return;
    const rawHash = typeof window.location.hash === 'string' ? window.location.hash : '';
    const hashLower = rawHash.trim().toLowerCase();
    const isQuizHash = (hashLower === '#quiz' || hashLower === '#screen-quiz');

    let nextSearch = typeof window.location.search === 'string' ? window.location.search : '';
    let searchChanged = false;
    if (nextSearch && typeof URLSearchParams === 'function') {
      try {
        const params = new URLSearchParams(nextSearch);
        if ((params.get('screen') || '').trim().toLowerCase() === 'quiz') {
          params.delete('screen');
          searchChanged = true;
        }
        if ((params.get('tab') || '').trim().toLowerCase() === 'quiz') {
          params.delete('tab');
          searchChanged = true;
        }
        if (searchChanged) {
          const qs = params.toString();
          nextSearch = qs ? ('?' + qs) : '';
        }
      } catch (e) {}
    }

    if (!isQuizHash && !searchChanged) return;

    const nextHash = isQuizHash ? '' : rawHash;
    let replaced = false;
    if (typeof window.history !== 'undefined' && window.history && typeof window.history.replaceState === 'function') {
      try {
        const pathname = typeof window.location.pathname === 'string' ? window.location.pathname : '';
        if (pathname) {
          window.history.replaceState(null, '', pathname + nextSearch + nextHash);
          replaced = true;
        }
      } catch (e) {}
    }
    if (!replaced && isQuizHash) {
      try { window.location.hash = ''; } catch (e) {}
    }
  }

  function setQuizActive(active) {
    quizActive = Boolean(active);
    syncQuizTabVisibility();
    if (!quizActive && currentScreen === 'quiz') {
      clearQuizUrlParams();
      currentScreen = 'home';
      navigateTo('home');
    }
    return quizActive;
  }

  function handleHashChange() {
    if (typeof window === 'undefined' || !window.location) return;
    const hash = typeof window.location.hash === 'string' ? window.location.hash.trim().toLowerCase() : '';
    if (hash !== '#quiz' && hash !== '#screen-quiz') return;

    if (!isQuizActive()) {
      clearQuizUrlParams();
      syncQuizTabVisibility();
      if (currentScreen !== 'home') {
        if (currentScreen === 'quiz') currentScreen = 'home';
        navigateTo('home');
      } else {
        updateNavActive('home');
        updateFooterVisibility('home');
      }
      if (typeof window.App !== 'undefined' && window.App && typeof window.App.onNavigate === 'function') {
        window.App.onNavigate('home');
      }
    } else if (currentScreen !== 'quiz') {
      navigateTo('quiz');
      if (typeof window.App !== 'undefined' && window.App && typeof window.App.onNavigate === 'function') {
        window.App.onNavigate('quiz');
      }
    }
  }

  function prefersReducedMotion() {
    return typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  function init() {
    applyTheme(window.Storage.getSettings().theme);
    setupNavigation();
    setupModalAccessibility();

    // クイズ進行中でない場合の直接URLアクセス（#quiz / ?screen=quiz / ?tab=quiz）をホームへフォールバック
    if (!isQuizActive() && (currentScreen === 'quiz' || hasQuizUrlIntent())) {
      clearQuizUrlParams();
      currentScreen = 'home';
    }

    syncQuizTabVisibility();

    // 初期画面以外の非表示制御 (アクセシビリティ・構造化対策)
    screens.forEach(s => {
      const el = document.getElementById('screen-' + s);
      if (!el) return;
      if (el.classList && typeof el.classList.toggle === 'function') {
        el.classList.toggle('active', s === currentScreen);
      }
      if (s === currentScreen) {
        el.removeAttribute('hidden');
        el.removeAttribute('aria-hidden');
      } else {
        el.setAttribute('hidden', '');
        el.setAttribute('aria-hidden', 'true');
      }
    });
    updateNavActive(currentScreen);
    updateFooterVisibility(currentScreen);

    if (!hashGuardInitialized && typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
      hashGuardInitialized = true;
      window.addEventListener('hashchange', handleHashChange);
    }
  }

  // クイズ画面ではフッターのAbout/Contact等を非表示にする
  function updateFooterVisibility(screenId) {
    const footer = document.querySelector('.site-footer');
    if (!footer) return;
    const hideFooter = (screenId === 'quiz');
    footer.hidden = hideFooter;
    footer.style.display = hideFooter ? 'none' : '';
  }

  // --- 画面遷移 ---
  function navigateTo(screenId, options) {
    if (!screens.includes(screenId)) return;
    if (screenId === 'quiz' && !isQuizActive()) {
      clearQuizUrlParams();
      syncQuizTabVisibility();
      if (currentScreen === 'quiz') {
        currentScreen = 'home';
      }
      navigateTo('home');
      return;
    }
    const current = document.querySelector('.screen.active');
    const next = document.getElementById('screen-' + screenId);
    if (!next) return;

    const fadeMs = prefersReducedMotion() ? 0 : 140;
    const hasTransition = current && current !== next;

    if (hasTransition) {
      current.classList.add('fade-out');
      setTimeout(() => {
        current.classList.remove('active', 'fade-out');
        current.setAttribute('hidden', '');
        current.setAttribute('aria-hidden', 'true');
      }, fadeMs);
    }

    next.removeAttribute('hidden');
    next.removeAttribute('aria-hidden');

    setTimeout(() => {
      next.classList.add('active', 'fade-in');
      if (typeof window.scrollTo === 'function' && hasTransition) {
        window.scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
      }
      setTimeout(() => next.classList.remove('fade-in'), Math.max(fadeMs, 100));
    }, hasTransition ? fadeMs : 0);

    currentScreen = screenId;
    updateNavActive(screenId);
    updateFooterVisibility(screenId);

    if (options && options.onEnter) {
      setTimeout(options.onEnter, hasTransition ? fadeMs + 30 : 30);
    }
  }

  function setupNavigation() {
    document.querySelectorAll('[data-nav]').forEach(el => {
      el.addEventListener('click', (e) => {
        e.preventDefault();
        const targetScreen = el.dataset.nav;
        if (targetScreen === 'quiz' && !isQuizActive()) {
          clearQuizUrlParams();
          syncQuizTabVisibility();
          navigateTo('home');
          if (typeof window.App !== 'undefined' && window.App.onNavigate) {
            window.App.onNavigate('home');
          }
          return;
        }
        navigateTo(targetScreen);
        if (typeof window.App !== 'undefined' && window.App.onNavigate) {
          window.App.onNavigate(targetScreen);
        }
      });
    });

    // フッター内のページ内リンクはホーム画面へ遷移してからスクロールする
    document.querySelectorAll('.site-footer-nav a[href^="#"]').forEach(link => {
      link.addEventListener('click', (e) => {
        const targetId = link.getAttribute('href').slice(1);
        if (!targetId) return;
        e.preventDefault();
        const scrollToTarget = () => {
          const targetEl = document.getElementById(targetId);
          if (targetEl) targetEl.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'start' });
        };
        if (currentScreen !== 'home') {
          navigateTo('home', { onEnter: scrollToTarget });
          if (typeof window.App !== 'undefined' && window.App.onNavigate) {
            window.App.onNavigate('home');
          }
        } else {
          scrollToTarget();
        }
      });
    });
  }

  function updateNavActive(screenId) {
    document.querySelectorAll('[data-nav]').forEach(el => {
      const isActive = el.dataset.nav === screenId;
      el.classList.toggle('active', isActive);
      if (typeof el.setAttribute === 'function') {
        if (isActive) {
          el.setAttribute('aria-current', 'page');
        } else if (typeof el.removeAttribute === 'function') {
          el.removeAttribute('aria-current');
        }
      }
    });
  }

  function syncThemeControls(theme) {
    const isDark = theme === 'dark';
    const headerBtn = typeof document.getElementById === 'function' ? document.getElementById('btn-header-theme') : null;
    if (headerBtn) {
      if (typeof headerBtn.setAttribute === 'function') {
        headerBtn.setAttribute('aria-pressed', String(isDark));
        headerBtn.setAttribute('aria-label', isDark ? 'ライトモード（Ocean Glass）へ切り替え' : 'ダークモード（Abyss）へ切り替え');
      }
      if (typeof headerBtn.querySelector === 'function') {
        const icon = headerBtn.querySelector('.theme-toggle-icon');
        const txt = headerBtn.querySelector('.theme-toggle-text');
        if (icon) icon.textContent = isDark ? '☀️' : '🌙';
        if (txt) txt.textContent = isDark ? 'Ocean Glass' : 'Abyss';
      }
    }
    const settingsToggle = typeof document.getElementById === 'function' ? document.getElementById('toggle-theme') : null;
    if (settingsToggle) {
      if (settingsToggle.classList && typeof settingsToggle.classList.toggle === 'function') {
        settingsToggle.classList.toggle('active', isDark);
      }
      if (typeof settingsToggle.setAttribute === 'function') {
        settingsToggle.setAttribute('aria-checked', String(isDark));
      }
    }
  }

  // --- テーマ切替（切替時の遷移滲み抑制） ---
  function applyTheme(theme) {
    const root = document.documentElement;
    if (root && root.classList && typeof window.requestAnimationFrame === 'function') {
      root.classList.add('theme-switching');
      root.setAttribute('data-theme', theme);
      void root.offsetHeight;
      window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => root.classList.remove('theme-switching'));
      });
    } else if (root) {
      root.setAttribute('data-theme', theme);
    }
    const settings = window.Storage.getSettings();
    settings.theme = theme;
    window.Storage.saveSettings(settings);
    syncThemeControls(theme);
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute('data-theme') || 'dark';
    const next = current === 'dark' ? 'light' : 'dark';
    applyTheme(next);
    return next;
  }

  function getTheme() {
    return document.documentElement.getAttribute('data-theme') || 'dark';
  }

  // --- トースト通知 ---
  function showToast(message, type, duration) {
    type = type || 'info';
    duration = duration || 3000;
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = 'toast toast-' + type;
    toast.setAttribute('role', type === 'error' ? 'alert' : 'status');
    const icons = { success: '✓', error: '✕', info: 'ℹ', warning: '⚠' };
    toast.innerHTML = '<span class="toast-icon" aria-hidden="true">' + (icons[type] || '') + '</span><span class="toast-message">' + escapeHtml(message) + '</span>';
    container.appendChild(toast);
    const showFn = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : (cb) => setTimeout(cb, 0);
    showFn(() => toast.classList.add('show'));
    setTimeout(() => {
      toast.classList.remove('show');
      toast.classList.add('hide');
      setTimeout(() => toast.remove(), 260);
    }, duration);
  }

  // --- モーダルフォーカス管理・Escape・背景クリック制御 ---
  function getFocusableElements(container) {
    if (!container || typeof container.querySelectorAll !== 'function') return [];
    const selector = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
    const nodes = Array.from(container.querySelectorAll(selector));
    return nodes.filter(el => {
      if (el.offsetParent === null && (!el.style || el.style.position !== 'fixed')) {
        // Node VM モック等で offsetParent が undefined の場合は可視とみなす
        if (el.offsetParent === null) return false;
      }
      return !(el.closest && el.closest('.hidden'));
    });
  }

  function setupModalAccessibility() {
    if (modalA11yInitialized) return;
    modalA11yInitialized = true;

    document.addEventListener('click', (e) => {
      const target = e && e.target;
      if (!target || !target.classList) return;
      if (target.classList.contains('modal') && target.classList.contains('active')) {
        if (target.id === 'modal-confirm') {
          const cancelBtn = target.querySelector('.btn-confirm-cancel');
          if (cancelBtn && typeof cancelBtn.click === 'function') cancelBtn.click();
          else closeModal(target.id);
        } else {
          closeModal(target.id);
        }
      }
    });

    document.addEventListener('keydown', (e) => {
      if (!e) return;
      const activeModals = Array.from(document.querySelectorAll('.modal.active'));
      if (activeModals.length === 0) return;
      const topModal = activeModals[activeModals.length - 1];

      if (e.key === 'Escape') {
        e.preventDefault();
        if (topModal.id === 'modal-confirm') {
          const cancelBtn = topModal.querySelector('.btn-confirm-cancel');
          if (cancelBtn && typeof cancelBtn.click === 'function') cancelBtn.click();
          else closeModal(topModal.id);
        } else {
          closeModal(topModal.id);
        }
        return;
      }

      if (e.key === 'Tab') {
        const focusables = getFocusableElements(topModal);
        if (focusables.length === 0) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey) {
          if (document.activeElement === first || document.activeElement === topModal || !topModal.contains(document.activeElement)) {
            e.preventDefault();
            last.focus();
          }
        } else if (document.activeElement === last || !topModal.contains(document.activeElement)) {
          e.preventDefault();
          first.focus();
        }
      }
    });
  }

  function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    const opener = (typeof document !== 'undefined' && document.activeElement && document.activeElement !== document.body)
      ? document.activeElement
      : null;
    if (!modal.classList.contains('active')) {
      modalOpenerStack.push({ modalId, opener });
    }
    modal.classList.add('active');
    document.body.classList.add('modal-open');

    const focusTarget = () => {
      if (!modal.classList.contains('active')) return;
      const focusables = getFocusableElements(modal);
      const target = focusables[0] || (typeof modal.querySelector === 'function' ? modal.querySelector('.modal-content') : null);
      if (target && typeof target.focus === 'function') {
        target.focus({ preventScroll: true });
      }
    };
    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(focusTarget);
    } else {
      focusTarget();
    }
  }

  function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.remove('active');
    const remaining = document.querySelectorAll('.modal.active');
    if (!remaining || remaining.length === 0) {
      document.body.classList.remove('modal-open');
    }
    const idx = modalOpenerStack.map(x => x.modalId).lastIndexOf(modalId);
    if (idx !== -1) {
      const [{ opener }] = modalOpenerStack.splice(idx, 1);
      if (opener && typeof opener.focus === 'function' && (!document.contains || document.contains(opener))) {
        opener.focus({ preventScroll: true });
      }
    }
  }

  function closeAllModals() {
    document.querySelectorAll('.modal.active').forEach(m => m.classList.remove('active'));
    document.body.classList.remove('modal-open');
    const last = modalOpenerStack.pop();
    modalOpenerStack.length = 0;
    if (last && last.opener && typeof last.opener.focus === 'function' && (!document.contains || document.contains(last.opener))) {
      last.opener.focus({ preventScroll: true });
    }
  }

  // --- 確認ダイアログ ---
  function confirm(message, onConfirm, onCancel) {
    const modal = document.getElementById('modal-confirm');
    if (!modal) { if (window.confirm(message)) { onConfirm && onConfirm(); } else { onCancel && onCancel(); } return; }
    modal.querySelector('.confirm-message').textContent = message;
    const btnOk = modal.querySelector('.btn-confirm-ok');
    const btnCancel = modal.querySelector('.btn-confirm-cancel');
    const cleanup = () => {
      closeModal('modal-confirm');
      btnOk.replaceWith(btnOk.cloneNode(true));
      btnCancel.replaceWith(btnCancel.cloneNode(true));
    };
    btnOk.addEventListener('click', () => { cleanup(); onConfirm && onConfirm(); }, { once: true });
    btnCancel.addEventListener('click', () => { cleanup(); onCancel && onCancel(); }, { once: true });
    openModal('modal-confirm');
  }

  // --- プログレスバー ---
  function updateProgress(current, total) {
    const bar = document.getElementById('quiz-progress-fill');
    const text = document.getElementById('quiz-progress-text');
    const pct = total > 0 ? Math.round((current / total) * 100) : 0;
    if (bar) bar.style.width = pct + '%';
    const progressWrap = typeof document.querySelector === 'function' ? document.querySelector('.quiz-progress') : null;
    if (progressWrap && typeof progressWrap.setAttribute === 'function') {
      progressWrap.setAttribute('aria-valuenow', String(pct));
    }
    if (text) text.textContent = current + ' / ' + total;
  }

  // --- ユーティリティ ---
  function formatDate(timestamp) {
    const d = new Date(timestamp);
    return d.getFullYear() + '/' + String(d.getMonth() + 1).padStart(2, '0') + '/' + String(d.getDate()).padStart(2, '0') + ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
  }

  function animateCounter(element, target, duration) {
    if (prefersReducedMotion() || typeof requestAnimationFrame !== 'function') {
      element.textContent = target;
      return;
    }
    duration = duration || 600;
    const start = parseInt(element.textContent) || 0;
    const diff = target - start;
    const startTime = performance.now();
    function step(currentTime) {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      element.textContent = Math.round(start + diff * eased);
      if (progress < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  return {
    init, navigateTo, applyTheme, toggleTheme, getTheme,
    showToast, openModal, closeModal, closeAllModals, confirm,
    updateProgress, formatDate, animateCounter, escapeHtml, currentScreen: () => currentScreen,
    setQuizActive, isQuizActive
  };
})();
