# Nota de cumplimiento del feature store (§6.9)

Cada mínimo del §6 está cumplido por algún modelo y verificado por algún test. Todos los tests que se listan pueden fallar; la última columna dice cómo hacerlos fallar.

| Mínimo | Cómo se cumple | Test que lo verifica | Cómo se hace fallar |
|---|---|---|---|
| **Clave de entidad estable** | `line_id` = md5 de los campos tipados + número de copia entre filas idénticas. Las dos hojas generan las mismas claves en su solape. `product_id = upper(trim(StockCode))`; `customer_id` entero | `unique`/`not_null` en `fct_sales_lines.line_id`, `dim_product.product_id` y `dim_customer.customer_id`; `assert_grain_unique` (grano único en las tres tablas de features y en `ml_train_pit`); `assert_every_stock_code_has_rule` (todo código cae en una regla); pytest `test_dedup_and_valid_sales_counts` (1.044.848 claves) | Sacar `PADS` del seed `non_product_codes` |
| **Marca de tiempo para reconstruir el valor vigente** | Cada fila de feature tiene `feature_ts` (o `valid_from`) y `_max_source_ts`. El valor usa solo datos con `invoice_ts < feature_ts` | `assert_features_use_only_past` (fuga por el límite común de los frames), `assert_features_match_bruteforce` (recalcula **todas** las features desde las líneas de venta y cancelación y detecta una fuga en una sola feature), `assert_train_pit_no_future_features`, `assert_train_pit_uses_latest_feature` | `dbt build --vars '{feature_lag_days: 0}'`, `make demo-leak`, o cambiar el frame de una sola feature a `current row` |
| **Esquema tipado y estable** | Tipos explícitos en staging; `contract: enforced` en las tres tablas de features | Contratos de dbt (fallan al compilar si cambia un tipo o una columna); `accepted_values` en `line_class` y `label` | Cambiar el tipo de una columna en `feat_*` |
| **Cálculo determinista** | `_loaded_at` derivado del mes (no de `now()`); `merge` idempotente; empates resueltos por `product_id`; lecturas con `ORDER BY` fijo; semilla 42 | pytest `test_rerun_is_idempotent` y `test_second_run_did_not_reprocess`; `make reco` dos veces da el mismo sha de `results.csv` | Cargar con `_loaded_at = now()` |
| **Pruebas que fallen si se rompe lo anterior** | Las de esta tabla, más `assert_line_class_counts_reconcile` (nada se descarta sin registro) y `assert_label_windows_within_data` | `make test` | Ver la columna anterior |

El join point-in-time está definido una sola vez, en el macro `pit_join`. Lo usan tanto el set de entrenamiento (`ml_train_pit`) como el de scoring (`ml_score_set`), y eso garantiza que entrenar y predecir lean las features igual.
