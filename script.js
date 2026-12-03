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

// Front-end forms: acknowledge only (delivery wiring comes later)
function wireForm(id) {
  var f = document.getElementById(id);
  if (!f) return;
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var ok = f.querySelector('.okmsg');
    if (ok) { ok.style.display = 'block'; ok.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    f.querySelectorAll('input,textarea,select').forEach(function (x) { x.value = ''; });
  });
}
wireForm('iftaForm');
wireForm('admForm');
wireForm('contactForm');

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
