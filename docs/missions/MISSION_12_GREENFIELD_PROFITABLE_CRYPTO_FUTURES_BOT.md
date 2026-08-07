---
id: MISSION-12
name: Greenfield Profitable Crypto Futures Bot
status: ACTIVE
issued_by: USER
issued_at: 2026-08-05
project: crypto-futures-autonomous-alpha
canonical_root: C:\Users\israe\Desktop\crypto-futures-autonomous-alpha
canonical_vault_id: d9259a688e9cf941
mode: GREENFIELD_ECONOMIC_RESET
supersedes_strategy_assumptions: true
preserves_evidence: true
human_gates:
  - sealed_splits
  - real_capital
  - mainnet
  - new_credentials
  - irreversible_actions
  - publication_or_license_risk
---

# MISSION-12 — GREENFIELD PROFITABLE CRYPTO FUTURES BOT

## 0. Mandato directo del usuario

Construye desde primeros principios el mejor bot autónomo posible de futuros cripto, principalmente para Binance, usando todo lo aprendido en el proyecto actual, en el laboratorio anterior y en las fuentes externas estudiadas.

Esta misión no es otra auditoría, otra fase fundacional ni otra búsqueda de documentación. Es una misión de construcción económica.

El objetivo es encontrar, validar, integrar y operar un sistema con ventaja neta real.

Comenzar desde cero significa:

- abandonar supuestos estratégicos heredados;
- no quedar atado a L035, cascadas, reversión, cross-sectional ranking, holdings fijos ni ninguna arquitectura anterior;
- no promover “el menos malo”;
- no conservar código, modelos o decisiones solo porque ya costaron tiempo;
- poder crear mecanismos, modelos, datos, arquitecturas y sleeves completamente nuevos;
- reutilizar únicamente componentes que superen una evaluación explícita de valor;
- preservar toda la evidencia y los resultados negativos para no repetir errores.

Comenzar desde cero no significa borrar conocimiento, historia, seguridad o evidencia.

El laboratorio anterior y las investigaciones recientes deben funcionar como memoria adversarial:

- qué no funcionó;
- por qué no funcionó;
- qué errores científicos aparecieron;
- qué componentes sí demostraron valor;
- qué riesgos operativos ya fueron identificados;
- qué caminos no deben repetirse sin nueva evidencia.

El agente tiene libertad intelectual y operativa total sobre DEVELOPMENT reversible.

---

## 1. Objetivo económico

### 1.1 Objetivo por señal agresiva

**Delta humano 2026-08-07.** La aspiración es que el conjunto de señales agresivas aceptadas pueda
sostener **≥+10% neto medio realizado por señal** sobre la distribución completa: winners, losers,
invalidaciones, costes, missed fills y tails. Es una propiedad a demostrar del conjunto, no un target
artificial ni una garantía por trade.

No se fabrica el promedio mediante selección retrospectiva, leverage, eliminación de pérdidas o
profit caps. Un componente por debajo de esa media sigue siendo valioso si incrementa materialmente
el crecimiento geométrico del portfolio o aporta apuestas verdaderamente independientes.

Toda oportunidad agresiva debe incluir, antes de operar:

- probabilidad calibrada de alcanzar un payoff económicamente material;
- probabilidad de tocar la invalidación;
- payoff esperado;
- expectativa neta;
- MAE y MFE esperados;
- holding esperado;
- coste esperado y adverso;
- pérdida beyond-stop;
- liquidación;
- incertidumbre;
- capacidad;
- contribución al riesgo de ruina.

### 1.2 Objetivo anual

El usuario establece como frontera económica mínima deseada para el sistema completo:

**1,000% de crecimiento anual sobre la inversión inicial.**

**Delta humano 2026-08-07.** Para la línea activa esta frontera se evalúa sin ambigüedad como
**equity final ≥ 10× equity inicial en aproximadamente 12 meses, neta de costes y sin
apalancamiento**. La cifra de 1,000% ya escrita se conserva como frontera aspiracional del mismo
orden de magnitud; este delta sustituye únicamente la ruta de usar leverage para alcanzarla.

Esta es una ambición vinculante para orientar la búsqueda hacia mecanismos con techo económico extraordinario.

No es:

- una garantía;
- una cifra que pueda declararse con un backtest aislado;
- una extrapolación lineal de semanas favorables;
- permiso para aplicar leverage sobre expectativa negativa;
- permiso para ocultar drawdown o ruina;
- permiso para retocar después de observar TEST;
- permiso para fabricar frecuencia.

El sistema debe investigar si esa frontera es alcanzable mediante una combinación de:

- alpha real;
- frecuencia suficiente;
- independencia entre apuestas;
- reinversión;
- múltiples sleeves;
- long y short;
- varios símbolos;
- varios horizontes;
- capital recycling y compounding sin leverage en la línea activa;
- control de drawdown;
- preservación de capital.

**La frontera 10× pertenece al sistema completo, no a cada sleeve, modelo, régimen, señal, horizonte
o componente.** Cada componente se juzga por contribución marginal al crecimiento geométrico, riesgo,
capital requerido e independencia. Exigir `ln(10)/365` a cada sleeve local puede destruir alpha útil y
no representa este mandato.

La métrica central debe ser crecimiento geométrico neto y reproducible, no retorno bruto aislado.

### 1.3 Apalancamiento

Para la línea de investigación activa, el leverage queda fijado en **1× o menos**: no cuenta como
mecanismo para acercarse a la frontera terminal. Las reglas siguientes se conservan para cualquier
investigación futura distinta que requiera autorización y para no degradar los controles ya
documentados.

El apalancamiento está autorizado dentro de investigación, simulación, shadow y Demo.

Puede utilizarse para multiplicar una ventaja ya demostrada.

Nunca debe utilizarse para convertir una estrategia negativa o marginal en una estrategia aparentemente rentable.

Antes de promover un nivel de leverage deben medirse:

- retorno subyacente;
- retorno neto sobre margen;
- volatilidad;
- stop;
- gap;
- slippage;
- funding;
- liquidation price;
- mantenimiento de margen;
- correlación entre posiciones;
- pérdida simultánea;
- risk of ruin;
- Expected Shortfall;
- sensibilidad a errores del modelo.

La misión debe buscar una distribución de señales agresivas cuyo neto medio realizado pueda acercarse
o superar +10%, sin descartar componentes útiles por no conseguirlo aisladamente.

No debe imponer un target o stop artificial que destruya la cola favorable del mecanismo.

---

## 2. Cada minuto es una oportunidad

El bot final debe observar y actualizar el mercado continuamente.

Como mínimo, debe existir una ruta que procese información a 1m, 5m o 15m.

Cada minuto puede producir una de estas decisiones:

- abrir long;
- abrir short;
- mantener;
- aumentar;
- reducir;
- tomar parcial;
- mover protección;
- cerrar;
- cancelar;
- abstenerse;
- permanecer FLAT.

Cada minuto es una oportunidad de reevaluar.

No es una obligación de operar cada minuto.

La frecuencia debe provenir de:

- cobertura amplia;
- varios mecanismos;
- varios símbolos;
- varios horizontes;
- eventos auténticos;
- oportunidades netamente favorables.

No debe provenir de bajar thresholds hasta operar ruido.

Medir siempre:

- oportunidades evaluadas por minuto;
- oportunidades elegibles por día;
- trades por día;
- tiempo entre señales;
- duración;
- solapamiento;
- independencia;
- costes por frecuencia;
- porcentaje de tiempo FLAT;
- oportunidades omitidas;
- falsos positivos.

El sistema no puede quedar limitado a esperar días o semanas para cada señal. Un sleeve escaso puede permanecer, pero el sistema completo debe buscar mecanismos frecuentes y complementarios.

---

## 3. Fuentes de conocimiento obligatorias

### 3.1 Repositorio histórico

Auditar como fuente primaria de evidencia negativa y componentes reutilizables:

https://github.com/israelcervantes31416/crypto-futures-quant-lab.git

El repositorio histórico no es arquitectura canónica para la nueva construcción.

Extraer:

- resultados de B5/B5.1/B7/B9/B10/B11/B12;
- razones de NO_PASS;
- sesgos detectados;
- errores de costes;
- turnover;
- concentración;
- PBO;
- IC;
- estabilidad;
- runtime;
- intent authority;
- Position/ledger semantics;
- reconciliación;
- stops;
- partial fills;
- restart recovery;
- exactly-once;
- Demo;
- guards;
- datasets;
- pruebas;
- componentes reusable candidates.

Registrar explícitamente:

- REUSE;
- REIMPLEMENT;
- REFERENCE_ONLY;
- REJECT.

No importar estrategias o arquitectura por defecto.

### 3.2 Fuentes matemáticas y científicas estudiadas

- https://github.com/LechGrzelak/Computational-Finance-Course.git
- https://github.com/wilsonfreitas/awesome-quant.git
- https://github.com/stefan-jansen/machine-learning-for-trading.git
- https://github.com/cantaro86/Financial-Models-Numerical-Methods.git

Conservar como horizonte intelectual:

- labels económicos;
- target-before-stop;
- first passage;
- MFE/MAE;
- temporal validation;
- purging;
- embargo;
- multiple-testing control;
- calibración;
- conformal uncertainty;
- gradient boosting;
- modelos temporales;
- Kalman;
- estados dinámicos;
- OU;
- hitting times;
- jump processes;
- Lévy;
- Heston;
- Monte Carlo;
- optimal stopping;
- risk and cost modeling.

No asumir que estos métodos crean alpha.

Usarlos únicamente cuando respondan una pregunta económica concreta.

### 3.3 Fuentes de ejecución y agentes estudiadas

- https://github.com/freqtrade/freqtrade.git
- https://github.com/ccxt/ccxt.git
- https://github.com/hummingbot/hummingbot.git
- https://github.com/TauricResearch/TradingAgents.git

Conservar:

- truncation/lookahead invariance tests;
- recursive sensitivity tests;
- ambiguous-timeout taxonomy;
- pre-send order persistence;
- deterministic client order IDs;
- REST/WebSocket reconciliation;
- snapshots and deltas;
- order lifecycle;
- exchange-hosted stop failure modes;
- Controller–Executor separation;
- structured outputs;
- adversarial hypothesis review.

Rechazar por defecto:

- estrategias públicas como alpha;
- backtest externo como autoridad;
- LLM como trader;
- consenso multiagente como probabilidad;
- migración a frameworks;
- código GPL/AGPL en el núcleo sin gate;
- market making o arbitraje sin economía neta demostrada.

---

## 4. Principios no negociables

### 4.1 Economic-first

Toda actividad debe responder:

¿Aumenta de forma realista la probabilidad de producir PnL neto, estable y escalable?

No crear infraestructura sin una ruta económica inmediata.

No iniciar nuevas cadenas de misiones fundacionales.

No convertir validación, documentación o arquitectura en el producto.

### 4.2 Evidencia antes de promoción

No promover:

- el candidato menos negativo;
- un resultado bruto;
- un resultado sin costes;
- un resultado concentrado;
- un modelo con AUC sin utilidad;
- una probabilidad de tocar target sin economía de trade;
- un Sharpe de una ventana conveniente;
- una estrategia que necesita leverage para ser positiva;
- un resultado que desaparece con costes adversos;
- un resultado que depende de un solo símbolo, año o régimen.

### 4.3 No retuning retrospectivo

Antes de cada campaña material congelar:

- hipótesis;
- mecanismo;
- datos;
- universo;
- timestamps;
- frecuencia;
- labels;
- features;
- modelos;
- hiperparámetros o search budget;
- costes;
- sizing;
- stops;
- exits;
- controles;
- criterios de promoción;
- criterios de cierre;
- siguiente acción por verdict.

Una modificación posterior crea una nueva lineage.

### 4.4 Separación de evidencia

Mantener separados:

1. TRAIN;
2. VALIDATION;
3. TEST o CONFIRMATION;
4. shadow prospectivo;
5. Demo;
6. mainnet;
7. PnL modelado;
8. PnL simulado;
9. PnL prospectivo;
10. PnL ejecutado.

No abrir splits sellados sin gate humano.

### 4.5 Seguridad

No:

- mainnet;
- capital real;
- withdrawals;
- credenciales nuevas;
- publicación;
- cambios irreversibles;
- secretos en Git;
- órdenes Demo sin el gate canónico;
- ejecución autónoma de LLM.

---

## 5. Greenfield reset

### 5.1 Nueva línea independiente

Crear una rama neutral y una nueva lineage greenfield.

La implementación nueva debe quedar aislada de estrategias históricas.

Puede reutilizar infraestructura solo después de un REUSE GATE:

1. ¿Qué problema resuelve?
2. ¿Está probado?
3. ¿Es más barato que reimplementarlo?
4. ¿Introduce supuestos heredados?
5. ¿Limita el espacio de estrategias?
6. ¿Tiene licencia compatible?
7. ¿Puede eliminarse sin dañar evidencia?

La nueva construcción debe poder reemplazar:

- modelos;
- señales;
- universo;
- frecuencia;
- horizonte;
- arquitectura;
- datasets;
- execution policy;
- portfolio policy.

### 5.2 No borrar evidencia

No eliminar ni reescribir:

- resultados negativos;
- contratos;
- artifacts;
- freezes;
- logs;
- decisiones;
- tags;
- historial Git.

El nuevo sistema aprende del pasado sin quedar atrapado en él.

### 5.3 Presupuesto de complejidad

Hasta demostrar un candidato económico fuerte:

- dedicar la mayoría del esfuerzo a hipótesis, datos y experimentos;
- mantener infraestructura mínima;
- evitar plataformas universales;
- evitar model registries generales;
- evitar múltiples frameworks;
- evitar refactors cosméticos;
- evitar deep learning sin baseline;
- evitar RL sin simulador validado;
- evitar microestructura pesada sin datos adecuados.

---

## 6. Construcción del nuevo motor

El agente tiene libertad para elegir otra estructura superior.

Como mínimo, el nuevo sistema debe cubrir de extremo a extremo:

datos causales
→ detección de oportunidad
→ features/state
→ distribución de resultados
→ probabilidad calibrada
→ utilidad neta
→ target/stop/holding derivados del mecanismo
→ sizing/leverage
→ portfolio
→ replay costed
→ shadow prospectivo
→ Demo

### 6.1 Datos

Investigar y seleccionar datos con valor esperado alto:

- Binance USD-M klines;
- trades;
- mark price;
- index price;
- premium;
- funding;
- open interest;
- liquidations;
- order book;
- spot–perpetual basis;
- cross-exchange price/funding/OI;
- listings/delistings;
- liquidity;
- volatility;
- regime;
- market breadth.

No adquirir datos por acumulación.

Cada nueva fuente debe tener una hipótesis que justifique su coste.

### 6.2 Universo

Construir universo point-in-time.

Preservar:

- listings reales;
- delistings;
- símbolos muertos;
- cambios de elegibilidad;
- liquidez histórica;
- disponibilidad real de datos.

No usar mínimos de supervivencia retrospectivos.

### 6.3 Mecanismos

No limitar la investigación a una familia.

Explorar autónomamente mecanismos con techo económico defendible, entre otros:

- continuation;
- breakout;
- volatility expansion;
- volatility compression release;
- trend multihorizon;
- momentum intraday;
- cross-sectional momentum;
- relative strength;
- basis;
- funding dislocation;
- open-interest expansion;
- liquidations;
- squeeze;
- order-flow imbalance;
- microprice;
- multivenue lead–lag;
- multivenue confirmation;
- false breakout;
- regime transitions;
- residual mean reversion;
- cross-asset contagion;
- portfolio-level opportunities;
- ensembles de mecanismos.

Estos son ejemplos, no obligaciones.

El agente puede crear mecanismos completamente nuevos.

### 6.4 Modelado

Usar el modelo más simple que funcione.

Escalera preferida, no obligatoria:

- reglas económicas;
- modelos probabilísticos;
- logística;
- survival/first-passage;
- trees/boosting;
- state-space;
- mixture/regime models;
- temporal models;
- deep learning;
- online learning;
- RL.

Cada modelo complejo debe superar un control simple bajo la misma evidencia.

No usar complejidad para ocultar falta de señal.

### 6.5 Labels

Los labels deben representar la decisión real.

Considerar:

- target-before-stop;
- MFE/MAE;
- return after costs;
- time-to-target;
- time-to-invalidation;
- path shape;
- continuation magnitude;
- adverse excursion;
- opportunity utility;
- realized execution.

No optimizar solo dirección si la economía depende de magnitud y duración.

### 6.6 Calibración

Cuando se produzcan probabilidades:

- calibración exclusivamente out-of-fold;
- Brier score;
- log loss;
- ECE;
- calibration intercept/slope;
- reliability;
- decile lift;
- utility by probability bucket;
- conformal or conservative bounds when useful.

Una calibración mejor no rescata una discriminación débil.

### 6.7 Stops y exits

No imponer un stop simétrico o target fijo por comodidad.

Derivar la política de:

- forma del payoff;
- MFE/MAE;
- régimen;
- liquidez;
- duración;
- incertidumbre;
- jump risk;
- expected utility.

Comparar:

- no fixed stop;
- hard catastrophic stop;
- state invalidation;
- trailing;
- time stop;
- partial realization;
- dynamic target;
- optimal stopping.

Toda posición real o Demo debe tener protección operativa.

### 6.8 Sizing

No usar risk parity mecánico.

Medir cómo el sizing interactúa con el mecanismo.

Comparar:

- fixed notional;
- fixed risk;
- probability-weighted;
- expected-utility;
- uncertainty-adjusted;
- capped Kelly;
- portfolio-aware;
- liquidity-aware.

Promover únicamente si el sizing preserva o mejora el alpha fuera de muestra.

### 6.9 Portfolio

El objetivo de 1,000% anual probablemente requiere más que una única estrategia.

Investigar:

- varios sleeves;
- horizontes distintos;
- mecanismos ortogonales;
- símbolos distintos;
- long y short;
- capital routing;
- drawdown-aware allocation;
- correlation clusters;
- exposure caps;
- capital recycling;
- compounding.

No sumar sleeves correlacionados como si fueran independientes.

---

## 7. Autonomous alpha loop

Construir un ciclo autónomo orientado a resultados:

1. identificar el cuello económico;
2. generar hipótesis;
3. priorizar por valor esperado;
4. congelar contrato;
5. adquirir solo los datos necesarios;
6. implementar vertical slice;
7. ejecutar controles;
8. evaluar economía;
9. promover, adaptar o cerrar;
10. registrar;
11. continuar inmediatamente.

El agente no debe volver al usuario por decisiones reversibles.

Debe cerrar líneas negativas sin apego.

Debe perseguir resultados inesperados cuando tengan fundamento.

### 7.1 Priorización

Clasificar cada hipótesis por:

- techo económico;
- frecuencia;
- independencia;
- coste de datos;
- coste de implementación;
- falsificabilidad;
- capacidad;
- relevancia para Binance;
- probabilidad de superar costes;
- probabilidad de contribuir al objetivo de +10% neto medio realizado del conjunto agresivo;
- contribución potencial al 1,000% anual;
- riesgo de ruina.

No priorizar por novedad o sofisticación.

### 7.2 Criterio de continuidad

Una línea continúa solo si produce evidencia incremental.

Cerrar cuando:

- el mecanismo no existe;
- la economía es negativa;
- el edge está bajo costes;
- la estabilidad falla;
- el target destruye el payoff;
- la muestra es insuficiente y no existe expansión causal;
- el rendimiento decae;
- el riesgo es inaceptable;
- otra línea tiene mayor valor esperado.

---

## 8. Controles científicos obligatorios

Aplicar según corresponda:

- truncation/lookahead invariance;
- point-in-time universe;
- purging;
- embargo;
- walk-forward;
- multiple origins;
- CPCV;
- PBO;
- DSR;
- White Reality Check;
- random matched events;
- placebo;
- sign inversion;
- lag perturbation;
- feature ablation;
- label perturbation;
- cost stress;
- spread stress;
- slippage stress;
- funding stress;
- latency stress;
- capacity;
- symbol concentration;
- regime stability;
- chronological stability;
- best-period dependence;
- risk of ruin.

No ejecutar toda prueba por ritual.

Aplicar las pruebas que puedan refutar la hipótesis.

---

## 9. Economía de ejecución

### 9.1 Costes

Modelar como mínimo:

- maker/taker fee;
- spread;
- slippage;
- funding;
- impact;
- partial fills;
- cancel/replace;
- missed fills;
- latency;
- adverse selection;
- liquidation fee when applicable.

Los costes deben variar por:

- símbolo;
- liquidez;
- volatilidad;
- evento;
- hora;
- tamaño;
- tipo de orden.

### 9.2 Order lifecycle

Antes de cualquier canary:

- persistir cada orden hija antes del envío;
- asignar clientOrderId determinista;
- registrar estado PENDING_SUBMISSION;
- diferenciar rechazo de resultado desconocido;
- ante timeout, no reintentar ciegamente;
- consultar por clientOrderId;
- reconciliar órdenes, trades, posición y balance;
- atribuir órdenes desconocidas;
- resolver exactly-once;
- recuperar después de restart.

### 9.3 Stops alojados en exchange

Distinguir:

- stop-market;
- stop-limit;
- trigger;
- limit;
- no-fill;
- fallback;
- position still open;
- client offline.

No asumir que stop activado equivale a posición cerrada.

### 9.4 Runtime authority

LLM, TradingAgents, research agents y advisory no pueden enviar órdenes.

La ruta debe ser determinista:

evidencia
→ Opportunity
→ Intent
→ risk authority
→ execution authority
→ exchange
→ reconciliation

---

## 10. Gates de promoción

El agente debe congelar thresholds específicos antes de evaluar.

Como mínimo, un candidato no puede promocionarse sin:

- expectativa neta positiva;
- profit factor defendible;
- costes adversos sobrevividos;
- drawdown medido;
- Expected Shortfall;
- risk of ruin;
- estabilidad temporal;
- estabilidad por símbolo/régimen;
- concentración controlada;
- suficiente número de apuestas;
- evidencia de que no depende del mejor periodo;
- target económico compatible;
- calibración si usa probabilidades;
- capacidad;
- resultado prospectivo posterior.

El target +10% sobre margen no basta.

El retorno anualizado 1,000% en backtest no basta.

### 10.1 Shadow

Todo candidato promovido debe entrar en shadow inmutable.

Registrar la decisión antes de conocer el resultado.

Medir:

- signal latency;
- execution assumptions;
- target/stop;
- outcome;
- calibration;
- PnL;
- drift;
- discrepancies;
- missed opportunities.

### 10.2 Demo

Demo valida:

- orden;
- estado;
- stop;
- partial fill;
- cancel;
- restart;
- reconciliation;
- ledger;
- operational latency.

Demo no demuestra alpha por sí sola.

Las órdenes Demo continúan bajo el gate humano canónico cuando aplique.

### 10.3 Mainnet

Mainnet y capital real requieren autorización humana expresa.

---

## 11. Git y estado inicial

Antes de iniciar greenfield:

1. inspeccionar main;
2. inspeccionar PRs abiertos;
3. respetar dependencias;
4. no perder trabajo;
5. verificar tests, lint, ledger y secret scan;
6. crear rama neutral;
7. registrar MISSION-12;
8. mantener commits trazables.

Si el usuario incluye autorización explícita para fusionar PRs apilados, fusionarlos en orden y validar cada base antes de comenzar.

Si no existe autorización, trabajar sobre una rama que preserve las dependencias sin fusionarlas.

El agente realiza el flujo Git completo.

---

## 12. Entregables

Esta misión no termina con una estrategia negativa ni con una arquitectura vacía.

Debe producir progresivamente:

1. mapa compacto de lecciones del repositorio histórico;
2. reuse gate de componentes;
3. greenfield economic specification;
4. nueva línea de datos y oportunidades;
5. al menos una familia de mecanismos completamente nueva o reconstruida desde primeros principios;
6. vertical slices costed;
7. pipeline causal;
8. portfolio replay;
9. controles;
10. shadow prospectivo;
11. runtime operable;
12. pre-send order persistence;
13. ambiguous-timeout recovery;
14. Demo readiness;
15. Git y documentación durable.

El objetivo terminal es:

un bot funcional con una o más estrategias promovidas por evidencia, expectativa neta positiva, target económico agresivo, frecuencia suficiente, riesgo controlado y camino operativo verificable hacia Binance.

No declarar misión terminalmente completa mientras profitable_strategy_demonstrated=false.

Puede declarar checkpoints intermedios PASS sin afirmar que el bot rentable está conseguido.

---

## 13. Restricciones contra burocracia

No:

- crear otra cadena de misiones solo para preparar;
- detenerse después de escribir especificaciones;
- regresar por cada decisión;
- duplicar documentación;
- reauditar repositorios completos;
- rehacer componentes ya probados sin razón;
- ejecutar suites completas después de cada cambio menor;
- crear dashboards antes de alpha;
- construir producción antes de un candidato;
- gastar semanas en un solo modelo;
- abrir nuevas fuentes sin hipótesis;
- usar agentes múltiples por apariencia.

Cada ciclo debe acabar en:

- evidencia;
- verdict;
- siguiente acción.

---

## 14. Libertad

Claude Code y Codex pueden:

- romper con todas las estrategias previas;
- diseñar mecanismos nuevos;
- adquirir datos públicos;
- usar ML, estadística, stochastic processes, microestructura, optimization, causal inference o métodos híbridos;
- crear varios sleeves;
- cambiar de horizonte;
- cambiar de universo;
- usar multiexchange como información;
- reemplazar componentes;
- descartar esta propia estructura si encuentran una superior;
- continuar autónomamente.

La única obligación intelectual es no mentir sobre evidencia.

---

## 15. Condiciones de retorno

No regresar por:

- plan;
- lectura;
- especificación;
- elección de modelo;
- adquisición de datos;
- experimento negativo;
- refactor reversible;
- nueva hipótesis;
- progreso menor;
- necesidad de elegir entre dos rutas reversibles.

Regresar solo ante:

- candidato económico material;
- evidencia prospectiva relevante;
- necesidad de abrir un split sellado;
- Demo canary;
- mainnet;
- capital real;
- credenciales;
- licencia incompatible;
- riesgo crítico;
- acción irreversible;
- resultado que cambie materialmente el paradigma.

---

## 16. Definición de éxito

### Éxito científico

- evidencia causal;
- costes completos;
- multiple testing controlado;
- estabilidad;
- resultados negativos preservados;
- no leakage;
- no survivorship;
- no retrofitting.

### Éxito económico

- al menos una estrategia con expectativa neta positiva;
- evidencia sobre la aspiración de +10% neto medio realizado del conjunto de señales agresivas;
- frecuencia suficiente;
- profit factor;
- drawdown y ES aceptables;
- riesgo de ruina controlado;
- crecimiento geométrico;
- evidencia prospectiva.

### Éxito operativo

- runtime;
- orders;
- stops;
- recovery;
- reconciliation;
- ledger;
- Demo;
- monitoring;
- safe failure.

### Ambición terminal

Construir un sistema capaz de perseguir y, si la evidencia lo permite, demostrar crecimiento anual de al menos 1,000% sobre el capital inicial sin ocultar pérdidas, ruina, concentración, costes o sobreajuste.

No se puede garantizar ese resultado.

Sí se debe rechazar cualquier techo económico demasiado bajo para el objetivo del usuario y continuar buscando hasta encontrar una ruta superior o demostrar honestamente el límite de la evidencia disponible.

---

## 17. Principio rector

Empieza de nuevo sin olvidar nada.

Conserva la evidencia, descarta el apego, busca mecanismos con techo económico real, prueba rápido, mata lo que no funciona y convierte alpha neto en crecimiento compuesto sin apalancamiento en la línea activa.

El objetivo no es construir un proyecto impresionante.

El objetivo es construir un bot rentable.
