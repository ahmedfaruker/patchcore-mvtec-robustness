// BIL458 sunumu (10 slayt, PPTX). Kullanım: node tools/build_sunum.js <img_klasörü> <çıktı.pptx>
// img_klasörü: notebook şekillerinden kesilmiş kareler (corr_*, oil_*, screw_*, rot_*, fn_*, fp_*). Diğer şekiller figures/ altından.
const path = require('path');
const pptxgen = require('pptxgenjs');
const sharp = require('sharp');
const { applyTheme } = require(process.env.PPTX_SKILL + '/scripts/apply_theme.js');

const ROOT = path.resolve(__dirname, '..');
const IMG = process.argv[2];
const OUT = process.argv[3] || path.join(ROOT, 'teslim', 'BIL458_Sunum.pptx');
const FIG = (f) => path.join(ROOT, 'figures', f);

const HEX = { bg: 'CBD5D0', dark: '252C28', orange: 'D7895A', muted: '56625C', card: 'DDE4E0', grey: '98A39E', grid: 'B6C1BC', white: 'FFFFFF' };
const THEME = {
  name: 'BIL458 Retro',
  headFontFace: 'Bahnschrift SemiBold',
  bodyFontFace: 'Segoe UI',
  colors: { dk1: HEX.dark, lt1: HEX.white, dk2: HEX.muted, lt2: HEX.bg, accent1: HEX.orange, accent2: HEX.dark,
            accent3: HEX.grey, accent4: '7E9C90', accent5: 'B5654A', accent6: HEX.card, hlink: HEX.orange, folHlink: HEX.muted },
};
// Yöntem renkleri bütün sunumda aynı: otokodlayıcı gri, WRN50 koyu, DINOv2 turuncu
const SERIES = [HEX.grey, HEX.dark, HEX.orange];

// ---------- izometrik çizimler (SVG -> PNG) ----------
const C30 = Math.cos(Math.PI / 6), S30 = 0.5;
function isoSvg(cols, opt) {
  const s = opt.s, ox = opt.ox, oy = opt.oy, sw = opt.sw || 2.2;
  const P = (x, y, z) => [(x - y) * C30 * s + ox, (x + y) * S30 * s - z * s + oy];
  const poly = (pts, fill) => `<polygon points="${pts.map((p) => P(...p).map((v) => v.toFixed(1)).join(',')).join(' ')}" fill="#${fill}" stroke="#${HEX.dark}" stroke-width="${sw}" stroke-linejoin="round"/>`;
  let out = '';
  cols.slice().sort((a, b) => (a.x + a.y) - (b.x + b.y) || a.z - b.z).forEach((c) => {
    const x0 = c.x, y0 = c.y, z0 = c.z || 0, x1 = c.x + (c.w || 1), y1 = c.y + (c.d || 1), z1 = z0 + c.h;
    const face = c.fill || HEX.bg;
    out += poly([[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]], face);
    out += poly([[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], face);
    out += poly([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], c.top || face);
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${opt.W}" height="${opt.H}">${out}</svg>`;
}
async function png(svg) { return 'image/png;base64,' + (await sharp(Buffer.from(svg)).png().toBuffer()).toString('base64'); }

// ---------- sunum ----------
async function main() {
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_16x9';                 // 10 x 5.625 in
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.title = 'PatchCore: Öznitelik Omurgası ve Zararsız Görüntü Değişimleri';
  pres.author = 'Ahmed Faruk Er, İrem Duman';
  const C = pres.SchemeColor;

  // 4 x 4 yama ızgarası; turuncu tepeli sütun = anomali yaması
  const H = [[2, 3, 1, 2], [1, 2, 4, 1], [3, 1, 2, 2], [1, 2, 1, 3]];
  const cols = [];
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
    const an = i === 1 && j === 2;
    cols.push({ x: i * 1.15, y: j * 1.15, h: H[i][j] * 0.75, top: an ? HEX.orange : undefined });
  }
  const coverArt = await png(isoSvg(cols, { s: 120, ox: 560, oy: 300, W: 1100, H: 1020, sw: 3 }));
  const cube = (top) => png(isoSvg([{ x: 0, y: 0, h: 1, top }], { s: 60, ox: 56, oy: 66, W: 112, H: 128, sw: 4 }));
  const cubeIcon = await cube();
  const cubeIconOrange = await cube(HEX.orange);
  const mark = await png(`<svg xmlns="http://www.w3.org/2000/svg" width="120" height="84">
      <polygon points="0,0 46,0 82,42 36,42" fill="#${HEX.dark}"/><polygon points="38,42 84,42 120,84 74,84" fill="#${HEX.dark}"/></svg>`);

  const headerText = 'BİL458 Bilgisayarlı Görme  |  PatchCore ve zararsız görüntü değişimleri';
  const header = [
    { image: { x: 0.6, y: 0.3, w: 0.24, h: 0.17, data: mark } },
    { text: { text: headerText, options: { x: 0.95, y: 0.25, w: 6.5, h: 0.27, fontSize: 9, color: C.text1, margin: 0, valign: 'middle' } } },
    { line: { x: 0.6, y: 0.62, w: 9.4, h: 0, line: { color: C.text1, width: 0.75 } } },
  ];
  pres.defineSlideMaster({
    title: 'KAPAK', background: { color: HEX.bg }, objects: [
      { image: { x: 0.6, y: 0.3, w: 0.24, h: 0.17, data: mark } },
      { text: { text: 'İstanbul Medeniyet Üniversitesi  |  Bilgisayar Mühendisliği  |  Güz 2026', options: { x: 0.95, y: 0.25, w: 6.5, h: 0.27, fontSize: 9, color: C.text1, margin: 0, valign: 'middle' } } },
      { line: { x: 0.6, y: 0.62, w: 9.4, h: 0, line: { color: C.text1, width: 0.75 } } },
      { line: { x: 0.6, y: 4.5, w: 9.4, h: 0, line: { color: C.text1, width: 0.75 } } },
    ],
  });
  pres.defineSlideMaster({
    title: 'ICERIK', background: { color: HEX.bg }, objects: [
      ...header,
      { placeholder: { options: { name: 'kicker', type: 'body', x: 0.6, y: 0.8, w: 8.8, h: 0.3, fontSize: 11, bold: true, color: C.accent1, charSpacing: 2, margin: 0, valign: 'middle' }, text: '' } },
      { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 1.1, w: 8.8, h: 0.6, fontSize: 26, color: C.text1, margin: 0, valign: 'middle', align: 'left', fontFace: THEME.headFontFace }, text: '' } },
    ],
    slideNumber: { x: 8.9, y: 0.25, w: 0.5, h: 0.27, fontSize: 9, color: HEX.dark, align: 'right', margin: 0 },
  });

  const T = (slide, text, o) => slide.addText(text, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 14, valign: 'top' }, o));
  const card = (slide, x, y, w, h, name, fill) => slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill || C.accent6 }, line: { color: C.text1, width: 0.75 }, objectName: name });
  const frame = (slide, x, y, w, h, name) => slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: C.background1 }, line: { color: C.text1, width: 0.75 }, objectName: name });
  const swatch = (slide, x, y, color, name) => slide.addShape(pres.shapes.OVAL, { x, y, w: 0.16, h: 0.16, fill: { color }, line: { color: C.text1, width: 0.5 }, objectName: name });
  const chartBase = () => ({
    catAxisLabelColor: HEX.dark, valAxisLabelColor: HEX.muted, catAxisLabelFontFace: '+mn-lt', valAxisLabelFontFace: '+mn-lt',
    catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: 'none' },
    catAxisLineShow: true, catAxisLineColor: HEX.dark, valAxisLineShow: false,
    showValue: true, dataLabelFontFace: '+mn-lt', dataLabelFontSize: 10, dataLabelColor: HEX.dark,
    showLegend: true, legendPos: 'b', legendFontFace: '+mn-lt', legendFontSize: 10, legendColor: HEX.dark,
    showTitle: true, titleFontFace: '+mn-lt', titleFontSize: 11, titleColor: HEX.dark,
    plotArea: { fill: { color: HEX.bg } }, chartArea: { fill: { color: HEX.bg } },
  });
  const verdict = (slide, label, text) => {
    card(slide, 0.6, 4.88, 8.8, 0.47, 'Sonuç şeridi', HEX.card);
    const parts = Array.isArray(text) ? text : [text];
    T(slide, [{ text: label + '  ', options: { bold: true, color: C.accent1 } }].concat(parts.map((t, i) => ({ text: t, options: { breakLine: i < parts.length - 1 } }))),
      { x: 0.75, y: 4.88, w: 8.5, h: 0.47, fontSize: 11, valign: 'middle' });
  };

  // ---------- 1. Kapak ----------
  pres.addSection({ title: 'Giriş' });
  let s = pres.addSlide({ masterName: 'KAPAK', sectionTitle: 'Giriş' });
  s.addImage({ data: coverArt, x: 6.35, y: 0.78, w: 4.0, h: 3.71, objectName: 'İzometrik yama ızgarası' });
  T(s, [{ text: 'PATCHCORE', options: { color: C.text1, breakLine: true } }, { text: 'ZARARSIZ', options: { color: C.accent1, breakLine: true } }, { text: 'DEĞİŞİMLER', options: { color: C.accent1 } }],
    { x: 0.6, y: 0.8, w: 5.8, h: 2.35, fontFace: THEME.headFontFace, fontSize: 44, charSpacing: 3, valign: 'middle', lineSpacingMultiple: 0.9 });
  T(s, 'WRN50 ve DINOv2 ile: temiz veride seçilen eşik ışık, döndürme ve bulanıklık altında ne kadar dayanıklı?',
    { x: 0.6, y: 3.3, w: 5.4, h: 0.75, fontSize: 15 });
  T(s, [{ text: 'Ders', options: { bold: true, breakLine: true } }, { text: 'BİL458 Bilgisayarlı Görme · Doç. Dr. Murat GEZER' }],
    { x: 0.6, y: 4.68, w: 4.4, h: 0.6, fontSize: 11, paraSpaceAfter: 4 });
  T(s, [{ text: 'Ekip', options: { bold: true, breakLine: true } }, { text: 'Ahmed Faruk Er · 23120205041', options: { breakLine: true } }, { text: 'İrem Duman · 24120205043' }],
    { x: 5.6, y: 4.68, w: 3.8, h: 0.8, fontSize: 11, paraSpaceAfter: 2 });
  s.addNotes('Projemiz endüstriyel kusur tespitinde PatchCore yöntemini, iki farklı öznitelik omurgasıyla ve zararsız görüntü değişimleri altında inceliyor. Asıl sorumuz: temiz veride ayarlanan bir sistem, sahadaki küçük ve zararsız farklarda ne yapar? Sağdaki çizim yama ızgarasını temsil ediyor; turuncu yama anomali.');

  // ---------- ortak yardımcılar (yeni slaytlar) ----------
  const I = (f) => path.join(IMG, f);
  // kare küçük resim + çerçeve + alt etiket (etiket: [kalın, ince, renk])
  const thumb = (slide, file, x, y, sz, label, sub, subColor) => {
    slide.addShape(pres.shapes.RECTANGLE, { x: x - 0.02, y: y - 0.02, w: sz + 0.04, h: sz + 0.04, fill: { color: C.background1 }, line: { color: C.text1, width: 0.75 }, objectName: 'Çerçeve ' + label });
    slide.addImage({ path: I(file), x, y, w: sz, h: sz, objectName: label });
    if (label) T(slide, [{ text: label, options: { bold: true, breakLine: !!sub } }].concat(sub ? [{ text: sub, options: { color: subColor || C.text2 } }] : []),
      { x: x - 0.02, y: y + sz + 0.06, w: sz + 0.3, h: sub ? 0.42 : 0.22, fontSize: 9.5 });
  };
  const OK = HEX.dark, BAD = 'B5482F';
  const bankIcon = await png(isoSvg([0, 1, 2].flatMap((i) => [0, 1, 2].map((j) => ({ x: i * 1.1, y: j * 1.1, h: 0.55 }))), { s: 60, ox: 200, oy: 70, W: 400, H: 330, sw: 4 }));
  const coreIcon = await png(isoSvg([[0, 0], [2, 0], [1, 1], [0, 2], [2, 2]].map(([i, j]) => ({ x: i * 1.1, y: j * 1.1, h: 0.55 })), { s: 60, ox: 200, oy: 70, W: 400, H: 330, sw: 4 }));
  const knnIcon = await png(isoSvg([{ x: 0, y: 0, h: 0.55 }, { x: 2.2, y: 0, h: 0.55 }, { x: 0, y: 2.2, h: 0.55 }, { x: 1.5, y: 1.5, h: 1.1, top: HEX.orange }], { s: 60, ox: 200, oy: 90, W: 400, H: 330, sw: 4 }));

  // ---------- 2. Problem ve hipotezler ----------
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Giriş' });
  s.addText('PROBLEM VE HİPOTEZLER', { placeholder: 'kicker' });
  s.addText('Laboratuvarda ayarlanan eşik sahada da çalışır mı?', { placeholder: 'title' });
  T(s, 'LABORATUVAR', { x: 0.6, y: 1.85, w: 1.6, h: 0.22, fontSize: 9.5, bold: true, color: C.accent1, charSpacing: 1.5 });
  thumb(s, 'corr_0.png', 0.6, 2.12, 1.3, 'Temiz', 'eşik τ burada seçilir');
  s.addShape(pres.shapes.LINE, { x: 2.05, y: 2.77, w: 0.45, h: 0, line: { color: C.text1, width: 1.25, endArrowType: 'triangle' }, objectName: 'Ok' });
  T(s, 'SAHA · ÜRÜN YİNE KUSURSUZ', { x: 2.65, y: 1.85, w: 4.2, h: 0.22, fontSize: 9.5, bold: true, color: C.accent1, charSpacing: 1.5 });
  [['corr_1.png', 'Işık ×1,2'], ['corr_2.png', 'Döndürme 5°'], ['corr_3.png', 'Bulanıklık σ 1']].forEach(([f, l], k) =>
    thumb(s, f, 2.65 + k * 1.45, 2.12, 1.3, l, k === 0 ? 'aydınlatma farkı' : k === 1 ? 'banda açılı gelme' : 'odak kayması'));
  card(s, 7.15, 2.1, 2.25, 1.34, 'Soru');
  T(s, [{ text: 'Soru', options: { bold: true, breakLine: true, fontFace: THEME.headFontFace, fontSize: 13 } },
        { text: 'Aynı τ aynı kararı verir mi? Hangi omurga bu kaymaya dayanıklı?' }],
    { x: 7.3, y: 2.18, w: 2.0, h: 1.2, fontSize: 11.5, valign: 'middle' });
  const hyp = [
    ['H1 · Omurga', 'Öz-denetimli DINOv2, ImageNet\'te denetimli WRN50\'ye göre doku kategorilerinde görece daha iyidir.', cubeIcon],
    ['H2 · Zararsız değişim', 'Işık, hafif döndürme ve bulanıklık, temiz veride seçilen sabit eşikte yanlış alarm oranını artırır.', cubeIconOrange],
  ];
  hyp.forEach(([h, t, icon], k) => {
    const x = 0.6 + k * 4.45;
    card(s, x, 4.15, 4.35, 1.15, h);
    s.addImage({ data: icon, x: x + 0.15, y: 4.45, w: 0.42, h: 0.48, objectName: h + ' simgesi' });
    T(s, [{ text: h, options: { bold: true, breakLine: true, fontFace: THEME.headFontFace, fontSize: 13 } }, { text: t, options: { fontSize: 11 } }],
      { x: x + 0.72, y: 4.22, w: 3.5, h: 1.02, valign: 'middle' });
  });
  s.addNotes('Üretim hattında kusurlu ürün çok nadir, bu yüzden model yalnızca kusursuz görüntülerle kuruluyor ve kusurlu / kusursuz kararını bir eşik veriyor. Bu eşiği laboratuvarda, temiz doğrulama görüntülerinde seçiyoruz. Sahada ise ışık biraz değişir, ürün banda hafif açılı gelir, odak kayar; ürün yine kusursuzdur. Sorumuz: aynı eşik aynı kararı verir mi? İki hipotez kurduk. H1 omurga seçimiyle ilgili: öz-denetimli DINOv2 dokularda görece daha iyi olmalı. H2 projenin ana sorusu: bu zararsız değişimler sabit eşikte yanlış alarmı artırır.');

  // ---------- 3. Yöntem ----------
  pres.addSection({ title: 'Yöntem' });
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Yöntem' });
  s.addText('YÖNTEM · PATCHCORE', { placeholder: 'kicker' });
  s.addText('Eğitim yok: normal yamalardan bir hafıza bankası', { placeholder: 'title' });
  const steps = [
    ['Öznitelik', 'Ön eğitimli omurga her yamaya bir vektör verir', { path: I('oil_grid.png') }],
    ['Hafıza bankası', 'Bütün train yamaları (yalnız normal)', { data: bankIcon }],
    ['Coreset', 'k-center greedy ile %10\'u tutulur', { data: coreIcon }],
    ['k-NN skoru', 'Yamanın bankadaki en yakın komşusuna uzaklığı', { data: knnIcon }],
    ['Isı haritası', 'En yüksek yama skoru eşiği geçerse kusurlu', { path: I('oil_1.png') }],
  ];
  steps.forEach(([h, t, img], k) => {
    const x = 0.6 + k * 1.8;
    card(s, x, 1.85, 1.6, 2.05, 'Adım ' + (k + 1));
    const photo = !!img.path;
    s.addImage(Object.assign({ x: x + (photo ? 0.33 : 0.2), y: 1.95, w: photo ? 0.94 : 1.2, h: photo ? 0.94 : 0.99, objectName: h + ' görseli' }, img));
    T(s, [{ text: '0' + (k + 1) + '  ', options: { color: C.accent1, fontFace: THEME.headFontFace } }, { text: h, options: { bold: true, breakLine: true } }, { text: t, options: { fontSize: 10 } }],
      { x: x + 0.1, y: 3.0, w: 1.42, h: 0.85, fontSize: 12 });
    if (k < 4) s.addShape(pres.shapes.LINE, { x: x + 1.6, y: 2.42, w: 0.2, h: 0, line: { color: C.text1, width: 1, endArrowType: 'triangle' }, objectName: 'Ok ' + (k + 1) });
  });
  [['WRN50', 'ImageNet, denetimli', '28×28 yama · 1536 boyut', HEX.dark], ['DINOv2 ViT-S/14', 'öz-denetimli', '16×16 yama · 384 boyut', HEX.orange],
   ['Otokodlayıcı', 'temel çizgi', 'yeniden üretim hatası', HEX.grey]].forEach(([h, tag, d, col], k) => {
    const x = 0.6 + k * 1.9;
    card(s, x, 4.1, 1.75, 1.05, h);
    swatch(s, x + 0.12, 4.22, col, h + ' rengi');
    T(s, h, { x: x + 0.36, y: 4.17, w: 1.35, h: 0.28, bold: true, fontSize: 11, fontFace: THEME.headFontFace, valign: 'middle' });
    T(s, [{ text: tag, options: { italic: true, color: C.text2, breakLine: true } }, { text: d }], { x: x + 0.12, y: 4.5, w: 1.58, h: 0.75, fontSize: 10 });
  });
  const sub = (t) => ({ text: t, options: { subscript: true } });
  card(s, 6.35, 4.1, 3.05, 1.05, 'Denklemler');
  T(s, [
    { text: 's(p) = min' }, sub('m ∈ M'), { text: ' ‖ p − m ‖' }, sub('2'), { text: '', options: { breakLine: true } },
    { text: 's(x) = max' }, sub('h,w'), { text: ' s(p' }, sub('h,w'), { text: ');  kusurlu ⇔ s(x) > τ' },
  ], { x: 6.5, y: 4.13, w: 2.85, h: 1.0, fontSize: 11.5, paraSpaceAfter: 3, valign: 'middle' });
  s.addNotes('PatchCore bir sinir ağı eğitmiyor. Ön eğitimli omurga görüntüyü yamalara bölüp her yama için bir öznitelik vektörü veriyor. Bütün normal yamalar hafıza bankasına konuyor; banka çok büyük olduğu için k-center greedy ile bankayı en iyi temsil eden %10\'luk alt küme seçiliyor. Test görüntüsünde her yamanın bankadaki en yakın komşusuna uzaklığı onun anomali skoru; bu skorlardan ısı haritası çıkıyor, görüntü skoru en yüksek yama skoru. Eşiği geçerse kusurlu. Aynı zinciri iki omurgayla kuruyoruz: ImageNet\'te etiketlerle eğitilmiş WideResNet-50 ve etiketsiz eğitilmiş DINOv2. Temel çizgi evrişimli bir otokodlayıcı. Karmaşıklık k-NN aramasında; coreset bunu doğrudan küçültüyor.');

  // ---------- 4. Düzenek ve titizlik ----------
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Yöntem' });
  s.addText('DENEY DÜZENEĞİ', { placeholder: 'kicker' });
  s.addText('Güvenilir bir ölçüm için yaptıklarımız', { placeholder: 'title' });
  frame(s, 0.6, 1.8, 8.8, 1.36, 'MVTec çerçevesi');
  s.addImage({ path: FIG('fig_mvtec_samples.png'), x: 0.66, y: 1.84, w: 8.68, h: 8.68 * 531 / 3596, objectName: 'MVTec AD örnekleri' });
  T(s, [{ text: 'MVTec AD: ', options: { bold: true } }, { text: '15 kategori (5 doku, 10 nesne) · 3 yöntem × 4 koşul (temiz + 3 değişim) × 3 tohum' }],
    { x: 0.6, y: 3.24, w: 8.8, h: 0.27, fontSize: 10.5 });
  [
    ['Veri sızıntısı yok', 'Doğrulama resmi train\'den ayrıldı; test yalnız son ölçümde'],
    ['Eşik testten bağımsız', 'eşik temiz doğrulamada seçildi; değişimlerde de aynı eşik'],
    ['3 tohum ve istatistik testi', 'ortalama ± std; Wilcoxon ve Mann–Whitney'],
    ['Temiz alarm ayrı ölçüldü', 'temiz görüntüde bile alarm olabiliyor; bu yüzden artışa baktık'],
    ['Kırpma kontrolü', 'merkez kırpmanın kusuru kesip kesmediği ölçüldü'],
    ['Test edilmiş kod', 'birim testleri; tek notebook her şeyi yeniden üretir'],
  ].forEach(([h, t], k) => {
    const x = 0.6 + (k % 3) * 2.97, y = 3.62 + Math.floor(k / 3) * 0.86;
    card(s, x, y, 2.85, 0.76, h);
    s.addImage({ data: k === 3 ? cubeIconOrange : cubeIcon, x: x + 0.1, y: y + 0.19, w: 0.33, h: 0.38, objectName: h + ' simgesi' });
    T(s, [{ text: h, options: { bold: true, breakLine: true } }, { text: t, options: { fontSize: 9.5, color: C.text2 } }], { x: x + 0.52, y: y + 0.05, w: 2.27, h: 0.66, fontSize: 11, valign: 'middle' });
  });
  s.addNotes('Veri seti MVTec AD: 15 kategori, beşi doku, onu nesne. Sonuçların güvenilir olması için şunlara dikkat ettik. Resmi train kümesinin %10\'unu doğrulama için ayırdık; eşik ve bütün seçimler burada yapıldı, test kümesine yalnızca son ölçümde baktık. Her deneyi üç tohumla koştuk ve farkları istatistik testiyle sınadık. Önemli bir gözlem: carpet\'te hiçbir değişim yokken bile kusursuz test görüntülerinin %44\'ü alarm veriyor, çünkü doğrulama ile test arasında küçük bir kayma var. Bu yüzden H2\'de yalnızca alarm oranını değil, temize göre artışı ölçtük. Merkez kırpmanın kusurları kesip kesmediğini de ölçtük. Kod 29 birim testiyle sınandı ve tek bir notebook bütün sonuçları yeniden üretiyor.');

  // ---------- 5. Sonuç 1 ----------
  pres.addSection({ title: 'Sonuçlar' });
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Sonuçlar' });
  s.addText('SONUÇ 1 · GENEL BAŞARIM VE H1', { placeholder: 'kicker' });
  s.addText('DINOv2 dokuda yetişiyor, nesnede geride kalıyor', { placeholder: 'title' });
  T(s, 'Temiz test · image AUROC', { x: 0.6, y: 1.85, w: 3.4, h: 0.25, fontSize: 10.5, color: C.text2 });
  [['0,815', 'Otokodlayıcı', HEX.grey], ['0,989', 'PatchCore WRN50', HEX.dark], ['0,978', 'PatchCore DINOv2', HEX.orange]].forEach(([n, l, col], k) => {
    const y = 2.12 + k * 0.82;
    swatch(s, 0.6, y + 0.27, col, l + ' rengi');
    T(s, n, { x: 0.9, y, w: 1.45, h: 0.7, fontFace: THEME.headFontFace, fontSize: 32, valign: 'middle' });
    T(s, l, { x: 2.35, y, w: 1.75, h: 0.7, fontSize: 11.5, valign: 'middle' });
  });
  T(s, '15 kategori ortalaması, 3 tohum', { x: 0.6, y: 4.5, w: 3.4, h: 0.25, fontSize: 10, color: C.text2 });
  s.addChart(pres.charts.BAR, [
    { name: 'Otokodlayıcı', labels: ['Doku (5)', 'Nesne (10)'], values: [0.866, 0.790] },
    { name: 'PatchCore WRN50', labels: ['Doku (5)', 'Nesne (10)'], values: [0.990, 0.989] },
    { name: 'PatchCore DINOv2', labels: ['Doku (5)', 'Nesne (10)'], values: [0.993, 0.970] },
  ], Object.assign(chartBase(), {
    x: 4.3, y: 1.8, w: 5.1, h: 3.0, barDir: 'col', barGapWidthPct: 60, chartColors: SERIES, title: 'Image AUROC, doku ve nesne',
    valAxisMinVal: 0.7, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: '0.0', dataLabelFormatCode: '0.000', dataLabelPosition: 'outEnd',
    objectName: 'Doku ve nesne grafiği',
  }));
  verdict(s, 'H1 kısmen desteklendi:', ['DINOv2 dokuda WRN50\'ye yetişiyor, nesnede geride; bu fark istatistiksel olarak anlamlı.', 'Ama genel olarak iki omurga arasında anlamlı bir fark yok.']);
  s.addNotes('PatchCore otokodlayıcıyı açık farkla geçiyor: 0,815\'e karşı 0,99 civarı. İki omurga genelde çok yakın; 15 kategoride fark anlamlı değil. H1 göreli bir iddiaydı: DINOv2\'nin durumu dokuda nesnedekinden iyi olmalı. Grafikte dokuda iki omurga eşit, nesnede DINOv2 geride; bu fark image AUROC\'ta anlamlı (p = 0,037) ama yerelleştirme metriği PRO\'da değil. Yani DINOv2 dokuda WRN50\'yi geçmiyor, yetişiyor. Kusur türü düzeyinde de nesnelerde WRN50 anlamlı olarak önde (p = 0,002). Genel karşılaştırmada iki omurga arasındaki fark anlamlı değil (Wilcoxon p = 0,17). Bu yüzden H1\'i kısmen desteklendi olarak değerlendiriyoruz.');

  // ---------- 6. Sonuç 2 ----------
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Sonuçlar' });
  s.addText('SONUÇ 2 · H2', { placeholder: 'kicker' });
  s.addText('Sıralama sağlam kalıyor, sabit eşik bozuluyor', { placeholder: 'title' });
  const corrL = ['Işık', 'Döndürme', 'Bulanıklık'];
  s.addChart(pres.charts.BAR, [
    { name: 'Otokodlayıcı', labels: corrL, values: [0.29237, 0.37499, -0.06976] },
    { name: 'PatchCore WRN50', labels: corrL, values: [0.11247, 0.37106, 0.68506] },
    { name: 'PatchCore DINOv2', labels: corrL, values: [0.02899, 0.45205, 0.06581] },
  ], Object.assign(chartBase(), {
    x: 0.6, y: 1.8, w: 5.5, h: 3.0, barDir: 'col', barGapWidthPct: 55, chartColors: SERIES, title: 'Yanlış alarm artışı (değişimli − temiz FPR, aynı eşik)',
    valAxisMinVal: -0.2, valAxisMaxVal: 0.8, valAxisMajorUnit: 0.2, catAxisLabelPos: 'low', valAxisLabelFormatCode: '0.0', dataLabelFormatCode: '+0.00;-0.00', dataLabelPosition: 'outEnd',
    objectName: 'FPR artışı grafiği',
  }));
  T(s, 'Kusursuz bir vida · WRN50', { x: 6.45, y: 1.85, w: 2.95, h: 0.25, bold: true, fontSize: 11 });
  thumb(s, 'screw_01.png', 6.45, 2.15, 1.3, 'Temiz', 'alarm yok');
  thumb(s, 'screw_11.png', 7.95, 2.15, 1.3, 'Bulanık', 'yanlış alarm', BAD);
  T(s, [{ text: '0,11 → ', options: { color: C.text1 } }, { text: '0,80', options: { color: C.accent1 } }], { x: 6.45, y: 3.92, w: 1.6, h: 0.5, fontFace: THEME.headFontFace, fontSize: 22, valign: 'middle' });
  T(s, 'WRN50 bulanıklıkta yanlış alarm oranı', { x: 8.05, y: 3.92, w: 1.4, h: 0.5, fontSize: 9.5, color: C.text2, valign: 'middle' });
  T(s, [{ text: '0,99 → 0,94', options: { fontFace: THEME.headFontFace } }], { x: 6.45, y: 4.38, w: 1.6, h: 0.42, fontSize: 16, valign: 'middle' });
  T(s, 'AUROC ise az değişiyor', { x: 8.05, y: 4.38, w: 1.4, h: 0.42, fontSize: 9.5, color: C.text2, valign: 'middle' });
  verdict(s, 'H2 desteklendi:', ['zararsız değişim yanlış alarmı artırıyor; ne kadar arttığı omurgaya ve değişime bağlı.', 'DINOv2 ışık ve bulanıklıkta belirgin şekilde daha dayanıklı, döndürmede değil.']);
  s.addNotes('Projenin ana bulgusu bu slayt. Aynı temiz eşiği değişimli görüntülerde kullandığımızda kusursuz görüntülerde alarm oranı ne kadar artıyor? WRN50 bulanıklıkta 0,11\'den 0,80\'e çıkıyor; ama image AUROC sadece 0,989\'dan 0,943\'e düşüyor. Yani model iyi ile kötüyü hâlâ sıralayabiliyor; bütün skorlar topluca yukarı kaydığı için sabit eşik çöküyor. Sağdaki vida kusursuz: bulanıklaştırınca WRN50\'nin ısı haritası vida dişlerinde yanıyor. DINOv2 ışık ve bulanıklığa çok daha dayanıklı, fark anlamlı (p = 0,011 ve 0,0001); döndürmede (p = 0,42) ise o da bozuluyor. Otokodlayıcıda bulanıklık tersine alarmı azaltıyor (−0,07): bulanık girdiyi daha kolay yeniden üretiyor.');

  // ---------- 7. Ablasyon ----------
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Sonuçlar' });
  s.addText('ABLASYON · 15 KATEGORİ, TEMİZ TEST', { placeholder: 'kicker' });
  s.addText('Küçük bir banka yetiyor, az veride DINOv2 öne geçiyor', { placeholder: 'title' });
  s.addChart(pres.charts.BAR, [{ name: 'ms / görüntü', labels: ['%1', '%5', '%10 (ana)', '%100'], values: [33, 39, 46, 180] }],
    Object.assign(chartBase(), {
      x: 0.6, y: 1.8, w: 4.2, h: 2.65, barDir: 'col', barGapWidthPct: 55, chartColors: [HEX.dark], showLegend: false,
      title: 'Coreset oranı → süre (ms / görüntü), WRN50', valAxisMinVal: 0, valAxisMaxVal: 200, valAxisMajorUnit: 50, dataLabelFormatCode: '0', dataLabelPosition: 'outEnd',
      objectName: 'Coreset süre grafiği',
    }));
  T(s, 'AUROC dört oranda da ≈ 0,99', { x: 0.6, y: 4.45, w: 4.2, h: 0.25, fontSize: 10, color: C.text2, align: 'center' });
  s.addChart(pres.charts.LINE, [
    { name: 'PatchCore WRN50', labels: ['5', '10', '50', 'tümü'], values: [0.918, 0.939, 0.975, 0.989] },
    { name: 'PatchCore DINOv2', labels: ['5', '10', '50', 'tümü'], values: [0.938, 0.950, 0.968, 0.978] },
  ], Object.assign(chartBase(), {
    x: 5.2, y: 1.8, w: 4.2, h: 2.9, chartColors: [HEX.dark, HEX.orange], lineSize: 2.5, lineDataSymbol: 'circle', lineDataSymbolSize: 7,
    title: 'Eğitim görüntüsü sayısı → image AUROC', showValue: false, valAxisMinVal: 0.9, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.02, valAxisLabelFormatCode: '0.00',
    objectName: 'Örnek sayısı grafiği',
  }));
  card(s, 0.6, 4.85, 8.8, 0.5, 'Blok bulgusu', HEX.card);
  T(s, [{ text: 'DINOv2\'de ara katman daha iyi:  ', options: { bold: true, color: C.accent1 } },
        { text: '9. blok yerelleştirmede ve yanlış alarmda son bloğu geçiyor.', options: { breakLine: true } },
        { text: 'Teste bakarak seçmemek için ana karşılaştırmada önceden sabitlenen son blok kullanıldı.' }],
    { x: 0.75, y: 4.85, w: 8.5, h: 0.5, fontSize: 11, valign: 'middle' });
  s.addNotes('Ablasyonu 15 kategoride, temiz testte yaptık. Soldaki grafik: bankanın %1\'i bile yeterli; AUROC dört oranda da 0,987 ile 0,990 arasında, ama görüntü başına süre 180 ms\'den 33 ms\'ye iniyor. PatchCore makalesindeki bulgu bizde de tutuyor. Sağdaki grafik eğitim görüntüsü sayısı: 5 ve 10 görüntüde DINOv2 önde, veri arttıkça WRN50 öne geçiyor; özellikle dokuda 5 görüntüde DINOv2 0,983, WRN50 0,945. Bu H1 lehine ikinci bir işaret. Alttaki bulgu: DINOv2\'nin 9. bloğu son bloktan belirgin şekilde iyi. Ama bu seçimi test sonucuna bakarak yapmış olacağımız için ana karşılaştırmayı önceden sabitlediğimiz son blokla yaptık; bu bulguyu tartışmada veriyoruz. Katman seçiminde ise doğrulama kümesi ana ayarı seçti.');

  // ---------- 8. Başarısızlık analizi ----------
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Sonuçlar' });
  s.addText('BAŞARISIZLIK ANALİZİ · WRN50', { placeholder: 'kicker' });
  s.addText('İnce kusurlar kaçıyor, parlak kenarlar alarm veriyor', { placeholder: 'title' });
  const pair = (y, a, b, head, body, col) => {
    thumb(s, a, 0.6, y, 1.2, '', '');
    thumb(s, b, 1.9, y, 1.2, '', '');
    T(s, [{ text: head, options: { bold: true, color: col, breakLine: true } }, { text: body }], { x: 3.25, y, w: 1.75, h: 1.2, fontSize: 10.5, valign: 'middle' });
  };
  pair(1.9, 'fn_30.png', 'fn_31.png', 'Kaçırma', 'capsule · scratch\nince, düşük kontrastlı çizik', BAD);
  pair(3.4, 'fp_20.png', 'fp_21.png', 'Yanlış alarm', 'kusursuz capsule + ışık\nürün değil, parlayan arka plan', BAD);
  s.addShape(pres.shapes.LINE, { x: 5.2, y: 1.9, w: 0, h: 2.75, line: { color: C.text1, width: 0.5 }, objectName: 'Ayraç' });
  T(s, 'En çok kaçırılan kusur türleri', { x: 5.45, y: 1.85, w: 3.95, h: 0.25, bold: true, fontSize: 11 });
  s.addChart(pres.charts.BAR, [{ name: 'Kaçırma oranı', labels: ['pill · color', 'pill · crack', 'screw · thread_side', 'capsule · scratch'], values: [100 * 28 / 75, 100 * 30 / 78, 100 * 27 / 69, 100 * 28 / 69] }],
    Object.assign(chartBase(), {
      x: 5.35, y: 2.1, w: 4.05, h: 1.75, barDir: 'bar', barGapWidthPct: 45, chartColors: [HEX.dark], showLegend: false, showTitle: false,
      valAxisMinVal: 0, valAxisMaxVal: 50, valAxisMajorUnit: 10, valAxisLabelFormatCode: '"%"0', dataLabelFormatCode: '"%"0', dataLabelPosition: 'outEnd',
      catAxisLabelFontSize: 10, objectName: 'Kaçırma oranı grafiği',
    }));
  T(s, [
    { text: 'Bazı kaçırmalarda kusur kırpmada kesilmiş: model değil ön işleme hatası.', options: { bullet: { indent: 12 }, breakLine: true } },
    { text: 'Temiz görüntüde bile alarm (carpet %44): doğrulama–test kayması.', options: { bullet: { indent: 12 } } },
  ], { x: 5.45, y: 3.95, w: 3.95, h: 0.85, fontSize: 10.5, paraSpaceAfter: 4 });
  T(s, 'Sol: görüntü (yeşil çizgi kusur sınırı), sağ: WRN50 ısı haritası', { x: 0.6, y: 4.72, w: 4.4, h: 0.22, fontSize: 9, color: C.text2 });
  s.addNotes('Başarısızlık analizini WRN50 üzerinde yaptık. Kaçırmalar ince ve düşük kontrastlı kusurlarda toplanıyor: kapsül çizikleri, vida dişleri, hap çatlakları ve renk lekeleri; en kötüsünde kusurların %41\'i kaçıyor. Üstteki örnekte kapsüldeki ince çizik ısı haritasında hiç seçilmiyor. Alttaki örnek bir yanlış alarm: kusursuz kapsülde ışık artınca ürün değil arka planın parlayan kenarı yüksek skor alıyor. 243 kaçırmanın 29\'unda kusur, 224 piksellik merkez kırpmada kısmen kesilmiş; bunlar modelin değil ön işlemenin hatası. Bir de temiz test görüntülerinde bile carpet\'te %44 alarm var: doğrulama ve test arasındaki kayma, H2\'de neden artışı ölçtüğümüzü açıklıyor.');

  // ---------- 9. Demo ----------
  pres.addSection({ title: 'Demo ve sonuç' });
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Demo ve sonuç' });
  s.addText('CANLI DEMO', { placeholder: 'kicker' });
  s.addText('Tek görüntü, üç yöntem, tek karar', { placeholder: 'title' });
  const demoRow = (y, head, files, labs) => {
    T(s, head, { x: 0.6, y, w: 1.45, h: 1.25, fontSize: 10.5, valign: 'middle' });
    files.forEach((f, k) => {
      const [l, sb, bad] = labs[k];
      thumb(s, f, 2.1 + k * 1.42, y, 1.25, l, sb, bad ? BAD : undefined);
    });
  };
  demoRow(1.85, [{ text: 'Yağ lekesi', options: { bold: true, breakLine: true } }, { text: 'tile, kusurlu' }], ['oil_0.png', 'oil_1.png', 'oil_2.png', 'oil_3.png'],
    [['Görüntü', 'yeşil: kusur'], ['WRN50', 'yakaladı'], ['DINOv2', 'yakaladı'], ['Otokodlayıcı', 'kaçırdı', true]]);
  demoRow(3.55, [{ text: 'Döndürme 5°', options: { bold: true, breakLine: true } }, { text: 'tile, kusursuz' }], ['rot_10.png', 'rot_11.png', 'rot_12.png', 'rot_13.png'],
    [['Görüntü', 'döndürülmüş'], ['WRN50', 'alarm yok'], ['DINOv2', 'yanlış alarm', true], ['Otokodlayıcı', 'alarm yok']]);
  card(s, 7.85, 1.85, 1.55, 3.4, 'Demo notu');
  T(s, [
    { text: 'Colab\'da', options: { bold: true, breakLine: true, fontFace: THEME.headFontFace, fontSize: 12 } },
    { text: 'demo(yol, değişim)', options: { fontFace: 'Consolas', fontSize: 9.5, breakLine: true } },
    { text: 'Modeller tam koşudaki ayarlarla canlı kurulur; kararlar kayıtlı sonuçla aynı.' },
  ], { x: 7.97, y: 1.95, w: 1.35, h: 3.2, fontSize: 10, paraSpaceAfter: 6 });
  s.addNotes('Demoyu Colab\'da canlı gösteriyoruz; modeller tam koşudaki ayarlarla sıfırdan kuruluyor ve verdikleri kararlar kayıtlı sonuçlarla birebir aynı. Üst satırda kusurlu bir fayans: iki PatchCore modeli yağ lekesini yakalıyor, ısı haritalarının tepesi lekenin üstünde; otokodlayıcı kaçırıyor. Alt satırda kusursuz bir fayansı 5 derece döndürüyoruz: WRN50 ve otokodlayıcı alarm vermiyor, DINOv2 yanlış alarm veriyor; ısısı görüntünün kenarında. Bu, Tablo 2\'deki DINOv2\'nin döndürmeye duyarlılığının tek görüntüdeki karşılığı. Demo komutları: demo(\'tile/test/oil/009.png\') ve demo(\'tile/test/good/014.png\', \'rotation\'). Yedek örnek: demo(\'screw/test/good/032.png\', \'blur\').');

  // ---------- 10. Sonuç ----------
  s = pres.addSlide({ masterName: 'ICERIK', sectionTitle: 'Demo ve sonuç' });
  s.addText('SONUÇ', { placeholder: 'kicker' });
  s.addText('AUROC yetmez, eşikteki davranış da raporlanmalı', { placeholder: 'title' });
  [
    ['Sabit eşik kırılgan.', 'AUROC yüksek kalsa da zararsız bir değişim yanlış alarmı 7 katına çıkarabiliyor (WRN50, bulanıklık).'],
    ['Doğru omurga değişime bağlı.', 'DINOv2 ışık ve bulanıklığa dayanıklı, döndürmeye değil; nesnelerde WRN50 önde, az veride DINOv2.'],
    ['Sınırlılık ve öneri.', 'Sentetik val doygun, az normal test görüntüsü, tek veri seti. Değişime duyarlı eşik, DINOv2 ara blokları, daha zor sentetik kusur.'],
  ].forEach(([h, t], k) => {
    const y = 1.9 + k * 0.98;
    T(s, '0' + (k + 1), { x: 0.6, y, w: 0.6, h: 0.45, fontFace: THEME.headFontFace, fontSize: 20, color: C.accent1 });
    T(s, [{ text: h + ' ', options: { bold: true } }, { text: t }], { x: 1.2, y: y + 0.02, w: 4.7, h: 0.9, fontSize: 12 });
  });
  card(s, 6.2, 1.9, 3.2, 2.2, 'Görev dağılımı');
  T(s, [
    { text: 'Görev dağılımı', options: { bold: true, breakLine: true, fontFace: THEME.headFontFace, fontSize: 13 } },
    { text: 'Ahmed Faruk Er', options: { bold: true, breakLine: true } },
    { text: 'Veri ve değişimler, skor ve metrikler, otokodlayıcı, DINOv2 koşuları, ablasyon, birleşik notebook, demo', options: { breakLine: true } },
    { text: 'İrem Duman', options: { bold: true, breakLine: true } },
    { text: 'Öznitelik çıkarma, hafıza bankası ve coreset, WRN50 koşuları, sonuç tabloları, istatistik testleri, başarısızlık analizi' },
  ], { x: 6.35, y: 2.0, w: 2.95, h: 2.05, fontSize: 10.5, paraSpaceAfter: 4 });
  s.addImage({ data: cubeIconOrange, x: 6.2, y: 4.62, w: 0.34, h: 0.39, objectName: 'Anomali küpü' });
  T(s, 'Teşekkürler · Sorular?', { x: 6.65, y: 4.6, w: 2.75, h: 0.42, fontFace: THEME.headFontFace, fontSize: 16, color: C.accent1, valign: 'middle' });
  s.addNotes('Özetle: anomali tespitinde yalnızca AUROC raporlamak yanıltıcı; sahada karar bir eşikle veriliyor ve zararsız değişimler bu eşiği bozabiliyor. Hangi omurganın daha dayanıklı olduğu değişimin türüne bağlı. Sınırlılıklarımız: sentetik doğrulama kümesi doygun, bazı kategorilerde normal test görüntüsü az, tek veri seti kullandık. Gelecekte değişime duyarlı bir eşik, DINOv2\'nin ara blokları ve daha zor sentetik kusurlar denenebilir. Sağda görev dağılımımız var. Teşekkürler, sorularınızı alabiliriz.');

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log('Yazıldı:', OUT);
}
main().catch((e) => { console.error(e); process.exit(1); });
