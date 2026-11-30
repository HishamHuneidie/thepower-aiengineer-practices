# 🤖 M02-P01: Selección de modelo

📅 30 de noviembre de 2026 · 👤 Hisham Huneidie

> 🏆 **Recomendación: GPT-6 Luna**. Acierta igual que los demás, es el más rápido (8,4 s) y el más barato (5,86 $/mes).

## 🏪 Caso de negocio

Chatbot de atención al cliente de **ZapaShop**, una tienda online de zapatillas. Por cada mensaje, el modelo lo clasifica en JSON y redacta la respuesta al cliente. Volumen estimado: 1.000 consultas al día, unas 30.000 al mes.

## 🧪 Prueba

Lancé el mismo prompt a 4 modelos en OpenRouter. Incluía la política de la tienda y 3 mensajes con trampa: un segundo cambio de talla que no corresponde, una queja fuera de plazo pero por un defecto, y un envío a Mallorca de 45 € que sí paga los gastos de envío.

## 📊 Resultados

Criterios técnicos: precisión con la política, latencia, consumo de tokens y cumplimiento del formato (JSON y máximo 4 frases).

| Modelo (proveedor) | Trampas | Formato | Tokens entrada → salida | Latencia (s) | Coste por petición ($) | Coste mensual ($) |
| --- | --- | --- | --- | --- | --- | --- |
| 🥇 GPT-6 Luna (OpenAI) | ✅ 3/3 | ✅ Cumple | 1.327 → 841 | 8,4 | 0,000586 | 5,86 |
| Claude Haiku 5.5 (Anthropic) | ✅ 3/3 | ✅ Cumple | 2.742 → 3.077 | 15,5 | 0,00188 | 18,80 |
| Qwen3.8 Flash (Alibaba) | ✅ 3/3 | ✅ Cumple | 1.901 → 3.682 | 46,7 | 0,00202 | 20,20 |
| Gemini 4 Hydrogen (Google) | ✅ 3/3 | ❌ No cumple | 1.480 → 2.235 | 15,2 | 0,019 | 190,00 |

🧮 Cálculo: cada petición resolvió 3 consultas, así que el coste mensual es el coste por petición × 10.000. Los datos salen del panel *Generation details* de OpenRouter.

## ✅ Conclusión

Elijo **GPT-6 Luna**. Los cuatro modelos acertaron, así que la decisión se toma por coste y velocidad. Cuesta 32 veces menos que Gemini, unos 2.200 $ de ahorro al año. Además, es 5 veces más rápido que Qwen, cuya latencia sería inaceptable en un chat. Gemini, además, no cumple el límite de frases.

🔄 **Alternativa:** Claude Haiku 5.5 dio la mejor respuesta a la queja, porque citó la garantía legal de 3 años. Se le podrían derivar solo las reclamaciones.

⚠️ **Limitación:** es una sola prueba. Antes de ponerlo en producción habría que validarla con unos 50 mensajes reales.
