# Equipo 1043A — Gusano barrenador del aguacate

**Universidad Internacional de La Rioja (UNIR) · Maestría en Análisis y Visualización de Datos Masivos**  
**Seminario de Innovación en Análisis y Visualización de Datos**

## Proyecto

Sistema de integración y análisis espaciotemporal de bloqueos fitosanitarios en huertos de aguacate para apoyar el abastecimiento de una empresa exportadora.

Integrantes: Gonzalo Cuarao Contreras, Omar Iván García Baeza, Sonia Verónica García Cosme, Francisco Javier García Hernández y Víctor Manuel López López.

## Objetivo y metodología

El proyecto sigue CRISP-DM para caracterizar e integrar los datos, explorar patrones espaciotemporales, evaluar el riesgo de registro de barrenador a 30 días y desarrollar un tablero en Tableau. La predicción apoya la priorización de supervisiones y no modifica el estatus fitosanitario oficial.

## Entrega 2: EDA y modelo de datos (30/11/2026)

El informe documenta 62,220 huertos únicos, 458 registros de barrenador pendientes de conciliación con bloqueos oficiales, 2,656,133 observaciones huerto-semana y 1,154 etiquetas positivas. En la evaluación preliminar a 30 días, ningún modelo supera la PR-AUC de la línea base de distancia (0.0023). Se corrigió el traslape directo del entrenamiento final; queda pendiente verificar la independencia temporal de la selección de hiperparámetros.

## Organización del repositorio

| Carpeta | Contenido |
|---|---|
| `entregas/` | Documentos académicos de las entregas 1 y 2. |
| `docs/` | Ficha del dataset, diccionario de variables, metodología y modelo de datos. |
| `sql/` | Consulta de extracción seudonimizada adaptada y consulta propuesta de caracterización, pendientes de validación en SQL Server. |
| `src/` | Scripts de análisis, modelado y visualización en proceso de integración y validación. |
| `data/` | Lineamientos para el tratamiento de datos confidenciales. |
| `figuras/` | Figuras del informe académico e índice de correspondencia. |
| `resultados/` | Tablas agregadas y métricas documentadas en el informe; no constituyen nuevas ejecuciones. |

## Reproducibilidad

Para preparar el entorno de trabajo, crear un entorno virtual de Python e instalar las dependencias preliminares mediante `python -m pip install -r requirements.txt`. Consultar [las instrucciones de los scripts](src/README.md) y [los lineamientos de datos](data/README.md) antes de ejecutar.

La correspondencia entre los scripts disponibles y las ejecuciones reportadas, las versiones de dependencias y la compatibilidad de la extracción SQL están pendientes de validación. La reproducción integral de los resultados se abordará en la siguiente fase. Las cifras del repositorio proceden del informe de la Entrega 2.

## Confidencialidad

Mantener el repositorio privado y limitar el acceso a personas autorizadas. No incorporar extractos empresariales, identificadores individuales, coordenadas, credenciales, sales de hash ni archivos Tableau con datos incrustados. La seudonimización no equivale a anonimización. La difusión de documentos, código, resultados y figuras, especialmente el mapa de huertos, está sujeta a autorización de la empresa.

## Referencia académica

[Entrega 2 — Equipo 1043A](entregas/Entrega2_Equipo1043A.docx), capítulos 3–6 y Anexo A.
