"""Prompt común para TODAS las condiciones (Qwen, Gemini base/ajustado, Claude).

Se comparte entre 01_convert.py (dataset de tuning) y 03_predict.py (inferencia),
así Gemini base y Gemini ajustado reciben exactamente las mismas instrucciones.
"""

import json

CATEGORIAS = ["acceso", "facturacion", "envio", "tecnico"]
PRIORIDADES = ["baja", "media", "alta"]

SYSTEM_PROMPT = f"""Eres un clasificador de tickets de soporte al cliente.
Lee el mensaje del cliente y devuelve SOLO un objeto JSON, sin texto adicional ni bloques de código, con esta forma:
{{"categoria": "<categoria>", "prioridad": "<prioridad>"}}

Valores permitidos:
- categoria: {", ".join(CATEGORIAS)}
- prioridad: {", ".join(PRIORIDADES)}"""


def build_user_message(texto: str) -> str:
    return f"Mensaje del cliente:\n{texto}"


def build_target(row: dict) -> str:
    """Respuesta esperada del modelo: el JSON como texto."""
    return json.dumps(
        {"categoria": row["categoria"], "prioridad": row["prioridad"]},
        ensure_ascii=False,
    )


def select_few_shot(train_rows: list[dict]) -> list[dict]:
    """Ejemplos few-shot fijos, SOLO del train: el primero de cada combinación
    categoría x prioridad (máx. 12). Determinista, para que Qwen y Claude usen los mismos."""
    chosen = {}
    for row in train_rows:
        chosen.setdefault((row["categoria"], row["prioridad"]), row)
    return [chosen[(c, p)] for c in CATEGORIAS for p in PRIORIDADES if (c, p) in chosen]


def build_messages(texto: str, few_shot: list[dict] | None = None, system: bool = True) -> list[dict]:
    """Mensajes en formato chat: [system] + pares user/assistant de ejemplo + user.

    system=False para APIs que reciben el system prompt aparte (Claude).
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] if system else []
    for ex in few_shot or []:
        messages.append({"role": "user", "content": build_user_message(ex["texto"])})
        messages.append({"role": "assistant", "content": build_target(ex)})
    messages.append({"role": "user", "content": build_user_message(texto)})
    return messages
