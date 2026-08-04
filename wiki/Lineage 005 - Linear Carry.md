---
id: lineage-005-linear-carry
type: lineage
status: closed-inoperable
updated: 2026-08-01
sources:
  - docs/research/M03_LINEAGE_005_UNCONDITIONAL_CARRY_SPEC.md
  - docs/research/M03_LINEAGE_005_ACCOUNT_RISK_SPEC.md
---

# Lineage 005 - Linear Carry

Spot long / linear perpetual short equal-base produjo +$17,257, 3.50% anual y 5/5
años positivos en DEVELOPMENT. No se promovió porque ninguna arquitectura de
margen sobrevivió.

- Margen aislado: incluso rebalanceo 7d alcanzó 155% del margen en DOGE.
- Cross-collateral: cuenta agregada parecía robusta, pero XRP terminó con equity
  negativa por sleeve.
- Demo autorizado: HMAC/parsers USD-M funcionaron, pero `/papi` respondió el
  mismo `ok` que un control imposible y collateral `/sapi` dio 404. Demo no
  demuestra Portfolio Margin, netting ni haircuts productivos.
- Economía final: el carry 7d fue 2.196% baseline/1.919% adverse anualizado; el
  buffer fully funded necesario lo reduce a ~1.07%/~0.94%. No remunera venue,
  custodia, stablecoin, ADL y oportunidad de capital.
- Decisión: cerrada; prohibido rescatar con leverage o subsidio ilimitado.

No se crea Lineage-010 ni se pide producción para rescatarla. Evidencia:
[[artifacts/results/m03_binance_demo_portfolio_margin_checkpoint|Demo PM checkpoint]].
Su mecanismo informó [[Lineage 006 - Inverse Carry]]. Riesgos: [[Liquidation Risk]].
