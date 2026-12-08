/* Theme toggle, sidebar search and syntax highlighting. No dependencies. */
(function () {
  'use strict';
  /* ---------- theme ---------- */
  var root = document.documentElement, KEY = 'graphrag-docs-theme';
  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  var start = saved() || (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  root.setAttribute('data-theme', start);
  document.addEventListener('DOMContentLoaded', function () {
    var b = document.getElementById('themeBtn');
    if (b) b.addEventListener('click', function () {
      var n = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', n);
      try { localStorage.setItem(KEY, n); } catch (e) {}
      b.setAttribute('aria-pressed', String(n === 'dark'));
    });

    /* ---------- sidebar search ---------- */
    var s = document.getElementById('navSearch'), items = [].slice.call(document.querySelectorAll('#sidebar li')), none = document.getElementById('navNone');
    var texts = items.map(function (li) { return li.textContent.toLowerCase(); });
    var heads = [].slice.call(document.querySelectorAll('main h2, main h3')).map(function (h) { return { el: h, t: h.textContent.toLowerCase() }; });
    if (s) s.addEventListener('input', function () {
      var q = s.value.trim().toLowerCase(), n = 0;
      items.forEach(function (li, i) {
        var sec = document.getElementById(li.querySelector('a').getAttribute('href').slice(1));
        var inBody = q && sec && sec.textContent.toLowerCase().indexOf(q) > -1;
        var show = !q || texts[i].indexOf(q) > -1 || inBody;
        li.hidden = !show; if (show) n++;
      });
      none.hidden = n !== 0;
    });

    /* ---------- highlight static blocks ---------- */
    [].slice.call(document.querySelectorAll('pre code[data-lang]')).forEach(function (c) { window.hl(c, c.getAttribute('data-lang')); });
  });

  /* ---------- tiny highlighter ---------- */
  var KW = {
    python: 'def class return if elif else for while in not and or import from as with try except finally raise yield lambda None True False async await pass break continue is global',
    js: 'function const let var return if else for while new class import export from async await try catch finally throw typeof null true false this switch case break continue default of in',
    bash: 'cd source docker pip python python3 uvicorn pytest ollama mkdir export echo deactivate cp mv rm cat if then fi for do done',
    cypher: 'MATCH MERGE CREATE RETURN WHERE WITH SET DELETE DETACH OPTIONAL UNWIND ORDER BY LIMIT AS ON CALL YIELD CONSTRAINT INDEX FOR REQUIRE IS UNIQUE IF NOT EXISTS AND OR IN',
    css: '', html: '', json: 'true false null', yaml: 'true false null'
  };
  function norm(l) {
    l = (l || '').toLowerCase();
    var ext = l.split('.').pop();
    var m = { py: 'python', js: 'js', css: 'css', html: 'html', json: 'json', sh: 'bash', yml: 'yaml', yaml: 'yaml', cypher: 'cypher', cql: 'cypher', txt: 'plain', md: 'plain', example: 'bash', env: 'bash' };
    return m[ext] || (KW[l] !== undefined ? l : 'plain');
  }
  function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  window.hl = function (el, lang) {
    var L = norm(lang), text = el.textContent;
    if (L === 'plain' || text.length > 60000) return;
    var com = (L === 'python' || L === 'bash' || L === 'yaml') ? '#[^\\n]*' : L === 'html' ? '<!--[\\s\\S]*?-->' : '\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/';
    var str = '"(?:\\\\.|[^"\\\\\\n])*"|\'(?:\\\\.|[^\'\\\\\\n])*\'' + (L === 'js' ? '|`(?:\\\\.|[^`\\\\])*`' : '');
    var kws = KW[L] ? '\\b(?:' + KW[L].split(' ').join('|') + ')\\b' : '(?!)';
    var re = new RegExp('(' + com + ')|(' + str + ')|(' + kws + ')|(\\b\\d+(?:\\.\\d+)?\\b)', 'g');
    var out = '', last = 0, m;
    while ((m = re.exec(text))) {
      out += esc(text.slice(last, m.index));
      var cls = m[1] ? 'tk-c' : m[2] ? 'tk-s' : m[3] ? 'tk-k' : 'tk-n';
      out += '<span class="' + cls + '">' + esc(m[0]) + '</span>';
      last = re.lastIndex;
      if (m[0].length === 0) re.lastIndex++;
    }
    el.innerHTML = out + esc(text.slice(last));
  };
})();
