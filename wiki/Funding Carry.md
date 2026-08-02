---
id: mechanism-funding-carry
type: mechanism
status: observed
updated: 2026-08-01
sources:
  - artifacts/results/m03_lineage_006_inverse_carry_v2.json
  - artifacts/results/m03_lineage_007_funding_hysteresis.json
---

# Funding Carry

## Resultado observado

Long coin/spot más short inverse perpetual neutraliza aproximadamente el mark
direccional y cobra funding cuando el short recibe. En [[Lineage 006 - Inverse Carry]]
y [[Lineage 007 - Funding Hysteresis]], invertir el signo del funding volvió el
PnL fuertemente negativo y eliminar funding dejó basis-only negativo o casi plano.
Eso identifica funding, no dirección, como fuente económica principal.

## Límites

- Funding positivo histórico no garantiza persistencia.
- El carry se convierte en riesgo de liquidación cuando costes y funding negativo
  erosionan coin collateral; véase [[Liquidation Risk]].
- La entrada/salida y el sweep consumen liquidez; véase [[Capacity and Execution]].
- La evidencia de DEVELOPMENT no sustituye [[Splits and Gates]].
- Demo puede validar firma e integración, pero no sustituye Portfolio Margin,
  netting, collateral o fee tier productivos. En [[Lineage 005 - Linear Carry]],
  mejor margen no compensó un retorno adverse fully funded de ~0.94% anual.

## Inferencia

La histéresis causal intenta estar `FLAT` cuando el funding trailing no cubre el
round trip. Es una decisión económica simple, no una predicción ML.
