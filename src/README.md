# Scripts de análisis y modelado

Esta carpeta contiene los scripts disponibles para el análisis exploratorio de datos, el modelado predictivo y la generación de visualizaciones del proyecto.

| Script | Finalidad |
|---|---|
| `eda.py` | Perfilado, análisis exploratorio y análisis espaciotemporal. |
| `modelo.py` | Construcción de la tabla analítica y evaluación predictiva. |
| `graficas_ficha.py` | Generación de visualizaciones de caracterización. |

## Estado de validación

Los scripts se encuentran en proceso de integración y validación técnica. No se han ejecutado con datos empresariales durante esta integración y su correspondencia con las ejecuciones del informe no está verificada.

La configuración actual de `modelo.py` utiliza cortes de validación del 06/07 al 03/08/2026, distintos de los documentados en la Tabla 11 (03/08 al 31/08/2026). Por tanto, las métricas reportadas no se atribuyen a esta configuración. La validación de estas diferencias y la incorporación del script `estadisticos.py` original forman parte de las actividades pendientes.

## Consideraciones para la ejecución

- Preparar el entorno de Python con las dependencias preliminares de `requirements.txt` y verificar sus versiones.
- `eda.py` espera un TSV sin cabecera, codificado en latin-1, con nueve columnas en el orden del extracto y códigos de estado 16 y 14. Verificar la compatibilidad con la consulta SQL adaptada, que selecciona `Nombre_Estado`, antes de ejecutar.
- Revisar los encabezados de cada script, las rutas de entrada y salida y los parámetros de ejecución.
- Mantener los datos empresariales y las salidas individuales en un entorno local protegido, fuera del repositorio.
- No difundir mapas ni resultados individuales sin autorización de la empresa.

La validación integral y la reproducibilidad de los resultados se abordarán durante la siguiente fase del proyecto.
