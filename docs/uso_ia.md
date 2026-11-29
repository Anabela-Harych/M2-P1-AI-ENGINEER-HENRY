# Uso de IA en Nubbix Assist

Utilicé Codex durante el desarrollo por etapas. Pedí explicaciones, comparé
propuestas y confirmé las decisiones antes de avanzar. La IA participó en
la escritura y depuración del código, la propuesta del dataset, los prompts,
las pruebas y la documentación. En la revisión final ayudó a unificar CLI y UI
en un servicio compartido, aclarar comentarios y centralizar la guía de extras.
Mi responsabilidad fue comprender el proceso,
revisar la evidencia y confirmar o modificar propuestas y etiquetas.

## Prompts representativos y su influencia

Estas solicitudes resumen el trabajo; no son una transcripción de cada chat.

| Solicitud | Aporte de IA y resultado confirmado |
|---|---|
| Configurar modelos y explicar embeddings, claves y Chroma. | Comparó ejecución local/API e implementó configuración separada de credenciales. Confirmé embeddings OpenAI y Chroma persistente. Tras fallos de Gemini, indiqué usar OpenAI para generación. |
| Avanzar con dos estrategias de chunking explicando los cambios. | Implementó secciones y tokens fijos con overlap. Confirmé parámetros y pedí comprobarlos por consola: 18 y 24 chunks. La elección final se basó después en retrieval. |
| Construir 30 preguntas y revisarlas contra las políticas y los chunks. | Propuso preguntas, respuestas, evidencias y candidatos. Revisé y confirmé etiquetas y chunks; la IA registró mis confirmaciones. Las coincidencias de texto no se tomaron como validación semántica suficiente. |
| Explicar BM25, vectorial, RRF y citas; completar evaluaciones y ordenar el README. | Ayudó a comprender e implementar el flujo, generador, juez, métricas y comandos. Confirmé secciones + RRF priorizando recall y solicité un prompt de generación breve y preciso. |
| Agregar extras, separarlos y medir su efecto. | Implementó UI, cross-encoder y expansión. Se compararon beneficios, tokens y latencia; confirmé las 24 variantes, incluidas las observaciones de IT03, FI05 y MX04. |

## Decisiones y revisión personal

- Conservé los documentos del corpus. Confirmé las 30 preguntas del golden:
  24 respondibles con chunks esperados por estrategia y 6 fuera de alcance.
  Los controles de hashes, posiciones e IDs apoyaron esa revisión, sin reemplazarla.
- Confirmé secciones (máximo 200 tokens) y ventanas de 120 con overlap 24 como
  parámetros iniciales, no como óptimos demostrados. Secciones obtuvo recall
  100 % y tokens fijos 91,67 %, con el mismo golden y top_k=5.
- Se mantuvo secciones + RRF por defecto. Los extras mejoraron algunos resultados
  de tokens fijos, pero no el recall de secciones y agregaron latencia.
- Las variantes sintéticas de expansión fueron confirmadas por mí el 29/11/2026.
  El registro de confirmación está separado del análisis de IA, en
  `evals/results/extra_query_expansion/query_variants_review.json`.

## Comprobaciones y límites

Los resultados proceden de ejecuciones guardadas en `evals/results/`, no de
estimaciones de IA. Pedí medir tiempos por etapa: se ejecutó ingesta temporal
y tres consultas reales, documentando red, inicializaciones y límites de la muestra.
Pasaron 48 pruebas técnicas; el pipeline base se comprobó
en un clon local con entorno nuevo. La UI tuvo pruebas simuladas y la probé
manualmente. No se afirma una verificación posterior al push.

Se conservaron el falso rechazo de MX05 y el monto truncado detectado con tokens
fijos. El juez comparte modelo con el generador y puede equivocarse; groundedness
no mide completitud. El experimento de expansión es sintético y no demuestra
generalización. No se cambiaron etiquetas para favorecer métricas. La confirmación
de una propuesta no sustituye comprenderla y comprobar su funcionamiento.
