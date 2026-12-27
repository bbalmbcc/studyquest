/**
 * Manabits（マナビッツ） - メインアプリケーション
 */
window.App = (function () {
  const FEATURE_FLAGS = Object.freeze({
    enableFirebaseSync: false
  });
  let subjects = [];
  let allQuestions = [];
  let manifestData = null;
  let manifestMode = false;
  let allSubjectsLoaded = false;
  const loadedSubjects = new Set();
  const inFlightSubjectLoads = new Map();
  let questionsBySubject = new Map();
  let questionById = new Map();
  let validQuestionIdSet = new Set();
  let customQuestionIds = new Set();
  let effectiveUnitTotalsMap = null;
  let legacyHistoryBackfillPromise = null;
  let qlistGroupRenderCache = new Map();
  let currentQuiz = { questions: [], currentIndex: 0, answers: [], subjectId: '', config: {} };
  const ALL_QUIZ_TYPES = ['選択', '記述', '○×'];
  let quizTypeFilters = new Set(ALL_QUIZ_TYPES);
  let isAllQuizTypesMode = true;
  let difficultyFilter = 'all';
  let quizDirectionFilter = 'random';
  let selectedSubjectId = '';
  let questionEditMode = false;
  let setupFavoritesOnly = false;
  let qlistFilterMode = 'all';
  let qlistUnitFilter = 'all';
  let qlistCollapsedUnits = new Set();
  let qlistCurrentLimit = 200;
  let qlistVisibleUnitIds = [];
  const QLIST_OTHER_UNIT_ID = '__other__';
  let vocabCache = {};
  let referenceData = { categories: [], items: [] };
  let selectedCountPreset = null;
  let activeWebSearchController = null;

  function iconSvg(name, extraClass) {
    if (typeof window !== 'undefined' && window.Icons && typeof window.Icons.svg === 'function') {
      return window.Icons.svg(name, extraClass);
    }
    return '';
  }

  function iconText(name, text, extraClass) {
    if (typeof window !== 'undefined' && window.Icons && typeof window.Icons.iconText === 'function') {
      return window.Icons.iconText(name, text, extraClass);
    }
    return escapeHtml(text);
  }

  /**
   * 回答済み問題数と総問題数から完了率（0〜100）を算出する
   * 1問でも回答済みなら 1%〜99%、全問完了時のみ 100% とする
   */
  function calcCompletionRate(answeredCount, totalQuestions) {
    if (typeof Storage !== 'undefined' && typeof Storage.calcCompletionRate === 'function') {
      return Storage.calcCompletionRate(answeredCount, totalQuestions);
    }
    const answered = Math.max(0, Number(answeredCount) || 0);
    const total = Math.max(0, Number(totalQuestions) || 0);
    if (answered === 0 || total === 0) return 0;
    if (answered >= total) return 100;
    return Math.min(99, Math.max(1, Math.round((answered / total) * 100)));
  }

  /**
   * 完了率（0〜100）に応じた状態クラス・アイコン名を返す
   */
  function getCompletionVisual(rate, answeredCount, totalQuestions) {
    const hasCounts = answeredCount !== undefined && totalQuestions !== undefined;
    const pct = hasCounts
      ? calcCompletionRate(answeredCount, totalQuestions)
      : (Number.isFinite(rate) ? Math.min(100, Math.max(0, Math.round(rate))) : 0);
    if (pct >= 100) {
      return { pct: 100, stateClass: 'is-completed', iconName: 'check-badge', statusLabel: '完了' };
    }
    if (pct > 0) {
      return { pct, stateClass: 'is-in-progress', iconName: 'progress-ring', statusLabel: '進行中' };
    }
    return { pct: 0, stateClass: 'is-unstudied', iconName: 'circle-empty', statusLabel: '未着手' };
  }

  /**
   * 問題タイプごとの表示アイコン・ラベル・クラスを返す
   */
  function getQuestionTypeMeta(type) {
    const map = {
      '選択': { icon: 'list', label: '選択問題', shortLabel: '選択', cls: 'is-choice' },
      '記述': { icon: 'edit', label: '記述問題', shortLabel: '記述', cls: 'is-descriptive' },
      '○×': { icon: 'ox', label: '○×問題', shortLabel: '○×', cls: 'is-ox' }
    };
    return map[type] || { icon: '', label: String(type || ''), shortLabel: String(type || ''), cls: '' };
  }

  function renderTypeBadgeHtml(type) {
    const meta = getQuestionTypeMeta(type);
    const cls = meta.cls ? ' ' + meta.cls : '';
    const inner = meta.icon
      ? iconText(meta.icon, meta.shortLabel)
      : escapeHtml(meta.shortLabel);
    return '<span class="qlist-type-badge' + cls + '">' + inner + '</span>';
  }

  function isQuestionFavorite(questionId) {
    return Boolean(
      questionId &&
      typeof Storage !== 'undefined' &&
      typeof Storage.isFavorite === 'function' &&
      Storage.isFavorite(questionId)
    );
  }

  function isQuestionExcluded(questionId) {
    return Boolean(
      questionId &&
      typeof Storage !== 'undefined' &&
      typeof Storage.isExcluded === 'function' &&
      Storage.isExcluded(questionId)
    );
  }

  // 英語単語帳向けの出題文テンプレート生成ヘルパー
  function createEnglishVocabPrompts() {
    return {
      ejChoice: (w) => `No.${w.num} 「${w.word}」の意味は？`,
      ejWrite: (w) => `No.${w.num} 「${w.word}」の意味を日本語で答えよ。`,
      ejTF: (w, m) => `No.${w.num} 「${w.word}」は「${m}」という意味である。`,
      jeChoice: (w) => `No.${w.num} 「${w.meaning}」を表す英単語は？`,
      jeWrite: (w) => `No.${w.num} 「${w.meaning}」を英語で答えよ。`,
      jeTF: (w, wd) => `No.${w.num} 「${w.meaning}」を表す英単語は「${wd}」である。`
    };
  }

  // 番号範囲・出題方向対応の単語帳定義
  const VOCAB_BOOK_CONFIG = {
    target1900: {
      file: 'data/vocab_target1900.json',
      maxNum: 1900,
      isEnglish: true,
      dirSummary: { ej: '英語→日本語', je: '日本語→英語', random: 'ランダム' },
      dirButtonLabels: { ej: '英語→日本語', je: '日本語→英語' },
      dirShort: { ej: '英→日', je: '日→英' },
      prompts: createEnglishVocabPrompts()
    },
    eiken_pre1_ex: {
      file: 'data/vocab_eiken_pre1_ex.json',
      maxNum: 1680,
      isEnglish: true,
      dirSummary: { ej: '英語→日本語', je: '日本語→英語', random: 'ランダム' },
      dirButtonLabels: { ej: '英語→日本語', je: '日本語→英語' },
      dirShort: { ej: '英→日', je: '日→英' },
      prompts: createEnglishVocabPrompts()
    },
    kobun330: {
      file: 'data/vocab_kobun330.json',
      maxNum: 330,
      isEnglish: false,
      dirSummary: { ej: '古語→現代語', je: '現代語→古語', random: 'ランダム' },
      dirButtonLabels: { ej: '古語→現代語', je: '現代語→古語' },
      dirShort: { ej: '古語→現代語', je: '現代語→古語' },
      prompts: {
        ejChoice: (w) => `No.${w.num} 古語「${w.word}」の意味は？`,
        ejWrite: (w) => `No.${w.num} 古語「${w.word}」の意味を現代語訳で答えよ。`,
        ejTF: (w, m) => `No.${w.num} 古語「${w.word}」は「${m}」という意味である。`,
        jeChoice: (w) => `No.${w.num} 「${w.meaning}」を表す古語は？`,
        jeWrite: (w) => `No.${w.num} 「${w.meaning}」を古語で答えよ。`,
        jeTF: (w, wd) => `No.${w.num} 「${w.meaning}」を表す古語は「${wd}」である。`
      }
    }
  };

  function getVocabBookConfig(subjectId) {
    return VOCAB_BOOK_CONFIG[subjectId] || null;
  }

  function getSubjectMaxWordNum(subjectId) {
    const cfg = getVocabBookConfig(subjectId);
    if (!cfg) return 0;
    const cached = vocabCache[subjectId];
    if (cached && cached.units) {
      let maxNum = 0;
      for (const list of Object.values(cached.units)) {
        for (const item of list) {
          if (item.num > maxNum) maxNum = item.num;
        }
      }
      if (maxNum > 0) return maxNum;
    }
    return cfg.maxNum;
  }

  // 廃止されたAIモデル・旧クオータ系LocalStorageキー（APIキー・学習履歴は保持）
  const OBSOLETE_AI_STORAGE_KEYS = [
    'manabits_geminiModel',
    'studyquest_geminiModel',
    'quizApp_aiModel',
    'manabits_aiModel',
    'studyquest_aiModel',
    'manabits_geminiSearchCount',
    'studyquest_geminiSearchCount',
    'manabits_geminiRPM',
    'studyquest_geminiRPM'
  ];

  function cleanupLegacyAiStorage() {
    if (typeof localStorage === 'undefined') return;
    for (const key of OBSOLETE_AI_STORAGE_KEYS) {
      try {
        localStorage.removeItem(key);
      } catch (e) {}
    }
  }

  function applyFeatureFlags() {
    if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return;
    document.querySelectorAll('[data-feature-flag]').forEach(el => {
      const flagName = el.getAttribute('data-feature-flag');
      const enabled = flagName ? Boolean(FEATURE_FLAGS[flagName]) : false;
      el.hidden = !enabled;
      el.setAttribute('aria-hidden', String(!enabled));
    });
  }

  // 旧ブランド（StudyQuest）のLocalStorageキーをManabits用へ安全に引き継ぐ
  function migrateLegacyStorageKeys() {
    if (typeof localStorage === 'undefined') return;
    const keyPairs = [
      ['studyquest_geminiApiKey', 'manabits_geminiApiKey'],
      ['studyquest_firebaseConfig', 'manabits_firebaseConfig']
    ];
    for (const [oldKey, newKey] of keyPairs) {
      try {
        if (!localStorage.getItem(newKey)) {
          const val = localStorage.getItem(oldKey);
          if (val !== null) localStorage.setItem(newKey, val);
        }
      } catch (e) {}
    }
    cleanupLegacyAiStorage();
  }

  // === 初期化 ===
  async function init() {
    migrateLegacyStorageKeys();
    applyFeatureFlags();
    UI.init();
    if (typeof window !== 'undefined' && window.ContactEmail && typeof window.ContactEmail.init === 'function') {
      window.ContactEmail.init();
    }
    await loadData();
    renderHome();
    renderSubjects();
    initSettings();
    populateGenerateModal();
  }

  // 単語帳データから決定論的に問題群を構築する（VOCAB_BOOK_CONFIG共通）
  function buildVocabBookQuestions(subjectId, vocabJson) {
    const cfg = getVocabBookConfig(subjectId);
    if (!cfg || !vocabJson || !vocabJson.units) return [];

    const flatWords = [];
    for (const [uid, list] of Object.entries(vocabJson.units)) {
      for (const item of list) {
        flatWords.push({ ...item, unitId: uid });
      }
    }
    flatWords.sort((a, b) => a.num - b.num);
    const total = flatWords.length;
    if (total < 4) return [];

    // 括弧で囲まれた補足・用法・同義語/反意語注記を入れ子も含めて除去する
    const BRACKET_PAIR_PATTERNS = [
      /\([^()]*\)/g,
      /（[^（）]*）/g,
      /〔[^〔〕]*〕/g,
      /［[^［］]*］/g,
      /\[[^\[\]]*\]/g,
      /＜[^＜＞]*＞/g,
      /《[^《》]*》/g,
      /<[^<>]*>/g
    ];
    const stripBrackets = (s) => {
      let cur = s;
      let prev;
      do {
        prev = cur;
        for (const re of BRACKET_PAIR_PATTERNS) {
          cur = cur.replace(re, '');
        }
      } while (cur !== prev);
      return cur.replace(/\s+/g, ' ').trim();
    };

    // 先頭の「〜」や格助詞を、単語本来の語頭（例: とても、からかう、におい）を壊さない範囲で除去する
    const stripLeadingParticle = (s) => {
      let t = s.trim();
      if (/^[〜～]/.test(t)) {
        t = t.replace(/^[〜～]+/, '').trim();
        t = t.replace(/^(?:での|への|からの|を|に|へ|と|から|より|で)/, '').trim();
        return t;
      }
      if (!cfg.isEnglish) return t;
      if (/^を/.test(t)) return t.replace(/^を/, '').trim();
      if (/^に/.test(t) && t !== 'におい') return t.replace(/^に/, '').trim();
      if (/^(?:での|への|からの)/.test(t)) return t.replace(/^(?:での|への|からの)/, '').trim();
      if (/^より(?:すぐ|優|劣|長)/.test(t)) return t.replace(/^より/, '').trim();
      if (/^(?:と|から)(?=[\u4E00-\u9FFF])/.test(t)) return t.replace(/^(?:と|から)/, '').trim();
      return t;
    };

    const isValidAltMeaning = (t) => Boolean(t && !/^[〜～・]+$/.test(t) && (t.length >= 2 || /^[\u4E00-\u9FFF]$/.test(t)));

    const addSubMeanings = (alts, baseText, allowSpaceSplit) => {
      const splitRe = allowSpaceSplit ? /[,，、/／\s　]+/ : /[,，、/／]+/;
      for (const sub of baseText.split(splitRe)) {
        const t = sub.trim();
        if (isValidAltMeaning(t)) {
          alts.add(t);
          const noTilde = t.replace(/^[〜～]+/, '').trim();
          if (isValidAltMeaning(noTilde)) alts.add(noTilde);
          const t2 = stripLeadingParticle(t);
          if (isValidAltMeaning(t2)) alts.add(t2);
        }
      }
    };

    const buildAltMeanings = (entry) => {
      const alts = new Set();
      if (entry.meaning) {
        const fullNoNotes = stripBrackets(entry.meaning);
        if (fullNoNotes) alts.add(fullNoNotes);
      }
      const rawList = Array.isArray(entry.meanings) && entry.meanings.length > 0 ? entry.meanings : [entry.meaning];
      for (const m of rawList) {
        if (!m) continue;
        alts.add(m);
        const noNotes = stripBrackets(m);
        if (noNotes) alts.add(noNotes);
        const noTilde = noNotes.replace(/^[〜～]+/, '').trim();
        if (isValidAltMeaning(noTilde)) alts.add(noTilde);
        const stripped = stripLeadingParticle(noNotes);
        if (isValidAltMeaning(stripped)) alts.add(stripped);
        addSubMeanings(alts, noNotes, !cfg.isEnglish);
      }
      alts.delete(entry.meaning);
      return Array.from(alts);
    };

    const buildAltHeadwords = (entry) => {
      if (cfg.isEnglish) return [];
      const alts = new Set();
      const clean = entry.word.replace(/[\(（＜<][^)）＞>]*[\)）＞>]/g, '').trim();
      if (clean) alts.add(clean);
      for (const part of clean.split(/\s+/)) {
        if (!part) continue;
        alts.add(part);
        for (const sub of part.split(/[\/・]/)) {
          const s = sub.trim();
          if (s) alts.add(s);
        }
      }
      alts.delete(entry.word);
      return Array.from(alts);
    };

    // 正解・誤答同士で単語と意味の重複が出ないよう3件選出する
    const pickWrongIndices = (idx) => {
      const picked = [];
      const offsets = [37, 193, 541, 79, 271, 613];
      const seenWords = new Set([flatWords[idx].word]);
      const seenMeanings = new Set([flatWords[idx].meaning]);
      let step = 0;
      const maxSteps = total * 2;
      while (picked.length < 3 && step < maxSteps) {
        const cand = step < total
          ? (idx + offsets[step % offsets.length] + step * 7) % total
          : (idx + step + 1) % total;
        const cw = flatWords[cand];
        if (cand !== idx && !picked.includes(cand) && !seenWords.has(cw.word) && !seenMeanings.has(cw.meaning)) {
          picked.push(cand);
          seenWords.add(cw.word);
          seenMeanings.add(cw.meaning);
        }
        step++;
      }
      return picked;
    };

    const shuffleDeterministic = (arr, seed) => {
      const copy = arr.slice();
      let s = (seed | 0) + 0x9e3779b9;
      for (let i = copy.length - 1; i > 0; i--) {
        s = (s + 0x6D2B79F5) | 0;
        let t = Math.imul(s ^ (s >>> 15), 1 | s);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        const j = ((t ^ (t >>> 14)) >>> 0) % (i + 1);
        [copy[i], copy[j]] = [copy[j], copy[i]];
      }
      return copy;
    };

    const isSafeHintText = (candidate, qObj) => {
      if (!candidate || typeof candidate !== 'string') return false;
      const h = candidate.trim();
      if (!h || h === String(qObj.question || '').trim()) return false;
      if (qObj.type === '○×') {
        const tfForbidden = ['○', '×', '正しい', '誤り', '間違い', '成り立つ', '成り立たない', '正解', '不正解', 'その通り', '逆である', '正しくは', '反例'];
        return !tfForbidden.some(tok => h.includes(tok));
      }
      const hLower = h.toLowerCase();
      const qText = String(qObj.question || '');
      const forbidden = [qObj.answer, ...(qObj.alternativeAnswers || []), ...(qObj.acceptableAnswers || [])]
        .map(v => String(v == null ? '' : v).trim())
        .filter(Boolean);
      for (const ans of forbidden) {
        if (ans.length > 1 && hLower.includes(ans.toLowerCase())) return false;
        if (ans.length === 1 && /[\u3040-\u9FFF]/.test(ans) && h.includes(ans)) return false;
        const parts = ans.split(/[／、，：（）()\/,・]+/).map(s => s.trim()).filter(Boolean);
        for (const p of parts) {
          if (qText.includes(p)) continue;
          if (p.length >= 2 && hLower.includes(p.toLowerCase())) return false;
          if (p.length === 1 && /[\u4E00-\u9FFF]/.test(p) && h.includes(p)) return false;
        }
      }
      return true;
    };

    const detectVocabPos = (entry) => {
      const raw = String(entry.rawMeaning || '');
      const posMap = [
        ['[名]', '名詞'],
        ['[動]', '動詞'],
        ['[形]', '形容詞'],
        ['[副]', '副詞'],
        ['[前]', '前置詞'],
        ['[接]', '接続詞'],
        ['[句]', '熟語・表現'],
        ['[熟]', '熟語・表現'],
        ['[他]', '他動詞'],
        ['[自]', '自動詞']
      ];
      for (const [tag, label] of posMap) {
        if (raw.includes(tag)) return label;
      }
      const m = String(entry.meaning || '').trim();
      if (/^(?:〜|～)?を/.test(m) || /する(?:\s*\/|$)/.test(m)) return '動作・働きを表す表現';
      if (/(?:い|な)(?:\s*\/|$)/.test(m)) return '性質・状態を表す表現';
      if (!cfg.isEnglish && entry.unitId && String(entry.unitId).includes('ch3')) return '最重要敬語';
      return cfg.isEnglish ? '重要単語' : '古文単語';
    };

    const pickFirstSafeHint = (candidates, entry, qObj) => {
      for (const cand of candidates) {
        if (isSafeHintText(cand, qObj)) return cand;
      }
      return `No.${entry.num} について手がかりをもとに考えよう。`;
    };

    const buildVocabHint = (entry, qObj) => {
      const pos = detectVocabPos(entry);
      const meaningCount = Array.isArray(entry.meanings) && entry.meanings.length > 1 ? entry.meanings.length : 0;
      if (qObj.type === '○×') {
        return pickFirstSafeHint([
          qObj.direction === 'ej'
            ? `No.${entry.num}「${entry.word}」（${pos}）の語感やニュアンスと示された訳が一致するか確認しよう。`
            : `No.${entry.num}（${pos}）について、示された語と訳の対応にずれがないか確認しよう。`,
          `No.${entry.num} の語と訳の対応に違和感がないか確認しよう。`
        ], entry, qObj);
      }

      if (qObj.direction === 'ej') {
        const notes = [`分類: ${pos}`];
        if (meaningCount > 1) notes.push(`複数の訳（${meaningCount}通り）をもつ語`);
        if (cfg.isEnglish) {
          notes.push(String(entry.word || '').includes(' ')
            ? '語と語の結びつき全体から訳を絞ろう'
            : '接頭辞・接尾辞や語源のつながりから訳を絞ろう');
        } else {
          notes.push('漢字表記や現代語への変化を手がかりに訳を絞ろう');
        }
        return pickFirstSafeHint([
          notes.join('。') + '。',
          `No.${entry.num}（${pos}）の用法・ニュアンスから訳を絞ろう。`,
          `No.${entry.num} の働きを手がかりに訳を導こう。`,
          `No.${entry.num} について、これまでの学習内容から答えを導こう。`
        ], entry, qObj);
      }

      // 逆方向（日本語→英語 / 現代語→古語）
      const rawWord = String(entry.word || '').trim();
      const headToken = cfg.isEnglish
        ? rawWord
        : rawWord.replace(/[\(（＜<][^)）＞>]*[\)）＞>]/g, '').trim().split(/\s+/)[0] || rawWord;
      const parts = [`分類: ${pos}`];
      if (cfg.isEnglish) {
        const words = headToken.split(/\s+/).filter(Boolean);
        if (words.length > 1) {
          parts.push(words[0].length >= 2
            ? `${words.length}語の表現（最初の語は「${words[0][0]}」で始まる）`
            : `${words.length}語からなる表現`);
        } else if (headToken.length >= 3) {
          parts.push(`文字数 ${headToken.length}文字・頭文字は「${headToken[0]}」`);
        } else if (headToken.length > 0) {
          parts.push(`文字数は ${headToken.length}文字`);
        }
      } else {
        if (headToken.length >= 3) {
          parts.push(`ひらがな ${headToken.length}文字・最初の音は「${headToken[0]}」`);
        } else if (headToken.length > 0) {
          parts.push(`長さ ${headToken.length}文字の古語`);
        }
      }
      return pickFirstSafeHint([
        parts.join('。') + '。',
        `No.${entry.num}（${pos}）に当てはまる語を絞ろう。`,
        `No.${entry.num} に当てはまる表現を導こう。`
      ], entry, qObj);
    };

    const generated = [];
    for (let i = 0; i < total; i++) {
      const w = flatWords[i];
      const wrongs = pickWrongIndices(i);
      if (wrongs.length === 0) continue;
      const exp = `No.${w.num} ${w.word}：${w.rawMeaning || w.meaning}`;
      const altMeanings = buildAltMeanings(w);
      const altWords = buildAltHeadwords(w);

      // 順方向（英→日 / 古語→現代語）：選択式
      const ejChoiceQ = {
        id: `${subjectId}-${w.num}-ej-c`,
        subjectId: subjectId,
        unitId: w.unitId,
        wordNum: w.num,
        direction: 'ej',
        type: '選択',
        question: cfg.prompts.ejChoice(w),
        answer: w.meaning,
        choices: shuffleDeterministic([w.meaning, ...wrongs.map(idx => flatWords[idx].meaning)], w.num),
        explanation: exp
      };
      ejChoiceQ.hint = buildVocabHint(w, ejChoiceQ);
      generated.push(ejChoiceQ);

      // 順方向：記述式
      const ejWriteQ = {
        id: `${subjectId}-${w.num}-ej-w`,
        subjectId: subjectId,
        unitId: w.unitId,
        wordNum: w.num,
        direction: 'ej',
        type: '記述',
        question: cfg.prompts.ejWrite(w),
        answer: w.meaning,
        alternativeAnswers: altMeanings,
        explanation: exp
      };
      ejWriteQ.hint = buildVocabHint(w, ejWriteQ);
      generated.push(ejWriteQ);

      // 順方向：○×
      const ejIsTrue = (w.num % 2 === 1);
      const ejShownMeaning = ejIsTrue ? w.meaning : flatWords[wrongs[0]].meaning;
      const ejTfQ = {
        id: `${subjectId}-${w.num}-ej-tf`,
        subjectId: subjectId,
        unitId: w.unitId,
        wordNum: w.num,
        direction: 'ej',
        type: '○×',
        question: cfg.prompts.ejTF(w, ejShownMeaning),
        answer: ejIsTrue ? '○' : '×',
        explanation: exp
      };
      ejTfQ.hint = buildVocabHint(w, ejTfQ);
      generated.push(ejTfQ);

      // 逆方向（日→英 / 現代語→古語）：選択式
      const jeChoiceQ = {
        id: `${subjectId}-${w.num}-je-c`,
        subjectId: subjectId,
        unitId: w.unitId,
        wordNum: w.num,
        direction: 'je',
        type: '選択',
        question: cfg.prompts.jeChoice(w),
        answer: w.word,
        choices: shuffleDeterministic([w.word, ...wrongs.map(idx => flatWords[idx].word)], w.num + 11),
        explanation: exp
      };
      jeChoiceQ.hint = buildVocabHint(w, jeChoiceQ);
      generated.push(jeChoiceQ);

      // 逆方向：記述式
      const jeWriteQ = {
        id: `${subjectId}-${w.num}-je-w`,
        subjectId: subjectId,
        unitId: w.unitId,
        wordNum: w.num,
        direction: 'je',
        type: '記述',
        question: cfg.prompts.jeWrite(w),
        answer: w.word,
        explanation: exp
      };
      if (altWords.length > 0) jeWriteQ.alternativeAnswers = altWords;
      jeWriteQ.hint = buildVocabHint(w, jeWriteQ);
      generated.push(jeWriteQ);

      // 逆方向：○×
      const jeIsTrue = (w.num % 2 === 0);
      const jeWrongIdx = wrongs.length > 1 ? wrongs[1] : wrongs[0];
      const jeShownWord = jeIsTrue ? w.word : flatWords[jeWrongIdx].word;
      const jeTfQ = {
        id: `${subjectId}-${w.num}-je-tf`,
        subjectId: subjectId,
        unitId: w.unitId,
        wordNum: w.num,
        direction: 'je',
        type: '○×',
        question: cfg.prompts.jeTF(w, jeShownWord),
        answer: jeIsTrue ? '○' : '×',
        explanation: exp
      };
      jeTfQ.hint = buildVocabHint(w, jeTfQ);
      generated.push(jeTfQ);
    }
    return generated;
  }

  const EXTRA_QUESTION_FILES = [
    'data/questions_common_test.json',
    'data/questions_science_past.json',
    'data/questions_highschool.json',
    'data/questions_bank_math1.json',
    'data/questions_bank_mathA.json',
    'data/questions_bank_math2.json',
    'data/questions_bank_mathB.json',
    'data/questions_bank_mathC.json',
    'data/questions_bank_gendai.json',
    'data/questions_bank_gengo.json',
    'data/questions_bank_ronri_kokugo.json',
    'data/questions_bank_bungaku.json',
    'data/questions_bank_koten.json',
    'data/questions_bank_kagaku.json',
    'data/questions_bank_seibutsu.json',
    'data/questions_bank_joho.json',
    'data/questions_bank_eigo_c1.json',
    'data/questions_bank_eigo_c2.json',
    'data/questions_bank_ronri_e1.json',
    'data/questions_bank_ronri_e2.json',
    'data/questions_bank_rekishi.json',
    'data/questions_bank_sekaishi.json',
    'data/questions_bank_koukyou.json'
  ];

  function resetQuestionIndexes() {
    allQuestions = [];
    questionsBySubject = new Map();
    questionById = new Map();
    validQuestionIdSet = new Set();
  }

  function addQuestionToIndex(q) {
    if (!q || !q.id) return false;
    if (questionById.has(q.id)) return false;
    allQuestions.push(q);
    questionById.set(q.id, q);
    validQuestionIdSet.add(q.id);
    const sid = q.subjectId || '';
    if (sid) {
      let arr = questionsBySubject.get(sid);
      if (!arr) {
        arr = [];
        questionsBySubject.set(sid, arr);
      }
      arr.push(q);
    }
    return true;
  }

  function removeQuestionFromIndex(questionId) {
    if (!questionId) return;
    const existing = questionById.get(questionId);
    questionById.delete(questionId);
    validQuestionIdSet.delete(questionId);
    customQuestionIds.delete(questionId);
    allQuestions = allQuestions.filter(qItem => qItem && qItem.id !== questionId);
    if (existing && existing.subjectId && questionsBySubject.has(existing.subjectId)) {
      questionsBySubject.set(
        existing.subjectId,
        questionsBySubject.get(existing.subjectId).filter(qItem => qItem && qItem.id !== questionId)
      );
    }
  }

  function rebuildEffectiveUnitTotals() {
    if (!manifestMode || !manifestData || !manifestData.unitTotals) {
      effectiveUnitTotalsMap = null;
      return;
    }
    const nextTotals = Object.assign({}, manifestData.unitTotals);
    const customList = typeof Storage !== 'undefined' && typeof Storage.getCustomQuestions === 'function'
      ? (Storage.getCustomQuestions() || [])
      : [];
    for (let i = 0; i < customList.length; i++) {
      const cq = customList[i];
      if (!cq || !cq.id || !cq.unitId) continue;
      // 既存問題と同じIDで上書きしたものでない場合のみ単元総数に加算
      if (customQuestionIds.has(cq.id)) {
        nextTotals[cq.unitId] = (nextTotals[cq.unitId] || 0) + 1;
      }
    }
    effectiveUnitTotalsMap = nextTotals;
  }

  function resolveSubjectIdFromQuestionId(qid) {
    if (!qid) return '';
    const q = questionById.get(qid);
    if (q && q.subjectId) return q.subjectId;
    const idStr = String(qid);
    if (manifestData && manifestData.idPrefixToSubject) {
      const prefixMap = manifestData.idPrefixToSubject;
      const parts = idStr.split('-');
      if (parts.length >= 2 && (parts[0] === 'bk' || parts[0] === 'ct' || parts[0] === 'hs' || parts[0] === 'sc')) {
        const p2 = parts[0] + '-' + parts[1];
        if (Object.prototype.hasOwnProperty.call(prefixMap, p2)) {
          return prefixMap[p2];
        }
      }
      if (parts[0] && Object.prototype.hasOwnProperty.call(prefixMap, parts[0])) {
        return prefixMap[parts[0]];
      }
    }
    for (let i = 0; i < subjects.length; i++) {
      const sid = subjects[i].id;
      if (sid && (idStr.startsWith(sid + '-') || idStr.startsWith(sid + '_'))) {
        return sid;
      }
    }
    return '';
  }

  function isSubjectLoaded(subjectId) {
    if (!manifestMode || allSubjectsLoaded) return true;
    if (!subjectId) return false;
    return loadedSubjects.has(subjectId);
  }

  function areSubjectsLoaded(subjectIds) {
    if (!manifestMode || allSubjectsLoaded) return true;
    if (!Array.isArray(subjectIds) || subjectIds.length === 0) return true;
    for (let i = 0; i < subjectIds.length; i++) {
      const sid = subjectIds[i];
      if (sid && !loadedSubjects.has(sid)) return false;
    }
    return true;
  }

  function isValidQuestionIdForReference(qid) {
    if (!qid) return false;
    if (questionById.has(qid)) return true;
    if (!manifestMode || allSubjectsLoaded) return false;
    const sid = resolveSubjectIdFromQuestionId(qid);
    if (!sid) return false;
    return !loadedSubjects.has(sid);
  }

  function buildQuestionToUnitMap(questionsList) {
    const map = Object.create(null);
    const list = Array.isArray(questionsList) ? questionsList : [];
    for (let i = 0; i < list.length; i++) {
      const q = list[i];
      if (q && q.id != null && q.id !== '' && typeof q.unitId === 'string' && q.unitId.length > 0) {
        map[String(q.id)] = q.unitId;
      }
    }
    return map;
  }

  function applyHistoryBackfill(questionsList) {
    if (typeof Storage === 'undefined' || typeof Storage.backfillHistoryUnitIds !== 'function') {
      return { updatedCount: 0, mergedCount: 0, updatedUnitIds: [] };
    }
    const list = Array.isArray(questionsList) ? questionsList : allQuestions;
    if (!list || list.length === 0) {
      return { updatedCount: 0, mergedCount: 0, updatedUnitIds: [] };
    }
    return Storage.backfillHistoryUnitIds(buildQuestionToUnitMap(list));
  }

  function scheduleLegacyHistoryBackfill() {
    if (!manifestMode || allSubjectsLoaded) return Promise.resolve(null);
    if (typeof Storage === 'undefined' || typeof Storage.getHistory !== 'function') {
      return Promise.resolve(null);
    }
    const history = Storage.getHistory();
    if (!Array.isArray(history) || history.length === 0) {
      return Promise.resolve(null);
    }
    // すでにメモリ上にある問題（カスタム問題等）で補完できる分は同期反映する
    if (allQuestions.length > 0 && typeof Storage.hasHistoryMissingUnitId === 'function' && Storage.hasHistoryMissingUnitId()) {
      applyHistoryBackfill(allQuestions);
    }
    const currentHistory = Storage.getHistory();
    const neededSubjects = new Set();
    for (let i = 0; i < currentHistory.length; i++) {
      const entry = currentHistory[i];
      if (!entry || typeof entry !== 'object') continue;
      if (typeof entry.unitId === 'string' && entry.unitId.length > 0) continue;
      const qid = entry.questionId != null && entry.questionId !== '' ? String(entry.questionId) : '';
      if (!qid) continue;
      const sid = entry.subjectId || resolveSubjectIdFromQuestionId(qid);
      if (
        sid &&
        !loadedSubjects.has(sid) &&
        manifestData &&
        manifestData.subjectBundles &&
        Object.prototype.hasOwnProperty.call(manifestData.subjectBundles, sid)
      ) {
        neededSubjects.add(sid);
      }
    }
    if (neededSubjects.size === 0) {
      return Promise.resolve(null);
    }
    const run = ensureSubjectsLoaded(Array.from(neededSubjects))
      .then(() => {
        const result = applyHistoryBackfill(allQuestions);
        if (result && (result.updatedCount > 0 || result.mergedCount > 0)) {
          renderSubjects();
          if (selectedSubjectId) renderSetupUnitStats();
        }
        return result;
      })
      .catch((err) => {
        console.warn('旧履歴の単元補完ロードに失敗しました:', err);
        return null;
      });
    legacyHistoryBackfillPromise = run;
    return run;
  }

  function syncReferenceContext() {
    if (typeof window === 'undefined' || !window.Reference) return;
    if (!manifestMode) {
      if (typeof window.Reference.setData === 'function') {
        window.Reference.setData(referenceData, () => allQuestions);
      }
      return;
    }
    if (typeof window.Reference.refreshCounts === 'function') {
      window.Reference.refreshCounts();
    }
  }

  async function ensureSubjectLoaded(subjectId) {
    if (!manifestMode || allSubjectsLoaded || !subjectId || loadedSubjects.has(subjectId)) {
      return questionsBySubject.get(subjectId) || [];
    }
    if (inFlightSubjectLoads.has(subjectId)) {
      return inFlightSubjectLoads.get(subjectId);
    }
    const bundlePath = manifestData && manifestData.subjectBundles ? manifestData.subjectBundles[subjectId] : '';
    if (!bundlePath) {
      loadedSubjects.add(subjectId);
      return questionsBySubject.get(subjectId) || [];
    }

    const promise = (async () => {
      try {
        const res = await fetch(bundlePath + '?t=' + Date.now());
        if (!res || !res.ok) throw new Error('HTTP ' + (res ? res.status : 'error'));
        const payload = await res.json();
        if (getVocabBookConfig(subjectId)) {
          if (payload) {
            vocabCache[subjectId] = payload;
            const vocabQs = buildVocabBookQuestions(subjectId, payload);
            for (let i = 0; i < vocabQs.length; i++) {
              addQuestionToIndex(vocabQs[i]);
            }
          }
        } else {
          const qs = payload && Array.isArray(payload.questions) ? payload.questions : [];
          for (let i = 0; i < qs.length; i++) {
            addQuestionToIndex(qs[i]);
          }
        }
        loadedSubjects.add(subjectId);
        const loadedList = questionsBySubject.get(subjectId) || [];
        if (
          loadedList.length > 0 &&
          typeof Storage !== 'undefined' &&
          typeof Storage.hasHistoryMissingUnitId === 'function' &&
          Storage.hasHistoryMissingUnitId()
        ) {
          const bf = applyHistoryBackfill(loadedList);
          if (bf && (bf.updatedCount > 0 || bf.mergedCount > 0)) {
            renderSubjects();
            if (selectedSubjectId === subjectId) renderSetupUnitStats();
          }
        }
        if (subjects.length > 0 && subjects.every(s => loadedSubjects.has(s.id))) {
          allSubjectsLoaded = true;
          if (typeof Storage.pruneOrphanWrongAnswers === 'function') {
            Storage.pruneOrphanWrongAnswers(validQuestionIdSet);
          }
          updateWrongCountUI();
        }
        return loadedList;
      } finally {
        inFlightSubjectLoads.delete(subjectId);
      }
    })();

    inFlightSubjectLoads.set(subjectId, promise);
    return promise;
  }

  async function ensureSubjectsLoaded(subjectIds) {
    if (!manifestMode || allSubjectsLoaded) return;
    if (!Array.isArray(subjectIds) || subjectIds.length === 0) return;
    const unique = [];
    const seen = new Set();
    for (let i = 0; i < subjectIds.length; i++) {
      const sid = subjectIds[i];
      if (sid && !seen.has(sid) && !loadedSubjects.has(sid)) {
        seen.add(sid);
        unique.push(sid);
      }
    }
    if (unique.length === 0) return;
    await Promise.all(unique.map(sid => ensureSubjectLoaded(sid)));
  }

  async function ensureAllSubjectsLoaded() {
    if (!manifestMode || allSubjectsLoaded) return;
    await ensureSubjectsLoaded(subjects.map(s => s.id));
  }

  async function loadData() {
    try {
      const ts = Date.now();
      const [subRes, manifestRes] = await Promise.all([
        fetch('data/subjects.json?t=' + ts).then(r => r.json()),
        fetch('data/question_manifest.json?t=' + ts).then(r => (r && r.ok ? r.json() : null)).catch(() => null)
      ]);

      subjects = (subRes && subRes.subjects) || [];

      if (
        manifestRes &&
        typeof manifestRes === 'object' &&
        manifestRes.subjectBundles &&
        manifestRes.subjectCounts
      ) {
        // 高速起動パス: マニフェスト＋教科メタデータのみ先に保持し、問題・まとめ本文は遅延取得する
        manifestMode = true;
        manifestData = manifestRes;
        allSubjectsLoaded = subjects.length === 0;
        loadedSubjects.clear();
        inFlightSubjectLoads.clear();
        resetQuestionIndexes();
        customQuestionIds.clear();

        const custom = Storage.getCustomQuestions();
        for (const cq of custom) {
          if (cq && cq.id) {
            customQuestionIds.add(cq.id);
            addQuestionToIndex(cq);
          }
        }
        rebuildEffectiveUnitTotals();

        if (typeof Storage.syncLegacyWrongToSrs === 'function') {
          Storage.syncLegacyWrongToSrs();
        }
        updateWrongCountUI();
        if (typeof window !== 'undefined' && window.Reference) {
          if (typeof window.Reference.configureLazy === 'function') {
            window.Reference.configureLazy({
              indexUrl: 'data/references_index.json',
              categoryUrlPrefix: 'data/references_cat_',
              getQuestions: () => allQuestions,
              isValidQuestionId: isValidQuestionIdForReference
            });
          } else if (typeof window.Reference.setData === 'function') {
            window.Reference.setData(referenceData, () => allQuestions);
          }
        }
        // 新規ユーザー・unitId完備ユーザーには追加fetchを発生させない
        scheduleLegacyHistoryBackfill();
        return;
      }

      // レガシー一括フォールバック（マニフェスト未提供の既存テストモック環境等）
      manifestMode = false;
      manifestData = null;
      effectiveUnitTotalsMap = null;
      loadedSubjects.clear();
      inFlightSubjectLoads.clear();
      customQuestionIds.clear();

      const vocabEntries = Object.entries(VOCAB_BOOK_CONFIG);
      const [qRes, refRes, ...restResults] = await Promise.all([
        fetch('data/questions.json?t=' + ts).then(r => r.json()),
        fetch('data/references.json?t=' + ts).then(r => r.ok ? r.json() : null).catch(() => null),
        ...EXTRA_QUESTION_FILES.map(file =>
          fetch(file + '?t=' + ts).then(r => r.ok ? r.json() : null).catch(() => null)
        ),
        ...vocabEntries.map(([, cfg]) =>
          fetch(cfg.file + '?t=' + ts).then(r => r.ok ? r.json() : null).catch(() => null)
        )
      ]);
      if (refRes && Array.isArray(refRes.items)) {
        referenceData = refRes;
      }
      const extraResults = restResults.slice(0, EXTRA_QUESTION_FILES.length);
      const vocabResults = restResults.slice(EXTRA_QUESTION_FILES.length);
      resetQuestionIndexes();

      const baseQs = (qRes && qRes.questions) || [];
      for (const q of baseQs) addQuestionToIndex(q);

      for (const extraJson of extraResults) {
        if (extraJson && Array.isArray(extraJson.questions)) {
          for (const eq of extraJson.questions) {
            addQuestionToIndex(eq);
          }
        }
      }
      vocabEntries.forEach(([sid], idx) => {
        const vJson = vocabResults[idx];
        if (vJson) {
          vocabCache[sid] = vJson;
          for (const vq of buildVocabBookQuestions(sid, vJson)) {
            addQuestionToIndex(vq);
          }
        }
      });
      // カスタム問題を追加（サーバーにまだ反映されていないもの）
      const custom = Storage.getCustomQuestions();
      for (const cq of custom) {
        if (cq && cq.id && addQuestionToIndex(cq)) {
          customQuestionIds.add(cq.id);
        }
      }
      allSubjectsLoaded = true;
      for (const s of subjects) {
        if (s && s.id) loadedSubjects.add(s.id);
      }
      if (allQuestions.length > 0) {
        applyHistoryBackfill(allQuestions);
        const validIds = getValidQuestionIdSet();
        if (typeof Storage.pruneOrphanWrongAnswers === 'function') {
          Storage.pruneOrphanWrongAnswers(validIds);
        }
        if (typeof Storage.syncLegacyWrongToSrs === 'function') {
          Storage.syncLegacyWrongToSrs();
        }
      }
      updateWrongCountUI();
      if (typeof window !== 'undefined' && window.Reference && typeof window.Reference.setData === 'function') {
        window.Reference.setData(referenceData, () => allQuestions);
      }
    } catch (e) {
      console.error('データ読み込みエラー:', e);
      UI.showToast('データの読み込みに失敗しました', 'error');
    }
  }

  // Firebaseリアルタイム同期から呼ばれるコールバック（main.jsから使用）
  function updateAppQuizData(questionsFromFirebase) {
    if (!questionsFromFirebase || questionsFromFirebase.length === 0) return;
    resetQuestionIndexes();
    for (const q of questionsFromFirebase) addQuestionToIndex(q);
    allSubjectsLoaded = true;
    for (const s of subjects) {
      if (s && s.id) loadedSubjects.add(s.id);
    }
    console.log('[Firebase] リアルタイム同期: ' + allQuestions.length + '問');
    renderHome();
    renderSubjects();
  }

  // 問題をクラウドにプッシュ
  async function pushToServer(questions) {
    // Firebase (main.js経由)
    if (window.FirebaseSyncModule) {
      try {
        await window.FirebaseSyncModule.pushQuestions(questions);
        return;
      } catch (e) { console.warn('[Firebase] プッシュ失敗:', e); }
    }
    // フォールバック: ローカルサーバー
    try {
      await fetch('/api/questions/sync', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ questions })
      });
    } catch (e) { console.warn('[Sync] プッシュ失敗:', e); }
  }

  function getCategoryColor(cat) {
    const colors = { '数学': '#6C63FF', '国語': '#FF6B9D', '理科': '#00D4AA', '英語': '#FFB347', '社会': '#4ECDC4', '情報': '#45B7D1', '単語帳': '#E056A0' };
    return colors[cat] || '#6C63FF';
  }

  function getCategoryEmoji(cat) {
    const emojis = {
      '数学': '∑',
      '国語': '文',
      '理科': iconSvg('flask'),
      '英語': 'A',
      '社会': iconSvg('globe'),
      '情報': iconSvg('monitor'),
      '単語帳': iconSvg('book')
    };
    return emojis[cat] || iconSvg('book');
  }

  function getValidQuestionIdSet() {
    return validQuestionIdSet;
  }

  function updateWrongCountUI() {
    const wrongCountEl = document.getElementById('wrong-count-label');
    if (!wrongCountEl) return;
    let wrongIds;
    if (allSubjectsLoaded && allQuestions.length > 0 && typeof Storage.getValidWrongQuestionIds === 'function') {
      wrongIds = Storage.getValidWrongQuestionIds(validQuestionIdSet);
    } else if (manifestMode) {
      const wrongMap = typeof Storage.getWrongAnswers === 'function' ? Storage.getWrongAnswers() : {};
      wrongIds = Storage.getWrongQuestionIds().filter(id => {
        if (questionById.has(id)) return true;
        const sid = resolveSubjectIdFromQuestionId(id) || (wrongMap[id] && wrongMap[id].subjectId) || '';
        if (!sid) return false;
        return !loadedSubjects.has(sid);
      });
    } else {
      wrongIds = Storage.getWrongQuestionIds();
    }
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : {};
    const activeWrongIds = wrongIds.filter(id => !Object.prototype.hasOwnProperty.call(exclMap, id));
    wrongCountEl.textContent = activeWrongIds.length + '問';
  }

  // === ホーム画面 ===
  function renderHome() {
    const history = Storage.getHistory();

    // 間違い数
    updateWrongCountUI();

    // 教科別正答率
    renderSubjectAccuracy();

    // 最近の学習（同一教科の連続回答をまとめて最新10件表示）
    renderRecentActivity(history);
  }

  function renderRecentActivity(items) {
    const el = document.getElementById('recent-list');
    if (!el) return;
    if (!items || items.length === 0) {
      el.innerHTML = '<p class="text-muted" style="padding:20px;text-align:center">最近の学習履歴がここに表示されます。</p>';
      return;
    }
    const subjectMap = {};
    subjects.forEach(s => subjectMap[s.id] = s);

    // 連続する同一教科の回答を1件のまとまりとして集計する
    const grouped = [];
    for (const item of items) {
      if (!item || !item.subjectId) continue;
      const prev = grouped[grouped.length - 1];
      if (prev && prev.subjectId === item.subjectId) {
        prev.total += 1;
        if (item.correct) prev.correct += 1;
        if (item.timestamp && (!prev.latestTimestamp || item.timestamp > prev.latestTimestamp)) {
          prev.latestTimestamp = item.timestamp;
        }
      } else {
        if (grouped.length >= 10) break;
        grouped.push({
          subjectId: item.subjectId,
          total: 1,
          correct: item.correct ? 1 : 0,
          latestTimestamp: item.timestamp
        });
      }
    }

    if (grouped.length === 0) {
      el.innerHTML = '<p class="text-muted" style="padding:20px;text-align:center">最近の学習履歴がここに表示されます。</p>';
      return;
    }

    el.innerHTML = grouped.map(group => {
      const subj = subjectMap[group.subjectId];
      const color = subj ? getCategoryColor(subj.category) : '#6C63FF';
      const name = subj ? subj.name : '不明';
      let dotColor;
      let dotStatusText;
      let summaryText;
      if (group.total === 1) {
        const isCorrect = group.correct === 1;
        dotColor = isCorrect ? 'var(--correct)' : 'var(--incorrect)';
        dotStatusText = isCorrect ? '正解' : '不正解';
        summaryText = isCorrect ? iconText('check', '正解') : iconText('x', '不正解');
      } else {
        const rate = Math.round((group.correct / group.total) * 100);
        if (rate >= 80) {
          dotColor = 'var(--correct)';
          dotStatusText = '正答率 80%以上';
        } else if (rate >= 50) {
          dotColor = 'var(--warning)';
          dotStatusText = '正答率 50〜79%';
        } else {
          dotColor = 'var(--incorrect)';
          dotStatusText = '正答率 50%未満';
        }
        summaryText = group.total + '問回答（正解 ' + group.correct + '問・' + rate + '%）';
      }
      return '<div class="activity-item">' +
        '<div class="activity-dot" aria-hidden="true" title="' + dotStatusText + '" style="background:' + dotColor + ';color:' + dotColor + '"></div>' +
        '<div style="flex:1;min-width:0"><span style="color:' + color + ';font-weight:600">' + escapeHtml(name) + '</span>' +
        '<span class="text-muted" style="margin-left:8px;font-size:.82rem">' + summaryText + '</span></div>' +
        '<div class="text-muted" style="font-size:.78rem;font-variant-numeric:tabular-nums;flex-shrink:0">' + UI.formatDate(group.latestTimestamp) + '</div>' +
        '</div>';
    }).join('');
  }

  // === 教科選択画面 ===
  function renderSubjects(filterCat) {
    renderCategoryFilter(filterCat);
    const grid = document.getElementById('subjects-grid');
    if (!grid) return;
    const stats = Storage.getSubjectStats();
    const unitStats = typeof Storage.getUnitStats === 'function'
      ? Storage.getUnitStats(allQuestions, effectiveUnitTotalsMap)
      : {};

    // お気に入り・除外マップは 1 回だけ読み取り、O(|favorites|) で教科別件数を事前集計する
    const favIds = typeof Storage.getFavoriteIds === 'function' ? Storage.getFavoriteIds() : [];
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : {};
    const favActiveCountBySubject = Object.create(null);
    for (let i = 0; i < favIds.length; i++) {
      const qid = favIds[i];
      if (!qid || Object.prototype.hasOwnProperty.call(exclMap, qid)) continue;
      const qObj = questionById.get(qid);
      const sid = qObj ? qObj.subjectId : resolveSubjectIdFromQuestionId(qid);
      if (!sid) continue;
      if (!qObj && isSubjectLoaded(sid) && allSubjectsLoaded) continue;
      if (!qObj && loadedSubjects.has(sid)) continue;
      favActiveCountBySubject[sid] = (favActiveCountBySubject[sid] || 0) + 1;
    }

    const customCountBySubject = Object.create(null);
    if (manifestMode && !allSubjectsLoaded && customQuestionIds.size > 0) {
      customQuestionIds.forEach(cqid => {
        const cq = questionById.get(cqid);
        if (cq && cq.subjectId) {
          customCountBySubject[cq.subjectId] = (customCountBySubject[cq.subjectId] || 0) + 1;
        }
      });
    }

    const filtered = filterCat ? subjects.filter(s => s.category === filterCat) : subjects;
    grid.innerHTML = filtered.map(s => {
      const color = getCategoryColor(s.category);
      const emoji = getCategoryEmoji(s.category);
      const st = stats[s.id] || { total: 0, correct: 0, rate: 0 };
      const safeRate = Number.isFinite(st.rate) ? st.rate : 0;
      const qCount = isSubjectLoaded(s.id)
        ? (questionsBySubject.get(s.id) || []).length
        : ((manifestData && manifestData.subjectCounts && manifestData.subjectCounts[s.id] ? manifestData.subjectCounts[s.id] : 0) + (customCountBySubject[s.id] || 0));
      const favActiveCount = favActiveCountBySubject[s.id] || 0;
      const units = Array.isArray(s.units) ? s.units : [];
      let subjAnswered = 0;
      let subjTotalQ = 0;
      let subjUnitAttempts = 0;
      let subjUnitCorrect = 0;

      const unitItemsHtml = units.map(u => {
        const ust = unitStats[u.id] || {
          attempts: 0,
          correct: 0,
          rate: null,
          answeredQuestions: 0,
          totalQuestions: 0,
          completionRate: 0
        };
        const unitAnswered = Number.isFinite(ust.answeredQuestions) ? ust.answeredQuestions : 0;
        const unitTotalQ = Number.isFinite(ust.totalQuestions) ? ust.totalQuestions : 0;
        const unitAttempts = Number.isFinite(ust.attempts) ? ust.attempts : 0;
        const unitCorrect = Number.isFinite(ust.correct) ? ust.correct : 0;
        subjAnswered += unitAnswered;
        subjTotalQ += unitTotalQ;
        subjUnitAttempts += unitAttempts;
        subjUnitCorrect += unitCorrect;
        const hasUnitRate = ust.rate !== null && Number.isFinite(ust.rate);
        const safeUnitRate = hasUnitRate ? Math.min(100, Math.max(0, Math.round(ust.rate))) : null;
        const rateText = hasUnitRate ? ('正答率 ' + safeUnitRate + '%') : '正答率 —';
        const rateTitle = hasUnitRate
          ? ('正答率 ' + safeUnitRate + '%（' + unitCorrect + '/' + unitAttempts + '問正解）')
          : '正答率（未学習）';
        const compRate = Number.isFinite(ust.completionRate)
          ? Math.min(100, Math.max(0, ust.completionRate))
          : calcCompletionRate(unitAnswered, unitTotalQ);
        const compVis = getCompletionVisual(compRate, unitAnswered, unitTotalQ);
        const compText = '完了率 ' + compVis.pct + '%';
        const compTitle = '完了率 ' + compVis.pct + '%（' + unitAnswered + '/' + unitTotalQ + '問）';
        const unitRateStateClass = hasUnitRate ? 'has-attempts' : 'is-unstudied';
        return '<div class="unit-progress-item ' + compVis.stateClass + '" data-unit-id="' + escapeAttr(String(u.id || '')) + '" data-answered="' + unitAnswered + '" data-total="' + unitTotalQ + '" data-attempts="' + unitAttempts + '" data-correct="' + unitCorrect + '">' +
          '<div class="unit-progress-header">' +
            '<span class="unit-progress-name">' + escapeHtml(u.name) + '</span>' +
            '<span class="unit-progress-metrics">' +
              '<span class="unit-metric-rate ' + unitRateStateClass + '" title="' + escapeAttr(rateTitle) + '">' + iconText('target', rateText) + '</span>' +
              '<span class="unit-metric-comp ' + compVis.stateClass + '" title="' + escapeAttr(compTitle) + '">' + iconText(compVis.iconName, compText) + '</span>' +
            '</span>' +
          '</div>' +
          '<div class="unit-progress-bars" aria-hidden="true">' +
            '<div class="unit-progress-track unit-progress-track--rate">' +
              '<span class="unit-progress-track-label">正答</span>' +
              '<div class="unit-progress-bar unit-progress-bar--rate ' + unitRateStateClass + '">' +
                '<div class="unit-progress-fill unit-progress-fill--rate" style="width:' + (hasUnitRate ? safeUnitRate : 0) + '%"></div>' +
              '</div>' +
            '</div>' +
            '<div class="unit-progress-track unit-progress-track--comp">' +
              '<span class="unit-progress-track-label">完了</span>' +
              '<div class="unit-progress-bar unit-progress-bar--comp ' + compVis.stateClass + '">' +
                '<div class="unit-progress-fill unit-progress-fill--comp" style="width:' + compVis.pct + '%"></div>' +
              '</div>' +
            '</div>' +
          '</div>' +
        '</div>';
      }).join('');

      const effectiveTotal = subjTotalQ > 0 ? subjTotalQ : qCount;
      const subjCompletion = calcCompletionRate(subjAnswered, effectiveTotal);
      const unitDetailsHtml = units.length > 0
        ? '<details class="subject-unit-progress" onclick="event.stopPropagation()">' +
            '<summary onclick="event.stopPropagation()"><span>単元別の正答率・完了率 (' + units.length + '単元)</span><span class="unit-toggle-chevron" aria-hidden="true">▾</span></summary>' +
            '<div class="unit-progress-list">' + unitItemsHtml + '</div>' +
          '</details>'
        : '';

      const safeIdAttr = escapeAttr(String(s.id || ''));
      const subjCompVis = getCompletionVisual(subjCompletion, subjAnswered, effectiveTotal);
      // 500件上限で履歴から溢れた古い回答も単元進捗ストア側の累計で反映する
      const effectiveAttempts = subjUnitAttempts > st.total ? subjUnitAttempts : st.total;
      const effectiveCorrect = subjUnitAttempts > st.total ? subjUnitCorrect : (st.correct || 0);
      const effectiveRate = effectiveAttempts > 0 ? Math.round((effectiveCorrect / effectiveAttempts) * 100) : safeRate;
      const hasSubjAttempts = effectiveAttempts > 0;
      const rateStatClass = hasSubjAttempts ? 'subject-stat-rate has-attempts' : 'subject-stat-rate is-unstudied';
      const subjRateLabel = hasSubjAttempts ? ('正答率 ' + effectiveRate + '%') : '正答率 —';
      const subjRateTitle = hasSubjAttempts
        ? ('正答率 ' + effectiveRate + '%（' + effectiveCorrect + '/' + effectiveAttempts + '問正解）')
        : '正答率（未学習）';
      const subjCompTitle = '完了率 ' + subjCompVis.pct + '%（' + subjAnswered + '/' + effectiveTotal + '問回答済み）';
      return '<div class="card subject-card" data-subject-id="' + safeIdAttr + '" data-answered="' + subjAnswered + '" data-total="' + effectiveTotal + '" data-attempts="' + effectiveAttempts + '" data-correct="' + effectiveCorrect + '" style="--subject-color:' + color + '" onclick="App.openSubjectSetup(\'' + safeIdAttr + '\')">' +
        '<button type="button" class="subject-card-trigger" onclick="event.stopPropagation();App.openSubjectSetup(\'' + safeIdAttr + '\')">' +
          '<div class="subject-icon" aria-hidden="true" style="--subject-color:' + color + '">' + emoji + '</div>' +
          '<div class="subject-name">' + escapeHtml(s.name) + '</div>' +
          '<div class="subject-stats">' +
            '<span class="subject-stat-count">' + iconText('file-text', qCount + '問') + '</span>' +
            '<span class="' + rateStatClass + '" title="' + escapeAttr(subjRateTitle) + '">' + iconText('target', subjRateLabel) + '</span>' +
            '<span class="subject-stat-comp ' + subjCompVis.stateClass + '" title="' + escapeAttr(subjCompTitle) + '">' + iconText(subjCompVis.iconName, '完了率 ' + subjCompVis.pct + '%') + '</span>' +
            '<span class="subject-stat-fav">' + iconText('star', favActiveCount + '問', 'ui-icon--filled') + '</span>' +
          '</div>' +
        '</button>' +
        '<div class="subject-card-actions">' +
          '<button type="button" class="btn-subject-favorite-quiz' + (favActiveCount === 0 ? ' is-empty' : '') + '" onclick="event.stopPropagation();App.startFavoriteQuiz(\'' + safeIdAttr + '\')">' + iconText('star', 'お気に入り出題 (' + favActiveCount + ')', 'ui-icon--filled') + '</button>' +
        '</div>' +
        unitDetailsHtml +
      '</div>';
    }).join('');
  }

  function renderCategoryFilter(active) {
    const cats = [...new Set(subjects.map(s => s.category))];
    const el = document.getElementById('category-filter');
    if (!el) return;
    el.innerHTML = '<button type="button" class="category-btn' + (!active ? ' active' : '') + '" aria-pressed="' + (!active ? 'true' : 'false') + '" onclick="App.filterCategory(null)">すべて</button>' +
      cats.map(c => {
        const isActive = active === c;
        return '<button type="button" class="category-btn' + (isActive ? ' active' : '') + '" aria-pressed="' + (isActive ? 'true' : 'false') + '" onclick="App.filterCategory(\'' + c + '\')">' + c + '</button>';
      }).join('');
  }

  function filterCategory(cat) { renderSubjects(cat); }

  // === 出題設定 ===
  function getSetupRange(subjectId = selectedSubjectId) {
    const maxNum = getSubjectMaxWordNum(subjectId) || 1900;
    const startEl = document.getElementById('setup-range-start');
    const endEl = document.getElementById('setup-range-end');
    let start = startEl ? parseInt(startEl.value, 10) : 1;
    let end = endEl ? parseInt(endEl.value, 10) : maxNum;
    if (isNaN(start) || start < 1) start = 1;
    if (isNaN(end) || end > maxNum) end = maxNum;
    if (start > maxNum) start = maxNum;
    if (end < 1) end = 1;
    if (start > end) { const tmp = start; start = end; end = tmp; }
    return { start, end };
  }

  function validateSetupRange(autoFixInputs = false) {
    const feedbackEl = typeof document !== 'undefined' ? document.getElementById('setup-range-feedback') : null;
    if (!getVocabBookConfig(selectedSubjectId)) {
      if (feedbackEl) {
        feedbackEl.hidden = true;
        feedbackEl.textContent = '';
      }
      return true;
    }
    const maxNum = getSubjectMaxWordNum(selectedSubjectId) || 1900;
    const startEl = document.getElementById('setup-range-start');
    const endEl = document.getElementById('setup-range-end');
    const rawStart = startEl ? parseInt(startEl.value, 10) : NaN;
    const rawEnd = endEl ? parseInt(endEl.value, 10) : NaN;
    const norm = getSetupRange(selectedSubjectId);
    const hasRawNumbers = !isNaN(rawStart) && !isNaN(rawEnd);
    const isInverted = hasRawNumbers && rawStart > rawEnd;
    const outOfBounds = hasRawNumbers && (rawStart < 1 || rawEnd < 1 || rawStart > maxNum || rawEnd > maxNum);

    if (autoFixInputs && startEl && endEl) {
      startEl.value = norm.start;
      endEl.value = norm.end;
    }

    if (feedbackEl) {
      if (isInverted) {
        feedbackEl.textContent = autoFixInputs
          ? `開始番号が終了番号より大きかったため ${norm.start}〜${norm.end} に自動補正しました`
          : `開始番号 (${rawStart}) が終了番号 (${rawEnd}) を超えています（自動補正して ${norm.start}〜${norm.end} で計算します）`;
        feedbackEl.hidden = false;
      } else if (autoFixInputs && outOfBounds) {
        feedbackEl.textContent = `範囲は 1〜${maxNum} の間に補正しました（No.${norm.start}〜${norm.end}）`;
        feedbackEl.hidden = false;
      } else {
        feedbackEl.hidden = true;
        feedbackEl.textContent = '';
      }
    }
    return !isInverted;
  }

  function syncSetupCountPresetButtons(currentVal, poolLength) {
    const presetContainer = typeof document !== 'undefined' ? document.getElementById('setup-count-presets') : null;
    if (!presetContainer || typeof presetContainer.querySelectorAll !== 'function') return;
    const allTarget = poolLength > 0 ? Math.min(500, poolLength) : null;
    presetContainer.querySelectorAll('.setup-count-preset-btn').forEach(btn => {
      const presetKey = btn.dataset ? btn.dataset.count : '';
      let active = false;
      if (presetKey === 'all') {
        active = selectedCountPreset === 'all' && allTarget !== null && currentVal === allTarget;
      } else {
        const presetNum = parseInt(presetKey, 10);
        active = selectedCountPreset !== 'all' && !isNaN(presetNum) && currentVal === presetNum;
      }
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function setSetupQuestionCount(preset) {
    const pool = getFilteredSetupPool();
    let targetCount;
    if (preset === 'all') {
      selectedCountPreset = 'all';
      targetCount = pool.length > 0 ? Math.max(1, Math.min(500, pool.length)) : 10;
    } else {
      const parsed = parseInt(preset, 10);
      if (isNaN(parsed) || parsed < 1) return;
      selectedCountPreset = String(parsed);
      targetCount = Math.max(1, Math.min(500, parsed));
    }
    const setupCountNum = document.getElementById('setup-count-num');
    const setupCountRange = document.getElementById('setup-count-range');
    if (setupCountNum) setupCountNum.value = targetCount;
    if (setupCountRange) setupCountRange.value = Math.min(targetCount, 200);
    updateQuestionCount(targetCount);
    updateFilterSummary();
  }

  /**
   * 出題タイプ指定（'all' / 単一文字列 / Array / Set）をフィルタ用 Set（全選択時は null）へ正規化する
   */
  function normalizeTypeFilters(typeFilter) {
    if (!typeFilter || typeFilter === 'all') return null;
    let items;
    if (typeFilter instanceof Set) {
      items = Array.from(typeFilter);
    } else if (Array.isArray(typeFilter)) {
      items = typeFilter;
    } else if (typeof typeFilter === 'string') {
      items = [typeFilter];
    } else {
      return null;
    }
    const cleaned = items.filter(t => typeof t === 'string' && t.length > 0);
    if (cleaned.length === 0 || cleaned.includes('all')) return null;
    const set = new Set(cleaned);
    if (ALL_QUIZ_TYPES.every(t => set.has(t))) return null;
    return set;
  }

  /**
   * 現在の出題設定モーダルのタイプボタン表示（.active / aria-pressed）を状態と同期する
   */
  function syncQuizTypeButtons() {
    document.querySelectorAll('#filter-type-group [data-type]').forEach(b => {
      const t = b.dataset ? b.dataset.type : '';
      const active = t === 'all'
        ? isAllQuizTypesMode
        : (!isAllQuizTypesMode && quizTypeFilters.has(t));
      b.classList.toggle('active', active);
      b.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function getSetupFavoritesOnlyState() {
    const el = typeof document !== 'undefined' ? document.getElementById('setup-favorites-only') : null;
    if (el && typeof el.checked === 'boolean') return el.checked;
    return setupFavoritesOnly;
  }

  function setSetupFavoritesOnly(enabled) {
    setupFavoritesOnly = Boolean(enabled);
    const el = typeof document !== 'undefined' ? document.getElementById('setup-favorites-only') : null;
    if (el) el.checked = setupFavoritesOnly;
    updateFilterSummary();
  }

  function getFilteredSetupPool(opts = {}) {
    const { includeExcluded = false, ignoreFavoritesOnly = false, favMap: extFavMap = null, exclMap: extExclMap = null } = opts || {};
    const unitId = document.getElementById('setup-unit') ? document.getElementById('setup-unit').value : 'all';
    const isRangeVocab = Boolean(getVocabBookConfig(selectedSubjectId));
    let pool = (questionsBySubject.get(selectedSubjectId) || []).slice();
    if (isRangeVocab) {
      const { start, end } = getSetupRange(selectedSubjectId);
      pool = pool.filter(q => q.wordNum >= start && q.wordNum <= end);
      if (quizDirectionFilter && quizDirectionFilter !== 'random') {
        pool = pool.filter(q => q.direction === quizDirectionFilter);
      }
    } else {
      if (unitId && unitId !== 'all') pool = pool.filter(q => q.unitId === unitId);
      if (difficultyFilter && difficultyFilter !== 'all') pool = pool.filter(q => q.difficulty === parseInt(difficultyFilter));
    }
    const activeTypes = isAllQuizTypesMode ? null : normalizeTypeFilters(quizTypeFilters);
    if (activeTypes) pool = pool.filter(q => activeTypes.has(q.type));
    if (!ignoreFavoritesOnly && getSetupFavoritesOnlyState()) {
      const favMap = extFavMap || (typeof Storage.getFavorites === 'function' ? Storage.getFavorites() : null);
      pool = favMap
        ? pool.filter(q => Object.prototype.hasOwnProperty.call(favMap, String(q.id)))
        : pool.filter(q => isQuestionFavorite(q.id));
    }
    if (!includeExcluded) {
      const exclMap = extExclMap || (typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null);
      pool = exclMap
        ? pool.filter(q => !Object.prototype.hasOwnProperty.call(exclMap, String(q.id)))
        : pool.filter(q => !isQuestionExcluded(q.id));
    }
    return pool;
  }

  function applySetupVocabRangeBounds(subjectId) {
    const vocabCfg = getVocabBookConfig(subjectId);
    if (!vocabCfg) return;
    const maxNum = getSubjectMaxWordNum(subjectId) || 1900;
    const rangeLabel = document.getElementById('setup-range-label');
    if (rangeLabel) rangeLabel.textContent = `出題番号の範囲指定（1〜${maxNum}）`;
    const rangeStartEl = document.getElementById('setup-range-start');
    const rangeEndEl = document.getElementById('setup-range-end');
    if (rangeStartEl && rangeEndEl) {
      rangeStartEl.min = 1;
      rangeStartEl.max = maxNum;
      rangeEndEl.min = 1;
      rangeEndEl.max = maxNum;
      rangeStartEl.value = 1;
      rangeEndEl.value = maxNum;
    }
    validateSetupRange(false);
  }

  function openSubjectSetup(subjectId) {
    selectedSubjectId = subjectId;
    const subj = subjects.find(s => s.id === subjectId);
    if (!subj) return;
    const vocabCfg = getVocabBookConfig(subjectId);
    const isRangeVocab = Boolean(vocabCfg);
    const maxNum = isRangeVocab ? getSubjectMaxWordNum(subjectId) : 0;

    document.getElementById('setup-subject-title').textContent = subj.name + ' - 出題設定';
    const unitSelect = document.getElementById('setup-unit');
    unitSelect.innerHTML = '<option value="all">すべて</option>' + subj.units.map(u => '<option value="' + escapeAttr(String(u.id || '')) + '">' + escapeHtml(u.name) + '</option>').join('');
    unitSelect.value = 'all';
    isAllQuizTypesMode = true;
    quizTypeFilters = new Set(ALL_QUIZ_TYPES);
    difficultyFilter = 'all';
    quizDirectionFilter = 'random';
    setupFavoritesOnly = false;
    const favOnlyEl = document.getElementById('setup-favorites-only');
    if (favOnlyEl) favOnlyEl.checked = false;
    syncQuizTypeButtons();
    document.querySelectorAll('#filter-diff-group [data-diff]').forEach(b => b.classList.toggle('active', b.dataset.diff === 'all'));
    document.querySelectorAll('#filter-direction-group [data-dir]').forEach(b => b.classList.toggle('active', b.dataset.dir === 'random'));

    // 出題数の初期化と双方向同期
    selectedCountPreset = null;
    const settings = Storage.getSettings() || {};
    const parsedSettingCount = parseInt(settings.questionCount, 10);
    const initialCount = !isNaN(parsedSettingCount) && parsedSettingCount >= 1 ? parsedSettingCount : 10;
    const setupCountNum = document.getElementById('setup-count-num');
    const setupCountRange = document.getElementById('setup-count-range');
    const syncQuestionCountControls = (val, updateNumInput) => {
      if (setupCountNum && updateNumInput) setupCountNum.value = val;
      if (setupCountRange) setupCountRange.value = Math.min(val, 200);
    };
    if (setupCountNum) {
      setupCountNum.value = initialCount;
      setupCountNum.oninput = function () {
        selectedCountPreset = null;
        const raw = parseInt(this.value, 10);
        if (isNaN(raw)) return;
        const clamped = Math.max(1, Math.min(500, raw));
        if (raw > 500) this.value = clamped;
        syncQuestionCountControls(clamped, false);
        updateQuestionCount(clamped);
        updateFilterSummary();
      };
      setupCountNum.onchange = function () {
        selectedCountPreset = null;
        const raw = parseInt(this.value, 10);
        const cur = parseInt((Storage.getSettings() || {}).questionCount, 10);
        const fallback = !isNaN(cur) && cur >= 1 ? cur : 10;
        const clamped = Math.max(1, Math.min(500, isNaN(raw) ? fallback : raw));
        syncQuestionCountControls(clamped, true);
        updateQuestionCount(clamped);
        updateFilterSummary();
      };
    }
    if (setupCountRange) {
      setupCountRange.value = Math.min(initialCount, 200);
      setupCountRange.oninput = function () {
        selectedCountPreset = null;
        const raw = parseInt(this.value, 10);
        const clamped = isNaN(raw) ? 10 : Math.max(1, Math.min(200, raw));
        syncQuestionCountControls(clamped, true);
        updateQuestionCount(clamped);
        updateFilterSummary();
      };
      setupCountRange.onchange = setupCountRange.oninput;
    }

    // 範囲指定単語帳専用UIの切り替え（難易度廃止・範囲指定・出題方式追加）
    const diffContainer = document.getElementById('setup-diff-group-container');
    const summaryDiffItem = document.getElementById('summary-diff-item');
    const dirContainer = document.getElementById('setup-direction-group-container');
    const summaryDirItem = document.getElementById('summary-dir-item');
    const rangeContainer = document.getElementById('setup-range-group-container');
    const summaryRangeItem = document.getElementById('summary-range-item');

    if (diffContainer) diffContainer.style.display = isRangeVocab ? 'none' : 'block';
    if (summaryDiffItem) summaryDiffItem.style.display = isRangeVocab ? 'none' : '';
    if (dirContainer) dirContainer.style.display = isRangeVocab ? 'block' : 'none';
    if (summaryDirItem) summaryDirItem.style.display = isRangeVocab ? '' : 'none';
    if (rangeContainer) rangeContainer.style.display = isRangeVocab ? 'block' : 'none';
    if (summaryRangeItem) summaryRangeItem.style.display = isRangeVocab ? '' : 'none';

    const rangeStartEl = document.getElementById('setup-range-start');
    const rangeEndEl = document.getElementById('setup-range-end');
    if (isRangeVocab) {
      const effectiveMax = maxNum || 1900;
      const rangeLabel = document.getElementById('setup-range-label');
      if (rangeLabel) rangeLabel.textContent = `出題番号の範囲指定（1〜${effectiveMax}）`;
      const ejBtn = document.querySelector('#filter-direction-group [data-dir="ej"]');
      const jeBtn = document.querySelector('#filter-direction-group [data-dir="je"]');
      if (ejBtn) ejBtn.textContent = vocabCfg.dirButtonLabels.ej;
      if (jeBtn) jeBtn.textContent = vocabCfg.dirButtonLabels.je;

      if (rangeStartEl && rangeEndEl) {
        rangeStartEl.min = 1;
        rangeStartEl.max = effectiveMax;
        rangeEndEl.min = 1;
        rangeEndEl.max = effectiveMax;
        rangeStartEl.value = 1;
        rangeEndEl.value = effectiveMax;
        const syncRangeInput = (autoFix) => {
          unitSelect.value = 'all';
          validateSetupRange(autoFix);
          updateFilterSummary();
        };
        rangeStartEl.oninput = () => syncRangeInput(false);
        rangeEndEl.oninput = () => syncRangeInput(false);
        rangeStartEl.onchange = () => syncRangeInput(true);
        rangeEndEl.onchange = () => syncRangeInput(true);
      }
    }
    validateSetupRange(false);

    // 単語帳教科の場合は「単語一覧を見る」ボタンを表示
    const vocabBtn = document.getElementById('btn-vocab-list');
    if (vocabBtn) vocabBtn.style.display = isRangeVocab ? 'block' : 'none';

    // 単元変更時にもサマリーと番号範囲を連動更新
    unitSelect.onchange = function() {
      if (isRangeVocab && rangeStartEl && rangeEndEl) {
        const curMax = getSubjectMaxWordNum(subjectId) || 1900;
        if (unitSelect.value === 'all') {
          rangeStartEl.value = 1;
          rangeEndEl.value = curMax;
        } else {
          const cached = vocabCache[subjectId];
          const unitWords = cached && cached.units ? cached.units[unitSelect.value] : null;
          if (unitWords && unitWords.length > 0) {
            let minN = Infinity;
            let maxN = -Infinity;
            for (const w of unitWords) {
              if (w.num < minN) minN = w.num;
              if (w.num > maxN) maxN = w.num;
            }
            rangeStartEl.value = minN;
            rangeEndEl.value = maxN;
          }
        }
        validateSetupRange(false);
      }
      updateFilterSummary();
    };
    updateFilterSummary();
    UI.openModal('modal-subject-setup');

    if (!isSubjectLoaded(subjectId)) {
      return ensureSubjectLoaded(subjectId)
        .then(() => {
          if (selectedSubjectId === subjectId) {
            if (isRangeVocab) applySetupVocabRangeBounds(subjectId);
            updateFilterSummary();
          }
        })
        .catch((err) => {
          console.error('教科バンドル読み込みエラー:', subjectId, err);
          UI.showToast('問題データの読み込みに失敗しました', 'error');
        });
    }
  }

  /**
   * 問題タイプを「すべて」選択状態へリセットする
   */
  function selectAllQuizTypes() {
    isAllQuizTypesMode = true;
    quizTypeFilters = new Set(ALL_QUIZ_TYPES);
    syncQuizTypeButtons();
    updateFilterSummary();
  }

  function setQuizType(btn) {
    if (!btn || !btn.dataset) return;
    const type = btn.dataset.type;
    if (!type) return;
    if (type === 'all') {
      selectAllQuizTypes();
      return;
    }
    if (isAllQuizTypesMode) {
      // 「すべて」状態から個別タイプを選択したときはその1種へ絞り込む
      isAllQuizTypesMode = false;
      quizTypeFilters = new Set([type]);
    } else if (quizTypeFilters.has(type)) {
      // 0件選択を防止するため、最後の1種は解除させない
      if (quizTypeFilters.size <= 1) {
        UI.showToast('問題タイプを1つ以上選択してください', 'warning');
        syncQuizTypeButtons();
        return;
      }
      quizTypeFilters.delete(type);
    } else {
      quizTypeFilters.add(type);
    }
    syncQuizTypeButtons();
    updateFilterSummary();
  }

  function setDifficulty(btn) {
    difficultyFilter = btn.dataset.diff;
    btn.closest('.filter-btn-group').querySelectorAll('.btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    updateFilterSummary();
  }

  function setQuizDirection(btn) {
    quizDirectionFilter = btn.dataset.dir;
    btn.closest('.filter-btn-group').querySelectorAll('.btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    updateFilterSummary();
  }

  function updateFilterSummary() {
    const typeLabels = { '選択': '選択式', '記述': '記述式', '○×': '○×' };
    const diffLabels = { 'all': 'すべて', '1': '基礎', '2': '標準', '3': '応用' };
    const vocabCfg = getVocabBookConfig(selectedSubjectId);
    const dirLabels = vocabCfg ? vocabCfg.dirSummary : { 'ej': '正方向', 'je': '逆方向', 'random': 'ランダム' };
    const summaryType = document.getElementById('summary-type');
    const summaryDiff = document.getElementById('summary-diff');
    const summaryDir = document.getElementById('summary-dir');
    const summaryRange = document.getElementById('summary-range');
    const summaryCount = document.getElementById('summary-count');
    const summaryQuizCount = document.getElementById('summary-quiz-count');
    const unitStatsHint = document.getElementById('setup-unit-stats');
    if (summaryType) {
      if (isAllQuizTypesMode || ALL_QUIZ_TYPES.every(t => quizTypeFilters.has(t))) {
        summaryType.textContent = 'すべて';
      } else {
        const ordered = ALL_QUIZ_TYPES.filter(t => quizTypeFilters.has(t));
        summaryType.textContent = ordered.map(t => typeLabels[t] || t).join('・');
      }
    }
    if (summaryDiff) summaryDiff.textContent = diffLabels[difficultyFilter] || difficultyFilter;
    if (summaryDir) summaryDir.textContent = dirLabels[quizDirectionFilter] || quizDirectionFilter;
    if (summaryRange && vocabCfg) {
      const { start, end } = getSetupRange(selectedSubjectId);
      summaryRange.textContent = `No.${start}〜${end}`;
    }
    const subjLoading = !isSubjectLoaded(selectedSubjectId);
    const favMapOnce = typeof Storage.getFavorites === 'function' ? Storage.getFavorites() : null;
    const exclMapOnce = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;
    const pool = subjLoading ? [] : getFilteredSetupPool({ favMap: favMapOnce, exclMap: exclMapOnce });
    if (summaryCount) summaryCount.textContent = subjLoading ? '読み込み中...' : (pool.length + '問');
    const favDescEl = document.getElementById('setup-favorites-desc');
    if (favDescEl) {
      if (subjLoading) {
        favDescEl.textContent = 'この条件のお気に入り: 読み込み中...';
      } else {
        const baseNonExcl = getFilteredSetupPool({ includeExcluded: false, ignoreFavoritesOnly: true, favMap: favMapOnce, exclMap: exclMapOnce });
        const favMatchCount = favMapOnce
          ? baseNonExcl.filter(q => Object.prototype.hasOwnProperty.call(favMapOnce, String(q.id))).length
          : baseNonExcl.filter(q => isQuestionFavorite(q.id)).length;
        favDescEl.textContent = `この条件のお気に入り: ${favMatchCount}問（除外済みを除く）`;
      }
    }

    const setupCountNum = document.getElementById('setup-count-num');
    const setupCountRange = document.getElementById('setup-count-range');
    const settingsCount = parseInt((Storage.getSettings() || {}).questionCount, 10);
    if (selectedCountPreset === 'all' && pool.length > 0) {
      const syncedAll = Math.max(1, Math.min(500, pool.length));
      if (setupCountNum) setupCountNum.value = syncedAll;
      if (setupCountRange) setupCountRange.value = Math.min(syncedAll, 200);
    }
    const rawCount = setupCountNum ? parseInt(setupCountNum.value, 10) : NaN;
    const requestedCount = !isNaN(rawCount)
      ? rawCount
      : (!isNaN(settingsCount) && settingsCount >= 1 ? settingsCount : 10);
    const effectiveQuizCount = subjLoading
      ? Math.max(1, requestedCount)
      : (pool.length > 0 ? Math.min(pool.length, Math.max(1, requestedCount)) : 0);
    if (summaryQuizCount) summaryQuizCount.textContent = subjLoading ? '読み込み中...' : (effectiveQuizCount + '問');
    syncSetupCountPresetButtons(requestedCount, pool.length);

    const startBtn = typeof document !== 'undefined' ? document.getElementById('btn-start-quiz-setup') : null;
    const emptyWarnEl = typeof document !== 'undefined' ? document.getElementById('setup-empty-warning') : null;
    if (subjLoading) {
      if (startBtn) {
        startBtn.disabled = true;
        if (typeof startBtn.setAttribute === 'function') startBtn.setAttribute('aria-disabled', 'true');
      }
      if (emptyWarnEl) emptyWarnEl.hidden = true;
    } else if (pool.length === 0) {
      if (startBtn) {
        startBtn.disabled = true;
        if (typeof startBtn.setAttribute === 'function') startBtn.setAttribute('aria-disabled', 'true');
      }
      if (emptyWarnEl) {
        const isFavOnly = getSetupFavoritesOnlyState();
        if (isFavOnly) {
          const favBeforeExcl = getFilteredSetupPool({ includeExcluded: true, ignoreFavoritesOnly: false, favMap: favMapOnce, exclMap: exclMapOnce });
          emptyWarnEl.textContent = favBeforeExcl.length > 0
            ? 'お気に入り問題がすべて出題除外されています。問題一覧から除外設定を確認してください。'
            : 'お気に入り登録された問題が条件内にありません。お気に入り解除または条件を変更してください。';
        } else {
          const allMatching = getFilteredSetupPool({ includeExcluded: true, ignoreFavoritesOnly: true, favMap: favMapOnce, exclMap: exclMapOnce });
          emptyWarnEl.textContent = allMatching.length > 0
            ? '条件内の問題がすべて出題除外されています。問題一覧から除外設定を変更してください。'
            : '条件に一致する問題がありません。単元・難易度・タイプ等の条件を変更してください。';
        }
        emptyWarnEl.hidden = false;
      }
    } else {
      if (startBtn) {
        startBtn.disabled = false;
        if (typeof startBtn.setAttribute === 'function') startBtn.setAttribute('aria-disabled', 'false');
      }
      if (emptyWarnEl) {
        emptyWarnEl.hidden = true;
      }
    }

    if (unitStatsHint) {
      renderSetupUnitStats();
    }
  }

  function renderSetupUnitStats() {
    const unitStatsHint = typeof document !== 'undefined' ? document.getElementById('setup-unit-stats') : null;
    if (!unitStatsHint || !selectedSubjectId) return;
    const subjLoading = !isSubjectLoaded(selectedSubjectId);
    const subj = subjects.find(s => s.id === selectedSubjectId);
    const unitSelectEl = document.getElementById('setup-unit');
    const unitId = unitSelectEl ? unitSelectEl.value : 'all';
    const unitStatsMap = typeof Storage.getUnitStats === 'function'
      ? Storage.getUnitStats(allQuestions, effectiveUnitTotalsMap)
      : {};
    let hintLabel = '単元';
    let attempts = 0;
    let correct = 0;
    let answeredQuestions = 0;
    let totalQuestions = 0;
    let rate = null;
    let completionRate = 0;

    if (unitId && unitId !== 'all') {
      const unitObj = subj && Array.isArray(subj.units) ? subj.units.find(u => u.id === unitId) : null;
      hintLabel = unitObj ? unitObj.name : unitId;
      const ust = unitStatsMap[unitId];
      if (ust) {
        attempts = ust.attempts || 0;
        correct = ust.correct || 0;
        answeredQuestions = ust.answeredQuestions || 0;
        totalQuestions = ust.totalQuestions || 0;
        rate = ust.rate;
        completionRate = Number.isFinite(ust.completionRate)
          ? ust.completionRate
          : calcCompletionRate(answeredQuestions, totalQuestions);
      } else {
        const subjPool = questionsBySubject.get(selectedSubjectId) || [];
        totalQuestions = subjLoading && manifestData && manifestData.unitTotals
          ? (manifestData.unitTotals[unitId] || 0)
          : subjPool.filter(q => q.unitId === unitId).length;
      }
    } else {
      hintLabel = '全単元';
      const units = subj && Array.isArray(subj.units) ? subj.units : [];
      for (let i = 0; i < units.length; i++) {
        const ust = unitStatsMap[units[i].id];
        if (ust) {
          attempts += ust.attempts || 0;
          correct += ust.correct || 0;
          answeredQuestions += ust.answeredQuestions || 0;
          totalQuestions += ust.totalQuestions || 0;
        }
      }
      if (totalQuestions === 0) {
        totalQuestions = subjLoading && manifestData && manifestData.subjectCounts
          ? (manifestData.subjectCounts[selectedSubjectId] || 0)
          : (questionsBySubject.get(selectedSubjectId) || []).length;
      }
      rate = attempts > 0 ? Math.round((correct / attempts) * 100) : null;
      completionRate = calcCompletionRate(answeredQuestions, totalQuestions);
    }

    const hasSetupRate = rate !== null && Number.isFinite(rate);
    const safeSetupRate = hasSetupRate ? Math.min(100, Math.max(0, Math.round(rate))) : null;
    const safeRateText = hasSetupRate ? (safeSetupRate + '%') : '—（未学習）';
    const setupRateStateClass = hasSetupRate ? 'has-attempts' : 'is-unstudied';
    const safeCompRate = Number.isFinite(completionRate) ? Math.min(100, Math.max(0, completionRate)) : 0;
    const setupCompVis = getCompletionVisual(safeCompRate, answeredQuestions, totalQuestions);
    unitStatsHint.innerHTML =
      '<div class="setup-unit-stats-row" data-unit-id="' + escapeAttr(String(unitId || 'all')) + '" data-answered="' + answeredQuestions + '" data-total="' + totalQuestions + '" data-attempts="' + attempts + '" data-correct="' + correct + '">' +
        '<span class="setup-unit-stats-title">' + escapeHtml(hintLabel) + '</span>' +
        '<span class="setup-unit-stats-metrics">' +
          '<span class="setup-unit-rate ' + setupRateStateClass + '" title="' + (hasSetupRate ? ('正答率 ' + safeSetupRate + '%（' + correct + '/' + attempts + '問正解）') : '正答率（未学習）') + '">' + iconSvg('target') + ' 正答率 <strong>' + safeRateText + '</strong></span>' +
          '<span class="setup-unit-comp ' + setupCompVis.stateClass + '" title="完了率 ' + setupCompVis.pct + '%（' + answeredQuestions + '/' + totalQuestions + '問）">' + iconSvg(setupCompVis.iconName) + ' 完了率 <strong>' + setupCompVis.pct + '%</strong><span class="setup-unit-comp-fraction">（' + answeredQuestions + '/' + totalQuestions + '問）</span></span>' +
        '</span>' +
      '</div>' +
      '<div class="unit-progress-bars" aria-hidden="true">' +
        '<div class="unit-progress-track unit-progress-track--rate">' +
          '<span class="unit-progress-track-label">正答率</span>' +
          '<div class="unit-progress-bar unit-progress-bar--rate ' + setupRateStateClass + '">' +
            '<div class="unit-progress-fill unit-progress-fill--rate" style="width:' + (hasSetupRate ? safeSetupRate : 0) + '%"></div>' +
          '</div>' +
        '</div>' +
        '<div class="unit-progress-track unit-progress-track--comp">' +
          '<span class="unit-progress-track-label">完了率</span>' +
          '<div class="unit-progress-bar unit-progress-bar--comp ' + setupCompVis.stateClass + '">' +
            '<div class="unit-progress-fill unit-progress-fill--comp" style="width:' + setupCompVis.pct + '%"></div>' +
          '</div>' +
        '</div>' +
      '</div>';
  }

  // === クイズエンジン ===
  function _startQuizFromSetupSync() {
    validateSetupRange(true);
    const unitEl = document.getElementById('setup-unit');
    const unitId = unitEl ? unitEl.value : 'all';
    const isFavOnly = getSetupFavoritesOnlyState();
    const extraOpts = getVocabBookConfig(selectedSubjectId)
      ? { directionFilter: quizDirectionFilter, range: getSetupRange(selectedSubjectId), favoritesOnly: isFavOnly }
      : (isFavOnly ? { favoritesOnly: true } : null);
    const pool = getFilteredSetupPool();
    if (pool.length === 0) {
      updateFilterSummary();
      if (isFavOnly) {
        const favBeforeExcl = getFilteredSetupPool({ includeExcluded: true, ignoreFavoritesOnly: false });
        UI.showToast(
          favBeforeExcl.length > 0 ? '出題除外されていない問題がありません' : 'お気に入り問題がありません',
          favBeforeExcl.length > 0 ? 'warning' : 'info'
        );
      } else {
        const allMatching = getFilteredSetupPool({ includeExcluded: true, ignoreFavoritesOnly: true });
        UI.showToast(
          allMatching.length > 0 ? '出題除外されていない問題がありません' : '該当する問題がありません',
          'warning'
        );
      }
      return;
    }
    const setupCountEl = document.getElementById('setup-count-num');
    const settingsCount = parseInt((Storage.getSettings() || {}).questionCount, 10);
    const rawCount = setupCountEl ? parseInt(setupCountEl.value, 10) : NaN;
    const requestedCount = !isNaN(rawCount)
      ? rawCount
      : (!isNaN(settingsCount) && settingsCount >= 1 ? settingsCount : 10);
    const selectedCount = Math.min(pool.length, Math.max(1, requestedCount));
    const typeArg = isAllQuizTypesMode || ALL_QUIZ_TYPES.every(t => quizTypeFilters.has(t))
      ? 'all'
      : ALL_QUIZ_TYPES.filter(t => quizTypeFilters.has(t));
    UI.closeModal('modal-subject-setup');
    return startQuiz(selectedSubjectId, unitId, typeArg, difficultyFilter, extraOpts, selectedCount);
  }

  function startQuizFromSetup() {
    if (!isSubjectLoaded(selectedSubjectId)) {
      const targetSid = selectedSubjectId;
      return ensureSubjectLoaded(targetSid)
        .then(() => {
          if (getVocabBookConfig(targetSid)) applySetupVocabRangeBounds(targetSid);
          return _startQuizFromSetupSync();
        })
        .catch(() => UI.showToast('問題データの読み込みに失敗しました', 'error'));
    }
    return _startQuizFromSetupSync();
  }

  function openQuestionList() {
    const unitEl = document.getElementById('setup-unit');
    const unitId = unitEl ? unitEl.value : 'all';
    const subj = subjects.find(s => s.id === selectedSubjectId);
    const unit = subj && unitId !== 'all' ? subj.units.find(u => u.id === unitId) : null;
    let rangeSuffix = '';
    if (getVocabBookConfig(selectedSubjectId)) {
      const { start, end } = getSetupRange(selectedSubjectId);
      rangeSuffix = ` (No.${start}〜${end})`;
    }

    const titleEl = document.getElementById('qlist-title');
    if (titleEl) titleEl.textContent = (subj ? subj.name : '') + (unit ? ' / ' + unit.name : rangeSuffix) + ' の問題一覧';
    questionEditMode = false;
    const editBtn = document.getElementById('btn-qlist-edit');
    if (editBtn) { editBtn.innerHTML = iconText('trash', '編集'); editBtn.classList.remove('active'); }
    qlistFilterMode = getSetupFavoritesOnlyState() ? 'favorites' : 'all';
    qlistUnitFilter = 'all';
    qlistCurrentLimit = 200;
    qlistCollapsedUnits.clear();
    qlistGroupRenderCache.clear();
    const unitFilterEl = typeof document !== 'undefined' ? document.getElementById('qlist-unit-filter') : null;
    if (unitFilterEl) unitFilterEl.value = 'all';
    const container = document.getElementById('qlist-container');
    if (container && typeof container.scrollTop === 'number') container.scrollTop = 0;

    if (!isSubjectLoaded(selectedSubjectId)) {
      const statsEl = document.getElementById('qlist-stats');
      if (statsEl) statsEl.textContent = '読み込み中...';
      if (container) {
        container.innerHTML =
          '<div class="perf-skeleton-list" aria-busy="true" aria-label="問題一覧を読み込み中">' +
            '<div class="card perf-skeleton-card"></div>' +
            '<div class="card perf-skeleton-card"></div>' +
            '<div class="card perf-skeleton-card"></div>' +
          '</div>';
      }
      UI.openModal('modal-question-list');
      const targetSid = selectedSubjectId;
      return ensureSubjectLoaded(targetSid)
        .then(() => {
          if (selectedSubjectId === targetSid) {
            renderQuestionList(null, 200);
          }
        })
        .catch(() => {
          if (container) container.innerHTML = '<p class="text-muted" style="text-align:center;padding:20px">問題の読み込みに失敗しました</p>';
        });
    }

    renderQuestionList(null, 200);
    UI.openModal('modal-question-list');
  }

  function setQlistFilter(mode) {
    if (mode !== 'all' && mode !== 'favorites' && mode !== 'excluded') {
      mode = 'all';
    }
    qlistFilterMode = mode;
    qlistCurrentLimit = 200;
    const container = document.getElementById('qlist-container');
    if (container && typeof container.scrollTop === 'number') container.scrollTop = 0;
    renderQuestionList(null, 200);
  }

  function setQlistUnitFilter(unitId) {
    qlistUnitFilter = unitId || 'all';
    qlistCurrentLimit = 200;
    const unitFilterEl = typeof document !== 'undefined' ? document.getElementById('qlist-unit-filter') : null;
    if (unitFilterEl && unitFilterEl.value !== qlistUnitFilter) {
      unitFilterEl.value = qlistUnitFilter;
    }
    const container = document.getElementById('qlist-container');
    if (container && typeof container.scrollTop === 'number') container.scrollTop = 0;
    renderQuestionList(null, 200);
  }

  // 単元定義順（subjects.json）で問題をグループ化する。未一致のカスタム問題は「その他」にまとめる
  function groupQuestionsByUnit(questions, subjectId) {
    const targetSubjectId = subjectId || selectedSubjectId || (questions[0] && questions[0].subjectId) || '';
    const subj = subjects.find(s => s.id === targetSubjectId);
    const orderedUnits = (subj && Array.isArray(subj.units)) ? subj.units : [];
    const unitBuckets = new Map();
    for (const u of orderedUnits) {
      if (u && u.id && !unitBuckets.has(u.id)) {
        unitBuckets.set(u.id, { unitId: u.id, unitName: u.name || u.id, items: [] });
      }
    }
    const otherItems = [];
    for (const q of questions) {
      if (!q) continue;
      if (q.unitId && unitBuckets.has(q.unitId)) {
        unitBuckets.get(q.unitId).items.push(q);
      } else {
        otherItems.push(q);
      }
    }
    const groups = [];
    for (const bucket of unitBuckets.values()) {
      if (bucket.items.length > 0) groups.push(bucket);
    }
    if (otherItems.length > 0) {
      groups.push({ unitId: QLIST_OTHER_UNIT_ID, unitName: 'その他', items: otherItems });
    }
    return groups;
  }

  function resolveQlistUnitName(unitId) {
    if (!unitId || unitId === QLIST_OTHER_UNIT_ID) return 'その他';
    const subj = subjects.find(s => s.id === selectedSubjectId);
    const unitObj = subj && Array.isArray(subj.units) ? subj.units.find(u => u.id === unitId) : null;
    return (unitObj && unitObj.name) ? unitObj.name : unitId;
  }

  function syncQlistUnitFilterSelect(allModeGroups, totalModeCount) {
    const unitFilterEl = typeof document !== 'undefined' ? document.getElementById('qlist-unit-filter') : null;
    if (!unitFilterEl) return;
    const opts = [`<option value="all">すべての単元 (${totalModeCount})</option>`];
    let hasSelected = qlistUnitFilter === 'all';
    for (const g of allModeGroups) {
      if (g.unitId === qlistUnitFilter) hasSelected = true;
      opts.push(`<option value="${escapeAttr(String(g.unitId))}">${escapeHtml(g.unitName)} (${g.items.length})</option>`);
    }
    if (!hasSelected && qlistUnitFilter) {
      opts.push(`<option value="${escapeAttr(String(qlistUnitFilter))}">${escapeHtml(resolveQlistUnitName(qlistUnitFilter))} (0)</option>`);
    }
    unitFilterEl.innerHTML = opts.join('');
    unitFilterEl.value = qlistUnitFilter;
  }

  function syncQlistAccordionControls(visibleGroups) {
    const expandAllBtn = typeof document !== 'undefined' ? document.getElementById('btn-qlist-expand-all') : null;
    const collapseAllBtn = typeof document !== 'undefined' ? document.getElementById('btn-qlist-collapse-all') : null;
    if (!expandAllBtn && !collapseAllBtn) return;
    const groups = Array.isArray(visibleGroups) ? visibleGroups : [];
    const hasGroups = groups.length > 0;
    const anyCollapsed = groups.some(g => qlistCollapsedUnits.has(g.unitId));
    const anyExpanded = groups.some(g => !qlistCollapsedUnits.has(g.unitId));
    if (expandAllBtn) expandAllBtn.disabled = !hasGroups || !anyCollapsed;
    if (collapseAllBtn) collapseAllBtn.disabled = !hasGroups || !anyExpanded;
  }

  function toggleQlistUnit(unitId, btnEl) {
    if (!unitId) return false;
    const willCollapse = !qlistCollapsedUnits.has(unitId);
    if (willCollapse) qlistCollapsedUnits.add(unitId);
    else qlistCollapsedUnits.delete(unitId);

    const isExpanded = !willCollapse;
    const groupEl = btnEl && typeof btnEl.closest === 'function' ? btnEl.closest('.qlist-unit-group') : null;
    const bodyEl = groupEl && typeof groupEl.querySelector === 'function' ? groupEl.querySelector('.qlist-unit-body') : null;
    if (btnEl && groupEl && bodyEl) {
      if (isExpanded && qlistGroupRenderCache.has(unitId)) {
        const cached = qlistGroupRenderCache.get(unitId);
        const favMap = typeof Storage.getFavorites === 'function' ? Storage.getFavorites() : null;
        const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;
        bodyEl.innerHTML = cached.items.map((q, localIdx) => renderQuestionCardHtml(q, cached.startIdx + localIdx, favMap, exclMap)).join('');
        qlistGroupRenderCache.delete(unitId);
        if (typeof bodyEl.removeAttribute === 'function') bodyEl.removeAttribute('data-qlist-lazy');
      }
      if (typeof btnEl.setAttribute === 'function') {
        btnEl.setAttribute('aria-expanded', isExpanded ? 'true' : 'false');
      }
      groupEl.classList.toggle('is-collapsed', !isExpanded);
      bodyEl.hidden = !isExpanded;
      if (isExpanded && typeof bodyEl.removeAttribute === 'function') bodyEl.removeAttribute('hidden');
      if (!isExpanded && typeof bodyEl.setAttribute === 'function') bodyEl.setAttribute('hidden', '');
      const visibleGroups = qlistVisibleUnitIds.map(id => ({ unitId: id }));
      syncQlistAccordionControls(visibleGroups);
    } else {
      renderQuestionList(null);
    }
    return isExpanded;
  }

  function expandAllQlistUnits() {
    qlistCollapsedUnits.clear();
    renderQuestionList(null);
  }

  function collapseAllQlistUnits() {
    for (const uid of qlistVisibleUnitIds) {
      qlistCollapsedUnits.add(uid);
    }
    renderQuestionList(null);
  }

  function toggleQuestionFavorite(questionId) {
    if (!questionId || typeof Storage === 'undefined' || typeof Storage.toggleFavorite !== 'function') return false;
    const active = Storage.toggleFavorite(questionId);
    UI.showToast(active ? 'お気に入りに登録しました' : 'お気に入りを解除しました', active ? 'success' : 'info');
    renderQuestionList(null);
    renderSubjects();
    if (selectedSubjectId) updateFilterSummary();
    return active;
  }

  function toggleQuestionExclude(questionId) {
    if (!questionId || typeof Storage === 'undefined' || typeof Storage.toggleExcluded !== 'function') return false;
    const active = Storage.toggleExcluded(questionId);
    UI.showToast(active ? '出題から除外しました' : '出題除外を解除しました', active ? 'info' : 'success');
    updateWrongCountUI();
    renderQuestionList(null);
    renderSubjects();
    if (selectedSubjectId) updateFilterSummary();
    return active;
  }

  let activeQlistAnswerBox = null;

  // 問題一覧の正解表示状態を切り替えるローカルヘルパー
  function setQlistAnswerRevealed(box, revealed) {
    if (!box) return;
    const isRevealed = Boolean(revealed);
    box.classList.toggle('is-revealed', isRevealed);
    box.setAttribute('data-revealed', isRevealed ? 'true' : 'false');
    const trigger = box.querySelector('.qlist-reveal-trigger');
    if (trigger) {
      trigger.setAttribute('aria-pressed', isRevealed ? 'true' : 'false');
    }
    const body = box.querySelector('.qlist-answer-body');
    if (body) {
      body.setAttribute('aria-hidden', isRevealed ? 'false' : 'true');
    }
    if (isRevealed) {
      activeQlistAnswerBox = box;
    } else if (activeQlistAnswerBox === box) {
      activeQlistAnswerBox = null;
    }
  }

  function hideActiveQlistAnswer() {
    if (activeQlistAnswerBox) {
      setQlistAnswerRevealed(activeQlistAnswerBox, false);
    }
  }

  // #qlist-container に対する長押し表示イベント委譲（1回のみバインド）
  function bindQlistHoldReveal(container) {
    if (!container || typeof container.addEventListener !== 'function') return;
    if (container.dataset) {
      if (container.dataset.holdRevealBound === '1') return;
      container.dataset.holdRevealBound = '1';
    } else {
      if (container._holdRevealBound) return;
      container._holdRevealBound = true;
    }

    const hasWindowListener = typeof window !== 'undefined' && typeof window.addEventListener === 'function';
    const hasDocumentListener = typeof document !== 'undefined' && typeof document.addEventListener === 'function';

    let activePointerId = null;
    let activeKeyboardTrigger = null;

    const clearAll = () => {
      activePointerId = null;
      activeKeyboardTrigger = null;
      hideActiveQlistAnswer();
    };

    const isHoldKey = (e) => e.key === ' ' || e.key === 'Spacebar' || e.code === 'Space' || e.key === 'Enter';

    container.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      const box = e.target.closest('.qlist-answer');
      if (!box || !container.contains(box)) return;
      if (activeQlistAnswerBox && activeQlistAnswerBox !== box) {
        hideActiveQlistAnswer();
      }
      activePointerId = e.pointerId;
      activeKeyboardTrigger = null;
      setQlistAnswerRevealed(box, true);
    });

    const handlePointerEnd = (e) => {
      if (
        activePointerId !== null &&
        e.pointerId !== undefined &&
        e.pointerId !== activePointerId &&
        e.isTrusted
      ) {
        return;
      }
      if (activePointerId !== null || activeQlistAnswerBox) {
        activePointerId = null;
        if (!activeKeyboardTrigger) {
          hideActiveQlistAnswer();
        }
      }
    };

    container.addEventListener('pointerup', handlePointerEnd);
    container.addEventListener('pointercancel', handlePointerEnd);
    container.addEventListener('touchcancel', clearAll, { passive: true });
    if (hasWindowListener) {
      window.addEventListener('pointerup', handlePointerEnd);
      window.addEventListener('pointercancel', handlePointerEnd);
      window.addEventListener('touchcancel', clearAll, { passive: true });
    }

    // pointerleave はバブリングしないため capture フェーズで対象ボックスからの離脱を検知する
    container.addEventListener('pointerleave', (e) => {
      if (!activeQlistAnswerBox) return;
      const target = e.target;
      if (target !== activeQlistAnswerBox && !activeQlistAnswerBox.contains(target)) return;
      if (e.relatedTarget && activeQlistAnswerBox.contains(e.relatedTarget)) return;
      activePointerId = null;
      if (!activeKeyboardTrigger) {
        hideActiveQlistAnswer();
      }
    }, true);

    container.addEventListener('keydown', (e) => {
      if (!isHoldKey(e)) return;
      const trigger = e.target.closest('.qlist-reveal-trigger');
      if (!trigger || !container.contains(trigger)) return;
      const box = trigger.closest('.qlist-answer');
      if (!box) return;
      e.preventDefault();
      if (activeQlistAnswerBox && activeQlistAnswerBox !== box) {
        hideActiveQlistAnswer();
      }
      activeKeyboardTrigger = trigger;
      setQlistAnswerRevealed(box, true);
    });

    const handleKeyRelease = (e) => {
      if (!isHoldKey(e)) return;
      if (!activeKeyboardTrigger && !activeQlistAnswerBox) return;
      if (e.target && e.target.closest && e.target.closest('.qlist-reveal-trigger')) {
        e.preventDefault();
      }
      activeKeyboardTrigger = null;
      if (activePointerId === null) {
        hideActiveQlistAnswer();
      }
    };

    container.addEventListener('keyup', handleKeyRelease);
    if (hasWindowListener) {
      window.addEventListener('keyup', handleKeyRelease);
    }

    container.addEventListener('blur', clearAll, true);
    if (hasWindowListener) {
      window.addEventListener('blur', clearAll);
    }
    if (hasDocumentListener) {
      document.addEventListener('visibilitychange', () => {
        if (document.hidden) clearAll();
      });
    }

    // 長押し中のコンテキストメニュー・テキスト選択・ドラッグを防止
    container.addEventListener('contextmenu', (e) => {
      if (activeQlistAnswerBox || (e.target && e.target.closest && e.target.closest('.qlist-answer'))) {
        e.preventDefault();
      }
    });

    container.addEventListener('selectstart', (e) => {
      if (activeQlistAnswerBox || (e.target && e.target.closest && e.target.closest('.qlist-answer'))) {
        e.preventDefault();
      }
    });

    container.addEventListener('dragstart', (e) => {
      if (e.target && e.target.closest && e.target.closest('.qlist-answer')) {
        e.preventDefault();
      }
    });
  }

  function renderQuestionCardHtml(q, idx, favMap, exclMap) {
    let ansText = escapeHtml(q.answer);
    if (q.type === '選択' && q.choices) {
      ansText = escapeHtml(q.answer) + ' <span style="font-size:0.8rem;color:var(--text-muted)">（他: ' + escapeHtml(q.choices.filter(c => c !== q.answer).join(', ')) + '）</span>';
    }
    const qidStr = String(q.id || '');
    const isFav = favMap ? Object.prototype.hasOwnProperty.call(favMap, qidStr) : isQuestionFavorite(q.id);
    const isExcl = exclMap ? Object.prototype.hasOwnProperty.call(exclMap, qidStr) : isQuestionExcluded(q.id);
    const safeQid = escapeAttr(q.id);
    const favBtn = `<button type="button" class="btn-qlist-action btn-qlist-favorite${isFav ? ' is-active' : ''}" aria-pressed="${isFav ? 'true' : 'false'}" onclick="event.stopPropagation();App.toggleQuestionFavorite('${safeQid}')" title="${isFav ? 'お気に入り解除' : 'お気に入りに登録'}">${isFav ? iconSvg('star', 'ui-icon--filled') : iconSvg('star')}</button>`;
    const exclBtn = `<button type="button" class="btn-qlist-action btn-qlist-exclude${isExcl ? ' is-active' : ''}" aria-pressed="${isExcl ? 'true' : 'false'}" onclick="event.stopPropagation();App.toggleQuestionExclude('${safeQid}')" title="${isExcl ? '出題除外を解除' : '出題から除外'}">${iconText('ban', isExcl ? '除外解除' : '除外')}</button>`;
    const deleteBtn = questionEditMode ? `<button class="btn-delete-question" onclick="event.stopPropagation();App.deleteQuestion('${safeQid}')" title="この問題を削除">${iconSvg('x')}</button>` : '';
    const editBtn2 = questionEditMode ? `<button class="btn-edit-question" onclick="event.stopPropagation();App.openEditQuestion('${safeQid}')" title="この問題を編集">${iconSvg('edit')}</button>` : '';
    const qVocabCfg = getVocabBookConfig(q.subjectId);
    const metaBadge = qVocabCfg
      ? `<span style="font-size:0.8rem;color:var(--text-muted)">No.${q.wordNum} / ${qVocabCfg.dirShort[q.direction] || q.direction}</span>`
      : `<span style="font-size:0.8rem;color:var(--text-muted)">難易度: ${q.difficulty}</span>`;
    const exclBadge = isExcl ? '<span class="qlist-excluded-badge">除外中</span>' : '';
    const ansId = `qlist-answer-${idx}`;
    const extraClasses = [
      questionEditMode ? 'edit-mode' : '',
      isExcl ? 'is-excluded' : '',
      isFav ? 'is-favorite' : ''
    ].filter(Boolean).join(' ');
    return `<div class="qlist-item ${extraClasses}" data-qid="${safeQid}">
        <div class="qlist-item-header">
          <div class="qlist-header-meta">
            ${renderTypeBadgeHtml(q.type)}
            ${metaBadge}
            ${exclBadge}
          </div>
          <div class="qlist-header-actions">${favBtn}${exclBtn}${editBtn2}${deleteBtn}</div>
        </div>
        <div class="qlist-question">${escapeHtml(q.question)}</div>
        <div class="qlist-answer" data-revealed="false">
          <button type="button" class="qlist-reveal-trigger" aria-pressed="false" aria-controls="${ansId}">
            <span class="qlist-reveal-icon" aria-hidden="true">${iconSvg('eye')}</span> <span class="qlist-reveal-text">長押しで正解を表示</span>
          </button>
          <div class="qlist-answer-body" id="${ansId}" aria-hidden="true">
            <span class="qlist-answer-label">正解:</span> <span class="qlist-answer-value">${ansText}</span>
          </div>
        </div>
      </div>`;
  }

  function renderQuestionList(pool, limit) {
    const effectiveLimit = (typeof limit === 'number' && limit > 0) ? limit : qlistCurrentLimit;
    qlistCurrentLimit = effectiveLimit;
    const favMap = typeof Storage.getFavorites === 'function' ? Storage.getFavorites() : null;
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;
    const hasFav = (id) => (favMap ? Object.prototype.hasOwnProperty.call(favMap, String(id)) : isQuestionFavorite(id));
    const hasExcl = (id) => (exclMap ? Object.prototype.hasOwnProperty.call(exclMap, String(id)) : isQuestionExcluded(id));

    const basePool = pool || getFilteredSetupPool({ includeExcluded: true, ignoreFavoritesOnly: true, favMap, exclMap });

    const allBaseGroups = groupQuestionsByUnit(basePool);
    const unitScopedBase = (qlistUnitFilter && qlistUnitFilter !== 'all')
      ? ((allBaseGroups.find(g => g.unitId === qlistUnitFilter) || {}).items || [])
      : basePool;
    const allCount = unitScopedBase.length;
    let favCount = 0;
    let exclCount = 0;
    for (let i = 0; i < unitScopedBase.length; i++) {
      const qid = unitScopedBase[i].id;
      if (hasFav(qid)) favCount++;
      if (hasExcl(qid)) exclCount++;
    }

    const filterBar = typeof document !== 'undefined' ? document.getElementById('qlist-filter-bar') : null;
    if (filterBar && typeof filterBar.querySelectorAll === 'function') {
      const labelMap = {
        all: `すべて (${allCount})`,
        favorites: iconText('star', `お気に入り (${favCount})`, 'ui-icon--filled'),
        excluded: iconText('ban', `除外済み (${exclCount})`)
      };
      filterBar.querySelectorAll('[data-qlist-filter]').forEach(btn => {
        const mode = btn.dataset ? btn.dataset.qlistFilter : (typeof btn.getAttribute === 'function' ? btn.getAttribute('data-qlist-filter') : '');
        const active = mode === qlistFilterMode;
        btn.classList.toggle('active', active);
        if (typeof btn.setAttribute === 'function') btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        if (Object.prototype.hasOwnProperty.call(labelMap, mode)) {
          btn.innerHTML = labelMap[mode];
        }
      });
    }

    let modePool = basePool;
    if (qlistFilterMode === 'favorites') {
      modePool = basePool.filter(q => hasFav(q.id));
    } else if (qlistFilterMode === 'excluded') {
      modePool = basePool.filter(q => hasExcl(q.id));
    }

    const allModeGroups = groupQuestionsByUnit(modePool);
    syncQlistUnitFilterSelect(allModeGroups, modePool.length);

    const targetGroups = (qlistUnitFilter && qlistUnitFilter !== 'all')
      ? allModeGroups.filter(g => g.unitId === qlistUnitFilter)
      : allModeGroups;
    const displayPool = [];
    for (const g of targetGroups) {
      for (const q of g.items) displayPool.push(q);
    }

    const statsEl = document.getElementById('qlist-stats');
    if (statsEl) {
      statsEl.textContent = `全 ${displayPool.length} 問` + (displayPool.length > effectiveLimit ? `（先頭 ${effectiveLimit} 問を表示中）` : '');
    }
    const container = document.getElementById('qlist-container');
    if (!container) return;
    const prevScrollTop = typeof container.scrollTop === 'number' ? container.scrollTop : 0;
    hideActiveQlistAnswer();
    bindQlistHoldReveal(container);
    qlistGroupRenderCache.clear();

    if (displayPool.length === 0) {
      qlistVisibleUnitIds = [];
      syncQlistAccordionControls([]);
      const emptyMsg = qlistFilterMode === 'favorites'
        ? 'お気に入り登録された問題はありません'
        : (qlistFilterMode === 'excluded' ? '出題除外された問題はありません' : '該当する問題がありません');
      container.innerHTML = `<p class="text-muted" style="text-align:center;padding:20px">${emptyMsg}</p>`;
    } else {
      const visibleGroups = [];
      let remaining = effectiveLimit;
      let globalIdx = 0;
      for (const g of targetGroups) {
        if (remaining <= 0) break;
        const sliceItems = g.items.slice(0, remaining);
        remaining -= sliceItems.length;
        let gFavCount = 0;
        let gExclCount = 0;
        for (let i = 0; i < g.items.length; i++) {
          const qid = g.items[i].id;
          if (hasFav(qid)) gFavCount++;
          if (hasExcl(qid)) gExclCount++;
        }
        visibleGroups.push({
          unitId: g.unitId,
          unitName: g.unitName,
          totalCount: g.items.length,
          favCount: gFavCount,
          exclCount: gExclCount,
          items: sliceItems,
          startIdx: globalIdx
        });
        globalIdx += sliceItems.length;
      }

      qlistVisibleUnitIds = targetGroups.map(g => g.unitId);
      syncQlistAccordionControls(visibleGroups);

      const groupsHtml = visibleGroups.map((vg, groupIdx) => {
        const isCollapsed = qlistCollapsedUnits.has(vg.unitId);
        const isExpanded = !isCollapsed;
        const safeUnitId = escapeAttr(String(vg.unitId));
        const unitBodyId = `qlist-unit-body-${groupIdx}`;
        const countBadgeText = vg.items.length < vg.totalCount
          ? `${vg.items.length}/${vg.totalCount}問`
          : `${vg.totalCount}問`;
        const favUnitBadge = vg.favCount > 0
          ? `<span class="qlist-unit-fav-badge" title="お気に入り">${iconText('star', String(vg.favCount), 'ui-icon--filled')}</span>`
          : '';
        const exclUnitBadge = vg.exclCount > 0
          ? `<span class="qlist-unit-excl-badge" title="除外済み">${iconText('ban', String(vg.exclCount))}</span>`
          : '';

        // 閉じている単元の重いカードDOM生成は開くまで遅延する
        let cardsHtml = '';
        if (isCollapsed) {
          qlistGroupRenderCache.set(vg.unitId, { items: vg.items, startIdx: vg.startIdx });
        } else {
          cardsHtml = vg.items.map((q, localIdx) => renderQuestionCardHtml(q, vg.startIdx + localIdx, favMap, exclMap)).join('');
        }

        return `<section class="qlist-unit-group${isCollapsed ? ' is-collapsed' : ''}" data-unit-id="${safeUnitId}">
          <button type="button" class="qlist-unit-header" data-unit-id="${safeUnitId}" aria-expanded="${isExpanded ? 'true' : 'false'}" aria-controls="${unitBodyId}" onclick="App.toggleQlistUnit('${safeUnitId}', this)">
            <span class="qlist-unit-chevron" aria-hidden="true">▾</span>
            <span class="qlist-unit-title">${escapeHtml(vg.unitName)}</span>
            <span class="qlist-unit-badges">
              <span class="qlist-unit-count-badge">${countBadgeText}</span>
              ${favUnitBadge}
              ${exclUnitBadge}
            </span>
          </button>
          <div class="qlist-unit-body" id="${unitBodyId}"${isCollapsed ? ' data-qlist-lazy="1" hidden' : ''}>
            ${cardsHtml}
          </div>
        </section>`;
      }).join('');

      const moreBtn = displayPool.length > effectiveLimit
        ? `<div class="text-center mt-16"><button class="btn btn-secondary btn-sm" id="btn-qlist-more">さらに表示（残り ${displayPool.length - effectiveLimit} 問）</button></div>`
        : '';
      container.innerHTML = groupsHtml + moreBtn;
      const moreEl = document.getElementById('btn-qlist-more');
      if (moreEl) {
        moreEl.onclick = () => renderQuestionList(basePool, effectiveLimit + 200);
      }
    }
    if (typeof container.scrollTop === 'number') {
      container.scrollTop = prevScrollTop;
    }
  }

  function toggleQuestionEditMode() {
    questionEditMode = !questionEditMode;
    const editBtn = document.getElementById('btn-qlist-edit');
    if (editBtn) {
      editBtn.innerHTML = questionEditMode ? iconText('check', '完了') : iconText('trash', '編集');
      if (questionEditMode) editBtn.classList.add('active');
      else editBtn.classList.remove('active');
    }
    renderQuestionList(null);
  }

  async function deleteQuestion(questionId) {
    if (!questionId) return;
    const q = questionById.get(questionId) || allQuestions.find(qItem => qItem.id === questionId);
    const qText = q ? q.question.substring(0, 40) + (q.question.length > 40 ? '...' : '') : questionId;
    UI.confirm('「' + qText + '」を削除しますか？', async () => {
      const customQs = Storage.getCustomQuestions();
      if (customQs.some(cq => cq.id === questionId)) Storage.deleteCustomQuestion(questionId);
      // Firebase削除
      if (window.FirebaseSyncModule) {
        try { await window.FirebaseSyncModule.deleteQuestion(questionId); } catch(e) { console.warn('Firebase削除失敗:', e); }
      }
      // ローカルサーバー削除
      try { await fetch('/api/questions/' + encodeURIComponent(questionId), { method: 'DELETE' }); } catch(e) {}
      removeQuestionFromIndex(questionId);
      rebuildEffectiveUnitTotals();
      Storage.removeWrongAnswer(questionId);
      if (typeof Storage.removeSrsEntry === 'function') Storage.removeSrsEntry(questionId);
      if (typeof Storage.setFavorite === 'function') Storage.setFavorite(questionId, false);
      if (typeof Storage.setExcluded === 'function') Storage.setExcluded(questionId, false);
      updateWrongCountUI();
      syncReferenceContext();
      UI.showToast('問題を削除しました', 'success');
      renderQuestionList(null);
      renderSubjects();
      updateFilterSummary();
    });
  }

  function selectQuizQuestionsWithSrs(pool, count, now) {
    if (!Array.isArray(pool) || pool.length === 0 || count <= 0) return [];
    const dedupedPool = [];
    const seenPoolIds = new Set();
    for (const q of pool) {
      if (!q || !q.id || seenPoolIds.has(q.id)) continue;
      if (isQuestionExcluded(q.id)) continue;
      seenPoolIds.add(q.id);
      dedupedPool.push(q);
    }
    if (dedupedPool.length === 0) return [];
    const targetCount = Math.min(dedupedPool.length, Math.max(1, count));
    const ts = (typeof now === 'number' && !isNaN(now)) ? now : Date.now();
    const dueEntries = (typeof Storage !== 'undefined' && typeof Storage.getDueSrsEntries === 'function')
      ? Storage.getDueSrsEntries(ts)
      : [];

    if (dueEntries.length === 0) {
      return shuffleArray(dedupedPool).slice(0, targetCount);
    }

    const dueOrderMap = new Map();
    dueEntries.forEach((entry, idx) => {
      if (entry && entry.questionId && !dueOrderMap.has(entry.questionId)) {
        dueOrderMap.set(entry.questionId, idx);
      }
    });

    const dueQuestions = dedupedPool
      .filter(q => dueOrderMap.has(q.id))
      .sort((a, b) => dueOrderMap.get(a.id) - dueOrderMap.get(b.id));

    if (dueQuestions.length === 0) {
      return shuffleArray(dedupedPool).slice(0, targetCount);
    }

    const maxSrsQuota = Math.min(targetCount, Math.max(1, Math.floor(targetCount * 0.35)));
    const injected = dueQuestions.slice(0, maxSrsQuota).map(q => ({ ...q, isSrsReview: true }));
    const injectedIds = new Set(injected.map(q => q.id));
    const remaining = dedupedPool.filter(q => !injectedIds.has(q.id));
    const fillCount = Math.max(0, targetCount - injected.length);
    const filled = shuffleArray(remaining).slice(0, fillCount);

    return shuffleArray(injected.concat(filled));
  }

  function _startQuizSync(subjectId, unitId, typeFilter, diffFilter, extraOpts, questionCount) {
    let pool = (questionsBySubject.get(subjectId) || []).slice();
    const vocabCfg = getVocabBookConfig(subjectId);
    if (vocabCfg && extraOpts) {
      if (extraOpts.range) {
        pool = pool.filter(q => q.wordNum >= extraOpts.range.start && q.wordNum <= extraOpts.range.end);
      }
      if (extraOpts.directionFilter && extraOpts.directionFilter !== 'random') {
        pool = pool.filter(q => q.direction === extraOpts.directionFilter);
      }
    } else {
      if (unitId && unitId !== 'all') pool = pool.filter(q => q.unitId === unitId);
      if (diffFilter && diffFilter !== 'all') pool = pool.filter(q => q.difficulty === parseInt(diffFilter));
    }
    const typeSet = normalizeTypeFilters(typeFilter);
    if (typeSet) pool = pool.filter(q => typeSet.has(q.type));

    const favMap = typeof Storage.getFavorites === 'function' ? Storage.getFavorites() : null;
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;

    const rawMatchCount = pool.length;
    if (extraOpts && extraOpts.favoritesOnly) {
      pool = favMap
        ? pool.filter(q => Object.prototype.hasOwnProperty.call(favMap, String(q.id)))
        : pool.filter(q => isQuestionFavorite(q.id));
      if (pool.length === 0) {
        UI.showToast(rawMatchCount > 0 ? 'お気に入り問題がありません' : '該当する問題がありません', 'info');
        return;
      }
    }
    const beforeExclCount = pool.length;
    pool = exclMap
      ? pool.filter(q => !Object.prototype.hasOwnProperty.call(exclMap, String(q.id)))
      : pool.filter(q => !isQuestionExcluded(q.id));
    if (pool.length === 0) {
      UI.showToast(beforeExclCount > 0 ? '出題除外されていない問題がありません' : '該当する問題がありません', 'warning');
      return;
    }

    const settings = Storage.getSettings() || {};
    const overrideCount = questionCount != null
      ? parseInt(questionCount, 10)
      : (extraOpts && extraOpts.questionCount != null ? parseInt(extraOpts.questionCount, 10) : NaN);
    const settingsCount = parseInt(settings.questionCount, 10);
    const targetCount = !isNaN(overrideCount)
      ? overrideCount
      : (!isNaN(settingsCount) ? settingsCount : 10);
    const count = Math.min(pool.length, Math.max(1, targetCount));
    const shuffled = selectQuizQuestionsWithSrs(pool, count);
    if (shuffled.length === 0) {
      UI.showToast('出題除外されていない問題がありません', 'warning');
      return;
    }

    currentQuiz = { questions: shuffled, currentIndex: 0, answers: [], subjectId: subjectId, config: { unitId, typeFilter, diffFilter, extraOpts } };

    const subj = subjects.find(s => s.id === subjectId);
    document.getElementById('quiz-subject-name').innerHTML = (extraOpts && extraOpts.favoritesOnly ? iconText('star', 'お気に入り: ' + (subj ? subj.name : ''), 'ui-icon--filled') : escapeHtml(subj ? subj.name : ''));
    const unit = subj ? subj.units.find(u => u.id === unitId) : null;
    let unitLabel = unit ? '/ ' + unit.name : '';
    if (vocabCfg && extraOpts && extraOpts.range) {
      const dirText = vocabCfg.dirShort[extraOpts.directionFilter] || 'ランダム';
      unitLabel = `/ No.${extraOpts.range.start}〜${extraOpts.range.end} (${dirText})`;
    }
    document.getElementById('quiz-unit-name').textContent = unitLabel;

    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: () => renderQuestion() });
  }

  function startQuiz(subjectId, unitId, typeFilter, diffFilter, extraOpts, questionCount) {
    if (!isSubjectLoaded(subjectId)) {
      return ensureSubjectLoaded(subjectId)
        .then(() => _startQuizSync(subjectId, unitId, typeFilter, diffFilter, extraOpts, questionCount))
        .catch(() => UI.showToast('問題データの読み込みに失敗しました', 'error'));
    }
    return _startQuizSync(subjectId, unitId, typeFilter, diffFilter, extraOpts, questionCount);
  }

  function _startFavoriteQuizSync(subjectId) {
    const subjPool = questionsBySubject.get(subjectId) || [];
    const favMap = typeof Storage.getFavorites === 'function' ? Storage.getFavorites() : null;
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;
    const subjFavs = favMap
      ? subjPool.filter(q => Object.prototype.hasOwnProperty.call(favMap, String(q.id)))
      : subjPool.filter(q => isQuestionFavorite(q.id));
    if (subjFavs.length === 0) {
      UI.showToast('お気に入り問題がありません', 'info');
      return false;
    }
    const pool = exclMap
      ? subjFavs.filter(q => !Object.prototype.hasOwnProperty.call(exclMap, String(q.id)))
      : subjFavs.filter(q => !isQuestionExcluded(q.id));
    if (pool.length === 0) {
      UI.showToast('出題除外されていないお気に入り問題がありません', 'warning');
      return false;
    }
    const settings = Storage.getSettings() || {};
    const count = Math.min(pool.length, Math.max(1, parseInt(settings.questionCount, 10) || 10));
    const shuffled = selectQuizQuestionsWithSrs(pool, count);
    if (shuffled.length === 0) {
      UI.showToast('出題できるお気に入り問題がありません', 'warning');
      return false;
    }
    currentQuiz = {
      questions: shuffled,
      currentIndex: 0,
      answers: [],
      subjectId: subjectId,
      config: { favoritesOnly: true }
    };
    const subj = subjects.find(s => s.id === subjectId);
    const subjEl = document.getElementById('quiz-subject-name');
    const unitEl = document.getElementById('quiz-unit-name');
    if (subjEl) subjEl.innerHTML = iconText('star', 'お気に入り: ' + (subj ? subj.name : ''), 'ui-icon--filled');
    if (unitEl) unitEl.textContent = shuffled.length + '問';
    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: () => renderQuestion() });
    return true;
  }

  function startFavoriteQuiz(subjectId) {
    if (!subjectId) return false;
    if (!isSubjectLoaded(subjectId)) {
      return ensureSubjectLoaded(subjectId)
        .then(() => _startFavoriteQuizSync(subjectId))
        .catch(() => {
          UI.showToast('問題データの読み込みに失敗しました', 'error');
          return false;
        });
    }
    return _startFavoriteQuizSync(subjectId);
  }

  function _startReferenceQuizSync(refItem) {
    const matchedPool = [];
    const seenIds = new Set();
    for (let i = 0; i < refItem.questionIds.length; i++) {
      const qid = refItem.questionIds[i];
      if (!qid || seenIds.has(qid)) continue;
      seenIds.add(qid);
      const q = questionById.get(qid);
      if (q) matchedPool.push(q);
    }
    if (matchedPool.length === 0) {
      UI.showToast('関連する問題が見つかりません', 'warning');
      return false;
    }

    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;
    const activePool = exclMap
      ? matchedPool.filter(q => !Object.prototype.hasOwnProperty.call(exclMap, String(q.id)))
      : matchedPool.filter(q => !isQuestionExcluded(q.id));
    if (activePool.length === 0) {
      UI.showToast('この単元の関連問題はすべて出題除外されています', 'warning');
      return false;
    }

    const settings = Storage.getSettings() || {};
    const prefCount = parseInt(settings.questionCount, 10);
    const targetCount = !isNaN(prefCount) && prefCount > 0 ? prefCount : 10;
    const count = Math.min(activePool.length, targetCount);
    const shuffled = selectQuizQuestionsWithSrs(activePool, count);
    if (shuffled.length === 0) {
      UI.showToast('出題除外されていない問題がありません', 'warning');
      return false;
    }

    const primarySubjectId = (shuffled[0] && shuffled[0].subjectId) || 'reference';
    currentQuiz = {
      questions: shuffled,
      currentIndex: 0,
      answers: [],
      subjectId: primarySubjectId,
      config: { mode: 'reference', referenceId: refItem.id || '' }
    };

    const subjEl = document.getElementById('quiz-subject-name');
    const unitEl = document.getElementById('quiz-unit-name');
    if (subjEl) subjEl.innerHTML = iconText('book', refItem.subjectName ? refItem.subjectName + ' まとめ' : '公式・解法まとめ');
    if (unitEl) unitEl.textContent = refItem.title ? '/ ' + refItem.title : '';
    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: () => renderQuestion() });
    return true;
  }

  function startReferenceQuiz(refIdOrItem) {
    const refItems = (referenceData && Array.isArray(referenceData.items) && referenceData.items.length > 0)
      ? referenceData.items
      : ((typeof window !== 'undefined' && window.Reference && typeof window.Reference.getAllItems === 'function')
          ? window.Reference.getAllItems()
          : []);
    const refItem = (refIdOrItem && typeof refIdOrItem === 'object')
      ? refIdOrItem
      : refItems.find(it => it && it.id === refIdOrItem);

    if (!refItem || !Array.isArray(refItem.questionIds) || refItem.questionIds.length === 0) {
      UI.showToast('関連する問題が見つかりません', 'warning');
      return false;
    }

    if (manifestMode && !allSubjectsLoaded) {
      let neededSubjectIds = Array.isArray(refItem.subjectIds) && refItem.subjectIds.length > 0
        ? refItem.subjectIds.filter(Boolean)
        : [];
      if (neededSubjectIds.length === 0) {
        const sidSet = new Set();
        for (let i = 0; i < refItem.questionIds.length; i++) {
          const sid = resolveSubjectIdFromQuestionId(refItem.questionIds[i]);
          if (sid) sidSet.add(sid);
        }
        neededSubjectIds = Array.from(sidSet);
      }
      if (neededSubjectIds.length > 0) {
        if (!areSubjectsLoaded(neededSubjectIds)) {
          return ensureSubjectsLoaded(neededSubjectIds)
            .then(() => _startReferenceQuizSync(refItem))
            .catch(() => {
              UI.showToast('関連問題の読み込みに失敗しました', 'error');
              return false;
            });
        }
      } else {
        return ensureAllSubjectsLoaded()
          .then(() => _startReferenceQuizSync(refItem))
          .catch(() => {
            UI.showToast('関連問題の読み込みに失敗しました', 'error');
            return false;
          });
      }
    }

    return _startReferenceQuizSync(refItem);
  }

  function openQuickStartModal() {
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : {};
    if (manifestMode && !allSubjectsLoaded) {
      const totalManifest = (manifestData && Number(manifestData.totalQuestions)) || 0;
      const customExtraCount = Array.from(customQuestionIds).length;
      const grandTotal = totalManifest + customExtraCount;
      if (grandTotal === 0) { UI.showToast('問題がありません', 'warning'); return; }

      const excludedBySubject = Object.create(null);
      let totalExcluded = 0;
      const exclIds = Object.keys(exclMap);
      for (let i = 0; i < exclIds.length; i++) {
        const qid = exclIds[i];
        const sid = resolveSubjectIdFromQuestionId(qid);
        if (sid) {
          excludedBySubject[sid] = (excludedBySubject[sid] || 0) + 1;
          totalExcluded++;
        }
      }
      if (grandTotal - totalExcluded <= 0) {
        UI.showToast('出題除外されていない問題がありません', 'warning');
        return;
      }

      const customBySubject = Object.create(null);
      customQuestionIds.forEach(cqid => {
        const cq = questionById.get(cqid);
        if (cq && cq.subjectId) {
          customBySubject[cq.subjectId] = (customBySubject[cq.subjectId] || 0) + 1;
        }
      });

      const grid = document.getElementById('quick-start-subjects');
      grid.innerHTML = subjects.map(s => {
        const color = getCategoryColor(s.category);
        const emoji = getCategoryEmoji(s.category);
        let qCount = 0;
        if (isSubjectLoaded(s.id)) {
          const list = questionsBySubject.get(s.id) || [];
          for (let i = 0; i < list.length; i++) {
            if (!Object.prototype.hasOwnProperty.call(exclMap, String(list[i].id))) qCount++;
          }
        } else {
          const base = (manifestData && manifestData.subjectCounts && manifestData.subjectCounts[s.id]) || 0;
          qCount = Math.max(0, base + (customBySubject[s.id] || 0) - (excludedBySubject[s.id] || 0));
        }
        if (qCount === 0) return '';
        return '<button class="card quick-start-subject-btn" style="padding:12px;text-align:center;cursor:pointer;--subject-color:' + color + '" onclick="App.quickStartSubject(\'' + s.id + '\')">' +
          '<div style="font-size:1.2rem;margin-bottom:4px">' + emoji + '</div>' +
          '<div style="font-weight:600;font-size:.85rem">' + s.name + '</div>' +
          '<div class="text-muted" style="font-size:.7rem">' + qCount + '問</div></button>';
      }).filter(Boolean).join('');
      UI.openModal('modal-quick-start');
      return;
    }

    if (allQuestions.length === 0) { UI.showToast('問題がありません', 'warning'); return; }
    const activeTotal = allQuestions.filter(q => !Object.prototype.hasOwnProperty.call(exclMap, String(q.id))).length;
    if (activeTotal === 0) { UI.showToast('出題除外されていない問題がありません', 'warning'); return; }
    // 教科一覧を生成
    const grid = document.getElementById('quick-start-subjects');
    grid.innerHTML = subjects.map(s => {
      const color = getCategoryColor(s.category);
      const emoji = getCategoryEmoji(s.category);
      const subjList = questionsBySubject.get(s.id) || [];
      let qCount = 0;
      for (let i = 0; i < subjList.length; i++) {
        if (!Object.prototype.hasOwnProperty.call(exclMap, String(subjList[i].id))) qCount++;
      }
      if (qCount === 0) return '';
      return '<button class="card quick-start-subject-btn" style="padding:12px;text-align:center;cursor:pointer;--subject-color:' + color + '" onclick="App.quickStartSubject(\'' + s.id + '\')">' +
        '<div style="font-size:1.2rem;margin-bottom:4px">' + emoji + '</div>' +
        '<div style="font-weight:600;font-size:.85rem">' + s.name + '</div>' +
        '<div class="text-muted" style="font-size:.7rem">' + qCount + '問</div></button>';
    }).filter(Boolean).join('');
    UI.openModal('modal-quick-start');
  }

  function _quickStartMixedSync() {
    if (allQuestions.length === 0) { UI.showToast('問題がありません', 'warning'); return; }
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;
    const pool = exclMap
      ? allQuestions.filter(q => !Object.prototype.hasOwnProperty.call(exclMap, String(q.id)))
      : allQuestions.filter(q => !isQuestionExcluded(q.id));
    if (pool.length === 0) { UI.showToast('出題除外されていない問題がありません', 'warning'); return; }
    const settings = Storage.getSettings() || {};
    const count = Math.min(pool.length, Math.max(1, parseInt(settings.questionCount, 10) || 10));
    const shuffled = selectQuizQuestionsWithSrs(pool, count);
    if (shuffled.length === 0) { UI.showToast('出題除外されていない問題がありません', 'warning'); return; }
    currentQuiz = { questions: shuffled, currentIndex: 0, answers: [], subjectId: 'mixed', config: {} };
    document.getElementById('quiz-subject-name').textContent = '教科混合モード';
    document.getElementById('quiz-unit-name').textContent = '';
    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: () => renderQuestion() });
  }

  function quickStartMixed() {
    UI.closeModal('modal-quick-start');
    if (manifestMode && !allSubjectsLoaded) {
      return ensureAllSubjectsLoaded()
        .then(() => _quickStartMixedSync())
        .catch(() => UI.showToast('問題データの読み込みに失敗しました', 'error'));
    }
    return _quickStartMixedSync();
  }

  function _quickStartSubjectSync(subjectId) {
    const subjectPool = questionsBySubject.get(subjectId) || [];
    if (subjectPool.length === 0) { UI.showToast('この教科の問題がありません', 'warning'); return; }
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : null;
    const pool = exclMap
      ? subjectPool.filter(q => !Object.prototype.hasOwnProperty.call(exclMap, String(q.id)))
      : subjectPool.filter(q => !isQuestionExcluded(q.id));
    if (pool.length === 0) { UI.showToast('出題除外されていない問題がありません', 'warning'); return; }
    const settings = Storage.getSettings() || {};
    const count = Math.min(pool.length, Math.max(1, parseInt(settings.questionCount, 10) || 10));
    const shuffled = selectQuizQuestionsWithSrs(pool, count);
    if (shuffled.length === 0) { UI.showToast('出題除外されていない問題がありません', 'warning'); return; }
    currentQuiz = { questions: shuffled, currentIndex: 0, answers: [], subjectId: subjectId, config: {} };
    const subj = subjects.find(s => s.id === subjectId);
    document.getElementById('quiz-subject-name').textContent = '教科統一: ' + (subj ? subj.name : '');
    document.getElementById('quiz-unit-name').textContent = '';
    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: () => renderQuestion() });
  }

  function quickStartSubject(subjectId) {
    UI.closeModal('modal-quick-start');
    if (!isSubjectLoaded(subjectId)) {
      return ensureSubjectLoaded(subjectId)
        .then(() => _quickStartSubjectSync(subjectId))
        .catch(() => UI.showToast('問題データの読み込みに失敗しました', 'error'));
    }
    return _quickStartSubjectSync(subjectId);
  }

  // === 間違い復習（教科別） ===
  function openWrongReviewModal() {
    if (allSubjectsLoaded && allQuestions.length > 0 && typeof Storage.pruneOrphanWrongAnswers === 'function') {
      Storage.pruneOrphanWrongAnswers(validQuestionIdSet);
    }
    const wrongAnswers = Storage.getWrongAnswers();
    let rawWrongIds;
    if (allSubjectsLoaded && allQuestions.length > 0 && typeof Storage.getValidWrongQuestionIds === 'function') {
      rawWrongIds = Storage.getValidWrongQuestionIds(validQuestionIdSet);
    } else if (manifestMode) {
      rawWrongIds = Storage.getWrongQuestionIds().filter(id => {
        if (questionById.has(id)) return true;
        const sid = resolveSubjectIdFromQuestionId(id) || (wrongAnswers[id] && wrongAnswers[id].subjectId) || '';
        return Boolean(sid && !loadedSubjects.has(sid));
      });
    } else {
      rawWrongIds = Storage.getWrongQuestionIds();
    }
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : {};
    const wrongIds = rawWrongIds.filter(id => !Object.prototype.hasOwnProperty.call(exclMap, String(id)));
    updateWrongCountUI();
    if (wrongIds.length === 0) {
      UI.showToast(rawWrongIds.length > 0 ? '出題除外されていない間違い問題がありません' : '間違えた問題はありません', 'info');
      return;
    }
    const list = document.getElementById('wrong-review-list');
    if (!list) return;
    // 教科ごとに間違い数を集計（存在する有効問題のみ）
    const subjectCounts = {};
    wrongIds.forEach(id => {
      const w = wrongAnswers[id];
      const qObj = questionById.get(id);
      const sid = (qObj && qObj.subjectId) || resolveSubjectIdFromQuestionId(id) || (w && w.subjectId) || 'unknown';
      subjectCounts[sid] = (subjectCounts[sid] || 0) + 1;
    });
    const subjectMap = {};
    subjects.forEach(s => subjectMap[s.id] = s);

    let html = '<button class="wrong-review-item" onclick="App.startWrongReview(null)">' +
      '<div class="wrong-review-icon" style="background:var(--accent)">\u2728</div>' +
      '<div class="wrong-review-info"><div class="wrong-review-name">すべての教科</div><div class="wrong-review-count">' + wrongIds.length + '問</div></div>' +
      '<div class="wrong-review-arrow">\u2192</div></button>';

    Object.keys(subjectCounts).sort((a, b) => subjectCounts[b] - subjectCounts[a]).forEach(sid => {
      const subj = subjectMap[sid];
      if (!subj) return;
      const color = getCategoryColor(subj.category);
      const emoji = getCategoryEmoji(subj.category);
      html += '<button class="wrong-review-item" onclick="App.startWrongReview(\'' + sid + '\')">' +
        '<div class="wrong-review-icon" style="background:' + color + '">' + emoji + '</div>' +
        '<div class="wrong-review-info"><div class="wrong-review-name">' + subj.name + '</div><div class="wrong-review-count">' + subjectCounts[sid] + '問</div></div>' +
        '<div class="wrong-review-arrow">\u2192</div></button>';
    });
    list.innerHTML = html;
    UI.openModal('modal-wrong-review');
  }

  function _startWrongReviewSync(subjectId, activeWrongIds) {
    const ids = Array.isArray(activeWrongIds)
      ? activeWrongIds
      : (subjectId ? Storage.getWrongQuestionIds(subjectId) : Storage.getWrongQuestionIds()).filter(id => !isQuestionExcluded(id));
    const pool = [];
    for (let i = 0; i < ids.length; i++) {
      const q = questionById.get(ids[i]);
      if (q) pool.push(q);
    }
    if (pool.length === 0) { UI.showToast('該当する問題が見つかりません', 'warning'); return; }
    const shuffled = shuffleArray(pool);
    currentQuiz = { questions: shuffled, currentIndex: 0, answers: [], subjectId: subjectId || 'review', config: {} };
    const subj = subjectId ? subjects.find(s => s.id === subjectId) : null;
    document.getElementById('quiz-subject-name').textContent = '間違い復習' + (subj ? ' - ' + subj.name : '');
    document.getElementById('quiz-unit-name').textContent = shuffled.length + '問';
    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: () => renderQuestion() });
  }

  function startWrongReview(subjectId) {
    UI.closeModal('modal-wrong-review');
    const wrongIds = subjectId ? Storage.getWrongQuestionIds(subjectId) : Storage.getWrongQuestionIds();
    if (wrongIds.length === 0) { UI.showToast('間違えた問題はありません', 'info'); return; }
    const exclMap = typeof Storage.getExcluded === 'function' ? Storage.getExcluded() : {};
    const activeWrongIds = wrongIds.filter(id => !Object.prototype.hasOwnProperty.call(exclMap, String(id)));
    if (activeWrongIds.length === 0) { UI.showToast('出題除外されていない問題がありません', 'warning'); return; }

    if (manifestMode && !allSubjectsLoaded) {
      if (subjectId) {
        if (!isSubjectLoaded(subjectId)) {
          return ensureSubjectLoaded(subjectId)
            .then(() => _startWrongReviewSync(subjectId, activeWrongIds))
            .catch(() => UI.showToast('問題データの読み込みに失敗しました', 'error'));
        }
      } else {
        const wrongAnswers = Storage.getWrongAnswers();
        const neededSet = new Set();
        let hasUnknown = false;
        for (let i = 0; i < activeWrongIds.length; i++) {
          const id = activeWrongIds[i];
          if (questionById.has(id)) continue;
          const sid = resolveSubjectIdFromQuestionId(id) || (wrongAnswers[id] && wrongAnswers[id].subjectId) || '';
          if (sid) neededSet.add(sid);
          else hasUnknown = true;
        }
        const needed = Array.from(neededSet);
        if (hasUnknown) {
          return ensureAllSubjectsLoaded()
            .then(() => _startWrongReviewSync(subjectId, activeWrongIds))
            .catch(() => UI.showToast('問題データの読み込みに失敗しました', 'error'));
        }
        if (needed.length > 0 && !areSubjectsLoaded(needed)) {
          return ensureSubjectsLoaded(needed)
            .then(() => _startWrongReviewSync(subjectId, activeWrongIds))
            .catch(() => UI.showToast('問題データの読み込みに失敗しました', 'error'));
        }
      }
    }

    return _startWrongReviewSync(subjectId, activeWrongIds);
  }

  function syncQuizMetaToggleButtons(questionId) {
    const favBtn = document.getElementById('btn-quiz-favorite');
    if (favBtn) {
      const isFav = isQuestionFavorite(questionId);
      favBtn.classList.toggle('is-active', isFav);
      if (typeof favBtn.setAttribute === 'function') favBtn.setAttribute('aria-pressed', isFav ? 'true' : 'false');
      favBtn.innerHTML = isFav ? iconText('star', 'お気に入り済み', 'ui-icon--filled') : iconText('star', 'お気に入り');
    }
    const exclBtn = document.getElementById('btn-quiz-exclude');
    if (exclBtn) {
      const isExcl = isQuestionExcluded(questionId);
      exclBtn.classList.toggle('is-active', isExcl);
      if (typeof exclBtn.setAttribute === 'function') exclBtn.setAttribute('aria-pressed', isExcl ? 'true' : 'false');
      exclBtn.innerHTML = iconText('ban', isExcl ? '除外中' : '出題除外');
    }
  }

  function toggleCurrentFavorite() {
    const q = currentQuiz && Array.isArray(currentQuiz.questions) ? currentQuiz.questions[currentQuiz.currentIndex] : null;
    if (!q || !q.id || typeof Storage === 'undefined' || typeof Storage.toggleFavorite !== 'function') return false;
    const active = Storage.toggleFavorite(q.id);
    syncQuizMetaToggleButtons(q.id);
    UI.showToast(active ? 'お気に入りに登録しました' : 'お気に入りを解除しました', active ? 'success' : 'info');
    renderSubjects();
    return active;
  }

  function toggleCurrentExclude() {
    const q = currentQuiz && Array.isArray(currentQuiz.questions) ? currentQuiz.questions[currentQuiz.currentIndex] : null;
    if (!q || !q.id || typeof Storage === 'undefined' || typeof Storage.toggleExcluded !== 'function') return false;
    const active = Storage.toggleExcluded(q.id);
    syncQuizMetaToggleButtons(q.id);
    updateWrongCountUI();
    UI.showToast(active ? 'この問題を出題から除外しました' : '出題除外を解除しました', active ? 'info' : 'success');
    renderSubjects();
    return active;
  }

  // カスタム問題・AI生成問題向け：解説・単元情報から解答リークのないヒントを組み立てる
  function getQuestionHint(q) {
    if (!q || typeof q !== 'object') {
      return '問題文の条件を整理し、基本事項を手がかりに考えよう。';
    }
    if (typeof q.hint === 'string' && q.hint.trim()) {
      return q.hint.trim();
    }

    const subj = subjects.find(s => s.id === q.subjectId);
    const unit = subj && Array.isArray(subj.units)
      ? subj.units.find(u => u.id === q.unitId)
      : null;
    const subjName = (subj && subj.name) ? subj.name : '';
    const unitName = (unit && unit.name) ? unit.name : '';
    const qText = String(q.question || '').trim();
    const ans = String(q.answer == null ? '' : q.answer).trim();
    const forbidden = [ans, ...(q.alternativeAnswers || []), ...(q.acceptableAnswers || [])]
      .map(v => String(v == null ? '' : v).trim())
      .filter(Boolean);

    const hasForbiddenLeak = (text) => {
      if (!text || !text.trim()) return true;
      const t = text.trim();
      if (t === qText) return true;
      if (q.type === '○×') {
        const tfTokens = ['○', '×', '正しい', '誤り', '間違い', '成り立つ', '成り立たない', '正解', '不正解', 'その通り', '逆である', '正しくは', '反例', 'ではない', 'ではなく', 'ため真', 'ため偽'];
        return tfTokens.some(tok => t.includes(tok));
      }
      const lower = t.toLowerCase();
      for (const f of forbidden) {
        if (f.length > 1 && lower.includes(f.toLowerCase())) return true;
        if (f.length === 1 && /[\u3040-\u9FFF]/.test(f) && t.includes(f)) return true;
        if (f.length === 1 && /^[A-Za-z0-9]$/.test(f)) {
          const re = new RegExp('(?<![A-Za-z0-9_.])' + f.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-z0-9_.])', 'i');
          if (re.test(t)) return true;
        }
      }
      return false;
    };

    const prefix = (unitName && !hasForbiddenLeak(unitName))
      ? '【' + unitName + '】'
      : ((subjName && !hasForbiddenLeak(subjName)) ? '【' + subjName + '】' : '');

    if (typeof q.explanation === 'string' && q.explanation.trim()) {
      const cleanedExp = q.explanation
        .replace(/^【[^】]+】\s*/, '')
        .replace(/^(?:その通り|誤り|正しい|間違い|逆である|正しくは|正解|不正解)[。、:：\s]*/, '')
        .trim();
      const sents = cleanedExp.split('。').map(s => s.trim()).filter(Boolean);
      const safeSents = sents.filter(s => !hasForbiddenLeak(s) && !qText.includes(s));
      if (safeSents.length > 0) {
        const clue = safeSents[0].length > 90 ? safeSents[0].slice(0, 90).replace(/[、・\s]+$/, '') : safeSents[0];
        const cand = q.type === '○×'
          ? prefix + clue + 'という点に着目して文意の整合性を確認しよう。'
          : prefix + clue + '。';
        if (!hasForbiddenLeak(cand)) return cand;
      }
    }

    if (q.type === '○×') {
      return prefix + '用語の定義・条件・数値や因果の向きにずれがないか確認して判断しよう。';
    }
    if (q.type === '記述' && ans.length >= 2) {
      return prefix + '問題文の条件を整理し、基本事項から答えを導こう（目安: ' + ans.length + '文字）。';
    }
    if (q.type === '選択') {
      return prefix + '問題文の条件に当てはまらない選択肢を消去法で絞り込もう。';
    }
    return prefix + '問題文のキーワードを手がかりに、基本事項を確認して考えよう。';
  }

  function toggleQuizHint() {
    const btn = document.getElementById('btn-quiz-hint');
    const panel = document.getElementById('quiz-hint-panel');
    if (!btn || !panel) return;
    const isClosed = btn.getAttribute('aria-expanded') !== 'true';
    panel.hidden = !isClosed;
    if (isClosed) {
      if (typeof panel.removeAttribute === 'function') panel.removeAttribute('hidden');
    } else {
      if (typeof panel.setAttribute === 'function') panel.setAttribute('hidden', '');
    }
    btn.setAttribute('aria-expanded', isClosed ? 'true' : 'false');
    btn.classList.toggle('is-open', isClosed);
    btn.innerHTML = iconText('bulb', isClosed ? 'ヒントを隠す' : 'ヒントを見る');
  }

  function renderQuestion() {
    if (typeof window.Handwriting !== 'undefined' && window.Handwriting && typeof window.Handwriting.cleanup === 'function') {
      window.Handwriting.cleanup();
    }
    const q = currentQuiz.questions[currentQuiz.currentIndex];
    if (!q) { showResults(); return; }
    UI.updateProgress(currentQuiz.currentIndex + 1, currentQuiz.questions.length);
    document.getElementById('quiz-feedback').classList.add('hidden');
    document.getElementById('quiz-actions').classList.add('hidden');
    const area = document.getElementById('quiz-area');
    const typeMeta = getQuestionTypeMeta(q.type);
    const typeClassAttr = typeMeta.cls ? ' ' + typeMeta.cls : '';
    const typeBadgeInner = typeMeta.icon ? iconText(typeMeta.icon, typeMeta.label) : escapeHtml(typeMeta.label);
    const srsEntry = (typeof Storage.getSrsEntry === 'function') ? Storage.getSrsEntry(q.id) : null;
    const wrongMap = (typeof Storage.getWrongAnswers === 'function') ? Storage.getWrongAnswers() : {};
    const wrongRecord = wrongMap[q.id] || null;
    const pastWrongCount = Math.max(
      srsEntry && Number(srsEntry.wrongCount) ? Number(srsEntry.wrongCount) : 0,
      wrongRecord && Number(wrongRecord.count) ? Number(wrongRecord.count) : 0
    );
    const isPreviouslyWrong = Boolean(
      q.isSrsReview ||
      (srsEntry && (srsEntry.wrongCount > 0 || srsEntry.stage >= 0)) ||
      (wrongRecord && (wrongRecord.count > 0 || wrongRecord.lastWrong >= 0))
    );

    let srsBadgeHtml = '';
    if (isPreviouslyWrong) {
      const lastWrongAt = (srsEntry && Number(srsEntry.lastWrongAt)) || (wrongRecord && Number(wrongRecord.lastWrong)) || 0;
      const metaParts = [];
      if (pastWrongCount > 0) metaParts.push('過去' + pastWrongCount + '回ミス');
      if (lastWrongAt > 0) {
        const d = new Date(lastWrongAt);
        if (!isNaN(d.getTime())) {
          metaParts.push('前回ミス: ' + (d.getMonth() + 1) + '/' + d.getDate());
        }
      }
      if (srsEntry) {
        if (srsEntry.mastered) {
          metaParts.push('定着済み');
        } else {
          const intervalDays = Array.isArray(Storage.SRS_INTERVAL_DAYS) ? Storage.SRS_INTERVAL_DAYS : [1, 3, 7, 14, 30];
          const stIdx = Math.min(intervalDays.length - 1, Math.max(0, Number(srsEntry.stage) || 0));
          metaParts.push('復習ステージ ' + (stIdx + 1) + '/' + intervalDays.length + ' (' + intervalDays[stIdx] + '日)');
        }
      } else {
        metaParts.push('復習ステージ 1/5 (1日)');
      }
      const metaText = metaParts.join(' ・ ');
      srsBadgeHtml =
        '<div class="srs-review-badge" role="status" aria-label="以前間違えた問題 ' + escapeAttr(metaText) + '">' +
        '<span class="srs-review-badge-title">' + iconText('repeat', '以前間違えた問題') + '</span>' +
        (metaText ? '<span class="srs-review-badge-meta">' + escapeHtml(metaText) + '</span>' : '') +
        '</div>';
    }

    const isFav = isQuestionFavorite(q.id);
    const isExcl = isQuestionExcluded(q.id);
    const metaActionsHtml =
      '<div class="question-meta-actions">' +
        '<button type="button" id="btn-quiz-favorite" class="btn-meta-toggle btn-meta-favorite' + (isFav ? ' is-active' : '') + '" aria-pressed="' + (isFav ? 'true' : 'false') + '" onclick="App.toggleCurrentFavorite()" title="お気に入りに登録 / 解除">' + (isFav ? iconText('star', 'お気に入り済み', 'ui-icon--filled') : iconText('star', 'お気に入り')) + '</button>' +
        '<button type="button" id="btn-quiz-exclude" class="btn-meta-toggle btn-meta-exclude' + (isExcl ? ' is-active' : '') + '" aria-pressed="' + (isExcl ? 'true' : 'false') + '" onclick="App.toggleCurrentExclude()" title="この問題を出題から除外 / 解除">' + iconText('ban', isExcl ? '除外中' : '出題除外') + '</button>' +
      '</div>';
    const hintText = getQuestionHint(q);

    let html = '<div class="card quiz-question-card">' +
      '<div class="question-meta-row"><div class="question-meta-top"><div class="question-type' + typeClassAttr + '">' + typeBadgeInner + '</div>' + metaActionsHtml + '</div>' + srsBadgeHtml + '</div>' +
      '<div class="question-text">' + escapeHtml(formatDisplayText(q.question, q.subjectId)) + '</div>' +
      '<div class="quiz-hint-wrap">' +
      '<button type="button" class="quiz-hint-toggle" id="btn-quiz-hint" aria-expanded="false" aria-controls="quiz-hint-panel" onclick="App.toggleQuizHint()">' + iconText('bulb', 'ヒントを見る') + '</button>' +
      '<div class="quiz-hint-panel" id="quiz-hint-panel" role="region" aria-label="ヒント" hidden>' +
      '<span class="quiz-hint-label">ヒント</span>' +
      '<span class="quiz-hint-body">' + escapeHtml(formatDisplayText(hintText, q.subjectId)) + '</span>' +
      '</div>' +
      '</div>';
    let isDescriptive = false;

    if (q.type === '選択') {
      const displayChoices = shuffleArray(q.choices || []);
      html += '<div class="choices-list">' + displayChoices.map((c, i) => '<button class="choice-btn" data-choice="' + escapeAttr(c) + '" onclick="App.selectChoice(this)">' + escapeHtml(formatDisplayText(c, q.subjectId)) + '</button>').join('') + '</div>';
    } else if (q.type === '○×') {
      const oSvg = iconSvg('ox-circle') || '○';
      const xSvg = iconSvg('ox-cross') || '×';
      html += '<div class="tf-buttons" role="group" aria-label="○×の回答を選択">' +
        '<button type="button" class="tf-btn tf-btn--o" data-tf="○" aria-label="正しい（○）" onclick="App.selectTF(this)">' +
          '<span class="tf-btn-symbol" aria-hidden="true">' + oSvg + '</span>' +
          '<span class="tf-btn-label">正しい</span>' +
        '</button>' +
        '<button type="button" class="tf-btn tf-btn--x" data-tf="×" aria-label="誤り（×）" onclick="App.selectTF(this)">' +
          '<span class="tf-btn-symbol" aria-hidden="true">' + xSvg + '</span>' +
          '<span class="tf-btn-label">誤り</span>' +
        '</button>' +
      '</div>';
    } else {
      isDescriptive = true;
      html += '<div class="answer-input" id="descriptive-answer-box">' +
        '<div id="handwriting-host"></div>' +
        '<input type="text" class="input" id="answer-text" placeholder="回答を入力..." onkeydown="if(event.key===\'Enter\')App.submitAnswer()">' +
        '<button type="button" class="btn btn-primary btn-block mt-8" id="btn-submit-answer" onclick="App.submitAnswer()">回答する</button>' +
        '</div>';
    }
    html += '</div>';
    area.innerHTML = html;

    const hintBtn = document.getElementById('btn-quiz-hint');
    const hintPanel = document.getElementById('quiz-hint-panel');
    if (hintBtn) {
      hintBtn.setAttribute('aria-expanded', 'false');
      hintBtn.classList.remove('is-open');
      hintBtn.innerHTML = iconText('bulb', 'ヒントを見る');
    }
    if (hintPanel) {
      hintPanel.hidden = true;
      if (typeof hintPanel.setAttribute === 'function') hintPanel.setAttribute('hidden', '');
    }

    if (isDescriptive) {
      const answerInput = document.getElementById('answer-text');
      if (answerInput) {
        answerInput.disabled = false;
        if (typeof answerInput.removeAttribute === 'function') {
          answerInput.removeAttribute('aria-disabled');
        }
      }
      const submitBtn = document.getElementById('btn-submit-answer');
      if (submitBtn) {
        submitBtn.disabled = false;
        if (submitBtn.style) submitBtn.style.pointerEvents = '';
        if (typeof submitBtn.removeAttribute === 'function') {
          submitBtn.removeAttribute('aria-disabled');
        }
      }
      if (typeof window.Handwriting !== 'undefined' && window.Handwriting && typeof window.Handwriting.mount === 'function') {
        window.Handwriting.mount({
          host: document.getElementById('handwriting-host'),
          input: answerInput,
          question: q
        });
      }
    }
  }

  function canAnswerCurrentQuestion() {
    if (typeof UI !== 'undefined' && typeof UI.isQuizActive === 'function' && !UI.isQuizActive()) return false;
    if (!currentQuiz || !Array.isArray(currentQuiz.questions)) return false;
    if (currentQuiz.currentIndex < 0 || currentQuiz.currentIndex >= currentQuiz.questions.length) return false;
    if (!currentQuiz.questions[currentQuiz.currentIndex]) return false;
    if (Array.isArray(currentQuiz.answers) && currentQuiz.answers.length > currentQuiz.currentIndex) return false;
    return true;
  }

  function selectChoice(btn) {
    if (!canAnswerCurrentQuestion()) return;
    if (btn.classList.contains('correct') || btn.classList.contains('incorrect')) return;
    document.querySelectorAll('.choice-btn').forEach(b => b.classList.remove('selected'));
    btn.classList.add('selected');
    checkAnswer(btn.dataset.choice);
  }

  function selectTF(btn) {
    if (!canAnswerCurrentQuestion()) return;
    if (btn.classList.contains('correct') || btn.classList.contains('incorrect')) return;
    document.querySelectorAll('.tf-btn').forEach(b => { b.classList.remove('selected-o', 'selected-x'); });
    btn.classList.add(btn.dataset.tf === '○' ? 'selected-o' : 'selected-x');
    checkAnswer(btn.dataset.tf);
  }

  function submitAnswer() {
    if (!canAnswerCurrentQuestion()) return;
    const input = document.getElementById('answer-text');
    if (!input || input.disabled) return;
    if (typeof window.Handwriting !== 'undefined' && window.Handwriting && typeof window.Handwriting.flushRecognition === 'function') {
      window.Handwriting.flushRecognition(input);
    }
    const value = (input.value || '').trim();
    if (!value) { UI.showToast('回答を入力してください', 'warning'); return; }
    checkAnswer(value);
  }

  function checkAnswer(userAnswer) {
    if (!canAnswerCurrentQuestion()) return;
    const q = currentQuiz.questions[currentQuiz.currentIndex];
    if (!q) return;
    let isCorrect = false;

    if (q.type === '記述') {
      // 空白除去・波ダッシュ表記ゆれ・全角半角・数式/イオン上付き下付き表記の統一のうえで正誤判定する
      const normalize = (typeof window.Handwriting !== 'undefined' && window.Handwriting && typeof window.Handwriting.normalizeAnswer === 'function')
        ? window.Handwriting.normalizeAnswer
        : function (s) {
            const subMap = { '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4', '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9', '₊': '+', '₋': '-', '₌': '=', '₍': '(', '₎': ')', 'ₙ': 'n', 'ᵢ': 'i' };
            const supMap = { '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9', '⁺': '+', '⁻': '-', '⁼': '=', '⁽': '(', '⁾': ')', 'ⁿ': 'n', 'ⁱ': 'i' };
            return String(s == null ? '' : s)
              .replace(/\u3000/g, ' ')
              .replace(/[\uFF01-\uFF5D]/g, ch => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
              .replace(/[〜～\uFF5E]/g, '〜')
              .replace(/[−‐‑–—―]/g, '-')
              .replace(/×/g, '*').replace(/÷/g, '/').replace(/π/g, 'pi')
              .replace(/[≦≤]/g, '<=').replace(/[≧≥]/g, '>=').replace(/≠/g, '!=').replace(/±/g, '+-')
              .replace(/⇔/g, '<=>').replace(/⇒/g, '=>').replace(/→/g, '->')
              .replace(/[₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₙᵢ]/g, ch => subMap[ch] || ch)
              .replace(/_{([A-Za-z0-9+\-=()]+)}/g, '$1').replace(/_\(([A-Za-z0-9+\-=]+)\)/g, '$1').replace(/_([A-Za-z0-9]+)/g, '$1')
              .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ]+/g, run => {
                const mapped = run.split('').map(c => supMap[c] || c).join('');
                return /^[A-Za-z0-9].*[+\-=].*[A-Za-z0-9]$/.test(mapped) ? '^(' + mapped + ')' : '^' + mapped;
              })
              .replace(/\^\{([^}]+)\}/g, '^$1')
              .replace(/\^\(([+-]?(?:[0-9]+|[ni])|[0-9]*[+-])\)/g, '^$1')
              .replace(/\^([0-9]*[+-])(?![A-Za-z0-9.(])/g, '$1')
              .replace(/√\s*\(([^)]+)\)/g, 'sqrt($1)')
              .replace(/√\s*([A-Za-z0-9]+)/g, 'sqrt($1)')
              .replace(/√/g, 'sqrt')
              .replace(/\bsqrt\s+([A-Za-z0-9]+)/gi, 'sqrt($1)')
              .replace(/\bsqrt([0-9]+|[A-Za-z])(?![A-Za-z0-9(])/gi, 'sqrt($1)')
              .replace(/\s+/g, '')
              .toLowerCase();
          };
      isCorrect = normalize(userAnswer) === normalize(q.answer);
      if (!isCorrect && q.alternativeAnswers) {
        isCorrect = q.alternativeAnswers.some(a => normalize(userAnswer) === normalize(a));
      }
    } else {
      isCorrect = userAnswer === q.answer ||
        formatDisplayText(userAnswer, q.subjectId) === formatDisplayText(q.answer, q.subjectId);
    }

    const resolvedQ = q.id != null ? questionById.get(q.id) : null;
    const resolvedSubjectId = q.subjectId || (resolvedQ && resolvedQ.subjectId) || resolveSubjectIdFromQuestionId(q.id) || '';
    const resolvedUnitId = q.unitId || (resolvedQ && resolvedQ.unitId) || '';
    currentQuiz.answers.push({ questionId: q.id, userAnswer, correct: isCorrect });
    Storage.addHistoryEntry({
      subjectId: resolvedSubjectId,
      unitId: resolvedUnitId,
      questionId: q.id,
      correct: isCorrect,
      type: q.type
    });
    if (typeof Storage.recordSrsResult === 'function') {
      Storage.recordSrsResult(q.id, resolvedSubjectId, isCorrect);
    }
    if (!isCorrect) { Storage.addWrongAnswer(q.id, resolvedSubjectId); } else { Storage.removeWrongAnswer(q.id); }
    updateWrongCountUI();
    renderSubjects();
    if (selectedSubjectId && resolvedSubjectId === selectedSubjectId) {
      renderSetupUnitStats();
    }

    showFeedback(q, isCorrect, userAnswer);
  }

  function showFeedback(q, isCorrect, userAnswer) {
    if (!q) return;
    // ボタンの色を変える
    if (q.type === '選択') {
      const formattedAns = formatDisplayText(q.answer, q.subjectId);
      const formattedUser = formatDisplayText(userAnswer, q.subjectId);
      document.querySelectorAll('.choice-btn').forEach(b => {
        const bc = b.dataset.choice;
        if (bc === q.answer || formatDisplayText(bc, q.subjectId) === formattedAns) b.classList.add('correct');
        else if ((bc === userAnswer || formatDisplayText(bc, q.subjectId) === formattedUser) && !isCorrect) b.classList.add('incorrect');
        b.style.pointerEvents = 'none';
      });
    } else if (q.type === '○×') {
      document.querySelectorAll('.tf-btn').forEach(b => {
        b.classList.remove('selected-o', 'selected-x');
        if (b.dataset.tf === q.answer) b.classList.add('correct');
        else if (b.dataset.tf === userAnswer && !isCorrect) b.classList.add('incorrect');
        b.style.pointerEvents = 'none';
      });
    } else {
      const input = document.getElementById('answer-text');
      if (input) {
        input.disabled = true;
        if (typeof input.setAttribute === 'function') input.setAttribute('aria-disabled', 'true');
      }
      const box = document.getElementById('descriptive-answer-box');
      const submitBtn = document.getElementById('btn-submit-answer') ||
        (box && typeof box.querySelector === 'function' ? box.querySelector('button[onclick*="submitAnswer"]') : null);
      if (submitBtn) {
        submitBtn.disabled = true;
        if (submitBtn.style) submitBtn.style.pointerEvents = 'none';
      }
    }

    const settings = Storage.getSettings();
    const fb = document.getElementById('quiz-feedback');
    fb.classList.remove('hidden');
    let html = '<div class="quiz-feedback-banner ' + (isCorrect ? 'is-correct' : 'is-incorrect') + '">' +
      '<span class="quiz-feedback-emoji" aria-hidden="true">' + iconSvg(isCorrect ? 'check-circle' : 'x-circle') + '</span>' +
      '<span class="quiz-feedback-title">' + (isCorrect ? '正解！' : '不正解') + '</span>' +
      '</div>';

    if (!isCorrect && q.type === '記述') {
      html += '<div class="quiz-correct-answer">正解: <strong>' + escapeHtml(formatDisplayText(q.answer, q.subjectId)) + '</strong></div>';
    }
    if (settings.showExplanation && q.explanation) {
      html += '<div class="explanation-box"><strong>解説:</strong> ' + escapeHtml(formatDisplayText(q.explanation, q.subjectId)) + '</div>';
    }
    fb.innerHTML = html;
    document.getElementById('quiz-actions').classList.remove('hidden');
    const isLast = currentQuiz.currentIndex >= currentQuiz.questions.length - 1;
    document.getElementById('btn-next-question').textContent = isLast ? '結果を見る' : '次の問題';
  }

  function nextQuestion() {
    if (typeof UI !== 'undefined' && typeof UI.isQuizActive === 'function' && !UI.isQuizActive()) return;
    currentQuiz.currentIndex++;
    if (currentQuiz.currentIndex >= currentQuiz.questions.length) { showResults(); return; }
    renderQuestion();
  }

  function quitQuiz() {
    UI.confirm('クイズを終了しますか？', () => {
      if (currentQuiz.answers.length > 0) {
        showResults();
      } else {
        currentQuiz = { questions: [], currentIndex: 0, answers: [], subjectId: '', config: {} };
        UI.navigateTo('home', { onEnter: renderHome });
        UI.setQuizActive(false);
      }
    });
  }

  // === 結果画面 ===
  function showResults() {
    const total = currentQuiz.answers.length;
    const correct = currentQuiz.answers.filter(a => a.correct).length;
    const score = total > 0 ? Math.round(correct / total * 100) : 0;

    renderSubjects();
    if (selectedSubjectId) renderSetupUnitStats();
    UI.navigateTo('results', {
      onEnter: () => {
        document.getElementById('result-circle').style.setProperty('--score', score);
        UI.animateCounter(document.getElementById('result-score'), score);
        document.getElementById('result-total').textContent = total;
        document.getElementById('result-correct').textContent = correct;
        document.getElementById('result-incorrect').textContent = total - correct;
        renderReviewList();
      }
    });
    UI.setQuizActive(false);
  }

  function renderReviewList() {
    const list = document.getElementById('result-review-list');
    list.innerHTML = currentQuiz.answers.map((a, i) => {
      const q = currentQuiz.questions[i];
      if (!q) return '';
      const qDisplay = formatDisplayText(q.question, q.subjectId);
      const userDisplay = formatDisplayText(a.userAnswer, q.subjectId);
      const ansDisplay = formatDisplayText(q.answer, q.subjectId);
      const expDisplay = q.explanation ? formatDisplayText(q.explanation, q.subjectId) : '';
      return '<div class="result-review-item ' + (a.correct ? 'was-correct' : 'was-incorrect') + '"><div style="display:flex;justify-content:space-between;align-items:center"><span style="font-weight:500">Q' + (i + 1) + '. ' + escapeHtml(qDisplay.substring(0, 60)) + (qDisplay.length > 60 ? '...' : '') + '</span><span style="display:inline-flex;align-items:center;font-size:1.2rem;color:' + (a.correct ? 'var(--correct)' : 'var(--incorrect)') + '">' + iconSvg(a.correct ? 'check-circle' : 'x-circle') + '</span></div>' +
        (!a.correct ? '<div style="margin-top:6px;font-size:.85rem"><span class="text-muted">あなたの回答:</span> ' + escapeHtml(userDisplay) + ' <span class="text-muted">→ 正解:</span> <strong>' + escapeHtml(ansDisplay) + '</strong></div>' : '') +
        (expDisplay ? '<div style="margin-top:4px;font-size:.8rem;color:var(--text-muted)">' + escapeHtml(expDisplay) + '</div>' : '') + '</div>';
    }).join('');
  }

  function retryQuiz() {
    if (!currentQuiz.questions || currentQuiz.questions.length === 0) {
      UI.setQuizActive(false);
      UI.navigateTo('home');
      return;
    }
    const activeQuestions = currentQuiz.questions.filter(q => q && !isQuestionExcluded(q.id));
    if (activeQuestions.length === 0) {
      UI.showToast('出題除外されていない問題がありません', 'warning');
      UI.setQuizActive(false);
      UI.navigateTo('home');
      return;
    }
    currentQuiz.currentIndex = 0;
    currentQuiz.answers = [];
    currentQuiz.questions = shuffleArray(activeQuestions);
    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: renderQuestion });
  }

  function retryWrong() {
    const wrongQsAll = currentQuiz.answers.filter(a => !a.correct).map(a => currentQuiz.questions.find(q => q.id === a.questionId)).filter(Boolean);
    if (wrongQsAll.length === 0) {
      UI.setQuizActive(false);
      UI.showToast('間違えた問題はありません！', 'success');
      return;
    }
    const wrongQs = wrongQsAll.filter(q => !isQuestionExcluded(q.id));
    if (wrongQs.length === 0) {
      UI.setQuizActive(false);
      UI.showToast('出題除外されていない問題がありません', 'warning');
      return;
    }
    currentQuiz.questions = shuffleArray(wrongQs);
    currentQuiz.currentIndex = 0;
    currentQuiz.answers = [];
    UI.setQuizActive(true);
    UI.navigateTo('quiz', { onEnter: renderQuestion });
  }

  // === 問題自動生成 ===
  let currentGenMode = 'text';
  let uploadedFiles = [];

  function populateGenerateModal() {
    const sel = document.getElementById('gen-subject');
    sel.innerHTML = subjects.map(s => '<option value="' + s.id + '">' + s.name + '</option>').join('');
    sel.addEventListener('change', () => {
      const subj = subjects.find(s => s.id === sel.value);
      const unitSel = document.getElementById('gen-unit');
      unitSel.innerHTML = '<option value="">指定なし</option>' + (subj ? subj.units.map(u => '<option value="' + u.id + '">' + u.name + '</option>').join('') : '');
    });
    initFileDropZone();
  }

  function switchGenMode(mode) {
    currentGenMode = mode;
    const tabs = document.querySelectorAll('.gen-mode-tab');
    tabs.forEach(t => {
      t.classList.remove('active');
      if (typeof t.setAttribute === 'function') t.setAttribute('aria-selected', 'false');
    });
    document.querySelectorAll('.gen-mode-content').forEach(c => c.classList.remove('active'));
    const tabIndex = mode === 'text' ? 0 : mode === 'file' ? 1 : 2;
    if (tabs[tabIndex]) {
      tabs[tabIndex].classList.add('active');
      if (typeof tabs[tabIndex].setAttribute === 'function') tabs[tabIndex].setAttribute('aria-selected', 'true');
    }
    const modeEl = document.getElementById('gen-mode-' + mode);
    if (modeEl) modeEl.classList.add('active');
  }

  function initFileDropZone() {
    const dropZone = document.getElementById('file-drop-zone');
    if (!dropZone) return;
    dropZone.addEventListener('dragover', (e) => {
      e.preventDefault(); e.stopPropagation();
      dropZone.classList.add('drag-over');
    });
    dropZone.addEventListener('dragleave', (e) => {
      e.preventDefault(); e.stopPropagation();
      dropZone.classList.remove('drag-over');
    });
    dropZone.addEventListener('drop', (e) => {
      e.preventDefault(); e.stopPropagation();
      dropZone.classList.remove('drag-over');
      const files = Array.from(e.dataTransfer.files);
      processFiles(files);
    });
  }

  function handleFileUpload(input) {
    const files = Array.from(input.files);
    processFiles(files);
    input.value = '';
  }

  function processFiles(files) {
    const textExts = ['.txt', '.csv', '.md', '.json', '.text'];
    const pdfExts = ['.pdf'];
    const docxExts = ['.docx'];
    const imageExts = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'];
    const allAllowed = [...textExts, ...pdfExts, ...docxExts, ...imageExts];

    files.forEach(file => {
      const ext = '.' + file.name.split('.').pop().toLowerCase();
      if (!allAllowed.includes(ext)) {
        UI.showToast(file.name + ' は対応していない形式です', 'warning');
        return;
      }
      if (uploadedFiles.some(f => f.name === file.name)) {
        UI.showToast(file.name + ' は既に追加されています', 'info');
        return;
      }

      // テキスト系ファイル
      if (textExts.includes(ext)) {
        const reader = new FileReader();
        reader.onload = (e) => {
          uploadedFiles.push({ name: file.name, size: file.size, content: e.target.result, ext: ext, status: 'ready' });
          renderAttachedFiles();
        };
        reader.readAsText(file);
      }
      // PDF
      else if (pdfExts.includes(ext)) {
        uploadedFiles.push({ name: file.name, size: file.size, content: '', ext: ext, status: 'processing' });
        renderAttachedFiles();
        extractPdfText(file, uploadedFiles.length - 1);
      }
      // DOCX
      else if (docxExts.includes(ext)) {
        uploadedFiles.push({ name: file.name, size: file.size, content: '', ext: ext, status: 'processing' });
        renderAttachedFiles();
        extractDocxText(file, uploadedFiles.length - 1);
      }
      // 画像 (OCR)
      else if (imageExts.includes(ext)) {
        uploadedFiles.push({ name: file.name, size: file.size, content: '', ext: ext, status: 'processing' });
        renderAttachedFiles();
        extractImageText(file, uploadedFiles.length - 1);
      }
    });
  }

  async function extractPdfText(file, index) {
    try {
      if (typeof pdfjsLib === 'undefined') {
        uploadedFiles[index].status = 'error';
        uploadedFiles[index].error = 'PDF.jsが読み込まれていません';
        renderAttachedFiles();
        UI.showToast('PDF.jsの読み込みに失敗しました', 'error');
        return;
      }
      pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
      const arrayBuffer = await file.arrayBuffer();
      const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
      let fullText = '';
      for (let i = 1; i <= pdf.numPages; i++) {
        const page = await pdf.getPage(i);
        const textContent = await page.getTextContent();
        const pageText = textContent.items.map(item => item.str).join(' ');
        fullText += pageText + '\n';
      }
      uploadedFiles[index].content = fullText.trim();
      uploadedFiles[index].status = 'ready';
      renderAttachedFiles();
      UI.showToast(file.name + ' のテキストを抽出しました (' + pdf.numPages + 'ページ)', 'success');
    } catch (err) {
      console.error('PDF解析エラー:', err);
      uploadedFiles[index].status = 'error';
      uploadedFiles[index].error = 'PDF解析に失敗しました';
      renderAttachedFiles();
      UI.showToast(file.name + ' の解析に失敗しました', 'error');
    }
  }

  async function extractDocxText(file, index) {
    try {
      if (typeof mammoth === 'undefined') {
        uploadedFiles[index].status = 'error';
        uploadedFiles[index].error = 'mammoth.jsが読み込まれていません';
        renderAttachedFiles();
        UI.showToast('mammoth.jsの読み込みに失敗しました', 'error');
        return;
      }
      const arrayBuffer = await file.arrayBuffer();
      const result = await mammoth.extractRawText({ arrayBuffer: arrayBuffer });
      uploadedFiles[index].content = result.value.trim();
      uploadedFiles[index].status = 'ready';
      renderAttachedFiles();
      UI.showToast(file.name + ' のテキストを抽出しました', 'success');
    } catch (err) {
      console.error('DOCX解析エラー:', err);
      uploadedFiles[index].status = 'error';
      uploadedFiles[index].error = 'DOCX解析に失敗しました';
      renderAttachedFiles();
      UI.showToast(file.name + ' の解析に失敗しました', 'error');
    }
  }

  async function extractImageText(file, index) {
    try {
      const formData = new FormData();
      formData.append('image', file);
      const res = await fetch('/api/ocr', { method: 'POST', body: formData });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.error || 'OCRサーバーエラー (HTTP ' + res.status + ')');
      }
      const data = await res.json();
      uploadedFiles[index].content = data.text || '';
      uploadedFiles[index].status = 'ready';
      renderAttachedFiles();
      UI.showToast(file.name + ' のOCR処理が完了しました', 'success');
    } catch (err) {
      console.error('OCRエラー:', err);
      uploadedFiles[index].status = 'error';
      uploadedFiles[index].error = err.message || 'OCR処理に失敗しました。server.py が起動しているか確認してください。';
      renderAttachedFiles();
      UI.showToast('OCR失敗: ' + (err.message || '接続エラー'), 'error');
    }
  }

  function renderAttachedFiles() {
    const container = document.getElementById('attached-files');
    if (!container) return;
    const fileIcons = {
      '.txt': iconSvg('file-text'), '.csv': iconSvg('chart'), '.md': iconSvg('file-text'), '.json': iconSvg('sliders'), '.text': iconSvg('file-text'),
      '.pdf': iconSvg('file'), '.docx': iconSvg('file-text'), '.jpg': iconSvg('image'), '.jpeg': iconSvg('image'), '.png': iconSvg('image'),
      '.bmp': iconSvg('image'), '.tiff': iconSvg('image'), '.tif': iconSvg('image')
    };
    const statusLabels = {
      'ready': '<span class="status-badge-inline" style="color:var(--correct);font-size:0.75rem">' + iconText('check', '準備完了') + '</span>',
      'processing': '<span class="status-badge-inline" style="color:var(--warning);font-size:0.75rem">' + iconText('clock', '処理中...') + '</span>',
      'error': '<span class="status-badge-inline" style="color:var(--incorrect);font-size:0.75rem">' + iconText('x', 'エラー') + '</span>'
    };
    container.innerHTML = uploadedFiles.map((f, i) => {
      const icon = fileIcons[f.ext] || iconSvg('file');
      const sizeStr = f.size < 1024 ? f.size + ' B' : (f.size / 1024).toFixed(1) + ' KB';
      const status = statusLabels[f.status] || '';
      const errorMsg = f.error ? '<div style="font-size:0.7rem;color:var(--incorrect);margin-top:2px">' + escapeHtml(f.error) + '</div>' : '';
      return '<div class="attached-file' + (f.status === 'processing' ? ' processing' : '') + '">' +
        '<span class="file-icon" aria-hidden="true">' + icon + '</span>' +
        '<div class="file-info"><div class="file-name">' + escapeHtml(f.name) + '</div><div class="file-size">' + sizeStr + ' ' + status + '</div>' + errorMsg + '</div>' +
        '<button type="button" class="file-remove" onclick="App.removeFile(' + i + ')" title="削除" aria-label="' + escapeAttr(f.name) + ' を削除">' + iconSvg('x') + '</button></div>';
    }).join('');
  }

  function removeFile(index) {
    uploadedFiles.splice(index, 1);
    renderAttachedFiles();
  }

  /**
   * 自動生成モーダルの問題タイプ選択状態（チップ・すべて選択ボタン）を同期する
   */
  function syncGenTypeUI() {
    const checkboxes = Array.from(document.querySelectorAll('#modal-generate input[type=checkbox]'));
    let allChecked = checkboxes.length > 0;
    checkboxes.forEach(cb => {
      const checked = Boolean(cb.checked);
      if (!checked) allChecked = false;
      const chip = cb.closest ? cb.closest('.gen-type-chip') : null;
      if (chip) chip.classList.toggle('active', checked);
    });
    const allBtn = document.getElementById('btn-gen-types-all');
    if (allBtn) {
      allBtn.classList.toggle('active', allChecked);
      allBtn.setAttribute('aria-pressed', allChecked ? 'true' : 'false');
    }
  }

  /**
   * 自動生成モーダルで問題タイプチェック変更時に0件選択を防ぐ
   */
  function onGenTypeChange(checkbox) {
    const checked = document.querySelectorAll('#modal-generate input[type=checkbox]:checked');
    if (checked.length === 0) {
      if (checkbox) checkbox.checked = true;
      UI.showToast('問題タイプを1つ以上選択してください', 'warning');
    }
    syncGenTypeUI();
  }

  /**
   * 自動生成モーダルの問題タイプをすべて選択状態にする
   */
  function selectAllGenTypes() {
    document.querySelectorAll('#modal-generate input[type=checkbox]').forEach(cb => {
      cb.checked = true;
    });
    syncGenTypeUI();
  }

  function generateQuestions() {
    let text = '';
    if (currentGenMode === 'web') {
      text = window._webSearchText || '';
      if (!text) { UI.showToast('まず検索を実行してください', 'warning'); return; }
    } else if (currentGenMode === 'text') {
      text = document.getElementById('gen-text').value.trim();
      if (!text) { UI.showToast('テキストを入力してください', 'warning'); return; }
    } else {
      if (uploadedFiles.length === 0) { UI.showToast('ファイルを読み込んでください', 'warning'); return; }
      const processing = uploadedFiles.filter(f => f.status === 'processing');
      if (processing.length > 0) { UI.showToast(processing.length + '個のファイルを処理中です。しばらくお待ちください', 'info'); return; }
      const readyFiles = uploadedFiles.filter(f => f.status === 'ready' && f.content);
      if (readyFiles.length === 0) { UI.showToast('テキストを抽出できたファイルがありません', 'warning'); return; }
      text = readyFiles.map(f => f.content).join('\n\n');
    }

    const subjectId = document.getElementById('gen-subject').value;
    const unitId = document.getElementById('gen-unit').value;
    const checkboxes = document.querySelectorAll('#modal-generate input[type=checkbox]:checked');
    const types = Array.from(checkboxes).map(cb => cb.value).filter(v => ALL_QUIZ_TYPES.includes(v));
    if (types.length === 0) { UI.showToast('問題タイプを1つ以上選択してください', 'warning'); return; }

    const generated = QuestionGenerator.generateFromText(text, subjectId, unitId, { types, count: 30 });
    if (generated.length === 0) { UI.showToast('問題を生成できませんでした。テキスト形式を確認してください', 'error'); return; }

    // 全問確認モーダルを表示
    window._pendingGenerated = generated;
    showGenReviewModal(generated);
  }

  function showGenReviewModal(generated) {
    document.getElementById('gen-review-stats').innerHTML = iconSvg('sparkle') + ' <strong>' + generated.length + '問</strong> 生成されました';
    const list = document.getElementById('gen-review-list');
    list.innerHTML = generated.map((q, i) => {
      const ansText = escapeHtml(q.answer);
      return '<div class="qlist-item" data-gen-idx="' + i + '" style="margin-bottom:8px">' +
        '<div class="qlist-item-header"><div style="display:flex;align-items:center;gap:8px">' +
        renderTypeBadgeHtml(q.type) +
        '<span style="font-size:0.8rem;color:var(--text-muted)">難易度: ' + q.difficulty + '</span></div>' +
        '<button class="btn-delete-question" onclick="App.removeGenQuestion(' + i + ')" title="この問題を除外">' + iconSvg('x') + '</button></div>' +
        '<div class="qlist-question">' + escapeHtml(q.question) + '</div>' +
        '<div class="qlist-answer"><span style="font-weight:bold;color:var(--correct)">正解:</span> ' + ansText + '</div>' +
        (q.explanation ? '<div style="font-size:.8rem;color:var(--text-muted);margin-top:4px">' + escapeHtml(q.explanation) + '</div>' : '') +
        '</div>';
    }).join('');
    UI.openModal('modal-gen-review');
  }

  function removeGenQuestion(index) {
    if (!window._pendingGenerated) return;
    window._pendingGenerated.splice(index, 1);
    if (window._pendingGenerated.length === 0) {
      UI.closeModal('modal-gen-review');
      UI.showToast('すべての問題を除外しました', 'info');
      return;
    }
    showGenReviewModal(window._pendingGenerated);
  }

  function saveGeneratedQuestions() {
    if (!window._pendingGenerated || window._pendingGenerated.length === 0) return;
    const pending = window._pendingGenerated;
    Storage.addCustomQuestions(pending);
    for (let i = 0; i < pending.length; i++) {
      const cq = pending[i];
      if (cq && cq.id && addQuestionToIndex(cq)) {
        customQuestionIds.add(cq.id);
      }
    }
    rebuildEffectiveUnitTotals();
    UI.showToast(pending.length + '問を追加しました！', 'success');
    UI.closeModal('modal-gen-review');
    UI.closeModal('modal-generate');
    document.getElementById('gen-text').value = '';
    document.getElementById('gen-preview').classList.add('hidden');
    uploadedFiles = [];
    renderAttachedFiles();
    pushToServer(pending);
    window._pendingGenerated = null;
    renderSubjects();
  }

  // === 設定 ===
  function initSettings() {
    applyFeatureFlags();
    const s = Storage.getSettings();
    const themeToggle = document.getElementById('toggle-theme');
    const expToggle = document.getElementById('toggle-explanation');
    const isDark = s.theme === 'dark';
    const showExp = s.showExplanation !== false;
    if (themeToggle) {
      themeToggle.classList.toggle('active', isDark);
      if (typeof themeToggle.setAttribute === 'function') themeToggle.setAttribute('aria-checked', String(isDark));
    }
    if (expToggle) {
      expToggle.classList.toggle('active', showExp);
      if (typeof expToggle.setAttribute === 'function') expToggle.setAttribute('aria-checked', String(showExp));
    }
    if (FEATURE_FLAGS.enableFirebaseSync) {
      renderFirebaseStatus();
    }
    const storageUsageEl = document.getElementById('storage-usage');
    if (storageUsageEl) storageUsageEl.textContent = Storage.getStorageUsage().formatted;
    renderApiKeyStatus();
  }

  function toggleTheme(el) {
    const theme = UI.toggleTheme();
    const isDark = theme === 'dark';
    if (el) {
      el.classList.toggle('active', isDark);
      if (typeof el.setAttribute === 'function') el.setAttribute('aria-checked', String(isDark));
    }
  }

  function toggleThemeFromHeader() {
    UI.toggleTheme();
  }

  function toggleSetting(el, key) {
    const s = Storage.getSettings();
    s[key] = !s[key];
    Storage.saveSettings(s);
    el.classList.toggle('active', s[key]);
    if (typeof el.setAttribute === 'function') el.setAttribute('aria-checked', String(Boolean(s[key])));
  }

  function updateQuestionCount(val) {
    const s = Storage.getSettings();
    s.questionCount = parseInt(val);
    Storage.saveSettings(s);
  }

  function exportData() {
    const data = Storage.exportData();
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'manabits_backup_' + new Date().toISOString().slice(0, 10) + '.json';
    a.click();
    URL.revokeObjectURL(a.href);
    UI.showToast('データをエクスポートしました', 'success');
  }

  function importData(input) {
    const file = input.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const data = JSON.parse(e.target.result);
        Storage.importData(data);
        const importedCustom = Storage.getCustomQuestions();
        for (let i = 0; i < importedCustom.length; i++) {
          const cq = importedCustom[i];
          if (cq && cq.id && addQuestionToIndex(cq)) {
            customQuestionIds.add(cq.id);
          }
        }
        rebuildEffectiveUnitTotals();
        if (allQuestions.length > 0) {
          applyHistoryBackfill(allQuestions);
        }
        if (manifestMode && !allSubjectsLoaded) {
          scheduleLegacyHistoryBackfill();
        }
        if (allSubjectsLoaded && allQuestions.length > 0 && typeof Storage.pruneOrphanWrongAnswers === 'function') {
          Storage.pruneOrphanWrongAnswers(getValidQuestionIdSet());
        }
        if (typeof Storage.syncLegacyWrongToSrs === 'function') {
          Storage.syncLegacyWrongToSrs();
        }
        UI.showToast('データをインポートしました', 'success');
        updateWrongCountUI();
        syncReferenceContext();
        renderHome();
        renderSubjects();
        initSettings();
      } catch (err) {
        UI.showToast('ファイルの読み込みに失敗しました', 'error');
      }
    };
    reader.readAsText(file);
    input.value = '';
  }

  function clearAllData() {
    UI.confirm('すべてのデータを削除しますか？この操作は取り消せません。', () => {
      Storage.clearAllData();
      customQuestionIds.forEach(cqid => removeQuestionFromIndex(cqid));
      customQuestionIds.clear();
      rebuildEffectiveUnitTotals();
      currentQuiz = { questions: [], currentIndex: 0, answers: [], subjectId: '', config: {} };
      UI.setQuizActive(false);
      UI.showToast('データを削除しました', 'info');
      updateWrongCountUI();
      syncReferenceContext();
      renderHome();
      renderSubjects();
      initSettings();
    });
  }

  // === ナビゲーション ===
  function onNavigate(screen) {
    if (screen === 'quiz') {
      if (!UI.isQuizActive() || !currentQuiz || !Array.isArray(currentQuiz.questions) || currentQuiz.questions.length === 0) {
        UI.setQuizActive(false);
        UI.navigateTo('home');
        renderHome();
      }
      return;
    }
    if (screen === 'home') renderHome();
    if (screen === 'subjects') renderSubjects();
    if (screen === 'reference' && typeof window !== 'undefined' && window.Reference && typeof window.Reference.render === 'function') {
      window.Reference.render();
    }
    if (screen === 'settings') {
      initSettings();
    }
  }

  // === クラウド同期 ===
  async function syncQuestions() {
    const statusEl = document.getElementById('sync-status');
    const syncBtn = document.getElementById('btn-sync');
    if (syncBtn) syncBtn.disabled = true;
    if (statusEl) statusEl.innerHTML = iconText('repeat', '同期中...');
    try {
      const customQs = Storage.getCustomQuestions();
      // Firebase (main.js経由)
      if (window.FirebaseSyncModule) {
        if (customQs.length > 0) await window.FirebaseSyncModule.pushQuestions(customQs);
        if (statusEl) statusEl.innerHTML = iconText('check-circle', 'Firebase同期完了！ 合計' + allQuestions.length + '問');
        UI.showToast('Firebase同期完了: ' + allQuestions.length + '問', 'success');
        renderSubjects();
        return;
      }
      // フォールバック: ローカルサーバー
      const res = await fetch('/api/questions/sync', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ questions: customQs })
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      resetQuestionIndexes();
      customQuestionIds.clear();
      for (const sq of (data.questions || [])) addQuestionToIndex(sq);
      for (const cq of customQs) {
        if (cq && cq.id && addQuestionToIndex(cq)) customQuestionIds.add(cq.id);
      }
      allSubjectsLoaded = true;
      for (const s of subjects) { if (s && s.id) loadedSubjects.add(s.id); }
      if (statusEl) statusEl.innerHTML = iconText('check-circle', '同期完了！ 合計' + allQuestions.length + '問');
      UI.showToast('同期完了: ' + allQuestions.length + '問', 'success');
      renderSubjects();
    } catch (e) {
      console.error('同期エラー:', e);
      if (statusEl) statusEl.innerHTML = iconText('x-circle', '同期失敗: ' + (e.message || String(e)));
      UI.showToast('同期に失敗しました', 'error');
    } finally {
      if (syncBtn) syncBtn.disabled = false;
    }
  }

  // === ユーティリティ ===
  function shuffleArray(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    return a;
  }
  function escapeHtml(s) { const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
  function escapeAttr(s) { return s.replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
  function formatDisplayText(text, subjectId) {
    const str = text == null ? '' : String(text);
    if (typeof window !== 'undefined' && window.Symbols && typeof window.Symbols.formatMathChem === 'function') {
      return window.Symbols.formatMathChem(str, subjectId);
    }
    return str;
  }

  // === 起動 ===
  document.addEventListener('DOMContentLoaded', init);
  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
    window.addEventListener('storage', (e) => {
      if (!e || !e.key || e.key === 'quizApp_wrongAnswers' || e.key === 'quizApp_srs' || e.key === 'quizApp_history' || e.key === 'quizApp_unitProgress' || e.key === 'quizApp_unitProgressMeta') {
        if (allSubjectsLoaded && allQuestions.length > 0 && typeof Storage.pruneOrphanWrongAnswers === 'function') {
          Storage.pruneOrphanWrongAnswers(getValidQuestionIdSet());
        }
        renderHome();
        renderSubjects();
        if (selectedSubjectId) renderSetupUnitStats();
      }
    });
  }

  // === 単語一覧 ===
  let vocabData = {};

  async function openVocabList() {
    const subj = subjects.find(s => s.id === selectedSubjectId);
    if (!subj) return;
    if (vocabCache[selectedSubjectId]) {
      vocabData = vocabCache[selectedSubjectId];
    } else {
      const cfg = getVocabBookConfig(selectedSubjectId);
      if (!cfg || !cfg.file) { UI.showToast('単語データが見つかりません', 'error'); return; }
      try {
        const res = await fetch(cfg.file + '?t=' + Date.now());
        if (!res.ok) throw new Error('HTTP ' + res.status);
        vocabData = await res.json();
        vocabCache[selectedSubjectId] = vocabData;
      } catch(e) { UI.showToast('単語データを読み込めませんでした', 'error'); return; }
    }

    document.getElementById('vocab-title').textContent = subj.name + ' - 単語一覧';
    const unitSel = document.getElementById('vocab-unit-select');
    unitSel.innerHTML = '<option value="all">すべて</option>' + subj.units.map(u => '<option value="' + u.id + '">' + u.name + '</option>').join('');
    unitSel.value = 'all';
    renderVocabUnit();
    UI.openModal('modal-vocab-list');
  }

  function renderVocabUnit() {
    const unitId = document.getElementById('vocab-unit-select').value;
    const subj = subjects.find(s => s.id === selectedSubjectId);
    const container = document.getElementById('vocab-container');
    const statsEl = document.getElementById('vocab-stats');
    if (!vocabData || !vocabData.units) {
      statsEl.textContent = '全 0 語';
      container.innerHTML = '<p class="text-muted" style="text-align:center;padding:20px">単語データがありません</p>';
      return;
    }

    let html = '';
    let totalCount = 0;

    let unitsToShow;
    if (unitId === 'all') {
      const orderedIds = subj ? subj.units.map(u => u.id).filter(id => vocabData.units[id]) : [];
      const extraIds = Object.keys(vocabData.units).filter(id => !orderedIds.includes(id));
      unitsToShow = orderedIds.concat(extraIds);
    } else {
      unitsToShow = [unitId];
    }

    const cfg = getVocabBookConfig(selectedSubjectId);
    const isEnglish = cfg ? cfg.isEnglish : false;

    for (const uid of unitsToShow) {
      const words = vocabData.units[uid];
      if (!words) continue;
      const unitInfo = subj ? subj.units.find(u => u.id === uid) : null;
      const unitName = unitInfo ? unitInfo.name : uid;
      totalCount += words.length;

      html += '<div class="vocab-unit-section">';
      html += '<h3 class="vocab-unit-title">' + escapeHtml(unitName) + ' <span class="text-muted" style="font-size:0.85rem;font-weight:400">(' + words.length + '語)</span></h3>';
      html += '<div class="vocab-table"><div class="vocab-table-header"><span>' + (isEnglish ? '英単語' : '古語') + '</span><span>' + (isEnglish ? '意味' : '現代語訳') + '</span></div>';
      for (const item of words) {
        const word = Array.isArray(item) ? item[0] : `${item.num}. ${item.word}`;
        // rawMeaningがある場合は品詞タグや補足を含めた学習用リファレンスを表示する
        const meaning = Array.isArray(item) ? item[1] : (item.rawMeaning || item.meaning);
        html += '<div class="vocab-row"><span class="vocab-word">' + escapeHtml(word) + '</span><span class="vocab-meaning">' + escapeHtml(meaning) + '</span></div>';
      }
      html += '</div></div>';
    }

    statsEl.textContent = '全 ' + totalCount + ' 語';
    container.innerHTML = html || '<p class="text-muted" style="text-align:center;padding:20px">該当する単語がありません</p>';
  }

  // === 教科別正答率 ===
  function renderSubjectAccuracy() {
    const subjectStats = Storage.getSubjectStats();
    const el = document.getElementById('subject-accuracy-list');
    if (!el) return;
    const statsEntries = subjects.map(s => {
      const st = subjectStats[s.id];
      if (!st || st.total === 0) return null;
      return { subject: s, stats: st };
    }).filter(Boolean);

    if (statsEntries.length === 0) {
      el.innerHTML = '<p class="text-muted" style="padding:20px;text-align:center">まだ学習記録がありません。「教科」または「クイックスタート」から演習を始めましょう。</p>';
      return;
    }

    el.innerHTML = statsEntries.map(e => {
      const color = getCategoryColor(e.subject.category);
      const streak = Number(e.stats.streak) || 0;
      const maxStreak = Number(e.stats.maxStreak) || 0;
      const streakClass = streak > 0 ? 'accuracy-streak-pill is-active' : 'accuracy-streak-pill';
      const bestHtml = maxStreak > streak
        ? '<span class="accuracy-best-streak" title="これまでの最高連続正解数">最高 ' + maxStreak + '問</span>'
        : '';
      return '<div class="accuracy-item">' +
        '<div class="accuracy-header">' +
        '<span class="accuracy-name" style="color:' + color + '">' + escapeHtml(e.subject.name) + '</span>' +
        '<span class="accuracy-rate">' + e.stats.rate + '%</span>' +
        '</div>' +
        '<div class="accuracy-bar"><div class="accuracy-bar-fill" style="width:' + e.stats.rate + '%;background:' + color + '"></div></div>' +
        '<div class="accuracy-detail text-muted">' +
        '<span class="accuracy-counts">' + e.stats.correct + ' / ' + e.stats.total + ' 正解</span>' +
        '<span class="accuracy-streak-wrap">' +
        '<span class="' + streakClass + '">' + iconText('flame', '連続正解: ' + streak + '問') + '</span>' +
        bestHtml +
        '</span>' +
        '</div>' +
        '</div>';
    }).join('');
  }

  // === Gemini API + Search Grounding 設定 (Gemini 4 Hydrogen 一本化) ===
  const GEMINI_API_KEY_STORAGE = 'manabits_geminiApiKey';
  const GEMINI_AI_CONFIG = Object.freeze({
    displayName: 'Gemini 4 Hydrogen',
    modelId: 'gemini-4-hydrogen',
    endpointBase: 'https://generativelanguage.googleapis.com/v1beta/models'
  });

  function getGeminiApiKey() {
    if (typeof localStorage === 'undefined') return '';
    return (localStorage.getItem(GEMINI_API_KEY_STORAGE) || '').trim();
  }

  function setApiKeyVisibility(visible) {
    const input = typeof document !== 'undefined' ? document.getElementById('api-key-input') : null;
    const toggleBtn = typeof document !== 'undefined' ? document.getElementById('btn-toggle-api-key-visibility') : null;
    const isVisible = Boolean(visible);
    if (input) input.type = isVisible ? 'text' : 'password';
    if (toggleBtn) {
      toggleBtn.innerHTML = isVisible ? iconText('eye-off', '隠す') : iconText('eye', '表示');
      if (typeof toggleBtn.setAttribute === 'function') {
        toggleBtn.setAttribute('aria-label', isVisible ? 'APIキーを隠す' : 'APIキーを表示');
        toggleBtn.setAttribute('aria-pressed', String(isVisible));
      }
    }
  }

  function toggleApiKeyVisibility() {
    const input = typeof document !== 'undefined' ? document.getElementById('api-key-input') : null;
    if (!input) return;
    setApiKeyVisibility(input.type === 'password');
  }

  function setGeminiApiKey(key) {
    if (typeof localStorage !== 'undefined') {
      if (key && String(key).trim()) {
        localStorage.setItem(GEMINI_API_KEY_STORAGE, String(key).trim());
      } else {
        localStorage.removeItem(GEMINI_API_KEY_STORAGE);
        try {
          localStorage.removeItem('studyquest_geminiApiKey');
        } catch (e) {}
      }
    }
    setApiKeyVisibility(false);
    renderApiKeyStatus();
  }

  function getGeminiEndpoint() {
    return `${GEMINI_AI_CONFIG.endpointBase}/${GEMINI_AI_CONFIG.modelId}:generateContent`;
  }

  function renderApiKeyStatus() {
    const container = document.getElementById('api-key-status');
    const deleteBtn = document.getElementById('btn-delete-api-key');
    const key = getGeminiApiKey();
    if (deleteBtn) {
      deleteBtn.disabled = !key;
      if (typeof deleteBtn.setAttribute === 'function') {
        deleteBtn.setAttribute('aria-disabled', String(!key));
      }
    }
    if (!container) return;
    if (key) {
      const masked = key.slice(0, 8) + '••••••••' + key.slice(-4);
      container.innerHTML = '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">' +
        '<span class="status-badge-inline" style="color:var(--correct);font-weight:600">' + iconText('check-circle', '設定済み') + '</span>' +
        '<code style="font-size:0.8rem;background:var(--bg-subtle);border:1px solid var(--border-color);padding:4px 10px;border-radius:6px;color:var(--text-muted)">' + escapeHtml(masked) + '</code>' +
        '</div>';
    } else {
      container.innerHTML = '<span class="status-badge-inline" style="color:var(--warning);font-weight:600">' + iconText('alert', '未設定 — AI検索を使用するにはAPIキーを入力してください') + '</span>';
    }
  }

  function saveApiKeyFromInput() {
    const input = document.getElementById('api-key-input');
    if (!input) return;
    const key = input.value.trim();
    if (!key) { UI.showToast('APIキーを入力してください', 'warning'); return; }
    if (!key.startsWith('AIza')) { UI.showToast('無効なAPIキー形式です', 'error'); return; }
    setGeminiApiKey(key);
    input.value = '';
    UI.showToast('APIキーを保存しました', 'success');
  }

  function deleteApiKey() {
    const input = document.getElementById('api-key-input');
    if (input) input.value = '';
    setGeminiApiKey(null);
    UI.showToast('APIキーを削除しました', 'info');
  }

  function createAbortError() {
    const err = new Error('ユーザーによってAI検索がキャンセルされました');
    err.name = 'AbortError';
    err.status = -1;
    return err;
  }

  function waitWithAbort(ms, signal) {
    return new Promise((resolve, reject) => {
      if (signal && signal.aborted) {
        reject(createAbortError());
        return;
      }
      const timer = setTimeout(() => {
        if (signal && typeof signal.removeEventListener === 'function') {
          signal.removeEventListener('abort', onAbort);
        }
        resolve();
      }, ms);
      function onAbort() {
        clearTimeout(timer);
        if (signal && typeof signal.removeEventListener === 'function') {
          signal.removeEventListener('abort', onAbort);
        }
        reject(createAbortError());
      }
      if (signal && typeof signal.addEventListener === 'function') {
        signal.addEventListener('abort', onAbort, { once: true });
      }
    });
  }

  function cancelWebSearch() {
    if (activeWebSearchController) {
      activeWebSearchController.abort();
      activeWebSearchController = null;
    }
  }

  async function callGeminiAPI(prompt, useGrounding, statusEl, signal) {
    const requestBody = {
      contents: [{
        role: 'user',
        parts: [{ text: prompt }]
      }],
      generationConfig: {
        temperature: 0.3,
        maxOutputTokens: 4096
      }
    };
    if (useGrounding) {
      requestBody.tools = [{ google_search: {} }];
    }

    const maxRetries = 2;
    const baseDelay = 4000;

    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      if (signal && signal.aborted) {
        throw createAbortError();
      }
      if (attempt > 0) {
        const delay = baseDelay * Math.pow(2, attempt - 1);
        const delaySec = Math.round(delay / 1000);
        if (statusEl) {
          statusEl.innerHTML = '<div class="web-search-loading"><span><div class="spinner"></div> レート制限中... ' + delaySec + '秒後にリトライします (試行 ' + (attempt + 1) + '/' + (maxRetries + 1) + ')</span>' +
            '<button type="button" class="btn btn-sm btn-secondary" id="btn-web-search-cancel" onclick="App.cancelWebSearch()">キャンセル</button></div>';
        }
        await waitWithAbort(delay, signal);
        if (statusEl) {
          statusEl.innerHTML = '<div class="web-search-loading"><span><div class="spinner"></div> ' + escapeHtml(GEMINI_AI_CONFIG.displayName) + ' にリトライ中... (試行 ' + (attempt + 1) + '/' + (maxRetries + 1) + ')</span>' +
            '<button type="button" class="btn btn-sm btn-secondary" id="btn-web-search-cancel" onclick="App.cancelWebSearch()">キャンセル</button></div>';
        }
      }

      const apiKey = getGeminiApiKey();
      const endpoint = getGeminiEndpoint();
      if (!endpoint || !apiKey) {
        throw { status: 0, message: 'APIキーが設定されていません。設定画面でAPIキーを入力してください。' };
      }
      if (typeof navigator !== 'undefined' && navigator.onLine === false) {
        throw { status: 0, message: '現在オフラインのためAI検索を実行できません。ネットワーク接続を確認してください。' };
      }

      const fetchOptions = {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-goog-api-key': apiKey
        },
        body: JSON.stringify(requestBody)
      };
      if (signal) fetchOptions.signal = signal;

      const res = await fetch(endpoint, fetchOptions);

      if (res.ok) {
        return await res.json();
      }

      if (res.status === 429) {
        const errData = await res.json().catch(() => ({}));
        const detail = errData.error?.message || '';
        console.warn('Gemini 429 (attempt ' + (attempt + 1) + '):', detail);
        if (attempt === maxRetries) {
          throw { status: 429, message: detail || 'レート制限 (HTTP 429) を超過しました。しばらく待ってから再度お試しください。', retried: true };
        }
        continue;
      }

      const errData = await res.json().catch(() => ({}));
      const rawMsg = errData.error?.message || '';
      if (res.status === 404) {
        throw {
          status: 404,
          message: `モデル (${GEMINI_AI_CONFIG.modelId}) またはAPIエンドポイントが見つかりませんでした (HTTP 404)。${rawMsg ? '詳細: ' + rawMsg : ''}`.trim()
        };
      }
      throw { status: res.status, message: rawMsg || 'HTTP ' + res.status };
    }
  }

  async function searchWeb() {
    cleanupLegacyAiStorage();
    const queryEl = document.getElementById('web-search-query');
    const query = queryEl ? queryEl.value.trim() : '';
    const statusEl = document.getElementById('web-search-status');
    const resultsEl = document.getElementById('web-search-results');
    const searchBtn = document.getElementById('btn-web-search');

    if (!query) { UI.showToast('検索キーワードを入力してください', 'warning'); return; }

    if (!getGeminiApiKey()) {
      if (statusEl) {
        statusEl.classList.remove('hidden');
        statusEl.innerHTML = '<div class="web-search-error">' + iconText('x-circle', 'APIキーが設定されていません。設定画面で Google Gemini APIキーを入力してください。') + '</div>';
      }
      UI.showToast('APIキーが設定されていません。設定画面で入力してください', 'error');
      return;
    }

    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      if (statusEl) {
        statusEl.classList.remove('hidden');
        statusEl.innerHTML = '<div class="web-search-error">' + iconText('x-circle', 'オフラインのためAI検索を実行できません。インターネット接続を確認してください。') + '</div>';
      }
      UI.showToast('オフラインのためAI検索を実行できません', 'error');
      return;
    }

    cancelWebSearch();
    const controller = typeof AbortController === 'function' ? new AbortController() : null;
    activeWebSearchController = controller;
    const signal = controller ? controller.signal : null;

    if (statusEl) {
      statusEl.classList.remove('hidden');
      statusEl.innerHTML = '<div class="web-search-loading"><span><div class="spinner"></div> ' + escapeHtml(GEMINI_AI_CONFIG.displayName) + ' が Google 検索中...</span>' +
        '<button type="button" class="btn btn-sm btn-secondary" id="btn-web-search-cancel" onclick="App.cancelWebSearch()">キャンセル</button></div>';
    }
    if (resultsEl) resultsEl.classList.add('hidden');
    if (searchBtn) searchBtn.disabled = true;

    const prompt = `あなたは学習教材の専門家です。以下のトピックについて、最新かつ正確な情報を収集してください。

【検索トピック】
${query}

【指示】
1. 上記トピックについて詳しく調べてください
2. 試験対策に役立つ詳細な学習資料を作成してください
3. 以下の形式で回答してください：

【トピック概要】
（トピックの概要を2-3文で説明）

【重要ポイント】
ポイント1: 詳細な説明
ポイント2: 詳細な説明
（できるだけ多くのポイントを列挙）

【重要用語】
用語1: 定義・説明
用語2: 定義・説明
（できるだけ多くの用語を列挙）

【よく出る問題パターン】
パターン1: 具体的な問題例と答え
パターン2: 具体的な問題例と答え

【重要な注意事項】
- 回答に*（アスタリスク）や**などのMarkdown記法を一切使用しないでください。プレーンテキストで回答してください。
- 問題文だけを読んで回答がわかるように、問題文に十分な情報を含めてください。

日本語で回答してください。高校生の定期試験対策として使える内容にしてください。`;

    try {
      let data = null;
      let usedGrounding = false;

      // まずSearch Grounding付きで試行
      try {
        if (statusEl) {
          statusEl.innerHTML = '<div class="web-search-loading"><span><div class="spinner"></div> ' + escapeHtml(GEMINI_AI_CONFIG.displayName) + ' が Google 検索中 (Search Grounding)...</span>' +
            '<button type="button" class="btn btn-sm btn-secondary" id="btn-web-search-cancel" onclick="App.cancelWebSearch()">キャンセル</button></div>';
        }
        data = await callGeminiAPI(prompt, true, statusEl, signal);
        usedGrounding = true;
      } catch (groundingErr) {
        if (groundingErr && groundingErr.name === 'AbortError') {
          throw groundingErr;
        }
        if (groundingErr && groundingErr.status === 429 && groundingErr.retried) {
          console.warn('Search Grounding 429, falling back to non-grounding mode');
          if (statusEl) {
            statusEl.innerHTML = '<div class="web-search-loading"><span><div class="spinner"></div> Search Grounding制限中... ' + escapeHtml(GEMINI_AI_CONFIG.displayName) + ' で回答を生成中...</span>' +
              '<button type="button" class="btn btn-sm btn-secondary" id="btn-web-search-cancel" onclick="App.cancelWebSearch()">キャンセル</button></div>';
          }
          try {
            data = await callGeminiAPI(prompt, false, statusEl, signal);
            usedGrounding = false;
          } catch (fallbackErr) {
            if (fallbackErr && fallbackErr.name === 'AbortError') {
              throw fallbackErr;
            }
            const fbErr = new Error('Gemini API エラー: ' + (fallbackErr?.message || '不明なエラー'));
            fbErr.status = fallbackErr?.status;
            throw fbErr;
          }
        } else {
          const gErr = new Error('Gemini API エラー: ' + (groundingErr?.message || '不明なエラー'));
          gErr.status = groundingErr?.status;
          throw gErr;
        }
      }

      // レスポンスからテキストを抽出
      let responseText = '';
      if (data && data.candidates && data.candidates[0]) {
        const parts = data.candidates[0].content?.parts || [];
        responseText = parts.map(p => p.text || '').join('\n');
      }

      if (!responseText) {
        if (statusEl) statusEl.innerHTML = '<div class="web-search-empty">' + iconText('alert', '検索結果を取得できませんでした。キーワードを変えてお試しください。') + '</div>';
        return;
      }

      // Search Groundingのメタデータを取得
      const groundingMeta = data.candidates[0]?.groundingMetadata;
      const searchQueries = groundingMeta?.webSearchQueries || [];
      const searchResults = groundingMeta?.groundingChunks || [];

      window._webSearchText = responseText;

      // 結果表示
      let resultHtml = '<div class="web-result-item" style="white-space:pre-wrap;line-height:1.7">' + escapeHtml(responseText) + '</div>';

      // 検索クエリ情報を表示
      if (searchQueries.length > 0) {
        resultHtml = '<div style="margin-bottom:12px;padding:10px;background:rgba(108,99,255,0.1);border-radius:8px;font-size:0.8rem">' +
          '<strong>' + iconText('search', '実行された検索:') + '</strong> ' + searchQueries.map(q => escapeHtml(q)).join(', ') + '</div>' + resultHtml;
      }

      // 参照ソース情報を表示
      if (searchResults.length > 0) {
        resultHtml += '<div style="margin-top:12px;padding:10px;background:rgba(0,212,170,0.1);border-radius:8px;font-size:0.75rem">' +
          '<strong>' + iconText('book', '情報ソース:') + '</strong><br>' +
          searchResults.slice(0, 5).map(chunk => {
            const web = chunk.web;
            if (web) return '<a href="' + escapeAttr(web.uri || '') + '" target="_blank" rel="noopener noreferrer" style="color:var(--accent);text-decoration:underline">' + escapeHtml(web.title || web.uri || '') + '</a>';
            return '';
          }).filter(Boolean).join('<br>') +
          '</div>';
      }

      const modeLabel = usedGrounding
        ? `${GEMINI_AI_CONFIG.displayName} が Search Grounding で情報を取得しました`
        : `${GEMINI_AI_CONFIG.displayName} の知識から情報を生成しました（Search Grounding 制限のためフォールバック）`;
      if (statusEl) statusEl.innerHTML = '<div class="web-search-success">' + iconText('check-circle', modeLabel) + '</div>';
      if (resultsEl) {
        resultsEl.classList.remove('hidden');
        resultsEl.innerHTML = '<div class="web-results-header">' + iconText('bot', 'AI検索結果プレビュー (' + GEMINI_AI_CONFIG.displayName + ')') + '</div>' + resultHtml +
          '<div class="text-muted" style="font-size:0.8rem;margin-top:8px;text-align:center">↑ 上記のテキストから問題を生成します。下の「問題を生成」ボタンを押してください。</div>';
      }
    } catch (err) {
      if (err && err.name === 'AbortError') {
        if (statusEl) statusEl.innerHTML = '<div class="web-search-empty">' + iconText('stop', 'AI検索をキャンセルしました。') + '</div>';
        return;
      }
      console.error('Gemini API Error:', err);
      const errMsg = err?.message || String(err);
      let filterHint = '';
      if (err?.status === 403 || err?.status === 0 || /failed to fetch|network|block|refused|cors|オフライン/i.test(errMsg)) {
        filterHint = '<div style="margin-top:8px;padding:8px 12px;background:rgba(239,68,68,0.1);border-radius:6px;font-size:0.8rem;color:var(--text-secondary);line-height:1.6">' +
          iconSvg('alert') + ' <strong>ネットワーク接続・制限の可能性があります：</strong><br>' +
          'オフライン環境や学校等のネットワーク制限（i-FILTER・ファイアウォール等）により、AI検索APIへの通信がブロックされた可能性があります。内蔵の問題セットをご利用いただくか、通信環境をご確認ください。' +
          '</div>';
      }
      if (statusEl) statusEl.innerHTML = '<div class="web-search-error">' + iconText('x-circle', 'AI検索エラー: ' + errMsg) + '</div>' + filterHint;
    } finally {
      activeWebSearchController = null;
      if (searchBtn) searchBtn.disabled = false;
    }
  }

  // === 問題編集 ===
  let editingQuestionId = null;

  function openEditQuestion(questionId) {
    const q = questionById.get(questionId) || allQuestions.find(item => item.id === questionId);
    if (!q) { UI.showToast('問題が見つかりません', 'error'); return; }
    editingQuestionId = questionId;
    document.getElementById('edit-q-text').value = q.question;
    document.getElementById('edit-q-answer').value = q.answer;
    document.getElementById('edit-q-explanation').value = q.explanation || '';
    document.getElementById('edit-q-type').value = q.type;
    document.getElementById('edit-q-diff').value = q.difficulty || 1;
    const choicesGroup = document.getElementById('edit-q-choices-group');
    if (q.type === '選択' && q.choices) {
      choicesGroup.style.display = 'block';
      document.getElementById('edit-q-choices').value = q.choices.join(', ');
    } else {
      choicesGroup.style.display = q.type === '選択' ? 'block' : 'none';
      document.getElementById('edit-q-choices').value = '';
    }
    UI.openModal('modal-edit-question');
  }

  async function saveEditedQuestion() {
    if (!editingQuestionId) return;
    const q = questionById.get(editingQuestionId) || allQuestions.find(item => item.id === editingQuestionId);
    if (!q) { UI.showToast('問題が見つかりません', 'error'); return; }
    const newText = document.getElementById('edit-q-text').value.trim();
    const newAnswer = document.getElementById('edit-q-answer').value.trim();
    if (!newText || !newAnswer) { UI.showToast('問題文と正解は必須です', 'warning'); return; }
    q.question = newText;
    q.answer = newAnswer;
    q.explanation = document.getElementById('edit-q-explanation').value.trim();
    q.type = document.getElementById('edit-q-type').value;
    q.difficulty = parseInt(document.getElementById('edit-q-diff').value);
    if (q.type === '選択') {
      const choicesText = document.getElementById('edit-q-choices').value;
      q.choices = choicesText.split(',').map(c => c.trim()).filter(c => c.length > 0);
      if (!q.choices.includes(q.answer)) q.choices.push(q.answer);
    } else {
      delete q.choices;
    }
    // カスタム問題の場合はlocalStorageも更新
    const customQs = Storage.getCustomQuestions();
    const customIdx = customQs.findIndex(cq => cq.id === editingQuestionId);
    if (customIdx >= 0) {
      customQs[customIdx] = { ...customQs[customIdx], ...q };
      Storage.addCustomQuestions([]); // 内部でconcatされるので代わりに直接書き換え
      localStorage.setItem('quizApp_customQuestions', JSON.stringify(customQs));
    }
    // サーバー/Firebase更新
    if (window.FirebaseSyncModule) {
      try { await window.FirebaseSyncModule.pushQuestions([q]); } catch(e) { console.warn('Firebase更新失敗:', e); }
    }
    try {
      await fetch('/api/questions/' + encodeURIComponent(editingQuestionId), {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(q)
      });
    } catch (e) {}
    UI.closeModal('modal-edit-question');
    UI.showToast('問題を更新しました', 'success');
    renderQuestionList(null);
    editingQuestionId = null;
  }

  // === 教科別回答数 ===
  function openSubjectAnswerBreakdown() {
    const subjectStats = Storage.getSubjectStats();
    const subjectMap = {};
    subjects.forEach(s => subjectMap[s.id] = s);
    const entries = Object.keys(subjectStats)
      .map(sid => ({ subject: subjectMap[sid], stats: subjectStats[sid] }))
      .filter(e => e.subject && e.stats.total > 0)
      .sort((a, b) => b.stats.total - a.stats.total);
    const totalAll = entries.reduce((s, e) => s + e.stats.total, 0);
    const list = document.getElementById('answer-breakdown-list');
    if (entries.length === 0) {
      list.innerHTML = '<p class="text-muted" style="text-align:center;padding:20px">まだ回答記録がありません</p>';
    } else {
      list.innerHTML = '<div style="padding:12px 16px;margin-bottom:12px;background:rgba(139,92,246,0.1);border-radius:12px;display:flex;justify-content:space-between;font-weight:700"><span>合計</span><span>' + totalAll + ' 回答</span></div>' +
        entries.map(e => {
          const color = getCategoryColor(e.subject.category);
          const emoji = getCategoryEmoji(e.subject.category);
          const pct = Math.round(e.stats.total / totalAll * 100);
          return '<div class="accuracy-item"><div class="accuracy-header"><span class="accuracy-name" style="color:' + color + '">' + emoji + ' ' + e.subject.name + '</span><span style="font-weight:700">' + e.stats.total + '回答</span></div>' +
            '<div class="accuracy-bar"><div class="accuracy-bar-fill" style="width:' + pct + '%;background:' + color + '"></div></div>' +
            '<div class="accuracy-detail text-muted">正解 ' + e.stats.correct + ' / 不正解 ' + (e.stats.total - e.stats.correct) + ' (正答率 ' + e.stats.rate + '%)</div></div>';
        }).join('');
    }
    UI.openModal('modal-answer-breakdown');
  }

  // === Firebase設定管理 ===
  // 新アーキテクチャではfirebase/firebase-config.jsに設定を直接記述します。
  // 以下の関数群は既存UIとの互換性のために残しています。
  function renderFirebaseStatus() {
    if (!FEATURE_FLAGS.enableFirebaseSync) return;
    const el = document.getElementById('firebase-status');
    if (!el) return;
    const syncBadge = document.getElementById('syncStatus');
    if (syncBadge && syncBadge.textContent && syncBadge.textContent.includes('同期済み')) {
      el.innerHTML = '<span class="status-badge-inline" style="color:var(--correct);font-weight:600">' + iconText('check-circle', 'Firebase接続済み') + '</span>';
    } else {
      const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('manabits_firebaseConfig') : null;
      if (saved) {
        el.innerHTML = '<span class="status-badge-inline" style="color:var(--correct);font-weight:600">' + iconText('check-circle', 'カスタム設定済み（サイトから入力済）') + '</span>';
      } else {
        el.innerHTML = '<span class="status-badge-inline" style="color:var(--warning);font-weight:600">' + iconText('alert', 'デフォルト設定使用中（独自のFirebaseを使用する場合は「Firebase設定」ボタンから入力してください）') + '</span>';
      }
    }
  }

  function openFirebaseConfigModal() {
    if (!FEATURE_FLAGS.enableFirebaseSync) return;
    const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('manabits_firebaseConfig') : null;
    const input = document.getElementById('firebase-config-input');
    if (saved && input) input.value = saved;
    UI.openModal('modal-firebase-config');
  }

  function saveFirebaseConfig() {
    if (!FEATURE_FLAGS.enableFirebaseSync) return;
    const input = document.getElementById('firebase-config-input');
    if (!input) return;
    try {
      let val = input.value.trim();
      // const firebaseConfig = { ... }; の形式に対応
      val = val.replace(/^(const|let|var)\s+firebaseConfig\s*=\s*/, '');
      val = val.replace(/;$/, '');
      const config = new Function("return " + val)();
      if (!config) { UI.showToast('無効な設定です', 'error'); return; }
      // databaseURL自動補完
      if (!config.databaseURL && config.projectId) {
        config.databaseURL = "https://" + config.projectId + "-default-rtdb.firebaseio.com";
      }
      if (!config.databaseURL) { UI.showToast('databaseURLを自動推測できませんでした', 'error'); return; }
      // LocalStorageに保存 → ページリロードでfirebase-config.jsが読み込む
      localStorage.setItem('manabits_firebaseConfig', JSON.stringify(config));
      UI.showToast('Firebase設定を保存しました。ページをリロードして接続します。', 'success');
      UI.closeModal('modal-firebase-config');
      renderFirebaseStatus();
      // 自動リロードで接続
      setTimeout(() => location.reload(), 1500);
    } catch (e) {
      UI.showToast('無効な形式です。Firebaseのconst firebaseConfig = {...};をそのまま貼り付けてください', 'error');
    }
  }

  function deleteFirebaseConfig() {
    if (!FEATURE_FLAGS.enableFirebaseSync) return;
    UI.confirm('Firebase設定を削除しますか？', () => {
      localStorage.removeItem('manabits_firebaseConfig');
      UI.showToast('Firebase設定を削除しました。ページをリロードします。', 'info');
      renderFirebaseStatus();
      UI.closeModal('modal-firebase-config');
      setTimeout(() => location.reload(), 1500);
    });
  }

  async function uploadToFirebase() {
    if (!FEATURE_FLAGS.enableFirebaseSync) return;
    if (!window.FirebaseSyncModule) {
      UI.showToast('Firebase未接続です', 'warning');
      return;
    }
    UI.confirm('現在の全問題(' + allQuestions.length + '問)をFirebaseに同期しますか？', async () => {
      const statusEl = document.getElementById('sync-status');
      if (statusEl) statusEl.innerHTML = iconText('upload', '同期中...');
      try {
        await window.FirebaseSyncModule.pushQuestions(allQuestions);
        if (statusEl) statusEl.innerHTML = iconText('check-circle', allQuestions.length + '問をFirebaseに同期しました');
        UI.showToast('同期完了！', 'success');
      } catch (e) {
        if (statusEl) statusEl.innerHTML = iconText('x-circle', '同期失敗: ' + e.message);
        UI.showToast('同期に失敗しました', 'error');
      }
    });
  }

  return {
    quickStart: quickStartMixed, openWrongReviewModal, startWrongReview, openSubjectSetup, setQuizType, selectAllQuizTypes, setDifficulty, setQuizDirection,
    setSetupFavoritesOnly, setSetupQuestionCount, getFilteredSetupPool,
    startQuizFromSetup, startQuiz, startFavoriteQuiz, startReferenceQuiz, openQuestionList, setQlistFilter,
    setQlistUnitFilter, toggleQlistUnit, expandAllQlistUnits, collapseAllQlistUnits,
    toggleCurrentFavorite, toggleCurrentExclude, toggleQuestionFavorite, toggleQuestionExclude,
    selectChoice, selectTF, submitAnswer, nextQuestion, quitQuiz, toggleQuizHint,
    retryQuiz, retryWrong, generateQuestions, onGenTypeChange, selectAllGenTypes, saveGeneratedQuestions,
    toggleTheme, toggleThemeFromHeader, toggleSetting, updateQuestionCount,
    exportData, importData, clearAllData, filterCategory, onNavigate,
    openVocabList, renderVocabUnit,
    switchGenMode, handleFileUpload, removeFile, searchWeb, cancelWebSearch,
    toggleQuestionEditMode, deleteQuestion, syncQuestions,
    openEditQuestion, saveEditedQuestion, openSubjectAnswerBreakdown,
    saveApiKeyFromInput, deleteApiKey, toggleApiKeyVisibility, renderApiKeyStatus,
    openQuickStartModal, quickStartMixed, quickStartSubject,
    openFirebaseConfigModal, saveFirebaseConfig, deleteFirebaseConfig, uploadToFirebase,
    removeGenQuestion, renderFirebaseStatus,
    updateAppQuizData,
    ensureSubjectLoaded, ensureSubjectsLoaded, ensureAllSubjectsLoaded, isSubjectLoaded,
    whenHistoryBackfilled: () => legacyHistoryBackfillPromise || Promise.resolve(null),
    getManifest: () => manifestData,
    FEATURE_FLAGS, GEMINI_AI_CONFIG
  };
})();
