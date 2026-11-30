# Equipo 1043A — Gusano barrenador del aguacate

**UNIR · Maestría en Análisis y Visualización de Datos Masivos**  
**Seminario de Innovación en Análisis y Visualización de Datos**

## Proyecto
Sistema de integración y análisis espaciotemporal de bloqueos fitosanitarios en huertos de aguacate para apoyar el abastecimiento de una empresa exportadora.

Integrantes: Gonzalo Cuarao Contreras, Omar Iván García Baeza, Sonia Verónica García Cosme, Francisco Javier García Hernández y Victor Manuel López López.

## Objetivo y metodología
CRISP-DM: caracterizar e integrar datos, explorar patrones espaciales y temporales, evaluar riesgo a 30 días y desarrollar un tablero Tableau. La predicción no modifica el estatus oficial ni certifica la ausencia de plaga.

## Estado al 30/11/2026
Entrega 2: EDA y modelo de datos. El informe de la Entrega 2 reporta 62,220 huertos únicos, 458 registros de barrenador (pendientes de conciliación oficial), 2,656,133 observaciones semanales y 1,154 etiquetas positivas. La PR-AUC de distancia es 0.0023; ningún modelo evaluado supera esa línea base a 30 días. Persiste una limitación en la independencia temporal de la selección de hiperparámetros.

El repositorio contiene la consulta de extracción, los scripts base de análisis exploratorio y modelado, las figuras del informe y los resultados agregados. Los estadísticos de la Tabla 8 y los intervalos de confianza del apartado 6.8 se calcularon con un script complementario (estadisticos.py) que se incorporará; la validación integral de la reproducción se hará en la Entrega 3.

## Organización
- `entregas/`: documentos académicos de cada entrega.
- `docs/`: diccionario de datos, ficha del dataset, modelo de datos, metodología y estado de la entrega.
- `sql/`: consulta de extracción seudonimizada (hash SHA-256 con sal y coordenadas a 0.01°).
- `src/`: `eda.py` (análisis exploratorio y prueba de Knox), `modelo.py` (tabla huerto × semana, líneas base, modelos, métricas y sensibilidad) y `graficas_ficha.py`.
- `data/`: solo instrucciones; el extracto real se mantiene fuera de Git.
- `figuras/`: las 12 figuras del informe de la Entrega 2 (agregadas; el mapa usa coordenadas redondeadas).
- `resultados/`: estadísticos y métricas del informe.

## Reproducción
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows (en Linux/Mac: source .venv/bin/activate)
python -m pip install -r requirements.txt
```
1. Ejecutar `sql/extracto_seudonimizado.sql` en una copia analítica de SQL Server, con la sal asignada localmente, y guardar el resultado como `data/extracto.txt` (separado por tabuladores, sin encabezados, nulos como NULL).
2. `python src/eda.py data/extracto.txt figuras` (genera las figuras del EDA y `huertos.pkl`).
3. `python src/modelo.py huertos.pkl figuras` (genera métricas, sensibilidad y `figuras/modelo_resultados.json`).

Los procesos aleatorios usan semilla 0. `modelo.py` conserva la partición usada en el informe; el ajuste de la validación (06/07–03/08) se aplicará en la Entrega 3.

## Confidencialidad
El repositorio está destinado a la evaluación académica y al desarrollo colaborativo del proyecto. No contiene extractos de datos empresariales. El acceso y la publicación de los recursos se encuentran sujetos a las restricciones de confidencialidad de la organización colaboradora. No publicar datos reales, identificadores, coordenadas, credenciales, sal de hash ni archivos Tableau con datos incrustados. Revisar también figuras y documentos antes de compartirlos. La seudonimización no equivale a anonimización.

## Referencia
Entrega2_Equipo1043A.docx, capítulos 3–6 y Anexo A. Véase [inventario](docs/estado_entrega2.md).
