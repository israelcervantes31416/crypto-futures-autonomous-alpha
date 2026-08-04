---
id: wiki-index
type: hub
status: active
updated: 2026-08-02
sources:
  - PROJECT_STATE.md
  - AGENTS.md
---

# LLM Wiki — Crypto Futures Autonomous Alpha

Ruta focal: [[PROJECT_STATE]] → esta página → hub o página específica → fuente raw
o artefacto autoritativo → código estrictamente necesario.

## Estado y gobierno

- [[PROJECT_STATE]] — estado durable, gates y punto de reanudación.
- [[Missions]] — mandato económico y misiones activas.
- [[Decisions]] — decisiones vigentes y sustituidas.
- [[Splits and Gates]] — holdouts, freezes y fronteras humanas.
- [[Schema]] — cómo mantener esta wiki.
- [[log]] — registro cronológico append-only.

## Investigación

- [[Prospective Runtime]] — el bot shadow persistente, sus invariantes y lo que ya midió.
- [[Intraday Panel and Expectancy]] — el panel de 15m (6.27M barras), el modelo de expectativa y lo que refutó.
- [[BTC Execution Universe]] — el pivote a BTCUSDT: sensores nuevos, arquitectura direccional y su veredicto.
- [[Barrier Events and Regime Diagnosis]] — eventos de primer paso, motor con stop y target, y la retractación del colapso 2023-24.
- [[Lineage 035 - Leg Concentration]] — el candidato live-eligible vigente: un entero, +22% a menos riesgo.
- [[Universe Composition]] — por que mas legs ayuda, por que mas simbolos no, y el riesgo de universo que quedo registrado.
- [[Lineages]] — mapa de hipótesis, resultados y cierres.
- [[Mechanisms]] — mecanismos económicos identificados.
- [[Datasets]] y [[Sources]] — procedencia y contratos de datos.
- [[Risks]] — capacidad, liquidación y operación.
- [[Open Questions]] — incertidumbres que justifican trabajo futuro.

## Foco actual

**MISSION-07 abrió el frente operativo.** [[Prospective Runtime]] es un bot shadow
persistente que corre a diario, comparte el motor del backtest en vez de reimplementarlo,
y ya produjo cuatro mediciones nuevas: el motor **fallaba abierto** en su propio overlay
durante el warmup; el modelo de 16 slices **sí** sobrevive los filtros reales del venue a
$100k; la fee real es 4.0 bp contra 5.5 cobrados, así que la economía está subestimada
0.235 pp/año; y el archivo público impone un lag estructural de 2 días que cuesta
1.03 pp/año. Decisión de micro-canario, **corregida después**: el `canTrade: false` era **mi bug** (lo leía de `/fapi/v3/account`, que omite el campo). La cuenta **puede operar**, y los ~$80,000 eran para el routing de 16 slices, no un piso para cualquier validación — una orden consolidada de ~$100 pasa todos los filtros hoy.

**El efecto de legs se confirmo en un segundo libro y el escalado de universo quedo refutado.** [[Universe Composition]]: generaliza a L026 (**+30%, 9.20% con Sharpe 1.451**) y **se invierte en L028**, el unico con hold dependiente del estado. Extender el panel a 80 simbolos **empeora todo** (Sharpe 0.59-0.90 contra 1.279): **volumen no es calidad**. Y quedo registrado un **riesgo material**: ninguna regla causal reproduce el panel congelado (mejor 78% del Sharpe), aunque la contra-evidencia es casi decisiva —el panel **operaba LUNAUSDT atravesando el colapso de Terra**, asi que no fue elegido por rendimiento. La **edad de listado si importa**: Sharpe 0.706->0.998.

**`LINEAGE-035` es el candidato live-eligible vigente y bate materialmente al que estaba agendado.** L024 con **un entero cambiado** (`legs_per_side` 4→8, gross 0.30→0.50): **7.49% a riesgo honesto contra 6.13%, +22.1%**, con Sharpe 1.367 contra 1.222 y p95 DD **8.64% contra 8.89% — menos riesgo**. Bate al incumbente en **4/4 orígenes** sobre tres lecturas y el walk-forward mejora en **ambas** mitades. **Mi predicción era al revés**, lo que es la mejor evidencia de que no está dirigido, y corrige una afirmación durable: lo de «el edge vive en las colas» era sobre **ponderación**, no sobre **conteo**. Mismo warmup, así que opera el mismo día (~2026-08-21). Detalle en [[Lineage 035 - Leg Concentration]].

**La contradicción de Demo era mi bug.** `/fapi/v2/account` y `accountConfig` devuelven **`canTrade: true`**; `/fapi/v3/account` —el que usaba el runtime— **omite el campo** y mi código hacía `.get(..., False)`. La cuenta **puede operar**. Y el **canary mínimo está listo**: un símbolo, una orden consolidada de ~$100, caps duros, para que **el usuario** lo ejecute.

**La ruta de órdenes está completa y verificada contra el venue real**, y el gate es humano. A $100k son **128 de 128 órdenes hijas enviables**; al balance real de Demo de $4,996 son **0 de 128**. Bloqueos, corregidos: el `canTrade: false` era mi bug y queda **retirado**; el libro completo de 16 slices sí necesita ~**$80,000**; y no abro el gate de órdenes — eso es humano. Y lo que importa más: **el PnL de Demo no es evidencia de rentabilidad** — testnet tiene su propio libro con liquidez sintética, como ya dice MISSION-06 §7. Detalle en [[Prospective Runtime]].

**El warmup de 281 días queda refutado por tercera vía.** Referencias híbridas: **ningún k es robusto**, cada uno pasa 2 de 4 orígenes. Y la primera versión de esa prueba estaba **contaminada** —evalué sobre la ventana que ya sabía favorable— lo cual queda registrado junto con la versión corregida.

**El colapso 2023-24 que reporté queda RETRACTADO.** [[Barrier Events and Regime Diagnosis]] lo sometió a seis pruebas predeclaradas: el IC temprano de +0.110 tiene intervalo bootstrap **[−0.012, +0.221]**, no excluye cero y **solapa** con el tardío. Quitar 10% de días destruye el 91% del IC temprano, y el trasplante de coeficientes da 0.436 in-sample contra **0.027 out-of-sample** con similitud coseno 0.86 — sobreajuste, no cambio de régimen. Los datos **mejoraron** (cobertura 0.843→0.968). **Mi error fue comparar si cada mitad era significativa en vez de si su diferencia lo era**; la amenaza que levanté contra L028 queda retirada.

**La arquitectura de eventos está construida y refutada estrechamente.** El modelo de `P(objetivo antes que stop)` es **anti-predictivo** (AUC 0.486, Brier peor que la tasa base, curva de fiabilidad invertida) y las políticas rinden peor que buy-and-hold. Mecanismo hallado: barreras en unidades de sigma **no truncan la cola en porcentaje**, así que el beneficio que probaba quedó diseñado fuera del experimento. Barreras de porcentaje fijo son la prueba siguiente.

**El pivote a BTC está medido y cerrado.** [[BTC Execution Universe]] separó el universo de ejecución (BTCUSDT) del de información (los 40 nombres como sensores), adquirió **open interest, posicionamiento de top-traders y basis** —tres sensores que el proyecto nunca tuvo— y construyó una arquitectura direccional de 59 features con objetivos distribucionales en seis horizontes. Veredicto `NO_PASS`: **el alpha es indistinguible de un cruce de media móvil de 100 días, y ambos de cero**. La magnitud no informa, así que el sizing por magnitud y confianza no está sustentado. El hallazgo que reporté sobre un colapso de predictibilidad en 2023-2024 quedó después **RETRACTADO** (ver abajo): era mi propia sobre-lectura de una diferencia no significativa.

**El panel diario está agotado y ahora hay uno intradía.** [[Intraday Panel and Expectancy]] adquirió **6.27M barras de 15 minutos** con order flow y separación de saltos. Un modelo ajustado walk-forward **gana como señal** (IC +0.0291 contra +0.0178) y **pierde como libro** — maximizar IC transversal es el objetivo equivocado para un libro de colas. Y dos hallazgos durables: **00:30 UTC es la mejor de cinco ventanas** con decaimiento de −0.0703 pp/hora, y **la frecuencia queda refutada** (correlación de PnL entre ventanas 0.968–0.995). La regla de universo —top 20 por liquidez— vale **2.41 pp/año** y nadie la había preciado.

[[Lineage 029 - Dispersion Conditional Overlay]] cerró `NO_PASS` pero resolvió la
palanca que PROJECT_STATE arrastraba desde tres lineages: **el overlay es load-bearing**,
no redundante con el gate de dispersión. Y el warmup de 281 días del estado es
**irreducible**, medido.

[[Lineage 021 - Volatility Managed Momentum]] pasó 20/20 floors DEVELOPMENT y fue
**reproducida de forma independiente** por un segundo motor escrito desde el
contrato (+2.24% baseline, +0.21% adverse, mismo veredicto). El alpha es real y
no depende de una implementación.

Su problema es consistencia. La mediana de ventana 154d anualiza 3.47%, el 30.1%
de las ventanas de cinco meses son negativas y sin 2023 rinde 4.34% con Sharpe
0.868 — bajo su propio floor de 5%. Por eso el freeze `cb5fe635…` tiene **poder
13.7%** medido: devolvería `NO_PASS` el 86% de las veces aunque nada esté mal.

[[Lineage 022 - Maximum Breadth Momentum]] y
[[Lineage 023 - Multi Mechanism Book]] probaron las dos reparaciones que la
evidencia sugería y ambas quedaron `NO_PASS`: breadth diluye una apuesta de cola
y el carry añade un cupón de funding en vez de alpha de precio. La beta oculta
fue refutada — L021 es genuinamente neutral al mercado.

La tesis de que la búsqueda estaba terminada quedó **retirada**: trataba pruebas
correlacionadas como independientes. El White reality check mide 34.4 intentos
efectivos sobre 144 celdas, y una sola pasada produjo un candidato mejor.

[[Lineage 028 - State Dependent Hold]] es el **candidato vigente**: el horizonte de tenencia lo elige el estado de dispersion idiosincratica —3 dias en el tercio alto, 10 en el medio, plano en el bajo— en vez de estar fijo. Todos los barridos previos variaron un hold **fijo**. Sharpe **1.532** contra 1.222, y **9.24% anual a riesgo igualado** contra 7.08% de L026, 6.13% de L024 y 5.12% de L021. Mejora tambien escala ($1m 9.02%) y concentracion temporal (2023 baja de 54% a 44.7%). [[Lineage 027 - State Hold Fast Arm]] probo primero un brazo alto de 1 dia y **perdio dinero a $1m adverse**, como su contrato habia advertido.

Antecedente: [[Lineage 026 - Idiosyncratic Gate]]: [[Lineage 024 - Horizon Ridge]] con una sola adición — el libro se queda plano donde el edge ajustado por riesgo mide **0.002**, sin añadir apalancamiento. Sharpe 1.222 contra 1.189, 16/19 trimestres, y **7.08% anual a riesgo igualado** contra 6.13% de L024 y 5.12% de L021. Es la primera intervención cuyo Sharpe walk-forward mejora en **ambas** ventanas. [[Lineage 025 - Conviction Sizing]] intentó apalancar la misma señal condicional y perdió contra el overlay binario crudo.

Antecedente: [[Lineage 024 - Horizon Ridge]]: cambia dos enteros
frente a L021 —lookback 7→14, hold 14→5— y pasa 20/20 floors con **9.79% anual,
Sharpe 1.189 y DD 7.08%** contra 7.28%, 1.153 y 8.37%. Es el primero cuya mediana
de ventana 154d (5.07%) y ex-mejor-año (5.73%) cruzan ambos el 5%. Salió de mapear
la economía por horizonte, algo que ninguna de las 23 lineages previas hizo.

Estado: `LINEAGE_028_DEVELOPMENT_PASS_STANDING_CANDIDATE`. Todos los candidatos
siguen TRAIN-informed; el reality check sobre las series del motor da p=0.030 para
la búsqueda de horizontes y 0.083 cargando el mapa de scouting. La SELECTION 2026H1
sigue no adquirida bajo freeze `cb5fe635…`, que nombra a L021 y **no** se redirige.
El usuario mantuvo el sello y declinó la excepción TradFi el 2026-08-02, así que
cross-asset queda como oportunidad futura documentada en
[[artifacts/results/m03_tradfi_cross_asset_found_and_blocked|el hallazgo cross-asset]].
[[Selection 2025]] está consumida/prohibida y TEST, CONFIRMATION y toda superficie
productiva siguen sellados.
