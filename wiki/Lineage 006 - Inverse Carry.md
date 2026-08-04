---
id: lineage-006-inverse-carry
type: lineage
status: closed-no-pass
updated: 2026-08-01
sources:
  - docs/research/M03_LINEAGE_006_INVERSE_CARRY_SPEC.md
  - artifacts/results/m03_lineage_006_binance_target_replay.json
  - artifacts/results/m03_lineage_006_binance_operability.json
---

# Lineage 006 - Inverse Carry

Coin collateral más short inverse neutralizó el mark y aisló [[Funding Carry]]. La
V1 retuvo accidentalmente monedas de funding y fue invalidada; V2 barrió cashflows
con fricción explícita.

## Evidencia

- Bybit DEVELOPMENT: +$34,154, 6.92% anual, DD 1.80%; no fue evidencia target.
- Binance target: +$21,168, ambas mitades y adverse positivo, pero 2022 parcial
  -$369; falló el floor predeclarado 3/3 años.
- [[Capacity and Execution]] y [[Liquidation Risk]] Binance pasaron.

## Decisión

Lineage-006 quedó `NO_PASS` sin relajar floors. El mecanismo, no el candidato, se
conservó para diseñar [[Lineage 007 - Funding Hysteresis]].
