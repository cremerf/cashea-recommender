# ADR-013: Registro de modelos y serving de recomendaciones

**Estado:** Aceptado (2026-12-02)

## Contexto
El §7.1 pide "el código que entrena y genera recomendaciones". La evaluación de la Etapa 3 generaba las recomendaciones en memoria, las evaluaba y las descartaba. Tampoco guardaba los modelos, así que no quedaba un registro trazable de los entrenamientos.

## Decisión
- **Registro de archivos.** Cada modelo entrenado, sea de evaluación por corte o el final, se guarda en `models/<versión>/`:
  - `model.joblib`: los weights;
  - `metadata.json`: propósito, cortes de entrenamiento y validación, lista de features, hiperparámetros, semilla, sha256 del dataset, commit de git, versiones de Python, sklearn y numpy, fecha y métricas.
- **Versión por contenido.** La versión es un hash de la identidad del entrenamiento. Con los mismos insumos sale la misma versión.
- **`make score`.**
  1. Entrena el modelo final con todos los cortes con etiqueta; el corte 2011-08-01 queda para early stopping.
  2. Lo registra.
  3. Puntúa `ml.ml_score_set`.
  4. Escribe el top-10 por cliente en `serving.recommendations`, con una fila por cliente y posición, con `p`, origen y versión del modelo.

  Reemplaza las filas de la fecha de scoring, así que se puede correr varias veces. Corre al final de `make all`.

## Opciones descartadas
- **MLflow.** Suma dependencias y un servidor; para la prueba alcanza con un registro de archivos con metadata. En producción es el reemplazo natural.
- **Versionar los weights en git.** Son binarios regenerables. La reproducibilidad la da el pipeline determinista: mismo commit, mismo dataset y misma semilla dan el mismo modelo. `models/` está en `.gitignore`.
- **Ordenar por `p·m`.** Faltan τ, PD y LGD. Las recomendaciones se ordenan por `p` (ver ADR-011).

## Consecuencias
El circuito se cierra: datos → features → modelo registrado → recomendaciones en una tabla que leería la app. Los modelos se guardan con joblib, que es pickle: solo se cargan artefactos generados por el propio proyecto.

## Validación
- `tests/test_registry.py`: la versión es determinista, la metadata está completa y el modelo se recupera igual.
- `tests/test_score.py`: orden por `p` con desempate por `product_id` y relleno con popularidad sin duplicados.
- `test_recommendations_served_for_scoring_date` (integración): 10 productos únicos por cliente, todos los clientes con candidatos y la versión existe en el registro.
- Dos corridas de `make score` producen la misma tabla (mismo md5).
