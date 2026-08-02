---
id: lineage-007-funding-hysteresis
type: lineage
status: frozen-awaiting-selection-authorization
updated: 2026-08-01
sources:
  - docs/research/M03_LINEAGE_007_CAUSAL_FUNDING_HYSTERESIS_SPEC.md
  - artifacts/results/m03_lineage_007_funding_hysteresis.json
  - artifacts/results/m03_lineage_007_robustness.json
  - artifacts/results/m03_lineage_007_reliability_stress.json
  - artifacts/freezes/m03_lineage_007_selection_2025_freeze.json
---

# Lineage 007 - Funding Hysteresis

## Mecanismo y regla

Sleeves fijos BTC/ETH/XRP de inverse coin-collateral. Señal causal: suma de funding
de 28 días completos; entra sobre 72 bps y sale en/por debajo de 36 bps. No ve el
día actual ni redistribuye capital. Véase [[Funding Carry]].

## DEVELOPMENT observado

+$33,888 netos, 8.47% anualizado, Sharpe 6.72, DD 1.19%, 3/4 años, ambas mitades,
adverse +$32,903, funding invertido -$38,630 y basis-only -$2,272. Horizontes
14/56d, umbrales ±25%, delay +1d y fricción extrema mantuvieron PnL positivo en
ambas mitades; ninguna variante sustituyó al candidato.

## Fiabilidad y receipts

El stress fijo pasó 8/8: +$14,435 sin 2021, +$31,713 tras quitar los cinco mejores
días, +$14,971 reconociendo solo la mitad de receipts positivos y +$29,670 en el
peor outage de receipts de 14 días. Bootstrap circular de bloques 28d/20k:
99.835% positivo y q05 +$2,561. La debilidad no desaparece: la peor ventana real
de 365 días fue -$573 y solo 84.0% fueron positivas. Véanse [[Risks]] y
[[artifacts/results/m03_lineage_007_reliability_checkpoint|reliability checkpoint]].

## Estado

El freeze `5d591fa4…` permanece vigente e idéntico. [[Selection 2025]] está
sellada, no adquirida y pendiente de autorización humana explícita; no fue abierta
ni consumida. No promover antes de evaluarla. Riesgos pendientes:
[[Liquidation Risk]], [[Capacity and Execution]] y concentración de régimen.
