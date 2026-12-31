# Equipo 1043A — Gusano barrenador del aguacate

**UNIR · Maestría en Análisis y Visualización de Datos Masivos**  
**Seminario de Innovación en Análisis y Visualización de Datos**

## Proyecto
Sistema de integración y análisis espaciotemporal de bloqueos fitosanitarios en huertos de aguacate para apoyar el abastecimiento de una empresa exportadora.

Integrantes: Gonzalo Cuarao Contreras, Omar Iván García Baeza, Sonia Verónica García Cosme, Francisco Javier García Hernández y Victor Manuel López López.

## Objetivo y metodología
CRISP-DM: caracterizar e integrar datos, explorar patrones espaciales y temporales, evaluar riesgo a 30 días y desarrollar un tablero Tableau. La predicción no modifica el estatus oficial ni certifica la ausencia de plaga.

## Estado al 04/01/2027
Entrega 3: modelado, evaluación y conclusiones. Con la partición temporal purgada (incluida la validación del 06/07 al 03/08/2026), ningún modelo supera a la distancia al foco más cercano: PR-AUC de 0.00248 (promedio de 30 desempates) frente a una meta de 0.00273. La prueba con datos sin señal da 1.02 veces el azar con purga y 18.7 con el traslape de la primera versión, lo que confirma que la evaluación actual no tiene fuga. Un modelo complementario con 1,870 supervisiones de Michoacán muestra que el hallazgo de señales depende sobre todo del supervisor (apartado 6.10). La regla operativa de zona crítica (500 m) se evalúa con una validación prospectiva cuya primera medición se hará a partir del 26/01/2027 (apartado 6.11).

Los scripts de `src/` se verificaron el 29/12/2026 desde una carpeta limpia: reproducen las cifras del informe de la Entrega 3.

## Organización
- `entregas/`: documentos académicos de cada entrega.
- `docs/`: diccionario de datos, ficha del dataset, modelo de datos, metodología y estado de la entrega.
- `sql/`: consulta de extracción seudonimizada (hash SHA-256 con sal y coordenadas a 0.01°).
- `src/`: scripts de análisis y modelado; ver [src/README.md](src/README.md) para el orden de ejecución. `pipeline_v3.py` sustituye a `modelo.py`.
- `data/`: solo instrucciones; el extracto real se mantiene fuera de Git.
- `figuras/`: figuras del informe (agregadas; el mapa usa coordenadas redondeadas).
- `resultados/`: estadísticos y métricas del informe, y los resultados agregados de la Entrega 3 en JSON (`v3_resultados.json`, `sin_senal.json`, `modelo_b_resultados.json`).

## Reproducción
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows (en Linux/Mac: source .venv/bin/activate)
python -m pip install -r requirements.txt
```
1. Ejecutar `sql/extracto_seudonimizado.sql` en una copia analítica de SQL Server, con la sal asignada localmente, y guardar el resultado como `data/extracto.txt` (separado por tabuladores, sin encabezados, nulos como NULL).
2. `python src/eda.py data/extracto.txt figuras` (figuras del EDA y `huertos.pkl`).
3. `python src/estadisticos.py huertos.pkl resultados` (Tabla 8).
4. `python src/pipeline_v3.py huertos.pkl resultados` (capítulo 6: partición purgada, modelos, intervalos y horizontes).
5. `python src/prueba_sin_senal.py huertos.pkl resultados/v3_resultados.json 10 resultados/sin_senal.json` (prueba sin señal).
6. `python src/modelo_supervision.py data resultados` (apartado 6.10; necesita los archivos locales de supervisiones y coordenadas).

Los procesos aleatorios usan semillas fijas. Con las versiones de `requirements.txt`, el tiempo total es de unos 20 minutos.

## Confidencialidad
El repositorio está destinado a la evaluación académica y al desarrollo colaborativo del proyecto. No contiene extractos de datos empresariales. El acceso y la publicación de los recursos se encuentran sujetos a las restricciones de confidencialidad de la organización colaboradora. No publicar datos reales, identificadores, coordenadas, credenciales, sal de hash ni archivos Tableau con datos incrustados. Revisar también figuras y documentos antes de compartirlos. La seudonimización no equivale a anonimización.

## Referencia
Entrega3_Equipo1043A.docx, capítulos 3–8 y Anexo A. Véase [inventario de la Entrega 2](docs/estado_entrega2.md).
