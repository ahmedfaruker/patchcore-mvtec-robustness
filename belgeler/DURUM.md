# Proje durumu: nerede kaldık?

**Son güncelleme:** 13 Aralık 2026 (notebook teslime hazır: Colab'da demo dahil hatasız çalıştı, bütün sayılar bağımsız olarak doğrulandı)
**Teslim:** 13 Aralık 22.00 (rapor + sunum + notebook, Classroom)
**Sunum kurası:** 9 Aralık. Sunumlar 17 veya 24 Aralık'ta.

Ayrıntılı görev listesi `PatchCore_Proje_iş_akışı_guncel.docx` dosyasında, ortak arayüz `README.md` dosyasında.

## Teslim özeti (13 Aralık)

- **Classroom'a yüklenecekler `teslim/` klasöründe:** asıl dosya `BIL458_Proje_AhmedFarukEr_IremDuman_tam_kosu.ipynb` (tam koşu, aşağıdaki maddeye bkz.), yedeği `BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb` (21.009.760 bayt; Windows'ta ~20 MB görünür). 144 hücre, 74 kod hücresi Colab T4'te sırayla ve hatasız çalıştı, çıktıları içinde. Adı değiştirilebilir; kod kendi dosya adını kullanmıyor. `notebooks/BIL458_Proje.ipynb` aynı kodun **çıktısız** hali (0,3 MB), yüklenmez. `notebooks/eski/` altındaki `_colab2_demosuz` ve `_colab_ilk_calistirma` eski koşuların yedekleri. Sunum: `teslim/BIL458_Sunum.pptx` ve `.pdf` (`tools/build_sunum.js` üretir). Klasör yapısı 13 Aralık'ta düzenlendi, bkz. README §1.
- **Drive'daki `results.zip`** (dosya kimliği `1HUSpTP5MlBsU4gJBjYE9NKhSj2jdeAjh`) not verilene kadar silinmemeli, taşınmamalı, paylaşımı kapatılmamalı. Notebook kayıtlı sonuçları oradan indiriyor.
- **Kayıtlı sonuçlar neden kullanılıyor:** Tam deneyler (15 kategori × 3 yöntem × 4 koşul × 3 tohum + ablasyon) T4'te ~5 saat. Varsayılan `RUN_EXPERIMENTS = False` iken ham sonuçlar zip'ten gelir ve tablolar, şekiller, testler bunlardan yeniden üretilir. `True` yapılınca her şey aynı kodla baştan koşar. Varsayılan ayarda da gerçek hesap var: GPU'da carpet'te iki PatchCore bankası ve otokodlayıcı canlı kuruluyor, demo modelleri sıfırdan kuruyor (kayıtlı sonuçlarla 18 satırın hepsi aynı), birim testleri omurgaları indirip çalıştırıyor. Ödev ölçütü ("baştan sona çalışma, tekrar üretilebilirlik") bu şekilde karşılanıyor. Sunumda sorulursa ikimiz de bunu anlatabilmeliyiz.
- **Hipotezlerin sonucu:**
  - Hipotez 1 (DINOv2 dokuda görece iyi) **kısmen** destekleniyor. Image AUROC'ta DINOv2 − WRN50 farkı dokuda +0,003, nesnede −0,019; fark anlamlı (Mann–Whitney p = 0,037). PRO'da anlamlı değil (p = 0,31). DINOv2 dokuda WRN50'yi geçmiyor, yetişiyor; nesnede geride (kusur türü düzeyinde p = 0,002). Genel başarımda iki omurga arasında anlamlı fark yok (p = 0,17 / 0,11).
  - Hipotez 2 (zararsız değişim sabit eşikte yanlış alarmı artırır) **destekleniyor**, büyüklüğü omurgaya göre değişiyor. WRN50: +0,11 / +0,37 / +0,69 (ışık / döndürme / bulanıklık). DINOv2 ışık ve bulanıklığa dayanıklı (+0,03 / +0,07; fark anlamlı, p = 0,011 / 0,0001), döndürmede o da bozuluyor (+0,45, fark anlamlı değil). Otokodlayıcıda bulanıklık yanlış alarmı azaltıyor (−0,07).
- **Tam koşu sürümü** `notebooks/BIL458_Proje_tam_kosu.ipynb` (`RUN_EXPERIMENTS = True` varsayılan, `tools/build_tam_kosu.py` üretir; koddaki tek fark bayrak satırı). 13 Aralık'ta yerelde sahte veriyle, CPU'da ve model hesapları ucuz taklitlerle sınandı (amaç kontrol akışı, sayılar anlamsız). Bütün koşular (otokodlayıcı, WRN50, DINOv2, 420 ablasyon) baştan koşuldu, dosyalara yazıldı, tablolar, testler ve ablasyon özeti bunlardan üretildi. Tek duruş Bölüm 8.4'teki yanlış alarm şekli: hücre örnek olarak temiz wood ve carpet görüntüsünde yanlış alarm seçiyor, sahte veride hiç yoktu. Gerçek veride var (carpet %44, wood %37), kod hatası değil. Kalan hücreler bu taze sonuçlarla ayrıca çalıştırıldı: hatasız; 29/29 birim testi geçti, demo çalıştı. **Sonuç (13 Aralık öğlen):** Ahmet bu sürümü Colab T4'te gerçek veriyle baştan koştu: 74/74 kod hücresi sırayla ve hatasız, 29/29 birim testi geçti, demo çalıştı. Sonuç tabloları ve istatistik testleri önceki kayıtlı koşuyla birebir aynı; koşu kayıtlarındaki 557 satır da `results/` altındaki CSV'lerle eşleşti. Yalnız süreler farklı (coreset'siz 160 ms, %10 bankada 42 ms; önceki 180 ve 46). Gönderilecek dosya `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_tam_kosu.ipynb`: aynı çıktılar, yalnız 6 markdown hücresinde süre notları ve kapak notu güncellendi. Yedek: `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb`. Çalıştırılmış orijinal `notebooks/BIL458_Proje_tam_kosu.ipynb`, çıktısız hali `notebooks/eski/` altında. Dikkat: `tools/build_tam_kosu.py` yeniden çalıştırılırsa `notebooks/` altındaki çalıştırılmış dosyanın üzerine çıktısız sürümü yazar.
- **Kapak:** Ahmed Faruk Er (23120205041), İrem Duman (24120205043).

---

## Tamamlananlar

| Adım | Kim | Ne yapıldı |
|---|---|---|
| 1.1 | İ | Drive klasör ağacı kuruldu ve paylaşıldı |
| 1.2 | İ | `01_backbone_patchcore.ipynb` iskeleti hazır: Drive bağlama, seed, GPU kontrolü |
| 1.3 | A | MVTec AD otomatik iniyor (~3–4 dk). Resmi ayrım makaleyle birebir tutuyor; maske sorunu ve train–test sızıntısı yok |
| 1.4 | A | Işık, döndürme ve bulanıklık bozulmaları yazıldı (3 şiddet; ana deneylerde 2. seviye). Tüm kontroller geçti |
| 1.5 | A + İ | `src/interface.py` ve `README.md`: tensör boyutları, fonksiyon imzaları, sonuç dosyası formatı. İrem omurga boyutlarını kesinleştirdi: WRN50 28×28×1536, DINOv2 16×16×384 |
| 1.6 | A | Doğrulama kümesi ayrıldı: 3.267 train / 362 val / 1.725 test |
| 2.1 | İ | `src/features.py`: `load_backbone`, `extract_features`. Gerçek carpet görüntülerinde iki omurgada da doğru boyutlar çıktı |
| 2.2 | İ | `src/memory_bank.py`: `kcenter_greedy` (128 boyuta rastgele izdüşüm, seed'e bağlı ilk merkez), `build_memory_bank`. Carpet'te banka 19.756 yama, beklenen boyutla aynı |
| 2.3 | A | `src/scoring.py` (03'ten): `knn_patch_scores`, `anomaly_maps`, `image_scores`, `score_patchcore`. 4 birim testi geçti; gerçek veriyle carpet ön denemesi yapıldı (aşağıda) |
| 2.4 | A | `src/metrics.py` (03'ten): `select_threshold`, `pro_curve`, `pro_score`, `evaluate`, `measure_ms`. 5 test geçti (elle hesaplanan AUROC/FPR/TPR/PRO, kaba kuvvet PRO eğrisi); carpet'te eşik val'den seçilerek metrikler hesaplandı (aşağıda) |
| 2.5 | A | 29 birim testi (`03`'te tek hücre), 7 modülün hepsi; Colab'da 29/29 geçti. Rapordaki yeri: "Test Süreçleri ve Etik" bölümü |
| 3.1 | A | `src/baseline.py` (02'den): evrişimli otokodlayıcı, 15 kategori × 3 tohum = 45 koşu (temiz + 3 bozulma), T4'te ~65 dk. Sonuçlar `metrics.csv` / `image_scores.csv` içinde `method = autoencoder`; kayıp eğrileri `results/ae_history.csv` (aşağıda) |
| 2.6 | İ (A kontrol edecek) | `01`'de carpet + bottle, WRN50, tohum 42, uçtan uca (öznitelik → banka → skor → metrik → `results/deneme_26/`), 8 satır. Carpet 2.3/2.4 ön denemesiyle birebir aynı çıktı (image AUROC 0,988, pixel AUROC 0,987, PRO 0,938, temiz FPR 0,46). Bottle: AUROC 1,000, PRO 0,933, temiz FPR 0,00 |
| 3.2 | İ | `01`'de PatchCore WRN50 (`layer2+layer3`, %10 coreset), 15 kategori × 3 tohum × (temiz + 3 bozulma) = 180 satır, `results/patchcore_wrn50/` içinde (`metrics.csv`, `image_scores.csv` val + test, `patch_scores/`). 180 satır ve NaN kontrolü geçti. Özet aşağıda |
| 3.3 | A | `01`'in Ahmet'teki kopyasında (`01_backbone_patchcore_dinov2_A.ipynb`, hücre A + B + yeni hücre E), İrem'in `run_patchcore_grid` fonksiyonuyla PatchCore DINOv2 (`dinov2_vits14`, `last`, %10 coreset), 15 kategori × 3 tohum × (temiz + 3 bozulma) = 180 satır, `results/patchcore_dinov2/`, T4'te ~40 dk. 180 satır, NaN, tekrar kontrolü geçti; carpet s42 2.4 ön denemesiyle birebir aynı. Özet aşağıda |
| 3.4 | A | `src/ablation.py` (02'den), 5 birim testi geçti. 15 kategori × 28 ayar = 420 koşu, yalnızca temiz test, `results/ablation/` (`metrics.csv`, `image_scores.csv` val + test, `val_selection.csv`, `ablation_summary.csv`), T4'te ~2 saat (bir kez kesildi, kaldığı yerden devam etti). 420 satır, tekrar yok; ana ayarlar 3.2/3.3 tohum 42 sonuçlarıyla 15 kategoride birebir aynı (fark 0). Seçim sentetik kusurlu val ile. Şekil `figures/fig_ablation.png`. Özet aşağıda |
| 3.5 | A + İ | Tüm ham skorlar ortak formatta `results/`'ta (3.1 kök klasör, 3.2 `patchcore_wrn50/`, 3.3 `patchcore_dinov2/`, 3.4 `ablation/`, 2.6 `deneme_26/`). Denetim (11 Aralık, Ahmet): sütunlar `interface.py` ile aynı, satır sayıları tam (180/180/180/420/8), tekrar ve NaN yok, izin verilen değerler dışında değer yok; her koşunun test görüntüleri veri indeksiyle birebir aynı; image AUROC, eşik, FPR ve TPR kayıtlı görüntü skorlarından yeniden hesaplanınca `metrics.csv` ile aynı (fark ≤ 1e-14); 368 yama skoru dosyasının hepsi var, boyutları doğru, yolları ve en yüksek değerleri `image_scores.csv` ile tutarlı. Otokodlayıcı ve ablasyonda yama skoru bilerek yok |
| 4.1 | İ | `04_analiz.ipynb` (Adım 0–8): üç yöntemin (otokodlayıcı, PatchCore WRN50, PatchCore DINOv2) 540 satırı birleştirildi (180 + 180 + 180, NaN yok). Ortalama ± std 3 tohum arasında (önce her tohumda 15 kategori ortalaması, sonra tohumlar arası). Tablolar `results/tables/` altında: `tablo1_genel.csv`, `tablo2_fpr_artisi.csv`, `tablo3_kategori_temiz.csv`. Şekiller: `fig_corruption_drop`, `fig_texture_object`, `fig_fpr_heatmap`. Ablasyon eğrisi zaten `fig_ablation.png` (yeniden çizilmedi). Özet aşağıda |
| 4.2 | İ (A'ya haber verilecek) | `04_analiz.ipynb` (Adım 9–12), karar "Alınan kararlar"da. Ana test 15 kategoride eşleştirilmiş Wilcoxon; doku–nesne için Mann–Whitney; kusur türü düzeyinde Wilcoxon (doku 25 çift, nesne 48 çift). Çıktılar `results/tables/` altında: `wilcoxon_ana.csv`, `wilcoxon_fpr_artisi.csv`, `mannwhitney_doku_nesne.csv`, `wilcoxon_kusur_turu.csv`, `kusur_turu_auroc.csv`. Özet aşağıda |
| 4.3 | İ | `04_analiz.ipynb` (Adım 13–19): WRN50 ve DINOv2 test skorları eşiklerle birleştirildi, FN ve FP tabloları, kırpma bağlantısı, iki şekil: `fig_failure_fn.png`, `fig_failure_fp.png`. Tablolar: `fn_kusur_turu_wrn50.csv`, `fn_goruntuler_wrn50.csv`, `fp_kategori_bozulma.csv`. Özet aşağıda |

Carpet ön denemesi (2.3 + 2.4, tek tohum, temiz test; resmi sonuç değil, sağlık kontrolü):

| Omurga | Banka (%10 coreset) | Banka süresi | Image AUROC | Pixel AUROC | PRO | FPR@eşik | TPR@eşik | Çıkarım |
|---|---|---|---|---|---|---|---|---|
| WideResNet-50 | 19.756 × 1536 | 62 sn | 0,988 | 0,987 | 0,938 | 0,46 | 0,99 | ~100 ms/görüntü |
| DINOv2 ViT-S/14 | 6.451 × 384 | 19 sn | 0,998 | 0,988 | 0,942 | 0,07 | 0,99 | ~60 ms/görüntü |

- 2.4 koşusunda AUROC'lar 2.3'teki değerlerle birebir aynı çıktı, yani aynı tohumla sonuçlar tekrarlanabilir.
- **Önemli bulgu (eşik):** WRN50'de normal **test** görüntüleri, normal **val** görüntülerinden belirgin biçimde yüksek skor alıyor (val ≈ 10–11,5; normal test ≈ 10–14). Bu yüzden val'den seçilen eşikte, bozulma olmadan bile normal test görüntülerinin %46'sı alarm veriyor. DINOv2'de bu kayma çok daha küçük (%7).
  - Val, eğitim klasöründen ayrıldığı için test görüntüleriyle aynı çekim koşullarını paylaşmıyor olabilir. Bu da küçük çaplı bir "laboratuvar → saha" kaymasıdır, yani Hipotez 2'nin konusuyla doğrudan ilgili.
  - Sonuç: Hipotez 2'de yalnızca bozulmalı FPR değil, **FPR artışı (bozulmalı − temiz, aynı eşikle)** raporlanmalı. Temiz FPR de tabloda ayrıca verilmeli.
  - 2.6'da bottle'da bu kayma yok (temiz FPR 0,00); 3.2 sonuçlarına göre kayma kategoriye bağlı (aşağıda).
- Metrik hesabı (pixel AUROC + PRO) carpet'te yaklaşık 4 sn sürüyor.
- Şekil: `figures/fig_metrics_sanity_carpet.png` (PRO eğrileri ve eşiğe göre skor dağılımları).

- WRN50 sonucu PatchCore makalesindeki carpet değerleriyle uyumlu, yani zincir doğru çalışıyor.
- DINOv2'nin dokuda daha iyi çıkması Hipotez 1 yönünde ilk bir işaret. Ama tek kategori ve tek tohum; sonuç sayılmaz.
- Kaçırılan örnek: `metal_contamination` (çok küçük kusur) iki omurgada da normal görüntü düzeyinde skor aldı. 4.3'teki başarısızlık analizi için iyi bir aday.
- DINOv2'nin ısı haritaları daha kaba (16×16 ızgara), WRN50'ninki daha ince (28×28 ızgara).
- Şekil: `figures/fig_scoring_sanity_carpet.png`.

Otokodlayıcı temel çizgisi (3.1, 3 tohum ortalaması):

| | Image AUROC | Pixel AUROC | PRO | FPR temiz | FPR ışık | FPR döndürme | FPR bulanık |
|---|---|---|---|---|---|---|---|
| 15 kategori | 0,815 | 0,870 | 0,745 | 0,08 | 0,37 | 0,46 | 0,01 |
| Doku (5) | 0,866 | | 0,758 | 0,17 | 0,48 | 0,27 | 0,02 |
| Nesne (10) | 0,790 | | 0,739 | 0,03 | 0,32 | 0,55 | 0,00 |

- Karşılaştırma için carpet: otokodlayıcı image AUROC 0,697; PatchCore WRN50 0,988, DINOv2 0,998. PatchCore değerleri yalnızca carpet'teki tek tohumlu ön denemeden (2.3/2.4); 15 kategorilik PatchCore karşılaştırması 3.2/3.3 koşularından sonra yapılacak. Otokodlayıcı değerleri literatürdeki AE sonuçlarıyla uyumlu (Bergmann ve ark. 2019).
- En iyi kategoriler: toothbrush 0,99, hazelnut 0,98, wood 0,98, grid 0,97. En zayıf: cable 0,55, metal_nut 0,57, transistor 0,61 (çok renkli, karmaşık yapılı nesneler).
- Tohumlar arası sapma küçük (image AUROC std ≤ 0,03).
- **Döndürme:** bottle, capsule, pill, toothbrush ve zipper'da normal görüntülerin hepsi alarm veriyor (FPR 1,00). Otokodlayıcı pikselleri birebir geri üretmeye çalıştığı için hizası bozulan nesneyi kusur sanıyor.
- **Bulanıklık:** yanlış alarmı artırmıyor, tersine her şeyi daha kolay geri üretilebilir hale getirip kusurları da gizliyor (carpet TPR 0,65 → 0,38). Hipotez 2 için ilginç bir karşıt örnek.
- **Temiz FPR leather (0,57) ve carpet (0,29) için yüksek.** PatchCore WRN50'de görülen val/test kayması otokodlayıcıda da var, yani bu kayma veride, modelde değil.
- Kayıp eğrileri: tile ve cable'da val kaybı bir noktadan sonra artıyor (aşırı öğrenme). En iyi val ağırlıkları seçildiği için sonuçlar etkilenmiyor; raporda öğrenme eğrisi şekli olarak kullanılabilir.
- Carpet `hole` örneği: görüntü eşiği geçiyor ama haritanın tepesi deliğin üstünde değil. 4.3 başarısızlık analizi için aday.
- Şekiller: `figures/fig_ae_carpet.png`, `figures/fig_ae_loss_curves.png`.

PatchCore WRN50 (3.2, 15 kategori × 3 tohum, %10 coreset, sabit temiz-val eşiği; ortalamalar):

| Koşul | Image AUROC | Pixel AUROC | PRO | FPR | TPR |
|---|---|---|---|---|---|
| Temiz | 0,989 | 0,978 | 0,916 | 0,113 | 0,953 |
| Işık | 0,966 | 0,967 | 0,873 | 0,225 | 0,976 |
| Döndürme | 0,963 | 0,971 | 0,884 | 0,484 | 0,975 |
| Bulanıklık | 0,943 | 0,962 | 0,870 | 0,798 | 0,993 |

- Temiz image AUROC 0,989; otokodlayıcı temel çizgisi 0,815 (pixel AUROC 0,978 / 0,870, PRO 0,916 / 0,745). Kategori değerleri PatchCore makalesindeki WRN50 sonuçlarıyla uyumlu.
- **Hipotez 2'nin ana bulgusu:** bozulmada sıralama kalitesi (AUROC) yalnızca 2–5 puan düşüyor, ama sabit eşikte yanlış alarm oranı 0,11 → 0,23 (ışık), 0,48 (döndürme), 0,80 (bulanıklık) oluyor. Skorlar normal görüntülerde de topluca yukarı kayıyor. Bulanıklıkta TPR da yükseliyor (0,953 → 0,993), yani model her şeye alarm veriyor.
- **Otokodlayıcıyla karşıtlık:** otokodlayıcıda bulanıklık yanlış alarmı artırmıyordu (FPR 0,01) ve kusurları gizliyordu; PatchCore'da bulanıklık en yıkıcı bozulma (FPR 0,80). Işıkta ve döndürmede iki yöntem de FPR artıyor (otokodlayıcı 0,37 ve 0,46; PatchCore 0,23 ve 0,48).
- **Temiz FPR kategoriye bağlı** (val/test kayması): carpet 0,39–0,46, wood 0,32–0,42, toothbrush 0,17–0,42, leather 0,12–0,16, metal_nut 0,09–0,14, cable 0,05–0,10, grid 0,05; bottle, hazelnut 0,00; pill, screw, tile, transistor, zipper ≤ 0,08. Kayma yalnızca dokularda değil (tile ve grid düşük); `wood`, `carpet`, `leather`, `toothbrush`'te belirgin.
- **Bozulma etkisi kategoriye göre çok farklı:** capsule ışıkta 0,04 → 0,87; grid ışıktan etkilenmiyor (0,05 → 0,05) ama döndürmede 0,95; hazelnut döndürmeye neredeyse dayanıklı (0,00–0,03); tile döndürmeye (0,00–0,03) ve bulanıklığa (0,06) dayanıklı; zipper döndürmede 0,84–0,94; carpet ve leather'da döndürmede ve bulanıklıkta FPR 1,00 (carpet döndürme 0,75–0,96).
- **PRO en düşük kategoriler:** tile (0,807), wood (0,860), toothbrush (0,865–0,869). Image AUROC en düşük: pill (0,944–0,961), capsule (0,970–0,975).
- **Dikkat:** normal test görüntüsü az olan kategorilerde FPR kaba ve oynak (bottle 20, toothbrush 12 normal test görüntüsü), kategori başına FPR yorumlanırken ve ortalamalarda bu belirtilmeli.
- **inference_ms:** öznitelik çıkarma (görüntü yükleme ve bozulma dahil) kategori × bozulma başına bir kez, skorlama + harita her tohum için ayrı ölçülüp toplandı.
- Kod `01` notebook'unda: hücre A (kurulum), B (`collect_split_feats`, `run_patchcore_grid`), C (2.6), D (3.2). `src/`'ye yazılmadı; 5.1 birleştirmede `01`'in bu hücreleri de alınmalı.

PatchCore DINOv2 (3.3, aynı koşullar; ortalamalar):

| Koşul | Image AUROC | Pixel AUROC | PRO | FPR | TPR |
|---|---|---|---|---|---|
| Temiz | 0,978 | 0,969 | 0,882 | 0,139 | 0,921 |
| Işık | 0,977 | 0,967 | 0,874 | 0,168 | 0,924 |
| Döndürme | 0,891 | 0,952 | 0,839 | 0,592 | 0,955 |
| Bulanıklık | 0,974 | 0,964 | 0,869 | 0,205 | 0,925 |

WRN50 ile DINOv2 karşılaştırması (temiz, 3 tohum ortalaması):

| Grup | Image AUROC WRN50 / DINOv2 | PRO WRN50 / DINOv2 | Temiz FPR WRN50 / DINOv2 | Çıkarım (ms) WRN50 / DINOv2 |
|---|---|---|---|---|
| 15 kategori | 0,989 / 0,978 | 0,916 / 0,882 | 0,11 / 0,14 | 83 / 62 |
| Doku (5) | 0,990 / 0,993 | 0,896 / 0,892 | 0,21 / 0,19 | 86 / 68 |
| Nesne (10) | 0,989 / 0,970 | 0,926 / 0,878 | 0,07 / 0,12 | 82 / 60 |

- **Hipotez 1 (ilk bakış, test yapılmadı):** Yön doğru ama fark küçük. Dokuda DINOv2 biraz önde (+0,003; carpet +0,010, tile +0,006, grid +0,007, wood −0,006, leather 0). Nesnede açıkça geride (−0,019; screw −0,077, transistor −0,046, cable −0,028). Yani DINOv2'nin göreli avantajı dokuda (fark-farkı +0,022), ama dokuda iki omurga da tavana yakın (0,99). Anlamlılık 4.2'deki testle söylenecek.
- **PRO'da DINOv2 nesnelerde zayıf:** screw 0,95 → 0,77, transistor 0,95 → 0,78, zipper 0,93 → 0,84. 16×16 ızgara ince/küçük kusurları kaba yerelleştiriyor (2.3'teki gözlemle uyumlu).
- **Hipotez 2: FPR artışı (bozulmalı − temiz, aynı eşik):**

  | Bozulma | WRN50 | DINOv2 |
  |---|---|---|
  | Işık | +0,11 | +0,03 |
  | Döndürme | +0,37 | +0,45 |
  | Bulanıklık | +0,69 | +0,07 |

  DINOv2 fotometrik değişimlere (ışık, bulanıklık) çok daha dayanıklı; WRN50'nin en büyük zaafı olan bulanıklık DINOv2'de neredeyse etkisiz. Geometrik değişimde (döndürme) ise DINOv2 de bozuluyor, AUROC'u da düşüyor (0,978 → 0,891); WRN50'de AUROC düşüşü 0,026. Leather ve grid'de döndürme FPR 1,00, toothbrush'ta 1,00.
- **Temiz FPR (val/test kayması) omurgaya göre değişiyor:** carpet WRN50 0,44 / DINOv2 0,07; grid 0,05 / 0,41; toothbrush 0,28 / 0,61; capsule 0,04 / 0,17; wood iki omurgada da ~0,37. Yani kayma bir yandan veride, bir yandan omurganın neye duyarlı olduğunda.
- **Hız ve bellek:** DINOv2 banka 3 kat küçük (384 boyut, 16×16 ızgara) ve görüntü başına yaklaşık %25 hızlı.

Ablasyonlar (3.4, 15 kategori, temiz test; katman/blok/coreset tohum 42, örnek sayısı 3 tohum ortalaması; kalın: ana ayar):

| Eksen | Ayar | Sentetik val AUROC | Test image AUROC | Test PRO | FPR@eşik | ms/görüntü | Banka |
|---|---|---|---|---|---|---|---|
| WRN50 katman | `layer2` | 0,999 | 0,988 | 0,930 | 0,09 | 21 | 17,1k |
| | `layer3` | 0,998 | 0,978 | 0,869 | 0,14 | 16 | 4,3k |
| | `layer1+layer2` | 1,000 | 0,988 | **0,934** | 0,11 | 27 | 17,1k |
| | **`layer2+layer3`** | 0,999 | **0,989** | 0,916 | 0,11 | 46 | 17,1k |
| DINOv2 blok | `block6` | 1,000 | 0,980 | 0,915 | 0,09 | 14 | 5,6k |
| | `block9` | 1,000 | **0,984** | **0,927** | **0,06** | 15 | 5,6k |
| | **`last`** | 1,000 | 0,978 | 0,883 | 0,15 | 14 | 5,6k |
| WRN50 coreset | 0,01 | 0,999 | 0,987 | 0,912 | 0,11 | 33 | 1,7k |
| | 0,05 | 0,999 | 0,989 | 0,917 | 0,10 | 39 | 8,5k |
| | **0,1** | 0,999 | 0,989 | 0,916 | 0,11 | 46 | 17,1k |
| | 1,0 (coreset yok) | 0,999 | **0,990** | 0,915 | 0,11 | 180 | 170,8k |
| Örnek sayısı WRN50 / DINOv2 | 5 | 0,984 / 0,997 | 0,918 / **0,938** | 0,854 / 0,856 | | | |
| | 10 | 0,994 / 0,999 | 0,939 / **0,950** | 0,874 / 0,862 | | | |
| | 50 | 0,999 / 1,000 | **0,975** / 0,968 | 0,907 / 0,877 | | | |
| | **tümü** (ort. 217) | 0,999 / 1,000 | **0,989** / 0,978 | 0,916 / 0,883 | | | |

- **Val seçimi ve test:** WRN50 katmanında val'in seçtiği `layer2+layer3` testte de en iyi, yani ana ayar val'le de doğrulandı. DINOv2'de val `block6`'yı seçti, testte en iyisi `block9`. Coreset'te val kuralı en küçük oranı (0,01) seçti, testte en iyisi 1,0; ama dört oran arasındaki fark yalnızca 0,004.
- **Sentetik val doygun, sınırlılık olarak yazılmalı:** 420 koşunun %82'sinde sentetik val image AUROC 1,000. CutPaste tarzı kusurlar MVTec'in ince kusurlarından çok daha kolay. Sentetik val ile test image AUROC arasında Spearman yalnızca 0,14 (150 nokta, kategori × ayar); val PRO ile test PRO arasında −0,04. Yani sentetik val bariz kötü ayarı eler (5 örnekli screw'da val de düşüyor) ama iyi ayarları birbirinden ayıramıyor. Sunumda yöntem olarak anlatılıp bu sonuçla birlikte verilmeli. Öneri bölümüne daha zor sentetik kusur (ör. Perlin gürültüsü, DRAEM) yazılabilir.
- **WRN50 katman:** `layer2+layer3` image AUROC'ta en iyi ama fark küçük (`layer2` 0,988). Yerelleştirmede (PRO) ince katmanlar daha iyi: `layer1+layer2` 0,934, `layer2` 0,930, ana ayar 0,916. Dokuda bu fark büyük (PRO 0,931 / 0,895). `layer3` tek başına en kötü (14×14 ızgara, PRO 0,869). Çözünürlük yerelleştirmeyi doğrudan etkiliyor.
- **DINOv2 blok, önemli bulgu:** Ara bloklar son bloktan daha iyi. `block9` image AUROC 0,984, PRO 0,927 (son blok 0,883), temiz FPR 0,06 (son blok 0,15). PRO'da `block9` 15 kategorinin 14'ünde son bloktan iyi (en çok tile 0,76 → 0,89, transistor 0,78 → 0,92, toothbrush 0,86 → 0,92). Son blok anlamsal (sınıf) bilgisine, ara bloklar yerel dokuya daha yakın; bu, WRN50'de ara katmanların kullanılmasıyla aynı mantık.
  - **Hipotez 1 açısından:** `block9` ile dokuda DINOv2 0,997, WRN50 0,990 (fark +0,007; son blokla +0,003). Nesnede 0,977 / 0,988. Yani ara blokla Hipotez 1 yönündeki fark büyüyor. Ama `block9` val ile değil test ile seçilmiş olur, ana sonuç olarak kullanılmamalı. Ana karşılaştırma önceden sabitlenen son blokla kalıyor; bu bulgu Tartışma'ya.
- **Coreset:** %1 ile %100 arasında image AUROC 0,987–0,990, PRO 0,912–0,917. Banka 100 kat küçülürken süre 180 → 33 ms. PatchCore makalesindeki "%1 coreset yeterli" bulgusu bizde de tutuyor. Coreset yokken (1,0) süre 4 kat artıyor ama sonuç değişmiyor.
- **Örnek sayısı:** Az örnekte başarım belirgin düşüyor: 5 görüntüde WRN50 0,918, DINOv2 0,938; 50 görüntüde 0,975 / 0,968. **5 ve 10 görüntüde DINOv2 önde**, 50 ve tümünde WRN50 önde.
  - Dokuda fark çok net: 5 görüntüde DINOv2 0,983, WRN50 0,945 (PRO 0,908 / 0,812). Nesnede iki omurga yakın (0,915 / 0,904). DINOv2'nin önceden öğrenilmiş öznitelikleri az veriyle dokuyu daha iyi temsil ediyor; Hipotez 1'i destekleyen ikinci bir işaret.
  - En çok düşen: screw (5 görüntüde WRN50 0,54, DINOv2 0,79), grid WRN50 0,76 (DINOv2 0,97). Ters örnek: transistor 5 görüntüde DINOv2 0,81, WRN50 0,99.
  - Tohumlar arası sapma 5 görüntüde en büyük (WRN50 std 0,021, DINOv2 0,013): hangi 5 görüntünün seçildiği önemli.
- Şekil: `figures/fig_ablation.png` (2×2: katman, blok, coreset, örnek sayısı).

Kırpma kontrolünün bulguları:
- 1.258 kusurlu görüntünün yalnızca 1'inde kusur tamamen kesiliyor (grid/glue/008).
- Kesilme doku kategorilerinde yoğun: tile'da kusurların ortalama %12'si, grid'de %8'i, wood'da %6'sı çerçevenin dışında kalıyor.
- Ayrıntılar `results/crop_coverage.csv` dosyasında.

### 4.1–4.3 sonuçları (11 Aralık gece güncellemesi)

**4.1 Genel tablo** (15 kategori ortalaması; ± 3 tohum arası std):

| Yöntem | Koşul | Image AUROC | PRO | FPR | TPR |
|---|---|---|---|---|---|
| Otokodlayıcı | Temiz | 0,815 ± 0,005 | 0,745 ± 0,003 | 0,079 ± 0,015 | 0,487 ± 0,026 |
| PatchCore WRN50 | Temiz | 0,989 ± 0,000 | 0,916 ± 0,000 | 0,113 ± 0,010 | 0,953 ± 0,002 |
| PatchCore DINOv2 | Temiz | 0,978 ± 0,000 | 0,882 ± 0,001 | 0,139 ± 0,007 | 0,921 ± 0,006 |

Bozulmalı koşulların tamamı `results/tables/tablo1_genel.csv` içinde. PatchCore'da tohumlar arası std en çok 0,017 (FPR); otokodlayıcıda ışık FPR'sinde 0,070.

**FPR artışı** (bozulmalı − temiz, aynı eşik, tohum ortalaması ± std; Hipotez 2):

| Yöntem | Işık | Döndürme | Bulanıklık |
|---|---|---|---|
| Otokodlayıcı | +0,292 ± 0,064 | +0,375 ± 0,014 | −0,070 ± 0,009 |
| PatchCore WRN50 | +0,112 ± 0,008 | +0,371 ± 0,016 | +0,685 ± 0,013 |
| PatchCore DINOv2 | +0,029 ± 0,009 | +0,452 ± 0,001 | +0,066 ± 0,006 |

**4.2 İstatistik testleri** (hepsi iki yönlü; fark = DINOv2 − WRN50):

| Test | n | Ortalama fark | p |
|---|---|---|---|
| Wilcoxon, temiz image AUROC, 15 kategori | 15 | −0,0116 (DINOv2 4 kategoride, WRN50 9'unda önde) | 0,173 |
| Wilcoxon, temiz PRO, 15 kategori | 15 | −0,0336 (DINOv2 5, WRN50 10) | 0,107 |
| Wilcoxon, FPR artışı, ışık | 15 | WRN50 +0,112, DINOv2 +0,029 | 0,011 |
| Wilcoxon, FPR artışı, döndürme | 15 | WRN50 +0,371, DINOv2 +0,452 | 0,421 |
| Wilcoxon, FPR artışı, bulanıklık | 15 | WRN50 +0,685, DINOv2 +0,066 | < 0,001 (0,0001) |
| Mann–Whitney, doku (5) − nesne (10), image AUROC farkı | 5 / 10 | doku +0,0034, nesne −0,0191, fark-farkı +0,0225 | 0,037 |
| Mann–Whitney, doku − nesne, PRO farkı | 5 / 10 | doku −0,0043, nesne −0,0482, fark-farkı +0,0439 | 0,310 |
| Wilcoxon, kusur türü düzeyi, doku | 25 | +0,0033 (DINOv2 6, WRN50 4 çiftte önde, 15 çiftte fark tam sıfır) | 0,241 |
| Wilcoxon, kusur türü düzeyi, nesne | 48 | −0,0182 (DINOv2 8, WRN50 28 çiftte önde, 12 çiftte fark sıfır) | 0,002 |

- Okuma: Hipotez 1'in yönü doğru (dokuda göreli avantaj), ama 15 kategoride DINOv2–WRN50 farkı anlamlı değil. Doku–nesne fark-farkı image AUROC'ta anlamlı, PRO'da değil. Nesnelerde WRN50 kusur türü düzeyinde anlamlı derecede önde.
- Hipotez 2: ışık ve bulanıklıkta iki omurganın FPR artışı arasındaki fark anlamlı (DINOv2 daha dayanıklı); döndürmede anlamlı değil, iki omurga da bozuluyor.
- Doku kusur türü çiftlerinin 25'inin 15'inde iki model de AUROC 1,000 aldığı için Wilcoxon bu çiftleri dışarıda bırakıyor (etkin n = 10). Raporda belirtilmeli.
- Kusur türü AUROC'u: o kusur türünün görüntüleri ile kategorinin normal test görüntüleri arasında, tohum başına hesaplanıp 3 tohum ortalaması alındı. Normal görüntüler her kusur türünde ortak, yani çiftler tam bağımsız değil; raporda sınırlılık olarak yazılabilir.

**4.3 Başarısızlık analizi** (WRN50, temiz test):
- En çok kaçırılan kusur türleri (3 tohum ortalaması): capsule `scratch` 0,41, screw `thread_side` 0,39, pill `crack` 0,38, pill `color` 0,37; sonra capsule `faulty_imprint` 0,23, pill `scratch` 0,21, pill `contamination` 0,19. Kaçırmalar ince ve düşük kontrastlı kusurlarda yoğunlaşıyor (capsule, pill, screw).
- Kaçırılan görüntüler (görüntü × tohum): 243. Bunların 29'unda kusur 224 merkez kırpmasında kısmen veya tamamen kesilmiş, 9'unda kusurun yarısından fazlası kesilmiş. Bu 29 kaçırma modelin değil ön işlemenin hatası olarak ayrıca raporlanacak. Genel olarak kusurlu görüntülerin %18,2'sinde kusur kırpmada kısmen kesiliyor.
- Temiz FPR yüksek kategoriler: WRN50'de carpet 0,44, wood 0,37, toothbrush 0,28, leather 0,15; DINOv2'de toothbrush 0,61, grid 0,41, wood 0,39, capsule 0,17. Ayrıntı ve bozulmalı değerler `fp_kategori_bozulma.csv`.
- Şekiller: `fig_failure_fn.png` (kaçırılan veya yanlış yerelleştirilen kusurlar), `fig_failure_fp.png` (normal görüntülerde yanlış alarm).

## Şu an sırada

Faz 1–4 bitti: tüm deneyler, tablolar, grafikler, istatistik testleri ve başarısızlık analizi tamam. Notebook (5.1–5.2) ve notebook'taki demo da bitti. Kalan iş rapor, sunum, yükleme ve yedek demo videosu. **Teslim: 13 Aralık 22.00** (hedef 18.00).

**İrem:**
1. **5.3 rapor:** Giriş (≥3 kaynak, hipotezler, katkılar) ve Yöntem (denklemler, coreset algoritma kutusu, Şekil 1 akış diyagramı, Big-O). Akış diyagramı henüz çizilmedi, önce o.
2. **Tartışma** bölümü (başarısızlık analizi şekilleri ve yukarıdaki 4.3 bulguları buraya).
3. **6.2 / 6.3** sunum ve prova (ortak).

**Ahmet:**
1. **5.4 rapor:** Uygulama (Tablo 1 deney düzeneği, kütüphane sürümleri), Deneysel Sonuçlar (tablolar `results/tables/` ve `figures/` içinde hazır), Test Süreçleri ve Etik.
2. **6.1 demo:** Notebook'taki demo hazır ve Colab'da çalıştı (Bölüm 10, aşağıda). Yedek demo videosu henüz çekilmedi; teslim edilmiyor ama PDF sunumda "canlı demo veya kayıtlı kısa demo videosu" istiyor, canlı demo takılırsa yedek olur. Senaryo `demo_video_senaryosu.md`; sunumdan (17 / 24 Aralık) önce çekilmesi yeterli. Video çekilince iş akışında 6.1 işaretlenecek.

**Ortak:**
1. **5.1 notebook birleştirme (12 Aralık, Ahmet):** `notebooks/BIL458_Proje.ipynb` hazır.
   - Hocanın şablonundaki bölüm sırası izlendi (0 Ortam … 10 Demo); şablon dosyası değiştirilmedi.
   - 00, 01 (DINOv2 kopyası), 02, 03 ve `04_analiz` hücrelerinin hepsi içinde. `src/*.py` modülleri notebook'ta doğrudan tanımlı.
   - Drive gerekmiyor. Varsayılan `RUN_EXPERIMENTS = False`: kayıtlı sonuçlar `RESULTS_URL`'den (Drive'da herkese açık `results.zip`) iner, bütün tablo ve şekiller yeniden üretilir.
   - Bölüm 8'e yeni "en kötü 5 örnek" hücresi eklendi.
   - Yerel test (12 Aralık): sahte MVTec kopyası ve gerçek `results/` ile baştan sona hatasız çalıştı (CPU, ~2,5 dk). Tablo 1–3, FPR artışları ve bütün p değerleri 4.1–4.2 ile birebir aynı; 29 birim testi ve modül testleri geçti. GPU'da açılan `RUN_SANITY` hücreleri de (carpet denemeleri) hızlandırılmış bir kopyada hatasız çalıştı.
   - Eşdeğerlik denetimi (12 Aralık): her kod hücresi kaynak hücresiyle satır satır karşılaştırıldı; farklar yalnızca bilinçli değişiklikler (src import satırları, Drive yolları, `num_workers`, bayraklar, iş akışı numaralı mesajlar, iki hata düzeltmesi). Modüller `src/` ile import satırları dışında birebir aynı (`mvtec_data` hariç: veri klasörü ve `wget` yedeği). `tables/` silinip yeniden üretilince 11 tablo ve `ablation_summary.csv` birebir aynı çıktı; `fig_corruption_drop`, `fig_texture_object`, `fig_fpr_heatmap`, `fig_ablation`, `fig_ae_loss_curves` piksel piksel aynı. 04_analiz'in bütün yazdırılan çıktıları da aynı.
   - Markdown gözden geçirmesi (12 Aralık): hocanın göremeyeceği dosyalara (README, iş akışı numaraları) ve Colab oturumuna yapılan atıflar çıkarıldı. 4.4'te denklem sırası (7) eşik → (8) PRO oldu. 4.3'teki tekrar eden formül yerine Denklem (4)–(6)'ya atıf kondu. Süre notları tutarlı hale getirildi (tam koşu ~5 saat). Tablolar ve şekiller yine birebir aynı.
   - `results.zip` hazır (12 Aralık): `tools/make_results_zip.py` ile, proje kökünde; 386 dosya, 33,8 MB, md5 `1c9ddf2d37a4c75907fbf2e20fe85433`. Notebook bu zip'le baştan sona çalıştı; zip'te olmayan 11 tablo ve `ablation_summary.csv` yeniden üretildi ve birebir aynı çıktı. Yedek yol eklendi: notebook'un yanında (Colab'da `/content`) `results.zip` varsa indirme yapılmadan o kullanılıyor; bağlantı boş veya bozuksa hücre, bağlantıyı ve zip'in nereye konacağını yazan bir hatayla duruyor. Hoca teslimde 3 dosya istediği için zip Classroom'a eklenmeyecek; tek yol Drive bağlantısı. Bu yüzden Drive'daki dosya not verilene kadar silinmemeli, taşınmamalı, paylaşımı kapatılmamalı.
   - `RESULTS_URL` dolduruldu (12–13 Aralık): Ahmet'in Drive'ındaki `results.zip`, dosya kimliği `1HUSpTP5MlBsU4gJBjYE9NKhSj2jdeAjh` (herkese açık, görüntüleyen). Notebook'taki bağlantı bu; bu dosya silinmemeli. İlk yüklenen kopya (`1UOCZ2zt…`) artık kullanılmıyor. Oturum açmadan inen dosyanın md5'i yereldekiyle aynı. İndirme önce Drive'ın doğrudan adresinden `urllib` ile yapılıyor (paket gerekmez), olmazsa `gdown` deneniyor. Yeni gdown (6.x) `fuzzy` parametresini kaldırdığı için `id=` ile çağrılıyor; gdown 5.2.0 ve 6.5.2 ile test edildi. Notebook bağlantıdan inen sonuçlarla baştan sona çalıştı; tablolar ve şekiller birebir aynı.
   - Eksikler (12 Aralık): kapaktaki öğrenci numaraları ve İrem'in soyadı yer tutucu, Bölüm 10 (demo) boş. → 13 Aralık: kapak dolduruldu (Ahmed Faruk Er 23120205041, İrem Duman 24120205043); builder ve kök notebook'ta, çıktılara dokunmadan. Demo da eklendi.
2. **5.2 ilk Colab çalıştırması (13 Aralık, T4):** Hatasız bitti, yedeği `notebooks/eski/BIL458_Proje_colab_ilk_calistirma.ipynb`. Kod builder çıktısıyla birebir aynı. Çıktılar kaynak notebook'larla karşılaştırıldı:
   - Bütün analiz tabloları ve testler aynı. GPU'daki carpet denemeleri de kaynaktaki sayıların aynısını verdi (WRN50 0,988 / 0,987, DINOv2 0,998 / 0,988, banka 19.756). Birim testlerinde 29 / 29 geçti.
   - Bulunan sorunlar, builder'da düzeltildi:
     - Doğrulama kümesi tablosu (Bölüm 1) `INDEX` satırı yüzünden görünmüyordu.
     - Adım 18'de carpet `hole` için "tepe deliğin üstünde değil" yazıyordu; şekilde tepe deliğin üstünde.
     - Birim test adında "README" geçiyordu.
     - En kötü 5 nedenleri şekle bakılarak netleştirildi.
   - Markdown'lar baştan yazıldı (13 Aralık): kaynak notebook'lardan kopyalanan metinler ("Adım N", "Beklenen çıktı", iş akışı numaraları) kaldırıldı. Her hücre ne yapıldığını, nedenini ve çıkan sonucu kendi başına anlatıyor; sonuç cümlelerindeki sayılar Colab çıktısından alındı ve şekillere bakılarak kontrol edildi. Kod değişmedi, tablolar ve şekiller birebir aynı.
   - Colab'da ikinci Run all yapıldı (13 Aralık). Çıktı `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb` (o tarihte proje kökündeydi). Hata yok, 73 kod hücresinin çıktıları ilk koşuyla aynı (fark yalnızca süreler ve istenen iki düzeltme).
   - Markdown'daki bütün sayılar bu çıktılarla ve ham sonuçlarla satır satır karşılaştırıldı. 4 hata düzeltildi:
     - Bölüm 6: AUROC tohum std'si "< 0,001" değil "≤ 0,002" olmalıydı.
     - Bölüm 7: tohum farkı "≤ 0,003" ifadesi netleştirildi (temizde ≤ 0,001).
     - 7.2: `layer1+layer2` "aynı" AUROC değil 0,988 veriyor.
     - 8.2: pill `crack` kaçırma oranı 0,39 değil 0,38 (30/78).
   - Yalnızca markdown değişti. Bu 4 hücre kökteki çalıştırılmış notebook'a doğrudan aktarıldı, çıktılara dokunulmadı, yeniden çalıştırma gerekmedi. Bu sürümün yedeği: `notebooks/eski/BIL458_Proje_colab2_demosuz.ipynb` (demosuz ama geçerli teslim adayı).
   - **Bölüm 10 demo eklendi (13 Aralık).** `demo(yol, degisim, siddet)` tek bir görüntüyü üç yöntemle skorlar (WRN50, DINOv2, otokodlayıcı). Gösterdikleri: ısı haritası, skor/eşik oranı ve etikete göre karar (doğru / KAÇIRMA / YANLIŞ ALARM). Değişim verilince ikinci satırda değişimli görüntü ve yanda şiddet 0–3 taraması çizilir.
     - Modeller tam koşulardakiyle aynı adımlarla kurulur: tohum 42, %10 coreset, eşik temiz val'in %99 yüzdeliği. Tablodaki "kayıtlı" sütunu canlı sonucun tam koşuyla örtüştüğünü gösterir.
     - GPU yoksa %1 coreset kullanılır ve otokodlayıcı atlanır.
     - Run all'daki 4 örnek, kayıtlı skor/eşik oranlarıyla birlikte:

       | Örnek | WRN50 | DINOv2 | Otokodlayıcı | Gösterdiği |
       |---|---|---|---|---|
       | tile/oil/009 | 1,38 | 2,09 | 0,55 | dokuda PatchCore yakalıyor, otokodlayıcı kaçırıyor |
       | tile/good/014 + döndürme | 0,81 | 1,69 | – | DINOv2 yanlış alarm |
       | screw/thread_side/017 | 1,30 | 0,78 | – | nesnede WRN50 yakalıyor, DINOv2 kaçırıyor |
       | screw/good/032 + bulanıklık | 1,56 | 0,80 | – | WRN50 yanlış alarm |

     - Kategori başına kurulum T4'te ~1,5–2 dk; Run all'a ~4 dk ekler. Şekiller `figures/fig_demo_*.png` olarak kaydedilir.
     - Yerelde CPU + sahte veriyle uçtan uca test edildi.
   - **Colab'da üçüncü Run all yapıldı (13 Aralık, demo dahil).** Çıktı `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb`; tam koşudan sonra yedek teslim dosyası oldu.
     - Hata yok; 74 kod hücresi sırayla çalıştı.
     - Bölüm 0–9 çıktıları ikinci koşuyla aynı. Farklar yalnızca süre sütunlarında (indirme, ms, sn). AE carpet şeklinde pikselde ihmal edilebilir GPU farkı var.
     - Demo: 18 satırın hepsinde canlı skor/eşik oranı kayıtlı oranla 3 basamağa kadar aynı (otokodlayıcı dahil). Eşikler kayıtlı eşiklerle 4 basamağa kadar aynı, banka boyutları beklenenle aynı (tile 16228 / 5299, screw 22579 / 7372).
     - Kurulum süresi tile'da 103 sn, screw'da 134 sn.
   - Şekillere bakınca demo markdown'u iki gözlemle güncellendi. Yalnızca markdown değiştiği için 2 hücre kökteki dosyaya doğrudan aktarıldı.
     - DINOv2'nin döndürme alarmı görüntünün kenarında ve açıyla düzenli artmıyor.
     - Bulanıklıkta WRN50'nin oranı şiddetle düzenli artıyor, otokodlayıcınınki düşüyor.
   - Yedek demo videosu için çekim senaryosu: `demo_video_senaryosu.md`.
   - **Sıfırdan bağımsız kontrol (13 Aralık).** Tablolar ve testler notebook kodu kullanılmadan, `results.zip`'ten ayrı bir betikle yeniden hesaplandı; hepsi notebook çıktısıyla birebir aynı. Kapsam:
     - Tablo 1–3; Wilcoxon, Mann–Whitney ve kusur türü testleri.
     - Kaçırma ve yanlış alarm tabloları, kırpma oranları, PSNR.
     - Ablasyon, val seçimi ve Spearman.
   - Markdown'daki 898 sayı otomatik olarak çıktılarla eşleştirildi, eşleşmeyenler elle kontrol edildi. Tek düzeltme: PSNR'de "35,2" yerine çıktıdaki 35,15. Ham değer 2 basamaklı saklandığı için yuvarlama belirsizdi; üç değer de iki basamakla yazıldı. Yalnızca markdown değişti, kökteki dosyaya aktarıldı.
   - Drive'daki `results.zip` indirildi; md5 değeri yereldekiyle aynı (`1c9ddf2d…`).
   - **Kod yorumu temizliği (13 Aralık):** Notebook'taki gömülü modül kopyalarından iç belge atıfları kaldırıldı: 9 açıklama satırındaki "(iş akışı X.Y)" ekleri ve features'taki "README §4" yorumu. Arayüz tablosuna "[A]: Ahmed Faruk Er, [İ]: İrem Duman" açıklaması eklendi. Bu iş builder'daki `module_code` adımında yapılıyor; `src/` dosyaları değişmedi. Kökteki notebook'ta 9 kod hücresi (7, 9, 26, 34, 39, 41, 45, 50, 103) güncellendi; çıktılar korundu. Sözdizimi ağacı (açıklama metni hariç) değişiklik öncesiyle aynı, yani kod aynı. Builder çıktısıyla fark yok. Notebook'un hiçbir yerinde "iş akışı", "README" ya da "§" kalmadı.
   - İş akışı belgesinde 5.1 ve 5.2 işaretlendi (13 Aralık).
3. **Denklem numaraları (İrem, rapor Yöntem bölümü):** Notebook aşağıdaki numaralandırmayı kullanıyor. Raporda farklı numara verilirse haber ver, notebook'ta güncellenir.

   | No | Denklem | Notebook'taki kod |
   |---|---|---|
   | (1) | Yama özniteliği: WRN50 `layer2` ve `layer3` çıkışlarına 3×3 yerel ortalama, `layer3` 28×28'e büyütülüp birleştirilir (1536 boyut). DINOv2'de son bloğun yama token'ları (16×16×384) | Bölüm 4.1, `extract_features` |
   | (2) | Hafıza bankası: bütün train yamalarının kümesi $\mathcal{M}$ | Bölüm 4.2, `build_memory_bank` |
   | (3) | k-center greedy coreset: $\arg\max_m \min_{c} \lVert \psi(m)-\psi(c) \rVert$, $\psi$ 128 boyuta rastgele izdüşüm, $\lvert\mathcal{M}_C\rvert = \max(1, \lfloor r\lvert\mathcal{M}\rvert \rfloor)$, $r = 0{,}1$ | Bölüm 4.2, `kcenter_greedy` |
   | (4) | Yama skoru: $s(p) = \min_{m \in \mathcal{M}_C} \lVert p - m \rVert_2$ | Bölüm 4.3, `knn_patch_scores` |
   | (5) | Görüntü skoru: $s(x) = \max_{h,w} s(p_{h,w})$ | Bölüm 4.3, `image_scores` |
   | (6) | Isı haritası: 224'e bilineer büyütme + Gauss (σ = 4) | Bölüm 4.3, `anomaly_maps` |
   | (7) | Eşik ve karar: $\tau = Q_{0,99}$(temiz val skorları), skor > τ ise kusurlu | Bölüm 4.4, `select_threshold`, `evaluate` |
   | (8) | PRO: FPR ≤ 0,3 altındaki alan / 0,3 | Bölüm 4.4, `pro_curve`, `pro_score` |
   | (9) | Otokodlayıcı kaybı: $\frac{1}{\lvert x\rvert}\lVert x - \hat{x} \rVert_2^2$ | Bölüm 3, `train_autoencoder` |
   | (10) | Otokodlayıcı skoru: kanal ortalamalı kare hata, Gauss (σ = 4), haritanın en büyüğü | Bölüm 3, `score_autoencoder` |
3. **5.5:** Özet (200–250 kelime, en son yazılır), Sonuç ve Öneriler, Kaynakça, kapakta görev dağılımı, 8–15 sayfa kontrolü.
4. **5.6:** Rapor (PDF), sunum ve notebook'un Classroom'a yüklenmesi.

## Alınan kararlar

- **Ablasyon seçimi (3.4):** Val'de yalnızca normal görüntü olduğu için seçim, val görüntülerinin sentetik kusurlu kopyaları (CutPaste tarzı, Li ve ark. 2021) ile yapılıyor. Katman/blok: en yüksek sentetik val image AUROC (0,005 içinde eşitlikte val PRO). Coreset: en iyinin 0,005 yakınındaki en küçük oran. Ana deney ayarı makaleden önceden sabitlendi; ablasyon bu seçimin val'le de doğrulanıp doğrulanmadığını gösteriyor. 15 kategorinin hepsi; katman ve coreset tek tohum, örnek sayısı 3 tohum. Ahmet onayladı (11 Aralık). Sonuç: ana ayarlar değişmiyor (WRN50 `layer2+layer3` val'le de seçildi; DINOv2'de ara blok daha iyi çıktı ama bu test sonucuna dayandığı için ana karşılaştırmada son blok kalıyor, bulgu Tartışma'da).
- **İstatistik testi (4.2):** Karar İrem'de (11 Aralık). Ana test 15 kategorinin tamamıyla eşleştirilmiş Wilcoxon (image AUROC ve PRO, ayrıca Hipotez 2 için FPR artışı); doku–nesne farkı için kategori başına (DINOv2 − WRN50) farklarında Mann–Whitney; grup içi karşılaştırma kusur türü düzeyinde Wilcoxon (doku 25 çift, nesne 48 çift). Ana karşılaştırma önceden sabitlenen ayarlarla (WRN50 `layer2+layer3`, DINOv2 son blok) yapıldı; `block9` bulgusu Tartışma'da kalıyor.
- **Sonuç klasörleri (3.2 / 3.3):** İrem `results/patchcore_wrn50/`'ya, Ahmet `results/patchcore_dinov2/`'ya yazıyor; aynı CSV'ye iki Colab'dan yazılmıyor. 4.1'de tek dosyada birleştirilecek. 2.6 deneme satırları `results/deneme_26/`'da, ana tablolara girmiyor. Ahmet onayladı.
- **Ortak kod `src/` klasöründe.** Her dosyanın tek sahibi ve tek yazan notebook'u var (tablo README §2'de). Drive'daki `.py` dosyası doğrudan düzenlenmiyor. Fonksiyonlar `from X import f` ile alınıyor.
- **Ayrım:** Doğrulama kümesi resmi train'in %10'u (`SPLIT_SEED = 0`). Test kümesine dokunulmuyor.
- **Eşik:** Temiz val skorlarından seçiliyor ve bozulmalı testlerde de aynı eşik kullanılıyor (Hipotez 2).
  - Kural: her koşu (omurga × kategori × tohum) için temiz val görüntü skorlarının %99 yüzdeliği; skor > eşik ise kusurlu.
  - Val kategori başına 6–39 görüntü olduğu için bu pratikte en yüksek normal val skoru civarı.
- **Metrikler (2.4):**
  - PRO: Bergmann ve ark. 2021 tanımı, 8-komşuluk bölgeler, FPR ≤ 0,3 altındaki alan / 0,3.
  - Pixel AUROC: tüm test pikselleri (normal görüntüler dahil).
  - FPR@eşik: normal test görüntülerinde alarm oranı. TPR@eşik: kusurlu test görüntülerinde yakalama oranı.
  - inference_ms: öznitelik + k-NN + harita, görüntü başına (GPU senkronlu).
- **Ön işleme:** Standart PatchCore ön işlemesi (256'ya küçült, ortadan 224 kes). Literatürle karşılaştırılabilir kalmak için korunuyor.
- **Skorlama (2.3):**
  - Yama skoru = bankadaki en yakın komşuya Öklid uzaklığı.
  - Görüntü skoru = en yüksek yama skoru.
  - Isı haritası = 224'e bilineer büyütme + Gauss filtresi (σ = 4), PatchCore makalesindeki gibi.
- **2.3'ün yeri:** Kod `src/scoring.py` dosyasında ve Ahmet'in `03` notebook'undan yazılıyor. İki kişi aynı notebook'u düzenlemiyor.
- **3.3:** DINOv2 koşularını Ahmet, `01` notebook'unun kendi kopyasında çalıştıracak ("Drive'a kopya kaydet"). İrem'in dosyası değişmeyecek. Not: `01`'in ilk hücresi proje klasörünü `os.makedirs` ile oluşturuyor. Ahmet çalıştırmadan önce Drive'ım'daki kısayolun yerinde olduğunu kontrol etmeli, yoksa yine ikinci bir klasör açılır.

## Açık konular ve riskler

- **Takvim:** Faz 1–4 ve 5.1–5.2 bitti. Kalan: rapor (5.3–5.5), yükleme (5.6; teslim 13 Aralık 22.00), yedek demo videosu (6.1), sunum (6.2–6.3; 17 veya 24 Aralık).
  - Hesap yükü: 15 kategori × 2 omurga × 3 tohum = 90 banka. Her banka için temiz test + 3 bozulma skorlanacak.
  - Carpet ölçümlerine göre kaba tahmin: T4'te bir WRN50 bankası yaklaşık 1 dakika, bir DINOv2 bankası yaklaşık 20 saniye sürüyor. 90 banka toplam yaklaşık 1–1,5 saat; skorlama ve öznitelik çıkarma bunun üstüne eklenir. Sığar, ama iki hesaba bölünmeli.
  - Deneyler GPU'da yapılmalı. k-center greedy CPU'da çok yavaş.
  - Deneyleri iki hesaba bölmek (3.2 İrem, 3.3 Ahmet) şart. 3.2 WRN50 için 45 koşu T4'te yaklaşık 1,5 saatte bitti.
- **Wilcoxon (4.2):** Çözüldü, karar "Alınan kararlar"da, sonuçlar yukarıda. Raporda yazılacak sınırlılıklar: yalnızca 5 doku kategorisiyle iki yönlü Wilcoxon'un en küçük p'si 0,0625 olduğu için ana test 15 kategoride yapıldı; doku kusur türü çiftlerinin 25'inin 15'inde fark sıfır (etkin n = 10); kusur türü çiftlerinde normal görüntüler ortak.
- **Teslim (5.1–5.2):** Çözüldü. Notebook Drive klasörü olmadan çalışıyor, kayıtlı sonuçlar herkese açık bağlantıdan iniyor. Kalan tek risk o bağlantının bozulması: Drive'daki `results.zip`'e not verilene kadar dokunulmamalı.

## Dosyalar nerede?

| Ne | Nerede |
|---|---|
| Teslim notebook'u | `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_tam_kosu.ipynb` (tam koşu), yedeği `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb`; ikisi de Colab çıktılarıyla. Üreten betik `tools/build_merged.py`; tam koşu sürümü `notebooks/BIL458_Proje_tam_kosu.ipynb` (`tools/build_tam_kosu.py`) |
| Notebook'lar | Drive `notebooks/` (yerelde `notebooks/ekip/`): 00 (veri, A), 01 (öznitelik + banka + 2.6/3.2 koşuları, İ), `01_backbone_patchcore_dinov2_A` (01'in kopyası, 3.3 DINOv2 koşusu, A), 02 (baseline + ablasyon, A), 03 (skorlama + metrikler + demo, A), `04_analiz` (4.1–4.3: tablolar, şekiller, istatistik testleri, başarısızlık analizi, İ) |
| Ortak kod | Drive `src/`: `mvtec_data`, `corruptions`, `interface` (A, 00'dan); `features`, `memory_bank` (İ, 01'den); `scoring`, `metrics` (A, 03'ten); `baseline`, `ablation` (A, 02'den) |
| Görüntü indeksi ve ayrım | Drive `data/mvtec_index.csv` |
| Veri seti özeti, kırpma, bozulma ayarları | Drive `results/` (`dataset_summary.csv`, `crop_coverage.csv`, `corruption_psnr.csv`, `data_and_corruption_config.json`); otokodlayıcı sonuçları `metrics.csv`, `image_scores.csv`, `ae_history.csv`; PatchCore WRN50 sonuçları `results/patchcore_wrn50/`, DINOv2 sonuçları `results/patchcore_dinov2/` (her birinde `metrics.csv`, `image_scores.csv`, `patch_scores/`); ablasyonlar `results/ablation/` (`metrics.csv`, `image_scores.csv`, `val_selection.csv`, `ablation_summary.csv`; yama skoru yok); 2.6 denemesi `results/deneme_26/`. `patchcore_wrn50/` (İrem), `patchcore_dinov2/` ve `ablation/` (Ahmet) klasörlerinde içeriği anlatan birer `README.md` var |
| Şekiller | Drive `figures/` (`fig_mvtec_samples`, `fig_corruption_examples`, `fig_corruption_severity`, `fig_crop_coverage`, `fig_scoring_sanity_carpet`, `fig_metrics_sanity_carpet`, `fig_ae_carpet`, `fig_ae_loss_curves`, `fig_ablation`, `fig_corruption_drop`, `fig_texture_object`, `fig_fpr_heatmap`, `fig_failure_fn`, `fig_failure_fp`, demo şekilleri `fig_demo_*`); sonuç tabloları ve test çıktıları Drive `results/tables/` (`tablo1_genel`, `tablo2_fpr_artisi`, `tablo3_kategori_temiz`, `wilcoxon_ana`, `wilcoxon_fpr_artisi`, `mannwhitney_doku_nesne`, `wilcoxon_kusur_turu`, `kusur_turu_auroc`, `fn_kusur_turu_wrn50`, `fn_goruntuler_wrn50`, `fp_kategori_bozulma`) |
