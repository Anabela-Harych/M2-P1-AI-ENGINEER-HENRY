# Arquitectura, almacenamiento y modularidad

Nubbix Assist separa tres procesos: construir índices, responder preguntas y
evaluar resultados. Los comandos de ejecución están en el [README](../README.md).
Los formatos de intercambio están en [contratos](contratos.md).

## Flujo del sistema

```mermaid
flowchart TD
    A["Corpus Markdown"] --> B["Ingesta: secciones o tokens fijos"]
    B --> C["Chunks y metadatos"]
    C --> D["Embeddings OpenAI"]
    D --> E["Chroma persistente por estrategia"]
    Q["Pregunta: CLI o UI"] --> F["BM25 + búsqueda vectorial"]
    E --> F
    F --> G["RRF: hasta 5 chunks"]
    G --> H["Generador y validación de citas"]
    H --> I["JSON: respuesta y fuentes, o rechazo"]
    J["Golden revisado"] --> K["Runner de retrieval: precision y recall"]
    G --> K
    I --> L["Juez: afirmaciones contra fuentes citadas"]
    I --> M["Runner: rechazo correcto y falsos rechazos"]
    J --> M
```

1. **Ingesta:** carga los tres documentos, calcula hashes, aplica la estrategia
   elegida y guarda chunks con fuente, sección, posiciones e identificadores.
   Calcula embeddings de los registros faltantes y construye su colección.
2. **Consulta:** abre una colección compatible; BM25 y similitud vectorial
   aportan hasta 10 candidatos cada uno. RRF combina sus posiciones con constante
   60 y selecciona hasta 5 fragmentos. El generador responde con ese contexto.
3. **Salida:** el código valida los IDs citados y construye el JSON público.
   Solo adjunta los chunks citados. Si falta evidencia, publica el rechazo fijo.
4. **Evaluación:** retrieval compara IDs contra el golden. El juez recibe
   afirmaciones y sus chunks citados, sin respuestas esperadas del golden.
   El runner calcula el rechazo por separado con las etiquetas de respondibilidad.

La consulta no carga documentos nuevos ni vuelve a indexar. Requiere un embedding
de pregunta y, cuando hay contexto, una llamada al generador. El juez se utiliza
en evaluación, no en cada conversación normal.

## Responsabilidad de los módulos

| Ubicación | Responsabilidad |
|---|---|
| `ingest/corpus.py` | Lectura del corpus, normalización y hashes |
| `ingest/chunking.py` | Estrategias de segmentación, offsets y IDs |
| `ingest/ingest.py` | Comando que conecta corpus, chunks, embeddings e índice |
| `ingest/status.py` | Inspección local de colecciones y vectores |
| `src/config.py` | Variables de entorno y validación de configuración |
| `src/nubbix_assist/embeddings.py` | Cliente OpenAI para convertir textos en vectores |
| `src/nubbix_assist/vector_store.py` | Persistencia Chroma y reutilización de registros compatibles |
| `src/nubbix_assist/retrieval.py` | BM25, consulta vectorial y RRF |
| `src/nubbix_assist/search.py` | CLI para inspeccionar retrieval sin generar respuestas |
| `src/nubbix_assist/llm/` | Generación estructurada, esquema interno y contrato público |
| `src/nubbix_assist/service.py` | Coordina el RAG una sola vez para CLI y UI; devuelve respuesta y traza separadas |
| `src/nubbix_assist/chat.py` | Lee argumentos, llama al servicio y publica JSON; guarda traza solo si se solicita |
| `prompts/` | Instrucciones y parámetros externos de generación, juez y reformulación |
| `evals/` | Dataset, inspección, métricas, juez y ejecución de experimentos |
| `tests/` | Pruebas técnicas locales; no reemplazan las evals del RAG |

## Almacenamiento y persistencia

| Ruta | Contenido y finalidad | Se versiona |
|---|---|---|
| `data/corpus/` | Tres documentos fuente, sin edición de políticas | Sí |
| `data/chunks/` | JSONL por estrategia y reporte `.summary.json` | Sí |
| `data/chroma/` | Vectores, documentos, metadatos e índice persistente | No; se genera por comando |
| `data/models/` | Pesos y tokenizador del cross-encoder opcional | No; descarga explícita |
| `evals/dataset.jsonl` | Preguntas, evidencias y chunks relevantes esperados | Sí |
| `evals/results/` | Resúmenes, rankings, trazas y registros de revisión | Sí, salvo checkpoints locales |
| `.env` | Credenciales y configuración local | No |
| `.env.example` | Plantilla de configuración sin claves reales | Sí |
| `.venv/` | Dependencias instaladas en el equipo | No |

Los checkpoints `*_checkpoint.jsonl` conservan casos completos para reanudar
evaluaciones sin repetir llamadas exitosas. No son necesarios para consultar
Chroma ni se publican. La respuesta de chat solo se guarda si se solicita una
traza con `--trace`; la UI conserva su última respuesta en la sesión.
La caché de embeddings de preguntas de las evals dura durante cada ejecución,
se comparte entre estrategias y no constituye un repositorio permanente de preguntas.

Chroma usa embeddings explícitos de `text-embedding-3-small`, 1536 dimensiones
en los índices medidos y distancia coseno. La identidad de colección incluye
corpus, estrategia, modelo y manifiesto de chunks. Se valida su contenido antes
de reutilizar registros; repetir la misma ingesta no recalcula vectores existentes.
Cambiar el corpus, el modelo o la segmentación exige generar un índice compatible
y revisar las etiquetas del golden afectadas. No hay una migración automática de etiquetas.

## Extras opcionales

| Extra | Integración |
|---|---|
| UI Streamlit | `ui.py` usa retrieval y generación existentes; permite navegar citas y documentos. No activa expansión ni re-ranking. |
| Cross-encoder | `reranking.py`, flag `--rerank`: reordena un pool RRF de 10 antes de entregar los 5 finales, con valores predeterminados. |
| Query rewriting / multi-query | `query_rewriting.py`, flag `--query-expansion`: corrige la consulta o fusiona rankings de la pregunta recibida y sus variantes. |

Los extras están marcados `EXTRA CREDIT`. Sus resultados y costos se comparan
por separado en la [guía de extras](extras.md), con resumen en el README. Por defecto se conserva secciones + RRF sin expansión
ni cross-encoder. La combinación de ambos extras no tiene evaluación conjunta.

Las decisiones y sus límites están en [decisiones técnicas](technical_decisions.md);
el cumplimiento de la consigna y sus evidencias, en [revisión de entrega](revision_entrega.md).

## Orden sugerido para leer el código

1. `service.py`: flujo de una pregunta y separación entre respuesta y traza.
2. `retrieval.py`: candidatos léxicos/vectoriales y su combinación.
3. `llm/schema.py` y `llm/openai.py`: citas, contrato y generación.
4. `ingest/ingest.py` → `chunking.py` → `vector_store.py`: construcción del índice.
5. `evals/runner.py` → `retrieval_metrics.py` y `generation_evaluation.py`: mediciones.

La UI y la CLI no contienen otra implementación de retrieval ni de generación.
Las evals reutilizan esos componentes, pero coordinan sus propios ciclos para
comparar estrategias, compartir embeddings y conservar checkpoints.
