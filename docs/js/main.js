/* GraphRAG docs behaviour. No dependencies, works offline. */
(function () {
  'use strict';

  /* ---------- helpers ---------- */
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  /* ---------- mobile sidebar ---------- */
  var side = $('#sidebar'), menuBtn = $('#menuBtn');
  function closeSide() { side.classList.remove('open'); menuBtn.setAttribute('aria-expanded', 'false'); }
  menuBtn.addEventListener('click', function () {
    var open = side.classList.toggle('open');
    menuBtn.setAttribute('aria-expanded', String(open));
  });
  $$('#sidebar a').forEach(function (a) { a.addEventListener('click', closeSide); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeSide(); });

  /* ---------- active section highlight ---------- */
  var links = $$('#sidebar a[href^="#"]');
  var map = {};
  links.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        links.forEach(function (a) { a.classList.remove('active'); a.removeAttribute('aria-current'); });
        var a = map[en.target.id];
        if (a) {
          a.classList.add('active'); a.setAttribute('aria-current', 'true');
          var box = side, top = a.offsetTop;
          if (top < box.scrollTop || top > box.scrollTop + box.clientHeight - 60) box.scrollTop = top - 80;
        }
      });
    }, { rootMargin: '-15% 0px -75% 0px' });
    $$('main section[id]').forEach(function (s) { io.observe(s); });
  }

  /* ---------- back to top ---------- */
  var up = $('#toTop');
  window.addEventListener('scroll', function () { up.classList.toggle('show', window.scrollY > 900); }, { passive: true });
  up.addEventListener('click', function () { window.scrollTo({ top: 0 }); });

  /* ---------- copy buttons ---------- */
  function copyText(text, btn) {
    function done(ok) {
      var old = btn.getAttribute('data-label') || btn.textContent;
      btn.setAttribute('data-label', old);
      btn.textContent = ok ? 'Copied' : 'Press Ctrl/Cmd+C';
      setTimeout(function () { btn.textContent = old; }, 1600);
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { fallback(); });
    } else { fallback(); }
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      var ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      document.body.removeChild(ta); done(ok);
    }
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.copy');
    if (!b) return;
    var wrap = b.closest('.code');
    var pre = wrap && wrap.querySelector('pre');
    if (pre) copyText(pre.textContent, b);
  });

  /* ---------- glossary filter ---------- */
  var gs = $('#glossSearch'), rows = $$('#glossBody tr'), gc = $('#glossCount'), ge = $('#glossEmpty');
  if (gs) {
    var total = rows.length;
    gs.addEventListener('input', function () {
      var q = gs.value.trim().toLowerCase(), n = 0;
      rows.forEach(function (r) {
        var show = !q || r.textContent.toLowerCase().indexOf(q) > -1;
        r.hidden = !show; if (show) n++;
      });
      gc.textContent = n + ' of ' + total + ' terms';
      ge.hidden = n !== 0;
    });
    gc.textContent = total + ' of ' + total + ' terms';
  }

  /* ---------- project code viewer ---------- */
  var data = window.PROJECT_CODE || { backend: [], frontend: [] };
  var tabs = $$('.tab'), fileBox = $('#fileList'), pre = $('#vcodePre'), cap = $('#vcodeName'), msg = $('#vmsg'), codeWrap = $('#vcodeWrap');
  var current = null;

  function show(group, idx) {
    var f = data[group][idx];
    if (!f) return;
    cap.textContent = f.path;
    pre.textContent = f.code; if (window.hl) window.hl(pre, f.path);
    $$('button', fileBox).forEach(function (b, i) { b.setAttribute('aria-current', String(i === idx)); });
  }
  function load(group) {
    current = group;
    tabs.forEach(function (t) { t.setAttribute('aria-selected', String(t.getAttribute('data-group') === group)); });
    fileBox.innerHTML = '';
    var list = data[group] || [];
    if (!list.length) {
      codeWrap.hidden = true; msg.hidden = false;
      msg.innerHTML = '<p><strong>No ' + group + ' code is bundled yet.</strong></p>' +
        '<p>Extract the project zip, then run <code>python3 tools/bundle_code.py /path/to/ai-exploratory-testing-agent</code> from this folder. ' +
        'It rewrites <code>js/code-data.js</code> so every ' + group + ' file appears here.</p>';
      return;
    }
    msg.hidden = true; codeWrap.hidden = false;
    list.forEach(function (f, i) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = f.path;
      b.addEventListener('click', function () { show(group, i); });
      fileBox.appendChild(b);
    });
    show(group, 0);
  }
  tabs.forEach(function (t) { t.addEventListener('click', function () { load(t.getAttribute('data-group')); }); });
  /* arrow-key support between the two tabs */
  tabs.forEach(function (t, i) {
    t.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        var n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
        n.focus(); n.click();
      }
    });
  });
  if (tabs.length) {
    codeWrap.hidden = true; msg.hidden = false;
    msg.innerHTML = '<p>Choose <strong>Backend code</strong> or <strong>Frontend code</strong> above to open the source files.</p>';
  }
})();
