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
- `evals/`: golden dataset y evaluaciones (pendiente).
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


