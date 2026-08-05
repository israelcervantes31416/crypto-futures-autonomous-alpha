---
id: wiki-execution-stack-sources
type: focal
status: active
updated: 2026-08-05
sources:
  - artifacts/results/m11_external_source_audit.json
  - artifacts/results/m11_opportunity_matrix.json
  - artifacts/results/m11_invariance_audit.json
  - docs/missions/MISSION_11_EXECUTION_STACK_AND_AGENT_ARCHITECTURE_SYNTHESIS.md
---

# Execution Stack Sources — Freqtrade, CCXT, Hummingbot, TradingAgents

MISSION-11 auditó cuatro sistemas de **trading en producción** y un sistema **multiagente**.
Matriz completa en `artifacts/results/m11_opportunity_matrix.json`. Esta página es el router.

**Criterio de valor declarado de antemano.** Por D-047, el apalancamiento multiplica
`(bruto medio − coste)`. Nuestro coste de ida y vuelta es **42bp** y el mejor bruto medio medido
es **+13.2bp**, así que **el coste es el término dominante**. Por tanto sólo cuenta lo que
**reduce coste de forma verificable** o **evita una pérdida operativa**. «Mejor arquitectura» sin
efecto sobre coste, pérdida o validez puntúa **cero**.

## 1. Procedencia y licencias

| Fuente | Commit | Versión | Licencia | Gate |
| --- | --- | --- | --- | --- |
| freqtrade | `a765493e` | 2026.8-dev | **GPL-3.0** | **copyleft fuerte — sólo conceptos, nada copiado** |
| ccxt | `159e00a7` | SHA es el identificador autoritativo | MIT | permisiva |
| hummingbot | `2bfaccc4` | — | Apache-2.0 | permisiva |
| tradingagents | `a33fd4c0` | 0.3.1 | Apache-2.0 | permisiva |

Clonados `--depth 1` **fuera** del repo canónico. Nada vendorizado, sin dependencias instaladas,
**sin ejecutar código externo**, y **sin tocar claves, cuentas, Demo ni mainnet**.

**Contenido dirigido a agentes.** `ccxt` trae `AGENTS.md` y `CLAUDE.md` en la raíz: **inspeccionados
como datos**, veredicto **BENIGNO** (guía de arquitectura del propio transpilador). `tradingagents`
**es** un corpus de prompts por construcción; se leyeron para auditar, **ninguno se obedeció**.
Riesgo residual registrado: cualquier sistema que ingiere noticias hereda inyección de prompt de
sus fuentes.

## 2. Qué es realmente cada proyecto

- **Freqtrade** — bot retail maduro y bien testeado, con DSL de estrategias, backtest de barras,
  hyperopt, dry-run/live y un añadido ML (FreqAI). Es un proyecto de **operación y herramientas**.
  No afirma ni contiene alpha validado.
- **CCXT** — **librería de conectores**. Normaliza cientos de exchanges tras una interfaz unificada,
  con capa «Pro» para WebSocket. No es un sistema de trading; su valor está íntegramente en la
  **semántica de venue**.
- **Hummingbot** — **framework de market making y ejecución**; su centro de gravedad son los
  conectores y el ciclo de vida de órdenes. Sus estrategias monetizan spread o dislocación, no
  pronóstico direccional.
- **TradingAgents** — pipeline **multiagente LLM** que imita los roles de una firma. Produce
  **texto** y una recomendación estructurada. Es un marco de razonamiento, no un sistema
  cuantitativo.

## 3. Claims contra evidencia

**Freqtrade es honesto**: documenta sus supuestos de backtest y advierte que un t-test sobre trades
«asume que los trades son independientes e idénticamente distribuidos, lo que las estrategias reales
rara vez son». **CCXT no afirma rentabilidad**; su riesgo es el propio de unificar — una API unificada
**oculta semántica de venue**. **Hummingbot** tiene la ingeniería de conectores más fuerte de las
cuatro (452 tests sobre 1,525 ficheros), y sus claims de estrategia son **inevaluables**: el market
making depende de cola, latencia y rebates que su backtesting no representa, y no pretenden lo
contrario. **TradingAgents se autodescalifica, con mérito por decirlo**: «Backtest results are not
guaranteed to match any published figure. Returns depend on the model, the temperature...» — una
**admisión de no-reproducibilidad**.

## 4. Los cuatro ítems que entran, por orden de valor

1. **Invarianza por truncamiento** (freqtrade, `REIMPLEMENT`) — el hallazgo de mayor valor de la
   misión. Ver §6.
2. **Invarianza a longitud de historia** (freqtrade, `REIMPLEMENT`) — ver §6.
3. **Taxonomía de errores con la división correcta** (ccxt, `ADAPT`): `BaseError` se bifurca en
   `ExchangeError` —el exchange **respondió**— y `OperationFailed` —el resultado es
   **desconocido**—, con `RequestTimeout` **bajo el segundo**. Un timeout ambiguo es el **único**
   fallo capaz de crear una posición en el venue que nuestro ledger no conoce; clasificarlo como
   «rechazado» sería un error de categoría con consecuencia financiera. Nuestro `runtime/venue.py`
   separa `OrderSubmissionDisabled` de `VenueUnavailable`, pero **no** separa «rechazado con
   certeza» de «resultado desconocido».
4. **Registrar la orden antes de enviarla** (hummingbot, `ADAPT`): en `exchange_py_base.py`,
   `start_tracking_order` está en la línea **424** y la llamada a la API en la **479**. No existe
   ventana en la que una orden exista en el venue y en ningún sitio local. Nosotros comprometemos el
   **libro** al ledger antes del día, pero **no cada orden hija** antes de su envío;
   `reconcile_fills` ya calcula `unknown`, así que tenemos la mitad de detección y no la de
   atribución.

## 5. Lo que ya está superado por nuestro sistema

- **Resolución adversa del straddle en la misma barra.** El backtest de freqtrade favorece la señal
  de salida en la apertura de la vela y asume el offset mínimo del trailing en vez del máximo:
  ambos **optimistas**. El nuestro resuelve **adversamente**. No adoptar su convención.
- **Contratos predeclarados** con criterios de cierre, contabilidad de multiple testing, bootstraps
  estacionarios y retractaciones registradas. **Ninguna** de las cuatro fuentes tiene equivalente.
- **Universo point-in-time** con supervivencia conservada y deslistados incluidos, frente a las
  pairlists por volumen de freqtrade, que no tienen disciplina point-in-time.
- **Recuperación de timeout ambiguo por clave idempotente determinista.** ccxt tiene que **tantear**
  listas de órdenes y diferenciar balances porque su API unificada no asume clave del llamante;
  nuestro `client_order_id` es `sha256(candidate|trade_date|symbol|slice|reduceOnly)`, así que la
  recuperación es **una consulta idempotente**. **Somos mejores en diseño**; lo que falta es tener
  el procedimiento **escrito**, porque no hay ninguno.
- **Evidencia prospectiva encadenada por hash antes de que el resultado sea conocible**, frente al
  dry-run de freqtrade y el paper de hummingbot, que no hacen **detectable** el back-dating.
- **Arbitraje adversarial por estadística reproducible** en vez de por retórica de LLM.

## 6. El resultado material: dos invariantes que nunca habíamos probado

Nuestra disciplina anti-leakage era **por construcción** más razonamiento. **El razonamiento no
detecta los errores que comete el razonamiento.** Freqtrade tiene dos tests empíricos de pipeline
completo; se reimplementaron de forma independiente (GPL, sólo conceptos).

**TEST A — invarianza por truncamiento.** Recalcular sobre el rango completo y sobre uno truncado
antes, comparar en los timestamps compartidos. Si un valor en `t` cambia por datos posteriores a `t`,
usa el futuro.

> **`INVARIANT`, bit-exacto.** 4,648,126 valores de sigma y 4,639,489 de `jump_z` con
> `max|diff| = 0.000e+00`, y **conjunto de eventos idéntico** (3,051 contra 3,051). **No hay leakage.**

**TEST B — invarianza a longitud de historia.** Recalcular con distinto historial previo, comparar en
el mismo timestamp absoluto.

> **`DECISION_INVARIANT`.** Bitwise **falla** (`max|Δσ| = 5.9e-05`, `max|Δz| = 2.1e-03`) y **cero de
> 3,558 eventos cambian**.

**Causa verificada por tres vías, y no es información:** (a) la ruta de sumas acumuladas coincide con
una desviación típica **directa por ventana** hasta **3.3e-15** al mismo origen; (b) recalcular al
mismo origen es **bit-idéntico**; (c) las diferencias aparecen **sólo** al mover el origen del
`cumsum`. Es **orden de acumulación en punto flotante**.

**Corrección propia:** la primera versión de la herramienta lo calificó `FAIL` diciendo «hay un
defecto; todo lo que dependa de esto es sospechoso». **Sobredimensionado**, y escrito antes de
establecer la causa. La suma en punto flotante no es asociativa, así que exigir independencia exacta
del origen dejaría el test rojo para siempre sin contenido económico. El estándar correcto es
**tolerancia declarada + cero cambios de decisión**.

**Alcance del test, registrado como límite:** una fuga confinada al borde —una ventana centrada—
**no** aparece en el solape, porque ahí la serie truncada no tiene valor. Lo que la delata es el
recuento de valores finitos **sólo** en la corrida completa, que `compare()` registra. Fijado en test
para que el límite quede visible y no se confunda con cobertura.

**Excepción declarada (TEST B2):** la elegibilidad cuenta la edad de listado con un acumulado
**dentro del panel**, así que no es invariante — 94.0% de acuerdo, 38.39 contra 35.99 elegibles/día.
Dentro de TRAIN es autoconsistente y **conservador**. El runtime forward deliberadamente usa el
`onboardDate` del venue (D-036, que midió **0.00 elegibles/día** con el conteo relativo al panel). Se
reporta como **esperado**.

## 7. Rechazos fundamentados

Seis rechazos, con el razonamiento completo en la matriz. En resumen:

- **TradingAgents como señal o componente ejecutable** — cero ocurrencias de `slippage`,
  `commission`, `transaction cost`, `sharpe` y `drawdown`: sin modelo de costes ni métrica de riesgo
  no puede cumplir el floor **ni en principio**. Look-ahead **estructural** y diversidad **falsa**.
  Ver D-053.
- **ccxt como dependencia** — 1,118 ficheros y cientos de venues que nunca tocaremos, por cero
  ganancia económica, a cambio de superficie de ataque y mantenimiento mayores.
- **Market making, XEMM y arbitraje** de hummingbot — programa de infraestructura, no estrategia.
- **FreqAI** — baja de rigor frente a lo que L041/L043/L045 ya refutaron, más dependencia GPL.
- **Protections** de freqtrade — consuelo reactivo; D-048 advierte contra controles calibrados a un
  objetivo externo. Se anota sólo el cooldown tras stop.
- **Pairlists por volumen** — sin point-in-time ni deslistados; L044 ya hizo el universo causal.

## 8. Corrección al enunciado de la misión

El encargo pedía comparar contra «Opportunity Engine, runtime, ledger, **PositionBook**, validación
y conectores». **Este proyecto no tiene ningún componente llamado `PositionBook`** ni equivalente a
un libro de posiciones vivo. Lo que existe es `ChildOrder`, `client_order_id` determinista,
`FillState` y `reconcile_fills` (que calcula `unknown`, `drift`, `unfilled`), más el ledger
encadenado con entradas `INTENT` / `RECONCILIATION` / `HEALTH` / `CASCADE_DECISION`; el estado de
posición se **deriva** de la reconciliación en vez de mantenerse en un libro.

**La ausencia es el hallazgo.** El tracking previo al envío de hummingbot vale precisamente
**porque** no tenemos libro de posiciones: una orden en duda no tiene domicilio local. Responder a
la pregunta como estaba formulada, en vez de fingir que el componente existe, es lo que localizó el
hueco.

## 9. Hipótesis abiertas

- **H2** — un timeout ambiguo es el único fallo que puede crear una posición ausente del ledger, y
  una entrada por orden hija antes del envío más la taxonomía de dos ramas lo cierran por completo.
  No comprobable mientras el envío está deshabilitado; **registrada como restricción de diseño a
  imponer antes de habilitar cualquier ruta de órdenes**.
- **H3** — elegir stop-market frente a stop-limit cambia la distribución de pérdida más allá del
  stop: el primero llena a precio desconocido, el segundo **puede no llenar** y deja la posición
  abierta. No comprobable con datos de barras. **Nombrada, no resuelta.**

Ver D-050, D-051 y D-052.
