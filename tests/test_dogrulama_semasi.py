import copy
import json
from pathlib import Path

import jsonschema
import pytest


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = (
    ROOT
    / "tez-atif-dogrulama"
    / "schemas"
    / "dogrulama-kaydi.schema.json"
)
EXAMPLE_PATH = (
    ROOT
    / "tez-atif-dogrulama"
    / "references"
    / "dogrulama-kaydi-ornek.json"
)


def load_documents():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    example = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
    return schema, example


def test_schema_gecerli_ve_ornek_uyumlu():
    schema, example = load_documents()

    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator(schema).validate(example)


def test_olumlu_hukum_kanit_gerektirir():
    schema, example = load_documents()
    example["hukum"] = "dogrulandi"
    example["kanitlar"] = []

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(schema).validate(example)


@pytest.mark.parametrize(
    ("verdict", "search_is_sufficient"),
    [
        ("bulunamadi_yeterli_tarandi", False),
        ("arama_yetersiz", True),
    ],
)
def test_bulunamama_hukmu_arama_yeterliligiyle_tutarli_olmali(
    verdict,
    search_is_sufficient,
):
    schema, example = load_documents()
    record = copy.deepcopy(example)
    record["hukum"] = verdict
    record["arama"]["yeterli"] = search_is_sufficient
    record["kanitlar"] = []

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(schema).validate(record)
