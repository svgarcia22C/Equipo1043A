# Modelo de datos
Fuente: Entrega 2, sección 6.1. Diseño histórico propuesto, no esquema físico verificado.

## Flujo
SQL Server (`dim_huerto`, `Dim_Municipio`) → extracto seudonimizado → Python → tabla huerto-semana → Tableau (previsto).

```mermaid
erDiagram
 HUERTO ||--o{ OBSERVACION_DIARIA : tiene
 EXTRACCION ||--o{ OBSERVACION_DIARIA : captura
 OBSERVACION_DIARIA ||--o{ OBSERVACION_MOTIVO : registra
 MOTIVO_BLOQUEO ||--o{ OBSERVACION_MOTIVO : clasifica
 OBSERVACION_DIARIA ||--o{ CAMBIO_ESTATUS : anterior
 OBSERVACION_DIARIA ||--o{ CAMBIO_ESTATUS : actual
```
Huerto: PK id_huerto. Extraccion: PK id_extraccion, fecha, resultado y cobertura. ObservacionDiaria: PK id_observacion, FK id_huerto e id_extraccion, estatus y motivo original. MotivoBloqueo: PK id_motivo. ObservacionMotivo: PK compuesta id_observacion/id_motivo. CambioEstatus: PK id_cambio y FK a observaciones anterior y actual.

## Tabla analítica
| Elemento | Definición |
| --- | --- |
| Granularidad | Huerto × corte semanal (lunes) |
| Llave | (id_huerto, corte) |
| Cortes | 43, del 05/01/2026 al 26/10/2026 |
| Población en riesgo | Huertos con coordenadas válidas sin registro previo (aproximación) |
| Tamaño | 2,656,133 filas × 16 columnas (identificador, corte, 13 variables, etiqueta) |
| Variable objetivo | y = 1 si FechaBarrenador ∈ (t, t + 30 días] |
| Regla anti-fuga | Las variables usan solo focos con fecha ≤ t; entrenamiento purgado |

Una extracción fallida no implica desbloqueo. Las etiquetas negativas definitivas requieren seguimiento completo; las indeterminadas se excluyen.
