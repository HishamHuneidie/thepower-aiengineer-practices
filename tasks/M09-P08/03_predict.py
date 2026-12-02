"""03 · Predicciones sobre los 30 casos de test en las seis condiciones.

Condiciones:
    qwen_base      Qwen3-0.6B, solo instrucciones                    (GPU local)
    qwen_fewshot   Qwen3-0.6B, instrucciones + ejemplos del train    (GPU local)
    qwen_tuned     Qwen3-0.6B + LoRA (QWEN_ADAPTER_PATH)             (GPU local)
    gemini_base    gemini-3.1-flash-lite, solo instrucciones         (Vertex AI, INFERENCE_LOCATION)
    gemini_tuned   Gemini ajustado (GEMINI_TUNED_MODEL_ID)           (Vertex AI, INFERENCE_LOCATION)
    claude         Claude Haiku 4.5, instrucciones + ejemplos        (API de Anthropic)

Protocolo igual para todas: JSON pedido como texto, sin JSON mode ni herramientas,
sin reparación ni reintentos de formato y el mismo límite de tokens. Temperatura 0
en Qwen y Gemini; Claude no la admite (API 2026-10-21) y usa su valor por defecto.
Se guarda la respuesta original; la validación se hace en 04_evaluate.py.

Salida: assets/predictions/<condicion>.jsonl  (una línea por caso de test)

Uso:
    python 03_predict.py                              # todas las condiciones
    python 03_predict.py --only gemini_base,claude    # solo algunas
    python 03_predict.py --only claude --force        # rehace una condición desde cero

Es reanudable: los casos ya guardados se saltan (no se paga dos veces). Si una llamada
falla por red/cuota no se guarda y se vuelve a intentar en la siguiente ejecución.
"""

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from prompts import SYSTEM_PROMPT, build_messages, build_user_message, select_few_shot

BASE_DIR = Path(__file__).parent
ASSETS = BASE_DIR / "assets"
OUT_DIR = ASSETS / "predictions"
CONDITIONS = ["qwen_base", "qwen_fewshot", "qwen_tuned", "gemini_base", "gemini_tuned", "claude"]
MAX_OUTPUT_TOKENS = 256
TEMPERATURE = 0.0


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def done_ids(path: Path) -> set[str]:
    return {r["id"] for r in read_jsonl(path)} if path.exists() else set()


def append(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- Qwen (local)

class Qwen:
    def __init__(self, model_id: str):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.model_id = model_id
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        self.model = AutoModelForCausalLM.from_pretrained(model_id, dtype="auto", device_map="auto")
        self.model.eval()
        self.provider = f"local · {torch.cuda.get_device_name(0)}" if torch.cuda.is_available() else "local · CPU"

    def load_adapter(self, adapter: str) -> None:
        from peft import PeftModel

        self.model = PeftModel.from_pretrained(self.model, adapter)
        self.model.eval()
        self.model_id = f"{self.model_id} + {adapter}"

    def __call__(self, texto: str, few_shot: list[dict] | None) -> dict:
        inputs = self.tokenizer.apply_chat_template(
            build_messages(texto, few_shot),
            add_generation_prompt=True,
            enable_thinking=False,  # igual que en el entrenamiento
            return_dict=True,
            return_tensors="pt",
        ).to(self.model.device)
        start = time.perf_counter()
        with self.torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=MAX_OUTPUT_TOKENS,
                do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        latency = time.perf_counter() - start
        new_tokens = out[0][inputs["input_ids"].shape[1]:]
        return {
            "raw_output": self.tokenizer.decode(new_tokens, skip_special_tokens=True),
            "latency_s": latency,
            "input_tokens": int(inputs["input_ids"].shape[1]),
            "output_tokens": int(len(new_tokens)),
        }


# ---------------------------------------------------------------- Gemini (Vertex AI)

class Gemini:
    def __init__(self, model_id: str):
        from google import genai
        from google.genai import types

        self.model_id = model_id
        location = os.environ["INFERENCE_LOCATION"]
        self.provider = f"Vertex AI · {location}"
        self.client = genai.Client(vertexai=True, project=os.environ["GCP_PROJECT"], location=location)
        # Misma configuración e instrucciones para Gemini base y ajustado.
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=TEMPERATURE,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL),
        )

    def __call__(self, texto: str, few_shot: list[dict] | None) -> dict:
        start = time.perf_counter()
        resp = self.client.models.generate_content(
            model=self.model_id, contents=build_user_message(texto), config=self.config
        )
        latency = time.perf_counter() - start
        usage = resp.usage_metadata
        return {
            "raw_output": resp.text,
            "latency_s": latency,
            "input_tokens": usage.prompt_token_count if usage else None,
            "output_tokens": usage.candidates_token_count if usage else None,
            "thinking_tokens": usage.thoughts_token_count if usage else None,
            "finish_reason": str(resp.candidates[0].finish_reason) if resp.candidates else None,
            "model_version": resp.model_version,
        }


# ---------------------------------------------------------------- Claude (Anthropic)

class Claude:
    def __init__(self, model_id: str):
        import anthropic

        self.model_id = model_id
        self.provider = "Anthropic API"
        self.client = anthropic.Anthropic(max_retries=0)

    def __call__(self, texto: str, few_shot: list[dict] | None) -> dict:
        # Sin `temperature`: desde la versión de API 2026-10-21 (SDK anthropic 2.x) el parámetro
        # ya no existe y Claude usa su muestreo por defecto. Es la única diferencia de protocolo.
        start = time.perf_counter()
        resp = self.client.messages.create(
            model=self.model_id,
            system=SYSTEM_PROMPT,
            messages=build_messages(texto, few_shot, system=False),
            max_tokens=MAX_OUTPUT_TOKENS,
        )
        latency = time.perf_counter() - start
        return {
            "raw_output": "".join(b.text for b in resp.content if b.type == "text"),
            "latency_s": latency,
            "input_tokens": resp.usage.input_tokens,
            "output_tokens": resp.usage.output_tokens,
            "finish_reason": resp.stop_reason,
            "model_version": resp.model,
        }


# ---------------------------------------------------------------- main

def run_condition(name: str, predictor, few_shot: list[dict] | None, test: list[dict], force: bool) -> None:
    path = OUT_DIR / f"{name}.jsonl"
    if force and path.exists():
        path.unlink()
    already = done_ids(path)
    pending = [r for r in test if r["id"] not in already]
    print(f"\n[{name}] {predictor.model_id} · {predictor.provider} · pendientes {len(pending)}/{len(test)}")

    errors = 0
    for row in pending:
        try:
            result = predictor(row["texto"], few_shot)
        except Exception as exc:  # red, cuota, permisos... no se guarda: se reintenta en otra ejecución
            errors += 1
            print(f"  {row['id']}: ERROR {type(exc).__name__}: {exc}")
            continue
        append(path, {
            "id": row["id"],
            "condition": name,
            "model": predictor.model_id,
            "provider": predictor.provider,
            "few_shot_ids": [ex["id"] for ex in few_shot] if few_shot else [],
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **result,
        })
        print(f"  {row['id']}: {result['latency_s']:.2f}s  {result['raw_output']!r:.80}")
    if errors:
        print(f"  {errors} llamadas fallidas: vuelve a ejecutar para completarlas")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default=",".join(CONDITIONS), help="Condiciones separadas por comas")
    parser.add_argument("--force", action="store_true", help="Borra y rehace las condiciones elegidas")
    args = parser.parse_args()
    selected = [c.strip() for c in args.only.split(",") if c.strip()]
    unknown = set(selected) - set(CONDITIONS)
    if unknown:
        raise SystemExit(f"Condiciones desconocidas: {unknown}. Válidas: {CONDITIONS}")

    load_dotenv(BASE_DIR / ".env")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    test = read_jsonl(ASSETS / "test.jsonl")
    few_shot = select_few_shot(read_jsonl(ASSETS / "train.jsonl"))
    print(f"Test: {len(test)} casos · few-shot: {len(few_shot)} ejemplos del train ({', '.join(e['id'] for e in few_shot)})")

    if any(c.startswith("qwen") for c in selected):
        qwen = Qwen(os.environ.get("QWEN_MODEL_ID", "Qwen/Qwen3-0.6B"))
        if "qwen_base" in selected:
            run_condition("qwen_base", qwen, None, test, args.force)
        if "qwen_fewshot" in selected:
            run_condition("qwen_fewshot", qwen, few_shot, test, args.force)
        if "qwen_tuned" in selected:
            qwen.load_adapter(os.environ["QWEN_ADAPTER_PATH"])
            run_condition("qwen_tuned", qwen, None, test, args.force)

    if "gemini_base" in selected:
        run_condition("gemini_base", Gemini(os.environ["GEMINI_MODEL_ID"]), None, test, args.force)
    if "gemini_tuned" in selected:
        run_condition("gemini_tuned", Gemini(os.environ["GEMINI_TUNED_MODEL_ID"]), None, test, args.force)
    if "claude" in selected:
        run_condition("claude", Claude(os.environ["CLAUDE_MODEL_ID"]), few_shot, test, args.force)

    print(f"\nPredicciones en {OUT_DIR.relative_to(BASE_DIR)}/")


if __name__ == "__main__":
    main()
