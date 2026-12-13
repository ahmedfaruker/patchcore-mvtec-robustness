"""Hafıza bankası ve k-center greedy coreset (iş akışı 2.2).

build_memory_bank: (N, H', W', D) -> (M, D),  M = expected_bank_size(N*H'*W', coreset_ratio).
Yalnızca MVTecDataset(..., 'train') özniteliklerinden kurulmalıdır (val/test asla).
"""
import torch

from interface import check_features, check_memory_bank, expected_bank_size


def kcenter_greedy(x: torch.Tensor, m: int, seed: int = 42, proj_dim: int = 128,
                   device: str = None) -> torch.Tensor:
    """x (P, D) içinden m indeks seçer (k-center greedy, PatchCore'daki gibi).
    Uzaklıklar rastgele projeksiyonla proj_dim boyuta indirilmiş uzayda hesaplanır;
    seçilen indeksler orijinal yamaları gösterir. Dönüş: (m,) long tensör (CPU)."""
    p = x.shape[0]
    assert 1 <= m <= p, f'm={m}, yama sayısı={p}'
    device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
    g = torch.Generator().manual_seed(seed)

    z = x.to(device, dtype=torch.float32)
    if proj_dim and z.shape[1] > proj_dim:
        proj = torch.randn(z.shape[1], proj_dim, generator=g).to(device) / proj_dim ** 0.5
        z = z @ proj                                             # (P, proj_dim)

    selected = torch.empty(m, dtype=torch.long)
    last = int(torch.randint(0, p, (1,), generator=g))           # tohuma bağlı ilk merkez
    min_d = torch.full((p,), float('inf'), device=device)
    for i in range(m):
        selected[i] = last
        d = ((z - z[last]) ** 2).sum(dim=1)                      # son merkeze kare uzaklık
        min_d = torch.minimum(min_d, d)
        last = int(torch.argmax(min_d))                          # en uzaktaki yama
    return selected


def build_memory_bank(train_feats: torch.Tensor, coreset_ratio: float = 0.1,
                      seed: int = 42, device: str = None) -> torch.Tensor:
    """(N, H', W', D) -> (M, D) float32. coreset_ratio=1.0 -> coreset yok (tüm yamalar)."""
    check_features(train_feats)
    assert 0.0 < coreset_ratio <= 1.0, f'coreset_ratio (0,1] olmalı, gelen {coreset_ratio}'
    n, h, w, d = train_feats.shape
    patches = train_feats.reshape(-1, d)                         # (N*H'*W', D)
    m = expected_bank_size(patches.shape[0], coreset_ratio)

    if m >= patches.shape[0]:
        bank = patches.clone()
    else:
        idx = kcenter_greedy(patches, m, seed=seed, device=device)
        bank = patches[idx].clone()

    assert bank.shape[0] == m, f'banka boyutu {bank.shape[0]} != beklenen {m}'
    return check_memory_bank(bank, d=d)
