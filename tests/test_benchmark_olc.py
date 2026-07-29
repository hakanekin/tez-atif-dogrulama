import importlib.util
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tez-atif-dogrulama" / "scripts" / "benchmark_olc.py"
GOLD = ROOT / "benchmarks" / "sentetik_gold.json"


def load_module():
    spec = importlib.util.spec_from_file_location("benchmark_olc", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_gold(module):
    document = json.loads(GOLD.read_text(encoding="utf-8"))
    return module.expand_gold(document)


def perfect_predictions(gold):
    return {
        record["id"]: {
            "id": record["id"],
            "hukum": record["beklenen_hukum"],
            "kaynak_eslesti": record["kaynak_eslesmesi_bekleniyor"],
            "basili_sayfa": record["basili_sayfa"],
        }
        for record in gold
    }


def test_sentetik_gold_sinif_dagilimi():
    module = load_module()
    gold = load_gold(module)

    result = module.evaluate(gold, perfect_predictions(gold))

    assert result["gold_kayit_sayisi"] == 100
    assert result["sinif_dagilimi"] == {
        "bulunamadi_yeterli_tarandi": 20,
        "dogrulandi": 50,
        "erisilemedi": 10,
        "kismen": 20,
    }


def test_kusursuz_tahminler_tam_skor_alir():
    module = load_module()
    gold = load_gold(module)

    result = module.evaluate(gold, perfect_predictions(gold))

    assert result["atif_yakalama"]["f1"] == 1.0
    assert result["hukum_siniflandirma"]["accuracy"] == 1.0
    assert result["hukum_siniflandirma"]["macro_f1"] == 1.0
    assert result["kaynak_eslestirme"]["f1"] == 1.0
    assert result["basili_sayfa"]["accuracy"] == 1.0


def test_eksik_ve_fazla_tahmin_yakalama_metrigini_dusurur():
    module = load_module()
    gold = load_gold(module)
    predictions = perfect_predictions(gold)
    predictions.pop("D001")
    predictions["FAZLA001"] = {
        "id": "FAZLA001",
        "hukum": "dogrulandi",
        "kaynak_eslesti": True,
        "basili_sayfa": "999",
    }

    result = module.evaluate(gold, predictions)

    assert result["atif_yakalama"]["tp"] == 99
    assert result["atif_yakalama"]["fp"] == 1
    assert result["atif_yakalama"]["fn"] == 1
    assert result["atif_yakalama"]["f1"] == 0.99
    assert result["hukum_siniflandirma"]["accuracy"] == 0.99


def test_yinelenen_tahmin_id_reddedilir():
    module = load_module()
    predictions = {
        "tahminler": [
            {"id": "D001", "hukum": "dogrulandi"},
            {"id": "D001", "hukum": "kismen"},
        ]
    }

    try:
        module.load_predictions(predictions)
    except ValueError as exc:
        assert "yinelenen tahmin id" in str(exc)
    else:
        raise AssertionError("yinelenen tahmin id kabul edildi")


def test_cli_metrik_dosyasi_yazar(tmp_path):
    module = load_module()
    gold = load_gold(module)
    predictions_path = tmp_path / "tahminler.json"
    output_path = tmp_path / "metrikler.json"
    predictions_path.write_text(
        json.dumps({"tahminler": list(perfect_predictions(gold).values())}),
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(GOLD),
            str(predictions_path),
            "-o",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    metrics = json.loads(output_path.read_text(encoding="utf-8"))
    assert metrics["hukum_siniflandirma"]["accuracy"] == 1.0
