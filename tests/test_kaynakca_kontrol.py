import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tez-atif-dogrulama" / "scripts" / "kaynakca_kontrol.py"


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


@pytest.mark.xfail(reason="Yıl ekleri mevcut eşleştirmede siliniyor")
def test_farkli_yil_ekleri_eslesmez(tmp_path):
    result = run_check(tmp_path, "2020a", "2020b")

    assert len(result["metinde_var_kaynakcada_yok"]) == 1
    assert len(result["kaynakcada_var_metinde_yok"]) == 1
