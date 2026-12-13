# PatchCore ablasyon sonuçları (iş akışı 3.4)

Bu klasör, PatchCore'un ayarlarını tek tek değiştiren ablasyon deneylerinin ham sonuçlarını içerir. Hepsi `02_baseline_and_ablations.ipynb` içindeki 3.4 bölümünden gelir: tam koşu hücresi bu dosyaları yazar, özet hücresi `ablation_summary.csv` dosyasını ve `figures/fig_ablation.png` şeklini üretir. Kod `src/ablation.py` dosyasındadır. Dosyalar yalnızca `append_*` fonksiyonlarıyla eklenir.

**Bu klasör ana tablolara (4.1) eklenmez.** Yalnızca temiz test içerir; çoğu ayar tek tohumla koşuldu. Ana ayar satırları 3.2 ve 3.3'teki tohum 42 satırlarının tekrarıdır ve onlarla birebir aynıdır.

## Deney tanımı

Her eksende diğer ayarlar ana ayarda tutulur. Ana ayar: WRN50 `layer2+layer3` ve DINOv2 `last`, %10 coreset, train'in tamamı (`n_shot = -1`).

| Eksen | Omurga | Denenen ayarlar (`layers`, `coreset_ratio`, `n_shot`) | Tohum |
|---|---|---|---|
| Katman | WRN50 | `layer2` (28×28×512), `layer3` (14×14×1024), `layer1+layer2` (28×28×768), **`layer2+layer3`** (28×28×1536) | 42 |
| Blok | DINOv2 | `block6`, `block9`, **`last`** (12. blok); hepsi 16×16×384 | 42 |
| Coreset oranı | WRN50 | 0,01 · 0,05 · **0,1** · 1,0 (coreset yok) | 42 |
| Eğitim örnek sayısı | WRN50 ve DINOv2 | 5 · 10 · 50 · **tümü** | 42, 100, 2026 |

Kalın olanlar ana ayardır; bir kez koşulur ve birden çok eksende kullanılır. Kategori başına 28 koşu, 15 kategoride **420 satır**. T4'te ~2 saat.

| Ayar | Değer |
|---|---|
| Kategoriler | MVTec AD'nin 15 kategorisi |
| Koşul | yalnızca `clean` (bozulmalar ana deneylerde) |
| Eşik | her koşu için temiz val skorlarının %99 yüzdeliği (ana deneylerle aynı) |
| Az örnekli seçim | `n_shot` görüntü, train'den tohuma bağlı olarak tekrarsız seçilir (`sample_train_indices`) |

## Seçim: sentetik kusurlu val

Katman ve coreset seçimi testle değil val'le yapılmalı (README §6), ama val'de yalnızca normal görüntü var. Bu yüzden her val görüntüsünün bir de sentetik kusurlu kopyası üretilir (`make_pseudo_anomalies`, CutPaste tarzı, Li ve ark. 2021): görüntüden kesilen bir dikdörtgenin rengi biraz oynatılır ve aynı görüntüde başka bir yere yapıştırılır. Parça görüntünün %2–15'i kadardır. Kategori başına sentetik küme sabittir, yani her ayar aynı kümeyle karşılaştırılır.

- Katman/blok: sentetik val image AUROC'u en yüksek ayar; fark 0,005'ten küçükse val PRO'su yüksek olan.
- Coreset: val AUROC'u en iyinin 0,005 yakınındaki en küçük oran.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `metrics.csv` | Koşu başına bir satır (420), ortak format (README §5). `n_train` az örnekli koşularda 5, 10 veya 50; `bank_size` gerçek banka boyutu |
| `image_scores.csv` | Görüntü başına bir satır; `val` (temiz val, eşik için) ve `test`. Sentetik kusurlu val görüntülerinin skorları burada **yok** |
| `val_selection.csv` | Koşu başına bir satır (420): koşu sütunları + sentetik kusurlu val'deki `val_image_auroc`, `val_pixel_auroc`, `val_pro`, ayrıca `n_val`, `n_pseudo`, `n_train`, `bank_size`. Tam koşu hücresi bu satırı her koşunun en sonunda yazar; kesilen koşu bu dosyaya bakıp kaldığı yerden devam eder |
| `ablation_summary.csv` | Eksen × ayar başına 15 kategori ortalaması (val ve test ölçütleri, `inference_ms`, `bank_size`, örnek sayısında tohumlar arası std) ve `seçim` sütunu (val seçimi / test en iyisi) |

Yama skorları (`patch_scores/`) bilerek saklanmadı: ablasyonda ısı haritası analizi yapılmıyor.

## Nasıl okunur

```python
from interface import load_results
from ablation import load_val_selection
metrics, scores = load_results('<bu klasörün yolu>')
val_sel = load_val_selection('<bu klasörün yolu>')
```

Bir eksenin satırları `backbone`, `layers`, `coreset_ratio` ve `n_shot` sütunlarıyla süzülür (`ABLATION_AXES`, `src/ablation.py`).

## Bilinmesi gerekenler

- `inference_ms` öznitelik çıkarma + skorlama + harita, görüntü başına; ana deneylerdeki gibi ölçüldü ama bozulma ve görüntü yükleme yok, bu yüzden 3.2/3.3'teki değerlerle doğrudan karşılaştırılmamalı. Eksen içinde karşılaştırılır.
- Val kategori başına 6–39 görüntü; sentetik kusurlu kopya sayısı da aynı (`n_pseudo = n_val`).
- Sentetik val doygun çıktı: koşuların %82'sinde sentetik val image AUROC 1,0. İyi ayarları birbirinden ayırmakta zayıf (testle Spearman 0,14); raporda sınırlılık olarak yazılacak.
- `who` sütununda `A` yazar.
- Denetim (3.5): 420 satır, tekrar ve NaN yok; image AUROC, eşik, FPR ve TPR `image_scores.csv`'den yeniden hesaplanınca `metrics.csv` ile aynı.

## Başka nerede ne var

- Ana deneyler: `results/patchcore_wrn50/` (3.2), `results/patchcore_dinov2/` (3.3), otokodlayıcı `results/metrics.csv` (3.1).
- Bulgular ve tablo: `DURUM.md` (Ablasyonlar bölümü). Şekil: `figures/fig_ablation.png`.
