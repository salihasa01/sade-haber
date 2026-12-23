'use strict';
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var tv = /[?&]tv=1/.test(location.search) || /\bTV\b|BRAVIA|AFT[A-Z]|GoogleTV|SMART-TV/i.test(navigator.userAgent);
  var veri = null, sekme = 'onemli', acilan = {}, hataVar = false;

  /* --- cihazda saklanan ayarlar --- */
  function oku(ad, yedek) { try { var v = JSON.parse(localStorage.getItem(ad)); return v === null ? yedek : v; } catch (e) { return yedek; } }
  function yaz(ad, v) { try { localStorage.setItem(ad, JSON.stringify(v)); } catch (e) { /* saklanamıyorsa oturumluk kalır */ } }
  var ayar = Object.assign({ kapaliBaslik: [], kapaliKaynak: [], takip: [], gizle: [], boy: '1', tema: tv ? 'koyu' : 'oto' }, oku('ayar', {}));
  var okunan = oku('okunan', []);

  var koyuMu = window.matchMedia('(prefers-color-scheme: dark)');
  function gorunum() {
    var k = ayar.tema === 'koyu' || (ayar.tema === 'oto' && koyuMu.matches);
    document.documentElement.classList.toggle('koyu', k);
    document.documentElement.classList.toggle('tv', tv);
    document.documentElement.style.setProperty('--boy', ayar.boy);
  }
  if (koyuMu.addEventListener) koyuMu.addEventListener('change', gorunum);
  gorunum();

  /* --- yardımcılar --- */
  function el(ad, sinif, metin) { var e = document.createElement(ad); if (sinif) e.className = sinif; if (metin !== undefined) e.textContent = metin; return e; }
  function kucult(s) { return s.toLocaleLowerCase('tr'); }
  function gecen(z) {
    var d = Math.max(0, Math.round((Date.now() / 1000 - z) / 60));
    if (d < 1) return 'az önce';
    if (d < 60) return d + ' dk önce';
    if (d < 1440) return Math.floor(d / 60) + ' saat önce';
    return Math.floor(d / 1440) + ' gün önce';
  }
  function gecer(metin, kelimeler) {
    var t = kucult(metin);
    return kelimeler.some(function (k) {
      k = kucult(k); var i = -1;
      while ((i = t.indexOf(k, i + 1)) >= 0) if (i === 0 || !/[0-9a-zçğıöşüâî]/.test(t[i - 1])) return true;
      return false;
    });
  }
  function acikBasliklar() { return veri.basliklar.filter(function (b) { return ayar.kapaliBaslik.indexOf(b.id) < 0; }); }
  function renk(id) { return 'var(--' + id + ',var(--vurgu))'; }

  /* Kapalı kaynakları çıkarır; haberi başka kaynak da verdiyse onunla gösterir */
  function suz(liste) {
    return liste.map(function (h) {
      var k = h.k.filter(function (x) { return ayar.kapaliKaynak.indexOf(x.ad) < 0; });
      if (!k.length) return null;
      if (k.length === h.k.length) return h;
      return Object.assign({}, h, { k: k, t: k[0].t, o: k[0] === h.k[0] ? h.o : '' });
    }).filter(function (h) { return h && !gecer(h.t, ayar.gizle); });
  }

  /* --- çizim --- */
  function kart(h, bas) {
    var b = el('button', 'haber' + (bas ? ' bas' : '') + (h.g ? '' : ' resimsiz') + (okunan.indexOf(h.id) >= 0 ? ' okundu' : ''));
    b.type = 'button'; b.dataset.id = h.id; b.style.setProperty('--renk', renk(h.b));
    var s = el('span'); s.appendChild(el('b', '', h.t));
    if (bas && h.o) s.appendChild(el('span', 'ozet', h.o.length > 170 ? h.o.slice(0, 170).replace(/\s\S*$/, '') + '…' : h.o));
    var i = el('span', 'bilgi', h.k[0].ad + ', ' + gecen(h.z));
    if (h.k.length > 1) { i.appendChild(document.createTextNode(' · ')); i.appendChild(el('span', 'cok', h.k.length + ' kaynakta')); }
    s.appendChild(i); b.appendChild(s);
    if (h.g) {
      var r = el('img'); r.alt = ''; r.loading = 'lazy'; r.decoding = 'async'; r.src = h.g;
      r.onerror = function () { r.remove(); b.classList.add('resimsiz'); };
      b.appendChild(r);
    }
    b.onclick = function () { ac(h); };
    return b;
  }
  function sekmeCiz() {
    var n = $('sekmeler'), s = [{ id: 'onemli', ad: 'Önemli' }].concat(acikBasliklar());
    if (ayar.takip.length) s.push({ id: 'takip', ad: 'Takip' });
    if (!s.some(function (x) { return x.id === sekme; })) sekme = 'onemli';
    n.textContent = '';
    s.forEach(function (x) {
      var b = el('button', '', x.ad); b.type = 'button'; b.dataset.id = 's-' + x.id;
      b.setAttribute('aria-current', x.id === sekme); if (x.id !== 'onemli') b.style.setProperty('--renk', renk(x.id));
      b.onclick = function () { sekme = x.id; ciz(); window.scrollTo(0, 0); };
      n.appendChild(b);
    });
  }
  function bos(metin, dugme, is) {
    var d = el('div', 'bos'); d.appendChild(el('p', '', metin));
    if (dugme) { var b = el('button', '', dugme); b.type = 'button'; b.onclick = is; d.appendChild(b); }
    return d;
  }
  function ciz() {
    var ana = $('icerik'), odak = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.id : null;
    if (!veri) { ana.textContent = ''; if (hataVar) ana.appendChild(bos('Haberler alınamadı. İnternet bağlantınızı kontrol edip yeniden deneyin.', 'Yeniden dene', yukle)); durumYaz(); return; }
    sekmeCiz(); ana.textContent = '';
    var hepsi = suz(veri.haberler), bs = acikBasliklar();
    if (sekme === 'onemli') {
      if (!bs.length) ana.appendChild(bos('Bütün başlıklar kapalı.', 'Ayarları aç', ayarAc));
      var d = el('div', 'sutunlar'); d.style.setProperty('--sayi', bs.length);
      bs.forEach(function (b) {
        var s = el('section', 'sutun'); s.style.setProperty('--renk', renk(b.id)); s.appendChild(el('h2', '', b.ad));
        var l = el('div', 'liste'), h = hepsi.filter(function (x) { return x.b === b.id; });
        h.slice(0, 7).forEach(function (x, i) { l.appendChild(kart(x, i === 0)); });
        s.appendChild(h.length ? l : bos('Son 36 saatte bu başlıkta haber yok.'));
        if (h.length > 7) { var t = el('button', 'dahasi', b.ad + ' başlığının tamamı'); t.type = 'button'; t.dataset.id = 'd-' + b.id; t.onclick = function () { sekme = b.id; ciz(); window.scrollTo(0, 0); odakla('s-' + b.id); }; s.appendChild(t); }
        d.appendChild(s);
      });
      ana.appendChild(d);
    } else {
      var acik = bs.map(function (b) { return b.id; });
      var liste = hepsi.filter(function (h) { return sekme === 'takip' ? acik.indexOf(h.b) >= 0 && gecer(h.t + ' ' + h.o, ayar.takip) : h.b === sekme; });
      var sinir = acilan[sekme] || 24, w = el('div', 'tekli'), g = el('div', 'liste');
      liste.slice(0, sinir).forEach(function (h) { g.appendChild(kart(h, false)); });
      w.appendChild(liste.length ? g : bos(sekme === 'takip' ? 'Takip ettiğiniz kelimeler son 36 saatin haberlerinde geçmiyor.' : 'Son 36 saatte bu başlıkta haber yok.'));
      if (liste.length > sinir) { var m = el('button', 'dahasi', 'Daha fazla göster'); m.type = 'button'; m.onclick = function () { acilan[sekme] = sinir + 24; var ilk = liste[sinir].id; ciz(); odakla(ilk); }; w.appendChild(m); }
      ana.appendChild(w);
    }
    durumYaz(); if (odak) odakla(odak);
  }
  function odakla(id) { var e = document.querySelector('[data-id="' + id + '"]'); if (e) e.focus({ preventScroll: true }); }
  function durumYaz() {
    var m = '';
    if (veri) {
      m = 'Güncelleme: ' + gecen(veri.zaman);
      if (hataVar) m = 'Çevrimdışı. ' + m;
      else if (Date.now() / 1000 - veri.zaman > 4 * 3600) m += '. Toplayıcı gecikmiş görünüyor.';
    } else if (hataVar) m = 'Bağlantı yok';
    if (m) $('durum').textContent = m;
  }

  /* --- veri --- */
  function yukle() {
    return fetch('haberler.json?t=' + Math.floor(Date.now() / 60000), { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); hataVar = r.headers.get('X-Yedek') === '1'; return r.json(); })
      .then(function (v) { var yeni = !veri || v.zaman !== veri.zaman; veri = v; if (yeni) ciz(); else durumYaz(); })
      .catch(function () { hataVar = true; if (veri) durumYaz(); else ciz(); });
  }

  /* --- okuyucu --- */
  function ac(h) {
    if (okunan.indexOf(h.id) < 0) { okunan.push(h.id); okunan = okunan.slice(-600); yaz('okunan', okunan); }
    document.querySelectorAll('[data-id="' + h.id + '"]').forEach(function (e) { e.classList.add('okundu'); });
    var g = $('oGorsel'); g.hidden = !h.g; g.style.display = h.g ? '' : 'none'; if (h.g) g.src = h.g; else g.removeAttribute('src');
    g.onerror = function () { g.style.display = 'none'; };
    $('oBilgi').textContent = h.k[0].ad + ', ' + new Date(h.z * 1000).toLocaleString('tr-TR', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });
    $('oBaslik').textContent = h.t;
    $('oOzet').textContent = h.o || 'Kaynak bu haber için özet vermemiş.';
    $('oAc').textContent = 'Haberin tamamı (' + h.k[0].ad + ')'; bagla($('oAc'), h.k[0].u);
    var d = $('oDiger'); d.textContent = '';
    if (h.k.length > 1) {
      d.appendChild(el('h3', '', 'Aynı haber diğer kaynaklarda'));
      h.k.slice(1).forEach(function (k) { var a = el('a'); a.appendChild(el('span', 'bilgi', k.ad)); a.appendChild(el('span', '', k.t)); bagla(a, k.u); d.appendChild(a); });
    }
    $('okuyucu').showModal(); $('okuyucu').scrollTop = 0; $('oAc').focus({ preventScroll: true });
  }
  function bagla(a, u) { a.href = /^https:\/\//.test(u) ? u : '#'; a.rel = 'noopener noreferrer'; if (!/SadeHaberApp/.test(navigator.userAgent)) a.target = '_blank'; }

  /* --- ayarlar --- */
  function kutu(alan, deger, ad, secili) { var l = el('label'), i = el('input'); i.type = 'checkbox'; i.value = deger; i.checked = secili; l.appendChild(i); l.appendChild(document.createTextNode(ad)); alan.appendChild(l); }
  function ayarAc() {
    if (!veri) return;
    var b = $('aBasliklar'), k = $('aKaynaklar'); b.textContent = k.textContent = '';
    veri.basliklar.forEach(function (x) { kutu(b, x.id, x.ad, ayar.kapaliBaslik.indexOf(x.id) < 0); });
    var gorulen = {};
    veri.durum.forEach(function (x) { gorulen[x.ad] = gorulen[x.ad] || x.tamam; });
    Object.keys(gorulen).forEach(function (ad) { kutu(k, ad, ad + (gorulen[ad] ? '' : ' (şu an ulaşılamıyor)'), ayar.kapaliKaynak.indexOf(ad) < 0); });
    $('aTakip').value = ayar.takip.join(', '); $('aGizle').value = ayar.gizle.join(', ');
    document.querySelectorAll('[name=boy]').forEach(function (r) { r.checked = r.value === ayar.boy; });
    document.querySelectorAll('[name=tema]').forEach(function (r) { r.checked = r.value === ayar.tema; });
    $('ayarlar').showModal();
  }
  function kapali(id) { return Array.prototype.filter.call($(id).querySelectorAll('input'), function (i) { return !i.checked; }).map(function (i) { return i.value; }); }
  function kelimeler(id) { return $(id).value.split(',').map(function (s) { return s.trim(); }).filter(function (s) { return s.length > 1; }); }
  function kaydet() {
    ayar = { kapaliBaslik: kapali('aBasliklar'), kapaliKaynak: kapali('aKaynaklar'), takip: kelimeler('aTakip'), gizle: kelimeler('aGizle'),
      boy: document.querySelector('[name=boy]:checked').value, tema: document.querySelector('[name=tema]:checked').value };
    yaz('ayar', ayar); gorunum(); $('ayarlar').close(); ciz();
  }
  $('ayarlar').querySelector('form').addEventListener('submit', function (e) { e.preventDefault(); kaydet(); });
  $('aKaydet').onclick = kaydet; $('ayarAc').onclick = ayarAc;
  $('yenile').onclick = function () { $('durum').textContent = 'Yenileniyor…'; yukle().then(durumYaz); };
  document.querySelectorAll('[data-kapat]').forEach(function (b) { b.onclick = function () { b.closest('dialog').close(); }; });
  document.querySelectorAll('dialog').forEach(function (d) { d.addEventListener('click', function (e) { if (e.target === d) d.close(); }); });

  /* Android uygulamasındaki geri tuşu: true dönerse uygulama kapanmaz */
  window.geriTusu = function () {
    var d = document.querySelector('dialog[open]'); if (d) { d.close(); return true; }
    if (sekme !== 'onemli') { sekme = 'onemli'; ciz(); window.scrollTo(0, 0); odakla('s-onemli'); return true; }
    return false;
  };

  /* --- kumanda ile gezinme --- */
  var YON = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
  function gez(e) {
    var y = YON[e.key]; if (!tv || !y) return;
    var su = document.activeElement, kap = document.querySelector('dialog[open]') || document;
    if (su && su.type === 'text' && y[0]) return;
    e.preventDefault();
    var adaylar = Array.prototype.filter.call(kap.querySelectorAll('button,a[href],input'), function (x) { return x.getClientRects().length; });
    if (!su || su === document.body || adaylar.indexOf(su) < 0) { if (adaylar[0]) (document.querySelector('main .haber') && kap === document ? document.querySelector('main .haber') : adaylar[0]).focus(); return; }
    var a = su.getBoundingClientRect(), en = Infinity, hedef = null, ustte = su.closest('header');
    adaylar.forEach(function (x) {
      if (x === su) return;
      var b = x.getBoundingClientRect(), xUst = x.closest('header');
      if (y[0] && !!xUst !== !!ustte) return;
      /* sabit üst çubuk: sayfa aşağıdayken önce haberler arasında yukarı çıkılır */
      if (y[1] < 0 && xUst && !ustte && window.scrollY > 40 && adaylar.some(function (q) { return q !== su && !q.closest('header') && q.getBoundingClientRect().bottom <= a.top + 4; })) return;
      var ana = y[0] ? (y[0] > 0 ? b.left - a.right : a.left - b.right) : (y[1] > 0 ? b.top - a.bottom : a.top - b.bottom);
      if (ana < -6) return;
      var yan = y[0] ? Math.max(0, b.top - a.bottom, a.top - b.bottom) : Math.max(0, b.left - a.right, a.left - b.right);
      var merkez = y[0] ? Math.abs(b.top - a.top) : Math.abs(b.left - a.left);
      var p = Math.max(0, ana) + yan * 3 + merkez * 0.3;
      if (p < en) { en = p; hedef = x; }
    });
    if (hedef) { hedef.focus({ preventScroll: true }); if (!hedef.closest('header')) hedef.scrollIntoView({ block: 'center' }); }
    else if (y[1]) (kap === document ? window : kap).scrollBy(0, y[1] * 200);
  }
  document.addEventListener('keydown', gez);

  yukle().then(function () { if (tv) { var h = document.querySelector('main .haber'); if (h) h.focus({ preventScroll: true }); } });
  setInterval(function () { if (!document.hidden) yukle(); }, 5 * 60000);
  setInterval(durumYaz, 60000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) yukle(); });
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(function () {});
})();
