# 🤖 Chatbot RAG — M11-P10

Este proyecto responde preguntas sobre los ocho documentos ficticios de la academia Nube. Busca fragmentos relacionados con la pregunta y, si encuentra información suficiente, un modelo local redacta la respuesta y muestra sus fuentes. Si no la encuentra, lo dice de forma explícita.

## ⚙️ Configuración

| Elemento | Valor |
| --- | --- |
| Documentos | 8 archivos en **documents/** |
| Chunking | 100 palabras con 10 de solapamiento |
| Embeddings | **paraphrase-multilingual-mpnet-base-v2**, **768 dimensiones**, normalizados |
| Almacenamiento | PostgreSQL + pgvector, columna `VECTOR(768)` |
| Índice | **HNSW** con distancia coseno (`vector_cosine_ops`) |
| Retrieve | 10 fragmentos más cercanos |
| Reranking | Cross-encoder **cross-encoder/mmarco-mMiniLMv2-L12-H384-v1**, se quedan los 3 mejores |
| Umbral | Calculado **solo** con el conjunto de validación |
| Generación | Ollama **llama3.2:3b**, temperatura 0 |

## 🔄 ¿Qué hace el programa?

Al arrancar, lee los archivos de **documents/**, los divide en fragmentos con solapamiento, calcula sus embeddings y los guarda en PostgreSQL con pgvector. Si la tabla guardada tiene vectores de otra dimensión, se vuelve a crear automáticamente.

Después, cada pregunta pasa por estos pasos:

1. 🔎 **Retrieve:** busca en la base de datos los fragmentos más cercanos a la pregunta.
2. 🏅 **Reranking:** vuelve a ordenar esos fragmentos según su relación con la pregunta.
3. 🚦 **Assess:** compara sus puntuaciones con el umbral calculado a partir de las preguntas de validación.
4. 💬 **Respuesta:** si hay fragmentos aceptados, envía su contenido y la pregunta a Ollama para generar una respuesta. Si no los hay, muestra un rechazo.

## ▶️ Ejecutarlo

Necesitas PostgreSQL con pgvector, Ollama con el modelo **llama3.2:3b**, las dependencias de **requirements.txt** y un **.env** como **.env.example** (incluidos `MODEL_EMBEDDING_NAME=paraphrase-multilingual-mpnet-base-v2` y `EMBEDDING_DIMENSIONS=768`). Desde esta carpeta:

~~~bash
pip install -r requirements.txt
ollama pull llama3.2:3b
python3 01_rag.py        # chatbot interactivo
python3 02_evaluate.py   # evaluación con el conjunto de test
~~~

## 📊 Evaluación

### Conjuntos de preguntas

| Conjunto | Archivo | Preguntas | Uso |
| --- | --- | --- | --- |
| Validación | [assess/validation_questions.json](assess/validation_questions.json) | 20 (10 con respuesta, 10 sin ella) | Solo para elegir el umbral |
| Test | [assess/test_questions.json](assess/test_questions.json) | 20 (**14 con respuesta, 6 sin ella**) | Solo para medir; nunca se usan para el umbral |

Las preguntas de test son distintas de las de validación.

### Cómo se elige el umbral

Para cada pregunta de validación se toma la puntuación del mejor fragmento tras el reranking. Se prueba cada puntuación como umbral candidato y se elige la que clasifica bien más preguntas (responder si tiene respuesta, rechazar si no la tiene). Si hay empate, se elige el umbral más alto, para no inventar respuestas.

**Umbral elegido: 2.0967.**

### Cómo se evalúa el test

[02_evaluate.py](02_evaluate.py) calcula el umbral con validación y lo deja fijo. Después pasa las 20 preguntas de test por el flujo completo (retrieve → reranking → assess → respuesta). Para cada pregunta muestra los fragmentos, sus documentos, sus puntuaciones (en verde los aceptados y en rojo los descartados), la respuesta y las fuentes. Todo se guarda en [assess/test_results.json](assess/test_results.json).

### Resultados en test

| Métrica | Valor |
| --- | --- |
| Umbral (validación) | 2.0967 |
| Respondidas correctamente (con respuesta) | **7/14** |
| Rechazadas correctamente (sin respuesta) | **6/6** |
| Respuestas inventadas | 0 |
| Rechazos indebidos | 7 |
| Exactitud | **13/20 (65 %)** |

![Resumen de la evaluación en test](assets/03_summary.png)

### Análisis

- **Rechazos:** el sistema no inventa respuestas. Las 6 preguntas sin información en los documentos se rechazan, todas con puntuaciones negativas.
- **Aciertos:** las 7 preguntas respondidas citan el documento correcto. Por ejemplo, el certificado sale de `06_certificado.txt` con 9.62.
- **Fallos:** en los 7 rechazos indebidos, el fragmento correcto **sí se recupera** y queda en primera posición. Lo que pasa es que su puntuación no llega al umbral. Por ejemplo, en "¿Cuál es el correo del equipo de soporte?" el primer fragmento contiene `ayuda@nube.example` con 2.03, frente a un umbral de 2.10. El problema está en el umbral, no en la recuperación: es conservador porque en validación prioriza no inventar respuestas. El umbral **no se ha ajustado** después de ver el test, para no contaminar la evaluación.

## 🧪 Pruebas visuales

### ✅ Test: pregunta con respuesta (acierto)

Fragmentos aceptados en verde, respuesta y fuentes.

![Pregunta de test respondida correctamente](assets/01_good_answer.png)

### ❌ Test: pregunta sin respuesta (rechazo correcto)

Ningún fragmento supera el umbral, así que el programa indica que no tiene información.

![Pregunta de test rechazada correctamente](assets/02_no_response.png)

### ⚠️ Test: rechazo indebido

El fragmento correcto se recupera, pero su puntuación (2.03) queda justo por debajo del umbral (2.10).

![Pregunta de test rechazada por quedar bajo el umbral](assets/04_failed_answer.png)

### 📥 Chatbot: primera ejecución

Se preparan los fragmentos y aparece el campo para escribir una pregunta.

![Primera ejecución e ingesta](assets/first-execution.png)

### ⏳ Chatbot: pasos de una pregunta

La barra avanza mientras se ordenan los fragmentos y se calcula el umbral.

![Paso de reranking](assets/steps-to-answer-a.png)

![Paso de cálculo del umbral](assets/steps-to-answer-b.png)

### 💬 Chatbot: preguntas con respuesta

![Respuesta sobre dónde ver las clases](assets/positive-answer-1.png)

![Respuesta sobre recuperar la contraseña](assets/positive-answer-2.png)

### 🚫 Chatbot: pregunta sin información suficiente

![Rechazo de una pregunta sin respuesta en los documentos](assets/negative-answer.png)
