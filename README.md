# Saha Asistanı

Bakım teknisyeni makinenin QR kodunu okutur, sorununu Türkçe sorar ve kaynağı görünen kısa
bir kontrol listesi alır. İşe yarayan adıma dokununca kayıt oluşur, aynı sorun tekrar
sorulunca bu kayıt da kaynak olarak çıkar.

Şu an ekransız deneme aşamasında: kılavuz okunuyor, kaynağı olmayan adımlar eleniyor.
Kararlar, kurallar ve yapım sırası [CLAUDE.md](CLAUDE.md) dosyasında.

## Çalıştırma

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
```

Ekransız deneme gerçek Gemini API çağrısı yapar. [Google AI Studio](https://aistudio.google.com/apikey)'dan
alınan anahtarı `backend/.env` dosyasına `GEMINI_API_KEY=...` olarak yaz, sonra:

```bash
.venv/bin/python trial.py gemini-3.5-flash-lite gemini-helium
```

## Belge

Carver, Inc. kılavuzu telifli olduğu için repoda yok. [NIST sayfasından](https://www.nist.gov/document/carver-c-and-mini-c-press-io-manual-152025rev-9)
indirip `belgeler/carver-12-25-ton.pdf` adıyla kaydet. Dosya yoksa kılavuzu okuyan test atlanır,
ekransız deneme çalışmaz.
