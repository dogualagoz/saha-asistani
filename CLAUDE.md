# Saha Asistanı

Fabrikadaki bakım teknisyeni makinenin QR kodunu okutur ve sorununu Türkçe sorar. Sistem nedeni
adım adım, kaynağını göstererek buldurur. İşe yarayan adıma dokununca kayıt oluşur, aynı sorun
tekrar sorulunca bu kayıt da kaynak olarak çıkar.

İlk hedef kauçuk parça üreten bir fabrika. Demo önce bakım müdürüne, sonra yatırımcıya,
yüz yüze ve gerçek telefonla gösterilecek.

## Değişmeyecek kurallar

1. Her bilginin kaynağı görünür: kılavuz sayfası, usta kaydı veya "genel bilgi".
2. Kaynak yoksa sistem "bulamadım" der, en yakın sayfayı gösterir ve soruyu ustaya
   sorulacaklara ekler. Model kendi bilgisinden adım yazmaz.
3. Kaynağı olmayan adımı kod eler. Modelin verdiği alıntı söylediği sayfada harfi harfine
   geçmiyorsa kaynak sayılmaz. Bu iş modele bırakılmaz.
4. "Genel bilgi" yalnızca önceden yazılmış, bir insanın onayladığı güvenlik kartlarıdır.
5. Güvenlik adımı her zaman en başta gelir. Sırayı kod belirler. Kontrollerde de önce sökmeden
   yapılanlar, en son parça değişimi gelir.
6. Kayıt tek dokunuşla biter, yarım kayıt da kabul edilir, not isteğe bağlıdır.
7. Gerçek fabrika verisi yok. Örnek kayıtlar ekranda "örnek veri" diye işaretlenir.

## Arıza haritası

- Harita, bir makinenin arızaları, nedenleri, her nedeni sınayan soru ve çözümüdür. Yüklenen PDF'ten
  veya ustanın anlatımından bir kez çıkarılır, sonra her soruda yeniden kullanılır.
- Bir insan onaylamadan kullanılmaz. Onaylı harita yoksa cevap doğrudan kılavuzdan gelir.
- Kaynak kuralı aynıdır: alıntısı sayfada veya ustanın sözünde harfi harfine geçmeyen neden,
  alıntısında olmayan sayı haritaya girmez.
- Nedeni gidermek yerine yeniden yaratan çözümü ("valf açık" → "valfi aç") kod eler. Model bunu bir
  denemede yazdı ve onaylarken gözden kaçtı. Bu yüzden onay kartında kılavuzun kendi cümlesi de
  Türkçesinin yanında durur.
- Usta anlatımının çözümü eksikse ekranda sorulur. Onaylanınca kılavuzla karşılaştırılır.
- Belgesi olmayan makine yalnızca usta anlatımıyla çalışabilir.

## Adım adım teşhis

- Sırayı model değil kod tutar: önce "belki arıza değildir" sınırı, sonra sökmeden bakılanlar, sonra
  sökülenler. Aynı kolaylıkta ustanınki öne gelir, kılavuzla çelişen en sona kalır.
- Sınır soru olarak yazılmaz, düz cümledir, düğmeleri "Sınırın içinde" ve "Sınırı aşıyor"dur. Model
  soruyu bazen "aşmıyor mu?" diye kuruyordu, evet ile hayır karışıyordu.
- Cevaplar Evet, Hayır, Bakamıyorum. Bakılmayan neden elenmiş sayılmaz, sonda "Bunlara bakılmadı"
  diye gösterilir.
- Belirti iki arızaya uyuyorsa tahmin edilmez, "Hangisi?" diye sorulur.
- Denenmiş, üstte işe yaradığı gösterilen, güvenliğe aykırı, karşılaştırılmamış veya çözümü boş neden
  sorulmaz. Kılavuzla uyumlu usta nedeni varsa kılavuzdaki aynı neden ikinci kez sorulmaz.
- Çelişen çözüm bulunan neden olarak çıkınca da kırmızı kalır, kılavuzun sözü yanında durur.
- Bütün nedenler elenirse "Kılavuzda başka ne var?" ile kılavuzun tamamı okunur.
- Kayıttan sonra süre tek dokunuşla sorulur, isteğe bağlıdır. `/m/<makine>/ozet` son 30 günün
  tekrar eden arızalarını ve sürelerini gösterir. Süre onarım süresidir, duruş süresi diye yazılmaz.
  Kılavuzla çelişen, güvenliğe aykırı veya karşılaştırılmamış kayıt orada "Son çözüm" olmaz.

## Usta kaydı

- Onay beklemeden kaynak olur, gücü yazılır: "bu preste 1 kez işe yaradı".
- Güce puan verilmez. Gücü kaç kez işe yaradığı ve belgelerin ne dediği belirler:
  uyumlu, belgede yok, çelişiyor.
- Belgeyle çelişirse ikisi kaynaklarıyla yan yana görünür, çelişmeyen kayıtlardan sonra gelir.
- Güvenlik adımıyla çelişen kayıt çözüm olarak sunulmaz, uyarı olarak işaretlenir.
- Güvenlik adımını değiştiremez ve önüne geçemez.
- Yarım kayıt çözüm değildir, yalnızca "bu arıza daha önce de yaşandı" bilgisidir.
- Çelişki uyarısı kayıttan sonra çıkar, kaydı durdurmaz.
- Cevapsız sorular `/m/<makine>/sorular` adresinde bekler. Çözümü yazılınca listeden düşer, yarım
  veya güvenliğe aykırı kayıt yetmez. Yalnızca aynı metinli sorular birleştirilir.
- Yalnızca ustanın kendi yazdığı adım karşılaştırılır, listeden seçilen adım kılavuzdan gelir.
- Karşılaştırılamamış kayıt çözüm olarak sunulmaz, uyarı olarak görünür ve arıza yeniden
  sorulunca arka planda tekrar denenir.
- Modelin çelişki iddiası da kılavuzda harfi harfine geçen bir alıntıya dayanmak zorundadır.

## Sohbet

- Açılış da sohbettir: asistan kodda yazılı bir mesajla karşılar, altında baktığı yerler etiket olarak
  durur, örnek sorular kullanıcının balonu gibi sağdadır ve dokununca gönderilir. Tablo konmaz.
- Ekran bir sohbettir, ama cevap serbest metin değildir: güvenlik kartı, kaynaklı adımlar ve
  "İşe yaradı" düğmesi aynen durur. Model sohbet cümlesi yazmaz.
- Devam sorusu önceki mesajlara bakılarak anlaşılır ("o nerede?"). Konuşma kaynak sayılmaz.
- "Hiçbiri işe yaramadı" denince denenen adımlar ve kayıtlar yeniden önerilmez, bunu kod eler.
- Arıza dışındaki sorular da cevaplanır ("Yağ nasıl eklenir?"). Kaynak kuralı aynıdır. Güvenlik
  kartı yalnızca okunup geçilecek tek bir bilgide ("kaç ton basar?") gösterilmez.
- Anlatılan işin bir adımı doğrulanamadıysa cevap "bir adımı yazmadım" uyarısıyla çıkar.
- Tabloda modellerin değerleri yan yanaysa sayı yazılmaz, tablo açtırılır. Model bir kez başka
  presin ağırlığını seçti, alıntı gerçek olduğu için denetim bunu yakalayamıyor.
- Selam ve teşekkür ustaya sorulacaklara eklenmez.
- Sohbet sekme kapanana kadar telefonda durur.

## Demo akışı

Hazırlık: Belgeler ekranında kılavuzun arızaları çıkarılır, her biri kılavuzun cümlesiyle
karşılaştırılıp onaylanır.

1. QR okutulur, presin sayfası açılır.
2. Sohbete "Basınç düşüyor" yazılır, sistem "Hangisi?" diye sorar, "yavaş" seçilir.
3. Önce güvenlik kartı, sonra sorular gelir. Kaynağa dokununca orijinal sayfa açılır.
4. Neden bulunur, "İşe yaradı"ya dokunulur, süre seçilir. "Geri al" vardır.
5. İkinci telefondan aynı sorun sorulur, usta kaydı güvenlikten hemen sonra çıkar.
6. "Başka bir şey yaptım" ile kılavuza aykırı bir kayıt girilir, uyarı görünür.
7. "Plaka ısınmıyor" sorulur, sistem "bulamadım" der.
8. Kılavuzu olmayan makinede (`/m/capak-1`) usta bir arıza anlatır, sohbet onu hemen sorar.
9. Müdüre özet ekranı gösterilir.

İlk demoda yok: kalıp ayarı, ses kaydı saklama, çevrimdışı kullanım, kullanıcı hesabı. Girişte
yalnızca ortak bir şifre var, telefon onu bir ay hatırlar.
Şimdilik kapsam dışı: PLC, ERP, arıza tahmini, kullanıcı rolleri.

## Belge

`belgeler/carver-12-25-ton.pdf`: Carver 12 ve 25 tonluk hidrolik pres kılavuzu
([kaynak](https://www.nist.gov/document/carver-c-and-mini-c-press-io-manual-152025rev-9)).
Telifli olduğu için repoda yok, elle indirilir.
Basılı sayfa numarası PDF sayfasıyla aynı. Elle pompalanan, ısıtmasız laboratuvar presi.
Motorlu ve ısıtmalı bir pres kılavuzu bulunursa bunun yerine geçecek.

Kılavuz İngilizce. Türkçe adımın yanında orijinal cümle de gösterilir.

Dosya bu yerdeyse açılışta Pres 3'e örnek belge olarak eklenir. Silinirse sunucu yeniden
başlayınca geri gelir. Diğer belgeler Belgeler ekranından yüklenir ve veritabanında durur: yazısı
seçilebilen PDF, en çok 25 MB, makine başına toplam 400.000 karakter.

## Teknoloji

- Ön yüz: Vue 3, telefon tarayıcısında açılır.
- Görünüm: soru kutusu altta duran sohbet, beyaz zemin, siyah ana düğme, ince çerçeveli ve başlıklı
  kutular. Metin telefonun kendi yazı tipiyle, teknik bilgi (kaynak, sayfa, süre, model) tek aralıklı
  yazıyla yazılır, dışarıdan yazı tipi indirilmez. Renk yalnızca anlam taşır: yeşil işe yarayan ve
  onaylanan, sarı güvenlik ve bekleyen, kırmızı çelişki ve tehlike. Kılavuzla çelişen kaydın düğmesi
  yeşil olmaz. Düğmeler eldivenle basılacak boyda (en az 48 px). Renkler ve ortak parçalar
  `web/src/style.css` içinde.
- Arka uç: FastAPI. Vue'nun hazır dosyalarını da o sunar, tek uygulama yayınlanır.
- Şifre: `backend/.env` içindeki `APP_PASSWORD`. Tanımlı değilse sunucu soru, kayıt ve kılavuz
  sayfası vermez. Şifre değişince açık oturumlar kapanır.
- Kayıtlar: PostgreSQL. Adres `DATABASE_URL`, yoksa yerel `saha_asistani`. Testler ayrı bir
  veritabanı kullanır (`TEST_DATABASE_URL`, yoksa `saha_asistani_test`) ve tablolarını siler.
- Veritabanı yoksa API testleri atlanır. Commit'ten önce atlanan test olmadığına bak.
- Model: Gemini API (`google-genai`, Interactions API). Model her adım için sayfa ve birebir
  alıntı verir, `backend/assistant/answer.py` alıntıyı sayfa metninde arar.
- İstekler `store=False` ile gider, konuşma Google'da saklanmaz.
- Ücretsiz katmanda Google içeriği ürünlerini geliştirmek için kullanır. Gerçek fabrika verisi
  yalnızca ücretli katmanla gönderilir.
- Yöntem: hazır model + RAG. Fine-tuning, yüzlerce onaylı kayıt birikince düşünülür. Sıfırdan
  model eğitilmez. Açık model, gerçek fabrika verisinden önce aynı sorularla denenir.
- Kılavuz tek isteğe sığdığı için tamamı verilir. Makinenin son 50 çözümünün arıza cümleleri
  veritabanından çekilip aynı isteğe eklenir. Model yalnızca aynı arızayı anlatanların
  numarasını seçer, ekrandaki metin veritabanından gelir. Soruyla aynı kelimelerle yazılmış
  kayıtları kod eşleştirir ve modele göstermez, çünkü model onları görünce diğerlerini atlıyor.
- Arıza haritada varsa mesaj tek istektir: `conversation.py` arızayı eşleştirir, soruları kod sorar.
  Cümle haritadakiyle aynıysa ("Hangisi?" seçenekleri gibi) ve başka sözle yazılmış bir kayıt
  kalmadıysa hiç istek yapılmaz. Google yanıt vermezse de aynı cümleli arıza açılır.
  Yoksa iki istektir. `conversation.py` kılavuzsuz küçük bir istekle mesajın türünü ve tek başına
  anlaşılan hâlini çıkarır (1-6 sn). Sonra arızayı `answer.py`, diğer soruları `info.py` kılavuzdan
  cevaplar. Tek istemde birleştirmek denendi: 18. sayfadaki deneme 12'de 11'den 1'e düştü. Arıza
  istemine yeni kural eklemeden önce bu ölçüm tekrarlanır.
- Türkçe metni `proofread.py` alıntıyla karşılaştırır: sayıyı ve ters anlamı ("aç" ile "kapat",
  "sık" ile "gevşet") kod, geri kalanını ikinci bir istek denetler.
  Alıntının gerçek olması Türkçesinin doğru olduğunu göstermez: model bir kez "close the press"
  yerine "presi kapat" yazdı. Canlı cevapta istek 8 saniyede bitmezse yalnızca kodun denetimi yapılır.
- Yanlış çevrilen parça adı `answer.py` içindeki `TERMS`'e eklenir ("packing" bir kez "paketleme"
  çıktı, doğrusu "salmastra"). Arıza istemi ölçülmüş hâliyle kaldığı için bu liste orada kullanılmaz.
- Denetime neden, soru ve çözüm birlikte verilir. Ayrı ayrı verince doğru olanı bozuyordu.
- İşe yaradığı üstte gösterilen adım, kontrol listesinde tekrarlanmaz.
- Kayıtları küçük bir dil modeliyle eşleştirmek denendi, tek başına yetmedi. Kendi yazdığımız 35
  Türkçe arıza cümlesinde en yakın cümle, MiniLM'de %69, e5-small'da %51 oranında aynı arızaydı.
  "Isınmıyor" ile "çok ısınıyor" karışıyor. Kayıt 50'yi geçince ön eleme için yeniden bakılır.

**Model kararı (25 Aralık 2026):** `gemini-3.5-flash-lite`, düşünme düzeyi `medium`. Claude API
kullanılmayacak. Beş soruluk ekransız denemede, ücretsiz katmanda ölçüldü:

| | flash-lite, `low` | flash-lite, `medium` | helium, `low` |
|---|---|---|---|
| Süre | çoğunlukla 1-5 sn | ortanca 9 sn, en uzun 23 sn | 5-116 sn, sık sık 60 sn'yi aştı |
| Soru başı, ücretli katmanda | $0,001-0,005 | yaklaşık $0,008 | yaklaşık $0,02-0,03 |
| Cevap | arıza tablosunun dışına çıkmıyor | güvenlik ve sıra doğru | en ayrıntılısı |

- `helium` düzeltilmiş istemle tam ölçülemedi: ücretsiz katmanda günde 20 istek hakkı var.
- Ücretsiz katmanda `flash-lite` dakikada 15 istekle sınırlı, yani dakikada en çok 7 mesaj.
- Uydurma alıntı yalnızca `low` düzeyinde geldi (iki kez), kod ikisini de eledi.
- Model enerji kesme kuralını iki kez yanlış sayfayla verdi, bir kez hiç yazmadı. Bu yüzden o kart
  modele bırakılmaz, kod her cevabın başına koyar.
- Farklı kelimelerle sorulan aynı arıza usta kaydını buldu, ısınma sorusuna karışmadı. Yalnızca
  birer kez denendi.
- Usta kaydı ile kılavuz karşılaştırmasında aynı model, kendi yazdığımız 14 örneğin 14'ünü doğru
  sınıfladı (`trial_review.py`). Karşılaştırma 3-9 sn sürüyor, kayıt beklemeden bitiyor.
- Arıza tablosu dışındaki bölümler atlanıyordu. Kılavuzun başlıkları sorunun yanına konup modele
  önce ilgili bölümler yazdırılınca, "Basınç yavaş düşüyor" sorusunda 18. sayfadaki ölçülebilir
  deneme (10 dakikada en çok 800 lb) 6 denemede 1'den 44 denemede 40'a çıktı. Adımları bölümlerin
  içine yazdırmak denendi, daha kötüydü.
- Harita aynı kılavuzdan art arda çıkarıldı: her seferinde 5-7 arıza ve 15-17 neden geldi, arıza
  tablosunun hiçbir nedeni eksik kalmadı. Süre 20-35 sn. Kendi yazdığımız 12 cümlenin 11 veya 12'si
  doğru arızayla eşleşti, kaçan cümle canlı cevaba düşer (`trial_map.py`).
- Çeviri denetimi, bilerek bozulmuş satırlı 7 örneğin 7'sini doğru ayırdı. Örnekleri biz yazdık.
- **Bilinen eksik:** O deneme yaklaşık her on cevaptan birinde hâlâ gelmiyor.

## Yapım sırası ve commit planı

Her satır bir commit. İş ilerledikçe işaretlenir, plan değişirse burada değişir.

**1. Kararlar ve temel**
- [x] `docs: ürün kararları, kurallar ve commit planı`
- [x] `feat(backend): kılavuzu sayfa numaralarıyla oku`
- [x] `feat(backend): kaynağı olmayan adımları ele`

**2. Ekransız deneme**
- [x] `feat(backend): modelleri aynı sorularla karşılaştıran deneme`
- [x] `feat(backend): Gemini'ye geç, alıntıları kodla doğrula`
- [x] `fix(backend): Gemini meşgulse 30 saniye beklemeden yeniden dene`
- [x] `fix(backend): deneme sonucuna göre istemi düzelt`
- [x] `docs: model kararı ve ölçüm sonuçları`

**3. Soru ve kontrol listesi ekranı**
- [x] `feat(api): soru uç noktası ve işaretli kılavuz sayfası`
- [x] `feat(web): makine sayfası ve soru alanı`
- [x] `feat(web): kaynaklı kontrol listesi`
- [x] `feat(web): kaynağa dokununca orijinal kılavuz sayfası`

**4. Kayıt, tekrar sorma, çelişki uyarısı**
- [x] `feat(api): kayıtları PostgreSQL'de sakla`
- [x] `feat(web): tek dokunuşla kayıt ve geri al`
- [x] `feat: usta kaydını kaynak olarak göster`
- [x] `feat(backend): kayıt ile kılavuz arasındaki çelişkiyi bul`
- [x] `fix(backend): enerji kesme kartını her cevabın başına koy`
- [x] `feat(web): çelişki uyarısı`
- [x] `feat: cevapsız soruyu ustaya sorulacaklara ekle`

**5. Harita ve teşhis**
- [x] `feat(backend): belgeden ve usta anlatımından arıza haritası`
- [x] `feat(web): adım adım teşhis, belge yükleme, usta anlatımı ve özet`
- [x] `docs: harita ve teşhis kuralları, ölçümler`

**6. QR ve prova**
- [x] `feat(web): makine QR kodu`
- [x] `feat: uygulamayı ortak şifreyle koru`
- [x] `build: tek uygulama olarak çalıştır`
- [ ] `build: kendi sunucumuza kur`
- [x] `fix(backend): arıza tablosu dışındaki bölümleri de tara`
- [x] `fix: işe yarayan adımı listede tekrarlama`
- [x] `fix(backend): aynı cümleyle yazılmış arızayı kodla eşleştir`
- [x] `feat(web): arayüzü sade bir düzenle baştan tasarla`
- [x] `feat(backend): devam sorularını ve bilgi sorularını cevapla`
- [x] `feat(web): ekranı sohbet düzenine çevir`
- [x] `feat(web): arayüzü daha modern ve teknik bir görünüme geçir`
- [x] `feat(web): açılışı sohbet mesajına çevir`
- [ ] `fix: gerçek telefonla denemede çıkan sorunlar`, ardından `v0.1.0` etiketi

Commit kuralları:

- Conventional Commits, açıklama Türkçe ve kısa. Her commit tek iş yapar.
- Testler geçmeden commit atılmaz, test kendi özelliğiyle aynı commit'te gelir.
- Her commit'ten sonra push edilir, iş biriktirilmez.
- Kılavuz PDF'i, `.env` ve API anahtarı commit edilmez.

## Çalışma biçimi

- Küçük adımlarla ilerle, her adımın sonunda çalışan bir şey göster.
- Ekran metni Türkçe, koddaki adlar İngilizce.
- Repo herkese açık. API anahtarı yalnızca `backend/.env` içinde durur, bu dosya commit edilmez.

## Sunucuya kurarken

Şimdilik uygulama bu bilgisayarda çalışıyor, sonra kendi sunucumuza kurulacak. O zaman bakılacaklar:
HTTPS ve vekil sunucu ayarı (çerez yalnızca HTTPS'te gitsin), günlük soru sınırı, kılavuz PDF'inin
elle kopyalanması, veritabanı yedeği.

## Komutlar

Tek komutla çalıştırma, repo kökünde: `./calistir.sh`. Ekranı derler, ikisini de 8000 numaralı
kapıdan sunar.

`backend` klasöründe:

- Kurulum: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- Testler: `.venv/bin/python -m pytest -q`
- Sunucu: `.venv/bin/uvicorn assistant.main:app --reload`
- Ekransız deneme (gerçek API çağrısı, `GEMINI_API_KEY` ister):
  `.venv/bin/python trial.py gemini-3.5-flash-lite gemini-helium`
- Kayıt ile kılavuz karşılaştırmasını dene (gerçek API çağrısı):
  `.venv/bin/python trial_review.py gemini-3.5-flash-lite`
- Harita, belirti eşleştirme ve çeviri denetimi sınavı (gerçek API çağrısı):
  `.venv/bin/python trial_map.py gemini-3.5-flash-lite`
- Sınavlar arasında bir dakika bekle, ücretsiz katmanın istek sınırı doluyor.

`web` klasöründe (sunucu açıkken):

- Kurulum: `npm install`
- Geliştirme: `npm run dev`, sonra `http://localhost:5173/m/pres-3`
- QR etiketi: `/m/pres-3/qr`. Kod, sayfanın açıldığı adresi taşır, `localhost`'tan basılan etiket
  telefonda açılmaz.
- Testler: `npm test`
- Derleme ve tip denetimi: `npm run build`
