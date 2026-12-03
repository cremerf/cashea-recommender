# Plan de producción (§8.3)

## Flujo diario y mensual

```mermaid
flowchart LR
    T["Fotos de tickets"] --> OCR["OCR + parser de ítems<br/>chequeo de suma"]
    OCR --> RAW[("raw<br/>landing por lotes")]
    RAW --> DBT["dbt build<br/>staging → marts → features → ml"]
    DBT -->|"tests en verde"| SNAP["dbt snapshot"]
    DBT -->|"algún test falla"| KEEP["no se publica:<br/>la app sigue con el<br/>último día válido"]
    SNAP --> SCORE["scoring diario<br/>modelo vigente + ml_score_set"]
    REG[("registro de modelos<br/>models/versión")] --> SCORE
    SCORE --> SERV[("serving.recommendations")]
    SERV --> APP["App: top-10<br/>90 % tratamiento · 10 % holdout"]
    APP --> LOG[("log de impresiones<br/>y compras")]
    LOG --> AB["A/B: margen incremental<br/>guardarraíles de mora"]
    LOG --> RETRAIN["reentrenamiento mensual<br/>o por alerta de drift"]
    RETRAIN --> GATE{"¿le gana al vigente?<br/>offline con IC + A/B"}
    GATE -->|"sí"| REG
    GATE -->|"no"| KEEPM["sigue el modelo vigente"]
    MON["monitoreo: frescura, contratos,<br/>PSI, calibración, cobertura"] -.-> RETRAIN
```

## Qué corre y cada cuánto

| Proceso | Frecuencia | Detalle |
|---|---|---|
| Captura de facturas + OCR | Diaria, en batch | El parser de ítems de la Etapa 1. El chequeo de suma (Σ ítems = subtotal) es el control de calidad sin etiquetas |
| `dbt build` | Diaria | Incremental con `merge` sobre `line_id` y marca de agua por fecha de carga. Si falla un test, no se publica nada |
| `dbt snapshot` | Diaria | Historia de la descripción y del precio de referencia de cada producto |
| Reentrenamiento | Mensual, igual que el protocolo de la Etapa 3, o antes si salta una alerta de drift | El modelo nuevo reemplaza al vigente solo si le gana offline con IC del 95 % que excluye el 0 y después en un A/B contra el vigente (champion/challenger). Cada modelo queda en el registro `models/<versión>/` con su metadata (cortes, features, parámetros, commit, sha256 del dataset y métricas); en producción, en un bucket o en MLflow |
| Scoring | Diario | `make score`: lee `ml_score_set` (mismo macro `pit_join` que el entrenamiento), aplica el modelo vigente y escribe `serving.recommendations`, la tabla que lee la app. **Ya implementado**; en producción se programaría |
| Holdout | Permanente, 10 % de los usuarios | No reciben recomendaciones personalizadas. Con el log de impresiones, permite estimar `p₀` y pasar a la v2 del objetivo, `(p₁ − p₀)·m` |

## Orquestación, fallas y rollback

- **Orden diario:** captura y OCR → carga a `raw` → `dbt build` → `dbt snapshot` → scoring → publicación de `serving.recommendations`. Un orquestador (Airflow, Dagster o un cron gestionado) corre cada paso solo si el anterior terminó bien.
- **Los tests son el control.** Si falla un test de dbt, no se publica nada nuevo: la app sigue mostrando las recomendaciones del último día válido. Un cliente sin recomendaciones vigentes recibe popularidad.
- **Rollback.** Cada modelo queda versionado en el registro. Si el modelo nuevo empeora el margen o algún guardarraíl en el A/B, se vuelve a la versión anterior sin reentrenar.

## Cómo opera la función objetivo en el pipeline

Hoy el scoring ordena por `p`, que es lo único que permite construir el Dataset A. En producción el cambio es acotado y afecta al scoring diario:

1. **Filtro duro, antes de puntuar.** Para cada candidato se calcula la inicial requerida: `max(inicial mínima del nivel y del aliado, precio − línea disponible)`. Se descartan los candidatos con cuenta pausada, los de Línea Cotidiana fuera de tienda física, los de Más Cuotas sin el nivel o la habilitación, y los de aliados sin canal online.
2. **Score `p·m`.** Un modelo dbt `ml_margin` une `ml_score_set` con cuatro tablas: τ por aliado, PD por compra, LGD por segmento y costo de fondeo. `top_k_from_scores` pasa a ordenar por `p·m` en lugar de por `p`. Esto exige que `p` esté calibrada, por ejemplo con regresión isotónica sobre el corte anterior.
3. **Medición.** Un holdout del 10 % y el registro de impresiones permiten estimar `p₀` y pasar a la v2, `(p₁ − p₀)·m`. El A/B mide el margen incremental a 90 días.

| Insumo | Fuente en Cashea | ¿Está en el Dataset A? |
|---|---|---|
| `p` | HGB de la Etapa 3, recalibrado | Sí |
| `P` | Catálogo | Sí, pero en libras y a precio mayorista |
| `τ` | Contratos por aliado | No |
| `EAD` | Precio − inicial requerida | No: no hay nivel ni línea |
| `PD` | Modelo de riesgo por compra | No |
| `LGD` | Tasa de recupero por segmento, o pérdida por cohorte (`PD×LGD`) | No |
| Fondeo | Tesorería | No |

**Por qué no se implementó:** requería inventar τ, PD, LGD y la línea, y el enunciado pide no simularlos (§4 y §8.4). Además, no se podría evaluar offline sin un margen real.

## Qué se monitorea

- **Datos:**
  - frescura y volumen (`dbt source freshness`);
  - fallas de contrato del feature store;
  - tasa del chequeo de suma del OCR (en la referencia se cumple en 188 de 194 recibos);
  - drift de las features (PSI).
- **Modelo:** recall de candidatos, cobertura y Gini del catálogo recomendado, y calibración de `p` (Brier y tabla de confiabilidad).
- **Negocio:** margen incremental contra el holdout.
- **Guardarraíles:** mora a 7, 14 y 28 días (los umbrales de la mecánica de niveles) y utilización del cupo.

## Riesgos concretos

1. **Sesgo de selección de la captura.** Solo fotografía el ticket quien quiere el beneficio, así que el historial representa a esos usuarios y a esos aliados, no a todo el volumen QR.
2. **Identidad de producto entre aliados.** No hay un SKU común: el mismo producto tiene nombres distintos en 40.000 comercios. Hace falta resolución de entidades. Es la misma regla de la dimensión de producto de la Etapa 2, en un caso mucho más difícil.
3. **Transferencia del OCR.** El componente se calibró con recibos indonesios en rupias; los recibos venezolanos están en español y en Bs o USD, con otros separadores y formatos.
4. **Registros tardíos.** Las features son de tiempo de evento y no bitemporales: si un ticket llega tarde, al reconstruir cambian valores pasados. Para producción: guardar también la fecha de carga y reconstruir "lo que se sabía el día T".
5. **Ciclos de retroalimentación.** El modelo se entrena con compras que él mismo indujo, lo que refuerza el sesgo de popularidad. El holdout lo mitiga.
6. **Arranque en frío.** Usuarios y aliados nuevos no tienen historia. En la Etapa 3, los compradores nuevos reciben popularidad (P@10 ≈ 0,07–0,08).
7. **Escala.** Con 10 millones de usuarios hay que generar candidatos antes de puntuar. El join point-in-time ya trabaja al grano entidad × corte, con índices.
8. **Falta la PD.** La v1 ordena por `p·m`. Si todavía no existe un modelo de PD por compra (monto, plazo, Más Cuotas), arranca con `p·τ·P` y suma la pérdida esperada cuando exista.
9. **Costo a escala.** Las tablas de features son densas por día y se reconstruyen enteras en cada corrida. Con 10 millones de usuarios eso no escala: hay que pasarlas a incremental y recalcular solo las entidades con actividad nueva.
10. **Datos personales en los tickets.** Las fotos de los recibos pueden traer nombre, documento o dígitos de tarjeta. El pipeline de OCR tiene que enmascararlos antes de guardar el texto y definir por cuánto tiempo se conservan las imágenes.
