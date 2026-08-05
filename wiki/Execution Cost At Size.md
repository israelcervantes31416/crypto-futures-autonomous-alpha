---
id: execution-cost-at-size
type: focal
status: active
updated: 2026-08-05
sources:
  - artifacts/freezes/m09_execution_impact_at_size_contract.json
  - artifacts/results/m09_execution_impact_at_size.json
  - artifacts/results/m09_impact_stress_reach.json
  - artifacts/results/m09_impact_artifacts_and_capacity.json
---

# Coste de ejecución al tamaño real

Página semántica de [[Decisions]] D-054 y D-055. El estado vigente vive en [[PROJECT_STATE]].
Contexto de mecanismo en [[Cascade Exhaustion]] y de coste heredado en [[Capacity and Execution]].

## 1. Qué era realmente el 42bp

Todo veredicto de la familia de cascadas se midió contra un round trip construido así:

```
2 × (6.0bp fee + 3 × 2.0bp half-spread + 3 × 3.0bp slippage) = 42bp
```

La herramienta que lo produjo —`claude_l041_event_conditional_spread.py`— registra dos cosas en su
propio artefacto. El half-spread está **medido**: 0.019bp en BTCUSDT, 0.238 en SOLUSDT, 0.302 en
WAVESUSDT, 0.498 en KAVAUSDT, 1.564 en FTMUSDT, 4.279 en TRBUSDT. Y el término de slippage es un
**`DECLARED_FALLBACK`** explícito que hacía de sustituto de una sola cantidad no medida: *el impacto
de una orden taker recorriendo un libro que una cascada está consumiendo*.

Es decir, **~30 de los 42bp eran un placeholder honesto**, declarado como tal. Y por D-047 el coste
es el término dominante de todo veredicto: el apalancamiento multiplica `(bruto − coste)`.

## 2. Cómo se mide el impacto sin asumirlo

`bookDepth` publica el **notional acumulado en reposo** dentro de ±1%, 2%, 3%, 4% y 5% del mid. Para
una orden de Q USDT eso responde directamente hasta dónde llega. Con bandas `b = 1..5`, notional
acumulado `N_b` y notional incremental `ΔN_b = N_b − N_(b−1)` ocupando los offsets
`[(b−1)%, b%]`, la orden consume bandas en orden y se calculan dos regímenes:

- **`uniform`** — notional repartido uniformemente en precio dentro de cada banda; VWAP del fill.
- **`marginal`** — la orden **entera** se cobra al offset más profundo alcanzado.

**Los dos son cota superior**, y esa es la razón de usarlos: `bookDepth` **no ve dentro del 1%**, y
los libros reales son más densos en el touch, así que repartir la liquidez uniformemente hasta el 1%
**encarece** una orden pequeña. El estadístico de decisión, declarado en el contrato antes del primer
número, es el **`marginal`** en el **p99 del decil tensionado** (el decil superior de movimiento
absoluto del mid implícito). Pesimista en los dos ejes.

Datos: 12 símbolos, 2023-06-01..14, 39,169 snapshots por símbolo, 168 ficheros con checksum
verificado, públicos y read-only, ya en disco. Sin red, sin credenciales, sin cuenta, sin órdenes.

## 3. El resultado, y el suelo que es casi todo fees

Round trip a **$500** —la cuenta Demo real de $4,996.30 al 10% de fracción de riesgo, 1×—, peores 10
nombres operables (excluyendo FTMUSDT y TRBUSDT, que `PROJECT_STATE` ya excluye del libro forward):

| Condicionamiento | bp |
| --- | --- |
| p99 del decil tensionado — **estadístico declarado** | **15.6** |
| p99 del 1% de libros más delgados | **25.6** |
| peor snapshot único, tras cribado por lado | **37.0** |
| constante heredada | 42.0 |

El suelo es **13.0bp y es casi todo fees**: `2 × 5.5 + 2 × 1.0`. A $500 el impacto sobre BTCUSDT y
ETHUSDT es **0.0bp** — la orden es un error de redondeo contra un libro de $212M y $106M en la banda
1. Se arrastra hacia delante **26bp**, el conservador, no el declarado. Y merece decirse: **42bp
supera incluso al peor snapshot único observado** en cualquier nombre operable.

## 4. Los libros no se evaporan, y eso refuta el multiplicador ×3

La elasticidad de la profundidad de banda 1 al movimiento absoluto, dentro de símbolo, es **−0.02 a
−0.07** con t entre **−35 y −95**. Traducido: en el decil superior de movimientos la profundidad es
el **80–94%** de lo normal, y el 1% de libros más delgados conserva el **32–67%** de la mediana. Los
libros **se adelgazan modestamente y no desaparecen**. Ninguna observación de esta ventana sostiene
triplicar half-spread y slippage a la vez.

## 5. Y no rescata la familia de cascadas

El bruto medio por evento de la familia es **+13.2bp**. Contra 15.6bp está en negativo; contra los
26bp que se arrastran, muy en negativo. **Sigue siendo una pérdida**, ahora de −2.4bp en vez de
−29bp. **Ningún veredicto se recalcula:** L042, L045 y L046 quedan como están, y F3 sigue cerrada por
gate humano. Lo que cambia es **el listón para mecanismos futuros: de 44bp a 26bp conservador**, así
que §12.1 pedía un umbral 1.7–2.7× demasiado alto.

## 6. La capacidad es el muro, y va en la dirección contraria a la intuición

El coste no es constante, es **función del tamaño contra la profundidad**. Dentro de la banda 1:

```
round_trip_bp ≈ 13.0 + 100 × Q/N_ask + 100 × Q/N_bid
```

Notional máximo cuyo round trip cabe bajo **26bp**, evaluado en el 1% de libros más delgados:

| Símbolo | ≤26bp | Símbolo | ≤26bp |
| --- | --- | --- | --- |
| BTCUSDT | $3,391,803 | ADAUSDT | $7,762 |
| ETHUSDT | $1,058,797 | LINKUSDT | $7,762 |
| XRPUSDT | $28,300 | KAVAUSDT | $1,871 |
| DOGEUSDT | $11,442 | WAVESUSDT | $861 |
| SOLUSDT | $7,762 | SNXUSDT | $756 |

A **$500 por operación la capacidad no muerde en 8 de 10 nombres**. A $100,000 de cuenta con la misma
fracción son **$10,000** por operación, y bajo 26bp sólo lo soportan **BTCUSDT, ETHUSDT, XRPUSDT y
DOGEUSDT**. **La cuenta ×20 divide el universo operable por 2.5**, y justo sobre los nombres delgados
donde la familia de cascadas encuentra dislocaciones. `PROJECT_STATE` §1 nombraba «tamaño de cuenta»
como cuello de botella **asumiendo que más capital ayuda**; para cualquier mecanismo apoyado en
nombres delgados, más capital **encarece**.

## 7. Dos correcciones propias, registradas y no editadas

**El primer cribado de artefactos sumaba los dos lados del libro.** Un snapshot medio escrito podía
esconderse detrás del lado sano, y así ETHUSDT llegó a marcar **113bp** de round trip sobre un libro
de $106M. Un taker cruza **un** lado, así que el cribado debe ser **por lado**. Cribado bien,
ETHUSDT son **13.0bp** y el culpable era **1 snapshot de 39,169**. Fijado en un test de regresión.

**Los máximos de movimiento que leí primero como 7.4% eran aritmética sobre huecos** de la serie de
snapshots. Conservando sólo snapshots contiguos —hueco ≤ 5 min— el mayor movimiento real es
**3.776%**, o **0.472× la escala de evento** de 8%. La primera lectura habría afirmado una cobertura
que los datos no tienen.

## 8. Qué no puede afirmar esta medición

- **Banda de liquidez.** Los 12 símbolos son mayormente majors; el más delgado medido tiene una banda
  1 de ~$690k. El número revisado vale **para esa banda**, y para nombres más delgados la constante
  **no se baja** sin sus propios datos de profundidad. El universo de cascadas tiene 206 nombres.
- **Alcance del condicionamiento: 0.472× la escala de evento.** No hay en esta ventana un movimiento
  contiguo del 8%. La extrapolación de la elasticidad a 8% dice que el coste apenas sube y
  **precisamente por ser extrapolación no se usa como número de decisión** — la misma disciplina con
  la que L041 rehusó usar su ajuste extrapolado de spread.
- **Snapshots, no fills.** Cadencia ~43s. Sin reposición, sin posición en cola, sin cancelaciones
  compitiendo contra la orden, sin fills parciales, sin selección adversa.
- **Un mes tranquilo.** Junio 2023. Un régimen violento —marzo 2020, mayo 2021, noviembre 2022—
  podría dar otra elasticidad.
- **Mide el coste de cruzar.** No dice **nada** sobre si algún mecanismo tiene bruto.

## 9. Reproducir

```bash
python tools/claude_m09_execution_impact_at_size.py
```

```bash
python tools/claude_m09_impact_stress_reach.py
```

```bash
python tools/claude_m09_impact_artifacts_and_capacity.py
```
