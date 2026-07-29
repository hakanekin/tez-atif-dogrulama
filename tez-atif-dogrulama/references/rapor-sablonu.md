# Rapor Şablonu ve Checkpoint Şeması

## Rapor dosyası

Ad: `Atif_Dogrulama_Raporu_<GG><Ay><YYYY>.md` (ör. `Atif_Dogrulama_Raporu_15Tem2026.md`).
Aynı güne ikinci rapor: `..._v2.md`. Şablonu aynen kullan — kullanıcı raporları
karşılaştırarak okur, yapı değişirse izlenebilirlik bozulur:

```markdown
# ATIF DOĞRULAMA + SAYFA NUMARASI RAPORU
Kapsam: <bölüm(ler) ve parti> · Tarih: <tarih> · Yöntem: yerel PDF içerik taraması
(bu skill) · Önceki rapor: <varsa adı>

## Özet
- Taranan atıf: N (benzersiz kaynak: M)
- dogrulandi: n1 · kismen: n2 · bulunamadi_yeterli_tarandi: n3 · arama_yetersiz: n4
  · erisilemedi: n5 · genel-atif: n6
- Sayfa önerisi verilen: p (yüksek güven: p1, düşük güven: p2)
- Kullanıcıdan beklenen kararlar: <madde madde>

## 🔴 KIRMIZI — bulunamadi_yeterli_tarandi / yanlış atfedilen
<Her vaka: atıf, metindeki cümle, kullanılan arama terimleri, taranan PDF sayfa
aralığı ve tablo/dipnot/ek kapsamı, neden yeterli tarandığı, önerilen eylem.>

## 🟠 TURUNCU — kismen + künye/tutarlılık sorunları
<Her vaka: fark açıklaması + kanıt alıntısı + önerilen düzeltme.>

## 🟡 SARI — biçim bulguları
<Yapılandırmadaki atıf biçimine aykırılıklar: bağlaç tutarsızlığı ("ve"/"&"/"and"),
çok yazar kısaltması tutarsızlığı, yıl uyuşmazlığı, kaynakça eksiği vb.>

## 🟢 YEŞİL — dogrulandi (tam tablo)
| # | Atıf | Konum | İddia | Kanıt alıntısı | Basılı sayfa | Güven | Not |
|---|------|-------|-------|----------------|--------------|-------|-----|

## ⚪ arama_yetersiz / erisilemedi / genel-atif
| # | Atıf | Durum | Arama terimleri | Taranan kapsam | Eksik kalan / kullanıcıya soru |
|---|------|-------|-----------------|----------------|---------------------------------|

## Kaynakça çapraz kontrol
- Metinde var, kaynakçada yok: ...
- Kaynakçada var, metinde yok: ...
```

Raporu proje köküne kaydet; Cowork'teysen ayrıca kullanıcıya dosya olarak gönder.
Uygulama onayı istenirken kırmızı/turuncu maddeleri tek tek onaya sun; "hepsini uygula"
cevabı gelirse bile katılımcı alıntısı ve yazar adı düzeltmelerini uygularken her
değişikliği listele.

## Checkpoint şeması

Dosya: proje kökünde `Atif_Dogrulama_Checkpoint.json`. Her parti sonunda güncelle.

```json
{
  "guncelleme": "2026-07-15T14:30 Europe/Istanbul",
  "esas_dosyalar": {"bolum2": "Bolumler/Bolum_2_Literatur.md"},
  "dosya_mtime": {"bolum2": 1783636512706},
  "biten_partiler": [
    {"parti": "B2-P1", "atiflar": ["Shane ve Venkataraman 2000", "..."],
     "rapor": "Atif_Dogrulama_Raporu_15Tem2026.md"}
  ],
  "kalan": ["B2-P3", "B3-P1"],
  "acik_kararlar": ["çok yazar kısaltması tercihi", "..."]
}
```

`dosya_mtime` önemli: yeni oturumda esas dosyanın mtime'ı değiştiyse kullanıcı taslağı
düzenlemiş demektir → değişen bölümlerdeki bitmiş atıfları "bayat olabilir" diye
işaretle ve kullanıcıya sor; sessizce eski sonuçları geçerli sayma.
