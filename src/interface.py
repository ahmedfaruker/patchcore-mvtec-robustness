"""Modüller arası ortak arayüz (iş akışı 1.5).

Bu dosya iki şeyi sabitler:
  1) Modüller arasında dolaşan tensörlerin boyutları (check_* fonksiyonları)
  2) Ortak sonuç dosyalarının formatı (results/metrics.csv, results/image_scores.csv,
     results/patch_scores/*.npz)

Akış ve sahipler:
  [İ] extract_features(model, images)          images (B,3,224,224) -> feats (B,H',W',D)
  [İ] build_memory_bank(train_feats, r, seed)   (N,H',W',D)          -> bank  (M,D)
  [A] knn_patch_scores(test_feats, bank)        (N,H',W',D),(M,D)    -> patch (N,H',W')
  [A] anomaly_maps(patch, out_size=224)         (N,H',W')            -> maps  (N,224,224)
  [A] image_scores(patch)                       (N,H',W')            -> (N,)  = en yüksek yama skoru
  [A] select_threshold(val_scores)              temiz val skorları   -> float eşik
  [A] evaluate(labels, img_scores, masks, maps, thr) -> dict (metrics.csv sütunları)
Tüm tensörler float32, kanal sonda (channel-last); fonksiyonlar CPU veya GPU tensörü kabul eder.
"""
import os
import time
from typing import Iterable, Optional

import numpy as np
import pandas as pd
import torch

IMAGE_SIZE = 224

# Bir koşuyu tekil olarak tanımlayan sütunlar (aynı değerler = aynı deney)
RUN_KEYS = ['method', 'backbone', 'layers', 'coreset_ratio', 'n_shot',
            'category', 'corruption', 'severity', 'seed']
# İzin verilen değerler (serbest metin hatası olmasın diye)
METHODS = ['patchcore', 'autoencoder']
BACKBONES = ['wideresnet50', 'dinov2_vits14', 'cae']
CORRUPTION_NAMES = ['clean', 'brightness', 'rotation', 'blur']
N_SHOT_ALL = -1  # n_shot = -1 -> train kümesinin tamamı

# results/metrics.csv: koşu x kategori x bozulma x tohum başına BİR satır
METRIC_COLUMNS = RUN_KEYS + [
    'category_type',   # 'texture' / 'object'
    'threshold',       # temiz val skorlarından seçilen sabit eşik
    'image_auroc', 'pixel_auroc', 'pro',
    'fpr_at_thr',      # normal test görüntülerinde eşiği aşan oran (yanlış alarm)
    'tpr_at_thr',      # kusurlu test görüntülerinde eşiği aşan oran
    'inference_ms',    # görüntü başına ortalama çıkarım süresi (öznitelik + skor + harita)
    'n_train', 'n_test', 'bank_size',
    'device', 'who', 'timestamp',
]
# results/image_scores.csv: görüntü başına BİR satır (val + test); Wilcoxon, FN/FP analizi için
SCORE_COLUMNS = RUN_KEYS + ['subset', 'image_path', 'label', 'defect_type', 'image_score']


# ----------------------------------------------------------------------------- boyut kontrolleri
def check_features(feats: torch.Tensor, n: Optional[int] = None) -> torch.Tensor:
    """Öznitelik: (N, H', W', D), float32, sonlu değerler."""
    assert isinstance(feats, torch.Tensor) and feats.dim() == 4, \
        f'öznitelik (N, H\', W\', D) olmalı, gelen: {tuple(getattr(feats, "shape", ()))}'
    assert feats.dtype == torch.float32, f'float32 olmalı, gelen {feats.dtype}'
    assert torch.isfinite(feats).all(), 'öznitelikte NaN/inf var'
    if n is not None:
        assert feats.shape[0] == n, f'N={feats.shape[0]}, beklenen {n}'
    return feats


def check_memory_bank(bank: torch.Tensor, d: Optional[int] = None) -> torch.Tensor:
    """Hafıza bankası: (M, D), float32, M >= 1."""
    assert isinstance(bank, torch.Tensor) and bank.dim() == 2 and bank.shape[0] >= 1, \
        f'banka (M, D) olmalı, gelen: {tuple(getattr(bank, "shape", ()))}'
    assert bank.dtype == torch.float32
    if d is not None:
        assert bank.shape[1] == d, f'D={bank.shape[1]}, öznitelik D={d} ile uyuşmuyor'
    return bank


def expected_bank_size(n_patches: int, coreset_ratio: float) -> int:
    """Coreset sonrası banka boyutu: M = max(1, floor(oran * yama sayısı))."""
    return max(1, int(n_patches * coreset_ratio))


def check_patch_scores(scores: torch.Tensor, feats_shape=None) -> torch.Tensor:
    """Yama skorları: (N, H', W'), negatif olmayan (uzaklık)."""
    assert scores.dim() == 3, f'yama skoru (N, H\', W\') olmalı, gelen {tuple(scores.shape)}'
    assert (scores >= 0).all(), 'uzaklık negatif olamaz'
    if feats_shape is not None:
        assert tuple(scores.shape) == tuple(feats_shape[:3])
    return scores


def check_anomaly_maps(maps: torch.Tensor, n: Optional[int] = None) -> torch.Tensor:
    """Isı haritası: (N, 224, 224) — maske (N, 1, 224, 224)'in kanal boyutu atılmış haliyle aynı boyut."""
    assert maps.dim() == 3 and tuple(maps.shape[1:]) == (IMAGE_SIZE, IMAGE_SIZE), \
        f'harita (N, {IMAGE_SIZE}, {IMAGE_SIZE}) olmalı, gelen {tuple(maps.shape)}'
    if n is not None:
        assert maps.shape[0] == n
    return maps


# ----------------------------------------------------------------------------- sonuç dosyaları
def run_config(method, backbone, layers, coreset_ratio, n_shot, category,
               corruption, severity, seed) -> dict:
    """RUN_KEYS sözlüğü üretir ve değerleri doğrular."""
    assert method in METHODS, method
    assert backbone in BACKBONES, backbone
    assert corruption in CORRUPTION_NAMES, corruption
    if corruption == 'clean':
        assert severity == 0, "clean için severity 0 olmalı"
    return dict(method=method, backbone=backbone, layers=str(layers),
                coreset_ratio=float(coreset_ratio), n_shot=int(n_shot), category=category,
                corruption=corruption, severity=int(severity), seed=int(seed))


def run_name(cfg: dict) -> str:
    """Dosya adı için kısa, tekil isim."""
    return ('{method}_{backbone}_{layers}_r{coreset_ratio:g}_n{n_shot}_{category}_'
            '{corruption}{severity}_s{seed}').format(**cfg).replace('+', '-').replace('/', '-')


def _append_csv(df: pd.DataFrame, path: str, columns: list):
    missing = [c for c in columns if c not in df.columns]
    assert not missing, f'eksik sütunlar: {missing}'
    df = df[columns]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, mode='a', header=not os.path.exists(path), index=False)


def append_metrics(cfg: dict, metrics: dict, results_dir: str, **extra):
    """metrics.csv'ye bir satır ekler. metrics: evaluate() çıktısı; extra: n_train, bank_size vb."""
    row = {**cfg, **metrics, **extra}
    row.setdefault('who', os.environ.get('PROJECT_USER', ''))
    row.setdefault('device', 'cuda' if torch.cuda.is_available() else 'cpu')
    row.setdefault('timestamp', time.strftime('%Y-%m-%d %H:%M:%S'))
    for c in METRIC_COLUMNS:
        row.setdefault(c, np.nan)
    _append_csv(pd.DataFrame([row]), os.path.join(results_dir, 'metrics.csv'), METRIC_COLUMNS)


def append_image_scores(cfg: dict, subset: str, image_paths: Iterable[str], labels, defect_types,
                        scores, results_dir: str):
    """image_scores.csv'ye görüntü başına satır ekler (subset: 'val' veya 'test')."""
    assert subset in ('val', 'test')
    scores = scores.detach().cpu().numpy() if isinstance(scores, torch.Tensor) else np.asarray(scores)
    df = pd.DataFrame(dict(subset=subset, image_path=list(image_paths), label=list(labels),
                           defect_type=list(defect_types), image_score=scores.astype(float)))
    for k, v in cfg.items():
        df[k] = v
    _append_csv(df, os.path.join(results_dir, 'image_scores.csv'), SCORE_COLUMNS)


def save_patch_scores(cfg: dict, patch_scores: torch.Tensor, image_paths, results_dir: str) -> str:
    """Yama skorlarını (N, H', W') float16 olarak kaydeder (~5 MB / kategori-koşu).
    Isı haritaları gerektiğinde anomaly_maps() ile bunlardan yeniden üretilir; 224x224
    haritaları saklamaya gerek kalmaz (başarısızlık analizi ve demo için)."""
    d = os.path.join(results_dir, 'patch_scores')
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, run_name(cfg) + '.npz')
    np.savez_compressed(path, patch_scores=patch_scores.detach().cpu().numpy().astype(np.float16),
                        image_paths=np.array(list(image_paths)))
    return path


def load_results(results_dir: str):
    """(metrics_df, scores_df) döndürür; dosya yoksa boş DataFrame."""
    def _read(name, cols):
        p = os.path.join(results_dir, name)
        return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=cols)
    return _read('metrics.csv', METRIC_COLUMNS), _read('image_scores.csv', SCORE_COLUMNS)


# ----------------------------------------------------------------------------- sahte veri
def fake_features(n: int, h: int = 28, w: int = 28, d: int = 64, seed: int = 0,
                  anomaly_box: Optional[tuple] = None) -> torch.Tensor:
    """Birbirini beklemeden çalışmak için sahte öznitelik (N, H', W', D).
    anomaly_box=(y0, y1, x0, x1): bu bölgedeki yamalar normal dağılımdan uzaklaştırılır."""
    g = torch.Generator().manual_seed(seed)
    f = torch.randn(n, h, w, d, generator=g)
    if anomaly_box is not None:
        y0, y1, x0, x1 = anomaly_box
        f[:, y0:y1, x0:x1] += 4.0
    return f
