# Demo videosu: çekim senaryosu

Şartname canlı demo ya da kısa bir demo videosu istiyor; çalışmayan demoya puan kesiliyor. Bu video sunumda canlı demonun yedeği. Sınıfta internet ya da Colab sorun çıkarırsa video oynatılır.

- **Süre:** ~2 dakika
- **Seslendirme:** tek kişi yeterli. İkiniz konuşacaksanız 3. sahneden sonra söz değiştirin.
- **Ekran:** Colab, notebook'un Bölüm 10'u

---

## Çekimden önce (videoda görünmeyecek)

1. `teslim/BIL458_Proje_AhmedFarukEr_IremDuman_hazir_veri.ipynb` dosyasını Colab'da açın (Runtime → T4 GPU).
2. **Runtime → Run all** ile notebook'u çalıştırın. Yaklaşık 35 dk sürer, bitmesini bekleyin. Demo bölümüne kadar bütün tanımlar ve veri hazır olur. tile ve screw modelleri de bellekte kalır; videodaki çağrılar birkaç saniyede biter.
3. Notebook'un **en altına yeni bir kod hücresi** ekleyin. Videoda tek tek çalıştırmak için bunun gibi dört hücre hazırlayın:
   ```python
   demo('tile/test/oil/009.png')
   ```
   ```python
   demo('tile/test/good/014.png', 'rotation')
   ```
   ```python
   demo('screw/test/thread_side/017.png')
   ```
   ```python
   demo('screw/test/good/032.png', 'blur')
   ```
4. Tarayıcı yakınlaştırmasını %110–125'e çıkarın, Colab'ın sol panelini kapatın. Bu şekilde ısı haritaları ve başlıklar okunur.
5. Ekran kaydı için Windows'ta **Win + Alt + R** (Xbox Game Bar) yeterli. Kayıt yalnızca tarayıcı penceresini alır. Mikrofonu açmayı unutmayın.

---

## Sahneler

### 1. Giriş (0:00–0:15)
**Ekran:** Bölüm 10'un başlığı ve açıklaması.

> "Bu demoda projemizin iki sorusunu tek görüntü üzerinde gösteriyoruz. Her görüntü üç yöntemle skorlanıyor: WideResNet-50 ve DINOv2 omurgalı PatchCore, bir de temel çizgi olarak otokodlayıcı. Modeller tam deneylerdeki modellerin aynısı: aynı tohum, aynı coreset, eşik aynı şekilde temiz doğrulama kümesinden seçiliyor."

### 2. Dokuda kusur: yöntem farkı (0:15–0:40)
**Ekran:** 1. hücreyi çalıştırın (`tile/test/oil/009`). Şekli ve altındaki tabloyu gösterin.

> "İlk örnek karo dokusunda bir yağ lekesi. Yeşil çizgi kusurun sınırı. İki PatchCore modeli de lekeyi yakalıyor: skorları eşiğin 1,38 ve 2,09 katı, ısı haritalarının tepesi lekenin üstünde. Otokodlayıcı ise eşiğin altında kalıyor ve kusuru kaçırıyor. Bu, genel sonuçlarımızdaki farkın tek örnekteki karşılığı: PatchCore ortalama 0,98–0,99 AUROC verirken otokodlayıcı 0,82'de kalıyor."

### 3. Döndürme: DINOv2'nin zaafı (0:40–1:05)
**Ekran:** 2. hücreyi çalıştırın (`tile/test/good/014`, `rotation`). Önce iki satırı, sonra sağdaki grafiği gösterin.

> "Şimdi kusursuz bir karo. Üst satırda temiz görüntü: üç model de alarm vermiyor. Alt satırda aynı görüntüyü 5 derece döndürüyoruz. Bu kusur değil, ürünün banda hafif açılı gelmesi. WideResNet doğru karar veriyor, ama DINOv2'nin skoru eşiğin 1,69 katına çıkıyor ve yanlış alarm veriyor. Sağdaki grafik, değişimin şiddeti arttıkça skor/eşik oranını gösteriyor; kesikli çizginin üstü alarm. Bu, genel tablomuzdaki sonuçla tutarlı: DINOv2'nin döndürmedeki yanlış alarm artışı 0,45."

### 4. Nesnede kusur: Hipotez 1 (1:05–1:25)
**Ekran:** 3. hücreyi çalıştırın (`screw/test/thread_side/017`).

> "Üçüncü örnek bir nesne: vida dişinde küçük bir kusur. WideResNet kusuru yakalıyor, ısı tam kusurun üstünde. DINOv2 ve otokodlayıcı kaçırıyor. Hipotez 1'de bunu gördük: dokuda iki omurga başa baş, ama nesnelerde WideResNet anlamlı olarak daha iyi."

### 5. Bulanıklık: Hipotez 2 (1:25–1:50)
**Ekran:** 4. hücreyi çalıştırın (`screw/test/good/032`, `blur`). Sağdaki grafiğe odaklanın.

> "Son örnek kusursuz bir vida, hafif bulanıklaştırılmış: kameranın odağının biraz kaçması gibi. Bu sefer tersi oluyor: WideResNet yanlış alarm veriyor, DINOv2 vermiyor. Grafikte WideResNet'in oranı bulanıklık arttıkça düzenli olarak yükseliyor, en yüksek şiddette eşiğin iki katına çıkıyor. Hipotez 2'nin özü bu: model görüntüleri hâlâ iyi sıralasa bile temiz veride seçilen sabit eşik, zararsız bir değişimde geçersiz kalabiliyor. Hangi omurganın dayanıklı olduğu da değişimin türüne bağlı."

### 6. Kapanış (1:50–2:05)
**Ekran:** Son tablodaki "kayıtlı skor/eşik" sütununu gösterin.

> "Tablodaki son sütun, aynı görüntünün tam deneydeki sonucu. Canlı sonuçla birebir aynı; yani demo, raporladığımız modelin kendisi."

---

## Sorulara yedek örnekler

Hoca başka bir örnek isterse hazır cevaplar. Değerler tam koşudaki skor/eşik oranları, tohum 42.

| Çağrı | Beklenen |
|---|---|
| `demo('capsule/test/good/013.png', 'brightness')` | Işıkta WRN50 yanlış alarm (1,56), DINOv2 vermiyor (0,82). Bu kategorinin modelleri ilk çağrıda kurulur, ~2 dk sürer. |
| `demo('tile')` ya da `demo('screw')` | Bu kategoriden rastgele bir test görüntüsü. Modeller hazır olduğu için birkaç saniye sürer, ama sonuç önceden bilinmez. |
