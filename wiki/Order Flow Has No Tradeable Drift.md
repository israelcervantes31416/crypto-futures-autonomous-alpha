---
id: order-flow-has-no-tradeable-drift
type: focal
status: active
updated: 2026-08-06
sources:
  - artifacts/freezes/g001_absorption_impact_contract.json
  - artifacts/results/g001_absorption_screen.json
---

# El flujo agresivo no deja deriva operable a 15 minutos

Primera lineage greenfield de MISSION-12, **cerrada `NO_PASS`**. Decisión durable en
[[Decisions]] D-058. Coste en [[Execution Cost At Size]].

## 1. Qué se probó y por qué era nuevo

El panel de 15m ya en disco trae `taker_buy_quote`, y un grep de todas las herramientas mostró
que el flujo **sólo se había usado colapsado a un agregado diario**
(`claude_intraday_features.py:124`). El flujo con resolución de barra, **emparejado con el
movimiento que produjo**, nunca había sido señal aquí. Es información nueva, no una
recombinación de la usada.

Idea económica: en perpetuos el precio se mueve porque los takers cruzan. El par (flujo
agresivo firmado, movimiento realizado) separa dos estados que una señal sólo-precio no
distingue. Agresión con movimiento grande es **demanda de liquidez contra un libro delgado**.
Agresión con movimiento casi nulo es **absorción**: alguien grande se está llenando pasivamente
sin conceder precio, así que hay tamaño al otro lado y no ha terminado.

Rejilla de terciles congelada de antemano, cuatro celdas con **lado declarado** antes del primer
número, cuatro horizontes de 15m a 24h, entrada obligatoria en el **open de t+1**.

## 2. Resultado: `C1` y `C4` a la vez

Muestra enorme —**~2 millones de operaciones por celda** sobre **1,792 días**— así que esto es un
veredicto de **magnitud**, no de potencia.

| Celda | h=1 | h=4 | h=16 | h=96 |
| --- | --- | --- | --- | --- |
| ABSORPTION | +0.23 | +0.12 | −1.24 | −5.59 |
| VACUUM | −1.11 | −2.09 | −2.06 | −0.37 |
| MOVE_WITHOUT_FLOW | −0.45 | +0.70 | **+1.54** | −0.30 |

Bruto en bp por operación. **El mejor de los 12 estadísticos declarados es +1.54bp** contra un
coste de **42bp**: falta por **40.5bp**, y su IC bootstrap del 95% **incluye el cero**
([−0.42, +3.69]). Ninguna celda pasa P1 a ningún horizonte → **`C1`**.

**Y `C4` también dispara: `OFI_SHUFFLED` reproduce el resultado.** Permutando el flujo entre
símbolos dentro del mismo timestamp —lo que destruye el emparejamiento flujo-movimiento y
conserva volatilidad y estructura temporal— la parte **atribuible al flujo** queda entre
**−1.31bp y +1.92bp**. En la celda «mejor» son **+0.44bp**. Lo poco que había era **estructura de
volatilidad, no flujo**.

## 3. Lo que sí queda como conocimiento

**`VACUUM` es consistentemente negativa** —−1.11, −2.09, −2.06 a h=1/4/16, con tasa de acierto
0.450–0.479— y **estable en ambas mitades** (−1.05→−1.14, −3.49→−1.47, −3.49→−1.43). Ir **con** el
agresor hacia un libro delgado **pierde**. Eso es reversión de corto plazo tras la agresión: es
real, tiene el signo correcto y mide unos **2bp**.

Ese signo importa para lo que viene: **la reversión tras agresión es exactamente el retorno que
cobra quien PROVEE liquidez**, no quien la consume. El mecanismo está diciendo que hay que ser
maker, y todo lo medido hasta ahora asume cruzar la horquilla en **las dos** patas.

## 4. Corrección a mi propio diseño de controles

**`SIGN_FLIPPED` no es un control informativo para esta clase de estadístico.** Para una media de
retorno por operación, invertir el lado **niega la media por construcción**: no puede fallar
nunca. Comprueba consistencia de código, no realidad de la señal. El contrato lo listó como si
fuera un control real y no lo es aquí. Sería informativo con salidas o stops asimétricos, donde
invertir el lado no es una simetría exacta. Queda registrado, no borrado.

`OFI_SHUFFLED` sí fue el control decisivo, y fue el que cerró la línea.

## 5. Límites declarados

- **TRAIN consumido.** Este screen podía refutar y no promover; refutó.
- **El movimiento de barra es `log(close/open)`**, el neto. Una barra con |ofi| alto y movimiento
  neto nulo puede ser absorción **o** un ida y vuelta intrabarra. Separarlas exige el rango
  high-low y es una hipótesis distinta, con contrato propio.
- A h=96 las posiciones **se solapan** 96 veces por símbolo; la media por operación es un
  estadístico por oportunidad, **no** un retorno de cartera. El bootstrap agrupa por día, así que
  el solapamiento entre días queda subcontado a ese horizonte.
- Sin stop ni target: MISSION-12 §6.7 prohíbe imponerlos antes de conocer la forma del payoff.

## 6. Reproducir

```bash
python tools/claude_g001_absorption_screen.py
```
