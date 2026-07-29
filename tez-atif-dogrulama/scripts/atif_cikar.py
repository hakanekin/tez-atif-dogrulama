#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tez/makale taslağı (.md) içindeki metin içi atıfları çıkarır.

Türkçe ve İngilizce atıf gelenekleriyle çalışır: "ve" / "&" / "and" bağlaçları,
"vd." / "ve diğerleri" / "et al." kısaltmaları, "s." / "p." / "pp." sayfa önekleri.

Kullanım:
    python3 atif_cikar.py "Bolum_2_Literatur.md" -o atiflar.json

Çıktı JSON:
{
  "dosya": "...",
  "atiflar": [
    {"id": 1, "satir": 42, "tip": "parantez|anlati", "ham": "(Shane ve Venkataraman, 2000)",
     "yazarlar": "Shane ve Venkataraman", "yil": "2000", "sayfa": null,
     "anahtar": "shane ve venkataraman|2000", "baglam": "...cümle..."},
    ...
  ],
  "benzersiz": {"anahtar": [atıf id'leri]},
  "uyarilar": ["ayrıştırılamayan parantez içerikleri, şüpheli satırlar"]
}

Not: Bu script yardımcıdır; %100 kapsama iddiası yoktur. `uyarilar` alanını mutlaka
elle gözden geçirin.
"""
import argparse
import json
import re
import sys
import unicodedata

TR_UP = "A-ZÇĞİÖŞÜ"
TR_LO = "a-zçğıöşü"
# Soyadı: "O'Cinneide", "Dönmez Kara", "van den Brande" gibi biçimleri de yakala
NAME = rf"[{TR_UP}][\w'’\-{TR_LO}{TR_UP}]*(?:\s[{TR_UP}][\w'’\-{TR_LO}{TR_UP}]*)?"

# (Soyadı, 2000), (A ve B, 2000: 12), (A vd., 2019), (A and B, 2001, p. 141)
PAREN_ITEM = re.compile(
    rf"^(?P<yazar>{NAME}(?:,\s{NAME})*(?:\s(?:ve|&|and)\s{NAME})?"
    rf"(?:\s(?:vd\.|ve diğerleri|ve ark\.?|et al\.?))?)"
    rf"[,\s]+(?P<yil>\d{{4}}[a-e]?)"
    rf"(?:\s*[:,]\s*(?:(?:s|pp?)\.\s*)?(?P<sayfa>\d+(?:[-–]\d+)?))?$"
)
# Kurum yazarları, standartlar ve ikiden uzun birleşik adlar için kontrollü geri dönüş.
GENERIC_PAREN_ITEM = re.compile(
    r"^(?P<yazar>[^,;]{2,120}?),\s*(?P<yil>\d{4}[a-e]?)"
    r"(?:\s*[:,]\s*(?:(?:s|pp?)\.\s*)?(?P<sayfa>\d+(?:[-–]\d+)?))?$"
)
MULTI_YEAR_ITEM = re.compile(
    r"^(?P<yazar>[^,;]{2,120}?),\s*"
    r"(?P<yillar>\d{4}[a-e]?(?:\s*,\s*\d{4}[a-e]?)+)$"
)
YEAR_ONLY_ITEM = re.compile(r"^(?P<yil>\d{4}[a-e]?)$")
PAREN = re.compile(r"\(([^()]{0,220}?\d{4}[a-e]?[^()]{0,30}?)\)")

# Anlatı içi: "Shane ve Venkataraman (2000)", "Mehmood vd. (2019)", "Knight'ın (1921)"
NARR = re.compile(
    rf"(?P<yazar>{NAME}(?:,\s{NAME})*(?:\s(?:ve|&|and)\s{NAME})?"
    rf"(?:\s(?:vd\.|ve diğerleri|ve ark\.?|et al\.?))?)"
    rf"(?:['’][\w{TR_LO}]+)?\s\((?P<yil>\d{{4}}[a-e]?)"
    rf"(?:\s*[:,]\s*(?:(?:s|pp?)\.\s*)?(?P<sayfa>\d+(?:[-–]\d+)?))?\)"
)
NARR_GORE = re.compile(
    rf"(?P<yazar>{NAME})(?:['’][\w{TR_LO}]+)?\s+"
    rf"(?:göre|according to)\s+\((?P<yil>\d{{4}}[a-e]?)"
    rf"(?:\s*[:,]\s*(?:(?:s|pp?)\.\s*)?(?P<sayfa>\d+(?:[-–]\d+)?))?\)",
    re.IGNORECASE,
)

# Atıf olmayan yaygın parantezler / anlatı yanlış pozitifleri
STOPWORDS = {"bkz", "örn", "ör", "akt", "aktaran", "çev", "see", "cf",
             "birincisi", "ikincisi", "üçüncüsü", "dördüncüsü", "örneğin", "ayrıca",
             "ancak", "sonuç", "bu", "şekil", "tablo", "bölüm", "kaynak", "durum",
             "figure", "table", "chapter", "section"}
AUTHOR_LOWER_WORDS = {"ve", "and", "van", "von", "de", "den", "der", "da", "dos",
                      "et", "al", "vd", "ark", "diğerleri"}


def strip_possessive(yazar: str) -> str:
    """Türkçe iyelik/hâl eklerini at: "Knight'ın"→"Knight", "O'Cinneide" korunur."""
    tokens = []
    for t in yazar.split():
        for ap in ("'", "’"):
            i = t.find(ap)
            if i > 2:  # baştaki O'... gibi adları koru
                t = t[:i]
        tokens.append(t)
    return " ".join(tokens)


def norm_key(yazar: str, yil: str) -> str:
    y = unicodedata.normalize("NFC", strip_possessive(yazar)).lower()
    y = re.sub(r"\s+", " ", y).replace("&", "ve")
    y = y.replace("et al.", "vd.").replace("ve diğerleri", "vd.")
    y = re.sub(r"\bve ark\.?", "vd.", y)
    y = re.sub(r"\band\b", "ve", y)
    return f"{y}|{yil}"


def is_author_like(value: str) -> bool:
    """Geniş kurum/standart geri dönüşünde sıradan cümleleri yazar sanma."""
    tokens = [token.strip(".,()[]") for token in value.split()]
    if not tokens or not any(any(char.isalpha() for char in token) for token in tokens):
        return False
    for token in tokens:
        if not token:
            continue
        if token.lower() in AUTHOR_LOWER_WORDS:
            continue
        if token[0].isupper() or token.isdigit():
            continue
        return False
    return True


def sentence_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind(". ", 0, start), text.rfind("\n", 0, start), 0)
    right_dot = text.find(". ", end)
    right_nl = text.find("\n", end)
    cands = [c for c in (right_dot, right_nl) if c != -1]
    right = min(cands) + 1 if cands else len(text)
    return re.sub(r"\s+", " ", text[left:right]).strip()[:500]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dosya")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()

    raw = open(args.dosya, encoding="utf-8").read()
    lines = raw.split("\n")
    line_starts, pos = [], 0
    for ln in lines:
        line_starts.append(pos)
        pos += len(ln) + 1

    def line_of(offset):
        lo, hi = 0, len(line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if line_starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    atiflar, seen_spans = [], set()
    paren_uyarilar = []  # (offset, mesaj) — anlatı eşleşmeleriyle örtüşenler sonra elenir
    uyarilar = []

    # 1) Parantezli atıflar (bir parantezde ; ile ayrılmış çoklu atıf olabilir)
    for m in PAREN.finditer(raw):
        inner = m.group(1)
        inherited_author = None
        for item in [s.strip() for s in inner.split(";")]:
            multi = MULTI_YEAR_ITEM.match(item)
            year_only = YEAR_ONLY_ITEM.match(item)
            parsed = []

            if multi:
                inherited_author = multi.group("yazar").strip()
                parsed = [
                    (inherited_author, yil, None)
                    for yil in re.findall(r"\d{4}[a-e]?", multi.group("yillar"))
                ]
            elif year_only and inherited_author:
                parsed = [(inherited_author, year_only.group("yil"), None)]
            else:
                pm = PAREN_ITEM.match(item) or GENERIC_PAREN_ITEM.match(item)
                if pm:
                    inherited_author = pm.group("yazar").strip()
                    parsed = [(inherited_author, pm.group("yil"), pm.group("sayfa"))]

            if parsed and not is_author_like(parsed[0][0]):
                parsed = []
                inherited_author = None

            if parsed:
                first_word = parsed[0][0].split()[0].lower().rstrip(".,")
                if first_word in STOPWORDS:
                    uyarilar.append(f"satır {line_of(m.start())}: aktarma/bkz olabilir → ({item})")
                for yazar, yil, sayfa in parsed:
                    atiflar.append({
                        "_offset": m.start(),
                        "satir": line_of(m.start()), "tip": "parantez",
                        "ham": f"({yazar}, {yil})", "yazarlar": strip_possessive(yazar),
                        "yil": yil, "sayfa": sayfa,
                        "anahtar": norm_key(yazar, yil),
                        "baglam": sentence_around(raw, m.start(), m.end()),
                    })
                seen_spans.add((m.start(), m.end()))
            elif re.search(r"\d{4}", item):
                paren_uyarilar.append(
                    (m.start(), f"satır {line_of(m.start())}: ayrıştırılamadı → ({item})"))

    # 2) Anlatı içi atıflar (parantezli yakalananların içine düşenler atlanır)
    narr_spans = []
    narrative_matches = sorted(
        [*NARR.finditer(raw), *NARR_GORE.finditer(raw)],
        key=lambda match: (match.start(), -(match.end() - match.start())),
    )
    accepted_narrative_spans = []
    for m in narrative_matches:
        if any(s <= m.start() and m.end() <= e for s, e in accepted_narrative_spans):
            continue
        if any(s <= m.start("yil") <= e for s, e in seen_spans):
            continue
        accepted_narrative_spans.append((m.start(), m.end()))
        narr_spans.append((m.start(), m.end()))
        first_word = m.group("yazar").split()[0].lower().rstrip(".,")
        if first_word in STOPWORDS:
            uyarilar.append(f"satır {line_of(m.start())}: atıf olmayabilir, atlandı → {m.group(0)}")
            continue
        atiflar.append({
            "_offset": m.start(),
            "satir": line_of(m.start()), "tip": "anlati",
            "ham": m.group(0), "yazarlar": strip_possessive(m.group("yazar")),
            "yil": m.group("yil"), "sayfa": m.group("sayfa"),
            "anahtar": norm_key(m.group("yazar"), m.group("yil")),
            "baglam": sentence_around(raw, m.start(), m.end()),
        })

    # Anlatı eşleşmesinin içinde kalan "(yıl)" uyarıları gerçek sorun değildir → ele
    uyarilar.extend(msg for off, msg in paren_uyarilar
                    if not any(s <= off <= e for s, e in narr_spans))

    # Belge sırasına göre sırala ve id ata (parantez/anlatı karışık, konum esas)
    atiflar.sort(key=lambda a: a["_offset"])
    for i, a in enumerate(atiflar, 1):
        a["id"] = i
        del a["_offset"]

    benzersiz = {}
    for a in atiflar:
        benzersiz.setdefault(a["anahtar"], []).append(a["id"])

    # İlk yazar + yıl bazlı gruplama: "Ucbasaran, Westhead ve Wright (2001)" ile
    # "Ucbasaran vd. (2001)" aynı kaynaktır — benzersiz kaynak sayımı için bunu kullan
    ilk_yazar = {}
    for a in atiflar:
        ilk = re.split(
            r",|\sve\s|\s&\s|\sand\s|\svd\.|\sve\sark\.?|\set\sal",
            a["yazarlar"],
        )[0].strip().lower()
        ilk_yazar.setdefault(f"{ilk}|{a['yil']}", []).append(a["id"])

    out = {"dosya": args.dosya, "toplam_atif": len(atiflar),
           "benzersiz_kaynak": len(ilk_yazar), "atiflar": atiflar,
           "benzersiz": benzersiz, "benzersiz_ilk_yazar": ilk_yazar,
           "uyarilar": uyarilar}
    js = json.dumps(out, ensure_ascii=False, indent=1)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(js)
        print(f"{len(atiflar)} atıf ({len(benzersiz)} benzersiz kaynak) → {args.out}; "
              f"{len(uyarilar)} uyarı (elle kontrol edin)")
    else:
        print(js)


if __name__ == "__main__":
    sys.exit(main())
