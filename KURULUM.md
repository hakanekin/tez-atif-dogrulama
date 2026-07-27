**Türkçe** · [English](INSTALL.md)

# Kurulum

Bu skill iki ortamda kurulabilir: **Claude Code** (bilgisayarınızda) ve
**claude.ai / Cowork** (tarayıcıda). İkisinde de skill'in kendisi aynıdır; yalnızca
kurulum yolu değişir.

Kurulumdan önce veya sonra
[`tez-atif-dogrulama/references/proje-yapilandirma.md`](tez-atif-dogrulama/references/proje-yapilandirma.md)
dosyasını doldurmanız gerekir — doldurmazsanız skill ilk çalıştığında size sorarak
birlikte doldurur.

---

## Seçenek A — Claude Code (önerilen)

Claude Code, tez klasörünüze doğrudan eriştiği için PDF tarama ve script çalıştırma
işleri en hızlı burada yürür.

### A.1. Skill klasörünü kopyalayın

**Yalnızca tez projenizde kullanmak için** (önerilen): `tez-atif-dogrulama/` klasörünü
tez klasörünüzün içindeki `.claude/skills/` klasörüne kopyalayın.

```bash
mkdir -p "/yol/tez-klasorunuz/.claude/skills"
cp -R tez-atif-dogrulama "/yol/tez-klasorunuz/.claude/skills/"
```

**Tüm projelerinizde kullanmak için:** kullanıcı dizinindeki skills klasörüne kopyalayın.

```bash
mkdir -p ~/.claude/skills
cp -R tez-atif-dogrulama ~/.claude/skills/
```

### A.2. Doğrulayın

Tez klasörünüzde Claude Code'u açın ve şunu yazın:

> "Hangi skill'lerin var? tez-atif-dogrulama görünüyor mu?"

veya doğrudan deneyin:

> "Bölüm 2'deki atıfları doğrula."

Claude, skill'i kendiliğinden devreye almalı. Almazsa `/tez-atif-dogrulama` yazarak
elle çağırabilirsiniz.

### A.3. Python gereksinimleri

Script'ler standart Python 3 ile çalışır. PDF metin çıkarma için makinenizde şunlardan
**en az biri** bulunmalı (script sırayla dener):

```bash
# macOS
brew install poppler

# Ubuntu/Debian
sudo apt install poppler-utils

# Alternatif (her platform)
pip install pymupdf
```

Taranmış (metin katmanı olmayan) PDF'ler için isteğe bağlı:

```bash
pip install ocrmypdf
```

---

## Seçenek B — claude.ai / Cowork

### B.1. .skill paketi oluşturun

Bir `.skill` dosyası, skill klasörünün ZIP arşividir:

```bash
cd "bu-deponun-klasoru"
zip -r tez-atif-dogrulama.skill tez-atif-dogrulama
```

(Windows'ta: klasöre sağ tık → *Sıkıştır*, sonra `.zip` uzantısını `.skill` yapın.)

> Önemli: ZIP'in kökünde `tez-atif-dogrulama/` klasörü olmalı, dosyalar doğrudan
> kökte olmamalı.

### B.2. Yükleyin

1. claude.ai'de **Ayarlar → Yetenekler** (Settings → Capabilities) sayfasını açın.
2. **Skill yükle** ile `tez-atif-dogrulama.skill` dosyasını seçin.
3. Yeni bir sohbet/Cowork oturumu açın; "atıfları doğrula" dediğinizde skill listede
   görünür ve devreye girer.

### B.3. Dosya erişimi

Cowork'te Claude bilgisayarınızdaki tez klasörüne doğrudan erişemez; oturum başında
ilgili bölüm dosyalarını ve kontrol edilecek kaynak PDF'lerini oturuma eklemeniz
(veya Cowork'ün klasör erişim özelliğiyle klasörünüzü bağlamanız) gerekir. Skill bunu
bilir ve hangi dosyalara ihtiyacı olduğunu size söyler.

---

## Güncelleme

Depoyu güncellediğinizde (`git pull`) kopyalama/paketleme adımını tekrarlayın.
`proje-yapilandirma.md` dosyanız sizin doldurduğunuz sürümdür — güncellerken üzerine
yazmamaya dikkat edin (kopyalamadan önce yedekleyin).

## Kaldırma

- Claude Code: `.claude/skills/tez-atif-dogrulama` klasörünü silin.
- claude.ai: Ayarlar → Yetenekler'den skill'i kaldırın.
