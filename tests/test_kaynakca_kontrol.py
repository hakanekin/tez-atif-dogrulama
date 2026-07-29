import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tez-atif-dogrulama" / "scripts" / "kaynakca_kontrol.py"


def load_module():
    spec = importlib.util.spec_from_file_location("kaynakca_kontrol", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_check(tmp_path, citation_year, bibliography_year):
    citations = tmp_path / "atiflar.json"
    bibliography = tmp_path / "kaynakca.md"
    output = tmp_path / "sonuc.json"

    citations.write_text(
        json.dumps(
            {
                "atiflar": [
                    {
                        "satir": 1,
                        "ham": f"(Yılmaz, {citation_year})",
                        "yazarlar": "Yılmaz",
                        "yil": citation_year,
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    bibliography.write_text(
        f"Yılmaz, A. ({bibliography_year}). Örnek eser.\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(citations),
            str(bibliography),
            "-o",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text(encoding="utf-8"))


def test_ayni_yazar_ve_yil_eslesir(tmp_path):
    result = run_check(tmp_path, "2020", "2020")

    assert result["metinde_var_kaynakcada_yok"] == []
    assert result["kaynakcada_var_metinde_yok"] == []


def test_farkli_yil_ekleri_eslesmez(tmp_path):
    result = run_check(tmp_path, "2020a", "2020b")

    assert len(result["metinde_var_kaynakcada_yok"]) == 1
    assert len(result["kaynakcada_var_metinde_yok"]) == 1
    assert result["eslesmeler"][0]["durum"] == "belirsiz"
    assert result["eslesmeler"][0]["gerekce"] == "yıl eki eksik veya uyuşmuyor"


def test_kurum_yazari_ve_doi_yapilandirilir(tmp_path):
    citations = tmp_path / "atiflar.json"
    bibliography = tmp_path / "kaynakca.md"
    output = tmp_path / "sonuc.json"
    citations.write_text(
        json.dumps(
            {
                "atiflar": [
                    {
                        "satir": 3,
                        "ham": "(World Health Organization, 2020)",
                        "yazarlar": "World Health Organization",
                        "yil": "2020",
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    bibliography.write_text(
        "World Health Organization. (2020). Global health report.\n"
        "https://doi.org/10.1000/example\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(citations),
            str(bibliography),
            "-o",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["eslesmeler"][0]["durum"] == "olasi"
    assert data["kaynakca_kayitlari"][0]["doi"] == "10.1000/example"
    assert data["kaynakca_kayitlari"][0]["baslik"] == "Global health report"


def test_ayni_yazar_ve_yil_birden_fazla_kayitta_belirsizdir(tmp_path):
    citations = tmp_path / "atiflar.json"
    bibliography = tmp_path / "kaynakca.md"
    output = tmp_path / "sonuc.json"
    citations.write_text(
        json.dumps(
            {
                "atiflar": [
                    {
                        "satir": 1,
                        "ham": "(Yılmaz, 2020)",
                        "yazarlar": "Yılmaz",
                        "yil": "2020",
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    bibliography.write_text(
        "Yılmaz, A. (2020). Birinci eser.\n"
        "Yılmaz, B. (2020). İkinci eser.\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(citations),
            str(bibliography),
            "-o",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["eslesmeler"][0]["durum"] == "belirsiz"
    assert len(data["eslesmeler"][0]["kaynak_adaylari"]) == 2


def test_doi_eslesmesi_kesindir():
    module = load_module()
    records = module.parse_reference_entries(
        "Yılmaz, A. (2020). Örnek eser. https://doi.org/10.1000/example"
    )
    citation = {
        "yazarlar": "Farklı",
        "yil": "2020",
        "doi": "https://doi.org/10.1000/example",
    }

    status, reason, matches, advisory = module.match_citation(citation, records)

    assert status == "kesin"
    assert reason == "DOI eşleşmesi"
    assert [item["id"] for item in matches] == ["ref-1"]
    assert advisory == []


def test_bulanik_aday_otomatik_eslesme_sayilmaz():
    module = load_module()
    records = module.parse_reference_entries(
        "Yılmaz, A. (2020). Örnek eser."
    )
    citation = {
        "yazarlar": "Yılmas",
        "yil": "2020",
    }

    status, _, matches, advisory = module.match_citation(citation, records)

    assert status == "eslesmedi"
    assert matches == []
    assert advisory[0]["kaynak_id"] == "ref-1"
