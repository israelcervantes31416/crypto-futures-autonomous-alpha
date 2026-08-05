---
id: wiki-calibrated-event-probability
type: focal
status: active
updated: 2026-08-04
sources:
  - artifacts/freezes/m09_lineage_043_calibrated_target_probability_development_contract.json
  - artifacts/results/m09_lineage_043_calibrated_target_probability.json
  - artifacts/results/m09_economic_floor_audit.json
---

# Calibrated Event Probability — F3 del floor, y el estimador que estaba mal

La cláusula **F3** del floor económico vinculante (D-043) exige una **probabilidad calibrada** de
alcanzar el target antes del stop. Es un **gate duro sobre todo el motor oportunista**: sin ella no
se promueve nada agresivo, por buena que sea la economía. Esta página registra si tal probabilidad
**puede** existir sobre el mecanismo de [[Cascade Exhaustion]].

## 1. Por qué el intento anterior no contaba

Lineage-041 ajustó una logística L2 y un ridge L2 walk-forward sobre 19 features y obtuvo **AUC
0.528** con un Brier **peor** que la tasa base. Cerré la línea con «el modelo no aporta nada». El
floor obliga a la pregunta mejor: ¿el modelo era inútil, o el **estimador** era inadecuado para el
objetivo?

Tres defectos, y ninguno era la pregunta:

- **objeto equivocado** — mínimos cuadrados sobre un retorno bruto cuyo máximo es **+105%** está
  dominado por un puñado de extremos. Lo que F3 pregunta es un evento **binario** de primer paso.
- **objetivo equivocado** — una logística cruda optimiza **discriminación**; F3 pide
  **calibración**. Un modelo con buen AUC y calibración inútil no la satisface, ni al revés.
- **demasiados grados de libertad** — 19 features sobre ~100 positivos es ajustar ruido.

## 2. El diseño de Lineage-043, declarado antes de calcular

- **Objetivo binario** de primer paso, para la geometría de barreras de la propia oportunidad.
- **Seis** features, dimensionales por construcción y no buscadas: `abs_jump_z`, `ofi_event`,
  `volume_shock`, `close_loc`, `breadth_extreme`, `rv_expansion`.
- **Dos etapas.** Una logística L2 produce un score; después un mapa de recalibración **monótono**
  por bins convierte el score en probabilidad. El mapa se ajusta sobre el **último 30%** de cada
  ventana de entrenamiento y **nunca** sobre la porción que vio la logística — recalibrar un modelo
  con sus propios datos de ajuste sólo reetiqueta su sobreconfianza.
- Entrenamiento sobre **todos** los eventos CRASH, evaluación **separada** sobre el subconjunto con
  gate, porque ése es el único que el floor gobierna.

## 3. El resultado

| Criterio | Veredicto | Medida sobre el subconjunto con gate |
| --- | --- | --- |
| P1 calibración bate la tasa base | `PASS` | Brier **0.08094** contra base **0.08804** |
| P2 ECE ≤ 0.05 y tabla monótona | **`FAIL`** | ECE **0.0622**; la tabla **sí** es monótona |
| P3 lift de deciles, p < 0.05 | `PASS` | decil superior **31.25%** contra inferior **0.00%**, p = **0.0165** |

**F3 no se cumple, y falla por 0.012 de ECE.**

**La clausura predeclarada NO se dispara.** El contrato la ató a que fallara **P1**, y P1 pasó. Lo
medido **no** es que esta familia nunca pueda cumplir F3, sino que la **tolerancia** de calibración
no se alcanza con esta muestra. La distinción importa: una cosa cierra la línea y la otra no.

**Nada se retoca para pasar.** El contrato declaró un estimador, seis features y un número de bins.
Cambiar cualquiera ahora, habiendo visto que el ECE se quedó a 0.012, es exactamente el retuning que
la predeclaración existe para impedir. Cualquier intento adicional exige **contrato nuevo**.

## 4. Retractación parcial de Lineage-041

L041 cerró el modelado con «el modelo no aporta nada». **La decisión era correcta y el razonamiento
estaba mal.** Con objetivo binario, seis features y recalibración retenida:

| | AUC |
| --- | --- |
| L041, objetivo continuo, 19 features | 0.528 |
| L043, todos los eventos | **0.648** |
| L043, subconjunto con gate | **0.886** |

**El estimador era el problema, no la pregunta.**

Dicho con la fragilidad que corresponde: ese **0.886 descansa sobre 12 positivos** y no soporta
ningún peso. Lo medido es la **dirección**, no la magnitud. Y la calibración sigue siendo el punto
débil — sobre todos los eventos el bin superior predice **0.126** contra **0.046** observado,
sobreconfianza clara en la cola, y el Brier del set completo **no** bate la tasa base (0.03024
contra 0.02853).

## 5. Dos correcciones propias

**Cifra del contrato, mal.** Declaré «~14% de aciertos, ~350 positivos». Medido: tasa base **3.84%**,
**97** positivos en total, **41** dentro del set con gate y sólo **12** dentro del set con gate y
puntuado. El 14% era la tasa sobre las **84 operaciones tomadas** del padre —después del gate y de
los caps de portafolio— y usarlo como tasa base de muestra completa fue error mío. La corrección hace
el test **más duro** que el que diseñé, no más fácil.

**Predicción, fallada en una dirección informativa.** Predije que la calibración se vería bien en el
set completo y se rompería en el subconjunto con gate. Ocurrió **lo contrario**. Acerté que P2
fallaría, por la razón equivocada.

## 6. El cuello de botella medido, y qué desbloquea

No es la elección de estimador: es el **número de positivos**. Con 97 en total y 12 puntuados dentro
del gate, ninguna elección de estimador cierra un hueco de 0.012 de ECE de forma creíble.

Eso apunta a dos vías reversibles y sin gate humano, y **no** a más modelos sobre los mismos 2,525
eventos:

1. **Nombres delgados fuera del panel de 40**, donde las cascadas son mayores y más frecuentes. Sube
   eventos y positivos a la vez. `usdm_daily_full_universe_396` ya existe a diario; haría falta
   adquirir 15m para un subconjunto. Datos públicos, read-only.
2. **Acumulación prospectiva**, que además aporta eventos genuinamente fuera de muestra.

Mientras F3 no se cumpla, la familia de cascadas sigue bloqueada bajo el floor por **tres** razones
independientes: la cláusula (h) de multiple testing, la decadencia monótona de D-042, y F3. Ver
[[Cascade Exhaustion]], [[Open Questions]] y D-044.
