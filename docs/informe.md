# Informe

## Qué hice

- **Etapa 1 (solo diseño).** Diseñé un parser de líneas de ítem sobre EasyOCR, con el idioma fijado en `['id']` ([etapa1-diseno.pdf](etapa1-diseno.pdf)).

  - Se evalúa en dos modos: con las palabras de referencia, que equivalen a un OCR perfecto, y con un OCR real. Así se puede atribuir cada error al parser o al OCR.
  - La métrica principal es F1 de ítems, con emparejamiento húngaro por similitud del nombre (τ = 0,5).
  - Split, merge y omisión se cuentan por separado.
- **Etapa 2.** Proyecto dbt sobre Postgres 16 con capas `raw` → `staging` → `intermediate` → `marts` → `features` → `ml`. Incluye:

  - carga mensual simulada, en dos ventanas y con una factura tardía real;
  - un modelo incremental con `merge` y un snapshot de producto;
  - un feature store de tiempo de evento con contratos;
  - un set de entrenamiento point-in-time con su test de fuga, que **falla** con `make demo-leak`.
- **Etapa 3.** Comparé cuatro enfoques con el mismo protocolo:

  - popularidad;
  - GP-TopFreq, que es "lo que ya compró";
  - item-kNN de `implicit`;
  - HistGradientBoosting sobre el set point-in-time.

  El protocolo: split temporal, reentrenamiento por corte, K = 10, horizonte de 30 días y bootstrap pareado por cliente.
- **Cierre del circuito.** `make score` entrena el modelo final con todos los cortes con etiqueta, lo registra versionado en `models/<versión>/` (weights + metadata) y escribe el top-10 de hoy (2011-12-10) para los 5.852 clientes en `serving.recommendations`. Cada modelo de evaluación también queda en el registro.
- **Reproducibilidad.** Docker Compose + Make + uv, con un lock de solo wheels verificado en mac arm64 y en linux x86_64/aarch64.

## Qué encontré

**En los datos** (donde la documentación y los datos discrepan, mandan los datos):

| Hallazgo                                                                                                                                                                  | Qué decidí                                                                                                                                                                             |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Las dos hojas se solapan del 1 al 9 de diciembre de 2010: 22.523 filas idénticas                                                                                         | La clave de línea las colapsa: quedan 1.044.848 líneas                                                                                                                                 |
| 12.133 filas son duplicados exactos, pero solo el 14 % son adyacentes. Repetir un producto en una factura es normal                                                       | Las conservo                                                                                                                                                                             |
| Clases de línea                                                                                                                                                          | `sale` 1.015.071 · `cancellation` 19.165 · `non_product` 4.634 · `stock_adjustment` 3.391 · `zero_price` 2.581 · `bad_debt_adjustment` 6 (`marts.audit_line_classes`) |
| StockCode no es "5 dígitos": hay sufijos en mayúscula (12 %), 173 gemelos en minúscula (canal web, sin cliente) y 63 códigos que no son producto ni siguen el patrón | Cada código cae en una regla; un test falla si aparece un código sin regla                                                                                                             |
| `Customer ID` nulo en el 22,4 % de las ventas (15 % del revenue). Esas facturas son otro canal (web, con facturas de hasta 1.114 líneas)                               | La popularidad se calcula sin anónimos; la variante con anónimos va aparte                                                                                                             |
| Recompra fuerte: entre el 33 % y el 48 % de los pares (cliente, producto) de cada mes de 2011 ya se habían comprado antes                                                | Define la línea base de recompra                                                                                                                                                        |

**En los resultados.** Precision@10 de los clientes con historia que compraron en el horizonte, con IC del 95 % ([reports/results.md](../reports/results.md)):

| Enfoque                        | 2011-09 (n = 1.068)            | 2011-10 (n = 1.104)            | 2011-11 (n = 1.466)            |
| ------------------------------ | ------------------------------ | ------------------------------ | ------------------------------ |
| Popularidad                    | 0,102 [0,093; 0,112]           | 0,099 [0,091; 0,106]           | 0,115 [0,108; 0,122]           |
| GP-TopFreq (recompra)          | 0,266 [0,253; 0,281]           | 0,234 [0,221; 0,246]           | 0,250 [0,238; 0,261]           |
| Item-kNN (`implicit`)        | 0,184 [0,172; 0,197]           | 0,150 [0,140; 0,160]           | 0,160 [0,150; 0,169]           |
| **HistGradientBoosting** | **0,296 [0,282; 0,311]** | **0,266 [0,252; 0,279]** | **0,293 [0,281; 0,305]** |
| Δ HGB − GP-TopFreq (pareado) | +0,030 [+0,023; +0,038]        | +0,033 [+0,025; +0,041]        | +0,043 [+0,037; +0,050]        |

- **HGB supera a la mejor línea base en los tres cortes.** La mejora relativa es del 11 % al 17 %, y el intervalo pareado excluye el 0.
- **Item-kNN no supera a la recompra.** Lo reporto así.
- **Incertidumbre.** Para distinguir del ruido una mejora relativa del 5 % sobre GP-TopFreq hacen falta entre 697 y 982 clientes, es decir, entre 0,6 y 0,9 ventanas de 30 días como estas.
- **Fuga, cuantificada.** Con features tomadas 7 días después del corte (`pit_leak_days = 7`), la P@10 de HGB sube a 0,383 / 0,365 / 0,388: queda inflada entre un 29 % y un 37 %. El test singular de fuga falla con 12.147.339 filas.
- **Población evaluada.** El split temporal no deja entrar el futuro al entrenamiento. Lo único que se condiciona al futuro es *quién* se evalúa (clientes que compraron en el horizonte), y eso está declarado. Los compradores nuevos se reportan aparte (P@10 con popularidad: 0,07–0,08).

## Qué decidí y por qué

Cada decisión, con las alternativas que descarté, está en [decisiones/](decisiones/). Las principales:

- motor y entorno (ADR-002);
- identidad y clases de línea (003, 004);
- identidad de producto (005);
- incremental, snapshot y semántica temporal (006–008);
- set point-in-time (009);
- protocolo de evaluación (010);
- función objetivo (011, [funcion-objetivo.md](funcion-objetivo.md));
- emparejamiento de la Etapa 1 (012);
- enfoques de la Etapa 3 (001).

## Qué no hice y por qué

Recorté siguiendo el orden fijado de antemano. El set point-in-time y todo lo obligatorio quedaron protegidos.

- **Implementación de la Etapa 1.** Es opcional y no puntúa. El diseño incluye cómo se evaluaría.
- **Híbrido** con el score de kNN como feature de HGB. Era lo primero en el orden de recorte. Con tanta recompra, la mejora esperada es de un dígito porcentual (Li et al., 2023).
- **Ajuste de hiperparámetros.** Item-kNN usa K = 50 vecinos; HGB solo tiene early stopping sobre el corte de validación 2011-08-01.
- **Features bitemporales.** Están declaradas como límite y van al plan de producción.
- **EASE, ALS, TIFU-KNN y otras librerías.** Están descartadas con sus motivos en el ADR-001.

## Límites

- **Techo de candidatos.** Solo el 39–44 % de lo que los clientes compran entra en los candidatos de HGB (historia de 365 días + top-30 popular), así que HGB no puede recomendar el resto.
- **Casi todo el acierto es recompra:** más del 98 % en HGB y GP-TopFreq. El sistema explora poco: cobertura del 23–27 % del catálogo y Gini de 0,92–0,94.
- **Dataset A es un mayorista B2B británico** con un solo vendedor y precios en libras. Su patrón de recompra no se traslada sin más a consumidores BNPL en Venezuela.
- **La calibración de `p` es razonable pero no perfecta.** El Brier es de 0,031–0,044. Contra la referencia de predecir siempre la tasa base, `b·(1−b)`, eso es un skill del 9–12 %. En 2011-09 y 2011-11, `p` subestima en casi todos los deciles; en 2011-10 sobreestima el decil superior (0,20 contra 0,17 observado). Para usar `p·m` en producción habría que recalibrarla, por ejemplo con regresión isotónica sobre el corte anterior.
- **Lo que este dataset no permite construir:** la función objetivo completa (take rate, cupo, PD); ver [funcion-objetivo.md](funcion-objetivo.md).

## Horas dedicadas

**Total: ~9 horas** (fueron 6 sesiones de ~1,5 h cada una, durante 3 días)
