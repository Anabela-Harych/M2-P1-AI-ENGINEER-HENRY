# Consigna del proyecto: Nubbix Assist

Este documento reúne la consigna y los criterios compartidos durante el desarrollo.

## Contexto y objetivos

Sos un/a AI Engineer de Nubbix, el SaaS de gestión para pymes de LATAM para el
que construiste el servicio de triage de tickets en el Módulo 1. La empresa
creció a 350 empleados y su conocimiento interno no acompañó ese crecimiento:
las políticas de HR (licencias, beneficios, home office), el manual de IT
(accesos, equipos, seguridad) y los procesos de Finance (reintegros, viáticos,
compras) viven dispersos en PDFs, wikis y mails. Los equipos de People e IT
pierden horas por semana respondiendo las mismas preguntas, y las respuestas
no siempre coinciden con la política vigente.

Tu misión: construir **Nubbix Assist**, el asistente de conocimiento interno de
la empresa: un chatbot que responde las preguntas de los empleados a partir
de la documentación oficial y **cita siempre las fuentes** que usó para responder.

## Corpus

El corpus está formado por tres documentos en Markdown. Descargalos desde
[la carpeta del corpus en Google Drive](https://drive.google.com/drive/folders/17MHS0-3GFXaIFFEnI1uTKZifmChrqHT6?usp=sharing)
y ubicalos en `data/corpus/` de tu repositorio:

- `hr_policies.md`: políticas de HR (licencias, beneficios, home office).
- `it_manual.md`: manual de IT (accesos, equipos, seguridad).
- `finance_processes.md`: procesos de Finance (reintegros, viáticos, compras).

Los documentos están organizados por secciones con encabezados, y algunos
temas cruzan documentos (por ejemplo, el crédito de capacitación aparece en HR
y su rendición en Finance). Tené esto en cuenta al diseñar tus estrategias de
chunking y tu golden dataset.

## Requisitos del sistema

**Construir un chatbot de conocimiento interno que responde preguntas sobre
la documentación de la empresa citando las fuentes.**

El sistema procesa el corpus provisto, lo divide en chunks (al menos 20 chunks
resultantes con, como mínimo, una de tus dos estrategias), genera embeddings,
indexa en una vector DB y responde consultas con **búsqueda híbrida**.

Cada respuesta se devuelve en JSON con el contrato:

```json
{
  "user_question": "...",
  "system_answer": "...",
  "chunks_related": []
}
```

`chunks_related` contiene los chunks usados para responder, identificados de
forma que la cita se pueda rastrear hasta su documento de origen. El array
vacío del ejemplo ilustra únicamente el contrato; no define el formato interno
de los chunks.

## Comparación de chunking y evaluaciones

El proyecto incluye una **comparación documentada de dos estrategias de
chunking** sobre el mismo corpus, decidida con métricas de retrieval, y una
**suite de evals** ejecutable por comando que mide por separado:

- **Retrieval:** precision y recall contra un golden dataset que construís vos.
- **Generación:** groundedness.

## Bonus opcional: rechazo honesto

Cuando la respuesta no está en la base documental, el asistente lo dice en
lugar de inventar. El comportamiento se incluye en el golden dataset
(preguntas fuera de alcance) y se mide en la suite de evals.

## Código y README

Modularidad (`/src`, `/ingest`, `/evals`), README con setup, corpus, decisiones
técnicas, números comparativos y conclusiones.

## Uso de herramientas de IA

Podés utilizar herramientas de IA como apoyo durante el desarrollo, siguiendo
lo aprendido en el módulo. Documentá los prompts que usaste y explicá cómo
influyeron en las decisiones técnicas del proyecto.

Si usás IA para generar preguntas del golden dataset, revisá y etiquetá vos
cada una contra el corpus: un dataset mal etiquetado invalida todas tus métricas.

El objetivo del Proyecto Integrador es demostrar tu comprensión sobre cómo se
construye y se evalúa un sistema RAG, no delegar esa comprensión a otra herramienta.
