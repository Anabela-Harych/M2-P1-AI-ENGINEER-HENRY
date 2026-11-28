# Golden dataset

`dataset.jsonl` contiene 30 preguntas generadas con apoyo de IA y revisadas por la estudiante:

El formato es JSON Lines: un objeto JSON por línea, sin un array externo ni
comas entre registros. Se lee procesando cada línea con `json.loads(line)`.

- 18 preguntas sobre un documento: 6 de HR, 6 de IT y 6 de Finance.
- 6 preguntas que requieren evidencia de varios documentos.
- 6 preguntas fuera del alcance del corpus para evaluar rechazo honesto.

Las 30 preguntas tienen `labeling_status: "reviewed"` tras confirmación explícita
de la estudiante sobre respuestas, evidencias y etiquetas de respondibilidad.
Las 24 preguntas respondibles (HR01–HR06, IT01–IT06, FI01–FI06 y MX01–MX06)
tienen `expected_chunks` completos y ambas estrategias en `reviewed_strategies`,
tras confirmación de las selecciones por la estudiante. Se verificaron IDs,
estrategias, versión del corpus, offsets y cobertura conjunta de las evidencias.
La preparación del etiquetado está completa para el corpus y parámetros actuales;
las métricas todavía no se ejecutaron porque falta implementar el sistema de búsqueda y el runner.
En las preguntas fuera del corpus los chunks esperados de respuesta deben
permanecer vacíos; su validación evalúa rechazo honesto, no recall de chunks.

## Campos

- `question_id`: identificador estable de la pregunta; conserva HR01, IT01, etc.
- `kind`: `directa`, `multidocumento` o `fuera_de_alcance`.
- `area`: área o combinación de áreas consultadas.
- `question`: pregunta del empleado.
- `expected_answer`: respuesta de referencia propuesta; no exige coincidencia literal.
- `answerable`: si el corpus contiene información suficiente para responder.
- `expected_facts`: hechos esperados revisados; vacío para preguntas sin respuesta.
- `evidence`: lista de evidencias con los campos descritos abajo.
- `expected_chunks`: mapa de ID de estrategia a lista de IDs de chunks relevantes.
  Completado para las 24 preguntas respondibles; vacío para las 6 fuera del corpus.
- `labeling_status`: `pending`, `reviewed` o `rejected`.
- `corpus_fingerprint`: SHA-256 del manifiesto del corpus.
- `reviewed_strategies`: IDs de las estrategias cuyo etiquetado de chunks revisó la estudiante; completado para las 24 preguntas respondibles.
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
por separado en `reviewed_strategies`, después de revisar los chunks generados.
Una aprobación de estructura o cantidad no equivale a aprobar cada registro.

Se propone comenzar por HR01–HR06 y continuar por las demás áreas.

El [informe inicial de revisión de las 28 preguntas](revision_propuesta.md)
incluye evidencias, candidatos por estrategia y observaciones. No aprueba
etiquetas ni reemplaza la revisión humana. MX01 se reformuló con confirmación
de la estudiante para incluir gastos cubiertos por HR y procedimiento de
rendición en Finance. Sus etiquetas de chunks también fueron confirmadas.

## Inspección por consola

Desde la raíz del proyecto en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect --question HR04
```

Cambiar `HR04` por el ID deseado. Muestra pregunta, respuesta de referencia,
estado, evidencias y chunks candidatos de cada configuración generada.
La cobertura por evidencia se expresa en caracteres coincidentes; no es una
métrica de retrieval ni una decisión automática de relevancia. Una coincidencia
de unas letras puede no aportar información útil. No modifica archivos ni aprueba
etiquetas. Para casos fuera del corpus muestra el motivo propuesto de rechazo.

## Relación con las evaluaciones

Las evidencias se identifican por documento y sección, independientemente de
la estrategia de chunking. Ambas estrategias ya generan chunks en `data/chunks/`.
La vinculación con los chunks concretos está completada para las 24 preguntas
respondibles, conservando la trazabilidad hasta el corpus. Generar nuevos chunks
no aprueba automáticamente nuevas etiquetas: cualquier cambio requiere revisión.
### Criterio de relevancia confirmado

Se incluye un chunk si aporta al menos un dato necesario para responder,
con contexto suficiente para interpretarlo. Se excluyen coincidencias de letras
o palabras aisladas y datos truncados que no pueden interpretarse correctamente.
Excluir un chunk de los esperados de una pregunta no lo elimina del índice.

Los chunks con evidencia útil repetida pueden ser relevantes: se etiqueta el
conjunto de fragmentos relevantes, no solo un conjunto mínimo suficiente.
La superposición de posiciones sirve para proponer candidatos, no decide su
relevancia automáticamente. Se aplica el mismo criterio a ambas estrategias.
Precision y recall se medirán contra los IDs aprobados de cada estrategia;
la implementación y agregación de las métricas siguen pendientes.

Las preguntas sin respuesta se evaluarán por rechazo honesto separadamente:
no se calculará recall contra un conjunto vacío de chunks relevantes.
La suite ejecutable y el evaluador de groundedness todavía están pendientes.
