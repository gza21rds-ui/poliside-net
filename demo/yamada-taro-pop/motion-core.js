/* ==========================================================================
   PoliSide — Yamada Taro Motion Prototypes Shared Core JS
   Lightweight 60fps scroll progress controller (--p ∈ [0,1]) +
   interactive Official LINE demo + SNS tabs + Report modal + Tip toggle.
   ========================================================================== */

(function () {
  'use strict';

  var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- 1. Scroll Progress Bar & Sticky Scene Engine ---------- */
  var progressBar = document.getElementById('psProgress');
  var scenes = Array.prototype.slice.call(document.querySelectorAll('[data-scroll-scene]'));
  var ticking = false;

  function clamp01(v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }

  function updateScroll() {
    ticking = false;
    var docH = document.documentElement.scrollHeight - window.innerHeight;
    if (progressBar && docH > 0) {
      progressBar.style.width = clamp01(window.scrollY / docH) * 100 + '%';
    }

    var vh = window.innerHeight;
    scenes.forEach(function (scene) {
      var rect = scene.getBoundingClientRect();
      var total = rect.height - vh;
      var p = 0;
      if (total > 0) {
        p = clamp01(-rect.top / total);
      } else {
        p = rect.top <= 0 ? 1 : 0;
      }

      if (prefersReduced) {
        p = p > 0.2 ? 1 : 0;
      }

      scene.style.setProperty('--p', p.toFixed(4));

      // Allow custom step thresholds via data-steps="3"
      var steps = parseInt(scene.getAttribute('data-steps') || '0', 10);
      if (steps > 0) {
        var idx = Math.min(steps - 1, Math.floor(p * steps));
        if (scene.getAttribute('data-step') !== String(idx)) {
          scene.setAttribute('data-step', String(idx));
        }
      }

      var zoomAt = parseFloat(scene.getAttribute('data-zoom-at') || '0.52');
      scene.classList.toggle('is-zoomed', p >= zoomAt);
      scene.classList.toggle('is-past', rect.bottom <= vh * 0.25);

      // Optional JS callback per scene for smooth multi-stage transforms
      if (typeof window.__onSceneProgress === 'function') {
        window.__onSceneProgress(scene, p);
      }
    });
  }

  function requestTick() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(updateScroll);
    }
  }

  window.addEventListener('scroll', requestTick, { passive: true });
  window.addEventListener('resize', requestTick, { passive: true });
  window.addEventListener('DOMContentLoaded', updateScroll);
  updateScroll();

  /* ---------- 2. Reveal Animations ---------- */
  var reveals = document.querySelectorAll('.reveal');
  if (reveals.length && 'IntersectionObserver' in window && !prefersReduced) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('is-in'); });
  }

  /* ---------- 3. PoliSide Tech Annotation Toggle ---------- */
  var tipToggle = document.getElementById('tipToggle');
  var tipToggleText = document.getElementById('tipToggleText');
  if (tipToggle) {
    tipToggle.addEventListener('click', function () {
      var hidden = document.body.classList.toggle('hide-tips');
      tipToggle.setAttribute('aria-pressed', String(!hidden));
      if (tipToggleText) {
        tipToggleText.textContent = hidden ? '制作メモ: OFF' : '制作メモ: ON';
      }
    });
  }

  /* ---------- 4. Interactive Official LINE Demo ---------- */
  var lineReplies = {
    policy: {
      user: '3つの重点政策を教えてください',
      bot: 'ありがとうございます！\n①子育て負担の軽減とスマホ予約化\n②オンデマンド交通と防災マップ（安心の街）\n③地元のお店・駅前のにぎわいづくり\nの3本柱で進めています。'
    },
    voice: {
      user: '通学路の街灯が暗くて心配です',
      bot: 'ご連絡ありがとうございます！〇〇町付近の現地状況を確認いたします。写真や目印をそのままこのトークに送っていただけると大変助かります。'
    },
    schedule: {
      user: '次の駅頭・座談会はいつですか？',
      bot: '今週の予定（サンプル）：\n・火曜 7:00〜 〇〇駅東口\n・土曜 10:00〜 駅前カフェ座談会\n飛び入り参加も大歓迎です！'
    },
    profile: {
      user: 'プロフィールを教えてください',
      bot: '〇〇市在住・34歳・2児の父。元IT企業のプロジェクトマネージャーとして自治体DXを担当してきました。現場目線でコツコツ改善します。'
    }
  };

  var chatBox = document.getElementById('ytLineChat');
  document.querySelectorAll('[data-line-action]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!chatBox) return;
      var key = btn.getAttribute('data-line-action');
      var payload = lineReplies[key];
      if (!payload) return;

      var u = document.createElement('div');
      u.className = 'yt-bubble yt-bubble--user';
      u.textContent = payload.user;
      chatBox.appendChild(u);
      chatBox.scrollTop = chatBox.scrollHeight;

      window.setTimeout(function () {
        var b = document.createElement('div');
        b.className = 'yt-bubble yt-bubble--bot';
        b.style.whiteSpace = 'pre-line';
        b.textContent = payload.bot;
        chatBox.appendChild(b);
        chatBox.scrollTop = chatBox.scrollHeight;
      }, 280);
    });
  });

  /* ---------- 5. SNS Tabs ---------- */
  document.querySelectorAll('[data-sns-tab]').forEach(function (tab) {
    tab.addEventListener('click', function () {
      var target = tab.getAttribute('data-sns-tab');
      document.querySelectorAll('[data-sns-tab]').forEach(function (t) {
        t.classList.toggle('is-active', t === tab);
      });
      document.querySelectorAll('[data-sns-panel]').forEach(function (p) {
        p.classList.toggle('is-active', p.getAttribute('data-sns-panel') === target);
      });
    });
  });

  /* ---------- 6. Activity Report Modal ---------- */
  var reports = {
    r1: {
      tag: '駅頭活動',
      date: '2026年12月10日',
      title: '朝の〇〇駅東口で128回目のご挨拶。通勤・通学の声をお聞きしました。',
      img: '../yamada-taro/images/activity-station.webp',
      body: '今朝は冷え込みましたが、多くの通勤・通学の方から「駅前の自転車置き場が混みやすい」「バス停の屋根があると助かる」といった具体的なお声をいただきました。いただいたご意見は政策の優先課題として整理し、次のレポートで共有します。'
    },
    r2: {
      tag: '地域座談会',
      date: '2026年12月06日',
      title: '子育て世代8名とカフェ座談会。病児保育と学童の予約の壁を議論。',
      img: '../yamada-taro/images/activity-dialogue.webp',
      body: '週末の午前中に少人数の座談会を開催しました。共働き世帯の方からは「朝7時台の電話予約がつながらない」「書類を紙で出し直すのが大変」といった切実な声が集まりました。他自治体のスマホ予約事例を交えながら現実的な改善案を話し合っています。'
    },
    r3: {
      tag: '街づくり調査',
      date: '2026年12月01日',
      title: '通学路の夜間点検と高齢者向け移動支援のヒアリングを実施。',
      img: '../yamada-taro/images/hero.webp',
      body: '自治会・保護者有志のみなさまと夕暮れ時の通学路を歩き、街灯が暗い交差点や見通しの悪いカーブを写真で記録しました。公式LINEに寄せられる危険箇所の報告とあわせ、優先度順に見える化マップを作成中です。'
    }
  };

  var modal = document.getElementById('ytModal');
  var modalClose = document.getElementById('ytModalClose');
  var modalImg = document.getElementById('ytModalImg');
  var modalMeta = document.getElementById('ytModalMeta');
  var modalTitle = document.getElementById('ytModalTitle');
  var modalBody = document.getElementById('ytModalBody');

  function openReport(id) {
    var source = (window.__ytReports && window.__ytReports[id]) ? window.__ytReports[id] : reports[id];
    var data = source;
    if (!data || !modal) return;
    if (modalImg) { modalImg.src = data.img; modalImg.alt = data.title; }
    if (modalMeta) modalMeta.textContent = data.tag + ' ・ ' + data.date;
    if (modalTitle) modalTitle.textContent = data.title;
    if (modalBody) modalBody.textContent = data.body;
    modal.classList.add('is-open');
    document.body.style.overflow = 'hidden';
  }

  function closeReport() {
    if (!modal) return;
    modal.classList.remove('is-open');
    document.body.style.overflow = '';
  }

  document.querySelectorAll('[data-report-id]').forEach(function (card) {
    card.addEventListener('click', function () {
      openReport(card.getAttribute('data-report-id'));
    });
  });
  if (modalClose) modalClose.addEventListener('click', closeReport);
  if (modal) {
    modal.addEventListener('click', function (e) {
      if (e.target === modal) closeReport();
    });
  }
  window.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeReport();
  });

  /* Expose helper for pattern-specific debug/QA scroll jumps */
  window.__ytUpdateScroll = updateScroll;
})();
