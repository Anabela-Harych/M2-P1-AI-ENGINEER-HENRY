# Tiempos por etapa

Medición del 29/11/2026 en el equipo local, con los modelos y la configuración
guardados en [el resumen](../evals/results/stage_timings/stage_timings_summary.json).
No es una prueba de carga ni una garantía de latencia.

## Método y reproducción

```powershell
.\.venv\Scripts\python.exe -m evals.stage_timings
```

El comando consume APIs reales: construye ambas estrategias en una base Chroma
temporal y consulta HR01, MX01 y OS02 con secciones sobre el índice existente.
La base temporal se elimina al terminar. No modifica corpus, golden ni los
índices del asistente. Guarda resumen y tres muestras en
`evals/results/stage_timings/`; `--output-dir` permite conservar otra ejecución.

Se usan `perf_counter`, búsqueda híbrida con 10 candidatos por componente,
RRF 60 y top_k=5. No se ejecutan juez, cross-encoder ni reformulador.

## Ingesta desde cero

Una ejecución por estrategia. La lectura compartida del corpus tomó 5,71 ms.

| Etapa | Secciones (18 chunks) | Tokens fijos (24 chunks) |
|---|---:|---:|
| Tokenización y chunking | 1.553,12 ms | 24,73 ms |
| Embeddings de documentos, API y red | 3.010,01 ms | 1.341,48 ms |
| Inserción de registros en Chroma | 194,53 ms | 178,54 ms |
| Apertura, validaciones, preparación de clientes y cierre del índice | 2.018,08 ms | 107,76 ms |
| Total lectura + chunking + indexación | 6,78 s | 1,66 s |

El total es la suma de lectura, chunking e `index_total_ms`; este último ya
incluye embeddings, inserción y otros costos del índice. No sumarlos dos veces.
Secciones se midió primero e incluye primera carga del tokenizer e inicialización
de Chroma. Tokens fijos reutiliza esas inicializaciones en el proceso: **estos
valores no demuestran que una estrategia sea intrínsecamente más rápida**.
Se excluyen inicio de Python y exportación de JSONL/reportes. La prueba histórica
de comandos completos desde un clon está en [reproducibilidad](reproducibility.md).

## Consulta con secciones, sin extras

Promedio de tres preguntas diferentes, una ejecución por pregunta y sin caché
de embeddings de consultas. Apertura de clientes/índice incluida en el total.

| Etapa | Promedio |
|---|---:|
| Preparar cliente del generador | 8,35 ms |
| Abrir y validar índice, cargar corpus y preparar BM25 | 271,26 ms |
| BM25 | 2,29 ms |
| Embedding de pregunta, preparación de cliente, API y red | 629,93 ms |
| Consulta vectorial Chroma | 4,97 ms |
| Ranking RRF y armado de contexto | 0,15 ms |
| Generación, API, parseo y validación de citas | 2.861,62 ms |
| Cierres y demás trabajo local | 29,87 ms |
| **Total de consulta** | **3.808,56 ms** |

Retrieval completo tomó 637,46 ms: contiene BM25, embedding, consulta vectorial,
ranking y normalización. Es un subtotal, no una etapa adicional a sumar.
Los tiempos están redondeados. El total excluye arranque de Python, renderizado
de UI y escritura de la traza. No representa el tiempo completo de abrir la app.

| Pregunta | Tipo | Total |
|---|---|---:|
| HR01 | Un documento | 5,32 s |
| MX01 | Cruza documentos | 3,42 s |
| OS02 | Fuera de alcance | 2,68 s |

Ver respuestas y tiempos sin redondear en [las muestras](../evals/results/stage_timings/stage_timings_details.jsonl).
Esta ejecución mide tiempos, no sustituye las métricas del golden completo.

## Consumo y límites

- Embeddings nuevos del corpus: 4.814 tokens, dos lotes.
- Embeddings de las tres preguntas: 76 tokens.
- Generación: 4.377 tokens (3.820 de entrada y 557 de salida).
- El juez y el renderizado de UI no se midieron en esta ejecución.
- Tres muestras y una ingesta por estrategia no permiten estimar percentiles ni capacidad de producción.
- Red, proveedor, carga del equipo y longitud de las respuestas pueden cambiar los resultados.
- Los tiempos de los [extras](extras.md) proceden de otros experimentos: no se suman a estos como si se hubiera medido su combinación.
