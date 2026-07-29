import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tez-atif-dogrulama" / "scripts" / "atif_cikar.py"
FIXTURES = Path(__file__).parent / "fixtures"


def run_extractor(tmp_path, text):
    source = tmp_path / "metin.md"
    output = tmp_path / "atiflar.json"
    source.write_text(text, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(source), "-o", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text(encoding="utf-8"))


def citation_fields(result):
    return [
        {
            "tip": item["tip"],
            "yazarlar": item["yazarlar"],
            "yil": item["yil"],
            "sayfa": item["sayfa"],
        }
        for item in result["atiflar"]
    ]


def test_desteklenen_atif_ornekleri(tmp_path):
    text = (FIXTURES / "atif_ornekleri.md").read_text(encoding="utf-8")
    expected = json.loads(
        (FIXTURES / "atif_ornekleri.expected.json").read_text(encoding="utf-8")
    )

    result = run_extractor(tmp_path, text)

    assert citation_fields(result) == expected
    assert result["toplam_atif"] == 4
    assert result["uyarilar"] == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            "(Yılmaz, 2020, 2022)",
            [
                ("Yılmaz", "2020", None),
                ("Yılmaz", "2022", None),
            ],
            id="ayni-yazar-coklu-yil",
        ),
        pytest.param(
            "(Yılmaz, 2020a, 2020b)",
            [
                ("Yılmaz", "2020a", None),
                ("Yılmaz", "2020b", None),
            ],
            id="ayni-yazar-yil-ekleri",
        ),
        pytest.param(
            "Yılmaz'a göre (2020) sonuç değişmektedir.",
            [("Yılmaz", "2020", None)],
            id="anlati-gore-kalibi",
        ),
        pytest.param(
            "(World Health Organization, 2020)",
            [("World Health Organization", "2020", None)],
            id="kurum-yazari",
        ),
        pytest.param(
            "(Yılmaz ve ark., 2020)",
            [("Yılmaz ve ark.", "2020", None)],
            id="ve-ark-kisaltmasi",
        ),
        pytest.param(
            "(TS EN ISO 9001, 2015)",
            [("TS EN ISO 9001", "2015", None)],
            id="standart-atfi",
        ),
    ],
)
def test_atif_varyantlari(tmp_path, text, expected):
    result = run_extractor(tmp_path, text)
    actual = [
        (item["yazarlar"], item["yil"], item["sayfa"])
        for item in result["atiflar"]
    ]

    assert actual == expected


def test_cli_yardimi():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "usage:" in result.stdout


def test_yil_iceren_siradan_parantez_atif_sayilmaz(tmp_path):
    result = run_extractor(tmp_path, "Bu açıklama yalnız bağlam içindir (Bu çalışma, 2020).")

    assert result["atiflar"] == []
    assert len(result["uyarilar"]) == 1
