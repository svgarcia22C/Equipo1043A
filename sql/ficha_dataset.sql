-- Consulta nueva de apoyo, no ejecutada; no es el script original del equipo.
-- Ejecutar en SQL Server autorizado. Solo devuelve agregados.
SET NOCOUNT ON;
SELECT h.Registro_Huerto, m.Nombre_Estado, m.Nombre_Municipio,
 ROUND(h.Latitud,2) AS lat, ROUND(h.Longitud,2) AS lon,
 h.Altitud,h.Barrenador,h.FechaBarrenador,h.Identificacion_Barrenador
INTO #Extracto
FROM dim_huerto h LEFT JOIN Dim_Municipio m
 ON TRY_CONVERT(INT,SUBSTRING(h.Registro_Huerto,6,2))=m.Cve_Estado
 AND TRY_CONVERT(INT,SUBSTRING(h.Registro_Huerto,8,3))=m.Cve_Municipio;
SELECT COUNT_BIG(*) AS filas, COUNT(DISTINCT Registro_Huerto) AS huertos,
 9 AS columnas_extracto, COUNT(DISTINCT CASE WHEN Barrenador=1 THEN Registro_Huerto END) AS huertos_con_registro,
 MIN(CASE WHEN Barrenador=1 THEN FechaBarrenador END) AS primera_fecha,
 MAX(CASE WHEN Barrenador=1 THEN FechaBarrenador END) AS ultima_fecha
FROM #Extracto;
SELECT Nombre_Estado, Identificacion_Barrenador, COUNT(DISTINCT Registro_Huerto) AS huertos_con_registro
FROM #Extracto WHERE Barrenador=1 GROUP BY Nombre_Estado, Identificacion_Barrenador;
SELECT SUM(n) AS filas_repetidas, COUNT(*) AS grupos
FROM (SELECT Registro_Huerto, COUNT_BIG(*) AS n FROM #Extracto GROUP BY Registro_Huerto HAVING COUNT(*)>1) d;
SELECT SUM(CASE WHEN lat IS NULL OR lon IS NULL THEN 1 ELSE 0 END) AS filas_coord_nulas,
 SUM(CASE WHEN lat=0 AND lon=0 THEN 1 ELSE 0 END) AS filas_coord_cero,
 SUM(CASE WHEN Altitud IS NULL OR Altitud NOT BETWEEN 500 AND 3500 THEN 1 ELSE 0 END) AS filas_altitud_invalida,
 SUM(CASE WHEN Barrenador=0 AND FechaBarrenador IS NOT NULL THEN 1 ELSE 0 END) AS filas_sin_marca_con_fecha
FROM #Extracto;
DROP TABLE #Extracto;
