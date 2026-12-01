"""01 · Conversor de los datos de la Sesión 7 al JSONL de tuning de Gemini.

Entrada : assets/train.jsonl, assets/validation.jsonl, assets/test.jsonl
Salida  : assets/gemini/train_gemini.jsonl
          assets/gemini/validation_gemini.jsonl
          assets/gemini/id_map.csv   (línea del JSONL de Gemini -> id original)

El test NO se convierte: solo se usa para comprobar que no se cuela en train/validation.

Uso:
    python 01_convert.py            # solo convierte (local)
    python 01_convert.py --upload   # convierte y sube a GCS_BUCKET
"""

import argparse
import csv
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from prompts import CATEGORIAS, PRIORIDADES, SYSTEM_PROMPT, build_target, build_user_message

BASE_DIR = Path(__file__).parent
ASSETS = BASE_DIR / "assets"
OUT_DIR = ASSETS / "gemini"
SPLITS = ["train", "validation"]


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def to_gemini(row: dict) -> dict:
    return {
        "systemInstruction": {"role": "system", "parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [
            {"role": "user", "parts": [{"text": build_user_message(row["texto"])}]},
            {"role": "model", "parts": [{"text": build_target(row)}]},
        ],
    }


def validate_rows(split: str, rows: list[dict]) -> None:
    for r in rows:
        assert r["categoria"] in CATEGORIAS, f"{split}/{r['id']}: categoría desconocida {r['categoria']!r}"
        assert r["prioridad"] in PRIORIDADES, f"{split}/{r['id']}: prioridad desconocida {r['prioridad']!r}"
        assert r["texto"].strip(), f"{split}/{r['id']}: texto vacío"


def check_no_test_leak(data: dict[str, list[dict]], test: list[dict]) -> None:
    test_ids = {r["id"] for r in test}
    test_texts = {r["texto"].strip().lower() for r in test}
    for split, rows in data.items():
        for r in rows:
            assert r["id"] not in test_ids, f"Fuga: id de test {r['id']} en {split}"
            assert r["texto"].strip().lower() not in test_texts, f"Fuga: texto de test en {split} ({r['id']})"
    print(f"OK: ninguno de los {len(test)} casos de test aparece en train/validation")


def upload(files: list[Path]) -> None:
    from google.cloud import storage

    bucket_uri = os.environ["GCS_BUCKET"].removeprefix("gs://").rstrip("/")
    bucket_name, _, prefix = bucket_uri.partition("/")
    prefix = f"{prefix}/m09-p08" if prefix else "m09-p08"

    client = storage.Client(project=os.environ["GCP_PROJECT"])
    bucket = client.bucket(bucket_name)
    for path in files:
        blob = bucket.blob(f"{prefix}/{path.name}")
        blob.upload_from_filename(str(path))
        print(f"Subido: gs://{bucket_name}/{blob.name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upload", action="store_true", help="Sube los JSONL a GCS_BUCKET")
    args = parser.parse_args()
    load_dotenv(BASE_DIR / ".env")

    data = {split: read_jsonl(ASSETS / f"{split}.jsonl") for split in SPLITS}
    test = read_jsonl(ASSETS / "test.jsonl")

    for split, rows in {**data, "test": test}.items():
        validate_rows(split, rows)
    check_no_test_leak(data, test)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    id_map = []
    outputs = []
    for split, rows in data.items():
        out_path = OUT_DIR / f"{split}_gemini.jsonl"
        with out_path.open("w", encoding="utf-8") as f:
            for line_no, row in enumerate(rows, start=1):
                f.write(json.dumps(to_gemini(row), ensure_ascii=False) + "\n")
                id_map.append({"split": split, "line": line_no, "original_id": row["id"]})
        outputs.append(out_path)
        print(f"{split}: {len(rows)} ejemplos -> {out_path.relative_to(BASE_DIR)}")

    map_path = OUT_DIR / "id_map.csv"
    with map_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["split", "line", "original_id"])
        writer.writeheader()
        writer.writerows(id_map)
    print(f"Mapa de ids -> {map_path.relative_to(BASE_DIR)}")

    if args.upload:
        upload(outputs)


if __name__ == "__main__":
    main()
