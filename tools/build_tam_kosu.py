"""Tam koşu sürümü: builder çıktısından (notebooks/BIL458_Proje.ipynb) RUN_EXPERIMENTS = True olan bir kopya üretir.

Kullanım: python tools/build_merged.py .  &&  python tools/build_tam_kosu.py .
Çıktı:    notebooks/BIL458_Proje_tam_kosu.ipynb (çıktısız)
Kod yalnızca tek satırda (bayrak) değişir; diğer değişiklikler markdown'dadır.
"""
import json, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
SRC = os.path.join(ROOT, 'notebooks', 'BIL458_Proje.ipynb')
DST = os.path.join(ROOT, 'notebooks', 'BIL458_Proje_tam_kosu.ipynb')

nb = json.load(open(SRC, encoding='utf8'))
cells = nb['cells']


def rep(i, old, new):
    s = ''.join(cells[i]['source'])
    assert s.count(old) == 1, (i, old[:70])
    s = s.replace(old, new)
    cells[i]['source'] = s.splitlines(keepends=True)


# 1) Kapak: en üstte açık bir not
rep(0, "> Teslimden önce:",
    "> **Bu sürüm bütün deneyleri baştan koşar** (`RUN_EXPERIMENTS = True`; T4 GPU'da yaklaşık 5 saat). "
    "Kayıtlı sonuçlarla (`results.zip`) 20–30 dakikada çalıştırmak için Bölüm 0'daki ilk kod hücresinde "
    "`RUN_EXPERIMENTS = False` yapın. Metindeki sayılar kayıtlı koşudan alınmıştır; yeniden koşuda GPU hesaplarının "
    "deterministik olmaması yüzünden üçüncü ondalıkta küçük farklar görülebilir.\n>\n> Teslimden önce:")

# 2) Proje özeti: çalıştırma modları tablosunda varsayılan yer değiştirir
rep(1, "| `RUN_EXPERIMENTS = False` (varsayılan) |", "| `RUN_EXPERIMENTS = False` (seçenek) |")
rep(1, "| `RUN_EXPERIMENTS = True` |", "| `RUN_EXPERIMENTS = True` (bu sürümde varsayılan) |")

# 3) Bayrak (tek kod değişikliği)
rep(3, "RUN_EXPERIMENTS = False                  # True: bütün deneyleri baştan koşar (T4 GPU'da ~5 saat)",
       "RUN_EXPERIMENTS = True                   # bütün deneyleri baştan koşar (T4 GPU'da ~5 saat); False: kayıtlı sonuçlar (results.zip), ~20–30 dk")

# 4) "Kayıtlı sonuçlar" başlığı altındaki açıklama
rep(4, "### Kayıtlı sonuçlar\n",
    "### Kayıtlı sonuçlar\n**Bu sürümde `RUN_EXPERIMENTS = True`:** deneyler Bölüm 5 ve 7'de baştan koşulur, "
    "aşağıdaki hücre hiçbir şey indirmez. Aşağıda anlatılan yol bayrak `False` yapıldığında kullanılır.\n\n")
rep(4, "Bu yüzden varsayılan modda (`RUN_EXPERIMENTS = False`)", "Bu yüzden `RUN_EXPERIMENTS = False` modunda")

for c in cells:   # çıktısız teslim kopyası
    if c['cell_type'] == 'code':
        c['outputs'] = []
        c['execution_count'] = None
json.dump(nb, open(DST, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print('Yazıldı:', DST)
