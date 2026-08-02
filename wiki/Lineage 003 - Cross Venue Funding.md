---
id: lineage-003-cross-venue-funding
type: lineage
status: closed
updated: 2026-08-01
sources:
  - docs/research/M03_LINEAGE_003_CROSS_VENUE_FUNDING_SPEC.md
  - artifacts/results/m03_lineage_003_cross_venue_funding.json
---

# Lineage 003 - Cross Venue Funding

Hipótesis: capturar diferencial de funding entre Binance y Bybit. Solo 3/27
configuraciones fueron positivas; costes adversos volvieron la evidencia negativa
y la concentración alcanzó 81.4%.

- Mecanismo relacionado: [[Funding Carry]].
- Riesgos: sincronización cross-venue, transferencias, basis y doble riesgo de
  venue; véase [[Risks]].
- Decisión: cerrada temprano; no escalar complejidad.

La evidencia útil fue que funding puede tener edge, pero la implementación
cross-venue no fue defendible.
