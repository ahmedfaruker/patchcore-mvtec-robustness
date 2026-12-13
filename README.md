# PatchCore: Öznitelik Omurgası ve Zararsız Görüntü Değişimleri

BİL458 Bilgisayarlı Görme dönem projesi. Ekip: İrem Duman \[İ\] ve Ahmed Faruk Er \[A\].

Bu dosya ekibin ortak arayüzünü tanımlar (iş akışı **1.5**). Kim hangi dosyayı yazar, modüller birbirine hangi boyutta tensör verir ve sonuçlar hangi formatta kaydedilir, hepsi burada. Bu kurallara uyan herkes, diğerinin işini beklemeden sahte veriyle çalışabilir.

Projenin güncel durumu için `belgeler/DURUM.md` dosyasına bakın.

---

## 1\. Klasör yapısı

Yerel repo (13 Aralık'ta düzenlendi). Drive'daki `MyDrive/computer_vision_project` klasöründe ekip notebook'ları doğrudan `notebooks/` altındadır; `teslim/` ve `belgeler/` yalnızca yerelde var.

```
patchcore-mvtec-robustness/
├── teslim/      Classroom'a yüklenecekler: BIL458_Proje_AhmedFarukEr_IremDuman.ipynb (deneyler baştan koşulmuş), BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb (kayıtlı sonuçlarla koşulmuş), BIL458_Rapor_AhmedFarukEr_IremDuman.pdf, BIL458_Sunum_AhmedFarukEr_IremDuman.pptx
├── belgeler/    DURUM.md, PatchCore_Proje_iş_akışı_guncel.docx, demo_video_senaryosu.md, hocanın notebook şablonu (değiştirilmez)
├── notebooks/   BIL458_Proje.ipynb (birleştirilmiş, çıktısız; builder üretir), BIL458_Proje_tam_kosu.ipynb (RUN_EXPERIMENTS = True sürümü, Colab çıktılarıyla)
│   ├── ekip/    00_setup_and_data, 01_backbone_patchcore, 01_backbone_patchcore_dinov2_A, 02_baseline_and_ablations, 03_metrics_viz_and_demo, 04_analiz
│   └── eski/    eski Colab koşularının yedekleri (colab_ilk_calistirma, colab2_demosuz) ve tam koşu sürümünün çıktısız hali
├── tools/       build_merged.py, build_tam_kosu.py, make_results_zip.py, build_sunum.js (yalnızca yerelde, repoda yok)
├── results.zip  ham sonuçların paketi (Drive'daki kopyası notebook'un indirdiği dosya)
├── src/         ortak Python modülleri (notebook'lar %%writefile ile yazar, diğerleri import eder)
├── data/        mvtec_index.csv (görüntü indeksi + train/val/test ayrımı)
├── results/     metrics.csv, image_scores.csv, ae_history.csv (otokodlayıcı); patchcore_wrn50/, patchcore_dinov2/, ablation/, deneme_26/
└── figures/     rapordaki tüm şekiller
```

Ham veri Drive'da değil, Colab'ın yerel diskinde (`/content/mvtec_ad`) durur. Her notebook başında `ensure_mvtec()` ile yaklaşık 3 dakikada iner.

Klasör İrem'in Drive'ındadır. Ahmed Faruk'ta Drive'ım altında yalnızca kısayol bulunmalı; aynı adla ikinci bir klasör olmamalı.

## 2\. `src/` dosyaları ve sahipleri

Her dosyanın **tek** sahibi ve onu yazan **tek** bir notebook'u vardır. Drive'daki `.py` dosyası doğrudan düzenlenmez; değişiklik sahibin notebook'undaki `%%writefile` hücresinde yapılır ve o hücre yeniden çalıştırılır. `src` değişince açık olan diğer notebook'larda *Runtime → Restart* yapılır ve değiştiren kişi haber verir.

| Dosya | Sahip | Yazan notebook | Durum | İçerik |
| :---- | :---- | :---- | :---- | :---- |
| `mvtec_data.py` | A | 00 | ✔ | `ensure_mvtec`, `build_index`, `MVTecDataset`, kategori listeleri |
| `corruptions.py` | A | 00 | ✔ | `apply_corruption`, `make_corruption`, şiddet tablosu |
| `interface.py` | A | 00 | ✔ | boyut kontrolleri, sonuç dosyası yazma/okuma, sahte veri |
| `features.py` | İ | 01 | ✔ | `load_backbone`, `extract_features` |
| `memory_bank.py` | İ | 01 | ✔ | `kcenter_greedy`, `build_memory_bank` |
| `scoring.py` | A | 03 | ✔ | `knn_patch_scores`, `anomaly_maps`, `image_scores`, `score_patchcore` |
| `metrics.py` | A | 03 | ✔ | `select_threshold`, `pro_curve`, `pro_score`, `evaluate`, `measure_ms` |
| `baseline.py` | A | 02 | ✔ | `ConvAutoencoder`, `collect_dataset`, `train_autoencoder`, `reconstruction_error`, `score_autoencoder` |
| `ablation.py` | A | 02 | ✔ | `extract_ablation_features`, `ablation_features`, `make_pseudo_anomalies`, `sample_train_indices`, `ablation_run_list`, `append_val_selection`, `load_val_selection` |

Diğer notebook'larda kullanım:

```py
import sys; sys.path.insert(0, '/content/drive/MyDrive/computer_vision_project/src')
from mvtec_data import ensure_mvtec, MVTecDataset, CATEGORIES, TEXTURE_CATEGORIES
from corruptions import make_corruption
from interface import run_config, append_metrics, append_image_scores, save_patch_scores, check_features

MVTEC_ROOT = ensure_mvtec()
```

**Birleştirmeyi kolaylaştıran kurallar** (5.1'de bütün notebook'lar tek notebook olacak):

1. Fonksiyonlar her zaman `from X import f` ile alınır ve doğrudan `f(...)` diye çağrılır. `import X` / `X.f(...)` ya da `import X as kısaltma` kullanılmaz. Birleştirmede import satırları silindiğinde `X.` önekli çağrılar tanımsız kalır.  
2. Farklı `src` dosyalarında aynı adlı fonksiyon veya global değişken olmaz. Tek notebook'ta hepsi aynı ad alanına düşer ve birbirini ezer. Yeni bir isim eklemeden önce diğer dosyalara bakın.  
3. `src` dosyalarında Drive bağlama, veri indirme veya çizim gibi notebook'a özgü kod çalışmaz; yalnızca tanımlar bulunur. Dosyalar birbirini import edebilir, ama döngüsel import olmamalı.  
4. Birleştirme (5.1) şöyle yapılır: modül hücreleri yukarıdaki tablo sırasıyla en başa konur, ilk satırları (`%%writefile ...`) silinir. Sonra `sys.path`, `import <src modülü>` ve `importlib.reload` satırları silinir.

**5.1 birleştirmesi (12 Aralık):** `notebooks/BIL458_Proje.ipynb`. Hocanın şablonundaki bölüm sırası izlendi (0 Ortam … 10 Demo), bu yüzden modüller en başa değil, ait oldukları bölüme kondu:
- `interface` Bölüm 0'da, `mvtec_data` 1'de, `corruptions` 2'de, `baseline` 3'te, `features` / `memory_bank` / `scoring` / `metrics` 4'te, `ablation` 7'de.
- `baseline.py` `DEFAULT_SIGMA`'yı imzada kullandığı için değer Bölüm 3'te önceden veriliyor.
- Notebook `tools/build_merged.py` ile üretiliyor (`python tools/build_merged.py .`); kaynaklar `src/*.py` ve 00–04 notebook'ları. `src/` ya da kaynak notebook'lar değişirse notebook yeniden üretilmeli, hücreler elle düzeltilmemeli.
- Builder modülleri notebook'a kopyalarken açıklama satırlarındaki iç belge atıflarını ("iş akışı X.Y", README bölüm numaraları) siler ve arayüz tablosuna [A]/[İ] açıklamasını ekler; hoca bu belgeleri görmüyor. `src/` dosyaları değişmez.
- Teslim için asıl dosya `teslim/BIL458_Proje_AhmedFarukEr_IremDuman.ipynb` (bütün deneyler Colab T4'te baştan koşuldu). Yedeği `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb`: builder çıktısının Colab T4'te Run all ile çalıştırılmış hali (13 Aralık, demo dahil, hatasız). Sonradan yalnızca markdown ya da yorum değişirse Colab'ı yeniden çalıştırmak gerekmez: builder yeniden çalıştırılır, değişen hücrelerin kaynağı teslim dosyasına aktarılır (çıktılar korunur) ve iki dosyanın kaynaklarının aynı olduğu kontrol edilir.
- Bölüm 10 demo: `demo(yol, degisim, siddet)` bir test görüntüsünü üç yöntemle skorlar. Modeller tam koşulardaki ayarlarla canlı kurulur (tohum 42, %10 coreset, temiz val eşiği; otokodlayıcı aynı adım sayısıyla eğitilir). Kayıtlı model ağırlığı yok.
- Drive kullanılmıyor. `RUN_EXPERIMENTS = False` (varsayılan) iken kayıtlı sonuçlar `results.zip`'ten geliyor: önce notebook'un yanındaki (Colab'da `/content`) dosyaya bakılıyor, yoksa `RESULTS_URL`'den iniyor. `True` iken bütün deneyler baştan koşuluyor.
- `results.zip` `tools/make_results_zip.py` ile üretiliyor (`python tools/make_results_zip.py .`). İçinde yalnızca ham sonuçlar var (`results/` altında); `results/tables/` ve `ablation_summary.csv` notebook'ta yeniden üretildiği için konmuyor. `results/` değişirse zip yeniden üretilip Drive'daki dosya güncellenmeli.

## 3\. Veri

`MVTecDataset(root, category, split, corruption=None)` her örnek için bir sözlük döndürür:

| Anahtar | Boyut / tip | Açıklama |
| :---- | :---- | :---- |
| `image` | `(3, 224, 224)` float32 | ImageNet normalize edilmiş (iki omurga için de aynı) |
| `mask` | `(1, 224, 224)` float32, {0, 1} | kusur maskesi; normal görüntüde sıfır |
| `label` | int | 0 normal, 1 kusurlu |
| `defect_type`, `image_path` | str | kusur türü, köke göreli yol |

**Kümeler** (`split`), her kategoride ayrı ayrı:

| Küme | İçerik | Ne için kullanılır |
| :---- | :---- | :---- |
| `train` | resmi train'in %90'ı (yalnızca normal) | hafıza bankası, otokodlayıcı eğitimi, az örnekli deneylerdeki örnekler |
| `val` | resmi train'in %10'u (yalnızca normal) | sabit eşik, ablasyon seçimi, otokodlayıcı doğrulama kaybı |
| `test` | resmi test kümesi (normal \+ kusurlu) | yalnızca raporlanan son metrikler |

Toplamda 3.267 train, 362 val ve 1.725 test görüntüsü vardır. Ayrım `SPLIT_SEED = 0` ile deterministiktir.

**Bozulmalar:** `make_corruption(name, severity)` ile yapılır. `name` şunlardan biridir: `clean`, `brightness`, `rotation`, `blur`. `severity` 1, 2 ya da 3 olur; ana deneylerde **2** kullanılır. Bozulma **yalnızca test kümesine** uygulanır.

## 4\. PatchCore zinciri: imzalar ve boyutlar

Tüm tensörler float32'dir ve kanal boyutu en sondadır. `N` görüntü sayısı, `H'×W'` yama ızgarası, `D` öznitelik boyutu, `M` banka boyutudur.

| Adım | Sahip | Fonksiyon | Girdi → Çıktı |
| :---- | :---- | :---- | :---- |
| 2.1 | İ | `extract_features(model, images, backbone, layers)` | `(B,3,224,224)` → `(B,H',W',D)` |
| 2.2 | İ | `build_memory_bank(train_feats, coreset_ratio, seed)` | `(N,H',W',D)` → `(M,D)` |
| 2.3 | A | `knn_patch_scores(test_feats, bank, batch_size)` | `(N,H',W',D)`, `(M,D)` → `(N,H',W')` |
| 2.3 | A | `anomaly_maps(patch_scores, out_size=224, sigma=4)` | `(N,H',W')` → `(N,224,224)` |
| 2.3 | A | `image_scores(patch_scores)` | `(N,H',W')` → `(N,)` (en yüksek yama skoru) |
| 2.4 | A | `select_threshold(val_image_scores)` | `(n_val,)` → float |
| 2.4 | A | `evaluate(labels, img_scores, masks, maps, threshold)` | → `metrics.csv` sütunlarını içeren dict |

Notlar:

- **Banka boyutu:** `M = max(1, ⌊coreset_ratio · N · H' · W'⌋)`. `expected_bank_size()` (interface.py) bunu hesaplar; 2.5'teki birim testi de bunu kontrol eder.  
- **Boyut kontrolleri:** Her adımın çıktısı `interface.check_features / check_memory_bank / check_patch_scores / check_anomaly_maps` ile kontrol edilir. Yanlış boyut sessizce ilerlemez, hata verir.  
- **Omurga boyutları (kesinleşti, `src/features.py` ile aynı):**

| `backbone` | `layers` | `H'×W'` | `D` |
| :---- | :---- | :---- | :---- |
| `wideresnet50` | `layer2+layer3` (her biri 3×3 yerel ortalama; layer3 bilinear ile 28×28'e büyütülür, kanal ekseninde birleştirilir) | 28×28 | 1536 |
| `dinov2_vits14` | `last` (son blok yama token'ları `x_norm_patchtokens`, CLS hariç; 224/14 \= 16\) | 16×16 | 384 |

`extract_features` çıktıyı CPU'da `float32` ve kanal sonda `(B,H',W',D)` verir. Yama sayısı görüntü başına WRN50 için 784, DINOv2 için 256'dır.

Ablasyonda (3.4) ek ayarlar `src/ablation.py`'deki `extract_ablation_features` ile çıkarılır (boyutlar `ABLATION_FEATURE_SHAPES`'te): WRN50 `layer2` 28×28×512, `layer3` 14×14×1024, `layer1+layer2` 28×28×768; DINOv2 `block6` ve `block9` 16×16×384. Ana ayarlarda `features.extract_features` ile birebir aynı çıktıyı verir (test edildi).

## 5\. Sonuç dosyaları (`results/`)

Dosyalara yalnızca `interface.py` fonksiyonlarıyla yazılır. Fonksiyonlar sütun sırasını ve izin verilen değerleri kontrol eder.

```py
cfg = run_config('patchcore', 'wideresnet50', 'layer2+layer3', coreset_ratio=0.1, n_shot=-1,
                 category='carpet', corruption='blur', severity=2, seed=42)
append_metrics(cfg, metrics_dict, RESULTS_DIR, category_type='texture',
               n_train=252, n_test=117, bank_size=len(bank))
append_image_scores(cfg, 'test', paths, labels, defect_types, img_scores, RESULTS_DIR)
save_patch_scores(cfg, patch_scores, paths, RESULTS_DIR)
```

**Koşuyu tanımlayan sütunlar (`RUN_KEYS`):**

| Sütun | Değerler |
| :---- | :---- |
| `method` | `patchcore`, `autoencoder` |
| `backbone` | `wideresnet50`, `dinov2_vits14`, `cae` (otokodlayıcı) |
| `layers` | serbest metin, örn. `layer2+layer3`, `last` |
| `coreset_ratio` | 0–1 arası (1.0 \= coreset yok); otokodlayıcıda 1.0 |
| `n_shot` | 5, 10, 50 veya **\-1 (= train kümesinin tamamı)** |
| `category` | 15 kategoriden biri |
| `corruption`, `severity` | `clean` için 0; diğerlerinde 1, 2 veya 3 |
| `seed` | 42, 100, 2026 |

**`metrics.csv`:** her koşu × kategori × bozulma × tohum için bir satır. Koşu sütunlarına ek olarak şu sütunlar bulunur: `category_type`, `threshold`, `image_auroc`, `pixel_auroc`, `pro`, `fpr_at_thr`, `tpr_at_thr`, `inference_ms`, `n_train`, `n_test`, `bank_size`, `device`, `who`, `timestamp`.

**`image_scores.csv`:** görüntü başına bir satır, hem val hem test görüntüleri için. Koşu sütunlarına ek olarak `subset`, `image_path`, `label`, `defect_type`, `image_score` bulunur. Başarısızlık analizi (FN/FP), eşiğin yeniden hesaplanması ve Wilcoxon testi bu dosyadan yapılır.

**`patch_scores/<koşu_adı>.npz`:** `(N, H', W')` float16 yama skorları ve görüntü yolları. Isı haritaları `anomaly_maps()` ile bunlardan yeniden üretilir; 224×224 haritaları ayrıca saklamaya gerek yoktur.

**`ae_history.csv`:** yalnızca otokodlayıcı (3.1): her (kategori, tohum) için 50 adımda bir `step`, `train_loss`, `val_loss`, `lr`, `train_s`. Öğrenme eğrileri bu dosyadan çizilir. Otokodlayıcının `metrics.csv` satırlarında `method=autoencoder`, `backbone=cae`, `layers=cae`, `coreset_ratio=1.0`, `bank_size` boş. Otokodlayıcının yama skoru yoktur (haritası piksel düzeyinde yeniden üretim hatasıdır), bu yüzden `patch_scores/` yalnızca PatchCore klasörlerinde bulunur.

**Alt klasörler:** Ana deneylerin sonuçları ayrı klasörlerde, her birinde aynı biçimde `metrics.csv`, `image_scores.csv` ve `patch_scores/` var: `results/patchcore_wrn50/` (3.2, İ), `results/patchcore_dinov2/` (3.3, A). İki Colab aynı CSV'ye yazmasın diye ayrıldılar; 4.1'de birleştirilir. `results/deneme_26/` 2.6 denemesidir, ana tablolara girmez.

**`results/ablation/`** (3.4): `metrics.csv` ve `image_scores.csv` (yalnızca temiz test + val, yama skoru yok), `val_selection.csv` (koşu sütunları + sentetik kusurlu val'deki `val_image_auroc`, `val_pixel_auroc`, `val_pro`), `ablation_summary.csv` (eksen başına 15 kategori ortalaması). 15 kategori × 28 ayar = 420 satır. Ana ayar satırları (WRN50 `layer2+layer3` ve DINOv2 `last`, %10 coreset, `n_shot = -1`, tohum 42) 3.2/3.3 satırlarının tekrarıdır; bu klasör 4.1'deki ana tablolara eklenmez, yalnızca ablasyon tablo ve şekli (`figures/fig_ablation.png`) için kullanılır.

## 6\. Deney kuralları

1. **Eşik:** Sabit eşik **temiz** (`clean`) val görüntülerinin skorlarından `metrics.select_threshold` ile seçilir (%99 yüzdelik; skor > eşik ise kusurlu). Aynı eşik bozulmalı testlerde de kullanılır. Hipotez 2'nin sorusu budur: laboratuvarda ayarlanan sistem, sahadaki zararsız değişimlerde ne kadar yanlış alarm verir?  
2. **Seçimler:** Katman, coreset oranı ve eşik gibi seçimler val ile yapılır, test sonuçlarına bakılarak yapılmaz. Val'de kusur olmadığı için ablasyon seçimlerinde val görüntülerinin sentetik kusurlu kopyaları kullanılır (`make_pseudo_anomalies`, CutPaste tarzı).  
3. **Tohumlar:** 42, 100 ve 2026 kullanılır. Tohum coreset seçimini ve az örnekli örnek seçimini etkiler; train/val ayrımını etkilemez.  
4. **Ön işleme:** Kısa kenar 256'ya getirilir, ortadan 224×224 kesilir. Kusuru kesilen görüntüler `results/crop_coverage.csv` dosyasında listelidir; bunlar başarısızlık analizinde ayrıca belirtilir.  
5. **Çıkarım süresi:** Aynı tür donanımda ölçülür ve hangi aygıtta ölçüldüğü `device` sütununa yazılır.