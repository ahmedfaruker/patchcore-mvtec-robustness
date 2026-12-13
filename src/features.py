"""Omurga yükleme ve yama öznitelik çıkarma (iş akışı 2.1).

extract_features: (B, 3, 224, 224) ImageNet-normalize -> (B, H', W', D) float32, kanal sonda.
  wideresnet50 / layer2+layer3 : 28x28x1536 (layer3 28x28'e büyütülür, 3x3 yerel ortalama)
  dinov2_vits14 / last         : 16x16x384  (son blok yama token'ları, CLS hariç)
"""
import torch
import torch.nn.functional as F
import torchvision.models as models

FEATURE_SHAPES = {                      # (H', W', D) -- README §4 ile aynı
    ('wideresnet50', 'layer2+layer3'): (28, 28, 1536),
    ('dinov2_vits14', 'last'): (16, 16, 384),
}
_BACKBONE_ALIASES = {'dinov2': 'dinov2_vits14', 'wrn50': 'wideresnet50'}


def _canonical_backbone(name: str) -> str:
    name = name.lower()
    return _BACKBONE_ALIASES.get(name, name)


def _default_device() -> str:
    return 'cuda' if torch.cuda.is_available() else 'cpu'


def load_backbone(name: str, device: str = None):
    """Önceden eğitilmiş omurgayı eval modunda yükler. name: 'wideresnet50' | 'dinov2_vits14'."""
    device = device or _default_device()
    name = _canonical_backbone(name)
    if name == 'wideresnet50':
        model = models.wide_resnet50_2(weights=models.Wide_ResNet50_2_Weights.DEFAULT)
    elif name == 'dinov2_vits14':
        model = torch.hub.load('facebookresearch/dinov2', 'dinov2_vits14')
    else:
        raise ValueError(f'Bilinmeyen omurga: {name}')
    model.eval().to(device)
    for p in model.parameters():
        p.requires_grad_(False)
    return model


@torch.no_grad()
def extract_features(model, images: torch.Tensor, backbone: str = 'wideresnet50',
                     layers: str = 'layer2+layer3') -> torch.Tensor:
    """images (B,3,224,224) -> (B,H',W',D) float32, CPU tensörü (GPU belleğini boşaltmak için)."""
    backbone = _canonical_backbone(backbone)
    assert (backbone, layers) in FEATURE_SHAPES, \
        f'desteklenmeyen (backbone, layers): {(backbone, layers)}; geçerli: {list(FEATURE_SHAPES)}'
    assert images.dim() == 4 and images.shape[1] == 3, f'(B,3,H,W) olmalı, gelen {tuple(images.shape)}'
    device = next(model.parameters()).device
    x = images.to(device, dtype=torch.float32)

    if backbone == 'wideresnet50':
        x = model.maxpool(model.relu(model.bn1(model.conv1(x))))
        l2 = model.layer2(model.layer1(x))                       # (B, 512, 28, 28)
        l3 = model.layer3(l2)                                    # (B, 1024, 14, 14)
        l2 = F.avg_pool2d(l2, kernel_size=3, stride=1, padding=1)  # 3x3 yerel ortalama
        l3 = F.avg_pool2d(l3, kernel_size=3, stride=1, padding=1)
        l3 = F.interpolate(l3, size=l2.shape[-2:], mode='bilinear', align_corners=False)
        feats = torch.cat([l2, l3], dim=1).permute(0, 2, 3, 1)   # (B, 28, 28, 1536)
    else:  # dinov2_vits14
        tokens = model.forward_features(x)['x_norm_patchtokens']  # (B, 256, 384)
        b, n, d = tokens.shape
        s = int(round(n ** 0.5))
        feats = tokens.reshape(b, s, s, d)                        # (B, 16, 16, 384)

    feats = feats.contiguous().float().cpu()
    h, w, d = FEATURE_SHAPES[(backbone, layers)]
    assert tuple(feats.shape[1:]) == (h, w, d), \
        f'beklenen {(h, w, d)}, gelen {tuple(feats.shape[1:])}'
    return feats
