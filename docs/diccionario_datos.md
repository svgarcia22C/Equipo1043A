# Diccionario de datos

Fuente: Entrega 2, tabla 5. La etiqueta es provisional y representa registro, no bloqueo oficial conciliado.

| Variable | Tipo | Unidad / valores | Origen | Relevancia |
| --- | --- | --- | --- | --- |
| id_huerto | Cualitativa nominal | Texto de 16 caracteres | Hash del registro | Identificador; no es predictor |
| estado | Cualitativa nominal | 16 Michoacán, 14 Jalisco | Dim_Municipio | Origen de la variable jalisco |
| municipio | Cualitativa nominal | 68 categorías | Dim_Municipio | Agregación del riesgo municipal |
| lat, lon | Cuantitativa continua | Grados WGS84 (0.01°) | dim_huerto | Base de las distancias |
| altitud | Cuantitativa continua | msnm | dim_huerto | Predictor |
| barrenador | Cualitativa binaria | 1 = marca de barrenador | dim_huerto | Define la variable objetivo |
| FechaBarrenador | Fecha | Día | dim_huerto | Define etiqueta y ventanas |
| Identificacion_Barrenador | Cualitativa nominal | APEAM, Interno, Programa de cortes | dim_huerto | Mide el sesgo de detección; no es predictor |
| dist_foco_km | Cuantitativa continua | km | Derivada | Distancia al foco previo más cercano |
| dist_foco_56d_km | Cuantitativa continua | km | Derivada | Distancia al foco de las últimas 8 semanas |
| focos_2km/5km/10km_28d | Cuantitativa discreta | Conteo | Derivada | Focos recientes en la vecindad |
| focos_5km_hist | Cuantitativa discreta | Conteo | Derivada | Presión histórica en la vecindad |
| mun_focos_28d/56d/hist | Cuantitativa discreta | Conteo | Derivada | Actividad del municipio |
| mun_critico | Cualitativa binaria | 1 si hay ≥ 3 focos en 28 días | Derivada | Criterio de municipio crítico |
| region_focos_28d | Cuantitativa discreta | Conteo | Derivada | Intensidad general del brote |
| jalisco | Cualitativa binaria | 0 / 1 | Derivada | Diferencia entre estados |
| y | Cualitativa binaria | 1 si hay registro en (t, t + 30] | Derivada | Variable objetivo |
