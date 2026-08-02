---
id: wiki-risks
type: hub
status: active
updated: 2026-08-01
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

Los riesgos operativos no demostrados impiden convertir un backtest en operación,
aunque el mecanismo sea positivo.
