# ADR-003: Identidad de línea

**Estado:** Aceptado (2026-12-02)

## Contexto
Las dos hojas se solapan del 1 al 9 de diciembre de 2010: 22.523 filas idénticas. Hay además 12.133 filas que son duplicados exactos, pero solo el 14 % son adyacentes. El incremental necesita una clave estable.

## Decisión
`line_id = md5(campos tipados) || '-' || número de copia`. El número de copia es un `row_number()` entre filas idénticas de la misma hoja.

Las copias son indistinguibles, así que la numeración es determinista. Como el solape es el mismo multiconjunto en las dos hojas, ambas producen las mismas claves y el solape se colapsa en `int_lines`.

## Opciones descartadas
- **`(factura, número de línea)`.** No es estable: el orden de las líneas difiere entre hojas en 769 de 22.523 pares.
- **`md5` sin número de copia.** Borra repeticiones legítimas: repetir un producto en varias líneas de una factura es normal (20.059 pares).

## Consecuencias
Los duplicados exactos se conservan como líneas distintas. Para recomendar (compró / no compró) no cambia nada; solo cambia las features de cantidad.

## Validación
El landing tiene 1.067.371 filas y `int_lines` 1.044.848 claves únicas: `test_full_load_counts` y `test_dedup_and_valid_sales_counts`.
