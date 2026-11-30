# M07-P06 · Observability con LangFuse y LangSmith

Grafo de LangGraph (asistente de precios de coches con tools) instrumentado con LangFuse y LangSmith.

## Ejecución

```bash
ollama pull llama3.2:3b
pip install -r requirements.txt
python3 02_callback_fuse.py      # trazas en LangFuse
python3 03_traceable_smith.py    # trazas en LangSmith
python3 05_eval.py               # evaluación con métricas
python3 06_prompt_management.py  # prompts versionados
```

## 1. Trazas en LangFuse (`02_callback_fuse.py`)

![Traza 1](assets/02_a_callback_fuse.png)
![Traza 2](assets/02_b_callback_fuse.png)
![Traza 3](assets/02_c_callback_fuse.png)

**¿Cuál salió más cara?** La tercera (648 tokens frente a 537 y 554), porque el modelo llama dos veces a `get_car_price` y después tiene que sumar los dos precios. Eso añade una vuelta más al LLM y una respuesta final más larga, así que gasta más tokens de entrada y de salida.

## 2. Trazas en LangSmith (`03_traceable_smith.py`)

![Traza 1](assets/03_a_traceable_smith.png)
![Traza 2](assets/03_b_traceable_smith.png)
![Traza 3](assets/03_c_traceable_smith.png)

## 3. Evaluación con métricas (`05_eval.py`)

Métricas guardadas como scores en cada traza: `correct` (la respuesta contiene el precio esperado) y `latency_seconds`.

![Ejecución](assets/05_a_eval_terminal_run.png)
![Traza 1](assets/05_b_eval_fuse_1.png)
![Traza 2](assets/05_b_eval_fuse_2.png)
![Traza 3](assets/05_b_eval_fuse_3.png)
![Scores](assets/05_b_eval_fuse_scores_!.png)

## 4. Prompts versionados (`06_prompt_management.py`)

Prompt `car-assistant` con varias versiones y las etiquetas `prod` y `dev`.

![Prompt management](assets/06_prompt_management.png)
