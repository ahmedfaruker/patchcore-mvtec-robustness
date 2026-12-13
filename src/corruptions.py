"""Zararsız görüntü değişimleri (iş akışı 1.4).

Hipotez 2 için test görüntülerine uygulanan, kusur OLMAYAN değişimler:
ışık (parlaklık), küçük döndürme ve Gauss bulanıklığı.

Tüm fonksiyonlar:
  - [0, 1] aralığında float tensör alır: (C, H, W) veya (N, C, H, W)
  - aynı boyut, dtype ve aygıtta, [0, 1] aralığında tensör döndürür
  - deterministiktir (tohumdan bağımsız; tekrar üretilebilirlik için)
Maske yalnızca geometrik değişimde (döndürme) görüntüyle birlikte dönüştürülür;
piksel düzeyi metriklerin doğru kalması için bu şarttır.
"""
import math
from typing import Callable, Optional, Tuple

import torch
import torch.nn.functional as F
import torchvision.transforms.functional as TF

CORRUPTIONS = ['clean', 'brightness', 'rotation', 'blur']

# Şiddet seviyesi -> parametre. 0 her zaman "değişim yok" demektir.
SEVERITY_PARAMS = {
    'brightness': {0: 1.0, 1: 1.10, 2: 1.20, 3: 1.35},  # çarpımsal ışık kazancı
    'rotation':   {0: 0.0, 1: 2.0,  2: 5.0,  3: 10.0},  # derece
    'blur':       {0: 0.0, 1: 0.5,  2: 1.0,  3: 2.0},   # Gauss sigma (piksel, 224x224'te)
}
DEFAULT_SEVERITY = 2  # ana deneylerde kullanılan seviye


def adjust_brightness(img: torch.Tensor, factor: float) -> torch.Tensor:
    """Işık değişimi: piksel değerlerini `factor` ile çarpar (>1 aydınlık, <1 karanlık)."""
    return (img * factor).clamp(0.0, 1.0)


def _rotation_grid(shape, angle_deg: float, device, dtype) -> torch.Tensor:
    n, _, h, w = shape
    a = math.radians(angle_deg)
    cos, sin = math.cos(a), math.sin(a)
    # En-boy oranı düzeltmeli dönme matrisi (normalize koordinatlarda)
    theta = torch.tensor([[cos, -sin * h / w, 0.0],
                          [sin * w / h, cos, 0.0]], device=device, dtype=dtype)
    return F.affine_grid(theta.expand(n, 2, 3), list(shape), align_corners=False)


def rotate(img: torch.Tensor, angle_deg: float,
           mask: Optional[torch.Tensor] = None) -> Tuple[torch.Tensor, Optional[torch.Tensor]]:
    """Küçük döndürme. Köşelerde siyah bölge oluşmasın diye 'reflection' dolgusu kullanılır
    (siyah köşeler modele kendi başına anomali gibi görünürdü). Maske aynı dönüşümle,
    en yakın komşu örneklemesiyle döndürülür ve ikili (0/1) kalır."""
    if angle_deg == 0:
        return img, mask
    squeeze = img.dim() == 3
    x = img[None] if squeeze else img
    grid = _rotation_grid(x.shape, angle_deg, x.device, x.dtype)
    out = F.grid_sample(x, grid, mode='bilinear', padding_mode='reflection',
                        align_corners=False).clamp(0.0, 1.0)
    out = out[0] if squeeze else out
    if mask is not None:
        m = mask[None] if squeeze else mask
        g = grid if m.shape[-2:] == x.shape[-2:] else \
            _rotation_grid(m.shape, angle_deg, m.device, m.dtype)
        m = F.grid_sample(m, g, mode='nearest', padding_mode='reflection', align_corners=False)
        mask = m[0] if squeeze else m
    return out, mask


def gaussian_blur(img: torch.Tensor, sigma: float) -> torch.Tensor:
    """Odak kaybı benzeri Gauss bulanıklığı; çekirdek boyutu 2*ceil(3*sigma)+1."""
    if sigma <= 0:
        return img
    k = 2 * math.ceil(3 * sigma) + 1
    return TF.gaussian_blur(img, kernel_size=[k, k], sigma=[sigma, sigma]).clamp(0.0, 1.0)


def apply_corruption(img: torch.Tensor, mask: Optional[torch.Tensor],
                     name: str, severity: int = DEFAULT_SEVERITY):
    """Tek giriş noktası. (img, mask) döndürür; mask None verilirse None döner."""
    if name == 'clean' or severity == 0:
        return img, mask
    if name not in SEVERITY_PARAMS:
        raise ValueError(f'Bilinmeyen bozulma: {name}. Seçenekler: {CORRUPTIONS}')
    p = SEVERITY_PARAMS[name][severity]
    if name == 'brightness':
        return adjust_brightness(img, p), mask
    if name == 'rotation':
        return rotate(img, p, mask)
    if name == 'blur':
        return gaussian_blur(img, p), mask


def make_corruption(name: str, severity: int = DEFAULT_SEVERITY) -> Optional[Callable]:
    """MVTecDataset(corruption=...) parametresine verilecek fonksiyonu üretir."""
    if name == 'clean' or severity == 0:
        return None
    if name not in SEVERITY_PARAMS:
        raise ValueError(f'Bilinmeyen bozulma: {name}. Seçenekler: {CORRUPTIONS}')

    def fn(img, mask):
        return apply_corruption(img, mask, name, severity)
    fn.__name__ = f'{name}_s{severity}'
    return fn
