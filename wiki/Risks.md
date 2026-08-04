---
id: wiki-risks
type: hub
status: active
updated: 2026-08-02
sources:
  - PROJECT_STATE.md
  - docs/research/M03_LINEAGE_006_BINANCE_OPERABILITY_SPEC.md
  - docs/research/M03_LINEAGE_007_RELIABILITY_STRESS_SPEC.md
---

# Risks

- [[Liquidation Risk]] — equity coin, maintenance, tiers y funding debitado.
- [[Capacity and Execution]] — participación, salidas extremas y sweep.
- Riesgo de venue/custodia — interrupción, insolvencia, ADL y transferencias.
- Riesgo científico — leakage, retuning, holdouts consumidos y floors post-hoc;
  véase [[Splits and Gates]].
- Riesgo de concentración — tres sleeves cripto correlacionados y dependencia de
  regímenes de funding. [[Lineage 007 - Funding Hysteresis]] sobrevivió stresses
  DEVELOPMENT, pero en SELECTION XRP explicó 71.07% del PnL y ETH no alcanzó el
  floor de actividad. Una curva positiva no reparó esa fragilidad.
- Riesgo de cuenta — Portfolio Margin, collateral tiers, fees y netting efectivos
  siguen siendo account-specific. Demo validó USD-M, pero `/papi` fue un catchall
  no semántico y collateral `/sapi` no estuvo disponible. Esos datos faltantes no
  justifican acceso productivo para el carry actual, que queda cerrado por baja
  rentabilidad fully funded; sólo serían gate para un diseño futuro más fuerte.
- Riesgo de régimen/selección — [[Lineage 021 - Volatility Managed Momentum]]
  reduce gross cuando la volatilidad causal supera 60%, pero 2023 aporta una
  fracción grande del PnL y el threshold se eligió tras cinco diagnósticos TRAIN.
  Sólo una SELECTION 2026H1 puede decidir si es control económico o sobreajuste.
- Riesgo operativo residual — baseline tuvo 43 partial slices, cuatro rebalances
  incompletos y 12 emergency exits; los números incluyen su coste, pero bars 15m
  no prueban cola, ADL, outages ni reconciliación real.

## El floor de drawdown mide una realización, no un riesgo

`maximum_drawdown_fraction` prueba el máximo de **una** trayectoria de cinco años,
y el máximo de una trayectoria subestima su distribución. Con bootstrap
estacionario de bloques de 20 días, al gross congelado de 0.50
[[Lineage 024 - Horizon Ridge]] tiene **30.6%** de probabilidad de romper el 10%
y [[Lineage 021 - Volatility Managed Momentum]] **20.6%**, pese a drawdowns
realizados de 7.08% y 8.37%. Todo candidato promovido cruzó el floor con una
trayectoria afortunada.

Bajo una regla distribucional —mayor gross cuyo p95 de DD ≤ 10%— los puntos
honestos son gross 0.30 para L024 (6.13% anual) y 0.35 para L021 (5.12%), así que
los retornos titulares están sobreestimados 30–37%. La ventaja de L024 sobrevive
a riesgo igualado. Junto con `one_million_zero_capacity_breaches`, que es
tautológico bajo el modelo de ejecución causal, **dos de los veinte floors no
prueban lo que declaran**. Véase
[[artifacts/results/m03_drawdown_budget_is_satisfied_by_luck|el floor se satisface por suerte]].

Los riesgos operativos no demostrados impiden convertir un backtest en operación,
aunque el mecanismo sea positivo.

## Composicion del universo no reproducible por regla (2026-08-03)

**Riesgo material nuevo.** El panel congelado de 40 simbolos **no puede reproducirse con una
regla causal** de edad de listado mas liquidez: la mejor regla llega al **78% del Sharpe del
control** (0.998 contra 1.279) y ninguna lo bate en mas de 2 de 4 origenes. Ademas 24-38% de
las tenencias de cualquier universo por regla caen **fuera** del panel congelado, asi que no
son versiones ruidosas de el. Detalle en [[Universe Composition]].

**Contra-evidencia casi decisiva contra la lectura de survivorship:** el panel no solo *contiene*
activos que fracasaron, los **operaba hasta el fracaso**. `LUNAUSDT` fue miembro point-in-time
**273 dias, el ultimo 2022-05-31**, atravesando el colapso de Terra; `SRMUSDT` 31 dias hasta
2021-10-31; y `XEMUSDT`, aunque esta en la lista de 40, **nunca** entro en el top-20 por
liquidez. Un universo elegido por rendimiento realizado jamas sostendria un token que fue a cero
mientras se operaba.

**Lo que queda:** la ventaja de composicion esta **sin explicar** por ninguna regla que pueda
escribir hoy. La razon mas probable es que el panel codifica **capitalizacion** —son majors,
mientras el ranking por volumen mete mid caps de alta rotacion— y este proyecto no tiene datos
de capitalizacion. La edad de listado captura parte y ayuda de forma medible, pero no la
capitalizacion.

**Severidad revisada:** de «posible inflacion por hindsight» a «ventaja de composicion sin
explicar». Sigue siendo material, porque un universo irreproducible es uno cuyo comportamiento
forward no puede garantizarse, pero ya no es una sospecha de mala practica.

**El instrumento que lo resuelve ya existe:** [[Prospective Runtime]] usa el panel congelado. Si
la ventaja es real, persiste hacia adelante; si fue artefacto, el rendimiento forward
decepcionara. No requiere trabajo nuevo, solo tiempo.
