"""02b · Fine-tuning LoRA de Qwen3-0.6B con los mismos datos que Gemini.

Usa exactamente el mismo train (192) y validación (30) que 02_tune.py, y el mismo prompt
(prompts.py). El test NO se toca.

Entrada : assets/train.jsonl, assets/validation.jsonl
Salida  : results/qwen-lora/          adaptador final (ignorado por git)
          assets/evidence/qwen_tuning.json   configuración, hardware y métricas
          Hugging Face: QWEN_ADAPTER_PATH (repo privado), si hay HF_TOKEN

Uso:
    python 02b_tune_qwen.py
"""

import json
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
from datasets import Dataset
from dotenv import load_dotenv
from huggingface_hub import HfApi
from peft import LoraConfig
from transformers import AutoTokenizer
from trl import SFTConfig, SFTTrainer

from prompts import build_messages, build_target

BASE_DIR = Path(__file__).parent
ASSETS = BASE_DIR / "assets"
OUTPUT_DIR = BASE_DIR / "results" / "qwen-lora-checkpoints"
FINAL_DIR = BASE_DIR / "results" / "qwen-lora"
EVIDENCE_FILE = ASSETS / "evidence" / "qwen_tuning.json"

LORA = {"r": 8, "lora_alpha": 16, "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj"]}
TRAIN = {"num_train_epochs": 3, "per_device_train_batch_size": 4, "learning_rate": 1e-4, "seed": 42}


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def to_prompt_completion(rows: list[dict], tokenizer) -> Dataset:
    """Prompt con la plantilla de chat de Qwen (sin thinking), igual que en inferencia.

    La loss solo se calcula sobre la completion (el JSON), no sobre el prompt.
    """
    data = {"prompt": [], "completion": []}
    for row in rows:
        prompt = tokenizer.apply_chat_template(
            build_messages(row["texto"]),
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        data["prompt"].append(prompt)
        data["completion"].append(build_target(row))
    return Dataset.from_dict(data)


def hardware() -> str:
    if torch.cuda.is_available():
        return f"GPU local: {torch.cuda.get_device_name(0)}"
    if torch.backends.mps.is_available():
        return "Apple MPS local"
    return f"CPU local: {platform.processor() or platform.machine()}"


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    model_id = os.environ.get("QWEN_MODEL_ID", "Qwen/Qwen3-0.6B")
    hf_repo = os.environ.get("QWEN_ADAPTER_PATH")
    hf_token = os.environ.get("HF_TOKEN")

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    train = to_prompt_completion(read_jsonl(ASSETS / "train.jsonl"), tokenizer)
    validation = to_prompt_completion(read_jsonl(ASSETS / "validation.jsonl"), tokenizer)
    print(f"Modelo base: {model_id}  ·  train={len(train)}  validación={len(validation)}  ·  {hardware()}")

    config = SFTConfig(
        output_dir=str(OUTPUT_DIR),
        per_device_eval_batch_size=4,
        max_length=512,
        eos_token="<|im_end|>",
        completion_only_loss=True,
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=5,
        report_to="none",
        **TRAIN,
    )
    trainer = SFTTrainer(
        model=model_id,
        train_dataset=train,
        eval_dataset=validation,
        peft_config=LoraConfig(**LORA, task_type="CAUSAL_LM"),
        processing_class=tokenizer,
        args=config,
    )

    started = time.perf_counter()
    train_result = trainer.train()
    train_seconds = time.perf_counter() - started
    eval_result = trainer.evaluate()  # validación, nunca test

    trainer.save_model(str(FINAL_DIR))
    tokenizer.save_pretrained(str(FINAL_DIR))
    print(f"\nAdaptador guardado en {FINAL_DIR.relative_to(BASE_DIR)}")
    print(f"Loss validación: {eval_result['eval_loss']:.4f}  ·  "
          f"precisión por token (validación): {eval_result.get('eval_mean_token_accuracy', float('nan')):.2%}  ·  "
          f"tiempo de entrenamiento: {train_seconds:.0f}s")

    uploaded = False
    if hf_repo and hf_token:
        api = HfApi(token=hf_token)
        api.create_repo(repo_id=hf_repo, private=True, exist_ok=True)
        api.upload_folder(folder_path=str(FINAL_DIR), repo_id=hf_repo)
        uploaded = True
        print(f"Subido a Hugging Face: {hf_repo}")
    else:
        print("No se sube a Hugging Face: faltan QWEN_ADAPTER_PATH o HF_TOKEN en .env")

    EVIDENCE_FILE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_FILE.write_text(json.dumps({
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "base_model": model_id,
        "hardware": hardware(),
        "hf_repo": hf_repo if uploaded else None,
        "train_examples": len(train),
        "validation_examples": len(validation),
        "lora": LORA,
        "training": {**TRAIN, "max_length": 512, "completion_only_loss": True},
        "train_seconds": round(train_seconds, 1),
        "train_metrics": train_result.metrics,
        "validation_metrics": eval_result,
        "log_history": trainer.state.log_history,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Evidencia guardada en {EVIDENCE_FILE.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
