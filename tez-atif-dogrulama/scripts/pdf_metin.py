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
import json
import os
import shutil
import subprocess
import sys


def via_pdftotext(pdf, outdir):
    # Sayfa sayısını öğren
    r = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True)
    n = None
    for ln in r.stdout.split("\n"):
        if ln.startswith("Pages:"):
            n = int(ln.split()[1])
    if not n:
        return None
    for i in range(1, n + 1):
        out = os.path.join(outdir, f"sayfa_{i:04d}.txt")
        subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, out],
                       check=True, capture_output=True)
    return n


def via_pymupdf(pdf, outdir):
    import fitz  # pymupdf
    doc = fitz.open(pdf)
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
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    n, motor = None, None
    if shutil.which("pdftotext") and shutil.which("pdfinfo"):
        try:
            n, motor = via_pdftotext(args.pdf, args.outdir), "pdftotext"
        except Exception:
            n = None
    if not n:
        for fn, ad in ((via_pymupdf, "pymupdf"), (via_pypdf, "pypdf")):
            try:
                n, motor = fn(args.pdf, args.outdir), ad
                break
            except Exception:
                continue
    if not n:
        print("HATA: hiçbir PDF motoru çalışmadı. pip install pymupdf veya pypdf deneyin.",
              file=sys.stderr)
        return 1

    ozet = {"pdf": args.pdf, "motor": motor, "sayfa_sayisi": n, "sayfalar": {}}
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
