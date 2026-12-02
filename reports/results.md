# Resultados Etapa 3

K = 10, horizonte 30 días, bootstrap pareado por cliente (2000 remuestreos, semilla 42), IC 95 %.

## Corte 2011-09-01

Clientes evaluados: 1068 · compradores nuevos (aparte): 188 (P@10 con popularidad: 0.0846) · mejor línea base: `gp_topfreq` · recall de candidatos de HGB: 0.441 · iteraciones HGB: 79

| Enfoque | P@10 [IC 95 %] | Δ vs mejor base [IC 95 %] | R@10 | NDCG@10 | Hit@10 | Cobertura | Gini | % aciertos repetidos |
|---|---|---|---|---|---|---|---|---|
| popularity | 0.1024 [0.0932, 0.1117] | -0.1638 [-0.1769, -0.1513] | 0.0394 | 0.1080 | 0.4654 | 0.0021 | 0.998 | 75.8 |
| popularity_with_anonymous | 0.1038 [0.0949, 0.1128] | -0.1624 [-0.1757, -0.1496] | 0.0410 | 0.1084 | 0.4803 | 0.0021 | 0.998 | 73.1 |
| gp_topfreq | 0.2662 [0.2526, 0.2806] | +0.0000 [+0.0000, +0.0000] | 0.1680 | 0.3211 | 0.7959 | 0.3783 | 0.861 | 99.9 |
| item_knn | 0.1844 [0.1724, 0.1965] | -0.0818 [-0.0934, -0.0711] | 0.1106 | 0.2131 | 0.6732 | 0.1981 | 0.968 | 91.2 |
| hgb | 0.2961 [0.2824, 0.3107] | +0.0299 [+0.0228, +0.0376] | 0.1810 | 0.3570 | 0.8099 | 0.2250 | 0.935 | 99.2 |

MDE: para detectar una mejora relativa del 5 % sobre `gp_topfreq` (potencia 80 %, α 5 %) hacen falta 697 clientes ≈ 0.7 ventanas de 30 días como esta.

Calibración de HGB: Brier 0.0312 · tasa base 0.0364

| Decil de p | p media | tasa observada | n |
|---|---|---|---|
| 1 | 0.0019 | 0.0019 | 38469 |
| 2 | 0.0032 | 0.0037 | 38469 |
| 3 | 0.0043 | 0.0049 | 38469 |
| 4 | 0.0058 | 0.0076 | 38469 |
| 5 | 0.0081 | 0.0112 | 38469 |
| 6 | 0.0115 | 0.0176 | 38468 |
| 7 | 0.0170 | 0.0264 | 38469 |
| 8 | 0.0268 | 0.0381 | 38469 |
| 9 | 0.0480 | 0.0665 | 38469 |
| 10 | 0.1592 | 0.1862 | 38469 |

## Corte 2011-10-01

Clientes evaluados: 1104 · compradores nuevos (aparte): 215 (P@10 con popularidad: 0.0716) · mejor línea base: `gp_topfreq` · recall de candidatos de HGB: 0.392 · iteraciones HGB: 71

| Enfoque | P@10 [IC 95 %] | Δ vs mejor base [IC 95 %] | R@10 | NDCG@10 | Hit@10 | Cobertura | Gini | % aciertos repetidos |
|---|---|---|---|---|---|---|---|---|
| popularity | 0.0987 [0.0912, 0.1064] | -0.1348 [-0.1466, -0.1226] | 0.0392 | 0.1071 | 0.5408 | 0.0021 | 0.998 | 64.4 |
| popularity_with_anonymous | 0.0936 [0.0859, 0.1012] | -0.1399 [-0.1518, -0.1275] | 0.0368 | 0.1032 | 0.5127 | 0.0021 | 0.998 | 63.7 |
| gp_topfreq | 0.2335 [0.2206, 0.2460] | +0.0000 [+0.0000, +0.0000] | 0.1368 | 0.2799 | 0.7518 | 0.3916 | 0.857 | 99.8 |
| item_knn | 0.1498 [0.1396, 0.1602] | -0.0837 [-0.0939, -0.0726] | 0.0826 | 0.1748 | 0.6051 | 0.1935 | 0.971 | 88.5 |
| hgb | 0.2662 [0.2518, 0.2793] | +0.0327 [+0.0250, +0.0406] | 0.1496 | 0.3108 | 0.7971 | 0.2276 | 0.932 | 98.6 |

MDE: para detectar una mejora relativa del 5 % sobre `gp_topfreq` (potencia 80 %, α 5 %) hacen falta 982 clientes ≈ 0.9 ventanas de 30 días como esta.

Calibración de HGB: Brier 0.0313 · tasa base 0.0357

| Decil de p | p media | tasa observada | n |
|---|---|---|---|
| 1 | 0.0021 | 0.0021 | 39485 |
| 2 | 0.0039 | 0.0044 | 39484 |
| 3 | 0.0057 | 0.0064 | 39484 |
| 4 | 0.0081 | 0.0087 | 39484 |
| 5 | 0.0118 | 0.0124 | 39484 |
| 6 | 0.0175 | 0.0182 | 39484 |
| 7 | 0.0263 | 0.0262 | 39484 |
| 8 | 0.0405 | 0.0415 | 39484 |
| 9 | 0.0704 | 0.0674 | 39484 |
| 10 | 0.2045 | 0.1694 | 39485 |

## Corte 2011-11-01

Clientes evaluados: 1466 · compradores nuevos (aparte): 190 (P@10 con popularidad: 0.0779) · mejor línea base: `gp_topfreq` · recall de candidatos de HGB: 0.437 · iteraciones HGB: 91

| Enfoque | P@10 [IC 95 %] | Δ vs mejor base [IC 95 %] | R@10 | NDCG@10 | Hit@10 | Cobertura | Gini | % aciertos repetidos |
|---|---|---|---|---|---|---|---|---|
| popularity | 0.1150 [0.1080, 0.1221] | -0.1347 [-0.1464, -0.1233] | 0.0486 | 0.1286 | 0.5894 | 0.0021 | 0.998 | 63.2 |
| popularity_with_anonymous | 0.1113 [0.1044, 0.1181] | -0.1385 [-0.1500, -0.1275] | 0.0472 | 0.1247 | 0.5819 | 0.0021 | 0.998 | 63.8 |
| gp_topfreq | 0.2497 [0.2382, 0.2614] | +0.0000 [+0.0000, +0.0000] | 0.1499 | 0.2945 | 0.7926 | 0.4390 | 0.846 | 99.9 |
| item_knn | 0.1596 [0.1501, 0.1693] | -0.0901 [-0.0995, -0.0813] | 0.0942 | 0.1849 | 0.6330 | 0.2229 | 0.968 | 89.4 |
| hgb | 0.2931 [0.2811, 0.3053] | +0.0434 [+0.0366, +0.0503] | 0.1720 | 0.3448 | 0.8363 | 0.2691 | 0.923 | 99.0 |

MDE: para detectar una mejora relativa del 5 % sobre `gp_topfreq` (potencia 80 %, α 5 %) hacen falta 884 clientes ≈ 0.6 ventanas de 30 días como esta.

Calibración de HGB: Brier 0.0442 · tasa base 0.0532

| Decil de p | p media | tasa observada | n |
|---|---|---|---|
| 1 | 0.0020 | 0.0032 | 40554 |
| 2 | 0.0038 | 0.0077 | 40553 |
| 3 | 0.0057 | 0.0105 | 40553 |
| 4 | 0.0083 | 0.0136 | 40553 |
| 5 | 0.0126 | 0.0181 | 40554 |
| 6 | 0.0192 | 0.0281 | 40553 |
| 7 | 0.0286 | 0.0358 | 40553 |
| 8 | 0.0432 | 0.0606 | 40553 |
| 9 | 0.0705 | 0.0997 | 40553 |
| 10 | 0.1858 | 0.2542 | 40554 |
