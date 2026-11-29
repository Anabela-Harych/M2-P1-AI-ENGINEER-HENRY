# Nubbix Assist

Chatbot RAG de HR, IT y Finance con fuentes rastreables. [Probar la UI local](#extra-credit-abrir-la-ui).

[![Nubbix Assist: consulta real con respuesta y cita](docs/images/nubbix-assist-ui.jpg)](#extra-credit-abrir-la-ui)

```mermaid
flowchart LR
    A[Corpus] --> B[Chunks + embeddings] --> C[Chroma persistente]
    Q[Pregunta] --> D[BM25 + vectorial + RRF]
    C --> D --> E[Generador + citas] --> F[JSON]
```

## 1. Setup

Probado en Windows, Python 3.14 y PowerShell. Ejecutar desde la raíz del repositorio.
Se necesita Internet, acceso a los modelos y saldo API. Cada persona utiliza su propia clave.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Omitir la creación si `.venv` ya existe. Completar `.env`:

```dotenv
OPENAI_API_KEY=tu_clave
OPENAI_MODEL=gpt-6-luna
JUDGE_MODEL=gpt-6-luna
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
CHROMA_PATH=data/chroma
```

La clave sirve para embeddings, generación y juez. `.env` nunca se sube a Git.

## 2. Corpus e ingesta

`data/corpus/` incluye los originales: `hr_policies.md` (HR), `it_manual.md` (IT)
y `finance_processes.md` (Finance). Para construir un índice por estrategia:

```powershell
.\.venv\Scripts\python.exe -m ingest.ingest --strategy sections --max-tokens 200 --overlap-tokens 0 --index
.\.venv\Scripts\python.exe -m ingest.ingest --strategy fixed_tokens --max-tokens 120 --overlap-tokens 24 --index
```

| Estrategia | Corte / overlap | Chunks |
|---|---|---:|
| Secciones | Encabezados; máximo 200 tokens / 0 | 18 |
| Tokens fijos | Ventanas de 120 tokens / 24 | 24 |

Se cumple el mínimo de 20 con tokens fijos. Los tamaños son parámetros iniciales acordados,
no óptimos demostrados. Chunks en `data/chunks/`; Chroma persistente en `data/chroma/`, excluido de Git.
Embeddings de 1536 dimensiones; consultar no reindexa y repetir la misma ingesta reutiliza vectores.

## 3. Consultar

```powershell
.\.venv\Scripts\python.exe -m src.nubbix_assist.chat --question "¿Cuántos días me corresponden por casamiento?"
```

Usa secciones por defecto; agregar `--strategy fixed_tokens` para cambiar.
La búsqueda combina BM25 y similitud coseno: 10 candidatos por componente,
RRF con constante 60 y hasta 5 chunks. Generación solo desde contexto y citas validadas.
Cada consulta consume embedding y generación; `score` es RRF, no probabilidad de confianza.

Ejemplo real abreviado: `content` está recortado para lectura. Ver la [traza completa](evals/results/chat_answerable_trace.json).

```json
{
  "user_question": "¿Cuántos días me corresponden por casamiento?",
  "system_answer": "Te corresponden 10 días corridos de licencia remunerada por matrimonio. [0c68b57a174c0981808eb3a9122c21b46f4af4b942ed654e463f0bed195ec118]",
  "chunks_related": [
    {
      "chunk_id": "0c68b57a174c0981808eb3a9122c21b46f4af4b942ed654e463f0bed195ec118",
      "source": "data/corpus/hr_policies.md",
      "content": "Matrimonio: 10 días corridos.",
      "score": 0.03278688524590164
    }
  ]
}
```

## 4. Evaluar y decidir

Golden: **30 preguntas revisadas** (18 de un documento, 6 multidocumento y 6 fuera de alcance).
Las 24 respondibles tienen chunks esperados para ambas estrategias. Retrieval y generación se miden separados.

```powershell
.\.venv\Scripts\python.exe -m evals.runner --mode hybrid --top-k 5
.\.venv\Scripts\python.exe -m evals.runner --stage all --output-dir evals/results/nueva_evaluacion
```

El primer comando mide retrieval; el segundo agrega generación y juez, con consumo API.
Si se interrumpe, repetir con `--resume`. Para otro experimento usar una carpeta nueva.

| Estrategia, mismo golden y top_k=5 | Precision macro | Recall macro | Groundedness macro |
|---|---:|---:|---:|
| Secciones | 25,00 % | 100,00 % | 100,00 % |
| Tokens fijos | 31,67 % | 91,67 % | 97,83 % |

**Decisión:** secciones + RRF, priorizando recall completo de evidencia. Precision compara relevantes/recuperados;
recall, relevantes/esperados. Groundedness mide afirmaciones respaldadas; excluye rechazos sin afirmaciones.
Se ejecutaron 60 casos de generación. Ambas estrategias rechazaron incorrectamente MX05;
el juez detectó un monto truncado en HR05 fijo y comparte modelo con el generador: puede equivocarse.
Resultados: [resumen](evals/results/full_v2/full_hybrid_summary.json) y [detalle](evals/results/full_v2/full_hybrid_details.jsonl).

## Bonus: rechazo honesto

OS01–OS06 están marcadas fuera de alcance, sin evidencias ni chunks esperados: **6/6 rechazos correctos** por estrategia.
El runner también informa falsos rechazos. Ejemplo: preguntar si se acumulan vacaciones no utilizadas devuelve
«No encuentro una respuesta a esa pregunta en la documentación disponible.» con `chunks_related: []`.
Ver [JSON y traza del rechazo](evals/results/chat_out_of_scope_trace.json).

## Tiempos por etapa

Medición local: una ingesta por estrategia y tres consultas con secciones, sin extras.

| Etapa | Tiempo observado |
|---|---:|
| Ingesta: lectura + chunking + índice, secciones / fijo | 6,78 s / 1,66 s |
| Embedding de pregunta, API incluida | 630 ms medios |
| BM25 / vectorial / RRF y contexto | 2,29 / 4,97 / 0,15 ms medios |
| Generación, API incluida | 2,86 s medios |
| Total consulta, apertura y cierres incluidos | 3,81 s medios |

No incluye arranque de Python ni UI; la primera ingesta incluye inicializaciones. [Método, consumo y límites](docs/tiempos.md).

## Extras opcionales

| Extra | Efecto medido |
|---|---|
| Cross-encoder (`--rerank`) | Recall fijo 91,67 % → 97,22 %; +1,35 s medios locales |
| Rewrite / multi-query (`--query-expansion`) | Con ruido, recall fijo 89,58 % → 91,67 % / 95,14 %; reformular +2,06 s medios de API |
| UI | Citas navegables, documento completo y JSON descargable |

Secciones mantuvo recall 100 %; los extras quedan desactivados por defecto. Las 24 variantes sintéticas fueron confirmadas.
Instalación, flags completos, costos y límites: [guía de extras](docs/extras.md).

### Extra credit: abrir la UI

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ui.txt
.\.venv\Scripts\python.exe -m streamlit run src/nubbix_assist/ui.py --server.address 127.0.0.1
```

Dejar la consola abierta; el correo es opcional (Enter vacío). Abrir `http://localhost:8501` o, desde otra pestaña:

```powershell
Start-Process "http://localhost:8501"
```

Pulsar **Consultar** consume API; navegar fuentes no repite la consulta. **Ctrl + C** detiene el servidor.

## Pruebas y documentación

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**48 pruebas aprobadas**, sin API: unitarias, integración completa por CLI con Chroma temporal y control UTF-8. [Alcance](evals/README.md#cobertura-de-pruebas).
Módulos: `ingest/` prepara e indexa; `src/` busca y responde; `evals/` mide; `prompts/` contiene instrucciones externas.

[Arquitectura y almacenamiento](docs/arquitectura.md) · [Contratos](docs/contratos.md) · [Decisiones](docs/technical_decisions.md)

[Guía de evals](evals/README.md) · [Reproducibilidad](docs/reproducibility.md) · [Checklist de entrega](docs/revision_entrega.md) · [Consigna](docs/consigna.md)

Uso de IA, propuestas y confirmaciones de la estudiante: [síntesis del desarrollo](docs/uso_ia.md).
