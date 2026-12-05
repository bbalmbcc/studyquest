/**
 * Storage Module - ローカルストレージ管理
 * 学習履歴・正答率・設定の保存と読み込み
 */
window.Storage = (function () {
  const KEYS = {
    HISTORY: 'quizApp_history',
    SETTINGS: 'quizApp_settings',
    CUSTOM_QUESTIONS: 'quizApp_customQuestions',
    WRONG_ANSWERS: 'quizApp_wrongAnswers'
  };

  function _get(key) {
    try {
      const data = localStorage.getItem(key);
      return data ? JSON.parse(data) : null;
    } catch (e) {
      console.error('Storage read error:', e);
      return null;
    }
  }

  function _set(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (e) {
      console.error('Storage write error:', e);
      return false;
    }
  }

  // --- 学習履歴 ---
  function getHistory() {
    return _get(KEYS.HISTORY) || [];
  }

  function addHistoryEntry(entry) {
    const history = getHistory();
    entry.timestamp = Date.now();
    entry.id = 'h_' + Date.now() + '_' + Math.random().toString(36).substr(2, 5);
    history.unshift(entry);
    // 最大500件保持
    if (history.length > 500) history.length = 500;
    _set(KEYS.HISTORY, history);
    return entry;
  }

  function clearHistory() {
    _set(KEYS.HISTORY, []);
  }

  // --- 正答率 ---
  function getStats(subjectId) {
    const history = getHistory();
    const filtered = subjectId
      ? history.filter(h => h.subjectId === subjectId)
      : history;
    if (filtered.length === 0) return { total: 0, correct: 0, rate: 0 };
    const correct = filtered.filter(h => h.correct).length;
    return {
      total: filtered.length,
      correct: correct,
      rate: Math.round((correct / filtered.length) * 100)
    };
  }

  function getSubjectStats() {
    const history = getHistory();
    const stats = {};
    // 各教科の現在連続正解数・最高連続正解数を算出するための内部状態（historyはunshiftにより先頭が最新）
    const tracker = {};

    history.forEach(h => {
      if (!h || !h.subjectId) return;
      const sid = h.subjectId;
      if (!stats[sid]) {
        stats[sid] = { total: 0, correct: 0, rate: 0, streak: 0, maxStreak: 0 };
        tracker[sid] = { streakClosed: false, running: 0 };
      }
      const st = stats[sid];
      const tr = tracker[sid];
      st.total++;
      if (h.correct) {
        st.correct++;
        // 先頭（最新）から最初の誤答までの連続正解数をカウント
        if (!tr.streakClosed) st.streak++;
        tr.running++;
        if (tr.running > st.maxStreak) st.maxStreak = tr.running;
      } else {
        tr.streakClosed = true;
        tr.running = 0;
      }
    });

    Object.keys(stats).forEach(key => {
      stats[key].rate = stats[key].total > 0
        ? Math.round((stats[key].correct / stats[key].total) * 100) : 0;
    });
    return stats;
  }

  /**
   * 単元別の正答率と完了率を集計する（unitId を持たない旧履歴にも対応）
   * @param {Array<Object>} allQuestions
   * @returns {Object<string, {attempts:number, correct:number, rate:number|null, answeredQuestions:number, totalQuestions:number, completionRate:number}>}
   */
  function getUnitStats(allQuestions) {
    const questions = Array.isArray(allQuestions) ? allQuestions : [];
    const history = getHistory();
    const stats = {};
    const questionToUnit = Object.create(null);
    const answeredSets = Object.create(null);

    function ensureUnit(unitId) {
      if (!Object.prototype.hasOwnProperty.call(stats, unitId)) {
        stats[unitId] = {
          attempts: 0,
          correct: 0,
          rate: null,
          answeredQuestions: 0,
          totalQuestions: 0,
          completionRate: 0
        };
        answeredSets[unitId] = new Set();
      }
      return stats[unitId];
    }

    for (let i = 0; i < questions.length; i++) {
      const q = questions[i];
      if (!q || typeof q !== 'object') continue;
      const unitId = q.unitId;
      if (typeof unitId !== 'string' || unitId.length === 0) continue;
      ensureUnit(unitId).totalQuestions++;
      if (q.id != null && q.id !== '') {
        questionToUnit[String(q.id)] = unitId;
      }
    }

    for (let i = 0; i < history.length; i++) {
      const entry = history[i];
      if (!entry || typeof entry !== 'object') continue;
      const qKey = entry.questionId != null && entry.questionId !== '' ? String(entry.questionId) : '';
      const mappedUnitId = qKey && Object.prototype.hasOwnProperty.call(questionToUnit, qKey)
        ? questionToUnit[qKey]
        : '';
      const fallbackUnitId = typeof entry.unitId === 'string' && entry.unitId.length > 0 ? entry.unitId : '';
      const unitId = mappedUnitId || fallbackUnitId;
      if (!unitId) continue;

      const unitStat = ensureUnit(unitId);
      unitStat.attempts++;
      if (entry.correct) unitStat.correct++;
      if (qKey) answeredSets[unitId].add(qKey);
    }

    const unitIds = Object.keys(stats);
    for (let i = 0; i < unitIds.length; i++) {
      const uid = unitIds[i];
      const u = stats[uid];
      const answeredCount = answeredSets[uid].size;
      u.answeredQuestions = answeredCount;
      u.rate = u.attempts > 0 ? Math.round((u.correct / u.attempts) * 100) : null;
      u.completionRate = u.totalQuestions > 0
        ? Math.min(100, Math.round((answeredCount / u.totalQuestions) * 100))
        : 0;
    }

    return stats;
  }

  // --- 間違えた問題 ---
  function getWrongAnswers() {
    return _get(KEYS.WRONG_ANSWERS) || {};
  }

  function addWrongAnswer(questionId, subjectId) {
    const wrong = getWrongAnswers();
    if (!wrong[questionId]) {
      wrong[questionId] = { count: 0, subjectId: subjectId, lastWrong: 0 };
    }
    wrong[questionId].count++;
    wrong[questionId].lastWrong = Date.now();
    _set(KEYS.WRONG_ANSWERS, wrong);
  }

  function removeWrongAnswer(questionId) {
    const wrong = getWrongAnswers();
    delete wrong[questionId];
    _set(KEYS.WRONG_ANSWERS, wrong);
  }

  function getWrongQuestionIds(subjectId) {
    const wrong = getWrongAnswers();
    return Object.keys(wrong).filter(id => !subjectId || wrong[id].subjectId === subjectId);
  }

  // --- 設定 ---
  function getSettings() {
    return _get(KEYS.SETTINGS) || {
      theme: 'dark',
      questionCount: 10,
      showExplanation: true,
      fontSize: 'medium'
    };
  }

  function saveSettings(settings) {
    _set(KEYS.SETTINGS, settings);
  }

  // --- カスタム問題 ---
  function getCustomQuestions() {
    return _get(KEYS.CUSTOM_QUESTIONS) || [];
  }

  function addCustomQuestions(questions) {
    const existing = getCustomQuestions();
    const combined = existing.concat(questions);
    _set(KEYS.CUSTOM_QUESTIONS, combined);
    return combined;
  }

  function deleteCustomQuestion(questionId) {
    const questions = getCustomQuestions();
    const filtered = questions.filter(q => q.id !== questionId);
    _set(KEYS.CUSTOM_QUESTIONS, filtered);
    return filtered;
  }

  function clearCustomQuestions() {
    _set(KEYS.CUSTOM_QUESTIONS, []);
  }

  // --- データ管理 ---
  function exportData() {
    return {
      history: getHistory(),
      settings: getSettings(),
      customQuestions: getCustomQuestions(),
      wrongAnswers: getWrongAnswers(),
      exportDate: new Date().toISOString()
    };
  }

  function importData(data) {
    if (data.history) _set(KEYS.HISTORY, data.history);
    if (data.settings) _set(KEYS.SETTINGS, data.settings);
    if (data.customQuestions) _set(KEYS.CUSTOM_QUESTIONS, data.customQuestions);
    if (data.wrongAnswers) _set(KEYS.WRONG_ANSWERS, data.wrongAnswers);
    return true;
  }

  function clearAllData() {
    Object.values(KEYS).forEach(key => localStorage.removeItem(key));
  }

  function getStorageUsage() {
    let total = 0;
    Object.values(KEYS).forEach(key => {
      const item = localStorage.getItem(key);
      if (item) total += item.length * 2; // UTF-16
    });
    return { bytes: total, formatted: (total / 1024).toFixed(1) + ' KB' };
  }

  return {
    getHistory, addHistoryEntry, clearHistory,
    getStats, getSubjectStats, getUnitStats,
    getWrongAnswers, addWrongAnswer, removeWrongAnswer, getWrongQuestionIds,
    getSettings, saveSettings,
    getCustomQuestions, addCustomQuestions, deleteCustomQuestion, clearCustomQuestions,
    exportData, importData, clearAllData, getStorageUsage
  };
})();
