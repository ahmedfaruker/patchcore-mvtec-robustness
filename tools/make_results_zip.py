"""Birleştirilmiş notebook için kayıtlı sonuçları results.zip olarak paketler.

Kullanım: python tools/make_results_zip.py <proje_kökü> [çıktı.zip]
Zip'te yalnızca ham sonuçlar var (results/ altında). Notebook'un kendisinin ürettiği
dosyalar (results/tables/, ablation/ablation_summary.csv) konmaz; bunlar notebook'ta yeniden üretilir.
"""
import hashlib
import os
import sys
import zipfile

ROOT = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'results.zip')
RES = os.path.join(ROOT, 'results')
EXCLUDE_DIRS = {'tables'}
EXCLUDE_FILES = {'ablation/ablation_summary.csv'}
REQUIRED = ['metrics.csv', 'image_scores.csv', 'ae_history.csv', 'crop_coverage.csv',
            'patchcore_wrn50/metrics.csv', 'patchcore_wrn50/image_scores.csv',
            'patchcore_dinov2/metrics.csv', 'patchcore_dinov2/image_scores.csv',
            'ablation/metrics.csv', 'ablation/image_scores.csv', 'ablation/val_selection.csv']

files = []
for d, subs, fs in os.walk(RES):
    subs[:] = sorted(s for s in subs if not (d == RES and s in EXCLUDE_DIRS))
    for f in sorted(fs):
        rel = os.path.relpath(os.path.join(d, f), RES).replace(os.sep, '/')
        if rel not in EXCLUDE_FILES:
            files.append(rel)
missing = [r for r in REQUIRED if r not in files]
assert not missing, f'Eksik sonuç dosyası: {missing}'
for sub in ('patchcore_wrn50', 'patchcore_dinov2'):
    n = sum(r.startswith(f'{sub}/patch_scores/') and r.endswith('.npz') for r in files)
    assert n == 180, f'{sub}: {n} yama skoru dosyası (beklenen 15 kategori × 3 tohum × 4 koşul = 180)'

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for rel in files:
        z.write(os.path.join(RES, rel), 'results/' + rel)

with zipfile.ZipFile(OUT) as z:
    assert z.testzip() is None
md5 = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
print(f'Yazıldı: {OUT} | {len(files)} dosya | {os.path.getsize(OUT) / 2**20:.1f} MB | md5 {md5}')
