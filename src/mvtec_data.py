"""MVTec AD veri modülü (iş akışı 1.3).

Tüm notebook'lar veriyi bu modül üzerinden okur; böylece ön işleme
(yeniden boyutlandırma, kırpma, normalizasyon) her deneyde aynıdır.
"""
import os
import shutil
import subprocess
import time
from typing import Callable, Optional, Sequence

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from PIL import Image
from torch.utils.data import Dataset

CATEGORIES = [
    'bottle', 'cable', 'capsule', 'carpet', 'grid', 'hazelnut', 'leather',
    'metal_nut', 'pill', 'screw', 'tile', 'toothbrush', 'transistor', 'wood', 'zipper',
]
TEXTURE_CATEGORIES = ['carpet', 'grid', 'leather', 'tile', 'wood']
OBJECT_CATEGORIES = [c for c in CATEGORIES if c not in TEXTURE_CATEGORIES]

# MVTec AD makalesindeki (Bergmann vd., CVPR 2019) resmi sayılar:
# kategori -> (train/good, test/good, test/kusurlu)
EXPECTED_COUNTS = {
    'bottle': (209, 20, 63),     'cable': (224, 58, 92),      'capsule': (219, 23, 109),
    'carpet': (280, 28, 89),     'grid': (264, 21, 57),       'hazelnut': (391, 40, 70),
    'leather': (245, 32, 92),    'metal_nut': (220, 22, 93),  'pill': (267, 26, 141),
    'screw': (320, 41, 119),     'tile': (230, 33, 84),       'toothbrush': (60, 12, 30),
    'transistor': (213, 60, 40), 'wood': (247, 19, 60),       'zipper': (240, 32, 119),
}

# Doğrulama kümesi: MVTec'in resmi ayrımında yok. Her kategoride train/good görüntülerinin
# %10'u sabit tohumla ayrılır; bu görüntüler hafıza bankasına GİRMEZ. Sabit eşik (yanlış alarm
# oranı) ve ablasyon seçimleri bu kümeden yapılır, böylece test kümesine bakılmamış olur.
VAL_RATIO = 0.10
SPLIT_SEED = 0   # deney tohumlarından (42, 100, 2026) bağımsız: ayrım tüm koşularda aynı kalır

IMAGENET_MEAN = (0.485, 0.456, 0.406)  # WideResNet-50 ve DINOv2 ikisi de bunu kullanır
IMAGENET_STD = (0.229, 0.224, 0.225)
IMG_EXTS = ('.png', '.jpg', '.jpeg', '.bmp')


def category_type(category: str) -> str:
    return 'texture' if category in TEXTURE_CATEGORIES else 'object'


def find_mvtec_root(search_dir: str) -> Optional[str]:
    """İçinde 15 kategori klasörünün tamamı bulunan dizini döndürür (yoksa None)."""
    for dirpath, dirnames, _ in os.walk(search_dir):
        if all(c in dirnames for c in CATEGORIES):
            return dirpath
    return None


MVTEC_URL = 'https://mvtec-datasets.com/datasets/mvtec_anomaly_detection/mvtec_anomaly_detection.tar.xz'
ARCHIVE_NAME = 'mvtec_anomaly_detection.tar.xz'
LOCAL_DATA_DIR = '/content/mvtec_ad'   # Colab yerel diski: hızlı ama her oturumda sıfırlanır
DRIVE_DATA_DIR = '/content/drive/MyDrive/computer_vision_project/data'
KAGGLE_DATASET = 'ipythonx/mvtec-ad'   # yedek ayna


def _extract(archive_path: str, dest: str):
    os.makedirs(dest, exist_ok=True)
    print(f'Açılıyor: {archive_path} -> {dest} (birkaç dakika sürebilir)')
    t0 = time.time()
    subprocess.run(['tar', '-xf', archive_path, '-C', dest], check=True)
    print(f'Açıldı ({time.time() - t0:.0f} sn)')


def ensure_mvtec(local_dir: str = LOCAL_DATA_DIR, drive_data_dir: str = DRIVE_DATA_DIR,
                 url: str = MVTEC_URL, copy_to_drive: bool = False) -> str:
    """Veri setini hazırlar ve kök dizinini (15 kategori klasörünü içeren dizin) döndürür.

    Her notebook'un başında çağrılır; Colab oturumu yeniden başladığında veri tekrar iner.
    Sırayla: (1) yerelde zaten açıksa onu kullanır, (2) Drive'da arşiv varsa oradan açar,
    (3) MVTec'in doğrudan bağlantısından indirir, (4) olmazsa Kaggle aynasını dener.
    copy_to_drive=True: indirilen arşivi Drive'a da kaydeder (5,3 GB yer kaplar).
    """
    root = find_mvtec_root(local_dir) if os.path.isdir(local_dir) else None
    if root:
        print('Veri zaten hazır:', root)
        return root

    drive_archive = os.path.join(drive_data_dir, ARCHIVE_NAME) if drive_data_dir else None
    if drive_archive and os.path.exists(drive_archive):
        _extract(drive_archive, local_dir)
        return find_mvtec_root(local_dir)

    try:
        local_archive = os.path.join(os.path.dirname(local_dir.rstrip('/')) or '.', ARCHIVE_NAME)
        print('İndiriliyor:', url)
        t0 = time.time()
        subprocess.run(['wget', '-c', '-q', '--show-progress', '-O', local_archive, url], check=True)
        print(f'İndirildi ({time.time() - t0:.0f} sn)')
        if copy_to_drive and drive_archive:
            print("Arşiv Drive'a kopyalanıyor...")
            os.makedirs(drive_data_dir, exist_ok=True)
            shutil.copy(local_archive, drive_archive)
        _extract(local_archive, local_dir)
        os.remove(local_archive)  # yerel diskte yer açmak için
        root = find_mvtec_root(local_dir)
        if root:
            return root
    except Exception as e:
        print('Doğrudan indirme başarısız:', repr(e))

    try:
        import kagglehub
        print('Kaggle aynası deneniyor:', KAGGLE_DATASET)
        path = kagglehub.dataset_download(KAGGLE_DATASET)
        root = find_mvtec_root(path)
        if root:
            return root
        print('Kaggle indirmesinde beklenen klasör yapısı bulunamadı:', path)
    except Exception as e:
        print('Kaggle indirmesi başarısız:', repr(e))

    raise FileNotFoundError(
        f"MVTec AD indirilemedi. Arşivi elle indirip Drive'a şu adla yükleyin:\n  {drive_archive}")


def build_index(root: str, val_ratio: float = VAL_RATIO, split_seed: int = SPLIT_SEED) -> pd.DataFrame:
    """Veri setinin dosya indeksini çıkarır. Yollar `root`a göreli tutulur,
    böylece CSV farklı makinelerde/oturumlarda da kullanılabilir.

    Sütunlar: category, category_type,
              split   -> MVTec'in resmi klasörü ('train' / 'test')
              subset  -> deneylerde kullanılan küme ('train' / 'val' / 'test');
                         resmi train'in val_ratio kadarı 'val' olur
              defect_type, label (0 normal / 1 kusurlu), image_path, mask_path (normal görüntülerde boş)
    Ayrım deterministiktir: aynı veriyle her makinede/notebook'ta aynı görüntüler 'val' olur.
    """
    rows = []
    for cat in CATEGORIES:
        for split in ('train', 'test'):
            split_dir = os.path.join(root, cat, split)
            if not os.path.isdir(split_dir):
                continue
            for defect in sorted(os.listdir(split_dir)):
                ddir = os.path.join(split_dir, defect)
                if not os.path.isdir(ddir):
                    continue
                for fname in sorted(os.listdir(ddir)):
                    if not fname.lower().endswith(IMG_EXTS):
                        continue
                    label = int(defect != 'good')
                    mask_rel = ''
                    if label:
                        stem = os.path.splitext(fname)[0]
                        mask_rel = os.path.join(cat, 'ground_truth', defect, f'{stem}_mask.png')
                    rows.append(dict(
                        category=cat, category_type=category_type(cat), split=split,
                        defect_type=defect, label=label,
                        image_path=os.path.join(cat, split, defect, fname),
                        mask_path=mask_rel,
                    ))
    df = pd.DataFrame(rows)
    for col in ('image_path', 'mask_path'):  # Windows/Linux arası taşınabilir yollar
        df[col] = df[col].str.replace('\\', '/', regex=False)

    df['subset'] = df['split']
    for ci, cat in enumerate(CATEGORIES):
        train_idx = df.index[(df.category == cat) & (df.split == 'train')].to_numpy()
        if len(train_idx) == 0 or val_ratio <= 0:
            continue
        n_val = max(1, int(round(len(train_idx) * val_ratio)))
        rng = np.random.default_rng([split_seed, ci])   # kategori başına bağımsız, sabit
        df.loc[rng.choice(train_idx, size=n_val, replace=False), 'subset'] = 'val'
    return df


def _resize_center_crop(x: torch.Tensor, resize: int, crop: int, mode: str) -> torch.Tensor:
    """x: (C, H, W). Kısa kenarı `resize`a getirir, sonra ortadan `crop`x`crop` keser."""
    _, h, w = x.shape
    scale = resize / min(h, w)
    nh, nw = round(h * scale), round(w * scale)
    if mode == 'nearest':
        x = F.interpolate(x[None], size=(nh, nw), mode='nearest')[0]
    else:
        x = F.interpolate(x[None], size=(nh, nw), mode='bilinear',
                          align_corners=False, antialias=True)[0]
    top, left = (nh - crop) // 2, (nw - crop) // 2
    return x[:, top:top + crop, left:left + crop]


class MVTecDataset(Dataset):
    """Tek bir kategori ve küme (train / val / test) için MVTec AD veri seti.

    split='train' -> hafıza bankası için normal görüntüler (val hariç)
    split='val'   -> eşik ve ablasyon seçimi için ayrılmış normal görüntüler
    split='test'  -> MVTec'in resmi test kümesi (normal + kusurlu)

    Ön işleme sırası: yükle -> RGB -> [0,1] -> resize + center crop
                      -> (opsiyonel) bozulma -> (opsiyonel) ImageNet normalizasyonu

    Bozulma, normalizasyondan ÖNCE [0,1] aralığındaki ve model çözünürlüğündeki
    görüntüye uygulanır; böylece bulanıklık/döndürme şiddeti kategoriden bağımsızdır.

    corruption: (image (3,H,W) [0,1], mask (1,H,W) {0,1}) -> (image, mask) imzalı fonksiyon
                (bkz. corruptions.make_corruption).
    indices:    sadece bu satırları kullan (az örnekli/few-shot deneyleri için; örnekler
                split='train' kümesinden seçilir, böylece val görüntüleri asla bankaya girmez).

    __getitem__ bir sözlük döndürür:
        image  (3, crop, crop) float32
        mask   (1, crop, crop) float32, {0, 1}
        label  int (0 normal, 1 kusurlu)
        defect_type, image_path (göreli yol)
    """

    def __init__(self, root: str, category: str, split: str = 'train',
                 resize: int = 256, crop: int = 224,
                 corruption: Optional[Callable] = None, normalize: bool = True,
                 index_df: Optional[pd.DataFrame] = None,
                 indices: Optional[Sequence[int]] = None):
        assert category in CATEGORIES, f'Bilinmeyen kategori: {category}'
        assert split in ('train', 'val', 'test'), f"split 'train', 'val' veya 'test' olmalı: {split}"
        self.root, self.category, self.split = root, category, split
        self.resize, self.crop = resize, crop
        self.corruption, self.normalize = corruption, normalize
        df = index_df if index_df is not None else build_index(root)
        if 'subset' not in df.columns:
            raise ValueError("index_df'te 'subset' sütunu yok; build_index ile yeniden oluşturun.")
        df = df[(df.category == category) & (df.subset == split)].reset_index(drop=True)
        if indices is not None:
            df = df.iloc[list(indices)].reset_index(drop=True)
        self.df = df
        self.mean = torch.tensor(IMAGENET_MEAN).view(3, 1, 1)
        self.std = torch.tensor(IMAGENET_STD).view(3, 1, 1)

    def __len__(self):
        return len(self.df)

    def __getitem__(self, i):
        row = self.df.iloc[i]
        img = Image.open(os.path.join(self.root, row.image_path)).convert('RGB')
        img = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1)
        if row.label == 1 and row.mask_path:
            m = Image.open(os.path.join(self.root, row.mask_path)).convert('L')
            mask = torch.from_numpy((np.asarray(m) > 127).astype(np.float32))[None]
        else:
            mask = torch.zeros(1, img.shape[1], img.shape[2])

        img = _resize_center_crop(img, self.resize, self.crop, 'bilinear').clamp(0, 1)
        mask = _resize_center_crop(mask, self.resize, self.crop, 'nearest')

        if self.corruption is not None:
            img, mask = self.corruption(img, mask)
        if self.normalize:
            img = (img - self.mean) / self.std

        return dict(image=img.contiguous(), mask=mask.contiguous(), label=int(row.label),
                    defect_type=row.defect_type, image_path=row.image_path)


def denormalize(img: torch.Tensor) -> torch.Tensor:
    """Normalize edilmiş (3,H,W) veya (N,3,H,W) tensörü görselleştirme için [0,1]'e geri çevirir."""
    mean = torch.tensor(IMAGENET_MEAN, device=img.device).view(-1, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=img.device).view(-1, 1, 1)
    return (img * std + mean).clamp(0, 1)
