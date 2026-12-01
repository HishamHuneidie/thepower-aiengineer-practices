"""02 · Fine-tuning supervisado de Gemini en Vertex AI (Gemini Enterprise Agent Platform).

Lanza el trabajo con los JSONL subidos por `01_convert.py --upload`, guarda el id del
trabajo nada más crearlo y espera a que termine para guardar el modelo/endpoint ajustado.

Evidencias -> assets/evidence/tuning_job.json  (fuera de results/, que está en .gitignore)

Uso:
    python 02_tune.py                      # lanza un trabajo nuevo y espera
    python 02_tune.py --epochs 3           # fija las épocas (por defecto: las del proveedor)
    python 02_tune.py --resume             # NO lanza nada: sigue el trabajo guardado en la evidencia
    python 02_tune.py --new                # fuerza otro trabajo aunque ya exista uno guardado
"""

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).parent
EVIDENCE_DIR = BASE_DIR / "assets" / "evidence"
EVIDENCE_FILE = EVIDENCE_DIR / "tuning_job.json"
GCS_PREFIX = "m09-p08"
DISPLAY_NAME = "m09-p08-tickets"
POLL_SECONDS = 60


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_evidence(job: types.TuningJob, extra: dict) -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        **extra,
        "saved_at": now(),
        "job_name": job.name,
        "state": str(job.state),
        "tuned_model": job.tuned_model.model_dump(mode="json", exclude_none=True) if job.tuned_model else None,
        "raw_job": job.model_dump(mode="json", exclude_none=True),
    }
    EVIDENCE_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def launch(client: genai.Client, base_model: str, bucket: str, epochs: int | None) -> types.TuningJob:
    train_uri = f"{bucket}/{GCS_PREFIX}/train_gemini.jsonl"
    val_uri = f"{bucket}/{GCS_PREFIX}/validation_gemini.jsonl"
    print(f"Modelo base : {base_model}\nTrain       : {train_uri}\nValidación  : {val_uri}")

    config = types.CreateTuningJobConfig(
        tuned_model_display_name=DISPLAY_NAME,
        validation_dataset=types.TuningValidationDataset(gcs_uri=val_uri),
    )
    if epochs:
        config.epoch_count = epochs

    return client.tunings.tune(
        base_model=base_model,
        training_dataset=types.TuningDataset(gcs_uri=train_uri),
        config=config,
    )


def wait(client: genai.Client, job: types.TuningJob, extra: dict) -> types.TuningJob:
    print("Esperando a que termine (puede tardar bastante; Ctrl+C es seguro, luego usa --resume)...")
    while not job.has_ended:
        time.sleep(POLL_SECONDS)
        job = client.tunings.get(name=job.name)
        print(f"[{now()}] {job.state}")
        save_evidence(job, extra)
    return job


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=None)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--resume", action="store_true", help="Sigue el trabajo guardado, sin lanzar otro")
    group.add_argument("--new", action="store_true", help="Lanza otro trabajo aunque ya haya uno guardado")
    args = parser.parse_args()
    load_dotenv(BASE_DIR / ".env")

    project = os.environ["GCP_PROJECT"]
    location = os.environ["TUNING_LOCATION"]
    base_model = os.environ["GEMINI_MODEL_ID"]
    bucket = os.environ["GCS_BUCKET"].rstrip("/")
    client = genai.Client(vertexai=True, project=project, location=location)

    previous = json.loads(EVIDENCE_FILE.read_text(encoding="utf-8")) if EVIDENCE_FILE.exists() else None

    if args.resume:
        if not previous:
            raise SystemExit(f"No hay trabajo guardado en {EVIDENCE_FILE}")
        job = client.tunings.get(name=previous["job_name"])
        extra = {k: previous[k] for k in ("project", "tuning_location", "base_model", "epochs", "launched_at")}
    else:
        if previous and not args.new:
            raise SystemExit(
                f"Ya hay un trabajo guardado ({previous['job_name']}). "
                "Usa --resume para seguirlo o --new para lanzar otro (cuesta dinero)."
            )
        extra = {
            "project": project,
            "tuning_location": location,
            "base_model": base_model,
            "epochs": args.epochs,
            "launched_at": now(),
        }
        job = launch(client, base_model, bucket, args.epochs)
        save_evidence(job, extra)
        print(f"Trabajo creado: {job.name}  (guardado en {EVIDENCE_FILE.relative_to(BASE_DIR)})")

    job = wait(client, job, extra)
    save_evidence(job, {**extra, "finished_at": now()})

    if not job.has_succeeded:
        raise SystemExit(f"El trabajo terminó en estado {job.state}: {job.error}")

    print("\nEntrenamiento completado.")
    print(f"  Modelo   : {job.tuned_model.model}")
    print(f"  Endpoint : {job.tuned_model.endpoint}")
    print(f"\nPon en .env -> GEMINI_TUNED_MODEL_ID={job.tuned_model.model}")


if __name__ == "__main__":
    main()
