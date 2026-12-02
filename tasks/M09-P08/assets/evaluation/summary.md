Evaluación sobre 30 casos de test. Porcentajes sobre los 30 casos; respuestas no interpretables cuentan como error.

| Condición | Proveedor / hardware | JSON válido | Esquema válido | Categoría | Prioridad | Ambas | Latencia media (s) | Tokens entrada (media) | Tokens salida (media) | Coste predicción 30 casos (USD) |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen base | local · NVIDIA GeForce RTX 5070 Ti Laptop GPU | 3.3 % | 3.3 % | 3.3 % | 0.0 % | 0.0 % | 0.24 | 124 | 18.9 | 0 (GPU propia) |
| Qwen few-shot | local · NVIDIA GeForce RTX 5070 Ti Laptop GPU | 100.0 % | 100.0 % | 43.3 % | 40.0 % | 23.3 % | 0.19 | 698 | 15.9 | 0 (GPU propia) |
| Qwen ajustado (LoRA) | local · NVIDIA GeForce RTX 5070 Ti Laptop GPU | 100.0 % | 100.0 % | 63.3 % | 63.3 % | 50.0 % | 0.29 | 124 | 15.6 | 0 (GPU propia) |
| Gemini base | Vertex AI · eu | 100.0 % | 100.0 % | 90.0 % | 73.3 % | 73.3 % | 0.64 | 103 | 14.4 | 0.00156 |
| Gemini ajustado | Vertex AI · eu | 100.0 % | 100.0 % | 100.0 % | 86.7 % | 86.7 % | 0.97 | 103 | 14.5 | 0.00235 |
| Claude Haiku 4.5 + few-shot | Anthropic API | 100.0 % | 100.0 % | 86.7 % | 86.7 % | 86.7 % | 0.54 | 729 | 18.5 | 0.02464 |
