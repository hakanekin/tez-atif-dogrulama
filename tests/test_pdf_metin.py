import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tez-atif-dogrulama" / "scripts" / "pdf_metin.py"


def load_module():
    spec = importlib.util.spec_from_file_location("pdf_metin", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_file_sha256(tmp_path):
    module = load_module()
    source = tmp_path / "ornek.pdf"
    source.write_bytes(b"ornek-pdf-icerigi")

    assert module.file_sha256(source) == hashlib.sha256(
        b"ornek-pdf-icerigi"
    ).hexdigest()


def test_cache_gecerli_ozet_ve_tum_sayfalari_gerektirir(tmp_path):
    module = load_module()
    digest = "a" * 64
    summary = {
        "schema_version": module.SCHEMA_VERSION,
        "cache_anahtari": module.cache_key(digest),
        "sayfa_sayisi": 2,
    }
    (tmp_path / "ozet.json").write_text(
        json.dumps(summary),
        encoding="utf-8",
    )
    (tmp_path / "sayfa_0001.txt").write_text("bir", encoding="utf-8")

    assert module.cache_is_valid(tmp_path, digest) is False

    (tmp_path / "sayfa_0002.txt").write_text("iki", encoding="utf-8")

    assert module.cache_is_valid(tmp_path, digest) is True
    assert module.cache_is_valid(tmp_path, "b" * 64) is False


def test_bozuk_ozet_cache_sayilmaz(tmp_path):
    module = load_module()
    (tmp_path / "ozet.json").write_text("{bozuk", encoding="utf-8")

    assert module.cache_is_valid(tmp_path, "a" * 64) is False


def test_cli_gecerli_cache_kullanir(tmp_path):
    module = load_module()
    source = tmp_path / "ornek.pdf"
    outdir = tmp_path / "cikti"
    outdir.mkdir()
    source.write_bytes(b"cache-test-pdf")
    digest = module.file_sha256(source)
    summary = {
        "schema_version": module.SCHEMA_VERSION,
        "cache_anahtari": module.cache_key(digest),
        "cache_kullanildi": False,
        "motor": "test-motoru",
        "sayfa_sayisi": 1,
    }
    (outdir / "ozet.json").write_text(
        json.dumps(summary),
        encoding="utf-8",
    )
    (outdir / "sayfa_0001.txt").write_text("metin", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(source), "-o", str(outdir)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "cache kullanıldı" in result.stdout
    updated = json.loads((outdir / "ozet.json").read_text(encoding="utf-8"))
    assert updated["cache_kullanildi"] is True
