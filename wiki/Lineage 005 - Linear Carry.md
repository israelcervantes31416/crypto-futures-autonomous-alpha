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
- Decisión: cerrada; prohibido rescatar con leverage o subsidio ilimitado.

Su mecanismo informó [[Lineage 006 - Inverse Carry]]. Riesgos: [[Liquidation Risk]].
