#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Metin içi atıfları kaynakça kayıtlarıyla yapılandırılmış biçimde karşılaştırır.

Kullanım:
    python3 kaynakca_kontrol.py atiflar_b2.json [atiflar_b3.json ...] KAYNAKCA.md -o sonuc.json

Eşleştirme önceliği:
    DOI/ISBN → başlık → ilk yazar + yıl eki → bulanık yazar adayları

Bulanık adaylar yalnız inceleme önerisidir; otomatik eşleşme veya doğrulama sayılmaz.
Mevcut iki yönlü ``metinde_var_kaynakcada_yok`` ve
``kaynakcada_var_metinde_yok`` alanları geriye uyumluluk için korunur.
"""
import argparse
from difflib import SequenceMatcher
import json
import re
import sys
import unicodedata


YEAR_RE = re.compile(r"\b(?P<yil>\d{4})(?P<yil_eki>[a-e]?)\b", re.IGNORECASE)
PAREN_YEAR_RE = re.compile(
    r"\((?P<yil>\d{4})(?P<yil_eki>[a-e]?)\)",
    re.IGNORECASE,
)
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.IGNORECASE)
ISBN_RE = re.compile(
    r"\b(?:ISBN(?:-1[03])?:?\s*)?"
    r"(?P<isbn>(?:97[89][-\s]?)?(?:\d[-\s]?){9}[\dX])\b",
    re.IGNORECASE,
)
ENTRY_PREFIX_RE = re.compile(r"^\s*(?:(?:[-*]|\[\d+\]|\d+\.)\s*)?")


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s.replace("ı", "i"))


def normalize_title(value: str) -> str:
    value = unicodedata.normalize("NFD", value.lower())
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    value = value.replace("ı", "i")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", value)).strip()


def normalize_doi(value):
    if not value:
        return None
    value = value.strip().lower()
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value)
    return value.rstrip(".,;)")


def normalize_isbn(value):
    if not value:
        return None
    return re.sub(r"[^0-9X]", "", value.upper())


def citation_first_author(value):
    return re.split(
        r",|\sve\s|\s&\s|\sand\s|\svd\.|\sve\sark\.?|\set\sal",
        value,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip()


def reference_first_author(prefix):
    prefix = ENTRY_PREFIX_RE.sub("", prefix).strip().rstrip(".,;")
    if "," in prefix:
        return prefix.split(",", 1)[0].strip()
    return prefix


def split_reference_entries(text):
    """Kaynakçadaki yıl içeren başlangıç satırlarını devam satırlarıyla birleştir."""
    entries = []
    current = None
    for line_number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith(("#", ">", "|")):
            continue
        is_start = bool(PAREN_YEAR_RE.search(line)) and not raw_line[:1].isspace()
        if is_start:
            if current:
                entries.append(current)
            current = {"satir": line_number, "ham": line}
        elif current:
            current["ham"] += " " + line
    if current:
        entries.append(current)
    return entries


def parse_reference_entries(text):
    records = []
    for index, entry in enumerate(split_reference_entries(text), 1):
        raw = entry["ham"]
        year_match = PAREN_YEAR_RE.search(raw)
        if not year_match:
            continue
        prefix = raw[:year_match.start()].rstrip(" (")
        author = reference_first_author(prefix)
        if not author:
            continue

        after_year = raw[year_match.end():].lstrip(").,;: ")
        title = re.split(r"\.\s+", after_year, maxsplit=1)[0].strip()
        doi_match = DOI_RE.search(raw)
        isbn_match = ISBN_RE.search(raw)
        year = year_match.group("yil") + year_match.group("yil_eki").lower()

        records.append({
            "id": f"ref-{index}",
            "satir": entry["satir"],
            "ham": raw,
            "ilk_yazar": author,
            "ilk_yazar_anahtari": slug(author),
            "yil": year,
            "yil_taban": year[:4],
            "yil_eki": year[4:],
            "baslik": title or None,
            "baslik_anahtari": normalize_title(title),
            "doi": normalize_doi(doi_match.group(0)) if doi_match else None,
            "isbn": normalize_isbn(isbn_match.group("isbn")) if isbn_match else None,
        })
    return records


def fuzzy_candidates(author_key, records, limit=3):
    candidates = []
    for record in records:
        score = SequenceMatcher(
            None,
            author_key,
            record["ilk_yazar_anahtari"],
        ).ratio()
        if score >= 0.72:
            candidates.append({
                "kaynak_id": record["id"],
                "benzerlik": round(score, 3),
                "ilk_yazar": record["ilk_yazar"],
                "yil": record["yil"],
                "baslik": record["baslik"],
            })
    return sorted(
        candidates,
        key=lambda item: (-item["benzerlik"], item["kaynak_id"]),
    )[:limit]


def match_citation(citation, records):
    author = citation_first_author(citation["yazarlar"])
    author_key = slug(author)
    year = citation["yil"].lower()
    citation_doi = normalize_doi(citation.get("doi"))
    citation_isbn = normalize_isbn(citation.get("isbn"))
    citation_title = normalize_title(citation.get("baslik", ""))

    if citation_doi:
        matches = [record for record in records if record["doi"] == citation_doi]
        if len(matches) == 1:
            return "kesin", "DOI eşleşmesi", matches, []
    if citation_isbn:
        matches = [record for record in records if record["isbn"] == citation_isbn]
        if len(matches) == 1:
            return "kesin", "ISBN eşleşmesi", matches, []
    if citation_title:
        matches = [
            record for record in records
            if record["baslik_anahtari"] == citation_title
            and record["yil"] == year
        ]
        if len(matches) == 1:
            return "kesin", "başlık ve yıl eşleşmesi", matches, []

    exact = [
        record for record in records
        if record["ilk_yazar_anahtari"] == author_key and record["yil"] == year
    ]
    if len(exact) == 1:
        return "olasi", "tek ilk-yazar ve yıl adayı", exact, []
    if len(exact) > 1:
        return "belirsiz", "aynı ilk-yazar ve yıl için birden fazla kayıt", exact, []

    same_base_year = [
        record for record in records
        if record["ilk_yazar_anahtari"] == author_key
        and record["yil_taban"] == year[:4]
    ]
    if same_base_year:
        return (
            "belirsiz",
            "yıl eki eksik veya uyuşmuyor",
            same_base_year,
            [],
        )

    advisory = [
        candidate for candidate in fuzzy_candidates(author_key, records)
        if candidate["yil"][:4] == year[:4]
    ]
    return "eslesmedi", "kesin anahtarlarda eşleşme yok", [], advisory


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("girdiler", nargs="+", help="atıf JSON'ları + son argüman kaynakça .md")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()

    *citation_files, bibliography_path = args.girdiler
    if not citation_files:
        ap.error("en az bir atıf JSON dosyası ve bir kaynakça dosyası gerekir")

    bibliography_text = open(bibliography_path, encoding="utf-8").read()
    records = parse_reference_entries(bibliography_text)
    matches = []
    referenced_ids = set()

    for path in citation_files:
        data = json.load(open(path, encoding="utf-8"))
        for citation in data["atiflar"]:
            status, reason, candidates, advisory = match_citation(citation, records)
            if status in {"kesin", "olasi"}:
                referenced_ids.update(record["id"] for record in candidates)
            matches.append({
                "atif_dosyasi": path,
                "satir": citation["satir"],
                "ham": citation["ham"],
                "ilk_yazar": citation_first_author(citation["yazarlar"]),
                "yil": citation["yil"],
                "durum": status,
                "gerekce": reason,
                "kaynak_adaylari": [record["id"] for record in candidates],
                "bulanik_adaylar": advisory,
            })

    missing_by_key = {}
    for item in matches:
        if item["durum"] in {"kesin", "olasi"}:
            continue
        key = f"{slug(item['ilk_yazar'])} {item['yil']}"
        missing_by_key.setdefault(key, []).append(
            f"{item['atif_dosyasi']}:{item['satir']} {item['ham']}"
        )
    missing_citations = [
        {
            "anahtar": key,
            "gecisler": passages[:5],
            "gecis_sayisi": len(passages),
        }
        for key, passages in sorted(missing_by_key.items())
    ]
    unused_references = [
        {
            "soyad": record["ilk_yazar"],
            "yil": record["yil"],
            "satir_metni": record["ham"][:160],
        }
        for record in records
        if record["id"] not in referenced_ids
    ]

    years_by_author = {}
    for item in matches:
        years_by_author.setdefault(slug(item["ilk_yazar"]), set()).add(item["yil"])
    multiple_years = {
        author: sorted(years)
        for author, years in years_by_author.items()
        if len(years) > 1
    }

    counts = {
        status: sum(item["durum"] == status for item in matches)
        for status in ("kesin", "olasi", "belirsiz", "eslesmedi")
    }
    out = {
        "schema_version": 2,
        "ozet": counts,
        "eslesmeler": matches,
        "kaynakca_kayitlari": records,
        "metinde_var_kaynakcada_yok": missing_citations,
        "kaynakcada_var_metinde_yok": unused_references,
        "ayni_soyad_farkli_yillar_kontrol_et": multiple_years,
        "not": (
            "Bulanık adaylar yalnız inceleme önerisidir; otomatik eşleşme veya "
            "doğrulama sayılmaz."
        ),
    }
    js = json.dumps(out, ensure_ascii=False, indent=1)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(js)
        print(
            f"kesin: {counts['kesin']} · olası: {counts['olasi']} · "
            f"belirsiz: {counts['belirsiz']} · eşleşmedi: {counts['eslesmedi']} "
            f"→ {args.out}"
        )
    else:
        print(js)


if __name__ == "__main__":
    sys.exit(main())
