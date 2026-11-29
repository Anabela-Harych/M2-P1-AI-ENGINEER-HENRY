# Guía de extras opcionales

Esta guía concentra instalación, parámetros, experimentos y resultados de los
extras, identificados en el código con `EXTRA CREDIT`. Los comandos se ejecutan
**desde la raíz del repositorio**, después del setup y la ingesta del
[README](../README.md). El flujo obligatorio no requiere activarlos.

## Extra credit: re-ranking con cross-encoder

Código identificado con comentarios `EXTRA CREDIT`: `src/nubbix_assist/reranking.py`
y `evals/reranking_comparison.py`. Usa
[`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1),
multilingüe, fijado a la revisión `1427fd652930e4ba29e8149678df786c240d8825`.
La exportación ONNX cuantizada `model_quint8_avx2.onnx` se ejecuta en CPU
(2 threads, lotes de 4, máximo 512 tokens por par, truncamiento longest-first).
Descarga aproximadamente 119 MB de pesos
y 17 MB de tokenizador en `data/models/`, excluido del repositorio.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-reranking.txt
.\.venv\Scripts\python.exe -m src.nubbix_assist.reranking --download
.\.venv\Scripts\python.exe -m evals.reranking_comparison
```

El experimento compara RRF top-5 con cross-encoder top-5 sobre los primeros
10 resultados RRF, con 10 candidatos por buscador y constante 60. Usa las mismas
24 preguntas respondibles y etiquetas por estrategia. Las seis fuera de alcance
se evalúan en la suite de rechazo, no en precision/recall. Conserva resumen y
rankings en `evals/results/extra_reranking/`.

La latencia se mide con el modelo caliente y los embeddings de preguntas en
memoria: excluye red, descarga y carga del modelo. Cada caso comparte la búsqueda
base; la latencia adicional mide tokenización e inferencia del cross-encoder.
Se informa media, p50 y p95; una pasada local no representa un benchmark de producción.
El experimento consume embeddings de 24 preguntas una vez; no genera respuestas
ni usa al juez. El cross-encoder local no consume tokens de API.

Para activar el extra en una consulta (el comportamiento por defecto conserva RRF):

```powershell
.\.venv\Scripts\python.exe -m src.nubbix_assist.chat --question "¿Cuántos días tengo por matrimonio?" --rerank
```

Con `--rerank`, `score` contiene el logit de relevancia del cross-encoder; no es
una probabilidad ni un score RRF. En la traza opcional se conserva `rrf_score`.

### Resultados del extra: cross-encoder

Ejecución de 48 casos (24 por estrategia), mismo golden y top_k=5:

| Estrategia | Precision RRF → re-ranking | Delta precision | Recall RRF → re-ranking | Delta recall | Latencia adicional media / p95 |
|---|---:|---:|---:|---:|---:|
| Secciones | 25,00 % → 25,00 % | 0,00 pp | 100,00 % → 100,00 % | 0,00 pp | 1.539 / 1.919 ms |
| Tokens fijos | 31,67 % → 34,17 % | +2,50 pp | 91,67 % → 97,22 % | +5,56 pp | 1.348 / 1.618 ms |

`pp` significa puntos porcentuales. La latencia local total media pasó de
3,89 a 1.542,63 ms en secciones y de 3,52 a 1.351,17 ms en tokens fijos.
Estas cifras excluyen la llamada de embeddings, el generador y la carga inicial
del modelo (1.598 ms); no equivalen al tiempo de respuesta completo del chatbot.
Se consumieron 612 tokens de embeddings en 24 llamadas compartidas.

**Decisión:** conservar secciones + RRF por defecto: el extra no mejora sus
métricas y agrega latencia. En tokens fijos mejora el recall, pero sigue por
debajo de secciones. Se ofrece `--rerank` como experimento optativo; no se ha
medido su efecto sobre groundedness y no se le atribuye una mejora de generación.
El recall de tokens fijos mejoró en HR05, IT02 y MX06; MX03 y MX05 siguen incompletos:
el chunk omitido de cada pregunta no estaba en el pool RRF de 10. El cross-encoder
solo reordena los candidatos recibidos y no puede recuperar un chunk ausente.

Evidencia: [resumen con deltas, latencias y versión del modelo](../evals/results/extra_reranking/reranking_summary.json)
y [rankings de los 48 casos](../evals/results/extra_reranking/reranking_details.jsonl).
En el cierre de ese experimento pasaron 33 pruebas técnicas (30 del pipeline base y 3 del re-ranking), sin APIs
en las pruebas. Los pesos locales no se suben al repositorio.

## Extra credit: query rewriting / multi-query

Código y prompt identificados con `EXTRA CREDIT`: `src/nubbix_assist/query_rewriting.py`,
`prompts/query_rewriting.yaml` y `evals/query_expansion_comparison.py`.
Reutiliza `OPENAI_MODEL`. El reformulador recibe solo la pregunta; no ve el
corpus, las respuestas ni las etiquetas del golden. Produce una corrección y
una variante con sinónimos. La respuesta final sigue contestando la pregunta
original, con el contrato JSON y las comprobaciones de citas habituales.
Salida estructurada según la [documentación de OpenAI](https://developers.openai.com/api/docs/guides/structured-outputs).

```powershell
.\.venv\Scripts\python.exe -m src.nubbix_assist.chat --question "cuantos dias de vacasiones tengo" --query-expansion rewrite
.\.venv\Scripts\python.exe -m src.nubbix_assist.chat --question "cuantos dias de vacasiones tengo" --query-expansion multi_query
.\.venv\Scripts\python.exe -m evals.query_expansion_comparison --resume
```

`rewrite` busca con la pregunta corregida. `multi_query` busca con la pregunta
recibida y las dos variantes (deduplicadas), usando búsqueda híbrida en cada una.
Los rankings top-10 se combinan con RRF de igual peso y constante 60; se devuelven
5 chunks. No se usa cross-encoder en esta comparación para aislar el efecto.
La CLI permite combinar los extras explícitamente, pero esa combinación no está
evaluada aquí. La UI conserva el pipeline base, sin reformulaciones.

El experimento conserva las 24 preguntas respondibles originales y genera
versiones con errores mediante un diccionario fijo de faltas, minúsculas y
acentos de vocales omitidos. Conserva ñ, números y negaciones. Compara original,
ruido sin expansión, corrección y multi-query, siempre con las etiquetas por
estrategia del mismo golden y top_k=5. Las preguntas del golden no se modifican.

**Alcance:** las variantes son un diagnóstico sintético con etiquetas heredadas.
La estudiante confirmó la equivalencia de intención de las **24/24 variantes el
29/11/2026**, incluidas las observaciones de IT03, FI05 y MX04; no hay pendientes.
La revisión se guarda en [el registro de confirmaciones](../evals/results/extra_query_expansion/query_variants_review.json)
y [el análisis por pregunta](../evals/results/extra_query_expansion/query_variants_review.md).
Los archivos medidos conservan la etiqueta histórica
`synthetic_inherited_not_human_reviewed`, correspondiente al momento de ejecución:
el registro separado acredita la confirmación posterior sin alterar sus hashes.
Este conjunto sigue siendo sintético y no representa consultas reales de empleados.

El extra añade una llamada de reformulación por pregunta. `rewrite` necesita
un embedding de consulta; `multi_query`, hasta tres. El experimento comparte
reformulaciones y embeddings entre estrategias y condiciones. Informa consumo,
latencia API de reformulación y tiempo de retrieval local por separado; no
presenta el tiempo local como latencia completa del chatbot. No mide groundedness.
Para reusar las reformulaciones guardadas usar `--resume`: evita repetir esas
llamadas, pero vuelve a ejecutar retrieval y embeddings. Si cambia el prompt,
modelo, dataset o transformación, usar otra carpeta mediante `--output-dir`.
El comando anterior reutiliza las variantes incluidas en el repositorio. Para
un experimento nuevo, usar `--output-dir evals/results/query_expansion_new_run`
sin `--resume`; se volverá a llamar al reformulador y los resultados pueden variar.

### Resultados del extra: expansión de consultas

Diagnóstico de 24 preguntas por estrategia y cuatro condiciones (192 rankings):

| Condición | Precision secciones | Recall secciones | Precision tokens fijos | Recall tokens fijos | Delta recall fijo vs. ruido |
|---|---:|---:|---:|---:|---:|
| Original sin expansión | 25,00 % | 100,00 % | 31,67 % | 91,67 % | Referencia original |
| Errores sin expansión | 25,00 % | 100,00 % | 30,83 % | 89,58 % | 0,00 pp |
| Errores + rewrite | 25,00 % | 100,00 % | 31,67 % | 91,67 % | +2,08 pp |
| Errores + multi-query | 25,00 % | 100,00 % | 33,33 % | 95,14 % | +5,56 pp |

En tokens fijos, el delta de precision respecto del ruido fue +0,83 pp con
rewrite y +2,50 pp con multi-query. En secciones ambos deltas fueron cero.
La API de reformulación tardó en promedio **2.061 ms** por pregunta. Retrieval
local tardó aproximadamente 2 ms con una consulta y 6 ms con multi-query,
con embeddings precargados: estos tiempos no incluyen su costo de red.

Consumo del experimento: **24 llamadas de reformulación, 7.765 tokens**
(4.587 entrada y 3.178 salida), más **76 llamadas de embeddings, 1.974 tokens**.
La precarga de embeddings tardó 29,50 s para todas las condiciones; las consultas
idénticas se reutilizaron entre condiciones y estrategias. No hubo generación de
respuestas ni juez. En el cierre de ese experimento pasaron 37 pruebas técnicas, incluidas cuatro de expansión.

**Decisión:** conservar secciones + RRF sin expansión por defecto: en este
diagnóstico no aumenta su recall y añade costo y latencia. El extra queda
disponible para explorar consultas con errores. Las variantes y paráfrasis
ya tienen confirmación humana de intención; estos resultados sintéticos no prueban
una mejora general ni una mejora de groundedness.

Evidencia: [resumen y consumo](../evals/results/extra_query_expansion/query_expansion_summary.json),
[rankings por condición](../evals/results/extra_query_expansion/query_expansion_details.jsonl)
y [variantes evaluadas](../evals/results/extra_query_expansion/query_variants.jsonl).

## Extra credit: UI mínima con citas navegables

Implementación opcional en `src/nubbix_assist/ui.py`, con comentarios `EXTRA CREDIT`.
La instalación y apertura están en el [README](../README.md#extra-credit-abrir-la-ui).
La UI llama al mismo servicio que la CLI: no implementa otro pipeline.
Las citas llevan al chunk y permiten desplegar el documento completo, ver el JSON
y descargarlo. Un rechazo no muestra fuentes citadas.

Captura real al navegar desde una cita hasta su fuente:

![Fuente documental de una respuesta de Nubbix Assist](images/nubbix-assist-source.jpg)

Solo pulsar **Consultar** ejecuta retrieval y generación: consume embeddings de
la pregunta y tokens del generador. Navegar fuentes o descargar el JSON conserva
la última respuesta en la sesión y no repite llamadas. La UI no reindexa ni llama
al juez. No guarda conversaciones en disco; cerrar la sesión pierde ese estado.

Este extra facilita explorar las fuentes; **no modifica el ranking ni las métricas
publicadas**. La UI usa RRF sin re-ranking ni query expansion.
Validación con `streamlit.testing.v1.AppTest` y respuestas simuladas: inicio sin
llamadas, pregunta vacía, enlaces a chunks, documento completo, JSON, conservación
de respuesta al redibujar, rechazo sin fuentes y error sin respuesta anterior.
No se consumieron APIs en esa comprobación. Las 30 pruebas del pipeline base
también pasaron después de instalar la UI; `pip check` no detectó conflictos.
La UI está pensada para uso local y no incorpora autenticación para publicarla.
Referencia: [formularios de Streamlit](https://docs.streamlit.io/develop/api-reference/execution-flow/st.form).
