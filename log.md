---
id: wiki-log
type: append-only-log
status: active
updated: 2026-08-07
sources:
  - PROJECT_STATE.md
  - artifacts/results
---

# Wiki log

No reescribir entradas históricas; añadir correcciones como nuevas entradas.

## 2026-08-01 — bootstrap retrospectivo

- B24 y B10 VALIDATION quedaron consumidas; sus candidatos cerraron `NO_PASS`.
- [[Lineage 003 - Cross Venue Funding]], [[Lineage 004 - Funding Persistence]] y
  [[Lineage 005 - Linear Carry]] fueron cerradas por falta de robustez u
  operabilidad.
- La bóveda canónica fue reconciliada en esta raíz, ID `d9259a688e9cf941`;
  `Trading` quedó como legado. Véase [[Missions]].

## 2026-08-01 — inverse carry y freeze

- [[Binance Public Data]] completó funding DEVELOPMENT 2021–2024 sin imputación.
- [[Lineage 006 - Inverse Carry]] falló su floor de años positivos, aunque su
  screen de [[Capacity and Execution]] y [[Liquidation Risk]] pasó.
- [[Lineage 007 - Funding Hysteresis]] pasó DEVELOPMENT y falsificación; se creó
  el freeze histórico `5d591fa4…` para una evaluación 2025.

## 2026-08-01 — MISSION-05 activada

- El usuario declaró [[Selection 2025]] cerrada. No existe artefacto local del
  resultado; se registró la brecha sin inferir PASS/NO_PASS.
- Se creó la LLM Wiki mínima: índice, hubs, lineages, mecanismos, riesgos,
  procedencia, preguntas abiertas y schema.
- Se añadió lint determinista para wikilinks, huérfanos, duplicados, frontmatter,
  estado canónico y `.obsidian` fuera de Git.
- Checkpoint autoritativo: [[artifacts/results/m05_llm_wiki_checkpoint|M05 wiki checkpoint]].

## 2026-08-01 — corrección de autoridad de SELECTION 2025

- El usuario aclaró que no ejecutó ni cerró [[Selection 2025]]; la frase usada al
  activar MISSION-05 provenía de un prompt incorrecto generado por ChatGPT, no de
  una acción o decisión humana real. La entrada anterior se conserva como
  historial del error y queda sustituida por esta corrección.
- Una auditoría limitada a Git, nombres de archivos, manifests, índices y hashes
  no encontró adquisición, apertura, resultado ni manifest de consumo del scope
  congelado. Los manifests DEVELOPMENT terminan en `2025-01-01` exclusivo y
  declaran `sealed_holdout_acquired=false`.
- La SELECTION vuelve a su estado correcto:
  `SEALED_UNACQUIRED_AWAITING_AUTHORIZATION`. El freeze `5d591fa4…` permanece
  vigente e idéntico. Evidencia: [[artifacts/results/m05_selection_2025_provenance_correction|corrección de procedencia]].

## 2026-08-01 — stress de fiabilidad Lineage-007

- Codex continuó DEVELOPMENT sin Claude Code; esto no cambia
  `independent_cross_agent_reproduction = PENDING`.
- Se predeclaró y ejecutó sobre el ledger 2021–2024 un stress de concentración,
  receipts, ventanas móviles y bootstrap circular. [[Lineage 007 - Funding Hysteresis]]
  pasó 8/8 sin cambiar parámetros ni freeze.
- La evidencia fuerte fue supervivencia sin 2021 (+$14,435), con 50% de receipts
  positivos (+$14,971) y bajo el peor outage de 14 días (+$29,670). La evidencia
  adversa fue una peor ventana anual de -$573 y 84.0% de ventanas positivas.
- Checkpoint: [[artifacts/results/m03_lineage_007_reliability_checkpoint|Lineage-007 reliability checkpoint]].

## 2026-08-01 — SELECTION 2025 consumida y Lineage-007 cerrada

- El usuario autorizó después una única apertura exacta de [[Selection 2025]]. La
  autorización posterior no borra la corrección de procedencia anterior: antes
  de ella el split sí permanecía sellado y no adquirido.
- El runner one-shot abrió una vez el scope congelado bajo `5d591fa4…`; 3,213
  eventos funding archive/API coincidieron. Baseline dio +$1,170 y adverse +$930.
- [[Lineage 007 - Funding Hysteresis]] quedó `NO_PASS`: falló consistencia
  trimestral, actividad mínima ETH y concentración XRP. No se relajaron floors ni
  se ajustaron parámetros; 2025 queda consumido y prohibido para retuning.
- Checkpoint: [[artifacts/results/m03_lineage_007_selection_2025_checkpoint|Lineage-007 selection checkpoint]].

## 2026-08-01 — pivots no-carry y gate de cuenta

- [[Lineage 008 - Diversified Trend]] se fijó antes del resultado y quedó
  `NO_PASS`: +$10,552 agregado ocultaba primera mitad -$11,482 y DD 52.77%.
- [[Lineage 009 - OI Liquidation Reversal]] quedó `NO_PASS`: -$6,907 baseline;
  su continuación invertida también fue negativa antes de costes. No se buscaron
  umbrales, horizontes ni símbolos ganadores post-hoc.
- La documentación oficial actual confirmó que account/balance de Portfolio
  Margin son `USER_DATA`. El endpoint de collateral etiquetado `MARKET_DATA`
  rechazó el GET sin clave con `-2014`; no devolvió datos y no se usó credencial.
- Estado: `AWAITING_READ_ONLY_ACCOUNT_AUTHORIZATION`. Checkpoint:
  [[artifacts/results/m03_post_selection_autonomous_checkpoint|post-selection autonomous checkpoint]].

## 2026-08-01 — preflight Binance Demo y cierre del rescate Portfolio Margin

- El usuario autorizó el archivo externo de credenciales sólo para Binance
  Demo/Testnet. El preflight formal ejecutó un GET público de reloj y diez GET
  firmados allowlisted sin mostrar, registrar, copiar ni versionar secretos,
  firmas, URLs firmadas o payloads raw.
- HMAC, reloj y parsers USD-M pasaron. Demo reportó tier 0, 2 bps maker, 4 bps
  taker y Multi-Assets false.
- Cuatro rutas `/papi` devolvieron el mismo `ok` no JSON que un control imposible;
  collateral `/sapi` devolvió 404. Demo no demuestra Portfolio Margin, netting o
  haircuts productivos.
- [[Lineage 005 - Linear Carry]] permanece cerrada: su ~0.94% anual adverse con
  buffer fully funded no justifica acceso productivo. No se crea Lineage-010 ni
  se solicita credencial de producción. Checkpoint:
  [[artifacts/results/m03_binance_demo_portfolio_margin_checkpoint|Binance Demo PM]].

## 2026-08-01 — broad momentum, ejecución y gate SELECTION 2026H1

- Lineages 015–017 cerraron tres mecanismos que no sobrevivieron calidad,
  costes o capacidad. [[Lineage 021 - Volatility Managed Momentum]] surgió de
  una cadena trazable: replicación Bybit (018), réplica Binance (019), account
  netting/16 slices (020) y overlay causal de riesgo (021).
- Lineage-020 abortó una primera invocación antes de métricas/output por un gap
  live; se congeló una salida fail-closed adversa 10% y el replay válido siguió
  fallando PF/DD. El error no fue ocultado ni convertido en PASS.
- Lineage-021 pasó 20/20 floors DEVELOPMENT: 7.12%/6.72% anual
  baseline/adverse, PF 1.234, DD 8.32%, cinco años positivos, 15 trimestres y
  direct $1m 6.35%/5.97%. Inversión, zero funding, delay y half-volume pasaron.
- El overlay fue elegido tras cinco diagnósticos TRAIN; por eso no se promueve a
  bot demostrado. La SELECTION pública 2026H1 está no adquirida bajo freeze
  `cb5fe635…` y requiere autorización humana. Checkpoint:
  [[artifacts/results/m03_lineages_015_021_checkpoint|Lineages 015–021]].

## 2026-08-02 — reproducción independiente de Lineage-021 y poder del gate

- Claude Code entró por primera vez al repositorio y escribió un segundo motor
  económico partiendo sólo del contrato `2abc5d76…`, los specs 019/020/021 y el
  cache verificado `22f87338…`, sin leer el motor de Codex.
- La reproducción **corrobora 20/20 floors**: baseline $33,995.92 contra
  $33,252.52 (+2.24%), adverse $31,415.81 contra $31,350.68 (+0.21%), Sharpe
  1.153, PF 1.240, DD 8.37%, 5/5 años y 15 trimestres. Las diferencias restantes
  son definicionales: el contrato no fija qué razón de share de símbolo ni qué
  forma funcional de impacto usa. `independent_cross_agent_reproduction` pasa de
  `PENDING` a `CORROBORATED_DEVELOPMENT_SCOPE`.
- Dos hechos nuevos: el overlay está en risk-off 1,050 de 1,706 días (61.5%), así
  que su efecto dominante es un des-apalancamiento permanente ~66%, no timing de
  régimen; y 2023 aporta 53.1% del PnL en 20% de los días — sin 2023 el candidato
  rinde 4.34% con Sharpe 0.868, por debajo de su propio floor de 5%.
- El freeze `cb5fe635…` fue medido antes de gastarse: **poder 13.7%, tamaño
  1.2%** sobre 1,553 ventanas de 154 días. Ningún floor está roto — quitar
  cualquiera mueve el poder a lo sumo a 14.6%. Una re-especificación consciente
  del tamaño muestral fue construida y **rechazada** por degradar poder/tamaño de
  11.8x a 3.6x. No se relajó ningún floor y el freeze quedó intacto.
- Ningún dato 2026 fue adquirido, abierto ni inferido. Checkpoint:
  [[artifacts/results/m03_lineage_021_claude_independent_reproduction_checkpoint|reproducción independiente Lineage-021]].

## 2026-08-02 — Lineage-022 cerrada y límite de la familia 018–022

- Se predeclaró y commiteó el contrato `b9945918…` **antes** de calcular ningún
  número: [[Lineage 022 - Maximum Breadth Momentum]] elimina `legs_per_side` en
  vez de retunearlo, usando pesos de rango demeaned sobre todo el universo
  elegible. Sin grid, sin umbral, sin regla de respaldo.
- Breadth entregó lo que predijo la ley fundamental: Sharpe 1.153→1.232, PF
  1.240→1.261, DD 8.37%→7.43%, margen 37.8x→42.7x, costes −17%, rotación −16% y
  replays $1m 6.03%→6.22% y 5.13%→5.32%. La caída de capacidad de $100k a $1m
  bajó de 1.25 pp a 0.14 pp.
- Aun así quedó `NO_PASS`: falla 4 de 5 criterios predeclarados, tres de ellos
  peores que el candidato al que debía sustituir — mediana 154d 2.93% contra
  3.47%, ventanas negativas 31.4% contra 30.1%, ex-mejor-año 3.70% contra 4.34%.
  El retorno absoluto cayó 12.6% mientras el Sharpe subió 6.9%. Mejora parcial
  estaba predeclarada como fallo; no se editó ningún criterio ni se relajó nada.
- **Hallazgo decisivo:** la cuota de 2023 pasó de 53.1% a 54.3%. Ir de ocho
  posiciones a todo el universo la movió un punto. La debilidad de la familia es
  dependencia **temporal** de régimen, no fallo de diversificación
  cross-sectional, y breadth no puede repararla. Más maquinaria cross-sectional
  sobre esta señal queda evidenciada como vía muerta.
- Lineage-021 sigue siendo el candidato vigente y el freeze `cb5fe635…` intacto.
  Checkpoint: [[artifacts/results/m03_lineage_022_maximum_breadth_checkpoint|Lineage-022 checkpoint]].

## 2026-08-02 — corrección: la concentración está en el sizing, no en la señal

- El checkpoint de Lineage-022 concluyó "dependencia temporal de régimen". Una
  medición directa lo corrige; la entrada anterior se conserva.
- IC de toda la sección cruzada: indistinguible de cero en los cinco años y
  negativo en 2021. Pero el spread top-4 menos bottom-4 —la apuesta real— es
  **positivo en los cinco años**: +206 bp por quincena en el sample completo,
  **+212 bp excluyendo 2023** y +185 bp en 2023 mismo.
- Por tanto la señal **no** está concentrada en 2023; la concentración del PnL se
  introduce aguas abajo, por sizing de notional constante interactuando con
  volatilidad realizada variable. Eso es reparable sin tocar la señal, a
  diferencia de una decadencia de señal, que cerraría la familia.
- El edge vive en las colas, no en la sección cruzada: explica mecánicamente por
  qué [[Lineage 022 - Maximum Breadth Momentum]] perdió 12.6% de retorno al
  diluir una apuesta de cola con un centro sin información. El diseño top-k era
  correcto.
- El overlay captura estructura condicional real: +305 bp en risk-on contra +144
  bp en risk-off; la crítica sobre su procedencia TRAIN sigue en pie.
- Límite honesto: t = 1.54 con ~121 observaciones efectivas no es significancia.
  El edge es **estable entre años**, no grande ni probado. No cambia el poder
  13.7% del gate ni promueve nada. Checkpoint:
  [[artifacts/results/m03_momentum_signal_ic_diagnostic_checkpoint|diagnóstico IC del momentum]].

## 2026-08-02 — Lineage-023 cerrada; el carry sí diversifica, el gate lo castiga

- Una atribución de exposición mostró que el overlay binario mueve el gross
  desplegado 3.15x entre años, pero 2023 fue además el año más eficiente (43.4%
  sobre exposición). Con exposición constante su cuota bajaría sólo de 53.1% a
  ~37.8%. El overlay además suprimió 2021, que rindió 27.4% sobre exposición
  estando al mínimo el 98.1% de los días.
- Se **rechazó** el sizing por volatilidad inversa antes de probarlo: movería
  capital hacia periodos de alta volatilidad, donde el tail spread es +144 bp
  contra +305 bp. Se rechazó también retunear el umbral 60%.
- Contrato `286cd119…` predeclarado y commiteado antes de calcular nada. Cuatro
  mecanismos declarados antes de medir ninguno; ninguno podía descartarse después.
- Standalone: `XS_MOM` +$33,965 (Sharpe 1.150), `XS_REV` **−$23,028** (Sharpe
  −1.909), `XS_CARRY` +$21,865 (0.685), `TS_MOM` +$37,484 (0.574). La reversión a
  un día no sobrevive costes en perpetuos.
- La mezcla quedó `NO_PASS`: 1.50% anual, Sharpe 0.459. **Error de especificación
  propio**: la parimetría 1/vol asigna por volatilidad y no por convicción, y
  `XS_REV` era el menos volátil, así que recibió 50.7% del presupuesto de riesgo.
  La regla de no-descarte funcionó como se diseñó e impidió cherry-picking.
- **Hallazgo durable:** `XS_CARRY` es ortogonal al momentum de precio (+0.104 con
  `XS_MOM`, +0.004 con `TS_MOM`). El √k estaba disponible; falló la asignación,
  no la premisa.
- Diagnóstico **post-hoc y no promovible**: un libro `XS_MOM`+`XS_CARRY` a
  notional igual baja el DD de 8.37% a 5.04%, elimina casi toda la decadencia de
  capacidad ($1m 7.24%) y baja la cuota de 2023 a 40.1%. Pero bajo el gate
  congelado es **peor**: poder 6.0% contra 13.7%, porque la retención zero-funding
  cae a 45.3% de las ventanas y la concentración empeora. Parte sustancial de ese
  alpha aparente es ingreso de funding, no alpha de precio.
- **El gate congelado detectó lo que mis cinco criterios simples no vieron.** Es
  evidencia a favor de dejar `cb5fe635…` intacto y contra la re-especificación que
  yo mismo propuse y rechacé. Checkpoint:
  [[artifacts/results/m03_lineage_023_multi_mechanism_checkpoint|Lineage-023 checkpoint]].

## 2026-08-02 — beta refutada, sesgo de selección confirmado, búsqueda detenida

- Se probó que el libro dólar-neutral pudiera esconder beta larga: **refutado**.
  Beta $128 contra una cartera equiponderada negociable (0.1% del capital, t=0.69,
  R² 0.03%) y $345 contra BTC (t=1.39). El spread de beta *ex ante* es negativo.
  En 2021 el mercado rindió +353.9% y la estrategia ganó $3,617; en 2022 cayó
  81.3% y ganó +$2,016. La hipótesis era propia y estaba equivocada.
- Corrección metodológica: la serie de mercado del overlay es la mediana de
  retornos **logarítmicos**, válida para dispersión pero dominada por arrastre de
  volatilidad en nivel. La primera versión del diagnóstico regresaba contra ella y
  se descartó antes de concluir.
- **Sesgo de selección cuantificado por primera vez.** L021 sobrevivió a 23
  lineages. Sharpe 1.153 sobre 4.67 años da t=2.49; ajustado por mejor-de-K el p
  es 0.062 con K=10, **0.137 con K=23** y 0.272 con K=50. Para cruzar el 5% con
  K=23 harían falta **6.1 años de datos limpios**; el holdout público sin consumir
  son **0.42 años**.
- **Propiedad estructural nunca registrada:** cada lineage adicional sube K y por
  tanto la barra que su propio superviviente debe cruzar. La búsqueda se
  autoderrota; su valor esperado desde aquí es negativo. Las lineages 022 y 023
  son ejemplos trabajados: honestas, ejecutadas, cerradas, y ambas subieron K.
- Estado cambia a `SEARCH_TERMINATED_AWAITING_FORWARD_EVIDENCE_AUTHORIZATION`. La
  única fuente restante de datos limpios es el tiempo hacia adelante. No se inició
  ningún proceso persistente ni se pidió capital. Checkpoint:
  [[artifacts/results/m03_search_termination_analysis|análisis de terminación de la búsqueda]].

## 2026-08-02 — retirada de la terminación; Lineage-024 supera a L021

- **Se retiran dos conclusiones propias.** La primera, que toda búsqueda adicional
  tenía valor esperado negativo: trataba 23 lineages correlacionadas como intentos
  independientes. El White reality check con bootstrap estacionario mide **34.4
  intentos independientes efectivos sobre 144 celdas**, así que la correlación
  absorbe tres cuartas partes de una búsqueda y el K=23 aplicado a L021 estaba
  igualmente inflado. La segunda, que el panel estaba agotado.
- `execution_open` y `execution_quote_volume` llevan 16 barras de 15 minutos por
  símbolo y día que 23 lineages usaron sólo para ejecutar. La reversión transversal
  a 15 minutos tiene **IC t = −30.3** y no es rebote, pero su spread bruto es
  **1.92 bp contra 16 bp** de coste taker. Estadísticamente aplastante,
  económicamente muerta, y no cosechable sin bid/ask que este panel no tiene.
- Eso motivó **mapear la economía por horizonte**, algo que nadie había dibujado:
  malla causal de 144 celdas con la señal terminando un día antes del fill. Las
  celdas de lookback corto colapsaron como debe hacer el rebote; el ridge no. Está
  en **lookback 14–28 con holds 1–10** y domina la esquina 7/14 donde se sentaron
  las 23 lineages.
- **[[Lineage 024 - Horizon Ridge]] pasó 20/20 floors** cambiando dos enteros:
  lookback 7→14, hold 14→5. Baseline $45,711 (9.79%) contra $33,996 (7.28%),
  Sharpe 1.189 contra 1.153, DD 7.08% contra 8.37%, inversión −$56,864. Es el
  **primer candidato cuya mediana de ventana 154d (5.07%) y ex-mejor-año (5.73%)
  cruzan ambos el 5%**. La predicción se cumplió: rotación nominal 2.8× pero real
  sólo 1.6×, porque una señal estable deja que el neteo cancele el resto.
- Costes honestos: a $1m adverse es peor (4.84% contra 5.13%, DD 10.21%); 2023
  sigue en 54.0%; y **el poder del gate no mejora** (13.6% contra 13.7%). Una
  estrategia 34% mejor no vuelve informativo el gate 2026H1 — eso es evidencia
  sobre el instrumento.
- Estado `LINEAGE_024_DEVELOPMENT_PASS_STANDING_CANDIDATE`. TRAIN-selected, igual
  que el overlay de L021; reality check p=0.187. El freeze `cb5fe635…` nombra a
  L021 y **no** se redirige. Checkpoint:
  [[artifacts/results/m03_lineage_024_horizon_ridge_checkpoint|Lineage-024 checkpoint]].

## 2026-08-02 — MISSION-06 integrada; auditoría causal y reality check corregido

- MISSION-06 queda integrada como delta durable en `CLAUDE.md`, `AGENTS.md` y
  [[Missions]] sin duplicar su texto. Cambio material: **§7 amplía los límites de
  autoridad** — Binance Demo/Testnet reversible y procesos persistentes de
  recolección read-only, replay prospectivo o shadow quedan autorizados por
  criterio del agente, sin capital real ni mainnet.
- Se resolvieron contradicciones de estado: ambas autoridades declaraban
  `SEARCH_TERMINATED`, p=0.137 y valor esperado negativo; `AGENTS.md` y `CLAUDE.md`
  seguían con `reproduction = PENDING`. Corregidas simétricamente. La colisión del
  identificador Lineage-024 se resolvió: el ID pertenece **sólo** al horizon ridge
  (contrato `0ba606fd…`); la propuesta de combinación ciega nunca tuvo ID.
- **§8.2 tenía razón y era un bug real.** El motor dimensionaba cada slice contra
  el volumen de esa misma barra, desconocido hasta su cierre. Lo grave no era el
  PnL sino que la participación se medía contra el mismo volumen, dejando
  `one_million_zero_capacity_breaches` como **tautología incapaz de fallar**.
  Corregido a mediana causal por índice de slice con llenado acotado por lo
  impreso. **Económicamente inerte**: PnL idéntico, participación 2%, 0 breaches.
  El cuello real es el bound de tamaño de posición, no el cap de participación.
- **§8.5 también tenía razón.** El primer reality check usaba un proxy que
  subcobra la alta rotación y **misrankea** (ponía H=1 primero; el motor lo deja en
  6.18% y 0.93% a $1m). Recalculado sobre las series del motor promovible:
  p única 0.0025, **reality check 0.0295**, 12 intentos efectivos de 20, y cota
  conservadora **0.083** cargando el mapa de scouting. El 0.187 estaba adherido al
  objeto equivocado, y L024 queda mejor evidenciada de lo que se había publicado.
- Checkpoint: [[artifacts/results/m03_mission06_causal_audit_checkpoint|auditoría causal y reality check]].

## 2026-08-02 — el floor de drawdown se satisface por suerte

- El presupuesto de riesgo nunca se re-derivó: el gross 0.50 se heredó de L018.
  Subirlo al máximo que pasa los 20 floors da 0.70 y **13.28% anual** con DD
  9.99%. Parecía retorno gratis.
- **Es incorrecto y la hipótesis queda retirada.** El floor prueba el máximo de
  *una* trayectoria realizada, que subestima la distribución. Bootstrap
  estacionario con bloques de 20 días: al gross **congelado y sin cambiar**, L024
  tiene **30.6%** de probabilidad de romper el 10% en cinco años y L021 **20.6%**.
  A gross 0.70 sería 71.8%.
- **Todo candidato promovido por este proyecto cruzó el floor de drawdown en una
  trayectoria mientras cargaba entre 1/5 y 1/3 de violarlo en operación.** Es un
  defecto de gobernanza, no de un candidato concreto.
- Puntos de operación honestos bajo la regla predeclarada p95 ≤ 10%: L021 gross
  0.35 → **5.12%**; L024 gross 0.30 → **6.13%**. Los retornos titulares estaban
  sobreestimados 30–37%. **La ventaja de [[Lineage 024 - Horizon Ridge]] sobrevive
  y se refuerza**: a riesgo igualado rinde 20% más que L021 con menor p95 DD y
  mayor Sharpe.
- Dos de los veinte floors no prueban lo que dicen: `one_million_zero_capacity_breaches`
  es tautológico y `maximum_drawdown_fraction` prueba una realización. No se
  modifica ninguno; reformular un floor congelado es gobernanza. Checkpoint:
  [[artifacts/results/m03_drawdown_budget_is_satisfied_by_luck|el floor de drawdown se satisface por suerte]].

## 2026-08-02 — el screening industrial no funciona sobre este panel

- Se abandonó artesanar una lineage 25 y se construyó una fábrica: **18 familias
  de señal × 5 lookbacks = 90 configuraciones**, todas causales y con racional
  económico *ex ante*, usando `high`, `low`, `quote_volume`, barras intradía y
  funding, que 24 lineages nunca habían usado como predictores.
- `RANGE_POS` encabezó con Sharpe proxy 1.220 contra 0.848 del momentum crudo, y
  en el motor completo dio **11.10% con Sharpe 1.623** y gross honesto 0.40 →
  **9.10% anual**. Habría sido el mejor candidato del proyecto.
- **No sobrevive.** Reality check sobre el screen: **p = 0.3237**, con 70.9
  intentos independientes efectivos de 90 — las familias son mucho menos
  correlacionadas de lo que supuse, así que el screen gastó casi todo su
  presupuesto de pruebas múltiples.
- **La validación walk-forward lo cierra.** Seleccionando sólo con 2020–2022 y
  evaluando en 2023–2024, la elección **ciega** del screen (`DISTANCE_HIGH` L=60)
  rinde **−0.252 OOS** mientras el control incumbente (`MOM` L=28) rinde **+0.497
  (+12.74%)**. La correlación rango in-sample vs OOS sobre las 90 configuraciones
  es **−0.016** y sólo 45 de 90 tienen OOS positivo, con media −0.040. El Sharpe
  in-sample no informa del OOS en este panel.
- `RANGE_POS_28` sí sobrevive OOS (+0.953), pero era rango 2: ninguna regla ciega
  lo habría elegido. **Retirado; no es candidato.**
- Pista registrada sin reclamarla como evidencia: las familias con forma de
  tendencia tienen media OOS positiva y `DISTANCE_HIGH` —un **nivel**, no una
  tendencia normalizada— es la única claramente mala y la que el screen eligió.
  `MOM_RISK_ADJ` L=14 tiene el mayor OOS de todo (+1.178) y `MOM` L=14, el
  lookback de [[Lineage 024 - Horizon Ridge]], el mejor de su familia (+0.993).
- **No repetir screening amplio sobre este panel.** [[Lineage 024 - Horizon Ridge]]
  sigue vigente sin cambios. Checkpoint:
  [[artifacts/results/m03_signal_factory_screening_does_not_work|el screening industrial no funciona]].

## 2026-08-02 — walk-forward del horizonte: la familia es la alpha

- Se aplicó al mapa de horizontes —mi propio hallazgo— el mismo estándar que
  retiró RANGE_POS, y sobre el **motor completo**, no el proxy.
- **Sí generaliza:** correlación in/out **+0.454** contra −0.016 del screen de
  señales, **19/20** configuraciones con OOS positivo contra 45/90, y la elección
  ciega rinde **+1.293 (+13.28% anual)** en vez de perder dinero.
- **Pero el ranking interno casi no tiene habilidad:** top-5 contra el resto es
  +0.056 hacia adelante y +0.039 en el split inverso. Elegir el horizonte compra
  cuatro centésimas de Sharpe.
- **Lo robusto es la familia:** media Sharpe +0.715 con **20/20 positivas en
  2020-22** y +1.132 con 19/20 en 2023-24. Es la evidencia más fuerte del proyecto
  para su mecanismo central, y salió de testear lo ya construido. Confound
  declarado: la ventana tardía es +0.417 Sharpe más rica.
- **Revisión de [[Lineage 024 - Horizon Ridge]]:** por ventana empata con L021 en
  Sharpe (1.194 contra 1.151 de media) aunque gana en retorno OOS (15.27% contra
  11.97%). Es una configuración modestamente mejor de la misma familia, **no una
  estrategia materialmente mejor**; la brecha in-sample la sobreestimaba.
## 2026-08-02 — microestructura: el modelo de costes y liquidez, validado

- Se adquirieron archivos públicos `bookDepth` y `bookTicker` de Binance Vision
  (2023-06, read-only, sin autenticación): **186 archivos, 587.7 MB, 185
  verificados por checksum**. Sin credenciales, cuenta, órdenes ni mainnet.
- **Liquidez conservadora:** dentro del 1% del mid, en la ventana 00:30–04:15 UTC,
  cada leg es a lo sumo **1.23%** de la profundidad del percentil-5 a $100k. A $1m
  sólo TRBUSDT supera el 10% (12.31%), y repartido en 16 slices queda en ~0.8%.
  Las afirmaciones de capacidad sobreviven al contacto con libros reales.
- **Spread conservador salvo dos nombres:** BTCUSDT **0.019 bp** contra 1 bp
  cobrado (53× de sobrecargo), SOLUSDT 0.242, KAVAUSDT 0.500, FTMUSDT 1.587,
  **TRBUSDT 4.325**. Además el motor cobra 5.5 bp de fee taker cuando el preflight
  Demo registró 4 bp en tier 0.
- **Ambas validaciones favorecen al candidato**: la economía está si acaso
  subestimada. Cautela compositiva: FTMUSDT y TRBUSDT son justo donde el modelo
  subcobra y ambos figuran entre los mayores contribuyentes de PnL.
- La reversión intradía queda **peor**: sin spread que capturar (0.019 bp en BTC),
  el edge de 1.92 bp tendría que sobrevivir 4 bp de fee maker. Línea cerrada.
  Checkpoint: [[artifacts/results/m03_cost_and_liquidity_model_validated_against_real_books|costes y liquidez validados]].

## 2026-08-02 — política online, y la prueba ciega que valida L028

- La crítica al proceso artesanal era justa y L028 tenía una debilidad real más allá
  de lo que declaraba: su tabla `3/10/flat` se **leyó del sample completo y se aplicó
  a ese mismo sample**. Se construyó el aparato honesto: `claude_adaptive_policy.py`
  reajusta la política estado-acción usando **sólo días anteriores a t**, así que el
  out-of-sample lo es para el **procedimiento**. El criterio es edge por día **neto
  de rotación**, que habría rechazado el hold 1 de L027 sin necesitar el fallo.
- **Cero de cinco políticas online superan la tabla manual** (mejor: 8.13% y Sharpe
  1.216 contra 11.54% y 1.532; a riesgo igualado 6.53% contra 9.24%). Dos lecturas
  opuestas eran posibles y elegir por conveniencia habría sido deshonesto.
- **La prueba discriminante valida L028.** Ajustando la tabla **sólo con 2020-2022**,
  ciega a la ventana de test, recomienda **exactamente lo mismo** que el sample
  completo: `{bajo 0, medio 5, alto 3}`. El mapeo es estable, no algo que la versión
  completa supiera. Es la validación más fuerte que ha recibido cualquier candidato:
  todos los overlays y horizontes previos fueron TRAIN-selected sin poder demostrar
  que la selección se habría hecho a ciegas; este sí puede.
- **El componente frágil queda con precio.** El brazo alto es 3 en las tres ventanas;
  el medio es 5 / 5 / **flat**. Verifiqué la sospecha de que el 10 salió del cuadro
  bruto: en el motor es falsa, mid=10 gana en Sharpe, $1m adverse y riesgo igualado.
  Pero **mid=0 —sólo el tercio de alta dispersión— da el DD más bajo (5.68%) y el
  mejor walk-forward tardío (1.891)** sin depender del brazo inestable, a cambio de
  7.72%. El trade queda cuantificado: **9.24% con dependencia de régimen o 7.72%
  sin ninguna.**
- Negativo honesto: el aprendizaje de política online no supera una tabla estable a
  este tamaño de muestra — nueve estados sobre cinco años son ~56 observaciones cada
  uno. Mismo muro que el screen de noventa configuraciones. Checkpoint:
  [[artifacts/results/m03_adaptive_policy_and_table_stability_checkpoint|política online y estabilidad de la tabla]].

## 2026-08-02 — el horizonte debe depender del estado: L027 falla, L028 es el candidato

- Se preguntó al estado idiosincrático lo que L026 no usó. **Signo:** sólo una celda
  conjunta es negativa y consistente entre ventanas (idio bajo por vol alta, −46 bp,
  n=278); real pero pequeña, no perseguida. **Persistencia:** autocorrelación 0.98 a
  1 día y 0.764 a 10, así que el estado es anticipable y condicionar no es
  look-ahead. **Duración:** 58.9 bp por día a h1 en idio alto decayendo a 26.4 en
  h21; máximo en h10 en idio medio; **negativo pasado h2** en idio bajo.
- **Todos los barridos de horizonte del proyecto variaron un hold FIJO.** Un hold
  dependiente del estado nunca se había probado.
- **[[Lineage 027 - State Hold Fast Arm]] cerrada `NO_PASS`, donde su contrato dijo.**
  Con brazo alto = 1 alcanzó Sharpe 1.430 a $100k pero rompió el floor de drawdown
  (10.63%) y **perdió dinero a $1m adverse** (−1.72%, DD 33.23%). El contrato había
  registrado antes de correr que rotar el libro a diario a escala era el modo de
  fallo más probable.
- **[[Lineage 028 - State Dependent Hold]] pasa 20/20 y es el candidato vigente.** La
  tabla por día daba el trade: 50.6 bp a h3 contra 58.9 a h1, un tercio de la
  rotación. Baseline **11.54%**, **Sharpe 1.532**, PF 1.358, DD 8.77%, y **$1m 9.02%
  con adverse 5.54%** — los dos floors que mataron a L027 pasan con margen. El
  turnover **baja** a $9.2M contra $10.2M.
- **A riesgo igualado: L021 5.12%, L024 6.13%, L026 7.08%, L028 9.24%** con Sharpe
  1.534 y p95 DD 8.86%. **+30.5% sobre L026 y +80% sobre L021**, con mayor Sharpe y
  menor drawdown. Walk-forward mejora en **ambas** ventanas: 1.419 y 1.720.
- Efectos no buscados: la **escala mejora** ($1m 9.02% contra 6.35%) y la
  **concentración temporal también** — 2023 cae de 54% a 44.7% y 2021 sube de $4,260
  a $10,171. Es la concentración que ni breadth ni carry pudieron mover.
- Coste declarado: el tercio de baja dispersión está plano 734 de 1,826 días y el
  **DD a $1m adverse es 15.44%**, mayor que en cualquier candidato previo — el
  obstáculo más claro para operar a tamaño. TRAIN-informed en tres rondas.
  Checkpoint:
  [[artifacts/results/m03_lineage_028_state_dependent_hold_checkpoint|Lineage-028 checkpoint]].

## 2026-08-02 — volatilidad como información: L025 falla, L026 pasa y es el candidato

- El usuario mantuvo el sello 2026H1 y declinó la excepción TradFi; cross-asset
  queda documentado como oportunidad futura. Alcance: futuros cripto de Binance.
- **Mapa condicional del edge.** El tail spread realizado a 5 días tiene media 101 bp
  y desviación **796 bp**, con `E[x²]/E[x] = 6,378 bp` contra 101 bp del sizing
  constante. Se mapearon 10 condicionadores causales exigiendo transferencia de
  signo walk-forward; sobrevivieron **IDIO_SHARE** (monotonía 0.97, gap OOS +503 bp),
  LIQUIDITY_STATE y MKT_VOL. La disciplina atrapó dos impostores: SPREAD_WIDTH y
  DISPERSION son monótonos in-sample pero su signo no transfiere.
- **[[Lineage 025 - Conviction Sizing]] cerrada `NO_PASS`.** El sizing continuo
  perdió contra el overlay binario crudo a exposición igualada (Sharpe 1.035 contra
  1.189) y a riesgo igualado (5.32% contra 6.13%). Dos errores propios registrados:
  preservé el gross medio contra el nominal 0.5 en vez del efectivo 0.539 de L024,
  así que la primera corrida llevaba doble exposición; y mi explicación mecánica era
  falsa — el ratio media/desviación **no** es plano (IDIO_SHARE va 0.002 → 0.211,
  monotonía 0.95). Falló por construcción, no por premisa.
- **[[Lineage 026 - Idiosyncratic Gate]] pasa 20/20 y es el candidato vigente.** La
  intervención opuesta: el quintil inferior de share idiosincrático tiene edge
  ajustado por riesgo de **0.002**, así que **no se opera ahí**; sin añadir leverage.
  Sharpe **1.222** contra 1.189, PF 1.262, **16/19 trimestres contra 15**, 305 días
  en flat. **El Sharpe walk-forward mejora en ambas ventanas en los cuatro umbrales
  probados** — el estándar que retiró RANGE_POS y cerró L025, y la primera
  intervención que lo pasa.
- **A riesgo igualado: L021 5.12%, L024 6.13%, L026 7.08%** — +15.5% sobre L024 y
  +38% sobre L021, por un Sharpe mayor que soporta más gross dentro del mismo
  presupuesto de drawdown.
- Coste declarado: el gate hace al sistema dependiente de la dispersión transversal
  y 2022 cae de $3,053 a **$588**, porque un bear correlacionado es justo cuando se
  para. Estado epistémico TRAIN-informed en dos rondas. Checkpoint:
  [[artifacts/results/m03_lineage_026_idiosyncratic_gate_checkpoint|Lineage-026 checkpoint]].

## 2026-08-02 — cross-asset encontrado, liquido, diversificador y bloqueado por el sello

- Binance USD-M corre un `contractType` nunca mirado: **`TRADIFI_PERPETUAL`**, 151
  contratos — 8 materias primas, **131 acciones US**, 7 de Hong Kong, 3 de Corea y
  2 pre-market (ANTHROPICUSDT, OPENAIUSDT), en el mismo venue y settlement. Un
  filtro por `contractType == "PERPETUAL"` los ocultaba.
- **Los dos screens baratos pasan**, medidos sólo con julio 2026 post-sello.
  Liquidez: materias primas $117.7M y acciones coreanas $123.5M de volumen diario
  mediano, **más líquidas que la cripto mediana** ($2.10M). Diversificación contra
  el factor cripto: **EQUITY 0.298** y PREMARKET 0.172 frente a **0.528** de cripto
  contra sí misma. Límite: 31 días de un mes; la correlación es indicativa.
- **Gate humano real.** Todos se onboardearon entre 2025-12-11 y 2026-06-22, así que
  la historia fuera del sello es un mes pre-sello (sólo XAUUSDT) más un mes
  post-sello. La vía queda bloqueada hasta ~mediados de 2027 salvo que se autorice
  adquirir 2026H1 **sólo para `TRADIFI_PERPETUAL`** — ninguno de los 151 está en el
  array de 40 símbolos del freeze.
- Argumento en contra declarado, no enterrado: estudiar 2026H1 enseña el régimen
  macro y la correlación de 0.298 implica algo de información sobre cripto en esa
  ventana. La pregunta más aguda es si el holdout cripto merece preservarse con
  poder medido de 13.6%. **Nada dentro del sello fue tocado.** Checkpoint:
  [[artifacts/results/m03_tradfi_cross_asset_found_and_blocked|cross-asset encontrado y bloqueado]].

## 2026-08-02 — breadth refutada, log prospectivo arrancado, cripto ya no es el universo

- Se adquirió el **universo público completo**: 9,706 archivos, todos verificados
  por checksum, 0 mismatches. Panel de **1,827 días × 396 símbolos**, media 158.2
  vivos por día contra 18.17 del panel de 40 — 8.7× la amplitud bruta.
- **La hipótesis de breadth queda refutada.** Con selectividad constante el Sharpe
  sube hasta N≈60 (0.567) y luego **colapsa** a 0.210 en N=250, entregando el
  **14%** de lo que predice √(N/20) y volviéndose **negativo out-of-sample**
  (−0.285 en 2023-24). Con 4 legs fijos es plano. Los símbolos 60–396 son más
  delgados, más correlacionados con los mayores y con IC más débil: breadth
  contado en tickers no es breadth contado en apuestas independientes.
- **Validación inesperada:** el óptimo está en 40–60 símbolos, esencialmente donde
  el proyecto ya estaba. El panel de 40 cae cerca del pico de la curva.
- **Log de predicción prospectiva ARRANCADO.** Primera entrada comprometida para
  **2026-08-03** (largo ETH/BNB/AAVE/UNI, corto ZEC/NEAR/DOT/XLM, risk-on), cadena
  íntegra. Usa sólo julio 2026 en adelante: el sello 2026H1 termina en 2026-07-01
  **exclusivo** y la ventana de 28 días arranca en 2026-07-03. **2026-01..06 no fue
  tocado.** El lag de 3 días queda declarado en la entrada (`matches_candidate_lag
  = false`) porque el archivo del 08-02 no estaba publicado; en régimen será 1.
- **Descubrimiento que obligó a corregir la regla de universo:** rankear las 801
  perps por liquidez **ya no selecciona cripto**. Binance USD-M lista ahora
  perpetuos de materias primas e índices, y el top-20 devolvió **XAGUSDT, CLUSDT,
  BZUSDT y SOXLUSDT**. La primera entrada del log se descartó y la cadena se
  reinició contra el panel congelado — inicialización, no revisión de evidencia.
- **Reformula la idea de breadth en vez de cerrarla:** existe hoy un universo
  genuinamente diversificador en el mismo venue y en otra clase de activo, que es
  justo la diversificación de mecanismos no correlacionados que
  [[Lineage 023 - Multi Mechanism Book]] buscó sin éxito dentro de cripto. Línea
  nueva, exige contrato propio, no iniciada. Checkpoint:
  [[artifacts/results/m03_breadth_from_new_symbols_is_refuted|más símbolos no es más breadth]].

## 2026-08-02 — walk-forward del horizonte (continuación)

- **Síntesis de la sesión:** veinticuatro lineages de búsqueda de configuración
  han estado optimizando ruido sobre un mecanismo modesto pero genuino que vale
  ~6% anual con presupuesto de drawdown realmente controlado. Las palancas que
  quedan exigen **datos nuevos** —bid/ask para la reversión intradía de t=−30.3—,
  **recolección prospectiva** o **más venues y símbolos**. Checkpoint:
  [[artifacts/results/m03_horizon_walk_forward_the_family_is_the_alpha|la familia es la alpha]].

## 2026-08-03 — MISSION-07: el frente operativo se abrió

- **`RUNTIME SHADOW PERSISTENTE CORRIENDO`.** `runtime/` opera el candidato
  live-eligible contra datos públicos post-sello reales: señal causal, libro
  objetivo, ciclo de vida de órdenes, fills parciales, cancelaciones, salidas por
  gap, prevención de duplicados, recuperación desde el ledger, reconciliación de
  tres vistas de posición, kill switch, límites fail-closed y logging encadenado.
  Tarea programada diaria; ya corrió bajo el planificador con resultado 0. La
  decisión de diseño que más importa: **comparte el motor del backtest** en vez de
  reimplementarlo, así una divergencia es evidencia sobre el venue y no sobre dos
  bases de código. Página: [[Prospective Runtime]].
- **`FALLO ABIERTO` en el motor, encontrado por correrlo hacia adelante.** Durante
  el warmup de 28 días del overlay la volatilidad es NaN y la rama risk-off está
  guardada por `isfinite`, así que el libro operaba a gross completo con el control
  inerte. Corregido detrás de `overlay_fail_closed`, por defecto apagado. El primer
  tick daba +$255.69 y era artefacto de esto; corregido, **−$180.17** en dos días,
  que no significan nada estadísticamente. Se reporta el número desfavorable.
- **Tres cosas que nadie había medido, y las tres favorecen al candidato.** El
  modelo de 16 slices **sí** sobrevive los filtros reales del venue a $100k (error
  de notional mediano 0.007%); la fee real es **4.0 bp** contra 5.5 cobrados, así
  que la economía está **subestimada 0.235 pp/año**; y el lag estructural de 2 días
  del archivo público es exactamente el floor `DELAYED_SIGNAL` que el candidato ya
  pasa (8.55% → 7.52%). El supuesto de fee no se baja, se precia.
- **`NO_GO` para micro-canario, y el bloqueo es tamaño.** Demo tiene $4,996.30 y
  `canTrade: false`; a ese balance la orden hija es $3.12 y el venue la rechaza en
  37 de 37 símbolos. Routing completo de 16 slices exige $80,000 con BTCUSDT,
  $8,000 sin él. Lo que no cambiaría la decisión: más backtesting.
- **[[Lineage 029 - Dispersion Conditional Overlay]] cerrada `NO_PASS`**, con cuatro
  especificaciones y **cero parámetros libres nuevos**. **S2 cierra la palanca que
  este proyecto arrastraba desde tres lineages: el overlay es load-bearing** —
  borrarlo deja ningún gross dentro del presupuesto de drawdown. **El placebo S3
  pierde decisivamente**, así que el mecanismo de MISSION-07 §7 es real: la
  volatilidad sólo es tóxica sin dispersión. **S1 pasó la métrica primaria y no se
  promueve** (10.25% a riesgo igualado, 2023 de 44.8% a 27.5%, $1m adverse de
  5.24%/10.94% a 7.13%/8.35%) porque su Sharpe walk-forward temprano cayó y la
  mejora parcial estaba predeclarada como fallo. Mi instrumento confirmatorio era
  Sharpe mientras la tesis de S1 es que el Sharpe malprecia la volatilidad al alza;
  **no lo reescribí después de ver el resultado**. Va al registro forward como
  competidor declarado.
- **El warmup de 281 días del estado es irreducible, medido.** Cortes absolutos de
  TRAIN acuerdan en 65.7% de los días y hunden la ventana temprana; ninguna ventana
  de percentil más corta sobrevive (63d da Sharpe 0.980 contra 1.532). Mecanismo: la
  autocorrelación del estado es 0.98 a un día, así que una ventana corta diferencia
  la variación lenta que lleva la señal. **L028 no es live-eligible hasta ~2027-04.**
  Fragilidad nueva registrada: su Sharpe recorre 0.980–1.532 sobre seis valores
  razonables de un entero que nadie eligió deliberadamente.

## 2026-08-03 — MISSION-07 segunda ronda: el panel intradía

- **`6.27M barras adquiridas`.** 1827 días × 40 símbolos × 96 barras de 15 minutos para
  las fechas exactas de TRAIN, públicas y verificadas por checksum. Traen **order flow
  firmado** (`taker_buy_quote_volume`) y **separación de saltos** (varianza realizada
  contra variación bipotencia), ninguno de los cuales un cierre diario puede expresar.
  Ventanas prohibidas refusadas en código. Página:
  [[Intraday Panel and Expectancy]].
- **Lineage-030 `NO_PASS` en 5/5: el modelo gana como señal y pierde como libro.** IC
  **+0.0291 (t=2.14)** contra +0.0178 del momentum, con acuerdo de signo **1.00** en los
  69 refits — no es ruido. A través del motor: 1.79% a 6.80% contra 9.64% del control.
  **El hallazgo que lo explica: maximizar el IC transversal es el objetivo equivocado
  para un libro de colas.** El ridge minimiza error sobre 20 nombres; el libro opera 8.
- **La regla de universo vale 2.41 pp/año y nadie la había preciado.** El panel congelado
  es el **top 20 por liquidez, refrescado mensualmente**. La regla permisiva admite 35.3
  nombres/día con mediana de volumen $40m contra $249m, y cuesta 2.41 pp de retorno y
  0.61 de Sharpe. Y explica L030: su segundo coeficiente mayor era `TURNOVER_LOG` en
  **−0.068**, es decir **cargaba una prima de iliquidez que no puede cosechar**.
- **Lineage-031 `NO_PASS`, dos hallazgos durables.** La construcción reconcilia con la
  caché congelada a **2×10⁻⁸**. **00:30 UTC es la mejor de cinco ventanas** (8.55% contra
  7.31% a las 16:30) y el alpha decae **−0.0703 pp/hora, R² 0.894** — extrapolado a 24h
  son 1.69 pp contra los 1.03 pp medidos del lag de 2 días del archivo: **mismo mecanismo,
  dos mediciones independientes**. Trece lineages heredaron esa ventana sin examinarla y
  heredaron la mejor.
- **`FRECUENCIA REFUTADA`**, que era la petición central del mandato. Correlación del PnL
  diario entre horarios **0.968–0.995, cero de diez pares bajo 0.6**: dos entradas son la
  misma apuesta dos veces. Doblar el rebalanceo doblaría la rotación sin comprar
  diversificación. Mayor frecuencia exige una señal genuinamente más rápida, y la única de
  este panel sigue a factor 4 de su coste.
- **Dos defectos del runtime y una retractación.** El settlement usaba la regla de universo
  permisiva mientras el intent aplicaba el top-20, y el intent tenía el mismo fallo-abierto
  del overlay que ya había corregido en el settlement. Corregidos ambos. **Los −$180.17 de
  dos días quedan retractados**: se produjeron con el universo equivocado. El warmup real
  de L024 sube de 29 a **49 días**, así que con 31 días post-sello ningún candidato es
  elegible y el runtime lo dice en vez de operar. Primer día liquidable ~2026-08-21.

## 2026-08-03 — MISSION-07 tercera ronda: el pivote a BTC

- **`UNIVERSO DE EJECUCIÓN SEPARADO DEL DE INFORMACIÓN`**, como se instruyó. Ejecución =
  BTCUSDT; información = los 40 nombres como sensores causales del estado de BTC. **No es
  una reducción de L028**: un rank transversal no existe con un instrumento, así que la
  arquitectura es de series temporales y microestructura desde cero. Página:
  [[BTC Execution Universe]].
- **Tres sensores nuevos adquiridos**, ninguno presente antes en el repo: `metrics`
  (open interest a 5m + ratio long/short de top-traders por tamaño de posición),
  `premiumIndexKlines` (basis del perpetuo) y `fundingRate` (funding exacto a 8h). 3016
  objetos verificados por checksum. **Las liquidaciones no están archivadas
  públicamente** (404 en toda fecha), así que el cuarto sensor del mandato no existe y la
  sustitución por funding + posicionamiento se declara.
- **Lineage-032 `NO_PASS` en 3/3 variantes.** A igual presupuesto de p95 drawdown:
  buy-and-hold 1.16% (alpha −0.39%, t −18, que es el control de cordura correcto — es
  beta puro más arrastre); trend long/flat de 100d **2.95%**; el mejor modelo 2.69%.
  **Cincuenta y nueve features dan alpha indistinguible de un cruce de media móvil, y
  ambos de cero** (t +0.80 contra +0.83).
- **La magnitud no informa.** El decil superior de predicciones realiza retornos
  **menores** que el inferior. La petición arquitectónica central del mandato —dimensionar
  por magnitud y confianza— **no está sustentada** en este instrumento y muestra.
- **El lado corto empeora todo**, como su contrato predijo: 1.06% contra 2.69% con peor
  drawdown. Una sola tendencia alcista no sostiene un sleeve corto ajustado sobre ella.
- **Pero los features son coherentes y estables**: `BREADTH_MA21` −0.302 con acuerdo de
  signo 1.00 (la amplitud amplia predice retornos **menores** — los extremos marcan
  euforia), `FUNDING_21` −0.254 signo 1.00 (crowding de libro de texto), `TOPTRADER_LS`
  −0.165 (incluso el dinero listo es contrario). **Existencia de señal y viabilidad
  económica son afirmaciones distintas.**
- **`EL HALLAZGO QUE SOBREVIVE`: el poder predictivo colapsa en 2023-2024, y ya son DOS
  observaciones independientes** con arquitecturas y features completamente distintos.
  L030 transversal +0.043 → +0.016; L032 direccional horizonte 5 **+0.110 → +0.000** y
  horizonte 21 **+0.201 → −0.088**. Más probablemente propiedad de la **muestra** que de
  los modelos. **Cualquier candidato validado sobre 2020-2024 debe revisarse por
  concentración en 2021-2022**; L028 tiene la firma opuesta (1.419 temprano, 1.720
  tardío), que es evidencia leve a su favor.
- **Corrección declarada:** la escalera de exposición se extendió hacia abajo (piso 0.10 →
  0.02) porque a 0.10 ningún libro entraba en el presupuesto de drawdown, ni
  buy-and-hold. Simétrica entre benchmarks y variantes; se registra porque cambiar una
  escalera declarada después de correr debe ser visible.

## 2026-08-03 — MISSION-07 cuarta ronda: retractación y eventos de primer paso

- **`RETRACTO` el colapso de predictibilidad 2023-2024 que reporté.** Seis pruebas
  predeclaradas. El IC temprano de +0.110 tiene intervalo bootstrap **[−0.012, +0.221]**:
  no excluye cero y **solapa** con el tardío. Quitar 10% de días destruye el **91%** del
  IC temprano. El trasplante de coeficientes da 0.436 in-sample contra **0.027
  out-of-sample** con similitud coseno 0.86 — los coeficientes nunca cambiaron, el ajuste
  nunca fue real. Los datos **mejoraron** (cobertura 0.843→0.968, símbolos 16.95→20.00).
  **Concentración más especificación, no régimen y desde luego no datos.**
- **Mi error, nombrado:** comparé si cada mitad era significativa por separado en vez de
  probar si su **diferencia** lo era. **La amenaza que levanté contra L028 queda
  retirada.** Regla durable: toda comparación de ICs entre sub-ventanas debe bootstrapear
  la diferencia. También retracto la comparación entre un libro direccional de un activo y
  la cartera transversal market-neutral: no son equivalentes.
- **Lineage-033 construida y `NO_PASS`.** Tres cosas nuevas que conservan valor: etiquetas
  de primer paso resueltas sobre la **ruta intradía** (cero barras ambiguas en 1795
  campañas), **el primer motor con stop y target reales**, y la estructura incondicional de
  cuatro configuraciones de barrera. Página:
  [[Barrier Events and Regime Diagnosis]].
- **El modelo condicional es anti-predictivo**: AUC **0.486**, Brier 0.291 contra 0.249 de
  la tasa base, curva de fiabilidad **invertida**. Abstenerse en 27% de los días **bajó**
  el retorno. `P(objetivo antes que stop)` no es predecible desde estos 32 features.
- **El stop no gana su sustento, y el mecanismo importa:** retorno por unidad de p95 DD de
  0.150 contra 0.165 de buy-and-hold y 0.306 de una media móvil. Barreras en unidades de σ
  son correctas para equilibrar la etiqueta y **equivocadas** para truncar cola — la peor
  campaña perdió **13.63%**, que son 2σ de un día de 6.8% de vol. **El beneficio que
  probaba quedó diseñado fuera del experimento.** Barreras de porcentaje fijo son la
  prueba siguiente.
- **Corrijo una afirmación falsa mía:** el warmup de 64 días vía normalización intrínseca
  **no se implementó** — el código leyó valores ya z-scoreados. Sigue vigente el de 315
  días y la pregunta queda abierta con diseño concreto.
- **Stage 3, la prueba que el mecanismo nombró: barreras de porcentaje fijo. REFUTADA.** El
  retorno por unidad de p95 DD **sube al ensanchar el stop**: −0.086 al 3%, 0.040 al 5%,
  0.224 al 8%, 0.232 al 12%. El mejor «stop» es uno que casi nunca dispara. **Y el negativo
  decisivo:** el stop del 3% da alpha **−1.16%/año con t = −3.83** — uno de los pocos
  resultados significativos del proyecto, y significativamente **negativo**. Los stop-loss
  ajustados en BTC son un **coste, no un seguro**.
- **Síntesis:** truncar pérdidas **operación por operación** pierde dinero; evitar
  **regímenes** adversos completos sí reduce riesgo. El filtro de tendencia de 100 días
  sigue siendo el mejor libro BTC de todo lo probado (0.306 contra 0.232, 0.165 y 0.150).

## 2026-08-03 — MISSION-07 quinta ronda: la ruta de órdenes, y un gate humano real

- **`RUTA DE ÓRDENES COMPLETA`.** `runtime/orders.py`: client order IDs deterministas (un
  reintento tras timeout no puede doble-llenar porque el venue rechaza el ID duplicado),
  cuantización contra los filtros reales con **rechazo en vez de encogimiento silencioso**,
  guards antes de enviar, salidas `reduceOnly`, **reconciliación de tres vías** con el drift
  como condición de halt, y recuperación desde el ledger. 67/67 tests del runtime.
- **Verificable, no aserción:** a **$100,000 son 128 de 128 órdenes hijas enviables** y 8 de
  8 salidas; **al balance real de $4,996.30 son 0 de 128** (32 por `minQty`, 96 por
  `minNotional`).
- **`GATE HUMANO AUTÉNTICO`, tres bloqueos, ninguno bajo mi control:** el venue reporta
  **`canTrade: false`**; la cuenta necesita **~$80,000**; y no abro `ORDER_SUBMISSION_ENABLED`
  porque ejecutar operaciones financieras está fuera de mis límites incluso con autorización
  explícita.
- **Y lo que importa más: el PnL de Demo no es evidencia de rentabilidad.** Testnet corre su
  propio libro con liquidez sintética y precios que derivan del mainnet. MISSION-06 §7 ya lo
  dice. El criterio «rentabilidad demostrada con fills en Demo» conflaciona validación
  operativa con rentabilidad, y fondear la cuenta no lo arregla.
- **Warmup: tercera refutación, ahora convincente.** Referencias híbridas (pool antiguo + k
  días recientes): **ningún k es robusto**, cada uno pasa **2 de 4 orígenes**, acuerdo de
  estado 0.27–0.60. El warmup de 281 días queda refutado por cortes absolutos, ventanas
  cortas **y** referencias híbridas: es propiedad del mecanismo, no de la implementación.
- **Autocrítica:** la primera versión de esa prueba evaluó sólo 2023-2024 y dio 18–24% de
  mejora para todas las variantes. **No fue ciega** — ya había medido que los cortes fijos
  ganan tarde y pierden temprano, así que elegí la ventana favorable. Una aceptación
  declarada no vale si la **ventana** se eligió conociendo la respuesta. Sustituida por
  orígenes rodantes; ambas quedan en el registro.

## 2026-08-03 — MISSION-07 sexta ronda: un entero, +22%, y live-eligible

- **`LINEAGE-035 PASS 20/20 — candidato live-eligible vigente`.** L024 con `legs_per_side`
  4→8 y el gross que permite, 0.30→0.50. **7.49% a riesgo honesto contra 6.13%, +22.1%**,
  Sharpe 1.367 contra 1.222, y p95 DD **8.64% contra 8.89% — menos riesgo, no más**. Bate al
  incumbente en **4/4 orígenes rodantes** sobre tres lecturas, dos libres de escala, y el
  Sharpe walk-forward mejora en **ambas** mitades. Página:
  [[Lineage 035 - Leg Concentration]].
- **Mi predicción era al revés.** Declaré que **menos** legs ganarían (por L022 y L030-V2) y
  lo medido es lo contrario, monótono: 5.39 / 6.13 / 6.32 / 6.65 / **7.49**. Una búsqueda que
  halló lo opuesto a lo predicho no fue dirigida.
- **Corrige una afirmación durable:** «el edge vive en las colas» es cierto sobre el
  **esquema de ponderación**, no sobre el **conteo**. L022 ponía masa en nombres medios sin
  información; L035 equi-pondera los extremos y sigue excluyendo el medio. **Cuatro nunca fue
  especial.** Y 10 legs falla porque exige el universo completo (18.17 vivos de media), que es
  L022 reapareciendo en el límite mecánico.
- **Error de método corregido a mitad:** la primera pasada comparó a gross fijo, lo que
  **elimina el mecanismo bajo prueba** (más Sharpe permite más gross). Es el error de L029 con
  otro disfraz. Ambas pasadas quedan en el registro.
- **Lineage-034 `NO_PASS`:** gates binarios absolutos con lookback ≤28d. Ninguno robusto y
  todos peores que sin gate. **Cuarta** confirmación de que el estado de dispersión necesita
  su representación percentil, y por tanto 281 días.
- **La contradicción de Demo era mi bug**, no el venue: `accountConfig` da `canTrade: true`;
  `/fapi/v3/account` omite el campo. Corregido. Y encontré que mi guard de mainnet usaba
  **substring** — `fapi.binance.com` es substring de `demo-fapi.binance.com` — ahora es
  comparación exacta de hostname en ambos sitios.
- **Canary mínimo listo para el usuario:** un símbolo, una orden de ~$100, cap duro de $200,
  `reduceOnly` al cierre, todo al ledger. `python tools/claude_canary_execute.py --i-authorize-demo-orders`

## 2026-08-03 — MISSION-07 septima ronda: el mecanismo de L035, y un riesgo de universo

- **`L036`: el efecto de legs es real pero acotado.** Generaliza a L024 (**+29.2%**) y a L026
  (**+30.0%, es decir 9.20% con Sharpe 1.451**, 20/20 floors, 4/4 origenes) y **se invierte en
  L028**, donde 4 legs es lo mejor. L028 es el unico con hold dependiente del estado: ya
  diversifica en el **tiempo** y concentra donde la dispersion es alta. Sube la confianza en
  L035, que ahora reproduce en un libro independiente. Pagina: [[Universe Composition]].
- **`L037`: escalado de universo REFUTADO.** Panel extendido a 80 simbolos (1796 objetos
  verificados, 65.2 con barras/dia). A 8 legs: control **6.97% con Sharpe 1.279**; extendido
  **2.41% y 0.771** a N=20 y peor arriba. La mejor celda gana 3/4 origenes y falla 7 de 20
  floors. **El tamano es de segundo orden; la composicion domina.** Volumen no es calidad.
- **`L038`: RIESGO MATERIAL.** Ninguna regla causal de edad mas liquidez reproduce el panel
  congelado: la mejor llega al **78% del Sharpe del control** y ninguna lo bate en mas de 2/4
  origenes. **La edad de listado si importa** (Sharpe 0.706 a 0.998 con 200 dias), hallazgo
  nuevo y forward-aplicable.
- **Contra-evidencia casi decisiva:** el panel **operaba `LUNAUSDT` hasta 2022-05-31**,
  atravesando el colapso de Terra, y `SRMUSDT` hasta 2021-10-31. Un universo elegido por
  rendimiento jamas sostendria un token que fue a cero mientras se operaba. **Severidad
  revisada** de «posible hindsight» a «ventaja de composicion sin explicar», probablemente
  capitalizacion, dato que no tenemos. El runtime lo resolvera con tiempo.
- **Documentacion corregida:** el indice y la pagina del runtime aun decian `canTrade: false` y
  que hacian falta $80,000 para cualquier validacion, y aun contradecian la retractacion del
  colapso 2023-24. Corregido en su sitio.

## 2026-08-03 — MISSION-08 Fase A: reconciliacion canonica de la memoria (Claude Code)

Mandato directo del usuario. La deriva era real y medible: `PROJECT_STATE.md` habia crecido a
**293 lineas / 122.8 KB** mezclando estado con historia completa, `index.md` a 11.4 KB de
narrativa con estados sustituidos, y los dos contratos cargaban candidato, metricas, hashes de
freeze, `canTrade` y rama. Un agente nuevo pagaba ~143 KB de contexto inicial para averiguar
que hacer.

- **Contratos permanentes y simetricos.** `CLAUDE.md` y `AGENTS.md` quedan **identicos salvo el
  nombre del agente**, sin un solo snapshot cientifico u operativo, y declaran expresamente que
  la unica autoridad del estado vigente es `PROJECT_STATE.md`. La simetria es ahora un
  **invariante del lint**, no una intencion.
- **`PROJECT_STATE.md` recortado a estado accionable** con las trece secciones exigidas. La
  version previa se conserva **verbatim** en
  `docs/archive/PROJECT_STATE.20260803.superseded.md`, marcada `archived-noncanonical`: nada se
  perdio, todo dejo de competir por autoridad. Nuevo en el frontmatter:
  `operational_candidate`, `scientific_benchmark`, `active_branch` y `active_pr`, para que el
  rol sea legible por maquina y unico.
- **`index.md` vuelve a ser router**: una linea por enlace, secciones de estado, operacion,
  candidatos, investigacion y datos, y una declaracion explicita de que no es estado.
- **Contradicciones resueltas en su sitio.** (a) `canTrade` era **true** y el `false` historico
  era un bug propio de endpoint; queda retirado en D-029. (b) Los **$80,000** son el requisito
  del routing de 16 slices, **no** un piso de cualquier validacion: un canary consolidado de
  ~$100 pasa los filtros al saldo actual (D-030). (c) **L035 es el candidato operativo y L028 el
  benchmark cientifico** (D-028); `wiki/Lineages.md` seguia nombrando a L028 «candidato vigente»
  y tres paginas de lineage titulaban «standing candidate», lo cual quedo reformulado a
  «promovido cuando cerro» — un veredicto es permanente, un rol no. (d) **Rama y PR** ahora
  constan en el estado, porque `main` esta **86 commits por detras** y otro agente que arrancase
  desde ahi trabajaria sobre un proyecto de hace ocho meses de trabajo.
- **`RETRACTACION` que la wiki aun no habia absorbido:** `wiki/Prospective Runtime.md` seguia
  reportando **−$180.17** de dos dias shadow. Esa cifra ya estaba retractada en el estado —se
  produjo con la regla de universo permisiva y una serie de volatilidad sobre el universo
  equivocado— y la pagina lo daba por bueno. Corregido: **no hay PnL forward liquidado**, y
  reportar uno seria fabricacion.
- **`SUPERSEDED` que tampoco se habia propagado:** `wiki/Splits and Gates.md` sostenia la tesis
  best-of-K con K=23 → p 0.137 y la conclusion de que «la busqueda se autoderrota». El reality
  check sobre las series del motor promovible da **p 0.0295 con 12 intentos independientes
  efectivos de 20** (0.083 cargando el scouting). La tesis vieja queda marcada como historial
  del error, no borrada.
- **`DATA_CATALOG.json` convertido en catalogo maestro** con **14 datasets**: panel congelado de
  40, intradia 40 y 80, universo de 396, forward 2026H2, microestructura, sensores BTC, funding
  publico, store forward del runtime, log de prediccion, ledger, screen TradFi y B10 consumido.
  Checksums recomputados contra los archivos reales. **Se conserva el nombre del archivo y el
  registro B33 verbatim** porque `EXPERIMENT_PROTOCOL.md` y misiones historicas inmutables lo
  referencian asi; renombrarlo habria roto procedencia para ganar cosmetica.
- **`.previous` fuera de la superficie canonica.** Los dos respaldos de contrato vivian en la
  raiz, excluidos localmente via `.git/info/exclude` y por tanto **nunca versionados**. Movidos a
  `docs/archive/` con `status: archived-noncanonical`, `authority: none`,
  `exclude_from_context: true`, y ahora si versionados: la procedencia del contrato pre-migracion
  pasa a ser durable en vez de un archivo suelto en el escritorio.
- **Lint ampliado con invariantes de deriva** en vez de un sistema semantico: rol de candidato
  fuera del estado, mas de un candidato operativo, `canTrade` contradictorio, $80k sin su
  cualificador, contratos con estado o asimetricos, README duplicando estado, `.previous`
  enlazado, dataset no catalogado, rama/PR ausentes con trabajo sin fusionar, y marcas de
  archivo. Los umbrales de narrativa son **advertencia**, no fallo, porque la deriva es gradual.
- **Riesgo durable integrado por instruccion explicita del usuario:** la ventaja del universo
  congelado de 40 simbolos **sigue sin regla causal que la explique**. Que el panel operase
  `LUNAUSDT` atravesando el colapso de Terra **reduce** la hipotesis de cherry-picking directo
  por rendimiento realizado, pero **no elimina** sesgo de composicion, de seleccion ni
  survivorship parcial: la lista fue fijada conociendo el periodo, y la explicacion mas probable
  —capitalizacion— exige un dato que no tenemos. Registrado como **sesgo abierto** en D-032,
  [[Risks]] y [[Open Questions]], no como sospecha resuelta.
- **Prueba de reanudacion limpia ejecutada** sobre las doce preguntas exigidas, leyendo solo
  contrato + estado + router + mision + dos paginas focales. Resultado en
  [[artifacts/results/m08_cold_start_resumption_test|cold start MISSION-08]].

**Lo que esta reconciliacion no hace, dicho para que nadie lo confunda:** no cambia ninguna
cifra economica, no promueve ni degrada ningun candidato, no abre ni cierra ningun split y no
toca el freeze `cb5fe635...`. Es trabajo de memoria, y su unica justificacion es que el
siguiente agente llegue antes al resultado economico gastando menos contexto.

## 2026-08-03 — MISSION-08 Fase B, primera ronda: el universo, explicado y dos retractaciones (Claude Code)

Linea elegida autonomamente: el riesgo numero uno del proyecto. Nadie habia comprobado si la
lista de cuarenta nombres que el runtime opera **sigue existiendo**, y el bot empieza a liquidar
en semanas.

- **`SUPERVIVENCIA FORWARD MEDIDA`: 7 de los 40 ya no cotizan** post-sello (EOS, FTM, LUNA, MKR,
  SRM, WAVES, XEM). **El margen de diseno MEJORA**: TRAIN promediaba 18.17 elegibles/dia porque
  la mayoria no habia listado aun; forward los 33 supervivientes estan vivos **simultaneamente** y
  dan 20 efectivos/dia, asi que 8 legs demandan 16 de 20 — ratio **0.800** contra 0.881. Hacen
  falta 13 delistings mas antes de que el cap de top-20 muerda. Continuidad fuerte: el top-20
  forward acumula **1,258 de 1,827** dias de membresia TRAIN contra 358 de los 13 restantes.
- **Los dos nombres donde el modelo de costes subcobra quedan fuera del libro forward:** FTMUSDT
  no cotiza y TRBUSDT queda en el puesto 26, bajo el corte. Ese optimismo concreto no esta vivo.
- **`LINEAGE-039`: la ventaja de composicion es en gran parte un efecto de TAMANO.** Contrato
  predeclarado y commiteado antes de calcular nada. L038 rankeaba por **turnover** y L037 ya habia
  medido que *volumen no es calidad*, asi que el discriminador que nunca se probo era **tamano
  medido independientemente de la actividad**: `TICKET` (volumen/numero de operaciones) y `DEPTH`
  (inverso de Amihud). Edad 200d **heredada** de L038, no re-buscada. Resultado: `SIZE_N20_legs4`
  alcanza **1.054x** el Sharpe del control a igual numero de legs con **78.4%** de tenencias dentro
  de los cuarenta, y `SIZE_N30_legs4` **1.097x**. **C1 (explicacion) PASA; C2 (mejora promocionable)
  FALLA** con 2 de 4 origenes, y la mejora parcial estaba predeclarada como fallo.
- **`SUPERSEDIDO` — el «78% del Sharpe del control» de L038.** `LIQ_N20_legs4` reproduce
  `age200_N20_legs4` en Sharpe **0.998 exactamente**, asi que el harness esta validado contra su
  predecesor. Pero L038 dividio ese Sharpe de **cuatro** legs por el control de **ocho**;
  como-por-como es **89.2%**. La conclusion «ninguna regla causal lo reproduce» descansaba en una
  comparacion cruzada de leg counts.
- **Mi prediccion era equivocada en la direccion que importa.** Declare antes de correr que los
  proxies de tamano baterian a la liquidez pero **no** cruzarian el umbral del 95%. Lo cruzaron.
- **El limite honesto, y es incomodo para L035:** a **ocho** legs toda regla pierde (mejor 0.832x)
  y la direccion se **invierte** — en el panel congelado mas legs ayudan (1.119 a 1.279), en toda
  regla por tamano mas legs danan (1.179 a 0.851). L036 probo el efecto de legs sobre tres
  **libros** pero siempre sobre el mismo **universo**. **La ganancia de +22% parece propiedad de la
  composicion congelada, no del mecanismo.**
- **`RETRACTACION (a)`:** dije que los siete nombres deslistados eran «picks desproporcionadamente
  buenos», a partir de una caida de 22.6% en PnL por campana. Construi una curva de atricion
  aleatoria **para atacar mi propia conclusion**, con la regla de decision declarada antes de
  correr. La refuta: la atricion aleatoria de siete nombres retiene 67.8% de media (p25 45.3%,
  p75 86.5%) y la perdida observada de 77.3% cae en el **percentil 38** — *mejor* que la media.
  Perder esos siete fue, si algo, mas barato que la atricion tipica.
- **`RETRACTACION (b)`:** dije que la economia forward estaria «mas cerca de 5–6% que de 7.49%».
  El mecanismo real no es alpha: la retencion correlaciona **r = +0.919** con nombres
  elegibles/dia, con piso mecanico en 2 x legs. Por encima del piso los sorteos retienen 0.898;
  por debajo **0.323**, y con 14 nombres fuera el libro corre **30 campanas de 1,558**. La corrida
  restringida tenia 16.32 elegibles/dia; forward hay **20.00**, mas que el panel TRAIN completo.
  No es un estimador valido de forward y no debi citar una cifra. **Lo que sobrevive:** FTMUSDT
  aportaba +$7,986, **24.6% del PnL total**, y ya no es operable — perdida concreta, sin agregado.
- **`RIESGO DE PRIMER ORDEN NUEVO, YA INSTRUMENTADO`.** Los nombres elegibles/dia son la variable
  dominante de esta arquitectura y no estaban medidos ni vigilados. `runtime/policy.py` registra
  ahora conteo previo al cap, piso requerido, holgura y bandera de «pegado al piso» en cada intent;
  `runtime/supervisor.py` lo publica en cada `HEALTH`. Cuatro tests nuevos lo fijan, incluido uno
  que confirma que bajo el piso el runtime **rehusa** en vez de comprometer un libro. Es
  observabilidad, no un gate: la bandera nunca suprime un intent por si sola.
- **Verificacion:** 256 tests PASS, wiki lint sin errores ni warnings, tick del runtime limpio
  (cadena de 5 entradas, 32 dias post-sello, ningun candidato en warmup todavia; primer dia
  liquidable ~2026-08-21).

**Lectura de conjunto, sin adornos:** el riesgo de composicion **baja de severidad y gana
precision** —hay una regla causal que lo explica a cuatro legs— y **no se cierra**, porque a la
configuracion operativa de ocho legs sigue sin explicarse y porque la ganancia por legs resulta
atada a la composicion. No se cambia de universo: C2 fallo y una regla mide peor donde el bot
opera. El mandato del usuario de mantener el sesgo en los libros se cumple con severidad revisada
y alcance declarado.

## 2026-08-04 — MISSION-08 Fase B, segunda ronda: el cap validado y un defecto operativo material (Claude Code)

- **`L040` cerrada `NO_PASS`, y el par heredado queda VALIDADO.** Contrato predeclarado y
  commiteado antes de calcular nada. `POINT_IN_TIME_SIZE = 20` nunca se habia variado, pese a que
  desde 2021 el pool congelado imprimia **37-40 nombres/dia** y solo 20 se usaban. Nueve celdas de
  cap x legs, cada una en su gross honesto: **ninguna satisface el criterio predeclarado** (las
  mejores llegan a 2 de 4 origenes donde se exigian 3). La regla de lectura estaba escrita **antes**
  de ver los numeros y se aplico: no se busco un criterio mas debil.
- **Diagnostico que no promueve nada:** dentro de la familia por regla, **10 legs es el mejor
  conteo a todo cap** (7.03 / 9.13 / 7.77 contra 5.78 / 6.30 / 6.06 a ocho). No contradice el
  acantilado de L035, lo **explica**: L035 probo 10 legs contra 18.17 nombres, ratio 1.10,
  infeasible; a N=25 los mismos 10 legs quedan en 0.85. **El invariante es el ratio de demanda, no
  el entero.**
- **`DEFECTO OPERATIVO MATERIAL`, el subproducto que importa mas que el veredicto.** La celda
  `N20_legs8` tiene **el mismo cap y los mismos legs** que el control y solo difiere en que la
  membresia se reconstruyo con la regla del runtime en vez de leerse del array congelado. Da
  **5.78% contra 7.49%** y Sharpe **1.186 contra 1.367**. Es decir: **93.6% de acuerdo de celdas no
  es equivalencia economica**, y un 6.4% de desacuerdo valia **23% del retorno**. El runtime usaba
  esa regla en intent **y** en settlement.
- **Regla recuperada por ingenieria inversa contra ground truth.** El objetivo era el acuerdo con
  el array congelado y **el PnL no se consulto en ningun momento**, que es lo que hace legitima una
  busqueda aqui donde una busqueda por retorno no lo seria. Diecisiete candidatos enumerados y
  todos reportados. Faltaban dos condiciones: **>=90 dias de historia de listado** y haber impreso
  **todos** los dias de la ventana de ranking. Acuerdo 0.9365 -> **0.9781**, Jaccard 0.8725 ->
  **0.9529**, nombres/dia 19.11 -> **18.20** contra los 18.17 congelados.
- **Y cierra el hueco economico:** comprobado **despues** de elegir la reconstruccion por acuerdo,
  asi que la eleccion no pudo hacerse sobre retornos. Array congelado 7.49% / Sharpe 1.367; regla
  incumbente 5.78% / 1.187; **regla recuperada 7.45% / 1.369 — 98.1% del hueco cerrado**.
- **`CONVERGENCIA` que explica la otra mitad de la ventaja de composicion.** L038 midio de forma
  independiente que exigir historia de listado sube el Sharpe de 0.706 a 0.998. La regla congelada
  **contenia** ese requisito. Junto con el efecto de tamano de L039, el panel congelado queda
  descrito: **majors de alta capitalizacion con listado establecido**, y ambas mitades medidas.
- **Corregido en el runtime, y la implementacion importa.** La edad de listado se lee del
  `onboardDate` del venue via `exchangeInfo` —ya en la allowlist GET— y **no** contando dias
  impresos en el panel, porque un conteo relativo al panel **nunca** alcanza 90 dentro de 32 dias y
  **vaciaria el universo**: medido, **0.00 nombres/dia** en el panel forward de 31 dias. Un test
  fija esa razon para que nadie la simplifique de vuelta. `listing_age_source` se registra en cada
  `HEALTH`, asi que si el venue deja de ser alcanzable y el gate deja de aplicarse en silencio, la
  cadena lo muestra. Vivo: `listing ages: venue_onboard_dates, median 2504d`.
- **Valor honesto, sin inflar:** forward es **no-op hoy**. La edad mediana de los supervivientes es
  2,504 dias, asi que el gate no excluye a nadie y **no** recupera 23% de retorno forward;
  afirmarlo seria falso. Lo que arregla es la **fidelidad del backtest** y con ella la futura
  medicion de divergencia modelo-contra-shadow, que iba a venir sesgada 23% por una causa ajena al
  alpha y al venue. El momento es afortunado: ningun candidato ha alcanzado warmup, asi que nada se
  ha liquidado y el registro forward arranca con la regla corregida en vez de empalmarse.
- **Correccion propia de esta ronda:** dije que el margen de diseno **mejora** forward (0.800
  contra 0.881). No mejora, **iguala** al regimen que importa: el pool imprimio 22.37 nombres/dia en
  2020 pero **39.76 en 2021**, y el universo efectivo fue **exactamente 20.00 todos los anos desde
  2021**, asi que el ratio ya era 0.800 post-2020. El 18.17 promedio lo arrastra 2020 solo. Lo que
  protege forward es el **pool**: 33 imprimiendo contra un cap de 20 admite 13 delistings mas.
- **Verificacion:** 258 tests PASS (cuatro nuevos sobre el gate de edad y la razon de leerlo del
  venue), wiki lint sin errores ni warnings, tick del runtime limpio con la regla corregida
  (cadena de 9 entradas, 32 dias post-sello, ningun candidato en warmup; primer dia liquidable
  ~2026-08-21), tarea programada `CryptoFuturesShadowRuntime` corriendo con resultado 0.

## 2026-08-04 — cierre canonico del repositorio: main es la autoridad (Claude Code)

MISSION-08 aceptada por el usuario como PASS cientifico y tecnico, con mandato explicito de
fusionar de forma autonoma antes de abrir MISSION-09.

- **Topologia inspeccionada antes de tocar nada.** Los dos PR apilados estaban `MERGEABLE` y
  `CLEAN`, sin revisiones exigidas y sin borradores. `codex/mission-03-profitable-operation` era
  un **superconjunto estricto** de `mission/m02-…`: cero commits de la base ausentes en la cabeza,
  cero divergencia, y `merge-base(main, codex)` era exactamente la punta de `main`. Por tanto no
  habia posibilidad de conflicto.
- **`SIN CI`, dicho con claridad.** `gh pr checks` reporto *no checks* en ambas ramas y no existe
  `.github/workflows/`. No habia checks que estuvieran «verdes»: la verificacion la sostienen los
  chequeos focales locales, no una CI que no existe. Reportarlo como «CI verde» habria sido falso.
- **Fusionados en orden, con commits de merge.** #4 primero (`a187ebf`), despues #3 (`3c95675`).
  Se eligio merge y **no** squash deliberadamente: el valor de auditoria de esta historia esta en
  su granularidad —contratos predeclarados en un commit y resultados en otro, retractaciones como
  commits propios— y un squash la destruiria. Tampoco rebase: reescribir historia esta prohibido
  por contrato. Las ramas antiguas **no se borran**; quedan como punteros de procedencia.
- **`main` verificado por contenido, no por confianza.** 20 comprobaciones sobre los elementos que
  el usuario nombro, todas `PRESENT`: mision MISSION-08, contratos y resultados de L039 y L040, el
  artefacto de retractacion, la curva de atricion que refuto mi propia lectura, la recuperacion de
  la regla, el guard de `ELIGIBILITY_HEADROOM_WARNING` y `riding_the_floor`, `onboard_date_ms` en
  el venue, `MIN_LISTING_AGE_DAYS = 90`, `listing_age_source` en `HEALTH`, el archivo marcado
  no-canonico y las decisiones D-034/D-036/D-037. `main` contiene la rama previa **completa**
  (0 commits ausentes).
- **Chequeos focales desde `main`:** wiki lint sin errores ni warnings (42 paginas, 501 enlaces),
  cold start **18/18** con contexto 147,024 -> 34,450 bytes (**-76.6%**), **258 tests PASS**,
  cadena del ledger verificada con 12 entradas, worktree limpio.
- **Correccion de metodo propia:** la primera corrida del cold start uso como baseline la punta
  antigua de `main`, que es anterior a la existencia de `PROJECT_STATE.md`, y produjo una
  «reduccion» de -27.47 que no significa nada. La cifra valida es contra `6a1d5f5`, el commit
  pre-reconciliacion: **-76.6%**. Se reporta la buena y se nombra la mala en vez de callarla.
- **`GATE HUMANO REAL` — proteger `main` esta bloqueado por el PLAN, no por permisos.** El token
  tiene `admin: true`. Tanto `branches/main/protection` como la API de `rulesets` devuelven **HTTP
  403: «Upgrade to GitHub Pro or make this repository public»**. Probadas las dos vias, las dos
  rechazadas. Queda `.github/main-protection.json` preparado y **no aplicado**, con el comando
  exacto. La opcion de hacer publico el repositorio **no la toma el agente**: publicaria todo el
  registro de investigacion. Y exigir checks no es aplicable hoy porque no hay CI; exigir un check
  inexistente dejaria `main` permanentemente no fusionable.
- **Rama neutral creada:** `mission-09/crypto-opportunity-engine`, desde `main` actualizado, a
  nivel de `main` (0 commits de diferencia). Las ramas nombradas por agente o por MISSION-03
  quedan retiradas de uso.
- **Defecto corregido en mi propio invariante, expuesto por esta fusion:** el lint exigia un PR en
  cualquier rama distinta de `main`. Una rama recien cortada de `main` no tiene trabajo sin
  fusionar, asi que exigirle un PR habria forzado una referencia obsoleta o inventada dentro del
  estado — exactamente la deriva que estos invariantes existen para impedir. Ahora la rama siempre
  debe nombrarse y el PR sólo se exige cuando la rama está **por delante** de `main`. Con test.

## 2026-08-04 — MISSION-09: reset de paradigma y el primer mecanismo no diario (Claude Code)

- **Track A cerrado en una sola verificacion.** Rama activa `mission-09/crypto-opportunity-engine`,
  identica a `origin/main` (0 commits de diferencia en ambos sentidos), y `main` contiene MISSION-08
  integra. `main` local estaba obsoleto en 2 commits; el remoto es la autoridad. Worktree limpio
  salvo el documento de mision sin trackear, que se commiteo. No se repitieron L039, L040,
  retractaciones ni reconciliacion de wiki.
- **Track B y C verificados sin tocar nada.** Ledger encadenado en 12 entradas, cadena verificada,
  store post-sello en 148 objetos 1d y 148 15m. `order_submission_enabled: false`, mainnet
  `NOT_REACHABLE_BY_CONSTRUCTION`, kill switch en `false`, allowlist intacta. L035 `OPERATING`,
  warmup 49 dias. El canary sigue siendo accion humana y el comando exacto no cambia.
- **Lineage-041 declarado antes del primer numero y cerrado `NO_PASS`.** Primer lineage del
  proyecto que decide sobre un **evento** a 15 minutos en vez de una vez al dia en la rejilla de
  00:30. Falla siete de ocho clausulas de C1: alpha t **-2.98**, p de bootstrap 0.9935 contra
  `FLAT`, ningun escalon de la escalera de riesgo dentro del presupuesto de drawdown. Se registra
  como fallo, no como casi-acierto.
- **El mecanismo, en cambio, aguanta todo lo construido para matarlo.** Gradiente monotono en Z
  (+0.11% / +0.85% / +2.00%) y en quintil de dislocacion (+0.07 / +0.03 / +0.18 / +0.25 /
  **+3.70%**); mediana +1.68% contra media +1.99% a Z=8; sobrevive recortar el 5% mejor;
  positivo en los cinco anos; ningun simbolo sobre 4.4% del PnL positivo bruto; t agrupada por
  dia **+6.28** sobre 175 dias distintos. Y **bate los 200 sorteos de barra aleatoria** con
  geometria y distribucion de dislocacion igualadas: el mejor sorteo da +0.089% contra +0.846%.
- **Ataque a la entrada, que era la via mas probable de autoengano.** La entrada de etapa 1 es la
  apertura de `t+1`, o sea la primera impresion de la barra siguiente a un movimiento violento.
  Medido con retardo: +0.846% en `t+1`, +0.705% en `t+2`, +0.822% en `t+3`, +0.452% en `t+5`.
  Decae con el retardo, que es lo que el agotamiento predice, y no desaparece. Por eso la
  configuracion primaria de L042 **mueve la entrada mas tarde**, a `t+2`.
- **Hallazgo de primer orden, y el mas transferible de esta mision: la paridad de riesgo invertia
  el alpha.** `notional = riesgo x equity / distancia al stop` y la distancia al stop **es** la
  dislocacion, asi que la dislocacion mas pequena recibia la posicion mas grande. Mismas
  operaciones, mismos costes, mismos resultados: **notional igual de $10k da +$107,510; paridad
  de riesgo da -$16,090.** La regla de tamano, sola, cambia el signo. Ver D-039.
- **Coste de ejecucion medido contra libros reales, y el resultado va contra una suposicion del
  proyecto.** Media-horquilla ponderada por tiempo de vigencia: BTCUSDT **0.02bp** frente al
  1.0bp que el proyecto asumia; TRBUSDT 4.28bp. Ensanchamiento en el 1% de barras mas movidas de
  solo x1.01 a x1.34; elasticidad **intra-simbolo 0.007**, mientras la agrupada de 0.176 es una
  seccion cruzada entre libros y **no** una ley de ensanchamiento. Como el ajuste habria hecho el
  escenario conservador **mas barato** que el baseline, se invoco el **fallback declarado**: 42bp
  de ida y vuelta. Ver D-040.
- **Dos defectos propios declarados en vez de corregidos en silencio.** La feature `breadth` del
  contrato vale >=0.9 en 2,455 de 2,494 eventos: sin varianza, y el cap de correlacion anclado en
  ella actuaba como limite ciego de dos posiciones; se conserva el umbral declarado de 0.7 y se
  repara la medida. Y el maximo estadistico sobre medias crudas esta dominado por las celdas mas
  ruidosas de la rejilla, asi que es **ininformativo y no conservador**; se anade la version
  studentizada al lado, con un test que demuestra la patologia.
- **Lineage-042 declarado y corrido: ocho de nueve clausulas pasan, la novena falla.** Gate causal
  de percentil 80 sobre eventos anteriores, notional fijo, stop `min(1.0 x d, 20%)`, entrada en
  `t+2`. **+9.41% anual**, Sharpe 1.119, p95 DD 9.27% dentro del presupuesto, DD realizado 5.50%,
  racha perdedora mas larga 2 dias, 1.574x compuesto, **alpha +10.42%/ano con t +2.78** contra
  panel y BTC, `beta_panel -0.0115`. Positivo en ambas mitades y en los cinco anos. Controles:
  `UNGATED` +0.25% —el gate es **37x** el resultado—, `RISK_PARITY_GATED` +1.45%, `SIGN_FLIPPED`
  **-12.14%**. **Casi insensible al coste:** +10.8% a cero, +9.4% a 42bp, **+5.6% a 160bp**. Las
  doce combinaciones del lado CRASH son positivas; el **espejo SQUEEZE es negativo en las doce**,
  como el contrato predijo.
- **No promociona, y el veredicto no depende del instrumento.** Maximo estadistico sobre las 289
  estrategias buscadas: p = 0.985 en medias crudas, p = 0.598 studentizado, y Bonferroni cruda
  exige t ~3.8 contra la t observada de 2.31. Ochenta y cuatro operaciones en cinco anos no pagan
  la busqueda que las encontro. Veredicto predeclarado
  `ECONOMICALLY_PROMISING_STATISTICALLY_UNDERPOWERED`. **No se busco un criterio mas debil despues
  de verlo.**
- **Consecuencia aplicada, no propuesta: la ruta prospectiva esta activa.**
  `runtime/cascade_sleeve.py` corre en el **mismo** tick programado que el runtime diario y
  escribe al **mismo** ledger encadenado. Primera corrida: 3 entradas `CASCADE_DECISION`
  comprometidas antes de que el resultado sea conocible, cadena verificada en 15 entradas. Las
  tres quedaron por debajo del gate y se registraron igual, porque una decision `FLAT` declarada
  de antemano tambien es evidencia. Sin ruta de ordenes, con un test que busca `submit_order`,
  `POST` y `newOrder` en el modulo.
- **Defecto reproducido y corregido con la solucion que D-036 ya tenia escrita.** La primera
  version del sleeve conto la edad de listado **dentro** del panel forward de 34 dias, que nunca
  alcanza 90, y midio **0.00 elegibles/dia** — exactamente el fallo que el runtime diario ya habia
  documentado. Se lee del `onboardDate` del venue y se registra `listing_age_source` en cada tick.
  Warmup honesto de 30 dias: primer dia decidible 2026-07-31, sin relajar la ventana de liquidez,
  porque relajarla haria que la regla forward difiriese de la regla medida.
- **Objeto de oportunidad minimo, usado de inmediato y no antes.** `alpha_engine/opportunity.py`
  rehusa por construccion las dos cosas que falsearian alpha en silencio: una entrada que no sea
  **estrictamente posterior** a la decision, y una posicion «tomada» que a la vez sea `FLAT`. La
  unidad de comparacion es utilidad neta por dia de capital comprometido, no una puntuacion sin
  interpretacion. Sin registry, sin plugins, sin capas comunes especulativas.
- **Chequeos:** **293 tests PASS** mas 30 subtests, incluidos 34 nuevos; wiki lint sin errores;
  cadena del ledger verificada; escaneo de secretos limpio.

## 2026-08-04 — MISSION-09, atenuacion del titular de L042 (Claude Code)

- **Correccion de prominencia, no de numero.** El registro decia «positivo en ambas mitades y en
  los cinco anos». Es cierto y engana por omision: el **+9.41% es un promedio de cinco anos que no
  describe el regimen reciente**. Por ano: 2020 +3.39%, **2021 +26.93%**, 2022 +12.78%, 2023 +2.18%,
  **2024 +1.80%**. Por mitades: **+14.35% con Sharpe 1.387 contra +1.99% con Sharpe 0.498**. En los
  dos ultimos anos el mecanismo vale ~2% anual, que es aproximadamente nada frente a cualquier
  friccion no modelada — y la friccion no modelada aqui incluye suponer que el stop se llena **al
  precio de la barrera** dentro de una cascada.
- **La decadencia es consistente con la hipotesis, no evidencia contra ella.** Una prima por
  aportar liquidez se comprime a medida que el capital de market making y los motores de liquidacion
  mejoran. Pero cambia la lectura honesta a **mecanismo real y probablemente en vias de arbitraje**
  en vez de descubrimiento explotable, y **refuerza** la decision de no promocionar. Registrado como
  D-042, que atenua D-041 sin derogarla.
- Se detecto revisando el propio artefacto antes de cerrar, no despues de una pregunta. La cifra
  estaba en el JSON desde la primera corrida; lo que fallaba era donde la habia puesto.

## 2026-08-04 — MISSION-09 rev 3: floor economico vinculante, y lo que mide (Claude Code)

- **Mandato del usuario incorporado como gate ejecutable, no como prosa.** MISSION-09 gana §2.3 con
  cinco clausulas simultaneas para toda oportunidad agresiva promovida: target base minimo de **+10%
  neto sobre margen**, expectativa neta positiva, **probabilidad calibrada** de alcanzar el target
  antes del stop, perdidas y riesgo de ruina controlados y medidos, y prohibicion de usar
  apalancamiento para maquillar una senal debil. Registrado como D-043. `retorno sobre margen =
  retorno sobre notional x apalancamiento`, definido explicitamente en vez de dejado ambiguo; a 1x
  coinciden, que es el caso de todos los libros que este proyecto opera.
- **Exenciones declaradas y acotadas.** L035, L024, L026, L028, coberturas, cierres y sleeves
  defensivos quedan exentos. **La exencion no es cumplimiento:** su comportamiento no cuenta como que
  el motor oportunista alcanzo el floor. Escrito asi para que no pueda leerse al reves mas adelante.
- **1,000% anual sigue siendo aspiracional del sistema completo**, nunca floor ni criterio de
  promocion. La distancia entre 9.41% y esa cifra **no es un defecto que se cierre con
  apalancamiento**; cerrarlo asi es el fallo concreto que el floor prohibe.
- **Auditado, no afirmado.** `tools/claude_economic_floor_audit.py` devuelve veredicto por clausula.
  Sobre L042, el unico candidato agresivo que existe: **F1 PASS al 100%** de las operaciones tomadas
  (mediana **14.91%** neto sobre margen, minimo **10.22%**, maximo 104.72%); **F2 PASS** (+2.853%
  neto por operacion); **F3 FAIL**; **F4 PASS** (p95 9.27% dentro del presupuesto, peor caso por
  operacion acotado por construccion en 4.0% del equity); **F5 PASS** (1x, cumple F1 sin ayuda).
- **Convergencia que no se diseno.** F1 pasa al 100% porque el gate de magnitud admite dislocaciones
  en o sobre el percentil 80 causal —cerca de 10.8%— y el target es 1.0x la dislocacion. **El gate de
  magnitud y el floor de +10% son la misma restriccion alcanzada por dos vias independientes**, una
  desde el mecanismo y otra desde el mandato. Evidencia debil pero real de que el umbral no es
  arbitrario.
- **El floor no rescata nada y anade una segunda razon independiente para no promover.** L042 ya
  fallaba la clausula (h) de su contrato; ahora tambien falla **F3**, porque es deliberadamente una
  **regla** y no lleva modelo de probabilidad. Falla por definicion, no por un numero.
- **Consecuencia dirigida:** F3 convierte el trabajo de probabilidad de «cerrado por inutil» en
  **requisito de entrada** de cualquier promocion agresiva. El ridge de minimos cuadrados sobre un
  objetivo cuyo maximo es +105% era el **instrumento** equivocado, no la pregunta equivocada. Eso es
  lo siguiente, y no otro backtest de la misma regla.

## 2026-08-04 — L043: F3 falla por tolerancia, y el estimador de L041 era el problema (Claude Code)

- **F3 es un gate duro sobre todo el motor oportunista**, asi que la accion de mayor valor
  esperado despues del floor era medir si una probabilidad calibrada **puede** existir aqui.
  Contrato predeclarado y commiteado antes del primer numero.
- **Dos de tres criterios pasan.** P1 calibracion bate la tasa base sobre el subconjunto con gate
  (Brier **0.08094** contra base **0.08804**); P3 lift de deciles decil superior **31.25%** contra
  inferior **0.00%**, p = **0.0165**; **P2 FALLA** con ECE **0.0622** contra un limite declarado de
  0.05, aunque la tabla de fiabilidad **si** es monotona. **F3 no se cumple, y falla por 0.012.**
- **La clausura predeclarada NO se dispara.** El contrato la ato a que fallara P1, y P1 paso. Lo
  medido no es que esta familia nunca pueda cumplir F3, sino que la **tolerancia** no se alcanza
  con esta muestra. La distincion importa: una cosa cierra la linea y la otra no.
- **No se retoca nada para pasar.** El contrato declaro un estimador, seis features y un numero de
  bins. Cambiar cualquiera ahora, habiendo visto que el ECE se quedo a 0.012, es el retuning que la
  predeclaracion existe para impedir. Cualquier intento adicional exige **contrato nuevo**.
- **`RETRACTACION PARCIAL` de L041.** Cerre la linea de modelado con «el modelo no aporta nada». La
  decision era correcta y **el razonamiento estaba mal**. Con objetivo **binario** de primer paso en
  vez de un retorno continuo cuyo maximo es +105%, seis features en vez de diecinueve, y un mapa de
  recalibracion monotono ajustado sobre una porcion **retenida** de cada ventana, el AUC pasa de
  **0.528** a **0.648** sobre todos los eventos y **0.886** sobre el subconjunto con gate. **El
  estimador era el problema, no la pregunta.** Con la fragilidad que corresponde: ese 0.886 descansa
  sobre **12 positivos** y no soporta ningun peso.
- **`CORRECCION` de un numero de mi propio contrato.** Declare «~14% de aciertos, ~350 positivos».
  Medido: tasa base **3.84%**, **97** positivos en total, **41** con gate, **12** con gate y
  puntuados. El 14% era la tasa sobre las 84 operaciones **tomadas** del padre, no una tasa base de
  muestra completa. Error mio, y hace el test **mas duro** que el que disene.
- **Prediccion propia fallada en una direccion informativa.** Predije que la calibracion se veria
  bien en el set completo y se rompería con gate. Ocurrio **lo contrario**: sobre todos los eventos
  el Brier **no** bate la tasa base (0.03024 contra 0.02853) y con gate **si**. Acerte que P2
  fallaria, por la razon equivocada.
- **Cuello de botella medido:** el numero de **positivos**, no la eleccion de estimador. Eso apunta
  a acumulacion prospectiva, universos de nombres delgados y mecanismos de mayor frecuencia, y no a
  mas modelos sobre los mismos 2,525 eventos. Registrado como D-044.

## 2026-08-05 — PR #7 fusionado, y L044: el mecanismo replica, mi estrato estaba mal (Claude Code)

- **PR #7 `MERGED` en `main`.** Validaciones en la puerta de fusion: **303 tests** mas 30 subtests,
  wiki lint **sin errores ni warnings**, escaneo de secretos limpio sobre los **39** ficheros del
  diff —no solo sobre el worktree, que estaba limpio y habria dado 0 ficheros escaneados—, cadena
  del ledger verificada, auditoria del floor ejecutable. `main` verificado por contenido: 0 commits
  ausentes, contratos, floor, sleeve y wiki presentes. El mandato actualizado queda canonico y
  disponible para Codex.
- **Adquisicion point-in-time fuera del universo congelado, limpia.** 166 simbolos, **5,473 objetos
  verificados por checksum, 0 mismatches**, 0.64 GB; 4,487 «absent» son meses anteriores al listado
  de cada simbolo, que es el resultado correcto y lo que conserva las fechas reales. Panel
  1827 x 166 x 96, cobertura de barras 0.539, **0 simbolos sin datos**.
- **Supervivencia conservada y verificada en los datos, no solo declarada.** BZRXUSDT termina
  2021-12, BTTUSDT 2022-01, DODOUSDT 2022-05, HNTUSDT 2024-05, mientras los vivos llegan a 2024-12.
  Fechas de listado igualmente reales: ARBUSDT arranca 2023-03, SUIUSDT 2023-05. **Sin filtro de
  minimo de dias vivos** en ningun sitio — el defecto exacto que sesgo la extension previa de 80.
- **A2 `PASS`: el mecanismo replica en simbolos nunca vistos.** Gradiente Z +0.094 / +0.811 /
  **+2.503%** contra +0.11 / +0.85 / +2.00 de los majors; t por dia +1.03 / +3.58 / +5.41; barra
  aleatoria observado con gate **+2.218%** contra maximo de 200 sorteos **+0.342%**; `SIGN_FLIPPED`
  pierde. Era la via por la que este lineage podia refutar mi propio L042 y **no lo hizo**.
- **Hallazgo nuevo sobre D-042: la decadencia esta AUSENTE en este estrato.** Majors cayeron factor
  15 (2021 +26.9% → 2024 +1.8%); aqui plano (+6.8 / +5.0 / +5.2 / +3.9%). Consistente con la lectura
  de **prima por liquidez**: los libros mas competidos se comprimen primero.
- **A1 `FAIL`, y la causa es mi eleccion de estrato.** 0.61x los positivos totales y 0.24x los que
  pasan el gate, contra un umbral declarado de 3x. **Sospecha descartada antes de escribirlo:** el
  cociente suma-15m sobre diario-verdadero tiene mediana **1.000** y **cero** symbol-days perdidos,
  asi que no era mi filtro. Dos causas medidas: (1) **36,168** symbol-days elegibles contra **65,272**
  de los cuarenta congelados —**45% menos** con 166 simbolos—, porque los rangos 21-60 exigen >=60
  elegibles y hubo meses con **3**; media real 19.83 huecos de 40. (2) **el estrato no es delgado**:
  volumen diario mediano **$70M**, p05 $19M. Los rangos 21-60 son el **segundo escalon de majors**,
  y por eso el coste escalado por liquidez que construi y corregi **nunca mordio** (suelo de 42bp en
  el 94.5% de los symbol-days).
- **A3 `FAIL` y de hecho impotente:** n=129 con **1 positivo** en el subconjunto con gate. No se
  calibra nada con un positivo.
- **A4 `PASS` sin promover nada:** +4.16% anual, Sharpe 0.746, p95 DD 7.55%, ambas mitades positivas,
  alpha t +1.91 sobre **40 operaciones**. L042 sigue bloqueado por multiple testing y por D-042.
- **Marcador de mis predicciones: 1 de 3.** «A1 pasa casi mecanicamente» **MAL**, y era comprobable
  antes de adquirir porque la propia seleccion ya imprimio «elegibles/mes, minimo 3». «A2 replica»
  **BIEN**. «A4 falla porque la capacidad muerde» **MAL en ambos**: 0 de 40 topadas, porque una
  cascada llega **con** shock de volumen, asi que **la capacidad debe medirse en barras de evento,
  no en barras medias**. El mecanismo que invalido mi prediccion es en si un hallazgo.
- **Consecuencia:** los positivos escalan con **symbol-days elegibles**, no con delgadez. Comprarlos
  exige una banda **mas ancha** o tiempo prospectivo, y el contrato de L044 **prohibe** ensanchar
  despues, asi que eso exige contrato nuevo. Registrado como D-045.

## 2026-08-05 — L045: F3 falla con potencia suficiente; ruta de promocion de cascadas CERRADA (Claude Code)

- **L045 no adquirio nada y compro 3.09x la muestra.** L044 midio que la tasa de eventos por
  symbol-day es practicamente **constante** entre estratos (0.0387 majors, 0.0383 rangos 21-60), asi
  que los positivos escalan con **symbol-days** y con nada mas. Los 206 simbolos ya en disco cubren
  el **87%** de los symbol-days que la regla admite; los 108 que faltan costaban 6,480 descargas por
  un 13% mas. Asi que la accion correcta era **quitar mi propio cap de rangos**, no descargar mas.
  Elegibilidad por condiciones causales solas, sin ranking ni estrato: **201,797 symbol-days, 3.09x**
  los cuarenta congelados.
- **`POWER_CHECK` PASA: 99 positivos con gate** contra un umbral declarado de 40. L043 tenia 12,
  L044 tenia 1. **La excusa de muestra desaparece**, y eso es lo que hace decisivo el fallo.
- **F3 falla, y solo en P2.** P1 `PASS` (Brier con gate 0.06761 contra base 0.07535); **P2 `FAIL`**
  (ECE **0.0516** contra limite 0.05, y tabla **no monotona**); P3 `PASS` (decil superior 0.3885
  contra inferior 0.0094, p=**0.0005**).
- **`CIERRE` predeclarado, aplicado sin suavizar.** Con potencia suficiente el fallo ya no se atribuye
  al tamano de muestra, asi que **F3 queda medida fuera de alcance** para este mecanismo con esta
  clase de estimador — y como F3 es **gate duro** del floor, **cierra la ruta de promocion de toda la
  familia de cascadas**. Registrado como D-046.
- **El diagnostico, que no cambia el veredicto.** El modelo **discrimina bien**: AUC con gate
  **0.8677** sobre 99 positivos, lift de deciles 41x con p=0.0005. Lo que falla es la **escala**: el
  bin superior predice 0.1308 y observa **0.3636**, infraconfianza de 2.8x. **Hay senal y esta mal
  calibrada**, no «no hay senal».
- **Y aun asi no se ajusta un tercer mapa.** El patron «falla, cambio el instrumento, pasa» es
  exactamente lo que la predeclaracion existe para impedir; ya van **dos** contratos en F3 y
  reabrirlo por tercera vez en la misma sesion seria indistinguible de mineria. **Reabrir F3 exige
  decision humana visible**, no otro contrato del agente.
- **Convergencia con D-042, ahora sobre 3x la muestra y con coste por simbolo** (21.7% de eventos por
  encima del suelo de 42bp, hasta 70.9bp): **+2.29% anual**, Sharpe 0.565 en f=0.08, y **mitades
  +5.21% / −2.08% — la segunda NEGATIVA**. Por ano 2021 +9.9%, 2022 +2.2%, 2023 +0.5%, **2024
  −4.7%**. La lectura «real y probablemente en vias de arbitraje» **se endurece**.
- **La replicacion vuelve a pasar, mas fuerte.** Gradiente Z +0.086 / +0.608 / +1.834%, t por dia
  +1.35 / +4.20 / **+7.98**; barra aleatoria observado con gate **+2.724%** contra **maximo** de 200
  sorteos **+0.161%**. `UNGATED` **−5.19%**: el gate sigue siendo todo el mecanismo.
  `SIGN_FLIPPED` pierde.
- **Conclusion de la linea:** el mecanismo **existe, replica en 206 simbolos y no es
  promocionable**. Tres bloqueos independientes, **ninguno** removido: multiple testing, la
  decadencia de D-042 —ahora negativa en la segunda mitad— y F3.

## 2026-08-05 — MISSION-10: cuatro fuentes auditadas, y el apalancamiento no compra el floor (Claude Code)

- **Cuatro repositorios auditados con escepticismo, commits y licencias registrados.** ml4t MIT
  `a7519a59`; numerical **AGPL-3.0** `585ed194` (sólo conceptos, **nada copiado ni enlazado**);
  compfin BSD-3 `f2c192d6`; awesome-quant **sin licencia en la raíz** `200880bb`, usado sólo como
  índice. Clonados `--depth 1` **fuera** del repo canónico, nada vendorizado, sin instalar
  dependencias, **sin ejecutar código externo**, sin secretos presentes.
- **Higiene de cadena de suministro:** `awesome-quant` trae su propio `CLAUDE.md` y `AGENTS.md` en
  la raíz. Un repo externo clonado con ficheros de instrucciones dirigidos a agentes es una
  **superficie de inyección**; ambos se leyeron como **datos** y se verificaron. **BENIGNO** —
  describen su propio pipeline README→sitio y no contienen instrucciones para un agente visitante.
  Registrado para que el siguiente agente no lo decida a ciegas.
- **P contra Q separado con una instancia concreta, no por afirmación.** El generador de Merton de
  compfin lleva el drift `(r − ξ(E[e^J]−1) − ½σ²)`; el compensador y `r` existen para que los
  precios descontados sean martingalas **bajo Q**. Se conserva la **estructura de saltos** y se
  **borra el drift**. Todo lo adoptado es un **null**, una **medida de riesgo** o una **disciplina de
  validación**; ninguno es fuente de alpha.
- **awesome-quant: VALOR BAJO** para los cuellos reales de este proyecto, y es un resultado, no una
  falta de búsqueda. **Cero** aciertos para conformal, microprice, Hawkes, first passage o
  survivorship. Sus «bots» cripto de consenso de indicadores quedan **rechazados**.
- **El hallazgo externo de mayor valor es un diagnóstico del fallo propio de F3.** ml4t calibra
  conformal sobre residuos **out-of-sample previos** con embargo del horizonte; L043/L045 ajustaban
  el mapa sobre el último 30% de la ventana de **entrenamiento**, tramo donde los scores están mejor
  ajustados y menos dispersos, lo que **comprime el extremo alto** — y el síntoma medido era
  exactamente eso, infraconfianza **2.78×** en el bin superior. Expone además un segundo hueco:
  embargábamos el entrenamiento contra el bloque de predicción pero **nunca el tramo de calibración**.
- **L046, la hipótesis primaria, no necesitaba fuente externa: sólo la aritmética que §1.4 exigía.**
  El floor de +10% neto sobre margen exige un movimiento **m\*(L) = 0.10/L + c**, que tiende al
  **coste** y no a cero. A 42bp: 3.75% a 3×, **2.42% a 5×**, 1.42% a 10×, 0.92% a 20×.
- **C1 `PASS`: la premisa de frecuencia es real.** Sin gate de magnitud y con target absoluto, Z=4
  da **19,718 eventos = 14.1×** los 1,399 con gate del padre. El conteo de oportunidades —cuello
  raíz de todo— **se multiplica por 14 sin tocar apalancamiento**.
- **C2 `FAIL` en las 32 celdas, y sistemáticamente.** Neto sobre margen: −0.93% a −1.52% (3×),
  −2.75% a −3.47% (5×), −5.62% a −6.82% (10×), −11.86% a **−14.46%** (20×). **BH-FDR: 0
  supervivientes de 32.**
- **La ley que lo decide:** el apalancamiento multiplica `(bruto medio − coste)`. El bruto medio por
  evento es **+13.2bp en el mejor caso** contra **44.3bp** de coste, así que la cantidad multiplicada
  es negativa y la pérdida escala **linealmente en L**. §1.3 lo prohibía como conducta; esto lo mide
  como **imposibilidad**. Registrado como D-047.
- **La trampa más peligrosa de la ronda:** contra un null de primer paso gaussiano por Monte-Carlo
  (20,000 trayectorias, volatilidad pre-evento propia), la probabilidad observada bate al null
  **0.279 contra 0.074 — edge de +20.5 puntos, 3.8×** — **y pierde dinero**. Un informe que citara
  sólo ese edge describiría un mecanismo excelente. **La probabilidad de alcanzar un target no es la
  economía de alcanzarlo.**
- **Tercera instancia de la misma familia de error** (D-048). Mismos eventos: L042 con target 1.0×
  dislocación da bruto **+0.85%**; L046 con target 2.42% y stop simétrico da **−0.23%**. Un stop
  estrecho **trunca la cola derecha** que sostenía el mecanismo. Con D-039 (paridad de riesgo) y el
  gate de L042, van **tres**: un control de riesgo calibrado a un **objetivo externo** en vez de a la
  **forma del pago** destruye el mecanismo.
- **Riesgo declarado parcialmente retirado, midiendo lo que el contrato proponía simular.** Pérdida
  más allá del stop: máximo **0.21 a 5.21bp**, media ~0.0005bp. A distancias de 0.46%–3.75% las
  barras de 15m **prácticamente nunca saltan por encima del stop**. No aplica a tiempo de tick ni a
  stops más estrechos. **Liquidación a L=20: 2.6%–4.1% por operación**, sobre el umbral C6 de 1%.
- **Sub-test H2 de F3: el diagnóstico acertó y no bastó** (D-049). Un solo cambio declarado
  —calibrar sobre residuos OOS previos con embargo—, sobre mecanismo distinto, juzgado en un
  **bloque final retenido** que no participó en ningún ajuste. Infraconfianza del bin superior
  **2.78× → 1.72×**. Pero **P1 `FAIL`** (Brier 0.1977 vs base 0.1919), **P2 `FAIL`** (ECE 0.0918),
  P3 `PASS` (p=0.0005), y el problema de fondo es la **discriminación**: AUC **0.5698**. **F3 sigue
  cerrada y no habrá cuarto intento** salvo instrucción humana que nombre otra clase de estimador.
- **Lo que queda vivo:** la frecuencia ×14 es real y no depende de apalancamiento. Hace falta un
  mecanismo cuyo **bruto medio por evento supere 44bp**, no un multiplicador sobre uno que no lo hace.

## 2026-08-05 — MISSION-11 creada y ejecutada: cuatro sistemas de produccion, y el pipeline no filtra futuro (Claude Code)

- **Mision nueva y focal creada**, `MISSION_11_EXECUTION_STACK_AND_AGENT_ARCHITECTURE_SYNTHESIS.md`,
  equivalente en estructura, profundidad, escepticismo y orientacion economica a MISSION-10, que
  **no se modifico ni se reemplazo**. Criterio de valor declarado de antemano: por D-047 el coste es
  el termino dominante, asi que solo cuenta lo que **reduce coste de forma verificable** o **evita
  una perdida operativa**. «Mejor arquitectura» sin efecto sobre coste, perdida o validez puntua cero.
- **Procedencia.** freqtrade `a765493e` v2026.8-dev **GPL-3.0**; ccxt `159e00a7` MIT; hummingbot
  `2bfaccc4` Apache-2.0; tradingagents `a33fd4c0` v0.3.1 Apache-2.0. Clonados `--depth 1` **fuera**
  del repo, nada vendorizado, sin dependencias, **sin ejecutar codigo externo**, y **sin tocar
  claves, cuentas, Demo ni mainnet**.
- **Gate de licencia respetado.** GPL-3.0 es copyleft fuerte: **nada de freqtrade se copio, enlazo ni
  vendorizo**. Lo transferido son dos disenos de comparacion, que son ideas, reimplementadas de forma
  independiente.
- **Contenido dirigido a agentes tratado como dato.** `ccxt` trae `AGENTS.md` y `CLAUDE.md` en la
  raiz: inspeccionados, **BENIGNO** (guia de arquitectura de su propio transpilador). `tradingagents`
  **es** un corpus de prompts por construccion; se leyeron para auditar y **ninguno se obedecio**.
  Riesgo residual registrado: todo sistema que ingiere noticias hereda inyeccion de sus fuentes.
- **`RESULTADO MATERIAL` — el pipeline no filtra futuro, y es la primera vez que se comprueba
  empiricamente.** Toda nuestra disciplina anti-leakage era **por construccion** mas razonamiento, y
  el razonamiento no detecta los errores que comete el razonamiento. Test de **invarianza por
  truncamiento** (concepto de `lookahead-analysis`): `INVARIANT` **bit-exacto** — 4,648,126 valores de
  sigma y 4,639,489 de `jump_z` con `max|diff| = 0.000e+00`, y **conjunto de eventos identico**
  (3,051 contra 3,051, cero diferencias). Registrado como D-050 y queda como test de regresion.
- **Test de invarianza a longitud de historia: bitwise falla, decisiones no.** `max|Δσ| = 5.9e-05`,
  `max|Δz| = 2.1e-03`, y **cero de 3,558 eventos cambian**. Causa verificada por tres vias: la ruta de
  sumas acumuladas coincide con una desviacion tipica **directa por ventana** hasta **3.3e-15** al
  mismo origen; recalcular al mismo origen es **bit-identico**; y las diferencias aparecen **solo** al
  mover el origen del `cumsum`. Es **orden de acumulacion en punto flotante**, no informacion.
- **`CORRECCION` de mi propia herramienta.** Su primera version califico eso `FAIL` diciendo «hay un
  defecto; todo lo que dependa de esta cantidad es sospechoso». **Sobredimensionado**, y escrito antes
  de establecer la causa. La suma en punto flotante no es asociativa, asi que exigir independencia
  exacta del origen mantendria el test rojo para siempre por una razon sin contenido economico. El
  estandar correcto —**tolerancia declarada mas cero cambios de decision**— es el que ahora aplica.
  No se relajo un criterio para pasar: se sustituyo por el correcto y la correccion queda registrada
  (D-051).
- **Excepcion declarada:** la elegibilidad cuenta la edad de listado con un acumulado **dentro del
  panel**, asi que no es invariante (94.0% de acuerdo; 38.39 contra 35.99 elegibles/dia). Dentro de
  TRAIN es autoconsistente y **conservador**; el runtime forward deliberadamente usa el `onboardDate`
  del venue por D-036. Se reporta como **esperado**, no disfrazado de aprobado.
- **Dos fuentes independientes convergen en el unico fallo que puede crear una posicion fuera del
  ledger** (D-052). De ccxt, la taxonomia cuya division superior es «el exchange **respondio**»
  (`ExchangeError`) contra «resultado **desconocido**» (`OperationFailed`, con `RequestTimeout`
  debajo). De hummingbot, el orden correcto: `start_tracking_order` en la linea **424** y la llamada a
  la API en la **479**, con estado inicial `PENDING_CREATE`, de modo que **no existe ventana** en la
  que una orden exista en el venue y en ningun sitio local. Nosotros comprometemos el **libro** al
  ledger antes del dia pero **no cada orden hija antes de su envio**; `reconcile_fills` ya calcula
  `unknown`, asi que tenemos deteccion y no atribucion.
- **Y aqui ya somos mejores en diseno:** el procedimiento de ccxt tiene que **tantear** listas de
  ordenes y diferenciar balances porque su API unificada no asume clave idempotente. Nuestro
  `client_order_id` determinista hace la recuperacion **una sola consulta**. Lo que falta es tenerlo
  **escrito**. Registrado como precondicion del canary, no como trabajo generico: implementarlo ahora,
  con el envio deshabilitado, seria sobrearquitectura.
- **TradingAgents `RECHAZADO` como fuente de senal** (D-053). El repositorio tiene **cero**
  ocurrencias de `slippage`, `commission`, `transaction cost`, `sharpe` y `drawdown`: sin modelo de
  costes ni metrica de riesgo, no puede producir un veredicto conforme al floor **ni en principio**.
  El **look-ahead es estructural** —el LLM base se entreno con texto posterior a cualquier fecha
  analizada— y la **diversidad es falsa**: alcista y bajista sobre el mismo backbone son dos muestras
  de una distribucion. El propio proyecto admite que sus backtests no son reproducibles, y merece
  credito por decirlo. **Se conserva una sola pieza:** la salida ligada a esquema, con la regla dura
  de que **ninguna salida de LLM puede convertirse en intencion ejecutable**.
- **Rechazos adicionales fundamentados:** ccxt como dependencia (1,118 ficheros y cientos de venues
  que nunca tocaremos, por cero ganancia economica); market making, XEMM y arbitraje de hummingbot
  (programa de infraestructura, no estrategia); FreqAI (baja de rigor frente a lo que L041/L043/L045
  ya refutaron, mas dependencia GPL); `protections` de freqtrade (consuelo reactivo, y D-048 advierte
  contra controles calibrados a un objetivo externo); pairlists por volumen (sin point-in-time).
- **Correccion al enunciado de la mision:** este proyecto **no tiene ningun `PositionBook`** ni
  equivalente. Existe `ChildOrder`, `client_order_id` determinista, `FillState`, `reconcile_fills` y
  el ledger encadenado; el estado de posicion se **deriva** de la reconciliacion. **La ausencia es el
  hallazgo**: el tracking previo al envio vale precisamente porque una orden en duda no tiene
  domicilio local.
- **Chequeos:** **340 tests PASS** incluidos 9 nuevos que fijan ambas invariantes como regresion;
  wiki lint limpio; escaneo de secretos limpio; ningun clon externo commiteado.

## 2026-08-05 — Cierre canonico: PRs #8, #9 y #10 fusionados en orden, y `main` vuelve a ser la unica base (Claude Code)

- **Autorizacion humana explicita** para fusionar la pila **#8 → #9 → #10** en ese orden, con lista de
  verificacion antes de cada merge. Se cumplio entera, sin atajos.
- **Verificacion previa comun:** los tres PRs `MERGEABLE`/`CLEAN` con base `main` correcta; apilamiento
  confirmado por ancestria (`m09 ⊂ m10 ⊂ m11`, y `main ⊂ m09`), asi que el orden pedido es el unico
  que no reordena historia.
- **#8** (`mission-09/thin-name-cascade-universe`, L044/L045): 311 tests + 30 subtests `PASS`, lint sin
  errores ni avisos, cadena del ledger `verified` (17 entradas), escaneo de secretos limpio sobre 21
  ficheros, y ningun blob de datos, `.env`, `.npz`, `.parquet` ni clon externo en el diff. Fusionado.
- **#9** (`mission-10/external-quant-synthesis`, MISSION-10 y L046): actualizado contra el `main` nuevo
  con `git merge` —**sin force-push ni reescritura de historia**—, cero conflictos y **cero cambios de
  contenido** (`git diff ORIG_HEAD HEAD` vacio: el merge solo anadio su propio commit). Revalidado
  entero: 331 tests + 30 subtests, lint limpio, ledger `verified`, secretos limpios. Fusionado.
- **#10** (`mission-11/execution-stack-synthesis`, MISSION-11): mismo procedimiento contra el `main`
  con #9 dentro. Cero conflictos, cero cambios de contenido, **343 tests + 30 subtests**, lint limpio,
  ledger `verified`, secretos limpios sobre 13 ficheros, y el test que **prohibe una ruta de ordenes**
  en el sleeve sigue pasando. Fusionado.
- **Verificacion posterior:** `main` limpio y sincronizado (`0 0` contra el remoto), **cero commits
  ausentes** desde las **seis** ramas historicas, **ningun PR abierto**, **un solo worktree**, y
  ninguna rama borrada: se conservan como punteros de procedencia. En `main`: 343 tests + 30 subtests
  `PASS`, lint sin errores ni avisos, ledger `verified`, y los cinco artefactos canonicos de L045,
  L046, la auditoria de invarianza, las fuentes de M11 y el floor presentes.
- **`MISSION-10` verificada intacta**: el ultimo commit que toca su fichero sigue siendo `e075d26`, de
  la propia MISSION-10. MISSION-11 no la modifico ni la reemplazo, como exigia el mandato.
- **Estado canonico actualizado** en `PROJECT_STATE.md`: rama activa `main`, ningun PR abierto, los
  tres PRs marcados `MERGED`, y MISSION-10/11 registradas como `PASS` fusionadas. MISSION-09 vuelve a
  ser la mision activa porque su delta —§12.1, un mecanismo con bruto medio por evento por encima de
  **44bp**— sigue abierto. Nada cientifico cambio en este cierre: es contabilidad de procedencia.

## 2026-08-05 — El 42bp era un placeholder: coste medido, liston a la mitad, y la capacidad como muro nuevo (Claude Code)

- **Contrato commiteado antes del primer numero**
  (`artifacts/freezes/m09_execution_impact_at_size_contract.json`), con el **motivo declarado dentro**:
  los fallos repetidos identificaron **que parametro domina**, y aprender eso de un fallo es legitimo.
  La regla **R2** prohibe la version ilegitima —recalcular un veredicto consumido— y la **R6** declara
  `VOID` si la medicion no sale, porque una medicion fallida no es licencia para adivinar.
- **Que era el 42bp.** `2 x (6.0 fee + 3 x 2.0 half-spread + 3 x 3.0 slippage)`. La herramienta que lo
  produjo registra el half-spread como **medido** —0.019bp en BTCUSDT, 4.279 en el mas delgado— y el
  slippage como **`DECLARED_FALLBACK`** explicito que sustituia una sola cantidad no medida: el
  **impacto** de una taker recorriendo el libro. Unos **30 de los 42bp eran placeholder**.
- **Medicion.** 168 ficheros `bookDepth` con checksum verificado, 12 simbolos, 2023-06-01..14, 39,169
  snapshots por simbolo, ya en disco: **sin red, sin credenciales, sin cuenta, sin ordenes**. Dos
  interpolaciones, **ambas cota superior** porque `bookDepth` no ve dentro del 1% y los libros son mas
  densos en el touch. Estadistico de decision declarado: el **marginal** en el p99 del decil tensionado.
- **`RESULTADO MATERIAL`.** A **$500** —Demo real de $4,996.30 al 10%, 1×— y sobre los 10 nombres
  operables: **15.6bp** en el estadistico declarado, **25.6bp** en el 1% de libros mas delgados,
  **37.0bp** en el peor snapshot unico tras cribado, contra **42.0bp** heredados. El suelo es **13.0bp
  y es casi todo fees** (`2 x 5.5 + 2 x 1.0`), y el impacto a $500 en BTC y ETH es **0.0bp**. Se
  arrastra **26bp**, el conservador. **42bp supera incluso al peor snapshot observado.**
- **Los libros no se evaporan, y eso refuta el ×3.** Elasticidad de la profundidad al movimiento
  absoluto **−0.02 a −0.07** (t entre −35 y −95): en el decil superior de movimientos la profundidad es
  el **80–94%** de lo normal, y el 1% mas delgado conserva el **32–67%** de la mediana.
- **Y NO rescata nada.** El bruto medio por evento de la familia es **+13.2bp**, por debajo de 15.6 y
  muy por debajo de 26: **sigue perdiendo**, −2.4bp en vez de −29bp. **Ningun veredicto se recalcula**;
  L042, L045 y L046 quedan como estan y **F3 sigue cerrada por gate humano**. Lo que cambia es el
  **liston de mecanismos futuros: 44bp → 26bp conservador / 16bp central** (D-054), asi que §12.1 pedia
  un umbral 1.7–2.7× demasiado alto. Un test fija que el coste revisado **nunca** baje de 13.2bp.
- **`RIESGO NUEVO` — la capacidad es el muro y va contra la intuicion** (D-055). Bajo 26bp: BTC $3.39M,
  ETH $1.06M, XRP $28.3k, DOGE $11.4k, ADA/LINK/SOL $7.8k, KAVA $1.9k, WAVES $861, SNX $756. A $500 por
  operacion **no muerde en 8 de 10**; a **$10,000** —$100k al 10%— solo lo soportan **4 nombres**.
  **La cuenta ×20 divide el universo operable por 2.5**, justo en los nombres delgados donde la familia
  de cascadas encuentra dislocaciones. §1 asumia que mas capital ayuda; aqui **encarece**.
- **`CORRECCION` propia, dos veces, registradas y no editadas.** (1) Mi primer cribado de artefactos
  **sumaba los dos lados** del libro, asi que un snapshot medio escrito podia esconderse detras del
  lado sano: por eso ETHUSDT marcaba **113bp** sobre un libro de $106M. Un taker cruza **un** lado, asi
  que el cribado va **por lado**; bien cribado son **13.0bp** y el culpable era **1 snapshot de
  39,169**. Fijado como test de regresion. (2) Los maximos de movimiento que lei como **7.4%** eran
  **aritmetica sobre huecos** de la serie; solo con snapshots contiguos el mayor movimiento real es
  **3.776%**, es decir **0.472× la escala de evento**. La primera lectura habria afirmado una cobertura
  que los datos no tienen.
- **Limite que manda sobre la transferencia:** los 12 simbolos son mayormente majors y el mas delgado
  medido tiene banda 1 de ~$690k. El numero revisado vale **para esa banda de liquidez**; para nombres
  mas delgados la constante **no se baja** sin sus propios datos. Cadencia ~43s, snapshots y no fills,
  sin reposicion ni cola, un mes tranquilo, y **no dice nada** sobre si algun mecanismo tiene bruto.
- **Chequeos:** 17 tests nuevos, suite completa `PASS`, lint sin errores ni avisos, ledger `verified`.
  Detalle en [[Execution Cost At Size]].

## 2026-08-05 — Limpieza de ramas: seis borradas, dos retenidas, cero commits perdidos (Claude Code)

- **Mandato explicito del usuario:** auditar y limpiar de forma segura las ramas locales y remotas
  obsoletas, con lista de verificacion por rama y prohibicion de asumir que un PR fusionado basta.
- **`CONFLICTO DECLARADO Y RESUELTO POR JERARQUIA`.** Tres fuentes chocaban. `CLAUDE.md` §8 prohibe
  «borrado destructivo». Y dos registros **de autoria propia** —`log.md` (2026-08-04) y
  `PROJECT_STATE` §4— decian que las ramas antiguas **no se borran** y quedan como punteros de
  procedencia. Por `CLAUDE.md` §2 el **mandato humano explicito es autoridad 1**, por encima del
  contrato (autoridad 2) y de cualquier nota del agente, y prevalece **el mas reciente**. Ademas no es
  borrado destructivo: cada ref borrada apuntaba a un commit **ancestro de `main`**, asi que ningun
  objeto quedo inalcanzable, no se reescribio historia y no hubo force-push. **Se borro el nombre, no
  la evidencia**, y el nombre quedo registrado.
- **Verificacion por rama, sin fiarse del estado del PR.** Para **cada** ref local **y** remota:
  `git rev-list --count main..ref` = **0** commits unicos; `git merge-base --is-ancestor ref main`
  correcto; sin worktree asociado; no base de ningun PR abierto; ninguna rama por delante de su
  upstream; **cero stashes**. El borrado local uso `git branch -d` —no `-D`— para que **git mismo**
  revalidara la fusion: las seis pasaron sin necesitar forzado.
- **Retenidas, con razon:** `main` (rama por defecto y unica base canonica) y
  `mission-09/impact-at-size` por **tres** razones independientes: PR **#11 abierto**, **2 commits no
  alcanzables** desde `main`, y es la rama del **worktree activo**.
- **Borradas en local y en `origin` (6):** `codex/mission-03-profitable-operation` (#4),
  `mission-09/crypto-opportunity-engine` (#5, #6, #7), `mission-09/thin-name-cascade-universe` (#8),
  `mission-10/external-quant-synthesis` (#9), `mission-11/execution-stack-synthesis` (#10),
  `mission/m02-autonomous-multi-horizon-alpha` (#3, y **base** del #4 ya fusionado).
- **`HALLAZGO` — tres ramas no tenian commit de merge que las nombrara.** Las de #8, #9 y #10. La
  causa es **mia**: al fusionar pase un `--subject` propio, que **sustituyo** el asunto por defecto de
  GitHub («Merge pull request #N from …/rama») y con el **saco el nombre de la rama del grafo**. La
  trazabilidad se sostiene por el registro del PR, por el **segundo padre** del commit de merge y por
  `PROJECT_STATE`; aun asi, antes de borrar nada se commiteo `artifacts/branch_provenance.json` con
  **SHA del tip y comando de restauracion** de cada rama, para que el rastro **no dependa de GitHub**.
  **Leccion registrada:** usar el asunto por defecto, o incluir el nombre de la rama en el propio.
- **Detalle no trivial:** el ref local de `mission/m02` estaba **93 commits por detras** de su remoto,
  asi que se registraron y verificaron **los dos tips** por separado; ambos ancestros de `main`.
- **Ya ausentes de antes**, no obra de esta limpieza: `mission/m01-autonomous-alpha-build` (#2) y
  `foundation/f00-b33-preflight-economic-spec` (#1). Es decir, borrar ramas fusionadas **ya tenia
  precedente** en este repositorio, lo que debilita la lectura absoluta de la nota que se sustituye.
- **Verificacion posterior completa:** `git fetch --prune` sin nada que podar; **2 ramas locales** y
  **2 remotas**; **1 PR abierto** (#11, `CLEAN`, base `main`); `main` identico a `origin/main`
  (`0 0`) y **sin tocar** (tip `78bc3b1`); **1 worktree**; los **7 tips** borrados siguen
  alcanzables desde `main` y sus objetos existen — **`ZERO_COMMITS_LOST: True`**; y los **2 commits**
  propios del PR #11 intactos.
- **No se fusiono el PR #11 ni se abrio mision nueva**, como pedia el mandato.


## 2026-08-06 — PR #11 fusionado con autoria propia, main canonico, y MISSION-12 abierta

- **PR #11 fusionado con autorizacion explicita del usuario.** Verificado antes: `MERGEABLE`/`CLEAN`,
  base `main` con merge-base **igual al tip de `main`** (lineal, sin rebase), 3 commits unicos, 14
  ficheros sin ningun blob de datos ni credencial, **360 tests + 30 subtests**, lint sin errores ni
  avisos, cadena del ledger `verified` (17 entradas), auditoria del floor economico devolviendo el
  `FLOOR_NOT_MET` esperado en F3 —sin regresion— y escaneo de secretos limpio sobre 17 ficheros.
- **Fusionado en LOCAL con `git merge --no-ff`, no por el servidor.** Un merge server-side registra
  `GitHub <noreply@github.com>` como committer; en local **autor y committer** son la identidad
  configurada del usuario. Identidad verificada antes de commitear: `user.name` y `user.email`
  coincidian ya con la cuenta GitHub, asi que **no se modifico** nada global.
- **Rama de #11 borrada** en local y en `origin` tras comprobar: `MERGED`, **0 commits unicos**,
  contenida en `main`, sin worktree —el worktree quedo en `main`—, ningun PR abierto que la use de
  base, y `git branch -d` sin necesitar forzado. El commit de merge **`8543440` la nombra**, esta vez
  con el asunto por defecto: se aplico la leccion de que un `--subject` propio saca el nombre de rama
  del grafo. Tip `edd5212` sigue alcanzable desde `main`.
- **`D-056` — los 26bp son evidencia condicionada, no una constante.** Mandato del usuario que
  cualifica D-054: usar ~26bp **solo** para simbolos, tamanos y condiciones de profundidad medidos;
  **no extrapolar** a los 206; usar coste **por simbolo y por tamano** donde haya datos, con la forma
  `13.0 + 100 × Q/N_ask + 100 × Q/N_bid`; **fallback conservador de 42bp** donde falten. Y se conserva
  intacta la conclusion: **bajar el hurdle no rescato ninguna estrategia anterior** —el bruto de la
  familia de cascadas, +13.2bp, queda por debajo incluso del estadistico mas generoso.
- **`D-057` — autoria Git exclusiva del usuario.** Nada de nombres de herramientas, proveedores ni
  modelos de IA, ni «agent», ni firmas automaticas, ni `Co-Authored-By` de terceros en commits, merges,
  PRs, ramas, titulos, cuerpos, logs, changelogs, trailers o metadatos. El cuerpo del PR #11 se limpio
  antes de fusionar. **Limite declarado:** los commits historicos ya fusionados conservan sus trailers;
  el usuario prohibio reescribirlos solo para retirar atribuciones, y hacerlo exigiria force-push.
- **Estado posterior verificado:** `main` = `origin/main` (`0 0`) en `8543440`, arbol limpio, **cero
  commits faltantes**, **ningun PR abierto**, **un worktree** sobre `main`, y los tips borrados
  alcanzables con SHA y restauracion en `artifacts/branch_provenance.json`.
- **`MISSION-12` abierta y registrada**, `mode: GREENFIELD_ECONOMIC_RESET`. Construccion economica
  desde primeros principios, no otra auditoria ni fase fundacional. MISSION-09 pasa a antecedente con
  su floor **todavia vigente** como gate. Rama neutral `mission-12/greenfield-build`. La mision **no se
  declara completa mientras `profitable_strategy_demonstrated=false`**.


## 2026-08-06 — G001 cerrada: el flujo agresivo no deja deriva operable, y la pared es cruzar la horquilla

- **Primera lineage greenfield de MISSION-12, con contrato congelado antes del primer numero.** El
  panel de 15m ya en disco trae `taker_buy_quote`, y un grep de todas las herramientas mostro que el
  flujo **solo se habia usado colapsado a un agregado diario** (`claude_intraday_features.py:124`).
  Flujo con resolucion de barra, emparejado con el movimiento que produjo, nunca fue senal aqui.
- **Modulo greenfield aislado** (`greenfield/flow_state.py`): cargador de panel propio y estadisticos
  causales propios, sin importar nada de las herramientas de cascadas. Los cortes por tercil
  sustituyen al rank completo porque el contrato solo necesita dos estadisticos de orden, asi que una
  cuantila vectorizada por dia hace el trabajo de una ordenacion por simbolo y dia.
- **Test de fuga, no afirmacion de fuga.** 14 tests, y el que importa recalcula **toda** la senal
  sobre una serie truncada y exige valores **bit-identicos** en el rango compartido, **incluida la
  pertenencia a celda**. Ademas se perturba la barra t y todo lo posterior y se comprueba que sigma y
  los umbrales en t **no se mueven**. `forward_return` mira adelante a proposito porque es la
  etiqueta, no la senal, y un test fija que entra en el open de t+1 y **nunca** lee el precio de la
  barra de decision.
- **`C1` — ninguna celda pasa el floor economico.** Con **~2 millones de operaciones por celda** sobre
  **1,792 dias**, el mejor de los 12 estadisticos declarados es **+1.54bp** bruto (MOVE_WITHOUT_FLOW,
  h=16) contra **42bp** de coste: falta por **40.5bp**, y su IC bootstrap 95% **incluye el cero**.
  Veredicto de **magnitud, no de potencia**.
- **`C4` a la vez, y es el hallazgo real.** `OFI_SHUFFLED` —permutar el flujo entre simbolos dentro del
  mismo timestamp, conservando volatilidad y estructura temporal— **reproduce** los resultados: la
  parte atribuible al flujo queda entre **−1.31bp y +1.92bp**, y en la celda mejor son **+0.44bp**. Lo
  poco que habia era **estructura de volatilidad, no flujo**.
- **Lo que se conserva:** `VACUUM` es negativa y **estable en ambas mitades** (−1.05→−1.14,
  −3.49→−1.47, −3.49→−1.43) con acierto 0.450–0.479. Ir **con** el agresor hacia libro delgado pierde
  ~2bp. Es reversion tras agresion, con el signo correcto, y **ese es el retorno que cobra quien
  provee liquidez**.
- **`CORRECCION` de mi propio diseno de controles.** `SIGN_FLIPPED` **no informa** sobre una media de
  retorno por operacion: invertir el lado **niega la media por construccion** y el control no puede
  fallar. Comprueba consistencia de codigo, no realidad de la senal. Lo puse en el contrato como si
  fuera un control real; no lo era aqui. Registrado, no borrado.
- **`D-059` — dos familias independientes mueren contra la misma pared.** Cascadas **+13.2bp** bruto y
  flujo **+1.54bp** maximo, las dos contra **42bp**. No las mata el alpha: las mata el **coste**, y
  todo lo medido asume **cruzar la horquilla en las dos patas**. En USD-M tier 0 el fee maker es
  **2bp** contra **5bp** taker y una pasiva **no paga horquilla**: un round trip maker-maker ronda los
  **4bp** frente a 42bp, **~10×** menos hurdle, mucho mas que cualquier mejora plausible del bruto.
- **Siguiente prioridad:** medir si la **ejecucion pasiva** convierte alguna ventaja medida en neto
  positivo, con **fill conservador** —llenar solo si el precio negocio realmente el nivel, lo que por
  construccion solo pasa cuando el mercado se movio en contra— y con la **seleccion adversa medida, no
  asumida**. No reabre nada: L042, L045, L046 y G001 quedan cerradas con coste taker. Es una pregunta
  nueva sobre el **metodo de ejecucion**.
- **Chequeos:** 374 tests + 30 subtests `PASS`, 1 skip; lint sin errores ni avisos.


## 2026-08-06 — G002 cerrada `C1`: la pasiva baja el coste, sigue perdiendo, y el cuello real es coste/magnitud

- **El control era el objeto del estudio.** Publicar por debajo del mercado y llenarse solo cuando el
  precio baja mejora la entrada para **cualquier** senal, incluida ninguna: eso es rebote de horquilla,
  no alpha. Cuatro conservadurismos declarados antes del primer numero: penetracion estricta como
  sustituto de la cola, toda salida no llenada forzada a cierre taker, ambiguedad intrabarra resuelta en
  contra, y los no-fills contados como cero en vez de descartados.
- **`C1` — `RANDOM` pierde en las nueve celdas** de la rejilla (k, m): de **−17.56** a **−3.71bp por
  senal**, con el primario en **−10.15bp**. Tasa de fill 0.776 / 0.594 / 0.315 al alejar la orden 0.25σ,
  0.5σ, 1σ.
- **La cifra que importa: la seleccion adversa vale ~17bp por fill.** `RANDOM` da **−17.08bp por
  operacion llenada** con fees de solo 4–8.5bp, asi que el bruto de un fill pasivo aleatorio es de
  **−9 a −13bp**. Eso es lo que cuesta conseguir un fill pasivo.
- **Y es PLANA en la distancia, que es lo que cierra la ruta.** El neto por senal mejora al alejar la
  orden e invita a extrapolar, pero el neto **por fill** apenas se mueve: **−17.71, −17.08, −16.52** con
  m=0.5 al pasar k de 0.25 a 1.0, mientras el fill cae de 0.776 a 0.315. La mejora es **dilucion por no
  operar**, no economia. Alejar la orden compra **menos** fills, no mejores.
- **Las senales baten al control, y por eso no basta.** `VACUUM_REVERSION` **+2.73bp** y
  `DISLOCATION_REVERSION` **+0.77bp** sobre `RANDOM`: la senal de G001 es real y **reaparece de forma
  independiente** en un diseno distinto. Pero +2.7bp contra ~17bp es **un cuarto** de lo necesario: no
  falta precision, falta un **orden de magnitud**.
- **Hallazgo lateral: el target apretado destruye valor.** La clausula P5, que fuerza **todas** las
  salidas a cierre taker, sale **mejor** que el primario: **−6.34** contra **−10.15**. El target de 0.5σ
  corta la cola favorable y eso cuesta mas que los 4.5bp extra de fee; tras un fill pasivo el precio
  **sigue revirtiendo mas alla**. Confirma **D-048** desde otro angulo.
- **Sesgo del modelo de fill: declarado y SIN signo.** La penetracion estricta **sobre-selecciona**
  fills adversos (pesimista), pero la posicion en cola implica que penetrar **no garantiza** fill
  (optimista). Estos datos no resuelven cual domina, asi que la ruta se cierra **con esta evidencia** y
  reabrirla exige **datos de libro**, no un supuesto mas amable.
- **`CORRECCION` — dos defectos mios.** La primera corrida devolvio **NaN en todo**: las operaciones
  cuya barra de salida no tenia precio —simbolo deslistado a media posicion— se puntuaban igual. Ahora
  se **excluyen y se cuentan**; ponerlas a cero afirmaria un resultado plano para un deslistado. Y peor:
  **la logica de veredicto leyo ese NaN como aprobado**, porque `NaN <= base` es falso y la cadena caia
  en «la senal bate al bounce» sobre un estudio que no habia calculado nada. Ahora un estadistico no
  finito es `VOID`, `aggregate()` levanta excepcion, y un test construye la entrada exacta que lo habria
  cazado. Sin mirar los numeros habria reportado un hallazgo positivo de una corrida vacia.
- **`D-061` — el cuello no es el coste: es el cociente coste/magnitud.** D-059 dijo «la pared es el
  coste» y eso era **incompleto**. La pasiva **si** bajo el coste —de 42bp de cruce a ~21bp entre
  seleccion adversa y fees— y **siguio sin bastar**, que es la prueba. A 15 minutos la senal disponible
  mide 1–13bp y el cociente es adverso por construccion. **A horizonte diario** el movimiento tipico de
  un alt ronda **400bp**, el coste deja de morder, y **la unica economia neta positiva en 46 lineages es
  la diaria** (L035, 7.49% anual, Sharpe 1.367). Corolario incomodo: el giro de MISSION-09 al intradia
  movio el proyecto **hacia el horizonte donde el coste domina**.
- **Siguiente prioridad:** subir el **Sharpe** por **amplitud**, no el retorno por operacion. Por
  IR ≈ IC × √amplitud, el proyecto nunca ha probado su clase de senal diaria sobre el **universo causal
  point-in-time de 206 simbolos** con construccion neutral al mercado: **cero de 46 lineages**. Multiplica
  amplitud sin exigir mas IC, y a ese horizonte el coste no es vinculante.
- **Chequeos:** 390 tests + 30 subtests `PASS`; lint sin errores ni avisos.
## 2026-08-07 — synthesis | memoria compartida compilada y checkpoint prospectivo verificado

- Se reutiliza la bóveda existente y se añaden cinco vistas focales: estado económico, memoria de
  alpha, métodos cuantitativos, datos/señales y execution/runtime. `index.md` queda reducido a router;
  [[Schema]] fija query, ingest, supersession y compaction. La evidencia raw no se duplica.
- El backfill focal integra G006–G008: ninguna pantalla greenfield sobrevivió; la reconstrucción de
  momentum/carry no reproduce L035; el cuello compilado es magnitud/persistencia/turnover/ejecución/
  cola. Queda explícito que ML, modelos probabilísticos/estado y procesos estocásticos no han sido
  usados materialmente como motor de alpha.
- Checkpoint prospectivo: ledger verificado con 20 entradas (8 reconciliaciones, 8 health, 4
  decisiones de cascada), todas las decisiones `FLAT`, cero settlements y cero PnL prospectivo.
  L035 continúa en warmup; no cambia `profitable_strategy_demonstrated=false`.
## 2026-08-07 — synthesis | G009 no aprende gross edge y G010 conserva el prior

- G009 ejecutó cinco modelos causales bajo un único walk-forward sobre TRAIN. Ridge, logística,
  boosting, cuantiles y ensemble quedaron entre −3.46% y −6.56% neto; ninguno sobrevivió.
- El diagnóstico previo a cualquier nueva especificación separó gross y coste: gross anual entre
  −0.28% y +0.70%, coste entre 3.54% y 6.31%. No era una señal rentable cara; era ausencia de señal
  y turnover adicional. La corrida inicial fallida por schema del champion quedó `VOID` y no produjo
  artefacto; el adaptador se corrigió sin cambiar modelos ni gates.
- G010 formula una pregunta distinta y congelada: mantener intacto L035 y aprender sólo una
  meta-política causal de exposición, replayada en el motor económico completo.

## 2026-08-07 — synthesis | G010 produce un survivor limitado, no un challenger

- La meta-política boosted elevó neto de 6.97% a 8.36% y crecimiento geométrico de 6.75% a 8.10%
  sobre fechas walk-forward idénticas. Fue el único modelo que pasó el screen.
- No pasó superioridad: delta de retorno +1.38pp < +2pp, delta Sharpe +0.043 < +0.15, DD 11.23%
  contra 9.13%, ES peor y cuatro de once ventanas negativas. G010b congela la auditoría pareada de
  la diferencia; no se cambian thresholds, features ni modelo.

## 2026-08-07 — synthesis | G010b cierra upsize y aísla abstención

- Bootstrap pareado del delta: +1.38pp, CI95 −0.89…+4.66, P(delta>0)=0.92; 6/11 ventanas positivas.
  Causalidad por truncamiento `PASS`; estabilidad, monotonicidad y riesgo `FAIL`.
- Los estados adversos realizan −9.07% anual a 0.5×; normal 13.74% a 1×; supuesto high 7.37% a
  1.5×. G011 queda congelado antes de medir: `FLAT` en forecast negativo, 1× en otro caso.

## 2026-08-07 — synthesis | G011 mejora la economía pero falla estabilidad

- G011: 8.87% neto, 8.88% geométrico, Sharpe 1.035, DD 9.03%, ES95 −0.943% contra L035 6.97%,
  6.75%, 0.744, 9.13% y −1.075% en fechas iguales.
- Falla por contrato: +1.90pp <2pp, 6/11 ventanas, segunda mitad −1.03pp y CI95 −1.01…+5.56pp.
  G012 congela adquisición pública TRAIN-only de OI/posicionamiento y su prueba incremental.

## 2026-08-07 — update | posicionamiento cerrado por coste operativo; G013 congelado

- G012/G012c no produjeron panel: 58,440 ZIPs diarios excedieron stops de 2 y 10 minutos. Ningún
  parcial se modeló. G012b quedó `VOID` antes de evaluar al detectar que B33 entra en SELECTION en
  2024; esos valores permanecen excluidos.
- G013 congela una pregunta distinta con datos existentes: HMM gaussiano causal de dos estados,
  acción `FLAT`/L035 según utilidad resuelta en training y replay económico completo.

## 2026-08-07 — synthesis | G013 cerrado y G014 detenido en gate humano

- G013: 8.90% neto contra L035 9.15% en fechas iguales; delta −0.25pp, ambas mitades negativas.
  Ambos estados tuvieron utilidad positiva, así que el HMM no identificó régimen de abstención.
- G014 congela DEVELOPMENT 2021-12..2023-12 y una evaluación incremental de sensores en B33
  SELECTION 2024. No se abrió ningún objeto SELECTION.

## 2026-08-07 — decision | 10× sin leverage reorienta MISSION-12

- D-066 fija la frontera como equity final ≥10× en ~12 meses, neta, con gross ≤1; L035 continúa
  prospectivo pero ya no gobierna la prioridad por su techo de un dígito anual.
- G015 queda congelado antes del primer resultado sobre DEVELOPMENT: first-passage de movimientos
  +10% netos, distribución, duración, LONG/SHORT/FLAT y capital recycling en el universo causal 396.
  G014/B33 permanece sin abrir y no bloquea.

## 2026-08-07 — synthesis | G015 cierra barreras fijas; G016 preserva la cola

- G015 produjo −29.74% geométrico anual, Sharpe −1.325, DD 77.49% y ruina bootstrap 87.75%; el
  target rate seleccionado (28.2%) no alcanzó el ~35% económico aunque el oracle confirmó magnitud.
- Sin retuning, G016 queda congelado para aprender P(+10%) y utilidad 14/30d con payoff sin target
  de salida, invalidación adaptativa y gross ≤1. Es una pregunta de persistencia de cola, no otro
  estimador de la misma barrera.

## 2026-08-07 — synthesis | G016 corrige payoff; G017 añade participación real

- G016: +2.16% geométrico, DD 12.49%, sin ruina; 13 trades a +7.23% medio y 97.46% FLAT. Preservar
  la cola corrigió el signo, pero OHLCV no genera identificación/frecuencia compatible con 10×.
- G017 queda congelado para comparar BASE vs OI/mark/funding/intraday sobre B33 DEVELOPMENT. B33
  SELECTION 2024 no se toca.

## 2026-08-07 — synthesis | G017 cierra sensores internos; G018 congela spot externo

- G017 SENSORS: −5.48% geométrico, Sharpe −0.882 y P(delta>0)=15.35%; BASE estuvo FLAT. OI,
  mark y funding del mismo perp no discriminan episodios suficientes.
- G018 congela adquisición y comparación Coinbase spot vs Binance perp sólo en 2021-12..2023;
  B33 SELECTION/CONFIRMATION permanecen cerrados.

## 2026-08-07 — synthesis | G018 débil; G019 cambia a portfolio lifecycle

- G018 CROSS_VENUE: +1.01% geométrico contra −0.22% BASE, pero seis trades, 2/6 ventanas y
  P(delta>0)=64.8%; información incremental real pero económicamente insuficiente.
- G019 congela un asignador online de sleeves, con cohortes post-listing 7–30 y 31–90d separadas de
  nombres establecidos y costes 84bp; no modifica L035 ni su gate de 90d.

## 2026-08-07 — synthesis | G019 cierra listings; G020 congela beta de régimen

- G019 quedó FLAT bajo los hurdles 10×; early/discovery long y short fueron destructivos y ningún
  primitivo ofreció economía/riesgo material.
- G020 congela HMM causal de tres estados con acciones LONG/SHORT/FLAT sobre high-beta, gross 0.9 y
  salida por transición, un payoff distinto de L035 y de los eventos anteriores.

## 2026-08-07 — checkpoint | G020 cierra el dominio histórico actual

- G020 quedó `FLAT` en 973 días scored: ningún estado LONG/SHORT estimado exclusivamente en training
  alcanzó utilidad `ln(10)/365` y P(campaña +10%)≥0.5. El control HMM de dos estados también quedó
  plano.
- Forzar exposición destruyó geometría: always-long −20.92% anual, DD 77.86% y ruina 65.25%;
  always-short −69.93%; BTC60-sign −63.70%. El +17.84% aritmético de always-long era una lectura
  engañosa frente a equity final 0.535×.
- D-072 cierra nuevas búsquedas sobre los dominios históricos OHLCV/listing/OI-funding/spot diario.
  La frontera 10× no se rebaja. Sólo sigue evidencia prospectiva genuina o un split sellado con
  autorización humana explícita; G014/B33 permanece cerrado y abrirlo sigue desaconsejado.
- Rama publicada y PR #13 abierto contra `main` con autoría exclusiva del usuario:
  `https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/pull/13`.

## 2026-08-07 — correction | 10× no es hurdle local; DEVELOPMENT reabierto

- Mandato humano D-073 corrige la inferencia global, no los contratos ni resultados de G015–G020:
  10× pertenece al sistema completo; cada componente se juzga por contribución marginal e independencia.
- El conjunto de señales agresivas aspira a ≥+10% neto medio realizado sobre la distribución completa,
  no a un target artificial por trade. `PROSPECTIVE_ONLY` queda retirado; L035 sigue inmutable y B33
  permanece sellado mientras DEVELOPMENT busca información causal nueva.

## 2026-08-07 — error/retraction | primer run G021B VOID por unidad temporal

- El primer replay broad cargó timestamps `datetime64[us]` de pandas 3 como si fueran nanosegundos;
  los 23 OI incrementales quedaron vacíos y los 280 eventos coincidieron exactamente con G021 narrow.
- Resultado y trades se conservan como `_void_timestamp_unit` (SHA256 resultado `3f4fb955...`, trades
  `d9f13435...`) y **no son evidencia económica**. Se corrige sólo ingestión `us→ms`; contrato,
  thresholds, universo, costes, policy y splits permanecen congelados antes de repetir.

## 2026-08-07 — checkpoint | forced flow directo crea componente material y shadow operativo

- G021B válido amplió la fuente directa COIN-M a 33 mercados: 571 eventos, 45 trades, equity
  1.03945× en 127 días, +11.76% geométrico anualizado, Sharpe 1.480, DD 1.60%, ES95 −0.958%,
  +0.922% medio/trade y +0.415% bajo 84bp. Aportó +11.12pp/año de log-growth a L035 con correlación
  activa −0.033. No promociona por primera mitad, 2/5 ventanas, ES combinado y muestra agresiva.
- G022 cluster quedó FLAT; G023 Coinbase 5m seleccionó cero OOS; G024 beta-neutral perdió mientras
  el control alt unhedged fue positivo; G026 hazard previo a la liquidación perdió 28.0% geométrico
  con 162 señales y OI/funding empeoró la ablación. D-074 conserva únicamente la respuesta
  post-evento absoluta G021B; no se retunea ninguna especificación consumida.
- G025 probó disponibilidad post-sello sin abrir valores: 9/9 `liquidationSnapshot` COIN-M dieron
  404 y el control kline dio 200. No se sustituyó el input. G025A congeló y arrancó el stream oficial
  merged UM/CM `!forceOrder@arr`, read-only y sin órdenes.
- La documentación mostraba `st` a nivel evento, pero el payload live lo entregó dentro de `o`.
  Antes de aceptar un evento se detuvo el collector, se añadió compatibilidad cerrada para ambas
  ubicaciones y regresión. Tras reinicio: `CONNECTED`, cero reconnects/malformed y primer snapshot
  in-universe ETCUSDT SELL recibido `2026-08-08T01:10:27.498864Z`; economía aún no resuelta.

## 2026-08-09 — infrastructure | downloaded data consolidated under TRADING_DATA_ROOT

- D-075 establece el resolver único `TRADING_DATA_ROOT/Downloaded`, sin fallback local, con layout
  venue/market/type/resolution/representation y adquisición incremental de cobertura ausente.
- Inventario SHA-256: 22,979 archivos, 2,399,203,445 bytes y cero exact duplicates contra el
  `TradingData` existente. Copia global verificada completa; después se retiraron 22,882 archivos y
  2,380,932,856 bytes exclusivamente bajo `data/`.
- Paneles, features, freezes, manifests, resultados, ledgers, G025A vivo y B33 quedaron intactos.
  Once adquisiciones históricas (97 archivos) se copiaron a la raíz activa pero conservaron su path
  anterior por reproducibilidad. Un árbol rotulado `duplicate-safe` quedó preservado: los NPZ
  coinciden, su manifest no.

## 2026-08-20 — archive maintenance | global prior-art gate

- Installed the mandatory `Trading` global retrieval/PREWORK gate in both agent
  contracts and corrected the stale statement that called the vault a legacy lab.
- No scientific result, runtime, forward-ledger entry, data, secret, holdout or
  economic status changed. The sensitive local ledger remains untouched/unpublished.
- Maintenance tag: `archive-final-20260820-global-memory`; the original archive tag
  remains the immutable scientific baseline.

## 2026-08-29 — archive maintenance | portable credential path and canonical root correction

- `runtime/venue.py` no longer hard-codes an author-machine credential path. The authorised
  Demo `.env` now resolves through `runtime.venue.secrets_path()`: `CRYPTO_FUTURES_DEMO_ENV`,
  then `TRADING_SECRETS_ROOT\binance-demo.env`, then `~/.crypto-futures/binance-demo.env`.
  Behaviour on a machine without the file is unchanged — `VenueUnavailable`, no signed call —
  and the secrets discipline (memory only, never logged) is untouched. Anyone re-enabling the
  retired shadow runtime must now set one of those variables.
- The canonical repository/vault root recorded in `PROJECT_STATE.md` §2, `AGENTS.md` and
  `CLAUDE.md` was stale: the archive lives under
  `Desktop\TradingArchive\repositories\crypto-futures-autonomous-alpha`. Vault id
  `d9259a688e9cf941` is unchanged.
- No scientific result, verdict, split, freeze, holdout, ledger entry, artifact hash or
  economic status changed. `profitable_strategy_demonstrated=false` remains the canon. The
  40-entry local forward ledger remains uncommitted and unpublished.
- Historical mission specs, decisions and checkpoints keep their original paths: they are
  append-only provenance describing where the work happened at the time.

## 2026-08-29 — archive maintenance | wiki reconciliation against the AF-0015 canonical re-audit

- Cross-checked this archive's wiki against
  `GlobalKnowledge/20_CROSS_REPO_AUDITS/Repo_02_Crypto_Futures_Autonomous_Alpha/AUDITORIA_02_CRYPTO_FUTURES_AUTONOMOUS_ALPHA_CANONICA.md`
  and verified its material data correction directly against `TRADING_DATA_ROOT`: the G021B
  33-market forced-flow corpus no longer resolves on disk. Only `BTCUSD_PERP` liquidation data
  survives (472 files, 37,055 events, through 2024-10-14); Binance still publishes no USD-M
  liquidation tape. `[[DATA_ASSETS]]` and `[[UNDERUSED_ASSETS]]` corrected accordingly; the 127-day
  G021B result itself is unchanged and remains preserved as historical, non-reproducible evidence.
- Recorded two further confirmed forensic corrections in `[[ENGINEERING_LINEAGE]]`: entry-bar
  execution-volume leakage in `alpha_engine/multi_horizon.py:519`, and an Expected Shortfall
  metric in `tools/claude_l041_cascade_engine.py:477` diluted by inactive days. Neither changes a
  terminal verdict.
- Recorded that B33-09 and B33-10 are one executed policy, not two, because `exit_on_state_flip`
  never reached the execution path (`[[ECONOMIC_LINEAGE]]`, `[[FINAL_OVERVIEW]]`). `NO_PASS`
  unchanged.
- Added a `[[PROVENANCE]]` pointer to the external canonical re-audit. Ran `tools/wiki_lint.py`:
  157 Markdown files, 64 wiki pages, 558 wikilinks, zero errors, zero orphans found by manual
  inbound-link check. No orphan pages, broken links or semantic duplicates found requiring repair.
  No scientific result, split, freeze, holdout, ledger entry or economic status changed.

## 2026-12-22 — archive maintenance | public offline edition

- Added a supported offline route: two synthetic examples, their tests, a generated figure, public
  guides, an Apache-2.0 license, third-party notices and a CI workflow (D-076).
- Replaced the assistant contracts and section 0 of `PROJECT_STATE.md` with archive maintenance
  rules, and marked the runtime, mission, split and dataset pages as historical.
- `tools/wiki_lint.py` no longer requires `PROJECT_STATE.md` to name the current branch when the
  project status is archived. A regression test covers both cases.
- No scientific result, verdict, split, freeze, fixture, ledger entry or economic status changed.

## 2026-12-26 — archive maintenance | release visibility and branch cleanup

- Linked `v0.1.0-offline-archive` from the README and corrected the wording of the third-party notice link.
- Confirmed that `opensource/prepare-archive` (`a4beb22a4117a97e120960019cece0383f2b71f9`)
  and `docs/readme-wording` (`2fba94c5f7056e21527c9d2dbf8d2aabb6f54683`) were already
  integrated by PRs #17 and #18. Their commits remain in `main` when the obsolete branch references
  are removed. The temporary maintenance branch is retired after its PR is merged.
- The banner and example figure remain current. Scientific records, frozen files, runtime code,
  tags and the published release are unchanged.
