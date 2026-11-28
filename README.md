# Nubbix Assist

Chatbot de conocimiento interno que responde sobre políticas de HR, IT y Finance
con citas rastreables a los documentos originales. Proyecto integrador RAG.

**Estado:** ingesta, índices persistentes, búsqueda híbrida y chatbot funcionan.
Retrieval ya está medido; la evaluación de groundedness y rechazo honesto está pendiente.

## Flujo

```mermaid
flowchart TD
    A["3 documentos Markdown"] --> B["Chunks: secciones o tokens fijos"]
    B --> C["Embeddings OpenAI"] --> D["Chroma persistente: una colección por estrategia"]
    Q["Pregunta del empleado"] --> E["BM25 + búsqueda vectorial"]
    D --> E
    E --> F["RRF: hasta 5 chunks"] --> G["Generador OpenAI + validación de citas"]
    G --> R["JSON con respuesta y fuentes, o rechazo"]
    H["Golden dataset revisado"] --> I["Runner: precision y recall"]
    E --> I
    R -. "pendiente" .-> J["Juez: groundedness y evaluación de rechazo"]
```

## 1. Preparar el entorno

Probado en Windows con Python 3.14 y PowerShell. Ejecutar todos los comandos
**desde la raíz del repositorio**. Se necesita Internet para instalar dependencias,
obtener el vocabulario del tokenizer la primera vez y llamar a las APIs.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Si `.venv` ya existe, omitir su creación. Completar la clave en `.env`:

```dotenv
OPENAI_API_KEY=tu_clave
OPENAI_MODEL=gpt-6-luna
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
CHROMA_PATH=data/chroma
```

La misma clave permite embeddings y generación. Gemini no se usa en el flujo
actual. `.env`, `.venv/` y `data/chroma/` están excluidos de Git.

## 2. Crear los índices

Los tres documentos originales ya están en `data/corpus/`:

| Archivo | Contenido |
|---|---|
| `hr_policies.md` | Licencias, beneficios y modalidad de trabajo |
| `it_manual.md` | Accesos, equipos y seguridad |
| `finance_processes.md` | Reintegros, compras y pagos |

Un comando por estrategia carga el corpus, genera chunks, calcula embeddings
con `text-embedding-3-small` y los guarda en Chroma:

```powershell
.\.venv\Scripts\python.exe -m ingest.ingest --strategy sections --max-tokens 200 --overlap-tokens 0 --index
.\.venv\Scripts\python.exe -m ingest.ingest --strategy fixed_tokens --max-tokens 120 --overlap-tokens 24 --index
```

| Estrategia | Corte | Overlap | Chunks |
|---|---|---:|---:|
| `sections` | Encabezados Markdown; subdividir si supera 200 tokens | 0 | 18 |
| `fixed_tokens` | Ventanas de hasta 120 tokens | 24 tokens | 24 |

Se cumple el mínimo de 20 chunks con tokens fijos. Ambos usan `cl100k_base`.
Los tamaños son parámetros iniciales acordados para este corpus, no límites del
modelo. Cada chunk conserva fuente, sección, posición, estrategia e ID estable.

- `data/chunks/`: un JSONL de chunks y un reporte `.summary.json` por estrategia.
- `data/chroma/`: base persistente local. Otra persona debe generarla con su clave.
- Repetir la misma ingesta reutiliza los vectores: no consume embeddings nuevos.
- Para generar **solo chunks**, ejecutar los mismos comandos sin `--index`.

Comprobar cantidad y dimensión de los vectores, sin consumir APIs:

```powershell
.\.venv\Scripts\python.exe -m ingest.status --check-vectors
```

Resultado verificado: 18 y 24 registros, **1536 dimensiones**, recuperación del
mismo chunk al consultar con su vector. No es una prueba de calidad semántica.

## 3. Consultar el chatbot

```powershell
.\.venv\Scripts\python.exe -m src.nubbix_assist.chat --question "¿Cuántos días me corresponden por casamiento?"
```

Usa `sections` por defecto. Para comparar el otro índice, agregar
`--strategy fixed_tokens`. La consulta no reindexa documentos; consume el
embedding de la pregunta y la generación de la respuesta.

La siguiente es una respuesta real del comando:

```json
{
  "user_question": "¿Cuántos días me corresponden por casamiento?",
  "system_answer": "Te corresponden 10 días corridos de licencia remunerada por matrimonio. [0c68b57a174c0981808eb3a9122c21b46f4af4b942ed654e463f0bed195ec118]",
  "chunks_related": [
    {
      "chunk_id": "0c68b57a174c0981808eb3a9122c21b46f4af4b942ed654e463f0bed195ec118",
      "source": "data/corpus/hr_policies.md",
      "content": "# Políticas de Recursos Humanos - Nubbix\n\n## Licencias y Vacaciones\nTodos los empleados con más de 6 meses en Nubbix tienen derecho a 14 días corridos de vacaciones anuales. Las solicitudes deben ingresarse en el portal de People con al menos 15 días de anticipación.\nExisten licencias especiales remuneradas:\n- Nacimiento o adopción: 15 días corridos para el progenitor no gestante.\n- Matrimonio: 10 días corridos.\n- Fallecimiento de familiar directo (padres, hijos, cónyuge): 3 días hábiles.\n- Días por estudio: Hasta 10 días al año para exámenes universitarios (máximo 2 días por examen).\n\n",
      "score": 0.03278688524590164
    }
  ]
}
```

`chunk_id` identifica el fragmento, `source` su documento y `content` su texto.
`score` es el puntaje RRF del buscador, no una probabilidad de confianza.
El programa comprueba que las citas existan en el contexto y adjunta solo las
fuentes citadas. Falta evaluar si respaldan semánticamente cada afirmación.

Si la información no está documentada, responde honestamente y sin fuentes:

```powershell
.\.venv\Scripts\python.exe -m src.nubbix_assist.chat --question "¿Se acumulan para el año siguiente las vacaciones que no uso?"
```

Resultado probado: «No encuentro una respuesta a esa pregunta en la documentación
disponible», con `chunks_related: []`. Son ejemplos puntuales, no una tasa de rechazo.

## 4. Entender la búsqueda híbrida

| Componente | Función | Configuración |
|---|---|---|
| BM25 | Coincidencias de términos | Hasta 10 candidatos |
| Chroma | Similitud semántica con el vector de la pregunta | Hasta 10 candidatos; distancia coseno |
| RRF | Combina las posiciones de los dos rankings | Constante 60; máximo final `top_k=5` |
| Generador | Responde solo con contexto y cita cada afirmación | `gpt-6-luna`; prompt externo |

```text
RRF(chunk) = suma de 1 / (60 + posición en cada ranking)
```

Para ver los fragmentos y sus rankings sin generar una respuesta:

```powershell
.\.venv\Scripts\python.exe -m src.nubbix_assist.search --strategy sections --question "¿Cuántos días me corresponden por casamiento?"
```

Se puede agregar `--mode bm25` o `--mode vector`. BM25 es local; los modos
vectorial e híbrido consumen el embedding de la pregunta.

## 5. Evaluar y comparar

El [golden dataset](evals/dataset.jsonl) tiene **30 preguntas revisadas**: 18 de
un documento, 6 que cruzan documentos y 6 fuera de alcance. Incluye reformulaciones
y distractores cercanos. Las 24 respondibles tienen chunks esperados confirmados
para ambas estrategias; las 6 restantes conservan mapas vacíos.

```powershell
.\.venv\Scripts\python.exe -m evals.runner --mode hybrid --top-k 5 --candidates 10 --rrf-constant 60
```

El runner compara IDs recuperados con los esperados sobre las mismas 24 preguntas:

- **Precision:** relevantes recuperados / total recuperado.
- **Recall:** relevantes recuperados / total relevante esperado.
- **Macro:** promedio por pregunta, con el mismo peso para todas.

| Búsqueda | Chunking | Precision macro | Recall macro |
|---|---|---:|---:|
| BM25 | Secciones | 24,17 % | 95,83 % |
| BM25 | Tokens fijos | 30,00 % | 88,19 % |
| Híbrida RRF | Secciones | 25,00 % | 100,00 % |
| Híbrida RRF | Tokens fijos | 31,67 % | 91,67 % |

**Decisión:** secciones para generar, priorizando el recall completo de la evidencia
en este corpus. Tokens fijos tiene mayor precisión, pero omitió chunks esperados
en cinco preguntas. El overlap y los distintos conjuntos relevantes influyen en
la comparación. Estos resultados no garantizan desempeño en preguntas nuevas.

Los reportes están en `evals/results/retrieval_hybrid_summary.json` y `retrieval_hybrid_details.jsonl`:
resumen y detalle de 24 preguntas por 2 estrategias. La ejecución híbrida observada
consumió **612 tokens API**, reutilizando cada embedding entre estrategias solo
durante esa ejecución. El corpus no se vuelve a embeddear.

Cada modo reemplaza sus reportes al terminar. Para conservar un experimento:

```powershell
.\.venv\Scripts\python.exe -m evals.runner --rrf-constant 30 --output-dir evals/results/nuevo_experimento_rrf_30
```

Ya se conservó RRF 30 en [una carpeta aparte](evals/results/rrf_30/retrieval_hybrid_summary.json):
dio los mismos promedios. RRF 60 sigue siendo la configuración principal.
Para evaluar solo BM25 sin consumo API, usar `--mode bm25`.

**Pendiente:** el runner todavía no mide generación, groundedness ni rechazo
honesto. Las seis preguntas fuera de alcance se excluyen de precision/recall;
no se interpretan como seis rechazos acertados.

## 6. Inspeccionar datos y ejecutar pruebas técnicas

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question HR04
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

La inspección no modifica etiquetas ni consume API. Las **23 pruebas técnicas**
aprobadas verifican integridad, índices, rankings, métricas y contrato de citas;
no reemplazan el runner ni el futuro juez de groundedness.

## Organización y próximos pasos

| Ruta | Responsabilidad |
|---|---|
| `ingest/` | Carga, chunking, indexación y estado de Chroma |
| `src/nubbix_assist/` | Embeddings, búsqueda y CLI del chatbot |
| `prompts/generation.yaml` | Instrucciones y parámetros de generación |
| `evals/` | Dataset, inspección, métricas, runner y reportes |
| `tests/` | Pruebas técnicas sin consumir APIs |
| `docs/` | Consigna y decisiones técnicas |

Detalles: [decisiones técnicas](docs/technical_decisions.md),
[guía de evaluaciones](evals/README.md) y [consigna](docs/consigna.md).
Las trazas opcionales se guardan con `chat --trace ruta.json`; ver
[ejemplo con respuesta](evals/results/chat_answerable_trace.json) y
[ejemplo de rechazo](evals/results/chat_out_of_scope_trace.json).

Falta elegir e implementar el juez con prompt externo, medir groundedness y
rechazo honesto en el dataset y validar todo desde un clon limpio. La síntesis
de uso de IA se mantiene local por decisión de la estudiante; falta preparar
su inclusión en la entrega. Una interfaz gráfica es opcional: la CLI cubre el uso.
