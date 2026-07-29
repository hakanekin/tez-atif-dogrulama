# Doğrulama Benchmark'ı

Bu klasör benchmark veri biçimini ve deterministik metrik hesaplayıcısını içerir.

`sentetik_gold.json` şu sınıf dağılımını üretir:

- 50 `dogrulandi`
- 20 `kismen`
- 20 `bulunamadi_yeterli_tarandi`
- 10 `erisilemedi`

Bu fixture gerçek tezlerden veya yayınlardan alınmamıştır. Yalnız benchmark
altyapısının, sınıf dağılımının ve metrik hesaplarının test edilmesi içindir.
Bu dosyadan elde edilen sonuçlar projenin akademik doğruluğu olarak
yayımlanmamalıdır.

## Tahmin dosyası

Tahminler JSON listesi veya `{"tahminler": [...]}` nesnesi olabilir:

```json
{
  "tahminler": [
    {
      "id": "D001",
      "hukum": "dogrulandi",
      "kaynak_eslesti": true,
      "basili_sayfa": "1"
    }
  ]
}
```

Skorlamak için:

```bash
python3 tez-atif-dogrulama/scripts/benchmark_olc.py \
  benchmarks/sentetik_gold.json tahminler.json -o metrikler.json
```

Hesaplanan metrikler:

- atıf kaydı yakalama precision/recall/F1
- hüküm sınıflandırması accuracy ve sınıf başına precision/recall/F1
- kaynak eşleştirme precision/recall/F1
- basılı sayfa tam eşleşme doğruluğu
- karışıklık matrisi

## Gerçek anonim veri ekleme

Gerçek benchmark katkısı ayrı lisans ve mahremiyet incelemesinden geçmelidir:

1. Tez, makale, katılımcı veya kurum kimliği taşıyan bütün alanları kaldırın.
2. Telifli PDF metnini veya uzun pasajları depoya koymayın.
3. Kanıt için yalnız paylaşım izni bulunan kısa, türetilmiş fixture'lar kullanın.
4. Her gold hükmünü en az iki bağımsız değerlendiriciye etiketletin.
5. Anlaşmazlıkları adjudication kaydıyla çözün.
6. Veri sürümünü, etiketleme kılavuzunu ve sınıf dağılımını yayımlayın.
7. Sentetik ve gerçek benchmark sonuçlarını birbirine karıştırmayın.
