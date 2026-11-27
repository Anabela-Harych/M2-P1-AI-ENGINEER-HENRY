# Nubbix Assist

Asistente de conocimiento interno que responderá sobre documentación oficial
de Nubbix citando las fuentes utilizadas. Proyecto en desarrollo.

Consultar [la consigna del proyecto](docs/consigna.md).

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
Los modelos y la asignación de roles a los proveedores están pendientes de confirmación.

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

Su procesamiento e indexación están pendientes.

## Organización

- `src/`: configuración y código del asistente.
- `src/nubbix_assist/llm/`: integración de modelos (pendiente).
- `ingest/`: procesamiento e indexación (pendiente).
- `evals/`: propuesta de golden dataset y documentación de revisión; suite pendiente.
- `prompts/`: plantillas de prompts (pendiente).
- `tests/`: pruebas (pendiente).
- `ui/`: interfaz (pendiente).
- `docs/consigna.md`: consigna y criterios del proyecto.

Las carpetas pendientes incluyen `.gitkeep` para conservarlas en Git.

## Decisiones y avance

- Chroma: base vectorial confirmada; integración pendiente.
- OpenAI y Gemini: proveedores previstos; conexión pendiente.
- Configuración confirmada: `.env`, plantilla sin secretos, `.gitignore` y `python-dotenv`.
- Modelos, chunking y búsqueda híbrida: pendientes de definición e implementación.
- Comparaciones de retrieval, groundedness y conclusiones: pendientes de evaluación.

## Golden dataset

Se prepararon [30 preguntas propuestas](evals/golden_dataset.json): 18 sobre un
documento (6 por área), 6 que cruzan documentos y 6 fuera del corpus.
Incluyen respuestas de referencia y evidencias por documento y sección.
Todas están pendientes de revisión humana y no deben utilizarse todavía para
reportar métricas. Consultar [el procedimiento de revisión](evals/README.md).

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


