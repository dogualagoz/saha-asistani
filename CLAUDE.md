# Saha Asistanı

Fabrikadaki bakım teknisyeni makinenin QR kodunu okutur, sorununu Türkçe sorar ve
kaynağı görünen kısa bir kontrol listesi alır. İşe yarayan adıma dokununca kayıt oluşur,
aynı sorun tekrar sorulunca bu kayıt da kaynak olarak çıkar.

İlk hedef kauçuk parça üreten bir fabrika. Demo önce bakım müdürüne, sonra yatırımcıya,
yüz yüze ve gerçek telefonla gösterilecek.

## Değişmeyecek kurallar

1. Her bilginin kaynağı görünür: kılavuz sayfası, usta kaydı veya "genel bilgi".
2. Kaynak yoksa sistem "bulamadım" der, en yakın sayfayı gösterir ve soruyu ustaya
   sorulacaklara ekler. Model kendi bilgisinden adım yazmaz.
3. Kaynağı olmayan adımı kod eler. Bu iş modele bırakılmaz.
4. "Genel bilgi" yalnızca önceden yazılmış, bir insanın onayladığı güvenlik kartlarıdır.
5. Güvenlik adımı her zaman en başta gelir. Sırayı kod belirler.
6. Kayıt tek dokunuşla biter, yarım kayıt da kabul edilir, not isteğe bağlıdır.
7. Gerçek fabrika verisi yok. Örnek kayıtlar ekranda "örnek veri" diye işaretlenir.

## Usta kaydı

- Onay beklemeden kaynak olur, gücü yazılır: "bu preste 1 kez işe yaradı".
- Güce puan verilmez. Gücü kaç kez işe yaradığı ve belgelerin ne dediği belirler:
  uyumlu, belgede yok, çelişiyor.
- Belgeyle çelişirse ikisi kaynaklarıyla yan yana görünür.
- Güvenlik adımıyla çelişen kayıt çözüm olarak sunulmaz, uyarı olarak işaretlenir.
- Güvenlik adımını değiştiremez ve önüne geçemez.
- Yarım kayıt çözüm değildir, yalnızca "bu arıza daha önce de yaşandı" bilgisidir.
- Çelişki uyarısı kayıttan sonra çıkar, kaydı durdurmaz.

## Demo akışı

1. QR okutulur, presin sayfası açılır.
2. "Basınç yavaş düşüyor" sorulur.
3. Liste gelir: önce güvenlik, sonra kontroller. Kaynağa dokununca orijinal sayfa açılır.
4. İşe yarayan adıma dokunulur, kayıt biter. "Geri al" vardır.
5. İkinci telefondan aynı sorun sorulur, usta kaydı güvenlikten hemen sonra çıkar.
6. "Başka bir şey yaptım" ile kılavuza aykırı bir kayıt girilir, uyarı görünür.
7. "Plaka ısınmıyor" sorulur, sistem "bulamadım" der.

İlk demoda yok: kalıp ayarı, ses kaydı saklama, çevrimdışı kullanım, giriş, belge yükleme.
Şimdilik kapsam dışı: PLC, ERP, arıza tahmini, kullanıcı rolleri.

## Belge

`belgeler/carver-12-25-ton.pdf`: Carver 12 ve 25 tonluk hidrolik pres kılavuzu
([kaynak](https://www.nist.gov/document/carver-c-and-mini-c-press-io-manual-152025rev-9)).
Telifli olduğu için repoda yok, elle indirilir.
Basılı sayfa numarası PDF sayfasıyla aynı. Elle pompalanan, ısıtmasız laboratuvar presi.
Motorlu ve ısıtmalı bir pres kılavuzu bulunursa bunun yerine geçecek.

Kılavuz İngilizce. Türkçe adımın yanında orijinal cümle de gösterilir.

## Teknoloji

- Ön yüz: Vue 3, telefon tarayıcısında açılır.
- Arka uç: FastAPI. Vue'nun hazır dosyalarını da o sunar, tek uygulama yayınlanır.
- Kayıtlar: PostgreSQL.
- Model: Claude API, kaynak gösterme (citations) açık. Citations, yapılandırılmış çıktıyla
  (`output_config.format`) birlikte çalışmaz, bu yüzden cevap satır satır okunur.
- Belge arama sistemi yok, kılavuzun tamamı modele verilir.

**Açık karar:** hangi model. Opus maliyeti yüzünden istenmiyor. Model adı kodda sabit değil,
ayardan gelir.

## Yapım sırası ve commit planı

Her satır bir commit. İş ilerledikçe işaretlenir, plan değişirse burada değişir.

**1. Kararlar ve temel**
- [x] `docs: ürün kararları, kurallar ve commit planı`
- [x] `feat(backend): kılavuzu sayfa numaralarıyla oku`
- [ ] `feat(backend): kaynağı olmayan adımları ele`

**2. Ekransız deneme**
- [ ] `feat(backend): modelleri aynı sorularla karşılaştıran deneme`
- [ ] `fix(backend): deneme sonucuna göre istemi düzelt` (gerekirse)
- [ ] `docs: model kararı ve ölçüm sonuçları`

**3. Soru ve kontrol listesi ekranı**
- [ ] `feat(api): soru uç noktası`
- [ ] `feat(web): makine sayfası ve soru alanı`
- [ ] `feat(web): kaynaklı kontrol listesi`
- [ ] `feat(web): kaynağa dokununca orijinal kılavuz sayfası`

**4. Kayıt, tekrar sorma, çelişki uyarısı**
- [ ] `feat(api): kayıtları PostgreSQL'de sakla`
- [ ] `feat(web): tek dokunuşla kayıt ve geri al`
- [ ] `feat(backend): usta kaydını kaynak olarak göster`
- [ ] `feat(backend): kayıt ile kılavuz arasındaki çelişkiyi bul`
- [ ] `feat(web): çelişki uyarısı`
- [ ] `feat: cevapsız soruyu ustaya sorulacaklara ekle`

**5. QR ve prova**
- [ ] `feat(web): makine QR kodu`
- [ ] `build: tek uygulama olarak yayınla`
- [ ] `fix: provada çıkan sorunlar`, ardından `v0.1.0` etiketi

Commit kuralları:

- Conventional Commits, açıklama Türkçe ve kısa. Her commit tek iş yapar.
- Testler geçmeden commit atılmaz, test kendi özelliğiyle aynı commit'te gelir.
- Her commit'ten sonra push edilir, iş biriktirilmez.
- Kılavuz PDF'i, `.env` ve API anahtarı commit edilmez.

## Çalışma biçimi

- Küçük adımlarla ilerle, her adımın sonunda çalışan bir şey göster.
- Ekran metni Türkçe, koddaki adlar İngilizce.
- API anahtarı koda veya dosyaya yazılmaz, ortamdan okunur.

## Komutlar

`backend` klasöründe:

- Kurulum: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- Testler: `.venv/bin/python -m pytest -q`
- Ekransız deneme (gerçek API çağrısı, ücretli):
  `.venv/bin/python trial.py claude-haiku-5-5 claude-sonnet-5-6`
