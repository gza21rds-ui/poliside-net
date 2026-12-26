/* ======================================
   POLISIDE — Main JavaScript v10
   Clean · Warm · Textured · Ultra-Smooth
   800vh sticky scroll — slow storytelling
   ====================================== */

document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initEcoDropdown();
  initScrollAnimations();
  initNavScrollEffect();
});

function initEcoDropdown() {
  const wraps = document.querySelectorAll('.nav-eco-wrap');
  if (!wraps.length) return;
  wraps.forEach(wrap => {
    const btn = wrap.querySelector('.nav-eco-trigger');
    if (!btn) return;
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const next = !wrap.classList.contains('is-open');
      wraps.forEach(w => w.classList.remove('is-open'));
      wrap.classList.toggle('is-open', next);
      btn.setAttribute('aria-expanded', next ? 'true' : 'false');
    });
  });
  document.addEventListener('click', () => {
    wraps.forEach(w => {
      w.classList.remove('is-open');
      const b = w.querySelector('.nav-eco-trigger');
      if (b) b.setAttribute('aria-expanded', 'false');
    });
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      wraps.forEach(w => {
        w.classList.remove('is-open');
        const b = w.querySelector('.nav-eco-trigger');
        if (b) b.setAttribute('aria-expanded', 'false');
      });
    }
  });
}

/* ===========================================
   Navigation
   =========================================== */
function initNavigation() {
  const hamburger = document.querySelector('.nav__hamburger');
  const mobileMenu = document.getElementById('mobile-menu');
  const navLinks = document.querySelector('.nav__links');
  const overlay = document.querySelector('.nav__overlay');
  
  if (!hamburger || !navLinks) return;

  const setMenuState = (open) => {
    hamburger.classList.toggle('active', open);
    hamburger.setAttribute('aria-expanded', open ? 'true' : 'false');
    navLinks.classList.toggle('open', open);
    if (overlay) overlay.classList.toggle('open', open);
    document.body.style.overflow = open ? 'hidden' : '';
  };

  hamburger.addEventListener('click', () => {
    setMenuState(!navLinks.classList.contains('open'));
  });

  if (overlay) {
    overlay.addEventListener('click', () => setMenuState(false));
  }

  document.querySelectorAll('.nav__link').forEach(link => {
    link.addEventListener('click', () => setMenuState(false));
  });
}

function initNavScrollEffect() {
  const nav = document.querySelector('.nav');
  if (!nav) return;
  window.addEventListener('scroll', () => {
    nav.classList.toggle('scrolled', window.scrollY > 20);
  }, { passive: true });
}

/* ===========================================
   Scroll Animations (IntersectionObserver)
   =========================================== */
function initScrollAnimations() {
  const elements = document.querySelectorAll('.animate-on-scroll:not(.visible)');
  if (!elements.length) return;
  
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });
  
  elements.forEach(el => observer.observe(el));
}



/* ===========================================
   Insight Page Helpers
   =========================================== */
async function fetchStaticArticles() {
  const urls = [
    '/insight/data/articles.json'
  ];
  for (const url of urls) {
    try {
      const response = await fetch(url, { cache: 'no-cache' });
      if (!response.ok) continue;
      const text = await response.text();
      if (!text || text.startsWith('404') || text.startsWith('<')) continue;
      const data = JSON.parse(text);
      if (Array.isArray(data) && data.length > 0) return data;
    } catch (e) {
      // try next url
    }
  }
  return [];
}

async function fetchMicroCMS() {
  const staticArticles = await fetchStaticArticles();
  return staticArticles.sort((a, b) => new Date(b.published_at || 0) - new Date(a.published_at || 0));
}

async function loadArticles(category = 'all') {
  try {
    let articles = await fetchMicroCMS();
    if (category !== 'all') articles = articles.filter(a => a.category === category);
    return articles;
  } catch (err) { console.error('Error loading articles:', err); return []; }
}

async function loadArticleBySlug(slug) {
  try {
    const articles = await fetchMicroCMS();
    return articles.find(a => a.slug === slug) || null;
  } catch (err) { console.error('Error loading article:', err); return null; }
}

async function loadRelatedArticles(currentId, relatedIds) {
  try {
    const articles = await fetchMicroCMS();
    if (relatedIds && relatedIds.length > 0) return articles.filter(a => relatedIds.includes(a.id) && a.id !== currentId);
    return articles.filter(a => a.id !== currentId).sort((a, b) => new Date(b.published_at) - new Date(a.published_at)).slice(0, 3);
  } catch (err) { console.error('Error loading related articles:', err); return []; }
}

function formatDate(dateStr) {
  if (!dateStr) return '';
  return new Date(dateStr).toLocaleDateString('ja-JP', { year: 'numeric', month: 'long', day: 'numeric' });
}

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function renderArticleCard(article) {
  const icons = { '選挙': '🗳️', '議会': '🏛️', '発信': '📢', '考え方': '💡', '政策': '📋' };
  const icon = icons[article.category] || '📄';
  const safeTitle = escapeHtml(article.title || '');
  const safeCategory = escapeHtml(article.category || 'その他');
  const safeLead = article.lead ? escapeHtml(article.lead.substring(0, 80) + '...') : '';
  const safeThumb = article.thumbnail ? escapeHtml(article.thumbnail) : '';
  const rawHref = article.static_url || `/insight/article.html?slug=${encodeURIComponent(article.slug || '')}`;
  const safeHref = escapeHtml(rawHref);
  const imgHtml = safeThumb
    ? `<img src="${safeThumb}" alt="${safeTitle}" loading="lazy" style="width:100%;height:100%;object-fit:cover;">`
    : `<div style="display:flex;align-items:center;justify-content:center;height:100%;font-size:3rem;">${icon}</div>`;
  return `
    <a href="${safeHref}" class="insight-card animate-on-scroll visible" data-category="${safeCategory}">
      <div class="insight-card__img" style="padding:0; overflow:hidden; background: var(--color-bg-alt);">${imgHtml}</div>
      <div class="insight-card__body">
        <span class="insight-card__category">${safeCategory}</span>
        <h3 class="insight-card__title">${safeTitle}</h3>
        <p class="insight-card__lead">${safeLead}</p>
        <span class="insight-card__date">${escapeHtml(formatDate(article.published_at))}</span>
      </div>
    </a>`;
}

function showToast(message, type = 'success') {
  const existing = document.querySelector('.toast');
  if (existing) existing.remove();
  const toast = document.createElement('div');
  toast.className = `toast toast--${type}`;
  toast.textContent = message;
  document.body.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add('show'));
  setTimeout(() => { toast.classList.remove('show'); setTimeout(() => toast.remove(), 400); }, 3000);
}

/* ===========================================
   GA4 Event Tracking & Cross-Domain Attribution
   =========================================== */
(function initGA4Tracking() {
  function getArticleSlug() {
    const match = window.location.pathname.match(/\/insight\/posts\/([^/?#]+?)(?:\.html)?\/?$/);
    if (match) return match[1];
    const params = new URLSearchParams(window.location.search);
    return params.get('slug') || '';
  }

  function detectCtaLocation(link) {
    if (link.dataset && link.dataset.ctaLocation) return link.dataset.ctaLocation;
    if (link.closest('nav')) return 'nav';
    if (link.closest('.hero')) return 'hero';
    if (link.closest('#pricing') || link.classList.contains('pricing-btn')) return 'pricing';
    if (link.closest('#lineup') || link.closest('.lineup-card')) return 'lineup';
    if (link.closest('.floating-btn')) return 'floating';
    if (link.closest('.mid-article-cta')) return 'article_mid_cta';
    if (link.closest('.ecosystem-spotlight')) return 'article_spotlight';
    if (link.closest('.related-articles')) return 'related_article';
    if (link.closest('.article-cta-banner')) return 'article_bottom_cta';
    if (link.closest('.cta-section')) return 'page_bottom_cta';
    if (link.closest('footer')) return 'footer';
    return 'body';
  }

  function ensureEcosystemUtm(link, targetProduct, ctaLocation, articleSlug) {
    const rawHref = link.getAttribute('href');
    if (!rawHref || !rawHref.startsWith('http')) return rawHref || '';
    try {
      const url = new URL(rawHref);
      if (!url.searchParams.has('utm_source')) {
        url.searchParams.set('utm_source', 'poliside');
        url.searchParams.set('utm_medium', articleSlug ? 'article' : 'referral');
        url.searchParams.set('utm_campaign', articleSlug || 'site_nav');
        url.searchParams.set('utm_content', ctaLocation);
        link.setAttribute('href', url.toString());
      }
      return url.toString();
    } catch (e) {
      return rawHref;
    }
  }

  const articleSlug = getArticleSlug();
  const pagePath = window.location.pathname;

  function detectTargetProduct(href) {
    if (href.includes('polistep.jp/start')) return 'polistart';
    if (href.includes('polistep.jp/report')) return 'polireport';
    if (href.includes('polistep.jp')) return 'polistep';
    return 'polidash';
  }

  // Ensure all ecosystem links carry UTM parameters before click (works even for middle-click/copy)
  document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('a[href*="polistep.jp"], a[href*="polidash.jp"]').forEach(function(link) {
      const href = link.getAttribute('href') || '';
      const targetProduct = detectTargetProduct(href);
      const ctaLocation = detectCtaLocation(link);
      ensureEcosystemUtm(link, targetProduct, ctaLocation, articleSlug);
    });
  });

  if (typeof gtag !== 'function') return;

  document.addEventListener('click', function(e) {
    const link = e.target.closest('a');
    if (!link) return;
    const href = link.getAttribute('href') || '';
    const text = (link.textContent || '').trim().replace(/\s+/g, ' ').substring(0, 60);
    const ctaLocation = detectCtaLocation(link);

    // 1. LINE consultation conversion tracking (unified across all pages, avoiding double-fire)
    if (href.includes('lin.ee/')) {
      const inlineAttr = link.getAttribute('onclick') || '';
      if (!inlineAttr.includes('add_line')) {
        gtag('event', 'add_line', {
          event_category: 'conversion',
          event_label: text || href,
          cta_location: ctaLocation,
          article_slug: articleSlug || '(none)',
          page_path: pagePath,
          link_url: href
        });
      }
      gtag('event', 'cta_click', {
        event_category: 'CTA',
        event_label: text || href,
        cta_location: ctaLocation,
        article_slug: articleSlug || '(none)',
        page_path: pagePath,
        link_url: href
      });
      return;
    }

    // 2. Ecosystem outbound clicks (PoliStart / PoliStep / PoliDash / PoliReport)
    if (href.includes('polistep.jp') || href.includes('polidash.jp')) {
      const targetProduct = detectTargetProduct(href);
      const finalHref = ensureEcosystemUtm(link, targetProduct, ctaLocation, articleSlug);
      gtag('event', 'ecosystem_outbound_click', {
        event_category: 'ecosystem',
        target_product: targetProduct,
        cta_location: ctaLocation,
        article_slug: articleSlug || '(none)',
        page_path: pagePath,
        event_label: text || finalHref,
        link_url: finalHref
      });
      return;
    }

    // 3. Related article internal clicks
    if (link.closest('.related-articles')) {
      const targetMatch = href.match(/\/insight\/posts\/([^/?#]+?)(?:\.html)?\/?$/);
      gtag('event', 'related_article_click', {
        event_category: 'Navigation',
        source_slug: articleSlug || '(none)',
        target_slug: targetMatch ? targetMatch[1] : href,
        event_label: text || href,
        link_url: href
      });
      return;
    }

    // 4. General external link clicks
    if (link.hostname && link.hostname !== window.location.hostname && !href.includes('fonts.google') && !href.includes('cdn.jsdelivr')) {
      gtag('event', 'outbound_click', {
        event_category: 'Outbound',
        event_label: text || href,
        cta_location: ctaLocation,
        article_slug: articleSlug || '(none)',
        link_url: href,
        page_location: window.location.href
      });
    }

    // 5. Internal navigation
    if (link.hostname === window.location.hostname || href.startsWith('/') || href.startsWith('./') || href.startsWith('../') || (!href.startsWith('http') && href.endsWith('.html'))) {
      gtag('event', 'internal_navigation', {
        event_category: 'Navigation',
        event_label: text || href,
        cta_location: ctaLocation,
        article_slug: articleSlug || '(none)',
        link_url: href,
        page_location: window.location.href
      });
    }
  });

  // Scroll depth tracking (safe against short pages)
  const scrollMarkers = [25, 50, 75, 90];
  const firedMarkers = new Set();
  window.addEventListener('scroll', function() {
    const scrollable = document.documentElement.scrollHeight - window.innerHeight;
    if (scrollable <= 0) return;
    const scrollPercent = Math.round((window.scrollY / scrollable) * 100);
    scrollMarkers.forEach(function(marker) {
      if (scrollPercent >= marker && !firedMarkers.has(marker)) {
        firedMarkers.add(marker);
        gtag('event', 'scroll_depth', {
          event_category: 'Engagement',
          event_label: marker + '%',
          value: marker,
          article_slug: articleSlug || '(none)',
          page_path: pagePath,
          page_location: window.location.href
        });
      }
    });
  }, { passive: true });

  // Page visibility (time on page)
  const pageStartTime = Date.now();
  document.addEventListener('visibilitychange', function() {
    if (document.visibilityState === 'hidden') {
      const timeOnPage = Math.round((Date.now() - pageStartTime) / 1000);
      gtag('event', 'page_engagement_time', {
        event_category: 'Engagement',
        event_label: pagePath,
        article_slug: articleSlug || '(none)',
        value: timeOnPage
      });
    }
  });
})();

// FAQ Accordion
document.addEventListener('DOMContentLoaded', () => {
  const faqQuestions = document.querySelectorAll('.faq-question');
  faqQuestions.forEach(btn => {
    btn.addEventListener('click', () => {
      const item = btn.closest('.faq-item');
      const isExpanded = item.classList.toggle('active');
      btn.setAttribute('aria-expanded', isExpanded);
    });
  });
});
