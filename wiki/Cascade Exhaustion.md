---
id: wiki-cascade-exhaustion
type: focal
status: active
updated: 2026-08-04
sources:
  - artifacts/freezes/m09_lineage_041_cascade_reversion_development_contract.json
  - artifacts/freezes/m09_lineage_042_magnitude_gated_cascade_development_contract.json
  - artifacts/results/m09_lineage_041_cascade_events.json
  - artifacts/results/m09_lineage_042_magnitude_gated_cascade.json
  - artifacts/freezes/m09_lineage_043_calibrated_target_probability_development_contract.json
  - artifacts/results/m09_lineage_043_calibrated_target_probability.json
  - artifacts/results/m09_economic_floor_audit.json
---

# Cascade Exhaustion — el primer mecanismo no diario del proyecto

**Primer mecanismo del proyecto que no decide una vez al día y no es transversal.** Decide sobre un
**evento**, por símbolo, a 15 minutos, y pregunta por primer paso en vez de por retorno medio.
Lineages 001–040 decidían todas en la rejilla de 00:30 UTC. Ver [[Mechanisms]] y [[Lineages]].

## 1. El mecanismo, dicho para poder matarlo

Los perpetuos se liquidan con un motor de riesgo del exchange que envía **órdenes de mercado
insensibles al precio**. Cuando un lado apalancado y aglomerado es expulsado, el contrapartido
marginal no expresa una opinión: tiene que ejecutar a cualquier precio. De ahí dos consecuencias
contrastables: el precio **sobrepasa** el contenido informativo del movimiento inicial, y la cascada
**se autolimita** porque el inventario liquidable cerca del toque es finito, así que al agotarse el
precio retrocede en parte.

Quien paga es el motor de liquidación. Lo que se cobra es una **prima de transferencia de riesgo** por
aportar liquidez cuando es más escasa, no una predicción superior. Por eso puede persistir: hacerlo
dentro de una cascada está limitado por capacidad y es psicológicamente adverso.

La hipótesis rival, medida y no supuesta, es **INFORMACIÓN**: el movimiento es noticia, la cotización
reprecia correctamente, y después no hay deriva o hay continuación.

**No existe stream de liquidaciones en ninguna parte del proyecto** — `liquidationSnapshot` devuelve
404 en todas las fechas probadas, registrado en `DATA_CATALOG.json`. El flujo forzado es siempre una
**huella** inferida de precio, volumen, operaciones y desequilibrio de takers. Nunca una observación.

## 2. Qué quedó medido, y qué lo sostiene

Sobre el panel de 15m de TRAIN (1,827 días × 40 símbolos × 96 barras): evento = dislocación de `K`
barras normalizada por sigma **anterior al evento**, barreras proporcionales a la dislocación misma.

| Corte (K=4) | Media | Mediana | t por día |
| --- | --- | --- | --- |
| Z=4 | +0.11% | +0.47% | +1.30 |
| Z=6 | +0.85% | +0.84% | +2.19 |
| Z=8 | +2.00% | +1.68% | **+6.28** |

Lo creíble no es ninguna celda, es el **gradiente monótono**: en Z, en tamaño de dislocación
(quintiles +0.07 / +0.03 / +0.18 / +0.25 / **+3.70%**) y en horizonte. Un mecanismo de sobrepaso
predice esa forma; un artefacto no.

Cinco ataques que podían tumbarlo y no lo hicieron: **mediana ≈ media**, así que no es un billete de
lotería; **recortar el 5% mejor** deja +1.07%; **ningún símbolo supera 4.4%** del PnL positivo bruto
ni ningún mes 12.5%; **positivo en los cinco años**; y **200 sorteos de barra aleatoria** con
geometría y distribución de dislocación igualadas dan como mejor sorteo +0.089% contra +0.846% del
evento — **el evento hace el trabajo, no la geometría**.

Y sobrevive el retardo de entrada: +0.846% en la apertura de `t+1`, **+0.705% en `t+2`**, +0.822% en
`t+3`, +0.452% en `t+5`. No es el privilegio de ser la primera impresión tras una barra violenta, y
decae con el retardo, que es lo que el agotamiento predice.

## 3. El hallazgo de primer orden: el sizing puede invertir el alpha

**Lineage-041 dio `NO_PASS` y la razón no fue el mercado, fueron dos decisiones del contrato.**

Dimensionaba por **paridad de riesgo**: `notional = riesgo × equity / distancia al stop`, y la
distancia al stop **es** la dislocación. Así que la dislocación más pequeña recibe la posición más
grande — justo donde el quintil de expectativa es +0.07% contra +3.70%. Mismas operaciones, mismos
costes, mismos resultados:

| Regla de tamaño | Neto total |
| --- | --- |
| Notional igual de $10k | **+$107,510** |
| Paridad de riesgo | **−$16,090** |

**Para un mecanismo cuyo pago escala con la magnitud, la paridad de riesgo no es gestión de riesgo:
es ponderación anti-alpha.** El límite de pérdida debe imponerse **estrechando el stop**, no
encogiendo la posición — lo que L042 hace con `stop = min(1.0 × d, 20%)` y notional fijo.

Segunda causa: **sin gate de magnitud**, cuatro de cinco quintiles tienen expectativa bruta por
debajo del coste de 42bp. La política pagaba cuatro cubos perdedores para llegar al que paga.

## 4. Lineage-042 — el veredicto y por qué no promociona

Primaria: CRASH, gate causal de percentil 80 sobre eventos **anteriores**, entrada en `t+2`, notional
fijo del 20%, 42bp de ida y vuelta.

- **+9.41% anual**, Sharpe **1.119**, p95 bootstrap DD **9.27%** dentro del presupuesto del 10%, DD
  realizado 5.50%, racha perdedora más larga **2 días**, 84 operaciones en cinco años, **1.574×**
  compuesto.
- **alpha +10.42%/año con t +2.78** contra el panel equiponderado **y** contra BTC; `beta_panel
  −0.0115`. **Es neutral al mercado**, no exposición disfrazada. Positivo en **ambas mitades** y en
  **los cinco años**.
- Controles, cada uno aislando una afirmación: `UNGATED` +0.25% (**el gate es 37× el resultado**),
  `RISK_PARITY_GATED` +1.45% (**el sizing cuesta 8 puntos**), `SIGN_FLIPPED` **−12.14%** (el espejo
  pierde, como exige un mecanismo real).
- **Casi insensible al coste**: +10.8% a cero, +9.4% a 42bp, todavía **+5.6% a 160bp** — lo contrario
  de todo lineage anterior, donde el coste gobernaba. Las **doce** combinaciones del lado CRASH son
  positivas (+1.40% a +9.41%), así que no es una celda con suerte.
- El **espejo SQUEEZE es negativo** en las doce (−0.19% a −0.95%). Predicho en el contrato: un mercado
  apalancado es asimétrico porque los largos están más aglomerados que los cortos.

**Falla la cláusula (h) y por eso no promociona.** El máximo estadístico sobre las 289 estrategias
buscadas da p = 0.985 en medias crudas; ese instrumento está dominado por celdas cuyos resultados por
evento llegan a +105%, así que se calculó también la versión **studentizada** — p = 0.598, t observada
+2.31 contra un máximo nulo p95 de +3.31 — y una Bonferroni cruda exige ≈3.8. **Los tres coinciden,
así que el veredicto no depende del instrumento.** Ochenta y cuatro operaciones no pagan la búsqueda
que las encontró, y ningún trabajo adicional sobre un TRAIN gastado cambia esa aritmética.

Veredicto predeclarado: `ECONOMICALLY_PROMISING_STATISTICALLY_UNDERPOWERED`.

### 4bis. El titular hay que atenuarlo: el edge decae de forma monótona

El **+9.41%** es un promedio de cinco años y **no describe el régimen reciente**: 2020 +3.39%
(Sharpe 0.873), **2021 +26.93%** (1.929), 2022 +12.78% (1.211), 2023 +2.18% (0.626), **2024 +1.80%**
(0.404). Por mitades: **+14.35% con Sharpe 1.387** contra **+1.99% con 0.498**.

Decir sólo «positivo en ambas mitades» es cierto y **engañoso por omisión**. En los dos últimos años
vale ~2% anual, aproximadamente nada frente a cualquier fricción no modelada — y la fricción no
modelada incluye suponer que el stop se llena **al precio de la barrera** dentro de una cascada.

**Y es lo que la propia hipótesis predice.** Una **prima por aportar liquidez** se comprime a medida
que el capital de market making y los motores de liquidación mejoran. La decadencia es
**consistente con el mecanismo, no evidencia contra él** — pero convierte la lectura honesta en
**mecanismo real y probablemente en vías de arbitraje**. **Refuerza** el no-promocionar y hace que la
medición prospectiva sea la única prueba que importa: forward es el único régimen no visto.

## 5. Coste de ejecución: medido, y va contra una suposición del proyecto

Contra libros reales (bookTicker de Binance USD-M, 2023-06, 6 símbolos, media-horquilla ponderada
por **tiempo de vigencia de la cotización**): BTCUSDT **0.02bp** frente al **1.0bp plano que el
proyecto asumía**, TRBUSDT 4.28bp. Ensanchamiento en el 1% de barras más movidas de sólo **×1.01 a
×1.34**; elasticidad **intra-símbolo 0.007**, mientras la agrupada de 0.176 es una **sección
cruzada** entre libros y **no** una ley de ensanchamiento.

Como el ajuste habría hecho el escenario «conservador» **más barato** que el baseline, se invocó el
**fallback declarado**: 42bp de ida y vuelta. Detalle en D-040.

Profundidad: el nombre más delgado sostiene ≈**134,558 USDT** dentro del 1% del mid; a $100k de
equity la posición son 20,000 — 14.9% de eso. **Más allá de ~$1M el límite lo pone la
participación, no el alpha.**

## 6. Ruta prospectiva activa

`runtime/cascade_sleeve.py` corre en el mismo tick programado que el runtime diario y escribe al
mismo ledger encadenado. Cada decisión —tomada o `FLAT`— se compromete **antes de que el resultado
sea conocible**, y las liquidaciones llegan en entradas posteriores; la cadena hace **detectable** el
back-dating en vez de sólo desaconsejarlo.

- Umbral del gate **congelado** en el valor terminal de TRAIN (percentil 80 = **10.8142%**), que es el
  que la regla expansiva habría llevado el 2025-01-01. El umbral corriente forward también se registra.
- Warmup **30 días** post-sello; primer día decidible **2026-07-31**. No se relajó la ventana forward,
  porque hacerlo haría que la regla forward difiriese de la regla medida.
- **Sin ruta de órdenes**, fijado por un test que busca `submit_order`, `POST` y `newOrder`.
- La edad de listado se lee del `onboardDate` del venue: la primera versión contó días **dentro** del
  panel y midió **0.00 elegibles/día**, el defecto que D-036 ya había registrado.

Ver [[Prospective Runtime]] y [[Splits and Gates]].

## 7. Lineage-043 — F3 del floor

La cláusula **F3** del floor exige una **probabilidad calibrada** de target antes de stop, y es un
gate duro sobre todo el motor oportunista: sin ella no se promueve nada agresivo, por buena que sea
la economía. L043 la atacó y **no la cumplió, por tolerancia y no por imposibilidad** — sobre el
subconjunto con gate, P1 y P3 `PASS`, **P2 `FAIL` con ECE 0.0622 contra 0.05 declarado**. La
clausura predeclarada estaba atada a P1 y **no se dispara**.

Incluye una **retractación parcial de L041**: el estimador era el problema, no la pregunta, y el AUC
pasa de 0.528 a 0.648, y a 0.886 con gate sobre **12 positivos** — demasiado frágil para apoyarse.
El cuello de botella medido es el **número de positivos**, no el estimador.

Detalle completo, las dos correcciones propias y las vías que desbloquea en
[[Calibrated Event Probability]].

## 8. Lo que sigue abierto

- **Nada de esto es evidencia fuera de muestra en sentido de split.** TRAIN está gastado y L042 es una
  segunda pasada sobre él.
- El panel de 40 **excluye** los nombres delgados donde las cascadas son mayores, así que la
  oportunidad medida está probablemente **subestimada en magnitud** y **sobrestimada en operabilidad**.
- El stop se supone lleno **al precio de la barrera**; dentro de una cascada eso es optimista, y la
  escalera de costes hasta 160bp es el instrumento burdo que lo suple. OHLC de 15 minutos no resuelve
  la trayectoria intrabarra y el straddle en una barra se resuelve **adversamente**.
- La maquinaria de eventos, etiquetas, universo y replay ya existe, así que continuación, squeeze y
  expansión de volatilidad son ahora experimentos de coste marginal casi cero.

Ver [[Open Questions]] y [[Risks]].
