---
id: wiki-lineages
type: hub
status: active
updated: 2026-08-03
sources:
  - PROJECT_STATE.md
  - artifacts/results
---

# Lineages

Mapa de hipótesis, cierres y motivos. La columna «Estado durable» registra el **veredicto de
la lineage**, que es permanente. **Qué rol operativo tiene hoy cada libro superviviente lo
declara [[PROJECT_STATE]] §5 y §6, no esta tabla** — los roles cambian, los veredictos no.

| Lineage | Mecanismo | Estado durable | Motivo principal |
|---|---|---|---|
| [[Lineage 002 - Idio Trend]] | trend idiosincrático | cerrada `NO_PASS` | expectativa neta negativa en B10 |
| [[Lineage 003 - Cross Venue Funding]] | funding entre venues | cerrada | concentración y costes adversos |
| [[Lineage 004 - Funding Persistence]] | timing de funding | cerrada | placebo temporal explicó 89.1% |
| [[Lineage 005 - Linear Carry]] | spot long / linear perp short | cerrada | margen no operable |
| [[Lineage 006 - Inverse Carry]] | coin collateral / inverse short | cerrada `NO_PASS` | floor de años positivos |
| [[Lineage 007 - Funding Hysteresis]] | inverse carry condicionado | cerrada `NO_PASS` | selección falló actividad/consistencia/concentración |
| [[Lineage 008 - Diversified Trend]] | trend temporal diversificado | cerrada `NO_PASS` | primera mitad negativa y DD 52.77% |
| [[Lineage 009 - OI Liquidation Reversal]] | reversión tras caída de OI | cerrada `NO_PASS` | reversión y continuación negativas |
| 015–017 | carry parcial, relative trend, basis factor | cerradas `NO_PASS` | calidad/costes/capacidad |
| 018–020 | broad momentum y ejecución | cerradas por floors | capacidad y luego PF/DD |
| [[Lineage 021 - Volatility Managed Momentum]] | momentum cross-sectional + risk-off causal | DEVELOPMENT `PASS` reproducida; gate humano | SELECTION 2026H1 no adquirida |
| [[Lineage 022 - Maximum Breadth Momentum]] | mismo momentum con `legs_per_side` eliminado | cerrada `NO_PASS` | breadth mejoró riesgo y capacidad pero no la dependencia de 2023 |
| [[Lineage 023 - Multi Mechanism Book]] | mezcla equirriesgo de cuatro mecanismos | cerrada `NO_PASS` | error de especificación: 1/vol dio 50.7% del riesgo al único leg perdedor |
| [[Lineage 024 - Horizon Ridge]] | mismo sistema con lookback 14 y hold 5 | DEVELOPMENT `PASS` 20/20 | mejora modesta, no material: empata en Sharpe walk-forward |
| [[Lineage 025 - Conviction Sizing]] | overlay binario sustituido por score continuo | cerrada `NO_PASS` | apalancó donde la varianza también sube; perdió a exposición y riesgo igualados |
| [[Lineage 026 - Idiosyncratic Gate]] | L024 en flat donde el edge ajustado por riesgo es 0.002 | DEVELOPMENT `PASS` 20/20 | Sharpe 1.222, 7.08% a riesgo igualado |
| [[Lineage 027 - State Hold Fast Arm]] | hold dependiente del estado, brazo alto = 1 | cerrada `NO_PASS` | Sharpe 1.430 a $100k pero **perdio dinero a $1m adverse**; la rotacion diaria a escala, como advirtio su contrato |
| [[Lineage 028 - State Dependent Hold]] | hold por estado 3/10/flat | DEVELOPMENT `PASS` 20/20; **mejor libro medido, no live-eligible** (281 dias de warmup) | **Sharpe 1.532**, **9.24% a riesgo igualado** (+30.5% sobre L026, +80% sobre L021); mejora escala y concentracion temporal |
| [[Lineage 029 - Dispersion Conditional Overlay]] | el overlay de volatilidad condicionado a dispersion | cerrada `NO_PASS` | **S1 mejoro la metrica primaria** (10.25% contra 9.24% a riesgo igualado, 2023 de 44.8% a 27.5%, $1m adverse de 5.24%/10.94% a 7.13%/8.35%) pero su Sharpe walk-forward temprano cayo 1.414->1.103 y la mejora parcial estaba predeclarada como fallo. **S2 cierra una pregunta abierta: el overlay es load-bearing** — borrarlo deja ningun gross dentro del presupuesto de DD. El placebo S3 pierde, asi que el mecanismo es real |
| [[Intraday Panel and Expectancy|Lineage 030 - Conditional Expectancy]] | modelo ajustado de expectativa sobre 27 features intradia, sizing por magnitud y confianza | cerrada `NO_PASS` (5/5 libros) | **Como senal gana** (IC +0.0291 t=2.14 contra +0.0178 del momentum) y **como libro pierde** (1.79%-6.80% contra 9.64%). Maximizar IC transversal es el objetivo equivocado para un libro concentrado en colas. Cargaba iliquidez (`TURNOVER_LOG` -0.068) que el modelo de costes destruye correctamente |
| [[Intraday Panel and Expectancy|Lineage 031 - Time of Day and Frequency]] | mueve solo la ventana de ejecucion; cero parametros de estrategia | cerrada `NO_PASS`, con dos hallazgos durables | **00:30 UTC es la mejor de cinco** (8.55% contra 7.31% a las 16:30) y el alpha decae **-0.0703 pp/hora, R2 0.894**. **Frecuencia refutada**: correlacion de PnL diario entre ventanas 0.968-0.995, cero de diez pares bajo 0.6 -- dos horarios son la misma apuesta dos veces |
| [[BTC Execution Universe|Lineage 032 - BTC Directional]] | universo de ejecucion = BTCUSDT, universo de informacion = panel de 40 como sensores; 59 features, seis horizontes, distribucion en vez de direccion | cerrada `NO_PASS` (3/3 variantes) | **Alpha indistinguible de un cruce de media movil de 100d, y ambos de cero** (t +0.80 contra +0.83). El lado corto empeora todo. **La magnitud no informa**: decil superior realiza menos que el inferior, asi que el sizing por magnitud y confianza no esta sustentado. Tres sensores nuevos adquiridos (OI, posicionamiento de top-traders, basis) y cinco coeficientes economicamente coherentes con acuerdo de signo 1.00 |
| [[Barrier Events and Regime Diagnosis|Lineage 033 - Barrier Events]] | primer paso: probabilidad de tocar el objetivo antes que el stop, resuelta sobre la ruta intradia, con motor de stop y target | cerrada `NO_PASS` | **El modelo es anti-predictivo**: AUC 0.486, Brier 0.291 contra 0.249 de la tasa base, curva de fiabilidad invertida. Peor que buy-and-hold y que una media movil. **Mecanismo hallado**: barreras en unidades de sigma no truncan la cola en porcentaje, asi que el beneficio que probaba quedo disenado fuera del experimento. Ademas **retracta mi propia afirmacion** del colapso 2023-24 |
| [[Lineage 035 - Leg Concentration]] | L024 con `legs_per_side` 4->8 y el gross que permite, 0.30->0.50 | DEVELOPMENT `PASS` 20/20; **mejor libro live-eligible medido** (warmup 49 dias) | **7.49% a riesgo honesto contra 6.13% de L024, +22.1%**, con Sharpe 1.367 contra 1.222 y p95 DD **8.64% contra 8.89% — menos riesgo**. Bate al incumbente en **4/4 origenes** sobre tres lecturas, dos de ellas libres de escala, y el walk-forward mejora en **ambas** mitades. **Mi prediccion era al reves**, lo que es la mejor evidencia de que no esta dirigido. Corrige la afirmacion durable sobre colas: era sobre **ponderacion**, no sobre **conteo** |
| [[Universe Composition|Lineage 036 - Legs Generality]] | el efecto de legs aplicado a L026 y L028 | **real pero acotado** | Generaliza a L024 (+29.2%) y **L026 (+30.0%, 9.20% con Sharpe 1.451)**, ambos 4/4 origenes, y **se invierte en L028** donde 4 legs es lo mejor. L028 es el unico con hold dependiente del estado: ya diversifica en el TIEMPO y concentra donde la dispersion es alta |
| [[Universe Composition|Lineage 037 - Universe Scaling]] | panel extendido a 80 simbolos, N de 20 a 50 | cerrada `NO_PASS` | **Refutado**: cada celda muy por debajo del control (Sharpe 0.59-0.90 contra 1.279). El tamano es de segundo orden, **la composicion domina**. El ranking por volumen mete MATIC, SHIB, OP, APE, GALA: **volumen no es calidad** |
| [[Universe Composition|Lineage 038 - Universe by Rule]] | regla causal edad+liquidez contra el panel congelado | **riesgo material registrado** | **Ninguna regla lo reproduce**: la mejor llega al 78% del Sharpe del control. **La edad de listado SI importa** (Sharpe 0.706->0.998 con 200 dias). Contra-evidencia casi decisiva: el panel **operaba LUNAUSDT hasta 2022-05-31**, atravesando el colapso de Terra, asi que no fue elegido por rendimiento |
| [[Lineage 035 - Leg Concentration|Lineage 034 - Short Warmup Gate]] | gates binarios de regimen, umbrales absolutos, lookbacks <=28d | cerrada `NO_PASS` | Ninguno robusto (mejor 3/4 origenes) y **todos peores que sin gate**. Cuarta confirmacion de que el estado de dispersion necesita su representacion **percentil** y por tanto 281 dias |

Los mecanismos compartidos viven en [[Funding Carry]]. Los gates y splits viven
en [[Splits and Gates]]. La secuencia 015–021 y sus hashes está sintetizada en
[[artifacts/results/m03_lineages_015_021_checkpoint|checkpoint 015–021]].

La familia 018–022 arregló individualmente replicación de venue, economía en el
venue objetivo, capacidad, ejecución neteada, drawdown y breadth. La dependencia
de un solo año sobrevivió a todas, y sin 2023 esa familia rinde ~4% con Sharpe
bajo 0.9.

**Corrección posterior, conservada porque el error importa:** aquello se leyó como
«dependencia temporal de régimen». Una medición directa lo refutó — el spread top-4 menos
bottom-4 es positivo en los cinco años y **+212.4 bp excluyendo 2023**, así que la señal no
está concentrada en 2023; lo que concentraba el PnL era el **sizing** de notional constante
frente a volatilidad realizada variable. Eso era reparable sin tocar la señal, y las lineages
026–028 lo repararon: la cuota de 2023 cayó de 54% a 44.7%. Véase [[Mechanisms]].
