# ADR-010: Protocolo de evaluación de la Etapa 3

**Estado:** Aceptado (2026-12-02)

## Contexto
El §7 pide declarar cómo se parten los datos, qué se mide, si hay fuga y con qué incertidumbre.

## Decisión
**Split temporal global.**
- Validación: 2011-08-01.
- Test: 2011-09-01, 2011-10-01 y 2011-11-01.
- En cada corte se reentrena con todas las ventanas cuya etiqueta cerró antes del corte.

**Tarea.** Top-10 con horizonte de 30 días. La mediana entre días de compra es de 32 días.

**Población evaluada.** Clientes con historia antes del corte que compraron en el horizonte. Los compradores nuevos se reportan aparte.

**Métricas.**
- Principal: Precision@10.
- Secundarias: Recall, NDCG y HitRate @10; cobertura, Gini y la proporción de aciertos repetidos frente a explorados.

**Incertidumbre.** Bootstrap pareado por cliente, con 2.000 remuestreos y semilla 42.

**MDE para una mejora relativa del 5 %.** `n = ((z₀.₉₇₅ + z₀.₈)·σ_d / (0,05·μ))²`.

## Opciones descartadas
- **Split aleatorio y leave-one-out.** Filtran el futuro (Meng et al. 2020; Ji et al. 2023).
- **Un solo corte de test.** No muestra la variación entre meses.

## Consecuencias
**Fuga.**
- Declarada: la población evaluada está condicionada a haber comprado en el horizonte.
- Cuantificada: con una fuga de 7 días, la P@10 de HGB sube entre un 29 % y un 37 %.

## Validación
- `test_training_rows_end_before_test_cutoff`.
- `test_run_rejects_cutoff_beyond_data`.
- `make reco` corrido dos veces da el mismo sha.
