# Yapılandırılmış Doğrulama Kaydı

Her atıf için yalnız serbest metin raporu değil, makinece doğrulanabilir bir kayıt
da üretilebilir. Şema:

`schemas/dogrulama-kaydi.schema.json`

Tam örnek:

`references/dogrulama-kaydi-ornek.json`

## Atomik iddialar

Bir cümlede birden fazla hüküm varsa cümleyi anlamı bozmadan atomik iddialara ayır.
Her atomik iddiada onu desteklemesi beklenen atıfları açıkça listele. Kaynağın hangi
alt iddiayı desteklediği belirsizse bağlantı uydurma; değerlendirmeyi `belirsiz`
işaretle ve açıklamaya yaz.

## Arama izi

Her kayıtta kullanılan terimler, taranan PDF yaprakları, incelenen belge alanları,
arama yeterliliği ve sınırlamalar bulunur. Böylece bulunamama kararı tekrar
üretilebilir.

## Değerlendirme boyutları

Kanıt pasajını şu altı boyutta ayrı değerlendir:

- kapsam uyumu
- yön uyumu
- nedensellik uyumu
- örneklem uyumu
- zaman uyumu
- nicelik uyumu

Bir boyut iddiaya uygulanmıyorsa `uygulanamaz`; eldeki veriyle karar verilemiyorsa
`belirsiz` kullan. Bu iki durum birbirinin yerine geçmez.

`dogrulandi` ve `kismen` hükümleri en az bir kanıt pasajı gerektirir.
`bulunamadi_yeterli_tarandi` yalnız `arama.yeterli=true`,
`arama_yetersiz` yalnız `arama.yeterli=false` olduğunda şemaya uygundur.
