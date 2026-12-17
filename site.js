/* Plaster Studio — page interactions. No external dependencies. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  const toastEl = $('#toast');
  let toastTimer = 0;

  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 1800);
  }

  /* Reveal on scroll */
  const revealEls = $$('.reveal');
  if ('IntersectionObserver' in window) {
    const revealIO = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          revealIO.unobserve(entry.target);
        }
      }
    }, { threshold: 0.01, rootMargin: '0px 0px -6% 0px' });
    revealEls.forEach((el) => revealIO.observe(el));
  } else {
    revealEls.forEach((el) => el.classList.add('in'));
  }

  /* Nav scrollspy */
  const navLinks = $$('.nav-links a');
  const spySections = navLinks.map((a) => $(a.getAttribute('href'))).filter(Boolean);
  if (spySections.length) {
    let spyFrame = 0;
    const updateSpy = () => {
      spyFrame = 0;
      const y = window.scrollY + Math.min(window.innerHeight * 0.34, 360);
      let current = null;
      for (const sec of spySections) {
        const top = sec.getBoundingClientRect().top + window.scrollY;
        if (top <= y && top + sec.offsetHeight > y) { current = '#' + sec.id; break; }
      }
      navLinks.forEach((a) => {
        const on = a.getAttribute('href') === current;
        a.classList.toggle('is-active', on);
        if (on) a.setAttribute('aria-current', 'location');
        else a.removeAttribute('aria-current');
      });
    };
    const onScroll = () => { if (!spyFrame) spyFrame = requestAnimationFrame(updateSpy); };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    updateSpy();
  }

  /* Hero pointer tilt (subtle, fine pointers only) */
  const stage = $('#heroStage');
  if (stage) {
    let frame = 0, tx = 0, ty = 0;
    const applyTilt = () => {
      frame = 0;
      stage.style.setProperty('--rx', tx.toFixed(2) + 'deg');
      stage.style.setProperty('--ry', ty.toFixed(2) + 'deg');
    };
    const resetTilt = () => {
      tx = 0; ty = 0;
      if (frame) { cancelAnimationFrame(frame); frame = 0; }
      stage.style.setProperty('--rx', '0deg');
      stage.style.setProperty('--ry', '0deg');
    };
    stage.addEventListener('pointermove', (e) => {
      if (reduceMotion.matches || !finePointer.matches) return;
      const r = stage.getBoundingClientRect();
      const nx = Math.max(-0.5, Math.min(0.5, (e.clientX - r.left) / r.width - 0.5));
      const ny = Math.max(-0.5, Math.min(0.5, (e.clientY - r.top) / r.height - 0.5));
      tx = -ny * 4.4;
      ty = nx * 5.2;
      if (!frame) frame = requestAnimationFrame(applyTilt);
    });
    stage.addEventListener('pointerleave', resetTilt);
    stage.addEventListener('pointercancel', resetTilt);
    if (reduceMotion.addEventListener) reduceMotion.addEventListener('change', () => { if (reduceMotion.matches) resetTilt(); });
  }

  /* Gallery category filter */
  const filterBtns = $$('[data-filter]');
  const assetCards = $$('.asset-card');
  const filterStatus = $('#filterStatus');
  if (filterBtns.length) {
    filterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const f = btn.dataset.filter;
        filterBtns.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        let shown = 0;
        assetCards.forEach((card) => {
          const show = f === 'all' || card.dataset.cat === f;
          card.hidden = !show;
          card.classList.remove('filter-in');
          if (show) {
            shown += 1;
            requestAnimationFrame(() => card.classList.add('filter-in'));
            setTimeout(() => card.classList.remove('filter-in'), 560);
          }
        });
        if (filterStatus) filterStatus.textContent = '显示 ' + shown + ' 件资产';
      });
    });
  }

  /* Lazy-load the 3D studio runtime when it is about to enter the viewport */
  let studioPromise = null;
  function loadClassic(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = () => reject(new Error('无法加载 ' + src));
      document.body.appendChild(s);
    });
  }
  function ensureStudio() {
    if (studioPromise) return studioPromise;
    studioPromise = (async () => {
      if (window.PREVIEW) return window.PREVIEW;
      try {
        if (!window.PACK) await loadClassic('pack-meta.js');
        if (!window.GLB || !window.GLB.q) await loadClassic('models-q.js');
        await import(new URL('app.js', document.baseURI).href);
        if (window.PREVIEW && window.PREVIEW.ready) {
          const info = await window.PREVIEW.ready.catch(() => null);
          if (!info) {
            const msg = $('#pvMsg');
            if (msg) msg.textContent = '预览台需要 WebGL；可换用支持 WebGL 的浏览器，或直接从仓库下载 GLB。';
          }
        }
      } catch (err) {
        const msg = $('#pvMsg');
        if (msg) msg.textContent = '3D 预览加载失败；仍可在「嵌入代码」或仓库里使用 GLB 文件。';
        const hover = $('#pvHover');
        if (hover) hover.textContent = '预览暂不可用';
        throw err;
      }
      return window.PREVIEW;
    })();
    return studioPromise;
  }
  const studioSection = $('#studio');
  if (studioSection) {
    if ('IntersectionObserver' in window) {
      const studioIO = new IntersectionObserver((entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          studioIO.disconnect();
          ensureStudio().catch(() => {});
        }
      }, { rootMargin: '900px 0px' });
      studioIO.observe(studioSection);
    }
    studioSection.addEventListener('pointerdown', () => ensureStudio().catch(() => {}), { passive: true });
    studioSection.addEventListener('focusin', () => ensureStudio().catch(() => {}));
  }

  /* Open an asset in the studio from the hero / gallery */
  async function openInStudio(key) {
    const target = $('#studio');
    if (target) {
      const top = target.getBoundingClientRect().top + window.scrollY - 60;
      window.scrollTo({ top, behavior: reduceMotion.matches ? 'auto' : 'smooth' });
    }
    try {
      const preview = await ensureStudio();
      if (preview && preview.load) {
        await preview.load(key);
        const heading = $('#studio-title');
        if (heading) heading.focus({ preventScroll: true });
      }
    } catch (err) {
    }
  }
  $$('[data-gallery-asset]').forEach((el) => {
    el.addEventListener('click', () => openInStudio(el.dataset.galleryAsset));
  });

  /* Copy snippet */
  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (err) {
      try {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
        document.body.appendChild(ta);
        ta.select();
        const ok = document.execCommand('copy');
        ta.remove();
        return ok;
      } catch (e2) {
        return false;
      }
    }
  }
  const copySnippet = $('#copySnippet');
  const snippet = $('#snippet');
  if (copySnippet && snippet) {
    let timer = 0;
    copySnippet.addEventListener('click', async () => {
      const label = copySnippet.textContent;
      const ok = await copyText(snippet.textContent.trim());
      copySnippet.textContent = ok ? '已复制' : '复制失败';
      toast(ok ? '嵌入代码已复制' : '复制失败，请手动选择代码');
      clearTimeout(timer);
      timer = setTimeout(() => { copySnippet.textContent = label; }, 1700);
    });
  }
})();
