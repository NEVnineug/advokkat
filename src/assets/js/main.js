/* Адвокат Ірина Одинцова — site interactions. No dependencies. */
(function () {
  'use strict';
  var d = document, root = d.documentElement;
  root.classList.add('js');
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cfg = window.SITE_CONFIG || {};

  function $(s, c) { return (c || d).querySelector(s); }
  function $$(s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); }

  /* ---------------------------------------------------------- header state */
  var header = $('.site-header');
  var bar = $('.action-bar');
  function onScroll() {
    var y = window.scrollY || 0;
    if (header) header.classList.toggle('is-scrolled', y > 8);
    if (bar) bar.classList.toggle('is-visible', y > 480);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------------------------------------------------------- desktop nav (mega / dropdown) */
  var openItem = null, closeTimer = null;
  function setOpen(item, open) {
    if (!item) return;
    var btn = $('.nav__link', item);
    item.classList.toggle('is-open', open);
    if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) { if (openItem && openItem !== item) setOpen(openItem, false); openItem = item; }
    else if (openItem === item) openItem = null;
  }
  $$('.nav__item--has-menu').forEach(function (item) {
    var btn = $('.nav__link', item);
    item.addEventListener('mouseenter', function () { if (window.matchMedia('(hover: hover)').matches) { clearTimeout(closeTimer); setOpen(item, true); } });
    item.addEventListener('mouseleave', function () { if (window.matchMedia('(hover: hover)').matches) { closeTimer = setTimeout(function () { setOpen(item, false); }, 160); } });
    btn.addEventListener('click', function (e) { e.preventDefault(); setOpen(item, !item.classList.contains('is-open')); });
    item.addEventListener('focusout', function (e) { if (!item.contains(e.relatedTarget)) setOpen(item, false); });
  });
  d.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && openItem) { var b = $('.nav__link', openItem); setOpen(openItem, false); if (b) b.focus(); }
  });
  d.addEventListener('click', function (e) { if (openItem && !openItem.contains(e.target)) setOpen(openItem, false); });

  /* ---------------------------------------------------------- mobile drawer */
  var drawer = $('#drawer'), lastFocus = null;
  function toggleDrawer(open) {
    if (!drawer) return;
    drawer.classList.toggle('is-open', open);
    drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
    $$('[data-drawer-open]').forEach(function (b) { b.setAttribute('aria-expanded', open ? 'true' : 'false'); });
    d.body.style.overflow = open ? 'hidden' : '';
    if (open) { lastFocus = d.activeElement; setTimeout(function () { var c = $('.drawer__close', drawer); if (c) c.focus(); }, 50); }
    else if (lastFocus) lastFocus.focus();
  }
  $$('[data-drawer-open]').forEach(function (b) { b.addEventListener('click', function () { toggleDrawer(true); }); });
  $$('[data-drawer-close]').forEach(function (b) { b.addEventListener('click', function () { toggleDrawer(false); }); });
  if (drawer) {
    drawer.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') toggleDrawer(false);
      if (e.key === 'Tab') { // focus trap
        var f = $$('a[href], button:not([disabled])', drawer).filter(function (el) { return el.offsetParent !== null; });
        if (!f.length) return;
        if (e.shiftKey && d.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && d.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
      }
    });
    $$('.drawer__group > button', drawer).forEach(function (b) {
      b.addEventListener('click', function () {
        var g = b.parentNode, open = !g.classList.contains('is-open');
        g.classList.toggle('is-open', open); b.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    });
    $$('a', drawer).forEach(function (a) { a.addEventListener('click', function () { if (a.getAttribute('href').charAt(0) !== '#') return; toggleDrawer(false); }); });
  }

  /* ---------------------------------------------------------- consultation dialog */
  var dlg = $('#consult-dialog');
  function openDialog(topic) {
    if (!dlg) return;
    var t = $('[name="topic"]', dlg); if (t) t.value = topic || '';
    var title = $('#consult-dialog-topic', dlg);
    if (title) { title.textContent = topic ? 'Тема: ' + topic : ''; title.hidden = !topic; }
    if (typeof dlg.showModal === 'function') { dlg.showModal(); } else { dlg.setAttribute('open', ''); }
    if (drawer && drawer.classList.contains('is-open')) toggleDrawer(false);
    setTimeout(function () { var i = $('input[name="name"]', dlg); if (i) i.focus(); }, 60);
  }
  $$('[data-consult]').forEach(function (b) {
    b.addEventListener('click', function (e) { if (!dlg) return; e.preventDefault(); openDialog(b.getAttribute('data-consult')); });
  });
  if (dlg) {
    $$('[data-dialog-close]', dlg).forEach(function (b) { b.addEventListener('click', function () { dlg.close ? dlg.close() : dlg.removeAttribute('open'); }); });
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); }); // backdrop click
  }

  /* ---------------------------------------------------------- forms */
  var PHONE_RE = /^[+()\d\s-]{9,20}$/;
  function digits(v) { return (v || '').replace(/\D/g, ''); }
  function validate(form) {
    var ok = true;
    $$('.field', form).forEach(function (f) {
      var input = $('input, textarea', f); if (!input) return;
      var v = input.value.trim(), bad = false;
      if (input.required && !v) bad = true;
      else if (v && input.type === 'tel' && (!PHONE_RE.test(v) || digits(v).length < 9)) bad = true;
      else if (v && input.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) bad = true;
      f.classList.toggle('is-invalid', bad);
      input.setAttribute('aria-invalid', bad ? 'true' : 'false');
      if (bad && ok) { input.focus(); ok = false; }
    });
    return ok;
  }
  function mailtoFallback(data) {
    var body = ['Ім\'я: ' + (data.name || ''), 'Телефон: ' + (data.phone || '')];
    if (data.email) body.push('Email: ' + data.email);
    if (data.topic) body.push('Тема: ' + data.topic);
    if (data.message) body.push('', data.message);
    body.push('', 'Сторінка: ' + location.href);
    return 'mailto:' + (cfg.email || 'info@advokkat.com.ua') + '?subject=' + encodeURIComponent('Запит з сайту: ' + (data.topic || 'консультація')) + '&body=' + encodeURIComponent(body.join('\n'));
  }
  $$('form[data-form]').forEach(function (form) {
    $$('input, textarea', form).forEach(function (i) {
      i.addEventListener('input', function () { var f = i.closest('.field'); if (f && f.classList.contains('is-invalid')) { f.classList.remove('is-invalid'); i.setAttribute('aria-invalid', 'false'); } });
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var status = $('.form__status', form);
      if (status) { status.className = 'form__status'; status.textContent = ''; }
      if (!validate(form)) return;
      var fd = new FormData(form), data = {};
      fd.forEach(function (v, k) { data[k] = typeof v === 'string' ? v.trim() : v; });
      if (data.website) return; // honeypot
      data.page = location.href;
      var btn = $('button[type="submit"]', form);
      if (btn) btn.classList.add('is-loading');
      var endpoint = cfg.formEndpoint || form.getAttribute('action');
      function done() {
        form.reset();
        var wrap = form.parentNode, ok = $('.form-success', wrap);
        if (ok) { form.hidden = true; ok.classList.add('is-visible'); ok.setAttribute('tabindex', '-1'); ok.focus(); }
        if (btn) btn.classList.remove('is-loading');
      }
      function fail() {
        if (btn) btn.classList.remove('is-loading');
        // No server-side handler available (e.g. static preview): hand the request to the mail client.
        var href = mailtoFallback(data);
        if (status) {
          status.className = 'form__status is-error';
          status.innerHTML = 'Не вдалося надіслати запит автоматично. <a href="' + href + '">Надіслати листом</a> або зателефонуйте: <a href="tel:' + (cfg.phoneHref || '+380962340590') + '">' + (cfg.phone || '096 234 05 90') + '</a>.';
        }
      }
      if (!endpoint || location.protocol === 'file:') { fail(); return; }
      var ctrl = window.AbortController ? new AbortController() : null;
      var to = setTimeout(function () { if (ctrl) ctrl.abort(); }, 15000);
      fetch(endpoint, { method: 'POST', body: fd, headers: { 'Accept': 'application/json' }, signal: ctrl ? ctrl.signal : undefined })
        .then(function (r) { clearTimeout(to); if (!r.ok) throw new Error(r.status); return r.json().catch(function () { return { ok: true }; }); })
        .then(function (j) { if (j && j.ok === false) throw new Error('rejected'); done(); })
        .catch(function () { clearTimeout(to); fail(); });
    });
  });
  $$('[data-form-again]').forEach(function (b) {
    b.addEventListener('click', function () { var w = b.closest('.form-wrap'); if (!w) return; $('.form-success', w).classList.remove('is-visible'); var f = $('form', w); f.hidden = false; var i = $('input:not([type=hidden]):not(.form__hp input)', f); if (i) i.focus(); });
  });

  /* ---------------------------------------------------------- reveal on scroll + counters */
  function countUp(el) {
    var end = parseFloat(el.getAttribute('data-count')) || 0, dur = 1600, start = null;
    if (reduceMotion) { el.textContent = end.toLocaleString('uk-UA'); return; }
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / dur, 1), e = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(end * e).toLocaleString('uk-UA');
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        en.target.classList.add('is-in');
        $$('[data-count]', en.target).forEach(countUp);
        if (en.target.hasAttribute('data-count')) countUp(en.target);
        io.unobserve(en.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    $$('.reveal, [data-count-group]').forEach(function (el) { io.observe(el); });
  } else {
    $$('.reveal').forEach(function (el) { el.classList.add('is-in'); });
    $$('[data-count]').forEach(function (el) { el.textContent = el.getAttribute('data-count'); });
  }

  /* ---------------------------------------------------------- TOC scroll spy */
  var tocLinks = $$('.toc a[href^="#"]');
  if (tocLinks.length && 'IntersectionObserver' in window) {
    var map = {};
    tocLinks.forEach(function (a) { map[decodeURIComponent(a.getAttribute('href').slice(1))] = a; });
    var current = null;
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          if (current) current.classList.remove('is-active');
          current = map[en.target.id]; if (current) current.classList.add('is-active');
        }
      });
    }, { rootMargin: '-15% 0px -70% 0px' });
    Object.keys(map).forEach(function (id) { var h = d.getElementById(id); if (h) spy.observe(h); });
  }
  $$('.toc-mobile a').forEach(function (a) { a.addEventListener('click', function () { var det = a.closest('details'); if (det) det.open = false; }); });

  /* ---------------------------------------------------------- expander (long SEO text) */
  $$('[data-expander]').forEach(function (ex) {
    var btn = $('.expander__toggle', ex), body = $('.expander__body', ex);
    if (!btn || !body) return;
    btn.addEventListener('click', function () {
      var open = !ex.classList.contains('is-open');
      if (open) { body.style.maxHeight = body.scrollHeight + 'px'; ex.classList.add('is-open'); setTimeout(function () { body.style.maxHeight = 'none'; }, 650); }
      else { body.style.maxHeight = body.scrollHeight + 'px'; requestAnimationFrame(function () { ex.classList.remove('is-open'); body.style.maxHeight = ''; }); ex.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' }); }
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      $('span', btn).textContent = open ? btn.getAttribute('data-less') : btn.getAttribute('data-more');
    });
  });

  /* ---------------------------------------------------------- articles filter + load more */
  var list = $('[data-posts]');
  if (list) {
    var cards = $$('[data-cat]', list), chips = $$('[data-filter]'), more = $('[data-more-posts]'), PAGE = 12, shown = PAGE, filter = 'all';
    function render() {
      var matched = cards.filter(function (c) { return filter === 'all' || c.getAttribute('data-cat').split(' ').indexOf(filter) > -1; });
      cards.forEach(function (c) { c.hidden = true; });
      matched.slice(0, shown).forEach(function (c) { c.hidden = false; });
      if (more) more.parentNode.hidden = matched.length <= shown;
    }
    chips.forEach(function (ch) {
      ch.addEventListener('click', function () {
        filter = ch.getAttribute('data-filter'); shown = PAGE;
        chips.forEach(function (c) { c.setAttribute('aria-pressed', c === ch ? 'true' : 'false'); });
        render();
        if (history.replaceState) history.replaceState(null, '', filter === 'all' ? location.pathname : '#' + filter);
      });
    });
    if (more) more.addEventListener('click', function () { shown += PAGE; render(); });
    var h = location.hash.slice(1);
    var pre = chips.filter(function (c) { return c.getAttribute('data-filter') === h; })[0];
    if (pre) pre.click(); else render();
  }

  /* ---------------------------------------------------------- map facade */
  $$('[data-map]').forEach(function (m) {
    var btn = $('button', m);
    if (!btn) return;
    btn.addEventListener('click', function () {
      var f = d.createElement('iframe');
      f.src = m.getAttribute('data-map'); f.title = 'Карта: як до нас дістатися'; f.loading = 'lazy'; f.referrerPolicy = 'no-referrer-when-downgrade'; f.allowFullscreen = true;
      m.appendChild(f); btn.parentNode.remove();
    });
  });

  /* ---------------------------------------------------------- open / closed indicator (Mon–Fri 10–19, Kyiv) */
  $$('[data-hours]').forEach(function (el) {
    try {
      var parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Kyiv', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date());
      var o = {}; parts.forEach(function (p) { o[p.type] = p.value; });
      var mins = parseInt(o.hour, 10) * 60 + parseInt(o.minute, 10);
      var open = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'].indexOf(o.weekday) > -1 && mins >= 600 && mins < 1140;
      var dot = $('.dot-live', el), txt = $('[data-hours-text]', el);
      if (dot) dot.classList.toggle('is-closed', !open);
      if (txt) txt.textContent = open ? 'Зараз працюємо · до 19:00' : 'Зараз зачинено · Пн–Пт 10:00–19:00';
    } catch (e) { /* keep static text */ }
  });

  /* ---------------------------------------------------------- year */
  $$('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });
})();
