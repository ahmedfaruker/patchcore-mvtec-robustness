# PatchCore DINOv2 sonuçları (iş akışı 3.3)

Bu klasör, **PatchCore + DINOv2 ViT-S/14** deneyinin ham sonuçlarını içerir. Hepsi `01_backbone_patchcore_dinov2_A.ipynb` içindeki 3.3 koşusundan (hücre E) gelir. Bu notebook İrem'in `01_backbone_patchcore.ipynb` dosyasının Ahmet'teki kopyasıdır; hücre A ve B aynıdır, koşu İrem'in `run_patchcore_grid` fonksiyonuyla yapılır. Dosyalar silinmez ve üzerine yazılmaz; yalnızca `append_*` fonksiyonlarıyla eklenir.

Deney, WRN50 deneyiyle (`results/patchcore_wrn50/`, 3.2) birebir aynı koşullarda yapıldı. İki deney arasında yalnızca omurga değişir.

## Deney tanımı

| Ayar | Değer |
|---|---|
| Yöntem / omurga | `patchcore` / `dinov2_vits14` (`last`: son bloğun yama token'ları, CLS hariç; yama ızgarası 16×16, D = 384) |
| Coreset oranı | 0,1 (k-center greedy); `n_shot = -1` (train'in tamamı) |
| Kategoriler | MVTec AD'nin 15 kategorisi |
| Tohumlar | 42, 100, 2026 |
| Koşullar | `clean` (şiddet 0); `brightness` ×1,20, `rotation` 5°, `blur` σ = 1 (şiddet 2) |
| Eşik | Her (kategori, tohum) için temiz val skorlarının %99 yüzdeliği; bozulmalı testlerde aynı eşik kullanılır |
| Veri ayrımı | train %90 (hafıza bankası), val %10 (eşik), test = resmi test kümesi; bozulma yalnızca teste uygulanır |

Toplam: 15 kategori × 3 tohum × 4 koşul = **180 satır**. T4'te ~40 dk.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `metrics.csv` | Koşu başına bir satır (180). Koşu sütunları + `category_type`, `threshold`, `image_auroc`, `pixel_auroc`, `pro`, `fpr_at_thr`, `tpr_at_thr`, `inference_ms`, `n_train`, `n_test`, `bank_size`, `device`, `who`, `timestamp` |
| `image_scores.csv` | Görüntü başına bir satır; hem `val` hem `test` (`subset` sütunu). Koşu sütunları + `image_path`, `label`, `defect_type`, `image_score`. Eşiğin yeniden hesabı, FN/FP analizi ve Wilcoxon testi bu dosyadan yapılır |
| `patch_scores/*.npz` | Koşu başına yama skorları `(N, 16, 16)` float16 ve görüntü yolları. 224×224 ısı haritaları `anomaly_maps()` ile bunlardan yeniden üretilir |

`patch_scores` dosya adı biçimi:

```
patchcore_dinov2_vits14_last_r0.1_n-1_<kategori>_<bozulma><şiddet>_s<tohum>.npz
```

Örnek: `patchcore_dinov2_vits14_last_r0.1_n-1_carpet_brightness2_s42.npz`

## Nasıl okunur

```python
from interface import load_results
metrics, scores = load_results('<bu klasörün yolu>')
```

WRN50 ile karşılaştırmak için iki klasörün `metrics.csv` dosyaları alt alta eklenir; `backbone` sütunu omurgayı ayırır.

## Bilinmesi gerekenler

- `fpr_at_thr`: normal **test** görüntülerinde alarm oranı. `tpr_at_thr`: kusurlu test görüntülerinde yakalama oranı. Hipotez 2'de temiz FPR ile bozulmalı FPR farkı birlikte raporlanır.
- `inference_ms`: görüntü başına ms; WRN50 klasörüyle aynı yöntemle ölçüldü (öznitelik çıkarma kategori × bozulma başına bir kez, skorlama ve harita her tohum için ayrı, ikisi toplanır).
- Isı haritaları WRN50'ninkinden daha kabadır (16×16 ızgara, WRN50'de 28×28). Küçük kusurların yerelleştirmesinde (PRO) bu fark görülür.
- Banka boyutu 1.382 (toothbrush) ile 9.011 arasında; WRN50'ninkinden yaklaşık 3 kat küçük.
- Az normal test görüntüsü olan kategorilerde (bottle: 20, toothbrush: 12) FPR kaba ve oynak çıkar.
- `who` sütununda `A` yazar.
- Denetim (3.5): satırlar tam, tekrar ve NaN yok; image AUROC, eşik, FPR ve TPR `image_scores.csv`'den yeniden hesaplanınca `metrics.csv` ile aynı; 180 `patch_scores` dosyasının hepsi var. Carpet tohum 42 sonucu 2.4 ön denemesiyle aynı (image AUROC 0,998).

## Başka nerede ne var

- WRN50 sonuçları (3.2): `results/patchcore_wrn50/`.
- Otokodlayıcı temel çizgisi: `results/metrics.csv` ve `results/image_scores.csv` (`method = autoencoder`).
- Ablasyonlar (3.4): `results/ablation/`; ana tablolara girmez.
- 2.6 denemesi (carpet + bottle, tohum 42): `results/deneme_26/`; ana tablolara girmez.
- Sonuçların özeti ve yorumları: `DURUM.md`.
