#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF'i sayfa sayfa metin dosyalarına döker (basılı sayfa tespiti için sayfa başına ayrı dosya).

Kullanım:
    python3 pdf_metin.py "kaynak.pdf" -o cikti_klasoru/

Çıktı: cikti_klasoru/sayfa_0001.txt, sayfa_0002.txt, ... + ozet.json
ozet.json'daki "karakter" değerleri ~0 ise PDF taranmıştır → OCR gerekir
(ocrmypdf --force-ocr girdi.pdf ocrli.pdf), sonra bu script'i ocrli.pdf ile tekrar çalıştırın.

Sırasıyla dener: pdftotext (poppler) → pymupdf (fitz) → pypdf.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter


SCHEMA_VERSION = 3
CACHE_PREFIX = "pdf-text-v3"
PAGE_NUMBER_RE = re.compile(
    r"^(?:(?:sayfa|page)\s*)?(?P<value>\d{1,4}|[ivxlcdm]{1,8})$",
    re.IGNORECASE,
)
TR_WORDS = {"ve", "bir", "bu", "ile", "için", "olarak", "olan", "da", "de"}
EN_WORDS = {"the", "and", "of", "to", "in", "for", "with", "is", "that"}


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cache_key(sha256):
    return f"{CACHE_PREFIX}:{sha256}"


def load_summary(outdir):
    path = Path(outdir) / "ozet.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def cache_is_valid(outdir, sha256):
    summary = load_summary(outdir)
    if not summary:
        return False
    if summary.get("schema_version") != SCHEMA_VERSION:
        return False
    if summary.get("cache_anahtari") != cache_key(sha256):
        return False
    page_count = summary.get("sayfa_sayisi")
    if not isinstance(page_count, int) or page_count < 1:
        return False
    return all(
        (Path(outdir) / f"sayfa_{page:04d}.txt").exists()
        for page in range(1, page_count + 1)
    )


def clear_generated_pages(outdir):
    for path in Path(outdir).glob("sayfa_[0-9][0-9][0-9][0-9].txt"):
        path.unlink()


def command_version(command, *args):
    try:
        result = subprocess.run(
            [command, *args],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    output = (result.stdout or result.stderr).strip()
    return output.splitlines()[0] if output else None


def detect_language_signal(text):
    words = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü]+", text.lower())
    tr_score = sum(word in TR_WORDS for word in words)
    en_score = sum(word in EN_WORDS for word in words)
    if max(tr_score, en_score) < 2 or tr_score == en_score:
        return "belirsiz"
    return "tr" if tr_score > en_score else "en"


def printed_page_candidates(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    zones = [
        ("ustbilgi", lines[:3]),
        ("altbilgi", lines[-3:]),
    ]
    candidates = []
    seen = set()
    for location, zone_lines in zones:
        for line in zone_lines:
            match = PAGE_NUMBER_RE.match(line)
            confidence = 0.97
            if not match and len(line) <= 120:
                match = re.search(
                    r"(?:^|\s)(?P<value>\d{1,4}|[ivxlcdm]{1,8})$",
                    line,
                    re.IGNORECASE,
                )
                confidence = 0.78
            if not match:
                continue
            value = match.group("value")
            key = (value.lower(), location)
            if key in seen:
                continue
            seen.add(key)
            candidates.append({
                "deger": value,
                "konum": location,
                "guven": confidence,
            })
    return sorted(candidates, key=lambda item: -item["guven"])


def page_quality(text):
    stripped = text.strip()
    length = len(stripped)
    if not length:
        return {
            "skor": 0.0,
            "bozuk_karakter_orani": 0.0,
            "supheli_sembol_orani": 0.0,
            "alfabetik_karakter_orani": 0.0,
            "dil_sinyali": "belirsiz",
            "tablo_kaybi_riski": "belirsiz",
            "cift_kolon_siralama_riski": "belirsiz",
        }

    replacement_ratio = stripped.count("\ufffd") / length
    allowed_punctuation = set(".,;:!?()[]{}'\"-–—/%&+*=<>@#_")
    suspicious = sum(
        not char.isalnum()
        and not char.isspace()
        and char not in allowed_punctuation
        for char in stripped
    )
    suspicious_ratio = suspicious / length
    alpha_ratio = sum(char.isalpha() for char in stripped) / length
    score = 1.0 - min(0.8, replacement_ratio * 20) - min(0.5, suspicious_ratio * 5)
    if length < 20:
        score = min(score, 0.2)
    if alpha_ratio < 0.2:
        score -= 0.2
    score = round(max(0.0, min(1.0, score)), 3)

    tokens = re.findall(r"\S+", stripped)
    numeric_ratio = (
        sum(bool(re.fullmatch(r"[-+]?[\d.,%]+", token)) for token in tokens)
        / max(1, len(tokens))
    )
    lines = [line for line in text.splitlines() if line.strip()]
    multi_space_ratio = (
        sum(bool(re.search(r"\S\s{4,}\S", line)) for line in lines)
        / max(1, len(lines))
    )
    return {
        "skor": score,
        "bozuk_karakter_orani": round(replacement_ratio, 4),
        "supheli_sembol_orani": round(suspicious_ratio, 4),
        "alfabetik_karakter_orani": round(alpha_ratio, 4),
        "dil_sinyali": detect_language_signal(stripped),
        "tablo_kaybi_riski": "yuksek" if numeric_ratio >= 0.3 else "dusuk",
        "cift_kolon_siralama_riski": "olasi" if multi_space_ratio >= 0.3 else "dusuk",
    }


def analyze_page(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    candidates = printed_page_candidates(text)
    return {
        "karakter": len(text.strip()),
        "basili_sayfa_adaylari": [item["deger"] for item in candidates],
        "aday_detaylari": candidates,
        "ustbilgi": " | ".join(lines[:3])[:240],
        "altbilgi": " | ".join(lines[-3:])[:240],
        "basili_sayfa_guveni": candidates[0]["guven"] if candidates else 0.0,
        "ocr_kalitesi": page_quality(text),
    }


def infer_printed_page_mapping(page_analyses):
    observations = []
    for pdf_page, analysis in sorted(page_analyses.items()):
        for candidate in analysis["aday_detaylari"]:
            if candidate["guven"] < 0.75 or not candidate["deger"].isdigit():
                continue
            printed_page = int(candidate["deger"])
            observations.append({
                "pdf_sayfasi": pdf_page,
                "basili_sayfa": printed_page,
                "ofset": printed_page - pdf_page,
                "guven": candidate["guven"],
            })
    if len(observations) < 2:
        return None

    offset, _ = Counter(item["ofset"] for item in observations).most_common(1)[0]
    consistent_by_page = {}
    for item in observations:
        if item["ofset"] != offset:
            continue
        previous = consistent_by_page.get(item["pdf_sayfasi"])
        if previous is None or item["guven"] > previous["guven"]:
            consistent_by_page[item["pdf_sayfasi"]] = item
    consistent = list(consistent_by_page.values())
    count = len(consistent)
    if count < 2:
        return None
    average_confidence = sum(item["guven"] for item in consistent) / count
    observed_pages = len({item["pdf_sayfasi"] for item in observations})
    coverage = count / observed_pages
    return {
        "ofset": offset,
        "dogrulanan_sayfa_sayisi": count,
        "gozlenen_sayfa_sayisi": observed_pages,
        "guven": round(average_confidence * coverage, 3),
        "ornekler": consistent[:5],
    }


def via_pdftotext(pdf, outdir):
    # Sayfa sayısını öğren
    r = subprocess.run(
        ["pdfinfo", pdf],
        capture_output=True,
        text=True,
        check=True,
    )
    n = None
    for ln in r.stdout.split("\n"):
        if ln.startswith("Pages:"):
            n = int(ln.split()[1])
    if not n:
        return None
    # Tek process ile tüm metni çıkar; form-feed karakterleri PDF yapraklarını ayırır.
    with tempfile.TemporaryDirectory(prefix="pdf-metin-") as tempdir:
        combined = os.path.join(tempdir, "tum-sayfalar.txt")
        subprocess.run(
            ["pdftotext", "-layout", pdf, combined],
            check=True,
            capture_output=True,
        )
        text = Path(combined).read_text(encoding="utf-8", errors="replace")

    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    if len(pages) != n:
        raise ValueError(
            f"pdftotext sayfa ayrımı uyuşmadı: pdfinfo={n}, çıkarılan={len(pages)}"
        )
    for i, page in enumerate(pages, 1):
        Path(outdir, f"sayfa_{i:04d}.txt").write_text(page, encoding="utf-8")
    return n


def via_pymupdf(pdf, outdir):
    import fitz  # pymupdf
    with fitz.open(pdf) as doc:
        for i, page in enumerate(doc, 1):
            with open(os.path.join(outdir, f"sayfa_{i:04d}.txt"), "w", encoding="utf-8") as f:
                f.write(page.get_text())
        return doc.page_count


def via_pypdf(pdf, outdir):
    from pypdf import PdfReader
    rd = PdfReader(pdf)
    for i, page in enumerate(rd.pages, 1):
        with open(os.path.join(outdir, f"sayfa_{i:04d}.txt"), "w", encoding="utf-8") as f:
            f.write(page.extract_text() or "")
    return len(rd.pages)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("-o", "--outdir", required=True)
    ap.add_argument(
        "--force",
        action="store_true",
        help="Geçerli cache bulunsa da metni yeniden çıkar",
    )
    ap.add_argument(
        "--ocr-kullanildi",
        action="store_true",
        default=None,
        help="Girdi PDF'in OCR işleminden geçtiğini provenance kaydına ekle",
    )
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    pdf_path = Path(args.pdf)
    if not pdf_path.is_file():
        print(f"HATA: PDF bulunamadı: {args.pdf}", file=sys.stderr)
        return 1

    sha256 = file_sha256(pdf_path)
    if not args.force and cache_is_valid(args.outdir, sha256):
        summary = load_summary(args.outdir)
        summary["cache_kullanildi"] = True
        Path(args.outdir, "ozet.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        print(
            f"{summary['sayfa_sayisi']} sayfa ({summary['motor']}) → "
            f"{args.outdir} · cache kullanıldı"
        )
        return 0

    clear_generated_pages(args.outdir)
    n, motor, motor_surumu = None, None, None
    hatalar = []
    if shutil.which("pdftotext") and shutil.which("pdfinfo"):
        try:
            n, motor = via_pdftotext(args.pdf, args.outdir), "pdftotext"
            motor_surumu = command_version("pdftotext", "-v")
        except (OSError, UnicodeError, ValueError, subprocess.SubprocessError) as exc:
            hatalar.append({
                "motor": "pdftotext",
                "tur": type(exc).__name__,
                "mesaj": str(exc),
            })
            clear_generated_pages(args.outdir)
            n = None
    if not n:
        for fn, ad in ((via_pymupdf, "pymupdf"), (via_pypdf, "pypdf")):
            try:
                n, motor = fn(args.pdf, args.outdir), ad
                if ad == "pymupdf":
                    import fitz
                    motor_surumu = getattr(fitz, "VersionBind", None)
                else:
                    import pypdf
                    motor_surumu = getattr(pypdf, "__version__", None)
                break
            # Üçüncü taraf PDF kütüphaneleri sürüme göre farklı hata sınıfları
            # kullanır. Motor sınırında yakala, fakat hatayı sessizce yutma.
            except Exception as exc:
                hatalar.append({
                    "motor": ad,
                    "tur": type(exc).__name__,
                    "mesaj": str(exc),
                })
                clear_generated_pages(args.outdir)
                continue
    if not n:
        failure_summary = {
            "schema_version": SCHEMA_VERSION,
            "pdf": str(pdf_path),
            "sha256": sha256,
            "dosya_boyutu": pdf_path.stat().st_size,
            "cache_anahtari": cache_key(sha256),
            "cache_kullanildi": False,
            "ocr_kullanildi": args.ocr_kullanildi,
            "hatalar": hatalar,
        }
        Path(args.outdir, "ozet.json").write_text(
            json.dumps(failure_summary, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        print("HATA: hiçbir PDF motoru çalışmadı. pip install pymupdf veya pypdf deneyin.",
              file=sys.stderr)
        return 1

    ozet = {
        "schema_version": SCHEMA_VERSION,
        "pdf": str(pdf_path),
        "sha256": sha256,
        "dosya_boyutu": pdf_path.stat().st_size,
        "motor": motor,
        "motor_surumu": motor_surumu,
        "sayfa_sayisi": n,
        "ocr_kullanildi": args.ocr_kullanildi,
        "cache_anahtari": cache_key(sha256),
        "cache_kullanildi": False,
        "hatalar": hatalar,
        "sayfalar": {},
        "sayfa_analizleri": {},
    }
    bos = 0
    quality_scores = []
    for i in range(1, n + 1):
        p = os.path.join(args.outdir, f"sayfa_{i:04d}.txt")
        text = (
            open(p, encoding="utf-8", errors="replace").read()
            if os.path.exists(p)
            else ""
        )
        analysis = analyze_page(text)
        ozet["sayfalar"][i] = analysis["karakter"]
        ozet["sayfa_analizleri"][i] = analysis
        quality_scores.append(analysis["ocr_kalitesi"]["skor"])
        bos += analysis["karakter"] < 20
    average_quality = round(sum(quality_scores) / max(1, len(quality_scores)), 3)
    low_quality_pages = [
        page
        for page, analysis in ozet["sayfa_analizleri"].items()
        if analysis["ocr_kalitesi"]["skor"] < 0.45
    ]
    ozet["metin_kalitesi"] = {
        "ortalama_skor": average_quality,
        "dusuk_kaliteli_sayfalar": low_quality_pages,
        "bos_gorunen_sayfa_sayisi": bos,
    }
    ozet["basili_sayfa_eslemesi"] = infer_printed_page_mapping(
        ozet["sayfa_analizleri"]
    )
    ozet["ocr_gerekli_olabilir"] = bos > n * 0.5 or average_quality < 0.45
    with open(os.path.join(args.outdir, "ozet.json"), "w", encoding="utf-8") as f:
        json.dump(ozet, f, ensure_ascii=False, indent=1)
    print(f"{n} sayfa ({motor}) → {args.outdir} · boş görünen sayfa: {bos}"
          + (" · ⚠️ OCR GEREKLİ OLABİLİR" if ozet["ocr_gerekli_olabilir"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
