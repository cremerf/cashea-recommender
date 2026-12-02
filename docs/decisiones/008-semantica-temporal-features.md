# ADR-008: Semántica temporal del feature store

**Estado:** Aceptado (2026-12-02)

## Contexto
El §6 exige una marca de tiempo que permita reconstruir el valor vigente en cualquier instante pasado.

## Decisión
**Tiempo de evento.** `InvoiceDate` es el único reloj real del dataset.

**Marca de tiempo.** `feature_ts` es el inicio del día. El valor usa solo datos con `invoice_ts < feature_ts`; los frames de ventana terminan en `1 preceding`. `_max_source_ts` registra el último dato que se usó.

**Tablas.**
- Densas por día para cliente y producto.
- Por evento (`valid_from` / `valid_to`) para cliente × producto.

**Contratos.** Las tres tablas tienen `contract: enforced`.

## Opciones descartadas
- **`<=` o fin de día.** Filtra compras del mismo día del evento.
- **Bitemporal.** Es más correcto ante registros tardíos, pero acá no hay un reloj de carga real. Queda declarado como límite.

## Consecuencias
Los conteos distintos en ventana (productos de un cliente, compradores de un producto) se calculan con intervalos de cobertura que no se superponen, lo que evita un range join.

## Validación
`assert_features_use_only_past` y `assert_features_match_bruteforce`. Con `feature_lag_days = 0` fallan con 1.245.986 y 13.423 filas respectivamente.
