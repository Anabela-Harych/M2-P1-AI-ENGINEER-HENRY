# Evaluaciones y revisión del dataset

Este directorio separa la revisión humana, el cálculo de métricas y la ejecución
de evaluaciones. El runner mide retrieval y, con `--stage all`, generación,
groundedness y rechazo honesto, en ambas estrategias.

## Cobertura de pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Las **48 pruebas** separan tres niveles:

- **Unitarias:** algoritmos, esquema JSON, citas y servicio; usan componentes simulados cuando corresponde.
- **Integración del flujo:** `tests/test_full_flow.py` carga el corpus real, aplica ambos chunkers, genera embeddings mediante el adaptador, indexa en Chroma temporal y ejecuta la CLI, BM25, búsqueda vectorial, RRF, generador y JSON validado. Prueba respuesta y rechazo y comprueba que consultar no reindexa. Solo se simulan las respuestas de las APIs OpenAI; no consume red ni mide calidad del LLM.
- **Codificación:** `tests/test_encoding.py` comprueba UTF-8 estricto y patrones frecuentes de mojibake en fuentes, documentos y datos. No corrige ni normaliza el corpus.

La UI no forma parte de esa integración automatizada por CLI: tiene comprobaciones
Streamlit con respuestas simuladas y pruebas manuales/reales, incluida la captura
de matrimonio con navegación a su fuente. Las llamadas reales y las evals del
golden son evidencia adicional, no pruebas unitarias sin dependencias externas.

## Archivos de evaluación

| Archivo | Qué hace o evalúa | Usa API |
|---|---|---|
| `dataset.jsonl` | Golden dataset: preguntas, respuestas, evidencias y chunks esperados | No |
| `inspect_dataset.py` | Muestra una pregunta y chunks candidatos para revisar sus etiquetas; no calcula métricas | No |
| `retrieval_metrics.py` | Calcula precision, recall y promedios macro a partir de IDs | No |
| `runner.py` | Coordina retrieval o evaluación completa y guarda los reportes | Según etapa y modo |
| `stage_timings.py` | Mide ingesta nueva en Chroma temporal y tres consultas reales, con desglose por etapa | Embeddings de corpus/preguntas y generación; sin juez |
| `reranking_comparison.py` | EXTRA CREDIT: compara RRF con cross-encoder y mide delta de precision/recall y latencia local | Embeddings de 24 preguntas; sin generador ni juez |
| `query_expansion_comparison.py` | EXTRA CREDIT: compara original, ruido, reformulación y multi-query; conserva variantes sintéticas para revisión | Reformulador y embeddings; sin generador de respuestas ni juez |
| `groundedness.py` | Juez que verifica cada afirmación contra sus fuentes citadas | Sí, excepto rechazos sin afirmaciones |
| `generation_evaluation.py` | Ejecuta generación, agrega métricas de respaldo/rechazo y conserva checkpoints | Usa generador y juez |
| `dataset_review_notes.md` | Notas históricas usadas en la revisión; el estado vigente está en el dataset | No |
| `__init__.py` | Declara el paquete; no ejecuta evaluaciones | No |

Los scripts tienen un encabezado con su propósito y alcance. JSON y JSONL no
admiten comentarios: sus campos y reportes se describen aquí, sin alterar datos.

## Dataset

30 preguntas revisadas por confirmación de la estudiante:

| Tipo principal | IDs | Cantidad |
|---|---|---:|
| Un documento | HR01–HR06, IT01–IT06, FI01–FI06 | 18 |
| Cruza documentos | MX01–MX06 | 6 |
| Fuera de alcance | OS01–OS06 | 6 |

Ejemplos de dificultad: IT02/IT03 usan reformulaciones; HR02, HR04, IT05,
FI03 y FI04 tienen distractores cercanos. Los tipos pueden superponerse.
Las 24 respondibles tienen ambas estrategias etiquetadas y revisadas; las seis
fuera del corpus conservan evidencias y mapas de chunks vacíos.

Cada línea de `dataset.jsonl` es un objeto JSON independiente:

| Campo | Significado |
|---|---|
| `question_id`, `question`, `kind`, `area` | Identificación, consulta y clasificación |
| `answerable` | Si el corpus permite responder |
| `expected_answer`, `expected_facts` | Respuesta y hechos de referencia; no exige redacción idéntica |
| `evidence` | `source`, `section`, `source_sha256`, `start_char`, `end_char`, `excerpt` |
| `expected_chunks` | Mapa de ID de estrategia a IDs relevantes |
| `labeling_status` | Estado de revisión humana |
| `reviewed_strategies` | Estrategias cuyo etiquetado de chunks fue confirmado |
| `corpus_fingerprint` | Versión del corpus usada para etiquetar |
| `unanswerable_reason` | Información ausente en los casos fuera de alcance |

Un chunk es relevante si aporta un dato necesario con contexto suficiente,
aunque repita evidencia de otro. Se excluyen letras aisladas o reglas truncadas
que no se pueden interpretar. No se borran del índice: solo se excluyen de los
esperados de esa pregunta. Las coincidencias por posición proponen candidatos,
pero no deciden relevancia ni reemplazan la revisión humana.

## Inspeccionar por consola

Desde la raíz del repositorio en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question HR04
```

Muestra pregunta, respuesta esperada, citas y chunks de ambas estrategias.
`74/76` indica caracteres coincidentes con la evidencia: **no es precision ni
recall**. El comando no modifica etiquetas. Cambiar corpus o chunking exige
revisar las etiquetas afectadas. Las convenciones de offsets y hashes están en
[decisiones técnicas](../docs/technical_decisions.md).

## Ejecutar el runner

Primero preparar `.env`, dependencias y ambos índices según el
[README principal](../README.md). Después:

```powershell
.\.venv\Scripts\python.exe -m evals.runner --mode hybrid --top-k 5 --candidates 10 --rrf-constant 60
```

El runner valida revisión, hashes, evidencias e IDs de **ambas estrategias antes
de llamar a la API**. Evalúa las mismas 24 preguntas respondibles y registra las
seis fuera de alcance como excluidas. No calcula recall contra un conjunto vacío.

| Parámetro | Valor inicial | Función |
|---|---:|---|
| `--mode` | `hybrid` | También admite `bm25` o `vector` |
| `--top-k` | 5 | Máximo de chunks finales por pregunta |
| `--candidates` | 10 | Máximo de candidatos por buscador, al menos `top_k` |
| `--rrf-constant` | 60 | Suavizado de posiciones en RRF |
| `--output-dir` | `evals/results` | Carpeta de reportes; se reemplazan al repetir el mismo modo |
| `--stage` | `retrieval` | `all` agrega generación, groundedness y rechazo |
| `--workers` | 2 | Concurrencia de la evaluación completa, entre 1 y 4 |
| `--resume` | Desactivado | Reanudar una evaluación completa compatible |

BM25 se ejecuta sin consumo API con `--mode bm25`. `vector` está disponible,
pero no se ejecutó para la tabla publicada. La caché de embeddings de preguntas
solo dura una ejecución y se comparte entre las dos estrategias: la ejecución
híbrida observada consumió 24 llamadas y 612 tokens, sin reindexar documentos.

Para conservar otro experimento, elegir una carpeta nueva:

```powershell
.\.venv\Scripts\python.exe -m evals.runner --rrf-constant 30 --output-dir evals/results/nuevo_experimento_rrf_30
```

## Qué significan las métricas

- **Precision:** chunks relevantes recuperados / chunks recuperados; cero si no hay resultados.
- **Recall:** chunks relevantes recuperados / chunks relevantes esperados.
- **Macro:** promedio de cada métrica entre preguntas, todas con igual peso.

Ejemplo: esperados A y B; recuperados A, X, Y, Z y W → precision 20 %, recall 50 %.
La comparación usa IDs únicos revisados, no coincidencia de texto o caracteres.
Los resultados medidos y la elección de secciones están en el README principal.

## Reportes y ejemplos

| Archivo dentro de `results/` | Contenido |
|---|---|
| `retrieval_hybrid_summary.json` | Configuración, hashes, consumo y métricas agregadas de RRF 60 |
| `retrieval_hybrid_details.jsonl` | 48 registros: una línea por pregunta y estrategia |
| `retrieval_bm25_summary.json` | Resumen de BM25 sin consumo API |
| `retrieval_bm25_details.jsonl` | Rankings, IDs correctos/faltantes y métricas de BM25 por pregunta |
| `rrf_30/retrieval_hybrid_summary.json` y `..._details.jsonl` | Experimento conservado con RRF 30; mismos promedios observados |
| `chat_answerable_trace.json` | Ejemplo real de respuesta con citas, retrieval y consumo del generador |
| `chat_out_of_scope_trace.json` | Ejemplo real de rechazo, sin fuentes citadas |
| `full_v2/full_hybrid_summary.json` | Métricas completas, modelos, hashes de ambos prompts y consumo |
| `full_v2/full_hybrid_details.jsonl` | 60 casos: respuesta, retrieval, afirmaciones y veredictos del juez |

Los resúmenes son JSON compactos y los detalles son JSONL, un registro por línea.
Los reportes conservan el contenido de las ejecuciones; renombrar archivos no
vuelve a ejecutar modelos. 48 registros son 24 preguntas por dos estrategias,
no 48 preguntas independientes. Las trazas de chat son demostraciones puntuales.

## Evaluación completa

```powershell
.\.venv\Scripts\python.exe -m evals.runner --stage all --workers 2 --output-dir evals/results/full_v2
```

Ejecuta las 30 preguntas con cada estrategia. En esta etapa el modo es híbrido.
El juez recibe cada afirmación y solo sus fuentes citadas, sin golden ni
conocimiento externo. Clasifica `supported`, `unsupported` o `uncertain`.
Supported requiere citas literales verificables; inciertas y no respaldadas
cuentan cero. El código valida índices y que las citas sean textualmente reales.

- **Groundedness por respuesta:** afirmaciones supported / afirmaciones generadas.
- **Macro groundedness:** promedio entre respuestas con afirmaciones; rechazos
  quedan en null, no reciben 100 %. Se informa cuántas preguntas se contestaron.
- **Groundedness por afirmaciones:** respaldadas / total, agregadas entre respuestas.
- **Rechazo correcto:** rechazos entre las seis preguntas fuera de alcance.
- **Falso rechazo:** rechazo de una pregunta respondible según el golden.
- **Exactitud de respondibilidad:** coincidencia entre decisión de responder y
  etiqueta golden, sobre las 30 preguntas.

El rechazo se obtiene de la salida estructurada `answerable`, no de buscar una
frase particular en el texto. Un error de red, de esquema o del juez interrumpe
la ejecución; no se transforma en un rechazo ni en un score positivo.

Resultados observados con prompt de generación v2 y juez v1:

| Estrategia | Groundedness macro | Afirmaciones supported | Rechazo fuera de alcance | Falsos rechazos |
|---|---:|---:|---:|---:|
| Secciones | 100,00 % | 40/40 | 6/6 | 1 (MX05) |
| Tokens fijos | 97,83 % | 38/39 | 6/6 | 1 (MX05) |

Ambas contestaron 23 de las 24 respondibles. En tokens fijos el juez observó un
monto truncado en HR05. Los detalles conservan los casos problemáticos.
Los dos modelos son `gpt-6-luna` en llamadas separadas; compartir modelo puede
compartir sesgos. El juez mide respaldo, no completitud ni verdad externa.

### Reanudar y conservar experimentos

`full_hybrid_checkpoint.jsonl` se guarda localmente y está excluido de Git.
Conserva cada caso terminado y un fingerprint de dataset, corpus, parámetros,
colecciones, modelos y prompts. Para reanudar la misma configuración:

```powershell
.\.venv\Scripts\python.exe -m evals.runner --stage all --output-dir evals/results/full_v2 --resume
```

No repite casos ya terminados. Si se cambian los fingerprints, se exige una
carpeta nueva. No hay garantía de cobro exactamente una vez para una llamada
fallida antes de persistir el caso. El resumen separa el consumo exitoso de los
casos conservados del consumo de embeddings en el proceso actual.

Los reportes antiguos `retrieval_only` conservan `generation_evaluated: false`,
`groundedness: null` y `rejection_accuracy: null` porque no midieron generación.
Los reportes completos tienen `stage: full_pipeline` y métricas por estrategia.

Las pruebas de `tests/` verifican código y contratos con datos simulados donde
corresponde. No son el runner ni una revisión humana del juez.
