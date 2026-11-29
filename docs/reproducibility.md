# Verificación de reproducibilidad

Se comprobó el **pipeline base, antes de agregar los extras**, mediante un clon
Git local aislado de una instantánea de los archivos de esa etapa. Se incluyeron cambios todavía no publicados,
sin crear commits ni modificar el índice Git del repositorio de trabajo.
No se comprobó un clon desde GitHub después del push: la verificación corresponde
al estado local de entrega y debe conservarse al publicarlo.

Los extras y sus pruebas se ejecutaron después en el entorno de trabajo.
Este reporte no acredita un clon limpio posterior con todos los extras.

Reporte: [reproducibility_summary.json](../evals/results/reproducibility_summary.json).

| Paso verificado | Resultado |
|---|---|
| Exportar archivos versionables y clonar la instantánea local | Correcto |
| Excluir `.env`, entorno virtual e índices existentes | Correcto |
| Crear un entorno virtual nuevo | Correcto |
| Instalar `requirements.txt` sin reutilizar paquetes del entorno del proyecto | Correcto |
| Ejecutar `pip check` | Sin conflictos |
| Ejecutar las pruebas técnicas desde el clon | Correcto |
| Ingesta desde cero por secciones | 18 vectores nuevos; 2155 tokens API |
| Ingesta desde cero por tokens fijos | 24 vectores nuevos; 2659 tokens API |
| Reabrir Chroma y comprobar sus vectores | 1536 dimensiones y recuperación correcta |
| Ejecutar una pregunta real de matrimonio | JSON válido, respuesta de 10 días y fuente real |
| Ejecutar el runner BM25 desde el clon | Correcto, sin consumo API |

Las credenciales se proporcionaron solo mediante variables de entorno, sin
copiarlas al clon ni escribirlas en el reporte. El índice se generó de nuevo
en el clon; no se reutilizó `data/chroma/` del proyecto. La carpeta temporal
de verificación se eliminó al terminar.

También se reanudaron los **60 casos completos** desde una copia temporal del
checkpoint: se obtuvieron las mismas métricas, sin nuevos embeddings ni repetir
las llamadas ya guardadas de generación y juez.

## Repetir la entrega

Después de clonar el repositorio publicado, seguir en orden las secciones del
[README](../README.md): entorno, configuración, ingesta de ambas estrategias,
consulta y evaluación. Cada persona debe cargar su propia clave.

Las llamadas reales requieren conexión, acceso a los modelos y saldo/cuota.
Los modelos generativos y el juez pueden variar sus respuestas; los reportes
guardan la configuración, los prompts por hash y los resultados observados.
Reproducibilidad del proceso no significa identidad garantizada de cada salida.
