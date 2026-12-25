# Saha Asistanı

Bakım teknisyeni makinenin QR kodunu okutur, sorununu Türkçe sorar ve kaynağı görünen kısa
bir kontrol listesi alır. İşe yarayan adıma dokununca kayıt oluşur, aynı sorun tekrar
sorulunca bu kayıt da kaynak olarak çıkar.

Şu an soru sorulabiliyor, kaynaklı kontrol listesi ve işaretli kılavuz sayfası görülebiliyor.
İşe yarayan adım tek dokunuşla kaydediliyor ve aynı arıza tekrar sorulunca usta kaydı olarak
çıkıyor. Ustanın kendi yazdığı adım kılavuzla karşılaştırılıyor, çelişki varsa ikisi yan yana
gösteriliyor. Cevabı bulunamayan sorular ustaya sorulacaklar listesine düşüyor. Henüz yayında
değil. Kararlar, kurallar, model ölçümleri ve yapım sırası [CLAUDE.md](CLAUDE.md) dosyasında.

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

[Google AI Studio](https://aistudio.google.com/apikey)'dan alınan anahtarı `backend/.env` dosyasına
`GEMINI_API_KEY=...` olarak yaz, sonra sunucuyu aç:

```bash
.venv/bin/uvicorn assistant.main:app --reload
```

Başka bir terminalde ekranı aç ve `http://localhost:5173/m/pres-3` adresine git:

```bash
cd web
npm install
npm run dev
```

Makineye yapıştırılacak QR etiketi `/m/pres-3/qr` adresinde. Kod, sayfayı hangi adresten açtıysan
onu taşır. Aynı Wi-Fi'daki bir telefonla denemek için ekranı `npm run dev -- --host` ile aç ve
etiketi `localhost` yerine terminalde yazan `Network` adresinden aç.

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
