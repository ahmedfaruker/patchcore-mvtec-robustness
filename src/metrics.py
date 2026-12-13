"""Değerlendirme metrikleri (iş akışı 2.4).

  select_threshold : temiz val görüntü skorlarından sabit eşik (yüzdelik)
  pro_curve        : PRO eğrisi (FPR, PRO noktaları), Bergmann ve ark. 2021 tanımı
  pro_score        : PRO eğrisinin FPR <= 0.3 altındaki alanı / 0.3   -> [0, 1]
  evaluate         : metrics.csv sütunları: threshold, image_auroc, pixel_auroc,
                     pro, fpr_at_thr, tpr_at_thr
  measure_ms       : görüntü başına çıkarım süresi (GPU senkronlu)

Kural: eşik test verisinden DEĞİL, temiz val skorlarından seçilir; bozulmalı
testlerde aynı eşik kullanılır (Hipotez 2).
"""
import time

import numpy as np
import torch
from scipy import ndimage
from sklearn.metrics import roc_auc_score

DEFAULT_VAL_QUANTILE = 0.99   # val'de ~%1 yanlış alarm; küçük val'de ~en büyük skor
PRO_FPR_LIMIT = 0.3           # PRO alanı FPR in [0, 0.3] aralığında (MVTec standardı)
_PRO_STRUCTURE = np.ones((3, 3), dtype=int)   # 8-komşuluk: çapraz pikseller aynı bölge


def _to_numpy(x):
    if isinstance(x, torch.Tensor):
        return x.detach().cpu().numpy()
    return np.asarray(x)


def _as_masks_and_maps(masks, maps):
    """(N,H,W) veya (N,1,H,W) -> bool (N,H,W) maske, float64 (N,H,W) harita."""
    m, a = _to_numpy(masks), _to_numpy(maps)
    if m.ndim == 4 and m.shape[1] == 1:
        m = m[:, 0]
    if a.ndim == 4 and a.shape[1] == 1:
        a = a[:, 0]
    if m.ndim != 3 or m.shape != a.shape:
        raise ValueError(f'maske {m.shape} ve harita {a.shape} (N,H,W) olmalı ve eşleşmeli')
    a = a.astype(np.float64)
    if not np.isfinite(a).all():
        raise ValueError('haritada NaN/inf var')
    return m > 0.5, a


def _safe_auroc(y_true, y_score):
    """Tek sınıf varsa AUROC tanımsızdır -> NaN."""
    y_true = np.asarray(y_true).astype(int).ravel()
    if y_true.min() == y_true.max():
        return float('nan')
    return float(roc_auc_score(y_true, np.asarray(y_score).ravel()))


def select_threshold(val_image_scores, q=DEFAULT_VAL_QUANTILE):
    """Temiz val (yalnızca normal) görüntü skorlarının q yüzdeliği -> sabit eşik.

    Karar kuralı: skor > eşik ise "kusurlu".
    """
    v = _to_numpy(val_image_scores).astype(np.float64).ravel()
    if v.size == 0:
        raise ValueError('val skoru yok')
    if not np.isfinite(v).all():
        raise ValueError('val skorlarında NaN/inf var')
    if not 0.0 < q <= 1.0:
        raise ValueError('q (0, 1] aralığında olmalı')
    return float(np.quantile(v, q))


def pro_curve(masks, maps):
    """PRO eğrisi: eşik yukarıdan aşağı inerken (FPR, PRO) noktaları.

    FPR = normal piksellerde alarm oranı (tüm test görüntüleri),
    PRO = her bağlantılı kusur bölgesinin alarm kapsama oranının bölgeler
          üzerinden ortalaması (küçük ve büyük kusur eşit ağırlıkta).
    Tüm pikseller bir kez sıralanır ve katkılar kümülatif toplanır (kesin, hızlı).
    Dönüş: fprs, pros (ilk nokta (0, 0), FPR azalmayan).
    """
    m, a = _as_masks_and_maps(masks, maps)
    pro_w = np.zeros(a.shape, dtype=np.float64)   # piksel -> 1/bölge_boyutu
    n_regions = 0
    for i in range(len(m)):
        lab, k = ndimage.label(m[i], structure=_PRO_STRUCTURE)
        if k:
            sizes = np.bincount(lab.ravel())
            w = np.zeros(k + 1, dtype=np.float64)
            w[1:] = 1.0 / sizes[1:]
            pro_w[i] = w[lab]
        n_regions += k
    n_ok = int((~m).sum())
    if n_regions == 0 or n_ok == 0:
        raise ValueError('PRO için hem kusur bölgesi hem normal piksel gerekli')

    s = a.ravel()
    order = np.argsort(-s, kind='stable')
    s = s[order]
    fprs = np.cumsum((~m).ravel()[order], dtype=np.float64) / n_ok
    pros = np.cumsum(pro_w.ravel()[order]) / n_regions
    last = np.append(s[1:] != s[:-1], True)        # eşit skorlar tek eşik
    fprs = np.concatenate([[0.0], np.clip(fprs[last], 0.0, 1.0)])
    pros = np.concatenate([[0.0], np.clip(pros[last], 0.0, 1.0)])
    return fprs, pros


def _area_up_to(x, y, x_max):
    """Azalmayan x üzerinde [0, x_max] altındaki yamuk alanı (x_max'ta doğrusal ara değer)."""
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    j = int(np.searchsorted(x, x_max, side='right'))   # x[:j] <= x_max
    xs, ys = x[:j], y[:j]
    area = float(np.sum((xs[1:] - xs[:-1]) * (ys[1:] + ys[:-1]) / 2.0))
    if j < len(x) and xs[-1] < x_max:
        y_end = ys[-1] + (y[j] - ys[-1]) * (x_max - xs[-1]) / (x[j] - xs[-1])
        area += (x_max - xs[-1]) * (ys[-1] + y_end) / 2.0
    return area


def pro_score(masks, maps, fpr_limit=PRO_FPR_LIMIT):
    """PRO eğrisinin FPR in [0, fpr_limit] altındaki alanı / fpr_limit -> [0, 1]."""
    fprs, pros = pro_curve(masks, maps)
    return float(_area_up_to(fprs, pros, fpr_limit) / fpr_limit)


def evaluate(labels, img_scores, masks=None, maps=None, threshold=None,
             pro_fpr_limit=PRO_FPR_LIMIT):
    """Bir koşunun test metrikleri (interface.METRIC_COLUMNS adlarıyla).

    labels (N,) 0/1, img_scores (N,), masks/maps (N,H,W) [ops.], threshold [ops.]
    fpr_at_thr: normal TEST görüntülerinde alarm oranı (Hipotez 2'nin ölçüsü)
    tpr_at_thr: kusurlu test görüntülerinde yakalama oranı
    Hesaplanamayan metrik NaN olur. inference_ms çağıran tarafından ölçülür.
    """
    y = _to_numpy(labels).astype(int).ravel()
    s = _to_numpy(img_scores).astype(np.float64).ravel()
    if y.shape != s.shape:
        raise ValueError(f'labels {y.shape} ve img_scores {s.shape} eşleşmiyor')
    if not set(np.unique(y)) <= {0, 1}:
        raise ValueError('labels yalnızca 0/1 olmalı')
    if not np.isfinite(s).all():
        raise ValueError('görüntü skorlarında NaN/inf var')

    nan = float('nan')
    out = dict(threshold=nan, image_auroc=_safe_auroc(y, s), pixel_auroc=nan,
               pro=nan, fpr_at_thr=nan, tpr_at_thr=nan)
    if threshold is not None:
        pred = s > threshold
        out['threshold'] = float(threshold)
        if (y == 0).any():
            out['fpr_at_thr'] = float(pred[y == 0].mean())
        if (y == 1).any():
            out['tpr_at_thr'] = float(pred[y == 1].mean())
    if masks is not None and maps is not None:
        m, a = _as_masks_and_maps(masks, maps)
        if len(m) != len(y):
            raise ValueError('maske/harita sayısı etiket sayısıyla eşleşmiyor')
        out['pixel_auroc'] = _safe_auroc(m, a)
        if m.any() and (~m).any():
            out['pro'] = pro_score(m, a, pro_fpr_limit)
    return out


def measure_ms(fn, *args, n_items=1, **kwargs):
    """fn(*args, **kwargs) sonucunu ve öğe başına süreyi (ms) döndürür."""
    sync = torch.cuda.is_available()
    if sync:
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    out = fn(*args, **kwargs)
    if sync:
        torch.cuda.synchronize()
    return out, 1000.0 * (time.perf_counter() - t0) / max(1, n_items)
