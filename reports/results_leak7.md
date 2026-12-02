# Resultados Etapa 3 (leak7)

K = 10, horizonte 30 días, bootstrap pareado por cliente (2000 remuestreos, semilla 42), IC 95 %.

## Corte 2011-09-01

Clientes evaluados: 1068 · compradores nuevos (aparte): 188 (P@10 con popularidad: 0.0846) · mejor línea base: `gp_topfreq` · recall de candidatos de HGB: 0.441 · iteraciones HGB: 87

| Enfoque | P@10 [IC 95 %] | Δ vs mejor base [IC 95 %] | R@10 | NDCG@10 | Hit@10 | Cobertura | Gini | % aciertos repetidos |
|---|---|---|---|---|---|---|---|---|
| popularity | 0.1024 [0.0932, 0.1117] | -0.1638 [-0.1769, -0.1513] | 0.0394 | 0.1080 | 0.4654 | 0.0021 | 0.998 | 75.8 |
| popularity_with_anonymous | 0.1038 [0.0949, 0.1128] | -0.1624 [-0.1757, -0.1496] | 0.0410 | 0.1084 | 0.4803 | 0.0021 | 0.998 | 73.1 |
| gp_topfreq | 0.2662 [0.2526, 0.2806] | +0.0000 [+0.0000, +0.0000] | 0.1680 | 0.3211 | 0.7959 | 0.3783 | 0.861 | 99.9 |
| item_knn | 0.1844 [0.1724, 0.1965] | -0.0818 [-0.0934, -0.0711] | 0.1106 | 0.2131 | 0.6732 | 0.1981 | 0.968 | 91.2 |
| hgb | 0.3828 [0.3635, 0.4031] | +0.1166 [+0.1037, +0.1307] | 0.2238 | 0.4591 | 0.8380 | 0.2483 | 0.926 | 96.3 |

MDE: para detectar una mejora relativa del 5 % sobre `gp_topfreq` (potencia 80 %, α 5 %) hacen falta 2289 clientes ≈ 2.1 ventanas de 30 días como esta.

Calibración de HGB: Brier 0.0246 · tasa base 0.0364

| Decil de p | p media | tasa observada | n |
|---|---|---|---|
| 1 | 0.0013 | 0.0015 | 38469 |
| 2 | 0.0025 | 0.0025 | 38469 |
| 3 | 0.0034 | 0.0040 | 38469 |
| 4 | 0.0045 | 0.0060 | 38469 |
| 5 | 0.0063 | 0.0092 | 38469 |
| 6 | 0.0089 | 0.0141 | 38468 |
| 7 | 0.0132 | 0.0214 | 38469 |
| 8 | 0.0211 | 0.0318 | 38469 |
| 9 | 0.0384 | 0.0550 | 38469 |
| 10 | 0.2080 | 0.2187 | 38469 |

## Corte 2011-10-01

Clientes evaluados: 1104 · compradores nuevos (aparte): 215 (P@10 con popularidad: 0.0716) · mejor línea base: `gp_topfreq` · recall de candidatos de HGB: 0.392 · iteraciones HGB: 94

| Enfoque | P@10 [IC 95 %] | Δ vs mejor base [IC 95 %] | R@10 | NDCG@10 | Hit@10 | Cobertura | Gini | % aciertos repetidos |
|---|---|---|---|---|---|---|---|---|
| popularity | 0.0987 [0.0912, 0.1064] | -0.1348 [-0.1466, -0.1226] | 0.0392 | 0.1071 | 0.5408 | 0.0021 | 0.998 | 64.4 |
| popularity_with_anonymous | 0.0936 [0.0859, 0.1012] | -0.1399 [-0.1518, -0.1275] | 0.0368 | 0.1032 | 0.5127 | 0.0021 | 0.998 | 63.7 |
| gp_topfreq | 0.2335 [0.2206, 0.2460] | +0.0000 [+0.0000, +0.0000] | 0.1368 | 0.2799 | 0.7518 | 0.3916 | 0.857 | 99.8 |
| item_knn | 0.1498 [0.1396, 0.1602] | -0.0837 [-0.0939, -0.0726] | 0.0826 | 0.1748 | 0.6051 | 0.1935 | 0.971 | 88.5 |
| hgb | 0.3645 [0.3455, 0.3824] | +0.1310 [+0.1167, +0.1454] | 0.1899 | 0.4262 | 0.8361 | 0.2466 | 0.925 | 93.4 |

MDE: para detectar una mejora relativa del 5 % sobre `gp_topfreq` (potencia 80 %, α 5 %) hacen falta 3268 clientes ≈ 3.0 ventanas de 30 días como esta.

Calibración de HGB: Brier 0.0238 · tasa base 0.0357

| Decil de p | p media | tasa observada | n |
|---|---|---|---|
| 1 | 0.0013 | 0.0012 | 39485 |
| 2 | 0.0029 | 0.0030 | 39484 |
| 3 | 0.0043 | 0.0045 | 39484 |
| 4 | 0.0062 | 0.0064 | 39484 |
| 5 | 0.0092 | 0.0087 | 39484 |
| 6 | 0.0139 | 0.0144 | 39484 |
| 7 | 0.0214 | 0.0198 | 39484 |
| 8 | 0.0335 | 0.0314 | 39484 |
| 9 | 0.0587 | 0.0526 | 39484 |
| 10 | 0.2495 | 0.2145 | 39485 |

## Corte 2011-11-01

Clientes evaluados: 1466 · compradores nuevos (aparte): 190 (P@10 con popularidad: 0.0779) · mejor línea base: `gp_topfreq` · recall de candidatos de HGB: 0.437 · iteraciones HGB: 93

| Enfoque | P@10 [IC 95 %] | Δ vs mejor base [IC 95 %] | R@10 | NDCG@10 | Hit@10 | Cobertura | Gini | % aciertos repetidos |
|---|---|---|---|---|---|---|---|---|
| popularity | 0.1150 [0.1080, 0.1221] | -0.1347 [-0.1464, -0.1233] | 0.0486 | 0.1286 | 0.5894 | 0.0021 | 0.998 | 63.2 |
| popularity_with_anonymous | 0.1113 [0.1044, 0.1181] | -0.1385 [-0.1500, -0.1275] | 0.0472 | 0.1247 | 0.5819 | 0.0021 | 0.998 | 63.8 |
| gp_topfreq | 0.2497 [0.2382, 0.2614] | +0.0000 [+0.0000, +0.0000] | 0.1499 | 0.2945 | 0.7926 | 0.4390 | 0.846 | 99.9 |
| item_knn | 0.1596 [0.1501, 0.1693] | -0.0901 [-0.0995, -0.0813] | 0.0942 | 0.1849 | 0.6330 | 0.2229 | 0.968 | 89.4 |
| hgb | 0.3881 [0.3723, 0.4038] | +0.1383 [+0.1265, +0.1508] | 0.2108 | 0.4569 | 0.8670 | 0.2921 | 0.914 | 92.8 |

MDE: para detectar una mejora relativa del 5 % sobre `gp_topfreq` (potencia 80 %, α 5 %) hacen falta 2872 clientes ≈ 2.0 ventanas de 30 días como esta.

Calibración de HGB: Brier 0.0361 · tasa base 0.0532

| Decil de p | p media | tasa observada | n |
|---|---|---|---|
| 1 | 0.0014 | 0.0026 | 40554 |
| 2 | 0.0027 | 0.0054 | 40553 |
| 3 | 0.0041 | 0.0077 | 40553 |
| 4 | 0.0062 | 0.0116 | 40553 |
| 5 | 0.0094 | 0.0154 | 40554 |
| 6 | 0.0145 | 0.0215 | 40553 |
| 7 | 0.0217 | 0.0322 | 40553 |
| 8 | 0.0329 | 0.0506 | 40553 |
| 9 | 0.0541 | 0.0805 | 40553 |
| 10 | 0.2396 | 0.3040 | 40554 |
