# Saha Asistanı

Bakım teknisyeni makinenin QR kodunu okutur ve sorununu Türkçe sorar. Sistem nedeni adım adım,
kaynağını göstererek buldurur. İşe yarayan adıma dokununca kayıt oluşur, aynı sorun tekrar
sorulunca bu kayıt da kaynak olarak çıkar.

- **Belge yükleme:** PDF kılavuz yüklenir, içindeki arızalar, nedenleri ve çözümleri listeye
  çevrilir. Bir insan onaylayınca kullanılır.
- **Usta anlatımı:** Kılavuzu olmayan makinede usta arızayı kendi sözleriyle anlatır, liste ondan çıkar.
- **Adım adım teşhis:** Sorular kolaydan zora sorulur, her birinin kaynağı görünür. Bakılmayan neden
  elenmiş sayılmaz.
- **Çelişki uyarısı:** Ustanın sözü kılavuzla karşılaştırılır, çelişirse ikisi yan yana gösterilir.
- **Bulamadım:** Kaynak yoksa tahmin yürütülmez, soru ustaya sorulacaklar listesine düşer.
- **Özet:** Tekrar eden arızalar ve ne kadar sürdükleri.

Şimdilik kendi bilgisayarında çalışıyor, internette yayında değil. Kararlar, kurallar, model ölçümleri ve yapım sırası [CLAUDE.md](CLAUDE.md) dosyasında.

## Çalıştırma

PostgreSQL gerekir. macOS'ta Homebrew ile kuruluysa bir kez:

```bash
brew services start postgresql@17
createdb saha_asistani
createdb saha_asistani_test
```

Başka bir sunucu için `DATABASE_URL` ve `TEST_DATABASE_URL` ortam değişkenlerini tanımla.

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
```

`backend/.env` dosyasına iki satır yaz. Anahtar [Google AI Studio](https://aistudio.google.com/apikey)'dan
alınır, şifreyi sen belirlersin, telefon ilk açılışta onu sorar:

```
GEMINI_API_KEY=...
APP_PASSWORD=...
```

`web` klasöründe bir kez `npm install` çalıştır. Sonra repo kökünde:

```bash
./calistir.sh
```

Komut uygulamanın ve QR etiketinin adresini yazar. Aynı Wi-Fi'daki telefonlar da bağlanabilir, macOS
ilk seferde Python'un gelen bağlantıları kabul etmesi için izin sorabilir. QR kodu sayfayı hangi
adresten açtıysan onu taşır: etiketi `localhost`'tan değil, komutun yazdığı adresten bas. Bilgisayar
başka bir ağa geçince adres değişir ve eski etiket çalışmaz.

Kod yazarken iki sunucuyu ayrı açmak daha rahattır, değişiklikler hemen görünür. `backend` klasöründe
`.venv/bin/uvicorn assistant.main:app --reload`, `web` klasöründe `npm run dev`, sonra
`http://localhost:5173/m/pres-3`.

Ekransız denemeler gerçek Gemini API çağrısı yapar. İlki modelleri aynı sorularla karşılaştırır,
ikincisi usta kaydı ile kılavuz karşılaştırmasını, üçüncüsü belgeden arıza çıkarmayı ve çeviri
denetimini dener. `backend` klasöründe:

```bash
.venv/bin/python trial.py gemini-3.5-flash-lite gemini-helium
.venv/bin/python trial_review.py gemini-3.5-flash-lite
.venv/bin/python trial_map.py gemini-3.5-flash-lite
```

## Belge

Carver, Inc. kılavuzu telifli olduğu için repoda yok. [NIST sayfasından](https://www.nist.gov/document/carver-c-and-mini-c-press-io-manual-152025rev-9)
indirip `belgeler/carver-12-25-ton.pdf` adıyla kaydet, açılışta Pres 3'e örnek belge olarak eklenir.
Dosya yoksa kılavuzu okuyan testler atlanır, ekransız denemeler çalışmaz. Başka kılavuzlar
uygulamadaki Belgeler ekranından yüklenir.
