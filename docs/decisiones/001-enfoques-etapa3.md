# ADR-001: Enfoques de recomendación de la Etapa 3

**Estado:** Aceptado (2026-12-02)
**Fecha:** 2026-12-01
**Decide:** Fede

## Contexto

La Etapa 3 pide comparar al menos tres enfoques bajo el mismo protocolo: dos elegidos por nosotros, más una línea base no personalizada. Como el escenario admite recompra, también se pide la línea base "lo que este cliente ya compró" (§7.2). El protocolo ya está decidido:

- top-10;
- horizonte de 30 días;
- cortes mensuales con reentrenamiento;
- Precision@10 como métrica principal;
- bootstrap pareado.

Restricciones que pesan en la decisión:

- **Datos:** 5.852 clientes mayoristas y 4.619 productos. La recompra es fuerte: entre el 33 % y el 48 % de los pares (cliente, producto) de cada mes de 2011 ya se habían comprado antes.
- **Ejecución:** CPU, con Docker en Linux y una vía nativa en macOS arm64. Python 3.12, con numpy 2.5, pandas 3.1 y scikit-learn 1.9.
- **Presupuesto:** 8 horas para todo el challenge.
- **Determinismo:** el resultado tiene que poder reproducirse.
- **Función objetivo (§8.4):** necesita que `p` sea una probabilidad, porque el ranking es `p·m`.
- **Feature store:** el §6.6 pide que las features "alimenten tu recomendador". Algún enfoque tiene que consumir el feature store.

La pregunta de fondo es si conviene HistGradientBoosting o un componente off-the-shelf de alguna librería. Las fuentes que se citan abajo:

- Li, Jullien, Ariannezhad y de Rijke (2023), *A Next Basket Recommendation Reality Check*, ACM TOIS 41(4). [arXiv 2109.14233](https://arxiv.org/abs/2109.14233).
- Steck (2019), *Embarrassingly Shallow Autoencoders for Sparse Data* (EASE), WWW '19. [arXiv 1905.03375](https://arxiv.org/abs/1905.03375).
- Ferrari Dacrema, Cremonesi y Jannach (2019), *Are We Really Making Much Progress?*, RecSys '19. [arXiv 1907.06902](https://arxiv.org/abs/1907.06902).
- Hu, He, Gao y Zhang (2020), *Modeling Personalized Item Frequency Information for Next-basket Recommendation* (TIFU-KNN), SIGIR '20. [arXiv 2006.00556](https://arxiv.org/abs/2006.00556).

## Decisión

| # | Enfoque | Rol | Implementación |
|---|---|---|---|
| 1 | Popularidad: compradores distintos en los 30 días previos al corte, solo clientes identificados | Línea base obligatoria | SQL o pandas |
| 2 | Recompra, implementada como GP-TopFreq: los productos del cliente ordenados por frecuencia, con desempate por recencia y después por `product_id`; si quedan huecos, se completan con popularidad | Línea base obligatoria | pandas, unas 10 líneas |
| 3 | Item-kNN off-the-shelf: `implicit` (`CosineRecommender`), ajustado en cada corte con `filter_already_liked_items=False` | Enfoque propio que explora por co-compra | `implicit` (2 paquetes) |
| 4 | `HistGradientBoostingClassifier` (log loss) sobre el set point-in-time del feature store | Enfoque propio. Da `p` nativa y consume el feature store | scikit-learn |

Cómo se configura HGB:

- **Early stopping:** usa el corte de validación como `X_val, y_val`. Si no se le pasa, el default de sklearn activa un split aleatorio cuando hay más de 10.000 muestras, y eso mezclaría tiempos.
- **Sin `class_weight='balanced'`:** distorsiona `p`.
- **Calibración:** se verifica con Brier y con una curva de confiabilidad sobre el corte siguiente.

Análisis adicional: la Precision@10 se descompone en ítems repetidos y explorados, con el método de Li et al. 2023, §5.3. Así se ve de dónde viene cada acierto.

Extensión opcional, que es lo primero que se recorta: un híbrido que agrega el score de item-kNN como feature de HGB.

## Opciones consideradas

| Opción | Complejidad | `p` nativa | Recompra | Dependencias | Horas (estimadas) | Veredicto |
|---|---|---|---|---|---|---|
| A. Solo HGB | Media | Sí | Fuerte, por features | 0 | 3–4 | **Se adopta**, como enfoque 4 |
| B1. ALS (`implicit`) | Baja | No: hay que calibrar | Media, no verificada | +2 | 1–2 | Descartada. Hay que ajustar factores, regularización y alpha, y en datos con mucha recompra pierde contra la frecuencia (Li et al. §4.2) |
| B2. EASE | Baja | No | **Nula**: diag(B) = 0 (Steck 2019, ec. 8) | 0 | 1 | Descartada. Por construcción no recomienda recompra |
| B3. Item-kNN (`implicit`) | Baja | No | Media | +2 | 1 | **Se adopta**, como enfoque 3. Es off-the-shelf, determinista y prácticamente sin hiperparámetros. Ferrari Dacrema 2019: un kNN bien ajustado le gana a la mayoría de los modelos neuronales |
| C. Híbrido (scores de CF como features de HGB) | Alta | Sí | Fuerte | 0–2 | 4–6 | Queda como extensión opcional. Con mucha recompra, la ganancia esperada es de un dígito porcentual (Li et al. §5.4) y probablemente cae dentro del intervalo de confianza |
| D1. GP-TopFreq | Mínima | No | Fuerte | 0 | 0,5–1 | **Se adopta como la definición de la línea base de recompra.** Li et al.: "GP-TopFreq should be the baseline for every NBR method" |
| D2. TIFU-KNN | Media | No | Fuerte | 0 | 1,5–2 | Descartada. En la implementación de cornac, el término de vecinos colapsa a un escalar (por lectura de código). Hacerla a mano cuesta horas, y en un régimen tipo Dunnhumby apenas mejora a GP-TopFreq: 0,2396 contra 0,2356 (Li et al., tabla 4) |
| Otras librerías | — | — | — | — | — | Descartadas por instalación:<br>• rectools, recpack, recommenders y replay-rec exigen pandas < 3.<br>• lightfm no publica wheels.<br>• recbole y lenskit arrastran torch.<br>• surprise solo trabaja con ratings explícitos |

## Análisis de trade-offs

- **Ninguna librería entrega `p`.** implicit, cornac, LightFM, recpack y lenskit devuelven scores. La `p` que necesita `p·m` sale de un clasificador con log loss o de calibrar un score. Por eso la librería sirve para **aportar una señal de exploración**, no para reemplazar al clasificador.
- **La recompra domina.** En datasets con un ratio de repetición como el nuestro (Dunnhumby: 0,409), más del 97 % del acierto de los métodos fuertes viene de ítems repetidos (Li et al. §5.4). Las líneas base de frecuencia son difíciles de superar. Es plausible que **HGB no le gane a GP-TopFreq** de forma significativa. Si pasa, se reporta así: el enunciado puntúa reportarlo.
- **HGB se queda por tres motivos:**
  1. Es el único enfoque que consume el feature store, como pide el §6.6.
  2. Da `p` nativa, como pide el §8.4.
  3. Captura la recompra con features de frecuencia y recencia, que son las señales que la literatura identifica como dominantes.
- **Item-kNN se queda** porque es el único enfoque que puede recomendar algo que el cliente nunca compró, aparte de la popularidad. Usar `implicit` evita implementarlo a mano.

## Consecuencias

**Se vuelve más fácil:**
- Las dos líneas base salen casi gratis.
- Item-kNN se resuelve con unas 3 líneas de `implicit`.
- La comparación está anclada en evidencia publicada: si HGB no gana, ya tenemos el porqué.

**Se vuelve más difícil:**
- `implicit` suma una dependencia compilada.
- Hay que verificar en tiempo de ejecución que importa y es determinista, tanto en Linux como en macOS arm64 (con `num_threads=1`).

**Queda para revisar:**
- Si sobra tiempo, el híbrido C.
- Si la descomposición repetido/explorado muestra más exploración que en las referencias de supermercado, ALS o EASE como candidatos de exploración.

**Validación:**
- Tabla con los 4 enfoques y su IC del 95 % en los 3 cortes de test.
- Descomposición repetido/explorado.
- Brier y curva de confiabilidad de HGB.
- `make check` importa `implicit`.

## Action items

1. [ ] Implementar popularidad y GP-TopFreq con un mismo módulo de evaluación.
2. [ ] Item-kNN con `implicit.nearest_neighbours.CosineRecommender`, `filter_already_liked_items=False` y `num_threads=1`.
3. [ ] HGB con `X_val, y_val` temporal, sin reponderar clases, más Brier y la curva de confiabilidad.
4. [ ] Descomposición repetido/explorado de Precision@10.
5. [ ] Opcional: el score de kNN como feature de HGB.

## Resultados medidos (2026-12-02)

Precision@10 en los cortes 2011-09 / 10 / 11 ([reports/results.md](../../reports/results.md)):

| Enfoque | P@10 |
|---|---|
| HGB | 0,296 / 0,266 / 0,293 |
| GP-TopFreq | 0,266 / 0,234 / 0,250 |
| Item-kNN | 0,184 / 0,150 / 0,160 |
| Popularidad | 0,102 / 0,099 / 0,115 |

- **HGB contra GP-TopFreq (Δ pareado):** +0,030, +0,033 y +0,043. El IC del 95 % excluye el 0 en los tres cortes.
- **Item-kNN:** no supera a la recompra.
- **Recompra:** más del 98 % de los aciertos de HGB y de GP-TopFreq son productos ya comprados.
- **El híbrido opcional no se implementó:** fue lo primero en el orden de recorte.
