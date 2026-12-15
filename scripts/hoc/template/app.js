(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return ESC[c]; }); }
  function norm(s) {
    return String(s).replace(/[đĐ]/g, 'd').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  }
  function fatal(msg) {
    $('#main').innerHTML = '<p class="fatal">' + esc(msg) + '</p>';
  }

  var D;
  try {
    D = JSON.parse($('#data').textContent);
  } catch (e) {
    fatal('Không đọc được dữ liệu nhúng của trang (' + e.message + '). Hãy dựng lại trang bằng build.py.');
    return;
  }
  var lessons = (D.lessons || []).slice().sort(function (a, b) { return (a.order || 0) - (b.order || 0); });
  var cites = D.citations || {};
  var lib = D.library || {};
  var search = D.search || [];
  var cfg = D.config || {};
  var MD = lib.md || [];

  /* ---------- tiến độ (localStorage; có thể tắt) ---------- */
  var KEY = 'hoc.tiendo.v1', OFF = 'hoc.tiendo.tat';
  var prog = { read: {}, open: {} };
  var saveOn = true;
  try {
    saveOn = localStorage.getItem(OFF) !== '1';
    var raw = saveOn ? localStorage.getItem(KEY) : null;
    if (raw) { var p = JSON.parse(raw); prog.read = p.read || {}; prog.open = p.open || {}; }
  } catch (e) { /* localStorage bị chặn: tiến độ chỉ giữ trong phiên */ }
  function saveProg() {
    if (!saveOn) return;
    try { localStorage.setItem(KEY, JSON.stringify(prog)); } catch (e) { /* bỏ qua: hết dung lượng/bị chặn */ }
  }
  function setSave(on) {
    saveOn = on;
    try {
      if (on) { localStorage.removeItem(OFF); saveProg(); }
      else { localStorage.setItem(OFF, '1'); localStorage.removeItem(KEY); }
    } catch (e) { /* bỏ qua */ }
  }

  /* ---------- tiện ích ---------- */
  function lessonBy(ma) { for (var i = 0; i < lessons.length; i++) if (lessons[i].ma === ma) return lessons[i]; return null; }
  function mdBy(path) { for (var i = 0; i < MD.length; i++) if (MD[i].path === path) return MD[i]; return null; }
  function closeDrawers() { document.body.classList.remove('nav-open', 'panel-open'); }
  function codeLines(text, l1, hl, on) {
    var lines = String(text).split('\n'), out = '';
    for (var i = 0; i < lines.length; i++) {
      var n = (l1 || 1) + i, cls = 'l' + (on && on(n) ? ' on' : '');
      var t = esc(lines[i]);
      if (hl) { var h = esc(hl); if (h && t.indexOf(h) >= 0) t = t.split(h).join('<mark>' + h + '</mark>'); }
      out += '<span class="' + cls + '" data-n="' + n + '"><b>' + n + '</b>' + (t || ' ') + '</span>';
    }
    return out;
  }
  function errBox(path, what) {
    return '<span class="err">' + esc(what) + ' Đường dẫn file gốc: <code>' + esc(path || '(không rõ)') + '</code></span>';
  }

  /* ---------- menu trái ---------- */
  function renderNav(cur) {
    var done = 0, h = '<h2>Bài học</h2>';
    lessons.forEach(function (L) {
      var r = !!prog.read[L.ma]; if (r) done++;
      h += '<a class="item' + (cur === 'b/' + L.ma ? ' on' : '') + '" href="#/b/' + encodeURIComponent(L.ma) + '"><span class="tick">' + (r ? '✓' : '') + '</span><span>' + esc(L.ma) + ' · ' + esc(L.title) + '</span></a>';
    });
    if (!lessons.length) h += '<p class="hint">Chưa có bài nào.</p>';
    h += '<h2>Tra cứu</h2><a class="item' + (cur.indexOf('lib') === 0 ? ' on' : '') + '" href="#/lib"><span class="tick"></span><span>Thư viện tài liệu</span></a>';
    var pct = lessons.length ? Math.round(done * 100 / lessons.length) : 0;
    h += '<div class="prog">Đã đọc ' + done + '/' + lessons.length + '<div class="bar"><i style="width:' + pct + '%"></i></div>' +
      '<label><input type="checkbox" id="chk-save"' + (saveOn ? ' checked' : '') + '> Lưu tiến độ trên máy này</label></div>';
    $('#nav').innerHTML = h;
  }

  /* ---------- các màn hình ---------- */
  function viewHome() {
    var h = '<h1>' + esc(cfg.ten || 'Cổng học tập bảo vệ') + '</h1>';
    var meta = [];
    if (cfg.nhom) meta.push('Nhóm: ' + esc(cfg.nhom));
    if (cfg.ngay_bao_ve) meta.push('Ngày bảo vệ: ' + esc(cfg.ngay_bao_ve));
    if (D.commit) meta.push('Dựng từ commit ' + esc(String(D.commit).slice(0, 10)));
    if (meta.length) h += '<p class="muted">' + meta.join(' · ') + '</p>';
    if (!lessons.length) return h + '<div class="empty">Chưa có bài học nào trong dữ liệu. Chạy lại <code>build.py</code> sau khi thêm bài vào thư mục content.</div>';
    h += '<p>Chọn một bài ở menu bên trái (hoặc bấm ☰ trên điện thoại). Bấm vào ô trích dẫn trong bài để xem nguyên văn nguồn ở panel bên phải.</p><ul class="cards">';
    lessons.forEach(function (L) {
      h += '<li><a class="card" href="#/b/' + encodeURIComponent(L.ma) + '"><b>' + (prog.read[L.ma] ? '✓ ' : '') + esc(L.ma) + '</b> · ' + esc(L.title) + '</a></li>';
    });
    return h + '</ul>';
  }

  function viewLesson(L) {
    var h = '<article class="lesson" data-ma="' + esc(L.ma) + '"><p class="muted">' + esc(L.ma) + '</p><h1>' + esc(L.title) + '</h1>';
    if (L.toc && L.toc.length) {
      h += '<nav class="toc" aria-label="Trong bài"><b>Trong bài: </b>';
      L.toc.forEach(function (t) { h += '<a href="#/b/' + encodeURIComponent(L.ma) + '/' + encodeURIComponent(t.id) + '">' + esc(t.text) + '</a>'; });
      h += '</nav>';
    }
    h += L.html || '<div class="empty">Bài này chưa có nội dung.</div>';
    var r = !!prog.read[L.ma], i = lessons.indexOf(L);
    h += '<div class="foot"><button type="button" class="btn ' + (r ? 'done' : 'pri') + '" id="btn-read">' + (r ? '✓ Đã đọc (bấm để bỏ)' : 'Đánh dấu đã đọc') + '</button>';
    if (i > 0) h += '<a class="btn" style="display:inline-flex;align-items:center;text-decoration:none" href="#/b/' + encodeURIComponent(lessons[i - 1].ma) + '">← ' + esc(lessons[i - 1].ma) + '</a>';
    if (i < lessons.length - 1) h += '<a class="btn" style="display:inline-flex;align-items:center;text-decoration:none" href="#/b/' + encodeURIComponent(lessons[i + 1].ma) + '">' + esc(lessons[i + 1].ma) + ' →</a>';
    return h + '</div></article>';
  }

  function viewLib(path) {
    if (path) {
      var d = mdBy(path);
      if (!d) return '<p><a href="#/lib">← Thư viện</a></p><div class="err">Không có tài liệu này trong thư viện. Đường dẫn: <code>' + esc(path) + '</code></div>';
      return '<article class="lesson doc"><p><a href="#/lib">← Thư viện</a> · <span class="muted">' + esc(d.path) + '</span></p><h1>' + esc(d.title || d.path) + '</h1>' + (d.html || '<div class="empty">Tài liệu rỗng.</div>') + '</article>';
    }
    function group(title, items, render) {
      if (!items || !items.length) return '<h2>' + title + '</h2><div class="empty">Không có mục nào.</div>';
      return '<h2>' + title + ' (' + items.length + ')</h2>' + items.map(render).join('');
    }
    var h = '<h1>Thư viện tài liệu</h1><div class="lesson">';
    h += group('Tài liệu md (mở ngay trong trang)', MD, function (d) {
      return '<a class="res" href="#/lib/' + encodeURIComponent(d.path) + '"><span>' + esc(d.title || d.path) + '</span><small>' + esc(d.path) + '</small></a>';
    });
    h += group('PDF (mở ở tab mới của Chrome)', lib.pdf, function (d) {
      return '<a class="res" target="_blank" rel="noopener" href="' + esc(d.asset || d.href || d.path) + '"><span>' + esc(d.title || d.path) + '</span><small>' + esc(d.path) + '</small></a>';
    });
    h += group('Sơ đồ (bấm để phóng to)', lib.img, function (d) {
      return '<a class="res" href="#" data-lb="' + esc(d.asset || d.href || d.path) + '" data-path="' + esc(d.path) + '" data-cap="' + esc(d.title || d.path) + '"><span>' + esc(d.title || d.path) + '</span><small>' + esc(d.path) + '</small></a>';
    });
    h += group('Word (tải về, mở bằng Word)', lib.docx, function (d) {
      return '<a class="res" download href="' + esc(d.asset || d.href || d.path) + '"><span>' + esc(d.title || d.path) + '</span><small>' + esc(d.path) + '</small></a>';
    });
    return h + '</div>';
  }

  function viewSearch(q) {
    var t0 = performance.now(), terms = norm(q).split(/\s+/).filter(Boolean), res = [];
    for (var i = 0; i < search.length && res.length < 60; i++) {
      var s = search[i], ok = true;
      for (var j = 0; j < terms.length; j++) if (s.text_norm.indexOf(terms[j]) < 0) { ok = false; break; }
      if (ok) res.push(s);
    }
    var ms = Math.round(performance.now() - t0);
    var h = '<h1>Kết quả tìm “' + esc(q) + '”</h1>';
    if (!res.length) {
      return h + '<div class="empty"><b>Không tìm thấy</b> kết quả nào.<br>Thử: gõ ít từ hơn, bỏ bớt từ khoá, hoặc dùng từ đồng nghĩa (ví dụ “hạ bậc” thay vì “giảm điểm”). Tìm không phân biệt hoa thường và dấu.</div>';
    }
    h += '<p class="muted">' + res.length + (res.length >= 60 ? '+' : '') + ' kết quả · ' + ms + ' ms</p><div class="lesson">';
    res.forEach(function (s) {
      var L = lessonBy(s.lesson);
      h += '<a class="res" href="#/b/' + encodeURIComponent(s.lesson) + (s.anchor ? '/' + encodeURIComponent(s.anchor) : '') + '"><small>' + esc(L ? L.ma + ' · ' + L.title : s.lesson) + '</small><span>' + esc(s.snippet) + '</span></a>';
    });
    return h + '</div>';
  }

  /* ---------- khối đọc code đời thường ---------- */
  function renderDoccode(el) {
    var c = cites[el.getAttribute('data-cite')];
    if (!c || c.kind !== 'doccode') { el.innerHTML = errBox(el.getAttribute('data-cite'), 'Thiếu dữ liệu khối đọc code.'); return; }
    var h = '<div class="dc-h"><b>Đọc code đời thường</b><code>' + esc(c.path) + ':' + c.l1 + '-' + c.l2 + '</code>';
    if (c.href_rel) h += '<a href="' + esc(c.href_rel) + '" target="_blank" rel="noopener">Mở file gốc</a>';
    if (c.href_gh) h += '<a href="' + esc(c.href_gh) + '" target="_blank" rel="noopener">GitHub</a>';
    h += '</div><p class="hint">Cuộn xuống: mỗi cụm dòng có lời giải thích bằng tiếng thường. Không cần đọc hiểu code vẫn nắm được ý.</p>';
    h += '<div class="dc-code" tabindex="0" aria-label="Đoạn code đầy đủ">' + codeLines(c.text, c.l1) + '</div>';
    var lines = String(c.text).split('\n');
    (c.groups || []).forEach(function (g, k) {
      var part = lines.slice(g.l1 - c.l1, g.l2 - c.l1 + 1).join('\n');
      h += '<div class="dc-g" data-g="' + k + '"><button type="button" class="btn" data-hl="' + k + '">Cụm ' + (k + 1) + ' · dòng ' + g.l1 + (g.l2 !== g.l1 ? '–' + g.l2 : '') + ' (bấm để tô sáng ở đoạn trên)</button>' +
        '<div class="code" tabindex="0">' + codeLines(part, g.l1) + '</div>' +
        '<div class="dc-row dc-what"><b>Nó làm gì</b>' + esc(g.what) + '</div>' +
        '<div class="dc-row dc-why"><b>Vì sao</b>' + esc(g.why) + '</div>' +
        '<div class="dc-row dc-ex"><b>Ví dụ vào – ra</b>' + esc(g.example) + '</div></div>';
    });
    el.innerHTML = h;
  }

  /* ---------- panel trích dẫn ---------- */
  var openId = null;
  function panelEmpty() {
    $('#panel').innerHTML = '<div class="panel-h"><h2>Trích dẫn</h2><button class="btn" type="button" data-close-panel aria-label="Đóng panel">✕</button></div><div class="empty" style="margin-top:12px">Bấm một ô trích dẫn trong bài (ví dụ <a class="cite" href="#" data-noop>file:dòng</a>) để xem nguyên văn nguồn, số dòng và liên kết mở file gốc ở đây.</div>';
  }
  function openCite(id) {
    var c = cites[id], h;
    openId = id;
    document.body.classList.remove('no-panel');
    document.body.classList.add('panel-open');
    $$('a.cite.on').forEach(function (a) { a.classList.remove('on'); });
    $$('a.cite').forEach(function (a) { if (a.getAttribute('data-cite') === id) a.classList.add('on'); });
    h = '<div class="panel-h"><h2>Trích dẫn</h2><button class="btn" type="button" data-close-panel aria-label="Đóng panel">✕</button></div>';
    if (!c) {
      $('#panel').innerHTML = h + '<div class="err" style="margin-top:12px">Không tìm thấy dữ liệu của trích dẫn “' + esc(id) + '”. Hãy dựng lại trang.</div>';
      return;
    }
    var pg = c.page || c.l1;
    if (c.kind === 'pdf') {
      h += '<p><b>' + esc(c.path) + '</b><br><span class="muted">trang ' + esc(pg) + '</span></p>';
      if (c.q) h += '<p class="muted">Câu trích: “' + esc(c.q) + '”</p>';
      h += c.page_img ? '<div class="pg"><img alt="Trang ' + esc(pg) + ' của ' + esc(c.path) + '" src="' + esc(c.page_img) + '" data-path="' + esc(c.path) + '" data-lb="' + esc(c.page_img) + '" data-cap="' + esc(c.path) + ' trang ' + esc(pg) + '"></div>' : '<div class="empty">Không có ảnh trang dự phòng.</div>';
      var u = c.href_rel || c.path; if (u.indexOf('#page=') < 0) u += '#page=' + pg;
      h += '<div class="acts"><a class="btn pri" href="' + esc(u) + '" target="_blank" rel="noopener">Mở PDF đúng trang ' + esc(pg) + '</a></div>' +
        '<p class="hint">Nếu Chrome không mở được: tự mở file <code>' + esc(c.path) + '</code> rồi tới trang ' + esc(pg) + '.</p>';
    } else {
      h += '<p><b>' + esc(c.path) + '</b><br><span class="muted">dòng ' + c.l1 + (c.l2 !== c.l1 ? '–' + c.l2 : '') + '</span></p>';
      h += '<div class="code" tabindex="0" aria-label="Nguyên văn đoạn trích">' + codeLines(c.text || '', c.l1, c.hl) + '</div>';
      h += '<div class="acts">' + (c.href_rel ? '<a class="btn pri" href="' + esc(c.href_rel) + '" target="_blank" rel="noopener">Mở file gốc</a>' : '') +
        (c.href_gh ? '<a class="btn" href="' + esc(c.href_gh) + '" target="_blank" rel="noopener">GitHub</a><button type="button" class="btn" data-copy="' + esc(c.href_gh) + '">Sao chép permalink</button>' : '') + '</div>';
      if (c.href_gh) h += '<p class="perm">Permalink: ' + esc(c.href_gh) + '</p>';
      h += '<p class="hint">“Mở file gốc” dùng đường dẫn tương đối: chỉ mở được khi trang còn nằm trong thư mục dự án. Nguyên văn ở trên luôn xem được.</p>';
    }
    $('#panel').innerHTML = h;
    $('#panel').scrollTop = 0;
  }

  /* ---------- định tuyến ---------- */
  var current = '';
  function scrollToAnchor(a) {
    var el = a && document.getElementById(a);
    if (el) { el.scrollIntoView(); } else { $('#main').scrollTop = 0; window.scrollTo(0, 0); }
  }
  function route() {
    var parts = location.hash.replace(/^#\/?/, '').split('/').map(function (s) { try { return decodeURIComponent(s); } catch (e) { return s; } });
    var main = $('#main'), anchor = null;
    closeDrawers();
    if (parts[0] === 'b' && parts[1]) {
      var L = lessonBy(parts[1]); anchor = parts[2] || null;
      current = 'b/' + parts[1];
      if (!L) { main.innerHTML = '<div class="err">Không có bài “' + esc(parts[1]) + '”. <a href="#/">Về trang chủ</a></div>'; }
      else { main.innerHTML = viewLesson(L); afterLesson(L); }
    } else if (parts[0] === 'lib') {
      current = 'lib';
      var path = parts[1] || '';
      anchor = parts[2] || null;
      main.innerHTML = viewLib(path || null);
      if (path) afterLesson(null);
    } else {
      current = '';
      main.innerHTML = viewHome();
    }
    renderNav(current);
    scrollToAnchor(anchor);
  }
  function afterLesson(L) {
    var root = $('#main');
    $$('table', root).forEach(function (t) {
      var w = document.createElement('div'); w.className = 'tbl';
      t.parentNode.insertBefore(w, t); w.appendChild(t);
    });
    $$('.doccode[data-cite]', root).forEach(renderDoccode);
    $$('a[data-doc]', root).forEach(function (a) {
      var an = a.getAttribute('data-anchor');
      a.setAttribute('href', '#/lib/' + encodeURIComponent(a.getAttribute('data-doc')) + (an ? '/' + encodeURIComponent(an) : ''));
    });
    if (L) $$('details', root).forEach(function (d, i) {
      d.setAttribute('data-k', L.ma + ':' + i);
      if (prog.open[L.ma + ':' + i]) d.open = true;
    });
  }

  /* ---------- sự kiện ---------- */
  function showQuery() {
    var q = $('#q').value.trim();
    if (!q) { route(); return; }
    closeDrawers();
    $('#main').innerHTML = viewSearch(q);
    $('#main').scrollTop = 0; window.scrollTo(0, 0);
  }
  $('#q').addEventListener('input', showQuery);
  $('#q').addEventListener('keydown', function (e) { if (e.key === 'Escape') { this.value = ''; showQuery(); } });
  window.addEventListener('hashchange', function () { $('#q').value = ''; route(); });

  var lb = $('#lb'), lbBox = $('.lb-box');
  function openLb(src, cap, path) {
    var img = $('#lb-img');
    lbBox.classList.remove('full');
    img.onerror = function () { lbBox.innerHTML = errBox(path || src, 'Không tải được ảnh.'); };
    img.src = src; img.alt = cap || '';
    $('#lb-cap').textContent = cap || '';
    lb.hidden = false;
    $('#lb-close').focus();
  }
  function closeLb() {
    lb.hidden = true;
    if (!$('#lb-img', lb)) lbBox.innerHTML = '<img id="lb-img" alt="">';
  }

  document.addEventListener('click', function (e) {
    var t = e.target, el;
    if (t.closest('#lb-close')) { closeLb(); return; }
    if (t.closest('#lb-img')) { lbBox.classList.toggle('full'); return; }
    if (t === lb || t === lbBox) { closeLb(); return; }
    if ((el = t.closest('[data-noop]'))) { e.preventDefault(); return; }
    if ((el = t.closest('a.cite[data-cite]'))) { e.preventDefault(); openCite(el.getAttribute('data-cite')); return; }
    if ((el = t.closest('[data-lb]'))) { e.preventDefault(); openLb(el.getAttribute('data-lb'), el.getAttribute('data-cap'), el.getAttribute('data-path')); return; }
    if ((el = t.closest('.lesson img'))) { e.preventDefault(); openLb(el.currentSrc || el.src, el.alt || (el.parentNode.querySelector('figcaption') || {}).textContent, el.getAttribute('data-path')); return; }
    if ((el = t.closest('[data-hl]'))) {
      var box = el.closest('.doccode'), c = cites[box.getAttribute('data-cite')], g = c.groups[+el.getAttribute('data-hl')];
      var first = null;
      $$('.dc-code .l', box).forEach(function (s) {
        var n = +s.getAttribute('data-n'), on = n >= g.l1 && n <= g.l2;
        s.classList.toggle('on', on);
        if (on && !first) first = s;
      });
      if (first) { var wrap = first.parentNode; wrap.scrollTop = first.offsetTop - wrap.offsetTop - 8; wrap.scrollIntoView({ block: 'nearest' }); }
      return;
    }
    if ((el = t.closest('[data-copy]'))) {
      var url = el.getAttribute('data-copy');
      var done = function () { el.textContent = 'Đã sao chép'; };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, function () { el.textContent = 'Không sao chép được: chọn dòng Permalink bên dưới'; });
      else el.textContent = 'Không sao chép được: chọn dòng Permalink bên dưới';
      return;
    }
    if (t.closest('[data-close-panel]')) { document.body.classList.add('no-panel'); document.body.classList.remove('panel-open'); return; }
    if (t.closest('#btn-nav')) { document.body.classList.toggle('nav-open'); document.body.classList.remove('panel-open'); return; }
    if (t.closest('#btn-panel')) {
      var mobile = window.matchMedia('(max-width:900px)').matches;
      if (mobile) { document.body.classList.toggle('panel-open'); document.body.classList.remove('nav-open'); }
      else document.body.classList.toggle('no-panel');
      return;
    }
    if (t.closest('#backdrop')) { closeDrawers(); return; }
    if (t.closest('#btn-read')) {
      var ma = $('.lesson[data-ma]').getAttribute('data-ma');
      if (prog.read[ma]) delete prog.read[ma]; else prog.read[ma] = 1;
      saveProg();
      var L = lessonBy(ma), keep = $('#main').scrollTop, kw = window.scrollY;
      $('#main').innerHTML = viewLesson(L); afterLesson(L); renderNav(current);
      $('#main').scrollTop = keep; window.scrollTo(0, kw);
      return;
    }
  });
  document.addEventListener('change', function (e) {
    if (e.target.id === 'chk-save') setSave(e.target.checked);
  });
  document.addEventListener('toggle', function (e) {
    var d = e.target, k = d.getAttribute && d.getAttribute('data-k');
    if (!k) return;
    if (d.open) prog.open[k] = 1; else delete prog.open[k];
    saveProg();
  }, true);
  document.addEventListener('error', function (e) {
    var im = e.target;
    if (!im || im.tagName !== 'IMG' || im.id === 'lb-img') return;
    var box = document.createElement('span');
    box.innerHTML = errBox(im.getAttribute('data-path') || im.getAttribute('src'), 'Không tải được ảnh.');
    im.parentNode.replaceChild(box, im);
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (!lb.hidden) closeLb(); else closeDrawers();
  });

  /* in: mở hết đáp án để bản in đủ nội dung */
  var reopened = [];
  window.addEventListener('beforeprint', function () {
    reopened = $$('#main details').filter(function (d) { return !d.open; });
    reopened.forEach(function (d) { d.open = true; });
  });
  window.addEventListener('afterprint', function () {
    reopened.forEach(function (d) { d.open = false; });
    reopened = [];
  });

  $('#brand').textContent = cfg.ten || 'Cổng học tập';
  if (window.matchMedia('(max-width:900px)').matches) document.body.classList.add('no-panel');
  panelEmpty();
  route();
})();
