# Contratos de datos y validaciones

Esta guía describe los formatos implementados. El JSON de respuesta pública
se distingue de los datos internos del modelo, los chunks y los reportes.
El [README](../README.md) contiene comandos y una respuesta real completa.

## Respuesta pública del chatbot

La CLI `chat.py` devuelve un objeto JSON con exactamente estas claves superiores:

| Campo | Tipo | Contenido |
|---|---|---|
| `user_question` | string | Pregunta recibida; con expansión se conserva la pregunta original |
| `system_answer` | string | Respuesta con IDs completos entre corchetes, o rechazo fijo |
| `chunks_related` | array de objetos | Solo chunks efectivamente citados en la respuesta |

Cada elemento de `chunks_related` contiene:

| Campo | Tipo | Contenido |
|---|---|---|
| `chunk_id` | string | ID estable del fragmento, usado en las citas |
| `source` | string | Ruta relativa del documento, por ejemplo `data/corpus/hr_policies.md` |
| `content` | string | Texto del chunk almacenado en el índice |
| `score` | number | Puntaje del ranking utilizado; no es probabilidad de confianza |

En el flujo base, `score` es RRF. Con `--rerank` es el logit del cross-encoder.
Multi-query usa un segundo RRF entre consultas. La traza identifica el tipo de
score y los parámetros; no se deben comparar numéricamente escalas distintas.

Ejemplo real de rechazo:

```json
{
  "user_question": "¿Se acumulan para el año siguiente las vacaciones que no uso?",
  "system_answer": "No encuentro una respuesta a esa pregunta en la documentación disponible.",
  "chunks_related": []
}
```

El rechazo no afirma que la política niegue ese beneficio: indica que falta
evidencia para contestar. Un error de API, configuración o esquema produce un
error técnico y no se convierte en un rechazo exitoso.

## Salida interna del generador

El LLM produce `GeneratedAnswer`; el programa construye después el JSON público.
La salida interna no es un contrato adicional pedido al usuario.

| Campo | Regla |
|---|---|
| `answerable` | Booleano: permite responder con evidencia o requiere rechazar |
| `claims` | Lista de afirmaciones; cada una tiene `text` y `citation_ids` |
| `refusal_reason` | Vacío si responde; explicación interna no vacía si rechaza |

Los modelos Pydantic son estrictos y no aceptan campos adicionales. El código
de `src/nubbix_assist/llm/schema.py` comprueba que:

- Una respuesta tenga afirmaciones, sin motivo de rechazo.
- Cada afirmación tenga texto sin citas manuales y una lista no vacía de IDs.
- No haya IDs duplicados dentro de una afirmación ni IDs ausentes del contexto.
- Un rechazo tenga motivo y ninguna afirmación.

El programa inserta las citas y adjunta los chunks desde el contexto real.
Validar IDs no garantiza respaldo semántico: eso se mide con el juez.

## Chunk de ingesta

Los JSONL de `data/chunks/` contienen un objeto por línea:

| Campos | Significado |
|---|---|
| `chunk_id`, `content` | Identificador y texto del fragmento |
| `source`, `source_sha256` | Documento original y hash de sus bytes |
| `section` | Encabezado o secciones atravesadas por la ventana |
| `strategy`, `strategy_id` | Nombre de estrategia y hash de su configuración |
| `start_char`, `end_char` | Intervalo del texto normalizado: inicio incluido, fin excluido |
| `token_count` | Tamaño medido con `cl100k_base` |
| `corpus_fingerprint` | Versión del conjunto documental |

Los offsets se aplican al texto leído con `utf-8-sig` y saltos normalizados a LF,
no a offsets de bytes del archivo. Debe cumplirse
`texto_normalizado[start_char:end_char] == content`.
El ID combina fuente, hash documental, estrategia y posiciones. Chroma almacena
ID, documento, metadatos y embedding; el embedding no se publica en cada respuesta.

## Golden dataset

`evals/dataset.jsonl` contiene un objeto por pregunta:

| Campos | Función |
|---|---|
| `question_id`, `question`, `kind`, `area` | Identificación, consulta y clasificación |
| `answerable` | Etiqueta de si el corpus permite responder |
| `expected_answer`, `expected_facts` | Referencia de respuesta y hechos; no exige redacción idéntica |
| `evidence` | Fragmentos literales con fuente, sección, hash y posiciones |
| `expected_chunks` | Mapa de `strategy_id` a lista de IDs relevantes confirmados |
| `labeling_status`, `reviewed_strategies` | Confirmación de revisión del registro y de sus chunks por estrategia |
| `corpus_fingerprint` | Corpus con el cual se construyeron las etiquetas |
| `unanswerable_reason` | Justificación de información ausente, en casos fuera de alcance |

Para las 24 respondibles, cada estrategia debe tener IDs esperados únicos y
presentes en su índice. Las 6 fuera de alcance usan `answerable: false`,
`evidence: []` y `expected_chunks: {}`. No se calcula recall contra un conjunto
esperado vacío. `expected_chunks` es una etiqueta del golden, no un resultado
que deba generar el chatbot al recibir una pregunta nueva.

## Evaluaciones, trazas y revisión de variantes

| Artefacto | Contrato y alcance |
|---|---|
| Resumen de retrieval | Precision/recall macro, configuración e identidad de estrategia |
| Detalles de retrieval | IDs recuperados y esperados, aciertos y omisiones por pregunta |
| Juez de groundedness | Un veredicto por afirmación: `supported`, `unsupported` o `uncertain`; para respaldo exige citas literales verificables en los chunks citados |
| Resumen completo | Retrieval, groundedness y rechazo separados; consumo, modelos y hashes de prompts |
| Traza de `chat --trace` | `retrieval`, `generation` y `response`; amplía la auditoría sin agregar campos al JSON público |
| Variantes de query expansion | Pregunta original, errores controlados, reformulación y alternativa, con uso y latencia |
| `query_variants_review.json` | Confirmaciones humanas vinculadas al SHA256 de las variantes; separado del análisis de IA |

Las variantes y sus reportes conservan su estado histórico al ejecutarse; el
registro separado acredita la confirmación posterior de las 24 por la estudiante.
Así no se reescriben hashes de experimentos medidos para actualizar una revisión.
Los checkpoints permiten reanudar casos compatibles; sus identidades incluyen
dataset, corpus, configuración, modelos y prompts según el evaluador.

Las definiciones y comandos están en la [guía de evals](../evals/README.md).
Estos contratos documentan la implementación; no representan una API HTTP desplegada.
