# Decisiones técnicas y verificaciones

Complemento del [README principal](../README.md). Los comandos de uso están
allí; este documento explica los parámetros y los límites de la implementación.

## Corpus y chunking

Los tres Markdown originales tienen 18 secciones `##`. Se leen como UTF-8,
eliminando el BOM si existe y normalizando los saltos de línea a LF para los offsets.
El corpus original no se reescribe.

| Documento | Tokens `cl100k_base` | Chunks por secciones | Chunks fijos |
|---|---:|---:|---:|
| HR | 735 | 6 | 8 |
| IT | 703 | 6 | 8 |
| Finance | 717 | 6 | 8 |
| Total | 2155 | 18 | 24 |

- **Secciones:** un encabezado `##` delimita cada sección. El título y preámbulo
  se conservan con la primera. Se subdivide por tokens si supera 200, sin overlap.
  En este corpus los chunks tienen entre 73 y 170 tokens: no hubo subdivisiones.
- **Tokens fijos:** máximo 120, overlap nominal 24 (20 %), avance nominal 96.
  No cruza documentos, pero puede cruzar secciones y registra ambas. El último
  fragmento puede ser menor; los chunks actuales tienen entre 31 y 120 tokens.
- Los cortes respetan caracteres Unicode. El tamaño y overlap efectivos pueden
  ajustarse levemente si un límite de token cae dentro de un carácter.

200 y 120 son parámetros iniciales acordados para este corpus breve, no límites
de Chroma ni del generador. Se eligió 200 para conservar políticas cortas juntas
y 120 para una segmentación más fina; la ejecución confirmó 24 chunks, cumpliendo
el mínimo de 20 con una estrategia. No se optimizaron estos tamaños después
de observar los resultados de retrieval.

Para ventanas ideales: `1 + ceil(max(0, N - S) / (S - O))`, con N tokens del
documento, tamaño S y overlap O. El conteo publicado viene de la ejecución real.
Sumar tokens de chunks con overlap cuenta texto repetido.

## Trazabilidad y versiones

Cada chunk incluye ID, contenido, documento, sección, estrategia, posiciones,
conteo de tokens y hashes de documento y corpus. Los offsets son caracteres de
Python desde cero, con inicio inclusivo y final exclusivo.

- `source_sha256`: SHA-256 sobre los bytes originales del documento.
- `corpus_fingerprint`: SHA-256 de un manifiesto ordenado de rutas y hashes.
  Se serializa en JSON UTF-8, claves ordenadas y separadores compactos.
- `strategy_id`: hash de estrategia, parámetros, encoding y versión del chunker.
- `chunk_id`: hash de documento, hash del documento, estrategia y offsets.

Cambiar corpus o cortes requiere revisar las etiquetas afectadas del dataset.
Cambiar solo el modelo de embeddings exige otro índice; no cambia los IDs de
chunks si su contenido y configuración permanecen iguales.

## Embeddings y persistencia

Se usa OpenAI `text-embedding-3-small`, dimensión predeterminada de **1536**.
Documentos y consultas utilizan el mismo modelo. Se envían lotes de hasta 64
chunks; el corpus actual cabe en un lote por estrategia.

Chroma recibe vectores explícitos, sin su modelo de embeddings por defecto.
La distancia es coseno. Sus archivos SQLite y binarios en `data/chroma/` son
administrados por Chroma, no se editan manualmente ni se suben a Git.

La colección se identifica por corpus, estrategia, proveedor, modelo, distancia
y contenido de chunks. Un cambio crea otra colección; no borra la anterior.
Antes de reutilizar un índice se verifican IDs, textos y metadatos. Un índice
parcial puede completarse; una consulta rechaza índices incompletos o alterados.
Un lote fallido antes de persistirse puede necesitar otra solicitud: no hay
garantía de cobro exactamente una vez.

Primera indexación: 2155 tokens API para secciones y 2659 para tokens fijos,
**4814 en total**. Se reabrieron las colecciones y se repitió la ingesta sin red:
0 embeddings nuevos y 0 tokens API. Los `.summary.json` muestran el consumo de
su última ejecución, no el consumo histórico.

## Búsqueda híbrida

BM25 Okapi usa `k1=1.5`, `b=0.75` y `epsilon=0.25`. Se construye en memoria con
los textos de la colección. Documento y pregunta reciben minúsculas,
eliminación de diacríticos y separación por palabras/números. No hay stemming,
expansión de sinónimos ni eliminación de stopwords. Se excluyen candidatos sin
ningún término coincidente; palabras comunes no garantizan relevancia.

Chroma propone hasta 10 vecinos y BM25 hasta 10 candidatos. Se combinan por
RRF, con posiciones desde 1 e igual peso:

```text
score(chunk) = sum(1 / (60 + posición))
```

Un chunk ausente de un ranking no recibe ese aporte. Se ordena de mayor a menor,
se desempata por ID y se conservan hasta 5. RRF evita sumar scores de escalas
distintas. Su score no representa una probabilidad de respuesta correcta.

Los modos vectorial e híbrido consumen un embedding por pregunta. El buscador
no mantiene caché persistente. El runner sí reutiliza el vector en memoria
entre estrategias: 24 solicitudes y 612 tokens por ejecución híbrida observada.
La caché termina con el proceso. BM25 es local y no consume APIs.

RRF 30 dio los mismos promedios que 60; se conservó en
[el experimento separado](../evals/results/rrf_30/retrieval_hybrid_summary.json).
Esto no implica scores ni posiciones idénticos. Se mantiene 60 como configuración
principal. Los resultados no se usaron para modificar las etiquetas.

## Generación y citas

El generador usa OpenAI `gpt-6-luna`, configurado en el proyecto. El prompt externo
define máximo 4096 tokens de salida y razonamiento `low`; no se fija temperatura.
Responses API usa salida estructurada y `store=False`, sin herramientas externas.
Los clientes tienen timeout de 60 segundos y sin reintentos automáticos.

El modelo devuelve afirmaciones con IDs. El programa valida el esquema y exige
IDs del contexto, construye las citas y adjunta solo los chunks usados con sus
textos y fuentes reales. Una salida inválida o un fallo del proveedor se informa
como error técnico, no como rechazo honesto.

Si falta evidencia para responder toda la pregunta, el prompt pide rechazo. El
contrato público devuelve un mensaje fijo con `chunks_related: []`. Si el contexto
está vacío se rechaza sin llamar al generador. Las trazas opcionales guardan
afirmaciones internas, hash del prompt, parámetros, respuesta y consumo.

El prompt se simplificó en la versión 2 conservando el esquema y las reglas de
evidencia, citas y rechazo. Las trazas guardadas corresponden a la versión usada
en su ejecución, identificada por hash; no se regeneraron al editar el prompt.

Validar un ID no demuestra respaldo semántico: el juez evalúa esa relación.
Se probaron matrimonio y acumulación de vacaciones, con respuesta citada y rechazo,
respectivamente. Son ejemplos puntuales, no una evaluación de todo el dataset.

## Verificaciones y límites

Las pruebas técnicas del pipeline base comprueban chunking, contrato de embeddings,
persistencia, ranking, métricas, esquema de generación y citas. Usan vectores o
respuestas simuladas donde corresponde; se ejecutaron además los comandos
reales de ingesta, consulta y runner. No se detectaron conflictos con `pip check`.

Retrieval se midió con el mismo dataset y `top_k` en ambas estrategias. Los
conjuntos de chunks relevantes difieren por el corte y el overlap: no se aísla
el efecto individual del tamaño, la estructura o el solapamiento. No existe un
conjunto independiente de prueba para afirmar generalización. Omitir un chunk
relevante repetido no implica necesariamente perder un hecho de la respuesta.

## Juez y evaluación completa

Se usa `JUDGE_MODEL=gpt-6-luna` con `prompts/groundedness.yaml`, en una llamada
separada del generador. Se comparten proveedor y modelo, no el prompt ni una
conversación. El juez recibe afirmaciones y únicamente sus chunks citados,
sin respuesta esperada. No se usa la etiqueta golden para decidir groundedness.

Cada afirmación se clasifica supported, unsupported o uncertain. Supported
exige extractos literales cuyo texto e ID se validan contra las fuentes citadas.
Groundedness macro promedia la proporción de afirmaciones respaldadas entre
respuestas no vacías. Las respuestas rechazadas tienen score nulo; se reportan
por separado, incluidas las falsas negativas sobre preguntas respondibles.

Se ejecutaron 60 casos: 30 preguntas por dos estrategias. Secciones obtuvo
100 % macro (40/40 afirmaciones), tokens fijos 97,83 % macro (38/39 afirmaciones,
97,44 % agregadas por afirmación). Ambas rechazaron correctamente los seis
casos fuera del corpus, y ambas rechazaron MX05 pese a ser respondible según
las etiquetas. La cobertura fue 23/24 respondibles y la exactitud de
respondibilidad 29/30. No se editaron etiquetas tras observar los resultados.

El juez observó en HR05 con tokens fijos un bono truncado a $20; se mantiene
como error documentado. Estos resultados refuerzan usar secciones, pero no
garantizan ausencia de errores fuera de este dataset. Compartir modelo entre
generador y juez puede introducir sesgo; se recomienda inspeccionar sus veredictos.

El runner completo usa dos trabajadores, hasta cuatro por parámetro. Mantiene
una caché de embeddings de preguntas protegida frente a concurrencia. Cada
caso se persiste en un checkpoint excluido de Git; reanudar exige fingerprints
idénticos de corpus, dataset, parámetros, modelos, prompts y colecciones.
Los errores impiden publicar un resumen completo, no cuentan como rechazos.

Consumo de la ejecución completa: 30 embeddings de preguntas (710 tokens),
60 generaciones (81.734 tokens) y 46 llamadas al juez (45.107 tokens).
Los rechazos sin afirmaciones no llamaron al juez. No se reindexó el corpus.

Referencias de implementación: [tiktoken](https://github.com/openai/tiktoken),
[Chroma](https://docs.trychroma.com/docs/collections/configure),
[rank-bm25](https://github.com/dorianbrown/rank_bm25) y
[salidas estructuradas de OpenAI](https://developers.openai.com/api/docs/guides/structured-outputs).
