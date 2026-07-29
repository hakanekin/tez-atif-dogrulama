#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Metin içi atıflar (atif_cikar.py çıktısı) ile kaynakça taslağını iki yönlü karşılaştırır.

Kullanım:
    python3 kaynakca_kontrol.py atiflar_b2.json [atiflar_b3.json ...] KAYNAKCA.md -o sonuc.json

Eşleştirme kaba (ilk yazar soyadı + yıl) — çıktı bir ön elemedir, kesin hüküm değildir.
"kaynakca_es_yok" listesindeki her maddeyi elle teyit edin (yazım farkı olabilir).
"""
import argparse
import json
import re
import sys
import unicodedata


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s.replace("ı", "i"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("girdiler", nargs="+", help="atif JSON'ları + son argüman kaynakça .md")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()

    *atif_dosyalari, kaynakca_md = args.girdiler

    # Metin içi atıflar: (ilk yazar soyadı slug, yıl) → ham örnekler
    atif_key = {}
    for ad in atif_dosyalari:
        d = json.load(open(ad, encoding="utf-8"))
        for a in d["atiflar"]:
            ilk = re.split(
                r",|\sve\s|\s&\s|\sand\s|\svd\.|\sve\sark\.?|\set\sal",
                a["yazarlar"],
            )[0].strip()
            k = (slug(ilk), a["yil"])
            atif_key.setdefault(k, []).append(f"{ad}:{a['satir']} {a['ham']}")

    # Kaynakça girdileri: "Soyad, X. ... (Yıl)." satırları
    kayit = []
    for ln in open(kaynakca_md, encoding="utf-8").read().split("\n"):
        ln = ln.strip()
        m = re.match(r"^([^,(]{2,60}?),\s.*?\((\d{4}[a-e]?)\)", ln)
        if m and not ln.startswith(("#", ">", "|", "-", "*")):
            kayit.append({"soyad": m.group(1).strip(), "yil": m.group(2),
                          "satir_metni": ln[:160]})

    kayit_keys = {(slug(k["soyad"]), k["yil"]) for k in kayit}

    metinde_var_kaynakcada_yok = [
        {"anahtar": f"{k[0]} {k[1]}", "gecisler": v[:5], "gecis_sayisi": len(v)}
        for k, v in sorted(atif_key.items()) if k not in kayit_keys
    ]
    kaynakcada_var_metinde_yok = [
        k for k in kayit if (slug(k["soyad"]), k["yil"]) not in atif_key
    ]
    # Aynı soyad, farklı yıl → olası yıl tutarsızlığı
    soyadlar = {}
    for k, _ in atif_key.items():
        soyadlar.setdefault(k[0], set()).add(k[1])
    coklu_yil = {s: sorted(y) for s, y in soyadlar.items() if len(y) > 1}

    out = {
        "metinde_var_kaynakcada_yok": metinde_var_kaynakcada_yok,
        "kaynakcada_var_metinde_yok": kaynakcada_var_metinde_yok,
        "ayni_soyad_farkli_yillar_kontrol_et": coklu_yil,
        "not": "Kaba eşleştirme (ilk yazar soyadı+yıl). Her maddeyi elle teyit edin.",
    }
    js = json.dumps(out, ensure_ascii=False, indent=1)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(js)
        print(f"metinde-var-kaynakçada-yok: {len(metinde_var_kaynakcada_yok)} · "
              f"kaynakçada-var-metinde-yok: {len(kaynakcada_var_metinde_yok)} → {args.out}")
    else:
        print(js)


if __name__ == "__main__":
    sys.exit(main())
