# ADR-005: Qué es un producto

**Estado:** Aceptado (2026-12-02)

## Contexto
UCI dice que StockCode es "5 dígitos", pero los datos muestran otra cosa:
- un 12 % de los códigos tiene sufijo en mayúscula;
- hay 173 códigos con un gemelo en minúscula (canal web, sin cliente);
- hay 63 códigos que no siguen ningún patrón (envío, ajustes, vouchers, DCGS*).

## Decisión
`product_id = upper(trim(StockCode))`. Cada código cae en una regla:
- es **producto** si cumple `^[0-9]{5}[A-Z]*$` o está en `product_code_exceptions` (DCGS*, SP1002);
- es **no-producto** si está en `non_product_codes` (POST, DOT, M, D, S, B, BANK CHARGES, ADJUST*, AMAZONFEE, CRUK, TEST*, GIFT*, PADS…).

Las variantes con sufijo son productos distintos. Los códigos que comparten descripción no se unen.

## Opciones descartadas
- **Unir códigos por descripción.** Mezclaría productos distintos y renombres. Hay 28 casos en ventas, por ejemplo el cambio de código 84791 → 22595; queda declarado como límite.
- **Distinguir mayúsculas de minúsculas.** Separaría el mismo producto según el canal: en 163 de los 173 gemelos la descripción principal es la misma.

## Consecuencias
PADS se clasifica como no-producto porque su precio es un artefacto (0,001).

## Validación
`assert_every_stock_code_has_rule`. Si se saca `PADS` del seed, el test falla con una fila.
