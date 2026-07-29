#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gold doğrulama kayıtları ile tahminleri karşılaştırıp metrik üretir."""
import argparse
from collections import Counter
import json
import sys


LABELS = (
    "dogrulandi",
    "kismen",
    "bulunamadi_yeterli_tarandi",
    "arama_yetersiz",
    "erisilemedi",
    "genel-atif",
)


def safe_div(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def prf(true_positive, false_positive, false_negative):
    precision = safe_div(true_positive, true_positive + false_positive)
    recall = safe_div(true_positive, true_positive + false_negative)
    f1 = safe_div(2 * precision * recall, precision + recall)
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": true_positive,
        "fp": false_positive,
        "fn": false_negative,
    }


def expand_gold(document):
    records = []
    seen_ids = set()
    for group in document.get("gruplar", []):
        count = group["adet"]
        prefix = group["id_on_eki"]
        page_start = group.get("basili_sayfa_baslangici")
        for index in range(1, count + 1):
            record_id = f"{prefix}{index:03d}"
            if record_id in seen_ids:
                raise ValueError(f"yinelenen gold id: {record_id}")
            seen_ids.add(record_id)
            records.append({
                "id": record_id,
                "beklenen_hukum": group["beklenen_hukum"],
                "kaynak_eslesmesi_bekleniyor": group[
                    "kaynak_eslesmesi_bekleniyor"
                ],
                "basili_sayfa": (
                    str(page_start + index - 1)
                    if page_start is not None
                    else None
                ),
            })
    if not records:
        raise ValueError("gold veri kümesi boş")
    return records


def load_predictions(document):
    records = document.get("tahminler", []) if isinstance(document, dict) else document
    predictions = {}
    for record in records:
        record_id = record["id"]
        if record_id in predictions:
            raise ValueError(f"yinelenen tahmin id: {record_id}")
        predictions[record_id] = record
    return predictions


def detection_metrics(gold_by_id, predictions):
    gold_ids = set(gold_by_id)
    predicted_ids = set(predictions)
    return prf(
        len(gold_ids & predicted_ids),
        len(predicted_ids - gold_ids),
        len(gold_ids - predicted_ids),
    )


def classification_metrics(gold_by_id, predictions):
    labels = sorted(
        set(LABELS)
        | {record["beklenen_hukum"] for record in gold_by_id.values()}
        | {
            record.get("hukum")
            for record in predictions.values()
            if record.get("hukum")
        }
    )
    per_label = {}
    confusion = Counter()
    correct = 0
    for record_id, gold in gold_by_id.items():
        expected = gold["beklenen_hukum"]
        predicted = predictions.get(record_id, {}).get("hukum", "tahmin_yok")
        confusion[(expected, predicted)] += 1
        correct += expected == predicted
    for record_id, prediction in predictions.items():
        if record_id not in gold_by_id and prediction.get("hukum"):
            confusion[("gold_yok", prediction["hukum"])] += 1

    for label in labels:
        tp = confusion[(label, label)]
        fp = sum(
            count
            for (expected, predicted), count in confusion.items()
            if predicted == label and expected != label
        )
        fn = sum(
            count
            for (expected, predicted), count in confusion.items()
            if expected == label and predicted != label
        )
        per_label[label] = prf(tp, fp, fn)

    active = [
        metrics
        for label, metrics in per_label.items()
        if any(gold["beklenen_hukum"] == label for gold in gold_by_id.values())
    ]
    macro_f1 = safe_div(sum(item["f1"] for item in active), len(active))
    return {
        "accuracy": round(safe_div(correct, len(gold_by_id)), 4),
        "macro_f1": round(macro_f1, 4),
        "siniflar": per_label,
        "karisiklik_matrisi": {
            f"{expected} -> {predicted}": count
            for (expected, predicted), count in sorted(confusion.items())
        },
    }


def reference_metrics(gold_by_id, predictions):
    tp = fp = fn = tn = 0
    for record_id, gold in gold_by_id.items():
        expected = gold["kaynak_eslesmesi_bekleniyor"]
        predicted = bool(predictions.get(record_id, {}).get("kaynak_eslesti", False))
        if expected and predicted:
            tp += 1
        elif not expected and predicted:
            fp += 1
        elif expected and not predicted:
            fn += 1
        else:
            tn += 1
    metrics = prf(tp, fp, fn)
    metrics["tn"] = tn
    return metrics


def printed_page_accuracy(gold_by_id, predictions):
    eligible = [
        (record_id, gold)
        for record_id, gold in gold_by_id.items()
        if gold["basili_sayfa"] is not None
    ]
    correct = sum(
        str(predictions.get(record_id, {}).get("basili_sayfa")) == gold["basili_sayfa"]
        for record_id, gold in eligible
    )
    return {
        "accuracy": round(safe_div(correct, len(eligible)), 4),
        "dogru": correct,
        "degerlendirilen": len(eligible),
    }


def evaluate(gold_records, predictions):
    gold_by_id = {record["id"]: record for record in gold_records}
    distribution = Counter(record["beklenen_hukum"] for record in gold_records)
    return {
        "schema_version": 1,
        "gold_kayit_sayisi": len(gold_records),
        "tahmin_kayit_sayisi": len(predictions),
        "sinif_dagilimi": dict(sorted(distribution.items())),
        "atif_yakalama": detection_metrics(gold_by_id, predictions),
        "hukum_siniflandirma": classification_metrics(gold_by_id, predictions),
        "kaynak_eslestirme": reference_metrics(gold_by_id, predictions),
        "basili_sayfa": printed_page_accuracy(gold_by_id, predictions),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("gold")
    parser.add_argument("tahminler")
    parser.add_argument("-o", "--out", default=None)
    args = parser.parse_args()

    try:
        gold_document = json.load(open(args.gold, encoding="utf-8"))
        prediction_document = json.load(open(args.tahminler, encoding="utf-8"))
        result = evaluate(
            expand_gold(gold_document),
            load_predictions(prediction_document),
        )
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        print(f"HATA: {exc}", file=sys.stderr)
        return 1

    output = json.dumps(result, ensure_ascii=False, indent=1)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(output)
        print(f"{result['gold_kayit_sayisi']} gold kayıt → {args.out}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
