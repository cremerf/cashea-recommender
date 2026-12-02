# ADR-012: Etapa 1: métrica y regla de emparejamiento

**Estado:** Aceptado (2026-12-02)

## Contexto
El §5 pide la regla con la que se empareja cada elemento predicho con su referencia, incluyendo qué pasa ante split, merge y omisión.

## Decisión
**Unidad de evaluación.** El ítem (`group_id`).

**Métrica principal.** F1 de ítems, más precisión, recall, métricas por campo y por recibo.

**Emparejamiento.** Húngaro uno a uno, con un score igual a la similitud del nombre normalizado y un umbral τ = 0,5.

**Conteo estricto.**
- Split: 1 TP + 1 FP.
- Merge: 1 TP + 1 FN.
- Omisión: 1 FN.

Los tres tipos de error se cuentan además por separado.

## Opciones descartadas
- **Greedy.** El resultado depende del orden.
- **Bolsa de campos, como el F1 de Donut.** No detecta los splits.
- **Crédito parcial, como CLEval.**
- **Alineación por orden.**
- **Score con el precio adentro.** Un precio mal leído nunca llega al umbral y el error de campo se convierte en FP + FN.

## Consecuencias
Los precedentes vienen de DocILE (matching bipartito de peso máximo). La curva de F1 en función de τ responde de antemano la pregunta "¿qué pasa si cambio el umbral?".

## Validación
Es solo diseño. La validación propuesta son tests sintéticos con un split, un merge y una omisión de conteo conocido ([etapa1-diseno.pdf](../etapa1-diseno.pdf)).
