/**
 * Storage Module - ローカルストレージ管理
 * 学習履歴・正答率・設定の保存と読み込み
 */
window.Storage = (function () {
  const KEYS = {
    HISTORY: 'quizApp_history',
    UNIT_PROGRESS: 'quizApp_unitProgress',
    UNIT_PROGRESS_META: 'quizApp_unitProgressMeta',
    SETTINGS: 'quizApp_settings',
    CUSTOM_QUESTIONS: 'quizApp_customQuestions',
    WRONG_ANSWERS: 'quizApp_wrongAnswers',
    SRS: 'quizApp_srs',
    FAVORITES: 'quizApp_favorites',
    EXCLUDED: 'quizApp_excluded'
  };

  // エビングハウス忘却曲線に基づく復習間隔（日）
  const DAY_MS = 86400000;
  const SRS_INTERVAL_DAYS = [1, 3, 7, 14, 30];

  let _historyVersion = 0;
  let _unitProgressVersion = 0;
  let _entrySeq = 0;
  let _historyCache = { raw: undefined, version: -1, list: null };
  let _questionIndexCache = { ref: null, len: -1, first: null, last: null, questionToUnit: null, unitCounts: null };
  let _unitStatsCache = {
    rawHistory: undefined,
    rawUnitProgress: undefined,
    rawUnitProgressMeta: undefined,
    historyVersion: -1,
    unitProgressVersion: -1,
    qRef: null,
    qLen: -1,
    qFirst: null,
    qLast: null,
    totalsRef: null,
    totalsSize: -1,
    result: null
  };

  function _getRawStorageItem(key) {
    try {
      return localStorage.getItem(key);
    } catch (e) {
      return null;
    }
  }

  function _invalidateUnitProgressCache() {
    _unitProgressVersion++;
    _unitStatsCache.result = null;
  }

  function _invalidateHistoryCache() {
    _historyVersion++;
    _historyCache.raw = undefined;
    _historyCache.version = -1;
    _historyCache.list = null;
    _invalidateUnitProgressCache();
  }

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
  function _getHistoryInternal() {
    const raw = _getRawStorageItem(KEYS.HISTORY);
    if (_historyCache.list !== null && _historyCache.raw === raw && _historyCache.version === _historyVersion) {
      return _historyCache.list;
    }
    let parsed = [];
    if (raw) {
      try {
        const data = JSON.parse(raw);
        parsed = Array.isArray(data) ? data : [];
      } catch (e) {
        console.error('Storage read error:', e);
        parsed = [];
      }
    }
    _historyCache.raw = raw;
    _historyCache.version = _historyVersion;
    _historyCache.list = parsed;
    return parsed;
  }

  function getHistory() {
    return _getHistoryInternal().slice();
  }

  // --- 永続単元進捗ストア（500件上限で消えない累計進捗） ---
  /**
   * 回答済み問題数と総問題数から完了率（0〜100）を算出する
   * 1問でも回答済みなら 1%〜99%、全問完了時のみ 100% を返す
   */
  function calcCompletionRate(answeredCount, totalQuestions) {
    const answered = Math.max(0, Number(answeredCount) || 0);
    const total = Math.max(0, Number(totalQuestions) || 0);
    if (answered === 0 || total === 0) return 0;
    if (answered >= total) return 100;
    return Math.min(99, Math.max(1, Math.round((answered / total) * 100)));
  }

  function _computeHistoryEntryKeys(history) {
    const list = Array.isArray(history) ? history : [];
    const keys = new Array(list.length);
    const fpCounts = Object.create(null);
    // unshift による先頭挿入でも旧エントリの連番が変わらないよう古い順に走査する
    for (let i = list.length - 1; i >= 0; i--) {
      const entry = list[i];
      if (!entry || typeof entry !== 'object') {
        keys[i] = '';
        continue;
      }
      if (typeof entry.id === 'string' && entry.id.length > 0) {
        keys[i] = 'id:' + entry.id;
        continue;
      }
      // unitId はバックフィル前後で変化するため指紋キーに含めない
      const qKey = entry.questionId != null && entry.questionId !== '' ? String(entry.questionId) : '';
      const base = 'fp:' + (Number(entry.timestamp) || 0) + '|' + (entry.subjectId || '') + '|' + qKey + '|' + (entry.correct ? 1 : 0) + '|' + (entry.type || '');
      const seq = fpCounts[base] || 0;
      fpCounts[base] = seq + 1;
      keys[i] = base + '|' + seq;
    }
    return keys;
  }

  function _sanitizeUnitProgress(raw) {
    const out = {};
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return out;
    const keys = Object.keys(raw);
    for (let i = 0; i < keys.length; i++) {
      const unitId = keys[i];
      if (!unitId) continue;
      const item = raw[unitId];
      if (!item || typeof item !== 'object' || Array.isArray(item)) continue;
      const attempts = Math.max(0, Math.floor(Number(item.attempts) || 0));
      const correct = Math.max(0, Math.min(attempts, Math.floor(Number(item.correct) || 0)));
      const seen = new Set();
      const answeredIds = [];
      if (Array.isArray(item.answeredIds)) {
        for (let j = 0; j < item.answeredIds.length; j++) {
          const rawId = item.answeredIds[j];
          if (rawId === null || rawId === undefined || rawId === '') continue;
          const qid = String(rawId);
          if (!seen.has(qid)) {
            seen.add(qid);
            answeredIds.push(qid);
          }
        }
      }
      out[unitId] = { attempts, correct, answeredIds };
    }
    return out;
  }

  function _sanitizeUnitProgressMeta(raw) {
    const seen = new Set();
    const syncedKeys = [];
    if (raw && typeof raw === 'object' && Array.isArray(raw.syncedKeys)) {
      for (let i = 0; i < raw.syncedKeys.length; i++) {
        const k = raw.syncedKeys[i];
        if (typeof k === 'string' && k.length > 0 && !seen.has(k)) {
          seen.add(k);
          syncedKeys.push(k);
        }
      }
    }
    return { syncedKeys };
  }

  function _applyEntryToUnitProgress(progressMap, entry, unitId) {
    if (!unitId || typeof unitId !== 'string') return;
    if (!Object.prototype.hasOwnProperty.call(progressMap, unitId)) {
      progressMap[unitId] = { attempts: 0, correct: 0, answeredIds: [] };
    }
    const bucket = progressMap[unitId];
    bucket.attempts++;
    if (entry && entry.correct) bucket.correct++;
    const qKey = entry && entry.questionId != null && entry.questionId !== '' ? String(entry.questionId) : '';
    if (qKey && !bucket.answeredIds.includes(qKey)) {
      bucket.answeredIds.push(qKey);
    }
  }

  function _cloneUnitProgressMap(progressMap) {
    const copy = {};
    const keys = Object.keys(progressMap);
    for (let i = 0; i < keys.length; i++) {
      const uid = keys[i];
      const item = progressMap[uid];
      copy[uid] = {
        attempts: item.attempts,
        correct: item.correct,
        answeredIds: item.answeredIds.slice()
      };
    }
    return copy;
  }

  function _readParsedJson(raw) {
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch (e) {
      console.error('Storage read error:', e);
      return null;
    }
  }

  function _ensureUnitProgressSynced(historyOverride) {
    const history = Array.isArray(historyOverride) ? historyOverride : _getHistoryInternal();
    const rawProgress = _getRawStorageItem(KEYS.UNIT_PROGRESS);
    const rawMeta = _getRawStorageItem(KEYS.UNIT_PROGRESS_META);
    const entryKeys = _computeHistoryEntryKeys(history);

    // 初回移行または旧バックアップ取り込み後: quizApp_history の全 unitId 付きエントリを取り込む
    if (rawProgress === null) {
      const progress = {};
      const syncedSet = new Set();
      for (let i = 0; i < history.length; i++) {
        const entry = history[i];
        if (!entry || typeof entry !== 'object') continue;
        const unitId = typeof entry.unitId === 'string' && entry.unitId.length > 0 ? entry.unitId : '';
        if (!unitId) continue;
        _applyEntryToUnitProgress(progress, entry, unitId);
        if (entryKeys[i]) syncedSet.add(entryKeys[i]);
      }
      _set(KEYS.UNIT_PROGRESS, progress);
      _set(KEYS.UNIT_PROGRESS_META, { syncedKeys: Array.from(syncedSet) });
      _invalidateUnitProgressCache();
      return { progress, syncedSet };
    }

    const progress = _sanitizeUnitProgress(_readParsedJson(rawProgress));
    // unitProgress のみ手動設定されている場合は既存履歴の二重カウントを防ぐためメタを補完する
    if (rawMeta === null) {
      const syncedSet = new Set();
      for (let i = 0; i < history.length; i++) {
        const entry = history[i];
        if (!entry || typeof entry !== 'object') continue;
        const unitId = typeof entry.unitId === 'string' && entry.unitId.length > 0 ? entry.unitId : '';
        if (unitId && entryKeys[i]) syncedSet.add(entryKeys[i]);
      }
      _set(KEYS.UNIT_PROGRESS_META, { syncedKeys: Array.from(syncedSet) });
      _invalidateUnitProgressCache();
      return { progress, syncedSet };
    }

    const meta = _sanitizeUnitProgressMeta(_readParsedJson(rawMeta));
    const syncedSet = new Set(meta.syncedKeys);
    let changed = false;
    // 外部からの localStorage 直接更新等で未反映の unitId 付き履歴が増えた場合のみ取り込む
    for (let i = 0; i < history.length; i++) {
      const entry = history[i];
      if (!entry || typeof entry !== 'object') continue;
      const unitId = typeof entry.unitId === 'string' && entry.unitId.length > 0 ? entry.unitId : '';
      const key = entryKeys[i];
      if (!unitId || (key && syncedSet.has(key))) continue;
      _applyEntryToUnitProgress(progress, entry, unitId);
      if (key) syncedSet.add(key);
      changed = true;
    }
    if (changed) {
      _set(KEYS.UNIT_PROGRESS, progress);
      _set(KEYS.UNIT_PROGRESS_META, { syncedKeys: Array.from(syncedSet) });
      _invalidateUnitProgressCache();
    }
    return { progress, syncedSet };
  }

  function getUnitProgress() {
    const state = _ensureUnitProgressSynced();
    return _cloneUnitProgressMap(state.progress);
  }

  function hasHistoryMissingUnitId() {
    const history = _getHistoryInternal();
    for (let i = 0; i < history.length; i++) {
      const entry = history[i];
      if (!entry || typeof entry !== 'object') continue;
      const qKey = entry.questionId != null && entry.questionId !== '' ? String(entry.questionId) : '';
      if (!qKey) continue;
      if (typeof entry.unitId !== 'string' || entry.unitId.length === 0) {
        return true;
      }
    }
    return false;
  }

  function _lookupUnitIdFromMap(mapObj, qKey) {
    if (!mapObj || !qKey) return '';
    if (mapObj instanceof Map) {
      const val = mapObj.get(qKey);
      return typeof val === 'string' && val.length > 0 ? val : '';
    }
    if (Object.prototype.hasOwnProperty.call(mapObj, qKey)) {
      const val = mapObj[qKey];
      return typeof val === 'string' && val.length > 0 ? val : '';
    }
    return '';
  }

  /**
   * 遅延ロード後に旧履歴の欠落 unitId を補完し、永続単元進捗ストアへ反映する
   * @param {Object<string, string>|Map<string, string>} questionToUnitMap
   * @returns {{updatedCount:number, mergedCount:number, updatedUnitIds:string[]}}
   */
  function backfillHistoryUnitIds(questionToUnitMap) {
    if (!questionToUnitMap || typeof questionToUnitMap !== 'object') {
      return { updatedCount: 0, mergedCount: 0, updatedUnitIds: [] };
    }
    const history = getHistory();
    if (history.length === 0) {
      return { updatedCount: 0, mergedCount: 0, updatedUnitIds: [] };
    }
    const state = _ensureUnitProgressSynced(history);
    const entryKeys = _computeHistoryEntryKeys(history);
    const updatedUnitIdSet = new Set();
    let historyChanged = false;
    let progressChanged = false;
    let updatedCount = 0;
    let mergedCount = 0;

    for (let i = 0; i < history.length; i++) {
      const entry = history[i];
      if (!entry || typeof entry !== 'object') continue;
      const qKey = entry.questionId != null && entry.questionId !== '' ? String(entry.questionId) : '';
      let unitId = typeof entry.unitId === 'string' && entry.unitId.length > 0 ? entry.unitId : '';
      if (!unitId && qKey) {
        const mapped = _lookupUnitIdFromMap(questionToUnitMap, qKey);
        if (mapped) {
          history[i] = Object.assign({}, entry, { unitId: mapped });
          unitId = mapped;
          historyChanged = true;
          updatedCount++;
          updatedUnitIdSet.add(mapped);
        }
      }
      const key = entryKeys[i];
      if (unitId && (!key || !state.syncedSet.has(key))) {
        _applyEntryToUnitProgress(state.progress, history[i], unitId);
        if (key) state.syncedSet.add(key);
        progressChanged = true;
        mergedCount++;
        updatedUnitIdSet.add(unitId);
      }
    }

    if (historyChanged) {
      _set(KEYS.HISTORY, history);
    }
    if (progressChanged) {
      _set(KEYS.UNIT_PROGRESS, state.progress);
      _set(KEYS.UNIT_PROGRESS_META, { syncedKeys: Array.from(state.syncedSet) });
    }
    if (historyChanged || progressChanged) {
      _invalidateHistoryCache();
    }
    return {
      updatedCount,
      mergedCount,
      updatedUnitIds: Array.from(updatedUnitIdSet)
    };
  }

  function addHistoryEntry(entry) {
    const history = getHistory();
    // 500件上限で切り捨てる前に既存履歴の単元進捗を永続ストアへ退避しておく
    const state = _ensureUnitProgressSynced(history);
    const ts = Date.now();
    entry.timestamp = ts;
    entry.id = 'h_' + ts + '_' + (++_entrySeq) + '_' + Math.random().toString(36).slice(2, 7);
    history.unshift(entry);
    // 最大500件保持（単元進捗は quizApp_unitProgress に永続保持される）
    if (history.length > 500) history.length = 500;
    const nextKeys = _computeHistoryEntryKeys(history);
    const nextKeySet = new Set(nextKeys.filter(Boolean));
    const trimmedSynced = new Set();
    state.syncedSet.forEach(k => {
      if (nextKeySet.has(k)) trimmedSynced.add(k);
    });
    const unitId = typeof entry.unitId === 'string' && entry.unitId.length > 0 ? entry.unitId : '';
    if (unitId) {
      _applyEntryToUnitProgress(state.progress, entry, unitId);
      trimmedSynced.add('id:' + entry.id);
    }
    _set(KEYS.HISTORY, history);
    _set(KEYS.UNIT_PROGRESS, state.progress);
    _set(KEYS.UNIT_PROGRESS_META, { syncedKeys: Array.from(trimmedSynced) });
    _invalidateHistoryCache();
    return entry;
  }

  function clearHistory() {
    _set(KEYS.HISTORY, []);
    _set(KEYS.UNIT_PROGRESS, {});
    _set(KEYS.UNIT_PROGRESS_META, { syncedKeys: [] });
    _invalidateHistoryCache();
  }

  // --- 正答率 ---
  function getStats(subjectId) {
    const history = _getHistoryInternal();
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
    const history = _getHistoryInternal();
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

  function _getQuestionUnitIndex(questions) {
    const len = questions.length;
    const first = len > 0 ? questions[0] : null;
    const last = len > 0 ? questions[len - 1] : null;
    if (
      _questionIndexCache.questionToUnit !== null &&
      _questionIndexCache.ref === questions &&
      _questionIndexCache.len === len &&
      _questionIndexCache.first === first &&
      _questionIndexCache.last === last
    ) {
      return _questionIndexCache;
    }
    const questionToUnit = Object.create(null);
    const unitCounts = Object.create(null);
    for (let i = 0; i < len; i++) {
      const q = questions[i];
      if (!q || typeof q !== 'object') continue;
      const unitId = q.unitId;
      if (typeof unitId !== 'string' || unitId.length === 0) continue;
      unitCounts[unitId] = (unitCounts[unitId] || 0) + 1;
      if (q.id != null && q.id !== '') {
        questionToUnit[String(q.id)] = unitId;
      }
    }
    _questionIndexCache = { ref: questions, len, first, last, questionToUnit, unitCounts };
    return _questionIndexCache;
  }

  function _cloneUnitStatsMap(stats) {
    const copy = {};
    const keys = Object.keys(stats);
    for (let i = 0; i < keys.length; i++) {
      const k = keys[i];
      const u = stats[k];
      copy[k] = {
        attempts: u.attempts,
        correct: u.correct,
        rate: u.rate,
        answeredQuestions: u.answeredQuestions,
        totalQuestions: u.totalQuestions,
        completionRate: u.completionRate
      };
    }
    return copy;
  }

  /**
   * 単元別の正答率と完了率を集計する（unitId を持たない旧履歴・未ロード教科にも対応）
   * @param {Array<Object>} allQuestions
   * @param {Object<string, number>|Map<string, number>} [unitTotalsMap]
   * @returns {Object<string, {attempts:number, correct:number, rate:number|null, answeredQuestions:number, totalQuestions:number, completionRate:number}>}
   */
  function getUnitStats(allQuestions, unitTotalsMap) {
    const questions = Array.isArray(allQuestions) ? allQuestions : [];
    const rawHistory = _getRawStorageItem(KEYS.HISTORY);
    const rawUnitProgress = _getRawStorageItem(KEYS.UNIT_PROGRESS);
    const rawUnitProgressMeta = _getRawStorageItem(KEYS.UNIT_PROGRESS_META);
    const qLen = questions.length;
    const qFirst = qLen > 0 ? questions[0] : null;
    const qLast = qLen > 0 ? questions[qLen - 1] : null;
    const hasTotals = Boolean(unitTotalsMap && typeof unitTotalsMap === 'object');
    const totalsRef = hasTotals ? unitTotalsMap : null;
    const totalsSize = hasTotals
      ? (unitTotalsMap instanceof Map ? unitTotalsMap.size : Object.keys(unitTotalsMap).length)
      : -1;

    if (
      _unitStatsCache.result !== null &&
      _unitStatsCache.rawHistory === rawHistory &&
      _unitStatsCache.rawUnitProgress === rawUnitProgress &&
      _unitStatsCache.rawUnitProgressMeta === rawUnitProgressMeta &&
      _unitStatsCache.historyVersion === _historyVersion &&
      _unitStatsCache.unitProgressVersion === _unitProgressVersion &&
      _unitStatsCache.qRef === questions &&
      _unitStatsCache.qLen === qLen &&
      _unitStatsCache.qFirst === qFirst &&
      _unitStatsCache.qLast === qLast &&
      _unitStatsCache.totalsRef === totalsRef &&
      _unitStatsCache.totalsSize === totalsSize
    ) {
      return _cloneUnitStatsMap(_unitStatsCache.result);
    }

    const history = _getHistoryInternal();
    const state = _ensureUnitProgressSynced(history);
    const entryKeys = _computeHistoryEntryKeys(history);
    const qIdx = _getQuestionUnitIndex(questions);
    const questionToUnit = qIdx.questionToUnit;
    const loadedUnitCounts = qIdx.unitCounts;
    const stats = {};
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

    // 外部から単元総数マップ（マニフェスト等）が渡された場合は未ロード単元も含めて総問題数を反映する
    if (hasTotals) {
      if (unitTotalsMap instanceof Map) {
        unitTotalsMap.forEach((cnt, uid) => {
          if (typeof uid === 'string' && uid.length > 0) {
            ensureUnit(uid).totalQuestions = Math.max(0, Number(cnt) || 0);
          }
        });
      } else {
        const totalKeys = Object.keys(unitTotalsMap);
        for (let i = 0; i < totalKeys.length; i++) {
          const uid = totalKeys[i];
          if (uid) {
            ensureUnit(uid).totalQuestions = Math.max(0, Number(unitTotalsMap[uid]) || 0);
          }
        }
      }
    }

    const loadedUnits = Object.keys(loadedUnitCounts);
    for (let i = 0; i < loadedUnits.length; i++) {
      const uid = loadedUnits[i];
      const hasExternal = hasTotals && (
        unitTotalsMap instanceof Map
          ? unitTotalsMap.has(uid)
          : Object.prototype.hasOwnProperty.call(unitTotalsMap, uid)
      );
      if (!hasExternal) {
        ensureUnit(uid).totalQuestions += loadedUnitCounts[uid];
      }
    }

    // 永続単元進捗ストアをベースとして反映（500件上限で溢れた履歴も保持）
    const persistedUnits = Object.keys(state.progress);
    for (let i = 0; i < persistedUnits.length; i++) {
      const uid = persistedUnits[i];
      const p = state.progress[uid];
      if (!p) continue;
      const unitStat = ensureUnit(uid);
      unitStat.attempts += p.attempts;
      unitStat.correct += p.correct;
      for (let j = 0; j < p.answeredIds.length; j++) {
        answeredSets[uid].add(p.answeredIds[j]);
      }
    }

    // まだ永続ストアへ未反映の旧履歴（unitId 欠落エントリ等）をロード済み問題索引で補完集計
    for (let i = 0; i < history.length; i++) {
      const entry = history[i];
      if (!entry || typeof entry !== 'object') continue;
      const key = entryKeys[i];
      if (key && state.syncedSet.has(key)) continue;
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
      u.completionRate = calcCompletionRate(answeredCount, u.totalQuestions);
    }

    // 初回移行で localStorage に書き込んだ直後の値をキャッシュキーに保持し、2回目以降を即時ヒットさせる
    _unitStatsCache = {
      rawHistory: _getRawStorageItem(KEYS.HISTORY),
      rawUnitProgress: _getRawStorageItem(KEYS.UNIT_PROGRESS),
      rawUnitProgressMeta: _getRawStorageItem(KEYS.UNIT_PROGRESS_META),
      historyVersion: _historyVersion,
      unitProgressVersion: _unitProgressVersion,
      qRef: questions,
      qLen,
      qFirst,
      qLast,
      totalsRef,
      totalsSize,
      result: stats
    };
    return _cloneUnitStatsMap(stats);
  }

  // --- 間違えた問題 ---
  function getWrongAnswers() {
    return _get(KEYS.WRONG_ANSWERS) || {};
  }

  function addWrongAnswer(questionId, subjectId, now) {
    const ts = (typeof now === 'number' && !isNaN(now)) ? now : Date.now();
    const wrong = getWrongAnswers();
    if (!wrong[questionId]) {
      wrong[questionId] = { count: 0, subjectId: subjectId || '', lastWrong: 0 };
    }
    if (subjectId && !wrong[questionId].subjectId) {
      wrong[questionId].subjectId = subjectId;
    }
    wrong[questionId].count++;
    wrong[questionId].lastWrong = ts;
    _set(KEYS.WRONG_ANSWERS, wrong);
  }

  function removeWrongAnswer(questionId) {
    const wrong = getWrongAnswers();
    delete wrong[questionId];
    _set(KEYS.WRONG_ANSWERS, wrong);
  }

  function getWrongQuestionIds(subjectId) {
    const wrong = getWrongAnswers();
    return Object.keys(wrong).filter(id => !subjectId || (wrong[id] && wrong[id].subjectId === subjectId));
  }

  function _toValidIdSet(validIds) {
    if (validIds instanceof Set) return validIds;
    if (Array.isArray(validIds)) return new Set(validIds);
    if (validIds && typeof validIds === 'object') return new Set(Object.keys(validIds));
    return null;
  }

  function getValidWrongQuestionIds(validIds, subjectId) {
    const ids = getWrongQuestionIds(subjectId);
    const validSet = _toValidIdSet(validIds);
    if (!validSet) return ids;
    return ids.filter(id => validSet.has(id));
  }

  function pruneOrphanWrongAnswers(validIds) {
    const validSet = _toValidIdSet(validIds);
    if (!validSet) return [];

    const removed = [];
    const wrong = getWrongAnswers();
    let wrongChanged = false;
    Object.keys(wrong).forEach(id => {
      if (!validSet.has(id)) {
        delete wrong[id];
        removed.push(id);
        wrongChanged = true;
      }
    });
    if (wrongChanged) _set(KEYS.WRONG_ANSWERS, wrong);

    const srs = _get(KEYS.SRS) || {};
    let srsChanged = false;
    Object.keys(srs).forEach(id => {
      if (!validSet.has(id)) {
        delete srs[id];
        if (!removed.includes(id)) removed.push(id);
        srsChanged = true;
      }
    });
    if (srsChanged) _set(KEYS.SRS, srs);

    return removed;
  }

  // --- SRS（忘却曲線ベース間隔反復） ---
  function _buildSeededSrsEntry(questionId, wrongEntry) {
    const w = wrongEntry && typeof wrongEntry === 'object' ? wrongEntry : {};
    const lastWrongAt = Number(w.lastWrong) || 0;
    const wrongCount = Math.max(1, Number(w.count) || 1);
    return {
      questionId: String(questionId),
      subjectId: w.subjectId || '',
      stage: 0,
      wrongCount: wrongCount,
      lastWrongAt: lastWrongAt,
      lastReviewedAt: lastWrongAt || null,
      nextReviewAt: lastWrongAt > 0 ? lastWrongAt + SRS_INTERVAL_DAYS[0] * DAY_MS : 0,
      streakAfterWrong: 0,
      mastered: false
    };
  }

  function getSrsData() {
    const raw = _get(KEYS.SRS) || {};
    const wrong = getWrongAnswers();
    const merged = {};
    Object.keys(raw).forEach(id => {
      if (raw[id] && typeof raw[id] === 'object') {
        merged[id] = { ...raw[id], questionId: raw[id].questionId || id };
      }
    });
    // 旧 quizApp_wrongAnswers のみを保持しているデータも透過的にSRSへ補完する
    Object.keys(wrong).forEach(id => {
      if (!Object.prototype.hasOwnProperty.call(merged, id) && wrong[id] && typeof wrong[id] === 'object') {
        merged[id] = _buildSeededSrsEntry(id, wrong[id]);
      }
    });
    return merged;
  }

  function getSrsEntry(questionId) {
    if (!questionId) return null;
    const raw = _get(KEYS.SRS) || {};
    if (Object.prototype.hasOwnProperty.call(raw, questionId) && raw[questionId]) {
      return { ...raw[questionId], questionId: raw[questionId].questionId || String(questionId) };
    }
    const wrong = getWrongAnswers();
    if (Object.prototype.hasOwnProperty.call(wrong, questionId) && wrong[questionId]) {
      return _buildSeededSrsEntry(questionId, wrong[questionId]);
    }
    return null;
  }

  function syncLegacyWrongToSrs() {
    const raw = _get(KEYS.SRS) || {};
    const wrong = getWrongAnswers();
    let changed = false;
    Object.keys(wrong).forEach(id => {
      if (!Object.prototype.hasOwnProperty.call(raw, id) && wrong[id] && typeof wrong[id] === 'object') {
        raw[id] = _buildSeededSrsEntry(id, wrong[id]);
        changed = true;
      }
    });
    if (changed) _set(KEYS.SRS, raw);
    return raw;
  }

  function recordSrsResult(questionId, subjectId, isCorrect, now) {
    if (!questionId) return null;
    const ts = (typeof now === 'number' && !isNaN(now)) ? now : Date.now();
    const srs = _get(KEYS.SRS) || {};
    const wrong = getWrongAnswers();
    let prev = null;
    if (Object.prototype.hasOwnProperty.call(srs, questionId) && srs[questionId]) {
      prev = srs[questionId];
    } else if (Object.prototype.hasOwnProperty.call(wrong, questionId) && wrong[questionId]) {
      prev = _buildSeededSrsEntry(questionId, wrong[questionId]);
    }

    if (!isCorrect) {
      const nextEntry = {
        questionId: String(questionId),
        subjectId: subjectId || (prev && prev.subjectId) || '',
        stage: 0,
        wrongCount: (prev ? Number(prev.wrongCount) || 0 : 0) + 1,
        lastWrongAt: ts,
        lastReviewedAt: ts,
        nextReviewAt: ts + SRS_INTERVAL_DAYS[0] * DAY_MS,
        streakAfterWrong: 0,
        mastered: false
      };
      srs[questionId] = nextEntry;
      _set(KEYS.SRS, srs);
      return { ...nextEntry };
    }

    // 未追跡かつ誤答履歴のない問題の初回正解はSRSへ登録しない
    if (!prev) return null;

    const currentStage = Math.max(0, Number(prev.stage) || 0);
    const nextStreak = (Number(prev.streakAfterWrong) || 0) + 1;
    if (prev.mastered) {
      const keptEntry = {
        ...prev,
        questionId: String(questionId),
        subjectId: subjectId || prev.subjectId || '',
        lastReviewedAt: ts,
        streakAfterWrong: nextStreak,
        mastered: true,
        nextReviewAt: null
      };
      srs[questionId] = keptEntry;
      _set(KEYS.SRS, srs);
      return { ...keptEntry };
    }

    const nextStage = currentStage + 1;
    const isMastered = nextStage >= SRS_INTERVAL_DAYS.length;
    const updatedEntry = {
      questionId: String(questionId),
      subjectId: subjectId || prev.subjectId || '',
      stage: isMastered ? SRS_INTERVAL_DAYS.length : nextStage,
      wrongCount: Math.max(1, Number(prev.wrongCount) || 1),
      lastWrongAt: Number(prev.lastWrongAt) || 0,
      lastReviewedAt: ts,
      nextReviewAt: isMastered ? null : ts + SRS_INTERVAL_DAYS[nextStage] * DAY_MS,
      streakAfterWrong: nextStreak,
      mastered: isMastered
    };
    if (isMastered) updatedEntry.masteredAt = ts;
    srs[questionId] = updatedEntry;
    _set(KEYS.SRS, srs);
    return { ...updatedEntry };
  }

  function removeSrsEntry(questionId) {
    if (!questionId) return false;
    const srs = _get(KEYS.SRS) || {};
    if (!Object.prototype.hasOwnProperty.call(srs, questionId)) return false;
    delete srs[questionId];
    _set(KEYS.SRS, srs);
    return true;
  }

  function getDueSrsEntries(now, subjectId) {
    const ts = (typeof now === 'number' && !isNaN(now)) ? now : Date.now();
    const srs = getSrsData();
    const due = [];
    Object.keys(srs).forEach(id => {
      const entry = srs[id];
      if (!entry || entry.mastered) return;
      if (entry.nextReviewAt === null || entry.nextReviewAt === undefined) return;
      const dueAt = Number(entry.nextReviewAt);
      if (isNaN(dueAt)) return;
      if (subjectId && entry.subjectId !== subjectId) return;
      if (ts >= dueAt) {
        due.push({ ...entry, questionId: entry.questionId || id });
      }
    });
    due.sort((a, b) => {
      const diff = Number(a.nextReviewAt) - Number(b.nextReviewAt);
      if (diff !== 0) return diff;
      return (Number(b.wrongCount) || 0) - (Number(a.wrongCount) || 0);
    });
    return due;
  }

  function getDueSrsQuestionIds(now, subjectId) {
    return getDueSrsEntries(now, subjectId).map(e => e.questionId);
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

  // --- お気に入り・出題除外（{ [questionId]: timestampMs }） ---
  function _sanitizeFlagMap(raw) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return {};
    const out = {};
    const keys = Object.keys(raw);
    for (let i = 0; i < keys.length; i++) {
      const id = keys[i];
      if (!id) continue;
      const val = raw[id];
      if (val === false || val === null || val === undefined) continue;
      const num = Number(val);
      out[id] = (typeof val === 'number' && !isNaN(val) && isFinite(val))
        ? val
        : (!isNaN(num) && isFinite(num) && num > 0 ? num : Date.now());
    }
    return out;
  }

  function _getFlagMap(key) {
    return _sanitizeFlagMap(_get(key));
  }

  function _getFlagIds(key) {
    return Object.keys(_getFlagMap(key));
  }

  function _isFlagged(key, questionId) {
    if (questionId === null || questionId === undefined || questionId === '') return false;
    const map = _getFlagMap(key);
    return Object.prototype.hasOwnProperty.call(map, String(questionId));
  }

  function _setFlag(key, questionId, active, now) {
    if (questionId === null || questionId === undefined || questionId === '') return false;
    const id = String(questionId);
    const map = _getFlagMap(key);
    const nextState = Boolean(active);
    if (nextState) {
      const ts = (typeof now === 'number' && !isNaN(now) && isFinite(now)) ? now : Date.now();
      map[id] = ts;
    } else {
      delete map[id];
    }
    _set(key, map);
    return nextState;
  }

  function _toggleFlag(key, questionId, now) {
    if (questionId === null || questionId === undefined || questionId === '') return false;
    const nextState = !_isFlagged(key, questionId);
    return _setFlag(key, questionId, nextState, now);
  }

  function getFavorites() { return _getFlagMap(KEYS.FAVORITES); }
  function getFavoriteIds() { return _getFlagIds(KEYS.FAVORITES); }
  function isFavorite(questionId) { return _isFlagged(KEYS.FAVORITES, questionId); }
  function setFavorite(questionId, active, now) { return _setFlag(KEYS.FAVORITES, questionId, active, now); }
  function toggleFavorite(questionId, now) { return _toggleFlag(KEYS.FAVORITES, questionId, now); }

  function getExcluded() { return _getFlagMap(KEYS.EXCLUDED); }
  function getExcludedIds() { return _getFlagIds(KEYS.EXCLUDED); }
  function isExcluded(questionId) { return _isFlagged(KEYS.EXCLUDED, questionId); }
  function setExcluded(questionId, active, now) { return _setFlag(KEYS.EXCLUDED, questionId, active, now); }
  function toggleExcluded(questionId, now) { return _toggleFlag(KEYS.EXCLUDED, questionId, now); }

  // --- データ管理 ---
  function exportData() {
    return {
      history: getHistory(),
      unitProgress: getUnitProgress(),
      settings: getSettings(),
      customQuestions: getCustomQuestions(),
      wrongAnswers: getWrongAnswers(),
      srs: getSrsData(),
      favorites: getFavorites(),
      excluded: getExcluded(),
      exportDate: new Date().toISOString()
    };
  }

  function importData(data) {
    if (!data || typeof data !== 'object') return false;
    const hasHistory = Array.isArray(data.history);
    const hasUnitProgress = Boolean(
      data.unitProgress && typeof data.unitProgress === 'object' && !Array.isArray(data.unitProgress)
    );
    if (hasHistory) {
      _set(KEYS.HISTORY, data.history);
    }
    if (hasUnitProgress) {
      const sanitized = _sanitizeUnitProgress(data.unitProgress);
      const refHistory = hasHistory ? data.history : _getHistoryInternal();
      const refKeys = _computeHistoryEntryKeys(refHistory);
      const syncedSet = new Set();
      for (let i = 0; i < refHistory.length; i++) {
        const entry = refHistory[i];
        if (!entry || typeof entry !== 'object') continue;
        const unitId = typeof entry.unitId === 'string' && entry.unitId.length > 0 ? entry.unitId : '';
        if (unitId && refKeys[i]) syncedSet.add(refKeys[i]);
      }
      _set(KEYS.UNIT_PROGRESS, sanitized);
      _set(KEYS.UNIT_PROGRESS_META, { syncedKeys: Array.from(syncedSet) });
      _invalidateHistoryCache();
    } else if (hasHistory) {
      // 旧バックアップJSON（unitProgress無し）取り込み時は既存進捗を破棄して履歴から再構築する
      try {
        localStorage.removeItem(KEYS.UNIT_PROGRESS);
        localStorage.removeItem(KEYS.UNIT_PROGRESS_META);
      } catch (e) {}
      _invalidateHistoryCache();
      _ensureUnitProgressSynced(data.history);
    }
    if (data.settings) _set(KEYS.SETTINGS, data.settings);
    if (data.customQuestions) _set(KEYS.CUSTOM_QUESTIONS, data.customQuestions);
    if (data.wrongAnswers) _set(KEYS.WRONG_ANSWERS, data.wrongAnswers);
    if (data.srs) _set(KEYS.SRS, data.srs);
    if (data.favorites && typeof data.favorites === 'object' && !Array.isArray(data.favorites)) {
      _set(KEYS.FAVORITES, _sanitizeFlagMap(data.favorites));
    }
    if (data.excluded && typeof data.excluded === 'object' && !Array.isArray(data.excluded)) {
      _set(KEYS.EXCLUDED, _sanitizeFlagMap(data.excluded));
    }
    return true;
  }

  function clearAllData() {
    Object.values(KEYS).forEach(key => localStorage.removeItem(key));
    _invalidateHistoryCache();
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
    SRS_INTERVAL_DAYS,
    getHistory, addHistoryEntry, clearHistory,
    getUnitProgress, hasHistoryMissingUnitId, backfillHistoryUnitIds, calcCompletionRate,
    getStats, getSubjectStats, getUnitStats,
    getWrongAnswers, addWrongAnswer, removeWrongAnswer, getWrongQuestionIds,
    getValidWrongQuestionIds, pruneOrphanWrongAnswers,
    getSrsData, getSrsEntry, syncLegacyWrongToSrs, recordSrsResult, removeSrsEntry,
    getDueSrsEntries, getDueSrsQuestionIds,
    getFavorites, getFavoriteIds, isFavorite, toggleFavorite, setFavorite,
    getExcluded, getExcludedIds, isExcluded, toggleExcluded, setExcluded,
    getSettings, saveSettings,
    getCustomQuestions, addCustomQuestions, deleteCustomQuestion, clearCustomQuestions,
    exportData, importData, clearAllData, getStorageUsage
  };
})();
