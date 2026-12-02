# Función objetivo del recomendador (§8.4)

**Qué maximiza.** El **margen de contribución incremental ajustado por riesgo**, por usuario, en una ventana de 90 días. Las 3 cuotas cubren 42 días; el resto da tiempo a que aparezca la mora. Se mide con un A/B contra un holdout.

Cashea no cobra intereses: cobra un *take rate* (τ) al aliado y asume el riesgo de crédito. Por eso el valor de una compra no es su precio (P), sino el margen:

`m = τ·P − PD·LGD·EAD − costo de fondeo`

Lo que interesa es lo que la recomendación *causa*, así que el score es `(p₁ − p₀)·m`:
- `p₁` = P(compra | recomendado);
- `p₀` = P(compra | no recomendado).

En Amazon, al menos el 75 % de los clics en recomendaciones habrían ocurrido igual (Sharma et al., 2015).

Mientras no existan registros de impresiones con un holdout aleatorio, `p₀` no se puede estimar. Por eso la versión 1 ordena por `p·m`. El cargo de reactivación de $4 por cuota atrasada **queda fuera** del objetivo: si contara como ingreso, el sistema ganaría recomendando compras que terminan en mora.

**La restricción dura.** El monto financiado no puede superar el cupo disponible (el cupo total menos las cuotas pendientes). El precio no tiene tope, porque la inicial es flexible: la inicial requerida es `max(inicial mínima del nivel y el aliado, precio − disponible)`. La restricción funciona como un **filtro**: nunca se muestra un plan que el checkout vaya a rechazar.

También son filtros las reglas de elegibilidad:
- la cuenta no está pausada por mora;
- la Línea Cotidiana se usa solo en tienda física;
- Más Cuotas exige nivel ≥ 3 y un producto habilitado;
- el aliado tiene canal online.

El efectivo extra para la inicial se trata como penalización: `p` baja cuando sube la inicial requerida. Las restricciones de cartera (presupuesto de pérdida, exposición mínima por aliado) entran como multiplicadores de Lagrange.

**Dónde se equivoca un sistema que solo maximiza conversión.** Con la restricción y dos palancas en el score se cubren cinco de las seis fallas:

| Falla de solo-conversión | Qué la corrige |
|---|---|
| Satura el cupo, un recurso escaso | La restricción dura y un guardarraíl de utilización |
| Ignora el take rate y prefiere lo barato y popular | `τ·P` en el margen |
| Le vende a quien no va a pagar (Cashea asume el riesgo) | `PD·LGD·EAD` en el margen |
| Destruye valor futuro: la mora baja de nivel y reduce el cupo | La PD anticipa la mora; guardarraíl de mora a 7, 14 y 28 días |
| Ignora el riesgo cambiario (USD fijo, pago en Bs al BCV) | Parcial: la PD condicionada al plazo y a Más Cuotas |
| Canibaliza compras que iban a ocurrir igual | `p₁ − p₀` (el holdout) |

Una observación útil: la compra deja margen si `PD < τ / (LGD·f)`, donde `f` es la fracción financiada. Con la inicial del 60 % (nivel 1) el umbral de PD es el doble que con la inicial del 20 %. **Los niveles ya funcionan como control de exposición.**

**Contradicción con la Etapa 3, declarada.** La Etapa 3 estima la **propensión de compra** `p = P(compra en 30 días | historia)`, aprendida de compras sin recomendaciones: es el término de conversión del objetivo. Ni `p₁` ni el uplift `p₁ − p₀` se pueden estimar sin registrar qué se mostró; para eso está el holdout del plan de producción. El Dataset A no trae take rate, cupo, riesgo ni aliado, y el enunciado pide no simularlos. Además, su métrica offline premia justamente la canibalización: el 99 % de los aciertos de HGB y de GP-TopFreq son productos que el cliente ya había comprado ([reports/results.md](../reports/results.md)). Lo construido es el término de conversión de este objetivo, no el objetivo completo.

Cómo entra este objetivo en el pipeline (filtro, score `p·m`, medición) y qué insumos faltan: ver el [plan de producción](plan-produccion.md).
