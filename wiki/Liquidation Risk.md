---
id: risk-liquidation
type: risk
status: open
updated: 2026-08-01
sources:
  - docs/research/M03_LINEAGE_006_BINANCE_OPERABILITY_SPEC.md
  - artifacts/results/m03_lineage_006_binance_operability.json
---

# Liquidation Risk

## Evidencia

El screen Binance de [[Lineage 006 - Inverse Carry]] excluyó funding positivo del
margen, acumuló débitos negativos y usó maintenance de 5%. La barrera mínima de
liquidación quedó 5.30× sobre el high observado; el screen pasó.

## Lo que no demuestra

- tiers históricos exactos ni cambios de contract spec;
- ADL, seguros o defaults del venue;
- gaps superiores al high diario;
- fallos de sweep/transferencia;
- liquidación bajo interrupción de ejecución.

Por ello el riesgo sigue abierto aunque el screen estructural sea favorable.
Relacionados: [[Capacity and Execution]], [[Funding Carry]], [[Risks]].
