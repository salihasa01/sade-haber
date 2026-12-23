# Sade Haber: kurulum

Haberleri GitHub her yarım saatte bir toplar ve size ait bir internet adresinde yayınlar. Sunucu ve ücret yoktur.

## 1. Depoyu açın
1. GitHub'da **New repository**: ad `sade-haber`, **Public**, **Add a README file** işaretli, **Create repository**. (Ücretsiz hesapta Pages yalnızca Public depoda çalışır.)
2. Depoda **Settings > Pages > Source** alanını **GitHub Actions** yapın.
3. Zip dosyasını bilgisayarda bir klasöre çıkarın. Depoda **Add file > Upload files** deyin, klasörün **içindekileri** (`.github` dahil) sürükleyip bırakın, **Commit changes**.
   `.github` yüklenmezse: **Add file > Create new file**, ad olarak `.github/workflows/yayinla.yml` yazın ve dosyanın içeriğini yapıştırın.
4. **Actions** sekmesinde iş yeşil olunca adresiniz hazırdır: `https://KULLANICI-ADINIZ.github.io/sade-haber/`

## 2. Cihazlara kurun
- **Windows:** Adresi Edge'de açın, menüden **Uygulamalar > Bu siteyi uygulama olarak yükle**.
- **Android telefon:** Telefonda `https://KULLANICI-ADINIZ.github.io/sade-haber/sade-haber.apk` adresini açıp kurun. Android "bilinmeyen kaynak" izni ister.
- **Android TV:** Play Store'dan **Downloader** (AFTVnews) uygulamasını kurun, aynı `.apk` adresini yazın. Kurulunca ana ekranda Sade Haber görünür ve kumandayla kullanılır.

## 3. Değiştirmek isterseniz
`toplayici/kaynaklar.json` dosyasını GitHub'da kalem simgesiyle düzenleyin; bütün cihazlar birkaç dakikada güncellenir.
- `kaynaklar`: RSS adresi ekleyin veya silin. `karma: true`, farklı konuları karıştıran kaynaklar içindir; haber kelimelere göre doğru başlığa taşınır.
- `basliklar`: yeni başlık ekleyin (örneğin `{"id": "savunma", "ad": "Savunma"}`) ve ona en az bir kaynak bağlayın.
- `engelli_kelimeler`: başlığında geçerse haber elenir. `futbol*` kelimenin ekli hâllerini de yakalar.

## Bilmeniz gerekenler
- Hangi kaynağın çalıştığı **Actions > son iş > Haberleri topla** adımında `TAMAM` / `HATA` olarak yazar. Bir kaynak bozulursa diğerleri çalışmaya devam eder.
- GitHub yoğunken yarım saatlik güncelleme gecikebilir.
- Adresi bilen herkes sayfayı açabilir; arama motorlarına kapalıdır. Sayfada yalnızca başlık, kısa özet ve kaynağa bağlantı bulunur. Kişisel ayarlarınız cihazınızda kalır.
- `android` klasörünü değiştirirseniz yeni APK üretilir; kurmadan önce eskisini kaldırın.
