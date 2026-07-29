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
import shutil
import subprocess
import sys
import tempfile


SCHEMA_VERSION = 2
CACHE_PREFIX = "pdf-text-v2"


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
    }
    bos = 0
    for i in range(1, n + 1):
        p = os.path.join(args.outdir, f"sayfa_{i:04d}.txt")
        c = len(open(p, encoding="utf-8", errors="replace").read().strip()) if os.path.exists(p) else 0
        ozet["sayfalar"][i] = c
        bos += c < 20
    ozet["ocr_gerekli_olabilir"] = bos > n * 0.5
    with open(os.path.join(args.outdir, "ozet.json"), "w", encoding="utf-8") as f:
        json.dump(ozet, f, ensure_ascii=False, indent=1)
    print(f"{n} sayfa ({motor}) → {args.outdir} · boş görünen sayfa: {bos}"
          + (" · ⚠️ OCR GEREKLİ OLABİLİR" if ozet["ocr_gerekli_olabilir"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
