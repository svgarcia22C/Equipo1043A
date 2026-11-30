-- Consulta de extracción seudonimizada; adaptación de seguridad de la documentación técnica previa. No ejecutada.
-- Asignar la sal únicamente en una copia local autorizada fuera de Git.
-- Salida esperada: TSV sin encabezados, 9 columnas en este orden, nulos como NULL.
DECLARE @sal NVARCHAR(50) = NULL;
IF @sal IS NULL OR LEN(@sal) = 0 OR @sal = N'CAMBIAR'
    THROW 50001, N'Configure la sal fuera del repositorio.', 1;
SELECT
  CONVERT(VARCHAR(16), HASHBYTES('SHA2_256',
          CONCAT(@sal, h.Registro_Huerto)), 2) AS id_huerto,
  CAST(m.Cve_Estado AS VARCHAR(2)) AS estado,  -- código: 16 = Michoacán, 14 = Jalisco (lo esperan eda.py y modelo.py)
  m.Nombre_Municipio AS municipio,
  ROUND(h.Latitud, 2) AS lat, ROUND(h.Longitud, 2) AS lon,
  h.Altitud AS altitud, h.Barrenador AS barrenador, h.FechaBarrenador,
  h.Identificacion_Barrenador
FROM dim_huerto h
LEFT JOIN Dim_Municipio m
  ON TRY_CONVERT(INT, SUBSTRING(h.Registro_Huerto, 6, 2)) = m.Cve_Estado
 AND TRY_CONVERT(INT, SUBSTRING(h.Registro_Huerto, 8, 3)) = m.Cve_Municipio;
