# Metodología y evaluación
Fuente: Entrega 2, capítulos 4–6.

- Cortes semanales del 05/01 al 26/10/2026; horizonte 30 días.
- Predictores calculados con información disponible al corte; población en riesgo aproximada retrospectivamente.
- EDA: calidad, evolución mensual, tasas municipales, altitud, distancia haversine y Knox (5 km, 30 días, 999 permutaciones).
- Métrica principal PR-AUC; precisión y exhaustividad top-K. Meta: mejora relativa de 10 % sobre distancia y mayor exhaustividad@130. K=130 y regla 1 km son escenarios pendientes de confirmar.
- Comparación con azar, semáforo, distancia y actividad municipal; regresión logística y HistGradientBoostingClassifier.
- Purga del entrenamiento final: fin de ventana de etiqueta anterior al primer corte evaluado. La validación hasta 31/08 tiene etiquetas hasta 30/09 y se solapa con prueba desde 07/09. Corregir antes de evaluación definitiva.

## Partición ejecutada
| Conjunto | Cortes | Semanas | Filas | Positivos | Prevalencia |
| --- | --- | --- | --- | --- | --- |
| Entrenamiento (selección) | 05/01 – 29/06/2026 | 26 | 1,606,919 | 492 | 0.031 % |
| Validación | 03/08 – 31/08/2026 | 5 | 308,691 | 114 | 0.037 % |
| Entrenamiento (modelo final) | 05/01 – 03/08/2026 | 31 | 1,915,693 | 578 | 0.030 % |
| Prueba | 07/09 – 26/10/2026 | 8 | 493,493 | 475 | 0.096 % |
