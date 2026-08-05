---
id: wiki-leverage-cannot-buy-the-floor
type: focal
status: active
updated: 2026-08-05
sources:
  - artifacts/freezes/m10_lineage_046_leverage_floor_frequency_development_contract.json
  - artifacts/results/m10_lineage_046_leverage_floor.json
  - artifacts/results/m10_lineage_046b_conformal_calibration.json
---

# Leverage Cannot Buy The Floor — Lineage-046

MISSION-10 §1.4 ordenó probar explícitamente si una oportunidad capaz de capturar ~2% del
subyacente puede generar ~10% sobre margen con 5× después de costes. **La respuesta medida es no**,
y la razón es una línea de álgebra que ahora está comprobada en vez de asumida.

## 1. La aritmética del floor

Con apalancamiento `L` y coste de ida y vuelta `c` sobre notional, un target de **+10% neto sobre
margen** exige un movimiento del subyacente de

> **m\*(L) = 0.10/L + c**

que tiende a **`c`**, no a cero, cuando `L` crece. A 42bp:

| L | m\*(L) | coste sobre margen | liquidación a |
| --- | --- | --- | --- |
| 3 | 3.75% | 1.26% | 32.8% adverso |
| 5 | **2.42%** | 2.10% | 19.5% adverso |
| 10 | 1.42% | 4.20% | 9.5% adverso |
| 20 | 0.92% | **8.40%** | **4.5% adverso** |

Un acierto de target devuelve **exactamente +10% neto sobre margen por construcción**, así que el
floor se cumple por definición y toda la pregunta es si la **probabilidad** y las **colas** hacen la
expectativa positiva.

## 2. C1 `PASS` — la premisa de frecuencia es real

Quitando el gate de magnitud y usando un target absoluto derivado del floor:

- **Z=4: 19,718 eventos = 14.1×** los 1,399 eventos con gate del padre → **`PASS`** (exigía 10×).
- Z=6: 8,284 eventos = 5.9× → `FAIL` en su propio umbral.

Así que sí: el floor **se alcanza con movimientos pequeños y frecuentes**, y eso multiplica por 14
el conteo de oportunidades, que era el cuello raíz de todo este proyecto.

## 3. C2 `FAIL` — en las 32 celdas, y de forma sistemática

Expectativa neta **sobre margen**, negativa en todas:

| L | E[neto/margen] |
| --- | --- |
| 3 | −0.93% a −1.52% |
| 5 | −2.75% a −3.47% |
| 10 | −5.62% a −6.82% |
| 20 | −11.86% a **−14.46%** |

**BH-FDR sobre 32 celdas: 0 supervivientes.**

### 3.1 La aritmética que lo decide

| celda | media bruta por evento | coste | neto/margen |
| --- | --- | --- | --- |
| Z6 L3 S1 H32 | **+13.2 bp** | 44.3 bp | −0.93% |
| Z6 L5 S1 H8 | −22.7 bp | 44.3 bp | −3.35% |
| Z6 L10 S1 H8 | −20.8 bp | 44.3 bp | −6.51% |
| Z6 L20 S1 H8 | −27.6 bp | 44.3 bp | −14.37% |

El retorno bruto medio por evento es **+13.2bp en el mejor caso** contra un coste de **44.3bp**.

> **La ley:** el apalancamiento multiplica `(bruto medio − coste)`. Si el bruto medio por evento es
> menor que el coste, **ningún** apalancamiento ayuda: multiplica la pérdida, linealmente en `L`.

Eso es lo que muestra la columna: la pérdida escala casi exactamente con `L`. **El apalancamiento
no compra el floor; amplifica el signo que ya existe.** MISSION-10 §1.3 lo prohibía como conducta;
esto lo mide como imposibilidad.

## 4. La trampa: un edge de probabilidad grande, real y económicamente irrelevante

Contra el null de primer paso gaussiano (Monte-Carlo, 20,000 trayectorias, volatilidad
pre-evento del propio símbolo):

| celda | P(target) observada | P(target) null | edge |
| --- | --- | --- | --- |
| Z6 L5 S1 H8 | **0.279** | 0.074 | **+0.205** |
| Z6 L10 S1 H8 | 0.380 | 0.206 | +0.174 |
| Z6 L3 S1 H32 | 0.304 | 0.149 | +0.154 |

Un edge de **+20.5 puntos porcentuales**, un **3.8×** sobre el null — verificado contra un null
propio y correctamente especificado — **y pierde dinero en todas**.

**Esta disociación es el hallazgo más peligroso de la ronda.** Un informe que citara sólo el edge
de probabilidad describiría un mecanismo excelente. La expectativa neta dice lo contrario. La
probabilidad de alcanzar un target no es la economía de alcanzarlo.

## 5. Tercera instancia de la misma familia de error

Los mismos eventos, la misma ventana:

- L042, target = 1.0× la dislocación (≈8%), mayoría timeouts → **bruto medio +0.85%**
- L046, target = 2.42% con stop simétrico → **bruto medio −0.23%**

**Un stop simétrico y estrecho destruye un mecanismo de cola gruesa**, porque trunca la cola
derecha que lo sostenía. Es la **tercera** vez que este proyecto encuentra la misma clase de
error:

1. **D-039** — la paridad de riesgo invirtió el alpha (tamaño inverso a la magnitud).
2. **L042** — sin gate de magnitud, cuatro quintiles perdedores pagaban por el que ganaba.
3. **L046** — un stop calibrado a un target externo trunca la distribución que generaba el edge.

La regla general: **un control de riesgo calibrado a un objetivo externo, y no a la forma del pago
del mecanismo, destruye el mecanismo.**

## 6. Lo que sí se midió y retira un riesgo declarado

**Pérdida más allá del stop, MEDIDA en vez de simulada.** El contrato proponía simularla con
saltos de Merton; las barras de 15m permiten **medirla** —si la barra que rompe el stop abrió ya por
debajo, el fill es esa apertura—. Resultado: **máximo 0.21 a 5.21 bp**, media ~0.0005 bp. A
distancias de stop de 0.46% a 3.75%, **las barras de 15 minutos prácticamente nunca saltan por
encima del stop**. Eso **retira parcialmente** un riesgo que este proyecto llevaba declarado como
no medido — a esta resolución y a estas distancias, no en tiempo de tick ni con stops más estrechos.

**Liquidación:** a L=20 la tasa por operación es **2.6% a 4.1%**, por encima del umbral declarado
C6 de 1%. Aun si la economía hubiese funcionado, L=20 falla por riesgo.

## 7. El sub-test H2 de F3: el diagnóstico acertó, y no bastó

Cambio único: el mapa de recalibración se ajusta sobre residuos **out-of-sample previos** con
embargo, en vez del último 30% de la ventana de entrenamiento. Juzgado sobre un **bloque temporal
final retenido** que no participó en ningún ajuste — una prueba **más dura** que la que F3 falló.

- **Infraconfianza del bin superior: 2.78× (L045) → 1.72×.** El diagnóstico era correcto: la
  calibración adyacente al entrenamiento **sí** comprimía el extremo alto.
- **P1 `FAIL`** (Brier 0.1977 contra base 0.1919), **P2 `FAIL`** (ECE 0.0918), **P3 `PASS`**
  (lift de deciles +0.1698, p=0.0005).
- Y el problema más profundo en esta etiqueta es la **discriminación**: AUC 0.5698, contra 0.8677
  en la cascada con gate de L045. La calibración no arregla una discriminación débil.

**F3 sigue CERRADA.** El contrato declaró que un fallo aquí cierra el asunto y que **no habrá un
cuarto intento** salvo instrucción humana explícita que nombre otra clase de estimador. Se cumple.

## 8. Veredicto y consecuencia

`LEVERAGE_CANNOT_BUY_THE_FLOOR`. La premisa de **frecuencia es real** (14.1×); la premisa de
**apalancamiento es falsa** y ahora está cuantificada. La ruta de «usar apalancamiento para
alcanzar un objetivo económico» queda **permanentemente cerrada** con una razón de una línea.

Lo que queda vivo: el conteo de oportunidades **sí** puede multiplicarse por 14 sin tocar
apalancamiento. Lo que hace falta es un mecanismo cuyo **bruto medio por evento supere 44bp**, no
un multiplicador sobre uno que no lo hace. Ver [[External Quant Sources]], D-047 y D-048.
