"""Ablasyonlar (iş akışı 3.4): katman, coreset oranı, eğitim örnek sayısı.

extract_ablation_features : features.extract_features'ın genişletilmiş hali; ek katman / blok seçenekleri.
    wideresnet50  : layer2 (28x28x512), layer3 (14x14x1024), layer1+layer2 (28x28x768), layer2+layer3 (28x28x1536)
    dinov2_vits14 : block6, block9 (ara blok yama token'ları, son LayerNorm uygulanmış), last (= block12)
    'layer2+layer3' ve 'last' features.extract_features ile birebir aynı çıktıyı verir (birim testi).
make_pseudo_anomalies : val'de seçim yapabilmek için sentetik kusur (CutPaste tarzı: görüntüden kesilen
    dikdörtgen renk oynatılarak başka bir yere yapıştırılır). Val yalnızca normal içerdiği için seçim
    ölçütü: normal val görüntüleri ve onların sentetik kusurlu kopyaları arasında AUROC / PRO.
sample_train_indices : az örnekli deneyler için train kümesinden tohuma bağlı örnek seçimi.
ABLATION_AXES / ablation_run_list : koşu listesi (eksen başına ayarlar, tekrar edenler bir kez).
append_val_selection / load_val_selection : results/ablation/val_selection.csv (val ölçütleri).
"""
import math
import os
import time

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from mvtec_data import IMAGENET_MEAN, IMAGENET_STD
from interface import RUN_KEYS, N_SHOT_ALL

ABLATION_FEATURE_SHAPES = {             # (H', W', D)
    ('wideresnet50', 'layer2'): (28, 28, 512),
    ('wideresnet50', 'layer3'): (14, 14, 1024),
    ('wideresnet50', 'layer1+layer2'): (28, 28, 768),
    ('wideresnet50', 'layer2+layer3'): (28, 28, 1536),
    ('dinov2_vits14', 'block6'): (16, 16, 384),
    ('dinov2_vits14', 'block9'): (16, 16, 384),
    ('dinov2_vits14', 'last'): (16, 16, 384),
}
_ABL_DINO_BLOCK = {'block6': 5, 'block9': 8, 'last': 11}     # 0 tabanlı blok indeksi (ViT-S/14: 12 blok)

PSEUDO_AREA = (0.02, 0.15)      # yapıştırılan parçanın görüntü alanına oranı
PSEUDO_ASPECT = (0.3, 3.3)      # en/boy oranı (log-düzgün)
PSEUDO_JITTER = 0.1             # kanal başına kazanç 1±j, kayma ±j  (CutPaste'teki ColorJitter 0.1'e yakın)
PSEUDO_SEED = 0                 # kategori başına sabit: her ayar AYNI sentetik kümeyle karşılaştırılır

ABLATION_AXES = {
    # eksen: (omurga, katman listesi, coreset oranları, n_shot listesi, tohumlar)
    'wrn_layers':  ('wideresnet50', ['layer2', 'layer3', 'layer1+layer2', 'layer2+layer3'], [0.1], [N_SHOT_ALL], [42]),
    'dino_layers': ('dinov2_vits14', ['block6', 'block9', 'last'], [0.1], [N_SHOT_ALL], [42]),
    'coreset':     ('wideresnet50', ['layer2+layer3'], [0.01, 0.05, 0.1, 1.0], [N_SHOT_ALL], [42]),
    'n_shot_wrn':  ('wideresnet50', ['layer2+layer3'], [0.1], [5, 10, 50], [42, 100, 2026]),
    'n_shot_dino': ('dinov2_vits14', ['last'], [0.1], [5, 10, 50], [42, 100, 2026]),
}
ABLATION_REFERENCE = {'wideresnet50': ('layer2+layer3', 0.1), 'dinov2_vits14': ('last', 0.1)}  # ana deney ayarı

VAL_SELECTION_COLUMNS = RUN_KEYS + ['category_type', 'val_image_auroc', 'val_pixel_auroc', 'val_pro',
                                    'n_val', 'n_pseudo', 'n_train', 'bank_size', 'who', 'timestamp']


def _abl_normalize(x: torch.Tensor) -> torch.Tensor:
    mean = torch.tensor(IMAGENET_MEAN, device=x.device).view(1, 3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=x.device).view(1, 3, 1, 1)
    return (x - mean) / std


@torch.no_grad()
def extract_ablation_features(model, images: torch.Tensor, backbone: str, layers: str) -> torch.Tensor:
    """images (B,3,224,224) ImageNet-normalize -> (B,H',W',D) float32 CPU.
    WRN50: her katmana 3x3 yerel ortalama (features.py ile aynı). layer3 tek başına kendi 14x14 ızgarasında
    kalır; layer1+layer2'de layer1 (56x56) 2x2 ortalamayla 28x28'e indirilir (banka 4 kat büyümesin diye).
    DINOv2: get_intermediate_layers(norm=True); son blok x_norm_patchtokens ile aynıdır."""
    assert (backbone, layers) in ABLATION_FEATURE_SHAPES, \
        f'desteklenmeyen (backbone, layers): {(backbone, layers)}; geçerli: {list(ABLATION_FEATURE_SHAPES)}'
    assert images.dim() == 4 and images.shape[1] == 3, f'(B,3,H,W) olmalı, gelen {tuple(images.shape)}'
    device = next(model.parameters()).device
    x = images.to(device, dtype=torch.float32)

    if backbone == 'wideresnet50':
        x = model.maxpool(model.relu(model.bn1(model.conv1(x))))
        l1 = model.layer1(x)                                         # (B, 256, 56, 56)
        l2 = model.layer2(l1)                                        # (B, 512, 28, 28)
        pool = lambda t: F.avg_pool2d(t, kernel_size=3, stride=1, padding=1)
        if layers == 'layer2':
            f = pool(l2)
        elif layers == 'layer3':
            f = pool(model.layer3(l2))                               # (B, 1024, 14, 14)
        elif layers == 'layer1+layer2':
            f = torch.cat([F.avg_pool2d(pool(l1), kernel_size=2), pool(l2)], dim=1)
        else:  # layer2+layer3 (features.py ile aynı işlem sırası)
            l3 = model.layer3(l2)
            p2, p3 = pool(l2), pool(l3)
            p3 = F.interpolate(p3, size=p2.shape[-2:], mode='bilinear', align_corners=False)
            f = torch.cat([p2, p3], dim=1)
        feats = f.permute(0, 2, 3, 1)
    else:  # dinov2_vits14
        tokens = model.get_intermediate_layers(x, n=[_ABL_DINO_BLOCK[layers]], reshape=False, norm=True)[0]
        b, n, d = tokens.shape
        s = int(round(n ** 0.5))
        feats = tokens.reshape(b, s, s, d)

    feats = feats.contiguous().float().cpu()
    h, w, d = ABLATION_FEATURE_SHAPES[(backbone, layers)]
    assert tuple(feats.shape[1:]) == (h, w, d), f'beklenen {(h, w, d)}, gelen {tuple(feats.shape[1:])}'
    return feats


def ablation_features(model, images01: torch.Tensor, backbone: str, layers: str,
                      batch_size: int = 16) -> torch.Tensor:
    """[0,1] aralığındaki görüntüler (N,3,224,224) -> normalize edip parça parça öznitelik (N,H',W',D)."""
    out = []
    for i in range(0, len(images01), batch_size):
        out.append(extract_ablation_features(model, _abl_normalize(images01[i:i + batch_size]), backbone, layers))
    return torch.cat(out)


def make_pseudo_anomalies(images: torch.Tensor, seed: int = PSEUDO_SEED, area=PSEUDO_AREA,
                          aspect=PSEUDO_ASPECT, jitter: float = PSEUDO_JITTER):
    """CutPaste tarzı sentetik kusur. images (N,3,H,W) [0,1] -> (images', masks (N,H,W) {0,1}).
    Her görüntüde bir dikdörtgen kesilir, kanal başına kazanç/kayma ile rengi oynatılır ve aynı görüntüde
    kaynakla örtüşmeyen başka bir yere yapıştırılır. Maske yalnızca yapıştırılan bölgedir; dışı değişmez."""
    assert images.dim() == 4 and images.shape[1] == 3
    g = torch.Generator().manual_seed(int(seed))
    u = lambda lo, hi: lo + (hi - lo) * float(torch.rand(1, generator=g))
    ri = lambda hi: int(torch.randint(0, hi, (1,), generator=g))
    n, c, H, W = images.shape
    out, masks = images.clone(), torch.zeros(n, H, W)
    for i in range(n):
        a = u(*area) * H * W
        r = math.exp(u(math.log(aspect[0]), math.log(aspect[1])))
        h = int(min(max(round(math.sqrt(a * r)), 8), H // 2))
        w = int(min(max(round(math.sqrt(a / r)), 8), W // 2))
        sy, sx = ri(H - h + 1), ri(W - w + 1)
        for _ in range(50):                                          # kaynakla örtüşmeyen hedef
            ty, tx = ri(H - h + 1), ri(W - w + 1)
            if abs(ty - sy) >= h or abs(tx - sx) >= w:
                break
        gain = torch.tensor([u(1 - jitter, 1 + jitter) for _ in range(c)]).view(c, 1, 1)
        off = torch.tensor([u(-jitter, jitter) for _ in range(c)]).view(c, 1, 1)
        patch = (images[i, :, sy:sy + h, sx:sx + w] * gain + off).clamp(0, 1)
        out[i, :, ty:ty + h, tx:tx + w] = patch
        masks[i, ty:ty + h, tx:tx + w] = 1.0
    return out, masks


def sample_train_indices(n_train: int, n_shot: int, seed: int) -> np.ndarray:
    """Az örnekli deney için train indeksleri (sıralı). n_shot = -1 -> hepsi."""
    if n_shot == N_SHOT_ALL:
        return np.arange(n_train)
    assert 1 <= n_shot <= n_train, f'n_shot={n_shot}, train={n_train}'
    return np.sort(np.random.default_rng(int(seed)).choice(n_train, size=int(n_shot), replace=False))


def ablation_run_list(axes: dict = ABLATION_AXES) -> list:
    """Eksenlerden tekil koşu listesi: dict(backbone, layers, coreset_ratio, n_shot, seed, axes=[...]).
    Referans ayar birden çok eksende geçer ama bir kez koşulur."""
    runs = {}
    for axis, (bb, layer_list, ratios, shots, seeds) in axes.items():
        for ly in layer_list:
            for r in ratios:
                for ns in shots:
                    for s in seeds:
                        key = (bb, ly, float(r), int(ns), int(s))
                        runs.setdefault(key, []).append(axis)
    return [dict(backbone=k[0], layers=k[1], coreset_ratio=k[2], n_shot=k[3], seed=k[4], axes=v)
            for k, v in runs.items()]


def append_val_selection(cfg: dict, val_metrics: dict, results_dir: str, **extra):
    """val_selection.csv'ye bir satır: koşu sütunları + sentetik kusurlu val ölçütleri."""
    row = {**cfg, 'val_image_auroc': val_metrics['image_auroc'], 'val_pixel_auroc': val_metrics['pixel_auroc'],
           'val_pro': val_metrics['pro'], **extra}
    row.setdefault('who', os.environ.get('PROJECT_USER', ''))
    row.setdefault('timestamp', time.strftime('%Y-%m-%d %H:%M:%S'))
    for c in VAL_SELECTION_COLUMNS:
        row.setdefault(c, np.nan)
    path = os.path.join(results_dir, 'val_selection.csv')
    os.makedirs(results_dir, exist_ok=True)
    pd.DataFrame([row])[VAL_SELECTION_COLUMNS].to_csv(path, mode='a', header=not os.path.exists(path), index=False)


def load_val_selection(results_dir: str) -> pd.DataFrame:
    p = os.path.join(results_dir, 'val_selection.csv')
    return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=VAL_SELECTION_COLUMNS)
