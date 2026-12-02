# ADR-004: Clases de línea: clasificar, no borrar

**Estado:** Aceptado (2026-12-02)

## Contexto
En la defensa se pregunta "qué filas dejaste fuera y con qué regla".

## Decisión
Staging conserva todas las filas y les asigna una clase. La precedencia es:

1. Factura `A` → `bad_debt_adjustment`
2. Factura `C` → `cancellation`
3. Código en el seed de no-producto → `non_product`
4. Cantidad < 0 → `stock_adjustment`
5. Precio = 0 → `zero_price`
6. Todo lo demás → `sale`

Solo `sale` cuenta como compra. `marts.audit_line_classes` cuenta las filas de cada clase.

## Opciones descartadas
- **Filtrar en staging.** Pierde la trazabilidad de qué se excluyó.
- **Una clase extra para entrenar.** "Canceló este producto" sería una feature, no una clase.

## Consecuencias
Clases resultantes:

| Clase | Filas |
|---|---|
| `sale` | 1.015.071 |
| `cancellation` | 19.165 |
| `non_product` | 4.634 |
| `stock_adjustment` | 3.391 |
| `zero_price` | 2.581 |
| `bad_debt_adjustment` | 6 |

## Validación
`assert_line_class_counts_reconcile` (la auditoría suma lo mismo que `int_lines`) y `accepted_values` sobre `line_class`.
