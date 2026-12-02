# ADR-006: Atributos de la dimensión de producto y snapshot

**Estado:** Aceptado (2026-12-02)

## Contexto
El §6.5 pide un snapshot sobre un atributo que cambie en producción. En los datos hay 648 códigos con más de una descripción y 51 renombres sucesivos, y los precios tienen tramos mayoristas: en 2.103 productos el precio máximo supera el doble del mínimo.

## Decisión
**Descripción canónica.** La descripción normalizada más frecuente entre las ventas. Los empates se resuelven por la más reciente y, después, por orden alfabético.

**Precio de referencia.** La mediana de los últimos 90 días de ventas del producto, contados hacia atrás desde su última venta.

**Snapshot.** `snap_product` usa la estrategia `check` sobre esos dos atributos y corre después de cada ventana de carga.

## Opciones descartadas
- **Precio medio.** Es sensible a los tramos mayoristas.
- **Ventana global de 90 días.** Dejaría sin precio a los productos inactivos.
- **Estrategia `timestamp`.** La fuente no tiene un `updated_at` confiable.

## Consecuencias
La feature diaria de precio usa un promedio ponderado por cantidad, porque una mediana móvil diaria es cara de calcular. La mediana queda en la dimensión y en el snapshot.

## Validación
`test_snapshot_registered_changes`: tras la segunda ventana, 1.448 productos tienen 2 o más versiones.
