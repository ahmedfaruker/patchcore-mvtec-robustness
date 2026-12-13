"""Takım notebook'larından şablon sırasına göre notebooks/BIL458_Proje.ipynb üretir.

Kullanım: python build_merged.py <proje_kökü>
Girdi: notebooks/ekip/ altındaki ekip notebook'ları. Şablon (belgeler/BIL458_Proje_Notebook_Sablonu.ipynb) değiştirilmez.
"""
import ast
import json
import os
import re
import sys

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = sys.argv[1]
NB = os.path.join(ROOT, 'notebooks')
SRC_MODULES = {'mvtec_data', 'corruptions', 'interface', 'features', 'memory_bank',
               'scoring', 'metrics', 'baseline', 'ablation'}


def load(name):
    nb = json.load(open(os.path.join(NB, 'ekip', name + '.ipynb'), encoding='utf8'))
    return [''.join(c['source']) if isinstance(c['source'], list) else c['source'] for c in nb['cells']]


S00 = load('00_setup_and_data')
S01 = load('01_backbone_patchcore_dinov2_A')
S02 = load('02_baseline_and_ablations')
S03 = load('03_metrics_viz_and_demo')
S04 = load('04_analiz')


def rep(s, old, new, count=1):
    n = s.count(old)
    assert n == count, f'{n} kez bulundu (beklenen {count}): {old[:80]!r}'
    return s.replace(old, new)


def strip_src_imports(code, module=False):
    """src modüllerinden import satırlarını (iç içe olanlar dahil) ve Colab/Drive satırlarını siler."""
    lines = code.split('\n')
    if lines and lines[0].startswith('%%writefile'):
        lines = lines[1:]
    drop = set()
    for i, ln in enumerate(lines):
        s = ln.strip()
        if (s.startswith('from google.colab import drive') or s.startswith('drive.mount(')
                or s.startswith('sys.path.insert(') or s.startswith('importlib.reload(')):
            drop.add(i)
    tree = ast.parse('\n'.join('' if i in drop else ln for i, ln in enumerate(lines)))
    replace = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in SRC_MODULES:
            drop.update(range(node.lineno - 1, node.end_lineno))
        elif isinstance(node, ast.Import):
            names = [a for a in node.names if a.name in SRC_MODULES]
            if not names:
                continue
            rest = [a for a in node.names if a.name not in SRC_MODULES]
            assert node.lineno == node.end_lineno
            if rest:
                ln = lines[node.lineno - 1]
                indent = ln[:len(ln) - len(ln.lstrip())]
                replace[node.lineno - 1] = indent + 'import ' + ', '.join(
                    a.name + (f' as {a.asname}' if a.asname else '') for a in rest)
            else:
                drop.add(node.lineno - 1)
    out = [replace.get(i, ln) for i, ln in enumerate(lines) if i not in drop]
    text = '\n'.join(out).strip('\n')
    if module:   # modüllerde fonksiyonlar arası 2 boş satır korunur (src ile aynı görünüm)
        text = re.sub(r'\n{4,}', '\n\n\n', text)
    else:
        text = re.sub(r'\n{3,}', '\n\n', text)
    return text


def cell_code(src, workers=True):
    c = strip_src_imports(src)
    if workers:
        c = c.replace('num_workers=2', 'num_workers=NUM_WORKERS')
    compile(c, '<cell>', 'exec')
    return c


def module_code(fname, patches=()):
    src = open(os.path.join(ROOT, 'src', fname), encoding='utf8').read()
    for old, new in patches:
        src = rep(src, old, new)
    # Notebook kopyasında hocanın görmediği belgelere (iş akışı, README) atıf kalmasın; src/ dosyaları değişmez.
    src, n = re.subn(r' \(iş akışı \d\.\d\)', '', src)
    assert n == 1, (fname, n)
    if fname == 'features.py':
        src = rep(src, "# (H', W', D) -- README §4 ile aynı", "# omurga başına yama ızgarası ve öznitelik boyutu (H', W', D)")
    if fname == 'interface.py':
        src = rep(src, 'Akış ve sahipler:', 'Akış ve sahipler ([A]: Ahmed Faruk Er, [İ]: İrem Duman):')
    assert not re.search(r'iş akışı|README|§', src), fname
    c = strip_src_imports(src, module=True)
    compile(c, fname, 'exec')
    return f'# ===== src/{fname} =====\n' + c


def gate(code, flag):
    return f'if {flag}:\n' + '\n'.join(('    ' + ln) if ln.strip() else '' for ln in code.split('\n'))


SKIP_SANITY = "Atlandı: RUN_SANITY = False (GPU yok). Bu yalnızca carpet üzerinde kısa bir deneme; raporlanan sonuçlar 5.3'teki koşulardan."
SKIP_EXP = 'Atlandı: RUN_EXPERIMENTS = False; kayıtlı sonuçlar kullanılıyor (Bölüm 0).'


def with_else(code, msg):
    """Hücrenin son üst düzey ifadesi bir `if BAYRAK:` bloğuysa, bayrak kapalıyken bilgi yazdıran `else` ekler."""
    last = ast.parse(code).body[-1]
    assert isinstance(last, ast.If) and not last.orelse, code[:80]
    return code + '\nelse:\n    print(' + repr(msg) + ')'


def demote(md, title):
    """İlk başlığı `title` ile değiştirir, diğer başlıkları bir düzey aşağı indirir."""
    lines = md.split('\n')
    out, first = [], True
    for ln in lines:
        if ln.startswith('#'):
            if first:
                out.append(title); first = False; continue
            out.append('#' + ln)
        else:
            out.append(ln)
    if first:
        out.insert(0, title)
    return '\n'.join(out)


cells = []
def M(text): cells.append(new_markdown_cell(text.strip('\n')))
def C(text): compile(text, '<cell>', 'exec'); cells.append(new_code_cell(text.strip('\n')))


# =====================================================================================  başlık
M('''
# BİL458 Bilgisayarlı Görme — Dönem Projesi
**Proje başlığı:** PatchCore: Öznitelik Omurgası ve Zararsız Görüntü Değişimleri
**Ekip:** Ahmed Faruk Er (No: 23120205041), İrem Duman (No: 24120205043)
**Dersi veren:** Doç. Dr. Murat GEZER

> Teslimden önce: *Kernel → Restart & Run All* ile baştan sona hatasız çalıştığını doğrulayın.
''')

M('''
## Proje özeti
Endüstriyel ürün görüntülerinde kusur tespiti için **PatchCore** yöntemini MVTec AD veri setinde uyguluyoruz. PatchCore yalnızca kusursuz görüntülerle çalışır ve eğitim gerektirmez. Önceden eğitilmiş bir ağdan yama öznitelikleri çıkarır ve bunları bir hafıza bankasında tutar. Test görüntüsündeki her yamanın bankadaki en yakın komşusuna uzaklığı, o yamanın anomali skorudur.

İki omurgayı karşılaştırıyoruz: ImageNet'te denetimli eğitilmiş **WideResNet-50** ve kendi kendine öğrenmeyle eğitilmiş **DINOv2 ViT-S/14**. Temel çizgi olarak bir evrişimli otokodlayıcı kullanıyoruz. İki hipotezi sınıyoruz:
- **Hipotez 1 (omurga):** DINOv2'nin öznitelikleri, WideResNet-50'ye göre doku kategorilerinde görece daha iyi sonuç verir.
- **Hipotez 2 (zararsız değişimler):** Kusur içermeyen küçük değişimler (ışık, hafif döndürme, bulanıklık), temiz veride seçilmiş sabit bir eşikte yanlış alarm oranını artırır.

| Bölüm | İçerik |
|---|---|
| 0 | Ortam, tohumlar, kayıtlı sonuçlar, modüller arası arayüz |
| 1 | MVTec AD, resmi ayrımın doğrulanması, doğrulama kümesi |
| 2 | Ön işleme, kırpma kontrolü, zararsız değişimler |
| 3 | Temel çizgi: evrişimli otokodlayıcı |
| 4 | PatchCore: öznitelik, hafıza bankası, skor, eşik ve metrikler (Denklem 1–8) |
| 5 | Banka kurulumu, otokodlayıcı eğitimi, tam koşular, öğrenme eğrileri |
| 6 | Üç tohumla sonuç tabloları, şekiller ve istatistik testleri |
| 7 | Ablasyon: katman, coreset oranı, eğitim örneği sayısı |
| 8 | Başarısızlık analizi ve en kötü 5 örnek |
| 9 | Birim testleri |
| 10 | Demo: tek görüntüde üç yöntemin kararı ve zararsız değişimin etkisi |

**Çalıştırma modları** (Bölüm 0'daki bayraklar):

| Bayrak | Ne yapar | Süre |
|---|---|---|
| `RUN_EXPERIMENTS = False` (varsayılan) | Kayıtlı ham sonuçlar (`results.zip`) kullanılır: notebook'un yanındaki dosya ya da `RESULTS_URL` bağlantısı. Tablolar, şekiller, istatistik testleri, başarısızlık analizi ve birim testleri bu sonuçlardan yeniden üretilir. GPU gerekmez. | Colab'da ~20–30 dk (veri indirme dahil) |
| `RUN_EXPERIMENTS = True` | Bütün deneyler baştan koşulur: otokodlayıcı 45 koşu, PatchCore 2 × 45 koşu, 420 ablasyon koşusu. Yarıda kalırsa kaldığı yerden devam eder. | T4 GPU'da ~5 saat |
| `RUN_SANITY` | GPU varsa kendiliğinden açılır. carpet kategorisinde kısa gerçek veri denemeleri yapar (banka kurulumu, ısı haritaları, otokodlayıcı eğitimi). | ~15 dk |

**Gereksinimler:** internet (MVTec AD ~5,3 GB, omurga ağırlıkları ~350 MB); Python ≥ 3.10, `torch`, `torchvision`, `numpy`, `pandas`, `scipy`, `scikit-learn`, `matplotlib`, `pillow` (Colab'da hepsi yüklü; `gdown` yalnızca yedek indirme yolu için, gerekirse kendiliğinden kurulur). Colab dışında da çalışır: veri ve sonuçlar notebook'un yanındaki `bil458_calisma/` klasörüne iner.

**Kod düzeni:** Projenin bütün modülleri (veri, değişimler, öznitelik, hafıza bankası, skor, metrikler, otokodlayıcı, ablasyon) bu notebook'ta kullanıldıkları bölümde tanımlanır. Her modül hücresi `# ===== src/<dosya>.py =====` satırıyla başlar; ayrıca dosya gerekmez.
''')

# =====================================================================================  0
M('''
## 0. Ortam ve tekrar üretilebilirlik
Aşağıdaki hücre kütüphaneleri yükler, çalışma modunu ve klasörleri belirler, tohumları sabitler ve kullanılan sürümleri yazdırır.
- Her deney üç tohumla tekrarlanır: **42, 100, 2026**.
- Doğrulama ayrımının tohumu ayrıdır (`SPLIT_SEED = 0`, Bölüm 1). Böylece üç tohumda da aynı doğrulama görüntüleri kullanılır; tohumlar yalnızca modelin rastgele kısımlarını değiştirir.
- Veri ve sonuçlar `WORK_DIR` altında tutulur. Google Drive gerekmez.
''')

C('''
import os, sys, json, random, time, hashlib, shutil, platform, subprocess, tempfile, zipfile, warnings
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import torchvision
import scipy
import sklearn
import matplotlib
import matplotlib.pyplot as plt
from PIL import Image
from torch.utils.data import DataLoader
from IPython.display import display

# ---- Çalışma modu -------------------------------------------------------------------------
RUN_EXPERIMENTS = False                  # True: bütün deneyleri baştan koşar (T4 GPU'da ~5 saat)
RUN_SANITY = torch.cuda.is_available()   # carpet üzerinde kısa gerçek veri denemeleri (GPU varsa)
RESULTS_URL = 'https://drive.google.com/file/d/1HUSpTP5MlBsU4gJBjYE9NKhSj2jdeAjh/view'   # kayıtlı sonuçlar (results.zip, ~34 MB)

# ---- Klasörler (Drive gerekmez) -------------------------------------------------------------
IN_COLAB = 'google.colab' in sys.modules
WORK_DIR = os.environ.get('BIL458_WORK_DIR', '/content/bil458' if IN_COLAB else os.path.abspath('bil458_calisma'))
DATA_DIR = os.path.join(WORK_DIR, 'data')          # veri indeksi (mvtec_index.csv)
RESULTS_DIR = os.path.join(WORK_DIR, 'results')    # ham sonuçlar ve tablolar
FIGURES_DIR = os.path.join(WORK_DIR, 'figures')    # şekiller
for d in (DATA_DIR, RESULTS_DIR, FIGURES_DIR):
    os.makedirs(d, exist_ok=True)
MVTEC_DIR = os.environ.get('MVTEC_DIR', '/content/mvtec_ad' if IN_COLAB else os.path.join(WORK_DIR, 'mvtec_ad'))
NUM_WORKERS = 2 if sys.platform.startswith('linux') else 0   # Windows/macOS'ta DataLoader alt süreçleri sorun çıkarabilir
os.environ.setdefault('PROJECT_USER', 'A')                    # metrics.csv 'who' sütunu

# ---- Tohumlar ------------------------------------------------------------------------------
SEEDS = [42, 100, 2026]
def seed_everything(seed: int):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
seed_everything(SEEDS[0])

DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
if RUN_EXPERIMENTS:
    assert DEVICE == 'cuda', 'Deneyler için GPU gerekli (Colab: Runtime > Change runtime type > T4 GPU)'

print('Python', platform.python_version(), '|', platform.platform())
print(f'torch {torch.__version__} | torchvision {torchvision.__version__} | numpy {np.__version__} | pandas {pd.__version__} | '
      f'scipy {scipy.__version__} | scikit-learn {sklearn.__version__} | matplotlib {matplotlib.__version__}')
print('Cihaz:', DEVICE, torch.cuda.get_device_name(0) if DEVICE == 'cuda' else '')
print('Mod:', 'deneyleri baştan koş' if RUN_EXPERIMENTS else 'kayıtlı sonuçları kullan', '| RUN_SANITY =', RUN_SANITY)
print('Çalışma klasörü:', WORK_DIR)
''')

M('''
### Kayıtlı sonuçlar
Bütün deneyleri baştan koşmak T4 GPU'da yaklaşık 5 saat sürer. Bu yüzden varsayılan modda (`RUN_EXPERIMENTS = False`) deneylerin ham çıktıları kullanılır: her test görüntüsünün skoru, her koşunun metrik satırı ve PatchCore'un yama skorları (`results.zip`, ~34 MB). Tablo, şekil ve testlerin hepsi bu ham çıktılardan bu notebook'ta yeniden hesaplanır; hazır tablo kullanılmaz.
1. Notebook'un yanında `results.zip` varsa o açılır (Colab'da `/content` altına yüklenmiş dosya dahil).
2. Yoksa `RESULTS_URL` bağlantısından indirilir.
3. İndirme başarısız olursa (ör. Drive indirme kotası) hücre durur ve ne yapılacağını yazar: zip bağlantıdan tarayıcıyla indirilip notebook'un yanına konur, hücre yeniden çalıştırılır.
''')

C('''
def results_ready():
    return all(os.path.exists(os.path.join(RESULTS_DIR, sub, 'metrics.csv'))
               for sub in ('', 'patchcore_wrn50', 'patchcore_dinov2', 'ablation'))

def install_results_zip(zip_path):
    """Zip'i açar ve içindeki sonuç klasörünü (patchcore_wrn50/ içeren klasör) RESULTS_DIR'e kopyalar.
    Zip'in kökünde results/ olsa da olmasa da, fazladan bir üst klasör olsa da çalışır."""
    tmp = tempfile.mkdtemp(dir=WORK_DIR)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(tmp)
    found = [d for d, sub, _ in os.walk(tmp) if 'patchcore_wrn50' in sub]
    assert len(found) == 1, f'Zip içinde sonuç klasörü bulunamadı (patchcore_wrn50/ yok): {zip_path}'
    shutil.copytree(found[0], RESULTS_DIR, dirs_exist_ok=True)
    shutil.rmtree(tmp)

def local_results_zip():
    """Elle konmuş results.zip: notebook'un klasöründe (Colab'da /content) ya da çalışma klasöründe."""
    for p in dict.fromkeys([os.path.abspath('results.zip'), '/content/results.zip', os.path.join(WORK_DIR, 'results.zip')]):
        if os.path.isfile(p):
            return p
    return None

def download_results_zip(url):
    """results.zip'i Drive bağlantısından indirir; başarısız olursa None döner.
    Önce Drive'ın doğrudan indirme adresi (ek paket gerekmez), olmazsa gdown denenir."""
    import re, urllib.request
    m = re.search(r'/d/([\\w-]+)|[?&]id=([\\w-]+)', url)
    if not m:
        print('Drive dosya kimliği bağlantıda bulunamadı:', url)
        return None
    file_id = m.group(1) or m.group(2)
    path = os.path.join(WORK_DIR, 'results_indirilen.zip')

    def ok():
        if os.path.exists(path) and zipfile.is_zipfile(path):
            return True
        if os.path.exists(path):
            os.remove(path)
        return False

    try:   # 1) doğrudan indirme (zip'lerde Drive'ın virüs taraması uyarısı confirm=t ile geçilir)
        urllib.request.urlretrieve(f'https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t', path)
    except Exception as e:
        print('Doğrudan indirme başarısız:', e)
    if ok():
        return path
    try:   # 2) gdown
        try:
            import gdown
        except ImportError:
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'gdown'], check=True)
            import gdown
        gdown.download(id=file_id, output=path, quiet=False)
    except Exception as e:   # bağlantı kapalı, Drive indirme kotası dolu vb.
        print('gdown ile indirme başarısız:', e)
    return path if ok() else None

ZIP_YARDIM = ("Kayıtlı sonuçlar indirilemedi. results.zip dosyasını tarayıcıdan elle indirin: {url}\\n"
              "Sonra notebook'un yanına koyun (Colab'da sol paneldeki Files bölümünden /content altına yükleyin) ve bu hücreyi yeniden çalıştırın. "
              "Ya da RUN_EXPERIMENTS = True ile deneyleri baştan koşun (T4'te ~5 saat).")

if RUN_EXPERIMENTS:
    print('Deneyler baştan koşulacak; kayıtlı sonuçlar indirilmiyor. Sonuçlar:', RESULTS_DIR)
elif results_ready():
    print('Kayıtlı sonuçlar zaten hazır:', RESULTS_DIR)
else:
    local_copy = os.environ.get('CV_RESULTS_DIR')          # isteğe bağlı: sonuçların yerel bir kopyası (klasör)
    zip_path = local_results_zip()
    if local_copy:
        shutil.copytree(local_copy, RESULTS_DIR, dirs_exist_ok=True)
    elif zip_path:                                          # 1) elle konmuş zip (indirme gerekmez)
        print('Yerel zip kullanılıyor:', zip_path)
        install_results_zip(zip_path)
    else:                                                   # 2) Drive bağlantısı
        dl = download_results_zip(RESULTS_URL) if RESULTS_URL else None
        if dl is None:
            raise RuntimeError(ZIP_YARDIM.format(url=RESULTS_URL or '(RESULTS_URL boş)'))
        install_results_zip(dl)
        os.remove(dl)
    assert results_ready(), 'Sonuç dosyaları eksik: ' + str(sorted(os.listdir(RESULTS_DIR)))
    print('Kayıtlı sonuçlar hazır:', sorted(os.listdir(RESULTS_DIR)))
''')

M('''
### Ortak arayüz (`src/interface.py`)
Üç yöntem (otokodlayıcı, PatchCore WRN50, PatchCore DINOv2) aynı arayüzü kullanır. Bu modül tensör boyutlarını denetler, her koşunun künyesini (`run_config`: yöntem, omurga, kategori, değişim, tohum) tutar ve sonuçları tek bir biçimde yazar (`append_metrics`, `append_image_scores`, `save_patch_scores`). Böylece bütün deneylerin sütunları aynıdır ve yöntemler aynı kodla karşılaştırılabilir. Zincirin adımları:

| Adım | Fonksiyon | Girdi → Çıktı |
|---|---|---|
| Öznitelik | `extract_features(model, images)` | `(B,3,224,224)` → `(B,H',W',D)` |
| Hafıza bankası | `build_memory_bank(train_feats, coreset_ratio, seed)` | `(N,H',W',D)` → `(M,D)`, `M = max(1, ⌊oran·N·H'·W'⌋)` |
| Skor | `knn_patch_scores(test_feats, bank)` | `(N,H',W',D)`, `(M,D)` → `(N,H',W')` |
| Harita / görüntü skoru | `anomaly_maps(patch_scores)` / `image_scores(patch_scores)` | `(N,H',W')` → `(N,224,224)` / `(N,)` |
| Eşik ve metrikler | `select_threshold(val_scores)` / `evaluate(...)` | temiz val skorları → eşik; → `metrics.csv` satırı |
''')
C(module_code('interface.py'))

# =====================================================================================  1
M('''
## 1. Veri seti
Kaynak, lisans, görüntü sayısı, sınıf dağılımı. **Eğitim / doğrulama / test ayrımı burada bir kez yapılır ve dosyaya yazılır (veri sızıntısı yok).**

**MVTec AD** (Bergmann ve ark., CVPR 2019), endüstriyel anomali tespitinde standart karşılaştırma veri setidir: https://www.mvtec.com/company/research/datasets/mvtec-ad. Lisansı **CC BY-NC-SA 4.0**; yalnızca ticari olmayan kullanıma izin verir.
- **15 kategori:** 5 doku (carpet, grid, leather, tile, wood) ve 10 nesne (bottle, cable, capsule, hazelnut, metal_nut, pill, screw, toothbrush, transistor, zipper).
- **5.354 görüntü:** 3.629 eğitim + 1.725 test. Eğitim görüntülerinin hepsi kusursuzdur. Testte 467 kusursuz ve 1.258 kusurlu görüntü var.
- **Etiketler:** Her kusurlu test görüntüsünün piksel düzeyinde bir kusur maskesi var. Toplam 73 kusur türü bulunuyor (ör. çizik, delik, renk lekesi).

**Ayrım:** MVTec'in resmi eğitim/test ayrımını koruyoruz. Resmi ayrımda doğrulama kümesi olmadığı için eğitim görüntülerinin %10'unu sabit tohumla doğrulama (`val`) kümesine ayırıyoruz. Sonuç 3.267 eğitim, 362 doğrulama ve 1.725 test görüntüsü. Ayrım `data/mvtec_index.csv` dosyasına yazılır; bütün deneyler bu tek indeksi kullanır.

**Sızıntı:** MVTec'te hasta ya da sahne kimliği yoktur. Buradaki sızıntı riski, aynı görüntünün hem eğitimde hem testte bulunmasıdır. Bunu dosya içeriklerinin MD5 özetiyle denetliyoruz. Bu denetim birebir kopyaları yakalar, aynı ürünün farklı çekimlerini yakalayamaz.

**İndirme (`ensure_mvtec`):** Veri MVTec'in sunucusundan doğrudan iner; form ya da hesap gerekmez. Veri `MVTEC_DIR` altında zaten varsa yeniden indirilmez. Doğrudan indirme başarısız olursa Kaggle aynası (`kagglehub`) denenir.

**Veri okuma (`MVTecDataset`):** Görüntüyü, maskesini ve etiketini okur. Ön işleme adımları Bölüm 2'de anlatılıyor.
''')
C(module_code('mvtec_data.py', patches=[
    ("LOCAL_DATA_DIR = '/content/mvtec_ad'   # Colab yerel diski: hızlı ama her oturumda sıfırlanır",
     "LOCAL_DATA_DIR = MVTEC_DIR             # Bölüm 0'da ortama göre seçildi (Colab: /content/mvtec_ad)"),
    ("DRIVE_DATA_DIR = '/content/drive/MyDrive/computer_vision_project/data'",
     "DRIVE_DATA_DIR = None                  # birleştirilmiş notebook Drive kullanmaz"),
    ("        subprocess.run(['wget', '-c', '-q', '--show-progress', '-O', local_archive, url], check=True)\n",
     "        if shutil.which('wget'):\n"
     "            subprocess.run(['wget', '-c', '-q', '--show-progress', '-O', local_archive, url], check=True)\n"
     "        else:   # wget olmayan ortamlar (ör. Windows): Python ile indir\n"
     "            import urllib.request\n"
     "            urllib.request.urlretrieve(url, local_archive)\n"),
    ('''f"MVTec AD indirilemedi. Arşivi elle indirip Drive'a şu adla yükleyin:\\n  {drive_archive}")''',
     '''f"MVTec AD indirilemedi. Arşivi ({url}) elle indirip {local_dir} içine açın.")'''),
]))
C(cell_code(S00[4]))
C(cell_code(S00[5]))
M('''
### Resmi ayrımın doğrulanması
Veriyi kullanmadan önce indirilen kopyanın eksiksiz ve doğru olduğunu denetliyoruz. Kontrollerden biri tutmazsa hücre hata verir.
1. **Sayılar:** Her kategoride eğitim, kusursuz test ve kusurlu test sayıları makaledeki resmi değerlerle birebir aynı mı? Toplam 5.354 = 3.629 eğitim + 1.725 test olmalı.
2. **Eğitim kümesi:** Eğitimde yalnızca kusursuz görüntü var mı? PatchCore ve otokodlayıcı bu varsayıma dayanır.
3. **Maskeler:** Her kusurlu test görüntüsünün aynı boyutta, ikili ve boş olmayan bir maskesi var mı? Piksel düzeyindeki metrikler bu maskelerle hesaplanır.
4. **Sızıntı:** Eğitim ve test kümelerinde içeriği birebir aynı (MD5 özeti aynı) görüntü var mı?

Dört kontrol de geçiyor. Ayrıca görüntü boyutlarının kategoriye göre 700×700 ile 1024×1024 arasında değiştiği, grid, screw ve zipper'ın gri tonlu olduğu görülüyor.
''')
C(cell_code(S00[7]))
C(cell_code(S00[8]))
C(cell_code(S00[9]))
M('''
### Doğrulama kümesi
Proje şartnamesi eğitim, doğrulama ve test ayrımı istiyor; MVTec'in resmi ayrımında ise doğrulama kümesi yok. Bu yüzden her kategoride resmi eğitim görüntülerinin **%10'unu** sabit tohumla (`SPLIT_SEED = 0`) `val` kümesine ayırıyoruz (`build_index` içinde, `subset` sütunu).

| Küme | İçerik | Ne için kullanılır |
|---|---|---|
| `train` | resmi eğitim kümesinin %90'ı, yalnızca kusursuz | hafıza bankası ve otokodlayıcı eğitimi; az örnekli deneylerin örnekleri de buradan seçilir |
| `val` | resmi eğitim kümesinin %10'u, yalnızca kusursuz | sabit eşiğin seçimi, ablasyon seçimleri, otokodlayıcının doğrulama kaybı |
| `test` | resmi test kümesi, değiştirilmeden | yalnızca raporlanan nihai metrikler |

Böylece hiçbir karar test kümesine bakılarak verilmez. Ayrım deney tohumlarından bağımsızdır, yani üç tohumda da aynı `val` görüntüleri kullanılır. Ayrımın deterministik olduğu, indeks yeniden kurularak hücrede denetlenir.
''')
# INDEX satırı son ifadeden (split_tab) önce: tablo hücrenin çıktısı olarak görünmeye devam etsin
C(cell_code(rep(S00[11], "'-> data/mvtec_index.csv (subset sütunu)')\nsplit_tab",
                "'-> data/mvtec_index.csv (subset sütunu)')\n\n"
                "INDEX = index_df.drop(columns='md5')   # bütün notebook'ta kullanılan tek indeks\nsplit_tab")))
M('''
### Sınıf dağılımı ve örnekler
Kategoriler dengeli değil. Eğitim görüntüsü sayısı toothbrush'ta 60, hazelnut'ta 391. Kusurlu test görüntüsü sayısı transistor'da 40, pill'de 141. Bu yüzden sonuçlar önce her kategoride ayrı hesaplanır, sonra kategoriler eşit ağırlıkla ortalanır. Kategori başına sayılar `results/dataset_summary.csv` dosyasına yazılır.

Şekilde her kategoriden bir kusursuz ve bir kusurlu görüntü var; kırmızı çizgi kusur maskesinin sınırı.
''')
C(cell_code(S00[12]))

# =====================================================================================  2
M('''
## 2. Ön işleme ve veri artırma
**Ön işleme** (`MVTecDataset`, Bölüm 1'deki kod) her deneyde aynıdır:
1. Görüntü yüklenir, RGB'ye çevrilir ve [0,1] aralığına getirilir. Gri tonlu kategoriler (grid, screw, zipper) 3 kanala çoğaltılır.
2. Kısa kenar 256'ya getirilir, ortadan 224×224 kırpılır. Maske en yakın komşu ile boyutlandırılır ve ikili kalır.
3. Yalnızca testte ve istenirse zararsız değişim uygulanır (aşağıda).
4. ImageNet ortalaması ve standart sapmasıyla normalize edilir. Bu adım PatchCore içindir; otokodlayıcı [0,1] girdi kullanır.

**Veri artırma yok:**
- PatchCore eğitilmez. Hafıza bankası eğitim görüntülerinin olduğu gibi çıkarılan yamalarından kurulur.
- Otokodlayıcı da artırmasız eğitildi. Işık ya da döndürme artırması modeli Hipotez 2'de sınanan değişimlere önceden alıştırır ve iki yöntemin karşılaştırmasını bozardı.

**Zararsız değişimler veri artırma değildir:** yalnızca test görüntülerine uygulanırlar ve Hipotez 2'yi sınarlar.
''')
C(cell_code(S00[13]))
M('''
### Kırpma kontrolü: merkez kırpma kusurları dışarıda bırakıyor mu?
PatchCore'un standart ön işlemesi kısa kenarı 256 piksele getirir ve ortadan 224×224 keser. Bu, görüntünün her kenarından **%6,25**'lik bir şeridin atılması demek. Kusur bu şeritte kalırsa görüntü "kusurlu" etiketli olduğu halde model kusuru hiç görmez. Böyle bir kaçırma modelin değil ön işlemenin hatasıdır; başarısızlık analizinde (Bölüm 8) bunu ayırt edebilmek için önceden ölçüyoruz.

Her kusurlu test görüntüsü için kusur alanının kırpmadan sonra görünen oranını hesaplıyoruz (`kept_ratio`): 1, kusurun tamamı görünüyor; 0, kusur tamamen kesildi demek.

**Sonuç:** Kusurların ortalama %97,5'i kırpmadan sonra görünür kalıyor. 1.258 kusurlu görüntünün yalnızca birinde kusur tamamen kesiliyor (grid/glue/008), 6'sında yarısından azı kalıyor. En çok etkilenen kategoriler, kusurların kenara yakın olabildiği tile (ortalama %88), grid ve wood.
''')
C(cell_code(S00[15]))
C(cell_code(S00[16]))
M('''
### Zararsız görüntü değişimleri (`src/corruptions.py`)
Hipotez 2'yi sınamak için test görüntülerine kusur **eklemeyen** üç değişim uyguluyoruz. Bunlar bir üretim hattında kendiliğinden oluşabilecek, ürünün kusurlu olduğu anlamına gelmeyen farklardır. İyi bir anomali dedektörü bu değişimlerde alarm vermemelidir.

| Değişim | Gerçek hayattaki karşılığı | Parametre | Şiddet 1 / 2 / 3 |
|---|---|---|---|
| `brightness` | aydınlatma ya da pozlama farkı | çarpımsal kazanç | ×1,10 / ×1,20 / ×1,35 |
| `rotation` | ürünün banda hafif açılı gelmesi | açı (+ = saat yönünün tersi) | 2° / 5° / 10° |
| `blur` | odak kayması, titreşim | Gauss σ (224 pikselde) | 0,5 / 1,0 / 2,0 |

Ana deneylerde orta şiddet (`DEFAULT_SEVERITY = 2`) kullanılır. Değişimler deterministiktir; tohuma bağlı değildir.

**Tasarım kararları:**
- **Uygulama yeri:** Değişimler 224×224 kırpmadan sonra ve normalizasyondan önce uygulanır. Böylece σ ve açı, orijinal çözünürlüğü farklı olan kategorilerde aynı anlama gelir.
- **Döndürmede köşeler:** Boş kalan köşeler yansıtmayla doldurulur. Siyah köşeler modele kendi başına anomali gibi görünür ve değişimin etkisini yapay olarak büyütürdü.
- **Maskeler:** Döndürmede kusur maskesi de aynı açıyla döndürülür; ışık ve bulanıklık maskeyi değiştirmez. Böylece piksel metrikleri değişimli testte de doğru hesaplanır.

**Nicel kontrol:** Değişimlerin gerçekten "küçük" olduğunu PSNR ile ölçüyoruz. Şiddet 2'de ortalama PSNR ışıkta 22,31 dB, döndürmede 21,94 dB, bulanıklıkta 35,15 dB. Bozulma miktarı üç değişimde de şiddetle monoton artıyor.
''')
C(module_code('corruptions.py'))
C(cell_code(rep(S00[19], '# --- Birim-test niteliğinde kontroller (iş akışı 2.5\'te teste dönüştürülecek) ---',
                '# --- Kontroller (aynı özellikler Bölüm 9\'daki birim testlerinde de sınanıyor) ---')))
C(cell_code(S00[20]))
C(cell_code(S00[21]))
C(cell_code(S00[22]))
C(cell_code(S00[23]))

# =====================================================================================  3
M(r'''
## 3. Temel çizgi (baseline)
Temel çizgi olarak bir **evrişimli otokodlayıcı** kullanıyoruz (`src/baseline.py`).

**Neden bu yöntem:** Yeniden oluşturmaya dayalı yöntemler, PatchCore'dan önce anomali tespitinde kullanılan klasik yaklaşımdır (Bergmann ve ark. 2019). Otokodlayıcı yalnızca kusursuz görüntülerle eğitilir ve onları sıkıştırıp yeniden üretmeyi öğrenir. Kusurlu bir bölgeyi iyi üretemeyeceği varsayılır; yeniden üretim hatası anomali skoru olur. PatchCore ise hiç eğitilmez, önceden eğitilmiş öznitelikleri bir bankayla karşılaştırır. İkisini karşılaştırmak, "önceden öğrenilmiş genel öznitelik + en yakın komşu" yaklaşımının ne kazandırdığını gösterir.

**Mimari** (giriş 224×224×3, [0,1] aralığında; ImageNet normalizasyonu yok):

| Kısım | Katmanlar | Çıkış |
|---|---|---|
| Kodlayıcı | 5 × [Conv 4×4, adım 2 → BatchNorm → LeakyReLU(0,2)], kanallar 32-64-128-256-256 | 7×7×256 |
| Darboğaz | Conv 1×1 | **7×7×32 = 1.568 sayı** (girdinin ~1/96'sı) |
| Çözücü | Conv 1×1, sonra 4 × [ConvTranspose 4×4, adım 2 → BatchNorm → ReLU], son ConvTranspose → Sigmoid | 224×224×3 |

Darboğaz bilerek dar tutuldu. Geniş bir darboğaz kusurlu bölgeyi de kopyalayabilir ve hata küçük kalırdı.

**Eğitim:** Yalnızca `train` görüntüleri kullanılır. Kayıp, piksel başına ortalama kare hatadır (MSE):

$$\mathcal{L}(x) = \frac{1}{|x|}\,\lVert x - \hat{x}\rVert_2^2 \tag{9}$$

Optimizasyon Adam ile yapılır (öğrenme oranı $10^{-3}$, kosinüs azaltma, batch 16). Her kategori, boyutundan bağımsız olarak **2.000 adım** eğitilir. Her 50 adımda `val` kaybı ölçülür ve **en düşük val kaybındaki ağırlıklar** kullanılır. Bu kayıtlar öğrenme eğrilerini de verir (Bölüm 5). GPU'da karışık hassasiyet (fp16) kullanılır.

**Skor:** Piksel hatası kanallar üzerinden ortalanır ve PatchCore'daki gibi Gauss filtresiyle (σ = 4) yumuşatılır. Görüntü skoru, bu haritanın en büyük değeridir:

$$e(u) = \frac{1}{3}\sum_{c} \big(x_c(u) - \hat{x}_c(u)\big)^2, \qquad s_{\text{AE}}(x) = \max_u \,(G_\sigma * e)(u) \tag{10}$$

Eşik ve metrikler PatchCore'la aynı kurallarla hesaplanır: eşik temiz val skorlarından seçilir (Denklem 7), metrikler aynı fonksiyonla (`evaluate`) hesaplanır. Böylece karşılaştırmada yalnızca yöntem değişir.

**Karmaşıklık:** Eğitim maliyeti $O(\text{adım} \times B \times \text{FLOP}_{\text{ileri+geri}})$. Çıkarımda görüntü başına tek ileri geçiş yapılır; bellekte yalnızca model ağırlıkları tutulur, hafıza bankası yoktur.
''')
C('''
# baseline.py fonksiyon imzasında scoring.py'deki DEFAULT_SIGMA'yı kullanıyor. scoring Bölüm 4'te tanımlandığı
# için değer burada önceden veriliyor (scoring.py'dekiyle aynı: 4.0).
DEFAULT_SIGMA = 4.0
''')
C(module_code('baseline.py'))
M('''
**Veri yardımcısı:** `load_split` bir kategorinin bir kümesini (train, val ya da test; istenirse değişim uygulanmış) bellekte tensör olarak döndürür. Görüntüler normalize edilmez, [0,1] aralığında kalır; otokodlayıcının sigmoid çıkışı da bu aralıktadır.

Otokodlayıcı Bölüm 5'te eğitilir. Sonuçları Bölüm 5.4'te ve Bölüm 6'daki tablolarda PatchCore'la birlikte veriliyor.
''')
C('''
def load_split(cat, split, corruption='clean'):
    """[0,1] aralığında görüntüler (normalize=False): otokodlayıcı sigmoid çıkışıyla aynı ölçek."""
    ds = MVTecDataset(MVTEC_ROOT, cat, split, corruption=make_corruption(corruption, DEFAULT_SEVERITY),
                      normalize=False, index_df=INDEX)
    return collect_dataset(ds, num_workers=NUM_WORKERS)
''')

# =====================================================================================  4
M(r'''
## 4. Önerilen yöntem
Bu bölümdeki kod, rapordaki Denklem (1)–(8) ile birebir eşleşir. Hangi denklemin hangi fonksiyonda olduğu bölüm sonundaki tabloda.

**PatchCore** (Roth ve ark., CVPR 2022) üç adımdan oluşur:
1. Önceden eğitilmiş ve dondurulmuş bir omurgadan her görüntü için yama öznitelikleri çıkarılır.
2. Kusursuz eğitim görüntülerinin yamaları bir hafıza bankasında toplanır ve banka küçültülür.
3. Test görüntüsündeki her yamanın bankadaki en yakın komşusuna uzaklığı, o yamanın anomali skorudur.

İki omurgayı karşılaştırıyoruz: **WideResNet-50** (ImageNet'te denetimli eğitim) ve **DINOv2 ViT-S/14** (etiketsiz verilerle kendi kendine öğrenme).

$$\phi(x)_{h,w} = \Big[\,\mathcal{A}_{3\times3}\big(f_2(x)\big)_{h,w}\ ;\ \mathrm{Up}_{28}\big(\mathcal{A}_{3\times3}(f_3(x))\big)_{h,w}\Big] \in \mathbb{R}^{1536}, \quad h,w \in \{1,\dots,28\} \tag{1}$$

WRN50'de $f_2, f_3$ `layer2` ve `layer3` çıkışları, $\mathcal{A}_{3\times3}$ 3×3 yerel ortalamadır. DINOv2'de $\phi(x)_{h,w}$ son bloğun yama token'ıdır (16×16×384, CLS hariç).

$$\mathcal{M} = \bigcup_{x \in \mathcal{X}_{\text{train}}} \{\phi(x)_{h,w}\}_{h,w} \tag{2}$$

$$\mathcal{M}_C \leftarrow \mathcal{M}_C \cup \Big\{\arg\max_{m \in \mathcal{M}} \ \min_{c \in \mathcal{M}_C} \lVert \psi(m) - \psi(c) \rVert_2\Big\}, \qquad |\mathcal{M}_C| = \max\big(1, \lfloor r\,|\mathcal{M}| \rfloor\big) \tag{3}$$

Denklem (3), k-center greedy coreset seçimidir. $\psi$, 128 boyuta rastgele izdüşümdür. Ana deneylerde $r = 0{,}1$; ilk merkez tohuma bağlıdır.

$$s(p) = \min_{m \in \mathcal{M}_C} \lVert p - m \rVert_2 \tag{4}$$

$$s(x) = \max_{h,w}\ s\big(\phi(x)_{h,w}\big) \tag{5}$$

$$A(x) = G_\sigma * \mathrm{Up}_{224}\big(S(x)\big), \qquad \sigma = 4 \tag{6}$$

Denklem (6)'da $S(x)$, $H' \times W'$ yama skorlarıdır. Bilineer büyütmeden sonra Gauss filtresi uygulanır.

| Denklem | Kod |
|---|---|
| (1) yama öznitelikleri | `extract_features` (`src/features.py`) |
| (2)–(3) hafıza bankası, coreset | `build_memory_bank`, `kcenter_greedy` (`src/memory_bank.py`) |
| (4) yama skoru | `knn_patch_scores` (`src/scoring.py`) |
| (5) görüntü skoru | `image_scores` |
| (6) ısı haritası | `anomaly_maps` |
| (7) eşik ve karar kuralı | `select_threshold`, `evaluate` (`src/metrics.py`) |
| (8) PRO | `pro_curve`, `pro_score` |
| (9)–(10) otokodlayıcı (Bölüm 3) | `train_autoencoder`, `score_autoencoder` (`src/baseline.py`) |
''')
M('''
### 4.1 Omurga ve yama öznitelikleri — Denklem (1)
`extract_features` iki omurgayı aynı arayüzle sarar ve her görüntü için bir yama öznitelik ızgarası `(H', W', D)` döndürür. Omurgalar eğitilmez, yalnızca ileri geçiş yapılır.
- **WRN50:** `layer2` (28×28) ve `layer3` (14×14) çıkışlarına 3×3 yerel ortalama uygulanır. `layer3` 28×28'e büyütülür ve ikisi kanal ekseninde birleştirilir: 28×28×1536. Orta katmanlar hem yerel ayrıntıyı hem de biraz bağlamı taşıdığı için PatchCore makalesindeki seçim budur.
- **DINOv2:** 224×224 girişte 14 piksellik yamalar 16×16'lık bir ızgara verir. Son bloğun yama token'ları kullanılır (CLS token hariç): 16×16×384.
''')
C(module_code('features.py'))
M('''
### 4.2 Hafıza bankası ve k-center greedy coreset — Denklem (2)–(3)
Banka yalnızca `train` kümesinin özniteliklerinden kurulur; val ve test görüntüleri asla bankaya girmez.

Bütün eğitim yamalarını tutmak pahalıdır. Örneğin carpet'te 252 görüntü × 784 yama ≈ 197 bin yama var ve her test yaması bunların hepsiyle karşılaştırılırdı. **k-center greedy** bankayı %10'a indirir ama öznitelik uzayının kapsamasını korur. Her adımda, seçilmiş merkezlere en uzak yamayı ekler; böylece seyrek görülen normal desenler de bankada temsil edilir. Uzaklıklar hız için 128 boyuta rastgele izdüşümle hesaplanır.
''')
C(module_code('memory_bank.py'))
M('''
**Boyut kontrolü:** Her omurgadan 4 görüntülük tek bir batch geçirilir. Çıkış WRN50'de `(4, 28, 28, 1536)`, DINOv2'de `(4, 16, 16, 384)` olmalı; ilk çalıştırmada omurga ağırlıkları da burada iner.
''')
C(cell_code(rep(S01[9], "train_ds = MVTecDataset(MVTEC_ROOT, 'carpet', 'train')",
                "train_ds = MVTecDataset(MVTEC_ROOT, 'carpet', 'train', index_df=INDEX)")))
M(r'''
### 4.3 k-NN yama skoru, ısı haritası ve görüntü skoru — Denklem (4)–(6)
- **Yama skoru (4):** `knn_patch_scores` her test yamasının bankadaki en yakın komşusuna uzaklığını hesaplar. Normal bir yamanın bankada yakın bir benzeri vardır; kusurlu yamanın yoktur.
- **Görüntü skoru (5):** `image_scores` en büyük yama skorunu alır. Küçük bir kusur bile tek bir yamada yüksek skor verir ve görüntüyü kusurlu yapmaya yeter.
- **Isı haritası (6):** `anomaly_maps` yama skorlarını 224×224'e bilineer büyütür ve σ = 4 Gauss filtresiyle yumuşatır. Kusurun yerini gösteren harita budur.

**Uygulama:** Uzaklıklar $\lVert q-b\rVert^2 = \lVert q\rVert^2 + \lVert b\rVert^2 - 2\,q\cdot b$ açılımıyla matris çarpımı olarak hesaplanır. Test yamaları ve banka parçalar halinde işlendiği için bellek kullanımı banka boyutundan bağımsız kalır. Karekök yalnızca en küçük değerlere alınır.

**Karmaşıklık:** Bir görüntü için $O(H'W' \cdot M \cdot D)$. WRN50'de carpet için bu $784 \times 19{,}756 \times 1536 \approx 2{,}4 \times 10^{10}$ çarpma-toplama işlemi; GPU'da milisaniyeler, CPU'da saniyeler sürer.
''')
C(module_code('scoring.py'))
M('''
#### Gerçek veriyle ön deneme (carpet, iki omurga)
Buraya kadar tanımlanan zincirin (öznitelik → banka → skor → harita) gerçek veride uçtan uca çalıştığını gösteriyoruz. carpet kategorisinde iki omurgayla banka kurulur ve temiz test görüntüleri skorlanır. AUROC burada yalnızca hızlı bir sağlık kontrolü için `sklearn` ile hesaplanır. Eşik, PRO ve FPR gibi resmi metrikler 4.4'te tanımlanıyor; bu deneme sonuç dosyalarına yazılmaz.

Literatürde WRN50 ile carpet image AUROC'u 0,98–0,99 civarında. Bizde WRN50 0,988, DINOv2 0,998 çıkıyor. Altındaki şekil, aynı test görüntüleri için iki omurganın ısı haritalarını yan yana gösteriyor.

GPU gerekir: `RUN_SANITY` yalnızca GPU varsa açıktır. T4'te yaklaşık 3–5 dakika sürer.
''')
s03_6 = rep(S03[6], 'RUN_REAL_DATA = True   # GPU yoksa veya sadece birim testleri istenirse False', 'RUN_REAL_DATA = RUN_SANITY')
s03_6 = rep(s03_6, '    MVTEC_ROOT = ensure_mvtec()\n', '')
C(with_else(cell_code(s03_6), SKIP_SANITY))
C(cell_code(S03[7]))
M(r'''
### 4.4 Eşik ve metrikler (`src/metrics.py`) — Denklem (7)–(8)
Bir üretim hattında model her görüntü için "kusurlu / kusursuz" kararı vermek zorundadır. Bu yüzden eşik seçimi yöntemin bir parçası sayılır. Metrik fonksiyonları Bölüm 5–6'daki bütün koşularda kullanıldığı için burada tanımlanıyor.

**Sabit eşik:** Her koşu (omurga × kategori × tohum) için eşik, **temiz val** görüntülerinin skorlarının %99 yüzdeliğidir. Skor eşiği aşarsa görüntü kusurlu sayılır:

$$\tau = Q_{0{,}99}\big(\{\,s(x) : x \in \mathcal{X}_{\text{val}}\,\}\big), \qquad \hat{y}(x) = \mathbf{1}\big[s(x) > \tau\big] \tag{7}$$

Val kümesi kategori başına 6–39 görüntü olduğu için eşik pratikte "en yüksek normal val skoru" civarındadır. Değişimli testlerde de aynı temiz val eşiği kullanılır. Hipotez 2 tam olarak bunu sınar: temiz veride seçilmiş eşik, zararsız bir değişim altında da geçerli kalıyor mu? Eşik hiçbir zaman test verisine bakılarak seçilmez.

**Metrikler:**

| Metrik | Tanım | Neyi ölçer |
|---|---|---|
| **Image AUROC** | görüntü skoru ile 0/1 etiketin ROC eğrisi altındaki alan | kusurlu görüntüyü normalden ayırma (eşikten bağımsız) |
| **Pixel AUROC** | bütün test piksellerinde ısı haritası ile maske | kusurun yerini bulma |
| **PRO** | her kusur bölgesinin ne kadarının yakalandığı, bölgeler üzerinden ortalama | küçük kusurlara da eşit ağırlık veren yerelleştirme |
| **FPR@eşik** | kusursuz **test** görüntülerinde alarm oranı | Hipotez 2: zararsız değişim yanlış alarm üretiyor mu |
| **TPR@eşik** | kusurlu test görüntülerinde yakalama oranı | eşiğin kaçırma bedeli |
| **inference_ms** | öznitelik + k-NN + harita, görüntü başına | pratik maliyet |

**PRO** (Bergmann ve ark. 2021): Eşik $t$ için tahmin edilen bölge $P_t = \{A \ge t\}$, kusur bölgeleri $C_1,\dots,C_K$ (maskenin 8-komşulukla bağlantılı parçaları):

$$\mathrm{PRO}(t) = \frac{1}{K}\sum_{k} \frac{|P_t \cap C_k|}{|C_k|}, \qquad \mathrm{FPR}(t) = \frac{|P_t \cap \text{normal}|}{|\text{normal}|}, \qquad \mathrm{PRO\ skoru} = \frac{1}{0{,}3}\int_0^{0{,}3} \mathrm{PRO}\, d\,\mathrm{FPR} \tag{8}$$

Pixel AUROC çok pikselli büyük kusurlara fazla ağırlık verir; PRO her kusur bölgesini bir kez sayar. Bu yüzden ikisini birlikte raporluyoruz. PRO'yu hesaplamak için bütün pikseller bir kez sıralanır ve katkılar kümülatif toplanır; her eşik için ayrı hesap gerekmez ve sonuç yaklaşık değil, kesindir.
''')
C(module_code('metrics.py'))

# =====================================================================================  5
M('''
## 5. Eğitim
**PatchCore'da gradyanla eğitim yoktur.** Buradaki "eğitim", dondurulmuş omurgayla `train` görüntülerinin yama özniteliklerini çıkarıp hafıza bankasını kurmaktır (Denklem 2–3). Gradyanla eğitilen tek model otokodlayıcıdır; eğitim ve doğrulama kayıp eğrileri 5.4'te.

| Alt bölüm | Ne yapılıyor | Bayrak |
|---|---|---|
| 5.1 | carpet için WRN50 hafıza bankası | `RUN_SANITY` |
| 5.2 | Otokodlayıcının carpet'te eğitimi ve değerlendirilmesi | `RUN_SANITY` |
| 5.3 | Tam koşular: 15 kategori × 3 tohum × (temiz + 3 değişim), üç yöntem | `RUN_EXPERIMENTS` |
| 5.4 | Otokodlayıcı öğrenme eğrileri (kayıtlı geçmişten) | her zaman |
''')
M('''
### 5.1 PatchCore hafıza bankası (carpet, WRN50, %10 coreset)
PatchCore'un "eğitimi" bir kategoride şöyle görünür: 252 eğitim görüntüsünden 252 × 784 ≈ 197 bin yama çıkar, k-center greedy bunun %10'unu seçer. Beklenen banka 19.756 × 1536; hücre bunu `expected_bank_size` ile denetler. k-center greedy CPU'da çok yavaş olduğu için hücre yalnızca GPU varsa çalışır.
''')
C(gate(cell_code(S01[10]) + "\ndel model, train_feats   # tek notebook'ta bellek birikmesin (~1,2 GB öznitelik)\n"
       "if DEVICE == 'cuda':\n    torch.cuda.empty_cache()", 'RUN_SANITY') + '\nelse:\n    print(' + repr(SKIP_SANITY) + ')')
M('''
### 5.2 Otokodlayıcı eğitimi: gerçek veriyle deneme (carpet, tohum 42)
Otokodlayıcının eğitim döngüsü carpet'te bir kez çalıştırılır: 2.000 adım, her 50 adımda val kaybı ölçülür ve en iyi ağırlıklar seçilir. Ardından model, PatchCore'la aynı eşik ve metriklerle değerlendirilir ve sonuç PatchCore'un carpet sonucuyla karşılaştırılır. Altındaki şekil kayıp eğrisini ve birkaç yeniden oluşturma örneğini gösteriyor.

Bu bir denemedir ve sonuç dosyalarına yazmaz; yalnızca `RUN_SANITY` açıksa çalışır.

**Şekilde görülenler:**
- **(a) Kayıp eğrisi:** Eğitim kaybı 2.000 adım boyunca düşüyor. Doğrulama kaybı ise yaklaşık 1.200. adımdan sonra düzleşiyor; en iyi ağırlıklar bu noktadan alınıyor.
- **(b) Yeniden oluşturma:** Model halı dokusunu düzenli ama ayrıntısız üretiyor. Büyük kusurlar (`color`, `cut`) hata haritasında belirgin. Küçük bir kusurda (`hole`) ise dokunun kendi yeniden üretim hatası da yüksek olduğu için kusur öne çıkmıyor.

carpet, otokodlayıcının zorlandığı kategorilerden biri: tam koşularda temiz test AUROC'u ~0,70, PatchCore WRN50'de 0,988.
''')
C(with_else(cell_code(rep(rep(S02[8], 'RUN_REAL_DATA = True', 'RUN_REAL_DATA = RUN_SANITY'), 'Karşılaştırma (2.4, aynı kategori, temiz)', 'Karşılaştırma (Bölüm 4 ön denemesi, aynı kategori, temiz)')), SKIP_SANITY))
C(cell_code(S02[9]))
M('''
### 5.3 Tam koşular
Her (kategori, tohum) için yapılanlar:
1. Model `train` ile kurulur: otokodlayıcı eğitilir, PatchCore'da banka kurulur.
2. Eşik temiz `val` skorlarından seçilir (Denklem 7).
3. Temiz test ve üç değişimli test (şiddet 2) aynı eşikle değerlendirilir.

Sonuçlar `interface` fonksiyonlarıyla `results/` altına yazılır; koşular kaldığı yerden devam eder. `RUN_EXPERIMENTS = False` iken koşular atlanır. Sonraki hücreler aynı kontrolleri indirilen kayıtlı sonuçlar üzerinde yapar.

| Koşu | Klasör | Satır | T4 süresi |
|---|---|---|---|
| Otokodlayıcı | `results/` | 180 | ~65 dk |
| Uçtan uca deneme: carpet + bottle, WRN50, tohum 42 | `results/deneme_26/` | 8 | ~3 dk |
| PatchCore WRN50 | `results/patchcore_wrn50/` | 180 | ~1,5 saat |
| PatchCore DINOv2 | `results/patchcore_dinov2/` | 180 | ~40 dk |
''')
M('''
#### Otokodlayıcı: 15 kategori × 3 tohum × (temiz + 3 değişim)
Her (kategori, tohum) için model `train` ile eğitilir ve eşik temiz `val`'den seçilir. Ardından temiz test ve üç değişimli test (şiddet 2) aynı eşikle değerlendirilir.
- **Yazılanlar:** `metrics.csv` (koşu başına 4 satır), `image_scores.csv` (val ve 4 test kümesi) ve kayıp geçmişi `ae_history.csv`.
- **Kaldığı yerden devam:** Dört satırı tamamlanmış (kategori, tohum) atlanır. Oturum koparsa hücreyi yeniden çalıştırmak yeter.
- **Süre:** 45 koşu, T4'te toplam ~65 dk. Hücre ilerlerken kalan süreyi yazdırır.
- **Saklanmayanlar:** Otokodlayıcının 224×224 hata haritaları yer kapladığı için saklanmaz; gerektiğinde bir kategori ~1 dk'da yeniden eğitilebilir.
''')
C(with_else(cell_code(rep(S02[11], 'RUN_FULL_AE = True', 'RUN_FULL_AE = RUN_EXPERIMENTS')), SKIP_EXP))
M('''
#### PatchCore: koşu fonksiyonu
`run_patchcore_grid`, kategori × tohum × (temiz, ışık, döndürme, bulanıklık) koşularını yapar. Öznitelikler tohuma bağlı olmadığı için kategori başına bir kez çıkarılır; her tohum yalnızca kendi bankasını kurar.
''')
C(cell_code(rep(S01[13], '#B\n', '')))
M('''
#### PatchCore: uçtan uca deneme (carpet + bottle, WRN50, tohum 42)
Tam koşudan önce bütün zincir, sonuç dosyası yazacak şekilde iki kategoride denenir: bir doku (carpet) ve bir nesne (bottle). Hücre, carpet sonucunun Bölüm 4'teki ön denemeyle aynı çıktığını denetler.
''')
s01_14 = rep(S01[14], '#C\n', '')
s01_14 = rep(s01_14, "RESULTS_26 = os.path.join(PROJECT_DIR, 'results', 'deneme_26')\nrun_patchcore_grid(['carpet', 'bottle'], [42], RESULTS_26)",
             "RESULTS_26 = os.path.join(RESULTS_DIR, 'deneme_26')\nif RUN_EXPERIMENTS:\n    run_patchcore_grid(['carpet', 'bottle'], [42], RESULTS_26)")
s01_14 = rep(s01_14, "'carpet, DURUM.md ön denemesiyle uyuşmuyor'", "'carpet, gerçek veri ön denemesiyle (Bölüm 4) uyuşmuyor'")
s01_14 = rep(s01_14, "print('✔ 2.6 tamam. bottle temiz FPR:'", "print('✔ Uçtan uca deneme tamam. bottle temiz FPR:'")
C(cell_code(s01_14))
M('''
#### PatchCore WRN50: 15 kategori × 3 tohum
Sonuçlar `results/patchcore_wrn50/` altına yazılır. Hücre 180 satırın (15 × 3 × 4) tamam olduğunu denetler ve koşul başına ortalamaları yazdırır. Temiz testte image AUROC 0,989; yanlış alarm oranı ise temizde 0,11'den bulanıklıkta 0,80'e çıkıyor.
''')
s01_15 = rep(S01[15], "RESULTS_I = os.path.join(PROJECT_DIR, 'results', 'patchcore_wrn50')   # results ları ayrı klasörde tutalım\nrun_patchcore_grid(CATEGORIES, SEEDS, RESULTS_I)",
             "RESULTS_I = os.path.join(RESULTS_DIR, 'patchcore_wrn50')\nif RUN_EXPERIMENTS:\n    run_patchcore_grid(CATEGORIES, SEEDS, RESULTS_I)")
C(cell_code(s01_15))
M('''
#### PatchCore DINOv2: 15 kategori × 3 tohum
Aynı koşular DINOv2 omurgasıyla yapılır; sonuçlar `results/patchcore_dinov2/` altına yazılır ve aynı kontroller yapılır.
''')
s01_16 = rep(S01[16], "#E — 3.3 DINOv2 (Ahmet'in kopyası; İrem'in 01'i değişmez)\nassert os.environ.get('PROJECT_USER') == 'A', \"Hücre A'da PROJECT_USER = 'A' yapılmalı\"\n", '')
s01_16 = rep(s01_16, "RESULTS_A = os.path.join(PROJECT_DIR, 'results', 'patchcore_dinov2')\nrun_patchcore_grid(",
             "RESULTS_A = os.path.join(RESULTS_DIR, 'patchcore_dinov2')\nif RUN_EXPERIMENTS:\n    run_patchcore_grid(")
s01_16 = rep(s01_16, "'carpet, 2.4 DINOv2 ön denemesiyle uyuşmuyor'", "'carpet, DINOv2 ön denemesiyle uyuşmuyor'")
s01_16 = rep(s01_16, "print('✔ 3.3 tamam')", "print('✔ DINOv2 koşuları tamam')")
C(cell_code(s01_16))
M('''
### 5.4 Öğrenme eğrileri ve otokodlayıcı özeti
Otokodlayıcının 45 koşudaki eğitim ve doğrulama kayıpları kayıtlı geçmişten (`ae_history.csv`) çizilir. Her koşuda en düşük doğrulama kaybındaki ağırlıklar kullanıldı. Üstteki tablo, kategori başına temiz test sonuçlarını üç tohumun ortalaması ± std olarak veriyor.

Otokodlayıcının temiz testteki ortalama image AUROC'u 0,815. Kategoriler arası fark büyük: toothbrush, hazelnut, wood ve grid'de 0,97–0,99, cable, metal_nut ve transistor'da 0,55–0,61. Çok parçalı ve ayrıntılı nesnelerde yeniden üretim hatası kusuru normalden ayırmaya yetmiyor.
''')
C(cell_code(S02[12]))

# =====================================================================================  6
M('''
## 6. Değerlendirme (≥ 3 tohum, ortalama ± std)
**Protokol:**
- 3 tohum (42, 100, 2026) × 15 kategori × 4 koşul (temiz, ışık, döndürme, bulanıklık), üç yöntem.
- Her tohumda 15 kategorinin ortalaması alınır. Tablolarda bu değerlerin 3 tohum arasındaki ortalaması ± std'si (ddof = 1) verilir.
- Metrikler: image AUROC, pixel AUROC, PRO, sabit eşikte FPR ve TPR.

**Tohumun etkisi:**
- PatchCore'da omurga dondurulmuştur ve val ayrımı tohumdan bağımsızdır (`SPLIT_SEED = 0`). Tohum yalnızca coreset'in ilk merkezini ve rastgele izdüşümü değiştirir.
- Bu yüzden PatchCore'da tohumlar arası std çok küçüktür: image AUROC'ta ≤ 0,002, FPR'de en fazla 0,017.
- Otokodlayıcıda tohum, başlangıç ağırlıklarını ve mini-batch sırasını değiştirir (image AUROC std 0,005).
- Bu std veri ayrımından gelen değişkenliği içermez.

`RUN_EXPERIMENTS = True` ile yeniden koşulduğunda GPU hesaplarının deterministik olmaması yüzünden üçüncü ondalıkta küçük farklar görülebilir.
''')
M('''
### 6.1 Gerçek veriyle metrik denemesi (carpet, iki omurga)
Değerlendirme protokolü tek bir kategoride, iki omurgayla baştan sona uygulanır:
1. Banka `train` görüntülerinden kurulur.
2. Eşik temiz `val` skorlarından seçilir (Denklem 7).
3. Bütün metrikler (PRO dahil) `test` kümesinde hesaplanır.

image ve pixel AUROC, Bölüm 4'teki ön denemeyle aynı çıkıyor (WRN50 0,988 / 0,987, DINOv2 0,998 / 0,988). Altındaki şekil PRO eğrilerini ve skorların eşiğe göre dağılımını gösteriyor. Bu deneme sonuç dosyalarına yazmaz; yalnızca `RUN_SANITY` açıksa çalışır.
''')
s03_12 = rep(S03[12], 'RUN_REAL_DATA = True   # GPU yoksa False', 'RUN_REAL_DATA = RUN_SANITY')
s03_12 = rep(s03_12, '    MVTEC_ROOT = ensure_mvtec()\n', '')
s03_12 = rep(s03_12, "print('2.3 ön denemesi (karşılaştırma): WRN50 0.988 / 0.987, DINOv2 0.998 / 0.988 (image / pixel AUROC)')",
             "print('Bölüm 4 ön denemesi (karşılaştırma): WRN50 0.988 / 0.987, DINOv2 0.998 / 0.988 (image / pixel AUROC)')")
C(with_else(cell_code(s03_12), SKIP_SANITY))
C(cell_code(S03[13]))

M('''
### 6.2 Sonuç tabloları ve şekiller
Bu kısım üç yöntemin kayıtlı sonuçlarını okur; model eğitilmez, GPU gerekmez. Bütün tablolarda aynı ortalama kuralı kullanılır:
1. Her tohumda 15 kategorinin ortalaması alınır; kategoriler eşit ağırlıklıdır.
2. Bu üç değerin ortalaması ± std'si raporlanır.

Tablolar `results/tables/`, şekiller `figures/` altına kaydedilir.
''')
M('''
#### Hazırlık
Analizde kullanılan klasörler, metrik ve değişim adları tanımlanır. Analiz şekilleri için ortak bir görünüm (çözünürlük, ızgara) ayarlanır.
''')
s04_2 = S04[2]
s04_2 = rep(s04_2, "import os, sys, warnings\nimport numpy as np\nimport pandas as pd\nimport matplotlib.pyplot as plt\n", "import warnings\n")
s04_2 = rep(s04_2, """try:
    from google.colab import drive
    drive.mount('/content/drive')
    ROOT = '/content/drive/MyDrive/computer_vision_project'
except ImportError:
    ROOT = os.environ['CV_ROOT']

RES = f'{ROOT}/results'
FIG = f'{ROOT}/figures'
TAB = f'{ROOT}/results/tables'
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)
sys.path.insert(0, f'{ROOT}/src')   # tek notebook'ta birleştirirken bu satır silinecek
""", """ROOT = WORK_DIR
RES = RESULTS_DIR
FIG = FIGURES_DIR
TAB = os.path.join(RESULTS_DIR, 'tables')
os.makedirs(TAB, exist_ok=True)
""")
s04_2 = rep(s04_2, "plt.rcParams.update({'figure.dpi': 110, 'axes.grid': True, 'grid.alpha': 0.3})",
            "ANALIZ_RC = {'figure.dpi': 110, 'axes.grid': True, 'grid.alpha': 0.3}   # yalnızca analiz şekilleri (Bölüm 6 ve 8)\n"
            "_RC_ESKI = {k: plt.rcParams[k] for k in ANALIZ_RC}\n"
            "plt.rcParams.update(ANALIZ_RC)")
C(cell_code(s04_2))


def s04_md(i, **subs):
    t = S04[i]
    for old, new in subs.items():
        t = rep(t, old, new)
    t = re.sub(r'^## ', '#### ', t, flags=re.M)
    return t


ANALIZ_MD = {
    3: '''
#### Sonuçların birleştirilmesi
Otokodlayıcı, PatchCore WRN50 ve PatchCore DINOv2'nin metrik satırları tek tabloda toplanır ve her satıra yöntem adı eklenir. Her yöntemde 15 kategori × 3 tohum × 4 koşul = 180 satır var, toplam 540.
''',
    5: '''
#### Tablo 1 — Genel sonuçlar (ortalama ± std, 3 tohum)
Üç yöntemin dört koşuldaki (temiz, ışık, döndürme, bulanıklık) bütün metrikleri.

**Sonuç:** Temiz testte PatchCore WRN50 image AUROC'ta 0,989, DINOv2 0,978, otokodlayıcı 0,815 veriyor. Sabit eşikte temiz yanlış alarm oranı WRN50'de 0,113, DINOv2'de 0,139. PatchCore'da tohumlar arası std çok küçük (AUROC'ta ≤ 0,002, FPR'de ≤ 0,017), çünkü tohum yalnızca coreset seçimini etkiliyor. Tablo `tablo1_genel.csv` olarak kaydedilir.
''',
    7: '''
#### Tablo 2 — Yanlış alarm artışı (Hipotez 2)
Hipotez 2'nin doğrudan ölçüsü: her tohumda, değişimli testteki FPR'den aynı koşunun temiz FPR'si çıkarılır, sonra üç tohumun ortalaması ± std'si alınır. Pozitif değer, zararsız değişimin yanlış alarm ürettiğini gösterir.

**Sonuç:** WRN50'de yanlış alarm oranı ışıkta +0,11, döndürmede +0,37, bulanıklıkta +0,69 artıyor; Hipotez 2 WRN50 için güçlü biçimde destekleniyor. DINOv2 ışığa (+0,03) ve bulanıklığa (+0,07) çok daha dayanıklı, döndürmede ise WRN50'den de kötü (+0,45). Otokodlayıcıda bulanıklık yanlış alarmı biraz azaltıyor (−0,07). Olası açıklama: model zaten ayrıntısız ürettiği için bulanık bir girdiyi daha az hatayla yeniden üretiyor.
''',
    9: '''
#### Tablo 3 — Kategori bazında temiz sonuçlar
15 kategori × 3 yöntem için image AUROC, PRO ve FPR (temiz test, 3 tohum ortalaması ± std). Kategoriler doku ve nesne olarak gruplanmıştır.

**Sonuç:** WRN50 AUROC'u 15 kategorinin hepsinde 0,95'in üstünde. DINOv2'nin en zayıf kategorisi screw: AUROC 0,903, PRO 0,771; WRN50'de bunlar 0,981 ve 0,952. Olası açıklama: vidadaki küçük kusurlar, DINOv2'nin daha kaba 16×16 ızgarasında (WRN50'de 28×28) tek bir yamanın küçük bir parçasına düşüyor.
''',
    11: '''
#### Şekil — Değişim türüne göre başarım
Solda image AUROC, sağda sabit eşikte yanlış alarm oranı; üç yöntem ve dört koşul. Çubuklar 3 tohum ortalaması, çizgiler std.

PatchCore'un AUROC'u değişimlerde en fazla 0,05 düşüyor; tek istisna DINOv2'nin döndürmedeki düşüşü (0,978 → 0,891). Asıl etki yanlış alarm oranında: WRN50'nin FPR'si bulanıklıkta 0,80'e çıkarken DINOv2'ninki 0,21'de kalıyor. Yani bir değişim modelin sıralama başarısını pek bozmasa bile sabit eşiği geçersiz kılabiliyor.
''',
    13: '''
#### Şekil — Doku ve nesne kategorileri (Hipotez 1)
Temiz testte image AUROC ve PRO, doku (5) ve nesne (10) kategorileri için ayrı ayrı.

AUROC'ta dokuda iki omurga neredeyse eşit (DINOv2 − WRN50 = +0,003), nesnede DINOv2 geride (−0,019). PRO'da DINOv2 iki grupta da biraz geride. Farkın anlamlılığı 6.3'te sınanıyor.
''',
    15: '''
#### Şekil — Kategori × değişim yanlış alarm haritası
İki PatchCore modeli yan yana; her hücre bir kategorinin bir değişim altındaki yanlış alarm oranı (3 tohum ortalaması).

Yanlış alarm birkaç kategoride yoğunlaşıyor. WRN50'de carpet, leather ve grid, döndürme ve bulanıklıkta neredeyse her kusursuz görüntüde alarm veriyor; capsule ise ışığa duyarlı (0,87). DINOv2'de bulanıklık sorunu büyük ölçüde kayboluyor, döndürmedeki yanlış alarmlar ise sürüyor.
''',
}
for i in (3, 5, 7, 9, 11, 13, 15):
    M(ANALIZ_MD[i])
    C(cell_code(S04[i + 1]))
M('''
#### Üretilen tablo ve şekiller
Bu kısımda üretilen dosyalar listelenir. Ablasyon şekli Bölüm 7'de çizilir.
''')
C(cell_code(rep(S04[18], "'fig_fpr_heatmap.png', 'fig_ablation.png']", "'fig_fpr_heatmap.png']"))
  + "\nplt.rcParams.update(_RC_ESKI)   # analiz görünümü yalnızca analiz şekilleri için; sonraki bölümler varsayılanla çizilir")
M('''
### 6.3 İstatistik testleri
Tablolardaki farkların tesadüf olup olmadığını sınıyoruz. Örnek sayısı küçük olduğu (15 kategori) ve dağılım varsayımı yapmak istemediğimiz için parametrik olmayan testler kullanıyoruz. Bütün testler iki yönlü; anlamlılık düzeyi 0,05.
''')
M('''
#### Ana test: 15 kategoride eşleştirilmiş Wilcoxon (DINOv2 ve WRN50)
Her kategoride iki omurganın temiz test sonucu (3 tohum ortalaması) bir çift oluşturur; Wilcoxon işaretli sıra testi bu 15 çiftin farkını sınar. İkinci tablo aynı testi Hipotez 2 için yapar: her kategoride iki omurganın yanlış alarm artışlarını (değişimli − temiz FPR) karşılaştırır.

**Sonuç:**
- **Genel başarım:** İki omurga arasında anlamlı fark yok (image AUROC p = 0,17, PRO p = 0,11).
- **Yanlış alarm artışı:** Işıkta (p = 0,011) ve bulanıklıkta (p = 0,0001) WRN50'nin artışı anlamlı olarak daha büyük. Döndürmede fark anlamlı değil (p = 0,42).
''')
C(cell_code(S04[21]))
M('''
#### Doku ve nesne farkı: Mann–Whitney (Hipotez 1)
Hipotez 1 mutlak değil göreli bir iddia: DINOv2'nin WRN50'ye göre durumu dokuda nesneden daha iyi olmalı. Bunu sınamak için her kategoride DINOv2 − WRN50 farkı hesaplanır ve 5 doku kategorisinin farkları 10 nesne kategorisininkilerle Mann–Whitney U testiyle karşılaştırılır.

**Sonuç:** image AUROC'ta fark dokuda +0,003, nesnede −0,019 ve iki grup anlamlı olarak farklı (p = 0,037). PRO'da fark anlamlı değil (p = 0,31). DINOv2 dokuda WRN50'ye yetişiyor ama onu geçmiyor; nesnede geride kalıyor. Bu, Hipotez 1'in göreli biçimini image AUROC için destekliyor.
''')
C(cell_code(S04[23]))
M('''
#### Grup içi test: kusur türü düzeyinde Wilcoxon
Doku grubunda yalnızca 5 kategori olduğu için önceki testlerin gücü düşük. Örnek sayısını artırmak için kusur türü düzeyine iniyoruz. Her (kategori, kusur türü) için, o kusur türünü kusursuz test görüntülerinden ayırma AUROC'u iki omurgada ayrı hesaplanır ve tohumlar üzerinden ortalanır. Dokuda 25, nesnede 48 kusur türü var. Hücre bütün görüntü skorlarını okuduğu için 1–2 dakika sürebilir.

**Sonuç:** Dokuda iki omurga arasında fark yok (ortalama +0,003, p = 0,24). Nesnede WRN50 anlamlı olarak daha iyi (ortalama −0,018, p = 0,002; 48 kusur türünün 28'inde WRN50, 8'inde DINOv2 önde).
''')
C(cell_code(S04[25]))
M('''
#### Test sonuçlarının kaydı
Test tabloları `results/tables/` altına yazılır; hücre dosyaların varlığını kontrol eder ve listeler.
''')
C(cell_code(S04[27]))

# =====================================================================================  7
M('''
## 7. Ablasyon çalışması
Ana deneylerde PatchCore makalesindeki ayarlar kullanıldı: WRN50'de `layer2+layer3`, DINOv2'de son blok, %10 coreset ve eğitim kümesinin tamamı. Ablasyon, bu seçimlerin sonucu ne kadar etkilediğini gösteriyor. Her eksende yalnızca bir ayar değiştirilir, diğerleri ana ayarda kalır. Bütün ablasyonlar temiz testte ve 15 kategoride yapılır; değişimlerin etkisi zaten ana deneylerde ölçüldü.

| Eksen | Omurga | Denenen ayarlar (kalın: ana ayar) | Tohum |
|---|---|---|---|
| Katman | WRN50 | `layer2`, `layer3`, `layer1+layer2`, **`layer2+layer3`** | 42 |
| Blok | DINOv2 | `block6`, `block9`, **`last`** (12. blok) | 42 |
| Coreset oranı | WRN50 | 0,01 · 0,05 · **0,1** · 1,0 (coreset yok) | 42 |
| Eğitim örneği sayısı | WRN50 ve DINOv2 | 5 · 10 · 50 · **tümü** | 42, 100, 2026 |

Ana ayar bir kez koşulur ve birden çok eksende kullanılır: kategori başına 28 koşu, toplam 420.
- **Tohum sayısı:** Katman, blok ve coreset eksenlerinde tohum yalnızca coreset'in ilk merkezini değiştirir; ana koşuların temiz testinde 15 kategori ortalaması tohumdan tohuma en fazla 0,001 değişiyor. Bu yüzden tek tohum yeterli. Örnek sayısı ekseninde ise tohum hangi eğitim görüntülerinin seçildiğini belirler; burada üç tohum kullanılır.
- **Katman ayrıntıları:** `layer3` kendi 14×14 ızgarasında kalır. `layer1+layer2`'de `layer1` (56×56) 2×2 ortalamayla 28×28'e indirilir; yoksa banka 4 kat büyürdü. DINOv2 ara bloklarına da son LayerNorm uygulanır.

**Ayar seçimi doğrulama kümesiyle: sentetik kusur.** Bir ayarı test sonucuna bakarak seçmek, testi seçime karıştırmak olur. Ama `val` kümesinde yalnızca kusursuz görüntü var ve AUROC hesaplanamıyor. Bu yüzden her val görüntüsünün bir de **sentetik kusurlu kopyası** üretilir (CutPaste tarzı, Li ve ark. 2021). Görüntüden kesilen, görüntünün %2–15'i büyüklüğündeki bir dikdörtgenin rengi biraz oynatılır (kanal başına kazanç 1 ± 0,1, kayma ± 0,1) ve aynı görüntüde başka bir yere yapıştırılır.
- **Ölçüt:** Kusursuz val ile sentetik kusurlu val arasındaki image AUROC; eşitlikte PRO. Sentetik küme her kategoride sabittir, yani bütün ayarlar aynı kümeyle karşılaştırılır.
- **Katman ve blok:** Val AUROC'u en yüksek ayar seçilir. Fark 0,005'ten küçükse val PRO'su yüksek olan seçilir.
- **Coreset:** Val AUROC'u en iyinin 0,005 yakınında olan **en küçük** oran seçilir; daha küçük banka daha hızlı ve daha az bellek ister.
- **Doğrulama:** Test sonuçları da yanında raporlanır. "Val'in seçtiği ayar testte de en iyi mi?" sorusu, sentetik val'in ne kadar güvenilir bir seçim aracı olduğunu gösterir.
''')
C(module_code('ablation.py'))
M('''
### 7.1 Tam koşu: 15 kategori × 28 ayar (`RUN_EXPERIMENTS`)
Her kategori için veri ve sentetik kusurlu val kümesi bir kez hazırlanır. Her (omurga, katman) için öznitelikler bir kez çıkarılır. Coreset oranı ve örnek sayısı aynı öznitelikler üzerinde değiştirilir; az örnekli bankalar eğitim özniteliklerinin bir alt kümesinden kurulur. Her koşuda:
1. Banka kurulur.
2. Eşik temiz val'den seçilir.
3. Sentetik val ölçütleri hesaplanır.
4. Temiz test metrikleri hesaplanır.

Sonuçlar `results/ablation/` altına yazılır: `metrics.csv`, `image_scores.csv` ve sentetik val ölçütleri için `val_selection.csv`. Bir koşu en son `val_selection.csv`'ye yazılır ve bu satır koşunun tamamlandığını gösterir; hücre yeniden çalıştırılırsa tamamlanan koşular atlanır. Yama skorları saklanmaz. Süre T4'te 1–1,5 saat.
''')
C(with_else(cell_code(rep(rep(S02[17], 'RUN_ABLATION = True', 'RUN_ABLATION = RUN_EXPERIMENTS'), '    from memory_bank import build_memory_bank\n    from scoring import score_patchcore\n', '')), SKIP_EXP))
M('''
### 7.2 Ablasyon özeti, val'e göre seçim ve şekil
Her eksen için 15 kategorinin ortalaması verilir; örnek sayısında önce tohumlar, sonra kategoriler ortalanır. `val_` ile başlayan sütunlar sentetik kusurlu val'den, diğerleri temiz testten. **seçim** sütunu, val kuralının seçtiği ayarı ve testte en iyi çıkan ayarı gösteriyor.

**Sonuçlar:**
- **WRN50 katmanı:** Ana ayar `layer2+layer3` hem val'in seçtiği hem de testte en iyi ayar (AUROC 0,989). `layer1+layer2` neredeyse aynı AUROC'u (0,988) verip PRO'yu artırıyor (0,934'e karşı 0,916): daha ince ızgara küçük kusurları daha iyi yerelleştiriyor. Tek başına `layer3` en zayıfı.
- **DINOv2 bloğu:** Ara bloklar son bloktan daha iyi (block9 0,984, block6 0,980, son blok 0,978). Son bloğun öznitelikleri daha soyut ve yerel ayrıntıyı daha az taşıyor olabilir.
- **Coreset oranı:** %1'lik banka bile neredeyse aynı sonucu veriyor (0,987'ye karşı 0,989) ve 10 kat küçük. Coreset'siz (%100) bankada AUROC ancak 0,001 artıyor, çıkarım süresi ise 4 kat uzuyor (180 ms'ye karşı 46 ms).
- **Eğitim örneği sayısı:** 5 kusursuz görüntüyle bile WRN50 0,918, DINOv2 0,938 veriyor. 5 ve 10 örnekte DINOv2 önde; 50 örnekte ve bütün eğitim kümesinde WRN50.
- **Sentetik val'in güvenilirliği:** Val seçimi üç eksenin yalnızca birinde (WRN50 katmanı) testteki en iyi ayarla örtüşüyor. Val AUROC'u neredeyse bütün ayarlarda ≈ 1; sentetik kusurlar gerçek kusurlardan kolay olduğu için ayarları ayırt edemiyor. Val ile test sonuçlarının sıra korelasyonu da düşük (kategori × ayar düzeyinde Spearman 0,14). Gerçek kusur içermeyen bir doğrulama kümesiyle ayar seçmek, bu projenin sınırlılıklarından biri.
''')
C(cell_code(rep(rep(S02[19], '# Sağlık kontrolü: ana ayarlar 3.2 / 3.3 carpet s42 sonuçlarıyla aynı olmalı', "# Sağlık kontrolü: ana ayarlar 5.3'teki WRN50 / DINOv2 carpet s42 sonuçlarıyla aynı olmalı"), '(3.2/3.3 ile uyumlu)', '(5.3 ile uyumlu)')))

# =====================================================================================  8
M('''
## 8. Başarısızlık analizi
Modelin nerede ve neden hata yaptığını iki tür hata üzerinden inceliyoruz:
- **Kaçırılan kusurlar (FN):** Kusurlu bir görüntünün skoru eşiğin altında kalıyor.
- **Yanlış alarmlar (FP):** Kusursuz bir görüntü, temiz hâliyle ya da zararsız bir değişim altında eşiği aşıyor.

Ana model PatchCore WRN50. Önce hataların hangi kategori ve kusur türlerinde yoğunlaştığına bakıyoruz (8.1–8.3). Sonra örnekleri ısı haritalarıyla gösteriyoruz (8.4). En kötü 5 örnek ve nedenleri 8.5'te.
''')
M('''
### 8.1 Eşik kararları
Her test görüntüsüne kendi koşusunun eşiği eklenir ve karar yeniden hesaplanır: skor > eşik ise alarm. Ayrıca skor / eşik oranı tutulur; bu oran 1'in altındaysa alarm yoktur, 1'den ne kadar uzaksa karar o kadar nettir. WRN50'nin temiz FPR'si burada da 0,113 çıkıyor, yani Tablo 1 ile tutarlı.
''')
C(cell_code(S04[30]))
M('''
### 8.2 Kaçırılan kusurlar (FN)
WRN50, temiz test, üç tohum: her (kategori, kusur türü) için kaçırma oranı. Ardından kaçırılan görüntülerde kusurun merkez kırpmada kesilip kesilmediğine bakılır (Bölüm 2'deki `kept_ratio`).

**Sonuç:**
- **En çok kaçırılan kusurlar:** capsule `scratch` (0,41), screw `thread_side` (0,39), pill `crack` (0,38) ve pill `color` (0,37). Bunlar ince, düşük kontrastlı ya da yalnızca renkle ayrılan kusurlar.
- **Kırpmanın payı:** 243 kaçırmanın (görüntü × tohum) 29'unda kusur kırpmada kısmen kesilmiş, 9'unda yarısından fazlası. Kusurlu görüntülerin genelinde kırpılma oranı %18, kaçırılanlarda %12. Yani kırpma birkaç kaçırmayı açıklıyor ama kaçırmaların asıl nedeni değil.
''')
C(cell_code(S04[32]))
M('''
### 8.3 Yanlış alarmlar (FP)
Kusursuz test görüntülerinde alarm oranı; iki PatchCore modeli, temiz ve değişimli test. Tablolar temiz FPR'si en yüksek 8 kategoriyi gösteriyor.

**Sonuç:** Temiz testte en çok yanlış alarm veren kategoriler WRN50'de carpet (0,44), wood (0,37) ve toothbrush (0,28); DINOv2'de toothbrush (0,61), grid (0,41) ve wood (0,39). Bu kategorilerde kusursuz görüntülerin kendi değişkenliği büyük, eşiği belirleyen val kümesi ise küçük (toothbrush'ta 6 görüntü). Az sayıda val görüntüsünden seçilen eşik, testteki kusursuz görüntülerin bir kısmının altında kalıyor.
''')
C(cell_code(S04[34]))
M('''
### 8.4 Örneklerin görselleştirilmesi
Görüntüler Bölüm 1'de indirilen MVTec kopyasından okunur. Isı haritaları yeniden hesaplanmaz: kayıtlı yama skorlarından Denklem (6) ile üretilir.
''')
C('''
plt.rcParams.update(ANALIZ_RC)   # Bölüm 6'daki analiz şekilleriyle aynı görünüm
print('MVTEC_ROOT =', MVTEC_ROOT)
''')
M('''
#### Görselleştirme fonksiyonu
Her örnek bir satırda gösterilir. Solda görüntü ve kusur maskesinin sınırı (yeşil), sağda ısı haritası ve skor / eşik oranı. Oran 1'in altındaysa model alarm vermemiştir. Bu hücre yalnızca fonksiyonları tanımlar.
''')
C(cell_code(S04[38]))
M('''
#### Şekil — Kaçırılan kusurlar (FN)
WRN50, temiz test, tohum 42. Dört satır:
1. **carpet `metal_contamination`:** Bu türün en düşük skor / eşik oranlı örneği (0,96). Haritada kusurun yerinde zayıf bir tepe var ama skor eşiğe ulaşmıyor; görüntünün köşesindeki doku farkı da benzer bir yanıt veriyor.
2. **carpet `hole`:** Karşılaştırma için doğru bir tespit. Skor eşiğin 2,6 katı ve haritanın tepesi tam deliğin üstünde.
3. **grid `glue`:** Kusur merkez kırpmada tamamen kesildiği için görüntüde görünmüyor; harita düz.
4. **capsule `scratch`:** İnce çizik. Haritanın tepesi çizikte değil, kapsülün siyah yarısında.
''')
C(cell_code(S04[40]))
M('''
#### Şekil — Yanlış alarmlar (FP)
WRN50, tohum 42, kusursuz görüntüler. İlk iki satır temiz testte alarm veren örnekler. Son iki satır, zararsız değişimle yanlış alarmı en çok artan kategorilerden.
1. **wood, temiz (1,12):** Isı, damar çizgilerinin sıklaştığı iki bölgede. Ahşabın doğal desen çeşitliliği, bankadaki örneklerin dışına düşebiliyor.
2. **carpet, temiz (1,19):** Isı tek bir yerde değil, bütün yüzeye dağılmış küçük tepelerde.
3. **capsule, ışık (1,85):** Isı kapsülde değil, parlaklaşan beyaz arka planda. Eğitimde bu kadar parlak bir arka plan görülmediği için muhtemelen arka plan yamalarının bankada yakın komşusu yok.
4. **zipper, bulanıklık (1,30):** Isı kumaşın geneline yayılmış. Bulanık kumaş yamaları, eğitimdeki keskin kumaş dokusuna uzak düşüyor.

Ortak nokta: değişimli yanlış alarmlarda ısı belirli bir yerde toplanmıyor, görüntünün geniş bir kısmına yayılıyor. Model bir kusur görmüyor; görüntünün genel görünümü eğitim dağılımının dışına çıkıyor.
''')
C(cell_code(S04[42]))

M('''
### 8.5 En kötü 5 örnek
PatchCore WRN50, temiz test, tohum 42. "En kötü" hatayı tanımlamak için her test görüntüsüne bir **hata payı** veriyoruz:
- kusurlu görüntüde eşik / skor,
- kusursuz görüntüde skor / eşik.

Hata payı 1'den büyükse karar yanlıştır. Değer büyüdükçe skor, eşiğin yanlış tarafında daha uzaktadır; yani model o hatayı daha "emin" yapmıştır. En büyük hata payına sahip 5 görüntü gösteriliyor. Bu tanım FN ve FP'yi aynı ölçekte sıralar.

Tabloda iki bilgi daha var: kusurun 224 merkez kırpmasından sonra görünen oranı (`kept_ratio`) ve ısı haritasının tepe noktasının kusur maskesine düşüp düşmediği (`tepe_maskede`).
''')
C('''
e42 = TW[(TW.corruption == 'clean') & (TW.seed == 42)].copy()
e42['hata_payi'] = np.where(e42.label == 1, e42.threshold / e42.image_score, e42.image_score / e42.threshold)
print(f'Yanlış karar: {int((e42.hata_payi > 1).sum())} / {len(e42)} test görüntüsü '
      f'({int(((e42.hata_payi > 1) & (e42.label == 1)).sum())} FN, {int(((e42.hata_payi > 1) & (e42.label == 0)).sum())} FP)')

worst5 = (e42[e42.hata_payi > 1].sort_values('hata_payi', ascending=False).head(5)
          .merge(crop, on='image_path', how='left').reset_index(drop=True))
tepe = []
for r in worst5.itertuples():
    img, mask, amap = get_case('PatchCore WRN50', r.category, r.corruption, int(r.seed), r.image_path)
    yy, xx = np.unravel_index(int(amap.argmax()), amap.shape)
    tepe.append(bool(mask[yy, xx] > 0) if mask.max() > 0 else 'kusur kırpmada yok')
worst5['tepe_maskede'] = tepe
worst5['hata'] = np.where(worst5.label == 1, 'FN (kaçırma)', 'FP (yanlış alarm)')
worst5['skor_esik'] = worst5.image_score / worst5.threshold
display(worst5[['category', 'defect_type', 'image_path', 'hata', 'skor_esik', 'hata_payi', 'kept_ratio', 'tepe_maskede']].round(3))
worst5.to_csv(f'{TAB}/en_kotu_5_wrn50.csv', index=False)

show_cases([to_case(r, 'PatchCore WRN50') for r in worst5.itertuples()],
           'En kötü 5 örnek (PatchCore WRN50, temiz test, tohum 42)', 'fig_failure_worst5.png')
''')
M('''
**Nedenler** (yukarıdaki tablo ve şekle göre; skor / eşik oranı 1'in altında olduğu için beşi de kaçırma):

| # | Örnek | Skor / eşik | Neden |
|---|---|---|---|
| 1 | grid / `glue` / 008 | 0,76 | Kusur 224 merkez kırpmasında **tamamen kesiliyor** (`kept_ratio` = 0); model kusuru hiç görmüyor. Hata modelin değil ön işlemenin. |
| 2 | capsule / `scratch` / 005 | 0,77 | İnce, düşük kontrastlı çizik; üstelik kapsülün üzerindeki "500" yazısına değiyor. 28×28 ızgarada bir yama ~8 piksel tutuyor ve 3×3 yerel ortalama ince izi komşu normal yamalarla karıştırıyor. Haritanın tepesi çizikte değil, kapsülün siyah yarısında. capsule `scratch` en çok kaçırılan kusur türü (3 tohumda kaçırma oranı 0,41). |
| 3 | pill / `color` / 000 | 0,78 | Kusur biçim ya da doku değil, küçük bir renkli nokta. Normal hapların yüzeyinde de kırmızı benekler olduğu için bu nokta bankadaki benek yamalarına yakın düşüyor; haritanın tepesi kusurda değil. |
| 4 | tile / `gray_stroke` / 012 | 0,80 | Kusurun %91'i kırpmada kesiliyor (`kept_ratio` = 0,09); görünen parça alt kenarda küçük bir şerit. Kalan parça, karo deseninin normal değişkenliği içinde kalıyor. Büyük ölçüde ön işleme kaynaklı. |
| 5 | zipper / `fabric_interior` / 007 | 0,80 | Dişlerin yanındaki kumaşta küçük bir doku bozukluğu. Kumaş dokusu normal görüntülerde de değişken olduğu için kusurlu yamaların bankada yakın komşuları var. Haritada kumaşa yayılmış zayıf tepeler var, en yükseği kusurda değil. |

- **Ortak örüntü:** En kötü 5 hatanın hepsi kaçırma (FN) ve 2'si kırpmadan kaynaklanıyor. Diğer üçünde kusur küçük ve düşük kontrastlı; ısı haritasının tepesi kusurun üstünde değil. En kötü yanlış alarm (carpet / good / 014, skor / eşik 1,19) 12. sırada; yanlış alarm örnekleri 8.4'teki şekilde.
- **Olası iyileştirmeler:** Kırpma yerine bütün görüntüyü yeniden boyutlandırmak; ince kusurlar için daha ince bir yama ızgarası (`layer1+layer2`, ablasyonda PRO'yu artırdı); renk kusurları için renk istatistiği eklemek.
''')
M('''
### 8.6 Üretilen dosyalar
Notebook'un ürettiği bütün şekiller (`figures/`) ve tablolar (`results/tables/`) listelenir.
''')
C(cell_code(S04[44]) + '\nplt.rcParams.update(_RC_ESKI)')

# =====================================================================================  9
M('''
## 9. Birim testleri
Her modül için küçük ve hızlı testler. Her test ya elle hesaplanabilen bir sonucu ya da sağlanması gereken bir özelliği sınar (ör. "şiddet 0'da görüntü değişmez"). İlk hücre bütün modülleri tek seferde sınar ve sonucu bir tabloda (✔ / ✘ / atlandı) gösterir; bir test kalırsa hücre hata verir.

| Modül | Sınanan |
|---|---|
| `corruptions` | boyut, tür ve [0,1] aralığı korunuyor; şiddet 0'da değişiklik yok; şiddetle monoton artış; ışıkta tam çarpım; döndürmede maske hizası ve alanı; bulanıklıkta sabit görüntü sabit kalıyor |
| `interface` | `run_config` doğrulaması; boyut kontrolleri; CSV ekleme/okuma ve npz kaydı (geçici klasörde) |
| `memory_bank` | coreset boyutu doğru; banka satırları gerçek yamalar; aynı tohumla aynı seçim; ayrık kümelerin her birinden merkez seçiliyor; k-center'ın örtme yarıçapı rastgele seçimden küçük |
| `scoring` | elle hesaplanan küçük k-NN örneği; parçalara bölme, batch ve sıra değişince sonuç aynı; görüntü skoru = en büyük yama skoru; sahte anomalinin yeri bulunuyor |
| `metrics` | elle hesaplanan AUROC/FPR/TPR/PRO; sıralamayı koruyan dönüşüm metrikleri değiştirmiyor; PRO sınırları; eşik ve hatalı girdiler |
| `features` | iki omurganın çıkış boyutları (28×28×1536, 16×16×384), float32 ve deterministik çıktı |
| `mvtec_data` | resmi sayılar; val ayrımı (yalnızca kusursuz, eğitimle kesişmiyor, deterministik); veri seti çıktısının biçimi |

Ardından modül başına daha ayrıntılı testler geliyor: sahte verilerle uçtan uca zincir, kaba kuvvet hesaplarla karşılaştırma ve sentetik veride otokodlayıcının öğrenip öğrenmediği.
''')
C(cell_code(rep(rep(S03[15], '# 2.5 Birim testleri: tüm src modülleri, tek hücrede\n', '# Birim testleri: tüm modüller, tek hücrede\n'),
                "'iki omurga README’deki boyutları veriyor;", "'iki omurga beklenen boyutları veriyor;")))
M('''
### Arayüz: sahte veriyle uçtan uca zincir ve sonuç dosyası biçimi
Rastgele özniteliklerle bütün zincir (öznitelik → banka → skor → harita → metrik → dosya) çalıştırılır. Bankanın ve skorun yerine bilerek basit sürümler kullanılır; amaç modüllerin birbirine doğru bağlandığını ve sonuç dosyalarının biçimini sınamak. Yazma geçici bir klasöre yapılır.
''')
C(cell_code(rep(rep(S00[26], "# [İ] yerine geçici: rastgele coreset (gerçeği 2.2'de k-center greedy olacak)", "# Bilerek basit tutuldu: rastgele coreset (gerçeği Bölüm 4.2'de k-center greedy)"), "# [A] yerine geçici: en yakın komşu uzaklığı, max havuzlama, büyütme (gerçeği 2.3'te)", "# Bilerek basit tutuldu: en yakın komşu uzaklığı, max havuzlama, büyütme (gerçeği Bölüm 4.3'te)")))
M('''
### `scoring` testleri
Sonucu elle hesaplanabilen küçük bir örnek, kaba kuvvetle hesaplanan uzaklıklarla karşılaştırma, sahte bir anomalinin haritada doğru yerde çıkması ve Gauss yumuşatmanın davranışı.
''')
C(cell_code(S03[4]))
M('''
### `metrics` testleri
AUROC, FPR, TPR ve PRO elle hesaplanan değerlerle karşılaştırılır. PRO eğrisi ayrıca her eşik için ayrı hesaplayan yavaş bir kaba kuvvet sürümüyle de karşılaştırılır.
''')
C(cell_code(S03[10]))
M('''
### `baseline` (otokodlayıcı) testleri
Katman boyutları, aynı tohumla aynı sonuç ve küçük bir sentetik veri setinde modelin gerçekten öğrenip yapay kusuru doğru yerde bulması.
''')
C(cell_code(S02[4]))
M('''
### `ablation` testleri
Ablasyonun öznitelik çıkarıcısında katman boyutları ve ana ayarda `extract_features` ile birebir aynı çıktı, sentetik kusur üretimi, az örnekli eğitim seçimi ve koşu listesi.
''')
C(cell_code(rep(S02[15], 'xn = ablation._abl_normalize(x01)', 'xn = _abl_normalize(x01)')))

# =====================================================================================  10
M('''
## 10. Demo
Demo, projenin iki sorusunu tek bir görüntü üzerinde gösterir. Seçilen görüntü üç yöntemle skorlanır: PatchCore WRN50, PatchCore DINOv2 ve otokodlayıcı. Her yöntem için ısı haritası, skor / eşik oranı ve "kusurlu / kusursuz" kararı gösterilir. Karar, görüntünün gerçek etiketiyle karşılaştırılır.

- **Hipotez 1:** Aynı görüntüde iki omurganın kararı yan yana görülür. Doku ve nesne kategorilerinden birer örnek seçilerek iki omurganın nerede ayrıştığı gösterilebilir.
- **Hipotez 2:** Görüntüye zararsız bir değişim (ışık, döndürme ya da bulanıklık) uygulanabilir. Bu durumda değişimli görüntü temiz görüntünün altında gösterilir. Yanda da şiddet 0'dan 3'e çıktıkça skor / eşik oranının nasıl değiştiği çizilir. Eşik her zaman temiz val'den seçilmiş sabit eşiktir; oran 1'i geçtiği anda model alarm verir.

**Modeller tam koşulardakiyle aynı.** Banka `train` görüntülerinden tohum 42 ve %10 coreset ile kurulur. Eşik, temiz val skorlarının %99 yüzdeliğidir. Otokodlayıcı da aynı tohumla, aynı adım sayısıyla eğitilir. Bu yüzden sonuç tablosundaki **kayıtlı** sütunu, aynı görüntünün tam koşudaki (Bölüm 5.3, tohum 42) skor / eşik oranını verir. Canlı sonuçla kayıtlı sonucun örtüşmesi, demonun raporlanan modelin kendisi olduğunu gösterir; GPU hesabındaki küçük farklar dışında iki değer aynıdır. Kayıt yalnızca temiz test ve şiddet 2 için vardır.

**Süre:** Bir kategorinin modelleri ilk çağrıda kurulur ve bellekte tutulur. T4'te bu kategori başına yaklaşık 2 dakika sürer (iki banka ve otokodlayıcı eğitimi; tile'da 103 sn, screw'da 134 sn). Aynı kategorideki sonraki çağrılar birkaç saniye sürer. Sunumdan önce kullanılacak kategoriler için `demo_hazirla('kategori')` bir kez çağrılabilir. GPU yoksa banka %1 coreset ile kurulur (ablasyonda AUROC 0,987'ye karşı 0,989), otokodlayıcı atlanır; bu durumda kayıtlı sonuçla küçük farklar beklenir.

Bu hücre yalnızca fonksiyonları tanımlar.
''')
C(r'''
DEMO_SEED = 42                                     # tam koşulardaki ilk tohum: canlı sonuç kayıtlıyla karşılaştırılabilir
DEMO_CORESET = 0.1 if DEVICE == 'cuda' else 0.01   # k-center greedy CPU'da yavaş; %1 coreset ablasyonda neredeyse aynı sonucu veriyor
DEMO_AE = DEVICE == 'cuda'                         # otokodlayıcı eğitimi (2.000 adım) CPU'da çok uzun sürer
DEMO_MODELS = [('PatchCore WRN50', 'wideresnet50', 'layer2+layer3'),
               ('PatchCore DINOv2', 'dinov2_vits14', 'last')]
DEMO_SHORT = {'PatchCore WRN50': 'WRN50', 'PatchCore DINOv2': 'DINOv2', 'Otokodlayıcı': 'Otokodlayıcı'}
DEMO_SAVED_DIR = {'PatchCore WRN50': 'patchcore_wrn50', 'PatchCore DINOv2': 'patchcore_dinov2', 'Otokodlayıcı': ''}
_DEMO = {'backbones': {}, 'cats': {}, 'saved': {}, 'metrics': None}
_DEMO_MEAN = torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1)
_DEMO_STD = torch.tensor(IMAGENET_STD).view(1, 3, 1, 1)


def _demo_backbone(bb):
    if bb not in _DEMO['backbones']:
        _DEMO['backbones'][bb] = load_backbone(bb, DEVICE)
    return _DEMO['backbones'][bb]


def demo_hazirla(cat):
    """Bir kategorinin üç modelini kurar ve bellekte tutar. Adımlar tam koşulardakiyle aynı:
    banka train'den (tohum 42), eşik temiz val skorlarının %99 yüzdeliği (Denklem 7)."""
    if cat in _DEMO['cats']:
        return _DEMO['cats'][cat]
    t0 = time.time()
    models = {}
    sets = {sp: MVTecDataset(MVTEC_ROOT, cat, sp, index_df=INDEX) for sp in ('train', 'val')}
    for name, bb, ly in DEMO_MODELS:
        net = _demo_backbone(bb)
        tr = collect_split_feats(net, sets['train'], bb, ly)['feats']
        va = collect_split_feats(net, sets['val'], bb, ly)['feats']
        seed_everything(DEMO_SEED)
        bank = build_memory_bank(tr, DEMO_CORESET, DEMO_SEED, DEVICE)
        _, _, v = score_patchcore(va, bank)
        models[name] = dict(kind='patchcore', bb=bb, ly=ly, bank=bank, thr=select_threshold(v))
        del tr, va
    if DEMO_AE:
        tr, va = load_split(cat, 'train'), load_split(cat, 'val')
        seed_everything(DEMO_SEED)
        ae, _ = train_autoencoder(tr['images'], va['images'], n_steps=AE_STEPS, seed=DEMO_SEED, device=DEVICE)
        _, v = score_autoencoder(ae, va['images'])
        models['Otokodlayıcı'] = dict(kind='ae', net=ae, thr=select_threshold(v))
    _DEMO['cats'][cat] = models
    if DEVICE == 'cuda':
        torch.cuda.empty_cache()
    print(f"{cat}: modeller kuruldu ({time.time() - t0:.0f} sn) | banka WRN50 {len(models['PatchCore WRN50']['bank'])}, "
          f"DINOv2 {len(models['PatchCore DINOv2']['bank'])} yama | coreset {DEMO_CORESET}"
          + ('' if DEMO_AE else ' | otokodlayıcı atlandı (GPU yok)'))
    return models


@torch.no_grad()
def _demo_score(m, x01):
    """x01: (1,3,224,224), [0,1] aralığında -> (ısı haritası (224,224), görüntü skoru)."""
    if m['kind'] == 'patchcore':
        f = extract_features(_demo_backbone(m['bb']), (x01 - _DEMO_MEAN) / _DEMO_STD, m['bb'], m['ly'])
        _, maps, img = score_patchcore(f, m['bank'])
    else:
        maps, img = score_autoencoder(m['net'], x01)
    return maps[0].numpy(), float(img[0])


def _demo_saved_ratio(name, path, corr, sev):
    """Aynı görüntünün tam koşudaki (tohum 42) skor / eşik oranı; kayıt yalnızca temiz ve şiddet 2 için var."""
    if corr != 'clean' and sev != DEFAULT_SEVERITY:
        return np.nan
    if name not in _DEMO['saved']:
        d = os.path.join(RES, DEMO_SAVED_DIR[name])
        s = pd.read_csv(os.path.join(d, 'image_scores.csv'))
        m = pd.read_csv(os.path.join(d, 'metrics.csv'))
        s = s[(s.seed == DEMO_SEED) & (s.subset == 'test')]
        thr = m[(m.seed == DEMO_SEED) & (m.corruption == 'clean')][['category', 'threshold']]
        s = s.merge(thr, on='category')
        _DEMO['saved'][name] = (s.image_score / s.threshold).set_axis(pd.MultiIndex.from_arrays([s.image_path, s.corruption]))
    return float(_DEMO['saved'][name].get((path, corr), np.nan))


def _demo_category_summary(cat, corr):
    """Kategorinin tam koşu sonuçları (3 tohum ortalaması): örneği genel tabloya bağlar."""
    if _DEMO['metrics'] is None:
        _DEMO['metrics'] = pd.concat([pd.read_csv(os.path.join(RES, d, 'metrics.csv')).assign(model=n)
                                      for n, d in DEMO_SAVED_DIR.items()])
    m = _DEMO['metrics']
    m = m[m.category == cat].groupby(['model', 'corruption'])[['image_auroc', 'fpr_at_thr']].mean()
    parts = []
    for name in DEMO_SAVED_DIR:
        txt = f"{DEMO_SHORT[name]} AUROC {m.loc[(name, 'clean'), 'image_auroc']:.3f}, FPR temiz {m.loc[(name, 'clean'), 'fpr_at_thr']:.2f}"
        if corr != 'clean':
            txt += f" → {CORR_TR[corr].lower()} {m.loc[(name, corr), 'fpr_at_thr']:.2f}"
        parts.append(txt)
    kind = 'doku' if category_type(cat) == 'texture' else 'nesne'
    return f"{cat} ({kind}) kategorisinde tam koşular (3 tohum, şiddet 2): " + ' | '.join(parts)


def _demo_verdict(alarm, label):
    if label == 1:
        return ('doğru: kusur yakalandı', True) if alarm else ('KAÇIRMA', False)
    return ('YANLIŞ ALARM', False) if alarm else ('doğru: alarm yok', True)


def demo(path, degisim='clean', siddet=DEFAULT_SEVERITY):
    """Tek görüntüde üç yöntemin ısı haritası, skor / eşik oranı ve kararı.
    path    : MVTec içindeki göreli yol, ör. 'screw/test/good/032.png'; kategori adı verilirse rastgele bir test görüntüsü seçilir
    degisim : 'clean', 'brightness', 'rotation' ya da 'blur' (zararsız değişim, Bölüm 2)
    siddet  : değişimin şiddeti, 1-3 (ana deneylerde 2)"""
    t0 = time.time()
    if path in CATEGORIES:
        path = INDEX[(INDEX.category == path) & (INDEX.subset == 'test')].sample(1).image_path.iloc[0]
    assert degisim in CORRUPTIONS, f'degisim şunlardan biri olmalı: {CORRUPTIONS}'
    assert degisim == 'clean' or siddet in (1, 2, 3), 'siddet 1, 2 ya da 3 olmalı'
    rows = INDEX[INDEX.image_path == path]
    assert len(rows) == 1, f'{path} MVTec indeksinde yok (biçim: kategori/test/kusur_türü/000.png)'
    row = rows.iloc[0]
    cat, label = row.category, int(row.label)
    if row.subset != 'test':
        print(f'UYARI: bu görüntü test değil, {row.subset} kümesinde'
              + (' ve bankanın içinde; skoru ~0 çıkar.' if row.subset == 'train' else '; eşik bu kümeden seçildi.'))
    models = demo_hazirla(cat)
    names = list(models)

    ds = MVTecDataset(MVTEC_ROOT, cat, row.subset, normalize=False, index_df=INDEX)
    item = ds[int(np.flatnonzero(ds.df.image_path.values == path)[0])]
    conds = [('clean', 0)] + ([] if degisim == 'clean' else [(degisim, siddet)])
    sweep = [] if degisim == 'clean' else [0, 1, 2, 3]
    out = {}
    for corr, sev in sorted(set(conds) | {(degisim, s) for s in sweep if s > 0}, key=lambda t: t[1]):
        x, mk = apply_corruption(item['image'], item['mask'], corr, sev)
        res = {n: _demo_score(models[n], x[None]) for n in names}
        out[(corr, sev)] = (x, mk, res)

    # ---- şekil ----------------------------------------------------------------------------
    ncol = 1 + len(names)
    fig = plt.figure(figsize=(2.9 * ncol + (4.0 if sweep else 0), 3.15 * len(conds) + 0.5))
    gs = fig.add_gridspec(len(conds), ncol + bool(sweep), width_ratios=[1] * ncol + ([1.45] if sweep else []))
    table = []
    for r, (corr, sev) in enumerate(conds):
        x, mk, res = out[(corr, sev)]
        img = x.permute(1, 2, 0).numpy()
        ax = fig.add_subplot(gs[r, 0])
        ax.imshow(img)
        if mk.max() > 0:
            ax.contour(mk[0].numpy(), levels=[0.5], colors='lime', linewidths=1.2)
        ax.set_title(CORR_TR[corr] + (f' (şiddet {sev})' if sev else ''), fontsize=9)
        ax.axis('off')
        for c, n in enumerate(names, start=1):
            amap, score = res[n]
            thr = models[n]['thr']
            alarm = score > thr                                  # Denklem (7): skor eşiği aşarsa kusurlu
            verdict, ok = _demo_verdict(alarm, label)
            ax = fig.add_subplot(gs[r, c])
            ax.imshow(img)
            ax.imshow(amap, cmap='jet', alpha=0.5, vmin=0.5 * thr, vmax=1.5 * thr)
            ax.set_title(f"{DEMO_SHORT[n]} · skor/eşik {score / thr:.2f}\n{verdict}",
                         fontsize=8.5, color='tab:green' if ok else 'tab:red')
            ax.axis('off')
            table.append({'model': n, 'koşul': CORR_TR[corr] + (f' ({sev})' if sev else ''), 'skor': round(score, 4),
                          'eşik': round(thr, 4), 'skor/eşik': round(score / thr, 3), 'karar': 'kusurlu' if alarm else 'kusursuz',
                          'sonuç': verdict, 'kayıtlı skor/eşik': round(_demo_saved_ratio(n, path, corr, sev), 3)})
    if sweep:
        ax = fig.add_subplot(gs[:, -1])
        for n in names:
            ax.plot(sweep, [out[(degisim if s else 'clean', s)][2][n][1] / models[n]['thr'] for s in sweep],
                    'o-', label=DEMO_SHORT[n])
        ax.axhline(1, color='k', ls='--', lw=1)
        top = max(1.6, ax.get_ylim()[1])
        ax.axhspan(1, top, color='tab:red' if label == 0 else 'tab:green', alpha=0.08)
        ax.set_ylim(0, top)
        ax.text(0, top - 0.03, 'eşiğin üstü: ' + ('yanlış alarm' if label == 0 else 'kusur yakalanır'),
                ha='left', va='top', fontsize=8)
        fmt = {'brightness': '×{:g}', 'rotation': '{:g}°', 'blur': 'σ {:g}'}[degisim]
        ax.set_xticks(sweep, [f'{s}\n' + (fmt.format(SEVERITY_PARAMS[degisim][s]) if s else 'temiz') for s in sweep])
        ax.set_xlabel('şiddet'); ax.set_ylabel('skor / eşik')
        ax.set_title(f'{CORR_TR[degisim]} şiddeti arttıkça', fontsize=9)
        ax.grid(alpha=0.3); ax.legend(fontsize=8)
    kind = 'doku' if category_type(cat) == 'texture' else 'nesne'
    fig.suptitle(f"{path} · {kind} · " + (f"kusurlu ({row.defect_type}, yeşil çizgi kusur sınırı)" if label else 'kusursuz'),
                 fontsize=10)
    fig.tight_layout()
    fname = f"fig_demo_{path.replace('/test/', '_').replace('/', '_').replace('.png', '')}_{degisim}.png"
    fig.savefig(os.path.join(FIG, fname), bbox_inches='tight')
    plt.show()
    display(pd.DataFrame(table).set_index(['model', 'koşul']))
    print(_demo_category_summary(cat, degisim))
    print(f'({time.time() - t0:.0f} sn) -> {fname}')
''')
M('''
**Demo.** Kullanım: `demo('kategori/test/kusur_türü/000.png', degisim, siddet)`, ya da yalnızca kategori adıyla `demo('screw')` (rastgele bir test görüntüsü). Aşağıdaki dört örnek iki kategoriden seçildi (her kategoride modeller bir kez kurulur):

| Çağrı | Görüntü | Gösterdiği |
|---|---|---|
| `demo('tile/test/oil/009.png')` | dokuda kusurlu | İki PatchCore modeli de yağ lekesini yakalıyor (skor / eşik: WRN50 1,38, DINOv2 2,09), otokodlayıcı kaçırıyor (0,55). İki PatchCore haritasının tepesi de lekenin üstünde; otokodlayıcının haritasında leke seçilmiyor. Tablo 1'deki yöntem farkının tek bir görüntüdeki karşılığı. |
| `demo('tile/test/good/014.png', 'rotation')` | dokuda kusursuz, döndürülmüş | Temizde iki omurga da alarm vermiyor (0,76 ve 0,77). 5°'lik döndürmede DINOv2 yanlış alarm veriyor (1,69), WRN50 vermiyor (0,81); DINOv2'nin döndürmeye duyarlılığı (Tablo 2: +0,45). DINOv2 haritasının tepesi görüntünün sol alt kenarında, yani muhtemelen döndürmenin kenarda doldurduğu bölgede. Şiddet taramasında etki açıyla düzenli artmıyor: oran 2°'de eşiğin hemen üstünde, 10°'de yeniden altında. |
| `demo('screw/test/thread_side/017.png')` | nesnede kusurlu | WRN50 vida dişindeki kusuru yakalıyor (1,30) ve haritasının tepesi kusurun üstünde. DINOv2 (0,78) ve otokodlayıcı (0,64) kaçırıyor, haritalarında belirgin bir tepe yok. Nesnede WRN50'nin üstünlüğü (Hipotez 1, 6.3). Olası açıklama: küçük kusur DINOv2'nin daha kaba 16×16 ızgarasında tek bir yamanın küçük bir parçasına düşüyor. |
| `demo('screw/test/good/032.png', 'blur')` | nesnede kusursuz, bulanık | Temizde alarm yok. Bulanıklıkta WRN50 yanlış alarm veriyor (1,56), ısı vida dişlerinde toplanıyor; DINOv2 vermiyor (0,80). Şiddet taramasında WRN50'nin oranı şiddetle düzenli artıyor ve en yüksek şiddette eşiğin yaklaşık iki katına çıkıyor; DINOv2'ninki 0,7–0,8 arasında kalıyor. Otokodlayıcının oranı ise düşüyor (Tablo 2'deki −0,07 ile tutarlı). Hipotez 2: zararsız değişim sabit eşiği geçersiz kılıyor, etkisi omurgaya göre değişiyor. |

Isı haritalarının renk ölçeği her modelin kendi eşiğine göre ayarlıdır (eşiğin 0,5 katından 1,5 katına). Şekiller `figures/` klasörüne de kaydedilir.
''')
C(r'''
demo('tile/test/oil/009.png')                    # doku, kusurlu: PatchCore yakalıyor, otokodlayıcı kaçırıyor
demo('tile/test/good/014.png', 'rotation')       # doku, kusursuz: döndürmede DINOv2 yanlış alarm veriyor
demo('screw/test/thread_side/017.png')           # nesne, kusurlu: WRN50 yakalıyor, DINOv2 kaçırıyor
demo('screw/test/good/032.png', 'blur')          # nesne, kusursuz: bulanıklıkta WRN50 yanlış alarm veriyor
''')

# -------------------------------------------------------------------------------------  yaz
nb = new_notebook(cells=cells)
nb.metadata = {
    'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'},
    'language_info': {'name': 'python'},
    'accelerator': 'GPU',
    'colab': {'provenance': [], 'gpuType': 'T4'},
}
nbformat.validate(nb)
out = os.path.join(NB, 'BIL458_Proje.ipynb')
nbformat.write(nb, out)
print('Yazıldı:', out, '|', len(cells), 'hücre,', sum(c.cell_type == 'code' for c in cells), 'kod')
