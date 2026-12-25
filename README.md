# Saha Asistanı

Bakım teknisyeni makinenin QR kodunu okutur, sorununu Türkçe sorar ve kaynağı görünen kısa
bir kontrol listesi alır. İşe yarayan adıma dokununca kayıt oluşur, aynı sorun tekrar
sorulunca bu kayıt da kaynak olarak çıkar.

Şu an soru sorulabiliyor, kaynaklı kontrol listesi ve işaretli kılavuz sayfası görülebiliyor.
İşe yarayan adım tek dokunuşla kaydediliyor ve aynı arıza tekrar sorulunca usta kaydı olarak
çıkıyor. Kayıtla kılavuz arasındaki çelişki henüz denetlenmiyor, QR kod henüz yok, cevaplar gerçek modelle henüz ölçülmedi.
Kararlar, kurallar ve yapım sırası [CLAUDE.md](CLAUDE.md) dosyasında.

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

Ekransız deneme modelleri aynı sorularla karşılaştırır, gerçek Gemini API çağrısı yapar.
`backend` klasöründe:

```bash
.venv/bin/python trial.py gemini-3.5-flash-lite gemini-helium
```

## Belge

Carver, Inc. kılavuzu telifli olduğu için repoda yok. [NIST sayfasından](https://www.nist.gov/document/carver-c-and-mini-c-press-io-manual-152025rev-9)
indirip `belgeler/carver-12-25-ton.pdf` adıyla kaydet. Dosya yoksa kılavuzu okuyan testler
atlanır, sunucu ve ekransız deneme çalışmaz.
