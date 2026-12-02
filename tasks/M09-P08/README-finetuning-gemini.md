# Fine-tuning de Gemini

Datos copiados de la consola de Google Cloud (Vertex AI → Ajuste) y de [`assets/evidence/tuning_job.json`](assets/evidence/tuning_job.json).

## Trabajo

| Campo | Valor |
|---|---|
| Proveedor | Google Cloud · Vertex AI (Gemini Enterprise Agent Platform) |
| Trabajo de ajuste | `projects/584480217219/locations/europe-west4/tuningJobs/2097459785946365952` |
| Nombre visible | `m09-p08-tickets` |
| Región del tuning | `europe-west4` |
| Modelo base | `gemini-3.1-flash-lite` |
| Método | Supervisado |
| Modelo ajustado | `projects/584480217219/locations/eu/models/7488641755387002880@1` |
| Endpoint ajustado | `projects/584480217219/locations/eu/endpoints/4173288742200541184` (multirregión `eu`) |
| Estado | Sin errores (`JOB_STATE_SUCCEEDED`) |
| Creado / finalizado | 1 dic 2026, 17:20:41 → 17:53:26 (~33 min) |

## Configuración

Todos los hiperparámetros son los valores por defecto de Vertex: `02_tune.py` no fija ninguno.

| Parámetro | Valor |
|---|---|
| Ciclos de entrenamiento (épocas) | 40 |
| Multiplicador de la tasa de aprendizaje | 2 |
| Tamaño del adaptador | 4 |
| Puntos de control intermedios | Habilitados (10) |
| Punto de control predeterminado | 10 (paso 151, época 40) |
| Train | `gs://thepower-ai_engineer_2026/m09-p08/train_gemini.jsonl` |
| Validación | `gs://thepower-ai_engineer_2026/m09-p08/validation_gemini.jsonl` |

## Dataset (según la consola)

| Métrica | Valor |
|---|---|
| Ejemplos de entrenamiento | 192 |
| Tokens del dataset de entrenamiento | 21.556 |
| Tokens de entrada por ejemplo | mín. 91 · media 98,5 · máx. 106 |
| Tokens de salida por ejemplo | mín. 13 · media 13,75 · máx. 14 |
| Ejemplos truncados | 0 |

El test (30 casos) no se ha subido ni usado en el entrenamiento: `01_convert.py` comprueba que ningún id ni texto de test aparece en train o validación.

## Puntos de control

Valores tal como los muestra la consola. La "precisión" de Vertex es la precisión a nivel de token sobre la respuesta, no el acierto de categoría o prioridad: eso se mide aparte sobre el test.

| Punto | Paso | Época | Precisión train | Precisión val | Loss train | Loss val |
|---|---|---|---|---|---|---|
| 1 | 16 | 5 | 0,99 | 0,986 | 0,044 | **0,062** |
| 2 | 32 | 9 | 1 | 0,983 | 0,001 | 0,104 |
| 3 | 48 | 13 | 0,999 | 0,989 | 0,004 | 0,100 |
| 4 | 64 | 17 | 0,998 | 0,982 | 0,003 | 0,067 |
| 5 | 80 | 22 | 1 | **0,992** | 0 | 0,067 |
| 6 | 96 | 26 | 1 | 0,989 | 0 | 0,106 |
| 7 | 112 | 30 | 1 | 0,989 | 0 | 0,120 |
| 8 | 128 | 34 | 1 | 0,989 | 0 | 0,102 |
| 9 | 144 | 39 | 1 | 0,989 | 0 | 0,089 |
| 10 (predeterminado) | 151 | 40 | 1 | 0,990 | 0 | 0,097 |

## Observaciones de las métricas

- La loss de entrenamiento llega a 0 desde el punto 5 (época 22). La loss de validación es mínima en el punto 1 (0,062) y después oscila entre 0,07 y 0,12. Es una señal de **sobreajuste** con 40 épocas sobre 192 ejemplos.
- Aun así, la precisión de validación se mantiene estable (0,982–0,992), así que el sobreajuste afecta poco a una salida tan corta (~14 tokens).
- Se usa el punto de control predeterminado (10). No se ha elegido ningún punto de control mirando el test. Si se quisiera elegir otro, habría que hacerlo con la validación (por ejemplo, el punto 1 por su loss de validación).

## Coste del entrenamiento

Dato real de Facturación de Google Cloud (Informes → SKU, 1 dic 2026, servicio Vertex AI):

| SKU | ID de SKU | Uso | Coste |
|---|---|---|---|
| Gemini 3.1 Flash Lite tuning | `8D36-99C2-20D5` | 862.240 tokens de entrenamiento | **2,36 €** |

El uso cuadra con la fórmula de la página de precios: tokens de entrenamiento = tokens del dataset × épocas = 21.556 × 40 = 862.240. Con el precio público (0,003 USD por 1.000 tokens) son unos 2,59 USD; la cifra facturada en euros es la que vale.

Este es solo el coste de **entrenar**. El coste de las predicciones se cuenta aparte, en la evaluación.

## Capturas

Respuesta completa de la API del trabajo: [`assets/evidence/tuning_job.json`](assets/evidence/tuning_job.json).

### 1. Trabajo recién lanzado, en preparación

![Trabajo recién lanzado](assets/evidence/01_trabajo_lanzado.webp)

### 2. Trabajo completado ("Sin errores") con las gráficas finales

![Trabajo completado](assets/evidence/02_trabajo_completado.webp)

### 3. Salida de `02_tune.py`: id del trabajo, modelo y endpoint

![Terminal de 02_tune.py](assets/evidence/03_terminal_02_tune.webp)

### 4. Configuración del trabajo (épocas, LR, adaptador, datasets)

![Detalles de configuración](assets/evidence/04_detalles_config.png)

### 5. Estadísticas del dataset en la consola

![Conjunto de datos](assets/evidence/05_conjunto_de_datos.png)

### 6. Métricas finales y tabla de los 10 puntos de control

![Métricas y puntos de control](assets/evidence/06_metricas_y_checkpoints.webp)

### 7. Facturación: coste real del entrenamiento

![Facturación del tuning](assets/evidence/12_facturacion_tuning.webp)
