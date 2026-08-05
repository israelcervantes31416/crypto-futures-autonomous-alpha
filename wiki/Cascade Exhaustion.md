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
---

# Cascade Exhaustion — el primer mecanismo no diario del proyecto

**Este es el primer mecanismo del proyecto que no decide una vez al día y no es
transversal.** Decide sobre un **evento**, por símbolo, a 15 minutos, y pregunta por primer
paso en vez de por retorno medio. Lineages 001–040 decidían todas en la rejilla de 00:30 UTC.
Ver [[Mechanisms]] para el mapa completo y [[Lineages]] para los cierres.

## 1. El mecanismo, dicho para poder matarlo

Los perpetuos se liquidan con un motor de riesgo del exchange que envía **órdenes de mercado
insensibles al precio**. Cuando un lado apalancado y aglomerado es expulsado, el contrapartido
marginal no expresa una opinión: tiene que ejecutar a cualquier precio. De ahí dos
consecuencias contrastables:

1. el precio **sobrepasa** el contenido informativo del movimiento que inició la cascada;
2. la cascada **se autolimita**, porque el inventario liquidable cerca del toque es finito, y
   al agotarse el precio retrocede en parte.

Quien paga es el motor de liquidación. Lo que se cobra es una **prima de transferencia de
riesgo** por aportar liquidez cuando es más escasa, no una predicción superior. Por eso puede
persistir: aportar liquidez dentro de una cascada está limitado por capacidad y es
psicológicamente adverso.

La hipótesis rival, medida y no supuesta, es **INFORMACIÓN**: el movimiento es noticia, la
cotización repreciar correctamente, y después no hay deriva o hay continuación.

**No existe stream de liquidaciones en ninguna parte del proyecto** — `liquidationSnapshot`
devuelve 404 en todas las fechas probadas, registrado en `DATA_CATALOG.json`. El flujo forzado
es siempre una **huella** inferida de precio, volumen, número de operaciones y desequilibrio
de takers. Nunca una observación.

## 2. Qué quedó medido, y qué lo sostiene

Sobre el panel de 15m de TRAIN (1,827 días × 40 símbolos × 96 barras), evento = dislocación de
`K` barras normalizada por sigma **anterior al evento**, y barreras proporcionales a la
dislocación misma:

| Corte | Media | Mediana | t agrupada por día |
| --- | --- | --- | --- |
| Z=4 (K=4) | +0.11% | +0.47% | +1.30 |
| Z=6 (K=4) | +0.85% | +0.84% | +2.19 |
| Z=8 (K=4) | +2.00% | +1.68% | **+6.28** |

Lo que hace creíble esta tabla no es ninguna celda, es el **gradiente monótono**: en Z, en
tamaño de dislocación (quintiles +0.07 / +0.03 / +0.18 / +0.25 / **+3.70%**) y en horizonte.
Un mecanismo de sobrepaso predice exactamente esa forma; un artefacto no.

Cinco ataques que podían tumbarlo y no lo hicieron:

- **mediana ≈ media** — no es un billete de lotería;
- **recorte del 5% mejor** deja +1.07%;
- **ningún símbolo supera 4.4%** del PnL positivo bruto, ningún mes supera 12.5%;
- **positivo en los cinco años** (2020–2024);
- **200 sorteos de barra aleatoria** con geometría y distribución de dislocación igualadas: el
  mejor sorteo da +0.089% contra +0.846% del evento. **El evento hace el trabajo, no la
  geometría.**

Y sobrevive el retardo de entrada: +0.846% en la apertura de `t+1`, **+0.705% en `t+2`** (15
minutos después), +0.822% en `t+3`, +0.452% en `t+5`. No es el privilegio de ser la primera
impresión después de una barra violenta. Decae con el retardo, que es lo que el agotamiento
predice.

## 3. El hallazgo de primer orden: el sizing puede invertir el alpha

**Lineage-041 dio `NO_PASS` y la razón no fue el mercado, fueron dos decisiones del contrato.**

El contrato dimensionaba por **paridad de riesgo**: `notional = riesgo × equity / distancia
al stop`, y la distancia al stop **es** la dislocación. Así que la dislocación más pequeña
recibe la posición más grande — justo donde el quintil de expectativa es +0.07% contra +3.70%.

Mismas operaciones, mismos costes, mismos resultados:

| Regla de tamaño | Neto total |
| --- | --- |
| Notional igual de $10k | **+$107,510** |
| Paridad de riesgo | **−$16,090** |

**Para un mecanismo cuyo pago escala con la magnitud, la paridad de riesgo no es gestión de
riesgo: es ponderación anti-alpha.** El límite de pérdida debe imponerse **estrechando el
stop**, no encogiendo la posición. Eso es lo que Lineage-042 hace: `stop = min(1.0 × d, 20%)`
con notional fijo.

Segunda causa: **sin gate de magnitud**, cuatro de cinco quintiles tienen expectativa bruta
por debajo del coste de decisión de 42bp. La política pagaba cuatro cubos perdedores para
llegar al que paga.

## 4. Lineage-042 — el veredicto y por qué no promociona

Configuración primaria: eventos CRASH, gate causal de percentil 80 sobre eventos **anteriores**,
entrada en la apertura de `t+2`, notional fijo del 20%, 42bp de ida y vuelta.

- **+9.41% anual**, Sharpe **1.119**, p95 bootstrap DD **9.27%** dentro del presupuesto del
  10%, DD realizado 5.50%, racha perdedora más larga **2 días**, 84 operaciones en cinco años,
  **1.574×** compuesto.
- **alpha +10.42%/año con t +2.78** contra el panel equiponderado **y** contra BTC;
  `beta_panel −0.0115`, `beta_btc +0.0006`. **Es neutral al mercado**, no exposición
  disfrazada.
- Positivo en **ambas mitades** walk-forward y en **los cinco años**.
- Controles, cada uno aislando una afirmación: `UNGATED` +0.25% (**el gate es 37× el
  resultado**), `RISK_PARITY_GATED` +1.45% (**el sizing cuesta 8 puntos**), `SIGN_FLIPPED`
  **−12.14%** (el espejo pierde, como exige un mecanismo real).
- **Casi insensible al coste**: +10.8% a coste cero, +9.4% a 42bp, todavía **+5.6% a 160bp**.
  Es lo contrario de todo lineage anterior de este proyecto, donde el coste gobernaba.
- Las **doce** combinaciones de gate × retardo del lado CRASH son positivas, de +1.40% a
  +9.41%. No es una celda con suerte.
- El **espejo SQUEEZE es negativo** en las doce (−0.19% a −0.95%). Predicho en el contrato: un
  mercado apalancado es asimétrico porque los largos están más aglomerados que los cortos.

**Falla la cláusula (h) y por eso no promociona.** El máximo estadístico sobre las 289
estrategias buscadas da p = 0.985 en medias crudas; ese instrumento está dominado por celdas
cuyos resultados por evento llegan a +105%, así que se calculó también la versión
**studentizada** — p = 0.598, t observada +2.31 contra un máximo nulo p95 de +3.31 — y una
Bonferroni cruda a 289 pruebas exige ≈3.8. **Los tres coinciden, así que el veredicto no
depende del instrumento.** Ochenta y cuatro operaciones en cinco años no pueden pagar la
búsqueda que las encontró, y ningún trabajo adicional sobre un TRAIN gastado cambia esa
aritmética.

Veredicto predeclarado que aplica: `ECONOMICALLY_PROMISING_STATISTICALLY_UNDERPOWERED`.

### 4bis. El titular hay que atenuarlo: el edge decae de forma monótona

El **+9.41%** es un promedio sobre cinco años y **no describe el régimen reciente**:

| Año | Anualizado | Sharpe |
| --- | --- | --- |
| 2020 | +3.39% | 0.873 |
| 2021 | **+26.93%** | 1.929 |
| 2022 | +12.78% | 1.211 |
| 2023 | +2.18% | 0.626 |
| 2024 | **+1.80%** | 0.404 |

Por mitades walk-forward: **+14.35% con Sharpe 1.387** contra **+1.99% con Sharpe 0.498**.

Decir sólo «positivo en ambas mitades» es cierto y **engañoso por omisión**. En los dos años más
recientes el mecanismo vale ~2% anual, que es aproximadamente nada frente a cualquier fricción no
modelada — y la fricción no modelada aquí incluye el supuesto de que el stop se llena **al precio
de la barrera** dentro de una cascada.

**Y es exactamente lo que la propia hipótesis predice.** Si lo que se cobra es una **prima por
aportar liquidez** cuando es más escasa, entonces a medida que el capital de market making y los
motores de liquidación se vuelven mejores, la prima se comprime. La decadencia monótona es
**consistente con el mecanismo, no evidencia contra él** — pero convierte la lectura honesta en
**mecanismo real y probablemente en vías de arbitraje** en vez de descubrimiento explotable.

Esto **refuerza** la decisión de no promocionar, y hace que la medición prospectiva sea la única
prueba que importa: si la prima sigue comprimiéndose, forward lo mostrará antes que cualquier
backtest, porque forward es el único régimen que todavía no se ha visto.

## 5. Coste de ejecución: medido, y el hallazgo va en contra de una suposición del proyecto

Contra libros reales (bookTicker de Binance USD-M, 2023-06, 6 símbolos, media-horquilla
ponderada por **tiempo de vigencia de la cotización**):

- BTCUSDT **0.02bp**, SOLUSDT 0.24bp, WAVESUSDT 0.30bp, KAVAUSDT 0.50bp, FTMUSDT 1.56bp,
  TRBUSDT 4.28bp. **El proyecto asumía 1.0bp planos.**
- El ensanchamiento en el 1% de barras más movidas es de **×1.01 a ×1.34**. La elasticidad
  **intra-símbolo** es **0.007**; la agrupada de 0.176 es una **sección cruzada** entre un
  libro de 0.02bp y uno de 4.3bp y **no debe leerse como ensanchamiento**.

Como el ajuste habría hecho el escenario «conservador» **más barato** que el baseline, se
invocó el **fallback declarado** del contrato: 42bp de ida y vuelta. Un escenario construido
para ser conservador no puede salir más barato que el cargo plano al que iba a desafiar.

Profundidad: el nombre más delgado medido sostiene ≈**134,558 USDT** dentro del 1% del mid. A
$100k de equity la posición son 20,000 USDT — 14.9% de eso. **Más allá de ~$1M de equity el
límite lo pone la participación, no el alpha.**

## 6. Ruta prospectiva activa

`runtime/cascade_sleeve.py` corre en el mismo tick programado que el runtime diario y escribe
al mismo ledger encadenado. Cada decisión —tomada o `FLAT`— se compromete **antes de que el
resultado sea conocible**, y las liquidaciones llegan en entradas posteriores; la cadena hace
**detectable** el back-dating en vez de sólo desaconsejarlo.

- Umbral del gate **congelado** en el valor terminal de TRAIN (percentil 80 = **10.8142%**),
  que es el valor que la regla expansiva habría llevado el 2025-01-01. Los eventos forward se
  añaden al histórico y el umbral corriente también se registra.
- Warmup **30 días** post-sello: 7 días para el estimador de volatilidad y 30 para la mediana
  de liquidez. Primer día decidible **2026-07-31**. No se relajó la ventana forward, porque
  hacerlo haría que la regla forward difiriese de la regla medida.
- **Sin ruta de órdenes.** Un test lo fija buscando `submit_order`, `POST` y `newOrder` en el
  módulo.
- La edad de listado se lee del `onboardDate` del venue, no contando días en el panel — la
  primera versión contó dentro del panel y midió **0.00 elegibles/día**, exactamente el defecto
  que D-036 ya había registrado para el runtime diario.

Ver [[Prospective Runtime]] y [[Splits and Gates]].

## 7. Lo que sigue abierto

- **Nada de esto es evidencia fuera de muestra en sentido de split.** TRAIN está gastado y
  Lineage-042 es una segunda pasada sobre él.
- El panel de 40 nombres **excluye** los nombres delgados y pequeños donde las cascadas son
  mayores, así que la oportunidad medida está probablemente **subestimada en magnitud** y
  **sobrestimada en operabilidad**.
- El stop se supone lleno **al precio de la barrera**. Dentro de una cascada eso es optimista;
  la escalera de costes hasta 160bp es el instrumento burdo que lo suple.
- OHLC de 15 minutos no resuelve la trayectoria intrabarra; el straddle en una barra se
  resuelve **adversamente**.
- La maquinaria de eventos, etiquetas, universo y replay ya existe, así que continuación,
  squeeze y expansión de volatilidad son ahora experimentos de coste marginal cero.

Ver [[Open Questions]] y [[Risks]].
