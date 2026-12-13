"""PatchCore skorlama (iş akışı 2.3).

  s(p)        = min_{m in M} || p - m ||_2          her test yamasının bankadaki en yakın komşuya uzaklığı
  görüntü     = max_p s(p)                          en yüksek yama skoru
  ısı haritası = G_sigma * Büyüt_224( s )           bilineer büyütme + Gauss yumuşatma (sigma = 4)

knn_patch_scores : (N,H',W',D), (M,D) -> (N,H',W')   CPU float32
anomaly_maps     : (N,H',W')          -> (N,224,224) CPU float32
image_scores     : (N,H',W')          -> (N,)
"""
import torch
import torch.nn.functional as F

from interface import (check_features, check_memory_bank, check_patch_scores, check_anomaly_maps,
                       IMAGE_SIZE)

DEFAULT_SIGMA = 4.0  # PatchCore makalesindeki değer (224x224 haritada, piksel)


def _nearest_sq_dist(q: torch.Tensor, bank: torch.Tensor, bank_chunk: int) -> torch.Tensor:
    """q (P,D) için bankadaki en yakın komşuya KARE uzaklık (P,).
    ||q-b||^2 = ||q||^2 + ||b||^2 - 2 q.b ; banka parça parça işlenir, bellek O(P x bank_chunk)."""
    q_sq = (q * q).sum(1, keepdim=True)                               # (P,1)
    best = torch.full((q.shape[0],), float('inf'), device=q.device)
    for j in range(0, bank.shape[0], bank_chunk):
        b = bank[j:j + bank_chunk]
        d2 = q_sq + (b * b).sum(1)[None, :] - 2.0 * (q @ b.T)         # (P, chunk)
        best = torch.minimum(best, d2.min(dim=1).values)
    return best.clamp_min_(0.0)                                       # sayısal hata ile çıkan küçük negatifler


@torch.no_grad()
def knn_patch_scores(test_feats: torch.Tensor, bank: torch.Tensor, batch_size: int = 8,
                     bank_chunk: int = 16384, device: str = None) -> torch.Tensor:
    """Her test yamasının hafıza bankasındaki en yakın komşusuna Öklid uzaklığı.
    test_feats (N,H',W',D), bank (M,D) -> (N,H',W') CPU float32.
    batch_size: aynı anda işlenen görüntü sayısı; bank_chunk: aynı anda işlenen banka satırı.
    Bellek kabaca batch_size*H'*W' x bank_chunk x 4 bayt (8 görüntü, WRN50: ~400 MB)."""
    check_features(test_feats)
    check_memory_bank(bank, d=test_feats.shape[-1])
    device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
    n, h, w, d = test_feats.shape
    bank_dev = bank.to(device, dtype=torch.float32)
    out = torch.empty(n, h * w, dtype=torch.float32)
    for i in range(0, n, batch_size):
        q = test_feats[i:i + batch_size].reshape(-1, d).to(device, dtype=torch.float32)
        d2 = _nearest_sq_dist(q, bank_dev, bank_chunk)
        out[i:i + batch_size] = d2.sqrt().reshape(-1, h * w).cpu()
    return check_patch_scores(out.reshape(n, h, w), test_feats.shape)


def _gaussian_kernel1d(sigma: float, device) -> torch.Tensor:
    radius = int(4.0 * sigma + 0.5)                                   # scipy gaussian_filter ile aynı (truncate=4)
    x = torch.arange(-radius, radius + 1, dtype=torch.float32, device=device)
    k = torch.exp(-0.5 * (x / sigma) ** 2)
    return k / k.sum()


def _gaussian_smooth(x: torch.Tensor, sigma: float) -> torch.Tensor:
    """x (N,1,H,W) için ayrılabilir Gauss filtresi; kenarlarda yansıtma (scipy 'reflect' benzeri).
    Değerleri kırpmaz (corruptions.gaussian_blur'dan farkı: o [0,1]'e kırpar)."""
    k = _gaussian_kernel1d(sigma, x.device)
    r = (k.numel() - 1) // 2
    x = F.conv2d(F.pad(x, (r, r, 0, 0), mode='reflect'), k.view(1, 1, 1, -1))
    x = F.conv2d(F.pad(x, (0, 0, r, r), mode='reflect'), k.view(1, 1, -1, 1))
    return x


@torch.no_grad()
def anomaly_maps(patch_scores: torch.Tensor, out_size: int = IMAGE_SIZE,
                 sigma: float = DEFAULT_SIGMA) -> torch.Tensor:
    """(N,H',W') yama skorları -> (N,out_size,out_size) ısı haritası (bilineer büyütme + Gauss).
    sigma=0 -> yumuşatma yok."""
    check_patch_scores(patch_scores)
    x = patch_scores[:, None].to(torch.float32)
    x = F.interpolate(x, size=(out_size, out_size), mode='bilinear', align_corners=False)
    if sigma and sigma > 0:
        x = _gaussian_smooth(x, sigma)
    maps = x[:, 0].cpu()
    return check_anomaly_maps(maps, n=patch_scores.shape[0]) if out_size == IMAGE_SIZE else maps


def image_scores(patch_scores: torch.Tensor) -> torch.Tensor:
    """Görüntü skoru = en yüksek yama skoru. (N,H',W') -> (N,)"""
    check_patch_scores(patch_scores)
    return patch_scores.flatten(1).max(dim=1).values


def score_patchcore(test_feats: torch.Tensor, bank: torch.Tensor, sigma: float = DEFAULT_SIGMA,
                    **knn_kwargs):
    """Kısayol: (patch_scores (N,H',W'), maps (N,224,224), img_scores (N,)) döndürür."""
    patch = knn_patch_scores(test_feats, bank, **knn_kwargs)
    return patch, anomaly_maps(patch, sigma=sigma), image_scores(patch)
