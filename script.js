// Hijri date (Umm al-Qura) via Intl, shown in the top strip
(function () {
  var el = document.getElementById('hijri');
  if (!el) return;
  try {
    var s = new Intl.DateTimeFormat('ur-PK-u-ca-islamic-umalqura-nu-latn', { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date());
    el.textContent = s;
  } catch (e) { el.textContent = ''; }
})();

// Daily ayat and hadith rotation
var AYAT = [
 {
  "ar": "فَاذْكُرُونِي أَذْكُرْكُمْ وَاشْكُرُوا لِي وَلَا تَكْفُرُونِ",
  "tr": "پس تم مجھے یاد کرو، میں تمہیں یاد کروں گا، اور میرا شکر ادا کرو اور ناشکری نہ کرو۔",
  "ref": "سورۃ البقرہ: 152"
 },
 {
  "ar": "فَإِنَّ مَعَ الْعُسْرِ يُسْرًا ۝ إِنَّ مَعَ الْعُسْرِ يُسْرًا",
  "tr": "پس بے شک تنگی کے ساتھ آسانی ہے۔ بے شک تنگی کے ساتھ آسانی ہے۔",
  "ref": "سورۃ الشرح: 5، 6"
 },
 {
  "ar": "وَأَمَّا بِنِعْمَةِ رَبِّكَ فَحَدِّثْ",
  "tr": "اور اپنے رب کی نعمت کا خوب چرچا کرو۔",
  "ref": "سورۃ الضحیٰ: 11"
 },
 {
  "ar": "وَمَنْ يَتَوَكَّلْ عَلَى اللَّهِ فَهُوَ حَسْبُهُ",
  "tr": "اور جو اللہ پر بھروسا کرے تو وہ اسے کافی ہے۔",
  "ref": "سورۃ الطلاق: 3"
 },
 {
  "ar": "لَئِنْ شَكَرْتُمْ لَأَزِيدَنَّكُمْ",
  "tr": "اگر تم شکر کرو گے تو میں تمہیں اور زیادہ دوں گا۔",
  "ref": "سورۃ ابراہیم: 7"
 },
 {
  "ar": "وَإِذَا سَأَلَكَ عِبَادِي عَنِّي فَإِنِّي قَرِيبٌ ۖ أُجِيبُ دَعْوَةَ الدَّاعِ إِذَا دَعَانِ",
  "tr": "اور جب میرے بندے آپ سے میرے بارے میں پوچھیں تو (کہہ دیجیے) میں قریب ہوں، پکارنے والے کی پکار کو قبول کرتا ہوں جب وہ مجھے پکارے۔",
  "ref": "سورۃ البقرہ: 186"
 },
 {
  "ar": "قُلْ يَا عِبَادِيَ الَّذِينَ أَسْرَفُوا عَلَى أَنْفُسِهِمْ لَا تَقْنَطُوا مِنْ رَحْمَةِ اللَّهِ",
  "tr": "فرما دیجیے: اے میرے وہ بندو جنہوں نے اپنی جانوں پر زیادتی کی! اللہ کی رحمت سے مایوس نہ ہو۔",
  "ref": "سورۃ الزمر: 53"
 }
];
var AHADITH = [
 {
  "ar": "مَنْ صَلَّى الْبَرْدَيْنِ دَخَلَ الْجَنَّةَ",
  "tr": "جو شخص دو ٹھنڈی نمازیں (فجر اور عصر) پڑھے، وہ جنت میں داخل ہو گا۔",
  "ref": "صحیح بخاری: 574"
 },
 {
  "ar": "مَنْ قَالَ سُبْحَانَ اللَّهِ وَبِحَمْدِهِ فِي يَوْمٍ مِائَةَ مَرَّةٍ، حُطَّتْ خَطَايَاهُ وَإِنْ كَانَتْ مِثْلَ زَبَدِ الْبَحْرِ",
  "tr": "جو شخص دن میں سو مرتبہ سبحان اللہ وبحمدہ کہے، اس کے گناہ مٹا دیے جاتے ہیں اگرچہ سمندر کی جھاگ کے برابر ہوں۔",
  "ref": "صحیح بخاری: 6405"
 },
 {
  "ar": "خَيْرُكُمْ مَنْ تَعَلَّمَ الْقُرْآنَ وَعَلَّمَهُ",
  "tr": "تم میں سے بہتر وہ ہے جو قرآن مجید سیکھے اور سکھائے۔",
  "ref": "صحیح بخاری: 5027"
 },
 {
  "ar": "إِنَّمَا الْأَعْمَالُ بِالنِّيَّاتِ",
  "tr": "اعمال کا دارومدار نیتوں پر ہے۔",
  "ref": "صحیح بخاری: 1"
 }
];
(function () {
  var a = document.getElementById('dailyAyat'), h = document.getElementById('dailyHadith');
  if (!a || !h) return;
  var now = new Date();
  var day = Math.floor((now - new Date(now.getFullYear(), 0, 0)) / 86400000);
  var ay = AYAT[day % AYAT.length], hd = AHADITH[day % AHADITH.length];
  a.querySelector('.ar').textContent = '\uFD3E' + ay.ar + '\uFD3F';
  a.querySelector('.tr').textContent = ay.tr;
  a.querySelector('.ref').textContent = '(' + ay.ref + ')';
  h.querySelector('.ar').textContent = '((' + hd.ar + '))';
  h.querySelector('.tr').textContent = hd.tr;
  h.querySelector('.ref').textContent = '(' + hd.ref + ')';
})();

// Live forms: submissions are stored by the Jamia portal backend, which
// returns a private tracking code the visitor can use to see the reply.
var JAMIA_API = 'https://jamia-ghousia-rizvia-portal.onrender.com';
function wireForm(id, kind) {
  var f = document.getElementById(id);
  if (!f) return;
  f.querySelectorAll('.tracklink').forEach(function (a) { a.href = JAMIA_API + '/track'; });
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var ok = f.querySelector('.okmsg'), err = f.querySelector('.errmsg');
    var btn = f.querySelector('button[type="submit"]');
    if (err) { err.style.display = 'none'; err.textContent = ''; }
    if (btn) { btn.disabled = true; }
    fetch(JAMIA_API + '/api/submit/' + kind, { method: 'POST', body: new URLSearchParams(new FormData(f)) })
      .then(function (r) { return r.json().then(function (j) { return { j: j }; }, function () { return { j: null }; }); })
      .then(function (res) {
        if (btn) { btn.disabled = false; }
        if (res.j && res.j.ok) {
          var code = f.querySelector('.trackcode');
          if (code) { code.textContent = res.j.code; }
          if (ok) { ok.style.display = 'block'; ok.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
          f.querySelectorAll('input,textarea,select').forEach(function (x) { if (x.name !== 'website') { x.value = ''; } });
        } else if (err) {
          err.textContent = (res.j && res.j.error) || 'درخواست جمع نہیں ہو سکی۔ کچھ دیر بعد دوبارہ کوشش کریں۔';
          err.style.display = 'block';
        }
      })
      .catch(function () {
        if (btn) { btn.disabled = false; }
        if (err) { err.textContent = 'رابطے میں خرابی ہے۔ کچھ دیر بعد دوبارہ کوشش کریں۔'; err.style.display = 'block'; }
      });
  });
}
wireForm('iftaForm', 'ifta');
wireForm('admForm', 'admissions');
wireForm('contactForm', 'contact');

// Published announcements + office notes from the portal backend
(function () {
  var box = document.querySelector('[data-notices]');
  var notes = document.querySelectorAll('[data-office-note]');
  if (!box && !notes.length) return;
  fetch(JAMIA_API + '/api/notices')
    .then(function (r) { return r.json(); })
    .then(function (d) {
      if (box && d.announcements && d.announcements.length) {
        var list = box.querySelector('.notice-list');
        d.announcements.forEach(function (a) {
          var art = document.createElement('article');
          art.className = 'notice-card';
          var h = document.createElement('h4'); h.textContent = a.title;
          var p = document.createElement('p'); p.textContent = a.body;
          art.appendChild(h); art.appendChild(p); list.appendChild(art);
        });
        box.hidden = false;
      }
      notes.forEach(function (n) {
        var body = d.content && d.content[n.getAttribute('data-office-note')];
        if (body) { n.textContent = body; n.hidden = false; }
      });
    })
    .catch(function () {});
})();

// Phase A design layer: reveal-on-scroll + sticky header state
(function () {
  var root = document.documentElement;
  root.classList.add('js-anim');
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var items = document.querySelectorAll('.rv');
  function showAll() { items.forEach(function (el) { el.classList.add('in'); }); }
  if (reduce || !('IntersectionObserver' in window)) {
    showAll();
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    items.forEach(function (el) { io.observe(el); });
  }
  var nav = document.querySelector('.nav');
  if (nav) {
    var ticking = false;
    function onScroll() {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        nav.classList.toggle('scrolled', window.scrollY > 10);
        ticking = false;
      });
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }
})();
