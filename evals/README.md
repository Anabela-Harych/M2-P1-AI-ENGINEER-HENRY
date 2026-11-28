# Evaluaciones y revisión del dataset

Este directorio separa la revisión humana, el cálculo de métricas y la ejecución
de evaluaciones. **El runner actual mide retrieval; groundedness y rechazo
honesto sobre todo el dataset todavía no se evalúan.**

## Qué hace cada archivo

| Archivo | Qué hace o evalúa | Usa API |
|---|---|---|
| `dataset.jsonl` | Golden dataset: preguntas, respuestas, evidencias y chunks esperados | No |
| `inspect_dataset.py` | Muestra una pregunta y chunks candidatos para revisar sus etiquetas; no calcula métricas | No |
| `retrieval_metrics.py` | Calcula precision, recall y promedios macro a partir de IDs | No |
| `runner.py` | Consulta los dos índices, compara con el golden y guarda métricas por pregunta y estrategia | Sí en `hybrid`/`vector`; no en `bm25` |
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

Los resúmenes son JSON compactos y los detalles son JSONL, un registro por línea.
Los reportes conservan el contenido de las ejecuciones; renombrar archivos no
vuelve a ejecutar modelos. 48 registros son 24 preguntas por dos estrategias,
no 48 preguntas independientes. Las trazas de chat son demostraciones puntuales.

## Qué falta evaluar

Groundedness requiere un juez que contraste afirmaciones con sus fuentes citadas.
El rechazo honesto requiere ejecutar y medir los casos fuera de alcance con el
generador. Por ahora los reportes indican `stage: retrieval_only`,
`generation_evaluated: false`, `groundedness: null` y `rejection_accuracy: null`.

Las pruebas de `tests/` verifican código y contratos con datos simulados donde
corresponde. No son el runner ni una medición de groundedness.
