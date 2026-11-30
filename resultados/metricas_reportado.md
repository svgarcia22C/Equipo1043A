# metricas — valores reportados en el informe de la Entrega 2

No recalculados.

| Modelo | PR-AUC | ROC-AUC | Precisión@130 | Exhaust.@130 | Exhaust.@620 |
| --- | --- | --- | --- | --- | --- |
| Azar | 0.0010 | 0.492 | 0.2 % | 0.5 % | 1.6 % |
| Semáforo (foco a < 1 km) | 0.0024 | 0.731 | 0.3 % | 0.6 % | 3.2 % |
| Distancia al foco más cercano | 0.0023 | 0.733 | 0.2 % | 0.4 % | 4.1 % |
| Focos del municipio (28 días) | 0.0015 | 0.645 | 0.4 % | 0.9 % | 3.6 % |
| Gradient boosting reentrenado cada semana | 0.0020 | 0.707 | 0.3 % | 0.7 % | 4.2 % |
| Gradient boosting fijo (purgado) | 0.0017 | 0.683 | 0.0 % | 0.0 % | 2.9 % |
| Regresión logística (purgada) | 0.0021 | 0.719 | 0.1 % | 0.2 % | 2.3 % |
| Primera versión con traslape (descartada) | 0.0122 | 0.738 | 2.6 % | 6.1 % | 9.5 % |
