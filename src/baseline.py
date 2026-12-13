"""Temel çizgi: evrişimli otokodlayıcı (iş akışı 3.1).

  ConvAutoencoder    : 224x224x3 -> 7x7x32 darboğaz -> 224x224x3 (sigmoid)
  collect_dataset    : MVTecDataset -> bellekte tensörler (görüntü, maske, etiket, yol)
  train_autoencoder  : yalnızca train görüntüleriyle MSE eğitimi; her eval_every adımda
                       val kaybı; en düşük val kaybındaki ağırlıklar döner + kayıp geçmişi
  reconstruction_error / score_autoencoder :
                       piksel hatası e(x) = mean_c (x - x̂)^2  -> Gauss (σ=4) -> harita;
                       görüntü skoru = haritanın en büyük değeri (PatchCore ile aynı kural)

Görüntüler [0,1] aralığında verilir (MVTecDataset(..., normalize=False)).
"""
import copy

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader

from scoring import anomaly_maps, DEFAULT_SIGMA

AE_STEPS = 2000          # kategori boyutundan bağımsız sabit adım sayısı (toothbrush 54, hazelnut 352 görüntü)
AE_BATCH = 16
AE_LR = 1e-3
AE_EVAL_EVERY = 50
AE_LATENT_CH = 32        # darboğaz 7x7x32 = 1568 sayı (girdinin ~1/96'sı)


def _ae_down(cin, cout):
    return nn.Sequential(nn.Conv2d(cin, cout, 4, 2, 1), nn.BatchNorm2d(cout), nn.LeakyReLU(0.2, inplace=True))


def _ae_up(cin, cout):
    return nn.Sequential(nn.ConvTranspose2d(cin, cout, 4, 2, 1), nn.BatchNorm2d(cout), nn.ReLU(inplace=True))


class ConvAutoencoder(nn.Module):
    """5 adımlı (stride 2) kodlayıcı 224 -> 7, 1x1 darboğaz, simetrik çözücü."""

    def __init__(self, channels=(32, 64, 128, 256, 256), latent_ch=AE_LATENT_CH):
        super().__init__()
        enc, cin = [], 3
        for c in channels:
            enc.append(_ae_down(cin, c)); cin = c
        enc.append(nn.Conv2d(cin, latent_ch, 1))
        self.encoder = nn.Sequential(*enc)
        dec = [nn.Conv2d(latent_ch, cin, 1), nn.BatchNorm2d(cin), nn.ReLU(inplace=True)]
        rev = list(channels[::-1])
        for c_in, c_out in zip(rev[:-1], rev[1:]):
            dec.append(_ae_up(c_in, c_out))
        dec += [nn.ConvTranspose2d(rev[-1], 3, 4, 2, 1), nn.Sigmoid()]
        self.decoder = nn.Sequential(*dec)

    def forward(self, x):
        return self.decoder(self.encoder(x))


def collect_dataset(ds, batch_size=32, num_workers=2):
    """MVTecDataset'i bir kez okuyup bellekte tutar (eğitimde her adımda diskten okumamak için)."""
    imgs, masks, labels, dtypes, paths = [], [], [], [], []
    for b in DataLoader(ds, batch_size=batch_size, num_workers=num_workers):
        imgs.append(b['image']); masks.append(b['mask'][:, 0])
        labels += [int(v) for v in b['label']]; dtypes += list(b['defect_type']); paths += list(b['image_path'])
    return dict(images=torch.cat(imgs), masks=torch.cat(masks), labels=np.array(labels),
                defect_types=dtypes, image_paths=paths)


@torch.no_grad()
def _ae_mean_loss(model, x, batch_size=32):
    model.eval()
    tot = 0.0
    for i in range(0, len(x), batch_size):
        xb = x[i:i + batch_size]
        tot += F.mse_loss(model(xb), xb, reduction='sum').item()
    return tot / x.numel()


def train_autoencoder(train_imgs, val_imgs, n_steps=AE_STEPS, batch_size=AE_BATCH, lr=AE_LR,
                      eval_every=AE_EVAL_EVERY, seed=42, device=None, use_amp=True):
    """Dönüş: (model [en iyi val kaybındaki ağırlıklar, eval modunda], geçmiş DataFrame
    [step, train_loss, val_loss, lr]). Tohum: ağırlık başlangıcı ve mini-batch sırası."""
    device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
    use_amp = use_amp and device == 'cuda'
    torch.manual_seed(seed)
    g = torch.Generator().manual_seed(seed)
    model = ConvAutoencoder().to(device)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=n_steps)
    scaler = torch.amp.GradScaler('cuda', enabled=use_amp)
    x_tr, x_val = train_imgs.to(device), val_imgs.to(device)
    bs = min(batch_size, len(x_tr))

    hist, best_loss, best_state = [], float('inf'), None
    run_loss, run_n = torch.zeros((), device=device), 0
    for step in range(1, n_steps + 1):
        model.train()
        xb = x_tr[torch.randint(0, len(x_tr), (bs,), generator=g).to(device)]
        with torch.autocast(device_type='cuda', dtype=torch.float16, enabled=use_amp):
            loss = F.mse_loss(model(xb).float(), xb)
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.step(opt); scaler.update(); sched.step()
        run_loss += loss.detach(); run_n += 1
        if step % eval_every == 0 or step == n_steps:
            val_loss = _ae_mean_loss(model, x_val)
            hist.append(dict(step=step, train_loss=(run_loss / run_n).item(), val_loss=val_loss,
                             lr=opt.param_groups[0]['lr']))
            run_loss.zero_(); run_n = 0
            if val_loss < best_loss:
                best_loss, best_state = val_loss, copy.deepcopy(model.state_dict())
    model.load_state_dict(best_state)
    model.eval()
    return model, pd.DataFrame(hist)


@torch.no_grad()
def reconstruction_error(model, imgs, batch_size=32):
    """(N,3,224,224) [0,1] -> (N,224,224) kanal ortalamalı kare hata (yumuşatmasız), CPU."""
    model.eval()
    device = next(model.parameters()).device
    out = []
    for i in range(0, len(imgs), batch_size):
        x = imgs[i:i + batch_size].to(device, dtype=torch.float32)
        out.append(((x - model(x)) ** 2).mean(dim=1).cpu())
    return torch.cat(out)


def score_autoencoder(model, imgs, sigma=DEFAULT_SIGMA, batch_size=32):
    """-> maps (N,224,224) [Gauss σ ile yumuşatılmış hata], image_scores (N,) = harita maksimumu."""
    maps = anomaly_maps(reconstruction_error(model, imgs, batch_size), sigma=sigma)
    return maps, maps.flatten(1).max(dim=1).values
