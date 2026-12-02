# Proyecto 8 · Modelos closed-source: Gemini + Claude

Fine-tuning real de **Gemini 3.1 Flash-Lite** en Google Cloud, comparado con **Qwen3-0.6B** (base, few-shot y LoRA) y con **Claude Haiku 4.5** sin ajustar. Las seis condiciones se evalúan sobre los mismos 30 casos de test y con el mismo validador.

**Tarea:** clasificar tickets de soporte y devolver `{"categoria": ..., "prioridad": ...}`.

- Categorías: `acceso`, `facturacion`, `envio`, `tecnico`.
- Prioridades: `baja`, `media`, `alta`.
- Datos: 192 ejemplos de train, 30 de validación y 30 de test (`assets/*.jsonl`).

Detalle de cada entrenamiento:

- [README-finetuning-gemini.md](README-finetuning-gemini.md): trabajo de tuning, configuración, puntos de control, coste real y capturas.
- [README-finetuning-qwen.md](README-finetuning-qwen.md): LoRA local, configuración, métricas y captura.

## Resultado: tabla de seis condiciones

30 casos de test. Porcentajes sobre los 30 casos; una respuesta no interpretable cuenta como error.

| Condición | Proveedor / hardware | JSON válido | Esquema válido | Categoría | Prioridad | Ambas | Latencia media (s) | Tokens entrada (media) | Tokens salida (media) | Coste predicción 30 casos (USD) |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen base | Local · RTX 5070 Ti Laptop | 3,3 % | 3,3 % | 3,3 % | 0,0 % | 0,0 % | 0,24 | 124 | 18,9 | 0 (GPU propia) |
| Qwen few-shot | Local · RTX 5070 Ti Laptop | 100 % | 100 % | 43,3 % | 40,0 % | 23,3 % | 0,19 | 698 | 15,9 | 0 (GPU propia) |
| Qwen ajustado (LoRA) | Local · RTX 5070 Ti Laptop | 100 % | 100 % | 63,3 % | 63,3 % | 50,0 % | 0,29 | 124 | 15,6 | 0 (GPU propia) |
| Gemini base | Vertex AI · `eu` | 100 % | 100 % | 90,0 % | 73,3 % | 73,3 % | 0,64 | 103 | 14,4 | 0,00156 (est.) |
| **Gemini ajustado** | Vertex AI · `eu` | 100 % | 100 % | **100 %** | **86,7 %** | **86,7 %** | 0,97 | 103 | 14,5 | 0,00235 (est.) |
| Claude Haiku 4.5 + few-shot | Anthropic API | 100 % | 100 % | 86,7 % | **86,7 %** | **86,7 %** | 0,54 | 729 | 18,5 | 0,02464 (est.) |

Datos completos:

- [`assets/evaluation/summary.md`](assets/evaluation/summary.md) y [`summary.json`](assets/evaluation/summary.json): las métricas de la tabla.
- [`assets/evaluation/per_case.csv`](assets/evaluation/per_case.csv): resultado caso a caso con la respuesta original.
- [`assets/predictions/`](assets/predictions/): las respuestas originales de cada condición.

![Salida de 04_evaluate.py](assets/evidence/11_terminal_04_evaluate.webp)

## Costes

El coste de entrenar y el de predecir se presentan por separado.

### Entrenar

| Modelo | Dónde | Coste | Fuente |
|---|---|---|---|
| Gemini 3.1 Flash-Lite (tuning supervisado) | Vertex AI · `europe-west4` | **2,36 €** (862.240 tokens de entrenamiento) | **Real**: Facturación de Google Cloud, SKU *Gemini 3.1 Flash Lite tuning* |
| Qwen3-0.6B (LoRA) | GPU local RTX 5070 Ti Laptop · 20 s | Sin coste de proveedor (electricidad no medida) | `assets/evidence/qwen_tuning.json` |

### Predecir

- **Gemini:** Facturación no desglosa las 60 llamadas porque valen menos de medio céntimo; solo aparece el SKU del tuning (ver `assets/evidence/13_facturacion_1_2_dic.webp`). Por eso el coste de la tabla es una **estimación**: tokens reales devueltos por la API multiplicados por el precio oficial de Vertex AI.
  - Base en región no global: 0,275 / 1,65 USD por millón de tokens de entrada / salida.
  - Ajustado: según la página de precios, *el endpoint del modelo ajustado cuesta 1,5 veces más que el base en regiones no globales*, así que 0,4125 / 2,475 USD. **El modelo ajustado no cuesta lo mismo que el base.**
- **Claude:** también es una estimación, con los tokens devueltos por la API y el precio público de Haiku 4.5 (1 / 5 USD por millón de tokens).
- **Qwen:** inferencia local, sin coste de proveedor.

Por ticket, Claude cuesta unos 0,00082 USD y Gemini ajustado unos 0,000078 USD, **unas 10 veces menos**. La diferencia viene sobre todo de los 12 ejemplos few-shot que Claude necesita en cada llamada (729 tokens de entrada frente a 103). Con la estimación de 2,59 USD de entrenamiento según el precio público, Gemini ajustado recupera lo que costó entrenarlo frente a Claude a partir de unos **3.500 tickets**.

## Interpretación

**Calidad.**

- **Gemini ajustado** es el mejor: el único con el 100 % en categoría, y empata con Claude en prioridad y en "ambas" (86,7 %).
- **El fine-tuning mejora claramente a Gemini base:** +10 puntos en categoría y +13,3 en prioridad, con el mismo prompt y la misma configuración.
- **Claude** llega al 86,7 % sin entrenar, pero solo gracias a los ejemplos few-shot.
- **Qwen3-0.6B** queda muy por detrás:
  - El base no respeta el formato: 29 de 30 respuestas vienen dentro de un bloque ```` ```json ````, y con el validador estricto (sin reparar) cuentan como no válidas.
  - El few-shot arregla el formato, pero tiende a responder `tecnico` casi siempre.
  - El LoRA sube al 50 % de aciertos en "ambas", pero no basta.

**Los errores que comparten los mejores modelos.** Los cuatro fallos de Gemini ajustado y de Claude son los mismos casos: te-005, te-016, te-018 y te-030. Todos son variantes de *"la sesión se me cierra sola cada pocos minutos"* (etiqueta `acceso` / `media`), una plantilla que **no aparece en train ni en validación**. Todos los modelos le asignan prioridad `alta`. Gemini ajustado acierta la categoría y Claude y Gemini base la confunden con `tecnico`. Es un caso que exige generalizar, y la etiqueta de prioridad es discutible.

**Coste y latencia.**

- **Gemini ajustado** es el más barato por ticket entre los modelos de API, pero el más lento (0,97 s frente a 0,64 s del base, en `eu`) y requiere un pago inicial de entrenamiento.
- **Claude** es rápido (0,54 s) y no exige entrenar, pero es el más caro por llamada.
- **Qwen** en local es el más rápido (unos 0,2–0,3 s) y gratis por llamada, pero su calidad no es suficiente.

**Qué elegiría.**

- **Con volumen (miles de tickets o más):** **Gemini ajustado**. Tiene la mejor calidad, el coste por ticket es unas 10 veces menor que el de Claude y el entrenamiento se amortiza rápido. A cambio, depende de Google Cloud y el modelo ajustado solo se sirve allí.
- **Para un prototipo o poco volumen:** **Claude con few-shot**. Iguala la calidad sin entrenar y cambiar de comportamiento es tan fácil como editar el prompt, pero cada llamada es más cara.
- **Si los datos no pueden salir de la empresa (control total):** Qwen ajustado en local, pero con un modelo mayor que 0.6B. Con este tamaño la calidad (50 %) no es aceptable.

## Protocolo y decisiones

- **Mismos datos para todos.** Los modelos ajustados se entrenan con los mismos 192 + 30 ejemplos. El test no aparece en el entrenamiento ni en los ejemplos del prompt: `01_convert.py` comprueba que no se cuela ningún id ni texto de test.
- **Few-shot.** Son 12 ejemplos fijos sacados **solo del train**: el primero de cada combinación de categoría y prioridad (`prompts.select_few_shot`). Qwen few-shot y Claude usan exactamente los mismos.
- **Mismo prompt para todos.** El prompt está en `prompts.py`, y Gemini base y Gemini ajustado usan la misma configuración: thinking `MINIMAL`, temperatura 0 y como máximo 256 tokens de salida.
- **JSON como texto en todas las condiciones.** Sin JSON mode ni herramientas, sin reparación y sin reintentos de formato. Se guarda cada respuesta original y todas pasan por el mismo validador (`04_evaluate.py`).
- **Temperatura.** Es 0 en Qwen y Gemini. Claude no la admite: la versión de API `2026-10-21`, que usa el SDK `anthropic` 2.x, eliminó el parámetro, así que usa su valor por defecto. Es la única diferencia de protocolo.
- **Regiones.** El tuning se hizo en `europe-west4` y la inferencia en el endpoint multirregión `eu`. El modelo ajustado se llama a través de su endpoint: `projects/584480217219/locations/eu/endpoints/4173288742200541184`.
- **Qwen.** No se reutiliza el adaptador de la Sesión 7 (`qwen3-technova-lora`), porque se entrenó con otro dataset (preguntas y respuestas de TechNova). Se entrena uno nuevo con estos datos.

## Limitaciones

- **Muestra pequeña.** El test tiene 30 casos, pero solo unas **8 plantillas distintas**: cada mensaje aparece en 3–4 variantes que solo cambian el saludo o la despedida. Fallar una plantilla mueve los resultados unos 13 puntos, así que el empate entre Gemini ajustado y Claude no permite declarar un ganador claro.
- **Sobreajuste de Gemini.** Vertex usó 40 épocas por defecto, y la loss de validación sube a partir del primer punto de control. No se ha ajustado nada mirando el test.
- **Costes de predicción estimados.** Se calculan con precios públicos porque los proveedores no devuelven el coste por llamada y Facturación no llega a ese nivel de detalle.
- **Ampliación opcional no realizada.** No se han probado las salidas estructuradas.

## Cómo reproducirlo

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # rellenar GCP_PROJECT, GCS_BUCKET, ANTHROPIC_API_KEY, HF_TOKEN...
gcloud auth application-default login

python 01_convert.py --upload   # JSONL de Gemini + id_map.csv, y subida al bucket
python 02_tune.py               # tuning de Gemini en Vertex AI (se cobra)
python 02b_tune_qwen.py         # LoRA de Qwen en la GPU local
python 03_predict.py            # 6 condiciones x 30 casos de test
python 04_evaluate.py           # tabla de seis condiciones
```

| Archivo | Qué hace |
|---|---|
| `prompts.py` | Prompt común, ejemplos few-shot y formato de la respuesta |
| `01_convert.py` | Conversor al JSONL de Gemini (`contents` / `parts`), comprobación de que el test no se cuela y `id_map.csv` |
| `02_tune.py` | Tuning supervisado de Gemini; guarda el trabajo y el modelo en `assets/evidence/tuning_job.json` |
| `02b_tune_qwen.py` | LoRA de Qwen3-0.6B con los mismos datos; lo sube a `hhuneidie/qwen3-tickets-lora` |
| `03_predict.py` | Predicciones de las seis condiciones con respuesta original, latencia y tokens |
| `04_evaluate.py` | Validador común, métricas y estimación de costes |

## Evidencias de las predicciones

### Qwen (base, few-shot y ajustado)

![Predicciones Qwen](assets/evidence/08_terminal_03_predict_qwen.webp)

### Gemini (base y ajustado)

En esta ejecución Claude falló por el parámetro `temperature`; se corrigió y se volvió a ejecutar en la captura siguiente.

![Predicciones Gemini](assets/evidence/09_terminal_03_predict_gemini.webp)

### Claude Haiku 4.5

![Predicciones Claude](assets/evidence/10_terminal_03_predict_claude.webp)

### Facturación del 1 al 2 de diciembre (solo aparece el tuning)

![Facturación 1-2 dic](assets/evidence/13_facturacion_1_2_dic.webp)
