/**
 * UI Module - 画面遷移・テーマ・通知・モーダル・フォーカス制御
 */
window.UI = (function () {
  let currentScreen = 'home';
  const screens = ['home', 'subjects', 'reference', 'quiz', 'results', 'settings'];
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
      if (navQuiz.style) {
        if (navQuiz.style.display === 'none') navQuiz.style.display = '';
        if (navQuiz.style.opacity === '0') navQuiz.style.opacity = '';
        if (navQuiz.style.visibility === 'hidden') navQuiz.style.visibility = '';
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
  let navOutTimer = null;
  let navCleanupTimer = null;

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

    // 進行中の遷移タイマーを解除し、連打・途中切替時の取りこぼしを防ぐ
    if (navOutTimer) {
      clearTimeout(navOutTimer);
      navOutTimer = null;
    }
    if (navCleanupTimer) {
      clearTimeout(navCleanupTimer);
      navCleanupTimer = null;
    }
    if (typeof document.querySelectorAll === 'function') {
      document.querySelectorAll('.screen.fade-out, .screen.fade-in').forEach(el => {
        if (el !== current && el !== next && el.classList) {
          el.classList.remove('active', 'fade-out', 'fade-in');
          if (typeof el.setAttribute === 'function') {
            el.setAttribute('hidden', '');
            el.setAttribute('aria-hidden', 'true');
          }
        }
      });
    }

    const reducedMotion = prefersReducedMotion();
    const fadeOutMs = reducedMotion ? 0 : 120;
    const fadeInMs = reducedMotion ? 120 : 200;
    const hasTransition = Boolean(current && current !== next);

    const activateNext = () => {
      if (typeof window.scrollTo === 'function' && hasTransition) {
        window.scrollTo({ top: 0, behavior: 'auto' });
      }

      const activeEl = typeof document !== 'undefined' ? document.activeElement : null;
      const hasActiveModal = typeof document.querySelector === 'function' && Boolean(document.querySelector('.modal.active'));
      const mainEl = typeof document.getElementById === 'function' ? document.getElementById('main-content') : null;
      const shouldMoveFocus = hasTransition && !hasActiveModal && (
        !activeEl ||
        activeEl === document.body ||
        (current && typeof current.contains === 'function' && current.contains(activeEl)) ||
        (activeEl && activeEl.closest && Boolean(activeEl.closest('.bottom-nav')))
      );

      if (next.classList) {
        next.classList.remove('fade-out');
        if (typeof next.removeAttribute === 'function') {
          next.removeAttribute('hidden');
          next.removeAttribute('aria-hidden');
        }
        next.classList.add('active');
        if (hasTransition) {
          next.classList.add('fade-in');
        }
      }

      if (current && current !== next && current.classList) {
        current.classList.remove('active', 'fade-out', 'fade-in');
      }

      // aria-hidden付与前に退場画面内のフォーカスをmainへ移動しa11y警告を防ぐ
      if (shouldMoveFocus && mainEl && typeof mainEl.focus === 'function') {
        mainEl.focus({ preventScroll: true });
      }

      if (current && current !== next && typeof current.setAttribute === 'function') {
        current.setAttribute('hidden', '');
        current.setAttribute('aria-hidden', 'true');
      }

      if (options && typeof options.onEnter === 'function') {
        options.onEnter();
      }

      if (hasTransition && next.classList) {
        navCleanupTimer = setTimeout(() => {
          navCleanupTimer = null;
          next.classList.remove('fade-in');
        }, fadeInMs + 20);
      }
    };

    currentScreen = screenId;
    updateNavActive(screenId);
    updateFooterVisibility(screenId);
    syncQuizTabVisibility();

    if (hasTransition && fadeOutMs > 0) {
      if (current.classList) {
        current.classList.remove('fade-in');
        current.classList.add('fade-out');
      }
      navOutTimer = setTimeout(() => {
        navOutTimer = null;
        activateNext();
      }, fadeOutMs);
    } else {
      activateNext();
    }
  }

  function setupNavigation() {
    document.querySelectorAll('[data-nav]').forEach(el => {
      if (el._navBound) return;
      el._navBound = true;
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
      const nextModeLabel = isDark ? 'ライトモード（Light）へ切り替え' : 'ダークモード（Dark）へ切り替え';
      if (typeof headerBtn.setAttribute === 'function') {
        headerBtn.setAttribute('aria-pressed', String(isDark));
        headerBtn.setAttribute('aria-label', nextModeLabel);
        headerBtn.setAttribute('title', nextModeLabel);
      }
      if (typeof headerBtn.querySelector === 'function') {
        const icon = headerBtn.querySelector('.theme-toggle-icon');
        const txt = headerBtn.querySelector('.theme-toggle-text');
        if (icon) {
          const iconName = isDark ? 'sun' : 'moon';
          const fallbackSvg = isDark
            ? '<svg class="ui-icon" data-icon="sun" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>'
            : '<svg class="ui-icon" data-icon="moon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
          icon.innerHTML = (typeof window !== 'undefined' && window.Icons && typeof window.Icons.svg === 'function')
            ? window.Icons.svg(iconName)
            : fallbackSvg;
        }
        if (txt) txt.textContent = isDark ? 'Light' : 'Dark';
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
    const resolvedTheme = theme === 'light' ? 'light' : 'dark';
    const root = document.documentElement;
    if (root && root.classList && typeof window.requestAnimationFrame === 'function') {
      root.classList.add('theme-switching');
      root.setAttribute('data-theme', resolvedTheme);
      void root.offsetHeight;
      window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => root.classList.remove('theme-switching'));
      });
    } else if (root) {
      root.setAttribute('data-theme', resolvedTheme);
    }
    const settings = window.Storage.getSettings();
    settings.theme = resolvedTheme;
    window.Storage.saveSettings(settings);
    syncThemeControls(resolvedTheme);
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
    const baseDuration = duration || (type === 'error' ? 4200 : 3000);
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = 'toast toast-' + type;
    toast.setAttribute('role', type === 'error' ? 'alert' : 'status');
    const toastIconNames = { success: 'check-circle', error: 'x-circle', info: 'info', warning: 'alert' };
    const toastIconName = toastIconNames[type] || 'info';
    const toastIconHtml = (typeof window !== 'undefined' && window.Icons && typeof window.Icons.svg === 'function')
      ? window.Icons.svg(toastIconName)
      : '';
    toast.innerHTML = '<span class="toast-icon" aria-hidden="true">' + toastIconHtml + '</span><span class="toast-message">' + escapeHtml(message) + '</span>';

    let dismissTimer = null;
    let removeTimer = null;
    let dismissed = false;
    let startedAt = Date.now();
    let remaining = baseDuration;

    const removeToastEl = () => {
      if (typeof toast.remove === 'function') {
        toast.remove();
      } else if (toast.parentNode && typeof toast.parentNode.removeChild === 'function') {
        toast.parentNode.removeChild(toast);
      }
    };

    const dismiss = () => {
      if (dismissed) return;
      dismissed = true;
      if (dismissTimer) {
        clearTimeout(dismissTimer);
        dismissTimer = null;
      }
      if (toast.classList) {
        toast.classList.remove('show');
        toast.classList.add('hide');
      }
      const hideDelay = prefersReducedMotion() ? 160 : 220;
      removeTimer = setTimeout(removeToastEl, hideDelay);
    };

    const scheduleDismiss = (ms) => {
      if (dismissed) return;
      if (dismissTimer) clearTimeout(dismissTimer);
      startedAt = Date.now();
      remaining = ms;
      dismissTimer = setTimeout(dismiss, ms);
    };

    const pauseDismiss = () => {
      if (dismissed || !dismissTimer) return;
      clearTimeout(dismissTimer);
      dismissTimer = null;
      remaining = Math.max(1200, remaining - (Date.now() - startedAt));
    };

    const resumeDismiss = () => {
      if (dismissed || dismissTimer) return;
      scheduleDismiss(remaining);
    };

    toast._dismissToast = dismiss;
    if (typeof toast.addEventListener === 'function') {
      toast.addEventListener('mouseenter', pauseDismiss);
      toast.addEventListener('mouseleave', resumeDismiss);
      toast.addEventListener('focusin', pauseDismiss);
      toast.addEventListener('focusout', resumeDismiss);
    }

    // 過剰なトースト積み上がりを防ぐため、古い通知を順次退場させる
    if (container.children && container.children.length >= 4) {
      const oldest = container.children[0];
      if (oldest && typeof oldest._dismissToast === 'function') {
        oldest._dismissToast();
      }
    }

    container.appendChild(toast);
    if (typeof toast.offsetWidth !== 'undefined') {
      void toast.offsetWidth;
    }

    const showFn = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : (cb) => setTimeout(cb, 0);
    showFn(() => {
      if (!dismissed && toast.classList) {
        toast.classList.add('show');
      }
    });
    scheduleDismiss(baseDuration);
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
    if (typeof modal.removeAttribute === 'function') {
      modal.removeAttribute('aria-hidden');
    }
    modal.classList.add('active');
    if (document.body && document.body.classList) {
      document.body.classList.add('modal-open');
    }

    const focusTarget = () => {
      if (!modal.classList.contains('active')) return;
      const focusables = getFocusableElements(modal);
      const cancelBtn = modalId === 'modal-confirm' && typeof modal.querySelector === 'function'
        ? modal.querySelector('.btn-confirm-cancel')
        : null;
      const target = (cancelBtn && focusables.includes(cancelBtn))
        ? cancelBtn
        : (focusables[0] || (typeof modal.querySelector === 'function' ? modal.querySelector('.modal-content') : null));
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

  // モーダル閉鎖時にフォーカスをトリガー要素または main へ安全に戻す
  function restoreFocusFromModal(opener, shouldEvacuateFocus) {
    if (opener && typeof opener.focus === 'function' && (!document.contains || document.contains(opener))) {
      opener.focus({ preventScroll: true });
      return;
    }
    if (!shouldEvacuateFocus) return;
    const mainEl = typeof document.getElementById === 'function' ? document.getElementById('main-content') : null;
    if (mainEl && typeof mainEl.focus === 'function') {
      mainEl.focus({ preventScroll: true });
    } else if (typeof document !== 'undefined' && document.activeElement && typeof document.activeElement.blur === 'function') {
      document.activeElement.blur();
    }
  }

  function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    const idx = modalOpenerStack.map(x => x.modalId).lastIndexOf(modalId);
    let opener = null;
    if (idx !== -1) {
      [{ opener }] = modalOpenerStack.splice(idx, 1);
    }

    // visibility:hidden / aria-hidden 適用前にフォーカスをモーダル外へ戻す
    const activeEl = typeof document !== 'undefined' ? document.activeElement : null;
    const focusInsideModal = Boolean(activeEl && typeof modal.contains === 'function' && modal.contains(activeEl));
    restoreFocusFromModal(opener, focusInsideModal);

    modal.classList.remove('active');
    if (typeof modal.setAttribute === 'function') {
      modal.setAttribute('aria-hidden', 'true');
    }
    const remaining = typeof document.querySelectorAll === 'function' ? document.querySelectorAll('.modal.active') : [];
    if (!remaining || remaining.length === 0) {
      if (document.body && document.body.classList) {
        document.body.classList.remove('modal-open');
      }
    }
  }

  function closeAllModals() {
    const activeModals = typeof document.querySelectorAll === 'function'
      ? Array.from(document.querySelectorAll('.modal.active'))
      : [];
    const rootEntry = modalOpenerStack.length > 0 ? modalOpenerStack[0] : null;
    modalOpenerStack.length = 0;

    const activeEl = typeof document !== 'undefined' ? document.activeElement : null;
    const focusInsideAnyModal = Boolean(
      activeEl && activeModals.some(m => typeof m.contains === 'function' && m.contains(activeEl))
    );
    restoreFocusFromModal(rootEntry ? rootEntry.opener : null, focusInsideAnyModal);

    activeModals.forEach(m => {
      m.classList.remove('active');
      if (typeof m.setAttribute === 'function') {
        m.setAttribute('aria-hidden', 'true');
      }
    });
    if (document.body && document.body.classList) {
      document.body.classList.remove('modal-open');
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
    const safeTotal = Number(total) > 0 ? Number(total) : 0;
    const safeCurrent = Math.max(0, Number(current) || 0);
    const ratio = safeTotal > 0 ? Math.min(1, safeCurrent / safeTotal) : 0;
    const pct = Math.round(ratio * 100);
    if (bar && bar.style) {
      if (typeof bar.style.setProperty === 'function') {
        bar.style.setProperty('--progress', String(ratio));
      }
      bar.style.transform = 'scaleX(' + ratio + ')';
    }
    const progressWrap = typeof document.querySelector === 'function' ? document.querySelector('.quiz-progress') : null;
    if (progressWrap && typeof progressWrap.setAttribute === 'function') {
      progressWrap.setAttribute('aria-valuenow', String(pct));
    }
    if (text) text.textContent = safeCurrent + ' / ' + safeTotal;
  }

  // --- ユーティリティ ---
  function formatDate(timestamp) {
    const d = new Date(timestamp);
    return d.getFullYear() + '/' + String(d.getMonth() + 1).padStart(2, '0') + '/' + String(d.getDate()).padStart(2, '0') + ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
  }

  function animateCounter(element, target, duration) {
    if (!element) return;
    if (element._counterRafId && typeof cancelAnimationFrame === 'function') {
      cancelAnimationFrame(element._counterRafId);
      element._counterRafId = null;
    }
    const numTarget = Number.isFinite(Number(target)) ? Number(target) : 0;
    if (prefersReducedMotion() || typeof requestAnimationFrame !== 'function') {
      element.textContent = numTarget;
      return;
    }
    duration = duration || 600;
    const start = parseInt(element.textContent, 10) || 0;
    if (start === numTarget) {
      element.textContent = numTarget;
      return;
    }
    const diff = numTarget - start;
    const now = () => (typeof performance !== 'undefined' && typeof performance.now === 'function')
      ? performance.now()
      : Date.now();
    const startTime = now();
    function step(currentTime) {
      const elapsed = Math.max(0, (currentTime || now()) - startTime);
      const progress = Math.min(elapsed / duration, 1);
      // --ease-out に揃えた強めの減速イージング
      const eased = 1 - Math.pow(1 - progress, 4);
      element.textContent = Math.round(start + diff * eased);
      if (progress < 1) {
        element._counterRafId = requestAnimationFrame(step);
      } else {
        element._counterRafId = null;
      }
    }
    element._counterRafId = requestAnimationFrame(step);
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
