# Plan de producción (§8.3)

## Qué corre y cada cuánto

| Proceso | Frecuencia | Detalle |
|---|---|---|
| Captura de facturas + OCR | Diaria, en batch | El parser de ítems de la Etapa 1. El chequeo de suma (Σ ítems = subtotal) es el control de calidad sin etiquetas |
| `dbt build` | Diaria | Incremental con `merge` sobre `line_id` y marca de agua por fecha de carga. Si falla un test, no se publica nada |
| `dbt snapshot` | Diaria | Historia de la descripción y del precio de referencia de cada producto |
| Reentrenamiento | Mensual, igual que el protocolo de la Etapa 3 | El modelo nuevo reemplaza al vigente solo si le gana offline con IC del 95 % que excluye el 0 |
| Scoring | Diario | `ml_score_set` (mismo macro `pit_join` que el entrenamiento) → tabla de recomendaciones por usuario que lee la app |
| Holdout | Permanente, 10 % de los usuarios | No reciben recomendaciones personalizadas. Con el log de impresiones, permite estimar `p₀` y pasar a la v2 del objetivo, `(p₁ − p₀)·m` |

## Qué se monitorea

- **Datos:**
  - frescura y volumen (`dbt source freshness`);
  - fallas de contrato del feature store;
  - tasa del chequeo de suma del OCR (en la referencia se cumple en 188 de 194 recibos);
  - drift de las features (PSI).
- **Modelo:** recall de candidatos, cobertura y Gini del catálogo recomendado, y calibración de `p` (Brier y tabla de confiabilidad).
- **Negocio:** margen incremental contra el holdout.
- **Guardarraíles:** mora a 7, 14 y 28 días (los umbrales de la mecánica de niveles) y utilización del cupo.

## Riesgos concretos

1. **Sesgo de selección de la captura.** Solo fotografía el ticket quien quiere el beneficio, así que el historial representa a esos usuarios y a esos aliados, no a todo el volumen QR.
2. **Identidad de producto entre aliados.** No hay un SKU común: el mismo producto tiene nombres distintos en 40.000 comercios. Hace falta resolución de entidades. Es la misma regla de la dimensión de producto de la Etapa 2, en un caso mucho más difícil.
3. **Transferencia del OCR.** El componente se calibró con recibos indonesios en rupias; los recibos venezolanos están en español y en Bs o USD, con otros separadores y formatos.
4. **Registros tardíos.** Las features son de tiempo de evento y no bitemporales: si un ticket llega tarde, al reconstruir cambian valores pasados. Para producción: guardar también la fecha de carga y reconstruir "lo que se sabía el día T".
5. **Ciclos de retroalimentación.** El modelo se entrena con compras que él mismo indujo, lo que refuerza el sesgo de popularidad. El holdout lo mitiga.
6. **Arranque en frío.** Usuarios y aliados nuevos no tienen historia. En la Etapa 3, los compradores nuevos reciben popularidad (P@10 ≈ 0,07–0,08).
7. **Escala.** Con 10 millones de usuarios hay que generar candidatos antes de puntuar. El join point-in-time ya trabaja al grano entidad × corte, con índices.
8. **Falta la PD.** La v1 ordena por `p·τ·P` sin restar la pérdida esperada hasta que exista un modelo de PD por compra (monto, plazo, Más Cuotas).
