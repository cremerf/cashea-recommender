# ADR-007: Modelo incremental

**Estado:** Aceptado (2026-12-02)

## Contexto
El §6.4 pide procesar el histórico en ventanas y demostrar que la segunda corrida no reprocesa lo ya cargado, justificando la estrategia y qué pasa con un registro que llega tarde.

## Decisión
`int_lines` usa la estrategia `merge` con `unique_key = line_id` y la marca de agua `_loaded_at > max(_loaded_at)`.

`_loaded_at` es determinista: es el primer instante del mes siguiente al de la factura.

La factura real 529368 (de 2010-10) se retiene y se entrega en el último lote. Simula un registro que llega tarde.

## Opciones descartadas
- **`append`.** Duplica las filas si se reprocesa un lote.
- **`delete+insert`.** Es el equivalente de `insert_overwrite` en Postgres. Reemplaza el lote entero, sin granularidad de fila.

**Qué garantiza `merge` acá y qué no.** Una línea idéntica que vuelve a llegar con un `_loaded_at` posterior no se duplica: matchea por `line_id`. Pero como `line_id` es un hash del contenido, una línea *corregida* llega con otra clave y se suma como nueva, y la vieja no se borra. Las correcciones y las bajas no se propagan. Es un límite: en producción hace falta una clave de línea que venga de la fuente (recibo y número de línea).

## Consecuencias
**Registro tardío.** Como la marca de agua es la fecha de carga y no `InvoiceDate`, el registro entra igual; con `InvoiceDate` se perdería. Al reconstruir las features, sus valores pasados cambian: es el límite de no ser bitemporal.

**Recarga de lotes.** La carga reemplaza los lotes que entrega, así que volver a correr no duplica `raw`.

## Validación
`test_second_run_did_not_reprocess` (`_processed_invocation_id` distinto por ventana), `test_late_invoice_landed_in_last_batch` y `test_rerun_is_idempotent`.
