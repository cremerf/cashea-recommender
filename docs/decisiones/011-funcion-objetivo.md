# ADR-011: Función objetivo del recomendador

**Estado:** Aceptado (2026-12-02)

## Contexto
El §8.4 pide definir qué maximizar, la restricción dura y en qué falla un sistema que solo maximiza conversión, a partir de la mecánica de Cashea.

## Decisión
**Objetivo.** Margen de contribución incremental ajustado por riesgo, `(p₁ − p₀)·m`, con `m = τ·P − PD·LGD·EAD − costo de fondeo`. Se mide con un A/B a 90 días.

**Versión 1.** `p·m`, mientras no existan registros de impresiones con holdout.

**Restricción dura.** Monto financiado ≤ cupo disponible, aplicada como filtro.

**Exclusión.** El cargo de $4 por atraso queda fuera del objetivo.

## Opciones descartadas
- **Conversión.** Las seis fallas están en [funcion-objetivo.md](../funcion-objetivo.md).
- **GMV.** Infla la exposición y no ve el take rate.
- **Revenue por take rate.** Ignora el riesgo.
- **Valor de largo plazo en el score.** Es especulativo; queda como guardarraíl.

## Consecuencias
La Etapa 3 construye solo `p₁`, y eso se declara como contradicción con este objetivo.

La integración (filtro duro + `ml_margin` + orden por `p·m`) está diseñada en el [plan de producción](../plan-produccion.md). No se implementó porque faltan τ, PD, LGD y línea.

## Validación
[funcion-objetivo.md](../funcion-objetivo.md), con la tabla de Pareto que muestra que la restricción y dos palancas cubren cinco de las seis fallas.
