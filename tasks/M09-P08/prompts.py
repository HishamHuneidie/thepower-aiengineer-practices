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


def build_messages(texto: str) -> list[dict]:
    """Mensajes system + user en formato chat (Qwen y Claude)."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_message(texto)},
    ]


def build_target(row: dict) -> str:
    """Respuesta esperada del modelo: el JSON como texto."""
    return json.dumps(
        {"categoria": row["categoria"], "prioridad": row["prioridad"]},
        ensure_ascii=False,
    )
