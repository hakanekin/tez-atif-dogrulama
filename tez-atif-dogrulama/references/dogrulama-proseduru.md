# Atıf Başına Doğrulama Prosedürü

Bu prosedür her atıf için aynıdır. Amaç iki çıktı: (1) hüküm + kanıt alıntısı,
(2) basılı sayfa numarası önerisi (projenin atıf biçimi sayfa gerektiriyorsa —
bkz. `proje-yapilandirma.md`). İkisi aynı taramadan çıkar — kaynağı iki kez okumaya
gerek yok.

## 1. İddiayı netleştir

Metindeki cümleyi (script çıktısındaki `baglam` alanı) oku ve kendine sor: bu atıf
kaynağa **ne** atfediyor? Üç tip vardır ve arama stratejisi değişir:

- **Doğrudan alıntı** (tırnak içinde): kaynakta birebir aranır. Metnin diline çevrilmiş
  bir alıntıysa (ör. Türkçe teze çevrilmiş İngilizce pasaj) orijinal dildeki anahtar
  sözcüklerle aranır.
- **Spesifik iddia** (bulgu, tanım, sayı, sınıflama): iddianın anahtar kavramlarıyla
  aranır (kavramın kaynak dilindeki karşılığı, örneklem sayısı, ölçek adı vb.).
- **Genel atıf** (kurama/esere bütün olarak): pasaj aramak yerine kavramın ilk/temel
  anlatıldığı yer (locus classicus) aranır; bulunamazsa `genel-atif` kategorisi.

## 2. PDF metnini çıkar

```bash
python3 scripts/pdf_metin.py "Kaynaklar/.../dosya.pdf" -o cikti_klasoru/
```

Script her sayfayı ayrı `.txt` olarak yazar (`sayfa_0001.txt` = PDF'in 1. yaprağı) ve
`ozet.json`'a sayfa başına karakter sayısının yanında OCR/metin kalite sinyallerini,
üstbilgi-altbilgi özetini ve basılı sayfa adaylarını koyar. `metin_kalitesi` içindeki
düşük kaliteli sayfaları ve `ocr_gerekli_olabilir` uyarısını kontrol et. Bu alanlar
heuristic sinyallerdir; tek başına içerik doğrulaması sayılmaz. Kalite yetersizse OCR
gerekir:

```bash
ocrmypdf --force-ocr girdi.pdf ocrli.pdf   # yoksa: pip install ocrmypdf
python3 scripts/pdf_metin.py ocrli.pdf -o cikti_klasoru/
```

OCR kurulamıyorsa PDF sayfalarını görüntü olarak aç ve gözle oku (yavaştır; yalnızca
kritik atıflar için). Çok büyük PDF'lerde (>50 MB) önce gerçekten gerekli olduğundan
emin ol.

## 3. Pasajı ara

`grep -i` ile anahtar sözcükleri sayfa dosyalarında ara; eş anlamlıları ve kök
biçimleri dene (ör. "entrepreneur" araması "entrepreneurial"i de yakalar). İlk turda
bulunamazsa: (a) iddiadaki kavramın kaynak dilindeki karşılığını/eş anlamlısını
değiştir, (b) özet/giriş/sonuç sayfalarını doğrudan oku — spesifik bulgular çoğu
makalede abstract ve conclusion'da tekrarlanır, (c) tablo/şekil başlıklarına bak
(sayısal iddialar çoğunlukla tablodadır).

Arama turu sayısı tek başına "kaynakta yok" hükmü vermeye yetmez. Her atıf için
kullandığın arama terimlerini (dil ve eş anlamlı varyantlarıyla), taranan PDF sayfa
aralığını ve ayrıca gözden geçirilen tablo, dipnot, ek veya bölüm alanlarını kaydet.
Arama sonunda:

- Tam metin güvenilir biçimde çıkarılmış, OCR kalitesi kabul edilebilir ve ilgili
  terimlerin olası varyantları yeterli kapsamda taranmışsa
  `bulunamadi_yeterli_tarandi`.
- Metin çıkarımı bozuksa, OCR güvenilmezse, sayfalar eksikse veya terminoloji/kapsam
  taraması kesin yokluk hükmü vermeye yetmiyorsa `arama_yetersiz`.

İkinci kategoriyi kırmızı bayrak gibi sunma; kullanıcıya hangi ek dosya, OCR işlemi
veya arama bilgisinin gerekli olduğunu açıkça söyle.

Pasajı bulunca **iddiayla gerçekten uyuşuyor mu** diye eleştirel oku. Tipik `kismen`
durumları:

- Metin "kanıtladı" der, kaynak "ilişki bulundu" der.
- Metin genelleştirir, kaynak tek örnekleme konuşur.
- Metnin kullandığı terim kaynakta hiç geçmez (gerçek örnek: teze "mentorluk"
  yazılmış, kaynakta yalnızca "human interaction" geçiyordu).

## 4. Basılı sayfayı tespit et

PDF yaprak sırası ≠ basılı sayfa numarası. Eşleme şöyle yapılır:

1. Bulduğun pasajın sayfa dosyasında (üstbilgi/altbilgi satırlarında — genelde ilk
   veya son 3 satır) basılı numara görünüyorsa onu al. Önce `ozet.json` içindeki
   `sayfa_analizleri.<pdf_sayfasi>.basili_sayfa_adaylari` alanını kontrol et.
2. Görünmüyorsa: makalenin ilk sayfasındaki başlangıç numarasını künyeden teyit et
   (ör. dergi makalesi 217'den başlıyorsa PDF yaprak n = basılı 217+n-1) ve bu ofseti
   pasajın yaprağına uygula. Ofseti en az bir başka sayfada görünen numarayla doğrula.
3. Hiçbir sayfada basılı numara yoksa (bazı OCR'lar üstbilgiyi kırpar): sayfayı görüntü
   olarak aç ve numarayı gözle oku. O da olmuyorsa öneriyi `dusuk-guven` işaretle ve
   dayanağını yaz.

`basili_sayfa_eslemesi` alanı ardışık sayfalarda aynı ofset en az iki kez
doğrulandığında otomatik oluşur. Düşük güvenli veya çelişkili eşlemeyi gözle
doğrulamadan rapora taşıma.

Kitaplarda ek kontrol: eldeki PDF'in baskısı, kaynakçadaki baskıyla aynı mı? (Yayın
yılı/yayınevi iç kapaktan bakılır.) Farklıysa sayfa numarası yanıltıcıdır — rapora yaz.

## 5. Hükmü kaydet

Her atıf için şu alanları doldur (rapor şablonundaki tablo satırı):

`atıf` · `metindeki konum (bölüm + satır)` · `iddia özeti (≤15 kelime)` · `hüküm
(dogrulandi/kismen/bulunamadi_yeterli_tarandi/arama_yetersiz/erisilemedi/genel-atif)`
· `kanıt alıntısı (kaynaktan birebir, 5–40 kelime, kaynak dilinde bırak)`
· `basılı sayfa önerisi` · `arama terimleri` · `taranan kapsam`
· `arama yeterliliği` · `güven (yüksek/dusuk-guven)` · `not`.

`dogrulandi` ve `kismen` için kanıt alıntısı kuralı pazarlıksızdır: alıntı, çıkardığın
sayfa metninden kopyalanır — klavyeden "hatırlayarak" yazılmaz. Alıntının geçtiği
`sayfa_XXXX.txt` dosyasını hükümden önce fiilen görmüş olmalısın. Bulunamama
hükümlerinde alıntı yerine tekrar üretilebilir arama izi zorunludur.

## 6. Verimlilik notları

- Aynı kaynağa çok atıf varsa PDF'i bir kez çıkar, tüm atıflarını art arda işle.
- PDF'i olmayanlarda önce açık erişim tam metni ara ve bulursan indir — indirilen PDF,
  eldeki PDF ile aynı statüdedir (aynı kanıt + basılı sayfa kuralları geçerli). Yalnız
  künye teyidi yapılabildiyse (DOI/dergi sayfası > Google Scholar > ikincil siteler)
  hüküm `erisilemedi` kalır, nota "künye web'den teyitli" yazılır. Hiçbir durumda web
  özetinden/hafızadan sayfa numarası türetme.
- Parti bittiğinde checkpoint'i güncellemeden yeni partiye geçme.
- Oturumda kanıtla tespit ettiğin kalıcı özel durumları (yanlış baskı, eksik kitap,
  karışan yazarlar vb.) `proje-yapilandirma.md`'nin 7. bölümüne eklemeyi kullanıcıya
  öner — sonraki oturumlar aynı tuzağa düşmesin.
