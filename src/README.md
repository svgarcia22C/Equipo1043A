# src

Orden de ejecución para reproducir la Entrega 3 (verificado el 29/12/2026: reproduce las cifras del informe).

| Script | Uso | Salidas |
|---|---|---|
| `eda.py` | `python src/eda.py data/extracto.txt figuras` | Figuras del EDA, `eda_resultados.json`, `huertos.pkl` |
| `estadisticos.py` | `python src/estadisticos.py huertos.pkl resultados` | Tabla 8 (descriptivos, comparación por clase, Spearman, VIF) |
| `pipeline_v3.py` | `python src/pipeline_v3.py huertos.pkl resultados` | Partición purgada (incluida la validación 06/07–03/08), Tablas 11–13, intervalos y horizontes del capítulo 6, filas de distancia de la Tabla 8: `v3_resultados.json` |
| `prueba_sin_senal.py` | `python src/prueba_sin_senal.py huertos.pkl resultados/v3_resultados.json 10 resultados/sin_senal.json` | Prueba con datos sin señal (apartado 6.5) |
| `modelo_supervision.py` | `python src/modelo_supervision.py data resultados` | Modelo de supervisión (6.10): `modelo_b_resultados.json` |
| `fig14.py` | `python src/fig14.py data/a.txt figuras/fig14_supervisor_municipio.png` | Figura 14 |
| `validacion_prospectiva.py` | `python src/validacion_prospectiva.py data/bloqueos_nuevos.txt resultados data/foto_S52.xlsx:2026-12-24` | Curva de costo contra beneficio (6.11); primera corrida a partir del 26/01/2027 |

Versiones anteriores, conservadas como referencia de la Entrega 2: `modelo.py` (contenía el traslape en la validación que se corrigió en `pipeline_v3.py`) y `graficas_ficha.py`.

`modelo_supervision.py` y `fig14.py` leen las supervisiones y coordenadas de huertos, que contienen nombres y registros reales: esos archivos se mantienen solo en `data/` local y el script los seudonimiza al procesarlos. Los supervisores se identifican como S1, S2…
