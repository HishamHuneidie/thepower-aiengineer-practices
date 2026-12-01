# Fine-tuning LoRA de Qwen (modelo abierto)

Datos sacados de [`assets/evidence/qwen_tuning.json`](assets/evidence/qwen_tuning.json), que genera `02b_tune_qwen.py`.

Se entrena con **los mismos datos y el mismo prompt que Gemini** (`prompts.py`), para que la comparación sea justa. El adaptador de la Sesión 7 (`qwen3-technova-lora`) no se reutiliza porque se entrenó con otro dataset (preguntas y respuestas de TechNova), no con estos tickets.

## Entrenamiento

| Campo | Valor |
|---|---|
| Proveedor / hardware | Local · NVIDIA GeForce RTX 5070 Ti Laptop GPU (12 GB) |
| Modelo base | `Qwen/Qwen3-0.6B` |
| Método | LoRA (PEFT) con `trl.SFTTrainer`; loss solo sobre la respuesta JSON |
| Adaptador publicado | [`hhuneidie/qwen3-tickets-lora`](https://huggingface.co/hhuneidie/qwen3-tickets-lora) (repo privado) |
| Train / validación | 192 / 30 ejemplos (mismos que Gemini; el test no se usa) |
| Tiempo de entrenamiento | 20 s |
| Coste de entrenar | Sin coste de proveedor: GPU propia (solo electricidad, no medida) |

## Configuración

| Parámetro | Valor |
|---|---|
| LoRA `r` / `alpha` | 8 / 16 |
| Capas | `q_proj`, `k_proj`, `v_proj`, `o_proj` |
| Épocas | 3 |
| Batch | 4 |
| Learning rate | 1e-4 |
| `max_length` | 512 |
| Thinking | Desactivado (`enable_thinking=False`), igual que en inferencia |
| Semilla | 42 |

## Métricas por época (validación)

La "precisión" es la precisión por token sobre la respuesta, no el acierto de categoría o prioridad: eso se mide aparte sobre el test en `04_evaluate.py`.

| Época | Loss validación | Precisión por token (validación) |
|---|---|---|
| 1 | 0,063 | 97,0 % |
| 2 | 0,072 | 97,4 % |
| 3 | **0,060** | **98,0 %** |

Loss media de entrenamiento: 0,058. Con solo 3 épocas no se ve el sobreajuste claro que apareció en Gemini (40 épocas por defecto): la loss de validación termina en su mínimo.

## Captura

![Terminal de 02b_tune_qwen.py](assets/evidence/07_terminal_02b_tune_qwen.webp)
