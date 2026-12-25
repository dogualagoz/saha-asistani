# Saha Asistanı

Bakım teknisyeni makinenin QR kodunu okutur, sorununu Türkçe sorar ve kaynağı görünen kısa
bir kontrol listesi alır. İşe yarayan adıma dokununca kayıt oluşur, aynı sorun tekrar
sorulunca bu kayıt da kaynak olarak çıkar.

Şu an soru sorulabiliyor, kaynaklı kontrol listesi ve işaretli kılavuz sayfası görülebiliyor.
İşe yarayan adım tek dokunuşla kaydediliyor ve aynı arıza tekrar sorulunca usta kaydı olarak
çıkıyor. Ustanın kendi yazdığı adım kılavuzla karşılaştırılıyor, çelişki varsa ikisi yan yana
gösteriliyor. Cevabı bulunamayan sorular ustaya sorulacaklar listesine düşüyor. Şimdilik kendi
bilgisayarında çalışıyor, internette yayında değil. Kararlar, kurallar, model ölçümleri ve yapım sırası [CLAUDE.md](CLAUDE.md) dosyasında.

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
ikincisi usta kaydı ile kılavuz karşılaştırmasını dener. `backend` klasöründe:

```bash
.venv/bin/python trial.py gemini-3.5-flash-lite gemini-helium
.venv/bin/python trial_review.py gemini-3.5-flash-lite
```

## Belge

Carver, Inc. kılavuzu telifli olduğu için repoda yok. [NIST sayfasından](https://www.nist.gov/document/carver-c-and-mini-c-press-io-manual-152025rev-9)
indirip `belgeler/carver-12-25-ton.pdf` adıyla kaydet. Dosya yoksa kılavuzu okuyan testler
atlanır, sunucu ve ekransız deneme çalışmaz.
