# ADR-009: Set de entrenamiento point-in-time (§6.10)

**Estado:** Aceptado (2026-12-02)

## Contexto
Es el punto que más importa de la Etapa 2.

## Decisión
**Eventos.** Pares (cliente, corte mensual), desde 2010-06-01.

**Candidatos.** Lo que el cliente compró en los últimos 365 días, más el top-30 popular de los últimos 30 días. Solo entran productos activos en los 90 días previos.

**Etiqueta.** Compra en los 30 días siguientes al corte, neta de cancelaciones exactas dentro de esa ventana.

**Join.** El macro `pit_join` trae la última fila con `ts <= corte`:
- con un lateral para las tablas diarias;
- con un range join sobre versiones contiguas para cliente × producto.

El mismo macro arma `ml_train_pit` y `ml_score_set`.

## Opciones descartadas
- **Top-100 popular.** Generaba 11,9 M de candidatos; dos tercios venían solo de popularidad y no cabía en la memoria.
- **Join por igualdad de fecha.** Solo es correcto con tablas densas.

## Consecuencias
Para mantener el join rápido:
- índices creados sin nombre fijo, porque un nombre fijo chocaba con la tabla de backup de dbt;
- un `analyze` después de cada build;
- el join se hace primero al grano entidad × corte.

El top-30 deja un techo: el recall de candidatos es de 0,39 a 0,44.

## Validación
- `assert_train_pit_no_future_features` falla si `feature_ts > corte` o si `_max_source_ts >= corte`. **`make demo-leak` lo hace fallar con 12.147.339 filas.**
- `assert_train_pit_uses_latest_feature`, `assert_label_windows_within_data` y `assert_no_label_for_inactive_products`.
