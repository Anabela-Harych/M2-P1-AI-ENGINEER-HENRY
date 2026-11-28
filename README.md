# Nubbix Assist

Asistente de conocimiento interno que responderá sobre documentación oficial
de Nubbix citando las fuentes utilizadas. Proyecto en desarrollo.

Consultar [la consigna del proyecto](docs/consigna.md).

## Arquitectura y flujo del sistema

Arquitectura en desarrollo: el corpus, el dataset revisado, el chunking y la
integración de embeddings con Chroma están disponibles. La consulta híbrida,
la generación de respuestas y las evaluaciones RAG siguen pendientes.
La elección de modelos de generación y del método híbrido requiere confirmación.

```mermaid
flowchart TD
    A["1. Corpus: HR, IT y Finance"] --> B["2. Dividir en chunks<br/>con dos estrategias"]
    B --> C["3. Generar embeddings<br/>y guardar índices separados en Chroma"]
    D["4. Empleado hace una pregunta"] --> E["5. Búsqueda híbrida<br/>palabras clave + similitud vectorial"]
    C --> E
    E --> F["6. LLM recibe los chunks<br/>y responde en JSON con citas"]
    G["Golden dataset<br/>30 preguntas revisadas; 24 con respuesta y 6 fuera de alcance"] --> H["7. Evaluar ambas estrategias"]
    E --> H
    F --> H
    H --> I["8. Comparar métricas<br/>elegir estrategia y documentar"]
```

### Ejemplo ilustrativo de punta a punta

1. **Documento:** HR establece «Matrimonio: 10 días corridos.».
2. **Ingesta:** se guarda el fragmento como un chunk con identificador, documento
   y sección, se genera su embedding y se indexa. Los índices quedan persistidos;
   consultar no requiere volver a indexar.
3. **Pregunta:** «¿Cuántos días me corresponden por casamiento?».
4. **Recuperación:** la búsqueda híbrida combina coincidencias léxicas y similitud
   semántica para recuperar los chunks pertinentes.
5. **Generación:** el LLM recibe los chunks recuperados y devuelve una respuesta
   respaldada por ellos, con citas rastreables hasta el documento de origen:

```json
{
  "user_question": "¿Cuántos días me corresponden por casamiento?",
  "system_answer": "Te corresponden 10 días corridos [hr_chunk_01].",
  "chunks_related": [
    {
      "chunk_id": "hr_chunk_01",
      "source": "hr_policies.md",
      "content": "Matrimonio: 10 días corridos."
    }
  ]
}
```

Este JSON es ilustrativo, no el resultado de una consulta ejecutada.
`hr_chunk_01` es un identificador de ejemplo; en el sistema deberá corresponder
a un chunk real del índice. La pregunta del ejemplo no se agrega al dataset.

6. **Evaluación:** se compara la recuperación con los chunks esperados del golden
   dataset para medir precision y recall, y se evalúa si la respuesta está
   fundamentada en los chunks recuperados (groundedness). Se comparan las dos
   estrategias con el mismo dataset y el mismo `top_k`.

## Setup inicial en PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Si `.venv` ya existe, comenzar por la activación. Copiar `.env.example` solo
la primera vez para no reemplazar claves existentes.
Completar `OPENAI_API_KEY` y `GEMINI_API_KEY` en `.env` localmente.
Los embeddings usan `EMBEDDING_PROVIDER=openai` y
`EMBEDDING_MODEL=text-embedding-3-small`. Los modelos de generación y juez
siguen pendientes. La indexación solo requiere la clave de OpenAI; Gemini no
interviene en esta etapa.

```powershell
python -m src.config
```

Este comando comprueba presencia de claves; no verifica autenticación ni saldo.
Las variables definidas en la terminal tienen prioridad sobre `.env`.

## Corpus

Los tres documentos provistos ya están incorporados en `data/corpus/`:

- `hr_policies.md`: políticas de HR.
- `it_manual.md`: manual de IT.
- `finance_processes.md`: procesos de Finance.

La carga, el chunking y la integración de embeddings e indexación están implementados.

## Organización

- `src/`: configuración y código del asistente.
- `src/nubbix_assist/llm/`: integración de modelos (pendiente).
- `ingest/`: carga, chunking e indexación por comando; inspección del índice local.
- `evals/`: golden dataset revisado e inspección; suite pendiente.
- `prompts/`: plantillas de prompts (pendiente).
- `tests/`: pruebas de integridad del chunking.
- `ui/`: interfaz (pendiente).
- `docs/consigna.md`: consigna y criterios del proyecto.

Las carpetas pendientes incluyen `.gitkeep` para conservarlas en Git.

## Decisiones y avance

- Chroma: base vectorial local persistente, con una colección por configuración de índice.
- Embeddings: OpenAI, modelo `text-embedding-3-small`.
- Gemini: disponible para una futura función de generación o juez; pendiente de selección.
- Configuración confirmada: `.env`, plantilla sin secretos, `.gitignore` y `python-dotenv`.
- Chunking: por secciones y por tokens fijos con overlap, implementados.
- Modelos y búsqueda híbrida: pendientes de definición e implementación.
- Comparaciones de retrieval, groundedness y conclusiones: pendientes de evaluación.

## Chunking local

Con el entorno activado y las dependencias instaladas:

```powershell
python -m ingest.ingest --strategy sections --max-tokens 200 --overlap-tokens 0
python -m ingest.ingest --strategy fixed_tokens --max-tokens 120 --overlap-tokens 24
```

Alternativa en PowerShell, desde la raíz del proyecto y sin activar el entorno
(requiere haber instalado las dependencias en `.venv`):

```powershell
.\.venv\Scripts\python.exe -m ingest.ingest --strategy sections --max-tokens 200 --overlap-tokens 0
.\.venv\Scripts\python.exe -m ingest.ingest --strategy fixed_tokens --max-tokens 120 --overlap-tokens 24
```

Estos comandos solo cargan el corpus y generan chunks, sin usar claves ni
consumir APIs. Para completar la ingesta hasta el índice, agregar `--index`
como se explica a continuación.
La primera ejecución necesita Internet para descargar el vocabulario público
del tokenizer; luego se reutiliza su caché local.

Se utiliza [tiktoken](https://github.com/openai/tiktoken) con `cl100k_base`
como unidad de medida compartida entre las dos estrategias. Esto no selecciona
un modelo de generación ni de embeddings; tampoco representa necesariamente
la tokenización del modelo que se elija después.

| Estrategia | Parámetros | HR | IT | Finance | Total |
|---|---|---:|---:|---:|---:|
| Por secciones | Máximo 200 tokens, sin overlap | 6 | 6 | 6 | 18 |
| Tokens fijos | Máximo 120 tokens, overlap nominal de 24 | 8 | 8 | 8 | 24 |

Los conteos se obtuvieron ejecutando ambos comandos sobre el corpus actual.
Se cumple el mínimo de 20 chunks con la estrategia de tokens fijos.
Estos números describen los chunks generados, no la calidad de recuperación.
La elección final requiere comparar precision y recall con el mismo `top_k`.
La comparación incluye diferencias de estructura, tamaño y overlap; no aísla
el efecto individual de cada parámetro.

### Origen de los parámetros y datos observados

Los tamaños son parámetros iniciales propuestos durante el desarrollo y
aceptados para esta comparación. No provienen de una exigencia de la consigna,
de un límite de Chroma ni del contexto máximo de un modelo. Todavía no se
optimizaron con métricas de retrieval.

- `--max-tokens`: máximo de tokens del contenido de cada chunk, medidos con
  `cl100k_base`. No es una cantidad de palabras ni el límite de salida del LLM.
- **200 para secciones:** límite inicial para conservar juntas las políticas
  cortas y subdividir solo secciones largas. En la ejecución actual los chunks
  tienen entre 73 y 170 tokens, por lo que ninguna sección requirió subdivisión.
- **120 para tokens fijos:** ventana inicial pequeña para segmentar este corpus
  breve y comprobar el mínimo de 20 chunks. La ejecución produjo 24; esto
  demuestra cumplimiento de cantidad, no mejor calidad de recuperación.
- **24 de overlap:** equivale al 20 % de 120. El avance nominal es
  `120 - 24 = 96` tokens. Se repite contexto en los bordes, con ajustes mínimos
  cuando un límite de token cae dentro de un carácter Unicode.
- **0 para secciones:** no se repite texto entre secciones; se preserva su
  agrupación temática natural.

Medición del corpus completo antes de dividirlo, usando el mismo tokenizer:

| Documento | Secciones `##` | Tokens del documento | Chunks por secciones | Chunks fijos |
|---|---:|---:|---:|---:|
| `hr_policies.md` | 6 | 735 | 6 | 8 |
| `it_manual.md` | 6 | 703 | 6 | 8 |
| `finance_processes.md` | 6 | 717 | 6 | 8 |
| **Total** | **18** | **2155** | **18** | **24** |

Para ventanas ideales de tamaño `S`, overlap `O` y un documento no vacío de
`N` tokens, el conteo se estima como `1 + ceil(max(0, N - S) / (S - O))`.
El código genera las ventanas reales y cuenta sus resultados; ese conteo es
el reportado, porque respeta los límites Unicode. El último chunk puede ser
más corto. Los chunks fijos actuales tienen entre 31 y 120 tokens.

Los tokens repetidos por overlap hacen que sumar los tokens de los chunks
no equivalga al tamaño original del corpus. Los conteos pueden cambiar si se
modifica el corpus, la configuración o el tokenizer.

### Comportamiento y trazabilidad

- Por secciones: cada encabezado `##` delimita una sección; las que superan
  el límite se subdividen por tokens sin overlap. El título y el preámbulo
  se conservan junto a la primera sección. En este corpus ninguna sección
  necesitó subdividirse con el límite de 200 tokens.
- Tokens fijos: recorre cada documento por separado, sin cruzar documentos.
  Puede cruzar secciones; en ese caso registra todos los encabezados afectados.
  Los cortes respetan caracteres Unicode, por lo que el tamaño y el overlap
  efectivo pueden ajustarse levemente en los bordes.
- Cada chunk incluye `chunk_id`, `source`, `source_sha256`, `section`,
  `strategy`, `strategy_id`, `start_char`, `end_char`, `token_count`,
  `corpus_fingerprint` y `content`.
- Los offsets siguen la misma convención del dataset: caracteres desde cero,
  final exclusivo y saltos de línea normalizados a LF.
- Los IDs se calculan de forma determinista a partir del documento, su hash,
  las posiciones y la configuración de estrategia. Cambiar parámetros genera
  otra estrategia y requiere revisar nuevamente sus etiquetas de chunks.

Las salidas se guardan en `data/chunks/`, separadas por nombre e ID de estrategia:
un `.jsonl` con los chunks y un `.summary.json` con parámetros y conteos.
Repetir una configuración reemplaza sus archivos generados; no modifica el corpus.
Cada `.jsonl` guarda un chunk por línea; cada `.summary.json` guarda un único
reporte compacto. Por eso se generan cuatro archivos para las dos estrategias.
El reporte registra configuración, IDs de estrategia y corpus, cantidad total,
cantidad por documento, cumplimiento del mínimo de 20 y ruta de salida.
No contiene métricas de retrieval ni de generación.

Controles de integridad:

```powershell
python -m unittest discover -s tests -v
```

Verifican cobertura del texto, límites de tokens, offsets, Unicode, IDs
reproducibles y el mínimo de chunks. No sustituyen `evals/runner.py`, cuya
implementación y métricas RAG siguen pendientes.

### Primera validación técnica del chunking

Validación ejecutada el 27 de noviembre de 2026 desde la raíz del proyecto,
con el Python del entorno virtual. En PowerShell, sin necesidad de activarlo:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**Resultado: 3 pruebas aprobadas (`Ran 3 tests`, `OK`).**

| Prueba | Controles verificados |
|---|---|
| Integridad y mínimo de chunks | Coincidencia del fingerprint con el dataset, contenido y offsets, cobertura del texto no vacío, límites de tokens, metadatos de sección, IDs únicos y reproducibles, y al menos una estrategia con 20 chunks. |
| Unicode y límites de sección | Conservación exacta de texto con tildes, ñ y emoji; separación por secciones y presencia de overlap en ventanas de tokens fijos. |
| Parámetros inválidos | Rechazo de tamaños no positivos, overlap inválido y estrategias no admitidas. |

La ejecución de los comandos de chunking produjo **18 chunks por secciones**
y **24 por tokens fijos**. Se cumple el mínimo exigido con la segunda estrategia.
Esta validación comprueba integridad técnica; no valida las etiquetas del golden
dataset ni mide precision, recall, groundedness o calidad de las respuestas.

## Embeddings e índice persistente en Chroma

Instalar las dependencias actualizadas en el entorno virtual y completar
`OPENAI_API_KEY` en `.env`. Nunca compartir ese archivo ni subir claves al repo.
El proveedor y modelo confirmados están en `.env.example`:

```text
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
CHROMA_PATH=data/chroma
```

Desde la raíz del proyecto, una ejecución de cero al índice por estrategia:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ingest.ingest --strategy sections --max-tokens 200 --overlap-tokens 0 --index
.\.venv\Scripts\python.exe -m ingest.ingest --strategy fixed_tokens --max-tokens 120 --overlap-tokens 24 --index
```

`--index` envía el contenido de los chunks a la API de embeddings de OpenAI.
Usa la misma `OPENAI_API_KEY`, sin generar texto ni llamar a Gemini. Conserva
la dimensión predeterminada del modelo. Se procesan lotes de hasta 64 chunks;
el corpus actual cabe en un lote por estrategia. No hay reintentos automáticos
del cliente de OpenAI: los errores permiten revisar conexión, saldo y límites
antes de repetir el comando.

Chroma recibe los vectores explícitamente con `embedding_function=None`, por
lo que no descarga ni ejecuta un modelo de embeddings local. Se utiliza distancia
coseno para comparar la dirección de los vectores. Referencias:
[API de embeddings](https://developers.openai.com/api/reference/python/resources/embeddings/methods/create)
y [configuración de Chroma](https://docs.trychroma.com/docs/collections/configure).

### Persistencia y reutilización

- Los índices se guardan en `data/chroma/`, excluido de Git. Al clonar el proyecto,
  cada persona configura su clave y los genera con los comandos anteriores.
- Cada colección tiene un nombre derivado de estrategia, corpus, modelo,
  proveedor, distancia y contenido de los chunks. Cambiar cualquiera de estos
  datos crea una colección distinta, sin borrar el índice anterior.
- Antes de reutilizar registros, se verifican los IDs, documentos y metadatos
  persistidos. Solo se generan embeddings para los chunks faltantes.
- Repetir la ingesta sobre una colección completa informa `new_embeddings: 0`
  y `api_tokens_this_run: 0`, sin llamar a OpenAI. Los tokens del reporte
  corresponden a la ejecución actual, no al consumo histórico acumulado.
- Un fallo puede dejar una colección incompleta. Repetir el mismo comando
  reanuda los chunks faltantes; un lote que falló antes de persistirse puede
  requerir otra llamada al proveedor. No hay garantía de cobro exactamente una vez.

El `.summary.json` de cada estrategia incorpora un objeto `index` con nombre
de colección, modelo, ruta persistente, cantidad indexada, embeddings nuevos y
reutilizados, y tokens informados por la API en esa ejecución.

### Ver las colecciones sin consumir APIs

```powershell
.\.venv\Scripts\python.exe -m ingest.status
```

Para comprobar además la dimensión real y consultar con un vector ya guardado:

```powershell
.\.venv\Scripts\python.exe -m ingest.status --check-vectors
```

En ambas colecciones se verificó `dimensions: 1536`,
`same_chunk_retrieved: true` y distancia coseno prácticamente cero. Esta prueba
local no consume OpenAI ni demuestra calidad ante una pregunta nueva.

Muestra las colecciones persistidas, cantidades y metadatos; no genera vectores
ni reindexa. Esto no es aún el servicio de consulta híbrida ni la respuesta JSON
del chatbot. Las pruebas de indexación usan vectores simulados para comprobar
persistencia, consulta vectorial, reutilización y separación entre modelos;
no prueban calidad semántica del modelo real ni reemplazan los evals RAG.

### Validación de la indexación

Se ejecutó la ingesta real con `text-embedding-3-small` sobre el corpus actual:

| Estrategia | Vectores persistidos | Tokens API en la primera indexación | Embeddings nuevos al repetir | Tokens API al repetir |
|---|---:|---:|---:|---:|
| Secciones | 18 | 2155 | 0 | 0 |
| Tokens fijos | 24 | 2659 | 0 | 0 |
| **Total** | **42** | **4814** | **0** | **0** |

Las dos colecciones se reabrieron desde otro proceso con `ingest.status`.
Se repitieron ambas ingestas sin acceso de red y se reutilizaron todos los
registros. Los resúmenes actuales reflejan esa última ejecución (cero tokens),
mientras esta tabla conserva el consumo observado en la creación inicial.

La suite local tiene **8 pruebas aprobadas**: 3 de chunking, 2 del contrato de
embeddings con respuestas simuladas y 3 de Chroma con vectores simulados.
Se corrigió el cierre de clientes para liberar los archivos en Windows.
`python -m pip check` no detectó dependencias incompatibles.
Estos resultados comprueban integración y persistencia, no precision, recall
ni groundedness, cuya evaluación sigue pendiente.

## Golden dataset

Se prepararon [30 preguntas propuestas](evals/dataset.jsonl): 18 sobre un
documento (6 por área), 6 que cruzan documentos y 6 fuera del corpus.
Incluyen respuestas de referencia y evidencias por documento y sección.
Las 30 preguntas tienen respuestas, evidencias y etiquetas de respondibilidad
revisadas por confirmación de la estudiante. Las 24 preguntas respondibles tienen
chunks esperados etiquetados y confirmados para ambas estrategias. Las 6 fuera
de alcance conservan mapas de chunks vacíos para evaluar rechazo honesto.
Se verificaron existencia de IDs, estrategias, versión del corpus, offsets y
cobertura de las evidencias. Todavía no se ejecutaron métricas: faltan búsqueda
híbrida, generación y runner. Consultar [el procedimiento de revisión](evals/README.md).

Para inspeccionar una pregunta y sus chunks candidatos, sin modificar etiquetas:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect --question HR04
```

El comando muestra evidencias y fragmentos coincidentes de ambas estrategias.
La superposición de texto no equivale a relevancia: la selección requiere
revisión humana. Este comando no ejecuta búsqueda ni evaluaciones RAG.

### Cobertura de tipos de preguntas

| Tipo | Registros | Cobertura |
|---|---|---|
| Directa | HR01–HR06, IT01–IT06, FI01–FI06 | Consultan políticas concretas de un documento. |
| Con sinónimos o reformulaciones | IT02, IT03, MX06 | Usan «notebook», «longitud y vencimiento» o «trabajar desde casa» en lugar de las expresiones del corpus. |
| Cruza documentos | MX01–MX06 | Requieren información de dos documentos. |
| Con distractor cercano | HR02, HR04, IT05, FI03, FI04 | Exigen distinguir licencias, umbrales de ausencias, SLA o rangos de aprobación cercanos en el texto. |
| Fuera de alcance (bonus) | OS01–OS06 | Piden información no especificada en el corpus. |

Los tipos pueden superponerse: una pregunta directa también puede contener
distractores cercanos. Los registros de sinónimos y distractores son ejemplos
de cobertura, no categorías adicionales en el campo `kind`. La cobertura de
sinónimos es limitada y no elimina todo el vocabulario compartido con el corpus.
Este cuadro describe el diseño propuesto; no implica que las respuestas,
fuentes o etiquetas hayan sido validadas por la estudiante.


