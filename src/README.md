# src

| Script | Uso | Salidas |
|---|---|---|
| `eda.py` | `python src/eda.py data/extracto.txt figuras` | Figuras del EDA, `eda_resultados.json`, `huertos.pkl` |
| `modelo.py` | `python src/modelo.py huertos.pkl figuras` | Métricas, sensibilidad, correlaciones, `modelo_resultados.json` |
| `graficas_ficha.py` | `python src/graficas_ficha.py` (lee `d.pkl`) | Gráficas de huertos por estatus y registros por mes |

`modelo.py` aplica purga temporal: un corte solo entra a un entrenamiento si su ventana de etiqueta (corte + 30 días) termina antes del primer corte evaluado.

`estadisticos.py` (estadísticos de la Tabla 8, intervalos de confianza de las cinco comparaciones del apartado 6.8 y análisis de desempates) se incorporará; `modelo.py` calcula tres de esas comparaciones.
