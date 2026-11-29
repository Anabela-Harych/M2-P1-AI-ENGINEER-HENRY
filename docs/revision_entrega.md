# Revisión de entrega de Nubbix Assist

Revisión local del 29/11/2026 contra la consigna, los archivos y los reportes.
Los requisitos funcionales están implementados y tienen evidencia de ejecución.
La publicación y el acceso público al repositorio todavía deben comprobarse.

## Lo primordial: requisitos obligatorios

| Orden | Qué se hizo | Dónde verlo | Estado y evidencia |
|---|---|---|---|
| 1. Configuración | Entorno Python, dependencias, variables de entorno y modelos separados por función | `requirements.txt`, `.env.example`, `src/config.py`; README, paso 1 | Configuración documentada; credenciales reales excluidas de Git |
| 2. Corpus | Carga de los tres documentos de HR, IT y Finance; hashes para controlar su versión | `data/corpus/`, `ingest/corpus.py` | Los hashes actuales coinciden con los de los reportes |
| 3. Chunking | Secciones con máximo 200 tokens y ventanas de 120 con overlap 24; IDs, posiciones, fuente, sección y estrategia | `ingest/chunking.py`, `data/chunks/` | 18 y 24 chunks; cumple el mínimo de 20 con una estrategia |
| 4. Ingesta completa | Un comando por estrategia carga, divide, calcula embeddings y guarda el índice | `ingest/ingest.py`; README, paso 2 | Ejecución desde cero verificada; repetir reutiliza registros compatibles |
| 5. Embeddings e índice | `text-embedding-3-small`, 1536 dimensiones, Chroma persistente y colección separada por estrategia | `src/nubbix_assist/embeddings.py`, `vector_store.py`, `ingest/status.py` | Consultar no reindexa; índice local generado en `data/chroma/`, excluido del repo |
| 6. Retrieval híbrido | BM25 y búsqueda vectorial, 10 candidatos por componente, RRF 60, top_k=5 | `src/nubbix_assist/retrieval.py`, `search.py`; README, paso 3 | Implementado y medido en ambas estrategias |
| 7. Chatbot y citas | Servicio común de CLI/UI, generación desde contexto, IDs validados y JSON con las tres claves requeridas | `src/nubbix_assist/service.py`, `chat.py`, `llm/openai.py`, `llm/schema.py`, `prompts/generation.yaml`; README, paso 3 | Respuestas reales con `user_question`, `system_answer`, `chunks_related`; fuente y contenido rastreables |
| 8. Golden | 30 preguntas: 18 de un documento, 6 multidocumento y 6 fuera de alcance; incluye paráfrasis y distractores | `evals/dataset.jsonl`, `evals/inspect_dataset.py` | 30 revisadas; 24 respondibles con chunks esperados confirmados para ambas estrategias |
| 9. Métricas de retrieval | Precision/recall por IDs y promedios macro, separados de generación | `evals/runner.py`, `retrieval_metrics.py`, `evals/results/retrieval_hybrid_summary.json` | Mismo corpus, golden y top_k=5; preguntas fuera de alcance excluidas de precision/recall |
| 10. Groundedness | Juez con prompt externo y llamada separada; verifica afirmaciones contra chunks citados | `prompts/groundedness.yaml`, `evals/groundedness.py`, `generation_evaluation.py`, `evals/results/full_v2/` | 60 casos de generación, 30 por estrategia; rechazos sin afirmaciones no inflan groundedness |
| 11. Comparación y decisión | Tabla de retrieval y selección de secciones por cobertura de evidencia | README, paso 4; `docs/technical_decisions.md` | Decisión fundamentada con métricas, con límites y errores informados |
| 12. Código y ejecución | Separación `ingest/`, `src/`, `evals/`; prompts externos, comandos, ejemplos y resultados | `README.md`, `evals/README.md`, `tests/`, `docs/reproducibility.md` | 48 pruebas técnicas aprobadas; clon aislado del pipeline base verificado |

El punto 7 se satisface con la CLI: una UI no es requisito obligatorio.
Los resultados no implican que todas las respuestas sean correctas.

## Proceso de punta a punta

1. **Preparar:** instalar dependencias, copiar `.env.example` y cargar la clave propia.
2. **Indexar:** ejecutar ingesta por estrategia. Corpus → chunks → embeddings → Chroma.
3. **Consultar:** recibir pregunta → BM25 + vectorial → RRF → contexto → generador → citas validadas → JSON.
4. **Evaluar retrieval:** comparar chunks recuperados con los esperados del golden.
5. **Evaluar generación:** contrastar afirmaciones con sus fuentes mediante el juez; medir rechazo por separado.
6. **Decidir:** comparar las estrategias con el mismo dataset y parámetros; guardar evidencia y documentar límites.

Los comandos para estas etapas están en el README; ingesta y consulta están separadas.

## Resultados principales

| Estrategia híbrida, top_k=5 | Precision | Recall | Groundedness macro | Rechazo correcto fuera de alcance |
|---|---:|---:|---:|---:|
| Secciones | 25,00 % | 100,00 % | 100,00 % | 6/6 |
| Tokens fijos | 31,67 % | 91,67 % | 97,83 % | 6/6 |

Fuente: `evals/results/full_v2/full_hybrid_summary.json` y detalles de 60 casos.
Ambas estrategias respondieron 23/24 preguntas respondibles y rechazaron MX05
incorrectamente. En tokens fijos se detectó una afirmación con un monto truncado
en HR05. El juez usa el mismo modelo que el generador: puede compartir sesgos.
Groundedness no mide completitud. Secciones + RRF permanece como configuración principal.

## Bonus y extras: separados de la aprobación obligatoria

| Funcionalidad | Qué se hizo y efecto medido | Dónde verlo |
|---|---|---|
| Bonus: rechazo honesto | OS01–OS06 sin evidencia suficiente; 6/6 rechazos correctos, más un falso rechazo por estrategia | Dataset, sección Bonus del README, `evals/results/chat_out_of_scope_trace.json`, resultados completos |
| UI mínima | Streamlit con citas navegables, documento completo y JSON descargable; conserva el pipeline base | `src/nubbix_assist/ui.py`, `requirements-ui.txt`; README, extra UI |
| Cross-encoder | ONNX multilingüe cuantizado; recall fijo 91,67 % → 97,22 %, +1,35 s medios; secciones conserva 100 %, +1,54 s | `reranking.py`, `evals/reranking_comparison.py`, `evals/results/extra_reranking/` |
| Query rewriting / multi-query | Diagnóstico con ruido: recall fijo 89,58 % → 91,67 % con rewrite y 95,14 % con multi-query; reformulación +2,06 s medios de API; secciones conserva 100 % | `query_rewriting.py`, `prompts/query_rewriting.yaml`, `evals/query_expansion_comparison.py`, `evals/results/extra_query_expansion/` |

Los módulos `reranking.py` y `query_rewriting.py` están en `src/nubbix_assist/`.
Los extras tienen comentarios `EXTRA CREDIT`, comandos y costos documentados.
Re-ranking y expansión están desactivados por defecto: no aumentaron el recall
de secciones y agregaron latencia. No se midió su groundedness ni su combinación.
El tiempo del cross-encoder es local, sin red ni carga del modelo; no es la
latencia completa del chatbot. Las variantes de expansión siguen siendo sintéticas;
la estudiante confirmó su equivalencia de intención (24/24) el 29/11/2026 en
`query_variants_review.json`, dentro de la carpeta de resultados del extra.

## Verificaciones y cierre

- Se revalidaron los hashes del corpus, dataset, prompts principales y variantes frente a los reportes.
- Las 48 pruebas actuales pasan sin llamadas API; no se repitieron las evaluaciones pagas en esta revisión.
- El pipeline base se probó en un clon local aislado con entorno nuevo; los extras se comprobaron después en el entorno de trabajo. No se afirma un clon limpio posterior de todos los extras.
- La estudiante informó haber probado manualmente la UI; también existe la comprobación con respuestas simuladas.
- `.env`, `.venv/`, `data/chroma/`, `data/models/` y checkpoints locales están excluidos de Git.
- La síntesis de IA está incluida en `docs/uso_ia.md` y enlazada desde el README, por confirmación de la estudiante.
- La implementación quedó registrada en el commit `b10f5ce`. La publicación y el acceso público deben comprobarse después del push; los commits posteriores se consultan en el historial Git.

## Revisión de legibilidad y duplicación

- CLI y UI llaman a `service.answer_question`; se eliminó la coordinación RAG repetida entre interfaces.
- Los módulos y las funciones principales explican propósito, entradas/salidas y decisiones que no resultan evidentes al leer una línea.
- El README conserva el proceso obligatorio y el acceso a la UI. Instalación avanzada y experimentos opcionales se concentran en [extras](extras.md).
- Arquitectura describe componentes; contratos describe formatos; decisiones técnicas explica motivos; esta lista registra cumplimiento. Se enlazan en lugar de copiar secciones completas.
- El análisis por hash y AST no detectó archivos idénticos ni cuerpos completos no triviales de funciones idénticos en fuentes y documentación.
- Se conservaron corpus, chunks, golden, confirmaciones, prompts y reportes: las ejecuciones distintas son evidencia, no copias que deban borrarse.
- Se corrigió el cierre de clientes de embeddings y se agregaron pruebas de flujo compartido y liberación de recursos, también ante errores.
- Tras el cambio pasaron 48 pruebas y 48 casos BM25 sobre Chroma reprodujeron sus métricas sin llamadas API. La UI se comprobó con el servicio simulado, sin repetir consultas al redibujar.
- Se agregó una integración que ejecuta ingesta y consulta por sus CLIs reales para ambas estrategias, con Chroma temporal y solo APIs externas simuladas. Incluye respuesta con citas y rechazo sin reindexación.
- Se verificó UTF-8 estricto y ausencia de patrones habituales de mojibake; las comprobaciones quedaron como pruebas de regresión. El corpus no se reescribió.
- Se capturó la UI con una respuesta real de matrimonio y se comprobó la navegación a HR; la captura inicial se muestra al principio del README y la fuente en la guía de extras.

- Se midieron etapas de ingesta en una base temporal y tres consultas reales; el [informe de tiempos](tiempos.md) separa API/red de trabajo local y aclara las limitaciones de la muestra.

No quedan funcionalidades obligatorias pendientes identificadas en esta revisión.
El cierre pendiente corresponde a publicación y entrega, no a garantizar una nota de la rúbrica.
