# Cashea · Recomendador de productos del marketplace

Prueba técnica para Machine Learning Engineer Senior. Incluye:

- **Etapa 1:** diseño del componente de extracción (OCR de facturas).
- **Etapa 2:** proyecto dbt sobre Postgres, con un feature store y un set de entrenamiento point-in-time.
- **Etapa 3:** un recomendador que compara cuatro enfoques bajo el mismo protocolo.

## Entregables

| Entregable | Archivo |
|---|---|
| Etapa 1: diseño de media página y diagrama | [docs/etapa1-diseno.pdf](docs/etapa1-diseno.pdf) |
| Etapa 2: proyecto dbt | [dbt/](dbt/) |
| Etapa 2: nota de cumplimiento del feature store | [docs/nota-cumplimiento.md](docs/nota-cumplimiento.md) |
| Etapa 3: código | [src/cashea_reco/reco/](src/cashea_reco/reco/) |
| Etapa 3: tabla de resultados | [reports/results.md](reports/results.md) (sin fuga) y [reports/results_leak7.md](reports/results_leak7.md) (con fuga) |
| Etapa 3: recomendaciones de "hoy" | Tabla `serving.recommendations` (top-10 por cliente), generada por `make score` |
| Informe: qué hice, qué no hice y horas | [docs/informe.md](docs/informe.md) |
| Plan de producción | [docs/plan-produccion.md](docs/plan-produccion.md) |
| Función objetivo | [docs/funcion-objetivo.md](docs/funcion-objetivo.md) |
| Decisiones (ADR), incluidas las descartadas | [docs/decisiones/](docs/decisiones/) |

## Requisitos

- **Docker Desktop**, con Compose v2 y **8 GB** de memoria asignada (Settings → Resources). Docker reporta un poco menos, unos 7,7 GiB; `make check` exige al menos 7 GiB.
- **GNU Make.** En macOS viene con las Command Line Tools: `xcode-select --install`.
- **git.**
- **Conexión a internet**, para bajar las imágenes y el dataset UCI Online Retail II (45 MB, CC BY 4.0, verificado por sha256).
- **Unos 5 GB libres** en disco.

`make check` verifica todo lo anterior y no instala nada.

## Cómo correrlo

```bash
git clone <repo> cashea && cd cashea
make check   # verifica los requisitos
make all     # construye la imagen, carga en 2 ventanas, corre dbt build + snapshot y genera las recomendaciones
make test    # tests de dbt, pytest unitario y pytest de integración
make reco    # Etapa 3: escribe reports/results.{md,csv,json}
```

Desde cero, `make check && make all && make test && make reco` tarda unos **9 minutos** en un Mac M-series. Eso incluye construir la imagen y bajar el dataset.

| Target | Qué hace |
|---|---|
| `check` | Verifica Docker, el daemon, Compose v2, la memoria y el disco |
| `build` | Construye la imagen `app`: `python:3.12.16-slim` + uv, instalando solo wheels desde `uv.lock` |
| `load-w1` / `load-w2` | Descarga el dataset (y verifica el sha256) y carga los lotes mensuales hasta 2010-11 y desde 2010-12 en `raw`. La factura 529368 llega tarde, en el último lote |
| `dbt` / `snapshot` | `dbt build` (modelos y tests) y `dbt snapshot` |
| `test` | Corre `dbt test` y pytest, unitario e integración |
| `reco` | Evalúa popularidad, GP-TopFreq, item-kNN y HistGradientBoosting en los cortes 2011-09, 10 y 11. Guarda cada modelo en el registro `models/` |
| `score` | Entrena el modelo final con todos los cortes con etiqueta, lo registra en `models/<versión>/` (weights + `metadata.json`) y escribe el top-10 de hoy por cliente en `serving.recommendations`. Corre al final de `make all` |
| `demo-leak` | Reconstruye el set de entrenamiento con una fuga de 7 días. `assert_train_pit_no_future_features` **tiene que fallar** |
| `demo-leak-restore` | Reconstruye el set sin la fuga |
| `docs` | `dbt docs generate` |
| `down` / `clean` | Baja los contenedores; `clean` además borra la base |

## Capas en Postgres

Usa la nomenclatura de dbt. Equivale a una arquitectura medallion:

| Medallion | Schema | Contenido |
|---|---|---|
| Bronce | `raw` | `online_retail_lines`: el archivo tal como llega, todo como texto, en lotes mensuales |
| Plata | `staging`, `intermediate` | Tipos, identidad de línea, clase de línea (venta, cancelación, no-producto…), deduplicación y modelo incremental (`merge`) |
| Oro | `marts`, `features`, `ml`, `snapshots` | `dim_product`, `fct_sales_lines`, auditoría de clases, feature store, set point-in-time y `snap_product` |
| Serving | `serving` | `recommendations`: la salida del pipeline, el top-10 por cliente con la versión del modelo que lo generó |

## Vía nativa (sin Docker)

Requiere Postgres 16 propio y [uv](https://docs.astral.sh/uv/).

```bash
uv --no-config sync
export POSTGRES_HOST=localhost POSTGRES_PORT=5432 POSTGRES_DB=cashea POSTGRES_USER=... POSTGRES_PASSWORD=...
export PYTHONPATH=src DBT_PROFILES_DIR=dbt DBT_PROJECT_DIR=dbt
uv --no-config run python -m cashea_reco.load.landing --through 2010-11 --delayed-invoice 529368
uv --no-config run dbt build && uv --no-config run dbt snapshot
uv --no-config run python -m cashea_reco.load.landing --start-after 2010-11 --delayed-invoice 529368
uv --no-config run dbt build && uv --no-config run dbt snapshot
uv --no-config run python -m cashea_reco.reco.score --val 2011-08-01
uv --no-config run python -m cashea_reco.reco.run --val 2011-08-01 --test 2011-09-01 2011-10-01 2011-11-01
```

`--no-config` hace que uv ignore cualquier configuración local, como índices privados.

## Estructura

```
src/cashea_reco/load/   descarga verificada y carga por lotes al landing
src/cashea_reco/reco/   líneas base, item-kNN (implicit), HGB, evaluación, registro de modelos y scoring
dbt/                    modelos, macros (pit_join, line_id), seeds, snapshot y tests singulares
tests/                  pytest unitario e integración (pytest -m integration)
docs/                   entregables escritos y ADRs
```
