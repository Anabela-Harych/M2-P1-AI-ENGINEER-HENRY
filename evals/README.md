# Golden dataset

`dataset.jsonl` contiene 30 propuestas generadas con apoyo de IA:

El formato es JSON Lines: un objeto JSON por línea, sin un array externo ni
comas entre registros. Se lee procesando cada línea con `json.loads(line)`.

- 18 preguntas sobre un documento: 6 de HR, 6 de IT y 6 de Finance.
- 6 preguntas que requieren evidencia de varios documentos.
- 6 preguntas fuera del alcance del corpus para evaluar rechazo honesto.

Todas tienen `labeling_status: "pending"`. No constituyen todavía un golden
dataset validado y no deben usarse para publicar métricas.

## Campos

- `question_id`: identificador estable de la pregunta; conserva HR01, IT01, etc.
- `kind`: `directa`, `multidocumento` o `fuera_de_alcance`.
- `area`: área o combinación de áreas consultadas.
- `question`: pregunta del empleado.
- `expected_answer`: respuesta de referencia propuesta; no exige coincidencia literal.
- `answerable`: si el corpus contiene información suficiente para responder.
- `expected_facts`: hechos esperados propuestos, pendientes de revisión; vacío para preguntas sin respuesta.
- `evidence`: lista de evidencias con los campos descritos abajo.
- `expected_chunks`: mapa de ID de estrategia a lista de IDs de chunks relevantes.
  Actualmente vacío; se completará para las dos estrategias después del chunking y su revisión.
- `labeling_status`: `pending`, `reviewed` o `rejected`.
- `corpus_fingerprint`: SHA-256 del manifiesto del corpus.
- `reviewed_strategies`: IDs de las estrategias cuyo etiquetado de chunks revisó la estudiante; actualmente vacío.
- `unanswerable_reason`: motivo de falta de información, para preguntas fuera del corpus.

Las preguntas fuera del corpus tienen `evidence: []`: no se inventan fuentes
para una respuesta ausente. Debe comprobarse su ausencia revisando los tres documentos.

## Evidencia y versiones del corpus

Cada evidencia contiene `source` (ruta relativa al repositorio), `section`,
`source_sha256`, `start_char`, `end_char` y `excerpt`.
El hash del documento se calcula sobre sus bytes originales. Las posiciones se
cuentan como caracteres de Python, desde cero, sobre el texto leído con
`encoding="utf-8-sig"` y saltos de línea normalizados a LF. El inicio es inclusivo
y el final exclusivo: `text[start_char:end_char] == excerpt`.

El fingerprint se calcula sobre una lista de objetos `source` y `source_sha256`,
ordenada por ruta. Se serializa con `json.dumps(manifest, ensure_ascii=False,
sort_keys=True, separators=(',', ':'))`, se codifica en UTF-8 y se aplica SHA-256.
Un cambio de bytes en los documentos requiere comprobar y revisar las etiquetas
afectadas antes de reutilizar las evaluaciones.

## Revisión humana obligatoria

Para cada pregunta, la estudiante debe leer las secciones del corpus, verificar
la respuesta completa y confirmar las fuentes y la etiqueta `answerable`.
En preguntas que cruzan documentos, comprobar que se necesitan ambas fuentes.
Corregir cualquier error antes de cambiar `labeling_status` a `reviewed`.
Revisar también los hechos esperados: pueden necesitar separarse en hechos más
pequeños o reformularse. La revisión de los chunks por estrategia se registra
por separado en `reviewed_strategies`, después de implementar el chunking.
Una aprobación de estructura o cantidad no equivale a aprobar cada registro.

Se propone comenzar por HR01–HR06 y continuar por las demás áreas.

## Relación con las evaluaciones

Las evidencias se identifican por documento y sección, independientemente de
la estrategia de chunking. La vinculación con los chunks concretos se implementará
cuando estén definidas las estrategias, conservando la trazabilidad hasta el corpus.
La regla para decidir qué chunks son relevantes y cómo agregarlos para precision
y recall todavía requiere definición y confirmación.

Las preguntas sin respuesta se evaluarán por rechazo honesto separadamente:
no se calculará recall contra un conjunto vacío de chunks relevantes.
La suite ejecutable y el evaluador de groundedness todavía están pendientes.
