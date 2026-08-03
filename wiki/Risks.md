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
