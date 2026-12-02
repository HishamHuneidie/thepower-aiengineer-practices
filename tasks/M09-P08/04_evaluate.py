"""04 · Evaluación de las seis condiciones con el mismo validador.

Lee assets/test.jsonl (gold) y assets/predictions/<condicion>.jsonl (respuestas originales).

Validador estricto, igual para todas las condiciones (sin reparación):
    - JSON válido   : json.loads(raw_output) funciona, es un objeto y tiene "categoria" y "prioridad".
                      Un bloque ```json ... ``` o texto extra alrededor NO es JSON válido.
    - Esquema válido: JSON válido, solo esas dos claves y valores dentro de los permitidos.
    - Categoría / prioridad correctas: solo cuentan si el JSON es válido.
Denominador siempre = 30 casos de test: una predicción ausente o no interpretable es un error.

Coste: los proveedores no devuelven coste en la respuesta, solo tokens. Si rellenas PRICES con
el precio oficial (USD por millón de tokens) se calcula una estimación; si no, sale "n/d".

Salida:
    assets/evaluation/summary.md     tabla de seis condiciones (para el README)
    assets/evaluation/summary.json   mismas métricas en JSON
    assets/evaluation/per_case.csv   resultado caso a caso, con la respuesta original

Uso:
    python 04_evaluate.py
"""

import csv
import json
from pathlib import Path
from statistics import mean, median

from prompts import CATEGORIAS, PRIORIDADES

BASE_DIR = Path(__file__).parent
ASSETS = BASE_DIR / "assets"
PRED_DIR = ASSETS / "predictions"
OUT_DIR = ASSETS / "evaluation"

CONDITIONS = {
    "qwen_base": "Qwen base",
    "qwen_fewshot": "Qwen few-shot",
    "qwen_tuned": "Qwen ajustado (LoRA)",
    "gemini_base": "Gemini base",
    "gemini_tuned": "Gemini ajustado",
    "claude": "Claude Haiku 4.5 + few-shot",
}

# Precio de inferencia en USD por 1M tokens (entrada, salida). None = no disponible -> "n/d".
# Solo precios oficiales (consultados el 2 dic 2026):
#   Gemini: https://cloud.google.com/vertex-ai/generative-ai/pricing  (Gemini 3.1 Flash-Lite, texto)
#     - Región global: 0,25 / 1,50. Región NO global (nuestro endpoint `eu`): 0,275 / 1,65.
#     - Modelo ajustado: "el precio de la predicción del endpoint del modelo ajustado será 1,5 veces
#       superior al del modelo base en regiones no globales" -> 0,4125 / 2,475 en `eu`.
#   Claude Haiku 4.5: precio público de Anthropic, 1 / 5.
PRICES = {
    "qwen_base": (0.0, 0.0),        # GPU propia: sin coste de proveedor
    "qwen_fewshot": (0.0, 0.0),
    "qwen_tuned": (0.0, 0.0),
    "gemini_base": (0.275, 1.65),   # gemini-3.1-flash-lite, región no global (eu)
    "gemini_tuned": (0.4125, 2.475),  # 1,5 x base en región no global (eu)
    "claude": (1.00, 5.00),         # claude-haiku-4-5
}


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def validate(raw: str | None) -> tuple[dict | None, bool, bool]:
    """Devuelve (objeto, json_valido, esquema_valido). Sin limpiar ni reparar nada."""
    if not raw:
        return None, False, False
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return None, False, False
    if not isinstance(obj, dict) or "categoria" not in obj or "prioridad" not in obj:
        return None, False, False
    schema_ok = (
        set(obj) == {"categoria", "prioridad"}
        and obj["categoria"] in CATEGORIAS
        and obj["prioridad"] in PRIORIDADES
    )
    return obj, True, schema_ok


def pct(n: int, total: int) -> float:
    return 100.0 * n / total if total else 0.0


def avg(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return mean(values) if values else None


def evaluate(name: str, test: list[dict]) -> tuple[dict, list[dict]]:
    path = PRED_DIR / f"{name}.jsonl"
    preds = {r["id"]: r for r in read_jsonl(path)} if path.exists() else {}
    total = len(test)
    rows = []
    for gold in test:
        pred = preds.get(gold["id"])
        raw = pred["raw_output"] if pred else None
        obj, json_ok, schema_ok = validate(raw)
        cat_ok = json_ok and obj["categoria"] == gold["categoria"]
        prio_ok = json_ok and obj["prioridad"] == gold["prioridad"]
        rows.append({
            "condition": name,
            "id": gold["id"],
            "gold_categoria": gold["categoria"],
            "gold_prioridad": gold["prioridad"],
            "pred_categoria": obj["categoria"] if obj else "",
            "pred_prioridad": obj["prioridad"] if obj else "",
            "json_valido": json_ok,
            "esquema_valido": schema_ok,
            "categoria_ok": cat_ok,
            "prioridad_ok": prio_ok,
            "ambas_ok": cat_ok and prio_ok,
            "latency_s": pred.get("latency_s") if pred else None,
            "raw_output": raw if raw is not None else "<sin predicción>",
        })

    records = [preds[g["id"]] for g in test if g["id"] in preds]
    latencies = [r["latency_s"] for r in records]
    in_tok = [r.get("input_tokens") for r in records]
    out_tok = [r.get("output_tokens") for r in records]
    think_tok = [r.get("thinking_tokens") for r in records]

    cost = None
    price = PRICES.get(name)
    if price is not None and all(v is not None for v in in_tok + out_tok):
        cost = (sum(in_tok) * price[0] + sum(out_tok) * price[1]) / 1_000_000

    summary = {
        "condition": name,
        "label": CONDITIONS[name],
        "model": records[0]["model"] if records else None,
        "provider": records[0]["provider"] if records else None,
        "cases": total,
        "predictions": len(records),
        "json_valido_pct": pct(sum(r["json_valido"] for r in rows), total),
        "esquema_valido_pct": pct(sum(r["esquema_valido"] for r in rows), total),
        "categoria_pct": pct(sum(r["categoria_ok"] for r in rows), total),
        "prioridad_pct": pct(sum(r["prioridad_ok"] for r in rows), total),
        "ambas_pct": pct(sum(r["ambas_ok"] for r in rows), total),
        "latency_mean_s": avg(latencies),
        "latency_median_s": median(latencies) if latencies else None,
        "input_tokens_mean": avg(in_tok),
        "output_tokens_mean": avg(out_tok),
        "thinking_tokens_mean": avg(think_tok),
        "input_tokens_total": sum(v for v in in_tok if v is not None),
        "output_tokens_total": sum(v for v in out_tok if v is not None),
        "cost_usd_30_cases": cost,
    }
    return summary, rows


def fmt(value, spec: str, none: str = "n/d") -> str:
    return none if value is None else format(value, spec)


def markdown_table(summaries: list[dict]) -> str:
    header = (
        "| Condición | Proveedor / hardware | JSON válido | Esquema válido | Categoría | Prioridad | Ambas "
        "| Latencia media (s) | Tokens entrada (media) | Tokens salida (media) | Coste predicción 30 casos (USD) |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|\n"
    )
    lines = []
    for s in summaries:
        cost = s["cost_usd_30_cases"]
        cost_txt = "0 (GPU propia)" if cost == 0 else fmt(cost, ".5f")
        lines.append(
            f"| {s['label']} | {s['provider'] or 'n/d'} "
            f"| {s['json_valido_pct']:.1f} % | {s['esquema_valido_pct']:.1f} % "
            f"| {s['categoria_pct']:.1f} % | {s['prioridad_pct']:.1f} % | {s['ambas_pct']:.1f} % "
            f"| {fmt(s['latency_mean_s'], '.2f')} | {fmt(s['input_tokens_mean'], '.0f')} "
            f"| {fmt(s['output_tokens_mean'], '.1f')} | {cost_txt} |"
        )
    return header + "\n".join(lines) + "\n"


def main() -> None:
    test = read_jsonl(ASSETS / "test.jsonl")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    summaries, all_rows = [], []
    for name in CONDITIONS:
        summary, rows = evaluate(name, test)
        summaries.append(summary)
        all_rows.extend(rows)
        if summary["predictions"] < len(test):
            print(f"AVISO {name}: {summary['predictions']}/{len(test)} predicciones; las que faltan cuentan como error")

    table = markdown_table(summaries)
    (OUT_DIR / "summary.md").write_text(
        f"Evaluación sobre {len(test)} casos de test. Porcentajes sobre los {len(test)} casos; "
        "respuestas no interpretables cuentan como error.\n\n" + table,
        encoding="utf-8",
    )
    (OUT_DIR / "summary.json").write_text(json.dumps(summaries, indent=2, ensure_ascii=False), encoding="utf-8")
    with (OUT_DIR / "per_case.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)

    print(table)
    print(f"Resultados en {OUT_DIR.relative_to(BASE_DIR)}/ (summary.md, summary.json, per_case.csv)")


if __name__ == "__main__":
    main()
